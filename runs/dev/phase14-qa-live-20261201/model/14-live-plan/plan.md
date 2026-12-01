# QA plan (offline, read-only; plans, not results)

Every case below is a PLAN. None was executed; none is marked passed, failed or covered.

## Read this first
- these are plans, not results: no case was executed and none is marked passed, failed or covered
- an observed expectation is not specification-backed and not automatically correct product behaviour
- priority, evidence confidence and execution risk are separate assessments
- no device, host or network was touched; no protected evidence was opened; no credential, typed value or token is copied
- Phase 13 reports are qualified review input only, never proof of a vulnerability
- plans and metadata can be sensitive: review before sharing; not claimed safe to share

## Deterministic findings (always shown; an agent review cannot remove or downgrade them)
- [warning] LED-CANDIDATE-DOMINATES: 13 of 24 controls items of me.fixture.authlab only have a candidate entry with an unknown expected result
- [warning] STATE-CHANGE-NO-CLEANUP: 2 of 3 possibly state-changing cases have no evidenced cleanup
- [warning] LED-CANDIDATE-DOMINATES: 4 of 6 forms_fields items of me.fixture.authlab only have a candidate entry with an unknown expected result

## Planning coverage ledger (dispositions only: nothing is tested or passed)
- controls: discovered 24, linked_to_planned_case 7, candidate_requiring_information 13, blocked 0, excluded_with_reason 4, unsupported 0, unaccounted 0
- forms_fields: discovered 6, linked_to_planned_case 2, candidate_requiring_information 4, blocked 0, excluded_with_reason 0, unsupported 0, unaccounted 0
- recorded_sequences: discovered 1, linked_to_planned_case 1, candidate_requiring_information 0, blocked 0, excluded_with_reason 0, unsupported 0, unaccounted 0
- states: discovered 4, linked_to_planned_case 4, candidate_requiring_information 0, blocked 0, excluded_with_reason 0, unsupported 0, unaccounted 0
- transitions: discovered 7, linked_to_planned_case 7, candidate_requiring_information 0, blocked 0, excluded_with_reason 0, unsupported 0, unaccounted 0
- workflows: discovered 1, linked_to_planned_case 1, candidate_requiring_information 0, blocked 0, excluded_with_reason 0, unsupported 0, unaccounted 0
- unaccounted items are defects and appear in findings; the full ledger is in ledger.jsonl

## Journeys (workflow-first)
- {"recorded_sequence": 1}; no inferred candidate workflow was generated: a journey needs recorded evidence of an ordered sequence (a recorded workflow, or consecutive performed actions with state continuity)

## Counts
- cases: 48 (executed: 0; covered by execution: 0)
- by status: {"candidate": 37, "ready_for_review": 11}
- by expectation source: {"observed": 10, "observed+specification_supplied": 1, "unknown": 37}
- expectation review required: 48; cleanup unknown: 47
- priority tiers: {"P1": 7, "P2": 26, "P3": 15}; evidence confidence: {"high": 11, "low": 37}; execution risk: {"high": 4, "low": 42, "medium": 2}
- coverage gaps: 7; occurrences reconciled into existing cases: 0
- counted separately: {"candidates_by_kind": {"candidate_untested_action": 13, "form_input_candidate": 24}, "coverage_gaps": 7, "permission_cases": 0, "recorded_input_cases": 2, "recorded_sequence_cases": 1, "state_changing_operation_cases": 2, "transition_cases": 7, "workflow_cases": 1}
- cleanup by source: {"observed": 1, "unknown": 47}; open approval conditions: {"a possibly state-changing operation has no evidenced cleanup": 2, "a specification or source-derived expectation or cleanup is a proposal not yet reviewed by the owner": 1, "cleanup is unknown": 47, "the cleanup left measured file-level or system-state differences: account-level restoration is not complete restoration": 1, "the cleanup link rests on free-text action reasons: declared, not verified": 1, "the effect of the linked cleanup is confirmed by a visible message only (the stored value is not verified)": 1, "the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct": 10}
- the case total is a count of PLAN ENTRIES, not of unique application features: a typed action is both a Q1 transition and a Q2 recorded input, a workflow step is also a Q1 transition, and a candidate is not coverage; cases_overlapping_another_rule_or_case says how many entries share a performed action with another entry (11 entries overlap another entry)

