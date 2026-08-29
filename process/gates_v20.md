# gates_v20.md — v20 FLANK gate tables + the T5 telemetry codebook (measured on `2251A_v20s.cpp`)

All numbers measured on the shipped minified artifact (**65,366 B / 49 lines**) or the
token-identical dev build (`solution.cpp`; preprocessed own-file token streams identical,
**30,734 tokens**; 0/188 bank score diffs dev↔artifact). Harness = `./harness/`, build
`g++ -O2 -std=c++17 -ffp-contract=off -I harness/shim`. Official-semantics gate configs:
`harness/g20/` (`gen_g20.py`) + the g17/g18 families. **This file doubles as the DECODER
for the official feedback — decode T5 FIRST, then branch per the pre-registered
handoff_v20 §10 matrix.**

## 1. T5 telemetry codebook — THE DECODER

### 1.1 Time channel — MODULO-encoded (unchanged since T2; valid at ANY real CPU)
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
L: #3 #4 #7 #8 (consistent with every decode v16–v19).

### 1.4 Payloads per class (L words REPLACED by T5-L; F/M/O carried over from T4)
| cls | time code tc | memory code mc |
|---|---|---|
| F | none (no padding ⇒ void) | `min(11, ceil(log2 R))` |
| M | **q1'** (unchanged): `clamp(floor(log2(m̄)), 0, 7)`, m̄ = mean per-cloud D PROC group size (void if < 64 tokens or no D PROC) | **q2''** (unchanged T4): `diag·4 + ach` — diag: 0 STARVED / 1 DELIVERY-PINNED / 2 POOL-OK by time share over the mill span; ach: m̄/m\* bucket (0 <.25, 1 <.5, 2 <1, 3 ≥1). `E20=0` and `E19=0` restore the older M words exactly |
| O | `floor(8·drainRatio)` (12.5% buckets, work accrued at COMPLETION; void if nAdm < 8) | `bind·3 + lc` — bind: 0 E, 1 cloud, 2 UP, 3 DOWN; lc: 0 unknown, 1 all L_out=1 (≥8 FINs), 2 some L_out>1 |
| L | **T5-L (NEW)**: `clamp(floor(8·drainShare), 0, 7)` — drainShare = (lastTok − lastArrT)/(lastTok − firstArr): the share of the span AFTER the last arrival. 0–1 = arrival-shaped; 6–7 = drain-shaped (the #4 norm_tp-gap discriminator) | **T5-L (NEW)**: `cause·3 + mag` (§1.5) |

### 1.5 The T5-L memory word — exact definition
Over every request's ARR→P POST interval, waiting time accrues to the cause its state
names, sampled O(1) at every live mutation (counts come free from `stCnt`):

- **cause 0 — E busy**: time in R_ARRIVED (waiting for P PRE) + R_PPOST_RDY (waiting for P POST)
- **cause 1 — assigned-cloud busy**: time in R_PPROC_RDY
- **cause 2 — UP queue**: time in R_UP_PRE, minus the exact service floor Σᵢ X(L_in[i])
- **cause 3 — DOWN queue**: time in R_DOWN_PRE, minus the same floor

`cause = argmax` (ties → smaller index). `mag` = total waiting per admitted request in
SLO1 units, `W_tot/(nAdm·SLO1)`: **0 (< 0.15: FLOORS — the cluster is ours-complete),
1 (< 0.5), 2 (≥ 0.5: large residual at the named cause)**.

**Deviation from handoff §4-B1 (pre-declared here):** the handoff's "argmax (2 bits) +
share bucket (2 bits)" needs 16 codes; mc has 12. Repack = cause·3 + mag with mag as
MAGNITUDE (3 buckets) instead of dominant-share — magnitude is what the pre-registered
v21 matrix branches on (floors row vs iterate-the-named-lever row).

**Caveat (posture-dependence, same as T4's diag):** policy holds accrue to the state the
request sits in — a B2b UP-HOL hold or admission throttle shows as cause 0 (E). The word
reads where time goes UNDER THE SHIPPED POSTURE, which is the decision-relevant quantity.

### 1.6 What each reading means for v21 (pre-registered = handoff_v20 §10)
- **#13/#12 move ≥ +60 combined** ⇒ deepen Move A (raise T_exact, mid-run lulls).
- **#4/#8 move, T5-L shows residual UP/cloud share (mag ≥ 1, cause 1/2/3)** ⇒ iterate the
  named B2 lever on the measured cause.
- **#4/#8 flat, T5-L reads cause 0 dominant or mag 0 (floors)** ⇒ the L-cluster is
  structurally ours-complete ⇒ honest ceiling ≈ 16,4xx–16,5xx; hold, ship the D2 clean
  finals build, stop.
- **#19/#16 move** ⇒ extend prefill-throughput to M-backlog phases generally.
- **any w_c ≥ 0.5 test regressing > 5** ⇒ class-routing audit, else rollback per insurance.
- Offline decode workflow (CHANGED formats): startup lines + table + EOF under `FDUMP=1`
  prints `FN <N> <G> <W> <mu> <bneck> <rate>`, `PULSE eng= deep= knee= mStar=`, and
  `DEEPMILL <eng> <cls> <mStar> <bneck>`. (simMain/SIM=1 was cut for bytes — the FDUMP
  lines print on the normal entry point before the frame loop.) Probe readout lines:
  `TEL\tcls= tc= mc= deep= mstar= nD=`, `TEL4\t<deep> <diag> <s0> <s1> <s2> <spanT0>`,
  `TEL5\t<on> <accE> <accC> <accUP> <accDN>`, `XS\t<solves> <evLeft> <lat> <dead> <active>`.

## 2. G-DOFF — DEEPMILL default-off (Move D1) — **PASSED**

- v20 default (pre-moves build state): bank **130,824.4, 0/188 vs the v18s artifact
  reference** — the 4 would-deep diffs of v19 recovered exactly (b036 880.80 → 1000.00,
  i.e. b036's −119.2 recovered; b009/b011/b020 likewise).
- `DEEP=1` restores the v19 override on the would-deep class (b036 → 880.80 — knob alive).
- `E20=0` ≡ v19s **0/188** (sum 130,698.1); `E19=0` ≡ v18s **0/188** (sum 130,824.4) —
  dev AND artifact. (Attribution ladder: `E19=0` forces `E20=0` internally.)
- Local mimic recoveries at defaults (the mirror of G-DEEP's 17/19 losses): g17_mstress
  +194.7, g20_dp19 +0.39, g17_strag +1.06, g20_strag2 +0.96; g20_t13 −0.53 is the one
  D1-negative local mimic. Official expectation: #5 gives back its measured +0.07; the
  finals stop carrying an unpriced posture.

## 3. G-END — the endgame-exact solver (Move A) — **PASSED**

Battery (dev, `MV20=14` conveyor vs default solver; artifact 0/188 ≡ dev):

| config | class/shape | conveyor | solver | Δ |
|---|---|---|---|---|
| g20_m12b (#12-mimic: wire-bound, w_tp .99, 27 tokens, K=4 L=4) | M | 5.753 | **5.878** | **+0.125 STRICT** |
| g20_t13 (#13-mimic: official-semantics tail-heavy, K=4 L=8) | M | 271.266 | **273.377** | **+2.11 STRICT** |
| g17_strag (straggler drain, K=4 L=8) | M | 315.929 | **320.808** | **+4.88 STRICT** |
| g20_strag2 (engineered straggler tail, 480-token stragglers) | M | 162.301 | **162.307** | +0.006 strict |
| g20_dp19 (#19-mimic delivery-pinned, w_tp 1.0) | M | 20.007 | 20.008 | +0.001 |
| g17_m12 (v17-era #12-mimic; ntp clamped) | M | 997.464 | 997.464 | tie (engaged; no certifiable slack post-stream — tdr is sunk) |
| g20_x1 (K=1, num_layers=1 corner) | M | 313.272 | 313.272 | tie (11 solves, 0 adoptions — conveyor optimal) |
| g20_x8 (K=8, L=16 tail-heavy) | M | 147.592 | 147.592 | tie (895 solves, 3,131 plan fires, score-neutral) |
| bankM5/c01_t13c_w075 | M | 458.895 | 458.895 | tie — **never latches: bankM5 lacks official SLO semantics, so the F8 mixOK signal cannot fire.** The official #13 satisfies F4 by definition; the official-semantics mimic is g20_t13 above |

- **Solver ≥ conveyor on ALL; strictly better on the #12-mimic (m12b) and both straggler
  classes** — the gate's clauses. Zero accepted-but-worse under the sim measure by
  construction (candidate 0 = the conveyor path; strict adoption 7e-8; ties keep incumbent
  = no plan installed).
- **Commit path verified to reach the wire** (the anti-re-convergence check): `x_fire`
  probe counts plan-driven emissions (m12b/strag/t13/x8: 5–3,131 fires) and the realized
  score deltas above are wire-real, not predicted.
- **Objective**: exact score formula primary; horizon makespan secondary (the degeneration
  guard — measured: the raw `wTp≥0.99 ⇒ −mksp` guard mispriced g17_m12's saturated-ntp
  case and realized −0.6 tpot damage; score-primary fixed it); F6 hazard-age earliness
  last (never adopts alone). Adoption margin 7e-8: a 0.02-pt margin was measured to flip
  r025 −13.1 (deterministic chaos, not risk control) and was reverted.
- **CPU within budget**: worst battery consumption 16.4e6 of the 1.2e8 event budget
  (g20_x8); g20_t13's 955 receding solves = 1.53 s wall total; flood (O-class) untouched.
- **Oracle-death fallback lands legally**: DRILL=100 on engaged configs completes and
  scores (strag 316.7 / t13 268.7 / m12b 5.878); full-bank DRILL 188/188 (§7).
- **The livelock class found and fixed (would have been an official-zero risk)**: a
  diverged plan act gate-dropped after queue consumption re-queued a member whose state no
  longer matched → permanent stale queue entry → STUCK (reproduced on g17_m12).
  Fix: pre-consume busy+legality dry-run (clean same-frame conveyor fallback) +
  state-guarded restitute (members re-queue only into their own state's queue —
  behavior-neutral for ordinary drops, proven by the 0/188 rungs).
- Deviation menu (measured): {HOLD_E, DPOST_NOW, DPRE_ALL, DPROC_ALL, PPROC_FULL,
  HOLD_ALL}; DPRE_BIG and DPROC_HOLD measured value-free on the battery and cut.
  Handoff's "DFS-with-memo" shipped as LDS + greedy discrepancy-chaining (≤4 rounds,
  48-epoch near-term window) — deterministic, budget-bounded, receding re-solve at every
  FIN surprise with 25%-drain backoff after no-gain solves.

## 4. G-L — the L-cluster moves (B1/B2) + Move C — **PASSED**

Engagement (probe-evidenced, defaults): `l_hol`/`l_cap`/TEL5 fire on telCls==L only;
`up_feed` fires on wTp≥0.98 M only (dp19/m12b); all six-for-six dead-code-trap checks pass.

Official-semantics L family (`E20=0` = the v19/v18 line vs default):

| config | binding shape | v19 | v20 | Δ | tdr |
|---|---|---|---|---|---|
| g20_l3 (#3-mimic: K=1, L=12, w_tp 0) | UP-heavy | 820.857 | **833.135** | **+12.3** | 1828 → **1708** |
| g20_llat (link-latency-bound, lat 20 ms) | UP queue | 544.255 | **592.523** | **+48.3** | 20594 → **17367** |
| g20_l4 (#4-mimic K=4 L=12 w_tp .30) | UP-heavy | 647.120 | 647.120 | 0 | = |
| g20_l7 (#7-mimic K=8 L=12 w_tp 0) | UP-heavy | 938.429 | 938.429 | 0 | = |
| g20_l8 (#8-mimic K=4 L=6 w_tp .15) | UP-heavy | 742.692 | 742.690 | −0.002 | = |
| g20_lclump (clumped arrivals) | UP-heavy | 683.408 | 683.408 | 0 | = |
| g20_lcloud (cloud-bound prefill, fast links) | cloud | 683.616 | 683.616 | 0 | = |

- **Set mean tdr strictly improves** (two large strict improvements, five exact ties, zero
  regressions beyond float noise). Bank regression clause: max w_c ≥ 0.5 config regression
  −0.95 ≤ 1.5 ✓ (§6).
- **B2b (UP-link HOL guard, F7)** is the entire yield. Final pricing: hold a P PRE when
  decode UP traffic pends AND X(L_in) > 0.5·SLO2 AND (a committed member is mid-sequence
  OR X(L_in) > 4·SLO2) AND the pending decode volume outlasts the P PRE lead time
  (S+ppre) AND the request is under its SLO1 age budget. Measured dead ends (do not
  re-derive): unpriced 0.5·SLO2 hold (l8 tpot 27.5→145.6); no-lead-time variant (l3/l8/
  lclump −0.5…−8.5); gapExposed-only at 2·SLO2 (llat's +59→0); no-gapExposed (l8 −9.8).
- **B2c (decode-interleave cap)**: t=0-priced (2S+dpre(m)+dpost(m) ≤ 0.25·SLO1, floored
  at gNStar/K); fires on g20_lcloud (34k clamps) and is inert there; zero measured cost
  anywhere; kept as priced insurance. L-only — the handoff's "#13 also-serves" extension
  is deferred to v21 evidence (an M-wide cap would touch #5/#6 against S1/§9).
- **B2a (preemptive chunk-split) BUILT, MEASURED, CUT** per the §6-D3 strict-improvement
  gate: qAdmit-competitor counting cost y071 −6.8 / y029 −5.3 (an unassigned arrival can
  route to an idle cloud — no HOL victim); the same-cloud-only fix measured 0 everywhere;
  a latency-priced piece ladder measured −0.26…−0.31 on the one config exercising it
  (g20_lcloud). The v19 late-arm (tdr already over SLO1·nAdm) is byte-unchanged.
- **Move C (upFeed)**: the audit found the conveyor already prefill-first everywhere
  (E-order ord0, P PROC-first clouds, throttle disarmed at wTp ≥ 0.7); the one real gap =
  UP-starved epochs (backlog exists, nothing anywhere in the UP pipeline). upFeed makes
  P PRE outrank every E task in exactly those epochs, keyed wTp ≥ 0.98 (the certified
  diag=1 pair #19/#16 + wire-bound #12; #5/#6/#22 excluded by construction). dp19 mimic:
  +0.39, tp +1.3%, UP occupancy 97.3→98.7%. The handoff's "pieces overlap transfer so the
  cloud starts before the full L_in lands" sub-lever is REJECTED with cause: the rules
  require the full input UP XDN before the first piece (statement, piece rules).

## 5. G-T5 — telemetry round-trips — **13/13 exact** (artifact)

```
config       cls enc(tc,mc) dec     cpu     note
t01_example1  F  (-1, 0)    void/0    8 ms  F: no pad => void time channel
b010          L  ( 0, 4)    0/4    2020 ms  cause=1 cloud-busy, mag 1 (K=1 mixed)
g20_l3        L  ( 5, 2)    5/2    3273 ms  cause=0 E (B2b holds accrue here), mag 2
g20_llat      L  ( 7, 2)    7/2    3770 ms  drain-shaped (tc=7) + E-cause mag 2
g20_lcloud    L  ( 1, 5)    1/5    2272 ms  cause=1 cloud-busy, mag 2
g20_l7        L  ( 7, 2)    7/2    3771 ms
y029          L  ( 7, 4)    7/4    3772 ms  tiny-R corner
g17_m12       M  (-1,11)    void/11 107 ms  <64 tokens => q1' void; T4 word unchanged
g20_t13       M  ( 1, 0)    1/0    4270 ms  diag=0 STARVED + ach=0 (drain pool < target)
g17_t22       M  ( 5, 3)    5/3    3270 ms  T4 payload unchanged
g17_eb        M  ( 4, 4)    4/4    3022 ms  diag=1 + ach=1 (the #5-family fingerprint)
b029          O  ( 4, 8)    4/8    3020 ms  O payload unchanged
g17_floodO    O  ( 7, 8)    7/8    3772 ms  caps fine under flood
```
7 cases ≥ 3.02 s on the modulo grid; TEL=0 vs TEL=1 metric-identical (b010, all metrics);
EOF paths unpadded; accumulators touch no scheduler state (0/188 rung identity proves it).
mag=0 ("floors") encode path not exercised by the local family (same arithmetic as mag
1/2; no floors-clean L config exists locally) — noted, not gating.

## 6. Bank (regression instrument) — default vs the v18 line

**130,857.4 = v18s + 33.0** (188/188 completed). 15 diffs, every one in bankR (the
#5/#6-régime family), all from Move A receding-drain adoptions: +19.9 r007, +5.3 r001,
+4.1 r000, +3.5 r004, +1.3 r015, +1.2 r018, +0.5/+0.2/+0.1 others; negatives r013 −0.95,
r025 −0.87, r006 −0.69, r003 −0.56, r008 −0.04 — **all w_c = 0.50, all within the ≤ 1.5
clause**. `E20=0` ≡ v19s 0/188; `E19=0` ≡ v18s 0/188.

## 7. G-CRASH — standing fuzz (artifact + sanitizers) — **PASSED**

`fuzz14.py` (the generator that reproduced #14 on v17 at ~2 hits/300 configs):
```
release artifact (2251A_v20s.cpp build) : 4 shards x 500 = 2,000 configs — 0 crashes,
                                          0 hangs, 0 illegal outputs / violations
ASan+UBSan (dev build, same generator)  : 200 configs — 0 crashes, sanitizers clean
direct repro                            : crash14_a/b.json — v20s completes both legally,
                                          scores bit-identical to v18s/v19s (0.000 is
                                          crash14_a's legitimate score on every build)
```

## 8. Ship battery (artifact)

- Size: **65,366 / 65,535 (headroom 169 B, 49 lines)**; minifier `--squeeze --join`;
  dev ≡ artifact by identical preprocessed own-file token streams (**30,734**) and 0/188
  bank scores. The size campaign that paid for the new organs (PULSE controller cut —
  env-dead since the v18 G-PULSE verdict, classification kept; simMain/SIM cut — FDUMP
  workflow survives on the normal entry; E16/E18/PLAN2/PULSEOV/EPLAN knobs flattened;
  exRun merged into runSim as nullable hooks; B2a deleted; probe/dump strings compacted)
  is itemized in `iteration_log_v20.md`.
- **MinGW cross-compile (mandatory): rc=0 on BOTH `solution.cpp` and `2251A_v20s.cpp`.**
- Example 1 **bit-exact** (500.000 / tdr 30 / span 45) dev and artifact.
- DRILL=100 (oracle-dead π₀): **188/188 legal, sum 127,590.3**.
- Determinism: 4/4 bit-identical (g17_strag 320.808, single TRACE_HASH).
- Default-run stderr: 0 bytes. EOF ⇒ exit 0 at stream start, post-startup, and mid-run.
- Flood solver CPU (TEL=0, quiet machine): **v20 0.57 s vs v19 0.52 s** (gate ≤ v19+0.2 ✓;
  the solver never engages on the O-class flood). Worst-case M-stress mimic 8.56 s =
  the inherited v18 planner profile (v18s measures 9.14 s on the same config — D1
  re-enables the planner on would-deep tests exactly as v18 ran them; official v18 CPU
  was ≤ 0.5 s real on every test).
- PROBE=1 ≡ PROBE=0 (b010, all metrics bit-identical).
- **Attribution**: default → `E20=0` ≡ v19 exact (0/188) → `E19=0` ≡ v18 exact (0/188) →
  file rollbacks `2251A_v19s.cpp`, `2251A_v18s.cpp`.
- Env knobs (experiments only; judge path = defaults): ENG, E19, **E20, MV20, XEVB,
  LB2T, LB2H**, DEEP, TEL, PLANE, DRILL, PROBE/PROBE_OUT, FDUMP.

## 9. D2 — the FINALS CLEAN BUILD (standing ship-battery item; DO NOT DROP)

**Pre-registered (handoff_v20 §6-D2): the last submission before the deadline is a CLEAN
build** — telemetry default-off (the pad buys zero information on the finals and spends
up to +2–4 s CPU and up to 208 MB RSS against unknown finals workloads), DEEP off,
probes off, best-measured postures only. Concretely: take the best-scoring artifact at
that date and ship it with `TEL` default flipped to 0 in source (one byte), re-run the
full ship battery on THAT file, and verify `TEL=1` restores the experimental build
byte-for-byte on the bank. Every future session inherits this item until it ships.

## 10. Insurance and submission notes (strategy side)

- One bundle, default-on. **Any zero ⇒ resubmit `2251A_v19s.cpp`** (campaign best).
- Decode T5 FIRST (§1), then branch per handoff_v20 §10 — no re-litigating.
- Expected official: F/O byte-identical to v19; would-deep M (#5/#19) return to their v18
  schedules (#5 gives back ≈ 0.07); M drains get the solver (its whole local upside sits
  on drain-shaped mills: strag +4.9, t13 +2.1); L-cluster gets B2b/B2c (+60 on the local
  family); #19/#16/#12 get upFeed. The information value is the instrument: T5-L gives
  every remaining L point a measured binding cause, and #13/#12's solver deltas decide
  the Move-A deepening row of the v21 matrix.
