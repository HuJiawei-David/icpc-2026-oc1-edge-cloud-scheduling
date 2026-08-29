# handoff_v23.md — REFORGE (v23): rebuild the decision middle. Search schedules, not postures; price by forecast, not veto; evaluate on breadth, not fingerprints. The shell stays; the brain is replaced.

*Strategy-side brief for a fresh implementation session. Date: 2026-08-28 (post-v21 build; v21s READY-unsubmitted). **Supersedes `handoff_v22.md` as the campaign contract by operator decision** (the operator chose the unconstrained rebuild over FARSIGHT). Where this file is silent, v22 → v21a → v21 govern in that order (machinery, environment, prohibitions). This file ABSORBS v22's Move 0 (submit v21s + the audit) and its FQ pricing rule as a component (§5.4). candidates.md §1.2 (F1–F8) stays normative. Where this file conflicts with any predecessor, THIS FILE WINS.*

---

## 0. Mission, decision record, reading order

You are the implementation side, fresh session. Official score **16,109.079** (v20; `2251A_v19s.cpp` 16,109.151 = campaign best + insurance). `2251A_v21s.cpp` (64,171 B, bank-identical to v20, payload = T6-M solverState word) is BUILT and UNSUBMITTED. Leaders 16,7xx–16,835. Dev codebase = `solution.cpp` (v21 final).

