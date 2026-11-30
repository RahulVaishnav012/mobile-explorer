# Plan review: deterministic findings and agent review

Plan: test-cases.jsonl sha256 4c1a025c12b09855a5bcb071e7e63336ffa53a5b9c814715e462856012274918
Register 1, MEASURED FACT: the deterministic findings below are produced by the generator and are unchanged. Register 2, AGENT INTERPRETATION and register 3, RECOMMENDATION are the agent's words and add context only.

## Deterministic findings (unchanged, original severity)
- [warning] STATE-CHANGE-NO-CLEANUP (FD:600ab54fa0e2ed04): 1 of 2 possibly state-changing cases have no evidenced cleanup
  - AGENT (agrees): Logout is the case without cleanup evidence. The contract documents no inverse of a logout beyond signing in again, which needs the registered account, so the plan cannot call it cleaned up. Confirm booking does carry a documented cleanup (Settings, Start over). RECOMMENDATION: owner: say whether a logout needs any cleanup (my reading: none, the session simply ends)
- [warning] NO-JOURNEY (FD:6956bb1ef5abf90d): no workflow record or recorded sequence of me.fixture.netlab supports an ordered journey: planning is per transition only (no journey was invented)
  - AGENT (adds_context): This finding is about the netlab fixture, which shares the model with AuthLab but is a different package with its own scope. It is outside the AuthLab review.
- [warning] LED-CANDIDATE-DOMINATES (FD:799c77b42fd7fcaa): 8 of 12 controls items of me.fixture.netlab only have a candidate entry with an unknown expected result
  - AGENT (adds_context): This finding is about the netlab fixture, which shares the model with AuthLab but is a different package with its own scope. It is outside the AuthLab review.
- [warning] LED-CANDIDATE-DOMINATES (FD:e385474f8e215e63): 22 of 38 controls items of me.fixture.authlab only have a candidate entry with an unknown expected result
  - AGENT (adds_context): Most offered AuthLab controls were never performed (Settings timeouts, registration, reset, new booking items). The contract has rows for several of them (register_ok, register_again, reset_ok, reset_fail, timeout_30); expectations for them were not derived in this pass because each needs its own mapping check, and none was invented. RECOMMENDATION: derive further specification records from the contract rows, with the same provenance rules
- [info] SEQUENCE-FRAGMENTS (FD:0795261dbe4da535): 1 chain(s) of performed actions are shorter than the minimum sequence length and are planned per transition only
  - AGENT (agrees): The fragment is a single performed step; planning it per transition is right.

Findings without an agent response: 0

## Agent responses to cases, ledger items and gaps
- Q1-137a1748a898dbdf AGENT (adds_context): Classified as possibly state-changing from the label wording only (a signal). The effect of a logout is a session end, which the contract documents; no stored data is expected to change.
- Q1-c7f3efa91432cda9 AGENT (adds_context): I mapped this single step to the last step of the documented booking workflow. The plan covers only that step, not the journey, because the booking workflow record is not an input of this model. Its expectation and cleanup are documentation-derived proposals.
- Q2-555aa46a2e2acd00 AGENT (adds_context): A source deduction, not a specification row: reviewable as a deduced intent, never counted as specification-backed.
- Q2-bb2f9434f67f755c AGENT (adds_context): A source deduction, not a specification row: reviewable as a deduced intent, never counted as specification-backed.

## Agent: Summary
AuthLab: 76 plan entries; 4 specification-backed (three recorded workflows and the booking step), 2 source deductions, 22 recorded regression baselines, 48 candidates with unknown expectations. Nothing is approved or authorized.

## Agent: Workflow selection
Three recorded workflow records (login success, login failure, session expiry) are planned first; the three recorded sequences are whole-run chains and are not annotated workflows. The registration, reset, booking, logout and gated-navigation workflow records exist on disk but are not inputs of this model, so no journey was planned for them.

## Agent: Test-design decisions
- expiry is planned as setup, login, elapsed-time condition, protected action and cleanup, with the free-text-declared links kept unverified
- wrong-format e-mail and empty password stay source deductions and keep their candidate kind
- the later Logout of the sibling workflow is shown, not used as cleanup

## Agent: Risks
- regression baselines say the recorded runs behaved so, not that the behaviour is right
- AuthLab build identity is unresolved and the workflow records are unsealed

## Agent: Recommendations
- add the existing AuthLab workflow records to a new model so booking, registration and reset become journeys
- ask the owner to review the four specification-backed cases and the two source deductions
