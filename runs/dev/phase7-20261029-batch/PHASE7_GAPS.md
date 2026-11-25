# Phase 7: requirement table, diagnosis and next actions (2026-11-04). Phase 7 stays IN_PROGRESS; nothing here is accepted. Phase 8 not started.
(The 2026-11-03 draft, written while the host was down, is kept as `PHASE7_GAPS.v1-draft-2026-11-03.md`.)

Readiness (read-only, `live/preflight-2026-11-04.txt`): host up 33 minutes (it had rebooted), three clean ping series, same emulator image, apps and install times unchanged, rotation and network settings at their original values, the app not running.

## 1. Rotation diagnosis (read-only; evidence in `live/rotation-diagnosis/`)
| Candidate | Finding |
|---|---|
| Parser or command-verification defect | NOT the cause. `settings get` and `dumpsys window` (two independent reads) agreed in both failed attempts; the new read with the app in front shows the same fields the parser reported. One real ME gap was found: the snapshot did not record the window manager's app orientation or user rotation mode, so the scenario could not tell "blocked by the app" from a fault. Fixed (below). |
| App orientation restriction | DEMONSTRATED as the reason the display did not rotate. The manifest declares `screenOrientation=1` (portrait) on `com.wdiodemoapp.MainActivity`, the only launcher activity; with the app in front the window manager reports `mCurrentAppOrientation=SCREEN_ORIENTATION_PORTRAIT`, app window `mOrientation=1`, `mUserRotationMode=USER_ROTATION_FREE`, `mFixedToUserRotation=false`, `mCurrentRotation=ROTATION_0`. A portrait-locked app keeps the display at rotation 0 whatever the user rotation is. |
| Emulator or platform constraint | Not shown. `wm help` lists `set-user-rotation`, the display reports `mSupportAutoRotation=true` and a landscape rotation, the emulator has accelerometer and orientation sensors. |
| Still unexplained | Why `user_rotation` read back 0 after `settings put system user_rotation 1` and after `wm set-user-rotation lock 1` while the app was in front (the lock itself took effect: `accelerometer_rotation` was 0). A platform reset of the user rotation under a portrait-locked app is a candidate; it is NOT demonstrated, and testing it needs another setting change. |
ME correction (focused tests P7-18, permissions suite 18 passed): `device-state` now records `app_requested_orientation`, `user_rotation_mode`, `window_user_rotation_degrees`, `fixed_to_user_rotation` (unknown when the device prints nothing); the rotation scenario now REFUSES before any change when the target app is in front with a fixed portrait or landscape orientation, and explains a non-rotating display with the recorded orientation.
Possible further experiment, NOT run, exact plan if you want the unexplained part tested: with the app stopped and the launcher in front (its orientation is `SCREEN_ORIENTATION_NOSENSOR`), run `device-behavior --scenario rotation` once (`wm set-user-rotation lock 1`). Impact: the launcher display turns to landscape for about 20 seconds; no app is involved. Restoration: `settings put system user_rotation 0` and `settings put system accelerometer_rotation 1`, verified by the settings and the display rotation (0). This would show whether the emulator rotates when no app locks it. It changes only the two rotation settings you already authorized for C; I will not run it without your go-ahead because the previous attempts failed.

## 2. The Permissions screen (navigation-only inspection, session `me-20261104T011448-f161fa03`)
Three navigation actions only (Menu tab, the side-menu Permissions item, Home), audit ok, sealed, nothing on the screen operated. Evidence: `live/runs/me-20261104T011448-f161fa03/` (state S0003 screenshot `screenshots/S0003.png`, hierarchy `hierarchy/S0003.xml`, view `views/V0004.jpg`). Permissions and settings were unchanged afterwards (all four runtime permissions still granted with the same flags).
What the screen exposes: a card titled Permissions with four switches, accessibility ids `permission-switch-camera`, `permission-switch-microphone`, `permission-switch-location`, `permission-switch-photos`, all `checked=true`, text ON. Whether a switch mirrors the operating system's permission or is only the app's own state is UNKNOWN: nothing read so far distinguishes them. All four are clickable and the safety policy denies them (class Switch). No runtime prompt appeared on entry.

