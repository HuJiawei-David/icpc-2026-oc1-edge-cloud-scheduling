# gates_v23.md — REFORGE gate tables (contract: handoff_v23.md)

Build: `g++ -O2 -std=c++17 -ffp-contract=off -I harness/shim`; MinGW
cross-compile mandatory pre-submit. Bank = 188 configs (`bankrun.py`).
Base = v21 (`2251A_v21s.cpp`, official 16,109.078 = v20-identical schedules).
Deadline verified: contest closes 23:00 NZST 2026-08-28.

## G-P0 — v21 base rebuilt and locked — **PASSED** 2026-08-28 14:17 NZST

- Example 1 bit-exact (500.000003 / tdr 30 / span 45) dev AND artifact.
- Bank **188/188, sum 130,857.4, 0 fails, 0 diffs** vs stored `bank_v21s.json`
  (dev binary; artifact equivalence transitively via the reference measured on
  the shipped artifact + the v21 token-stream identity).
- MinGW cross-compile rc=0 on BOTH `solution.cpp` and `2251A_v21s.cpp`.
- Artifact sha256 9d2d8f68…da26f5, 64,171 B.

## G-AUD — the 0b widened deficit decomposition — **PASSED** (pre-engine)

Official per-test feedback (v21s protocol), w_tp recovered exactly from the
row identity; c-side tdr/tpot split via params22 ex1:ex2 rescaled to reported
dist. src column = provenance of that split (精确 = exact single-component;
模长精确+比值拟合 = two-component fit, ±10% caveat).

| test | cls | deficit | w_tp | tp% | tdr% | tpot% | emphasis | src |
|---|---|---|---|---|---|---|---|---|
| #3  | L | 499.4 | 0.000 | 0.0  | 100.0 | 0.0 | tdr (intrinsic per G-HA — surprise-only) | 精确 |
| #4  | L | 200.2 | 0.300 | 80.5 | 19.5  | 0.0 | tp | 精确 |
| #5  | M | 515.1 | 0.800 | 99.9 | 0.1   | 0.0 | tp (§11-protected behavior) | 精确 |
| #6  | M | 617.6 | 0.900 | 99.9 | 0.1   | 0.0 | tp (§11-protected behavior) | 精确 |
| #8  | L | 189.3 | 0.250 | 39.5 | 53.4  | 7.0 | tdr | 模长精确+比值拟合 |
| #12 | M | 196.3 | 0.990 | 96.1 | 0.5   | 3.4 | tp | 模长精确+比值拟合 |
| #13 | M | 273.3 | 0.750 | 85.9 | 13.9  | 0.2 | tp | 模长精确+比值拟合 |
| #14 | M | 584.7 | 0.650 | 87.8 | 12.2  | 0.0 | tp | 精确 |
| #19 | M | 80.5  | 1.000 | 100.0| 0.0   | 0.0 | tp | (w_tp=1 ⇒ pure tp; no c-fit needed) |

Deficit-weighted class rollup: **M: tp 94.8% / tdr 4.9% / tpot 0.3%** ·
**L: tp 26.6% / tdr 71.9% / tpot 1.5%**.

**Assignments (binding on §5.5 move ordering):** M ⇒ group-economy/merge/
stagger first; L ⇒ admission/assignment/chunk first. The pre-registered
tpot ≥ 25% cadence trigger fired on NO test ⇒ cadence-protection moves get no
priority anywhere.

## 0c — T6-M official decode (codebook gates_v21 G-T6) — RECORDED

All M tests state 0 (never engaged) except #16 state 1 (engaged, zero
adoptions): codes #5 (4,3) #6 (3,3) #12 (void,3) #13 (1,3) #14 (void,3)
#16 (7,5) #19 (6,3) #22 (7,3). Pre-registered branch: **engagement-door
confirmation — §5.6 full-run engagement supersedes the old door.** The
R3-CONFIRMED branch (state 2 + flat) did not fire. q1′ mill group sizes:
#13 m̄∈[2,4) · #6 m̄∈[8,16) · #5 m̄∈[16,32) · #22 m̄≥128.

## v21s official protocol — REFERENCE ROW

