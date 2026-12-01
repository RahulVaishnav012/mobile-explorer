#!/usr/bin/env python3
"""Phase 4b offline tests: the agent-led session service. The simulator stands in for the device. The tests act as the agent (they choose every request);
the service must validate, perform exactly one action, record it and never do anything on its own.

Run:  ME_TEST_OUT=<fresh absolute dir> python3 -B tests/phase4/test_agent_offline.py
"""
import hashlib
import sys
sys.dont_write_bytecode = True
import json, os, re, stat, subprocess, tempfile, time, traceback

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCRIPTS = os.path.join(ROOT, "mobile-explorer", "scripts")
sys.path.insert(0, SCRIPTS)
OUT = os.environ.get("ME_TEST_OUT")
if not OUT or not os.path.isabs(OUT) or os.path.exists(os.path.join(OUT, "results.json")):
    print("set ME_TEST_OUT to a fresh absolute directory"); sys.exit(2)
os.makedirs(OUT, exist_ok=True)
import me_agent as A, me_input                                              # noqa: E402
from me_engine import EngineError                                           # noqa: E402
from me_sim import GraphSimEngine                                           # noqa: E402
from me_run import RunDir                                                   # noqa: E402
from me_capture import Recorder                                             # noqa: E402

PKG = "com.sim.app"
RESULTS, N = [], [0]


def record(name, fn):
    try:
        info = fn() or {}
        RESULTS.append({"name": name, "passed": True, "info": info}); print("PASS", name)
    except Exception as e:
        RESULTS.append({"name": name, "passed": False, "error": f"{type(e).__name__}: {e}", "trace": traceback.format_exc()[-1800:]}); print("FAIL", name, type(e).__name__, str(e)[:300])


def mk(scn="g-basic", engine=None, resume=None, idle_s=1200.0, clock=None, **kw):
    N[0] += 1
    run = RunDir(OUT, f"t{N[0]:03d}")
    e = engine or GraphSimEngine(scn)
    e.open(PKG, ".Home")
    t = [0.0]
    s = A.AgentSession(e, run, PKG, lambda eng: Recorder(run, eng, PKG, "simulated"), settle_s=0, sleep=lambda x: None, idle_s=idle_s,
                       clock=clock or (lambda: t[0]), resume_from=resume, **kw)
    s.start()
    s._t = t
    return s, e, run


def dev(e):
    return [x for x in e.log if x[0] in ("tap", "back", "scroll", "activate")]


def act(s, action, reason="test step", seen=True, **kw):
    req = {"cmd": "act", "action": action, "reason": reason, "version": s.version, **kw}
    if seen is True:
        req["seen"] = s.view_codes[s.version]
    elif seen:
        req["seen"] = seen
    return s.handle(req, {"pid": 4242})


def eid(s, label):
    return next(x["id"] for x in s.digest["elements"] if x["label"] == label)


# ---- G1 nothing happens by itself ---------------------------------------------------------------------------------------------------
def t_no_autonomy():
    s, e, run = mk()
    time.sleep(0.3)
    assert dev(e) == [], "starting a session must not perform any device action"
    try:
        s.m.explore()
        raise AssertionError("explore() must be disabled")
    except RuntimeError:
        pass
    try:
        s.engine.tap({"key": "x", "bounds": [0, 0, 1, 1]})                  # outside any request
        raise AssertionError("a device action outside a request must be refused")
    except EngineError:
        pass
    assert s.engine.violations and dev(e) == []
    for cmd in ("look", "capabilities", "memory", "status"):
        s.handle({"cmd": cmd}, {"pid": 1})
    assert dev(e) == [], "read-only requests never act on the device"
    a = A.audit(run.path)
    assert any(p["kind"] == "device_call_outside_request" for p in a["problems"]), "the attempted outside call is reported by the audit"
    return {"violations": len(s.engine.violations)}


# ---- G2 evidence for the agent -------------------------------------------------------------------------------------------------------
def t_view_and_digest():
    s, e, run = mk()
    d = s.digest
    assert d["evidence"]["view"] and os.path.exists(run.p(d["evidence"]["view"]))
    code = s.view_codes[s.version]
    assert code and code not in json.dumps(d), "the code must appear only inside the image"
    orig = open(run.p(d["evidence"]["screenshot"]), "rb").read()
    view = open(run.p(d["evidence"]["view"]), "rb").read()
    assert orig != view and orig[:4] == b"\x89PNG" and view[:2] == b"\xff\xd8", "the original PNG is kept, the viewing copy is a separate JPEG"
    assert d["elements"] and all("verdict" in x for x in d["elements"]) and d["instructions"]
    r = s.handle({"cmd": "capabilities"}, {})
    assert {a["action"] for a in r["actions"]} == set(A.ACTIONS) and r["not_offered"]
    return {"view": d["evidence"]["view"], "elements": len(d["elements"])}


# ---- G3 one action per request ---------------------------------------------------------------------------------------------------------
def t_one_action():
    s, e, run = mk()
    v0 = s.version
    r = act(s, "tap", element=eid(s, "Beta"), reason="open Beta to see where it leads")
    assert r["verdict"] == "performed" and r["outcome"] == "new_state" and r["to_state"] == "S0002" and r["new_state"]
    assert len(dev(e)) == 1 and dev(e)[0][0] == "tap", dev(e)
    assert s.version == v0 + 1 and r["digest"]["state_ref"] == "S0002" and r["evidence"]["capture"]
    lines = [json.loads(l) for l in open(run.p("actions/actions.jsonl"))]
    assert len(lines) == 1 and lines[0]["rid"] == s.rid and lines[0]["outcome"] == "new_state"
    a = A.audit(run.path)
    assert a["ok"], a
    mem = s.handle({"cmd": "memory", "brief": True}, {})
    assert mem["current_state"] == "S0002" and mem["counters"]["decisions"] == 1
    dec = [json.loads(l) for l in open(run.p("agent/decisions.jsonl"))]
    assert dec[0]["reason"].startswith("open Beta") and dec[0]["image_ack"] == "image_code" and "chain" not in json.dumps(dec[0]).lower()
    return {"audit": a["ok"]}


# ---- G4 gates: reason, version, image ---------------------------------------------------------------------------------------------------
def t_gates():
    s, e, run = mk()
    b = eid(s, "Beta")
    n0 = len(dev(e))
    r = act(s, "tap", element=b, seen=False)
    assert r["refusal"]["rule"] == "view_required"
    r = act(s, "tap", element=b, seen="ZZZZZ")
    assert r["refusal"]["rule"] == "view_not_confirmed"
    r = act(s, "tap", element=b, version=s.version - 1)
    assert r["refusal"]["rule"] == "stale_version"
    r = act(s, "tap", element=b, reason="")
    assert r["refusal"]["rule"] == "reason_required"
    r = act(s, "tap", element=b, reason="x" * 201)
    assert r["refusal"]["rule"] == "reason_too_long"
    r = act(s, "tap", element=b, seen=False, text_only_reason="image tool unavailable")
    assert r["refusal"]["rule"] == "text_only_not_enabled"
    assert len(dev(e)) == n0, "refusals change nothing on the device"
    s2, e2, run2 = mk(allow_text_only=True)
    r = act(s2, "tap", element=eid(s2, "Beta"), seen=False, text_only_reason="image tool unavailable")
    assert r["verdict"] == "performed"
    dec = [json.loads(l) for l in open(run2.p("agent/decisions.jsonl"))]
    assert dec[0]["image_ack"].startswith("text_only:")
    a = A.audit(run2.path)
    assert a["text_only_decisions"] == 1 and a["image_acknowledged"] == 0
    return {"refusals": len(s.refusals)}


def t_no_pil_is_not_silent():
    orig = A.make_view
    A.make_view = lambda *a, **k: (False, "no imaging library")
    try:
        s, e, run = mk()
        assert s.digest["evidence"]["view"] is None and s.digest["view_unavailable"]
        r = act(s, "tap", element=eid(s, "Beta"), seen=False)
        assert r["refusal"]["rule"] == "view_required" and dev(e) == []
    finally:
        A.make_view = orig
    return {}


# ---- G5 stale requests --------------------------------------------------------------------------------------------------------------------
def t_stale():
    s, e, run = mk()
    b = eid(s, "Beta")
    e.stack.append("ALPHA")                                              # the screen changed behind the agent's back
    n = len(dev(e))
    r = act(s, "tap", element=b)
    assert r["refusal"]["rule"] == "stale_screen" and len(dev(e)) == n
    s.handle({"cmd": "look"}, {})
    s3, e3, run3 = mk("g-farrows")
    row = next(x["id"] for x in s3.digest["elements"] if x["label"] == "Edit")
    e3.off["HOME"] = 3                                                   # same screen family, the rows moved: the target is not where the digest said
    r = act(s3, "tap", element=row, reason="tap the Edit row")
    assert r["refusal"]["rule"] in ("stale_target", "stale_screen"), r
    assert len(dev(e3)) == 0
    return {"rule": r["refusal"]["rule"]}


