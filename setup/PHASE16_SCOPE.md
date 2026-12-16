# Phase 16 scope and evidence: Retry + Recovery + Locator Intelligence

**Status: IN_PROGRESS (2026-12-15).** Offline implementation and validation are done to the extent listed below; no live validation has been run; Phase 16 is NOT complete and Phase 17 is not started. Phase 15 is COMPLETE (DEC-163). Owner decisions for this phase: `PHASE16_PROPOSAL.md` section 11 as answered by the owner (order: shared foundation, QA integration, exploration integration; offline first; no device contact without a new instruction).

Terms used: **implemented** = code exists; **offline-tested** = a test of `tests/phase16` (suites `recovery16` (35 checks) and `cleanup16` (9 checks)) or a named regression suite passes; **live-demonstrated** = shown on a device (nothing in Phase 16 is); **retrospective** = computed from runs made before Phase 16 code existed (not an execution of that code).

## 1. Requirement-to-evidence table
| Original roadmap requirement (and owner decision) | Implementation | Offline validation | Live | State |
|---|---|---|---|---|
| Bounded retries; retry wording resolved (observation retry is not an action resend) | `me_recovery.py` policy `me.recovery-policy/1`, `Budgets` (append-only, locked), `_retry_eligible` in `me_testrun.py`, `AuditedEngine` read budget in `me_agent.py` | R1a, R4, R5a, R5c, R12b, R14 (budget mutants) | none | implemented, offline-tested |
| Prevent duplicate/unsafe retries; delivery ledger; intent before dispatch; crash is never "not attempted"; delivery state survives interruption | `DeliveryLedger` (fsync intent, reclassification on reopen, per-key attempt cap, file lock); `_gesture`, `_guarded_dispatch`, `RecordingEngine`, `AuditedEngine` | R2a, R2b, R3a (real `os._exit`), R3b (QA runner killed mid-tap), R5a (8 concurrent processes), R5b (torn lines), R6a, R6b, R14 | none | implemented, offline-tested |
| Failed vs delayed-success; late-effect observation 20 s / 2 s | `observe_late_effect`, `_after_unknown`, `_late_probe_ui` | R7a (clock-controlled), R7b | none | implemented, offline-tested |
| Recovery to known states; verified re-entry only through steps listed in the run authorization | `STEP_CATALOG` (back, activate_app, launch; each with operation, preconditions, effects, verification), `run_reentry`, `_maybe_reentry`; "activate" refused as ambiguous; steps carry no control/selector/value | R1b, R8a, R8b, R14 | none | implemented, offline-tested |
| Stale/ambiguous selector detection; no healing in QA | `stale` status, `classify_binding`, no substitution | R9a, R9c | none | implemented, offline-tested |
| Selector reliability tracking; prefer stable IDs | `me_selectors.py` (`qa reliability`: per binding basis counts, sample sizes, hashed labels, proposals never applied; identifier-kind ranking `resource_id > content_desc > text > label > class_only` by OBSERVED failure rate from QA binding attempts, minimum attempts per kind from the policy) | R11a, R11b, R18; retrospective reports (section 3) | none | implemented, offline-tested (the original roadmap says "prefer stable IDs", so ranking was required; added in the 2026-12-15 offline round) |
| Crash/stall/disconnect detection; unexpected dialogs | `classify_screen`, `TimingLog` (suspected stall), `app_state` (Appium) | R9b, R9c, R15 | `app_state` not live | implemented, offline-tested; process death only established through `app_state` (Appium) |
| Record recovery decisions | `DecisionLog` (`recovery/decisions.jsonl`), explorer decisions on both paths | R8b, R12a (graph and v1), R9c | none | implemented, offline-tested |
| 3a Portability: device-specific vs general | `scope` on every classification: `device_specific` only on a documented marker or the engine declaring no support; default `unknown` | R9b | none | implemented, offline-tested |
| 3b Engine strategy: session lock release, daemon/forward cleanup, comparison across engines | comparison: `PHASE16_ENGINE_COMPARISON.md`; cleanup: the existing `RunScope` mechanisms (Phase 0, EV-037) are unchanged | engines suite; R15 matrix; `cleanup16` K1-K9 (the real lock/reap/forward scripts run locally under a temporary HOME with a fake adb; real local processes for the identity rules) | none in Phase 16 | comparison done; cleanup (lock, marker-based reap, forwards, local identity-verified cleanup) validated offline in K1-K9 |
| `actions_by_kind` next to unchanged counters | `actions_by_kind` in results and summary | R10, qa-exec suite | none | implemented, offline-tested |
| Exploration integration, graph explorer AND supported v1 path | `RecordingEngine` + `ExplorationRecovery` in `make_explorer` for both; `_rdecide` in both explorers | R12a | none | implemented, offline-tested |
| Agent-led integration | `AuditedEngine(recovery=...)`, `AgentSession` | R12b, agent suite | none | implemented, offline-tested |
| Privacy of recovery records | scrub hook, no engine message for text entry | R13 | none | implemented, offline-tested |
| Negative controls / mutants | `t_mutants_are_detected` (7 mutants plus 2 integration mutants) | R14: every mutant is caught | n/a | offline-tested |
| Fault-injection validation (original "Validation") | simulated faults (R3, R5, R6, R7, R8); fault authorization hardened (`me.fault-authorization/1`, separate file, default policy refuses every package) and `qa fault-signal` | R16a, R16b, K3, K9; Appium request rule on real local sockets R15a/R15b | **not run** (live package proposed) | PENDING live |
| Cross-run handling of unknown delivery (owner clarification) | `scan_unresolved`, `qa unresolved`, `_prior_unresolved_gate`, `recovery.prior_unresolved` decisions | R17 | none | implemented, offline-tested |
| Cleanup of interrupted runs (PID reuse, ownership) | `me_cleanup.py`, `qa cleanup-plan`, `qa cleanup-run`, `recovery/resources.jsonl` | K1, K2, K3, K9 | none | implemented, offline-tested |

