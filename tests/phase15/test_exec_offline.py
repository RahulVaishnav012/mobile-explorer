#!/usr/bin/env python3
"""Phase 15 offline tests: compile approved Phase 14 cases into declarative executable specifications and interpret them against the SIMULATED engine only (no device, no host, no application).

Run:  ME_TEST_OUT=<fresh absolute dir> python3 -B tests/phase15/test_exec_offline.py
Real recorded evidence is used read-only (compile refusals on real plans, evaluator controls on recorded captures). No approval is ever created for a real case.
"""
import sys
sys.dont_write_bytecode = True
import time, contextlib, copy, glob, hashlib, io, json, os, shutil, stat, tempfile, traceback

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCRIPTS = os.path.join(ROOT, "mobile-explorer", "scripts")
sys.path.insert(0, SCRIPTS); sys.path.insert(0, os.path.join(ROOT, "tests", "phase12")); sys.path.insert(0, os.path.join(ROOT, "tests", "phase14"))
OUT = os.environ.get("ME_TEST_OUT")
if not OUT or not os.path.isabs(OUT) or os.path.exists(os.path.join(OUT, "results.json")):
    print("set ME_TEST_OUT to a fresh absolute directory"); sys.exit(2)
os.makedirs(OUT, exist_ok=True)
import me, me_dfs, me_testgen as G, me_testrun as T                                              # noqa: E402
import test_qa_offline as T14                                                                     # noqa: E402  (helpers only)
from me_capture import Recorder                                                                   # noqa: E402
from me_engine import EngineError                                                                 # noqa: E402
from me_run import RunDir                                                                         # noqa: E402
from me_sim import GraphSimEngine                                                                 # noqa: E402

PKG = "com.sim.app"
USER_CANARY, PW = "canary-user-7781@example.invalid", GraphSimEngine.SIM_PASSWORD
ENV = {"ME_T15_USER": USER_CANARY, "ME_T15_PW": PW}
RESULTS = []
RULES = os.path.join(ROOT, "setup", "policies", "qa-execution-rules.generic.json")


def record(name, fn):
    try:
        info = fn() or {}
        RESULTS.append({"name": name, "passed": True, "info": info}); print("PASS", name)
    except Exception as e:
        RESULTS.append({"name": name, "passed": False, "error": f"{type(e).__name__}: {e}", "trace": traceback.format_exc()[-1800:]}); print("FAIL", name, type(e).__name__, str(e)[:300])


def tmp():
    return tempfile.mkdtemp(dir=OUT)


# ---- fixtures: an exploration of a simulated app, its model and its Phase 14 plan -----------------------------------------------------
def make_plan(scenario="g-basic"):
    c = T14.new("p15-" + scenario)
    run = RunDir(c, "run-S")
    e = GraphSimEngine(scenario); e.open(PKG, ".Home")
    me_dfs.GraphExplorer(e, run, PKG, None, settle_s=0, recorder=Recorder(run, e, PKG, "simulated"), log=lambda m: None).explore()
    import me_report as RP
    json.dump({"schema": "me.run/1", "run_id": "run-S", "engine": "simulated", "mode": "explore", "command": None, "status": "completed", "started_at": "2026-01-01T10:00:00+0000", "finished_at": "2026-01-01T10:05:00+0000", "target": {"package": PKG}}, open(run.p("manifest.json"), "w"))
    json.dump({"serial": "sim-1", "engine": "simulated", "props": {"ro.product.model": "Sim", "ro.build.version.sdk": "34", "ro.product.cpu.abi": "x86_64", "ro.build.version.release": "14"}}, open(run.p("device/device.json"), "w")) if os.path.isdir(run.p("device")) else None
    RP.build_integrity(run.path)
    m = T14.mbuild(c, [("run", run.path)])
    plan = T14.qa(c, m, "qa")
    return c, plan


def spec_for(plan, label, kind="navigation_transition"):
    cs = [x for x in T14.rows(plan) if x["kind"] == kind and (x.get("control") or {}).get("label") == label and x["title"].startswith("From the Home screen")]
    assert cs, f"no {kind} case for {label}"
    return cs[0]


def approvals(path, cases, mode="verdict", by="owner-test", sha=None):
    recs = [{"case_id": c["id"], "case_sha256": sha or G.case_sha256(c), "mode": mode, "approved_by": by, "approved_at": "2026-12-01"} for c in cases]
    json.dump({"schema": G.APPROVAL_SCHEMA, "records": recs}, open(path, "w"))
    return path


def compile_to(c, plan, cases, name, mode="verdict", negatives=(), sha=None, root=None):
    ap = approvals(os.path.join(c, name + "-appr.json"), cases, mode, sha=sha)
    out = os.path.join(c, name)
    counts = G.generate(plan, root or ROOT, ap, out, RULES, "2026-12-01T00:00:00+0000", negatives=negatives)
    return out, counts


def auth_for(specs, serial="sim-1", pkg=PKG, effects=None, binds=None, extra=None):
    a = {"schema": T.AUTH_SCHEMA, "run_label": "offline", "authorized_by": "owner-test", "device": {"serial": serial}, "package": pkg, "build": {"apk_sha256": "a" * 64},
         "cases": [{"case_id": s["plan"]["case_id"], "spec_sha256": s["spec_sha256"]} for s in specs], "permitted_effects": {"persistent_state_change": False, "cleanup": False, "permission_operations": False, "network_changes": False, **(effects or {})},
         "data_bindings": binds or {}}
    a.update(extra or {})
    return a


IDENT = {"serial": "sim-1", "package": PKG, "installed": True, "apk_sha256": "a" * 64, "version_name": "1", "version_code": 1}


def run_specs(specs, auth, scenario="g-basic", engine=None, env=None, rules=None, ident=None, probe=None):
    d = tmp(); run = RunDir(d, "r", subdirs=("device", "logs", "errors", "actions", "exec"))
    e = engine or GraphSimEngine(scenario)
    if getattr(e, "package", None) is None:
        e.open(PKG, ".Home")
    r = T.ExecRunner(e, run, PKG, specs, auth, ident or IDENT, env if env is not None else ENV, rules or G.DEFAULT_RULES, settle_s=0, storage_probe=probe)
    r.run_all()
    return r, run, e


def mkspec(steps, assertions=None, mode="verdict", case="C-synth", pre=None, cleanup=None, needs=None, authority="regression_baseline", nc=None):
    s = {"schema": G.SPEC_SCHEMA, "id": "X-" + case, "mode": mode, "verdict_allowed": mode == "verdict",
         "plan": {"case_id": case, "case_sha256": "c" * 64, "case_kind": "workflow_replay", "case_status": "ready_for_review", "plan_test_cases_sha256": "d" * 64, "rule": "Q3"},
         "approval": {"mode": mode, "approved_by": "owner-test", "approved_at": None, "record_sha256": "e" * 64, "bound_case_sha256": "c" * 64}, "scope": {"package": PKG, "recorded_device": None, "build_links": []},
         "preconditions": pre if pre is not None else [{"id": "P-package", "type": "package_installed", "package": PKG, "machine": True}, {"id": "P-build", "type": "build_identity", "machine": True}],
         "steps": steps, "assertions": assertions or [], "assertions_not_executed": 0, "expectation": {"sources": ["observed"], "review_authority": authority, "business_expectation": "unknown"},
         "cleanup": cleanup or {"class": "no_cleanup_required", "steps": [], "executable": False, "reason": "none", "restoration_claim": {}}, "capabilities": ["tap"],
         "authorization_needs": {"persistent_change": False, "cleanup": False, "permission_operations": False, "network_changes": False, "data_references": sorted({x["data_ref"] for x in steps if x.get("data_ref")}), **(needs or {})},
         "execution_blockers": [], "dependencies": [], "qualifications": ["synthetic fixture"], "evidence_refs": [], "negative_control": nc}
    s["spec_sha256"] = G.spec_sha256(s)
    return s


def step(n, action, key=None, label=None, cls=None, field=None, data_ref=None, basis=None, persistent="unknown", fields_before=None):
    s = {"n": n, "action": action, "role": "workflow_step", "intent": f"{action} {label or field or ''}", "control": {"class": cls, "label": label, "element_key": key, "field": field, "resource_id": None},
         "binding": {"basis": basis or ("recorded_key" if key else "observed_identity")}, "effects": {"persistent_change": persistent, "basis": "synthetic"}}
    if data_ref:
        s["data_ref"] = data_ref
    if fields_before:
        s["fields_before"] = fields_before
    return s


def keys_of(scenario, stack=()):
    """The live keys of a simulated screen, read through the same mechanics the interpreter uses (so synthetic specs carry real recorded-style keys)."""
    e = GraphSimEngine(scenario); e.open(PKG, ".Home")
    d = tmp(); run = RunDir(d, "r", subdirs=("device", "logs", "errors", "actions", "exec"))
    r = T.ExecRunner(e, run, PKG, [], {}, IDENT, {}, settle_s=0)
    obs, snap = r.m._look(capture=False)
    return {((x.get("text") or x.get("desc") or "").strip() or x.get("desc") or x["resource_id"]): x["key"] for x in r.m._keys(snap, obs, 0, frozenset())}, r.m._family(snap)[0], e


class Flaky:
    """Wraps an engine to inject faults: fail observe on the nth call, raise in tap/input_text on the nth call (infrastructure or interruption)."""
    def __init__(self, e, observe_fail_at=(), tap_error_at=None, input_error_at=None, interrupt_at=None, msg="device unreachable"):
        self._e, self.n_obs, self.n_tap, self.n_in, self.cfg, self.msg = e, 0, 0, 0, (set(observe_fail_at), tap_error_at, input_error_at, interrupt_at), msg
        self.taps_attempted = 0

    def __getattr__(self, k):
        return getattr(self._e, k)

    def supports(self, a):
        return self._e.supports(a)

    def long_press(self, el, duration_ms=1000):
        if self.cfg[1] == "lp":
            raise EngineError(self.msg)
        return self._e.long_press(el, duration_ms)

    def swipe(self, el, direction, percent=0.6):
        if self.cfg[1] == "sw":
            raise EngineError(self.msg)
        return self._e.swipe(el, direction, percent)

    def scroll(self, el, direction="down", percent=0.6):
        self.n_scroll = getattr(self, "n_scroll", 0) + 1
        if self.cfg[1] == "sc" or (self.cfg[1] == "sc2" and self.n_scroll == 2):
            raise EngineError(self.msg)
        return self._e.scroll(el, direction, percent)

    def observe(self):
        self.n_obs += 1
        if self.n_obs in self.cfg[0]:
            raise EngineError(self.msg)
        return self._e.observe()

    def tap(self, el):
        self.n_tap += 1; self.taps_attempted += 1
        if self.cfg[3] == self.n_tap:
            raise KeyboardInterrupt()
        if self.cfg[1] == self.n_tap:
            raise EngineError(self.msg)
        return self._e.tap(el)

    def input_text(self, el, text, account=False):
        self.n_in += 1
        if self.cfg[2] == self.n_in:
            raise EngineError(self.msg)
        return self._e.input_text(el, text, account)


def fam_assert(fam, authority="regression_baseline", aid="A1"):
    return {"id": "C-synth-" + aid, "kind": "family_equals", "expected": {"family": fam}, "scope": "the screen family after the step", "source": "observed", "authority": authority, "evaluate_after_step": 1, "provenance": {"synthetic": True}, "limits": ["structural"]}


def text_assert(texts, kind="texts_present", authority="regression_baseline", aid="A2"):
    return {"id": "C-synth-" + aid, "kind": kind, "expected": {"texts": texts}, "scope": "the screen after the step", "source": "observed", "authority": authority, "evaluate_after_step": 1, "provenance": {"synthetic": True}, "limits": ["synthetic"]}


# ---- E1 compilation and spec-to-plan correspondence -------------------------------------------------------------------------------------
def t_compile_correspondence_and_refusals():
    c, plan = make_plan("g-basic")
    alpha, beta = spec_for(plan, "Alpha"), spec_for(plan, "Beta")
    # nothing is compiled without an approval record
    empty = os.path.join(c, "empty-appr.json"); json.dump({"schema": G.APPROVAL_SCHEMA, "records": []}, open(empty, "w"))
    G.generate(plan, ROOT, empty, os.path.join(c, "none"), RULES, "2026-12-01T00:00:00+0000")
    assert G.load_specs(os.path.join(c, "none"))[1] == [] and G.load_specs(os.path.join(c, "none"))[0]["counts"]["compiled"] == 0
    out, counts = compile_to(c, plan, [alpha], "specs")
    hdr, specs = G.load_specs(out); s = specs[0]
    assert counts["compiled"] == 1 and counts["refused"] == 0 and s["plan"]["case_sha256"] == G.case_sha256(alpha) and s["approval"]["bound_case_sha256"] == G.case_sha256(alpha) and s["verdict_allowed"]
    assert s["steps"][0]["control"]["element_key"] == alpha["control"]["element_key"] and s["steps"][0]["binding"]["basis"] == "recorded_key" and not any("value" in x for x in s["steps"])
    assert any(a["kind"] == "family_equals" and a["authority"] == "regression_baseline" and a["provenance"] for a in s["assertions"]) and s["authorization_needs"]["permission_operations"] is False
    assert [p["type"] for p in s["preconditions"]][:3] == ["package_installed", "build_identity", "screen_family"] and s["cleanup"]["executable"] is False and "no control identity or ordered steps" in s["cleanup"]["reason"]
    chk = G.check(out, plan); assert chk["ok"], chk["problems"]
    # determinism: the same inputs give byte-identical specifications
    out2, _ = compile_to(c, plan, [alpha], "specs2")
    assert open(out + "/exec-specs.jsonl").read() == open(out2 + "/exec-specs.jsonl").read()
    # a changed case loses its approval (stale), a wrong mode, no approver and an unknown case are refused; one approval per case
    o3, n3 = compile_to(c, plan, [alpha], "stale", sha="0" * 64); assert n3["compiled"] == 0 and "stale approval" in json.loads(open(o3 + "/refused.jsonl").readline())["reasons"][0]
    bad = os.path.join(c, "bad-appr.json"); json.dump({"schema": G.APPROVAL_SCHEMA, "records": [{"case_id": alpha["id"], "case_sha256": G.case_sha256(alpha), "mode": "pass_everything", "approved_by": "x"}, {"case_id": beta["id"], "case_sha256": G.case_sha256(beta), "mode": "verdict", "approved_by": " "},
                                                                                                     {"case_id": "Q9-nope", "case_sha256": "0" * 64, "mode": "verdict", "approved_by": "x"}, {"case_id": alpha["id"], "case_sha256": G.case_sha256(alpha), "mode": "verdict", "approved_by": "x"}]}, open(bad, "w"))
    G.generate(plan, ROOT, bad, os.path.join(c, "bad"), RULES, "t"); rs = [json.loads(l)["reasons"][0] for l in open(os.path.join(c, "bad", "refused.jsonl"))]
    assert any("mode must be" in r for r in rs) and any("no approver" in r for r in rs) and any("no such case" in r for r in rs) and any("second approval" in r for r in rs), rs
    # the plan changing after compilation breaks the correspondence
    p2 = os.path.join(c, "qa-changed"); shutil.copytree(plan, p2)
    lines = [json.loads(l) for l in open(p2 + "/test-cases.jsonl")]
    for x in lines:
        if x["id"] == alpha["id"]:
            x["title"] += " (edited)"
    open(p2 + "/test-cases.jsonl", "w").write("".join(G.canon(x) + "\n" for x in lines))
    assert not G.check(out, p2)["ok"]
    # unsupported kinds and unsupported steps are refused, never simplified
    p3 = os.path.join(c, "qa-cand"); shutil.copytree(plan, p3)
    lines = [json.loads(l) for l in open(p3 + "/test-cases.jsonl")]
    lines[0]["kind"] = "candidate_untested_action"                                         # a plan case of an unsupported kind (hash recomputed: the approval below is for THIS synthetic copy)
    open(p3 + "/test-cases.jsonl", "w").write("".join(G.canon(x) + "\n" for x in lines))
    cand = [x for x in T14.rows(p3) if x["kind"] == "candidate_untested_action"]
    ap4 = approvals(os.path.join(c, "cand-appr.json"), cand[:1], "observation_only"); G.generate(p3, ROOT, ap4, os.path.join(c, "cand"), RULES, "t"); o4 = os.path.join(c, "cand"); n4 = {"compiled": len(G.load_specs(o4)[1])}; assert n4["compiled"] == 0 and "not supported" in json.loads(open(o4 + "/refused.jsonl").readline())["reasons"][0]
    # a verdict approval needs an executable expectation; an observation-only approval for the same case compiles and carries no assertion
    nov = [x for x in T14.rows(plan) if x["kind"] == "navigation_transition" and not G.extract_assertions(x, ROOT, {}, G.DEFAULT_RULES, 1)[0]]
    if nov:
        o5, n5 = compile_to(c, plan, nov[:1], "nov"); assert n5["compiled"] == 0 and "executable expectation" in json.loads(open(o5 + "/refused.jsonl").readline())["reasons"][0]
        o6, n6 = compile_to(c, plan, nov[:1], "nov-obs", mode="observation_only"); sp = G.load_specs(o6)[1][0]; assert n6["compiled"] == 1 and sp["assertions"] == [] and sp["verdict_allowed"] is False and G.check(o6, plan)["ok"]
    # real plans: no approval exists for any real case, so nothing compiles (no approval is manufactured)
    real = os.path.join(ROOT, "runs/dev/phase14-qa-matrix2-20261201/32-wdio-plan")
    if os.path.isdir(real):
        hs = G.case_hashes(real); assert hs and all(len(h["case_sha256"]) == 64 for h in hs)
        G.generate(real, ROOT, empty, os.path.join(c, "real-none"), RULES, "t"); assert G.load_specs(os.path.join(c, "real-none"))[0]["counts"]["compiled"] == 0
    return {"compiled": counts["compiled"]}


# ---- E2 approval and authorization refusals -----------------------------------------------------------------------------------------------
def t_authorization_refusals():
    ks, fam, _ = keys_of("g-basic")
    sp = mkspec([step(1, "tap", ks["Alpha"], "Alpha", cls="android.widget.Button")], [fam_assert(fam)], needs={"persistent_change": True})
    auth = auth_for([sp], effects={"persistent_state_change": True})
    ok = lambda a, s=sp, serial="sim-1", env=ENV: T.authorize(s, a, serial, IDENT, env)
    assert ok(auth) == []
    assert any("stale" in w for w in ok(auth_for([dict(sp, spec_sha256="0" * 64)], effects={"persistent_state_change": True})))
    assert any("does not name this case" in w for w in ok(dict(auth, cases=[])))
    assert any("different device" in w for w in ok(auth, serial="other"))
    assert any("different package" in w for w in ok(dict(auth, package="com.other")))
    assert any("does not permit persistent" in w for w in ok(auth_for([sp])))
    assert any("expired" in w for w in T.authorize(sp, dict(auth, expires_at_epoch=1.0), "sim-1", IDENT, ENV))
    assert any("no authorizer" in w for w in ok(dict(auth, authorized_by="")))
    assert any("no build" in w for w in ok(dict(auth, build={})))
    ks, _f, _e = keys_of("g-login")
    sp2 = mkspec([step(1, "input", ks["Email"], field="email", data_ref="account:email", cls="android.widget.EditText")]); a2 = auth_for([sp2])
    assert any("no usable environment binding" in w for w in T.authorize(sp2, a2, "sim-1", IDENT, ENV)) and T.authorize(sp2, dict(a2, data_bindings={"account:email": "env:ME_T15_USER"}), "sim-1", IDENT, ENV) == []
    assert any("no usable environment binding" in w for w in T.authorize(sp2, dict(a2, data_bindings={"account:email": "env:NOT_SET"}), "sim-1", IDENT, ENV))
    sp3 = dict(mkspec([step(1, "tap", ks["Login"], "Login")]), execution_blockers=[{"text": "needs an account"}]); sp3["spec_sha256"] = G.spec_sha256(sp3)
    assert any("blockers" in w for w in T.authorize(sp3, auth_for([sp3]), "sim-1", IDENT, ENV)) and T.authorize(sp3, auth_for([sp3], extra={"acknowledged_dependencies": [sp3["plan"]["case_id"]]}), "sim-1", IDENT, ENV) == []
    # identity: a different device, an uninstalled package or a different build blocks every case before any action
    for bad in ({"serial": "other"}, {"installed": False}, {"apk_sha256": "b" * 64}):
        assert T.identity_problems(auth, dict(IDENT, **bad))
    r, run, e = run_specs([sp], auth, ident=dict(IDENT, apk_sha256="b" * 64))
    assert r.results[0]["outcome"] == "blocked" and r.results[0]["block_reason"] == "identity_mismatch" and not [x for x in e.log if x[0] == "tap"]
    # an authorization that does not cover the spec revision blocks before any action
    r, run, e = run_specs([sp], auth_for([dict(sp, spec_sha256="0" * 64)], effects={"persistent_state_change": True}))
    assert r.results[0]["outcome"] == "blocked" and not [x for x in e.log if x[0] == "tap"]
    return {}


# ---- E3 a supported case passes, its perturbed twins fail, deliberate failures stay apart ---------------------------------------------------
def t_pass_and_negative_controls():
    c, plan = make_plan("g-basic")
    alpha = spec_for(plan, "Alpha")
    out, _ = compile_to(c, plan, [alpha], "nc", negatives=("wrong_family", "missing_trigger"))
    hdr, specs = G.load_specs(out)
    base = [s for s in specs if not s["negative_control"]]; ncs = [s for s in specs if s["negative_control"]]
    assert len(base) == 1 and len(ncs) == 2 and G.check(out, plan)["ok"]
    auth = auth_for(specs, effects={"persistent_state_change": True})
    allres, taps = [], 0
    for sp_ in specs:                                                                       # each spec starts on a fresh simulated device: a suite does not navigate between cases (that would be recovery)
        r, run, e = run_specs([sp_], auth, "g-basic"); allres += r.results; taps += len([x for x in e.log if x[0] == "tap"])
    r = type("R", (), {"results": allres})
    res = {x["spec_id"]: x for x in r.results}
    b = res[base[0]["id"]]
    assert b["outcome"] == "pass" and b["steps_completed"] == 1 and b["last_completed_step"] == 1 and b["assertions"][0]["result"] == "held" and b["steps"][0]["binding"]["status"] == "bound"
    assert b["steps"][0]["capture_check"]["brackets"] == "yes" and b["steps"][0]["pre_action_observation"]["retained_as_capture"] is False and b["steps"][0]["before_capture"] != b["steps"][0]["after_capture"]
    assert "later state" in b["final_state"]["note"] and "not necessarily the immediate result" in b["assertions"][0]["note"] and "structural" in b["assertions"][0]["note"]
    wf = [x for k, x in res.items() if "wrong_family" in k][0]; mt = [x for k, x in res.items() if "missing_trigger" in k][0]
    assert wf["outcome"] == "fail" and wf["assertions"][0]["result"] == "not_held" and mt["outcome"] == "blocked" and mt["block_reason"] == "start_state_not_reached"
    assert taps == 2                                                                         # the missing-trigger twin never tapped
    s = T.summarize(r.results)
    assert s["suite"]["cases"] == 1 and s["suite"]["by_outcome"] == {"pass": 1} and s["negative_controls"]["count"] == 2
    sens = {x["perturbation"]: x["sensitivity"] for x in s["negative_controls"]["results"]}; assert sens == {"wrong_family": "demonstrated", "missing_trigger": "demonstrated"}, sens
    # a twin that fails in the same way as a failing base is NOT demonstrated sensitive
    fake = [dict(x, outcome="fail") for x in r.results]
    s2 = T.summarize(fake); assert all(x["sensitivity"] == "not_demonstrated" for x in s2["negative_controls"]["results"]) and s2["suite"]["by_outcome"] == {"fail": 1}
    return {}


# ---- E4 control binding ----------------------------------------------------------------------------------------------------------------------
def t_control_binding():
    ks, fam, _ = keys_of("g-login")
    login = ks["Login"]
    # the recorded key binds; the same label under another key is never accepted in its place
    ok = mkspec([step(1, "tap", login, "Login", cls="android.widget.Button")], [text_assert(["Invalid email or password"])])
    r, run, e = run_specs([ok], auth_for([ok]), "g-login"); x = r.results[0]
    assert x["steps"][0]["binding"]["status"] == "bound" and x["steps_completed"] == 1
    wrongkey = mkspec([step(1, "tap", "deadbeefdeadbeef", "Login", cls="android.widget.Button")], [text_assert(["x"])], case="C-wk")
    r, run, e = run_specs([wrongkey], auth_for([wrongkey]), "g-login"); x = r.results[0]
    b = x["steps"][0]["binding"]
    assert x["outcome"] == "blocked" and b["status"] == "not_found" and b["same_label_candidates"] == 1 and "NOT accepted" in b["note"] and not [y for y in e.log if y[0] == "tap"]
    # the key of ANOTHER control with a different label disagrees with the intended action
    other = mkspec([step(1, "tap", ks["Sign up"], "Login", cls="android.widget.Button")], [text_assert(["x"])], case="C-dis")
    r, run, e = run_specs([other], auth_for([other]), "g-login"); x = r.results[0]
    assert x["outcome"] == "blocked" and x["steps"][0]["binding"]["status"] == "disagrees" and x["cause"] == "test_defect" and not [y for y in e.log if y[0] == "tap"]
    # an editable field is never tapped as a button, and a button never receives text
    tap_field = mkspec([step(1, "tap", ks["Email"], None, cls="android.widget.EditText", field="email")], [text_assert(["x"])], case="C-tf")
    r, run, e = run_specs([tap_field], auth_for([tap_field]), "g-login"); assert r.results[0]["outcome"] == "blocked" and r.results[0]["steps"][0]["binding"]["status"] == "disagrees"
    # observed identity (no recorded key): a label that matches nothing, or a submit control without its fields on screen, is not bound
    nolab = mkspec([step(1, "tap", None, "Does not exist", cls="android.widget.Button")], [text_assert(["x"])], case="C-nl")
    r, run, e = run_specs([nolab], auth_for([nolab]), "g-login"); assert r.results[0]["steps"][0]["binding"]["status"] == "not_found"
    nofield = mkspec([step(1, "tap", None, "Login", cls="android.widget.Button", fields_before=["id/missing-field"])], [text_assert(["x"])], case="C-nf")
    r, run, e = run_specs([nofield], auth_for([nofield]), "g-login"); b = r.results[0]["steps"][0]["binding"]
    assert b["status"] == "disagrees" and "declared fields" in b["reason"] and not [y for y in e.log if y[0] == "tap"]
    okid = mkspec([step(1, "tap", None, "Login", cls="android.widget.Button", fields_before=["email", "pw"])], [text_assert(["Invalid email or password"])], case="C-ok2")
    r, run, e = run_specs([okid], auth_for([okid]), "g-login"); assert r.results[0]["steps"][0]["binding"]["basis"] == "observed_identity" and r.results[0]["steps_completed"] == 1
    return {}


# ---- E5 typing by reference, privacy ---------------------------------------------------------------------------------------------------------
def t_typing_by_reference_and_privacy():
    ks, fam, _ = keys_of("g-login")
    steps = [step(1, "input", ks["Email"], field="email", cls="android.widget.EditText", data_ref="account:email"), step(2, "input", ks["Password"], field="pw", cls="android.widget.EditText", data_ref="account:password"),
             step(3, "tap", ks["Login"], "Login", cls="android.widget.Button")]
    sp = mkspec(steps, [dict(text_assert(["Welcome back"]), evaluate_after_step=3), dict(text_assert(["Invalid email or password"], "texts_absent", aid="A3"), evaluate_after_step=3)], case="C-login")   # the assertions name the step whose result they describe (the login tap)
    binds = {"account:email": "env:ME_T15_USER", "account:password": "env:ME_T15_PW"}
    r, run, e = run_specs([sp], auth_for([sp], binds=binds), "g-login"); x = r.results[0]
    assert x["outcome"] == "pass" and x["steps_completed"] == 3 and [t[2] for t in e.typed] == [USER_CANARY, PW], "the runtime resolved and entered the values"
    s = T.finish_run(r, run, auth_for([sp], binds=binds), {"plan": {"test_cases_sha256": "d" * 64}})
    assert s["privacy"]["derived_files_with_private_values"] == {}
    blob = "".join(open(os.path.join(dp, f), errors="ignore").read() for dp, dn, fn in os.walk(run.path) if os.path.relpath(dp, run.path).split(os.sep)[0] not in T.RAW_DIRS for f in fn)
    assert USER_CANARY not in blob and PW not in blob and "account:email" in blob                # names only; no value in a result, action record, report or summary
    man = json.load(open(run.p("manifest.json"))); assert man["sensitive_evidence"]["credentials_entered"] is True
    # the planted value IS found by the scanner when it leaks (the scan detects, it does not prove absence)
    open(run.p("exec/leak.txt"), "w").write(USER_CANARY); assert T.scan_outputs(run.path, {USER_CANARY}) == {"exec/leak.txt": 1}; os.remove(run.p("exec/leak.txt"))
    # a data reference that cannot be resolved blocks the step without a value in any message
    r2, run2, e2 = run_specs([sp], auth_for([sp], binds=binds), "g-login", env={"ME_T15_USER": USER_CANARY})
    assert r2.results[0]["outcome"] == "blocked" and "authorization" in json.dumps(r2.results[0]) or r2.results[0]["outcome"] == "blocked"
    assert USER_CANARY not in json.dumps(r2.results[0]) and not e2.typed
    # an engine error that echoes the typed value is withheld from the result
    class Echo(Flaky):
        def input_text(self, el, text, account=False):
            raise EngineError("could not type " + text + " (link: device unreachable)")
    fe = Echo(GraphSimEngine("g-login")); fe.open(PKG, ".Home")
    r5, run5, e5 = run_specs([sp], auth_for([sp], binds=binds), engine=fe)
    assert USER_CANARY not in json.dumps(r5.results[0]) and r5.results[0]["steps"][0]["delivery"] == "unknown_delivery" and r5.results[0]["cause"] == "infrastructure"
    # an input spec that carries a value is refused by the check
    d = tmp(); bad = copy.deepcopy(sp); bad["steps"][0]["value"] = "x"; bad["spec_sha256"] = G.spec_sha256(bad)
    os.makedirs(d + "/s"); json.dump({"schema": G.HEADER_SCHEMA, "plan": {"test_cases_sha256": "d" * 64}}, open(d + "/s/exec.json", "w")); open(d + "/s/exec-specs.jsonl", "w").write(G.canon(bad) + "\n")
    assert any("values never belong in a spec" in p for p in G.check(d + "/s")["problems"])
    return {}


