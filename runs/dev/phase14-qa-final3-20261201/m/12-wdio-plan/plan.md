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
- [warning] LED-CANDIDATE-DOMINATES: 17 of 21 controls items of com.wdiodemoapp only have a candidate entry with an unknown expected result
- [warning] NO-JOURNEY: no workflow record or recorded sequence of com.wdiodemoapp supports an ordered journey: planning is per transition only (no journey was invented)
- [info] SEQUENCE-FRAGMENTS: 1 chain(s) of performed actions are shorter than the minimum sequence length and are planned per transition only

## Planning coverage ledger (dispositions only: nothing is tested or passed)
- controls: discovered 21, linked_to_planned_case 1, candidate_requiring_information 17, blocked 0, excluded_with_reason 3, unsupported 0, unaccounted 0
- forms_fields: discovered 2, linked_to_planned_case 0, candidate_requiring_information 2, blocked 0, excluded_with_reason 0, unsupported 0, unaccounted 0
- states: discovered 2, linked_to_planned_case 2, candidate_requiring_information 0, blocked 0, excluded_with_reason 0, unsupported 0, unaccounted 0
- transitions: discovered 1, linked_to_planned_case 1, candidate_requiring_information 0, blocked 0, excluded_with_reason 0, unsupported 0, unaccounted 0
- unaccounted items are defects and appear in findings; the full ledger is in ledger.jsonl

## Journeys (workflow-first)
- {}; no inferred candidate workflow was generated: a journey needs recorded evidence of an ordered sequence (a recorded workflow, or consecutive performed actions with state continuity)

## Counts
- cases: 26 (executed: 0; covered by execution: 0)
- by status: {"candidate": 25, "ready_for_review": 1}
- by expectation source (mutually exclusive combinations, add up to the cases): {"observed": 1, "unknown": 25}
- by strongest expectation source (exclusive): {"observed": 1, "unknown": 25}; source membership (OVERLAPPING, does not add up): {"observed": 1, "unknown": 25}
- by package: {"com.wdiodemoapp": 26}; by package kind (fixtures are not application cases): {"application_or_unclassified": 26}
- expectation review required: 26; cleanup unknown: 26
- priority tiers: {"P2": 8, "P3": 18}; evidence confidence: {"high": 1, "low": 25}; execution risk: {"low": 26}
- coverage gaps: 6; occurrences reconciled into existing cases: 0
- counted separately: {"candidates_by_kind": {"candidate_untested_action": 17, "form_input_candidate": 8}, "coverage_gaps": 6, "permission_cases": 0, "recorded_input_cases": 0, "recorded_sequence_cases": 0, "state_changing_operation_cases": 0, "transition_cases": 1, "workflow_cases": 0}
- cleanup by source: {"unknown": 26}; open approval conditions: {"cleanup is unknown": 26, "the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct": 1}
- the case total is a count of PLAN ENTRIES, not of unique application features: a typed action is both a Q1 transition and a Q2 recorded input, a workflow step is also a Q1 transition, and a candidate is not coverage; cases_overlapping_another_rule_or_case says how many entries share a performed action with another entry (0 entries overlap another entry)

## Q1: testable screens and transitions (recorded transitions; untested candidate actions)
(18 cases)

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
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 59053019) as recorded in state S0001 of run me-20261201T043722-fcbf275c; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Forms' (Button)
- Then: the explorer classified the result as 'new_state' (the MainActivity screen, screen family 73d8c0b4); visible change: between captures C0002 and C0003 the visible texts changed (6 removed, 18 added; control/text labels ['Demo app for the appium-boilerplate', 'Home-screen', 'Support', 'WEBDRIVER', '\U000f0032'] replaced by ['Active', 'Buttons', 'Click to turn the switch ON', 'Dropdown', 'Dropdown:']; fingerprint layers differing: l2, l3, viewport, order, content_outside); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'new_state' (a state-family classification) and visible change: between captures C0002 and C0003 the visible texts changed 
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence high; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it)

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

### Q1-cdd76dbc10a6be68 [candidate] Candidate: from the MainActivity screen, tap 'Login' (Button) was offered but not performed in the recorded evidence
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 73d8c0b4)
- When: tap the control 'Login' (Button)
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
(8 cases)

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
(0 cases)

## Q4: permission-dependent behaviour (recorded permission states and dialogs; future authorization required)
(0 cases)

## Q5: error, empty and network-failure (wording signals; recorded error responses; network-failure candidates)
(0 cases)

## Q7: specification-only proposals from authoritative contract rows that no recorded run exercised (a proposal, not a performed workflow)
(0 cases)

## Coverage gaps and unsupported areas (nothing here means covered)
- **QG:222218f22da672f2** (excluded actions) 3 offered actions of com.wdiodemoapp on emulator-5556 were skipped (excluded by policy or safety, or unsupported); they are not planned as cases; to resolve: a policy that permits them, or an owner decision
- **QG:6ef38c7260cfc898** (forms not exercised) the editable field EditText '(unlabelled)' of com.wdiodemoapp was never typed into in the recorded evidence: validation behaviour is unobserved; to resolve: an authorized run that exercises the field
- **QG:76703a4804178dce** (permission-dependent) the surface report holds no S4 permission facts (it read 0 permission records, 0 of them sensitive or dangerous; permission operation records are not part of the Phase 12 model, so a surface report carries them only when they are supplied with --permission-event): permission-dependent cases were not planned. This is missing input, not evidence that the application has no permission-dependent functionality; to resolve: a surface report built with the existing --permission-event pathway over the historical permission operation records, or permission inventories with sensitive or dangerous permissions
- **QG:7b616edb3bad0a5f** (authentication and session) no workflow evidence was supplied for com.wdiodemoapp: authentication and session cases were not planned; to resolve: recorded workflows across the application's login and gated screens
- **QG:9daa4e0d228e0c8d** (unexplored areas) run me-20261201T043722-fcbf275c: result partial_unresolved_or_blocked; 2 unresolved scroll regions, 0 blocked frontiers, 17 pending frontier actions: parts of the application were not explored and no case describes their behaviour; to resolve: a further authorized exploration
- **QG:c2566ecaebd8f0bc** (forms not exercised) the editable field EditText 'text-input' of com.wdiodemoapp was never typed into in the recorded evidence: validation behaviour is unobserved; to resolve: an authorized run that exercises the field

## Tracing
`me.py qa trace --qa DIR --root ROOT --id ID` re-resolves a case's evidence and shows its expectation sources, qualifications and blockers.

