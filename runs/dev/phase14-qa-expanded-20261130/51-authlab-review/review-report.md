# Plan review: deterministic findings and agent review

Plan: test-cases.jsonl sha256 66da94948df21b49293d120fb2556954fbfe54fbfab1fec63d920110cf00d357
Register 1, MEASURED FACT: the deterministic findings below are produced by the generator and are unchanged. Register 2, AGENT INTERPRETATION and register 3, RECOMMENDATION are the agent's words and add context only.

## Deterministic findings (unchanged, original severity)
- [warning] STATE-CHANGE-NO-CLEANUP (FD:2a6637ccb4972dcb): 4 of 9 possibly state-changing cases have no evidenced cleanup
  - AGENT (agrees): The cases without cleanup evidence are single steps of the state-changing workflows (for example Add item, Settings controls) and the single Logout step; the workflows that carry a documented or source-derived cleanup list it with its effects. Nothing was invented for the others. RECOMMENDATION: owner: confirm which single steps need their own cleanup
- [warning] LED-CANDIDATE-DOMINATES (FD:83f751e26bab3bdc): 34 of 62 controls items of me.fixture.authlab only have a candidate entry with an unknown expected result
  - AGENT (adds_context): Controls that were offered but never performed (timeout choices, Start over, Forget test account, several screens) have unknown expected results. The contract documents some of them (timeout_30, register_again, reset_fail) but no recorded run performed them, so no case exists to attach those rows to; none was invented.
- [warning] UNSEALED-INPUTS (FD:a783e2c7e85d7e8e): 8 of 15 inputs are not integrity-verified
  - AGENT (adds_context): The eight workflow records are not covered by an integrity record (their source runs are sealed). Every workflow case says so; the records cannot be sealed retrospectively. RECOMMENDATION: keep the qualification; a sealed re-recording would need new evidence

Findings without an agent response: 0

## Agent responses to cases, ledger items and gaps
- Q3-050d9bb4a6a0155a AGENT (adds_context): Start over zeroes the global bookings counter and the draft; it is a broad reset, not the inverse of one booking, so the case is blocked until an isolated starting state is established. The booking and logout records come from one run but are separate records and are not joined.
- Q3-0b1c9648b610582e AGENT (adds_context): Execution is blocked on purpose: the documented starting condition (no account) is not established, and the only way to create it (Forget test account) would remove the account the other workflows use. The 2026-11-24 read-only snapshot showed no stored preference state, but the current state is unknown.
- Q3-ada20c25ef3a2189 AGENT (adds_context): Logout is classified from a source statement and the label; the screen after logout is one of the recorded outcomes. Signing in again restores the condition but starts a new session.
- Q3-e8398a12a0d9022b AGENT (adds_context): The gate case has no cleanup because the source's gate branch writes nothing; that is a source deduction, not a contract row.
- Q3-f50d4bffe60383f0 AGENT (adds_context): The restoring reset restores the password value, not the stored salt and hash; it needs an authorization for a credential change of the shared account. The reset code is computed from the documented formula at execution and appears nowhere in the plan.

## Agent: Summary
AuthLab (expanded): 132 plan entries; 9 specification-backed (eight workflows are the recorded workflow records, plus the booking step), 2 source deductions, 37 recorded regression baselines, 84 candidates with unknown expectations. Three cases are execution-blocked. Nothing is approved or authorized.

## Agent: Workflow selection
All eight recorded AuthLab workflow records are planned (login success and failure, session expiry, registration, password reset, booking, logout with loss of access, gated navigation). They come from separate sessions and are not joined; dependencies (an account created in a separate session) are recorded as dependencies. Five recorded sequences are planned separately and are not business workflows.

## Agent: Test-design decisions
- a broad cleanup (Start over, Forget test account) is stated with what else it affects, never presented as an exact inverse, and blocks execution until an isolated starting state exists
- reset code and credentials appear only as references or as the documented formula
- workflow purposes are the Phase 8 record names (declared), not verified purposes

## Agent: Risks
- the fixture's current stored state is unknown
- AuthLab build identity is unresolved and the workflow records are unsealed
- regression baselines show consistency only

## Agent: Recommendations
- owner: decide how an isolated starting state would be established (a read-only snapshot before execution, a fresh instance, or an authorized reset with a recorded pre-state)
- owner: review the nine specification-backed cases and the two source deductions
