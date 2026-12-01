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
         "dependencies": [{"text": "the test account is registered (created in a separate earlier session by the registration workflow; the sessions are not joined)", "reference": f"{DOC} Account row; {CON} transitions[{i}] event"}],
         "data_references": ["account acct-fixture-1: e-mail and password by environment reference (ME_FIX_EMAIL and ME_FIX_PW, wrong password: ME_FIX_PW_WRONG); no value is in the plan"],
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

# ---------- the five newly included workflow records (expanded inputs) ----------
LF = line(r"void forgetAccount\(\)"); LS = line(r"void startOver\(\)"); LG = line(r"void go\(Screen target\)"); LO = line(r"void logout\(\)"); LAR = line(r"void applyReset\(")
KEYS = sorted(set(re.findall(r'st\.(?:put|get|remove)\("([a-z_]+)"', "\n".join(java))))
def comp(wf_field, eq): return {"workflow_field": wf_field, "equals": eq}
def wfcase(cat): return [c for c in cases if c["kind"] == "workflow_replay" and c["scope"]["package"] == "me.fixture.authlab" and c.get("category") == cat and c["scope"]["runs"] != ["me-20261201T002226-1e292a0d"]]   # the live run has its own records (live-expectations.json)
def add(cat, rid, tid, expected, sc, steps_roles, deps, data, cleanup, extra, why):
    cs_ = wfcase(cat)
    if len(cs_) != 1: log.append(f"{cat}: NOT mapped ({len(cs_)} cases)"); return
    c = cs_[0]; i, t = T[tid]
    r = {"id": rid, "case_id": c["id"], "basis": "specification", "expected": expected, "source_reference": f"{CON} transitions[{i}] id '{tid}'; {DOC} Behavior table",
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
     "execution_blockers": [{"text": "the documented starting condition (no account) is not established: the fixture's current stored state is unknown, and creating that starting state by 'Forget test account' would destroy the account other workflows use", "resolution": "establish an isolated starting state: a read-only storage snapshot immediately before execution that shows no stored account, or a fresh instance, or an owner-confirmed reset with a recorded pre-state"}],
     "authorization_extra": ["separate authorization for the broad cleanup 'Forget test account' (it removes the account used by other workflows) and for creating an account"]},
    {"state_change_declared": {"text": f"registration stores the account (acct_email, acct_salt, acct_hash; FixtureModel.register, lines {LR}-{LR+4})", "reference": f"{SRC} lines {LR}-{LR+4}"}},
    ("the recorded registration steps (Sign up, e-mail, password, Register) correspond to contract transition 'register_ok'; mapped by me", f"lines {LR}-{LR+4} (register), {LF} (forgetAccount)"))
# password reset
add("password_reset", "AL-password_reset", "reset_ok", "Contract transition 'reset_ok': after a correct reset the application shows 'Password changed (local fixture)' and 'Signed out' on the home screen (a correct reset changes the password and ends any session).",
    [{"text": "the application starts on the signed-out home screen and 'Forgot password' leads to the reset screen", "basis": "documented_contract", "reference": f"{DOC} Behavior table (Password reset row)", "compare_to": comp("preconditions.auth_state.state", "anonymous")},
     {"text": "the test account exists (the contract transition starts from 'RESET (account exists)')", "basis": "documented_contract", "reference": f"{CON} transitions[{T['reset_ok'][0]}] from"}],
    {"tap 'Forgot password'": "navigate", "tap 'Apply reset'": "submit"}, [dict(ACC)],
    ["e-mail by reference (ME_FIX_EMAIL); the reset code is derived at execution by the documented formula (the first 8 hex characters of SHA-256 of 'authlab-reset:' plus the lower-case e-mail) and is never stored or written in the plan; the new password by reference (ME_FIX_PW2)"],
    {"cleanup": "apply the reset again with the original password (by reference) so the account password is the original again; the session ends again", "cleanup_basis": "source_deduction", "cleanup_rule": "R-src3: applying the documented reset again with the original password restores the password value",
     "cleanup_premises": [f"{SRC} lines {LAR}-{LAR+5} (applyReset): a valid code and a new password of at least 8 characters replace the stored salt and hash and end the session", f"{DOC} Password reset row: the code is computable locally from the e-mail"], "cleanup_applies_when": "package me.fixture.authlab 1.0 (1), after a successful reset of the test account",
     "cleanup_effects": {"restores": ["the password value of the test account"], "also_affects": [], "not_affected": ["bookings counter", "draft", "session timeout"], "differences": ["the stored salt and hash are new random values, so the stored credential differs from the original even though the password is the same", "if the restoring reset is not performed the shared account keeps the new password and the other workflows' credential references no longer match"], "exact_inverse": False, "exact_only_if": "judged by the password value only, not by the stored salt and hash", "reference": f"{SRC} lines {LAR}-{LAR+5}"},
     "authorization_extra": ["authorization for a credential change of the shared test account and for the restoring reset"]},
    {"state_change_declared": {"text": f"a correct reset replaces the stored salt and hash and ends the session (FixtureModel.applyReset, lines {LAR}-{LAR+5})", "reference": f"{SRC} lines {LAR}-{LAR+5}"}},
    ("the recorded reset steps (Forgot password, e-mail, reset code, new password, Apply reset) correspond to contract transition 'reset_ok'; mapped by me", f"lines {LAR}-{LAR+5} (applyReset)"))