## 2. Regression results (exact)
- **First full run of the previous round** (`tests/run_offline.py --all`, before the final fixes): 25 suites, **483 tests passed, 2 failed** (24 suites passed; the skill suite 28 passed, 2 failed: T1 module list lacked `me_cleanup.py`, T3 promoted `me_runner.py` differed from its baseline because I had edited it). Both failures were mine.
- **Reruns after those fixes:** skill 30/30, cleanup16 9/9, recovery16 33/33, qa-exec 50/50.
- **This round** (code changed after those reruns: gate rewrite and relevance rule, no-session path, ranking `unknown`): recovery16 35/35 in isolation, then one complete run after the last code edit: `--all`, **25 of 25 suites passed, 487 of 487 tests, 0 failed**: skill 30, lifecycle 31, state 15, state-followup 11, dfs 15, requirements 13, followup 5, engines 9, recovery 6, agent 35, report 10, platform 9, permissions 28, workflow 20, network 14, capture 26, export 4, storage 15, static 23, model 18, surface 16, qa 40, qa-exec 50, recovery16 35, cleanup16 9. Documents edited after that run: package, scope, one example JSON (no code). Tests use local processes, local sockets and temporary directories only; no device, host or network.

## 3. Reports from existing authorized evidence (retrospective)
`runs/dev/phase16-evidence-20261215/` (README there): per application AuthLab, Now in Android, wdiodemoapp, `reliability/` (new Phase 16 code over old runs) and `recovery-retrospective/` (recorded results of old runs; the Phase 16 recovery code did not execute in them). WTCrew excluded; the unauthorized NIA replacement run excluded.
Observed in those runs (counts of the listed runs only, not reliability claims): AuthLab 56 recorded attempts in 15 runs, 0 locator failures, 1 unknown delivery; NIA 61 attempts in 30 runs, 2 locator failures (1 disagrees, 1 not found), 1 unknown delivery, 1 observation unavailable; wdiodemoapp 636 attempts in 52 runs, 2 locator failures, 2 unknown deliveries, 2 observation unavailable. Amendment proposals (NIA 2, wdiodemoapp 1) are proposals only; nothing was changed.

