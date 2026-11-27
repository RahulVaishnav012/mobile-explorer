#!/usr/bin/env python3
"""Derive PROPOSED expectations for a few controlled-fixture cases from the fixture's own documented contract (expected-states.json, FIXTURE.md, FixtureModel.java).
Not from observed outcomes: observed texts are used only to CHECK that a case really corresponds to the contract transition it is mapped to. Writes a me.qa-expectations/1 file.
Every record carries its provenance (files with sha256 and locators), the derivation label 'fixture_specification_derived' and proposal_status 'proposed_not_owner_reviewed'.
Usage: derive_fixture_expectations.py BASELINE_QA_DIR ROOT OUT_JSON"""
import sys, json, os, hashlib, re
qa, root, out = sys.argv[1:4]
FX = "runs/dev/phase8-fixture-20261113/"
def sha(p): return hashlib.sha256(open(os.path.join(root, p), "rb").read()).hexdigest()
exp = json.load(open(os.path.join(root, FX + "expected-states.json")))
trans = {t["id"]: (i, t) for i, t in enumerate(exp["transitions"])}
states = exp["states"]
java = open(os.path.join(root, FX + "source/me/fixture/authlab/FixtureModel.java")).read().splitlines()
def lines_of(pat):
    for i, l in enumerate(java, 1):
        if re.search(pat, l): return i
    raise SystemExit("pattern not found in source: " + pat)
L_LOGIN = lines_of(r"void login\(String email"); L_FAILMSG = lines_of(r'M_LOGIN_FAIL = '); L_LOGOUT = lines_of(r"void logout\(\)"); L_EXP = lines_of(r"boolean signedIn\(\)")
files = {"contract": FX + "expected-states.json", "doc": FX + "FIXTURE.md", "source": FX + "source/me/fixture/authlab/FixtureModel.java"}
def prov(file_key, locator, basis):
    return {"derivation": "fixture_specification_derived", "proposal_status": "proposed_not_owner_reviewed", "derived_by": "ME (Claude) from the fixture's documented contract; a proposal, not reviewed by the owner",
            "files": [{"path": files[file_key], "sha256": sha(files[file_key]), "locator": locator}, {"path": files["source"], "sha256": sha(files["source"]), "locator": f"FixtureModel.java lines {L_LOGIN}-{L_LOGIN + 6} (login), {L_EXP} (signedIn), {L_LOGOUT} (logout)"}],
            "mapping_basis": basis}
cases = [json.loads(l) for l in open(os.path.join(qa, "test-cases.jsonl"))]
evs = {e["id"]: e for e in (json.loads(l) for l in open(os.path.join(qa, "evidence.jsonl")))}
def doc_of(ref):
    return json.load(open(os.path.join(root, evs[ref["e"]]["file"])))
recs, log = [], []
def screen_is_home_signed_out(c):
    d = doc_of(c["evidence"][0])
    texts = {(e.get("text") or e.get("desc") or "").strip() for e in d.get("elements") or [] if not e.get("editable")}
    return all(t in texts for t in states["HOME_SIGNED_OUT"]["visible"] if t not in ("Signed out",)) and "Signed out" in texts or all(t in texts for t in states["HOME_SIGNED_OUT"]["visible"])
# 1-3: workflow cases mapped to contract transitions; the mapping is CHECKED against the workflow's recorded steps (labels) and the contract's event text
MAP = {"login": ("login_ok", ["input", "input", "tap 'Login'"]), "auth_failure": ("login_fail", ["input", "input", "tap 'Login'"]), "session_expiry": ("expiry", ["tap 'Login'", "tap 'My bookings'"])}
CLEAN = {"login_ok": ("tap Logout: the contract's logout transition ends the session ('You have been logged out'); the test account stays (only 'Forget test account' removes it)", "FIXTURE.md Behavior table: Logout; Start conditions"),
         "login_fail": ("nothing persistent changes after a failed login (message only; the session is not started), so no cleanup action is needed beyond returning to the signed-out home screen", "FixtureModel.java login(): failure sets the message and screen only"),
         "expiry": ("the session has already ended by expiry; if a timeout other than the default 600 s was set in Settings, set it back (Timeout 600 seconds)", "FIXTURE.md Behavior table: Session expiry; Settings")}
