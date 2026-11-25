#!/usr/bin/env python3
"""Phase 4 offline tests for the original roadmap sections 4.1-4.5 and the exit criterion (see setup/PHASE4_TRACEABILITY.md): candidate action types
(taps, scrolling, back, text input, dialogs), exploration memory, loops/dead ends/ineffective actions, retries, safe interruption and practical resumption,
limits, reproducible traversal. Simulated scenarios (source=simulated); no host or device.

Run:  ME_TEST_OUT=<fresh absolute dir> python3 -B tests/phase4/test_requirements_offline.py
"""
import sys
sys.dont_write_bytecode = True
import contextlib, glob, hashlib, io, json, os, tempfile, traceback

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCRIPTS = os.path.join(ROOT, "mobile-explorer", "scripts")
sys.path.insert(0, SCRIPTS)
OUT = os.environ.get("ME_TEST_OUT")
if not OUT or not os.path.isabs(OUT) or os.path.exists(os.path.join(OUT, "results.json")):
    print("set ME_TEST_OUT to a fresh absolute directory"); sys.exit(2)
os.makedirs(OUT, exist_ok=True)
import me, me_dfs, me_graph, me_input, me_observe                                    # noqa: E402
from me_capture import Recorder                                                       # noqa: E402
from me_engine import EngineError                                                     # noqa: E402
from me_explorer import DEFAULT_BUDGET                                                # noqa: E402
from me_run import RunDir                                                             # noqa: E402
from me_sim import GraphSimEngine                                                     # noqa: E402

PKG = "com.sim.app"
RESULTS = []
POLICY = {"enabled": True, "target": PKG, "fields": [{"id": "demo-field", "resource_id": "id/field", "label": "type something", "value": "ME-test-1", "note": "local demonstration field"}]}


def record(name, fn):
    try:
        info = fn() or {}
        RESULTS.append({"name": name, "passed": True, "info": info}); print("PASS", name)
    except Exception as e:
        RESULTS.append({"name": name, "passed": False, "error": f"{type(e).__name__}: {e}", "trace": traceback.format_exc()[-1800:]}); print("FAIL", name, type(e).__name__, str(e)[:300])


def mk(scenario, engine=None, cls=None, **kw):
    d = tempfile.mkdtemp(dir=OUT); run = RunDir(d, "r")
    e = engine or GraphSimEngine(scenario)
    e.open(PKG, ".Home")
    ex = (cls or me_dfs.GraphExplorer)(e, run, PKG, kw.pop("budget", None), settle_s=0, recorder=Recorder(run, e, PKG, "simulated"), log=lambda m: None, **kw)
    return ex, e, run


def go(scenario, **kw):
    ex, e, run = mk(scenario, **kw)
    return ex, ex.explore(), e, run


def jl(run, rel):
    p = run.p(rel)
    return [json.loads(l) for l in open(p)] if os.path.exists(p) else []


def cli(argv):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
        rc = me.main(argv)
    return rc, json.loads(buf.getvalue())


def policy(data=POLICY):
    return me_input.InputPolicy(data)


# ---- Q1 text input (4.1) ---------------------------------------------------------------------------------------------------
def t_input_policy_validation():
    for bad in ({"fields": [{"label": "x", "value": "hello"}]}, {"fields": [{"label": "x", "value": "ME-a\nb"}]}, {"fields": [{"label": "x", "value": "ME-a\n"}]}, {"fields": [{"value": "ME-a"}]},
                {"fields": [{"label": "(", "value": "ME-a"}]}, {"fields": [{"label": "x", "value": "ME-" + "a" * 60}]}, {"fields": [{"label": "x", "value": "ME-é"}]}, []):
        try:
            policy(bad); raise AssertionError(f"accepted {bad}")
        except me_input.InputPolicyError:
            pass
    p = policy()
    assert p.decide({"resource_id": "id/field", "desc": "Type something", "text": ""}) [0] == "type"
    # sensitive labels, password fields, unidentified fields, ambiguous rules and a disabled policy never type
    assert p.decide({"resource_id": "id/pw", "desc": "Password"}, ("password",))[0] == "skip"
    assert policy({"enabled": True, "fields": [{"label": "pass", "value": "ME-a"}]}).decide({"resource_id": "id/x", "desc": "Password"})[0] == "skip", "a rule cannot override a sensitive label"
    assert policy({"enabled": True, "fields": [{"label": ".*", "value": "ME-a"}]}).decide({"resource_id": "id/login_user", "desc": "Name"})[0] == "skip"
    assert p.decide({"resource_id": "id/nick", "desc": "Nickname"})[0] == "skip"
    two = policy({"enabled": True, "fields": [{"label": "type", "value": "ME-a"}, {"resource_id": "id/field", "value": "ME-b"}]})
    assert two.decide({"resource_id": "id/field", "desc": "Type something"})[0] == "skip" and "ambiguous" in two.decide({"resource_id": "id/field", "desc": "Type something"})[1]["reason"]
    assert policy({"enabled": False, "fields": POLICY["fields"]}).decide({"resource_id": "id/field", "desc": "Type something"})[0] == "skip"
    path = os.path.join(OUT, "p.json"); json.dump(POLICY, open(path, "w"))
    assert me_input.InputPolicy.load(path).public()["rules"][0]["value"] == "ME-test-1"
    return {}