# booking workflow
LB2 = line(r"void confirmBooking\(\)")
BOOK_EFFECTS = {"restores": ["the bookings counter returns to 0", "the draft item count returns to 0"], "also_affects": ["every booking counted before this test: the counter is global and is zeroed even if earlier bookings exist", "an unconfirmed draft that existed before"],
                "not_affected": ["account (acct_email, acct_salt, acct_hash)", "session", "session timeout"], "exact_inverse": False, "exact_only_if": "the bookings counter and the draft were both 0 before the test (the documented start condition: booking number 1001)", "reference": f"{SRC} line {LS} (startOver puts bookings and draft to 0; no other key); keys used by the model: {', '.join(KEYS)}"}
BOOK_BLOCK = [{"text": "the pre-test bookings counter and draft are not established, and Start over would destroy any earlier count: it is a broad reset of the counter, not the exact inverse of one booking", "resolution": "establish an isolated starting state (a read-only storage snapshot immediately before execution that shows bookings 0 and no draft, or a fresh instance) or a safer cleanup; separate authorization for Start over"}]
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
    {"cleanup": "no cleanup is needed to reach a safe state (signed out is the application's default); to restore the signed-in starting condition, sign in again", "cleanup_basis": "source_deduction", "cleanup_rule": "R-src4: logout only ends the stored session, so the account and the bookings are unchanged",
     "cleanup_premises": [f"{SRC} line {LO} (logout removes session_start only)"], "cleanup_applies_when": "package me.fixture.authlab 1.0 (1), after a logout of the test account",
     "cleanup_effects": {"restores": ["the signed-in condition, only by signing in again"], "also_affects": [], "not_affected": ["account", "bookings counter", "draft", "session timeout"], "differences": ["a new login starts a new session with a new start time, so the restored condition is not identical to the original session"], "exact_inverse": False, "exact_only_if": "judged by the signed-in condition, not by the session start time", "reference": f"{SRC} lines {LO} and {LL}-{LL+6}"},
     "authorization_extra": ["authorization to use the named logout control and, for the restoring login, the account policy"]},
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
for c in sorted(cases, key=lambda x: (-len(x["scope"]["runs"]), x["id"])):   # deterministic: the occurrence seen in the most runs carries the proposal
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

ROWS = {"AL-login_ok": ["login_ok"], "AL-login_fail": ["login_fail"], "AL-expiry": ["expiry"], "AL-registration": ["register_ok"], "AL-password_reset": ["reset_ok"], "AL-booking": ["booking_flow"], "AL-logout": ["logout", "loss_of_access"], "AL-gated": ["gate"]}
for r_ in recs:
    if r_["id"] in ROWS: r_["contract_rows"] = ROWS[r_["id"]]
