# Phase 4 traceability: original roadmap 4.1-4.5, exit criteria and later decisions

Source of the requirements: the owner's original roadmap text (verbatim copy: the Phase 4 development evidence, `00-design/original-roadmap-phase4-sections.txt`), plus decisions D-P4-1 to D-P4-8 and the scope correction of 2026-10-22 (DEC-068). Offline tests are in `tests/phase4/` (`test_dfs_offline.py` = P-series, `test_requirements_offline.py` = Q-series). "Live" evidence is listed in the Phase 4 `RESULTS_SUMMARY.md`; a gap is stated explicitly. Status updated 2026-10-22 with the live evidence of `runs/dev/phase4-20261022-053517/RESULTS_SUMMARY.md` (fixture x2 identical graphs, interrupt+resume on the fixture, wdiodemoapp x2 identical graphs with one typed field; the third wdiodemoapp run required by AC-4.6 was missing and is completed in the follow-up). Updated 2026-10-23 with the follow-up evidence (`runs/dev/phase4-followup-20261023-022241/RESULTS_SUMMARY.md`). Nothing here is a claim of closure; the owner decides.

| Req | Requirement (original wording) | Implementation | Offline tests | Live evidence / gap |
|---|---|---|---|---|
| 4.1a | Tapping visible controls | `me_dfs.GraphExplorer._keys/_policy/_act`; safety policy unchanged | P1, P2, P10, Q0 | see RESULTS_SUMMARY (fixture, wdiodemoapp) |
| 4.1b | Opening menus | menu items are taps; overflow popup is a state (window kind `popup_menu`) | Q0 (`g-menu`: popup state, Contact excluded by policy) | see RESULTS_SUMMARY; InjuredAndroid popup in earlier phases |
| 4.1c | **Entering text into fields** | `me_input.InputPolicy` (opt-in allow-list), `UIEngine.input_text`, `AppiumUI.input_text`, input entries in the action table, `observe type:` | Q1 (policy), Q2 (exploration: typed once, recorded, nothing submitted, never in dialogs), Q3 (observe step, engine refusals), Q11 (mutant) | live on wdiodemoapp only after UI inspection; see RESULTS_SUMMARY. Gap: engine typing path (W3C key actions / `mobile: type`) is verified live only where a field is allow-listed |
| 4.1d | Scrolling lists | automatic scrolling of vertical and horizontal containers, stop reasons, viewport restore | P1-P4, P8 | fixture live DFS (list of 30 items); see RESULTS_SUMMARY |
| 4.1e | Navigating back | BACK is a candidate action in each non-root screen (`--no-back-actions` to disable) and the backtracking primitive | Q6, Q0 | fixture live DFS |
| 4.1f | **Interacting with supported dialogs** | `_dialog_assess`: understood, non-consequential local dialogs are operated; unsupported or ambiguous dialogs are blocked and reported; permission dialogs never operated | Q4 (`g-dialogs`), P10, Q11 (mutant) | fixture AlertDialog live; Gap: a Material bottom sheet and a dialog-themed full-screen activity remain untested (accepted Phase 3 limitations) |
| 4.1g | Actions bounded and configurable; no indiscriminate submits, deletions, purchases | policy regexes, deny patterns, `--policy-file`, input allow-list, `--allow-risky` default off | P10, Q1, Q2 | wdiodemoapp target policy file (setup/policies) |
| 4.2 | Explore depth-first (capture, candidates, choose, execute, capture, record transition, continue deeper, backtrack) | `GraphExplorer.explore/_act`; `captures/`, `transitions/` | P1, P9, Q10 | fixture, wdiodemoapp DFS runs |
| 4.3a | Track visited states | `states/`, `memory.json` | Q5 | live runs |
| 4.3b | Available actions per state | per-state action table in `states/S*.json` and `memory.json` (every candidate with status) | Q5 | live runs |
| 4.3c | Attempted, successful and failed actions | table `status` (`done`, `failed`, `unknown_delivery`, `skipped`, `blocked`), `actions/actions.jsonl` | Q5 (reconciles table and log), Q6 | live runs |
| 4.3d | Transitions between states | `edges`, `transitions/T*.json` with from/after captures | Q5, P12 | live runs |
| 4.3e | Backtracking history | `trace` events `backtrack` with restore details; counters | Q5 | live runs |
| 4.3f | Retry counts | `attempts` per action, `retries` in counts and traversal; positioning retries bounded (default 1), a sent action never repeated | Q6 | live: only if a positioning retry occurs |
| 4.3g | Reasons for stopping | `termination`, per-container scroll stop reasons, skip reasons, `frontier` | P3, Q5, Q9 | live runs |
| 4.4a | Detect repeated state transitions | edge counts (`repeated_transitions`) and `parallel_actions` | Q5 | live runs |
| 4.4b | Avoid infinite navigation loops | family identity, visited memory, loop flag on edges, stall rule | P1, P5, Q10 (cyclic graph) | live runs |
| 4.4c | Identify states with no eligible actions | `dead_ends`, state status `dead_end` | Q5 | live runs |
| 4.4d | Detect repeated or ineffective taps | `ineffective_actions` (no change at all), `local_content` effect for taps that only change content | Q5, P5 | live runs |
| 4.4e | Bound retries and exploration depth | retries bounded; optional depth cap retained. *Conflict with D-P4-1 (depth uncapped by default) resolved: no default cap, optional operator cap* | Q6, Q9 | n/a (design) |
| 4.4f | Record why exploration stopped or skipped an action | skip outcomes with reasons, termination, coverage stops | P3, P10, Q4, Q5 | live runs |
| 4.5a | Set action and run time limits | optional `--max-actions`, `--max-seconds` (and states, depth), per-command timeouts. *Conflict with D-P4-1 resolved: optional only* | Q9, P10 | Phase 1 online O5 (live, unchanged) |
| 4.5b | Support cancellation | SIGINT/SIGTERM handling of the runner (Phase 1), in-flight action recorded | P9, Q7 | Phase 1 online O8 (live, unchanged); fixture/wdiodemoapp interruption test if authorized runs permit |
| 4.5c | Preserve collected evidence when a run stops | traversal and memory written on every exit path | P9, Q7 | live interruption (see RESULTS_SUMMARY) |
| 4.5d | **Record incomplete states so exploration can be resumed where practical** | `memory.json` after every action (frontier, stack, statuses); `explore --resume` validates the root, replays the verified navigation path, continues pending actions; unknown-delivery actions stay on the frontier | Q7, Q8, Q11 | live resume on the fixture (see RESULTS_SUMMARY). **Limits:** only family runs can be resumed; typed values or in-screen state that navigation cannot restore are not reconstructed; a path containing typing is not replayed |
| Exit | ME traverses a controlled application's state graph with DFS, recording transitions and backtracking, without being trapped in loops | all of the above; `compare-graphs` for reproducibility | Q10 (5 scenario graphs x 3 runs identical), P11, P1 (loops), P3 (stop reasons) | fixture complete on Appium. wdiodemoapp: three finished Appium runs on the final code (FU-WD-dfs3..5): 6 states, 30 edges, same DFS order, classed `partial_unresolved_or_blocked`; one coverage record differs (S0004) and S0006 is `ambiguous_motion`. Two earlier runs died on connection drops and are not counted. **AC-4.6: MET, QUALIFIED (owner decision 2026-10-27, DEC-074; wording unchanged)**: qualification 1: all three runs are class `partial` because side-panel screen S0006 is unresolved (`ambiguous_motion`); qualification 2: one coverage record (S0004, about an 11 px entry offset) differs in run 5 |
| Deliverable | DFS exploration engine and reproducible traversal logs | `me_dfs.py`, `me_graph.py`, `traversal.json`, `memory.json`, `actions/` | P11 | see RESULTS_SUMMARY |
| 3b (ADR-ME-015) | Same DFS through the three engine adapters and a comparison | `engine_mcp.py`, `engine_mobilemcp.py`, `engine_maestro.py`, `compare-engines` | P15, E1-E7 | live on both apps for Mobile MCP; Maestro: fixture 3 states / 6 edges, wdiodemoapp incomplete ("UiAutomation not connected" twice). Unsupported by both engines: window kind, scroll-end signal. Equivalence is not claimed |
| D-P4-1..8 | scroll heuristic, variants, horizontal, permissions, fixture, 3b, network exclusion, baseline backup | see PHASE4_SCOPE.md section 9 | P3, P5, P6, P4, P10 | see RESULTS_SUMMARY |