def t_input_exploration():
    ex0, r0, e0, run0 = go("g-form")
    assert e0.typed == [] and r0["inputs_typed"] == 0, "no typing without a policy"
    ex, r, e, run = go("g-form", input_policy=policy())
    assert e.typed == [("HOME", "id/field", "ME-test-1")], e.typed
    al = jl(run, "actions/actions.jsonl")
    inp = next(a for a in al if a.get("type") == "input")
    assert inp["outcome"] == "input_done" and inp["input"]["rule"] == "demo-field" and inp["input"]["field"]["resource_id"] == "id/field", inp
    res = inp["input_result"]
    assert res["typed_ok"] and res["observed_field_text"] == "ME-test-1" and res["rule"] == "demo-field" and res["field"]["desc"] == "Type something" and res["keyboard_hidden_by_back"] is True
    out = {a["element"]["text"]: a["outcome"] for a in al}
    assert out["Submit"] == "skipped_risky", "Submit is never operated"
    assert [a["reason"] for a in al if a["outcome"] == "skipped_input"].count("password field: credentials are never entered") == 1
    assert any("no input rule identifies this field" in (a["reason"] or "") for a in al if a["outcome"] == "skipped_input")
    # recorded in memory, traversal and the state table; the field's family does not change
    m = json.load(open(run.p("memory.json")))
    assert m["inputs"] and m["inputs"][0]["value"] == "ME-test-1" and r["inputs_typed"] == 1
    t = json.load(open(run.p("traversal.json")))
    assert t["settings"]["input_policy"]["rules"][0]["id"] == "demo-field" and t["inputs"]
    assert r["states"] == 2 and not any(s["status"] == "blocked_dialog" for s in ex.by_id.values())
    # the typed value is visible in the evidence; no Enter/newline was ever sent; About was still explored
    caps = [json.load(open(c)) for c in glob.glob(run.p("captures/C*.json"))]
    assert any(x["text"] == "You typed: ME-test-1" for c in caps for x in c["elements"])
    assert all("\n" not in v for _, _, v in e.typed) and "About" in {a["element"]["text"] for a in al}
    # text fields in dialogs are never typed into, whatever the policy
    ex2, r2, e2, run2 = go("g-dialogs", input_policy=policy({"enabled": True, "fields": [{"label": "name", "value": "ME-n"}]}))
    assert e2.typed == [] and any("inside a dialog" in (a["reason"] or "") for a in jl(run2, "actions/actions.jsonl"))
    # typing is opt-in on the CLI too
    d = tempfile.mkdtemp(dir=OUT); pp = os.path.join(OUT, "pol.json"); json.dump(POLICY, open(pp, "w"))
    rc, b = cli(["--runs-dir", d, "explore", "--engine", "simulated", "--scenario", "g-form", "--settle-seconds", "0", "--input-policy", pp])
    assert b["counts"]["inputs_typed"] == 1 and json.load(open(b["run_dir"] + "/manifest.json"))["exploration_settings"]["input_policy"]["enabled"]
    rc, b = cli(["--runs-dir", d, "explore", "--engine", "simulated", "--scenario", "g-form", "--settle-seconds", "0"])
    assert b["counts"]["inputs_typed"] == 0
    return {"typed": e.typed, "observed": res["observed_field_text"]}


