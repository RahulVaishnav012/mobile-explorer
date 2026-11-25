# Exploration report: com.wdiodemoapp

Run `me-20261103T045003-1de7e58e`. Result: **partial** (completed), class `partial_unresolved_or_blocked`.

## In short

- 6 screen(s) found; 42 action(s) tried, 42 completed, 0 failed; 26 skipped (reasons under Coverage).
- Mode: runtime-led depth-first search; engine: appium. Took 19 min 16 s.
- Coverage is partial: see the limits below.

## Facts

| | |
|---|---|
| Application | com.wdiodemoapp, version 2.2.0 (21) |
| Launch activity | com.wdiodemoapp.MainActivity |
| Device | Android SDK built for x86_64, Android 10 (API 29), x86_64, emulator, emulator-5554 |
| Started | 2026-11-03T04:50:03-0500 |
| Ended | 2026-11-03T05:09:19-0500 |
| Failures / retries | 0 failed action(s); 0 retry(ies) |
| Recovery | restores 36, back_presses 2, replays 0, app_exits 0, activations 0, routes 25, direct 10 |

## Screens found

| Screen | Reached from | Via action | Evidence | Some clickable labels |
|---|---|---|---|---|
| S0001 | start |  | [S0001.png](../runs/me-20261103T045003-1de7e58e/screenshots/S0001.png); [record](../runs/me-20261103T045003-1de7e58e/states/S0001.json), [tree](../runs/me-20261103T045003-1de7e58e/hierarchy/S0001.xml) | Home, Webview, Login, Forms, Swipe, Drag |
| S0002 | S0001 | A0003 | [S0002.png](../runs/me-20261103T045003-1de7e58e/screenshots/S0002.png); [record](../runs/me-20261103T045003-1de7e58e/states/S0002.json), [tree](../runs/me-20261103T045003-1de7e58e/hierarchy/S0002.xml) | button-login-container, button-sign-up-container, Email, Password, button-LOGIN, Home |
| S0003 | S0002 | A0012 | [S0003.png](../runs/me-20261103T045003-1de7e58e/screenshots/S0003.png); [record](../runs/me-20261103T045003-1de7e58e/states/S0003.json), [tree](../runs/me-20261103T045003-1de7e58e/hierarchy/S0003.xml) | Type something, OFF, Dropdown, Select an item..., button-Active, button-Inactive |
| S0004 | S0003 | A0022 | [S0004.png](../runs/me-20261103T045003-1de7e58e/screenshots/S0004.png); [record](../runs/me-20261103T045003-1de7e58e/states/S0004.json), [tree](../runs/me-20261103T045003-1de7e58e/hierarchy/S0004.xml) | Home, Webview, Login, Forms, Swipe, Drag |
| S0005 | S0004 | A0028 | [S0005.png](../runs/me-20261103T045003-1de7e58e/screenshots/S0005.png); [record](../runs/me-20261103T045003-1de7e58e/states/S0005.json), [tree](../runs/me-20261103T045003-1de7e58e/hierarchy/S0005.xml) | renew, Home, Webview, Login, Forms, Swipe |
| S0006 | S0005 | A0036 | [S0006.png](../runs/me-20261103T045003-1de7e58e/screenshots/S0006.png); [record](../runs/me-20261103T045003-1de7e58e/states/S0006.json), [tree](../runs/me-20261103T045003-1de7e58e/hierarchy/S0006.xml) | side-menu-item-home, side-menu-star-webview, side-menu-item-webview, side-menu-star-login, side-menu-item-login |

## What the actions did

| Outcome | Count |
|---|---:|
| known_state | 30 |
| skipped_destructive | 23 |
| no_change | 6 |
| new_state | 5 |
| skipped_input | 3 |
| input_done | 1 |

## Coverage

- Graph: partial; the explorer exhausted the eligible actions of the screens it reached.
- Scrolling areas scanned: 5; scroll gestures: 19; areas not fully scanned: S0006 (screen_changed).
- Candidate actions left open: 0; blocked by a dialog or prompt: 0.
- 23 candidate action(s) held back by the safety policy (labels that look destructive or consequential).
- 3 candidate action(s) text fields not typed into (no input permission for them).
- This summarizes what this run reached; it is not a measure of how much of the application exists.

## Limits of this result

- A finished run does not mean the whole application was explored: only the controls this explorer could reach and was allowed to use were tried.
- 1 scrolling area(s) could not be fully scanned: S0006 (screen_changed).
- Device logs were not collected for this run (the log capture failed or the run ended before it; see logs/run.log).

## Device logs

- No device logs were collected for this run.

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
