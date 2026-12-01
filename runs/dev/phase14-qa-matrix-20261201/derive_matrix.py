#!/usr/bin/env python3
"""Matrix inputs for AuthLab: merged expectation and link records (old + the live run) and completed specification-only proposals (v2). Usage: derive_matrix.py ROOT OUT_DIR"""
import sys, json, os, copy, hashlib
root, out = sys.argv[1:3]
N = "runs/dev/phase14-qa-final-20261130/"; L = "runs/dev/phase14-qa-live-20261201/"
J = lambda p: json.load(open(os.path.join(root, p)))
sha = lambda p: hashlib.sha256(open(os.path.join(root, p), "rb").read()).hexdigest()
ex = J(out + "/authlab-expectations.json"); ex["records"] += J(L + "live-expectations.json")["records"]
lk = J(out + "/authlab-links.json"); lk["records"] += J(L + "live-links.json")["records"]

for r_ in ex["records"]:
    if r_["id"].startswith("AL-login-") and r_.get("basis") == "source_deduction":
        r_["dependencies"] = [{"text": "the test account is registered (created by a separate earlier session; the sessions are not joined)", "reference": "runs/dev/phase8-fixture-20261113/FIXTURE.md Account row", "basis": "documented_contract"}]
        r_["execution_blockers"] = [{"text": "the case needs a registered test account, which another session must create (and later remove)", "resolution": "a separately authorized setup session that registers the test account, and a separately authorized cleanup; the sessions are not joined here"}]
        r_["cleanup_residual_note"] = "the failure path writes no stored value; typed text may remain in the fields on screen only"
json.dump(ex, open(os.path.join(root, out, "authlab-expectations-matrix.json"), "w"), indent=1)
json.dump(lk, open(os.path.join(root, out, "authlab-links-matrix.json"), "w"), indent=1)
so = J(out + "/authlab-spec-only.json"); R = "runs/dev/phase8-validation-20261113/live/runs/"
CAP = {"register": R + "me-20261113T045431-bb660931/captures/C0003.json", "reset": R + "me-20261113T051222-72191f01/captures/C0003.json", "settings": R + "me-20261116T021003-1047d147/captures/C0007.json", "home_in": R + "me-20261113T050149-a8fa9d38/captures/C0005.json"}
SRC = "runs/dev/phase8-fixture-20261113/source/me/fixture/authlab/FixtureModel.java"
by = {r["id"]: r for r in so["rows"]}
def obs(k): return {"path": CAP[k]}
def fld(name, key, cap, ref, secret, intent):
    return {"name": name, "field_key": key, "observed_in": obs(cap), "data_reference": ref, "secret": secret, "intent": intent}
rows = []
# timeout_30
r = copy.deepcopy(by["timeout_30"])
r["starting_condition"] = {"screen": "Settings (contract state CONFIG)", "supported_when": ["the Settings screen is shown (reached from the home screen by the Settings button; how it is reached is not part of this row)", "the current 'Session timeout: N seconds' is read first so it can be restored"], "basis": "documented_contract",
                           "reference": "runs/dev/phase8-fixture-20261113/expected-states.json transitions[11] from 'CONFIG'", "observed_screen": {"path": CAP["settings"], "texts": ["AuthLab settings"]}}
r["control"] = {"label": "Timeout 30 seconds", "observed_in": obs("settings")}
r["cleanup"]["residual_state"] = ["the effective session timeout equals the pre-test value after the inverse choice; if the stored key timeout_s was absent before, it is now stored explicitly (same effective value, not an identical store)", "the Settings screen and a message 'Session timeout set to N seconds' remain (screen state, not stored)"]
r["execution_blockers"] = None; r.pop("execution_blockers")
rows.append(r)
# register_again
r = copy.deepcopy(by["register_again"])
r["starting_condition"] = {"screen": "Registration (contract state REGISTER, account exists)", "supported_when": ["a test account already exists (created by a separate earlier session; the sessions are not joined)", "the registration screen is shown"], "basis": "documented_contract",
                           "reference": "runs/dev/phase8-fixture-20261113/expected-states.json transitions[8] from 'REGISTER (account exists)'", "observed_screen": {"path": CAP["register"], "texts": ["AuthLab registration", "Registration"]}}
r["fields"] = [fld("registration e-mail", "input-reg-email", "register", "private environment reference for a synthetic e-mail (ME_FIX_EMAIL); the value is not stored in the plan; the row states no required value", False, "enter the registration e-mail"),
               fld("registration password", "input-reg-password", "register", "private environment reference for a synthetic password (ME_FIX_PW); the value is not stored in the plan; the row states no required value", True, "enter the registration password")]
