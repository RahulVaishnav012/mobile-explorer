# Phase 16 proposal: Retry + Recovery + Locator Intelligence (2026-12-11)

**Status: PROPOSAL ONLY. Nothing is implemented, approved or authorized. No device contact, no code.** Phase 15 is COMPLETE (DEC-163). This document is for owner decision; decisions needed are in section 11.

## 1. The original roadmap entry (verbatim from `MOBILE_EXPLORER_PROGRESS.md`, Phase 16)
- **Objective:** Resilience in exploration and testing.
- **Scope:** Bounded retries; stale/ambiguous selector detection; selector reliability tracking; prefer stable IDs; crash/stall/disconnect detection; unexpected dialogs; recovery to known states; distinguish failed from delayed-success actions; prevent duplicate/unsafe retries; record recovery decisions.
- **Dependencies:** Improves Phases 4 and 15 (and earlier).
- **3a Portability (ADR-ME-009):** recovery behavior must distinguish device-specific limitations from general exploration failures.
- **3b Engine strategy (ADR-ME-015):** recovery must include releasing the device-scoped session lock and cleaning engine daemons/forwards (e.g. `mobilecli`), and must be compared across engines.
- **Acceptance:** Controlled failure tests show improved recovery and selector reliability without uncontrolled retries or duplicate actions.
- **Validation:** Fault-injection tests. **Evidence:** `actions/`, `logs/`.

## 2. Objective in simple words
When something goes wrong (a screen is slow, a control cannot be found uniquely, the app crashes or hangs, a dialog appears, the link to the device drops), ME should (a) notice, (b) say exactly what kind of problem it is, (c) do only what is safe, and (d) write down what it decided and why. The central rule: **a failed or uncertain action is never sent twice on a guess.** Recovery means getting back to a screen ME has verified; it does not mean replaying the action that may already have happened.

## 3. What will be built and how it will be used
1. A **failure classifier** (script): turns raw errors and observations into named classes (link drop before send / after confirmed delivery / unknown delivery; stale or ambiguous or missing control; process died; app not responding; unexpected dialog; no progress; device-specific limitation vs general failure).
2. A **retry policy** (script, external JSON, application-independent): which action classes may be retried, how often, and under which verified conditions. Default: only read-only observations.
3. A **delivery ledger** (script): every action gets an id and one of `not_attempted | delivered | unknown_delivery`; the executor refuses to send an action id whose status is anything but `not_attempted`.
4. **Late-effect observation** (script): after an unknown delivery, read-only observation for a bounded window classifies `effect_observed` (delayed success), `effect_absent`, or `indeterminate`. Nothing is re-sent.
5. **Verified re-entry** (script): returns to a known screen only through owner-listed safe steps (the `retry.safe_reentry` field that already exists in the run authorization), verifying the screen fingerprint after each step.
6. **Selector reliability** (script, derived and offline): per recorded control, how often it bound, was ambiguous, or was missing across existing runs; which binding basis was used (resource id, key, description, label); a ranked list of stable identifiers. Output is a report and amendment proposals, never an automatic change.
7. **Recovery decision records** (`recovery/decisions.jsonl` beside `actions/` and `logs/`): trigger, class, options considered, option chosen, authority (policy or owner), result.
Usage: automatically inside `qa run` and exploration (records and refusals), plus two read-only commands (selector reliability report; recovery report of a run). Nothing new is required of the agent for a normal run; the agent reads the records and proposes.

## 4. Requirement-to-implementation mapping
| Roadmap item | Exists today (reuse) | New in Phase 16 |
|---|---|---|
| Bounded retries | read-only observation retry, at most 1 per request and 2 per run (`me_testrun.py`); `LINK_RETRIES = 3` for read-only agent calls with tunnel re-open (`me_agent.py`); `reconnect_tunnel/reconnect_session` (`ui_appium.py`) | one shared policy file and one function deciding eligibility, used by runner, agent and explorer; per-class limits and a global cap, all recorded |
| Stale/ambiguous selector detection | `_bind` statuses `bound`, `ambiguous`, `not_found` with cause hint; surface binding with conflict rule | add `stale` (recorded key present in an earlier capture, absent or changed in the current hierarchy, with the family context) as a distinct record with candidates and evidence |
| Selector reliability tracking | none | offline derivation from existing run records into a reliability report |
| Prefer stable IDs | binding basis already recorded (recorded key, identity attributes) | rank bases by observed reliability; propose preferred basis as an amendment (new case revision, owner approval) |
| Crash/stall/disconnect detection | crash buffer and filtered logcat in device runs; process and foreground verification; transport failure classes before/after/unknown delivery; command timeouts; heartbeat | explicit detectors for process death (pid change), no-progress stall, foreground loss, link drop; each emits a classified record |
| Unexpected dialogs | dialog assessment and `DIALOG_KINDS` in exploration; permission dialogs guarded by the permission policy | QA runner detects an unexpected dialog in front of a case, classifies it, never answers it unless the permission policy already covers it, ends `blocked` with evidence |
| Recovery to known states | exploration restore (Back, activate, replay of the recorded path); agent compound restore; `retry.safe_reentry` in the authorization (currently empty) | verified re-entry for QA under owner-listed steps; each step verified by fingerprint; failure ends the case `blocked`, never loops |
| Failed vs delayed-success | `unknown_delivery`, read-only observation | late-effect observation classes (above) |
| Prevent duplicate/unsafe retries | unknown delivery never replayed (Phase 15); dependents blocked | delivery ledger with refusal at the send point; idempotency classes per action kind (Back is not idempotent; `activate` is) |
| Record recovery decisions | run records, audit logs | `recovery/decisions.jsonl` and a per-run recovery section in the report |
| 3a Portability | `engine.supports(...)`, platform inventory, scroll capability states | every failure record carries `scope`: `device_specific` (capability or platform evidence), `general`, or `unknown`; `unknown` is the default; never inferred without evidence |
| 3b Engine strategy | run lock, heartbeat, lease-bound termination, stale-owner reaping (`me_runner.py`); Appium daemon and tunnel ownership | recovery verifies the lock released and run-owned daemons and forwards cleaned; cross-engine comparison limited to what is installed and runnable (decision D5) |
| Acceptance | | measurable criteria in section 9 |

