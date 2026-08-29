# v11 Guidance — analysis side → implementation side (Fable5)

Target: CF 2251A "Edge–Cloud Collaborative Scheduling". Current best = **v10 (M2), CF total
15978.129**. First place = **16720.078**, gap = **+741.95**. This document is self-contained:
read §0 even if you think you know the context, because it states the laws that previous
versions broke five separate times.

---

## 0. Context (self-contained)

### 0.1 The problem in five lines

Interactive scheduler. One local computer **E**, K identical remotes **C0..C(K−1)**, one shared
link (two independent one-at-a-time FIFO queues, UP and DOWN; transfer time =
`latency + 8·len·bytes_per_token/(bw_gbps·1e6)`, one latency per transfer). Each request does one
prefill trip `P PRE (E) → UP → P PROC (remote, splittable into layer pieces) → DOWN → P POST (E)`,
then `Lout[i]` decode trips `D PRE (E) → UP → D PROC (remote) → DOWN → D POST (E)`, one token per
trip. Decode tasks may group any set of ready requests (D PRE/D POST across remotes; D PROC
single-remote); durations come from a piecewise-linear task-time table read at startup; every task
also pays schedule cost S. A request is pinned to one remote at P PRE. Score per test =
`1000·(w_tp·clamp((tp−tp_base)/(tp_UB−tp_base)) + w_c·max(0, 1−dist/dist_base))` where
`tp = Σ Lout / makespan`, `dist = hypot(max(0,tdr/SLO1−1), max(0,tpot/SLO2−1))`, `tdr` = mean
(P POST completion − arrival), `tpot` = mean gap between consecutive tokens pooled over all
requests. All scoring constants (w_tp, w_c, SLO1, SLO2, tp_base, tp_UB, dist_base) are **given on
line 2 of the input**. 22 preliminary tests (feedback only); finals = mean of 20 frozen tests.

Two exact identities, verified bit-exact on worked Example 1 (they matter below):

```
SLO2 = 3S + dpre(1) + dproc(1) + dpost(1) + 2·X(1)                    (single-token loop, no queueing)
SLO1 = 3S + mean_i[ ppre(Lin) + pproc(Lin) + ppost(Lin) + 2·X(Lin) ]  (unqueued prefill path mean)
X(n) = latency + 8·n·bytes_per_token/(bw_gbps·1e6)
```

So **SLO1 is the zero-interference prefill floor**: `mean_tdr/SLO1 − 1` is pure queueing/
interference, and it is exactly what the w_c component pays for on TDR-bound tests.

### 0.2 Files and workflow

- `2251A_v10.cpp` — current submitted solver (ENGINE=1 default). All env knobs are for local A/B
  only; **CF runs with no env set**, so only defaults matter.
- `harness/` — local interactor + 156-config bank. Trusted (audited; bit-exact on Example 1).
  Compile: `g++ -O2 -std=c++17 -I shim -o v11 ../2251A_v11.cpp`. Single run:
  `python3 run1.py tests/t01_example1.json ./v11` (must print score=500.000003, tdr=30, span=45).
  Full lint + probe gates: `python3 lint.py --bin ./v11 --compare ./v10 --baseline ../2251A_v10.cpp
  --src ../2251A_v11.cpp`. Batch A/B: `ab.py` pattern (see `ab_final.json` for the row schema).
- `harness/m0_params.json` — recovered per-CF-test scoring parameters (SLO1/SLO2/dist_base/
  tp_base/tp_UB/w_tp) + sensitivity (pts per 1% of tdr/tpot/tp). Rerun the solver after every CF
  submission; each submission adds one observation row per test.
- `v1-v10 protocol.docx` — the raw CF feedback lines for every submission to date.

### 0.3 The laws (violating any of these has cost us real submissions)

