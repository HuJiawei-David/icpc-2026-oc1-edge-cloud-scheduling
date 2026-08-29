# gates_v25.md — SPLICE gate tables (contract: handoff_v25.md)

Build: `g++ -O2 -std=c++17 -ffp-contract=off -I harness/shim`; MinGW cross-compile
mandatory pre-submit. Bank = 188 configs (`bankrun.py`/`splitrun.py`).
Base = v24 dev state (`solution.cpp`, bank-identical to `2251A_v24s.cpp` 130,989.5).
Deadline: contest closes 23:00 NZST 2026-08-28. Session start 17:41 NZST.

## G-P0 — base re-verified — **PASSED** 17:5x NZST

- Example 1 bit-exact (500.000003 / tdr 30 / span 45) on fresh-compiled pre-edit dev,
  `2251A_v24s.cpp`, and `2251A_v21s.cpp` binaries.
- Bank: pre-edit dev vs fresh v24s-artifact reference — **188/188, sum 130,989.5,
  0 fails, 0 diffs** (`bank_v24s_ref.json`, freshly measured, matches the gates_v23
  v24 record exactly).
- MinGW rc=0 dev (an initial rc=1 was a link-to-/dev/null harness artifact, not source).

## The v25 build (SS2) — as specified, three deltas only

1. `engPlanEpoch` + `maybeEngPlan` restored verbatim from handoff_v25 Appendix A;
   **cross-checked token-by-token against the minified `2251A_v21s.cpp` planner — match**,
   modulo the three recorded deltas: (a) `!EG2` gate, (b) `telCls!=1` (M only),
   (c) `PROBE(PR_ENDGAME)` restored (enum id exists). The six globals were never
   deleted from the v24 base (solution.cpp:1474) — present verbatim, not duplicated.
   Placement: after `egMaybe` (the Appendix's "after effScoreX" placement is impossible
   verbatim — `EG2` is declared inside the REFORGE block; the functions sit directly
   after it, upstream of the call site).
2. `egMaybe`: `if(telCls!=1&&telCls!=3)` → `if(telCls!=3)` (engine L-only).
3. Call site: `if(ENG){ maybeEngPlan(tEx); egMaybe(tEx,sawArr2,xsurp); }` inside the
   existing `dueRef=&due` wrap (verified: the wrap is exactly the one egMaybe had).

## Byte campaign (SS2.4-forced; behavior-free, each recorded)

Appendix A weighed 4,756 B minified (squeeze+join), not the estimated 3.2 KB;
raw restore = 66,357 B > 65,535. Cuts, in order:
| cut | bytes | class |
|---|---|---|
| EGDBG adoption-dump fprintfs (2 blocks) | −626 | SS2.4 pre-authorized env-gated diagnostics |
| FDUMP f(N)-table dump | −239 | same env-gated diagnostic class |
| dead probe ids PR_DEEP/PR_XSOLVE/PR_XFIRE/PR_XGAIN (enum+name strings; zero refs since the v23 Move-A deletion; PR_GATE_DROP id — the one behavior-read counter — unmoved) | −68 | dead code |

**Artifact `2251A_v25s.cpp` = 65,492 B / 49 lines, headroom 43, sha256 c4ca71db…26229041.**

## G-SPLIT-L — v25 ≡ v24s on L/O/F — **PASSED (bit-identical, zero diffs)**

- Bank subsets by the binary's own TEL class word (class agreement 3-way, 188/188):
  **53 L + 38 O + 14 F configs — trace hashes AND scores identical v25 vs v24s, 0 diffs.**
- All five L fingerprints mim3/mim3w/mim4/mim8/mim8w: hash-identical (mim4 440.651 —
  the engine's win kept; mim7 also identical). g20 L spots (l3/l4/l7/l8/lcloud/lclump/
  llat): all hash-identical.
- Spot set sane: t13 271.266 (between v24s 267.858 and v21s 273.377 — legacy planner
  minus Move A, as predicted); l4 649.555 ≡ v24s; mim4 ≡ v24s; f153 996.215 ≡ v24s
  (the +996 rescue kept); f180 860.028 ≡ v24s.

## G-SPLIT-M — v25 ≡ v21s on M except Move-A strongholds — **PASSED**

- 83 M bank configs: **64 bit-identical** (hash+score) to `2251A_v21s.cpp`.
- **19 diffs — ALL in bankR, ALL with v21s-probe Move-A engagement evidence
  (xsolve 10–158 > 0)**; Move A is deleted and officially never engaged (0c decode:
  every official M test state 0), so these are exactly the pre-registered legitimate
  class. Largest: r007 −19.9, r001 −5.3, r000 −4.1, r004 −3.5 (and 4 score-ties with
  hash-only diffs). **Zero diffs without engagement evidence = zero restoration
  infidelity.**
- g20 M spots likewise evidence-backed: t13 (x=951), m12b (x=4, −0.125 = the recorded
  Move-A deletion cost), dp19 (x=91), strag2 (x=95); x1/x8 engaged but netted zero —
  v25 ≡ v21s bit-identical there.
