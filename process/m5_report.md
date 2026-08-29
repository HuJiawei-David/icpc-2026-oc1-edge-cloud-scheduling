# M5 milestone report — v12 closed-loop decode controller (implementation side → analysis side)

Status: **built, verified, NOT submitted.** `2251A_v12.cpp` is ready for review. The m0
refresh was done first (§2). The controller ships as specified in §3/M5 of `v11_guidance.md`
with the four review amendments, plus ten spec deviations (§7), each with measured evidence —
including two **negative results** (§4, §8) that recalibrate what M5 can win locally vs on CF.

Baseline for every number: `v11f` = `2251A_v11.cpp` rebuilt fresh with the same toolchain as
`v12` (per the M4 infra rule — no stored binaries anywhere in this report). Rollback anchor and
stop-loss: v11 / 15979.882.

---

## 1. Acceptance checklist (amendment 4 + §3/M5)

| # | criterion | measured | verdict |
|---|-----------|----------|---------|
| A1 | `CTRL=0` reproduces v11 byte-exactly (M4 pack active) | **0/188** metric diffs, **0/188** trace-hash diffs, fresh rebuilds both sides | **PASS** |
| A2 | fence narrowed w_tp<0.9 → w_tp<0.7 (throttle + pg2 era-hold) | implemented under `CTRL` (D9); isolation run (`CTRL_ARM=1` vs `CTRL=0`) **bit-neutral on the whole 0.7–0.9 band** (c01/c02/c03) | **PASS** |
| A3 | pg2-contaminated windows → pseudo-arm "guarded", discarded | implemented; `ctrl_guard` = 2 109 hits at default env | **PASS** |
| A4a | bankR tp geomean +10% | **×0.9999** — and §4 proves +10% is unreachable by ANY selector over these arms (oracle best-of = **+3.0%**); v11's caged engine already holds that headroom | **FAIL as written / recalibrated, see §4** |
| A4b | ≥ engine's gains on b033/b036/y072/r009/r013/r020 (fresh anchors) | v12 vs v11f: y072 **+3.85**, b033 −0.21, b036 0.00, r009 0.00, r013 −0.06, r020 0.00 → engine gains fully retained + wave upside | **PASS** |
| A4c | within 1% of v11 on r016/y041/t_audit_load class | all three **0.00** (bit-inert) | **PASS** |
| A4d | w_c ≥ 0.75 tests bit-inert (fence) | 40 configs with w_tp < 0.25: **0 trace-hash diffs**. (w_tp == 0.25 is controller-enabled — the guidance's own gain list includes t8 at w=0.25) | **PASS** |
| A4e | full 182(+6)-config regression, no violations | 188/188 OK, 0 violations/crashes; net **+12.43**, only **19/188 changed at all**, worst **−1.26** (b043), tp geomean ×1.0002 | **PASS** |
| A4f | lint gates + probes at default env, no env vars | §4.3.1/§4.3.2/§4.2/§4.3.3/§4.3.4 all OK; all 9 CTRL probes live, no orphans, probe-safety 0 perturbed | **PASS** |
| SF1 | t5-class: reclaim A_BARRIER performance | mechanism proven live (§8: b021's bracket committed barrier on a measured +8% J margin); **no local config reproduces t5's barrier-wins physics** (36-config witness sweep, §8) → CF-only validation | **CF-pending, flagged** |
| SF2 | t6-class: never worse than A_GREEDY | witnesses: w25 controller **+39.0 > forced-greedy +27.1**; c01 (t13-mimic) **+8.21** via greedy commit; b021 +2.57 via greedy commit | **PASS (local)** |

Aggregate deltas vs v11f (default env, fresh rebuilds, `m5ab_final.json`):

| set | n | Σ Δscore | worst | best |
|-----|---|----------|-------|------|
| tests | 8 | 0.00 | 0.00 | 0.00 |
| bank | 48 | +0.04 | −1.26 | +2.57 |
| bankR | 28 | +0.59 | −0.53 | +1.21 |
| tiny | 72 | +4.06 | −0.17 | +3.85 |
| bankM4 (o*+m*) | 26 | 0.00 | 0.00 | 0.00 |
| bankM5 | 6 | +7.75 | −0.51 | +8.21 |
| **total** | **188** | **+12.43** | **−1.26** | **+8.21** |

Runtime: worst observed +8 ms vs v11f (b043, 115 vs 107 ms); heaviest overload config unchanged.

## 2. m0 refresh (done first, per instruction)

`v1-v11 protocol.txt` = docx text + labelled v11 block; solver reproduces the CF total
**15979.882 exactly**. The 3 changed tests contributed new observation rows; notable updates:
t17 SLO2 → **278.7** (was ~253), t19 SLO2 → **50.5** (was ~60.5), t16 SLO2 → 75.1.
Throughput-cluster sensitivities confirmed: t13 **+7.19 pts/+1%tp** (hdrm 236), t16 +10.60
(hdrm 26), t19 +9.37 (hdrm 82), t6 +2.95 (hdrm 615), t5 +2.27 (hdrm 578), t4 +1.52 (hdrm 172).

## 3. Recovered state from the interrupted previous attempt

A prior context window built and measured a cage-deleting v12 (per the raw spec: A_GREEDY
incumbent everywhere). Its source is lost, but its five A/B iterations survive
(`m5ab1..5.json`): it plateaued at **−134 net** with bankR tp ×0.992, losing exactly on the
engine-win class (r009/r020/y072/b036) and t_audit_load (−224). Those measurements are the
primary evidence for deviations D1/D2 below — this build treats them as paid-for experiments,
not as something to re-run.

## 4. Oracle sweep — the bankR +10% target is structurally unreachable (negative result 1)

`harness/oracle.py` runs v11f under forced disciplines (DEFAULT / GREEDY=`ENGINE=0` /
BARRIER=`ENGINE=0 HOLD=1` / H50 / H75) over 162 configs. Result (`oracle.json`):

- **v11's default is already per-config best on 20/28 bankR configs** — M2's caged engine
  captured the barrier-class headroom the +10% target assumed was still on the table
  (r020: DEFAULT 473 vs GREEDY 451 vs BARRIER 416).
- A **perfect zero-cost selector** over these arms gets bankR tp geomean **+3.0%** and
  +40.6 pts total. The +10% floor cannot be met by any controller on this bankR.
- The big per-config prizes sit **outside the spec's own fences**: b029 +146 / b010 +8 are
  w_tp = 0.05 (fenced, w_tp < 0.25); y011 +500 / y047 +238 / y021 +153 are pool < 4
  (below the entry gate). Reachable headroom on the whole 162-config set ≈ +100.

Consequence: the local bank's job for M5 is **regression safety**, and the controller's prize
is CF's throughput cluster (t5/t6/t13/t19/t4), where the CF-proven barrier/greedy margins
(t5 barrier tp 1.069 vs 0.937; t6 greedy +5.9) do not exist in any local config (§8).

## 5. What shipped — a default-transparent challenger controller

`CTRL=1` (default). Until a measured window beats the incumbent by the hysteresis margin,
**every byte of output is what v11 would emit**. All state is maintained unconditionally and
read only under `CTRL` (same pattern as the M4 pack), which is what makes A1 byte-exactness
structural.

- **Arms**: `A_INC` (exact v11 hybrid: v9 gates in mixed phase + caged planner engine —
  the incumbent at t=0), `A_GREEDY` (v9 gates everywhere, engine never overrides),
  `A_BARRIER` (v4 hold while joinable>0; fire-fraction 100/75/50% as neighbour moves),
  `A_WAVE` (affine waves with **per-remote** in-flight accounting `inflWavesK[k]`, the §3/M5
  Finding-3 mechanism, planWM-seeded), `A_CROSS` (global-counter waves, planWM-seeded).
- **Windows**: J = the judge's formula on live estimates; tp_win = tokens/sim-time,
  ex_tdr live, tpot = **max(run-pooled mean, windowed mean)** (D10 — the judge pools every
  gap of the run, so tpot damage is permanent and J must see it). Warm-up skip: measurement
  starts after the previous arm's in-flight tokens land (D3 — without it a fresh arm gets
  credit for the incumbent's pipeline; traced on b034/c01).
- **Discipline**: one risk-ordered bracket (INC → GREEDY → WAVE → CROSS → BARRIER), commit
  needs ≥2% over the *running best* and ≥2% (greedy) / ≥5% (others) over A_INC; one
  post-commit verify window with revert; 1-in-8 exploration (runner-up / neighbour) with the
  same margins; **no-win retirement after 2 tries**; 1-in-16 forced A_INC re-anchor while a
  non-INC incumbent stands; drain check. Deterministic — counters only, no RNG.
- **Trial gates** (all measured-in, §7): pool ≥ 8; nTokens ≥ 8·nAdmitted (the engine's own
  steady-state signal); incumbent windowed **ntp < 0.97** (at the clamp J is blind to tp and
  no challenger can win); not draining; risky arms (barrier/wave/cross) deferred to
  pure-decode phase while the w_c term is alive, plus a moat at pooled dist > 0.5·dist_base;
  **Lout=1 traffic exempt** (`gapExposed == 0`) so the t15/t18 E-work channel stays open.
- **In-window damage aborts**: freeze (no tokens, no in-flight decode, > 2× ref-gap),
  gap blow-up (≥4 gaps averaging > 2× ref), stall (window unfinished after 4 sweep-times),
  phase-flip censor (risky arm overrun by an arrival burst → deferred, not scored).
  An aborted committed arm reverts to A_INC.
- **Safety holds dominate**: a pg2 hold is re-applied on top of every arm's gates
  (amendment 3), and any window it touches is discarded as "guarded".
- Legality: barrier holds only while joinable > 0; wave holds only when every ready remote is
  at its W cap (an in-flight wave guarantees a future event); cross holds only while
  inflightWaves ≥ W ≥ 1; D POST holds keep the engine's work-conserving release. Never-stuck
  preserved by construction; REF_MODE untouched.

## 6. Bank A/B — all 19 changed configs (fresh anchors, default env)

| config | w_tp | Δscore | tp× | dominant arm / commits |
|--------|------|--------|-----|------------------------|
| bankM5/c01_t13c_w075 | 0.75 | **+8.21** | 1.034 | **greedy committed** (1249 greedy fires) — the t13-class win |
| tiny/y072_R12_K8_long | 0.50 | **+3.85** | 1.012 | **per-remote wave** (767 wave fires) on an engine-win config |
| bank/b021_K2_long | 0.50 | **+2.57** | 1.019 | **greedy committed** (1530 fires) |
| bankR/r007 | 0.50 | +1.21 | 1.005 | INC (trajectory shift only) |
| tiny/y069_R12_K4_long | 1.00 | +0.38 | 1.005 | INC |
| bank/b008_K1_long | 0.25 | +0.08 | 1.000 | INC |
| bankM5/c03_t5c_w085 | 0.85 | +0.04 | 0.999 | INC |
| b020, b047, r006, b022, r013 | — | −0.01…−0.06 | ~1.000 | INC, trial residue |
| tiny/y057_R8_K4_long | 0.50 | −0.17 | 0.998 | INC (9 trials, greedy briefly held) |
| bank/b033_K4_long | 0.90 | −0.21 | 0.999 | INC |
| bank/b044_K8_long | 0.90 | −0.35 | 0.993 | INC |
| bankM5/c06_w050_K8 | 0.50 | −0.51 | 0.992 | INC |
| bankR/r012 | 0.50 | −0.53 | 0.993 | INC |
| bank/b009_K1_long | 1.00 | −0.71 | 0.997 | greedy committed (marginal, verify accepted) |
| bank/b043_K8_long | 0.65 | **−1.26** | 0.997 | INC — worst config, trial residue |

Everything else — including all 8 `tests/`, all 26 `bankM4/`, r016, y041, t_audit_load, and
every w_c > 0.75 config — is **bit-identical** to v11.

## 7. Spec deviations — each needs sign-off, each has measured evidence

| # | deviation | evidence |
|---|-----------|----------|
| D1 | **Cage retained as the incumbent arm A_INC** (spec: delete pureDecode, A_GREEDY incumbent) | oracle §4 (v11-default already per-config best on most of the bank); prior attempt −134 with losses exactly on the engine-win class (§3). A_GREEDY remains a first-class arm; the controller can and does commit it (c01/b021). |
| D2 | **Single global context** + trial gates (pool≥8, 8·nAdmitted, ntp<0.97, no-drain, pure-phase defer, 0.5·dist_base moat); spec's (bucket×phase) contexts with per-context brackets dropped | per-bucket brackets re-trial during drains (t_audit_load −224 in the prior attempt); t_audit_load traced here: pool ~6-40, cliff at 0.7 ms of pooled tpot = 28 pts — iterations ab1→ab13 show the gates taking it from **−238 to 0.00**. ntp-clamp gate: c02/b036 traced at ntp≈1 losing 12–16 pts to structurally unwinnable trials → both now 0.00/−0.00. |
| D3 | **Windows**: 1-sweep trials; incumbent windows 2 sweeps capped at max(1 sweep, 128 tok); warm-up skip; spec's 64-E-task cap kept only as an early-out | the 64-task bound never binds for big-m arms; 2-sweep brackets on deep pools = ~10 sweeps of exposure (prior attempt's t_audit_load); warm-up mis-attribution traced on b034 (wave committed on inherited-pipeline credit, −67 → +7.6 after fix in ab6). |
| D4 | **Commit discipline**: risk-ordered bracket, ≥2% over running best, 2%/5% margins, verify-and-revert, 2-strike no-win retirement, 1-in-16 re-anchor (spec: plain argmax + endless 1-in-8 with 2%) | b021 traced end-to-end: barrier beat greedy by **0.8% windowed** and lost **10 pts full-run** (windows cannot see ramp-overlap tp); risk-ordering flipped b021 from −5.3 to +2.6. Endless exploration was the prior attempt's standing tax; retirement drives steady-state trial cost to zero (a config's lifetime trial budget ≈ 7–11 windows). CF-t5's barrier margin is ~7% > the 5% gate, so real wins still commit. |
| D5 | **Guarded discards extended** beyond pg2: pool-churn >1.5×, unmeasurable, damage aborts, phase-flip censor | amendment-3 spirit; each abort traced to a failure: one mixed-phase barrier freeze = −237 on t_audit_load (joinable>0 never releases under continuous arrivals); wave drip through prefill-busy remotes = −43-class damage the cycle model cannot predict. |
| D6 | **Risky-arm trials pure-phase-only while w_c alive** + dist>0.5·dist_base moat; `gapExposed==0` exempt | same t_audit_load physics; CF check via m0: **no controller-target test trips the moat** (t15 would at dist ratio 0.504, but t15 is Lout=1 → exempt → the E-bound channel the review asked to keep open stays open). |
| D7 | **Barrier fire-fraction neighbours** (100/75/50%) | oracle: H50/H75 win on r002 (+23), b034 (+6), t_lowload_lat (+29) — the fractions are barrier's natural neighbour moves. |
| D8 | **Cross trial skipped when planAffine==1** | v11's own family evidence (bank: affine +163, cross −32); removing the pointless cross window took y072 from −3.7 to +3.9. Cross still trials (and its probe fires) where the plan is cross-shaped. |
| D9 | **Amendment-2 fence narrowing tied to CTRL** | reconciles amendments 1 and 2 (a hard-coded narrowing would break CTRL=0 byte-exactness). Isolation run: bit-neutral on the local 0.7–0.9 band; on CF t5 v11's throttle arming condition **is** satisfiable (tdr/SLO1 = 4.8 ≥ 2, dist < dist_base), so the narrowing is live insurance exactly where the review intended. |
| D10 | **J's tpot = max(pooled, windowed)** (spec: windowed) | the judge pools all gaps; windowed-only J let trial damage go unpriced (ab1: t_audit_load −237 while every window scored "fine"). |
| — | A model-based trial veto (planWM J < 0.6× incumbent) was **built, measured, and removed** | it blocked the arms that win on b043/y072 (lat50 waves) while passing the ones that lose on c02/b036 — the 76%-wrong model cannot gate trials; only measurement gates trials. Noted here so it is not re-proposed. |