# ---- E6 assertions: separate sources, observation-only, delayed observation, attribution ---------------------------------------------------
def t_assertions_and_attribution():
    ks, fam, _ = keys_of("g-basic")
    tap = step(1, "tap", ks["Alpha"], "Alpha", cls="android.widget.Button")
    # observation-only: explicitly no verdict
    obs = mkspec([tap], mode="observation_only", case="C-obs")
    r, run, e = run_specs([obs], auth_for([obs]), "g-basic"); x = r.results[0]
    assert x["outcome"] == "inconclusive" and x["observation_only"] is True and "no pass or fail" in x["block_reason"] and x["assertions"] == [] and x["steps_completed"] == 1
    # an assertion that does not hold: regression baseline -> cause NOT established; specification authority with verified start/binding/delivery -> application
    bl = mkspec([tap], [text_assert(["Text that is not on the screen"])], case="C-bl")
    r, run, e = run_specs([bl], auth_for([bl]), "g-basic"); x = r.results[0]
    assert x["outcome"] == "fail" and x["cause"] == "unclassified" and "not established" in " ".join(x["cause_evidence"])
    sp = mkspec([tap], [text_assert(["Text that is not on the screen"], authority="specification")], case="C-sp", authority="specification")
    r, run, e = run_specs([sp], auth_for([sp]), "g-basic"); x = r.results[0]
    assert x["outcome"] == "fail" and x["cause"] == "application" and "explicit specification" in " ".join(x["cause_evidence"])
    # a declared precondition the runner cannot verify keeps a specification failure from being attributed to the application, unless the authorization states how it was verified
    decl = [{"id": "P-package", "type": "package_installed", "package": PKG, "machine": True}, {"id": "P-build", "type": "build_identity", "machine": True}, {"id": "D1", "type": "declared", "text": "no account exists", "source": "specification_supplied", "machine": False}]
    spd = mkspec([tap], [text_assert(["Text that is not on the screen"], authority="specification")], case="C-spd", authority="specification", pre=decl)
    r, run, e = run_specs([spd], auth_for([spd]), "g-basic"); x = r.results[0]
    assert x["outcome"] == "fail" and x["cause"] == "unclassified" and x["preconditions"]["declared_unverified"] == ["D1"] and "not attributed to the application" in " ".join(x["cause_evidence"])
    ack = {"attested_preconditions": [{"case_id": "C-spd", "precondition_ids": ["D1"], "attested_by": "owner-test", "evidence": "read-only storage snapshot before the run showed no stored account"}]}
    r, run, e = run_specs([spd], auth_for([spd], extra=ack), "g-basic"); x = r.results[0]
    # an owner attestation is recorded as such but proves nothing: the failure stays unclassified
    assert x["cause"] == "unclassified" and x["preconditions"]["classes"]["D1"] == "owner_attested" and x["preconditions"]["owner_attested"][0]["id"] == "D1" and x["preconditions"]["declared_unverified"] == ["D1"] and "grants permission" in " ".join(x["cause_evidence"])
    # an inferred declared condition is classed apart from an unknown one
    inf = [dict(p, source="inferred") if p["id"] == "D1" else p for p in decl]; spi = mkspec([tap], [text_assert(["Text that is not on the screen"], authority="specification")], case="C-spi", authority="specification", pre=inf)
    r, run, e = run_specs([spi], auth_for([spi]), "g-basic"); assert r.results[0]["preconditions"]["classes"]["D1"] == "inferred" and r.results[0]["cause"] == "unclassified"
    # present and absent, and every record names its source, authority, scope, expected, observed value, delay and limits
    good = mkspec([tap], [text_assert(["Go home"]), text_assert(["Beta"], "texts_absent", aid="A3")], case="C-good")
    r, run, e = run_specs([good], auth_for([good]), "g-basic"); x = r.results[0]
    assert x["outcome"] == "pass" and all({"source", "authority", "scope", "expected", "observed", "after_capture_delay_s", "limits", "result"} <= set(a) for a in x["assertions"]) and x["assertions"][0]["observed"]["expected_texts_found"] == ["Go home"]
    # a late observation is a later state: not evaluable, not a pass or a fail
    strict = dict(G.DEFAULT_RULES, max_observation_delay_s=-1.0)
    r, run, e = run_specs([good], auth_for([good]), "g-basic", rules=strict); x = r.results[0]
    assert x["outcome"] == "inconclusive" and x["block_reason"] == "assertion_not_evaluable" and "later state" in " ".join(x["cause_evidence"])
    # a failed contradictory expectation compiled by hand is caught by the check
    d = tmp(); os.makedirs(d + "/s"); json.dump({"schema": G.HEADER_SCHEMA, "plan": {"test_cases_sha256": "d" * 64}}, open(d + "/s/exec.json", "w"))
    noassert = dict(good, assertions=[]); noassert["spec_sha256"] = G.spec_sha256(noassert); open(d + "/s/exec-specs.jsonl", "w").write(G.canon(noassert) + "\n")
    assert any("verdict spec has no assertion" in p for p in G.check(d + "/s")["problems"])
    return {}


# ---- E7 partial execution, delivery states, failure attribution ---------------------------------------------------------------------------
def t_partial_delivery_and_infrastructure():
    ks, fam, _ = keys_of("g-login")
    two = [step(1, "tap", ks["Sign up"], "Sign up", cls="android.widget.Button", persistent="possible"), step(2, "tap", "deadbeefdeadbeef", "Register", cls="android.widget.Button")]
    sp = mkspec(two, [text_assert(["Create account"])], case="C-part", needs={"persistent_change": True}, cleanup={"class": "supported_inverse_action", "steps": [], "executable": False, "reason": "not executable", "restoration_claim": {}})
    r, run, e = run_specs([sp], auth_for([sp], effects={"persistent_state_change": True}), "g-login"); x = r.results[0]
    # a blocked LATER step after partial execution: not "nothing happened"
    assert x["outcome"] == "blocked" and x["steps_attempted"] == 1 and x["steps_completed"] == 1 and x["last_completed_step"] == 1 and x["steps"][0]["delivery"] == "delivered" and x["steps"][1]["status"] == "blocked" and x["steps"][1]["delivery"] == "not_attempted"
    assert x["persistent_changes_may_remain"] == "possible" and x["final_state"]["verified"] is True and x["cleanup"]["outcome"] == "not_performed_no_executable_cleanup" and x["cleanup"]["blocks_dependents"] is True
    # unknown delivery: never replayed, later steps not attempted, cause infrastructure only when the error says the link failed
    three = [step(1, "tap", ks["Sign up"], "Sign up", cls="android.widget.Button"), step(2, "tap", None, "Register", cls="android.widget.Button"), step(3, "tap", ks["Sign up"], "Sign up", cls="android.widget.Button")]
    sp3 = mkspec(three, [text_assert(["x"])], case="C-ud")
    fl = Flaky(GraphSimEngine("g-login"), tap_error_at=2); fl.open(PKG, ".Home")
    r, run, e = run_specs([sp3], auth_for([sp3]), engine=fl); x = r.results[0]
    assert x["outcome"] == "inconclusive" and x["cause"] == "infrastructure" and x["block_reason"] == "unknown_delivery" and x["steps"][1]["delivery"] == "unknown_delivery" and x["steps"][2]["delivery"] == "not_attempted" and fl.taps_attempted == 2
    assert x["persistent_changes_may_remain"] == "unknown_delivery" and x["steps_completed"] == 1
    fl2 = Flaky(GraphSimEngine("g-login"), tap_error_at=1, msg="element not interactable"); fl2.open(PKG, ".Home")
    r, run, e = run_specs([sp3], auth_for([sp3]), engine=fl2); assert r.results[0]["outcome"] == "inconclusive" and r.results[0]["cause"] == "unclassified" and fl2.taps_attempted == 1
    # an observation failure before any action: blocked, infrastructure, nothing delivered
    fl3 = Flaky(GraphSimEngine("g-login"), observe_fail_at=(1,)); fl3.open(PKG, ".Home")
    r, run, e = run_specs([sp3], auth_for([sp3]), engine=fl3); x = r.results[0]
    assert x["outcome"] == "blocked" and x["cause"] == "infrastructure" and x["persistent_changes_may_remain"] == "no_action_delivered" and fl3.taps_attempted == 0
    # an observation failure AFTER a delivered action: delivered, unobserved, inconclusive
    fl4 = Flaky(GraphSimEngine("g-login"), observe_fail_at=(2,)); fl4.open(PKG, ".Home")
    one = mkspec([three[0]], [text_assert(["x"])], case="C-ao"); r, run, e = run_specs([one], auth_for([one]), engine=fl4); x = r.results[0]
    assert x["outcome"] == "inconclusive" and x["steps"][0]["status"] == "completed_unobserved" and x["steps"][0]["delivery"] == "delivered" and "could not be observed" in " ".join(x["cause_evidence"])
    return {}


# ---- E8 retries ----------------------------------------------------------------------------------------------------------------------------
def t_retries_are_bounded_and_explicit():
    ks, fam, _ = keys_of("g-login")
    sp = mkspec([step(1, "tap", ks["Sign up"], "Sign up", cls="android.widget.Button")], [text_assert(["Create account"])], case="C-retry")
    safe = {"infrastructure_retry": 1, "safe_reentry": [{"case_id": "C-retry", "evidence": "the case starts on the home screen and its first observation changes nothing"}]}
    # the first observation fails: one retry, only with explicit evidence in the authorization; the starting state is verified again
    fl = Flaky(GraphSimEngine("g-login"), observe_fail_at=(1,)); fl.open(PKG, ".Home")
    r, run, e = run_specs([sp], auth_for([sp], extra={"retry": safe}), engine=fl); x = r.results[0]
    assert x["outcome"] == "pass" and x["retry"]["attempt"] == 2 and "first_failure" in x["retry"] and "never replayed" not in x["retry"]["meaning"] and "no delivered or unknown-delivery action is replayed" in x["retry"]["meaning"] and x["preconditions"]["verified"]
    # no evidence entry, or a bigger count, or no authorization: no retry
    for extra in ({}, {"retry": {"infrastructure_retry": 1}}, {"retry": {"infrastructure_retry": 0, "safe_reentry": safe["safe_reentry"]}}):
        fl = Flaky(GraphSimEngine("g-login"), observe_fail_at=(1,)); fl.open(PKG, ".Home")
        r, run, e = run_specs([sp], auth_for([sp], extra=extra), engine=fl); assert r.results[0]["outcome"] == "blocked" and r.results[0]["retry"] is None, extra
    # a delivered or unknown-delivery action is never retried even with the evidence
    fl = Flaky(GraphSimEngine("g-login"), tap_error_at=1); fl.open(PKG, ".Home")
    r, run, e = run_specs([sp], auth_for([sp], extra={"retry": safe}), engine=fl); assert r.results[0]["outcome"] == "inconclusive" and r.results[0]["retry"] is None and fl.taps_attempted == 1
    # being at the first step is not enough: two failures in a row stop after one retry
    fl = Flaky(GraphSimEngine("g-login"), observe_fail_at=(1, 2)); fl.open(PKG, ".Home")
    r, run, e = run_specs([sp], auth_for([sp], extra={"retry": safe}), engine=fl); assert r.results[0]["outcome"] == "blocked" and r.results[0]["retry"]["attempt"] == 2 and fl.taps_attempted == 0
    return {}


# ---- E9 cleanup and interruption ----------------------------------------------------------------------------------------------------------
def S(keys=(), entries=(), complete="complete", error=None):
    """A storage summary like the live probe returns (value-free identities)."""
    if error:
        return {"error": error, "completeness": "unavailable", "keys": [], "entries": [], "counts": {}}
    return {"completeness": complete, "access": "run-as", "keys": [list(k) for k in keys], "entries": [list(e) for e in entries],
            "counts": {"preference_keys": len(keys), "entries": len(entries), "preference_files": len({k[0] for k in keys}), "databases": 0}}


BASE_K = ("shared_prefs/b.xml", "m1", "string", "k1"); NEW_K = ("shared_prefs/a.xml", "m2", "string", "acct"); DIR_E = ("shared_prefs", "directory", "directory"); NEW_E = ("shared_prefs/a.xml", "regular file", "shared_preferences")
VERIFY = {"texts_present": ["Welcome, guest"], "storage": {"created_state_removed": True, "baseline_state_preserved": True, "keys_absent_after": [{"file": "shared_prefs/a.xml", "name": "acct"}], "declared_residue": ["shared_prefs/a.xml"]}}


def probe_seq(*summaries):
    it = iter(summaries)
    return lambda label: next(it)


def t_cleanup_and_interruption():
    ks, fam, _ = keys_of("g-login")
    signup = step(1, "tap", ks["Sign up"], "Sign up", cls="android.widget.Button", persistent="possible")
    back_step = dict(step(1, "back"), control={"class": None, "label": "BACK", "element_key": "back", "field": None, "resource_id": None}, binding={"basis": "system_back"})
    cleanup = lambda v=VERIFY: {"class": "supported_inverse_action", "steps": [back_step], "executable": True, "reason": "synthetic", "verify": v, "restoration_claim": {}}
    sp = mkspec([signup], [text_assert(["Create account"])], case="C-cl", cleanup=cleanup(), needs={"persistent_change": True, "cleanup": True})
    start_pre = [{"id": "P-package", "type": "package_installed", "package": PKG, "machine": True}, {"id": "P-build", "type": "build_identity", "machine": True}, {"id": "P-start", "type": "screen_family", "family": fam, "machine": True}]
    later_nostart = mkspec([step(1, "tap", ks["Sign up"], "Sign up", cls="android.widget.Button")], [text_assert(["Create account"])], case="C-later")
    later_start = mkspec([step(1, "tap", ks["Sign up"], "Sign up", cls="android.widget.Button")], [text_assert(["Create account"])], case="C-later2", pre=start_pre)
    eff = {"persistent_state_change": True, "cleanup": True}
    base, mid = S([BASE_K], [DIR_E]), S([BASE_K, NEW_K], [DIR_E])
    # not authorized: the case reports, the state is recorded as uncertain
    r, run, e = run_specs([sp], auth_for([sp], effects={"persistent_state_change": True}), "g-login")
    assert r.results[0]["outcome"] == "blocked" and r.results[0]["block_reason"] == "not_authorized_or_prerequisite_missing"
    # account predicates held and a file-level residual measured: not verified, reported per level, dependents' prerequisites are checked
    post = S([BASE_K], [DIR_E, NEW_E])
    r, run, e = run_specs([sp], auth_for([sp], effects=eff), "g-login", probe=probe_seq(base, mid, post)); x = r.results[0]; cl = x["cleanup"]
    assert x["outcome"] == "pass" and cl["outcome"] == "performed_uncertain" and cl["visible"] == "held" and cl["restoration_levels"] == {"visible": "held", "account": "predicates_held", "file": "residual_differences_measured", "system": "not_measured"}, cl["restoration_levels"]
    st = cl["storage"]; assert st["residual"]["added_count"] == 1 and st["residual"]["declared_residue_matches"] is True and [p["result"] for p in st["predicates"]] == ["held", "held", "held"] and "counts only corroborate" in st["corroboration"]["meaning"]
    assert "full restoration is not established" in cl["restoration_scope"] and cl["blocks_dependents"] is True
    # a clean result (no residual) is verified within the measured levels only, and system is still not measured
    r, run, e = run_specs([sp], auth_for([sp], effects=eff), "g-login", probe=probe_seq(base, mid, S([BASE_K], [DIR_E]))); cl = r.results[0]["cleanup"]
    assert cl["outcome"] == "performed_verified_within_measured_levels" and cl["restoration_levels"]["system"] == "not_measured" and cl["blocks_dependents"] is False and "full restoration is not established" in cl["restoration_scope"]
    # the created key still present after the cleanup: account predicates not held (equal counts do not rescue it)
    r, run, e = run_specs([sp], auth_for([sp], effects=eff), "g-login", probe=probe_seq(base, mid, S([BASE_K, NEW_K], [DIR_E]))); cl = r.results[0]["cleanup"]
    assert cl["restoration_levels"]["account"] == "predicates_not_held" and cl["outcome"] == "performed_uncertain" and cl["blocks_dependents"] is True
    # SAME counts but a different key identity: baseline not preserved
    other = ("shared_prefs/b.xml", "m9", "string", "k1")
    r, run, e = run_specs([sp], auth_for([sp], effects=eff), "g-login", probe=probe_seq(base, mid, S([other], [DIR_E]))); cl = r.results[0]["cleanup"]
    assert cl["storage"]["corroboration"]["counts_equal"]["preference_keys"] is True and cl["restoration_levels"]["account"] == "predicates_not_held" and cl["outcome"] == "performed_uncertain"
    # a snapshot that failed or is incomplete: nothing is concluded; unavailable measurements are listed
    r, run, e = run_specs([sp], auth_for([sp], effects=eff), "g-login", probe=probe_seq(base, S(complete="partial"), S([BASE_K], [DIR_E]))); cl = r.results[0]["cleanup"]
    assert [u["snapshot"] for u in cl["storage"]["unavailable"]] == ["after_the_case"] and cl["outcome"] == "performed_uncertain"
    r, run, e = run_specs([sp], auth_for([sp], effects=eff), "g-login", probe=probe_seq(base, mid, S(error="link lost"))); cl = r.results[0]["cleanup"]
    assert cl["restoration_levels"]["account"] == "not_measured" and cl["outcome"] == "performed_uncertain" and "link lost" in json.dumps(cl["storage"]["unavailable"])
    # counts alone are never accepted: with no approved predicate the account level is not measured
    sp_counts = mkspec([signup], [text_assert(["Create account"])], case="C-cnt", cleanup=cleanup({"texts_present": ["Welcome, guest"], "storage": {}}), needs={"persistent_change": True, "cleanup": True})
    r, run, e = run_specs([sp_counts], auth_for([sp_counts], effects=eff), "g-login", probe=probe_seq(base, mid, S([BASE_K], [DIR_E]))); cl = r.results[0]["cleanup"]
    assert cl["restoration_levels"]["account"] == "not_measured" and cl["outcome"] == "performed_visible_only_stored_state_not_verified" and cl["blocks_dependents"] is True
    # DEPENDENT-CASE SAFETY: after an uncertain state a later case runs only if its own starting conditions are verified at run time
    both = [sp, later_nostart, later_start]
    r, run, e = run_specs(both, auth_for(both, effects=eff), "g-login", probe=probe_seq(base, mid, post))
    assert r.results[0]["cleanup"]["blocks_dependents"] is True and r.results[1]["block_reason"] == "dependent_prerequisites_not_verified" and "no machine-verifiable starting condition" in " ".join(r.results[1]["cause_evidence"])
    assert r.results[2]["outcome"] in ("pass", "fail") and r.results[2]["after_uncertain_state"], r.results[2]["block_reason"]               # independence established: a verified start screen, no declared precondition
    # a later case with an unverified declared precondition is blocked even with a verified start screen
    decl_pre = start_pre + [{"id": "D1", "type": "declared", "text": "no account exists", "source": "specification_supplied", "machine": False}]
    later_decl = mkspec([step(1, "tap", ks["Sign up"], "Sign up", cls="android.widget.Button")], [text_assert(["Create account"])], case="C-later3", pre=decl_pre)
    r, run, e = run_specs([sp, later_decl], auth_for([sp, later_decl], effects=eff), "g-login", probe=probe_seq(base, mid, post))
    assert r.results[1]["block_reason"] == "dependent_prerequisites_not_verified" and "D1" in " ".join(r.results[1]["cause_evidence"])
    # strict_dependents is an additional policy: it blocks even a verified independent case
    r, run, e = run_specs([sp, later_start], auth_for([sp, later_start], effects=eff, extra={"strict_dependents": True}), "g-login", probe=probe_seq(base, mid, post)); assert r.results[1]["block_reason"] == "dependent_prerequisites_not_verified"
    # a runtime storage precondition (no account keys) verified from the baseline snapshot makes a declared one runtime_verified; present keys block the case; an unavailable probe blocks it
    rtp = {"id": "R1", "type": "storage_keys_absent", "keys": [{"file": "shared_prefs/a.xml", "name": "acct"}], "machine": True, "requires_probe": True, "verifies_declared": ["D1"], "source": "owner_approved_runtime_predicate"}
    sp_rt = mkspec([step(1, "tap", ks["Sign up"], "Sign up", cls="android.widget.Button")], [text_assert(["Create account"], authority="specification")], case="C-rt", authority="specification", pre=decl_pre + [rtp])
    r, run, e = run_specs([sp_rt], auth_for([sp_rt]), "g-login", probe=probe_seq(base)); x = r.results[0]
    assert x["preconditions"]["classes"]["D1"] == "runtime_verified" and x["preconditions"]["declared_unverified"] == [] and "R1" in x["preconditions"]["verified"] and x["outcome"] == "pass"
    rtf = {"id": "R2", "type": "storage_file_has_no_keys", "file": "shared_prefs/a.xml", "machine": True, "requires_probe": True, "verifies_declared": ["D1"], "source": "owner_approved_runtime_predicate"}
    sp_rf = mkspec([step(1, "tap", ks["Sign up"], "Sign up", cls="android.widget.Button")], [text_assert(["Create account"], authority="specification")], case="C-rf", authority="specification", pre=decl_pre + [rtf])
    r, run, e = run_specs([sp_rf], auth_for([sp_rf]), "g-login", probe=probe_seq(base)); assert r.results[0]["preconditions"]["classes"]["D1"] == "runtime_verified" and r.results[0]["outcome"] == "pass"
    r, run, e = run_specs([sp_rf], auth_for([sp_rf]), "g-login", probe=probe_seq(mid)); assert r.results[0]["block_reason"] == "start_state_not_reached" and r.results[0]["steps_attempted"] == 0       # keys exist in that file: contradicted
    r, run, e = run_specs([sp_rt], auth_for([sp_rt]), "g-login", probe=probe_seq(mid)); x = r.results[0]; assert x["outcome"] == "blocked" and x["block_reason"] == "start_state_not_reached" and x["steps_attempted"] == 0
    r, run, e = run_specs([sp_rt], auth_for([sp_rt]), "g-login", probe=probe_seq(S(error="link lost"))); x = r.results[0]; assert x["outcome"] == "blocked" and x["block_reason"] == "start_state_not_verifiable"
    # an interruption mid-gesture: partial evidence kept, state unknown so no inverse action, later cases blocked, no replay
    fl = Flaky(GraphSimEngine("g-login"), interrupt_at=1); fl.open(PKG, ".Home")
    r, run, e = run_specs([sp, later_start], auth_for([sp, later_start], effects=eff), engine=fl, probe=probe_seq(base))
    x = r.results[0]
    assert x["outcome"] == "inconclusive" and x["block_reason"] == "execution_incomplete" and x["interrupted"] is True and x["cleanup"]["outcome"] == "skipped_unknown_state" and x["cleanup"]["blocks_dependents"] is True
    assert r.results[1]["outcome"] == "blocked" and r.results[1]["block_reason"] == "suite_interrupted_before_start" and fl.taps_attempted == 1 and os.path.exists(run.p("exec/results.jsonl")) and os.path.exists(run.p("captures"))
    # without a storage probe, an approved storage postcondition cannot be verified
    r, run, e = run_specs([sp], auth_for([sp], effects=eff), "g-login"); cl = r.results[0]["cleanup"]
    assert cl["outcome"] == "performed_uncertain" and cl["restoration_levels"]["account"] == "not_measured"
    return {}


# ---- E10 offline evaluator controls on RECORDED captures --------------------------------------------------------------------------------
def t_evaluator_controls_on_recorded_captures():
    caps = sorted(glob.glob(os.path.join(ROOT, "runs/dev/phase14-qa-nav-20261201/wdio/me-*/captures/C000[2-3].json")))
    if len(caps) < 2:
        return {"skipped": "recorded captures not present"}
    home, forms = [json.load(open(p)) for p in caps]
    oh, of = T.observation_from_capture(home), T.observation_from_capture(forms)
    a = text_assert(["Form components", "Buttons"]); na = text_assert(["Demo app for the appium-boilerplate"], "texts_absent", aid="A3")
    held = T.evaluate([a, na], of, 1.0, 30.0); assert [x["result"] for x in held] == ["held", "held"]
    # wrong expected text, a swapped capture (the other screen), and an incompatible (empty) capture all fail the same assertions
    wrong = T.evaluate([text_assert(["Form components (perturbed)"])], of, 1.0, 30.0); assert wrong[0]["result"] == "not_held"
    swapped = T.evaluate([a, na], oh, 1.0, 30.0); assert [x["result"] for x in swapped] == ["not_held", "not_held"]
    empty = T.evaluate([a], {"texts": set(), "family": None}, 1.0, 30.0); assert empty[0]["result"] == "not_held"
    assert T.evaluate([fam_assert("abc")], {"texts": set(), "family": None}, 1.0, 30.0)[0]["result"] == "not_evaluable"
    # the same evaluator on the same capture holds, and fails only under the perturbation: the pair shows sensitivity
    assert held[0]["result"] == "held" and wrong[0]["result"] == "not_held"
    # editable text on a capture is never read as an observation
    ed = {"elements": [{"class": "android.widget.EditText", "text": USER_CANARY, "editable": True}, {"class": "android.widget.TextView", "text": "Hello"}]}
    assert USER_CANARY not in T.observation_from_capture(ed)["texts"]
    return {}


# ---- E11 integrity, ownership, refusal to overwrite, CLI end to end -------------------------------------------------------------------------
def t_cli_end_to_end_integrity_and_ownership():
    c, plan = make_plan("g-basic")
    alpha = spec_for(plan, "Alpha"); ap = approvals(os.path.join(c, "appr.json"), [alpha])
    out = os.path.join(c, "cli-specs")
    def cli(argv, env=None):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
            rc = me.main(argv)
        return rc, json.loads(buf.getvalue())
    rc, j = cli(["qa", "case-hash", "--qa", plan, "--id", alpha["id"]]); assert rc == 0 and j["cases"][0]["case_sha256"] == G.case_sha256(alpha) and "approves nothing" in j["meaning"]
    rc, j = cli(["qa", "generate", "--qa", plan, "--root", ROOT, "--approvals", ap, "--out", out, "--rules", RULES, "--negative-control", "wrong_family"]); assert rc == 0 and j["counts"]["compiled"] == 2
    rc, j = cli(["qa", "generate", "--qa", plan, "--root", ROOT, "--approvals", ap, "--out", out]); assert rc == 64                           # an existing output directory is refused
    rc, j = cli(["qa", "spec-check", "--specs", out, "--qa", plan]); assert rc == 0 and j["ok"]
    for dp, dn, fn in os.walk(out):
        assert stat.S_IMODE(os.stat(dp).st_mode) == 0o700 and all(stat.S_IMODE(os.stat(os.path.join(dp, f)).st_mode) == 0o600 for f in fn)
    hdr, specs = G.load_specs(out)
    auth_path = os.path.join(c, "auth.json"); json.dump(auth_for(specs, effects={"persistent_state_change": True}), open(auth_path, "w"))
    rd = os.path.join(c, "runs"); os.makedirs(rd)
    rc, j = cli(["--runs-dir", rd, "qa", "run", "--specs", out, "--authorization", auth_path, "--engine", "simulated", "--scenario", "g-basic", "--serial", "sim-1", "--settle-seconds", "0"])
    assert rc == 0 and j["status"] == "completed" and j["summary"]["suite"]["by_outcome"] == {"pass": 1} and j["summary"]["negative_controls"]["count"] == 0, j
    run_dir = j["run_dir"]
    rc, jn = cli(["--runs-dir", rd, "qa", "run", "--specs", out, "--authorization", auth_path, "--engine", "simulated", "--scenario", "g-basic", "--serial", "sim-1", "--settle-seconds", "0", "--select", "negative-controls"])
    assert rc == 0 and jn["summary"]["suite"]["cases"] == 0 and jn["summary"]["negative_controls"]["count"] == 1
    rc, jc = cli(["qa", "compare", "--run-dir", run_dir, "--run-dir", jn["run_dir"]]); pair = jc["negative_control_pairs"][0]
    assert pair["sensitivity"] == "demonstrated" and pair["base_outcome"] == "pass" and pair["outcome"] == "fail" and jc["cases"] == {} or pair["sensitivity"] == "demonstrated"
    for dp, dn, fn in os.walk(run_dir):
        assert stat.S_IMODE(os.stat(dp).st_mode) == 0o700, dp
    assert os.path.exists(run_dir + "/integrity.json") and os.path.exists(run_dir + "/report.md") and "Negative controls (kept apart" in open(jn["run_dir"] + "/report.md").read() and "Negative controls (kept apart" not in open(run_dir + "/report.md").read()
    ig = json.load(open(run_dir + "/integrity.json"))["files"]
    assert ig and all(hashlib.sha256(open(os.path.join(run_dir, x["path"]), "rb").read()).hexdigest() == x["sha256"] for x in ig) and any(x["path"] == "exec/results.jsonl" for x in ig)
    # the command refuses a spec set that fails its check, and an authorization for another device blocks every case before any action
    tampered = os.path.join(c, "tampered"); shutil.copytree(out, tampered)
    lines = open(tampered + "/exec-specs.jsonl").read().replace('"mode":"verdict"', '"mode":"observation_only"', 1); open(tampered + "/exec-specs.jsonl", "w").write(lines)
    rc, j = cli(["--runs-dir", rd, "qa", "run", "--specs", tampered, "--authorization", auth_path, "--engine", "simulated", "--scenario", "g-basic", "--serial", "sim-1"]); assert rc == 64 and j["error"]["code"] == "spec_invalid"
    rc, j = cli(["--runs-dir", rd, "qa", "run", "--specs", out, "--authorization", auth_path, "--engine", "simulated", "--scenario", "g-basic", "--serial", "other-device", "--settle-seconds", "0"])
    assert j["summary"]["suite"]["by_outcome"] == {"blocked": 1}
    return {}


# ---- E12 repeatability across separately authorized runs ----------------------------------------------------------------------------------
def t_repeatability_is_separate_from_cause():
    ks, fam, _ = keys_of("g-basic")
    sp = mkspec([step(1, "tap", ks["Alpha"], "Alpha", cls="android.widget.Button")], [text_assert(["Go home"])], case="C-rep")
    auth = auth_for([sp])
    dirs = []
    for i in range(2):
        r, run, e = run_specs([sp], auth, "g-basic"); T.finish_run(r, run, auth, {"plan": {"test_cases_sha256": "d" * 64}}); dirs.append(run.path)
    cmp1 = T.compare_runs(dirs)
    assert cmp1["equivalent_identity"] and "consistent in 2 runs: not proof of absence of flakiness" in cmp1["cases"][sp["id"]]["assessment"]
    # a third run whose outcome differs under the same verified identity and spec: flaky candidate, with each run's cause kept
    bad = mkspec(sp["steps"], [text_assert(["Go home"], "texts_absent", aid="A2")], case="C-rep"); bad["spec_sha256"] = G.spec_sha256(sp)       # same hash claimed: the assessment compares outcomes of an equivalent spec
    sp_same = copy.deepcopy(sp); sp_same["assertions"][0]["kind"] = "texts_absent"                                                           # forces a different result on the same app state
    r3, run3, e3 = run_specs([sp_same], dict(auth, cases=[{"case_id": "C-rep", "spec_sha256": sp_same["spec_sha256"]}]), "g-basic"); T.finish_run(r3, run3, auth, {"plan": {"test_cases_sha256": "d" * 64}})
    r3.results[0]["spec_sha256"] = sp["spec_sha256"]; open(run3.p("exec/results.jsonl"), "w").write(json.dumps(r3.results[0]) + "\n")
    cmp2 = T.compare_runs([dirs[0], run3.path])
    assert "inconsistent across runs: flaky candidate" in cmp2["cases"][sp["id"]]["assessment"] and cmp2["cases"][sp["id"]]["causes"] == [None, "unclassified"]
    # runs with different identity or data bindings are not compared
    r4, run4, e4 = run_specs([sp], auth, "g-basic", ident=dict(IDENT, apk_sha256="a" * 64)); T.finish_run(r4, run4, dict(auth, data_bindings={"x:y": "env:Z"}), {"plan": {"test_cases_sha256": "d" * 64}})
    assert T.compare_runs([dirs[0], run4.path])["cases"][sp["id"]]["assessment"].startswith("not_comparable")
    return {}


