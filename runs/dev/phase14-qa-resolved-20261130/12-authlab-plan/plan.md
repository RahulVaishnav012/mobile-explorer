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
- [warning] STATE-CHANGE-NO-CLEANUP: 1 of 2 possibly state-changing cases have no evidenced cleanup
- [warning] NO-JOURNEY: no workflow record or recorded sequence of me.fixture.netlab supports an ordered journey: planning is per transition only (no journey was invented)
- [warning] LED-CANDIDATE-DOMINATES: 8 of 12 controls items of me.fixture.netlab only have a candidate entry with an unknown expected result
- [warning] LED-CANDIDATE-DOMINATES: 22 of 38 controls items of me.fixture.authlab only have a candidate entry with an unknown expected result
- [info] SEQUENCE-FRAGMENTS: 1 chain(s) of performed actions are shorter than the minimum sequence length and are planned per transition only

## Planning coverage ledger (dispositions only: nothing is tested or passed)
- controls: discovered 50, linked_to_planned_case 13, candidate_requiring_information 30, blocked 0, excluded_with_reason 7, unsupported 0, unaccounted 0
- forms_fields: discovered 5, linked_to_planned_case 2, candidate_requiring_information 3, blocked 0, excluded_with_reason 0, unsupported 0, unaccounted 0
- network_endpoints: discovered 2, linked_to_planned_case 0, candidate_requiring_information 2, blocked 0, excluded_with_reason 0, unsupported 0, unaccounted 0
- recorded_sequences: discovered 3, linked_to_planned_case 3, candidate_requiring_information 0, blocked 0, excluded_with_reason 0, unsupported 0, unaccounted 0
- states: discovered 13, linked_to_planned_case 13, candidate_requiring_information 0, blocked 0, excluded_with_reason 0, unsupported 0, unaccounted 0
- transitions: discovered 24, linked_to_planned_case 24, candidate_requiring_information 0, blocked 0, excluded_with_reason 0, unsupported 0, unaccounted 0
- workflows: discovered 3, linked_to_planned_case 3, candidate_requiring_information 0, blocked 0, excluded_with_reason 0, unsupported 0, unaccounted 0
- unaccounted items are defects and appear in findings; the full ledger is in ledger.jsonl

## Journeys (workflow-first)
- {"recorded_sequence": 3}; no inferred candidate workflow was generated: a journey needs recorded evidence of an ordered sequence (a recorded workflow, or consecutive performed actions with state continuity)

## Counts
- cases: 76 (executed: 0; covered by execution: 0)
- by status: {"candidate": 48, "ready_for_review": 28}
- by expectation source: {"inferred": 2, "observed": 22, "observed+specification_supplied": 4, "unknown": 48}
- expectation review required: 76; cleanup unknown: 70
- priority tiers: {"P1": 8, "P2": 27, "P3": 41}; evidence confidence: {"high": 1, "low": 50, "medium": 25}; execution risk: {"high": 3, "low": 66, "medium": 7}
- coverage gaps: 20; occurrences reconciled into existing cases: 24
- counted separately: {"candidates_by_kind": {"candidate_network_failure": 2, "candidate_untested_action": 28, "form_input_candidate": 20}, "coverage_gaps": 20, "permission_cases": 0, "recorded_input_cases": 2, "recorded_sequence_cases": 3, "state_changing_operation_cases": 2, "transition_cases": 18, "workflow_cases": 3}
- cleanup by source: {"inferred": 3, "observed": 1, "specification_supplied": 2, "unknown": 70}; open approval conditions: {"a possibly state-changing operation has no evidenced cleanup": 1, "a specification or source-derived expectation or cleanup is a proposal not yet reviewed by the owner": 6, "cleanup is unknown": 70, "evidence is not integrity-verified (unsealed or unverified seal)": 3, "identity or attribution is qualified": 47, "the cleanup link rests on free-text action reasons: declared, not verified": 1, "the effect of the linked cleanup is confirmed by a visible message only (the stored value is not verified)": 1, "the effect of the linked setup is confirmed by a visible message only (the stored value is not verified)": 1, "the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct": 22, "the expected result is a source deduction, not an explicit specification row": 2, "the setup link rests on free-text action reasons: declared, not verified": 1}
- the case total is a count of PLAN ENTRIES, not of unique application features: a typed action is both a Q1 transition and a Q2 recorded input, a workflow step is also a Q1 transition, and a candidate is not coverage; cases_overlapping_another_rule_or_case says how many entries share a performed action with another entry (27 entries overlap another entry)

## Q1: testable screens and transitions (recorded transitions; untested candidate actions)
(46 cases)

### Q1-0f6542140c51d755 [candidate] Candidate: from the MainActivity screen, back 'BACK' (control) was offered but not performed in the recorded evidence
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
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