r["control"] = {"label": "Register", "observed_in": obs("register")}
r["cleanup"]["residual_state"] = ["no stored value is written by the refusal branch (source deduction, line 86)", "typed text may remain in the registration fields on screen only; the message 'Registration refused: an account already exists' remains (screen state)", "the pre-existing account is untouched; removing it is a separate cleanup of the setup session, not of this case"]
r["execution_blockers"] = [{"text": "the case needs an existing test account, which another session must create (and later remove)", "resolution": "a separately authorized setup session that registers the test account, and a separately authorized cleanup; the sessions are not joined here"}]
rows.append(r)
# reset_fail variants
base = by["reset_fail"]
def reset_variant(vid, variant, email_ref, code_ref, mapping, setup_txt, precond):
    v = copy.deepcopy(base); v["id"] = vid; v["contract_row_id"] = "reset_fail"; v["variant"] = variant
    v["event"] = f"{variant}, tap Apply reset"; v["expected"] = "Contract row 'reset_fail' (" + base["event"] + "): the application shows Reset failed: wrong code or unknown e-mail. The contract names both causes under one row and one message; this variant exercises: " + variant + "."
    v["mapping_basis"] = mapping
    v["starting_condition"] = {"screen": "Password reset (contract state RESET)", "supported_when": [setup_txt, "the reset screen is shown"], "basis": "documented_contract", "reference": "runs/dev/phase8-fixture-20261113/expected-states.json transitions[10] from 'RESET'",
                               "observed_screen": {"path": CAP["reset"], "texts": ["AuthLab password reset", "Password reset"]}}
    v["preconditions"] = [{"text": precond, "basis": "source_deduction", "reference": SRC + " lines 96-98"}] + base["preconditions"]
    v["fields"] = [fld("reset e-mail", "input-reset-email", "reset", email_ref, False, "enter the reset e-mail"),
                   fld("reset code", "input-reset-code", "reset", code_ref, False, "enter the reset code"),
                   fld("new password", "input-reset-password", "reset", "private environment reference for a synthetic new password of at least 8 characters (ME_FIX_PW_NEW), so that the length rule cannot be the cause of the failure; not stored in the plan", True, "enter the new password")]
    v["control"] = {"label": "Apply reset", "observed_in": obs("reset")}
    v["data_references"] = None; v.pop("data_references")
    v["dependencies"] = [{"text": "a test account exists (created by a separate earlier session; the sessions are not joined)", "reference": "runs/dev/phase8-fixture-20261113/FIXTURE.md Account row"}]
    v["cleanup"] = copy.deepcopy(base["cleanup"])
    v["cleanup"]["residual_state"] = ["no stored value is written by the failure branch (source deduction, line 98): the stored account, session and password hash are unchanged", "typed text may remain in the reset fields on screen only; the message 'Reset failed: wrong code or unknown e-mail' remains (screen state)", "the pre-existing account is untouched; removing it is a separate cleanup of the setup session"]
    v["execution_blockers"] = [{"text": "the case needs an existing test account, which another session must create (and later remove)", "resolution": "a separately authorized setup session that registers the test account, and a separately authorized cleanup; the sessions are not joined here"}]
    return v
rows.append(reset_variant("reset_fail_wrong_code", "registered e-mail with a wrong code", "private environment reference for the registered account's e-mail (ME_FIX_EMAIL)", "a code that differs from the code derived by the documented formula for that e-mail (computed locally and checked to differ; never written in the plan)",
                          "one contract row, two named causes: this variant keeps the e-mail known and makes the CODE the only cause; the source shows both causes take the same failure branch (applyReset, lines 96-98)", "a test account exists and its e-mail is known to the test", "the e-mail equals the registered e-mail, so only the code can make the reset fail"))
rows.append(reset_variant("reset_fail_unknown_email", "unknown e-mail with the code derived for it", "private environment reference for a synthetic e-mail that differs from the registered account's e-mail (ME_FIX_EMAIL_OTHER)", "the code derived by the documented formula for the OTHER e-mail (computed locally; never written in the plan)",
                          "one contract row, two named causes: this variant makes the E-MAIL the only cause (the code is the correct one for the e-mail typed); the setup differs from the wrong-code variant because the typed e-mail must not equal the registered one; the case where no account exists is a third setup that the contract does not name and is not planned here", "a test account exists with a different e-mail from the one typed", "the typed e-mail differs from the registered e-mail, so only the e-mail can make the reset fail"))
# access
r = copy.deepcopy(by["access"])
r["starting_condition"] = {"screen": "Home, signed in (contract state HOME_SIGNED_IN)", "supported_when": ["a test account is registered and signed in (separate earlier sessions; not joined)", "the session timeout has not elapsed (an expired session is removed on this event)"], "basis": "documented_contract",
                           "reference": "runs/dev/phase8-fixture-20261113/expected-states.json transitions[3] from 'HOME_SIGNED_IN'", "observed_screen": {"path": CAP["home_in"], "texts": ["Signed in"]}}
r["control"] = {"label": "My bookings", "observed_in": obs("home_in")}
r["cleanup"]["residual_state"] = ["no stored value is written by the signed-in branch (source deduction, lines 65-73)", "the screen is now 'AuthLab my bookings' (screen state); the signed-in session from the setup session continues until it expires or a logout, which belongs to the setup session's cleanup, not to this case"]
r["execution_blockers"] = [{"text": "the case needs a registered, signed-in test account, which other sessions must establish (and later log out and remove)", "resolution": "separately authorized setup and cleanup sessions; the sessions are not joined here"}]
rows.append(r)
so["rows"] = rows; so["note"] = "v2: completed proposals (starting condition and screen, fields with data references, control identity observed on earlier captured screens and never exercised for the row, expected result with provenance, cleanup with residual state, blockers); the reset_fail row is split into two variants whose setup differs"
json.dump(so, open(os.path.join(root, out, "authlab-spec-only-v2.json"), "w"), indent=1)
print(len(ex["records"]), len(lk["records"]), [x["id"] for x in rows])