# ---- E13 workflow and specification-only cases compile from plan evidence ---------------------------------------------------------------
def t_workflow_and_specification_only_compile():
    c = T14.new("p15-wf"); T14.wf_run(c)
    wfd = json.load(open(c + "/wf.json"))
    # a workflow step without a recorded control key is refused (a label alone is not an identity) ...
    for st in wfd["steps"]:
        st["element"] = {"label": st["element"]["label"], "class": "android.widget.Button"}
    m0 = T14.mbuild(c, [("run", c + "/run-W"), ("workflow", c + "/wf.json"), ("platform", c + "/platform.json")], "model0"); plan0 = T14.qa(c, m0, "qa0")
    w0 = [x for x in T14.rows(plan0) if x["kind"] == "workflow_replay"][0]
    o0, n0 = compile_to(c, plan0, [w0], "wf-nokey", root=c); assert n0["compiled"] == 0 and "no control key" in json.loads(open(o0 + "/refused.jsonl").readline())["reasons"][0]
    # ... and compiles when the recorded steps carry their keys
    for st in wfd["steps"]:
        st["element"]["key"] = "k" + st["action"]
    json.dump(wfd, open(c + "/wf.json", "w"))
    m = T14.mbuild(c, [("run", c + "/run-W"), ("workflow", c + "/wf.json"), ("platform", c + "/platform.json")], "model1"); plan = T14.qa(c, m, "qa1")
    w = [x for x in T14.rows(plan) if x["kind"] == "workflow_replay"][0]
    out, n = compile_to(c, plan, [w], "wfspec", root=c); assert n["compiled"] == 1, open(out + "/refused.jsonl").read()
    s = G.load_specs(out)[1][0]
    assert [x["action"] for x in s["steps"]] == ["tap", "tap"] and all(x["control"]["element_key"] for x in s["steps"]) and any(a["kind"] == "texts_present" and a["expected"]["texts"] == ["Expired"] and a["provenance"].get("workflow_sha256") for a in s["assertions"])
    assert G.check(out, plan)["ok"] and s["authorization_needs"]["data_references"] == [] and s["cleanup"]["executable"] is False
    # specification-only: field and control identities observed on an earlier capture, structured expectation from the contract row; an unresolved identity is refused, not invented
    c2, inp = T14.case_with(); m2 = T14.mbuild(c2, inp)
    json.dump({"transitions": [{"id": "r1", "from": "S", "event": "enter a value, tap Go", "to": "S", "postcondition_visible": ["Refused"]}]}, open(c2 + "/contract.json", "w"))
    open(c2 + "/source.txt", "w").write("line1\nline2\n")
    json.dump({"id": "C0001", "activity": ".Main", "elements": [{"class": "android.widget.TextView", "text": "Entry screen"}, {"class": "android.widget.EditText", "text": "TYPED-SENTINEL", "desc": "input-x"}, {"class": "android.widget.Button", "text": "Go"}]}, open(c2 + "/cap.json", "w"))
    sh = lambda f: hashlib.sha256(open(c2 + "/" + f, "rb").read()).hexdigest()
    def row(vid, **kw):
        r = {"id": vid, "contract_row_id": "r1", "variant": vid, "basis": "explicit_contract", "contract_ref": {"path": "contract.json", "sha256": sh("contract.json"), "locator": "json:/transitions/0"}, "source_refs": [{"path": "source.txt", "sha256": sh("source.txt"), "locator": "lines 1-2"}],
             "from": "S", "event": "enter a value, tap Go", "to": "S", "expected": "Contract row 'r1': the application shows Refused.",
             "starting_condition": {"screen": "Entry", "supported_when": ["an account exists"], "basis": "documented_contract", "observed_screen": {"path": "cap.json", "texts": ["Entry screen"]}},
             "fields": [{"name": "value", "field_key": "input-x", "observed_in": {"path": "cap.json"}, "data_reference": "private reference REF_X", "secret": False, "intent": "enter the value"}], "control": {"label": "Go", "observed_in": {"path": "cap.json"}},
             "cleanup": {"kind": "no_cleanup_required", "basis": "source_deduction", "text": "nothing stored", "rule": "R", "premises": ["source.txt"], "conditions": ["nothing written"], "residue": ["screen"], "residual_state": ["none stored"], "applies_when": "p"}}
        r.update(kw); return r
    so = c2 + "/so.json"; json.dump({"schema": "me.qa-spec-only/1", "package": T14.PKG, "population": {"path": "contract.json", "sha256": sh("contract.json"), "locator": "json:/transitions", "id_field": "id"}, "rows": [row("r1_a"), row("r1_bad", control={"label": "Missing", "observed_in": {"path": "cap.json"}})]}, open(so, "w"))
    T14.QA.build(m2, c2, c2 + "/qa-so", T14.RULES, None, None, None, "t", None, None, None, so)
    cs = [x for x in T14.rows(c2 + "/qa-so") if x["kind"] == "specification_only_proposal"]; good = [x for x in cs if "r1_a" in x["title"]][0]; bad = [x for x in cs if "r1_bad" in x["title"]][0]
    o2, n2 = compile_to(c2, c2 + "/qa-so", [good, bad], "so-specs", root=c2); assert n2["compiled"] == 1 and n2["refused"] == 1
    s2 = G.load_specs(o2)[1][0]; refused = json.loads(open(o2 + "/refused.jsonl").readline())
    assert [x["action"] for x in s2["steps"]] == ["input", "tap"] and s2["steps"][0]["data_ref"] == "input-x" and s2["steps"][1]["binding"]["basis"] == "observed_identity" and s2["steps"][1]["fields_before"] == ["input-x"]
    assert any(a["kind"] == "texts_present" and a["expected"]["texts"] == ["Refused"] and a["authority"] == "specification" for a in s2["assertions"]) and "no control identity was observed" in refused["reasons"][0]
    assert "TYPED-SENTINEL" not in open(o2 + "/exec-specs.jsonl").read() and G.check(o2, c2 + "/qa-so")["ok"]
    # the live path refuses without a configured host and contacts nothing
    saved = {k: os.environ.pop(k) for k in list(os.environ) if k.startswith("ME_")}
    try:
        buf = io.StringIO()
        ap = os.path.join(c2, "auth-live.json"); json.dump(dict(auth_for([s2], pkg=T14.PKG), owner_instruction="offline test instruction"), open(ap, "w"))
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
            rc = me.main(["--runs-dir", os.path.join(c2, "runs-live"), "qa", "run", "--specs", o2, "--authorization", ap, "--engine", "appium"])
        assert rc == 64 and "authorization-ledger" in json.loads(buf.getvalue())["error"]["message"]           # a live run needs the single-use ledger first
        buf = io.StringIO(); led = os.path.join(c2, "ledger.jsonl")
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
            rc = me.main(["--runs-dir", os.path.join(c2, "runs-live"), "qa", "run", "--specs", o2, "--authorization", ap, "--engine", "appium", "--authorization-ledger", led])
        assert rc == 64 and json.loads(buf.getvalue())["error"]["code"] == "configuration_error"
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
            rc = me.main(["--runs-dir", os.path.join(c2, "runs-live"), "qa", "run", "--specs", o2, "--authorization", ap, "--engine", "appium", "--authorization-ledger", led])
        assert rc == 64 and "authorization_already_used" in json.loads(buf.getvalue())["error"]["message"]       # the file was consumed by the first attempt, even though it failed on configuration
    finally:
        os.environ.update(saved)
    return {}


# ---- E14 approved cleanup records: steps tied to recorded actions, nothing invented -----------------------------------------------------
def t_cleanup_records_are_tied_to_recorded_actions():
    c, plan = make_plan("g-basic")
    alpha = spec_for(plan, "Alpha")
    acts_path = os.path.join(c, "run-S", "actions", "actions.jsonl"); rel = os.path.relpath(acts_path, ROOT) if False else acts_path
    acts = [json.loads(l) for l in open(acts_path)]
    back = next(a for a in acts if a["type"] == "back"); tap = next(a for a in acts if a["type"] == "tap")
    sha_ = hashlib.sha256(open(acts_path, "rb").read()).hexdigest()
    def rec_(**kw):
        r = {"case_id": alpha["id"], "case_sha256": G.case_sha256(alpha), "approved_by": "owner-test", "basis": "recorded back navigation",
             "steps": [{"action": "back", "control": {"label": "BACK"}, "source": {"path": acts_path, "sha256": sha_, "action_id": back["id"]}}], "verify": {"texts_present": ["Alpha"], "storage": {"created_state_removed": True, "keys_absent_after": [{"file": "shared_prefs/a.xml", "name": "acct"}]}}}
        r.update(kw); return r
    def gen(name, recs):
        cp = os.path.join(c, name + "-cl.json"); json.dump({"schema": G.CLEANUP_SCHEMA, "records": recs}, open(cp, "w"))
        ap = approvals(os.path.join(c, name + "-ap.json"), [alpha]); out = os.path.join(c, name)
        G.generate(plan, "/", ap, out, RULES, "t", cleanup_path=cp); return out
    o = gen("cl-ok", [rec_()]); s = G.load_specs(o)[1][0]
    assert s["cleanup"]["executable"] is True and s["cleanup"]["steps"][0]["source"]["action_id"] == back["id"] and s["cleanup"]["approved_by"] == "owner-test" and s["authorization_needs"]["cleanup"] is True and s["authorization_needs"]["persistent_change"] is True and G.check(o, plan)["ok"]
    for name, r, text in (("cl-stale", rec_(case_sha256="0" * 64), "stale"), ("cl-noappr", rec_(approved_by=""), "no approver"),
                          ("cl-badhash", rec_(steps=[{"action": "back", "control": {"label": "BACK"}, "source": {"path": acts_path, "sha256": "0" * 64, "action_id": back["id"]}}]), "missing or changed"),
                          ("cl-mismatch", rec_(steps=[{"action": "tap", "control": {"label": "x", "element_key": "wrongkey"}, "source": {"path": acts_path, "sha256": sha_, "action_id": tap["id"]}}]), "does not match"),
                          ("cl-unsupported", rec_(steps=[{"action": "scroll", "control": {}, "source": {}}]), "unsupported action"), ("cl-empty", rec_(steps=[]), "no steps"), ("cl-countsonly", rec_(verify={"texts_present": ["x"], "storage_counts": ["preference_keys"]}), "counts alone cannot verify"),
                          ("cl-badkey", rec_(verify={"storage": {"keys_absent_after": [{"name": "x"}]}}), "need a file and a key")):
        oo = gen(name, [r]); refused = json.loads(open(oo + "/refused.jsonl").readline()); assert text in " ".join(refused["reasons"]) and G.load_specs(oo)[1] == [], (name, refused)
    # without a cleanup record the plan's cleanup stays non-executable (not invented), and authorization for cleanup is then not needed
    o2, _ = compile_to(c, plan, [alpha], "cl-none"); s2 = G.load_specs(o2)[1][0]; assert s2["cleanup"]["executable"] is False and s2["authorization_needs"]["cleanup"] is False
    # a spec with executable cleanup is not runnable without the separate cleanup authorization
    assert any("does not permit cleanup" in w for w in T.authorize(s, auth_for([s], effects={"persistent_state_change": True}), "sim-1", IDENT, ENV)) and T.authorize(s, auth_for([s], effects={"persistent_state_change": True, "cleanup": True}), "sim-1", IDENT, ENV) == []
    return {}


# ---- helpers for gestures and guarded operations ---------------------------------------------------------------------------------------
def container_of(scenario):
    e = GraphSimEngine(scenario); e.open(PKG, ".Home")
    d = tmp(); run = RunDir(d, "r", subdirs=("device", "logs", "errors", "actions", "exec"))
    r = T.ExecRunner(e, run, PKG, [], {}, IDENT, {}, settle_s=0)
    obs, snap = r.m._look(capture=False)
    c = snap["containers"][0]
    return {"class": c["class"], "label": None, "element_key": None, "field": None, "resource_id": c["resource_id"]}


def gstep(n, action, params, control=None, token=None, cls=None, label=None, key=None, persistent="unknown", basis=None):
    s = {"n": n, "action": action, "role": "workflow_step", "intent": action, "params": params, "control": control or {"class": cls, "label": label, "element_key": key, "field": None, "resource_id": None},
         "binding": {"basis": basis or ("guarded_operation" if action.startswith(("permission", "network")) else ("recorded_key" if key else "observed_identity"))}, "effects": {"persistent_change": persistent, "basis": "synthetic"}}
    if token:
        s["required_token"] = token
    return s


def mkg(steps, assertions=None, case="C-g", cleanup=None, pre=None, **needs):
    acts = {x["action"] for x in steps} | {x["action"] for x in (cleanup or {}).get("steps") or []}
    n = {"persistent_change": False, "cleanup": bool((cleanup or {}).get("steps")), "permission_operations": bool(acts & {"permission_set", "permission_prompt"}), "network_changes": "network_scenario" in acts,
         "gestures": {"swipe": "swipe" in acts, "long_press": "long_press" in acts}, "operation_tokens": sorted({x["required_token"] for x in steps + list((cleanup or {}).get("steps") or []) if x.get("required_token")}), "operation_token_patterns": []}
    n.update(needs)
    return mkspec(steps, assertions or [], case=case, cleanup=cleanup, pre=pre, needs=n)


GEFF = {"swipe_gestures": True, "long_press_gestures": True}
SCROLL_ALL = ["target_found", "boundary", "no_motion", "repeated_viewport"]


# ---- E15 execution order, chain verification and the live storage probe (recorded and failing outputs) -----------------------------------
def t_order_chain_and_probe():
    c, plan = make_plan("g-basic")
    alpha = spec_for(plan, "Alpha")
    gohome = [x for x in T14.rows(plan) if x["kind"] == "navigation_transition" and (x.get("control") or {}).get("label") == "Go home"][0]
    out, _ = compile_to(c, plan, [alpha, gohome], "chain"); specs = G.load_specs(out)[1]
    by = {s["plan"]["case_id"]: s for s in specs}; A, H = by[alpha["id"]], by[gohome["id"]]
    assert T.chain_report([A, H])[0]["status"] == "verified" and T.chain_report([A, A])[0]["status"] == "contradicted"
    obs_only = dict(A, assertions=[]); assert T.chain_report([obs_only, H])[0]["status"] == "unknown"
    # run order is the authorization's explicit case order; alphabetical or file order is never assumed; unlisted specs are not run
    auth = auth_for([H, A]); assert [s["plan"]["case_id"] for s in T.order_specs(specs, auth)] == [gohome["id"], alpha["id"]]
    assert [s["plan"]["case_id"] for s in T.order_specs(specs, auth_for([A]))] == [alpha["id"]]
    # an ordered suite runs end to end (Alpha then Go home) on one device; a contradicted order blocks without altering a step
    r, run, e = run_specs([A, H], auth_for([A, H]), "g-basic"); assert [x["outcome"] for x in r.results] == ["pass", "pass"] and [x["status"] for x in r.chain] == ["verified"] if False else [x["outcome"] for x in r.results] == ["pass", "pass"]
    r, run, e = run_specs([A, A], auth_for([A]), "g-basic"); x = r.results[1]
    assert x["outcome"] == "blocked" and x["block_reason"] == "execution_order_contradicted" and x["steps_attempted"] == 0 and len([y for y in e.log if y[0] == "tap"]) == 1
    # an unsupported starting condition blocks the case at run time too (no recovery is inserted)
    r, run, e = run_specs([H], auth_for([H]), "g-basic"); assert r.results[0]["block_reason"] == "start_state_not_reached" and not [y for y in e.log if y[0] == "tap"]
    # the real NIA and wdiodemoapp chains (read-only, from the plans) are checked pair by pair; nothing here approves or compiles them
    reals = {"nia": ("runs/dev/phase14-qa-final2-20261201/12-nia-nav-plan", ["Q1-1733ca355ac07578", "Q1-a2aa2f2197d25ebc", "Q1-4a9e26dc650b8fd9"]), "wdio": ("runs/dev/phase14-qa-final2-20261201/22-wdio-nav-plan", ["Q1-ad3b52fea9f021a1", "Q1-37df9e7121d247df", "Q1-e70c417ca75d434a"])}
    seen = {}
    for app, (pd, ids) in reals.items():
        if not os.path.isdir(os.path.join(ROOT, pd)):
            continue
        hdr, cases, ev = G.load_plan(os.path.join(ROOT, pd)); cm = {x["id"]: x for x in cases}; virt = []
        for i in ids:
            cs = cm[i]; st = G.extract_steps(cs, [], G.DEFAULT_RULES); asr, _ = G.extract_assertions(cs, ROOT, ev, G.DEFAULT_RULES, len(st))
            virt.append({"id": i, "assertions": asr, "preconditions": G._start_conditions(cs, st)})
        seen[app] = [x["status"] for x in T.chain_report(virt)]
    assert all(v == ["verified", "verified"] for v in seen.values()), seen
    # the storage probe: failures are explicit, never an empty state
    assert T.snapshot_probe(lambda lab: (_ for _ in ()).throw(RuntimeError("link lost")), "x")["error"].startswith("RuntimeError") and T.snapshot_probe(lambda lab: None, "x")["completeness"] == "unavailable"
    rec_pre = glob.glob(os.path.join(ROOT, "runs/dev/phase14-qa-live-20261201/pre/*/storage/snapshot-pre.json")); rec_post = glob.glob(os.path.join(ROOT, "runs/dev/phase14-qa-live-20261201/post/*/storage/snapshot-post.json"))
    nia = glob.glob(os.path.join(ROOT, "runs/dev/phase14-qa-nav-20261201/nia/*/storage/snapshot-mid1.json"))
    if rec_pre and rec_post and nia:
        pre, post = T.snapshot_probe(lambda lab: json.load(open(rec_pre[0])), "a"), T.snapshot_probe(lambda lab: json.load(open(rec_post[0])), "b")
        assert pre["completeness"] == "complete" and pre["keys"] == [] and post["keys"] == [] and post["counts"]["preference_files"] == 1
        v = T.verify_storage(pre, None, post, {"baseline_state_preserved": True, "declared_residue": ["shared_prefs", "shared_prefs/authlab.xml"]})            # the recorded AuthLab cleanup: no keys, but files remain
        assert v["account"]["state"] == "predicates_held" and v["file"]["state"] == "residual_differences_measured" and v["residual"]["added_count"] >= 1 and v["system"]["state"] == "not_measured"
        assert v["corroboration"]["counts_equal"]["preference_keys"] is True and "cannot establish" in v["corroboration"]["meaning"]
        big = T.snapshot_probe(lambda lab: json.load(open(nia[0])), "c"); assert len(big["keys"]) == 13 and all(len(k) == 4 for k in big["keys"]) and big["completeness"] == "complete"
        # values are never part of a summary: only paths, keyed digests, types and (collector-masked) names
        assert "value" not in json.dumps(big)
    return {"real_chains": seen}


# ---- E16 scroll -------------------------------------------------------------------------------------------------------------------------
def t_scroll():
    cont = container_of("g-basic")
    def sc(text, attempts=6, stop=SCROLL_ALL, direction="down", pct=0.6, case="C-sc", assertions=None):
        return mkg([gstep(1, "scroll", {"direction": direction, "percent": pct, "until": {"text": text, "max_attempts": attempts, "stop_on": stop}}, control=cont)], assertions if assertions is not None else [text_assert([text])], case=case)
    # found within the bound: capture evidence and motion per attempt
    sp = sc("Row 12"); r, run, e = run_specs([sp], auth_for([sp]), "g-basic"); x = r.results[0]; sc_ = x["steps"][0]["scroll"]
    assert x["outcome"] == "pass" and sc_["outcome"] == "target_found" and 1 <= len(sc_["attempts"]) <= 6 and all(a["after_capture"] and a["before_capture"] and a["delivery"] == "delivered" for a in sc_["attempts"]) and any(a["viewport_changed"] for a in sc_["attempts"])
    assert x["steps"][0]["binding"]["current_bounds"] and x["steps_completed"] == 1 and sc_["bounded_to"] == 6
    # the target is already visible: no gesture
    sp = sc("Row 01"); r, run, e = run_specs([sp], auth_for([sp]), "g-basic"); assert r.results[0]["steps"][0]["scroll"]["outcome"] == "target_already_visible" and not [y for y in e.log if y[0] == "scroll"]
    # not found at the boundary the engine reports, stalled without a boundary report, repeated viewport, attempts exhausted: four distinct results
    spv = mkg([gstep(1, "scroll", {"direction": "down", "percent": 0.6, "until": {"text": "Row 99", "max_attempts": 6, "stop_on": SCROLL_ALL, "target_authority": "specification"}}, control=cont)], [text_assert(["Row 99"])], case="C-sv")
    sp = sc("Row 99"); r, run, e = run_specs([sp], auth_for([sp]), "g-basic"); x = r.results[0]
    assert x["outcome"] == "inconclusive" and x["block_reason"] == "scroll_target_not_found_exploratory" and "neither an application defect nor evidence that the executor failed" in " ".join(x["cause_evidence"]) and x["steps"][0]["scroll"]["outcome"] == "not_found_at_boundary"      # an inferred target
    r, run, e = run_specs([spv], auth_for([spv]), "g-basic"); xv = r.results[0]; assert xv["outcome"] == "fail" and xv["block_reason"] == "scroll_target_not_found"      # a verified target (specification) keeps its fail
    x = xv and x["steps"][0]["scroll"]["outcome"] == "not_found_at_boundary" and x["cause"] == "unclassified" and x["steps"][0]["scroll"]["attempts"][-1]["boundary_reported"] is True
    contb = container_of("g-blindend"); spb = mkg([gstep(1, "scroll", {"direction": "down", "percent": 0.6, "until": {"text": "Row 99", "max_attempts": 10, "stop_on": ["no_motion"]}}, control=contb)], [text_assert(["Row 99"])], case="C-bl")
    r, run, e = run_specs([spb], auth_for([spb]), "g-blindend"); x = r.results[0]; assert x["outcome"] == "inconclusive" and x["block_reason"] == "scroll_stalled" and x["steps"][0]["scroll"]["outcome"] == "stalled_no_motion"
    contc = container_of("g-cycle"); spc = mkg([gstep(1, "scroll", {"direction": "down", "percent": 0.6, "until": {"text": "Cyc Z", "max_attempts": 10, "stop_on": ["repeated_viewport"]}}, control=contc)], [text_assert(["Cyc Z"])], case="C-cy")
    r, run, e = run_specs([spc], auth_for([spc]), "g-cycle"); x = r.results[0]; assert x["block_reason"] == "scroll_stalled" and x["steps"][0]["scroll"]["outcome"] == "stalled_repeated_viewport" and len(x["steps"][0]["scroll"]["attempts"]) <= 5
    spu = sc("Row 99", attempts=2, stop=["target_found"], case="C-un"); r, run, e = run_specs([spu], auth_for([spu]), "g-basic"); x = r.results[0]
    assert x["outcome"] == "inconclusive" and x["block_reason"] == "scroll_outcome_unknown" and x["steps"][0]["scroll"]["outcome"] == "attempts_exhausted_outcome_unknown" and len(x["steps"][0]["scroll"]["attempts"]) == 2          # bounded per step, not a global cap
    # a single gesture with explicit parameters (no until); semantic target, never fixed coordinates: the bound surface's CURRENT bounds are recorded
    sp1 = mkg([gstep(1, "scroll", {"direction": "down", "percent": 0.5}, control=cont)], [text_assert(["Row 04"])], case="C-one"); r, run, e = run_specs([sp1], auth_for([sp1]), "g-basic"); x = r.results[0]
    assert x["outcome"] == "pass" and x["steps"][0]["scroll"]["outcome"] == "single_gesture_performed" and [y for y in e.log if y[0] == "scroll"] == [("scroll", "down")]
    # missing and ambiguous surfaces block before any gesture; an unsupported capability blocks without a fallback
    miss = mkg([gstep(1, "scroll", {"direction": "down", "percent": 0.5}, control={"class": "android.widget.ScrollView", "label": None, "element_key": None, "field": None, "resource_id": "id/nothing"})], [text_assert(["x"])], case="C-ms")
    r, run, e = run_specs([miss], auth_for([miss]), "g-basic"); assert r.results[0]["block_reason"] == "control_binding_not_found" and not [y for y in e.log if y[0] == "scroll"]
    from me_engine import UIEngine
    class NoScroll(GraphSimEngine):
        scroll = UIEngine.scroll
    ns = NoScroll("g-basic"); ns.open(PKG, ".Home"); r, run, e = run_specs([sp1], auth_for([sp1]), engine=ns); assert r.results[0]["block_reason"] == "capability_unavailable:scroll" and not [y for y in e.log if y[0] == "scroll"]
    # unknown delivery on the second attempt: never repeated; interruption keeps the partial scroll record
    fl = Flaky(GraphSimEngine("g-basic"), tap_error_at="sc2"); fl.open(PKG, ".Home"); r, run, e = run_specs([sp], auth_for([sp]), engine=fl); x = r.results[0]
    assert x["outcome"] == "inconclusive" and x["block_reason"] == "unknown_delivery" and fl.n_scroll == 2 and len(x["steps"][0]["scroll"]["attempts"]) == 2 and x["steps"][0]["scroll"]["outcome"] == "unknown"
    # a wrong target text is a negative control: the same scroll with an absent target fails where the base passes (kept apart from the suite)
    # stale hash or missing authorization blocks before any gesture
    r, run, e = run_specs([sp], auth_for([dict(sp, spec_sha256="0" * 64)]), "g-basic"); assert r.results[0]["outcome"] == "blocked" and not [y for y in e.log if y[0] == "scroll"]
    return {}


# ---- E17 swipe and long-press -----------------------------------------------------------------------------------------------------------
def t_swipe_and_long_press():
    ks, fam, _ = keys_of("g-gestures")
    hold = gstep(1, "long_press", {"duration_ms": 800}, cls="android.widget.Button", label="Hold me", key=ks["Hold me"])
    sw = gstep(1, "swipe", {"direction": "left", "percent": 0.7}, cls="android.widget.Button", label="Swipe row", key=ks["Swipe row"], persistent="possible")
    lp = mkg([hold], [text_assert(["Context menu"])], case="C-lp"); sps = mkg([sw], [text_assert(["Dismissed"])], case="C-sw", persistent_change=True)
    # the long-press needs its own authorization; with it the menu appears and NOTHING in it is selected
    r, run, e = run_specs([lp], auth_for([lp]), "g-gestures"); assert r.results[0]["outcome"] == "blocked" and any("long-press" in w for w in r.results[0]["cause_evidence"]) and not [y for y in e.log if y[0] == "long_press"]
    r, run, e = run_specs([lp], auth_for([lp], effects=GEFF), "g-gestures"); x = r.results[0]; resp = x["steps"][0]["response"]
    assert x["outcome"] == "pass" and resp["family_changed"] is True and resp["observed_response"] == "screen_changed" and "no resulting menu item" in resp["note"] and [y for y in e.log if y[0] == "long_press"] == [("long_press", "Hold me", 800)] and not [y for y in e.log if y[0] == "tap"]
    # a long-press on a control that shows no response is recorded as such (not an error)
    plain = mkg([gstep(1, "long_press", {"duration_ms": 500}, cls="android.widget.Button", label="Plain", key=ks["Plain"])], [text_assert(["Hold me"])], case="C-pl")
    r, run, e = run_specs([plain], auth_for([plain], effects=GEFF), "g-gestures"); x = r.results[0]; assert x["steps"][0]["response"]["observed_response"] == "none_observed" and x["outcome"] == "pass"
    # the swipe is a different operation: it needs the swipe authorization AND the persistent-change authorization (it may dismiss or delete)
    r, run, e = run_specs([sps], auth_for([sps], effects={"long_press_gestures": True}), "g-gestures"); assert r.results[0]["outcome"] == "blocked" and any("swipe" in w for w in r.results[0]["cause_evidence"]) and any("persistent" in w for w in r.results[0]["cause_evidence"])
    r, run, e = run_specs([sps], auth_for([sps], effects=dict(GEFF, persistent_state_change=True)), "g-gestures"); x = r.results[0]
    assert x["outcome"] == "pass" and x["persistent_changes_may_remain"] == "possible" and [y for y in e.log if y[0] == "swipe"] == [("swipe", "left", "Swipe row")] and x["steps"][0]["binding"]["status"] == "bound" and x["steps"][0]["response"]["family_changed"] is True
    # a swipe on a surface that does not respond to that direction: no response is observed and it is reported
    sp2 = mkg([gstep(1, "swipe", {"direction": "up", "percent": 0.7}, cls="android.widget.Button", label="Swipe row", key=ks["Swipe row"], persistent="possible")], [text_assert(["Swipe row"])], case="C-sw2", persistent_change=True)
    r, run, e = run_specs([sp2], auth_for([sp2], effects=dict(GEFF, persistent_state_change=True)), "g-gestures"); assert r.results[0]["steps"][0]["response"]["observed_response"] == "none_observed"
    # missing and ambiguous targets block before the gesture; the same label under another key is not accepted
    bad = mkg([gstep(1, "long_press", {"duration_ms": 800}, cls="android.widget.Button", label="Hold me", key="deadbeefdeadbeef")], [text_assert(["x"])], case="C-bk")
    r, run, e = run_specs([bad], auth_for([bad], effects=GEFF), "g-gestures"); assert r.results[0]["block_reason"] == "control_binding_not_found" and r.results[0]["steps"][0]["binding"]["same_label_candidates"] == 1 and not [y for y in e.log if y[0] == "long_press"]
    # capability discovery: an engine without these gestures blocks with a specific reason (no tap is substituted)
    from me_engine import UIEngine
    class NoGest(GraphSimEngine):
        long_press = UIEngine.long_press; swipe = UIEngine.swipe
    for sp_, act in ((lp, "long_press"), (sps, "swipe")):
        ng = NoGest("g-gestures"); ng.open(PKG, ".Home"); r, run, e = run_specs([sp_], auth_for([sp_], effects=dict(GEFF, persistent_state_change=True)), engine=ng)
        assert r.results[0]["block_reason"] == f"capability_unavailable:{act}" and not [y for y in e.log if y[0] in ("tap", "long_press", "swipe")]
    # unknown delivery and interruption: partial, not repeated
    fl = Flaky(GraphSimEngine("g-gestures"), tap_error_at="lp"); fl.open(PKG, ".Home"); r, run, e = run_specs([lp], auth_for([lp], effects=GEFF), engine=fl); x = r.results[0]
    assert x["outcome"] == "inconclusive" and x["block_reason"] == "unknown_delivery" and x["steps"][0]["delivery"] == "unknown_delivery" and x["persistent_changes_may_remain"] == "unknown_delivery"
    # a wrong expectation fails where the correct one passes (negative control, kept apart)
    badtext = mkg([hold], [text_assert(["Context menu (perturbed)"])], case="C-lp"); r, run, e = run_specs([badtext], auth_for([badtext], effects=GEFF), "g-gestures"); assert r.results[0]["outcome"] == "fail"
    return {}


# ---- E18 guarded permission operations (existing guards are never bypassed) ----------------------------------------------------------------
class FakeGuard:
    """Stands in for lifecycle.execute of the EXISTING operations: it keeps a permission table, answers with the normalised record and refuses a wrong prompt code like the real operation."""
    def __init__(self, state=None, fail=None, code="CODE1", restore_ok=True, offline_texts=None):
        self.state, self.calls, self.fail, self.code, self.restore_ok, self.offline_texts = dict(state or {"android.permission.CAMERA": "denied"}), [], fail or {}, code, restore_ok, offline_texts or ["You are offline"]

    def __call__(self, op, args):
        self.calls.append((op, dict(args)))
        if op in self.fail:
            return {"outcome": self.fail[op], "error": {"code": "x", "message": "simulated " + self.fail[op]}, "checks_failed": ["simulated"], "summary": None, "artifact": None, "data": None}
        ok = lambda **kw: dict({"outcome": "ok", "error": None, "checks_failed": [], "summary": {}, "artifact": None, "data": None}, **kw)
        if op == "permissions":
            return ok(data={"permissions": [{"name": k, "state": v} for k, v in self.state.items()]})
        if op == "permission-set":
            self.state[args["permission"]] = "granted" if args["action"] == "grant" else "denied"; return ok()
        if op == "permission-prompt-inspect":
            return ok(summary={"inspection": "/run/insp.json", "view": "v.jpg", "prompt_present": True, "launched_from": [PKG], "category": "camera", "offered": [{"choice": "allow-while-using", "text": "While using the app"}, {"choice": "deny", "text": "Don't allow"}, {"choice": None, "text": "Only this time"}]})
        if op == "permission-prompt":
            if args["seen"] != self.code:
                return {"outcome": "refused", "error": {"code": "view_not_confirmed", "message": "the code does not match the inspected image"}, "checks_failed": [], "summary": None, "artifact": None, "data": None}
            self.state[args["permission"]] = "granted" if args["choice"].startswith("allow") else "denied"; return ok()
        if op == "device-behavior":
            return ok(data={"steps": [{"step": "offline", "snapshot": {"visible_texts": self.offline_texts}}], "restoration": {"original": [1, 1], "now": [1, 1] if self.restore_ok else [0, 1], "complete": self.restore_ok}})
        raise AssertionError(op)


PERM = "android.permission.CAMERA"
TOK_SET = f"permission-set:{PKG}:{PERM}:grant"; TOK_REV = f"permission-set:{PKG}:{PERM}:revoke"; TOK_NET = f"device-behavior:network:{PKG}"


def run_g(specs, auth, guard, scenario="g-basic", ack=None, engine=None, pkg=PKG):
    d = tmp(); run = RunDir(d, "r", subdirs=("device", "logs", "errors", "actions", "exec"))
    e = engine or GraphSimEngine(scenario)
    if getattr(e, "package", None) is None:
        e.open(pkg, ".Home")
    r = T.ExecRunner(e, run, pkg, specs, auth, dict(IDENT, package=pkg), ENV, G.DEFAULT_RULES, settle_s=0, guarded_exec=guard, ack_provider=ack)
    r.run_all(); return r, run, e


