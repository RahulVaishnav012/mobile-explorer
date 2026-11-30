#!/usr/bin/env python3
"""Agent-authored plan reviews (the words are the agent's: Claude read each plan, its findings and key cases). The generator only validates them and places them beside the deterministic findings.
Usage: author_reviews.py ROOT"""
import sys, json, os, hashlib
root = sys.argv[1]; R = "runs/dev/phase14-qa-gapfix-20261130/"
def plan(d): return [json.loads(l) for l in open(os.path.join(root, R, d, "test-cases.jsonl"))]
def finds(d): return json.load(open(os.path.join(root, R, d, "findings.json")))["findings"]
def sha(d): return hashlib.sha256(open(os.path.join(root, R, d, "test-cases.jsonl"), "rb").read()).hexdigest()
def f_(d, rule, pkg=None):
    return [f for f in finds(d) if f["rule"] == rule and (pkg is None or pkg in f["subject"] or pkg in f["statement"])]
def resp(t, stance, text, act=None):
    r = {"target": t, "stance": stance, "text": text}
    if act: r["proposed_action"] = act
    return r
out = {}
# ---------------- AuthLab (expanded inputs)
d = "31-authlab-plan"; cs = plan(d); R_ = []
wf = {c.get("category"): c for c in cs if c["kind"] == "workflow_replay"}
for f in f_(d, "STATE-CHANGE-NO-CLEANUP"): R_.append(resp(f["id"], "agrees", "The cases without cleanup evidence are single steps of the state-changing workflows (for example Add item, Settings controls) and the single Logout step; the workflows that carry a documented or source-derived cleanup list it with its effects. Nothing was invented for the others.", "owner: confirm which single steps need their own cleanup"))
for f in f_(d, "LED-CANDIDATE-DOMINATES"): R_.append(resp(f["id"], "adds_context", "Controls that were offered but never performed (timeout choices, Start over, Forget test account, several screens) have unknown expected results. The contract documents some of them (timeout_30, register_again, reset_fail) but no recorded run performed them, so no case exists to attach those rows to; none was invented."))
for f in f_(d, "UNSEALED-INPUTS"): R_.append(resp(f["id"], "adds_context", "The eight workflow records are not covered by an integrity record (their source runs are sealed). Every workflow case says so; the records cannot be sealed retrospectively.", "keep the qualification; a sealed re-recording would need new evidence"))
R_ += [resp(wf["registration"]["id"], "adds_context", "Execution is blocked on purpose: the documented starting condition (no account) is not established, and the only way to create it (Forget test account) would remove the account the other workflows use. A read-only snapshot taken during this round on the installed AuthLab (emulator-5556) shows no stored preference state; that measures the starting condition but does not establish isolation (nothing says no one else changes it)."),
       resp(wf["business_flow"]["id"], "adds_context", "Start over zeroes the global bookings counter and the draft; it is a broad reset, not the inverse of one booking, so the case is blocked until an isolated starting state is established. The booking and logout records come from one run but are separate records and are not joined."),
       resp(wf["password_reset"]["id"], "adds_context", "The restoring reset restores the password value, not the stored salt and hash; it needs an authorization for a credential change of the shared account. The reset code is computed from the documented formula at execution and appears nowhere in the plan."),
       resp(wf["logout"]["id"], "adds_context", "Logout is classified from a source statement and the label; the screen after logout is one of the recorded outcomes. Signing in again restores the condition but starts a new session."),
       resp(wf["navigation_gate"]["id"], "adds_context", "The gate case has no cleanup because the source's gate branch writes nothing; that is a source deduction, not a contract row.")]
import collections
_A = collections.Counter(c["review"]["authority"] for c in cs); _B = sum(1 for c in cs if c["execution_readiness"]["blocked"]); _SO = sum(1 for c in cs if c["kind"] == "specification_only_proposal")
out[d] = {"summary": f"AuthLab: {len(cs)} plan entries; authority: specification {_A['specification']} (eight recorded workflows, the booking step and {_SO} specification-only proposals), source deduction {_A['source_deduction']}, recorded regression baseline {_A['regression_baseline']}, none {_A['none']} (candidates with unknown expectations). {_B} cases are execution-blocked. Nothing is approved or authorized.",
          "workflow_selection": "All eight recorded AuthLab workflow records are planned (login success and failure, session expiry, registration, password reset, booking, logout with loss of access, gated navigation). They come from separate sessions and are not joined; dependencies (an account created in a separate session) are recorded as dependencies. Five recorded sequences are planned separately and are not business workflows.",
          "test_design_decisions": ["a broad cleanup (Start over, Forget test account) is stated with what else it affects, never presented as an exact inverse, and blocks execution until an isolated starting state exists", "reset code and credentials appear only as references or as the documented formula", "workflow purposes are the Phase 8 record names (declared), not verified purposes"],
          "risks": ["the fixture's current stored state is unknown", "AuthLab build identity is unresolved and the workflow records are unsealed", "regression baselines show consistency only"], "recommendations": ["owner: decide how an isolated starting state would be established (a read-only snapshot before execution, a fresh instance, or an authorized reset with a recorded pre-state)", "owner: review the nine specification-backed cases and the two source deductions"], "responses": R_}
