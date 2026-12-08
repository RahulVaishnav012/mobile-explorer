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
- [warning] LED-CANDIDATE-DOMINATES: 26 of 34 controls items of com.wdiodemoapp only have a candidate entry with an unknown expected result

## Planning coverage ledger (dispositions only: nothing is tested or passed)
- controls: discovered 34, linked_to_planned_case 3, candidate_requiring_information 26, blocked 0, excluded_with_reason 5, unsupported 0, unaccounted 0
- forms_fields: discovered 4, linked_to_planned_case 0, candidate_requiring_information 4, blocked 0, excluded_with_reason 0, unsupported 0, unaccounted 0
- recorded_sequences: discovered 1, linked_to_planned_case 1, candidate_requiring_information 0, blocked 0, excluded_with_reason 0, unsupported 0, unaccounted 0
- states: discovered 3, linked_to_planned_case 3, candidate_requiring_information 0, blocked 0, excluded_with_reason 0, unsupported 0, unaccounted 0
- transitions: discovered 3, linked_to_planned_case 3, candidate_requiring_information 0, blocked 0, excluded_with_reason 0, unsupported 0, unaccounted 0
- unaccounted items are defects and appear in findings; the full ledger is in ledger.jsonl

## Journeys (workflow-first)
- {"recorded_sequence": 1}; no inferred candidate workflow was generated: a journey needs recorded evidence of an ordered sequence (a recorded workflow, or consecutive performed actions with state continuity)

## Counts
- cases: 46 (executed: 0; covered by execution: 0)
- by status: {"candidate": 42, "ready_for_review": 4}
- by expectation source (mutually exclusive combinations, add up to the cases): {"observed": 4, "unknown": 42}
- by strongest expectation source (exclusive): {"observed": 4, "unknown": 42}; source membership (OVERLAPPING, does not add up): {"observed": 4, "unknown": 42}
- by package: {"com.wdiodemoapp": 46}; by package kind (fixtures are not application cases): {"application_or_unclassified": 46}
- expectation review required: 46; cleanup unknown: 46
- priority tiers: {"P2": 16, "P3": 30}; evidence confidence: {"high": 4, "low": 42}; execution risk: {"low": 46}
- coverage gaps: 8; occurrences reconciled into existing cases: 0
- counted separately: {"candidates_by_kind": {"candidate_untested_action": 26, "form_input_candidate": 16}, "coverage_gaps": 8, "permission_cases": 0, "recorded_input_cases": 0, "recorded_sequence_cases": 1, "state_changing_operation_cases": 0, "transition_cases": 3, "workflow_cases": 0}
- cleanup by source: {"unknown": 46}; open approval conditions: {"cleanup is unknown": 46, "the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct": 4}
- the case total is a count of PLAN ENTRIES, not of unique application features: a typed action is both a Q1 transition and a Q2 recorded input, a workflow step is also a Q1 transition, and a candidate is not coverage; cases_overlapping_another_rule_or_case says how many entries share a performed action with another entry (4 entries overlap another entry)

## Q1: testable screens and transitions (recorded transitions; untested candidate actions)
(29 cases)

### Q1-044579d8e36ffa76 [candidate] Candidate: from the MainActivity screen, tap 'Menu' (Button) was offered but not performed in the recorded evidence
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 73d8c0b4)
- When: tap the control 'Menu' (Button)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-125c0b44c33b13a2 [candidate] Candidate: from the MainActivity screen, tap 'Drag' (Button) was offered but not performed in the recorded evidence
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 73d8c0b4)
- When: tap the control 'Drag' (Button)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-217bdb32cbd3a1bd [candidate] Candidate: from the MainActivity screen, tap 'Swipe' (Button) was offered but not performed in the recorded evidence
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 947a558e)
- When: tap the control 'Swipe' (Button)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-22b0ef69108e3835 [candidate] Candidate: from the MainActivity screen, back 'BACK' (control) was offered but not performed in the recorded evidence
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 947a558e)
- When: back the control 'BACK' (control)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-2ca06cc9033080e6 [candidate] Candidate: from the MainActivity screen, tap 'Swipe' (Button) was offered but not performed in the recorded evidence
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 59053019)
- When: tap the control 'Swipe' (Button)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-379758786cce7e60 [candidate] Candidate: from the MainActivity screen, back 'BACK' (control) was offered but not performed in the recorded evidence
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 73d8c0b4)
- When: back the control 'BACK' (control)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-37df9e7121d247df [ready_for_review] From the MainActivity screen, tap 'Login' (Button): explorer outcome new_state [visible text: ['Active', 'Buttons', 'Click to turn the switch ON', 'Dropdown', 'Dropdown:'] -> ['Email', 'LOGIN', 'Login', 'Login / Sign up Form', 'Login-screen']]
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 73d8c0b4) as recorded in state S0002 of run me-20261201T013305-c4bd54ea; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Login' (Button)
- Then: the explorer classified the result as 'new_state' (the MainActivity screen, screen family 947a558e); visible change: between captures C0003 and C0004 the visible texts changed (18 removed, 13 added; control/text labels ['Active', 'Buttons', 'Click to turn the switch ON', 'Dropdown', 'Dropdown:'] replaced by ['Email', 'LOGIN', 'Login', 'Login / Sign up Form', 'Login-screen']; fingerprint layers differing: l2, l3, viewport, order, content_outside); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'new_state' (a state-family classification) and visible change: between captures C0003 and C0004 the visible texts changed 
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence high; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q3-7e0ada2003fefed4