## Q1: testable screens and transitions (recorded transitions; untested candidate actions)
(20 cases)

### Q1-077554f28217c733 [ready_for_review] From the MainActivity screen, tap 'Register' (Button): explorer outcome known_state [visible text: ['message', '<redacted:masked_password>'] -> ['Account created (local fixture)', 'Email', 'Password']] [state-changing: state changing suspected]
- scope: package me.fixture.authlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family 33ab4b14) as recorded in state S0003 of run me-20261201T002226-1e292a0d; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Register' (Button)
- Then: the explorer classified the result as 'known_state' (the MainActivity screen, screen family 0d76412f); visible change: between captures C0005 and C0006 the visible texts changed (3 removed, 3 added; control/text labels ['message', '<redacted:masked_password>'] replaced by ['Account created (local fixture)', 'Email', 'Password']; fingerprint layers differing: l1, l2, l3, content_outside); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'known_state' (a state-family classification) and visible change: between captures C0005 and C0006 the visible texts change
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup of a possibly state-changing operation is not recorded: returning to the starting screen does not undo a stored or server-side chang
- Needs: navigation, persistent_change; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's authorization for a possibly state-changing operation: it may create, change o
- Priority P1 (factors: auth_or_session, path_performed, state_changing); evidence confidence high; execution risk high
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct; a possibly state-changing operation has no evidenced cleanup
- Execution: not authorized (approval would not authorize it); also covered by Q3-2b67f285d4d358ff, Q3-a5bdb816a148696e

### Q1-07c66f2a8c088fc3 [ready_for_review] From the MainActivity screen, back 'BACK' (control): explorer outcome known_state [visible text: ['Account created (local fixture)', 'AuthLab registration', 'Back', 'Register', 'Registration'] -> ['AuthLab', 'Forgot password', 'Login', 'My bookings', 'Settings']]
- scope: package me.fixture.authlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family 0d76412f) as recorded in state S0002 of run me-20261201T002226-1e292a0d; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: back the control 'BACK' (control)
- Then: the explorer classified the result as 'known_state' (the MainActivity screen, screen family a083473e); visible change: between captures C0006 and C0007 the visible texts changed (6 removed, 8 added; control/text labels ['Account created (local fixture)', 'AuthLab registration', 'Back', 'Register', 'Registration'] replaced by ['AuthLab', 'Forgot password', 'Login', 'My bookings', 'Settings']; fingerprint layers differing: l1, l2, l3, content_outside); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'known_state' (a state-family classification) and visible change: between captures C0006 and C0007 the visible texts change
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence high; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q3-2b67f285d4d358ff

### Q1-0e5fbf97d500f7bd [candidate] Candidate: from the MainActivity screen, tap 'My bookings' (Button) was offered but not performed in the recorded evidence
- scope: package me.fixture.authlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family a083473e)
- When: tap the control 'My bookings' (Button)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-31df9479ca937cf2 [ready_for_review] From the MainActivity screen, input '(label not copied)' (EditText): explorer outcome new_state [visible text: ['Email'] -> []]
- scope: package me.fixture.authlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family 0d76412f) as recorded in state S0002 of run me-20261201T002226-1e292a0d; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: input the control '(label not copied)' (EditText)
- Then: the explorer classified the result as 'new_state' (the MainActivity screen, screen family 33ab4b14); visible change: between captures C0003 and C0004 the visible texts changed (1 removed, 1 added; control/text labels ['Email'] replaced by []; fingerprint layers differing: l1, l2, l3, content_outside); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'new_state' (a state-family classification) and visible change: between captures C0003 and C0004 the visible texts changed 
- Test data: a synthetic marker value or an account reference as defined for the test (never a stored credential)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P1 (factors: auth_or_session, form_input, path_performed); evidence confidence high; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q2-278a67b6ad77c288, Q3-2b67f285d4d358ff, Q3-a5bdb816a148696e

