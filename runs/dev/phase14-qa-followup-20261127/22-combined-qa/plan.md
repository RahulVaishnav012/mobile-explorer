# QA plan (offline, read-only; plans, not results)

Every case below is a PLAN. None was executed; none is marked passed, failed or covered.

## Read this first
- these are plans, not results: no case was executed and none is marked passed, failed or covered
- an observed expectation is not specification-backed and not automatically correct product behaviour
- priority, evidence confidence and execution risk are separate assessments
- no device, host or network was touched; no protected evidence was opened; no credential, typed value or token is copied
- Phase 13 reports are qualified review input only, never proof of a vulnerability
- plans and metadata can be sensitive: review before sharing; not claimed safe to share

## Counts
- cases: 125 (executed: 0; covered by execution: 0)
- by status: {"candidate": 86, "planned": 39}
- by expectation source: {"observed": 39, "unknown": 86}
- expectation review required: 125; cleanup unknown: 116
- priority tiers: {"P1": 3, "P2": 109, "P3": 13}; evidence confidence: {"high": 6, "low": 86, "medium": 33}; execution risk: {"high": 3, "low": 79, "medium": 43}
- coverage gaps: 22; occurrences reconciled into existing cases: 20
- counted separately: {"candidates_by_kind": {"candidate_error_response": 4, "candidate_network_failure": 3, "candidate_untested_action": 49, "form_input_candidate": 16, "permission_dependent_behaviour_candidate": 14}, "coverage_gaps": 22, "permission_cases": 22, "recorded_input_cases": 0, "transition_cases": 16, "workflow_cases": 1}
- cleanup by source: {"inferred": 6, "observed": 3, "unknown": 116}; open approval conditions: {"cleanup is unknown": 116, "evidence is not integrity-verified (unsealed or unverified seal)": 1, "identity or attribution is qualified": 64}
- the case total is a count of PLAN ENTRIES, not of unique application features: a typed action is both a Q1 transition and a Q2 recorded input, a workflow step is also a Q1 transition, and a candidate is not coverage; cases_overlapping_another_rule_or_case says how many entries share a performed action with another entry (6 entries overlap another entry)

## Q1: testable screens and transitions (recorded transitions; untested candidate actions)
(65 cases)

### Q1-02bec3a89cc1d533 [candidate] Candidate: from the MainActivity screen, tap 'Saved' (View) was offered but not performed in the recorded evidence
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5554; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family 891d9979)
- When: tap the control 'Saved' (View)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-0c0936ea3ff3fd80 [planned] From the MainActivity screen, tap 'NOT FOLLOWING' (View): explorer outcome no_change (same screen family) [visible text: ['FOLLOWING'] -> ['NOT FOLLOWING']]
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5556; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family 65e0780d) as recorded in state S0002 of run me-20261124T013704-ab7d7d6f; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'NOT FOLLOWING' (View)
- Then: the explorer classified the result as 'no_change' with no new screen recorded; visible change: between captures C0006 and C0007 the visible texts changed (1 removed, 1 added; control/text labels ['FOLLOWING'] replaced by ['NOT FOLLOWING']; fingerprint layers differing: l2, l3, viewport, order); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'no_change' (a state-family classification) and visible change: between captures C0006 and C0007 the visible texts changed 
- Test data: no test data: the control is operated without typed values
- Cleanup (observed): perform the same control again as run me-20261124T013704-ab7d7d6f action A0002 did: it returned the visible screen condition to the one reco
- Needs: navigation, persistent_change; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: linked_concern_hypothesis, path_performed, storage_change); evidence confidence high; execution risk high
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: none
- Execution: not authorized (approval would not authorize it)

### Q1-0df46b817387f801 [candidate] Candidate: from the MainActivity screen, tap 'Settings' (View) was offered but not performed in the recorded evidence
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5556; occurrences 2
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family 31ed4682)
- When: tap the control 'Settings' (View)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-0e84347c064ec2fb [candidate] Candidate: from the MainActivity screen, tap 'Interests' (View) was offered but not performed in the recorded evidence
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5554; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family 850f9d41)
- When: tap the control 'Interests' (View)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-1353493509eb7f6a [candidate] Candidate: from the MainActivity screen, tap 'Search' (View) was offered but not performed in the recorded evidence
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5556; occurrences 3
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family 850f9d41)
- When: tap the control 'Search' (View)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-158364d38bb34032 [candidate] Candidate: from the MainActivity screen, tap 'Saved' (View) was offered but not performed in the recorded evidence
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5556; occurrences 3
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family 1d889322)
- When: tap the control 'Saved' (View)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-1824338e83587551 [candidate] Candidate: from the MainActivity screen, tap 'Settings' (View) was offered but not performed in the recorded evidence
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5554; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family 1d889322)
- When: tap the control 'Settings' (View)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-1b06dd7125029384 [candidate] Candidate: from the MainActivity screen, back 'BACK' (control) was offered but not performed in the recorded evidence
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5556; occurrences 2
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family 1d889322)
- When: back the control 'BACK' (control)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-1e3823cf6c7e7869 [candidate] Candidate: from the MainActivity screen, tap 'Back' (View) was offered but not performed in the recorded evidence
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5554; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family 65e0780d)
- When: tap the control 'Back' (View)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-2839ed5f0fecb58e [planned] From the MainActivity screen, back 'BACK' (control): explorer outcome new_state
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5554; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family d3d1452f) as recorded in state S0006 of run me-20261104T071039-2f902613; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: back the control 'BACK' (control)
- Then: the explorer classified the result as 'new_state' (the MainActivity screen, screen family ba10913d); visible change: no visible comparison is possible (no capture before and after the action by time); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'new_state' (a state-family classification) and visible change: no visible comparison is possible (no capture before and af
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: linked_concern_hypothesis, path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q1-284b059725317ef1 [planned] From the MainActivity screen, back 'BACK' (control): explorer outcome known_state [visible text: ['Back', 'Bookmark', 'NOT FOLLOWING', 'Oct 7, 2022 • Article 📚'] -> ['Accessibility', 'Android Auto', 'Android Studio & Tools', 'Android TV', 'Architecture']]
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5556; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family 65e0780d) as recorded in state S0002 of run me-20261124T013704-ab7d7d6f; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: back the control 'BACK' (control)
- Then: the explorer classified the result as 'known_state' (the MainActivity screen, screen family 1d889322); visible change: between captures C0007 and C0008 the visible texts changed (7 removed, 13 added; control/text labels ['Back', 'Bookmark', 'NOT FOLLOWING', 'Oct 7, 2022 • Article 📚'] replaced by ['Accessibility', 'Android Auto', 'Android Studio & Tools', 'Android TV', 'Architecture']; fingerprint layers differing: l1, l2, l3, viewport, order, content_outside); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'known_state' (a state-family classification) and visible change: between captures C0007 and C0008 the visible texts change
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: linked_concern_hypothesis, path_performed); evidence confidence high; execution risk low
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown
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
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-333b3409ab3a42ab [planned] From the MainActivity screen, tap 'Saved' (View): explorer outcome new_state [visible text: ['No saved updates', 'Saved'] -> ['Accessibility', 'Android Auto', 'Android Studio & Tools', 'Android TV', 'Architecture']]
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5554; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family 850f9d41) as recorded in state S0001 of run me-20261104T071039-2f902613; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Saved' (View)
- Then: the explorer classified the result as 'new_state' (the MainActivity screen, screen family a5c63795); visible change: between captures C0005 and C0006 the visible texts changed (3 removed, 10 added; control/text labels ['No saved updates', 'Saved'] replaced by ['Accessibility', 'Android Auto', 'Android Studio & Tools', 'Android TV', 'Architecture']; fingerprint layers differing: l1, l2, l3, viewport, order, content_outside); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'new_state' (a state-family classification) and visible change: between captures C0005 and C0006 the visible texts changed 
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: linked_concern_hypothesis, path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q1-3754f33dcf405a6a [candidate] Candidate: from the MainActivity screen, tap 'Settings' (View) was offered but not performed in the recorded evidence
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5554; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family a5c63795)
- When: tap the control 'Settings' (View)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-3e4797ede3d058a7 [planned] From the MainActivity screen, tap 'Saved' (View): explorer outcome new_state
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5554; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family 65e0780d) as recorded in state S0001 of run me-20261116T022257-94379497; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Saved' (View)
- Then: the explorer classified the result as 'new_state' (the MainActivity screen, screen family a8c19db6); visible change: no visible comparison is possible (no capture before and after the action by time); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'new_state' (a state-family classification) and visible change: no visible comparison is possible (no capture before and af
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P1 (factors: auth_or_session, linked_concern_hypothesis, path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it); also covered by Q3-62c3be4d34a7f050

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
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-4308f78894382351 [planned] From the MainActivity screen, tap 'Interests' (View): explorer outcome new_state [visible text: ['Compose', 'Done', 'Headlines', 'Now in Android', 'UI'] -> ['Accessibility', 'Android Auto', 'Android Studio & Tools', 'Android TV', 'Architecture']]
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5556; occurrences 2
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family 850f9d41) as recorded in state S0002 of run me-20261120T053337-b478cdf0; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Interests' (View)
- Then: the explorer classified the result as 'new_state' (the MainActivity screen, screen family 1d889322); visible change: between captures C0002 and C0003 the visible texts changed (7 removed, 10 added; control/text labels ['Compose', 'Done', 'Headlines', 'Now in Android', 'UI'] replaced by ['Accessibility', 'Android Auto', 'Android Studio & Tools', 'Android TV', 'Architecture']; fingerprint layers differing: l1, l2, l3, viewport, order, content_outside); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'new_state' (a state-family classification) and visible change: between captures C0002 and C0003 the visible texts changed 
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: linked_concern_hypothesis, path_performed); evidence confidence high; execution risk low
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown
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
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-49cdadd4c1e07df8 [planned] From the MainActivity screen, tap 'Bookmark' (View): explorer outcome no_change (same screen family)
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5554; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family 65e0780d) as recorded in state S0001 of run me-20261116T022257-94379497; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Bookmark' (View)
- Then: the explorer classified the result as 'no_change' with no new screen recorded; visible change: no visible comparison is possible (capture timestamps have one-second resolution and capture C0004 falls in the same second as the action, so its order relative to the action is not established); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'no_change' (a state-family classification) and visible change: no visible comparison is possible (capture timestamps have 
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P1 (factors: auth_or_session, linked_concern_hypothesis, path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it); also covered by Q3-62c3be4d34a7f050

### Q1-528d729e3cf309ca [planned] From the MainActivity screen, back 'BACK' (control): explorer outcome known_state
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5554; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family 5b1f84bf) as recorded in state S0002 of run me-20261104T071039-2f902613; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: back the control 'BACK' (control)
- Then: the explorer classified the result as 'known_state' (the MainActivity screen, screen family 850f9d41); visible change: no visible comparison is possible (capture timestamps have one-second resolution and capture C0004 falls in the same second as the action, so its order relative to the action is not established); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'known_state' (a state-family classification) and visible change: no visible comparison is possible (capture timestamps hav
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: linked_concern_hypothesis, path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown; identity or attribution is qualified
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
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-65ac5a4de26b8a48 [candidate] Candidate: from the MainActivity screen, tap 'Search' (View) was offered but not performed in the recorded evidence
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5554; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family 850f9d41)
- When: tap the control 'Search' (View)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-6b63deef3759c513 [candidate] Candidate: from the MainActivity screen, tap 'Saved' (View) was offered but not performed in the recorded evidence
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5556; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family 65e0780d)
- When: tap the control 'Saved' (View)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-743482d687b029d5 [candidate] Candidate: from the MainActivity screen, tap 'Back' (View) was offered but not performed in the recorded evidence
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5554; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family 891d9979)
- When: tap the control 'Back' (View)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-758f6d64918e1c02 [planned] From the MainActivity screen, tap 'NOT FOLLOWING' (View): explorer outcome no_change (same screen family) [visible text: ['NOT FOLLOWING'] -> ['FOLLOWING']]
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5556; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family 65e0780d) as recorded in state S0002 of run me-20261124T013704-ab7d7d6f; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'NOT FOLLOWING' (View)
- Then: the explorer classified the result as 'no_change' with no new screen recorded; visible change: between captures C0004 and C0005 the visible texts changed (1 removed, 1 added; control/text labels ['NOT FOLLOWING'] replaced by ['FOLLOWING']; fingerprint layers differing: l2, l3, viewport, order); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'no_change' (a state-family classification) and visible change: between captures C0004 and C0005 the visible texts changed 
- Test data: no test data: the control is operated without typed values
- Cleanup (observed): perform the same control again as run me-20261124T013704-ab7d7d6f action A0003 did: it returned the visible screen condition to the one reco
- Needs: navigation, persistent_change; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: linked_concern_hypothesis, path_performed, storage_change); evidence confidence high; execution risk high
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: none
- Execution: not authorized (approval would not authorize it)

