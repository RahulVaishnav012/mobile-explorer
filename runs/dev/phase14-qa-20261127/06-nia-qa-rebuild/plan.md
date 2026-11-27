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
- cases: 96 (executed: 0; covered by execution: 0)
- by status: {"candidate": 80, "planned": 16}
- by expectation source: {"observed": 16, "unknown": 80}
- expectation review required: 96; cleanup unknown: 96
- priority tiers: {"P1": 3, "P2": 80, "P3": 13}; evidence confidence: {"high": 5, "low": 80, "medium": 11}; execution risk: {"high": 2, "low": 87, "medium": 7}
- coverage gaps: 23; occurrences reconciled into existing cases: 21

## Q1: testable screens and transitions (recorded transitions; untested candidate actions)
(64 cases)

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
- Review: expectation review required; blockers: cleanup is unknown; expectation has not been confirmed by a specification

### Q1-035bff7cfd20511b [planned] From the MainActivity screen, tap 'NOT FOLLOWING' (View): recorded outcome no_change
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5554; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family 65e0780d) as recorded in state S0001 of run me-20261116T022257-94379497; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'NOT FOLLOWING' (View)
- Then: the recorded outcome was 'no_change', with no new screen recorded
- Expected result sources: observed: recorded outcome 'no_change' with no new screen
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P1 (factors: auth_or_session, linked_concern_hypothesis, path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; blockers: cleanup is unknown; identity or attribution is qualified; expectation has not been confirmed by a specification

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
- Review: expectation review required; blockers: cleanup is unknown; expectation has not been confirmed by a specification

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
- Review: expectation review required; blockers: cleanup is unknown; expectation has not been confirmed by a specification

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
- Review: expectation review required; blockers: cleanup is unknown; expectation has not been confirmed by a specification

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
- Review: expectation review required; blockers: cleanup is unknown; expectation has not been confirmed by a specification

### Q1-172a393d5cd9418c [planned] From the MainActivity screen, tap 'Saved' (View): recorded outcome new_state
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5554; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family 65e0780d) as recorded in state S0001 of run me-20261116T022257-94379497; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Saved' (View)
- Then: the recorded outcome was 'new_state', and the application then showed the MainActivity screen (screen family a8c19db6)
- Expected result sources: observed: recorded outcome 'new_state' leading to screen family a8c19db6
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P1 (factors: auth_or_session, linked_concern_hypothesis, path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; blockers: cleanup is unknown; identity or attribution is qualified; expectation has not been confirmed by a specification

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
- Review: expectation review required; blockers: cleanup is unknown; expectation has not been confirmed by a specification

### Q1-1a7b3ae779c061e6 [planned] From the MainActivity screen, tap 'GET item' (Button): recorded outcome no_change
- scope: package me.fixture.netlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.netlab is on the MainActivity screen (screen family e0ad6d29) as recorded in state S0001 of run me-20261123T022618-af278573; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'GET item' (Button)
- Then: the recorded outcome was 'no_change', with no new screen recorded
- Expected result sources: observed: recorded outcome 'no_change' with no new screen
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: network_dependent, path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; blockers: cleanup is unknown; identity or attribution is qualified; expectation has not been confirmed by a specification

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
- Review: expectation review required; blockers: cleanup is unknown; expectation has not been confirmed by a specification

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
- Review: expectation review required; blockers: cleanup is unknown; expectation has not been confirmed by a specification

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
- Review: expectation review required; blockers: cleanup is unknown; expectation has not been confirmed by a specification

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
- Review: expectation review required; blockers: cleanup is unknown; expectation has not been confirmed by a specification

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
- Review: expectation review required; blockers: cleanup is unknown; expectation has not been confirmed by a specification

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
- Review: expectation review required; blockers: cleanup is unknown; expectation has not been confirmed by a specification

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
- Review: expectation review required; blockers: cleanup is unknown; expectation has not been confirmed by a specification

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
- Review: expectation review required; blockers: cleanup is unknown; expectation has not been confirmed by a specification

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
- Review: expectation review required; blockers: cleanup is unknown; expectation has not been confirmed by a specification

### Q1-6bc3eeb3553bc923 [planned] From the MainActivity screen, tap 'Saved' (View): recorded outcome new_state
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5554; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family 850f9d41) as recorded in state S0001 of run me-20261104T071039-2f902613; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Saved' (View)
- Then: the recorded outcome was 'new_state', and the application then showed the MainActivity screen (screen family a5c63795)
- Expected result sources: observed: recorded outcome 'new_state' leading to screen family a5c63795
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: linked_concern_hypothesis, path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; blockers: cleanup is unknown; identity or attribution is qualified; expectation has not been confirmed by a specification

