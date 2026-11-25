# Phase 7: Permissions + Device Behavior. Scope, traceability and plan (authorized 2026-10-29)

**Status: COMPLETE (2026-11-12, DEC-082).** Closure package: `runs/dev/phase7-notif-20261106/PHASE7_CLOSURE_PACKAGE.md`. The text below is the historical scope.

Authorization: the owner accepted Phases 5 and 6 for progression (not closure) and authorized Phase 7 implementation, with focused offline checks, then one combined live validation of Phases 5-7 on `com.wdiodemoapp`. No permission, app-data, emulator-setting or other newly consequential live operation is authorized yet: those mechanisms are implemented and tested offline here, and the exact live actions are listed in section 4 for the owner's specific authorization. Phase 8 is not started. Nothing below is validated live or accepted.

Original roadmap text (Phase 7): Objective: "Discover permission requirements, permission prompts, and the ways device configuration influences application behavior." Scope: permission inventory (declared; granted and denied where accessible; runtime prompts; changes during use; permission-dependent screens or features); permission behavior (first-run prompts; denial and grant flows; whether functionality changes after a decision; behavior when a permission is unavailable); device behavior (notifications and notification permission flows; camera, microphone, location, media when relevant; rotation; keyboard; background/foreground; network connectivity where practical; system dialogs and permission overlays). Safety: "controlled devices and explicit run policies. Actions that could expose sensitive information, modify device security, or grant broad access should not happen automatically without appropriate authorization." Exit: "Permission-related states and representative device-dependent behaviors are recorded, with evidence of the observed behavior and its conditions." Deliverable: permission and device-behavior inventory. Tracker acceptance: representative states documented with reproducible evidence; validation: grant/deny matrix on a test app.

## 1. Traceability
| Requirement | Implementation | Offline check | Live check (combined validation) |
|---|---|---|---|
| Declared permissions | manifest permissions from a Phase 6 inventory (`--platform`) | P7-1 | read-only `permissions` on wdiodemoapp |
| Granted/denied where accessible, with the decision source | `dumpsys package` runtime permissions with flags (user set, user fixed, policy fixed, granted by default, review required); "no decision recorded" is inferred, not claimed as "never asked" | P7-1, P7-2 | same |
| Protection level and group | `pm list permissions -d -g` (dangerous list); others reported as not dangerous or unknown | P7-1 | same |
| Camera, microphone, location, media access when relevant | category map and appops mode, last access and reject time | P7-3 | same |
| Notifications | active notification records of the package (`dumpsys notification`); the notification permission appears only on Android 13+ (the test device is Android 10: stated) | P7-3 | same |
| Permission changes during use | `permissions-diff` of two inventories | P7-4 | before/after inventory around the matrix |
| Runtime prompts; permission-dependent screens | `permission-prompts` from recorded evidence (blocked permission dialogs, transitions, captures): trigger action and screen, prompt text, option roles, evidence paths; category inferred from the text and labeled inferred | P7-5, P7-6 | on a run that meets a prompt (needs the live actions below) |
| Denial and grant flows; behavior after a decision; unavailable permission | `permission-set`, `permission-matrix` (exact tokens, verified, restore guaranteed, dry run) with a behavior snapshot after each state | P7-7, P7-8 | live action A |
| Rotation, keyboard, background/foreground, connectivity | `device-state` (read-only: orientation, IME shown, airplane/wifi/mobile data, resumed activity, process state, visible texts) and `device-behavior` scenarios (set, snapshot, restore, verify) | P7-9, P7-10 | `device-state` live now; scenarios need live actions B-D |
| System dialogs and permission overlays (roadmap wording: "system dialogs and permission overlays"; tracker: "system dialogs/overlays") | read as the system's runtime permission windows that cover an app: window kinds from Phases 3-4, `permission-prompts`, `permission-prompt-inspect`, `permission-prompt`; special access to draw over other apps (SYSTEM_ALERT_WINDOW) is not named by the requirement and was not tested | existing suites; P7-19..P7-28 | recorded live: CAMERA dialog (Android 10) and notification dialog (Android 14); see `runs/dev/phase7-notif-20261106/PHASE7_CLOSURE_PACKAGE.md` (corrected 2026-11-12) |
| Safety and control | no automatic grant, deny or setting change; exact per-action tokens; protected packages refused; `--dry-run` records the plan without changing anything; a refusal runs no device command | P7-7, P7-8, P7-10 | |

