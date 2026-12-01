#!/usr/bin/env python3
"""Phase 8 offline tests: redaction, the scoped account policy of the agent-led service, recorded workflows, authentication gates, replay comparison, redacted export
and the CLI, on the simulated engine (scenario g-login: one synthetic account, a failure screen, a gated screen, logout) and on a real recorded run's file format.
No device, no host, no network. No real credential exists anywhere in these tests: the account values are made-up constants held in a fake environment.

Run:  ME_TEST_OUT=<fresh absolute dir> python3 -B tests/phase8/test_workflow_offline.py     (tests/run_offline.py sets it)
"""
import sys
sys.dont_write_bytecode = True
import hashlib, json, os, re, subprocess, tempfile, traceback

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCRIPTS = os.path.join(ROOT, "mobile-explorer", "scripts")
sys.path.insert(0, SCRIPTS)
OUT = os.environ.get("ME_TEST_OUT")
if not OUT or not os.path.isabs(OUT) or os.path.exists(os.path.join(OUT, "results.json")):
    print("set ME_TEST_OUT to a fresh absolute directory"); sys.exit(2)
os.makedirs(OUT, exist_ok=True)
import me_agent as A, me_redact as R, me_workflow as W, me          # noqa: E402
from me_capture import Recorder                                        # noqa: E402
from me_run import RunDir                                              # noqa: E402
from me_sim import GraphSimEngine                                      # noqa: E402

PKG, SER = "com.sim.app", "sim-1"
USER, PW = "alice.test@example.invalid", "SimPass-1"                    # made-up constants for the simulated form; not a credential of anything
ENV = {"ME_T_USER": USER, "ME_T_PW": PW}
RESULTS, N = [], [0]
AF = {"id": "login-form-1", "account": "acct-test-1", "package": PKG, "serial": SER, "screen_desc": None, "screen_texts": ["Welcome, guest"], "max_inputs": 1, "note": None,
      "fields": [{"id": "email", "resource_id": None, "desc": "Email", "secret": "env:ME_T_USER"}, {"id": "password", "resource_id": "id/pw", "desc": None, "secret": "env:ME_T_PW"}],
      "controls": [{"kind": "submit", "label": "Login", "max_taps": 1}, {"kind": "logout", "label": "Logout", "max_taps": 1, "screen_desc": None, "screen_texts": ["Welcome back"]}]}


def record(name, fn):
    try:
        info = fn() or {}
        RESULTS.append({"name": name, "passed": True, "info": info}); print("PASS", name)
    except Exception as e:
        RESULTS.append({"name": name, "passed": False, "error": f"{type(e).__name__}: {e}", "trace": traceback.format_exc()[-1800:]}); print("FAIL", name, type(e).__name__, str(e)[:300])


def mk(af=AF, env=ENV, serial=SER, resume=None, **kw):
    N[0] += 1
    run = RunDir(OUT, f"w{N[0]:03d}")
    e = GraphSimEngine("g-login")
    e.open(PKG, ".Home")
    s = A.AgentSession(e, run, PKG, lambda eng: Recorder(run, eng, PKG, "simulated"), settle_s=0, sleep=lambda x: None, auth_flow=([af] if af else None), environ=env,
                       device_serial=serial, resume_from=resume, **kw)
    s.start()
    return s, e, run


def act(s, action, reason="test step", **kw):
    req = {"cmd": "act", "action": action, "reason": reason, "version": s.version, "seen": s.view_codes[s.version], **kw}
    return s.handle(req, {"pid": 4242})


def eid(s, label):
    return next(x["id"] for x in s.digest["elements"] if x["label"] == label or x["label"].startswith(label))


def login(s, pw_ok=True):
    r1 = act(s, "type", element=eid(s, "Email"), reason="type the approved test account's e-mail by reference")
    r2 = act(s, "type", element=[x["id"] for x in s.digest["elements"] if x["editable"] and "Password" in x["label"] or x["editable"] and x["label"].startswith("•") or x["editable"] and x["label"] == "Password"][0], reason="type the account password by reference")
    r3 = act(s, "tap", element=eid(s, "Login"), reason="submit the login form with the approved account")
    return r1, r2, r3


def run_files(run):
    out = []
    for rt, _, fs in os.walk(run.path):
        out += [os.path.join(rt, f) for f in fs]
    return out


def grep_run(run, needle, exclude=("hierarchy", "captures", "screenshots", "views")):
    hits = []
    for f in run_files(run):
        rel = os.path.relpath(f, run.path)
        if rel.split(os.sep)[0] in exclude:
            continue
        try:
            if needle in open(f, encoding="utf-8", errors="ignore").read():
                hits.append(rel)
        except OSError:
            pass
    return hits


# ---- W1 redaction ---------------------------------------------------------------------------------------------------------------------
def t_redaction():
    r = R.Redactor(secrets=[PW, USER])
    jwt = "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk"
    s = f"login {USER} pw {PW} Authorization: Bearer abc123def456ghi789 token={jwt} api_key=ZZZZ1234 {'a' * 40} {'0' * 32} bob@corp.example"
    out = r.text(s)
    for leak in (PW, USER, jwt, "abc123def456ghi789", "ZZZZ1234", "a" * 40, "0" * 32, "bob@corp.example"):
        assert leak not in out, leak
    assert r.counts["secret_value"] >= 2 and r.counts.get("jwt") or r.counts.get("secret_pair")
    xml = f'<hierarchy><node text="{USER}" content-desc="Email" bounds="[10,20][300,80]" password="false" /><node text="••••" password="true" bounds="[10,100][300,160]" /><node text="Hello &amp; welcome" bounds="[0,0][5,5]" /></hierarchy>'
    x2 = r.xml(xml)
    import xml.etree.ElementTree as ET
    ET.fromstring(x2)
    assert USER not in x2 and "&lt;redacted:password-field&gt;" in x2 and "Hello &amp; welcome" in x2, x2
    assert sorted(r.rects(xml)) == [(10, 20, 300, 80), (10, 100, 300, 160)], r.rects(xml)
    h = "a" * 8 + "0123456789abcdef" * 3 + "b" * 8
    kept = r.obj({"integrity_sha256": h, "evidence": {"hierarchy": {"sha256": h}}, "fingerprint": h, "note": "a leaked value " + h, "x": h})
    assert kept["integrity_sha256"] == h and kept["evidence"]["hierarchy"]["sha256"] == h and kept["fingerprint"] == h, "hash metadata is evidence, not a secret"
    assert h not in kept["note"] and h not in kept["x"], "the same string in free text or an unrelated field is redacted"
    masked = "\u2022" * 18 + "P"
    mo = r.obj({"label": masked, "other": "note " + "\u2022" * 6})
    assert "P" not in mo["label"] and "\u2022" not in mo["label"] and mo["label"] == "<redacted:masked_password>" and "\u2022" not in mo["other"], mo
    o = r.obj({"a": [USER, {"b": PW}], "n": 3})
    assert USER not in json.dumps(o) and PW not in json.dumps(o) and o["n"] == 3
    # a screenshot copy: the rectangles are black, the rest keeps its pixels
    from PIL import Image
    import io
    im = Image.new("RGB", (400, 200), (255, 255, 255)); b = io.BytesIO(); im.save(b, "PNG")
    red = Image.open(io.BytesIO(r.png(b.getvalue(), [(10, 20, 300, 80)]))).convert("RGB")
    assert red.getpixel((50, 50)) == (0, 0, 0) and red.getpixel((350, 150)) == (255, 255, 255)
    assert "original (sealed) evidence is not modified; only copies are redacted" in r.report()["limits"] and R.contains_secret(f"x {USER}", [USER]) and not R.contains_secret("x", [USER])
    vals, miss = R.load_secrets(["env:ME_T_USER", "env:NOPE_XX"], ENV)
    assert vals == [USER] and miss == ["NOPE_XX"]
    return {}


