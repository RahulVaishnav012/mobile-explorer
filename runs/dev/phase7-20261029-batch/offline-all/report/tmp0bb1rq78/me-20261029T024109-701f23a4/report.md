# Exploration report: com.sim.app

Run `me-20261029T024109-701f23a4`. Result: **partial** (completed), class `partial_unresolved_or_blocked`.

## In short

- 5 screen(s) found; 11 action(s) tried, 11 completed, 0 failed; 6 skipped (reasons under Coverage).
- Mode: runtime-led depth-first search; engine: simulated. Took 0 s.
- Coverage is partial: see the limits below.

## Facts

| | |
|---|---|
| Application | com.sim.app, version not recorded (not recorded) |
| Launch activity | not recorded |
| Device | not recorded, Android not recorded (API not recorded), not recorded, device type not recorded |
| Started | 2026-10-29T02:41:09-0400 |
| Ended | 2026-10-29T02:41:09-0400 |
| Failures / retries | 0 failed action(s); 0 retry(ies) |
| Recovery | restores 11, back_presses 5, replays 0, app_exits 2, activations 1, direct 6 |

The application version is not part of this run's evidence (`platform` records it).

## Screens found

| Screen | Reached from | Via action | Evidence | Some clickable labels |
|---|---|---|---|---|
| S0001 | start |  | [S0001.png](screenshots/S0001.png); [record](states/S0001.json), [tree](hierarchy/S0001.xml) | Info dialog, Danger dialog, Unknown dialog, Form dialog, Open perms |
| S0002 | S0001 | A0001 | [S0002.png](screenshots/S0002.png); [record](states/S0002.json), [tree](hierarchy/S0002.xml) | OK, Cancel |
| S0003 | S0001 | A0005 | [S0003.png](screenshots/S0003.png); [record](states/S0003.json), [tree](hierarchy/S0003.xml) | OK, Cancel |
| S0004 | S0001 | A0009 | [S0004.png](screenshots/S0004.png); [record](states/S0004.json), [tree](hierarchy/S0004.xml) | Maybe, Whatever |
| S0005 | S0001 | A0013 | [S0005.png](screenshots/S0005.png); [record](states/S0005.json), [tree](hierarchy/S0005.xml) | Name, OK |

## What the actions did

| Outcome | Count |
|---|---:|
| known_state | 6 |
| skipped_dialog_unsupported | 5 |
| new_state | 4 |
| skipped_input | 1 |
| left_app | 1 |

## Coverage

- Graph: partial; the explorer exhausted the eligible actions of the screens it reached.
- Scrolling areas scanned: 0; scroll gestures: 0; areas not fully scanned: none.
- Candidate actions left open: 5 (blocked 5); blocked by a dialog or prompt: 5.
- 5 candidate action(s) belong to a dialog the explorer does not operate.
- 1 candidate action(s) text fields not typed into (no input permission for them).
- This summarizes what this run reached; it is not a measure of how much of the application exists.

## Limits of this result

- A finished run does not mean the whole application was explored: only the controls this explorer could reach and was allowed to use were tried.
- 5 frontier(s) blocked by a dialog, permission prompt or similar.
- 5 candidate action(s) were left open: blocked.
- No platform inventory is attached (package version, components); run `platform` to collect it.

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
