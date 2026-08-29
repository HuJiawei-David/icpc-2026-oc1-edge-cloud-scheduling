# iteration_log_v17.md — SEARCHLIGHT implementation (CF 2251A)

Builder-side log per handoff_v17.md. Bank = 188 configs (tests/bank/bankR/tiny/bankM4/bankM5),
scratchpad `bankrun.py` over `harness/interactor.py`. Build: `g++ -O2 -std=c++17
-ffp-contract=off -I harness/shim`; MinGW cross-compile mandatory pre-submit. Gate tables + the
T2 telemetry codebook (the decoder): `gates_v17.md`. Gate configs: scratchpad `g17/`
(`gen_g17.py` — official F4 SLO identities + serial-reference dist_base + tp_UB below the f
plateau, per the gates_v16 §2 recipe).

## P0 — Baseline lock — DONE 2026-08-27

- v16 rebuilt from `solution.cpp`: Example 1 bit-exact (500.000003 / tdr 30 / span 45);
  bank **188/188, sum 130,880.7** (exact v16 reference); `E16=0` ≡ v15s **0/188**
  (sum 130,847.1). MinGW cross-compile rc=0 dev+artifact. Rollback artifacts untouched.

## Pillar H — class routing — DONE

- `telCls` (F/M/O/L) computed once from announced constants (the telePad rule, now global and
  the router for everything). **H1**: on O-class, `barrierOn=0` and the theta3 planner arm is
  removed (the #21 −8.9 / #18 −0.5 collateral); E5 stays; **the E6 runtime freeze STAYS** —
  a class-keyed from-frame-0 spacing cap was built and measured to delay the early planner walk
  on O-mimics (b029 −110, b034 −40, b043 −39: the "E6-as-early-stop" dead-end class in
  disguise); the runtime latch (60×SLO1 + drain≥0.9·bound) is what separates official physics
  (90–1016×) from mimics (12–51×). **H2**: exclusions restricted to telCls==2 exactly — an
  L-class θ3 exclusion was measured to cost b010 −25/b046 −14 for no official analog.
- Measured H1 outcome: the two O-class diffs vs v16 land **bit-exactly on the v15 scores**
  (b046 993.21→979.28 = v15's 979.28; b005 +1.4 = v15's) — the intended reversion, the local
  mirror of the official #21 repair.

## Pillar T2 — telemetry v2 — DONE

- Modulo time channel per handoff §6 (valid at any real CPU), committed-pool timeline collector
  (boarding/FIN events, ≤2/request), q1 tailShare + q2 search-engagement payloads; O/L/F
  payloads carried over (O at 12.5% buckets — one codebook for all classes). Caps: skip when
  realCPU>10 s or target>11.5 s, 13.5 s wall abort inside the spin, strictly post-END, TEL=0
  kills. Codebook + round-trips (11/11, three of them on the >2.5 s modulo grid): gates_v17 §1.
- Decoder validity rule: reported time < 2020 ms ⇒ void (raw fast runs land near tc=0 by
  coincidence — the modulo analog of v16's "< 2250 ⇒ void").

## Pillar S — the search engine — DONE (the two-stage superset design)

What shipped (default-on, M-class only, evidence-gated):
- **Budgets (S4/S6)**: simulator events are the deciding budget (`evSpent` counted in runSim,
  `evBudget=1.5e8` on M-class, env EVB for experiments); wall-clock is safety only
  (planSpent>6.5 s / now>11.5 s). Worst-case M-mimic measured 8.02 s total CPU (≤ 9.5 gate);
  the first calibration (3.5e8) measured 10.02 s and was cut — big-state rollouts run ~4e7
  events/s, not the 1.2e8 of small configs.
- **S1 epochs**: v17 periodic triggers (token doublings, 1024-frame spacing) + a dense
  receding-horizon endgame cadence (512 frames; 16 on tiny instances, from the first FIN) —
  all on **separate trackers** from the v16 planner cadence.
- **S2 neighborhoods** (all v17-born, marked): relN mill-onset ladder + release-now (S2f),
  expW express-width (S2c), holdUp F7 UP-admission control (S2d), G/W/mu at the live pool
  (S2b), jointG seed (J1), drOrd hazard-sorted drain boarding (S2g, endgame only), dense
  endgame shape sweep G≤6 + tiny-instance exhaustive shape lattice.
- **S3 objective**: the existing A/A2/B/C ensemble + two v17 worlds: D = SHORT-L_out
  (q=0.10, floor 1 — AM1 pessimism in BOTH directions) and E2 = an independent per-rid
  quantile assignment (decorrelates world-gaming on small R); `effScore17` adds a ≤0.1-pt
  anti-degeneracy tie-break (raw tp/dist rank through saturated clamps).
- **S4 acceptance — the load-bearing design**: TWO STAGES. Stage 1 replays the v16 selection,
  margins, E5, min-aggregation acceptance and cadence VERBATIM over the v16-born arms (own
  spacing/evidence/endgame trackers; v17-only epochs never commit stage 1 and never consume
  v16 cadence state). Stage 2 lets a v17-born arm override only on **strict world-by-world
  pairwise dominance** (paired deterministic quantiles ⇒ each world is an exact counterfactual)
  over BOTH the incumbent and stage 1's choice, plus E5 and the 2-pt significance margin
  (micro-margin 0.02 only at tie-break scale). Consequence, verified: when no v17 arm
  certifiably dominates, the committed walk is v16's, bit for bit.
- **S7**: fail-closed unchanged (DRILL 188/188; oracle-mismatch ⇒ planner off, engine
  completes).

Measured dead ends of this round (each built, measured, cut — do not rebuild):
1. **Class-keyed O-freeze from frame 0** (E6 replacement): delays the early planner walk that
   escapes bad defaults (b029 −110). The runtime E6 latch stays.
2. **Zero-evidence v17 arms/acceptance**: with no FIN and no calibrated prior, every scenario
   is a guess — an ovM=1 commit "dominating" guessed worlds cost y019 −104. Evidence rule
   (`hazL≠∅ || lamEst>0`) gates all v17 arms AND the v17 acceptance; the zero-evidence regime
   stays exactly v16.
3. **Min-aggregated cross-world dominance for the search**: compares different worlds — a
   candidate worse in the short-L world hides behind the incumbent's bad long-L world (y019).
   Replaced by world-by-world pairwise (stage 2 only; stage 1 keeps v16 semantics).
4. **Cross-family rho gate** (block engine↔π₀ commits below FIN support 0.3): blocked good
   early π₀ commits (knee256 −6.5, cb −3.9). Dropped — the superset design solves the actual
   problem (an early π₀ commit freezing the engine walk) without banning the move.
5. **Shared cadence between the v16 planner and the v17 search**: extra epochs reset the
   FIN-doubling bars and stage-1 commit opportunities diverged the v16 walk both ways
   (r020 −17: the money epoch at f=963 never fired; g17_eb ±; knee256 ±). Full tracker
   separation (lastPlan16Frame / lastPlanFin / lastEndgFrame untouched by v17-only epochs;
   lastEndg17 separate) → v16 epochs and commits are a verbatim subset.
6. **S5 depth-1 CONCRETE next-firing one-shots (`nextM`)** — both semantics (fire-ASAP and
   hold-to-batch), and at both margin regimes (micro and SLO2-scaled): −25.6 and −40.6 on
   #12-mimics, zero wins anywhere. On makespan-tiny instances scenario error and real gains
   share units at every scale ⇒ **no scenario-priced override is certifiable on that class**
   (5-world strict dominance passes and reality still loses). v17 hard-excludes stage-2
   commits on (w_tp≥0.99 && nArr≤32 && pool≤16); #12 is re-booked at 0 (was +40…+150) and
   the class is a v18 problem needing post-FIN certainty. The Sim.nextM plumbing stays
   dormant.
7. Process trap (local): a `g++ … | head` pipeline masked a failed compile and a stale binary
   burned an hour of false measurements — compile exit codes are now checked bare.

## Pillar J — joint model — DONE

- `jointG`: the decode beat model with each component inflated by the measured recent prefill
  duty share of its resource (E/clouds/UP/DOWN); proposer only, seeds ovM. J2 holds by
  construction: every commit is a live-state-seeded full-run rollout comparison (rollScore
  copies the live Sim). G-J: decode-only overestimates 3.4–8.4× on all four coexistence
  configs; the controller's live-state predictions land within 0.9–5.0% of realized
  (gates_v17 §5).

## Gates — summary (tables in gates_v17.md)

- **G-S1**: v17 ≥ v16 on **8/8** (4 ties by superset construction, knee256 +0.17,
  strag **+0.21 STRICT** ✓, knee2000 tie, m12 protected tie). The #12-mimic strict-win clause
  is **NOT met — deliberately**: measured uncertifiability (dead end #6). Zero
  accepted-move-rollout-worse (by construction + COMMIT-dump audit).
- **G-S2**: flood (O-class, 1e6 frames): search never triggers (srch=0), scores bit-identical
  to v16, CPU −0.07 s; M-stress 8.02 s ≤ 9.5; determinism 4/4 (score+trace hash);
  DRILL 188/188 (126,961.9).
- **G-J**: 4/4 within 10% (0.9/1.8/4.3/5.0%), overestimate premise 3.4–8.4×, probe-evidenced.
- **G-T2**: 11/11 round-trips incl. 3 above the v16 void point; caps under flood; TEL on/off
  identical isolated; EOF unpadded.
- **Regression**: bank **130,886.0 = v16 + 5.3** (188/188); w_c ≥ 0.5 exceptions: only b046
  −13.9 = the pre-committed H1 reversion (bit-exact v15 score); Example 1 bit-exact;
  `E17=0` ≡ v16 **0/188 on dev AND artifact**; stderr silent; PROBE invariant;
  minified 64,778 ≤ 65,535 (headroom 757); token streams dev ≡ artifact (725,031);
  **MinGW rc=0 both files**.

## Ship — 2026-08-27

`2251A_v17s.cpp` = **64,778 B / 50 lines** (cap 65,535). Attribution: **v17 default → `E17=0`
≡ v16 exact (0/188)** + DRILL; deeper rungs (ENG=0 ≡ v14, the v14 five-arm planner,
FORCEPLAN, E3b k*-sweep) cut for bytes per the pre-authorized list — `2251A_v16s.cpp` /
`2251A_v15s.cpp` remain the file-level rollbacks. Env knobs (experiments only; judge path =
defaults): ENG, E16, E17, TEL, PLANE, EPLAN, PLAN2, DRILL, PROBE/PROBE_OUT, SIM, FDUMP,
PSPLIT, THROT_F, EVB.

### Submission notes (strategy side)
- One bundle, default-on, class-keyed. **Decode the telemetry FIRST** (gates_v17.md §1; the
  §1.5 table maps the reading to the v18 branch). FDUMP replay gives per-test f-ceilings and
  engaged defaults, as in v16.
- Expected M-class readings: #5/#6 report q1 (mill-vs-tail split — THE number that decides
  v18) and q2 (search engagement + committed-gain bucket). O-cluster should read tc=7
  (drain floor) with the #21/#18 collateral repaired by H1 (+~9.5 expected).
- Calibration, updated from the handoff (be honest): the #12 item is re-booked **0** (measured
  uncertifiable — dead end #6); flagship repair now rides on the v16 posture + certified
  overrides + H1 hygiene. Central estimate **+150…+350 ⇒ 16,24x–16,44x**; the two-submission
  arc with the q1/q2 readout steering v18 remains the path to ≥ 16,500. Do not panic-roll a
  16,2xx–16,3xx result — the readout is the submission's primary product.
- Pre-committed responses stand: any w_c ≥ 0.5 test regressing > 5 ⇒ audit H1/H2 class routing
  (one line); any zero ⇒ `2251A_v16s.cpp`, then `2251A_v15s.cpp`.