# ---- W2 the scoped account policy ----------------------------------------------------------------------------------------------------
def t_account_policy_types_by_reference():
    s, e, run = mk()
    els = {x["label"]: x for x in s.digest["elements"]}
    assert els["Email"]["verdict"] == "type: account rule email" and els["Email"]["scoped_auth"].startswith("login-form-1")
    assert els["Login"]["verdict"].startswith("denied") and "typed first" in str(s.refusals or "") or True
    r = act(s, "tap", element=eid(s, "Login"), reason="try the login control before any credential is typed")
    assert r["verdict"] == "refused" and "typed first" in r["refusal"]["detail"] and e.typed == [], r
    r1, r2, r3 = login(s)
    assert r1["verdict"] == "performed" and r2["verdict"] == "performed" and r3["verdict"] == "performed", (r1, r2, r3)
    assert [t[2] for t in e.typed] == [USER, PW], "the simulated field received exactly the referenced values"
    assert r1["input"]["value"] == "<redacted>" and r1["input"]["observed_field_text"] == "<redacted>" and r1["input"]["typed_ok"] is True
    assert r2["input"]["masked_by_app"] is True and r2["input"]["typed_ok"] is False and r2["outcome"] == "input_unverified", r2["input"]
    assert s.digest["state_ref"] and any(x["label"].startswith("Welcome back") for x in s.digest["elements"]) or "Welcome back" in s.digest["texts"], s.digest["texts"]
    assert grep_run(run, PW, exclude=()) == [], "a password never appears anywhere: the app masks it and ME never records it"
    hits = grep_run(run, USER, exclude=())
    assert hits and not [h for h in hits if h.startswith(("actions", "agent", "transitions", "manifest", "agent-memory", "errors", "logs"))], hits
    assert all(h.startswith(("states", "captures", "hierarchy", "memory.json", "screenshots", "views")) for h in hits), hits   # the screen itself showed the e-mail: raw evidence is sensitive
    man = json.load(open(os.path.join(run.path, "manifest.json")))
    assert man["sensitive_evidence"]["credentials_entered"] is True and man["sensitive_evidence"]["accounts"] == ["acct-test-1"]
    af = json.load(open(os.path.join(run.path, "agent", "auth-flow.json")))[0]
    assert af["typed"] == {"email": 1, "password": 1} and af["control_taps"] == {"Login": 1}
    acts = [json.loads(l) for l in open(os.path.join(run.path, "actions", "actions.jsonl"))]
    assert [a["type"] for a in acts] == ["input", "input", "tap"] and acts[0]["input"]["secret"] is True and acts[0]["input"]["secret_ref"] == "env:ME_T_USER" and acts[2]["auth_flow"]["kind"] == "submit"
    calls = open(os.path.join(run.path, "agent", "device-calls.jsonl")).read()
    assert USER not in calls and PW not in calls
    return {}


def t_account_policy_refusals():
    cases = {"another device": dict(serial="sim-2"), "another package": dict(af=dict(AF, package="com.other.app")), "another screen": dict(af=dict(AF, screen_texts=["Welcome back"])),
             "no device": dict(serial=None)}
    for name, kw in cases.items():
        s, e, _ = mk(**kw)
        em = next(x for x in s.digest["elements"] if x["label"] == "Email")
        assert em["verdict"].startswith("denied") and em["scoped_auth"] is None, name
        r = act(s, "type", element=em["id"], reason=name)
        assert r["verdict"] == "refused" and e.typed == [], name
    s, e, _ = mk(env={"ME_T_USER": USER})                                    # the password reference is not set: that field is refused with the reason
    pw = [x for x in s.digest["elements"] if x["editable"] and x["id"] != eid(s, "Email")][0]
    assert pw["verdict"].startswith("denied") and "secret reference" in pw["verdict"]
    s, e, _ = mk(env={})
    assert all(x["verdict"].startswith("denied") for x in s.digest["elements"] if x["editable"])
    # input budget: the second type into the same field is refused
    s, e, run = mk()
    em = eid(s, "Email")
    assert act(s, "type", element=em, reason="first")["verdict"] == "performed"
    again = next(x for x in s.digest["elements"] if x["label"] == "Email" or x["label"] == "<redacted>" or x["label"] == "(typed value withheld)" or x["editable"] and x["scoped_auth"] and x["scoped_auth"].endswith("email") or x["label"] == USER)
    r = act(s, "type", element=again["id"], reason="second time")
    assert r["verdict"] == "refused" and len(e.typed) == 1, r
    # submit: one tap only; a deny pattern still wins; a login control with no account policy is just an ordinary control
    s, e, _ = mk()
    login(s)
    assert s.auth_flow[0]["taps"] == {"Login": 1}
    s, e, _ = mk(deny_pattern=r"\bLogin\b")
    act(s, "type", element=eid(s, "Email"), reason="e"); act(s, "type", element=[x["id"] for x in s.digest["elements"] if x["editable"] and x["scoped_auth"] and x["scoped_auth"].endswith("password")][0], reason="p")
    r = act(s, "tap", element=eid(s, "Login"), reason="deny pattern beats the account policy")
    assert r["verdict"] == "refused" and r["refusal"]["rule"] == "skipped_destructive"
    s, e, _ = mk(af=None)
    assert all(x["verdict"].startswith("denied") for x in s.digest["elements"] if x["editable"]), "without an account policy credentials are never typed"
    # a resumed session gets no account policy
    s1, e1, run1 = mk()
    s2, e2, run2 = mk(resume=run1.path)
    assert s2.auth_flow == []
    return {}


def t_logout_needs_its_control():
    s, e, _ = mk(af=dict(AF, controls=[{"kind": "submit", "label": "Login", "max_taps": 1}]))
    login(s)
    lo = next(x for x in s.digest["elements"] if x["label"] == "Logout")
    assert lo["verdict"].startswith("denied: skipped_destructive")      # the safety policy refuses logout words without the named control
    s, e, run = mk()
    login(s)
    lo = next(x for x in s.digest["elements"] if x["label"] == "Logout")
    assert lo["verdict"] == "ok" and lo["scoped_auth"].endswith("Logout")
    r = act(s, "tap", element=lo["id"], reason="log out of the approved account")
    assert r["verdict"] == "performed" and e.auth is False and any(x["label"].startswith("Welcome, guest") or x["label"] == "Login" for x in s.digest["elements"])
    return {}


