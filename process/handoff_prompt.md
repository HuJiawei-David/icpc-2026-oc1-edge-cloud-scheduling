# handoff_prompt.md — implementation brief for SEER (CF 2251A, target ≥ 16,500)

You are the implementation side. You are building a single-file C++ solution for Codeforces problem 2251A ("Edge–Cloud Collaborative Scheduling", ICPC 2026 Online Challenge 1 powered by Huawei), an interactive scheduling problem. The strategy side has completed the design; this brief is your contract. Read, in this order, before writing any code:

1. `problem_statement.txt` (in this folder) — the full extracted statement. Authoritative for all rules; if it conflicts with anything else, it wins. The original HTML with figures: `/Users/david/Desktop/A - Edge--Cloud Collaborative Scheduling/Problem - A - Codeforces.html`.
2. `candidates.md` (in this folder) — the design analysis. §1.2 (facts F1–F8), §4 (the SEER architecture), and Appendix A (per-test intelligence) are normative.
3. `/Users/david/Desktop/A - Edge--Cloud Collaborative Scheduling/lessons_learned.md` — campaign history. Every pitfall listed there has actually happened; the ground rules below encode them.
4. `/Users/david/Desktop/A - Edge--Cloud Collaborative Scheduling/2251A_v12s.cpp` — the current best submission (official 15,980.626). Reference for protocol I/O, legality bookkeeping, and as the rollback artifact. You are NOT grafting onto it; SEER is a fresh build (rationale: §Architecture).
5. `/Users/david/Desktop/ICPC/harness/` — the local test loop: `interactor.py` (judge replica, Example-1-verified), `README.md` (how to run; SLO recovery formulas), 188 configs in `tests/ bank/ bankR/ tiny/ bankM4/ bankM5/`, `params22.json` + `solved.json` (recovered hidden scoring parameters), `verdicts.md`/`verdicts.json` (all official per-test results v1→v13), `v9_pristine.cpp`, `minify.py`, `shim/` (macOS `bits/stdc++.h`). Prior reports if context is needed: `/Users/david/Desktop/ICPC/` (design_spec.md, iteration_log.md, round2_brief.md) and `/Users/david/Desktop/ICPC代码/` (m4/m5 reports, v10/v11 guidance).

## Mission

Implement **SEER**: a structural reactive base policy (π₀) + a bit-exact internal simulator of the interactor ("the oracle") + a receding-horizon plan search that, at planning epochs, evaluates candidate operating-point plans by rolling them out to completion on the oracle against the actually-observed arrivals, scores them with the exact per-test score formula, and executes the incumbent. Exact endgame solver below a size threshold. Everything fail-closed onto π₀.

Success = official sum ≥ 16,500 over the 22 preliminary tests, with zero zero-scored tests, and no mechanism that could not survive the frozen finals (no test-ID memorization of any kind).

## Ground rules (each one is a lesson paid for in points — violate none)

