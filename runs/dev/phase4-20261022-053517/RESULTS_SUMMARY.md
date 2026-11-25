# Phase 4 results summary (2026-10-22) — Phase 4 remains IN_PROGRESS pending the owner's review

> **Erratum (2026-10-23, DEC-070):** this summary recorded AC-4.6 as "PASS with 2 runs". That was wrong: AC-4.6 requires three wdiodemoapp runs and two do not satisfy it without an approved criterion change; AC-4.6 was **not met** here. The follow-up (`runs/dev/phase4-followup-20261023-022241/`) completes three runs on the final code. The exit-criterion wording below ("wdiodemoapp x2") and the AC-4.13 finding (the fixture bottom sheet reported partial because "Close sheet" was unsupported) stand as originally recorded; the "partial" labels were correct. Nothing else in this file was changed.

Evidence root: `runs/dev/phase4-20261022-053517/`. Requirements: `setup/PHASE4_SCOPE.md` (sections 1-10) and `setup/PHASE4_TRACEABILITY.md` (every original roadmap item 4.1-4.5 and the exit criterion mapped to implementation, tests and evidence or gap). The skill and test code is identical to the code used for the live stages (`02-live/code-hashes-before-live.txt` equals the final hashes). Phase 4 is **not** proposed for closure: roadmap item 3b is unmet (below).

## 1. What was built (reusable skill, target-neutral)
`explore` now uses the family strategy by default (`--strategy v1` keeps the Phase 1 core): screen families on the Phase 3 comparison model; automatic scrolling of vertical and horizontal containers with stop reasons and unresolved coverage; stable action identity; bounded variant memory; opt-in text input (allow-list, synthetic values, nothing submitted); supported-dialog handling (others blocked and reported; permission dialogs never operated); BACK as a candidate action; per-state action tables and `memory.json`; dead ends, ineffective and repeated transitions; bounded retries; interruption and validated resumption (`--resume`); `compare-graphs`; `observe type:`. Documentation: `reference/graph-exploration.md` (CommunityTools format: linter 0 violations, audit 39/39, SKILL.md 90 lines).

## 2. Regressions and offline tests (final code)
Phase 4: 15/15 (P-series, mutation checks 5/5) and 12/12 (Q-series for the omitted requirements, mutants 4/4); Phase 3 15/15 and 11/11; Phase 2 23/23; Phase 1 30/30. Phase 3 test Q10 and Phase 1 `sim_run` were changed intentionally (typing is now opt-in; the Phase 1 core tests pin `--strategy v1`). All simulated records are marked `source: simulated`.

## 3. Live results (authorized; final code unless stated)
| Run | Target | Result |
|---|---|---|
| FX-dfs1, FX-dfs2 | `me.fixture.statelab` (controlled app) | both completed; 3 families, 6 edges; **graphs identical** (`compare-graphs`); status partial because one blocked frontier (below); content variants 28 for the counter screen over 36 observations (a live changing counter, no branching); scroll coverage `engine_end` resolved |
| FX-dfsI + FX-resume | fixture | real SIGTERM after 5 action lines (exit 130, memory preserved, frontier: "Show bottom sheet" pending); resume: root validated, 2 pending actions performed, completed; union of both runs covers all 3 families; the interrupted run was not modified |
| WD-dfs1, WD-dfs2 | `com.wdiodemoapp` 2.2.0 | both `completed`, `graph_exhausted`: 6 screen families (Home, Login, Forms, Swipe, Drag, Menu side panel), 30 edges, 37 actions each, 20 skips, 6 ineffective actions, 22 scroll gestures, no unresolved coverage, no blocked frontier; **graphs identical**, coverage and outcomes equal |
Text input on wdiodemoapp: one identified field (Forms "Type something", rule `forms-type-something`), value `ME-test-1`, observed field text `ME-test-1`, `typed_ok` true, keyboard hidden by BACK, echoed by the app ("You have typed: ME-test-1"); the Email and Password fields were skipped (credentials), the Dropdown field skipped (no rule). Nothing was submitted.
**Third wdiodemoapp run not made**: the owner asked to avoid duplicate runs; two identical runs confirm reproducibility, which is fewer than the three in my criterion AC-4.6 and the three authorized.

