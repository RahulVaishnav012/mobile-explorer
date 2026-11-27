# QA planning layer (Phase 14)

An offline layer over a Phase 12 model and the evidence it references. It writes PLANS: tool-neutral test cases for review. It never executes a test, touches a device, host or network, opens protected evidence, or copies a credential, typed value, token or personal content. No UI is assumed. Output goes to a NEW directory.

## Commands (`me.py qa ...`)
- `build --model MODELDIR --root ROOT --out NEWDIR [--rules FILE] [--surface DIR] [--expectations FILE] [--approvals FILE] [--cleanup-note FILE ...] [--label L]`. `--cleanup-note`: an EXISTING `me.workflow-relationship-note/1` whose later undo-named records (same package, workflow files present) may serve as bound, observed cleanup. Permission cases need a surface report: build it with the existing `surface build --permission-event ...` (and, for one combined plan, a NEW model built from the NIA inputs plus the permission inventories).
- `check --qa DIR [--root ROOT] [--model MODELDIR] [--no-evidence]`: consistency and evidence re-resolution; exit 70 on a problem. "ok" does not mean the plan is complete or correct.
- `trace --qa DIR --root ROOT --id ID`: a case or coverage gap back to its evidence, expectation sources, qualifications and blockers.
- `query --qa DIR [--rule Q1..Q5] [--status S] [--expectation SRC] [--tier P] [--kind K] [--review yes|no] [--confidence L] [--risk L] [--package P] [--limit N]`

## Expected results come from four separate sources
`specification_supplied` (an explicit owner or specification reference from `--expectations`, a `me.qa-expectations/1` file whose records need `expected`, `source_reference` and a `case_id` or `match`), `observed` (behaviour recorded in evidence; NOT automatically correct product behaviour and not specification-backed), `inferred` (a documented rule and premises), `unknown` (no supported expectation; says what would resolve it). They are never converted into one another. A case without a specification reference is flagged `expectation_review.required`.

## Status (three different things)
`candidate`: no supported expectation, or an untested idea. `planned`: an observed or inferred expectation only; it needs a specification-supplied expectation before a human can review it. `ready_for_review`: a specification-supplied expectation is attached (owner, or a proposal that ME derived from a fixture's documented contract and that is not owner-reviewed); a human can review it; open `approval_conditions` (unknown cleanup, unsealed evidence, qualified identity, unreviewed proposal) are listed, not hidden. `approved`: only by an explicit `me.qa-approvals/1` record (`approved_by`, `reference`) for a ready case; it approves the plan and its expectation. `execution_readiness` is always `authorized: false`, `ready_for_execution: false`: an approved plan is not an authorization to execute anything. Every case says `not_executed`.

## Expectation provenance
A record of `me.qa-expectations/1` may carry `provenance` (derivation label, `proposal_status`, files with sha256 and locator, mapping basis, who derived it). Files are re-hashed at build; a mismatch refuses the record and reports a gap. An observed outcome is never relabelled as specification.

## Outcome semantics (Q1)
A transition case keeps apart: the explorer's state-family classification (`no_change` is structural, not a statement that nothing changed), the visible control/text change between the nearest captures before and after the action (`not_determinable` when capture seconds are ambiguous or other actions intervene), the explorer's own action note (and any conflict with the captures), workflow postconditions (of the whole sequence), storage diff references (declared, causation not established) and the expected application behaviour (unknown unless specified). Reconciliation also requires identical before/after fingerprint layers, so opposite toggles stay two cases.

## Cleanup
Only from evidence bound to package, run scope and starting condition: QC1 an inverse recorded action of the same control in the same run (visible condition only), QC2 the recorded before state of a permission operation, QC3 an undo sequence listed by a supplied relationship note, or a specification record. Otherwise explicit unknown. Navigation recovery is never treated as undoing a persistent change; typing is never replayed.

## Rules
Q1 recorded transitions (genuine duplicates reconciled on package, device, starting screen family, control, outcome and destination; distinct outcomes never merged) and untested candidate actions; skipped actions are gaps. Q2 editable fields: recorded inputs, plus generic category candidates (external list) with unknown expectations. Q3 recorded workflows. Q4 permission-dependent cases from Phase 13 S4 facts (qualified review input; future per-operation authorization required). Q5 wording signals (English patterns are signals, not confirmed errors), recorded error responses, network-failure candidates. Q6 priority P1-P3 from external weights and thresholds (factors shown), evidence confidence, execution risk (from required capabilities): three separate assessments.

## Every case carries
Given/when/then, test-data references (never values), expected results with source, cleanup (source or explicit unknown), required capabilities, future execution authorization, evidence references with seal status, scope (package, device, runs, build links, occurrences), qualifications, limitations, resolving evidence. Phase 13 hypotheses appear only as `linked_review_inputs` (raise care, not proof).

## Files
`test-cases.jsonl`, `plan.md`, `coverage.json` (unexplored, excluded, unused and unsupported areas), `evidence.jsonl`, `qa.json`, `build-info.json`. Parameters: `setup/policies/qa-rules.generic.json`. Plans and metadata can be sensitive: not claimed safe to share.

## Limits
Absence of a case is not absence of a behaviour; candidates rest on offered but unperformed actions or generic categories, not on observed defects.
