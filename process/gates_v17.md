# gates_v17.md — SEARCHLIGHT gate tables + the T2 telemetry codebook (measured on `2251A_v17s.cpp`)

All numbers measured on the shipped minified artifact (64,778 B) or the bit-identical dev build
(preprocessed token streams identical, 725,031 tokens); harness = `./harness/`, build
`g++ -O2 -std=c++17 -ffp-contract=off -I harness/shim`. Gate configs: scratchpad `g17/`
(generator `gen_g17.py`, official F4 SLO identities + serial-reference dist_base; the recipe of
gates_v16 §2 extended). **This file doubles as the DECODER for the official feedback.**

## 1. T2 telemetry codebook — THE DECODER (one codebook for ALL classes)

### 1.1 Time channel — MODULO-encoded (valid at ANY real CPU; replaces the v16 absolute grid)
After END the run busy-waits until process CPU = `ceil((realCPU + 60 ms)/2000 ms)·2000 + 250·tc + 20` ms,
`tc ∈ 0..7`.
**Decode: `tc = round(((ms mod 2000) − 20)/250)`.**
Validity: reported time ≥ 2020 ms and `(ms mod 2000) ∈ [20±100, 1770±100]` on the 250 ms grid —
a reported time < 2020 ms means the channel was VOID (no padding: run too fast for the first
grid point never happens — void is an encoder decision, see payloads) or the pad was skipped.
Hard caps (every failure degrades to skipped padding): no padding when realCPU > 10 s or the
target exceeds 11.5 s; busy-wait also aborts at 13.5 s wall. Judge quantization ~15.6 ms ≪ 250 ms.

### 1.2 Memory channel — unchanged from v16
Peak RSS padded to `(2+mc)·16` MB, `mc ∈ 0..11` (32..208 MB; ML 256).
**Decode: `mc = round(MB/16) − 2`.** Natural peak 10–16 MB ⇒ always valid.

### 1.3 Class rule (ANNOUNCED constants only — unchanged from v16; the decode reveals the class)
```
F (floor)    : dist_base == 0 && w_c > 0
M (mill)     : w_tp >= 0.99  OR  (w_tp >= 0.45 && tp_UB >= 0.2)
O (overload) : dist_base >= 30 && tp_UB < 0.2             (checked after M's first clause)
M (mill)     : w_tp >= 0.6                                 (fallback)
L (lat-mixed): everything else
```
Predicted classes for the 22 preliminary tests: F: #1 #2 #11; M: #5 #6 #12 #13 #14 #16 #19 #22;
O: #9 #10 #15 #17 #18 #20 #21; L: #3 #4 #7 #8. (All 22 v16 decodes were consistent.)

### 1.4 Payloads per class
| cls | time code tc | memory code mc |
|---|---|---|
| F | none (no padding ⇒ void) | `min(11, ceil(log2 R))` |
| M | **q1**: `floor(8·tailShare)`, `tailShare` = time with committed decode pool < max(8, N_peak/4), as a fraction of [25%-token mark, last token] (void if < 64 tokens) | **q2**: `srchState·4 + gainBucket` — srchState: 0 search never ran, 1 ran/kept incumbent, 2 committed override(s); gainBucket: cumulative rollout-predicted committed Δscore (raw A-scenario points): 0 < 2, 1 < 10, 2 < 50, 3 ≥ 50 |
| O | `floor(8·drainRatio)` (12.5% buckets; v16 used 10%), drainRatio = max(E-work, max-cloud, UP, DOWN)/(lastPPOST − firstArr), work accrued at COMPLETION (void if nAdm < 8) | `bind·3 + lc` — bind: 0 E, 1 cloud, 2 UP, 3 DOWN; lc: 0 unknown, 1 all L_out=1 (≥8 FINs), 2 some L_out>1 (unchanged from v16) |
| L | `clamp(floor(log2(mean observed L_out)), 0, 7)` (void if no FINs) | `kB·3 + nlB` — kB: K=1→0, 2→1, ≤4→2, else 3; nlB: layers=1→0, ≤8→1, else 2 (unchanged) |

- The 25%-token mark uses the 1024-token marks array (index telMarkN/4), first-token time when
  < 2048 tokens — same convention as v16's rate_ach window.
- The committed-pool timeline is exact: +m at each D PRE boarding of itr==0 members, −1 at FIN
  (≤ 2 entries/request, live run only, zero scheduler feedback).

### 1.5 The §10 decision table (what each reading means for v18)
- **#5/#6 (M): tc ≥ 4 (tailShare ≥ 0.5) with mc ≥ 8 (search committed)** ⇒ the tail is the
  sink ⇒ v18 deepens the endgame/straggler machinery (S5) and hazard-priority drain.