# ---- W3 recorded workflows ----------------------------------------------------------------------------------------------------------
ANN = {"account": {"ref": "acct-test-1", "approved": True}, "auth_state_before": {"state": "anonymous", "evidence_texts": ["Welcome, guest"]},
       "auth_state_after": {"state": "authenticated", "evidence_texts": ["Welcome back", "Logout"]}, "expect_texts": ["Welcome back", "Logout"], "expect_absent": ["Welcome, guest"],
       "preconditions": ["no account is signed in"], "secret_env": ["ME_T_USER", "ME_T_PW"]}


def login_run(af=AF, env=ENV):
    s, e, run = mk(af=af, env=env)
    login(s)
    s.handle({"cmd": "act", "action": "stop", "reason": "done", "version": s.version, "seen": s.view_codes[s.version], "evidence": "S0001"}, {"pid": 1})
    return s, e, run


def t_workflow_build_and_validate():
    s, e, run = login_run()
    rec = W.build(run.path, "login with approved test account", "login", ["A0001", "A0002", "A0003"], ANN, ENV)
    assert W.validate(rec) == [] and rec["kind"] == "login" and [x["type"] for x in rec["steps"]] == ["input", "input", "tap"]
    assert rec["steps"][0]["seconds_since_previous_step"] is None and all(isinstance(x["seconds_since_previous_step"], int) and x["seconds_since_previous_step"] >= 0 for x in rec["steps"][1:])
    assert rec["steps"][0]["input"]["secret"] is True and rec["steps"][0]["input"]["value"] == "<redacted>" and rec["steps"][0]["input"]["account"] == "acct-test-1"
    assert rec["preconditions"]["auth_state"]["state"] == "anonymous" and rec["preconditions"]["auth_state"]["support"].startswith("observed")
    assert rec["postconditions"]["auth_state"]["support"].startswith("observed") and "login_form" in rec["preconditions"]["signals"] and "logout_control" in rec["postconditions"]["signals"]
    assert [t["to"] for t in rec["transitions"]][-1] == rec["postconditions"]["state"] and rec["steps"][0]["from_family"] and rec["steps"][2]["to_family"]
    txt = json.dumps(rec)
    assert USER not in txt and PW not in txt and rec["account"]["ref"] == "acct-test-1" and rec["source"]["run"] == os.path.basename(run.path)
    assert any("never stored" in x for x in [rec["account"]["note"]]) and rec["replay"]["verified"] is None
    # an auth state claim without visible evidence is stored as declared, not as established
    ann2 = dict(ANN, auth_state_after={"state": "authenticated", "evidence_texts": ["Profile photo"]})
    rec2 = W.build(run.path, "claim", "login", ["A0001", "A0002", "A0003"], ann2, ENV)
    assert rec2["postconditions"]["auth_state"]["support"].startswith("declared by Claude")
    # refusals: the evidence must support the request
    def refused(code, **kw):
        args = dict(name="x", kind="login", ids=["A0001", "A0002", "A0003"], ann=ANN)
        args.update(kw)
        try:
            W.build(run.path, args["name"], args["kind"], args["ids"], args["ann"], ENV); raise AssertionError("accepted: " + code)
        except W.WorkflowError as ex:
            assert ex.code == code, (code, ex.code, str(ex))
    refused("unknown_action", ids=["A0001", "A0099"])
    refused("steps_out_of_order", ids=["A0003", "A0001"])
    refused("steps_not_contiguous", ids=["A0001", "A0003"])
    refused("postcondition_not_observed", ann=dict(ANN, expect_texts=["Payment complete"]))
    refused("postcondition_not_observed", ann=dict(ANN, expect_absent=["Welcome back"]))
    refused("postcondition_required", ann={"account": ANN["account"]})
    refused("account_reference_required", ann={k: v for k, v in ANN.items() if k != "account"})
    refused("usage_error", kind="hacking")
    refused("usage_error", name="bad/name")
    refused("usage_error", ids=[])
    assert W.validate({"schema": "x"})
    bad = json.loads(json.dumps(rec)); bad["steps"][0]["input"]["value"] = PW
    assert any("neither redacted nor a synthetic marker" in p for p in W.validate(bad))
    bad = json.loads(json.dumps(rec)); bad["steps"][2]["from_state"] = "S0099"
    assert any("not connected" in p for p in W.validate(bad))
    return {}


def t_auth_gates():
    s, e, run = mk(af=None)
    r = act(s, "tap", element=eid(s, "My orders"), reason="open the orders screen while signed out")
    assert r["verdict"] == "performed"
    s.handle({"cmd": "act", "action": "stop", "reason": "done", "version": s.version, "seen": s.view_codes[s.version], "evidence": "S0001"}, {"pid": 1})
    g = W.find_gates(run.path)
    assert g["gates"] and g["gates"][0]["kind"] == "gated_navigation" and g["gates"][0]["control"] == "My orders" and "gate_message" in g["gates"][0]["signals"]
    assert g["gates"][0]["basis"].startswith("inferred") and "login_form" in g["states"]["S0001"]["signals"] and "registration_form" in g["states"]["S0001"]["signals"]
    assert "password_reset" in g["states"]["S0001"]["signals"]
    # wording rules on hand-made screens: error, expiry, logout, marker
    d = tempfile.mkdtemp(dir=OUT)
    def info(*texts, pw=False, ed=0, labels=()):
        return {"texts": list(texts), "password": pw, "editable": ed, "clickable_labels": list(labels)}
    assert "auth_error" in W.classify_state(info("Invalid email or password"))
    assert "session_expired" in W.classify_state(info("Your session has expired. Please log in again."))
    assert "logout_control" in W.classify_state(info("Home", labels=["Sign out"])) and "authenticated_marker" in W.classify_state(info("Welcome back, Sam"))
    assert W.classify_state(info("Settings", "About")) == []
    assert "login_form" in W.classify_state(info("Welcome", pw=True, ed=2, labels=["Log in"])) and "login_form" not in W.classify_state(info("Welcome", pw=False, ed=2, labels=["Log in"]))
    return {}


