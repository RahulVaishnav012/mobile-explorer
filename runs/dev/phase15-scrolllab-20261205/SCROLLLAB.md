# ScrollLab: a scroll fixture (Mobile Explorer Phase 15, built offline 2026-12-02; NOT installed, NOT launched, NOT interacted with)

Package `me.fixture.scrolllab`, version 1.0 (1), minSdk 24, targetSdk 29, one launcher activity. Separate from AuthLab and HoldLab (neither touched). Built with the tools already on the workstation (`build.sh`: JDK javac, aapt2, d8, zipalign, apksigner; nothing installed, nothing downloaded). Development evidence, not part of the reusable skill; no selector, expected value or policy of this fixture is in ME code.

## Verified properties (on the built file)
- No permissions (`uses-permission` count 0), no network code, no storage code (source scan: none), `allowBackup=false`, no component besides the launcher activity. Everything is in memory; a relaunch shows the menu.
- Signature: APK Signature Scheme v2 and v3 verify; signer CN=ScrollLab fixture, certificate SHA-256 `15a87945bf37581b40490cfdb8ece772b7e6e95b4aa3dc4d8200c4ca46bf7940` (a throw-away key generated for this fixture only).
- APK `build/base.apk` sha256 `da29a7c1671090500a14f9b4da866c07a81a1b27bd454e4ad1fc1751ad09f82b`. Rebuilding changes the hash.
- Ground truth: `ScrollModel.java` (no Android classes) with 10 JVM model checks, 10 of 10 pass (`build/model-test.txt`): forty rows, unique labels, numbered in order, the last row says "end", the known target is "Row 020", labels sort in numeric order, no label is a prefix of another (exact and substring matching agree), out-of-range rows are refused. The Android layer only renders the model; it compiled against the API 29 android.jar but was not run (no device contact).

## Behaviour (source-based expectations)
- Menu: "ScrollLab", "Choose a list", buttons "ScrollView list" and "ListView list".
- "ScrollView list": title "ScrollView list" and a plain `ScrollView` (description `scrollview-list`) holding forty fixed-height rows (160 dp, centred text) "Row 001" ... "Row 039" and "Row 040 - end".
- "ListView list": title "ListView list" and a plain `ListView` (description `listview-list`), a virtualised list, with the same forty row texts and heights.
- Back from a list returns to the menu; Back from the menu leaves the app.
- At the start of either list "Row 001" is on screen and "Row 020" is not (about five rows fit on a normal screen; row 020 is about fifteen rows down). Row 020 is the known off-screen target; "Row 040 - end" is the last row. Which exact rows are visible after one scroll gesture is not predicted (it depends on the screen size); what is documented is order, uniqueness, the target and the end row.

## Why the existing apps are insufficient for scrolling
In the corrected Group D run the runner delivered one scroll gesture on NIA's Interests container (`interests:topics`, uniquely bound) and the scroll-until sequence; the viewport did not change, and the engine reported that it could not scroll further at the first attempt, although the last visible topic row is clipped (which suggests more content). Earlier recorded scrolls on NIA and wdiodemoapp also showed no motion. None of these apps has an independently documented off-screen target, so the cause cannot be isolated: a runner or engine problem, an unsupported capability, or the behaviour of a Compose list. A plain, documented list with two common container types is the minimal control.

## Proposed installation and bounded live cases (nothing authorized; each needs your instruction)
1. Install fresh on emulator-5556 (host staging and hash check as for HoldLab, dry run, token `install:me.fixture.scrolllab`); final state installed, stopped; uninstall not proposed unless you ask.
2. One short recording run (launch, tap "ScrollView list", Back, tap "ListView list", Back, stop) to produce performed-tap base cases through the normal model and plan builders.
3. Two bounded QA runs through `qa run`, one per container: base case "tap the list button" plus owner-approved extras: one downward scroll (0.5) and a scroll-until "Row 020" with `target_authority: specification` (the target exists by source), at most 10 gestures, stopping on target found, no motion, repeated viewport or boundary. Authorization class: ordinary navigation (scroll), no persistent state. Expected results and what each means: both containers scroll and find Row 020 means the engine and runner path work, so the NIA behaviour is application-specific (a limitation reported separately); neither moves means a runner or engine defect to diagnose in the gesture call; one only is reported as such. A not-found result with a verified path would be a `fail` with its evidence, not an application defect claim about a real app.
4. Cleanup and final state: nothing is stored, Back returns to the menu, the app is stopped (stop verified); no permission, network or account is involved.
A success is controlled capability evidence, not proof of compatibility with every real app; the NIA and wdiodemoapp results stay separate.