### Q1-3c69f854087b2d8f [candidate] Candidate: from the MainActivity screen, tap 'Timeout 120 seconds' (Button) was offered but not performed in the recorded evidence
- scope: package me.fixture.authlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family 6d223b1a)
- When: tap the control 'Timeout 120 seconds' (Button)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-3f1bfc35f942d0a1 [ready_for_review] From the MainActivity screen, input '(label not copied)' (EditText): explorer outcome input_unverified [visible text: ['Password'] -> ['<redacted:masked_password>']]
- scope: package me.fixture.authlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family 33ab4b14) as recorded in state S0003 of run me-20261201T002226-1e292a0d; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: input the control '(label not copied)' (EditText)
- Then: the explorer classified the result as 'input_unverified' with no new screen recorded; visible change: between captures C0004 and C0005 the visible texts changed (1 removed, 1 added; control/text labels ['Password'] replaced by ['<redacted:masked_password>']; fingerprint layers differing: l2, l3, content_outside); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'input_unverified' (a state-family classification) and visible change: between captures C0004 and C0005 the visible texts c
- Test data: a synthetic marker value or an account reference as defined for the test (never a stored credential)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P1 (factors: auth_or_session, form_input, path_performed); evidence confidence high; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q2-c657da459fd5f275, Q3-2b67f285d4d358ff, Q3-a5bdb816a148696e

### Q1-60d2732013c295d6 [candidate] Candidate: from the MainActivity screen, tap 'Timeout 30 seconds' (Button) was offered but not performed in the recorded evidence
- scope: package me.fixture.authlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family 6d223b1a)
- When: tap the control 'Timeout 30 seconds' (Button)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-618f7d23fd8e489f [candidate] Candidate: from the MainActivity screen, tap 'Back' (Button) was offered but not performed in the recorded evidence
- scope: package me.fixture.authlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family 0d76412f)
- When: tap the control 'Back' (Button)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-69b8de4343223daf [candidate] Candidate: from the MainActivity screen, tap 'Forgot password' (Button) was offered but not performed in the recorded evidence
- scope: package me.fixture.authlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family a083473e)
- When: tap the control 'Forgot password' (Button)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-6c01acc3bfb60e75 [candidate] Candidate: from the MainActivity screen, tap 'Back' (Button) was offered but not performed in the recorded evidence
- scope: package me.fixture.authlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family 33ab4b14)
- When: tap the control 'Back' (Button)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-721f234aa81ca94e [candidate] Candidate: from the MainActivity screen, tap 'Back' (Button) was offered but not performed in the recorded evidence
- scope: package me.fixture.authlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family 6d223b1a)
- When: tap the control 'Back' (Button)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-8ad2a49f5dfe22fa [candidate] Candidate: from the MainActivity screen, tap 'Login' (Button) was offered but not performed in the recorded evidence
- scope: package me.fixture.authlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family a083473e)
- When: tap the control 'Login' (Button)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-8d6dccc8fca7364c [candidate] Candidate: from the MainActivity screen, back 'BACK' (control) was offered but not performed in the recorded evidence
- scope: package me.fixture.authlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family 33ab4b14)
- When: back the control 'BACK' (control)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-8f8e681d0fdc0d67 [candidate] Candidate: from the MainActivity screen, input '(label not copied)' (EditText) was offered but not performed in the recorded evidence
- scope: package me.fixture.authlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family 0d76412f)
- When: input the control '(label not copied)' (EditText)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-928177aa36d05042 [candidate] Candidate: from the MainActivity screen, tap 'Timeout 600 seconds' (Button) was offered but not performed in the recorded evidence
- scope: package me.fixture.authlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family 6d223b1a)
- When: tap the control 'Timeout 600 seconds' (Button)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-9b9f4a3957d0c634 [ready_for_review] From the MainActivity screen, tap 'Settings' (Button): explorer outcome new_state [visible text: ['AuthLab', 'Email', 'Forgot password', 'Login', 'My bookings'] -> ['AuthLab settings', 'Back', 'Forget test account', 'Session timeout: 600 seconds', 'Start over']]
- scope: package me.fixture.authlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family a083473e) as recorded in state S0001 of run me-20261201T002226-1e292a0d; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Settings' (Button)
- Then: the explorer classified the result as 'new_state' (the MainActivity screen, screen family 6d223b1a); visible change: between captures C0007 and C0008 the visible texts changed (9 removed, 8 added; control/text labels ['AuthLab', 'Email', 'Forgot password', 'Login', 'My bookings'] replaced by ['AuthLab settings', 'Back', 'Forget test account', 'Session timeout: 600 seconds', 'Start over']; fingerprint layers differing: l1, l2, l3, content_outside); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'new_state' (a state-family classification) and visible change: between captures C0007 and C0008 the visible texts changed 
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence high; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q3-2b67f285d4d358ff

