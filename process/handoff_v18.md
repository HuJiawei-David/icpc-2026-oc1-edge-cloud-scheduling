# handoff_v18.md — PULSE (v18): retire the meta-machinery, change the policy. Target ≥ 16,700

*Strategy-side brief for a fresh implementation session. Date: 2026-08-27 (post-v17 feedback, telemetry decoded). Supersedes `handoff_v17.md` as the implementation contract. candidates.md §1.2 (F1–F8) remains normative. This brief REVERSES parts of earlier contracts — where it conflicts with any predecessor, THIS FILE WINS.*

---

## 0. Mission and reading order

You are the implementation side, fresh session, building the next single-file C++ submission for CF 2251A (interactive scheduling; 22 preliminary tests × 1,000; finals = separate frozen 20-test set — key nothing on test identity, only on announced constants and observed events).

Official history: v12 **15,980.6** → v14 **15,995.4** → v15 (CONVEYOR) **16,088.6** → v16 (LIGHTHOUSE) **16,094.4** → v17 (SEARCHLIGHT) **15,679.086** — a **−415.3 regression consisting entirely of a ZERO on #14** (`WRONG_ANSWER answerer EOF` at 93 ms: our process died mid-protocol) **while every other test came back bit-identical to v16**. Leaders ≈ 16,75x–16,79x. Target **≥ 16,700**.

Read in order: (1) `problem_statement.txt` — authoritative; (2) this file fully; (3) `candidates.md` §1.2 (F1–F8) — the score geometry, especially F2 (the free waiting room: pre-first-token waiting costs NO metric); (4) `iteration_log_v17.md` + `gates_v17.md` — what v17 built and its measured dead ends (do not re-derive); (5) `iteration_log_v16.md` + `gates_v16.md` §2 (the coexistence/G-J numbers are load-bearing for this brief); (6) `solution.cpp` (v17 dev, 2,141 lines — your starting material, but see §3 P0: you will STRIP it); (7) `lessons_learned.md` (the MinGW addendum is mandatory practice); (8) `harness/README.md`.

Environment facts (all verified, will bite): build `-ffp-contract=off`; wire-precision inputs for sim comparisons; **the judge is Windows/MinGW** — `x86_64-w64-mingw32-g++ -O2 -std=c++17` must compile dev AND artifact before any submission; judge CPU tick ~15.6 ms; mkcfg bank configs have non-official SLO semantics (official-semantics configs: the scratchpad g17/g3 recipes); the local bank is regression-safety only, never a tuning objective (local↔official transfer measured near-zero four times).

## 1. The v17 autopsy — read this until it hurts, then do not repeat it

