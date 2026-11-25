# Phase 7 closure review (2026-11-06): requirement table against the original roadmap
Status: IN_PROGRESS, presented for the owner's closure review. Not COMPLETE without approval. Roadmap text: setup/PHASE7_SCOPE.md. Acceptance: "representative permission and device-dependent states documented with reproducible evidence"; validation: "grant/deny matrix on a test app".

| Roadmap requirement | Status | Evidence (target, Android version) |
|---|---|---|
| Permission inventory: declared | Resolved | platform and permissions inventories: Now in Android (API 29, 34), wdiodemoapp (API 29) |
| Granted and denied states | Resolved | inventories with state, decision source, flags, app-ops; before/after every change |
| Runtime prompts | Resolved | wdiodemoapp CAMERA prompt (Android 10), raised by its switch twice; Now in Android POST_NOTIFICATIONS prompt (Android 14), first launch and after a reset |
| Changes during use | Resolved | CAMERA revoke, prompt Deny and Allow with the app's switch following; POST_NOTIFICATIONS Allow, revoke, reset, Deny; every change diffed |
| Permission-dependent screens or features | Resolved for what exists | wdiodemoapp Permissions screen: the switches follow the OS state (OFF while CAMERA denied, ON after Allow). Now in Android: no permission-dependent screen exists (target non-applicability); its For you screen only raises the request and shows no change |
| First-run prompts | Resolved | Now in Android raises the notification prompt on first launch (API 34); wdiodemoapp raises none on launch (the switch triggers it) |
| Denial and grant flows | Resolved | CAMERA: Deny then Allow; POST_NOTIFICATIONS: Allow once, Deny once; "Don't ask again" never chosen |
| Functionality after a decision | Resolved, as far as the apps expose it | wdiodemoapp: switch state; Now in Android: unchanged UI, no crash. Nothing else changes visibly |
| Behavior when a permission is unavailable | Resolved | wdiodemoapp: switch OFF, app usable; Now in Android: no re-prompt after revoke and cold start, app usable |
| Notification permission flows | Resolved (permission flow, API 34) | see above. Version note: API 34, not exactly API 33 |
| Notification posting or delivery | Not tested (technical constraint) | the demo posts only on a sync that finds new news; 0 notification records; a grant does not show delivery |
| Camera, microphone, location, media "when relevant" | Representative only | wdiodemoapp CAMERA flow (permission validation only; no capture, sensor access not observed, not proof of none). Microphone, location, media not exercised (owner: no automatic expansion); not present in Now in Android (target non-applicability) |
| Rotation | Resolved | Now in Android, 90 degrees and restored (wdiodemoapp is portrait-locked: app restriction) |
| Keyboard | Resolved | Now in Android Search opens the keyboard (shown, hidden after BACK) |
| Background / foreground | Resolved | Now in Android HOME then launch: same process, same UI |
| Network connectivity | Resolved for Wi-Fi off | Now in Android shows the offline banner; restored; mobile data and airplane mode untouched |
| System dialogs | Resolved | system permission dialogs recorded and answered; app dialogs seen (Settings) |
| Permission overlays (SYSTEM_ALERT_WINDOW) | Not exercised | wdiodemoapp requests it; no screen uses it; no overlay was triggered or tested. Genuinely unmet unless you accept it as out of representative scope |
| Safety: no automatic grants; exact authorization | Met | exploration cannot answer a dialog; every mutation used an exact token; scoped control exception bound to device, package, screen and control |

## Technical constraints and qualifications to state at closure
- Android 10 (wdiodemoapp) and Android 14 (Now in Android notification): two OS versions; no Android 13 (API 33) exact run.
- UI observations in the Now in Android device-behavior tests come from hierarchy text; the prompt operations have screenshots.
- Unexplained observations: wdiodemoapp and Now in Android data-file counts changed by one (not a loss claim); the earlier `user_rotation` read-back of 0 on the portrait-locked app.
- ME defects found and fixed during validation: rotation guard (portrait lock), network scenario touched mobile data, Android 14 state parsing; all with focused tests.
- One authorized app-data reset, on the disposable AVD only; the AVD `me-notif-api34-20261106` (stopped) and all evidence are kept.

## Decision requested
Close Phase 7 with these qualifications (overlay permission not exercised, microphone/location/media representative only, notification delivery untested, API 34 instead of 33), or name the item you want exercised first. No Phase 8 work has started.
