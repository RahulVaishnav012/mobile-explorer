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
- cases: 36 (executed: 0; covered by execution: 0)
- by status: {"candidate": 14, "planned": 22}
- by expectation source: {"observed": 22, "unknown": 14}
- expectation review required: 36; cleanup unknown: 30
- priority tiers: {"P2": 36}; evidence confidence: {"low": 14, "medium": 22}; execution risk: {"medium": 36}
- coverage gaps: 2; occurrences reconciled into existing cases: 0
- counted separately: {"candidates_by_kind": {"permission_dependent_behaviour_candidate": 14}, "coverage_gaps": 2, "permission_cases": 22, "recorded_input_cases": 0, "transition_cases": 0, "workflow_cases": 0}
- cleanup by source: {"inferred": 6, "unknown": 30}; open approval conditions: {"cleanup is unknown": 30, "identity or attribution is qualified": 36}
- the case total is a count of PLAN ENTRIES, not of unique application features: a typed action is both a Q1 transition and a Q2 recorded input, a workflow step is also a Q1 transition, and a candidate is not coverage; cases_overlapping_another_rule_or_case says how many entries share a performed action with another entry (0 entries overlap another entry)

## Q1: testable screens and transitions (recorded transitions; untested candidate actions)
(0 cases)

## Q2: forms and validation (editable fields; recorded inputs; generic input-category candidates)
(0 cases)

## Q3: authentication and session (recorded workflows)
(0 cases)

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
(0 cases)

## Coverage gaps and unsupported areas (nothing here means covered)
- **QG:1817cead1e7b67b0** (permission dialog absent at inspection) 1 inspection(s) of com.wdiodemoapp on emulator-5554 saw no permission dialog: no case was planned from them (a dialog absent at one inspection does not show that none ever appears); to resolve: an authorized run that triggers the permission request
- **QG:83c03a22004cefce** (permission dialog absent at inspection) 2 inspection(s) of com.google.samples.apps.nowinandroid.demo.debug on emulator-5556 saw no permission dialog: no case was planned from them (a dialog absent at one inspection does not show that none ever appears); to resolve: an authorized run that triggers the permission request

## Tracing
`me.py qa trace --qa DIR --root ROOT --id ID` re-resolves a case's evidence and shows its expectation sources, qualifications and blockers.