### Q1-7182b0386dca865b [planned] From the MainActivity screen, back 'BACK' (control): recorded outcome new_state
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5554; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family d3d1452f) as recorded in state S0006 of run me-20261104T071039-2f902613; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: back the control 'BACK' (control)
- Then: the recorded outcome was 'new_state', and the application then showed the MainActivity screen (screen family ba10913d)
- Expected result sources: observed: recorded outcome 'new_state' leading to screen family ba10913d
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: linked_concern_hypothesis, path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; blockers: cleanup is unknown; identity or attribution is qualified; expectation has not been confirmed by a specification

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
- Review: expectation review required; blockers: cleanup is unknown; expectation has not been confirmed by a specification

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
- Review: expectation review required; blockers: cleanup is unknown; expectation has not been confirmed by a specification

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
- Review: expectation review required; blockers: cleanup is unknown; expectation has not been confirmed by a specification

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
- Review: expectation review required; blockers: cleanup is unknown; expectation has not been confirmed by a specification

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
- Review: expectation review required; blockers: cleanup is unknown; expectation has not been confirmed by a specification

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
- Review: expectation review required; blockers: cleanup is unknown; expectation has not been confirmed by a specification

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
- Review: expectation review required; blockers: cleanup is unknown; expectation has not been confirmed by a specification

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
- Review: expectation review required; blockers: cleanup is unknown; expectation has not been confirmed by a specification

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
- Review: expectation review required; blockers: cleanup is unknown; expectation has not been confirmed by a specification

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
- Review: expectation review required; blockers: cleanup is unknown; expectation has not been confirmed by a specification

### Q1-950a1024b2c35767 [planned] From the MainActivity screen, tap 'Search' (View): recorded outcome new_state
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5554; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family 1d889322) as recorded in state S0004 of run me-20261104T071039-2f902613; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Search' (View)
- Then: the recorded outcome was 'new_state', and the application then showed the MainActivity screen (screen family 891d9979)
- Expected result sources: observed: recorded outcome 'new_state' leading to screen family 891d9979
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: linked_concern_hypothesis, path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; blockers: cleanup is unknown; identity or attribution is qualified; expectation has not been confirmed by a specification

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
- Review: expectation review required; blockers: cleanup is unknown; expectation has not been confirmed by a specification

### Q1-9e1951e7bc2226d3 [planned] From the MainActivity screen, tap 'NOT FOLLOWING' (View): recorded outcome no_change
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5556; occurrences 2
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family 65e0780d) as recorded in state S0002 of run me-20261124T013704-ab7d7d6f; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'NOT FOLLOWING' (View)
- Then: the recorded outcome was 'no_change', with no new screen recorded
- Expected result sources: observed: recorded outcome 'no_change' with no new screen
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, persistent_change; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: linked_concern_hypothesis, path_performed, storage_change); evidence confidence high; execution risk high
- Review: expectation review required; blockers: cleanup is unknown; expectation has not been confirmed by a specification

### Q1-9f3a07d12cbc4adc [planned] From the MainActivity screen, tap 'Interests' (View): recorded outcome new_state
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5554; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family a5c63795) as recorded in state S0003 of run me-20261104T071039-2f902613; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Interests' (View)
- Then: the recorded outcome was 'new_state', and the application then showed the MainActivity screen (screen family 1d889322)
- Expected result sources: observed: recorded outcome 'new_state' leading to screen family 1d889322
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: linked_concern_hypothesis, path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; blockers: cleanup is unknown; identity or attribution is qualified; expectation has not been confirmed by a specification

### Q1-a2a75ed2888f3ace [planned] From the MainActivity screen, tap 'Compose Follow interest' (View): recorded outcome new_state
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5556; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family 1d889322) as recorded in state S0001 of run me-20261124T013704-ab7d7d6f; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Compose Follow interest' (View)
- Then: the recorded outcome was 'new_state', and the application then showed the MainActivity screen (screen family 65e0780d)
- Expected result sources: observed: recorded outcome 'new_state' leading to screen family 65e0780d
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: linked_concern_hypothesis, path_performed); evidence confidence high; execution risk low
- Review: expectation review required; blockers: cleanup is unknown; expectation has not been confirmed by a specification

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
- Review: expectation review required; blockers: cleanup is unknown; expectation has not been confirmed by a specification

