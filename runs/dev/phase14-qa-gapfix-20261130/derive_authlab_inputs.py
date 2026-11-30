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
    r = {"id": f"AL-{tid}", "case_id": c["id"], "contract_rows": [tid], "basis": "specification", "expected": f"Contract transition '{tid}' ({t['event']}): the application shows {vis}" + (f" and does not show {absn}" if absn else "") + ".",
         "source_reference": f"{CON} transitions[{i}] id '{tid}'; {DOC} Behavior table",
         "starting_conditions": [{"text": "the application starts on the signed-out home screen (contract state HOME_SIGNED_OUT) with the test account registered", "basis": "documented_contract", "reference": f"{CON} transitions[{i}] from '{t['from']}'; {DOC} Account row"},
                                 {"text": "an approved test account is used by reference", "basis": "documented_contract", "reference": f"{DOC} External configuration", "compare_to": {"workflow_field": "account.approved", "equals": True}}],
         "dependencies": [{"text": "the test account is registered (created in a separate earlier session by the registration workflow; the sessions are not joined)", "reference": f"{DOC} Account row; {CON} transitions[{i}] event"}],
         "data_references": ["account acct-fixture-1: e-mail and password by environment reference (ME_FIX_EMAIL and ME_FIX_PW, wrong password: ME_FIX_PW_WRONG); no value is in the plan"],
         "step_roles": roles, "provenance": prov([(CON, f"json:/transitions/{i}"), (DOC, "Behavior table"), (SRC, f"lines {LL}-{LL+6} (login)")], f"workflow kind '{c['category']}' and its recorded step labels {labels} correspond to contract transition '{tid}'; mapped by me")}
    if tid == "login_ok":
        r.update({"cleanup_class": "supported_inverse_action", "cleanup": "tap Logout: the contract's logout transition ends the session ('You have been logged out'); the registered test account stays (only 'Forget test account' removes it)", "cleanup_basis": "specification", "cleanup_reference": f"{CON} transitions[{T['logout'][0]}] id 'logout'; {DOC} Start conditions", "cleanup_applies_when": "package me.fixture.authlab 1.0 (1), signed in after the login step"})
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
        recs.append({"id": "AL-booking_confirm", "case_id": c["id"], "contract_rows": [], "basis": "specification",
                     "expected": "With the signed-in test account on the New booking screen, at least one item added and no booking placed yet, tapping Confirm booking shows 'Booking confirmed: 1001', 'Bookings placed: 1' and the list line 'Booking 1001: confirmed' (the booking number is 1000 plus the number of bookings placed).",
                     "source_reference": f"{CON} transitions[{bf_i}] id 'booking_flow' (last step of the documented workflow); {DOC} Workflow row; {SRC} lines {LB}-{LB+5}",
                     "starting_conditions": [{"text": "the test account is signed in and the New booking screen is shown with at least one item added (Confirm booking with an empty draft is refused)", "basis": "documented_contract", "reference": f"{DOC} Workflow row ('needs at least one item')"},
                                             {"text": "no booking has been placed since the last 'Start over' (so the booking number is 1001)", "basis": "documented_contract", "reference": f"{CON} transitions[{bf_i}] note"}],
                     "state_change_declared": {"text": f"Confirm booking increments the stored bookings counter and clears the draft (FixtureModel.confirmBooking, lines {LB}-{LB+5}); the contract names 'Start over' as the way back to 0 placed", "reference": f"{SRC} lines {LB}-{LB+5}; {CON} transitions[{bf_i}] note"},
                     "cleanup": "Settings, tap 'Start over': the documented start condition zeroes the bookings ('Bookings start over: 0 placed'); the registered test account stays", "cleanup_basis": "specification", "cleanup_reference": f"{DOC} Start conditions row; {CON} transitions[{bf_i}] note",
                     "cleanup_applies_when": "package me.fixture.authlab 1.0 (1), after a booking was confirmed", "provenance": prov([(CON, f"json:/transitions/{bf_i}"), (DOC, "Workflow and Start conditions rows"), (SRC, f"lines {LB}-{LB+5} (confirmBooking)")], "the case is the last step (Confirm booking) of the documented booking workflow; mapped by me, not by the owner")})
        log.append(f"{c['id']}: mapped to booking_flow (state-changing)")

