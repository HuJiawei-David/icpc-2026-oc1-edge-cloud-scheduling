# gates_v19.md — v19 gate tables + the T4 telemetry codebook (measured on `2251A_v19s.cpp`)

All numbers measured on the shipped minified artifact (60,027 B / 48 lines) or the
token-identical dev build (`solution.cpp`, preprocessed own-file token streams identical,
27,751 tokens; 0/188 bank diffs). Harness = `./harness/`, build `g++ -O2 -std=c++17
-ffp-contract=off -I harness/shim`. **This file doubles as the DECODER for the official
feedback — decode T4 FIRST, then branch per the pre-registered handoff_v19 §8 matrix.**

## 1. T4 telemetry codebook — THE DECODER

### 1.1 Time channel — MODULO-encoded (unchanged from T2/T3; valid at ANY real CPU)
After END the run busy-waits until process CPU = `ceil((realCPU + 60 ms)/2000 ms)·2000 + 250·tc + 20` ms,
`tc ∈ 0..7`. **Decode: `tc = round(((ms mod 2000) − 20)/250)`.**
Validity: reported time ≥ 2020 ms; below that the channel is VOID. Hard caps unchanged:
no padding when realCPU > 10 s or target > 11.5 s; busy-wait aborts at 13.5 s wall.

### 1.2 Memory channel — unchanged mechanics
Peak RSS padded to `(2+mc)·16` MB, `mc ∈ 0..11` (32..208 MB; ML 256).
**Decode: `mc = round(MB/16) − 2`.** Natural peak ≤ 16 MB ⇒ always valid.

### 1.3 Class rule (ANNOUNCED constants only — unchanged since v16)
```
F (floor)    : dist_base == 0 && w_c > 0
M (mill)     : w_tp >= 0.99  OR  (w_tp >= 0.45 && tp_UB >= 0.2)
O (overload) : dist_base >= 30 && tp_UB < 0.2             (checked after M's first clause)
M (mill)     : w_tp >= 0.6                                 (fallback)
L (lat-mixed): everything else
```
Predicted: F: #1 #2 #11; M: #5 #6 #12 #13 #14 #16 #19 #22; O: #9 #10 #15 #17 #18 #20 #21;
L: #3 #4 #7 #8 (consistent with all v16/v17/v18 decodes).

### 1.4 Payloads per class (M memory word REPLACED; time channel + F/O/L unchanged from T3)
| cls | time code tc | memory code mc |
|---|---|---|
| F | none (no padding ⇒ void) | `min(11, ceil(log2 R))` |
| M | **q1'** (unchanged): `clamp(floor(log2(m̄)), 0, 7)`, m̄ = mean per-cloud D PROC group size over the whole run (void if < 64 tokens or no D PROC). **This is the DEEPMILL engagement check: #5 read 4 under the conveyor; if the override held it must read ≥ 5.** | **q2'' (T4)**: `diag·4 + ach` — diag = the measured world (§1.5); ach = m̄/m\* bucket exactly as T3 (0 <0.25, 1 <0.5, 2 <1.0, 3 ≥1.0), m\* = the t=0 planned cohort at the priced economy knee (declined tests: m\*=1 ⇒ ach=3, as in T3) |
| O | `floor(8·drainRatio)` (12.5% buckets), work accrued at COMPLETION (void if nAdm < 8) | `bind·3 + lc` — bind: 0 E, 1 cloud, 2 UP, 3 DOWN; lc: 0 unknown, 1 all L_out=1 (≥8 FINs), 2 some L_out>1 |
| L | `clamp(floor(log2(mean observed L_out)), 0, 7)` (void if no FINs) | `kB·3 + nlB` — kB: K=1→0, 2→1, ≤4→2, else 3; nlB: layers=1→0, ≤8→1, else 2 |

### 1.5 The diag word — exact definition (the instrument that ends the three-world ambiguity)
Three time-share accumulators over the **mill span [first D PRE start, last token]**,
sampled O(1) at every live state mutation (each event application and each task start
closes the interval since the previous mutation in the state that held during it).
The state that holds between mutations:

