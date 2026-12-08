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
- [warning] NO-JOURNEY: no workflow record or recorded sequence of me.fixture.holdlab supports an ordered journey: planning is per transition only (no journey was invented)
- [info] SEQUENCE-FRAGMENTS: 1 chain(s) of performed actions are shorter than the minimum sequence length and are planned per transition only

## Planning coverage ledger (dispositions only: nothing is tested or passed)
- controls: discovered 2, linked_to_planned_case 1, candidate_requiring_information 1, blocked 0, excluded_with_reason 0, unsupported 0, unaccounted 0
- states: discovered 1, linked_to_planned_case 1, candidate_requiring_information 0, blocked 0, excluded_with_reason 0, unsupported 0, unaccounted 0
- transitions: discovered 1, linked_to_planned_case 1, candidate_requiring_information 0, blocked 0, excluded_with_reason 0, unsupported 0, unaccounted 0
- unaccounted items are defects and appear in findings; the full ledger is in ledger.jsonl

## Journeys (workflow-first)
- {}; no inferred candidate workflow was generated: a journey needs recorded evidence of an ordered sequence (a recorded workflow, or consecutive performed actions with state continuity)

## Counts
- cases: 2 (executed: 0; covered by execution: 0)
- by status: {"candidate": 1, "ready_for_review": 1}
- by expectation source (mutually exclusive combinations, add up to the cases): {"observed": 1, "unknown": 1}
- by strongest expectation source (exclusive): {"observed": 1, "unknown": 1}; source membership (OVERLAPPING, does not add up): {"observed": 1, "unknown": 1}
- by package: {"me.fixture.holdlab": 2}; by package kind (fixtures are not application cases): {"fixture": 2}
- expectation review required: 2; cleanup unknown: 2
- priority tiers: {"P3": 2}; evidence confidence: {"low": 1, "medium": 1}; execution risk: {"low": 2}
- coverage gaps: 5; occurrences reconciled into existing cases: 0
- counted separately: {"candidates_by_kind": {"candidate_untested_action": 1}, "coverage_gaps": 5, "permission_cases": 0, "recorded_input_cases": 0, "recorded_sequence_cases": 0, "state_changing_operation_cases": 0, "transition_cases": 1, "workflow_cases": 0}
- cleanup by source: {"unknown": 2}; open approval conditions: {"cleanup is unknown": 2, "identity or attribution is qualified": 1, "the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct": 1}
- the case total is a count of PLAN ENTRIES, not of unique application features: a typed action is both a Q1 transition and a Q2 recorded input, a workflow step is also a Q1 transition, and a candidate is not coverage; cases_overlapping_another_rule_or_case says how many entries share a performed action with another entry (0 entries overlap another entry)

## Q1: testable screens and transitions (recorded transitions; untested candidate actions)
(2 cases)

### Q1-54a8594d7c2bf0f3 [candidate] Candidate: from the MainActivity screen, tap 'Plain' (Button) was offered but not performed in the recorded evidence
- scope: package me.fixture.holdlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.holdlab is on the MainActivity screen (screen family 13edc281)
- When: tap the control 'Plain' (Button)
- Then: the expected result is unknown: the action was not performed in the recorded evidence
- Expected result sources: unknown: no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification
- Test data: to be defined by the test author (no value recorded)
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: candidate_untested); evidence confidence low; execution risk low
- Review: expectation review required; review blockers: no supported expectation: there is nothing yet to review (the expected result is unknown); open approval conditions: cleanup is unknown
- Execution: not authorized (approval would not authorize it)

### Q1-ea54e4b9752b70ab [ready_for_review] From the MainActivity screen, tap 'Hold me' (Button): explorer outcome no_change (same screen family) [visible text: ['Status: idle'] -> ['Tap detected: not a long press']]
- scope: package me.fixture.holdlab; device emulator-5556; occurrences 1
- Given: the application me.fixture.holdlab is on the MainActivity screen (screen family 13edc281) as recorded in state S0001 of run me-20261202T042931-e8c75c42; the application and device state before the test are as in the recorded run (not otherwise recorded)
- When: tap the control 'Hold me' (Button)
- Then: the explorer classified the result as 'no_change' with no new screen recorded; visible change: between captures C0002 and C0003 the visible texts changed (1 removed, 1 added; control/text labels ['Status: idle'] replaced by ['Tap detected: not a long press']; fingerprint layers differing: l2, l3, content_outside); expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)
- Expected result sources: observed: explorer outcome 'no_change' (a state-family classification) and visible change: between captures C0002 and C0003 the visible texts changed 
- Test data: no test data: the control is operated without typed values
- Cleanup (unknown): cleanup is not recorded: returning to the starting screen and the data state before the test are unknown
- Needs: navigation; authorization: the owner's authorization for the application, the device and the run (as for any executio
- Priority P3 (factors: path_performed); evidence confidence medium; execution risk low
- Review: expectation review required; review blockers: none; open approval conditions: cleanup is unknown; identity or attribution is qualified; the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct
- Execution: not authorized (approval would not authorize it)

## Q2: forms and validation (editable fields; recorded inputs; generic input-category candidates)
(0 cases)

## Q3: authentication and session (recorded workflows)
(0 cases)

## Q4: permission-dependent behaviour (recorded permission states and dialogs; future authorization required)
(0 cases)

## Q5: error, empty and network-failure (wording signals; recorded error responses; network-failure candidates)
(0 cases)

## Q7: specification-only proposals from authoritative contract rows that no recorded run exercised (a proposal, not a performed workflow)
(0 cases)

## Coverage gaps and unsupported areas (nothing here means covered)
- **QG:3e63fa267af74d80** (permission-dependent) no surface report was supplied: permission-dependent cases were not planned; to resolve: a Phase 13 surface report with S4 facts (qualified review input)
- **QG:6278d5efe4d4234d** (authentication and session) no workflow evidence was supplied for me.fixture.holdlab: authentication and session cases were not planned; to resolve: recorded workflows across the application's login and gated screens
- **QG:76ad564f3370aa73** (build identity) a run's build is not established (run_build_chain): no installation-marker chain: no later identity record on this device; to resolve: an identity record with the apk hash before the run and a later record of the same installation marker (or the build identity recorded in the run itself)
- **QG:c88efdd94ea424e3** (unexplored areas) run me-20261202T042931-e8c75c42: result incomplete_stopped; 0 unresolved scroll regions, 0 blocked frontiers, 1 pending frontier actions: parts of the application were not explored and no case describes their behaviour; to resolve: a further authorized exploration
- **QG:d8c77b08e3e3e4ce** (surface report) no Phase 13 surface report was supplied: no case has linked review inputs and permission-dependent cases were not planned; to resolve: a Phase 13 surface report (qualified review input only)

## Tracing
`me.py qa trace --qa DIR --root ROOT --id ID` re-resolves a case's evidence and shows its expectation sources, qualifications and blockers.