16,109.078 total, 22/22 OK, **0/22 point diffs vs v20** (E21 budget caveat did
not bite; schedules bit-identical officially). Archive:
`harness/protocols/v21s_official.txt` (+ v15…v21 transcripts alongside).

## Pending gates (template per handoff_v23 §8)

- G-FAM (genfam validity + TRAIN/HOLDOUT seal): —
- G-ENG2 (engine gate): —
- G-SHIP (holdout mean + bank + O/F subsets + fingerprints): —
- Ship battery: —
- Attribution rung `EG2=0` bank measurement: —
- T7 payload round-trips: —

## G-ENG2 — the engine gate (running record)

- **Engagement probe-evidenced under pure defaults**: g20_t13 (M): pepoch/pswitch/roll
  fire, TEL mc=10 = state2/gb2 ENGAGED-ADOPTED; g20_l4 (L): engaged (l4 +2.4). ✓
- **Emission divergence (R4)**: divCnt word live — t13 tc=4 (divBucket 2 = 8–63
  overlay-composed frames, desync 0) with realized score movement (engine vs EG2=0:
  t13 270.6→271.8/272.7; mim4 395.0→442.5). Divergence > 0 AND score-correlated. ✓
- **Determinism 4/4**: dev g20_t13 f4230b5c…, g20_l4 fe5ef4bc… (4/4 each, under load);
  artifact g20_t13 94ba6add… 4/4. Event-budgeted engine (egEb 3e8, per-solve 8e6);
  wall checks demoted to emergency-only. ✓
- **Oracle-death drill mid-plan**: DRILL=100 on t13/l4/mim4 → legal completion, t13
  post-death 268.68 = the recorded v20/v21 π₀ profile exact. ✓ (full 188-bank DRILL in
  ship battery below)
- **Hold-liveness fuzz slices: N/A this build** — no delay-class HOLD lane ships in
  v23 (FQ deferred; the overlay never holds, it reorders/composes; force bypasses all
  consult points). Recorded.
- **Zero accepted-but-worse vs the sim measure**: by construction (candidate 0 =
  incumbent; posture commits need strict old-rule margins; overlay needs mean+worst
  floors). Adoption dumps (EGDBG) archived in the log.

## Bank + Move A deletion (the §4 completion, forced at the byte wall)

Minified pre-deletion size 68,341 B (> 65,535). Move A (xSv/xDa menu/xEl/xCn + trace
replay) deleted per §4; **official cost ZERO by the 0c decode (state 0 = never engaged
on ANY official M test)**; local cost visible on its mimic strongholds only (x8 −10.1,
t13 −1.6, m12b −0.13) while r007 RECOVERED (−20.5 → −3.5: the damage was engine/Move-A
budget interplay, not the engine). E21 attribution rung retired with it (EG2=0 is the
rung; exact attribution = file rollbacks, per §8-Attribution). **Artifact
`2251A_v23s.cpp` = 61,384 B, headroom 4,151.** Dev ≡ artifact: preprocessed token
streams IDENTICAL (782,996 = 782,996, 0 diffs); MinGW rc=0 BOTH; Example 1 bit-exact
both; EOF ⇒ exit 0.

## T7 codebook (v23) + round-trips — **RECORDED**

M and L classes, both words (F/O unchanged from T5/T4 mechanics):
- **time word** `tc = divBucket·2 + desyncFlag`, divBucket ∈ {0: 0, 1: 1–7, 2: 8–63,
  3: ≥64} counting frames whose emission an OVERLAY LANE composed (admission pick,
  assignment pin, boarding reseed/exclude, merge-target change). Posture-lane adoptions
  flow through curPlan and are NOT counted (precision recorded; solverState carries
  them). desyncFlag = any overlay drop on a gate-drop frame.
- **memory word** `mc = solverState·4 + gainBucket` (state 0 ⇒ code 3): state 0
  never-engaged / 1 engaged-no-adoptions / 2 engaged-adopted; gainBucket = cumulative
  adopted predicted mean-gain {<0.5, <8, <64, ≥64}.