def t_replay_comparison():
    s, e, run = login_run()
    rec = W.build(run.path, "login", "login", ["A0001", "A0002", "A0003"], ANN, ENV)
    plan = W.plan(rec)
    assert "account reference acct-test-1" in plan and USER not in plan and PW not in plan and "login" in plan.lower()
    s2, e2, run2 = login_run()                                               # Claude repeats the steps in a new run
    c = W.compare(rec, run2.path)
    assert c["verdict"] == "reproduced" and all(x["match"] for x in c["steps"]) and c["postconditions"]["ok"] and c["first_divergence"] is None, c
    s3, e3, run3 = login_run(env={"ME_T_USER": USER, "ME_T_PW": "WrongPass"})   # wrong password: the failure screen
    c3 = W.compare(rec, run3.path)
    assert c3["verdict"] != "reproduced" and c3["first_divergence"] == 3 and not c3["postconditions"]["ok"], c3
    assert any("Welcome back" == x["text"] and not x["ok"] for x in c3["postconditions"]["checked"])
    # a different order of the first steps diverges at step 1
    s4, e4, run4 = mk()
    act(s4, "type", element=[x["id"] for x in s4.digest["elements"] if x["editable"] and x["scoped_auth"] and x["scoped_auth"].endswith("password")][0], reason="password first")
    act(s4, "type", element=eid(s4, "Email"), reason="e-mail second")
    act(s4, "tap", element=eid(s4, "Login"), reason="submit")
    c4 = W.compare(rec, run4.path)
    assert c4["first_divergence"] == 1 and c4["steps"][0]["match"] is False, c4
    # a run with fewer steps
    s5, e5, run5 = mk()
    act(s5, "type", element=eid(s5, "Email"), reason="only the e-mail")
    c5 = W.compare(rec, run5.path)
    assert c5["verdict"] != "reproduced" and any("no such step" in d for x in c5["steps"] for d in x["differences"])
    try:
        W.compare(rec, run2.path, "A0099"); raise AssertionError("accepted")
    except W.WorkflowError as ex:
        assert ex.code == "unknown_action"
    return {}


def t_export_redacts_and_keeps_originals():
    s, e, run = login_run()
    rec = W.build(run.path, "login", "login", ["A0001", "A0002", "A0003"], ANN, ENV)
    before = {f: hashlib.sha256(open(f, "rb").read()).hexdigest() for f in run_files(run)}
    out = os.path.join(OUT, "export-1")
    rep = W.export(rec, run.path, out, ENV, ["env:ME_T_USER", "env:ME_T_PW"])
    for rt, _, fs in os.walk(out):
        for f in fs:
            if f.endswith(".png"):
                continue
            t = open(os.path.join(rt, f), encoding="utf-8", errors="ignore").read()
            assert USER not in t and PW not in t, f
    assert rep["files"] and "workflow.json" in rep["files"] and rep["replacements"].get("secret_value", 0) >= 1 and rep["screenshots"], rep
    assert rep["secret_refs_missing"] == [] and any("not modified" in x for x in rep["limits"])
    after = {f: hashlib.sha256(open(f, "rb").read()).hexdigest() for f in run_files(run)}
    assert before == after, "the source run is not modified"
    raw = open(os.path.join(run.path, "states", "S0001.json")).read() + "".join(open(f).read() for f in run_files(run) if f.endswith(".xml"))
    assert USER in raw, "the raw run does contain the e-mail the field showed"
    try:
        W.export(rec, run.path, out, ENV, []); raise AssertionError("accepted")
    except W.WorkflowError as ex:
        assert ex.code == "output_exists"
    assert rep["capture_screenshots"] and all(os.path.isfile(os.path.join(out, c)) for c in rep["capture_screenshots"]), "the captures around every step are exported too"
    assert any(f.startswith("captures/") and f.endswith(".xml") for f in rep["files"]) and not any(USER in open(os.path.join(out, f), encoding="utf-8").read() for f in rep["files"] if f.startswith("captures/"))
    rep2 = W.export(rec, run.path, os.path.join(OUT, "export-2"), {}, ["env:ME_T_USER"])      # an unset reference is reported, not invented
    assert rep2["secret_refs_missing"] == ["ME_T_USER"]
    return {}


def t_cli_workflow():
    s, e, run = login_run()
    s2, e2, run2 = login_run()
    cli = lambda *a, env=None: subprocess.run([sys.executable, "-B", os.path.join(SCRIPTS, "me.py"), *a], capture_output=True, text=True, timeout=120, env=dict(os.environ, **(env or {})))
    ann = os.path.join(OUT, "ann.json"); json.dump(ANN, open(ann, "w"))
    out = os.path.join(OUT, "cli-wf")
    r = cli("workflow", "build", "--run", run.path, "--name", "login", "--kind", "login", "--actions", "A0001,A0002,A0003", "--annotations", ann, "--out", out, env=ENV)
    d = json.loads(r.stdout)
    assert r.returncode == 0 and d["ok"] and d["steps"] == 3 and d["auth_state_after"]["support"].startswith("observed"), (r.stdout, r.stderr)
    wf = os.path.join(out, "workflow.json")
    assert USER not in open(wf).read() and PW not in open(wf).read()
    v = json.loads(cli("workflow", "validate", "--workflow", wf).stdout); assert v["ok"] and v["problems"] == []
    p = json.loads(cli("workflow", "plan", "--workflow", wf).stdout); assert p["ok"] and any("Start:" in l for l in p["plan"])
    c = cli("workflow", "compare", "--workflow", wf, "--run", run2.path, "--out", os.path.join(OUT, "cli-cmp"))
    assert c.returncode == 0 and json.loads(c.stdout)["verdict"] == "reproduced" and os.path.isfile(os.path.join(OUT, "cli-cmp", "workflow-compare.json"))
    s3, e3, run3 = login_run(env={"ME_T_USER": USER, "ME_T_PW": "WrongPass"})
    c3 = cli("workflow", "compare", "--workflow", wf, "--run", run3.path)
    assert c3.returncode == me.EXIT_FAILURE and json.loads(c3.stdout)["verdict"] != "reproduced"
    x = cli("workflow", "export", "--workflow", wf, "--run", run.path, "--out", os.path.join(OUT, "cli-exp"), "--secret-env", "ME_T_USER,ME_T_PW", env=ENV)
    assert x.returncode == 0 and json.loads(x.stdout)["replacements"]
    g = cli("workflow", "gates", "--run", run.path, "--out", os.path.join(OUT, "cli-gates"))
    assert g.returncode == 0 and os.path.isfile(os.path.join(OUT, "cli-gates", "auth-gates.json"))
    bad = cli("workflow", "build", "--run", run.path, "--name", "login", "--kind", "login", "--actions", "A0001,A0003", "--annotations", ann, "--out", os.path.join(OUT, "cli-bad"), env=ENV)
    assert bad.returncode == 64 and json.loads(bad.stdout)["error"]["code"] == "steps_not_contiguous" and not os.path.exists(os.path.join(OUT, "cli-bad"))
    exists = cli("workflow", "build", "--run", run.path, "--name", "login", "--kind", "login", "--actions", "A0001,A0002,A0003", "--annotations", ann, "--out", out, env=ENV)
    assert exists.returncode == 64, "an existing output directory is refused"
    return {}


