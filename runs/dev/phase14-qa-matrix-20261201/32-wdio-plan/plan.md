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
- [warning] LED-HIGH-EXCLUSION: 56 of 112 transitions items of com.wdiodemoapp are excluded, unsupported or blocked: the plan says nothing about their behaviour
- [warning] HISTORICAL-INCONSISTENCY: 1 control(s) are recorded as performed in a state record without a matching action record: the old records disagree and the control stays unplanned
- [warning] LED-HIGH-EXCLUSION: 31 of 70 controls items of com.wdiodemoapp are excluded, unsupported or blocked: the plan says nothing about their behaviour
- [info] SEQUENCE-FRAGMENTS: 21 chain(s) of performed actions are shorter than the minimum sequence length and are planned per transition only
- [info] NOT-PERFORMED: 56 action record(s) say the action was not performed: they are excluded, not covered

## Planning coverage ledger (dispositions only: nothing is tested or passed)
- controls: discovered 70, linked_to_planned_case 28, candidate_requiring_information 11, blocked 0, excluded_with_reason 31, unsupported 0, unaccounted 0
- forms_fields: discovered 4, linked_to_planned_case 1, candidate_requiring_information 3, blocked 0, excluded_with_reason 0, unsupported 0, unaccounted 0
- permission_scenarios: discovered 13, linked_to_planned_case 12, candidate_requiring_information 0, blocked 0, excluded_with_reason 1, unsupported 0, unaccounted 0
- recorded_sequences: discovered 10, linked_to_planned_case 10, candidate_requiring_information 0, blocked 0, excluded_with_reason 0, unsupported 0, unaccounted 0
- states: discovered 16, linked_to_planned_case 15, candidate_requiring_information 0, blocked 0, excluded_with_reason 1, unsupported 0, unaccounted 0
- transitions: discovered 112, linked_to_planned_case 56, candidate_requiring_information 0, blocked 0, excluded_with_reason 49, unsupported 7, unaccounted 0
- unaccounted items are defects and appear in findings; the full ledger is in ledger.jsonl

## Journeys (workflow-first)
- {"recorded_sequence": 10}; no inferred candidate workflow was generated: a journey needs recorded evidence of an ordered sequence (a recorded workflow, or consecutive performed actions with state continuity)

## Counts
- cases: 98 (executed: 0; covered by execution: 0)
- by status: {"candidate": 28, "ready_for_review": 70}
- by expectation source: {"observed": 70, "unknown": 28}
- expectation review required: 98; cleanup unknown: 95
- priority tiers: {"P2": 47, "P3": 51}; evidence confidence: {"low": 12, "medium": 70, "none": 16}; execution risk: {"low": 70, "medium": 28}
- coverage gaps: 14; occurrences reconciled into existing cases: 14
- counted separately: {"candidates_by_kind": {"form_input_candidate": 16, "permission_dependent_behaviour_candidate": 12}, "coverage_gaps": 14, "permission_cases": 16, "recorded_input_cases": 2, "recorded_sequence_cases": 10, "state_changing_operation_cases": 0, "transition_cases": 42, "workflow_cases": 0}
- cleanup by source: {"inferred": 3, "unknown": 95}; open approval conditions: {"cleanup is unknown": 95, "evidence is not integrity-verified (unsealed or unverified seal)": 67, "identity or attribution is qualified": 98, "the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct": 70}
- the case total is a count of PLAN ENTRIES, not of unique application features: a typed action is both a Q1 transition and a Q2 recorded input, a workflow step is also a Q1 transition, and a candidate is not coverage; cases_overlapping_another_rule_or_case says how many entries share a performed action with another entry (34 entries overlap another entry)

## Q1: testable screens and transitions (recorded transitions; untested candidate actions)
(42 cases)

### Q1-0053a7db172681a4 [ready_for_review] From the MainActivity screen, tap 'Forms' (Button): explorer outcome known_state [visible text: ['Active', 'Buttons', 'Click to turn the switch ON', 'Dropdown', 'Dropdown:'] -> ['FULLY OPEN SOURCE', 'GREAT COMMUNITY', 'Swipe horizontal', 'Swipe-screen', 'card']]
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 06fe7ed0) as recorded in state S0005 of run me-20261022T062504-f3473a95; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Forms' (Button)
- Then: the explorer classified the result as 'known_state' (the MainActivity screen, screen family 73d8c0b4); visible change: between captures C0018 and C0019 the visible texts changed (18 removed, 9 added; control/text labels ['Active', 'Buttons', 'Click to turn the switch ON', 'Dropdown', 'Dropdown:'] replaced by ['FULLY OPEN SOURCE', 'GREAT COMMUNITY', 'Swipe horizontal', 'Swipe-screen', 'card']; fingerprint layers differing: l2, l3, viewport, order, content_outside); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'known_state' (a state-family classification) and visible change: between captures C0018 and C0019 the visible texts change
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it)

### Q1-011d81418fa192ce [ready_for_review] From the MainActivity screen, tap 'Menu' (Button): explorer outcome new_state
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 06fe7ed0) as recorded in state S0005 of run me-20261022T062504-f3473a95; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Menu' (Button)
- Then: the explorer classified the result as 'new_state' (the MainActivity screen, screen family 5bc55d79); visible change: no visible comparison is possible (5 other action(s) of the run happened between the nearest captures (C0021 and C0022), so a difference cannot be attributed to this action); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'new_state' (a state-family classification) and visible change: no visible comparison is possible (5 other action(s) of the
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q3-69026e8b78c40e72

### Q1-071adb2622a408b2 [ready_for_review] From the MainActivity screen, back 'BACK' (control): explorer outcome known_state [visible text: ['Demo app for the appium-boilerplate', 'Home-screen', 'Support', 'WEBDRIVER', '\U000f0032'] -> ['Active', 'Buttons', 'Click to turn the switch ON', 'Dropdown', 'Dropdown:']]
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 947a558e) as recorded in state S0002 of run me-20261022T062504-f3473a95; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: back the control 'BACK' (control)
- Then: the explorer classified the result as 'known_state' (the MainActivity screen, screen family 59053019); visible change: between captures C0037 and C0038 the visible texts changed (6 removed, 17 added; control/text labels ['Demo app for the appium-boilerplate', 'Home-screen', 'Support', 'WEBDRIVER', '\U000f0032'] replaced by ['Active', 'Buttons', 'Click to turn the switch ON', 'Dropdown', 'Dropdown:']; fingerprint layers differing: l2, l3, viewport, order, content_outside); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'known_state' (a state-family classification) and visible change: between captures C0037 and C0038 the visible texts change
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it)

### Q1-0a4231cf82ba9485 [ready_for_review] From the MainActivity screen, tap 'Menu' (Button): explorer outcome known_state
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 59053019) as recorded in state S0001 of run me-20261022T062504-f3473a95; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Menu' (Button)
- Then: the explorer classified the result as 'known_state' (the MainActivity screen, screen family 5bc55d79); visible change: no visible comparison is possible (no capture before and after the action by time); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'known_state' (a state-family classification) and visible change: no visible comparison is possible (no capture before and 
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it)

### Q1-16ab62b2594f97cf [ready_for_review] From the MainActivity screen, tap 'Menu' (Button): explorer outcome known_state [visible text: ['Data', 'Permissions', 'side-menu-item-data-management', 'side-menu-item-drag', 'side-menu-item-forms'] -> ['Demo app for the appium-boilerplate', 'Drag', 'Forms', 'Home', 'Home-screen']]
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 9e60e2bd) as recorded in state S0004 of run me-20261022T062504-f3473a95; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Menu' (Button)
- Then: the explorer classified the result as 'known_state' (the MainActivity screen, screen family 5bc55d79); visible change: between captures C0025 and C0026 the visible texts changed (22 removed, 14 added; control/text labels ['Data', 'Permissions', 'side-menu-item-data-management', 'side-menu-item-drag', 'side-menu-item-forms'] replaced by ['Demo app for the appium-boilerplate', 'Drag', 'Forms', 'Home', 'Home-screen']; fingerprint layers differing: l1, l2, l3, viewport, order, content_outside); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'known_state' (a state-family classification) and visible change: between captures C0025 and C0026 the visible texts change
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it)

### Q1-18b81ed30c99362d [ready_for_review] From the MainActivity screen, tap 'Login' (Button): explorer outcome known_state [visible text: ['Email', 'LOGIN', 'Login', 'Login / Sign up Form', 'Login-screen'] -> ['Active', 'Buttons', 'Click to turn the switch ON', 'Dropdown', 'Dropdown:']]
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 9e60e2bd) as recorded in state S0004 of run me-20261022T062504-f3473a95; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Login' (Button)
- Then: the explorer classified the result as 'known_state' (the MainActivity screen, screen family 947a558e); visible change: between captures C0012 and C0013 the visible texts changed (13 removed, 18 added; control/text labels ['Email', 'LOGIN', 'Login', 'Login / Sign up Form', 'Login-screen'] replaced by ['Active', 'Buttons', 'Click to turn the switch ON', 'Dropdown', 'Dropdown:']; fingerprint layers differing: l2, l3, viewport, order, content_outside); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'known_state' (a state-family classification) and visible change: between captures C0012 and C0013 the visible texts change
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it)

### Q1-1cdcc59cf2b36d35 [ready_for_review] From the MainActivity screen, input '(label not copied)' (EditText): explorer outcome input_unverified
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 73d8c0b4) as recorded in state S0003 of run me-20261022T062504-f3473a95; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: input the control '(label not copied)' (EditText)
- Then: the explorer classified the result as 'input_unverified' with no new screen recorded; visible change: no visible comparison is possible (capture timestamps have one-second resolution and capture C0030 falls in the same second as the action, so its order relative to the action is not established); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'input_unverified' (a state-family classification) and visible change: no visible comparison is possible (capture timestamp
- Test data: a synthetic marker value or an account reference as defined for the test (never a stored credential)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: form_input, path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q2-8f3903ccea877d67, Q3-d61befcdc86f0f49

### Q1-22b11ed375004e3e [ready_for_review] From the MainActivity screen, tap 'Home' (Button): explorer outcome known_state [visible text: ['Demo app for the appium-boilerplate', 'Home-screen', 'Support', 'WEBDRIVER', '\U000f0032'] -> ['Email', 'LOGIN', 'Login', 'Login / Sign up Form', 'Login-screen']]
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 06fe7ed0) as recorded in state S0005 of run me-20261022T062504-f3473a95; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Home' (Button)
- Then: the explorer classified the result as 'known_state' (the MainActivity screen, screen family 59053019); visible change: between captures C0016 and C0017 the visible texts changed (6 removed, 13 added; control/text labels ['Demo app for the appium-boilerplate', 'Home-screen', 'Support', 'WEBDRIVER', '\U000f0032'] replaced by ['Email', 'LOGIN', 'Login', 'Login / Sign up Form', 'Login-screen']; fingerprint layers differing: l2, l3, viewport, order, content_outside); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'known_state' (a state-family classification) and visible change: between captures C0016 and C0017 the visible texts change
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q3-36b72d5caaa0cf47

