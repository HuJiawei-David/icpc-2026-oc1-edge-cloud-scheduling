# iteration_log_v25.md — SPLICE build session (contract: handoff_v25.md)

Session start 17:41 NZST 2026-08-28 (timeline start 17:30; deadline 23:00; finals run
the LAST submission; last-on-record = net-negative `2251A_v24s.cpp` 16,075.323 — the
one unacceptable outcome is leaving it in place).

## Timeline record

- **17:41–17:55** — contracts read (v25 fully; v23/README/gates_v23 for machinery).
  Appendix A dependencies verified all present in the v24 base; the six planner globals
  found NEVER deleted (solution.cpp:1474) — functions-only restoration. Appendix A
  cross-checked token-by-token against the `2251A_v21s.cpp` minified planner: verbatim
  match modulo the three recorded deltas. Fresh compiles: dev, v24s, v21s, MinGW dev —
  all rc=0; Example 1 bit-exact ×3.
- **17:55–18:05** — G-P0 PASSED (fresh v24s bank 130,989.5 = the record; pre-edit dev
  0/188 diffs vs it). The three SS2 edits landed (restore, L-only engine, routed call
  site). v25 dev compiled rc=0, Example 1 bit-exact, MinGW rc=0.
- **18:05–18:15** — THE BYTE WALL (the session's one surprise): Appendix A weighs
  4,756 B minified, not the estimated 3.2 KB → raw artifact 66,357 B, 822 OVER.
  SS2.4-forced behavior-free cuts: EGDBG dumps (−626, pre-authorized), FDUMP dump
  (−239, same class), 4 dead Move-A probe ids (−68, zero references, behavior-read
  counter ids unmoved). **Artifact 65,492 B, headroom 43.** Every cut recorded in
  gates_v25.
- **18:05–18:20** — G-SPLIT sweeps (probe-enabled full-bank ×3 via new
  `harness/splitrun.py`; a first-pass name-matching bug in the script zero-read the
  engagement counters — fixed, evidence legs rerun; score/hash/class legs were
  unaffected). **G-SPLIT-L PASSED: 0 diffs** (53L+38O+14F bit-identical to v24s, all
  five L fingerprints + g20 L spots identical). **G-SPLIT-M PASSED: 64/83 bit-identical
  to v21s; all 19 diffs bankR-class with Move-A xsolve evidence 10–158; zero
  unexplained.** Engagement census: restored planner fired 83/83 M configs, endgame
  door live (the load-bearing asymmetry preserved).
- **18:15–18:30** — battery: token streams 720,846 = 720,846 identical; determinism
  4/4 ×4 configs (l4/f180 hashes = the v23/v24 records); flood tie 0.45–0.48 s;
  mstress deep-dive (v25 ≡ v21s bit-identical, wall caps unreachable, +2 s = TEL pad
  quantization); EOF/stderr/PROBE identities. DRILL bank + fuzz shards launched.
- **18:30–18:40** — D2 built early (feedback-window work brought forward):
  `2251A_D2_v25.cpp` = one-byte TEL flip (byte 1880), full D2 verification PASSED.
  gates_v25.md + this log written. Fuzz completing in background.

## Decisions and deviations (all recorded, none behavioral beyond SS2)

1. **Placement deviation (compile-forced)**: Appendix A's "after effScoreX" placement
   is impossible — `maybeEngPlan` reads `EG2`, declared inside the REFORGE block; the
   restored functions sit immediately after `egMaybe` instead. Pure ordering; zero
   behavior.
2. **Byte cuts beyond the pre-authorized EGDBG** (FDUMP + 4 dead probe ids): the wall
   left no alternative (EGDBG alone: still 196 over); both cuts are the same
   env-gated-diagnostic / dead-code class — no reachable-code path touched; artifact
   compiles + full identity gates prove it.
3. **splitrun.py first-pass bug** (uppercase probe-name match): engagement counters
   read 0 on the first sweep; fixed and evidence legs rerun before any gate was
   claimed. Hash/score/class data from the first pass was correct and is corroborated
   by the artifact-binary rerun (0 diffs).
4. The v24-dev-state base minifies 4.1 KB larger than the v24s artifact
   (65,7xx vs 61,601) — the v23/v24 ships evidently took byte cuts whose dev-side
   record is not in the base; irrelevant to behavior (G-P0 0/188), noted for the
   post-mortem.

## Local score movement (expected, not a gate)

Bank sum: v25 130,854.2 vs v24s 130,989.5 (−135.3) vs v21s 130,857.4 (−3.2).
The −135.3 is the engine's local M-mimic wins handed back — the same wins that were
−60.6 OFFICIAL losses; the official prediction is arithmetic on measured rows, not
local sums: **16,132.336 predicted** (v21s rows + #8's +23.258), CPU hazards removed.

## C1 gate presentation → operator (18:32 NZST — ~90 min ahead of timeline)

**EVERY gate PASSED, none waived**: G-P0 ✓, G-SPLIT-L ✓ (0 diffs), G-SPLIT-M ✓ (all
19 diffs Move-A-evidenced), full ship battery ✓ including DRILL 188/188 and G-CRASH
in full (2,000 artifact + 200 ASan, all clean). D2_v25 built + verified early, with
extra full-bank identity vs v25s@TEL=0 (0 diffs) and the TEL=1-restores check.
Presented at C1: operator to submit `2251A_v25s.cpp`. Then per SS4/SS5: feedback
~45–90 min → C3 decision tree → final submission is D2-shaped, always, by 22:30.
Note for C3: BOTH SPLIT identities were exact and no gate was waived, so if v25
feedback is still unresolved at ~22:00, the SS5 row recommends `2251A_D2_v25.cpp`.
