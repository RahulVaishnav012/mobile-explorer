# Phase 7 closure package (2026-11-12)
Status: Phase 7 IN_PROGRESS. Presented for the owner's review; not COMPLETE without approval. Supersedes the table in `PHASE7_CLOSURE_REVIEW.md` (kept as history).

## 1. Launch verification (corrected)
A started app covered by its own permission prompt is no longer an ordinary launch failure. `launch` and `restart` report `launch_outcome`: `launched_foreground` (exit 0); `launched_prompt_pending` (exit 0; the process runs, the grant prompt in front was launched by the target, read from the prompt activity record's `launchedFromPackage`; the prompt is left unanswered); `unverified` (exit 1, `verification_failed`: unreadable foreground, an unrelated window, another package's prompt, a prompt whose requester or process cannot be read); `failed` (exit 70, `launch_failed`: `am start` error, or an unrelated window and no process). Files: `me_lifecycle.py` (`launch`, `_launch_classify`, `execute`), `me.py` (output field), `me_permissions.py` (the background-foreground scenario records the outcome), `reference/lifecycle.md`, `reference/permissions.md`.
Callers checked: `restart` (new-process check kept), the background-foreground scenario (check renamed, outcome recorded), `execute`/CLI exit mapping (ok 0, verification_failed 1, failed 70 as before; the prompt is never tapped: tests assert only `am_start` mutated).
Regression evidence (stored captures, no new live run): P7-25 (all outcomes), P7-26 (facts parsed on the real Android 10 CAMERA and Android 14 notification prompts, including the real Android 14 launch foreground string `com.google.android.permissioncontroller/com.android.permissioncontroller.permission.ui.GrantPermissionsActivity` with a running process), P7-27 (callers). Fixtures: `tests/phase7/fixtures/prompt-captures.json`, `state-dumps.txt`.
Defects the tests exposed and I fixed: `parse_grant_records` crashed on an empty `launchedFromPackage=` (now "unknown", never a package); the launch classifier used a module name that was not imported. Found while tracing the evidence: the recorded-prompt analysis kept `&amp;` in option text and gave the camera prompt no category (now decoded, "take pictures/record video" maps to camera, "send you notifications" to notifications; P7-28 on a real Android 10 capture). Corrected analysis of the real CAMERA runs: `overlay-trace/corrected/`.
Final-code checks (focused, once): permissions 28, lifecycle 23, agent 32, skill 30 passed (see the log entry IMP-084).

## 2. Overlay requirement: exact wording and trace
Roadmap, `setup/PHASE7_SCOPE.md` (original roadmap text): "device behavior (notifications and notification permission flows; camera, microphone, location, media when relevant; rotation; keyboard; background/foreground; network connectivity where practical; system dialogs and permission overlays)".
Tracker, `MOBILE_EXPLORER_PROGRESS.md` Phase 7 scope: "system dialogs/overlays".
Neither text names SYSTEM_ALERT_WINDOW, "draw over other apps" or special app access. Two different things:
| Meaning | Status |
|---|---|
| Android runtime permission dialogs (system windows) covering the app | Required by the wording as read here ("system dialogs and permission overlays": the system's permission windows that appear over an app). Resolved |
| Special access to draw over other apps (SYSTEM_ALERT_WINDOW) | Not named by the requirement; not tested; not claimed. The manifest of wdiodemoapp declares it and the inventory records the device's install-time grant record only; no screen of the apps seen uses an overlay, and its special-access app-op was not read. An optional test is offered below |
Trace: implementation `window kinds` (Phases 3-4, `other_package` / permission window with `permission_dialog`), `permission-prompts`, `permission-prompt-inspect`, `permission-prompt`, and the explorer's rule never to operate a permission dialog. Evidence: the agent runs of the CAMERA sequence recorded the dialog covering the app (window package com.google.android.permissioncontroller, `operated: false`, options Allow / Deny, and Deny & don't ask again on the second): `overlay-trace/corrected/`; the Android 14 notification dialog over Now in Android recorded with image, hierarchy and requester (`live/runs/me-20261106T010757-f56b6ad8`, `...011309-58ad43ee`). The earlier traceability row ("system dialogs and overlays: window kinds from Phases 3-4, listed by permission-prompts") is corrected accordingly in `setup/PHASE7_SCOPE.md`.
Optional focused test, only if you read "permission overlays" as special access: read-only record of wdiodemoapp's SYSTEM_ALERT_WINDOW app-op mode (`cmd appops get`), plus a check of its manifest and screens for any overlay feature; no grant, no change. It would document the state; it could not show overlay behavior unless the app has a feature that draws one, which none of the inspected screens shows.

