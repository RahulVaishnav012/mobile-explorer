# Exploration report: com.google.samples.apps.nowinandroid.demo.debug

Run `me-20261104T071039-2f902613`. Result: **completed** (agent_stop), class `partial_unresolved_or_blocked`.

## In short

- 7 screen(s) found; 6 action(s) tried, 6 completed, 0 failed; 0 skipped (reasons under Coverage).
- Mode: agent-led; engine: appium. Took 5 min 17 s.
- Coverage is partial: see the limits below.

## Facts

| | |
|---|---|
| Application | com.google.samples.apps.nowinandroid.demo.debug, version not recorded (not recorded) |
| Launch activity | com.google.samples.apps.nowinandroid.MainActivity |
| Device | Android SDK built for x86_64, Android 10 (API 29), x86_64, device type not recorded, emulator-5554 |
| Started | 2026-11-04T07:10:39-0500 |
| Ended | 2026-11-04T07:15:56-0500 |
| Failures / retries | 0 failed action(s); 0 retry(ies) |
| Recovery | restores 0, back_presses 0, replays 0, app_exits 0, activations 0 |

The application version is not part of this run's evidence (`platform` records it).

## Screens found

| Screen | Reached from | Via action | Evidence | Some clickable labels |
|---|---|---|---|---|
| S0001 | start |  | [S0001.png](screenshots/S0001.png); [record](states/S0001.json), [tree](hierarchy/S0001.xml) | Search, Settings, Headlines Headlines, Headlines, UI UI |
| S0002 | S0001 | A0001 | [S0002.png](screenshots/S0002.png); [record](states/S0002.json), [tree](hierarchy/S0002.xml) | Android, Light, Dark, Privacy policy, Licenses, Brand Guidelines |
| S0003 | S0001 | A0003 | [S0003.png](screenshots/S0003.png); [record](states/S0003.json), [tree](hierarchy/S0003.xml) | Search, Settings, For you, Interests |
| S0004 | S0003 | A0004 | [S0004.png](screenshots/S0004.png); [record](states/S0004.json), [tree](hierarchy/S0004.xml) | Search, Settings, Accessibility Follow interest, Follow interest, Android Auto Follow interest, Follow interest |
| S0005 | S0004 | A0005 | [S0005.png](screenshots/S0005.png); [record](states/S0005.json), [tree](hierarchy/S0005.xml) | Search, Back, For you, Saved |
| S0006 | S0005 |  | [S0006.png](screenshots/S0006.png); [record](states/S0006.json), [tree](hierarchy/S0006.xml) | Search, Back |
| S0007 | S0006 | A0006 | [S0007.png](screenshots/S0007.png); [record](states/S0007.json), [tree](hierarchy/S0007.xml) | Search, Back, For you, Saved |

## What the actions did

| Outcome | Count |
|---|---:|
| new_state | 5 |
| known_state | 1 |

## Coverage

- Graph: partial; eligible actions were left open.
- Scrolling areas scanned: 2; scroll gestures: 0; areas not fully scanned: S0001 (not_scanned), S0004 (not_scanned).
- Candidate actions left open: 24 (blocked 5, pending 19); blocked by a dialog or prompt: 1.
- This summarizes what this run reached; it is not a measure of how much of the application exists.

## Limits of this result

- A finished run does not mean the whole application was explored: only the controls this explorer could reach and was allowed to use were tried.
- 2 scrolling area(s) could not be fully scanned: S0001 (not_scanned), S0004 (not_scanned).
- 1 frontier(s) blocked by a dialog, permission prompt or similar.
- 24 candidate action(s) were left open: blocked, pending.
- No platform inventory is attached (package version, components); run `platform` to collect it.

## Agent-led details

8 recorded decision(s), 6 made after reading the screen image. Details: `agent/decisions.jsonl`.

## Device logs

- [device-crash.txt](logs/device-crash.txt) (38 bytes), [device-logcat.txt](logs/device-logcat.txt) (52382 bytes). Lines that mention the app or its processes, plus fatal and ANR lines; they may contain app data.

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