## 3. Proposed smallest tests (not run; each needs the authorization named)
Test 1, behavior with a permission unavailable and after granting it (CAMERA only; the screen is read, no sensor is used):
1. Record the original state (read-only `permissions`), start an agent session, navigate to the Permissions screen, read the switches (baseline).
2. End the session; run `permission-set --permission android.permission.CAMERA --action revoke` (the app process stops).
3. Start a session (the app relaunches), navigate to the Permissions screen, read `permission-switch-camera` (`checked`, text) and the other three.
4. End the session; run `permission-set ... --action grant`; start a session, navigate, read again.
5. Verify the permission state, flags and app-ops equal the originals (the earlier matrix showed `pm` revoke and grant leave them equal), compare inventories.
Answers: whether the screen reflects the OS permission (behavior observed, not configuration). Data exposure: none (no camera use, no content read, no external destination). Needs from you: authorization for one `permission-set` revoke/grant pair on `android.permission.CAMERA` (token `permission-set:com.wdiodemoapp:android.permission.CAMERA:revoke` and `...:grant`) and for navigation-only visits to the Permissions screen at steps 1, 3 and 4. The earlier matrix authorization covered one run and was used.
Test 2, the runtime prompt and denial flow (only if Test 1 shows the switch reacts to the permission): with CAMERA revoked, tap `permission-switch-camera`; the app probably requests the permission, which would raise the system prompt; record it with `permission-prompts`, then answer it (Deny first, to see the denial flow; Allow later for the grant flow). Impact the owner must accept: answering a prompt through the UI sets permission flags (user set, and after repeated denials user fixed, which blocks later prompts) that ME cannot clear; the final flag difference would be reported as unrestorable, while the granted state can be restored with `pm grant`. No data reset is needed: a permission revoked with `pm revoke` has no user decision recorded, so a prompt can still appear. The switch tap may also open system settings instead; that would be recorded and not followed. Needs from you: explicit authorization to tap that one switch and to answer the prompt, with the flag side effect accepted. Not requested now.

## 4. Original Phase 7 requirements: status
| Requirement | Status | Evidence, cause or missing evidence, next action |
|---|---|---|
| Declared permissions | RESOLVED live | manifest list via the platform inventory; 18 requested on the device |
| Granted and denied where accessible | RESOLVED live (state only) | 7 runtime permissions granted, no decision recorded (flags); this is the device's record, not a UI flow |
| Permission changes during use | RESOLVED live (state only) | matrix: changed and restored; `permissions-diff` unchanged; flags and app-op mode compared |
| Runtime permission prompts | UNRESOLVED | none met live; parsing proven offline on a simulated run. Next: Test 2 (needs the authorization above) |
| Permission-dependent screens or features | PARTLY RESOLVED | the Permissions screen is identified and recorded (switches for camera, microphone, location, photo library); whether it reflects the OS state is unknown. Next: Test 1 |
| First-run, denial and grant flows through the UI | UNRESOLVED (open requirement) | no UI flow run; ME never operated a prompt. Next: Test 2 |
| Functionality after a permission decision; behavior when unavailable | UNRESOLVED (open requirement) | the matrix ran with the app stopped: configuration only. It stays open until Test 1 (or a demonstrated target limitation presented for your decision) |
| Notifications and the notification permission flow | NOT APPLICABLE to Android 10 (permission); read live | 0 active notification records; no notification behavior exercised |
| Camera, microphone, location, media access when relevant | RESOLVED live for declared and state; access UNVERIFIED | declared and granted; the device reported no app-op record for camera or fine location (unknown, not proof of no access); no collection was activated |
| Rotation and orientation | DIAGNOSED, not achieved | the app declares portrait; the display cannot rotate while it is in front. The `user_rotation` read-back is unexplained. Next: the optional launcher experiment above, or accept the app restriction |
| Keyboard behavior | RESOLVED live (state snapshot) | `mInputShown=false` in every snapshot; behavior under input rests on Phases 3 and 4 |
| Background/foreground | RESOLVED live | second B run: launcher then app, process 10427 kept |
| Network connectivity | RESOLVED live for the configuration and the Home screen only | Wi-Fi off and restored, mobile data was off and stayed off; offline feature behavior is untested |
| System dialogs and permission overlays | PARTLY: earlier phases | window kinds recorded in Phases 3 and 4; none met live in this validation |
| Safety and control | RESOLVED live | exact tokens, dry-run review, recovery plan before the change, verified restore, rotation refusal before any change |

Unsupported by this target or environment: none demonstrated yet; Test 1 or Test 2 would show whether the app's permission switches react to the OS permission.
