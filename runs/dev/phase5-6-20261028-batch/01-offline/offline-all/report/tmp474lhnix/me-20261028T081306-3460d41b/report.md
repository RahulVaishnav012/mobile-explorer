# Exploration report: com.sim.app

Run `me-20261028T081306-3460d41b`. Result: **partial** (completed), class `partial_unresolved_or_blocked`.

## In short

- 5 screen(s) found; 11 action(s) tried, 11 completed, 0 failed; 6 skipped on purpose (safety policy or no permission to type).
- Mode: runtime-led depth-first search; engine: simulated. Took 0 s.
- Coverage is partial: see the limits below.

## Facts

| | |
|---|---|
| Application | com.sim.app, version not recorded (not recorded) |
| Launch activity | not recorded |
| Device | not recorded, Android not recorded (API not recorded), not recorded, device type not recorded |
| Started | 2026-10-28T08:13:06-0400 |
| Ended | 2026-10-28T08:13:06-0400 |
| Failures / retries | 0 failed action(s); 0 retry(ies) |
| Recovery | restores 11, back_presses 5, replays 0, app_exits 2, activations 1, direct 6 |

The application version is not part of this run's evidence (`platform` records it).

## Screens found

| Screen | Reached from | Via action | Picture | Some clickable labels |
|---|---|---|---|---|
| S0001 | start |  | [S0001.png](screenshots/S0001.png) | Info dialog, Danger dialog, Unknown dialog, Form dialog, Open perms |
| S0002 | S0001 | A0001 | [S0002.png](screenshots/S0002.png) | OK, Cancel |
| S0003 | S0001 | A0005 | [S0003.png](screenshots/S0003.png) | OK, Cancel |
| S0004 | S0001 | A0009 | [S0004.png](screenshots/S0004.png) | Maybe, Whatever |
| S0005 | S0001 | A0013 | [S0005.png](screenshots/S0005.png) | Name, OK |

## What the actions did

| Outcome | Count |
|---|---:|
| known_state | 6 |
| skipped_dialog_unsupported | 5 |
| new_state | 4 |
| skipped_input | 1 |
| left_app | 1 |

## Limits of this result

- A finished run does not mean the whole application was explored: only the controls this explorer could reach and was allowed to use were tried.
- 5 frontier(s) blocked by a dialog, permission prompt or similar.
- 5 candidate action(s) were left open: blocked.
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
