#!/usr/bin/env python3
"""Derive PROPOSED expectation records and explicit link records for AuthLab from its documented contract, its inspected source and its recorded runs. ME-authored proposals, not owner-reviewed.
Specification-backed: only what expected-states.json / FIXTURE.md state. Source deductions are written as basis=source_deduction (they become 'inferred', never 'specification_supplied').
Observed outcomes are used only to CHECK that a case corresponds to a contract transition. Usage: derive_authlab_inputs.py BASELINE_QA_DIR ROOT OUT_DIR"""
import sys, json, os, hashlib, re, datetime
qa, root, out = sys.argv[1:4]
FX = "runs/dev/phase8-fixture-20261113/"; WF = "runs/dev/phase8-validation-20261113/live/"
def sha(p): return hashlib.sha256(open(os.path.join(root, p), "rb").read()).hexdigest()
exp = json.load(open(os.path.join(root, FX + "expected-states.json"))); T = {t["id"]: (i, t) for i, t in enumerate(exp["transitions"])}; S = exp["states"]
SRC = FX + "source/me/fixture/authlab/FixtureModel.java"; DOC = FX + "FIXTURE.md"; CON = FX + "expected-states.json"
java = open(os.path.join(root, SRC)).read().splitlines()
def line(pat):
    for i, l in enumerate(java, 1):
        if re.search(pat, l): return i
    raise SystemExit("not found: " + pat)
LL = line(r"void login\(String email"); LR = line(r"void register\(String email")
def prov(files, basis, derivation="fixture_specification_derived"):
    return {"derivation": derivation, "proposal_status": "proposed_not_owner_reviewed", "derived_by": "ME (Claude); a proposal, not reviewed by the owner", "files": [{"path": p, "sha256": sha(p), "locator": l} for p, l in files], "mapping_basis": basis}
cases = [json.loads(l) for l in open(os.path.join(qa, "test-cases.jsonl"))]
evs = {e["id"]: e for e in (json.loads(l) for l in open(os.path.join(qa, "evidence.jsonl")))}
def doc_of(ref): return json.load(open(os.path.join(root, evs[ref["e"]]["file"])))
recs, log = [], []
MAP = {"login": ("login_ok", ["tap 'Login'"], {"tap 'Login'": "login"}, 2), "auth_failure": ("login_fail", ["tap 'Login'"], {"tap 'Login'": "login"}, 2), "session_expiry": ("expiry", ["tap 'Login'", "tap 'My bookings'"], {"tap 'Login'": "login", "tap 'My bookings'": "protected_action"}, 2)}
wfdoc = lambda name: json.load(open(os.path.join(root, WF + "workflows/" + name + "/workflow.json")))
def times(run, a1, a2):
    acts = {}
    for l in open(os.path.join(root, WF + "runs/" + run + "/actions/actions.jsonl")):
        a = json.loads(l); acts[a["id"]] = a
    f = lambda t: datetime.datetime.strptime(t, "%Y-%m-%dT%H:%M:%S%z")
    return acts[a1]["t"][11:19], acts[a2]["t"][11:19], int((f(acts[a2]["t"]) - f(acts[a1]["t"])).total_seconds())
