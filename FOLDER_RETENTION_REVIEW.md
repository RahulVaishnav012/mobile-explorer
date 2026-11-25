# Mobile Explorer folder retention review

Reviewed 2026-11-16. No existing files were changed or deleted. This is a structural, disk-usage and source-reference review, not a fresh test run. Disk sizes below are rounded allocated usage from `du`; archives may compress much smaller. The recursive inventory counted approximately 214,058 files and 65,037 directories before this report.

## Recommendation

Keep the implementation, tests, configuration, policies and project records. Archive historical run evidence in verified external storage before considering local removal. First separate the test fixtures currently stored inside run evidence; otherwise removing historical runs breaks existing tests. No entire top-level directory is an unconditional deletion candidate for the ongoing development project.

The project occupies about 1.5 GB, almost entirely `runs/`. The skill occupies 952 KB, tests 840 KB and setup 360 KB. Removing code or documentation provides negligible space savings.

## Top-level decisions

| Path | Size | Recommendation | Reason |
|---|---:|---|---|
| `mobile-explorer/` | 952 KB | Keep all | Reusable skill and runtime |
| `mobile-explorer/SKILL.md` | small | Keep | Entry instructions and reference routing |
| `mobile-explorer/scripts/` | 808 KB | Keep all | CLI, engines, runner, exploration, state/evidence, lifecycle, permissions, reports, workflows and current network work; apparent older or alternative modules are not proven unused |
| `mobile-explorer/reference/` | 128 KB | Keep all | Usage, schemas, configuration and recovery documentation |
| `setup/` | 360 KB | Keep | Environment reconstruction, troubleshooting, decisions, scopes and project configuration |
| `setup/policies/` | 52 KB | Keep | Target-specific action and input policies, also referenced by tests; do not select deletion solely because the current target differs |
| `setup/claude/` | 8 KB | Optional to runtime; keep for development | Session handoff/rebuild instructions |
| `tests/` | 840 KB | Keep for development | Regression coverage, baseline code and real captured fixtures |
| `tests/phase1/baseline/` | 40 KB | Keep | Baseline identity and defect-reproduction checks |
| `tests/phase6/fixtures/`, `tests/phase7/fixtures/` | small | Keep | Input captures used by parser tests; Phase 7 also reads Phase 6 fixtures |
| `phase0-tools/` | 88 KB | Keep while existing tests remain | Historical prototype, but Phase 1 tests compare it with promoted code |
| `runs/` | ~1.5 GB | Selective external archival | Generated results, historical evidence, saved progress, code snapshots and some test inputs |
| `MOBILE_EXPLORER_PROGRESS.md` | ~191 KB | Keep | Current phase status, acceptance and evidence register |
| `Decision.md`, `Implementation_log.md` | ~249 KB combined | Keep | Development decisions and implementation history |
| `start_mobile_explorer.sh` | ~1.5 KB | Optional | Loads the SSH key, checks the host and opens VS Code; not the explorer implementation; removable if that startup workflow is unwanted |
| `.git/` | 0 visible usage | Leave alone | Empty/read-only in this environment; a real repository's Git metadata should be preserved |
| `.agents/`, `.codex/`, `.aws/` | 0 visible usage | Leave alone | Empty/read-only as exposed here; not identified as Mobile Explorer runtime requirements and offer no meaningful space savings |

The skill does not need the project history or tests to execute a fresh exploration, but it does need its configured external SSH/Android/engine environment. Retaining only the skill directory does not preserve that environment or the development project.

## All historical run groups

Archive means keep a verified recoverable copy. It does not mean an unconditional instruction to delete. Source references below are representative, not an exhaustive proof that any other group is unreferenced. Documentation links and recursive test scans can also depend on historical runs.

| Run group under `runs/` | Size | Retention decision |
|---|---:|---|
| `phase0-2026-10-13/` | 13 MB | Keep locally until Phase 1 preservation checks are refactored; tests compare its entire non-bytecode file inventory |
| `phase1-2026-10-15/` | 8.4 MB | Keep required preservation records and real screen fixtures; archive other batches only after checking references |
| `phase1-2026-10-19/` | 60 MB | Historical validation; archive candidate, but `tests/phase2/live_sequence.py` invokes a diagnostic script inside it |
| `phase1-2026-10-20/` | 20 KB | Keep closure evidence; negligible savings |
| `dev/phase1-audit-20261021-032431/` | 4.6 MB | Historical audit; archive candidate |
| `dev/phase2-20261021-033553/` | 28 MB | Historical validation; archive candidate |
| `dev/phase2-followup-20261021-050020/` | 5.7 MB | Contains a real scrolled hierarchy used by Phase 3 tests; retain fixture before archival |
| `dev/phase2-closure-audit-20261021-060817/` | 144 KB | Keep closure evidence or archive intact |
| `dev/phase2-closure-20261021-062453/` | 4.8 MB | Keep closure evidence or archive intact |
| `dev/phase3-20261021-063550/` | 18 MB | Contains live run inputs read by Phase 3 follow-up tests; retain inputs before archival |
| `dev/phase3-followup-20261021-084512/` | 29 MB | Contains pre-fix source used by regression tests; retain source before archival |
| `dev/phase3-fixture-20261022-023106/` | 23 MB | Historical validation; archive candidate; review fixture source/build artifacts before discarding |
| `dev/phase3-closure-20261022-wdio/` | 28 KB | Keep closure evidence; negligible savings |
| `dev/phase4-20261022-053517/` | 315 MB | Largest group; its repeated `01-offline/` batches occupy about 233 MB and are a good first archival candidate |
| `dev/phase4-followup-20261023-022241/` | 215 MB | `01-offline/` is about 159 MB; preserve pre-fix code and engine inspection fixtures used by tests |
| `dev/phase4b-agent-led-20261023-063900/` | 185 MB | Historical pilot evidence; archive candidate with summaries, audits and run evidence retained together |
| `dev/phase4b-followup-20261027-033746/` | 191 MB | `02-offline/` is about 162 MB and is a good archival candidate |
| `dev/phase4b-continuation-20261027-084147/` | 107 MB | Contains recovery regression baseline code; retain baseline before archival |
| `dev/phase5-6-20261028-batch/` | 135 MB | Historical reports/platform validation; archive candidate; retain closure evidence and source captures |
| `dev/phase7-20261029-batch/` | 82 MB | Historical permission/device validation; archive with original evidence and restoration records |
| `dev/phase7-nia-20261104/` | 5.1 MB | Current target discovery and earlier validation; worth retaining locally |
| `dev/phase7-wdio-switch-20261105/` | 4.1 MB | Historical permission behaviour evidence; archive intact if not needed locally |
| `dev/phase7-notif-20261106/` | 3.5 MB | Historical notification evidence; archive intact if not needed locally |
| `dev/phase8-fixture-20261113/` | 292 KB | Recent fixture artifacts; keep for reproducibility |
| `dev/phase8-validation-20261113/` | 38 MB | Recent workflow validation; keep locally while developing the next phase |