### Q1-a4df9d040bbb98c3 [planned] From the MainActivity screen, tap 'For you' (View): recorded outcome new_state
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5556; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family 1d889322) as recorded in state S0001 of run me-20261124T013704-ab7d7d6f; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'For you' (View)
- Then: the recorded outcome was 'new_state', and the application then showed the MainActivity screen (screen family 850f9d41)
- Expected result sources: observed: recorded outcome 'new_state' leading to screen family 850f9d41
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: linked_concern_hypothesis, path_performed); evidence confidence high; execution risk low
- Review: expectation review required; blockers: cleanup is unknown; expectation has not been confirmed by a specification

### Q1-a744a3fb742e8a9e [planned] From the MainActivity screen, back 'BACK' (control): recorded outcome known_state
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5554; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family 5b1f84bf) as recorded in state S0002 of run me-20261104T071039-2f902613; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: back the control 'BACK' (control)
- Then: the recorded outcome was 'known_state', and the application then showed the MainActivity screen (screen family 850f9d41)
- Expected result sources: observed: recorded outcome 'known_state' leading to screen family 850f9d41
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: linked_concern_hypothesis, path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; blockers: cleanup is unknown; identity or attribution is qualified; expectation has not been confirmed by a specification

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
- Review: expectation review required; blockers: cleanup is unknown; expectation has not been confirmed by a specification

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
- Review: expectation review required; blockers: cleanup is unknown; expectation has not been confirmed by a specification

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
- Review: expectation review required; blockers: cleanup is unknown; expectation has not been confirmed by a specification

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
- Review: expectation review required; blockers: cleanup is unknown; expectation has not been confirmed by a specification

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
- Review: expectation review required; blockers: cleanup is unknown; expectation has not been confirmed by a specification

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
- Review: expectation review required; blockers: cleanup is unknown; expectation has not been confirmed by a specification

### Q1-b04d3c760006730e [planned] From the MainActivity screen, tap 'Bookmark' (View): recorded outcome no_change
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5554; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family 65e0780d) as recorded in state S0001 of run me-20261116T022257-94379497; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Bookmark' (View)
- Then: the recorded outcome was 'no_change', with no new screen recorded
- Expected result sources: observed: recorded outcome 'no_change' with no new screen
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P1 (factors: auth_or_session, linked_concern_hypothesis, path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; blockers: cleanup is unknown; identity or attribution is qualified; expectation has not been confirmed by a specification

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
- Review: expectation review required; blockers: cleanup is unknown; expectation has not been confirmed by a specification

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
- Review: expectation review required; blockers: cleanup is unknown; expectation has not been confirmed by a specification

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
- Review: expectation review required; blockers: cleanup is unknown; expectation has not been confirmed by a specification

### Q1-bd181cb93b7abc09 [planned] From the MainActivity screen, tap 'Interests' (View): recorded outcome new_state
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5556; occurrences 2
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family 850f9d41) as recorded in state S0002 of run me-20261120T053337-b478cdf0; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Interests' (View)
- Then: the recorded outcome was 'new_state', and the application then showed the MainActivity screen (screen family 1d889322)
- Expected result sources: observed: recorded outcome 'new_state' leading to screen family 1d889322
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: linked_concern_hypothesis, path_performed); evidence confidence high; execution risk low
- Review: expectation review required; blockers: cleanup is unknown; expectation has not been confirmed by a specification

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
- Review: expectation review required; blockers: cleanup is unknown; expectation has not been confirmed by a specification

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
- Review: expectation review required; blockers: cleanup is unknown; expectation has not been confirmed by a specification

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
- Review: expectation review required; blockers: cleanup is unknown; expectation has not been confirmed by a specification

### Q1-d27ec86f93a1217a [planned] From the MainActivity screen, tap 'Settings' (View): recorded outcome new_state
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5554; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family 850f9d41) as recorded in state S0001 of run me-20261104T071039-2f902613; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Settings' (View)
- Then: the recorded outcome was 'new_state', and the application then showed the MainActivity screen (screen family 5b1f84bf)
- Expected result sources: observed: recorded outcome 'new_state' leading to screen family 5b1f84bf
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: linked_concern_hypothesis, path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; blockers: cleanup is unknown; identity or attribution is qualified; expectation has not been confirmed by a specification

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
- Review: expectation review required; blockers: cleanup is unknown; expectation has not been confirmed by a specification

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
- Review: expectation review required; blockers: cleanup is unknown; expectation has not been confirmed by a specification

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
- Review: expectation review required; blockers: cleanup is unknown; expectation has not been confirmed by a specification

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
- Review: expectation review required; blockers: cleanup is unknown; expectation has not been confirmed by a specification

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
- Review: expectation review required; blockers: cleanup is unknown; expectation has not been confirmed by a specification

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
- Review: expectation review required; blockers: cleanup is unknown; expectation has not been confirmed by a specification

