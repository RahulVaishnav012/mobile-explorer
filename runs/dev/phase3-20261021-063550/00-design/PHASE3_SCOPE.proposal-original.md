# Phase 3 — UI + Application State Discovery: implementation scope (PROPOSAL)

> **Status: scope proposal for owner review (2026-10-21, DEC-061). Phase 3 is `NOT_STARTED`; nothing has been implemented, no live test has been run for it, and no authorization is assumed.** Dependencies: Phase 2 (`COMPLETE`, closed 2026-10-21). Guidance, not permission.

## 1. Roadmap text (finalized tracker, Phase 3)
- **Objective:** discover and represent screens, elements, activities, dialogs and navigation states.
- **Scope:** screenshots; hierarchy; visible elements (text, resource IDs, content-desc, bounds); dialogs, menus, overlays, keyboard, activity changes; state records and fingerprints; transitions; equivalent-state detection; state-evidence links.
- **Portability (ADR-ME-009):** state collection is device-independent and records relevant device and Android metadata with each state and run.
- **Acceptance:** a test app yields distinguishable state records, screenshots, element data and transition records.
- **Validation:** run on a test app; compare fingerprints for distinct versus equivalent states.
- **Not in Phase 3:** DFS hardening, retries and depth limits (Phase 4), the user-facing report and output layout (Phase 5, ADR-ME-018), text entry and authentication flows (Phase 8).

## 2. Starting point (what Phase 1/2 already produce)
| Capability | Today | Gap against the roadmap |
|---|---|---|
| State record | `states/Sxxxx.json`: id, fingerprint, package, activity, depth, parent, via_action, interactive `elements[]` (class, resource id, text, label, desc, bounds, clickable, enabled, scrollable, editable, toggle), screenshot and hierarchy paths | no non-interactive text (labels, headings, values); no window/overlay/keyboard information; device metadata only once per run in `manifest.json`; no evidence hashes |
| Fingerprint | one hash of package, activity and interactive elements | one level only: cannot say "same screen, different content" or "same screen, different scroll offset"; volatile text can split a state |
| Transitions | `traversal.json` edges and `actions.jsonl` lines (from, to, outcome) | no before/after evidence per transition; no repeatability measure |
| Screens seen | flat main list (visible part only), flag screens, menu popup, Settings | off-screen controls are never seen: flags 11-18 and the Flags Overview button (OBS-036) |
| Dialogs, keyboard, overlays | the overflow menu was recorded as an ordinary state | no explicit overlay/dialog/IME detection |

## 3. Deliverables (after approval)
1. **State model v2** (new module, schema `me.state/2`): visible elements including static text (text, resource id, content-desc, bounds, class, enabled/clickable/checkable/focused, visible region); window information (top activity, overlay or popup windows, IME visible); scroll containers with extent hints; per-state device and Android metadata; evidence links with sha256 of screenshot and hierarchy. Readers keep accepting `me.state/1`.
2. **Fingerprint levels with explicit rules:** L1 structural (package, activity, interactive structure), L2 content (visible text values), L3 viewport (scroll offset). Equivalence is defined per level; volatile fields (status bar, clocks, counters, ads) are excluded by documented rules, not by app-specific code.
3. **Overlay and keyboard detection:** popup menus, dialogs, system overlays, IME, activity change, recorded as state attributes and as transition kinds.
4. **Transition records:** action, from-state, to-state, kind (navigate / overlay open / overlay close / no change / left app), before and after evidence links, repeatability counters.
5. **Read-only comparison tool** (a `compare-states` style command, no device needed): fingerprints and equivalence class for two state records or runs, used for the validation.
6. **Engine interface additions** (`UIEngine`): window/overlay/IME info and device metadata; implemented for the Appium engine and the simulated engine.
7. **Docs and skill:** `reference/state-discovery.md` (new), SKILL.md routing row, schema notes in `evidence-and-recovery.md`; format checks as in ADR-ME-020; tracker, decisions and implementation records; separate development evidence under `runs/dev/phase3-<timestamp>/`.
Exploration keeps writing only `runs/<run-id>/` (ADR-ME-018); default uncapped DFS, safety policy and all Phase 1/2 behaviour stay unchanged.

