# iteration_log_v21.md — DRAINSMITH-A implementation (CF 2251A)

Builder-side log per `handoff_v21a.md` (the consolidated v21 contract; where it
conflicts with `handoff_v21.md` it wins, elsewhere v21 governs verbatim).
Bank = 188 configs (`bankrun.py`), build `g++ -O2 -std=c++17 -ffp-contract=off
-I harness/shim`; MinGW cross-compile mandatory pre-submit. Gate tables:
`gates_v21.md`.

## Session order (contract §A0/§A5: audit FIRST, mechanisms after)

1. **G-P0 PASSED** — v20 rebuilt: Example 1 bit-exact; bank 188/188 sum
   130,857.4, 0/188 dev↔artifact; `E20=0` ≡ v19s 0/188 (130,698.1); MinGW rc=0
   both files.
2. **G-MIM PASSED** — six official-fingerprint L configs (four required + two
   wide-dispersion variants), every one reproducing its target T5 word through
   the shipped binary's own encoder, incl. the floors control landing the FULL
   official #7 word (tc=7 mc=9 DOWN/mag-0). `harness/gen_mim.py` + `mimcheck.py`.
3. **G-HA RUN, branch recorded** — the headroom audit (`harness/ha.py` +
   `refpol.py`, zero artifact bytes, zero submissions). Validity control passed
   after two pre-registered-scope method fixes (own-service floor in LB_cloud;
   control config moved to R=K — the first control run correctly caught the
   speed-K relaxation's pigeonhole blindness). Full table in gates_v21.md.

## The G-HA verdict (the point of the whole amendment)

- **#3 is intrinsic.** On BOTH faithful #3 fingerprints (narrow + wide Lin
  dispersion) the shipped conveyor sits within +0.78/+7.23 score points of the
  preemptive SRPT lower bound — under the pre-registered 40-pt threshold by an
  order of magnitude. In scale-free terms ≥ 95.8% of the K=1 cloud-drain excess
  is queueing no schedule can remove. Ten submissions of #3 immobility now have
  a measured mechanism: the test is at its scheduling floor for any policy.
  **§A2 does not ship. #3 booked 0 (surprise-only).**
- **#8 likewise under threshold** (+3.57/+17.17 < 30) ⇒ booked 0; the generic
  L engine may still move it as surprise.
- **#4's UP-queue residual is real and large**: +100.61 on its fingerprint
  (LB releases ~31% of its conveyor tdr), while the constructive REF captures
  none of it — the recovery lives in genuine schedule search over the UP feed
  order (PPRE_ORDER = the F7 lever), not in any fixed rule. This is the L bet.
- **ALL-INTRINSIC branch fires** (#3 AND #8 below threshold): L-drain bet
  shrinks to #4; freed budget re-aims at #13/#12 (Move 2, the M drains);
  campaign objective = expected finals mean. Recorded BEFORE any mechanism was
  built, per contract.

## The implementation campaign (2026-08-28, after the branch) — what was built,
## what was measured, and what survived

Every mechanism below was built default-on, measured on the G-MIM fingerprints +
the g20/g17 gate families + the 188-config bank, and kept ONLY on measured value.
The session's headline finding: **the audited #4 residual is REACHABLE (+86.7
demonstrated on its fingerprint) but not SAFELY CAPTURABLE by this codebase** —
four independent capture routes each failed a different gate, and the discriminator
that would separate the win from same-fingerprint damage does not exist in any
live-observable quantity.

### The XREL saga (the #4 lever) — built, measured +86.7, cut with cause

1. **The engine alone cannot see #4**: by any lull, every request is irrevocably
   committed to the UP FIFO (P PRE completion queues the transfer; the reorderable
   front is only R_ARRIVED, which an idle E drains instantly). Measured: zero
   engagements on mim4 under the contract's own engagement doors.
2. **XREL (always-on late-binding release)**: hold P PRE while the committed UP
   backlog exceeds a release lead. Measured: **mim4 395.0 → 481.7 (+86.7, tdr
   5,668 vs LB 5,555 — 86% of the audited gap), llat +31.6, l8 +11.1, y072 +46**…
   and **b048 690 → 0.0, b045 −402, y054 1000 → 0, y047 −424**. Damage mechanism:
   on decode-heavy or hopeless-tdr wire geometries the unpriced hold trades tpot
   for tdr blindly (decode transfers slip ahead of held prefills; tpot ×6–60).
3. **Every discriminator failed**: cumulative prefill/decode wire ratio (damage
   done before disarm), forward λ·X(1) test (over-counts latency amortized across
   decode groups — killed llat), instantaneous decode-clear state test (thinned
   the wins, left b048 at 0), flood-scale guard upFree−t > 2·SLO1 (kept y054 but
   not b048), **and the live T5 fingerprint itself: b048/b045/y047 read EXACTLY
   #4's word (L tc=7 mc=8)** — fingerprint keying is impossible.
4. **Scenario-priced plan forms all failed their batteries**: plan-explicit thrF
   unconditional gate (regressed r003/r026/y065 through M-class rollout pricing;
   reverted), Plan.xrel priced through the ensemble (never commits — the mC
   phantom continuation at 1/7 weight cannot justify it; pinned-xrel is WORSE
   than pinned-base on mim4 anyway), raising the mC weight for L (l3 +1.4 but
   lclump −37; reverted). Root cause, recorded for v22: **admission holds price
   ≈ 0 under the C1 none-further assumption — their entire value lives in unseen
   future arrivals — and this campaign's scenario machinery is too weak to carry
   them.** The §A1 prohibition ("the solver is the only authority") proved itself
   in the measurement record.

### Move 2 (M aperture) — both clauses measured negative and reverted