- Round-trips (artifact): t13 M (4,10) = div 8–63 + state2/gb2 ✓; l4 L (0,9) =
  posture-adopted/no-overlay-frames ✓; lcloud L (0,9) ✓; floodO O (7,8) = v20 word
  exact ✓; Example1 F void/0 ✓; t13 under EG2=0 (0,3) = never-engaged rung ✓.

## G-FAM — GENFAM validity — **PASSED**

`harness/genfam.py`: 300 TRAIN (seed 20260828) + 200 HOLDOUT (seed 977261923, SEALED
2026-08-28 — evaluated only at the G-SHIP row below; no other run has touched it).
Coverage (TRAIN): K {1:55, 2:52, 3:40, 4:44, 6:63, 8:46}; arrivals {steady 46, poisson
64, burst 47, clumped 37, ramp 44, bimodal-lulls 62}; L_in {narrow 104, wide-log 78,
bimodal 118}; L_out {short 57, geom 59, long-tail 59, mixed 68, all-one 57}; layers
1–64 all sampled; w_tp full 9-value grid; predicted classes M 149 / L 81 / O 48 / F 22
(the official set is 8M/4L/7O/3F — proportion-consistent). Fingerprint sanity row: the
six G-MIM configs reproduce through the shipped encoder (see fingerprint diagnostics).
Runtime shaping recorded: total decode tokens ≤ 24k per config; R log-uniform with
70% of >400 redrawn to [20,400] (python-judge runtime).

Measured deviation from §6 (recorded): generation is one-shot randomized per seed —
no distribution-fit iteration was performed on TRAIN beyond the engine work itself;
HOLDOUT seal respected throughout the build.

## G-SHIP — the ship decision (pre-registered) — measured 2026-08-28 ~16:3x NZST

| clause | requirement | measured | verdict |
|---|---|---|---|
| HOLDOUT mean | strictly above v21 baseline | **619.768 vs 619.160 (+0.608/cfg, +121.5/200, 0 fails; 24 up>1 vs 9 down>1, median 0; worst single −309.8, best +108.1)** | **PASS** |
| bank sum | ≥ 130,857.4 − 5 | **130,981.7 (+124.3 vs v21s), 0 fails** | **PASS** |
| bank singles | no single down > 1.5 | **8 violations: m02 −7.7, c06 −5.0, r007 −3.5, y065 −3.4, m05 −2.9, b031 −2.2, y033 −2.0, m01 −1.9** (13 positives > +1.5 up to +46.7) | **FAIL (presented at C1 as-is)** |
| O/F subsets | bit-identical | 52 configs (38 O + 14 F), 0 diffs | **PASS** |
| fingerprints | none catastrophically down | mim3/mim3w/mim7 exact ties; mim8 +0.12; mim8w +1.47; mim4 +47.5 — none down | **PASS** |

TRAIN (iterated-on, for the record): 642.821 vs 636.731 = +6.090/cfg, 0 fails.
The TRAIN→HOLDOUT gap (+6.09 → +0.61) is the honest generalization estimate; the
holdout number is the finals-mean proxy. Naive scaling: ≈ +0.6/test on unseen tests.

## Ship battery (final artifact `2251A_v23s.cpp`, sha256 16393c3c…f416ac, 61,406 B / 48 lines, headroom 4,129)

- Example 1 bit-exact dev + artifact ✓ (500.000003 / tdr 30 / span 45)
- dev ≡ artifact: preprocessed token streams identical ✓; bank measured on artifact ✓
- MinGW cross-compile rc=0 BOTH `solution.cpp` and `2251A_v23s.cpp` ✓
- DRILL=100 (oracle-death mid-run): **188/188 legal, 0 fails, sum 129,789.6** ✓
- Determinism 4/4: t13 (94ba6add…), l4 (fe5ef4bc…), f180 2/2 (f55f14ee…) —
  bit-identical trace hashes ✓. Governor is now FULLY event-deterministic
  (egEb 2.5e7 binds; CPU dead-man 12/13 s unreachable; the wall/CPU-race
  nondeterminism class found on f037 is closed — 4× identical)
