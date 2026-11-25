# Exploration report: com.example.sim

Run `me-20261029T023808-f3daf01b`. Result: **interrupted**, class `incomplete_stopped`.

## In short

- 3 screen(s) found; 3 action(s) tried, 2 completed, 0 failed, 1 with an unknown result; 0 skipped (reasons under Coverage).
- Mode: runtime-led depth-first search; engine: simulated. Took 1 s.
- Coverage is partial: see the limits below.

## Facts

| | |
|---|---|
| Application | com.example.sim, version not recorded (not recorded) |
| Launch activity | not recorded |
| Device | not recorded, Android not recorded (API not recorded), not recorded, device type not recorded |
| Started | 2026-10-29T02:38:08-0400 |
| Ended | 2026-10-29T02:38:09-0400 |
| Failures / retries | 0 failed action(s); 0 retry(ies) |
| Recovery | restores 0, back_presses 0, replays 0, app_exits 0, activations 0 |

The application version is not part of this run's evidence (`platform` records it).

## Screens found

| Screen | Reached from | Via action | Evidence | Some clickable labels |
|---|---|---|---|---|
| S0001 | start |  | [S0001.png](screenshots/S0001.png); [record](states/S0001.json), [tree](hierarchy/S0001.xml) | Alpha, Beta, Gamma |
| S0002 | S0001 | A0001 | [S0002.png](screenshots/S0002.png); [record](states/S0002.json), [tree](hierarchy/S0002.xml) | Alpha One, Alpha Two |
| S0003 | S0002 | A0002 | [S0003.png](screenshots/S0003.png); [record](states/S0003.json), [tree](hierarchy/S0003.xml) | Deep One |

## What the actions did

| Outcome | Count |
|---|---:|
| new_state | 2 |
| interrupted_unknown | 1 |

## Failed or unknown actions (kept as evidence)

- A0003 on S0003 "Deep One": interrupted_unknown at 2026-10-29T02:38:09-0400

## Coverage

- Graph: partial; eligible actions were left open.
- Scrolling areas scanned: 0; scroll gestures: 0; areas not fully scanned: none.
- Candidate actions left open: 6 (pending 5, unknown_delivery 1); blocked by a dialog or prompt: 0.
- This summarizes what this run reached; it is not a measure of how much of the application exists.

## Limits of this result

- A finished run does not mean the whole application was explored: only the controls this explorer could reach and was allowed to use were tried.
- The run did not finish normally (interrupted); everything recorded before it stopped is kept.
- 1 action(s) were sent but their result is unknown (the run was cut); they were not repeated.
- 6 candidate action(s) were left open: pending, unknown_delivery.
- No platform inventory is attached (package version, components); run `platform` to collect it.

## Errors

- interrupted: interrupted by signal (errors/error-001.json)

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
