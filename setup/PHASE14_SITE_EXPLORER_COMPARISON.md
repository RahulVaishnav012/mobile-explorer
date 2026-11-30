# Phase 14: comparison with the Site Explorer skill (read-only reference, 2026-11-30)

Source inspected read-only: `/home/kali/Desktop/Redops_V1/skill-execution-saas/vendor/skillmatrix/skills/site-explorer/` (SKILL.md, reference/claude-workflow.md = CW, workflow-flows.md = WF, coverage-ledger.md = CL, planning-coverage-controls.md = PCC, suite-self-validation.md = SSV, docs/05_Test_Planning_Engine.md = D, pipeline/plan.mjs = P, pipeline/generate.mjs = G, pipeline/lib.mjs = L). Nothing there was modified, executed or imported; ME has no dependency on it and the projects are not merged. It is a reference implementation, not authority over ME's approved scope. Line numbers are those reported by the reading; "REQ" = documented requirement only, "IMPL" = implemented in a script.

## 1. How Claude designs and reviews tests there
Claude owns exploration choices, interpretation, test design, code authoring and failure investigation; mechanical helpers "may not silently replace Claude's decisions" (CW:27-30, REQ). plan.mjs and generate.mjs are optional helpers; Claude must not inherit the scripted plan without reviewing its intent and evidence (SKILL:74-76, CW:247-248, REQ). Review has two layers: deterministic validation always runs first; the AI review is advisory, written by the executing agent (the skill has no model client), keeps measured fact, interpretation and recommendation apart, and may never remove, downgrade or rewrite a deterministic finding (PCC:90-160, CW:248-251, REQ; the block is written as `NOT_REQUESTED` for the agent to fill, P:1077-1079, IMPL).

## 2. What its scripts do mechanically (IMPL)
plan.mjs reads discovery and network inventories (P:35-51) and computes: smoke, presence, navigation (only from measured transitions), login, form and API cases, workflows chained over measured transitions (DFS, at most 4 steps, cap 40; P:506-546), the coverage ledger and six advisory warnings (P:871-1074). It throws on an unknown interaction kind (P:75-77) or an assertion without `derivedFrom`, `measuredValue`, `scope.route` or a boolean `requiresInteraction` (L:238-245), and halts when `unaccounted > 0` (P:930-933, 1098-1101). generate.mjs dispatches by interaction kind and throws rather than emit a simpler test (G:320-326, 526-529), stamps provenance on each assertion (G:333-335), and builds a perturbed twin of tests (negative controls) recording sampled fraction and non-perturbable cases (G:597-703). It does not re-validate the plan against the ledger (it trusts the plan).

## 3. Workflow planning
REQ (WF): workflows are planned before pages (WF:6-7); candidates come from what discovery saw (WF:56-61); each is `source: "inferred"` until executed and "a flow is never invented to fill a gap" (WF:77-83); each step asserts something observable that was measured (WF:89-106); steps are gated by structural write-intent, unknown meaning state-creating (WF:119-138); partial walks and UNAVAILABLE coverage are reported honestly (WF:169-188). IMPL (P): inferred chains with gated steps dropped and listed (P:557-602). ME adaptation: workflow records and recorded sequences (consecutive performed actions with state continuity) are planned first; no inferred candidate workflow is generated; a step without a measured outcome carries an explicit unknown assertion.

## 4. Assertion provenance
REQ (SSV:38-73): every assertion cites `derivedFrom`, `measuredValue` and `scope`; protocol invariants are the only exception. IMPL (L:238-245). The distinction regression-consistency versus specification-correctness is ONE sentence in CW:229-231 ("a reproduced baseline alone proves consistency, not business correctness") with no field or label (REQ, documentation only). ME adaptation: `review.authority` and `assertion_kind` make the distinction a stored field on every case and assertion.

## 5. Coverage accounting
REQ (CL:19-42, PCC:73-86): every discovered artifact ends in exactly one disposition with a closed-vocabulary reason; silent absence is a defect; tripwires are advisory. IMPL (P:90-109, 930-933, 1028-1074): per-population discovered, planned, excluded and unaccounted; `coverageTarget` stamps; HIGH_EXCLUSION_RATIO (0.8), POPULATION_UNTESTED, HIGH_UNUSED_RATIO (0.7), BULK_SINGLE_REASON (100), NO_WORKFLOW_EXERCISED, INTENT_DROP_CLUSTER. ME adaptation: a planning ledger with planning-stage dispositions (never tested or passed), unaccounted items and population-size mismatches as hard errors, evidence-based warnings with thresholds in the external rules file.

## 6. Preconditions, test data, cleanup, approval
REQ: workflows record preconditions and expected outcome (CW:225-228); synthetic data with cleanup for state-creating steps (WF:130); planning evidence is never approval, only an external grant is authority (P:27, 663, 1010-1020, IMPL as write permission and decision requests). IMPL records cleanup possibility only (`inverseEvidence`, `reversible`, `cleanupPossible`, P:746-749) and plans no cleanup. Documentation only: D "Plan Approval" (D:662, 1139), the fixture engine (D:1525-1571), risk scoring (D:912-972). ME already separates approval from authorization; it adds authority-scoped approval and per-case execution requirements.

## 7. Documentation-only or contradicted in the reference
Validation outcomes PASS/WARNING/FAIL and a plan validation engine (D:742-790, 1705-1750), scheduling and dependency planning (D:974-1411), the reset-then-assert step (D:2046-2049) are not in plan.mjs/generate.mjs. D:2060 "no caps" is contradicted by code caps (P:537, G:632), which are ledgered. These were not adopted.

## 8. What applies to ME, and what does not
| Principle | In ME |
|---|---|
| Agent owns design and review; scripts supply mechanics | `qa review`: an agent-authored `me.qa-review/1` beside deterministic `findings.json`; the generator validates, never writes the agent's words |
| Deterministic findings cannot be removed or downgraded | enforced: refused keys, original severity kept, every finding listed |
| Ledger with closed dispositions; unaccounted is a defect | `ledger.jsonl`; `check` fails on unaccounted or a population differing from the model |
| Warnings are data with thresholds, separate from errors | `findings.json` severities; thresholds in `qa-rules.generic.json` |
| Assertion contract (source, scope, trigger state, observable) | `assertions` on every case, per-step assertions or explicit unknown |
| Unknown is never assumed safe | possibly state-changing operations (a signal is enough); no signal is not proof of no change |
| Workflow-first, never invented | recorded workflows and recorded sequences; none inferred |
| Negative controls, binding, generated-code match | recorded as `phase15_must_verify`; NOT implemented here (Phase 15) |
Not copied: browser selectors, Playwright, origin and URL rules, discovery caps, landmark sampling, HTTP GET/non-GET write classification, CDP API replay, shell-route sampling. Belongs to Phase 15: executable binding, generation, perturbed-twin negative controls, sensitivity runs, session recovery. Three statements the owner stressed: a GET does not prove an action harmless (ME has no HTTP-method rule; a non-GET exchange is only one signal), no visible change does not prove no persistent change (stated on every no-signal transition), an inverse control does not prove restoration (every observed cleanup states what is not restored).