### Q1-76fd4af477160ceb [planned] From the MainActivity screen, tap 'Interests' (View): explorer outcome new_state [visible text: ['Accessibility', 'Android Auto', 'Android Studio & Tools', 'Android TV', 'Architecture'] -> ['Back', 'Recent searches']]
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5554; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family a5c63795) as recorded in state S0003 of run me-20261104T071039-2f902613; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Interests' (View)
- Then: the explorer classified the result as 'new_state' (the MainActivity screen, screen family 1d889322); visible change: between captures C0006 and C0007 the visible texts changed (11 removed, 2 added; control/text labels ['Accessibility', 'Android Auto', 'Android Studio & Tools', 'Android TV', 'Architecture'] replaced by ['Back', 'Recent searches']; fingerprint layers differing: l1, l2, l3, viewport, order, content_outside); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'new_state' (a state-family classification) and visible change: between captures C0006 and C0007 the visible texts changed 
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: linked_concern_hypothesis, path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q1-77e7c6752883d7d8 [candidate] Candidate: from the MainActivity screen, tap 'Back' (View) was offered but not performed in the recorded evidence
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5556; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family 65e0780d)
- When: tap the control 'Back' (View)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-7fce4dc858c094a1 [candidate] Candidate: from the MainActivity screen, tap 'For you' (View) was offered but not performed in the recorded evidence
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5554; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family ba10913d)
- When: tap the control 'For you' (View)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-86ce92b22d19f59a [planned] From the MainActivity screen, tap 'Settings' (View): explorer outcome new_state
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5554; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family 850f9d41) as recorded in state S0001 of run me-20261104T071039-2f902613; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Settings' (View)
- Then: the explorer classified the result as 'new_state' (the MainActivity screen, screen family 5b1f84bf); visible change: no visible comparison is possible (1 other action(s) of the run happened between the nearest captures (C0003 and C0004), so a difference cannot be attributed to this action); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'new_state' (a state-family classification) and visible change: no visible comparison is possible (1 other action(s) of the
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: linked_concern_hypothesis, path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q1-87b9b82c5b787413 [candidate] Candidate: from the MainActivity screen, tap 'Search' (View) was offered but not performed in the recorded evidence
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5554; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family a5c63795)
- When: tap the control 'Search' (View)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-8ed86ca56a9a8a6c [candidate] Candidate: from the MainActivity screen, tap 'For you' (View) was offered but not performed in the recorded evidence
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5554; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family 1d889322)
- When: tap the control 'For you' (View)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown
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
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-90da4b8a12901774 [candidate] Candidate: from the MainActivity screen, tap 'Back' (View) was offered but not performed in the recorded evidence
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5554; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family ba10913d)
- When: tap the control 'Back' (View)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-927541da0c17bf3d [candidate] Candidate: from the MainActivity screen, tap 'Saved' (View) was offered but not performed in the recorded evidence
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5554; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family 1d889322)
- When: tap the control 'Saved' (View)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-9471f3fece728074 [candidate] Candidate: from the MainActivity screen, tap 'Search' (View) was offered but not performed in the recorded evidence
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5556; occurrences 3
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family 1d889322)
- When: tap the control 'Search' (View)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-94e3172a3dd73642 [candidate] Candidate: from the MainActivity screen, tap 'For you' (View) was offered but not performed in the recorded evidence
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5554; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family a8c19db6)
- When: tap the control 'For you' (View)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-9514e5e5d799608d [planned] From the MainActivity screen, tap 'NOT FOLLOWING' (View): explorer outcome no_change (same screen family)
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5554; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family 65e0780d) as recorded in state S0001 of run me-20261116T022257-94379497; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'NOT FOLLOWING' (View)
- Then: the explorer classified the result as 'no_change' with no new screen recorded; visible change: no visible comparison is possible (capture timestamps have one-second resolution and capture C0003 falls in the same second as the action, so its order relative to the action is not established); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'no_change' (a state-family classification) and visible change: no visible comparison is possible (capture timestamps have 
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P1 (factors: auth_or_session, linked_concern_hypothesis, path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it); also covered by Q3-62c3be4d34a7f050

### Q1-97a39517ebd31747 [candidate] Candidate: from the MainActivity screen, back 'BACK' (control) was offered but not performed in the recorded evidence
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5554; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family 891d9979)
- When: back the control 'BACK' (control)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-9a59a43850062447 [planned] From the MainActivity screen, tap 'GET item' (Button): explorer outcome no_change (same screen family) [visible text: ['ready'] -> []]
- scope: package me.fixture.netlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.netlab is on the MainActivity screen (screen family e0ad6d29) as recorded in state S0001 of run me-20261123T022618-af278573; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'GET item' (Button)
- Then: the explorer classified the result as 'no_change' with no new screen recorded; visible change: between captures C0002 and C0003 the visible texts changed (1 removed, 1 added; control/text labels ['ready'] replaced by []; fingerprint layers differing: l2, l3, content_outside); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'no_change' (a state-family classification) and visible change: between captures C0002 and C0003 the visible texts changed 
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: network_dependent, path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it); also covered by Q5-78304a3771c458b9