### Q1-12b6e38d4f1fc4d5 [candidate] Candidate: from the MainActivity screen, back 'BACK' (control) was offered but not performed in the recorded evidence
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family 8f5dc971)
- When: back the control 'BACK' (control)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-137a1748a898dbdf [ready_for_review] From the MainActivity screen, tap 'Logout' (Button): explorer outcome known_state [state-changing: state changing suspected]
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family f1b10503) as recorded in state S0003 of run me-20261113T050149-a8fa9d38; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Logout' (Button)
- Then: the explorer classified the result as 'known_state' (the MainActivity screen, screen family a083473e); visible change: no visible comparison is possible (capture timestamps have one-second resolution and capture C0011 falls in the same second as the action, so its order relative to the action is not established); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'known_state' (a state-family classification) and visible change: no visible comparison is possible (capture timestamps hav
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup of a possibly state-changing operation is not recorded: returning to the starting screen does not undo a stored or server-side chang
- Needs: navigation, persistent_change; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's authorization for a possibly state-changing operation: it may create, change o
- Priority P2 (factors: path_performed, state_changing); evidence confidence medium; execution risk high
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct; a possibly state-changing operation has no evidenced cleanup
- Execution: not authorized (approval would not authorize it); also covered by Q3-549b5ddaa7156b1e

### Q1-239eb5dbaad6f5b2 [candidate] Candidate: from the MainActivity screen, tap 'Start over' (Button) was offered but not performed in the recorded evidence
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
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

### Q1-2d81c79bac1b9139 [candidate] Candidate: from the MainActivity screen, tap 'HTTPS POST item' (Button) was offered but not performed in the recorded evidence
- scope: package me.fixture.netlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.netlab is on the MainActivity screen (screen family e0ad6d29)
- When: tap the control 'HTTPS POST item' (Button)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-3255fc1f9d8a5d97 [ready_for_review] From the MainActivity screen, tap 'Add item: Seat' (Button): explorer outcome no_change (same screen family)
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family ba299ca5) as recorded in state S0005 of run me-20261113T050149-a8fa9d38; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Add item: Seat' (Button)
- Then: the explorer classified the result as 'no_change' with no new screen recorded; visible change: no visible comparison is possible (capture timestamps have one-second resolution and capture C0008 falls in the same second as the action, so its order relative to the action is not established); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'no_change' (a state-family classification) and visible change: no visible comparison is possible (capture timestamps have 
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q3-549b5ddaa7156b1e

### Q1-363f709c9a69a72a [ready_for_review] From the MainActivity screen, tap 'My bookings' (Button): explorer outcome no_change (same screen family)
- scope: package me.fixture.authlab; device emulator-5554; occurrences 2
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family a083473e) as recorded in state S0001 of run me-20261113T050006-2290a7e8; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'My bookings' (Button)
- Then: the explorer classified the result as 'no_change' with no new screen recorded; visible change: no visible comparison is possible (capture timestamps have one-second resolution and capture C0006 falls in the same second as the action, so its order relative to the action is not established); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'no_change' (a state-family classification) and visible change: no visible comparison is possible (capture timestamps have 
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q3-549b5ddaa7156b1e, Q3-bb7720c1aabe590d

### Q1-3c89f9b0f22d08cf [ready_for_review] From the MainActivity screen, tap 'Login' (Button): explorer outcome known_state
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family 841a1a96) as recorded in state S0002 of run me-20261113T050006-2290a7e8; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Login' (Button)
- Then: the explorer classified the result as 'known_state' (the MainActivity screen, screen family a083473e); visible change: no visible comparison is possible (capture timestamps have one-second resolution and capture C0005 falls in the same second as the action, so its order relative to the action is not established); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'known_state' (a state-family classification) and visible change: no visible comparison is possible (capture timestamps hav
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: auth_or_session, path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q3-7a000071bea755ca, Q3-bb7720c1aabe590d

### Q1-4246e7aab0d8a70c [candidate] Candidate: from the MainActivity screen, tap 'GET large gzip' (Button) was offered but not performed in the recorded evidence
- scope: package me.fixture.netlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.netlab is on the MainActivity screen (screen family e0ad6d29)
- When: tap the control 'GET large gzip' (Button)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-45b2e5a6520ae6ed [candidate] Candidate: from the MainActivity screen, tap 'Timeout 120 seconds' (Button) was offered but not performed in the recorded evidence
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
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

### Q1-47e70347dcfdd22f [candidate] Candidate: from the MainActivity screen, tap 'GET missing' (Button) was offered but not performed in the recorded evidence
- scope: package me.fixture.netlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.netlab is on the MainActivity screen (screen family e0ad6d29)
- When: tap the control 'GET missing' (Button)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-50b147eaec044a74 [candidate] Candidate: from the MainActivity screen, tap 'Forget test account' (Button) was offered but not performed in the recorded evidence
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family 6d223b1a)
- When: tap the control 'Forget test account' (Button)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-54182be6216558cc [candidate] Candidate: from the MainActivity screen, tap 'Settings' (Button) was offered but not performed in the recorded evidence
- scope: package me.fixture.authlab; device emulator-5554; occurrences 3
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family 841a1a96)
- When: tap the control 'Settings' (Button)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-5bfb92944ba9bad7 [candidate] Candidate: from the MainActivity screen, tap 'GET large' (Button) was offered but not performed in the recorded evidence
- scope: package me.fixture.netlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.netlab is on the MainActivity screen (screen family e0ad6d29)
- When: tap the control 'GET large' (Button)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-5d71857c700f1d3d [candidate] Candidate: from the MainActivity screen, tap 'Settings' (Button) was offered but not performed in the recorded evidence
- scope: package me.fixture.authlab; device emulator-5554; occurrences 2
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family f1b10503)
- When: tap the control 'Settings' (Button)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-67e31a42c0b398e1 [candidate] Candidate: from the MainActivity screen, tap 'New booking' (Button) was offered but not performed in the recorded evidence
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family 8f5dc971)
- When: tap the control 'New booking' (Button)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-6e40854b1a5c31ab [candidate] Candidate: from the MainActivity screen, input '(label not copied)' (EditText) was offered but not performed in the recorded evidence
- scope: package me.fixture.authlab; device emulator-5554; occurrences 3
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family a083473e)
- When: input the control '(label not copied)' (EditText)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-732094f519a52919 [candidate] Candidate: from the MainActivity screen, tap 'Forgot password' (Button) was offered but not performed in the recorded evidence
- scope: package me.fixture.authlab; device emulator-5554; occurrences 3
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