## Final table (2026-10-23): what stands where

| Category | Items |
|---|---|
| **Passed requirements** | 4.1a-g (tapping, menus, opt-in text input, scrolling, BACK, supported dialogs, bounded actions); 4.2 DFS; 4.3a-g memory; 4.4a-f loops and ineffective taps; 4.5a-d limits, cancellation, evidence preserved, resumption (limits below); accurate result classes; list-action identity with offsets (offline tests, no ambiguity found live); `ambiguous_motion`; direct generic restore (0 app exits per run); fixture "Close sheet" exception validated on Appium (fixture `complete_no_unresolved`); item 3b adapters implemented and run live on the fixture and wdiodemoapp for Mobile MCP, and on the fixture for Maestro; offline suites green |
| **Remaining blockers (owner decision)** | AC-4.6 is decided: met, qualified (DEC-074), no longer a blocker. Maestro on wdiodemoapp did not finish (engine error twice, undiagnosed): diagnosis within the owner's bounds is step A of the 2026-10-27 follow-up (blocked while the emulator is down); AC-4.10 stays open until a rerun finishes or the owner defers it explicitly |
| **Explicit technical constraints** | Mobile MCP and Maestro give no window kind and no scroll-end signal, so the fixture bottom sheet stays blocked and runs partial; Mobile MCP clickable/scrollable flags and tree are inferred; the single emulator allows one engine at a time; Appium connection drops come from the host link; a path containing typing is not replayed on resume; Material sheet and dialog-themed full-screen activity remain untested (Phase 3); network exclusions do not prove background traffic was blocked; wdiodemoapp data differs only in `files/profileInstalled` |
| **Optional improvements** | diagnose Maestro's "UiAutomation not connected"; a Maestro wdiodemoapp rerun after that; a coverage-record stability check for S0004 (11 px entry offset); `--resume` automatic on link failure inside one run; per-engine action-time measurements over more runs |

