# iteration_log_v23.md — REFORGE implementation (CF 2251A, ICPC 2026 Online Challenge 1)

Builder-side log per `handoff_v23.md`. Bank = 188 configs (`bankrun.py`), build
`g++ -O2 -std=c++17 -ffp-contract=off -I harness/shim`; MinGW cross-compile
mandatory pre-submit. Gate tables: `gates_v23.md`.

## C0 — operator checkpoint (2026-08-28, session start) — RESOLVED, twice

1. First pass: operator answered "don't care about deadline / endless budget /
   yes submit v21s". Session then VERIFIED the deadline directly on Codeforces:
   **the contest (ICPC 2026 Online Challenge 1 powered by Huawei, contest 2251)
   closes 23:00 NZST TODAY** — ~8h55m remained at check time, far under the
   ~2-day §1 threshold.
2. C0 re-run with the verified deadline. Session recommendation per §1: fall
   back (deadline-honest plan: v21s → audit → ≤1 cheap gated iteration → D2).
   **Operator's explicit call: "REFORGE anyway."** Recorded and followed, with
   the §10 abort ladder armed and a hard-reserved D2-last window (~T-2h30m
   engine freeze; D2 battery + submission before 23:00 NZST is non-negotiable
   per rule 5 / C3).
3. Submission mechanics: no logged-in Codeforces session is reachable from this
   environment — every submission is operator-clicked; the session hands over
   verified artifacts.

Compressed timeboxes (NZST): B0 ≤15:30 · GENFAM ≤16:15 · Phase 2 noop-identity
≤18:00 (STOP-the-rebuild abort test) · Phase 3 decode-side ≤19:30 · Phase 4
only if time · battery + G-SHIP ≤20:45 · C1 submit v23 · D2 by ~22:15.

## Phase 0a — v21s submitted and resolved (2026-08-28)

`2251A_v21s.cpp` was submitted ~12:45 NZST (the handoff's "READY-unsubmitted"
was stale; `v21 protocol.docx` saved 12:58 = its protocol, re-pasted by the
operator at C0). Pre-submit re-verification done anyway: 64,171 B, MinGW rc=0,
native rc=0, sha256 9d2d8f68…da26f5.

**Official: 16,109.078 — 22/22 OK, 0/22 per-test diffs vs the v20 protocol
(bit-identical schedules; the E21 4e8-budget caveat did NOT bite).** Insurance
floor intact (v19s 16,109.151 remains campaign best). Protocol archived:
`harness/protocols/v21s_official.txt`; all v15–v21 .docx transcripts extracted
to `harness/protocols/*.txt`.

## Phase 0c — T6-M decode (codebook gates_v21 G-T6) — THE ENGAGEMENT VERDICT

Decoder: `harness/audit23.py`. M words (`mc = state·4+gb`, state 0 ⇒ code 3):

| test | ms/MB | tc (q1′) | mc | reading |
|---|---|---|---|---|
| #5  | 3015/76  | 4 (m̄ 16–32) | 3 | **state 0 — never engaged** |
| #6  | 2796/77  | 3 (m̄ 8–16)  | 3 | **state 0 — never engaged** |
| #12 | 31/77    | void | 3 | **state 0 — never engaged** |
| #13 | 2250/77  | 1 (m̄ 2–4)   | 3 | **state 0 — never engaged** |
| #14 | 2015/77  | void (2015<2020) | 3 | **state 0 — never engaged** |
| #16 | 3781/110 | 7 | 5 | state 1 — engaged, adopted nothing (gb=1 encode nuance noted) |
| #19 | 3406/73  | 6 | 3 | state 0 — never engaged (73 MB midway 64/80; both decodes give state 0) |
| #22 | 3703/74  | 7 (m̄ ≥128) | 3 | **state 0 — never engaged** |

**Pre-registered branch FIRED: solverState ≤ 1 on #13 ⇒ the old engagement
door (TEXACT stream-done latch) never opened on official physics — on ANY M
drain.** The local t13 mimic's engaged-adopted (state 2/gb 2) reading was
mimic-conditional, exactly the §0 epistemics critique. §5.6 full-run engagement
supersedes the door. The state=2+flat branch (R3 FIN-surprise CONFIRMED) did
NOT fire ⇒ scenario-B weighting stays as designed.