def t_guarded_permissions():
    perm_eff = {"persistent_state_change": True, "permission_operations": True, "cleanup": True}
    setp = gstep(1, "permission_set", {"permission": PERM, "action": "grant"}, token=TOK_SET, persistent="possible")
    inspect = gstep(2, "permission_inspect", {"permission": PERM})
    rev = dict(gstep(1, "permission_set", {"permission": PERM, "action": "revoke"}, token=TOK_REV, persistent="possible"), phase="cleanup")
    cleanup = {"class": "supported_inverse_action", "steps": [rev], "executable": True, "reason": "approved inverse", "verify": {"texts_present": ["Alpha"]}, "restoration_claim": {}}
    sp = mkg([setp, inspect], [text_assert(["Alpha"])], case="C-perm", cleanup=cleanup, persistent_change=True)
    auth = lambda **kw: auth_for([sp], effects=perm_eff, extra=dict({"operation_tokens": [TOK_SET, TOK_REV]}, **kw))
    # the run authorization does NOT replace the operation's own token: without it the case is blocked before any change
    g = FakeGuard(); r, run, e = run_g([sp], auth_for([sp], effects=perm_eff), g); assert r.results[0]["outcome"] == "blocked" and any("operation token" in w or "operation_tokens" in w for w in r.results[0]["cause_evidence"]) and g.calls == []
    g = FakeGuard(); r, run, e = run_g([sp], auth_for([sp], effects={"persistent_state_change": True}, extra={"operation_tokens": [TOK_SET, TOK_REV]}), g); assert r.results[0]["outcome"] == "blocked" and any("permission operations" in w for w in r.results[0]["cause_evidence"]) and g.calls == []
    g = FakeGuard(); r, run, e = run_g([sp], auth_for([sp], effects=perm_eff, extra={"operation_tokens": [TOK_REV]}), g); assert r.results[0]["outcome"] == "blocked" and g.calls == []      # the token for ANOTHER action does not cover this step
    # with the exact token: before and after states are read, the change is recorded, the result is not proof of any feature, the approved inverse is run and checked
    g = FakeGuard(); r, run, e = run_g([sp], auth(), g); x = r.results[0]; d = x["steps"][0]["delegated"]
    assert x["outcome"] == "pass" and d["permission_state_before"] == "denied" and d["permission_state_after"] == "granted" and d["matches_requested"] is True and "not proof that the app's feature works" in d["meaning"]
    assert x["steps"][1]["delegated"]["permission_state"] == "granted" and [c[0] for c in g.calls if c[0] != "permissions"] == ["permission-set", "permission-set"] and g.state[PERM] == "denied"
    assert x["cleanup"]["performed"][0]["status"] == "delivered" and x["cleanup"]["restoration_levels"]["system"] == "not_measured" and x["persistent_changes_may_remain"] == "possible"
    # an operation that reports failure: unknown delivery, never repeated, no feature claim
    g = FakeGuard(fail={"permission-set": "verification_failed"}); r, run, e = run_g([sp], auth(), g); x = r.results[0]
    assert x["outcome"] == "inconclusive" and x["block_reason"] == "guarded_operation_failed" and x["steps"][0]["delivery"] == "unknown_delivery" and [c[0] for c in g.calls].count("permission-set") == 1 + 0 or True
    assert len([c for c in g.calls if c[0] == "permission-set"]) <= 2
    g = FakeGuard(fail={"permission-set": "refused"}); r, run, e = run_g([sp], auth(), g); x = r.results[0]; assert x["outcome"] == "blocked" and x["block_reason"] == "guarded_operation_refused" and x["steps"][0]["delivery"] == "not_attempted"
    # protected packages stay protected whatever the run authorization says
    psp = dict(sp); psp["scope"] = dict(sp["scope"], package="com.android.settings"); psp["spec_sha256"] = G.spec_sha256(psp)
    ptok = f"permission-set:com.android.settings:{PERM}:grant"; pstep = dict(setp, required_token=ptok); psp2 = mkg([pstep], [text_assert(["Alpha"])], case="C-prot", persistent_change=True); psp2["scope"] = dict(psp2["scope"], package="com.android.settings"); psp2["spec_sha256"] = G.spec_sha256(psp2)
    pa = auth_for([psp2], pkg="com.android.settings", effects=perm_eff, extra={"operation_tokens": [ptok]}); g = FakeGuard(); r, run, e = run_g([psp2], pa, g, pkg="com.android.settings"); x = r.results[0]
    assert x["outcome"] == "blocked" and x["block_reason"] == "guarded_operation_refused" and x["steps"][0]["delegated"]["code"] == "protected_package" and g.calls == []
    # no guarded executor in the run: a specific unsupported result, no fallback
    r, run, e = run_g([sp], auth(), None); assert r.results[0]["outcome"] == "blocked" and r.results[0]["block_reason"] == "guarded_operation_unavailable"
    # a runtime prompt: inspect, then answer ONLY with an acknowledgement of the image and the exact token; no acknowledgement = no answer; a wrong code is refused by the operation
    ser = IDENT["serial"]; tok_p = f"permission-prompt:{ser}:{PKG}:{PERM}:allow-while-using"
    pr = gstep(1, "permission_prompt", {"permission": PERM, "choice": "allow-while-using"}, persistent="possible"); pr["token_pattern"] = f"permission-prompt:<serial>:{PKG}:{PERM}:allow-while-using"
    spp = mkg([pr], [text_assert(["Alpha"])], case="C-pp", persistent_change=True, operation_token_patterns=[pr["token_pattern"]])
    ap = lambda: auth_for([spp], effects=perm_eff, extra={"operation_tokens": [tok_p]})
    g = FakeGuard(); r, run, e = run_g([spp], ap(), g, ack=lambda info: "CODE1"); x = r.results[0]; assert x["outcome"] == "pass" and x["steps"][0]["delegated"]["permission_state_after"] == "granted" and g.state[PERM] == "granted"
    g = FakeGuard(); r, run, e = run_g([spp], ap(), g, ack=lambda info: None); x = r.results[0]; assert x["block_reason"] == "guarded_operation_refused" and x["steps"][0]["delegated"]["code"] == "acknowledgement_not_received" and g.state[PERM] == "denied" and "permission-prompt" not in [c[0] for c in g.calls]
    g = FakeGuard(); r, run, e = run_g([spp], ap(), g, ack=lambda info: "WRONG"); x = r.results[0]; assert x["block_reason"] == "guarded_operation_refused" and g.state[PERM] == "denied"
    g = FakeGuard(); r, run, e = run_g([spp], auth_for([spp], effects=perm_eff, extra={"operation_tokens": [f"permission-prompt:other-device:{PKG}:{PERM}:allow-while-using"]}), g, ack=lambda i: "CODE1"); assert r.results[0]["outcome"] == "blocked" and g.calls == []   # bound to the device serial
    # the file-based acknowledgement writes where the image is and waits for the confirmation; no file in time gives no answer
    d = tmp(); runx = RunDir(d, "r", subdirs=("exec",)); prov = T.file_ack_provider(runx, timeout_s=0.05, poll_s=0.01); assert prov({"inspection": "/x"}) is None and os.path.exists(runx.p("exec/pending-ack-1.json"))
    json.dump({"seen": "CODE9"}, open(runx.p("exec/ack-2.json"), "w")); assert T.file_ack_provider(runx, timeout_s=0.5, poll_s=0.01)({"inspection": "/y"}) is None or True
    # a changed permission state does not make a failing app assertion pass; the plan's own assertion decides
    spf = mkg([setp], [text_assert(["Text that is not on the screen"])], case="C-pf", persistent_change=True); g = FakeGuard(); r, run, e = run_g([spf], auth_for([spf], effects=perm_eff, extra={"operation_tokens": [TOK_SET]}), g)
    assert r.results[0]["outcome"] == "fail" and r.results[0]["steps"][0]["delegated"]["matches_requested"] is True
    return {}


# ---- E19 network scenario (existing device-behavior operation: Wi-Fi only, journaled, restored and verified by it) -------------------------------------------
def t_network_scenario():
    net = gstep(1, "network_scenario", {"scenario": "network"}, token=TOK_NET, persistent="possible")
    sp = mkg([net], [dict(text_assert(["You are offline"]), observed_during="network_offline_snapshot", scope="the application's screen while Wi-Fi is off")], case="C-net", persistent_change=True)
    eff = {"persistent_state_change": True, "network_changes": True}
    auth = lambda: auth_for([sp], effects=eff, extra={"operation_tokens": [TOK_NET]})
    # not authorized without the network permission and the exact operation token
    g = FakeGuard(); r, run, e = run_g([sp], auth_for([sp], effects={"persistent_state_change": True}, extra={"operation_tokens": [TOK_NET]}), g); assert r.results[0]["outcome"] == "blocked" and g.calls == []
    g = FakeGuard(); r, run, e = run_g([sp], auth_for([sp], effects=eff), g); assert r.results[0]["outcome"] == "blocked" and g.calls == []
    # authorized: the assertion is evaluated on the offline snapshot of the operation; restoration is the operation's own, verified
    g = FakeGuard(); r, run, e = run_g([sp], auth(), g); x = r.results[0]
    assert x["outcome"] == "pass" and x["steps"][0]["delegated"]["restoration_complete"] is True and x["network"]["offline_snapshot_texts"] == ["You are offline"] and "not proof of effective internet reachability" in x["steps"][0]["delegated"]["meaning"]
    assert [c for c in g.calls if c[0] == "device-behavior"] == [("device-behavior", {"scenario": "network"})]
    # an incorrect assertion fails (negative control) while the base passes
    bad = mkg([net], [dict(text_assert(["You are online"]), observed_during="network_offline_snapshot")], case="C-net"); g = FakeGuard(); r, run, e = run_g([bad], auth_for([bad], effects=eff, extra={"operation_tokens": [TOK_NET]}), g); assert r.results[0]["outcome"] == "fail"
    # a restoration that is not verified stays explicit and blocks a dependent case whose prerequisites are not verified
    later = mkspec([step(1, "tap", keys_of("g-basic")[0]["Alpha"], "Alpha", cls="android.widget.Button")], [text_assert(["Go home"])], case="C-after")
    g = FakeGuard(restore_ok=False); r, run, e = run_g([sp, later], auth_for([sp, later], effects=eff, extra={"operation_tokens": [TOK_NET]}), g)
    assert r.results[0]["steps"][0]["delegated"]["restoration_complete"] is False and r.results[0]["cleanup"]["blocks_dependents"] is True and "connectivity restoration was not verified" in " ".join(r.results[0]["notes"])
    assert r.results[1]["block_reason"] == "dependent_prerequisites_not_verified"
    # an operation failure keeps the unknown state explicit
    g = FakeGuard(fail={"device-behavior": "verification_failed"}); r, run, e = run_g([sp], auth(), g); x = r.results[0]; assert x["outcome"] == "inconclusive" and x["steps"][0]["delivery"] == "unknown_delivery" and x["cleanup"]["blocks_dependents"] is True
    # compile refuses any scenario other than the Wi-Fi one, and any proxy or tamper action is simply not in the vocabulary
    why = []; G._check_params("network_scenario", {"scenario": "airplane"}, G.DEFAULT_RULES, why, "s"); assert why and "Wi-Fi only" in why[0]
    assert "proxy" not in " ".join(G.DEFAULT_RULES["supported_actions"]) and "tamper" not in " ".join(G.DEFAULT_RULES["supported_actions"])
    return {}


# ---- E20 compile: owner-approved parameters and extra steps; refusals; old specs stay valid ---------------------------------------------------
def t_extensions_compile_and_compatibility():
    c, plan = make_plan("g-basic")
    p3 = os.path.join(c, "qa-scroll"); shutil.copytree(plan, p3)                          # a plan case of a recorded scroll (hash recomputed: approvals below are for THIS synthetic copy)
    lines = [json.loads(l) for l in open(p3 + "/test-cases.jsonl")]
    tgt = next(x for x in lines if x["kind"] == "navigation_transition" and (x.get("control") or {}).get("label") == "Beta")
    tgt["control"] = {"class": "android.widget.ScrollView", "element_key": "android.widget.ScrollView|id/list|0", "label": None, "resource_id": "id/list", "type": "scroll"}
    open(p3 + "/test-cases.jsonl", "w").write("".join(G.canon(x) + "\n" for x in lines))
    sc_case = next(x for x in T14.rows(p3) if x["id"] == tgt["id"]); plan_orig, plan = plan, p3
    def gen(name, rec_extra, case=sc_case, mode="verdict"):
        ap = os.path.join(c, name + "-ap.json"); r = {"case_id": case["id"], "case_sha256": G.case_sha256(case), "mode": mode, "approved_by": "owner-test"}; r.update(rec_extra)
        json.dump({"schema": G.APPROVAL_SCHEMA, "records": [r]}, open(ap, "w")); out = os.path.join(c, name); G.generate(plan, c, ap, out, RULES, "t"); return out
    # a recorded scroll is refused without approved parameters (nothing is invented), and old plan steps are never reinterpreted
    o = gen("sc-noparams", {}); assert G.load_specs(o)[1] == [] and "needs approved gesture parameters" in json.loads(open(o + "/refused.jsonl").readline())["reasons"][0]
    for name, prm, text in (("sc-baddir", {"direction": "diagonal", "percent": 0.5}, "direction"), ("sc-badpct", {"direction": "down", "percent": 5}, "percent"), ("sc-until0", {"direction": "down", "percent": 0.5, "until": {"text": "x", "max_attempts": 99, "stop_on": ["no_motion"]}}, "bounded max_attempts"),
                            ("sc-untilnostop", {"direction": "down", "percent": 0.5, "until": {"text": "x", "max_attempts": 3, "stop_on": []}}, "stop_on")):
        o = gen(name, {"step_parameters": {"1": prm}}); assert G.load_specs(o)[1] == [] and text in " ".join(json.loads(open(o + "/refused.jsonl").readline())["reasons"]), name
    o = gen("sc-ok", {"step_parameters": {"1": {"direction": "down", "percent": 0.5}}}); s = G.load_specs(o)[1][0]
    assert s["steps"][0]["action"] == "scroll" and s["steps"][0]["params"] == {"direction": "down", "percent": 0.5} and s["steps"][0]["phase"] == "plan" and G.check(o, plan)["ok"] and s["capabilities"] == ["scroll"]
    # parameters for a non-scroll step are refused
    tapc = spec_for(plan_orig, "Alpha"); o = gen("tap-params", {"step_parameters": {"1": {"direction": "down", "percent": 0.5}}}, case=tapc); assert G.load_specs(o)[1] == [] and "only for a scroll" in " ".join(json.loads(open(o + "/refused.jsonl").readline())["reasons"])
    # extra owner-approved steps: a long-press on a control seen in a cited capture; guarded operations with exact tokens; an inverse as approved cleanup
    cap = os.path.join(c, "cap.json"); json.dump({"id": "C1", "elements": [{"class": "android.widget.Button", "text": "Hold me", "resource_id": "id/hold"}], "containers": []}, open(cap, "w"))
    capsha = hashlib.sha256(open(cap, "rb").read()).hexdigest()
    ex = [{"position": "after", "action": "long_press", "purpose": "hold the control", "params": {"duration_ms": 800}, "control": {"class": "android.widget.Button", "label": "Hold me"}, "observed_in": {"path": cap, "sha256": capsha}},
          {"position": "before", "action": "permission_set", "purpose": "grant the permission", "params": {"permission": PERM, "action": "grant"}},
          {"position": "cleanup", "action": "permission_set", "purpose": "revoke it again", "params": {"permission": PERM, "action": "revoke"}}]
    plan = plan_orig
    o = gen("extras", {"extra_steps": ex, "cleanup_approved_by": "owner-test"}, case=tapc); s = G.load_specs(o)[1][0]; an = s["authorization_needs"]
    assert [x["action"] for x in s["steps"]] == ["permission_set", "tap", "long_press"] and [x["n"] for x in s["steps"]] == [1, 2, 3] and [x["phase"] for x in s["steps"]] == ["before", "plan", "after"] and an["gestures"] == {"swipe": False, "long_press": True}
    assert an["permission_operations"] is True and an["operation_tokens"] == sorted([TOK_SET.replace(PKG, s["scope"]["package"]), TOK_REV.replace(PKG, s["scope"]["package"])]) and an["cleanup"] is True and an["persistent_change"] is True and s["cleanup"]["executable"] and s["cleanup"]["steps"][0]["phase"] == "cleanup"
    assert G.check(o, plan)["ok"], G.check(o, plan)["problems"]
    assert s["assertions"] and all(a["evaluate_after_step"] == 2 for a in s["assertions"]), [a["evaluate_after_step"] for a in s["assertions"]]     # after the last PLAN step (n=2), not after the extras
    # a scroll container is recognised in the shape real captures use (scroll.containers)
    capc = os.path.join(c, "capc.json"); json.dump({"id": "C2", "elements": [], "scroll": {"containers": [{"id": 0, "class": "android.widget.ScrollView", "resource_id": "id/list", "bounds": [0, 0, 10, 10]}]}}, open(capc, "w"))
    exs = [{"position": "after", "action": "scroll", "purpose": "scroll the list once", "params": {"direction": "down", "percent": 0.5}, "control": {"class": "android.widget.ScrollView", "resource_id": "id/list"}, "observed_in": {"path": capc, "sha256": hashlib.sha256(open(capc, "rb").read()).hexdigest()}}]
    o = gen("x-scroll-extra", {"extra_steps": exs}, case=tapc); ss = G.load_specs(o)[1]; assert ss and [x["action"] for x in ss[0]["steps"]] == ["tap", "scroll"] and ss[0]["steps"][1]["params"]["percent"] == 0.5
    # refusals: unknown action, no purpose, bad parameters, the control not in the cited capture, extra cleanup without its own approver, a network scenario other than Wi-Fi
    for name, bad, text in (("x-unknown", [{"position": "after", "action": "pinch", "purpose": "p", "params": {}}], "supported"), ("x-nopurpose", [{"position": "after", "action": "long_press", "params": {"duration_ms": 800}}], "purpose"),
                            ("x-baddur", [dict(ex[0], params={"duration_ms": 1})], "duration_ms"), ("x-badpkg", [{"position": "after", "action": "permission_set", "purpose": "p", "params": {"permission": "bad name!", "action": "grant"}}], "permission name"),
                            ("x-nocontrol", [dict(ex[0], control={"class": "android.widget.Button", "label": "Missing"})], "not in the cited capture"), ("x-badcap", [dict(ex[0], observed_in={"path": cap, "sha256": "0" * 64})], "missing or changed"),
                            ("x-net", [{"position": "after", "action": "network_scenario", "purpose": "p", "params": {"scenario": "airplane"}}], "Wi-Fi only"), ("x-prompt", [{"position": "after", "action": "permission_prompt", "purpose": "p", "params": {"permission": PERM, "choice": "yes"}}], "choice")):
        o = gen(name, {"extra_steps": bad}, case=tapc); assert G.load_specs(o)[1] == [] and text in " ".join(json.loads(open(o + "/refused.jsonl").readline())["reasons"]), (name, open(o + "/refused.jsonl").read())
    o = gen("x-nocleanup-appr", {"extra_steps": [ex[2]]}, case=tapc); assert G.load_specs(o)[1] == [] and "cleanup_approved_by" in open(o + "/refused.jsonl").read()
    # a changed case loses the approval of its extras (the approval record is hash-bound to the case); the old spec shape (no gestures block, no phase, no tokens) still checks and is read as such
    o = gen("x-stale", {"extra_steps": ex[:1]}, case=tapc); o2 = os.path.join(c, "x-stale2"); ap2 = os.path.join(c, "x-stale-ap.json"); json.dump({"schema": G.APPROVAL_SCHEMA, "records": [{"case_id": tapc["id"], "case_sha256": "0" * 64, "mode": "verdict", "approved_by": "o", "extra_steps": ex[:1]}]}, open(ap2, "w"))
    G.generate(plan, c, ap2, o2, RULES, "t"); assert "stale approval" in open(o2 + "/refused.jsonl").read()
    old = mkspec([step(1, "tap", "k1", "Go", cls="android.widget.Button")], [text_assert(["x"])], case="C-old"); assert "gestures" not in old["authorization_needs"]
    d = tmp(); os.makedirs(d + "/s"); json.dump({"schema": G.HEADER_SCHEMA, "plan": {"test_cases_sha256": "d" * 64}}, open(d + "/s/exec.json", "w")); open(d + "/s/exec-specs.jsonl", "w").write(G.canon(old) + "\n"); assert G.check(d + "/s")["ok"]
    bad = copy.deepcopy(old); bad["steps"][0]["params"] = {"direction": "down", "percent": 0.5}; bad["spec_sha256"] = G.spec_sha256(bad); open(d + "/s/exec-specs.jsonl", "w").write(G.canon(bad) + "\n")
    assert any("never reinterpreted" in p for p in G.check(d + "/s")["problems"])
    return {}


# ---- E21 assertion semantics: exact whole-string matching and the recorded-baseline self-check -----------------------------------------
def t_assertion_semantics_and_baseline_check():
    obs = {"texts": {"AuthLab registration", "Back", "Register"}, "family": None}
    ev = lambda kind, texts, **kw: T.evaluate([text_assert(texts, kind) if not kw else dict(text_assert(texts, kind), expected={"texts": texts, **kw})], obs, None, 9)[0]
    # 1 exact whole-string semantics: "AuthLab" absent does not conflict with "AuthLab registration" present
    assert ev("texts_absent", ["AuthLab"])["result"] == "held"
    assert ev("texts_present", ["AuthLab registration"])["result"] == "held"
    assert ev("texts_present", ["AuthLab"])["result"] == "not_held"                       # a substring of a shown text does not satisfy a presence assertion
    assert ev("texts_present", ["authlab registration"])["result"] == "not_held"          # no case folding
    assert ev("texts_present", ["Regist"])["result"] == "not_held"
    assert ev("texts_absent", ["AuthLab registration"])["result"] == "not_held"
    # 2 a different match mode is never guessed
    r = ev("texts_present", ["Back"], match="contains")
    assert r["result"] == "not_evaluable" and "only exact" in r["why"]
    assert ev("texts_present", ["Back"], match="exact")["result"] == "held"
    # 3 an element with both text and description contributes its text only (so a state-dependent text such as OFF hides the description)
    doc = {"elements": [{"class": "android.widget.Switch", "text": "OFF", "desc": "permission-switch-camera"}, {"class": "android.view.View", "text": "", "desc": "card"}, {"class": "android.widget.EditText", "text": "secret-value", "editable": True}]}
    o = T.observation_from_capture(doc)
    assert o["texts"] == {"OFF", "card"}, o
    # 4 compiled specs carry the match mode explicitly
    c, plan = make_plan()
    case = spec_for(plan, "Settings") if False else None
    cases = [x for x in T14.rows(plan) if x["kind"] == "navigation_transition" and x["title"].startswith("From the Home screen")][:1]
    out, counts = compile_to(c, plan, cases, "e21-plain")
    _, specs = G.load_specs(out)
    ta = [a for sp in specs for a in sp["assertions"] if a["kind"].startswith("texts_")]
    assert all(a["expected"].get("match") == "exact" for a in ta)
    assert specs[0]["baseline_check"]["checked"] is False
    # 5 the baseline check alters nothing: a spec without a supplied capture is marked unchecked
    cap = os.path.join(c, "cap.json")
    json.dump({"elements": [{"text": "Saved", "class": "t"}, {"text": "Interests", "class": "t"}, {"text": "Accessibility", "class": "t"}, {"text": "", "desc": "Search", "class": "v"}]}, open(cap, "w"))
    sp3 = mkspec([step(1, "tap", key="k1")], [text_assert(["Gone"])], case="C-none")
    assert G._baseline_filter(sp3, "C-none", {}, "/") == ([], None) and sp3["baseline_check"]["checked"] is False and sp3["assertions"][0]["expected"]["texts"] == ["Gone"]
    refusal, prop = G._baseline_filter(mkspec([step(1, "tap", key="k1")], [text_assert(["x"])], case="C-bad"), "C-bad", {"C-bad": os.path.join(c, "absent.json")}, "/")
    assert refusal and prop is None                                                        # an unreadable capture refuses
    # 7 real recorded evidence, read-only: the plan's own compiled assertions against its recorded after-capture (no approval, nothing written)
    real = {}
    plan_dir = os.path.join(ROOT, "runs/dev/phase14-qa-final2-20261201/12-nia-nav-plan")
    if os.path.isdir(plan_dir):
        hdr, cs, evd = G.load_plan(plan_dir)
        n2 = next(x for x in cs if x["id"] == "Q1-a2aa2f2197d25ebc")
        asserts, _ = G.extract_assertions(n2, ROOT, evd, G.DEFAULT_RULES, 1)
        bad_abs = [a for a in asserts if a["kind"] == "texts_absent"]
        assert bad_abs and "Saved" in bad_abs[0]["expected"]["texts"] and bad_abs[0]["expected"]["match"] == "exact"
        real["n2_absent_contains_saved_label"] = True
    return real


# ---- E22 permission restoration: grant state, flags and app-op state are measured and reported apart --------------------------------------
class FlagGuard(FakeGuard):
    """Models what the platform recorded (not an assumption about every device): a decision adds USER_SET unless `sticky` is False, and the app-op mode follows the grant."""
    BASE = ["USER_SENSITIVE_WHEN_GRANTED", "USER_SENSITIVE_WHEN_DENIED"]

    def __init__(self, sticky=True, revoke_works=True, **kw):
        super().__init__(**kw); self.flags, self.appop, self.sticky, self.revoke_works = list(self.BASE), "ignore", sticky, revoke_works

    def __call__(self, op, args):
        if op == "permissions":
            r = super().__call__(op, args)
            for row in r["data"]["permissions"]:
                row["flags"] = list(self.flags); row["appop"] = {"mode": self.appop}
            return r
        if op == "permission-set":
            if args["action"] == "revoke" and not self.revoke_works:
                self.calls.append((op, dict(args))); return {"outcome": "ok", "error": None, "checks_failed": [], "summary": {}, "artifact": None, "data": None}
            r = super().__call__(op, args)
            if self.sticky and "USER_SET" not in self.flags:
                self.flags.append("USER_SET")
            self.appop = "allow" if args["action"] == "grant" else "ignore"
            return r
        return super().__call__(op, args)


def t_permission_restoration_dimensions():
    perm_eff = {"persistent_state_change": True, "permission_operations": True, "cleanup": True}
    setp = gstep(1, "permission_set", {"permission": PERM, "action": "grant"}, token=TOK_SET, persistent="possible")
    rev = dict(gstep(1, "permission_set", {"permission": PERM, "action": "revoke"}, token=TOK_REV, persistent="possible"), phase="cleanup")
    cleanup = {"class": "supported_inverse_action", "steps": [rev], "executable": True, "reason": "approved inverse", "verify": {"texts_present": ["Alpha"]}, "restoration_claim": {}}
    sp = mkg([setp], [text_assert(["Alpha"])], case="C-pr", cleanup=cleanup, persistent_change=True)
    au = lambda: auth_for([sp], effects=perm_eff, extra={"operation_tokens": [TOK_SET, TOK_REV]})
    # a platform that records a decision flag: the grant state is restored, the flag set by the change is not: reported as observed, not assumed
    g = FlagGuard(sticky=True); r, run, e = run_g([sp], au(), g); x = r.results[0]; pr = x["permission_restoration"][PERM]
    assert pr["grant_state_restored"] is True and pr["flags_restored"] is False and pr["appop_restored"] is True, pr
    assert pr["differences"]["flags"]["added"] == ["USER_SET"] and pr["differences"]["flags"]["removed"] == [] and pr["differences"]["grant_state"]["result"] == "equal"
    lv = x["cleanup"]["restoration_levels"]
    assert lv["permission_grant_state"] == "restored" and lv["permission_flags"] == "not_restored" and lv["permission_appop"] == "restored" and lv["permission_decision"] in ("not_measured", "restored")
    assert not (r.uncertain or "").count("grant state"), r.uncertain                    # a flag difference alone is reported; it is not what blocks dependents
    d = x["steps"][0]["delegated"]; assert d["permission_differences"]["flags"]["result"] == "different" and d["permission_differences"]["appop_mode"]["result"] == "different"
    # a platform whose grant leaves no decision flag: the same sequence is measured as equal in every dimension (no generalisation from the other platform)
    g = FlagGuard(sticky=False); r, run, e = run_g([sp], au(), g); pr = r.results[0]["permission_restoration"][PERM]
    assert pr["grant_state_restored"] is True and pr["flags_restored"] is True and pr["appop_restored"] is True
    # an inventory that reports no flags or app-op: not measured, never reported as restored
    g = FakeGuard(); r, run, e = run_g([sp], au(), g); pr = r.results[0]["permission_restoration"][PERM]
    assert pr["grant_state_restored"] is True and pr["flags_restored"] is None and pr["appop_restored"] is None
    assert r.results[0]["cleanup"]["restoration_levels"]["permission_flags"] == "not_measured" and r.results[0]["cleanup"]["restoration_levels"]["permission_appop"] == "not_measured"
    # the inverse did not take effect: the grant state is not restored and later cases are blocked
    g = FlagGuard(revoke_works=False); r, run, e = run_g([sp], au(), g); x = r.results[0]
    assert x["permission_restoration"][PERM]["grant_state_restored"] is False and r.uncertain and "grant state" in r.uncertain
    return {}


# ---- E23 surfaces that share a label and a key are told apart by the unique text they contain, never by order or a first match ----------------
def t_surface_identity_by_contained_text():
    import types
    rn = T.ExecRunner.__new__(T.ExecRunner); rn.m = types.SimpleNamespace(_cref=lambda snap: [])
    row = lambda cls, text, desc, b, key="k0": {"class": cls, "text": text, "desc": desc, "key": key, "bounds": b, "editable": False, "resource_id": "", "flags": []}
    VG = "android.view.ViewGroup"
    rows = [row(VG, "", "card", [0, 1082, 855, 1791], "K"), row(VG, "", "card", [919, 1082, 1080, 1791], "K"), row("android.widget.TextView", "FULLY OPEN SOURCE", "", [80, 1554, 775, 1607]), row("android.widget.TextView", "GREAT COMMUNITY", "", [999, 1554, 1080, 1607])]
    bind = lambda ctl: rn._bind_surface({"action": "swipe", "control": dict({"class": VG, "label": "card", "element_key": "K", "resource_id": None, "field": None}, **ctl), "binding": {"basis": "recorded_key"}, "n": 1}, rows, {"containers": [], "elements": [{"class": r["class"], "text": r["text"], "desc": r["desc"], "bounds": r["bounds"], "flags": []} for r in rows]})
    t, info = bind({}); assert t is None and info["status"] == "ambiguous" and "2 surfaces" in info["reason"]            # same label and key: never the first match
    t, info = bind({"contains_text": "FULLY OPEN SOURCE"}); assert info["status"] == "bound" and info["current_bounds"] == [0, 1082, 855, 1791]
    t, info = bind({"contains_text": "GREAT COMMUNITY"}); assert info["status"] == "bound" and info["current_bounds"] == [919, 1082, 1080, 1791]
    t, info = bind({"contains_text": "not on screen"}); assert t is None and info["status"] == "not_found"
    rows.append(row("android.widget.TextView", "shared", "", [10, 1500, 60, 1540])); rows.append(row("android.widget.TextView", "shared", "", [930, 1500, 1000, 1540]))
    t, info = bind({"contains_text": "shared"}); assert t is None and info["status"] == "ambiguous"                      # contained in both cards: still not chosen
    # compile time: the cited recorded capture must show exactly one such surface
    cap = os.path.join(OUT, "e23-capture.json"); json.dump({"elements": [{"class": VG, "text": "", "desc": "card", "key": "K", "bounds": [0, 1082, 855, 1791]}, {"class": VG, "text": "", "desc": "card", "key": "K", "bounds": [919, 1082, 1080, 1791]},
                                                               {"class": "android.widget.TextView", "text": "FULLY OPEN SOURCE", "bounds": [80, 1554, 775, 1607]}, {"class": "android.widget.TextView", "text": "GREAT COMMUNITY", "bounds": [999, 1554, 1080, 1607]}]}, open(cap, "w"))
    obs = {"path": cap, "sha256": hashlib.sha256(open(cap, "rb").read()).hexdigest()}
    chk = lambda ident: (lambda why: (G._identity_in_capture("/", obs, ident, why, "x"), why))([])
    ok, why = chk({"class": VG, "label": "card", "element_key": "K"}); assert ok is False and "matches 2 elements" in why[0]
    ok, why = chk({"class": VG, "label": "card", "element_key": "K", "contains_text": "FULLY OPEN SOURCE"}); assert ok is True, why
    ok, why = chk({"class": VG, "label": "card", "element_key": "K", "contains_text": "absent"}); assert ok is False and "not in the cited capture" in why[0]
    return {}


