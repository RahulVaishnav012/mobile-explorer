# Exploration report: com.sim.app

Run `me-20261029T024106-1f6d0711`. Result: **completed**, class `complete_no_unresolved`.

## In short

- 6 screen(s) found; 11 action(s) tried, 11 completed, 0 failed; 0 skipped (reasons under Coverage).
- Mode: runtime-led depth-first search; engine: simulated. Took 0 s.
- All actions the explorer was allowed to take were tried; this is not full coverage of the app.

## Facts

| | |
|---|---|
| Application | com.sim.app, version not recorded (not recorded) |
| Launch activity | not recorded |
| Device | not recorded, Android not recorded (API not recorded), not recorded, device type not recorded |
| Started | 2026-10-29T02:41:06-0400 |
| Ended | 2026-10-29T02:41:06-0400 |
| Failures / retries | 0 failed action(s); 0 retry(ies) |
| Recovery | restores 11, back_presses 4, replays 0, app_exits 0, activations 0, routes 1, direct 6 |

The application version is not part of this run's evidence (`platform` records it).

## Screens found

| Screen | Reached from | Via action | Evidence | Some clickable labels |
|---|---|---|---|---|
| S0001 | start |  | [S0001.png](../tmp8q1r298h/me-20261029T024106-1f6d0711/screenshots/S0001.png); [record](../tmp8q1r298h/me-20261029T024106-1f6d0711/states/S0001.json), [tree](../tmp8q1r298h/me-20261029T024106-1f6d0711/hierarchy/S0001.xml) | Alpha, Beta |
| S0002 | S0001 | A0001 | [S0002.png](../tmp8q1r298h/me-20261029T024106-1f6d0711/screenshots/S0002.png); [record](../tmp8q1r298h/me-20261029T024106-1f6d0711/states/S0002.json), [tree](../tmp8q1r298h/me-20261029T024106-1f6d0711/hierarchy/S0002.xml) | Go home |
| S0003 | S0001 | A0004 | [S0003.png](../tmp8q1r298h/me-20261029T024106-1f6d0711/screenshots/S0003.png); [record](../tmp8q1r298h/me-20261029T024106-1f6d0711/states/S0003.json), [tree](../tmp8q1r298h/me-20261029T024106-1f6d0711/hierarchy/S0003.xml) | To Gamma |
| S0004 | S0003 | A0005 | [S0004.png](../tmp8q1r298h/me-20261029T024106-1f6d0711/screenshots/S0004.png); [record](../tmp8q1r298h/me-20261029T024106-1f6d0711/states/S0004.json), [tree](../tmp8q1r298h/me-20261029T024106-1f6d0711/hierarchy/S0004.xml) |  |
| S0005 | S0001 | A0008 | [S0005.png](../tmp8q1r298h/me-20261029T024106-1f6d0711/screenshots/S0005.png); [record](../tmp8q1r298h/me-20261029T024106-1f6d0711/states/S0005.json), [tree](../tmp8q1r298h/me-20261029T024106-1f6d0711/hierarchy/S0005.xml) |  |
| S0006 | S0001 | A0010 | [S0006.png](../tmp8q1r298h/me-20261029T024106-1f6d0711/screenshots/S0006.png); [record](../tmp8q1r298h/me-20261029T024106-1f6d0711/states/S0006.json), [tree](../tmp8q1r298h/me-20261029T024106-1f6d0711/hierarchy/S0006.xml) |  |

## What the actions did

| Outcome | Count |
|---|---:|
| known_state | 6 |
| new_state | 5 |

## Coverage

- Graph: graph_exhausted; the explorer exhausted the eligible actions of the screens it reached.
- Scrolling areas scanned: 1; scroll gestures: 32; areas not fully scanned: none.
- Candidate actions left open: 0; blocked by a dialog or prompt: 0.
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