### Q1-3e84cfea7725d1ed [candidate] Candidate: from the MainActivity screen, tap 'Login' (Button) was offered but not performed in the recorded evidence
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 59053019)
- When: tap the control 'Login' (Button)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-3ec502ce646b0f84 [candidate] Candidate: from the MainActivity screen, tap 'button-Active' (ViewGroup) was offered but not performed in the recorded evidence
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 73d8c0b4)
- When: tap the control 'button-Active' (ViewGroup)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-67910925e2247e34 [candidate] Candidate: from the MainActivity screen, tap 'button-sign-up-container' (ViewGroup) was offered but not performed in the recorded evidence
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 947a558e)
- When: tap the control 'button-sign-up-container' (ViewGroup)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-7266eaf15752378f [candidate] Candidate: from the MainActivity screen, tap 'Dropdown' (ViewGroup) was offered but not performed in the recorded evidence
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 73d8c0b4)
- When: tap the control 'Dropdown' (ViewGroup)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-78ea4c1b797586d6 [candidate] Candidate: from the MainActivity screen, tap 'Webview' (Button) was offered but not performed in the recorded evidence
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 947a558e)
- When: tap the control 'Webview' (Button)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-859004edd55fc443 [candidate] Candidate: from the MainActivity screen, tap 'Webview' (Button) was offered but not performed in the recorded evidence
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 59053019)
- When: tap the control 'Webview' (Button)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-ad3b52fea9f021a1 [ready_for_review] From the MainActivity screen, tap 'Forms' (Button): explorer outcome new_state [visible text: ['Demo app for the appium-boilerplate', 'Home-screen', 'Support', 'WEBDRIVER', '\U000f0032'] -> ['Active', 'Buttons', 'Click to turn the switch ON', 'Dropdown', 'Dropdown:']]
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 59053019) as recorded in state S0001 of run me-20261201T013305-c4bd54ea; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Forms' (Button)
- Then: the explorer classified the result as 'new_state' (the MainActivity screen, screen family 73d8c0b4); visible change: between captures C0002 and C0003 the visible texts changed (6 removed, 18 added; control/text labels ['Demo app for the appium-boilerplate', 'Home-screen', 'Support', 'WEBDRIVER', '\U000f0032'] replaced by ['Active', 'Buttons', 'Click to turn the switch ON', 'Dropdown', 'Dropdown:']; fingerprint layers differing: l2, l3, viewport, order, content_outside); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'new_state' (a state-family classification) and visible change: between captures C0002 and C0003 the visible texts changed 
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence high; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q3-7e0ada2003fefed4