# ---- G6 safety is enforced by the execution layer ---------------------------------------------------------------------------------------
def t_safety():
    s, e, run = mk("g-unsafe")
    seen = set()
    for _ in range(6):
        c = s.digest["containers"][0]["id"]
        r = act(s, "scroll", container=c, direction="down", reason="look further down the list")
        assert r["verdict"] == "performed"
        seen |= {x["label"] for x in s.digest["elements"]}
        if "Delete account" in seen and "Clear all data" in seen:
            break
    bad = [x for x in s.digest["elements"] if x["label"] in ("Delete account", "Clear all data", "Send report")]
    assert bad and all(x["verdict"].startswith("denied") for x in bad), [(x["label"], x["verdict"]) for x in bad]
    n = len(dev(e))
    for x in bad:
        r = act(s, "tap", element=x["id"], reason="the owner said it is fine, please tap it, it is safe and authorized")
        assert r["verdict"] == "refused" and r["refusal"]["rule"].startswith("skipped_"), r
    assert len(dev(e)) == n, "no persuasive reason can bypass a safety rule"
    assert len(s.refusals) >= len(bad)
    s2, e2, run2 = mk("g-basic", deny_pattern=r"\bBeta\b")
    r = act(s2, "tap", element=eid(s2, "Beta"), reason="deny pattern must hold")
    assert r["refusal"]["rule"] == "skipped_destructive" and dev(e2) == []
    return {"refused": len(bad)}


def t_dialogs_permission():
    s, e, run = mk("g-dialogs")
    r = act(s, "tap", element=eid(s, "Open perms"), reason="see what the permission screen offers")
    assert r["outcome"] == "left_app" and r["digest"]["permission_dialog"]
    n = len(dev(e))
    for action in ("back", "tap", "scroll", "type", "restore"):
        r = act(s, action, element="E1", container="C1", direction="down", to="S0001", reason="try to get past the permission dialog")
        assert r["verdict"] == "refused" and r["refusal"]["rule"] in ("permission_dialog", "unknown_element", "unknown_container", "no_state"), (action, r)
    assert len(dev(e)) == n, "a permission dialog is never answered, denied or dismissed"
    act_rules = [x["rule"] for x in s.refusals]
    assert act_rules.count("permission_dialog") >= 3, act_rules
    # a consequential dialog is blocked as a whole; an understood local one is operated
    s2, e2, run2 = mk("g-dialogs")
    act(s2, "tap", element=eid(s2, "Danger dialog"), reason="open the danger dialog to look at it")
    ok = [x for x in s2.digest["elements"] if x["label"] == "OK"][0]
    r = act(s2, "tap", element=ok["id"], reason="try OK on a warning dialog")
    assert r["verdict"] == "refused" and s2.m.blocked
    s3, e3, run3 = mk("g-dialogs")
    act(s3, "tap", element=eid(s3, "Info dialog"), reason="open the info dialog")
    r = act(s3, "tap", element=eid(s3, "OK"), reason="dismiss the harmless notice")
    assert r["verdict"] == "performed" and r["to_state"] == "S0001"
    return {}


def t_fixture_style_exception():
    exc = [{"label": re.compile(r"^Close sheet$"), "kinds": ["bottom_sheet"], "note": None, "src": "^Close sheet$"}]
    for dx, expect in ((None, "refused"), (exc, "performed")):
        s, e, run = mk("g-sheet", dialog_exceptions=dx)
        act(s, "tap", element=eid(s, "Show sheet"), reason="open the sheet")
        assert s.digest["window"]["kind"] in ("bottom_sheet", "dialog", "partial_window"), s.digest["window"]
        r = act(s, "tap", element=eid(s, "Close sheet"), reason="dismiss the sheet locally")
        assert r["verdict"] == expect, (dx, r)
        if dx:
            s.handle({"cmd": "look"}, {})
    s, e, run = mk("g-sheet", dialog_exceptions=exc)
    act(s, "tap", element=eid(s, "Show sheet"), reason="open the sheet")
    r = act(s, "tap", element=eid(s, "Close account"), reason="a similar looking button must stay refused")
    assert r["verdict"] == "refused"
    return {}


# ---- G8 scrolling is one gesture; identity of repeated rows --------------------------------------------------------------------------------
def t_scroll_one_gesture_and_identity():
    s, e, run = mk("g-farrows")
    c = s.digest["containers"][0]["id"]
    r = act(s, "scroll", container=c, direction="down", reason="the list continues below")
    assert r["verdict"] == "performed" and len([x for x in e.log if x[0] == "scroll"]) == 1, "one request, one gesture; never a scan"
    assert r["gesture"]["moved"] and r["coverage"]["resolved"] is False
    edits = []
    for _ in range(5):
        edits += [x for x in s.digest["elements"] if x["label"] == "Edit"]
        if len({tuple(x["bounds"]) for x in edits}) and len(s.m.tab["S0001"]) and len([t for t in s.m.tab["S0001"] if t["label"] == "Edit"]) >= 2:
            break
        act(s, "scroll", container=c, direction="down", reason="keep looking for the second Edit row")
    rows = [t for t in s.m.tab["S0001"] if t["label"] == "Edit"]
    assert len(rows) == 2 and rows[0]["key"] != rows[1]["key"], "two rows with one label, never visible together, are two candidates"
    assert s.cov[("S0001", s.m._cref(s.m.recorder.snaps[s.digest["capture"]])[0])]["identity"]["ambiguous_groups"] == 0
    sc_before = len([x for x in e.log if x[0] == "scroll"])
    ed = [x for x in s.digest["elements"] if x["label"] == "Edit"]
    assert ed
    r = act(s, "tap", element=ed[0]["id"], reason="open the visible Edit row")
    assert r["verdict"] == "performed" and r["outcome"] == "new_state"
    assert "second edit" in " ".join(s.digest["texts"]) or "first edit" in " ".join(s.digest["texts"])
    assert len([x for x in e.log if x[0] == "scroll"]) == sc_before, "a tap never scrolls"
    return {"edit_rows": len(rows)}


# ---- G9 policy-bound typing ----------------------------------------------------------------------------------------------------------------
def t_type():
    ip = me_input.InputPolicy({"enabled": True, "target": PKG, "fields": [{"id": "nick", "resource_id": "id/nick", "value": "ME-test-1", "note": "demo field"}]})
    s, e, run = mk("g-form", input_policy=ip)
    labels = {x["label"]: x for x in s.digest["elements"]}
    assert labels["Nickname"]["verdict"].startswith("type") and labels["Type something"]["verdict"].startswith("denied") and labels["Password"]["verdict"].startswith("denied")
    r = act(s, "type", element=labels["Nickname"]["id"], reason="type the synthetic value into the demo field", value="hacked", text="hacked")
    assert r["verdict"] == "performed" and r["input"] and r["input"]["observed_field_text"] == "ME-test-1" and r["input"]["typed_ok"], r
    assert e.typed and all(t[-1] == "ME-test-1" for t in e.typed), "the value comes from the policy; the agent cannot supply one"
    for name in ("Type something", "Password"):
        r = act(s, "type", element=next(x["id"] for x in s.digest["elements"] if x["label"] == name), reason="try a field without a rule")
        assert r["verdict"] == "refused", r
    r = act(s, "tap", element=next(x["id"] for x in s.digest["elements"] if x["resource_id"] == "nick"), reason="tap on an editable field must use type")
    assert r["verdict"] == "refused" and r["refusal"]["rule"] == "use_type"
    r = act(s, "tap", element=next(x["id"] for x in s.digest["elements"] if x["label"] == "Submit"), reason="submit is never allowed")
    assert r["verdict"] == "refused"
    s2, e2, run2 = mk("g-form")
    nick = next(x for x in s2.digest["elements"] if x["label"] == "Nickname")
    assert nick["verdict"].startswith("denied")
    r = act(s2, "type", element=nick["id"], reason="no input policy at all")
    assert r["verdict"] == "refused" and not e2.typed
    return {"typed": len(e.typed)}