for c in cases:
    if c["kind"] != "workflow_replay" or c["scope"]["package"] != "me.fixture.authlab" or c.get("category") not in MAP: continue
    tid, labels, roles, n_in = MAP[c["category"]]; steps = " ".join(c["when"])
    if not all(l in steps for l in labels) or sum(1 for x in c["step_plan"] if x["text"].startswith("input into the field")) != n_in:
        log.append(f"{c['id']}: NOT mapped"); continue
    i, t = T[tid]; vis = "; ".join(t.get("postcondition_visible") or []); absn = "; ".join(t.get("postcondition_absent") or [])
    r = {"id": f"AL-{tid}", "case_id": c["id"], "basis": "specification", "expected": f"Contract transition '{tid}' ({t['event']}): the application shows {vis}" + (f" and does not show {absn}" if absn else "") + ".",
         "source_reference": f"{CON} transitions[{i}] id '{tid}'; {DOC} Behavior table",
         "starting_conditions": [{"text": "the application starts on the signed-out home screen (contract state HOME_SIGNED_OUT) with the test account registered", "basis": "documented_contract", "reference": f"{CON} transitions[{i}] from '{t['from']}'; {DOC} Account row"},
                                 {"text": "an approved test account is used by reference", "basis": "documented_contract", "reference": f"{DOC} External configuration", "compare_to": {"workflow_field": "account.approved", "equals": True}}],
         "step_roles": roles, "provenance": prov([(CON, f"json:/transitions/{i}"), (DOC, "Behavior table"), (SRC, f"lines {LL}-{LL+6} (login)")], f"workflow kind '{c['category']}' and its recorded step labels {labels} correspond to contract transition '{tid}'; mapped by me")}
    if tid == "login_ok":
        r.update({"cleanup": "tap Logout: the contract's logout transition ends the session ('You have been logged out'); the registered test account stays (only 'Forget test account' removes it)", "cleanup_basis": "specification", "cleanup_reference": f"{CON} transitions[{T['logout'][0]}] id 'logout'; {DOC} Start conditions", "cleanup_applies_when": "package me.fixture.authlab 1.0 (1), signed in after the login step"})
    if tid == "login_fail":
        r.update({"cleanup": "no cleanup required: a refused login stores nothing", "cleanup_kind": "no_cleanup_required", "cleanup_basis": "source_deduction", "cleanup_rule": "R-src2: a code path that writes no stored value leaves nothing to restore",
                  "cleanup_conditions": ["the start is the signed-out home screen with no session", "the test account is registered", "the failure path of login() sets only the message and the screen (FixtureModel.java lines %d-%d)" % (LL, LL + 6)],
                  "cleanup_premises": [f"{SRC} lines {LL}-{LL+6}: the failure branch assigns message and screen, no st.put or st.remove"], "cleanup_applies_when": "package me.fixture.authlab 1.0 (1), account registered, no session"})
    if tid == "expiry":
        run = "me-20261113T050830-378c27be"; a, b, secs = times(run, "A0006", "A0007")
        r["starting_conditions"].append({"text": "the session timeout T is a short configured value (the recorded scenario used 'Timeout 30 seconds', set in Settings)", "basis": "documented_contract", "reference": f"{CON} transitions[{T['expiry'][0]}] from 'HOME_SIGNED_IN with timeout T seconds'; transitions[{T['timeout_30'][0]}] id 'timeout_30'"})
        r["inserted_steps"] = [{"before": "tap 'My bookings'", "role": "elapsed_condition", "text": f"wait until more than T seconds have passed since the login (the session is checked on every event; recorded run: login step at {a}, protected action at {b}, {secs} s later, with T = 30 s)", "reference": f"{CON} transitions[{T['expiry'][0]}]; {WF}runs/{run}/actions/actions.jsonl"}]
        r.update({"cleanup": "set the timeout back to the documented default of 600 seconds in Settings (the session has already ended by expiry)", "cleanup_basis": "specification", "cleanup_reference": f"{DOC} Session expiry row (default 600; Settings)", "cleanup_applies_when": "package me.fixture.authlab 1.0 (1), after a short timeout was configured"})
    recs.append(r); log.append(f"{c['id']}: mapped to {tid}")