### Q1-b15a0e92ac3682b4 [candidate] Candidate: from the MainActivity screen, tap 'Webview' (Button) was offered but not performed in the recorded evidence
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 73d8c0b4)
- When: tap the control 'Webview' (Button)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-b43228fd956141a1 [candidate] Candidate: from the MainActivity screen, tap 'Forms' (Button) was offered but not performed in the recorded evidence
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 947a558e)
- When: tap the control 'Forms' (Button)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-bc3b46464979b69b [candidate] Candidate: from the MainActivity screen, tap 'Forms' (Button) was offered but not performed in the recorded evidence
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 73d8c0b4)
- When: tap the control 'Forms' (Button)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-bc7cef25ac6f3c28 [candidate] Candidate: from the MainActivity screen, tap 'Home' (Button) was offered but not performed in the recorded evidence
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 59053019)
- When: tap the control 'Home' (Button)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-bf5b46786cfb226b [candidate] Candidate: from the MainActivity screen, tap 'Menu' (Button) was offered but not performed in the recorded evidence
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 59053019)
- When: tap the control 'Menu' (Button)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-c31681c7f2137a4c [candidate] Candidate: from the MainActivity screen, tap 'Home' (Button) was offered but not performed in the recorded evidence
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 73d8c0b4)
- When: tap the control 'Home' (Button)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-cea78bfa764214ce [candidate] Candidate: from the MainActivity screen, tap 'button-Inactive' (ViewGroup) was offered but not performed in the recorded evidence
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 73d8c0b4)
- When: tap the control 'button-Inactive' (ViewGroup)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-d589b0bbb9e6d716 [candidate] Candidate: from the MainActivity screen, tap 'Login' (Button) was offered but not performed in the recorded evidence
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 947a558e)
- When: tap the control 'Login' (Button)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-e6ff6239cb842cef [candidate] Candidate: from the MainActivity screen, tap 'Swipe' (Button) was offered but not performed in the recorded evidence
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 73d8c0b4)
- When: tap the control 'Swipe' (Button)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-e70c417ca75d434a [ready_for_review] From the MainActivity screen, tap 'Home' (Button): explorer outcome known_state [visible text: ['Email', 'LOGIN', 'Login', 'Login / Sign up Form', 'Login-screen'] -> ['Demo app for the appium-boilerplate', 'Home-screen', 'Support', 'WEBDRIVER', '\U000f0032']]
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 947a558e) as recorded in state S0003 of run me-20261201T013305-c4bd54ea; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Home' (Button)
- Then: the explorer classified the result as 'known_state' (the MainActivity screen, screen family 59053019); visible change: between captures C0004 and C0005 the visible texts changed (13 removed, 6 added; control/text labels ['Email', 'LOGIN', 'Login', 'Login / Sign up Form', 'Login-screen'] replaced by ['Demo app for the appium-boilerplate', 'Home-screen', 'Support', 'WEBDRIVER', '\U000f0032']; fingerprint layers differing: l2, l3, viewport, order, content_outside); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'known_state' (a state-family classification) and visible change: between captures C0004 and C0005 the visible texts change
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence high; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q3-7e0ada2003fefed4

### Q1-e8a7950316df653d [candidate] Candidate: from the MainActivity screen, tap 'Menu' (Button) was offered but not performed in the recorded evidence
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 947a558e)
- When: tap the control 'Menu' (Button)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-ea2dafa9675b02e7 [candidate] Candidate: from the MainActivity screen, tap 'Drag' (Button) was offered but not performed in the recorded evidence
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 947a558e)
- When: tap the control 'Drag' (Button)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-ed5c8b13dd749464 [candidate] Candidate: from the MainActivity screen, tap 'button-login-container' (ViewGroup) was offered but not performed in the recorded evidence
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 947a558e)
- When: tap the control 'button-login-container' (ViewGroup)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-f2a5ab804d6f8015 [candidate] Candidate: from the MainActivity screen, tap 'button-LOGIN' (ViewGroup) was offered but not performed in the recorded evidence
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 947a558e)
- When: tap the control 'button-LOGIN' (ViewGroup)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-f637f4b328408836 [candidate] Candidate: from the MainActivity screen, tap 'Drag' (Button) was offered but not performed in the recorded evidence
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 59053019)
- When: tap the control 'Drag' (Button)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

## Q2: forms and validation (editable fields; recorded inputs; generic input-category candidates)
(16 cases)

