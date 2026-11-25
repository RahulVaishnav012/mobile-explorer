# Exploration report: me.fixture.authlab

Run `me-20261113T051222-72191f01`. Result: **completed** (agent_stop), class `partial_unresolved_or_blocked`.

## In short

- 3 screen(s) found; 5 action(s) tried, 4 completed, 0 failed; 0 skipped (reasons under Coverage).
- Mode: agent-led; engine: appium. Took 2 min 31 s.
- Coverage is partial: see the limits below.

## Facts

| | |
|---|---|
| Application | me.fixture.authlab, version not recorded (not recorded) |
| Launch activity | me.fixture.authlab.MainActivity |
| Device | Android SDK built for x86_64, Android 10 (API 29), x86_64, device type not recorded, emulator-5554 |
| Started | 2026-11-13T05:12:22-0500 |
| Ended | 2026-11-13T05:14:53-0500 |
| Failures / retries | 0 failed action(s); 0 retry(ies) |
| Recovery | restores 0, back_presses 0, replays 0, app_exits 0, activations 0 |

The application version is not part of this run's evidence (`platform` records it).

## Screens found

| Screen | Reached from | Via action | Evidence | Some clickable labels |
|---|---|---|---|---|
| S0001 | start |  | [S0001.png](screenshots/S0001.png); [record](states/S0001.json), [tree](hierarchy/S0001.xml) | Email, Password, Login, Sign up, Forgot password, My bookings |
| S0002 | S0001 | A0001 | [S0002.png](screenshots/S0002.png); [record](states/S0002.json), [tree](hierarchy/S0002.xml) | <value of the field 'input-reset-email' not shown: an account value was typed>, <value of the field 'input-reset-code' not shown: an account value was typed>, <value of the field 'input-reset-password' not shown: an account value was typed>, Apply reset, Back |
| S0003 | S0002 | A0002 | [S0003.png](screenshots/S0003.png); [record](states/S0003.json), [tree](hierarchy/S0003.xml) | <value of the field 'input-reset-email' not shown: an account value was typed>, <value of the field 'input-reset-code' not shown: an account value was typed>, <value of the field 'input-reset-password' not shown: an account value was typed>, Apply reset, Back |

## What the actions did

| Outcome | Count |
|---|---:|
| new_state | 2 |
| input_done | 1 |
| input_unverified | 1 |
| known_state | 1 |

## Coverage

- Graph: partial; eligible actions were left open.
- Scrolling areas scanned: 0; scroll gestures: 0; areas not fully scanned: none.
- Candidate actions left open: 10 (pending 10); blocked by a dialog or prompt: 0.
- This summarizes what this run reached; it is not a measure of how much of the application exists.

## Limits of this result

- A finished run does not mean the whole application was explored: only the controls this explorer could reach and was allowed to use were tried.
- 10 candidate action(s) were left open: pending.
- Account values were typed by reference during this run (accounts: acct-fixture-1). The screens showed them where the app does not mask them, so the raw screenshots, hierarchy and state files of this run are sensitive: share a redacted `workflow export`, not this run.
- No platform inventory is attached (package version, components); run `platform` to collect it.

## Agent-led details

6 recorded decision(s), 5 made after reading the screen image. Details: `agent/decisions.jsonl`.

## Device logs

- [device-crash.txt](logs/device-crash.txt) (38 bytes), [device-logcat.txt](logs/device-logcat.txt) (66085 bytes). Lines that mention the app or its processes, plus fatal and ANR lines; they may contain app data.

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