The three specified offline subtrees (233 + 159 + 162 MB) total approximately 554 MB allocated space. They are historical test outputs rather than runtime implementation. External archival is preferable to permanent deletion because summaries, hashes and project records refer to validation evidence. An archive retained on the same disk may save some space through compression but is not an external backup.

## Confirmed test dependencies inside historical evidence

Preserve these at their existing paths until the consuming tests have been deliberately updated:

- `runs/phase0-2026-10-13/`: full non-`.pyc` inventory, checked by `tests/phase1/test_skill_offline.py`.
- `runs/phase1-2026-10-15/preservation/phase0-before.txt`: expected inventory for that check.
- `runs/phase1-2026-10-15/live-run-injuredandroid/runs/me-20261015T063513-24f8a40e/`: real states/hierarchies used by Phase 1, 3 and 4 tests.
- `runs/phase1-2026-10-19/validation-064613-fe341e/diagnostics/preflight.py`: invoked by the Phase 2 live sequence.
- `runs/dev/phase2-followup-20261021-050020/03-live/probe2-ui-after-scroll.xml`: real scroll fixture.
- `runs/dev/phase3-20261021-063550/02-live/runs/`: Phase 3 follow-up inputs.
- `runs/dev/phase3-followup-20261021-084512/00-design/code-before/`: `ME_BEFORE_CODE` baseline, configured in `tests/run_offline.py`.
- `runs/dev/phase4-followup-20261023-022241/00-design/scripts-before-followup/`: `ME_BEFORE_SCRIPTS` baseline.
- `runs/dev/phase4-followup-20261023-022241/02-engine-inspection/`: real Maestro and Mobile MCP outputs read by engine tests.
- `runs/dev/phase4b-continuation-20261027-084147/02-recovery-fix/scripts-before/scripts/`: `ME_BEFORE_RECOVERY` baseline.

Some state tests additionally scan `runs/**` for captured states and XML. Moving evidence changes the historical corpus those checks inspect, even when explicit fixtures remain available.

## What the generated subfolders mean

| Subfolder/file | Retain when keeping the run? | Purpose |
|---|---|---|
| `manifest.json`, `traversal.json` | Yes | Run metadata, result, graph and termination |
| `memory.json`, agent memory and request/audit files | Yes | Saved exploration progress, pending work and decision audit |
| `screenshots/`, `hierarchy/` | Yes | Per-state visual and structured evidence |
| `captures/` | Yes | Per-observation PNG/XML/JSON evidence; similar-looking files can represent different observations |
| `states/`, `transitions/`, `actions/` | Yes | Observed states, navigation edges, actions and scrolling |
| `views/` | Yes for intact agent evidence | Images presented to the agent, including image acknowledgement context |
| `logs/`, `errors/`, `device/` | Yes | Diagnostics, provenance, device identity and cleanup evidence |
| Lifecycle, platform, permission and workflow artifacts | Yes | Recorded operations, inventories, conditions and results |
| Archived source and test fixture source/build artifacts | Yes if used for reproduction | Historical implementation or controlled-app reproduction |
| `__pycache__/`, `.pyc` | Regenerable | Python bytecode cache; one 28 KB cache exists under `runs/phase0-2026-10-13/engines/harness/` and the Phase 1 preservation test explicitly ignores `.pyc` |

No `.venv/`, `node_modules/`, or `.pytest_cache/` directories were found inside this workspace. Large numbers of empty-looking output directories are created by individual simulated test runs; treat them as part of their parent test batch when archiving.

## Practical cleanup sequence

1. Keep the current working project and recent evidence while Phase 9 is in progress.
2. Archive the three large repeated offline batches first; verify archive integrity and recovery before removing any local source copy. Retain their summaries and an archive-location record.
3. Before wider archival, put stable historical fixtures and pre-fix baselines under a dedicated test-fixture location, update consumers and run the affected offline suites. This is a proposed refactor, not a change performed by this review.
4. Archive remaining historical run groups as complete units. Preserve inputs needed for resume, comparison, reporting, recovery and development claims.
5. Remove bytecode caches if desired. The space savings here are only 28 KB.

The Android SDK, emulator, Appium/Maestro/Mobile MCP installations, SSH keys and remote `~/.me-runs/` backups are outside this reviewed directory. Local cleanup does not assess their retention. A minimal deployment needs the skill plus its configured environment and any policy/configuration files chosen for that deployment; ongoing development additionally needs tests, baselines and project records.