## 8. Success floors (amendment 4) — and negative result 2

**t6-class floor (≥ A_GREEDY): PASS.** A 36-config t5-shaped witness sweep (storm arrivals,
sublinear tables, K∈{2,4,8}, lat∈{2,10,50}, w_tp=0.8) found several greedy-wins configs; the
controller captured w25 at **+39.0 — above forced-greedy's +27.1** (it found a better mixed
trajectory), plus c01 +8.2 and b021 +2.6 via greedy commits. Capture is deliberately partial on
noisy margins (w13 +4.9 of +53; w28 +0.3 of +30) — the same conservatism that caps every loss
at −1.26.

**t5-class floor (≥ A_BARRIER): CF-pending.** In the same 36-config sweep **barrier loses on
every single local config** (−2 to −85): our generator/interactor does not reproduce the
physics that made v4's barrier win CF t5 by +14% tp (M4 taught the same lesson: bank ≠ CF).
What is verifiable locally, and verified: the machinery commits barrier when measurement favors
it — b021's bracket committed barrier on a consistent +8% windowed-J margin and held it against
every re-anchor. If CF t5's pure-decode phase rewards barrier as it rewarded v4, the same path
fires there. This cannot be proven before submission; it is the residual risk of the milestone.

## 9. Lint + probes (deliverable runs, no env vars)