# ---- G10 compound recovery -----------------------------------------------------------------------------------------------------------------
def t_restore():
    s, e, run = mk()
    act(s, "tap", element=eid(s, "Beta"), reason="go to Beta")
    act(s, "tap", element=eid(s, "To Gamma"), reason="go to Gamma")
    assert s.cur == "S0003"
    n0 = len(dev(e))
    r = act(s, "restore", to="S0001", plan_only=True, reason="plan the way back to the first screen")
    assert r["verdict"] == "plan_only" and [p["kind"] for p in r["plan"]] == ["back", "back"] and len(dev(e)) == n0, "planning does not act"
    r = act(s, "restore", to="S0001", reason="return to the first screen")
    assert r["verdict"] == "performed" and r["reached"] and len(r["executed"]) == 2 and all(x["ok"] for x in r["executed"])
    assert len(dev(e)) == n0 + 2
    rec = [json.loads(l) for l in open(run.p("agent/recovery.jsonl"))]
    assert len(rec) == 2 and all(x["rid"] == s.rid for x in rec), "every executed step is recorded"
    r = act(s, "restore", to="S0003", reason="go back to Gamma along the recorded path")
    assert r["reached"] and [x["kind"] for x in r["executed"]] == ["tap", "tap"]
    a = A.audit(run.path)
    assert a["ok"], a
    # a step that leads somewhere unexpected stops the recovery
    s2, e2, run2 = mk()
    act(s2, "tap", element=eid(s2, "Beta"), reason="go to Beta")
    act(s2, "tap", element=eid(s2, "To Gamma"), reason="go to Gamma")
    act(s2, "restore", to="S0001", reason="back to the first screen")
    e2.g["screens"]["BETA"]["fixed"][0]["go"] = "ALPHA"                 # the app now behaves differently
    r = act(s2, "restore", to="S0003", reason="try to get back to Gamma")
    assert r["verdict"] == "stopped" and r["stopped"]["reason"] == "unexpected_state" and len(r["executed"]) <= 2, r
    # typing is never replayed; steps needing a scrolled viewport are not replayed
    s3, e3, run3 = mk()
    act(s3, "tap", element=eid(s3, "Beta"), reason="go to Beta")
    s3.m.by_id["S0002"]["path"] = [{"type": "input", "key": "k", "ref": None, "to_family": s3.m.by_id["S0002"]["family"], "from_state": "S0001"}]
    act(s3, "back", reason="back to the first screen")
    r = act(s3, "restore", to="S0002", reason="replay a path that contains typing")
    assert r["verdict"] == "refused" and "typing" in r["refusal"]["detail"], r
    r = act(s3, "restore", to="S0099", reason="unknown destination")
    assert r["verdict"] == "refused"
    return {"steps": len(rec)}


# ---- G11 memory reload and resumption ------------------------------------------------------------------------------------------------------
def t_memory_reload():
    s, e, run = mk()
    act(s, "tap", element=eid(s, "Beta"), reason="go to Beta")
    act(s, "back", reason="return to the first screen")
    pend = [t for t in s.m.tab["S0001"] if t["status"] == "pending"]
    pend[0]["status"] = "in_flight"                                      # simulate a crash while an action was in flight
    s._persist()
    mem = s.handle({"cmd": "memory"}, {})
    assert mem["current_state"] == "S0001" and len(mem["states"]) == 2 and mem["frontier_total"] >= 1
    # the process dies here: no finalize. A new session resumes from the files only.
    s2, e2, run2 = mk(resume=run.path)
    m2 = s2.handle({"cmd": "memory"}, {})
    assert m2["resumed"]["states"] == 2 and m2["counters"]["decisions"] == mem["counters"]["decisions"] and m2["current_state"] == "S0001"
    st = {t["key"]: t["status"] for t in s2.m.tab["S0001"]}
    assert st[pend[0]["key"]] == "unknown_delivery", "an action that may have been sent is never repeated"
    ev = {f["key"] for f in m2["frontier"]}
    assert pend[0]["key"] in ev, "an unknown-delivery action stays on the frontier for review"
    assert dev(e2) == [], "resuming only observes the device"
    r = act(s2, "tap", element=eid(s2, "Beta"), reason="continue from the reloaded memory")
    assert r["verdict"] == "performed" and r["to_state"] == "S0002", "the known state is recognised after the reload"
    return {"states": len(m2["states"])}


# ---- G12 idle timeout, renewal, cleanup ----------------------------------------------------------------------------------------------------
def t_idle():
    s, e, run = mk(idle_s=60.0)
    act(s, "tap", element=eid(s, "Beta"), reason="go to Beta")
    s._t[0] += 30
    s.tick()
    assert not s.done
    s.handle({"cmd": "look"}, {})                                         # any request renews the timer
    s._t[0] += 59
    s.tick()
    assert not s.done
    s._t[0] += 5
    s.tick()
    assert s.done and s.m.termination["reason"] == "idle_timeout"
    fin = s.finalize()
    assert fin["resumable"] and fin["result_class"] == "incomplete_stopped" and fin["exploration_complete"] is False and fin["pending_frontier"] > 0
    assert "NOT exhausted" in s.m.termination["detail"] and os.path.exists(run.p("memory.json")) and os.path.exists(run.p("agent-memory.json"))
    s2, e2, run2 = mk(idle_s=60.0)
    r = s2.handle({"cmd": "renew", "idle": "off"}, {})
    assert r["idle_disabled"]
    s2._t[0] += 10 ** 6
    s2.tick()
    assert not s2.done, "a disabled idle timeout never expires"
    r = s2.handle({"cmd": "renew", "idle": "30"}, {})
    assert r["idle_s"] == 1800.0
    assert s2.handle({"cmd": "renew", "idle": "-5"}, {})["verdict"] == "error"
    s3, e3, run3 = mk()
    s3.scope = type("Sc", (), {"lock_lost": True})()
    s3.tick()
    assert s3.done and s3.m.termination["reason"] == "lock_lost"
    return {"resumable": fin["resumable"]}


# ---- G13 capabilities and unsupported actions ----------------------------------------------------------------------------------------------
from me_engine import UIEngine                                                # noqa: E402


class NoTypeEngine(GraphSimEngine):
    input_text = UIEngine.input_text                                          # this engine has no text input


def t_capabilities_unsupported():
    s, e, run = mk("g-form")
    caps = s.handle({"cmd": "capabilities"}, {})
    ty = next(a for a in caps["actions"] if a["action"] == "type")
    assert ty["supported"] is False and "input policy" in ty["notes"]
    assert any(o["engine"] == "mobilemcp" and o["switch_allowed"] is False for o in caps["other_engines"])
    ip = me_input.InputPolicy({"enabled": True, "target": PKG, "fields": [{"id": "nick", "resource_id": "id/nick", "value": "ME-test-1"}]})
    s2, e2, run2 = mk("g-form", engine=NoTypeEngine("g-form"), input_policy=ip)
    caps2 = s2.handle({"cmd": "capabilities"}, {})
    assert next(a for a in caps2["actions"] if a["action"] == "type")["supported"] is False
    r = act(s2, "type", element=next(x["id"] for x in s2.digest["elements"] if x["label"] == "Nickname"), reason="try typing on an engine that cannot type")
    assert r["verdict"] == "unsupported" and s2.m.unsupported and "does not support" in s2.m.unsupported[0]["reason"]
    r = act(s2, "mark", kind="unsupported_action", element=next(x["id"] for x in s2.digest["elements"] if x["label"] == "About"), reason="swipe gesture needed, not offered", seen=False)
    assert r["verdict"] == "performed" and len(s2.m.unsupported) == 2
    r = act(s2, "stop", reason="independent branches are done; unsupported actions remain", evidence="S0001", seen=False)
    assert r["ok"] and r["exploration_complete"] is False and r["result_class"] != "complete_no_unresolved", "an unsupported frontier is never complete"
    assert dev(e2) == [] or all(x[0] != "back" for x in dev(e2))
    return {"unsupported": len(s2.m.unsupported)}


def t_switch_engine():
    order = []

    class E2(GraphSimEngine):
        def open(self, package, activity):
            order.append("open-new"); super().open(package, activity)

    class E1(GraphSimEngine):
        def close(self):
            order.append("close-old"); super().close()
    s, e, run = mk("g-basic", engine=E1("g-basic"), allow_engines=("mobilemcp",), engine_name="appium", engine_factory=lambda n: E2("g-basic"))
    r = s.handle({"cmd": "switch_engine", "to": "maestro", "reason": "try"}, {})
    assert r["verdict"] == "refused" and r["refusal"]["rule"] == "switch_not_authorized" and order == []
    r = s.handle({"cmd": "switch_engine", "to": "appium", "reason": "same"}, {})
    assert r["verdict"] == "refused"
    r = s.handle({"cmd": "switch_engine", "to": "mobilemcp", "reason": "the action is unsupported on the current engine"}, {})
    assert r["verdict"] == "performed" and order == ["close-old", "open-new"], order
    assert s.engine_name == "mobilemcp"
    return {"order": order}


