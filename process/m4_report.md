# M4 milestone report — v11 TDR pack (implementation side → analysis side)

Status: **all four §3/M4 acceptance criteria pass.** `2251A_v11.cpp` is ready for review;
no CF submission has been made. One infrastructure finding (§7) and four spec deviations
(§5, each with bank evidence) need your sign-off.

Baseline for every number here: `v10c` = `2251A_v10.cpp` rebuilt today with the same
toolchain as v11 (see §7 for why the stored `./v10` binary was not usable as the anchor).

---

## 1. Acceptance checklist (§3/M4)

| # | criterion | measured | verdict |
|---|-----------|----------|---------|
| 1 | geomean `mean_tdr/SLO1` down ≥ 25% on the overload set | ratio ×0.7036 = **−29.6%** | **PASS** |
| 2 | no config's score down > 2 pts | worst **−0.08** (r012) | **PASS** |
| 3 | w_tp ≥ 0.8 subset within ±0.5% | max **0.000%** (subset bit-inert) | **PASS** |
| 4 | full 156-config regression green | 0 violations, 0 crashes | **PASS** |
| — | `THROT=0` reproduces v10 byte-exactly | **0/182** metrics differ, **0/182** trace hashes differ | **PASS** |
| — | lint gates (default env, `--baseline/--src`) | §4.3.1/§4.3.2/§4.2/§4.3.3/§4.3.4 all OK, exit 0 | **PASS** |

Aggregate deltas vs v10c (default env, no env vars):

| set | n | Σ Δscore | worst | best | geomean tdr | geomean tp |
|-----|---|----------|-------|------|-------------|------------|
| overload `o*` (new) | 20 | **+1089.77** | −0.00 | +454.51 | ×0.7036 | ×1.0134 |
| t3-mimic `m*` (new) | 6 | **+256.52** | +0.00 | +122.29 | ×0.9631 | ×1.0002 |
| 156-config regression | 156 | **+90.49** | −0.08 | +61.05 | ×0.9998 | ×1.0000 |

Only 17 of the 156 old configs changed **at all**; the `tests/` dir (8 configs incl.
Example 1 = 500.000003) is bit-identical. The two biggest regression-set movers are gains:
b048 +61.05 (bw = 0.01, fat-transfer FIFO — same physics as the UB cluster) and
b029 +25.88 (this one is the **admission key alone**: it runs at tdr/SLO1 = 0.73 where
every other mechanism is disarmed, and the non-monotone table made path-cost order ≠ Lin
order).

## 2. Bank extension (built first, per instruction)

