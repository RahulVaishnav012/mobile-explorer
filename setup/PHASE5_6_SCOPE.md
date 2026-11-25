# Phases 5 and 6: scope, traceability and implementation plan (authorized 2026-10-28, DEC-078)

Sources: the owner's original roadmap text (`/home/kali/.codex/attachments/09ba575a-76f6-46aa-b45a-742e603cf0b4/Pasted text.txt`, Phase 5 and Phase 6 sections), ADR-ME-018 (simple report and clear output layout), ADR-ME-005 (findings need evidence), the portability rule (ADR-ME-009). Status: implementation IN_PROGRESS; nothing here is validated or accepted until the owner reviews it. Phase 7 is not started.
Boundaries: no destructive lifecycle operation, permission change, installation, emulator change or external destination; every device command added is read-only (the installed APK copy to the run-owned host directory is the same read-only copy `apk-info --from-installed` already makes). Historical `runs/dev/` trees are never moved, deleted or rewritten.

## Phase 5 — Evidence + Basic Reporting
| Roadmap requirement | Exists today | Work | Test |
|---|---|---|---|
| Screenshots, hierarchies, state metadata, action logs, transition records, errors and recovery events | yes (`runs/<id>/states, captures, transitions, actions, errors`, recovery in `traversal.json`/`memory.json`) | none; report links them | existing suites |
| Device and package metadata | device props in `manifest.json`/`device/device.json`; package only as `target` | the report states what is recorded; package version comes from `device/platform.json` when a platform inventory exists (Phase 6) | report offline |
| Selected system/application logs | no | bounded read-only `logcat` capture at the end of an exploration (`logs/device-logcat.txt` filtered to the app, `logs/device-crash.txt`) | offline (fake runner) + live |
| Unique run id; stable state and action ids; timestamps; device and package; evidence paths | yes | none | existing |
| Hashes to detect accidental modification | no | `integrity.json` (sha256 of every evidence file) written last; `verify-run` re-checks | offline: tamper, missing file |
| Preserve failed actions as evidence | yes | report counts and lists them | offline |
| Basic report: identity, device and Android version, start/end, states, transitions attempted/completed, failures and retries, screenshots and state references, known limitations, coverage summary | no | `me_report.py`: `report.md` (plain language, start here) and `reports/report.json`, written automatically when a run ends (completed, partial, interrupted, failed) and by `report --run DIR --out DIR` from the evidence alone | offline: all run kinds incl. interrupted and corrupted files |
| Exit: a completed or interrupted run produces a report that reconstructs what the explorer did | no | as above; `report` works without any device | offline + live |
| ADR-ME-018: simple report, clear output layout, no development trees in ordinary runs | partly (dev evidence already under `runs/dev/`) | `report.md` has a plain "where things are" guide; test that an ordinary run creates only `runs/<run-id>/` | offline layout test |

## Phase 6 — Android Platform Intelligence
| Roadmap requirement | Work | Source recorded per item | Test |
|---|---|---|---|
| Package: name, versionName/Code, target and minimum SDK, installed metadata, install location | `platform` read-only command: `dumpsys package`, `pm path`, manifest of the installed APK | `device:dumpsys package`, `device:pm path`, `manifest:<apk sha256>` | parser tests on captured real output |
| Components: activities, services, receivers, providers, exported metadata, intent filters and entry points | manifest parsing (`aapt2 dump xmltree`) with explicit-or-implied exported and its basis; launcher entry points; resolver tables from `dumpsys package` as a second source | `manifest:`, `device:dumpsys package` | parser tests incl. exported rules by target SDK |
| Runtime context: Android release, SDK, model, ABI, emulator or physical, foreground activity, process and package state | props, `ro.kernel.qemu`/hardware, resumed activity, `pidof`, stopped flag | `device:getprop`, `device:dumpsys activity`, `device:pidof` | offline + live |
| Interpretation: connect platform metadata to observed screens; discrepancies between declared and observed behavior; preserve the source | `correlate` (offline): declared vs observed activities, launcher vs first screen, exported components never observed, observed activities not declared; engines that do not report an activity are stated as a limitation, not guessed | each row names both sources | offline + live on a wdiodemoapp run |
| Exit: inventory collected for a test app and correlated with its exploration | live: one `platform` run and one exploration with logs and report, correlated | | combined live validation |

## Plan
1. `me_platform.py` (parsers, correlation) and tests; `platform` and `correlate` commands. 2. `me_report.py` (index, verify, report) and tests; hook into `explore` and the agent end path; log capture. 3. References `platform-intelligence.md` and `reports.md`, SKILL.md routing rows, INDEX, evidence layout. 4. Focused offline suites registered in `tests/run_offline.py`; one combined live validation on `com.wdiodemoapp` (Appium): one capped exploration (logs, report, integrity), one `platform` collection, one correlation; historical runs get reports by `report --out` (read-only reuse). 5. Records: status IMPLEMENTED_NOT_VALIDATED until the live run, then validated; closure only on the owner's review.

## Implementation status (2026-10-28)
Implemented and validated as recorded in `runs/dev/phase5-6-20261028-batch/RESULTS_SUMMARY.md` (offline 172 tests; live platform, failed and capped explorations, correlation). Not validated: agent-led live sealing and device logs; a full-length exploration report on the new code. Acceptance and closure are the owner's.