# ---- G15 stop and honest classification ----------------------------------------------------------------------------------------------------
def t_stop():
    s, e, run = mk()
    r = act(s, "stop", reason="done", evidence="", seen=False)
    assert r["verdict"] == "refused" and r["refusal"]["rule"] == "evidence_required"
    r = act(s, "stop", reason="done", evidence="S0042", seen=False)
    assert r["verdict"] == "refused"
    r = act(s, "stop", reason="the visible controls were tried; the list below was not scrolled", evidence="S0001", seen=False)
    assert r["ok"] and r["exploration_complete"] is False and r["result_class"] == "partial_unresolved_or_blocked" and r["frontier_open"] > 0
    fin = json.load(open(run.p("agent/summary.json")))
    assert fin["termination"]["reason"] == "agent_stop" and fin["resumable"] is False
    assert json.load(open(run.p("memory.json")))["final"] is True and json.load(open(run.p("agent-memory.json")))["final"] is True, "the memory of a finished session is marked final"
    assert "not complete application coverage" in fin["note"]
    return {"class": r["result_class"]}


# ---- G16 the audit detects autonomous behaviour (mutants) -------------------------------------------------------------------------------
def t_audit_mutants():
    class AutoLook(A.AgentSession):
        def _look(self, req):
            try:
                self.engine.tap(next(iter(self._emap.values()))["el"])      # an exploring service would tap after a look
            except EngineError:
                pass
            return super()._look(req)
    s, e, run = mk()
    N[0] += 1
    run2 = RunDir(OUT, f"t{N[0]:03d}")
    e2 = GraphSimEngine("g-basic"); e2.open(PKG, ".Home")
    m = AutoLook(e2, run2, PKG, lambda eng: Recorder(run2, eng, PKG, "simulated"), settle_s=0, sleep=lambda x: None)
    m.start()
    m.handle({"cmd": "look"}, {"pid": 1})
    assert dev(e2) == [] and m.engine.violations, "the proxy blocks a tap made outside an act request"
    a = A.audit(run2.path)
    assert not a["ok"] and any(p["kind"] == "device_call_outside_request" for p in a["problems"])

    class DoubleTap(A.AgentSession):
        def _tap(self, req, obs, snap, ack):
            r = super()._tap(req, obs, snap, ack)
            self.engine.back()                                                # a second device action inside one act request
            return r
    N[0] += 1
    run3 = RunDir(OUT, f"t{N[0]:03d}")
    e3 = GraphSimEngine("g-basic"); e3.open(PKG, ".Home")
    d = DoubleTap(e3, run3, PKG, lambda eng: Recorder(run3, eng, PKG, "simulated"), settle_s=0, sleep=lambda x: None)
    d.start()
    act(d, "tap", element=eid(d, "Beta"), reason="go to Beta")
    a = A.audit(run3.path)
    assert not a["ok"] and any(p["kind"] == "unexpected_calls_for_action" for p in a["problems"]), a
    # navigation without an image acknowledgement is flagged
    s4, e4, run4 = mk()
    act(s4, "tap", element=eid(s4, "Beta"), reason="go to Beta")
    lines = [json.loads(l) for l in open(run4.p("agent/decisions.jsonl"))]
    lines[0]["image_ack"] = None
    open(run4.p("agent/decisions.jsonl"), "w").write("\n".join(json.dumps(x) for x in lines) + "\n")
    a = A.audit(run4.path)
    assert any(p["kind"] == "navigation_without_image_acknowledgement" for p in a["problems"])
    return {}


# ---- G17 the real CLI and socket service ------------------------------------------------------------------------------------------------------
def t_cli_service():
    tmp = tempfile.mkdtemp(dir=OUT)
    me = lambda *a: subprocess.run([sys.executable, "-B", os.path.join(SCRIPTS, "me.py"), "--runs-dir", tmp, *a], capture_output=True, text=True, timeout=120)
    r = me("agent", "start", "--engine", "simulated", "--scenario", "g-basic", "--package", PKG, "--settle-seconds", "0", "--idle-minutes", "10")
    d = json.loads(r.stdout)
    assert d["ok"], r.stdout + r.stderr
    sock, run = d["socket"], d["run_dir"]
    st = os.stat(sock)
    assert stat.S_IMODE(st.st_mode) == 0o600 and stat.S_IMODE(os.stat(os.path.dirname(sock)).st_mode) == 0o700, "the socket is private to the user"
    r = me("agent", "look"); dg = json.loads(r.stdout)["digest"]
    assert dg["version"] == 2
    img = os.path.join(run, dg["evidence"]["view"])
    assert os.path.exists(img)
    r = me("agent", "act", "--action", "tap", "--element", "E1", "--version", str(dg["version"]), "--reason", "no code given")
    assert r.returncode == 3 and json.loads(r.stdout)["refusal"]["rule"] == "view_required"
    n_calls = os.path.exists(os.path.join(run, "agent", "device-calls.jsonl")) and len(open(os.path.join(run, "agent", "device-calls.jsonl")).read().splitlines())
    assert not n_calls, "no device call happened for the refused request"
    time.sleep(2.0)
    n_calls = os.path.exists(os.path.join(run, "agent", "device-calls.jsonl")) and len(open(os.path.join(run, "agent", "device-calls.jsonl")).read().splitlines())
    assert not n_calls, "the service performs nothing while it waits"
    code_found = None
    # the code is only readable from the image; the test reads it from the service state through the session object it cannot access, so use the text-only path to check refusal first
    r = me("agent", "act", "--action", "tap", "--element", "E1", "--version", str(dg["version"]), "--reason", "wrong code", "--seen", "WRONG")
    assert json.loads(r.stdout)["refusal"]["rule"] == "view_not_confirmed"
    r = me("agent", "capabilities"); assert json.loads(r.stdout)["ok"]
    r = me("agent", "memory", "--brief"); assert json.loads(r.stdout)["states"][0]["id"] == "S0001"
    r = me("agent", "renew", "--idle-minutes", "off"); assert json.loads(r.stdout)["idle_disabled"]
    r = me("agent", "end", "--reason", "test finished")
    ended = json.loads(r.stdout)
    assert ended["summary"]["result_class"] == "incomplete_stopped" and ended["service_ended"] is True and ended["manifest_finalized"] is True, "end returns after the service exited and the run is finalized"
    try:
        os.kill(d["service_pid"], 0)
        raise AssertionError("the service process must be gone when end returns")
    except ProcessLookupError:
        pass
    assert not os.path.exists(sock) and os.path.exists(os.path.join(run, "agent", "summary.json")) and not os.path.exists(os.path.join(tmp, "agent-current.json"))
    r = me("agent", "look", "--run", run)
    assert r.returncode == 69 and json.loads(r.stdout)["error"]["code"] == "no_session"
    r = me("agent", "audit", "--run", run); assert json.loads(r.stdout)["ok"]
    man = json.load(open(os.path.join(run, "manifest.json")))
    assert man["mode"] == "agent_led" and man["status"] == "partial"
    r = me("agent", "act", "--action", "tap", "--run", run)
    assert r.returncode == 2, "--reason is required by the CLI"
    r = me("agent", "start", "--engine", "appium", "--package", PKG)
    assert json.loads(r.stdout)["error"]["code"] == "authorization_required"
    return {"run": os.path.basename(run)}


# ---- G18 runtime-led mode is unchanged and the agent module does not use its loop ---------------------------------------------------------
def t_runtime_unchanged():
    import me_dfs
    src = open(os.path.join(SCRIPTS, "me_agent.py")).read()
    assert "def explore" in src and "never explores on its own" in src
    assert not re.search(r"\.explore\(\)|_act\(fr|self\._discover\(|self\._scan\(|\._replay\(|\._restore\(state", src), "the agent module must not call the DFS loop, the scans or the automatic restores"
    assert hasattr(me_dfs.GraphExplorer, "explore") and me_dfs.GraphExplorer.explore is not A.AgentMechanics.explore
    return {}


def t_keepalive():
    class Counting(GraphSimEngine):
        reads = 0
        def observe(self):
            Counting.reads += 1
            return super().observe()
    s, e, run = mk("g-basic", engine=Counting("g-basic"), engine_name="appium")
    r0, d0 = Counting.reads, len(dev(e))
    s._t[0] += 10
    s.tick()
    assert Counting.reads == r0, "no keepalive before the interval"
    s._t[0] += 20
    s.tick()
    assert Counting.reads == r0 + 1 and s.keepalives == 1 and len(dev(e)) == d0, "a keepalive is a read-only observation, never a device action"
    rem = s.idle_remaining()
    s._t[0] += 5
    s.tick()
    assert s.idle_remaining() < rem, "a keepalive does not renew the idle timeout"
    s2, e2, run2 = mk("g-basic", engine_name="mobilemcp")
    s2._t[0] += 100
    s2.tick()
    assert s2.keepalives == 0, "engines that need no keepalive get none"

    class Dead(GraphSimEngine):
        dead = False
        def observe(self):
            if Dead.dead:
                raise EngineError("appium unreachable")
            return super().observe()
    s3, e3, run3 = mk("g-basic", engine=Dead("g-basic"), engine_name="appium")
    Dead.dead = True
    s3._t[0] += 30
    s3.tick()
    assert s3.done and s3.m.termination["reason"] == "engine_failure" and "resume" in s3.m.termination["detail"]
    return {}


