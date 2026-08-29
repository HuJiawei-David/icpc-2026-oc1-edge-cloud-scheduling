# Lessons Learned Brief — CF 2251A "Edge–Cloud Collaborative Scheduling"

Scope: observed phenomena and conclusions only, distilled from eleven official submissions
(v1–v11), two milestone engineering reports (M4, M5), and the full per-test feedback log.
No implementation details are described; optimization directions are named at the level of
"what was tried," not "how it was built."

---

## 1. Score level and what each direction bought

**Where we stand.** The score is the sum over 22 preliminary tests, 1,000 points each
(22,000 max). Submitted totals: **15,928.81** (v9, end of the tuning era) →
**15,978.13** (v10, +49.32) → **15,979.88** (v11, +1.75 — current best). First place holds
**16,720.08**; the gap is **≈ 740 points**. A twelfth version is built and locally
validated but not yet submitted, so its official effect is unknown.

**The plateau is structural, not incremental.** Taking the best per-test result across the
first nine submissions — a perfect after-the-fact selector over everything ever tried in
that era — yields only ≈ 16,056, still ≈ 664 short of the leader. Seven of the 22 tests
are effectively frozen: their reported metrics are bit-identical across wildly different
strategies, meaning they sit at structural floors (single-request tests, arrival-rate-capped
tests, serial-path tests) with ~0 headroom. The remaining headroom concentrates in two
clusters: tests that pay mainly for **decode throughput** (~+1,870 on paper) and tests that
pay mainly for **queueing latency** (~+1,660 on paper). The leader's edge lives entirely
inside those two clusters.

**Directions attempted, and what each changed on the official score:**

1. **Parameter/knob tuning of the batching and holding heuristics** (nine submissions).
   Produced the 15,928.81 plateau and was then exhausted: the union-of-bests figure above
   proves no combination of that generation's behaviors closes the gap. Two notable
   one-offs from this era: an *unconditional* preemptive-splitting variant cost **−254** in
   a single submission; a *strict full-pool barrier* batching discipline scored ~14% higher
   throughput on one throughput-weighted test than any version since, while losing on other
   tests — first evidence that the optimal batching discipline differs per test.

2. **Model-driven steady-state planning of decode batches**, deployed under conservative
   safety conditions (v10): **+49.32**. Only 3 of 22 tests changed at all; one of the three
   *regressed* (−5.9). Conclusion drawn at the time: the safety conditions correctly
   protected against a mistrusted model, and in doing so amputated nearly all of the upside.

3. **The latency pack** (v11): bounding how much work is simultaneously committed to the
   unreorderable front of the pipeline, ordering admissions by true predicted cost rather
   than nominal size, contention-gated preemption of long first-stage jobs, and a
   link-priority guard for latency-weighted regimes. Official result: **+1.75**, versus
   **≈ +1,090** on a purpose-built local benchmark for exactly this scenario class. This is
   the largest local-vs-official divergence observed in the project (see §3 and §4).

4. **Closed-loop, measurement-driven selection among batching disciplines** (v12, built,
   not yet submitted): instead of trusting a predictive model, trial the candidate
   disciplines briefly in-run, score them with the judge's own formula on live
   measurements, and commit with hysteresis. Locally: +12.4 total, worst single-config
   loss −1.3, and it demonstrably re-finds each historical discipline where that
   discipline measures best. Its official value is the main open question.

A meta-observation across all four: **the two directions with the largest verified local
evidence transferred worst**, and the direction with the most modest local footprint (v10)
transferred best so far. Local evidence quality and official transfer have been close to
uncorrelated.

## 2. Where the time/space budget goes

- **Compute budget is essentially unused.** Worst observed official runtime is ≈ 0.4 s
  against a 15 s limit; reported memory is 0 MB on every test; the heaviest local config
  runs in ≈ 0.1 s. The interaction-step budget is never approached. No internal hotspot
  has ever mattered enough to profile; every strategy tried is computationally cheap
  relative to the limits. The heaviest official tests are the extreme-overload ones
  (thousands of queued requests), and even they finish two orders of magnitude under the
  limit.
- **The binding budgets are not computational.** They are: (a) the submission size cap
  (65,535 characters, handled by a minification step in the tool chain); (b) the *number
  of official submissions* — the official run is the only ground truth, and each
  submission's 22 feedback lines double as new observation points for recovering the
  hidden per-test scoring parameters, so submissions are spent as experiments; and
  (c) analyst/engineering time, which the milestone process (bundling changes, measuring
  locally, submitting rarely) is designed around.

## 3. Edge cases and pitfalls encountered

No literal Wrong Answer verdict ever occurred; in this problem the equivalent failure
modes are **zero or near-zero scores on individual tests** and **invalid experiments**.
Each pitfall below is stated as phenomenon → avoidance principle.

- **Score collapse via the latency penalty.** The first submission scored 0.0 and ~1.9 on
  two tests: the latency-violation distance term grew explosively while throughput was
  fine. Principle: on latency-weighted tests the downside is unbounded while the
  throughput upside is capped, so the latency targets must be protected *first*; a
  strategy is evaluated by its worst latency exposure, not its average gain.

- **Deadlock scores zero.** Any state where the scheduler waits for an event that will
  never come forfeits the whole test. Principle adopted as an invariant: never idle
  deliberately unless something already in flight guarantees a future wake-up; check this
  invariant mechanically, because every batching/holding idea proposed since has had at
  least one variant that violates it.