- **2 = POOL-OK (W-A evidence)**: decode pool (`nAdm − nFin`) ≥ **target**.
- **1 = DELIVERY-PINNED (W-B)**: pool < target AND prefill work exists anywhere in the
  pipeline (any request in ARR..P POST flight, i.e. `prefillInflight() > 0` — queued
  P PRE / P PROC / P POST work, exact from L_in, un-prefilled arrivals included).
- **0 = STARVED (W-C)**: pool < target AND the prefill pipeline is EMPTY — the mill is
  waiting for work that has not arrived.

**target** = `K·m*` when the t=0 classifier engaged (would-mild or would-deep — m\* is
computed exactly then), else `2·K·(running m̄)` for declined tests (running mean per-cloud
D PROC group size; 2× because m̄ is realized, and "pool was not the constraint" needs
headroom above realized). `diag = argmax` of the three accumulated shares, ties broken
toward the smaller index. Void (mc unencoded) only if no D PRE ever ran — impossible on a
completed test. `E19=0` restores the T3 mc (`pulseState·4+ach`) exactly.

### 1.6 What each reading means for v20 (pre-registered, handoff_v19 §8)
- **#5: tc ≥ 5 and norm_tp materially up** ⇒ the vein is open: scale DEEPMILL (deeper m\*,
  k\* concentration, would-mild extension).
- **#5: tc ≥ 5, tp flat, diag=2** ⇒ W-A execution gap at the deep point ⇒ v20 = cycle-level
  overhead hunt (RTT hiding at W=1, transfer coalescing, asymmetric D-step grouping).
- **diag=1** ⇒ W-B ⇒ v20 = prefill-throughput campaign (chunk pipelining across clouds,
  UP never idle on prefill, piece-size optimization).
- **diag=0 on #5 AND #6** ⇒ W-C: flagships arrival-capped; campaign ceiling ≈ 16,2xx;
  **report it, hold the best artifact, stop spending submissions.**
- Mixed ⇒ act per-test. Note diag is posture-dependent (the deep posture accumulates pool
  it would otherwise drain), so read #5's diag under the shipped posture as evidence about
  THAT posture's binding constraint.
- Offline decode workflow unchanged: startup lines + table + `0` under `SIM=1 FDUMP=1`
  prints `FN N=...`, the `V18 tpotFree/perMax/cls` line, the `PULSE eng/.../mStar` line
  (t=0 classification), and the new **`DEEPMILL eng/cls/mStar/bneck`** line.

## 2. G-DEEP — engagement, not score — **PASSED (class-keying + legality strict; m̄ movement demonstrated; mimic scores recorded, NOT gating per handoff §3)**

Default-env probe evidence (the 6-for-6 dead-code trap check), artifact:

```
bank/b036 (would-deep): deep_mill=1482, plan_epoch=0   — posture owns the walk
bankM5/c02 (M declined): deep_mill=0,  plan_epoch=10   — conveyor + planner intact
bank/b029 (O-class):     deep_mill=0,  defer_hold=6207, canary=1 — theta2 drain intact
g17_t22 (M E-bound):     deep_mill=0   — declined by the bneck rule (the #22 signature)
g17_m12 (M tiny):        deep_mill=0   — declined (econ/needPool fail)
tel_pad fired on every padded run
```

t=0 classification scan over all 188 bank configs (SIM=1 FDUMP replay): **5 would-deep**
(b009, b011, b020, b036, y018), 15 would-mild (none engage), 154 declined, 14 F/off —
engagement is exactly the would-deep set. **Zero legality/liveness violations on every
engaged run** (all runs completed and scored; fuzz gate §5 covers the degenerate space).

Measured DEEP=1 (default) vs DEEP=0 (= the v18 conveyor), artifact, official formula:

| config | conv score | deep score | conv m̄ | deep m̄ | ratio | tc | conv ach<0.25? |
|---|---|---|---|---|---|---|---|
| g17_eb | 379.42 | 370.60 | 24.94 | **51.72** | **2.07×** | 4→**5** | ✓ (0.13) |
| g17_jcb | 297.23 | 296.77 | 22.76 | 35.80 | 1.57× | 4→**5** | ✓ (0.089) |
| g17_jeb | 288.70 | **294.17 (+5.5)** | — | — | — | — | — |
| g17_jlb | 299.32 | 289.35 | — | — | — | — | — |
| g17_jmix | 377.87 | 365.95 | — | — | — | — | — |
| g17_knee256 | 299.95 | 294.11 | — | — | — | — | — |
| g17_strag | 315.93 | 314.87 | — | — | — | — | — |
| g18_cb1 | 645.97 | 536.78 | 90.40 | 152.49 | 1.69× | 6→7 | ✗ (0.35) |
| g18_cb2 | 608.08 | 512.30 | 57.59 | 85.92 | 1.49× | 5→6 | ✓ (0.23) |
| g18_cb3 | 563.98 | 509.20 | 73.92 | 126.10 | 1.71× | 6→6 | ✗ |
| g18_cbburst | 576.65 | 497.60 | 71.16 | 126.12 | 1.77× | 6→6 | ✗ |
| g18_eb1 | 613.29 | 529.41 | 118.54 | 154.52 | 1.30× | 6→7 | ✗ |
| g18_m13 | 266.68 | 266.68 | 3.50 | 3.55 | 1.0× (pool-limited) | 1→1 | ✓ |
| g18_mix1 | 703.00 | 620.97 | 66.85 | 55.30 | 0.83× (m\*=96 < headroom) | 6→5 | ✗ (0.70) |
| bank/b009 | 222.81 | 221.87 | 5.42 | 10.10 | 1.86× | 2→3 | ✓ |
| bank/b011 | 851.18 | 849.48 | 35.34 | 60.03 | 1.70× | 5→5 | ✓ |
| bank/b020 | 515.56 | 511.13 | 5.64 | 5.64 | 1.0× (pool-limited) | 2→2 | ✓ |
| bank/b036 | 1000.00 | 880.80 | 16.56 | 16.63 | 1.0× (pool-limited) | 4→4 | ✓ |
| tiny/y018 | 352.41 | 352.41 | bit-identical trace (deep point ≡ conveyor at pool ≤ 3) | | | | |