# ---------- the five newly included workflow records (expanded inputs) ----------
LF = line(r"void forgetAccount\(\)"); LS = line(r"void startOver\(\)"); LG = line(r"void go\(Screen target\)"); LO = line(r"void logout\(\)"); LAR = line(r"void applyReset\(")
KEYS = sorted(set(re.findall(r'st\.(?:put|get|remove)\("([a-z_]+)"', "\n".join(java))))
def comp(wf_field, eq): return {"workflow_field": wf_field, "equals": eq}
def wfcase(cat): return [c for c in cases if c["kind"] == "workflow_replay" and c["scope"]["package"] == "me.fixture.authlab" and c.get("category") == cat]
def add(cat, rid, tid, expected, sc, steps_roles, deps, data, cleanup, extra, why):
    cs_ = wfcase(cat)
    if len(cs_) != 1: log.append(f"{cat}: NOT mapped ({len(cs_)} cases)"); return
    c = cs_[0]; i, t = T[tid]
    r = {"id": rid, "case_id": c["id"], "contract_rows": ([tid] + (["logout"] if tid == "loss_of_access" else [])), "basis": "specification", "expected": expected, "source_reference": f"{CON} transitions[{i}] id '{tid}'; {DOC} Behavior table",
         "starting_conditions": sc, "step_roles": steps_roles, "dependencies": deps, "data_references": data,
         "provenance": prov([(CON, f"json:/transitions/{i}"), (DOC, "Behavior table"), (SRC, why[1])], why[0])}
    r.update(cleanup); r.update(extra); recs.append(r); log.append(f"{c['id']}: mapped to {tid}")
ACC = {"text": "the test account is registered (created in a separate earlier session by the registration workflow; the sessions are not joined)", "reference": f"{DOC} Account row"}
DCT = f"{DOC} Behavior table"
# registration
add("registration", "AL-registration", "register_ok", "Contract transition 'register_ok': the application shows 'Account created (local fixture)' on the registration screen (a registration does not sign in).",
    [{"text": "the application starts on the signed-out home screen and the 'Sign up' control leads to the registration screen", "basis": "documented_contract", "reference": f"{DOC} Behavior table (Registration row)", "compare_to": comp("preconditions.auth_state.state", "anonymous")},
     {"text": "no account exists yet (a second registration is refused: 'Registration refused: an account already exists')", "basis": "documented_contract", "reference": f"{CON} transitions[{T['register_again'][0]}] id 'register_again'; {DOC} Account row"}],
    {"tap 'Sign up'": "navigate", "tap 'Register'": "submit"}, [],
    ["account e-mail (must contain '@') and password (at least 8 characters) by environment reference (ME_FIX_EMAIL, ME_FIX_PW); no value is in the plan"],
    {"cleanup": "Settings, tap 'Forget test account': removes the stored account keys and the session", "cleanup_basis": "specification", "cleanup_reference": f"{DOC} Start conditions row; {SRC} lines {LF}",
     "cleanup_applies_when": "package me.fixture.authlab 1.0 (1), after a registration that created the only account",
     "cleanup_effects": {"restores": ["the stored account (acct_email, acct_salt, acct_hash) is removed", "a session in progress is ended"], "also_affects": ["an account that existed BEFORE this test: forgetting it removes it (the fixture has one account, used by the login, reset, booking, logout and expiry workflows)", "any signed-in session of that account"],
                         "not_affected": ["bookings counter", "draft", "session timeout"], "exact_inverse": False, "exact_only_if": "no account existed before the test (the documented starting condition)", "reference": f"{SRC} line {LF} (forgetAccount removes acct_email, acct_salt, acct_hash, session_start only)"},
     "execution_blockers": [{"text": "the documented starting condition (no account) is not established: the fixture's current stored state is unknown, and creating that starting state by 'Forget test account' would destroy the account other workflows use", "resolution": "establish an ISOLATED fixture state: a fresh or disposable fixture instance with no account, or an owner-confirmed reset of this fixture with a recorded pre-state; a read-only snapshot only MEASURES the starting state and does not establish isolation"}],
     "authorization_extra": ["separate authorization for the broad cleanup 'Forget test account' (it removes the account used by other workflows) and for creating an account"]},
    {"state_change_declared": {"text": f"registration stores the account (acct_email, acct_salt, acct_hash; FixtureModel.register, lines {LR}-{LR+4})", "reference": f"{SRC} lines {LR}-{LR+4}"}},
    ("the recorded registration steps (Sign up, e-mail, password, Register) correspond to contract transition 'register_ok'; mapped by me", f"lines {LR}-{LR+4} (register), {LF} (forgetAccount)"))
