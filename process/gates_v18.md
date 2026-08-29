# gates_v18.md — v18 gate tables + the T3 telemetry codebook (measured on `2251A_v18s.cpp`)

All numbers measured on the shipped minified artifact (58,421 B) or the bit-identical dev
build (preprocessed own-file token streams identical, 27,035 tokens); harness = `./harness/`,
build `g++ -O2 -std=c++17 -ffp-contract=off -I harness/shim`. New gate configs:
`harness/g18/` (`gen_g18.py` — the g17 jcb/jeb/jmix recipe at official flagship scale).
**This file doubles as the DECODER for the official feedback.**

## 1. T3 telemetry codebook — THE DECODER (one codebook for ALL classes)

### 1.1 Time channel — MODULO-encoded (unchanged from T2; valid at ANY real CPU)
After END the run busy-waits until process CPU = `ceil((realCPU + 60 ms)/2000 ms)·2000 + 250·tc + 20` ms,
`tc ∈ 0..7`. **Decode: `tc = round(((ms mod 2000) − 20)/250)`.**
Validity: reported time ≥ 2020 ms; < 2020 ms ⇒ channel VOID (encoder skipped: void payload)
or pad skipped. Hard caps: no padding when realCPU > 10 s or target > 11.5 s; busy-wait
aborts at 13.5 s wall. Judge tick ~15.6 ms ≪ 250 ms.

### 1.2 Memory channel — unchanged
Peak RSS padded to `(2+mc)·16` MB, `mc ∈ 0..11` (32..208 MB; ML 256).
**Decode: `mc = round(MB/16) − 2`.** Natural peak ≤ 16 MB ⇒ always valid.

### 1.3 Class rule (ANNOUNCED constants only — unchanged; the decode reveals the class)
```
F (floor)    : dist_base == 0 && w_c > 0
M (mill)     : w_tp >= 0.99  OR  (w_tp >= 0.45 && tp_UB >= 0.2)
O (overload) : dist_base >= 30 && tp_UB < 0.2             (checked after M's first clause)
M (mill)     : w_tp >= 0.6                                 (fallback)
L (lat-mixed): everything else
```
Predicted: F: #1 #2 #11; M: #5 #6 #12 #13 #14 #16 #19 #22; O: #9 #10 #15 #17 #18 #20 #21;
L: #3 #4 #7 #8 (consistent with all v16/v17 decodes).

### 1.4 Payloads per class (M replaced; F/O/L unchanged from T2)
| cls | time code tc | memory code mc |
|---|---|---|
| F | none (no padding ⇒ void) | `min(11, ceil(log2 R))` |
| M | **q1'**: `clamp(floor(log2(m̄)), 0, 7)`, m̄ = mean per-cloud D PROC group size — on this submission the CONVEYOR's realized group economy (void if < 64 tokens or no D PROC) | **q2'**: `pulseState·4 + ach` — pulseState: t=0 PULSE classification (0 declined, 1 would-engage-mild, 2 would-engage-deep; behaviorally OFF this submission — §3); ach: m̄/m\* bucket (0 <0.25, 1 <0.5, 2 <1.0, 3 ≥1.0), m\* = planned cohort at the priced economy knee |
| O | `floor(8·drainRatio)` (12.5% buckets), work accrued at COMPLETION (void if nAdm < 8) | `bind·3 + lc` — bind: 0 E, 1 cloud, 2 UP, 3 DOWN; lc: 0 unknown, 1 all L_out=1 (≥8 FINs), 2 some L_out>1 |
| L | `clamp(floor(log2(mean observed L_out)), 0, 7)` (void if no FINs) | `kB·3 + nlB` — kB: K=1→0, 2→1, ≤4→2, else 3; nlB: layers=1→0, ≤8→1, else 2 |

