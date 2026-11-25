# Exploration report: com.sim.app

Run `me-20261029T024030-0783a59a`. Result: **completed**, class `complete_no_unresolved`.

## In short

- 2 screen(s) found; 3 action(s) tried, 3 completed, 0 failed; 3 skipped (reasons under Coverage).
- Mode: runtime-led depth-first search; engine: simulated. Took 0 s.
- All actions the explorer was allowed to take were tried; this is not full coverage of the app.

## Facts

| | |
|---|---|
| Application | com.sim.app, version not recorded (not recorded) |
| Launch activity | not recorded |
| Device | not recorded, Android not recorded (API not recorded), not recorded, device type not recorded |
| Started | 2026-10-29T02:40:30-0400 |
| Ended | 2026-10-29T02:40:30-0400 |
| Failures / retries | 0 failed action(s); 0 retry(ies) |
| Recovery | restores 2, back_presses 1, replays 0, app_exits 0, activations 0, direct 1 |

The application version is not part of this run's evidence (`platform` records it).

## Screens found

| Screen | Reached from | Via action | Evidence | Some clickable labels |
|---|---|---|---|---|
| S0001 | start |  | [S0001.png](screenshots/S0001.png); [record](states/S0001.json), [tree](hierarchy/S0001.xml) | Type something, Password, Nickname, Submit, About |
| S0002 | S0001 | A0005 | [S0002.png](screenshots/S0002.png); [record](states/S0002.json), [tree](hierarchy/S0002.xml) |  |

## What the actions did

| Outcome | Count |
|---|---:|
| skipped_input | 2 |
| skipped_risky | 1 |
| input_done | 1 |
| new_state | 1 |
| known_state | 1 |

## Coverage

- Graph: graph_exhausted; the explorer exhausted the eligible actions of the screens it reached.
- Scrolling areas scanned: 0; scroll gestures: 0; areas not fully scanned: none.
- Candidate actions left open: 0; blocked by a dialog or prompt: 0.
- 2 candidate action(s) text fields not typed into (no input permission for them).
- 1 candidate action(s) held back as risky.
- This summarizes what this run reached; it is not a measure of how much of the application exists.

## Limits of this result

- A finished run does not mean the whole application was explored: only the controls this explorer could reach and was allowed to use were tried.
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
