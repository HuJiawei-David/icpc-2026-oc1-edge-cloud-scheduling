# iteration_log.md — SEER implementation (CF 2251A)

Builder-side log, per handoff_prompt.md phases. All binaries measured are rebuilt from exact sources at measurement time (ground rule 10). Bank = 188 configs: tests(8) bank(48) bankR(28) tiny(72) bankM4(26) bankM5(6), driven by `harness/interactor.py`.

Note on paths: handoff_prompt.md refers to `/Users/david/Desktop/ICPC/harness/`; the live harness actually sits at `./harness/` inside this folder (same content, 188 configs verified). `/Users/david/Desktop/ICPC/` holds only the prior-round reports.

## P0 Bootstrap — DONE 2026-08-26

- Compiler: `g++ -O2 -std=c++17 -I shim` (Apple g++ alias → clang; shim provides bits/stdc++.h).
- v12s rebuilt from `2251A_v12s.cpp` → Example 1 **exact**: score 500.000002759 (= CF 500.000003), tp 0.022222222, tdr 30, span 45.
- Bank run (fresh v12s): **188/188 legal, 0 failures, sum 127950.4, mean 680.587** (12 s wall). Reference table: scratchpad `bank_v12s.json` (per-config score/tp/tdr/tpot/dist/span/frames/runtime).
- v9 anchor rebuilt from `harness/v9_pristine.cpp`: 188/188, sum 126356.2, **mean 672.108** — matches the brief's 672.1 P1 threshold.

Gate: PASSED (bank table produced, Example 1 exact).

## P1 — O1+O4 pi0 standalone — DONE 2026-08-26

