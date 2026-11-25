# Phase 7: requirement mapping and remaining acceptance gaps (2026-11-03, DRAFT: rotation diagnosis pending the host link)

Categories: LIVE = demonstrated live on com.wdiodemoapp; OFFLINE = demonstrated offline only (parsers, fake host, simulated run); N/A = not applicable to Android 10; UNSUPPORTED = unsupported by this target or environment; UNVERIFIED = no valid evidence yet. Three things are kept apart in every row: a permission-STATE change (shell grant or revoke), an actual UI grant/deny flow (a prompt answered through the UI), and FEATURE behavior (what the app does with or without the permission). App-op output that is empty or has no record is unknown, not proof of no access.

| Original Phase 7 requirement | Class | Evidence and what it does not show |
|---|---|---|
| Declared permissions | LIVE | manifest list via the platform inventory; 18 permissions requested on the device |
| Granted and denied where accessible | LIVE (state only) | 7 runtime permissions granted, no user decision recorded (flags); the device's record of decisions, not a UI flow |
| Permission changes during use | LIVE (state only) | matrix: state changed and restored; `permissions-diff` before and after: none; flags and app-op mode compared |
| Runtime permission prompts | OFFLINE for parsing, UNVERIFIED live | `permission-prompts` found 0 in two live runs and 1 in a simulated run; no real prompt was met, none operated |
| Permission-dependent screens or features | UNVERIFIED | the app's side menu has a Permissions item that the safety policy skipped by label (see section "Permission-dependent behavior" below) |
| First-run, denial and grant flows through the UI | UNVERIFIED (not implemented by design) | no UI flow was run; ME never operates a permission prompt |
| Functionality after a permission decision; behavior when unavailable | UNVERIFIED | the matrix ran while the app was stopped: it shows the state change and restore, no feature behavior |
| Notifications and the notification permission flow | N/A (permission) / LIVE (read) | Android 10 has no notification permission; the inventory reports 0 active notification records; no notification behavior exercised |
| Camera, microphone, location, media access when relevant | LIVE (declared and state) / UNVERIFIED (access) | declared and granted; no app-op access record for camera or fine location (unknown, not proof of no access); no collection was activated |
| Rotation and orientation changes | see the diagnosis | two attempts did not rotate the display; settings restored exactly |
| Keyboard behavior | LIVE (state snapshot) | `mInputShown=false` in every snapshot; no field was focused, so keyboard behavior under input is covered only by the Phase 3 and 4 evidence |
| Background/foreground transitions | LIVE | second B run: launcher then app, process kept (10427); first B run was a cold start |
| Network connectivity changes | LIVE (configuration only) | Wi-Fi off and restored; mobile data was off and stayed off; the app's Home screen texts did not change; offline behavior of any feature is untested |
| System dialogs and permission overlays | OFFLINE / earlier phases | window kinds from Phases 3 and 4; none met live in this validation |
| Safety and control | LIVE | exact tokens, dry-run review, recovery plan before the change, verified restore |

## Rotation: what the existing evidence already shows (diagnosis not finished: the host link was down)
- Not a verification defect, as far as the raw output shows: in both attempts (`me-20261103T051757-786b05b8`, `me-20261103T052006-86118738`) the raw snapshots (`device/raw/device_state_landscape-*.txt`, six polls over about 20 s) agree with each other: `accelerometer_rotation=0` (the lock took effect, so the commands ran and the settings write path works), `user_rotation=0` and `mCurrentRotation=ROTATION_0`. The settings value comes from `settings get` and the display rotation from `dumpsys window`: two independent reads, both unrotated.
- Not an unsupported command: `wm help` on this emulator lists `set-user-rotation [free|lock] [-d DISPLAY_ID] [rotation]`; the dump shows `mSupportAutoRotation=true` and `mLandscapeRotation=ROTATION_90`.
- Open between an app orientation restriction and an emulator or platform constraint: `diagnose.sh` (read-only: `dumpsys window policy` and `displays`, the activity's requested orientation, the app manifest's `screenOrientation`, rotation properties, sensor service) is prepared in `live/rotation-diagnosis/` and was queued behind the link-readiness check; it had not run when this was written. Until it does the cause is UNKNOWN, with a parser or verification defect unlikely.

## Permission-dependent behavior: what the existing evidence shows
- The side drawer of the app (state S0006 of the 2026-11-03 exploration) lists `side-menu-item-permissions` and `side-menu-item-data-management`. The safety policy skipped both by label (deny pattern `permission`, `\bdata\b`); `setup/policies/com.wdiodemoapp.json` documents the Permissions item as leading to permission request flows. No other screen of the six explored carries camera, location, microphone, scan or media wording; the manifest declares the permissions and a barcode-scanner activity, and the `Webview` tab is excluded because it loads web content over the network.
- Authorized now: a navigation-only visit to the Permissions item. Prepared, not run: an agent-led session with a development copy of the policy (`live/policy-permissions-nav.json`, the project policy untouched, only `permission` removed from the deny pattern) that opens the Menu drawer, taps that single item, reads the screen image and digest, operates nothing on it and returns. It waits for the link-readiness checks.
- The matrix is not repeated while the app is stopped. Proposed single focused scenario, to be approved only after the visit shows what the screen displays: with the app running and the Permissions screen reachable, revoke one permission (CAMERA), relaunch, navigate to the screen and read what it displays, grant, read again, restore and verify. That needs no new permission class (the matrix authorization already covers CAMERA and ACCESS_FINE_LOCATION) but needs your approval to combine it with navigation-only visits between the steps.

## Blocker record (2026-11-03)
The link-readiness monitor ran 50 consecutive checks over about 25 minutes and every one showed 100% packet loss to the execution host, so the preflight never passed. Therefore NOT run: the read-only rotation diagnosis (`live/rotation-diagnosis/diagnose.sh`) and the navigation-only visit to the Permissions item. `diagnosis-raw.txt` was never written. Nothing on the device was touched during this attempt. Both resume as soon as three consecutive clean checks pass.