### Q2-1a7374a25fccb5fb [candidate] Candidate: on the MainActivity screen, enter a 'wrong format' value in the EditText 'text_input'
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp shows the MainActivity screen with the editable field 'text_input' (EditText)
- When: put a 'wrong format' value into the field 'text_input'; put a value into the field 'text-input': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Login' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'text_input': a synthetic value of the category 'wrong format' chosen by the test author (never a real credential); field 'text-input': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q2-2062aa08645c7788 [candidate] Candidate: on the MainActivity screen, enter a 'boundary length' value in the EditText 'input-email'
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp shows the MainActivity screen with the editable field 'input-email' (EditText)
- When: put a 'boundary length' value into the field 'input-email'; put a value into the field 'input-password': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Login' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-email': a synthetic value of the category 'boundary length' chosen by the test author (never a real credential); field 'input-password': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q2-2fd1f8a7571187a0 [candidate] Candidate: on the MainActivity screen, enter a 'wrong format' value in the EditText 'input-password'
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp shows the MainActivity screen with the editable field 'input-password' (EditText)
- When: put a 'wrong format' value into the field 'input-password'; put a value into the field 'input-email': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Login' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-password': a synthetic value of the category 'wrong format' chosen by the test author (never a real credential); the field matches a secret-field pattern; field 'input-email': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q2-38dfa6b758a8a1a2 [candidate] Candidate: on the MainActivity screen, enter a 'empty' value in the EditText 'input-password'
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp shows the MainActivity screen with the editable field 'input-password' (EditText)
- When: put a 'empty' value into the field 'input-password'; put a value into the field 'input-email': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Login' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-password': a synthetic value of the category 'empty' chosen by the test author (never a real credential); the field matches a secret-field pattern; field 'input-email': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q2-3b6ceca3a6049ecc [candidate] Candidate: on the MainActivity screen, enter a 'special characters' value in the EditText 'input-email'
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp shows the MainActivity screen with the editable field 'input-email' (EditText)
- When: put a 'special characters' value into the field 'input-email'; put a value into the field 'input-password': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Login' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-email': a synthetic value of the category 'special characters' chosen by the test author (never a real credential); field 'input-password': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q2-3c3fe247df7480c5 [candidate] Candidate: on the MainActivity screen, enter a 'boundary length' value in the EditText 'input-password'
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp shows the MainActivity screen with the editable field 'input-password' (EditText)
- When: put a 'boundary length' value into the field 'input-password'; put a value into the field 'input-email': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Login' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-password': a synthetic value of the category 'boundary length' chosen by the test author (never a real credential); the field matches a secret-field pattern; field 'input-email': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q2-44eed738e8fc6d3a [candidate] Candidate: on the MainActivity screen, enter a 'wrong format' value in the EditText 'input-email'
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp shows the MainActivity screen with the editable field 'input-email' (EditText)
- When: put a 'wrong format' value into the field 'input-email'; put a value into the field 'input-password': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Login' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-email': a synthetic value of the category 'wrong format' chosen by the test author (never a real credential); field 'input-password': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q2-4d9f4801342e45fc [candidate] Candidate: on the MainActivity screen, enter a 'wrong format' value in the EditText 'text-input'
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp shows the MainActivity screen with the editable field 'text-input' (EditText)
- When: put a 'wrong format' value into the field 'text-input'; put a value into the field 'text_input': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Login' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'text-input': a synthetic value of the category 'wrong format' chosen by the test author (never a real credential); field 'text_input': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q2-60894f7f72d39c0b [candidate] Candidate: on the MainActivity screen, enter a 'empty' value in the EditText 'text_input'
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp shows the MainActivity screen with the editable field 'text_input' (EditText)
- When: put a 'empty' value into the field 'text_input'; put a value into the field 'text-input': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Login' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'text_input': a synthetic value of the category 'empty' chosen by the test author (never a real credential); field 'text-input': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q2-62e2183289ddecc3 [candidate] Candidate: on the MainActivity screen, enter a 'special characters' value in the EditText 'text-input'
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp shows the MainActivity screen with the editable field 'text-input' (EditText)
- When: put a 'special characters' value into the field 'text-input'; put a value into the field 'text_input': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Login' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'text-input': a synthetic value of the category 'special characters' chosen by the test author (never a real credential); field 'text_input': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q2-63571876a8d21872 [candidate] Candidate: on the MainActivity screen, enter a 'special characters' value in the EditText 'input-password'
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp shows the MainActivity screen with the editable field 'input-password' (EditText)
- When: put a 'special characters' value into the field 'input-password'; put a value into the field 'input-email': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Login' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-password': a synthetic value of the category 'special characters' chosen by the test author (never a real credential); the field matches a secret-field pattern; field 'input-email': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q2-66caa05bf68468a4 [candidate] Candidate: on the MainActivity screen, enter a 'boundary length' value in the EditText 'text-input'
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp shows the MainActivity screen with the editable field 'text-input' (EditText)
- When: put a 'boundary length' value into the field 'text-input'; put a value into the field 'text_input': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Login' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'text-input': a synthetic value of the category 'boundary length' chosen by the test author (never a real credential); field 'text_input': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q2-6e45aa61ce79db1c [candidate] Candidate: on the MainActivity screen, enter a 'empty' value in the EditText 'text-input'
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp shows the MainActivity screen with the editable field 'text-input' (EditText)
- When: put a 'empty' value into the field 'text-input'; put a value into the field 'text_input': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Login' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'text-input': a synthetic value of the category 'empty' chosen by the test author (never a real credential); field 'text_input': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q2-8b322b985a887610 [candidate] Candidate: on the MainActivity screen, enter a 'empty' value in the EditText 'input-email'
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp shows the MainActivity screen with the editable field 'input-email' (EditText)
- When: put a 'empty' value into the field 'input-email'; put a value into the field 'input-password': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Login' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'input-email': a synthetic value of the category 'empty' chosen by the test author (never a real credential); field 'input-password': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q2-d79ac5c74eed87cc [candidate] Candidate: on the MainActivity screen, enter a 'special characters' value in the EditText 'text_input'
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp shows the MainActivity screen with the editable field 'text_input' (EditText)
- When: put a 'special characters' value into the field 'text_input'; put a value into the field 'text-input': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Login' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'text_input': a synthetic value of the category 'special characters' chosen by the test author (never a real credential); field 'text-input': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q2-f6745b4df56328d5 [candidate] Candidate: on the MainActivity screen, enter a 'boundary length' value in the EditText 'text_input'
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp shows the MainActivity screen with the editable field 'text_input' (EditText)
- When: put a 'boundary length' value into the field 'text_input'; put a value into the field 'text-input': not specified by this case (a synthetic value or an account reference chosen by the test author); tap 'Login' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: field 'text_input': a synthetic value of the category 'boundary length' chosen by the test author (never a real credential); field 'text-input': not specified by this case; a synthetic value or an account reference, never a stored credential
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