# the state-changing business step: Confirm booking (specification-backed for the documented workflow; the single step is mapped by me)
LB = line(r"void confirmBooking\(\)")
bf_i, bf = T["booking_flow"]
for c in cases:
    if c["kind"] == "state_changing_operation" and c["scope"]["package"] == "me.fixture.authlab" and "tap 'Confirm booking'" in c["title"]:
        recs.append({"id": "AL-booking_confirm", "case_id": c["id"], "basis": "specification",
                     "expected": "With the signed-in test account on the New booking screen, at least one item added and no booking placed yet, tapping Confirm booking shows 'Booking confirmed: 1001', 'Bookings placed: 1' and the list line 'Booking 1001: confirmed' (the booking number is 1000 plus the number of bookings placed).",
                     "source_reference": f"{CON} transitions[{bf_i}] id 'booking_flow' (last step of the documented workflow); {DOC} Workflow row; {SRC} lines {LB}-{LB+5}",
                     "starting_conditions": [{"text": "the test account is signed in and the New booking screen is shown with at least one item added (Confirm booking with an empty draft is refused)", "basis": "documented_contract", "reference": f"{DOC} Workflow row ('needs at least one item')"},
                                             {"text": "no booking has been placed since the last 'Start over' (so the booking number is 1001)", "basis": "documented_contract", "reference": f"{CON} transitions[{bf_i}] note"}],
                     "state_change_declared": {"text": f"Confirm booking increments the stored bookings counter and clears the draft (FixtureModel.confirmBooking, lines {LB}-{LB+5}); the contract names 'Start over' as the way back to 0 placed", "reference": f"{SRC} lines {LB}-{LB+5}; {CON} transitions[{bf_i}] note"},
                     "cleanup": "Settings, tap 'Start over': the documented start condition zeroes the bookings ('Bookings start over: 0 placed'); the registered test account stays", "cleanup_basis": "specification", "cleanup_reference": f"{DOC} Start conditions row; {CON} transitions[{bf_i}] note",
                     "cleanup_applies_when": "package me.fixture.authlab 1.0 (1), after a booking was confirmed", "provenance": prov([(CON, f"json:/transitions/{bf_i}"), (DOC, "Workflow and Start conditions rows"), (SRC, f"lines {LB}-{LB+5} (confirmBooking)")], "the case is the last step (Confirm booking) of the documented booking workflow; mapped by me, not by the owner")})
        log.append(f"{c['id']}: mapped to booking_flow (state-changing)")
# form candidates: source deductions, never specification_supplied
want = [("wrong_format", "input-email", "a value without '@' as the e-mail address", {"input-password": "any value"}), ("empty", "input-password", "an empty password", {"input-email": "the registered account's e-mail address, by account reference acct-fixture-1"})]
done = set()
for c in sorted(cases, key=lambda x: x["id"]):
    if c["kind"] != "form_input_candidate" or c["scope"]["package"] != "me.fixture.authlab": continue
    for cat, field, desc, fd in want:
        if c["category"] == cat and c["form"]["target_field"] == field and (cat, field) not in done:
            d = doc_of(c["evidence"][0]); texts = {(e.get("text") or e.get("desc") or "").strip() for e in d.get("elements") or [] if not e.get("editable")}
            if not texts or not all(x in S["HOME_SIGNED_OUT"]["visible"] for x in texts) or "Login" not in texts or "Login" not in S["HOME_SIGNED_IN"]["absent"]:
                log.append(f"{c['id']}: not mapped (screen texts)"); continue
            done.add((cat, field)); i, t = T["login_fail"]
            what = "e-mail address without '@'" if cat == "wrong_format" else "empty password"
            prem = [f"{DOC} Login row (documented): the e-mail and the password must match the stored values; a failure shows 'Login failed: invalid email or password' and 'Signed out'",
                    f"{SRC} lines {LR}-{LR+4} (register): a stored e-mail contains '@' and a stored password has at least 8 characters, so a(n) {what} cannot equal the registered value",
                    f"{SRC} lines {LL}-{LL+6} (login): a mismatch sets only the generic failure message and the screen; the fixture has no field-specific message",
                    f"{CON} id 'login_fail' covers a wrong PASSWORD only; this input category is NOT an explicit contract row, and ModelTest and the recorded runs do not exercise it"]
            recs.append({"id": f"AL-login-{cat}-{field}", "case_id": c["id"], "basis": "source_deduction",
                         "expected": f"With the test account registered, signing in with {desc} is refused with the generic failure: the application shows 'Login failed: invalid email or password' and 'Signed out' and does not show 'Welcome back'. No field-specific message is expected.",
                         "rule": "R-src1: an input that cannot equal the registered value is a mismatch, and a mismatch yields the generic failure (deduced from the source, not an explicit specification row)", "premises": prem,
                         "source_reference": f"{SRC} lines {LL}-{LL+6}, {LR}-{LR+4}; {DOC} Login row", "field_data": fd, "submit_control": {"label": "Login", "reference": f"{CON} transitions[{i}] event '{t['event']}' (tap Login)"},
                         "starting_conditions": [{"text": "the application is on the signed-out home screen with the test account registered (otherwise the message is 'Login failed: no account exists, register first')", "basis": "source_deduction", "reference": f"{SRC} lines {LL}-{LL+2}"}],
                         "cleanup": "no cleanup required: a refused login stores nothing; the typed text remains on the screen only", "cleanup_kind": "no_cleanup_required", "cleanup_basis": "source_deduction", "cleanup_rule": "R-src2: a code path that writes no stored value leaves nothing to restore",
                         "cleanup_conditions": ["signed-out start with no session", "test account registered", "failure path of login() writes no stored value"], "cleanup_premises": [prem[2]], "cleanup_applies_when": "package me.fixture.authlab 1.0 (1), account registered, no session",
                         "provenance": prov([(SRC, f"lines {LL}-{LL+6}, {LR}-{LR+4}"), (DOC, "Login row"), (CON, "json:/transitions/2")], f"the case is the input category '{cat}' on field {field} of a screen whose recorded interactive texts all belong to the contract's HOME_SIGNED_OUT list and include 'Login'; deduced by me from register() and login()", derivation="source_deduction")})
            log.append(f"{c['id']}: source deduction for {cat}/{field}")
