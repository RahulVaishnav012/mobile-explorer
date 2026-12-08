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
- [warning] LED-HIGH-EXCLUSION: 29 of 43 controls items of com.google.samples.apps.nowinandroid.demo.debug are excluded, unsupported or blocked: the plan says nothing about their behaviour

## Planning coverage ledger (dispositions only: nothing is tested or passed)
- controls: discovered 43, linked_to_planned_case 3, candidate_requiring_information 11, blocked 0, excluded_with_reason 29, unsupported 0, unaccounted 0
- recorded_sequences: discovered 1, linked_to_planned_case 1, candidate_requiring_information 0, blocked 0, excluded_with_reason 0, unsupported 0, unaccounted 0
- states: discovered 3, linked_to_planned_case 3, candidate_requiring_information 0, blocked 0, excluded_with_reason 0, unsupported 0, unaccounted 0
- transitions: discovered 3, linked_to_planned_case 3, candidate_requiring_information 0, blocked 0, excluded_with_reason 0, unsupported 0, unaccounted 0
- unaccounted items are defects and appear in findings; the full ledger is in ledger.jsonl

## Journeys (workflow-first)
- {"recorded_sequence": 1}; no inferred candidate workflow was generated: a journey needs recorded evidence of an ordered sequence (a recorded workflow, or consecutive performed actions with state continuity)

## Counts
- cases: 15 (executed: 0; covered by execution: 0)
- by status: {"candidate": 11, "ready_for_review": 4}
- by expectation source (mutually exclusive combinations, add up to the cases): {"observed": 4, "unknown": 11}
- by strongest expectation source (exclusive): {"observed": 4, "unknown": 11}; source membership (OVERLAPPING, does not add up): {"observed": 4, "unknown": 11}
- by package: {"com.google.samples.apps.nowinandroid.demo.debug": 15}; by package kind (fixtures are not application cases): {"application_or_unclassified": 15}
- expectation review required: 15; cleanup unknown: 15
- priority tiers: {"P2": 14, "P3": 1}; evidence confidence: {"high": 4, "low": 11}; execution risk: {"low": 15}
- coverage gaps: 4; occurrences reconciled into existing cases: 0
- counted separately: {"candidates_by_kind": {"candidate_untested_action": 11}, "coverage_gaps": 4, "permission_cases": 0, "recorded_input_cases": 0, "recorded_sequence_cases": 1, "state_changing_operation_cases": 0, "transition_cases": 3, "workflow_cases": 0}
- cleanup by source: {"unknown": 15}; open approval conditions: {"cleanup is unknown": 15, "the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct": 4}
- the case total is a count of PLAN ENTRIES, not of unique application features: a typed action is both a Q1 transition and a Q2 recorded input, a workflow step is also a Q1 transition, and a candidate is not coverage; cases_overlapping_another_rule_or_case says how many entries share a performed action with another entry (4 entries overlap another entry)

## Q1: testable screens and transitions (recorded transitions; untested candidate actions)
(14 cases)

### Q1-1353493509eb7f6a [candidate] Candidate: from the MainActivity screen, tap 'Search' (View) was offered but not performed in the recorded evidence
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5556; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family 850f9d41)
- When: tap the control 'Search' (View)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-158364d38bb34032 [candidate] Candidate: from the MainActivity screen, tap 'Saved' (View) was offered but not performed in the recorded evidence
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5556; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family 1d889322)
- When: tap the control 'Saved' (View)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-1733ca355ac07578 [ready_for_review] From the MainActivity screen, tap 'Saved' (View): explorer outcome new_state [visible text: ['Compose', 'Done', 'Headlines', 'Now in Android', 'UI'] -> ['No saved updates', 'Saved']]
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5556; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family 850f9d41) as recorded in state S0001 of run me-20261201T012928-e600c2e6; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Saved' (View)
- Then: the explorer classified the result as 'new_state' (the MainActivity screen, screen family a5c63795); visible change: between captures C0002 and C0003 the visible texts changed (7 removed, 3 added; control/text labels ['Compose', 'Done', 'Headlines', 'Now in Android', 'UI'] replaced by ['No saved updates', 'Saved']; fingerprint layers differing: l1, l2, l3, viewport, order, content_outside); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'new_state' (a state-family classification) and visible change: between captures C0002 and C0003 the visible texts changed 
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: linked_concern_hypothesis, path_performed); evidence confidence high; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q3-f61532c2376aa781

### Q1-1b06dd7125029384 [candidate] Candidate: from the MainActivity screen, back 'BACK' (control) was offered but not performed in the recorded evidence
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5556; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family 1d889322)
- When: back the control 'BACK' (control)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-219963c85b8823f8 [candidate] Candidate: from the MainActivity screen, tap 'For you' (View) was offered but not performed in the recorded evidence
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5556; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family a5c63795)
- When: tap the control 'For you' (View)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-2f0f60e5c756c4ba [candidate] Candidate: from the MainActivity screen, tap 'Search' (View) was offered but not performed in the recorded evidence
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5556; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family a5c63795)
- When: tap the control 'Search' (View)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-4a9e26dc650b8fd9 [ready_for_review] From the MainActivity screen, tap 'For you' (View): explorer outcome known_state [visible text: ['Accessibility', 'Android Auto', 'Android Studio & Tools', 'Android TV', 'Architecture'] -> ['Compose', 'Done', 'Headlines', 'Now in Android', 'UI']]
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5556; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family 1d889322) as recorded in state S0003 of run me-20261201T012928-e600c2e6; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'For you' (View)
- Then: the explorer classified the result as 'known_state' (the MainActivity screen, screen family 850f9d41); visible change: between captures C0004 and C0005 the visible texts changed (10 removed, 7 added; control/text labels ['Accessibility', 'Android Auto', 'Android Studio & Tools', 'Android TV', 'Architecture'] replaced by ['Compose', 'Done', 'Headlines', 'Now in Android', 'UI']; fingerprint layers differing: l1, l2, l3, viewport, order, content_outside); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'known_state' (a state-family classification) and visible change: between captures C0004 and C0005 the visible texts change
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: linked_concern_hypothesis, path_performed); evidence confidence high; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q3-f61532c2376aa781

