# Combined live validation of Phases 5, 6 and 7 on com.wdiodemoapp: prepared, NOT run (2026-10-29)

Nothing below has been run. Phases 5, 6 and 7 stay IN_PROGRESS until the owner reviews the results. Reuse: unchanged tests are not repeated; the earlier live evidence stays valid for what it covered (`runs/dev/phase5-6-20261028-batch/`).
Environment note at preparation time: the execution host was unreachable ("No route to host", 100% ping loss); the first step is the usual preflight (three clean link checks, device present, no lock, no ME-owned process).

## Step 0: preflight (read-only)
Three series of pings with 0% loss; `adb devices` shows `emulator-5554`; `status --package com.wdiodemoapp` (read-only); packages as before (InjuredAndroid, the fixture and helpers untouched, no Maestro driver left).

## Step 1: read-only collection before (no further authorization needed)
1. `platform --package com.wdiodemoapp` -> new Phase 6 fields: `runtime.foreground`, provider permission metadata, cross-checks, `scope_notes`.
2. `permissions --package com.wdiodemoapp --platform <platform run>` -> inventory A. This is also the first live check of the formats the Phase 7 parsers were written from (`pm list permissions -d -g`, `cmd appops get`, `dumpsys notification`): any parse limitation shows up in `limitations`.
3. `device-state --package com.wdiodemoapp` (no engine session may be active) -> first live check of the `settings`, `dumpsys window`, `dumpsys input_method` and `uiautomator dump` parsing.

## Step 2: runtime-led exploration ending `completed` (Phase 5)
`explore --engine appium --package com.wdiodemoapp --authorized --settle-seconds 1` with the policy and input-policy files, no caps. Expected: termination `completed` (class `partial`, no complete-coverage claim). Check: `report.md` with the Coverage section, `reports/report.json`, `logs/device-logcat.txt`, `logs/device-crash.txt`, `verify-run` ok. About 17 minutes of active time; one run.

## Step 3: agent-led session, short (Phase 5)
`agent start`, `look`, read the image, at most two policy-allowed navigation actions, `agent end`. Check: after `end`, `report.md`, `reports/report.json` with `mode agent-led`, device logs, `integrity.json`; `verify-run` ok; `agent audit` ok.

## Step 4: correlation and prompts (Phases 6 and 7, offline on the evidence of steps 1 to 3)
`correlate --platform <platform run> --run <step 2 run>` (expect the single-activity limitation); `report --run <step 2 run> --out <new dir> --platform <platform run>`; `permission-prompts --run <step 2 run> --out <new dir> --inventory <inventory A>` (earlier wdiodemoapp runs met no permission window: an empty result is recorded as "no prompt recorded", not as evidence that the app never asks); same for the step 3 run.

## Step 5: read-only collection after
`permissions` (inventory B) and `permissions-diff A B` (expected: no change, no authorization was used to change anything). `device-state` again.

## Step 6: only with the owner's specific authorization (each is a separate decision; none is authorized now)
| Action | Exact command | What changes | Restored by the operation |
|---|---|---|---|
| A. Grant/deny matrix on two runtime permissions | `permission-matrix --package com.wdiodemoapp --permissions android.permission.CAMERA,android.permission.ACCESS_FINE_LOCATION --authorize permission-matrix:com.wdiodemoapp:android.permission.CAMERA,android.permission.ACCESS_FINE_LOCATION` (a `--dry-run` first records the plan and sends nothing) | the two permissions are revoked, granted, then returned to their original state; the app process stops at each revoke | yes, verified; also after a failure or interruption |
| B. Background/foreground | `device-behavior --scenario background-foreground --authorize device-behavior:background-foreground:com.wdiodemoapp` | HOME key, then the app is started again; no setting changes | n/a |
| C. Rotation | `device-behavior --scenario rotation --authorize device-behavior:rotation:com.wdiodemoapp` | emulator rotation settings | yes, verified |
| D. Network | `device-behavior --scenario network --authorize device-behavior:network:com.wdiodemoapp` | emulator wifi and mobile data off | yes, verified |
Operating a permission prompt through the UI is not implemented and not requested.

## Acceptance checks of Phase 7 that this plan can and cannot cover
Original Phase 7 exit criterion: "Permission-related states and representative device-dependent behaviors are recorded, with evidence of the observed behavior and its conditions"; tracker validation: "grant/deny matrix on a test app".
- Covered by read-only steps: the permission inventory with its conditions; keyboard, orientation, connectivity and foreground state as recorded snapshots; prompt records for any prompt the runs meet.
- Covered only if the owner authorizes action A: the grant/deny matrix. Without it that validation item stays pending.
- Covered only if the owner authorizes B, C or D: the corresponding behavior records. Without them the rotation, background/foreground and connectivity items stay pending, with offline evidence only.
- Not covered by any step: a runtime prompt triggered by the app (no screen of wdiodemoapp is known to trigger one); first-run prompts would need the app's data reset, which is not authorized.

## Phase 5 and 6 items carried from the earlier review
Run ending `completed`; agent-led finalization, device logs and integrity; the corrected Phase 6 fields and correlation. All are in steps 1 to 4.