# password reset
add("password_reset", "AL-password_reset", "reset_ok", "Contract transition 'reset_ok': after a correct reset the application shows 'Password changed (local fixture)' and 'Signed out' on the home screen (a correct reset changes the password and ends any session).",
    [{"text": "the application starts on the signed-out home screen and 'Forgot password' leads to the reset screen", "basis": "documented_contract", "reference": f"{DOC} Behavior table (Password reset row)", "compare_to": comp("preconditions.auth_state.state", "anonymous")},
     {"text": "the test account exists (the contract transition starts from 'RESET (account exists)')", "basis": "documented_contract", "reference": f"{CON} transitions[{T['reset_ok'][0]}] from"}],
    {"tap 'Forgot password'": "navigate", "tap 'Apply reset'": "submit"}, [dict(ACC)],
    ["e-mail by reference (ME_FIX_EMAIL); the reset code is derived at execution by the documented formula (the first 8 hex characters of SHA-256 of 'authlab-reset:' plus the lower-case e-mail) and is never stored or written in the plan; the new password by reference (ME_FIX_PW2)"],
    {"cleanup": "applying the reset again with the original password (by reference) restores the PASSWORD VALUE only; it is NOT a full restoration", "cleanup_basis": "source_deduction", "cleanup_rule": "R-src3: applying the documented reset again with the original password restores the password value",
     "cleanup_premises": [f"{SRC} lines {LAR}-{LAR+5} (applyReset): a valid code and a new password of at least 8 characters replace the stored salt and hash and end the session", f"{DOC} Password reset row: the code is computable locally from the e-mail"], "cleanup_applies_when": "package me.fixture.authlab 1.0 (1), after a successful reset of the test account",
     "cleanup_effects": {"restores": ["the password value of the test account"], "also_affects": [], "not_affected": ["bookings counter", "draft", "session timeout"], "differences": ["the stored salt and hash are new random values, so the stored credential differs from the original even though the password is the same (the original salt and hash cannot be reproduced)", "the session is ended by every reset", "if the restoring reset is not performed the shared account keeps the new password and the other workflows' credential references no longer match"], "exact_inverse": False, "exact_only_if": "judged by the password value only, not by the stored salt and hash", "reference": f"{SRC} lines {LAR}-{LAR+5}"},
     "authorization_extra": ["authorization for a credential change of the shared test account and for the restoring reset"]},
    {"state_change_declared": {"text": f"a correct reset replaces the stored salt and hash and ends the session (FixtureModel.applyReset, lines {LAR}-{LAR+5})", "reference": f"{SRC} lines {LAR}-{LAR+5}"}},
    ("the recorded reset steps (Forgot password, e-mail, reset code, new password, Apply reset) correspond to contract transition 'reset_ok'; mapped by me", f"lines {LAR}-{LAR+5} (applyReset)"))
# booking workflow
LB2 = line(r"void confirmBooking\(\)")
BOOK_EFFECTS = {"restores": ["the bookings counter returns to 0", "the draft item count returns to 0"], "also_affects": ["every booking counted before this test: the counter is global and is zeroed even if earlier bookings exist", "an unconfirmed draft that existed before"],
                "not_affected": ["account (acct_email, acct_salt, acct_hash)", "session", "session timeout"], "exact_inverse": False, "exact_only_if": "the bookings counter and the draft were both 0 before the test (the documented start condition: booking number 1001), verified by a read-only snapshot immediately before the test, and nothing else uses or changes them", "reference": f"{SRC} line {LS} (startOver puts bookings and draft to 0; no other key); keys used by the model: {', '.join(KEYS)}"}