# logout: no cleanup required for a safe state; the signed-in condition is restored only by a new login (a different session)
for r_ in recs:
    if r_["id"] == "AL-logout":
        r_.pop("cleanup_effects", None)
        r_.update({"cleanup_kind": "no_cleanup_required", "cleanup": "no cleanup required: signed out is the application's default state", "cleanup_conditions": ["the application's default state is signed out", "logout removes only the stored session start (FixtureModel.java line %d)" % LO],
                   "cleanup_premises": [f"{SRC} line {LO} (logout removes session_start only)"]})
os.makedirs(out, exist_ok=True)
json.dump({"schema": "me.qa-expectations/1", "note": "PROPOSALS by ME for AuthLab: specification-backed records come from the documented contract; source_deduction records are inferred and never specification-supplied. Not owner-reviewed.", "records": recs}, open(out + "/authlab-expectations.json", "w"), indent=1)

# ---------- specification-only rows (contract rows no recorded run exercised) ----------
LSET = line(r"void setTimeout\(int seconds\)"); LREG = LR
def ref(path, locator): return {"path": path, "sha256": sha(path), "locator": locator}
def srcref(lines): return {"path": SRC, "sha256": sha(SRC), "locator": lines}
def row(tid, basis, mapping, **kw):
    i, t = T[tid]; vis = "; ".join(t.get("postcondition_visible") or [])
    d = {"id": tid, "basis": basis, "contract_ref": ref(CON, f"json:/transitions/{i}"), "from": t["from"], "event": t["event"], "to": t["to"],
         "expected": f"Contract row '{tid}' ({t['event']}): the application shows {vis}" + (f" and does not show {'; '.join(t.get('postcondition_absent') or [])}" if t.get("postcondition_absent") else "") + ".", "mapping_basis": mapping}
    d.update(kw); return d