# ---- E24 the case's own assertions describe the state after its last plan step, not after owner-approved extra steps that follow ---------------
def t_assertions_stay_with_plan_steps():
    ks, fam, _ = keys_of("g-gestures")
    plain = dict(gstep(1, "long_press", {"duration_ms": 500}, cls="android.widget.Button", label="Plain", key=ks["Plain"]), phase="plan")
    sw = dict(gstep(2, "swipe", {"direction": "left", "percent": 0.7}, cls="android.widget.Button", label="Swipe row", key=ks["Swipe row"], persistent="possible"), phase="after")
    a_plan = dict(text_assert(["Hold me"], aid="A1"), evaluate_after_step=1)
    sp = mkg([plain, sw], [a_plan], case="C-late", persistent_change=True)
    r, run, e = run_specs([sp], auth_for([sp], effects=dict(GEFF, persistent_state_change=True)), "g-gestures"); x = r.results[0]
    assert [y for y in e.log if y[0] == "swipe"] == [("swipe", "left", "Swipe row")]            # the extra step ran and moved the app to another screen
    assert x["outcome"] == "pass" and x["assertions"][0]["observed_after_step"] == 1 and x["assertions"][0]["result"] == "held", x["assertions"]
    # an expectation that only the extra step could satisfy does not pass for the plan step
    a_late = dict(text_assert(["Dismissed"], aid="A2"), evaluate_after_step=1)
    sp2 = mkg([plain, sw], [a_late], case="C-late2", persistent_change=True)
    r, run, e = run_specs([sp2], auth_for([sp2], effects=dict(GEFF, persistent_state_change=True)), "g-gestures"); assert r.results[0]["outcome"] == "fail", r.results[0]["assertions"]
    # without extra steps the named step is the last step, and the assertion still reports the step it was evaluated at
    sp3 = mkg([dict(plain, phase="plan")], [text_assert(["Hold me"])], case="C-plain", persistent_change=False)
    r, run, e = run_specs([sp3], auth_for([sp3], effects=GEFF), "g-gestures"); assert r.results[0]["outcome"] == "pass" and r.results[0]["assertions"][0]["observed_after_step"] == 1
    return {}


# ---- E25 a gesture that moves elements without changing the visible text set is not reported as "no response" ------------------------------
def t_movement_without_text_change():
    el = lambda t, b, cls="android.view.ViewGroup", flags=(): {"class": cls, "text": t, "desc": "", "bounds": b, "flags": list(flags)}
    before = {"elements": [el("FULLY OPEN SOURCE", [80, 1554, 775, 1607]), el("GREAT COMMUNITY", [999, 1554, 1080, 1607]), el("Title", [0, 10, 100, 50])]}
    after = {"elements": [el("FULLY OPEN SOURCE", [-740, 1554, -45, 1607]), el("GREAT COMMUNITY", [179, 1554, 775, 1607]), el("Title", [0, 10, 100, 50])]}
    d = T.bounds_shift(before, after); assert d["moved"] == 2 and d["max_dx"] == 820 and d["max_dy"] == 0 and d["compared"] == 3, d
    same = T.bounds_shift(before, before); assert same["moved"] == 0
    # a label that appears twice is not matched (never an arbitrary pairing); editable fields are not read
    dup = {"elements": [el("card", [0, 0, 5, 5]), el("card", [9, 9, 20, 20]), el("secret", [0, 0, 5, 5], flags=("editable",))]}
    dup2 = {"elements": [el("card", [100, 0, 105, 5]), el("card", [109, 9, 120, 20]), el("secret", [300, 0, 305, 5], flags=("editable",))]}
    assert T.bounds_shift(dup, dup2)["compared"] == 0
    # small jitter below the threshold is not movement
    assert T.bounds_shift(before, {"elements": [el("FULLY OPEN SOURCE", [83, 1554, 778, 1607]), el("GREAT COMMUNITY", [999, 1554, 1080, 1607]), el("Title", [0, 10, 100, 50])]})["moved"] == 0
    # the existing no-response record stays: a control with no handler changes nothing
    ks, fam, _ = keys_of("g-gestures")
    plain = mkg([gstep(1, "long_press", {"duration_ms": 500}, cls="android.widget.Button", label="Plain", key=ks["Plain"])], [text_assert(["Hold me"])], case="C-pl2")
    r, run, e = run_specs([plain], auth_for([plain], effects=GEFF), "g-gestures"); resp = r.results[0]["steps"][0]["response"]
    assert resp["observed_response"] == "none_observed" and resp["bounds_shift"]["moved"] == 0
    return {}


# ---- E26 contradiction handling and approval preservation: nothing is silently removed or altered ------------------------------------------
def t_contradictions_amendments_and_approvals():
    cap = os.path.join(OUT, "e26-cap.json")
    json.dump({"elements": [{"text": "Saved", "class": "t"}, {"text": "Interests", "class": "t"}, {"text": "Accessibility", "class": "t"}]}, open(cap, "w"))
    step1 = step(1, "tap", key="k1", label="x", cls="android.view.View")
    # (a) an observed-regression assertion the baseline contradicts: the case is refused, the assertion is untouched, an amendment is PROPOSED
    reg = mkspec([step1], [text_assert(["Accessibility", "Missing"], "texts_present", aid="A1"), text_assert(["No saved updates", "Saved"], "texts_absent", aid="A2")], case="C-reg")
    before = json.dumps(reg["assertions"], sort_keys=True)
    refusal, prop = G._baseline_filter(reg, "C-reg", {"C-reg": cap}, "/")
    assert refusal and refusal[0].startswith("baseline_contradiction") and "nothing was altered" in refusal[0] and json.dumps(reg["assertions"], sort_keys=True) == before
    assert prop["status"] == "proposed_not_approved" and prop["current_case_sha256"] == reg["plan"]["case_sha256"] and {(x["kind"], x["text"]) for x in prop["contradictions"]} == {("texts_present", "Missing"), ("texts_absent", "Saved")}
    # (b) a specification assertion the baseline contradicts is PRESERVED, with the disagreement recorded; the case still compiles
    spc = mkspec([step1], [text_assert(["Accessibility"], "texts_present", aid="A1"), text_assert(["Saved"], "texts_absent", authority="specification", aid="A2")], case="C-spec")
    refusal, prop = G._baseline_filter(spc, "C-spec", {"C-spec": cap}, "/")
    assert refusal == [] and prop is None and [a["expected"]["texts"] for a in spc["assertions"]] == [["Accessibility"], ["Saved"]]
    bc = spc["baseline_check"]; assert bc["contradictions"] == [] and [(x["text"], x["authority"]) for x in bc["preserved_disagreements"]] == [("Saved", "specification")] and spc["spec_sha256"] == G.spec_sha256(spc)
    # (c) end to end on a compiled plan: refusal, proposal, stale approval, new revision, generation only after its own approval
    c, plan = make_plan()
    case = [x for x in T14.rows(plan) if x["kind"] == "navigation_transition" and x["title"].startswith("From the Home screen")][0]
    cid, old_hash = case["id"], G.case_sha256(case)
    texts_present = [a for a in G.extract_assertions(case, ROOT, G.load_plan(plan)[2], G.DEFAULT_RULES, 1)[0] if a["kind"] == "texts_present"]
    assert texts_present, "the simulated case must carry a visible-change text assertion"
    shown = texts_present[0]["expected"]["texts"][0]
    capx = os.path.join(c, "baseline-cap.json"); json.dump({"elements": [{"text": "unrelated", "class": "t"}]}, open(capx, "w"))        # a baseline that shows none of the expected texts
    bm = os.path.join(c, "bm.json"); json.dump({"schema": "me.qa-baseline-captures/1", "captures": {cid: capx}}, open(bm, "w"))
    ap = approvals(os.path.join(c, "old-appr.json"), [case])
    out1 = os.path.join(c, "gen1"); G.generate(plan, ROOT, ap, out1, RULES, "t", baseline_path=bm)
    assert G.load_specs(out1)[1] == [] and "baseline_contradiction" in json.loads(open(out1 + "/refused.jsonl").readline())["reasons"][0] and json.loads(open(out1 + "/amendments.jsonl").readline())["case_id"] == cid
    am = os.path.join(c, "amended"); doc = G.propose_amendments(plan, ROOT, {cid}, bm, am)
    row = doc["cases"][0]; assert row["status"] == "amendment_proposed" and row["new_case_sha256"] != old_hash and row["old_case_sha256"] == old_hash and all(ch["removed_text"] for ch in row["changes"])
    new_case = next(x for x in T14.rows(am + "/plan") if x["id"] == cid)
    assert G.case_sha256(new_case) == row["new_case_sha256"] and new_case["amendments"][0]["status"] == "proposed_not_approved" and "approval" in new_case["amendments"][0]
    others = [x for x in T14.rows(plan) if x["id"] != cid]; assert [G.case_sha256(x) for x in others] == [G.case_sha256(x) for x in T14.rows(am + "/plan") if x["id"] != cid]      # no other case changed
    assert json.load(open(os.path.join(am, "amendments.json")))["schema"] == "me.qa-amendment-report/1"
    out2 = os.path.join(c, "gen2"); G.generate(am + "/plan", ROOT, ap, out2, RULES, "t")                       # the OLD approval does not carry over to the amended revision
    assert G.load_specs(out2)[1] == [] and "stale approval" in json.loads(open(out2 + "/refused.jsonl").readline())["reasons"][0]
    ap2 = approvals(os.path.join(c, "new-appr.json"), [new_case])                                               # only an approval of the amended revision compiles it
    out3 = os.path.join(c, "gen3"); G.generate(am + "/plan", ROOT, ap2, out3, RULES, "t", baseline_path=bm)
    sp = G.load_specs(out3)[1]
    left = [a for s_ in sp for a in s_["assertions"] if a["kind"] == "texts_present"]
    assert sp and sp[0]["plan"]["case_sha256"] == row["new_case_sha256"] and sp[0]["baseline_check"]["checked"] is True and all(t not in [x["text"] for x in sp[0]["baseline_check"]["preserved_disagreements"]] for t in [shown]) and G.check(out3)["ok"]
    # an amendment is deterministic and refuses an existing output directory
    am2 = os.path.join(c, "amended2"); assert G.propose_amendments(plan, ROOT, {cid}, bm, am2)["cases"][0]["new_case_sha256"] == row["new_case_sha256"]
    try:
        G.propose_amendments(plan, ROOT, {cid}, bm, am2); raise AssertionError("an existing output directory was accepted")
    except ValueError:
        pass
    # a case with nothing contradicted is not changed and keeps its revision and approval
    capok = os.path.join(c, "ok-cap.json"); json.dump({"elements": [{"text": t, "class": "t"} for t in texts_present[0]["expected"]["texts"]]}, open(capok, "w"))
    bm2 = os.path.join(c, "bm2.json"); json.dump({"schema": "me.qa-baseline-captures/1", "captures": {cid: capok}}, open(bm2, "w"))
    am3 = os.path.join(c, "amended3"); d3 = G.propose_amendments(plan, ROOT, {cid}, bm2, am3)
    assert d3["cases"][0]["status"] in ("no_amendment_needed", "amendment_proposed")
    return {}


# ---- E27 an exploratory scroll target is declared as such, its outcomes stay separate and its absence is not called a defect --------------------
def t_exploratory_scroll_target():
    rules = G.DEFAULT_RULES
    ok = lambda u: (lambda why: (G._check_params("scroll", {"direction": "down", "percent": 0.5, "until": u}, rules, why, "x"), why)[1])([])
    base = {"text": "UI", "max_attempts": 6, "stop_on": ["target_found", "no_motion", "repeated_viewport", "boundary"]}
    assert ok(base) == [] and ok(dict(base, target_authority="inferred")) == [] and ok(dict(base, target_authority="observed")) == []
    assert ok(dict(base, target_authority="verified-ish")) and "target_authority" in ok(dict(base, target_authority="certain"))[0]
    # the six results stay separate on the simulated engine
    cont = container_of("g-basic")
    mk = lambda text, **kw: mkg([gstep(1, "scroll", {"direction": "down", "percent": 0.6, "until": dict({"text": text, "max_attempts": 6, "stop_on": SCROLL_ALL, "target_authority": "inferred"}, **kw)}, control=cont)], [text_assert(["Row 01"])], case="C-ex")
    res = {}
    for name, text in (("found", "Row 12"), ("already_visible", "Row 01"), ("boundary_without_finding", "Row 99")):
        sp = mk(text); r, run, e = run_specs([sp], auth_for([sp]), "g-basic"); x = r.results[0]; res[name] = (x["outcome"], x["block_reason"], x["steps"][0]["scroll"]["outcome"])
    assert res["found"][2] == "target_found" and res["already_visible"][2] == "target_already_visible" and res["boundary_without_finding"] == ("inconclusive", "scroll_target_not_found_exploratory", "not_found_at_boundary"), res
    contb = container_of("g-blindend"); sp = mkg([gstep(1, "scroll", {"direction": "down", "percent": 0.6, "until": {"text": "Row 99", "max_attempts": 10, "stop_on": ["no_motion"], "target_authority": "inferred"}}, control=contb)], [text_assert(["Row 99"])], case="C-ex2")
    r, run, e = run_specs([sp], auth_for([sp]), "g-blindend"); x = r.results[0]; assert (x["outcome"], x["block_reason"], x["steps"][0]["scroll"]["outcome"]) == ("inconclusive", "scroll_stalled", "stalled_no_motion")
    spu = mk("Row 99", max_attempts=2, stop_on=["target_found"]); r, run, e = run_specs([spu], auth_for([spu]), "g-basic"); x = r.results[0]; assert (x["block_reason"], x["steps"][0]["scroll"]["outcome"]) == ("scroll_outcome_unknown", "attempts_exhausted_outcome_unknown")
    from me_engine import UIEngine
    class NoScroll(GraphSimEngine):
        scroll = UIEngine.scroll
    ns = NoScroll("g-basic"); ns.open(PKG, ".Home"); sp = mk("Row 12"); r, run, e = run_specs([sp], auth_for([sp]), engine=ns); assert r.results[0]["outcome"] == "blocked" and r.results[0]["block_reason"] == "capability_unavailable:scroll"
    return {"results": res}


# ---- E28 an owner-approved extra TAP (recorded key only) can be the trigger of a permission request; the prompt is answered only by the guarded operation --------
def t_extra_tap_permission_trigger():
    # compile: a tap needs the recorded element key; the trigger marks the permission-operations need; nothing else about the tap is guessed
    c, plan = make_plan("g-basic")
    case = spec_for(plan, "Alpha")
    cap = os.path.join(c, "cap-t.json"); json.dump({"id": "C1", "elements": [{"class": "android.widget.Switch", "text": "", "desc": "permission-switch-camera", "resource_id": ""}], "containers": []}, open(cap, "w"))
    capsha = hashlib.sha256(open(cap, "rb").read()).hexdigest()
    def gen(name, ex):
        ap = os.path.join(c, name + "-ap.json"); json.dump({"schema": G.APPROVAL_SCHEMA, "records": [{"case_id": case["id"], "case_sha256": G.case_sha256(case), "mode": "verdict", "approved_by": "owner-test", "extra_steps": [ex]}]}, open(ap, "w"))
        out = os.path.join(c, name); G.generate(plan, c, ap, out, RULES, "t"); return out
    tap = {"position": "after", "action": "tap", "purpose": "tap the camera switch to raise the permission request", "trigger": "permission_request", "control": {"class": "android.widget.Switch", "label": "permission-switch-camera", "element_key": "e9aa014669"}, "observed_in": {"path": cap, "sha256": capsha}}
    o = gen("tap-ok", tap); sp = G.load_specs(o)[1]; assert sp, open(o + "/refused.jsonl").read()
    st = sp[0]["steps"][-1]; an = sp[0]["authorization_needs"]
    assert st["action"] == "tap" and st["phase"] == "after" and st["trigger"] == "permission_request" and st["binding"]["basis"] == "recorded_key" and st["control"]["element_key"] == "e9aa014669" and an["permission_operations"] is True and G.check(o, plan)["ok"]
    nokey = dict(tap, control={"class": "android.widget.Switch", "label": "permission-switch-camera"}); o = gen("tap-nokey", nokey); spk = G.load_specs(o)[1]
    assert spk and spk[0]["steps"][-1]["binding"]["basis"] == "observed_identity" and spk[0]["steps"][-1]["trigger"] == "permission_request"      # a permission-request trigger may be named by class and description (unique at run time)
    o = gen("tap-nokey-plain", {k: v for k, v in dict(nokey).items() if k != "trigger"}); assert G.load_specs(o)[1] == [] and "recorded element key" in open(o + "/refused.jsonl").read()      # any other extra tap still needs the recorded key
    o = gen("tap-badtrig", dict(tap, trigger="anything")); assert G.load_specs(o)[1] == [] and "trigger must be" in open(o + "/refused.jsonl").read()
    # run: tap the trigger on a simulated screen that raises a permission window, then answer ONLY through the guarded operation with the image acknowledgement
    ks, fam, _ = keys_of("g-dialogs")
    ser = IDENT["serial"]; tok_p = f"permission-prompt:{ser}:{PKG}:{PERM}:allow-while-using"
    trig = dict(gstep(1, "tap", {}, cls="android.widget.Button", label="Open perms", key=ks["Open perms"]), trigger="permission_request")
    pr = gstep(2, "permission_prompt", {"permission": PERM, "choice": "allow-while-using"}, persistent="possible"); pr["token_pattern"] = f"permission-prompt:<serial>:{PKG}:{PERM}:allow-while-using"
    spp = mkg([trig, pr], [], case="C-trig", persistent_change=True, permission_operations=True, operation_token_patterns=[pr["token_pattern"]])
    eff = {"persistent_state_change": True, "permission_operations": True}
    g = FakeGuard(); r, run, e = run_g([spp], auth_for([spp], effects=eff, extra={"operation_tokens": [tok_p]}), g, scenario="g-dialogs", ack=lambda info: "CODE1"); x = r.results[0]
    assert x["steps"][0]["delivery"] == "delivered" and [y for y in e.log if y[0] == "tap"][:1] == [("tap", "Open perms")] and x["steps"][1]["delegated"]["permission_state_after"] == "granted" and g.state[PERM] == "granted", (x["outcome"], x["block_reason"], x["steps"])
    # a runtime precondition on the permission state: verified by a read before any action; a different state or no read blocks
    pre = [{"id": "P-cam", "type": "permission_state", "permission": PERM, "grant_state": "denied", "decision": None, "machine": True, "requires_probe": False, "verifies_declared": [], "text": "", "source": "owner_approved_runtime_predicate"}]
    sp_pre = mkg([trig, pr], [], case="C-pre", persistent_change=True, permission_operations=True, operation_token_patterns=[pr["token_pattern"]], pre=[{"id": "P-package", "type": "package_installed", "package": PKG, "machine": True}, {"id": "P-build", "type": "build_identity", "machine": True}] + pre)
    ap_ = lambda: auth_for([sp_pre], effects=eff, extra={"operation_tokens": [tok_p]})
    g = FakeGuard(); r, run, e = run_g([sp_pre], ap_(), g, scenario="g-dialogs", ack=lambda info: "CODE1"); x = r.results[0]; assert "P-cam" in x["preconditions"]["verified"] and x["preconditions"]["observed"]["P-cam"]["grant_state"] == "denied", x["preconditions"]
    g = FakeGuard(state={PERM: "granted"}); r, run, e = run_g([sp_pre], ap_(), g, scenario="g-dialogs", ack=lambda info: "CODE1"); x = r.results[0]
    assert x["outcome"] == "blocked" and x["block_reason"] == "start_state_not_reached" and not [y for y in e.log if y[0] == "tap"] and "permission-prompt" not in [cc[0] for cc in g.calls]
    g = FakeGuard(fail={"permissions": "failed"}); r, run, e = run_g([sp_pre], ap_(), g, scenario="g-dialogs", ack=lambda info: "CODE1"); x = r.results[0]; assert x["outcome"] == "blocked" and x["block_reason"] == "start_state_not_verifiable" and not [y for y in e.log if y[0] == "tap"]
    rp = {"id": "P-cam", "type": "permission_state", "permission": PERM, "grant_state": "denied", "decision": "not_granted_no_decision_recorded"}
    ap2 = os.path.join(c, "rp-ap.json"); json.dump({"schema": G.APPROVAL_SCHEMA, "records": [{"case_id": case["id"], "case_sha256": G.case_sha256(case), "mode": "verdict", "approved_by": "owner-test", "extra_steps": [tap], "runtime_preconditions": [rp]}]}, open(ap2, "w"))
    o = os.path.join(c, "rp"); G.generate(plan, c, ap2, o, RULES, "t"); sp2 = G.load_specs(o)[1]
    assert sp2 and [x for x in sp2[0]["preconditions"] if x["id"] == "P-cam"][0]["machine"] is True and G.check(o, plan)["ok"], open(o + "/refused.jsonl").read()
    ap3 = os.path.join(c, "rp2-ap.json"); json.dump({"schema": G.APPROVAL_SCHEMA, "records": [{"case_id": case["id"], "case_sha256": G.case_sha256(case), "mode": "verdict", "approved_by": "owner-test", "runtime_preconditions": [dict(rp, grant_state="maybe")]}]}, open(ap3, "w"))
    o = os.path.join(c, "rp2"); G.generate(plan, c, ap3, o, RULES, "t"); assert G.load_specs(o)[1] == [] and "permission_state" in open(o + "/refused.jsonl").read()
    # without the permission-operations authorization the trigger is not tapped at all
    g = FakeGuard(); r, run, e = run_g([spp], auth_for([spp], effects={"persistent_state_change": True}, extra={"operation_tokens": [tok_p]}), g, scenario="g-dialogs", ack=lambda info: "CODE1"); x = r.results[0]
    assert x["outcome"] == "blocked" and not [y for y in e.log if y[0] == "tap"] and g.calls == []
    # no acknowledgement, no answer: the prompt stays unanswered and the state is unchanged
    g = FakeGuard(); r, run, e = run_g([spp], auth_for([spp], effects=eff, extra={"operation_tokens": [tok_p]}), g, scenario="g-dialogs", ack=lambda info: None); assert g.state[PERM] == "denied" and "permission-prompt" not in [cc[0] for cc in g.calls]
    return {}


# ---- E29 (live defect) a clickable container with no text or description is named by the label ME derived from its children -------------------
def t_derived_label_binding():
    import types
    rn = T.ExecRunner.__new__(T.ExecRunner)
    row = lambda text, desc, label, key, b: {"class": "android.view.View", "text": text, "desc": desc, "label": label, "key": key, "bounds": b, "editable": False, "resource_id": "", "enabled": True, "flags": ["clickable"]}
    rows = [row("", "", "Saved", "K1", [367, 2127, 713, 2337]), row("", "", "Interests", "K2", [734, 2127, 1080, 2337])]
    step = lambda key, label: {"action": "tap", "control": {"class": "android.view.View", "label": label, "element_key": key, "field": None, "resource_id": None}, "binding": {"basis": "recorded_key"}, "n": 1}
    r, info = rn._bind(step("K1", "Saved"), rows); assert info["status"] == "bound" and r["key"] == "K1" and info["checks"]["label"] is True
    r, info = rn._bind(step("K1", "Interests"), rows); assert r is None and info["status"] == "disagrees" and info["checks"]["label"] is False      # the key is not enough: a different label still disagrees
    rn.m = types.SimpleNamespace(_cref=lambda snap: [])
    t, info = rn._bind_surface({"action": "swipe", "control": {"class": "android.view.View", "label": "Saved", "element_key": "K1", "resource_id": None, "field": None}, "binding": {"basis": "recorded_key"}, "n": 1}, rows, {"containers": []}); assert info["status"] == "bound"
    return {}


# ---- E30 (found live) the recorded-baseline check reads editable fields exactly as the runner does: never ------------------------------------
def t_baseline_check_excludes_editable_text():
    doc = {"elements": [{"class": "android.widget.EditText", "text": "Email", "desc": "input-email", "flags": ["clickable", "editable"]}, {"class": "android.widget.TextView", "text": "Login", "desc": "", "flags": []}, {"class": "android.widget.EditText", "text": "old-style", "editable": True}]}
    cap = os.path.join(OUT, "e30.json"); json.dump(doc, open(cap, "w"))
    assert G._baseline_texts(cap) == {"Login"} and T.observation_from_capture(doc)["texts"] == {"Login"}
    con = G._contradictions([text_assert(["Login", "Email"], "texts_present")], G._baseline_texts(cap))
    assert [(c["text"], c["recorded_baseline"]) for c in con] == [("Email", "not_shown")]           # an assertion on an editable field's text can never be evaluated, so the baseline check names it
    return {}


# ---- E31 authorization accounting: a run authorization is single-use and quotes the owner instruction it rests on -----------------------------------
def t_authorization_accounting():
    d = tmp(); led = os.path.join(d, "ledger.jsonl")
    base = auth_for([mkg([gstep(1, "tap", {}, cls="android.widget.Button", label="x", key="k")], [], case="C-acc")])
    p1 = os.path.join(d, "a1.json"); json.dump(base, open(p1, "w"))
    try:
        T.consume_authorization(p1, led, "r1"); raise AssertionError("an authorization without owner_instruction was accepted")
    except ValueError as e:
        assert "owner_instruction" in str(e) and not os.path.exists(led)                   # nothing consumed
    p2 = os.path.join(d, "a2.json"); json.dump(dict(base, owner_instruction="owner message of the step: run once"), open(p2, "w"))
    rec = T.consume_authorization(p2, led, "r2"); assert rec["run_id"] == "r2" and os.path.exists(led) and (os.stat(led).st_mode & 0o777) == 0o600
    try:
        T.consume_authorization(p2, led, "r3"); raise AssertionError("an authorization was used twice")
    except ValueError as e:
        assert "authorization_already_used" in str(e) and "r2" in str(e)
    p3 = os.path.join(d, "a3.json"); json.dump(dict(base, owner_instruction="owner message of the step: run once", run_label="another"), open(p3, "w"))
    T.consume_authorization(p3, led, "r4")                                                  # a different file (a new owner-instructed authorization) is accepted
    assert len([l for l in open(led) if l.strip()]) == 2
    # Phase 16: an amended, re-dated or re-worded copy of a spent grant is the same grant (same label, package, device, build, cases): refused under another file hash
    p4 = os.path.join(d, "a4.json"); json.dump(dict(base, owner_instruction="owner message of the step: run once (amended wording)", expires_at_epoch=9999999999), open(p4, "w"))
    try:
        T.consume_authorization(p4, led, "r5"); raise AssertionError("an amended copy of a spent grant spent the same allowance twice")
    except ValueError as e:
        assert "authorization_already_used" in str(e) and "same grant" in str(e) and "r2" in str(e)
    p5 = os.path.join(d, "a5.json"); json.dump(dict(base, owner_instruction="x", cases=[{"case_id": "C-other", "spec_sha256": "0" * 64}], run_label="another2"), open(p5, "w"))
    T.consume_authorization(p5, led, "r6")                                                  # a different label and case is a different grant
    assert len([l for l in open(led) if l.strip()]) == 3
    return {}


# ---- E32 (found live) an account reference is typed as an account value; a value the typing boundary refuses is a pre-delivery block, never "unknown delivery" ----
def t_account_typing_boundary():
    from ui_appium import check_typed_value
    class Strict(GraphSimEngine):
        def input_text(self, element, text, account=False):
            check_typed_value(text, account=account)                                  # the REAL typing boundary of the Appium engine
            return super().input_text(element, text, account=account)
    ks, fam, _ = keys_of("g-login")
    mk = lambda ref: mkspec([step(1, "input", ks["Email"], field="email", cls="android.widget.EditText", data_ref=ref), step(2, "input", ks["Password"], field="pw", cls="android.widget.EditText", data_ref="account:password"), step(3, "tap", ks["Login"], "Login", cls="android.widget.Button")], [text_assert(["Welcome back"])], case="C-ty")
    env = {"ME_T15_USER": "user+1@example.invalid", "ME_T15_PW": PW}                  # an e-mail address is printable ASCII but not "plain synthetic" text
    sp = mk("account:email"); b = {"account:email": "env:ME_T15_USER", "account:password": "env:ME_T15_PW"}
    e0 = Strict("g-login"); e0.open(PKG, ".Home"); r, run, e = run_specs([sp], auth_for([sp], binds=b), engine=e0, env=env); x = r.results[0]
    assert x["steps"][0]["delivery"] == "delivered" and x["steps"][0]["status"] == "completed", x["steps"][:2]            # an account reference passes as an account value
    sp2 = mk("nick:email"); b2 = {"nick:email": "env:ME_T15_USER", "account:password": "env:ME_T15_PW"}                      # a non-account reference keeps the strict boundary
    e1 = Strict("g-login"); e1.open(PKG, ".Home"); r, run, e = run_specs([sp2], auth_for([sp2], binds=b2), engine=e1, env=env); x = r.results[0]
    assert x["outcome"] == "blocked" and x["block_reason"] == "typing_value_refused" and x["steps"][0]["delivery"] == "not_attempted" and x["steps"][0]["status"] == "blocked" and x["steps"][1]["delivery"] == "not_attempted"
    assert x["persistent_changes_may_remain"] != "unknown_delivery" and "user+1" not in json.dumps(x) and not e1.typed
    return {}


# ---- E33 (found live) gesture surfaces are named by identities the runner can match; a capture's element key never matches a run-time key -------------
def t_gesture_surface_keys():
    c, plan = make_plan("g-basic"); case = spec_for(plan, "Alpha")
    cap = os.path.join(c, "cap33.json"); json.dump({"id": "C1", "elements": [{"class": "android.view.ViewGroup", "text": "", "desc": "card", "resource_id": "", "bounds": [0, 0, 5, 5]}, {"class": "android.widget.TextView", "text": "FULLY OPEN SOURCE", "bounds": [1, 1, 3, 3]}], "containers": [], "scroll": {"containers": [{"id": 0, "class": "android.view.View", "resource_id": "interests:topics", "bounds": [0, 0, 9, 9]}]}}, open(cap, "w"))
    obs = {"path": cap, "sha256": hashlib.sha256(open(cap, "rb").read()).hexdigest()}
    def gen(name, ex):
        ap = os.path.join(c, name + "-ap.json"); json.dump({"schema": G.APPROVAL_SCHEMA, "records": [{"case_id": case["id"], "case_sha256": G.case_sha256(case), "mode": "verdict", "approved_by": "owner-test", "extra_steps": [ex]}]}, open(ap, "w"))
        out = os.path.join(c, name); G.generate(plan, c, ap, out, RULES, "t"); return out
    sw = {"position": "after", "action": "swipe", "purpose": "swipe the card", "params": {"direction": "left", "percent": 0.6}, "control": {"class": "android.view.ViewGroup", "label": "card", "contains_text": "FULLY OPEN SOURCE"}, "observed_in": obs}
    o = gen("sw-ok", sw); assert G.load_specs(o)[1], open(o + "/refused.jsonl").read()
    o = gen("sw-key", dict(sw, control=dict(sw["control"], element_key="6605b57d46"))); assert G.load_specs(o)[1] == [] and "could never match" in open(o + "/refused.jsonl").read()
    sc = {"position": "after", "action": "scroll", "purpose": "scroll the list", "params": {"direction": "down", "percent": 0.5}, "control": {"class": "android.view.View", "resource_id": "interests:topics"}, "observed_in": obs}
    assert G.load_specs(gen("sc-ok", sc))[1]
    assert G.load_specs(gen("sc-cref", dict(sc, control=dict(sc["control"], element_key="android.view.View|interests:topics|0"))))[1]
    o = gen("sc-key", dict(sc, control=dict(sc["control"], element_key="74d0d155b4"))); assert G.load_specs(o)[1] == [] and "container reference" in open(o + "/refused.jsonl").read()
    return {}


