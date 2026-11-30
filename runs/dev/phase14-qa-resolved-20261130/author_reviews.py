#!/usr/bin/env python3
"""Agent-authored plan reviews (the words are the agent's: Claude read each plan, its findings and key cases). The generator only validates them and places them beside the deterministic findings.
Usage: author_reviews.py ROOT"""
import sys, json, os, hashlib
root = sys.argv[1]; R = "runs/dev/phase14-qa-resolved-20261130/"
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
# ---------------- AuthLab
d = "12-authlab-plan"; cs = plan(d); R_ = []
cb = [c for c in cs if c["kind"] == "state_changing_operation" and "Confirm booking" in c["title"]][0]; lo = [c for c in cs if c["kind"] == "state_changing_operation" and "'Logout'" in c["title"]][0]
de = [c for c in cs if c["kind"] == "form_input_candidate" and "inferred" in c["expectation_sources"]]
for f in f_(d, "STATE-CHANGE-NO-CLEANUP"): R_.append(resp(f["id"], "agrees", "Logout is the case without cleanup evidence. The contract documents no inverse of a logout beyond signing in again, which needs the registered account, so the plan cannot call it cleaned up. Confirm booking does carry a documented cleanup (Settings, Start over).", "owner: say whether a logout needs any cleanup (my reading: none, the session simply ends)"))
for f in f_(d, "LED-CANDIDATE-DOMINATES", "me.fixture.authlab"): R_.append(resp(f["id"], "adds_context", "Most offered AuthLab controls were never performed (Settings timeouts, registration, reset, new booking items). The contract has rows for several of them (register_ok, register_again, reset_ok, reset_fail, timeout_30); expectations for them were not derived in this pass because each needs its own mapping check, and none was invented.", "derive further specification records from the contract rows, with the same provenance rules"))
for f in f_(d, "NO-JOURNEY") + f_(d, "LED-CANDIDATE-DOMINATES", "me.fixture.netlab"): R_.append(resp(f["id"], "adds_context", "This finding is about the netlab fixture, which shares the model with AuthLab but is a different package with its own scope. It is outside the AuthLab review."))
for f in f_(d, "SEQUENCE-FRAGMENTS"): R_.append(resp(f["id"], "agrees", "The fragment is a single performed step; planning it per transition is right."))
R_ += [resp(cb["id"], "adds_context", "I mapped this single step to the last step of the documented booking workflow. The plan covers only that step, not the journey, because the booking workflow record is not an input of this model. Its expectation and cleanup are documentation-derived proposals."),
       resp(lo["id"], "adds_context", "Classified as possibly state-changing from the label wording only (a signal). The effect of a logout is a session end, which the contract documents; no stored data is expected to change.")]
for c in de: R_.append(resp(c["id"], "adds_context", "A source deduction, not a specification row: reviewable as a deduced intent, never counted as specification-backed."))
out[d] = {"summary": "AuthLab: 76 plan entries; 4 specification-backed (three recorded workflows and the booking step), 2 source deductions, 22 recorded regression baselines, 48 candidates with unknown expectations. Nothing is approved or authorized.",
          "workflow_selection": "Three recorded workflow records (login success, login failure, session expiry) are planned first; the three recorded sequences are whole-run chains and are not annotated workflows. The registration, reset, booking, logout and gated-navigation workflow records exist on disk but are not inputs of this model, so no journey was planned for them.",
          "test_design_decisions": ["expiry is planned as setup, login, elapsed-time condition, protected action and cleanup, with the free-text-declared links kept unverified", "wrong-format e-mail and empty password stay source deductions and keep their candidate kind", "the later Logout of the sibling workflow is shown, not used as cleanup"],
          "risks": ["regression baselines say the recorded runs behaved so, not that the behaviour is right", "AuthLab build identity is unresolved and the workflow records are unsealed"], "recommendations": ["add the existing AuthLab workflow records to a new model so booking, registration and reset become journeys", "ask the owner to review the four specification-backed cases and the two source deductions"], "responses": R_}
# ---------------- NIA
d = "20-nia-plan"; cs = plan(d); R_ = []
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
d = "32-wdio-plan"; cs = plan(d); R_ = []
for f in f_(d, "LED-HIGH-EXCLUSION"): R_.append(resp(f["id"], "adds_context", "Half of the action records say the action was not performed (destructive wording, budget, text input, state change). That is the explorer's policy at recording time; the plan lists them as excluded with their consequence and plans only what was performed.", "owner: decide whether the excluded controls should be explored under a scoped policy"))
for f in f_(d, "HISTORICAL-INCONSISTENCY"): R_.append(resp(f["id"], "agrees", "The old state record and action record disagree about one input; old records cannot be repaired, so the control stays excluded."))
for f in f_(d, "NOT-PERFORMED") + f_(d, "SEQUENCE-FRAGMENTS"): R_.append(resp(f["id"], "agrees", "Stated correctly; no further interpretation."))
out[d] = {"summary": "wdiodemoapp: 98 plan entries; 70 reviewable entries are recorded regression baselines (navigation and permission records), 28 are candidates. There is no workflow, network, contract or build identity input.",
          "workflow_selection": "No workflow record exists for this application. Ten recorded sequences of 3 to 5 steps (mostly tab navigation) are planned as sequences; they are not business workflows and I did not name any.",
          "test_design_decisions": ["permission cases come from the historical operation records and carry device, Android version (when recorded) and historical qualifications", "typed values of the old unredacted runs are withheld"],
          "risks": ["half of the transitions were never performed", "two of three runs are unsealed and no build identity exists"], "recommendations": ["owner: supply a specification or source for the application if specification-backed expectations are wanted"], "responses": R_}
for d, rv in out.items():
    rv.update({"schema": "me.qa-review/1", "author": "agent", "plan_test_cases_sha256": sha(d)})
    n = {"12-authlab-plan": "41-authlab-review-input.json", "20-nia-plan": "42-nia-review-input.json", "32-wdio-plan": "43-wdio-review-input.json"}[d]
    json.dump(rv, open(os.path.join(root, R, n), "w"), indent=1)
    print(d, len(rv["responses"]), "responses")