## 5. Reuse list
`me_testrun.py` (binding, delivery states, ack protocol, observation retry, accounting), `me_runner.py` (lock, heartbeat, reaping), `ui_appium.py` (reconnect), `me_agent.py` and `me_dfs.py` (restore, dialog assessment, link recovery), `me_permissions.py` (permission policy: the only place a dialog may be answered), `me_lifecycle.py` (guarded launch/stop; no recovery step uses reset, reinstall, clear or force-stop), `qa compare`, the ledger and allowance model, `me_privacy.py` and `me_redact.py`, the simulated engine (`me_sim.py`) for fault injection, and the Phase 15 offline harness (`tests/phase15`).

## 6. Agent versus script responsibilities
- **Scripts decide:** classification, retry eligibility, ledger refusals, late-effect classification, re-entry verification, candidate computation for selectors, reliability statistics, records. Same inputs give the same outputs.
- **The agent:** reads the recovery records; in agent-led exploration chooses among the recovery options the policy permits; proposes selector amendments with the evidence; prepares authorization files and asks the owner. The agent never decides a verdict, never resends an unknown-delivery action, never approves its own amendments, never extends a retry budget.
- **The owner:** approves amended case revisions, lists safe re-entry steps in an authorization, authorizes fault injection and every live run.

## 7. Binding assistance and recovery boundaries
- **QA run time:** no healing. Ambiguous, stale or missing control means `blocked` with candidates and evidence recorded. A better binding is a proposal (a new case revision with a new hash and its own approval); an approval of the old revision never transfers.
- **Exploration (no verdict):** the agent may choose among scored candidates; the choice and its basis are recorded.
- **Never allowed in recovery (unchanged from `evidence-and-recovery.md`):** force-stop, clear data, install, uninstall, reset, emulator control, network or tunnel configuration change, answering a dialog outside the permission policy, text input.
- **Allowed only when listed in the run authorization:** Back, activate or launch used as verified re-entry steps; each counted in the accounting.

## 8. Delivery uncertainty, retries and safe re-entry
| Delivery status | Meaning | May ME retry the same action? | What may follow |
|---|---|---|---|
| `not_attempted` (refused or failed before anything reached the device, proven) | nothing happened | yes, within the policy limit, after re-verifying device, session, foreground and screen | normal continuation |
| `delivered` (confirmed) | it happened | no | continue; failure after delivery is assessed from observations |
| `unknown_delivery` | cannot tell | **never** | read-only late-effect observation; classify; stop dependents; optional verified re-entry to a known screen (new steps, not a replay) only if the authorization lists it and the case's declared effect permits; otherwise the case ends `inconclusive` |
- Read-only observations (hierarchy, screenshot, status, permission inventory): bounded retry after a verified reconnect (existing rule, now in the shared policy).
- **Recovery vs replay:** recovery establishes a verified state (for example, reach the known screen by Back and check its fingerprint); replay re-sends the original effect. Only recovery is ever permitted; replay never is. A recovered case can continue only if its start condition is re-verified; the unknown action stays recorded as unknown and its dependents stay blocked (the Phase 15 prerequisite rule remains).
- A global cap per run and per case applies; an exhausted budget ends the case, it does not widen.

