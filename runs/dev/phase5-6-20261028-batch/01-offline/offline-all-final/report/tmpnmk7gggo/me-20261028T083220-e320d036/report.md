# Exploration report: com.sim.app

Run `me-20261028T083220-e320d036`. Result: **partial** (budget_actions), class `incomplete_stopped`.

## In short

- 2 screen(s) found; 2 action(s) tried, 2 completed, 0 failed; 3 skipped on purpose (safety policy or no permission to type).
- Mode: runtime-led depth-first search; engine: simulated. Took 0 s.
- Coverage is partial: see the limits below.

## Facts

| | |
|---|---|
| Application | com.sim.app, version not recorded (not recorded) |
| Launch activity | not recorded |
| Device | not recorded, Android not recorded (API not recorded), not recorded, device type not recorded |
| Started | 2026-10-28T08:32:20-0400 |
| Ended | 2026-10-28T08:32:20-0400 |
| Failures / retries | 0 failed action(s); 0 retry(ies) |
| Recovery | restores 1, back_presses 0, replays 0, app_exits 0, activations 0, direct 1 |

The application version is not part of this run's evidence (`platform` records it).

## Screens found

| Screen | Reached from | Via action | Picture | Some clickable labels |
|---|---|---|---|---|
| S0001 | start |  | [S0001.png](screenshots/S0001.png) | Alpha, Beta |
| S0002 | S0001 | A0001 | [S0002.png](screenshots/S0002.png) | Go home |

## What the actions did

| Outcome | Count |
|---|---:|
| skipped_budget | 3 |
| new_state | 1 |
| known_state | 1 |

## Limits of this result

- A finished run does not mean the whole application was explored: only the controls this explorer could reach and was allowed to use were tried.
- The run was stopped by: budget_actions (budget {'max_depth': None, 'max_actions': 2, 'max_states': None, 'max_seconds': None}). Eligible actions remain.
- 4 candidate action(s) were left open: pending.
- No platform inventory is attached (package version, components); run `platform` to collect it.

## Where things are

- `reports/report.json`: the same facts for tools
- `integrity.json`: sha256 of every evidence file
- `manifest.json`: run identity, device, settings, final status
- `traversal.json`: visit order, edges, backtracks, coverage
- `states/`: one record per screen found
- `screenshots/`: one picture per screen (S0001.png ...)
- `hierarchy/`: the UI tree of each screen
- `captures/`: every observation with its own picture and tree
- `transitions/`: one record per action taken
- `actions/`: every action tried or skipped, scroll gestures
- `logs/`: run log, runner events, device logs (device-logcat.txt)
- `errors/`: failures and failure pictures
- `device/`: device identity and platform inventory when collected

## Check this report

Rebuild it from the evidence: `me.py report --run <this directory> --out <new directory>`. Check that nothing changed since the run ended: `me.py verify-run --run <this directory>` (compares every file with `integrity.json`; it detects accidental changes, it does not prove who made them).