### Q1-e58fc7f6e8c869df [planned] From the MainActivity screen, back 'BACK' (control): recorded outcome known_state
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5556; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on the MainActivity screen (screen family 65e0780d) as recorded in state S0002 of run me-20261124T013704-ab7d7d6f; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: back the control 'BACK' (control)
- Then: the recorded outcome was 'known_state', and the application then showed the MainActivity screen (screen family 1d889322)
- Expected result sources: observed: recorded outcome 'known_state' leading to screen family 1d889322
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: linked_concern_hypothesis, path_performed); evidence confidence high; execution risk low
- Review: expectation review required; blockers: cleanup is unknown; expectation has not been confirmed by a specification

... 4 more in test-cases.jsonl

## Q2: forms and validation (editable fields; recorded inputs; generic input-category candidates)
(24 cases)

### Q2-1136e9912d198a5c [candidate] Candidate: on the MainActivity screen, enter a 'boundary length' value in the EditText 'http://127.0.0.1:18081'
- scope: package me.fixture.netlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.netlab shows the MainActivity screen with the editable field 'http://127.0.0.1:18081' (EditText)
- When: enter a value of the category 'boundary length' (very short and very long values) into 'http://127.0.0.1:18081' and submit if the screen offers a submit control
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: a synthetic value of this category chosen by the test author (never a real credential)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; blockers: cleanup is unknown; identity or attribution is qualified; expectation has not been confirmed by a specification

### Q2-1210bba130df7fef [candidate] Candidate: on the MainActivity screen, enter a 'empty' value in the EditText 'https://netlab.test:18443'
- scope: package me.fixture.netlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.netlab shows the MainActivity screen with the editable field 'https://netlab.test:18443' (EditText)
- When: enter a value of the category 'empty' (no value) into 'https://netlab.test:18443' and submit if the screen offers a submit control
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: a synthetic value of this category chosen by the test author (never a real credential)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; blockers: cleanup is unknown; identity or attribution is qualified; expectation has not been confirmed by a specification

### Q2-203482e5761b5424 [candidate] Candidate: on the MainActivity screen, enter a 'boundary length' value in the EditText 'Search'
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5554; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug shows the MainActivity screen with the editable field 'Search' (EditText)
- When: enter a value of the category 'boundary length' (very short and very long values) into 'Search' and submit if the screen offers a submit control
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: a synthetic value of this category chosen by the test author (never a real credential)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; blockers: cleanup is unknown; identity or attribution is qualified; expectation has not been confirmed by a specification

### Q2-233fc14fdca706b9 [candidate] Candidate: on the MainActivity screen, enter a 'boundary length' value in the EditText 'Search'
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5554; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug shows the MainActivity screen with the editable field 'Search' (EditText)
- When: enter a value of the category 'boundary length' (very short and very long values) into 'Search' and submit if the screen offers a submit control
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: a synthetic value of this category chosen by the test author (never a real credential)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; blockers: cleanup is unknown; identity or attribution is qualified; expectation has not been confirmed by a specification

### Q2-239e6de816873cb6 [candidate] Candidate: on the MainActivity screen, enter a 'wrong format' value in the EditText 'Search'
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5554; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug shows the MainActivity screen with the editable field 'Search' (EditText)
- When: enter a value of the category 'wrong format' (a value not matching the format the field seems to expect) into 'Search' and submit if the screen offers a submit control
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: a synthetic value of this category chosen by the test author (never a real credential)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; blockers: cleanup is unknown; identity or attribution is qualified; expectation has not been confirmed by a specification

### Q2-2980c138263e1f1a [candidate] Candidate: on the MainActivity screen, enter a 'special characters' value in the EditText 'Search'
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5554; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug shows the MainActivity screen with the editable field 'Search' (EditText)
- When: enter a value of the category 'special characters' (punctuation, whitespace and non-ASCII characters) into 'Search' and submit if the screen offers a submit control
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: a synthetic value of this category chosen by the test author (never a real credential)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; blockers: cleanup is unknown; identity or attribution is qualified; expectation has not been confirmed by a specification

### Q2-35cb3ecdefa2b04d [candidate] Candidate: on the MainActivity screen, enter a 'empty' value in the EditText 'Search'
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5554; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug shows the MainActivity screen with the editable field 'Search' (EditText)
- When: enter a value of the category 'empty' (no value) into 'Search' and submit if the screen offers a submit control
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: a synthetic value of this category chosen by the test author (never a real credential)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; blockers: cleanup is unknown; identity or attribution is qualified; expectation has not been confirmed by a specification

