# handoff_v22.md — FARSIGHT (v22): the C1 none-further assumption is the last load-bearing flaw. Price admission against a measured arrival model, bounded by exact no-arrival regret. Sequencing is binding: submit v21s first, at most ONE mechanism submission after its decode, D2 last — always.

*Strategy-side brief for a fresh implementation session. Date: 2026-08-28 (post-v21 build, pre-v21s submission). Supersedes `handoff_v21a.md`/`handoff_v21.md` as the implementation contract; where this file is silent, v21a then v21 govern verbatim (machinery, gates, prohibitions, environment). candidates.md §1.2 (F1–F8) stays normative. Where this file conflicts with any predecessor, THIS FILE WINS.*

---

## 0. Mission, base state, reading order

You are the implementation side, fresh session. Official score: **16,109.079** (v20; `2251A_v19s.cpp` 16,109.151 remains campaign best + insurance). **`2251A_v21s.cpp` (64,171 B, headroom 1,364) is BUILT and UNSUBMITTED** — score-identical to v20 locally by construction; its payload is the T6-M solverState word. Dev codebase = `solution.cpp` (v21 final; the front-window engine was cut at the size wall, Move A oracle machinery retained under `E21`).

Read in order: (1) this file fully; (2) `iteration_log_v21.md` + `gates_v21.md` (the G-HA table and the XREL record are the evidence this contract is built on); (3) `handoff_v21a.md` §A0–§A1 (constructions you will reuse); (4) `problem_statement.txt`; (5) `gates_v20.md` §1 (telemetry mechanics) and §9 (D2); (6) `lessons_learned.md`; (7) `harness/README.md`. Environment facts unchanged and mandatory: `-ffp-contract=off`; MinGW cross-compile of dev AND artifact pre-submit; official-semantics gate configs; determinism 4/4; fail-closed everywhere.

## 1. The v21 evidence (accept; do not re-litigate)

- **S9 — #3 and #8 are intrinsic.** G-HA measured the shipped conveyor within +0.78/+7.23 (both #3 fingerprints) and +3.57/+17.17 (#8) of the preemptive-SRPT lower bound — ≥ 95.8% of the #3-shaped excess is queueing no schedule can remove. Ten submissions of immobility now have a measured mechanism. Booked 0 permanently; only a mimic↔official geometry divergence could reopen them, and nothing we can build targets that.
- **S10 — #4's residual is real (+100.6 audited) but uncapturable by any live-observable rule.** XREL (late-binding P PRE release) demonstrated +86.7 on the fingerprint — 86% of the audited gap — and produced zeros/−400s on b048/b045/y054/y047, configs that read EXACTLY #4's T5 word. Four discriminators failed, including the fingerprint itself. **Root cause, recorded: admission holds price ≈ 0 under the C1 none-further assumption — their entire value lives in unseen future arrivals.** This is not a dead end; it is the SPEC for the missing mechanism (§4).
- **S11 — the M aperture is at its measured fixed point.** Both v21 widenings were negative on their own targets (TEXACT 8192: t13 −0.94/x8 −2.21; door2: t13 −0.97); the M menu measured 0 everywhere. Whether the OFFICIAL M drains engage at all is exactly what v21s's T6-M word answers.
- **S12 — 16,700 is not the objective; the finals mean is.** Post-audit calibrated max ≈ +380 < the +591 the target needs, and that max is a near-max conjunction. The ranking metric is the mean of 20 separate frozen finals tests. Every decision below optimizes expected finals mean under the stop rule; 16,700 language appears nowhere else in this contract.

## 2. The FARSIGHT thesis

One idea: **stop assuming the arrival stream is over.** Everything this campaign has built prices decisions under C1 (no further arrivals) — which is exact in the drain and provably blind at admission time, where the last recoverable L money sits (S10). v22 adds a measured, in-run model of the remaining arrival stream and uses it to price exactly ONE mechanism class — admission holds — under a hard exact-priced regret bound. The forecast is allowed to *unlock* value; it is never allowed to *risk* value: adoption requires the exact C1 rollout to certify the hold near-free even if no arrival ever comes. That asymmetry is what none of XREL's four discriminators could express, and it is the entire safety argument.

Doctrine amendment (explicit, scoped): the v10/v14/v17 "no scenario-priced acceptance" prohibition is LIFTED for admission holds only — a class C1 provably cannot price (S10). Safety comes from the C1 regret bound, never from forecast accuracy. Everywhere else the prohibition, "models propose / the oracle disposes," "no live trials," and every §9 rule stand verbatim.

## 3. Move 0 — submit, decode, and two zero-cost audits (do this FIRST)

