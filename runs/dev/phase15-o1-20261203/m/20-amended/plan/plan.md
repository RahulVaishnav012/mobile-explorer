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
- [warning] LED-CANDIDATE-DOMINATES: 37 of 44 controls items of com.wdiodemoapp only have a candidate entry with an unknown expected result

## Planning coverage ledger (dispositions only: nothing is tested or passed)
- controls: discovered 44, linked_to_planned_case 3, candidate_requiring_information 37, blocked 0, excluded_with_reason 4, unsupported 0, unaccounted 0
- recorded_sequences: discovered 1, linked_to_planned_case 1, candidate_requiring_information 0, blocked 0, excluded_with_reason 0, unsupported 0, unaccounted 0
- states: discovered 4, linked_to_planned_case 4, candidate_requiring_information 0, blocked 0, excluded_with_reason 0, unsupported 0, unaccounted 0
- transitions: discovered 3, linked_to_planned_case 3, candidate_requiring_information 0, blocked 0, excluded_with_reason 0, unsupported 0, unaccounted 0
- unaccounted items are defects and appear in findings; the full ledger is in ledger.jsonl

## Journeys (workflow-first)
- {"recorded_sequence": 1}; no inferred candidate workflow was generated: a journey needs recorded evidence of an ordered sequence (a recorded workflow, or consecutive performed actions with state continuity)

## Counts
- cases: 41 (executed: 0; covered by execution: 0)
- by status: {"candidate": 37, "ready_for_review": 4}
- by expectation source (mutually exclusive combinations, add up to the cases): {"observed": 4, "unknown": 37}
- by strongest expectation source (exclusive): {"observed": 4, "unknown": 37}; source membership (OVERLAPPING, does not add up): {"observed": 4, "unknown": 37}
- by package: {"com.wdiodemoapp": 41}; by package kind (fixtures are not application cases): {"application_or_unclassified": 41}
- expectation review required: 41; cleanup unknown: 41
- priority tiers: {"P3": 41}; evidence confidence: {"low": 37, "medium": 4}; execution risk: {"low": 41}
- coverage gaps: 6; occurrences reconciled into existing cases: 0
- counted separately: {"candidates_by_kind": {"candidate_untested_action": 37}, "coverage_gaps": 6, "permission_cases": 0, "recorded_input_cases": 0, "recorded_sequence_cases": 1, "state_changing_operation_cases": 0, "transition_cases": 3, "workflow_cases": 0}
- cleanup by source: {"unknown": 41}; open approval conditions: {"cleanup is unknown": 41, "identity or attribution is qualified": 4, "the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct": 4}
- the case total is a count of PLAN ENTRIES, not of unique application features: a typed action is both a Q1 transition and a Q2 recorded input, a workflow step is also a Q1 transition, and a candidate is not coverage; cases_overlapping_another_rule_or_case says how many entries share a performed action with another entry (4 entries overlap another entry)

## Q1: testable screens and transitions (recorded transitions; untested candidate actions)
(40 cases)

### Q1-096665b1a49a5b6a [candidate] Candidate: from the MainActivity screen, tap 'side-menu-star-data-management' (ViewGroup) was offered but not performed in the recorded evidence
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 5bc55d79)
- When: tap the control 'side-menu-star-data-management' (ViewGroup)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-119865b4e2758017 [candidate] Candidate: from the MainActivity screen, back 'BACK' (control) was offered but not performed in the recorded evidence
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 9470eaa7)
- When: back the control 'BACK' (control)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-19e597c40e378826 [candidate] Candidate: from the MainActivity screen, tap 'Drag' (Button) was offered but not performed in the recorded evidence
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 9470eaa7)
- When: tap the control 'Drag' (Button)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-1ecc086ab7cc9d1d [candidate] Candidate: from the MainActivity screen, tap 'Webview' (Button) was offered but not performed in the recorded evidence
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 9e60e2bd)
- When: tap the control 'Webview' (Button)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-289e5f67d3dda600 [candidate] Candidate: from the MainActivity screen, tap 'Swipe' (Button) was offered but not performed in the recorded evidence
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 9470eaa7)
- When: tap the control 'Swipe' (Button)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-2a266307c0162a76 [candidate] Candidate: from the MainActivity screen, tap 'Forms' (Button) was offered but not performed in the recorded evidence
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 9470eaa7)
- When: tap the control 'Forms' (Button)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-2bfee662ed047d53 [candidate] Candidate: from the MainActivity screen, tap 'Forms' (Button) was offered but not performed in the recorded evidence
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 59053019)
- When: tap the control 'Forms' (Button)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-30ff22338e254319 [candidate] Candidate: from the MainActivity screen, tap 'Swipe' (Button) was offered but not performed in the recorded evidence
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 9e60e2bd)
- When: tap the control 'Swipe' (Button)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-3c12a3056b924aaf [candidate] Candidate: from the MainActivity screen, tap 'Home' (Button) was offered but not performed in the recorded evidence
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 9e60e2bd)
- When: tap the control 'Home' (Button)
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