## Phase 0b — the WIDENED deficit-decomposition audit — **G-AUD PASSED**

Tool: `harness/audit23.py`. Model: `points = 1000·(w_tp·norm_tp+(1−w_tp)·norm_c)`
with per-test w_tp recovered exactly from the protocol row identity; the c-side
split by params22 ex1:ex2 ratio rescaled to the reported dist (±10% caveat on
the six two-component fits; src column in the gate table). Full table in
`gates_v23.md` §G-AUD.

**Verdict — the deficit axis nobody was searching:**
- **M class: 94.8% of the 2,267-pt deficit is norm_tp shortfall** (#5 99.9%,
  #6 99.9%, #14 87.8%, #13 85.9%, #12 96.1%, #19 100%). tdr 4.9%, tpot 0.3%.
- **L class: 71.9% tdr** (#3 100% — but G-HA proved it intrinsic, stays
  surprise-only; #8 53% tdr / 40% tp; #4 is 80.5% tp-side at w_tp=0.30).
- **The pre-registered tpot ≥ 25% cadence trigger fires NOWHERE.** Cadence
  protection gets no search priority.
- §5.5 emphasis assignment: **M ⇒ group-economy / merge / stagger moves first**
  (decode-group throughput shape); **L ⇒ admission / assignment / chunk**.
- tp-side value ceilings (w_tp·(1−norm_tp)·1000): #6 617, #5 515, #14 513,
  #13 235, #12 189, #4 161, #19 81. The leaders' +620…+726 arithmetic now has
  a measured axis: mill decode-throughput, where the veto-stack posture family
  never searched. (#5/#6/#22 remain §11-protected: the engine may engage but
  their conveyor behavior must survive the bank subset bit-identical.)

## G-P0 — v21 base rebuilt — **PASSED** (details gates_v23.md)

188/188 sum 130,857.4, 0 diffs vs stored `bank_v21s.json`; Example 1 bit-exact
dev + artifact; MinGW rc=0 both. Dev = `solution.cpp` (v21 final).

## Phase B0 + 2 + 3 — the REFORGE engine build (2026-08-28 14:30–16:45 NZST)

**Deleted (the ratchet):** `engPlanEpoch` + `maybeEngPlan` (the posture menu walk + its
margin/E5/worst-veto commit rule + trigger doors) — measured deletion cost on the bank:
**EG2=0 reactive-defaults = 125,417.8 = −5,440 vs v21s** (the planner was load-bearing
locally; the official record still shows three bit-identical submissions through it).
KEPT against §4's list, with cause, each recorded: `planWM`/`kneeSize` (§3's PM_AUTO
fallback needs them — F-class runs it), Move A in full (officially state-0 dead per 0c ⇒
zero official interference; locally carries bankR's +33; its livelock fixes are §3 keeps),
B2b/B2c/upFeed (no FQ ships in v23 ⇒ no §A1 two-authority collision; folding un-gated
was un-affordable in the window).

**Built (the engine):** decision overlay `Ovl` (admission sequence `aSeq` + per-rid
assignment pins `asg`; boarding-priority reseed `brd`; exclude-member `ex[]` expiring on
fire; D POST merge target `mTgt`) consulted by `engPolicy` at four points, all guarded
`ovAct->on && !force` (force path = pure π₀ ⇒ liveness proof inherited); `runSim` scratch-
copies the overlay (RAII) so rollouts can never consume live lanes; desync/gate-drop ⇒
overlay dropped THAT frame + `egDesync` flag; oracle death ⇒ overlay cleared. Solver
`egSolve`: menu = posture lane (the old planner's coverage incl. PM_AUTO + absolute-G
sweep + 5-rung nStar ladder) + M group-economy lane (f(N)-pin, G/2, G·2, stagger, W±1)
+ composition lane + L admission lane; screen on A (q=.50) → funnel top-5+incumbent
through A2/B/C. Engagement §5.6: full-run telCls∈{M,L}, re-solve on ARR/FIN-surprise
(16-frame floor)/128-frame heartbeat + one-shot evidence transitions; Move A keeps drain
precedence (`!xLa` gate; overlay cleared at latch).

**Adoption — the measured trajectory (each step logged with its evidence):**
1. Pure §5.4 liberal rule (ε_a=.05 mean-of-4, ε_w=.5): bank **+332.0** but y019 −104 /
   y054 −67 / Ebound −65 — the +332 rode PRE-EVIDENCE PRIOR FICTION (a G-pin adoption
   claiming dM=+1145 on a 1000-pt config off dfB=16 phantom L_outs vs reality L_out=1,
   plus a +650 y021 windfall of the same coin). REJECTED as variance, not value.
2. Wall-governor determinism defect found: bank-under-contention tripped the 6-s planning
   cap mid-run (y054 1000→932 under load only). FIXED per §5.6's own spec: event budgets
   (engine-own `egEb` 3e8, per-solve 8e6); wall checks demoted to emergency (10 s).
   Determinism 4/4 now holds under full load.
3. AM1 evidence gate (shape/composition/admission lanes menu-gated until first FIN /
   calibrated λ / ≥4K observed tokens) + evidence-transition re-solves: y019 restored to
   ref exact; y021's windfall honestly forgone (prior-gamble, not policy).
4. Liberal margins on POSTURE flips re-derived the r025 coin-flip dead end (§11): micro-
   churn adoptions at +0.9…+2.5 claimed. FINAL RULE (recorded doctrine split): posture
   lane commits under the v16–v21 rule VERBATIM (avg=(A+A2+B+.5C)/3.5, margin 1.5,
   thetaRaise tol, E5); overlay lanes adopt under §5.4 (mean +0.05, worst-floor; M adds
   B-no-degrade per R3). Engine budget separated from Move A's xEb (starvation damage).

**Where it landed (spot set vs v21s):** mim4 **+47.5** (the audited #4 UP residual,
captured HOLD-FREE by the admission lane — the thing XREL couldn't do safely), y072
+48.9, r022 +21.4, t_audit_load +17.5, strag +4.9, l7 +3.4, l4 +2.4, m12b tie, floors/
O controls bit-identical. Residual singles (accepted, recorded): Ebound −65, r020 −29,
r007 −20, m02 −8, c06 −10, l8 −3.2, y065 −3.4, t13 −0.7 — the old planner's epoch-timing
wins; recapturing them = rebuilding the ratchet verbatim, declined for time and doctrine.

## Phase 5 — ship battery + G-SHIP (2026-08-28 ~15:00–17:00 NZST)

The nondeterminism hunt (the phase's second headline): GENFAM exposed SERIAL
run-to-run score drift (f037: 697/704/700) that the g-config determinism gate had
never seen. Root causes, fixed in sequence and each re-measured: (1) the engine's
emergency caps read WALL time, which includes the python judge's think time — the
11 s cap crossed at jitter-dependent frames on slow-judge configs; → CPU-based.
(2) CPU caps then RACED the 3e8 event budget on slow-event configs (~5M ev/s ⇒
~24 s potential). Final governor: **egEb = 2.5e7 events is THE binding governor**
(worst measured solver CPU 7.92 s < the 8 s gate); CPU dead-man 12/13 s unreachable.
f037 4× bit-identical AND lands 1000.0 (the early adoptions are the good ones —
the budget disarm also fixed t_audit_Ebound's −65 and lifted the bank +57).

GENFAM also reversed one cut decision the mimic view would have gotten wrong: the
composition lane measured −13 on the bank family but +146 (f180) / rescue-class
wins on TRAIN — kept, the §6 epistemics working as designed.

Final numbers: gates_v23.md (G-SHIP table + battery). v21s → v23s: TRAIN +6.09/cfg,
HOLDOUT +0.61/cfg (sealed, one-shot), bank +124.3 with 8 residual small singles
(worst −7.7) vs 13 wins (to +46.7), O/F bit-identical, fingerprints all ≥, fuzz
2,000+200 clean, DRILL 188/188, worst CPU 7.92 s, flood faster than v21s,
61,406 B (headroom 4,129).