def t_observe_type_step():
    pol = policy()
    def run_steps(steps, p=pol):
        e = GraphSimEngine("g-form"); e.open(PKG, ".Home")
        d = tempfile.mkdtemp(dir=OUT); run = RunDir(d, "o"); rec = Recorder(run, e, PKG, "simulated")
        return me_observe.run_steps(e, rec, PKG, steps, settle_s=0, input_policy=p), e
    r, e = run_steps(["type:Type something"])
    s = r["steps"][-1]
    assert s["status"] == "ok" and s["typed_ok"] and s["rule"] == "demo-field" and e.typed == [("HOME", "id/field", "ME-test-1")], s
    for step in ("type:Password", "type:Nickname", "type:Submit"):
        r2, e2 = run_steps([step])
        assert r2["steps"][-1]["status"] == "refused" and e2.typed == [], (step, r2["steps"][-1])
    r3, e3 = run_steps(["type:Type something"], p=None)
    assert r3["steps"][-1]["status"] == "refused" and e3.typed == []
    import ui_appium
    class Stub(ui_appium.AppiumUI):
        def __init__(self): pass
    for bad in ("hello\n", "é", "", "a" * 70, "x;y"):
        try:
            Stub().input_text({"bounds": [0, 0, 1, 1]}, bad); raise AssertionError(bad)
        except EngineError as ex:
            assert "refusing to type" in str(ex)
    return {}


# ---- Q2 dialogs (4.1) ------------------------------------------------------------------------------------------------------
def t_dialog_text_in_another_script_is_never_assumed_harmless():
    """Application independence: the safety wording is English. A dialog whose text is in another script (here Cyrillic and CJK) with an English-looking OK button is blocked and
    reported as language_unsupported instead of being judged by words that cannot match; Latin-script English text is judged as before."""
    from me_dfs import GraphExplorer
    def snap(txt):
        return {"elements": [{"text": txt, "desc": None, "interactive": False}], "window": {"kind": "dialog"}}
    obs = {"elements": [{"text": "OK", "desc": None, "clickable": True, "enabled": True, "editable": False}]}
    for txt in ("Удалить аккаунт навсегда?", "永久删除账户?", "حذف الحساب"):
        a = GraphExplorer._dialog_assess(object(), snap(txt), obs)
        assert a["supported"] is False and a["language_coverage"] == "unsupported" and "language_unsupported" in a["reason"], (txt, a)
    class X:
        _dialog_safe = staticmethod(lambda l, k: True)
    a = GraphExplorer._dialog_assess(X(), snap("Saved \u2013 100% done \u20ac5"), obs)
    assert a["supported"] is True, a
    return {}


def t_dialogs():
    ex, r, e, run = go("g-dialogs")
    al = jl(run, "actions/actions.jsonl")
    by = {}
    for a in al:
        by.setdefault(a["from"], []).append((a["element"]["text"], a["outcome"]))
    sts = {s["id"]: s for s in ex.by_id.values()}
    kinds = {sid: (s["window"]["kind"], (s["dialog"] or {}).get("supported")) for sid, s in sts.items()}
    # D1 understood: OK and Cancel are offered and operated; the others are blocked and recorded with their reasons
    supported = [sid for sid, (k, sup) in kinds.items() if sup is True]
    blocked = [sid for sid, (k, sup) in kinds.items() if sup is False]
    assert len(supported) == 1 and len(blocked) == 3, kinds
    assert {t for t, o in by[supported[0]] if o == "known_state"} >= {"OK", "Cancel"}
    taps = [c[1] for c in e.log if c[0] == "tap"]
    assert "Maybe" not in taps and "Whatever" not in taps and "Allow" not in taps and "Don't allow" not in taps
    assert taps.count("OK") == 1, "the OK of the understood dialog only; the consequential and form dialogs' OK buttons are never tapped"
    reasons = {b["reason"] for b in ex.blocked if b["where"] == "dialog"}
    assert len(reasons) == 3 and all(b["texts"] is not None for b in ex.blocked if b["where"] == "dialog"), reasons
    assert any("consequential" in x for x in reasons) and any("text field" in x for x in reasons) and any("no clearly understood" in x for x in reasons)
    assert all(sts[sid]["status"] == "blocked_dialog" for sid in blocked)
    assert all(a["outcome"] in ("skipped_dialog_unsupported", "skipped_input", "known_state", "new_state", "left_app") for a in al)
    # leaving a blocked dialog is BACK (a dismissal), never a choice; the run is reported partial because frontiers are blocked
    for sid in blocked:
        assert ("BACK", "known_state") in by[sid]
    assert r["blocked_frontiers"] >= 3 and r["exploration_complete"] is False
    left = [a for a in al if a["outcome"] == "left_app"]
    assert left and "permission dialog; not operated" in left[0]["reason"] and any(b["permission_dialog"] for b in ex.blocked)
    rc, b = cli(["--runs-dir", tempfile.mkdtemp(dir=OUT), "explore", "--engine", "simulated", "--scenario", "g-dialogs", "--settle-seconds", "0"])
    assert rc == 3 and b["status"] == "partial"
    return {"supported": len(supported), "blocked": len(blocked), "reasons": sorted(reasons)}


