# Exploration report: com.sim.app

Run `me-20261029T023803-c5abf783`. Result: **partial** (budget_actions).

## In short

- 4 screen(s) found; 3 action(s) tried, 3 completed, 0 failed; 3 skipped (reasons under Coverage).
- Mode: runtime-led depth-first search; engine: simulated. Took 1 s.
- Coverage is partial: see the limits below.

## Facts

| | |
|---|---|
| Application | com.sim.app, version not recorded (not recorded) |
| Launch activity | not recorded |
| Device | not recorded, Android not recorded (API not recorded), not recorded, device type not recorded |
| Started | 2026-10-29T02:38:03-0400 |
| Ended | 2026-10-29T02:38:04-0400 |
| Failures / retries | 0 failed action(s); 0 retry(ies) |
| Recovery | none recorded |

The application version is not part of this run's evidence (`platform` records it).

## Screens found

| Screen | Reached from | Via action | Evidence | Some clickable labels |
|---|---|---|---|---|
| S0001 | start |  | [S0001.png](screenshots/S0001.png); [record](states/S0001.json), [tree](hierarchy/S0001.xml) | Alpha, Beta, Gamma |
| S0002 | S0001 | A0001 | [S0002.png](screenshots/S0002.png); [record](states/S0002.json), [tree](hierarchy/S0002.xml) | Alpha One, Alpha Two |
| S0003 | S0002 | A0002 | [S0003.png](screenshots/S0003.png); [record](states/S0003.json), [tree](hierarchy/S0003.xml) | Deep One |
| S0004 | S0003 | A0003 | [S0004.png](screenshots/S0004.png); [record](states/S0004.json), [tree](hierarchy/S0004.xml) |  |

## What the actions did

| Outcome | Count |
|---|---:|
| new_state | 3 |
| skipped_budget | 3 |

## Coverage

- Graph: not recorded.
- Scrolling areas scanned: not recorded; scroll gestures: not recorded; areas not fully scanned: none.
- Candidate actions left open: 0; blocked by a dialog or prompt: 0.
- 3 candidate action(s) not tried because an explicit limit stopped the run.
- This summarizes what this run reached; it is not a measure of how much of the application exists.

## Limits of this result

- A finished run does not mean the whole application was explored: only the controls this explorer could reach and was allowed to use were tried.
- The run was stopped by: budget_actions (budget {'max_depth': None, 'max_actions': 3, 'max_states': None, 'max_seconds': None}). Eligible actions remain.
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