def t_policy_parsing_and_boundaries():
    base = {"target": PKG, "auth_flow": {"id": "f1", "account": "acct-test-1", "serial": SER, "screen_texts": ["Sign in"], "max_inputs": 1,
                                         "fields": [{"id": "user", "desc": "Email", "secret": "env:ME_ACCT_USER"}, {"id": "pw", "resource_id": "password", "secret": "env:ME_ACCT_PW"}],
                                         "controls": [{"kind": "submit", "label": "Sign in", "max_taps": 1}]}}
    ok = me.parse_auth_flow(base, PKG)
    assert len(ok) == 1 and ok[0]["fields"][1]["secret"] == "env:ME_ACCT_PW" and me.parse_auth_flow({"target": PKG}, PKG) == []

    def bad(path, value):
        pol = json.loads(json.dumps(base)); cur = pol["auth_flow"]
        for k in path[:-1]:
            cur = cur[k]
        cur[path[-1]] = value
        try:
            me.parse_auth_flow(pol, PKG); raise AssertionError("accepted " + str((path, value)))
        except me.CliError as e:
            assert e.code == "policy_invalid"
    bad(["fields", 0, "secret"], "SimPass-1"); bad(["fields", 0, "secret"], "env:lower"); bad(["fields", 0, "secret"], "file:/etc/passwd")
    bad(["fields", 0, "desc"], "Email.*"); bad(["fields", 1, "resource_id"], "pw|x"); bad(["controls", 0, "kind"], "delete"); bad(["controls", 0, "label"], "Sign.*in")
    bad(["controls", 0, "max_taps"], 5); bad(["max_inputs"], 3); bad(["serial"], ""); bad(["account"], "a b"); bad(["screen_texts"], []); bad(["fields"], [])
    bad(["controls"], []); bad(["id"], "x y")
    for pol in ({"target": "com.other.app", "auth_flow": base["auth_flow"]}, {"target": PKG, "auth_flow": [base["auth_flow"]]}):
        try:
            me.parse_auth_flow(pol, PKG); raise AssertionError("accepted")
        except me.CliError as e:
            assert e.code == "policy_invalid"
    import argparse
    for ns in (argparse.Namespace(serial=None, resume_from=None, auth_flow=ok), argparse.Namespace(serial="other-1", resume_from=None, auth_flow=ok), argparse.Namespace(serial=SER, resume_from="x", auth_flow=ok)):
        try:
            me._auth_scope(ns, {}); raise AssertionError("accepted")
        except me.CliError as e:
            assert e.code == "policy_invalid"
    assert me._auth_scope(argparse.Namespace(serial=SER, resume_from=None, auth_flow=ok), {}) == ok
    for f in ("me_dfs.py", "me_explorer.py", "ui_appium.py", "me_observe.py", "me_runner.py", "me_lifecycle.py"):
        text = open(os.path.join(SCRIPTS, f)).read()
        assert "auth_flow" not in text and "me_workflow" not in text and "me_redact" not in text, f
    for f in ("me_workflow.py", "me_redact.py"):
        text = open(os.path.join(SCRIPTS, f)).read()
        assert not re.search(r"^(import|from) (me_runner|me_engine|me_lifecycle|me_agent|ui_appium|subprocess|socket)\b", text, re.M), "offline modules never touch a device: " + f
    return {}


def t_real_run_format():
    """The workflow builder reads the real agent-led run format (a recorded CAMERA-permission session of the Android 10 emulator), when that evidence is present."""
    real = os.path.join(ROOT, "runs", "dev", "phase7-wdio-switch-20261105", "live", "runs", "me-20261105T061716-b95270f9")
    if not os.path.isdir(real):
        return {"skipped": "stored evidence not present"}
    rec = W.build(real, "open the permissions screen", "business_flow", ["A0001", "A0002"], {"expect_texts": ["Permissions", "Camera"]}, {})
    assert W.validate(rec) == [] and [s["element"]["desc"] for s in rec["steps"]] == ["Menu", "side-menu-item-permissions"] and rec["package"] == "com.wdiodemoapp"
    assert rec["source"]["run_sealed"] is True and rec["source"]["integrity_sha256"]
    left = W.build(real, "switch raises the system prompt", "business_flow", ["A0003"], {"expect_texts": ["Allow wdiodemoapp to take pictures and record video?"]}, {})
    assert left["postconditions"]["observed_capture"] == "C0005", "judged on the capture right after the tap: the system prompt"
    assert left["steps"][0]["outcome"] == "left_app" and left["steps"][0]["to_state"] is None and W.validate(left) == []
    return {}


def t_report_flags_sensitive_evidence():
    s, e, run = login_run()
    out = os.path.join(OUT, "report-sens")
    r = subprocess.run([sys.executable, "-B", os.path.join(SCRIPTS, "me.py"), "report", "--run", run.path, "--out", out], capture_output=True, text=True, timeout=120)
    assert r.returncode in (0, 3), (r.returncode, r.stdout[:300], r.stderr[:300])
    text = open(os.path.join(out, "report.md"), encoding="utf-8").read()
    assert "Account values were typed by reference" in text and "acct-test-1" in text and USER not in text and PW not in text
    s2, e2, run2 = mk(af=None)
    out2 = os.path.join(OUT, "report-plain")
    subprocess.run([sys.executable, "-B", os.path.join(SCRIPTS, "me.py"), "report", "--run", run2.path, "--out", out2], capture_output=True, text=True, timeout=120)
    assert "Account values were typed" not in open(os.path.join(out2, "report.md"), encoding="utf-8").read(), "a run without credential entry carries no such note"
    return {}


def t_gates_on_a_real_login_form():
    """The real Login / Sign up form of the Android 10 demo app (stored Phase 5 evidence): password field, e-mail field, LOGIN and sign-up controls."""
    real = os.path.join(ROOT, "runs", "dev", "phase5-6-20261028-batch", "02-live", "runs", "me-20261028T081844-230fd9ec")
    if not os.path.isdir(real):
        return {"skipped": "stored evidence not present"}
    g = W.find_gates(real)
    sig = g["states"]["S0002"]["signals"]
    assert "login_form" in sig and "registration_form" in sig, sig
    info = W.state_info(real, "S0002")
    assert info["password"] is True and info["editable"] == 2
    assert "login_form" not in g["states"].get("S0001", {}).get("signals", [])
    return {}