## Substage 4b (agent-led exploration; part of Phase 4, 2026-10-23, DEC-073): requirement status
Evidence: `runs/dev/phase4b-agent-led-20261023-063900/RESULTS_SUMMARY.md`. Tests: `tests/phase4/test_agent_offline.py` (G1-G25). The original rows above are unchanged and still authoritative.

| Req | Requirement | Implementation | Offline tests | Live evidence / gap |
|---|---|---|---|---|
| 4b-1 | Claude chooses the path; the service never chooses, scans or continues; one act = one action; scroll = one gesture | `me_agent.py` (disabled `explore()`, `AuditedEngine`) | G1, G3, G8, G16, G18 | 22 of 22 live navigation decisions made by Claude, audit ok in 5 of 6 sessions; the crashed session's audit fails (defect found and fixed) |
| 4b-2 | Image inspection before each navigation decision; a path in JSON is no proof; unavailable imaging reported | viewing JPEG with a banner code, `--seen`, explicit `--allow-text-only` | G2, G4, G4b | 22 of 22 acknowledged by banner code, 0 text-only |
| 4b-3 | Progressive reference loading; concise SKILL.md; CommunityTools format | SKILL.md 93 lines, `agent-exploration.md`, `agent-interfaces.md`, INDEX | G19; linter 0; audit 43/43 | a cold-start agent read 3 files (self-reported with markers) |
| 4b-4 | Recovery distinct from primitives; named destination, plan, validated and recorded steps, stops, never replays typing | `restore` (+ `--plan-only`), `agent/recovery.jsonl` | G10 | live: executed recovery on both apps; one stop on an unexpected screen |
| 4b-5 | Local session service; serialised; lock/heartbeat; 20-minute idle timeout with renew/disable; resumable; frontier never exhausted by a timeout | socket 0700/0600 + peer check; `renew`; keepalive | G12, G17, G20, G25 | live: two link interruptions, resume worked; the idle timeout expiry was NOT run live |
| 4b-6 | No raw coordinates, shell, allow-risky; policy-bound typing; permission exclusions; stale requests re-checked; unsupported = frontier; no silent switching | policy re-applied per act; capabilities; `mark` | G5, G6, G7, G9, G13, G14 | live: denied control refused; typing; permission dialog and engine switch offline only |
| 4b-7 | Memory of states, pending, unsupported, outcomes, evidence; concise reasons only; behaviour and trace validation | `agent-memory.json`, `memory.json`, decisions, requests, device calls, audit | G11, G16, G23 | live: reload after both interruptions |
| 4b-8 | Pilots on wdiodemoapp and the fixture; no scripted driver; present results before the campaign | pilots by hand with `show.py` only | n/a | done; **campaign not started** (waits for the owner) |

