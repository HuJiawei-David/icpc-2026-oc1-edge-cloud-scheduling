# handoff_v15.md — CONVEYOR (v15): structural rebuild on the SEER oracle. Target ≥ 16,700

*Strategy-side brief for a fresh implementation session. Date: 2026-08-26. Supersedes `handoff_prompt.md` (the v14/SEER brief) as the implementation contract; candidates.md §1.2 facts F1–F8 remain normative.*

---

## 0. Who you are, the mission, and what to read

You are the implementation side, in a fresh session with no prior context. You are building the next single-file C++ submission for Codeforces 2251A ("Edge–Cloud Collaborative Scheduling", ICPC 2026 Online Challenge 1 powered by Huawei), an interactive scheduling problem judged on 22 preliminary tests (1,000 pts each; finals are a separate frozen 20-test set — nothing may depend on test identity).

Official history: v12 = **15,980.626** → v14 (SEER) = **15,995.447** (+14.8). Leaders: **16,790 / 16,752** (as of Aug 25, still climbing). Target: **≥ 16,700**, i.e. **+705** over v14.

Read, in this order, before writing code (all paths relative to this folder, `/Users/david/Desktop/A - Edge--Cloud Collaborative Scheduling/`):

1. `problem_statement.txt` — the full statement. Authoritative for all rules; it wins every conflict.
2. This file, fully.
3. `candidates.md` §1.2 — facts F1–F8 (score geometry). Still the strategic bedrock.
4. `iteration_log.md` — the v14 build log. You are inheriting its infrastructure and its gate discipline.
5. `solution.cpp` — v14 dev source (58 KB). You will **keep** its oracle/protocol organs and **replace** its policy core (§3).
6. `lessons_learned.md` — campaign pitfalls. Every one actually happened.
7. `harness/README.md` — local loop. The harness lives at `./harness/` (any `/Users/david/Desktop/ICPC/harness/` reference elsewhere is stale). 188 configs; `interactor.py` is Example-1-verified.

