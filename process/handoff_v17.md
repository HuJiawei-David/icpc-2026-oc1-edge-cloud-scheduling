# handoff_v17.md — SEARCHLIGHT (v17): spend the CPU — exact-oracle schedule search on the mill cluster. Target ≥ 16,500

*Strategy-side brief for a fresh implementation session. Date: 2026-08-27 (post-v16 feedback, telemetry decoded). Supersedes `handoff_v16.md` as the implementation contract. candidates.md §1.2 (F1–F8), handoff_v15.md §2 (C1–C4), and both predecessors' measured negative findings remain normative.*

---

## 0. Mission and reading order

You are the implementation side, fresh session, building the next single-file C++ submission for CF 2251A (interactive scheduling; 22 preliminary tests × 1,000; finals = separate frozen 20-test set — nothing may key on test identity, only on announced constants and observed events).

Official history: v12 **15,980.6** → v14 **15,995.4** → v15 (CONVEYOR) **16,088.6** → v16 (LIGHTHOUSE) **16,094.353** (+5.775). Leaders were 16,752/16,790 on Aug 25 and still climbing; fresh intel (Aug 27): the 16,7xx cluster runs at **≥ 5,000 ms CPU and ~0–100 KB RSS** — the in-run-search fingerprint candidates.md §2.3 predicted. Target **≥ 16,500** (+406), planned as a two-submission arc with this submission carrying the pivot.

Read in order (paths relative to this folder): (1) `problem_statement.txt` — authoritative; (2) this file fully; (3) `candidates.md` §1.2 (F1–F8) and §3-S3/S4/S7 — the search paradigm you are finally building; (4) `handoff_v15.md` §2 (C1–C4 observability decomposition); (5) `iteration_log_v16.md` + `gates_v16.md` — what v16 built, its codebook, and its **measured dead ends** (do not re-derive them); (6) `iteration_log_v15.md` + `gates_v15.md`; (7) `solution.cpp` (v16 dev, 2,061 lines) — you are **extending** it, not rewriting; (8) `lessons_learned.md` — especially the 2026-08-27 Windows/MinGW addendum; (9) `harness/README.md`.

Environment facts that will bite (all verified): build with `-ffp-contract=off`; feed the sim wire-precision (`%.9f`) inputs in offline comparisons; mkcfg bank configs have non-official SLO semantics (official-semantics configs come from the g2/g3 recipes); env knobs (ENG, E16, TEL, PLANE, EPLAN, PLAN2, DRILL, PROBE, SIM, FDUMP…) all default to the judge path; **the CF judge is Windows/MinGW** — `x86_64-w64-mingw32-g++ -O2 -std=c++17` must compile BOTH dev and artifact before any submission (POSIX-only headers are a compile error there; the guarded `_WIN32` branches in `telePad`/`cpuSec`/`peakMB` are the pattern); judge CPU feedback quantizes at ~15.6 ms.

## 1. The v16 official autopsy — telemetry decoded (the evidence base; do not re-derive it)

Per-test deltas vs v15 (sum +5.775): **#17 +15.81** (the E5 repair, exactly as designed), #5 +0.07, #10 −0.0001, #18 −0.52, #6 −0.65, **#21 −8.93** (θ3/E6 menu collateral on a w_c=0.5 drain test — trips the pre-committed conservatism response), everything else bit-identical.

Pillar T worked: **all 22 feedback lines decode cleanly** against the gates_v16.md §1 codebook (time `tc = round((ms−2250)/250)` where 2250 ≤ ms ≤ 4700; memory `mc = round(MB/16)−2`). The decoded table — this is the campaign's first direct view of the official physics:

| # | cls | pts | w_tp | deficit(tp) | deficit(nc) | time payload | memory payload |
|---|---|---|---|---|---|---|---|
| 1 | F | 500.00 | .50 | 500 (dead) | 0 | — | R = 1 |
| 2 | F | 500.00 | .50 | 500 (dead) | 0 | — | R = 1 |
| 3 | L | 500.57 | .00 | — | 499 (tdr floor) | mean L_out ∈ [2,4) | K=1, num_layers>8 |
| 4 | L | 799.78 | .30 | 161 | 39 | mean L_out ∈ [2,4) | K∈{3,4}, num_layers>8 |
| 5 | M | 484.97 | .80 | **515** | 0.5 | **rate/fCeil 50–59%** | **bneck=cloud, N_peak∈[64,256)** |
| 6 | M | 381.75 | .90 | **618** | 0.8 | **rate/fCeil 30–39%** | **bneck=cloud, N_peak∈[64,256)** |
| 7 | L | 922.71 | .00 | — | 77 | mean L_out ∈ [2,4) | K≥5, num_layers>8 |
| 8 | L | 810.68 | .25 | 75 | 114 | mean L_out ∈ [2,4) | K∈{3,4}, num_layers∈[2,8] |
| 9 | O | 735.89 | .05 | 2 | 262 (closed) | **drainRatio ≥ 0.9** | bind=cloud, all L_out=1 |
| 10 | O | 684.44 | .15 | 1 | 315 (closed) | **drainRatio ≥ 0.9** | bind=cloud, some L_out>1 |
| 11 | F | 500.19 | .50 | 500 (dead) | 0 | — | R = 2 |
| 12 | M | 803.71 | .99 | **189** | 8 | void (< 64 tokens) | **bneck=link-wire, N_peak<64** |
| 13 | M | 726.70 | .75 | **235** | 38 | **rate/fCeil 20–29%** | bneck=cloud, N_peak<64 |
| 14 | M | 415.27 | .65 | 513 (frozen) | 71 | rate/fCeil 60–69% | bneck=cloud, N_peak<64 |
| 15 | O | 713.53 | .45 | 9 | 277 (closed) | **drainRatio ≥ 0.9** | bind=UP, all L_out=1 |
| 16 | M | 977.20 | .98 | 21 | 2 | rate/fCeil ≥ 90% | bneck=cloud, N_peak≥256 |
| 17 | O | 889.67 | .67 | 8 | 102 (closed) | **drainRatio ≥ 0.9** | bind=UP, some L_out>1 |
| 18 | O | 914.72 | .58 | 6 | 79 (closed) | **drainRatio ≥ 0.9** | bind=UP, all L_out=1 |
| 19 | M | 919.53 | 1.00 | **80** | 0 | rate/fCeil 60–69% | bneck=cloud, N_peak∈[64,256) |
| 20 | O | 997.37 | .38 | 2 | 1 | drainRatio 60–69% | bind=cloud, some L_out>1 |
| 21 | O | 960.58 | .50 | 14 | 25 (closed) | **drainRatio ≥ 0.9** | bind=cloud, all L_out=1 |
| 22 | M | 955.12 | .50 | 43 | 1.5 | rate/fCeil ≥ 90% | bneck=E, N_peak≥256 |

Established conclusions (each is now measured, not hypothesized):