`lint_v12_default.json` — 188 configs, all gates OK, exit 0; diff-touched switches
{CTRL, CTRL_ARM, SPT, THROT}: no dead branches; probe-safety 0/24 perturbed; orphans: none.

| probe | hits | acts | note |
|-------|------|------|------|
| ctrl_trial | 9 441 | 3 432 | windows scored / beat incumbent's last J |
| ctrl_guard | 2 109 | — | discarded (pg2 / churn / aborts / censor) |
| ctrl_commit | 25 | 11 | commit events / chose ≠ A_INC |
| ctrl_fence | 73 956 | — | w_tp < 0.25 at entry-size pool |
| arm_inc / arm_greedy / arm_barrier / arm_wave / arm_cross | 64 242 / 3 867 / 60 / 875 / 16 | — | D PRE fires under each arm — **all five live at default env** |

`lint_v12_ctrl0.json` — CTRL=0 negative control: bit-identical metrics and traces, 188/188.

New env knobs (local A/B only, CF sees none): `CTRL` (0 = byte-exact v11), `CTRL_ARM`
(1..5 force an arm), `CTRLDBG` (stderr window trace, same pattern as `V8DBG`).
`lint.py` already carried `CTRL CTRL_ARM` in SWITCH_ENV; `CTRLDBG` appended (only harness edit).

