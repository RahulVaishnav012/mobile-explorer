# Plan review: deterministic findings and agent review

Plan: test-cases.jsonl sha256 f393ed3e1cebc1d9b18e0daf45515d72e625baa408e4d0b2e621ea43a19d80b2
Register 1, MEASURED FACT: the deterministic findings below are produced by the generator and are unchanged. Register 2, AGENT INTERPRETATION and register 3, RECOMMENDATION are the agent's words and add context only.

## Deterministic findings (unchanged, original severity)
- [warning] LED-HIGH-EXCLUSION (FD:4ea933b546052a58): 56 of 112 transitions items of com.wdiodemoapp are excluded, unsupported or blocked: the plan says nothing about their behaviour
  - AGENT (adds_context): Half of the action records say the action was not performed (destructive wording, budget, text input, state change). That is the explorer's policy at recording time; the plan lists them as excluded with their consequence and plans only what was performed. RECOMMENDATION: owner: decide whether the excluded controls should be explored under a scoped policy
- [warning] HISTORICAL-INCONSISTENCY (FD:9b0c63327cdbd3cb): 1 control(s) are recorded as performed in a state record without a matching action record: the old records disagree and the control stays unplanned
  - AGENT (agrees): The old state record and action record disagree about one input; old records cannot be repaired, so the control stays excluded.
- [warning] LED-HIGH-EXCLUSION (FD:a1e066eb5cdb055e): 31 of 70 controls items of com.wdiodemoapp are excluded, unsupported or blocked: the plan says nothing about their behaviour
  - AGENT (adds_context): Half of the action records say the action was not performed (destructive wording, budget, text input, state change). That is the explorer's policy at recording time; the plan lists them as excluded with their consequence and plans only what was performed. RECOMMENDATION: owner: decide whether the excluded controls should be explored under a scoped policy
- [info] SEQUENCE-FRAGMENTS (FD:71b15d11d6b547de): 21 chain(s) of performed actions are shorter than the minimum sequence length and are planned per transition only
  - AGENT (agrees): Stated correctly; no further interpretation.
- [info] NOT-PERFORMED (FD:aa31fd42eee91e93): 56 action record(s) say the action was not performed: they are excluded, not covered
  - AGENT (agrees): Stated correctly; no further interpretation.

Findings without an agent response: 0

## Agent responses to cases, ledger items and gaps

## Agent: Summary
wdiodemoapp: 98 plan entries; 70 reviewable entries are recorded regression baselines (navigation and permission records), 28 are candidates. There is no workflow, network, contract or build identity input.

## Agent: Workflow selection
No workflow record exists for this application. Ten recorded sequences of 3 to 5 steps (mostly tab navigation) are planned as sequences; they are not business workflows and I did not name any.

## Agent: Test-design decisions
- permission cases come from the historical operation records and carry device, Android version (when recorded) and historical qualifications
- typed values of the old unredacted runs are withheld

## Agent: Risks
- half of the transitions were never performed
- two of three runs are unsealed and no build identity exists

## Agent: Recommendations
- owner: supply a specification or source for the application if specification-backed expectations are wanted
