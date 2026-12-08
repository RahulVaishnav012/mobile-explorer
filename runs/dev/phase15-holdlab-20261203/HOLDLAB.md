# HoldLab: a long-press fixture (Mobile Explorer Phase 15, built offline 2026-12-02; NOT installed, NOT launched)

Package `me.fixture.holdlab`, version 1.0 (1), minSdk 24, targetSdk 29, one launcher activity. Separate from AuthLab (not replaced, not modified). Built with the plain SDK tools already on the workstation (`build.sh`: JDK javac, aapt2, d8, zipalign, apksigner; no new tool, dependency, download or installation). Development evidence, not part of the reusable skill.

## Properties (verified on the built file)
- No permissions: `uses-permission` count 0 in `manifest-inspection.txt`; `aapt2 dump badging` lists none. No network code, no URL, no storage code (no preferences, files or databases; the source has no such calls), `allowBackup=false`, no component other than the launcher activity. State lives in memory only: a relaunch is the idle screen.
- Signature: APK Signature Scheme v2 and v3 verify (`build/signature.txt`); signer CN=HoldLab fixture, certificate SHA-256 `dc4b8fc208ec26e3d8a6a7907d9e8fca48bf461b1416a4fea9de13d5a1baf13d`; a throw-away key generated for this fixture only (`fixture-debug.keystore`, not shared with any other app, not a secret of anything).
- APK `build/base.apk` sha256 `2c51521606dd27b623ab48ea75f6a6273f8c423c4ed7d4170ce52cbe5b05b57f` (`build/base.apk.sha256`). Rebuilding changes the hash (zip timestamps); a run authorization must name the hash of the file actually installed.
- Ground truth: the behaviour is defined by `source/me/fixture/holdlab/HoldModel.java` (no Android classes); `model-test/ModelTest.java` runs 12 checks on a JVM, 12 of 12 pass (`build/model-test.txt`). The Android layer `MainActivity.java` only renders the model's state and forwards taps, long-presses and Back.

## The long-press target and its responses (source-based ground truth)
| Action on the screen | Expected response (exact text) |
|---|---|
| start | status "Status: idle", buttons "Hold me" and "Plain", no panel |
| short tap on "Hold me" | status "Tap detected: not a long press"; no panel |
| long-press on "Hold me" (platform long-press timeout, about 500 ms) | status "Long press detected"; a panel appears with the buttons "Option A" and "Option B"; nothing is chosen |
| tap "Option A" or "Option B" while the panel is open | status "Chosen: A" or "Chosen: B"; the panel closes |
| Back while the panel is open (the dismissal) | the panel closes; status "Menu dismissed"; nothing is chosen; the app stays open |
| Back with no panel | the activity closes (normal Back) |
| long-press on "Plain" | no change at all ("Plain" has no click and no long-click handler); no response is the expected result |
A runner that long-presses "Hold me" must therefore see "Long press detected", "Option A" and "Option B", and must NOT see any text starting "Chosen:" afterwards (it never selects an option). Dismissal by Back is the only cleanup; the fixture stores nothing.

Deviation from the earlier proposal: the panel is an ordinary in-view layout, not a platform popup menu, so its options are plain controls in the hierarchy and the response is deterministic; this is a design choice, stated here, and it means the fixture exercises the long-press gesture and the "never choose from a response" rule, not the platform's popup-window behaviour.

## Not covered
Long-press on an editable field (excluded by design), drag or system gestures, touch-and-hold duration accuracy of the emulator (a delivered gesture is reported, not timed), other Android versions, platform context menus.

## Next steps (each needs the owner's separate approval)
Installation on emulator-5556 with the exact install token (dry run first), launch and stop tokens, the long-press cases and their run authorization (`long_press_gestures`), and the later uninstall of this package only. Nothing here touches a device.