### Q1-d3aee444f3b93609 [ready_for_review] From the MainActivity screen, tap 'Forget test account' (Button): explorer outcome no_change (same screen family) [visible text: ['message'] -> ['Test account forgotten']] [state-changing: state changing suspected]
- scope: package me.fixture.authlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family 6d223b1a) as recorded in state S0004 of run me-20261201T002226-1e292a0d; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Forget test account' (Button)
- Then: the explorer classified the result as 'no_change' with no new screen recorded; visible change: between captures C0008 and C0009 the visible texts changed (1 removed, 1 added; control/text labels ['message'] replaced by ['Test account forgotten']; fingerprint layers differing: l2, l3, content_outside); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'no_change' (a state-family classification) and visible change: between captures C0008 and C0009 the visible texts changed 
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup of a possibly state-changing operation is not recorded: returning to the starting screen does not undo a stored or server-side chang
- Needs: navigation, persistent_change; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's authorization for a possibly state-changing operation: it may create, change o
- Priority P2 (factors: path_performed, state_changing); evidence confidence high; execution risk high
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct; a possibly state-changing operation has no evidenced cleanup
- Execution: not authorized (approval would not authorize it); also covered by Q3-2b67f285d4d358ff

### Q1-e082b593c6dc941a [candidate] Candidate: from the MainActivity screen, back 'BACK' (control) was offered but not performed in the recorded evidence
- scope: package me.fixture.authlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family 6d223b1a)
- When: back the control 'BACK' (control)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-e42bc177cf47ae23 [candidate] Candidate: from the MainActivity screen, tap 'Start over' (Button) was offered but not performed in the recorded evidence
- scope: package me.fixture.authlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family 6d223b1a)
- When: tap the control 'Start over' (Button)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-e44d627e091599fe [ready_for_review] From the MainActivity screen, tap 'Sign up' (Button): explorer outcome new_state [visible text: ['AuthLab', 'Forgot password', 'Login', 'My bookings', 'Settings'] -> ['AuthLab registration', 'Back', 'Register', 'Registration']]
- scope: package me.fixture.authlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family a083473e) as recorded in state S0001 of run me-20261201T002226-1e292a0d; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Sign up' (Button)
- Then: the explorer classified the result as 'new_state' (the MainActivity screen, screen family 0d76412f); visible change: between captures C0002 and C0003 the visible texts changed (7 removed, 5 added; control/text labels ['AuthLab', 'Forgot password', 'Login', 'My bookings', 'Settings'] replaced by ['AuthLab registration', 'Back', 'Register', 'Registration']; fingerprint layers differing: l1, l2, l3, content_outside); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'new_state' (a state-family classification) and visible change: between captures C0002 and C0003 the visible texts changed 
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: auth_or_session, path_performed); evidence confidence high; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q3-2b67f285d4d358ff, Q3-a5bdb816a148696e

## Q2: forms and validation (editable fields; recorded inputs; generic input-category candidates)
(26 cases)

### Q2-06d44833830e0167 [candidate] Candidate: on the MainActivity screen, enter a 'special characters' value in the EditText 'input-email'
- scope: package me.fixture.authlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-email' (EditText)
- When: put a 'special characters' value into the field 'input-email'; put a value into the field 'input-password': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Login' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-email': a synthetic value of the category 'special characters' chosen by the test author (never a real credential); field 'input-password': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q2-1aae7318f28d9cab [candidate] Candidate: on the MainActivity screen, enter a 'special characters' value in the EditText 'input-reg-password'
- scope: package me.fixture.authlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-reg-password' (EditText)
- When: put a 'special characters' value into the field 'input-reg-password'; put a value into the field 'input-reg-email': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Register' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-reg-password': a synthetic value of the category 'special characters' chosen by the test author (never a real credential); the field matches a secret-field pattern; field 'input-reg-email': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q2-278a67b6ad77c288 [ready_for_review] On the MainActivity screen, enter a value in the EditText 'input-reg-email': recorded outcome new_state (navigation)
- scope: package me.fixture.authlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-reg-email' (EditText)
- When: type a value into 'input-reg-email' (data: the account reference acct-fixture-1 (rule account:reg-email; the value is never stored))
- Then: the recorded outcome was 'new_state' with effect 'navigation'
- Expected result sources: observed: recorded outcome 'new_state' with effect 'navigation'
- Test data: the account reference acct-fixture-1 (rule account:reg-email; the value is never stored)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input, account_use; authorization: the owner's authorization for the application, the device and the run (as for any executio; an approved test account and its scoped account policy (reference only)
- Priority P1 (factors: auth_or_session, form_input, path_performed); evidence confidence high; execution risk medium
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q1-31df9479ca937cf2