### Q1-33381b676ee4dd70 [ready_for_review] From the MainActivity screen, tap 'Forms' (Button): explorer outcome new_state
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 2
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 947a558e) as recorded in state S0002 of run me-20261028T081844-230fd9ec; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Forms' (Button)
- Then: the explorer classified the result as 'new_state' (the MainActivity screen, screen family 73d8c0b4); visible change: no visible comparison is possible (7 other action(s) of the run happened between the nearest captures (C0006 and C0007), so a difference cannot be attributed to this action); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'new_state' (a state-family classification) and visible change: no visible comparison is possible (7 other action(s) of the
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q3-47801bd4ddcbd16a, Q3-8701b8983709a24c

### Q1-382986e3c080890c [ready_for_review] From the MainActivity screen, tap '(unlabelled control)' (ViewGroup): explorer outcome no_change (same screen family)
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 5bc55d79) as recorded in state S0006 of run me-20261022T062504-f3473a95; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control '(unlabelled control)' (ViewGroup)
- Then: the explorer classified the result as 'no_change' with no new screen recorded; visible change: no visible comparison is possible (capture timestamps have one-second resolution and capture C0022 falls in the same second as the action, so its order relative to the action is not established); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'no_change' (a state-family classification) and visible change: no visible comparison is possible (capture timestamps have 
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q3-69026e8b78c40e72

### Q1-38ab720a547a5038 [ready_for_review] From the MainActivity screen, tap 'Menu' (Button): explorer outcome known_state [visible text: ['Data', 'Permissions', 'side-menu-item-data-management', 'side-menu-item-drag', 'side-menu-item-forms'] -> ['Demo app for the appium-boilerplate', 'Drag', 'Forms', 'Home', 'Home-screen']]
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 947a558e) as recorded in state S0002 of run me-20261022T062504-f3473a95; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Menu' (Button)
- Then: the explorer classified the result as 'known_state' (the MainActivity screen, screen family 5bc55d79); visible change: between captures C0036 and C0037 the visible texts changed (22 removed, 14 added; control/text labels ['Data', 'Permissions', 'side-menu-item-data-management', 'side-menu-item-drag', 'side-menu-item-forms'] replaced by ['Demo app for the appium-boilerplate', 'Drag', 'Forms', 'Home', 'Home-screen']; fingerprint layers differing: l1, l2, l3, viewport, order, content_outside); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'known_state' (a state-family classification) and visible change: between captures C0036 and C0037 the visible texts change
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it)

### Q1-468cd9e2c7fb1012 [ready_for_review] From the MainActivity screen, tap 'Login' (Button): explorer outcome no_change (same screen family)
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 2
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 947a558e) as recorded in state S0002 of run me-20261022T062504-f3473a95; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Login' (Button)
- Then: the explorer classified the result as 'no_change' with no new screen recorded; visible change: no visible comparison is possible (capture timestamps have one-second resolution and capture C0005 falls in the same second as the action, so its order relative to the action is not established); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'no_change' (a state-family classification) and visible change: no visible comparison is possible (capture timestamps have 
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q3-47801bd4ddcbd16a, Q3-8701b8983709a24c

### Q1-47c43333a831896d [ready_for_review] From the MainActivity screen, tap 'Login' (Button): explorer outcome new_state
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 2
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 59053019) as recorded in state S0001 of run me-20261028T081844-230fd9ec; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Login' (Button)
- Then: the explorer classified the result as 'new_state' (the MainActivity screen, screen family 947a558e); visible change: no visible comparison is possible (6 other action(s) of the run happened between the nearest captures (C0003 and C0004), so a difference cannot be attributed to this action); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'new_state' (a state-family classification) and visible change: no visible comparison is possible (6 other action(s) of the
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q3-1b0064e82e7fbcee, Q3-b53c329872385a3d

### Q1-481bd490d2ff9cc0 [ready_for_review] From the MainActivity screen, tap 'Drag' (Button): explorer outcome known_state [visible text: ['Drag', 'Drag and Drop', 'Drag-drop-screen', 'Forms', 'Home'] -> ['Data', 'Permissions', 'side-menu-item-data-management', 'side-menu-item-drag', 'side-menu-item-forms']]
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 59053019) as recorded in state S0001 of run me-20261022T062504-f3473a95; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Drag' (Button)
- Then: the explorer classified the result as 'known_state' (the MainActivity screen, screen family 06fe7ed0); visible change: between captures C0040 and C0041 the visible texts changed (31 removed, 22 added; control/text labels ['Drag', 'Drag and Drop', 'Drag-drop-screen', 'Forms', 'Home'] replaced by ['Data', 'Permissions', 'side-menu-item-data-management', 'side-menu-item-drag', 'side-menu-item-forms']; fingerprint layers differing: l1, l2, l3, viewport, order, content_outside); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'known_state' (a state-family classification) and visible change: between captures C0040 and C0041 the visible texts change
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it)

### Q1-4924a7018968ff1f [ready_for_review] From the MainActivity screen, tap 'Login' (Button): explorer outcome known_state
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 2
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 73d8c0b4) as recorded in state S0003 of run me-20261028T081844-230fd9ec; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Login' (Button)
- Then: the explorer classified the result as 'known_state' (the MainActivity screen, screen family 947a558e); visible change: no visible comparison is possible (1 other action(s) of the run happened between the nearest captures (C0008 and C0009), so a difference cannot be attributed to this action); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'known_state' (a state-family classification) and visible change: no visible comparison is possible (1 other action(s) of t
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it)

### Q1-4db8a6bb1603e059 [ready_for_review] From the MainActivity screen, back 'BACK' (control): explorer outcome known_state [visible text: ['Demo app for the appium-boilerplate', 'Home-screen', 'Support', 'WEBDRIVER', '\U000f0032'] -> ['Drag and Drop', 'Drag-drop-screen', 'drag-c1', 'drag-c2', 'drag-c3']]
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 9e60e2bd) as recorded in state S0004 of run me-20261022T062504-f3473a95; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: back the control 'BACK' (control)
- Then: the explorer classified the result as 'known_state' (the MainActivity screen, screen family 59053019); visible change: between captures C0026 and C0027 the visible texts changed (6 removed, 23 added; control/text labels ['Demo app for the appium-boilerplate', 'Home-screen', 'Support', 'WEBDRIVER', '\U000f0032'] replaced by ['Drag and Drop', 'Drag-drop-screen', 'drag-c1', 'drag-c2', 'drag-c3']; fingerprint layers differing: l1, l2, l3, viewport, order, content_outside); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'known_state' (a state-family classification) and visible change: between captures C0026 and C0027 the visible texts change
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it)

### Q1-4de734bd39cb0b06 [ready_for_review] From the MainActivity screen, scroll '(unlabelled control)' (control): explorer outcome scroll_no_motion
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 73d8c0b4) as recorded in state S0002 of run me-20261023T065013-106a705d; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: scroll the control '(unlabelled control)' (control)
- Then: the explorer classified the result as 'scroll_no_motion' with no new screen recorded; visible change: no visible comparison is possible (capture timestamps have one-second resolution and capture C0003 falls in the same second as the action, so its order relative to the action is not established); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'scroll_no_motion' (a state-family classification) and visible change: no visible comparison is possible (capture timestamp
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q3-6b3e5cff6d6f0c89

### Q1-50213bc5cec81e29 [ready_for_review] From the MainActivity screen, back 'BACK' (control): explorer outcome known_state [visible text: ['Demo app for the appium-boilerplate', 'Drag', 'Forms', 'Home', 'Home-screen'] -> ['Data', 'Permissions', 'side-menu-item-data-management', 'side-menu-item-drag', 'side-menu-item-forms']]
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 06fe7ed0) as recorded in state S0005 of run me-20261022T062504-f3473a95; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: back the control 'BACK' (control)
- Then: the explorer classified the result as 'known_state' (the MainActivity screen, screen family 59053019); visible change: between captures C0024 and C0025 the visible texts changed (14 removed, 22 added; control/text labels ['Demo app for the appium-boilerplate', 'Drag', 'Forms', 'Home', 'Home-screen'] replaced by ['Data', 'Permissions', 'side-menu-item-data-management', 'side-menu-item-drag', 'side-menu-item-forms']; fingerprint layers differing: l1, l2, l3, viewport, order, content_outside); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'known_state' (a state-family classification) and visible change: between captures C0024 and C0025 the visible texts change
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q3-69026e8b78c40e72

### Q1-520cee65a82d9217 [ready_for_review] From the MainActivity screen, tap 'Swipe' (Button): explorer outcome known_state [visible text: ['FULLY OPEN SOURCE', 'GREAT COMMUNITY', 'Swipe horizontal', 'Swipe-screen', 'card'] -> ['Drag and Drop', 'Drag-drop-screen', 'drag-c1', 'drag-c2', 'drag-c3']]
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 947a558e) as recorded in state S0002 of run me-20261022T062504-f3473a95; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Swipe' (Button)
- Then: the explorer classified the result as 'known_state' (the MainActivity screen, screen family 9e60e2bd); visible change: between captures C0034 and C0035 the visible texts changed (9 removed, 23 added; control/text labels ['FULLY OPEN SOURCE', 'GREAT COMMUNITY', 'Swipe horizontal', 'Swipe-screen', 'card'] replaced by ['Drag and Drop', 'Drag-drop-screen', 'drag-c1', 'drag-c2', 'drag-c3']; fingerprint layers differing: l1, l2, l3, viewport, order, content_outside); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'known_state' (a state-family classification) and visible change: between captures C0034 and C0035 the visible texts change
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it)