`harness/gen_m4.py` → `harness/bankM4/` (26 configs, harness untouched except
`lint.py`'s env-scrub list, §6).

**20 overload configs `o01–o20`** — 4 constructed bottlenecks × 5 variants:

- Bottlenecks by construction (verified by measured occupancy): `E` (E% = 100),
  `R` = remote (Cmx% = 93), `UB` = UP-bytes (bw 0.5, bpt 20000 → 0.32 ms/token, UP% = 99),
  `UL` = UP-latency (lat 25 ms, UP% = 99.8).
- Variants per bottleneck: K ∈ {1,4,8}; R ∈ {500,1000,2000}; arrivals ∈ storm
  (all-at-once), pburst (Poisson clusters), ramp (steady 2–3× capacity);
  w_tp ∈ {0.05,0.15,0.25,0.45,0.6}; Lout ∈ {1, 1–4, 4–12}; num_layers ∈ {1,8,16}.
- All with heavy-tailed Lin, **late arrivals biased short** (early 55% long → late 15%
  long) — the traffic where nominal SRPT ≠ actual SRPT.
- Scoring lines from `bank.derive` (the same closed-form serial reference the judge
  uses); measured v10 queueing factors mean_tdr/SLO1 = 9.7×…1104× — the CF overload
  cluster (10×…1009×) is inside this band.

**6 t3-mimics `m01–m06`** — K=1, w_c=1, num_layers ∈ {8,16,32}, near-serial spacing
(u = 1.0…1.3 × own path incl. 60% of decode), clumps every 3rd–6th arrival whose members
land **20–50% into the base's P PROC** — too late for SPT admission to reorder, so only a
piece boundary can serve them. m03 is a sentinel (exact-tie, equal-length clumps: split
must NOT fire; it doesn't — delta +0.00). dist_base pinned to 1.2 ≈ t3's recovered ~1.16
(the serial reference's own dist is 25–130 here and made the score numb; bank = relative
A/B only). v10 runs them at tdr/SLO1 = 1.09–1.63 — t3 itself is 1.58.

## 3. Bank A/B table (v10c → v11, default env)

| config | w_tp | score old→new | Δ | tdr/SLO1 old→new | tp × |
|--------|------|---------------|-----|------------------|------|
| o01_E_K1_R1000_ramp | .05 | 692.5 → 692.5 | +0.00 | 142.4 → 142.4 | 1.000 |
| o02_E_K4_R2000_pburst | .25 | 555.1 → 555.1 | +0.00 | 411.0 → 411.0 | 1.000 |
| o03_E_K8_R500_storm | .45 | 536.9 → 536.9 | +0.00 | 130.1 → 130.1 | 1.000 |
| o04_E_K4_R1000_ramp | .15 | 694.3 → 694.3 | −0.00 | 178.6 → 178.6 | 1.000 |
| o05_E_K1_R500_pburst | .60 | 639.3 → 639.3 | +0.00 | 93.6 → 93.6 | 1.000 |
| o06_R_K1_R1000_ramp | .05 | 731.4 → 731.4 | −0.09 | 175.5 → 175.6 | 1.000 |
| o07_R_K4_R2000_pburst | .25 | 795.1 → 795.1 | +0.01 | 121.0 → 121.0 | 1.000 |
| o08_R_K8_R500_storm | .45 | 813.1 → 813.1 | −0.00 | 34.5 → 34.5 | 1.000 |
| o09_R_K4_R1000_ramp | .15 | 853.1 → 853.1 | +0.00 | 66.5 → 66.5 | 1.000 |
| o10_R_K1_R500_pburst | .60 | 527.7 → 527.7 | −0.00 | 89.0 → 89.0 | 1.000 |
| o11_UB_K1_R1000_ramp | .05 | 541.7 → 843.9 | **+302.13** | 564.5 → 163.3 | 1.003 |
| o12_UB_K4_R2000_pburst | .25 | 506.1 → 710.6 | **+204.48** | 1103.9 → 416.0 | 1.003 |
| o13_UB_K8_R500_storm | .45 | 612.6 → 621.5 | +8.87 | 101.9 → 101.9 | 1.006 |
| o14_UB_K4_R1000_ramp | .15 | 312.4 → 766.9 | **+454.51** | 633.1 → 209.5 | 1.007 |
| o15_UB_K1_R500_pburst | .60 | 395.7 → 470.1 | **+74.32** | 300.4 → 184.1 | 1.002 |
| o16_UL_K1_R1000_ramp | .05 | 978.5 → 1000.0 | **+21.49** | 9.7 → 0.5 | 1.060 |
| o17_UL_K4_R2000_pburst | .25 | 904.1 → 908.2 | +4.09 | 88.2 → 84.5 | 1.013 |
| o18_UL_K8_R500_storm | .45 | 924.4 → 924.5 | +0.15 | 59.1 → 59.1 | 1.097 |
| o19_UL_K4_R1000_ramp | .15 | 938.3 → 957.7 | **+19.33** | 49.2 → 39.6 | 1.067 |
| o20_UL_K1_R500_pburst | .60 | 996.1 → 996.5 | +0.39 | 11.2 → 10.3 | 1.017 |
| m01_K1_L16_u1.15 | 0 | 711.6 → 784.2 | **+72.58** | 1.35 → 1.26 | 1.002 |
| m02_K1_L8_u1.05 | 0 | 474.2 → 596.5 | **+122.29** | 1.63 → 1.48 | 1.000 |
| m03_K1_L32_tie sentinel | 0 | 924.1 → 924.1 | +0.00 | 1.09 → 1.09 | 1.000 |
| m04_K1_L16_u1.1 | 0 | 859.3 → 859.3 | +0.00 | 1.17 → 1.17 | 1.000 |
| m05_K1_L8_u1.0 | 0 | 797.4 → 828.1 | **+30.66** | 1.24 → 1.21 | 1.000 |
| m06_K1_L16_u1.2 | 0 | 925.1 → 954.7 | **+29.60** | 1.09 → 1.05 | 1.000 |

Per-bottleneck sums: E **+0.0**, R **+0.0**, UB **+1044.3**, UL **+45.4**. Read: the
throttle's entire win is the FIFO cluster, exactly the doc's Finding 2. E- and R-bound
overloads already had their reorder surfaces (SPT heap feeds a choked E one at a time;
RSPT reorders remote queues), so M4 correctly leaves them alone. Storms (o03/08/13/18)
are ~0 by design: with every arrival at t=0 the SPT heap has full information in both
versions and there is nothing left to leapfrog — the doc's +250…+500 CF range therefore
depends on the real tests having arrivals spread in time (their 10–1009× queueing factors
say load >> capacity, which under spread arrivals is the o11/o14 regime).

## 4. What shipped (mechanisms, all default-ON)

- **(a) Bounded prefill dispatch** — `A_PPRE` holds while
  `upSeg = stCount[S_PPRE_RUN]+stCount[S_UP_PRE] ≥ F` (F = `THROT_F` = 2), i.e. the bound
  covers the **FIFO-committed segment**, not the whole pipeline (deviation D1, §5). Held
  work stays in the SPT heap where late shorts leapfrog; the hold `break`s into the
  decode arms so E stays work-conserving.
- **Arming signal (new, D2)** — the pack arms only while
  `live mean tdr > THROT_Q·SLO1` (Q = 2, the doc's own queueing metric, prefix mean) AND
  `live tdr/SLO1 − 1 < dist_base` (the c-term can still pay) AND `w_tp < 0.9`.
- **(b) Admission key = predicted path cost** — heap key is
  `ppre(L)+pproc(L)+ppost(L)+2X(L)` (the SLO1 integrand), per spec. Worth +25.9 on b029
  alone.
- **(c) Contention-gated PSPLIT, auto-ON** at `w_c ≥ 0.45 && num_layers ≥ 4` (`PSPLIT=-1`
  auto; resolves 0 at `THROT=0`). Gate (deviation D4): a specific shorter request must be
  served — in this remote's queue, running its P PRE on E, in the UP FIFO toward this
  remote, or at the top of the admission heap — with remaining work **< half** the
  candidate's, only while live mean tdr ≥ SLO1, and only while no decode group waits at
  this remote. Piece count unchanged (`PSPLIT_A = 0.10` formula).
- **(d) PGUARD-lite** (deviation D3) — two arms: under the overload signal, D PRE holds
  whenever prefill UP transfers are pending (decode compresses into arrival lulls / era
  end — v10's emergent schedule on top of the reordered prefill); in the non-overload
  `w_c ≥ 0.6` regime, holds inside a per-episode budget `0.9·SLO2 − tpot_live` (8-gap
  window), free while `gapExposed == 0` (no request has a token-gap clock running).
- **Never-stuck**: both new holds assert their guard (`upSeg ≥ 1` / `S_UP_PRE > 0`); each
  counted state guarantees a future TDN/XDN. `REF_MODE` untouched. No test-index logic —
  every branch is driven by the scoring line, the task table, or live measurement.

## 5. Deviations from the §3/M4 spec — each needs your sign-off

**D1 — F bounds the FIFO-committed segment, constant 2, not whole-pipeline 2K/max(K,2)/4K.**
The spec'd form was implemented first and measured: `F=max(K,2)` collapses pipelining
where in-flight must cover link latency (o16: tdr ×6.2, −126) or K remotes (b026: tdr
×3.6, −11), and the trickled decode pool shrinks decode groups so per-token link latency
multiplies (o13 tpot 449→5327, −365; y068 983→0; tiny-set ≈ −1100 combined). A fixed F
cannot track pipeline concurrency across regimes; bounding only the unreorderable segment
is service-rate-neutral **by construction** (the link never idles while the segment holds
a transfer; remote queues are SRPT-reorderable and fill at the link's own output rate;
the decode pool matches the unthrottled run). This is the direct mechanization of the
doc's Finding 2 ("floods the unpreemptible UP FIFO"). Sweep: F ∈ {2,3,4} within 0.4 pts
total — a plateau, not a knife-edge.

**D2 — overload arming signal.** Not in the spec; without it the bound perturbs runs that
have no queue to reorder (y054 −264, y066 −99, b034 −11) and runs whose c-term is floored
at 0 where reordering has no prize (bankR has dist_base = 1.0 at q ≈ 12: r007 −15).
Thresholds: Q = 2 separates the overload band (bank: ≥ 9.7×) from the t3 band (≤ 1.63×;
t3 itself 1.58×). Sweep: Q = 1.5 gains +21 total on the bank but moves the arming
threshold inside the t3 band — rejected as a law-4 risk. The `w_tp < 0.9` fence: the tdr
term is worth ≤ 0.1·1000 there and criterion 3 demands ≤ ±0.5%; with the fence the
subset is bit-inert.

**D3 — pg2 redesign.** The spec'd single valve (`tpot_live < 0.9·SLO2`, windowed mean) is
a lagging signal: it never releases in time on small runs (y068: w_c = 1.0 config driven
to score 0) and starves first tokens indefinitely when no gaps exist yet. It also cannot
serve the overload case at all: with the throttle pacing prefill, unguarded decode jumps
into the FIFO gaps and halves the prefill drain rate (UL cluster: tdr ×2.8–3.6,
tp ×0.34–0.64). The shipped two-arm form (§4d) fixes both measured failures and honors
the spec's own contract line ("self-releases before it can push tpot over SLO2") via the
episode budget.

**D4 — PSPLIT gate extension.** The spec's literal gate — "some request waiting in this
remote's `qPProc[k]` has remaining work strictly less than r's" — is **unsatisfiable
under SRPT**: `pickPProc` selects the queue minimum, so no waiter is ever strictly
shorter at dispatch time (the mechanism would be dead code and fail lint gate 4). The
shipped gate keeps the spec's intent ("the waiter is who the preemption point serves")
and extends the search to the shorter request **en route**: running its P PRE, in the UP
FIFO toward this remote, or at the admission-heap top. Three precision guards were added
after measurement: half-margin (near-equal cut-ins swap similar durations, zero-sum minus
S·pieces: m04 −2.9 → 0.00), tdr-pressure ≥ SLO1 (below the floor a boundary can only
cost: b008 −2.5 → −0.05), and no-waiting-decode-at-this-remote (tokens pay immediately;
b011, L=64 decode-deep, −2.9 → 0.00).

## 6. Lint + probes (deliverable runs)

Negative control (`--env THROT=0 --compare ./v10c`, 182 configs):
`metrics differ: 0/182 — L2 trace differs: 0/182 — §4.4.4 OK (bit-identical)`.

Default-env lint (`--bin ./v11 --baseline ../2251A_v10.cpp --src ../2251A_v11.cpp`),
**no env vars set**, exit 0 on both dir sets. Probe counts:

| probe | 156-dir contract | 182-dir (incl. bankM4) | L1 |
|-------|------------------|------------------------|-----|
| thr_hold | 7,134 | 32,059 | ACT=n/a |
| thr_pass | 42,574 | 62,954 | ACT=n/a |
| psplit_cut | 231 hits / 104 acts | 459 hits / 150 acts | 0.45 / 0.33 |
| pg2_hold | 36,246 | 94,584 | ACT=n/a |

Gates: §4.3.1 OK, §4.3.2 OK, §4.2 probe-free OK, §4.3.3 no orphans, §4.3.4
touched = {PGUARD, PSPLIT, SPT, THROT, THROT_F, THROT_Q} — no dead branches. New
switches added to `lint.py`'s `SWITCH_ENV` scrub list (`THROT THROT_F THROT_Q`) — the
only harness change.

Env knobs (local A/B only; CF sees defaults): `THROT=0` → byte-exact v10;
`THROT_F` (default 2), `THROT_Q` (default 2.0); `PSPLIT` now defaults −1 = auto
(0/1 still force).

## 7. Infrastructure finding — the stored `./v10` binary does not match its source

Rebuilding `2251A_v10.cpp` today (same command, same toolchain — Apple clang 17.0.0)
produces behavior **different from the stored `harness/v10` and `v10s` binaries** (e.g.
b008: 894.598/3328 frames stored vs 891.218/5377 rebuilt), while `v10_repaired` (built
00:49, six minutes after the source's 00:43 mtime) matches today's rebuild bit-exactly.
So the toolchain is stable and `./v10`/`./v10s` (built 01:23/01:25) came from a source
state that no longer exists on disk. Implications you should weigh:

- `ab_final.json` (the M2 "+166, 38/156 bind agreement" evidence) was measured against
  that orphaned binary, not against what CF ran (CF compiles the source).
- All M4 numbers use `v10c` (fresh rebuild of `2251A_v10.cpp`) as the anchor, which is
  the semantically correct baseline; the byte-exact contract is against the **v10
  source**, the only artifact CF ever saw.
- Divergence profile (20/182 configs, decode-plan flips on near-tied planWM scores) is
  consistent with either a late uncommitted source tweak or different compile flags on
  those two binaries.

## 8. CF expectations and what to watch in the feedback

Mapping the bank result onto the doc's targets (§4 of the guidance):

- **t9/t10/t15/t17/t18** (q = 10–1009×, w_c 0.33–0.95): if their arrivals are spread in
  time (ramp/burst-like), the o11/o12/o14/o15/o16/o19 regime applies — the doc's
  +250…+500 range is credible; if they are pure all-at-once storms, M4 is intentionally
  ~neutral there. Their m0 sensitivities (0.8–3.2 pts/1%) confirm the pays-only guard
  stays armed (e.g. t17: dist_base ≈ 3300 >> q−1 = 1008).
- **t3** (q = 1.58): throttle correctly disarmed (below Q = 2); the levers are PSPLIT
  (needs num_layers ≥ 4 — **unknown for t3**; if its num_layers < 4 the mimic-cluster win
  does not transfer) and budget-pg2. Mimic evidence: +30…+122 where clumps exist,
  0.00 where they don't. Keep the doc's high-variance +50…+400 framing.
- **t5/t6/t13/t19** (w_tp ≥ 0.8): fenced — bit-inert on the bank subset; CF should show
  byte-identical metrics. Any movement there is a red flag for the fence.
- **After feedback returns**: rerun the m0 solver (each submission adds one observation
  row per test) before M5 work starts, per the sequencing note.
- Rollback: any total below 15978.129 → resubmit v10 immediately (law 4). `THROT=0` is
  the in-source anchor.

## 9. Files

- `2251A_v11.cpp` — the M4 candidate (v10 + THROT pack; `THROT=0` byte-exact).
- `harness/gen_m4.py`, `harness/bankM4/` (26 configs) — the new measuring stick.
- `harness/m4ab.py`, `harness/m4ab_final.json` — acceptance A/B runner + raw rows.
- `harness/lint_v11_182.txt`, `harness/lint_v11_156.txt`, `harness/lint_throt0.json` —
  lint outputs quoted in §6.
- `harness/lint.py` — SWITCH_ENV += THROT THROT_F THROT_Q (only harness edit).
- `harness/v10c` — same-toolchain rebuild of `2251A_v10.cpp` (the A/B anchor).