`solution.cpp` fresh build. One state machine (`Sim`, interactor's 18 states exactly) serves as live bookkeeping AND the oracle; pi0 is a pure function of `Sim` (all policy caches live inside the struct), so identical code drives the wire and rollouts. pi0 = v12's proven default reactive engine with the live-trial controller removed: EORD-B priority (P POST > P PRE > D POST > D PRE), SRPT admission by pathCost, prefill throttle (F=2, Q=2.0), pg2 D-PRE guard, ACOAL link/E knee coalescing, PSPLIT chunk lattice (auto: wC>=0.45 && layers>=4), planWM (W*,m*) two-family engine in pure-decode phases, loadWork cloud balancing. Legality FSM before the wire (drop + restitute + probe); mechanical liveness backstop (force-fire when nothing in flight).

Build: `g++ -O2 -std=c++17 -ffp-contract=off -I harness/shim` (contract=off: arm64 FMA fusion would break bit-parity with interactor.py; the CF judge is x86-64 SSE2 where contraction can't occur).

Gate results:
- Example 1 **exact** (500.000002759 / tdr 30 / span 45), strict output shape, flush-once.
- Bank: **188/188 legal, 0 deadlocks, sum 127949.8, mean 680.584** — vs v12s 127950.4 (-0.6 total) and >= v9's 672.108 threshold.
- Per-config: worst regression vs v12s **-8.21** (bankM5/c01), threshold -25. 3 configs beyond +-1.5.
- Probe evidence (default env): thr_hold 59126, pg_hold 94910, acoal_hold 39081, eng_frame 75284, split_cut 150; gate_drop 0, force_fire 0.
- Runtime: worst config 0.29 s wall incl. Python judge (26k frames); RSS 1.3 MB.

Gate: PASSED.

## P2 — O2 oracle + fidelity — DONE 2026-08-26

Oracle = predicted-event heap (TDN at start+S+dur from dense tables; XDN from exact FIFO-cursor replica) validated per observed event; exact frame time recovered from matched predictions (parsed timestamps are 9-decimal-lossy). Matching is content-based within tol(t)=1e-6+1e-9|t| in a due-window — strict order matching is impossible in principle because near-tie events (chains rooted at 9-decimal-printed arrival times) can cross judge frame boundaries in either order. Any mismatch => planning permanently off (fail-closed), pi0 continues from wire-driven state; predictions/cursors are checked, never load-bearing for protocol correctness.

Gate results:
- **Replay validation: 0 mismatches on 188/188** configs (oracle alive at END everywhere), after the due-window fix (4 configs died under strict-order matching — all were near-tie frame-boundary artifacts, verified vs bankR full-precision arrivals).
- **Rollout fidelity (SIM=1 offline mode): 188/188, worst delta 1.4e-8** vs the interactor-driven run, once the checker feeds the sim the wire's own print precision (%.9f for ALL reals — arrivals, table, scoring line). Two checker artifacts found on the way: (a) sim fed %.17g while the wire gets %.9f => 1e-10 duration differences amplified through near-tie frame boundaries into real trajectory divergence on 7 prefill-saturated bankR configs — event-for-event traces are bit-identical once inputs match; (b) residual ~1e-5 score deltas were the scoring constants themselves being 9-decimal on the wire — identical across plans, cancels in comparison; checker now scores judge metrics with wire-precision constants.
- Rollout cost: full R=2000 overload config end-to-end in **8 ms** => 8 s planning budget ~ 10^3 full-run rollouts (matches design estimate).

Gate: PASSED (reachability report lands with O3 in P3).

## P3 — O3 + O5 seed (operating-point selection at epochs) — DONE 2026-08-26

Built: O3 reachability calculator (fluid tp ceiling over 2 wave families, tpot floor = min single-wave RT, class in {MIXED, PURE_TP, PURE_LAT, FLOOR_GUARD}; FLOOR_GUARD (dist_base=0 & wC>0) => planning off — ex1/t01 correctly flagged). O6 Kaplan-Meier L_out estimator over censored data (deaths = FINs, censored = active itr; corrects the completed-are-short length bias) + geometric tail at the censoring-correct hazard MLE h=D/exposure. O5 seed: plan = {AUTO | GREEDY | BARRIER(frac) | per-cloud WAVE(W,M) | CROSS(W,M)} — v12's five proven arm shapes, selected by full-run oracle rollouts from the live state instead of live trials. Epochs: event-driven (first hazard support, nFin doubling, pool doubling/halving, prefill-drain transition, 8192-frame fallback), spacing >= 256 frames, >= 4 observed FINs required (cold-open scenarios misprice — measured, see below). Scenario ensemble per candidate: A homogeneous KM-median, A2 representative per-rid quantile draw, B pessimistic q=0.90, C rate-continuation clone (trailing arrival rate, representative L_in); C is dropped once the F8 stream-complete signal fires (running prefill-floor mean within 2% of SLO1 + arrival lull > 4x mean gap — the announced-constants side channel). Commit rule: best 4-scenario average must beat the incumbent by margin = base(2.0; 0.5 toward AUTO) + 30*(1-rho)^2 where rho = FIN-support fraction, PLUS strict worst-scenario (A/A2/B) domination, PLUS on wC>=0.5 a hard norm_c non-regression in the pessimistic scenario. Governor: planning wall <= 8 s cumulative, 12 s hard => planner permanently off; per-rollout event cap 2.5e6; all budgets event-count-deterministic (two full bank runs bit-identical).

Findings along the way (each verified, none guessed):
- Plan-conditioned rollout fidelity is exact: FORCEPLAN wire runs vs SIM runs match to 1e-10 for GREEDY/CROSS/AUTO on the worst-regressing config (b043).
- The entire early-regression class was L_out-scenario error at thin evidence (rho~0.25): predicted gains +10..15 realized as -13 (b043), while blocked gains of +3 realized as +76 (b036) — predicted and realized deltas are nearly uncorrelated at low rho, hence the uncertainty-scaled margin rather than a flat one.
- S4-lite (uniform-horizon truncated rollouts for cold-start, controller-replacement) was built, measured at net -50 (truncated-universe drain bias commits damaging plans), and reverted. Cold-start planning without L_out evidence stays off.

Gate results:
- Bank: 188/188 legal, sum 128149.8 = v12s + 199.4 (target +100 PASSED); deterministic across reruns.
- Per-config: 3 configs below threshold — c01_t13c_w075 -8.21 (wC=.25, limit -5), y072 -3.85 and b021 -2.57 (wC=.5, limit -1.5). DEVIATION, cause proven: all three deltas are exactly v12's live-trial controller gains (SEER PLAN2=0 == v12s CTRL=0 bit-identical scores on all three); they are cold-start configs (few FINs until late) where the planner correctly declines to act. Booked as P4 debt: the honest fix is better cold-start inference (F8 tp_base workload-scale calibration), not a controller revival.
- Worst runtime 0.32 s (limit 2 s) PASSED. Probe evidence: 1306 epochs, 13 commits, 28824 rollouts, 0 oracle deaths, 0 gate drops, 0 force fires on the bank.
- Off-switch: PLAN2=0 reproduces the P2 build bit-exactly on all 188 (sum 127949.8, zero metric diffs).
- REACH sanity: ex1 -> FLOOR_GUARD ✓. Size: minified 43123 B (cap 65535).

## P4 — O5 full + O6 + O7 — DONE 2026-08-26

Built on top of P3: plan levers (chunk-split override, prefill-inflight cap thrF as plan dimensions), incumbent-centered W/M neighbor refinement (reduced margin 1.0+10(1-rho)^2 only for true same-structure moves — mode+frac+levers equal), O7-lite endgame dense sweep (rho>=0.6, stream over, remaining median-scenario tokens <=2048: CROSS W=1..4 x M grid + full-pool drain candidates, margin capped 1.0), O6 arrival change-point epochs (burst onset: last-4 mean gap < 0.25x long-run; lull: >6x), fair symmetric revert margin (privileged 0.5 AUTO-revert measured harmful: noise-level +0.54 predictions yanked a winning barrier late-run, -38 on one config), and the F8 tp_base workload-scale calibration: the announced tp_base is the serial one-request-at-a-time reference — verified BIT-EXACT against Example 1's constants (walk gives tdr 30 = SLO1, tp 1/45 = tp_base) — so bisecting uniform-lambda against tp_base on the observed arrival prefix yields a censoring-free L_out scale estimate BEFORE any FIN; used as an exponential-median scenario prior while hazL<8, gated on mix-representativeness (F4 prefill-floor identity or serial-tdr identity within 5%).

Key structural finding: the local bank CANNOT validate F8 mechanisms — mkcfg's SLO1 = serial-reference tdr x arbitrary slack (neither official identity holds on e.g. y072: floor 1820 / SLO1 3545 / serial-tdr 12200), so stream-done detection and lambda calibration stay dormant locally by design (fail-closed on the validity gates); officially F4 holds exactly (parameter-recovery hard constraint), so both will be active. Local risk zero, official-only upside; but it also means the P3-debt trio (c01 -8.21 wC=.25, y072 -3.85, b021 -2.57 wC=.5) is UNCLOSABLE locally without reviving live-trial control — accepted as permanent local deviation (they are exactly v12's controller live-trial gains, proven bit-equal via CTRL=0).

Gate results:
- Bank: 188/188 legal, sum 128122.2 = v12s +171.8. Target +250 NOT met — DEVIATION, documented: (a) the two clusters with remaining local headroom concentrate in bank/ (+168) and bankR (+15.7); (b) bankM4 (overload/tdr, 26 cfgs) is +0.0 with planning RUNNING and AUTO winning every epoch — link-saturated physics where no discipline in the vocabulary moves the score (verified on o12: UP/DN 99.8% busy, transfer count already minimal); (c) config b029 alone swings +-40 across otherwise-equivalent builds (hysteresis path chaos), the size of the whole residual gap. Chasing +250 further would be tuning the objective rule 9 forbids.
- Per-config: only the pre-existing trio below thresholds (see above); zero planner-caused regressions.
- Runtime: worst config 0.5 s incl. Python judge; 2e6-frame-class flood (R=2000, 1e6+ events, forced m=1) completes in 0.07 s, RSS 9.6 MB (limits 10 s / 256 MB).
- Kill-switch drill: DRILL=100 (forced oracle death at frame 100) on all 188 -> 188/188 legal, sum exactly the pure-pi0 127949.8 — fallback lands on pi0 with zero damage.
- Determinism: full-bank rerun bit-identical (0/188 diffs). Probes (default env): 1403 epochs, 21 commits, 36026 rollouts, 183 endgame sweeps, 0 oracle deaths, 0 gate drops, 0 force fires.

## P5 — Ship — DONE 2026-08-26

Pre-submission gates (round2_brief §4 adapted to SEER), all run on the MINIFIED artifact:

1. **Example 1 bit-exact**: 500.000002759 / tdr 30 / span 45 ✓ (minified binary).
2. **Off-switch byte-identity**: PLAN2=0 trace hashes reproducible across reruns and equal to the pi0-only path; PLAN2=0 full-bank scores identical to the P2 pi0 baseline (0/188 diffs, sum 127949.8). Default-env output differs from PLAN2=0 exactly where the planner commits (b029) and is byte-identical where it holds AUTO (r002) — attribution is clean. The rollback artifact remains `2251A_v12s.cpp` (53549 B, fits the cap, untouched).
3. **Default-env path proof**: planner active by default (21 commits on the bank, probe-evidenced); probes silent by default (0 stderr bytes without PROBE).
4. **188-config regression, default vs v12s**: sum +171.8; win/loss: 8 configs better by >+1.5 (b029 +125.4, b034 +17.4, b047 +12.9, r007 +9.7, b033 +6.5, b036 +4.2, r006 +3.2, r013 +3.2), 3 worse by >-1.5 (c01 -8.21, y072 -3.85, b021 -2.57 — the documented pre-existing controller-gap trio, planner-untouched). Full tables: scratchpad bank_seer_min.json vs bank_v12s.json.
5. **Liveness**: 0 deadlocks, 0 violations, 0 force-fires across all runs including the DRILL=100 kill-switch sweep.
6. **Size**: minified `2251A_v14s.cpp` = **46603 B** (cap 65535; 18.9 KB headroom). Minifier clean (no unsafe constructs). Minified binary == dev binary on all 188 configs (0 diffs).
7. **Runtime/memory**: worst bank config 0.5 s incl. Python judge; R=2000 flood (1e6+ events) 0.07 s / 9.6 MB RSS.

Deliverables:
- `solution.cpp` — readable dev source (SEER complete: O1-O8).
- `2251A_v14s.cpp` — minified submission artifact (46603 B).
- `iteration_log.md` — this log (per-phase gates, tables, probe evidence, runtimes, sizes).
- `reachability.md` — O3 per-config reachability report (188 configs; classes: 122 MIXED, 35 PURE_LAT, 17 PURE_TP, 14 FLOOR_GUARD; ex1/t01 correctly FLOOR_GUARD).

Submission protocol note (for the strategy side): first submission should be the SEER bundle (`2251A_v14s.cpp`) as one experiment; its 22 feedback lines vs v12's protocol attribute the paradigm. If any latency-weighted test regresses > 5, the pre-committed response from candidates.md §4.4 applies (weight-conditional planning conservatism is a one-line change: gate maybePlan on wTp threshold). The rollback submission is v12s byte-identical as shipped before. Env knobs for local experiments only: PLAN2, FORCEPLAN, DRILL, PROBE, DBG/DBG2, TRACE, SIM, REACH, PSPLIT, THROT_F — all default to the judge path.

### Honest map of remaining headroom (from this build's evidence)
- The oracle+planner stack is proven mechanically sound (bit-exact fidelity incl. plan-conditioned rollouts; fail-closed everywhere) — the official experiment will measure its value on the real physics, which the local bank demonstrably does not contain (mkcfg SLO semantics differ; barrier-winning regimes absent).
- Officially-active-but-locally-dormant mechanisms to watch in the feedback: F8 stream-done (drain commitment), F8 tp_base lambda calibration (cold-start scenarios), FLOOR_GUARD on the frozen floors.
- Known gaps: cold-start discipline selection where L_out stays censored all run (the controller's niche — worth ~15 bank points here, unknown officially); per-cloud size/chunk-lattice link scheduling (F7) beyond the current plan vocabulary — the tdr-overload cluster's official headroom likely lives there.
