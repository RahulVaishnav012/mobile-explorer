# Phase 4 follow-up — results summary (2026-10-23)

Status: Phase 4 stays **IN_PROGRESS**. Phase 5 is not started. Nothing here is a claim of closure; the owner decides.
Scope: the owner's follow-up prompt of 2026-10-23 (items 1-7). Development/test evidence only (ADR-ME-018); nothing here is an application result.
Targets: `com.wdiodemoapp` (default) and the controlled fixture `me.fixture.statelab`. No login, submission, permission change, data clearing, restore, reinstall, uninstall, emulator change or InjuredAndroid interaction. Network exclusions do not prove that background traffic was blocked.

## 1. Report classes (item 1)

`traversal.json` and the run summary now carry `result_class` and `eligible_traversal_finished`:

| Class | Meaning |
|---|---|
| `complete_no_unresolved` | eligible traversal finished and nothing is unresolved or blocked |
| `partial_unresolved_or_blocked` | eligible traversal finished, but a frontier is blocked or scroll/identity coverage is unresolved |
| `incomplete_stopped` | the run stopped (error, interruption, budget) before the eligible traversal finished |

The fixture run with the blocked bottom sheet stays **partial** wherever the sheet could not be dismissed. The traceability exit row of the first pass no longer implies three runs: it said two runs. AC-4.6 needs three on the final implementation; two do not satisfy it.

## 2. Live runs on the final code

All attempts are kept (`03-live/stages/`, `03-live/runs/`, `03-live/ATTEMPTS.md`). Times are wall-clock from the manifests.

| Stage | Engine / target | Outcome | Notes |
|---|---|---|---|
| FU-FX-dfs1 | Appium / fixture | `complete_no_unresolved`, 3 states, 7 edges, 8 actions, 228 s | dialog operated, "Close sheet" dismissed by the fixture policy exception |
| FU-WD-dfs1 | Appium / wdiodemoapp | `incomplete_stopped` (exit 70) | Appium connection dropped after 20 actions (host link). Not counted |
| FU-WD-dfs2 | Appium / wdiodemoapp | `incomplete_stopped` (exit 70) | "Connection reset by peer" after 27 actions. Not counted |
| FU-WD-dfs3 | Appium / wdiodemoapp | `partial_unresolved_or_blocked`, finished, 6 states, 30 edges, 37 actions | counted (run 1 of 3) |
| FU-WD-dfs4 | Appium / wdiodemoapp | same classification and counts | counted (run 2 of 3) |
| FU-WD-dfs5 | Appium / wdiodemoapp | same classification and counts | counted (run 3 of 3) |
| MM-FX-dfs1 | Mobile MCP / fixture | partial, 1 state, 0 actions | **adapter defect** (section 5), kept as evidence |
| MM-WD-dfs1 | Mobile MCP / wdiodemoapp | interrupted at 03:35 | owner's stop order, kept |
| MM2-FX-dfs1 | Mobile MCP / fixture | `partial_unresolved_or_blocked`, 3 states, 6 edges, 7 actions, 294 s | on the fixed adapter |
| MM2-WD-dfs1 | Mobile MCP / wdiodemoapp | `partial_unresolved_or_blocked`, 6 states, 30 edges, 35 actions, 1020 s | on the fixed adapter |
| MA2-FX/WD | Maestro | 1 state, 0 transitions | **adapter defect** (fractional percent rejected), kept as evidence |
| MA3-FX-dfs1 | Maestro / fixture | `partial_unresolved_or_blocked`, 3 states, 6 edges, 7 actions, 415 s | on the fixed adapter |
| MA3-WD-dfs1 (+ resume) | Maestro / wdiodemoapp | `incomplete_stopped`, 6 states, 15 edges seen | the engine failed twice with "UiAutomation not connected" (also after `--resume`) |

### AC-4.6 (three wdiodemoapp runs on the final implementation)

Three finished Appium runs exist (FU-WD-dfs3, dfs4, dfs5). They have the same 6 families, the same 30 edges and the same DFS order. `compare-graphs` reports all identical = false because of one coverage record: on screen S0004 the page was entered 11 px scrolled in run 5, the scan rewound and reported a vertical container with `engine_end`; in runs 3 and 4 the same container was `static`. The graph is not affected. The cause of the entry offset was not isolated. All three runs are classed `partial_unresolved_or_blocked`, not complete, because screen S0006 has an unresolved container (`ambiguous_motion`, section 4). Whether this satisfies AC-4.6 is the owner's decision; I report it as three runs, identical states and edges, one coverage record that differs.

The code of the three runs is the code under `03-live/code-hashes-before-live.txt` for the Appium path; later changes touched only `engine_mcp.py` and `engine_maestro.py` (hashes in `03-live/code-hashes-after-adapter-fix.txt`), which Appium does not load.

## 3. List-action identity (item 2) — offline reproduction and fix

The pre-follow-up explorer is saved in `00-design/scripts-before-followup`. `tests/phase4/test_followup_offline.py` (needs `ME_BEFORE_SCRIPTS`) reproduces the defects on it and shows the corrected code does not have them:
- rows with the same label that are never visible together were merged, so actions were lost; rows are now identified by cumulative scroll offset (tolerance 30 px);
- where offsets are unknown, all occurrences are kept and the coverage is marked `identity_ambiguous` (unresolved), never merged by resource id or text alone;
- the lost-action regression is covered by the tests across separate viewports.
Live: the fixture's 30-item list and wdiodemoapp had no ambiguous identity groups (`identity.ambiguous_groups` 0 in every coverage record).