# ---------------- NIA
d = "32-nia-plan"; cs = plan(d); R_ = []
for f in f_(d, "LED-HIGH-EXCLUSION"): R_.append(resp(f["id"], "adds_context", "The exclusions are explorer decisions recorded in the old runs (blocked external-link screens such as licenses and policy pages, budget skips and policy skips), not a plan choice. They leave those controls unplanned; the owner may decide whether that is acceptable for the application.", "owner: confirm the excluded controls need no planning, or authorize their exploration"))
for f in f_(d, "STATE-CHANGE-NO-CLEANUP"): R_.append(resp(f["id"], "agrees", "Two toggle cases and the follow-and-bookmark workflow have observed cleanup. The other follow, bookmark and Saved controls were performed in runs without a recorded restore, so their cleanup is genuinely unknown."))
for f in f_(d, "NO-JOURNEY") + f_(d, "LED-CANDIDATE-DOMINATES", "netlab"): R_.append(resp(f["id"], "adds_context", "This finding concerns the netlab fixture that shares the model; it is outside the Now in Android review."))
for f in f_(d, "SEQUENCE-FRAGMENTS"): R_.append(resp(f["id"], "agrees", "Short chains are planned per transition."))
nf = [c for c in cs if c["kind"] == "state_changing_operation" and "NOT FOLLOWING" in c["title"] and c["cleanup"]["source"] == "observed"]
for c in nf[:1]: R_.append(resp(c["id"], "adds_context", "The visible label changes while the explorer says no_change; the plan keeps both. The cleanup is the inverse control and restores the visible condition only."))
out[d] = {"summary": "Now in Android: 92 plan entries; all 20 reviewable entries are recorded regression baselines and 72 are candidates with unknown expectations. No specification or contract exists for this application in the inputs.",
          "workflow_selection": "The follow-bookmark-saved workflow record is planned with its undo records as observed cleanup; three recorded sequences (3 to 5 steps) are planned as sequences, not workflows.",
          "test_design_decisions": ["follow, bookmark and Saved controls are treated as possibly state-changing from structural or wording signals", "no business expectation was invented: baselines are labelled consistency only"],
          "risks": ["most offered controls are excluded or unperformed", "unseal and identity limits stay on every case"], "recommendations": ["owner: supply expected behaviour for the follow and bookmark journeys if business correctness is to be tested", "owner: decide about the excluded controls"], "responses": R_}
# ---------------- wdio
d = "33-wdio-plan"; cs = plan(d); R_ = []
for f in f_(d, "LED-HIGH-EXCLUSION"): R_.append(resp(f["id"], "adds_context", "Half of the action records say the action was not performed (destructive wording, budget, text input, state change). That is the explorer's policy at recording time; the plan lists them as excluded with their consequence and plans only what was performed.", "owner: decide whether the excluded controls should be explored under a scoped policy"))
for f in f_(d, "HISTORICAL-INCONSISTENCY"): R_.append(resp(f["id"], "agrees", "The old state record and action record disagree about one input; old records cannot be repaired, so the control stays excluded."))
for f in f_(d, "NOT-PERFORMED") + f_(d, "SEQUENCE-FRAGMENTS"): R_.append(resp(f["id"], "agrees", "Stated correctly; no further interpretation."))
out[d] = {"summary": "wdiodemoapp: 98 plan entries; 70 reviewable entries are recorded regression baselines (navigation and permission records), 28 are candidates. There is no workflow, network, contract or build identity input.",
          "workflow_selection": "No workflow record exists for this application. Ten recorded sequences of 3 to 5 steps (mostly tab navigation) are planned as sequences; they are not business workflows and I did not name any.",
          "test_design_decisions": ["permission cases come from the historical operation records and carry device, Android version (when recorded) and historical qualifications", "typed values of the old unredacted runs are withheld"],
          "risks": ["half of the transitions were never performed", "two of three runs are unsealed and no build identity exists"], "recommendations": ["owner: supply a specification or source for the application if specification-backed expectations are wanted"], "responses": R_}
for d, rv in out.items():
    rv.update({"schema": "me.qa-review/1", "author": "agent", "plan_test_cases_sha256": sha(d)})
    n = {"31-authlab-plan": "41-authlab-review-input.json", "32-nia-plan": "42-nia-review-input.json", "33-wdio-plan": "43-wdio-review-input.json"}[d]
    json.dump(rv, open(os.path.join(root, R, n), "w"), indent=1)
    print(d, len(rv["responses"]), "responses")