### Q2-4661c741067d0870 [candidate] Candidate: on the MainActivity screen, enter a 'special characters' value in the EditText 'Search'
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5554; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug shows the MainActivity screen with the editable field 'Search' (EditText)
- When: enter a value of the category 'special characters' (punctuation, whitespace and non-ASCII characters) into 'Search' and submit if the screen offers a submit control
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: a synthetic value of this category chosen by the test author (never a real credential)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; blockers: cleanup is unknown; identity or attribution is qualified; expectation has not been confirmed by a specification

### Q2-4917e91337044104 [candidate] Candidate: on the MainActivity screen, enter a 'special characters' value in the EditText 'http://netlab.test:18081'
- scope: package me.fixture.netlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.netlab shows the MainActivity screen with the editable field 'http://netlab.test:18081' (EditText)
- When: enter a value of the category 'special characters' (punctuation, whitespace and non-ASCII characters) into 'http://netlab.test:18081' and submit if the screen offers a submit control
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: a synthetic value of this category chosen by the test author (never a real credential)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; blockers: cleanup is unknown; identity or attribution is qualified; expectation has not been confirmed by a specification

### Q2-4d89aca944dc8f7c [candidate] Candidate: on the MainActivity screen, enter a 'special characters' value in the EditText 'http://127.0.0.1:18081'
- scope: package me.fixture.netlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.netlab shows the MainActivity screen with the editable field 'http://127.0.0.1:18081' (EditText)
- When: enter a value of the category 'special characters' (punctuation, whitespace and non-ASCII characters) into 'http://127.0.0.1:18081' and submit if the screen offers a submit control
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: a synthetic value of this category chosen by the test author (never a real credential)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; blockers: cleanup is unknown; identity or attribution is qualified; expectation has not been confirmed by a specification

### Q2-53f411257d648910 [candidate] Candidate: on the MainActivity screen, enter a 'empty' value in the EditText 'http://netlab.test:18081'
- scope: package me.fixture.netlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.netlab shows the MainActivity screen with the editable field 'http://netlab.test:18081' (EditText)
- When: enter a value of the category 'empty' (no value) into 'http://netlab.test:18081' and submit if the screen offers a submit control
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: a synthetic value of this category chosen by the test author (never a real credential)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; blockers: cleanup is unknown; identity or attribution is qualified; expectation has not been confirmed by a specification

### Q2-5528387a8f285ab2 [candidate] Candidate: on the MainActivity screen, enter a 'boundary length' value in the EditText 'https://netlab.test:18443'
- scope: package me.fixture.netlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.netlab shows the MainActivity screen with the editable field 'https://netlab.test:18443' (EditText)
- When: enter a value of the category 'boundary length' (very short and very long values) into 'https://netlab.test:18443' and submit if the screen offers a submit control
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: a synthetic value of this category chosen by the test author (never a real credential)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; blockers: cleanup is unknown; identity or attribution is qualified; expectation has not been confirmed by a specification

### Q2-6a7ae1c33962c56f [candidate] Candidate: on the MainActivity screen, enter a 'boundary length' value in the EditText 'Search'
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5554; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug shows the MainActivity screen with the editable field 'Search' (EditText)
- When: enter a value of the category 'boundary length' (very short and very long values) into 'Search' and submit if the screen offers a submit control
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: a synthetic value of this category chosen by the test author (never a real credential)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; blockers: cleanup is unknown; identity or attribution is qualified; expectation has not been confirmed by a specification

### Q2-9b0b69344134ba6a [candidate] Candidate: on the MainActivity screen, enter a 'empty' value in the EditText 'Search'
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5554; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug shows the MainActivity screen with the editable field 'Search' (EditText)
- When: enter a value of the category 'empty' (no value) into 'Search' and submit if the screen offers a submit control
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: a synthetic value of this category chosen by the test author (never a real credential)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; blockers: cleanup is unknown; identity or attribution is qualified; expectation has not been confirmed by a specification

### Q2-a28e33ac9d13ff1b [candidate] Candidate: on the MainActivity screen, enter a 'special characters' value in the EditText 'https://netlab.test:18443'
- scope: package me.fixture.netlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.netlab shows the MainActivity screen with the editable field 'https://netlab.test:18443' (EditText)
- When: enter a value of the category 'special characters' (punctuation, whitespace and non-ASCII characters) into 'https://netlab.test:18443' and submit if the screen offers a submit control
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: a synthetic value of this category chosen by the test author (never a real credential)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; blockers: cleanup is unknown; identity or attribution is qualified; expectation has not been confirmed by a specification