Build notes that will bite you otherwise (all verified in the v14 session): compile locally with `-ffp-contract=off` (arm64 clang FMA breaks bit-parity with interactor.py; the CF judge is x86-64 where contraction can't occur). Any offline sim-vs-interactor comparison must feed the sim wire-precision inputs (`%.9f` for ALL reals) or trajectories diverge at near-tie frame boundaries. mkcfg-generated bank configs set SLO1 = serial-tdr × arbitrary slack, NOT the official zero-queue floor — so F8/F4-based mechanisms are dormant on the local bank by design and only activate officially.

## 1. The v14 autopsy — established facts (this is why v15 exists; do not repeat them)

- **A1.** Official per-test outcome: **18 of 22 tests bit-identical to v12.** Deltas: #5 +13.0, #6 +2.9, #16 +2.7, #19 **−3.8**. Worst runtime 1.6 s of 15 s; memory ≤ 9 MB of 256.
- **A2. The menu was the plateau.** v14's π₀ was implemented as v12's reactive engine minus its controller, and the plan vocabulary as v12's five arms (`PM_AUTO/BARRIER/WAVE/CROSS/GREEDY`), implemented as hold-toggles (`holdDPre`/`holdDPost`) over the same greedy core (solution.cpp ~492–694). SEER as built = "select among v12 behaviors with an exact evaluator." The v9-generation union-of-bests ≈ 16,056 had already proven that behavior space is ≈700 short of the leaders. The selector machinery worked flawlessly; there was nothing new to select.
- **A3. Evidence-gating paralysis.** Planning waits for ≥4 arrivals and pays commit margin `2.0 + 40·(1−rho)²` where rho = FIN support (~line 1079). On tests whose decisive decisions come early (throughput mills, overload drains), FIN evidence arrives after the game is decided. The overload cluster got exactly +0.0.
- **A4. Scenario-objective bug class.** #19 (w_tp = 1.0, tdr/tpot worthless) regressed −3.8: a committed plan realized lower tp while "improving" latency metrics — L_out-scenario averaging mispriced a pure-makespan test.
- **A5. What is now proven, paid-for infrastructure — KEEP IT, do not rebuild:** O1 protocol core (fast I/O, dense PL tables, legality FSM, liveness backstop), O2 oracle (replay-validation 0 mismatches on 188/188; rollout fidelity 1.4e-8; ~8 ms per full-run rollout of an R=2000 config), O3 fluid/reachability calculator, O6 Kaplan–Meier hazard, O8 probes, the time/memory governor, the fail-closed DRILL path (kill-switch drill: 188/188 land on pure π₀ with zero damage), the minify chain (v14 minified 46,603 B; cap 65,535).

Conclusion the strategy side has drawn: the oracle was the hard part and it works. The score never moved because both the base policy and the plan space were v12 re-skins. v15 is a **policy-space rebuild on top of the existing oracle**, guided by the decomposition below.

## 2. The paradigm correction — the observability decomposition

v14's root strategic error: it treated *all* planning as gated on L_out evidence. In fact the problem splits into three regimes by what is observable, and only one of them is censored:

- **C1 — Prefill/tdr is a FULL-INFORMATION deterministic scheduling problem.** Every `L_in` is announced at ARR. The entire prefill pipeline — P PRE release timing (which is the *only* UP-link admission control: the UP transfer queues the instant P PRE completes), cloud choice, chunk cuts, P POST, and how much decode to interleave during a drain — is exactly simulatable from observed state. tdr is decided here. Therefore: **plan it exactly on the oracle, replan at every arrival, with NO FIN-evidence gates and no L_out scenarios** (only future-arrival ensembles).
- **C2 — The decode steady-state operating point is a function of the OBSERVED pool, not of hidden L_out.** The throughput-optimal batching/pipelining configuration depends on the current active decode pool (N total; n_k per cloud) and the announced task-time table. L_out only determines pool *attrition*, which you watch happen. Therefore: **precompute an operating-point table f(N) at t=0 and run it as feedback control from the first decode-ready request.** No waiting for FINs, ever. (This also auto-heals attrition: as N decays, f(N) adapts — the failure mode of fixed lockstep cohorts.)
- **C3 — L_out uncertainty only prices TRANSITIONS**: when to release an accumulated pool into decode (barrier length), drain commitment, endgame shape. This — and only this — is where v14's scenario-ensemble + margin machinery belongs. Keep it there, confined.
- **C4 — Clamp-slack spending.** From the announced constants, O3 knows the exact marginal exchange rate ∂score/∂tp vs ∂score/∂dist at the current operating point. On the official tests, norm_tp is already ≈ saturated on #10 (.994), #15 (.982), #18 (.992), #21 (.992), #9 (.959): that slack is **free budget to spend on tdr via decode deferral** — F2 says pre-first-token waiting costs no latency metric at all. Conversely at w_tp ≥ 0.99 (#12, #19), latency metrics are worthless and every rollout objective must degenerate to **makespan only** (this is the A4 fix).

One more exploitable regularity, observed in the official feedback: #9, #15, #18, #21 report **mean_tpot = 0** — every request has L_out = 1, so the TPOT metric is dead and decode batching is latency-free there. O6 can detect the L_out=1 regime in-run (no second iterations ever observed); when detected, full deferral + mega-batch decode is dominant.

## 3. Architecture

**Keep byte-for-byte where possible:** O1, O2, O3 (extended per C4), O6, O8, governor, fail-closed/DRILL, minify. **Delete/replace:** the `PM_*` plan vocabulary, the rho-margin commit machinery as the primary decision maker, and the v12-shaped hold logic at the heart of `policy()`. The replacement is three engines plus one optional refiner:

### E1 — ConveyorEngine (owns decode: D PRE / D PROC / D POST, in decode-active regimes)

Continuous-batching pipeline control, replacing lockstep waves and whole-queue firing.

**Offline at t=0** (after reading the table): build the operating-point table `f(N)` for pool sizes N over a log grid (plus exact small N ≤ 16). Candidate operating points: per-cloud group size m (uniform across clouds to start), pipeline depth W ∈ {1..8}, E-grouping μ ∈ {merged D PRE across clouds, per-cloud D PRE}. For each, compute the steady-state token rate with the closed-form pipeline model (per-beat loads: E = dpre+dpost+2S at the chosen grouping; cloud k = dproc(m)+S; UP = per-D-PRE per-cloud `lat + m·wire`; DOWN = per-D-PROC `lat + m·wire`; rate limited by max resource load AND by the group round-trip when W is too shallow). **Then verify the top candidates by fixed-pool oracle micro-rollouts** (seed the sim with a synthetic pool of N actives, run ~50 cycles, measure realized rate): the oracle is the authority, the closed form only proposes — this kills the v10 model-fidelity failure mode by construction. Store argmax-rate, and for w_c-weighted regimes store argmax-rate-subject-to-period-≤-B where the per-member period ≈ N/rate and B = the tpot budget from C4 slack (B = ∞ when w_tp ≥ 0.99 or tpot is dead per the L_out=1 detection).

**Runtime invariants** (feedback control, no FIN gates):
- Identify the bottleneck resource of the current f(N) point; never let it idle while work for it exists.
- D PRE fires when the in-flight iteration count toward a cloud is below W and ≥ m ready members exist for it (or E would otherwise idle); membership is recomputed from the ready pool at every firing — **no fixed cohorts**.
- D PROC fires per cloud on landed members up to m — not automatically whole-queue; on latency regimes smaller D PROC groups release early DOWN results (a cadence lever), on tp regimes group to m.
- D POST fires when qDPost ≥ its target or when holding would idle E; never held when E has nothing else (liveness, inherited).
- Refill from the free waiting room (F2): post-P-POST requests enter the conveyor only when a slot opens; the waiting room is the only buffer.
- E-order becomes an E1/E2 output, not a constant: keep P POST > P PRE > D POST > D PRE in latency/overload regimes, but in w_tp ≥ 0.7 mill regimes where the conveyor is E-bound, decode tasks outrank P PRE. (History: a *global* decode-first order lost −1,091 officially — the regime conditioning is what makes it safe; verify per-physics with oracle rollouts before enabling.)

### E2 — PrefillPlanner (owns prefill + the decode-interleave decision during prefill-heavy phases; this is the C1 full-information engine)

At every replan epoch (each ARR burst/lull; cheap), search over a small structured plan space and score by oracle rollout to the drain horizon (continuation approximated by E1's f(N) rate), under arrival ensembles {none-further, rate-continuation}:
- **Admission order**: SRPT by simulated path cost (default), FIFO (for tp regimes) — oracle decides.
- **P PRE release timing** = UP admission control: delay a large prefill UP release when it would head-of-line-block imminent decode UP traffic (F7). This is a per-request hold decision on the event lattice, exactly simulatable.
- **Cloud choice**: min simulated completion time in the actual pipeline state (not just a load counter).
- **Chunk cuts** (P PROC pieces): cut so cloud-side gaps align with due decode D PROC slots; chunking pays S per piece — the oracle prices it.
- **Decode-deferral level** θ ∈ {full deferral, conveyor-lite, full interleave}, with release timed by C4: defer while projected norm_tp stays above its clamp minus a safety margin (computed by rollout, not by formula). On detected L_out=1 regimes: defer fully, then mega-batch.

No FIN-evidence gates anywhere in E2. Deep-overload note: the v12-inherited prefill throttle (`THROT_F=2`) exists for low-load latency protection; E2's planned release replaces it wherever E2 is active.

### E3 — TransitionPlanner (the only module allowed scenario margins)

Decisions: decode-onset for an accumulated pool (barrier length on tp-heavy tests), drain commitment (F8 stream-done signal), endgame shape (final cohort structure, W collapse), and material f(N)-override proposals when the pool forecast shifts. Reuse v14's ensemble machinery (KM median + pessimistic quantile + rate-continuation) and margins **here only**. Objective guards: at w_tp ≥ 0.99 score rollouts by makespan alone; at w_tp ≤ 0.01 by dist alone (A4 fix). Keep the endgame dense sweep; it now searches E1's parameterization.

### E4 — Refiner (build LAST, only if all gates pass with budget room)

At high-value epochs, LNS/beam over the *concrete* next-k firing decisions (hold/fire/size on the event lattice), completed by the engines, scored by full oracle rollouts, accepting only rollout-dominant moves, governor-capped. This is the template-free layer that catches whatever E1/E2's parameterization misses — the Laggay ingredient. It must be droppable without touching E1–E3.

## 4. Phase plan with acceptance gates

Gates G1/G2 are **physics gates measured against self-computed ceilings — they cannot be passed by re-skinning v12's holds.** Build the needed synthetic configs with mkcfg; measure with `interactor.py` (not the sim alone). Synthetic configs are for utilization-vs-bound measurement ONLY — tuning to local score remains forbidden (lessons: local score ≠ official score, proven both directions).

- **P0 — Baseline lock.** Rebuild v14 from `solution.cpp`; reproduce Example 1 bit-exact (500.000003 / tdr 30 / span 45) and the bank table (sum 128,122.2). This is the regression reference and the rollback artifact (`2251A_v14s.cpp` stays shipped-shape).
- **P1 — E1 + gate G1.** ≥ 6 synthetic fixed-pool decode configs spanning binding resources (E-bound, cloud-bound, UP-latency-bound, DOWN-bound, wire-bound, knee-heavy) × N ∈ {32, 256, 2000}: realized tokens/ms over the middle 80% of each run ≥ **0.9× the oracle-verified f(N) ceiling**, and ≥ **1.5× the v14 rate** on at least the configs where v14 serializes (barrier-like physics). Also: full-bank legality 188/188, 0 deadlocks.
- **P2 — E2 + gate G2.** ≥ 6 synthetic burst-overload configs with distinct binding resources: mean tdr within 10% of the best-known oracle-planned schedule for that config; on L_out=1 overload configs, the deferral/mega-batch path active (probe-verified) and tdr strictly better than v14. No w_c ≥ 0.5 bank config worse than v14 by > 1.5.
- **P3 — E3 integration + full regression.** Bank sum ≥ v14 − 30, with any loss justified by the planner's own rollout log (chosen tradeoff, not a bug); Example 1 bit-exact; DRILL kill-switch clean (lands on the reactive path legally on all 188); two full-bank reruns bit-identical (determinism); worst runtime ≤ 10 s incl. the 2·10⁶-frame flood test.
- **P4 — E4 if and only if P1–P3 gates are green with ≥ 3 s runtime headroom.** Same regression discipline.
- **P5 — Ship.** Minify ≤ 65,535 (check every phase, not at the end); default-env activation proof via probes (the judge runs defaults — the dead-code trap has been hit five times historically); off-switch (`ENG=0`) reproducing a v14-π₀-shaped path for attribution; probes silent by default; strict output shape; EOF ⇒ exit 0.

Report per phase in `iteration_log_v15.md` (gates, tables, probe evidence, runtime/RSS, size), same discipline as v14's log.

## 5. Prohibitions (inherited + new)

Inherited, all still binding: fail-closed everywhere onto the reactive path; no live in-run trials (judged metrics pool the whole run); closed-form models propose but never veto (f(N) must be oracle-micro-rollout-verified); legality FSM before the wire; liveness invariant (never 0-assign without an in-flight event source — future arrivals never count); governor (planning wall-clock budget; hard alarm ⇒ reactive-only); default-on with byte-stable off-switches; 65,535-char cap; no test-ID fingerprinting or per-test memorized constants; local bank never the tuning objective.

New for v15:
- **No FIN-evidence gate on any C1 or C2 mechanism.** E1 runs from the first decode-ready request; E2 from the first arrival.
- **No plan vocabulary consisting of v12 arm re-skins.** G1/G2 exist to enforce this structurally.
- **Objective degeneration guards are mandatory**: makespan-only at w_tp ≥ 0.99, dist-only at w_tp ≤ 0.01, in every rollout comparison.
- Frozen tests (#1, #2, #3, #11, #14; #20 done) get the O3 floor-guard posture: zero risk, zero budget.

## 6. Official ground truth to plan against (v14 feedback, 2026-08-26)

| # | pts | w_tp | norm_tp | norm_c | lever for v15 |
|---|---|---|---|---|---|
| 1 | 500.00 | .50 | 0 | 1.000 | frozen (single request; norm_tp structurally 0) |
| 2 | 500.00 | .50 | 0 | 1.000 | frozen |
| 3 | 500.57 | .00 | .670 | .501 | frozen-ish (bit-identical 10+ submissions) — do not chase |
| 4 | 788.77 | .30 | .426 | .944 | mixed; modest E1/E2 gains |
| 5 | 437.25 | .80 | .297 | .998 | **FLAGSHIP**: E1 conveyor from frame 0 + E3 onset/drain |
| 6 | 384.56 | .90 | .317 | .992 | **FLAGSHIP**: same |
| 7 | 914.79 | .00 | .425 | .915 | pure latency; small E2 gains |
| 8 | 810.73 | .25 | .701 | .847 | mixed latency; E2 |
| 9 | 735.98 | .05 | .959 | .724 | tpot=0 ⇒ L_out=1: defer + mega-batch; spend tp slack (C4) |
| 10 | 684.42 | .15 | .994 | .630 | overload: E2 exact drain + C4 slack spending |
| 11 | 500.19 | .50 | .000 | 1.000 | frozen |
| 12 | 799.84 | .99 | .808 | .000 | wire-bound tp; makespan-only objective; transfer-count economy |
| 13 | 725.94 | .75 | .686 | .846 | throughput-mixed; E1 |
| 14 | 415.27 | .65 | .210 | .796 | frozen (fake headroom — proven serial floor) |
| 15 | 714.82 | .45 | .982 | .496 | tpot=0, overload: E2 + deferral; biggest single latency prize |
| 16 | 974.94 | .98 | .976 | .912 | near-done |
| 17 | 889.62 | .67 | .989 | .689 | overload: E2 |
| 18 | 916.03 | .58 | .992 | .812 | tpot=0, overload: E2 + deferral |
| 19 | 915.15 | 1.00 | .915 | — | fix A4 (v12 had 918.9); makespan-only; E1 + endgame |
| 20 | 997.39 | .38 | .995 | .999 | done |
| 21 | 970.31 | .50 | .992 | .949 | tpot=0; small E2 gains |
| 22 | 918.90 | .50 | .841 | .997 | high-rate mill; E1 |

Expected value (honest ranges, given the leaders sit at ≈16,750–16,790): flagships #5+#6 **+250…+450** combined if their fluid ceilings permit norm_tp ≥ .5 (v4-era tp 1.069 on #5 vs v14's 1.004, and the leaders' totals, both say they do — unprovable offline); #13/#19/#22/#12 **+80…+180**; overload cluster **+120…+300**; mixed **+20…+60**. Median ≈ **+700 ⇒ ≈16,695**. One submission clearing 16,700 is roughly a coin flip; the bundle below makes the miss diagnosable and the second iteration the expected win.

## 7. Mandatory amendments (strategy review, 2026-08-26 — normative, override earlier sections where they conflict)

- **AM1 — Canary before deferral (fixes a self-confirming trap in §2/C4).** The L_out=1 detector ("no second iterations observed") is meaningless while no decode has run: full deferral blocks the FIN evidence that would refute it. Before any mega-deferral/mega-batch commitment, decode a canary cohort to first-FIN-or-second-iteration; until that evidence exists, price deferral under a pessimistic mixed-L_out scenario. Never allow a deferral policy to prevent its own evidence stream.
- **AM2 — No "free budget" shortcut.** §2/C4's slack is free only at norm_tp = 1.0 (hard clamp). At norm_tp < 1, every ms of tp sacrificed costs w_tp·1000·Δnorm_tp. All slack-spending decisions must be priced by oracle-rollout marginal-rate comparison (Δscore both sides), never by formula. This is the same bug class as A4.
- **AM3 — #3 is un-frozen.** Its entire dist is pure tdr interference at 1.58× the zero-queue floor, w_tp = 0 — the exact E2 target profile, and E2 is the first new prefill engine of the campaign ("10+ bit-identical submissions" only proved the v9 lineage plateaued). Run E2 there under the dist-only objective; potential +100…+250 at near-zero risk. §6's "do not chase" row is superseded.
- **AM4 — D1 cloud choice needs a censored-load term.** Cloud assignment at P PRE is irrevocable and its decode-side load depends on hidden L_out — the one decision C1–C3 do not cover. Add a hazard-weighted (O6) decode-load-balance term to E2's cloud choice, not just simulated prefill completion time.
- **AM5 — E4 promotion trigger.** If O3's in-run ceiling says the flagship tp ceiling is capped (reachable norm_tp < 0.5 on #5/#6-class physics), E4 (LNS over concrete firing decisions) is the pre-committed pivot and becomes a scheduled phase, not optional — it is the only remaining engine for that money (Laggay's +770 existence proof).
- **AM6 (minor) — Arrival ensembles.** Add a burst-replay scenario (repeat the most recent observed burst) to E2's {none-further, rate-continuation} ensemble on burst-shaped arrival prefixes.

Calibration note for expectations: independent review books the bundle at central ≈ +550 (range +380…+760); first-submission P(≥16,700) ≈ 25–35%, two-submission (with the regime-keyed diagnosability of §8) better than even. Do not let a 16,5xx first result trigger panic rollbacks that violate the §8 protocol.

## 8. Submission protocol

One bundle (all engines default-on, regime-keyed activation on announced physics so each test's feedback line identifies which engines acted there — attribution must be decodable from the 22 lines). Pre-committed responses: any w_c ≥ 0.5 test regressing > 5 ⇒ the weight-conditional conservatism switch (must exist from day one: gate E1's aggressive posture and E2's deferral on w_tp thresholds); any zero ⇒ rollback to `2251A_v14s.cpp`. Deliver back: `solution.cpp` (v15 dev), minified artifact, `iteration_log_v15.md`, and the G1/G2 physics-gate tables — they double as the calibration for reading the official feedback.