### Q1-a39c6eb8f5f2dbb8 [candidate] Candidate: from the MainActivity screen, tap 'Search' (View) was offered but not performed in the recorded evidence
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5554; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family a8c19db6)
- When: tap the control 'Search' (View)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-a9e7f48cc6b460ee [candidate] Candidate: from the MainActivity screen, tap 'For you' (View) was offered but not performed in the recorded evidence
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5554; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family a5c63795)
- When: tap the control 'For you' (View)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-aa066d9b04cb9322 [candidate] Candidate: from the MainActivity screen, tap 'Settings' (View) was offered but not performed in the recorded evidence
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5554; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family a8c19db6)
- When: tap the control 'Settings' (View)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-aac41cbf0284245a [candidate] Candidate: from the MainActivity screen, tap 'Interests' (View) was offered but not performed in the recorded evidence
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5554; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family a8c19db6)
- When: tap the control 'Interests' (View)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-abfcf78bcd65cdfb [candidate] Candidate: from the MainActivity screen, tap 'For you' (View) was offered but not performed in the recorded evidence
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5556; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family 65e0780d)
- When: tap the control 'For you' (View)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-ae1ec94a81acbad4 [candidate] Candidate: from the MainActivity screen, back 'BACK' (control) was offered but not performed in the recorded evidence
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5554; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family a5c63795)
- When: back the control 'BACK' (control)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-ae77113539c55773 [candidate] Candidate: from the MainActivity screen, tap 'Settings' (View) was offered but not performed in the recorded evidence
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5556; occurrences 3
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family 1d889322)
- When: tap the control 'Settings' (View)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-b98bfd2d688cc159 [candidate] Candidate: from the MainActivity screen, tap 'Search' (View) was offered but not performed in the recorded evidence
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5556; occurrences 2
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family 31ed4682)
- When: tap the control 'Search' (View)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-b9fa78d5d99fe44e [candidate] Candidate: from the MainActivity screen, back 'BACK' (control) was offered but not performed in the recorded evidence
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5554; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family ba10913d)
- When: back the control 'BACK' (control)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-bb46ac5959525809 [candidate] Candidate: from the MainActivity screen, tap 'For you' (View) was offered but not performed in the recorded evidence
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5554; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family 65e0780d)
- When: tap the control 'For you' (View)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-c240a20d957a438b [candidate] Candidate: from the MainActivity screen, tap 'Back' (View) was offered but not performed in the recorded evidence
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5554; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family d3d1452f)
- When: tap the control 'Back' (View)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-c70827345b703300 [candidate] Candidate: from the MainActivity screen, tap 'Saved' (View) was offered but not performed in the recorded evidence
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5556; occurrences 3
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family 850f9d41)
- When: tap the control 'Saved' (View)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-cdce570d3d62e378 [candidate] Candidate: from the MainActivity screen, back 'BACK' (control) was offered but not performed in the recorded evidence
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5554; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family 1d889322)
- When: back the control 'BACK' (control)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-d363e9de170adf4a [candidate] Candidate: from the MainActivity screen, back 'BACK' (control) was offered but not performed in the recorded evidence
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5556; occurrences 3
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family 850f9d41)
- When: back the control 'BACK' (control)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-d629fe7e24d19c13 [candidate] Candidate: from the MainActivity screen, tap 'Saved' (View) was offered but not performed in the recorded evidence
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5556; occurrences 2
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family 31ed4682)
- When: tap the control 'Saved' (View)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-d7ee3ccbc2a44c46 [planned] From the MainActivity screen, tap 'Search' (View): explorer outcome new_state [visible text: ['For you', 'Interests', 'Saved'] -> []]
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5554; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family 1d889322) as recorded in state S0004 of run me-20261104T071039-2f902613; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Search' (View)
- Then: the explorer classified the result as 'new_state' (the MainActivity screen, screen family 891d9979); visible change: between captures C0007 and C0008 the visible texts changed (3 removed, 0 added; control/text labels ['For you', 'Interests', 'Saved'] replaced by []; fingerprint layers differing: l1, l2, l3, content_outside); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'new_state' (a state-family classification) and visible change: between captures C0007 and C0008 the visible texts changed 
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: linked_concern_hypothesis, path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q1-d882ef52a3361617 [candidate] Candidate: from the MainActivity screen, tap 'Settings' (View) was offered but not performed in the recorded evidence
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5556; occurrences 3
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family 850f9d41)
- When: tap the control 'Settings' (View)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-d93880c1e57b0e89 [candidate] Candidate: from the MainActivity screen, tap 'Saved' (View) was offered but not performed in the recorded evidence
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5554; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family ba10913d)
- When: tap the control 'Saved' (View)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown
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
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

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
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-e6439e907d9e1922 [planned] From the MainActivity screen, tap 'Compose Follow interest' (View): explorer outcome new_state [visible text: ['Accessibility', 'Android Auto', 'Android Studio & Tools', 'Android TV', 'Architecture'] -> ['Back', 'Bookmark', 'NOT FOLLOWING', 'Oct 7, 2022 • Article 📚']]
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5556; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family 1d889322) as recorded in state S0001 of run me-20261124T013704-ab7d7d6f; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Compose Follow interest' (View)
- Then: the explorer classified the result as 'new_state' (the MainActivity screen, screen family 65e0780d); visible change: between captures C0003 and C0004 the visible texts changed (13 removed, 7 added; control/text labels ['Accessibility', 'Android Auto', 'Android Studio & Tools', 'Android TV', 'Architecture'] replaced by ['Back', 'Bookmark', 'NOT FOLLOWING', 'Oct 7, 2022 • Article 📚']; fingerprint layers differing: l1, l2, l3, viewport, order, content_outside); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'new_state' (a state-family classification) and visible change: between captures C0003 and C0004 the visible texts changed 
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: linked_concern_hypothesis, path_performed); evidence confidence high; execution risk low
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

... 5 more in test-cases.jsonl

## Q2: forms and validation (editable fields; recorded inputs; generic input-category candidates)
(16 cases)