### Q1-4bbeea95e3c3bcbd [candidate] Candidate: from the MainActivity screen, tap 'Settings' (View) was offered but not performed in the recorded evidence
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5556; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family a5c63795)
- When: tap the control 'Settings' (View)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-9471f3fece728074 [candidate] Candidate: from the MainActivity screen, tap 'Search' (View) was offered but not performed in the recorded evidence
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5556; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family 1d889322)
- When: tap the control 'Search' (View)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-a2aa2f2197d25ebc [ready_for_review] From the MainActivity screen, tap 'Interests' (View): explorer outcome new_state [visible text: ['No saved updates', 'Saved'] -> ['Accessibility', 'Android Auto', 'Android Studio & Tools', 'Android TV', 'Architecture']]
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5556; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family a5c63795) as recorded in state S0002 of run me-20261201T012928-e600c2e6; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Interests' (View)
- Then: the explorer classified the result as 'new_state' (the MainActivity screen, screen family 1d889322); visible change: between captures C0003 and C0004 the visible texts changed (3 removed, 12 added; control/text labels ['No saved updates', 'Saved'] replaced by ['Accessibility', 'Android Auto', 'Android Studio & Tools', 'Android TV', 'Architecture']; fingerprint layers differing: l1, l2, l3, viewport, order, content_outside); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'new_state' (a state-family classification) and visible change: between captures C0003 and C0004 the visible texts changed 
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: linked_concern_hypothesis, path_performed); evidence confidence high; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q3-f61532c2376aa781

### Q1-ae77113539c55773 [candidate] Candidate: from the MainActivity screen, tap 'Settings' (View) was offered but not performed in the recorded evidence
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5556; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family 1d889322)
- When: tap the control 'Settings' (View)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-d882ef52a3361617 [candidate] Candidate: from the MainActivity screen, tap 'Settings' (View) was offered but not performed in the recorded evidence
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5556; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family 850f9d41)
- When: tap the control 'Settings' (View)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-f3f72d24c8df3b43 [candidate] Candidate: from the MainActivity screen, tap 'Interests' (View) was offered but not performed in the recorded evidence
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5556; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family 850f9d41)
- When: tap the control 'Interests' (View)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-f8eebd6278f8fa66 [candidate] Candidate: from the MainActivity screen, back 'BACK' (control) was offered but not performed in the recorded evidence
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5556; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family a5c63795)
- When: back the control 'BACK' (control)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

## Q2: forms and validation (editable fields; recorded inputs; generic input-category candidates)
(0 cases)

## Q3: authentication and session (recorded workflows)
(1 cases)

### Q3-f61532c2376aa781 [ready_for_review] Recorded sequence of 3 performed steps in run me-20261201T012928-e600c2e6: Saved ... For you
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5556; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the screen where the first recorded step started (screen family 850f9d41); the application and device state before the run are not recorded beyond that screen
- When: tap the control 'Saved' (View); tap the control 'Interests' (View); tap the control 'For you' (View)
- Then: each step ends as recorded (explorer outcome per step); no end-to-end business outcome is recorded for this sequence
- Expected result sources: observed: per-step explorer outcomes: new_state, new_state, known_state
- Test data: as for each step case (no values in the plan)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence high; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it); also covered by Q1-1733ca355ac07578, Q1-4a9e26dc650b8fd9, Q1-a2aa2f2197d25ebc

## Q4: permission-dependent behaviour (recorded permission states and dialogs; future authorization required)
(0 cases)

## Q5: error, empty and network-failure (wording signals; recorded error responses; network-failure candidates)
(0 cases)

## Q7: specification-only proposals from authoritative contract rows that no recorded run exercised (a proposal, not a performed workflow)
(0 cases)

## Coverage gaps and unsupported areas (nothing here means covered)
- **QG:01a835dbee78fae6** (authentication and session) no workflow evidence was supplied for com.google.samples.apps.nowinandroid.demo.debug: authentication and session cases were not planned; to resolve: recorded workflows across the application's login and gated screens
- **QG:507c90497eb861a6** (excluded actions) 29 offered actions of com.google.samples.apps.nowinandroid.demo.debug on emulator-5556 were skipped (excluded by policy or safety, or unsupported); they are not planned as cases; to resolve: a policy that permits them, or an owner decision
- **QG:76703a4804178dce** (permission-dependent) the surface report holds no S4 permission facts (it read 0 permission records, 0 of them sensitive or dangerous; permission operation records are not part of the Phase 12 model, so a surface report carries them only when they are supplied with --permission-event): permission-dependent cases were not planned. This is missing input, not evidence that the application has no permission-dependent functionality; to resolve: a surface report built with the existing --permission-event pathway over the historical permission operation records, or permission inventories with sensitive or dangerous permissions
- **QG:a4ce3a90116acd59** (unexplored areas) run me-20261201T012928-e600c2e6: result partial_unresolved_or_blocked; 2 unresolved scroll regions, 0 blocked frontiers, 11 pending frontier actions: parts of the application were not explored and no case describes their behaviour; to resolve: a further authorized exploration

## Tracing
`me.py qa trace --qa DIR --root ROOT --id ID` re-resolves a case's evidence and shows its expectation sources, qualifications and blockers.

