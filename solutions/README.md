# Source index

Every version ever submitted or built is preserved here, including the ones that
lost points. Nothing has been pruned for flattery. See the score table in the
root `README.md` for what each one scored officially.

| Directory | Versions | Era |
|---|---|---|
| `01-exploration/` | scheduler_v1 – v7 | first working scheduler, greedy + knobs |
| `02-tuning/` | v8 – v12s | the parameter-tuning plateau (~15,928 → 15,980) |
| `03-planner/` | v14s – v21s | model-driven decode planning (→ 16,109) |
| `04-final/` | v23s – v25s + D2 builds | REFORGE engine → SPLICE (16,132.337) |
| `dev/` | v20_flank_instrumented | instrumented dev build, NOT a submission |

## Two things that look like duplicates but are not

**`2251A_D2_v19.cpp` and `2251A_D2_v25.cpp` differ from `2251A_v19s.cpp` /
`2251A_v25s.cpp` by exactly one byte** — the telemetry compile-time flag, at
offset 1988 and 1880 respectively (`'1'` → `'0'`). The `D2` files are the clean
builds with telemetry off. **`2251A_D2_v25.cpp` is the final submission that
produced 16,132.337.**

**`dev/v20_flank_instrumented.cpp`** was originally named `solution.cpp`, which
was misleading — it is not the final answer. It is the v20-era FLANK development
build carrying probes and telemetry, kept because the probe scaffolding is what
made per-test attribution possible.

## Version numbering gaps

There is no v13 and no v22 source. Both were planned and partially specified
(`process/handoff_v22.md` exists) but abandoned before a submittable build.