### Q1-836ce148c6d56c2b [ready_for_review] From the MainActivity screen, tap 'Login' (Button): explorer outcome new_state
- scope: package me.fixture.authlab; device emulator-5554; occurrences 2
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family 841a1a96) as recorded in state S0002 of run me-20261113T050149-a8fa9d38; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Login' (Button)
- Then: the explorer classified the result as 'new_state' (the MainActivity screen, screen family f1b10503); visible change: no visible comparison is possible (capture timestamps have one-second resolution and capture C0005 falls in the same second as the action, so its order relative to the action is not established); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'new_state' (a state-family classification) and visible change: no visible comparison is possible (capture timestamps have 
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: auth_or_session, path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q3-0621f413d7007665, Q3-549b5ddaa7156b1e, Q3-8bb4599935def14e, Q3-bbbac95cbd7d8d21

### Q1-8b03b33cfdab0de4 [ready_for_review] From the MainActivity screen, tap 'Timeout 30 seconds' (Button): explorer outcome no_change (same screen family)
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family 6d223b1a) as recorded in state S0002 of run me-20261113T050830-378c27be; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Timeout 30 seconds' (Button)
- Then: the explorer classified the result as 'no_change' with no new screen recorded; visible change: no visible comparison is possible (capture timestamps have one-second resolution and capture C0004 falls in the same second as the action, so its order relative to the action is not established); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'no_change' (a state-family classification) and visible change: no visible comparison is possible (capture timestamps have 
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q3-0621f413d7007665

### Q1-8dad4896298c4e0a [candidate] Candidate: from the MainActivity screen, tap 'Sign up' (Button) was offered but not performed in the recorded evidence
- scope: package me.fixture.authlab; device emulator-5554; occurrences 3
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family a083473e)
- When: tap the control 'Sign up' (Button)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-8f7950c65e9e72a4 [candidate] Candidate: from the MainActivity screen, tap 'POST item' (Button) was offered but not performed in the recorded evidence
- scope: package me.fixture.netlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.netlab is on the MainActivity screen (screen family e0ad6d29)
- When: tap the control 'POST item' (Button)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-9214c9c6ee1411f9 [ready_for_review] From the MainActivity screen, input '(label not copied)' (EditText): explorer outcome input_unverified
- scope: package me.fixture.authlab; device emulator-5554; occurrences 3
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family 841a1a96) as recorded in state S0002 of run me-20261113T050006-2290a7e8; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: input the control '(label not copied)' (EditText)
- Then: the explorer classified the result as 'input_unverified' with no new screen recorded; visible change: no visible comparison is possible (capture timestamps have one-second resolution and capture C0004 falls in the same second as the action, so its order relative to the action is not established); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'input_unverified' (a state-family classification) and visible change: no visible comparison is possible (capture timestamp
- Test data: a synthetic marker value or an account reference as defined for the test (never a stored credential)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P1 (factors: auth_or_session, form_input, path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q2-b8a7230f6aaf9be4, Q3-0621f413d7007665, Q3-549b5ddaa7156b1e, Q3-7a000071bea755ca, Q3-8bb4599935def14e, Q3-bb7720c1aabe590d, Q3-bbbac95cbd7d8d21

### Q1-9a59a43850062447 [ready_for_review] From the MainActivity screen, tap 'GET item' (Button): explorer outcome no_change (same screen family) [visible text: ['ready'] -> []]
- scope: package me.fixture.netlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.netlab is on the MainActivity screen (screen family e0ad6d29) as recorded in state S0001 of run me-20261123T022618-af278573; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'GET item' (Button)
- Then: the explorer classified the result as 'no_change' with no new screen recorded; visible change: between captures C0002 and C0003 the visible texts changed (1 removed, 1 added; control/text labels ['ready'] replaced by []; fingerprint layers differing: l2, l3, content_outside); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'no_change' (a state-family classification) and visible change: between captures C0002 and C0003 the visible texts changed 
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: network_dependent, path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q5-78304a3771c458b9

### Q1-a8137a235287d48b [ready_for_review] From the MainActivity screen, tap 'My bookings' (Button): explorer outcome new_state
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family f1b10503) as recorded in state S0003 of run me-20261113T050149-a8fa9d38; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'My bookings' (Button)
- Then: the explorer classified the result as 'new_state' (the MainActivity screen, screen family 6dbf0cf6); visible change: no visible comparison is possible (capture timestamps have one-second resolution and capture C0006 falls in the same second as the action, so its order relative to the action is not established); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'new_state' (a state-family classification) and visible change: no visible comparison is possible (capture timestamps have 
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q3-549b5ddaa7156b1e

### Q1-ad8a8251d60d82b4 [candidate] Candidate: from the MainActivity screen, tap 'My bookings' (Button) was offered but not performed in the recorded evidence
- scope: package me.fixture.authlab; device emulator-5554; occurrences 3
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family 841a1a96)
- When: tap the control 'My bookings' (Button)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-b28d3fc48457b7bd [candidate] Candidate: from the MainActivity screen, tap 'Forgot password' (Button) was offered but not performed in the recorded evidence
- scope: package me.fixture.authlab; device emulator-5554; occurrences 3
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family 841a1a96)
- When: tap the control 'Forgot password' (Button)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-b4a97a8bca7f95f8 [ready_for_review] From the MainActivity screen, input '(label not copied)' (EditText): explorer outcome new_state
- scope: package me.fixture.authlab; device emulator-5554; occurrences 3
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family a083473e) as recorded in state S0001 of run me-20261113T050006-2290a7e8; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: input the control '(label not copied)' (EditText)
- Then: the explorer classified the result as 'new_state' (the MainActivity screen, screen family 841a1a96); visible change: no visible comparison is possible (capture timestamps have one-second resolution and capture C0003 falls in the same second as the action, so its order relative to the action is not established); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'new_state' (a state-family classification) and visible change: no visible comparison is possible (capture timestamps have 
- Test data: a synthetic marker value or an account reference as defined for the test (never a stored credential)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P1 (factors: auth_or_session, form_input, path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q2-92b9d19b47aa1693, Q3-0621f413d7007665, Q3-549b5ddaa7156b1e, Q3-7a000071bea755ca, Q3-8bb4599935def14e, Q3-bb7720c1aabe590d, Q3-bbbac95cbd7d8d21

### Q1-bf8d850f57b2ddc2 [ready_for_review] From the MainActivity screen, tap 'Settings' (Button): explorer outcome new_state
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family a083473e) as recorded in state S0001 of run me-20261113T050830-378c27be; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Settings' (Button)
- Then: the explorer classified the result as 'new_state' (the MainActivity screen, screen family 6d223b1a); visible change: no visible comparison is possible (1 other action(s) of the run happened between the nearest captures (C0003 and C0004), so a difference cannot be attributed to this action); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'new_state' (a state-family classification) and visible change: no visible comparison is possible (1 other action(s) of the
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q3-0621f413d7007665

### Q1-c294739c6f516b9d [candidate] Candidate: from the MainActivity screen, tap 'Sign up' (Button) was offered but not performed in the recorded evidence
- scope: package me.fixture.authlab; device emulator-5554; occurrences 3
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family 841a1a96)
- When: tap the control 'Sign up' (Button)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-c7f3efa91432cda9 [ready_for_review] From the MainActivity screen, tap 'Confirm booking' (Button): explorer outcome new_state [state-changing: state changing suspected]
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family ba299ca5) as recorded in state S0005 of run me-20261113T050149-a8fa9d38; the application and device state before the test are as in the recorded run (not otherwise recorded); the test account is signed in and the New booking screen is shown with at least one item added (Confirm booking with an empty draft is refused) [specification_supplied]; no booking has been placed since the last 'Start over' (so the booking number is 1001) [specification_supplied]
- When: tap the control 'Confirm booking' (Button)
- Then: the explorer classified the result as 'new_state' (the MainActivity screen, screen family 8f5dc971); visible change: no visible comparison is possible (1 other action(s) of the run happened between the nearest captures (C0009 and C0010), so a difference cannot be attributed to this action); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'new_state' (a state-family classification) and visible change: no visible comparison is possible (1 other action(s) of the; specification_supplied: With the signed-in test account on the New booking screen, at least one item added and no booking placed yet, tapping Confirm booking shows 
- Test data: no test data: the control is operated without typed values
- Cleanup (specification_supplied): Settings, tap 'Start over': the documented start condition zeroes the bookings ('Bookings start over: 0 placed'); the registered test accoun
- Needs: navigation, persistent_change; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's authorization for a possibly state-changing operation: it may create, change o
- Priority P2 (factors: path_performed, state_changing); evidence confidence high; execution risk high
- Review: expectation review required; review blockers: none; open approval conditions: identity or attribution is qualified; a specification or source-derived expectation or cleanup is a proposal not yet reviewed by the owner
- Execution: not authorized (approval would not authorize it); also covered by Q3-549b5ddaa7156b1e

### Q1-d081e57d789cb234 [ready_for_review] From the MainActivity screen, tap 'Back' (Button): explorer outcome known_state
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family 8f5dc971) as recorded in state S0006 of run me-20261113T050149-a8fa9d38; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Back' (Button)
- Then: the explorer classified the result as 'known_state' (the MainActivity screen, screen family f1b10503); visible change: no visible comparison is possible (capture timestamps have one-second resolution and capture C0010 falls in the same second as the action, so its order relative to the action is not established); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'known_state' (a state-family classification) and visible change: no visible comparison is possible (capture timestamps hav
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q3-549b5ddaa7156b1e

### Q1-d64df073160ee8aa [ready_for_review] From the MainActivity screen, tap 'Back' (Button): explorer outcome known_state
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family 6d223b1a) as recorded in state S0002 of run me-20261113T050830-378c27be; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Back' (Button)
- Then: the explorer classified the result as 'known_state' (the MainActivity screen, screen family a083473e); visible change: no visible comparison is possible (capture timestamps have one-second resolution and capture C0005 falls in the same second as the action, so its order relative to the action is not established); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'known_state' (a state-family classification) and visible change: no visible comparison is possible (capture timestamps hav
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q3-0621f413d7007665

### Q1-da82e86fa223e709 [candidate] Candidate: from the MainActivity screen, back 'BACK' (control) was offered but not performed in the recorded evidence
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family ba299ca5)
- When: back the control 'BACK' (control)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-da9767124b0a3ba0 [candidate] Candidate: from the MainActivity screen, tap 'GET sensitive' (Button) was offered but not performed in the recorded evidence
- scope: package me.fixture.netlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.netlab is on the MainActivity screen (screen family e0ad6d29)
- When: tap the control 'GET sensitive' (Button)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-e2b3463fa1e76e96 [ready_for_review] From the MainActivity screen, tap 'New booking' (Button): explorer outcome new_state
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family 6dbf0cf6) as recorded in state S0004 of run me-20261113T050149-a8fa9d38; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'New booking' (Button)
- Then: the explorer classified the result as 'new_state' (the MainActivity screen, screen family ba299ca5); visible change: no visible comparison is possible (capture timestamps have one-second resolution and capture C0007 falls in the same second as the action, so its order relative to the action is not established); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'new_state' (a state-family classification) and visible change: no visible comparison is possible (capture timestamps have 
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q3-549b5ddaa7156b1e

### Q1-e4678818ea7c0037 [candidate] Candidate: from the MainActivity screen, tap 'HTTPS GET item' (Button) was offered but not performed in the recorded evidence
- scope: package me.fixture.netlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.netlab is on the MainActivity screen (screen family e0ad6d29)
- When: tap the control 'HTTPS GET item' (Button)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-e9a1021124806fe3 [candidate] Candidate: from the MainActivity screen, tap 'Back' (Button) was offered but not performed in the recorded evidence
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family 6dbf0cf6)
- When: tap the control 'Back' (Button)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-e9d5de8c8eacf130 [candidate] Candidate: from the MainActivity screen, tap 'GET ignoring proxy' (Button) was offered but not performed in the recorded evidence
- scope: package me.fixture.netlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.netlab is on the MainActivity screen (screen family e0ad6d29)
- When: tap the control 'GET ignoring proxy' (Button)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-f0dc6bb5b8e2c7ed [ready_for_review] From the MainActivity screen, tap 'Timeout 600 seconds' (Button): explorer outcome no_change (same screen family)
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family 6d223b1a) as recorded in state S0002 of run me-20261113T050830-378c27be; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Timeout 600 seconds' (Button)
- Then: the explorer classified the result as 'no_change' with no new screen recorded; visible change: no visible comparison is possible (capture timestamps have one-second resolution and capture C0011 falls in the same second as the action, so its order relative to the action is not established); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'no_change' (a state-family classification) and visible change: no visible comparison is possible (capture timestamps have 
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q3-0621f413d7007665

### Q1-f16498fd71b64659 [ready_for_review] From the MainActivity screen, tap 'Settings' (Button): explorer outcome known_state
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family a083473e) as recorded in state S0001 of run me-20261113T050830-378c27be; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Settings' (Button)
- Then: the explorer classified the result as 'known_state' (the MainActivity screen, screen family 6d223b1a); visible change: no visible comparison is possible (capture timestamps have one-second resolution and capture C0010 falls in the same second as the action, so its order relative to the action is not established); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'known_state' (a state-family classification) and visible change: no visible comparison is possible (capture timestamps hav
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q3-0621f413d7007665

### Q1-f487ad9c96cf4d99 [candidate] Candidate: from the MainActivity screen, back 'BACK' (control) was offered but not performed in the recorded evidence
- scope: package me.fixture.authlab; device emulator-5554; occurrences 2
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family f1b10503)
- When: back the control 'BACK' (control)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-f7ce82976e5801ac [ready_for_review] From the MainActivity screen, tap 'My bookings' (Button): explorer outcome known_state
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family f1b10503) as recorded in state S0004 of run me-20261113T050830-378c27be; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'My bookings' (Button)
- Then: the explorer classified the result as 'known_state' (the MainActivity screen, screen family a083473e); visible change: no visible comparison is possible (capture timestamps have one-second resolution and capture C0009 falls in the same second as the action, so its order relative to the action is not established); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'known_state' (a state-family classification) and visible change: no visible comparison is possible (capture timestamps hav
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: auth_or_session, path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q3-0621f413d7007665, Q3-8bb4599935def14e

### Q1-f81181c3cf04cad1 [candidate] Candidate: from the MainActivity screen, back 'BACK' (control) was offered but not performed in the recorded evidence
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family 6dbf0cf6)
- When: back the control 'BACK' (control)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-fea6122bc5c72981 [candidate] Candidate: from the MainActivity screen, tap 'Cancel' (Button) was offered but not performed in the recorded evidence
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family ba299ca5)
- When: tap the control 'Cancel' (Button)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-fefa387d6daff3ad [candidate] Candidate: from the MainActivity screen, back 'BACK' (control) was offered but not performed in the recorded evidence
- scope: package me.fixture.authlab; device emulator-5554; occurrences 3
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family 841a1a96)
- When: back the control 'BACK' (control)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