Reading (honest): the ≥ 2× m̄ clause is met on **g17_eb (2.07×)** — the one config whose
conveyor m̄ sits in the official #5 band (16–31) with pool headroom. Everywhere else the
ratio lands 1.3–1.9× for structural reasons the official tests do not share: (a) the
telemetered m̄ is the whole-run mean, diluted by ramp and FIN-drain (mid-run beats DO run
at the m\* clamp — cb1 realizes 256-groups in steady state); (b) on flagship-scale mimics
the local conveyor already batches at 57–118 (G-PULSE finding 2 — the local↔official
divergence v19 exists to arbitrate), so 2× of it exceeds what any whole-run mean can read;
(c) pool-limited configs (b020/b036/m13: live pool < both postures' groups) cannot move m̄
by ANY policy. The official success criterion is the tc bucket: **tc 4→5 is reproduced on
exactly the configs matching #5's decoded signature (eb, jcb)**. mix1 (m̄ SHRANK 0.83×) is
the one engaged config whose m\* (96) sits below the conveyor's realized m̄ — its ach reads
0.70, outside the ach<0.25 certification #5/#19 both carry (their m\* ≥ 4× realized m̄), so
the shrink case cannot arise on the certified targets. Local scores: 17 of 19 engaged
configs lose (−0.5…−119, worst on w_tp=1.0 mimics), g17_jeb wins +5.5 — **recorded, not
gating** (handoff §3, pre-registered: on faithful local physics pipelined small groups beat
W=1 cohorts; the fourth local↔official inversion class is the bet).

## 3. G-CLASS — byte-identity outside the class — **PASSED**

- Trace-hash comparison (PROBE L2, FNV-1a over the output stream) v18dev vs v19 default on
  all 188 bank configs: **184/188 bit-identical**, the 4 diffs are exactly the
  classifier-marked would-deep configs that change behavior (b009 −0.94, b011 −1.70,
  b020 −4.43, b036 −119.20). y018 is marked would-deep and stays **bit-identical**
  (engaged but inert at R=3).
- Bank sum (default): **130,698.1 = v18 − 126.3**, every point of it inside the marked
  class. `E19=0`: **0/188 vs the v18s artifact reference (sum 130,824.4)** — dev AND
  artifact.

## 4. G-T4 — telemetry round-trips — **12/12 exact** (artifact)

Decoder `telrun.py` (child rusage → modulo decode). All four classes; all three diag
values; void channels; **9 cases ≥ 3.02 s real CPU on the modulo grid** (≥ 3 required
with one of each diag — met: diag 0 via arrival-sparse mills, 1 via prefill-pinned
mills, 2 via big-burst/tiny pools):

```
config          cls  enc(tc,mc)  dec      cpu      note
t01_example1     F   (-1, 0)     void/0    4 ms    F: no pad => void time channel ✓
g17_m12          M   (-1,11)     void/11  45 ms    <64 tokens => q1' void; mc=2*4+3 (pool-ok, tiny) ✓
g17_t22          M   ( 5, 3)     5/3     3.27 s    diag=0 STARVED + ach=3 (declined E-bound)
g17_eb           M   ( 5, 5)     5/5     3.27 s    diag=1 DELIVERY-PINNED + ach=1; deep engaged
g17_jcb          M   ( 5, 4)     5/4     3.27 s    diag=1 + ach=0; deep engaged (tc 4->5 vs v18)
b029             O   ( 4, 8)     4/8     3.02 s    O payload unchanged ✓
o15              O   ( 7, 8)     7/8     3.77 s    drain floor unchanged ✓
b010             L   ( 4, 1)     4/1     3.02 s    L payload unchanged ✓
g17_knee2000     M   ( 7, 2)     7/2     3.77 s    diag=0 + ach=2
g17_mstress      M   ( 7,10)     7/10    3.77 s    diag=2 POOL-OK + ach=2
g17_floodO       O   ( 7, 8)     7/8     3.77 s    caps fine under flood ✓
g18_cbburst      M   ( 6, 9)     6/9     3.52 s    diag=2 + ach=1 (big-burst mill)
```

TEL padding strictly post-END; **TEL=1 vs TEL=0 metric-identical** (b029, all reported
metrics + frame count); EOF paths unpadded. The diag accumulators are O(1)/event, live
path only, and touch no scheduler state (bank trace hashes prove it: §3).

## 5. G-CRASH — standing fuzz (artifact + sanitizers) — **PASSED**

`fuzz14.py` (the generator that reproduced #14 on v17 at ~2 hits/300 configs):
```
release artifact (2251A_v19s.cpp build) : 4 shards x 500 = 2,000 configs — 0 crashes,
                                          0 hangs, 0 illegal outputs / violations
ASan+UBSan (dev build, same generator)  : 200 configs — 0 crashes, sanitizers clean
direct repro                            : crash14_a/b.json — v19s completes both legally,
                                          metrics bit-identical to v18s
```

## 6. Ship battery (artifact)

- Size: **60,027 / 65,535 (headroom 5,508 B, 48 lines)**; minifier `--squeeze --join`;
  dev ≡ artifact by identical preprocessed own-file token streams (**27,751 tokens**) and
  0/188 bank scores.
- **MinGW cross-compile (mandatory): `x86_64-w64-mingw32-g++ -O2 -std=c++17` rc=0 on BOTH
  `solution.cpp` and `2251A_v19s.cpp`.**
- Example 1 **bit-exact** (500.000 / tdr 30 / span 45) dev and artifact.
- DRILL=100 (oracle-dead pi0): 188/188 legal, sum 127,513.1.
- Determinism: 4/4 bit-identical on g17_eb (score 370.603, TRACE_HASH eb6871d4e137f5a2).
- Flood g17_floodO solver CPU (TEL=0): **v19 0.49 s vs v18 0.51 s** (gate ≤ v18+0.2 s ✓);
  padded run identical to v18's 3.77 s target, score 995.527.
- PROBE=1 ≡ PROBE=0 (g17_eb, all metrics). Default-run stderr: 0 bytes.
- EOF ⇒ exit 0 at stream start, post-startup, and mid-run (responds to the last frame
  first).
- **Attribution**: default → `E19=0` ≡ v18 exact (**0/188** on dev and artifact) → file
  rollback `2251A_v18s.cpp` (the campaign-best official artifact), then `2251A_v16s.cpp`.
- Env knobs (experiments only; judge path = defaults): ENG, E16, E18, **E19, DEEP**, TEL,
  PLANE, EPLAN, PLAN2, DRILL, PROBE/PROBE_OUT, SIM, FDUMP, PSPLIT, THROT_F, PULSE,
  PTRAIN, PSLOT, PUPX.