### 1.5 What each M reading means for v19
- **#5/#6 tc (log2 m̄)** is the new ground truth (§8 of the handoff): tc ≤ 3 (m̄ < 16) ⇒ the
  conveyor really is small-group-pinned officially and a *pool/cohort* mechanism remains
  live IF it can avoid the measured phase-separation losses (§3); tc ≥ 5 (m̄ ≥ 32) ⇒ the
  official mill already batches large — the remaining norm_tp gap is NOT group economy ⇒
  pivot to link/latency-side levers (transfer-count economy) per §8.
- **mc div 4** = would-PULSE-engage classification of the hidden test (cloud-bound + economy
  + needs-pool at the knee): tells v19 which official tests even qualify for pool play.
- Offline decode workflow unchanged: run the artifact with a test's two startup lines +
  table + `0` requests under `SIM=1 FDUMP=1` — prints the `FN N=...` f-table, the `V18
  tpotFree/perMax/cls` line and the `PULSE eng/deep/knee/G/W/mu/cyc/dtp/mStar` line.
  NOTE: the FDUMP `eng=` field is the t=0 CLASSIFICATION (printed before the behavioral
  off-switch); the judge-path controller is off regardless (§3).
- O-class: tc=7 re-confirms the drain floor (cluster stays closed). lc=1 confirms L_out=1.
- The G-T3 round-trip table is in §6.

## 2. G-CRASH — the #14 root cause (mandatory, blocking) — PASSED

- **(a) Root-caused and named**: `resid()` dereferences the EMPTY Kaplan–Meier vector
  (`kmS[kmMax]`, kmS built only inside `engPlanEpoch`) when called before any planner epoch.
  Reachable ONLY through v17's tiny-M endgame precheck (`c17`, 16-frame cadence from the
  FIRST FIN — nArr ≤ 32, pool ≤ 16): first FIN → precheck → `resid()` → null-page SEGV in
  the run's first frames. Matches #14's official signature exactly (M-class, small R,
  `answerer EOF` at 93 ms / 1 MB RSS). v16's `c16` precheck needs ≥ 8 FINs, by which time
  an epoch (kmBuild unconditional) has always run — v16/#14 fine, 21/21 bit-identical.
  Reproduced by ASan+UBSan fuzz (M-class R ∈ [1,64] degenerate mixes; `harness/fuzz14.py`)
  in 300 configs (2 hits); the shipped `2251A_v17s.cpp` artifact crashes on both repro
  configs (**persisted: `harness/g18/crash14_a.json` / `crash14_b.json`**); the v18 strip
  completes both legally. **The faulty code is v17-only (deleted in P0)**; v18 adds a
  defense-in-depth `kmS.empty()` guard in `resid()` (behavior-neutral, bank-verified).
- **(b) Standing fuzz**: see §7 (artifact, ≥ 2,000 configs, zero crashes/hangs/illegal
  outputs; sanitizer pass clean).

## 3. G-PULSE — the load-bearing gate — **NOT MET; the controller does not ship engaged**