for c in cases:
    if c["kind"] != "workflow_replay" or c["scope"]["package"] != "me.fixture.authlab" or c.get("category") not in MAP:
        continue
    tid, labels = MAP[c["category"]]
    steps = " ".join(c["when"])
    if not all(l in steps for l in labels) or (labels[0] == "input" and steps.count("input") != 2):
        log.append(f"{c['id']}: NOT mapped (recorded steps do not contain {labels})"); continue
    i, t = trans[tid]
    vis = "; ".join(t.get("postcondition_visible") or []); absent = "; ".join(t.get("postcondition_absent") or [])
    text = f"Contract transition '{tid}' ({t['event']}): the application shows {vis}" + (f" and does not show {absent}" if absent else "") + "."
    ctext, cref = CLEAN[tid]
    recs.append({"id": f"FXSPEC-{tid}", "case_id": c["id"], "expected": text, "source_reference": f"{files['contract']} transitions[{i}] id '{tid}'; {files['doc']} Behavior table",
                 "cleanup": ctext, "cleanup_reference": cref, "cleanup_applies_when": "package me.fixture.authlab 1.0 (1), starting from the signed-out home screen with the test account registered",
                 "provenance": prov("contract", f"json:/transitions/{i}", f"workflow kind '{c['category']}' and its recorded step labels {labels} correspond to the contract transition '{tid}' (event text: {t['event']}); mapped by me, not by the owner")})
    log.append(f"{c['id']}: mapped to {tid}")
# 4-5: candidate form cases on the signed-out home screen, expected result derived from FixtureModel.login(); only families whose screen texts equal the contract's HOME_SIGNED_OUT visible list
want = [("wrong_format", "input-email", "a value without '@' as the e-mail address (and any password)"), ("empty", "input-password", "an empty password (and the registered e-mail address)")]
done = set()
for c in sorted(cases, key=lambda x: x["id"]):
    if c["kind"] != "form_input_candidate" or c["scope"]["package"] != "me.fixture.authlab":
        continue
    for cat, field, desc in want:
        if c["category"] == cat and field in c["title"] and (cat, field) not in done:
            d = doc_of(c["evidence"][0])
            texts = {(e.get("text") or e.get("desc") or "").strip() for e in d.get("elements") or [] if not e.get("editable")}
            # a state record holds the interactive elements only: they must all belong to the contract's HOME_SIGNED_OUT list and include 'Login', which the contract lists as absent when signed in
            if not texts or not all(tx in states["HOME_SIGNED_OUT"]["visible"] for tx in texts) or "Login" not in texts or "Login" not in states["HOME_SIGNED_IN"]["absent"]:
                log.append(f"{c['id']}: not mapped (the screen's interactive texts do not match the contract's HOME_SIGNED_OUT list)"); continue
            done.add((cat, field))
            i, t = trans["login_fail"]
            recs.append({"id": f"FXSPEC-login-{cat}-{field}", "case_id": c["id"],
                         "expected": f"With the test account registered, signing in with {desc} is refused: the application shows 'Login failed: invalid email or password' and 'Signed out' and does not show 'Welcome back' (FixtureModel.login: the e-mail comparison or the password hash comparison fails, so only the message is set).",
                         "source_reference": f"{files['contract']} transitions[{i}] id 'login_fail'; {files['source']} lines {L_LOGIN}-{L_LOGIN + 6}",
                         "cleanup": "nothing persistent changes after a refused login (message only); return to the signed-out home screen", "cleanup_reference": "FixtureModel.java login(): failure sets message and screen only", "cleanup_applies_when": "package me.fixture.authlab 1.0 (1), account registered",
                         "provenance": prov("source", f"FixtureModel.java lines {L_LOGIN}-{L_LOGIN + 6}", f"the case is a candidate input category ({cat}) on the editable field {field} of a screen whose recorded interactive texts all belong to the contract's HOME_SIGNED_OUT list and include 'Login' (listed absent when signed in); login() was inspected: norm(email) must equal the stored e-mail and the password hash must equal the stored hash, otherwise only the failure message is set; mapped by me")})
            log.append(f"{c['id']}: mapped to login_fail via login() for {cat}/{field}")
json.dump({"schema": "me.qa-expectations/1", "note": "PROPOSED expectations derived by ME from the AuthLab fixture's documented contract and inspected source. Not owner-reviewed. Observed outcomes were used only to check that a case corresponds to the contract transition, never as the expectation.", "records": recs}, open(out, "w"), indent=1)
print("\n".join(log)); print(len(recs), "records")
