# Phase 4 — DFS Exploration: scope proposal (NOT STARTED)

> **Status: proposal only (DEC-066). Phase 4 is `NOT_STARTED`; nothing below is implemented and no live action is authorized by this document.** Guidance, not permission. It becomes the working scope only after the owner answers the open decisions (section 8) and authorizes the live actions (section 6).

## 1. Roadmap text (finalized tracker, Phase 4)
Objective: DFS exploration, visited-state tracking, action management, backtracking. Scope: candidate actions; state graph; visited/pending; attempted/failed actions; execute and capture; backtrack; loop and ineffective-action detection; timeouts/depth/retry limits; safe interruption preserving partial results; skip/termination reasons. Portability (ADR-ME-009): independent of any emulator model, serial or AVD. Acceptance: controlled test app explored via DFS with reproducible transitions, visited tracking, backtracking, no infinite loops. Validation: repeat runs on the controlled app; compare graphs. Evidence: `actions/`, `states/`, graph output. Roadmap item 3b (engine strategy, ADR-ME-015: the same DFS through the Maestro and Mobile MCP adapters and a comparison) is **not** part of this proposal's first stage; see decision D-P4-6.

## 2. Planned live target
`com.wdiodemoapp` 2.2.0 (versionCode 21), launcher `.MainActivity`, discovered read-only on 2026-10-22 (`setup/TEST_TARGET.md`). It requests location, camera, microphone, storage, media, biometric and `SYSTEM_ALERT_WINDOW` permissions and `INTERNET`. Its screens, labels, controls and behaviour are **unknown**: nothing may be assumed about them until an authorized read-only observation (stage W1 below). Safety filters, labels and expectations are written after that inspection, not before. The controlled counter/dialog/scroll fixture `me.fixture.statelab` (installed, untouched) is the proposed offline-equivalent controlled app for live counter tests, only if the owner authorizes it (A8).

## 3. Inputs from Phase 3 (accepted, documented)
Comparison classes (`me.fp/3`): `structural`, `content-only`, `viewport-only`, `equivalent`, `unknown`, with `qualified`, `missing` and `differs_in`; gesture history is not identity; exact scroll offset is unknown (relative anchor shift only); overlay kinds are inferred (dialog strong with alert-panel ids, bottom sheet weak without a sheet id); a Material sheet and a dialog-themed full-screen activity were not tested; host link drops and reboots are environment issues. Consumption guidance: `mobile-explorer/reference/state-discovery.md`.

## 4. Requirements (what Phase 4 adds)
| ID | Requirement |
|---|---|
| R4.1 Off-screen discovery | In every state, each detected scroll container is scrolled automatically (vertical and, per D-P4-3, horizontal) until its end; controls seen in any viewport join the candidate set. Each gesture is recorded (`observe` records are reused). End and stall detection: a gesture that changes no container item is ineffective; scrolling a container stops when the engine reports the end or after K consecutive effective gestures that reveal no new element key (a progress rule, not an exploration cap; K is explicit and configurable, see D-P4-1; reason `scroll_stalled`). Tapping an off-screen candidate first restores its recorded viewport by replaying the scroll gestures; viewport equivalence ignores the gesture history. |
| R4.2 Revisit identity | The visited key of a state is its screen family from the Phase 3 model: package, activity, window kind, observed keyboard and structure (L1). `structural` difference = new family; `viewport-only` = same family, another scroll position; `content-only` = same family, a new content variant; `equivalent` = revisit; `unknown` or `qualified` = not proven the same (explored once more, remembered, never merged silently). The Phase 1 fingerprint stops deciding revisits; the schema/scheme version change is recorded. |
| R4.3 Changing content | Counters, clocks and other changing values never create branches by themselves. Variants are recorded per family (count; first, last and a bounded sample of values; the sample size is an evidence-storage setting, D-P4-2). Action identity must not depend on changing text: stable key = resource id, else class and structural position; the label is evidence. A new structure revealed by a content change is a new family and is explored. |
| R4.4 Backtracking, loops, recovery | BACK, activation and path replay (taps and recorded scroll gestures) restore a family, verified through the comparison (family equal, not content equal). Loops (action leads to an already-known family), ineffective actions (same family and viewport) and dead ends are recorded; overlays are dismissed with BACK and recorded as states; `other_package` windows (permission dialogs, system UI, other apps) are never operated: BACK or activation, outcome `left_app`. Unrestorable positions end the run with `recovery_failed` and the partial results; interruption keeps its Phase 1 guarantees. |
| R4.5 Defaults and safety | Depth, action, state and time stay uncapped by default (opt-in operator caps remain). Safety boundaries are unchanged: taps, BACK, activation and scrolling only; destructive, risky and toggle/state-changing controls and text inputs skipped; deny patterns honoured; no typing or authentication; permission grants/denials never tapped. Lifecycle commands stay separate and separately authorized. |
| R4.6 Reproducibility | Repeated runs from the same app state yield comparable graphs: equal sets of screen families, with every difference explained (for example content variants, an unexpected popup, host faults). |
| R4.7 Termination | Every run ends with a recorded reason (`completed`, caps if set, `scroll_stalled` per container recorded as an event, `recovery_failed`, `engine_failure`, `interrupted`); no run needs the test watchdog. |
| R4.8 Portability and format | No device, serial, app or label hardcoded in the skill; the target comes from arguments or project test configuration. CommunityTools format kept (SKILL.md router, linked references, working examples, linter 0). |