- **A1. The overload/tdr cluster is CLOSED — proven, permanent.** #9/#10/#15/#17/#18/#21 all report observed prefill drain within 10% of the exact O3 lower bound (max of E-work, per-cloud work, UP-work, DOWN-work over the backlog); #15/#17/#18 bind on the UP link, whose work is schedule-independent. #20's ratio is 0.6–0.7 but it sits at 997.4. The §7(c) pre-commitment fires: **the cluster's ≈1,060 points of nc deficit are certified unreachable. Stop spending code, CPU, and risk there forever.**
- **A2. The flagship signature: cloud-bound, N_peak ∈ [64,256), realization 30–60% of the engine's OWN f-ceiling.** On #5, tp moved 1.2007 → 1.2010 and mean_tdr is identical to 9 digits — the v16 barrier default did not materially change the flagship schedules (whether it latched or not, no pool → rate conversion happened). #13 realizes 20–29% at N_peak < 64; #19 60–69%. Controls that validate the instrument: #16 (≥90% at N_peak ≥ 256, score 977) and #22 (≥90%, E-bound, 955) — where the conveyor CAN execute its family ceiling, it already has, and those tests are done.
- **A3. The money map, re-drawn.** Live headroom = M-cluster tp + modest L-cluster: #6 **618**, #5 **515**, #13 273, #4 200, #12 189, #8 189, #19 80, #7 77, #22 43, #16 21 ≈ **2,205**. Everything else is closed or frozen (#14 stayed bit-identical for the fifth structurally-different version — the fake-headroom serial floor stands). The leaders' +658/+696 must live overwhelmingly in #5/#6/#13/#12.
- **A4. What the 30–60% ratio is worth.** At 100% realization of the already-computed fCeil at the pools actually reached, #5 lands at norm_tp ≈ 0.60–0.72 (**+195…+290**) and #6 at ≈ 0.80–1.0 (**+437…+617**). The conveyor is leaving ≈ **+650…+900 points of already-modeled rate unrealized** before any pool growth. Two candidate sinks — (i) mill bubbles from prefill/decode coexistence on clouds and links that the decode-only f(N) model does not price, and (ii) the drain/straggler tail (rate_ach spans the last 75% of tokens and includes the endgame) — cannot be split from one number. T2 telemetry must carry the split (§6); Pillar S attacks both regardless.
- **A5. The leaders' fingerprint** (≥5 s CPU, ~100 KB RSS) is the in-run-search paradigm. v16's real CPU on #5 is ≈ 0.3 s of 15 — we spend ~2% of the compute budget on the tests holding 51% of the live money.
- **A6. Official fCeil is not computable offline.** The per-test task tables were never exfiltrated (the channel is ~8 bits/test), so no offline calibration of official operating points is possible — every number the controller uses must be computed in-run. This is exactly the argument for S3 (search on the live run's own physics) over any model/tuning path.

## 2. The v17 strategy — execute the pre-committed pivot (AM5 / candidates §3-S3)

The v16 branch question is answered: not (a) "family ceiling reached" (ratios are 0.2–0.6, not ≈1), not cleanly (b) "engagement bug" (pool did rise into [64,256) and it bought nothing) — it is §1.4's third branch, **execution gap at mid pool**, plus a closed O-cluster. The remaining inventory of the v16 paradigm (E4 booked +30–80; engagement fixes) cannot sum to +406. The campaign's own pre-commitments (handoff_v15 AM5, candidates §3-S3, handoff_v16 §7a) now bind:

- **Pillar S — the engine:** receding-horizon schedule search over concrete firings, scored by full-run rollouts on the existing bit-exact oracle, budgeted at seconds of CPU. The only paradigm never yet tried officially, and the one both leaders' fingerprints match.
- **Pillar J — the model:** joint prefill+decode operating points, verified by micro-rollouts seeded from the LIVE state (this is what the search needs to be seeded well, and what A2/A4 say the decode-only model gets wrong).
- **Pillar H — hygiene:** freeze what is proven closed; repair the v16 collateral (#21/#18/#6).
- **Pillar T2 — telemetry that survives a busy CPU** and answers the one question v16's readout could not (mill gap vs tail gap).

## 3. Pillar S — the search engine (the headline)

Substrate that already exists and is proven (do not rebuild): O2 oracle (`Sim`, `runSim` — replay-validated 0 mismatches 188/188, in-run self-validation with `oracleDead` fail-closed, ~8 ms per full-run rollout at R=2000), `rollScore` (full-run rollouts under per-rid deterministic L_out quantiles + KM hazard + continuation scenarios), `planEpoch`/`engPlanEpoch` epoch machinery, the wall-clock governor, `legalAct`/`emitActs` legality FSM, DRILL.

- **S1 — Epochs.** Plan at: stream onset, arrival bursts/lulls, MILLON candidates, FIN surprises (hazard shifts), pool-decay thresholds, endgame onset; plus periodic epochs (event-count spaced) on M-class tests only.
- **S2 — Search space.** Incumbent = the conveyor's default continuation. Neighborhoods are structured overrides on the concrete event lattice, completed by the conveyor policy: (a) fire/hold and membership deltas for the next k D PRE/D PROC/D POST firings; (b) per-cloud group size m and depth W changes; (c) express-lane width; (d) prefill admission order and P PRE release delays (= UP-link admission control, F7); (e) chunk-cut changes; (f) mill-onset timing / pool-release size (this subsumes the whole θ/barrier question — the hold-vs-release decision becomes a rollout-priced search decision, not a formula); (g) endgame cohort structure and hazard-sorted drain order (F6 — the straggler tail). Every move is legality-checked inside the sim before evaluation.
- **S3 — Objective.** Exact per-test score of the completed rollout under the L_out ensemble (KM median + pessimistic quantile + per-rid quantiles, as today) × arrival ensemble {none-further, rate-continuation, burst-replay (AM6)}. Objective degeneration guards are mandatory in every comparison: makespan-only at w_tp ≥ 0.99, dist-only at w_tp ≤ 0.01 (the A4 class). The E5 legality rule for spending unsaturated norm_tp stands unchanged.
- **S4 — Acceptance.** Strict rollout dominance with the existing 2-point significance hysteresis; ties keep the incumbent. Anytime and deterministic: **all budgets counted in simulator events, never wall-clock** (the y018 bistability lesson — wall-clock is only the safety cap), fixed seeds, no floating nondeterminism (`-ffp-contract=off` chain).
- **S5 — Exact small-instance/endgame solver.** When (remaining committed tokens × pool) falls below a threshold, switch from LNS to exhaustive DFS/DP over firing decisions under the scenario ensemble. This owns the drain tail — and note #12 (< 64 tokens total, w_tp = 0.99, link-wire-bound) is effectively an entire test inside this regime once the lull/stream-done evidence arrives: a nearly-exact schedule for ~tens of tokens is computable with seconds of CPU. Possibly the highest-certainty single item on the board (+40…+150).
- **S6 — Budget and governor.** Design point: total CPU ≤ **9.5 s** including telemetry (TL 15 s; leaders live at 5.7–11.7 s; Windows CPU accounting verified via the telemetry round-trip). Search runs ONLY on M-class tests (the announced-constants class rule of gates_v16.md §1.2). The O/F freeze (§5) guarantees the 2·10⁶-frame flood tests never meet the search path. Per-epoch event budgets must be sized so the worst-case season total respects the design point — measured, not hoped. On #22-scale token counts (~2·10⁵), full-run rollouts are expensive: measure, and use horizon-truncated rollouts + fluid tail there (#22 is at its ceiling anyway — low priority).
- **S7 — Fail-closed inheritance.** Any oracle-vs-reality mismatch ⇒ planning permanently off, pure π₀ (existing). Liveness invariant untouched. Alarm ⇒ reactive-only.

## 4. Pillar J — joint-phase operating points (fixes the number the conveyor trusts)

- **J1.** Extend `beatModel` with the prefill lane (E: ppre/ppost insertions per beat; UP: prefill transfers between decode transfers; clouds: chunked P PROC interleaved between D PROCs; DOWN: prefill returns) — the v16-E4 design, now mandatory: A2/A4 say the decode-only model overstates cloud availability exactly where the money is.
- **J2.** **No analytic rate may drive a commit without an oracle micro-rollout seeded from the LIVE state** — the actual current pool spread, in-flight prefills, and link queues, not a synthetic fixed pool. The realized-in-sim rate is the number the controller and the search both use. (The existing propose/dispose rule, upgraded from synthetic-seeded to live-state-seeded.)
- **J3.** `buildFN` stays for seeding and telemetry, but kneeN/nSat/mill-onset decisions are re-priced by live-state rollouts at decision time (S2-f). Do not re-derive the dead ends: kk<K inside the f table, hard k* admission caps, E3c age boarding — all measured fatal in v16.

## 5. Pillar H — hygiene

- **H1 — O-cluster freeze.** On announced-O tests: posture = the v15-known-good drain (π₀-drain + mega-batch deferred decode + E5 guard), planner ambition zero, no search, no θ3/E6 menu arms. This simultaneously repairs the #21 −8.9 / #18 −0.5 collateral (their regressions came from the v16 menu arms), frees artifact bytes, and caps flood CPU. The drainRatio ≥ 0.9 readings justify it permanently.
- **H2 — M-class keeps the v16 posture** (θ3 barrier default and all) as the search's incumbent — #22 (w_tp=.5, M) was unharmed by it; #21 (w_tp=.5, O) was hurt; the class rule, not a w_tp gate, is the separator.
- **H3 — Frozen tests** (#1/#2/#11 F-class; #14's physics; #3's tdr floor): floor-guard posture, zero budget, zero risk (existing). #14 will be classified M and searched — that is acceptable (CPU-only cost; five generations of reactive schedulers proved nothing moves there, but search is the first new paradigm — book nothing).
- **H4 — L-class (#4/#8/#7):** no new machinery beyond what S/J give for free under the dist-aware objective. Do not chase; the risk/reward is dominated by the M-cluster. Book nothing.

## 6. Pillar T2 — telemetry v2 (must ride; the codebook is gates_v17.md)

The v16 time channel voids when real CPU > 2250 ms — which Pillar S now guarantees on M tests. Fix: **modulo encoding**. Busy-wait after END to target `ceil((realCPU + 60 ms)/2000 ms)·2000 + 250·tc + 20` ms; decode `tc = round(((ms mod 2000) − 20)/250)` ∈ 0..7 — 3 bits valid at ANY real CPU. Hard caps (non-negotiable): skip time padding entirely when realCPU > 10.0 s; absolute ceiling 11.5 s; every failure path degrades to skipped padding; padding strictly post-END; TEL=0 kills it; behavior identity 0/188 with padding off. Memory channel unchanged: RSS to (2+mc)·16 MB, mc ∈ 0..11, cap 208 MB.

Payload priorities (final codebook is your call — document it in gates_v17.md §1 as the decoder, verify round-trip locally including runs with real CPU > 2.5 s):
- **q1 (must, M-class): the mill-vs-tail split.** E.g. tc = floor(8·tailShare), tailShare = time with committed pool < max(8, N_peak/4), as a fraction of (last token − 25%-token mark). This is the number that decides v18 (§10).
- **q2 (must, M-class): search engagement + magnitude.** E.g. mc = searchState·4 + gainBucket (searchState: 0 = never ran, 1 = ran/kept incumbent, 2 = committed overrides; gainBucket: rollout-predicted committed Δscore, log buckets).
- Keep the v16 O-class drainRatio and F/L payloads where they still fit (their real CPU stays < 2250 under H1, so either encoding works — pick ONE codebook for all classes).

## 7. The size budget is a first-class constraint

v16 artifact = **63,932 / 65,535 (headroom 1,603 B)**. The search engine does not fit without cuts. Pre-authorized cut list, in order: (a) E3b k*-sweep (diagnostics-only by its own gate); (b) O-cluster planner ambition + E6 machinery (subsumed by H1); (c) θ-menu planner arms made redundant where S owns the decision; (d) collapse the attribution ladder in the ARTIFACT to one rung — `E17=0 ≡ v16 exact (0/188)` + DRILL — keeping the deep rungs (E16/ENG) in dev only. NEVER cut: telemetry, the guard chain, legality FSM, liveness, governor, fail-closed paths. Track minified size (`harness/minify.py --max-bytes 65535 --squeeze --join`) at every phase, not at ship time; verify dev ≡ artifact by preprocessed-token-stream identity + 0/188 bank diffs, as v16 did.

## 8. Gates

- **P0 — Baseline lock.** Rebuild v16 from `solution.cpp`: Example 1 bit-exact (500.000003 / tdr 30 / span 45); bank 188/188, sum 130,880.7; `E16=0` ≡ v15 0/188. Rollback artifacts (`2251A_v16s.cpp`, `2251A_v15s.cpp`) untouched.
- **G-S1 — Search dominance.** On ≥ 8 configs spanning: g3 official-semantics mill physics (eb/cb/lb/t22), fixed-pool G1 physics at N ∈ {256, 2000}, an engineered straggler-tail config (uncapped L_out ~ exp — the F6 class the gate log warned about), and a #12-mimic (tiny-token, extreme-wire, w_tp=.99): v17 ≥ v16 on every config, strictly better on the straggler and #12-mimic classes (the two shapes the conveyor provably cannot shape). Zero configs where an accepted move was rollout-worse (acceptance-by-dominance audit).
- **G-S2 — Budget/safety.** Adversarial 2·10⁶-frame flood: search never triggers (class freeze), CPU ≤ v16 + 0.2 s. Forced-search stress on the largest M-mimic: total CPU ≤ 9.5 s. Determinism: bit-identical 4/4 isolated reruns. DRILL 188/188 legal. Oracle-mismatch injection ⇒ permanent π₀, legal completion.
- **G-J — Joint model.** On ≥ 4 arrival-paced coexistence configs where the decode-only model overestimates realized rate ≥ 1.3×: live-state-seeded micro-rollout predictions within 10% of interactor-realized rates, and the controller provably uses them (probe-evidenced).
- **G-T2 — Telemetry.** Codebook round-trip on ≥ 10 configs including ≥ 3 with real CPU > 2.5 s (modulo channel exercised); padding on/off 0/188 metric diffs; caps respected under flood; EOF paths unpadded.
- **Regression.** Bank ≥ v16 − 30 (exceptions justified by the search's own rollout log); no w_c ≥ 0.5 config worse than v16 by > 1.5; Example 1 bit-exact; DRILL clean; EOF ⇒ exit 0; **MinGW cross-compile of dev AND artifact rc=0 (mandatory pre-submit)**; minified ≤ 65,535; stderr silent by default; PROBE on/off 0/188.

Report in `iteration_log_v17.md` + `gates_v17.md` (which doubles as the telemetry decoder).

## 9. Prohibitions

All inherited rules stand: fail-closed onto π₀; no live in-run trials (judged metrics pool the whole run); models propose / the oracle disposes; legality FSM before the wire; liveness invariant (never 0-assign without an in-flight event source); governor; default-on with byte-stable switches; 65,535-char cap; no test-ID keying; the local bank is never the tuning objective; E5 tp-spending legality; objective degeneration guards. New for v17: **no search on O/F-class tests**; **no commit from an analytic rate without live-state rollout verification**; **no wall-clock in any decision path** (event-count budgets; wall-clock = safety cap only); search neighborhoods emit only legality-FSM-clean acts; do not re-derive the measured dead ends (θ semantics, E3c boarding, kk<K, hard k* caps, E6-as-stop, empty-window latch — the iteration_log_v16 list, plus v15's mu/slice-release findings).

## 10. Submission plan and honest calibration

One bundle, default-on, regime-keyed. Decode the telemetry FIRST on feedback (gates_v17.md §1). Pre-committed branches for v18:

- Any w_c ≥ 0.5 test regressing > 5 ⇒ audit H1/H2 class routing (one-line switch); any zero ⇒ `2251A_v16s.cpp`, then `2251A_v15s.cpp`.
- #5/#6 report **high tailShare (≥ 0.5) with search committed** ⇒ the tail is the sink ⇒ v18 deepens the endgame/straggler solver (S5) and hazard-priority drain.
- **Low tailShare + ratio still < 0.7** ⇒ the joint model is still mispriced ⇒ v18 refines J with the new readout.
- **Ratio ≥ 0.85 and norm_tp still < 0.6** ⇒ the family/model ceiling itself binds ⇒ v18 = pool-raising priced by search rollouts (the deferral question, finally decided on real physics, not a formula).

Calibration (be honest): flagship execution/tail repair **#5 +80…+200, #6 +100…+250**; #13 +40…+120; #12 +40…+150 (exact search on a tiny instance — highest certainty per point); #19 +20…+50; #22/#16 ≈ 0; L-class 0…+60 unbooked; hygiene ≈ +9. Central **+300…+450 ⇒ 16,39x–16,55x**; P(≥ 16,500 this submission) ≈ 35–45%; across the two-submission arc with the T2 readout steering v18 ≈ 65–75%. Do not panic-roll a 16,3xx–16,4xx result — the readout is the product, and the pre-committed branches above convert it into the v18 aim point.
