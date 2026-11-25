# Phase 7 on the Now in Android demo build (2026-11-04)
Status: Phase 7 IN_PROGRESS. Target: com.google.samples.apps.nowinandroid.demo.debug 0.1.2 (8). Nothing below was changed on the device except launching the app and navigating (session me-20261104T071039-2f902613: audit ok, 80 files verified, no incidents; permissions-diff before/after: unchanged; rotation/network settings unchanged).

## Evidence
- 00-discovery/: packages.txt, dumpsys-package.txt, resolve-launcher.txt, manifest-xmltree.txt (aapt2 on the host copy), apk.sha256 (first copy attempt over the lossy link was stopped and discarded).
- live/: status-1, platform, permissions-0/1, device-state-0/1, launch-1, agent-* , runs/.

## Gap mapping
| Phase 7 gap | Can this app exercise it? | Cause of any limit | Smallest next step |
|---|---|---|---|
| Rotation | Yes (no orientation restriction in the manifest; window manager reports UNSPECIFIED with the app in front) | none known; the unexplained user_rotation read-back (0 after set) may recur and would be an emulator/settings question | `device-behavior rotation` with the app in front: `wm set-user-rotation lock 1` then restore; token `device-behavior:rotation:<pkg>` |
| Keyboard | Yes, already seen: Search opens the keyboard automatically (S0005 shown, S0007 hidden after BACK) | none | none |
| Permission-dependent UI | No | App limit: requests no dangerous permission and has no permission screen | none; record as not exercisable |
| Runtime prompts, UI grant/deny, behavior when a permission is unavailable | No | Android 10 limit: POST_NOTIFICATIONS (API 33) is not a runtime permission here, so no prompt and `pm grant` would be refused; app limit: nothing else is runtime-gated | needs an Android 13+ device (emulator change, not authorized) or another target (not authorized) |
| Connectivity behavior | Partly: the app has INTERNET; whether its screens differ offline is unknown (Interests loaded with data; its source is not established) | possibly ME/app: demo build may be offline-capable, making a test uninformative | `device-behavior network` (Wi-Fi off, mobile data already off, airplane untouched) with the app in front, then restore; token `device-behavior:network:<pkg>` |
| Background/foreground | Yes, already validated on the earlier target; repeatable here | none | HOME then launch needs its own authorization (HOME is not in the granted list) |
| Notification permission/prompt | No | Android 10 limit | none |

Not exercisable on this target: runtime permission prompts, UI grant/deny, permission-dependent UI, behavior with a permission revoked, camera/microphone/location/media access.
Correction: the earlier optional "launcher in front" rotation experiment would likely have been inconclusive: the Nexus launcher reports SCREEN_ORIENTATION_NOSENSOR (device-state-0). It is withdrawn.
Startup blocker: none for navigation. The For you feed stays at first-run onboarding because following a topic is a preference change (not authorized); Done stays disabled.

---
# Update 2026-11-05: authorized focused live tests and permission-path analysis

## Live tests (one attempt each, exact tokens `device-behavior:<scenario>:<package>`)
Preflight: three clean ping series; settings re-read before every change: accelerometer_rotation=1, user_rotation=0, wifi_on=1, mobile_data=0, airplane_mode_on=0, display rotation 0, app in front, pid 5835 (the app process had ended since 2026-11-04; my authorized `launch` was a cold start). Dry runs first (`live/dryrun-*.json`). Recovery plan persisted before each change (`<run>/device/recovery-plan.json`).

ME correction made first: the `network` scenario also issued `svc data disable` even when mobile data was already off. Under the owner's Wi-Fi-only scope that was a defect. It now changes Wi-Fi only; mobile data and airplane mode are recorded and verified unchanged. New assertions in test P7-15 (data originally on stays on, no data command issued); permissions 18, lifecycle 23, skill 30 passed.

| Scenario | Run | Configuration change | Observed UI behavior (visible text from one UI dump, no screenshot) | Restoration (verified) |
|---|---|---|---|---|
| background-foreground | me-20261105T013605-b54f2231 | none (HOME key, then launch) | HOME: launcher screen. After launch: same For you onboarding text as before; same pid 5835 kept; transition tested = resume of a running app | no settings involved; app in front |
| network | me-20261105T013637-f36af9f2 | `svc wifi disable` only | the banner "You aren't connected to the internet" appeared; the rest of the screen unchanged; app kept running | wifi_on, mobile_data, airplane, rotation settings equal the originals; the banner was still shown in the immediate post-restore dump and gone in a read-only check about a minute later (final-device-state) |
| rotation | me-20261105T013702-c9a584b9 | `wm set-user-rotation lock 1` | display rotated to 90 (current_rotation_degrees 90, user_rotation 1, auto 0); the layout reflowed (onboarding list showed other topics, Done not in the dump); same pid | accelerometer_rotation=1, user_rotation=0, display rotation 0, mode FREE (verified in the run and in a later read-only check) |