### Q2-bae5426432aed822 [candidate] Candidate: on the MainActivity screen, enter a 'wrong format' value in the EditText 'https://netlab.test:18443'
- scope: package me.fixture.netlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.netlab shows the MainActivity screen with the editable field 'https://netlab.test:18443' (EditText)
- When: enter a value of the category 'wrong format' (a value not matching the format the field seems to expect) into 'https://netlab.test:18443' and submit if the screen offers a submit control
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: a synthetic value of this category chosen by the test author (never a real credential)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; blockers: cleanup is unknown; identity or attribution is qualified; expectation has not been confirmed by a specification

### Q2-c088dabc7c283392 [candidate] Candidate: on the MainActivity screen, enter a 'boundary length' value in the EditText 'http://netlab.test:18081'
- scope: package me.fixture.netlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.netlab shows the MainActivity screen with the editable field 'http://netlab.test:18081' (EditText)
- When: enter a value of the category 'boundary length' (very short and very long values) into 'http://netlab.test:18081' and submit if the screen offers a submit control
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: a synthetic value of this category chosen by the test author (never a real credential)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; blockers: cleanup is unknown; identity or attribution is qualified; expectation has not been confirmed by a specification

### Q2-cc302f88854971b7 [candidate] Candidate: on the MainActivity screen, enter a 'special characters' value in the EditText 'Search'
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5554; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug shows the MainActivity screen with the editable field 'Search' (EditText)
- When: enter a value of the category 'special characters' (punctuation, whitespace and non-ASCII characters) into 'Search' and submit if the screen offers a submit control
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: a synthetic value of this category chosen by the test author (never a real credential)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; blockers: cleanup is unknown; identity or attribution is qualified; expectation has not been confirmed by a specification

### Q2-d002045792cab4a0 [candidate] Candidate: on the MainActivity screen, enter a 'wrong format' value in the EditText 'Search'
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5554; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug shows the MainActivity screen with the editable field 'Search' (EditText)
- When: enter a value of the category 'wrong format' (a value not matching the format the field seems to expect) into 'Search' and submit if the screen offers a submit control
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: a synthetic value of this category chosen by the test author (never a real credential)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; blockers: cleanup is unknown; identity or attribution is qualified; expectation has not been confirmed by a specification

### Q2-d437dff05ae52b25 [candidate] Candidate: on the MainActivity screen, enter a 'empty' value in the EditText 'Search'
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5554; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug shows the MainActivity screen with the editable field 'Search' (EditText)
- When: enter a value of the category 'empty' (no value) into 'Search' and submit if the screen offers a submit control
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: a synthetic value of this category chosen by the test author (never a real credential)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; blockers: cleanup is unknown; identity or attribution is qualified; expectation has not been confirmed by a specification

### Q2-e6c755e50c5d7bca [candidate] Candidate: on the MainActivity screen, enter a 'wrong format' value in the EditText 'http://netlab.test:18081'
- scope: package me.fixture.netlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.netlab shows the MainActivity screen with the editable field 'http://netlab.test:18081' (EditText)
- When: enter a value of the category 'wrong format' (a value not matching the format the field seems to expect) into 'http://netlab.test:18081' and submit if the screen offers a submit control
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: a synthetic value of this category chosen by the test author (never a real credential)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; blockers: cleanup is unknown; identity or attribution is qualified; expectation has not been confirmed by a specification

### Q2-e99da80ea563e8d1 [candidate] Candidate: on the MainActivity screen, enter a 'wrong format' value in the EditText 'http://127.0.0.1:18081'
- scope: package me.fixture.netlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.netlab shows the MainActivity screen with the editable field 'http://127.0.0.1:18081' (EditText)
- When: enter a value of the category 'wrong format' (a value not matching the format the field seems to expect) into 'http://127.0.0.1:18081' and submit if the screen offers a submit control
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: a synthetic value of this category chosen by the test author (never a real credential)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; blockers: cleanup is unknown; identity or attribution is qualified; expectation has not been confirmed by a specification

### Q2-ea6ff75a7295090f [candidate] Candidate: on the MainActivity screen, enter a 'empty' value in the EditText 'http://127.0.0.1:18081'
- scope: package me.fixture.netlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.netlab shows the MainActivity screen with the editable field 'http://127.0.0.1:18081' (EditText)
- When: enter a value of the category 'empty' (no value) into 'http://127.0.0.1:18081' and submit if the screen offers a submit control
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: a synthetic value of this category chosen by the test author (never a real credential)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input); evidence confidence low; execution risk low
- Review: expectation review required; blockers: cleanup is unknown; identity or attribution is qualified; expectation has not been confirmed by a specification