## 4. Reconciliation of the remaining items against the original roadmap (2026-12-15)
Kept apart: **implementation defects** (found and fixed by tests this round), **missing validation** (closed offline; live still missing), **unsupported capabilities** (not defects), **ordinary artifacts**.
| Item | Class | Resolution |
|---|---|---|
| Identifier-kind ranking (roadmap: prefer stable IDs) | missing implementation (required) | implemented and tested (R18); ranking only from QA binding attempts, observed rates, `min_attempts` 5 per kind, never a general stability claim |
| 3b session-lock, ownership, daemon, forward cleanup | missing validation | K4-K8 run the real scripts locally: exclusive lock, owner-only release and heartbeat, ambiguous metadata fails closed, stale takeover only with expired lease and only the dead run's marked processes and exact forward lines, foreign devices/malformed descriptors refuse before anything is touched |
| Cleanup identity (PID reuse) | implementation defect (none recorded before; no PID-based cleanup existed for interrupted runs) | `me_cleanup.py`: boot id, start time, command line, user, run directory and marker verified before any signal (K1, K2) |
| Appium proof of non-dispatch | implementation defect (the first rule looked at one message only; text entry could retype through a fallback after a transport failure) | request-level log; one connection per request; fallback only after an answered 404/405/501 (R15a, R15b on real local sockets) |
| Fault window in the run authorization | implementation defect (a fault could be named by an ordinary authorization) | removed; separate fault authorization bound to fixture package/device/build/case/step/stage (R16a, R16b) |
| Cross-run unknown delivery | missing behaviour | scan, surface, block, explicit decision (R17) |
| Torn line swallowing the next record; check-then-write race; interrupted re-entry step escaping; engine messages in ledger reasons | implementation defects found earlier in this phase by tests | fixed, tested |
| Gate decided only after the engine session was open; precondition resolved any earlier uncertainty | implementation defects found in the 2026-12-15 review | gate-only runs now start no scope, lock, tunnel, engine or device call (R17c); decisions are class-relevant (R17b); an unestablished effect is never resolved by a precondition |
| Identifier ranking counted rows with an unidentifiable control as `class_only` | implementation defect found when deriving reports over existing runs | such rows are `unknown` and never ranked (R18); new derived reports in `runs/dev/phase16-evidence-20261215b-ranking/` |
| Unrelated cases blocked by an earlier run's unresolved action | implementation defect found this round by R17 | the gate no longer marks the application state uncertain for unrelated cases |
| `.lock` files in `recovery/` | ordinary artifact | not a defect |
| Maestro / Mobile MCP cannot prove non-dispatch | unsupported capability | every failure stays unknown |
| `app_state` Appium only | unsupported capability elsewhere | reported as not established |

**Open (kept apart):**
- Implementation: none known that is not covered by a test, but no Phase 16 guarantee has been shown live (G1). Remote cleanup after a killed run depends on the Phase 0 takeover and is validated only against its real scripts run locally.
- Historical limitations (unchanged): connection-reset cause unestablished; intermittent NIA stop unresolved; Phase 15 qualifications (`PHASE15_SCOPE.md` section 26). (A ScrollLab no-movement defect is NOT open: that was the historical area-origin result of Phase 15 section 13.2, fixed by the element-origin default and recorded as pass in section 20.3; an earlier sentence in this phase quoted the historical text by mistake, see `PHASE16_LIVE_VALIDATION_PACKAGE.md` section 7.)
- External inputs: owner approval of live items, cases and authorizations (`PHASE16_LIVE_VALIDATION_PACKAGE.md`).
- The remaining gaps are NOT accepted: only the owner can accept them.

## 5. Regression results
See section 2 and `Implementation_log.md` IMP-161, IMP-162.