os.makedirs(out, exist_ok=True)
json.dump({"schema": "me.qa-expectations/1", "note": "PROPOSALS by ME for AuthLab: specification-backed records come from the documented contract; source_deduction records are inferred and never specification-supplied. Not owner-reviewed.", "records": recs}, open(out + "/authlab-expectations.json", "w"), indent=1)
RUN = lambda r: WF + "runs/" + r + "/"
def link(i, wf, run, role, acts, basis, note, checks=()):
    return {"id": i, "workflow_id": wf["id"], "package": wf["package"], "run": run, "role": role, "actions": acts, "basis": basis, "effect_note": note, "evidence": [{"path": RUN(run) + "actions/actions.jsonl", "sha256": sha(RUN(run) + "actions/actions.jsonl"), "locator": "file"}],
            "effect_checks": [{"path": RUN(run) + "captures/" + c + ".json", "text": t} for c, t in checks]}
ex = wfdoc("session-expiry"); ok = wfdoc("login-success"); lo = wfdoc("logout-loss-of-access")
links = [link("LK-expiry-setup", ex, "me-20261113T050830-378c27be", "setup", ["A0001", "A0002", "A0003"], "recorded_reason", "Settings opened and 'Timeout 30 seconds' chosen, then back to the home screen to log in; the first reason names the expiry scenario, the last says to log in", [("C0004", "Session timeout set to 30 seconds")]),
         link("LK-expiry-cleanup", ex, "me-20261113T050830-378c27be", "cleanup", ["A0008", "A0009"], "recorded_reason", "Settings opened and 'Timeout 600 seconds' chosen; the first reason says Cleanup: restore the default 600-second timeout", [("C0011", "Session timeout set to 600 seconds")]),
         link("LK-login-sibling-logout", ok, "me-20261113T050149-a8fa9d38", "sibling_observation", ["A0009"], "same_run_only", "a later Logout in the same run, after unrelated booking actions (A0004-A0008); no recorded link to the login workflow")]
json.dump({"schema": "me.qa-links/1", "note": "Explicit links proposed by ME from the recorded action reasons of the runs. A position in a run is never a link.", "records": links}, open(out + "/authlab-links.json", "w"), indent=1)
print("\n".join(log)); print(len(recs), "expectation records,", len(links), "links")