### Q2-f5ad36d1c78c69ac [candidate] Candidate: on the MainActivity screen, enter a 'wrong format' value in the EditText 'Search'
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device emulator-5554; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug shows the MainActivity screen with the editable field 'Search' (EditText)
- When: enter a value of the category 'wrong format' (a value not matching the format the field seems to expect) into 'Search' and submit if the screen offers a submit control
- Then: the expected result is unknown: the application's validation behaviour for this category is not recorded
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: a synthetic value of this category chosen by the test author (never a real credential)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P2 (factors: candidate_untested, form_input, linked_concern_hypothesis); evidence confidence low; execution risk low
- Review: expectation review required; blockers: cleanup is unknown; identity or attribution is qualified; expectation has not been confirmed by a specification

## Q3: authentication and session (recorded workflows)
(1 cases)

### Q3-62c3be4d34a7f050 [planned] Workflow 'nia follow bookmark saved' (business_flow): repeat the 3 recorded step(s)
- scope: package com.google.samples.apps.nowinandroid.demo.debug; device None; occurrences 1
- Given: the application com.google.samples.apps.nowinandroid.demo.debug is on screen family 65e0780d (MainActivity) with authentication state unknown; an approved test account is available by reference (never a credential value)
- When: tap 'NOT FOLLOWING'; tap 'Bookmark'; tap 'Saved'
- Then: the final screen matches the recorded postconditions (see the expected result and its source)
- Expected result sources: observed: the recorded final screen showed: Saved; Unbookmark; and did not show: No saved updates; recorded authentication state: unknown
- Test data: account reference None (approved: None); typed values are synthetic markers or references
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation, type_input, account_use, persistent_change; authorization: the owner's authorization for the application, the device and the run (as for any executio; an approved test account and its scoped account policy: credentials are supplied by enviro
- Priority P3 (factors: path_performed); evidence confidence medium; execution risk high
- Review: expectation review required; blockers: cleanup is unknown; evidence is not integrity-verified (unsealed or unverified seal); identity or attribution is qualified; expectation has not been confirmed by a specification

## Q4: permission-dependent behaviour (recorded permission states and dialogs; future authorization required)
(0 cases)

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
- Review: expectation review required; blockers: cleanup is unknown; expectation has not been confirmed by a specification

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
- Review: expectation review required; blockers: cleanup is unknown; expectation has not been confirmed by a specification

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
- Review: expectation review required; blockers: cleanup is unknown; expectation has not been confirmed by a specification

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
- Review: expectation review required; blockers: cleanup is unknown; identity or attribution is qualified; expectation has not been confirmed by a specification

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
- Review: expectation review required; blockers: cleanup is unknown; expectation has not been confirmed by a specification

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
- Review: expectation review required; blockers: cleanup is unknown; expectation has not been confirmed by a specification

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
- Review: expectation review required; blockers: cleanup is unknown; expectation has not been confirmed by a specification