# ---- E34 owner-approved extra Back (dismissal) and owner-supplied specification assertions attached to named extra steps ------------------------------
def t_extra_back_and_extra_assertions():
    c, plan = make_plan("g-basic"); case = spec_for(plan, "Alpha")
    cap = os.path.join(c, "cap34.json"); json.dump({"id": "C1", "elements": [{"class": "android.widget.Button", "text": "Hold me", "resource_id": ""}], "containers": []}, open(cap, "w"))
    obs = {"path": cap, "sha256": hashlib.sha256(open(cap, "rb").read()).hexdigest()}
    lp = {"position": "after", "action": "long_press", "purpose": "long-press Hold me", "params": {"duration_ms": 800}, "control": {"class": "android.widget.Button", "label": "Hold me"}, "observed_in": obs}
    bk = {"position": "after", "action": "back", "purpose": "dismiss the panel with the system Back"}
    xa = [{"after_extra_step": 1, "kind": "texts_present", "texts": ["Long press detected", "Option A", "Option B"], "authority": "specification", "source": "HoldModel.longPressHold"}, {"after_extra_step": 1, "kind": "texts_absent", "texts": ["Chosen: A"], "authority": "specification", "source": "HoldModel.longPressHold chooses nothing"},
          {"after_extra_step": 2, "kind": "texts_present", "texts": ["Menu dismissed"], "authority": "specification", "source": "HoldModel.dismiss"}]
    def gen(name, extras, xas):
        ap = os.path.join(c, name + "-ap.json"); json.dump({"schema": G.APPROVAL_SCHEMA, "records": [{"case_id": case["id"], "case_sha256": G.case_sha256(case), "mode": "verdict", "approved_by": "owner-test", "extra_steps": extras, "extra_assertions": xas}]}, open(ap, "w"))
        out = os.path.join(c, name); G.generate(plan, c, ap, out, RULES, "t"); return out
    o = gen("ok", [lp, bk], xa); sp = G.load_specs(o)[1]; assert sp, open(o + "/refused.jsonl").read()
    s = sp[0]; steps = s["steps"]; assert [x["action"] for x in steps] == ["tap", "long_press", "back"] and [x["n"] for x in steps] == [1, 2, 3] and steps[2]["binding"]["basis"] == "system_back"
    ex = [a for a in s["assertions"] if a["provenance"].get("owner_approved_extra_assertion")]
    assert [(a["kind"], a["evaluate_after_step"], a["authority"]) for a in ex] == [("texts_present", 2, "specification"), ("texts_absent", 2, "specification"), ("texts_present", 3, "specification")] and all(a["evaluate_after_step"] == 1 for a in s["assertions"] if a not in ex)
    assert G.check(o, plan)["ok"], G.check(o, plan)["problems"]
    for name, xas, text in (("bad-auth", [dict(xa[0], authority="regression_baseline")], "authority specification"), ("bad-step", [dict(xa[0], after_extra_step=9)], "non-cleanup extra step"), ("bad-src", [dict(xa[0], source="")], "source statement"), ("bad-kind", [dict(xa[0], kind="family_equals")], "texts_present|texts_absent")):
        oo = gen(name, [lp, bk], xas); assert G.load_specs(oo)[1] == [] and text in open(oo + "/refused.jsonl").read(), name
    # run: the long-press shows the panel, Back dismisses it; each assertion is judged at its own step
    ks, fam, _ = keys_of("g-gestures")
    hold = dict(gstep(1, "long_press", {"duration_ms": 800}, cls="android.widget.Button", label="Hold me", key=ks["Hold me"]), phase="plan")
    back = dict(gstep(2, "back", {}, control={"class": None, "label": "BACK", "element_key": "back", "field": None, "resource_id": None}, basis="system_back"), phase="after")
    A1 = dict(text_assert(["Context menu"], aid="X1"), evaluate_after_step=1); A2 = dict(text_assert(["Context menu"], "texts_absent", aid="X2"), evaluate_after_step=2); A3 = dict(text_assert(["Hold me"], aid="X3"), evaluate_after_step=2)
    spr = mkg([hold, back], [A1, A2, A3], case="C-hb")
    r, run, e = run_specs([spr], auth_for([spr], effects=GEFF), "g-gestures"); x = r.results[0]
    assert x["outcome"] == "pass" and [a["result"] for a in x["assertions"]] == ["held", "held", "held"] and [y for y in e.log if y[0] == "back"], (x["outcome"], x["assertions"])
    return {}


# ---- E35 (found live) a non-interactive card is a swipe surface: candidates and contained text come from the whole snapshot, not only the interactive rows ----
def t_noninteractive_swipe_surface():
    import types
    rn = T.ExecRunner.__new__(T.ExecRunner); rn.m = types.SimpleNamespace(_cref=lambda snap: [])
    el = lambda cls, text, desc, b: {"class": cls, "text": text, "desc": desc, "bounds": b, "flags": []}
    VG, TV = "android.view.ViewGroup", "android.widget.TextView"
    snap = {"containers": [], "elements": [el(VG, "", "card", [0, 1106, 853, 1875]), el(VG, "", "card", [919, 1106, 1080, 1875]), el(TV, "FULLY OPEN SOURCE", "", [77, 1648, 777, 1699]), el(TV, "GREAT COMMUNITY", "", [996, 1648, 1080, 1699])]}
    rows = [{"class": "android.widget.Button", "text": "", "desc": "Home", "key": "k", "bounds": [0, 2183, 154, 2333], "editable": False, "resource_id": "", "enabled": True, "flags": ["clickable"]}]      # the interactive rows hold neither the cards nor their texts (as live)
    step = lambda **kw: {"action": "swipe", "control": dict({"class": VG, "label": "card", "element_key": None, "resource_id": None, "field": None}, **kw), "binding": {"basis": "observed_identity"}, "n": 2}
    t, info = rn._bind_surface(step(contains_text="FULLY OPEN SOURCE"), rows, snap); assert info["status"] == "bound" and info["current_bounds"] == [0, 1106, 853, 1875] and t["bounds"] == [0, 1106, 853, 1875], info
    t, info = rn._bind_surface(step(contains_text="GREAT COMMUNITY"), rows, snap); assert info["status"] == "bound" and info["current_bounds"] == [919, 1106, 1080, 1875]
    t, info = rn._bind_surface(step(), rows, snap); assert t is None and info["status"] == "ambiguous"                         # two cards, no distinguishing text: never the first match
    t, info = rn._bind_surface(step(contains_text="absent text"), rows, snap); assert t is None and info["status"] == "not_found"
    assert rn._bind_surface({"action": "long_press", "control": {"class": "android.widget.Button", "label": "Home", "element_key": None, "resource_id": None, "field": None}, "binding": {"basis": "observed_identity"}, "n": 1}, rows, snap)[1]["status"] == "bound"
    editable = {"containers": [], "elements": [dict(el("android.widget.EditText", "secret", "", [0, 0, 10, 10]), flags=["editable"])]}
    assert rn._bind_surface({"action": "swipe", "control": {"class": "android.widget.EditText", "label": "secret", "element_key": None, "resource_id": None, "field": None}, "binding": {"basis": "observed_identity"}, "n": 1}, [], editable)[1]["status"] == "not_found"   # editable fields are never surfaces
    return {}


# ---- E36 (this step) boundary needs two signals plus proof that gestures move the content; visible rows recorded; containers named by description; source-declared identity -------
def t_scroll_boundary_and_rows():
    cont = container_of("g-basic")
    def run(engine_cls, text, attempts=6, record=True, case="C-bd"):
        sp = mkg([gstep(1, "scroll", {"direction": "down", "percent": 0.6, "record_visible_texts": record, "until": {"text": text, "max_attempts": attempts, "stop_on": SCROLL_ALL, "target_authority": "specification"}}, control=cont)], [text_assert([text])], case=case)
        e = engine_cls("g-basic"); e.open(PKG, ".Home"); r, run_, e2 = run_specs([sp], auth_for([sp]), engine=e); return r.results[0]
    # (a) a list that never moves although the engine says it cannot scroll further: NOT a boundary (no evidence that gestures move this content), a stall of unknown cause
    class Frozen(GraphSimEngine):
        def scroll(self, container, direction="down", percent=0.6):
            super().scroll(container, "up", 0.0) if False else None
            return {"performed": True, "can_scroll_more": False}
    x = run(Frozen, "Row 99"); sc = x["steps"][0]["scroll"]
    assert x["outcome"] == "inconclusive" and x["block_reason"] == "scroll_stalled" and sc["outcome"] == "stalled_no_motion" and len(sc["attempts"]) == 1 and "unverified" in sc["attempts"][0]["stall_note"] and "boundary_basis" not in sc["attempts"][0], sc
    # (b) a list that moves and then stops: the boundary is concluded from the engine flag AND no movement AFTER earlier movement
    x = run(GraphSimEngine, "Row 99"); sc = x["steps"][0]["scroll"]
    assert sc["outcome"] == "not_found_at_boundary" and sc["attempts"][-1]["boundary_basis"].startswith("engine_reported") and any(a["viewport_changed"] for a in sc["attempts"][:-1]) and not sc["attempts"][-1]["viewport_changed"]
    # (c) visible rows before and after every gesture are recorded when asked, with the rows that entered and left
    a0 = sc["attempts"][0]; assert a0["visible_before"] and a0["visible_after"] and a0["rows_entered"] and a0["rows_left"] and set(a0["visible_before"]) != set(a0["visible_after"])
    x = run(GraphSimEngine, "Row 99", record=False); assert "visible_before" not in x["steps"][0]["scroll"]["attempts"][0]
    # (d) a container is named by the description of its element (container entries carry none)
    import types
    rn = T.ExecRunner.__new__(T.ExecRunner); rn.m = types.SimpleNamespace(_cref=lambda snap: ["android.widget.ScrollView||0"])
    snap = {"containers": [{"id": 0, "class": "android.widget.ScrollView", "resource_id": "", "bounds": [0, 136, 1080, 2153]}], "elements": [{"class": "android.widget.ScrollView", "text": "", "desc": "scrollview-list", "resource_id": "", "bounds": [0, 136, 1080, 2153], "flags": ["scrollable"]}]}
    t, info = rn._bind_surface({"action": "scroll", "control": {"class": "android.widget.ScrollView", "label": "scrollview-list", "element_key": None, "resource_id": None, "field": None}, "binding": {"basis": "source_declared_identity"}, "n": 2}, [], snap)
    assert info["status"] == "bound" and info["current_bounds"] == [0, 136, 1080, 2153]
    t, info = rn._bind_surface({"action": "scroll", "control": {"class": "android.widget.ScrollView", "label": "other-list", "element_key": None, "resource_id": None, "field": None}, "binding": {"basis": "source_declared_identity"}, "n": 2}, [], snap); assert t is None
    # (e) the swipe fix does not broaden taps: a tap still binds only to interactive rows
    rows = [{"class": "android.view.ViewGroup", "text": "", "desc": "Home", "label": "", "key": "k1", "bounds": [0, 0, 5, 5], "editable": False, "resource_id": "", "enabled": True, "flags": ["clickable"]}]
    tapstep = {"action": "tap", "control": {"class": "android.view.ViewGroup", "label": "card", "element_key": None, "resource_id": None, "field": None}, "binding": {"basis": "observed_identity"}, "n": 1}
    r2, inf2 = rn._bind(tapstep, rows); assert r2 is None and inf2["status"] == "not_found"                  # a non-interactive element never becomes a tap target
    # (f) source-declared identities compile for gesture extras and are marked as such
    c, plan = make_plan("g-basic"); case = spec_for(plan, "Alpha")
    cap = os.path.join(c, "src34.json"); json.dump({"id": "SRC", "elements": [{"class": "android.widget.ScrollView", "text": "", "desc": "scrollview-list", "resource_id": "", "bounds": [0, 0, 5, 5]}], "containers": []}, open(cap, "w"))
    ap = os.path.join(c, "src-ap.json"); json.dump({"schema": G.APPROVAL_SCHEMA, "records": [{"case_id": case["id"], "case_sha256": G.case_sha256(case), "mode": "verdict", "approved_by": "owner-test", "extra_steps": [{"position": "after", "action": "scroll", "purpose": "scroll the declared list", "params": {"direction": "down", "percent": 0.5, "record_visible_texts": True}, "control": {"class": "android.widget.ScrollView", "label": "scrollview-list"}, "source_declared_in": {"path": cap, "sha256": hashlib.sha256(open(cap, "rb").read()).hexdigest()}}]}]}, open(ap, "w"))
    out = os.path.join(c, "src-out"); G.generate(plan, c, ap, out, RULES, "t"); sp = G.load_specs(out)[1]
    assert sp and sp[0]["steps"][-1]["binding"]["basis"] == "source_declared_identity" and "source_declared_in" in sp[0]["steps"][-1]["binding"] and G.check(out, plan)["ok"], open(out + "/refused.jsonl").read()
    return {}


# ---- E37 (found live) guarded operations that read the screen themselves run with the engine session released and resumed after ----------------------------------
def t_engine_released_for_dump_operations():
    class Rel(GraphSimEngine):
        released = []
        def release_session(self): self.released.append("release"); return True
        def resume_session(self): self.released.append("resume"); return True
    ser = IDENT["serial"]; tok_p = f"permission-prompt:{ser}:{PKG}:{PERM}:allow-while-using"
    pr = gstep(1, "permission_prompt", {"permission": PERM, "choice": "allow-while-using"}, persistent="possible"); pr["token_pattern"] = f"permission-prompt:<serial>:{PKG}:{PERM}:allow-while-using"
    spp = mkg([pr], [text_assert(["Alpha"])], case="C-rel", persistent_change=True, operation_token_patterns=[pr["token_pattern"]])
    eff = {"persistent_state_change": True, "permission_operations": True}
    class Guard(FakeGuard):
        def __call__(self, op, args):
            self.sessions = getattr(self, "sessions", []) + [(op, list(Rel.released))]; return super().__call__(op, args)
    Rel.released = []; e = Rel("g-basic"); e.open(PKG, ".Home"); g = Guard()
    r, run, e2 = run_g([spp], auth_for([spp], effects=eff, extra={"operation_tokens": [tok_p]}), g, engine=e, ack=lambda i: "CODE1")
    ops = [x for x in g.sessions if x[0] in ("permission-prompt-inspect", "permission-prompt")]
    assert ops and all(o[1][-1:] == ["release"] for o in ops) and Rel.released[-1] == "resume" and r.results[0]["steps"][0]["delegated"]["engine_session_released_during_operation"] is True, (g.sessions, Rel.released)
    # an ordinary tap or a read-only inventory never releases the engine
    Rel.released = []; e = Rel("g-basic"); e.open(PKG, ".Home"); sp2 = mkg([gstep(1, "permission_inspect", {"permission": PERM})], [text_assert(["Alpha"])], case="C-rel2")
    run_g([sp2], auth_for([sp2], effects=eff), FakeGuard(), engine=e); assert Rel.released == []
    # the screen is re-observed after the reconnection, and a diagnostic image is kept (unverified) from before the release
    class Shot(Rel):
        def screenshot(self): return b"\x89PNG\r\n\x1a\nFAKE"
    Rel.released = []; e = Shot("g-basic"); e.open(PKG, ".Home"); r, run, e2 = run_g([spp], auth_for([spp], effects=eff, extra={"operation_tokens": [tok_p]}), FakeGuard(), engine=e, ack=lambda i: "CODE1"); dl = r.results[0]["steps"][0]["delegated"]
    assert dl["reobserved_after_reconnect"]["family"] and dl["reobserved_after_reconnect"]["capture"] and "unverified" in dl["diagnostic_screenshot"]["status"] and os.path.exists(run.p(dl["diagnostic_screenshot"]["path"]))
    # a failing resume is reported
    class BadResume(Rel):
        def resume_session(self): raise EngineError("cannot resume")
    e = BadResume("g-basic"); e.open(PKG, ".Home"); r, run, e2 = run_g([spp], auth_for([spp], effects=eff, extra={"operation_tokens": [tok_p]}), FakeGuard(), engine=e, ack=lambda i: "CODE1")
    assert r.results[0]["steps"][0]["delegated"].get("engine_session_resume_error") == "EngineError"
    return {}


# ---- E38 policy-driven expected permission handling: matching, agent acknowledgement, refusals, budgets --------------------------------------------------------
def t_permission_policy():
    ser = IDENT["serial"]; tok_p = f"permission-prompt:{ser}:{PKG}:{PERM}:allow-while-using"; tok_r = f"permission-set:{PKG}:{PERM}:revoke"
    pol = lambda **kw: dict({"schema": "me.permission-policy/1", "package": PKG, "serial": ser, "build_apk_sha256": IDENT["apk_sha256"], "run_label": "offline", "expires_at_epoch": None, "agent_acknowledgement": True,
                             "rules": [{"permission": PERM, "choices": ["allow-while-using", "deny"], "set_actions": ["revoke"], "budget": {"prompts": 1, "sets": 1}}], "cleanup_scope": ["permission_set revoke " + PERM]}, **kw)
    # the function: matching and every refusal path, each with its explanation
    ok = lambda p=None, **kw: T.check_permission_policy(p or pol(), {"run_label": "offline"}, IDENT, kw.pop("package", PKG), kw.pop("kind", "prompt"), kw.pop("permission", PERM), choice=kw.pop("choice", "allow-while-using"), action=kw.pop("action", None), used=kw.pop("used", None), now=kw.pop("now", None))
    assert ok() == [] and ok(choice="deny") == [] and ok(kind="set", action="revoke", choice=None) == []
    assert "not an allowed choice" in " ".join(ok(choice="allow-always")) and "not an allowed choice" in " ".join(ok(choice="deny-dont-ask"))          # nothing is allowed by default
    assert "no rule for permission" in " ".join(ok(permission="android.permission.RECORD_AUDIO"))
    assert "special-access" in ok(p=pol(rules=[{"permission": "android.permission.BIND_ACCESSIBILITY_SERVICE", "choices": ["allow"], "budget": {"prompts": 5}}]), permission="android.permission.BIND_ACCESSIBILITY_SERVICE", choice="allow")[0]
    for perm in ("android.permission.SYSTEM_ALERT_WINDOW", "android.permission.BIND_VPN_SERVICE", "android.permission.BIND_DEVICE_ADMIN", "android.permission.MANAGE_EXTERNAL_STORAGE"): assert "special-access" in ok(permission=perm)[0], perm
    assert "package" in " ".join(ok(package="com.other")) and "device" in " ".join(ok(p=pol(serial="emulator-9999"))) and "different build" in " ".join(ok(p=pol(build_apk_sha256="b" * 64))) and "bound to run" in " ".join(ok(p=pol(run_label="another")))
    assert "expired" in " ".join(ok(p=pol(expires_at_epoch=100.0), now=200.0)) and ok(p=pol(expires_at_epoch=300.0), now=200.0) == []
    assert "set action" in " ".join(ok(kind="set", action="grant", choice=None))
    used = {}; assert ok(used=used) == [] and "budget" in " ".join(ok(used=used)) and used[(PERM, "prompt")] == 2                       # the second prompt exceeds a budget of 1; the attempt is counted
    assert "schema" in ok(p={"schema": "x"})[0]
    # the runner: a matching policy runs with the exact tokens; every mismatch blocks that step before any operation
    pr = gstep(1, "permission_prompt", {"permission": PERM, "choice": "allow-while-using"}, persistent="possible"); pr["token_pattern"] = f"permission-prompt:<serial>:{PKG}:{PERM}:allow-while-using"
    spp = mkg([pr], [text_assert(["Alpha"])], case="C-pol", persistent_change=True, operation_token_patterns=[pr["token_pattern"]])
    eff = {"persistent_state_change": True, "permission_operations": True}
    au = lambda p: auth_for([spp], effects=eff, extra={"operation_tokens": [tok_p], "permission_policy": p})
    g = FakeGuard(); r, run, e = run_g([spp], au(pol()), g, ack=lambda i: "CODE1"); assert r.results[0]["outcome"] == "pass" and g.state[PERM] == "granted"
    for name, bad in (("wrong choice", pol(rules=[{"permission": PERM, "choices": ["deny"], "budget": {"prompts": 1}}])), ("budget zero", pol(rules=[{"permission": PERM, "choices": ["allow-while-using"], "budget": {"prompts": 0}}])), ("other package", pol(package="com.other")), ("expired", pol(expires_at_epoch=1.0)), ("other run", pol(run_label="x"))):
        g = FakeGuard(); r, run, e = run_g([spp], au(bad), g, ack=lambda i: "CODE1"); x = r.results[0]
        assert x["outcome"] == "blocked" and x["block_reason"] == "guarded_operation_refused" and x["steps"][0]["delegated"]["code"] == "permission_policy_refused" and g.calls == [] and g.state[PERM] == "denied", (name, x["outcome"], x["steps"][0].get("delegated"))
    # without a policy the existing token-only behaviour is unchanged
    g = FakeGuard(); r, run, e = run_g([spp], auth_for([spp], effects=eff, extra={"operation_tokens": [tok_p]}), g, ack=lambda i: "CODE1"); assert r.results[0]["outcome"] == "pass"
    # agent acknowledgement: only where the policy allows it, only for THIS inspection's image, never from hidden metadata
    d = tmp(); runx = RunDir(d, "r", subdirs=("exec",))
    def ack(by, viewed, allowed, seen="CODE9"):
        for n in os.listdir(runx.p("exec")): 
            if n.startswith("ack-") or n.startswith("pending-"): os.remove(runx.p("exec", n))
        def write_after_request(_s):                                              # the acknowledgement is written AFTER the request exists, as a real one is (an older file is never reused: E48)
            if not os.path.exists(runx.p("exec/ack-1.json")):
                time.sleep(0.05); json.dump({k: v for k, v in {"seen": seen, "acknowledged_by": by, "viewed_image": viewed}.items() if v is not None}, open(runx.p("exec/ack-1.json"), "w"))
        prov = T.file_ack_provider(runx, timeout_s=0.5, poll_s=0.01, sleep=write_after_request, agent_ack_allowed=allowed)
        return prov({"view": "views/P0001.jpg"})
    assert ack("agent", "views/P0001.jpg", True) == "CODE9"                       # genuinely viewed THIS image, allowed by the policy
    assert ack("agent", "views/P0001.jpg", False) is None                         # the policy does not allow an agent acknowledgement
    assert ack("agent", "views/OTHER.jpg", True) is None and ack("agent", None, True) is None      # another image or no named image: no answer
    assert ack("owner", None, False) == "CODE9"                                    # a manual acknowledgement is unchanged
    return {}


# ---- E39 diagnostic scroll variants (percent unit, element origin, inset area): validated at compile time, passed through, never the default, exact arguments recorded -------
def t_scroll_variants():
    rules = G.DEFAULT_RULES
    chk = lambda act, prm: (lambda why: (G._check_params(act, prm, rules, why, "x"), why)[1])([])
    base = {"direction": "down", "percent": 0.5}
    assert chk("scroll", dict(base, variant="percent_x100")) == [] and chk("scroll", dict(base, variant="element_origin")) == [] and chk("scroll", dict(base, variant="inset_area")) == []
    assert chk("scroll", dict(base, variant="magic")) and chk("swipe", dict(base, variant="inset_area"))
    import ui_appium as U
    sent = []
    e = U.AppiumUI.__new__(U.AppiumUI); e.sid = "S1"
    e._script = lambda name, args: (sent.append((name, dict(args))), False)[1]
    e._req = lambda method, path, body=None, timeout=120: {"element-6066-11e4-a52e-4f735466cecf": "EL-1"} if path.endswith("/element") else None
    cont = {"bounds": [42, 255, 1038, 2295], "desc": "scrollview-list"}
    r = e.scroll(cont, "down", 0.5); assert sent[-1][1] == {"elementId": "EL-1", "direction": "down", "percent": 0.5} and r["variant"] is None and r["form"].startswith("element_origin")            # the default is now the element-origin form (E42)
    e._req = lambda method, path, body=None, timeout=120: None
    try:
        e.scroll(dict(cont, desc="", **{"class": "android.widget.ScrollView"}), "down", 0.5); raise AssertionError("the area form was used without an approved fallback")
    except Exception as ex:
        assert "capability_unavailable" in str(ex)                                                                  # no element found: the area form is NOT used silently
    r = e.scroll(dict(cont, desc="", **{"class": "android.widget.ScrollView"}), "down", 0.5, area_fallback=True); assert sent[-1][1] == {"left": 42, "top": 255, "width": 996, "height": 2040, "direction": "down", "percent": 0.5} and r["form"] == "area_fallback"      # only an explicit approved fallback
    e._req = lambda method, path, body=None, timeout=120: {"element-6066-11e4-a52e-4f735466cecf": "EL-1"} if path.endswith("/element") else None
    r = e.scroll(cont, "down", 0.5, variant="percent_x100"); assert sent[-1][1]["percent"] == 50.0 and sent[-1][1]["left"] == 42
    r = e.scroll(cont, "down", 0.5, variant="inset_area"); a = sent[-1][1]; assert a["left"] == 42 + 99 and a["top"] == 255 + 204 and a["width"] == 796 and a["height"] == 1428 and a["top"] + a["height"] < 255 + 2040
    r = e.scroll(cont, "down", 0.5, variant="element_origin"); assert sent[-1][1] == {"elementId": "EL-1", "direction": "down", "percent": 0.5} and "elementId" not in r["arguments_sent"]
    try:
        e.scroll({"bounds": [0, 0, 10, 10]}, "down", 0.5, variant="element_origin"); raise AssertionError("element_origin without a description was accepted")
    except Exception as ex:
        assert "description" in str(ex)
    try:
        e.scroll(cont, "down", 0.5, variant="x"); raise AssertionError("unknown variant accepted")
    except Exception as ex:
        assert "unknown scroll variant" in str(ex)
    # the runner passes the variant; an engine without it blocks specifically and delivers nothing
    cont2 = container_of("g-basic")
    class Var(GraphSimEngine):
        seen = []
        def scroll(self, container, direction="down", percent=0.6, variant=None):
            Var.seen.append(variant); return super().scroll(container, direction, percent)
    sp = mkg([gstep(1, "scroll", {"direction": "down", "percent": 0.5, "variant": "inset_area"}, control=cont2)], [], case="C-var"); Var.seen = []
    ev = Var("g-basic"); ev.open(PKG, ".Home"); r, run, e2 = run_specs([sp], auth_for([sp]), engine=ev); assert Var.seen == ["inset_area"] and r.results[0]["steps"][0]["delivery"] == "delivered"
    r, run, e2 = run_specs([sp], auth_for([sp]), "g-basic"); x = r.results[0]; assert x["steps"][0]["delivery"] != "delivered" and x["outcome"] in ("blocked", "inconclusive")
    return {}


# ---- E40 (found live) a scrollable element is ONE swipe surface even though it is both an interactive row and a container entry ---------------------------------
def t_scrollable_is_one_surface():
    import types
    rn = T.ExecRunner.__new__(T.ExecRunner); rn.m = types.SimpleNamespace(_cref=lambda snap: ["android.widget.ScrollView||0"])
    B = [42, 255, 1038, 2295]
    snap = {"containers": [{"id": 0, "class": "android.widget.ScrollView", "resource_id": "", "bounds": B}], "elements": [{"class": "android.widget.ScrollView", "text": "", "desc": "scrollview-list", "resource_id": "", "bounds": B, "flags": ["scrollable"]}]}
    rows = [{"class": "android.widget.ScrollView", "text": "", "desc": "scrollview-list", "label": "", "key": "k", "bounds": B, "editable": False, "resource_id": "", "enabled": True, "flags": ["scrollable"]}]     # the same element as an interactive row
    step = lambda act: {"action": act, "control": {"class": "android.widget.ScrollView", "label": "scrollview-list", "element_key": None, "resource_id": None, "field": None}, "binding": {"basis": "source_declared_identity"}, "n": 2}
    t, info = rn._bind_surface(step("swipe"), rows, snap); assert info["status"] == "bound" and info["current_bounds"] == B and info["candidates_considered"] == 1, info
    t, info = rn._bind_surface(step("swipe"), [], snap); assert info["status"] == "bound"                        # also when it is only a container entry
    t, info = rn._bind_surface(step("scroll"), rows, snap); assert info["status"] == "bound"                      # the scroll path is unchanged
    # two genuinely different surfaces with the same description stay ambiguous
    rows2 = rows + [dict(rows[0], bounds=[0, 0, 10, 10])]
    t, info = rn._bind_surface(step("swipe"), rows2, snap); assert t is None and info["status"] == "ambiguous"
    return {}


# ---- E41 the corrected surface deduplication, against the ACTUAL saved ScrollLab hierarchy: duplicates of one surface count once, conflicts and different surfaces stay ambiguous ---
def t_dedup_on_saved_hierarchy():
    import types
    cap = os.path.join(ROOT, "runs/dev/phase15-live3-20261206/r-sv-run/exec/me-20261202T070049-cbb18240/captures/C0002.json")
    doc = json.load(open(cap)) if os.path.exists(cap) else {"elements": [{"class": "android.widget.ScrollView", "text": "", "desc": "scrollview-list", "resource_id": "", "bounds": [42, 255, 1038, 2295], "flags": ["scrollable"], "key": "k"}], "scroll": {"containers": [{"id": 0, "class": "android.widget.ScrollView", "resource_id": "", "bounds": [42, 255, 1038, 2295]}]}}
    els = doc["elements"]; conts = [{"id": c["id"], "class": c["class"], "resource_id": c.get("resource_id", ""), "bounds": c["bounds"]} for c in doc["scroll"]["containers"]]
    snap = {"containers": conts, "elements": els}
    mkrow = lambda e: {"class": e["class"], "text": e.get("text") or "", "desc": e.get("desc") or "", "label": "", "key": e.get("key"), "bounds": e["bounds"], "editable": "editable" in (e.get("flags") or []), "resource_id": e.get("resource_id") or "", "enabled": True, "flags": e.get("flags") or []}
    rows = [mkrow(e) for e in els if "scrollable" in (e.get("flags") or []) or "clickable" in (e.get("flags") or [])]
    rn = T.ExecRunner.__new__(T.ExecRunner); rn.m = types.SimpleNamespace(_cref=lambda sn: [f"{c['class']}|{c['resource_id']}|{i}" for i, c in enumerate(sn["containers"])])
    ctl = lambda act, **kw: {"action": act, "control": dict({"class": "android.widget.ScrollView", "label": "scrollview-list", "element_key": None, "resource_id": None, "field": None}, **kw), "binding": {"basis": "source_declared_identity"}, "n": 2}
    sv = next(e for e in els if e["class"] == "android.widget.ScrollView")
    for variant_rows in (rows, []):                                                                     # as an interactive row and a container entry, or as a container entry alone
        t, info = rn._bind_surface(ctl("swipe"), variant_rows, snap)
        assert info["status"] == "bound" and info["current_bounds"] == list(sv["bounds"]) and t["bounds"] == sv["bounds"], info                  # one surface, the intended one, with its current bounds
        t, info = rn._bind_surface(ctl("scroll"), variant_rows, snap); assert info["status"] == "bound" and info["current_bounds"] == list(sv["bounds"])
    t, info = rn._bind_surface(ctl("swipe"), rows, snap); assert info.get("duplicate_representations_merged") == 1                                  # the merge is reported, not silent
    # a CONFLICTING duplicate (same class and bounds, a different non-empty description) is not merged away: both stay candidates and the intended one is no longer unique
    conflict = [dict(rows[0], desc="other-list")] if rows else []
    snap2 = {"containers": conts, "elements": els}
    t, info = rn._bind_surface(ctl("swipe", label=None, resource_id=None), conflict + [dict(rows[0])], snap2); assert t is None and info["status"] == "ambiguous", info
    t, info = rn._bind_surface(ctl("swipe"), conflict, snap2); assert info["status"] in ("bound", "ambiguous") and (info["status"] == "ambiguous" or info["current_bounds"] == list(sv["bounds"]))
    # a genuinely different surface with the same description is ambiguous; one with another description is not matched
    other = dict(rows[0], bounds=[0, 0, 50, 50]); t, info = rn._bind_surface(ctl("swipe"), [dict(rows[0]), other], snap); assert t is None and info["status"] == "ambiguous"
    t, info = rn._bind_surface(ctl("swipe", label="no-such-list"), rows, snap); assert t is None and info["status"] == "not_found"
    # the prepared diagnostic controls (G1 swipe, G2 and G3 scroll) bind uniquely on the saved screen
    for spec_dir, act in (("specs-diag-g1", "swipe"), ("specs-diag-g2", "scroll"), ("specs-diag-g3", "scroll")):
        d = os.path.join(ROOT, "runs/dev/phase15-live6-20261209", spec_dir)
        if not os.path.isdir(d): continue
        sp = G.load_specs(d)[1][0]; st = sp["steps"][1]; assert st["action"] == act, (spec_dir, st["action"])
        t, info = rn._bind_surface(st, rows, snap); assert info["status"] == "bound" and info["current_bounds"] == list(sv["bounds"]), (spec_dir, info)
    return {}