### Q1-5493150ab8f71226 [ready_for_review] From the MainActivity screen, tap 'Drag' (Button): explorer outcome new_state
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 2
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 9e60e2bd) as recorded in state S0004 of run me-20261022T062504-f3473a95; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Drag' (Button)
- Then: the explorer classified the result as 'new_state' (the MainActivity screen, screen family 06fe7ed0); visible change: no visible comparison is possible (2 other action(s) of the run happened between the nearest captures (C0015 and C0016), so a difference cannot be attributed to this action); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'new_state' (a state-family classification) and visible change: no visible comparison is possible (2 other action(s) of the
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q3-36b72d5caaa0cf47

### Q1-5bb807cc74e87285 [ready_for_review] From the MainActivity screen, tap 'Login' (Button): explorer outcome known_state [visible text: ['Email', 'LOGIN', 'Login', 'Login / Sign up Form', 'Login-screen'] -> ['Active', 'Buttons', 'Click to turn the switch ON', 'Dropdown', 'Dropdown:']]
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 9e60e2bd) as recorded in state S0004 of run me-20261028T081844-230fd9ec; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Login' (Button)
- Then: the explorer classified the result as 'known_state' (the MainActivity screen, screen family 947a558e); visible change: between captures C0012 and C0013 the visible texts changed (13 removed, 17 added; control/text labels ['Email', 'LOGIN', 'Login', 'Login / Sign up Form', 'Login-screen'] replaced by ['Active', 'Buttons', 'Click to turn the switch ON', 'Dropdown', 'Dropdown:']; fingerprint layers differing: l2, l3, viewport, order, content_outside); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'known_state' (a state-family classification) and visible change: between captures C0012 and C0013 the visible texts change
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it)

### Q1-5ed400914d004837 [ready_for_review] From the MainActivity screen, back 'BACK' (control): explorer outcome known_state [visible text: ['Active', 'Buttons', 'Click to turn the switch ON', 'Dropdown', 'Dropdown:'] -> ['Demo app for the appium-boilerplate', 'Home-screen', 'Support', 'WEBDRIVER', '\U000f0032']]
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family a51263e4) as recorded in state S0007 of run me-20261022T062504-f3473a95; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: back the control 'BACK' (control)
- Then: the explorer classified the result as 'known_state' (the MainActivity screen, screen family 73d8c0b4); visible change: between captures C0032 and C0033 the visible texts changed (17 removed, 6 added; control/text labels ['Active', 'Buttons', 'Click to turn the switch ON', 'Dropdown', 'Dropdown:'] replaced by ['Demo app for the appium-boilerplate', 'Home-screen', 'Support', 'WEBDRIVER', '\U000f0032']; fingerprint layers differing: l2, l3, viewport, order, content_outside); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'known_state' (a state-family classification) and visible change: between captures C0032 and C0033 the visible texts change
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q3-d61befcdc86f0f49

### Q1-6507aa5ecee29c64 [ready_for_review] From the MainActivity screen, tap 'Swipe' (Button): explorer outcome known_state
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 06fe7ed0) as recorded in state S0005 of run me-20261022T062504-f3473a95; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Swipe' (Button)
- Then: the explorer classified the result as 'known_state' (the MainActivity screen, screen family 9e60e2bd); visible change: no visible comparison is possible (1 other action(s) of the run happened between the nearest captures (C0019 and C0020), so a difference cannot be attributed to this action); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'known_state' (a state-family classification) and visible change: no visible comparison is possible (1 other action(s) of t
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it)

### Q1-8b776eed1fd1486d [ready_for_review] From the MainActivity screen, tap 'Drag' (Button): explorer outcome known_state [visible text: ['Drag', 'Drag and Drop', 'Drag-drop-screen', 'Forms', 'Home'] -> ['Data', 'Permissions', 'side-menu-item-data-management', 'side-menu-item-drag', 'side-menu-item-forms']]
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 947a558e) as recorded in state S0002 of run me-20261022T062504-f3473a95; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Drag' (Button)
- Then: the explorer classified the result as 'known_state' (the MainActivity screen, screen family 06fe7ed0); visible change: between captures C0035 and C0036 the visible texts changed (31 removed, 22 added; control/text labels ['Drag', 'Drag and Drop', 'Drag-drop-screen', 'Forms', 'Home'] replaced by ['Data', 'Permissions', 'side-menu-item-data-management', 'side-menu-item-drag', 'side-menu-item-forms']; fingerprint layers differing: l1, l2, l3, viewport, order, content_outside); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'known_state' (a state-family classification) and visible change: between captures C0035 and C0036 the visible texts change
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it)

### Q1-91fc4ef431ab0f5c [ready_for_review] From the MainActivity screen, tap 'Forms' (Button): explorer outcome known_state
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 2
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 9e60e2bd) as recorded in state S0004 of run me-20261022T062504-f3473a95; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Forms' (Button)
- Then: the explorer classified the result as 'known_state' (the MainActivity screen, screen family 73d8c0b4); visible change: no visible comparison is possible (1 other action(s) of the run happened between the nearest captures (C0013 and C0014), so a difference cannot be attributed to this action); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'known_state' (a state-family classification) and visible change: no visible comparison is possible (1 other action(s) of t
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it)

### Q1-9641f1b2516fc48d [ready_for_review] From the MainActivity screen, tap 'Dropdown' (ViewGroup): explorer outcome new_state
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 73d8c0b4) as recorded in state S0003 of run me-20261022T062504-f3473a95; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Dropdown' (ViewGroup)
- Then: the explorer classified the result as 'new_state' (the MainActivity screen, screen family a51263e4); visible change: no visible comparison is possible (4 other action(s) of the run happened between the nearest captures (C0031 and C0032), so a difference cannot be attributed to this action); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'new_state' (a state-family classification) and visible change: no visible comparison is possible (4 other action(s) of the
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q3-d61befcdc86f0f49

### Q1-96a17f8edac83685 [ready_for_review] From the MainActivity screen, tap 'Forms' (Button): explorer outcome known_state [visible text: ['Active', 'Buttons', 'Click to turn the switch ON', 'Dropdown', 'Dropdown:'] -> ['FULLY OPEN SOURCE', 'GREAT COMMUNITY', 'Swipe horizontal', 'Swipe-screen', 'card']]
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 59053019) as recorded in state S0001 of run me-20261022T062504-f3473a95; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Forms' (Button)
- Then: the explorer classified the result as 'known_state' (the MainActivity screen, screen family 73d8c0b4); visible change: between captures C0038 and C0039 the visible texts changed (17 removed, 9 added; control/text labels ['Active', 'Buttons', 'Click to turn the switch ON', 'Dropdown', 'Dropdown:'] replaced by ['FULLY OPEN SOURCE', 'GREAT COMMUNITY', 'Swipe horizontal', 'Swipe-screen', 'card']; fingerprint layers differing: l2, l3, viewport, order, content_outside); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'known_state' (a state-family classification) and visible change: between captures C0038 and C0039 the visible texts change
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it)

### Q1-99e28a160a9760a8 [ready_for_review] From the MainActivity screen, tap 'Home' (Button): explorer outcome known_state [visible text: ['Demo app for the appium-boilerplate', 'Home-screen', 'Support', 'WEBDRIVER', '\U000f0032'] -> ['Email', 'LOGIN', 'Login', 'Login / Sign up Form', 'Login-screen']]
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 2
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 73d8c0b4) as recorded in state S0003 of run me-20261022T062504-f3473a95; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Home' (Button)
- Then: the explorer classified the result as 'known_state' (the MainActivity screen, screen family 59053019); visible change: between captures C0007 and C0008 the visible texts changed (6 removed, 13 added; control/text labels ['Demo app for the appium-boilerplate', 'Home-screen', 'Support', 'WEBDRIVER', '\U000f0032'] replaced by ['Email', 'LOGIN', 'Login', 'Login / Sign up Form', 'Login-screen']; fingerprint layers differing: l2, l3, viewport, order, content_outside); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'known_state' (a state-family classification) and visible change: between captures C0007 and C0008 the visible texts change
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q3-47801bd4ddcbd16a, Q3-8701b8983709a24c

### Q1-9ad52e2d8a4fa2a0 [ready_for_review] From the MainActivity screen, tap 'Drag' (Button): explorer outcome no_change (same screen family)
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 06fe7ed0) as recorded in state S0005 of run me-20261022T062504-f3473a95; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Drag' (Button)
- Then: the explorer classified the result as 'no_change' with no new screen recorded; visible change: no visible comparison is possible (capture timestamps have one-second resolution and capture C0020 falls in the same second as the action, so its order relative to the action is not established); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'no_change' (a state-family classification) and visible change: no visible comparison is possible (capture timestamps have 
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q3-69026e8b78c40e72

### Q1-9e913c74a82c14db [ready_for_review] From the MainActivity screen, back 'BACK' (control): explorer outcome known_state [visible text: ['Drag and Drop', 'Drag-drop-screen', 'drag-c1', 'drag-c2', 'drag-c3'] -> ['Demo app for the appium-boilerplate', 'Home-screen', 'Support', 'WEBDRIVER', '\U000f0032']]
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 5bc55d79) as recorded in state S0006 of run me-20261022T062504-f3473a95; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: back the control 'BACK' (control)
- Then: the explorer classified the result as 'known_state' (the MainActivity screen, screen family 06fe7ed0); visible change: between captures C0023 and C0024 the visible texts changed (23 removed, 6 added; control/text labels ['Drag and Drop', 'Drag-drop-screen', 'drag-c1', 'drag-c2', 'drag-c3'] replaced by ['Demo app for the appium-boilerplate', 'Home-screen', 'Support', 'WEBDRIVER', '\U000f0032']; fingerprint layers differing: l1, l2, l3, viewport, order, content_outside); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'known_state' (a state-family classification) and visible change: between captures C0023 and C0024 the visible texts change
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q3-69026e8b78c40e72

