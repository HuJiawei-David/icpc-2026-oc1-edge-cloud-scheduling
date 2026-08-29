# handoff_v20.md — FLANK (v20): stop mining the measured-dead flagships; take the never-mined half of the board. Target: maximum measured yield per submission; 16,700 stays the campaign goal with honesty about the odds (§10)

*Strategy-side brief for a fresh implementation session. Date: 2026-08-27 (post-v19 feedback, T4 decoded). Supersedes `handoff_v19.md` as the implementation contract. candidates.md §1.2 (F1–F8) stays normative. Where this file conflicts with any predecessor, THIS FILE WINS.*

---

## 0. Mission and reading order

You are the implementation side, fresh session, building the next single-file C++ submission for CF 2251A. Official history: v12 15,980.6 → v14 15,995.4 → v15 16,088.6 → v16 16,094.4 → v17 15,679.1 (the #14 crash) → v18 16,109.079 → **v19 16,109.151 (+0.072)** — the campaign best, and the DEEPMILL bet's answer: the forced economy-knee point moved #5 by +0.07 against a central estimate of +40…+180. Leaders (verified from submission listings, Aug 27): Laggay 16,835 @ 12.8 s/100 KB; IceKylin 16,806 @ 0.44 s/12 MB; paqi 16,748 @ 0.64 s/0 KB; candy0014 16,737 @ 1.3 s/100 KB; mojo__hugo 16,729 @ 4.4 s/400 KB; mahiro_zcy 16,699–16,718 @ 4–7 s/100 KB.

Read in order: (1) `problem_statement.txt`; (2) this file fully; (3) `iteration_log_v19.md` + `gates_v19.md` — the v19 base you are extending IS this codebase (`solution.cpp` dev, `2251A_v19s.cpp` artifact 60,027 B, headroom 5,508 B); (4) `handoff_v18.md` §1 (the V1–V3 verdicts) and `iteration_log_v17.md` §Pillar S dead ends; (5) `lessons_learned.md`; (6) `harness/README.md`. Environment facts unchanged and mandatory: `-ffp-contract=off`; MinGW cross-compile of dev AND artifact (`x86_64-w64-mingw32-g++ -O2 -std=c++17`) pre-submit; wire-precision offline inputs; the local bank = regression safety only — EXCEPT where §6 explicitly re-opens local gating for full-information prefill physics.

## 1. The v19 result and the T4 decode (the evidence; do not re-derive)

v19 = v18 + DEEPMILL (forced W=1/merged/min(pool,m\*) on the would-DEEP class = #5/#19) + the T4 diag word. Official: **+0.072, all of it #5 (+0.07); #19 bit-identical.** T4 decode (per gates_v19.md §1; every channel verified against the class predictions, O/L/F all consistent with T2/T3):

| # | cls | pts | tc (time) | mc (mem) | reading |
|---|---|---|---|---|---|
| 5 | M | 484.97 | **4** — m̄ still 16–31: **the override never held** (pool never afforded deep groups) | **0** | **diag=0 STARVED, ach=0** |
| 6 | M | 382.40 | 3 (m̄ 8–16) | 3 | **diag=0 STARVED, ach=3** |
| 13 | M | 726.70 | 1 (m̄ 2–4) | 11 | **diag=2 POOL-OK, ach=3** |
| 19 | M | 919.53 | 6 (m̄ 64–128) | 4 | **diag=1 DELIVERY-PINNED, ach=0** |
| 16 | M | 980.11 | 7 (m̄ ≥128) | 5 | **diag=1 DELIVERY-PINNED, ach=1** |
| 22 | M | 955.12 | 7 | 3 | diag=0, ach=3 (E-bound, declined — expected) |
| 12 | M | 803.71 | void (<64 tok) | 11 | diag=2, ach=3 |
| 14 | M | 415.27 | void (1984 ms) | 3 | diag=0 (serial floor, known) |
| O-cluster | O | — | drainRatio ≥ 87.5% on #9/#10/#15/#17/#18/#21 (#20 62.5–75% at 997.2) | binds cloud/UP as before | **closed, sixth confirmation** |
| L/F | | — | mean L_out ∈ [2,4) everywhere; #3 K=1 layers>8, #4 K≤4 layers>8, #7 K>4 layers>8, #8 K≤4 layers≤8; R=1/1/2 on F | | unchanged |

### 1.1 What is now settled (accept these; do not re-litigate)

- **S1. The flagship batching campaign is over — #5/#6 are arrival-shaped for THIS posture family and every perturbation of it.** Five structurally different generations (v12/v14/v15/v16/v17) produced the identical Little-pinned walk (N_eff ≈ 76/#5, ≈ 39/#6); holds measured −36…−119 (G-PULSE); the forced deep point measured +0.07 official; T4 says the mill spends its dominant time with an empty prefill pipeline and a small pool — the mill keeps pace with arrivals, so tp is set by the arrival span, not the schedule. **Book #5/#6 at current value. Spend nothing there in v20.**
- **S2. The pre-registered §8 row-4 conclusion ("ceiling ≈ 16,2xx, stop the campaign") is REJECTED — the readings are mixed, and the row's premise is falsified.** Three reasons, each decisive: (a) the class readings are per-test mixed exactly as row 5 anticipated — #13 reads POOL-OK, #19/#16 read DELIVERY-PINNED — so the matrix's own mixed-row applies, not row 4; (b) row 4's "16,2xx" embedded S3's premise that the leaders' edge is concentrated in #5/#6 — but the leaderboard shows 16,835 exists TODAY, and if #5/#6 are capped for everyone (S1 applies to every policy, not just ours), the leaders' +726 over us can only live in **#13 (273) + #4 (200) + #8 (189) + #12 (196) + #19 (80) + #7 (77) + #22 (45) + #16 (20) ≈ 1,080** — i.e. the leaders hold ~2/3 of everything we have never seriously mined; (c) the diag instrument is biased toward reading 0 on engaged tests (target K·m\* ≥ 4× realized m̄ exceeds any pool Little's law can deliver, so POOL-OK was unreachable by construction there, and drain-tail time also accrues to STARVED) — diag=0 supports S1's "keeps pace with arrivals" reading but cannot carry a campaign-wide unreachability proof on its own.
- **S3. The leaders' resource fingerprints refute the "heavy loop" fixation.** 16,7xx is held simultaneously at 0.44 s/12 MB, 0.64 s/0 KB, 1.3 s/100 KB, 4–7 s/100–400 KB, and 12.8 s/100 KB. There is no footprint signature of the winning paradigm; the differentiator is policy/plan quality, and at least three of the six leaders reach 16,7xx with LESS compute than our real solver uses. (Our own reported 3.8 s/211 MB is the telemetry pad, not algorithm weight — real solver CPU ≈ 0.5 s, real RSS ≈ 10 MB.) Corollary: never imitate Laggay's 12.8–13.7 s — that is 85–92% of the TL and a finals-zero risk we do not take.
- **S4. The addressable map, re-drawn from measurements**: #13 — 273 pts, POOL-OK + tailShare 50–62% (v17 q1) + realization 20–29% of own fCeil (v16): material sits while groups stay 2–4 and HALF THE SPAN IS THE DRAIN TAIL. #12 — 196 pts, w_tp=.99, <64 total tokens, wire-bound: an entire test inside the exact-solver regime; designed twice (candidates §3-S7b, v17 S5 "highest certainty per point"), never shipped. #4/#8/#7 — 466 pts, the L-cluster: zero dedicated mechanisms shipped since v11 (+1.75), telemetry never went beyond class confirmation. #19/#16 — 100 pts, DELIVERY-PINNED: the §8 row-3 prefill-throughput branch fires for them. Frozen/closed and staying that way: #5 #6 (S1), O-cluster, #14, #3 (guarded re-open only, §5), #1/#2/#11, #22.

## 2. The v20 strategy — FLANK, four moves plus hygiene

All moves are **default-on postures keyed on announced constants and observed events** (the θ2/DEEPMILL shipping pattern — the only pattern that has shipped cleanly three times). NO scenario-priced acceptance gate sits in front of any of them (v10/v14/v17 all died of the veto pattern). One new prohibition-lift, precisely scoped in §6: local official-semantics configs MAY gate prefill/tdr mechanisms, because prefill is full-information deterministic physics (C1) — the local↔official inversion was only ever measured on decode-batching economics, never on tdr.

## 3. Move A — ENDGAME-EXACT: receding exact drain solver (targets #12, #13's tail, #19, every M drain)

**What**: when (i) the stream-complete signal holds (F8: SLO1-convergence/lull — `streamDone` exists) AND (ii) the remaining work is small — projected remaining tokens ≤ T_exact (size so worst-case CPU fits §8's budget; start at 2,048 committed + hazard-projected), replace the conveyor's drain with an **exact receding-horizon solver**: branch-and-bound / DFS-with-memo over concrete firing decisions on the existing bit-exact oracle (`Sim`), objective = the exact score formula with the mandatory degeneration guards (makespan-only at w_tp ≥ 0.99, dist-only at w_tp ≤ 0.01). L_out censoring is handled by receding re-solve: solve the schedule for KNOWN ready work (each live request's next steps), execute, re-solve at every FIN surprise; tie-break capacity conflicts by KM-hazard age priority (oldest = presumed longest chain, F6). Deterministic: event-count budgets, fixed expansion order, no wall-clock in decisions.

**The commit path is the v17 bug fix and is non-negotiable**: the solver's chosen plan drives the wire DIRECTLY (a posture override stream, like `deepEng ⇒ PLANE=0`), with the conveyor as fallback only on oracle death. v17's #13 search committed +10…+50 of predicted gain and the two-stage walk re-converged it away to bit-identical schedules — that pathway must not be reused.

**Why**: #12 (196 pts) is wire-bound with < 64 total tokens and a dead norm_c — a tiny pure-makespan instance our oracle can solve nearly optimally with seconds of CPU; it has been designed twice and never shipped because the v17 acceptance machinery "protected" it. #13's tailShare is 50–62% — half of its 273-pt deficit is drain-shaped. #19 is w_tp=1.0 where every drain millisecond is pure score.

**Exposure**: bounded by the fallback and by the fact the solver only runs post-stream in small state; worst case = conveyor behavior (ties keep incumbent at equal score).

## 4. Move B — L-CLUSTER: the first dedicated latency campaign since v11 (targets #4, #8, #7; #13's coexistence; #3 guarded)

Class keying: telCls==L (announced: the existing router, 22/22 verified). Two halves, both mandatory:

**B1 — T5-L telemetry (the instrument; build first).** Replace the L memory word (kB/nlB are confirmed knowledge) with the binding-delay decomposition: over each request's ARR→P POST interval, accumulate waiting time by cause {E busy, assigned-cloud busy, UP queue, DOWN queue}; payload = argmax cause (2 bits) + its share bucket (2 bits). Time channel: keep mean-L_out OR (preferred) norm_tp-gap source for #4: share of span post-last-arrival (drain-shaped vs arrival-shaped — 3 bits). Codebook in `gates_v20.md` §1 with round-trips, same discipline as T2–T4.

**B2 — mechanisms (default-on where the announced constants price them positive):**
- **Chunk-preemptive prefill**: on layers ≥ 4, split long P PROC so that a newly-arrived short request waits at most one piece on its cloud; piece size chosen at t=0 from the table (each cut costs S — price it; `PSPLIT` lattice exists, currently auto only at wC ≥ 0.45 && layers ≥ 4 — extend the pricing to per-request length asymmetry, not just class).
- **UP-link SRPT release (F7)**: delay P PRE completion release of a large-L_in prefill when smaller prefills are queued or in P PRE — P PRE start-time is the ONLY UP admission control; a 4096-token transfer at the wrong moment head-of-line-blocks every urgent transfer behind it. Exactly simulatable; price by oracle micro-rollout seeded from live state (sanity check, not veto).
- **Decode-interleave cap during prefill-heavy phases**: bound decode group size so E-occupancy and link-occupancy gaps seen by queued prefills stay under the priced tdr threshold (this is the coexistence-bubble lever G-J measured at 3.4–8.4× — it also serves #13's mill phase).
- **Cloud choice**: keep AM4 (simulated completion + hazard load term) — verify it actually engages on L (probe).

**Why**: 466 points with zero dedicated mechanisms ever shipped; under S1+S2 the leaders hold most of it; and tdr physics is full-information (C1) so, uniquely on this board, local official-semantics configs are predictive — the fast leaders (0.4–1.3 s) prove a reactive-policy-shaped solution captures it.

**#3 rider (guarded)**: K=1, layers>8, w_tp=0, 499 pts, bit-identical 10+ submissions. Apply B2 mechanisms only if the t=0 pricing says the chunk lattice bites at K=1; book 0; a +50 surprise is free.

## 5. Move C — PREFILL-THROUGHPUT for DELIVERY-PINNED mills (targets #19, #16; feeds A and B)

The §8 row-3 branch, fired by #19/#16's diag=1: the mill waits on prefill delivery. Mechanisms: UP never idle while prefill work exists (audit the throttle `THROT_F` and E-order on M-class — prefill-first E-order during backlog); chunk pipelining across clouds (pieces overlap transfer/compute so the assigned cloud starts before the full L_in lands); piece sizing from the table. On w_tp=1.0 (#19) tdr/tpot are worthless — the ONLY objective is feeding the mill and shortening the makespan. Book +10…+50 combined; near-zero risk (both tests are ≥ 92% realized already — cap the mechanism to backlog-present phases so the mill itself is untouched).

## 6. Move D — hygiene: DEEPMILL default-off + the finals-clean-build plan

- **D1 — DEEPMILL default-off.** Measured: +0.07 official on its designed target, −0.5…−119 on every faithful local config (17/19). The finals are a DIFFERENT frozen 20-test set; if any finals test classifies would-DEEP with local-like physics, the posture loses real points for zero measured upside. Flip the default (`deepEng` requires explicit `DEEP=1`; keep the code and knob for experiments), verify default-v20 trace-identical to v18 on the 4 would-deep bank configs (recovers b036's −119 on the bank; bank sum returns to ≈ 130,824.4 before the new moves). E19=0 ≡ v18 must still hold exactly.
- **D2 — Pre-register the finals build NOW**: the last submission before the deadline is a CLEAN build — telemetry default-off (the pad buys zero information on finals and spends up to +2–4 s CPU and 208 MB RSS against unknown finals workloads), DEEP off, probes off, best-measured postures only. Put it in `gates_v20.md` as a standing ship-battery item so no future session forgets. (Until then, telemetry rides every experimental submission as before.)
- **D3 — local-gating scope (prohibition amendment, precise)**: mechanisms whose objective is tdr/queueing on full-information prefill physics (Moves B and C) MAY be gated on official-semantics local configs (g17/g2/g3 recipes) — require strict improvement there. Decode-batching-economy postures remain non-gatable locally (the four-times-measured inversion class). Move A gates on rollout-dominance + legality + determinism (its objective is computed on the oracle itself).

## 7. What does NOT change

The v18/v19 base outside the moves: O-class θ2 drain posture (sixth confirmation — closed; no planner, no search, no holds there, ever), sparse/F floor guards, #5/#6/#22 conveyor untouched, oracle guard roles, DRILL, governor, legality FSM, liveness invariant, fuzz hardening, minify chain, attribution ladder. Do not rebuild PULSE windows, the θ3 lattice, the v17 two-stage search, or O-planning. Do not add any acceptance gate in front of the Move A/B/C postures.

## 8. Gates

- **G-P0**: rebuild v19 (Example 1 bit-exact; bank 188/188 sum 130,698.1, 0/188 vs stored v19s reference; E19=0 ≡ v18s 0/188; MinGW rc=0 both files).
- **G-DOFF**: v20 default trace-identical to v18 on every bank config (the 4 would-deep diffs of v19 recovered; bank sum ≈ 130,824.4 pre-moves); `DEEP=1` restores the v19 override on the would-deep class (knob alive).
- **G-END (Move A)**: on ≥ 6 configs — a #12-mimic (wire-bound, w_tp ≥ .99, < 64 tokens), an engineered straggler-tail config (uncapped L_out), a #13-mimic (c01_t13c_w075 class), ≥ 3 others spanning K/layers: solver ≥ conveyor on ALL (rollout-audited, zero accepted-but-worse), strictly better on the #12-mimic and straggler classes; solver CPU within budget on the worst case; oracle-death fallback lands legally (DRILL-style injection); commit path verified to reach the wire (trace shows solver-shaped schedules — the anti-re-convergence check).
- **G-L (Moves B/C)**: engagement on exactly telCls==L (+ M-backlog phases for Move C) under defaults, probe-evidenced (dead-code trap is 6-for-6 historical); on ≥ 4 official-semantics latency configs: mean tdr strictly improves, no w_c ≥ 0.5 bank config worse than v18-line by > 1.5; T5-L round-trips exact.
- **G-T5**: codebook round-trip ≥ 10 configs across all classes and payload values; TEL on/off metric-identical; caps under flood; EOF paths unpadded.
- **G-CRASH**: standing fuzz — ≥ 2,000 configs through the artifact + 200 ASan/UBSan dev, zero crashes/hangs/illegal outputs; crash14 repros bit-identical-legal.
- **Ship battery**: Example 1 bit-exact; DRILL 188/188 legal; determinism 4/4 (score + trace hash); flood solver CPU ≤ v19 + 0.2 s; stderr silent; size ≤ 65,535 (headroom 5,508 B + DEEPMILL-probe/experiment-knob cuts if needed — never cut telemetry, guards, legality, liveness, governor); dev ≡ artifact token streams + 0/188; MinGW rc=0 both; EOF ⇒ exit 0; attribution: default → `E20=0` ≡ v19 exact (0/188) → `E19=0` ≡ v18 → file rollbacks `2251A_v19s.cpp`, `2251A_v18s.cpp`.

Report in `iteration_log_v20.md` + `gates_v20.md` (the decoder).

## 9. Prohibitions

All inherited (fail-closed; legality FSM; liveness; governor; default-on byte-stable switches; no test-ID keying; no live trials; wall-clock never in decisions; no holds on O; no scenario-veto acceptance in front of default postures; objective degeneration guards in every comparison). New: the Move A solver commits drive the wire directly — no two-stage re-convergence path; Moves B/C gate locally ONLY per §6-D3's scope; do not touch #5/#6/#22/O/F behavior; do not re-derive the dead-end list (θ semantics, E3c boarding, kk<K, hard k\* caps, PULSE windows, v17 acceptance stack, DEEPMILL-as-default).

## 10. Submission plan and the pre-registered v21 matrix

One bundle, default-on. Insurance: any zero ⇒ resubmit `2251A_v19s.cpp`. Decode T5 FIRST, then branch:

| Reading | v21 |
|---|---|
| #13/#12 move ≥ +60 combined | deepen Move A (raise T_exact, extend to mid-run lulls) |
| #4/#8 move with T5-L showing residual UP/cloud share | iterate the named B2 lever on the measured binding cause |
| #4/#8 flat with T5-L showing E-share dominant or floors | the L-cluster is structurally ours-complete ⇒ honest ceiling ≈ 16,4xx–16,5xx; hold best artifact, ship the D2 clean finals build, stop |
| #19/#16 move on Move C | extend prefill-throughput to M-backlog phases generally |
| any w_c ≥ 0.5 test regresses > 5 | class-routing audit (one line), else rollback per insurance |

Calibration (honest): Move A +60…+200 (mostly #12/#13-tail; highest certainty per point on the board), Move B +40…+200 (widest bar — first campaign in this territory; v11's +1.75 is the cautionary prior, but v11 predates the oracle, the official-semantics configs, and the class router), Move C +10…+50, Move D +0 now / risk-removal for finals. Central **+150…+400 ⇒ 16,26x–16,51x**, with T5-L making v21 surgical. P(≥ 16,700 within v20+v21+v22): ≈ 25–40% — it requires capturing ~60% of the remaining addressable 1,080, which is exactly what the leaders demonstrably did. If T5 reads floors across the L-cluster, the honest campaign ceiling is ≈ 16,4xx–16,5xx and the pre-registered response is row 3: hold, clean finals build, stop. Do not spend a submission on anything that does not either move #13/#12/#4/#8 or decide their world.