## 4. Scrolling and recovery (item 3)

- **Side panel "horizontal axis".** On real evidence (S0006 in all three runs) the gesture moved the container's own bounds (a drawer), not its items. It is now reported as `ambiguous_motion` and left unresolved; it is not claimed as a horizontal scroll axis. The scroll log carries the `ambiguous` flag (`scroll.jsonl`).
- **App exits and reopens.** The earlier 18 exits per run were examined: the 25 restores of the earlier run all verified the intended family, viewport and action, and the typed value persisted across tab changes. Ordinary BACK is recorded separately from recovery. A generic direct restore (continue from the nearest verified ancestor) was added: in the final runs there were **0 app exits** per run (`recovery`: restores 31, back presses 16, direct 22, replays 0, activations 0). No app-specific navigation is in the reusable core.
- Typed or transient state: the explorer does not replay a path containing typing (documented limit); restore is verified by family before continuing.

## 5. Fixture dialog exception (item 4)

`setup/policies/me.fixture.statelab.json` allows the exact label `Close sheet` (anchored regex, `bottom_sheet` windows only, target = the fixture package). On Appium the fixture finished `complete_no_unresolved`: dialog operated, sheet dismissed, backtracking verified, frontier empty. Mobile MCP and Maestro cannot report the window kind, so the sheet shows as `partial_window` and stays blocked and partial; the exception is not widened to make them pass.

## 6. Roadmap item 3b: Maestro and Mobile MCP (item 5)

Read-only inspection first (`02-engine-inspection/`): Maestro 2.11.0 (`maestro mcp`: list_devices, take_screenshot, run, inspect_screen plus cloud tools), Mobile MCP (34 tools). Nothing was installed, upgraded, removed or reconfigured; no helper packages are on the device. One engine drove the device at a time under the run lock; each adapter has a tool allow-list (no install, uninstall, cloud, location, clipboard, URL, log or recording tools).

Defects found live and fixed (each has a regression test; the failed runs are kept):
1. Mobile MCP: the flat element list produced several top-level nodes, so the window kind was read as a partial window and the main screen as an unsupported dialog. Fix: wrap the app's top-level nodes in one window (`engine_mcp._group_app_roots`).
2. Maestro: `run` needs a config section (`appId: ...` and `---`). Fix in `_run`.
3. Maestro: tap points need whole-number percentages. Fix in `_pct` (rounding error at most 0.5% of the display).

Comparison (`04-final/live-summary.json`; screens matched by label signature, no equivalence claimed):

| | Appium | Mobile MCP | Maestro |
|---|---|---|---|
| wdiodemoapp states / edges | 6 / 30 | 6 / 30 | 6 / 15 (run incomplete) |
| wdiodemoapp DFS order same as Appium | yes | **no** | yes (partial) |
| wdiodemoapp result class | partial | partial | incomplete_stopped |
| wdiodemoapp time | 965 s | 1020 s | 719 s (resume run only) after a first run that stopped; did not finish |
| fixture states / edges | 3 / 7 | 3 / 6 | 3 / 6 |
| fixture result class | complete | partial | partial |
| fixture time | 228 s | 294 s | 415 s |
| window kind | provided (inferred from window ids) | not provided | not provided |
| end-of-scroll signal | provided | not provided (unknown) | not provided (unknown) |
| clickable / scrollable flags | from the UiAutomator hierarchy | inferred from type/class | engine tree |
| tree structure | UiAutomator tree | rebuilt from bounds containment | engine tree, synthetic root skipped |
| keyboard state | engine + system | system query | system query |
| reliability | two connection drops in six runs (host link) | no failures on the fixed adapter | "UiAutomation not connected" twice in one run |

Differences to read carefully: the dialog's label signature differs between engines (Appium exposes only `Cancel`, `OK`; the others also list the message text), so `compare-engines` lists `Cancel/OK` as missing. This is a labelling difference, not a lost screen. Mobile MCP's DFS order differs because its element order and unknown scroll end change which action comes first. Maestro's "UiAutomation not connected" was not diagnosed (the cause may be contention for the device's UiAutomation service; no environment change was made). A further Maestro wdiodemoapp run was not attempted: it would be churn without a known fix. The runtime DFS is the same reusable core for all three; no engine-specific traversal.

Unsupported capabilities, stated explicitly: window kind, scroll-end signal, native clickable/scrollable flags (Mobile MCP), tree structure (Mobile MCP). Consequences: partial classification on the fixture, unresolved scroll coverage.

## 7. App-side changes

Baseline comparison after the runs (`MA3-WD-status-after`): one difference in `com.wdiodemoapp` data, `files/profileInstalled` (a runtime-written profile file, the same single file as in the first pass). Typed value `ME-test-1` stayed local to the Forms field; nothing submitted. The fixture is a test app.

## 8. Verification on the final code

Offline (all pass): Phase 1 30/30, Phase 2 23/23, Phase 3 15/15 and 11/11, Phase 4 15/15, 12/12, 5/5 and 7/7. CommunityTools linter: 0 violations; format audit 39/39; no `__pycache__` in the skill (`01-offline/final/`).

## 9. Remaining blockers, constraints, optional

See `setup/PHASE4_TRACEABILITY.md` (final table).
