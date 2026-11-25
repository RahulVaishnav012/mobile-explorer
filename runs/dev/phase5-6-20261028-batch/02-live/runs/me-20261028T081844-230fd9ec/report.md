# Exploration report: com.wdiodemoapp

Run `me-20261028T081844-230fd9ec`. Result: **partial** (budget_actions), class `incomplete_stopped`.

## In short

- 5 screen(s) found; 14 action(s) tried, 14 completed, 0 failed; 33 skipped on purpose (safety policy or no permission to type).
- Mode: runtime-led depth-first search; engine: appium. Took 8 min 41 s.
- Coverage is partial: see the limits below.

## Facts

| | |
|---|---|
| Application | com.wdiodemoapp, version not recorded (not recorded) |
| Launch activity | com.wdiodemoapp.MainActivity |
| Device | Android SDK built for x86_64, Android 10 (API 29), x86_64, device type not recorded, emulator-5554 |
| Started | 2026-10-28T08:18:44-0400 |
| Ended | 2026-10-28T08:27:25-0400 |
| Failures / retries | 0 failed action(s); 0 retry(ies) |
| Recovery | restores 6, back_presses 0, replays 0, app_exits 0, activations 0, routes 3, direct 3 |

The application version is not part of this run's evidence (`platform` records it).

## Screens found

| Screen | Reached from | Via action | Picture | Some clickable labels |
|---|---|---|---|---|
| S0001 | start |  | [S0001.png](screenshots/S0001.png) | Home, Webview, Login, Forms, Swipe, Drag |
| S0002 | S0001 | A0003 | [S0002.png](screenshots/S0002.png) | button-login-container, button-sign-up-container, Email, Password, button-LOGIN, Home |
| S0003 | S0002 | A0012 | [S0003.png](screenshots/S0003.png) | ME-test-1, OFF, Dropdown, Select an item..., button-Active, button-Inactive |
| S0004 | S0003 | A0023 | [S0004.png](screenshots/S0004.png) | Home, Webview, Login, Forms, Swipe, Drag |
| S0005 | S0004 | A0029 | [S0005.png](screenshots/S0005.png) | renew, Home, Webview, Login, Forms, Swipe |

## What the actions did

| Outcome | Count |
|---|---:|
| skipped_budget | 16 |
| skipped_destructive | 13 |
| known_state | 6 |
| no_change | 4 |
| new_state | 4 |
| skipped_input | 4 |

## Limits of this result

- A finished run does not mean the whole application was explored: only the controls this explorer could reach and was allowed to use were tried.
- 20 candidate action(s) were left open: pending.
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