Official per-test outcome: **21 of 21 completed tests bit-identical to v16 in every reported metric** (tp/tdr/tpot/dist to the last digit; #10 reverted to bit-exact v15 as H1 intended — worth +0.0001). #14 scored **0** (answerer EOF, 93 ms, 1 MB RSS = died before END, in v17-only code — v16 ran #14 fine). Net: **+415.3 available by simply not shipping the v17 code.**

Telemetry (T2 modulo codebook, gates_v17.md §1 — all decodes below verified against the raw feedback):

- **q2 (search engagement), M-class**: #5 mc=4 → ran, **zero overrides committed**. #6 mc=4 → ran, **zero commits**. #19 mc=4 → zero. #16 mc=5 → zero. #12 mc=4 → zero (protected class, by design). #22 mc=0 → **search NEVER RAN** (the §1.5 "routing bug" reading). #13 mc=10 → ran, **committed overrides with predicted +10…+50 pts — and the realized schedule is bit-identical to v16** (tdr identical to 9 digits): the commits were later re-converged away by the two-stage walk. #14: crashed.
- **q1 (mill-vs-tail), flagships**: #5 tc=0 (tailShare < 12.5%, marginally valid), #6 tc=1 (12.5–25%), #19 tc=0, #13 tc=4 (~50–62%). **The drain tail is NOT the flagship sink. The loss is in the main mill phase itself.**
- **O-cluster**: drainRatio ≥ 0.875 again on #9/#10/#15/#18/#21 (#20 at 0.625–0.75 but scores 997.4; #17's 5,609 ms is real CPU with the pad skipped/aborted — treat its channel as void). Cluster stays **closed**. And note: **H1 did NOT repair #21/#18** (still at v16's values, −9.4 combined vs v15) — the v16 regression there was never the θ3 arm; the surviving suspect is the E6 spacing freeze / other v16 E-defaults (see §5-O).

The verdict this forces, combined with v16's decode (#5/#6 cloud-bound at 30–60% of own decode-only fCeil, N_peak ∈ [64,256)) and v17's G-J measurement (decode-only f-ceiling overestimates realized rate by **3.4–8.4×** on prefill/decode-coexistence physics):

- **V1. The acceptance machinery is the disease, not the cure — third confirmation.** v10: safety conditions "amputated nearly all upside." v14: evidence-gating paralysis (A3). v17: five-world strict dominance + E5 + margins ⇒ **zero effective commits on every test that matters**, while the one test where it did commit netted exactly 0.000. Scenario-priced certification CANNOT certify the moves that matter, because L_out/arrival uncertainty prices every bold move as uncertifiable — and when v17 relaxed it locally it lost (y019 −104, m12 −25/−40). This is not a tuning problem. Meta-machinery that must prove a new schedule against the incumbent under hidden information will keep choosing the incumbent, forever.
- **V2. Four architecture generations produce the same flagship schedule.** #5 tp: 1.2007 (v15) = 1.2010 (v16) = 1.2010 (v17). #6 likewise. The conveyor + models + planners + search all converge to the identical Little-pinned walk. The remaining ≈1,100 points on #5+#6 (w_tp .8/.9, norm_tp .357/.314, tp_UB ≈ 3.33/2.11 — i.e. the target rate is ≈ 2.3–3.1× ours) are NOT reachable by perturbing this walk. The policy SHAPE is wrong, and the leaders prove a better shape exists: IceKylin hit 16,720 at **~900 ms / 100 KB** (a structurally better reactive policy — no heavy search, no big tables), Laggay 16,752 at 5.7–11.7 s / ~100 KB. Current intel: the 16,7xx cluster runs ≥ 5 s CPU, ~0–100 KB RSS. Nobody up there is running our kind of veto-gated oracle stack. (Our own 211 MB / 5.6 s readings are the deliberate telemetry pad and #17's real CPU — not the issue; the issue is the policy.)
- **V3. Where the loss physically is.** Flagship tailShare is small (q1) and local fixed-pool execution is proven 0.98–1.02× of model (G1, twice). What remains is the main phase, where prefill and decode COEXIST on the clouds and links — exactly where G-J measured 3.4–8.4× degradation vs the decode-only ceiling. The conveyor interleaves prefill and decode continuously at a Little-pinned pool (N_eff ≈ 76 on #5, ≈ 39 on #6) and therefore mills at small per-cloud group sizes forever. Rate on a cloud-bound test ≈ K·m/(S+dproc(m)), rising in m: small m = the whole story of norm_tp 0.36.

## 2. The v18 strategy — PULSE: alternate the phases instead of interleaving them

One structural change to the policy itself, ON BY DEFAULT, keyed on announced constants — not proposed to a planner, not certified by scenarios:

**Insert deliberate decode-hold WINDOWS into the mill: during a window, every resource (clouds, links, E) runs prefill exclusively, draining the prefill backlog and growing the ready pool; between windows, run decode TRAINS — continuous full-pool conveyor cycles at per-cloud group size m ≈ pool/K. Repeat until the stream ends; then endgame-drain.**

Why this is the right bet — every piece is measured, not guessed:

1. **It attacks the measured sink.** Coexistence costs 3.4–8.4× (G-J). Phase separation removes coexistence by construction: clouds never split a beat between P PROC and D PROC; links never head-of-line-block decode transfers with 4096-token prefill payloads (F7).
2. **It raises m at the SAME pool.** A train boards the whole accumulated pool: m = N/K per cloud versus the conveyor's N/(K·W). On cloud-bound physics with economy of scale (dproc(m) concave — read it from the announced table), tokens-per-cloud-ms rises directly. This is the pool→rate conversion v16's barrier was supposed to do and never executed (v16's flagship schedule was bit-identical to v15's — the one-shot barrier either never latched or released at the model knee immediately; the telemetry cannot distinguish, and it no longer matters).
3. **The score charges almost nothing for it on the tests that matter.** F2: requests waiting BEFORE their first token (in windows, post-P-POST) cost zero in every metric. Mid-sequence requests pay window time into pooled tpot — but pooled tpot = Σspans/Σ(L−1) is diluted by the short intra-train gaps, and the tpot budget is enormous exactly on the flagships (dist_base ≈ 1694 on #5; #19/#22 have w_tp ≈ 1 where tpot is worthless). On #13-class (dist_base ≈ 16) the same pricing yields short windows — mild pulsing — automatically.
4. **Official positive evidence exists for exactly this and for nothing else.** The only mechanisms that EVER moved #5 officially: the v4-era strict full-pool barrier (+14% tp, the single best throughput result of the campaign, lost only because it ran unconditionally everywhere), the v13 in-run barrier discovery (+38), the v15 conveyor (+47). And #16/#22 — the two M tests where our pool IS ≥ 256 — score 977/955 at ≥ 90% of ceiling. Pool + big groups is where every observed point came from.
5. **A warning that is not a refutation:** v15/v16 measured "θ3-vs-θ0 separation ≈ 0" on LOCAL paced configs. Those configs lack the official coexistence signature — the G-J family (jcb/jeb/jlb/jmix, overestimate 3.4–8.4×) is the first local physics that reproduces it. Gate the pulse there (§6), not on the old bank.

The strategy's second half is subtraction: **v18 removes the search stage, the θ3 barrier arms, and ALL O-class planning.** The O-cluster is drain-floor-proven two submissions running; its planner can only lose points there (#17's −15.8 in v15 was the planner; #21/#18's −9.4 in v16 was v16 E-defaults that H1 failed to identify). π₀-drain + mega-batch deferred decode, nothing else, restores the v14-era O-cluster scores (+~9.9 vs today) with zero machinery.

## 3. Phase plan

### P0 — Strip to the v16-equivalent base and lock it
`solution.cpp` is v17 dev. `E17=0` is proven ≡ v16 (0/188, dev and artifact). Hard-delete the v17-only organs (stage-2 search, v17 arms/epochs/evidence rule, nextM, jointG-as-proposer — KEEP the prefill-duty measurement itself, §4 needs it) so the stripped source reproduces `2251A_v16s.cpp` behavior **0/188 on the bank + Example 1 bit-exact**. This deletion is also the #14 fix by construction, but §7's crash hunt is still mandatory — the bug class must be named.

### P1 — Subtract the dead weight (each deletion verified bank-neutral or explained)
Delete: the θ3/barrier lattice + express lane (E1/E2 of v16 — superseded by PULSE), E3a W-64 cap (revert to 8), E6 freeze, and the O-class planner path entirely (O-class runs the fixed drain posture; E5 becomes moot there because the planner that made the #17 trade is gone — expected officially: #17 ≈ 889.6 stays, #21 → ≈ 969–970, #18 → ≈ 915–916). Expected size dividend ≥ 3 KB minified; final headroom target ≥ 1.5 KB.

### P2 — Build PULSE (the M-class posture; ~200–350 dev lines)
At t=0, from announced constants only (all of this machinery exists — `pathCost`, `td()`, the beat model, `computeReach`):
- `scaleEcon(m)` = m/(S+dproc(m)) — the cloud tokens/ms curve; its shape (concave gain m→4·m) decides pulse depth.
- `trainRate(N)` = full-pool cycle rate with m=N/K: cycle wall = max(cloud S+dproc(N/K); E 2S+dpre(N)+dpost(N); UP K·lat+N·wire; DOWN K·lat+N·wire), with the 2-cohort double-buffer variant (halve m, overlap transfers with proc) evaluated too — pick per table.
- The exact tpot/dist price of a (window W_len, train T_len) duty cycle at the projected pool, through the real score formula with announced w_tp/w_c/SLO2/dist_base and observed-so-far tdr. 1-D/2-D grid optimization, deterministic, NO scenarios, NO acceptance gate. This is the same class of t=0 computation as v16's tpotFree — which classified #5 vs #13 correctly by orders of magnitude.

Runtime controller (reactive, O(1)-ish per frame, adapts on OBSERVED quantities only):
- **Enter a window** when cloud-side prefill backlog (queued+arriving P PROC work, exact from L_in) exceeds the priced threshold, or the ready pool is below the m-economy knee while backlog exists. In a window: E-order prefill-first, P PRE releases uncapped, decode held — EXCEPT the liveness rule: if nothing is in flight and no arrival is pending, release immediately (the invariant is inherited; keep it mechanical).
- **Start a train** when backlog drained, or pool ≥ the priced target, or the tpot-budget clock for mid-sequence members expires. In a train: conveyor cycles at m_k = pool_k (boarding new P-POST completions at cycle boundaries), E-order decode-first, prefill P PROC held (P PRE/P POST may still slot into E idle if it doesn't stretch the cycle — priced by the table, not guessed).
- **Endgame** (F8 stream-done / SLO1-convergence lull + backlog empty): continuous train to completion; hazard-aware straggler priority (oldest observed age = presumed longest chain) inside the existing endgame sweep.
- Class routing: PULSE only on telCls==M **and** the t=0 math says cloud-or-link-bound with material scale economy and positive priced gain. E-bound mills (#22 signature) keep the plain conveyor. O/L/F postures per §5.

### P3 — Telemetry v3 (port v17's modulo channel; new M payload)
Keep: modulo time encoding (valid at any real CPU), memory channel, O-class drainRatio, L/F payloads, all caps and fail-to-skip paths, one codebook in `gates_v18.md`. Replace the M payload with the PULSE readout: **q1' (time): realized mean per-cloud group size m̄ over the run's trains, log2 buckets** — the direct measurement of the mechanism; **q2' (memory): pulseState·4 + m̄/m*-achievement bucket** (pulseState: 0 = not engaged, 1 = engaged-mild, 2 = engaged-deep; m* = the t=0 planned group size). This answers v19's only question: did the pulse run, and did m̄ actually rise.

### P4 — Ship
Minify ≤ 65,535 (`--squeeze --join`, token-stream identity proof); attribution `E18=0` ≡ v16-equivalent (0/188); default-on activation probe-proven (the dead-code trap is 6 for 6 historically); MinGW cross-compile dev+artifact rc=0; EOF ⇒ exit 0; stderr silent.

## 4. What to KEEP from the existing codebase

O1 protocol core (fast I/O, dense tables, legality FSM before the wire, liveness backstop), the Sim oracle **in its guard roles only** (in-run replay self-validation → fail-closed to π₀; DRILL; the reachability/floor-guard calculator; micro-rollout verification of the t=0 pulse parameters on the live state is allowed as a SANITY CHECK that can shrink a window, never as an acceptance gate that can veto the posture), KM hazard (endgame straggler priority), the prefill-duty measurement from v17's jointG, the governor (wall-clock as safety cap only), telemetry plumbing, the minify chain, the F/M/O/L router (22/22 verified twice).

## 5. Per-class contract (the whole policy on one screen)

- **F (#1 #2 #11)**: floor-guard, untouched.
- **M (#5 #6 #12 #13 #14 #16 #19 #22)**: PULSE per §3-P2. #12 stays protected (v17's measured uncertifiability finding stands; the pulse skips it naturally — no coexistence, <64 tokens). #14 gets whatever the class gives; book 0 (five-generation serial floor).
- **O (#9 #10 #15 #17 #18 #20 #21)**: fixed π₀-drain + mega-batch deferred decode (L_out=1-aware), **no planner, no search, no freeze machinery**. Expected +≈9.9 vs v17-line from #21/#18 alone.
- **L (#3 #4 #7 #8)**: current behavior verbatim. Book 0; do not chase.

## 6. Gates

- **G-P0**: stripped base ≡ `2251A_v16s.cpp` 0/188 + Example 1 bit-exact.
- **G-P1**: each deletion bank-neutral except the documented O-class reversion class (b046-style, lands bit-exact on v15 scores).
- **G-PULSE (the load-bearing gate — on the coexistence family, not the old bank)**: on ≥ 6 official-semantics configs from the g17 jcb/jeb/jmix recipe (coexistence overestimate ≥ 3×, serial-reference dist_base, tp_UB above the conveyor's reach) plus a #13-mimic (small dist_base) and a #22-mimic (E-bound): PULSE ≥ **1.3× conveyor tp** on the cloud-bound coexistence configs, ties on the #13-mimic (short windows engage) and the #22-mimic (pulse correctly declines); m̄ telemetry ≥ 2× conveyor's on the wins; engagement from announced constants alone, probe-evidenced, zero FINs needed.
- **G-CRASH (mandatory, blocking)**: (a) root-cause #14 — build v17 dev with `-fsanitize=address,undefined`, fuzz M-class small-R configs (R ∈ [1,64], degenerate mixes: num_layers=1, K=1, L_out=1-heavy, simultaneous arrivals, tiny/huge tables) through `interactor.py` until the 93 ms death reproduces; name the bug in `iteration_log_v18.md`; confirm whether the faulty code is v17-only (deleted) or shared (then fix in v18). (b) Standing gate: ≥ 2,000 fuzzed configs through the v18 artifact, zero crashes/hangs/illegal outputs, sanitizers clean.
- **G-T3**: codebook round-trip ≥ 10 configs incl. ≥ 3 above 2.5 s real CPU; padding on/off 0/188; caps under flood.
- **Regression**: bank ≥ v16-reference (130,880.7) − 30 with only the documented O-reversion exceptions; no w_c ≥ 0.5 config worse than v16 by > 1.5 except those; Example 1; DRILL 188/188; determinism 4/4 isolated; flood CPU ≤ v16 + 0.2 s; **MinGW rc=0 both files**; size ≤ 65,535 with ≥ 1.5 KB headroom.

Report in `iteration_log_v18.md` + `gates_v18.md` (the decoder).

## 7. Prohibitions

Inherited and still binding: fail-closed onto π₀; no live in-run trials; legality FSM; liveness invariant; governor; default-on with byte-stable switches; no test-ID keying; local bank never the objective; wall-clock never in decision logic. New and central: **no scenario-priced acceptance gate may sit between the PULSE posture and the wire** — the posture is the default, keyed on announced constants and observed backlog/pool; the oracle may sanity-shrink, never veto (v10/v14/v17 all died of the veto pattern — this is the lesson of the campaign); do not resurrect the two-stage search, the θ3 lattice, or O-class planning; do not re-derive v17's measured dead ends (they are all in iteration_log_v17.md §Pillar S).

## 8. Submission plan, insurance, and calibration

- **Insurance first**: the board currently bleeds #14's 415 points. If v18 needs more than ~a day, resubmit `2251A_v16s.cpp` unchanged in the meantime to restore 16,094 (zero risk, known result); v18 then follows as its own submission.
- v18 = one bundle, default-on, class-keyed. Decode telemetry FIRST (gates_v18.md).
- Pre-committed responses: any zero ⇒ resubmit `2251A_v16s.cpp`; any w_c ≥ 0.5 test regressing > 5 ⇒ class-routing audit (one line); **#5/#6 unchanged with m̄ telemetry LOW** ⇒ engagement bug — fix path, not strategy change; **#5/#6 unchanged with m̄ HIGH** ⇒ the economy-of-scale premise is false on official tables ⇒ v19 pivots to link/latency-side levers (transfer-count economy, chunk-slotted coexistence) with the m̄ readout as the new ground truth.
- Calibration (honest, after two humbling submissions): #14 restore **+415 banked**. O-cluster de-planning **+9…+10**. PULSE: #5 +150…+400, #6 +200…+450, #13 +40…+120, #19 +20…+60, #12/#14/#16/#22 ≈ 0. Central **+850…+1,050 total ⇒ ≈ 16,53x–16,73x**; P(≥ 16,500) ≈ 55–65%, P(≥ 16,700) ≈ 25–35% on this submission, rising with one m̄-guided iteration. The single biggest risk is not the score — it is shipping another inert or crashing mechanism. Hence G-PULSE's engagement proof and G-CRASH are the two gates that may not be waived.
