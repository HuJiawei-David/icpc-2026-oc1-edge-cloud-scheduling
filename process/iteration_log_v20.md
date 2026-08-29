# iteration_log_v20.md — FLANK implementation (CF 2251A)

Builder-side log per `handoff_v20.md` (the implementation contract; where it conflicts
with predecessors it wins). Bank = 188 configs (tests/bank/bankR/tiny/bankM4/bankM5),
`bankrun.py` over `harness/interactor.py`. Build: `g++ -O2 -std=c++17 -ffp-contract=off
-I harness/shim`; MinGW cross-compile mandatory pre-submit — done, rc=0 both files.
Gate tables + the T5 telemetry codebook (the decoder): `gates_v20.md`.

**Headline: all four moves shipped, default-on, one bundle. D1 flips DEEPMILL default-off
(finals hygiene; DEEP=1 keeps the knob alive). Move A is the endgame-exact receding drain
solver — concrete firing-decision search on the bit-exact oracle, plan drives the wire
directly, conveyor is the only fallback; its local upside sits exactly where the contract
aimed it (straggler drains +4.9, the official-semantics #13-mimic +2.1, the #12-mimic
strictly better). Move B ships the T5-L binding-cause instrument plus the B2b UP-link HOL
guard (+60 on the official-semantics L family); B2a was built, measured negative on its
own D3 gate, and cut with cause. Move C ships the UP-feed guarantee for the
DELIVERY-PINNED pair. Bank lands at v18-line +33.0 with every regression inside the
clause; `E20=0` ≡ v19 and `E19=0` ≡ v18 bit-exact (0/188, dev and artifact).**

## G-P0 — v19 base rebuilt and locked — PASSED 2026-08-28

- `solution.cpp` (v19 dev) fresh-built: Example 1 bit-exact (500.000 / tdr 30 / span 45);
  bank **188/188, sum 130,698.1, 0/188 vs the stored v19s artifact reference**; `E19=0`
  ≡ v18s **0/188** (sum 130,824.4); MinGW rc=0 on dev and `2251A_v19s.cpp`.

## Move D1 — DEEPMILL default-off + the E20 ladder — built first, gated (G-DOFF PASSED)

- New `E20` switch above `E19` (`E19=0` forces `E20=0`, so the documented ladder
  `default → E20=0 ≡ v19 → E19=0 ≡ v18` holds verbatim). Under E20, `deepEng` requires
  explicit `DEEP=1`; `DEEP=-1/0/1` semantics otherwise unchanged.
- Measured: the 4 would-deep bank diffs of v19 recovered exactly (b036 +119.2 back to
  1000.00); mimic recoveries mstress +194.7 / dp19 +0.39 / strag +1.06 / strag2 +0.96
  (the local mirror of G-DEEP's 17/19 losses); g20_t13 −0.53 the one local negative.
  Official cost: #5's measured +0.07 returns; the finals stop carrying a posture that
  loses on every faithful local config.

## Move B1 — T5-L telemetry (the instrument; built before the mechanisms)

- Binding-delay decomposition over ARR→P POST, O(1) at the same pre-mutation tick sites
  as the T4 diag, counts derived from `stCnt` (no new counters, no scheduler state —
  proven by the 0/188 rung identities). UP/DOWN causes subtract the exact service floor
  Σ X(L_in) at encode time. Codebook + the pre-declared repack deviation (cause·3+mag,
  magnitude over dominant-share — 16 codes don't fit mc's 12, and magnitude is what the
  v21 matrix branches on): `gates_v20.md` §1.5. Round-trips 13/13 exact on the artifact.
- Time channel = drainShare buckets (drain-shaped vs arrival-shaped, the #4
  discriminator), replacing mean-L_out per the handoff's stated preference (mean L_out
  is already-decoded knowledge: [2,4) across the cluster).

## Move B2 — the L-cluster mechanisms

- **B2b — UP-link HOL guard (F7): the yield.** Hold a large-L_in P PRE while decode UP
  traffic is imminent. Shipped pricing: X(L_in) > 0.5·SLO2, decode volume must outlast
  the P PRE lead time (S+ppre — a hold that outlives its own justification is waste),
  age cap SLO1, and (mid-sequence member exposed OR X(L_in) > 4·SLO2 — the colossal-
  transfer clause that keeps the llat-class win). Official-semantics family: l3 +12.3
  (tdr 1828→1708), llat +48.3 (tdr 20594→17367), five ties, zero regressions.
  Measured dead ends (kept in gates §4; do not re-derive): the unpriced 0.5·SLO2 hold
  (tpot 27.5→145.6 on l8), the no-lead-time variant, gapExposed-only at 2·SLO2.