### Q1-a4d739f95312698f [ready_for_review] From the MainActivity screen, tap 'Home' (Button): explorer outcome known_state [visible text: ['Demo app for the appium-boilerplate', 'Home-screen', 'Support', 'WEBDRIVER', '\U000f0032'] -> ['Email', 'LOGIN', 'Login', 'Login / Sign up Form', 'Login-screen']]
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 2
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 9e60e2bd) as recorded in state S0004 of run me-20261022T062504-f3473a95; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Home' (Button)
- Then: the explorer classified the result as 'known_state' (the MainActivity screen, screen family 59053019); visible change: between captures C0011 and C0012 the visible texts changed (6 removed, 13 added; control/text labels ['Demo app for the appium-boilerplate', 'Home-screen', 'Support', 'WEBDRIVER', '\U000f0032'] replaced by ['Email', 'LOGIN', 'Login', 'Login / Sign up Form', 'Login-screen']; fingerprint layers differing: l2, l3, viewport, order, content_outside); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'known_state' (a state-family classification) and visible change: between captures C0011 and C0012 the visible texts change
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q3-51adb97a9762d62e, Q3-6e108b0f9c81fe8f

### Q1-a68782409f4553ff [ready_for_review] From the MainActivity screen, tap 'Login' (Button): explorer outcome known_state [visible text: ['Email', 'LOGIN', 'Login', 'Login / Sign up Form', 'Login-screen'] -> ['Active', 'Buttons', 'Click to turn the switch ON', 'Dropdown', 'Dropdown:']]
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 06fe7ed0) as recorded in state S0005 of run me-20261022T062504-f3473a95; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Login' (Button)
- Then: the explorer classified the result as 'known_state' (the MainActivity screen, screen family 947a558e); visible change: between captures C0017 and C0018 the visible texts changed (13 removed, 18 added; control/text labels ['Email', 'LOGIN', 'Login', 'Login / Sign up Form', 'Login-screen'] replaced by ['Active', 'Buttons', 'Click to turn the switch ON', 'Dropdown', 'Dropdown:']; fingerprint layers differing: l2, l3, viewport, order, content_outside); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'known_state' (a state-family classification) and visible change: between captures C0017 and C0018 the visible texts change
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it)

### Q1-ae46b9eb5773ac15 [ready_for_review] From the MainActivity screen, tap 'Drag' (Button): explorer outcome known_state [visible text: ['Drag', 'Drag and Drop', 'Drag-drop-screen', 'Forms', 'Home'] -> ['Data', 'Permissions', 'side-menu-item-data-management', 'side-menu-item-drag', 'side-menu-item-forms']]
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 73d8c0b4) as recorded in state S0003 of run me-20261022T062504-f3473a95; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Drag' (Button)
- Then: the explorer classified the result as 'known_state' (the MainActivity screen, screen family 06fe7ed0); visible change: between captures C0027 and C0028 the visible texts changed (31 removed, 22 added; control/text labels ['Drag', 'Drag and Drop', 'Drag-drop-screen', 'Forms', 'Home'] replaced by ['Data', 'Permissions', 'side-menu-item-data-management', 'side-menu-item-drag', 'side-menu-item-forms']; fingerprint layers differing: l1, l2, l3, viewport, order, content_outside); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'known_state' (a state-family classification) and visible change: between captures C0027 and C0028 the visible texts change
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it)

### Q1-afc0186e39755c44 [ready_for_review] From the MainActivity screen, tap 'Home' (Button): explorer outcome no_change (same screen family)
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 2
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 59053019) as recorded in state S0001 of run me-20261028T081844-230fd9ec; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Home' (Button)
- Then: the explorer classified the result as 'no_change' with no new screen recorded; visible change: no visible comparison is possible (capture timestamps have one-second resolution and capture C0002 falls in the same second as the action, so its order relative to the action is not established); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'no_change' (a state-family classification) and visible change: no visible comparison is possible (capture timestamps have 
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q3-1b0064e82e7fbcee, Q3-b53c329872385a3d

### Q1-b0da9dc2fcff55af [ready_for_review] From the MainActivity screen, tap 'Swipe' (Button): explorer outcome new_state
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 3
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 73d8c0b4) as recorded in state S0003 of run me-20261022T062504-f3473a95; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Swipe' (Button)
- Then: the explorer classified the result as 'new_state' (the MainActivity screen, screen family 9e60e2bd); visible change: no visible comparison is possible (1 other action(s) of the run happened between the nearest captures (C0010 and C0011), so a difference cannot be attributed to this action); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'new_state' (a state-family classification) and visible change: no visible comparison is possible (1 other action(s) of the
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q3-51adb97a9762d62e, Q3-6b3e5cff6d6f0c89, Q3-6e108b0f9c81fe8f

### Q1-b1befa247407e21e [ready_for_review] From the MainActivity screen, tap 'Home' (Button): explorer outcome known_state
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 2
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 947a558e) as recorded in state S0002 of run me-20261028T081844-230fd9ec; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Home' (Button)
- Then: the explorer classified the result as 'known_state' (the MainActivity screen, screen family 59053019); visible change: no visible comparison is possible (1 other action(s) of the run happened between the nearest captures (C0004 and C0005), so a difference cannot be attributed to this action); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'known_state' (a state-family classification) and visible change: no visible comparison is possible (1 other action(s) of t
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q3-1b0064e82e7fbcee, Q3-b53c329872385a3d

### Q1-b7fb10bf3c821541 [ready_for_review] From the MainActivity screen, scroll '(unlabelled control)' (control): explorer outcome scroll_no_motion
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 9e60e2bd) as recorded in state S0004 of run me-20261023T065013-106a705d; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: scroll the control '(unlabelled control)' (control)
- Then: the explorer classified the result as 'scroll_no_motion' with no new screen recorded; visible change: no visible comparison is possible (capture timestamps have one-second resolution and capture C0005 falls in the same second as the action, so its order relative to the action is not established); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'scroll_no_motion' (a state-family classification) and visible change: no visible comparison is possible (capture timestamp
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q3-6b3e5cff6d6f0c89

### Q1-c7d132b8e634273a [ready_for_review] From the MainActivity screen, tap 'Swipe' (Button): explorer outcome known_state [visible text: ['FULLY OPEN SOURCE', 'GREAT COMMUNITY', 'Swipe horizontal', 'Swipe-screen', 'card'] -> ['Drag and Drop', 'Drag-drop-screen', 'drag-c1', 'drag-c2', 'drag-c3']]
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 59053019) as recorded in state S0001 of run me-20261022T062504-f3473a95; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Swipe' (Button)
- Then: the explorer classified the result as 'known_state' (the MainActivity screen, screen family 9e60e2bd); visible change: between captures C0039 and C0040 the visible texts changed (9 removed, 23 added; control/text labels ['FULLY OPEN SOURCE', 'GREAT COMMUNITY', 'Swipe horizontal', 'Swipe-screen', 'card'] replaced by ['Drag and Drop', 'Drag-drop-screen', 'drag-c1', 'drag-c2', 'drag-c3']; fingerprint layers differing: l1, l2, l3, viewport, order, content_outside); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'known_state' (a state-family classification) and visible change: between captures C0039 and C0040 the visible texts change
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it)

### Q1-c97cd5f62e43dcc2 [ready_for_review] From the MainActivity screen, tap 'Forms' (Button): explorer outcome no_change (same screen family)
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 2
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 73d8c0b4) as recorded in state S0003 of run me-20261028T081844-230fd9ec; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Forms' (Button)
- Then: the explorer classified the result as 'no_change' with no new screen recorded; visible change: no visible comparison is possible (capture timestamps have one-second resolution and capture C0009 falls in the same second as the action, so its order relative to the action is not established); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'no_change' (a state-family classification) and visible change: no visible comparison is possible (capture timestamps have 
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q3-51adb97a9762d62e, Q3-6e108b0f9c81fe8f

### Q1-dd4685966021465d [ready_for_review] From the MainActivity screen, tap 'Swipe' (Button): explorer outcome no_change (same screen family)
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 2
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 9e60e2bd) as recorded in state S0004 of run me-20261022T062504-f3473a95; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Swipe' (Button)
- Then: the explorer classified the result as 'no_change' with no new screen recorded; visible change: no visible comparison is possible (capture timestamps have one-second resolution and capture C0014 falls in the same second as the action, so its order relative to the action is not established); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'no_change' (a state-family classification) and visible change: no visible comparison is possible (capture timestamps have 
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q3-36b72d5caaa0cf47

### Q1-e4226185d730608a [ready_for_review] From the MainActivity screen, back 'BACK' (control): explorer outcome known_state [visible text: ['Demo app for the appium-boilerplate', 'Home-screen', 'Support', 'WEBDRIVER', '\U000f0032'] -> ['FULLY OPEN SOURCE', 'GREAT COMMUNITY', 'Swipe horizontal', 'Swipe-screen', 'card']]
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 73d8c0b4) as recorded in state S0003 of run me-20261022T062504-f3473a95; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: back the control 'BACK' (control)
- Then: the explorer classified the result as 'known_state' (the MainActivity screen, screen family 59053019); visible change: between captures C0033 and C0034 the visible texts changed (6 removed, 9 added; control/text labels ['Demo app for the appium-boilerplate', 'Home-screen', 'Support', 'WEBDRIVER', '\U000f0032'] replaced by ['FULLY OPEN SOURCE', 'GREAT COMMUNITY', 'Swipe horizontal', 'Swipe-screen', 'card']; fingerprint layers differing: l2, l3, viewport, order, content_outside); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'known_state' (a state-family classification) and visible change: between captures C0033 and C0034 the visible texts change
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q3-d61befcdc86f0f49

### Q1-ef2d62249183bb0c [ready_for_review] From the MainActivity screen, tap 'Menu' (Button): explorer outcome known_state [visible text: ['Data', 'Drag', 'Forms', 'Home', 'Login'] -> ['Click to turn the switch ON', 'Form components', 'Forms-screen', 'Input field:', 'OFF']]
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 73d8c0b4) as recorded in state S0003 of run me-20261022T062504-f3473a95; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Menu' (Button)
- Then: the explorer classified the result as 'known_state' (the MainActivity screen, screen family 5bc55d79); visible change: between captures C0028 and C0029 the visible texts changed (35 removed, 8 added; control/text labels ['Data', 'Drag', 'Forms', 'Home', 'Login'] replaced by ['Click to turn the switch ON', 'Form components', 'Forms-screen', 'Input field:', 'OFF']; fingerprint layers differing: l1, l2, l3, viewport, order, content_outside); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'known_state' (a state-family classification) and visible change: between captures C0028 and C0029 the visible texts change
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it)