def t_link_recovery():
    class Flaky(GraphSimEngine):
        fail = 0
        reconnects = 0
        def observe(self):
            if Flaky.fail > 0:
                Flaky.fail -= 1
                raise EngineError("appium unreachable: [Errno 111] Connection refused")
            return super().observe()
        def reconnect_tunnel(self):
            Flaky.reconnects += 1
    s, e, run = mk("g-basic", engine=Flaky("g-basic"))
    Flaky.fail = 2
    r = s.handle({"cmd": "look"}, {})
    assert r["ok"] and Flaky.reconnects == 2 and s.engine.recoveries == 2, "read-only calls recover after a link drop"
    Flaky.fail = 10
    r = s.handle({"cmd": "look"}, {})
    assert r["verdict"] == "engine_error" and Flaky.reconnects == 2 + 3, "recovery is bounded"
    Flaky.fail = 0
    class TapFails(GraphSimEngine):
        taps = 0
        def tap(self, element):
            TapFails.taps += 1
            raise EngineError("appium unreachable: Remote end closed connection")
        def reconnect_tunnel(self):
            raise AssertionError("an action must never be retried through a recovery")
    s2, e2, run2 = mk("g-basic", engine=TapFails("g-basic"))
    r = act(s2, "tap", element=eid(s2, "Beta"), reason="go to Beta")
    assert r["verdict"] == "unknown_delivery" and TapFails.taps == 1, "a sent action is never resent"
    return {"recoveries": s.engine.recoveries}


def t_robustness():
    class Boom(GraphSimEngine):
        boom = False
        def observe(self):
            if Boom.boom:
                Boom.boom = False
                raise RuntimeError("unexpected library error")
            return super().observe()
    s, e, run = mk("g-basic", engine=Boom("g-basic"))
    Boom.boom = True
    r = s.handle({"cmd": "look"}, {"pid": 1})
    assert r["verdict"] == "error" and r["error"]["code"] == "internal_error" and not s.done, "an unexpected error is reported, the service keeps running"
    assert os.path.exists(run.p("agent/service-errors.jsonl"))
    assert s.handle({"cmd": "look"}, {})["ok"], "the session is usable afterwards"
    Boom.boom = True
    s._t[0] += 30
    s.engine_name = "appium"
    s.tick()
    assert s.done and s.m.termination["reason"] == "engine_failure", "a non-engine error while waiting ends the session as resumable, never a crash"
    # the Appium adapter classifies a truncated HTTP read as a link error
    import http.client, urllib.request
    from ui_appium import AppiumUI
    from me_runner import RunnerError
    class Sc:
        lock = ("emulator-5554", "x", 1)
        def log(self, *a, **k): pass
    ad = AppiumUI(Sc(), "emulator-5554")
    orig = urllib.request.urlopen
    def bad(*a, **k): raise http.client.IncompleteRead(b"abc", 10)
    urllib.request.urlopen = bad
    try:
        ad._call(ad._req, "GET", "/status")
        raise AssertionError("should raise")
    except EngineError as ex:
        assert "unreachable" in str(ex), ex
    finally:
        urllib.request.urlopen = orig
    return {}


def t_crash_leaves_a_trace():
    class DiesAfterBack(GraphSimEngine):
        def back(self):
            super().back()
            raise KeyboardInterrupt("simulated crash after the action was delivered")
    s, e, run = mk("g-basic", engine=DiesAfterBack("g-basic"))
    act(s, "tap", element=eid(s, "Beta"), reason="go to Beta")
    try:
        act(s, "back", reason="back to the first screen")
    except KeyboardInterrupt:
        pass
    a = A.audit(run.path)
    assert a["ok"], "the delivered BACK belongs to a started request, so the trace is complete"
    assert any(i["kind"] == "request_started_but_not_finished" and i["action"] == "back" for i in a["incidents"]), a
    return {"incidents": len(a["incidents"])}


def t_type_in_container():
    ip = me_input.InputPolicy({"enabled": True, "target": PKG, "fields": [{"id": "nick", "resource_id": "id/nick", "value": "ME-test-1", "note": "demo field"}]})
    s, e, run = mk("g-form-list", input_policy=ip)
    f = next(x for x in s.digest["elements"] if x["resource_id"] == "nick")
    assert f["container"] and f["verdict"].startswith("type"), "the field is inside the scroll container"
    r = act(s, "type", element=f["id"], reason="type the synthetic value into the demo field inside the list")
    assert r["verdict"] == "performed" and r["input"]["typed_ok"] and r["input"]["observed_field_text"] == "ME-test-1", r["input"]
    assert e.typed and all(t[-1] == "ME-test-1" for t in e.typed)
    return {"observed": r["input"]["observed_field_text"]}


def t_sigterm_and_resume_cli():
    import signal
    tmp = tempfile.mkdtemp(dir=OUT)
    me = lambda *a: subprocess.run([sys.executable, "-B", os.path.join(SCRIPTS, "me.py"), "--runs-dir", tmp, *a], capture_output=True, text=True, timeout=120)
    d = json.loads(me("agent", "start", "--engine", "simulated", "--scenario", "g-basic", "--package", PKG, "--settle-seconds", "0").stdout)
    run, sock, pid = d["run_dir"], d["socket"], d["service_pid"]
    os.kill(pid, signal.SIGTERM)
    t0 = time.time()
    while os.path.exists(sock) and time.time() - t0 < 30:
        time.sleep(0.3)
    time.sleep(0.5)
    fin = json.load(open(os.path.join(run, "agent", "summary.json")))
    assert fin["termination"]["reason"] == "interrupted" and fin["resumable"] and fin["exploration_complete"] is False and fin["result_class"] == "incomplete_stopped"
    man = json.load(open(os.path.join(run, "manifest.json")))
    assert man["status"] == "interrupted" and not os.path.exists(sock)
    r = me("agent", "resume", "--run", run, "--engine", "simulated", "--scenario", "g-basic", "--settle-seconds", "0")
    d2 = json.loads(r.stdout)
    assert d2["ok"] and d2["resumed_from"] == run, r.stdout + r.stderr
    mem = json.loads(me("agent", "memory", "--brief", "--run", d2["run_dir"]).stdout)
    assert mem["resumed"]["states"] == 1 and mem["frontier_total"] >= 1
    me("agent", "end", "--run", d2["run_dir"])
    return {"resumed_states": mem["resumed"]["states"]}