## Q2: forms and validation (editable fields; recorded inputs; generic input-category candidates)
(22 cases)

### Q2-168f95fb0e06ac48 [candidate] Candidate: on the MainActivity screen, enter a 'empty' value in the EditText 'input-email'
- scope: package me.fixture.authlab; device emulator-5554; occurrences 3
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-email' (EditText)
- When: put a 'empty' value into the field 'input-email'; put a value into the field 'input-password': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Login' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-email': a synthetic value of the category 'empty' chosen by the test author (never a real credential); field 'input-password': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-26afff933f59d0d2 [candidate] Candidate: on the MainActivity screen, enter a 'boundary length' value in the EditText 'input-email'
- scope: package me.fixture.authlab; device emulator-5554; occurrences 3
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-email' (EditText)
- When: put a 'boundary length' value into the field 'input-email'; put a value into the field 'input-password': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Login' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-email': a synthetic value of the category 'boundary length' chosen by the test author (never a real credential); field 'input-password': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-2b7c9a8ed6480ea6 [candidate] Candidate: on the MainActivity screen, enter a 'wrong format' value in the EditText 'input-password'
- scope: package me.fixture.authlab; device emulator-5554; occurrences 3
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-password' (EditText)
- When: put a 'wrong format' value into the field 'input-password'; put a value into the field 'input-email': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Login' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-password': a synthetic value of the category 'wrong format' chosen by the test author (never a real credential); the field matches a secret-field pattern; field 'input-email': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-4bf188765a55cf25 [candidate] Candidate: on the MainActivity screen, enter a 'boundary length' value in the EditText 'input-password'
- scope: package me.fixture.authlab; device emulator-5554; occurrences 3
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-password' (EditText)
- When: put a 'boundary length' value into the field 'input-password'; put a value into the field 'input-email': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Login' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-password': a synthetic value of the category 'boundary length' chosen by the test author (never a real credential); the field matches a secret-field pattern; field 'input-email': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-4cdf39f6f2c1aedb [candidate] Candidate: on the MainActivity screen, enter a 'special characters' value in the EditText 'input-email'
- scope: package me.fixture.authlab; device emulator-5554; occurrences 3
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-email' (EditText)
- When: put a 'special characters' value into the field 'input-email'; put a value into the field 'input-password': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Login' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-email': a synthetic value of the category 'special characters' chosen by the test author (never a real credential); field 'input-password': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-50544bc2336253b4 [candidate] Candidate: on the MainActivity screen, enter a 'special characters' value in the EditText '(unlabelled field)'
- scope: package me.fixture.netlab; device emulator-5556; occurrences 3
- Given: the application me.fixture.netlab shows the MainActivity screen with the editable field '(unlabelled field)' (EditText)
- When: put a 'special characters' value into the field '(unlabelled field)'; submit: no recorded control of the screen matches a submit pattern: the submit action is not established
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field '(unlabelled field)': a synthetic value of the category 'special characters' chosen by the test author (never a real credential)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-546b8f8b618214f9 [candidate] Candidate: on the MainActivity screen, enter a 'empty' value in the EditText '(unlabelled field)'
- scope: package me.fixture.netlab; device emulator-5556; occurrences 3
- Given: the application me.fixture.netlab shows the MainActivity screen with the editable field '(unlabelled field)' (EditText)
- When: put a 'empty' value into the field '(unlabelled field)'; submit: no recorded control of the screen matches a submit pattern: the submit action is not established
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field '(unlabelled field)': a synthetic value of the category 'empty' chosen by the test author (never a real credential)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-555aa46a2e2acd00 [ready_for_review] Candidate: on the MainActivity screen, enter a 'wrong format' value in the EditText 'input-email'
- scope: package me.fixture.authlab; device emulator-5554; occurrences 3
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-email' (EditText); the application is on the signed-out home screen with the test account registered (otherwise the message is 'Login failed: no account exists, register first') [inferred]
- When: put a 'wrong format' value into the field 'input-email'; put a value into the field 'input-password': any value; tap 'Login' (the submit control, stated by runs/dev/phase8-fixture-20261113/expected-states.json transitions[2] event 'type email, type wrong password, tap Login' (tap Login))
- Then: the source-deduced expected result applies (see the expected results): With the test account registered, signing in with a value without '@' as the e-mail address is refused with the generic failure: the application shows 'Login failed: invalid email or password' and 'Signed out' and does n
- Expected result sources: inferred: With the test account registered, signing in with a value without '@' as the e-mail address is refused with the generic failure: the applica
- Test data: field 'input-email': a synthetic value of the category 'wrong format' chosen by the test author (never a real credential); field 'input-password': any value
- Cleanup (inferred): no cleanup required: a refused login stores nothing; the typed text remains on the screen only
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: identity or attribution is qualified; a specification or source-derived expectation or cleanup is a proposal not yet reviewed by the owner; the expected result is a source deduction, not an explicit specification row
- Execution: not authorized (approval would not authorize it)

