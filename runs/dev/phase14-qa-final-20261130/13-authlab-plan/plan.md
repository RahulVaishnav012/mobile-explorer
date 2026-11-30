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
- [warning] LED-CANDIDATE-DOMINATES: 34 of 62 controls items of me.fixture.authlab only have a candidate entry with an unknown expected result
- [warning] STATE-CHANGE-NO-CLEANUP: 4 of 10 possibly state-changing cases have no evidenced cleanup
- [warning] UNSEALED-INPUTS: 8 of 15 inputs are not integrity-verified

## Planning coverage ledger (dispositions only: nothing is tested or passed)
- controls: discovered 62, linked_to_planned_case 19, candidate_requiring_information 34, blocked 0, excluded_with_reason 9, unsupported 0, unaccounted 0
- forms_fields: discovered 14, linked_to_planned_case 7, candidate_requiring_information 7, blocked 0, excluded_with_reason 0, unsupported 0, unaccounted 0
- recorded_sequences: discovered 5, linked_to_planned_case 5, candidate_requiring_information 0, blocked 0, excluded_with_reason 0, unsupported 0, unaccounted 0
- specification_rows: discovered 13, linked_to_planned_case 13, candidate_requiring_information 0, blocked 0, excluded_with_reason 0, unsupported 0, unaccounted 0
- states: discovered 18, linked_to_planned_case 18, candidate_requiring_information 0, blocked 0, excluded_with_reason 0, unsupported 0, unaccounted 0
- transitions: discovered 32, linked_to_planned_case 32, candidate_requiring_information 0, blocked 0, excluded_with_reason 0, unsupported 0, unaccounted 0
- workflows: discovered 8, linked_to_planned_case 8, candidate_requiring_information 0, blocked 0, excluded_with_reason 0, unsupported 0, unaccounted 0
- unaccounted items are defects and appear in findings; the full ledger is in ledger.jsonl

## Journeys (workflow-first)
- {"recorded_sequence": 5}; no inferred candidate workflow was generated: a journey needs recorded evidence of an ordered sequence (a recorded workflow, or consecutive performed actions with state continuity)

## Counts
- cases: 136 (executed: 0; covered by execution: 0)
- by status: {"candidate": 84, "ready_for_review": 52}
- by expectation source: {"inferred": 2, "observed": 37, "observed+specification_supplied": 9, "specification_supplied": 4, "unknown": 84}
- expectation review required: 136; cleanup unknown: 121
- priority tiers: {"P1": 28, "P2": 69, "P3": 39}; evidence confidence: {"high": 1, "low": 86, "medium": 49}; execution risk: {"high": 13, "low": 112, "medium": 11}
- coverage gaps: 27; occurrences reconciled into existing cases: 21
- counted separately: {"candidates_by_kind": {"candidate_untested_action": 30, "form_input_candidate": 56}, "coverage_gaps": 27, "permission_cases": 0, "recorded_input_cases": 7, "recorded_sequence_cases": 5, "state_changing_operation_cases": 5, "transition_cases": 26, "workflow_cases": 8}
- cleanup by source: {"inferred": 9, "observed": 1, "specification_supplied": 5, "unknown": 121}; open approval conditions: {"a possibly state-changing operation has no evidenced cleanup": 4, "a specification or source-derived expectation or cleanup is a proposal not yet reviewed by the owner": 15, "an isolated or disposable starting state is required (a snapshot measures state, it does not establish isolation)": 4, "cleanup is unknown": 121, "evidence is not integrity-verified (unsealed or unverified seal)": 12, "identity or attribution is qualified": 102, "the case depends on state established elsewhere; the sessions are not joined": 9, "the cleanup is not an exact inverse": 1, "the cleanup is not an exact inverse: it also affects state this test did not change": 3, "the cleanup link rests on free-text action reasons: declared, not verified": 1, "the effect of the linked cleanup is confirmed by a visible message only (the stored value is not verified)": 1, "the effect of the linked setup is confirmed by a visible message only (the stored value is not verified)": 1, "the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct": 37, "the expected result is a source deduction, not an explicit specification row": 2, "the setup link rests on free-text action reasons: declared, not verified": 1}
- the case total is a count of PLAN ENTRIES, not of unique application features: a typed action is both a Q1 transition and a Q2 recorded input, a workflow step is also a Q1 transition, and a candidate is not coverage; cases_overlapping_another_rule_or_case says how many entries share a performed action with another entry (46 entries overlap another entry)

## Q1: testable screens and transitions (recorded transitions; untested candidate actions)
(56 cases)

### Q1-01f0a9cc1756a727 [ready_for_review] From the MainActivity screen, tap 'Add item: Seat' (Button): explorer outcome no_change (same screen family) [state-changing: state changing suspected]
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family ba299ca5) as recorded in state S0005 of run me-20261113T050149-a8fa9d38; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Add item: Seat' (Button)
- Then: the explorer classified the result as 'no_change' with no new screen recorded; visible change: no visible comparison is possible (capture timestamps have one-second resolution and capture C0008 falls in the same second as the action, so its order relative to the action is not established); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'no_change' (a state-family classification) and visible change: no visible comparison is possible (capture timestamps have 
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup of a possibly state-changing operation is not recorded: returning to the starting screen does not undo a stored or server-side chang
- Needs: navigation, persistent_change; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's authorization for a possibly state-changing operation: it may create, change o
- Priority P1 (factors: auth_or_session, path_performed, state_changing); evidence confidence medium; execution risk high
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct; a possibly state-changing operation has no evidenced cleanup
- Execution: not authorized (approval would not authorize it); also covered by Q3-050d9bb4a6a0155a, Q3-549b5ddaa7156b1e

### Q1-0869b22bd5e0fb30 [candidate] Candidate: from the MainActivity screen, back 'BACK' (control) was offered but not performed in the recorded evidence
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family 0d76412f)
- When: back the control 'BACK' (control)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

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
- Priority P1 (factors: auth_or_session, path_performed, state_changing); evidence confidence medium; execution risk high
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct; a possibly state-changing operation has no evidenced cleanup
- Execution: not authorized (approval would not authorize it); also covered by Q3-549b5ddaa7156b1e, Q3-ada20c25ef3a2189

