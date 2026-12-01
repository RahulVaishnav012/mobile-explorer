# Phase 15 proposal: QA Test Generation + Execution (PROPOSAL ONLY, 2026-12-01; no code, nothing approved)

Source: the roadmap in `MOBILE_EXPLORER_PROGRESS.md` section E, "PHASE 15 — QA Test Generation + Execution". Objective: "Generate and execute automated QA tests; report outcomes." Scope: tests using the selected engine; stable selectors; setup/teardown/assertions; execute on the designated device; pass/fail/blocked/inconclusive; failure screenshots/logs; flaky/environment failure identification; link to plans/states; controlled data and cleanup. Dependencies: Phase 14, reliable execution, Phase 0 engine selection. Acceptance: a representative generated suite executes with reproducible results and evidence. Validation: repeated suite runs; compare results. Evidence: `qa/`, `reports/`.

## 1. Objective in simple words
Take the plan cases the owner has reviewed and approved, turn each into a small test that can be run on the designated emulator, run it only when the owner has authorized that run, and say for each case whether it passed, failed, was blocked or was inconclusive, with the evidence and a check that the app was left as expected. Run the same suite again and compare.

## 2. What is built and how it consumes Phase 14
- Input: a Phase 14 plan directory (`test-cases.jsonl`, model, evidence), an approvals file (`me.qa-approvals/1`: the owner's approval of named cases) and a NEW run authorization file (`me.qa-run-authorization/1`: app, device serial and AVD, package, expected build identity, case ids, account references, whether state-changing steps, cleanup, permission operations or network changes are allowed). A case with status other than `approved`, or without authorization for what it needs (`future_execution_authorization`), is not compiled.
- Step 1, compile (offline, deterministic): each approved case becomes an executable spec (`me.qa-exec/1`): ordered steps, control identity from the plan's control binding, preconditions, assertions, cleanup, and the hash of the plan case it came from (the generated-code-match principle without browser code: a spec whose plan hash differs is refused). Cases whose expectation is unknown compile as observation-only and can never pass or fail.
- Step 2, run (live): preflight, bind, execute, assert, clean up, verify cleanup, classify, report.
- Step 3, report: a simple report plus structured results linked back to plan case ids, states and evidence (the reviewer can trace result -> spec -> plan case -> source state).

## 3. Requirement to implementation
| Roadmap requirement | Implementation |
|---|---|
| Tests using the selected engine | Appium + UiAutomator2 (ADR-ME-014) through the existing engine layer |
| Stable selectors | binding by recorded class, label, resource id and family context with a uniqueness check at run time; ambiguity or absence = `blocked`, never a guess (locator healing is Phase 16) |
| Setup/teardown/assertions | per-case preconditions verified before any action; assertions from the plan's assertion contracts; cleanup per Phase 14 cleanup class, verified |
| Designated device | run authorization names serial and AVD; the lock and identity binding already used by the runner |
| pass/fail/blocked/inconclusive | section 6 |
| Failure screenshots/logs | existing recorder captures, device logcat, step records, all in the run directory |
| Flaky/environment failure identification | repeat comparison and failure classes (section 6) |
| Link to plans/states | each result carries plan case id, model refs, capture ids |
| Controlled data and cleanup | data only by environment reference, per-case cleanup with measured restoration levels (account level, file level, system state reported separately) |
| Acceptance: reproducible suite | representative suites run repeatedly and compared (section 9) |

## 4. Agent versus script
Scripts decide: compile, preflight, binding, step execution, assertion evaluation, classification, cleanup verification, reporting, integrity. The agent never decides a verdict. The agent (with the owner) reviews and approves plans, prepares authorization files, reads screenshots for blocked or inconclusive triage, and writes review notes next to the results. Agent-led binding assistance and recovery stay out of Phase 15 (Phase 16).

## 5. Engine choice and reuse
Appium + UiAutomator2 stays the engine (Maestro and Mobile MCP stay installed, untouched; they are compared later in Phase 19). Reuse: `me_runner` (host, lock, identity), `me_lifecycle` (launch/stop with the verified-stop rule; no reset, backup or reinstall in Phase 15), `engine_appium`/`ui_appium`, `me_capture` (before/after capture ids, age, pre-action observation), `me_state` (fingerprints, families), the agent session mechanics and policies (input by reference, account flows, scoped control exceptions), `me_storage` and `agent snapshot` (cleanup and effect measurement, never causal), `me_privacy`/`me_redact`, `me_report` integrity, `me_workflow`, and `me_qa trace`.

## 6. Preconditions, binding, assertions, cleanup, classification
- Preconditions (all before the first action): device and AVD match; package installed and build identity matches the plan's build link (a difference is reported and blocks unless the authorization allows it); starting screen family and authentication state; storage state where the plan names one (read-only snapshot); data references resolvable (never read or printed).
- Control binding: observe, require the plan's family, find exactly one matching control, record the binding evidence.
- Assertions: specification and source-deduction expectations assert visible texts or state; observed baselines assert regression consistency only (stated as such, not correctness); unknown expectation = no assertion. A delayed after-capture is a later state, and fingerprint equality is structural; both are stated in results.
- Cleanup: only when authorized; verified by visible effect and storage measurement; restoration reported per level; a failed cleanup keeps all evidence, blocks dependent cases and uses no destructive fallback.
- Outcomes: `pass` (preconditions verified, step delivered, every assertion held), `fail` (valid observation, assertion did not hold), `blocked` (precondition, binding, authorization or prerequisite not met before any state-changing action), `inconclusive` (ran, evidence insufficient: no expectation, uncertain delivery, conflicting or delayed observation). Each result also has `failure_class`: `application` (normal failure), `infrastructure` (host link, Appium, device offline, lock lost, unverified stop), `test_defect` (spec does not match plan or source evidence, binding contradicts the plan, assertion fails on the recorded baseline itself), `flaky` (same verified preconditions, different results across repeats). Infrastructure failures before the first state-changing step may be re-run once; a delivered or unknown-delivery action is never repeated.

## 7. Sensitivity and negative controls without app changes
Only the test is perturbed, never the app: (a) offline mutation: change an expected text or swap captures from another screen and require the evaluator to fail; (b) live wrong-expectation twin: run a deliberately wrong assertion variant of an approved navigation case against the unchanged app and require `fail`; (c) cross-screen twin: evaluate screen A's assertions on screen B (an existing different tab) and require `fail`; (d) simulated-engine fault injection for infrastructure classification. No app rebuild, patch or fixture change is proposed.

## 8. Authorization and privacy
A per-run authorization is required (section 2); state-changing steps, cleanup, permission operations and network changes each need their own entry; credentials only by environment reference and never read by me; owner approval and run authorization stay separate. Outputs go to new owner-only directories, every file is privacy-scanned, typed values never appear, raw screenshots stay sensitive source evidence, and credential paths are tested with canaries.

## 9. Focused multi-app validation plan
Offline first: compile, refusal and classification tests; replay-based assertion and negative-control tests on recorded captures. Live, existing authorized apps, owner-approved cases only: AuthLab (navigation cases and, only if you approve it, one state-changing registration case with measured cleanup), Now in Android and wdiodemoapp (the recorded tap-only navigation cases). Each suite is run twice and compared; one live negative control per app. Per app I will report existing evidence, new live runs, capabilities exercised, unavailable and untested, as before.

## 10. Proposed files
`scripts/me_testgen.py` (compile and spec check), `scripts/me_testrun.py` (preflight, bind, run, assert, clean up, classify, report), `me.py qa generate|spec-check|run|report`, `reference/qa-execution.md` (one reference, loaded on demand), a single routing line in `SKILL.md` (kept at or below 100 lines), `setup/policies/qa-execution-rules.generic.json`, `setup/policies/qa-run-authorization.example.json`, `tests/phase15/test_exec_offline.py`, `setup/PHASE15_SCOPE.md`. Nothing target-specific in the skill; UI unspecified.

## 11. Decisions needed from the owner
1. Executable form: declarative spec plus ME interpreter (recommended) or generated Appium code files, or both.
2. Confirm only owner-approved cases compile, with a separate run authorization file.
3. Confirm the four outcomes plus `failure_class`, and that unknown-expectation cases are `inconclusive`, never `pass`.
4. Retry limit for Phase 15: infrastructure only, before the first state-changing step (rest in Phase 16).
5. Approve the negative-control approach (section 7) with no app or fixture modification.
6. Choose the validation cases and tell me which you approve (I will not approve any); include the AuthLab registration case or not.
7. Cleanup policy: execute only when authorized, report restoration levels, stop on failure.
8. Defer agent-led binding assistance to Phase 16 (recommended).