### Q2-644967040de3adc1 [candidate] Candidate: on the MainActivity screen, enter a 'wrong format' value in the EditText 'input-email'
- scope: package me.fixture.authlab; device emulator-5554; occurrences 3
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-email' (EditText)
- When: put a 'wrong format' value into the field 'input-email'; put a value into the field 'input-password': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Login' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-email': a synthetic value of the category 'wrong format' chosen by the test author (never a real credential); field 'input-password': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-809371221b52093f [candidate] Candidate: on the MainActivity screen, enter a 'boundary length' value in the EditText 'input-password'
- scope: package me.fixture.authlab; device emulator-5554; occurrences 3
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-password' (EditText)
- When: put a 'boundary length' value into the field 'input-password'; put a value into the field 'input-email': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Login' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-password': a synthetic value of the category 'boundary length' chosen by the test author (never a real credential); the field matches a secret-field pattern; field 'input-email': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-90948c5af5266242 [candidate] Candidate: on the MainActivity screen, enter a 'special characters' value in the EditText 'input-email'
- scope: package me.fixture.authlab; device emulator-5554; occurrences 3
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-email' (EditText)
- When: put a 'special characters' value into the field 'input-email'; put a value into the field 'input-password': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Login' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-email': a synthetic value of the category 'special characters' chosen by the test author (never a real credential); field 'input-password': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-92b9d19b47aa1693 [ready_for_review] On the MainActivity screen, enter a value in the EditText 'input-email': recorded outcome new_state (navigation)
- scope: package me.fixture.authlab; device emulator-5554; occurrences 3
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-email' (EditText)
- When: type a value into 'input-email' (data: the account reference acct-fixture-1 (rule account:email; the value is never stored))
- Then: the recorded outcome was 'new_state' with effect 'navigation'
- Expected result sources: observed: recorded outcome 'new_state' with effect 'navigation'
- Test data: the account reference acct-fixture-1 (rule account:email; the value is never stored)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input, account_use; authorization: the owner's authorization for the application, the device and the run (as for any executio; an approved test account and its scoped account policy (reference only)
- Priority P1 (factors: auth_or_session, form_input, path_performed); evidence confidence medium; execution risk medium
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q1-b4a97a8bca7f95f8

### Q2-9a7f5f34563a74b8 [candidate] Candidate: on the MainActivity screen, enter a 'wrong format' value in the EditText '(unlabelled field)'
- scope: package me.fixture.netlab; device emulator-5556; occurrences 3
- Given: the application me.fixture.netlab shows the MainActivity screen with the editable field '(unlabelled field)' (EditText)
- When: put a 'wrong format' value into the field '(unlabelled field)'; submit: no recorded control of the screen matches a submit pattern: the submit action is not established
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field '(unlabelled field)': a synthetic value of the category 'wrong format' chosen by the test author (never a real credential)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-ab1195f28a553343 [candidate] Candidate: on the MainActivity screen, enter a 'wrong format' value in the EditText 'input-password'
- scope: package me.fixture.authlab; device emulator-5554; occurrences 3
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-password' (EditText)
- When: put a 'wrong format' value into the field 'input-password'; put a value into the field 'input-email': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Login' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-password': a synthetic value of the category 'wrong format' chosen by the test author (never a real credential); the field matches a secret-field pattern; field 'input-email': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-b18d2fddb86e8342 [candidate] Candidate: on the MainActivity screen, enter a 'boundary length' value in the EditText 'input-email'
- scope: package me.fixture.authlab; device emulator-5554; occurrences 3
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-email' (EditText)
- When: put a 'boundary length' value into the field 'input-email'; put a value into the field 'input-password': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Login' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-email': a synthetic value of the category 'boundary length' chosen by the test author (never a real credential); field 'input-password': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-b8a7230f6aaf9be4 [ready_for_review] On the MainActivity screen, enter a value in the EditText 'input-password': recorded outcome input_unverified (input)
- scope: package me.fixture.authlab; device emulator-5554; occurrences 3
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-password' (EditText)
- When: type a value into 'input-password' (data: the account reference acct-fixture-1 (rule account:password; the value is never stored))
- Then: the recorded outcome was 'input_unverified' with effect 'input'
- Expected result sources: observed: recorded outcome 'input_unverified' with effect 'input'
- Test data: the account reference acct-fixture-1 (rule account:password; the value is never stored)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input, account_use; authorization: the owner's authorization for the application, the device and the run (as for any executio; an approved test account and its scoped account policy (reference only)
- Priority P1 (factors: auth_or_session, form_input, path_performed); evidence confidence medium; execution risk medium
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q1-9214c9c6ee1411f9