## 9. Acceptance criteria (measurable)
1. Across the fault matrix, **0 duplicate sends** of any action id (ledger refusal count recorded) and 0 retries outside the permitted classes.
2. Each injected fault produces the expected class, decision and outcome; re-entry restores a fingerprint-verified known state or ends `blocked`/`inconclusive` with evidence.
3. "Improved" is measured against Phase 15 behavior on the same faults (recorded baseline: infrastructure failures end `inconclusive` or `blocked` without a late-effect classification or re-entry): the new run must classify delayed success vs failure where the baseline could not, with no increase in delivered actions.
4. Selector reliability: the report reproduces known cases from existing evidence (ambiguous or keyless controls found in recorded runs; the 3 apps' bindings) with every statistic traceable to run files.
5. The phase makes no claim about the cause of host-link connection resets or the intermittent NIA stop behaviour (both unresolved, Phase 15 qualifications); it may add evidence collection (decision D8).

## 10. Authorization, privacy, application independence
- **Authorization:** classification and records need none (offline). Any live recovery step needs its own owner instruction, single-use authorization listing the exact safe re-entry steps, per-purpose allowance, preflight/attempt/delivery counters kept apart, and hashes recorded before device contact. Live fault injection is authorized separately per fault and per app; no allowance carries over.
- **Privacy:** records are structural (classes, ids, hashes, counts), no application values; raw captures, hierarchies and screenshots stay sensitive source evidence; derived-file scans stay heuristic; new evidence goes to new directories (owner-only), sealed runs are never edited, corrections are derived copies.
- **Application independence (ADR-ME-021):** no target-specific names, selectors or screens in scripts or the skill; thresholds and limits in an external policy file (`setup/policies/recovery-policy.generic.json`); per-app facts only in run evidence and owner-supplied configuration. UI design stays unspecified.

## 11. Focused multi-app validation plan
| Layer | Apps | Method | Reported per app |
|---|---|---|---|
| Offline, simulated engine with scripted faults | none needed | fault matrix: link drop before send; drop after confirmed delivery; drop with unknown delivery; stale selector; ambiguous selector; missing control; process death; not-responding dialog; unexpected dialog; no-progress stall; double-send attempt; budget exhaustion; stale lock | n/a |
| Offline, recorded evidence | wdiodemoapp, Now in Android, AuthLab | selector reliability and stale/ambiguous detection derived from existing runs and captures | offline: yes/no |
| Live, controlled faults on app fixtures we own | AuthLab, ScrollLab, HoldLab (fixtures; a fixture result is not proof for real apps) | owner-authorized faults that do not touch SSH, tunnel or network configuration | live exercised / unavailable |
| Live, real apps | wdiodemoapp, Now in Android | at most one authorized observation each (for example an unexpected-dialog or stale-selector detection on an unchanged build), only if the owner wants it | live exercised / untested |
Each app gets its own status (offline, live, exercised, unavailable, untested); nothing is generalized from a fixture. No broad regression campaign; focused checks of affected suites only.

## 12. Proposed files
- New: `mobile-explorer/scripts/me_recovery.py` (classifier, policy loader, delivery ledger, late-effect classification, decision records); `mobile-explorer/scripts/me_selectors.py` (reliability derivation, stale detection helpers); `mobile-explorer/reference/recovery.md` (selectively loaded, one INDEX row); `setup/policies/recovery-policy.generic.json`; `tests/phase16/test_recovery_offline.py`; `setup/PHASE16_SCOPE.md` (after approval).
- Changed (hooks only): `me_testrun.py`, `me_agent.py`/`me_dfs.py` (use the shared policy), `me.py` (two read-only commands and wiring), `reference/INDEX.md`, `tests/run_offline.py`, `tests/README.md`.
- `SKILL.md` stays at or under 100 lines (one routing row, compressed elsewhere); no change to the skill's routing for other tasks.

## 13. Decisions needed from the owner (recommendation first)
1. **Scope order.** Recommended: QA execution first (delivery ledger, classification, late-effect, selector reliability), exploration/agent second inside the same phase using the same policy. Alternative: both together.
2. **Run-time recovery in QA.** Recommended: detection, classification, late-effect observation and records by default; verified re-entry only when the authorization lists the steps. Alternative: records only, no re-entry.
3. **Locator healing.** Recommended: proposals only (new case revision, owner approval), never at run time in QA.
4. **Live fault injection.** Recommended: fixtures only, per-fault authorization; real apps optional, one observation each. Which faults may be injected live (process kill of a fixture app counts as a device action and needs your explicit authorization)?
5. **Engine comparison (ADR-ME-015).** Recommended: compare recovery primitives and capabilities across the three engines by offline fault scripts and capability probes; live comparison only for Appium unless you authorize more.
6. **Selector reliability storage.** Recommended: derived reports under a new run directory per derivation; no persistent global database.
7. **Counter wording.** Option: add an `actions_by_kind` breakdown beside `actions_delivered` and `gestures_delivered` (additive, sealed runs unchanged) to prevent the "0 gestures with taps" ambiguity found at Phase 15 closure. Recommended: yes, as a small additive change; not scheduled until you say so.
8. **Unresolved Phase 15 items.** Recommended: add evidence collection only (per-request transport timing, stop-verification poll evidence) without claiming causes; no investigation run without your instruction. Alternative: leave untouched.
9. **Late-effect window.** Default proposal: read-only observation for up to 20 s at 2 s intervals; configurable in the policy file.
10. **Budgets.** Proposal: observation retry stays 1 per request and 2 per run; no retry class beyond read-only without your approval of that class.

No code will be written until you answer these and approve a scope.