- **The dead-code trap (hit five times).** Five consecutive submissions shipped a new
  behavior that was silently inactive, because it was guarded by a local experimentation
  switch whose default did not select it — and the official judge runs with defaults only.
  Principle: every new behavior on by default; an automated pre-submit check must prove
  the new code path actually executes under a default environment, and prove that the
  "off" setting reproduces the previous submission byte-for-byte (that byte-exactness is
  also what makes rollback and attribution trustworthy).

- **Local benchmark ≠ official tests, in both directions.** The v11 pack gained ≈ +1,090
  locally and +1.75 officially; conversely, the barrier discipline that officially won a
  throughput test *loses on every local configuration ever generated*, including a
  36-config sweep built specifically to reproduce it. Principle: the local bank is for
  relative A/B and regression safety only; expected-value ranges extrapolated from it are
  unreliable in either direction, and only the official run settles anything.

- **Fake headroom.** One test's apparent ~585-point headroom was targeted for a while
  before noticing its metrics are bit-identical across nine structurally different
  strategies — it sits at a serial floor no policy can move. Principle: cross-version
  metric identity is the cheapest and most reliable detector of frozen tests; check it
  before assigning headroom.

- **Open-loop models mislead, and patching them makes it worse.** The closed-form
  steady-state performance model predicted which resource actually binds on only ~24% of
  local configs. Each accuracy patch required a new safety condition to contain the cases
  it still got wrong, and the accumulated conditions shrank the mechanism's active window
  until it acted on almost nothing. Principle: use models to seed candidates, never to
  veto or gate them; only measurement decides.

- **Stale-binary contamination.** A stored compiled baseline was discovered to differ
  from its own source (the source had been edited after the build), invalidating a round
  of A/B evidence measured against it. Principle: never measure against a binary not just
  rebuilt from the exact source the judge sees; the source, not any binary, is the
  contract.

- **Aggregate-metric subtlety.** One of the judged metrics pools every event of the whole
  run, so transient damage during an in-run experiment is *permanent* in the final score;
  per-window evaluation kept reporting "fine" while the run-level metric was quietly
  ruined. Principle: any in-run evaluation must score damage against the run-level
  aggregate, not the recent window.

- **Harness strictness.** The local interactor accepts a narrower output format than the
  official judge and has no wall-clock timeout (a hung solver hangs the whole run).
  Principle: keep output in the strictest accepted shape and treat solver hangs as
  first-class failures locally.

## 4. Suspected but unverified hypotheses

- **The measurement-driven controller transfers to the official tests.** Specifically,
  that the full-pool barrier discipline still wins the big throughput test the way it did
  historically, and that the controller will find and commit it there. No local
  configuration reproduces that test's physics, so this is verifiable only by submitting.

- **Why the latency pack barely transferred.** Leading hypothesis: the official overload
  tests' arrivals are concentrated (burst-like), leaving nothing for smarter ordering to
  reorder — the local gains came almost entirely from configurations with arrivals spread
  over time, and the local burst-arrival configurations showed ~0 gain by design. Neither
  the arrival shape of the official tests nor this explanation is confirmed.

- **The hardest pure-latency test is movable at all.** Its mean latency has been
  bit-identical for ten consecutive submissions; analysis attributes its ~37% excess over
  the zero-interference floor to self-interference within arrival clumps plus collisions
  between pipeline phases. Mechanisms aimed at exactly that phenomenon gained +30…+122 on
  purpose-built local mimics while the test itself did not move, and one structural
  precondition the intended lever depends on (how finely that test's jobs can be divided)
  is unknown.

- **The recovered scoring parameters are only estimates.** The hidden per-test targets
  were reconstructed by fitting the feedback history; several shifted by ~10% when new
  observations arrived. Every prioritization built on them (headroom tables,
  points-per-percent sensitivities) inherits that uncertainty.

- **Where the leader's ~740 edge actually lives.** The plan assumes it is split roughly
  between the throughput cluster and the latency cluster; nothing observed rules out that
  it is concentrated in one of them, or in a mechanism class not yet conceived.

---

## Addendum (2026-08-27) — the judge environment is Windows/MinGW

Learned from a burned v16 submission: **the Codeforces judge compiles with MinGW on
Windows.** POSIX-only headers do not exist there — the first v16 artifact failed to
*compile* because of `<sys/resource.h>` (`getrusage`), an error no amount of local
running can surface: local success (clang/macOS, 188 configs × many runs) carries zero
information about whether a *different toolchain* accepts the source. This is a category
difference, not a coverage gap.

Standing portability contract for every future submission:

1. Any POSIX-only API must be `#ifdef _WIN32`-branched (Windows side: `GetProcessTimes`,
   PSAPI-v2 `GetProcessMemoryInfo` behind `__has_include(<psapi.h>)`; `NOMINMAX` +
   `WIN32_LEAN_AND_MEAN` before `windows.h`). `<unistd.h>` + `read`/`write` are fine on
   MinGW.
2. **Mandatory pre-submit gate: cross-compile BOTH the dev source and the minified
   artifact with `x86_64-w64-mingw32-g++ -O2 -std=c++17`** (brew `mingw-w64`, installed —
   and note its headers also lack `sys/resource.h`, so an unguarded include fails locally
   too; the guarded form is what must be verified).
3. Every failure path of platform-conditional code must degrade score-neutrally (for the
   telemetry: skipped padding, never a changed schedule).
4. Corroborating detail: the ~15 ms quantization in the official runtime feedback matches
   the Windows CPU-tick — consistent with the judge being Windows all along.