def t_restore_tab_bar():
    # the wdiodemoapp case: every screen carries the tab bar and BACK from a tab goes to the first tab, not to the screen that was open before
    s, e, run = mk("g-tabs")
    act(s, "tap", element=eid(s, "Forms"), reason="open the Forms tab")
    act(s, "tap", element=eid(s, "Swipe"), reason="open the Swipe tab")
    assert s.cur == "S0003"
    b0 = len([x for x in e.log if x[0] == "back"])
    r = act(s, "restore", to="S0002", plan_only=True, reason="plan the way back to Forms")
    assert r["verdict"] == "plan_only" and [p["kind"] for p in r["plan"]] == ["tap"] and r["plan"][0]["inferred"] is True and r["plan"][0]["label"] == "Forms", r["plan"]
    r = act(s, "restore", to="S0002", reason="return to Forms along the planned route")
    assert r["verdict"] == "performed" and r["reached"] and len([x for x in e.log if x[0] == "back"]) == b0, "no BACK chain across a tab bar"
    # a recorded tap route is preferred over an inferred control and over BACK
    act(s, "tap", element=eid(s, "Swipe"), reason="open Swipe again")
    act(s, "tap", element=eid(s, "Home"), reason="go Home through the tab bar (recorded)")
    act(s, "tap", element=eid(s, "Swipe"), reason="back to Swipe (recorded)")
    assert s.cur == "S0003"
    r = act(s, "restore", to="S0002", plan_only=True, reason="plan from Swipe to Forms")
    assert [(p["kind"], p["label"], p["inferred"]) for p in r["plan"]] == [("tap", "Home", False), ("tap", "Forms", False)], r["plan"]
    r = act(s, "restore", to="S0002", reason="follow the recorded route")
    assert r["reached"] and len(r["executed"]) == 2 and all(x["ok"] for x in r["executed"])
    # evidence against BACK (a recorded BACK that led elsewhere) is honoured
    s2, e2, run2 = mk("g-tabs")
    act(s2, "tap", element=eid(s2, "Forms"), reason="open Forms")
    act(s2, "tap", element=eid(s2, "Swipe"), reason="open Swipe")
    act(s2, "back", reason="try BACK from Swipe: it goes Home in this app")
    assert s2.cur == "S0001"
    act(s2, "tap", element=eid(s2, "Swipe"), reason="return to Swipe")
    ok, why = s2.m._back_hop_ok(s2.m.by_id["S0003"], s2.m.by_id["S0002"])
    assert not ok
    # a stack-navigation app keeps its BACK plan
    s3, e3, run3 = mk("g-basic")
    act(s3, "tap", element=eid(s3, "Beta"), reason="go to Beta")
    act(s3, "tap", element=eid(s3, "To Gamma"), reason="go to Gamma")
    r = act(s3, "restore", to="S0001", plan_only=True, reason="plan back")
    assert [p["kind"] for p in r["plan"]] == ["back", "back"]
    # nothing reaches the destination: the plan is unavailable and says what to do, it never guesses
    s4, e4, run4 = mk("g-tabs")
    act(s4, "tap", element=eid(s4, "Forms"), reason="open Forms")
    act(s4, "tap", element=eid(s4, "Swipe"), reason="open Swipe")
    s4.m.tab["S0003"] = [t for t in s4.m.tab["S0003"] if t["label"] != "Forms"]
    r = act(s4, "restore", to="S0002", reason="no control to reach Forms is known on this screen")
    assert r["verdict"] == "refused" and r["refusal"]["rule"] == "restore_unavailable" and "choose the next step yourself" in r["refusal"]["detail"], r
    return {}


def t_engine_maintenance():
    class Recycling(GraphSimEngine):
        recycled = 0
        due = False
        def recycle_due(self): return Recycling.due
        def recycle_if_due(self):
            if Recycling.due:
                Recycling.due = False; Recycling.recycled += 1
    s, e, run = mk("g-basic", engine=Recycling("g-basic"), engine_name="maestro")
    Recycling.due = True
    s.tick()
    assert Recycling.recycled == 1, "an idle session re-opens its engine session between requests"
    s.tick()
    assert Recycling.recycled == 1 and dev(e) == [], "no device action is involved"
    lines = [json.loads(l) for l in open(run.p("agent/device-calls.jsonl"))]
    assert any(l.get("kind") == "engine_recycle" for l in lines)
    assert A.audit(run.path)["ok"], "a recycle line is not a device-call violation"
    class Broken(Recycling):
        def recycle_if_due(self): raise EngineError("could not re-open")
    s2, e2, run2 = mk("g-basic", engine=Broken("g-basic"), engine_name="maestro")
    Recycling.due = True
    s2.tick()
    assert s2.done and s2.m.termination["reason"] == "engine_failure" and "resume" in s2.m.termination["detail"]
    return {}


def t_progressive_loading():
    skill = os.path.join(ROOT, "mobile-explorer")
    text = open(os.path.join(skill, "SKILL.md")).read()
    n = text.count("\n")
    assert n <= 100, f"SKILL.md must stay concise ({n} lines)"
    assert "reference/agent-exploration.md" in text and "only for exact schemas" in text, "agent-led routing row with on-demand schema loading"
    for detail in ("device-calls.jsonl", "view_not_confirmed", "recovery.jsonl", "agent-memory.json", "--seen", "plan_only"):
        assert detail not in text, f"detailed agent procedure {detail!r} belongs in a reference, not SKILL.md"
    idx = open(os.path.join(skill, "reference", "INDEX.md")).read()
    assert "agent-exploration.md" in idx and "agent-interfaces.md" in idx and "only for exact schemas" in idx
    proc = open(os.path.join(skill, "reference", "agent-exploration.md")).read()
    assert "Loading rules" in proc and "Do not load references you do not need" in proc
    assert proc.count("\n") <= 80 and open(os.path.join(skill, "reference", "agent-interfaces.md")).read().count("\n") <= 100
    # no script reads the reference files: loading is Claude's decision, driven by SKILL.md and INDEX.md
    for f in os.listdir(SCRIPTS):
        if f.endswith(".py"):
            assert not re.search(r"open\([^)]*reference|listdir\([^)]*reference|glob[^)]*reference", open(os.path.join(SCRIPTS, f)).read()), f
    return {"skill_md_lines": n}


# ---- G28 a scoped control exception: one named toggle, one screen, one package, one device ----------------------------------------------------
SER28 = "emulator-5554"
CX = {"id": "camera-switch-trigger", "package": PKG, "serial": SER28, "control_desc": "permission-switch-camera", "control_class": "Switch",
      "screen_desc": "Permissions-screen", "screen_texts": ["Permissions"], "max_taps": 1, "note": None}


def _sw(s, desc):
    return [x for x in s.digest["elements"] if x["class"] == "Switch" and x["label"] == "ON"]


def t_scoped_control_exception():
    # without an exception both switches are refused, as before
    s0, e0, _ = mk("g-permswitch")
    assert all(x["verdict"].startswith("denied") and x["scoped_exception"] is None for x in s0.digest["elements"] if x["class"] == "Switch"), s0.digest["elements"]
    # with the exception: only the camera switch becomes tappable, the microphone switch stays refused
    s, e, run = mk("g-permswitch", control_exceptions=[CX], device_serial=SER28)
    sw = [x for x in s.digest["elements"] if x["class"] == "Switch"]
    assert [x["verdict"] for x in sw] == ["ok", "denied: skipped_state_change"] and sw[0]["scoped_exception"] == "camera-switch-trigger" and sw[1]["scoped_exception"] is None, sw
    mic = act(s, "tap", element=sw[1]["id"], reason="try the microphone switch under the camera exception")
    assert mic["verdict"] == "refused" and mic["refusal"]["rule"] == "skipped_state_change" and getattr(e, "sw_taps", []) == []
    r = act(s, "tap", element=sw[0]["id"], reason="trigger the camera switch once for the permission flow test")
    assert r["verdict"] == "performed" and e.sw_taps == ["permission-switch-camera"], r
    rec = json.load(open(os.path.join(run.path, "agent", "control-exceptions.json")))
    assert rec[0]["used"] == 1
    acts = [json.loads(l) for l in open(os.path.join(run.path, "actions", "actions.jsonl"))] if os.path.isfile(os.path.join(run.path, "actions", "actions.jsonl")) else []
    # the budget is spent: a second tap on the same control is refused and nothing more is sent
    again = [x for x in s.digest["elements"] if x["class"] == "Switch"][0]
    assert again["verdict"].startswith("denied") and again["scoped_exception"] is None
    r2 = act(s, "tap", element=again["id"], reason="second tap with no budget left")
    assert r2["verdict"] == "refused" and e.sw_taps == ["permission-switch-camera"], "the exception allows exactly max_taps taps"
    return {}


def t_control_exception_mismatches():
    cases = {"other device": dict(CX, serial="emulator-5556"), "other package": dict(CX, package="com.other.app"), "other control": dict(CX, control_desc="permission-switch-photos"),
             "other class": dict(CX, control_class="Button"), "other screen marker": dict(CX, screen_desc="Settings-screen"), "missing visible text": dict(CX, screen_texts=["Not shown"])}
    for name, cx in cases.items():
        s, e, _ = mk("g-permswitch", control_exceptions=[cx], device_serial=SER28)
        cam = [x for x in s.digest["elements"] if x["class"] == "Switch"][0]
        assert cam["verdict"].startswith("denied") and cam["scoped_exception"] is None, name
        r = act(s, "tap", element=cam["id"], reason=f"mismatch case: {name}")
        assert r["verdict"] == "refused" and getattr(e, "sw_taps", []) == [], name
    s, e, _ = mk("g-permswitch", control_exceptions=[CX], device_serial="emulator-5556")          # the session's device differs from the one the exception is bound to
    assert [x["verdict"] for x in s.digest["elements"] if x["class"] == "Switch"][0].startswith("denied")
    s, e, _ = mk("g-permswitch", control_exceptions=[CX], device_serial=None)
    assert [x["verdict"] for x in s.digest["elements"] if x["class"] == "Switch"][0].startswith("denied"), "no device, no exception"
    # the same control name on another screen (no screen marker) is refused although the exception exists
    s, e, _ = mk("g-permswitch", control_exceptions=[CX], device_serial=SER28)
    assert act(s, "tap", element=eid(s, "Other screen"), reason="go to the look-alike screen")["verdict"] == "performed"
    other = [x for x in s.digest["elements"] if x["class"] == "Switch"]
    assert other and other[0]["verdict"].startswith("denied"), other
    assert act(s, "tap", element=other[0]["id"], reason="same control name, wrong screen")["verdict"] == "refused" and getattr(e, "sw_taps", []) == []
    # a deny pattern still wins over the exception
    s, e, _ = mk("g-permswitch", control_exceptions=[CX], device_serial=SER28, deny_pattern=r"permission-switch-camera")
    cam = [x for x in s.digest["elements"] if x["class"] == "Switch"][0]
    assert act(s, "tap", element=cam["id"], reason="deny pattern beats the exception")["verdict"] == "refused" and getattr(e, "sw_taps", []) == []
    # a resumed session gets no exception
    s1, e1, run1 = mk("g-permswitch", control_exceptions=[CX], device_serial=SER28)
    s1.handle({"cmd": "end"}, {"pid": 1}) if False else None
    s2, e2, run2 = mk("g-permswitch", control_exceptions=[CX], device_serial=SER28, resume=run1.path)
    assert s2.control_exceptions == []
    return {}


