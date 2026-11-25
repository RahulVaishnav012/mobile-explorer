# Exploration report: com.sim.app

Run `me-20261029T024105-59baed85`. Result: **running** (completed), class `complete_no_unresolved`.

## In short

- 5 screen(s) found; 12 action(s) tried, 11 completed, 1 failed; 0 skipped (reasons under Coverage).
- Mode: runtime-led depth-first search; engine: simulated. Took not recorded.
- Coverage is partial: see the limits below.

## Facts

| | |
|---|---|
| Application | com.sim.app, version not recorded (not recorded) |
| Launch activity | not recorded |
| Device | not recorded, Android not recorded (API not recorded), not recorded, device type not recorded |
| Started | 2026-10-29T02:41:05-0400 |
| Ended | not recorded (the run did not close normally) |
| Failures / retries | 1 failed action(s); 0 retry(ies) |
| Recovery | restores 11, back_presses 4, replays 0, app_exits 0, activations 0, routes 1, direct 6 |

The application version is not part of this run's evidence (`platform` records it).

## Screens found

| Screen | Reached from | Via action | Evidence | Some clickable labels |
|---|---|---|---|---|
| S0001 | start |  | [S0001.png](../damaged/screenshots/S0001.png); [record](../damaged/states/S0001.json), [tree](../damaged/hierarchy/S0001.xml) | Alpha, Beta |
| S0003 | S0001 | A0004 | [S0003.png](../damaged/screenshots/S0003.png); [record](../damaged/states/S0003.json), [tree](../damaged/hierarchy/S0003.xml) | To Gamma |
| S0004 | S0003 | A0005 | [S0004.png](../damaged/screenshots/S0004.png); [record](../damaged/states/S0004.json), [tree](../damaged/hierarchy/S0004.xml) |  |
| S0005 | S0001 | A0008 | [S0005.png](../damaged/screenshots/S0005.png); [record](../damaged/states/S0005.json), [tree](../damaged/hierarchy/S0005.xml) |  |
| S0006 | S0001 | A0010 | [S0006.png](../damaged/screenshots/S0006.png); [record](../damaged/states/S0006.json), [tree](../damaged/hierarchy/S0006.xml) |  |

## What the actions did

| Outcome | Count |
|---|---:|
| known_state | 6 |
| new_state | 5 |
| failed | 1 |

## Failed or unknown actions (kept as evidence)

- A9001 on S0001 "Broken button": failed (tap raised EngineError) at 2026-10-28T00:00:00-0400

## Coverage

- Graph: graph_exhausted; the explorer exhausted the eligible actions of the screens it reached.
- Scrolling areas scanned: 1; scroll gestures: 32; areas not fully scanned: none.
- Candidate actions left open: 0; blocked by a dialog or prompt: 0.
- This summarizes what this run reached; it is not a measure of how much of the application exists.

## Limits of this result

- A finished run does not mean the whole application was explored: only the controls this explorer could reach and was allowed to use were tried.
- No platform inventory is attached (package version, components); run `platform` to collect it.
- Some evidence files could not be read: runs/dev/phase7-20261029-batch/offline-all/report/damaged/states/S0002.json: not valid JSON (empty, truncated or damaged).
- 1 action line(s) were unreadable and are not counted.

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