## Q2: forms and validation (editable fields; recorded inputs; generic input-category candidates)
(18 cases)

### Q2-228159e1da3ca876 [candidate] Candidate: on the MainActivity screen, enter a 'boundary length' value in the EditText 'text-input'
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 2
- Given: the application com.wdiodemoapp shows the MainActivity screen with the editable field 'text-input' (EditText)
- When: put a 'boundary length' value into the field 'text-input'; put a value into the field 'text_input': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Login' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'text-input': a synthetic value of the category 'boundary length' chosen by the test author (never a real credential); field 'text_input': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence none; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-2ada2985cca7dcbc [candidate] Candidate: on the MainActivity screen, enter a 'boundary length' value in the EditText 'text_input'
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 2
- Given: the application com.wdiodemoapp shows the MainActivity screen with the editable field 'text_input' (EditText)
- When: put a 'boundary length' value into the field 'text_input'; put a value into the field 'text-input': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Login' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'text_input': a synthetic value of the category 'boundary length' chosen by the test author (never a real credential); field 'text-input': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence none; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-3081b6dded346ab8 [candidate] Candidate: on the MainActivity screen, enter a 'special characters' value in the EditText 'text-input'
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 2
- Given: the application com.wdiodemoapp shows the MainActivity screen with the editable field 'text-input' (EditText)
- When: put a 'special characters' value into the field 'text-input'; put a value into the field 'text_input': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Login' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'text-input': a synthetic value of the category 'special characters' chosen by the test author (never a real credential); field 'text_input': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence none; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-3209aec6c062db2f [ready_for_review] On the MainActivity screen, enter a value in the EditText 'text-input': recorded outcome new_state (navigation)
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 2
- Given: the application com.wdiodemoapp shows the MainActivity screen with the editable field 'text-input' (EditText)
- When: type a value into 'text-input' (data: a synthetic marker as typed by the recorded run (no data rule recorded; the value is not stored))
- Then: the recorded outcome was 'new_state' with effect 'navigation'
- Expected result sources: observed: recorded outcome 'new_state' with effect 'navigation'
- Test data: a synthetic marker as typed by the recorded run (no data rule recorded; the value is not stored)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: form_input, path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it)

### Q2-416eceb72a04e8a6 [candidate] Candidate: on the MainActivity screen, enter a 'special characters' value in the EditText 'input-email'
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 2
- Given: the application com.wdiodemoapp shows the MainActivity screen with the editable field 'input-email' (EditText)
- When: put a 'special characters' value into the field 'input-email'; put a value into the field 'input-password': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Login' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-email': a synthetic value of the category 'special characters' chosen by the test author (never a real credential); field 'input-password': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence none; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-4e096f6455d69903 [candidate] Candidate: on the MainActivity screen, enter a 'empty' value in the EditText 'text_input'
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 2
- Given: the application com.wdiodemoapp shows the MainActivity screen with the editable field 'text_input' (EditText)
- When: put a 'empty' value into the field 'text_input'; put a value into the field 'text-input': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Login' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'text_input': a synthetic value of the category 'empty' chosen by the test author (never a real credential); field 'text-input': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence none; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-506ab2f80b8f8fca [candidate] Candidate: on the MainActivity screen, enter a 'empty' value in the EditText 'input-email'
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 2
- Given: the application com.wdiodemoapp shows the MainActivity screen with the editable field 'input-email' (EditText)
- When: put a 'empty' value into the field 'input-email'; put a value into the field 'input-password': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Login' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-email': a synthetic value of the category 'empty' chosen by the test author (never a real credential); field 'input-password': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence none; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-55ee78b66aa608f2 [candidate] Candidate: on the MainActivity screen, enter a 'boundary length' value in the EditText 'input-email'
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 2
- Given: the application com.wdiodemoapp shows the MainActivity screen with the editable field 'input-email' (EditText)
- When: put a 'boundary length' value into the field 'input-email'; put a value into the field 'input-password': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Login' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-email': a synthetic value of the category 'boundary length' chosen by the test author (never a real credential); field 'input-password': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence none; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-5790ad162d4858cf [candidate] Candidate: on the MainActivity screen, enter a 'boundary length' value in the EditText 'input-password'
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 2
- Given: the application com.wdiodemoapp shows the MainActivity screen with the editable field 'input-password' (EditText)
- When: put a 'boundary length' value into the field 'input-password'; put a value into the field 'input-email': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Login' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-password': a synthetic value of the category 'boundary length' chosen by the test author (never a real credential); the field matches a secret-field pattern; field 'input-email': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence none; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-5a2f901943a3bdec [candidate] Candidate: on the MainActivity screen, enter a 'special characters' value in the EditText 'text_input'
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 2
- Given: the application com.wdiodemoapp shows the MainActivity screen with the editable field 'text_input' (EditText)
- When: put a 'special characters' value into the field 'text_input'; put a value into the field 'text-input': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Login' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'text_input': a synthetic value of the category 'special characters' chosen by the test author (never a real credential); field 'text-input': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence none; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-6414b52780374398 [candidate] Candidate: on the MainActivity screen, enter a 'special characters' value in the EditText 'input-password'
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 2
- Given: the application com.wdiodemoapp shows the MainActivity screen with the editable field 'input-password' (EditText)
- When: put a 'special characters' value into the field 'input-password'; put a value into the field 'input-email': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Login' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-password': a synthetic value of the category 'special characters' chosen by the test author (never a real credential); the field matches a secret-field pattern; field 'input-email': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence none; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-8f0d6b6bba023155 [candidate] Candidate: on the MainActivity screen, enter a 'wrong format' value in the EditText 'text_input'
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 2
- Given: the application com.wdiodemoapp shows the MainActivity screen with the editable field 'text_input' (EditText)
- When: put a 'wrong format' value into the field 'text_input'; put a value into the field 'text-input': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Login' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'text_input': a synthetic value of the category 'wrong format' chosen by the test author (never a real credential); field 'text-input': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence none; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-8f3903ccea877d67 [ready_for_review] On the MainActivity screen, enter a value in the EditText 'text-input': recorded outcome input_unverified (input)
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 2
- Given: the application com.wdiodemoapp shows the MainActivity screen with the editable field 'text-input' (EditText)
- When: type a value into 'text-input' (data: a synthetic marker as typed by the recorded run (rule forms-type-something; the value is not stored))
- Then: the recorded outcome was 'input_unverified' with effect 'input'
- Expected result sources: observed: recorded outcome 'input_unverified' with effect 'input'
- Test data: a synthetic marker as typed by the recorded run (rule forms-type-something; the value is not stored)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: form_input, path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q1-1cdcc59cf2b36d35

### Q2-b6693c7b7d1d9382 [candidate] Candidate: on the MainActivity screen, enter a 'wrong format' value in the EditText 'input-password'
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 2
- Given: the application com.wdiodemoapp shows the MainActivity screen with the editable field 'input-password' (EditText)
- When: put a 'wrong format' value into the field 'input-password'; put a value into the field 'input-email': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Login' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-password': a synthetic value of the category 'wrong format' chosen by the test author (never a real credential); the field matches a secret-field pattern; field 'input-email': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence none; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-b7840a9663dc7e01 [candidate] Candidate: on the MainActivity screen, enter a 'empty' value in the EditText 'text-input'
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 2
- Given: the application com.wdiodemoapp shows the MainActivity screen with the editable field 'text-input' (EditText)
- When: put a 'empty' value into the field 'text-input'; put a value into the field 'text_input': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Login' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'text-input': a synthetic value of the category 'empty' chosen by the test author (never a real credential); field 'text_input': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence none; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-be3362550a4ea183 [candidate] Candidate: on the MainActivity screen, enter a 'wrong format' value in the EditText 'text-input'
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 2
- Given: the application com.wdiodemoapp shows the MainActivity screen with the editable field 'text-input' (EditText)
- When: put a 'wrong format' value into the field 'text-input'; put a value into the field 'text_input': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Login' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'text-input': a synthetic value of the category 'wrong format' chosen by the test author (never a real credential); field 'text_input': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence none; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-c2a2cc45f28178bb [candidate] Candidate: on the MainActivity screen, enter a 'empty' value in the EditText 'input-password'
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 2
- Given: the application com.wdiodemoapp shows the MainActivity screen with the editable field 'input-password' (EditText)
- When: put a 'empty' value into the field 'input-password'; put a value into the field 'input-email': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Login' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-password': a synthetic value of the category 'empty' chosen by the test author (never a real credential); the field matches a secret-field pattern; field 'input-email': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence none; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-cfb36a7d395142be [candidate] Candidate: on the MainActivity screen, enter a 'wrong format' value in the EditText 'input-email'
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 2
- Given: the application com.wdiodemoapp shows the MainActivity screen with the editable field 'input-email' (EditText)
- When: put a 'wrong format' value into the field 'input-email'; put a value into the field 'input-password': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Login' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-email': a synthetic value of the category 'wrong format' chosen by the test author (never a real credential); field 'input-password': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence none; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

## Q3: authentication and session (recorded workflows)
(10 cases)

### Q3-1b0064e82e7fbcee [ready_for_review] Recorded sequence of 3 performed steps in run me-20261022T062504-f3473a95: Home ... Home
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 1
- Given: the application com.wdiodemoapp is on the screen where the first recorded step started (screen family 59053019); the application and device state before the run are not recorded beyond that screen
- When: tap the control 'Home' (Button); tap the control 'Login' (Button); tap the control 'Home' (Button)
- Then: each step ends as recorded (explorer outcome per step); no end-to-end business outcome is recorded for this sequence
- Expected result sources: observed: per-step explorer outcomes: no_change, new_state, known_state
- Test data: as for each step case (no values in the plan)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q1-47c43333a831896d, Q1-afc0186e39755c44, Q1-b1befa247407e21e

### Q3-36b72d5caaa0cf47 [ready_for_review] Recorded sequence of 3 performed steps in run me-20261022T062504-f3473a95: Swipe ... Home
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 1
- Given: the application com.wdiodemoapp is on the screen where the first recorded step started (screen family 9e60e2bd); the application and device state before the run are not recorded beyond that screen
- When: tap the control 'Swipe' (Button); tap the control 'Drag' (Button); tap the control 'Home' (Button)
- Then: each step ends as recorded (explorer outcome per step); no end-to-end business outcome is recorded for this sequence
- Expected result sources: observed: per-step explorer outcomes: no_change, new_state, known_state
- Test data: as for each step case (no values in the plan)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q1-22b11ed375004e3e, Q1-5493150ab8f71226, Q1-dd4685966021465d