Still open in Phase 4 (unchanged by 4b): the AC-4.6 decision (three finished wdiodemoapp runs, identical states and edges, class `partial`), the Maestro wdiodemoapp comparison gap, the agent-led versus runtime-led comparison campaign (protocol proposed in `runs/dev/phase4b-agent-led-20261023-063900/04-analysis/comparison-protocol.md`), optional improvements. Explicit technical constraints added by 4b: the service only reloads memory (in-app state is not restored); `restore` cannot replay scrolled viewports or typing and assumes stack navigation for BACK chains; Appium ends a session after 60 s without commands (read-only keepalive); the host link is flaky.

## Follow-up of 2026-10-27 (DEC-074): status
| Item | Status |
|---|---|
| AC-4.6 | **MET, QUALIFIED** (owner decision; wording unchanged; qualifications: all three runs `partial` because of S0006 `ambiguous_motion`; one coverage record, S0004 about 11 px, differs in run 5) |
| AC-4.10 (Maestro and Mobile MCP through the same core) | **OPEN, qualified**: Mobile MCP ran on both apps; Maestro ran on the fixture. The Maestro wdiodemoapp "UiAutomation not connected" failure is root-caused (emulator livelock watchdog kills adbd 600 s after a Maestro-created zombie shell) and mitigated by recycling ME's own session; the rerun passed the 11-minute point but stopped with `recovery_failed` at the side drawer (cause not isolated). Owner decision needed: continue or defer explicitly (`runs/dev/phase4b-followup-20261027-033746/RESULTS_SUMMARY.md`) |
| Restore across tab bars | done offline (G26) and verified live on wdiodemoapp |
| One-command offline tests | done (`tests/run_offline.py`, 148 tests in 9 suites on the final code) |
| Final-code live confirmation | done live: refusal, plan-only restore, tab-bar recovery, `end` cleanup wait (defect found and fixed), live 60 s idle timeout, audits ok |
| Agent-led completion run, fixture | done: `complete_no_unresolved`, 3 states, 7 transitions, matches the source-derived expectation and the runtime-led graph |
| Agent-led run, wdiodemoapp | stopped on purpose: `partial`, 7 states, 14 transitions, 27 candidates and 5 containers pending (coverage gaps); estimated 25 more minutes to finish |
| Comparison campaign protocol | v4 with measured figures (about 4.5 h expected); awaiting the owner's review; campaign not run |
Evidence: `runs/dev/phase4b-followup-20261027-033746/RESULTS_SUMMARY.md`. Phase 4 remains IN_PROGRESS.

## Update 2026-10-28 (DEC-076, IMP-072, EV-072)
| AC-4.10 (Maestro and Mobile MCP through the same core) | **OPEN, for the owner**: Maestro finished wdiodemoapp (`completed`, `partial`, 23 actions) with unresolved `screen_changed` (drawer), `repeated_viewport` and two `unknown_delivery`; drawer recovery corrected (tests R1-R6) and exercised live. ME neither accepts nor defers it. |
| Agent-led wdiodemoapp frontier | frontier empty; one container deliberately unvisited (needs typing replay) |
| Comparison protocol | v5 (section 7), campaign not run |

## Update 2026-10-28 round 2 (DEC-077)
| AC-4.10 | **QUALIFIED (owner acceptance 2026-10-28)**: three-engine comparison on wdiodemoapp (`06-engine-evaluation/`); no equal coverage claimed; storage-path clause not produced |
| Comparison campaign (D-P4-8 / 3b evaluation) | **DEFERRED by the owner**; protocol v5 kept; default explore unchanged |
| Appium final-code regression | passed on rerun 2 (`me-20261028T073624-82206c28`), earlier attempts preserved |
