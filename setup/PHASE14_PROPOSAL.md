# Proposal: Phase 14 QA Test Planning (PROPOSAL ONLY, awaiting owner approval; no code written)

Date: 2026-11-27. Status of Phase 14: `NOT_STARTED`. Application-independent, minimal skill, selectively loaded reference, future UI unspecified.

## 1. Original roadmap text (tracker, unchanged)
Objective: Structured QA plans from discovered states/workflows. Scope: testable screens/transitions; forms/validation; auth/session; permission-dependent; error/empty/network-failure; preconditions/data/actions/expected/cleanup; risk prioritization; source-state/evidence links. Dependencies: Phases 3 and 8. Acceptance: reviewable, traceable QA plans from the application model. Validation: reviewer traces each test to source state/evidence. Evidence: `qa/`.

## 2. Objective in simple words
Turn what ME has already seen (screens, the actions between them, recorded workflows such as login) into a written test plan that a QA reviewer can read, challenge and trace back to the exact screens and evidence it came from. The plan says WHAT to test, with which preconditions, data, steps, expected result and cleanup, and how important it is. It does not run anything: running tests is Phase 15.

## 3. What will be built and how it will be used
A derived, offline, read-only plan builder over a Phase 12 model and the evidence it references (same pattern as Phase 13): `me.py qa build|check|trace|query`, writing a NEW directory `qa/` with `test-cases.jsonl` (structured), `plan.md` (readable), `coverage.json` (what could NOT be planned and why), `evidence.jsonl`, `qa.json`, `build-info.json`. A reviewer reads `plan.md`, runs `qa trace --id T-...` to see the source states, actions, workflow steps and evidence behind a test, accepts or rejects it; Phase 15 will later consume accepted cases to generate and execute tests. Tests are plans, not results.
Key rule: an expected result is never invented. Each case states where its expectation comes from: `observed` (a recorded postcondition or outcome of a performed sequence), `inferred` (from a documented rule over recorded screen structure), or `unknown` (no evidence: the owner or a specification must supply it). A candidate test with an unknown expectation is labelled a candidate and is never presented as a verified check.

## 4. Requirement to implementation mapping
| Roadmap item | Implementation (rule id) | Evidence it rests on |
|---|---|---|
| Testable screens / transitions | Q1: one navigation case per recorded transition (action from state A leads to state B, outcome class); Q1c: pending and skipped candidate actions listed as untested candidates, never as covered | states, transitions, actions, traversal edges and frontier |
| Forms / validation | Q2: a case per form screen (editable fields recorded on a state): the recorded input and its observed outcome become the observed case; generic input categories (empty, over-long, special characters, format) are candidates with `unknown` expectation | states (editable elements), recorded input actions, workflow steps; values never stored |
| Auth / session | Q3: cases from Phase 8 workflows (login, failure, logout, registration, reset, session expiry): preconditions, steps, observed postconditions, gates; account by reference only | workflow records, gates (inferred by Phase 8), replay plan |
| Permission-dependent | Q4: cases for features whose evidence includes a permission prompt or recorded permission state (grant, deny, revoke); each requires authorization at execution time and names it | permission inventories and prompt records (Phase 7), Phase 13 S4 facts |
| Error / empty / network-failure | Q5: cases for screens recorded with error, empty or loading wording (generic English signals in an external file), failed exchanges recorded by Phase 9, and network-failure scenarios as candidates (expectation unknown unless observed) | states, network records, failure classes |
| Preconditions / data / actions / expected / cleanup | fixed fields on every case; cleanup only from recorded recovery information (backup, reset, persistence findings), otherwise `unknown` | workflows, Phase 2 and 10 records |
| Risk prioritization | Q6: tier P1 to P3 from stated evidence factors (below) plus owner weights in an external policy file; the factors are listed on each case | model, surface report |
| Source-state / evidence links | `trace` on every case: state, action, workflow step and model ids, evidence references with seal status, identity qualifications, coverage limits | Phase 12 model, evidence resolver |
| Reviewable, traceable plans | `plan.md`, `qa trace`, `coverage.json` | validation below |

Risk factors (evidence-based, never a guessed business value): the path was performed versus only a candidate; involves authentication or session; involves a permission; depends on a network endpoint; changes persistent storage; a Phase 13 concern hypothesis is linked to the same entry point (as a reason to test carefully, never as a vulnerability); the expectation is observed, inferred or unknown (unknown lowers confidence, not priority); evidence is sealed or unsealed; identity is verified, inferred or unverified.

## 5. Existing components to reuse (none changed)
Phase 12 model (`load_model`, `trace`, evidence resolution and seals, state, action, workflow, endpoint, permission, storage entities); Phase 3/4 state and transition records (elements with `editable`, candidate action dispositions done, pending and skipped, traversal edges and frontier); Phase 8 workflows (`workflow plan` replay checklists, postconditions, gates, redaction, scoped account policy); Phase 7 permission records and Phase 13 S4 facts; Phase 9 network records and failure classes; Phase 10 storage findings; Phase 13 surface report as a risk input; `me_redact` for copied text; `me_report` integrity; external policy files under `setup/policies/` (generic only).
Real inputs available now: Now in Android (3 states in the selected run, 13 pending candidate actions, no editable field), authlab (6 states, 4 editable fields, 7 edges, 17 pending candidates, 10 workflow records: login, failure, reset, registration, session expiry, logout), netlab (1 state, 3 editable fields, 8 pending), statelab, and the Phase 7 permission flows.

