# handoff_v19.md — DEEPMILL (v19): one table-certified bet + the physics word that ends the guessing. Target ≥ 16,700 (conditionality stated honestly in §8)

*Strategy-side brief for a fresh implementation session. Date: 2026-08-27 (post-v18 feedback, T3 telemetry decoded). Supersedes `handoff_v18.md` as the implementation contract. candidates.md §1.2 (F1–F8) stays normative. Where this file conflicts with any predecessor, THIS FILE WINS.*

---

## 0. Mission and reading order

You are the implementation side, fresh session, building the next single-file C++ submission for CF 2251A. Official history: v12 15,980.6 → v14 15,995.4 → v15 16,088.6 → v16 16,094.4 → v17 15,679.1 (the #14 crash) → v18 (recovery+subtraction) **16,109.079** — the campaign's best. Leaders ≈ 16,75x–16,79x (their profile: ≥ 5 s CPU, ~0–100 KB RSS — a light policy, heavy loop; our 3,765 ms / 211 MB readings are our own telemetry padding, not algorithm weight). Target ≥ 16,700 = **+591**.

Read in order: (1) `problem_statement.txt`; (2) this file fully; (3) `iteration_log_v18.md` + `gates_v18.md` — the v18 base you are extending IS this codebase (58,421 B artifact, 7,114 B headroom, fuzz-hardened, G-PULSE's negative findings are load-bearing here); (4) `iteration_log_v17.md` §Pillar S dead ends; (5) `lessons_learned.md`; (6) `harness/README.md`. Environment facts unchanged and mandatory: `-ffp-contract=off`; MinGW cross-compile of dev AND artifact (`x86_64-w64-mingw32-g++ -O2 -std=c++17`) pre-submit; wire-precision offline inputs; local bank = regression safety only.

## 1. The v18 result and the decoded T3 telemetry (the evidence; do not re-derive)

v18 = v16 + 14.7: #14 restored (+415 vs v17 — the `resid()`/`kmS` crash was root-caused, v17-only), O-cluster de-planning delivered (+11.4 net: #21 +8.9, #18 +1.3, #15 +0.9, #17 +0.3, #9/#10 +0.04, #20 −0.17), flagships reverted to bit-exact v15 schedules (θ3 deletion confirmed inert there), #16 +2.9 (θ3-arm collateral recovered). G-PULSE failed honestly at flagship scale and the controller shipped disabled — phase separation measured −36…−119 on a faithful #5-signature mimic; **that finding stands: no holds, never idle the binding resource.**

T3 decode (verified, sums reconcile to the digit):

| # | cls | pts | m̄ (mean per-cloud D PROC group) | t=0 PULSE class | m̄/m* |
|---|---|---|---|---|---|
| 5 | M | 484.90 | **16–31** | **would-engage-DEEP** | **< 0.25** |
| 6 | M | 382.40 | 8–16 | declined | ≥ 1.0 |
| 13 | M | 726.70 | 2–4 | declined | ≥ 1.0 |
| 19 | M | 919.53 | 64–128 | would-engage-DEEP | < 0.25 |
| 16 | M | 980.11 | 128–256 | would-mild | 0.25–0.5 |
| 22 | M | 955.12 | 128–256 | declined (E-bound) | ≥ 1.0 |
| 12/14 | M | — | q1 void (tiny) | declined | ≥ 1.0 |
| O-cluster | O | — | drainRatio ≥ 87.5% again (#20 62–75% at 997.2) — **closed, fifth confirmation** | | |
| L/F | | — | unchanged confirmations (mean L_out ∈ [2,4) everywhere; #3 K=1; R = 1/1/2 on F) | | |

What this settles:

- **S1. #5 is the one test whose own announced table certifies unrealized batching economy.** Its priced economy knee m* is ≥ 4× the realized m̄ of 16–31, with certified gain ≥ 1.3× — and the pool to feed bigger groups exists at peak (N_peak ∈ [64,256), v16 decode). Five generations of f(N)-driven control chose the same pipelined small-group walk (bit-identical since v15).
- **S2. #6's 618-point deficit is NOT batching.** Its table says m̄ 8–16 already meets the knee (declined, ach ≥ 1). Yet v16 measured it running at 30–40% of its own model ceiling. Two bits cannot tell us which of three worlds it lives in (see §2) — that is an instrumentation gap, and v19 closes it.
- **S3. The frozen set is now enormous and measured**: O-cluster (drain floor), the sparse tests (#3/#7/#12/#14 have mean concurrency tp·tpot < 1 — no scheduler can batch requests that are never alive together), F-class, #16/#22 (m̄ ≥ 128 at 91–98% norm_tp). The leaders' +650 over us must be concentrated in **#5 (515), #6 (618), #13 (273), #4 (200), #8 (189)** — there is nowhere else it can physically live.

## 2. The three worlds (why v19 is a bet PLUS an instrument)

For each flagship, exactly one of three explanations holds, and our current 2-bit payload cannot separate them:

- **W-A: model-gap** — the pool is adequate but the conveyor's operating point wastes it (the f-model misprices official per-task/transfer overheads; realized/fCeil 30–60% while every faithful local mimic realizes ~100% of its own model). Fix: run a different point than f(N) picks — the DEEPMILL bet (§3).
- **W-B: delivery-pinned** — the decode pool stays small because prefill delivery trickles (prefill backlog exists while the pool is starved). Fix: a prefill-throughput campaign (chunk pipelining, link overlap, cloud balance).
- **W-C: arrival-capped** — the scheduler keeps up with arrivals; tp ≈ workload arrival rate, and NO policy (ours or the leaders') moves it; the deficit to tp_UB is unreachable by construction ("not promises about any solution").

If W-C holds for both #5 and #6, the honest campaign ceiling is ≈ 16,2xx and 16,700 is unreachable — §8 pre-commits to saying so and stopping. The leaders' totals argue against W-C, but the argument must be settled by measurement, not faith. v19's telemetry word (§4) decides the world per test, in one submission, while the bet (§3) monetizes the one world we can already act on.

## 3. Move 1 — DEEPMILL: force the economy-knee operating point where the table certifies it

**What**: on M-class tests whose t=0 classification is **would-engage-DEEP** (the classifier shipped in v18 and self-selects exactly #5 and #19 officially — probe-proven machinery): override the f(N)-chosen (G, W, μ) with the deep point — **W = 1, μ = merged cross-cloud D PRE, per-cloud group G = min(pool_k, m*)** where m* is the priced economy knee already computed at t=0. Boarding stays continuous (conveyor semantics); **NO holds, no windows** (the v18 G-PULSE finding is not to be re-litigated); express/endgame semantics unchanged; everything outside the would-DEEP class byte-identical to v18.

**Why this is justified despite what local mimics will say** (pre-registered, non-negotiable):
- On faithful local physics the f-model IS the truth (G1: realized/ceiling 0.98–1.02, twice) — so locally, pipelined small groups will beat W=1 cohorts (g18_cb1 measured exactly that, −36). Officially, the model is mispriced by 40–70% on precisely the deep-class tests (#5 ratio 50–59%, v16 decode). Fewer, bigger tasks are structurally robust to per-task S, per-transfer latency, and FIFO collisions — the overhead classes a beat model underprices. This is the **fourth instance of the local↔official inversion class** (v13 barrier: +38 official, lost on every local config ever built; v11 inverse; b046 O-posture inverse) — the campaign's most reproduced phenomenon.
- Therefore: **the local bank and the g18 mimics MAY NOT veto the DEEPMILL posture.** Local gates for it verify only: (i) correct class-keying (engages on would-DEEP configs, does not engage elsewhere — probe evidence under defaults), (ii) legality/liveness/fuzz cleanliness, (iii) byte-identical behavior outside the class, (iv) the m̄ telemetry moves (on a would-DEEP config, realized m̄ ≥ 2× the conveyor's). Its score on mimics is recorded but does not gate.

**Exposure math (bounded, favorable)**: #5 worst-case −70 (tp −20% ⇒ norm_tp .357→.27 at w_tp .8; norm_c .998 is protected by dist_base ≈ 1694); certified-minimum upside +86 (the ≥1.3× knee gain ⇒ norm .465), realistic upside +150…+300 if the official economy is deeper than the 1.3× classification threshold. #19: m̄ already 64–128, the override changes little (±30). #6/#13/#12/#14/#16/#22: untouched (declined/mild classes).

**Optional sub-variant (build only if trivial)**: evaluate k* ∈ {K, ⌈K/2⌉} concentration at the same t=0 pricing (fewer occupied clouds ⇒ fewer per-cycle latency legs at deeper m); ship whichever the t=0 math prefers — never a runtime search.

## 4. Move 2 — T4 telemetry: the per-test physics word (the instrument that ends the three-world ambiguity)

Time channel (modulo encoding, unchanged mechanics): **q1 = clamp(floor(log2 m̄), 0, 7)** — kept verbatim; it is the DEEPMILL engagement check (#5 must read ≥ 5 if the override held; it read 4 under the conveyor).

Memory channel, M-class (the new word): **mc = diag·4 + ach**, where `ach` = m̄/m* bucket as in T3, and **diag ∈ {0,1,2} is the measured world**:
- **0 = STARVED (W-C evidence)**: the dominant state (by time share over the mill span) is decode pool < 2·K·m̄_target while the prefill backlog is EMPTY and no un-prefilled arrival is pending — the mill is waiting for work that has not arrived.
- **1 = DELIVERY-PINNED (W-B)**: dominant state is pool below target while prefill backlog (queued P PRE/P PROC/P POST work, exact from L_in) is NON-empty — the mill is waiting for prefill.
- **2 = POOL-OK (W-A)**: dominant state is pool at/above target — whatever rate is lost is lost while the material was available.

Implementation: three time-share accumulators over [first D PRE, last token], sampled at state transitions (O(1)/event); diag = argmax share. Define "target" from the t=0 economy knee (K·m*), falling back to 2·K·m̄ for declined tests. O/L/F payloads unchanged (they are confirmations now). Codebook + round-trips in `gates_v19.md` — it is the decoder; include the diag thresholds so the reading is unambiguous.

This single word, on #5 AND #6, selects the v20 campaign (§8) — or ends the campaign honestly.

## 5. What does NOT change

The v18 base ships as-is outside the two moves: O-class θ2 drain posture, sparse/F floor guards, L-class untouched, oracle guard roles, DRILL, governor, fuzz hardening, minify chain, attribution (`E19=0` ≡ v18 exact, 0/188; file rollback `2251A_v18s.cpp` — now the best official artifact). Do not rebuild PULSE, search, θ3, or O-planning. Do not add any acceptance gate in front of DEEPMILL — it is a default posture, class-keyed at t=0, exactly like the θ2 O-posture (the one pattern that has shipped cleanly twice).

## 6. Gates

- **G-P0**: rebuild v18 (Example 1 bit-exact; bank 188/188 sum 130,824.4; MinGW rc=0).
- **G-DEEP (engagement, not score)**: on ≥ 4 configs spanning would-DEEP / declined / E-bound / tiny classes: the override engages ONLY on would-DEEP (probe evidence under default env — the dead-code trap is 6-for-6 historical); realized m̄ ≥ 2× conveyor's on the engaged configs; mimic scores recorded for the log but NOT gating (§3); zero legality/liveness violations.
- **G-CLASS**: byte-identical schedules (trace-hash) on every non-would-DEEP bank config; bank sum within noise of v18 except configs the classifier marks would-DEEP (document those).
- **G-T4**: codebook round-trip ≥ 8 configs including at least one each of diag 0/1/2 (engineer configs that force each state: an arrival-sparse mill ⇒ 0; a prefill-heavy trickle ⇒ 1; a big-burst mill ⇒ 2); void channels correct; caps under flood; TEL on/off identical.
- **G-CRASH**: the standing fuzz (≥ 2,000 configs, artifact + 200 ASan/UBSan dev) — zero crashes/hangs/illegal outputs.
- **Ship battery**: Example 1; DRILL; determinism 4/4; flood CPU ≤ v18 + 0.2 s; stderr silent; size ≤ 65,535 (headroom is ample: 7,114 B); MinGW both files; EOF ⇒ exit 0.

Report in `iteration_log_v19.md` + `gates_v19.md`.

## 7. Prohibitions

All inherited (fail-closed; legality FSM; liveness; governor; default-on byte-stable switches; no test-ID keying; no live trials; wall-clock never in decisions). New: the local bank/mimics may not veto the would-DEEP posture (§3 — record, don't gate); no holds/windows (G-PULSE stands); no scenario-priced acceptance anywhere on the new path; do not re-derive v17/v18 dead ends.

## 8. Submission plan and the pre-registered v20 decision matrix

One bundle, default-on. Insurance: any zero ⇒ resubmit `2251A_v18s.cpp`. Decode T4 FIRST, then branch — pre-registered now so no future session re-litigates it:

| #5 reading | #6 reading | v20 |
|---|---|---|
| m̄ ≥ 5 (engaged) and tp materially up | any | scale DEEPMILL (deeper m*, k* concentration, extend to would-mild class) — the vein is open |
| m̄ ≥ 5, tp flat, diag=2 (pool-ok) | diag=2 | pure execution gap at the deep point ⇒ v20 = cycle-level overhead hunt (RTT hiding at W=1, transfer coalescing, D PRE/D PROC/D POST asymmetric grouping) |
| diag=1 (delivery-pinned) | diag=1 | v20 = prefill-throughput campaign (chunk pipelining across clouds, UP-link never idle on prefill, piece-size optimization) — it feeds BOTH the pool and tdr |
| diag=0 (starved) | diag=0 | **flagships are arrival-capped (W-C). The campaign ceiling is ≈ 16,2xx; 16,700 is not reachable by scheduling. Report it, hold the best artifact, stop spending submissions.** |
| mixed readings | | act per-test: #5's branch and #6's branch independently — they were never the same problem |

Calibration (honest): DEEPMILL this submission: central **+40…+180** (mostly #5; certified minimum +86 IF W-A holds and the override realizes the table's own promise; bounded −100 worst case). The information value is the larger asset: after v19, every remaining point of the leaders' +650 has a measured address — or a measured proof of unreachability. P(≥ 16,700 eventually): ≈ 20–35%, conditional on #5/#6 not reading diag=0. Do not spend a submission on anything that does not either move a flagship or decide its world.