BOOK_BLOCK = [{"text": "the pre-test bookings counter and draft are not established, and Start over would destroy any earlier count: it is a broad reset of the counter, not the exact inverse of one booking", "resolution": "establish an ISOLATED fixture state (a fresh or disposable instance, or an owner-confirmed reset with a recorded pre-state) or a safer cleanup; verify the counters with a read-only snapshot, which MEASURES the state but does not establish isolation; separate authorization for Start over"}]
BOOK_AUTH = ["separate authorization for the broad cleanup 'Start over' (it zeroes all bookings and the draft) and for a stored booking change"]
add("business_flow", "AL-booking", "booking_flow", "Contract transition 'booking_flow': the application shows 'Booking confirmed: 1001', 'Bookings placed: 1' and the list line 'Booking 1001: confirmed' (the booking number is 1000 plus the number of bookings placed).",
    [{"text": "the test account is signed in on the home screen", "basis": "documented_contract", "reference": f"{CON} transitions[{T['booking_flow'][0]}] from 'HOME_SIGNED_IN'", "compare_to": comp("preconditions.auth_state.state", "authenticated")},
     {"text": "no booking has been placed since the last 'Start over' and the draft is empty (so the booking number is 1001)", "basis": "documented_contract", "reference": f"{CON} transitions[{T['booking_flow'][0]}] note"}],
    {"tap 'My bookings'": "navigate", "tap 'New booking'": "navigate", "tap 'Add item: Seat'": "setup_data", "tap 'Confirm booking'": "state_change"},
    [dict(ACC, text="the test account is registered and signed in (a login in a separate workflow or session; the sessions are not joined)")], ["no typed value: the workflow only taps controls"],
    {"cleanup": "Settings, tap 'Start over'", "cleanup_basis": "specification", "cleanup_reference": f"{DOC} Start conditions row; {CON} transitions[{T['booking_flow'][0]}] note", "cleanup_applies_when": "package me.fixture.authlab 1.0 (1), after a booking was confirmed", "cleanup_effects": BOOK_EFFECTS, "execution_blockers": BOOK_BLOCK, "authorization_extra": BOOK_AUTH},
    {"state_change_declared": {"text": f"Add item stores a draft count and Confirm booking stores the bookings counter (FixtureModel lines {LB2}-{LB2+5})", "reference": f"{SRC} lines {LB2}-{LB2+5}"}},
    ("the recorded booking steps (My bookings, New booking, Add item: Seat, Confirm booking) are the contract's booking_flow event; mapped by me", f"lines {LB2}-{LB2+5} (confirmBooking), {LS} (startOver)"))
# the Confirm booking single step: the same cleanup analysis
for r_ in recs:
    if r_["id"] == "AL-booking_confirm":
        r_.update({"cleanup_effects": BOOK_EFFECTS, "execution_blockers": BOOK_BLOCK, "authorization_extra": BOOK_AUTH, "dependencies": [dict(ACC, text="the test account is signed in and on the New booking screen with an item added (steps of the booking workflow, a separate record)")]})
# logout and loss of access
add("logout", "AL-logout", "loss_of_access", "Contract transitions 'logout' and 'loss_of_access': after Logout the application shows 'You have been logged out' and 'Signed out' (not 'Welcome back'); tapping My bookings then shows 'Please log in to continue' on the home screen.",
    [{"text": "the test account is signed in (the recorded run starts on the bookings screen and returns to the home screen with Back)", "basis": "documented_contract", "reference": f"{CON} transitions[{T['logout'][0]}] from 'HOME_SIGNED_IN'", "compare_to": comp("preconditions.auth_state.state", "authenticated")}],
    {"tap 'Back'": "navigate", "tap 'Logout'": "state_change", "tap 'My bookings'": "protected_action"}, [dict(ACC, text="the test account is registered and signed in (a login in a separate workflow or session; the sessions are not joined)")], ["no typed value: the workflow only taps controls; the default safety policy refuses the 'Logout' wording, so a scoped account policy naming the control is needed"],
    {"cleanup": "no cleanup required: signed out is the application's default safe state", "cleanup_kind": "no_cleanup_required", "cleanup_basis": "source_deduction", "cleanup_rule": "R-src4: logout only ends the stored session, so the account and the bookings are unchanged",
     "cleanup_conditions": ["signed out is the application's default state", "logout removes session_start only (FixtureModel.java line %d)" % LO], "cleanup_premises": [f"{SRC} line {LO} (logout removes session_start only)"], "cleanup_applies_when": "package me.fixture.authlab 1.0 (1), after a logout of the test account",
     "cleanup_residue": ["the session ended: the signed-in starting condition is NOT restored by this cleanup (a new login would start a different session with a new start time)"],
     "authorization_extra": ["authorization to use the named logout control"]},
    {"state_change_declared": {"text": f"logout removes the stored session start (FixtureModel.logout, line {LO})", "reference": f"{SRC} line {LO}"}},
    ("the recorded steps (Back, Logout, My bookings) correspond to contract transitions 'logout' then 'loss_of_access'; mapped by me", f"line {LO} (logout), {LG} (go gate)"))