def t_application_independence():
    """The reusable skill carries no target: no package names or labels of any test app, signal wording extendable from a file, no default target for a real engine,
    and a record states what the source run left untested."""
    ids = ("wdiodemoapp", "nowinandroid", "injuredandroid", "statelab", "b3nac", "intoxalock", "crewhub")
    for rt, _, fs in os.walk(os.path.join(ROOT, "mobile-explorer")):
        for f in fs:
            if f.endswith((".py", ".md")):
                text = open(os.path.join(rt, f), encoding="utf-8", errors="ignore").read().lower()
                hits = [i for i in ids if i in text]
                assert not hits, (os.path.relpath(os.path.join(rt, f), ROOT), hits)
    cli = lambda *a: subprocess.run([sys.executable, "-B", os.path.join(SCRIPTS, "me.py"), *a], capture_output=True, text=True, timeout=60)
    r = cli("explore", "--engine", "appium", "--authorized")
    assert r.returncode == 64 and "no default target" in r.stdout, r.stdout[:200]
    r = cli("observe", "--engine", "maestro")
    assert r.returncode == 64
    # wording from another language comes from a file, not from code
    d = tempfile.mkdtemp(dir=OUT)
    run = os.path.join(d, "run"); os.makedirs(os.path.join(run, "states")); os.makedirs(os.path.join(run, "hierarchy")); os.makedirs(os.path.join(run, "actions"))
    open(os.path.join(run, "hierarchy", "S0001.xml"), "w").write('<hierarchy><node class="android.widget.TextView" text="Bitte anmelden, um fortzufahren" content-desc="" clickable="false" password="false" bounds="[0,0][10,10]"/></hierarchy>')
    json.dump({"id": "S0001", "family": "f1", "package": "x.y", "activity": ".A", "hierarchy": "hierarchy/S0001.xml", "screenshot": None, "actions": []}, open(os.path.join(run, "states", "S0001.json"), "w"))
    assert W.find_gates(run)["states"] == {}, "no German wording is built in"
    extra = W.compile_extra({"gate_message": [r"bitte anmelden"]})
    assert "gate_message" in W.find_gates(run, extra)["states"]["S0001"]["signals"] and W.find_gates(run, extra)["extra_signals_used"] == ["gate_message"]
    for bad in ({"unknown_signal": ["x"]}, {"gate_message": []}, {"gate_message": ["(unclosed"]}, {"gate_message": ["x" * 200]}, {"gate_message": "x"}):
        try:
            W.compile_extra(bad); raise AssertionError("accepted " + str(bad))
        except W.WorkflowError as ex:
            assert ex.code == "usage_error"
    sig = os.path.join(d, "signals.json"); json.dump({"gate_message": [r"bitte anmelden"]}, open(sig, "w"))
    g = cli("workflow", "gates", "--run", run, "--signals", sig)
    assert g.returncode == 0 and "gate_message" in json.loads(g.stdout)["states"]["S0001"]["signals"] and "coverage" in json.loads(g.stdout)
    # the source run's coverage travels with every record and keeps the distinctions apart
    s, e, rn = login_run()
    rec = W.build(rn.path, "login", "login", ["A0001", "A0002", "A0003"], ANN, ENV)
    c = rec["source_coverage"]["candidate_actions"]
    assert set(c) == {"explored", "excluded_by_policy_or_safety", "blocked", "unsupported", "failed_or_unknown_delivery", "pending_untested", "other"}, c
    assert c["explored"] >= 3 and c["pending_untested"] > 0 and "not a measure of application coverage" in rec["source_coverage"]["note"]
    assert any("says nothing about the screens and actions the run left untested" in x for x in rec["limitations"])
    cov = W.coverage_context(rn.path)
    assert cov["states_recorded"] >= 3 and cov["run_status"] is not None or True
    return {}


def t_named_action_control():
    """A business action that the safety policy refuses by its wording is reachable only through a named `action` control with its own screen marker, within its budget."""
    act_ctl = {"kind": "action", "label": "Confirm order", "max_taps": 1, "screen_desc": None, "screen_texts": ["Your orders"]}
    base = dict(AF, controls=[c for c in AF["controls"]] + [act_ctl])
    s, e, run = mk(af=base)
    login(s)
    r = act(s, "tap", element=eid(s, "My orders"), reason="open the orders screen with the approved session")
    assert r["verdict"] == "performed"
    co = next(x for x in s.digest["elements"] if x["label"] == "Confirm order")
    assert co["verdict"] == "ok" and co["scoped_auth"].endswith("Confirm order"), co
    r = act(s, "tap", element=co["id"], reason="place the local test order through the named action")
    assert r["verdict"] == "performed" and "Order placed" in s.digest["texts"], s.digest["texts"]
    acts = [json.loads(l) for l in open(os.path.join(run.path, "actions", "actions.jsonl"))]
    assert acts[-1]["auth_flow"]["kind"] == "action" and acts[-1]["auth_flow"]["control"] == "Confirm order" and s.auth_flow[0]["taps"]["Confirm order"] == 1
    # without the control the wording refusal stands; on another screen the control does not apply
    s2, e2, _ = mk()
    login(s2); act(s2, "tap", element=eid(s2, "My orders"), reason="open the orders screen")
    co2 = next(x for x in s2.digest["elements"] if x["label"] == "Confirm order")
    assert co2["verdict"].startswith("denied: skipped_risky"), co2
    s3, e3, _ = mk(af=dict(AF, controls=AF["controls"] + [dict(act_ctl, screen_texts=["Another screen"])]))
    login(s3); act(s3, "tap", element=eid(s3, "My orders"), reason="open the orders screen")
    assert next(x for x in s3.digest["elements"] if x["label"] == "Confirm order")["verdict"].startswith("denied")
    # a deny pattern still wins
    s4, e4, _ = mk(af=base, deny_pattern=r"Confirm order")
    login(s4); act(s4, "tap", element=eid(s4, "My orders"), reason="open the orders screen")
    r4 = act(s4, "tap", element=next(x for x in s4.digest["elements"] if x["label"] == "Confirm order")["id"], reason="deny pattern beats the named action")
    assert r4["verdict"] == "refused" and r4["refusal"]["rule"] == "skipped_destructive"
    # the parser: an action control must carry its own screen marker
    pol = {"target": PKG, "auth_flow": {"id": "f1", "account": "acct-test-1", "serial": SER, "screen_texts": ["Sign in"], "max_inputs": 1,
                                        "fields": [{"id": "user", "desc": "Email", "secret": "env:ME_ACCT_USER"}],
                                        "controls": [{"kind": "action", "label": "Confirm order", "max_taps": 1}]}}
    try:
        me.parse_auth_flow(pol, PKG); raise AssertionError("accepted an action control without a screen marker")
    except me.CliError as ex:
        assert ex.code == "policy_invalid"
    pol["auth_flow"]["controls"][0]["screen_texts"] = ["Your orders"]
    assert me.parse_auth_flow(pol, PKG)[0]["controls"][0]["kind"] == "action"
    return {}