## 10. CF expectations and what to watch

Entering tests (pool ≥ 4 & tokens ≥ 32 & w_tp ≥ 0.25 reachable): t4, t5, t6, t13(?), t15,
t16(?), t17, t18, t19, t22. Fenced: t3, t7, t9, t10 (w_tp < 0.25); too small: t8, t12, t14,
t20, t21 (pool/token gates).

- **t5** (hdrm 578): two independent levers — the fence narrowing disarms M4's throttle/pg2
  (v11's arming condition is live there), and the controller trials barrier in the
  post-storm pure phase. Watch tp vs 0.937 (v4's 1.069 is the reclaim target) and tdr
  (throttle-off may raise it; at dist_base 1694 the w_c cost is negligible).
- **t6** (hdrm 615): greedy re-find should at worst erase M2's −5.9; c01-class evidence
  says the greedy-commit path works.
- **t19/t22/t4/t13**: deep-pool exploration with planWM-seeded waves; y072-class evidence
  (+3.9 via per-remote waves) is the transfer case.
- **t15/t17/t18** (secondary, not chased): the gapExposed exemption keeps wave/barrier
  trials legal on Lout=1 overloads; a bigger-m decode arm freeing E would show as tdr
  movement — v12 changes **nothing else** that can move tdr there.
- Worst-case guardrail: locally every loss ≤ 1.3 pts/config; if CF nonetheless lands below
  **15979.882**, resubmit v11 immediately (law 4).

## 11. Files

- `2251A_v12.cpp` — the deliverable (base: `2251A_v11.cpp`; CTRL=1 default).
- `v1-v11 protocol.txt`, `harness/m0_params.json` (+ backup `m0_params_v9.json.bak`) — m0 refresh.
- `harness/oracle.py`, `harness/oracle.json` — forced-discipline oracle sweep (§4).
- `harness/m5ab_final.json` — final A/B; `m5v12_ab1..13` — the full iteration record (§7 evidence).
- `harness/lint_v12_default.json`, `harness/lint_v12_ctrl0.json` — lint deliverables.
- `harness/m5ab1..5.json` — the prior attempt's surviving measurements (§3).
- Scratch witness configs (36 t5-shaped sweeps) in the session scratchpad; not added to the
  bank (they duplicate existing coverage; the greedy-witness physics is already in bankM5/c01).