# gated navigation
add("navigation_gate", "AL-gated", "gate", "Contract transition 'gate': tapping My bookings while signed out shows 'Please log in to continue' on the home screen (and 'AuthLab my bookings' is not shown).",
    [{"text": "the application is on the signed-out home screen with no session", "basis": "documented_contract", "reference": f"{CON} transitions[{T['gate'][0]}] from 'HOME_SIGNED_OUT'", "compare_to": comp("preconditions.auth_state.state", "anonymous")}],
    {"tap 'My bookings'": "protected_action"}, [], ["no typed value"],
    {"cleanup": "no cleanup required: a gated tap only sets a message and keeps the home screen", "cleanup_kind": "no_cleanup_required", "cleanup_basis": "source_deduction", "cleanup_rule": "R-src2: a code path that writes no stored value leaves nothing to restore",
     "cleanup_conditions": ["signed-out start with no session", "the gate branch of go() sets message and screen only (FixtureModel.java line %d)" % LG], "cleanup_premises": [f"{SRC} lines {LG}-{LG+8} (go: the gate branch assigns message and screen, no st.put or st.remove)"], "cleanup_applies_when": "package me.fixture.authlab 1.0 (1), no session"},
    {}, ("the recorded step (My bookings while signed out) corresponds to contract transition 'gate'; mapped by me", f"lines {LG}-{LG+8} (go)"))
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

# ---------- specification-only proposals: contract rows no recorded run exercised ----------
LT = line(r"void setTimeout\(int seconds\)")
def ref(tid):
    i, t = T[tid]; return {"path": CON, "sha256": sha(CON), "locator": f"json:/transitions/{i}"}
def srcref(lines): return [{"path": SRC, "sha256": sha(SRC), "locator": lines}]
def vis(tid):
    t = T[tid][1]; v = "; ".join(t.get("postcondition_visible") or []); a = "; ".join(t.get("postcondition_absent") or [])
    return f"Contract row '{tid}' ({t['event']}): the application shows {v}" + (f" and does not show {a}" if a else "") + "."
