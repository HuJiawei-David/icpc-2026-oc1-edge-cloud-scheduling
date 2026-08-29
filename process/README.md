# Process documents

These are **working documents**, generated during an AI-assisted workflow to
carry state between sessions. They are preserved verbatim and are not polished
prose. They are kept because they are the verification evidence behind the
source files — not as a writeup.

| Pattern | What it is |
|---|---|
| `gates_v*.md` | which verification gates each build passed, and every diff that survived |
| `iteration_log_v*.md` | what was tried in that version, what was measured, what was dropped |
| `handoff_v*.md` | state carried into the next work session, incl. decision trees |
| `lessons_learned.md` | distilled findings after v11 — the local-vs-official divergence analysis |
| `m4_report.md`, `m5_report.md` | milestone engineering reports |
| `reachability.md`, `candidates.md` | headroom analysis per test class |
| `protocols/` | raw per-test judge output for the submissions that were archived |

The most useful single file for an outside reader is `lessons_learned.md`.
The most load-bearing is `gates_v25.md` — it is the audit trail for the final
submission.
