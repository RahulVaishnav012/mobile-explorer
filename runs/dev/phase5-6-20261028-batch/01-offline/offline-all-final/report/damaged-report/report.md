# Exploration report: com.sim.app

Run `me-20261028T083215-f9ae9c12`. Result: **running** (completed), class `complete_no_unresolved`.

## In short

- 5 screen(s) found; 12 action(s) tried, 11 completed, 1 failed; 0 skipped on purpose (safety policy or no permission to type).
- Mode: runtime-led depth-first search; engine: simulated. Took not recorded.
- Coverage is partial: see the limits below.

## Facts

| | |
|---|---|
| Application | com.sim.app, version not recorded (not recorded) |
| Launch activity | not recorded |
| Device | not recorded, Android not recorded (API not recorded), not recorded, device type not recorded |
| Started | 2026-10-28T08:32:15-0400 |
| Ended | not recorded (the run did not close normally) |
| Failures / retries | 1 failed action(s); 0 retry(ies) |
| Recovery | restores 11, back_presses 4, replays 0, app_exits 0, activations 0, routes 1, direct 6 |

The application version is not part of this run's evidence (`platform` records it).

## Screens found

| Screen | Reached from | Via action | Picture | Some clickable labels |
|---|---|---|---|---|
| S0001 | start |  | [S0001.png](screenshots/S0001.png) | Alpha, Beta |
| S0003 | S0001 | A0004 | [S0003.png](screenshots/S0003.png) | To Gamma |
| S0004 | S0003 | A0005 | [S0004.png](screenshots/S0004.png) |  |
| S0005 | S0001 | A0008 | [S0005.png](screenshots/S0005.png) |  |
| S0006 | S0001 | A0010 | [S0006.png](screenshots/S0006.png) |  |

## What the actions did

| Outcome | Count |
|---|---:|
| known_state | 6 |
| new_state | 5 |
| failed | 1 |

## Failed or unknown actions (kept as evidence)

- A9001 on S0001 "Broken button": failed (tap raised EngineError) at 2026-10-28T00:00:00-0400

## Limits of this result

- A finished run does not mean the whole application was explored: only the controls this explorer could reach and was allowed to use were tried.
- No platform inventory is attached (package version, components); run `platform` to collect it.
- Some evidence files could not be read: runs/dev/phase5-6-20261028-batch/01-offline/offline-all-final/report/damaged/states/S0002.json: not valid JSON (empty, truncated or damaged).
- 1 action line(s) were unreadable and are not counted.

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
