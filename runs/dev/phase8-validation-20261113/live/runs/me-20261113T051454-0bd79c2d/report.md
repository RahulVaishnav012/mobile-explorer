# Exploration report: me.fixture.authlab

Run `me-20261113T051454-0bd79c2d`. Result: **partial** (idle_timeout), class `incomplete_stopped`.

## In short

- 1 screen(s) found; 0 action(s) tried, 0 completed, 0 failed; 0 skipped (reasons under Coverage).
- Mode: agent-led; engine: appium. Took 20 min 37 s.
- Coverage is partial: see the limits below.

## Facts

| | |
|---|---|
| Application | me.fixture.authlab, version not recorded (not recorded) |
| Launch activity | me.fixture.authlab.MainActivity |
| Device | Android SDK built for x86_64, Android 10 (API 29), x86_64, device type not recorded, emulator-5554 |
| Started | 2026-11-13T05:14:54-0500 |
| Ended | 2026-11-13T05:35:31-0500 |
| Failures / retries | 0 failed action(s); 0 retry(ies) |
| Recovery | restores 0, back_presses 0, replays 0, app_exits 0, activations 0 |

The application version is not part of this run's evidence (`platform` records it).

## Screens found

| Screen | Reached from | Via action | Evidence | Some clickable labels |
|---|---|---|---|---|
| S0001 | start |  | [S0001.png](screenshots/S0001.png); [record](states/S0001.json), [tree](hierarchy/S0001.xml) | Email, Password, Login, Sign up, Forgot password, My bookings |

## Coverage

- Graph: partial; eligible actions were left open.
- Scrolling areas scanned: 0; scroll gestures: 0; areas not fully scanned: none.
- Candidate actions left open: 6 (pending 6); blocked by a dialog or prompt: 0.
- This summarizes what this run reached; it is not a measure of how much of the application exists.

## Limits of this result

- A finished run does not mean the whole application was explored: only the controls this explorer could reach and was allowed to use were tried.
- The run was stopped by: idle_timeout (no request for 1200s; memory saved, the frontier is NOT exhausted; resume with agent resume). Eligible actions remain.
- 6 candidate action(s) were left open: pending.
- No platform inventory is attached (package version, components); run `platform` to collect it.

## Agent-led details

0 recorded decision(s), 0 made after reading the screen image. Details: `agent/decisions.jsonl`.

## Device logs

- [device-crash.txt](logs/device-crash.txt) (38 bytes), [device-logcat.txt](logs/device-logcat.txt) (76893 bytes). Lines that mention the app or its processes, plus fatal and ANR lines; they may contain app data.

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
