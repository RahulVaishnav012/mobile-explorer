# Phase 4 development evidence (2026-10-22)

Development and test evidence only (ADR-ME-018). Phase 4 is `IN_PROGRESS`; see `RESULTS_SUMMARY.md` and `setup/PHASE4_TRACEABILITY.md`.

| Directory | Contents |
|---|---|
| `00-design/` | the original proposal and tracker before Phase 4, the owner's original roadmap text of Phase 4 (4.1-4.5, exit criteria) |
| `01-offline/` | intermediate offline runs, format tools |
| `02-live/` | authorized live stages: inspection of wdiodemoapp, typing check, backup baseline, fixture runs (graphs, interruption + resume), wdiodemoapp runs, status after; `code-hashes-before-live.txt`; `aborted-driver-attempt/` (a test-script bug, not part of the results) |
| `03-final/` | final offline suites, format checks, live evidence integrity, live summary |

Targets: `com.wdiodemoapp` 2.2.0 (default), `me.fixture.statelab` (controlled app). InjuredAndroid was not used. Actions: launch, stop, restart, observe, controlled DFS, one allow-listed typed value per run, a read-only baseline backup and comparison. No permission change, reset, restore, data clearing, install, uninstall or emulator change.