1. **Fail-closed everywhere.** Every advanced organ (oracle, planner, endgame solver) must have a detect-and-disable path that lands on π₀ mid-run without protocol damage. π₀ alone must finish every test legally.
2. **Self-validating oracle.** In-run, every interactor event (TDN/XDN timestamps and durs) is checked against the oracle's prediction for the executed prefix. Any divergence > 1e-6 ms ⇒ planning permanently off for the run (silent, no crash). A mispredicting simulator is worse than none: it misprices every plan.
3. **No live trials.** Never "try a discipline for a window and measure the real run" — that was v11/v12/v13's mistake; the judged metrics pool the whole run, so trial damage is permanent. All comparison happens inside the oracle.
4. **Models propose, never veto.** The fluid planner (S2) generates candidates and bounds; only oracle rollouts decide. No safety condition may gate a mechanism on a closed-form prediction (v10's amputation).
5. **Liveness invariant, mechanically checked.** Never respond with 0 assignments unless ≥ 1 task or transfer is verifiably in flight (future arrivals do NOT count — a lull is indistinguishable from the end of stream). A stuck state scores 0.
6. **Legality FSM in front of the wire.** Every emitted assignment passes a per-request/per-machine state machine (the "three questions": machine free? all predecessors delivered? every member exactly at this step, not in flight, not FIN?). Zero tolerance: one violation zeroes a test.
7. **Time/memory governor.** Hard budgets: planning ≤ 8 s cumulative wall-clock; at 12 s total, π₀-only mode to the end. Reactive path O(log) per frame (2·10⁶ frames possible). Memory well under 256 MB (dense tables + full event history are fine; check).
8. **Default-on, no dead code.** Every new behavior active under a default environment (the judge runs defaults). Pre-submit, prove the new path executes (probe counters), and prove the off-switch reproduces the previous submission's output byte-for-byte (that byte-exactness is the rollback and attribution mechanism).
9. **Local bank = regression + fidelity only.** Never tune to maximize bank score; never extrapolate official gains from local ones (proven uncorrelated both ways). Officially, submissions are the experiments; keep the bundling/negative-control protocol from lessons_learned.
10. **Measure only against binaries just rebuilt from exact sources.** Never a stored binary (stale-binary contamination happened once already).
11. **Size cap 65,535 chars** for the submitted (minified) file — check at every milestone with `minify.py`, not at the end. If squeezed, cut in order: probes → exotic proposer arms (keep ≥ {π₀-greedy, barrier, W-wave}) → endgame solver — never the oracle self-validation or the governor.
12. **Output format strictness**: emit the strictest accepted shape (single spaces, one assignment per line, count line first, flush once per response). On EOF/read failure: exit 0 immediately.

## Architecture (build exactly these organs; keep them separable)

**Why fresh rather than grafting onto v12s**: the oracle+planner does not fit v12's 53.5 KB in the 65.5 KB cap, and v12's five-arm live-trial controller is the exact paradigm SEER replaces. v12s remains the shipped rollback artifact and the regression reference.

### O1 — Protocol core & bookkeeping
Fast tokenized I/O (v12s's reader/writer are proven — reuse their shape); startup parse (system line, scoring line, task-time table); dense PL interpolation tables for all 6 columns precomputed over sizes 1..4096 (flat arrays; missing-value and clamp semantics exactly as stated); per-request FSM; machine/link/transfer state; the legality gate (rule 6); the liveness check (rule 5).

### O2 — The oracle (bit-exact simulator)
Event-driven replica of the interactor: tasks (S + dur occupancy), automatic transfer queueing at completion (UP/DOWN independent FIFOs; one D PRE queues per-remote transfers in increasing remote index; otherwise event order; same-response tasks in assignment-line order), transfer time = latency + 8·len·bytes_per_token/(bw·10⁶), P PROC chunk semantics (only last piece queues DOWN), frame coalescing (identical internal timestamps only), decisions only at event timestamps. Two modes:
- **Replay/validate**: consume the real event stream, predict each next event, compare (rule 2).
- **Rollout**: from a snapshot of current true state, simulate a candidate plan to completion (with scenario inputs for unknowns), return the exact final score components (tp, tdr, tpot, dist → score via the announced constants). Snapshot/restore must be cheap (flat arrays, index-based).
Milestone discipline: the oracle is correct when, on all 188 local configs driven by π₀, simulated final (score, tdr, tpot, tp, span) equals `interactor.py`'s to 1e-6 — and every intermediate event matches. Do not proceed to O5 before this gate.

### O3 — Score oracle & reachability calculator
Exact per-test score function from the announced constants. At t=0 compute: per-request prefill floors, SLO floor semantics (candidates.md F4), fluid throughput ceiling (max token rate over operating points (W, m, {m_k}, φ) under the four capacity constraints — E, bottleneck cloud, UP, DOWN), tdr/tpot lower bounds, and the mapped score ceiling. Output: which component is winnable, whether the test is at a floor (then π₀ conservative mode, planning off — free CPU and zero risk on ~7 frozen tests), and where the marginal point lives (∂score/∂tp vs ∂score/∂dist at the current operating point).

### O4 — π₀, the structural base policy (also the rollout completion policy)
Score-geometry-correct reactive rules (candidates.md §3-S1, facts F1–F8): free-waiting-room admission (pre-first-token holds are latency-free — use them as the only buffer); no-stall-after-start cadence protection; P POST priority on E when a DOWN has landed; SRPT prefill admission with link-aware release of large UP transfers on latency-weighted tests; hazard/age-based cadence priority (oldest active request presumed critical chain in throughput regimes); per-test personality from the announced weights (w_tp=1 ⇒ barrier mega-batches and ignore SLOs; w_c=1 ⇒ cadence-first, batch only within the SLO2 budget); chunked P PROC as preemption lattice (chunk count from the table's S-overhead tradeoff, not a constant); drain mode (release caps when backlog is emptying). Where a batch is formed, the O(n²) urgency-sorted partition DP picks the split. Target: π₀ standalone ≳ v12s on the bank (v9 anchor history says this is achievable; the freedom to use F2/F5 openly should close the rest).

### O5 — Proposer + plan search (the engine)
Plan = timeline of operating points (discipline ∈ {π₀-greedy, full-pool barrier, per-cloud waves, cross-cloud waves, latency-pack variants}, wave count W, batch cap M, per-cloud sizes, chunk policy φ, admission caps, drain trigger) + near-term explicit overrides (next few concrete fire/hold decisions). Planning epochs: after startup config, at arrival bursts/lulls (change-point on interarrival rate), FIN surprises (hazard update), backlog phase transitions, endgame onset — plus a low-frequency periodic fallback. At each epoch: seed with incumbent + O3's fluid optimum + regime priors; local search (coordinate moves + a small SA/LNS budget) scored by **full-run oracle rollouts** under the scenario ensemble; commit the winner; execute until next epoch. Scenario ensemble (module O6 supplies): L_out for active requests = censored hazard median + a pessimistic quantile variant; arrivals = {none-further} + {rate-continuation clone}; score = weighted mix with a worst-case guard on the dist component (latency downside is unbounded, throughput upside is capped — protect dist first on w_c-heavy tests).
Budget: per-epoch time-boxed; governor-controlled global cap (rule 7); degraded mode = one-step menus with bounded-horizon rollouts (S4) when budget is tight.

### O6 — Inference module
Kaplan–Meier/discrete-hazard estimator for L_out from observed FINs (censored by in-flight requests); interarrival model with burst detection; F8 side-channel decoders (running mean of per-request prefill floors vs SLO1; tp_base/dist_base as constraints on total workload scale) feeding scenario weights and drain-commitment confidence.

### O7 — Exact endgame solver
When (unfinished requests, remaining decisions) drop below a calibrated threshold: exhaustive DFS/DP over the oracle's state graph with memoization and score-bound pruning, exact objective. The drain decides the makespan tail and worst spans; solve it, don't approximate it.

### O8 — Probes & experiment infrastructure
Keep the probe-counter pattern from v12s (hit/act counters per mechanism, env-gated dump, trace hash). Every mechanism observable; default judge path silent.

## Build phases with acceptance gates (do not skip gates; report per phase in an iteration_log.md in this folder)

- **P0 Bootstrap**: compile v12s from source (`g++ -O2 -std=c++17 -I shim`); reproduce Example 1 bit-exact (score 500.000003 / tdr 30 / span 45 per harness README); run the 188-config bank for v12s freshly built → this table is the regression reference. Gate: bank table produced, Example 1 exact.
- **P1 O1+O4 (π₀ standalone)**: legal, live, O(log)/frame. Gate: 188/188 legal, 0 deadlocks; Example 1 exact; bank mean ≥ v9-rebuilt (672.1); no config < v12s − 25; runtime/RSS logged.
- **P2 O2+O3 (oracle + calculator)**: Gate: replay-validation zero mismatches on all 188 configs; π₀-driven rollout score = interactor score (1e-6) on all 188; reachability report per config emitted (sanity: flags ex1/t01 as floor-bound).
- **P3 O5 seed (operating-point selection at epochs, no deep search yet)**: Gate: bank total ≥ v12s total + 100 with no config < v12s − 1.5 on configs where w_c ≥ 0.5, and < v12s − 5 anywhere; worst runtime ≤ 2 s.
- **P4 O5 full + O6 + O7**: Gate: bank total ≥ v12s + 250; worst runtime ≤ 10 s incl. governor stress test (synthetic 2·10⁶-frame flood must stay reactive-safe); kill-switch drill: force an oracle mismatch → run completes on π₀ legally.
- **P5 Ship**: minify ≤ 65,535; default-env path proof (probes); off-switch byte-identity vs the intended rollback; the 7-point pre-submission checklist from `/Users/david/Desktop/ICPC/round2_brief.md` §4 adapted to SEER. First submission = SEER complete (one bundle); subsequent submissions follow the experiment protocol.

Per-config regression exception in P3/P4 gates: a loss is acceptable only if the planner's own rollout log shows it *chose* the tradeoff (simulated score of chosen plan > simulated score of v12-shaped play) — such cases are simulator-fidelity questions, investigate them as bugs first.

## Known intelligence to wire in (do not rediscover)

- Per-test w_tp and current metric baselines: candidates.md Appendix A. Recovered SLO1/SLO2/dist_base: `harness/params22.json`, `solved.json` (respect their ±10% uncertainty; the announced values arrive in-run anyway — the recovered ones are for local reasoning only).
- SLO semantics (floors) and the SLO recovery formulas: harness README — also your best oracle unit tests.
- The barrier discipline officially wins on #5-class physics (+38 proven in v13; v4-era tp 1.069 vs v12's 0.950) and loses on every local config — the canonical example of why rule 9 exists.
- ~7 tests are frozen floors (#1, #2, #11, #14 certain; #20 done; detection method = cross-version metric identity, `verdicts.md`). O3 must classify them at t=0 and switch to zero-risk play.
- The two leaders prove both halves of SEER independently: ≈16,720 is reachable with a sub-second structural policy (π₀ ceiling is high), and +770 over v12 is reachable with in-run search (Laggay, 6–12 s runtimes).

## Explicit prohibitions

Test-ID fingerprinting or any per-test memorized constants (finals are a different frozen set); live-window discipline trials; closed-form gates on mechanisms; deliberate idling without a verified in-flight event source; tuning objective = local bank score; submitting without the P5 checklist; any dependency on predicting event timestamps for *protocol correctness* (prediction is for planning only).

## Deliverables back to the strategy side

`solution.cpp` (readable) + minified submission file + `iteration_log.md` (per-phase: gate results, bank tables, probe evidence, runtime/RSS, size) + the per-config reachability report from O3 (it doubles as our first honest map of where the remaining official headroom is).
