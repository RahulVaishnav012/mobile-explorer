# Engine evaluation on com.wdiodemoapp (roadmap item 3b / AC-4.10), development evidence

Exact requirement (D-P4-6, `setup/PHASE4_SCOPE.md`, from roadmap item 3b): "after DFS works with the primary engine, run the same DFS exploration with Claude Code through each of the three engine adapters (Appium + UiAutomator2, Maestro, Mobile MCP) and compare coverage, DFS behavior, state discovery, evidence quality, reliability, recovery and time; results stored separately from Phase 0 evidence (tracker item 3b; ADR-ME-015 clause 2; results under `runs/<run-id>/engine-evaluation/`)."

Read-only `compare-engines` over three runs (`compare-engines-wdiodemoapp.json`):
| | Appium (FU-WD-dfs5, 23 Oct) | Mobile MCP (MM2-WD-dfs1, 23 Oct) | Maestro (28 Oct, continuation) |
|---|---|---|---|
| run | me-20261023T040951-7d0e0dab | me-20261023T042823-7eba278d | me-20261028T020107-30bbf703 |
| states / edges | 6 / 30 | 6 / 30 | 6 / 29 (5 states carried over from the interrupted run) |
| class | partial_unresolved_or_blocked | partial_unresolved_or_blocked | partial_unresolved_or_blocked |
| actions / time | 37 / 786 s | 35 / 1020 s | 23 / 1473 s (resumed run, includes 3 session renewals; not a whole-run time) |
| DFS order same as Appium | - | no | yes |
| recovery | 31 restores, 16 BACK | 30 restores, 15 BACK | 35 restores, 5 BACK, 20 verified tap routes |
| unresolved | ambiguous_motion | repeated_viewport | repeated_viewport, screen_changed; 2 unknown_delivery taps |
| reliability | connection drops on the host link (earlier attempts) | adapter defect fixed earlier | "UiAutomation not connected" root-caused, session renewed every 420 s; interrupted runs kept |

Qualifications that must stay attached (equal coverage and equivalent behavior are NOT claimed): the three runs come from different dates, code versions and (Maestro) a resumed chain; label signatures differ between engines (the comparison matches by label signature, no equivalence claim); the engines expose different information (window kind, scroll-end signal, resource ids); each run is one observation, no reproducibility claim for Maestro or Mobile MCP; Maestro's run is partial with unresolved items; storage: development evidence lives under `runs/dev/...`, not `runs/<run-id>/engine-evaluation/` (that application-results path is not produced by any command).
