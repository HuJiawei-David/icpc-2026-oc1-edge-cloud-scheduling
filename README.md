# Edge–Cloud Collaborative Scheduling — ICPC 2026 Online Challenge 1 (Huawei)

> **Final: 93 / 4,428 · 14,401.45 points** — top 2.1%
> Preliminary: 345 / 4,428 · 16,132.337 points.
> Problem A, Codeforces 2251A. Interactive scheduling — 22 preliminary tests, then 20 frozen final tests, × 1000 pts each.

[中文版 / Chinese](README.zh-CN.md)

![Final standings](assets/final-standings.png)

**The finals moved me from #345 to #93.** They ran my last submission on 20 frozen
tests nobody had seen, and that build had been shaped for exactly this: no test-ID
keying, both CPU hazards removed, telemetry stripped. The rest of this README is how
that build came to be the last submission.

![Preliminary standings](assets/preliminary-standings.png)

On the preliminary board, the three rows around mine are the whole story of the last
night of the contest: **0.069 points ahead of #346, 0.122 behind #344.** The final
submission gained +23.19 over what had been my best build for the previous nine days.
Without it I finish somewhere around #395 on that board — and the build that would
otherwise have been frozen into the finals was *net-negative*.

---

## The problem

One edge machine and `K` cloud workers serve inference requests. Every request
makes a round trip `local → remote → local` once to prepare its input (prefill),
then again for every output token (decode). Transfers are FIFO and automatic;
you only choose which ready tasks to start on which free machine. The interactor
streams events, is deterministic and non-adaptive, and never lets you see the
future.

Score per test rewards **decode throughput** and punishes **waiting** — time to
decode ready (TDR) and time per output token (TPOT). 15 s / 256 MB per test.