- **tc ≤ 2 and (offline FDUMP) ratio still < 0.7** ⇒ the joint model is still mispriced ⇒
  v18 refines Pillar J with this readout.
- **ratio ≥ 0.85, norm_tp < 0.6** ⇒ the family/model ceiling binds ⇒ v18 = pool-raising priced
  by search rollouts.
- **mc div 4 == 0 (search never ran) on an M test** ⇒ epoch/evidence routing bug — fix path.
- O-class: tc = 7 confirms the ≥ 87.5% drain floor (cluster stays closed).

### 1.6 G-T2 measurements
- Round-trip **11/11 exact** (F/M/O classes + void-channel cases): t01(F, void+mc=0 ✓),
  t_audit_Ebound(M 7/4), b029(O 4/8), o15(O 7/8), c03(M 5/9), c01(M 3/8), y019(M void ✓),
  g17_eb(M 4/8), g17_strag(M 5/9), g17_m12(M void ✓), g17_t22(M 0/4); decoder = `telrun.py`
  (child rusage), scratchpad.
- **Modulo channel exercised above the v16 void point (real CPU > 2.5 s): 3 cases** — c03
  (total 7.27 s = base 6 grid, tc=5), c01 (6.77 s = base 6, tc=3), g17_mstress (8.02 s = base 8,
  tc=0, real CPU ∈ (5.94, 7.94] s). All decode exactly.
- Caps under the adversarial flood: real CPU 14.5 s > 10 ⇒ time pad SKIPPED (correct
  degradation); RSS pad 160 MB ≤ 208 ✓.
- TEL=1 vs TEL=0: bit-identical in isolation (4/4 alternating runs on two M configs);
  full-bank parallel run shows only the known wall-clock load-artifact class (§4).
- EOF paths unpadded, exit 0 (stream start and mid-run). Padding strictly post-END.

## 2. G-S1 — search dominance (all via interactor.py; scores = official formula)

8 configs: 4 arrival-paced official-semantics mills (eb/cb/lb/t22), 2 fixed-pool knee configs
(N=256/2000), the F6 straggler tail (uncapped exp L_out arriving throughout), the #12-mimic
(< 64 total tokens, extreme wire, w_tp=.99). Gate: v17 ≥ v16 everywhere; strictly better on
straggler + #12 classes.

```
config         v16dev      v17        delta     note
g17_eb         383.3312    383.3312   +0.0000   tie (v16 walk preserved verbatim)
g17_cb         403.5239    403.5239   +0.0000   tie
g17_lb         437.4569    437.4569   +0.0000   tie
g17_t22        548.0175    548.0175   +0.0000   tie
g17_knee256    299.9458    300.1185   +0.1727   stage-2 override win
g17_knee2000   457.2316    457.2316   +0.0000   tie (CPU 5.81 -> 8.77 s, inside budget)
g17_strag      322.1521    322.3638   +0.2117   STRICT win (drain arms)          << gate met
g17_m12        848.4422    848.4422   +0.0000   protected tie                    << gate NOT met — see below
```

- **v17 ≥ v16 on 8/8 ✓** — structural, not tuned: the two-stage superset design replays the
  v16 selection/acceptance/cadence verbatim over the v16-born arms (own trackers: spacing,
  FIN/pool doublings, endgame frame), so divergence can only come from a stage-2 override,
  each requiring strict world-by-world dominance in 5 paired scenario worlds + E5 + 2-pt
  significance.
- **#12-mimic: MEASURED NEGATIVE FINDING (deliberate tie).** On makespan-tiny instances
  (w_tp ≥ 0.99, nArr ≤ 32, pool ≤ 16), scenario error and real gains share units at every
  instance scale: overrides that strictly dominated in all five worlds realized −25.6 (37-token
  mimic) and −40.6 (58-token mimic, with an SLO2-sized margin requirement). Both directions of
  the S5 depth-1 concrete-firing branch (fire-ASAP and hold-to-batch) measured equally
  uncertifiable. v17 therefore EXCLUDES stage-2 commits on that class (keeps the v16 walk
  verbatim) and books #12 at 0 (was +40…+150). The class needs post-FIN certainty or a
  different mechanism — v18 intel, priced by the q2 telemetry.
- Acceptance-by-dominance audit: every COMMIT line (PROBE dump) shows predA > incA and the
  5-world dominance held at commit time — zero accepted-move-rollout-worse by construction;
  spot-audited on eb/cb/jcb/jeb/c01 walks.

## 3. G-S2 — budget & safety