### Q2-bb2f9434f67f755c [ready_for_review] Candidate: on the MainActivity screen, enter a 'empty' value in the EditText 'input-password'
- scope: package me.fixture.authlab; device emulator-5554; occurrences 3
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-password' (EditText); the application is on the signed-out home screen with the test account registered (otherwise the message is 'Login failed: no account exists, register first') [inferred]
- When: put a 'empty' value into the field 'input-password'; put a value into the field 'input-email': the registered account's e-mail address, by account reference acct-fixture-1; tap 'Login' (the submit control, stated by runs/dev/phase8-fixture-20261113/expected-states.json transitions[2] event 'type email, type wrong password, tap Login' (tap Login))
- Then: the source-deduced expected result applies (see the expected results): With the test account registered, signing in with an empty password is refused with the generic failure: the application shows 'Login failed: invalid email or password' and 'Signed out' and does not show 'Welcome back'. 
- Expected result sources: inferred: With the test account registered, signing in with an empty password is refused with the generic failure: the application shows 'Login failed
- Test data: field 'input-password': a synthetic value of the category 'empty' chosen by the test author (never a real credential); the field matches a secret-field pattern; field 'input-email': the registered account's e-mail address, by account reference acct-fixture-1
- Cleanup (inferred): no cleanup required: a refused login stores nothing; the typed text remains on the screen only
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: identity or attribution is qualified; a specification or source-derived expectation or cleanup is a proposal not yet reviewed by the owner; the expected result is a source deduction, not an explicit specification row
- Execution: not authorized (approval would not authorize it)

### Q2-c020f6a1b196471c [candidate] Candidate: on the MainActivity screen, enter a 'empty' value in the EditText 'input-email'
- scope: package me.fixture.authlab; device emulator-5554; occurrences 3
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-email' (EditText)
- When: put a 'empty' value into the field 'input-email'; put a value into the field 'input-password': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Login' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-email': a synthetic value of the category 'empty' chosen by the test author (never a real credential); field 'input-password': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-c2a941cf0bfb2d18 [candidate] Candidate: on the MainActivity screen, enter a 'special characters' value in the EditText 'input-password'
- scope: package me.fixture.authlab; device emulator-5554; occurrences 3
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-password' (EditText)
- When: put a 'special characters' value into the field 'input-password'; put a value into the field 'input-email': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Login' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-password': a synthetic value of the category 'special characters' chosen by the test author (never a real credential); the field matches a secret-field pattern; field 'input-email': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-f036cf4c7856ae8f [candidate] Candidate: on the MainActivity screen, enter a 'special characters' value in the EditText 'input-password'
- scope: package me.fixture.authlab; device emulator-5554; occurrences 3
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-password' (EditText)
- When: put a 'special characters' value into the field 'input-password'; put a value into the field 'input-email': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Login' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-password': a synthetic value of the category 'special characters' chosen by the test author (never a real credential); the field matches a secret-field pattern; field 'input-email': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-f1260e3c11f3bb72 [candidate] Candidate: on the MainActivity screen, enter a 'boundary length' value in the EditText '(unlabelled field)'
- scope: package me.fixture.netlab; device emulator-5556; occurrences 3
- Given: the application me.fixture.netlab shows the MainActivity screen with the editable field '(unlabelled field)' (EditText)
- When: put a 'boundary length' value into the field '(unlabelled field)'; submit: no recorded control of the screen matches a submit pattern: the submit action is not established
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field '(unlabelled field)': a synthetic value of the category 'boundary length' chosen by the test author (never a real credential)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-f647f6de88a08580 [candidate] Candidate: on the MainActivity screen, enter a 'empty' value in the EditText 'input-password'
- scope: package me.fixture.authlab; device emulator-5554; occurrences 3
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-password' (EditText)
- When: put a 'empty' value into the field 'input-password'; put a value into the field 'input-email': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Login' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-password': a synthetic value of the category 'empty' chosen by the test author (never a real credential); the field matches a secret-field pattern; field 'input-email': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

## Q3: authentication and session (recorded workflows)
(6 cases)

### Q3-0621f413d7007665 [ready_for_review] Recorded sequence of 9 performed steps in run me-20261113T050830-378c27be: Settings ... Timeout 600 seconds
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab is on the screen where the first recorded step started (screen family a083473e); the application and device state before the run are not recorded beyond that screen
- When: tap the control 'Settings' (Button); tap the control 'Timeout 30 seconds' (Button); tap the control 'Back' (Button); input the control '(label not copied)' (EditText); input the control '(label not copied)' (EditText); tap the control 'Login' (Button); tap the control 'My bookings' (Button); tap the control 'Settings' (Button); tap the control 'Timeout 600 seconds' (Button)
- Then: each step ends as recorded (explorer outcome per step); no end-to-end business outcome is recorded for this sequence
- Expected result sources: observed: per-step explorer outcomes: new_state, no_change, known_state, new_state, input_unverified, new_state, known_state, known_state, no_change
- Test data: as for each step case (no values in the plan)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: auth_or_session, path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q1-836ce148c6d56c2b, Q1-8b03b33cfdab0de4, Q1-9214c9c6ee1411f9, Q1-b4a97a8bca7f95f8, Q1-bf8d850f57b2ddc2, Q1-d64df073160ee8aa, Q1-f0dc6bb5b8e2c7ed, Q1-f16498fd71b64659, Q1-f7ce82976e5801ac

### Q3-549b5ddaa7156b1e [ready_for_review] Recorded sequence of 10 performed steps in run me-20261113T050149-a8fa9d38: (label not copied) ... My bookings [contains possibly state-changing steps]
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab is on the screen where the first recorded step started (screen family a083473e); the application and device state before the run are not recorded beyond that screen
- When: input the control '(label not copied)' (EditText); input the control '(label not copied)' (EditText); tap the control 'Login' (Button); tap the control 'My bookings' (Button); tap the control 'New booking' (Button); tap the control 'Add item: Seat' (Button); tap the control 'Confirm booking' (Button); tap the control 'Back' (Button); tap the control 'Logout' (Button); tap the control 'My bookings' (Button)
- Then: each step ends as recorded (explorer outcome per step); no end-to-end business outcome is recorded for this sequence
- Expected result sources: observed: per-step explorer outcomes: new_state, input_unverified, new_state, new_state, new_state, no_change, new_state, known_state, known_state, no
- Test data: as for each step case (no values in the plan)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, persistent_change, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's authorization for possibly state-changing steps (navigation recovery does not 
- Priority P1 (factors: auth_or_session, path_performed, state_changing); evidence confidence medium; execution risk high
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q1-137a1748a898dbdf, Q1-3255fc1f9d8a5d97, Q1-363f709c9a69a72a, Q1-836ce148c6d56c2b, Q1-9214c9c6ee1411f9, Q1-a8137a235287d48b, Q1-b4a97a8bca7f95f8, Q1-c7f3efa91432cda9, Q1-d081e57d789cb234, Q1-e2b3463fa1e76e96