- TEXACT 2,048 → 8,192: **t13 −0.94, x8 −2.21** (bisected; wider M engagement
  realizes sim-optimism through the FIN-surprise path). Reverted.
- The second door (pool ≤ 2·K·m̄): **t13 −0.97** on the exact test it was aimed
  at. Reverted.
- The M-menu deviations (CONCENTRATE / W-collapse / hazard-age): measured
  **exactly 0 on every M gate config** at the ship state (their earlier apparent
  effect rode on the reverted TEXACT). Cut per the D3 discipline.

### Move 1′ (the front-window engine) — built, slimmed by measurement, then cut
### at the size wall

Built to the §A1 shape (window over the first W=64 undispatched P PRE decisions;
SPT/SRPT seeds; NEH-lite + first-improvement swaps/reinsertions/assignment flips/
chunk toggles/P PROC-order toggle; exact-oracle full rollouts — the suffix-cache
prescription was NOT implemented: budgets measured abundant, <0.5% of the global
budget consumed per engaged run; documented deviation). Family-by-family
measurement on the engine's own winning mimics: assignment flips, chunk cuts,
reinsertions ALL noise-level (±0.2) — cut. The slimmed engine's total measured
local value: **≈ +3 points across the entire L battery** (mim8w +2.8, llat +0.3),
zero on the official-dispersion fingerprints — consistent with G-HA's intrinsic
verdict. Determinism 4/4; W32/W64 spot-check found a 0.012 anytime-path
divergence (documented; pricing identical for identically-reached moves).
**At the size wall (67,622 vs 65,535) the engine (3,251 B) was cut**: its measured
value is ≈ 0, and its information payload (the L solverState word) is redundant
with G-HA's already-recorded verdict. §A3's cut ladder was followed to its end.

### What SHIPS in `2251A_v21s.cpp` (64,171 B, headroom 1,364)

- **The byte campaign (§6)**: DEEPMILL override arm deleted (classification
  kept), attribution ladder collapsed to `E21=0` ≡ v20 exact, probe/diag string
  compaction (TEL4/XS/COMMIT/PULSE prints, LB2T/LB2H env reads).
- **T6-M (the submission's information payload)**: mc = solverState·4 +
  gainBucket on the M class (state 0 ⇒ code 3), gainBucket over cumulative
  predicted committed Δscore {<0.5, <8, <64, ≥64}. Round-tripped on the artifact:
  t13 encodes (1,10) = engaged-adopted/predicted-8..64 — and realizes 273.377
  bit-identical, exactly the ambiguity the word exists to expose officially.
- **L words stay T5** (drainShare + residual cause·3+mag — no L solver to
  report; the residual-cause reading remains live evidence).
- Everything v20 otherwise byte-equivalent in behavior: default bank == v20s
  scores; Move A's global event budget 4e8 under E21 (inert on the measured
  battery: worst engaged consumption ~16e6).

## Ship — 2026-08-28

`2251A_v21s.cpp` = **64,171 B / 49 lines (headroom 1,364)**. Content: the §6
byte campaign + the T6-M solverState word; L words stay T5; every schedule
byte-equivalent to v20 at defaults (bank 0/188 vs v20s, sum 130,857.4).
Attribution: default → `E21=0` ≡ v20 exact (0/188) → file rollbacks
`2251A_v20s.cpp`, `2251A_v19s.cpp` (campaign best), `2251A_v18s.cpp`.
Env knobs (experiments only): ENG, E21, TEL, PLANE, DRILL, PROBE/PROBE_OUT,
FDUMP, MV20, XEVB.

Ship battery: Example 1 bit-exact dev+artifact; bank 0/188 vs v20s AND dev ≡
artifact AND `E21=0` ≡ v20s; token streams identical (30,537 / 0 diffs);
MinGW rc=0 both; DRILL=100 188/188 legal sum 127,590.3 (= v20 exact);
determinism 4/4 single trace hash; crash14_a/b legal, scores ≡ v20s; EOF ⇒
exit 0 at stream start + post-startup; stderr silent; PROBE=1 ≡ PROBE=0;
flood wall 1.52 s (≤ v20's 2.07 s + 0.2 ✓); T6 round-trips exact (telrun);
fuzz + ASan legs appended when complete.

### Submission notes (strategy side)

- **What this submission is**: the M-drain solverState experiment + finals
  hygiene, at zero behavioral risk (score-identical to v20 locally by
  construction). Decode T6 FIRST: the M word on #13/#12/#19/#16/#5/#6/#22.
- **Pre-registered reading (per the §10 matrix, updated by this phase)**:
  - #13/#12 read solverState=2 with gainBucket ≥ 1 and flat scores ⇒ the sim
    misprices the official M physics at adoption — the mimic↔official
    divergence is proven for the M drains too ⇒ **STOP; ship D2 on the best
    artifact** (currently `2251A_v19s.cpp` behavior).
  - solverState ≤ 1 on #13 ⇒ engagement-door defect ⇒ ONE fix submission
    allowed, then the row above applies.
  - Any test moved (unexpected) ⇒ iterate per the standing matrix.
- **The campaign arithmetic after this phase**: #3/#8 intrinsic (G-HA), #4
  reachable-but-not-capturable by this codebase (XREL record), M aperture at
  its measured v20 fixed point. The honest remaining upside of THIS paradigm
  ≈ the M-word's option value. 16,700 is out of reach of this codebase; the
  objective is the expected finals mean, protected by D2.
- Insurance: any zero ⇒ resubmit `2251A_v19s.cpp`. **D2 (gates_v20 §9) is the
  standing last submission** — TEL default-off one-byte flip on the
  best-measured artifact, full ship battery re-run on that file.