SO = [
 {"id": "access", "basis": "explicit_contract", "contract_ref": ref("access"), "source_refs": srcref(f"lines {LG}-{LG+8} (go)"), "from": T["access"][1]["from"], "event": T["access"][1]["event"], "to": T["access"][1]["to"], "expected": vis("access"),
  "preconditions": [{"text": "the test account is signed in with a session that has not expired", "basis": "documented_contract", "reference": f"{CON} transitions[{T['access'][0]}] from"}], "dependencies": [{"text": "the test account is registered and signed in (separate workflows or sessions; not joined)", "reference": f"{DOC} Account row"}],
  "state_change": {"classification": "no_write_by_source_deduction", "note": f"the access branch of go() sets the screen only (FixtureModel.java lines {LG}-{LG+8}); a signal-free reading is not proof for other builds"},
  "cleanup": {"kind": "no_cleanup_required", "text": "no cleanup required: opening the bookings screen stores nothing", "basis": "source_deduction", "rule": "R-src2", "premises": [f"{SRC} lines {LG}-{LG+8}"], "conditions": ["the user is signed in; the gate branch is not taken", "go() assigns the screen and clears the message only"], "residue": ["the bookings screen is shown instead of the home screen"]}, "capabilities": ["navigation"]},
 {"id": "register_again", "basis": "explicit_contract", "contract_ref": ref("register_again"), "source_refs": srcref(f"lines {LR}-{LR+4} (register)"), "from": T["register_again"][1]["from"], "event": T["register_again"][1]["event"], "to": T["register_again"][1]["to"], "expected": vis("register_again"),
  "preconditions": [{"text": "an account already exists", "basis": "documented_contract", "reference": f"{CON} transitions[{T['register_again'][0]}] from 'REGISTER (account exists)'"}], "dependencies": [{"text": "an account was created in a separate earlier session (registration); the sessions are not joined", "reference": f"{DOC} Account row"}],
  "data_references": ["the registration fields are not named by the row: any e-mail and password references; no value is in the plan"],
  "state_change": {"classification": "no_write_by_source_deduction", "note": f"the refusal branch of register() returns before any write (FixtureModel.java lines {LR}-{LR+1})"},
  "cleanup": {"kind": "no_cleanup_required", "text": "no cleanup required: a refused registration stores nothing", "basis": "source_deduction", "rule": "R-src2", "premises": [f"{SRC} lines {LR}-{LR+1}: the first branch sets the message and returns"], "conditions": ["an account exists, so the first branch of register() is taken"], "residue": ["typed field text stays on the screen only"]}, "capabilities": ["navigation", "type_input"]},
 {"id": "reset_fail", "basis": "explicit_contract", "contract_ref": ref("reset_fail"), "source_refs": srcref(f"lines {LAR}-{LAR+5} (applyReset)"), "from": T["reset_fail"][1]["from"], "event": T["reset_fail"][1]["event"], "to": T["reset_fail"][1]["to"], "expected": vis("reset_fail"),
  "preconditions": [{"text": "the reset screen is shown", "basis": "documented_contract", "reference": f"{CON} transitions[{T['reset_fail'][0]}] from 'RESET'"}],
  "data_references": ["a reset code that differs from the one derived by the documented formula, or an unknown e-mail, by category only: no value and no real code is in the plan"],
  "state_change": {"classification": "no_write_by_source_deduction", "note": f"the failure branch of applyReset() returns before any write (FixtureModel.java lines {LAR}-{LAR+2})"},
  "cleanup": {"kind": "no_cleanup_required", "text": "no cleanup required: a failed reset stores nothing and does not end the session", "basis": "source_deduction", "rule": "R-src2", "premises": [f"{SRC} lines {LAR}-{LAR+2}: !ok sets the message and returns before put/remove"], "conditions": ["the code or e-mail does not match, so the failure branch is taken"], "residue": ["typed field text stays on the screen only"]}, "capabilities": ["navigation", "type_input"]},
 {"id": "timeout_30", "basis": "explicit_contract", "contract_ref": ref("timeout_30"), "source_refs": srcref(f"lines {LT}-{LT+3} (setTimeout)"), "from": T["timeout_30"][1]["from"], "event": T["timeout_30"][1]["event"], "to": T["timeout_30"][1]["to"], "expected": vis("timeout_30"),
  "preconditions": [{"text": "the settings screen is shown", "basis": "documented_contract", "reference": f"{CON} transitions[{T['timeout_30'][0]}] from 'CONFIG'"}],
  "state_change": {"classification": "state_changing_declared", "note": f"setTimeout stores timeout_s (FixtureModel.java lines {LT}-{LT+3})", "reference": f"{SRC} lines {LT}-{LT+3}"},
  "cleanup": {"kind": "restore", "text": "read the current timeout on the settings screen before the test, then choose the matching Timeout control afterwards", "basis": "specification", "reference": f"{DOC} Session expiry row (default 600; Settings)", "applies_when": "the earlier timeout is read from the settings screen before the test",
              "effects": {"restores": ["the effective session timeout"], "also_affects": [], "not_affected": ["account", "bookings counter", "draft", "session"], "differences": ["if the stored timeout key was absent before (the default 600), it is present afterwards with the same effective value"], "exact_inverse": False, "exact_only_if": "the earlier timeout was explicitly stored and is recorded first", "reference": f"{SRC} lines {LT}-{LT+3}"}},
  "execution_blockers": [], "capabilities": ["navigation", "persistent_change"]},
]
for r_ in SO: r_["mapping_basis"] = "the contract row is the case; no recorded run exercised it"; r_.setdefault("dependencies", None)
for r_ in SO:
    if not r_.get("dependencies"): r_.pop("dependencies", None)
    if not r_.get("execution_blockers"): r_.pop("execution_blockers", None)
json.dump({"schema": "me.qa-spec-only/1", "package": "me.fixture.authlab", "population": {"path": CON, "sha256": sha(CON), "locator": "json:/transitions", "id_field": "id"}, "rows": SO,
           "note": "PROPOSALS by ME from the AuthLab contract rows that no recorded run exercised. Explicit contract rows and source deductions are labelled apart; runtime observation is not_observed; no control or locator is named."}, open(out + "/authlab-spec-only.json", "w"), indent=1)
