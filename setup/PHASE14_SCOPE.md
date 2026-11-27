# Phase 14 scope and evidence: QA Test Planning

Status: **IN_PROGRESS** (approved 2026-11-27, DEC-129). Not marked COMPLETE: awaiting owner approval. Phase 15 not started. Backlog B1-B7 stays proposed and unscheduled.

## 1. What was built
`mobile-explorer/scripts/me_qa.py`; `me.py qa build|check|trace|query` (reference `mobile-explorer/reference/qa-planning.md`; parameters `setup/policies/qa-rules.generic.json`, schema me.qa-rules/1: English wording signals, generic input categories, secret-field patterns, priority weights and thresholds, confidence points, execution risk per capability). Offline and read-only; plans, not results; no device, host or network; protected evidence not opened; no credential, typed value or token copied. Output: `test-cases.jsonl`, `plan.md`, `coverage.json`, `evidence.jsonl`, `qa.json`, `build-info.json` in a NEW directory.
Expected results come from four separate sources (`specification_supplied`, `observed`, `inferred`, `unknown`); status `candidate` / `planned` / `ready_for_review` / `approved` (see section 5: ready for review is not approval, approval is not authorization); every case says `not_executed`; priority (P1-P3, factors, external weights), evidence confidence and execution risk are separate assessments.

## 2. Original roadmap requirement to implementation to validation
| Original requirement (roadmap, PHASE14_PROPOSAL.md section 4) | Implementation | Validation |
|---|---|---|
| Testable screens / transitions | Q1: one case per distinct recorded transition (duplicates reconciled on package, device, starting screen family, control, outcome, destination; distinct outcomes never merged); untested offered actions as candidates; skipped actions as coverage gaps | J1, J2; real: NIA 17 actions = 15 cases (occurrences sum 17), 49 candidates; fixtures 24 = 18, 28 candidates; independent `verify_qa.py` 0 differences |
| Forms / validation | Q2: recorded inputs as observed cases (value never stored); generic category candidates (external list) with unknown expectation; secret-looking fields flagged | J4 (canary and email not copied); real NIA 24, fixtures 30 candidates + 2 recorded inputs |
| Auth / session | Q3: recorded workflows, account by reference only; no workflow evidence = coverage gap | J7; real NIA 1, fixtures 3 workflow cases |
| Permission-dependent | Q4 from Phase 13 S4 facts (qualified review input): dialog observed / answered, configuration change, recorded states, behaviour candidates; per-operation authorization named; prompt-absent inspections reported as a gap | real permissions evidence: 36 cases (4 dialogs, 4 answers, 2 changes, 12 state records, 14 candidates); counts match S4 facts; none executed |
| Error / empty / network-failure | Q5: wording-signal candidates (signals, not confirmed errors), recorded error responses, network-failure candidates (timing-only and offline start) | J5; real NIA 7, fixtures 2 |
| Preconditions / data / actions / expected / cleanup | fixed fields on every case; cleanup from a specification or an inferred restore of a recorded state, otherwise explicit unknown | J7; check rejects unknown cleanup without what would resolve it |
| Risk prioritization | Q6: tier + factors + weights; confidence and execution risk separate | J6 (weights external; changing them leaves execution risk unchanged) |

## 3. Validation summary
Focused checks only: `tests/phase14/test_qa_offline.py` J1-J10 (10 passed; 14 mutations rejected by `check`); Phase 12 (18) and Phase 13 (16) regression passed. Real builds under `runs/dev/phase14-qa-20261127/`: `02-nia-qa` (96 cases), `03-fixtures-qa` (81), `05-permissions-qa` (36); each `qa check` ok with all evidence references resolved; rebuild of 02 identical apart from the label in qa.json and build-info.json; `verify_qa.py` re-derives counts directly from run directories. Superseded builds kept: `01-...-SUPERSEDED-stale-key`, `04-...-SUPERSEDED-no-absent-gap`.

