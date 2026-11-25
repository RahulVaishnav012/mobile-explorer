# Phase 4, substage 4b: agent-led exploration (development evidence, 2026-10-23)

Start with `RESULTS_SUMMARY.md`. Development and test evidence only (ADR-ME-018), separate from application results.

- `00-design/`: the proposal (copy) and code hashes before the pilots and at the end.
- `01-offline/`: offline regression results (`final-regression*`), linter output.
- `02-pilot-fixture/`, `03-pilot-wdiodemoapp/`: restart/start/resume outputs and preflight checks of the Appium pilots.
- `05-final-code-confirmation/`: the typing check repeated on the final code (including the result before the fix).
- `06-cold-start-trial/`: the device-free cold-start trial with file markers (selective reference loading).
- `04-analysis/`: `analyze_pilot.py`, `pilot-metrics.json`, `decisions-table.md`, `comparison-protocol.md` (proposed, not run), skill-trial markers.
- `runs/`: every session and lifecycle run directory, including the interrupted and the crashed sessions (kept on purpose). Each agent session has `agent/requests.jsonl`, `agent/device-calls.jsonl`, `agent/decisions.jsonl`, `views/` (viewing JPEGs), `captures/` (original screenshots), `memory.json`, `agent-memory.json`.
- `pilot-env.sh`, `show.py`: test-only helpers used to drive the pilots from the command line. They choose nothing; every action was requested by hand.