## 2. New files and commands
`me_permissions.py` (parsers, inventory, diff, prompt analysis, behavior snapshots, matrix logic); `permissions`, `device-state` (read-only), `permission-set`, `permission-matrix`, `device-behavior` (mutating, authorization-gated) through the lifecycle machinery; `permissions-diff`, `permission-prompts` (offline); `reference/permissions.md`; routing rows. Tests: `tests/phase7/test_permissions_offline.py`.

## 3. Exact authorization tokens (mutating operations only)
- `permission-set --authorize permission-set:<package>:<permission>:<grant|revoke>`
- `permission-matrix --authorize permission-matrix:<package>:<permission,permission,...>` (the exact list)
- `device-behavior --scenario S --authorize device-behavior:S:<package>` with S one of `background-foreground`, `rotation`, `network`
Each records intent, pre-state, steps, post-state and checks, restores the original state and verifies it, and refuses protected packages.

## 4. Live actions that would need the owner's specific authorization (none is authorized now)
A. Revoke and grant, then restore, the runtime permissions of `com.wdiodemoapp` named in the matrix token (the app's permission state changes temporarily; revoke stops the app process). B. `device-behavior background-foreground`: HOME key, then bring the app forward (no setting changes). C. `device-behavior rotation`: change the emulator's rotation settings and restore them. D. `device-behavior network`: switch airplane mode or wifi and data off and restore them (emulator settings). E. Operating a runtime permission prompt through the UI is not implemented and not proposed: the explorer keeps recording prompts without answering them.
Read-only live actions needing no further authorization: `permissions`, `device-state`, `permission-prompts` and `permissions-diff` on recorded evidence.

## 5. Combined live validation (Phases 5-7) on com.wdiodemoapp, to be run after the owner's go-ahead
Reuse valid evidence; do not repeat unchanged tests. (1) An exploration that ends `completed` (no coverage claim): report, device logs, `verify-run`. (2) An agent-led session ended with `agent end`: report, device logs, integrity. (3) `platform` and `correlate` on the new fields (foreground, provider permissions, cross-checks, scope notes). (4) Phase 7 read-only: `permissions` (before), `device-state`, `permission-prompts` on the runs above, `permissions-diff` (after). (5) Phase 7 mutating checks only for the actions of section 4 the owner authorizes. Phase 5-7 stay IN_PROGRESS until the owner reviews the results.

## Implementation status (2026-10-29)
Implemented: all commands and mechanisms of sections 1-3, with the offline suite `tests/phase7/test_permissions_offline.py` (11 tests: parsers on a real `dumpsys package` capture, inventory, diff, recorded prompts on a simulated run, permission-set, tokens and refusals, matrix incl. restore after interruption, device state, behavior scenarios, operation classes). Not validated live. The output formats of `pm list permissions -d -g`, `cmd appops get`, `dumpsys notification`, `dumpsys window displays`, `dumpsys input_method` and `uiautomator dump` were written from the Android formats, not captured, because the host was unreachable. The combined validation is prepared in `runs/dev/phase7-20261029-batch/COMBINED_VALIDATION_PLAN.md`.

## Live validation status (2026-11-03)
Run; see `runs/dev/phase7-20261029-batch/RESULTS_SUMMARY.md`. Matrix, background/foreground (second run) and network scenarios completed and restored; rotation failed twice (restored exactly); no runtime prompt was met; app behavior was observed only in the background/foreground resume. Not accepted.

## Status 2026-11-04
Rotation diagnosed (app declares portrait; `user_rotation` read-back unexplained); the Permissions screen identified by a navigation-only inspection; permission-dependent behavior and runtime prompts still open, with two staged tests proposed in `runs/dev/phase7-20261029-batch/PHASE7_GAPS.md`. Not accepted.