- **B2c — decode-interleave cap**: t=0-priced from the announced table
  (2S+dpre(m)+dpost(m) ≤ 0.25·SLO1, floored at gNStar/K so tdr is never bought with
  unpriced tpot). Fires-but-inert on the one local config with the physics (g20_lcloud);
  zero cost anywhere; priced insurance, L-only (the M/#13 extension is a v21 decision
  on T5 evidence — an M-wide cap would touch #5/#6 against S1/§9).
- **B2a — preemptive chunk-split: built, measured, CUT with cause.** Three variants
  measured (qAdmit-competitor: −5..−7 on tiny many-cloud configs; same-cloud-only: 0
  everywhere; latency-priced ladder: −0.26..−0.31 on g20_lcloud). Fails §6-D3's
  strict-improvement clause on exactly the full-information physics where local gating
  is valid — cut; the v19 late-arm is byte-unchanged. This is the D3 discipline working
  as designed: the gate exists so a plausible mechanism with measured-zero yield does
  not ride to the finals.
- **#3 rider**: B2b/B2c key on telCls==L and fire at K=1 (l3 wins +12.3 at K=1); the
  chunk-lattice rider died with B2a. Booked 0 per the handoff.

## Move C — prefill-throughput feed (DELIVERY-PINNED mills)

- **The audit** (handoff §5): the conveyor is ALREADY prefill-first everywhere it
  matters — E-order ord0 (P POST, P PRE ahead of decode), P PROC-first cloud order,
  admission throttle structurally disarmed at wTp ≥ 0.7. The one real gap: epochs where
  a backlog exists and NOTHING sits anywhere in the UP pipeline — every non-P PRE E task
  then leaves the uplink idle for its whole duration.
- **upFeed**: P PRE outranks everything on E in exactly those epochs. Key: telCls==M &&
  wTp ≥ 0.98 — the certified diag=1 pair (#19 w_tp 1.0, #16 .98) plus wire-bound #12;
  #5/#6/#22 excluded by construction (S1/§9). Measured: dp19 +0.39 (tp +1.3%, UP
  occupancy 97.3→98.7%); engagement is rare by design (the audit's finding), matching
  the handoff's +10..+50 booking and near-zero-risk mandate.
- The "pieces overlap transfer/compute so the assigned cloud starts before the full L_in
  lands" sub-lever is REJECTED with cause: the statement's piece rules require the full
  input-stage UP XDN before the first piece — the premise is factually wrong.

## Move A — ENDGAME-EXACT (the centerpiece; G-END PASSED)

Built exactly to the §3 shape, with two pre-declared deviations:

- **Engagement**: telCls==M, oracle alive, F8 stream-done (the same lull + mixOK
  identity engPlanEpoch uses, factored into `lullOK`), hazard-projected remaining tokens
  ≤ T_exact=2,048 (kmBuild + KM residual medians — the v17 endgame projection), checked
  every 32 frames; receding re-solve at every FIN surprise (a D POST survivor), with a
  deterministic 25%-pool-drain backoff after no-gain solves.
- **The search**: horizon = the KNOWN work (every live request's lout := itr+1 — no
  scenarios, no L_out guessing inside a solve); candidate 0 = the conveyor's own
  continuation; deviations are epoch-local concrete edits of the conveyor's action set
  {HOLD_E, DPOST_NOW, DPRE_ALL, DPROC_ALL, PPROC_FULL, HOLD_ALL} in the first 48 branch
  epochs, chained greedily ≤ 4 rounds (LDS + chaining in place of the handoff's
  "DFS-with-memo" — deterministic, budget-bounded; deviation ids DPRE_BIG and DPROC_HOLD
  measured value-free on the battery and cut). Budgets: events only in decisions
  (per-solve ≤ 4e6, global 1.2e8, env XEVB); wall-clock stays governor-safety only.
- **Objective (pre-declared deviation from the raw §3 guards)**: the exact score formula
  PRIMARY, horizon makespan SECONDARY, F6 hazard-age earliness LAST. The raw
  "wTp≥0.99 ⇒ makespan-only" guard was measured to misprice the saturated-ntp #12-mimic
  (sim gain, realized −0.6 tpot damage); score-primary keeps the guards as tie-breaks —
  exactly where a saturated or dead component makes the score blind. Adoption strict at
  7e-8 (a 0.02 margin measured r025 −13.1: trajectory chaos, reverted); age-tie alone
  never adopts (ties keep the incumbent = no plan installed).
- **Commit path (the v17 fix)**: the winning plan's action trace drives the wire
  directly (`x_fire`), with per-frame busy+legality dry-run BEFORE queue consumption and
  exact pi0-queue consumption (`xCn`) mirroring policy. maybeEngPlan idles while a plan
  drives. Fallback to the conveyor on: ARR (stream wasn't done), oracle death, desync,
  budget exhaustion, gate-drop, force-liveness — and ties.
- **The livelock find (G-CRASH class, fixed pre-ship)**: a plan act that diverged
  (FIN-surprise world) could be gate-dropped AFTER its members were consumed; restitute
  then re-queued members whose state no longer matched → a permanently stale queue entry
  → the conveyor recycled it forever → STUCK (reproduced deterministically on g17_m12).
  Fixed twice over: the pre-consume dry-run (a failed plan frame now falls back to the
  conveyor with queues untouched) and state-guarded restitute (members re-queue only
  into their own state's queue — behavior-neutral for ordinary drops, proven 0/188 on
  both rungs). Without the local gate battery this was a plausible official zero.
- **Results** (gates §3): strictly better on the #12-mimic (m12b +0.125), the straggler
  classes (strag +4.88, strag2 +0.006), and the official-semantics #13-mimic (t13
  +2.11); ≥ conveyor on all nine; engaged-but-declined on the K=1/L=1 corner (correct);
  bankR net +33.0 via the receding drains (r007 +19.9) with all negatives ≤ 0.95.
  bankM5/c01 never latches (non-official SLO semantics — mixOK can't fire) — documented,
  and the official #13 satisfies F4 by definition.

## The size campaign (65,535 is a hard wall)

The new organs cost ~14 KB minified against 5,508 B headroom. Paid for by, in order:
the PULSE phase-machine (env-dead on every rung since the v18 G-PULSE verdict —
classification/telMStar/pulseDeep kept byte-identical), simMain/SIM=1 (the FDUMP decode
workflow survives on the normal entry point), knob flattening (E16/E18/PLAN2/PULSEOV/
EPLAN/PSPLIT-env/THROT_F-env/XWIN/XRND/XMARG/TEXACT-env), B2a deletion, exRun merged
into runSim as nullable deviation/record hooks (rung-identical when null — proven
0/188), the reach struct reduced to its class, probe-name and dump-string compaction
(formats in gates §1.6), and dead pulse pricing. Final artifact **65,366 B (headroom
169)**. Every cut verified against both rungs (0/188 twice) after each round.

## Gates — summary (tables in gates_v20.md)

- **G-P0 / G-DOFF / G-END / G-L / G-T5**: PASSED (above; tables and codebook in gates).
- **G-CRASH PASSED**: 2,000 fuzzed configs through the artifact (4 shards × 500) —
  0 crashes / 0 hangs / 0 illegal outputs; 200 ASan+UBSan on dev — clean; crash14_a/b
  complete legally, scores bit-identical to v18s/v19s (crash14_a's 0.000 is its
  legitimate score on every build back to v18).
- **Ship battery**: Example 1 bit-exact (dev+artifact); DRILL=100 188/188 legal
  (127,590.3); determinism 4/4 (g17_strag, single trace hash); stderr silent; EOF ⇒
  exit 0 at all three entry points; token streams dev ≡ artifact (30,734) and 0/188;
  MinGW rc=0 both; size 65,366 ≤ 65,535; attribution `E20=0` ≡ v19s 0/188 and
  `E19=0` ≡ v18s 0/188 (dev and artifact); flood CPU (TEL=0, quiet) 0.57 s vs v19's
  0.52 s (≤ +0.2 gate ✓ — an earlier 1.43 s reading was fuzz-shard contention);
  PROBE=1 ≡ PROBE=0 (b010 bit-identical); worst M-stress 8.56 s = the inherited v18
  planner profile (v18s itself: 9.14 s on the same mimic).

## Ship — 2026-08-28

`2251A_v20s.cpp` = **65,366 B / 49 lines**. Attribution: default → `E20=0` ≡ v19 exact
(0/188) → `E19=0` ≡ v18 exact (0/188) → file rollbacks `2251A_v19s.cpp` (campaign-best
official artifact), `2251A_v18s.cpp`. Env knobs (experiments only): ENG, E19, E20, DEEP,
TEL, PLANE, DRILL, PROBE/PROBE_OUT, FDUMP, MV20 (move bitmask: 2 B2b / 4 B2c / 8 upFeed /
16 Move A), XEVB, LB2T, LB2H.

### Submission notes (strategy side)
- One bundle, default-on. **Insurance stands: any zero ⇒ resubmit `2251A_v19s.cpp`.**
- **Decode T5 FIRST** (gates_v20.md §1), then branch on the pre-registered handoff §10
  matrix — no re-litigating. The L-cluster reading (cause × mag × drainShare) is the
  primary product; the #13/#12 deltas decide the Move-A deepening row.
- Expected official: F/O bit-identical to v19; #5 −0.07 (D1); the M drains carry the
  solver upside (drain-shaped mills moved locally; #13's 50–62% tailShare is the target);
  the L-cluster carries B2b (its local wins live on exactly the UP-HOL physics the
  cluster's fingerprints allow); #19/#16/#12 carry upFeed. Central per handoff §10:
  +150…+400 ⇒ 16,26x–16,51x, with T5-L making v21 surgical either way.
- **D2 stands pre-registered in gates_v20.md §9** (the finals clean build) as a standing
  ship-battery item — every future session inherits it until it ships.