## Q3: authentication and session (recorded workflows)
(1 cases)

### Q3-7e0ada2003fefed4 [ready_for_review] Recorded sequence of 3 performed steps in run me-20261201T013305-c4bd54ea: Forms ... Home
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp is on the screen where the first recorded step started (screen family 59053019); the application and device state before the run are not recorded beyond that screen
- When: tap the control 'Forms' (Button); tap the control 'Login' (Button); tap the control 'Home' (Button)
- Then: each step ends as recorded (explorer outcome per step); no end-to-end business outcome is recorded for this sequence
- Expected result sources: observed: per-step explorer outcomes: new_state, new_state, known_state
- Test data: as for each step case (no values in the plan)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence high; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q1-37df9e7121d247df, Q1-ad3b52fea9f021a1, Q1-e70c417ca75d434a

## Q4: permission-dependent behaviour (recorded permission states and dialogs; future authorization required)
(0 cases)

## Q5: error, empty and network-failure (wording signals; recorded error responses; network-failure candidates)
(0 cases)

## Q7: specification-only proposals from authoritative contract rows that no recorded run exercised (a proposal, not a performed workflow)
(0 cases)

## Coverage gaps and unsupported areas (nothing here means covered)
- **QG:206bf633d4695986** (forms not exercised) the editable field EditText 'text-input' of com.wdiodemoapp was never typed into in the recorded evidence: validation behaviour is unobserved; to resolve: an authorized run that exercises the field
- **QG:270985afafeea3d8** (forms not exercised) the editable field EditText '(unlabelled)' of com.wdiodemoapp was never typed into in the recorded evidence: validation behaviour is unobserved; to resolve: an authorized run that exercises the field
- **QG:2ad7b5f99c7a9c63** (forms not exercised) the editable field EditText 'input-email' of com.wdiodemoapp was never typed into in the recorded evidence: validation behaviour is unobserved; to resolve: an authorized run that exercises the field
- **QG:3dfd5584df90bc5a** (excluded actions) 5 offered actions of com.wdiodemoapp on emulator-5556 were skipped (excluded by policy or safety, or unsupported); they are not planned as cases; to resolve: a policy that permits them, or an owner decision
- **QG:502bd361a705cc6b** (unexplored areas) run me-20261201T013305-c4bd54ea: result partial_unresolved_or_blocked; 3 unresolved scroll regions, 0 blocked frontiers, 26 pending frontier actions: parts of the application were not explored and no case describes their behaviour; to resolve: a further authorized exploration
- **QG:76703a4804178dce** (permission-dependent) the surface report holds no S4 permission facts (it read 0 permission records, 0 of them sensitive or dangerous; permission operation records are not part of the Phase 12 model, so a surface report carries them only when they are supplied with --permission-event): permission-dependent cases were not planned. This is missing input, not evidence that the application has no permission-dependent functionality; to resolve: a surface report built with the existing --permission-event pathway over the historical permission operation records, or permission inventories with sensitive or dangerous permissions
- **QG:7b616edb3bad0a5f** (authentication and session) no workflow evidence was supplied for com.wdiodemoapp: authentication and session cases were not planned; to resolve: recorded workflows across the application's login and gated screens
- **QG:f044304be91c2cb3** (forms not exercised) the editable field EditText 'input-password' of com.wdiodemoapp was never typed into in the recorded evidence: validation behaviour is unobserved; to resolve: an authorized run that exercises the field

## Tracing
`me.py qa trace --qa DIR --root ROOT --id ID` re-resolves a case's evidence and shows its expectation sources, qualifications and blockers.