## 5. Measurable acceptance criteria
| ID | Criterion |
|---|---|
| AC-4.1 | Offline (simulated rich scenario and archived hierarchies): off-screen controls are discovered by automatic scrolling; discovered-element counts before and after are reported; every gesture is recorded; ineffective gestures are marked; a stalled container ends scrolling with the reason recorded. |
| AC-4.2 | Revisit identity uses the Phase 3 classes: a labelled set of state pairs (structural, content-only, viewport-only, equivalent, unknown/qualified) produces the specified visited/variant/new-family decisions; false merges and false splits are listed; no collision-freedom claim. |
| AC-4.3 | Changing content: simulated live counters in text, in a clickable label and in a list terminate with a finite state set bounded by structural families; variants are recorded with values; a clickable label that contains a counter is one action; a revealed new structure is still explored. |
| AC-4.4 | Backtracking, loops and recovery: simulated back-mode failures, flaky taps, popups and overlays are recovered or end with `recovery_failed`; restores are verified by family; loops and ineffective actions are recorded; partial results survive an interruption (Phase 1 behaviour kept). |
| AC-4.5 | Defaults and safety: default budget is all-null (test); safety filters are unchanged (existing tests plus new ones for scroll-revealed destructive controls); permission and `other_package` windows are never operated. |
| AC-4.6 | Live (after authorization): at least 3 runs on `com.wdiodemoapp` from the same starting state; the graphs are compared and every difference is explained; no unexplained false splits; app-side changes recorded. |
| AC-4.7 | No run ends by watchdog; termination reasons recorded; host faults recorded as environment events and repeated, not hidden. |
| AC-4.8 | Regressions: Phase 1 offline, Phase 2 offline and Phase 3 offline suites pass; the Phase 1 online suite (InjuredAndroid) is re-run only with the owner's authorization for that target. |
| AC-4.9 | Evidence: development evidence under `runs/dev/phase4-<timestamp>/` with README and RESULTS_SUMMARY; application results under `runs/<run-id>/`; earlier evidence untouched; skill format checks pass. |

## 6. Live actions that need the owner's authorization (none is authorized now)
Target: `com.wdiodemoapp` unless stated. Each item is a separate authorization.
| ID | Action | Impact |
|---|---|---|
| A1 | `launch`, `stop`, `restart` (`launch:com.wdiodemoapp` etc.) | starts/force-stops the app process; no data change expected |
| A2 | Read-only observation: `observe --step capture` and controlled scrolling (`scroll-down/up`), no taps (stage W1: inventory of screens, labels, controls, scroll containers) | the app is brought to the foreground; the app may write its own storage on start |
| A3 | `observe` taps on named navigation elements chosen from the W1 inventory (each listed by label before the run) | screens change; the app may react (network, permission requests) |
| A4 | Automatic DFS: `explore --authorized` with the reviewed deny pattern, 3 repeat runs, automatic scrolling, taps, BACK | wide interaction inside the app; app-side state may change; uncapped by default |
| A5 | Permission dialogs and system windows | **not** operated; granting or denying a permission would change app/device state and needs its own authorization naming the dialog |
| A6 | Network content (the app requests INTERNET; a web view may load external pages) | traffic to third parties; either authorized per page/host or excluded by a deny pattern |
| A7 | Optional baseline copy of the app's data directory (`backup`, read-only copy, force-stops the app) to detect app-side changes | copies `/data/data/com.wdiodemoapp` to a run-owned host directory |
| A8 | Optional: use `me.fixture.statelab` for live counter-DFS tests (`launch`, `observe`, `explore`) | the fixture app is started and explored; fixture data only |
| A9 | Optional: re-run the Phase 1 online suite on InjuredAndroid as a regression | launches and explores InjuredAndroid as before |
Not requested: typing, authentication, clear data, install, uninstall, reinstall, restore, reset, key manipulation, emulator or device settings, drag-and-drop gestures, other apps, other engines (item 3b), reporting (Phase 5).

## 7. Sequence
1. Offline first: simulated scenarios (scroll containers, counters in labels, popups, back failures), archived hierarchies, labelled pairs; tests that fail on the current Phase 1 identity.
2. Implementation: state-graph model on the Phase 3 comparison, scroll discovery, stable action keys, variant memory, recovery by family, termination reasons; DFS defaults unchanged; skill references updated in the CommunityTools format.
3. Live W0: re-discovery (read-only); W1 after A1/A2: inventory and deny-filter/expectation review for wdiodemoapp (written before any DFS run); W2 after A3; W3 after A4: three DFS runs and graph comparison; regressions.
4. Owner review of the acceptance evidence; closure only on explicit approval.

## 8. Open decisions for the owner
| ID | Decision |
|---|---|
| D-P4-1 | Scroll stall rule: stop a container after K consecutive effective gestures with no new element key (proposed K = 3, configurable, recorded as a progress rule, not a cap)? |
| D-P4-2 | Variant evidence: keep every variant digest but store values for the first, last and a bounded sample (proposed 20)? |
| D-P4-3 | Include horizontal scroll containers (carousels) in automatic scrolling? |
| D-P4-4 | Permission dialogs: leave unoperated (proposed) or authorize a specific choice per dialog? |
| D-P4-5 | Use `me.fixture.statelab` as the controlled app for counter/recovery live tests (A8)? |
| D-P4-6 | When to run roadmap item 3b (same DFS through the other two engine adapters): after Phase 4 closure as its own stage (proposed) or inside Phase 4? |
| D-P4-7 | Network content in `com.wdiodemoapp`: exclude by deny pattern (proposed) or authorize named pages? |
| D-P4-8 | Is a baseline data copy (A7) wanted to detect app-side changes, given it force-stops the app? |