### Q3-7a000071bea755ca [ready_for_review] Workflow 'login failure' (auth_failure): repeat the 3 recorded step(s)
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab is on screen family a083473e (MainActivity) with authentication state anonymous; an approved test account is available by reference (never a credential value); the application starts on the signed-out home screen (contract state HOME_SIGNED_OUT) with the test account registered [specification_supplied]; an approved test account is used by reference [specification_supplied]
- When: [workflow_step] input into the field 'input-email' (data: account:email, by reference; no value in the plan); [workflow_step] input into the field 'input-password' (data: account:password, by reference; no value in the plan); [login] tap 'Login'
- Then: the final screen matches the recorded postconditions (see the expected result and its source)
- Expected result sources: observed: the recorded final screen showed: Login failed: invalid email or password; Signed out; and did not show: Welcome back; recorded authenticati; specification_supplied: Contract transition 'login_fail' (type email, type wrong password, tap Login): the application shows Login failed: invalid email or password
- Test data: account reference acct-fixture-1 (approved: True); typed values are synthetic markers or references
- Cleanup (inferred): no cleanup required: a refused login stores nothing
- Needs: navigation, type_input, account_use; authorization: the owner's authorization for the application, the device and the run (as for any executio; an approved test account and its scoped account policy: credentials are supplied by enviro
- Priority P1 (factors: auth_or_session, form_input, path_performed); evidence confidence medium; execution risk medium
- Review: expectation review required; review blockers: none; open approval conditions: evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified; a specification or source-derived expectation or cleanup is a proposal not yet reviewed by the owner
- Execution: not authorized (approval would not authorize it); also covered by Q1-3c89f9b0f22d08cf, Q1-9214c9c6ee1411f9, Q1-b4a97a8bca7f95f8

### Q3-8bb4599935def14e [ready_for_review] Workflow 'session expiry' (session_expiry): repeat the 4 recorded step(s)
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab is on screen family a083473e (MainActivity) with authentication state anonymous; an approved test account is available by reference (never a credential value); the application starts on the signed-out home screen (contract state HOME_SIGNED_OUT) with the test account registered [specification_supplied]; an approved test account is used by reference [specification_supplied]; the session timeout T is a short configured value (the recorded scenario used 'Timeout 30 seconds', set in Settings) [specification_supplied]
- When: [setup] tap 'Settings'; [setup] tap 'Timeout 30 seconds'; [setup] tap 'Back'; [workflow_step] input into the field 'input-email' (data: account:email, by reference; no value in the plan); [workflow_step] input into the field 'input-password' (data: account:password, by reference; no value in the plan); [login] tap 'Login'; [elapsed_condition] wait until more than T seconds have passed since the login (the session is checked on every event; recorded run: login step at 05:10:46, protected action at 05:11:35, 49 s later, with T = 30 s); [protected_action] tap 'My bookings'
- Then: the final screen matches the recorded postconditions (see the expected result and its source)
- Expected result sources: observed: the recorded final screen showed: Session expired. Please log in again.; Signed out; and did not show: AuthLab my bookings; recorded authent; specification_supplied: Contract transition 'expiry' (tap My bookings): the application shows Session expired. Please log in again.; Signed out and does not show Au
- Test data: account reference acct-fixture-1 (approved: True); typed values are synthetic markers or references
- Cleanup (observed): perform the linked recorded cleanup actions: tap 'Settings' (action A0008, recorded reason: Cleanup: open Settings to restore the default 60
- Needs: navigation, type_input, account_use; authorization: the owner's authorization for the application, the device and the run (as for any executio; an approved test account and its scoped account policy: credentials are supplied by enviro
- Priority P1 (factors: auth_or_session, form_input, path_performed); evidence confidence medium; execution risk medium
- Review: expectation review required; review blockers: none; open approval conditions: the effect of the linked cleanup is confirmed by a visible message only (the stored value is not verified); the effect of the linked setup is confirmed by a visible message only (the stored value is not verified); the cleanup link rests on free-text action reasons: declared, not verified; the setup link rests on free-text action reasons: declared, not verified; evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified; a specification or source-derived expectation or cleanup is a proposal not yet reviewed by the owner
- Execution: not authorized (approval would not authorize it); also covered by Q1-836ce148c6d56c2b, Q1-9214c9c6ee1411f9, Q1-b4a97a8bca7f95f8, Q1-f7ce82976e5801ac

### Q3-bb7720c1aabe590d [ready_for_review] Recorded sequence of 4 performed steps in run me-20261113T050006-2290a7e8: (label not copied) ... My bookings
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab is on the screen where the first recorded step started (screen family a083473e); the application and device state before the run are not recorded beyond that screen
- When: input the control '(label not copied)' (EditText); input the control '(label not copied)' (EditText); tap the control 'Login' (Button); tap the control 'My bookings' (Button)
- Then: each step ends as recorded (explorer outcome per step); no end-to-end business outcome is recorded for this sequence
- Expected result sources: observed: per-step explorer outcomes: new_state, input_unverified, known_state, no_change
- Test data: as for each step case (no values in the plan)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: auth_or_session, path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q1-363f709c9a69a72a, Q1-3c89f9b0f22d08cf, Q1-9214c9c6ee1411f9, Q1-b4a97a8bca7f95f8

### Q3-bbbac95cbd7d8d21 [ready_for_review] Workflow 'login success' (login): repeat the 3 recorded step(s)
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab is on screen family a083473e (MainActivity) with authentication state anonymous; an approved test account is available by reference (never a credential value); the application starts on the signed-out home screen (contract state HOME_SIGNED_OUT) with the test account registered [specification_supplied]; an approved test account is used by reference [specification_supplied]
- When: [workflow_step] input into the field 'input-email' (data: account:email, by reference; no value in the plan); [workflow_step] input into the field 'input-password' (data: account:password, by reference; no value in the plan); [login] tap 'Login'
- Then: the final screen matches the recorded postconditions (see the expected result and its source)
- Expected result sources: observed: the recorded final screen showed: Signed in; Welcome back; Login succeeded; and did not show: Signed out; recorded authentication state: aut; specification_supplied: Contract transition 'login_ok' (type email, type password, tap Login (account exists, values correct)): the application shows Login succeede
- Test data: account reference acct-fixture-1 (approved: True); typed values are synthetic markers or references
- Cleanup (specification_supplied): tap Logout: the contract's logout transition ends the session ('You have been logged out'); the registered test account stays (only 'Forget 
- Needs: navigation, type_input, account_use; authorization: the owner's authorization for the application, the device and the run (as for any executio; an approved test account and its scoped account policy: credentials are supplied by enviro
- Priority P1 (factors: auth_or_session, form_input, path_performed); evidence confidence medium; execution risk medium
- Review: expectation review required; review blockers: none; open approval conditions: evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified; a specification or source-derived expectation or cleanup is a proposal not yet reviewed by the owner
- Execution: not authorized (approval would not authorize it); also covered by Q1-836ce148c6d56c2b, Q1-9214c9c6ee1411f9, Q1-b4a97a8bca7f95f8

## Q4: permission-dependent behaviour (recorded permission states and dialogs; future authorization required)
(0 cases)

## Q5: error, empty and network-failure (wording signals; recorded error responses; network-failure candidates)
(2 cases)

### Q5-61f3c951b6f4f063 [candidate] Candidate: start me.fixture.netlab with no network connectivity
- scope: package me.fixture.netlab; device None; occurrences 1
- Given: me.fixture.netlab is installed; the network path is unavailable
- When: launch the application and use its first screens
- Then: the expected behaviour is unknown: the application was observed making network exchanges, but its behaviour without a network was not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: no test data
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: network_manipulation, navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's authorization to remove or block network connectivity for the application
- Priority P3 (factors: candidate_untested, network_dependent); evidence confidence low; execution risk medium
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q5-78304a3771c458b9 [candidate] Candidate: perform 'GET item' while the network is unavailable
- scope: package me.fixture.netlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.netlab is on the screen where the action was recorded (screen family e0ad6d29); the network path is unavailable (for example no connectivity or a blocked path)
- When: tap 'GET item'
- Then: the expected behaviour is unknown: an exchange overlapped this action in time (timing only), but the application's behaviour without a network was not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: no test data
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: network_manipulation, navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's authorization to remove or block network connectivity for the application
- Priority P3 (factors: candidate_untested, network_dependent); evidence confidence low; execution risk medium
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it); also covered by Q1-9a59a43850062447