**0a. Submit `2251A_v21s.cpp` unchanged, immediately.** It is behaviorally v20 (bank 0/188 proven); its T6-M word is the pivotal reading of the campaign — the leaders' remaining plausible edge is mostly the M drains (#13 273 + #12 196 + #19 80 + #16 20), and this word tells us whether our solver ever touches them officially. Do not delay it for v22 development; the build proceeds in parallel.

**0b. The tpot-split audit (analyst-side, ~an hour, pre-registered).** Every L/M analysis to date is tdr-side; the waiting component is `dist = sqrt(excess_tdr² + excess_tpot²)` and nobody has recorded the split. Using the stored official per-test metrics (the `v15`–`v21 protocol .docx` feedback transcripts) and the recovered SLO1/SLO2/dist_base fits (±10% caveat, lessons §4; re-fit from the protocol logs if absent from `harness/`), compute for #3/#4/#8/#13 the share of dist² carried by excess_tpot. **Branch: share ≥ 25% on any L test ⇒ decode-cadence caps (B2c/DINTERLEAVE forms) re-enter §4's candidate list as FQ-priced counterfactuals; share < 25% everywhere ⇒ closed, record and move on.** If it turns out the campaign implicitly knew this, the hour cost nothing; if not, half the L target was never aimed at.

**0c. Decode T6-M when v21s resolves** (codebook gates_v21.md G-T6): branch table in §7.

## 4. Move 1 — FQ, the forecast-priced admission governor (the headline; targets #4, surprises on #8/#3)

**What it is**: a governor on π₀'s P PRE emission for telCls==L during the ARRIVAL phase only (disarms permanently when the F8 stream-done predicate latches — the drain belongs to the exact regime; never on O/F/M). No x_fire, no plan-driving: FQ only decides "emit π₀'s next P PRE now" vs "hold it," priced by oracle rollouts.

**ARM — the arrival model** (O(1) per arrival, deterministic): keep all observed (gap, L_in) pairs (R ≤ 2000). Burst split at τ = 4·median(gap) (the existing lull constant): in-burst gaps Gb, break gaps. Scenarios by fixed quantile indices — no RNG: **G50** = next H=8 virtual arrivals at Gb's median gap, L_in cycling the observed {Q25, Q50, Q75}; **G75** = same at Gb's Q25 gap (faster). Virtual L_out via the existing KM median (reuse the mC phantom machinery). Horizon cap: min(8 arrivals, 1.5·SLO1). Model floor: FQ is armed only after ≥ 8 observed arrivals. If the current open gap already exceeds the break-gap Q90, scenarios generate nothing and FQ self-disarms — the model degrades to C1 gracefully.

**The decision rule** (at most one evaluation per frame; re-evaluate only on ARR/XDN or every 16 frames, else inherit): when π₀ would start P PRE for request j and either committed-UP-backlog time B(t) ≥ X(L_in_j) (the transfer would queue anyway — the C1-free window) or X(L_in_j) ≥ 2× the mean pending X:

