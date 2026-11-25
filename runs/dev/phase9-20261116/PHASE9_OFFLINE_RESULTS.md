# Phase 9 offline results (2026-11-16)

Development evidence (not application results). No device, no host and no network were used. Plan and traceability: `setup/PHASE9_SCOPE.md`.

## What was checked
- Suite `network` (tests/phase9): 12 tests passed. Mutation checks: 4 of 4 caught (query values kept, `high` confidence, other uid counted, overlapping windows not ambiguous).
- All 15 offline suites run after the change: 239 passed in 13 suites on the first run; the two failures were guards that my change had to satisfy (skill script and reference lists; SKILL.md length limit 100 lines, kept at 100 without raising the limit). After the fix: skill 30, agent 33, network 12 passed; the other suites were not affected by those edits.
- The collector script (`NETWORK_SCRIPT`) passes `bash -n` and a test with a fake host shows it uses no root, setting, proxy, `adb reverse`, tcpdump or mutating command, is never retried and needs no device lock. It has not run on a device.

## Existing evidence analysed (`existing-evidence/`)
The bounded logcat of four Phase 8 Now in Android runs parsed into records (`network build --logcat ... --year 2026`; all `network validate` clean; query values of the logged image URLs are not kept).
| Run | Events | Kinds | Destinations (all port 443) |
|---|---|---|---|
| me-20261116T021722-162bdd51 | 18 | 3 connect failures, 15 HTTP failures | firebasestorage.googleapis.com, i.ytimg.com, firebase-settings.crashlytics.com, firebaselogging-pa.googleapis.com |
| me-20261116T022123-dd953aa0 | 21 | 3, 18 | the four above plus blogger.googleusercontent.com |
| me-20261116T022257-94379497 | 22 | 3, 19 | the five |
| me-20261116T022858-13794723 | 34 | 4, 29, plus 1 request whose outcome was not logged | the five |

Observed (source: app and OkHttp log lines): GET requests with host and path; every attempt ended in `ConnectException` ("Failed to connect to host/IPv6 address:443"); the same destinations recur (for example `firebaselogging-pa.googleapis.com` about every 90 s; image hosts again after each screen with images). No status code was ever observed because no request got a response.
Inferred, not established: that the failures come from the emulator having no usable route (the logs name only the connection error); that the periodic logging requests are background traffic (timing only).
Not possible from this evidence: linking an event to a UI action. The log has the device clock only; no paired host and device reading exists for those sessions, and one app process spans several runs (a log can hold events of earlier runs). `network correlate` on these records returns every event as `time_unaligned`, which is the correct answer.

## What this changes in the plan
The default target does attempt network requests (image loads and telemetry), so a live observation of it is meaningful (L1), but all recorded requests fail and none shows a status code. Validating "known action, matching event with method and status" needs a controlled endpoint (L2). Both need authorization before they run.