### Q1-18aebdc098dbd4ae [candidate] Candidate: from the MainActivity screen, back 'BACK' (control) was offered but not performed in the recorded evidence
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family 7393ef22)
- When: back the control 'BACK' (control)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-1cae645ca44570af [ready_for_review] From the MainActivity screen, input '(label not copied)' (EditText): explorer outcome input_unverified
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family 7393ef22) as recorded in state S0003 of run me-20261113T051222-72191f01; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: input the control '(label not copied)' (EditText)
- Then: the explorer classified the result as 'input_unverified' with no new screen recorded; visible change: no visible comparison is possible (capture timestamps have one-second resolution and capture C0006 falls in the same second as the action, so its order relative to the action is not established); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'input_unverified' (a state-family classification) and visible change: no visible comparison is possible (capture timestamp
- Test data: a synthetic marker value or an account reference as defined for the test (never a stored credential)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P1 (factors: auth_or_session, form_input, path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q2-9ded986a01fe7bec, Q3-9127de1f6d200852, Q3-f50d4bffe60383f0

### Q1-1dc900c4526ae1d3 [candidate] Candidate: from the MainActivity screen, tap 'Back' (Button) was offered but not performed in the recorded evidence
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family 7393ef22)
- When: tap the control 'Back' (Button)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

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

### Q1-363f709c9a69a72a [ready_for_review] From the MainActivity screen, tap 'My bookings' (Button): explorer outcome no_change (same screen family)
- scope: package me.fixture.authlab; device emulator-5554; occurrences 2
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family a083473e) as recorded in state S0001 of run me-20261113T050006-2290a7e8; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'My bookings' (Button)
- Then: the explorer classified the result as 'no_change' with no new screen recorded; visible change: no visible comparison is possible (capture timestamps have one-second resolution and capture C0006 falls in the same second as the action, so its order relative to the action is not established); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'no_change' (a state-family classification) and visible change: no visible comparison is possible (capture timestamps have 
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: auth_or_session, path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q3-549b5ddaa7156b1e, Q3-ada20c25ef3a2189, Q3-bb7720c1aabe590d, Q3-e8398a12a0d9022b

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

### Q1-3d397ae41e900356 [ready_for_review] From the MainActivity screen, tap 'Apply reset' (Button): explorer outcome known_state [state-changing: state changing suspected]
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family 7393ef22) as recorded in state S0003 of run me-20261113T051222-72191f01; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Apply reset' (Button)
- Then: the explorer classified the result as 'known_state' (the MainActivity screen, screen family a083473e); visible change: no visible comparison is possible (capture timestamps have one-second resolution and capture C0007 falls in the same second as the action, so its order relative to the action is not established); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'known_state' (a state-family classification) and visible change: no visible comparison is possible (capture timestamps hav
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup of a possibly state-changing operation is not recorded: returning to the starting screen does not undo a stored or server-side chang
- Needs: navigation, persistent_change; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's authorization for a possibly state-changing operation: it may create, change o
- Priority P1 (factors: auth_or_session, path_performed, state_changing); evidence confidence medium; execution risk high
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct; a possibly state-changing operation has no evidenced cleanup
- Execution: not authorized (approval would not authorize it); also covered by Q3-9127de1f6d200852, Q3-f50d4bffe60383f0

### Q1-4562eab6f005c54e [candidate] Candidate: from the MainActivity screen, input '(label not copied)' (EditText) was offered but not performed in the recorded evidence
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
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

### Q1-4ef0170a27dfe4dc [ready_for_review] From the MainActivity screen, tap 'Register' (Button): explorer outcome known_state [state-changing: state changing suspected]
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family 33ab4b14) as recorded in state S0003 of run me-20261113T045737-273828a8; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Register' (Button)
- Then: the explorer classified the result as 'known_state' (the MainActivity screen, screen family 0d76412f); visible change: no visible comparison is possible (capture timestamps have one-second resolution and capture C0006 falls in the same second as the action, so its order relative to the action is not established); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'known_state' (a state-family classification) and visible change: no visible comparison is possible (capture timestamps hav
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup of a possibly state-changing operation is not recorded: returning to the starting screen does not undo a stored or server-side chang
- Needs: navigation, persistent_change; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's authorization for a possibly state-changing operation: it may create, change o
- Priority P1 (factors: auth_or_session, path_performed, state_changing); evidence confidence medium; execution risk high
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct; a possibly state-changing operation has no evidenced cleanup
- Execution: not authorized (approval would not authorize it); also covered by Q3-0b1c9648b610582e, Q3-65f19043526be79c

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

### Q1-530ea5d68989b19a [ready_for_review] From the MainActivity screen, input '(label not copied)' (EditText): explorer outcome input_done
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family 7393ef22) as recorded in state S0003 of run me-20261113T051222-72191f01; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: input the control '(label not copied)' (EditText)
- Then: the explorer classified the result as 'input_done' with no new screen recorded; visible change: no visible comparison is possible (capture timestamps have one-second resolution and capture C0005 falls in the same second as the action, so its order relative to the action is not established); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'input_done' (a state-family classification) and visible change: no visible comparison is possible (capture timestamps have
- Test data: a synthetic marker value or an account reference as defined for the test (never a stored credential)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P1 (factors: auth_or_session, form_input, path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q2-33c02a743bb4282e, Q3-9127de1f6d200852, Q3-f50d4bffe60383f0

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

### Q1-709650199a3f16f3 [candidate] Candidate: from the MainActivity screen, input '(label not copied)' (EditText) was offered but not performed in the recorded evidence
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family 54bd5c5c)
- When: input the control '(label not copied)' (EditText)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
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

### Q1-91e613413855d516 [ready_for_review] From the MainActivity screen, tap 'Sign up' (Button): explorer outcome new_state
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family a083473e) as recorded in state S0001 of run me-20261113T045737-273828a8; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Sign up' (Button)
- Then: the explorer classified the result as 'new_state' (the MainActivity screen, screen family 0d76412f); visible change: no visible comparison is possible (capture timestamps have one-second resolution and capture C0003 falls in the same second as the action, so its order relative to the action is not established); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'new_state' (a state-family classification) and visible change: no visible comparison is possible (capture timestamps have 
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: auth_or_session, path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q3-0b1c9648b610582e, Q3-65f19043526be79c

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

### Q1-968a5e399668fc60 [ready_for_review] From the MainActivity screen, input '(label not copied)' (EditText): explorer outcome input_unverified
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family 33ab4b14) as recorded in state S0003 of run me-20261113T045737-273828a8; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: input the control '(label not copied)' (EditText)
- Then: the explorer classified the result as 'input_unverified' with no new screen recorded; visible change: no visible comparison is possible (capture timestamps have one-second resolution and capture C0005 falls in the same second as the action, so its order relative to the action is not established); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'input_unverified' (a state-family classification) and visible change: no visible comparison is possible (capture timestamp
- Test data: a synthetic marker value or an account reference as defined for the test (never a stored credential)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P1 (factors: auth_or_session, form_input, path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q2-5e9c4a720852b1a1, Q3-0b1c9648b610582e, Q3-65f19043526be79c

### Q1-99ef681789bcfb65 [candidate] Candidate: from the MainActivity screen, tap 'Login' (Button) was offered but not performed in the recorded evidence
- scope: package me.fixture.authlab; device emulator-5554; occurrences 2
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

### Q1-a8137a235287d48b [ready_for_review] From the MainActivity screen, tap 'My bookings' (Button): explorer outcome new_state
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family f1b10503) as recorded in state S0003 of run me-20261113T050149-a8fa9d38; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'My bookings' (Button)
- Then: the explorer classified the result as 'new_state' (the MainActivity screen, screen family 6dbf0cf6); visible change: no visible comparison is possible (capture timestamps have one-second resolution and capture C0006 falls in the same second as the action, so its order relative to the action is not established); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'new_state' (a state-family classification) and visible change: no visible comparison is possible (capture timestamps have 
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: auth_or_session, path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q3-050d9bb4a6a0155a, Q3-549b5ddaa7156b1e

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
- Needs: navigation, persistent_change; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's authorization for a possibly state-changing operation: it may create, change o; separate authorization for the broad cleanup 'Start over' (it zeroes all bookings and the 
- Priority P1 (factors: auth_or_session, path_performed, state_changing); evidence confidence high; execution risk high
- Review: expectation review required; review blockers: none; open approval conditions: identity or attribution is qualified; a specification or source-derived expectation or cleanup is a proposal not yet reviewed by the owner; an isolated or disposable starting state is required (a snapshot measures state, it does not establish isolation); the cleanup is not an exact inverse: it also affects state this test did not change; the case depends on state established elsewhere; the sessions are not joined
- Execution: not authorized (approval would not authorize it); also covered by Q3-050d9bb4a6a0155a, Q3-549b5ddaa7156b1e

### Q1-c7f5c8be0ab1e41b [ready_for_review] From the MainActivity screen, tap 'Forgot password' (Button): explorer outcome new_state [visible text: ['Email'] -> []]
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family a083473e) as recorded in state S0001 of run me-20261113T051222-72191f01; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Forgot password' (Button)
- Then: the explorer classified the result as 'new_state' (the MainActivity screen, screen family 54bd5c5c); visible change: between captures C0003 and C0004 the visible texts changed (1 removed, 1 added; control/text labels ['Email'] replaced by []; fingerprint layers differing: l1, l2, l3, content_outside); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'new_state' (a state-family classification) and visible change: between captures C0003 and C0004 the visible texts changed 
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: auth_or_session, path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q3-9127de1f6d200852, Q3-f50d4bffe60383f0

### Q1-d081e57d789cb234 [ready_for_review] From the MainActivity screen, tap 'Back' (Button): explorer outcome known_state
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family 8f5dc971) as recorded in state S0006 of run me-20261113T050149-a8fa9d38; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Back' (Button)
- Then: the explorer classified the result as 'known_state' (the MainActivity screen, screen family f1b10503); visible change: no visible comparison is possible (capture timestamps have one-second resolution and capture C0010 falls in the same second as the action, so its order relative to the action is not established); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'known_state' (a state-family classification) and visible change: no visible comparison is possible (capture timestamps hav
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: auth_or_session, path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q3-549b5ddaa7156b1e, Q3-ada20c25ef3a2189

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

### Q1-da2c7ed4282195b1 [candidate] Candidate: from the MainActivity screen, back 'BACK' (control) was offered but not performed in the recorded evidence
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family 54bd5c5c)
- When: back the control 'BACK' (control)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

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

