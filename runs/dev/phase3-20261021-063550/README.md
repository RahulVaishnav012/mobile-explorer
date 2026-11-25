# Phase 3 development evidence (2026-10-21)

Development and test evidence for Phase 3 (UI + Application State Discovery). Not application results (ADR-ME-018). Phase 3 stays `IN_PROGRESS` until the owner approves closure.

| Directory | Contents |
|---|---|
| `00-design/` | original Phase 3 proposal, tracker before Phase 3, structure of the real archived hierarchies that shaped the design |
| `01-offline/` | offline test runs (`run3` = final: results.json, labelled-pairs.json), Phase 2 regression, format audit and CommunityTools linter |
| `02-live/` | authorized live checks on InjuredAndroid: `lib.sh` (helper), `stages/` (one JSON + stderr per stage), `runs/` (run directories of the live commands), `phase1-online-regression/` |
| `03-final/` | final integrity checks and hashes |

Live checks used only: `observe` (capture, scroll, tap, focus, back), the lifecycle commands `stop`, `launch`, `restart` (D4) and read-only `status`. No typing, no CLEAR FLAGS / Dark Mode / Contact taps, no reset, clear, uninstall, reinstall or emulator change. `RESULTS_SUMMARY.md` has the results.