## 4. Remaining gaps (stated, not hidden)
1. No real case is specification-backed: no owner expectations file exists, so every real case requires expectation review; no real case is `ready_for_review` or `approved` (unknown cleanup blocks them). The specification and approval paths are exercised only by synthetic tests.
2. Cleanup is unknown for most cases: recorded recovery information (Phase 2 and 10 records) is not imported.
3. Q4 has no NIA permission cases: the NIA surface holds no S4 facts; importing Phase 7 operation records into the model is backlog B7 (proposed, unscheduled).
4. Q3 covers only recorded workflows; unexplored screens remain coverage gaps.
5. Wording patterns are English only and are signals.
6. Plans and metadata can be sensitive; not claimed safe to share. Control labels are redacted with the existing redactor, which is heuristic.
7. Candidates are untested ideas, not defects; nothing was executed.

## 5. Follow-up (2026-11-27, DEC-130): outcome semantics, cleanup, specification input, permission input
Status stays IN_PROGRESS. Outputs: `runs/dev/phase14-qa-followup-20261127/` (the first-round outputs under `phase14-qa-20261127/` stay as history; they use the earlier status wording and the structural-outcome wording that this follow-up corrects).

| Owner item | Implementation | Evidence |
|---|---|---|
| 1 Outcome semantics | transition cases carry `outcome_semantics`: explorer state family, visible change (nearest captures, ambiguity and intervening-action guards), explorer action note and conflicts, workflow postconditions, storage association, expected behaviour; reconciliation includes before/after fingerprint layers; `check` rejects "nothing changed" wording | NOT FOLLOWING: A0002 and A0003 are two cases (labels NOT FOLLOWING -> FOLLOWING and back, read from captures C0004-C0007), both explorer `no_change`; the explorer's own note for A0003 says "ineffective" while the captures differ (conflict recorded); transition records compare a capture with itself; storage diff references both actions with causation not established; J11; independent raw-capture check |
| 2 Cleanup | QC1 inverse action in the same run, QC3 relationship-note undo records (package, run, workflow file bound), QC2 permission before state, specification cleanup; else unknown; no earlier-phase change was needed (the note is read directly like permission events) | NIA plan: 3 observed (the two toggle cases, the follow/bookmark workflow via nia-undo-bookmark and nia-undo-unfollow), 86 unknown; J12 (another package refused) |
| 3 Specification path | `provenance` on expectation records (sha256 re-verified), derivation label `fixture_specification_derived`, proposal status; status semantics separated; `execution_readiness` | 5 AuthLab cases (3 workflows, 2 form candidates) derived from expected-states.json, FIXTURE.md and FixtureModel.java; 5 ready_for_review, 0 approved, 0 authorized; J13; trace |
| 4 Permission input | Q4 scope now lists Android version (or "not recorded"), device, package, versions, time span; combined plan via a NEW model of the NIA inputs plus permission inventories and a surface report built with `--permission-event`; the NIA-only gap states what was missing | combined plan 125 = NIA 89 + permission 36 exactly (no NIA case changed); the NIA surface read 8 permission records, 0 sensitive, and no operation records were supplied |
| 5 Counts | `separate_counts`, `cases_overlapping_another_rule_or_case`, per-case `also_covered_by`, counts statement | NIA 16 transitions (17 actions), 1 workflow, 72 candidates, 21 gaps, 6 overlapping entries; independent count 0 differences; J14 |

Two further corrections found while doing this: editable-field text and labels are no longer read into plans (a field is named by its description or resource id), which also merged some form candidates (NIA 24 -> 16); a capture in the same second as an action makes the visible comparison not determinable instead of guessing.

### 5.1 Remaining gaps, split
Missing implementation: none known for the approved items; the visible comparison is limited by capture density (23 of 24 AuthLab and 6 of 17 NIA occurrences not determinable), which no code can fix. Unavailable owner input: no owner expectations or approvals exist (the 5 proposals are mine, unreviewed); cleanup is unknown for 86 of 89 NIA and 68 of 73 fixture cases; AuthLab build identity is unresolved and the workflow records are unsealed (conditions listed on every case); B7 (operation records in the Phase 12 model) stays proposed and unscheduled.