## Coverage gaps and unsupported areas (nothing here means covered)
- **QG:003b3ef68c94b62d** (unexplored areas) run me-20261104T071039-2f902613: result partial_unresolved_or_blocked; 2 unresolved scroll regions, 1 blocked frontiers, 24 pending frontier actions: parts of the application were not explored and no case describes their behaviour; to resolve: a further authorized exploration
- **QG:085e372502623f5e** (forms not exercised) the editable field EditText 'Search' of com.google.samples.apps.nowinandroid.demo.debug was never typed into in the recorded evidence: validation behaviour is unobserved; to resolve: an authorized run that exercises the field
- **QG:08e0c75ecb330f8c** (unexplored areas) run me-20261124T013704-ab7d7d6f: result incomplete_stopped; 3 unresolved scroll regions, 0 blocked frontiers, 11 pending frontier actions: parts of the application were not explored and no case describes their behaviour; to resolve: a further authorized exploration
- **QG:1934b6c92189e227** (unsealed input) input static-compare:runs/dev/phase11-static-20261124/15-comparisons-final/nia/comparison.json is unsealed: cases resting on it say so; its current digest does not verify it; to resolve: an integrity record created when the input was written
- **QG:19542fd634420521** (forms not exercised) the editable field EditText 'http://127.0.0.1:18081' of me.fixture.netlab was never typed into in the recorded evidence: validation behaviour is unobserved; to resolve: an authorized run that exercises the field
- **QG:1d7483e77c8cd35e** (build identity) a run's build is not established (run_build_chain): no installation-marker chain: no later identity record on this device; to resolve: an identity record with the apk hash before the run and a later record of the same installation marker (or the build identity recorded in the run itself)
- **QG:2f7e9d2f69a0e847** (forms not exercised) the editable field EditText 'https://netlab.test:18443' of me.fixture.netlab was never typed into in the recorded evidence: validation behaviour is unobserved; to resolve: an authorized run that exercises the field
- **QG:315e19dc765b7661** (authentication and session) no workflow evidence was supplied for me.fixture.netlab: authentication and session cases were not planned; to resolve: recorded workflows across the application's login and gated screens
- **QG:5917e95da82dab62** (forms not exercised) the editable field EditText 'Search' of com.google.samples.apps.nowinandroid.demo.debug was never typed into in the recorded evidence: validation behaviour is unobserved; to resolve: an authorized run that exercises the field
- **QG:5c9dfa8e2bdab617** (unsealed input) input static-compare:runs/dev/phase11-static-20261124/15-comparisons-final/netlab/comparison.json is unsealed: cases resting on it say so; its current digest does not verify it; to resolve: an integrity record created when the input was written
- **QG:86c0db7a4bfaafcc** (unexplored areas) run me-20261123T022618-af278573: result incomplete_stopped; 0 unresolved scroll regions, 0 blocked frontiers, 8 pending frontier actions: parts of the application were not explored and no case describes their behaviour; to resolve: a further authorized exploration
- **QG:8c3c8462de073ba6** (unexplored areas) run me-20261123T041507-1639c46c: result incomplete_stopped; 3 unresolved scroll regions, 0 blocked frontiers, 13 pending frontier actions: parts of the application were not explored and no case describes their behaviour; to resolve: a further authorized exploration
- **QG:8d7208600f41df5d** (excluded actions) 106 offered actions of com.google.samples.apps.nowinandroid.demo.debug on emulator-5556 were skipped (excluded by policy or safety, or unsupported); they are not planned as cases; to resolve: a policy that permits them, or an owner decision
- **QG:8db2b13f9f98bc10** (permission-dependent) the surface report holds no S4 permission facts: permission-dependent cases were not planned; to resolve: permission inventories with dangerous or sensitive permissions, or permission operation records
- **QG:8e1089c5f59c52cc** (unsealed input) input workflow:runs/dev/phase8-validation-20261113/live/workflows/nia-follow-bookmark-saved/workflow.json is unsealed: cases resting on it say so; its current digest does not verify it; to resolve: an integrity record created when the input was written
- **QG:911a60ad2f94905f** (forms not exercised) the editable field EditText 'Search' of com.google.samples.apps.nowinandroid.demo.debug was never typed into in the recorded evidence: validation behaviour is unobserved; to resolve: an authorized run that exercises the field
- **QG:93a4f5cba849b8bd** (excluded actions) 3 offered actions of me.fixture.netlab on emulator-5556 were skipped (excluded by policy or safety, or unsupported); they are not planned as cases; to resolve: a policy that permits them, or an owner decision
- **QG:af3a101abfedc0ec** (unexplored areas) run me-20261116T022257-94379497: result partial_unresolved_or_blocked; 2 unresolved scroll regions, 0 blocked frontiers, 7 pending frontier actions: parts of the application were not explored and no case describes their behaviour; to resolve: a further authorized exploration
- **QG:b145855e6fd2a078** (unsealed input) input storage-diff:runs/dev/phase10-storage-20261124/05-follow-unfollow-B/analysis/diff-follow-window/storage-diff.json is unsealed: cases resting on it say so; its current digest does not verify it; to resolve: an integrity record created when the input was written
- **QG:c4d99a7a7d667461** (unexplored areas) run me-20261120T053337-b478cdf0: result incomplete_stopped; 3 unresolved scroll regions, 0 blocked frontiers, 13 pending frontier actions: parts of the application were not explored and no case describes their behaviour; to resolve: a further authorized exploration
- **QG:e37e94f44aca7d01** (build identity) a run's build is not established (run_build): no build identity record exists for this run's device and package; the run's build is unresolved; to resolve: a build identity record for the run
- **QG:eb9371296cfa9886** (excluded actions) 34 offered actions of com.google.samples.apps.nowinandroid.demo.debug on emulator-5554 were skipped (excluded by policy or safety, or unsupported); they are not planned as cases; to resolve: a policy that permits them, or an owner decision
- **QG:f9381a4febcddde7** (forms not exercised) the editable field EditText 'http://netlab.test:18081' of me.fixture.netlab was never typed into in the recorded evidence: validation behaviour is unobserved; to resolve: an authorized run that exercises the field

## Tracing
`me.py qa trace --qa DIR --root ROOT --id ID` re-resolves a case's evidence and shows its expectation sources, qualifications and blockers.