# ---- Q3 exploration memory (4.3) --------------------------------------------------------------------------------------------
def t_memory():
    ex, r, e, run = go("g-memory")
    m = json.load(open(run.p("memory.json")))
    assert m["schema"] == "me.memory/1" and m["final"] and m["order"] and m["counters"]["actions_attempted"] == r["actions_attempted"]
    al = jl(run, "actions/actions.jsonl")
    # visited states and available actions per state: every candidate of every state is in its table with a status
    home = m["states"]["S0001"]
    stat = {e2["label"]: (e2["status"], e2["outcome"], e2["effect"]) for e2 in home["actions"]}
    assert stat["Dead end"][0] == "done" and stat["Nothing"][0] == "done" and stat["Nothing"][2] == "none" and stat["Loop"][2] == "navigation"
    assert all(e2["status"] != "pending" for sid in m["states"] for e2 in m["states"][sid]["actions"]), "nothing is left pending after a complete run"
    # attempted, successful, failed and skipped actions reconcile with the action log
    tab = [e2 for sid in m["states"] for e2 in m["states"][sid]["actions"]]
    attempted = [e2 for e2 in tab if e2["aid"]]
    assert len(attempted) == r["actions_attempted"] == len([a for a in al if a["seq"] is not None])
    assert {e2["aid"] for e2 in attempted} == {a["id"] for a in al if a["seq"] is not None}
    # dead ends, ineffective actions, loops, parallel (repeated) transitions, backtracking history
    t = json.load(open(run.p("traversal.json")))
    assert {d["state"] for d in t["dead_ends"]} >= {"S0002"} and len(t["dead_ends"]) == 2
    assert [i["label"] for i in t["ineffective_actions"]] == ["Nothing"]
    assert any(ed.get("loop") for ed in t["edges"]) and t["parallel_actions"], t["parallel_actions"]
    assert any(x["event"] == "backtrack" for x in t["trace"]) and any(x["event"] == "transition" for x in t["trace"]) and t["counts"]["backtracks"] >= 3
    assert {"dead_ends", "ineffective_actions", "repeated_transitions", "retries", "frontier", "blocked_frontiers", "unresolved_coverage", "termination"} <= set(t)
    sts = {s["id"]: s["status"] for s in ex.by_id.values()}
    assert sts["S0002"] == "dead_end" and sts["S0001"] == "exhausted"
    # stop reasons and unresolved frontiers in the same log (scroll heuristic) and on interruption below
    ex2, r2, _, run2 = go("g-gap")
    t2 = json.load(open(run2.p("traversal.json")))
    assert t2["unresolved_coverage"][0]["stop"] == "stalled_discovery" and t2["completeness"] == "partial" and t2["termination"]["reason"] == "completed"
    # a repeated transition is detected when the same action is executed again from the same state
    ex3, e3, run3 = mk("g-basic")
    st = ex3.explore() and None
    first = next(e2 for e2 in ex3.tab["S0001"] if e2["label"] == "Alpha")
    first["status"] = "pending"
    ex3._frames_ref = [{"state": ex3.by_id["S0001"], "acts": [first], "i": 0}]
    ex3._act(ex3._frames_ref[0], first, 1)
    assert ex3.repeated and ex3.repeated[0]["count"] == 2 and ex3.summary()["repeated_transitions"] == 1
    return {"states": len(m["states"]), "actions": len(attempted), "dead_ends": len(t["dead_ends"]), "ineffective": len(t["ineffective_actions"])}