- Candidate HOLD(j): defer j; release unconditionally when B(t) ≤ X(L_in_j), or age(j) ≥ 0.5·SLO1 (B2b's measured-safe cap), or FQ disarms.
- Price by exact oracle rollout (π₀ + the standing hold, one level, no nested FQ — pre-registered simplification): Δ_C1 under none-further; Δ_G50, Δ_G75 under the scenarios.
- **Adopt iff Δ_C1 ≥ −ε (ε = 0.1 pt) AND min(Δ_G50, Δ_G75) ≥ +0.5 AND the run's cumulative Σ max(0, −Δ_C1) over adopted holds ≤ 1.0 pt.** Ties and everything else: release (incumbent behavior).

**Why this kills the XREL damage class while keeping the win**: on b048-geometry, the C1 rollout — which contains all live decode traffic via the KM hazard — sees the held colossal transfer land in front of decode and the tpot explosion prices Δ_C1 ≪ −ε ⇒ never adopts ⇒ bit-identical to v21s. On mim4-geometry the hold sits inside the C1-free window (Δ_C1 ≈ 0) and the scenarios carry the reordering gain ⇒ adopts. The discriminator is a priced counterfactual, not a live scalar — which is why it can exist where the four failed ones could not.

**Liveness (the livelock lesson, restated as a hard invariant)**: a hold may stand only while ≥ 1 in-flight task or transfer guarantees a future frame. B(t) > 0 guarantees an UP XDN; if the trigger state ever empties (no in-flight anything), release everything held THAT frame. Fuzz this explicitly (§8).

**Determinism**: quantile-index arithmetic only; fixed evaluation order; 4/4 gate as always. **Budget**: rollout events count against the global 4e8 (measured abundant — v21's worst engaged run used < 0.5%).

## 5. Move 2 — the divCnt word (ship regardless) and the contingent M door fix

- **divCnt**: repoint the settled M time word (q1' group-size — decoded knowledge) to the M-solver emission-divergence counter: divCnt = frames where a committed plan emitted an action differing from π₀'s would-be action (the xCn mirror already computes the comparand). Pack tc_M = divBucket·2 + desyncFlag, divBucket ∈ {0, 1–7, 8–63, ≥64}, desyncFlag = any plan desync/fallback fired. This closes the LAST T6 ambiguity: official solverState=2 + flat + divBucket=0 = the solver adopts plans that re-converge to π₀'s emissions (a search-space defect, fixable); state=2 + flat + divBucket>0 with metrics bit-identical is impossible without desync — so the word arbitrates conclusively. Codebook + round-trip in `gates_v22.md`.
- **M door fix (ONLY if v21s decodes solverState ≤ 1 on #13)**: the official drain never met the engagement door — pre-authorized fix: when lull+mixOK (F8) holds, waive the T_exact token-projection clause entirely (budgets/backoff guards unchanged). Frees bytes. Gate: t13/x8/m12b battery, engagement evidenced on t13, no regression > 0.5 anywhere. If it regresses locally, the door defect is deeper: record it, and §7's one-fix-submission row governs. If v21s decodes state=2 on #13 with flat official score, the M drains are certified mispriced-or-reconverged — **no M mechanism ships; divCnt tells v23-if-any which.**

## 6. Size triage (headroom 1,364 B) and what does NOT change

Priority: (1) M door fix if indicated (net negative bytes); (2) divCnt (~0.2 KB); (3) FQ (~1.5–2.5 KB minified — the risk). Pre-authorized cuts in order: another probe/dump string compaction round; drop the G75 scenario (keep C1+G50, adoption then needs Δ_G50 ≥ +0.5 alone); narrow ARM to the gap-median + L_in-median scenario. NEVER cut: telemetry, legality FSM, liveness, governor, fail-closed paths. Everything else — O/F/#5/#6/#22 behavior, B2b/B2c as shipped, oracle guards, DRILL, fuzz, minify chain, insurance (any zero ⇒ resubmit `2251A_v19s.cpp`) — unchanged verbatim.

## 7. Gates, the pre-registered decision table, and the stop rule

**G-P0**: rebuild v21s base (Example 1 bit-exact; bank 188/188 sum 130,857.4; 0/188 vs stored `2251A_v21s.cpp`; `E21=0` ≡ v20s 0/188; MinGW rc=0 both). **G-FQ**: mim4 ≥ +40 with FQ adoptions probe-evidenced; the named damage set b048/b045/y054/y047 **bit-identical** (FQ must refuse) — this clause is inviolable and not tunable; llat/l3/l8 ≥ −0.5; mim7 floors control bit-identical; full bank net ≥ +5 with no single regression > 0.5; determinism 4/4; a dedicated liveness fuzz slice (hold+EOF, hold+stream-end, hold+empty-pipeline). **G-DIV**: codebook round-trip on configs covering every divBucket×desyncFlag. **Ship battery**: inherited verbatim from gates_v21 (incl. flood ≤ +0.2 s, size ≤ 65,535 headroom ≥ 512, dev ≡ artifact, DRILL 188/188, EOF ⇒ exit 0). Report in `iteration_log_v22.md` + `gates_v22.md`.

| v21s T6-M reading (#13 primary; #12/#19 corroborate) | v22 action |
|---|---|
| solverState ≤ 1 (never engaged / no adoptions) | ship FQ + divCnt + door fix — the one permitted mechanism submission |
| solverState = 2, gb ≥ 1, scores flat | M certified dead pending divCnt; ship FQ + divCnt only IF G-FQ passed with margin; else skip to D2 |
| any drain test moved (unexpected) | decode fully first; the standing v21a matrix governs; FQ still ships only through G-FQ |
| G-FQ fails its battery AND no door fix indicated | **build nothing; go straight to D2** |

**The stop rule, final form**: v22 (if shipped) is the LAST mechanism submission. Whatever it reads, the terminal action is the pre-registered D2 clean build (gates_v20 §9: TEL/DEEP/probes off, best-measured postures) on the best official artifact at that time, shipped before the deadline with the full battery re-run on that exact file. Confirm the remaining submission budget and deadline with the operator BEFORE the v22 submission. Do not spend a submission on anything that does not either move a drain test or sharpen the finals build.

**Calibration (honest)**: FQ on #4 +0…+80 (mimic-demonstrated +86.7 by the unsafe form; the safe form captures less, and official transfer risk stands); #8/#3 surprise-only; door fix +0…+100 conditional on the state≤1 reading; divCnt/0b are information, 0 points. Central +30…+150 ⇒ 16,14x–16,26x. P(≥16,700) < 5% — never represent it as more. The deliverable that actually matters is the finals mean, and its floor is D2 on 16,109.151 behavior.
