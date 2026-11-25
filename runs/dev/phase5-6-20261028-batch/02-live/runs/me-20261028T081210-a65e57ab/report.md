# Exploration report: com.wdiodemoapp

Run `me-20261028T081210-a65e57ab`. Result: **failed** (engine_failure), class `incomplete_stopped`.

## In short

- 1 screen(s) found; 0 action(s) tried, 0 completed, 0 failed; 1 skipped on purpose (safety policy or no permission to type).
- Mode: runtime-led depth-first search; engine: appium. Took 2 min 21 s.
- Coverage is partial: see the limits below.

## Facts

| | |
|---|---|
| Application | com.wdiodemoapp, version not recorded (not recorded) |
| Launch activity | com.wdiodemoapp.MainActivity |
| Device | Android SDK built for x86_64, Android 10 (API 29), x86_64, device type not recorded, emulator-5554 |
| Started | 2026-10-28T08:12:10-0400 |
| Ended | 2026-10-28T08:14:31-0400 |
| Failures / retries | 0 failed action(s); 1 retry(ies) |
| Recovery | restores 1, back_presses 0, replays 0, app_exits 0, activations 0 |

The application version is not part of this run's evidence (`platform` records it).

## Screens found

| Screen | Reached from | Via action | Picture | Some clickable labels |
|---|---|---|---|---|
| S0001 | start |  | [S0001.png](screenshots/S0001.png) | Home, Webview, Login, Forms, Swipe, Drag |

## What the actions did

| Outcome | Count |
|---|---:|
| skipped_destructive | 1 |

## Limits of this result

- A finished run does not mean the whole application was explored: only the controls this explorer could reach and was allowed to use were tried.
- The run did not finish normally (engine_failure); everything recorded before it stopped is kept.
- 5 candidate action(s) were left open: pending.
- No platform inventory is attached (package version, components); run `platform` to collect it.

## Errors

- engine_failure: appium unreachable: <urlopen error [Errno 111] Connection refused> (errors/error-001.json)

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
