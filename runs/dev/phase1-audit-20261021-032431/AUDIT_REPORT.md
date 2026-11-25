# Phase 1 audit report (2026-10-21)

Verdict: **COMPLETE within the documented Phase 1 scope.** No acceptance blocker found. Four findings the owner should know (none block closure): see section 3.

## 1. Phase 1 acceptance criteria (tracker Section E item 5, plus ADR-ME-009/015/016 requirements)
Required in Phase 1: minimal skill exists and its responsibilities are documented; execution interface invocable with inspectable results; safety, refusal, interruption and cleanup behaviour; promoted-runner regressions; independence from Site Explorer; no hardcoded device/host values; engine-adapter interface with the core free of engine code; owner closure approval.
Assigned to later phases (not required here): scrolling, text entry, authentication (Phase 3/4/8), full state discovery (3), hardened DFS (4), the user-facing report and output layout (5), Maestro/Mobile MCP adapters, lifecycle (2).

## 2. Criterion table
| Requirement | Implementation | Evidence | Result | Limitation |
|---|---|---|---|---|
| Minimal skill exists, responsibilities documented | `mobile-explorer/` = SKILL.md (55 lines) + 3 references + 9 scripts | offline T1/T2; tree listing in `code-flow-checks.txt` | PASS | none |
| Independent of Site Explorer; no hardcoded device/host values | no SE imports; config via env/JSON | grep in `code-flow-checks.txt`; offline T2 | PASS | none |
| Engine-adapter interface; core free of engine code | `UIEngine`; `me_explorer.py` imports only `me_engine`/`me_run` | import list; AppiumUI/sim implement it | PASS | Maestro/Mobile MCP adapters later |
| Claude reads the skill and invokes the reusable runtime | doctor/devices/select/explore per SKILL.md | `runs/phase1-2026-10-19/validation-064613-fe341e/skill-led-3/` (command, stdout, run dir) | PASS | invoked by path; automatic discovery not validated (accepted) |
| Invocable, inspectable results | manifest, traversal, states, actions, hierarchy, screenshots | skill-led-3 integrity audit (no broken links, via_action/parent/to consistent); real 1080x2160 screenshots viewed | PASS | simulated runs marked only in manifest (F4) |
| Runtime does DFS | iterative frames, first untried tap, descend, backtrack | offline T12 (not BFS; depth 0,1,2,3 before first backtrack), T20 (depth 75); older live run reached depth 2 | PASS | current-code live run is depth 1 only (flat app, filter) (F2) |
| No default caps; disclosed daemon lifetime | budgets `None`; 24 h Appium backstop | code defaults; manifest budget nulls; offline T20; O10 (20 s lifetime ended Appium at 20.4 s) | PASS | multi-hour untested (accepted) |
| Loop detection, command timeouts, cancellation, bounded recovery | fingerprints/`known_state`; runner timeouts; BaseException cancel; `max_back` and bounded replay | T12 known_state edges; regression T1-T3, T14; O8; T15 | PASS | live loop detection and replay not observed on device; no network-drop recovery (accepted) |
| Destructive and state-changing controls skipped | combined text/desc/label regex; toggle metadata; allow_risky changes neither | T19/T21/T24-T26/T29 on archived hierarchies with a spy; live runs: no forbidden tap; O9 settings unchanged | PASS WITH LIMITATION | keyword gaps (F1); toggle skip proven offline only |
| Refusals | missing app, busy device | online O6 (exit 64), O7 (exit 75, holder lock and process untouched) | PASS | none |
| Controlled interruption: exit 130, consistent counts | in-flight record, equal counts | online O8; run `me-20261019T083848-cd87ffd8`: manifest = traversal = CLI counts, 3 attempted = 3 numbered lines, 6 skips = 6 skip lines, one `interrupted_unknown` | PASS | unevaluated candidates have no record (disclosed) |
| Cleanup after normal, refusal, failure, interruption; protected resources | reap, lock release, forward removal | O5-O8, O10; postflight; host read-only recheck 2026-10-21 | PASS | host rebooted 2026-10-21 (emulator pid changed; not ME) |
| Promoted-runner regressions | `test_runner_regression.py` against promoted code | regression-3 19/19, same 19 names as Phase 0 run6; T9a follow-up 20/20 | PASS | one fixture record besides the 19 tests (same as Phase 0) |
| Promoted-runner provenance | `engine_appium.py` identical; `me_runner.py` differs only in REAP | offline T3; hashes match online-5 and regression-3 | PASS | REAP change owner-approved |
| Phase 0 code and evidence preserved | no edits | T18 (471 files exact); 474 = 471 + 3 Phase 0 .pyc from 2026-10-13; 0 of 471 changed | PASS | none |
| Ordinary exploration: one run dir outside the skill; dev trees from tests | `RunDir` creates only `runs/<run-id>/` with fixed subdirs; refuses reuse | T17; skill-led-3 `runs/` holds one dir; makedirs list | PASS | existing dev evidence still sits under `runs/phase*` (not moved, by instruction) |
| Source = tested code | hashes | online-5 (10 files), regression-3 (3 files) all OK; offline rerun now | PASS | offline-F recorded no hashes; fixed by this rerun |
| Owner closure approval | recorded DEC-049 | owner instruction 2026-10-20 | PASS | none |
| Live toggle skip on the device; multi-hour; network-drop recovery; automatic skill discovery | not implemented or not exercised | none | UNVERIFIED | accepted limitations / later phases |


## 3. Findings (reported before any change)
F1 (limitation, not blocker) The default destructive keyword pattern misses destructive wordings it does not list: Deactivate account, Close account, Destroy, Unsubscribe, Revoke access, Terminate session, Format storage, Block user, and inflected forms (Deleted, Deleting, Removal). SKILL.md says keyword filtering cannot guarantee safety, but the closure's accepted-limitations list does not name this gap. (`classifier-probe.txt`)
F2 (evidence gap, not blocker) On the device with current code every branch is depth 1 (flat app, filtered scope); live depth-2 DFS exists only in the older capped run (More options -> Settings visited before sibling branches). The DFS core (`explore`, `_restore`, `_replay`) is unchanged since then (diff), and simulated tests T12/T20 prove depth-first order (depth 3, and 75). Live loop detection (`known_state`) is also proven only offline.
F3 (documentation gap, optional) SKILL.md step 3 shows `explore` with no scope control; the filtered scope actually used in validation (`--deny-pattern`) is documented only in reference/interfaces.md, so the accepted validation scope is not reproducible from SKILL.md alone.
F4 (optional improvement) Simulated runs are identifiable only through `manifest.engine = simulated`, `device = null` and 1x1 PNGs; no marker exists inside screenshots, states or traversal.
Context: the host rebooted on 2026-10-21 10:25 IST and the emulator restarted at 10:26 (pid 6817 -> 6500); not caused by ME. Packages (184), app, engines, backup, ~/.maestro unchanged.

## 4. Verified numbers
Offline 30/30 (fresh rerun in `offline-rerun/`, and offline-F-final); online-5 10/10; regression-3 19/19 with the same 19 test names as Phase 0 run6; T9a follow-up 20/20; Phase 0 inventory identical (471 original non-bytecode files + 3 Phase 0 .pyc = 474; 0 changed).
