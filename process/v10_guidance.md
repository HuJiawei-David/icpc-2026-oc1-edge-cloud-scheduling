# v10 Guidance — analysis side → implementation side (Fable5)

Target: CF 2251A "Edge–Cloud Collaborative Scheduling". Current v9 = **15928.81** (sum of the 22
preliminary tests — verified: the per-test points in the protocol doc sum to exactly 15928.810).
First place = **16720.078**, gap = **+791.27**. Finals are the *mean of 20 frozen tests*, so every
improvement must be driven by the startup parameters (K, S, latency, bw, bytes_per_token,
num_layers, SLO1, SLO2, tp_base, tp_UB, dist_base, w_tp, w_c) and the task-time table — never by
test index.

This document replaces the previous per-knob experimentation strategy. The knob space of v8/v9 has
been exhausted (best-of-all-9-versions per test = 16055.7, still 664 short of #1). The remaining
gap requires **two structural changes** to the engine, not more knob flips.

---

## 1. Recovered facts (use these, do not re-derive)

### 1.1 Per-test weights, exactly recovered from the CF feedback lines

Solving `w_tp*norm_tp + w_c*norm_c = normalized_score` with `w_tp + w_c = 1` across versions gives
(cross-checked on ≥2 versions per test, residual < 1e-4):

| test | w_tp | w_c  | v9 norm_tp | v9 norm_c | v9 pts  | status | realistic headroom |
|------|------|------|-----------|-----------|---------|--------|--------------------|
| 1    | 0.5  | 0.5  | 0.000     | 1.000     | 500.0   | FROZEN (1 request, serial floor) | 0 |
| 2    | 0.5  | 0.5  | 0.000     | 1.000     | 500.0   | FROZEN (tp arrival-capped, dist=0) | 0 |
| 3    | 0.0  | 1.0  | —         | 0.5006    | 500.6   | contested — TDR | **+499** |
| 4    | 0.30 | 0.70 | 0.4258    | 0.9443    | 788.8   | contested — tp + c | +211 |
| 5    | 0.80 | 0.20 | 0.2617    | 0.9977    | 408.9   | contested — **tp** | **+546** |
| 6    | 0.90 | 0.10 | 0.3236    | 0.9920    | 390.4   | contested — **tp** | **+609** |
| 7    | 0.0  | 1.0  | —         | 0.9148    | 914.8   | contested — TDR+TPOT | +85 |
| 8    | 0.25 | 0.75 | 0.7005    | 0.8475    | 810.7   | contested — c + tp | +189 |
| 9    | 0.05 | 0.95 | 0.9593    | 0.7242    | 736.0   | contested — TDR | +262 |
| 10   | 0.15 | 0.85 | 0.9942    | 0.6297    | 684.4   | contested — TDR | +315 |
| 11   | 0.5  | 0.5  | 0.0004    | 1.000     | 500.2   | FROZEN | 0 |
| 12   | 0.99 | 0.01 | 0.8079    | 0.000     | 799.8   | FROZEN (tp identical across all 9 versions ⇒ arrival-capped; c worth ≤10) | ~0 |
| 13   | 0.75 | 0.25 | 0.6858    | 0.8463    | 725.9   | contested — tp | +236 |
| 14   | 0.65 | 0.35 | 0.2103    | 0.7959    | 415.3   | FROZEN (tp AND mean_tdr byte-identical across all 9 versions ⇒ uncontended serial path; SLO1≈163.6 < path floor 192.5) | ~0 |
| 15   | 0.45 | 0.55 | 0.9824    | 0.4958    | 714.8   | contested — TDR (hard: SRPT didn't move it) | +100~277 |
| 16   | 0.98 | 0.02 | 0.9735    | 0.9118    | 972.3   | minor | +28 |
| 17   | 0.67 | 0.33 | 0.9867    | 0.6884    | 888.2   | contested — TDR | +103 |
| 18   | 0.58 | 0.42 | 0.9910    | 0.8116    | 915.7   | contested — TDR | +79 |
| 19   | 1.0  | 0.0  | 0.8754    | —         | 875.4   | contested — tp (v4 got 0.9169) | +125 |
| 20   | 0.38 | 0.62 | 0.9953    | 0.9987    | 997.4   | ~frozen | +3 |
| 21   | 0.50 | 0.50 | 0.9915    | 0.9491    | 970.3   | minor | +30 |
| 22   | 0.50 | 0.50 | 0.8409    | 0.9969    | 918.9   | contested — tp (identical across v2..v9!) | +80 |

**Contested totals: ≈ +1870 available on the tp axis (t4,5,6,8,13,16,19,22), ≈ +1660 on the TDR/c
axis (t3,7,8,9,10,15,17,18,21).** The leader holds 791 more of this than we do. The two biggest
single prizes are t5+t6 (+1155, pure decode throughput) and t3 (+499, pure mean-TDR).

Do not spend any effort on the FROZEN rows. In particular the old sensitivity estimate treated
t14's +585 "paper headroom" as real; it is not — every version from v1 to v9, with wildly
different decode policies, produced tp=0.003564 and mean_tdr=192.489397 to 6 decimals. That test
is uncontended and at its serial floor.

### 1.2 SLO recovery per test — do this first, it's cheap and it aims everything else

For any test with 0 < norm_c < 1: `dist_base = dist / (1 − norm_c)` (single observation).
With ≥2 versions differing in (mean_tdr, mean_tpot, dist) you can solve for SLO1 and SLO2 from
`dist² = max(0,tdr/SLO1−1)² + max(0,tpot/SLO2−1)²`. The 9-version history in the protocol doc
gives up to 9 observation points per test — a tiny least-squares/enumeration per test nails both.

Worked examples (verify these when you implement the solver):
- **t3**: v2 (tdr 1329.85, tpot 61.54, dist 0.577735) with ex_tpot=0 ⇒ SLO1 = 842.89. Cross-check
  v5: pred ex_tdr = 1424.85/842.89 − 1 = 0.690443 vs reported 0.690444. ✔ From v1's tpot=133.88:
  SLO2 ≈ 64.9. **Conclusion: t3's dist is 100% TDR. mean_tdr must drop 1330 → 843 (−37%) for the
  full +499; every −13.3 ms of mean TDR ≈ +13.6 pts. Constraint: keep tpot < 64.9 while doing it.**
- **t7**: same method gives SLO2 ≈ 51, SLO1 ≈ 725 (rougher). Both terms bind: need tdr −16% AND
  tpot −23% for +85.
- **t9**: tpot=0 ⇒ SLO1 = 5726.29/10.336 = 554. dist_base = 33.85. Every −554 ms of mean TDR = +28 pts.
- **t10**: SLO1 ≈ 1259 (if tpot ≤ SLO2), dist_base = 388.9. Halving mean TDR (182.5k → 91k) = +157 pts.

Deliverable: a small script that ingests the 9-version metric table and outputs, per test:
(SLO1, SLO2, dist_base, w_tp, w_c, which term binds, pts-per-1%-tdr, pts-per-1%-tpot,
pts-per-1%-tp). Keep it with the repo; rerun after every CF submission (each submission's feedback
line adds an observation point).

---

## 2. Diagnosis — why v3→v9 plateaued

### Finding A: the decode engine has no deliberate steady state

The code *contains* the correct steady-state math (`cycOf`, `waveSize`, `scoreTarget` all compute
the pipelined cycle bound `max(W·e(m), W·u(m), W·d(m), W·r(m), RT(m))`) but the *engine never
executes that plan*. What actually runs is one of two accidental extremes:

- **v9 default (HOLD=0)**: fire D PRE with whatever happens to sit in qDPre. In pure-decode phases
  this decays into per-remote cohorts cycling independently (each DOWN arrival triggers a D POST,
  whose members immediately re-fire as a small D PRE), *except* that whenever two DOWNs land within
  one E-task window the cohorts merge — so the effective group size random-walks between P/K and P
  depending on event timing. The realized (W, m) is an accident.
- **v4 (HOLD=1)**: strict barrier — wait for the entire pool, fire one giant wave, E idles for the
  whole link+remote round trip of every wave.

Neither is the optimum, and the CF evidence shows they win on *disjoint* test sets (v4 wins t4, t5,
t8, t16, t18, t19; v9 wins t6, t7, t13, t20, t21): the optimum (W, m) differs per test and sits
between the extremes. Our norm_tp on t5/t6 (0.26–0.32) needs roughly a **2.5–3× tp increase** to
reach tp_UB — that is exactly the magnitude separating a serialized wave from a properly pipelined
one when E-work, link time, and remote work are comparable.

Also note: all the "measured harmful" verdicts on WAVES / PIPE / EORD=A / EORD=D were measured
*inside* this accidental engine, where the global `inbound`-based D POST hold and the EORD priority
ladder fight any wave split. They are verdicts about interactions with the old engine, **not**
design constraints on a new one. Do not carry them forward as facts.

### Finding B: admission floods FIFO stages and destroys reorderability (the TDR cluster)

`ADMIT_W = 4e18` means every arrived request is P PRE'd as soon as E is free. Consequences on
overloaded tests (t9, t10, t15, t17, t18: mean TDR 5.7k … 19M ms):

- The UP link is an unpreemptible FIFO. Once 2000 prefill transfers are enqueued in
  admission-time SPT order, a *later-arriving short request* is stuck behind all of them. SRPT can
  only reorder what is still in our own queues.
- Same for the per-remote P PROC queues: RSPT (v9's one real change) recovered only −3.3% TDR
  because by the time work reaches a remote queue most of the sorting freedom is already spent.

The classic fix is **bounded dispatch**: keep at most F prefills in flight (P PRE issued, P POST
not yet done), hold everything else in the SPT priority queue where a late short arrival can still
leapfrog. Per their own sensitivity numbers (−10% mean TDR ≈ +255 CF pts), a 20–40% TDR cut on the
overload cluster is worth +300–600.

### Finding C: the scoring parameters are read but barely used

w_tp/w_c/SLO1/SLO2/tp_base/tp_UB/dist_base are all handed to us at startup, and the per-test
weights vary from (0, 1) to (1, 0). v9 runs essentially one policy for all of them. A pure-latency
test (t3: w_c = 1) should be scheduled *completely differently* from a pure-throughput test
(t19: w_tp = 1) — and we get to know which is which on line 2 of the input.

---

## 3. The v10 redesign

Keep: fast I/O, the request state machine, the Curve interpolation, the exact meters, SPT
admission + RSPT remote queues, LB work-balanced remote pick, C_PREFILL_FIRST on remotes, the
one-task-per-resource / never-stuck legality discipline. Replace the decode firing logic and the
admission gate.

### 3.1 Planner: choose (W*, m*) by maximizing the judge's own formula

Recompute lazily (cache key = (nAdmitted, nFin), like `scoreTarget` does today):

```
P = nAdmitted − nFin            // active decode pool
for W in 1..min(P, 64):
    m      = ceil(P / W)
    share  = ceil(m / K)
    e(m)   = 2S + dpre(m) + dpost(m)                       // E cost per wave
    u(m)   = min(K,m)·lat + 8·m·bpt/(bw·1e6)               // UP link per wave
    d(m)   = u(m)                                          // DOWN symmetric
    r(m)   = S + dproc(share)                              // per remote per wave
    RT(m)  = (S+dpre(m)) + (lat + 8·share·bpt/(bw·1e6)) + (S+dproc(share))
           + (lat + 8·m·bpt/(bw·1e6)) + (S+dpost(m))       // one wave's own round trip
    T      = max(W·e(m), W·u(m), W·d(m), W·r(m), RT(m))    // steady-state sweep period
    tp̂    = P / T
    tpot̂  = T                                             // each request tokens once per sweep
    score  = w_tp·clamp01((tp̂−tp_base)/(tp_UB−tp_base))
           + w_c·(dist_base>0 ? max(0, 1 − dist̂/dist_base) : (dist̂==0 ? 1 : 0))
      where dist̂ = hypot(ex_tdr_live, max(0,(tpot̂−SLO2)/SLO2))
pick (W*, m*) = argmax score; tie → smaller W (fewer S payments).
```

This is `waveSize` + `scoreTarget` unified — the math already exists in the file; the change is
that **the engine will actually execute it** (§3.2). Note the W=1/m=P candidate reproduces v4's
barrier and the W=K candidate reproduces v9's per-remote cycling, so the planner *dominates both
prior versions by construction* — this alone should reclaim the +127 best-of-versions gap.

ex_tdr_live: current `tdrSum/nAdmitted` vs SLO1 (as today). Known bias: not-yet-admitted requests
will report larger TDRs; acceptable.

### 3.2 Decode engine: depth-W pipeline with group-size gate (no cohort bookkeeping)

State: `inflightWaves` = number of D PRE groups fired whose matching D POST has not completed.

E-side rules when free (replacing holdDPre/holdDPost/ACOAL/HOLD logic):

- **D POST**: fire when `qDPost.size() ≥ min(m*, tokens still expected from in-flight waves)`
  OR no other E-work is runnable (work-conserving fallback). Take everything in qDPost.
- **D PRE**: fire when `qDPre.size() ≥ m*` AND `inflightWaves < W*`;
  also fire (any size ≥ 1) when no other E-work is runnable AND `inflightWaves < W*`.
  Take `min(qDPre.size(), m*)` members — do NOT always take everything; taking exactly m* is what
  keeps the waves separated instead of re-merging into a barrier.
  Never hold unless some in-flight task/transfer/prefill guarantees a future event (same
  `joinable > 0` invariant as today — this preserves the never-stuck guarantee).
- The `inflightWaves < W*` cap is the anti-fragmentation guard: it stops the v9 death spiral where
  every DOWN arrival spawns a new tiny group.

Remote side: unchanged (P PROC first via RSPT pick, else D PROC taking its whole queue). Merging
members of two waves inside one D PROC is fine — D POST legality is per-member, and the merge only
re-synchronizes waves that drifted together.

E priority order: keep 'B' (P POST, P PRE, D POST, D PRE) as the base. The old fear that
prefill-first starves decode is neutralized by §3.3's admission cap: at most F prefill tasks can
interpose. Add one safety valve: if the decode pipeline is fully stocked (`inflightWaves == W*`
and `qDPre < m*`), prefill work runs anyway (it does, in order B). If local traces show decode
starvation during arrival storms despite the cap, add a credit rule (≥1 decode task per C
consecutive prefill tasks) — measure before adding.

### 3.3 Admission throttle: bounded in-flight prefill (the TDR lever)

- New gate on P PRE: fire only while `prefillInflight < F`, where `prefillInflight` counts states
  S_PPRE_RUN … S_PPOST_RUN (the existing stCount sum already used for PGUARD).
- F from regime: `F = 2K` default; `F = K` when w_c ≥ 0.75; `F = 4K` when w_tp ≥ 0.9 (keep remotes
  fed; pool growth is what throughput tests want). Tune on the local bank.
- Everything not yet dispatched stays in qPPreS (SPT) where late short arrivals leapfrog — that is
  the entire point. This turns nominal-SRPT into actual-SRPT on the overload cluster
  (t9/t10/t17/t18: +300–600 available; t3's −37% TDR target most likely also needs this).
- Admission key: today it's raw L_in. Switch to predicted total prefill cost
  `ppre(Lin) + pproc(Lin) + ppost(Lin) + 16·Lin·bpt/(bw·1e6)` — same order when curves are
  monotone, correct when they are not. Cheap.

### 3.4 Latency regime (w_c high) specializations

Regime by parameters only: `latency-regime` iff w_c ≥ 0.6, `throughput-regime` iff w_tp ≥ 0.6
(overlap impossible). In latency regime:

- Planner unchanged (its score formula already prefers small T when SLO2 binds), but additionally
  cap m* so that predicted tpot̂ = T ≤ SLO2 whenever any (W,m) satisfies it — on t3 the constraint
  is explicit: tpot must stay < 64.9 while we cut TDR.
- F = K (max reorderability).
- Enable gated PSPLIT (piece budget `pieces·S ≤ 0.10·pproc`, split only under contention — the
  gate already exists): a 4096-token P PROC monopolizes a remote for up to ~10⁴ ms; piece
  boundaries are the only preemption points SRPT can use. v5's −254 was a *blanket* split; the
  gated variant was never given a CF run. Measure on overload configs specifically.
- Work-conserving decode (fire-on-idle always allowed), no coalescing holds — tp is worth ≤ 150 of
  the 1000 on these tests and TDR/TPOT are worth 850+.

### 3.5 What NOT to keep

Delete or bypass in the new path (keep behind env flags for A/B only): HOLD ladder, ACOAL twin
gates + hysteresis + linkBound, COAL inbound barrier, WAVES/WPIPE/PIPE, MCAP/MCAP_MODE, tdrCap,
kneeSize/eKnee. The planner + two gates of §3.2 subsume all of them. Every one of those knobs was
a partial answer to "what is the right (W, m)"; the planner answers it directly.

---

## 4. Where the points are expected

| priority | change | tests | expected |
|----------|--------|-------|----------|
| 1 | planner + pipelined decode engine (§3.1–3.2) | t5, t6, t13, t4, t8, t19, t22, t16 | +300 … +800 (union of v4/v9 behaviors ≈ +127 is the floor, by construction) |
| 2 | admission throttle + true SRPT (§3.3) | t9, t10, t17, t18, t15, and t3's TDR target | +200 … +500 |
| 3 | latency-regime specialization + PSPLIT (§3.4) | t3, t7, t8(c), t21 | +100 … +400 (t3 alone is +499 at full capture) |
| 4 | SLO-recovery script (§1.2) driving per-test targeting | all contested | multiplier for 1–3 |

Reaching #1 (+792) requires roughly: half of the t5/t6 tp headroom plus a third of the TDR
cluster. That is consistent with what a correct pipeline + correct SRPT should produce; it does
not require winning every contested point.

---

## 5. Validation protocol and guardrails

### 5.0 Harness status — independently audited 2026-08-24, TRUSTED with caveats

The `harness/` directory was audited by the analysis side against the problem statement. Verified:
- `interactor.py` mechanics match the statement line-by-line (transfer formula, per-direction FIFO,
  per-remote UP in increasing index, piece rules, per-member XDN gating, table interpolation with
  end clamping, S+dur occupancy, FIN beside final TDN, stuck detection, frame coalescing).
- **Bit-exact reproduction of worked Example 1** (all 11 timestamps; score 500.0000027586 equals CF
  test #1's reported points to every digit). Example 2's multi-remote FIFO mechanics verified by
  scripted replay with hand-checked arithmetic.
- Violation detection works (premature task, double-assign, wrong remote → loud Violation).
- All 156 configs (`bank/` 48, `bankR/` 28, `tiny/` 72, `tests/` 8) satisfy every statement
  constraint (ranges, ΣLout, w-sum, tp_UB > tp_base, table validity, nondecreasing arrivals).
- `solved.json` cross-validated by an independent derivation (t3: SLO1 842.67 vs 842.89, SLO2
  65.18 vs 64.9 by two unrelated methods); reconstructing CF scores from it: 15/22 tests fully
  recovered, worst error 1.68 pts. t1/t2 unrecovered (frozen anyway); t11/t12/t14/t15/t18 miss
  tp_base/tp_UB (all tp-capped, low impact).

Caveats you must respect:
- **`2251A_v10.cpp` (v9 + PROBE instrumentation) is MISSING** — the README references it but only
  the compiled `harness/v10` binary survives. Treat that binary as untrusted; recreate the probe
  build from `2251A_v9.cpp`/`v9_pristine.cpp` before using `lint.py`'s probe gates. Recompile all
  binaries from source yourself; never measure against a binary you didn't build.
- The interactor has no wall-clock limit (a hung solver hangs the run) and its parser is stricter
  than CF: count on its own line, one assignment per line. v9 complies; keep v10's output identical
  in shape.
- The bank is a *regime-matched proxy*, not the CF tests. Use it for relative A/B and regression;
  CF submissions remain the only ground truth for absolute points.
- `harness/README.md` documents the workflow (compile with `-I shim` on macOS, `run1.py`,
  `lint.py` gates); the closed-form SLO identities there (SLO1/SLO2 = serial reference schedule)
  were verified bit-exact on Example 1 and are a hard constraint when fitting CF configs.

1. **Local first**: run the full 156-config harness as regression on every change. Add configs that mimic
   the contested CF tests' *regimes* (w_c=1 latency configs; w_tp≥0.8 with each of E / link-bytes /
   link-latency / remote as the constructed bottleneck; burst-overload arrival patterns). Use the
   V8DBG meters to confirm, per config, which resource the planner *predicts* binds vs which one
   *measures* as busiest — the planner is only trustworthy once those agree on the bank.
2. **CF submissions are the ground truth** and each one yields 22 new (tp, tdr, tpot, dist)
   observation rows — feed them back into the §1.2 solver. Submit milestone versions, not every
   tweak. Milestone plan: M1 = planner wired but forced to emulate v9 (must be score-identical on
   the bank, byte-identical output ideally); M2 = engine live; M3 = throttle + regimes.
3. **The default-value audit trap** (v5–v8 all shipped with their new branch unreachable!): every
   new behavior must be ON by default, verified via a temporary stderr counter with NO env vars
   set, exactly as CF runs it. Make this a checklist item for every submission.
4. **Zero-score discipline**: all holds must keep the invariant "only hold while some in-flight
   task/transfer guarantees a future event". The new gates in §3.2/§3.3 satisfy it (inflightWaves>0
   or prefillInflight>0 or joinable>0 in every hold branch) — assert it in debug builds. Any
   protocol violation scores 0 on that test; nothing in this plan is worth that risk.
5. **No test-index logic anywhere.** Finals are a different frozen set; only parameter-driven
   behavior survives the transfer. (Reading the per-test feedback to *tune parameter thresholds*
   is fine; branching on "this looks like test 17" is not.)
6. **Time limit**: 15 s, ≤2e6 frames. The planner is O(64) per recompute with heavy caching —
   negligible. Keep the O(size) D PRE/D POST scans linear as today.

## 6. Summary for the implementer, in one paragraph

Stop tuning the v9 knob space — it is exhausted and its "harmful" verdicts are artifacts of the
accidental engine. Build the planner that already half-exists in `waveSize`/`scoreTarget`, make
the engine execute its (W*, m*) via two gates (D PRE fires at size m* while fewer than W* waves
are in flight; D POST fires at m* or when idle), bound in-flight prefill at F to make SPT/SRPT
real, specialize the latency regime using the SLOs the judge hands us, and aim each test with the
SLO-recovery table from §1.2. Priorities 1 and 2 are each independently worth several hundred
points; together they cover the 791-point gap.
