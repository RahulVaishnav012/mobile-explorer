# Exploration report: com.wdiodemoapp

Run `me-20261202T010404-f42161d4`. Result: **partial** (client_end), class `incomplete_stopped`.

## In short

- 4 screen(s) found; 3 action(s) tried, 3 completed, 0 failed; 0 skipped (reasons under Coverage).
- Mode: agent-led; engine: appium. Took 2 min 13 s.
- Coverage is partial: see the limits below.

## Facts

| | |
|---|---|
| Application | com.wdiodemoapp, version not recorded (not recorded) |
| Launch activity | com.wdiodemoapp.MainActivity |
| Device | sdk_gphone64_x86_64, Android 14 (API 34), x86_64, device type not recorded, emulator-5556 |
| Started | 2026-12-02T01:04:05-0500 |
| Ended | 2026-12-02T01:06:18-0500 |
| Failures / retries | 0 failed action(s); 0 retry(ies) |
| Recovery | restores 0, back_presses 0, replays 0, app_exits 0, activations 0 |

The application version is not part of this run's evidence (`platform` records it).

## Screens found

| Screen | Reached from | Via action | Evidence | Some clickable labels |
|---|---|---|---|---|
| S0001 | start |  | [S0001.png](screenshots/S0001.png); [record](states/S0001.json), [tree](hierarchy/S0001.xml) | Home, Webview, Login, Forms, Swipe, Drag |
| S0002 | S0001 | A0001 | [S0002.png](screenshots/S0002.png); [record](states/S0002.json), [tree](hierarchy/S0002.xml) | Home, Webview, Login, Forms, Swipe, Drag |
| S0003 | S0002 | A0002 | [S0003.png](screenshots/S0003.png); [record](states/S0003.json), [tree](hierarchy/S0003.xml) | side-menu-item-home, side-menu-star-webview, side-menu-item-webview, side-menu-star-login, side-menu-item-login |
| S0004 | S0003 | A0003 | [S0004.png](screenshots/S0004.png); [record](states/S0004.json), [tree](hierarchy/S0004.xml) | permission-switch-camera, permission-switch-microphone, permission-switch-location, permission-switch-photos, Home, Webview |

## What the actions did

| Outcome | Count |
|---|---:|
| new_state | 3 |

## Coverage

- Graph: partial; eligible actions were left open.
- Scrolling areas scanned: 4; scroll gestures: 0; areas not fully scanned: S0001 (not_scanned), S0002 (not_scanned), S0003 (not_scanned), S0004 (not_scanned).
- Candidate actions left open: 37 (pending 37); blocked by a dialog or prompt: 0.
- This summarizes what this run reached; it is not a measure of how much of the application exists.

## Limits of this result

- Language scope: English is the supported language. Safety wording, dialog judgement and workflow signals are written for English text; the language of the app's text is not verified, and Latin-script text is not assumed to be English.
- A finished run does not mean the whole application was explored: only the controls this explorer could reach and was allowed to use were tried.
- 4 scrolling area(s) could not be fully scanned: S0001 (not_scanned), S0002 (not_scanned), S0003 (not_scanned), S0004 (not_scanned).
- 37 candidate action(s) were left open: pending.
- No platform inventory is attached (package version, components); run `platform` to collect it.

## Agent-led details

3 recorded decision(s), 3 made after reading the screen image. Details: `agent/decisions.jsonl`.

## Device logs

- [device-crash.txt](logs/device-crash.txt) (8374 bytes), [device-logcat.txt](logs/device-logcat.txt) (41275 bytes). Lines that mention the app or its processes, plus fatal and ANR lines; they may contain app data.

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