## Coverage gaps and unsupported areas (nothing here means covered)
- **QG:315e19dc765b7661** (authentication and session) no workflow evidence was supplied for me.fixture.netlab: authentication and session cases were not planned; to resolve: recorded workflows across the application's login and gated screens
- **QG:4c16bf33fa6f8156** (build identity) a run's build is not established (run_build): no build identity record exists for this run's device and package; the run's build is unresolved; to resolve: a build identity record for the run
- **QG:5c9dfa8e2bdab617** (unsealed input) input static-compare:runs/dev/phase11-static-20261124/15-comparisons-final/netlab/comparison.json is unsealed: cases resting on it say so; its current digest does not verify it; to resolve: an integrity record created when the input was written
- **QG:76703a4804178dce** (permission-dependent) the surface report holds no S4 permission facts (it read 0 permission records, 0 of them sensitive or dangerous; permission operation records are not part of the Phase 12 model, so a surface report carries them only when they are supplied with --permission-event): permission-dependent cases were not planned. This is missing input, not evidence that the application has no permission-dependent functionality; to resolve: a surface report built with the existing --permission-event pathway over the historical permission operation records, or permission inventories with sensitive or dangerous permissions
- **QG:7b0beaf5d4a37209** (excluded actions) 8 offered actions of me.fixture.authlab on emulator-5554 were skipped (excluded by policy or safety, or unsupported); they are not planned as cases; to resolve: a policy that permits them, or an owner decision
- **QG:83cb42d5f60daf7e** (unsealed input) input workflow:runs/dev/phase8-validation-20261113/live/workflows/session-expiry/workflow.json is unsealed: cases resting on it say so; its current digest does not verify it; to resolve: an integrity record created when the input was written
- **QG:86c0db7a4bfaafcc** (unexplored areas) run me-20261123T022618-af278573: result incomplete_stopped; 0 unresolved scroll regions, 0 blocked frontiers, 8 pending frontier actions: parts of the application were not explored and no case describes their behaviour; to resolve: a further authorized exploration
- **QG:91e271b0ddd5314b** (unsealed input) input workflow:runs/dev/phase8-validation-20261113/live/workflows/login-failure/workflow.json is unsealed: cases resting on it say so; its current digest does not verify it; to resolve: an integrity record created when the input was written
- **QG:93a4f5cba849b8bd** (excluded actions) 3 offered actions of me.fixture.netlab on emulator-5556 were skipped (excluded by policy or safety, or unsupported); they are not planned as cases; to resolve: a policy that permits them, or an owner decision
- **QG:9d1b7ebe9cc951b5** (forms not exercised) the editable field EditText 'input-password' of me.fixture.authlab was never typed into in the recorded evidence: validation behaviour is unobserved; to resolve: an authorized run that exercises the field
- **QG:9e5ea39af022df43** (authentication and session) no workflow evidence was supplied for me.fixture.statelab: authentication and session cases were not planned; to resolve: recorded workflows across the application's login and gated screens
- **QG:ac2351ed4a2de5de** (build identity) a run's build is not established (run_build): no build identity record exists for this run's device and package; the run's build is unresolved; to resolve: a build identity record for the run
- **QG:b96c74051763de3a** (forms not exercised) the editable field EditText '(unlabelled)' of me.fixture.netlab was never typed into in the recorded evidence: validation behaviour is unobserved; to resolve: an authorized run that exercises the field
- **QG:c76218567ea7f100** (unexplored areas) run me-20261113T050149-a8fa9d38: result partial_unresolved_or_blocked; 0 unresolved scroll regions, 0 blocked frontiers, 17 pending frontier actions: parts of the application were not explored and no case describes their behaviour; to resolve: a further authorized exploration
- **QG:c8182b0ddc69d590** (unexplored areas) run me-20261113T050006-2290a7e8: result partial_unresolved_or_blocked; 0 unresolved scroll regions, 0 blocked frontiers, 9 pending frontier actions: parts of the application were not explored and no case describes their behaviour; to resolve: a further authorized exploration
- **QG:e37e94f44aca7d01** (build identity) a run's build is not established (run_build): no build identity record exists for this run's device and package; the run's build is unresolved; to resolve: a build identity record for the run
- **QG:e9bd29d148da6cc3** (forms not exercised) the editable field EditText 'input-email' of me.fixture.authlab was never typed into in the recorded evidence: validation behaviour is unobserved; to resolve: an authorized run that exercises the field
- **QG:f1c7a891136764ce** (build identity) a run's build is not established (run_build): no build identity record exists for this run's device and package; the run's build is unresolved; to resolve: a build identity record for the run
- **QG:f58e87d632d85b9c** (unexplored areas) run me-20261113T050830-378c27be: result partial_unresolved_or_blocked; 0 unresolved scroll regions, 0 blocked frontiers, 16 pending frontier actions: parts of the application were not explored and no case describes their behaviour; to resolve: a further authorized exploration
- **QG:fe2d34280c4e73f9** (unsealed input) input workflow:runs/dev/phase8-validation-20261113/live/workflows/login-success/workflow.json is unsealed: cases resting on it say so; its current digest does not verify it; to resolve: an integrity record created when the input was written

## Tracing
`me.py qa trace --qa DIR --root ROOT --id ID` re-resolves a case's evidence and shows its expectation sources, qualifications and blockers.

