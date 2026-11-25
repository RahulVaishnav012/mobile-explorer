# Phase 4 — DFS Exploration: scope, decisions and acceptance criteria

> **Status: Phase 4 is `IN_PROGRESS`** (started 2026-10-22 on the owner's instruction, DEC-067). The proposal (DEC-066) is preserved in the Phase 4 development evidence. Sections 1-8 are the original proposal; **section 9 records the owner's decisions and scope corrections and takes precedence where it differs.** Guidance, not permission; closure needs the owner's explicit approval.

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

## 9. Owner decisions and corrections (2026-10-22, DEC-067) — these take precedence
| ID | Decision |
|---|---|
| D-P4-1 | Scroll-stall heuristic, configurable, initially K = 3. It is **not proof** of full exploration. Stop reasons are distinguished: `engine_end` (the engine reports the end), `repeated_viewport` (an ineffective gesture), `stalled_discovery` (K effective gestures revealed no new element key), `failure`. A heuristic stop records **unresolved coverage** and the exploration is reported **partial** where appropriate. Tests: repeated resource ids, decorative gaps, ineffective gestures, changing content. Depth, action, state and time stay uncapped by default. |
| D-P4-2 | Variants: first and last content values plus a configurable representative sample (initially 20). The limit applies to stored examples, not to exploration. No unbounded in-memory set of counter values; any approximate count or discarded sample is disclosed. |
| D-P4-3 | Horizontal and vertical scroll containers are included; no drag-and-drop; unsupported or ambiguous containers are recorded. |
| D-P4-4 | Permissions are never granted or denied by ME. Permission dialogs are recorded and left with BACK or app activation when safe; a dialog that blocks further exploration is reported as a **blocked frontier**. |
| D-P4-5 | `com.wdiodemoapp` stays the default target. `me.fixture.statelab` is authorized as a limited exception for controlled counter and recovery tests (launch, stop, restart, observe, controlled DFS; its Tick and overlay demo buttons for validation). The fixture is not installed or modified, and the explorer's default safety policy is not weakened for it; any exception must be explicit, target-specific and recorded. |
| D-P4-6 | Roadmap item 3b is a **required Phase 4 deliverable**: "after DFS works with the primary engine, run the same DFS exploration with Claude Code through each of the three engine adapters (Appium + UiAutomator2, Maestro, Mobile MCP) and compare coverage, DFS behavior, state discovery, evidence quality, reliability, recovery and time; results stored separately from Phase 0 evidence" (tracker Phase 4 item 3b; ADR-ME-015 clause 2; results under `runs/<run-id>/engine-evaluation/`). It is accounted for as **AC-4.10** below and is not moved beyond Phase 4 closure without an explicit owner deferral. No other engine is installed or reconfigured and no other engine is operated without authorization. |
| D-P4-7 | Known external web/network destinations are excluded during initial live testing through a target-specific exclusion policy written after inspecting the app's navigation. Deny patterns do not prevent all background network traffic: known or observed app-initiated traffic and the limits of observing it are reported. A deliberate external destination needs the owner's approval first. |
| D-P4-8 | A baseline backup of `/data/data/com.wdiodemoapp` and before/after comparisons are authorized and the backup is preserved. Restore, reset and clearing data are not authorized. |

### 9.1 Live authorization
`com.wdiodemoapp`: launch, stop, restart; screen capture and controlled scrolling; navigation-only taps identified through the initial UI inspection; three automatic DFS validation runs after the target safety policy is written. Before DFS the inspection records navigation candidates, exclusions and expected impacts; an ambiguous or out-of-scope action is skipped and reported. `me.fixture.statelab`: launch, stop, restart, observe, controlled DFS. InjuredAndroid stays untouched and its old live suite is not run automatically (applicable regression coverage is adapted to the new default target; unchanged historical results are reused only where justified). No typing, authentication, permission changes, reset, restore, data clearing, install, uninstall, reinstall, key manipulation or emulator changes.

### 9.2 Scope corrections (implementation safeguards)
Changing counters never create branches by themselves while new actionable controls and meaningful structural changes are still discovered. Stable action identity distinguishes repeated rows and controls that share resource ids (tests: recycled list elements, changing labels). Unknown or qualified comparisons are never silently merged and never create infinite branches (documented and tested). The intended viewport is restored and the target element verified before an off-screen tap. Partial evidence is preserved on interruption, recovery failure or host faults. A completed graph is never described as complete application coverage.

### 9.3 Additional and amended acceptance criteria
| ID | Criterion |
|---|---|
| AC-4.1 (amended) | Offline: stop reasons `engine_end`, `repeated_viewport`, `stalled_discovery`, `failure` are distinguished and recorded; a heuristic stop records unresolved coverage and the run is reported partial; lists with repeated resource ids, decorative gaps, ineffective gestures and changing content are tested; horizontal and vertical containers; ambiguous containers recorded. |
| AC-4.2 (amended) | Qualified and unknown comparisons: recorded, never silently merged, never endless; tested. |
| AC-4.3 (amended) | Variant counts are exact up to a configured digest limit and a disclosed lower bound beyond it; samples are first, last and a bounded sample; no unbounded value set. |
| AC-4.4 (amended) | Off-screen taps restore the recorded viewport and verify the target before tapping; repeated rows and shared resource ids have distinct action identities; blocked frontiers (permission dialogs) are reported. |
| AC-4.10 | **Roadmap item 3b:** the exact requirement is reported (above). The adapter contract (`UIEngine`, exclusive device session) is tested for the primary engine; whether the Maestro and Mobile MCP adapters can be implemented and run needs the owner's authorization to operate those engines; until that authorization and run exist, 3b is reported **unmet** and Phase 4 is not proposed for closure unless the owner defers it explicitly. |
| AC-4.11 | A baseline backup of `com.wdiodemoapp` data and before/after file comparisons are recorded; app-side changes and observed or suspected network activity (with the limits of observing it) are reported. |

## 10. Scope correction (2026-10-22, DEC-068): the original roadmap sections 4.1-4.5 are authoritative
The owner's original roadmap (preserved verbatim in the Phase 4 development evidence, `00-design/original-roadmap-phase4-sections.txt`) lists, under 4.1, entering text into fields and interacting with supported dialogs, under 4.3 retry counts and available actions per state, under 4.4 repeated or ineffective taps, and under 4.5 recording incomplete states so that exploration can be resumed where practical. The proposal in sections 1-8 had narrowed these (it listed typing as out of scope and treated every dialog as something to dismiss). **Traceability of every 4.1-4.5 requirement and of the exit criteria is in `setup/PHASE4_TRACEABILITY.md`.**
Conflicts and how they were resolved (nothing was silently dropped):
| Existing statement | Conflict with the original roadmap | Resolution |
|---|---|---|
| Phase 3 scope (DEC-061) and ADR-ME-017(6): text entry is Phase 8 / never | 4.1 includes entering text in Phase 4 | Basic text input is implemented as an opt-in allow-list policy; authentication, credentials, accounts, messages and purchases stay later work (Phase 8) |
| Proposal R4.5: "text inputs skipped" | same | superseded by the input policy; typing stays off by default |
| D-P4-1: depth, action, state and time uncapped by default | 4.4 "bound retries and exploration depth", 4.5 "set action and run time limits" | Optional operator limits (depth, actions, states, seconds) are retained and tested; retries are bounded by default (1) and per-command timeouts and bounded recovery remain; no default exploration budget |
| D-P4-4: permission dialogs unoperated | 4.1 "interacting with supported dialogs" | consistent: system permission dialogs are never operated; supported in-app dialogs (clearly understood, non-consequential, local) are |
| Tracker Phase 4 text omitted text entry and dialogs | the tracker summary was incomplete | tracker corrected (DEC-068) |
Added acceptance criteria: AC-4.12 text input (opt-in, identified fields, synthetic values, recorded, nothing submitted); AC-4.13 supported dialogs (operated) and unsupported dialogs (blocked and reported); AC-4.14 exploration memory (all items of 4.3); AC-4.15 dead ends, repeated transitions and ineffective actions; AC-4.16 interruption and practical resumption with preserved frontier and stated limits; AC-4.17 limits (optional limits retained, no default budget). Exit criterion: reproducible DFS traversal of the controlled application's graph with transitions and backtracking and no infinite loops (AC-4.6 / AC-4.7 plus the controlled fixture and simulated graphs).
Text-input live authorization (owner, 2026-10-22): on `com.wdiodemoapp`, clearly synthetic non-sensitive values into identified local demonstration fields only, after inspecting their behaviour; no submit, login, account creation, credentials, messages, purchases or consequential controls; fields with unclear impact are skipped.

## 11. Substage 4b: agent-led exploration (owner approval with corrections, 2026-10-23, DEC-073)
Substage 4b is part of Phase 4 (not a new top-level phase and not a replacement for the original roadmap, the runtime-led DFS or the engine comparison). Phase 4 stays IN_PROGRESS. Design and plan: `setup/PHASE4_AGENT_LED_PROPOSAL.md`; implementation and pilot evidence: `runs/dev/phase4b-agent-led-20261023-063900/RESULTS_SUMMARY.md`.

Owner corrections that bind the implementation (each is tested; see the results summary):
| # | Correction | Where it is enforced |
|---|---|---|
| 1 | Claude chooses the path; the service captures, validates, executes, compares, persists and reports candidates; it never chooses branches, scans viewports or continues; one `act` = one action; `scroll` = one gesture | `me_agent.py` (no loop that chooses; `explore()` disabled; `AuditedEngine` refuses device calls outside a request); tests G1, G3, G8, G16 |
| 2 | Claude must open the screenshot before each navigation decision; a path in JSON is not proof; the pilot must show real image inspection; unavailable imaging is reported, never silently text-only | viewing JPEG with a code that only the image shows; `--seen` required; `--allow-text-only` explicit and recorded; tests G2, G4, G4b |
| 3 | Progressive loading: SKILL.md first, `agent-exploration.md` for the procedure, others on demand; no copying of unrelated CommunityTools policies | SKILL.md (93 lines) routes; test G19; cold-start trial with markers |
| 4 | Recovery is distinguished from primitive actions; `restore` names the destination, exposes the plan, validates and records each step, stops on unexpected state, refusal or unknown delivery, never replays typing | `restore --plan-only`, `agent/recovery.jsonl`; test G10; live stop on an unexpected screen |
| 5 | Local service restricted to the local user, serialised requests, existing lock/heartbeat; configurable 20-minute idle timeout (renew/disable) that saves a resumable interruption and never exhausts the frontier; no default exploration caps; no claim the device is free because a lease expired | socket 0700/0600 + peer credential check; `agent renew`; tests G12, G17; ownership checks unchanged |
| 6 | No raw coordinates, shell commands or allow-risky; policy-bound typing, permission exclusions, destructive safeguards; stale requests rejected by re-checking the target, not by a version alone; unsupported action = explicit frontier; no silent engine switching | tests G5, G6, G7, G9, G13, G14 |
| 7 | Memory of visited states, pending actions, unsupported frontiers, outcomes, evidence references; concise reasons only; absence of autonomous navigation shown by behaviour tests and live request/action traces | `agent-memory.json`, `memory.json`, `agent/decisions.jsonl`; `agent audit`; tests G11, G16 |
| 8 | Incremental implementation, regressions, runtime-led behaviour preserved; small Appium pilots on com.wdiodemoapp (default) and the fixture (controlled exception); no scripted driver labelled agent-led | pilots in the 4b evidence directory; the full comparison campaign waits for the owner's review of the pilot results |

Acceptance criteria of substage 4b (AG-1..AG-8 of the proposal, amended by the corrections above) and the original Phase 4 requirements are tracked in `setup/PHASE4_TRACEABILITY.md`.