### Q2-2ea7d0ccbf802ba3 [candidate] Candidate: on the MainActivity screen, enter a 'empty' value in the EditText 'input-reg-password'
- scope: package me.fixture.authlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-reg-password' (EditText)
- When: put a 'empty' value into the field 'input-reg-password'; put a value into the field 'input-reg-email': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Register' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-reg-password': a synthetic value of the category 'empty' chosen by the test author (never a real credential); the field matches a secret-field pattern; field 'input-reg-email': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q2-41dc4d7d5a624090 [candidate] Candidate: on the MainActivity screen, enter a 'special characters' value in the EditText 'input-reg-email'
- scope: package me.fixture.authlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-reg-email' (EditText)
- When: put a 'special characters' value into the field 'input-reg-email'; put a value into the field 'input-reg-password': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Register' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-reg-email': a synthetic value of the category 'special characters' chosen by the test author (never a real credential); field 'input-reg-password': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q2-512afb5c8aa104e5 [candidate] Candidate: on the MainActivity screen, enter a 'empty' value in the EditText 'input-reg-email'
- scope: package me.fixture.authlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-reg-email' (EditText)
- When: put a 'empty' value into the field 'input-reg-email'; put a value into the field 'input-reg-password': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Register' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-reg-email': a synthetic value of the category 'empty' chosen by the test author (never a real credential); field 'input-reg-password': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q2-671f57ed6c155063 [candidate] Candidate: on the MainActivity screen, enter a 'wrong format' value in the EditText 'input-reg-email'
- scope: package me.fixture.authlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-reg-email' (EditText)
- When: put a 'wrong format' value into the field 'input-reg-email'; put a value into the field 'input-reg-password': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Register' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-reg-email': a synthetic value of the category 'wrong format' chosen by the test author (never a real credential); field 'input-reg-password': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q2-6ebfa23029229066 [candidate] Candidate: on the MainActivity screen, enter a 'wrong format' value in the EditText 'input-password'
- scope: package me.fixture.authlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-password' (EditText)
- When: put a 'wrong format' value into the field 'input-password'; put a value into the field 'input-email': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Login' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-password': a synthetic value of the category 'wrong format' chosen by the test author (never a real credential); the field matches a secret-field pattern; field 'input-email': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q2-7b05a1cbc9566138 [candidate] Candidate: on the MainActivity screen, enter a 'wrong format' value in the EditText 'input-reg-password'
- scope: package me.fixture.authlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-reg-password' (EditText)
- When: put a 'wrong format' value into the field 'input-reg-password'; put a value into the field 'input-reg-email': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Register' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-reg-password': a synthetic value of the category 'wrong format' chosen by the test author (never a real credential); the field matches a secret-field pattern; field 'input-reg-email': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q2-7f3d21a91c385b1b [candidate] Candidate: on the MainActivity screen, enter a 'empty' value in the EditText 'input-password'
- scope: package me.fixture.authlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-password' (EditText)
- When: put a 'empty' value into the field 'input-password'; put a value into the field 'input-email': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Login' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-password': a synthetic value of the category 'empty' chosen by the test author (never a real credential); the field matches a secret-field pattern; field 'input-email': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q2-86d252c27857fe63 [candidate] Candidate: on the MainActivity screen, enter a 'empty' value in the EditText 'input-email'
- scope: package me.fixture.authlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-email' (EditText)
- When: put a 'empty' value into the field 'input-email'; put a value into the field 'input-password': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Login' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-email': a synthetic value of the category 'empty' chosen by the test author (never a real credential); field 'input-password': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q2-88afff99896d153a [candidate] Candidate: on the MainActivity screen, enter a 'boundary length' value in the EditText 'input-reg-email'
- scope: package me.fixture.authlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-reg-email' (EditText)
- When: put a 'boundary length' value into the field 'input-reg-email'; put a value into the field 'input-reg-password': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Register' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-reg-email': a synthetic value of the category 'boundary length' chosen by the test author (never a real credential); field 'input-reg-password': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q2-8b6cfbbebb5eebc4 [candidate] Candidate: on the MainActivity screen, enter a 'wrong format' value in the EditText 'input-reg-email'
- scope: package me.fixture.authlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-reg-email' (EditText)
- When: put a 'wrong format' value into the field 'input-reg-email'; put a value into the field 'input-reg-password': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Register' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-reg-email': a synthetic value of the category 'wrong format' chosen by the test author (never a real credential); field 'input-reg-password': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q2-8f246364c69699d4 [candidate] Candidate: on the MainActivity screen, enter a 'wrong format' value in the EditText 'input-reg-password'
- scope: package me.fixture.authlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-reg-password' (EditText)
- When: put a 'wrong format' value into the field 'input-reg-password'; put a value into the field 'input-reg-email': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Register' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-reg-password': a synthetic value of the category 'wrong format' chosen by the test author (never a real credential); the field matches a secret-field pattern; field 'input-reg-email': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q2-9686de13b56c80fe [candidate] Candidate: on the MainActivity screen, enter a 'boundary length' value in the EditText 'input-reg-password'
- scope: package me.fixture.authlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-reg-password' (EditText)
- When: put a 'boundary length' value into the field 'input-reg-password'; put a value into the field 'input-reg-email': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Register' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-reg-password': a synthetic value of the category 'boundary length' chosen by the test author (never a real credential); the field matches a secret-field pattern; field 'input-reg-email': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q2-b8fe088281a607ff [candidate] Candidate: on the MainActivity screen, enter a 'boundary length' value in the EditText 'input-email'
- scope: package me.fixture.authlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-email' (EditText)
- When: put a 'boundary length' value into the field 'input-email'; put a value into the field 'input-password': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Login' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-email': a synthetic value of the category 'boundary length' chosen by the test author (never a real credential); field 'input-password': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q2-bb75d8de82164c00 [candidate] Candidate: on the MainActivity screen, enter a 'special characters' value in the EditText 'input-reg-password'
- scope: package me.fixture.authlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-reg-password' (EditText)
- When: put a 'special characters' value into the field 'input-reg-password'; put a value into the field 'input-reg-email': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Register' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-reg-password': a synthetic value of the category 'special characters' chosen by the test author (never a real credential); the field matches a secret-field pattern; field 'input-reg-email': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q2-be799bec01749984 [candidate] Candidate: on the MainActivity screen, enter a 'empty' value in the EditText 'input-reg-email'
- scope: package me.fixture.authlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-reg-email' (EditText)
- When: put a 'empty' value into the field 'input-reg-email'; put a value into the field 'input-reg-password': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Register' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-reg-email': a synthetic value of the category 'empty' chosen by the test author (never a real credential); field 'input-reg-password': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q2-bed1ddf4adbe6d2e [candidate] Candidate: on the MainActivity screen, enter a 'boundary length' value in the EditText 'input-reg-email'
- scope: package me.fixture.authlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-reg-email' (EditText)
- When: put a 'boundary length' value into the field 'input-reg-email'; put a value into the field 'input-reg-password': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Register' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-reg-email': a synthetic value of the category 'boundary length' chosen by the test author (never a real credential); field 'input-reg-password': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q2-c1a04e45cee6b222 [candidate] Candidate: on the MainActivity screen, enter a 'wrong format' value in the EditText 'input-email'
- scope: package me.fixture.authlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-email' (EditText)
- When: put a 'wrong format' value into the field 'input-email'; put a value into the field 'input-password': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Login' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-email': a synthetic value of the category 'wrong format' chosen by the test author (never a real credential); field 'input-password': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q2-c657da459fd5f275 [ready_for_review] On the MainActivity screen, enter a value in the EditText 'input-reg-password': recorded outcome input_unverified (input)
- scope: package me.fixture.authlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-reg-password' (EditText)
- When: type a value into 'input-reg-password' (data: the account reference acct-fixture-1 (rule account:reg-password; the value is never stored))
- Then: the recorded outcome was 'input_unverified' with effect 'input'
- Expected result sources: observed: recorded outcome 'input_unverified' with effect 'input'
- Test data: the account reference acct-fixture-1 (rule account:reg-password; the value is never stored)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input, account_use; authorization: the owner's authorization for the application, the device and the run (as for any executio; an approved test account and its scoped account policy (reference only)
- Priority P1 (factors: auth_or_session, form_input, path_performed); evidence confidence high; execution risk medium
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q1-3f1bfc35f942d0a1

