# Combined live validation of Phases 5-7 on com.wdiodemoapp (2026-11-03). Phases 5, 6 and 7 stay IN_PROGRESS; nothing here is accepted or closed. Phase 8 not started.

Evidence: `live/` (every run directory under `live/runs/`, each `verify-run` ok except the two read-only `status` runs, which are not sealed). Environment: the host had rebooted (up 21 min at the start), same emulator image and fingerprint, same apps and install times, link intermittently lossy (see failed attempts).

## 1. Read-only collection compared with the raw device output
`platform` (`me-20261103T044308-5dde2b90`), `permissions` (`...044317` first, `...044550` after parser fixes, `...052150` final), `device-state` (`...044320` first, `...044558` after the fix, `...052153` final). Raw output is kept in each run's `device/raw/`.
Check: the 7 runtime-permission lines of the raw `dumpsys package` against the parsed rows: 0 mismatches. Concrete parser defects found by the raw output and fixed (focused tests P7-2, P7-3, P7-9):
- `pm list permissions -d -g` on this device lists the dangerous permissions under a pseudo group `android.permission-group.UNDEFINED`; it was reported as their group. Now the group is unknown, with an inventory limitation.
- `uiautomator dump /dev/stdout` printed only its message (no XML) on this device: the screen text was silently empty. Now captured with `exec-out ... /dev/tty`; and when no dump exists `visible_texts` is `null` (unknown), never an empty list.
- XML entities in visible texts were not decoded (`&#983093;`): decoded.
- app-op lines starting `Uid mode:` are uid-level: flagged; `ACCESS_MEDIA_LOCATION` is now a media category, not location.
Facts from the device: the 7 runtime permissions of the app are granted with no user decision recorded (flags `USER_SENSITIVE_*` only); app-ops reported only `COARSE_LOCATION: foreground` (uid mode), `LEGACY_STORAGE`, `READ_CLIPBOARD`: none for camera or fine location; no notification records; Android 10 has no notification permission; 4 requested `READ_MEDIA_*` permissions are unknown to this release.

## 2. Phases 5 and 6
- Runtime-led exploration: attempt 1 `me-20261103T044709-d498fbc7` FAILED after about a minute (connection reset; the link then showed 65% packet loss; I had started although the first of three pre-checks showed 20% loss; kept). Retry after three clean checks: `me-20261103T045003-1de7e58e`: `partial`, termination `completed`, 6 states, 42 actions, 26 skipped (23 safety policy, 3 text fields), scrolling area S0006 not fully scanned (`screen_changed`, the drawer). Report, coverage wording, evidence links and `verify-run` ok (202 files). Device logs were NOT collected: the SSH link dropped during the log step (the report says so); the same drop left the Appium cleanup and the lock release unverified, and the next session recovered with ME's own ownership-checked stale cleanup (nothing left running, forward not present).
- Agent-led session `me-20261103T051024-8e273eee`, genuinely Claude-led: 3 requests (open Swipe, back to Home, stop), 2 image-acknowledged decisions, `agent audit` ok, ended by `stop` (a following `agent end` found no session: the stop ended it), report `mode agent-led`, 500 matching device-log lines plus the crash buffer, integrity ok, all report links resolve. Defect found in its report: the coverage line said the eligible actions were exhausted while 11 candidates were still open; fixed (open candidates win), test added; a rebuilt report is in `live/rebuilt-agent-report`; the sealed original is kept as written.
- Corrected Phase 6 fields, live: `runtime.foreground` records the device's focused activity from any app (here the launcher), provider `grant_uri_permissions` true for `RNCWebViewFileProvider` and `FileSystemFileProvider`, `scope_notes` (4), no cross-check limitations; `correlate` on both runs: 1 of 3 declared activities observed (MainActivity in all states), two declared and not observed, plus the single-activity limitation. Declared is not observed and observed is not proven reachable.

## 3. Phase 7 scenarios (each dry-run reviewed first; recovery plan `device/recovery-plan.json` written before the first change)
| | Result | Restoration | Behavior observed |
|---|---|---|---|
| A matrix, CAMERA and ACCESS_FINE_LOCATION (`me-20261103T051448-0e24a1df`) | each revoked then granted, 23 checks ok | state, flags and app-op mode equal to the originals: complete | none: the app was not running when the matrix started (the agent session had stopped it), so the snapshots show only the launcher. The tool now records this; the matrix was not repeated |
| B background/foreground, first run (`...051535`) | ok | no settings changed | cold start, not a resume (app was not running): the tool now records the precondition |
| B repeat after that correction (`...051732`) | ok | no settings changed | observed: HOME put the launcher in front, the relaunch brought the app back, process 10427 kept |
| C rotation (`...051757`, repeat `...052006` after switching to `wm set-user-rotation`, found in `wm help`) | FAILED both times: the display never rotated and `user_rotation` read back 0 | exact originals restored and verified both times (accelerometer 1, user rotation 0, display 0) | none; cause unknown (not investigated further; no third attempt) |
| D network (`...052054`) | Wi-Fi disabled, mobile data was already off and stayed off, airplane mode untouched | Wi-Fi back on, data off, airplane 0: verified | none beyond the setting: the Home screen texts did not change; offline behavior of a feature not exercised |
Final state (read-only, after all scenarios): permissions inventory unchanged against the one before (state, decision, flags, app-op mode: `permissions-diff` none), settings and connectivity as originally found, app in the foreground. Restoration is attempted after success, failure or interruption and verified; it is not guaranteed under every crash or lost connection.

## 4. Behavior versus configuration, and gaps
- Changed successfully and restored: permission state (A), Wi-Fi (D), the HOME and launch transition (B).
- App behavior directly observed: only the background and resume in B (second run).
- Not exercised: camera, location and microphone functionality, offline behavior of any feature, form submission.
- Runtime permission prompt: none observed in the exploration or the agent session (`permission-prompts`: 0 and 0), and none operated. A permission matrix is not proof of UI grant and deny flows. No app-data reset was done or proposed.
- Unresolved: rotation (C) not achieved; matrix run without the app running; device logs missing for the exploration run (link drop); no prompt encountered.

## 5. App-side changes and boundaries
`status --backup` against the verified baseline: one difference, `files/profileInstalled` (runtime-written). Packages and install times unchanged (InjuredAndroid, fixture, helpers untouched). No install, uninstall, clear, restore, emulator restart, other-app interaction or host configuration change. An accidental `__pycache__` that my inline test commands created inside the skill scripts directory was removed; `engine_appium.py` unchanged.

## 6. Offline evidence on the final code
permissions suite 17, report 10, platform 9, lifecycle 23, skill 30 (re-run after the last changes); the full `--all` run of 185 tests predates these focused changes. Linter 0 violations, format audit 49/49.