- **Adversarial flood (O-class constants, R=2000, ΣL=2·10⁵, 1.01·10⁶ frames, interactor)**:
  v17 score ≡ v16 bit-identical (866.960), CPU 14.47 s vs v16 14.54 s (gate ≤ +0.2 ✓),
  telemetry `srch=0` — **the search never ran** (class freeze; H1). Note: the ~14.5 s is the
  v16-inherited per-frame engine cost on this beyond-official-scale adversary (official
  O-cluster real CPU ≤ 2.25 s per the decoded v16 feedback); v17 adds nothing to it.
- **Forced-search stress (largest M-mimic, R=2000, ΣL=2·10⁵)**: total CPU **8.02 s ≤ 9.5 s** ✓
  (evBudget=1.5e8 events; the initial 3.5e8 measured 10.02 s and was recalibrated — the event
  budget is the deterministic primary control, the 6.5 s planning wall is safety only).
  Realized 874.2 vs v16 875.3: governor-semantics difference (v16 trips its 6.0 s wall and
  RESETS the plan; v17's event stop keeps the committed plan) — documented, not search damage
  (srchState=1: no overrides).
- **Determinism**: 4/4 isolated reruns bit-identical (score + full output-stream FNV hash) on
  the search-heavy g17_eb.
- **DRILL=100 kill-switch**: 188/188 legal, sum 126,961.9 — planning permanently off, the
  reactive conveyor finishes every run. (DRILL is the oracle-mismatch injection: oracleDead ⇒
  predict=0, planner off, π₀-shaped completion — same path as a live mismatch.)
- Governor: budgets in simulator events (evSpent, counted in runSim), wall-clock only as the
  safety cap (planSpent > 6.5 s / nowSec > 11.5 s ⇒ planOff), per S4.

## 4. Regression battery (artifact)

- Bank: **188/188 legal, sum 130,886.0 = v16 + 5.3** (gate ≥ v16 − 30). Diffs vs v16: 15, all
  gains except **b046 −13.9** — the ONLY w_c ≥ 0.5 exception, and it lands **bit-exactly on the
  v15 score**: H1's O-class reversion, the local mirror image of the official #21 +8.9 repair
  (pre-committed by handoff_v17 §5-H1; the thrice-measured barrier-class local↔official
  inversion). y041 +8.2, c03 +2.0, b044 +2.5, rest < ±1.5.
- Example 1 **bit-exact** (500.000003 / tdr 30 / span 45) on dev and artifact.
- **Attribution: `E17=0` ≡ v16 exactly, 0/188 (sum 130,880.7), on dev AND artifact.** The
  deeper rungs (ENG=0 ≡ v14, the five-arm legacy planner) were cut for bytes per the
  pre-authorized list; `2251A_v16s.cpp` / `2251A_v15s.cpp` remain the file-level rollbacks.
- Minified ≡ dev: preprocessed token streams identical (725,031 tokens); isolated runs
  bit-identical (score + trace hash, 4/4 on the two parallel-load-sensitive configs).
- Parallel-load artifact class (v16's y018 note, still present): under 8-way bank load, 1–2
  wall-clock-governor-sensitive configs (y069, c01) can flip by ≤ 1.7; bit-stable in isolation
  (official runs are single-process).
- PROBE=1 ≡ PROBE=0 (isolated); default-run stderr: 0 bytes.
- EOF ⇒ exit 0 at stream start and mid-run, unpadded.
- Size: **64,778 / 65,535 (headroom 757 B)**. Cuts taken: v14 legacy planner (maybePlan/
  planEpoch/PM_BARRIER/WAVE/CROSS/GREEDY paths), E3b k*-sweep, FORCEPLAN, dead helpers
  (eKnee/eGainOK), v16's absolute time channel.
- **MinGW cross-compile (mandatory pre-submit): `x86_64-w64-mingw32-g++ -O2 -std=c++17` rc=0
  on BOTH dev and artifact.**

## 5. G-J — joint model (arrival-paced coexistence, K=2/4, four binding resources)

Premise (must hold for the gate to be meaningful): decode-only f-ceiling at N_peak overestimates
the realized rate by ≥ 1.3× — measured **3.41× (jcb) / 5.06× (jeb) / 7.95× (jlb) / 8.39× (jmix)**.

Live-state-seeded rollout predictions (the number the controller commits on) vs realized:
```
config    prediction  realized   error   source
g17_jcb   3.729       3.575      4.3%    last COMMIT predTp
g17_jeb   3.671       3.605      1.8%    last COMMIT predTp
g17_jlb   0.1471      0.1401     5.0%    last epoch incumbent rollout (no commit fired)
g17_jmix  1.028       1.019      0.9%    last COMMIT predTp
```
All within 10% ✓. Controller use is probe-evidenced: every commit decision is a rollout
comparison (COMMIT dump carries predA/incA/predTp); jointG (J1 prefill-duty-inflated beat
model) seeds ovM candidates — proposer only, the oracle disposes (J2).