### Q2-d3e89efb7e194dbb [candidate] Candidate: on the MainActivity screen, enter a 'boundary length' value in the EditText 'input-reg-password'
- scope: package me.fixture.authlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-reg-password' (EditText)
- When: put a 'boundary length' value into the field 'input-reg-password'; put a value into the field 'input-reg-email': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Register' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-reg-password': a synthetic value of the category 'boundary length' chosen by the test author (never a real credential); the field matches a secret-field pattern; field 'input-reg-email': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q2-d51d06b44a300bbb [candidate] Candidate: on the MainActivity screen, enter a 'special characters' value in the EditText 'input-reg-email'
- scope: package me.fixture.authlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-reg-email' (EditText)
- When: put a 'special characters' value into the field 'input-reg-email'; put a value into the field 'input-reg-password': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Register' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-reg-email': a synthetic value of the category 'special characters' chosen by the test author (never a real credential); field 'input-reg-password': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q2-d52f6ae2c589b746 [candidate] Candidate: on the MainActivity screen, enter a 'empty' value in the EditText 'input-reg-password'
- scope: package me.fixture.authlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-reg-password' (EditText)
- When: put a 'empty' value into the field 'input-reg-password'; put a value into the field 'input-reg-email': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Register' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-reg-password': a synthetic value of the category 'empty' chosen by the test author (never a real credential); the field matches a secret-field pattern; field 'input-reg-email': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q2-d6f335f1c2b2b9d0 [candidate] Candidate: on the MainActivity screen, enter a 'boundary length' value in the EditText 'input-password'
- scope: package me.fixture.authlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-password' (EditText)
- When: put a 'boundary length' value into the field 'input-password'; put a value into the field 'input-email': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Login' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-password': a synthetic value of the category 'boundary length' chosen by the test author (never a real credential); the field matches a secret-field pattern; field 'input-email': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q2-f66d1fa35a176746 [candidate] Candidate: on the MainActivity screen, enter a 'special characters' value in the EditText 'input-password'
- scope: package me.fixture.authlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-password' (EditText)
- When: put a 'special characters' value into the field 'input-password'; put a value into the field 'input-email': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Login' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-password': a synthetic value of the category 'special characters' chosen by the test author (never a real credential); the field matches a secret-field pattern; field 'input-email': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

