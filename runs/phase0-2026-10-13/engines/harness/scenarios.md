# Engine-neutral scenario matrix (target: InjuredAndroid; discovered package/activity, discovered device)
Each engine runs the same scenarios, 3 repetitions. A scenario passes only if its assertion holds.
| ID | Scenario | Assertion |
|---|---|---|
| S1 | Bring the app to the foreground (no restart) | Title text "InjuredAndroid" visible |
| S2 | Element discovery on main screen | >= 11 Button elements discovered, incl. "FLAG ONE - LOGIN" |
| S3 | Navigate: tap "FLAG ONE - LOGIN" | Main-screen title no longer visible; new screen has >= 1 input field |
| S4 | Text input on the new screen | Typed text "me-test-123" is read back from the field |
| S5 | Back navigation | Main screen title visible again |
| S6 | Scroll the main list | Set of visible button texts changes after scroll |
| S7 | Overflow menu (menu/dialog handling) | A popup menu with >= 1 item appears, then dismisses with Back |
| S8 | Recovery: terminate app, cold relaunch | App process absent after terminate; main screen visible after relaunch |
Not in the per-engine matrix: `pm clear` (engine-independent adb operation, run once, erases app data) and fresh install (not possible: package pre-installed).
Metrics: pass/fail per scenario per repetition, wall time per step, screenshot validity, failure messages.