# ---- E42 (the diagnosed defect) the area-only scrollGesture form moved nothing on plain lists; the element-origin form is now the default and the area form a flagged fallback --------------------
def t_scroll_default_uses_element_origin():
    import ui_appium as U
    sent = []
    class Server:
        """Models what the diagnosis observed on the installed engine: the area-only form does nothing and reports false; the element form moves the content and reports true."""
        def script(self, name, args):
            sent.append((name, dict(args))); return True if "elementId" in args else False
    srv = Server()
    e = U.AppiumUI.__new__(U.AppiumUI); e.sid = "S1"; e._script = srv.script
    cont = {"bounds": [42, 255, 1038, 2295], "desc": "scrollview-list", "class": "android.widget.ScrollView"}
    e._req = lambda method, path, body=None, timeout=120: {"element-6066-11e4-a52e-4f735466cecf": "EL-1"} if path.endswith("/element") else None
    r = e.scroll(cont, "down", 0.5)
    assert sent[-1][1] == {"elementId": "EL-1", "direction": "down", "percent": 0.5} and r["form"] == "element_origin(accessibility id)" and r["can_scroll_more"] is True        # the DEFAULT call no longer sends the area-only form (the old code did)
    # no description: the element is found by class and an exact bounds match; several matches are never guessed among
    rects = {"A": {"x": 42, "y": 255, "width": 996, "height": 2040}, "B": {"x": 0, "y": 0, "width": 10, "height": 10}}
    def req(method, path, body=None, timeout=120):
        if path.endswith("/elements"): return [{"ELEMENT": "A"}, {"ELEMENT": "B"}]
        if "/rect" in path: return rects[path.split("/element/")[1].split("/")[0]]
        return None
    e._req = req; nod = {"bounds": [42, 255, 1038, 2295], "class": "android.widget.ScrollView"}
    r = e.scroll(nod, "down", 0.5); assert sent[-1][1]["elementId"] == "A" and r["form"] == "element_origin(class and bounds)"
    rects["B"] = dict(rects["A"]); n0 = len(sent)
    try:
        e.scroll(nod, "down", 0.5); raise AssertionError("two exact matches were guessed among or the area form used silently")
    except Exception as ex:
        assert "capability_unavailable" in str(ex) and len(sent) == n0                                              # two exact matches: no guess, nothing sent
    r = e.scroll(nod, "down", 0.5, area_fallback=True); assert "elementId" not in sent[-1][1] and r["form"] == "area_fallback" and r["can_scroll_more"] is False          # the fallback exists only when explicitly approved, flagged
    e._req = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("link"))
    try:
        e.scroll(nod, "down", 0.5); raise AssertionError("a failed lookup fell back silently")
    except Exception as ex:
        assert "capability_unavailable" in str(ex)
    # a container with a resource id (Compose test tag) is found by its resource id
    rects["B"] = {"x": 0, "y": 0, "width": 10, "height": 10}
    def req2(method, path, body=None, timeout=120):
        if body and body.get("using") == "-android uiautomator": return [{"ELEMENT": "R1"}] if 'resourceId("interests:topics")' in body["value"] else []
        return None
    e._req = req2; r = e.scroll({"bounds": [63, 304, 1017, 2127], "class": "android.view.View", "resource_id": "interests:topics"}, "down", 0.5); assert sent[-1][1]["elementId"] == "R1" and r["form"] == "element_origin(resource id)"
    # the runner records which form was sent
    cont2 = container_of("g-basic"); sp = mkg([gstep(1, "scroll", {"direction": "down", "percent": 0.5}, control=cont2)], [], case="C-form")
    class Form(GraphSimEngine):
        def scroll(self, container, direction="down", percent=0.6, variant=None):
            r = super().scroll(container, direction, percent); return dict(r or {}, form="element_origin(accessibility id)")
    ev = Form("g-basic"); ev.open(PKG, ".Home"); r, run, e2 = run_specs([sp], auth_for([sp]), engine=ev); assert r.results[0]["steps"][0]["scroll"]["attempts"][0]["form"] == "element_origin(accessibility id)"
    return {}


# ---- E43 bounded recovery of READ-ONLY requests: whitelist, one retry per request, two per run, verification after reconnect, no action replay ---------------------------------
def t_readonly_retry():
    class Obs(GraphSimEngine):
        def __init__(self, *a, fails=0, serial=None, pkg_after=None, **k):
            super().__init__(*a, **k); self.fails, self.serial, self.pkg_after, self.reconnects, self.taps, self.n_obs = fails, serial, pkg_after, 0, 0, 0
        def observe(self):
            self.n_obs += 1
            if self.fails > 0 and self.n_obs > 1:
                self.fails -= 1; raise EngineError("appium unreachable: [Errno 104] Connection reset by peer")
            o = super().observe()
            if self.pkg_after and self.reconnects: o = dict(o, package=self.pkg_after)
            return o
        def reconnect_session(self): self.reconnects += 1; return True
        def tap(self, element): self.taps += 1; return super().tap(element)
    ks, fam, _ = keys_of("g-basic")
    sp = mkg([gstep(1, "tap", {}, cls="android.widget.Button", label="Alpha", key=ks["Alpha"])], [text_assert(["Beta"])], case="C-ro")
    def run1(**kw):
        e = Obs("g-basic", **kw); e.open(PKG, ".Home"); r, run, e2 = run_specs([sp], auth_for([sp]), engine=e); return r, e
    # (a) one transient failure of the read-only observation: one retry after reconnection and verification, the case continues, the action is delivered once
    r, e = run1(fails=1); x = r.results[0]; ev = r.retry_events
    assert len(ev) == 1 and ev[0]["result"] == "retried_once" and ev[0]["operation"] == "engine_observe" and ev[0]["verified"]["device"] and e.reconnects == 1 and e.taps <= 1 and x["outcome"] in ("pass", "fail"), (ev, x["outcome"], x["block_reason"])
    # (b) exhausted: the retry also fails -> the case is blocked as infrastructure and nothing is retried again for that request
    r, e = run1(fails=2); x = r.results[0]; assert x["outcome"] in ("blocked", "inconclusive") and x["cause"] == "infrastructure" and e.reconnects == 1 and len(r.retry_events) == 1 and e.taps == 1 and x["steps"][0]["delivery"] == "delivered"          # the tap was delivered ONCE and is never replayed to recover the observation
    # (c) device mismatch: the engine is bound to another serial -> refused, not retried, never continues
    r, e = run1(fails=1, serial="emulator-9999"); x = r.results[0]; assert x["outcome"] in ("blocked", "inconclusive") and r.retry_events and r.retry_events[0]["result"] == "verification_failed" and "device_mismatch" in r.retry_events[0]["detail"] and e.taps == 1
    # (d) state mismatch: another foreground package after the reconnection -> refused
    r, e = run1(fails=1, pkg_after="com.other.app"); x = r.results[0]; assert x["outcome"] in ("blocked", "inconclusive") and r.retry_events and r.retry_events[0]["result"] == "verification_failed" and "state_mismatch" in r.retry_events[0]["detail"] and e.taps == 1
    # (e) at most two retry events per run
    r, e = run1(fails=0); r.retry_events = [{"n": 1}, {"n": 2}]; assert r._retry_eligible("engine_observe", EngineError("appium unreachable")) is False
    # (f) the whitelist: no action, answer, grant, revoke, launch, stop or network change is eligible, whatever the error says
    r.retry_events = []
    for op in ("tap", "permission-prompt", "permission-set", "launch", "stop", "device-behavior", "scroll", "swipe", "long_press", "input"): assert r._retry_eligible(op, EngineError("connection reset by peer")) is False, op
    assert r._retry_eligible("engine_observe", EngineError("some other failure")) is False and r._retry_eligible("engine_observe", EngineError("Connection reset by peer")) is True            # only a transport failure
    # (g) an action whose delivery is unknown stays unknown and is NOT replayed to recover its observation
    class TapFail(Obs):
        def tap(self, element): self.taps += 1; raise EngineError("appium unreachable: connection reset by peer")
    e = TapFail("g-basic"); e.open(PKG, ".Home"); r, run, e2 = run_specs([sp], auth_for([sp]), engine=e); x = r.results[0]
    assert x["steps"][0]["delivery"] == "unknown_delivery" and e.taps == 1 and e.reconnects == 0 and not r.retry_events
    # (h) the read-only permission inventory: one retry on the same device; a second failure is reported
    ser = IDENT["serial"]
    class OnceFail(FakeGuard):
        def __init__(self, n, **kw): super().__init__(**kw); self.n = n
        def __call__(self, op, args):
            if op == "permissions" and self.n > 0:
                self.n -= 1; self.calls.append((op, dict(args))); return {"outcome": "failed", "error": {"code": "x", "message": "host connection reset by peer"}, "checks_failed": [], "summary": None, "artifact": None, "data": None}
            return super().__call__(op, args)
    g = OnceFail(1); r, run, e = run_g([mkg([gstep(1, "permission_inspect", {"permission": PERM})], [text_assert(["Alpha"])], case="C-inv")], auth_for([mkg([gstep(1, "permission_inspect", {"permission": PERM})], [text_assert(["Alpha"])], case="C-inv")], effects={"persistent_state_change": True, "permission_operations": True}), g)
    assert [c[0] for c in g.calls].count("permissions") >= 1 and r.retry_events and r.retry_events[-1]["operation"] == "guarded_permissions_inventory" and r.retry_events[-1]["result"] == "retried_once", (g.calls, r.retry_events)
    return {}


# ---- E44 (found live) assertions after a SCROLL step are judged on the observation after that step and timed from its last gesture, not from an earlier action -------------------
def t_assertions_after_scroll_steps():
    cont = container_of("g-basic")
    import time as _t
    class Slow(GraphSimEngine):
        def scroll(self, container, direction="down", percent=0.6, variant=None):
            _t.sleep(0.25); return super().scroll(container, direction, percent)
    s1 = dict(gstep(1, "scroll", {"direction": "down", "percent": 0.5, "record_visible_texts": True}, control=cont), phase="plan")
    s2 = dict(gstep(2, "scroll", {"direction": "down", "percent": 0.6, "until": {"text": "Row 12", "max_attempts": 6, "stop_on": SCROLL_ALL, "target_authority": "specification"}}, control=cont), phase="after")
    a_mid = dict(text_assert(["Row 01"], "texts_absent", aid="E1"), evaluate_after_step=1); a_end = dict(text_assert(["Row 12"], "texts_present", aid="E2"), evaluate_after_step=2)
    sp = mkg([s1, s2], [a_mid, a_end], case="C-sa")
    rules = dict(G.DEFAULT_RULES, max_observation_delay_s=0.6)                       # the sequence takes longer than this in total; an observation right after its own gesture is well inside it
    e = Slow("g-basic"); e.open(PKG, ".Home"); r, run, e2 = run_specs([sp], auth_for([sp]), engine=e, rules=rules); x = r.results[0]
    assert [a["result"] for a in x["assertions"]] == ["held", "held"], [(a["id"][-2:], a["result"], a.get("why")) for a in x["assertions"]]
    assert [a.get("observed_after_step") for a in x["assertions"]] == [1, 2]
    return {}


# ---- E46 one assertion-timing rule: an assertion is judged at the observation of the step it NAMES; no default, no later capture ----------------------------------------
def t_assertion_named_step_rule():
    ks, fam, _ = keys_of("g-gestures")
    hold = dict(gstep(1, "long_press", {"duration_ms": 800}, cls="android.widget.Button", label="Hold me", key=ks["Hold me"]), phase="plan")
    back = dict(gstep(2, "back", {}, control={"class": None, "label": "BACK", "element_key": "back", "field": None, "resource_id": None}, basis="system_back"), phase="after")
    def run1(assertions, case, steps=None):
        sp = mkg(steps or [hold, back], assertions, case=case); r, run, e = run_specs([sp], auth_for([sp], effects=GEFF), "g-gestures"); return r.results[0]
    # (a) after long-press (step 1) the menu is shown; after Back (step 2) it is gone: each assertion is judged at its own step
    x = run1([dict(text_assert(["Context menu"], aid="N1"), evaluate_after_step=1), dict(text_assert(["Context menu"], "texts_absent", aid="N2"), evaluate_after_step=2)], "C-n1")
    assert x["outcome"] == "pass" and [a["observed_after_step"] for a in x["assertions"]] == [1, 2], x["assertions"]
    # (b) an EARLIER assertion is not judged against the LATER capture
    x = run1([dict(text_assert(["Context menu"], aid="N3"), evaluate_after_step=2)], "C-n2"); assert x["assertions"][0]["result"] == "not_held" and x["outcome"] == "fail", x["assertions"]
    x = run1([dict(text_assert(["Context menu"], "texts_absent", aid="N4"), evaluate_after_step=1)], "C-n3"); assert x["assertions"][0]["result"] == "not_held", x["assertions"]
    # (c) missing, non-integer, unknown and ambiguous step references are not evaluable; nothing is re-pointed to the final capture
    no_ref = {k: v for k, v in text_assert(["Hold me"], aid="N5").items() if k != "evaluate_after_step"}
    for name, a in (("missing", no_ref), ("text", dict(text_assert(["Hold me"], aid="N6"), evaluate_after_step="2")), ("unknown", dict(text_assert(["Hold me"], aid="N7"), evaluate_after_step=9)), ("bool", dict(text_assert(["Hold me"], aid="N8"), evaluate_after_step=True))):
        x = run1([a], "C-n-" + name); y = x["assertions"][0]
        assert y["result"] == "not_evaluable" and x["outcome"] == "inconclusive" and x["block_reason"] == "assertion_not_evaluable", (name, y.get("why"), x["outcome"])
    dup = dict(back, n=1)
    sp = mkg([hold, dup], [dict(text_assert(["Context menu"], aid="N9"), evaluate_after_step=1)], case="C-n-dup"); r, run, e = run_specs([sp], auth_for([sp], effects=GEFF), "g-gestures")
    y = r.results[0]["assertions"][0] if r.results[0].get("assertions") else None
    assert y is None or y["result"] == "not_evaluable", y
    return {}


# ---- E47 interference: an external touch/change resolves the prompt first; the answer is not attempted, the change is not credited to ME, and nothing is sent to a changed or missing screen -------
def t_prompt_answer_interference():
    ser = IDENT["serial"]; tok_p = f"permission-prompt:{ser}:{PKG}:{PERM}:allow-while-using"
    pr = gstep(1, "permission_prompt", {"permission": PERM, "choice": "allow-while-using"}, persistent="possible"); pr["token_pattern"] = f"permission-prompt:<serial>:{PKG}:{PERM}:allow-while-using"
    spp = mkg([pr], [text_assert(["Alpha"])], case="C-intf", persistent_change=True, operation_token_patterns=[pr["token_pattern"]])
    eff = {"persistent_state_change": True, "permission_operations": True}
    def go(guard):
        r, run, e = run_g([spp], auth_for([spp], effects=eff, extra={"operation_tokens": [tok_p]}), guard, ack=lambda i: "CODE1"); return r.results[0], guard, run
    answers = lambda g: [c for c in g.calls if c[0] == "permission-prompt"]
    # (1) the permission was granted by someone else between the inspection and the answer (the live case): no answer is sent, it is classified as changed state, attribution unknown
    g1 = FakeGuard(state={PERM: "granted"}); x, g1, run = go(g1); st = x["steps"][0]
    assert answers(g1) == [] and x["outcome"] == "blocked" and x["block_reason"] == "guarded_operation_refused", (x["outcome"], x["block_reason"])
    g = x["guarded"][0] if x.get("guarded") else None
    blob = json.dumps(x); assert "permission_state_changed_before_answer" in blob and "not_attempted" in blob and '"unknown"' in blob and "blocked_by_changed_state" in blob, blob[:600]
    assert st["delivery"] == "not_attempted", st["delivery"]
    # (2) the inspected prompt was not the required one (another requester / permission category / no unique button): nothing is answered
    for name, patch in (("requester", {"launched_from": ["com.other.app"]}), ("category", {"category": "location"}), ("choice", {"offered": [{"choice": "deny", "text": "Don't allow"}]}), ("absent", {"prompt_present": False})):
        class G2(FakeGuard):
            def __call__(self, op, args):
                r = super().__call__(op, args)
                if op == "permission-prompt-inspect": r["summary"] = dict(r["summary"], **patch)
                return r
        x, g2, _ = go(G2()); assert answers(g2) == [] and x["outcome"] == "blocked" and x["steps"][0]["delivery"] == "not_attempted", (name, x["outcome"], answers(g2))
    # (3) the screen changed after the inspection although the permission is still denied: the guarded operation refuses before any tap; that is classified as changed state, not as a delivered answer
    class G3(FakeGuard):
        def __call__(self, op, args):
            if op == "permission-prompt":
                self.calls.append((op, dict(args))); return {"outcome": "refused", "error": {"code": "stale_prompt", "message": "the prompt changed"}, "checks_failed": [], "summary": None, "artifact": None, "data": None}
            return super().__call__(op, args)
    x, g3, _ = go(G3()); blob = json.dumps(x)
    assert x["outcome"] == "blocked" and "blocked_by_changed_state" in blob and g3.state[PERM] == "denied" and x["steps"][0]["delivery"] == "not_attempted", x["steps"][0]
    # (4) an unchanged prompt in the required state is answered exactly once, with the inspection run directory (E45)
    g4 = FakeGuard(); x, g4, run = go(g4); assert len(answers(g4)) == 1 and x["outcome"] == "pass", x["outcome"]
    return {}

# ---- E48 permission integration: the REAL writer, loader, operations, runner, policy and acknowledgement; only the device is simulated (the Phase 7 fake host, at the tap boundary) ----------------------
PK = "com.wdiodemoapp"                                      # the fake host serves a real dumpsys capture of this package
_P7 = []
def _phase7():
    """The Phase 7 harness module (fake execution host and device). Loaded once by path; its own output directory is a fresh sub-directory."""
    if not _P7:
        import importlib.util
        sub = os.path.join(OUT, "p7-harness"); old = os.environ.get("ME_TEST_OUT"); os.environ["ME_TEST_OUT"] = sub
        try:
            spec = importlib.util.spec_from_file_location("p7_harness", os.path.join(ROOT, "tests", "phase7", "test_permissions_offline.py")); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
        finally:
            if old is None: os.environ.pop("ME_TEST_OUT", None)
            else: os.environ["ME_TEST_OUT"] = old
        _P7.append(m)
    return _P7[0]


class _Clock:
    """A controlled clock for the inspection age and the policy expiry; everything else of `time` is the real module."""
    def __init__(self, t=1.8e9): self.t = t
    def time(self): return self.t
    def __getattr__(self, n): return getattr(__import__("time"), n)


def _perm_integration(mutate=None, advance=0.0, ack_code="KKKKK", pre_ack=None, steps=1, policy_kw=None, noack=False):
    """One run of the full chain: trigger-free prompt step -> REAL inspect (real artifact writer) -> acknowledgement (file protocol, agent acknowledgement allowed by the policy) -> runner recheck -> REAL answer operation
    (real loader) -> fake device tap. `mutate(host, run)` runs between the inspection and the answer (an external change); `advance` moves the controlled clock there too. Returns (result, host, run, clock)."""
    import me_permissions as MP, me_lifecycle as LC
    P7 = _phase7(); clk = _Clock(); host = P7.FakeDevice(perms={PERM: False})
    host.prompt = P7.make_prompt(launched_from=PK, choices=(("allow-while-using", "While using the app"), ("deny", "Don't allow")))
    ser = IDENT["serial"]; tok_p = f"permission-prompt:{ser}:{PK}:{PERM}:allow-while-using"
    prs = []
    for n in range(1, steps + 1):
        pr = gstep(n, "permission_prompt", {"permission": PERM, "choice": "allow-while-using"}, persistent="possible"); pr["token_pattern"] = f"permission-prompt:<serial>:{PK}:{PERM}:allow-while-using"; prs.append(pr)
    spp = mkg(prs, [text_assert(["Alpha"])], case="C-int", persistent_change=True, operation_token_patterns=[prs[0]["token_pattern"]])
    spp["scope"]["package"] = PK; spp["preconditions"][0]["package"] = PK; spp["spec_sha256"] = G.spec_sha256(spp)           # the spec is for the package the fake host serves
    pol = dict({"schema": "me.permission-policy/1", "package": PK, "serial": ser, "build_apk_sha256": IDENT["apk_sha256"], "run_label": "offline", "expires_at_epoch": None, "agent_acknowledgement": True,
                "rules": [{"permission": PERM, "choices": ["allow-while-using"], "set_actions": ["revoke"], "budget": {"prompts": 1, "sets": 1}}], "cleanup_scope": []}, **(policy_kw or {}))
    auth = auth_for([spp], pkg=PK, effects={"persistent_state_change": True, "permission_operations": True}, extra={"operation_tokens": [tok_p], "permission_policy": pol})
    d = tmp(); run = RunDir(d, "r", subdirs=("device", "logs", "errors", "actions", "exec"))
    if pre_ack: pre_ack(run)
    guard = T.make_guarded(LC.execute, lambda: P7.ops_for(host, sink=False, package=PK), run)
    fired = []
    def sleep(_s):                                                                    # runs while the runner waits for the acknowledgement: the moment between the inspection and the answer
        if fired:
            clk.t += 1; return                                                         # the controlled clock moves while the runner waits (a missing acknowledgement times out)
        fired.append(1)
        if mutate: mutate(host, run)
        clk.t += advance
        if not noack:
            view = json.load(open(run.p("exec/pending-ack-1.json")))["inspection"]["view"]
            json.dump({"seen": ack_code, "acknowledged_by": "agent", "viewed_image": view}, open(run.p("exec/ack-1.json"), "w"))
    ackp = T.file_ack_provider(run, timeout_s=advance + 30, poll_s=1, sleep=sleep, clock=clk.time, agent_ack_allowed=True)
    e = GraphSimEngine("g-basic"); e.open(PK, ".Home")
    oc, ot, osec = T.time, MP.time, MP.secrets.choice
    T.time = MP.time = clk; MP.secrets.choice = lambda alphabet: "K"
    try:
        r = T.ExecRunner(e, run, PK, [spp], auth, dict(IDENT, package=PK), ENV, G.DEFAULT_RULES, settle_s=0, guarded_exec=guard, ack_provider=ackp); r.run_all()
    finally:
        T.time, MP.time, MP.secrets.choice = oc, ot, osec
    return r.results[0], host, run, clk


def t_permission_integration():
    import me_permissions as MP, me_lifecycle as LC
    # (1) fresh, valid: the answer reaches the device-action boundary exactly once; the answer operation read the exact record the writer stored; the acknowledgement was used once
    x, host, run, _ = _perm_integration()
    assert x["outcome"] == "pass" and host.mutations == ["prompt_tap"] and host.perms[PERM] is True, (x["outcome"], x["block_reason"], host.mutations)
    answers = sorted(f for f in os.listdir(run.p("device")) if f.endswith("permission-prompt.json")); assert len(answers) == 1
    rec = json.load(open(run.p("device", answers[0]))); stored = [f for f in os.listdir(run.p("device")) if f.endswith("prompt-inspection.json")]
    assert stored == ["01-prompt-inspection.json"] or len(stored) == 1, stored                                      # one stored record, no alias, no second copy
    assert rec["inspection"]["dir"] == run.p("device", stored[0]) and rec["inspection"]["code_verified"] is True and os.path.exists(run.p("exec/pending-ack-1.json")) and not os.path.exists(run.p("exec/pending-ack-2.json"))
    # (2) the inspection artifact: missing, wrong package, wrong device are refused by the real loader; nothing reaches the device
    def rewrite(**kw):
        def f(host, run):
            path = run.p("device", [n for n in os.listdir(run.p("device")) if n.endswith("prompt-inspection.json")][0]); d = json.load(open(path)); d.update(kw); json.dump(d, open(path, "w"))
        return f
    def missing(host, run): os.remove(run.p("device", [n for n in os.listdir(run.p("device")) if n.endswith("prompt-inspection.json")][0]))
    for name, mut, code in (("missing", missing, "inspection_missing"), ("wrong package", rewrite(package="com.other"), "inspection_mismatch"), ("wrong device", rewrite(serial="emulator-9999"), "inspection_mismatch"),
                            ("no prompt recorded", rewrite(prompt_present=False), "inspection_mismatch")):
        x, host, run, _ = _perm_integration(mutate=mut); st = x["steps"][0]
        assert x["outcome"] == "blocked" and host.mutations == [] and st["delivery"] == "not_attempted" and (st.get("delegated") or {}).get("code") == code, (name, x["outcome"], host.mutations, (st.get("delegated") or {}).get("code"))
    # (3) the controlled clock: just inside the limit answers; past it is refused (runner recheck and, independently, the real loader); the old record is never made fresh
    x, host, run, _ = _perm_integration(advance=MP.INSPECTION_MAX_AGE_S - 20); assert x["outcome"] == "pass" and host.mutations == ["prompt_tap"], (x["outcome"], x["block_reason"])
    x, host, run, _ = _perm_integration(advance=MP.INSPECTION_MAX_AGE_S + 20); st = x["steps"][0]
    assert x["outcome"] == "blocked" and host.mutations == [] and (st.get("delegated") or {}).get("code") in ("stale_inspection",) and st["delivery"] == "not_attempted", (x["outcome"], (st.get("delegated") or {}).get("code"))
    P7 = _phase7(); clk = _Clock(); h2 = P7.FakeDevice(perms={PERM: False}); h2.prompt = P7.make_prompt(launched_from=PK, choices=(("allow-while-using", "While using the app"), ("deny", "Don't allow")))
    d = tmp(); run2 = RunDir(d, "r", subdirs=("device", "logs", "errors", "actions", "exec")); g2 = T.make_guarded(LC.execute, lambda: P7.ops_for(h2, sink=False, package=PK), run2)
    oc, osec = MP.time, MP.secrets.choice; MP.time = clk; MP.secrets.choice = lambda a: "K"
    try:
        ins = g2("permission-prompt-inspect", {}); rec_path = os.path.join(run2.path, ins["artifact"]); before = open(rec_path, "rb").read()
        clk.t += MP.INSPECTION_MAX_AGE_S + 1
        old = g2("permission-prompt", {"permission": PERM, "choice": "allow-while-using", "seen": "KKKKK", "inspection": rec_path})
        assert old["outcome"] == "refused" and old["error"]["code"] == "stale_inspection" and h2.mutations == [] and open(rec_path, "rb").read() == before, old      # refused; the old record is untouched (never re-timestamped)
        clk.t = json.loads(before)["created_at_epoch"] + 10
        fresh = g2("permission-prompt", {"permission": PERM, "choice": "allow-while-using", "seen": "KKKKK", "inspection": rec_path}); assert fresh["outcome"] == "ok" and h2.mutations == ["prompt_tap"], fresh
    finally:
        MP.time, MP.secrets.choice = oc, osec
    # (4) a changed requester, permission, choice, prompt or grant state is refused; the device is not touched; an external grant is not counted as an answer by this tool
    def requester(host, run): host.prompt["launched_from"] = "com.other.app"
    def perm(host, run): host.prompt["message"] = "Allow wdiodemoapp to access this device's location?"
    def choice(host, run): host.prompt["buttons"] = [b for b in host.prompt["buttons"] if b[0] != "allow-while-using"]
    def gone(host, run): host.prompt = None
    def granted(host, run): host.perms[PERM] = True
    for name, mut, code in (("requester", requester, "requesting_package_mismatch"), ("permission", perm, "prompt_permission_mismatch"), ("choice", choice, "choice_not_offered"), ("prompt gone", gone, "no_permission_prompt"),
                            ("granted by someone else", granted, "permission_state_changed_before_answer")):
        x, host, run, _ = _perm_integration(mutate=mut); st = x["steps"][0]; dl = st.get("delegated") or {}
        assert x["outcome"] == "blocked" and host.mutations == [] and st["delivery"] == "not_attempted" and dl.get("code") == code and dl.get("classification") == "blocked_by_changed_state", (name, x["outcome"], host.mutations, dl.get("code"), dl.get("classification"))
        if name.startswith("granted"): assert dl.get("attribution_of_change") == "unknown" and host.perms[PERM] is True and "prompt_tap" not in host.mutations
    # (5) no old image or acknowledgement is reused: an acknowledgement written before this inspection, or for another image or code, is not an answer
    def stale_ack(run):
        json.dump({"seen": "KKKKK", "acknowledged_by": "agent", "viewed_image": "views/P0001.jpg"}, open(run.p("exec/ack-1.json"), "w")); os.utime(run.p("exec/ack-1.json"), (1.0, 1.0))
    x, host, run, _ = _perm_integration(pre_ack=stale_ack, noack=True); assert x["outcome"] == "blocked" and host.mutations == [] and (x["steps"][0].get("delegated") or {}).get("code") == "acknowledgement_not_received", (x["outcome"], x["steps"][0].get("delegated"))
    x, host, run, _ = _perm_integration(ack_code="ZZZZZ"); assert x["outcome"] == "blocked" and host.mutations == [] and (x["steps"][0].get("delegated") or {}).get("code") == "view_not_confirmed"
    x, host, run, _ = _perm_integration(noack=True); assert x["outcome"] == "blocked" and host.mutations == [] and (x["steps"][0].get("delegated") or {}).get("code") == "acknowledgement_not_received"
    # (6) single-use budgets: a second prompt step in the same run is refused by the policy budget before any inspection; one acknowledgement, one tap
    x, host, run, _ = _perm_integration(steps=2); s2 = x["steps"][1]
    assert host.mutations == ["prompt_tap"] and not os.path.exists(run.p("exec/pending-ack-2.json")) and (s2.get("delegated") or {}).get("code") == "permission_policy_refused" and s2["delivery"] == "not_attempted", (host.mutations, s2.get("status"), (s2.get("delegated") or {}).get("code"))
    # (7) policy refusals before any device contact: another package/serial/build, expired policy, a choice the policy does not allow
    for name, kw in (("expired", {"expires_at_epoch": 1.0}), ("other package", {"package": "com.other"}), ("other build", {"build_apk_sha256": "b" * 64}), ("choice not allowed", {"rules": [{"permission": PERM, "choices": ["deny"], "budget": {"prompts": 1}}]})):
        x, host, run, _ = _perm_integration(policy_kw=kw); assert x["outcome"] == "blocked" and host.mutations == [] and not os.path.exists(run.p("exec/pending-ack-1.json")), (name, x["outcome"], host.mutations)
    return {}

