# Fixture expectation derived from its SOURCE (not from the runtime-led graph)

Source: `runs/dev/phase3-fixture-20261022-023106/fixture/src/me/fixture/statelab/MainActivity.java` (framework widgets only, no I/O).

Screens (windows) the source can produce: (1) the main activity; (2) an `AlertDialog` ("Fixture dialog", message "A standard dialog.", buttons OK and Cancel); (3) a bottom-anchored `Dialog` ("Fixture bottom sheet", one button "Close sheet"). Three states.

Clickable controls and what the source does:
| Control | Where | Effect in the source |
|---|---|---|
| Tick (`btn_tick`) | main | increments a counter; no screen change |
| Show dialog (`btn_dialog`) | main | opens the AlertDialog |
| Show bottom sheet (`btn_sheet`) | main | opens the sheet |
| OK / Cancel | dialog | dismiss (no other effect) |
| Close sheet (`sheet_close`) | sheet | `dismiss()` |
Not controls: title, "Ticks: n", "Seconds: n" (a clock that changes every second), and 30 static `TextView` list rows (`Item 01`..`Item 30`) in a `ScrollView` (`id/list`); none is clickable.

Expected eligible actions: 6 controls (Tick, Show dialog, Show bottom sheet, OK, Cancel, Close sheet) plus BACK on the two overlay screens (default dialogs are cancelable) = 8; BACK on the root screen leaves the app and is not an eligible action. Expected distinct transitions: main->dialog, dialog->main by OK, by Cancel and by BACK, main->sheet, sheet->main by Close sheet and by BACK = 7, plus Tick with no navigation. The list has no actionable rows; its scroll coverage is resolved when the engine has reported the end of the scroll in both directions.
The earlier Appium runtime-led run (3 states, 7 edges, 8 actions) agrees with this derivation; it is a comparison reference here, not the ground truth.
Policy exceptions: "Close sheet" is allowed by the fixture-only `dialog_actions` exception; OK and Cancel are generic safe dialog labels.