### Q1-44e704fc990a266b [candidate] Candidate: from the MainActivity screen, tap 'side-menu-item-webview' (ViewGroup) was offered but not performed in the recorded evidence
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 5bc55d79)
- When: tap the control 'side-menu-item-webview' (ViewGroup)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-46d54bb330f3dac4 [candidate] Candidate: from the MainActivity screen, tap 'side-menu-item-data-management' (ViewGroup) was offered but not performed in the recorded evidence
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 5bc55d79)
- When: tap the control 'side-menu-item-data-management' (ViewGroup)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-6230b7c5b6de70db [candidate] Candidate: from the MainActivity screen, tap 'Forms' (Button) was offered but not performed in the recorded evidence
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 9e60e2bd)
- When: tap the control 'Forms' (Button)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-6349f157f9846f8a [candidate] Candidate: from the MainActivity screen, tap 'Login' (Button) was offered but not performed in the recorded evidence
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 9470eaa7)
- When: tap the control 'Login' (Button)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-69a1f05bdaf852e9 [candidate] Candidate: from the MainActivity screen, tap 'side-menu-star-drag' (ViewGroup) was offered but not performed in the recorded evidence
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 5bc55d79)
- When: tap the control 'side-menu-star-drag' (ViewGroup)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-6cce9db8d6c0a38a [candidate] Candidate: from the MainActivity screen, tap 'side-menu-item-forms' (ViewGroup) was offered but not performed in the recorded evidence
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 5bc55d79)
- When: tap the control 'side-menu-item-forms' (ViewGroup)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-6ee16182c58fa444 [candidate] Candidate: from the MainActivity screen, tap 'side-menu-item-drag' (ViewGroup) was offered but not performed in the recorded evidence
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 5bc55d79)
- When: tap the control 'side-menu-item-drag' (ViewGroup)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-73b68fd694aa9b8d [candidate] Candidate: from the MainActivity screen, tap 'side-menu-star-swipe' (ViewGroup) was offered but not performed in the recorded evidence
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 5bc55d79)
- When: tap the control 'side-menu-star-swipe' (ViewGroup)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-7fccc6dbcb321c4d [candidate] Candidate: from the MainActivity screen, tap 'side-menu-item-login' (ViewGroup) was offered but not performed in the recorded evidence
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 5bc55d79)
- When: tap the control 'side-menu-item-login' (ViewGroup)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-8426aabbecfe79a1 [candidate] Candidate: from the MainActivity screen, tap 'Login' (Button) was offered but not performed in the recorded evidence
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 9e60e2bd)
- When: tap the control 'Login' (Button)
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

### Q1-8e1ceb323e3b5b67 [candidate] Candidate: from the MainActivity screen, tap 'Menu' (Button) was offered but not performed in the recorded evidence
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 9470eaa7)
- When: tap the control 'Menu' (Button)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-a21608c72b5459a6 [candidate] Candidate: from the MainActivity screen, tap 'side-menu-star-forms' (ViewGroup) was offered but not performed in the recorded evidence
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 5bc55d79)
- When: tap the control 'side-menu-star-forms' (ViewGroup)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-a42eee13f12a6cb8 [candidate] Candidate: from the MainActivity screen, tap 'side-menu-star-webview' (ViewGroup) was offered but not performed in the recorded evidence
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 5bc55d79)
- When: tap the control 'side-menu-star-webview' (ViewGroup)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-a4459d6cff89a378 [candidate] Candidate: from the MainActivity screen, tap 'Webview' (Button) was offered but not performed in the recorded evidence
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 9470eaa7)
- When: tap the control 'Webview' (Button)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-a7073845ecbf0159 [candidate] Candidate: from the MainActivity screen, tap 'Home' (Button) was offered but not performed in the recorded evidence
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 9470eaa7)
- When: tap the control 'Home' (Button)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-b061611ace0e6cae [candidate] Candidate: from the MainActivity screen, tap 'Drag' (Button) was offered but not performed in the recorded evidence
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 9e60e2bd)
- When: tap the control 'Drag' (Button)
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