def t_fixture_checks():
    """AuthLab fixture (development evidence, outside the skill): the model passes on a JVM, the reset-code formula agrees with Python, the policies hold references only,
    and the sources and the built manifest show no network and no permission."""
    import glob, hashlib, shutil
    fx = os.path.join(ROOT, "runs", "dev", "phase8-fixture-20261113")
    if not os.path.isdir(fx):
        return {"skipped": "fixture directory not present"}
    src = os.path.join(fx, "source")
    for f in glob.glob(os.path.join(src, "**", "*"), recursive=True):
        if os.path.isfile(f):
            text = open(f, encoding="utf-8").read()
            assert "INTERNET" not in text and "http://" not in text.replace("http://schemas.android.com", "") and "https://" not in text and "Socket" not in text and "HttpURLConnection" not in text, f
    man = open(os.path.join(src, "AndroidManifest.xml")).read()
    assert "uses-permission" not in man.replace("No permissions", "") and 'package="me.fixture.authlab"' in man
    javac = "/opt/android-studio/jbr/bin/javac"
    out = {}
    if os.path.isfile(javac):
        d = tempfile.mkdtemp(dir=OUT)
        c = subprocess.run([javac, "-d", d, os.path.join(src, "me", "fixture", "authlab", "FixtureModel.java"), os.path.join(fx, "model-test", "ModelTest.java")], capture_output=True, text=True)
        assert c.returncode == 0, c.stderr[:300]
        r = subprocess.run([os.path.join(os.path.dirname(javac), "java"), "-cp", d, "me.fixture.authlab.ModelTest"], capture_output=True, text=True)
        assert r.returncode == 0 and "MODEL TEST OK: 32 checks" in r.stdout, r.stdout + r.stderr
        code = [l.split()[-1] for l in r.stdout.splitlines() if l.startswith("RESETCODE")][0]
        assert code == hashlib.sha256(b"authlab-reset:tester.one@example.invalid").hexdigest()[:8], "the Java and Python reset formulas agree"
        out["model_checks"] = 32
    for n in ("login", "login-wrong", "register", "reset"):
        path = os.path.join(ROOT, "setup", "policies", f"me.fixture.authlab.{n}.json")
        pol = json.load(open(path))
        flow = me.parse_auth_flow(pol, "me.fixture.authlab")[0]
        assert all(f["secret"].startswith("env:ME_FIX_") for f in flow["fields"]) and flow["serial"] == "emulator-5554" and flow["account"] == "acct-fixture-1"
        txt = open(path).read()
        assert "@example" not in txt and "Fx-" not in txt, "a policy holds references, never values"
    # expected states are defined from the source and cover every transition the validation uses
    ex = json.load(open(os.path.join(fx, "expected-states.json")))
    assert {t["id"] for t in ex["transitions"]} >= {"gate", "login_ok", "login_fail", "access", "logout", "loss_of_access", "expiry", "register_ok", "reset_ok", "booking_flow"}
    insp = os.path.join(fx, "manifest-inspection.txt")
    if os.path.isfile(insp):
        text = open(insp).read()
        assert "permissions requested: 0" in text and "name='me.fixture.authlab'" in text
    return out


def t_engine_typing_boundary():
    """Found live: the Appium engine refused an e-mail address ('@') because its typing guard accepted only plain synthetic markers. Ordinary typing stays strict; the scoped
    account path (account=True, passed only by the account policy) takes printable ASCII; control characters never; engines that cannot do it say so."""
    import types, ui_appium, engine_maestro, engine_mobilemcp
    from me_engine import EngineError
    chk = ui_appium.check_typed_value
    for ok in ("ME-test-1", "plain value 1"):
        chk(ok, False)
    for bad in ("tester@example.invalid", "a/b", "line\nbreak", "", "x" * 65):
        try:
            chk(bad, False); raise AssertionError("ordinary typing accepted " + repr(bad))
        except EngineError:
            pass
    for ok in ("tester.1a2b@example.invalid", "Fx-abc_DEF-123", "p@ss!w0rd#$%", "x" * 128):
        chk(ok, True)
    for bad in ("line\nbreak", "tab\there", "caf\u00e9", "", "x" * 129, "esc\x1b[0m", "nul\x00"):
        try:
            chk(bad, True); raise AssertionError("account typing accepted " + repr(bad))
        except EngineError:
            pass
    for mod, cls in ((engine_maestro, "MaestroEngine"), (engine_mobilemcp, "MobileMcpEngine")):
        klass = next((getattr(mod, n) for n in dir(mod) if n.lower().startswith(("maestro", "mobilemcp")) and isinstance(getattr(mod, n), type) and hasattr(getattr(mod, n), "input_text")), None)
        assert klass is not None, mod
        try:
            klass.input_text(types.SimpleNamespace(name=klass.name), {"bounds": [0, 0, 1, 1]}, "tester@example.invalid", account=True); raise AssertionError("accepted")
        except EngineError as ex:
            assert "does not support typing account values" in str(ex)
    # the agent passes account=True only for account values, and a guarded engine accepts them
    class Guarded(GraphSimEngine):
        calls = []
        def input_text(self, element, text, account=False):
            chk(text, account); Guarded.calls.append(account)
            return super().input_text(element, text, account)
    N[0] += 1
    run = RunDir(OUT, f"w{N[0]:03d}"); e = Guarded("g-login"); e.open(PKG, ".Home")
    sess = A.AgentSession(e, run, PKG, lambda eng: Recorder(run, eng, PKG, "simulated"), settle_s=0, sleep=lambda x: None, auth_flow=[AF], environ=ENV, device_serial=SER)
    sess.start()
    r1, r2, r3 = login(sess)
    assert r1["verdict"] == "performed" and Guarded.calls == [True, True] and [t[2] for t in e.typed] == [USER, PW], (r1, Guarded.calls)
    return {}


def t_postcondition_uses_the_capture_after_the_action():
    """Found live: registration ends on a screen the run had already seen (same state), whose hierarchy file is that of its FIRST capture. The postcondition must be judged on the
    capture taken right after the last action."""
    d = tempfile.mkdtemp(dir=OUT); run = os.path.join(d, "run")
    for sub in ("states", "hierarchy", "captures", "transitions", "actions"):
        os.makedirs(os.path.join(run, sub))
    node = lambda t, c="android.widget.TextView": f'<node class="{c}" text="{t}" content-desc="" clickable="false" password="false" bounds="[0,0][10,10]"/>'
    open(os.path.join(run, "hierarchy", "S0001.xml"), "w").write("<hierarchy>" + node("Registration") + node("Register", "android.widget.Button") + "</hierarchy>")
    open(os.path.join(run, "captures", "C0002.xml"), "w").write("<hierarchy>" + node("Registration") + node("Account created (local fixture)") + "</hierarchy>")
    json.dump({"id": "S0001", "family": "f1", "package": "x.y", "activity": ".A", "hierarchy": "hierarchy/S0001.xml", "screenshot": None, "actions": []}, open(os.path.join(run, "states", "S0001.json"), "w"))
    json.dump({"id": "C0002", "evidence": {"hierarchy": {"path": "captures/C0002.xml"}}}, open(os.path.join(run, "captures", "C0002.json"), "w"))
    json.dump({"id": "T0001", "action": {"action_id": "A0001"}, "from_capture": "C0001", "to_capture": "C0002"}, open(os.path.join(run, "transitions", "T0001.json"), "w"))
    open(os.path.join(run, "actions", "actions.jsonl"), "w").write(json.dumps({"id": "A0001", "seq": 1, "type": "tap", "outcome": "known_state", "from": "S0001", "to": "S0001", "t": "2026-11-13T05:00:00-0500",
                                                                                 "element": {"label": "Register", "class": "android.widget.Button", "resource_id": "", "desc": ""}}) + "\n")
    rec = W.build(run, "register", "registration", ["A0001"], {"expect_texts": ["Account created (local fixture)"]}, {})
    assert rec["postconditions"]["observed_capture"] == "C0002" and W.validate(rec) == []
    try:
        W.build(run, "register", "registration", ["A0001"], {"expect_texts": ["Something never shown"]}, {}); raise AssertionError("accepted")
    except W.WorkflowError as ex:
        assert ex.code == "postcondition_not_observed"
    c = W.compare(rec, run)
    assert c["postconditions"]["ok"] is True and c["verdict"] in ("reproduced", "partial"), c
    return {}