## 3. Limitations, stated precisely
- Notification posting or delivery: not tested with this build and this test sequence (the permission was granted for a short time on the disposable device; 0 notification records were seen; no sync that could post news was run). Not claimed impossible. A grant does not show delivery.
- Sensor function: kept separate from permission validation. CAMERA permission state, switch and prompt were validated on wdiodemoapp; no capture was started and sensor access was "not observed in the available evidence" (no app-op record, no camera client; not proof of no access). "When relevant": camera is relevant to wdiodemoapp's Permissions screen and was covered representatively; microphone, location and media are not relevant to Now in Android and were not exercised on wdiodemoapp; no sensor is required on every target.
- File counts (observation, unexplained): Now in Android on the original emulator 44 (2026-11-04), 45 (before the 2026-11-05 launch), 44 (after); wdiodemoapp 45 then 46; Now in Android on the disposable device 41 before the reset, 1 right after it, 40 after the relaunch and Deny. The counts come from ME's data inventory of `/data/data` while the app ran or stopped; contents were not compared. Practical meaning: do not read a count change as data loss and do not claim storage is unchanged; a backup, restore or reset relies on its own verified inventory, as the reset did.
- Rotation read-back (observation, unexplained): on the portrait-locked wdiodemoapp `user_rotation` read 0 after `wm set-user-rotation lock 1` while the display stayed at 0; on Now in Android it read 1 and the display rotated to 90. The app's portrait declaration is consistent with the first result but was not proven to be the only cause. Practical meaning: ME refuses the rotation scenario when the foreground app fixes its orientation, and reports the rotation result as an app restriction, not as an emulator fault.
- Versions: Android 10 (CAMERA flow) and Android 14 (notification flow); no exact Android 13 run.
- UI observations in the Now in Android device-behavior tests are hierarchy text; the prompt operations also kept screenshots.

## 4. Requirement table
Status key: R = resolved; NA = not applicable to the targets; UL = untested limitation; B = actual blocker (none).
| Requirement | Implementation | Existing evidence | Status |
|---|---|---|---|
| Declared permissions | `platform`, `permissions --platform` | inventories of Now in Android, wdiodemoapp | R |
| Granted and denied states, with the decision source | `permissions` (flags, appops) | before/after inventories of every change | R |
| Runtime prompts | `permission-prompts`, `permission-prompt-inspect` | CAMERA prompt on Android 10 (twice); notification prompt on Android 14 (twice) | R |
| Changes during use | `permission-set`, `permissions-diff`, `permission-prompt` | CAMERA revoke, Deny, Allow with final diff = baseline; POST_NOTIFICATIONS Allow, revoke, reset, Deny | R |
| Permission-dependent screens or features | agent-led navigation, scoped control exception | wdiodemoapp switch followed the OS state (OFF while denied, ON after Allow); Now in Android has none: it only raises the request and shows no change | R (wdiodemoapp); NA (Now in Android) |
| First-run prompts | launch plus inspection | Now in Android raises the notification prompt on first launch (API 34); wdiodemoapp raises none on launch | R |
| Denial and grant flows | `permission-prompt` (exact token, image-code gate) | Deny and Allow for CAMERA; Allow and Deny for POST_NOTIFICATIONS; "Don't ask again" never chosen | R |
| Functionality after a decision | observation after each answer | switch state; Now in Android UI unchanged, same process, no crash | R (as far as the apps expose it) |
| Behavior when a permission is unavailable | observation after revoke or Deny | wdiodemoapp switch OFF; Now in Android no re-prompt after revoke and cold start, usable | R |
| Notification permission flows | prompt operation on API 34 | disposable AVD run, `PHASE7 RESULTS.md` | R (API 34) |
| Notification posting or delivery | none | not tested | UL |
| Camera (when relevant) | permission flow | wdiodemoapp CAMERA | R (permission validation); sensor function UL |
| Microphone, location, media (when relevant) | permission inventory and state; matrix state-only for location | not exercised through prompts; not relevant to Now in Android | NA (Now in Android); UL (wdiodemoapp prompts, representative scope) |
| Rotation | `device-behavior rotation` | Now in Android 90 degrees and restored; wdiodemoapp portrait lock | R |
| Keyboard | `device-state`, agent observation | Search opens the keyboard (shown, hidden after BACK) | R |
| Background and foreground | `device-behavior background-foreground`, launch outcomes | HOME then launch, same process, same UI | R |
| Network connectivity (where practical) | `device-behavior network` (Wi-Fi only) | offline banner, restored | R |
| System dialogs | window kinds, recorded prompts | system permission dialogs recorded and answered; in-app Settings dialog seen | R |
| Permission overlays, as runtime permission dialogs covering the app | as section 2 | section 2 | R |
| Special access to draw over other apps (SYSTEM_ALERT_WINDOW) | inventory records the install-time grant record only | not exercised | UL; not named by the requirement (optional test in section 2) |
| Safety: no automatic grants, exact authorization | tokens bound to device, package, permission, choice; image-code gate; scoped control exception; recovery plans | all live operations | R |
| Acceptance: representative states with reproducible evidence | the above | the above | Met |
| Validation: grant/deny matrix on a test app | `permission-matrix` (state), `permission-prompt` flows | matrix CAMERA and fine location (state only); prompt flows as above | Met |

## 5. Closure recommendation
Recommend approving Phase 7 as COMPLETE within its demonstrated scope with these stated qualifications: notification delivery, sensor function, SYSTEM_ALERT_WINDOW special access and microphone/location/media prompts untested; Android 10 and 14 only; the file-count and rotation read-back observations unexplained. Actual blocker: none. If you read "permission overlays" as special access to draw over other apps, say so and the one read-only test above is the remaining item.


## Erratum (2026-11-12, found while testing Phase 8)
Section 1 says an `unverified` launch exits 1. The project's failure code is 70 (`EXIT_FAILURE`), so `unverified` (status `verification_failed`) and `failed` (`launch_failed`) both exit 70; `launch_outcome` distinguishes them. The behavior and tests P7-25..P7-27 are unchanged (they assert the outcome and the record, not the number 1); `reference/lifecycle.md` is corrected. The original text above is kept as written.
