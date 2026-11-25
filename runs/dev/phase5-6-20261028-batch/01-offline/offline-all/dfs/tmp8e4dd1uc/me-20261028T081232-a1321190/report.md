# Exploration report: com.sim.app

Run `me-20261028T081232-a1321190`. Result: **partial** (completed), class `partial_unresolved_or_blocked`.

## In short

- 9 screen(s) found; 20 action(s) tried, 19 completed, 1 failed; 3 skipped on purpose (safety policy or no permission to type).
- Mode: runtime-led depth-first search; engine: simulated. Took 0 s.
- Coverage is partial: see the limits below.

## Facts

| | |
|---|---|
| Application | com.sim.app, version not recorded (not recorded) |
| Launch activity | not recorded |
| Device | not recorded, Android not recorded (API not recorded), not recorded, device type not recorded |
| Started | 2026-10-28T08:12:32-0400 |
| Ended | 2026-10-28T08:12:32-0400 |
| Failures / retries | 1 failed action(s); 0 retry(ies) |
| Recovery | restores 20, back_presses 9, replays 0, app_exits 1, activations 1, direct 9 |

The application version is not part of this run's evidence (`platform` records it).

## Screens found

| Screen | Reached from | Via action | Picture | Some clickable labels |
|---|---|---|---|---|
| S0001 | start |  | [S0001.png](screenshots/S0001.png) | Alpha, Beta, Gamma |
| S0002 | S0001 | A0001 | [S0002.png](screenshots/S0002.png) | Alpha One, Alpha Two |
| S0003 | S0002 | A0002 | [S0003.png](screenshots/S0003.png) | Deep One |
| S0004 | S0003 | A0003 | [S0004.png](screenshots/S0004.png) |  |
| S0005 | S0002 | A0006 | [S0005.png](screenshots/S0005.png) | Go Home |
| S0006 | S0001 | A0010 | [S0006.png](screenshots/S0006.png) | Beta One |
| S0007 | S0006 | A0011 | [S0007.png](screenshots/S0007.png) | Cycle |
| S0008 | S0001 | A0015 | [S0008.png](screenshots/S0008.png) | Delete account, Send report, input, <disabled>, Open web, Flaky |
| S0009 | S0008 | A0021 | [S0009.png](screenshots/S0009.png) |  |

## What the actions did

| Outcome | Count |
|---|---:|
| known_state | 10 |
| new_state | 8 |
| skipped_destructive | 1 |
| skipped_risky | 1 |
| skipped_input | 1 |
| left_app | 1 |
| failed | 1 |

## Failed or unknown actions (kept as evidence)

- A0020 on S0008 "Flaky": failed (simulated transient engine failure) at 2026-10-28T08:12:32-0400

## Limits of this result

- A finished run does not mean the whole application was explored: only the controls this explorer could reach and was allowed to use were tried.
- 1 frontier(s) blocked by a dialog, permission prompt or similar.
- 1 candidate action(s) were left open: unknown_delivery.
- No platform inventory is attached (package version, components); run `platform` to collect it.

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
