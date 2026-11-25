# Project test target (configuration, not part of the reusable skill)

Changed by the owner on 2026-11-04: **the Now in Android demo build is the single active test application.** It replaces `com.wdiodemoapp` as the default. No new tests run on wdiodemoapp, InjuredAndroid, the fixture or any other app unless the owner explicitly authorizes that target. This file and `setup/test-target.env` are project test configuration. The reusable skill (`mobile-explorer/`) takes the package as an argument and contains no target.

## Active target: discovered facts (read-only device queries, 2026-11-04; `runs/dev/phase7-nia-20261104/00-discovery/`)
| Item | Value |
|---|---|
| Matching installed packages | exactly one: `com.google.samples.apps.nowinandroid.demo.debug` (a search for nowin, samples and nia found no other candidate; the package is not the APK filename) |
| Version | 0.1.2 (versionCode 8), minSdk 24, targetSdk 36 (compileSdk 37) |
| Launcher activity | `com.google.samples.apps.nowinandroid.demo.debug/com.google.samples.apps.nowinandroid.MainActivity` (manifest class `com.google.samples.apps.nowinandroid.MainActivity`; resolved with `cmd package resolve-activity`) |
| uid / install time | 10156 / 2026-11-04 13:14:34 (device clock) |
| Signature | `5d391f78` (installed signing digest prefix) |
| Flags | DEBUGGABLE, HAS_CODE, ALLOW_CLEAR_USER_DATA, ALLOW_BACKUP |
| Requested permissions | INTERNET, ACCESS_NETWORK_STATE, POST_NOTIFICATIONS, WAKE_LOCK, RECEIVE_BOOT_COMPLETED, FOREGROUND_SERVICE, `com.google.android.finsky.permission.BIND_GET_INSTALL_REFERRER_SERVICE`, `<package>.DYNAMIC_RECEIVER_NOT_EXPORTED_PERMISSION`. Dangerous (runtime) permissions that exist on this device: none. POST_NOTIFICATIONS is an Android 13 (API 33) permission; the emulator is Android 10, which reports it not granted and has no notification runtime prompt. No camera, microphone, location or storage permission is requested |
| Orientation | no `screenOrientation` attribute on any activity (UNSPECIFIED); MainActivity declares `configChanges=uiMode` only; with the app in front the window manager reports `SCREEN_ORIENTATION_UNSPECIFIED` |
| Other entry points | `https` VIEW deep link for host `www.nowinandroid.apps.samples.google.com` (not exercised; external destination) |
| APK (on device) | sha256 `5a3ac7e9...03004`, 36032637 bytes (copied to a temporary host directory for manifest reading, then removed) |

## Secondary use (owner, 2026-11-05)
Now in Android stays the default. Another application may be used only for a Phase 7 requirement Now in Android cannot exercise, preferably one already installed (a download needs source, package, requested permissions and installation impact identified first). No general exploration or repeated validation batch across applications. Active use: read-only inventory and static analysis, then one CAMERA permission-flow sequence on 2026-11-05 (`runs/dev/phase7-wdio-switch-20261105/`); no further wdiodemoapp use is authorized.

## Disposable test device (owner, 2026-11-05/06)
AVD `me-notif-api34-20261106` (Android 14, API 34, created from the installed `android-34 google_apis x86_64` image) was used once for the Now in Android notification-permission validation (serial emulator-5556 while running). It is stopped; its files and evidence are kept; deletion needs the owner's decision. Nothing else is authorized on it.

## Scoped fixture exception for Phase 8 (owner, 2026-11-13)
Now in Android remains the default target. For Phase 8 authentication validation the owner authorized ONE local fixture: package `me.fixture.authlab` (AuthLab fixture 1.0 (1), no permissions, no network, synthetic account only inside it). Source, build, inspected manifest, checksum and expected states: `runs/dev/phase8-fixture-20261113/`. Policies: `setup/policies/me.fixture.authlab.*.json`. Built 2026-11-13 and INSTALLED on `emulator-5554` the same day (uid 10157), left installed. Authorized live actions on it: install, launch, stop, restart, navigation, synthetic field entry and the named local login, logout, registration, reset and workflow submissions. wdiodemoapp's login submission, real accounts, mail/SMS and external destinations stay unauthorized.

## Observed screens (agent-led, navigation only, session `me-20261104T071039-2f902613`)
For you (first-run onboarding "What are you interested in?": topic follow controls and a disabled Done), Settings dialog (theme and dark-mode radio buttons, Privacy policy, Licenses, Brand Guidelines, Feedback, OK), Saved (empty), Interests (topic list with Follow controls), Search (field with Recent searches; the keyboard opens automatically). No permission screen, prompt or notification setting was met. Nothing was followed, toggled, typed or submitted.

## Rules while this target is active
- The package above was discovered, not guessed; re-discover if the device or install changes.
- Existing live suites are not run against it automatically: their labels, expectations and deny filters belong to earlier targets. Pass the target explicitly; the project file uses `ME_PROJECT_TEST_*` names so existing suites (which read `ME_TARGET_PACKAGE`) are not redirected by accident. Target-specific policy: `setup/policies/com.google.samples.apps.nowinandroid.demo.debug.json`.
- No clear data, install, uninstall or reinstall of any app. Other installed apps stay untouched.
- Authorized on this target (2026-11-04): launch, stop, restart, screenshots, controlled scrolling and clearly identified navigation-only actions. Not covered: granting or revoking permissions, system permission dialogs, preference toggles (including following topics and theme settings), sensors, forms, external destinations, emulator settings. Earlier one-run authorizations (the wdiodemoapp CAMERA matrix and others) do not carry over.

## Previous target: com.wdiodemoapp (historical; evidence keeps its identity)
Owner-set default 2026-10-22 to 2026-11-04. 2.2.0 (21), minSdk 24, targetSdk 36, launcher `.MainActivity`, uid 10150, signature `51ed3f60`; requested location, camera, microphone, storage, media, biometric, SYSTEM_ALERT_WINDOW and network permissions. Its manifest sets `screenOrientation=1` (portrait). Discovery: `runs/dev/phase3-closure-20261022-wdio/00-discovery/discovery-readonly.txt`. Phase 7 evidence on it: `runs/dev/phase7-20261029-batch/`.

## Historical targets (evidence keeps its original target information)
| Target | Used by | Evidence |
|---|---|---|
| `b3nac.injuredandroid` (InjuredAndroid) | Phases 0-3 | `runs/phase0-*`, `runs/phase1-*`, `runs/dev/phase2-*`, `runs/dev/phase3-20261021-063550/`, `runs/dev/phase3-followup-20261021-084512/` |
| `me.fixture.statelab` (state-discovery fixture, installed, uninstall not authorized) | Phase 3 fixture validation | `runs/dev/phase3-fixture-20261022-023106/` |