- EOF ⇒ exit 0 at stream start ✓ (and post-startup via fuzz EOF configs)
- stderr silent (default run: 0 bytes) ✓
- PROBE=1 ≡ PROBE=0 (b010 all metrics bit-identical) ✓
- Flood wall (TEL=0, interleaved 2×): v23s 1.37–1.40 s vs v21s 1.44–1.45 s ✓ (≤ +0.2)
- Worst engaged solver CPU (solver-process only, /usr/bin/time): f037 7.92 s,
  mstress 7.86 s, t13 4.94 s — ≤ 8 s ✓ (includes ~2 s telemetry pad; D2 strips it)
- crash14_a/b complete legally (a: 44.25 — legal improvement over the historic
  legitimate 0.000; b: 990.0 ≈ identical) ✓
- G-CRASH fuzz: **4×500 = 2,000 fuzzed artifact configs — 0 crashes / 0 hangs /
  0 illegal outputs; 200 ASan+UBSan dev configs — 0 crashes, sanitizers clean.
  PASSED in full.**
- Attribution rung: `EG2=0` bank measured on the final artifact: 188/188, 0 fails,
  sum 120,859.5 (the reactive-defaults path; exact attribution = file rollbacks
  `2251A_v21s.cpp` → `2251A_v19s.cpp`, per §8-Attribution). Env knobs (experiments
  only): ENG, EG2, EGL, EGEB/XEVB, E21, MV20, TEL, PLANE, DRILL, PROBE/PROBE_OUT,
  FDUMP, EGDBG.

## v24 — the one permitted fix iteration (stop-rule clause: specific, cheap, engagement-class)

**Official v23 decode (2026-08-28 ~17:10 NZST): 16,075.323 = −33.755 vs v21s.**
Moved: #8 **+23.258** (the campaign's FIRST official L movement), #6 +3.123, #5 +0.273,
#12 +0.143 / #14 **−48.834 (T7 state=1: engaged, adopted NOTHING** — the deleted
planner's knife-edge posture missing at the flat 1.5 margin), #13 −10.873 (state 2:
drain adoption churn), #19 −0.846 (state 2/gb 3; **11.703 s RAW official CPU** — TL
lesson). #4 state2/gb0 adopted-bit-identical (the R4 phantom signature, instrumented
as designed). Protocol: `harness/protocols/v23s_official.txt`.

**The v24 fix (operator-approved timebox; diagnosed on the local m0x/Ebound mirrors):**
1. ENDGAME MARGIN restored: posture commits at 0.5 (not 1.5) once stream-done — the
   old planner's decisive drain adoptions lived there (v21s m02 probe: 11 epochs,
   1 switch, endg=1, defer=3165; t_audit_Ebound recovered to ref EXACT 565.853).
2. PHASE-SPLIT CADENCE: stream phase keeps v23's fast floors (16/128 — collapse
   rescues live in ~60-frame windows: f153's admission cap, adoptable only fr 44–75);
   drain phase (evD one-shot latch = hazL≥8 + lull + mix) gets the old spacing
   (64/256 — the churn class behind official #13 and the m0x family).

**v24 gates (artifact `2251A_v24s.cpp` 61,601 B, headroom 3,934, sha256 abc83f00…9767):**
bank **130,989.5 (+132.1)**, same 8 small singles, 0 fails; TRAIN 642.836 (≥ v23);
HOLDOUT **619.770** (single sanctioned eval; > v21s 619.160, ≥ v23 619.768);
determinism 4/4 (3b7616e9…); dev ≡ artifact token streams identical (783,089);
MinGW rc=0 both; Example 1 bit-exact; DRILL 188/188 sum 129,789.6; flood 1.48 s
(≤ v21s+0.2 ✓); PROBE identity ✓; EOF rc=0 ✓; stderr 0 B ✓; G-CRASH **2,000 artifact + 200 ASan/UBSan — 0 crashes / 0 hangs / 0 illegal outputs, PASSED in full**. EG2=0 rung: unchanged
code path from the v23 measurement (120,859.5) — carries over.
Local spot deltas vs v21s: Ebound 0 (recovered), f153 +996 kept, f180 +64 improved,
mim4 +45.6, strag +4.9, y072 +46; t13 −5.5 local (accepted: official #13's state-2
read wants FEWER drain adoptions — official evidence over mimic).
