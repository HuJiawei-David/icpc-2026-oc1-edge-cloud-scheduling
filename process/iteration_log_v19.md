# iteration_log_v19.md — DEEPMILL implementation (CF 2251A)

Builder-side log per `handoff_v19.md` (the implementation contract; where it conflicts
with predecessors it wins). Bank = 188 configs (tests/bank/bankR/tiny/bankM4/bankM5),
`bankrun.py` over `harness/interactor.py`. Build: `g++ -O2 -std=c++17 -ffp-contract=off
-I harness/shim`; MinGW cross-compile mandatory pre-submit — done, rc=0 both files.
Gate tables + the T4 telemetry codebook (the decoder): `gates_v19.md`.

**Headline: both moves shipped, default-on, in one bundle. Move 1 (DEEPMILL) forces the
economy-knee operating point — W=1, merged cross-cloud D PRE, per-cloud group
min(pool_k, m\*) — on exactly the t=0 would-engage-DEEP class (the v18 classifier,
unchanged, which self-selects #5/#19 officially). Move 2 (T4) replaces the M-class
memory word with `diag·4+ach`, the measured world (starved / delivery-pinned / pool-ok
by time share over the mill span) that executes the pre-registered §8 decision matrix.
`E19=0` ≡ v18 bit-exact (0/188, dev and artifact); rollback file `2251A_v18s.cpp`.**

## G-P0 — v18 base rebuilt and locked — PASSED 2026-08-27

- `solution.cpp` (v18 dev) fresh-built: Example 1 bit-exact (500.000 / tdr 30 / span 45);
  bank **188/188, sum 130,824.4, 0/188 vs the stored v18s artifact reference**; MinGW
  rc=0 on dev and `2251A_v18s.cpp`.

## Move 1 — DEEPMILL (handoff §3) — built exactly as specified

- **Keying**: `deepEng = E19 && pulseDeep==2 && !pulseEng`, computed once in
  `applyActivation` after `pulseInit()` — the v18 t=0 classifier byte-unchanged (M-class,
  economy ≥ 1.3× at the knee, rate needs pool, not E-bound, w_tp ≥ 0.45, deep tpot
  budget). No new pricing surface: m\* = `telMStar` and bneck = `pulseBneck`, the very
  numbers the T3 ach readings were decoded against (continuity of evidence).
- **Override** (engPolicy): when engaged and no explicit plan override — theta=0 (full
  pool committed; holds are the measured G-PULSE loss), G=1/W=1/mu=0 in place of the
  f(N) table point, and the per-cloud beat group clamped `mK[k]=min(pool_k, m*)`.
  Boarding stays continuous (the conveyor's own anyFull/relax/force machinery,
  untouched); admission (AM4), express order, endgame, P PROC-first cloud order all
  unchanged. **No acceptance gate anywhere on the path**: `deepEng ⇒ PLANE=0`, the
  theta2-O-posture pattern — the posture owns the M walk end to end.
- **Not built — the k\* concentration sub-variant** (handoff §3 "build only if trivial"):
  declined with cause. The t=0 beat model prices only the decode mill, so it cannot see
  the measured E3b failure mode (hard k\* admission caps serialize prefill P PROC and
  tripled tdr on mill mimics — a documented dead end this codebase already carries a
  warning comment about). Shipping a t=0-model-preferred concentration without any
  admission-side pricing would re-derive that dead end against §7's prohibition; the
  pre-registered v20 matrix keeps k\* concentration available if #5's reading says the
  vein is open.
- Probe `deep_mill` + `DEEPMILL eng/cls/mStar/bneck` FDUMP line added for the
  default-activation proof and the offline decode workflow.

## Move 2 — T4 telemetry (handoff §4) — built exactly as specified

- Time channel byte-unchanged (q1' = log2 m̄ — the engagement check: #5 must read ≥ 5).
- Memory channel M-class: **mc = diag·4 + ach**. diag = argmax of three time-share
  accumulators over [first D PRE, last token], sampled O(1) at every live mutation
  (interval closed in the state that held during it): pool ≥ target ⇒ 2 POOL-OK; else
  prefill work anywhere in ARR..P POST flight ⇒ 1 DELIVERY-PINNED; else 0 STARVED.
  target = K·m\* for classifier-engaged tests, 2·K·(running m̄) for declined. ach
  unchanged from T3. Exact codebook + thresholds: `gates_v19.md` §1.5.
- O/L/F payloads and all caps/validity rules carried over unchanged. Accumulators touch
  no scheduler state — proven by the 184/188 bit-identical trace hashes (G-CLASS) and
  TEL=0/TEL=1 metric identity.

## Gates (tables in gates_v19.md)

- **G-DEEP PASSED** (engagement, not score): classification scan over all 188 bank
  configs finds exactly 5 would-deep (b009/b011/b020/b036/y018); the override engages on
  exactly that set plus the would-deep g17/g18 gate configs, and nowhere else — probe
  evidence under defaults (deep fires + planner off on-class; planner intact off-class;
  O-class theta2 posture untouched). Zero legality/liveness violations. m̄ moves on every
  engaged config with pool headroom: **2.07× on g17_eb** (the config matching #5's
  decoded conveyor signature, tc 4→5 — the official success criterion — also reproduced
  on g17_jcb), 1.3–1.9× at flagship scale where the local conveyor already batches
  57–118 (whole-run-mean dilution + the G-PULSE local↔official divergence, both
  documented), 1.0× on pool-limited configs no policy can move. **Mimic scores recorded,
  not gating (handoff §3)**: 17/19 engaged configs lose locally (−0.5…−119; the g18
  family −54…−109 — consistent with the g18 session's own W=1-cohort measurements),
  g17_jeb wins +5.5. This is the pre-registered bet: locally the f-model is the truth;
  officially it misprices exactly this class by 40–70%.
- **G-CLASS PASSED**: 184/188 trace-hash-identical to v18 (y018 engaged-but-inert
  included); the 4 diffs are exactly the classifier-marked configs. Bank 130,698.1 =
  v18 − 126.3, all of it inside the marked class. `E19=0` ⇒ 0/188 ≡ v18s.
- **G-T4 PASSED**: 12/12 round-trips exact (artifact) across all four classes, all three
  diag values (0: t22/knee2000 arrival-sparse; 1: eb/jcb prefill-pinned; 2:
  m12/mstress/cbburst big-burst), void channels correct, 9 cases ≥ 3.02 s on the modulo
  grid, flood caps fine, TEL on/off metric-identical.
- **G-CRASH PASSED**: 2,000 fuzzed configs through the artifact + 200 ASan+UBSan on dev —
  zero crashes / hangs / illegal outputs; crash14_a/b repro configs complete legally,
  bit-identical to v18s.
- **Ship battery PASSED**: Example 1 bit-exact; DRILL=100 188/188 legal (127,513.1);
  determinism 4/4 (score + trace hash); flood solver CPU 0.49 s vs v18's 0.51 s;
  stderr silent; artifact **60,027 B ≤ 65,535 (headroom 5,508)**; dev ≡ artifact by
  token streams (27,751) and 0/188 scores; MinGW rc=0 both; EOF ⇒ exit 0 (all three
  entry points, responding to the last frame first).

## Ship — 2026-08-27

`2251A_v19s.cpp` = **60,027 B / 48 lines**. Attribution: default → `E19=0` ≡ v18 exact
(0/188) → file rollbacks `2251A_v18s.cpp` (campaign best), `2251A_v16s.cpp`. Env knobs
(experiments only): + E19, DEEP (−1 auto / 0 off / 1 force-on-any-classified).

### Submission notes (strategy side)
- One bundle, default-on. **Insurance stands: any zero ⇒ resubmit `2251A_v18s.cpp`.**
- **Decode T4 FIRST** (gates_v19.md §1), then branch on the pre-registered §8 matrix —
  no re-litigating. The engagement check is #5's tc: 4 = the override did not hold /
  pool never afforded it; ≥ 5 = it held.
- Expected official: everything outside {#5, #19} byte-identical to v18 (≈ 16,109 base).
  #5: the bet — central +40…+180 per handoff §3 calibration, certified minimum +86 IF
  W-A holds, bounded ≈ −70 worst case (local mimics say the local-physics direction;
  they are pre-registered as non-predictive here, in both directions). #19: m̄ already
  64–128 and ach<0.25 certifies m\* ≥ 4× realized, so the clamp only deepens — expected
  ±30. The mix1-style shrink case (m\* below realized m̄) cannot arise on either
  certified target.
- The information value is the primary product: after this submission every remaining
  point of the leaders' +650 has a measured address (diag on #5/#6) — or a measured
  proof of unreachability (diag=0 both ⇒ stop spending submissions).