### Q2-42f88ceefab0355f [candidate] Candidate: on the MainActivity screen, enter a 'special characters' value in the EditText 'searchTextField'
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5554; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug shows the MainActivity screen with the editable field 'searchTextField' (EditText)
- When: enter a value of the category 'special characters' (punctuation, whitespace and non-ASCII characters) into 'searchTextField' and submit if the screen offers a submit control
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: a synthetic value of this category chosen by the test author (never a real credential)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-43ee613c2a780d74 [candidate] Candidate: on the MainActivity screen, enter a 'special characters' value in the EditText 'searchTextField'
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5554; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug shows the MainActivity screen with the editable field 'searchTextField' (EditText)
- When: enter a value of the category 'special characters' (punctuation, whitespace and non-ASCII characters) into 'searchTextField' and submit if the screen offers a submit control
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: a synthetic value of this category chosen by the test author (never a real credential)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-44099ebe5a374666 [candidate] Candidate: on the MainActivity screen, enter a 'boundary length' value in the EditText 'searchTextField'
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5554; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug shows the MainActivity screen with the editable field 'searchTextField' (EditText)
- When: enter a value of the category 'boundary length' (very short and very long values) into 'searchTextField' and submit if the screen offers a submit control
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: a synthetic value of this category chosen by the test author (never a real credential)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-50544bc2336253b4 [candidate] Candidate: on the MainActivity screen, enter a 'special characters' value in the EditText '(unlabelled field)'
- scope: package me.fixture.netlab; device emulator-5556; occurrences 3
- Given: the application me.fixture.netlab shows the MainActivity screen with the editable field '(unlabelled field)' (EditText)
- When: enter a value of the category 'special characters' (punctuation, whitespace and non-ASCII characters) into '(unlabelled field)' and submit if the screen offers a submit control
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: a synthetic value of this category chosen by the test author (never a real credential)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-546b8f8b618214f9 [candidate] Candidate: on the MainActivity screen, enter a 'empty' value in the EditText '(unlabelled field)'
- scope: package me.fixture.netlab; device emulator-5556; occurrences 3
- Given: the application me.fixture.netlab shows the MainActivity screen with the editable field '(unlabelled field)' (EditText)
- When: enter a value of the category 'empty' (no value) into '(unlabelled field)' and submit if the screen offers a submit control
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: a synthetic value of this category chosen by the test author (never a real credential)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-5a9347dde4e0fa0b [candidate] Candidate: on the MainActivity screen, enter a 'boundary length' value in the EditText 'searchTextField'
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5554; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug shows the MainActivity screen with the editable field 'searchTextField' (EditText)
- When: enter a value of the category 'boundary length' (very short and very long values) into 'searchTextField' and submit if the screen offers a submit control
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: a synthetic value of this category chosen by the test author (never a real credential)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-79dc8f6fa697adc4 [candidate] Candidate: on the MainActivity screen, enter a 'wrong format' value in the EditText 'searchTextField'
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5554; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug shows the MainActivity screen with the editable field 'searchTextField' (EditText)
- When: enter a value of the category 'wrong format' (a value not matching the format the field seems to expect) into 'searchTextField' and submit if the screen offers a submit control
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: a synthetic value of this category chosen by the test author (never a real credential)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-7b72fcac35c1ad5c [candidate] Candidate: on the MainActivity screen, enter a 'empty' value in the EditText 'searchTextField'
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5554; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug shows the MainActivity screen with the editable field 'searchTextField' (EditText)
- When: enter a value of the category 'empty' (no value) into 'searchTextField' and submit if the screen offers a submit control
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: a synthetic value of this category chosen by the test author (never a real credential)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-7cf33ddf44804002 [candidate] Candidate: on the MainActivity screen, enter a 'empty' value in the EditText 'searchTextField'
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5554; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug shows the MainActivity screen with the editable field 'searchTextField' (EditText)
- When: enter a value of the category 'empty' (no value) into 'searchTextField' and submit if the screen offers a submit control
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: a synthetic value of this category chosen by the test author (never a real credential)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-91013d7da7edbea9 [candidate] Candidate: on the MainActivity screen, enter a 'special characters' value in the EditText 'searchTextField'
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5554; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug shows the MainActivity screen with the editable field 'searchTextField' (EditText)
- When: enter a value of the category 'special characters' (punctuation, whitespace and non-ASCII characters) into 'searchTextField' and submit if the screen offers a submit control
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: a synthetic value of this category chosen by the test author (never a real credential)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-9a7f5f34563a74b8 [candidate] Candidate: on the MainActivity screen, enter a 'wrong format' value in the EditText '(unlabelled field)'
- scope: package me.fixture.netlab; device emulator-5556; occurrences 3
- Given: the application me.fixture.netlab shows the MainActivity screen with the editable field '(unlabelled field)' (EditText)
- When: enter a value of the category 'wrong format' (a value not matching the format the field seems to expect) into '(unlabelled field)' and submit if the screen offers a submit control
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: a synthetic value of this category chosen by the test author (never a real credential)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-a0313b50f2c8b31d [candidate] Candidate: on the MainActivity screen, enter a 'wrong format' value in the EditText 'searchTextField'
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5554; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug shows the MainActivity screen with the editable field 'searchTextField' (EditText)
- When: enter a value of the category 'wrong format' (a value not matching the format the field seems to expect) into 'searchTextField' and submit if the screen offers a submit control
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: a synthetic value of this category chosen by the test author (never a real credential)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-b35f8905161963a8 [candidate] Candidate: on the MainActivity screen, enter a 'wrong format' value in the EditText 'searchTextField'
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5554; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug shows the MainActivity screen with the editable field 'searchTextField' (EditText)
- When: enter a value of the category 'wrong format' (a value not matching the format the field seems to expect) into 'searchTextField' and submit if the screen offers a submit control
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: a synthetic value of this category chosen by the test author (never a real credential)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-ccabf258864f0f59 [candidate] Candidate: on the MainActivity screen, enter a 'empty' value in the EditText 'searchTextField'
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5554; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug shows the MainActivity screen with the editable field 'searchTextField' (EditText)
- When: enter a value of the category 'empty' (no value) into 'searchTextField' and submit if the screen offers a submit control
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: a synthetic value of this category chosen by the test author (never a real credential)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-d6e26e0181828c07 [candidate] Candidate: on the MainActivity screen, enter a 'boundary length' value in the EditText 'searchTextField'
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5554; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug shows the MainActivity screen with the editable field 'searchTextField' (EditText)
- When: enter a value of the category 'boundary length' (very short and very long values) into 'searchTextField' and submit if the screen offers a submit control
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: a synthetic value of this category chosen by the test author (never a real credential)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q2-f1260e3c11f3bb72 [candidate] Candidate: on the MainActivity screen, enter a 'boundary length' value in the EditText '(unlabelled field)'
- scope: package me.fixture.netlab; device emulator-5556; occurrences 3
- Given: the application me.fixture.netlab shows the MainActivity screen with the editable field '(unlabelled field)' (EditText)
- When: enter a value of the category 'boundary length' (very short and very long values) into '(unlabelled field)' and submit if the screen offers a submit control
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: a synthetic value of this category chosen by the test author (never a real credential)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

## Q3: authentication and session (recorded workflows)
(1 cases)