### Q3-47801bd4ddcbd16a [ready_for_review] Recorded sequence of 3 performed steps in run me-20261022T062504-f3473a95: Login ... Home
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 1
- Given: the application com.wdiodemoapp is on the screen where the first recorded step started (screen family 947a558e); the application and device state before the run are not recorded beyond that screen
- When: tap the control 'Login' (Button); tap the control 'Forms' (Button); tap the control 'Home' (Button)
- Then: each step ends as recorded (explorer outcome per step); no end-to-end business outcome is recorded for this sequence
- Expected result sources: observed: per-step explorer outcomes: no_change, new_state, known_state
- Test data: as for each step case (no values in the plan)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q1-33381b676ee4dd70, Q1-468cd9e2c7fb1012, Q1-99e28a160a9760a8

### Q3-51adb97a9762d62e [ready_for_review] Recorded sequence of 3 performed steps in run me-20261028T081844-230fd9ec: Forms ... Home
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 1
- Given: the application com.wdiodemoapp is on the screen where the first recorded step started (screen family 73d8c0b4); the application and device state before the run are not recorded beyond that screen
- When: tap the control 'Forms' (Button); tap the control 'Swipe' (Button); tap the control 'Home' (Button)
- Then: each step ends as recorded (explorer outcome per step); no end-to-end business outcome is recorded for this sequence
- Expected result sources: observed: per-step explorer outcomes: no_change, new_state, known_state
- Test data: as for each step case (no values in the plan)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q1-a4d739f95312698f, Q1-b0da9dc2fcff55af, Q1-c97cd5f62e43dcc2

### Q3-69026e8b78c40e72 [ready_for_review] Recorded sequence of 5 performed steps in run me-20261022T062504-f3473a95: Drag ... BACK
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 1
- Given: the application com.wdiodemoapp is on the screen where the first recorded step started (screen family 06fe7ed0); the application and device state before the run are not recorded beyond that screen
- When: tap the control 'Drag' (Button); tap the control 'Menu' (Button); tap the control '(unlabelled control)' (ViewGroup); back the control 'BACK' (control); back the control 'BACK' (control)
- Then: each step ends as recorded (explorer outcome per step); no end-to-end business outcome is recorded for this sequence
- Expected result sources: observed: per-step explorer outcomes: no_change, new_state, no_change, known_state, known_state
- Test data: as for each step case (no values in the plan)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q1-011d81418fa192ce, Q1-382986e3c080890c, Q1-50213bc5cec81e29, Q1-9ad52e2d8a4fa2a0, Q1-9e913c74a82c14db

### Q3-6b3e5cff6d6f0c89 [ready_for_review] Recorded sequence of 3 performed steps in run me-20261023T065013-106a705d: (unlabelled control) ... (unlabelled control)
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 1
- Given: the application com.wdiodemoapp is on the screen where the first recorded step started (screen family 73d8c0b4); the application and device state before the run are not recorded beyond that screen
- When: scroll the control '(unlabelled control)' (control); tap the control 'Swipe' (Button); scroll the control '(unlabelled control)' (control)
- Then: each step ends as recorded (explorer outcome per step); no end-to-end business outcome is recorded for this sequence
- Expected result sources: observed: per-step explorer outcomes: scroll_no_motion, new_state, scroll_no_motion
- Test data: as for each step case (no values in the plan)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q1-4de734bd39cb0b06, Q1-b0da9dc2fcff55af, Q1-b7fb10bf3c821541

### Q3-6e108b0f9c81fe8f [ready_for_review] Recorded sequence of 3 performed steps in run me-20261022T062504-f3473a95: Forms ... Home
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 1
- Given: the application com.wdiodemoapp is on the screen where the first recorded step started (screen family 73d8c0b4); the application and device state before the run are not recorded beyond that screen
- When: tap the control 'Forms' (Button); tap the control 'Swipe' (Button); tap the control 'Home' (Button)
- Then: each step ends as recorded (explorer outcome per step); no end-to-end business outcome is recorded for this sequence
- Expected result sources: observed: per-step explorer outcomes: no_change, new_state, known_state
- Test data: as for each step case (no values in the plan)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q1-a4d739f95312698f, Q1-b0da9dc2fcff55af, Q1-c97cd5f62e43dcc2

### Q3-8701b8983709a24c [ready_for_review] Recorded sequence of 3 performed steps in run me-20261028T081844-230fd9ec: Login ... Home
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 1
- Given: the application com.wdiodemoapp is on the screen where the first recorded step started (screen family 947a558e); the application and device state before the run are not recorded beyond that screen
- When: tap the control 'Login' (Button); tap the control 'Forms' (Button); tap the control 'Home' (Button)
- Then: each step ends as recorded (explorer outcome per step); no end-to-end business outcome is recorded for this sequence
- Expected result sources: observed: per-step explorer outcomes: no_change, new_state, known_state
- Test data: as for each step case (no values in the plan)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q1-33381b676ee4dd70, Q1-468cd9e2c7fb1012, Q1-99e28a160a9760a8

### Q3-b53c329872385a3d [ready_for_review] Recorded sequence of 3 performed steps in run me-20261028T081844-230fd9ec: Home ... Home
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 1
- Given: the application com.wdiodemoapp is on the screen where the first recorded step started (screen family 59053019); the application and device state before the run are not recorded beyond that screen
- When: tap the control 'Home' (Button); tap the control 'Login' (Button); tap the control 'Home' (Button)
- Then: each step ends as recorded (explorer outcome per step); no end-to-end business outcome is recorded for this sequence
- Expected result sources: observed: per-step explorer outcomes: no_change, new_state, known_state
- Test data: as for each step case (no values in the plan)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q1-47c43333a831896d, Q1-afc0186e39755c44, Q1-b1befa247407e21e

### Q3-d61befcdc86f0f49 [ready_for_review] Recorded sequence of 4 performed steps in run me-20261022T062504-f3473a95: (label not copied) ... BACK
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 1
- Given: the application com.wdiodemoapp is on the screen where the first recorded step started (screen family 73d8c0b4); the application and device state before the run are not recorded beyond that screen
- When: input the control '(label not copied)' (EditText); tap the control 'Dropdown' (ViewGroup); back the control 'BACK' (control); back the control 'BACK' (control)
- Then: each step ends as recorded (explorer outcome per step); no end-to-end business outcome is recorded for this sequence
- Expected result sources: observed: per-step explorer outcomes: input_unverified, new_state, known_state, known_state
- Test data: as for each step case (no values in the plan)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q1-1cdcc59cf2b36d35, Q1-5ed400914d004837, Q1-9641f1b2516fc48d, Q1-e4226185d730608a

## Q4: permission-dependent behaviour (recorded permission states and dialogs; future authorization required)
(28 cases)

### Q4-022721482c08d09d [ready_for_review] com.wdiodemoapp: the platform records READ_MEDIA_VIDEO as one of 1 state/decision combination(s) over time
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 4
- Given: com.wdiodemoapp on emulator-5554
- When: read the platform permission state
- Then: the platform reports one of the recorded combinations: not_granted_or_unreported/not_listed_as_granted
- Expected result sources: observed: recorded combinations: not_granted_or_unreported/not_listed_as_granted
- Test data: no test data
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: permission_change; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's per-operation authorization for permission changes and dialog answers on this 
- Priority P2 (factors: path_performed, permission_dependent); evidence confidence medium; execution risk medium
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it)

### Q4-0b27a5f7afc4d1dd [candidate] Candidate: behaviour of com.wdiodemoapp features that need READ_MEDIA_IMAGES when it is denied and when it is granted
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 4
- Given: com.wdiodemoapp on emulator-5554; READ_MEDIA_IMAGES set to denied (then granted)
- When: use the features that need this permission
- Then: the expected behaviour is unknown: the application's behaviour with this permission denied or granted was not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: no test data
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: permission_change, navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's per-operation authorization for permission changes and dialog answers on this 
- Priority P2 (factors: candidate_untested, permission_dependent); evidence confidence low; execution risk medium
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q4-0d1b2e6633ff8270 [candidate] Candidate: behaviour of com.wdiodemoapp features that need CAMERA when it is denied and when it is granted
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 7
- Given: com.wdiodemoapp on emulator-5554; CAMERA set to denied (then granted)
- When: use the features that need this permission
- Then: the expected behaviour is unknown: the application's behaviour with this permission denied or granted was not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: no test data
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: permission_change, navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's per-operation authorization for permission changes and dialog answers on this 
- Priority P2 (factors: candidate_untested, permission_dependent); evidence confidence low; execution risk medium
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q4-126c3a7c0bcbee4c [candidate] Candidate: behaviour of com.wdiodemoapp features that need READ_MEDIA_AUDIO when it is denied and when it is granted
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 4
- Given: com.wdiodemoapp on emulator-5554; READ_MEDIA_AUDIO set to denied (then granted)
- When: use the features that need this permission
- Then: the expected behaviour is unknown: the application's behaviour with this permission denied or granted was not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: no test data
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: permission_change, navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's per-operation authorization for permission changes and dialog answers on this 
- Priority P2 (factors: candidate_untested, permission_dependent); evidence confidence low; execution risk medium
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q4-1709016b9aa7d76a [ready_for_review] com.wdiodemoapp: the platform records READ_MEDIA_IMAGES as one of 1 state/decision combination(s) over time
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 4
- Given: com.wdiodemoapp on emulator-5554
- When: read the platform permission state
- Then: the platform reports one of the recorded combinations: not_granted_or_unreported/not_listed_as_granted
- Expected result sources: observed: recorded combinations: not_granted_or_unreported/not_listed_as_granted
- Test data: no test data
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: permission_change; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's per-operation authorization for permission changes and dialog answers on this 
- Priority P2 (factors: path_performed, permission_dependent); evidence confidence medium; execution risk medium
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it)