## 4. Acceptance criteria (proposed, measurable)
| ID | Criterion |
|---|---|
| AC-3.1 | Every state record validates against the v2 schema and links to its screenshot and hierarchy by path and sha256; device and Android metadata present in every record. |
| AC-3.2 | **Distinct states are distinguishable:** over a labelled set of at least 12 distinct screens of the test app, no two share an L1 fingerprint (collision count 0). |
| AC-3.3 | **Equivalent states are equal:** repeated captures of the same screen (re-capture, app relaunch, different clock/status-bar content) share the L1 fingerprint in 100% of 3 repetitions; content-only differences are classified at L2, scroll-only differences at L3. |
| AC-3.4 | Menus, dialogs/overlays, keyboard and activity changes are detected and recorded: live for the overflow menu and activity changes; dialog and keyboard cases validated live if authorized (D2), otherwise offline on recorded or synthetic hierarchies and reported as such. |
| AC-3.5 | Each transition links action, from-state, to-state and before/after evidence; repeating the same action from the same state reaches an equal L1 fingerprint in 3 of 3 runs. |
| AC-3.6 | Portability: no hardcoded device, serial or app values in the skill (existing test), metadata recorded; offline replay of hierarchies from different screen sizes gives consistent results. |
| AC-3.7 | Regression: Phase 1 offline and online suites and the Phase 2 offline suite pass; v1 evidence stays readable. |
| AC-3.8 | Evidence layout follows ADR-ME-018; simulated and real screenshots are distinguishable inside the record (a `source` field), closing the Phase 1 audit observation. |

## 5. Required tests
**Offline (first, no device):** schema validation; fingerprint rules on the archived real hierarchies (`runs/phase1-2026-10-15/.../hierarchy/`) and the Phase 1/2 run hierarchies; labelled distinct/equivalent pairs; synthetic dialog, popup, IME and overlay hierarchies; volatile-field exclusion; v1 reader compatibility; mutation checks on the equivalence rules; simulated-engine end-to-end runs.
**Live (InjuredAndroid, after authorization; non-destructive):**
1. Capture the main screen at several scroll offsets and the flag screens; compare fingerprints for distinct versus equivalent states (AC-3.2/3.3).
2. Open and close the overflow menu; record the overlay transition (AC-3.4).
3. Repeat the same navigation from a relaunched app 3 times (AC-3.3/3.5).
4. Visit Settings and the Flags Overview screens with the existing safety policy (toggles and destructive controls skipped).
5. Optional: focus a text field only to show the keyboard (no typing) for IME detection.
6. Phase 1 online suite and a scoped lifecycle `status` as regression.
Live evidence: real screenshots and hierarchies, checked by opening them, as in the Phase 1 audit.

## 6. Decisions and authorizations needed from the owner
| # | Decision / authorization | Recommendation |
|---|---|---|
| D1 | **Scrolling.** OBS-036: ME cannot see off-screen controls, so a complete state record of the main screen is impossible without it. Option (a) model scroll position in the state schema and add an explicit, bounded scroll *observation* primitive (swipe inside a detected scroll container, no taps) in Phase 3; option (b) model it in Phase 3 but defer executing scrolls to Phase 4 candidate actions. | (a), behind an explicit flag, because L3 equivalence cannot be validated without real scroll offsets; no taps are involved |
| D2 | **Keyboard detection** needs a tap that only focuses a text field (Phase 1 policy never taps inputs; nothing is typed). Allow this for one controlled test, or validate IME detection offline only. | allow once, on one input of InjuredAndroid, no typing |
| D3 | **Screens to visit:** Settings and Flags Overview (viewing only; CLEAR FLAGS and Dark Mode excluded); Contact excluded (it can leave the app). Flags Overview reads encrypted preferences and may rewrite them again (L2). | allow Settings and Flags Overview; accept that app-side storage can change again |
| D4 | **Lifecycle for repeatability:** non-destructive `launch`, `stop`, `restart` of InjuredAndroid (Phase 2 authorization covered Phase 2 only). | authorize those three operations only; no reset, reinstall or clear data |
| D5 | **Fingerprint v2 replaces v1** for new runs while v1 records stay readable; state ids stay per run. | yes |
| D6 | **Second device/AVD** for portability: not authorized and not proposed; portability is validated by metadata and offline replay. | keep out of scope |

Not requested: destructive operations, data clearing, reinstall, emulator changes, text entry, authentication, other apps, engines other than Appium (Phase 4 compares engines).

## 7. Proposed sequence
1. Owner answers D1-D6. 2. Offline design and tests (schema, fingerprints, overlay and IME detection, comparison tool). 3. Engine interface additions with simulated-engine tests. 4. Read-only live capture and comparison on InjuredAndroid. 5. Authorized live tests of section 5. 6. Regression, documentation, records, acceptance review; the owner closes Phase 3 explicitly.

## 8. Risks
Volatile content splitting states (mitigation: documented exclusion rules, L2/L3 levels); WebView screens with sparse hierarchies (record and report, no false equivalence claims); scroll gestures changing app state (non-destructive, recorded); Wi-Fi link drops (read-only retries, link gating as in Phase 2); coverage claims (an exhausted graph is never full coverage).
