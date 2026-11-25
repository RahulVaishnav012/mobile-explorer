# Exploration report: com.sim.app

Run `me-20261028T081235-03512353`. Result: **completed**, class `complete_no_unresolved`.

## In short

- 2 screen(s) found; 3 action(s) tried, 3 completed, 0 failed; 3 skipped on purpose (safety policy or no permission to type).
- Mode: runtime-led depth-first search; engine: simulated. Took 0 s.
- All actions the explorer was allowed to take were tried; this is not full coverage of the app.

## Facts

| | |
|---|---|
| Application | com.sim.app, version not recorded (not recorded) |
| Launch activity | not recorded |
| Device | not recorded, Android not recorded (API not recorded), not recorded, device type not recorded |
| Started | 2026-10-28T08:12:36-0400 |
| Ended | 2026-10-28T08:12:36-0400 |
| Failures / retries | 0 failed action(s); 0 retry(ies) |
| Recovery | restores 2, back_presses 1, replays 0, app_exits 0, activations 0, direct 1 |

The application version is not part of this run's evidence (`platform` records it).

## Screens found

| Screen | Reached from | Via action | Picture | Some clickable labels |
|---|---|---|---|---|
| S0001 | start |  | [S0001.png](screenshots/S0001.png) | Type something, Password, Nickname, Submit, About |
| S0002 | S0001 | A0005 | [S0002.png](screenshots/S0002.png) |  |

## What the actions did

| Outcome | Count |
|---|---:|
| skipped_input | 2 |
| skipped_risky | 1 |
| input_done | 1 |
| new_state | 1 |
| known_state | 1 |

## Limits of this result

- A finished run does not mean the whole application was explored: only the controls this explorer could reach and was allowed to use were tried.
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
