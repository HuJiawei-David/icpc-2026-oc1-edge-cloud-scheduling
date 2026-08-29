# handoff_v21a.md — DRAINSMITH-A (v21 consolidated): measure the headroom before betting on it; search schedules, not menus; #3 ships now or never

*Consolidated amendment contract, 2026-08-28, folding two independent expert audits of `handoff_v21.md` into one executable brief (verdicts recorded in campaign memory). Where this file conflicts with `handoff_v21.md`, THIS FILE WINS; where it is silent, `handoff_v21.md` governs verbatim — reading order (§0), evidence tables (§1), engagement/commit machinery (§3), the M-moves (§4), T6 (§5), the byte campaign (§6), the unchanged list (§7), gates (§8), prohibitions (§9), and the stop rule + D2 (§10). candidates.md §1.2 (F1–F8) stays normative.*

---

## A-1. Why amended (audit findings; accept, do not re-litigate)

1. **The +591 arithmetic.** v21's own optimistic calibration summed to +480 with #3 booked at 0 — the ≥16,700 target was arithmetically unreachable under the contract's own numbers. Every 16,700 path runs through #3; §A2 puts it in the build, this generation.
2. **The decoder fact that re-ranks the L targets** (gates_v20.md §1.5): cause 1 (cloud-busy — the #3/#8 reading) subtracts **no service floor** — mag=2 is raw `R_PPROC_RDY` wait, an unknown share of which is intrinsic queueing no schedule avoids (lessons_learned §4 independently attributes #3's excess to self-interference within arrival clumps). Cause 2 (UP — the #4 reading) does subtract the Σ X(L_in) own-service floor. Consequence: **#4 carries the best-evidenced recoverable residual in the cluster; #3/#8's true headroom must be measured, not assumed** — hence §A0, which costs zero submissions and decides §A2's booking.
3. **Search-budget and size reality.** Full NEH is O(n²) rollouts and blows the event budget at R≈500+; the artifact has 169 B headroom against a multi-KB engine. §A1 restricts the search to a receding front window; §A3 pre-commits the triage.

Honest framing after amendment: max calibration ≈ +630 ≥ +591 — the target is now arithmetically reachable, but only under a near-max conjunction across six tests. P(≥16,700 before deadline) ≈ 10–15%. v21a remains what v21 was: the highest-EV play AND the experiment that settles whether 16,700 was ever reachable by this codebase.

## A0. G-HA — the HEADROOM AUDIT (build FIRST, before any mechanism; lives in `harness/`, zero artifact bytes, zero submissions)

Purpose: split each L fingerprint's mag=2 into intrinsic vs recoverable. Run on the four G-MIM fingerprint configs (and any config on demand). Notation: X(L) = latency_in_ms + 8·L·bytes_per_token/(bandwidth_gbps·10⁶); prefill_* from the announced table; every task pays S once.

**Per config, compute and report (`iteration_log_v21.md`, gate table in `gates_v21.md`):**

1. **Conveyor tdr** — the shipped build's realized trace (baseline).
2. **LB_minpath**: mean over requests of the zero-queue path
   `(S+prefill_pre) + X(L_in) + (S+prefill_proc) + X(L_in) + (S+prefill_post)`, from ARR.
3. **LB_cloud** (for cause-1 fingerprints): single-machine **preemptive SRPT** relaxation of the cloud stage — release `r_i = ARR_i + (S+prefill_pre(L_in_i)) + X(L_in_i)` (empty-queue lower bound), processing `p_i = S + prefill_proc(L_in_i)` (one S: valid for any piece count), machine speed = K (exact machine for K=1/#3; a valid, loose relaxation for K≤4/#8). Per-request bound = SRPT completion + X(L_in_i) + (S+prefill_post(L_in_i)); take the mean.
4. **LB_up** (for cause-2/#4): same construction on the UP link — `r_i = ARR_i + (S+prefill_pre)`, `p_i = X(L_in_i)`, single server, decode traffic relaxed away; add the zero-queue remainder `(S+prefill_proc) + X(L_in) + (S+prefill_post)`.
5. **LB_tdr = max(2,3,4)** — each is a valid lower bound on mean tdr; the max is too.
6. **REF_tdr** (achievable reference): one oracle run of a constructive drain policy — P PRE order = SPT by full simulated path cost, assignment = earliest-simulated-completion cloud, PPROC FIFO, decode by π₀. A real schedule, so REF ≥ optimum ≥ LB.
7. **Score conversion**: recompute the exact score formula at LB_tdr and at REF_tdr holding the conveyor's tpot (for w_tp=0 fingerprints the tdr→score map is direct). Report `score(LB) − score(conveyor)` (optimistic headroom) and `score(REF) − score(conveyor)` (demonstrated headroom).

**Validity control (gating):** on the #7-fingerprint (floors, mag=0) the audit must find `score(LB) − score(conveyor)` < 10 — if it doesn't, the method is broken; fix it before trusting any other number.

**Pre-registered decision rules (record the branch taken):**
- **#3 fingerprint:** `score(LB) gain < 40` ⇒ #3 stays surprise-only (skip §A2, its budget share goes to #4 + the M drains). `score(LB) gain ≥ 40` ⇒ §A2 ships; book #3 = +0…+150 if `score(REF) gain ≥ 20`, else +0…+60.
- **#8 fingerprint:** same rule at thresholds 30/15.
- **#4:** audit is informative only — proceed regardless (the floor-subtracted UP residual already stands as evidence).
- **All-intrinsic outcome** (#3 AND #8 below threshold): the L-drain bet shrinks to #4; re-aim the freed budget at #13/#12 and treat the campaign objective as expected **finals mean** (the actual ranking metric — finals are a separate frozen set; the prelim 16,700 was always a proxy). This branch happens BEFORE the submission, which is the point.

Optional (free): the planner computes the same LB in-run at engagement (it's O(n log n) on known state) and uses it to sanity-check predicted gains; a T6 residual-gap-to-LB code is authorized ONLY if a spare code exists at G-T6 time — never at the cost of solverState/gainBucket.

## A1. Move 1′ — the search engine (supersedes §3's fixed deviation menu; the §3 families survive as SEEDS and MOVE TYPES, not as the search space)

Engagement, commit path (x_fire verbatim), fallbacks, objective (exact score primary, guards as tie-breaks), determinism, and budgets-in-events are all inherited from §3 unchanged. What changes is what happens inside a solve:

- **Front window**: the solve edits only the first **W = 64** undispatched prefill decisions (P PRE order slots; CLOUD_ASSIGN for not-yet-assigned requests; per-cloud P PROC order; CHUNK_CUT piece counts {1,2,4}, capped by num_layers, for P PROCs in the window). The receding re-solve (every FIN/XDN burst, every ARR) is what makes window-local search sound: the deep tail is re-optimized before it executes.
- **Construction seeds** (candidate 0 = incumbent conveyor continuation, inherited): SPT/SRPT by X(L_in); SRPT by full simulated path cost; earliest-simulated-completion assignment; cause-guided family first per the live TEL5 accumulators (inherited S7 fix).
- **Improvement**: NEH-style insertion restricted to the window, then first-improvement local search — adjacent + general swaps and single reinsertions within the window, assignment flips, chunk-cut toggles — until the per-solve event budget is spent. Anytime: budget exhaustion returns best-so-far, which is ≥ incumbent by construction.
- **Evaluation**: exact oracle rollout to prefill-backlog exhaustion + decode continuation by π₀ (inherited horizon), with **suffix re-simulation from the earliest changed event over a cached prefix state** — this is what makes the move count affordable. Budgets: per-solve ≤ 8e6 events, global 4e8 (env XEVB), worst-case real CPU ≤ 8 s on the largest engaged mimic, wall-clock never in decisions.
- **Adoption**: strict 7e-8 dominance vs incumbent; ties keep the incumbent. Move enumeration order fixed and documented (determinism 4/4 is gated).
- Inherited prohibition, restated: no formula-priced reactive variant of any window move ships alongside the solver — the solver is the only authority.

## A2. Move 1″ — #3 as a primary target (conditional on G-HA's #3 branch; ships in v21a, NOT deferred — the submission budget is the binding constraint)

Lever order on the K=1 cloud-bound drain, cheapest first:
1. **Feed order before commitment**: P PRE order = SPT/SRPT into the single cloud (the uplink order largely dictates the cloud's queue order; costs no extra S).
2. **Chunk-split rescue** of an already-committed long P PROC when shorter work lands: pieces approximate preemption; the per-piece S and the last-piece-only DOWN rule are priced exactly by the oracle. SRPT here is a seed heuristic justified by the single-machine relaxation, NOT an optimality claim — the oracle disposes (inherited doctrine).
3. **P PROC queue order** among pending requests.

All three are window moves inside §A1's engine keyed telCls==L (they engage at K=1 exactly as B2b did). The v22 matrix gains a row for them (§A6).

## A3. The size wall — pre-committed triage (169 B headroom today; engine + A2 ≈ 3–6 KB minified)

Land the §6 byte-campaign cuts FIRST (DEEPMILL override arm, attribution-ladder collapse to `E21=0` ≡ v20, B2b fold, string compaction). Ship target ≥ 1 KB headroom, inherited. If it still doesn't fit, cut in this order and record each: (1) drop the PPOST_NOW and DINTERLEAVE families — no official L test reads cause 0/E-busy under the shipped posture; (2) drop the LPT/hybrid seeds (keep incumbent + SPT/SRPT); (3) narrow W 64 → 32. NEVER cut (inherited): telemetry, legality FSM, liveness, governor, fail-closed paths, the x_fire safety fixes.

## A4. T6 — unchanged from §5

solverState·gainBucket packings exactly as contracted; codebook round-trip gate inherited. The optional residual-gap code per §A0 only if a spare code exists, documented in `gates_v21.md`.

## A5. Gates — additions to §8 (everything in §8 inherited verbatim)

- **G-HA (new, FIRST)**: the §A0 audit table for all four fingerprints + the #7 validity control passing; the decision branch recorded before any mechanism is built.
- **G-LD extended**: engine determinism 4/4 on an engaged L mimic; a window-boundary spot-check (a winning move found at W=32 must also be found and priced identically at W=64); the mid-plan-ARR fuzz slice (inherited) runs against the new engine.
- Ship battery, MinGW cross-compile, DRILL, 0/188 attribution rungs, insurance (any zero ⇒ resubmit `2251A_v19s.cpp`): all inherited.

## A6. Calibration, the v22 matrix, and the stop rule

Calibration (supersedes §10's line): #4 +30…+120 (best-evidenced), #8 +25…+100 (G-HA-conditional), **#3 +0…+150 (G-HA-conditional; 0 if the audit says intrinsic)**, #13 +20…+100, #12 +20…+120, #19 +5…+40. Central +120…+380 ⇒ 16,23x–16,49x; max ≈ +630; **P(≥16,700) ≈ 10–15%** — do not represent it as more.

v22 matrix = §10's table plus two rows:

| Reading | v22 |
|---|---|
| #3 moves ≥ +40 | deepen the #3 family (finer chunk ladder, wider window at K=1) |
| #3 flat with solverState=2 AND G-HA had said recoverable | mimic↔official divergence on #3 — book #3 as floor permanently; the stop-rule row governs |

The §10 stop rule applies VERBATIM and is part of this contract: if globally-planned, exactly-priced, front-window-searched drain schedules also land flat officially with solverState=2, the official queues are at their scheduling floors — ship the pre-registered D2 clean finals build (gates_v20.md §9) on the best artifact and end the campaign honestly. Do not spend a submission on anything that does not either move a drain test or produce its solverState word.
