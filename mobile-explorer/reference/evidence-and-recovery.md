# Evidence, DFS rules and recovery

## Run directory (outside the skill)
`<runs_dir>/<run-id>/` — `run-id` is the runner's id `me-YYYYMMDDTHHMMSS-xxxxxxxx`; the directory is created fresh (never reused). Layout:
```
report.md              plain-language report of the run (open first; see reports.md)
reports/report.json    the same facts for tools
integrity.json         sha256 of every evidence file, written last
manifest.json          run metadata + final status (written at start, updated at the end)
traversal.json         DFS summary: visit order, edges, backtracks, skipped actions, termination
device/device.json     selected device identity + runtime metadata (null for the simulated engine)
device/platform.json   platform inventory (`platform` runs only; see platform-intelligence.md)
states/S0001.json …    one record per discovered state (me.state/2; v1 for historical runs)
captures/C0001.*       per observation: .json record, .png screenshot, .xml hierarchy (own evidence, even for equivalent recaptures)
transitions/T0001.json per action: from/after capture, outcome, kind, comparison class
screenshots/S0001.png  per state (PNG)
hierarchy/S0001.xml    per state (UI hierarchy)
actions/actions.jsonl  one JSON line per attempted or skipped action (family strategy: also `action_key` and `viewport`)
actions/scroll.jsonl   one line per scroll gesture (family strategy): container, direction, why, moved, basis
logs/events.jsonl      runner audit trail (locks, execs, cleanup) when a real engine is used
logs/run.log           human-readable log
logs/device-logcat.txt bounded, filtered device log of the app (device runs); logs/device-crash.txt the crash buffer
errors/                failure details and failure screenshots when available
```
Never write to the skill directory. Never modify or delete earlier run directories.

## Schemas (version 1)
- `manifest.json`: `schema "me.run/1"`, `run_id`, `started_at`, `finished_at`, `status` (`running|completed|partial|interrupted|failed`), `termination_reason`, `engine`, `authorized`, `target {package, activity}`, `device`, `budget`, `policy`, `config` (redacted), `counts`, `errors`.
- State: `id`, `fingerprint`, `package`, `activity`, `depth`, `parent`, `via_action`, `elements[]` (`key, class, resource_id, text, label, desc, bounds, clickable, enabled, scrollable, editable, toggle`), `screenshot`, `hierarchy`.
- Action line: `id, seq, t, from, depth, stack_depth, element, outcome, to, error, reason, restore {method, back_presses, ok}` (`seq` is null for skipped actions; `restore.method`: `none`, `back`, `back+activate`, `replay`). `outcome`: `new_state | known_state | no_change | left_app | failed | skipped_destructive | skipped_risky | skipped_state_change | skipped_input | skipped_budget | skipped_unrestorable | interrupted_before_tap | interrupted_unknown`. The two `interrupted_*` outcomes appear only on an action cut short by SIGINT/SIGTERM (`seq` is set: it was attempted); an action whose outcome was already observed keeps that outcome with `restore: null` and a reason saying the restore did not finish.
- `traversal.json`: `schema "me.traversal/1"`, `strategy "dfs"`, `root`, `visit_order[]`, `edges[]`, `trace[]` (events `discover`, `descend`, `backtrack` with state and depth; backtracks carry `restore`), `backtracks`, `restores`, `max_depth_seen`, `skipped[]` (state, element, reason), `counts`, `budget`, `termination {reason, detail}`. `counts` (also in `manifest.json` and the CLI result, equal in all three, including after interruption): `states`, `actions_attempted` (taps started, including one in flight), `actions_skipped` (lines with `seq` null), `actions_in_flight_at_interruption` (0 or 1), `outcomes` (per outcome, over all action lines), `backtracks`, `restores`, `max_depth_seen`, `termination`. Termination reasons: `completed`, `budget_actions`, `budget_states`, `budget_time`, `recovery_failed`, `engine_failure`, `interrupted`.

## Phase 3 records
Schemas `me.capture/1`, `me.transition/1`, `me.state/2` and the fingerprint levels are described in [state-discovery.md](state-discovery.md). `observe` runs add `observation.json` (`me.observation/1`: the steps and their results).

## Phase 4 records
`traversal.json` schema `me.traversal/2` (family strategy) adds `families` (with variant summaries), `coverage` and `unresolved_coverage` (stop reason per container), `blocked_frontiers`, `qualified_merges`, `uncertain_families`, `settings` and `completeness` (`graph_exhausted` or `partial`). Details: [graph-exploration.md](graph-exploration.md).

## DFS rules (minimal, Phase 1)
- A **state** is identified by a fingerprint of the target package, activity (when known) and the interactive elements (class, resource id, text, description) of the target package only; system UI and non-interactive text (clocks) are ignored.
- **Actions** are taps on enabled, clickable elements of the target package, in a fixed order (top-to-bottom, left-to-right). Text inputs are skipped unless the family strategy runs with an input policy that allows that field ([graph-exploration.md](graph-exploration.md)).
- Every element has a **label**: its text or description, or, for a text-less clickable container (menu item, list row), the text of its descendants. The label is used to tell elements apart. The safety policy checks text, description and resolved label together: values matching `delete|remove|erase|wipe|reset|clear|factory|uninstall|log out|sign out` are always skipped; `submit|send|pay|purchase|buy|confirm|order|checkout|donate` are skipped unless `--allow-risky`. Controls whose Android metadata says they change a stored state (`checkable="true"`, a Switch/ToggleButton/CheckBox/RadioButton-style class, or a clickable row containing one) are always skipped as `skipped_state_change`; `--allow-risky` does not enable them. Navigation entries stay eligible. Spinners, seek bars and custom views without such metadata cannot be recognised.
- Explore depth-first: take the first untried action; if it reaches a new state, descend; when a state has no untried actions, backtrack (BACK, verify the fingerprint) and continue with the parent's next action. Known states are not re-explored.
- Normal exploration has no depth, action, state or total-time cap. It descends until eligible actions in the observed graph are exhausted, then backtracks. Visited fingerprints prevent cycles; this cannot guarantee termination for an application that continually creates genuinely new states.
- Optional positive finite operator/test caps remain. Unset fields are `null` in `budget`. Explicit action/state/time caps end the run as `partial` with `skipped_budget`; an explicit depth boundary is recorded as `max_depth` and may finish as `completed` within that restricted scope. Always disclose exclusions.
- Removing default caps does not add unattended text input, authenticated workflows or exhaustive app coverage. Existing command/HTTP timeouts, bounded recovery and cancellation remain. The Appium daemon still has a finite 24-hour backstop (`ME_APPIUM_DAEMON_MAX_SECONDS`, default 86400; the runner's own 1800-second default is overridden). Long-session operation is not demonstrated: record failure/partial evidence rather than claiming completion.

## Timeouts, interruption, failure
- Every remote command is bounded; engine calls use bounded HTTP timeouts. Timeout, SIGINT/SIGTERM or an engine failure still writes `traversal.json`, final `manifest.json` and releases the lock/run-owned resources.
- Leaving the target app: press BACK (bounded), then `activate`. If the expected state cannot be restored after bounded BACK presses and a bounded re-activation plus replay of the recorded path, the run ends with `recovery_failed` (partial results kept).
- Never retry blindly: a failed action is recorded once; the next action continues only if the position is verified.
- Not allowed during recovery: force-stop, clear data, install/uninstall, emulator control.

## Reporting
Report observed screens/transitions with state and action ids and file paths. A skipped or failed action is an observation, not a finding. A security finding needs separate evidence (ADR-ME-005).