Rotation succeeded on the first attempt, so no failed-attempt raw output exists beyond the recorded `device/raw/device_state_*` files. The earlier non-rotation on the other target is consistent with its portrait declaration; it is not proven to be the only cause. Final read-only state (live/final-device-state.json): settings original, app in front, permission inventory unchanged against the 2026-11-04 baseline (permissions-diff), data-file count 44 (45 in the pre-launch status): no claim that app storage is unchanged. The app itself wrote its own data while running; contents were not compared.

## POST_NOTIFICATIONS path in this exact build (static, no device change; `00-discovery/dex-analysis-1..3.txt`, APK sha256 5a3ac7e9...03004)
| Question | Evidence | Status |
|---|---|---|
| Permission declared | manifest `uses-permission android.permission.POST_NOTIFICATIONS` | yes |
| Request logic present | `ForYouScreenKt.NotificationPermissionEffect`: returns when `Build.VERSION.SDK_INT < 33`; otherwise `rememberPermissionState("android.permission.POST_NOTIFICATIONS")` (accompanist) and a `LaunchedEffect` that calls `launchPermissionRequest()` when the status is Denied and `shouldShowRationale` is false; also `SystemTrayNotifier.postNewsNotifications` checks the permission before posting | yes (bytecode) |
| Trigger identified | `ForYouScreenKt.ForYouScreen` calls `NotificationPermissionEffect`; ForYou is the start screen. Not resolved statically: whether an enclosing branch inside ForYouScreen guards that call; the effect also does nothing in inspection (preview) mode | partly: composing the For you screen on SDK 33+ with the permission not granted and no rationale pending |
| Runtime behavior verified | never run on Android 13+; on Android 10 the SDK check returns early (consistent with no prompt seen, which proves nothing about 13+) | no |

Consequence: the existence of a reachable request is supported by code evidence but not demonstrated; a prompt on Android 13+ is expected, not verified. Wording correction: Android 10 supports runtime permissions; this target has no applicable runtime-dangerous permission there (POST_NOTIFICATIONS is not a runtime permission before API 33).

## Same-app Android 13+ validation proposal (nothing created or changed)
- Image: already installed on the host (read-only listing): `android-34 google_apis x86_64` (used by an existing AVD named Pixel_7) and `android-36 google_apis_playstore x86_64` (no AVD). No download is needed. Host: 8 CPUs, ~9 GB available memory, 342 GB disk free; the current emulator keeps running.
- Setup actions needing authorization: (1) create one new, separate AVD from the installed API 34 image (or authorize use of the existing Pixel_7 AVD, which may carry its own state and apps); (2) boot it as a second emulator beside the current one (own serial, e.g. emulator-5556), only ME-owned test use; (3) install this same APK (single base APK, sha256 above) on that new device only; ME `install` needs its exact token for that serial. Copy of the APK comes from the current emulator (read-only pull to host).
- Trigger: first launch of the app, which composes For you; expected system dialog "Allow Now in Android to send you notifications?" with Allow / Don't allow.
- ME gap: ME records prompts but never answers them, and agent-led mode refuses system dialogs. Answering needs either a new, offline-tested ME operation with its own exact token (e.g. `permission-prompt:<package>:<permission>:<allow|deny>`) or an explicitly authorized manual input. Not implemented, not requested yet.
- Scenarios: S1 record the prompt only (screenshot, hierarchy, flags) with no answer; S2 Don't allow: expect no re-prompt on the next launch (the app asks only when no rationale is pending) and no crash, flags USER_SET; S3 after S2, grant with the existing `permission-set` op and observe; S4 optionally Allow in a fresh state. Flag limits: UI answers set USER_SET/USER_FIXED flags that ME cannot clear; `pm revoke` restores the state but not the flags; the only full reset is wiping the new device's data, which is acceptable for a disposable AVD and not applicable to the current emulator.
- Would cover: runtime prompt, UI grant/deny flow, behavior with the permission unavailable and after granting (as far as the app exposes it: absence of re-prompt, crash-free, notification posting only if the app posts news), and the Phase 7 notification-permission item. Would not cover: permission-dependent screens (none seen), camera/microphone/location/media access (not requested), connectivity or rotation (already done on the current emulator), and cross-version claims beyond API 34.

## Note 2026-11-05 (owner clarification)
The UI observations in the live-test table come from hierarchy text (one `uiautomator dump` per snapshot); no screenshots were captured and none are claimed. The data-file counts (44, 45, 44) are an unexplained observation: not proof of data loss, not proof that storage is unchanged.
