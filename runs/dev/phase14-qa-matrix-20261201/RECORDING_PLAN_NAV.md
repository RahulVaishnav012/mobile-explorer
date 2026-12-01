# Proposed navigation-only recordings (NOT authorized, NOT run)

Why: the changed capture-link path (explicit before/after capture ids, action times, bracket check) and the helper-output privacy fix have new-format evidence only from AuthLab (7 actions). A search of every run directory found no other run with `before_capture_id`. Existing Now in Android and wdiodemoapp evidence pairs captures with the older time heuristic. That heuristic is visibly unreliable on that evidence: for example the imported "tap Saved" pair shows topic names appearing and "No saved updates" disappearing, and the "tap Forms" pair shows swipe-screen texts appear; these are pairing artefacts, not app facts.

## Common rules (both apps)
- Authorization requested: read-only checks (no token); lifecycle `launch:<package>` once; one agent-led session with exactly the taps listed; lifecycle `stop:<package>` once. Nothing else.
- No input policy, no account policy, no control exception: typing, login, toggles and permission answers are impossible in the session. No clear, reset, install, uninstall, backup or restore. No other app.
- Abort (leave the device as found) if: the intended device (ME_Android14_API34 and its actual serial) is not the one selected; the package is not installed; the APK hash or version differs from the documented build (stop and ask); the first screen is a permission prompt, login, onboarding or any dialog (report it; do not answer it); a listed control is missing; any action is refused.
- Each tap is one agent action with before/after capture ids, action start/end times and the bracket check; one successful recording per app; repeat only after a failure.
- After the session: read-only `platform` again (identity before and after), `workflow build` is NOT used (no annotation); model build -> surface -> QA plan into new directories; verify capture ids/brackets, seals, build identity chain, privacy scan of every emitted file, run/device scope.

## Now in Android (`com.google.samples.apps.nowinandroid.demo.debug`, documented build 0.1.2 (8), apk sha256 prefix 5a3ac7e9f650)
Read-only: `devices`/`select`, `status`, `apk-info --from-installed` (expect the documented hash), `platform`, `permissions` (expect the notification permission already decided so launch cannot prompt; if undecided, stop and ask).
Actions (start screen: whatever the app shows after launch; expected "For you" feed with the bottom bar For you / Saved / Interests, as in earlier runs):
| # | Action | Expected effect (basis) |
|---|---|---|
| 1 | tap bottom-bar "Saved" | the Saved screen appears; earlier evidence suggests the text "No saved updates" (basis: earlier time-heuristic pair, unreliable; the new capture ids decide) |
| 2 | tap bottom-bar "Interests" | the Interests screen with a topic list appears (basis: same caveat) |
| 3 | tap bottom-bar "For you" | the feed screen returns (basis: same caveat) |
No topic is followed, nothing is bookmarked, Settings and Search are not opened.

## wdiodemoapp (`com.wdiodemoapp`)
Existing evidence has no installation or hash record in the model (build identity: no link). Read-only checks must first show the package is installed on the selected device; if it is not installed, the recording cannot be done (installation is not requested) and wdiodemoapp stays on historical evidence only.
Actions (bottom tab bar Home / Webview / Login / Forms / Swipe / Drag):
| # | Action | Expected effect |
|---|---|---|
| 1 | tap tab "Forms" | the Forms screen appears (basis: tab name; no earlier text is asserted because the earlier pairs disagree) |
| 2 | tap tab "Login" | the Login/Sign up form screen appears, nothing typed or submitted |
| 3 | tap tab "Home" | the Home screen returns |
No field is focused, nothing is typed, the Login form is not submitted.

## What the result would show
Per app: the capture-id and bracket check on real evidence of that app, whether the pair of captures for a tap now shows consistent texts, build identity (NIA: direct hash records before/after; wdiodemoapp: first hash records), seals, and the privacy scan. It would not validate any business behaviour.