## Q3: authentication and session (recorded workflows)
(2 cases)

### Q3-2b67f285d4d358ff [ready_for_review] Recorded sequence of 7 performed steps in run me-20261201T002226-1e292a0d: Sign up ... Forget test account [contains possibly state-changing steps]
- scope: package me.fixture.authlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.authlab is on the screen where the first recorded step started (screen family a083473e); the application and device state before the run are not recorded beyond that screen
- When: tap the control 'Sign up' (Button); input the control '(label not copied)' (EditText); input the control '(label not copied)' (EditText); tap the control 'Register' (Button); back the control 'BACK' (control); tap the control 'Settings' (Button); tap the control 'Forget test account' (Button)
- Then: each step ends as recorded (explorer outcome per step); no end-to-end business outcome is recorded for this sequence
- Expected result sources: observed: per-step explorer outcomes: new_state, new_state, input_unverified, known_state, known_state, new_state, no_change
- Test data: as for each step case (no values in the plan)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, persistent_change, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's authorization for possibly state-changing steps (navigation recovery does not 
- Priority P1 (factors: auth_or_session, path_performed, state_changing); evidence confidence high; execution risk high
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q1-077554f28217c733, Q1-07c66f2a8c088fc3, Q1-31df9479ca937cf2, Q1-3f1bfc35f942d0a1, Q1-9b9f4a3957d0c634, Q1-d3aee444f3b93609, Q1-e44d627e091599fe

