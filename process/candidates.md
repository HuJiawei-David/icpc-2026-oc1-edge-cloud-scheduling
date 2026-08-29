# candidates.md — CF 2251A "Edge–Cloud Collaborative Scheduling": strategy design for the 16,500 campaign

*Design-level analysis only; no implementation code. Date: 2026-08-26.*
*Companion file: [handoff_prompt.md](handoff_prompt.md) — the implementation brief for the coding side.*

---

## 0. Evidence base

Read in full for this analysis:

| Source | Location | What it contributes |
|---|---|---|
| Official statement (HTML + all figures) | `/Users/david/Desktop/A - Edge--Cloud Collaborative Scheduling/Problem - A - Codeforces.html` (text extracted to `problem_statement.txt` here) | Exact rules, cost model, score formula |
| v12 submission source (current best, 15,980.626) | `.../2251A_v12s.cpp` (53,549 B) | The plateaued architecture: v9 reactive engine + v10 (W\*,m\*) planner + v11 latency pack + v12 five-arm live-trial controller |
| v12 official per-test protocol | `.../v12 protocol.docx` | 22 per-test lines: score, tp, mean_tdr, mean_tpot, dist, norm_tp, norm_c |
| lessons_learned.md | same folder | Distilled v1–v12 campaign phenomena (quoted throughout §2) |
| Previous strategy/implementation round (MAOC) | `/Users/david/Desktop/ICPC/` — candidates.md, design_spec.md, iteration_log.md, round2_brief.md, solution.cpp, harness/ (188-config bank, interactor.py, recovered scoring params) | What was already designed, built, and how it failed; v13 official result 15,962.945 |
| Leaderboard screenshots (top two) | attached | Resource fingerprints of the leaders (analyzed in §2.3) |

Standings: **v12 = 15,980.6** (our best), **Laggay = 16,752.2**, **IceKylin = 16,790.2** (sum over 22 preliminary tests, 1,000 each). Target: **≥ 16,500**, i.e. **+520** over v12. Finals are a separate frozen 20-test set — the chosen paradigm must generalize, not memorize.

---

## 1. The problem, reduced to its decision structure

### 1.1 Abstraction

An online, reactive, **deterministic and non-adaptive** re-entrant flow shop. Resources: one serial edge machine **E**, K ≤ 8 identical clouds **C_k**, and two shared one-at-a-time FIFO links (**UP**, **DOWN**) that you steer only through the completion order of the tasks that trigger transfers. Each request runs prefill `E → UP → C_k → DOWN → E` once, then that same loop **L_out** more times (one token per loop). Decode tasks batch (duration = piecewise-linear function of group size only, from the announced table); prefill P PROC may be split into ≤ num_layers contiguous chunks (purchasable preemption points, each paying schedule cost S). Everything about the cost model — full task-time table, link formula, S, **and all seven scoring parameters** — is announced before the first arrival. Hidden: R, arrival times, and each L_out (revealed only at FIN).

Decision families: **D1** irrevocable cloud assignment at P PRE (under censored L_out); **D2** per-frame start/hold for each free machine (holds last until the *next event*, not a chosen duration); **D3** prefill chunk granularity; **D4** decode batch composition, independently at D PRE / D PROC / D POST; **D5** implicit link sequencing via completion timing. Any illegal action, deadlock, or TL/ML overrun zeroes the test.

### 1.2 Score geometry — the exploitable facts

Score = 1000·[w_tp·clamp(tp; tp_base, tp_UB) + w_c·max(0, 1 − dist/dist_base)], per test, with dist = ‖(excess_tdr, excess_tpot)‖₂ in *relative* units of SLO1/SLO2. The following facts are the strategic bedrock; every candidate in §3 is measured against how naturally it exploits them.