### Q3-62c3be4d34a7f050 [planned] Workflow 'nia follow bookmark saved' (business_flow): repeat the 3 recorded step(s)
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5554; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on screen family 65e0780d (MainActivity) with authentication state unknown; an approved test account is available by reference (never a credential value)
- When: tap 'NOT FOLLOWING'; tap 'Bookmark'; tap 'Saved'
- Then: the final screen matches the recorded postconditions (see the expected result and its source)
- Expected result sources: observed: the recorded final screen showed: Saved; Unbookmark; and did not show: No saved updates; recorded authentication state: unknown
- Test data: account reference None (approved: None); typed values are synthetic markers or references
- Cleanup (observed): perform the recorded undo sequence, then compare with the recorded final condition: nia-undo-bookmark (run me-20261116T022519-cee087bc, acti
- Needs: navigation, type_input, account_use, persistent_change; authorization: the owner's authorization for the application, the device and the run (as for any executio; an approved test account and its scoped account policy: credentials are supplied by enviro
- Priority P3 (factors: path_performed); evidence confidence medium; execution risk high
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified
- Execution: not authorized (approval would not authorize it); also covered by Q1-3e4797ede3d058a7, Q1-49cdadd4c1e07df8, Q1-9514e5e5d799608d

## Q4: permission-dependent behaviour (recorded permission states and dialogs; future authorization required)
(36 cases)

### Q4-022721482c08d09d [planned] com.wdiodemoapp: the platform records READ_MEDIA_VIDEO as one of 1 state/decision combination(s) over time
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 7
- Given: com.wdiodemoapp on emulator-5554
- When: read the platform permission state
- Then: the platform reports one of the recorded combinations: not_granted_or_unreported/not_listed_as_granted
- Expected result sources: observed: recorded combinations: not_granted_or_unreported/not_listed_as_granted
- Test data: no test data
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: permission_change; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's per-operation authorization for permission changes and dialog answers on this 
- Priority P2 (factors: path_performed, permission_dependent); evidence confidence medium; execution risk medium
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q4-0b27a5f7afc4d1dd [candidate] Candidate: behaviour of com.wdiodemoapp features that need READ_MEDIA_IMAGES when it is denied and when it is granted
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 7
- Given: com.wdiodemoapp on emulator-5554; READ_MEDIA_IMAGES set to denied (then granted)
- When: use the features that need this permission
- Then: the expected behaviour is unknown: the application's behaviour with this permission denied or granted was not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: no test data
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: permission_change, navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's per-operation authorization for permission changes and dialog answers on this 
- Priority P2 (factors: candidate_untested, permission_dependent); evidence confidence low; execution risk medium
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q4-0d1b2e6633ff8270 [candidate] Candidate: behaviour of com.wdiodemoapp features that need CAMERA when it is denied and when it is granted
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 10
- Given: com.wdiodemoapp on emulator-5554; CAMERA set to denied (then granted)
- When: use the features that need this permission
- Then: the expected behaviour is unknown: the application's behaviour with this permission denied or granted was not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: no test data
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: permission_change, navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's per-operation authorization for permission changes and dialog answers on this 
- Priority P2 (factors: candidate_untested, permission_dependent); evidence confidence low; execution risk medium
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q4-126c3a7c0bcbee4c [candidate] Candidate: behaviour of com.wdiodemoapp features that need READ_MEDIA_AUDIO when it is denied and when it is granted
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 7
- Given: com.wdiodemoapp on emulator-5554; READ_MEDIA_AUDIO set to denied (then granted)
- When: use the features that need this permission
- Then: the expected behaviour is unknown: the application's behaviour with this permission denied or granted was not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: no test data
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: permission_change, navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's per-operation authorization for permission changes and dialog answers on this 
- Priority P2 (factors: candidate_untested, permission_dependent); evidence confidence low; execution risk medium
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q4-132d0e5d1547853d [planned] When com.google.samples.apps.nowinandroid.demo.debug requests , a permission dialog appears with the recorded choices
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5556; occurrences 4
- Given: com.google.samples.apps.nowinandroid.demo.debug on emulator-5556; the permission  is in the state recorded before the dialog
- When: cause the application to request 
- Then: a permission dialog is shown (recorded choices: allow, deny)
- Expected result sources: observed: a dialog of category notifications with choices allow, deny was visible in the recorded inspection
- Test data: no test data
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: permission_change, navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's per-operation authorization for permission changes and dialog answers on this 
- Priority P2 (factors: path_performed, permission_dependent); evidence confidence medium; execution risk medium
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q4-1709016b9aa7d76a [planned] com.wdiodemoapp: the platform records READ_MEDIA_IMAGES as one of 1 state/decision combination(s) over time
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 7
- Given: com.wdiodemoapp on emulator-5554
- When: read the platform permission state
- Then: the platform reports one of the recorded combinations: not_granted_or_unreported/not_listed_as_granted
- Expected result sources: observed: recorded combinations: not_granted_or_unreported/not_listed_as_granted
- Test data: no test data
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: permission_change; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's per-operation authorization for permission changes and dialog answers on this 
- Priority P2 (factors: path_performed, permission_dependent); evidence confidence medium; execution risk medium
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q4-243c0db21e3bbbad [planned] com.wdiodemoapp: the platform records READ_EXTERNAL_STORAGE as one of 1 state/decision combination(s) over time
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 7
- Given: com.wdiodemoapp on emulator-5554
- When: read the platform permission state
- Then: the platform reports one of the recorded combinations: granted/granted_without_recorded_user_decision
- Expected result sources: observed: recorded combinations: granted/granted_without_recorded_user_decision
- Test data: no test data
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: permission_change; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's per-operation authorization for permission changes and dialog answers on this 
- Priority P2 (factors: path_performed, permission_dependent); evidence confidence medium; execution risk medium
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q4-292811be78254261 [candidate] Candidate: behaviour of com.wdiodemoapp features that need READ_MEDIA_VISUAL_USER_SELECTED when it is denied and when it is granted
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 7
- Given: com.wdiodemoapp on emulator-5554; READ_MEDIA_VISUAL_USER_SELECTED set to denied (then granted)
- When: use the features that need this permission
- Then: the expected behaviour is unknown: the application's behaviour with this permission denied or granted was not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: no test data
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: permission_change, navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's per-operation authorization for permission changes and dialog answers on this 
- Priority P2 (factors: candidate_untested, permission_dependent); evidence confidence low; execution risk medium
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q4-2d51988f90fafc94 [planned] Answer the CAMERA dialog 'allow': recorded platform state afterwards
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 10
- Given: the dialog for CAMERA is visible; recorded state before: {"appop_mode": "ignore", "decision": "denied_by_user", "flags": ["USER_SET", "USER_SENSITIVE_WHEN_GRANTED", "USER_SENSIT
- When: choose 'allow' in the dialog
- Then: the platform records state/decision {"appop_mode": null, "decision": "granted_without_recorded_user_decision", "flags": ["USER_SENSITIVE_WHEN_GRANTED", "USER_SENSITIVE_WHEN_DEN
- Expected result sources: observed: after 'allow' the platform recorded {"appop_mode": null, "decision": "granted_without_recorded_user_decision", "flags": ["USER_SENSITIVE_WHE
- Test data: no test data
- Cleanup (inferred): restore CAMERA to the recorded earlier state {"appop_mode": "ignore", "decision": "denied_by_user", "flags": ["USER_SET", "USER_SENSITIVE_WH
- Needs: permission_change, prompt_answer; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's per-operation authorization for permission changes and dialog answers on this 
- Priority P2 (factors: path_performed, permission_dependent); evidence confidence medium; execution risk medium
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q4-34cac204554b9fc3 [candidate] Candidate: behaviour of com.wdiodemoapp features that need WRITE_EXTERNAL_STORAGE when it is denied and when it is granted
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 7
- Given: com.wdiodemoapp on emulator-5554; WRITE_EXTERNAL_STORAGE set to denied (then granted)
- When: use the features that need this permission
- Then: the expected behaviour is unknown: the application's behaviour with this permission denied or granted was not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: no test data
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: permission_change, navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's per-operation authorization for permission changes and dialog answers on this 
- Priority P2 (factors: candidate_untested, permission_dependent); evidence confidence low; execution risk medium
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q4-3797d25b8f341858 [planned] Answer the POST_NOTIFICATIONS dialog 'allow': recorded platform state afterwards
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5556; occurrences 7
- Given: the dialog for POST_NOTIFICATIONS is visible; recorded state before: {"appop_mode": "ignore", "decision": "not_granted_no_decision_recorded", "flags": ["USER_SENSITIVE_WHEN_GRANTED", "USER_
- When: choose 'allow' in the dialog
- Then: the platform records state/decision {"appop_mode": null, "decision": "granted_by_user", "flags": ["USER_SET", "USER_SENSITIVE_WHEN_GRANTED", "USER_SENSITIVE_WHEN_DENIED"], "sta
- Expected result sources: observed: after 'allow' the platform recorded {"appop_mode": null, "decision": "granted_by_user", "flags": ["USER_SET", "USER_SENSITIVE_WHEN_GRANTED",
- Test data: no test data
- Cleanup (inferred): restore POST_NOTIFICATIONS to the recorded earlier state {"appop_mode": "ignore", "decision": "not_granted_no_decision_recorded", "flags": [
- Needs: permission_change, prompt_answer; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's per-operation authorization for permission changes and dialog answers on this 
- Priority P2 (factors: path_performed, permission_dependent); evidence confidence medium; execution risk medium
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q4-3ed7cc4bea8cd8d1 [planned] com.wdiodemoapp: the platform records READ_MEDIA_VISUAL_USER_SELECTED as one of 1 state/decision combination(s) over time
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 7
- Given: com.wdiodemoapp on emulator-5554
- When: read the platform permission state
- Then: the platform reports one of the recorded combinations: not_granted_or_unreported/not_listed_as_granted
- Expected result sources: observed: recorded combinations: not_granted_or_unreported/not_listed_as_granted
- Test data: no test data
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: permission_change; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's per-operation authorization for permission changes and dialog answers on this 
- Priority P2 (factors: path_performed, permission_dependent); evidence confidence medium; execution risk medium
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q4-3f9324ba46846979 [planned] com.wdiodemoapp: the platform records ACCESS_COARSE_LOCATION as one of 1 state/decision combination(s) over time
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 7
- Given: com.wdiodemoapp on emulator-5554
- When: read the platform permission state
- Then: the platform reports one of the recorded combinations: granted/granted_without_recorded_user_decision
- Expected result sources: observed: recorded combinations: granted/granted_without_recorded_user_decision
- Test data: no test data
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: permission_change; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's per-operation authorization for permission changes and dialog answers on this 
- Priority P2 (factors: path_performed, permission_dependent); evidence confidence medium; execution risk medium
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q4-406f462254179002 [planned] When com.wdiodemoapp requests , a permission dialog appears with the recorded choices
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 3
- Given: com.wdiodemoapp on emulator-5554; the permission  is in the state recorded before the dialog
- When: cause the application to request 
- Then: a permission dialog is shown (recorded choices: allow, deny)
- Expected result sources: observed: a dialog of category camera with choices allow, deny was visible in the recorded inspection
- Test data: no test data
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: permission_change, navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's per-operation authorization for permission changes and dialog answers on this 
- Priority P2 (factors: path_performed, permission_dependent); evidence confidence medium; execution risk medium
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q4-4119de6d26138b84 [candidate] Candidate: behaviour of com.wdiodemoapp features that need ACCESS_COARSE_LOCATION when it is denied and when it is granted
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 7
- Given: com.wdiodemoapp on emulator-5554; ACCESS_COARSE_LOCATION set to denied (then granted)
- When: use the features that need this permission
- Then: the expected behaviour is unknown: the application's behaviour with this permission denied or granted was not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: no test data
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: permission_change, navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's per-operation authorization for permission changes and dialog answers on this 
- Priority P2 (factors: candidate_untested, permission_dependent); evidence confidence low; execution risk medium
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q4-584e3996a121aa1e [planned] com.wdiodemoapp: the platform records ACCESS_MEDIA_LOCATION as one of 1 state/decision combination(s) over time
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 7
- Given: com.wdiodemoapp on emulator-5554
- When: read the platform permission state
- Then: the platform reports one of the recorded combinations: granted/granted_without_recorded_user_decision
- Expected result sources: observed: recorded combinations: granted/granted_without_recorded_user_decision
- Test data: no test data
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: permission_change; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's per-operation authorization for permission changes and dialog answers on this 
- Priority P2 (factors: path_performed, permission_dependent); evidence confidence medium; execution risk medium
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q4-5e8dc91ce5ef085c [planned] When com.google.samples.apps.nowinandroid.demo.debug requests , a permission dialog appears with the recorded choices
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5556; occurrences 4
- Given: com.google.samples.apps.nowinandroid.demo.debug on emulator-5556; the permission  is in the state recorded before the dialog
- When: cause the application to request 
- Then: a permission dialog is shown (recorded choices: allow, deny)
- Expected result sources: observed: a dialog of category notifications with choices allow, deny was visible in the recorded inspection
- Test data: no test data
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: permission_change, navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's per-operation authorization for permission changes and dialog answers on this 
- Priority P2 (factors: path_performed, permission_dependent); evidence confidence medium; execution risk medium
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q4-6269783d85f3b6ba [planned] Answer the POST_NOTIFICATIONS dialog 'deny': recorded platform state afterwards
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5556; occurrences 7
- Given: the dialog for POST_NOTIFICATIONS is visible; recorded state before: {"appop_mode": "ignore", "decision": "not_granted_no_decision_recorded", "flags": ["USER_SENSITIVE_WHEN_GRANTED", "USER_
- When: choose 'deny' in the dialog
- Then: the platform records state/decision {"appop_mode": "ignore", "decision": "denied_by_user", "flags": ["USER_SET", "USER_SENSITIVE_WHEN_GRANTED", "USER_SENSITIVE_WHEN_DENIED"], "
- Expected result sources: observed: after 'deny' the platform recorded {"appop_mode": "ignore", "decision": "denied_by_user", "flags": ["USER_SET", "USER_SENSITIVE_WHEN_GRANTED
- Test data: no test data
- Cleanup (inferred): restore POST_NOTIFICATIONS to the recorded earlier state {"appop_mode": "ignore", "decision": "not_granted_no_decision_recorded", "flags": [
- Needs: permission_change, prompt_answer; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's per-operation authorization for permission changes and dialog answers on this 
- Priority P2 (factors: path_performed, permission_dependent); evidence confidence medium; execution risk medium
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: identity or attribution is qualified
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
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q4-69a9d6e2c0c7b7a9 [planned] com.wdiodemoapp: the platform records ACCESS_FINE_LOCATION as one of 1 state/decision combination(s) over time
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 7
- Given: com.wdiodemoapp on emulator-5554
- When: read the platform permission state
- Then: the platform reports one of the recorded combinations: granted/granted_without_recorded_user_decision
- Expected result sources: observed: recorded combinations: granted/granted_without_recorded_user_decision
- Test data: no test data
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: permission_change; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's per-operation authorization for permission changes and dialog answers on this 
- Priority P2 (factors: path_performed, permission_dependent); evidence confidence medium; execution risk medium
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q4-6a5f0e7db3566ff8 [candidate] Candidate: behaviour of com.wdiodemoapp features that need READ_EXTERNAL_STORAGE when it is denied and when it is granted
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 7
- Given: com.wdiodemoapp on emulator-5554; READ_EXTERNAL_STORAGE set to denied (then granted)
- When: use the features that need this permission
- Then: the expected behaviour is unknown: the application's behaviour with this permission denied or granted was not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: no test data
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: permission_change, navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's per-operation authorization for permission changes and dialog answers on this 
- Priority P2 (factors: candidate_untested, permission_dependent); evidence confidence low; execution risk medium
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q4-7334a12484131699 [candidate] Candidate: behaviour of com.wdiodemoapp features that need ACCESS_MEDIA_LOCATION when it is denied and when it is granted
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 7
- Given: com.wdiodemoapp on emulator-5554; ACCESS_MEDIA_LOCATION set to denied (then granted)
- When: use the features that need this permission
- Then: the expected behaviour is unknown: the application's behaviour with this permission denied or granted was not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: no test data
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: permission_change, navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's per-operation authorization for permission changes and dialog answers on this 
- Priority P2 (factors: candidate_untested, permission_dependent); evidence confidence low; execution risk medium
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q4-884ce9582320f8b5 [planned] Answer the CAMERA dialog 'deny': recorded platform state afterwards
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 10
- Given: the dialog for CAMERA is visible; recorded state before: {"appop_mode": null, "decision": "not_granted_no_decision_recorded", "flags": ["USER_SENSITIVE_WHEN_GRANTED", "USER_SENS
- When: choose 'deny' in the dialog
- Then: the platform records state/decision {"appop_mode": "ignore", "decision": "denied_by_user", "flags": ["USER_SET", "USER_SENSITIVE_WHEN_GRANTED", "USER_SENSITIVE_WHEN_DENIED"], "
- Expected result sources: observed: after 'deny' the platform recorded {"appop_mode": "ignore", "decision": "denied_by_user", "flags": ["USER_SET", "USER_SENSITIVE_WHEN_GRANTED
- Test data: no test data
- Cleanup (inferred): restore CAMERA to the recorded earlier state {"appop_mode": null, "decision": "not_granted_no_decision_recorded", "flags": ["USER_SENSITIVE_
- Needs: permission_change, prompt_answer; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's per-operation authorization for permission changes and dialog answers on this 
- Priority P2 (factors: path_performed, permission_dependent); evidence confidence medium; execution risk medium
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q4-8f2e89c70e3cf39e [planned] com.wdiodemoapp: the platform records CAMERA as one of 2 state/decision combination(s) over time
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 10
- Given: com.wdiodemoapp on emulator-5554
- When: read the platform permission state
- Then: the platform reports one of the recorded combinations: denied/not_granted_no_decision_recorded, granted/granted_without_recorded_user_decision
- Expected result sources: observed: recorded combinations: denied/not_granted_no_decision_recorded, granted/granted_without_recorded_user_decision
- Test data: no test data
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: permission_change; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's per-operation authorization for permission changes and dialog answers on this 
- Priority P2 (factors: path_performed, permission_dependent); evidence confidence medium; execution risk medium
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q4-9d1775483c78bb53 [candidate] Candidate: behaviour of com.wdiodemoapp features that need READ_MEDIA_VIDEO when it is denied and when it is granted
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 7
- Given: com.wdiodemoapp on emulator-5554; READ_MEDIA_VIDEO set to denied (then granted)
- When: use the features that need this permission
- Then: the expected behaviour is unknown: the application's behaviour with this permission denied or granted was not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: no test data
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: permission_change, navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's per-operation authorization for permission changes and dialog answers on this 
- Priority P2 (factors: candidate_untested, permission_dependent); evidence confidence low; execution risk medium
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q4-9e582cc81b4886d9 [planned] When com.wdiodemoapp requests , a permission dialog appears with the recorded choices
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 3
- Given: com.wdiodemoapp on emulator-5554; the permission  is in the state recorded before the dialog
- When: cause the application to request 
- Then: a permission dialog is shown (recorded choices: allow, deny, deny-dont-ask)
- Expected result sources: observed: a dialog of category camera with choices allow, deny, deny-dont-ask was visible in the recorded inspection
- Test data: no test data
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: permission_change, navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's per-operation authorization for permission changes and dialog answers on this 
- Priority P2 (factors: path_performed, permission_dependent); evidence confidence medium; execution risk medium
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q4-b1246ed9c7983ce8 [planned] com.wdiodemoapp: the platform records READ_MEDIA_AUDIO as one of 1 state/decision combination(s) over time
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 7
- Given: com.wdiodemoapp on emulator-5554
- When: read the platform permission state
- Then: the platform reports one of the recorded combinations: not_granted_or_unreported/not_listed_as_granted
- Expected result sources: observed: recorded combinations: not_granted_or_unreported/not_listed_as_granted
- Test data: no test data
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: permission_change; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's per-operation authorization for permission changes and dialog answers on this 
- Priority P2 (factors: path_performed, permission_dependent); evidence confidence medium; execution risk medium
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q4-bf2ad262659419a3 [planned] com.wdiodemoapp: the platform records WRITE_EXTERNAL_STORAGE as one of 1 state/decision combination(s) over time
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 7
- Given: com.wdiodemoapp on emulator-5554
- When: read the platform permission state
- Then: the platform reports one of the recorded combinations: granted/granted_without_recorded_user_decision
- Expected result sources: observed: recorded combinations: granted/granted_without_recorded_user_decision
- Test data: no test data
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: permission_change; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's per-operation authorization for permission changes and dialog answers on this 
- Priority P2 (factors: path_performed, permission_dependent); evidence confidence medium; execution risk medium
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q4-c117c9bd0556a764 [candidate] Candidate: behaviour of com.wdiodemoapp features that need RECORD_AUDIO when it is denied and when it is granted
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 7
- Given: com.wdiodemoapp on emulator-5554; RECORD_AUDIO set to denied (then granted)
- When: use the features that need this permission
- Then: the expected behaviour is unknown: the application's behaviour with this permission denied or granted was not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: no test data
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: permission_change, navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's per-operation authorization for permission changes and dialog answers on this 
- Priority P2 (factors: candidate_untested, permission_dependent); evidence confidence low; execution risk medium
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q4-c57b72f459117212 [candidate] Candidate: behaviour of com.google.samples.apps.nowinandroid.demo.debug features that need  when it is denied and when it is granted
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5556; occurrences 4
- Given: com.google.samples.apps.nowinandroid.demo.debug on emulator-5556;  set to denied (then granted)
- When: use the features that need this permission
- Then: the expected behaviour is unknown: the application's behaviour with this permission denied or granted was not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: no test data
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: permission_change, navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's per-operation authorization for permission changes and dialog answers on this 
- Priority P2 (factors: candidate_untested, permission_dependent); evidence confidence low; execution risk medium
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q4-cc6bacd3d9e89230 [planned] com.google.samples.apps.nowinandroid.demo.debug: the platform records POST_NOTIFICATIONS as one of 2 state/decision combination(s) over time
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5556; occurrences 7
- Given: com.google.samples.apps.nowinandroid.demo.debug on emulator-5556
- When: read the platform permission state
- Then: the platform reports one of the recorded combinations: denied/denied_by_user, denied/not_granted_no_decision_recorded
- Expected result sources: observed: recorded combinations: denied/denied_by_user, denied/not_granted_no_decision_recorded
- Test data: no test data
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: permission_change; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's per-operation authorization for permission changes and dialog answers on this 
- Priority P2 (factors: path_performed, permission_dependent); evidence confidence medium; execution risk medium
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q4-dbc61fb029fa43ad [planned] Change POST_NOTIFICATIONS (revoke) with the permission command: recorded platform state afterwards
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5556; occurrences 7
- Given: com.google.samples.apps.nowinandroid.demo.debug on emulator-5556; recorded state before: {"appop_mode": null, "decision": "granted_by_user", "flags": ["USER_SET", "USER_SENSITIVE_WHEN_GRANTED", "USER_SENSITIVE
- When: revoke POST_NOTIFICATIONS through the platform permission command
- Then: the platform records state/decision {"appop_mode": "ignore", "decision": "denied_by_user", "flags": ["USER_SET", "USER_SENSITIVE_WHEN_GRANTED", "USER_SENSITIVE_WHEN_DENIED"], "
- Expected result sources: observed: after the change the platform recorded {"appop_mode": "ignore", "decision": "denied_by_user", "flags": ["USER_SET", "USER_SENSITIVE_WHEN_GRA
- Test data: no test data
- Cleanup (inferred): restore POST_NOTIFICATIONS to the recorded earlier state {"appop_mode": null, "decision": "granted_by_user", "flags": ["USER_SET", "USER_SEN
- Needs: permission_change; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's per-operation authorization for permission changes and dialog answers on this 
- Priority P2 (factors: path_performed, permission_dependent); evidence confidence medium; execution risk medium
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q4-dfb372a4a18aa824 [planned] Change CAMERA (revoke) with the permission command: recorded platform state afterwards
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 10
- Given: com.wdiodemoapp on emulator-5554; recorded state before: {"appop_mode": null, "decision": "granted_without_recorded_user_decision", "flags": ["USER_SENSITIVE_WHEN_GRANTED", "USE
- When: revoke CAMERA through the platform permission command
- Then: the platform records state/decision {"appop_mode": null, "decision": "not_granted_no_decision_recorded", "flags": ["USER_SENSITIVE_WHEN_GRANTED", "USER_SENSITIVE_WHEN_DENIED"],
- Expected result sources: observed: after the change the platform recorded {"appop_mode": null, "decision": "not_granted_no_decision_recorded", "flags": ["USER_SENSITIVE_WHEN_G
- Test data: no test data
- Cleanup (inferred): restore CAMERA to the recorded earlier state {"appop_mode": null, "decision": "granted_without_recorded_user_decision", "flags": ["USER_SENS
- Needs: permission_change; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's per-operation authorization for permission changes and dialog answers on this 
- Priority P2 (factors: path_performed, permission_dependent); evidence confidence medium; execution risk medium
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q4-f6ae36164e583a40 [candidate] Candidate: behaviour of com.google.samples.apps.nowinandroid.demo.debug features that need POST_NOTIFICATIONS when it is denied and when it is granted
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5556; occurrences 7
- Given: com.google.samples.apps.nowinandroid.demo.debug on emulator-5556; POST_NOTIFICATIONS set to denied (then granted)
- When: use the features that need this permission
- Then: the expected behaviour is unknown: the application's behaviour with this permission denied or granted was not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: no test data
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: permission_change, navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's per-operation authorization for permission changes and dialog answers on this 
- Priority P2 (factors: candidate_untested, permission_dependent); evidence confidence low; execution risk medium
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q4-fccfd7bbccf6a3f6 [planned] com.wdiodemoapp: the platform records RECORD_AUDIO as one of 1 state/decision combination(s) over time
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 7
- Given: com.wdiodemoapp on emulator-5554
- When: read the platform permission state
- Then: the platform reports one of the recorded combinations: granted/granted_without_recorded_user_decision
- Expected result sources: observed: recorded combinations: granted/granted_without_recorded_user_decision
- Test data: no test data
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: permission_change; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's per-operation authorization for permission changes and dialog answers on this 
- Priority P2 (factors: path_performed, permission_dependent); evidence confidence medium; execution risk medium
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

### Q4-feafa1bd8acc6654 [candidate] Candidate: behaviour of com.wdiodemoapp features that need ACCESS_FINE_LOCATION when it is denied and when it is granted
- scope: package com.wdiodemoapp; device emulator-5554; occurrences 7
- Given: com.wdiodemoapp on emulator-5554; ACCESS_FINE_LOCATION set to denied (then granted)
- When: use the features that need this permission
- Then: the expected behaviour is unknown: the application's behaviour with this permission denied or granted was not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: no test data
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: permission_change, navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's per-operation authorization for permission changes and dialog answers on this 
- Priority P2 (factors: candidate_untested, permission_dependent); evidence confidence low; execution risk medium
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it)

## Q5: error, empty and network-failure (wording signals; recorded error responses; network-failure candidates)
(7 cases)

### Q5-3c0b1cfc4b957cd2 [candidate] Candidate: behaviour of the application when GET firebase-settings.crashlytics.com/spi/v2/platforms/android/gmp/Your:App:Id/settings returns an error status
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5556; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug performs a request to GET https://firebase-settings.crashlytics.com/spi/v2/platforms/android/gmp/Your:App:Id/settings
- When: the server answers with status 400
- Then: the expected application behaviour is unknown: only the response was recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: no test data
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: network_manipulation; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's authorization to control or intercept the application's network path
- Priority P2 (factors: candidate_untested, error_or_empty_signal, network_dependent); evidence confidence low; execution risk medium
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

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
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q5-6c1802b91146a6dd [candidate] Candidate: behaviour of the application when POST firebaseinstallations.googleapis.com/v1/projects/abc/installations returns an error status
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5556; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug performs a request to POST https://firebaseinstallations.googleapis.com/v1/projects/abc/installations
- When: the server answers with status 400
- Then: the expected application behaviour is unknown: only the response was recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: no test data
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: network_manipulation; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's authorization to control or intercept the application's network path
- Priority P2 (factors: candidate_untested, error_or_empty_signal, network_dependent); evidence confidence low; execution risk medium
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown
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
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown; identity or attribution is qualified
- Execution: not authorized (approval would not authorize it); also covered by Q1-9a59a43850062447

### Q5-9ecaa3b695967440 [candidate] Candidate: behaviour of the application when POST firebaseinstallations.googleapis.com/v1/projects/abc/installations returns an error status
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5556; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug performs a request to POST https://firebaseinstallations.googleapis.com/v1/projects/abc/installations
- When: the server answers with status 400
- Then: the expected application behaviour is unknown: only the response was recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: no test data
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: network_manipulation; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's authorization to control or intercept the application's network path
- Priority P2 (factors: candidate_untested, error_or_empty_signal, network_dependent); evidence confidence low; execution risk medium
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q5-a9fb75a765eca247 [candidate] Candidate: behaviour of the application when GET firebase-settings.crashlytics.com/spi/v2/platforms/android/gmp/Your:App:Id/settings returns an error status
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5556; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug performs a request to GET https://firebase-settings.crashlytics.com/spi/v2/platforms/android/gmp/Your:App:Id/settings
- When: the server answers with status 400
- Then: the expected application behaviour is unknown: only the response was recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: no test data
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: network_manipulation; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's authorization to control or intercept the application's network path
- Priority P2 (factors: candidate_untested, error_or_empty_signal, network_dependent); evidence confidence low; execution risk medium
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q5-dbf8ee9fc6717904 [candidate] Candidate: start com.google.samples.apps.nowinandroid.demo.debug with no network connectivity
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device None; occurrences 5
- Given: com.google.samples.apps.nowinandroid.demo.debug is installed; the network path is unavailable
- When: launch the application and use its first screens
- Then: the expected behaviour is unknown: the application was observed making network exchanges, but its behaviour without a network was not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: no test data
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: network_manipulation, navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio; the owner's authorization to remove or block network connectivity for the application
- Priority P3 (factors: candidate_untested, network_dependent); evidence confidence low; execution risk medium
- Review: expectation review required; review blockers: no specification-supplied expectation (observed and inferred expectations are not specification-backed); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

## Coverage gaps and unsupported areas (nothing here means covered)
- **QG:003b3ef68c94b62d** (unexplored areas) run me-20261104T071039-2f902613: result partial_unresolved_or_blocked; 2 unresolved scroll regions, 1 blocked frontiers, 24 pending frontier actions: parts of the application were not explored and no case describes their behaviour; to resolve: a further authorized exploration
- **QG:08e0c75ecb330f8c** (unexplored areas) run me-20261124T013704-ab7d7d6f: result incomplete_stopped; 3 unresolved scroll regions, 0 blocked frontiers, 11 pending frontier actions: parts of the application were not explored and no case describes their behaviour; to resolve: a further authorized exploration
- **QG:1817cead1e7b67b0** (permission dialog absent at inspection) 1 inspection(s) of com.wdiodemoapp on emulator-5554 saw no permission dialog: no case was planned from them (a dialog absent at one inspection does not show that none ever appears); to resolve: an authorized run that triggers the permission request
- **QG:1934b6c92189e227** (unsealed input) input static-compare:runs/dev/phase11-static-20261124/15-comparisons-final/nia/comparison.json is unsealed: cases resting on it say so; its current digest does not verify it; to resolve: an integrity record created when the input was written
- **QG:1b05fe9fd4b25aaa** (forms not exercised) the editable field EditText '(unlabelled)' of com.google.samples.apps.nowinandroid.demo.debug was never typed into in the recorded evidence: validation behaviour is unobserved; to resolve: an authorized run that exercises the field
- **QG:1d7483e77c8cd35e** (build identity) a run's build is not established (run_build_chain): no installation-marker chain: no later identity record on this device; to resolve: an identity record with the apk hash before the run and a later record of the same installation marker (or the build identity recorded in the run itself)
- **QG:315e19dc765b7661** (authentication and session) no workflow evidence was supplied for me.fixture.netlab: authentication and session cases were not planned; to resolve: recorded workflows across the application's login and gated screens
- **QG:5c9dfa8e2bdab617** (unsealed input) input static-compare:runs/dev/phase11-static-20261124/15-comparisons-final/netlab/comparison.json is unsealed: cases resting on it say so; its current digest does not verify it; to resolve: an integrity record created when the input was written
- **QG:83c03a22004cefce** (permission dialog absent at inspection) 2 inspection(s) of com.google.samples.apps.nowinandroid.demo.debug on emulator-5556 saw no permission dialog: no case was planned from them (a dialog absent at one inspection does not show that none ever appears); to resolve: an authorized run that triggers the permission request
- **QG:86c0db7a4bfaafcc** (unexplored areas) run me-20261123T022618-af278573: result incomplete_stopped; 0 unresolved scroll regions, 0 blocked frontiers, 8 pending frontier actions: parts of the application were not explored and no case describes their behaviour; to resolve: a further authorized exploration
- **QG:8c3c8462de073ba6** (unexplored areas) run me-20261123T041507-1639c46c: result incomplete_stopped; 3 unresolved scroll regions, 0 blocked frontiers, 13 pending frontier actions: parts of the application were not explored and no case describes their behaviour; to resolve: a further authorized exploration
- **QG:8c83b1f4cde988f1** (forms not exercised) the editable field EditText '(unlabelled)' of com.google.samples.apps.nowinandroid.demo.debug was never typed into in the recorded evidence: validation behaviour is unobserved; to resolve: an authorized run that exercises the field
- **QG:8d7208600f41df5d** (excluded actions) 106 offered actions of com.google.samples.apps.nowinandroid.demo.debug on emulator-5556 were skipped (excluded by policy or safety, or unsupported); they are not planned as cases; to resolve: a policy that permits them, or an owner decision
- **QG:8e1089c5f59c52cc** (unsealed input) input workflow:runs/dev/phase8-validation-20261113/live/workflows/nia-follow-bookmark-saved/workflow.json is unsealed: cases resting on it say so; its current digest does not verify it; to resolve: an integrity record created when the input was written
- **QG:93a4f5cba849b8bd** (excluded actions) 3 offered actions of me.fixture.netlab on emulator-5556 were skipped (excluded by policy or safety, or unsupported); they are not planned as cases; to resolve: a policy that permits them, or an owner decision
- **QG:af3a101abfedc0ec** (unexplored areas) run me-20261116T022257-94379497: result partial_unresolved_or_blocked; 2 unresolved scroll regions, 0 blocked frontiers, 7 pending frontier actions: parts of the application were not explored and no case describes their behaviour; to resolve: a further authorized exploration
- **QG:b145855e6fd2a078** (unsealed input) input storage-diff:runs/dev/phase10-storage-20261124/05-follow-unfollow-B/analysis/diff-follow-window/storage-diff.json is unsealed: cases resting on it say so; its current digest does not verify it; to resolve: an integrity record created when the input was written
- **QG:b96c74051763de3a** (forms not exercised) the editable field EditText '(unlabelled)' of me.fixture.netlab was never typed into in the recorded evidence: validation behaviour is unobserved; to resolve: an authorized run that exercises the field
- **QG:c4d99a7a7d667461** (unexplored areas) run me-20261120T053337-b478cdf0: result incomplete_stopped; 3 unresolved scroll regions, 0 blocked frontiers, 13 pending frontier actions: parts of the application were not explored and no case describes their behaviour; to resolve: a further authorized exploration
- **QG:e37e94f44aca7d01** (build identity) a run's build is not established (run_build): no build identity record exists for this run's device and package; the run's build is unresolved; to resolve: a build identity record for the run
- **QG:eb9371296cfa9886** (excluded actions) 34 offered actions of com.google.samples.apps.nowinandroid.demo.debug on emulator-5554 were skipped (excluded by policy or safety, or unsupported); they are not planned as cases; to resolve: a policy that permits them, or an owner decision
- **QG:f6ca36705268cbf2** (forms not exercised) the editable field EditText '(unlabelled)' of com.google.samples.apps.nowinandroid.demo.debug was never typed into in the recorded evidence: validation behaviour is unobserved; to resolve: an authorized run that exercises the field

## Tracing
`me.py qa trace --qa DIR --root ROOT --id ID` re-resolves a case's evidence and shows its expectation sources, qualifications and blockers.