### Q4-243c0db21e3bbbad [ready_for_review] com.wdiodemoapp: the platform records READ_EXTERNAL_STORAGE as one of 1 state/decision combination(s) over time
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 4
- Given: com.wdiodemoapp on emulator-5554
- When: read the platform permission state
- Then: the platform reports one of the recorded combinations: granted/granted_without_recorded_user_decision
- Expected result sources: observed: recorded combinations: granted/granted_without_recorded_user_decision
- Test data: no test data
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: permission_change; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's per-operation authorization for permission changes and dialog answers on this 
- Priority P2 (factors: path_performed, permission_dependent); evidence confidence medium; execution risk medium
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it)

### Q4-292811be78254261 [candidate] Candidate: behaviour of com.wdiodemoapp features that need READ_MEDIA_VISUAL_USER_SELECTED when it is denied and when it is granted
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 4
- Given: com.wdiodemoapp on emulator-5554; READ_MEDIA_VISUAL_USER_SELECTED set to denied (then granted)
- When: use the features that need this permission
- Then: the expected behaviour is unknown: the application's behaviour with this permission denied or granted was not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: no test data
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: permission_change, navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's per-operation authorization for permission changes and dialog answers on this 
- Priority P2 (factors: candidate_untested, permission_dependent); evidence confidence low; execution risk medium
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q4-2d51988f90fafc94 [ready_for_review] Answer the CAMERA dialog 'allow': recorded platform state afterwards
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 7
- Given: the dialog for CAMERA is visible; recorded state before: {"appop_mode": "ignore", "decision": "denied_by_user", "flags": ["USER_SET", "USER_SENSITIVE_WHEN_GRANTED", "USER_SENSIT
- When: choose 'allow' in the dialog
- Then: the platform records state/decision {"appop_mode": null, "decision": "granted_without_recorded_user_decision", "flags": ["USER_SENSITIVE_WHEN_GRANTED", "USER_SENSITIVE_WHEN_DEN
- Expected result sources: observed: after 'allow' the platform recorded {"appop_mode": null, "decision": "granted_without_recorded_user_decision", "flags": ["USER_SENSITIVE_WHE
- Test data: no test data
- Cleanup (inferred): restore CAMERA to the recorded earlier state {"appop_mode": "ignore", "decision": "denied_by_user", "flags": ["USER_SET", "USER_SENSITIVE_WH
- Needs: permission_change, prompt_answer; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's per-operation authorization for permission changes and dialog answers on this 
- Priority P2 (factors: path_performed, permission_dependent); evidence confidence medium; execution risk medium
- Review: expectation review required; review blockers: none; open approval conditions: identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it)

### Q4-34cac204554b9fc3 [candidate] Candidate: behaviour of com.wdiodemoapp features that need WRITE_EXTERNAL_STORAGE when it is denied and when it is granted
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 4
- Given: com.wdiodemoapp on emulator-5554; WRITE_EXTERNAL_STORAGE set to denied (then granted)
- When: use the features that need this permission
- Then: the expected behaviour is unknown: the application's behaviour with this permission denied or granted was not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: no test data
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: permission_change, navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's per-operation authorization for permission changes and dialog answers on this 
- Priority P2 (factors: candidate_untested, permission_dependent); evidence confidence low; execution risk medium
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q4-3ed7cc4bea8cd8d1 [ready_for_review] com.wdiodemoapp: the platform records READ_MEDIA_VISUAL_USER_SELECTED as one of 1 state/decision combination(s) over time
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 4
- Given: com.wdiodemoapp on emulator-5554
- When: read the platform permission state
- Then: the platform reports one of the recorded combinations: not_granted_or_unreported/not_listed_as_granted
- Expected result sources: observed: recorded combinations: not_granted_or_unreported/not_listed_as_granted
- Test data: no test data
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: permission_change; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's per-operation authorization for permission changes and dialog answers on this 
- Priority P2 (factors: path_performed, permission_dependent); evidence confidence medium; execution risk medium
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it)

### Q4-3f9324ba46846979 [ready_for_review] com.wdiodemoapp: the platform records ACCESS_COARSE_LOCATION as one of 1 state/decision combination(s) over time
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 4
- Given: com.wdiodemoapp on emulator-5554
- When: read the platform permission state
- Then: the platform reports one of the recorded combinations: granted/granted_without_recorded_user_decision
- Expected result sources: observed: recorded combinations: granted/granted_without_recorded_user_decision
- Test data: no test data
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: permission_change; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's per-operation authorization for permission changes and dialog answers on this 
- Priority P2 (factors: path_performed, permission_dependent); evidence confidence medium; execution risk medium
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it)

### Q4-406f462254179002 [ready_for_review] When com.wdiodemoapp requests , a permission dialog appears with the recorded choices
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 3
- Given: com.wdiodemoapp on emulator-5554; the permission  is in the state recorded before the dialog
- When: cause the application to request 
- Then: a permission dialog is shown (recorded choices: allow, deny)
- Expected result sources: observed: a dialog of category camera with choices allow, deny was visible in the recorded inspection
- Test data: no test data
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: permission_change, navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's per-operation authorization for permission changes and dialog answers on this 
- Priority P2 (factors: path_performed, permission_dependent); evidence confidence medium; execution risk medium
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it)

### Q4-4119de6d26138b84 [candidate] Candidate: behaviour of com.wdiodemoapp features that need ACCESS_COARSE_LOCATION when it is denied and when it is granted
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 4
- Given: com.wdiodemoapp on emulator-5554; ACCESS_COARSE_LOCATION set to denied (then granted)
- When: use the features that need this permission
- Then: the expected behaviour is unknown: the application's behaviour with this permission denied or granted was not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: no test data
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: permission_change, navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's per-operation authorization for permission changes and dialog answers on this 
- Priority P2 (factors: candidate_untested, permission_dependent); evidence confidence low; execution risk medium
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q4-584e3996a121aa1e [ready_for_review] com.wdiodemoapp: the platform records ACCESS_MEDIA_LOCATION as one of 1 state/decision combination(s) over time
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 4
- Given: com.wdiodemoapp on emulator-5554
- When: read the platform permission state
- Then: the platform reports one of the recorded combinations: granted/granted_without_recorded_user_decision
- Expected result sources: observed: recorded combinations: granted/granted_without_recorded_user_decision
- Test data: no test data
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: permission_change; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's per-operation authorization for permission changes and dialog answers on this 
- Priority P2 (factors: path_performed, permission_dependent); evidence confidence medium; execution risk medium
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it)

### Q4-6905768a17fb3621 [candidate] Candidate: behaviour of com.wdiodemoapp features that need  when it is denied and when it is granted
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 3
- Given: com.wdiodemoapp on emulator-5554;  set to denied (then granted)
- When: use the features that need this permission
- Then: the expected behaviour is unknown: the application's behaviour with this permission denied or granted was not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: no test data
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: permission_change, navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's per-operation authorization for permission changes and dialog answers on this 
- Priority P2 (factors: candidate_untested, permission_dependent); evidence confidence low; execution risk medium
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q4-69a9d6e2c0c7b7a9 [ready_for_review] com.wdiodemoapp: the platform records ACCESS_FINE_LOCATION as one of 1 state/decision combination(s) over time
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 4
- Given: com.wdiodemoapp on emulator-5554
- When: read the platform permission state
- Then: the platform reports one of the recorded combinations: granted/granted_without_recorded_user_decision
- Expected result sources: observed: recorded combinations: granted/granted_without_recorded_user_decision
- Test data: no test data
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: permission_change; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's per-operation authorization for permission changes and dialog answers on this 
- Priority P2 (factors: path_performed, permission_dependent); evidence confidence medium; execution risk medium
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it)

### Q4-6a5f0e7db3566ff8 [candidate] Candidate: behaviour of com.wdiodemoapp features that need READ_EXTERNAL_STORAGE when it is denied and when it is granted
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 4
- Given: com.wdiodemoapp on emulator-5554; READ_EXTERNAL_STORAGE set to denied (then granted)
- When: use the features that need this permission
- Then: the expected behaviour is unknown: the application's behaviour with this permission denied or granted was not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: no test data
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: permission_change, navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's per-operation authorization for permission changes and dialog answers on this 
- Priority P2 (factors: candidate_untested, permission_dependent); evidence confidence low; execution risk medium
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q4-7334a12484131699 [candidate] Candidate: behaviour of com.wdiodemoapp features that need ACCESS_MEDIA_LOCATION when it is denied and when it is granted
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 4
- Given: com.wdiodemoapp on emulator-5554; ACCESS_MEDIA_LOCATION set to denied (then granted)
- When: use the features that need this permission
- Then: the expected behaviour is unknown: the application's behaviour with this permission denied or granted was not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: no test data
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: permission_change, navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's per-operation authorization for permission changes and dialog answers on this 
- Priority P2 (factors: candidate_untested, permission_dependent); evidence confidence low; execution risk medium
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q4-884ce9582320f8b5 [ready_for_review] Answer the CAMERA dialog 'deny': recorded platform state afterwards
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 7
- Given: the dialog for CAMERA is visible; recorded state before: {"appop_mode": null, "decision": "not_granted_no_decision_recorded", "flags": ["USER_SENSITIVE_WHEN_GRANTED", "USER_SENS
- When: choose 'deny' in the dialog
- Then: the platform records state/decision {"appop_mode": "ignore", "decision": "denied_by_user", "flags": ["USER_SET", "USER_SENSITIVE_WHEN_GRANTED", "USER_SENSITIVE_WHEN_DENIED"], "
- Expected result sources: observed: after 'deny' the platform recorded {"appop_mode": "ignore", "decision": "denied_by_user", "flags": ["USER_SET", "USER_SENSITIVE_WHEN_GRANTED
- Test data: no test data
- Cleanup (inferred): restore CAMERA to the recorded earlier state {"appop_mode": null, "decision": "not_granted_no_decision_recorded", "flags": ["USER_SENSITIVE_
- Needs: permission_change, prompt_answer; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's per-operation authorization for permission changes and dialog answers on this 
- Priority P2 (factors: path_performed, permission_dependent); evidence confidence medium; execution risk medium
- Review: expectation review required; review blockers: none; open approval conditions: identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it)

### Q4-8f2e89c70e3cf39e [ready_for_review] com.wdiodemoapp: the platform records CAMERA as one of 2 state/decision combination(s) over time
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 7
- Given: com.wdiodemoapp on emulator-5554
- When: read the platform permission state
- Then: the platform reports one of the recorded combinations: denied/not_granted_no_decision_recorded, granted/granted_without_recorded_user_decision
- Expected result sources: observed: recorded combinations: denied/not_granted_no_decision_recorded, granted/granted_without_recorded_user_decision
- Test data: no test data
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: permission_change; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's per-operation authorization for permission changes and dialog answers on this 
- Priority P2 (factors: path_performed, permission_dependent); evidence confidence medium; execution risk medium
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it)

### Q4-9d1775483c78bb53 [candidate] Candidate: behaviour of com.wdiodemoapp features that need READ_MEDIA_VIDEO when it is denied and when it is granted
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 4
- Given: com.wdiodemoapp on emulator-5554; READ_MEDIA_VIDEO set to denied (then granted)
- When: use the features that need this permission
- Then: the expected behaviour is unknown: the application's behaviour with this permission denied or granted was not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: no test data
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: permission_change, navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's per-operation authorization for permission changes and dialog answers on this 
- Priority P2 (factors: candidate_untested, permission_dependent); evidence confidence low; execution risk medium
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q4-9e582cc81b4886d9 [ready_for_review] When com.wdiodemoapp requests , a permission dialog appears with the recorded choices
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 3
- Given: com.wdiodemoapp on emulator-5554; the permission  is in the state recorded before the dialog
- When: cause the application to request 
- Then: a permission dialog is shown (recorded choices: allow, deny, deny-dont-ask)
- Expected result sources: observed: a dialog of category camera with choices allow, deny, deny-dont-ask was visible in the recorded inspection
- Test data: no test data
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: permission_change, navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's per-operation authorization for permission changes and dialog answers on this 
- Priority P2 (factors: path_performed, permission_dependent); evidence confidence medium; execution risk medium
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it)

### Q4-b1246ed9c7983ce8 [ready_for_review] com.wdiodemoapp: the platform records READ_MEDIA_AUDIO as one of 1 state/decision combination(s) over time
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 4
- Given: com.wdiodemoapp on emulator-5554
- When: read the platform permission state
- Then: the platform reports one of the recorded combinations: not_granted_or_unreported/not_listed_as_granted
- Expected result sources: observed: recorded combinations: not_granted_or_unreported/not_listed_as_granted
- Test data: no test data
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: permission_change; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's per-operation authorization for permission changes and dialog answers on this 
- Priority P2 (factors: path_performed, permission_dependent); evidence confidence medium; execution risk medium
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it)

### Q4-bf2ad262659419a3 [ready_for_review] com.wdiodemoapp: the platform records WRITE_EXTERNAL_STORAGE as one of 1 state/decision combination(s) over time
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 4
- Given: com.wdiodemoapp on emulator-5554
- When: read the platform permission state
- Then: the platform reports one of the recorded combinations: granted/granted_without_recorded_user_decision
- Expected result sources: observed: recorded combinations: granted/granted_without_recorded_user_decision
- Test data: no test data
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: permission_change; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's per-operation authorization for permission changes and dialog answers on this 
- Priority P2 (factors: path_performed, permission_dependent); evidence confidence medium; execution risk medium
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it)

### Q4-c117c9bd0556a764 [candidate] Candidate: behaviour of com.wdiodemoapp features that need RECORD_AUDIO when it is denied and when it is granted
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 4
- Given: com.wdiodemoapp on emulator-5554; RECORD_AUDIO set to denied (then granted)
- When: use the features that need this permission
- Then: the expected behaviour is unknown: the application's behaviour with this permission denied or granted was not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: no test data
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: permission_change, navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's per-operation authorization for permission changes and dialog answers on this 
- Priority P2 (factors: candidate_untested, permission_dependent); evidence confidence low; execution risk medium
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q4-dfb372a4a18aa824 [ready_for_review] Change CAMERA (revoke) with the permission command: recorded platform state afterwards
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 7
- Given: com.wdiodemoapp on emulator-5554; recorded state before: {"appop_mode": null, "decision": "granted_without_recorded_user_decision", "flags": ["USER_SENSITIVE_WHEN_GRANTED", "USE
- When: revoke CAMERA through the platform permission command
- Then: the platform records state/decision {"appop_mode": null, "decision": "not_granted_no_decision_recorded", "flags": ["USER_SENSITIVE_WHEN_GRANTED", "USER_SENSITIVE_WHEN_DENIED"],
- Expected result sources: observed: after the change the platform recorded {"appop_mode": null, "decision": "not_granted_no_decision_recorded", "flags": ["USER_SENSITIVE_WHEN_G
- Test data: no test data
- Cleanup (inferred): restore CAMERA to the recorded earlier state {"appop_mode": null, "decision": "granted_without_recorded_user_decision", "flags": ["USER_SENS
- Needs: permission_change; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's per-operation authorization for permission changes and dialog answers on this 
- Priority P2 (factors: path_performed, permission_dependent); evidence confidence medium; execution risk medium
- Review: expectation review required; review blockers: none; open approval conditions: identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it)

### Q4-fccfd7bbccf6a3f6 [ready_for_review] com.wdiodemoapp: the platform records RECORD_AUDIO as one of 1 state/decision combination(s) over time
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 4
- Given: com.wdiodemoapp on emulator-5554
- When: read the platform permission state
- Then: the platform reports one of the recorded combinations: granted/granted_without_recorded_user_decision
- Expected result sources: observed: recorded combinations: granted/granted_without_recorded_user_decision
- Test data: no test data
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: permission_change; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's per-operation authorization for permission changes and dialog answers on this 
- Priority P2 (factors: path_performed, permission_dependent); evidence confidence medium; execution risk medium
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it)

### Q4-feafa1bd8acc6654 [candidate] Candidate: behaviour of com.wdiodemoapp features that need ACCESS_FINE_LOCATION when it is denied and when it is granted
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 4
- Given: com.wdiodemoapp on emulator-5554; ACCESS_FINE_LOCATION set to denied (then granted)
- When: use the features that need this permission
- Then: the expected behaviour is unknown: the application's behaviour with this permission denied or granted was not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: no test data
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: permission_change, navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's per-operation authorization for permission changes and dialog answers on this 
- Priority P2 (factors: candidate_untested, permission_dependent); evidence confidence low; execution risk medium
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

## Q5: error, empty and network-failure (wording signals; recorded error responses; network-failure candidates)
(0 cases)

## Q7: specification-only proposals from authoritative contract rows that no recorded run exercised (a proposal, not a performed workflow)
(0 cases)

## Coverage gaps and unsupported areas (nothing here means covered)
- **QG:011ae462dbed7fd2** (unexplored areas) run me-20261028T081844-230fd9ec: result incomplete_stopped; 0 unresolved scroll regions, 0 blocked frontiers, 20 pending frontier actions: parts of the application were not explored and no case describes their behaviour; to resolve: a further authorized exploration
- **QG:1817cead1e7b67b0** (permission dialog absent at inspection) 1 inspection(s) of com.wdiodemoapp on emulator-5554 saw no permission dialog: no case was planned from them (a dialog absent at one inspection does not show that none ever appears); to resolve: an authorized run that triggers the permission request
- **QG:1cc0ee87c2e71899** (excluded actions) 50 offered actions of com.wdiodemoapp on emulator-5554 were skipped (excluded by policy or safety, or unsupported); they are not planned as cases; to resolve: a policy that permits them, or an owner decision
- **QG:24c71e774b91a511** (unsealed input) input run:runs/dev/phase4-20261022-053517/02-live/runs/me-20261022T062504-f3473a95 is unsealed: cases resting on it say so; its current digest does not verify it; to resolve: an integrity record created when the input was written
- **QG:41ac53c949a117c0** (build identity) a run's build is not established (run_build): no build identity record exists for this run's device and package; the run's build is unresolved; to resolve: a build identity record for the run
- **QG:48b256300487effb** (unsealed input) input run:runs/dev/phase4b-agent-led-20261023-063900/runs/me-20261023T065013-106a705d is unsealed: cases resting on it say so; its current digest does not verify it; to resolve: an integrity record created when the input was written
- **QG:5d26f1d45dcc1185** (forms not exercised) the editable field EditText 'input-email' of com.wdiodemoapp was never typed into in the recorded evidence: validation behaviour is unobserved; to resolve: an authorized run that exercises the field
- **QG:6842e55fd0e9265c** (forms not exercised) the editable field EditText '(unlabelled)' of com.wdiodemoapp was never typed into in the recorded evidence: validation behaviour is unobserved; to resolve: an authorized run that exercises the field
- **QG:70fc07e9a262eaa5** (forms not exercised) the editable field EditText 'input-password' of com.wdiodemoapp was never typed into in the recorded evidence: validation behaviour is unobserved; to resolve: an authorized run that exercises the field
- **QG:864b2b7b85f83be0** (build identity) a run's build is not established (run_build): no build identity record exists for this run's device and package; the run's build is unresolved; to resolve: a build identity record for the run
- **QG:9b0f087ab49d4266** (build identity) a run's build is not established (run_build): no build identity record exists for this run's device and package; the run's build is unresolved; to resolve: a build identity record for the run
- **QG:b72a0206dc9a9580** (unexplored areas) run me-20261023T065013-106a705d: result partial_unresolved_or_blocked; 4 unresolved scroll regions, 0 blocked frontiers, 19 pending frontier actions: parts of the application were not explored and no case describes their behaviour; to resolve: a further authorized exploration
- **QG:c603c1328c33cfdd** (actions recorded as not performed) 56 action record(s) of com.wdiodemoapp on emulator-5554 say the action was NOT performed (skipped_budget: 16, skipped_destructive: 30, skipped_input: 7, skipped_state_change: 3): they are not transitions, were not planned as cases and are not coverage; to resolve: a policy or authorization that permits those actions, or an owner decision
- **QG:daf04440107873d1** (unexplored areas) run me-20261022T062504-f3473a95: result None; 0 unresolved scroll regions, 1 blocked frontiers, 0 pending frontier actions: parts of the application were not explored and no case describes their behaviour; to resolve: a further authorized exploration

## Tracing
`me.py qa trace --qa DIR --root ROOT --id ID` re-resolves a case's evidence and shows its expectation sources, qualifications and blockers.

