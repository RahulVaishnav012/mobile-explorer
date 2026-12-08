# Proposal: a minimal separate long-press fixture (PROPOSAL ONLY, 2026-12-02; nothing built, nothing installed, AuthLab untouched)

## Why a fixture is needed (existing evidence checked, read-only)
- Raw hierarchies of the recorded Phase 4 and Phase 14 runs (263 files read, three apps) mark `long-clickable="true"` on EditText fields only (wdiodemoapp: Email, Password, Type something, Select an item, a typed field; AuthLab: Email, Password). On Android that is the default text-selection handler, not an application response.
- No recorded run ever performed a long-press, so no response of any control exists in the evidence, and editable fields are excluded from the runner's long-press surfaces by design (a long-press there would act on the clipboard and selection of fields that hold typed values).
- Now in Android: no long-clickable element in the samples read; its source behaviour was not inspected for long-press and is not assumed.
Conclusion: no suitable long-press target exists. Nothing in these apps can be validated without inventing a response.

## Proposed fixture: HoldLab (separate package, not AuthLab)
- Package `me.fixture.holdlab`, version 1.0 (1), minSdk 24, targetSdk 29 (same as AuthLab so the same tools apply), one launcher activity, one screen, no other app component.
- Permissions: none requested (0 `uses-permission`), no network code, no URL, not backup-enabled, no storage writes of any kind (no preferences, files or databases), so there is nothing stored to clean up.
- Screen (all labels fixed text, English):
  1. title "HoldLab";
  2. a Button "Hold me": a short tap shows the text "Tap detected: not a long press"; a long-press (platform long-press timeout, 500 ms default) shows the text "Long press detected" and opens a popup menu with two items "Option A" and "Option B"; choosing an item shows "Chosen: A" or "Chosen: B" (this lets a test prove that the runner chose nothing: "Chosen:" must stay absent);
  3. a Button "Plain": no long-press handler (a long-press on it must show no response, which tests the `none_observed` record);
  4. a status line starting "Status:" that is "Status: idle" at start.
  The state lives in memory only: relaunching the app returns it to the idle screen.
- Expected responses (the specification, which is what an assertion could cite as authority `specification`): long-press "Hold me" for at least 500 ms gives "Long press detected" and the menu items "Option A" and "Option B", and never "Chosen: A" or "Chosen: B" unless an item is tapped; tap gives "Tap detected: not a long press" and no menu; long-press "Plain" gives no change.
- Source: three small Java files plus the manifest, built exactly like AuthLab (`runs/dev/phase8-fixture-20261113/build.sh` pattern): aapt2 link, javac --release 8 against the API 29 android.jar, d8, zipalign, apksigner with its own throw-away debug key (generated for this fixture only, kept beside the build output, never reused for another app). A JVM model test of the response logic (no Android classes) is written first and run offline.
- Build steps (host only, no device): write source in a NEW directory `runs/dev/phase15-holdlab-<date>/source`, run the model test, build, inspect the manifest (`aapt2 dump xmltree`; expect no permissions), record the APK sha256. All outputs owner-only.
- Installation and removal (device, needs your separate approval and the existing lifecycle tokens): `install` with the APK (exact install token, new package so no other app is touched), `launch`/`stop`, and at the end `uninstall` of this package only (exact token). The tool's install dry run is shown first. Because the fixture stores nothing, cleanup is the uninstall (or leaving it installed, your choice); no reset, backup or restore is needed.
- Not covered: long-press on an editable field (excluded by design), a long-press that triggers a drag or a system gesture, a menu whose items are unknown (those would be observed only), touch-and-hold duration accuracy of the emulator (reported as delivered, not measured), other Android versions.
- Safety limits: one device (emulator-5556), no network, no permission operations, the Phase 15 run authorization with `long_press_gestures` only (the menu is never selected by the runner), the case approved by you.

## What I need from you
1. Approve building HoldLab offline (host only: source, model test, APK, manifest inspection, hash). Without that approval nothing is created.
2. Separately, before any device contact: approve its installation on emulator-5556 and the later uninstall, and approve the long-press cases built on it (they will be new plan cases or an owner-written approval with extra steps; I will not approve them).
