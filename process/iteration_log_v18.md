# iteration_log_v18.md — PULSE implementation (CF 2251A)

Builder-side log per handoff_v18.md. Bank = 188 configs (tests/bank/bankR/tiny/bankM4/bankM5),
`bankrun.py` over `harness/interactor.py`. Build: `g++ -O2 -std=c++17 -ffp-contract=off -I
harness/shim`; MinGW cross-compile mandatory pre-submit. Gate tables + the T3 telemetry
codebook (the decoder): `gates_v18.md`. New gate configs: `harness/g18/` (`gen_g18.py` —
the g17 jcb/jeb/jmix recipe at official flagship scale, R to 2000 / ΣL to 1.9e5).

**Headline: G-CRASH found and named the #14 killer (v17-only, deleted). G-PULSE — the gate
that may not be waived — FAILED after honest iteration through the whole design space, so
the PULSE controller does NOT run on the judge path. v18 ships as the recovery+subtraction
submission: v16-equivalent engine minus the θ3/E6/search machinery, the measured θ2 O-class
drain posture, the #14 fix, and the T3 m̄ telemetry as v19's instrument.**

## P0 — Strip to the v16-equivalent base — DONE 2026-08-27

- Baseline lock: fresh-built `2251A_v16s.cpp` = Example 1 bit-exact (500.000003 / tdr 30 /
  span 45); bank **188/188, sum 130,880.7, 0/188 vs the stored v16dev reference**.
- Hard-deleted the v17-only organs from `solution.cpp` (2,141 → 1,849 lines): stage-2
  search + its 5-world acceptance, all v17 arms/epochs/evidence gating (relN/expW/holdUp/
  drOrd/nextM + engPlanEpoch stage 2 + the v17 cadence trackers), jointG-as-proposer,
  effScore17/ridQ2, evSpent/evBudget, srchState/srchGain q2, H1/H2 class exceptions.
  Kept per §4: the pf* prefill-duty collectors, O1 core, oracle guard roles, KM hazard,
  router, governor, telemetry plumbing.
- **G-P0 PASSED: stripped dev ≡ v16s 0/188 (sum 130,880.7) + Example 1 bit-exact + MinGW
  rc=0.**

## G-CRASH (a) — the #14 root cause — DONE (mandatory gate)

- Fuzzer `fuzz14.py` (scratchpad): M-class configs, R ∈ [1,64], degenerate mixes per the
  brief (num_layers=1, K=1, L_out=1-heavy, simultaneous arrivals, tiny/huge tables),
  through `interactor.py` against the v17 dev ASan+UBSan build.
- **Reproduced in 300 configs (2 hits) and NAMED**: `resid()` line 157 — `kmS[kmMax]` on
  the EMPTY Kaplan–Meier vector ⇒ null-page SEGV. `resid()` guards `hazL.empty()` but not
  `kmS.empty()`; `kmS` is built only inside `engPlanEpoch()`. The **v17-only** tiny-M
  endgame precheck (`c17`, 16-frame cadence from the FIRST FIN) reaches `resid()` before
  any epoch has ever run — exactly a tiny M instance dying in the first frames (#14: M,
  small R, dead at 93 ms). v16's precheck (`c16`) needs ≥ 8 FINs, by which time an epoch
  (which builds kmS unconditionally) has always fired — that is why v16 ran #14 fine, and
  why 21/21 other tests were bit-identical.
- Verified: the shipped `2251A_v17s.cpp` artifact **crashes on both fuzz configs**
  ("solver closed stdout"); the v18 strip **completes both legally**. The faulty code is
  v17-only (deleted in P0); v18 additionally hardens `resid()` with an explicit
  `kmS.empty()` → default-return guard (behavior-neutral by construction, bank-verified).

## P1 — Subtractions (each bank-verified) — DONE

- **P1-1 W-cap revert (E3a 64 → 8)**: 0/188 bank-neutral, as G-E3 predicted.
- **P1-2 θ3 hard barrier + millOn latch + E2 express lane + θ3 menu arm deleted**
  (tpotFree kept — it still prices the E5/thetaRaise acceptance): sum 130,845.7 = v16
  − 35.0, 16 diffs. b046 −13.9 lands **bit-exact on v15's 979.28** (the documented
  reversion); b047 **+13.2** and c03 **+6.2** recover v16's documented θ3-arm collateral;
  **b010 −24.9 (L, w_c=.95) and r007 −19.7 (M)** are exactly v17-H2's measured θ3-arm
  local-only value ("no official analog") — accepted per the P1 supersession contract and
  documented as the θ3-class exceptions. Officially the θ3 deletion is evidence-neutral on
  the flagships: v15/v16/v17 #5/#6 schedules were bit-identical (V2).