# ---- Q4 retries and BACK candidates (4.3, 4.4, 4.1) ----------------------------------------------------------------------------
def t_retries_and_back():
    class FlakyGoto(me_dfs.GraphExplorer):
        calls = 0
        def _goto(self, ref, cur, state_id):
            FlakyGoto.calls += 1
            return cur if FlakyGoto.calls == 1 else super()._goto(ref, cur, state_id)
    ex, r, e, run = go("g-basic", cls=FlakyGoto)
    entry = next(e2 for e2 in ex.tab["S0001"] if e2["label"] == "Row 09")
    assert entry["attempts"] == 2 and entry["status"] == "done" and entry["outcome"] == "new_state" and r["retries"] == 1, (entry["attempts"], r["retries"])
    ex2, r2, e2, run2 = go("g-basic", cls=FlakyGoto, max_retries=0)
    FlakyGoto.calls = 0
    ex2, r2, e2, run2 = go("g-basic", cls=FlakyGoto, max_retries=0)
    e0 = next(x for x in ex2.tab["S0001"] if x["label"] == "Row 09")
    assert e0["status"] == "failed" and e0["attempts"] == 1 and r2["retries"] == 0, "no retry when none is allowed"
    # a sent action is never repeated: a tap that fails after sending is recorded with unknown delivery and attempted once
    class FailTap(GraphSimEngine):
        n = 0
        def tap(self, element):
            if element.get("text") == "Beta":
                FailTap.n += 1
                raise EngineError("simulated failure after send")
            return super().tap(element)
    ex3, r3, e3, run3 = go("g-basic", engine=FailTap("g-basic"))
    beta = next(x for x in ex3.tab["S0001"] if x["label"] == "Beta")
    assert beta["status"] == "unknown_delivery" and beta["attempts"] == 1 and FailTap.n == 1, (beta, FailTap.n)
    assert any(f["label"] == "Beta" and f["status"] == "unknown_delivery" for f in json.load(open(run3.p("memory.json")))["frontier"]) and r3["frontier_needs_review"] == 1
    # BACK is a candidate action in every non-root screen and not at the root; it can be switched off
    ex4, r4, _, run4 = go("g-basic")
    backs = {sid for sid, tab in ex4.tab.items() if any(x["type"] == "back" for x in tab)}
    assert "S0001" not in backs and len(backs) == 5, backs
    ex5, r5, _, _ = go("g-basic", back_actions=False)
    assert not any(x["type"] == "back" for tab in ex5.tab.values() for x in tab) and r5["states"] == r4["states"]
    return {"retried_attempts": 2}


# ---- Q5 interruption and practical resumption (4.5) ---------------------------------------------------------------------------
class StopAt(GraphSimEngine):
    """Interrupts (KeyboardInterrupt) at the n-th tap of a given label; the tap is not delivered."""
    label, nth, seen = None, 1, 0
    def tap(self, element):
        if element.get("text") == self.label:
            StopAt.seen += 1
            if StopAt.seen == self.nth:
                raise KeyboardInterrupt()
        return super().tap(element)


def interrupt_run(label, scenario="g-basic"):
    StopAt.label, StopAt.seen = label, 0
    ex, e, run = mk(scenario, engine=StopAt(scenario))
    try:
        ex.explore(); raise AssertionError("expected an interruption")
    except KeyboardInterrupt:
        pass
    return ex, e, run


def resume_run(prev_run, scenario="g-basic", engine=None):
    d = tempfile.mkdtemp(dir=OUT); run = RunDir(d, "res")
    e = engine or GraphSimEngine(scenario)
    e.open(PKG, ".Home")
    ex = me_dfs.GraphExplorer(e, run, PKG, settle_s=0, recorder=Recorder(run, e, PKG, "simulated"), log=lambda m: None)
    ex.resume_from(prev_run.path)
    return ex, ex.explore(), e, run


