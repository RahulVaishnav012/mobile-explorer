# Phase 4 follow-up evidence (2026-10-23)

Development/test evidence only (ADR-ME-018). Start with `RESULTS_SUMMARY.md`.

- `00-design/`: the pre-follow-up scripts (`scripts-before-followup`, used to reproduce the old defects) and the traceability before the follow-up.
- `01-offline/`: offline test runs, format tools, `final/` (regression results, linter output).
- `02-engine-inspection/`: read-only inspection of Maestro and Mobile MCP (tool lists, capability probes).
- `03-live/`: live suites (`appium_suite.sh`, `engine_suite.sh`, `resume_suite.sh`, `maestro_suite.sh`, `maestro3_suite.sh`), `stages/` (one JSON/rc/err per stage), `runs/` (every run directory, including failed and interrupted ones), `ATTEMPTS.md`, code hashes. `ATTEMPTS.corrupt.txt` is an earlier log file damaged by NUL bytes, kept untouched.
- `04-final/`: `analyze_followup.py` and `live-summary.json`.

Failed, interrupted and defective attempts are kept on purpose; none is counted as an acceptance run.