1. **Every new behavior ON by default.** v5–v8 shipped dead code five times (new branch guarded by
   an env knob whose default didn't select it). `lint.py` gates this; run it before every submit.
2. **Never-stuck invariant**: E (or a remote) may only be deliberately held idle while some
   in-flight task or transfer guarantees a future event frame. A stuck state scores 0.
3. **No test-index logic.** Finals are a different frozen set. Only parameter-driven and
   measurement-driven behavior transfers.
4. **Bank = relative A/B only; CF = ground truth.** Submit milestones, not tweaks. If a CF
   submission regresses below the best-known total, immediately resubmit the best-known version.
5. Output shape: count line then one assignment per line, flush per frame; exit 0 on EOF.

---

## 1. What M2 actually bought (+49.32) — the evidence

Per-test CF metrics of v10 vs v9: **byte-identical on 19 of 22 tests** (same tp, tdr, tpot to the
last printed digit). Only three tests changed:

| test | w_tp | v9 → v10 points | what moved |
|------|------|-----------------|------------|
| 5    | 0.80 | 408.93 → 421.09 (+12.2) | tp 0.887 → 0.937 |
| 6    | 0.90 | 390.42 → 384.56 (−5.9)  | tp 0.698 → 0.685 (**regression**) |
| 19   | 1.00 | 875.39 → 918.40 (+43.0) | tp 0.655 → 0.687, tpot 255 → 184 |

Compare the ceiling we already proved reachable: v4's plain barrier got **tp = 1.069 on t5** —
v10's live engine, in its own best phase, delivers 0.937. The engine did not even reclaim the
known best-of-old-versions on the one test it was built for.

Why: the §3.2 gates only run when `pureDecode` is true, which requires **all four** of
(2251A_v10.cpp:876-879):

```cpp
pureDecode = (prefillInflight == 0)                    // zero prefill anywhere in flight
          && (nTokens >= 8 * max(1LL, nAdmitted))      // avg ≥8 completed iterations
          && (10*(nAdmitted - nFin) >= 7*planPeakP)    // pool ≥ 70% of its peak (drain guard)
          && (planAffine == 1 || K == 1);              // best plan must be affine-family
```

Everywhere else the solver is bit-for-bit v9. Each gate was added because the bank showed the
open-loop plan hurting in that region — and the bank was right to complain: in the final bank A/B
(`ab_final.json`, 156 configs) the planner's predicted bottleneck matches the measured bottleneck
on only **38/156 configs (24%)**, and the engine's total bank gain was +166 points across all 156
configs. The gates correctly protected the downside of an untrustworthy model, and in doing so
they amputated the upside. That is the whole story of +49.

## 2. Root-cause diagnosis

**Finding 1 — the open-loop model cannot be repaired, so stop trusting it.** planWM's steady-state
formula has already absorbed two rounds of patches (affine/cross families, FIFO-stagger RT terms, a
1.15 execution-fidelity penalty) and still predicts the binding resource wrong 76% of the time.
The real system has FIFO stagger, cross-remote sync jitter, prefill interference, and pool churn
that a closed-form T = max(...) will never capture. Every future patch to the formula will need
another safety gate, which will shrink the engine's window further. **The fix is architectural:
choose (W, m, family) by measuring realized score rate in-run and hill-climbing, using the planner
only as a seed.** The interactor is deterministic and the contested tests run thousands of decode
cycles — there is plenty of time to measure.

**Finding 2 — the entire TDR/overload cluster is untouched (M3 was never built).** Admission is
still `ADMIT_W = 4e18` (2251A_v10.cpp:161): every arrival is P PRE'd as soon as E frees up, which
floods the unpreemptible UP FIFO and the remote queues with prefill work in admission order. SRPT
exists in the code (SPT admission heap, RSPT remote queues) but has nothing left to reorder by the
time it acts. The measured cost, from `m0_params.json` (mean_tdr / SLO1 = pure queueing factor):

| test | w_c  | mean_tdr/SLO1 | pts per −1% tdr | halving tdr ≈ |
|------|------|---------------|------------------|----------------|
| 9    | 0.95 | 10.3×         | 2.90             | +145           |
| 10   | 0.85 | 145×          | 3.17             | +159           |
| 15   | 0.55 | 92×           | 2.80             | +137           |
| 17   | 0.33 | 1009×         | 1.01             | +51            |
| 18   | 0.42 | 141×          | 0.80             | +40            |
| 3    | 1.00 | 1.58×         | 13.64            | +250 (at −18%) |

t3 deserves a special note: its tdr = 1329.85 is bit-identical from v2 through v10 — no knob we
have ever shipped touches it. By the SLO1 identity, 487 ms of its 1330 is interference above the
zero-queue floor of 843. It is a near-serial test (avg decode pool ≈ tp·tpot ≈ 0.3 requests), so
the interference is prefill-vs-prefill queueing inside arrival clumps plus decode-vs-prefill
collisions on E and the link. The only levers that can move it are the ones we have never
CF-tested: contention-gated piece-splitting (preemption points) and keeping decode transfers out
of the link while prefill transfers are pending. Treat t3 as a real but high-variance target
(+50…+400), not the sure +499 the old guidance claimed.

**Finding 3 — the throughput cluster needs the engine to run in all phases, not a wider gate.**
During mixed phases E's idle bubbles (waiting on decode round trips) are exactly where prefill
work should run, and vice versa; a work-conserving priority order already interleaves them. What
broke mixed-phase waves in M2's bank tests was one specific mechanism: `inflightWaves` is a single
**global** counter (2251A_v10.cpp:281), so one wave stalled behind a prefill-busy remote freezes
D PRE for every other remote. Affine waves need **per-remote** in-flight accounting. With that
fixed, the wave discipline is safe to run whenever it measures well — which the controller decides.

---

## 3. What to build

Two independent mechanisms, shipped as two milestones. M4 does not touch the decode engine at all;
M5 replaces the engine's gate cage. Keep each behind its own env switch (`THROT=0`, `CTRL=0`) that
reproduces the previous submission byte-exactly — that is the A/B anchor — with **defaults ON**.

### M4 — the TDR pack (bounded prefill dispatch + path-cost SPT + gated preemption + link guard)

**(a) Bounded in-flight prefill.** New gate in the `A_PPRE` arm (2251A_v10.cpp:989-998):
dispatch P PRE only while `prefillInflight < F`, where `prefillInflight` = sum of stCount over
S_PPRE_RUN, S_UP_PRE, S_WAIT_PPROC, S_PPROC_RUN, S_DOWN_PRE, S_WAIT_PPOST, S_PPOST_RUN (note:
**exclude S_WAIT_PPRE** — that is the un-dispatched heap we are protecting). Everything else waits
in the SPT heap `qPPreS`, where a late-arriving short request can still leapfrog — that is the
entire point: it converts nominal SRPT into actual SRPT.

- F by regime, resolved once after reading the scoring line:
  `F = 2K` default; `F = max(K,2)` when w_c ≥ 0.75; `F = 4K` when w_tp ≥ 0.9. Env `THROT_F`
  overrides for local sweeps; tune the three constants on the bank, not per-test.
- Legality: assert F ≥ 1. The gate can only hold while `prefillInflight ≥ F ≥ 1`, and every
  counted state guarantees a future TDN/XDN, so never-stuck is preserved by construction. When
  `prefillInflight == 0` the gate cannot hold.
- Probe: `thr_hold` (HIT when the gate blocks a dispatch; ACT=n/a), `thr_pass`.

**(b) Admission key = predicted path cost.** Replace the SPT heap key (currently raw `Lin`) with
the SLO1 integrand: `ppre(L) + pproc(L) + ppost(L) + 2·X(L)` computed from the table curves.
Identical order when curves are monotone in L, correct when they are not. Also use remaining path
cost (not raw Lin) in the P POST pick if `PSPT` is ever enabled.

**(c) Contention-gated piece-splitting, default ON.** The v10 `emitPProc` gate
(2251A_v10.cpp:565-579) splits when *any* upstream prefill exists — too loose (during a ramp
everything is upstream, so it degenerates to v5's blanket split, which lost 254 CF points and −97
on t3 alone by adding S·pieces to every request's own path). Tighten to: split candidate request r
into pieces **only if** some request waiting in this remote's `qPProc[k]` has remaining work
strictly less than r's remaining work (that waiter is who the preemption point serves). Piece
count as today: `pieces = clamp(floor(PSPLIT_A·pproc_full/S), 1, num_layers)` with PSPLIT_A=0.10.
Default: enabled when `w_c ≥ 0.45 && num_layers ≥ 4`, else off. Probe `psplit_cut`
(ACT = emitted a partial piece).

**(d) Latency-regime link guard (PGUARD-lite).** When `w_c ≥ 0.6`: hold D PRE while any prefill
UP transfer is queued or running (`stCount[S_UP_PRE] > 0`) **and** the live tpot margin is safe
(`tpot_live < 0.90·SLO2`, tpot_live = windowed mean token gap; if no gaps yet, treat as safe).
This keeps decode's per-transfer latencies from head-of-line-blocking TDR-critical prefill bytes
in the FIFO, and self-releases before it can push tpot over SLO2. Legality: S_UP_PRE > 0
guarantees a future XDN. Probe `pg2_hold`.

Bank validation for M4 (add configs first — the current bank under-covers this cluster):
generate ~20 overload configs with `gen.py`/`mkcfg.py`: R 500–2000, arrival storms (all-at-once
and Poisson-burst), heavy-tailed Lin with late short arrivals, K ∈ {1,4,8}, each of
{E, UP-bytes, UP-latency, remote} as the constructed bottleneck, plus ~6 t3-mimics (near-serial
spaced arrivals with 2–3-request clumps, num_layers ≥ 8, K=1, w_c=1). Acceptance: geomean
`mean_tdr/SLO1` down ≥ 25% on the overload set, no config's score down > 2 pts, all tp-regime
configs (w_tp ≥ 0.8 subset) within ±0.5%, full 156-config regression green, lint gates green.

Expected CF: t9/t10/t15/t17/t18 +250…+500 combined, t3 +50…+400 (high variance), t7 +10…+40.
Even the low end triples everything v5–v10 gained together.

### M5 — closed-loop decode controller (replaces the four-gate cage)

Delete the `pureDecode` conjunction and the affine-family and drain guards. In their place, a
measured controller that owns the three decode decisions E makes: when D PRE fires, how many
members it takes, and how D POST coalesces.

**State.** Controller context = pool bucket `b = floor(log2(nAdmitted − nFin))` × phase flag
(prefillInflight > 0 ?). Per context keep: incumbent arm, per-arm last measured J, window
counters. Arms are *policies*, not fixed numbers:

- `A_GREEDY` — exact v9 default behavior (current ENGINE=0 path: take-all D PRE, ACOAL/COAL
  holds). This is the incumbent everywhere at t=0, which automatically keeps every tiny/serial/
  frozen test bit-identical to v9.
- `A_BARRIER` — v4: hold D PRE (legal: only while in-flight work exists) until qDPre == active
  decode pool, then fire everything; D POST takes all.
- `A_WAVE(W, m)` — affine waves with **per-remote** in-flight accounting: maintain
  `inflightWaves[k]` per remote; D PRE for remote k fires when that remote has ≥ m ready members
  (or E has nothing else runnable) and `inflightWaves[k] < W`; members taken = min(ready_k, m).
  D POST target = min(m, size + still-inbound) as today, work-conserving release unchanged.
  Seed (W, m) from planWM once per context; neighbor moves: W ± 1 (clamp 1..8), m ×/÷ 1.5
  (clamp 1..pool).
- `A_CROSS(W, m)` — the cross-family plan (one wave spans all active remotes), same gates with a
  global counter. Keep it as an arm; let measurement, not the model, decide if it ever wins.
- Optional cheap arm, mixed phase + w_tp ≥ 0.9 only: `A_DFIRST` — flip C_PREFILL_FIRST so remotes
  run D PROC before P PROC (keeps the token pipeline hot through arrival storms).

**Measurement.** A window = the shorter of (2 full sweeps of the pool through D POST) or 64
E-decode tasks, but at least 1 sweep; measure
`J = w_tp·clamp((tp_win − tp_base)/(tp_UB − tp_base)) + w_c·(dist_base>0 ? max(0, 1−dist_win/dist_base) : (dist_win==0))`
with `tp_win = tokens in window / window sim-time`, `dist_win` from live ex_tdr (as today,
tdrSum/nAdmitted) and windowed tpot. This is the judge's own formula on live estimates — the same
targets planWM scores against, but fed by measurement instead of the model.

**Search discipline.** Within a context: first time entered with pool ≥ 4 and total tokens ≥ 32,
run one trial window of each seeded arm (A_GREEDY, A_BARRIER, A_WAVE(seed), A_CROSS(seed)) in
fixed order, commit to argmax; afterwards, 1 exploration window in every 8 (round-robin over the
runner-up and one neighbor of the incumbent), commit switch only if the challenger beats the
incumbent by ≥ 2% of J (hysteresis kills limit cycles). Below the entry thresholds the incumbent
is A_GREEDY, i.e. exact v9 — small tests never explore and never change. Exploration is
deterministic (counter-driven, no RNG) so the same test always reproduces.

**Regime fence.** Controller enabled only when `w_tp ≥ 0.25`; below that (t3-class, w_c ≥ 0.75)
the decode side stays A_GREEDY + M4's guards — those tests have ≤ a few points of tp value and
thin tpot margins, so exploration there is all risk and no prize.

**Legality.** Every hold in every arm must keep the invariant: D PRE held only while
(per-remote or global) in-flight decode work exists or prefill is in flight; D POST held only
while inbound members exist; the anyOther/work-conserving release stays as in v10. Assert the
invariant in debug builds. REF_MODE untouched.

**Probes** (lint contract): `ctrl_trial` (window evaluated; ACT = arm switched), `ctrl_commit`,
`ctrl_fence` (controller disabled by regime fence), per-arm fire counters. `CTRL=0` must
reproduce v10 byte-exactly on the whole bank (trace-hash compare via lint.py).

Bank validation: the win targets are the b033/b036/y072/r009/r013/r020-class configs (where M2's
engine already gained +6…+50) — the controller must at least match the engine there — plus the
r016/y041/t_audit_load-class (where the engine was gated off because it lost); the controller must
match v9 within exploration cost (≤ 1%) there. Acceptance: bank total ≥ engine's +166, no config
down > 3 pts, tp on the five t5/t6-mimic configs (`bankR/`) up ≥ 10% geomean.

Expected CF: t5 +30…+250, t6 +6…+150 (worst case it re-finds A_GREEDY and just erases the −5.9),
t13 +0…+80, t19 +10…+40, t4/t16/t8 +10…+50 combined. Realistic total +100…+400.

### Sequencing

Ship **M4 first** (it is independent of the engine and the highest expected value per line of
code), submit to CF, feed the new 22 feedback rows into the m0 solver, then build M5. Do not
bundle them in one submission — attribution is worth more than a week of guessing.

---

## 4. Where the points are (updated, honest ranges)

| cluster | tests | mechanism | realistic CF gain |
|---------|-------|-----------|-------------------|
| overload TDR | 9, 10, 15, 17, 18 | M4 throttle + SRPT + PSPLIT | +250 … +500 |
| near-serial TDR | 3 (+7) | M4 PSPLIT + link guard | +60 … +440 |
| decode throughput | 5, 6, 13, 19, 4, 16 | M5 controller | +100 … +400 |
| already frozen | 1, 2, 11, 12, 14, 20, 22 | none — do not touch | ~0 |

Sum of realistic mid-points ≈ +700 ≈ the gap to #1. We do not need to win every cluster; we need
M4 to land in its range and M5 to land anywhere positive.

## 5. Do-NOTs (each has already cost us at least one submission)

- No more v9 knob tuning (HOLD/ACOAL/EORD/MCAP grid is exhausted; best-of-9-versions = 16055).
- No more accuracy patches to planWM's closed-form model — it is a seed, not an oracle.
- No blanket PSPLIT (v5: −254), no global-counter waves in mixed phase (M2 bank regressions).
- Do not spend effort on the frozen rows above; t14's "headroom" in particular is provably fake
  (identical metrics across 9 wildly different versions).
- No env-default drift: lint.py with `--compare` and `--touched` before every CF submit, run with
  NO env vars set, exactly as CF runs it.
- If a submission scores below 15978.129, resubmit the best-known version immediately.

## 6. Summary in one paragraph

M2 proved the diagnosis right (deliberate wave discipline beats accident: t19 +43) and the
architecture wrong (an open-loop model that is wrong about the bottleneck 76% of the time, caged
behind four safety gates that reduce it to a no-op on 19 of 22 tests). v11 stops modeling and
starts measuring: first ship M4 — bound in-flight prefill at F so the SPT/SRPT machinery finally
has something to reorder, key admission on true path cost, allow contention-gated piece preemption,
and keep decode latency out of the link on latency tests — this attacks the ~+500 overload-TDR
cluster that no version has ever touched; then ship M5 — replace the gate cage with a deterministic
in-run controller that trials {v9-greedy, v4-barrier, per-remote affine waves, cross waves} in
short windows, scores them with the judge's own formula on live measurements, and commits with
hysteresis, so on every test the decode engine converges to whichever discipline that test actually
rewards. Both mechanisms are ON by default, probed, lint-gated, and independently revertible.