print(len(SO), "specification-only rows")

# ---------- source control-effects table (what each control writes), from MainActivity.java and FixtureModel.java ----------
ACT = FX + "source/me/fixture/authlab/MainActivity.java"
macts = open(os.path.join(root, ACT)).read().splitlines()
def mline(label_pat):
    for i, l in enumerate(macts, 1):
        if re.search(label_pat, l): return i
    raise SystemExit("not found in MainActivity: " + label_pat)
def refs(model_lines, act_line): return [{"path": SRC, "sha256": sha(SRC), "locator": model_lines}, {"path": ACT, "sha256": sha(ACT), "locator": f"line {act_line}"}]
GOREF = f"lines {LG}-{LG+8} (go)"
NAV = ["Sign up", "Forgot password", "My bookings", "Settings", "New booking", "Back"]
recs_ce = []
for lab in NAV:
    recs_ce.append({"package": "me.fixture.authlab", "label": lab, "writes": [], "note": "the control only changes the screen (go): it writes no stored value",
                    "conditions": ["the session has not expired when the control is used: go() first calls signedIn(), and an expired session is cleared (session_start removed) as a side effect", "the gate branch (signed out, target bookings or new booking) writes nothing either"],
                    "residue": ["the screen position and any text left in a field are UI residue, not stored state", "an expired session, if there was one, is cleared by the call itself"], "applies_when": "package me.fixture.authlab 1.0 (1), any state",
                    "premises": [f"{SRC} {GOREF}: go() assigns the screen and the message and has no put or remove except the expiry clear inside signedIn()"], "source_refs": refs(GOREF, mline(r'button\("%s"' % re.escape(lab)))})
def writer(lab, keys, cond, lines, note):
    recs_ce.append({"package": "me.fixture.authlab", "label": lab, "writes": keys, "conditional_on": cond, "note": note, "source_refs": refs(lines, mline(r'button\("%s"' % re.escape(lab) if "Timeout" not in lab else r'"Timeout "'))})
LLG = line(r"void logout\(\)"); LAI = line(r"void addItem\(\)"); LCD = line(r"void cancelDraft\(\)")
writer("Login", ["session_start"], "only a correct login writes the session start; a refused login writes nothing", f"lines {LL}-{LL+6} (login)", "login stores a session start on success")
writer("Logout", ["session_start"], None, f"line {LLG} (logout)", "logout removes the stored session start")
writer("Register", ["acct_email", "acct_salt", "acct_hash"], "only when no account exists and the input is valid", f"lines {LR}-{LR+4} (register)", "registration stores the account")
writer("Apply reset", ["acct_salt", "acct_hash", "session_start"], "only with a valid reset code and a new password of at least 8 characters", f"lines {LAR}-{LAR+5} (applyReset)", "a correct reset replaces the credential and ends the session")
for secs in (30, 120, 600): writer(f"Timeout {secs} seconds", ["timeout_s"], None, f"lines {LT}-{LT+3} (setTimeout)", "stores the session timeout")
writer("Start over", ["bookings", "draft"], None, f"line {LS} (startOver)", "zeroes the global bookings counter and the draft")
writer("Forget test account", ["acct_email", "acct_salt", "acct_hash", "session_start"], None, f"line {LF} (forgetAccount)", "removes the account and the session")
writer("Add item: Seat", ["draft"], "only with a signed-in session", f"line {LAI} (addItem)", "stores a draft item count")
writer("Confirm booking", ["bookings", "draft"], "only with a signed-in session and at least one draft item", f"lines {LB2}-{LB2+5} (confirmBooking)", "stores the bookings counter and clears the draft")
writer("Cancel", ["draft"], "only with a signed-in session", f"line {LCD} (cancelDraft)", "zeroes the draft")
json.dump({"schema": "me.qa-control-effects/1", "note": "What each AuthLab control writes, from the inspected source (ME's deduction, not an explicit specification row). A control with no writes gets 'no cleanup required' with its conditions; a writer keeps an unknown cleanup with the exact keys named.", "records": recs_ce}, open(out + "/authlab-control-effects.json", "w"), indent=1)
print(len(recs_ce), "control-effect records")