## 6. Proposed files and interfaces
New: `mobile-explorer/scripts/me_qa.py` (about 800 to 1,000 lines: rules Q1 to Q6, test-case records, risk tiers, plan writer, checker); `setup/policies/qa-rules.generic.json` (generic parameters: error, empty and loading wording signals in English, generic input categories, risk factor weights; no application names); `mobile-explorer/reference/qa-planning.md` (about 40 lines); `tests/phase14/test_qa_offline.py`; `setup/PHASE14_SCOPE.md`.
Changed: `me.py` (a `qa` command group); `reference/INDEX.md` (one row); `SKILL.md` (a merged row, still 100 lines); `tests/run_offline.py`; logs, changelog, tracker. Not changed: the Phase 12 builder, Phase 13 and every earlier phase.
Interface: `qa build --model DIR --root ROOT --out NEWDIR [--rules FILE] [--expectations FILE] [--surface DIR]`; `qa check --qa DIR [--root ROOT] [--model DIR]`; `qa trace --qa DIR --root ROOT --id ID`; `qa query --qa DIR [--rule Q1..Q6] [--expectation observed|inferred|unknown] [--tier P1..P3] [--kind K]`. A test case record: id, rule, kind (observed case or candidate), title in plain words, preconditions, data (synthetic markers and references only), steps (action, control, state before), expected result with its source class, cleanup with its source, priority tier with factors, required authorization at execution, evidence references, identity and seal qualifications, limitations, what evidence would resolve an unknown.

## 7. Evidence and authorization requirements
- The planning core is offline and read-only on existing evidence: no device, host, network or application involvement, no new collection, protected evidence never opened. Only the named evidence directories are read.
- No credentials, typed values, tokens or personal data are copied: accounts are references, typed values stay synthetic markers or references (as in Phase 8), screen text copied into a case is limited to control labels and passes `me_redact`; raw run evidence stays sensitive and the plan needs privacy review before sharing.
- Executing any case is Phase 15 and will need your per-run authorization: the app and device, the test account and data, permission changes, network manipulation, cleanup and recovery. Each case states what it would need.
- An optional `--expectations FILE` lets the owner supply expected results from a specification (reference only, never inferred by ME); without it, expectations are observed, inferred or unknown.

## 8. Focused validation plan
1. Synthetic mini-models for Q1 to Q6 with designed expectations; mutants that must fail `check`: a case without trace, an invented expectation presented as observed, an `inferred` or `unknown` expectation labelled `observed`, a pending candidate presented as covered, a copied credential or typed value, a case without cleanup source, a priority without factors.
2. Existing controlled fixtures (authlab for forms, auth and session; netlab for network and error cases; statelab for storage and state) to confirm each rule fires only where the design says; no new capture.
3. Real Now in Android model: independent comparison of counts (transitions versus traversal edges, editable fields, workflows, pending candidates versus listed untested candidates, permission-dependent items) and a reviewer-style trace of EVERY case to its source state and evidence with an independent script (the roadmap's validation).
4. Misleading cases: unexplored or pending areas are not planned as covered; a screen with no recorded outcome gets an unknown expectation; an unsealed workflow is visibly unsealed; weak identity stays qualified; a candidate negative test is never labelled observed; "no coverage gaps" is never claimed.
5. Determinism, application isolation, privacy lint, suite `qa`; no live tests, no broad campaign.

## 9. Decisions needed from you
1. Expected results: only observed, inferred by a documented rule, or unknown (recommended), plus an optional owner-supplied expectations file for specification-based results. Agreed?
2. Candidate negative and boundary tests (generic input categories, network failure): include as clearly labelled candidates with unknown expectation (recommended), or exclude them?
3. Risk prioritization: three tiers from the stated evidence factors with owner weights in an external file (recommended), or a different scheme?
4. Case format: structured JSON plus Markdown with plain Given / When / Then wording, tool-neutral (recommended); the executable form is left to Phase 15. Agreed?
5. Inputs for validation: the Phase 12 Now in Android model, the three controlled fixtures and the Phase 7 permission flows (recommended)?
6. Error, empty and loading screen detection from generic English wording in an external signals file (recommended; English only, per the language scope), acceptable?
7. Should permission-dependent and network-failure cases be planned now, marked as needing future authorization to execute (recommended)?
8. May the Phase 13 surface report be used only as a risk input (a linked hypothesis raises care, never claims a vulnerability)?
9. The backlog (B1 to B7) stays proposed and unscheduled unless you decide otherwise; Phase 14 findings will inherit the identity and sealing limits.