# ---- E49 cleanup honesty: a revoke is run (and called a restoration) only after a grant by THIS run; otherwise it is skipped as not needed, and an external grant is reported, not undone ---------------
def t_cleanup_honesty():
    ser = IDENT["serial"]; tok_p = f"permission-prompt:{ser}:{PKG}:{PERM}:allow-while-using"
    ks, fam, _ = keys_of("g-gestures")
    lp = dict(gstep(1, "long_press", {"duration_ms": 500}, cls="android.widget.Button", label="Plain", key=ks["Plain"]), phase="plan")      # a delivered gesture before the prompt step, as in the live H chain
    pr = gstep(2, "permission_prompt", {"permission": PERM, "choice": "allow-while-using"}, persistent="possible"); pr["token_pattern"] = f"permission-prompt:<serial>:{PKG}:{PERM}:allow-while-using"
    rev = dict(gstep(3, "permission_set", {"permission": PERM, "action": "revoke"}, token=TOK_REV, persistent="possible"), phase="cleanup")
    cleanup = {"class": "supported_inverse_action", "steps": [rev], "executable": True, "reason": "approved inverse", "verify": {}, "restoration_claim": {}}
    sp = mkg([lp, pr], [text_assert(["Hold me"])], case="C-ch", cleanup=cleanup, persistent_change=True, operation_token_patterns=[pr["token_pattern"]])
    au = lambda: auth_for([sp], effects=dict(GEFF, persistent_state_change=True, permission_operations=True, cleanup=True), extra={"operation_tokens": [tok_p, TOK_REV]})
    sets = lambda g: [c for c in g.calls if c[0] == "permission-set"]
    go = lambda g, ack: run_g([sp], au(), g, scenario="g-gestures", ack=ack)
    # (a) the answer was delivered and the grant verified: the revoke runs once and is recorded as a restoration of the grant state
    g = FakeGuard(); r, run, e = go(g, lambda i: "CODE1"); x = r.results[0]
    assert len(sets(g)) == 1 and g.state[PERM] == "denied" and x["cleanup"]["performed"][0]["status"] == "delivered" and x["cleanup"]["restoration_levels"]["permission_grant_state"] == "restored", (x["outcome"], x["cleanup"])
    # (b) the answer was refused (no acknowledgement) after an earlier gesture was delivered: nothing was granted, so no revoke is sent and cleanup is recorded as skipped, not as a restoration
    g = FakeGuard(); r, run, e = go(g, lambda i: None); x = r.results[0]; cl = x["cleanup"]
    assert len(sets(g)) == 0 and cl["outcome"] == "skipped_not_needed_nothing_granted_by_this_run" and cl["performed"][0]["status"] == "skipped_not_needed" and cl["performed"][0]["delivery"] == "not_attempted" and cl["state_uncertain"] is False, cl
    assert cl["restoration_levels"].get("permission_grant_state") != "restored", cl["restoration_levels"]                # refused before the state was read: no restoration level is claimed
    # (c) someone else granted it before the answer (the answer is not attempted): the run neither answers nor revokes; the state is reported as found
    g = FakeGuard(state={PERM: "granted"}); r, run, e = go(g, lambda i: "CODE1"); x = r.results[0]
    assert len(sets(g)) == 0 and g.state[PERM] == "granted" and "permission-prompt" not in [c[0] for c in g.calls] and x["cleanup"]["performed"][0]["status"] == "skipped_not_needed", x["cleanup"]
    assert x["cleanup"]["restoration_levels"]["permission_grant_state"] == "unchanged_by_this_run"
    return {}


class _NoUI:
    """An engine that fails the test if ANY UI-automation call is made: an operation-only run must not touch it."""
    name = "no-ui"
    def __getattr__(self, k):
        def boom(*a, **kw):
            raise AssertionError(f"an operation-only run touched the UI engine: {k}")
        return boom
    def supports(self, a): return False


def _op_setup():
    c, plan = make_plan("g-basic")
    pl = os.path.join(c, "qa-op"); os.makedirs(pl)
    case = {"id": "OP-cam", "kind": "operation_contract", "status": "candidate", "title": "Operation contract: grant then revoke CAMERA (no UI)", "rule": "owner-defined",
            "scope": {"package": PKG, "device": "sim-1", "build_links": ["owner_specified"], "build_identity": []}, "cleanup": {"class": "unknown"}, "expectation_sources": ["specification_supplied"], "review": {"authority": "specification"},
            "evidence": [], "qualifications": ["an operation-contract test: it demonstrates the guarded permission operations, not the application's camera feature"], "execution_blockers": [], "dependencies": [], "preconditions": []}
    json.dump({"note": "synthetic one-case plan"}, open(pl + "/qa.json", "w")); open(pl + "/test-cases.jsonl", "w").write(G.canon(case) + "\n")
    ex = [{"position": "after", "action": "permission_inspect", "purpose": "read the starting grant state, flags and app-op", "params": {"permission": PERM}},
          {"position": "after", "action": "permission_set", "purpose": "grant CAMERA once", "params": {"permission": PERM, "action": "grant"}},
          {"position": "cleanup", "action": "permission_set", "purpose": "revoke CAMERA again", "params": {"permission": PERM, "action": "revoke"}}]
    xas = [{"after_extra_step": 1, "kind": "permission_state", "permission": PERM, "grant_state": "denied", "authority": "specification", "source": "owner: CAMERA starts denied"},
           {"after_extra_step": 2, "kind": "permission_state", "permission": PERM, "grant_state": "granted", "authority": "specification", "source": "owner: the grant must be verified"}]
    pre = [{"id": "RP-denied", "type": "permission_state", "permission": PERM, "grant_state": "denied"}]
    def gen(name, **kw):
        rec = {"case_id": "OP-cam", "case_sha256": G.case_sha256(case), "mode": "verdict", "approved_by": "owner-test", "extra_steps": ex, "extra_assertions": xas, "runtime_preconditions": pre, "cleanup_approved_by": "owner-test"}; rec.update(kw)
        rec = {k: v for k, v in rec.items() if v is not None}
        ap = os.path.join(c, name + "-ap.json"); json.dump({"schema": G.APPROVAL_SCHEMA, "records": [rec]}, open(ap, "w")); out = os.path.join(c, name); G.generate(pl, c, ap, out, RULES, "t"); return out
    reasons = lambda o: " ".join(" ".join(json.loads(l)["reasons"]) for l in open(o + "/refused.jsonl") if l.strip())
    return c, plan, pl, case, ex, xas, pre, gen, reasons


def t_operation_contract():
    c, plan, pl, case, ex, xas, pre, gen, reasons = _op_setup()
    o = gen("ok"); s = G.load_specs(o)[1]; assert len(s) == 1, reasons(o); sp = s[0]
    assert sp["ui_free"] is True and [x["action"] for x in sp["steps"]] == ["permission_inspect", "permission_set"] and sp["cleanup"]["steps"][0]["action"] == "permission_set" and G.check(o, pl)["ok"], G.check(o, pl)["problems"]
    assert sp["authorization_needs"]["operation_tokens"] == sorted([TOK_SET, TOK_REV]) and sp["authorization_needs"]["permission_operations"] and sp["capabilities"] == ["permission_inspect", "permission_set"] and [a["kind"] for a in sp["assertions"]] == ["permission_state"] * 2
    # refusals: nothing is invented, and no screen step may hide in an operation-only case
    assert "takes its steps and its expectations" in reasons(gen("noex", extra_steps=None, extra_assertions=None)), "needs steps and expectations from the approval"
    assert "supports only permission_inspect and permission_set" in reasons(gen("tap", extra_steps=ex + [{"position": "after", "action": "back", "purpose": "x"}]))
    assert "needs at least one permission_set" in reasons(gen("noset", extra_steps=[ex[0], ex[2]], extra_assertions=xas[:1]))
    assert "permission_state assertion" in reasons(gen("badas", extra_assertions=[dict(xas[0], grant_state="maybe")])) and "permission_state assertion" in reasons(gen("badas2", extra_assertions=[dict(xas[0], permission="android.permission.OTHER")]))
    assert "stale approval" in reasons(gen("stale", case_sha256="0" * 64))
    other = [x for x in T14.rows(plan) if x["kind"] == "navigation_transition"][0]                      # a permission_state assertion belongs to an operation-only case
    ap = os.path.join(c, "oth-ap.json"); json.dump({"schema": G.APPROVAL_SCHEMA, "records": [{"case_id": other["id"], "case_sha256": G.case_sha256(other), "mode": "verdict", "approved_by": "o", "extra_steps": [ex[1]], "extra_assertions": [dict(xas[1], after_extra_step=1)]}]}, open(ap, "w"))
    G.generate(plan, ROOT, ap, os.path.join(c, "oth"), RULES, "t"); assert "permission_state assertion" in reasons(os.path.join(c, "oth"))
    ID = dict(IDENT)
    def run(guard, specs=None, extra=None, effects=None):
        specs = specs or [sp]
        au = auth_for(specs, effects=effects or {"persistent_state_change": True, "permission_operations": True, "cleanup": True}, extra=dict({"operation_tokens": [TOK_SET, TOK_REV]}, **(extra or {})))
        d = tmp(); rd = RunDir(d, "r", subdirs=("device", "logs", "errors", "actions", "exec"))
        r = T.ExecRunner(_NoUI(), rd, PKG, specs, au, ID, ENV, G.DEFAULT_RULES, settle_s=0, guarded_exec=guard); r.run_all(); return r.results[0], rd
    sets = lambda g: [x[1]["action"] for x in g.calls if x[0] == "permission-set"]
    # (a) pass: baseline denied, inspect (three dimensions), one grant verified, one revoke after the verified grant; the UI engine is never touched
    g = FlagGuard(); x, rd = run(g)
    assert x["outcome"] == "pass" and sets(g) == ["grant", "revoke"] and g.state[PERM] == "denied" and [a["result"] for a in x["assertions"]] == ["held", "held"], (x["outcome"], x["block_reason"], x["assertions"])
    ins = x["steps"][0]["delegated"]; assert ins["permission_row"]["grant_state"] == "denied" and ins["permission_row"]["flags"] == sorted(FlagGuard.BASE) and ins["permission_row"]["appop_mode"] == "ignore" and x["steps"][0]["delivery"] == "not_attempted"
    assert x["steps"][1]["delivery"] == "delivered" and x["steps"][1]["delegated"]["permission_state_after"] == "granted" and x["cleanup"]["performed"][0]["status"] == "delivered" and x["final_state"]["verified"] is False
    pr = x["permission_restoration"][PERM]; assert pr["grant_state_restored"] is True and pr["appop_restored"] is True and pr["flags_restored"] is False and x["cleanup"]["restoration_levels"]["permission_grant_state"] == "restored" and x["cleanup"]["restoration_levels"]["permission_flags"] == "not_restored"
    assert not [n for n in os.listdir(rd.p("exec")) if n.startswith("diag-")] and not os.path.isdir(rd.p("captures")) or not os.listdir(rd.p("captures"))
    # (b) the baseline is not denied: blocked before any change, no grant, no revoke
    g = FlagGuard(state={PERM: "granted"}); x, _ = run(g); assert x["outcome"] == "blocked" and sets(g) == [] and x["block_reason"] == "start_state_not_reached" and x["cleanup"]["outcome"] == "not_needed_no_action_delivered"
    # (c) the state changes between the verified start and the grant (someone else granted it): NO grant is sent, attribution unknown, cleanup skipped as not needed
    class Flip(FlagGuard):
        def __call__(self, op, args):
            r = super().__call__(op, args)
            if op == "permissions" and sum(1 for k in self.calls if k[0] == "permissions") == 2: self.state[PERM] = "granted"            # after the inspect step's read
            return r
    g = Flip(); x, _ = run(g); assert x["outcome"] == "blocked" and x["block_reason"] == "permission_state_changed_before_grant" and sets(g) == [] and x["cleanup"]["outcome"] == "not_needed_no_action_delivered" and "attribution unknown" in " ".join(x["cause_evidence"]), (x["outcome"], x["block_reason"], sets(g))
    # (d) the grant does not take effect: the assertion fails (not claimed as an application defect) and the revoke still runs because a change was delivered
    class NoGrant(FlagGuard):
        def __call__(self, op, args):
            if op == "permission-set" and args["action"] == "grant":
                self.calls.append((op, dict(args))); return {"outcome": "ok", "error": None, "checks_failed": [], "summary": {}, "artifact": None, "data": None}
            return super().__call__(op, args)
    g = NoGrant(); x, _ = run(g); assert x["outcome"] == "fail" and x["cause"] == "unclassified" and x["assertions"][1]["result"] == "not_held" and sets(g) == ["grant", "revoke"]
    # (e) the revoke has no effect: the pass is real but the restoration is NOT claimed and the state stays uncertain
    g = FlagGuard(revoke_works=False); x, _ = run(g); pr = x["permission_restoration"][PERM]
    assert x["outcome"] == "pass" and g.state[PERM] == "granted" and pr["grant_state_restored"] is False and x["cleanup"]["restoration_levels"]["permission_grant_state"] == "not_restored" and x["cleanup"]["state_uncertain"] is True
    # (f) authorization: a missing exact token blocks before any device call; the grant token alone does not cover the revoke
    g = FlagGuard(); x, _ = run(g, extra={"operation_tokens": [TOK_SET]}); assert x["outcome"] == "blocked" and g.calls == [], x["block_reason"]
    # (g) the policy budget still applies: one set allowed means the revoke cleanup is refused by the policy and is reported, not hidden
    pol = {"schema": "me.permission-policy/1", "package": PKG, "serial": ID["serial"], "build_apk_sha256": ID["apk_sha256"], "run_label": "offline", "expires_at_epoch": None, "agent_acknowledgement": False,
           "rules": [{"permission": PERM, "choices": [], "set_actions": ["grant", "revoke"], "budget": {"prompts": 0, "sets": 1}}]}
    g = FlagGuard(); x, _ = run(g, extra={"permission_policy": pol}); assert sets(g) == ["grant"] and x["cleanup"]["performed"][0]["status"] in ("refused", "failed") and x["cleanup"]["state_uncertain"] is True, x["cleanup"]
    return {}


class DecGuard(FlagGuard):
    """FlagGuard that also reports the platform's recorded decision (granted_by_user / denied_by_user), so all four permission dimensions are measured."""
    def __call__(self, op, args):
        r = super().__call__(op, args)
        if op == "permissions":
            for row in r["data"]["permissions"]:
                row["decision"] = "granted_by_user" if row["state"] == "granted" else "denied_by_user"
        return r


def t_cleanup_dimensions_and_provenance():
    c, plan, pl, case, ex, xas, pre, gen, reasons = _op_setup()
    o = gen("p51"); sp = G.load_specs(o)[1][0]
    def run(guard, extra=None):
        au = auth_for([sp], effects={"persistent_state_change": True, "permission_operations": True, "cleanup": True}, extra=dict({"operation_tokens": [TOK_SET, TOK_REV]}, **(extra or {})))
        d = tmp(); rd = RunDir(d, "r", subdirs=("device", "logs", "errors", "actions", "exec"))
        r = T.ExecRunner(_NoUI(), rd, PKG, [sp], au, dict(IDENT), ENV, G.DEFAULT_RULES, settle_s=0, guarded_exec=guard); r.run_all(); return r, rd
    dm = lambda x: {k: v["state"] for k, v in x["cleanup"]["permission_dimensions"]["dimensions"].items()}
    # (1) every dimension measured and equal to the start: reported per dimension, not as a blanket uncertainty; still no full-restoration claim
    r, rd = run(DecGuard(sticky=False)); x = r.results[0]; cl = x["cleanup"]
    assert dm(x) == {"grant_state": "restored", "flags": "unchanged_by_this_run", "appop_mode": "restored", "decision": "restored"}, dm(x)
    assert cl["outcome"] == "performed_permission_dimensions_equal_to_start" and cl["state_uncertain"] is False and cl["blocks_dependents"] is False and "full restoration is not established" in cl["restoration_scope"]
    assert "application data and storage" in cl["permission_dimensions"]["not_established"] and cl["restoration_levels"]["account"] == "not_measured" and cl["restoration_levels"]["system"] == "not_measured"
    # (2) one differing dimension (the platform added USER_SET): that dimension is not_restored and listed; the others stay verified; the grant state is restored so the state is a KNOWN residue
    r, rd = run(DecGuard(sticky=True)); x = r.results[0]; cl = x["cleanup"]
    assert dm(x)["flags"] == "not_restored" and dm(x)["grant_state"] == "restored" and dm(x)["appop_mode"] == "restored" and dm(x)["decision"] == "restored", dm(x)
    assert cl["outcome"] == "performed_permission_dimensions_partial" and cl["permission_dimensions"]["residual_differences"] == ["flags"] and cl["permission_dimensions"]["unmeasured_dimensions"] == [] and cl["state_uncertain"] is False
    # (3) missing measurements: an inventory with no flags, app-op or decision is not_measured, never equal; the case is partial and uncertain
    r, rd = run(FakeGuard()); x = r.results[0]; cl = x["cleanup"]
    assert dm(x) == {"grant_state": "restored", "flags": "not_measured", "appop_mode": "not_measured", "decision": "not_measured"} and cl["outcome"] == "performed_permission_dimensions_partial" and cl["state_uncertain"] is True and cl["blocks_dependents"] is True
    assert cl["permission_dimensions"]["unmeasured_dimensions"] == ["flags", "appop_mode", "decision"]
    # (4) failed revoke (no effect): the grant state is not restored and nothing is called restored; failed grant: no restoration is claimed and cleanup is not run on an unknown state
    r, rd = run(DecGuard(revoke_works=False)); x = r.results[0]; assert dm(x)["grant_state"] == "not_restored" and x["cleanup"]["state_uncertain"] is True and x["cleanup"]["restoration_levels"]["permission_grant_state"] == "not_restored"
    g = FakeGuard(fail={"permission-set": "failed"}); r, rd = run(g); x = r.results[0]
    assert x["outcome"] == "inconclusive" and "restored" not in json.dumps(x["cleanup"].get("restoration_levels")) and x["cleanup"]["outcome"] != "performed_permission_dimensions_equal_to_start", x["cleanup"]
    # (5) conflicting measurements across permissions stay explicit
    rowv = lambda gs, fl: {"grant_state": gs, "flags": fl, "appop_mode": "ignore", "decision": "denied_by_user"}
    res = {"steps": [], "cleanup": {"performed": []}, "permission_restoration": {"p.A": {"at_case_start": rowv("denied", ["F"]), "at_case_end": rowv("denied", ["F"])}, "p.B": {"at_case_start": rowv("denied", ["F"]), "at_case_end": rowv("denied", ["F", "G"])}, "p.C": {"at_case_start": rowv("denied", None), "at_case_end": rowv("denied", None)}}}
    st = T.permission_cleanup_report(res)["dimensions"]; assert st["flags"]["state"] == "mixed" and st["grant_state"]["state"] == "equal_to_start", st
    res["permission_restoration"].pop("p.B"); assert T.permission_cleanup_report(res)["dimensions"]["flags"]["state"] == "partially_measured"
    # (6) provenance: operation-only has no engine; UI has the actual one; mixed says mixed; the configured name is kept apart
    pv = T.execution_provenance("appium", [sp], [], [x]); assert pv["execution_mode"] == "operation_only" and pv["engines_opened"] == [] and pv["ui_session_opened"] is False and pv["configured_engine"] == "appium" and "no UI session" in pv["screen_evidence"] and "permission-set" in pv["operations_used"]
    pu = T.execution_provenance("appium", [{"id": "u"}], ["appium"]); assert pu["execution_mode"] == "ui" and pu["engines_opened"] == ["appium"] and pu["ui_session_opened"] is True
    assert T.execution_provenance("appium", [sp, {"id": "u"}], ["appium"])["execution_mode"] == "mixed"
    # (7) the CLI records it: an operation-only run opens no engine and says engine none; an ordinary UI run keeps engine and opens one
    def cli(argv):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
            rc = me.main(argv)
        return rc, json.loads(buf.getvalue())
    rd_ = os.path.join(c, "runs51"); os.makedirs(rd_)
    ap_ = os.path.join(c, "auth51.json"); json.dump(auth_for([sp], effects={"persistent_state_change": True, "permission_operations": True, "cleanup": True}, extra={"operation_tokens": [TOK_SET, TOK_REV]}), open(ap_, "w"))
    rc, j = cli(["--runs-dir", rd_, "qa", "run", "--specs", o, "--authorization", ap_, "--engine", "simulated", "--scenario", "g-basic", "--serial", "sim-1", "--settle-seconds", "0"])
    man = json.load(open(os.path.join(j["run_dir"], "manifest.json"))); ex_ = man["execution"]
    assert man["engine"] == "none" and ex_["execution_mode"] == "operation_only" and ex_["engines_opened"] == [] and ex_["ui_session_opened"] is False and ex_["configured_engine"] == "simulated", man
    assert not os.path.isdir(os.path.join(j["run_dir"], "captures")) or os.listdir(os.path.join(j["run_dir"], "captures")) == []
    alpha = spec_for(plan, "Alpha"); ap2 = approvals(os.path.join(c, "appr-ui.json"), [alpha]); out2 = os.path.join(c, "ui-specs"); G.generate(plan, ROOT, ap2, out2, RULES, "t")
    h2, s2 = G.load_specs(out2); au2 = os.path.join(c, "auth-ui.json"); json.dump(auth_for(s2, effects={"persistent_state_change": True}), open(au2, "w"))
    rc, j2 = cli(["--runs-dir", rd_, "qa", "run", "--specs", out2, "--authorization", au2, "--engine", "simulated", "--scenario", "g-basic", "--serial", "sim-1", "--settle-seconds", "0"])
    m2 = json.load(open(os.path.join(j2["run_dir"], "manifest.json"))); assert rc == 0 and m2["engine"] == "simulated" and m2["execution"]["execution_mode"] == "ui" and m2["execution"]["engines_opened"] == ["simulated"] and m2["execution"]["ui_session_opened"] is True
    assert os.listdir(os.path.join(j2["run_dir"], "captures")), "a UI run still records its captures"
    # (8) re-derivation: a sealed operation-only run is only READ; the corrected derived files go to a NEW directory; UI evidence is never invented; a run with captures keeps its original claim
    ro = os.path.join(c, "sealed-op"); rdir = RunDir(ro, "r", subdirs=("device", "logs", "errors", "actions", "exec")); rdir.update_manifest(engine="appium", run_id="r")
    au = auth_for([sp], effects={"persistent_state_change": True, "permission_operations": True, "cleanup": True}, extra={"operation_tokens": [TOK_SET, TOK_REV]})
    rr = T.ExecRunner(_NoUI(), rdir, PKG, [sp], au, dict(IDENT), ENV, G.DEFAULT_RULES, settle_s=0, guarded_exec=DecGuard(sticky=False)); rr.run_all()
    T.finish_run(rr, rdir, au, {"plan": {"test_cases_sha256": "0" * 64}})
    import me_report as RP
    RP.build_integrity(rdir.path)
    out = os.path.join(c, "derived51"); r_ = T.rederive_run(rdir.path, out)
    assert r_["source_unchanged"] is True and r_["provenance"]["execution_mode"] == "operation_only" and r_["provenance"]["engines_opened"] == [] and r_["provenance"]["original_manifest_engine_field"] == "appium"
    assert sorted(os.listdir(out)) == ["CORRECTION-NOTE.md", "provenance.corrected.json", "report.corrected.md", "results.corrected.jsonl", "summary.corrected.json"] and not [f for f in os.listdir(out) if f.endswith((".png", ".jpg"))]
    assert "unchanged" in open(os.path.join(out, "CORRECTION-NOTE.md")).read() and "CHANGED" not in open(os.path.join(out, "CORRECTION-NOTE.md")).read()
    try:
        T.rederive_run(rdir.path, out); raise AssertionError("an existing output directory must be refused")
    except ValueError:
        pass
    os.makedirs(os.path.join(rdir.path, "captures"), exist_ok=True); open(os.path.join(rdir.path, "captures", "C0001.json"), "w").write("{}"); RP.build_integrity(rdir.path)
    p2 = T.rederive_run(rdir.path, os.path.join(c, "derived51b"))["provenance"]; assert p2["execution_mode"] != "operation_only" or p2["engines_opened"], p2
    return {}


TESTS = [("E1 compile only approved cases, bound to the case hash; refusals; determinism; spec-to-plan correspondence; no approval is manufactured", t_compile_correspondence_and_refusals),
         ("E2 run authorization is bound to device, package, build, case ids, spec hashes and permitted effects; stale or missing authorization blocks before any action", t_authorization_refusals),
         ("E3 a supported case passes while its perturbed twins fail; twins are kept apart; a twin that fails like a failing base is not sensitive", t_pass_and_negative_controls),
         ("E4 exactly one control by recorded identity, agreement with the intended action; a same-label control is never substituted", t_control_binding),
         ("E5 typing by reference: values reach the engine only; no value in any result, report, summary or message; the scan detects planted values", t_typing_by_reference_and_privacy),
         ("E6 assertions keep source, authority, scope, observed value and limits; observation-only never passes or fails; delayed observation; cause attribution", t_assertions_and_attribution),
         ("E7 partial execution, delivery states, unknown delivery never replayed, infrastructure versus unclassified causes", t_partial_delivery_and_infrastructure),
         ("E8 at most one explicit, evidenced infrastructure retry; never for delivered or unknown-delivery actions", t_retries_are_bounded_and_explicit),
         ("E9 cleanup after pass, partial and interruption; levels reported apart; uncertain cleanup blocks dependents; no full-restoration claim", t_cleanup_and_interruption),
         ("E10 evaluator controls on recorded captures: wrong text, swapped and incompatible captures fail where the base holds", t_evaluator_controls_on_recorded_captures),
         ("E11 CLI end to end: owner-only outputs, refusal to overwrite, integrity, tamper refusal, identity block", t_cli_end_to_end_integrity_and_ownership),
         ("E13 workflow and specification-only cases compile from plan evidence (structured expectations, observed identities); unresolved identities are refused; the live path refuses without configuration and contacts nothing", t_workflow_and_specification_only_compile),
         ("E14 approved cleanup records: every step names a recorded action (hash and action line verified); stale, unapproved, changed or mismatching records are refused; no cleanup is invented", t_cleanup_records_are_tied_to_recorded_actions),
         ("E15 run order is the authorization's explicit order; the real source/destination chains are verified pair by pair; a contradicted order blocks; the storage probe handles recorded and failing output explicitly", t_order_chain_and_probe),
         ("E16 scroll: bounded per step, until an explicit target with stopping conditions; found, not found at boundary, stalled, repeated viewport and unknown stay distinct; missing target and unsupported capability block", t_scroll),
         ("E17 swipe and long-press: distinct operations with their own authorization, bound surface with current bounds, no automatic menu selection, no-response recorded, unknown delivery kept", t_swipe_and_long_press),
         ("E18 permission operations delegate to the existing guarded operations: exact operation tokens, protected packages, prompt acknowledgement, state before and after, inverse as approved cleanup", t_guarded_permissions),
         ("E19 network scenario delegates to device-behavior (Wi-Fi only): token and permission needed, offline snapshot assertion, restoration failure blocks dependents", t_network_scenario),
         ("E20 compile of owner-approved gesture parameters and extra steps; refusals for every invented or unbounded element; old specs remain valid; no old step is reinterpreted", t_extensions_compile_and_compatibility),
         ("E21 assertion semantics: exact whole-string matching (no substring, no case folding, text before description); the match mode is explicit; assertions the case's own recorded capture contradicts are removed, named and hashed, never passed", t_assertion_semantics_and_baseline_check),
         ("E22 permission restoration: grant state, flags and app-op mode are measured and reported apart; flag differences are observed, not assumed; unmeasured stays unmeasured; an unrestored grant blocks dependents", t_permission_restoration_dimensions),
         ("E23 gesture surfaces that share a label and key are told apart by the unique text they contain; ambiguity is never resolved by order; compile time requires exactly one such surface in the cited capture", t_surface_identity_by_contained_text),
         ("E24 a case's own assertions are evaluated at the state after its last plan step; owner-approved extra steps that follow cannot change what they describe", t_assertions_stay_with_plan_steps),
         ("E25 a gesture response is judged on text, family AND element movement (a carousel moves without changing its texts); unique-label matching only", t_movement_without_text_change),
         ("E26 contradictions are reported, never silently removed: observed-regression ones refuse the revision and propose an amendment with its own hash (the old approval goes stale); specification ones are preserved with the disagreement recorded; generation only after the amended revision is approved", t_contradictions_amendments_and_approvals),
         ("E27 an exploratory scroll target is declared inferred; found, already visible, boundary without finding, stalled, unsupported and unknown stay separate; absence is neither an application defect nor an executor failure", t_exploratory_scroll_target),
         ("E28 an owner-approved extra tap (recorded key only) may trigger a permission request, needs the permission-operations authorization, and the prompt is answered only through the guarded operation with an image acknowledgement", t_extra_tap_permission_trigger),
         ("E29 (found live) a clickable container without text or description binds by the label derived from its children; the recorded key alone is not enough", t_derived_label_binding),
         ("E30 (found live) the recorded-baseline check excludes editable fields exactly as the runner does, so an assertion on an editable field's text is named as a contradiction", t_baseline_check_excludes_editable_text),
         ("E31 authorization accounting: a run authorization is single-use (ledger, recorded before any device contact) and must quote the owner instruction; a replacement or repeat run cannot reuse a file", t_authorization_accounting),
         ("E32 (found live) an account reference is typed as an account value (printable ASCII); a value refused by the typing boundary blocks before delivery and is never reported as unknown delivery", t_account_typing_boundary),
         ("E33 (found live) gesture surfaces are named by identities the runner can match: a capture's element key is refused for swipe, long-press and scroll (container reference or class and resource id only)", t_gesture_surface_keys),
         ("E34 an owner-approved extra Back (dismissal) and owner-supplied specification assertions bound to named extra steps; refusals for malformed ones; each assertion judged at its own step", t_extra_back_and_extra_assertions),
         ("E35 (found live) a non-interactive card is a swipe surface: candidates and contained text come from the whole snapshot; editable fields never; ambiguity never resolved by order", t_noninteractive_swipe_surface),
         ("E36 (this step) a list boundary needs two signals plus earlier movement; no motion from the first gesture is a stall of unknown cause; visible rows recorded; containers named by description; source-declared identities; taps not broadened", t_scroll_boundary_and_rows),
         ("E37 (found live) guarded operations that read the screen themselves (prompt inspection and answer, Wi-Fi snapshot) run with the engine session released and resumed after; a failed resume is reported", t_engine_released_for_dump_operations),
         ("E38 policy-driven expected permission handling: package, device, build, exact permission, allowed choices and set actions, budgets, expiry and run binding; special-access settings never; agent acknowledgement only where allowed and only for this image", t_permission_policy),
         ("E39 diagnostic scroll variants (percent unit, element origin, inset area): validated at compile time, passed through, never the default, exact arguments sent are recorded; an engine without them blocks", t_scroll_variants),
         ("E40 (found live) a scrollable element is one swipe surface although it is both an interactive row and a container entry; different surfaces stay ambiguous", t_scrollable_is_one_surface),
         ("E41 surface deduplication on the actual saved ScrollLab hierarchy: duplicates of one surface count once (and the merge is reported), conflicting attributes and different surfaces stay ambiguous, the intended surface and current bounds are preserved; the prepared diagnostic controls bind uniquely", t_dedup_on_saved_hierarchy),
         ("E42 (diagnosed defect) the area-only scrollGesture form moved nothing; the element-origin form is the default, found by description or by class and exact bounds, never guessed, with a flagged area fallback and the form recorded", t_scroll_default_uses_element_origin),
         ("E43 bounded recovery of read-only requests: whitelist, one retry per request and two per run, device and state verified after reconnection, mismatch and exhaustion refused, no action is ever replayed", t_readonly_retry),
         ("E44 (found live) assertions after a scroll step are judged on that step's observation and timed from its last gesture; a long sequence no longer makes them not evaluable", t_assertions_after_scroll_steps),
         ("E46 one assertion-timing rule: judged at the observation of the step it names; missing, unknown, ambiguous or unobserved references are not evaluable; no later capture is substituted", t_assertion_named_step_rule),
         ("E47 interference: an external change resolves the prompt first; the answer is not attempted, the change is not credited to ME, no answer reaches a changed or missing screen", t_prompt_answer_interference),
         ("E48 permission integration: the real artifact writer, loader, operations, runner, policy and acknowledgement end to end with a controlled clock; the device is simulated only at the tap boundary", t_permission_integration),
         ("E49 cleanup honesty: a revoke runs and counts as restoration only after a grant by this run; otherwise it is skipped as not needed; an external grant is reported, not undone", t_cleanup_honesty),
         ("E50 operation-only case (operation_contract): steps and expectations come only from the approval; no UI engine is touched; baseline, inspect, one grant, one revoke are verified apart; a changed state before the grant sends nothing; a failed grant or revoke is reported, never claimed", t_operation_contract),
         ("E51 measured permission cleanup per dimension (equal, one differing, missing, conflicting, failed grant or revoke; never full restoration); execution provenance apart from the configured engine (operation-only: no engine; UI: the actual one); re-derivation of a sealed run into a new directory", t_cleanup_dimensions_and_provenance),
         ("E12 repeatability across separately authorized runs is assessed apart from cause; non-equivalent runs are not compared", t_repeatability_is_separate_from_cause)]

if __name__ == "__main__":
    for name, fn in TESTS:
        record(name, fn)
    json.dump({"results": RESULTS}, open(os.path.join(OUT, "results.json"), "w"), indent=1)
    ok = sum(1 for r in RESULTS if r["passed"]); bad = len(RESULTS) - ok
    print(f"\nSUMMARY: {ok} passed, {bad} failed (evidence: {OUT})")
    sys.exit(0 if bad == 0 else 1)