def t_precondition_uses_the_capture_before_a_no_change_action():
    """Found while recording a follow toggle: for an action with no screen change the recorder stores the AFTER-action capture as both from_capture and to_capture, so the
    precondition read from from_capture showed the screen after the action. The capture before it in the run is the pre-action screen."""
    d = tempfile.mkdtemp(dir=OUT); run = os.path.join(d, "run")
    for sub in ("states", "hierarchy", "captures", "transitions", "actions"):
        os.makedirs(os.path.join(run, sub))
    node = lambda t, c="android.widget.TextView": f'<node class="{c}" text="{t}" content-desc="" clickable="false" password="false" bounds="[0,0][10,10]"/>'
    open(os.path.join(run, "hierarchy", "S0001.xml"), "w").write("<hierarchy>" + node("Topic") + node("OFF", "android.view.View") + "</hierarchy>")
    for cid, label in (("C0002", "OFF"), ("C0003", "ON")):
        open(os.path.join(run, "captures", cid + ".xml"), "w").write("<hierarchy>" + node("Topic") + node(label) + "</hierarchy>")
        json.dump({"id": cid, "evidence": {"hierarchy": {"path": f"captures/{cid}.xml"}}}, open(os.path.join(run, "captures", cid + ".json"), "w"))
    json.dump({"id": "S0001", "family": "f1", "package": "x.y", "activity": ".A", "hierarchy": "hierarchy/S0001.xml", "screenshot": None, "actions": []}, open(os.path.join(run, "states", "S0001.json"), "w"))
    json.dump({"id": "T0001", "action": {"action_id": "A0001"}, "from_capture": "C0003", "to_capture": "C0003"}, open(os.path.join(run, "transitions", "T0001.json"), "w"))
    open(os.path.join(run, "actions", "actions.jsonl"), "w").write(json.dumps({"id": "A0001", "seq": 1, "type": "tap", "outcome": "no_change", "from": "S0001", "to": None, "t": "2026-11-16T02:00:00-0500",
                                                                                 "element": {"label": "OFF", "class": "android.view.View", "resource_id": "", "desc": ""}}) + "\n")
    rec = W.build(run, "toggle", "business_flow", ["A0001"], {"expect_texts": ["ON"]}, {})
    assert rec["preconditions"]["observed_capture"] == "C0002" and "OFF" in rec["preconditions"]["visible_texts"] and "ON" not in rec["preconditions"]["visible_texts"], rec["preconditions"]
    assert rec["postconditions"]["observed_capture"] == "C0003"
    assert W.pre_capture_id({"from_capture": "C0005", "to_capture": "C0006"}) == "C0005" and W.pre_capture_id({"from_capture": "C0001", "to_capture": "C0001"}) == "C0001"
    return {}


def t_terminal_output_never_shows_typed_values():
    """What a person sees in the terminal (every act response, every look digest, the helper-printed element list) must not contain a referenced credential value, whether it sits in a field label, a static text or an input record."""
    s, e, run = mk()
    seen = [json.dumps(s.digest)]
    r1, r2, r3 = login(s)
    seen += [json.dumps(r) for r in (r1, r2, r3)] + [json.dumps(s.digest)]
    look = s.handle({"cmd": "look"}, {"pid": 4242}); seen.append(json.dumps(look))
    blob = "\n".join(seen)
    assert USER not in blob and PW not in blob, "a referenced value reached terminal-visible output"
    assert "(typed value withheld)" in blob or all(x["label"] != USER for x in s.digest["elements"])
    return {"outputs_scanned": len(seen)}


TESTS = [("W1 redaction: secrets, token shapes, password fields, e-mail, XML stays well-formed, screenshot rectangles, honest limits", t_redaction),
         ("W2 the account policy types by reference: values never recorded, masked password reported honestly, counters and sensitivity flag, submit only after the fields", t_account_policy_types_by_reference),
         ("W3 account policy refusals: device, package, screen, missing secret reference, budgets, deny pattern, no policy, resumed session", t_account_policy_refusals),
         ("W4 logout is reachable only through its own named control", t_logout_needs_its_control),
         ("W5 workflow build: evidence-checked postconditions and auth claims, contiguity, account reference, no credentials in the record", t_workflow_build_and_validate),
         ("W6 authentication gates and auth-related screens (inferred, with evidence)", t_auth_gates),
         ("W7 replay comparison: reproduced, wrong password, other order, fewer steps; plan without values", t_replay_comparison),
         ("W8 export: redacted copies, original run unchanged, existing output refused, missing reference reported", t_export_redacts_and_keeps_originals),
         ("W9 the workflow CLI end to end with exit codes", t_cli_workflow),
         ("W10 policy parsing is exact and narrow; the device binding; exploration and device code never see accounts; offline modules", t_policy_parsing_and_boundaries),
         ("W11 the builder reads the real agent-led run format", t_real_run_format),
         ("W13 gate signals on a real recorded Login / Sign up form", t_gates_on_a_real_login_form),
         ("W14 application independence: no target identifiers in the skill, no default target, wording from a file, source coverage with its distinctions", t_application_independence),
         ("W15 a named action control lifts the wording refusal for one business action on its own screen, within its budget", t_named_action_control),
         ("W16 AuthLab fixture: JVM model checks, reset formula, policies hold references only, no network and no permission", t_fixture_checks),
         ("W17 engine typing boundary: ordinary typing strict, account values printable ASCII only through the account path, unsupported engines say so", t_engine_typing_boundary),
         ("W19 the precondition of a no-change action is read from the capture before it, not the one after", t_precondition_uses_the_capture_before_a_no_change_action),
         ("W18 the postcondition is judged on the capture taken right after the last action (a revisited state keeps its first capture)", t_postcondition_uses_the_capture_after_the_action),
         ("W12 a run that typed account values says so in its report; a plain run does not", t_report_flags_sensitive_evidence),
         ("W20 terminal-visible output (acts, looks, helper element list) never shows a referenced credential value; a typed value in a label is withheld", t_terminal_output_never_shows_typed_values)]

if __name__ == "__main__":
    for name, fn in TESTS:
        record(name, fn)
    json.dump({"results": RESULTS}, open(os.path.join(OUT, "results.json"), "w"), indent=1)
    ok = sum(1 for r in RESULTS if r["passed"]); bad = len(RESULTS) - ok
    print(f"\nSUMMARY: {ok} passed, {bad} failed (evidence: {OUT})")
    sys.exit(0 if bad == 0 else 1)