def t_interruption_and_resume():
    full, rf, _, runf = go("g-basic")
    # interruption while the app is inside a nested screen: the frontier is preserved and the in-flight action is not blindly repeated
    ex, e, run = interrupt_run("To Gamma")
    m = json.load(open(run.p("memory.json")))
    assert m["termination"]["reason"] == "interrupted" and m["final"] and m["stack"] == ["S0001", "S0003"] or len(m["stack"]) == 2, m["stack"]
    fr = {(f["label"], f["status"]) for f in m["frontier"]}
    assert ("To Gamma", "unknown_delivery") in fr and any(s == "pending" for _, s in fr), fr
    assert any(a["outcome"] == "interrupted_unknown" for a in jl(run, "actions/actions.jsonl"))
    mem_hash = hashlib.sha256(open(run.p("memory.json"), "rb").read()).hexdigest()
    # resume with a freshly started app: validate the root, restore the context by replaying the verified navigation path, continue
    ex2, r2, e2, run2 = resume_run(run)
    t2 = json.load(open(run2.p("traversal.json")))
    assert t2["resume"]["status"] == "restored" and t2["resume"]["validated_root"] and t2["resume"]["replayed"] == 1 and t2["resume"]["from"] == os.path.basename(run.path)
    assert run2.path != run.path and hashlib.sha256(open(run.p("memory.json"), "rb").read()).hexdigest() == mem_hash, "the interrupted run is never modified"
    assert r2["termination"]["reason"] == "completed"
    taps = [c[1] for c in e2.log if c[0] == "tap"]
    assert taps.count("To Gamma") == 0, "the action with unknown delivery is not repeated blindly"
    assert taps[0] == "Beta", "the navigation path to the frontier was replayed first"
    done_before = {x["label"] for tab in ex.tab.values() for x in tab if x["status"] == "done" and x["type"] == "tap"}
    acted = {a["element"]["text"] for a in jl(run2, "actions/actions.jsonl") if a.get("type") == "tap" and a["seq"] is not None}
    assert not done_before & acted, ("actions already done before the interruption were attempted again", done_before & acted)
    assert r2["frontier_needs_review"] == 1 and t2["completeness"] == "partial"
    assert {f["label"] for f in t2["frontier"] if f["status"] == "unknown_delivery"} == {"To Gamma"}
    # states carried over keep their family keys: the union of both runs covers the uninterrupted graph except what needs review
    fam_full = {s["family"] for s in full.by_id.values()}
    fam_union = {s["family"] for s in ex.by_id.values()} | {s["family"] for s in ex2.by_id.values()}
    assert fam_union <= fam_full and len(fam_full - fam_union) == 1, (len(fam_full), len(fam_union))
    # context mismatch: the app is not where the memory says; nothing is tapped, the frontier is preserved
    class Elsewhere(GraphSimEngine):
        def open(self, package, activity):
            super().open(package, activity)
            self.stack = ["BETA"]
    ex3, r3, e3, run3 = resume_run(run, engine=Elsewhere("g-basic"))
    assert r3["termination"]["reason"] == "resume_context_mismatch" and not [c for c in e3.log if c[0] == "tap"], r3["termination"]
    assert json.load(open(run3.path + "/memory.json"))["frontier"], "the pending frontier is preserved"
    # a path that contains typing is not replayed
    m2 = json.load(open(run.p("memory.json")))
    m2["states"]["S0003"]["path"] = [{"type": "input", "key": "x", "ref": None, "to_family": m2["states"]["S0003"]["family"]}]
    fake = RunDir(tempfile.mkdtemp(dir=OUT), "fake"); json.dump(m2, open(fake.p("memory.json"), "w"))
    import shutil
    for sub in ("hierarchy", "screenshots"):
        shutil.copytree(run.p(sub), fake.p(sub), dirs_exist_ok=True)
    ex4, r4, e4, run4 = resume_run(fake)
    assert r4["termination"]["reason"] == "resume_failed" and "not replayed" in r4["termination"]["detail"] and not [c for c in e4.log if c[0] == "tap"]
    # an in-flight status left by a hard kill is treated as unknown delivery
    m3 = json.load(open(run.p("memory.json")))
    m3["states"]["S0001"]["actions"][0]["status"] = "in_flight"
    fake2 = RunDir(tempfile.mkdtemp(dir=OUT), "fake2"); json.dump(m3, open(fake2.p("memory.json"), "w"))
    for sid in m3["order"]:
        pass
    ex5 = me_dfs.GraphExplorer(GraphSimEngine("g-basic"), RunDir(tempfile.mkdtemp(dir=OUT), "x"), PKG, settle_s=0, recorder=Recorder(RunDir(tempfile.mkdtemp(dir=OUT), "y"), GraphSimEngine("g-basic"), PKG, "simulated"), log=lambda m: None)
    ex5.resume_from(fake2.path)
    ex5._resume["dir"] = run.path                                          # evidence files come from the real previous run
    ex5._load_memory()
    assert ex5.tab["S0001"][0]["status"] == "unknown_delivery"
    # another package's memory is refused; the CLI validates --resume
    try:
        bad = me_dfs.GraphExplorer(GraphSimEngine("g-basic"), RunDir(tempfile.mkdtemp(dir=OUT), "z"), "other.pkg", settle_s=0, recorder=Recorder(RunDir(tempfile.mkdtemp(dir=OUT), "w"), GraphSimEngine("g-basic"), "other.pkg", "simulated"), log=lambda m: None)
        bad.resume_from(run.path); raise AssertionError("accepted")
    except EngineError:
        pass
    d = tempfile.mkdtemp(dir=OUT)
    rc, b = cli(["--runs-dir", d, "explore", "--engine", "simulated", "--scenario", "g-basic", "--settle-seconds", "0", "--resume", run.path])
    assert rc in (0, 3) and json.load(open(b["run_dir"] + "/traversal.json"))["resume"]["status"] == "restored"
    rc, b = cli(["--runs-dir", d, "explore", "--engine", "simulated", "--settle-seconds", "0", "--resume", tempfile.mkdtemp(dir=OUT)])
    assert rc == 64
    return {"replayed": t2["resume"]["replayed"], "union_families": len(fam_union), "full_families": len(fam_full)}


