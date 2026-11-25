# CAMERA permission-flow test on com.wdiodemoapp (2026-11-05), one sequence, emulator-5554
Status: Phase 7 IN_PROGRESS. Run once; no repeats, no diagnosed failure. Evidence: `live/` (runs, raw outputs, SEQUENCE_RECOVERY_PLAN.json, policy-camera-switch.json).

## Sequence (host times; every step used its exact token)
| Time | Step | Result |
|---|---|---|
| 06:16:13 | baseline `permissions` | CAMERA granted, flags USER_SENSITIVE_WHEN_GRANTED/DENIED, decision granted_without_recorded_user_decision, no app-op record; camera service: no clients; app not running |
| 06:16:44 | `permission-set ... CAMERA revoke` (run me-20261105T061644-8faf83e1) | OS: denied, flags unchanged; recovery plan persisted first |
| 06:17 | `launch`, agent session 1 (policy with ONE scoped control exception) Home, Menu, Permissions (S0003) | no prompt on launch or on entering the screen |
| 06:17 | read the screen | camera switch `OFF` (checked=false); microphone, location, photos `ON`; OS: those three granted. The switch reflected the OS state at the time the screen was shown |
| 06:18 | tap 1 of 2 on `permission-switch-camera` (exception id camera-switch-trigger, 1 of 1 for the session) | system prompt "Allow wdiodemoapp to take pictures and record video?" (Allow, Deny); foreground = permission controller; the agent did not answer it; session stopped, audit clean |
| 06:19 | `permission-prompt-inspect`, then `permission-prompt --choice deny` (code read from the image) | Deny delivered; CAMERA denied; flags + USER_SET; app-op CAMERA mode ignore; dialog gone; app still on Permissions, camera switch OFF, same process |
| 06:20 | agent session 2, re-observed, tap 2 of 2 on the camera switch | the prompt appeared again, now also offering "Deny & don't ask again" (not chosen); session stopped, audit clean |
| 06:20 | inspect, then `permission-prompt --choice allow` | CAMERA granted; flags back to the original two (USER_SET not present); app-op mode back to none; the switch shows ON |
| 06:21 | final read-only inventory, diff, device-state, status | permissions-diff against the baseline: no changes (state, decision, flags, app-op mode) |

## Claims, separated
- OS permission changed: yes (revoke: granted to denied; Deny: stayed denied with USER_SET and app-op ignore; Allow: granted).
- App switch reflected the change: observed: OFF while CAMERA was denied, ON after the Allow; the other switches matched their granted permissions. This shows the switch value followed the OS state in these reads; a switch change without a prompt was not needed to show it.
- Prompt appeared and was answered: yes, twice, through the real prompt (the system log shows two GrantPermissionsActivity results for wdiodemoapp CAMERA: false at the Deny, true at the Allow; `live/post-camera-clock.txt`). The switch tap triggered the request.
- App behavior directly observed: it stayed on the Permissions screen; no sensor view, no crash; the switch followed the state. Nothing else was exercised.
- Sensor access: not observed in the available evidence: `cmd appops get ... CAMERA` shows no operation record, `dumpsys media.camera` shows no active client before or after. That is absence of evidence, not proof of no access; a granted permission does not show that the camera works. One camera-service event (device 0 removed and added at device time 17:01:13 = host 06:16:13) coincides with my own read-only preflight dump, before the revoke; unexplained, no wdiodemoapp client.

## Final differences and cleanup
- CAMERA state granted = original; flags equal the original (USER_SET, which the Deny added, was gone after the Allow: observed, not assumed); app-op mode none = original; no `permission-set grant` recovery was needed; never chosen: deny-dont-ask, clear flags, reset, reinstall, other permissions.
- App-side: the process was stopped by the revoke and restarted by my launch (pid 9741); the app is in front on the Permissions screen with the camera switch ON; data-file count 45 to 46 (an observation: not explained, contents not compared); app-op access times and the system's permission-request records differ by design.
- Sessions ended (audits clean), no pending prompt, no device lock held. All new runs verified against their integrity files except launch and status runs, which are not sealed.
- Tests: agent suite 32 passed (3 new: G28 scoped exception, G29 refusals, G30 policy), permissions 23, lifecycle 23, skill 30.

## Smallest separate plan: notification-permission validation with the existing Now in Android APK (NOT run; nothing created or changed)
Code evidence (see PHASE7_NIA_MAPPING.md): `ForYouScreenKt.NotificationPermissionEffect` returns below SDK 33 and otherwise requests POST_NOTIFICATIONS when the status is denied and no rationale is pending. Trigger expected: composing the For you screen (the start screen) on Android 13+; not yet observed.
1. Device: one new, separate AVD from the already-installed `android-34 google_apis x86_64` image (no download), booted headless beside the current emulator as its own serial (for example emulator-5556), stopped at the end. The current emulator is not touched. (Alternative needing your choice: the existing Pixel_7 AVD, whose stored state is unknown.)
2. App: `apk-info --from-installed` on emulator-5554 (read-only copy of the 36 MB APK, sha256 5a3ac7e9...03004), then `install --mode fresh` on the new serial only (exact install token for that package).
3. Run, all on the new serial, navigation only: launch NIA; `permission-prompt-inspect`; if the prompt "Allow ... to send you notifications?" is the single prompt of the app, answer Allow (token `permission-prompt:<serial>:com.google.samples.apps.nowinandroid.demo.debug:android.permission.POST_NOTIFICATIONS:allow`); `permission-set revoke` (its token); relaunch; inspect; answer Deny; relaunch once and observe whether the app asks again (expected not, because a rationale is pending). Never `deny-dont-ask`. Read permission state, flags and app-ops after each step.
4. Covers: the Android 13+ notification permission prompt, UI allow and deny flows, behavior with the permission unavailable and after granting (as far as the app exposes it), and the notification item of the Phase 7 scope. Does not cover: notification content or delivery (the demo posts notifications only when it syncs new news; `dumpsys notification` would be read but may stay empty), API 33 exactly (the image is API 34), rotation or connectivity (done), or any other permission.
5. Restoration: the new AVD is disposable; permission state can be returned with `permission-set`, flags cannot be cleared by ME, so the cleanup is the owner's deletion of that AVD (ME does not delete AVDs). The current emulator is unchanged.
6. Authorizations needed: create that one AVD (name and image); boot and stop it; the read-only APK copy; the install token on the new serial; launch/stop and navigation on NIA there; the two prompt tokens, the revoke token and the final grant token with the new serial; acceptance that the second emulator adds load to the unstable host (nothing else runs meanwhile).