### Q3-a5bdb816a148696e [ready_for_review] Workflow 'registration-live-20261201' (registration): repeat the 4 recorded step(s)
- scope: package me.fixture.authlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.authlab is on screen family a083473e (MainActivity) with authentication state anonymous; an approved test account is available by reference (never a credential value); the application starts on the signed-out home screen; no account exists (verified before the run by a read-only storage snapshot: 0 preference keys) [specification_supplied]
- When: [navigate] tap 'Sign up'; [workflow_step] input into the field 'input-reg-email' (data: account:reg-email, by reference; no value in the plan); [workflow_step] input into the field 'input-reg-password' (data: account:reg-password, by reference; no value in the plan); [submit] tap 'Register'
- Then: the final screen matches the recorded postconditions (see the expected result and its source)
- Expected result sources: observed: the recorded final screen showed: AuthLab registration; Account created (local fixture); recorded authentication state: unknown; specification_supplied: Contract transition 'register_ok': the application shows 'Account created (local fixture)' on the registration screen (a registration does n
- Test data: account reference acct-fixture-1 (approved: True); typed values are synthetic markers or references
- Cleanup (observed): perform the linked recorded cleanup actions: back 'BACK' (action A0005, recorded reason: Return to the home screen to reach Settings for the
- Needs: navigation, type_input, account_use, persistent_change; authorization: the owner's authorization for the application, the device and the run (as for any executio; an approved test account and its scoped account policy: credentials are supplied by enviro; the owner's authorization for possibly state-changing steps (navigation recovery does not 
- Priority P1 (factors: auth_or_session, form_input, path_performed, state_changing); evidence confidence high; execution risk high
- Review: expectation review required; review blockers: none; open approval conditions: the effect of the linked cleanup is confirmed by a visible message only (the stored value is not verified); the cleanup link rests on free-text action reasons: declared, not verified; the cleanup left measured file-level or system-state differences: account-level restoration is not complete restoration; a specification or source-derived expectation or cleanup is a proposal not yet reviewed by the owner
- Execution: not authorized (approval would not authorize it); also covered by Q1-077554f28217c733, Q1-31df9479ca937cf2, Q1-3f1bfc35f942d0a1, Q1-e44d627e091599fe

## Q4: permission-dependent behaviour (recorded permission states and dialogs; future authorization required)
(0 cases)

## Q5: error, empty and network-failure (wording signals; recorded error responses; network-failure candidates)
(0 cases)

## Q7: specification-only proposals from authoritative contract rows that no recorded run exercised (a proposal, not a performed workflow)
(0 cases)

## Coverage gaps and unsupported areas (nothing here means covered)
- **QG:05b02bdc981ee999** (forms not exercised) the editable field EditText 'input-password' of me.fixture.authlab was never typed into in the recorded evidence: validation behaviour is unobserved; to resolve: an authorized run that exercises the field
- **QG:48af68cd23a10dfd** (forms not exercised) the editable field EditText 'input-reg-email' of me.fixture.authlab was never typed into in the recorded evidence: validation behaviour is unobserved; to resolve: an authorized run that exercises the field
- **QG:4d7663ba6da255f1** (excluded actions) 4 offered actions of me.fixture.authlab on emulator-5556 were skipped (excluded by policy or safety, or unsupported); they are not planned as cases; to resolve: a policy that permits them, or an owner decision
- **QG:591ab7c356a742fa** (forms not exercised) the editable field EditText 'input-email' of me.fixture.authlab was never typed into in the recorded evidence: validation behaviour is unobserved; to resolve: an authorized run that exercises the field
- **QG:76703a4804178dce** (permission-dependent) the surface report holds no S4 permission facts (it read 0 permission records, 0 of them sensitive or dangerous; permission operation records are not part of the Phase 12 model, so a surface report carries them only when they are supplied with --permission-event): permission-dependent cases were not planned. This is missing input, not evidence that the application has no permission-dependent functionality; to resolve: a surface report built with the existing --permission-event pathway over the historical permission operation records, or permission inventories with sensitive or dangerous permissions
- **QG:c79e5ed271de268d** (forms not exercised) the editable field EditText 'input-reg-password' of me.fixture.authlab was never typed into in the recorded evidence: validation behaviour is unobserved; to resolve: an authorized run that exercises the field
- **QG:d7c9489a30e6019f** (unexplored areas) run me-20261201T002226-1e292a0d: result partial_unresolved_or_blocked; 0 unresolved scroll regions, 0 blocked frontiers, 13 pending frontier actions: parts of the application were not explored and no case describes their behaviour; to resolve: a further authorized exploration

## Tracing
`me.py qa trace --qa DIR --root ROOT --id ID` re-resolves a case's evidence and shows its expectation sources, qualifications and blockers.

