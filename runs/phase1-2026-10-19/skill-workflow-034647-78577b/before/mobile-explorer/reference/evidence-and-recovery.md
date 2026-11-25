# Evidence, DFS rules and recovery

## Run directory (outside the skill)
`<runs_dir>/<run-id>/` — `run-id` is the runner's id `me-YYYYMMDDTHHMMSS-xxxxxxxx`; the directory is created fresh (never reused). Layout:
```
manifest.json          run metadata + final status (written at start, updated at the end)
traversal.json         DFS summary: visit order, edges, backtracks, skipped actions, termination
device/device.json     selected device identity + runtime metadata (null for the simulated engine)
states/S0001.json …    one record per discovered state
screenshots/S0001.png  per state (PNG)
hierarchy/S0001.xml    per state (UI hierarchy)
actions/actions.jsonl  one JSON line per attempted or skipped action
logs/events.jsonl      runner audit trail (locks, execs, cleanup) when a real engine is used
logs/run.log           human-readable log
errors/                failure details and failure screenshots when available
```
Never write to the skill directory. Never modify or delete earlier run directories.

## Schemas (version 1)
- `manifest.json`: `schema "me.run/1"`, `run_id`, `started_at`, `finished_at`, `status` (`running|completed|partial|interrupted|failed`), `termination_reason`, `engine`, `authorized`, `target {package, activity}`, `device`, `budget`, `policy`, `config` (redacted), `counts`, `errors`.
- State: `id`, `fingerprint`, `package`, `activity`, `depth`, `parent`, `via_action`, `elements[]` (`key, class, resource_id, text, desc, bounds, clickable, enabled, scrollable`), `screenshot`, `hierarchy`.
- Action line: `id, seq, t, from, depth, stack_depth, element, outcome, to, error, reason, restore {method, back_presses, ok}` (`seq` is null for skipped actions; `restore.method`: `none`, `back`, `back+activate`, `replay`). `outcome`: `new_state | known_state | no_change | left_app | failed | skipped_destructive | skipped_risky | skipped_input | skipped_budget | skipped_unrestorable`.
- `traversal.json`: `schema "me.traversal/1"`, `strategy "dfs"`, `root`, `visit_order[]`, `edges[]`, `trace[]` (events `discover`, `descend`, `backtrack` with state and depth; backtracks carry `restore`), `backtracks`, `restores`, `max_depth_seen`, `skipped[]` (state, element, reason), `counts`, `budget`, `termination {reason, detail}`. Termination reasons: `completed`, `budget_actions`, `budget_states`, `budget_time`, `recovery_failed`, `engine_failure`, `interrupted`.

## DFS rules (minimal, Phase 1)
- A **state** is identified by a fingerprint of the target package, activity (when known) and the interactive elements (class, resource id, text, description) of the target package only; system UI and non-interactive text (clocks) are ignored.
- **Actions** are taps on enabled, clickable elements of the target package, in a fixed order (top-to-bottom, left-to-right). Text inputs are never used.
- Every element has a **label**: its text or description, or, for a text-less clickable container (menu item, list row), the text of its descendants. The label is used to tell elements apart and by the safety policy: labels matching `delete|remove|erase|wipe|reset|clear|factory|uninstall|log out|sign out` are always skipped; `submit|send|pay|purchase|buy|confirm|order|checkout|donate` are skipped unless `--allow-risky`.
- Explore depth-first: take the first untried action; if it reaches a new state, descend; when a state has no untried actions, backtrack (BACK, verify the fingerprint) and continue with the parent's next action. Known states are not re-explored.
- Budgets: `max_depth`, `max_actions`, `max_states`, `max_seconds`; reaching one ends the run as `partial` and records the rest as `skipped_budget`.

## Timeouts, interruption, failure
- Every remote command is bounded; engine calls use bounded HTTP timeouts. Timeout, SIGINT/SIGTERM or an engine failure still writes `traversal.json`, final `manifest.json` and releases the lock/run-owned resources.
- Leaving the target app: press BACK (bounded), then `activate`. If the expected state cannot be restored after bounded BACK presses and a bounded re-activation plus replay of the recorded path, the run ends with `recovery_failed` (partial results kept).
- Never retry blindly: a failed action is recorded once; the next action continues only if the position is verified.
- Not allowed during recovery: force-stop, clear data, install/uninstall, emulator control.

## Reporting
Report observed screens/transitions with state and action ids and file paths. A skipped or failed action is an observation, not a finding. A security finding needs separate evidence (ADR-ME-005).
