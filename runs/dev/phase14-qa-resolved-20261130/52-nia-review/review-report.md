# Plan review: deterministic findings and agent review

Plan: test-cases.jsonl sha256 d557c1e30cf08228adb4a39e7fd55221416489eef1dccd4d09490a19fe9d694f
Register 1, MEASURED FACT: the deterministic findings below are produced by the generator and are unchanged. Register 2, AGENT INTERPRETATION and register 3, RECOMMENDATION are the agent's words and add context only.

## Deterministic findings (unchanged, original severity)
- [warning] LED-HIGH-EXCLUSION (FD:27ffc60ab53bf425): 79 of 133 controls items of com.google.samples.apps.nowinandroid.demo.debug are excluded, unsupported or blocked: the plan says nothing about their behaviour
  - AGENT (adds_context): The exclusions are explorer decisions recorded in the old runs (blocked external-link screens such as licenses and policy pages, budget skips and policy skips), not a plan choice. They leave those controls unplanned; the owner may decide whether that is acceptable for the application. RECOMMENDATION: owner: confirm the excluded controls need no planning, or authorize their exploration
- [warning] STATE-CHANGE-NO-CLEANUP (FD:43a8614b507c2643): 3 of 5 possibly state-changing cases have no evidenced cleanup
  - AGENT (agrees): Two toggle cases and the follow-and-bookmark workflow have observed cleanup. The other follow, bookmark and Saved controls were performed in runs without a recorded restore, so their cleanup is genuinely unknown.
- [warning] NO-JOURNEY (FD:6956bb1ef5abf90d): no workflow record or recorded sequence of me.fixture.netlab supports an ordered journey: planning is per transition only (no journey was invented)
  - AGENT (adds_context): This finding concerns the netlab fixture that shares the model; it is outside the Now in Android review.
- [warning] LED-CANDIDATE-DOMINATES (FD:799c77b42fd7fcaa): 8 of 12 controls items of me.fixture.netlab only have a candidate entry with an unknown expected result
  - AGENT (adds_context): This finding concerns the netlab fixture that shares the model; it is outside the Now in Android review.
- [info] SEQUENCE-FRAGMENTS (FD:1b3441357a16c0e4): 4 chain(s) of performed actions are shorter than the minimum sequence length and are planned per transition only
  - AGENT (agrees): Short chains are planned per transition.

Findings without an agent response: 0

## Agent responses to cases, ledger items and gaps
- Q1-1f0693b980db4b62 AGENT (adds_context): The visible label changes while the explorer says no_change; the plan keeps both. The cleanup is the inverse control and restores the visible condition only.

## Agent: Summary
Now in Android: 92 plan entries; all 20 reviewable entries are recorded regression baselines and 72 are candidates with unknown expectations. No specification or contract exists for this application in the inputs.

## Agent: Workflow selection
The follow-bookmark-saved workflow record is planned with its undo records as observed cleanup; three recorded sequences (3 to 5 steps) are planned as sequences, not workflows.

## Agent: Test-design decisions
- follow, bookmark and Saved controls are treated as possibly state-changing from structural or wording signals
- no business expectation was invented: baselines are labelled consistency only

## Agent: Risks
- most offered controls are excluded or unperformed
- unseal and identity limits stay on every case

## Agent: Recommendations
- owner: supply expected behaviour for the follow and bookmark journeys if business correctness is to be tested
- owner: decide about the excluded controls