**The decision this contract records**: a third independent code review (2026-08-28) audited v18–v21 and `handoff_v22.md` and found the 16,109 plateau over-determined by four causes: (1) **the ratchet** — veto-stack commit rules + mimic-tuned trigger doors mean official schedules reproduce π₀ by construction (three straight submissions bit-identical); (2) **posture-space search** — decode is decided by ~5 knobs priced on homogeneous synthetic pools, and Move A's "exact solver" is an LDS over six monolithic deviations that cannot express group composition, staggering, or cadence (local t13: solver adopts predicted +8…64 that realize bit-identical — phantom wins); (3) **C1 admission blindness** (v22's diagnosis — correct, absorbed here); (4) **the mimic-epistemics loop** — 6-bit telemetry fingerprints under-determine physics (b048 reads exactly #4's word with opposite physics), so every "intrinsic/floor" verdict is mimic-conditional. Decisive arithmetic: after the write-offs the campaign's own live set is ≈ 769 pts, yet six independent leaders hold +620…+726 at footprints from 0.44 s/12 MB to 12.8 s/100 KB — they cannot all be capturing 80–95% of our live set; part of the written-off ~2,480 (#6 618, #14 585, #5 515, #3 499, #8 189, #7 77) is capturable by a base-policy **shape** outside our family. The operator chose to rebuild for that shape. Objective remains the **finals mean**; the 16,109 floor is protected by the insurance ladder and the standing D2 clean-build rule at every step.

Read in order: (1) this file fully; (2) `problem_statement.txt`; (3) `iteration_log_v21.md` + `gates_v21.md` (G-HA tables, XREL record, T6-M codebook); (4) `handoff_v22.md` §4 (the ARM/FQ design you will reuse); (5) `handoff_v21a.md` §A1 (the front-window engine shape — the closest ancestor of §5); (6) `lessons_learned.md` (the transfer-risk record — the mortal risk of this whole plan); (7) `harness/README.md`; (8) `gates_v20.md` §1 (telemetry decode mechanics) and §9 (D2). Environment facts unchanged and mandatory: build `g++ -O2 -std=c++17 -ffp-contract=off -I harness/shim`; **MinGW cross-compile (`x86_64-w64-mingw32-g++ -O2 -std=c++17`) of dev AND artifact pre-submit**; size cap 65,535 B; TL 15 s / 256 MB; judge = Windows/MinGW; bank = 188 configs (`bankrun.py`, v21 default sum 130,857.4); determinism 4/4; fail-closed everywhere; every new behavior default-on with an automated engagement-evidence check (the dead-code trap is 6-for-6 historical).

## 1. Operator checkpoints (hard interrupts — STOP and ask at each)

- **C0 (session start, before anything)**: confirm with the operator (a) the submission deadline, (b) remaining submission budget, (c) approval to submit `2251A_v21s.cpp` immediately. **If the deadline leaves fewer than ~2 full build-and-gate days, say so and recommend falling back to `handoff_v22.md` (FARSIGHT) or straight to D2 — then follow the operator's call.**
- **C1**: before the v23 submission (present the full gate table first).
- **C2**: before any v24 iteration submission.
- **C3**: before the final D2 submission (mandatory last action of the campaign, §9).

## 2. Phase 0 — inherited immediate actions (from v22 Move 0; do FIRST, in parallel with reading)

- **0a. Submit `2251A_v21s.cpp` unchanged** (after C0 approval). It is behaviorally v20 on the bank (0/188), and its T6-M word tells us whether the official M drains ever engage — which directly steers §5.6's M-side emphasis. Near-zero risk (one caveat, recorded: E21=1 raises the solver event budget 1.2e8→4e8, so an officially-engaged M run *can* differ from v20; insurance covers any zero).
- **0b. The WIDENED deficit-decomposition audit** (analyst-side, ~1–2 h, zero bytes, zero submissions). For **every** big-deficit test (#3 #4 #5 #6 #8 #12 #13 #14 #19), from the stored official feedback transcripts (`v15`–`v21 protocol .docx`) and the recovered per-test parameter fits (±10% caveat — re-fit from the protocol logs if absent from `harness/`), decompose the deficit into: tp-component shortfall vs excess_tdr vs excess_tpot shares of dist². Record the table in `iteration_log_v23.md`. **This table sets the engine's per-class objective emphasis (§5.5) and is allowed to re-open any lever family (including decode-cadence caps on M) that the deficit turns out to point at.** Pre-registered: if a test's deficit is ≥ 25% excess_tpot-side, cadence-protection moves get that class's search priority.
- **0c. Decode T6-M when v21s resolves** (codebook `gates_v21.md` G-T6). Branch: solverState ≤ 1 on #13 ⇒ the old engagement door never opened officially — the rebuild's full-run engagement (§5.6) supersedes it, but record the confirmation; state = 2 + flat ⇒ the FIN-surprise misprice warning (§7 R3) is CONFIRMED on official physics — weight scenario-B pessimism up in §5.4's adoption rule.

## 3. What is KEPT verbatim (the trusted shell — do not rewrite, do not "improve")

- **O1 protocol core**: fast I/O, frame parser, window matching, EOF ⇒ exit 0 paths.
- **O2 oracle**: the bit-exact `Sim` (judge-mirror state machine, FIFO-link `enqXfer`, `applyEv`/`startTask`), in-run replay-validation (`matchEv`), **fail-closed on any divergence** (oracle death ⇒ engine permanently off, reactive π₀ finishes — DRILL-gated).
- **Legality FSM + restitute** (`legalAct`/`restitute`/`emitActs`), the busy-overlay desync test, the `xCn` queue-consumption discipline, and every livelock fix from the v20/v21 record.
- **π₀ / the reactive engine** (`engPolicy` + the PM_AUTO fallback): it is the oracle-death fallback and the F-class (`FLOOR_GUARD`) and O-class path. **O-class behavior is frozen** (θ2 soft-deferral drain, seventh confirmation) — the engine never runs on O. F floors untouched.
- **KM hazard machinery** (`kmBuild`/`resid`), `calibLambda`, `lullOK`/`mixOK` (F8).
- **Telemetry mechanics** (modulo-time + RSS pad, post-END, metric-invariant) — payloads per §8; D2 flips TEL off for finals.
- **Governor**: wall-clock never in decisions; event-count budgets only; planning wall cap; flood O(1) frame path.
- **Toolchain contract**: minify chain, MinGW portability rules (lessons addendum), harness recipes, the 188-bank as regression floor, insurance ladder (any zero ⇒ resubmit `2251A_v19s.cpp`).

## 4. What is REPLACED (delete after the engine passes its gates; bytes fund §5)

The posture-decision stack: `engPlanEpoch`/`maybeEngPlan` and the plan-menu + `rollScore`-ensemble commit rule (margins, E5 guard, worst-scenario veto); `planWM`/`kneeSize` (v10 heritage); the wave machinery if unused after the rebuild; `pulseInit`/PULSE residue beyond what the T-words need; the Move-A deviation menu (`xDa`/`xDu`/`xDf` — the six monolithic devs); B2b/B2c/upFeed as standalone postures (they measured 0.000 officially; their *ideas* survive as §5 seeds/moves — fold, don't duplicate: the §A1 prohibition stands, no formula-priced reactive variant ships beside a solver-owned decision). Keep `beatModel`/`buildFN` — the f(N) table is demoted from decision-maker to **seed generator**. Estimated freed bytes ≥ 4–6 KB minified; the engine budget is ≤ 6 KB minified. Track minified size at every phase; ship target ≥ 1 KB headroom.

## 5. The REFORGE engine (the build; this is the campaign)

One organ replaces the planner and the Move-A solver: a **receding-horizon schedule optimizer over decision overlays**, running full-run on telCls ∈ {M, L}, committing decisions (not postures, not timed traces) to the wire through the existing legality/fallback machinery.

### 5.1 Plan representation — the decision overlay (the anti-re-convergence design)

The v17 trap was committing coarse postures that the two-stage walk re-converged away; Move A's timed-trace replay was proven but is fragile off the drain (timing shifts under scenario variation). The overlay pins **the decisions themselves** and executes them reactively:

- `admOrder`: explicit rid sequence for the next P PRE emissions, with optional per-rid HOLD entries (release trigger = backlog condition / age cap / disarm — §5.4's delay class).
- `asgOf[rid]`: cloud assignment for not-yet-assigned rids (assignment is irrevocable once P PRE fires — only pending rids appear).
- `chunkOf[rid]`: piece plan for long P PROCs (piece counts {1,2,4}, capped by num_layers).
- `pprocOrd[k]`: per-cloud P PROC queue order.
- `boardPlan`: for the next B beats — per-beat boarding priority order + per-cloud group-size targets + D POST merge targets + stagger flag (mu). Membership resolves at execution time against actual readiness (priority order, not fixed cohorts — infeasible entries skip, never stall).
- `ePrio`: E-task precedence pattern (prefill-first / decode-first / feed-UP-first as symbolic patterns).

Execution: `policy()` consults the overlay first, falls back to π₀ rules when an overlay lane is exhausted; entries expire on execution; every act passes the legality FSM; any structural desync (referenced rid in wrong state class) drops the overlay THAT frame and π₀ composes — no half-consumed state (the v20 livelock fixes inherited verbatim). Liveness invariant (hard, fuzz-gated): a HOLD may stand only while ≥ 1 in-flight task/transfer guarantees a future frame; if the pipeline empties, release everything held that frame.

### 5.2 Search space and moves (schedules, not menus)

Front window: the first **W = 64** undispatched prefill decisions + the next **B = 8** decode beats (receding re-solve keeps window-local search sound; §A1's argument). Seeds (candidate 0 = incumbent overlay/π₀ continuation, ties keep it): admission SPT/SRPT-by-X(L_in)/SRPT-by-path-cost/FIFO; assignment = earliest-simulated-completion / AM4 / load-balance; boarding priority = hazard-age-desc / FIFO / round-robin; group targets = f(N)-seeded ladder ±; θ/eOrd/mu variants; upFeed pattern. Moves (first-improvement, fixed deterministic order): adjacent + general swaps and single reinsertions in `admOrder`; NEH-lite insertion for construction; assignment flips; chunk toggles; `pprocOrd` swaps; boarding-priority reseeds; **exclude-member** (leave a specific near-FIN or lagging member out of the next beat); group-target ladder steps; D POST merge-target steps; stagger toggle; HOLD insert/remove (delay class, §5.4). Anytime: budget exhaustion returns best-so-far ≥ incumbent by construction.

### 5.3 Evaluation — exact oracle rollouts under a scenario ensemble

Roll each candidate overlay to completion (or horizon-capped with π₀ continuation) on `Sim` from the live state + due events. L_out scenarios: KM quantiles (A q=.50, A2 per-rid hash, B q=.90) — existing machinery. Arrival scenarios: **ARM from handoff_v22 §4 verbatim** (burst split at τ = 4·median gap; G50/G75 fixed-quantile virtual arrivals with L_in cycling {Q25,Q50,Q75}, KM-median virtual L_out; model floor ≥ 8 observed arrivals; horizon cap min(8, 1.5·SLO1); self-disarm past the break-gap Q90 ⇒ graceful degradation to C1). Full rollouts first — the v21 measurement says budgets are abundant (< 0.5% of 4e8 per engaged run); implement suffix re-simulation over a cached prefix ONLY if profiling demands (pre-registered simplification, record either way).

### 5.4 Adoption — two pricing classes (the doctrine amendment, scoped and explicit)

- **Work-advancing deviations** (reorderings, assignments, chunking, boarding composition, cadence): adopt on **ensemble-mean improvement with a worst-scenario floor** — mean(effScore over {A, A2, B, C1, G50}) strictly up by ε_a = 0.05 pts AND worst of {A, A2, B} not down by more than ε_w = 0.5. This replaces the old 1.5-pt margin + E5 veto stack: the engine is *expected* to adopt often; the safety is the exact oracle + legality + fallback, not adoption reluctance.
- **Delay-class deviations** (any HOLD/deferral whose value lives in the future — admission holds, boarding delays): **FARSIGHT's rule verbatim** — exact-C1 rollout Δ ≥ −ε (0.1 pt) AND min scenario Δ ≥ +0.5 AND cumulative Σ max(0, −Δ_C1) over adopted holds ≤ 1.0 pt per run AND the liveness invariant. The C1 certificate, never forecast accuracy, is the safety argument.
- Degeneration guards retained in effScore (wTp ≥ 0.99 ⇒ makespan; ≤ 0.01 ⇒ dist-only). "Models propose, the oracle disposes" stands: nothing is adopted un-rolled.

### 5.5 Objective emphasis — steered by the 0b audit

The audit table (Phase 0b) assigns each class its dominant deficit axis; the engine's move-ordering explores that axis's families first (the S7 cause-seeding idea, now driven by *official* feedback decomposition instead of live accumulators alone). tp-side ⇒ group-economy/merge/stagger moves first; tdr-side ⇒ admission/assignment/chunk moves first; tpot-side ⇒ cadence-protection and exclude-member moves first.

### 5.6 Engagement, cadence, budgets

Engage full-run on telCls ∈ {M, L} (no TEXACT door, no lull precondition — the receding re-solve at every ARR replaces the "stream-done" latch; C1-blindness at admission is handled by §5.4's delay class, not by refusing to plan). Never on O (frozen posture) or F (floor guard). Re-solve triggers: every ARR, every FIN-surprise, every XDN burst, else every 64 frames; between solves the committed overlay executes. Budgets: global 4e8 events (env XEVB), per-solve cap 8e6, worst-case real CPU ≤ 8 s measured on the R=2000 flood AND the largest engaged config; the O(1) reactive path serves every frame regardless. Determinism 4/4 mandatory (fixed move order, no wall-clock in decisions, quantile-index arithmetic only in ARM).

## 6. The evaluation rebuild — GENFAM (the epistemics fix; harness-side, zero artifact bytes)

Fingerprint mimics are demoted to diagnostics. Build `harness/genfam.py`: a randomized config generator sampling the FULL constraint space — K ∈ [1,8], layers ∈ [1,64], S ∈ [1,10], latency ∈ [0.001,50], bw ∈ [0.001,100], bpt ∈ [1,1e6], R ∈ [1,2000], arrival processes {burst, clumped, ramp, steady, bimodal lulls}, L_in {narrow, wide-log, bimodal}, L_out {short-heavy, geometric, long-tail, mixed}, task tables with varied economies-of-scale and knees, and weight/SLO geometries spanning the recovered params22 personalities (w_tp ∈ {0, .15, .3, .45, .6, .8, .9, .99, 1.0} crossed with tight/loose SLOs and dist_base regimes). Generate **300 TRAIN + 200 HOLDOUT** (holdout seeds sealed until ship evaluation; iterate only on TRAIN — record any peek as a gate violation). Objective = **holdout mean normalized score** (the finals-mean proxy). Validity gate: distribution-coverage stats reported; the six G-MIM fingerprints and the 188-bank ride along as diagnostic + regression sets respectively.

## 7. Named risks and their mitigations (accept; design against from day one)

- **R1 — local→official transfer (the mortal risk, lessons §1/§3)**: local evidence and official transfer have been near-uncorrelated *for fingerprint-fit mechanisms*. Mitigation IS §6: optimizing the mean over a broad randomized family selects robust policy, not config-fit policy. Never quote a local point estimate as an official prediction.
- **R2 — zero-risk of a rebuilt engine**: mitigated by the kept shell (legality FSM, fail-closed, fallback), the full fuzz battery (§8), the insurance ladder, and D2-last. The engine is additive on M/L only; O/F paths are untouched code.
- **R3 — FIN-surprise realizing sim-optimism** (the measured −0.94/−2.21 mechanism that killed the v21 M-aperture): the B (q=.90) scenario sits inside every adoption mean AND the worst-scenario floor; exclude-member and cadence moves must be priced under B explicitly. If 0c decodes state=2+flat, raise B's weight.
- **R4 — re-convergence** (phantom wins): gate G-DIV2 (§8) requires measured emission divergence (a divCnt-style counter: frames where the overlay emitted ≠ π₀'s would-be action) to be > 0 AND correlated with score movement on engaged TRAIN configs. An engine that adopts but emits π₀ is a search-space defect — fix before shipping.
- **R5 — the byte wall**: §4's deletions land FIRST (Phase B0); the engine is written minify-friendly; pre-authorized cut ladder if over: drop G75 (keep C1+G50), narrow B 8→4 beats, W 64→32, drop the pprocOrd lane. NEVER cut: telemetry, legality FSM, liveness, governor, fail-closed, the commit-path safety fixes.
- **R6 — schedule risk**: the abort ladder (§10) is part of the contract.

## 8. Gates (report in `iteration_log_v23.md` + `gates_v23.md`)

- **G-P0**: rebuild the v21 base (Example 1 bit-exact; bank 188/188 sum 130,857.4; 0/188 vs stored `2251A_v21s.cpp`; MinGW rc=0 both).
- **G-AUD**: the 0b decomposition table recorded with per-class emphasis assignments (before engine build).
- **G-FAM**: genfam validity (coverage stats; the 6 fingerprints reproduce their T5/T6 words through the shipped encoder as a sanity row); TRAIN/HOLDOUT seal documented.
- **G-ENG2 (the engine gate)**: on TRAIN — holdout-eligible only after: engagement probe-evidenced on telCls M and L under pure defaults; adoption rate and emission-divergence (R4) reported; zero accepted-but-worse vs the sim measure (audit); determinism 4/4 on ≥ 4 engaged configs (trace hash); mid-plan-ARR fuzz slice + hold-liveness fuzz slice (hold+EOF, hold+stream-end, hold+empty-pipeline) clean; oracle-death drill mid-plan lands legally (DRILL semantics preserved, 188/188).
- **G-SHIP (the ship decision, pre-registered)**: **HOLDOUT mean strictly above the v21 baseline's holdout mean**, AND bank sum ≥ 130,857.4 − 5 with no single bank config down > 1.5, AND the O/F bank subsets bit-identical, AND fingerprint diagnostics not catastrophically down (no single fingerprint −100 without a recorded explanation). Fail ⇒ do not ship; abort ladder (§10).
- **Ship battery (inherited verbatim)**: Example 1 bit-exact dev+artifact; DRILL=100 188/188 legal; determinism 4/4; flood wall ≤ v21s + 0.2 s; worst engaged CPU ≤ 8 s; stderr silent; PROBE=1 ≡ PROBE=0; size ≤ 65,535 headroom ≥ 1 KB; dev ≡ artifact token streams + 0/188; MinGW rc=0 both; EOF ⇒ exit 0 (stream start + post-startup); G-CRASH: ≥ 2,000 fuzzed artifact configs + 200 ASan/UBSan dev — zero crashes/hangs/illegal outputs; crash14 repros legal.
- **Attribution (doctrine amendment, recorded)**: in-artifact rung `EG2=0` ⇒ engine off ⇒ the reactive-defaults path (NOT byte-identical to v21s — retaining the whole old planner is unaffordable); **exact attribution moves to file rollbacks** `2251A_v21s.cpp` → `2251A_v19s.cpp` (campaign best). The `EG2=0` path is bank-measured and recorded so the rung is still meaningful.
- **Telemetry payloads (§8-T7)**: keep mechanics; M/L words carry the engine's solverState·4+gainBucket (v21 packing) with the L word finally live; emission-divergence bucket replaces the settled q1' time word (the divCnt design from v22 §5, promoted). Codebook + round-trip in `gates_v23.md`.

## 9. Submission plan and the stop rule

Sequence: **v21s now (C0) → v23 = the REFORGE bundle when G-SHIP passes (C1) → decode official feedback + T7 → at most ONE v24 iteration on the measured readings (C2) → D2 LAST, always (C3)**. D2 = the pre-registered clean finals build (gates_v20 §9: TEL/DEEP/probes off, best-measured postures) **on whichever artifact is best-measured at that time** — if v23 moved the official score up, D2 builds on v23's behavior; if not, on `2251A_v19s.cpp` behavior. Insurance unchanged: any zero ⇒ resubmit `2251A_v19s.cpp` immediately. Do not spend a submission on anything that does not either move an official test or sharpen the finals build.

**Stop rule**: if v23 lands flat-or-down officially, that certifies (per the review) *this paradigm's fixed point on the prelims* — not the tests' true floors; record the distinction, ship D2 on the best artifact, end the campaign honestly. No v24 in that branch unless the T7 words identify a specific, cheap, engagement-class defect (one fix submission, the v21-era rule).

## 10. Phase plan with abort ladder (timeboxes against the C0-confirmed deadline)

- **Phase 0** (hours): C0 → submit v21s → 0b audit → G-P0. *Abort test: none.*
- **Phase B0** (half day): §4 deletions behind the EG2 scaffold; bank re-verified (deletions are officially-0.000 mechanisms — bank must confirm locally); minified size checkpoint. *Abort: if freed bytes < 3 KB, re-scope §5 to the R5 cut ladder now.*
- **Phase 1** (half day): GENFAM + baseline holdout measurement of v21 behavior. *Abort: none (harness-side).*
- **Phase 2** (1 day): overlay representation + execution/fallback path + determinism + "empty overlay ≡ π₀ bit-exact" (the noop identity — gate before any search exists). *Abort: if the noop identity or determinism cannot be established here, STOP the rebuild — fall back to FARSIGHT's FQ-only build (handoff_v22 §4) or D2, operator call.*
- **Phase 3** (1 day): decode-side search (boarding/composition/cadence moves) on M TRAIN; G-ENG2 slices as they become testable; R4 divergence check. *Abort: TRAIN mean flat after honest budget ⇒ ship prefill-side only (Phase 4) or fall back.*
- **Phase 4** (1 day): prefill-side search (admission/assignment/chunk) + delay-class HOLDs under §5.4 on L TRAIN (the XREL capture, finally safe). *Abort: same shape.*
- **Phase 5** (half day): byte campaign completion, T7 payloads, full ship battery, G-SHIP holdout evaluation, C1 → submit v23.
- **Phase 6**: decode, C2/C3 per §9.

## 11. Prohibitions

Inherited verbatim: fail-closed; legality FSM in front of every wire act; liveness; governor; default-on byte-stable switches with engagement evidence; no test-ID keying; no live trials; wall-clock never in decisions; no holds on O; O/F/#5/#6/#22 conveyor behavior untouched by the engine; do not re-derive the dead-end lists (v17 §Pillar S; PULSE; θ3; hard k\* caps; E3c threshold boarding; DEEPMILL default-on; TEXACT 8192 + door2; the M-menu; unpriced XREL — its priced §5.4 form is the ONLY sanctioned descendant); no formula-priced reactive variant beside any solver-owned decision. **Amended, scoped, recorded**: (a) the "no scenario-priced acceptance" prohibition is REPLACED by §5.4's two-class rule (ensemble-mean for work-advancing; C1-regret-bounded for delay-class) — everywhere inside the engine only; (b) the in-artifact byte-exact attribution rung is relaxed per §8-Attribution; (c) fingerprint mimics may no longer gate a ship decision — G-SHIP's holdout mean is the only offensive gate, the bank the only defensive one.

## 12. Calibration (honest) and the deliverable

Wide bars, stated plainly: the engine's official yield is **+0…+400 total** (the review's leaderboard arithmetic says the room exists for a better base-policy shape; nothing says WE capture it on the first rebuild), with a real tail risk of flat (the paradigm-fixed-point outcome, protected by D2) and a small managed zero-risk (insurance). P(≥ 16,700 on the prelims) is NOT the metric and appears nowhere else in this contract; the deliverable is the expected **finals mean**, whose floor is D2 on 16,109.151-or-better behavior and whose upside is a robust engine that generalizes to 20 unseen tests better than any fingerprint-fit mechanism ever could. Report everything in `iteration_log_v23.md` + `gates_v23.md`.