### Q1-d29f75f598bcf141 [candidate] Candidate: from the MainActivity screen, back 'BACK' (control) was offered but not performed in the recorded evidence
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 5bc55d79)
- When: back the control 'BACK' (control)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-d8ddcd4615e4ecf6 [candidate] Candidate: from the MainActivity screen, back 'BACK' (control) was offered but not performed in the recorded evidence
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 9e60e2bd)
- When: back the control 'BACK' (control)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-da436e8fc6408f0d [candidate] Candidate: from the MainActivity screen, tap 'side-menu-star-permissions' (ViewGroup) was offered but not performed in the recorded evidence
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 5bc55d79)
- When: tap the control 'side-menu-star-permissions' (ViewGroup)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-de0b7369568d6952 [ready_for_review] From the MainActivity screen, tap 'side-menu-item-permissions' (ViewGroup): explorer outcome new_state [visible text: ['Data', 'side-menu-item-data-management', 'side-menu-item-drag', 'side-menu-item-forms', 'side-menu-item-home'] -> ['Camera', 'Drag', 'Forms', 'Home', 'Location']]
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 5bc55d79) as recorded in state S0003 of run me-20261202T010404-f42161d4; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'side-menu-item-permissions' (ViewGroup)
- Then: the explorer classified the result as 'new_state' (the MainActivity screen, screen family 9470eaa7); visible change: between captures C0004 and C0005 the visible texts changed (21 removed, 21 added; control/text labels ['Data', 'side-menu-item-data-management', 'side-menu-item-drag', 'side-menu-item-forms', 'side-menu-item-home'] replaced by ['Camera', 'Drag', 'Forms', 'Home', 'Location']; fingerprint layers differing: l1, l2, l3, viewport, order, content_outside); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'new_state' (a state-family classification) and visible change: between captures C0004 and C0005 the visible texts changed 
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q3-2f129ac69ea1077b

### Q1-e20658140e00233e [candidate] Candidate: from the MainActivity screen, tap 'side-menu-item-home' (ViewGroup) was offered but not performed in the recorded evidence
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 5bc55d79)
- When: tap the control 'side-menu-item-home' (ViewGroup)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-e3546457c7ea80b4 [ready_for_review] From the MainActivity screen, tap 'Menu' (Button): explorer outcome new_state [visible text: ['Drag', 'FULLY OPEN SOURCE', 'Forms', 'GREAT COMMUNITY', 'Home'] -> ['Data', 'Permissions', 'side-menu-item-data-management', 'side-menu-item-drag', 'side-menu-item-forms']]
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 9e60e2bd) as recorded in state S0002 of run me-20261202T010404-f42161d4; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Menu' (Button)
- Then: the explorer classified the result as 'new_state' (the MainActivity screen, screen family 5bc55d79); visible change: between captures C0003 and C0004 the visible texts changed (17 removed, 22 added; control/text labels ['Drag', 'FULLY OPEN SOURCE', 'Forms', 'GREAT COMMUNITY', 'Home'] replaced by ['Data', 'Permissions', 'side-menu-item-data-management', 'side-menu-item-drag', 'side-menu-item-forms']; fingerprint layers differing: l1, l2, l3, viewport, order, content_outside); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'new_state' (a state-family classification) and visible change: between captures C0003 and C0004 the visible texts changed 
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q3-2f129ac69ea1077b

### Q1-e62a60a7afb2e3a4 [candidate] Candidate: from the MainActivity screen, tap 'side-menu-item-swipe' (ViewGroup) was offered but not performed in the recorded evidence
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 5bc55d79)
- When: tap the control 'side-menu-item-swipe' (ViewGroup)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-ec9e8ced068ca143 [candidate] Candidate: from the MainActivity screen, tap '(unlabelled control)' (ViewGroup) was offered but not performed in the recorded evidence
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 5bc55d79)
- When: tap the control '(unlabelled control)' (ViewGroup)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-f390e5913fdb567b [candidate] Candidate: from the MainActivity screen, tap 'side-menu-star-login' (ViewGroup) was offered but not performed in the recorded evidence
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 5bc55d79)
- When: tap the control 'side-menu-star-login' (ViewGroup)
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

