# Exploration report: com.example.app

Run `me-20261029T023742-6406b72e`. Result: **failed**.

## In short

- 0 screen(s) found; 0 action(s) tried, 0 completed, 0 failed; 0 skipped (reasons under Coverage).
- Mode: runtime-led depth-first search; engine: appium. Took 0 s.
- Coverage is partial: see the limits below.

## Facts

| | |
|---|---|
| Application | com.example.app, version not recorded (not recorded) |
| Launch activity | not recorded |
| Device | not recorded, Android not recorded (API not recorded), not recorded, device type not recorded |
| Started | 2026-10-29T02:37:42-0400 |
| Ended | 2026-10-29T02:37:42-0400 |
| Failures / retries | 0 failed action(s); 0 retry(ies) |
| Recovery | none recorded |

The application version is not part of this run's evidence (`platform` records it).

## Coverage

- Graph: not recorded.
- Scrolling areas scanned: not recorded; scroll gestures: not recorded; areas not fully scanned: none.
- Candidate actions left open: 0; blocked by a dialog or prompt: 0.
- This summarizes what this run reached; it is not a measure of how much of the application exists.

## Limits of this result

- A finished run does not mean the whole application was explored: only the controls this explorer could reach and was allowed to use were tried.
- The run did not finish normally (failed); everything recorded before it stopped is kept.
- No platform inventory is attached (package version, components); run `platform` to collect it.

## Errors

- runner_unavailable: execution host not reachable or command timed out (status ssh_disconnect) (errors/error-001.json)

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
- `actions/`: every action tried or skipped, scroll gestures
- `logs/`: run log, runner events, device logs (device-logcat.txt)
- `errors/`: failures and failure pictures
- `device/`: device identity and platform inventory when collected

## Check this report

Rebuild it from the evidence: `me.py report --run <this directory> --out <new directory>`. Check that nothing changed since the run ended: `me.py verify-run --run <this directory>` (compares every file with `integrity.json`; it detects accidental changes, it does not prove who made them).
