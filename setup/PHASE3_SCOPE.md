# Phase 3 — UI + Application State Discovery: scope, decisions and acceptance criteria

> **Status: Phase 3 is `COMPLETE`** (started 2026-10-21, DEC-062; closed 2026-10-22 on the owner's approval within the demonstrated scope, DEC-065, tracker Section O). This document began as a proposal (DEC-061; the original is preserved in the Phase 3 development evidence). It was revised on 2026-10-21 to record the owner's decisions D1-D6 and to correct the acceptance criteria **before implementation**. Guidance, not permission. Closure was given by the owner on 2026-10-22; the accepted limitations are in tracker Section O.

## 1. Roadmap text (finalized tracker, Phase 3)
Objective: discover and represent screens, elements, activities, dialogs and navigation states. Scope: screenshots; hierarchy; visible elements (text, resource IDs, content-desc, bounds); dialogs, menus, overlays, keyboard, activity changes; state records and fingerprints; transitions; equivalent-state detection; state-evidence links. Portability (ADR-ME-009): device-independent, with relevant device and Android metadata per state and run. Acceptance: a test app yields distinguishable state records, screenshots, element data and transition records. Validation: run on a test app; compare fingerprints for distinct versus equivalent states. Not Phase 3: DFS hardening (Phase 4), reporting and output layout (Phase 5), text entry and authentication (Phase 8).

## 2. Owner decisions (2026-10-21)
| # | Decision |
|---|---|
| D1 | Controlled scroll observations inside detected scroll containers are allowed for Phase 3 state-discovery tests; every gesture is recorded. Automatic scrolling throughout DFS stays in Phase 4. Test-specific bounds (a gesture count for one observation) must not become default exploration caps. |
| D2 | One controlled tap to focus one InjuredAndroid text field to observe the keyboard. No typing, no submit, no change of value. |
| D3 | Viewing Settings and Flags Overview is allowed. CLEAR FLAGS, Dark Mode, other state-changing controls and Contact are not tapped. Opening Flags Overview can change app-side storage; any observed change is recorded. |
| D4 | `launch`, `stop` and `restart` of InjuredAndroid are allowed for repeatability tests. No reset, clear data, uninstall, reinstall or emulator change. |
| D5 | New runs use the new versioned state and fingerprint model; historical records stay readable. |
| D6 | A second device or AVD is out of scope. Portability evidence is offline validation, not live multi-device validation. |

## 3. Fingerprint levels (definitions; implemented as `me.fp/2`)
A state is observed through a **capture**; fingerprints describe a capture. Three levels, each with a stated equivalence meaning:
| Level | Includes | Excludes | Equivalence means |
|---|---|---|---|
| **L1 structure** | target package; activity (when known); window structure (main window or an overlay kind; keyboard only when observed shown); for elements outside scroll containers: role, resource id and behaviour flags (clickable, long-clickable, checkable, scrollable, editable, password); for each scroll container: role, resource id and flags | text, content-description, values, `checked`, `enabled`, bounds, window ids, focus and selection, and every element inside a scroll container (item-level content is viewport-dependent) | same screen layout; **content may differ** |
| **L2 content** | L1 plus, for every visible element (inside or outside containers): role, resource id, text, content-description, `checked`, `enabled` | bounds, window ids, focus, selection, z-order | same layout and the same visible text and values |
| **L3 viewport** | L2 plus, per scroll container, the ordered keys of the fully visible items and, when known, the controlled-gesture index and an approximate offset | nothing else | same slice of scrolled content |

Volatile-field rules (documented, not hidden): other-package windows (status bar, navigation bar, clock) never enter a fingerprint; window ids, bounds, focus and selection are excluded; **counters, timestamps and other changing values are kept in L2** (a change is reported as a content difference), so an app that shows a live clock or counter will produce false L2 splits. Those are reported on the test dataset, not discarded.
Screens may share structure and differ in content, so L1 uniqueness is not required or claimed.
Unknowns are explicit: scroll offset is `unknown` unless a controlled gesture index is recorded (approximate offset only from shared anchor items, labelled `approximate`); overlay kind is `inferred` from window bounds and classes with its basis; the keyboard is `observed` only through an engine query and otherwise `unknown`.

## 4. Revised acceptance criteria
| ID | Criterion |
|---|---|
| AC-3.1 | Every state and capture record validates against its schema, links to its own screenshot and hierarchy by path and sha256, and carries source (real or simulated) and device/Android metadata; fields the device cannot supply are `unknown` with a reason. |
| AC-3.2 | The fingerprint levels are implemented exactly as defined in section 3 (unit tests show what each includes and excludes) and volatile-field exclusions are documented with their limitations. |
| AC-3.3 | **Labelled-pair validation:** four pair classes (structural difference, content-only difference, viewport-only difference, equivalent recapture) are built from archived real hierarchies, live captures and synthetic variants, each labelled with its provenance. The classifier output is compared with the labels; **observed false merges (distinct pairs reported equivalent) and false splits (equivalent pairs reported different) are counted and every one is listed and explained**. No claim of universal collision freedom. |
| AC-3.4 | Overlay (popup, dialog, bottom sheet, other-package window), keyboard and activity changes are detected and recorded with basis and observed/inferred marking; unsupported detection is `unknown`. Live: overflow menu and activity changes; keyboard per D2. Dialogs are validated offline on recorded or synthetic hierarchies and reported as offline. |
| AC-3.5 | Scroll observations (D1): each gesture (container, direction, parameters, result) is recorded with its capture and viewport index; position is `unknown` or an explicitly described approximation; no taps; gesture counts are explicit per-observation parameters with no default cap. |
| AC-3.6 | Transitions: each tap yields a transition record linking action, from-capture and after-capture (each with its own evidence), kind and the comparison class between the two captures; repeating the same action from the same state is repeated 3 times live and the outcomes (L1 equal or not) are reported as observed. |
| AC-3.7 | **Repeated captures keep their own evidence** (screenshot, hierarchy, hashes) even when classified as equivalent; the capture count equals the evidence file count. |
| AC-3.8 | The read-only comparison command works offline on v2 records and, through their preserved hierarchy files, on v1 records; it never contacts a device. |
| AC-3.9 | Portability is validated offline (metadata recorded; no hardcoded device, serial or app values in the skill; replay of hierarchies with different screen sizes) and described as offline validation. |
| AC-3.10 | Safety and regressions: only D1-D4 interactions are performed (no typing, no CLEAR FLAGS, Dark Mode or Contact taps, no destructive lifecycle); default uncapped DFS and DFS identity are unchanged; Phase 1 offline and online and Phase 2 offline suites pass; app-side changes are recorded. |
| AC-3.11 | Evidence follows ADR-ME-018 (application results separate from development evidence); skill documentation follows the ADR-ME-020 format checks. |

## 5. Deliverables
State model v2 (`me.state/2`, `me.capture/1`, `me.transition/1`, `me.fp/2`) in a new module with parsing, fingerprint levels, overlay and keyboard detection and pair comparison; engine interface additions (`window_info`, `scroll`, `device_info`) for the Appium and simulated engines; exploration writes captures, v2 state records and transition records (DFS identity stays the Phase 1 fingerprint, recorded as the state's DFS identity, because changing it is Phase 4 work); a read-only `compare-states` command; a controlled `observe` command (scripted steps: capture, scroll, tap by label under the existing safety policy, focus one input, back) used for the D1-D3 live tests; documentation (`reference/state-discovery.md`, SKILL.md routing, schema notes); tests and development evidence under `runs/dev/phase3-<timestamp>/`.

## 6. Tests
**Offline first:** schema validation; level definitions (included and excluded fields); labelled-pair dataset from archived real hierarchies (flag screens, menu popup, Settings, main screen recaptured across many earlier runs, the scrolled main list dump) plus synthetic variants for content-only and viewport-only cases; synthetic dialog, bottom-sheet, other-package and keyboard hierarchies; v1 compatibility; mutation checks; simulated-engine end-to-end (scrolling, keyboard, overlay scenarios).
**Live (InjuredAndroid, non-destructive, when the host is reachable):** recapture the main screen (repeat, relaunch); controlled scroll observations of the main list; overflow-menu overlay; Settings and Flags Overview viewing; keyboard observation by focusing one field; transition repeatability 3 times; Phase 1 online suite as regression. Live and offline evidence are reported separately; observed facts are kept apart from inferred classifications; anything unsupported is `unknown`.

## 7. Not requested
Typing, authentication, destructive operations, data clearing, reinstall, emulator changes, a second device or AVD, other apps, other engines, automatic scrolling inside DFS, Phase 4 hardening, Phase 5 reporting.

## 8. Follow-up correction (2026-10-21, DEC-063; fingerprint scheme `me.fp/3`)
Prompted by the limitations in the first results summary. Section 3 is amended: (1) gesture history is no longer part of L3 or any level (it is evidence of how a screen was reached); (2) comparison uses only information both sides have: missing window kind, activity or keyboard state is listed in `missing` and the result is `qualified`, an overlay against an unknown window and scroll containers exposing no items on both sides are `unknown`; (3) window kind carries `signals` and `confidence`, a dialog needs explicit alert-panel ids, a weak "dialog" id word does not suffice; (4) the keyboard uses two sources (engine query and a read-only system query), disagreement is `unknown`; (5) the scroll approximation uses unique, unclipped anchors that agree within 2 px, otherwise `unknown`. Acceptance criteria are unchanged. Details and results: `runs/dev/phase3-followup-*/RESULTS_SUMMARY.md`; guidance for Phase 4 consumption: `mobile-explorer/reference/state-discovery.md`.