### Q1-f7579282d45dcf9c [ready_for_review] From the MainActivity screen, tap 'Swipe' (Button): explorer outcome new_state [visible text: ['Demo app for the appium-boilerplate', 'Home-screen', 'Support', 'WEBDRIVER', '\U000f0032'] -> ['FULLY OPEN SOURCE', 'GREAT COMMUNITY', 'Swipe horizontal', 'Swipe-screen', 'card']]
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp is on the MainActivity screen (screen family 59053019) as recorded in state S0001 of run me-20261202T010404-f42161d4; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Swipe' (Button)
- Then: the explorer classified the result as 'new_state' (the MainActivity screen, screen family 9e60e2bd); visible change: between captures C0002 and C0003 the visible texts changed (6 removed, 9 added; control/text labels ['Demo app for the appium-boilerplate', 'Home-screen', 'Support', 'WEBDRIVER', '\U000f0032'] replaced by ['FULLY OPEN SOURCE', 'GREAT COMMUNITY', 'Swipe horizontal', 'Swipe-screen', 'card']; fingerprint layers differing: l2, l3, viewport, order, content_outside); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'new_state' (a state-family classification) and visible change: between captures C0002 and C0003 the visible texts changed 
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q3-2f129ac69ea1077b

## Q2: forms and validation (editable fields; recorded inputs; generic input-category candidates)
(0 cases)

## Q3: authentication and session (recorded workflows)
(1 cases)

### Q3-2f129ac69ea1077b [ready_for_review] Recorded sequence of 3 performed steps in run me-20261202T010404-f42161d4: Swipe ... side-menu-item-permissions
- scope: package com.wdiodemoapp; device emulator-5556; occurrences 1
- Given: the application com.wdiodemoapp is on the screen where the first recorded step started (screen family 59053019); the application and device state before the run are not recorded beyond that screen
- When: tap the control 'Swipe' (Button); tap the control 'Menu' (Button); tap the control 'side-menu-item-permissions' (ViewGroup)
- Then: each step ends as recorded (explorer outcome per step); no end-to-end business outcome is recorded for this sequence
- Expected result sources: observed: per-step explorer outcomes: new_state, new_state, new_state
- Test data: as for each step case (no values in the plan)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q1-de0b7369568d6952, Q1-e3546457c7ea80b4, Q1-f7579282d45dcf9c

## Q4: permission-dependent behaviour (recorded permission states and dialogs; future authorization required)
(0 cases)

## Q5: error, empty and network-failure (wording signals; recorded error responses; network-failure candidates)
(0 cases)

## Q7: specification-only proposals from authoritative contract rows that no recorded run exercised (a proposal, not a performed workflow)
(0 cases)

## Coverage gaps and unsupported areas (nothing here means covered)
- **QG:10e0720aa425ce5a** (unexplored areas) run me-20261202T010404-f42161d4: result incomplete_stopped; 4 unresolved scroll regions, 0 blocked frontiers, 37 pending frontier actions: parts of the application were not explored and no case describes their behaviour; to resolve: a further authorized exploration
- **QG:2c877313260898ec** (excluded actions) 4 offered actions of com.wdiodemoapp on emulator-5556 were skipped (excluded by policy or safety, or unsupported); they are not planned as cases; to resolve: a policy that permits them, or an owner decision
- **QG:3e63fa267af74d80** (permission-dependent) no surface report was supplied: permission-dependent cases were not planned; to resolve: a Phase 13 surface report with S4 facts (qualified review input)
- **QG:7b616edb3bad0a5f** (authentication and session) no workflow evidence was supplied for com.wdiodemoapp: authentication and session cases were not planned; to resolve: recorded workflows across the application's login and gated screens
- **QG:bedfe1dba139536d** (build identity) a run's build is not established (run_build_chain): no installation-marker chain: no later identity record on this device; to resolve: an identity record with the apk hash before the run and a later record of the same installation marker (or the build identity recorded in the run itself)
- **QG:d8c77b08e3e3e4ce** (surface report) no Phase 13 surface report was supplied: no case has linked review inputs and permission-dependent cases were not planned; to resolve: a Phase 13 surface report (qualified review input only)

## Tracing
`me.py qa trace --qa DIR --root ROOT --id ID` re-resolves a case's evidence and shows its expectation sources, qualifications and blockers.