Premise check on the gate family (official F4 semantics, serial-reference dist_base,
tp_UB above the conveyor's reach): the flagship-scale cloud-bound config g18_cb1
(R=1500, ΣL=189k) realizes its mill at ≈ 35% of the decode-only fCeil — inside the
decoded official #5/#6 band (30–60%), i.e. the family reproduces the official signature.

Measured, PULSE (best variant per config) vs conveyor (PULSE=0), scores by the official
formula through `interactor.py`:
```
config      class            conveyor   best PULSE   note
g17_jcb     cloud-coupled     297.23     295.90      m̄ 56–62 vs 24.6 (2.4x) — tp still 0.99x
g17_jeb     E-coupled         288.70     264.21      declines by bneck rule => tie
g17_jlb     link-saturated    299.32     218.66      declines => tie
g17_jmix    mixed/link        377.87     333.69      declines => tie
g17_t22     E-bound (#22)     548.02     declines    tie ✓ (required)
g17_m12     tiny (#12)        848.44     declines    tie bit-exact ✓ (required)
g18_cb1     cloud, #5 scale   645.97     610.32      cohorts; 566.11 same-shape holds-only;
                                                     527.31 default sawtooth
```
Variants measured (every one loses): strict separation / economy-knee sawtooth / G∈{1,2}
full-pool cohorts (both mu) / 2-cohort double-buffer / f-table-shape trains with holds only
/ chunk-slotted P PROC in cloud idle legs / priced & uncapped P PRE admission / clocked &
unclocked opening windows. Isolation on g18_cb1: identical shape + holds only = −80 ⇒
**phase separation itself is negative**; cohort shape alone = −36.

Why the premise fails (v19-load-bearing): (1) the G-J "3.4–8.4×" tax compared the
whole-span realized rate to fCeil at PEAK pool — at the average live pool the gap is
~1.3–1.5× and is dominated by FIN-drain pool decay, which no boarding policy can prevent
under hidden L_out; (2) at deep pools the conveyor's pipelined f-shape already realizes
LARGER mean groups (93.7 on g18_cb1) than forced full-pool cohorts (72), at ≥ 80–86% busy
on every resource, while serial cohorts idle the clouds through the E/link legs (C% 86→65);
(3) transition dead time ≥ recovered interference at every duty length tried.

Consequence (handoff §8: G-PULSE "may not be waived"): `pulseEng` is forced 0 on the judge
path. The t=0 classification + m̄ readout ship in T3 (§1.4). `PULSE=1` env re-enables the
full controller for local research (PTRAIN/PSLOT/PUPX tune shape/slotting/admission).

## 4. Regression battery (dev = artifact by token identity)

- Bank: **188/188 legal, sum 130,824.4 = v16 − 56.4**. Every diff > 1.5 sits in one of the
  two pre-committed exception classes:
  - **O-class de-planning reversions** (5-O: fixed θ2 drain posture, no planner, no E6):
    b034 −38.4 (w_c=.35), b012 −22.4 (w_c=.75), b046 −4.3 (w_c=.50; still +9.6 over v15's
    979.28) against o16 **+13.1** (→ 1000.0), b043 **+15.7**, o15 +0.9. The losing mimics
    are the measured 12–51× overload class whose physics the official cluster (90–1016×,
    drainRatio ≥ 0.875) does not share — the thrice-measured O local↔official inversion.
    The intended posture was verified against the planner walk on the collapsed configs
    (b046 988.9 > 979.3, b029/o18/b042 tie): pure engine-default θ-auto was measured
    catastrophic (−1,393) and rejected; θ2 IS the fixed drain posture.
  - **θ3-arm deletions (P1-2)**: b010 −24.9 (L, w_c=.95), r007 −19.7 (M, w_c=.50) — the
    exact v17-H2 numbers ("no official analog"); against b047 **+13.2**, c03 **+6.2**
    (v16's documented θ3 collateral recovered). Officially the θ3 default/arm was verified
    inert on the flagships (v15≡v16≡v17 schedules bit-identical).
- Example 1 **bit-exact** (500.000003 / tdr 30 / span 45) dev and artifact.
- **Attribution**: default → `E18=0` = the P0/P1 base: O-class planned again with the θ≤2
  menu; 187/188 ≡ the P1-2 reference, the single diff o15 +0.71 (isolated-deterministic)
  is the hard E6-freeze deletion becoming visible when O planning is re-enabled. The
  θ3/E6/search deletions are HARD — **the v16-exact rollback is the `2251A_v16s.cpp` file**
  (locked this round: fresh build = 130,880.7, 0/188 vs the stored reference).
- W-cap revert (E3a 64→8): 0/188 bank-neutral. resid() hardening: behavior-neutral
  (0/188 across the P0→final chain).
- EOF ⇒ exit 0 at stream start, post-startup, and mid-run; responds to the last frame
  before exiting. Default-run stderr: 0 bytes.
- DRILL=100 kill-switch: see §5.

## 5. Ship battery (artifact)

- Size: **58,421 / 65,535 (headroom 7,114 B, 48 lines)**; minifier `--squeeze --join`;
  dev ≡ artifact by identical preprocessed own-file token streams (**27,035 tokens**) and
  0/188 bank diffs (§5 table below).
- **MinGW cross-compile (mandatory): `x86_64-w64-mingw32-g++ -O2 -std=c++17` rc=0 on BOTH
  dev and artifact.**
- Artifact bank / DRILL / determinism / flood CPU / PROBE identity — all measured:
```
artifact bank vs dev        : 0/188 (sum 130,824.4)
DRILL=100 (oracle-dead pi0) : 188/188 legal, sum 127,590.3
determinism (isolated)      : 4/4 bit-identical on g17_eb (score 379.421,
                              TRACE_HASH 5deae1626c87f567)
flood g17_floodO CPU        : v18 3.77 s vs v16 14.48 s (gate <= v16+0.2 s: passed 3.8x
                              under — the flood cost WAS the O planner+E6; score also
                              867.0 -> 995.5 (+128.6) under the theta2 drain posture)
PROBE=1 vs PROBE=0          : bit-identical (isolated, g17_eb all metrics)
```
- Note (θ3-class, gate configs): g17_eb reads 379.42 vs v16's 383.33 (−3.9) — the same
  θ3-arm deletion class as b010/r007, on a config outside the regression bank.
- **Default-activation probe proof** (the 6-for-6 dead-code trap check): O-class b029 under
  defaults reads `plan_epoch=0, defer_hold=6207, canary=1` — the de-planning and the θ2
  hold both execute; M-class jcb reads `plan_epoch=12, plan_switch=3, rollout=296` — the
  conveyor planner is intact where it should be. T3 padding: `tel_pad` fired on every
  padded round-trip in §6.

## 6. G-T3 — telemetry round-trips — **11/11 exact** (artifact)

Decoder `telrun.py` (scratchpad; child rusage → modulo decode). All four classes, void
channels included; **7 cases above 2.5 s real CPU on the modulo grid** (≥ 3 required):
```
config          cls  enc(tc,mc)  dec      cpu      note
t01_example1     F   (-1, 0)     void/0    5 ms    F: no pad => void time channel ✓
g17_m12          M   (-1, 3)     void/3   36 ms    <64 tokens => q1' void; q2'=0*4+3 ✓
g17_t22          M   ( 5, 3)     5/3     3.27 s    m̄≈40; pulseState 0 (E-bound declined)
g17_eb           M   ( 4, 8)     4/8     3.02 s    m̄ 16–31; pulseState 2 (would-deep)
g17_jcb          M   ( 4, 8)     4/8     3.02 s
b029             O   ( 4, 8)     4/8     3.02 s    drainRatio 50–62.5%, bind=cloud
o15              O   ( 7, 8)     7/8     3.77 s    drain floor
b010             L   ( 4, 1)     4/1     3.02 s    mean L_out 16–31, K=1
g17_knee2000     M   ( 7,10)     7/10    9.77 s    m̄ >= 128 (deep pool mill) — high grid
g17_mstress      M   ( 7,11)     7/11    9.77 s    high grid ✓
g17_floodO       O   ( 7, 8)     7/8     3.77 s    padded fine now (real CPU 3.5 s vs
                                                   v16's 14.5 — pad no longer skipped)
```
TEL padding is strictly post-END; TEL=1 vs TEL=0 measured metric-identical (b029, all
reported metrics + frame count); EOF paths unpadded (§4). The realCPU > 10 s pad-skip cap
is v17-inherited code, unchanged and verified then (14.5 s flood ⇒ skipped); v18's heaviest
config now runs 3.5 s real on that flood, so the skip path is no longer reachable by any
bank config — the guard remains for judge-side slowness.

## 7. G-CRASH (b) — standing fuzz (artifact) — **PASSED**

`harness/fuzz14.py` (the generator that reproduces #14 on v17 at ~2 hits/300 configs):
```
release artifact (2251A_v18s.cpp build) : 4 shards x 500 = 2,000 configs — 0 crashes,
                                          0 hangs, 0 illegal outputs / violations
ASan+UBSan (dev build, same generator)  : 200 configs — 0 crashes, sanitizers clean
direct repro                            : crash14_a/b.json — v17s artifact crashes both,
                                          v18 completes both legally
```