def t_resume_limits_reported():
    """Cases where safe resumption is not implemented are reported with the specific limitation and a preserved frontier (not silently resumed)."""
    ex, e, run = interrupt_run("Row 09")
    m = json.load(open(run.p("memory.json")))
    assert any(f["label"] == "Row 09" and f["status"] == "unknown_delivery" for f in m["frontier"])
    ex2, r2, e2, run2 = resume_run(run)
    t = json.load(open(run2.p("traversal.json")))
    assert t["resume"]["status"] == "restored" and any(f["label"] == "Row 09" for f in t["frontier"]), "the unknown-delivery action stays on the frontier"
    doc = open(os.path.join(ROOT, "mobile-explorer/reference/graph-exploration.md")).read().lower()
    for kw in ("resum", "unknown delivery", "typing", "not replayed"):
        assert kw in doc, kw
    return {}


# ---- Q6 limits (4.4, 4.5) and the exit criterion --------------------------------------------------------------------------------
def t_limits():
    assert all(v is None for v in DEFAULT_BUDGET.values())
    ex, r, e, run = go("g-form", input_policy=policy())
    t = json.load(open(run.p("traversal.json")))
    assert t["budget"] == DEFAULT_BUDGET or all(v is None for v in t["budget"].values()), "an input policy or a dialog policy adds no exploration budget"
    assert t["settings"]["scroll_gesture_limit"] is None and t["settings"]["max_retries"] == 1
    ex2, r2, _, _ = go("g-basic", budget={"max_depth": 1})
    assert r2["max_depth_seen"] <= 1
    ex3, r3, _, _ = go("g-basic", budget={"max_actions": 3})
    assert r3["termination"]["reason"] == "budget_actions" and r3["actions_attempted"] == 3
    ex4, r4, _, _ = go("g-basic", budget={"max_states": 2})
    assert r4["termination"]["reason"] == "budget_states"
    clock = iter(range(0, 10000, 5))
    ex5, e5, run5 = mk("g-basic", budget={"max_seconds": 20}, clock=lambda: next(clock))
    r5 = ex5.explore()
    assert r5["termination"]["reason"] == "budget_time"
    m = json.load(open(run5.p("memory.json")))
    assert any(f["status"] == "pending" for f in m["frontier"]), "pending work is preserved when a limit ends the run"
    return {}


def t_reproducible_traversal():
    out = {}
    for sc, kw in (("g-basic", {}), ("g-memory", {}), ("g-form", {"input_policy": POLICY}), ("g-dialogs", {}), ("g-counter", {})):
        runs = []
        for _ in range(3):
            kws = dict(kw)
            if "input_policy" in kws:
                kws["input_policy"] = policy(kws["input_policy"])
            ex, r, e, run = go(sc, **kws)
            assert r["termination"]["reason"] == "completed", (sc, r["termination"])
            runs.append(run.path)
        c = me_graph.compare(runs)
        assert c["all_identical"] and len(set(c["families"])) == 1 and len(set(c["edges"])) == 1, (sc, c)
        tr = [json.load(open(p + "/traversal.json")) for p in runs]
        assert len({json.dumps(t["counts"]["outcomes"], sort_keys=True) for t in tr}) == 1 and len({t["backtracks"] for t in tr}) == 1
        out[sc] = {"families": c["families"][0], "edges": c["edges"][0], "backtracks": tr[0]["backtracks"]}
    # a cyclic graph terminates (loop edges recorded, no endless navigation)
    ex, r, _, run = go("g-memory")
    assert any(ed.get("loop") for ed in json.load(open(run.path + "/traversal.json"))["edges"]) and r["termination"]["reason"] == "completed"
    return out