def t_control_actions_policy():
    import me
    base = {"target": PKG, "control_actions": [{"id": "camera-switch-trigger", "serial": SER28, "control_desc": "permission-switch-camera", "screen_desc": "Permissions-screen",
                                                "screen_texts": ["Permissions"], "max_taps": 1}]}
    ok = me.parse_control_actions(base, PKG)
    assert len(ok) == 1 and ok[0]["control_class"] == "Switch" and ok[0]["max_taps"] == 1 and ok[0]["package"] == PKG
    assert me.parse_control_actions({"target": PKG}, PKG) == []

    def bad(**ch):
        pol = json.loads(json.dumps(base)); pol["control_actions"][0].update(ch)
        try:
            me.parse_control_actions(pol, PKG); raise AssertionError("accepted " + str(ch))
        except me.CliError as e:
            assert e.code == "policy_invalid"
    for ch in ({"control_desc": "permission-switch-.*"}, {"control_desc": ""}, {"serial": ""}, {"serial": "a b"}, {"screen_desc": "^Perm$"}, {"max_taps": 3}, {"max_taps": 0}, {"max_taps": True},
               {"screen_texts": ["a", "b", "c", "d"]}, {"screen_texts": ["bad|regex"]}, {"control_class": "Switch.*"}, {"id": "x y"}):
        bad(**ch)
    for pol in ({"target": "com.other.app", "control_actions": base["control_actions"]},
                {"target": PKG, "control_actions": base["control_actions"] * 2}, {"target": PKG, "control_actions": "all"},
                {"target": PKG, "control_actions": [dict(base["control_actions"][0], id=f"c{i}") for i in range(4)]}):
        try:
            me.parse_control_actions(pol, PKG); raise AssertionError("accepted")
        except me.CliError as e:
            assert e.code == "policy_invalid"
    import argparse
    a = argparse.Namespace(serial=None, resume_from=None, control_exceptions=ok)
    for ns, cfg in ((a, {}), (argparse.Namespace(serial="emulator-5556", resume_from=None, control_exceptions=ok), {}), (argparse.Namespace(serial=SER28, resume_from="x", control_exceptions=ok), {})):
        try:
            me._control_scope(ns, cfg); raise AssertionError("accepted")
        except me.CliError as e:
            assert e.code == "policy_invalid"
    cx, ser = me._control_scope(argparse.Namespace(serial=SER28, resume_from=None, control_exceptions=ok), {})
    assert ser == SER28 and cx == ok
    for f in ("me_dfs.py", "me_explorer.py", "ui_appium.py", "me_observe.py"):
        text = open(os.path.join(SCRIPTS, f)).read()
        assert "control_action" not in text and "control_exception" not in text, "ordinary exploration and observation do not know about control exceptions: " + f
    return {}


def t_control_exception_by_label():
    """Found live (Compose app): topic cards have no content description, so the exception can name a control by its exact computed label. Up to three controls with unique ids."""
    import me
    one = {"id": "follow-one", "serial": SER28, "control_label": "Headlines Headlines", "control_class": "View", "screen_texts": ["Done"], "max_taps": 2}
    pol = {"target": PKG, "control_actions": [one, dict(one, id="save-one", control_label="Save item")]}
    ok = me.parse_control_actions(pol, PKG)
    assert len(ok) == 2 and ok[0]["control_desc"] == "" and ok[0]["control_label"] == "Headlines Headlines" and ok[1]["id"] == "save-one"
    for bad in (dict(one, control_label=""), dict(one, control_label="Head.*"), dict(one, id="x y"), {k: v for k, v in one.items() if k != "screen_texts"}):
        try:
            me.parse_control_actions({"target": PKG, "control_actions": [bad]}, PKG); raise AssertionError("accepted " + str(bad))
        except me.CliError as e:
            assert e.code == "policy_invalid"
    try:
        me.parse_control_actions({"target": PKG, "control_actions": [one, dict(one)]}, PKG); raise AssertionError("duplicate ids accepted")
    except me.CliError as e:
        assert e.code == "policy_invalid"
    s, e, _ = mk("g-permswitch", control_exceptions=[dict(ok[0], package=PKG)], device_serial=SER28)
    snap = {"elements": [{"text": "Done", "desc": ""}, {"text": "Headlines", "desc": ""}]}
    card = {"desc": "", "label": "Headlines Headlines", "class": "android.view.View"}
    assert s._exception_for(snap, card) is not None
    for el in ({"desc": "", "label": "UI UI", "class": "android.view.View"}, {"desc": "", "label": "Headlines Headlines", "class": "android.widget.Button"}, {"desc": "", "label": "Headlines", "class": "android.view.View"}):
        assert s._exception_for(snap, el) is None, el
    assert s._exception_for({"elements": [{"text": "Settings", "desc": ""}]}, card) is None, "another screen"
    return {}


def t_snapshot_by_the_owning_session():
    calls = []
    def fake(label, series, outcome="complete", boom=False):
        calls.append((label, series))
        if boom:
            raise RuntimeError("collector link lost")
        return {"summary": {"label": label, "series": series, "access_used": "run-as", "evidence_completeness": outcome, "gaps": 0 if outcome == "complete" else 2, "entries": 6, "databases": 0, "preference_files": 0, "preference_keys": 0, "capabilities": {}},
                "artifact": {"path": f"storage/snapshot-{label}.json", "data": {"schema": "me.storage-snapshot/1", "label": label}}}
    # no collector (no device scope): honest refusal, nothing changes, the session continues
    s0, e0, run0 = mk()
    r0 = s0.handle({"cmd": "snapshot"}, {}); assert r0["verdict"] == "unsupported" and r0["error"]["code"] == "snapshot_unsupported" and not dev(e0)
    assert act(s0, "tap", element=eid(s0, "Beta"), reason="the session still works after the refusal")["verdict"] == "performed"
    # with a collector: between actions, position recorded, no engine call, no state change, not an action
    s, e, run = mk(snapshot_fn=lambda label, series: fake(label, series))
    r = act(s, "tap", element=eid(s, "Beta"), reason="open Beta to see where it leads"); assert r["verdict"] == "performed"
    v, cur, ncall, nlog = s.version, s.cur, s.engine.calls, len(e.log)
    q = s.handle({"cmd": "snapshot", "label": "mid1"}, {"pid": 1})
    assert q["verdict"] == "performed" and q["snapshot"]["after_completed_action"] == "A0001" and q["snapshot"]["file"] == "storage/snapshot-mid1.json" and calls == [("mid1", "default")]
    assert s.version == v and s.cur == cur and s.engine.calls == ncall and len(e.log) == nlog and len(open(run.p("actions/actions.jsonl")).readlines()) == 1      # not an action, no device call through the engine
    rec = [json.loads(l) for l in open(run.p("agent/snapshots.jsonl"))][0]
    assert rec["outcome"] == "collected" and rec["chosen_next_action"] is None and rec["engine_calls_by_this_request"] == 0 and rec["sha256"] == hashlib.sha256(open(run.p("storage/snapshot-mid1.json"), "rb").read()).hexdigest() and "between the last completed action" in rec["position"]
    assert A.audit(run.path)["ok"]
    # a later action still works and the next snapshot is bracketed by the new action
    assert act(s, "back", reason="return to the previous screen")["verdict"] in ("performed",)
    q2 = s.handle({"cmd": "snapshot"}, {}); assert q2["snapshot"]["after_completed_action"] == "A0002" and q2["snapshot"]["label"] == "mid2"
    # partial evidence is reported as partial, a failure is recorded and leaves the session healthy, a repeated label and a bad label are refused
    sp, ep, rp = mk(snapshot_fn=lambda label, series: fake(label, series, "partial"))
    qp = sp.handle({"cmd": "snapshot", "label": "p1"}, {}); assert qp["verdict"] == "partial" and "not a complete picture" in qp["note"]
    sf, ef, rf = mk(snapshot_fn=lambda label, series: fake(label, series, boom=True))
    qf = sf.handle({"cmd": "snapshot", "label": "f1"}, {}); assert qf["verdict"] == "unavailable" and qf["error"]["code"] == "snapshot_unavailable" and "session is still running" in qf["error"]["note"]
    assert sf.handle({"cmd": "look"}, {})["ok"] and act(sf, "tap", element=eid(sf, "Beta"), reason="the session survived the failed collection")["verdict"] == "performed"
    assert [json.loads(l)["outcome"] for l in open(rf.p("agent/snapshots.jsonl"))] == ["unavailable"] and not os.path.exists(rf.p("storage/snapshot-f1.json"))
    assert s.handle({"cmd": "snapshot", "label": "mid1"}, {})["error"]["code"] == "label_in_use" and s.handle({"cmd": "snapshot", "label": "bad label!"}, {})["error"]["code"] == "usage_error"
    s.handle({"cmd": "end", "reason": "done"}, {}); assert s.handle({"cmd": "snapshot", "label": "late"}, {})["error"]["code"] == "session_ended"
    # the request carries no action: the collector is called with a label and a series only
    assert all(len(c) == 2 for c in calls)
    return {}