- **F1 — TPOT telescopes.** Pooled tpot = Σᵢ spanᵢ / Σᵢ (L_outᵢ − 1), where spanᵢ = (last token − first token). Interior gap *pattern* is irrelevant; only per-request first→last spans matter.
- **F2 — The free waiting room.** The interval [P POST done → first D POST] appears in *no* latency metric: TDR's clock stops at P POST, TPOT's clock starts at the first token. A request can wait arbitrarily long, for free, **between prefill and decode start**. This is the only place in the pipeline where waiting is latency-free — it legitimizes accumulating large first-wave cohorts (barrier-like behavior) with zero dist cost, paying only throughput/makespan.
- **F3 — Uniform stall pricing after start.** Every millisecond a mid-decode request is stalled adds exactly 1 ms to the tpot numerator, regardless of which request. Corollary: the ideal discipline is **no-stall-after-start** — buffer requests in the free waiting room (F2), and once admitted to decode, keep their cadence steady until FIN. (Exception: L_out=1 requests never contribute a gap — but L_out is hidden, so this is only exploitable statistically.)
- **F4 — SLO1/SLO2 are the zero-interference floors.** Recovered and bit-verified on Example 1 (harness README): SLO2 = 3S + dpre(1)+dproc(1)+dpost(1) + 2·X(1) — the exact single-request decode loop; SLO1 = 3S + meanᵢ[ppre + pproc(L_inᵢ) + ppost + 2·X(L_inᵢ)] — the exact mean no-queueing prefill latency of the *actual workload*, where X(n) = latency + 8n·bytes_per_token/(bw·10⁶). So **dist measures pure interference**: dist = 0 ⇔ zero average queueing (tdr) and cadence ≤ the m=1 loop (tpot). Whether dist=0 is *reachable* is computable per test.
- **F5 — Clamps create plateaus and per-test personalities.** w_tp per test is recoverable from feedback (done — Appendix A): the 22 tests range from w_tp = 0 (pure latency: #3, #7) to w_tp = 1.0 (pure makespan: #19) and 0.99 (#12). Where one component is saturated or weightless, all slack must be spent on the other; on w_tp=1 tests, tdr/tpot are *completely worthless* and mega-batch barrier play is free.
- **F6 — Makespan has a critical chain.** Tokens of one request are strictly sequential, so last-token-time ≥ decode_start(r) + rem(r)·period(r) for every r. In throughput regimes the largest-L_out request must start early and never starve. L_out is hidden, but a request that has already run many iterations is (by censoring logic) the hazard-weighted candidate to be the critical chain — cadence priority should follow observed age.
- **F7 — The links are head-of-line-blocking FIFOs that you program via completion times.** A 4096-token prefill UP transfer released at the wrong moment blocks every later urgent transfer; the *only* lever is when the triggering task completes (P PRE release timing, D PRE firing, chunk boundaries). Exactly simulatable, essentially impossible to hand-tune.
- **F8 — The scoring line is a side channel about the hidden workload.** SLO1 encodes the mean prefill floor over **all R requests** (including unseen ones); tp_base and dist_base encode the serial reference schedule's throughput and latency on the full hidden workload. At t=0 these leak aggregate scale information (e.g., a running mean of observed per-request floors converging to SLO1 signals the arrival mix is stationary/complete; tp_base constrains ΣL_out). Free Bayesian evidence for opening decisions and drain commitment.

### 1.3 Where the hardness lives

Embedded NP-hard kernels (bin-packing cloud assignment; serial-batching with release dates; re-entrant flow-shop makespan), ~2·10⁶ decision epochs, and hidden information (R, arrivals, censored L_out). But the redeeming structure is decisive: **per test, everything except arrivals and L_out is bit-exactly simulatable from the announced model, and the exact per-test score function is known.** The problem statement explicitly blesses forward simulation. This asymmetry — exact counterfactual evaluation is *possible* but the incumbent architecture never uses it — is the central finding of this document.

---

## 2. Why the current paradigm plateaued (and what the leaders do instead)

### 2.1 The unifying autopsy: every v9→v13 mechanism was starved by counterfactual-evaluation error

Four independent data points from lessons_learned/round2:

1. **Knob tuning exhausted**: the union-of-bests over nine submissions ≈ 16,056 — the entire v9-generation behavior space is ≈ 660 short of the leader. Not a tuning gap.
2. **Open-loop analytic models mispredict**: the v10 steady-state model identified the binding resource on ~24% of local configs; each accuracy patch added a safety condition until the mechanism acted on almost nothing (+49 official, upside amputated).
3. **Live in-run trials damage the run**: v11/v12/v13 controllers *measure* candidate disciplines on the live run; the judged metrics pool the whole run, so trial damage is permanent (−4.2 official across #6/#16 in v13), and hysteresis + trial cost ate the #5 upside. Yet v13's controller *did* find the barrier discipline on #5 in-run (+38.1) — proof that better arbitration is real official money, bottlenecked only by the cost and noise of *measuring* instead of *simulating*.
4. **The local bank does not transfer** (±both directions: v11 +1,090 local → +1.75 official; the barrier discipline wins officially and loses on every local config ever generated). So offline tuning against synthetic instances cannot be the engine either.

One diagnosis covers all four: **the architecture has never possessed an exact evaluator of counterfactuals on the official test itself.** Analytic models are wrong, live trials are destructive, and the local bank is a different universe. But this problem — deterministic, non-adaptive, fully-announced cost model and score function — permits an evaluator that is *exactly right by construction*: an internal bit-exact simulator replaying candidate futures against the arrivals observed **in the live run**. The plateau is the absence of that organ.

### 2.2 What v12 spends and what it leaves on the table

v12 uses ≤ 0.4 s of the 15 s CPU budget and ~0 MB of 256 MB. The compute head-room is ~30×; nothing in the current paradigm can spend it.

### 2.3 Leaderboard forensics

- **IceKylin** (16,790): reached **16,720 with ~900 ms / 100 KB** — i.e., the bulk of their +740 edge over v12 comes from a *structurally better reactive policy*, not from heavy compute. Then a cluster of near-identical scores (16,720.07x, one-per-day cadence = per-test A/B experiments against the official feedback), then a **+66 jump coinciding with 100 KB → 12 MB memory and 875 → 360 ms time** — consistent with adding a precomputed planning/simulation structure. Read: *most of the gap is reachable by getting the policy structure right; the last tranche came from a planner.*
- **Laggay** (16,752): **5.7–11.7 s runtime, ~0–100 KB memory**, climbing 16,094 → 16,752 in two days. That profile is unambiguous: *massive in-run search with flat data structures* — burning the CPU budget on simulation/search pays ≈ +770 over v12 by itself.

Two independent existence proofs, two different mixes of the same two ingredients: **(a) score-geometry-correct policy structure, (b) in-run exact search.** Neither leader needed offline-trained magic. This calibrates both feasibility and design: 16,500 does not require exotic learning; it requires the two ingredients executed cleanly.

---

## 3. Candidate strategies (paradigm level)

Each candidate: core idea → mechanism → why it is paradigm-distinct → evidence & ceiling → risks → verdict.

### S1 — Score-geometry structural policy ("play F1–F8 correctly, reactively")

**Idea.** A purely reactive policy whose *shape* is derived from §1.2 rather than from generic scheduling lore: free-waiting-room admission (accumulate pre-first-token requests at zero dist cost; admit in waves sized to the table's knees), no-stall-after-start cadence protection, P POST preemptive priority on E, SRPT-ordered prefill admission with link-aware release (never release a huge UP transfer when the near-term arrival hazard is high on latency-weighted tests), age/hazard-based cadence priority (F6), per-test personality switching on the announced weights (F5: w_tp=1 ⇒ barrier mega-batches, w_c=1 ⇒ cadence-first micro-batches), chunked prefill as a preemption lattice, drain-mode release of batch caps.

**Distinct because** it is not "greedy + knobs" (v9-era) nor model-tracking (v10): every rule is a *theorem about the score function*, not a tunable heuristic. Several of its behaviors (free-waiting-room barriers, w_tp=1 SLO abandonment) are things v12 only reaches via its controller, and only after paying trial damage.

**Evidence & ceiling.** IceKylin's 16,720-at-900 ms proves a policy of roughly this class reaches ≈ +740 over v12. The v13 barrier result (+38 on #5) is a special case of F2/F5 played correctly from frame one.

**Risks.** Alone, it still guesses at quantitative choices (wave size W, batch size m, chunk fraction) that depend on test physics; those guesses are exactly where v10's model failed.

**Verdict: adopt — as the substrate and base policy π₀, not as the whole answer.**

### S2 — Fluid-relaxation operating-point planning (the analytic optimum, done rigorously)

**Idea.** At t=0 (and at regime changes), solve the steady-state resource-allocation problem exactly: over cyclic decode "round types" (global batch M, per-cloud sizes m_k, wave count W, chunk fraction φ), the four capacity constraints (E: 2S+dpre(M)+dpost(M); cloud k: S+dproc(m_k); UP: Σ_k latency + M·wire; DOWN: per-group latency + M·wire — all per round) define a small LP/column-generation problem whose optimum is the *fluid* throughput ceiling and the (W\*, m\*) operating point; TPOT of the operating point is its cohort period, TDR follows from the prefill path model. Choose the operating point that maximizes the exact per-test score formula; track it reactively.

**Distinct because** it derives the operating point rather than searching heuristics; it also yields **certified per-test upper bounds** (fluid throughput cap, tdr/tpot floors) — the instrument that tells us where score physically exists (e.g., whether #5's tp_UB ≈ 3.3 tok/ms is even reachable, see Appendix A).

**Evidence & ceiling.** v10's planner (+49.3) is this idea's crippled ancestor. Its known failure — 24% binding-resource accuracy — is a *model-fidelity* problem, which disappears if candidate operating points are **evaluated on the exact simulator instead of by the closed-form model** (see S3): the closed form proposes, the simulator disposes.

**Risks.** Steady-state blindness to transients (ramp, bursts, drain); irrelevant on tests dominated by them.

**Verdict: adopt — as the candidate generator and bound calculator inside the selected stack; never as a gate or veto (lessons §4).**

### S3 — In-run receding-horizon plan search on a bit-exact simulator (the core engine)

**Idea.** Maintain an internal simulator that reproduces the interactor exactly (event lattice, FIFO tie-breaks, PL interpolation, S accounting, frame coalescing). At *planning epochs* (first frames, arrival bursts, FIN surprises, phase transitions, every ~N events, endgame onset), run an **anytime search over structured plans** for the remaining run: a plan = timeline of operating-point/discipline parameters (from S2's vocabulary, spanning all historical disciplines: greedy, barrier, per-cloud waves, cross waves, latency-pack behaviors, chunk policies) + near-term explicit overrides (the next few concrete batch/hold/chunk decisions). Each candidate plan is **rolled out to completion on the simulator against the actually-observed arrival prefix**, under scenario ensembles for the unknowns (censored L_out via in-run Kaplan–Meier; arrivals: none-further + rate-continuation), and scored with the *exact* per-test score formula. Execute the incumbent plan's next actions; re-plan on new information. Endgame (remaining work below a threshold): exact enumerative search instead of heuristic rollout.

**Distinct because** it replaces *measurement* (v11/v12/v13's live trials — destructive, noisy, windowed) and *modeling* (v10 — wrong 76% of the time) with **exact counterfactual evaluation on the live test's own physics and arrivals**. It is in-run auto-tuning with a perfect fitness function; the local-bank transfer problem vanishes because nothing is tuned on the local bank.

**Evidence & ceiling.** Laggay's 6–12 s profile is this paradigm; +770 over v12 demonstrated. Budget check: total decode iterations ≤ 2·10⁵ ⇒ a full-run rollout is ~10⁶ small events ≈ 2–15 ms; a 8–10 s planning budget buys 10²–10³ *full-run* evaluations plus far more partial-horizon ones — enough for coordinate/SA search over the plan space many times per run. The policy-improvement property of rollout guarantees ≥ base policy performance wherever the simulator is faithful.

**Risks.** (a) **Simulator infidelity silently misprices everything** — the one mortal risk. Mitigation: the simulator continuously *self-validates in-run*: every predicted TDN/XDN (time, dur) is compared with the interactor's actual events; any mismatch ⇒ planning permanently off, fall back to π₀ (fail-closed, per lessons). (b) **TL overrun = new way to score 0.** Mitigation: hard wall-clock governor (planning budget ≤ 8 s, alarm at 12 s ⇒ pure reactive mode), O(1) reactive path for all 2·10⁶ frames. (c) Hidden-information bias (L_out, future arrivals): bounded by F2/F3 (stall costs are *exactly* priced without knowing L_out; pre-first-token holds are free), scenario ensembles, and re-planning at every arrival; on overload tests — where the big money is — most of the schedule executes after the last arrival, i.e., under nearly full information.

**Verdict: adopt — the core engine. This is the paradigm the plateau evidence demands.**

### S4 — Decision-time rollout arbitration (one-step lookahead menus)

**Idea.** Lighter ADP: at each structural decision, enumerate a small action menu (fire batch now vs. hold; chunk cut vs. full piece; admit vs. defer), roll each out under π₀ for a bounded horizon, pick the best. No global plan object.

**Distinct because** it searches actions, not plans; cost is orders of magnitude below S3.

**Verdict: adopt only as S3's degraded mode** (when the governor cuts the budget). Alone, its horizon myopia leaves the barrier/wave restructuring money (#5/#6) unreachable — that value lives in *whole-run* plan shape, not single decisions.

### S5 — Offline policy synthesis over a rule family (CMA-ES/GP on generated instances, regime-indexed lookup)

**Idea.** The previous candidates.md's C3: parameterize π rich, tune offline on a synthetic workload generator, ship a regime→parameters table.

**Verdict: reject as an engine.** The campaign's own strongest lesson (local ≠ official, in both directions, near-zero correlation) is precisely a refutation of generator-based tuning: the official tests' physics were never reproduced locally despite a 36-config targeted sweep. Keep the machinery only for *regression safety* (the 188-config bank) — never as the objective. S3 obsoletes this: it tunes per test, in-run, on the true physics.

### S6 — Cross-submission adaptation (submissions as experiments)

Two variants, sharply different in legitimacy and value:

- **S6a — Test-ID fingerprinting + memorized per-test decisions.** Identify each preliminary test at runtime (startup params + table hash + first arrivals) and hard-code the best-known configuration or even schedule fragments. **Reject**: worthless on the frozen finals (which decide ranking), fragile, reputationally toxic, and the 65,535-char cap forbids anything schedule-level anyway.
- **S6b — Regime-keyed configuration priors + disciplined experiment protocol.** Key tuned priors on *observable physics* (K, S, latency, bw·bytes_per_token, table shape, weight vector) — generalizes to finals by construction; and continue the existing practice of treating each submission's 22 feedback lines as experiment readouts (parameter recovery is already mature — `params22.json`/`solved.json`). **Adopt as overlay**: it seeds S3's search with per-regime starting points, and the submission protocol (bundling, negative controls, byte-stable off-switches) stays as codified in lessons_learned.

### S7 — Exactness overlay: bounds, frozen-test detection, exact subsolvers

**Idea.** (a) Per-test **reachability calculator** at t=0: fluid throughput ceiling (S2), tdr/tpot floors (F4), mapped through the score formula ⇒ certified per-test max; detects frozen tests (7 of 22 — Appendix A) so the engine takes the safe floor there and *stops risking*; (b) **exact endgame solver**: when remaining decisions ≤ threshold, DFS/DP with memoization over the simulator state, exact score objective — the drain decides the makespan tail and the worst spans, and is small enough to solve exactly; (c) **exact batch-partition DP** (O(n²) over the urgency-sorted ready set) as a subroutine wherever a batch is formed; (d) provable special-case play (single request, K=1, num_layers=1 degeneracies).

**Verdict: adopt — cheap, certifiable, and it converts the score's clamp plateaus from a search hazard into a compute saver.**

### S8 — Workload side-channel inference (F8 exploited systematically)

**Idea.** A small estimation module: censored L_out hazard (Kaplan–Meier over FINs), arrival-rate/burst model from the observed prefix, and the F8 decoders (SLO1 ⇒ mean prefill floor of the full workload; tp_base/dist_base ⇒ serial-reference constraints on ΣL_out and arrival spread). Feeds scenario weights for S3 and opening decisions (e.g., how large the first barrier wave may safely grow; when drain commitment is probably safe).

**Distinct because** no other candidate extracts information from the *scoring constants*; it is free evidence unique to this judge design.

**Verdict: adopt as a module.** Modest standalone value, disproportionate value to S3's early-run decisions where observed data is thin.

### S9 — Offline-learned policy (RL / neural, distilled to code)

**Reject.** Needs a faithful instance distribution (the campaign's proven blind spot), opaque failure modes against a zero-on-violation judge, and the 65,535-char cap strangles any nontrivial learned artifact. Nothing in the leaders' footprints suggests it (100 KB / 12 MB memory are both far too small for models worth having).

### S10 — Classical online-competitive algorithms (SRPT/cμ/primal-dual with guarantees)

**Reject as a paradigm** (guarantees target worst-case flow-time ratios, not this clamped two-component score), but **harvest the ingredients**: SRPT ordering inside prefill admission (provably minimizes mean flow time on the E-serial stage — directly the tdr numerator), cμ-style index priorities for cadence, and LP shadow prices from S2 as dispatch tie-breakers inside π₀.

---

## 4. Selection

### 4.1 The pick: **SEER — a simulator-oracle planning stack** (S1 + S2 + S3 + S7 + S8, with S4 as degraded mode and S6b as overlay)

Concretely, one architecture with five organs:

1. **π₀ — the structural base policy** (S1): score-geometry-correct, O(1)/frame, legal and live by construction. It is simultaneously: the always-available fallback, the rollout completion policy, and the fail-closed mode if the simulator ever disagrees with reality.
2. **The oracle** (S3's simulator): bit-exact replay of the interactor, self-validating in-run against every observed TDN/XDN, with the exact per-test score function on top. *Single most important component; everything else is a client.*
3. **The proposer** (S2 + S6b): fluid LP / operating-point enumeration spanning every historical discipline plus regime-keyed priors — generates few, structured, high-quality plan candidates, and certifies per-test ceilings (S7a) so search effort flows to tests with reachable score.
4. **The search** (S3): anytime receding-horizon optimization over plan timelines + near-term explicit overrides, scored by full-run rollouts on the oracle under S8's scenario ensembles; exact endgame solver (S7b) below the size threshold; budget-governed with S4 as the degraded mode.
5. **The governor & gates**: wall-clock budgets (planning ≤ 8 s, hard alarm 12 s ⇒ π₀-only), liveness invariant (never hold all machines without an in-flight event source), legality FSM in front of every emitted action, and the campaign's submission protocol (negative controls, default-on, byte-stable rollback).

### 4.2 Why this wins over each alternative

- vs. **pure S1** (IceKylin's first 16,720): S1 alone guesses quantities; SEER re-derives them per test on exact physics. SEER ⊇ S1 by construction (π₀ is S1).
- vs. **pure S3** (Laggay-shaped): unseeded search wastes its budget re-discovering structure; the proposer gives it the historical disciplines and fluid optima as starting points, and π₀ makes the worst case safe. Laggay at 11.7 s is flirting with TL death; the governor + π₀ keeps that failure mode closed.
- vs. **S2/S5-style modeling/tuning**: refuted by the campaign's own transfer evidence; retained only in roles (proposer, regression bank) where being wrong cannot veto anything.
- vs. **S6a memorization**: no value on finals, which decide ranking.
- **Why it approaches the optimal solution**: the optimal policy of this POMDP is argmax over actions of expected final score. SEER's residual gaps are exactly three, each identified and bounded: (i) hidden L_out — but stall costs are exactly priced without it (F3), pre-first-token holds are free (F2), and cloud-balance errors are bounded by K ≤ 8 with hazard-corrected re-balancing of future admissions; (ii) unknown future arrivals — re-planning at every arrival bounds the damage to inter-arrival intervals, S8 shrinks the early-run blind spot, and the dominant-headroom tests (overload regimes) execute mostly after the last arrival, i.e., under nearly full information; (iii) search suboptimality — anytime, seeded, exact at the endgame. Nothing else separates SEER from the information-theoretic optimum.

### 4.3 Score path to 16,500 (indicative, with the uncertainty stated)

Recovered per-test weights, v12 baselines, and headroom in Appendix A. The plan does **not** require winning everywhere:

| Cluster | Tests | v12 leaves | SEER mechanism | Booked (conservative) |
|---|---|---|---|---|
| Throughput restructuring | #5 (w_tp=.80), #6 (.90), #19 (1.0), #13 (.75), #22 | ~1,630 | F2-barrier/wave plans found by search; drain optimization; fluid ceilings decide how far tp can go (tp_UB may be unreachable — the bound calculator will say) | **+300** |
| Overload queueing (tdr-dominated) | #10 (.15), #15 (.45), #17 (.67), #18 (.58), #9 (.05) | ~1,060 | Prefill pipeline optimization: SRPT + chunk-lattice + link head-of-line planning, simulated exactly; backlog drain rate | **+180** |
| Mixed / moderate | #4, #8, #12, #16, #21 | ~660 | Per-test operating points from the oracle instead of blended heuristics | **+90** |
| Pure latency | #3 (w_tp=0), #7 (0) | ~580 | Interference minimization; #3 reachable only if its chunk granularity permits (unknown — bound calculator decides in-run); book #7 only | **+30** |
| Frozen (detected, protected) | #1, #2, #11, #14, #20 (+2 TBD) | ~0 real | Take the floor, zero risk | 0 |
| | | | **Total** | **≈ +600 → 16,580** |

Honesty notes: paper headroom inherits ±10% scoring-parameter uncertainty (lessons §4); the #5/#6 fluid ceilings are unknown until computed (tp_UB ≈ 3.3 / 2.1 tok/ms per the two-protocol regression, i.e., 2–3× current tp — possibly aspirational); the booked numbers assume capturing 20–50% of each cluster, versus the leaders' demonstrated ~100% ("+810"). The two existence proofs in §2.3 are the strongest feasibility evidence available.

### 4.4 What would falsify the selection, and the pre-committed response

- Simulator cannot be made bit-faithful on the 188-config bank in reasonable effort → ship π₀ + S2-proposer with S4 menus only (still expected > v12 by the #5 barrier evidence alone).
- Bound calculator proves the throughput cluster is bandwidth-capped near current tp → re-allocate the entire search budget to the queueing cluster (its mechanisms are independent).
- Official result of SEER's first submission regresses on any latency-weighted test by > 5 → per-test weight-conditional conservatism (planning only where w_tp ≥ threshold) is a one-line rollback that the architecture must support from day one.

---

## 5. Handoff

Implementation brief for the coding side: **[handoff_prompt.md](handoff_prompt.md)** (self-contained; includes asset paths, module specs, phased milestones with acceptance gates, budgets, prohibitions, and the submission protocol). Extracted statement text: `problem_statement.txt`.

---

## Appendix A — Per-test intelligence (from the v12 protocol + recovered parameters)

w_tp solved from `score = w·norm_tp + (1−w)·norm_c` per test (v12 protocol, cross-checked v13 where both exist). Frozen = bit-identical metrics across ≥ 9 structurally different submissions (lessons §3) or at exact floor. SLO/dist_base values where recovered sit in `/Users/david/Desktop/ICPC/harness/params22.json` (and `solved.json`); tp_base/tp_UB for #5: ≈ 0.023/3.33, #6: ≈ 0.022/2.11 (two-protocol regression — verify against fuller submission history in `harness/verdicts.md`).

| # | v12 pts | w_tp | norm_tp | norm_c | tp (tok/ms) | mean_tdr | mean_tpot | dist | Headroom | Class |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 500.00 | .50 | 0 | 1.000 | 0.0222 | 30 | 0 | 0 | 0 | **frozen** (single request, at floor) |
| 2 | 500.00 | .50 | 0 | 1.000 | 0.0058 | 126 | 0 | 0 | 0 | **frozen** (serial path) |
| 3 | 500.57 | .00 | .670 | .501 | 0.0045 | 1329.8 | 61.5 | 0.578 | 499? | pure latency; SLO1=842.9 ⇒ 37% interference excess; movable only if chunking granularity allows (unknown) |
| 4 | 788.77 | .30 | .426 | .944 | 0.0541 | 463.9 | 112.1 | 1.511 | 211 | mixed |
| 5 | 424.24 | .80 | .281 | .998 | 0.950 | 1498.2 | 72.5 | 3.839 | 576 | **throughput flagship**; barrier-class +38 proven (v13); v4-era tp 1.069 |
| 6 | 381.66 | .90 | .314 | .992 | 0.678 | 3103.5 | 56.5 | 5.145 | 618 | **throughput flagship** |
| 7 | 914.79 | .00 | .425 | .915 | 0.0145 | 860.1 | 65.8 | 0.342 | 85 | pure latency |
| 8 | 810.73 | .25 | .701 | .847 | 0.0124 | 1086.9 | 150.8 | 1.660 | 189 | mixed latency |
| 9 | 735.98 | .05 | .959 | .724 | 0.0044 | 5726.3 | 0 | 9.336 | 264 | latency (tdr-only; no tpot gaps ⇒ all L_out=1?) |
| 10 | 684.42 | .15 | .994 | .630 | 0.0076 | 182,522 | 101.2 | 143.99 | 316 | overload queueing |
| 11 | 500.19 | .50 | .000 | 1.000 | 7·10⁻⁶ | 3.3·10⁷ | 16,199 | 0 | ~0 | **frozen** (extreme wire; tp_UB unreachable) |
| 12 | 799.84 | .99 | .808 | .000 | 2.4·10⁻⁵ | 1.25·10⁶ | 775.8 | 5.511 | 200 | wire-bound throughput; norm_c dead ⇒ pure link pipelining |
| 13 | 725.94 | .75 | .686 | .846 | 0.0269 | 1670.2 | 75.7 | 2.596 | 274 | mixed throughput |
| 14 | 415.27 | .65 | .210 | .796 | 0.0036 | 192.5 | 187.0 | 0.177 | 0 | **frozen** (the fake-headroom serial floor — do not chase) |
| 15 | 714.82 | .45 | .982 | .496 | 9·10⁻⁶ | 1.93·10⁷ | 0 | 90.91 | 285 | overload queueing (tdr-only) |
| 16 | 972.28 | .98 | .974 | .912 | 0.0296 | 41,824 | 102.6 | 35.32 | 28 | near-done |
| 17 | 889.62 | .67 | .989 | .689 | 5.2·10⁻⁴ | 1.89·10⁷ | 33,866 | 1015.1 | 110 | overload queueing |
| 18 | 916.03 | .58 | .992 | .812 | 9·10⁻⁶ | 1.77·10⁷ | 0 | 139.6 | 84 | overload queueing |
| 19 | 918.91 | 1.00 | .919 | 1.000 | 0.687 | 168.5 | 184.6 | 2.659 | 81 | pure makespan — SLOs worthless, mega-batch freely |
| 20 | 997.39 | .38 | .995 | .999 | 0.0056 | 1250.4 | 347.4 | 0.892 | 3 | done |
| 21 | 970.31 | .50 | .992 | .949 | 0.0125 | 35,464 | 0 | 148.5 | 30 | near-done |
| 22 | 918.90 | .50 | .841 | .997 | 36.71 | 1858.0 | 8.0 | 246.6 | 81 | high-rate decode mill |

Reading: non-frozen paper headroom ≈ 3,400 (+#3's 499 if movable); the leader banked ~810 of it; the campaign target books ~600.

## Appendix B — Derivations relied on above

1. **F1**: tpot = [Σᵢ Σⱼ (e_{j+1}−e_j)] / Σᵢ(L_outᵢ−1) = Σᵢ(e_last−e_first)/Σᵢ(L_outᵢ−1). Telescoping sum; no approximation.
2. **F2**: tdr terminates at P POST completion (statement, Scoring); e₁ is the first D POST completion. No metric spans the interval between them. ∎
3. **F3**: a hold of Δ inserted anywhere strictly inside a request's token sequence shifts every later eⱼ by Δ (sequential dependency), growing that request's span by exactly Δ; the denominator is workload-fixed. ∎
4. **F4**: formulas for SLO1/SLO2 verified bit-exact on Example 1 (SLO1=30, SLO2=15) and used successfully as hard constraints in the parameter recovery of all 22 tests (harness README, `params22.json`). Treated as established.
5. **F6**: tokens sequential ⇒ last(r) ≥ start_decode(r) + rem(r)·min-period(r); makespan ≥ max_r last(r). ∎
6. **Rollout budget**: ΣL_out ≤ 2·10⁵ decode iterations ⇒ ≤ ~10⁶ simulator events per full-run rollout (each iteration = ≤ 3 tasks + ≤ 2 transfers + queue ops); at 10⁷–10⁸ simple event-ops/s: 2–15 ms per rollout. 8 s ⇒ 500–4,000 full-run evaluations, more at partial horizon.
