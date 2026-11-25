# Reports, integrity and output layout

Every `explore` and `agent` run ends by writing, inside its own `runs/<run-id>/` directory, a plain-language report and an integrity record. Nothing else is created outside that directory: development and test evidence is never part of application results.

## Files
- `report.md`: open this first. Application, device and Android version, start and end, screens found (links to the picture, state record and UI tree), actions tried, completed, failed and skipped, failures and retries, a coverage summary (open candidates, areas not fully scanned, the reason for each kind of skip), limits of the result, device logs, a short guide to the directory. Links in a report rebuilt with `--out` point to the evidence in the original run.
- `reports/report.json`: the same facts for tools (`me.report/1`).
- `integrity.json`: sha256 of every evidence file (`me.integrity/1`), written last. It detects accidental changes; it is not a signature.
- `logs/device-logcat.txt` and `logs/device-crash.txt`: bounded, read-only logcat of the app (lines naming the package or its process ids, plus FATAL and ANR lines) and the crash buffer, collected at the end of a run on a device. A missing file means the collection failed (see `logs/run.log`).

## Commands (all read-only on the run)
| Need | Command |
|---|---|
| Rebuild the report of any run (also interrupted, failed or older runs) from its files | `report --run RUN --out NEWDIR` (the output directory must be new and outside the run) |
| Check a run against its integrity record | `verify-run --run RUN` (exit 0 intact; 70 a file changed or is missing; 64 the run has no integrity record, so it cannot be verified) |

## Reading the result
- A report states what was recorded. A failed action, an action of unknown result, damaged files and open candidates are listed, not hidden. A finished run is never described as complete coverage of the application.
- The application version and components are not part of an exploration run; attach them with `platform` ([platform-intelligence.md](platform-intelligence.md)).
- Runs made before the report existed have no `report.md`; `report --out` rebuilds one from their evidence without touching them.