so_rows = [
 row("timeout_30", "explicit_contract", "the contract row is the case; the source line shows what a timeout choice stores",
     source_refs=[srcref(f"lines {LSET}-{LSET+3} (setTimeout)")], preconditions=[{"text": "the Settings screen is shown", "basis": "documented_contract", "reference": f"{CON} transitions[{T['timeout_30'][0]}] from 'CONFIG'"}],
     data_references=["no typed value: a timeout choice is a control"], capabilities=["navigation", "persistent_change"],
     state_change={"classification": "state_changing_declared", "note": f"a timeout choice stores timeout_s (FixtureModel.setTimeout, lines {LSET}-{LSET+3})", "reference": f"{SRC} lines {LSET}-{LSET+3}"},
     authorization_extra=["authorization for a stored setting change (the session timeout)"],
     cleanup={"kind": "restore", "basis": "specification", "text": "read the current 'Session timeout: N seconds' on the Settings screen before the test and afterwards choose the Timeout control with the same value; the default is 600 seconds", "reference": f"{DOC} Behavior table (Session expiry row)", "applies_when": "package me.fixture.authlab 1.0 (1), after a timeout choice",
              "effects": {"restores": ["the effective session timeout returns to the recorded pre-test value (30, 120 or 600 seconds)"], "also_affects": [], "not_affected": ["account", "bookings counter", "draft", "session"], "exact_inverse": True,
                          "exact_only_if": "the pre-test value is read from the Settings screen first and restored by choosing that value; judged by the effective value (if the stored key was absent, choosing 600 stores the key explicitly: same effective value, not an identical stored state)", "reference": f"{SRC} lines {LSET}-{LSET+3}"}}),
 row("register_again", "explicit_contract", "the contract row is the case; the source shows the refusal branch writes nothing",
     source_refs=[srcref(f"lines {LR}-{LR+1} (register: refusal when an account exists)")], preconditions=[{"text": "an account already exists and the registration screen is shown", "basis": "documented_contract", "reference": f"{CON} transitions[{T['register_again'][0]}] from 'REGISTER (account exists)'"}],
     dependencies=[{"text": "the test account exists (created in a separate earlier session)", "reference": f"{DOC} Account row"}], data_references=["the registration fields are not specified by the row: any values; no value is in the plan"],
     state_change={"classification": "no_write_by_source_deduction", "note": f"the refusal branch of register() sets only the message (FixtureModel.java line {LR+1}); the label wording 'Register' alone would suggest a state change", "reference": f"{SRC} line {LR+1}"},
     cleanup={"kind": "no_cleanup_required", "basis": "source_deduction", "text": "no cleanup required: a refused registration stores nothing", "rule": "R-src2: a code path that writes no stored value leaves nothing to restore", "premises": [f"{SRC} line {LR+1}: the refusal returns before any st.put"],
              "conditions": ["an account already exists (otherwise the registration would create one)", "the refusal branch of register() writes no stored value"], "residue": ["typed text may remain in the registration fields on screen only"], "applies_when": "package me.fixture.authlab 1.0 (1), an account exists"}),
 row("reset_fail", "explicit_contract", "the contract row is the case; the source shows the failure branch writes nothing",
     source_refs=[srcref(f"lines {LAR}-{LAR+2} (applyReset: failure branch)")], preconditions=[{"text": "the reset screen is shown", "basis": "documented_contract", "reference": f"{CON} transitions[{T['reset_fail'][0]}] from 'RESET'"}],
     data_references=["the reset code: a value that differs from the code derived by the documented formula (never written in the plan); the e-mail by reference, or an unknown e-mail"],
     state_change={"classification": "no_write_by_source_deduction", "note": f"the failure branch of applyReset() sets only the message (FixtureModel.java line {LAR+2}); the label wording 'Apply reset' alone would suggest a state change", "reference": f"{SRC} line {LAR+2}"},
     cleanup={"kind": "no_cleanup_required", "basis": "source_deduction", "text": "no cleanup required: a refused reset stores nothing", "rule": "R-src2: a code path that writes no stored value leaves nothing to restore", "premises": [f"{SRC} line {LAR+2}: the failure branch returns before any st.put"],
              "conditions": ["the code or the e-mail does not match, so the failure branch is taken", "the failure branch writes no stored value"], "residue": ["typed text may remain in the reset fields on screen only"], "applies_when": "package me.fixture.authlab 1.0 (1)"}),
 row("access", "explicit_contract", "the contract row is the case; the source shows the signed-in branch of go() only changes the screen",
     source_refs=[srcref(f"lines {LG}-{LG+8} (go)")], preconditions=[{"text": "the test account is signed in on the home screen (session not expired)", "basis": "documented_contract", "reference": f"{CON} transitions[{T['access'][0]}] from 'HOME_SIGNED_IN'"}],
     dependencies=[dict(ACC, text="the test account is registered and signed in (a login in a separate workflow or session; the sessions are not joined)")], data_references=["no typed value"],
     state_change={"classification": "no_write_by_source_deduction", "note": f"the signed-in branch of go() assigns the screen (FixtureModel.java lines {LG}-{LG+8}); if the session had expired, signedIn() would remove the stored session start first", "reference": f"{SRC} lines {LG}-{LG+8}"},
     cleanup={"kind": "no_cleanup_required", "basis": "source_deduction", "text": "no cleanup required while the session has not expired; the screen position is residue", "rule": "R-src2: a code path that writes no stored value leaves nothing to restore", "premises": [f"{SRC} lines {LG}-{LG+8}"],
              "conditions": ["the session has not expired (an expired session is removed by signedIn() on this event)", "the signed-in branch of go() writes no stored value"], "residue": ["the bookings screen is shown instead of the home screen"], "applies_when": "package me.fixture.authlab 1.0 (1), signed in"}),
]
json.dump({"schema": "me.qa-spec-only/1", "package": "me.fixture.authlab", "note": "contract rows that no recorded run exercised, planned as PROPOSALS; runtime observation: not_observed; no control or locator is invented", "population": {"path": CON, "sha256": sha(CON), "locator": "json:/transitions", "id_field": "id"}, "rows": so_rows}, open(out + "/authlab-spec-only.json", "w"), indent=1)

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