Full statement: [Codeforces 2251A](https://codeforces.com/problemset/problem/2251/A)
(not redistributed here — it belongs to the problem authors).

## Why it is hard in a way that is not about scheduling

The scheduling is only half of it. The other half is that **you are optimizing a
black box through a narrow, expensive channel.**

- 22 hidden tests. You never see the inputs.
- Each submission returns one protocol line per test — points, `tp`, `mean_tdr`,
  `mean_tpot`, `dist`, `norm_tp`, `norm_c`. That is the entire observation.
- Submissions are rate-limited. Over six days I got roughly two dozen official readings.
- The finals run against a *separate frozen test set*, and they run **your last
  submission** — not your best one.

So the real problem is inference: reconstruct enough of 22 unseen configurations
from 21 aggregate readings to know which change is worth spending a submission on.

## Score history

Every official submission, including the regressions. `Δ` is against the previous
submission on record.

| # | Version | Official | Δ | What changed |
|---:|---|---:|---:|---|
| 1 | `scheduler_v1` | 12,774.094 | — | first working scheduler |
| 2 | `scheduler_v2` | 15,379.374 | **+2,605.28** | batching + basic hold discipline |
| 3 | `scheduler_v3` | 15,928.811 | +549.44 | activation coalescing |
| 4 | `scheduler_v5` | 15,671.757 | **−257.05** | *unconditional* preemptive splitting |
| 5 | `scheduler_v4/v6/v7` | 15,928.811 | 0 | bit-identical protocols returned |
| 6 | `v8` – `v9` | ≈15,928.81 | ~0 | knob tuning — exhausted |
| 7 | `v10` | 15,978.13 | +49.32 | model-driven steady-state decode planning |
| 8 | `v11` | 15,979.88 | **+1.75** | latency pack (local bench predicted **+1,090**) |
| 9 | `v12` | 15,980.6 | +0.7 | closed-loop batching-discipline selection |
| 10 | `v14s` | 15,995.4 | +14.8 | reachability-gated admission |
| 11 | `v15s` | 16,088.6 | **+93.2** | SLO-identity-driven regime detection |
| 12 | `v16s` | 16,094.4 | +5.8 | mimic-validated planner arming |
| 13 | `v17s` | 15,679.1 | **−415.3** | **crashed test #14** — lost the whole test |
| 14 | `v18s` | 16,109.079 | +429.98 | #14 restored by not crashing |
| 15 | `v19s` | **16,109.151** | +0.072 | campaign best — held for 9 days |
| 16 | `v20s` | 16,109.079 | −0.072 | FLANK endgame solver — officially inert |
| 17 | `v21s` | 16,109.078 | −0.001 | M-word telemetry probe |
| 18 | `v23s` | 16,075.323 | **−33.755** | REFORGE engine (see below) |
| 19 | `v24s` | 16,075.323 | 0 | per-test *identical* to v23 — the fix did nothing |
| 20 | **`D2_v25`** | **16,132.337** | **+23.19** | **SPLICE — final submission** |

**Finals** (20 frozen tests, last submission `D2_v25`): **14,401.45 — #93 of 4,428.**

First place on the preliminary board finished at 16,720.08 (15,429.025 on the finals).
The gap I never closed on the preliminary board was ≈ 590 points, and
94.8% of it sat in one axis: decode-throughput shape on the mid-size tests.

## The idea that actually worked: SPLICE

By submission 18 I had two mutually exclusive planners and hard evidence that
each one was better than the other — **on different tests.**

The v23 REFORGE engine produced the campaign's **first official movement on the
latency-bound class in five days**:

```
#8  +23.258      ← first L-class gain, ever
#6   +3.123
#5   +0.273
#12  +0.143
```

and paid for it:

```
#14 −48.834
#13 −10.873
#19  −0.846      →  net −33.755
```

The reflex is to fix the engine so it stops losing #14. I spent a submission on
that (v24) and it came back **per-test bit-identical** — the fix was dead code on
official physics.

SPLICE abandons that framing. Instead of one planner that must be right
everywhere, it **routes by test class and composes the evidence**:

- **M-class** (where the engine lost) → the v21s legacy planner, restored *verbatim*
- **L-class** (where the engine won) → the v24 engine
- O/F classes → untouched

Take the +23.258. Refuse the −48.834. Neither planner is improved; the
*composition* is.

**The predicted score was arithmetic on measured per-test rows, not a local
benchmark sum:** v21s rows, with #8 replaced by 833.935 → **16,132.336
predicted.** Official came back **16,132.337.** All 22 rows matched.

That 0.001 agreement is the point. After five days of local benchmarks
mispredicting official results by up to 600×, the thing that finally predicted
correctly was per-test arithmetic on numbers the judge had actually returned.

SPLICE also removed two CPU hazards that would have been live TLE risk on the
unseen finals under a 15 s limit: **#19 11.7 s → 875 ms, #6 9.0 s → 265 ms.**

## Things that cost me the most

**Local benchmarks and official tests are near-uncorrelated, in both directions.**
The v11 latency pack scored **+1,090 on a benchmark built specifically to model
that scenario class** and **+1.75 officially.** The direction with the smallest
local footprint (v10, model-driven planning) transferred best. I kept relearning
this and it kept being expensive.

**A new branch without a flipped default is dead code.** Adding a conditional on
an env-var knob but leaving the default on the old path means the submitted binary
— which sets no environment variables — never executes the new logic. This happened
**five separate times** (`HOLD==5`, `HOLD==6`, `HOLD==7`, `EORD=='D'`, `HOLD==4`),
burning submissions on no-ops. The fix was `harness/lint.py`: scan every knob under
default env and diff against a pristine build. Any new branch that does not change
behavior under defaults fails the gate.

**Being clever near a resource ceiling breaks things quietly.** The source has a
65,535-character limit; the v25 build hit an unexpected byte wall because an
appendix weighed 4.8 KB instead of the estimated 3.2 KB, forcing last-minute
deletions hours before the deadline.

**One crash costs more than a hundred good heuristics.** v17 lost 415 points on a
single test by crashing. That is more than the entire gain of submissions 7–17
combined.

**The finals run your last submission, not your best.** For most of the final day
the build frozen into the finals would have been the net-negative v24. Guarding
against this — knowing the fallback tree in advance, keeping a verified clean
build ready — mattered more than any optimization.

## What I turned down at the end

There was a measured **+3.54** still on the board (engine-on-M slivers on #5/#6/#12).
Taking it required a two-boundary router fitted on **n=6 observations** — test-ID
keying in disguise, which generalizes to a frozen unseen test set roughly never —
and it would have reintroduced the 6–9 s CPU class that SPLICE had just removed.
Rejected. Given the preliminary margin of 0.069 points this was the closest call of
the contest, and I would make it the same way again: the downside was a zero on a
timed-out test, not a slightly lower score. The finals are the only real verdict on
that call — the build that turned the +3.54 down climbed 252 places on unseen tests.

## Repository layout

```
solutions/     all 28 source versions, by era — nothing pruned (see solutions/README.md)
harness/       local evaluation loop: interactor, generators, gates, lint, sweeps
process/       working documents from the campaign — see the note below
assets/        final and preliminary standings
```

### The local harness

`harness/` is the part most likely to be useful to someone else. It contains a
from-scratch reimplementation of the interactor validated bit-for-bit against
Example 1, config generators covering the three regimes (E-bound / remote-bound /
link-latency-bound), and the gate battery.

The reverse-engineered scoring parameters are the load-bearing piece. `SLO1` and
`SLO2` turned out to be exact closed forms:

```
SLO2 = 3S + dpre(1) + dproc(1) + dpost(1) + 2·X(1)
SLO1 = 3S + mean_i[ ppre(Lin) + pproc(Lin) + ppost(Lin) + 2·X(Lin) ]
where  X(n) = latency + 8·n·bytes_per_token / (bw_gbps · 1e6)
```

Verified digit-for-digit on Example 1 (30.0 / 15.0). Because these are exact
rather than fitted, they become hard constraints when solving for the hidden test
configurations from returned protocol lines — which is what `solveslo.py` and
`solved.json` do.

Quick start:

```bash
cd harness
g++ -O2 -std=c++17 -I shim -o v25 ../solutions/04-final/2251A_v25s.cpp
python3 run1.py tests/t01_example1.json ./v25
# Expected: score=500.000  tp=0.0222222  tdr=30  tpot=0  span=45
# (matches Codeforces test #1 digit-for-digit; run1.py prints score rounded to 3dp)
```

`harness/README.md` has the full tool reference.

## A note on process and on AI assistance

**This project was completed with AI assistance.** The documents under `process/`
— iteration logs, gate records, handoff briefs, protocol transcripts — are working
documents generated during that workflow to carry state between sessions. They are
preserved verbatim as a record, not as authored prose, and they are not polished.
They are here because they are the verification evidence behind the source: 
`process/gates_v25.md` is what says which gates the final build passed and why each
of the 19 remaining diffs was accounted for. Without them the final `.cpp` is a
large file that nobody can audit.

The algorithm design, the submission decisions, and this README are mine.

`solved.json` contains hidden-test scoring parameters reverse-engineered from the
public per-test feedback on my own submissions. The contest is closed and the
finals used a separate frozen set.

## License

Source and harness: MIT. The problem statement is not included and is not mine to
license.