### Q1-dc914dca98274c51 [ready_for_review] From the MainActivity screen, input '(label not copied)' (EditText): explorer outcome new_state
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family 0d76412f) as recorded in state S0002 of run me-20261113T045737-273828a8; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: input the control '(label not copied)' (EditText)
- Then: the explorer classified the result as 'new_state' (the MainActivity screen, screen family 33ab4b14); visible change: no visible comparison is possible (1 other action(s) of the run happened between the nearest captures (C0004 and C0005), so a difference cannot be attributed to this action); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'new_state' (a state-family classification) and visible change: no visible comparison is possible (1 other action(s) of the
- Test data: a synthetic marker value or an account reference as defined for the test (never a stored credential)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P1 (factors: auth_or_session, form_input, path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q2-57a88a3db69d5737, Q3-0b1c9648b610582e, Q3-65f19043526be79c

### Q1-de7b7850fa883947 [candidate] Candidate: from the MainActivity screen, back 'BACK' (control) was offered but not performed in the recorded evidence
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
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

### Q1-e0f1bca179d0ebd9 [candidate] Candidate: from the MainActivity screen, tap 'Back' (Button) was offered but not performed in the recorded evidence
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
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

### Q1-e2b3463fa1e76e96 [ready_for_review] From the MainActivity screen, tap 'New booking' (Button): explorer outcome new_state
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family 6dbf0cf6) as recorded in state S0004 of run me-20261113T050149-a8fa9d38; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'New booking' (Button)
- Then: the explorer classified the result as 'new_state' (the MainActivity screen, screen family ba299ca5); visible change: no visible comparison is possible (capture timestamps have one-second resolution and capture C0007 falls in the same second as the action, so its order relative to the action is not established); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'new_state' (a state-family classification) and visible change: no visible comparison is possible (capture timestamps have 
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: auth_or_session, path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q3-050d9bb4a6a0155a, Q3-549b5ddaa7156b1e

### Q1-e33837a81a806a3b [ready_for_review] From the MainActivity screen, input '(label not copied)' (EditText): explorer outcome new_state
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family 54bd5c5c) as recorded in state S0002 of run me-20261113T051222-72191f01; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: input the control '(label not copied)' (EditText)
- Then: the explorer classified the result as 'new_state' (the MainActivity screen, screen family 7393ef22); visible change: no visible comparison is possible (1 other action(s) of the run happened between the nearest captures (C0004 and C0005), so a difference cannot be attributed to this action); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'new_state' (a state-family classification) and visible change: no visible comparison is possible (1 other action(s) of the
- Test data: a synthetic marker value or an account reference as defined for the test (never a stored credential)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P1 (factors: auth_or_session, form_input, path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q2-b7097415417fa690, Q3-9127de1f6d200852, Q3-f50d4bffe60383f0

### Q1-e389d22a13c447c2 [candidate] Candidate: from the MainActivity screen, tap 'Back' (Button) was offered but not performed in the recorded evidence
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family 54bd5c5c)
- When: tap the control 'Back' (Button)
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

### Q1-ed223e304d5854d4 [candidate] Candidate: from the MainActivity screen, input '(label not copied)' (EditText) was offered but not performed in the recorded evidence
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab is on the MainActivity screen (screen family 54bd5c5c)
- When: input the control '(label not copied)' (EditText)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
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

### Q1-f82c2cb11f949bc2 [candidate] Candidate: from the MainActivity screen, tap 'Back' (Button) was offered but not performed in the recorded evidence
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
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
(63 cases)

### Q2-094ca0d4661202e1 [candidate] Candidate: on the MainActivity screen, enter a 'empty' value in the EditText 'input-reset-email'
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-reset-email' (EditText)
- When: put a 'empty' value into the field 'input-reset-email'; put a value into the field 'input-reset-code': not specified by this case (a synthetic value or an account reference chosen by the test author); put a value into the field 'input-reset-password': not specified by this case (a synthetic value or an account reference chosen by the test author); submit: no recorded control of the screen matches a submit pattern: the submit action is not established
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-reset-email': a synthetic value of the category 'empty' chosen by the test author (never a real credential); field 'input-reset-code': not specified by this case; a synthetic value or an account reference, never a stored credential; field 'input-reset-password': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-147a8861cf70ff4d [candidate] Candidate: on the MainActivity screen, enter a 'special characters' value in the EditText 'input-reset-email'
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-reset-email' (EditText)
- When: put a 'special characters' value into the field 'input-reset-email'; put a value into the field 'input-reset-code': not specified by this case (a synthetic value or an account reference chosen by the test author); put a value into the field 'input-reset-password': not specified by this case (a synthetic value or an account reference chosen by the test author); submit: no recorded control of the screen matches a submit pattern: the submit action is not established
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-reset-email': a synthetic value of the category 'special characters' chosen by the test author (never a real credential); field 'input-reset-code': not specified by this case; a synthetic value or an account reference, never a stored credential; field 'input-reset-password': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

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

### Q2-1a6771999d67db3d [candidate] Candidate: on the MainActivity screen, enter a 'empty' value in the EditText 'input-reg-email'
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-reg-email' (EditText)
- When: put a 'empty' value into the field 'input-reg-email'; put a value into the field 'input-reg-password': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Register' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-reg-email': a synthetic value of the category 'empty' chosen by the test author (never a real credential); field 'input-reg-password': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-24f9a432eef9e620 [candidate] Candidate: on the MainActivity screen, enter a 'special characters' value in the EditText 'input-reset-code'
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-reset-code' (EditText)
- When: put a 'special characters' value into the field 'input-reset-code'; put a value into the field 'input-reset-email': not specified by this case (a synthetic value or an account reference chosen by the test author); put a value into the field 'input-reset-password': not specified by this case (a synthetic value or an account reference chosen by the test author); submit: no recorded control of the screen matches a submit pattern: the submit action is not established
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-reset-code': a synthetic value of the category 'special characters' chosen by the test author (never a real credential); field 'input-reset-email': not specified by this case; a synthetic value or an account reference, never a stored credential; field 'input-reset-password': not specified by this case; a synthetic value or an account reference, never a stored credential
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

### Q2-26d8119a88a9a52e [candidate] Candidate: on the MainActivity screen, enter a 'special characters' value in the EditText 'input-reg-password'
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-reg-password' (EditText)
- When: put a 'special characters' value into the field 'input-reg-password'; put a value into the field 'input-reg-email': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Register' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-reg-password': a synthetic value of the category 'special characters' chosen by the test author (never a real credential); the field matches a secret-field pattern; field 'input-reg-email': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-2a197e7d9eaa7f09 [candidate] Candidate: on the MainActivity screen, enter a 'boundary length' value in the EditText 'input-reset-code'
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-reset-code' (EditText)
- When: put a 'boundary length' value into the field 'input-reset-code'; put a value into the field 'input-reset-email': not specified by this case (a synthetic value or an account reference chosen by the test author); put a value into the field 'input-reset-password': not specified by this case (a synthetic value or an account reference chosen by the test author); submit: no recorded control of the screen matches a submit pattern: the submit action is not established
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-reset-code': a synthetic value of the category 'boundary length' chosen by the test author (never a real credential); field 'input-reset-email': not specified by this case; a synthetic value or an account reference, never a stored credential; field 'input-reset-password': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-2ad2699cf3aeb0d0 [candidate] Candidate: on the MainActivity screen, enter a 'empty' value in the EditText 'input-reset-code'
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-reset-code' (EditText)
- When: put a 'empty' value into the field 'input-reset-code'; put a value into the field 'input-reset-email': not specified by this case (a synthetic value or an account reference chosen by the test author); put a value into the field 'input-reset-password': not specified by this case (a synthetic value or an account reference chosen by the test author); submit: no recorded control of the screen matches a submit pattern: the submit action is not established
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-reset-code': a synthetic value of the category 'empty' chosen by the test author (never a real credential); field 'input-reset-email': not specified by this case; a synthetic value or an account reference, never a stored credential; field 'input-reset-password': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-2b7c9a8ed6480ea6 [candidate] Candidate: on the MainActivity screen, enter a 'wrong format' value in the EditText 'input-password'
- scope: package me.fixture.authlab; device emulator-5554; occurrences 5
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

### Q2-33a95173b68887f5 [candidate] Candidate: on the MainActivity screen, enter a 'empty' value in the EditText 'input-reg-password'
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-reg-password' (EditText)
- When: put a 'empty' value into the field 'input-reg-password'; put a value into the field 'input-reg-email': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Register' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-reg-password': a synthetic value of the category 'empty' chosen by the test author (never a real credential); the field matches a secret-field pattern; field 'input-reg-email': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-33c02a743bb4282e [ready_for_review] On the MainActivity screen, enter a value in the EditText 'input-reset-code': recorded outcome input_done (input)
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-reset-code' (EditText)
- When: type a value into 'input-reset-code' (data: the account reference acct-fixture-1 (rule account:reset-code; the value is never stored))
- Then: the recorded outcome was 'input_done' with effect 'input'
- Expected result sources: observed: recorded outcome 'input_done' with effect 'input'
- Test data: the account reference acct-fixture-1 (rule account:reset-code; the value is never stored)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input, account_use; authorization: the owner's authorization for the application, the device and the run (as for any executio; an approved test account and its scoped account policy (reference only)
- Priority P1 (factors: auth_or_session, form_input, path_performed); evidence confidence medium; execution risk medium
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q1-530ea5d68989b19a

### Q2-43e2c2cedd0d67e4 [candidate] Candidate: on the MainActivity screen, enter a 'empty' value in the EditText 'input-reg-password'
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-reg-password' (EditText)
- When: put a 'empty' value into the field 'input-reg-password'; put a value into the field 'input-reg-email': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Register' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-reg-password': a synthetic value of the category 'empty' chosen by the test author (never a real credential); the field matches a secret-field pattern; field 'input-reg-email': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-49c1622dc980fecc [candidate] Candidate: on the MainActivity screen, enter a 'wrong format' value in the EditText 'input-reset-email'
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-reset-email' (EditText)
- When: put a 'wrong format' value into the field 'input-reset-email'; put a value into the field 'input-reset-code': not specified by this case (a synthetic value or an account reference chosen by the test author); put a value into the field 'input-reset-password': not specified by this case (a synthetic value or an account reference chosen by the test author); submit: no recorded control of the screen matches a submit pattern: the submit action is not established
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-reset-email': a synthetic value of the category 'wrong format' chosen by the test author (never a real credential); field 'input-reset-code': not specified by this case; a synthetic value or an account reference, never a stored credential; field 'input-reset-password': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-4bf188765a55cf25 [candidate] Candidate: on the MainActivity screen, enter a 'boundary length' value in the EditText 'input-password'
- scope: package me.fixture.authlab; device emulator-5554; occurrences 5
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
- scope: package me.fixture.authlab; device emulator-5554; occurrences 5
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

### Q2-505fbf7bc8074d62 [candidate] Candidate: on the MainActivity screen, enter a 'empty' value in the EditText 'input-reset-password'
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-reset-password' (EditText)
- When: put a 'empty' value into the field 'input-reset-password'; put a value into the field 'input-reset-code': not specified by this case (a synthetic value or an account reference chosen by the test author); put a value into the field 'input-reset-email': not specified by this case (a synthetic value or an account reference chosen by the test author); submit: no recorded control of the screen matches a submit pattern: the submit action is not established
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-reset-password': a synthetic value of the category 'empty' chosen by the test author (never a real credential); the field matches a secret-field pattern; field 'input-reset-code': not specified by this case; a synthetic value or an account reference, never a stored credential; field 'input-reset-email': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-54efaee455b702d9 [candidate] Candidate: on the MainActivity screen, enter a 'wrong format' value in the EditText 'input-reg-email'
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-reg-email' (EditText)
- When: put a 'wrong format' value into the field 'input-reg-email'; put a value into the field 'input-reg-password': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Register' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-reg-email': a synthetic value of the category 'wrong format' chosen by the test author (never a real credential); field 'input-reg-password': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-555aa46a2e2acd00 [ready_for_review] Candidate: on the MainActivity screen, enter a 'wrong format' value in the EditText 'input-email'
- scope: package me.fixture.authlab; device emulator-5554; occurrences 5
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

### Q2-57a88a3db69d5737 [ready_for_review] On the MainActivity screen, enter a value in the EditText 'input-reg-email': recorded outcome new_state (navigation)
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-reg-email' (EditText)
- When: type a value into 'input-reg-email' (data: the account reference acct-fixture-1 (rule account:reg-email; the value is never stored))
- Then: the recorded outcome was 'new_state' with effect 'navigation'
- Expected result sources: observed: recorded outcome 'new_state' with effect 'navigation'
- Test data: the account reference acct-fixture-1 (rule account:reg-email; the value is never stored)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input, account_use; authorization: the owner's authorization for the application, the device and the run (as for any executio; an approved test account and its scoped account policy (reference only)
- Priority P1 (factors: auth_or_session, form_input, path_performed); evidence confidence medium; execution risk medium
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q1-dc914dca98274c51

### Q2-5e9c4a720852b1a1 [ready_for_review] On the MainActivity screen, enter a value in the EditText 'input-reg-password': recorded outcome input_unverified (input)
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-reg-password' (EditText)
- When: type a value into 'input-reg-password' (data: the account reference acct-fixture-1 (rule account:reg-password; the value is never stored))
- Then: the recorded outcome was 'input_unverified' with effect 'input'
- Expected result sources: observed: recorded outcome 'input_unverified' with effect 'input'
- Test data: the account reference acct-fixture-1 (rule account:reg-password; the value is never stored)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input, account_use; authorization: the owner's authorization for the application, the device and the run (as for any executio; an approved test account and its scoped account policy (reference only)
- Priority P1 (factors: auth_or_session, form_input, path_performed); evidence confidence medium; execution risk medium
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q1-968a5e399668fc60

### Q2-6038a10a1abfd4ee [candidate] Candidate: on the MainActivity screen, enter a 'boundary length' value in the EditText 'input-reset-password'
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-reset-password' (EditText)
- When: put a 'boundary length' value into the field 'input-reset-password'; put a value into the field 'input-reset-code': not specified by this case (a synthetic value or an account reference chosen by the test author); put a value into the field 'input-reset-email': not specified by this case (a synthetic value or an account reference chosen by the test author); submit: no recorded control of the screen matches a submit pattern: the submit action is not established
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-reset-password': a synthetic value of the category 'boundary length' chosen by the test author (never a real credential); the field matches a secret-field pattern; field 'input-reset-code': not specified by this case; a synthetic value or an account reference, never a stored credential; field 'input-reset-email': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; identity or attribution is qualified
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

### Q2-6cf3c91e8d8cd1af [candidate] Candidate: on the MainActivity screen, enter a 'boundary length' value in the EditText 'input-reg-password'
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-reg-password' (EditText)
- When: put a 'boundary length' value into the field 'input-reg-password'; put a value into the field 'input-reg-email': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Register' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-reg-password': a synthetic value of the category 'boundary length' chosen by the test author (never a real credential); the field matches a secret-field pattern; field 'input-reg-email': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-78e577e4318e1b68 [candidate] Candidate: on the MainActivity screen, enter a 'special characters' value in the EditText 'input-reg-email'
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-reg-email' (EditText)
- When: put a 'special characters' value into the field 'input-reg-email'; put a value into the field 'input-reg-password': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Register' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-reg-email': a synthetic value of the category 'special characters' chosen by the test author (never a real credential); field 'input-reg-password': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-7a10ccac86319a6c [candidate] Candidate: on the MainActivity screen, enter a 'special characters' value in the EditText 'input-reset-code'
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-reset-code' (EditText)
- When: put a 'special characters' value into the field 'input-reset-code'; put a value into the field 'input-reset-email': not specified by this case (a synthetic value or an account reference chosen by the test author); put a value into the field 'input-reset-password': not specified by this case (a synthetic value or an account reference chosen by the test author); submit: no recorded control of the screen matches a submit pattern: the submit action is not established
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-reset-code': a synthetic value of the category 'special characters' chosen by the test author (never a real credential); field 'input-reset-email': not specified by this case; a synthetic value or an account reference, never a stored credential; field 'input-reset-password': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-7f13d767b81acf96 [candidate] Candidate: on the MainActivity screen, enter a 'boundary length' value in the EditText 'input-reg-email'
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-reg-email' (EditText)
- When: put a 'boundary length' value into the field 'input-reg-email'; put a value into the field 'input-reg-password': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Register' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-reg-email': a synthetic value of the category 'boundary length' chosen by the test author (never a real credential); field 'input-reg-password': not specified by this case; a synthetic value or an account reference, never a stored credential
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

### Q2-8b5410c953f1e1d9 [candidate] Candidate: on the MainActivity screen, enter a 'boundary length' value in the EditText 'input-reset-password'
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-reset-password' (EditText)
- When: put a 'boundary length' value into the field 'input-reset-password'; put a value into the field 'input-reset-code': not specified by this case (a synthetic value or an account reference chosen by the test author); put a value into the field 'input-reset-email': not specified by this case (a synthetic value or an account reference chosen by the test author); submit: no recorded control of the screen matches a submit pattern: the submit action is not established
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-reset-password': a synthetic value of the category 'boundary length' chosen by the test author (never a real credential); the field matches a secret-field pattern; field 'input-reset-code': not specified by this case; a synthetic value or an account reference, never a stored credential; field 'input-reset-email': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-8e1644ceb8ec1763 [candidate] Candidate: on the MainActivity screen, enter a 'wrong format' value in the EditText 'input-reg-email'
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-reg-email' (EditText)
- When: put a 'wrong format' value into the field 'input-reg-email'; put a value into the field 'input-reg-password': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Register' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-reg-email': a synthetic value of the category 'wrong format' chosen by the test author (never a real credential); field 'input-reg-password': not specified by this case; a synthetic value or an account reference, never a stored credential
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
- scope: package me.fixture.authlab; device emulator-5554; occurrences 5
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

### Q2-965f331fd15641e7 [candidate] Candidate: on the MainActivity screen, enter a 'empty' value in the EditText 'input-reg-email'
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-reg-email' (EditText)
- When: put a 'empty' value into the field 'input-reg-email'; put a value into the field 'input-reg-password': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Register' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-reg-email': a synthetic value of the category 'empty' chosen by the test author (never a real credential); field 'input-reg-password': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-9ded986a01fe7bec [ready_for_review] On the MainActivity screen, enter a value in the EditText 'input-reset-password': recorded outcome input_unverified (input)
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-reset-password' (EditText)
- When: type a value into 'input-reset-password' (data: the account reference acct-fixture-1 (rule account:reset-password; the value is never stored))
- Then: the recorded outcome was 'input_unverified' with effect 'input'
- Expected result sources: observed: recorded outcome 'input_unverified' with effect 'input'
- Test data: the account reference acct-fixture-1 (rule account:reset-password; the value is never stored)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input, account_use; authorization: the owner's authorization for the application, the device and the run (as for any executio; an approved test account and its scoped account policy (reference only)
- Priority P1 (factors: auth_or_session, form_input, path_performed); evidence confidence medium; execution risk medium
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q1-1cae645ca44570af

### Q2-9e4e59e7a992c23a [candidate] Candidate: on the MainActivity screen, enter a 'boundary length' value in the EditText 'input-reg-email'
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-reg-email' (EditText)
- When: put a 'boundary length' value into the field 'input-reg-email'; put a value into the field 'input-reg-password': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Register' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-reg-email': a synthetic value of the category 'boundary length' chosen by the test author (never a real credential); field 'input-reg-password': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-a03862c06bed147a [candidate] Candidate: on the MainActivity screen, enter a 'wrong format' value in the EditText 'input-reset-code'
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-reset-code' (EditText)
- When: put a 'wrong format' value into the field 'input-reset-code'; put a value into the field 'input-reset-email': not specified by this case (a synthetic value or an account reference chosen by the test author); put a value into the field 'input-reset-password': not specified by this case (a synthetic value or an account reference chosen by the test author); submit: no recorded control of the screen matches a submit pattern: the submit action is not established
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-reset-code': a synthetic value of the category 'wrong format' chosen by the test author (never a real credential); field 'input-reset-email': not specified by this case; a synthetic value or an account reference, never a stored credential; field 'input-reset-password': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-a4a507bb276fafd2 [candidate] Candidate: on the MainActivity screen, enter a 'empty' value in the EditText 'input-reset-email'
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-reset-email' (EditText)
- When: put a 'empty' value into the field 'input-reset-email'; put a value into the field 'input-reset-code': not specified by this case (a synthetic value or an account reference chosen by the test author); put a value into the field 'input-reset-password': not specified by this case (a synthetic value or an account reference chosen by the test author); submit: no recorded control of the screen matches a submit pattern: the submit action is not established
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-reset-email': a synthetic value of the category 'empty' chosen by the test author (never a real credential); field 'input-reset-code': not specified by this case; a synthetic value or an account reference, never a stored credential; field 'input-reset-password': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-a7052a5ecbc2ac0d [candidate] Candidate: on the MainActivity screen, enter a 'special characters' value in the EditText 'input-reset-email'
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-reset-email' (EditText)
- When: put a 'special characters' value into the field 'input-reset-email'; put a value into the field 'input-reset-code': not specified by this case (a synthetic value or an account reference chosen by the test author); put a value into the field 'input-reset-password': not specified by this case (a synthetic value or an account reference chosen by the test author); submit: no recorded control of the screen matches a submit pattern: the submit action is not established
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-reset-email': a synthetic value of the category 'special characters' chosen by the test author (never a real credential); field 'input-reset-code': not specified by this case; a synthetic value or an account reference, never a stored credential; field 'input-reset-password': not specified by this case; a synthetic value or an account reference, never a stored credential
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

### Q2-abed036a1c2473f7 [candidate] Candidate: on the MainActivity screen, enter a 'wrong format' value in the EditText 'input-reset-email'
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-reset-email' (EditText)
- When: put a 'wrong format' value into the field 'input-reset-email'; put a value into the field 'input-reset-code': not specified by this case (a synthetic value or an account reference chosen by the test author); put a value into the field 'input-reset-password': not specified by this case (a synthetic value or an account reference chosen by the test author); submit: no recorded control of the screen matches a submit pattern: the submit action is not established
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-reset-email': a synthetic value of the category 'wrong format' chosen by the test author (never a real credential); field 'input-reset-code': not specified by this case; a synthetic value or an account reference, never a stored credential; field 'input-reset-password': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-b18d2fddb86e8342 [candidate] Candidate: on the MainActivity screen, enter a 'boundary length' value in the EditText 'input-email'
- scope: package me.fixture.authlab; device emulator-5554; occurrences 5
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

### Q2-b2e6b591a11503ba [candidate] Candidate: on the MainActivity screen, enter a 'empty' value in the EditText 'input-reset-password'
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-reset-password' (EditText)
- When: put a 'empty' value into the field 'input-reset-password'; put a value into the field 'input-reset-code': not specified by this case (a synthetic value or an account reference chosen by the test author); put a value into the field 'input-reset-email': not specified by this case (a synthetic value or an account reference chosen by the test author); submit: no recorded control of the screen matches a submit pattern: the submit action is not established
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-reset-password': a synthetic value of the category 'empty' chosen by the test author (never a real credential); the field matches a secret-field pattern; field 'input-reset-code': not specified by this case; a synthetic value or an account reference, never a stored credential; field 'input-reset-email': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-b3c7a792617eda32 [candidate] Candidate: on the MainActivity screen, enter a 'boundary length' value in the EditText 'input-reg-password'
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-reg-password' (EditText)
- When: put a 'boundary length' value into the field 'input-reg-password'; put a value into the field 'input-reg-email': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Register' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-reg-password': a synthetic value of the category 'boundary length' chosen by the test author (never a real credential); the field matches a secret-field pattern; field 'input-reg-email': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-b7097415417fa690 [ready_for_review] On the MainActivity screen, enter a value in the EditText 'input-reset-email': recorded outcome new_state (navigation)
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-reset-email' (EditText)
- When: type a value into 'input-reset-email' (data: the account reference acct-fixture-1 (rule account:reset-email; the value is never stored))
- Then: the recorded outcome was 'new_state' with effect 'navigation'
- Expected result sources: observed: recorded outcome 'new_state' with effect 'navigation'
- Test data: the account reference acct-fixture-1 (rule account:reset-email; the value is never stored)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input, account_use; authorization: the owner's authorization for the application, the device and the run (as for any executio; an approved test account and its scoped account policy (reference only)
- Priority P1 (factors: auth_or_session, form_input, path_performed); evidence confidence medium; execution risk medium
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q1-e33837a81a806a3b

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
- scope: package me.fixture.authlab; device emulator-5554; occurrences 5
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
- scope: package me.fixture.authlab; device emulator-5554; occurrences 5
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

### Q2-d394bdd860f89eae [candidate] Candidate: on the MainActivity screen, enter a 'wrong format' value in the EditText 'input-reg-password'
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-reg-password' (EditText)
- When: put a 'wrong format' value into the field 'input-reg-password'; put a value into the field 'input-reg-email': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Register' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-reg-password': a synthetic value of the category 'wrong format' chosen by the test author (never a real credential); the field matches a secret-field pattern; field 'input-reg-email': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-db20c5445856d670 [candidate] Candidate: on the MainActivity screen, enter a 'wrong format' value in the EditText 'input-reg-password'
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-reg-password' (EditText)
- When: put a 'wrong format' value into the field 'input-reg-password'; put a value into the field 'input-reg-email': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Register' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-reg-password': a synthetic value of the category 'wrong format' chosen by the test author (never a real credential); the field matches a secret-field pattern; field 'input-reg-email': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-e3d7b9fc9c7f9dde [candidate] Candidate: on the MainActivity screen, enter a 'wrong format' value in the EditText 'input-reset-password'
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-reset-password' (EditText)
- When: put a 'wrong format' value into the field 'input-reset-password'; put a value into the field 'input-reset-code': not specified by this case (a synthetic value or an account reference chosen by the test author); put a value into the field 'input-reset-email': not specified by this case (a synthetic value or an account reference chosen by the test author); submit: no recorded control of the screen matches a submit pattern: the submit action is not established
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-reset-password': a synthetic value of the category 'wrong format' chosen by the test author (never a real credential); the field matches a secret-field pattern; field 'input-reset-code': not specified by this case; a synthetic value or an account reference, never a stored credential; field 'input-reset-email': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-e5c86a1f0183f639 [candidate] Candidate: on the MainActivity screen, enter a 'special characters' value in the EditText 'input-reg-password'
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-reg-password' (EditText)
- When: put a 'special characters' value into the field 'input-reg-password'; put a value into the field 'input-reg-email': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Register' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-reg-password': a synthetic value of the category 'special characters' chosen by the test author (never a real credential); the field matches a secret-field pattern; field 'input-reg-email': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-e6fca3d6989e8cc9 [candidate] Candidate: on the MainActivity screen, enter a 'boundary length' value in the EditText 'input-reset-code'
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-reset-code' (EditText)
- When: put a 'boundary length' value into the field 'input-reset-code'; put a value into the field 'input-reset-email': not specified by this case (a synthetic value or an account reference chosen by the test author); put a value into the field 'input-reset-password': not specified by this case (a synthetic value or an account reference chosen by the test author); submit: no recorded control of the screen matches a submit pattern: the submit action is not established
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-reset-code': a synthetic value of the category 'boundary length' chosen by the test author (never a real credential); field 'input-reset-email': not specified by this case; a synthetic value or an account reference, never a stored credential; field 'input-reset-password': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-e72ea23b34e0828d [candidate] Candidate: on the MainActivity screen, enter a 'special characters' value in the EditText 'input-reg-email'
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-reg-email' (EditText)
- When: put a 'special characters' value into the field 'input-reg-email'; put a value into the field 'input-reg-password': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Register' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-reg-email': a synthetic value of the category 'special characters' chosen by the test author (never a real credential); field 'input-reg-password': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-eafd1cdf6eb8b1ea [candidate] Candidate: on the MainActivity screen, enter a 'wrong format' value in the EditText 'input-reset-code'
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-reset-code' (EditText)
- When: put a 'wrong format' value into the field 'input-reset-code'; put a value into the field 'input-reset-email': not specified by this case (a synthetic value or an account reference chosen by the test author); put a value into the field 'input-reset-password': not specified by this case (a synthetic value or an account reference chosen by the test author); submit: no recorded control of the screen matches a submit pattern: the submit action is not established
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-reset-code': a synthetic value of the category 'wrong format' chosen by the test author (never a real credential); field 'input-reset-email': not specified by this case; a synthetic value or an account reference, never a stored credential; field 'input-reset-password': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-ee38307ee947fd3d [candidate] Candidate: on the MainActivity screen, enter a 'special characters' value in the EditText 'input-reset-password'
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-reset-password' (EditText)
- When: put a 'special characters' value into the field 'input-reset-password'; put a value into the field 'input-reset-code': not specified by this case (a synthetic value or an account reference chosen by the test author); put a value into the field 'input-reset-email': not specified by this case (a synthetic value or an account reference chosen by the test author); submit: no recorded control of the screen matches a submit pattern: the submit action is not established
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-reset-password': a synthetic value of the category 'special characters' chosen by the test author (never a real credential); the field matches a secret-field pattern; field 'input-reset-code': not specified by this case; a synthetic value or an account reference, never a stored credential; field 'input-reset-email': not specified by this case; a synthetic value or an account reference, never a stored credential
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

### Q2-f45c6ee3e245b10e [candidate] Candidate: on the MainActivity screen, enter a 'empty' value in the EditText 'input-reset-code'
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-reset-code' (EditText)
- When: put a 'empty' value into the field 'input-reset-code'; put a value into the field 'input-reset-email': not specified by this case (a synthetic value or an account reference chosen by the test author); put a value into the field 'input-reset-password': not specified by this case (a synthetic value or an account reference chosen by the test author); submit: no recorded control of the screen matches a submit pattern: the submit action is not established
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-reset-code': a synthetic value of the category 'empty' chosen by the test author (never a real credential); field 'input-reset-email': not specified by this case; a synthetic value or an account reference, never a stored credential; field 'input-reset-password': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-f560611e0b03a4e2 [candidate] Candidate: on the MainActivity screen, enter a 'wrong format' value in the EditText 'input-reset-password'
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-reset-password' (EditText)
- When: put a 'wrong format' value into the field 'input-reset-password'; put a value into the field 'input-reset-code': not specified by this case (a synthetic value or an account reference chosen by the test author); put a value into the field 'input-reset-email': not specified by this case (a synthetic value or an account reference chosen by the test author); submit: no recorded control of the screen matches a submit pattern: the submit action is not established
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-reset-password': a synthetic value of the category 'wrong format' chosen by the test author (never a real credential); the field matches a secret-field pattern; field 'input-reset-code': not specified by this case; a synthetic value or an account reference, never a stored credential; field 'input-reset-email': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-f588256c770f1725 [candidate] Candidate: on the MainActivity screen, enter a 'boundary length' value in the EditText 'input-reset-email'
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab shows the MainActivity screen with the editable field 'input-reset-email' (EditText)
- When: put a 'boundary length' value into the field 'input-reset-email'; put a value into the field 'input-reset-code': not specified by this case (a synthetic value or an account reference chosen by the test author); put a value into the field 'input-reset-password': not specified by this case (a synthetic value or an account reference chosen by the test author); submit: no recorded control of the screen matches a submit pattern: the submit action is not established
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-reset-email': a synthetic value of the category 'boundary length' chosen by the test author (never a real credential); field 'input-reset-code': not specified by this case; a synthetic value or an account reference, never a stored credential; field 'input-reset-password': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

... 3 more in test-cases.jsonl

## Q3: authentication and session (recorded workflows)
(13 cases)

### Q3-050d9bb4a6a0155a [ready_for_review] Workflow 'booking' (business_flow): repeat the 4 recorded step(s)
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab is on screen family f1b10503 (MainActivity) with authentication state authenticated; an approved test account is available by reference (never a credential value); the test account is signed in on the home screen [specification_supplied]; no booking has been placed since the last 'Start over' and the draft is empty (so the booking number is 1001) [specification_supplied]
- When: [navigate] tap 'My bookings'; [navigate] tap 'New booking'; [setup_data] tap 'Add item: Seat'; [state_change] tap 'Confirm booking'
- Then: the final screen matches the recorded postconditions (see the expected result and its source)
- Expected result sources: observed: the recorded final screen showed: AuthLab my bookings; Bookings placed: 1; Booking confirmed: 1001; Booking 1001: confirmed; recorded authen; specification_supplied: Contract transition 'booking_flow': the application shows 'Booking confirmed: 1001', 'Bookings placed: 1' and the list line 'Booking 1001: c
- Test data: account reference acct-fixture-1 (approved: True); typed values are synthetic markers or references
- Cleanup (specification_supplied): Settings, tap 'Start over'
- Needs: navigation, type_input, account_use, persistent_change; authorization: the owner's authorization for the application, the device and the run (as for any executio; an approved test account and its scoped account policy: credentials are supplied by enviro; the owner's authorization for possibly state-changing steps (navigation recovery does not ; separate authorization for the broad cleanup 'Start over' (it zeroes all bookings and the 
- Priority P2 (factors: path_performed, state_changing); evidence confidence medium; execution risk high
- Review: expectation review required; review blockers: none; open approval conditions: evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified; a specification or source-derived expectation or cleanup is a proposal not yet reviewed by the owner; an isolated or disposable starting state is required (a snapshot measures state, it does not establish isolation); the cleanup is not an exact inverse: it also affects state this test did not change; the case depends on state established elsewhere; the sessions are not joined
- Execution: not authorized (approval would not authorize it); also covered by Q1-01f0a9cc1756a727, Q1-a8137a235287d48b, Q1-c7f3efa91432cda9, Q1-e2b3463fa1e76e96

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

### Q3-0b1c9648b610582e [ready_for_review] Workflow 'registration' (registration): repeat the 4 recorded step(s)
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab is on screen family a083473e (MainActivity) with authentication state anonymous; an approved test account is available by reference (never a credential value); the application starts on the signed-out home screen and the 'Sign up' control leads to the registration screen [specification_supplied]; no account exists yet (a second registration is refused: 'Registration refused: an account already exists') [specification_supplied]
- When: [navigate] tap 'Sign up'; [workflow_step] input into the field 'input-reg-email' (data: account:reg-email, by reference; no value in the plan); [workflow_step] input into the field 'input-reg-password' (data: account:reg-password, by reference; no value in the plan); [submit] tap 'Register'
- Then: the final screen matches the recorded postconditions (see the expected result and its source)
- Expected result sources: observed: the recorded final screen showed: AuthLab registration; Account created (local fixture); recorded authentication state: unknown; specification_supplied: Contract transition 'register_ok': the application shows 'Account created (local fixture)' on the registration screen (a registration does n
- Test data: account reference acct-fixture-1 (approved: True); typed values are synthetic markers or references
- Cleanup (specification_supplied): Settings, tap 'Forget test account': removes the stored account keys and the session
- Needs: navigation, type_input, account_use, persistent_change; authorization: the owner's authorization for the application, the device and the run (as for any executio; an approved test account and its scoped account policy: credentials are supplied by enviro; the owner's authorization for possibly state-changing steps (navigation recovery does not ; separate authorization for the broad cleanup 'Forget test account' (it removes the account
- Priority P1 (factors: auth_or_session, form_input, path_performed, state_changing); evidence confidence medium; execution risk high
- Review: expectation review required; review blockers: none; open approval conditions: evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified; a specification or source-derived expectation or cleanup is a proposal not yet reviewed by the owner; an isolated or disposable starting state is required (a snapshot measures state, it does not establish isolation); the cleanup is not an exact inverse: it also affects state this test did not change
- Execution: not authorized (approval would not authorize it); also covered by Q1-4ef0170a27dfe4dc, Q1-91e613413855d516, Q1-968a5e399668fc60, Q1-dc914dca98274c51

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
- Execution: not authorized (approval would not authorize it); also covered by Q1-01f0a9cc1756a727, Q1-137a1748a898dbdf, Q1-363f709c9a69a72a, Q1-836ce148c6d56c2b, Q1-9214c9c6ee1411f9, Q1-a8137a235287d48b, Q1-b4a97a8bca7f95f8, Q1-c7f3efa91432cda9, Q1-d081e57d789cb234, Q1-e2b3463fa1e76e96

### Q3-65f19043526be79c [ready_for_review] Recorded sequence of 4 performed steps in run me-20261113T045737-273828a8: Sign up ... Register [contains possibly state-changing steps]
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab is on the screen where the first recorded step started (screen family a083473e); the application and device state before the run are not recorded beyond that screen
- When: tap the control 'Sign up' (Button); input the control '(label not copied)' (EditText); input the control '(label not copied)' (EditText); tap the control 'Register' (Button)
- Then: each step ends as recorded (explorer outcome per step); no end-to-end business outcome is recorded for this sequence
- Expected result sources: observed: per-step explorer outcomes: new_state, new_state, input_unverified, known_state
- Test data: as for each step case (no values in the plan)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, persistent_change, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's authorization for possibly state-changing steps (navigation recovery does not 
- Priority P1 (factors: auth_or_session, path_performed, state_changing); evidence confidence medium; execution risk high
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q1-4ef0170a27dfe4dc, Q1-91e613413855d516, Q1-968a5e399668fc60, Q1-dc914dca98274c51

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
- Review: expectation review required; review blockers: none; open approval conditions: evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified; a specification or source-derived expectation or cleanup is a proposal not yet reviewed by the owner; the case depends on state established elsewhere; the sessions are not joined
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
- Review: expectation review required; review blockers: none; open approval conditions: the effect of the linked cleanup is confirmed by a visible message only (the stored value is not verified); the effect of the linked setup is confirmed by a visible message only (the stored value is not verified); the cleanup link rests on free-text action reasons: declared, not verified; the setup link rests on free-text action reasons: declared, not verified; evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified; a specification or source-derived expectation or cleanup is a proposal not yet reviewed by the owner; the case depends on state established elsewhere; the sessions are not joined
- Execution: not authorized (approval would not authorize it); also covered by Q1-836ce148c6d56c2b, Q1-9214c9c6ee1411f9, Q1-b4a97a8bca7f95f8, Q1-f7ce82976e5801ac

### Q3-9127de1f6d200852 [ready_for_review] Recorded sequence of 5 performed steps in run me-20261113T051222-72191f01: Forgot password ... Apply reset [contains possibly state-changing steps]
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab is on the screen where the first recorded step started (screen family a083473e); the application and device state before the run are not recorded beyond that screen
- When: tap the control 'Forgot password' (Button); input the control '(label not copied)' (EditText); input the control '(label not copied)' (EditText); input the control '(label not copied)' (EditText); tap the control 'Apply reset' (Button)
- Then: each step ends as recorded (explorer outcome per step); no end-to-end business outcome is recorded for this sequence
- Expected result sources: observed: per-step explorer outcomes: new_state, new_state, input_done, input_unverified, known_state
- Test data: as for each step case (no values in the plan)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, persistent_change, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's authorization for possibly state-changing steps (navigation recovery does not 
- Priority P1 (factors: auth_or_session, path_performed, state_changing); evidence confidence medium; execution risk high
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q1-1cae645ca44570af, Q1-3d397ae41e900356, Q1-530ea5d68989b19a, Q1-c7f5c8be0ab1e41b, Q1-e33837a81a806a3b

### Q3-ada20c25ef3a2189 [ready_for_review] Workflow 'logout and loss of access' (logout): repeat the 3 recorded step(s)
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab is on screen family 8f5dc971 (MainActivity) with authentication state authenticated; an approved test account is available by reference (never a credential value); the test account is signed in (the recorded run starts on the bookings screen and returns to the home screen with Back) [specification_supplied]
- When: [navigate] tap 'Back'; [state_change] tap 'Logout'; [protected_action] tap 'My bookings'
- Then: the final screen matches the recorded postconditions (see the expected result and its source)
- Expected result sources: observed: the recorded final screen showed: Please log in to continue; Signed out; and did not show: Welcome back; AuthLab my bookings; recorded authe; specification_supplied: Contract transitions 'logout' and 'loss_of_access': after Logout the application shows 'You have been logged out' and 'Signed out' (not 'Wel
- Test data: account reference acct-fixture-1 (approved: True); typed values are synthetic markers or references
- Cleanup (inferred): no cleanup required: signed out is the application's default state
- Needs: navigation, type_input, account_use, persistent_change; authorization: the owner's authorization for the application, the device and the run (as for any executio; an approved test account and its scoped account policy: credentials are supplied by enviro; the owner's authorization for possibly state-changing steps (navigation recovery does not ; authorization to use the named logout control and, for the restoring login, the account po
- Priority P1 (factors: auth_or_session, path_performed, state_changing); evidence confidence medium; execution risk high
- Review: expectation review required; review blockers: none; open approval conditions: evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified; a specification or source-derived expectation or cleanup is a proposal not yet reviewed by the owner; the case depends on state established elsewhere; the sessions are not joined
- Execution: not authorized (approval would not authorize it); also covered by Q1-137a1748a898dbdf, Q1-363f709c9a69a72a, Q1-d081e57d789cb234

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
- Review: expectation review required; review blockers: none; open approval conditions: evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified; a specification or source-derived expectation or cleanup is a proposal not yet reviewed by the owner; the case depends on state established elsewhere; the sessions are not joined
- Execution: not authorized (approval would not authorize it); also covered by Q1-836ce148c6d56c2b, Q1-9214c9c6ee1411f9, Q1-b4a97a8bca7f95f8

### Q3-e8398a12a0d9022b [ready_for_review] Workflow 'gated navigation' (navigation_gate): repeat the 1 recorded step(s)
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab is on screen family a083473e (MainActivity) with authentication state anonymous; an approved test account is available by reference (never a credential value); the application is on the signed-out home screen with no session [specification_supplied]
- When: [protected_action] tap 'My bookings'
- Then: the final screen matches the recorded postconditions (see the expected result and its source)
- Expected result sources: observed: the recorded final screen showed: Please log in to continue; Signed out; and did not show: AuthLab my bookings; recorded authentication stat; specification_supplied: Contract transition 'gate': tapping My bookings while signed out shows 'Please log in to continue' on the home screen (and 'AuthLab my booki
- Test data: account reference None (approved: None); typed values are synthetic markers or references
- Cleanup (inferred): no cleanup required: a gated tap only sets a message and keeps the home screen
- Needs: navigation, type_input, account_use; authorization: the owner's authorization for the application, the device and the run (as for any executio; an approved test account and its scoped account policy: credentials are supplied by enviro
- Priority P2 (factors: auth_or_session, path_performed); evidence confidence medium; execution risk medium
- Review: expectation review required; review blockers: none; open approval conditions: evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified; a specification or source-derived expectation or cleanup is a proposal not yet reviewed by the owner
- Execution: not authorized (approval would not authorize it); also covered by Q1-363f709c9a69a72a

### Q3-f50d4bffe60383f0 [ready_for_review] Workflow 'password reset' (password_reset): repeat the 5 recorded step(s)
- scope: package me.fixture.authlab; device emulator-5554; occurrences 1
- Given: the application me.fixture.authlab is on screen family a083473e (MainActivity) with authentication state anonymous; an approved test account is available by reference (never a credential value); the application starts on the signed-out home screen and 'Forgot password' leads to the reset screen [specification_supplied]; the test account exists (the contract transition starts from 'RESET (account exists)') [specification_supplied]
- When: [navigate] tap 'Forgot password'; [workflow_step] input into the field 'input-reset-email' (data: account:reset-email, by reference; no value in the plan); [workflow_step] input into the field 'input-reset-code' (data: account:reset-code, by reference; no value in the plan); [workflow_step] input into the field 'input-reset-password' (data: account:reset-password, by reference; no value in the plan); [submit] tap 'Apply reset'
- Then: the final screen matches the recorded postconditions (see the expected result and its source)
- Expected result sources: observed: the recorded final screen showed: Password changed (local fixture); Signed out; recorded authentication state: unknown; specification_supplied: Contract transition 'reset_ok': after a correct reset the application shows 'Password changed (local fixture)' and 'Signed out' on the home 
- Test data: account reference acct-fixture-1 (approved: True); typed values are synthetic markers or references
- Cleanup (inferred): apply the reset again with the original password (by reference) so the account password is the original again; the session ends again
- Needs: navigation, type_input, account_use, persistent_change; authorization: the owner's authorization for the application, the device and the run (as for any executio; an approved test account and its scoped account policy: credentials are supplied by enviro; the owner's authorization for possibly state-changing steps (navigation recovery does not ; authorization for a credential change of the shared test account and for the restoring res; separate authorization for the cleanup (it is not an exact inverse)
- Priority P1 (factors: auth_or_session, form_input, path_performed, state_changing); evidence confidence medium; execution risk high
- Review: expectation review required; review blockers: none; open approval conditions: evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified; a specification or source-derived expectation or cleanup is a proposal not yet reviewed by the owner; an isolated or disposable starting state is required (a snapshot measures state, it does not establish isolation); the cleanup is not an exact inverse; the case depends on state established elsewhere; the sessions are not joined
- Execution: not authorized (approval would not authorize it); also covered by Q1-1cae645ca44570af, Q1-3d397ae41e900356, Q1-530ea5d68989b19a, Q1-c7f5c8be0ab1e41b, Q1-e33837a81a806a3b

## Q4: permission-dependent behaviour (recorded permission states and dialogs; future authorization required)
(0 cases)

## Q5: error, empty and network-failure (wording signals; recorded error responses; network-failure candidates)
(0 cases)

## Q7: specification-only proposals from authoritative contract rows that no recorded run exercised (a proposal, not a performed workflow)
(4 cases)

### Q7-2803ab9048b493a3 [ready_for_review] Specification-only proposal (timeout_30): tap Timeout 30 seconds
- scope: package me.fixture.authlab; device None; occurrences 0
- Given: the application me.fixture.authlab is in the state named by the contract row: CONFIG; the Settings screen is shown [documented_contract]
- When: tap Timeout 30 seconds (a contract event: no control is recorded)
- Then: the expected result of the contract row applies (see the expected results); runtime behaviour was not observed
- Expected result sources: specification_supplied: Contract row 'timeout_30' (tap Timeout 30 seconds): the application shows Session timeout: 30 seconds; Session timeout set to 30 seconds.
- Test data: no typed value: a timeout choice is a control
- Cleanup (specification_supplied): read the current 'Session timeout: N seconds' on the Settings screen before the test and afterwards choose the Timeout control with the same
- Needs: navigation, persistent_change; authorization: the owner's authorization for the application, the device and the run (as for any executio; authorization for a stored setting change (the session timeout)
- Priority P3 (factors: state_changing); evidence confidence medium; execution risk high
- Review: expectation review required; review blockers: none; open approval conditions: evidence is not integrity-verified (unsealed or unverified seal); a specification or source-derived expectation or cleanup is a proposal not yet reviewed by the owner
- Execution: not authorized (approval would not authorize it)

### Q7-a90df045b4f2aa96 [ready_for_review] Specification-only proposal (reset_fail): wrong code or unknown e-mail, tap Apply reset
- scope: package me.fixture.authlab; device None; occurrences 0
- Given: the application me.fixture.authlab is in the state named by the contract row: RESET; the reset screen is shown [documented_contract]
- When: wrong code or unknown e-mail, tap Apply reset (a contract event: no control is recorded)
- Then: the expected result of the contract row applies (see the expected results); runtime behaviour was not observed
- Expected result sources: specification_supplied: Contract row 'reset_fail' (wrong code or unknown e-mail, tap Apply reset): the application shows Reset failed: wrong code or unknown e-mail.
- Test data: the reset code: a value that differs from the code derived by the documented formula (never written in the plan); the e-mail by reference, or an unknown e-mail
- Cleanup (inferred): no cleanup required: a refused reset stores nothing
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: none); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: evidence is not integrity-verified (unsealed or unverified seal); a specification or source-derived expectation or cleanup is a proposal not yet reviewed by the owner
- Execution: not authorized (approval would not authorize it)

### Q7-b694c56576fbc1c0 [ready_for_review] Specification-only proposal (register_again): tap Register
- scope: package me.fixture.authlab; device None; occurrences 0
- Given: the application me.fixture.authlab is in the state named by the contract row: REGISTER (account exists); an account already exists and the registration screen is shown [documented_contract]
- When: tap Register (a contract event: no control is recorded)
- Then: the expected result of the contract row applies (see the expected results); runtime behaviour was not observed
- Expected result sources: specification_supplied: Contract row 'register_again' (tap Register): the application shows Registration refused: an account already exists.
- Test data: the registration fields are not specified by the row: any values; no value is in the plan
- Cleanup (inferred): no cleanup required: a refused registration stores nothing
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: none); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: evidence is not integrity-verified (unsealed or unverified seal); a specification or source-derived expectation or cleanup is a proposal not yet reviewed by the owner; the case depends on state established elsewhere; the sessions are not joined
- Execution: not authorized (approval would not authorize it)

### Q7-d4bc7c569e55f414 [ready_for_review] Specification-only proposal (access): tap My bookings
- scope: package me.fixture.authlab; device None; occurrences 0
- Given: the application me.fixture.authlab is in the state named by the contract row: HOME_SIGNED_IN; the test account is signed in on the home screen (session not expired) [documented_contract]
- When: tap My bookings (a contract event: no control is recorded)
- Then: the expected result of the contract row applies (see the expected results); runtime behaviour was not observed
- Expected result sources: specification_supplied: Contract row 'access' (tap My bookings): the application shows AuthLab my bookings.
- Test data: no typed value
- Cleanup (inferred): no cleanup required while the session has not expired; the screen position is residue
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: none); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: evidence is not integrity-verified (unsealed or unverified seal); a specification or source-derived expectation or cleanup is a proposal not yet reviewed by the owner; the case depends on state established elsewhere; the sessions are not joined
- Execution: not authorized (approval would not authorize it)

## Coverage gaps and unsupported areas (nothing here means covered)
- **QG:20d324352d6541e4** (unsealed input) input workflow:runs/dev/phase8-validation-20261113/live/workflows/password-reset/workflow.json is unsealed: cases resting on it say so; its current digest does not verify it; to resolve: an integrity record created when the input was written
- **QG:4106e091bccb1511** (unsealed input) input workflow:runs/dev/phase8-validation-20261113/live/workflows/gated-navigation/workflow.json is unsealed: cases resting on it say so; its current digest does not verify it; to resolve: an integrity record created when the input was written
- **QG:47da48b1ad2677d6** (unsealed input) input workflow:runs/dev/phase8-validation-20261113/live/workflows/registration/workflow.json is unsealed: cases resting on it say so; its current digest does not verify it; to resolve: an integrity record created when the input was written
- **QG:4a2aa66fc288f3fc** (build identity) a run's build is not established (run_build): no build identity record exists for this run's device and package; the run's build is unresolved; to resolve: a build identity record for the run
- **QG:4c16bf33fa6f8156** (build identity) a run's build is not established (run_build): no build identity record exists for this run's device and package; the run's build is unresolved; to resolve: a build identity record for the run
- **QG:5516f999bff13d7d** (forms not exercised) the editable field EditText 'input-reset-password' of me.fixture.authlab was never typed into in the recorded evidence: validation behaviour is unobserved; to resolve: an authorized run that exercises the field
- **QG:5b87082d14b507dc** (unexplored areas) run me-20261113T045737-273828a8: result partial_unresolved_or_blocked; 0 unresolved scroll regions, 0 blocked frontiers, 9 pending frontier actions: parts of the application were not explored and no case describes their behaviour; to resolve: a further authorized exploration
- **QG:6964e8e2e5792661** (forms not exercised) the editable field EditText 'input-reg-password' of me.fixture.authlab was never typed into in the recorded evidence: validation behaviour is unobserved; to resolve: an authorized run that exercises the field
- **QG:76703a4804178dce** (permission-dependent) the surface report holds no S4 permission facts (it read 0 permission records, 0 of them sensitive or dangerous; permission operation records are not part of the Phase 12 model, so a surface report carries them only when they are supplied with --permission-event): permission-dependent cases were not planned. This is missing input, not evidence that the application has no permission-dependent functionality; to resolve: a surface report built with the existing --permission-event pathway over the historical permission operation records, or permission inventories with sensitive or dangerous permissions
- **QG:7b7770a115dd6453** (excluded actions) 16 offered actions of me.fixture.authlab on emulator-5554 were skipped (excluded by policy or safety, or unsupported); they are not planned as cases; to resolve: a policy that permits them, or an owner decision
- **QG:83cb42d5f60daf7e** (unsealed input) input workflow:runs/dev/phase8-validation-20261113/live/workflows/session-expiry/workflow.json is unsealed: cases resting on it say so; its current digest does not verify it; to resolve: an integrity record created when the input was written
- **QG:91e271b0ddd5314b** (unsealed input) input workflow:runs/dev/phase8-validation-20261113/live/workflows/login-failure/workflow.json is unsealed: cases resting on it say so; its current digest does not verify it; to resolve: an integrity record created when the input was written
- **QG:a6890ef7d1064bcf** (forms not exercised) the editable field EditText 'input-reset-email' of me.fixture.authlab was never typed into in the recorded evidence: validation behaviour is unobserved; to resolve: an authorized run that exercises the field
- **QG:a86da419d1cd59d3** (forms not exercised) the editable field EditText 'input-reset-code' of me.fixture.authlab was never typed into in the recorded evidence: validation behaviour is unobserved; to resolve: an authorized run that exercises the field
- **QG:ac2351ed4a2de5de** (build identity) a run's build is not established (run_build): no build identity record exists for this run's device and package; the run's build is unresolved; to resolve: a build identity record for the run
- **QG:b0bd3207c067e28e** (forms not exercised) the editable field EditText 'input-reg-email' of me.fixture.authlab was never typed into in the recorded evidence: validation behaviour is unobserved; to resolve: an authorized run that exercises the field
- **QG:b9f7fe192756d396** (unexplored areas) run me-20261113T051222-72191f01: result partial_unresolved_or_blocked; 0 unresolved scroll regions, 0 blocked frontiers, 10 pending frontier actions: parts of the application were not explored and no case describes their behaviour; to resolve: a further authorized exploration
- **QG:c76218567ea7f100** (unexplored areas) run me-20261113T050149-a8fa9d38: result partial_unresolved_or_blocked; 0 unresolved scroll regions, 0 blocked frontiers, 17 pending frontier actions: parts of the application were not explored and no case describes their behaviour; to resolve: a further authorized exploration
- **QG:c8182b0ddc69d590** (unexplored areas) run me-20261113T050006-2290a7e8: result partial_unresolved_or_blocked; 0 unresolved scroll regions, 0 blocked frontiers, 9 pending frontier actions: parts of the application were not explored and no case describes their behaviour; to resolve: a further authorized exploration
- **QG:d5f87f879809354c** (forms not exercised) the editable field EditText 'input-password' of me.fixture.authlab was never typed into in the recorded evidence: validation behaviour is unobserved; to resolve: an authorized run that exercises the field
- **QG:e9bd29d148da6cc3** (forms not exercised) the editable field EditText 'input-email' of me.fixture.authlab was never typed into in the recorded evidence: validation behaviour is unobserved; to resolve: an authorized run that exercises the field
- **QG:f1c7a891136764ce** (build identity) a run's build is not established (run_build): no build identity record exists for this run's device and package; the run's build is unresolved; to resolve: a build identity record for the run
- **QG:f58e87d632d85b9c** (unexplored areas) run me-20261113T050830-378c27be: result partial_unresolved_or_blocked; 0 unresolved scroll regions, 0 blocked frontiers, 16 pending frontier actions: parts of the application were not explored and no case describes their behaviour; to resolve: a further authorized exploration
- **QG:fabbd67c00e6a342** (unsealed input) input workflow:runs/dev/phase8-validation-20261113/live/workflows/logout-loss-of-access/workflow.json is unsealed: cases resting on it say so; its current digest does not verify it; to resolve: an integrity record created when the input was written
- **QG:fb51880566f86cfb** (unsealed input) input workflow:runs/dev/phase8-validation-20261113/live/workflows/booking/workflow.json is unsealed: cases resting on it say so; its current digest does not verify it; to resolve: an integrity record created when the input was written
- **QG:fe2d34280c4e73f9** (unsealed input) input workflow:runs/dev/phase8-validation-20261113/live/workflows/login-success/workflow.json is unsealed: cases resting on it say so; its current digest does not verify it; to resolve: an integrity record created when the input was written
- **QG:ff74e0a66dbf3d84** (build identity) a run's build is not established (run_build): no build identity record exists for this run's device and package; the run's build is unresolved; to resolve: a build identity record for the run

## Tracing
`me.py qa trace --qa DIR --root ROOT --id ID` re-resolves a case's evidence and shows its expectation sources, qualifications and blockers.