# ---- mutation checks for the new requirements -----------------------------------------------------------------------------------
def t_mutations():
    import types
    caught = {}
    src_in = open(os.path.join(SCRIPTS, "me_input.py")).read()
    old = '        if SENSITIVE_RE.search(label) or SENSITIVE_RE.search(el.get("resource_id", "")):'
    mod = types.ModuleType("m_in"); exec(compile(src_in.replace(old, "        if False:", 1), "m_in", "exec"), mod.__dict__)
    caught["sensitive_label_check_removed"] = mod.InputPolicy({"enabled": True, "fields": [{"label": ".*", "value": "ME-a"}]}).decide({"resource_id": "id/x", "desc": "Password"})[0] == "type"
    src = open(os.path.join(SCRIPTS, "me_dfs.py")).read()
    muts = {"dialog_always_supported": ('        if DESTRUCTIVE.search(body) or RISKY.search(body) or DIALOG_CONSEQUENTIAL.search(body):', "        if False:"),
            "retry_resends": ('                self.engine.tap(el)\n            rec["t_end"]', '                self.engine.tap(el); self.engine.tap(el)\n            rec["t_end"]'),
            "inflight_not_marked": ('            entry["status"] = "in_flight"\n', '            pass\n')}
    for name, (o, n) in muts.items():
        assert o in src, name
        m = types.ModuleType("m_dfs"); exec(compile(src.replace(o, n, 1), "m_dfs", "exec"), m.__dict__)
        try:
            if name == "dialog_always_supported":
                ex, r, e, run = go("g-dialogs", cls=m.GraphExplorer)
                caught[name] = e.log.count(("tap", "OK")) > 1
            elif name == "retry_resends":
                ex, r, e, run = go("g-basic", cls=m.GraphExplorer)
                caught[name] = e.log.count(("tap", "Alpha")) > 1
            else:
                StopAt.label, StopAt.seen = "To Gamma", 0
                ex, e, run = mk("g-basic", engine=StopAt("g-basic"), cls=m.GraphExplorer)
                try:
                    ex.explore()
                except KeyboardInterrupt:
                    pass
                mm = json.load(open(run.p("memory.json")))
                caught[name] = not any(f["label"] == "To Gamma" and f["status"] == "unknown_delivery" for f in mm["frontier"])
        except Exception:
            caught[name] = True
    assert all(caught.values()), caught
    return caught


def t_menu_and_action_types():
    """4.1: opening menus (overflow popup), tapping controls, scrolling, back, text input and dialogs all appear as candidate action types."""
    ex, r, e, run = go("g-menu", deny_pattern="contact")
    kinds = {sid: s["window"]["kind"] for sid, s in ex.by_id.items()}
    assert "popup_menu" in kinds.values(), kinds
    al = jl(run, "actions/actions.jsonl")
    out = {a["element"]["text"]: a["outcome"] for a in al}
    assert out["More options"] == "new_state" and out["Settings"] == "new_state" and out["Contact"] == "skipped_destructive" and out["Profile"] == "new_state", out
    assert ("tap", "Contact") not in e.log
    types = set()
    for sc, kw in (("g-menu", {}), ("g-basic", {}), ("g-form", {"input_policy": policy()}), ("g-dialogs", {})):
        x, rr, ee, rn = go(sc, **kw)
        types |= {t["type"] for tab in x.tab.values() for t in tab}
        if sc == "g-basic":
            assert rr["scroll_gestures"] > 0
    assert {"tap", "input", "back"} <= types, types
    return {"action_types": sorted(types) + ["scroll"]}


TESTS = [("Q0 candidate action types: tap, menu, scroll, back, input, dialog", t_menu_and_action_types),
         ("Q1 text input policy: allow-list, synthetic values, sensitive/password/ambiguous refused, off by default", t_input_policy_validation),
         ("Q2 text input in exploration: typed once, recorded (field, rule, attempt, observed result), nothing submitted, never in dialogs", t_input_exploration),
         ("Q3 observe type step uses the same policy; the engine refuses non-synthetic values", t_observe_type_step),
         ("Q4 supported dialogs operated; ambiguous, consequential, form and permission dialogs blocked and reported", t_dialogs),
         ("Q4b dialog text in another script is blocked as language_unsupported, never assumed harmless", t_dialog_text_in_another_script_is_never_assumed_harmless),
         ("Q5 exploration memory: states, per-state action tables, attempted/successful/failed/skipped, dead ends, loops, ineffective, repeated, stop reasons", t_memory),
         ("Q6 bounded retries (positioning only), no resend of a sent action, BACK candidates", t_retries_and_back),
         ("Q7 interruption keeps the frontier; resumption validates root, replays the verified path, never repeats unknown-delivery actions", t_interruption_and_resume),
         ("Q8 resumption limitations reported with a preserved frontier", t_resume_limits_reported),
         ("Q9 limits: defaults uncapped, optional limits retained, pending work preserved", t_limits),
         ("Q10 exit criterion: reproducible traversal of controlled graphs, transitions and backtracking, no loops", t_reproducible_traversal),
         ("Q11 mutation checks for input, dialog, retry and in-flight rules", t_mutations)]

if __name__ == "__main__":
    for name, fn in TESTS:
        record(name, fn)
    json.dump({"results": RESULTS}, open(os.path.join(OUT, "results.json"), "w"), indent=1)
    ok = sum(1 for r in RESULTS if r["passed"]); bad = len(RESULTS) - ok
    print(f"\nSUMMARY: {ok} passed, {bad} failed (evidence: {OUT})")
    sys.exit(0 if bad == 0 else 1)