## 4. Criterion by criterion
| ID | Result | Evidence / limit |
|---|---|---|
| AC-4.1 off-screen discovery, stop reasons | PASS offline; live: containers scanned, `engine_end`/`static` | live apps had little to scroll (fixture list of 30 items, wdiodemoapp screens fit); `stalled_discovery`, `repeated_viewport`, `gesture_limit`, failure only offline |
| AC-4.2 revisit identity, qualified/unknown | PASS offline; live equal graphs | qualified merges 0 live |
| AC-4.3 changing content, bounded variants | PASS offline; live fixture (clock) | wdiodemoapp has no changing content (1 variant per family) |
| AC-4.4 backtracking, loops, recovery, viewport restore | PASS offline; live | 31 restores per wdiodemoapp run, 5 backtracks, no failures; viewport restore live only on the fixture list |
| AC-4.5 defaults and safety | PASS | uncapped defaults; 17 policy skips; no excluded control tapped in the final runs; permission dialogs never operated |
| AC-4.6 reproducible graphs | **NOT MET (2 of the 3 required wdiodemoapp runs)**; the two runs were identical | third run skipped; completed in the follow-up |
| AC-4.7 termination, no watchdog | PASS | all runs terminated by themselves |
| AC-4.8 regressions | PASS | section 2; Phase 1 online suite on InjuredAndroid not re-run (not authorized) |
| AC-4.9 evidence layout, format | PASS | this directory; linter 0, audit 39/39 |
| AC-4.10 roadmap item 3b | **UNMET** | exact requirement: after DFS works with the primary engine, run the same DFS exploration with Claude Code through each of the three engine adapters (Appium + UiAutomator2, Maestro, Mobile MCP) and compare coverage, DFS behavior, state discovery, evidence quality, reliability, recovery and time, results kept apart from Phase 0 evidence (ADR-ME-015). Done: the core is engine-agnostic and the adapter contract is tested (P15). Missing: Maestro and Mobile MCP adapters and their live runs, which need your authorization to operate those engines. Not moved beyond Phase 4 closure |
| AC-4.11 baseline backup, before/after | PASS | backup `~/.me-runs/me-20261022T061252-5c269545/...`, 7/7 checks, 45 members |
| AC-4.12 text input | PASS | offline Q1-Q3, Q11; live typed once per run into the identified field; limits: only one field allow-listed; the typing path (W3C key actions) validated on this app only |
| AC-4.13 supported dialogs | PASS with a finding | live: the fixture AlertDialog was operated (OK, Cancel); the fixture bottom sheet was **blocked** ("Close sheet" is not in the list of understood actions): conservative, reported, run partial. The first wdiodemoapp attempt opened the Dropdown picker (policy gap, see section 6): recognised as an unsupported dialog and left with BACK, nothing selected |
| AC-4.14 exploration memory | PASS | `memory.json`, action tables, traversal logs (Q5) |
| AC-4.15 dead ends, repeated and ineffective actions | PASS | 6 ineffective actions per wdiodemoapp run; dead end on the fixture sheet state; repeated transitions only offline |
| AC-4.16 interruption and practical resumption | PASS for the tested cases | live fixture resume; limits: family runs only; typed values or in-app state that navigation cannot restore are not reconstructed; a path containing typing is not replayed; unknown-delivery actions stay on the frontier. Not tested live on wdiodemoapp |
| AC-4.17 limits | PASS | defaults uncapped (tests); optional limits, retries (default 1), per-command timeouts and bounded recovery kept |
| Exit criterion | PASS on the controlled fixture and wdiodemoapp | DFS traversal with transitions and backtracking, no loops, reproducible |

## 5. Unresolved frontiers and what is not covered
Fixture: `Close sheet` (blocked dialog, reason recorded). wdiodemoapp: excluded by policy: Webview (network), Permissions and Data side-menu items, star toggles, Dropdown, Switch, Active/Inactive, login/sign-up form controls, Renew; the Email and Password fields. No permission dialog appeared. The exhausted wdiodemoapp graph is not complete application coverage.

## 6. Failures, defects found and environment issues (all preserved)
- First wdiodemoapp DFS attempt (earlier code): policy pattern missed "Dropdown"; the field's identity changed once text was typed so the result read `input_unverified`. Fixed (policy pattern, positional identity for editable fields); the fixed code was used for every result above.
- First fixture DFS run was on the build before the scope correction; superseded.
- My live driver reused the loop variable of the link-health helper: two fixture runs were recorded under one stage name; stopped by SIGTERM (clean), kept in `02-live/aborted-driver-attempt/`; not part of the results.
- Host Wi-Fi drops and reboots occurred earlier in the day (environment issue, unchanged); none interrupted the final runs.

## 7. App-side changes
wdiodemoapp: `status --backup` after the runs shows **one** file different from the baseline: `files/profileInstalled` (the AndroidX profile installer's file, written by the app on start); keystore entries 0; no other file changed. Network: no network traffic was observed or blocked (a deny pattern cannot prevent background traffic; no capture was done). Fixture and InjuredAndroid: InjuredAndroid untouched and not run; the fixture's counters are in-memory. The text value typed into the Forms field lives in the running app only.

## 8. Remaining limitations and follow-ups
- **Visible app churn**: restoring a screen goes back to Home and replays taps (18 of 31 restores per wdiodemoapp run), which exits and reopens the app. A restore that navigates directly between known screens (the tab bar is on every screen) would reduce it; not built because it would require repeating the live runs.
- A bottom sheet whose only button is "Close sheet" is treated as unsupported.
- The scroll axis probe reported `horizontal` for the wdiodemoapp side panel; recorded as observed, not investigated.
- Identical rows never visible together are merged; unbounded feeds end only by the stall rule or an operator cap.
- 3b (above) and the Phase 4 closure remain with you.