- **Engagement census (dead-code trap): the restored planner fired on 83/83 bank M
  configs under pure defaults** (pepoch ≥ 1 everywhere; endgame trigger fired broadly,
  e.g. b017 endg=11, b038 endg=8; t13 pepoch=9/pswitch=3/endg=2).

## Ship battery (artifact `2251A_v25s.cpp`)

- Example 1 bit-exact dev + artifact ✓ (500.000003 / tdr 30 / span 45)
- dev ≡ artifact: **preprocessed token streams identical, 720,846 = 720,846, 0 diffs** ✓
- Bank measured on the artifact binary: 188/188, sum 130,854.2, 0 fails, hash-identical
  to the dev sweep (0 diffs) ✓  (−135.3 vs v24s = the engine's local M-mimic wins
  returned to legacy — the officially-negative behavior; −3.2 vs v21s = Move-A residue)
- MinGW cross-compile rc=0 BOTH `solution.cpp` and `2251A_v25s.cpp` ✓
- Determinism 4/4 (trace hashes, artifact binary): t13 M-engaged 670e463fa64529ae;
  l4 L-engaged fe5ef4bc907b5610 (= the recorded v23/v24 hash — L-side identity);
  f180 f55f14ee5094e436 (= the recorded v23 hash); mstress M-engaged 3deb61cb7c70083e ✓
- Restored-planner wall caps unreachable: **mstress (heaviest local M) v25 ≡ v21s
  bit-identical** — the 10 s dead-man did not fire; CPU v25 9.94 s user vs v21s 7.88 s
  = telemetry pad-window quantization (raw work ~8.0–8.3 s wall, cap margin held;
  official legacy-planner M CPU record: #6 2.8 s / #19 3.4 s vs TL 15 s — the v24
  engine's 11.7 s hazard is REMOVED by the split) ✓
- Flood wall (TEL=0, interleaved 2×): v25 0.45–0.48 s ≡ v24s 0.45–0.48 s (≤ +0.2) ✓
- Worst engaged solver CPU (/usr/bin/time, incl. ~2 s TEL pad): mstress 9.94 s (see
  above), all other spot configs (t13, f037, dp19, Ebound, b017, b038) ≈ 2.0 s ✓
- EOF ⇒ exit 0 at stream start (stderr 0 B) ✓; D2 build likewise ✓
- stderr silent (default run, t13: 0 bytes) ✓
- PROBE=1 ≡ PROBE=0: metrics bit-identical on b010 and t13 ✓ (constructive guarantee
  + measured)
- size 65,492 ≤ 65,535 ✓ (headroom 43)
- DRILL=100 full bank (oracle-death mid-run): **188/188 legal, 0 fails, sum 127,858.7** ✓
  (sum differs from the v23/v24 record 129,789.6 as expected — different pre-death M
  adoptions under the legacy planner; legality is the gate)
- G-CRASH fuzz: **PASSED IN FULL — 4×500 = 2,000 fuzzed artifact configs: 0 crashes /
  0 hangs / 0 illegal outputs / 0 violations of any kind; 200 ASan+UBSan dev configs:
  0 crash candidates, 0 sanitizer reports (log_path files: none written); fuzzcrash
  repro dir: empty.** Complete 18:32 NZST — the full target, no floor invoked.

## D2 finals build — `2251A_D2_v25.cpp` — **BUILT + VERIFIED**

- Provenance: exactly ONE byte differs from `2251A_v25s.cpp` (cmp -l: byte 1880,
  '1'→'0' = the `static int TEL=1` default). 65,492 B, sha256 9afa32b4…c20e470e.
- Example 1 bit-exact ✓; g20_t13 metric-identical to v25s at TEL=0 ✓; MinGW rc=0 ✓;
  g++ rc=0 ✓; EOF exit 0, stderr 0 B ✓.
- Belt-and-suspenders (beyond the SS4 list, per the gates_v20 SS9 spirit):
  `TEL=1` on the D2 binary restores the v25s experimental behavior exactly (t13 trace
  hash 670e463fa64529ae = the v25s default-run hash) ✓; **full 188-bank on the D2
  binary: 188/188, 0 fails, sum 130,854.2, 0 diffs vs `v25sbin` at TEL=0** ✓
  (metric-invariance of the pad confirmed end-to-end on the finals-shaped build).
- Fallback floor on file: `2251A_D2_v19.cpp` (sha256 53ef10e2…84ccfc0a, verified
  1-byte TEL flip vs the 16,109.151 artifact at byte 1988 — prior session's record).

## Predicted official arithmetic (the SS1 identity argument)

Every v21s row except #8 → 833.935011.
**Predicted total = 16,109.078 + 23.258 = 16,132.336** (+23.19 over the 16,109.151
campaign best; +57.0 over the net-negative v24 last-submission).
CPU hazards removed: #19 11.7 s → legacy 3.4 s; #6 9.0 s → 2.8 s.