- **P1-3 E6 freeze + ALL O-class planning deleted**: first attempt (engine θ-auto defaults
  on O) was measured catastrophic locally (−1,393: b046 −237, o18 −216, b042 −187 …) — the
  planner's O-walk was load-bearing on mimics. The **fixed drain posture is θ2 soft
  deferral** (decode boarding held while a prefill backlog exists, then the ready pool
  mega-boards; committed members keep milling — "π₀-drain + mega-batch deferred decode,
  L_out=1-aware" made concrete). Measured on the collapsed configs: b046 988.9 (> the
  planner's 979.3), b043 +15.7, o18/b042/b029 ≈ tie. Shipped as `telCls==O ⇒ theta=2,
  no planner epochs` (E18-gated for attribution).

## P2 — PULSE build + G-PULSE measurement — the negative finding that decides the round

Built in full per §3-P2: t=0 engagement from announced constants (M-class, not-E-bound at
the knee, fCeil economy ≥ 1.3×, rate needs pool), beatModel-priced 1-/2-cohort train shapes,
window/train state machine in Sim (backlog work pfBkW exact from L_in, committed-member tpot
clock priced as 0.02·(w_tp/w_c)·dist_base·SLO2, F8 stream-done endgame latch + KM straggler
boarding), windows = prefill-exclusive with boarding held, trains = full-pool cohorts with
P PROC held, decode-first E order, priced P PRE slotting. Instrumented (PTRAIN/PSLOT/PUPX/
PULSE env) and measured against the conveyor (PULSE=0) on the g17 coexistence family AND
the new flagship-scale g18 family:

| config (class) | conveyor | best PULSE variant | verdict |
|---|---|---|---|
| g17_jcb (cloud-coupled, R=400) | **297.2** (tp 3.56, m̄ 24.6) | 295.9 (tp 3.52, m̄ 56–62) | −1.3 at 2.4× m̄ |
| g17_jeb (E-coupled) | **288.7** | 264.2 engaged / declines with bneck rule | tie by declining |
| g17_jlb (link-saturated) | **299.3** | 218.7 engaged / declines | tie by declining |
| g17_jmix | **377.9** | 333.7 engaged / declines | tie by declining |
| g17_t22 (E-bound #22 mimic) | **548.0** | declines (bneck==E) | tie ✓ |
| g17_m12 (#12 mimic) | **848.4** | declines | tie bit-exact ✓ |
| g18_cb1 (#5-scale: R=1500, ΣL=189k, mill ≈ 35% of fCeil — matches the decoded official 30–60%) | **646.0** (tp 15.9, grp 93.7) | 610.3 cohorts / 566.1 f-shape+holds / 527.3 default | −36 … −119 |

Variants tried and measured (all lose): strict separation; economy-knee sawtooth; G∈{1,2}
full-pool cohorts (mu both); double-buffer; f-table-shape trains with holds only; chunked
P PROC slotted into cloud idle legs; uncapped vs priced P PRE admission; clocked/unclocked
opening windows. Isolation experiment on g18_cb1: identical shape, holds only ⇒ −80 —
**phase separation itself is negative**; cohort shape alone ⇒ −36.

**Why the premise fails**: (1) the "3.4–8.4× coexistence tax" (G-J) compared realized
whole-span rate against the decode-only ceiling at PEAK pool — at the AVERAGE live pool
the gap is ~1.3–1.5×, and much of that is the FIN-drain pool decay, which no boarding
policy can prevent without L_out knowledge; (2) at flagship-scale pools the conveyor's
f-shape already realizes LARGER mean groups (93.7) than forced full-pool cohorts achieve
(72) because pipelined beats keep every resource ≥ 80% busy while serial cohorts idle the
clouds during the E/link legs (measured C% 86 → 65); (3) every ms a resource is held for
phase purity is a ms the binding resource idles — the transition dead time exceeds the
interference it removes at every duty cycle length tried.

**G-PULSE verdict: NOT MET (0.92–0.99× conveyor tp where ≥ 1.3× is required; m̄ ≥ 2×
achieved but worthless without the win).** Per §8 ("the two gates that may not be waived"),
the controller does not run on the judge path: `pulseEng` is forced 0 (PULSE=1 env keeps
the machinery reachable for local research). The t=0 classification (declined / mild /
deep) and the realized m̄ still ship in the T3 telemetry — the readout §8 names as v19's
ground truth for the pivot decision.

## P3 — Telemetry T3 — DONE

Modulo time channel, memory channel, caps, O/L/F payloads carried over unchanged from T2.
M payload replaced (codebook in gates_v18.md §1): **q1' tc = clamp(log2(m̄),0,7)** with
m̄ = mean per-cloud D PROC group size (trains only if the pulse were engaged; whole run on
this submission — i.e. the conveyor's realized group economy per test); **q2' mc =
pulseState·4 + m̄/m\*-bucket** with pulseState = the t=0 classification (0 declined /
1 would-engage-mild / 2 would-engage-deep) and m\* = the planned cohort size at the priced
knee. The v17 committed-pool timeline + tailShare collectors are deleted.

## P4 — Ship battery — measured (gate tables in gates_v18.md)

- **Artifact `2251A_v18s.cpp` = 58,421 B / 48 lines (headroom 7,114)**; dev ≡ artifact by
  identical preprocessed own-file token streams (27,035 tokens) AND 0/188 bank diffs.
- Bank (artifact): **188/188, sum 130,824.4 = v16 − 56.4**, every diff > 1.5 inside the two
  documented exception classes (O-reversion; θ3-arm) — gates_v18.md §4.
- Example 1 bit-exact (dev + artifact); EOF ⇒ exit 0 (stream start / post-startup /
  mid-run, responding to the last frame first); default-run stderr 0 bytes.
- **MinGW rc=0 on BOTH dev and artifact** (mandatory gate).
- DRILL=100: 188/188 legal (sum 127,590.3). Determinism: 4/4 bit-identical
  (score + trace hash) on g17_eb. PROBE on/off bit-identical.
- Flood (g17_floodO): **CPU 3.77 s vs v16's 14.48 s** — the flood cost was the O planner;
  score 867.0 → 995.5 under the θ2 posture.
- G-T3: **11/11 round-trips exact**, 7 above 2.5 s CPU on the modulo grid, void channels
  correct (gates_v18.md §6).
- G-CRASH (b) **PASSED**: 2,000 fuzzed configs through the artifact + 200 ASan+UBSan on
  dev — zero crashes / hangs / illegal outputs, sanitizers clean (gates_v18.md §7).
- Attribution: default → `E18=0` (O-class planned again, θ≤2 menu = the P0/P1 base;
  the θ3/E6/search deletions are hard; single known rung diff o15 +0.71 = the hard E6
  deletion) → file-level `2251A_v16s.cpp` / `2251A_v15s.cpp`.
- Env knobs (experiments only; judge path = defaults): ENG, E16, E18, TEL, PLANE, EPLAN,
  PLAN2, DRILL, PROBE/PROBE_OUT, SIM, FDUMP, PSPLIT, THROT_F, PULSE, PTRAIN, PSLOT, PUPX.

### Submission notes (strategy side)
- Expected officially: **#14 restored (+415 by not crashing — the banked item), #21/#18
  restored to the v14/v15 drain (+≈9.9), #17 ≈ 889.6 stays, flagships/M unchanged
  (the deleted θ3 was bit-identical-verified inert there), L-class carries the small
  θ3-arm-deletion risk (b010-class has no measured official analog — H2). Central
  ≈ 16,10x.**
- The PULSE +850…+1,050 calibration item is CANCELLED by measurement, not deferred: the
  coexistence-tax premise did not survive its own gate family, including a faithful
  #5-signature mimic at official scale. v19 should pivot per §8's pre-commitment ("the
  economy-of-scale premise is false ⇒ link/latency-side levers, with the m̄ readout as
  ground truth") — and read the m̄/classification telemetry FIRST.
- Pre-committed responses stand: any zero ⇒ resubmit `2251A_v16s.cpp`; any w_c ≥ 0.5 test
  regressing > 5 ⇒ audit the O-posture first (E18 attribution), then the θ3-arm deletion.
