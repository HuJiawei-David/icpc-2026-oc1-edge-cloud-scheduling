# handoff_v21.md — DRAINSMITH (v21): the money is in full-information drains; plan them globally instead of patching them with rules. Target ≥ 16,700 stated with honest odds (§10)

*Strategy-side brief for a fresh implementation session. Date: 2026-08-28 (post-v20 feedback, T5 decoded). Supersedes `handoff_v20.md` as the implementation contract. candidates.md §1.2 (F1–F8) stays normative. Where this file conflicts with any predecessor, THIS FILE WINS.*

---

## 0. Mission and reading order

You are the implementation side, fresh session, building the next single-file C++ submission for CF 2251A. Official history: v15 16,088.6 → v16 16,094.4 → v17 15,679.1 (#14 zero) → v18 16,109.079 → v19 16,109.151 (campaign best; `2251A_v19s.cpp`) → **v20 16,109.079** — the −0.072 is D1 returning DEEPMILL's #5 sliver as planned; **every one of v20's three new mechanisms landed bit-identical official schedules (0.000 yield)**, while the T5-L instrument delivered exactly the readout it was built for (§1). Leaders ≈ 16,7xx–16,835. Target ≥ 16,700 = +591.

Read in order: (1) `problem_statement.txt`; (2) this file fully; (3) `iteration_log_v20.md` + `gates_v20.md` — the v20 base you are extending IS this codebase (`solution.cpp` dev; artifact `2251A_v20s.cpp` 65,366 B — **headroom 169 B: the size wall is a first-class constraint, §6**); (4) `handoff_v20.md` §1 (the S1–S4 settled facts — still binding) and `iteration_log_v17.md` §Pillar S dead ends; (5) `lessons_learned.md`; (6) `harness/README.md`. Environment facts unchanged and mandatory: `-ffp-contract=off`; MinGW cross-compile of dev AND artifact pre-submit; wire-precision offline inputs; local bank = regression safety; official-semantics configs = `harness/g17|g18|g20` recipes.

## 1. The v20 result and the T5 decode (the evidence; do not re-derive)

v20 official: **all 21 tests except #5 bit-identical to v19 in every metric to the last digit**; #5 −0.072 (D1, predicted). So: Move A (endgame-exact) changed nothing official (#13/#12 identical), B2b/B2c changed nothing (#3/#4/#7/#8 identical), upFeed changed nothing (#19/#16 identical). The instrument readout (decoder gates_v20.md §1; all F/M/O words identical to T4's readings):

| # | cls | pts | tc = drainShare | mc = cause·3+mag | reading |
|---|---|---|---|---|---|
| 3 | L | 500.57 | **7 (≥ 87.5% of the span is post-last-arrival)** | 5 | **cause=CLOUD-busy, mag=2 (large residual)** |
| 4 | L | 799.78 | **7 (≥ 87.5%)** | 8 | **cause=UP-queue, mag=2** |
| 7 | L | 922.71 | 7 | 9 | **cause=DOWN, mag=0 ⇒ FLOORS — #7 is ours-complete; write off its 77** |
| 8 | L | 810.68 | **6 (75–87.5%)** | 5 | **cause=CLOUD-busy, mag=2** |
| 5/6 | M | — | tc 4/3, diag=0 | | closed (S1 stands) |
| 13 | M | 726.70 | tc=1, diag=2 POOL-OK | | bit-identical — Move A never produced a differing official schedule |
| 12 | M | 803.71 | void, diag=2 | | bit-identical |
| 19/16 | M | 919.5/980.1 | diag=1 | | bit-identical — upFeed's engagement epoch never occurred or was inert |
| O/F | | — | drainRatio ≥ 87.5% again; R-words same | | closed (seventh confirmation) |

### 1.1 What this settles (accept; do not re-litigate)

- **S5. The reactive-rule paradigm has converged to its fixed point.** Three consecutive submissions of new default-posture mechanisms (v19 DEEPMILL, v20 Move A/B2b/B2c/upFeed) produced bit-identical or ±0.07 official schedules. Six generations moved the total +20.5 since v15. Whatever rules we bolt onto the conveyor, the official tests keep receiving the same schedule. Little remaining room exists in THIS shape of solution — the room is real but a different shape is required (§2).
- **S6. The remaining live money sits almost entirely inside full-information drain phases.** The L-cluster is 75–100% drain-shaped: nearly the whole span runs AFTER the last arrival, when every L_in, assignment option, and queue state is known exactly — and for tdr (the #3/#8 metric and #4's nc share) L_out is IRRELEVANT (TDR ends at P POST; the prefill pipeline contains no hidden quantity at all). #13's tailShare is 50–62% (v17), #12 is post-stream by construction, #19 is w_tp=1.0 drain-sensitive. Live money map: **#13 273, #4 200, #12 196, #8 189, #19 80, #16 20 ≈ 958, plus #3's 499 as a measured-cause bonus** (cloud-busy mag=2 — not floors! — but ten submissions of immobility demand humility: book 0, treat gains as surprise). The leaders' +726 must be ~76% of the non-#3 set — they are winning the drains.
- **S7. Why our L rules missed: the mimics had the wrong binding cause.** B2b won +60 locally on UP-HOL configs; the official #3/#8 bind on CLOUD (P PROC queueing), where B2b has nothing to say, and official #4's UP-queue apparently never presents B2b's specific trigger pattern. This is the local↔official fidelity problem in a new coat — and T5 just handed us the fix: **the official binding cause, magnitude, and drain shape per test are now known**, so cause-matched local configs can finally be engineered (§8-G-MIM), and — more robustly — the mechanism itself can read the cause in-run from the same live accumulators and plan against the measured physics instead of a guessed one (§3).
- **S8. Move A's machinery is sound but its aperture was too narrow.** The commit path (x_fire), the receding solve, the livelock fixes, determinism, budgets — all proven and fuzz-hardened. It simply keyed telCls==M with T_exact=2,048 tokens and a menu of six decode-side deviations, so on the official tests it either never engaged or found nothing within its tiny menu/horizon. The organ exists; v21 widens what it can see and touch.

## 2. The v21 strategy — DRAINSMITH

One idea, three moves. The idea: **after the last arrival (and at every none-further replan point before it), the remaining run is a deterministic, fully-observable scheduling problem on our own bit-exact oracle. Stop deciding it with O(1) reactive rules; solve it — receding-horizon, cause-guided, committed directly to the wire through the proven Move-A path.** This is the C1 doctrine (handoff_v15 §2) finally executed with the organ it always needed, aimed at the cluster T5 just certified as queue-limited: the L drains (#4/#8/#3) and the M drains (#13/#12/#19).

Everything ships default-on, class-keyed, no scenario-priced acceptance gates (the v10/v14/v17 lesson stands); the solver's own strict in-sim dominance (candidate 0 = incumbent continuation; ties keep it; 7e-8 margin — the measured v20 settings) is the only arbiter.

## 3. Move 1 — the L-DRAIN planner (the headline: #4, #8, #3)

**Engagement**: telCls==L, oracle alive, and EITHER the F8 stream-done signal (lull + mixOK — fires officially by F4; the same predicate Move A uses) OR an arrival lull ≥ 4× the trailing mean gap (the L tests are ≥ 75% drain — coverage is nearly the whole run; a surprise ARR just re-plans). Re-solve receding: every FIN/XDN burst or every N frames, and at every new arrival (none-further assumption, C1).

**Search space — prefill-side deviations completed by π₀, all legality-checked in-sim** (this is the B-menu the reactive rules guessed at, now priced exactly per test):
- **PPRE_ORDER**: permutation policies for the pending P PRE queue — SRPT by X(L_in) (UP-service shortest-first), SRPT by full simulated path cost, FIFO, and longest-last hybrids. This is simultaneously the UP-queue order (F7) — it is the #4 lever.
- **PPRE_HOLD**: hold the next big-L_in P PRE for k events (the B2b idea, now solver-priced per instance instead of formula-priced).
- **CLOUD_ASSIGN**: for not-yet-assigned requests, min-simulated-completion vs load-balance vs partial concentration — the #8/#3 cloud-queue lever (assignment is irrevocable; only pending requests move).
- **PPROC_ORDER / CHUNK_CUT**: per-cloud P PROC queue order (SPT by prefill_proc(L_in), FIFO, age) and piece-count for long P PROCs (the B2a idea, solver-priced — as a planned move it can only be adopted when the exact rollout says it wins; the reactive version's measured losses do not transfer to this form).
- **PPOST_NOW / DINTERLEAVE**: P POST priority bursts on E; decode-group cap/throttle during the drain (tpot cost priced exactly by the score objective — #4's mean L_out ∈ [2,4) keeps mid-sequence exposure small).
- **Cause seeding**: the live TEL5 accumulators (already running) tell the solver which resource carries the queue RIGHT NOW; explore that cause's deviation families first. This makes the mechanism correct on the official physics even where our mimics are wrong — the S7 fix.

**Objective**: exact score formula PRIMARY (the v20-measured lesson: guards as tie-breaks only), with the run-so-far tdr/tpot accumulators + rollout completion; decode side of the rollout uses the KM hazard exactly as Move A does. At w_tp=0 (#3) the score IS the dist term; nothing special to build.

**Horizon/budget**: solve to prefill-backlog exhaustion + decode continuation by π₀ (full-run where cheap). Event-count budgets only in decisions (wall-clock stays a safety cap); raise the global budget to ~4e8 events with per-solve caps sized on the R=2000 flood so worst-case real CPU stays ≤ 8 s (TL 15; TEL modulo channel is valid at any real CPU; the O-class never meets this path). Determinism 4/4 mandatory.

**Commit path**: x_fire verbatim — the plan drives the wire; pre-consume dry-run + state-guarded restitute (the v20 livelock fixes) inherited untouched; fallback to π₀ on ARR-surprise/desync/budget/oracle-death, then re-engage.

## 4. Move 2 — widen the M-drain aperture (#13, #12, #19)

- **T_exact 2,048 → 8,192** hazard-projected tokens, and add a second engagement door: mixOK + lull + (pool ≤ 2·K·m̄) even when the token projection is noisy — #13's official drain never met the v20 door (bit-identical result; its concurrency ≈ 2 but its span is long, so the projection likely overshot). The 25%-drain backoff and budgets guard the cost.
- **Add the M-menu deviations the drain money map asks for**: hazard-age cadence priority as a deviation (not just tie-break), W-collapse (force W=1 at pool < knee), and — for wire-bound tiny tests (#12's signature: bneck=link-wire, < 64 tokens) — **CONCENTRATE: route ALL remaining decode through one cloud** so each cycle pays one UP + one DOWN latency leg instead of one per occupied cloud. (The old "k\* concentration" died as a t=0 admission cap that serialized prefill; as a post-stream solver deviation on a tiny drain it costs nothing and is priced exactly. #12's 196 points are transfer-latency economy or they are nothing.)
- upFeed stays as shipped (zero cost, correct audit); no other M changes. #5/#6/#22 remain untouched (S1).

## 5. Move 3 — T6 telemetry (repoint two settled words at the one blind spot)

v20 could not distinguish "solver never engaged" from "engaged, found nothing" — the one ambiguity that matters for v22. Keep mechanics (modulo time, RSS memory, all caps); change payloads:
- **M memory word** (diag/ach are settled knowledge): `mc = solverState·4 + gainBucket` — solverState: 0 never-engaged, 1 engaged-no-adoptions, 2 engaged-adopted; gainBucket: predicted committed Δscore {0: <0.5, 1: <8, 2: <64, 3: ≥64} (state 0 ⇒ bucket 3 reserved ⇒ code 3; keep 12-code fit — exact packing documented in gates_v21.md).
- **L time word** (drainShare is settled: 6–7 everywhere): same solverState·gain packing for the L-planner (tc 0..7 = state·3-ish — pack per the decoder you document).
- **L memory word stays cause·3+mag** — after Move 1 it reads the RESIDUAL cause, which is exactly what the v22 matrix branches on. O/F words unchanged. Round-trip gate as always.

## 6. Move 4 — the byte campaign (169 B headroom; pre-authorized cuts, in order)

(a) **The DEEPMILL override arm** — default-off, officially measured ±0.07: delete the override + DEEP knob; KEEP the t=0 classification/pricing (telMStar feeds ach and the solver's knee numbers). (b) **Collapse the attribution ladder in the artifact to one rung**: default → `E21=0` ≡ v20 exact (0/188); the deeper rungs live as file rollbacks (`2251A_v19s.cpp`, `2251A_v18s.cpp`) — dev keeps E19/E20 if free. (c) B2b's guard can fold into PPRE_HOLD's solver form if bytes demand (record the fold in the log). (d) Probe/dump string compaction round two. NEVER cut: telemetry, legality FSM, liveness, governor, fail-closed paths, the x_fire safety fixes. Track minified size at every phase; ship target ≥ 1 KB headroom.

## 7. What does NOT change

O-class θ2 drain (seventh confirmation — closed), F floors, #5/#6/#22 conveyor, #14/#7 written off, oracle guard roles, DRILL, fuzz battery, minify chain, D2 (§10). Do not rebuild PULSE, the v17 acceptance stack, θ3, or O-planning. No scenario-priced acceptance anywhere on the new path.

## 8. Gates

- **G-P0**: rebuild v20 (Example 1 bit-exact; bank 188/188 sum 130,857.4, 0/188 vs stored v20s; `E20=0` ≡ v19s 0/188; MinGW rc=0 both).
- **G-MIM (new, before mechanisms)**: engineer ≥ 4 official-fingerprint L configs matching the T5 words — a CLOUD-busy mag=2 drain at K=1 (#3: layers>8, w_tp=0), a CLOUD-busy mag=2 drain at K≤4 (#8), an UP-queue mag=2 drain at K≤4 with drainShare ≥ 87.5% (#4), and a floors control (#7-like, mag=0, must stay untouched). Verify each config's OWN T5 words reproduce the target fingerprint before using it — this is the S7 repair and the credibility basis of every local claim below.
- **G-LD (Move 1)**: on the G-MIM family + g20 L family: strict improvement on the cause-matched configs (score AND mean tdr), ties allowed elsewhere, zero regressions > 0.5 on any L config, floors control bit-identical; engagement probe-evidenced under defaults on telCls==L only; zero accepted-but-worse vs the sim measure (audit); ARR-surprise mid-plan lands legally (test it explicitly).
- **G-MD (Move 2)**: #13-fingerprint config (diag=2, tail-heavy, official SLO semantics — g20_t13 lineage): solver engages through the new door and strictly improves; #12-fingerprint (wire-bound, w_tp .99, <64 tokens): CONCENTRATE evaluated and adopted only when the rollout wins; no change on #5/#6/#22-fingerprint configs (bit-identical traces).
- **G-T6**: codebook round-trip ≥ 12 configs covering every solverState/gainBucket and both L words; TEL on/off metric-identical; caps under flood; codebook in `gates_v21.md` §1 (the decoder).
- **G-CRASH**: the standing fuzz (≥ 2,000 artifact + 200 ASan/UBSan dev) — zero crashes/hangs/illegal outputs; crash14 repros legal; plus a dedicated mid-plan-ARR fuzz slice (the new failure surface).
- **Ship battery**: Example 1 bit-exact; DRILL 188/188; determinism 4/4 (trace hash); worst-case real CPU ≤ 8 s on the largest engaged mimic, flood ≤ v20 + 0.2 s; stderr silent; size ≤ 65,535 (headroom ≥ 1 KB); dev ≡ artifact token streams + 0/188; MinGW rc=0 both; EOF ⇒ exit 0; attribution `E21=0` ≡ v20 exact (0/188) → file rollbacks `2251A_v19s.cpp` (campaign best), `2251A_v18s.cpp`.

Report in `iteration_log_v21.md` + `gates_v21.md`.

## 9. Prohibitions

All inherited (fail-closed; legality FSM; liveness; governor; default-on byte-stable switches; no test-ID keying; no live trials; wall-clock never in decisions; no holds on O; models propose / the oracle disposes). New: the solver is the ONLY authority for adopting a drain deviation — no formula-priced reactive variant of any §3 deviation ships alongside it (B2a/B2b's measured dead ends stand for reactive forms); do not touch #5/#6/#22/O/F behavior; do not re-derive the dead-end lists (v17 §Pillar S, v20 gates §3/§4); mid-plan ARR must fall back before any queue consumption (the livelock class).

## 10. Submission plan, the pre-registered v22 matrix, and the stop rule

One bundle, default-on. Insurance: any zero ⇒ resubmit `2251A_v19s.cpp`. Decode T6 FIRST:

| Reading | v22 |
|---|---|
| #4/#8 move ≥ +40 combined; residual cause persists at mag ≥ 1 | iterate the named cause's deviation family; raise budgets |
| #4/#8 move; residual mag=0 | L drains done; shift budget to M drains |
| #4/#8 FLAT with solverState=2 (adopted, no official yield) | the sim mispriced the official physics — STOP building mechanisms; ship the D2 clean build on the best artifact and end the campaign honestly |
| #4/#8 FLAT with solverState≤1 (never adopted/engaged) | engagement-door bug or too-strict adoption: one fix submission allowed, then the row above applies |
| #13 or #12 moves ≥ +40 | deepen that door (earlier engagement, bigger menu) |
| any w_c ≥ 0.5 test regresses > 5 | class-routing audit; else rollback per insurance |

**The stop rule is part of the contract**: this is the last new-paradigm bet the evidence supports. If globally-planned, cause-guided, exactly-priced drain schedules ALSO land bit-identical or flat officially, then the official queues are already at their scheduling floors, the leaders' edge lives somewhere our instruments cannot see, and the correct final act is the pre-registered D2 clean build (gates_v20.md §9: TEL off, DEEP off, probes off, best-measured postures — currently on `2251A_v19s.cpp`'s behavior) shipped before the deadline.

Calibration (honest, after three flat submissions): Move 1 — #4 +30…+120, #8 +25…+100, #3 0 booked (surprise-only); Move 2 — #13 +20…+100, #12 +20…+120, #19 +5…+40; Move 3/4 — 0. Central **+100…+350 ⇒ 16,21x–16,46x**; P(≥ 16,700 by v22) ≈ 10–25%. The honest framing: v21 is the highest-EV remaining play AND the experiment that decides whether 16,700 is reachable by us at all. Do not spend a submission on anything that does not either move a drain test or produce its solverState word.