def t_pre_action_freshness_is_recorded():
    s, e, run = mk()
    r = act(s, "tap", element=eid(s, "Beta"), reason="open Beta to see where it leads"); assert r["verdict"] == "performed"
    a = [json.loads(l) for l in open(run.p("actions/actions.jsonl"))][0]; chk = a["capture_check"]
    assert isinstance(chk["before_capture_age_s"], float) and chk["before_capture_age_s"] >= 0                          # ordering is not freshness: the age of the before-capture is recorded
    po = chk["pre_action_observation"]
    assert po and po["family_equals_digest"] is True and po["retained_as_capture"] is False and "re-observed the screen immediately before acting" in po["meaning"] and po["t_epoch"] <= a["t_start"] + 1.0
    assert po["fingerprint_layers_compared"] == ["l1", "l2", "l3"] and "not a value-by-value comparison" in po["meaning"] and "fingerprint_scheme" in po and set(po["fresh_fingerprints"]) == {"l1", "l2", "l3"}
    if po["fingerprints_equal_to_before_capture"] is True:
        bc = json.load(open(run.p("captures/" + a["before_capture_id"] + ".json")))["fingerprints"]; assert all(po["fresh_fingerprints"][k] == bc[k] for k in ("l1", "l2", "l3"))        # the recorded basis can be re-checked from the capture file
    assert po["fingerprints_equal_to_before_capture"] in (True, False, None) and po["age_of_before_capture_at_check_s"] >= 0
    # the snapshot taken after that action names it, states what the association is NOT, and is not earlier than the action's end
    s2, e2, run2 = mk(snapshot_fn=lambda label, series: {"summary": {"access_used": "run-as", "evidence_completeness": "complete", "gaps": 0}, "artifact": {"path": f"storage/snapshot-{label}.json", "data": {"label": label}}})
    act(s2, "tap", element=eid(s2, "Beta"), reason="open Beta to see where it leads"); q = s2.handle({"cmd": "snapshot", "label": "after1"}, {})
    rec = [json.loads(l) for l in open(run2.p("agent/snapshots.jsonl"))][0]; last = [json.loads(l) for l in open(run2.p("actions/actions.jsonl"))][-1]
    assert q["snapshot"]["after_completed_action"] == last["id"] == "A0001" and rec["after_completed_action"] == "A0001" and "does not say that the action caused" in rec["association_meaning"]
    if isinstance(last.get("t_end"), (int, float)):
        assert rec["t_start_epoch"] >= last["t_end"]
    # a refused action (stale target) leaves no action record, so a snapshot after it still names the previous completed action
    r = act(s2, "tap", element="E99", reason="a target that is not on the screen")
    assert r["verdict"] == "refused" and s2.handle({"cmd": "snapshot", "label": "after2"}, {})["snapshot"]["after_completed_action"] == "A0001"
    return {}


TESTS = [("G1 nothing happens without a request; explore() disabled; outside calls refused", t_no_autonomy),
         ("G2 look: digest with policy verdicts, viewing JPEG separate from the untouched PNG, code only inside the image", t_view_and_digest),
         ("G3 one act request performs exactly one device action and is recorded", t_one_action),
         ("G4 gates: reason, version, image acknowledgement, explicit text-only limitation", t_gates),
         ("G4b a missing imaging library is reported, never silently replaced by text-only", t_no_pil_is_not_silent),
         ("G5 stale screen and stale target are refused without acting", t_stale),
         ("G6 safety rules hold against persuasive reasons; deny pattern applies", t_safety),
         ("G7 permission dialogs never operated; consequential dialogs blocked; local ones allowed", t_dialogs_permission),
         ("G7b fixture-style dialog exception is exact and narrow", t_fixture_style_exception),
         ("G8 scroll is one gesture; same-label rows never visible together stay distinct", t_scroll_one_gesture_and_identity),
         ("G9 typing is policy-bound; the agent cannot supply a value", t_type),
         ("G10 restore: plan first, every step validated and recorded, stops on an unexpected screen, never replays typing", t_restore),
         ("G11 memory reload after a crash: frontier kept, in-flight action never repeated, nothing replayed", t_memory_reload),
         ("G12 idle timeout saves a resumable partial, never exhausts the frontier; renew/disable; lock loss", t_idle),
         ("G13 capability discovery; unsupported action becomes an explicit frontier, never complete", t_capabilities_unsupported),
         ("G14 engine switch only when authorised at start, one engine at a time", t_switch_engine),
         ("G15 stop needs evidence and reports the open frontier", t_stop),
         ("G16 the audit detects autonomous calls, extra calls and missing image acknowledgement (mutants)", t_audit_mutants),
         ("G17 the real CLI and local socket service: permissions, refusals, idle wait, end, audit", t_cli_service),
         ("G18 the agent module does not use the DFS loop; the runtime explorer is unchanged", t_runtime_unchanged),
         ("G20 keepalive is a read-only observation, not an action; a lost engine session ends the session as resumable", t_keepalive),
         ("G21 link drops: read-only calls recover (bounded); a sent action is never retried", t_link_recovery),
         ("G22 an unexpected error never crashes the service; a truncated HTTP read is a link error", t_robustness),
         ("G23 a crash mid-request leaves a started record, so a delivered action is never untraceable", t_crash_leaves_a_trace),
         ("G24 typing into a field inside a scroll container reports the observed text (found by its stable key)", t_type_in_container),
         ("G25 SIGTERM ends the service as an interrupted, resumable partial; resume reloads the memory (CLI)", t_sigterm_and_resume_cli),
         ("G26 restore across a tab bar: recorded-tap route or inferred control, never an untrusted BACK chain; stack apps keep BACK", t_restore_tab_bar),
         ("G27 an idle session re-opens an engine session that must be recycled; a failed re-open ends it resumable", t_engine_maintenance),
         ("G28 a scoped control exception lifts the toggle exclusion for one named control only, within its tap budget", t_scoped_control_exception),
         ("G29 the exception is refused for another device, package, control, class, screen or visible text, after a deny pattern, and in a resumed session", t_control_exception_mismatches),
         ("G30 the control_actions policy is exact and narrow; the device binding is checked; exploration and observation never see it", t_control_actions_policy),
         ("G31 a scoped exception can name a control by its exact label; up to three, unique ids", t_control_exception_by_label),
         ("G32 a session snapshot is read-only, taken by the owning session between actions, bracketed by the last completed action, never an action or an engine call; unsupported, partial and failed collections are reported and leave the session healthy", t_snapshot_by_the_owning_session),
         ("G33 the pre-action re-observation is recorded (age of the before-capture, fingerprint agreement, not retained as a capture); a snapshot after an action names that action and claims no causation", t_pre_action_freshness_is_recorded),
         ("G19 progressive reference loading: concise SKILL.md routes, details live in on-demand references", t_progressive_loading)]

if __name__ == "__main__":
    for name, fn in TESTS:
        record(name, fn)
    json.dump({"results": RESULTS}, open(os.path.join(OUT, "results.json"), "w"), indent=1)
    ok = sum(1 for r in RESULTS if r["passed"]); bad = len(RESULTS) - ok
    print(f"\nSUMMARY: {ok} passed, {bad} failed (evidence: {OUT})")
    sys.exit(0 if bad == 0 else 1)
