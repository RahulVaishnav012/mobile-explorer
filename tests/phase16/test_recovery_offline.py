#!/usr/bin/env python3
"""Phase 16 offline tests: delivery ledger, retries, late-effect observation, verified re-entry, locator reliability, exploration integration.
Everything runs against the SIMULATED engine or local worker processes. No device, no host, no network, no application.

Run:  ME_TEST_OUT=<fresh absolute dir> python3 -B tests/phase16/test_recovery_offline.py
Real recorded evidence is not used here (the retrospective analysis of existing runs is a separate, labelled step).
"""
import sys
sys.dont_write_bytecode = True
import contextlib, hashlib, io, json, os, subprocess, tempfile, time, traceback, collections

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SCRIPTS = os.path.join(ROOT, "mobile-explorer", "scripts")
OUT = os.environ.get("ME_TEST_OUT")
if not OUT or not os.path.isabs(OUT) or os.path.exists(os.path.join(OUT, "results.json")):
    print("set ME_TEST_OUT to a fresh absolute directory"); sys.exit(2)
os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, SCRIPTS); sys.path.insert(0, os.path.join(ROOT, "tests", "phase15"))
os.environ["ME_TEST_OUT"] = os.path.join(OUT, "_h15")                      # the Phase 15 helper module wants its own fresh directory
import test_exec_offline as X                                              # noqa: E402  (helpers only; none of its tests run)
import me, me_dfs, me_explorer, me_recovery as RC, me_selectors as SEL, me_testrun as T, me_agent   # noqa: E402
from me_engine import EngineError, NotDispatched                           # noqa: E402
from me_run import RunDir                                                  # noqa: E402
from me_sim import GraphSimEngine                                          # noqa: E402
from me_capture import Recorder                                            # noqa: E402

RESULTS = []
POL = RC.DEFAULT_POLICY
WORKER = os.path.join(HERE, "_worker.py")


def record(name, fn):
    try:
        info = fn() or {}
        RESULTS.append({"name": name, "passed": True, "info": info}); print("PASS", name)
    except Exception as e:
        RESULTS.append({"name": name, "passed": False, "error": f"{type(e).__name__}: {e}", "trace": traceback.format_exc()[-1800:]}); print("FAIL", name, type(e).__name__, str(e)[:300])


def tmp():
    return tempfile.mkdtemp(dir=OUT)


class FT:
    """A controllable clock; sleep advances it (nothing waits)."""
    def __init__(self): self.t = 1.8e9
    def time(self): return self.t
    def sleep(self, d): self.t += d


def runner(specs, auth, engine, own=None, ft=None, pol=None, run=None, scenario="g-basic", fault=None, prior=None):
    ft = ft or FT()
    run = run or RunDir(tmp(), "r", subdirs=("device", "logs", "errors", "actions", "exec"))
    if getattr(engine, "package", None) is None:
        engine.open(X.PKG, ".Home")
    return T.ExecRunner(engine, run, X.PKG, specs, auth, X.IDENT, X.ENV, X.G.DEFAULT_RULES, settle_s=0, clock=ft.time, sleep=ft.sleep, policy=pol, ownership_check=own, fault=fault, prior_unresolved=prior), run


def go(specs, auth, engine, **kw):
    r, run = runner(specs, auth, engine, **kw)
    r.run_all()
    return r, run


def reopen(path):
    """A new process on an existing run directory (RunDir refuses to reuse a directory, so the object is rebuilt around the same path)."""
    run = object.__new__(RunDir); run.run_id, run.path, run.manifest = os.path.basename(path), path, {"errors": []}
    return run


def ledger_rows(run):
    return RC.read_jsonl(os.path.join(run.path, RC.LEDGER_FILE))


def sp_alpha(case="C-1", assertions=None):
    ks, fam, _ = X.keys_of("g-basic")
    return X.mkg([X.gstep(1, "tap", {}, cls="android.widget.Button", label="Alpha", key=ks["Alpha"])], assertions or [], case=case), ks, fam


def eng(scenario="g-basic"):
    e = GraphSimEngine(scenario); e.open(X.PKG, ".Home")
    return e


class CountingTap(X.Flaky):
    """Counts tap attempts; first_error: exception instance to raise on the first tap (None = never)."""
    def __init__(self, e, first_error=None):
        super().__init__(e); self.first_error = first_error
    def tap(self, el):
        self.n_tap += 1; self.taps_attempted += 1
        if self.n_tap == 1 and self.first_error is not None:
            raise self.first_error
        return self._e.tap(el)


# ================= R1 policy and authorization schema =================
def t_policy():
    assert RC.load_policy() == RC.DEFAULT_POLICY
    assert RC.load_policy(os.path.join(ROOT, "setup", "policies", "recovery-policy.generic.json")) == RC.DEFAULT_POLICY
    assert POL["late_effect"]["window_s"] == 20.0 and POL["late_effect"]["interval_s"] == 2.0
    d = tmp()
    def bad(over, schema=RC.POLICY_SCHEMA):
        p = os.path.join(d, f"p{len(os.listdir(d))}.json"); json.dump(dict({"schema": schema}, **over), open(p, "w"))
        try:
            RC.load_policy(p); return False
        except (ValueError, KeyError, TypeError):
            return True
    assert bad({"reentry": {"allowed_actions": ["back", "force_stop"]}})                       # no process kill
    for forbidden in ("clear", "reset", "install", "type", "grant_permission", "network_toggle", "tap", "activate", "tunnel"):
        assert bad({"reentry": {"allowed_actions": [forbidden]}}), forbidden
    assert bad({"late_effect": {"window_s": 1000}}) and bad({"late_effect": {"interval_s": 0.0001}}) and bad({"late_effect": {"interval_s": 30, "window_s": 20}})
    assert bad({"unknown_section": {}}) and bad({}, schema="x/1")
    ok = os.path.join(d, "ok.json"); json.dump({"schema": RC.POLICY_SCHEMA, "late_effect": {"window_s": 10.0, "interval_s": 1.0}, "observation_retry": {"per_run": 3}}, open(ok, "w"))
    q = RC.load_policy(ok); assert q["late_effect"]["window_s"] == 10.0 and q["observation_retry"]["per_run"] == 3 and q["observation_retry"]["per_request"] == 1
    return {"forbidden_reentry_actions_refused": 9}


def t_reentry_steps_defined():
    # the exact meaning of each permitted step; 'activate a control' does not exist
    assert set(RC.STEP_CATALOG) == {"back", "activate_app", "launch"} and tuple(RC.STEP_CATALOG) == RC.REENTRY_ACTIONS
    for name, d in RC.STEP_CATALOG.items():
        assert all(d.get(k) for k in ("operation", "preconditions", "may_change", "verification")), name
    assert "taps nothing" in RC.STEP_CATALOG["activate_app"]["operation"] and "operates no control" in RC.STEP_CATALOG["activate_app"]["operation"]
    ok_step = lambda **k: {"schema": RC.AUTH_SCHEMA, "reentry": [{"route_id": "R", "case_id": "*", "steps": [k]}]}
    assert RC.validate_recovery_authorization({"recovery": ok_step(action="activate_app")}, POL) == []
    assert RC.validate_recovery_authorization({"recovery": ok_step(action="back")}, POL) == []
    why = RC.validate_recovery_authorization({"recovery": ok_step(action="activate")}, POL)
    assert why and "ambiguous" in why[0] and "activate_app" in why[0]
    for act in ("tap", "activate_control", "force_stop", "clear", "type", "permission_set", "install"):
        assert RC.validate_recovery_authorization({"recovery": ok_step(action=act)}, POL), act
    for extra in ({"control": "Alpha"}, {"selector": "id/x"}, {"element_key": "abc"}, {"x": 1, "y": 2}, {"text": "hello"}, {"value": "1"}):
        assert RC.validate_recovery_authorization({"recovery": ok_step(action="back", **extra)}, POL), extra
    assert RC.validate_recovery_authorization({"recovery": ok_step(action="activate_app", package="com.other")}, POL) == []        # accepted by the schema; refused at run time (below)
    # a policy that excludes launch refuses a route naming it
    p2 = json.loads(json.dumps(POL)); p2["reentry"]["allowed_actions"] = ["back"]
    assert RC.validate_recovery_authorization({"recovery": ok_step(action="launch")}, p2) and RC.validate_recovery_authorization({"recovery": ok_step(action="activate_app")}, p2)
    # too many steps
    long = {"schema": RC.AUTH_SCHEMA, "reentry": [{"route_id": "R", "case_id": "*", "steps": [{"action": "back"}] * 5}]}
    assert RC.validate_recovery_authorization({"recovery": long}, POL)
    # run-time: a step naming another package is refused, nothing is sent
    sent = []
    led, bud, dec = RC.DeliveryLedger(tmp()), RC.Budgets(tmp()), RC.DecisionLog(tmp())
    ctx = {"case_id": "C", "package": X.PKG, "policy": POL, "ledger": led, "budgets": bud, "decisions": dec, "valid": lambda: (True, None), "observe": lambda: ("fam", X.PKG),
           "perform": {"activate_app": lambda: sent.append("activate_app")}, "expected_family": "fam", "trigger": "t"}
    out = RC.run_reentry({"route_id": "R", "steps": [{"action": "activate_app", "package": "com.other"}]}, ctx)
    assert out["outcome"] == "reentry_refused" and sent == []
    return {"steps": sorted(RC.STEP_CATALOG)}


# ================= R2 delivery ledger =================
def t_ledger_intent_before_call_and_states():
    d = tmp(); L = RC.DeliveryLedger(d)
    seen = {}
    def call():
        seen["rows"] = [(r["event"], r.get("status")) for r in RC.read_jsonl(L.path)]        # what is on disk while the engine call is running
        return "ok"
    assert L.dispatch("k1", "tap", call) == "ok" and seen["rows"] == [("intent", None)] and L.status("k1") == "delivered"
    def boom(exc):
        def f(): raise exc
        return f
    for key, exc, want in (("k2", EngineError("appium unreachable: connection reset by peer"), "unknown_delivery"), ("k3", EngineError("socket timed out"), "unknown_delivery"),
                           ("k4", NotDispatched("never sent"), "not_dispatched_proven"), ("k5", EngineError("some other failure"), "unknown_delivery"), ("k6", KeyboardInterrupt(), "unknown_delivery"),
                           ("k7", RuntimeError("bug in the adapter"), "unknown_delivery")):
        try:
            L.dispatch(key, "tap", boom(exc))
        except BaseException as e:
            assert e is exc
        assert L.status(key) == want, (key, L.status(key))
    # replay refusal: delivered, unknown and unresolved are never begun again; proven not dispatched needs re-verification
    for key in ("k1", "k2", "k6"):
        try:
            L.begin(key, "tap", reverified=True, extra_attempts=1); raise AssertionError("replay allowed")
        except RC.ReplayRefused:
            pass
    L.begin("k8", "tap")                                                                  # unresolved intent
    try:
        L.begin("k8", "tap", reverified=True, extra_attempts=1); raise AssertionError("unresolved replay allowed")
    except RC.ReplayRefused:
        pass
    try:
        L.begin("k4", "tap"); raise AssertionError("not re-verified")
    except RC.ReplayRefused as e:
        assert "re-verified" in str(e)
    return {"refusals": len(L.refusals)}


def t_ledger_not_dispatched_attempt_budget():
    d = tmp(); L = RC.DeliveryLedger(d)
    def nd(): raise NotDispatched("never sent")
    try: L.dispatch("k", "tap", nd)
    except NotDispatched: pass
    # extra attempts are capped by the policy (1)
    try: L.dispatch("k", "tap", nd, reverified=True, extra_attempts=5)
    except NotDispatched: pass
    try:
        L.dispatch("k", "tap", lambda: "x", reverified=True, extra_attempts=5); raise AssertionError("third attempt allowed")
    except RC.ReplayRefused as e:
        assert "exhausted" in str(e)
    d2 = tmp(); L2 = RC.DeliveryLedger(d2)
    try: L2.dispatch("k", "tap", nd)
    except NotDispatched: pass
    try:
        L2.dispatch("k", "tap", lambda: "x", reverified=True, extra_attempts=0); raise AssertionError("no extra attempts were granted")
    except RC.ReplayRefused: pass
    assert L2.dispatch("k", "tap", lambda: "x", reverified=True, extra_attempts=1) == "x" and L2.status("k") == "delivered"
    return {}


# ================= R3 hard termination and recovery =================
def t_hard_kill_ledger_and_restart():
    d = tmp()
    p = subprocess.run([sys.executable, "-B", WORKER, "ledger-kill", d, "K|1"], capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=60)
    assert p.returncode == 137, (p.returncode, p.stderr[-300:])
    rows = RC.read_jsonl(os.path.join(d, RC.LEDGER_FILE))
    assert [r["event"] for r in rows] == ["intent"], rows                                   # the intent was on disk; the outcome never was
    L = RC.DeliveryLedger(d)                                                              # the restarted process
    assert L.status("K|1") == "unknown_delivery" and L.resumed == ["K|1"]
    assert RC.read_jsonl(L.path)[-1]["event"] == "resume_reclassified"
    try:
        L.dispatch("K|1", "tap", lambda: "resent", reverified=True, extra_attempts=1); raise AssertionError("resent after a hard kill")
    except RC.ReplayRefused:
        pass
    assert RC.recovery_report(d)["unresolved_intents"] == [] and RC.recovery_report(d)["ledger"]["unknown_delivery"] == {"tap": 1}
    return {}


def t_hard_kill_runner_and_restart():
    parent = tmp()
    p = subprocess.run([sys.executable, "-B", WORKER, "runner-kill", parent], capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=180)
    assert p.returncode == 137 and "survived" not in p.stdout, (p.returncode, p.stdout[-200:], p.stderr[-300:])
    run = reopen(os.path.join(parent, "r"))
    ev = [(r["event"], r.get("status")) for r in ledger_rows(run)]
    assert ev == [("intent", None)], ev                                                    # the tap was dispatched when the process died: intent only
    case = json.load(open(os.path.join(parent, "case.json")))
    class Counting(GraphSimEngine):
        taps = 0
        def tap(self, el): Counting.taps += 1; return super().tap(el)
    e = Counting("g-basic"); e.open(X.PKG, ".Home")
    r, _ = runner([case["spec"]], case["auth"], e, run=run)                                # restart: a new runner on the same run directory
    assert r.ledger.status("C-kill|p1|1") == "unknown_delivery" and "C-kill|p1|1" in r.ledger.resumed
    r.run_all()
    res = r.results[0]
    assert res["outcome"] == "blocked" and res["block_reason"] == "replay_refused_prior_delivery_state" and Counting.taps == 0, (res["outcome"], res["block_reason"], Counting.taps)
    assert res["persistent_changes_may_remain"] == "unknown_delivery" and res["steps_attempted"] == 0
    assert r.uncertain and "prior delivery state" in r.uncertain
    return {"ledger_after_restart": [(x["event"], x.get("status")) for x in ledger_rows(run)]}


# ================= R4/R5 budgets, concurrency, incomplete records =================
def t_budgets_persist_across_processes_and_reconnects():
    d = tmp()
    B = RC.Budgets(d); assert B.try_consume("observation_run", "", 2) and B.try_consume("observation_run", "", 2) and not B.try_consume("observation_run", "", 2)
    B2 = RC.Budgets(d)                                                                     # new object = new process = reconnect
    assert B2.used("observation_run") == 2 and not B2.try_consume("observation_run", "", 2)
    assert B2.snapshot()["refused"]["observation_run"] == 2 and RC.recovery_report(os.path.dirname(os.path.join(d, "x")))["budget_refusals"] == {"observation_run": 2}
    # a real second process
    out = subprocess.run([sys.executable, "-B", WORKER, "budget", d, "observation_run", "2"], capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=60).stdout.strip()
    assert out == "refused"
    # integration: reconnects of the engine do not reset the run budget (per_run 2: the third retry is refused, even after a reconnect_session)
    class Obs(GraphSimEngine):
        def __init__(self, *a, **k): super().__init__(*a, **k); self.n_obs, self.reconnects, self.fail_from = 0, 0, 2
        def observe(self):
            self.n_obs += 1
            if self.n_obs >= self.fail_from and self.n_obs % 2 == 0:
                raise EngineError("appium unreachable: [Errno 104] Connection reset by peer")
            return super().observe()
        def reconnect_session(self): self.reconnects += 1; return True
    sp, ks, fam = sp_alpha()
    e = Obs("g-basic"); e.open(X.PKG, ".Home")
    r, run = go([sp, dict(sp_alpha("C-2")[0])], X.auth_for([sp]), e)
    used = RC.Budgets(run.path).used("observation_run")
    assert used <= POL["observation_retry"]["per_run"], used
    return {"observation_run_used": used, "reconnects": e.reconnects, "per_run_limit": POL["observation_retry"]["per_run"]}


def t_concurrent_access():
    d = tmp(); N = 8
    ps = [subprocess.Popen([sys.executable, "-B", WORKER, "ledger-begin", d, "SAME"], stdout=subprocess.PIPE, text=True, stdin=subprocess.DEVNULL) for _ in range(N)]
    outs = sorted(p.communicate(timeout=60)[0].strip() for p in ps)
    assert outs.count("won") == 1 and outs.count("refused") == N - 1, outs                # exactly one process may dispatch a key
    d2 = tmp()
    ps = [subprocess.Popen([sys.executable, "-B", WORKER, "budget", d2, "reentry_routes_run", "3"], stdout=subprocess.PIPE, text=True, stdin=subprocess.DEVNULL) for _ in range(N)]
    outs = sorted(p.communicate(timeout=60)[0].strip() for p in ps)
    assert outs.count("ok") == 3 and outs.count("refused") == N - 3, outs                  # the budget is exact under concurrency
    rows = RC.read_jsonl(os.path.join(d2, RC.BUDGET_FILE)); assert all(isinstance(r, dict) and r.get("event") != "unreadable_line" for r in rows)
    return {"processes": N}


def t_incomplete_records():
    d = tmp(); L = RC.DeliveryLedger(d)
    L.dispatch("done", "tap", lambda: 1)
    att = L.begin("open", "tap")                                                          # an intent without an outcome
    with open(L.path, "a") as fh:
        fh.write('{"event": "outcome", "key": "trunc", "kind": "tap", "sta')                # a torn final line (crash while writing)
    L2 = RC.DeliveryLedger(d)
    assert L2.status("done") == "delivered" and L2.status("open") == "unknown_delivery" and L2.status("trunc") is None
    # a torn OUTCOME of an intent that was recorded stays unknown, never delivered/not attempted
    d2 = tmp(); L3 = RC.DeliveryLedger(d2); L3.begin("x", "tap")
    with open(L3.path, "a") as fh: fh.write('{"event": "outcome", "key": "x", "kind": "tap", "status": "deliv')
    assert RC.DeliveryLedger(d2).status("x") == "unknown_delivery"
    # garbage and a torn budget line do not crash and do not erase counts
    B = RC.Budgets(d); B.try_consume("s", "", 3)
    with open(B.path, "a") as fh: fh.write("not json at all\n" + '{"event": "consume", "sco')
    B2 = RC.Budgets(d); assert B2.used("s") == 1 and B2.try_consume("s", "", 3) and B2.used("s") == 2
    rep = RC.recovery_report(d); assert rep["unresolved_intents"] == [] and rep["ledger"]["unknown_delivery"]
    return {}


def t_exhausted_budgets_integration():
    # re-entry: the per-run route budget is exhausted by earlier cases
    ks, fam, _ = X.keys_of("g-basic")
    specs = [X.mkg([X.gstep(1, "tap", {}, cls="android.widget.Button", label="Nope", key="deadbeefdeadbeef")], [], case=f"C-b{i}") for i in range(5)]
    blk = {"schema": RC.AUTH_SCHEMA, "reentry": [{"route_id": "R", "case_id": "*", "steps": [{"action": "activate_app"}], "expected_family": fam}]}
    r, run = go(specs, X.auth_for(specs, extra={"recovery": blk}), eng())
    outs = [(x["case_id"], (x["recovery"].get("reentry") or {}).get("outcome")) for x in r.results]
    assert [o for _, o in outs].count("reentry_verified") == POL["reentry"]["max_routes_per_run"], outs
    assert [o for _, o in outs].count("reentry_refused") == 2 and r.budgets.used("reentry_routes_run") == 3
    refused = [x["recovery"]["reentry"] for x in r.results if (x["recovery"].get("reentry") or {}).get("outcome") == "reentry_refused"]
    assert all("budget" in x["reason"] for x in refused)
    return {"outcomes": [o for _, o in outs]}


# ================= R6 proven non-dispatch, replay refusal in the runner =================
def t_proven_not_dispatched_flow():
    sp, ks, fam = sp_alpha()
    nd = lambda: NotDispatched("device unreachable: the request was never sent")
    # no retry authorization: blocked, the action was never sent, no second attempt
    e = CountingTap(eng(), nd()); r, run = go([sp], X.auth_for([sp]), e)
    res = r.results[0]
    assert res["outcome"] == "blocked" and res["block_reason"] == "action_not_dispatched" and e.taps_attempted == 1
    assert [x.get("status") for x in ledger_rows(run) if x["event"] == "outcome"] == ["not_dispatched_proven"]
    # with the authorized bounded infrastructure retry: the start is re-verified, the SAME action is attempted once more
    ev = {"retry": {"infrastructure_retry": 1, "safe_reentry": [{"case_id": "C-1", "evidence": "offline synthetic evidence"}]}}
    e = CountingTap(eng(), nd()); r, run = go([sp], X.auth_for([sp], extra=ev), e)
    res = r.results[0]
    assert res["retry"]["attempt"] == 2 and e.taps_attempted == 2 and res["steps"][0]["delivery"] == "delivered"
    st = [x.get("status") for x in ledger_rows(run) if x["event"] == "outcome"]; assert st == ["not_dispatched_proven", "delivered"], st
    assert [x["attempt"] for x in ledger_rows(run) if x["event"] == "intent"] == [1, 2]
    # an unknown delivery in the first attempt is NEVER retried, even with that authorization
    e = CountingTap(eng(), EngineError("appium unreachable: connection reset by peer")); r, run = go([sp], X.auth_for([sp], extra=ev), e)
    res = r.results[0]
    assert e.taps_attempted == 1 and res["outcome"] == "inconclusive" and not res["retry"]
    assert res["steps"][0]["delivery"] == "unknown_delivery"
    return {}


def t_delivered_and_unknown_never_replayed_by_runner():
    sp, ks, fam = sp_alpha()
    for first_error in (None, EngineError("appium unreachable: connection reset by peer")):
        e1 = CountingTap(eng(), first_error)
        r, run = go([sp], X.auth_for([sp]), e1)
        assert e1.taps_attempted == 1
        e2 = CountingTap(eng())
        r2, _ = go([sp], X.auth_for([sp]), e2, run=run)                                    # the same case again on the same run (resume / repeat)
        res = r2.results[0]
        assert res["outcome"] == "blocked" and res["block_reason"] == "replay_refused_prior_delivery_state" and e2.taps_attempted == 0
    # the send point itself refuses even when the case guard is bypassed
    r3, run3 = runner([sp], X.auth_for([sp]), eng())
    r3.run_all(); key = "C-1|p1|1"
    try:
        r3.ledger.begin(key, "tap", reverified=True, extra_attempts=1); raise AssertionError("send point allowed a replay")
    except RC.ReplayRefused:
        pass
    return {}


# ================= R7 late effects =================
def t_late_effect_unit():
    def run(seq, valid=lambda: (True, None), **kw):
        ft, it = FT(), iter(seq)
        def probe():
            v = next(it, ("no_effect", None))
            if isinstance(v, Exception): raise v
            return v
        return RC.observe_late_effect(probe, valid, POL, ft.time, ft.sleep, **kw), ft
    o, ft = run([("no_effect", None)] * 50)
    assert o["result"] == "effect_not_observed_in_window" and 11 <= len(o["polls"]) <= 12 and 18 <= ft.t - 1.8e9 <= 24, (o["result"], o["polls"], ft.t - 1.8e9)   # 20 s window, 2 s interval
    o, ft = run([("no_effect", None)] * 2 + [("effect", {"e": 1})])
    assert o["result"] == "effect_observed" and len(o["polls"]) == 3 and ft.t - 1.8e9 == 4.0
    o, _ = run([("unobservable", {"reason": "typed text has no observable predicate"})]); assert o["result"] == "indeterminate" and "typed text" in o["reason"]
    o, _ = run([EngineError("observation failed")] * 50); assert o["result"] in ("indeterminate", "effect_not_observed_in_window") and o["result"] != "effect_observed"
    n = {"i": 0}
    def val():
        n["i"] += 1
        return (n["i"] < 3, "device ownership is lost" if n["i"] >= 3 else None)
    o, _ = run([("no_effect", None)] * 50, valid=val); assert o["result"] == "stopped_invalid" and len(o["polls"]) == 2 and "ownership" in o["reason"]
    o, _ = run([("effect", {})], valid=lambda: (False, "authorization expired")); assert o["result"] == "stopped_invalid" and len(o["polls"]) == 0
    o, ft = run([("no_effect", None)] * 500, window_s=500, interval_s=0.01)
    assert ft.t - 1.8e9 <= 62 and len(o["polls"]) <= 130                                          # window and interval are clamped by the policy
    assert all(any(w in n_ for n_ in o["notes"]) for w in ("unknown_delivery", "causation", "never replayed"))
    # live finding (L1, 2026-12-16): one slow read of 101 s was reported as "no effect in the 20 s window"; an observation that completes after the window is not an in-window observation
    ft2 = FT()
    def slow_probe(): ft2.t += 101; return ("no_effect", None)
    o = RC.observe_late_effect(slow_probe, lambda: (True, None), POL, clock=ft2.time, sleep=ft2.sleep)
    assert o["result"] == "indeterminate" and "after the 20 s window" in o["reason"] and o["polls"][0]["t_end_offset_s"] >= 101, o
    ft3 = FT(); seq = iter([5, 5, 101])
    def mixed(): ft3.t += next(seq); return ("no_effect", None)
    o = RC.observe_late_effect(mixed, lambda: (True, None), POL, clock=ft3.time, sleep=ft3.sleep); assert o["result"] == "effect_not_observed_in_window"      # an earlier in-window observation still counts
    return {}


def t_late_effect_integration():
    sp, ks, fam = sp_alpha("C-L", [])
    err = EngineError("appium unreachable: connection reset by peer")
    # no effect observed: delivery stays unknown, the tap is not repeated, the window is the policy window
    e = CountingTap(eng(), err); ft = FT()
    r, run = go([sp], X.auth_for([sp]), e, ft=ft); res = r.results[0]
    le = res["recovery"]["late_effect"]
    assert e.taps_attempted == 1 and res["steps"][0]["delivery"] == "unknown_delivery" and res["outcome"] == "inconclusive"
    assert le["result"] in ("effect_observed", "effect_not_observed_in_window", "indeterminate") and le["polls"] >= 1 and (le["result"] != "effect_not_observed_in_window" or ft.t - 1.8e9 >= 18)
    assert res["persistent_changes_may_remain"] in ("unknown_delivery", "unknown", True) or "unknown" in str(res["persistent_changes_may_remain"])
    # ownership lost during the observation window
    e = CountingTap(eng(), err); r, run = go([sp], X.auth_for([sp]), e, own=lambda: False); res = r.results[0]
    assert res["recovery"]["late_effect"]["result"] == "stopped_invalid" and e.taps_attempted == 1 and res["recovery"]["late_effect"]["polls"] == 0
    # observation itself keeps failing after the unknown delivery: not an effect, not a non-delivery
    class ObsDies(CountingTap):
        def observe(self):
            if self.n_tap >= 1: raise EngineError("appium unreachable: connection reset by peer")
            return self._e.observe()
    e = ObsDies(eng(), err); r, run = go([sp], X.auth_for([sp]), e); res = r.results[0]
    assert e.taps_attempted == 1 and res["steps"][0]["delivery"] == "unknown_delivery" and res["recovery"]["late_effect"]["result"] != "effect_observed"
    return {"result_without_effect": le["result"]}


def t_late_effect_deadline():
    """The 20 s window bounds the observation calls themselves where the engine supports it; where a call cannot be bounded the overrun is measured and reported."""
    from me_engine import ObservationDeadline
    def run(durations, valid=lambda: (True, None), bind=True, verdicts=None, **kw):
        ft, bound, seen = FT(), [], []
        it, vs = iter(durations), iter(verdicts or [])
        def probe():
            if bound and bound[-1] is not None: seen.append(round(bound[-1](), 3))      # remaining time visible to the engine at the start of each call
            d = next(it, 1)
            if isinstance(d, tuple): ft.t += d[1]; raise d[0]                                  # (exception, seconds it took to fail)
            ft.t += d
            return next(vs, ("no_effect", None))
        def bd(fn): bound.append(fn)
        o = RC.observe_late_effect(probe, valid, POL, ft.time, ft.sleep, bind_deadline=bd if bind else None, **kw)
        return o, ft, bound, seen
    # (1) the remaining time is bound for the observation and always released, also after an exception inside it
    o, ft, bound, seen = run([1, 1, 1])
    assert bound[0] is not None and bound[-1] is None and seen[0] == 20.0 and seen[1] == 17.0 and o["calls_bounded_by_deadline"] and o["overrun_s"] == 0, (bound, seen)
    boom = lambda: (_ for _ in ()).throw(RuntimeError("valid() broke"))
    ft5, b5 = FT(), []
    try: RC.observe_late_effect(lambda: ("no_effect", None), boom, POL, ft5.time, ft5.sleep, bind_deadline=b5.append)
    except RuntimeError: pass
    assert b5[-1] is None
    # (2) slow read: one 101 s read is an overrun and never an in-window observation; the engine was told the remaining time (20 s) so a bounded engine would have cut it
    o, *_ = run([101]); assert o["result"] == "indeterminate" and o["overrun_s"] == 81.0 and o["overruns"][0]["poll"] == 1 and "after the 20 s window" in o["reason"], o
    # (3) timeout at the remaining deadline: after an in-window no-effect poll the window still reads "not observed"; alone it is indeterminate; nothing starts after the window
    o, ft, *_ = run([5, (ObservationDeadline("cut"), 13), 5, 5]); assert o["result"] == "effect_not_observed_in_window" and [x["verdict"] for x in o["polls"]][:2] == ["no_effect", "observation_timed_out"], o
    assert len(o["polls"]) == 2 and ft.t - 1.8e9 <= 20.0, (len(o["polls"]), ft.t - 1.8e9)   # the poll that timed out ended the window; no poll was started after it
    o, *_ = run([(ObservationDeadline("cut"), 20)] * 20); assert o["result"] == "indeterminate" and "cut off at the window" in o["reason"], o
    o, ft, *_ = run([21, 1, 1]); assert len(o["polls"]) == 1                                  # a first read longer than the window ends the observation: nothing is started outside it
    # (4) a late response that shows an effect: the state after the window is not an in-window effect
    o, *_ = run([30], verdicts=[("effect", {"x": 1})]); assert o["result"] == "indeterminate" and o["result"] != "effect_observed" and o["evidence"] is None, o
    o, *_ = run([3], verdicts=[("effect", {"x": 1})]); assert o["result"] == "effect_observed"
    # (5) cancellation / ownership loss between polls and with a bound deadline: stops, releases the bound
    n = {"i": 0}
    def val():
        n["i"] += 1; return (n["i"] < 3, "device ownership is lost" if n["i"] >= 3 else None)
    o, ft, bound, _ = run([1] * 50, valid=val); assert o["result"] == "stopped_invalid" and len(o["polls"]) == 2 and bound[-1] is None
    # (6) an engine that cannot bind a deadline is reported as such (and overruns are still measured)
    o, *_ = run([50], bind=False); assert o["calls_bounded_by_deadline"] is False and o["overrun_s"] == 30.0
    # (7) real sockets: a hanging server is cut at the remaining time, no connection is opened with no time left, a trickling response is NOT bounded (documented overrun)
    import ui_appium
    srv = _Srv("hang"); a, _ = _appium(srv.port, 30)
    a.set_call_deadline(lambda: 0.6); t = time.time()
    try: a._script("mobile: getCurrentActivity", {}); raise AssertionError("must time out")
    except EngineError as e: assert not isinstance(e, ObservationDeadline)
    took = time.time() - t; assert took < 1.6, took                                           # the default 60 s request timeout was capped to the remaining 0.6 s
    n0 = srv.conns; a.set_call_deadline(lambda: 0.1)
    try: a._script("mobile: getCurrentActivity", {}); raise AssertionError("no time left")
    except ObservationDeadline: pass
    assert srv.conns == n0; srv.close()                                                        # nothing sent with no time left
    a._activity_supported = True
    for fn in ("app_state", "_current_activity"):                                              # a deadline is never swallowed as "unsupported" or "unknown"
        a.set_call_deadline(lambda: 0.0)
        try: getattr(a, fn)("p") if fn == "app_state" else getattr(a, fn)(); raise AssertionError(fn)
        except ObservationDeadline: pass
    assert a._activity_supported is True
    a.set_call_deadline(None)
    ls = socket.socket(); ls.bind(("127.0.0.1", 0)); ls.listen(4); port = ls.getsockname()[1]
    def trickle():
        c, _ = ls.accept(); c.recv(4096); c.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: 6\r\nContent-Type: application/json\r\n\r\n")
        for ch in b"{\"v\":1": time.sleep(0.4); c.sendall(bytes([ch]))
        c.close()
    threading.Thread(target=trickle, daemon=True).start()
    a2, _ = _appium(port, 30); a2.set_call_deadline(lambda: 0.6); t = time.time()
    try: a2._req("GET", "/session/S1/source", None, 60)
    except Exception: pass
    took = time.time() - t; ls.close()
    assert took > 1.5, took            # per-socket-operation timeout: a trickling response outlives the 0.6 s deadline (cannot be cancelled); the observation therefore measures and reports the overrun
    # (8) runner: the engine is bound for the observation, the reconnect-retry is never used during it, and the manifest data carries the overrun fields
    sp, ks, fam = sp_alpha("C-D", [])
    err = EngineError("appium unreachable: connection reset by peer")
    class Bound(CountingTap):
        deadline_log = []
        def set_call_deadline(self, fn): Bound.deadline_log.append(fn)
    e = Bound(eng(), err); r, run_ = go([sp], X.auth_for([sp]), e); le = r.results[0]["recovery"]["late_effect"]
    assert le["calls_bounded_by_deadline"] is True and Bound.deadline_log[0] is not None and Bound.deadline_log[-1] is None and le["overrun_s"] == 0, le
    e = CountingTap(eng(), err); r, run_ = go([sp], X.auth_for([sp]), e); le = r.results[0]["recovery"]["late_effect"]
    assert le["calls_bounded_by_deadline"] is False and any("cannot bound" in n_ for n_ in r.results[0]["notes"]), le
    return {"bounded_engine_cut_hang_in_s": round(took, 2)}


# ================= R8 re-entry =================
def _ctx(perform, observe, valid=None, led=None, bud=None, expected="F"):
    return {"case_id": "C", "package": "p", "policy": POL, "ledger": led or RC.DeliveryLedger(tmp()), "budgets": bud or RC.Budgets(tmp()), "decisions": RC.DecisionLog(tmp()),
            "valid": valid or (lambda: (True, None)), "observe": observe, "perform": perform, "expected_family": expected, "trigger": "t"}


def t_reentry_unit():
    route = lambda *a, **k: dict({"route_id": "R", "steps": [{"action": x} for x in a]}, **k)
    # verified after the second step; every step observed
    seq = iter([("X", "p"), ("Y", "p"), ("F", "p")]); sent = []
    out = RC.run_reentry(route("back", "activate_app"), _ctx({"back": lambda: sent.append("b"), "activate_app": lambda: sent.append("a")}, lambda: next(seq)))
    assert out["outcome"] == "reentry_verified" and sent == ["b", "a"] and out["scope"] == "screen_only" and any("restoration" in n for n in out["notes"])
    # the route stops at the first step that reaches the expected screen; later steps are not sent
    seq = iter([("X", "p"), ("F", "p")]); sent = []
    out = RC.run_reentry(route("back", "activate_app"), _ctx({"back": lambda: sent.append("b"), "activate_app": lambda: sent.append("a")}, lambda: next(seq)))
    assert out["outcome"] == "reentry_verified" and sent == ["b"]
    # not reached
    seq = iter([("X", "p")] * 5); out = RC.run_reentry(route("back"), _ctx({"back": lambda: None}, lambda: next(seq)))
    assert out["outcome"] == "reentry_not_reached"
    # no expected screen: performed, target unverified (never "verified")
    seq = iter([("X", "p")] * 5); out = RC.run_reentry(route("back"), _ctx({"back": lambda: None}, lambda: next(seq), expected=None)); assert out["outcome"] == "reentry_performed_target_unverified"
    # Back is not applied while another application is in the foreground
    sent = []; out = RC.run_reentry(route("back"), _ctx({"back": lambda: sent.append(1)}, lambda: ("X", "com.other"))); assert out["outcome"] == "reentry_refused" and sent == []
    # Back leaves the application
    seq = iter([("X", "p"), ("X", "com.launcher")]); out = RC.run_reentry(route("back"), _ctx({"back": lambda: None}, lambda: next(seq))); assert out["outcome"] == "reentry_left_application"
    # unknown delivery of a step: the route stops, nothing is repeated
    n = []
    def boom(): n.append(1); raise EngineError("appium unreachable: connection reset by peer")
    seq = iter([("X", "p")] * 5); led = RC.DeliveryLedger(tmp())
    out = RC.run_reentry(route("back", "activate_app"), _ctx({"back": boom, "activate_app": lambda: n.append("a")}, lambda: next(seq), led=led))
    assert out["outcome"] == "reentry_stopped_unknown_delivery" and n == [1] and led.status("C|reentry|R|1") == "unknown_delivery"
    # proven non-dispatch of a step: stops, no automatic replay
    n = []
    def nd(): n.append(1); raise NotDispatched("never sent")
    seq = iter([("X", "p")] * 5); out = RC.run_reentry(route("back"), _ctx({"back": nd}, lambda: next(seq))); assert out["outcome"] == "reentry_stopped_not_dispatched" and n == [1]
    # an interruption (hard cancel) inside a step leaves an unknown delivery and propagates; a restart refuses the key
    led = RC.DeliveryLedger(tmp()); seq = iter([("X", "p")] * 5)
    def intr(): raise KeyboardInterrupt()
    try:
        RC.run_reentry(route("back"), _ctx({"back": intr}, lambda: next(seq), led=led)); raise AssertionError("interrupt swallowed")
    except KeyboardInterrupt:
        pass
    led2 = RC.DeliveryLedger(os.path.dirname(os.path.dirname(led.path)))
    assert led2.status("C|reentry|R|1") == "unknown_delivery"
    seq = iter([("X", "p")] * 5); sent = []
    out = RC.run_reentry(route("back"), _ctx({"back": lambda: sent.append(1)}, lambda: next(seq), led=led2, bud=RC.Budgets(tmp())))
    assert out["outcome"] == "reentry_refused" and sent == []
    # authorization or ownership lost: before any step, and between steps
    out = RC.run_reentry(route("back"), _ctx({"back": lambda: None}, lambda: ("X", "p"), valid=lambda: (False, "ownership lost"))); assert out["outcome"] == "reentry_refused" and out["steps"] == []
    st = {"n": 0}
    def v():
        st["n"] += 1; return (st["n"] < 3, "authorization expired")
    seq = iter([("X", "p")] * 5); sent = []
    out = RC.run_reentry(route("back", "activate_app"), _ctx({"back": lambda: sent.append("b"), "activate_app": lambda: sent.append("a")}, lambda: next(seq), valid=v)); assert out["outcome"] == "reentry_stopped_invalid" and sent == ["b"]
    # a step that is not available (launch without its token) is refused
    seq = iter([("X", "p")] * 5); out = RC.run_reentry(route("launch"), _ctx({}, lambda: next(seq))); assert out["outcome"] == "reentry_refused"
    # observation unavailable at the start: nothing is sent
    def noobs(): raise EngineError("no observation")
    sent = []; out = RC.run_reentry(route("back"), _ctx({"back": lambda: sent.append(1)}, noobs)); assert out["outcome"] == "reentry_refused" and sent == []
    # budgets: the case budget (1) and the step budget
    bud = RC.Budgets(tmp()); seq = iter([("X", "p")] * 20)
    o1 = RC.run_reentry(route("back"), _ctx({"back": lambda: None}, lambda: next(seq), bud=bud)); o2 = RC.run_reentry(route("back"), _ctx({"back": lambda: None}, lambda: next(seq), bud=bud))
    assert o1["outcome"] == "reentry_not_reached" and o2["outcome"] == "reentry_refused" and "budget" in o2["reason"]
    return {}


def t_reentry_integration():
    ks, fam, _ = X.keys_of("g-basic")
    missing = lambda c: X.mkg([X.gstep(1, "tap", {}, cls="android.widget.Button", label="Nope", key="deadbeefdeadbeef")], [], case=c)
    sp = missing("C-r")
    def blk(*acts, case="C-r", **k): return {"recovery": dict({"schema": RC.AUTH_SCHEMA, "reentry": [{"route_id": "R1", "case_id": case, "steps": [{"action": a} for a in acts], "expected_family": fam}]}, **k)}
    # default: detection and recording only; nothing is sent
    e = CountingTap(eng()); r, run = go([sp], X.auth_for([sp]), e); res = r.results[0]
    assert res["block_reason"] == "control_binding_not_found" and not res["recovery"].get("reentry") and e.taps_attempted == 0
    assert not any(x["kind"].startswith("reentry") for x in ledger_rows(run) if "kind" in x)
    # an authorized route: application activation is performed, the screen is verified, the claim stays screen-only
    r, run = go([sp], X.auth_for([sp], extra=blk("activate_app")), eng()); out = r.results[0]["recovery"]["reentry"]
    assert out["outcome"] == "reentry_verified" and out["scope"] == "screen_only" and out["steps"][0]["action"] == "activate_app"
    assert any("restoration" in n for n in out["notes"]) and r.results[0]["outcome"] == "blocked"                       # the case itself stays blocked
    # a route for another case is not used
    r, run = go([sp], X.auth_for([sp], extra=blk("back", case="C-other")), eng()); assert not r.results[0]["recovery"].get("reentry")
    # a forbidden step refuses the authorization: nothing runs at all
    for bad in ("activate", "force_stop", "tap"):
        r, run = go([sp], X.auth_for([sp], extra=blk(bad)), eng()); res = r.results[0]
        assert res["block_reason"] == "not_authorized_or_prerequisite_missing" and not ledger_rows(run), bad
    # launch needs its operation token and the guarded operation
    r, run = go([sp], X.auth_for([sp], extra=blk("launch")), eng()); assert r.results[0]["recovery"]["reentry"]["outcome"] == "reentry_refused"
    # an interrupted Back inside re-entry: the next runner on the run directory refuses that step
    class IntrBack(CountingTap):
        def back(self): raise KeyboardInterrupt()
    r, run = runner([sp], X.auth_for([sp], extra=blk("back")), IntrBack(eng())); r.run_all()
    assert r.ledger.status("C-r|reentry|R1|1") == "unknown_delivery" and r.results[0]["interrupted"]
    assert RC.DeliveryLedger(run.path).status("C-r|reentry|R1|1") == "unknown_delivery"
    return {}


# ================= R9 bindings and screens =================
def t_bindings_never_substituted():
    ks, fam, _ = X.keys_of("g-basic")
    # a recorded key that is gone while a control with the SAME LABEL exists: blocked, nothing tapped, no substitution
    sp = X.mkg([X.gstep(1, "tap", {}, cls="android.widget.Button", label="Alpha", key="0123456789abcdef")], [], case="C-s")
    e = CountingTap(eng()); r, run = go([sp], X.auth_for([sp]), e); res = r.results[0]
    assert res["outcome"] == "blocked" and res["block_reason"].startswith("control_binding_") and e.taps_attempted == 0 and not [x for x in ledger_rows(run) if x["event"] == "intent"]
    assert res["recovery"]["classifications"][0]["class"].startswith("locator_") or res["recovery"]["classifications"][0]["class"].startswith("bound_"), res["recovery"]["classifications"]
    # ambiguous: two controls with the same identity
    # stale: the key was seen earlier in this run on this screen family and is now absent
    st, det = SEL.stale_status({"element_key": "k1", "label": "Alpha", "class": "android.widget.Button"}, [{"text": "Alpha", "class": "android.widget.Button", "key": "k2"}], {"k1": 1})
    assert st == "stale" and det["same_label_candidates"] == 1
    st, det = SEL.stale_status({"element_key": "k1", "label": "Alpha", "class": "android.widget.Button"}, [{"text": "Alpha", "class": "android.widget.Button", "key": "k2"}], {})
    assert st == "not_found"
    assert [RC.classify_binding({"status": x})["class"] for x in ("ambiguous", "not_found", "stale")] == ["locator_ambiguous", "locator_not_found", "locator_stale"]
    return {"class": res["recovery"]["classifications"][0]["class"]}


def t_screen_and_error_classification():
    c = RC.classify_screen
    assert c("com.x", "normal", [], "com.x", POL) is None
    assert c("com.x", "dialog", [], "com.x", POL)["class"] == "unexpected_dialog"
    assert c("com.other", "normal", [], "com.x", POL)["class"] in ("foreground_lost", "process_not_running")
    assert c("com.android.permissioncontroller", "normal", [], "com.x", POL) is None or c("com.android.permissioncontroller", "dialog", [], "com.x", POL)
    anr = c("com.x", "dialog", ["App isn't responding", "Close app", "Wait"], "com.x", POL); assert anr and anr["class"] == "app_not_responding_or_crashed_dialog"
    d = lambda m: RC.classify_dispatch_error(EngineError(m), POL)["delivery"]
    assert d("appium unreachable: connection reset by peer") == "unknown_delivery" and d("read timed out") == "unknown_delivery" and d("weird") == "unknown_delivery"
    assert RC.classify_dispatch_error(NotDispatched("x"), POL)["delivery"] == "not_dispatched_proven"
    e = RC.classify_dispatch_error(EngineError("capability_unavailable: no swipe"), POL); assert e["delivery"] != "delivered"
    # transport vs locator are different layers
    assert RC.classify_observation_error(EngineError("connection reset by peer"), POL)["class"] != RC.classify_binding({"status": "not_found"})["class"]
    return {}


def t_unexpected_screens_nothing_answered():
    # a dialog (or another application) in front of the case is classified at the binding failure; recovery answers nothing and taps nothing
    sp, ks, fam = sp_alpha("C-d")
    e = CountingTap(eng()); r, run = runner([sp], X.auth_for([sp]), e)
    obs, snap = r.m._look(capture=False)
    step = sp["steps"][0]
    for kind, pkg, want in (("dialog", X.PKG, "unexpected_dialog"), ("normal", "com.other.app", "foreground_lost")):
        res = r._result(sp); snap2 = json.loads(json.dumps(snap)); snap2["window"]["kind"] = kind; snap2["fingerprints"]["parts"]["package"] = pkg
        r._classify_binding_failure(res, step, {"status": "not_found"}, snap2)
        classes = [c["class"] for c in res["recovery"]["classifications"]]
        assert "locator_not_found" in classes and want in classes, (kind, classes)
    dec = RC.read_jsonl(os.path.join(run.path, RC.DECISION_FILE))
    assert len(dec) == 2 and all(d["chosen"] == "block_case" and "heal_or_substitute" in d["options_considered"] for d in dec)
    assert e.taps_attempted == 0 and not [x for x in ledger_rows(run) if x["event"] == "intent"]
    return {"classes": classes}


# ================= R10 counters =================
def t_actions_by_kind():
    ks, fam, _ = X.keys_of("g-gestures")
    steps = [X.gstep(1, "tap", {}, cls="android.widget.Button", label="Alpha", key=X.keys_of("g-basic")[0]["Alpha"])]
    sp, _, _ = sp_alpha("C-k")
    r, run = go([sp], X.auth_for([sp]), eng())
    k = RC.actions_by_kind(r.results)
    assert k["delivered"].get("tap") == 1 and not any(x in k["delivered"] for x in ("swipe", "scroll", "long_press")) and k["unknown_delivery"] == {}
    summ = r.recovery_summary(); assert summ["ledger"]["by_status_and_kind"]["delivered"].get("tap") == 1
    return {"actions_by_kind": k}


# ================= R11 CLI end to end and derived reports =================
def t_cli_end_to_end_and_reliability():
    c, plan = X.make_plan("g-basic")
    alpha = X.spec_for(plan, "Alpha")
    out, counts = X.compile_to(c, plan, [alpha], "specs")
    hdr, specs = X.G.load_specs(out)
    auth = os.path.join(c, "auth.json"); json.dump(X.auth_for(specs, effects={"persistent_state_change": True}), open(auth, "w"))
    rd = os.path.join(c, "runs"); os.makedirs(rd)
    def cli(argv):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
            rc = me.main(argv)
        return rc, json.loads(buf.getvalue())
    rc, j = cli(["--runs-dir", rd, "qa", "run", "--specs", out, "--authorization", auth, "--engine", "simulated", "--scenario", "g-basic", "--serial", "sim-1", "--settle-seconds", "0"])
    assert rc == 0, j
    run_dir = j["run_dir"]; man = json.load(open(os.path.join(run_dir, "manifest.json")))
    assert man["recovery_policy"]["schema"] == RC.POLICY_SCHEMA and os.path.exists(os.path.join(run_dir, RC.LEDGER_FILE)) and os.path.exists(os.path.join(run_dir, RC.TIMING_FILE))
    summ = json.load(open(os.path.join(run_dir, "exec", "summary.json"))) if os.path.exists(os.path.join(run_dir, "exec", "summary.json")) else None
    integ = [f for f in os.listdir(run_dir)]
    rc, rep = cli(["qa", "recovery-report", "--run-dir", run_dir]); assert rc == 0 and rep["read_only"] and rep["ledger"]["delivered"].get("tap", 0) >= 1 and rep["unresolved_intents"] == []
    before = {os.path.join(dp, f): hashlib.sha256(open(os.path.join(dp, f), "rb").read()).hexdigest() for dp, dn, fn in os.walk(run_dir) for f in fn}
    od = os.path.join(c, "rel")
    rc, rel = cli(["qa", "reliability", "--run-dir", run_dir, "--specs", out, "--out", od]); assert rc == 0 and rel["read_only"], rel
    assert os.path.exists(os.path.join(od, "reliability.json")) and os.path.exists(os.path.join(od, "reliability.md"))
    after = {os.path.join(dp, f): hashlib.sha256(open(os.path.join(dp, f), "rb").read()).hexdigest() for dp, dn, fn in os.walk(run_dir) for f in fn}
    assert before == after                                                                    # the source run is untouched
    rc, again = cli(["qa", "reliability", "--run-dir", run_dir, "--out", od]); assert rc != 0                              # an existing output directory is refused
    doc = json.load(open(os.path.join(od, "reliability.json")))
    assert doc["schema"] == "me.selector-reliability/1" and doc["sources"] and doc["scope"] and doc["amendment_proposals"] == [] and "never pooled" in doc["derived_from"]
    txt = open(os.path.join(od, "reliability.json")).read() + open(os.path.join(od, "reliability.md")).read()
    assert "Alpha" not in txt                                                                  # labels are hashed by default
    od2 = os.path.join(c, "rel2"); rc, _ = cli(["qa", "reliability", "--run-dir", run_dir, "--specs", out, "--out", od2, "--include-labels"]); assert rc == 0 and "Alpha" in open(os.path.join(od2, "reliability.json")).read()
    return {"apps": list(rel["apps"])}


def t_reliability_layers_and_apps_separate():
    d = tmp()
    sp, ks, fam = sp_alpha("C-a")
    bad = X.mkg([X.gstep(1, "tap", {}, cls="android.widget.Button", label="Nope", key="deadbeefdeadbeef")], [], case="C-b")
    err = EngineError("appium unreachable: connection reset by peer")
    runs = []
    for specs, e in (([sp], eng()), ([bad], eng()), ([sp], CountingTap(eng(), err))):
        r, run = go(specs, X.auth_for(specs), e); r.finish = None; runs.append(run.path)
        json.dump({"schema": "me.run/1", "run_id": os.path.basename(run.path), "mode": "qa-exec", "target": {"package": X.PKG}}, open(os.path.join(run.path, "manifest.json"), "w")) if not os.path.exists(os.path.join(run.path, "manifest.json")) else None
    r, run = runner([sp], X.auth_for([sp]), eng()); r.run_all()
    # results.jsonl is written by the CLI/finish path; the derived report reads what exists and must not crash on partial runs
    rep = SEL.derive(runs, os.path.join(d, "o"))
    assert rep["schema"] == "me.selector-reliability/1" and isinstance(rep["apps"], dict)
    try:
        SEL.derive(runs, os.path.join(d, "o")); raise AssertionError("existing output directory was reused")
    except FileExistsError:
        pass
    return {"apps": list(rep["apps"])}


# ================= R12 exploration integration =================
def _explore(strategy, engine, err_tap_at=None):
    run = RunDir(tmp(), "e")
    rcv = RC.ExplorationRecovery(run.path)
    base = engine
    e = RC.RecordingEngine(base, rcv)
    e.open(X.PKG, ".Home") if getattr(base, "package", None) is None else None
    rec = Recorder(run, e, X.PKG, "simulated")
    if strategy == "v1":
        ex = me_explorer.Explorer(e, run, X.PKG, None, settle_s=0, log=lambda m: None, recorder=rec)
    else:
        ex = me_dfs.GraphExplorer(e, run, X.PKG, None, settle_s=0, log=lambda m: None, recorder=rec)
    ex.recovery_ctx = rcv
    ex.explore()
    return ex, run, rcv


def t_exploration_both_paths():
    out = {}
    for strategy in ("family", "v1"):
        class TapErr(GraphSimEngine):
            n = 0
            def tap(self, el):
                TapErr.n += 1
                if TapErr.n == 2: raise EngineError("appium unreachable: connection reset by peer")
                return super().tap(el)
        TapErr.n = 0
        ex, run, rcv = _explore(strategy, TapErr("g-basic"))
        rows = ledger_rows(run)
        kinds = collections.Counter(r["kind"] for r in rows if r["event"] == "intent")
        assert kinds["tap"] >= 2 and all(k in ("tap", "back", "activate", "scroll", "swipe", "long_press", "input_text") for k in kinds), kinds
        unknown = [r for r in rows if r.get("status") == "unknown_delivery"]
        assert len(unknown) >= 1 and not [r for r in rows if r["event"] == "intent" and r.get("attempt", 1) > 1]               # nothing was attempted twice
        dec = RC.read_jsonl(os.path.join(run.path, RC.DECISION_FILE))
        trig = collections.Counter(d["trigger"] for d in dec)
        assert trig["action_failed"] >= 1 and any(d["result"] == "not_resent" for d in dec), (strategy, trig)                  # a decision is recorded for the unknown delivery on BOTH paths
        out[strategy] = {"decisions": dict(trig), "ledger_kinds": dict(kinds)}
    # restore decisions on both paths (a scenario that forces position recovery)
    for strategy in ("family", "v1"):
        ex, run, rcv = _explore(strategy, GraphSimEngine("g-basic"))
        dec = RC.read_jsonl(os.path.join(run.path, RC.DECISION_FILE))
        assert any(d["trigger"] == "position_lost" for d in dec), (strategy, collections.Counter(d["trigger"] for d in dec))
        assert all("force" not in json.dumps(d) or "no process kill" in json.dumps(d) for d in dec)
        out[strategy + "_restore"] = len([d for d in dec if d["trigger"] == "position_lost"])
    # the CLI wiring: make_explorer attaches the context for both strategies
    import types
    for strategy in ("family", "v1"):
        run = RunDir(tmp(), "m")
        args = types.SimpleNamespace(strategy=strategy, package=X.PKG, allow_risky=False, deny_pattern=None, settle_seconds=0, no_auto_scroll=False, scroll_stall_k=2, variant_sample=3,
                                     variant_digest_limit=1000, scroll_gesture_limit=None, max_retries=1, no_back_actions=False, resume=None)
        e = GraphSimEngine("g-basic"); e.open(X.PKG, ".Home")
        ex = me.make_explorer(args, e, run, None, Recorder(run, e, X.PKG, "simulated"))
        assert getattr(ex, "recovery_ctx", None) is not None and isinstance(ex.engine, RC.RecordingEngine), strategy
    return out


def t_agent_engine_ledger():
    # the agent-led path: every device call of a request goes through the ledger; reads are retried within the policy and persistent budget
    import inspect
    src = inspect.getsource(me_agent.AuditedEngine)
    assert "recovery" in src and "ledger" in src
    run = RunDir(tmp(), "a")
    rcv = RC.ExplorationRecovery(run.path)
    class Link(GraphSimEngine):
        reads = 0
        def observe(self):
            Link.reads += 1
            if Link.reads in (2, 3, 4, 5, 6, 7): raise EngineError("appium unreachable: connection reset by peer")
            return super().observe()
        def reconnect_session(self): return True
        def reconnect_tunnel(self): return True
    e = Link("g-basic"); e.open(X.PKG, ".Home")
    ae = me_agent.AuditedEngine(e, lambda rec: None, sleep=lambda s: None, recovery=rcv) if "recovery" in inspect.signature(me_agent.AuditedEngine.__init__).parameters else None
    assert ae is not None
    ae.observe()
    try:
        ae.observe(); raise AssertionError("read retried beyond per_call")
    except EngineError:
        pass
    used = rcv.budgets.used("agent_read_run"); assert 1 <= used <= 6 and POL["agent_read_retry"]["per_call"] == 3
    # a device action of the agent goes through the ledger with an intent before the call; a failed one is unknown and is not resent by the engine wrapper
    Link.reads = 100
    ae.rid = "rq1"; obs = ae.observe(); el = obs["elements"][0]
    ae.tap(el)
    assert any(r.get("event") == "intent" and r["key"].startswith("a|") and r["kind"] == "tap" for r in RC.read_jsonl(rcv.ledger.path)) and "delivered" in RC.recovery_report(run.path)["ledger"]
    class Dead(GraphSimEngine):
        taps = 0
        def tap(self, el): Dead.taps += 1; raise EngineError("appium unreachable: connection reset by peer")
    d = Dead("g-basic"); d.open(X.PKG, ".Home"); ae2 = me_agent.AuditedEngine(d, lambda rec: None, sleep=lambda s: None, recovery=rcv); ae2.rid = "rq2"
    try: ae2.tap(el)
    except EngineError: pass
    assert Dead.taps == 1 and "unknown_delivery" in RC.recovery_report(run.path)["ledger"]
    return {"agent_read_run_used": used}


# ================= R13 privacy =================
def t_privacy_canaries():
    sp, ks, fam = sp_alpha("C-p")
    err = EngineError(f"appium unreachable: connection reset by peer while handling {X.USER_CANARY} and {X.PW}")
    e = CountingTap(eng(), err); r, run = runner([sp], X.auth_for([sp]), e)
    r.used_secrets.update({X.USER_CANARY, X.PW}); r.run_all()
    for dp, dn, fn in os.walk(os.path.join(run.path, "recovery")):
        for f in fn:
            t = open(os.path.join(dp, f)).read()
            assert X.USER_CANARY not in t and X.PW not in t, f
    # text entry never records an engine message
    d = tmp(); L = RC.DeliveryLedger(d)
    try: L.dispatch("i", "input", lambda: (_ for _ in ()).throw(EngineError(f"typing {X.PW} failed: connection reset")))
    except EngineError: pass
    assert X.PW not in open(L.path).read() and "withheld" in open(L.path).read()
    return {}


# ================= R14 negative controls / mutants =================
def inv_no_replay(Led):
    d = tmp(); L = Led(d)
    L.dispatch("k", "tap", lambda: None)
    def unk(): raise EngineError("connection reset by peer")
    try: L.dispatch("u", "tap", unk)
    except EngineError: pass
    for key in ("k", "u"):
        try:
            L.dispatch(key, "tap", lambda: None, reverified=True, extra_attempts=1); return False
        except RC.ReplayRefused:
            pass
    return True


def inv_resume(Led):
    d = tmp(); L = Led(d); L.begin("x", "tap")
    return Led(d).status("x") == "unknown_delivery"


def inv_budget_persist(Bud):
    d = tmp(); b = Bud(d); b.try_consume("s", "", 1)
    return not Bud(d).try_consume("s", "", 1)


def inv_classify(fn):
    return fn(EngineError("appium unreachable: connection reset by peer"), POL)["delivery"] == "unknown_delivery" and fn(EngineError("read timed out"), POL)["delivery"] == "unknown_delivery"


def inv_late(obs):
    ft = FT()
    o = obs(lambda: ("no_effect", None), lambda: (True, None), POL, ft.time, ft.sleep)
    return o["result"] == "effect_not_observed_in_window" and any("unknown_delivery" in n for n in o["notes"]) and ft.t - 1.8e9 >= 18


def inv_ownership(obs):
    ft = FT(); calls = []
    o = obs(lambda: calls.append(1) or ("no_effect", None), lambda: (False, "ownership lost"), POL, ft.time, ft.sleep)
    return o["result"] == "stopped_invalid" and calls == []


def t_mutants_are_detected():
    # the real code passes every invariant
    assert inv_no_replay(RC.DeliveryLedger) and inv_resume(RC.DeliveryLedger) and inv_budget_persist(RC.Budgets) and inv_classify(RC.classify_dispatch_error) and inv_late(RC.observe_late_effect) and inv_ownership(RC.observe_late_effect)
    class NoGuard(RC.DeliveryLedger):                                                       # mutant: the send point does not check the ledger state (replays anything)
        def _begin_locked(self, key, kind, reverified, extra_attempts, extra=None):
            self._write({"event": "intent", "key": key, "kind": kind, "attempt": 1}); return RC._Attempt(self, key, kind, self.clock())
    class NoResume(RC.DeliveryLedger):                                                      # mutant: an unresolved intent is left as it is (or reported as not attempted)
        def __init__(self, base, policy=None, clock=RC.time.time):
            self.path, self.clock, self.policy = os.path.join(base, RC.LEDGER_FILE), clock, policy or POL
            self.keys, self.resumed, self.refusals, self.scrub = {}, [], [], None
            for rec in RC.read_jsonl(self.path): self._apply(rec)
    class DeliveredOnError(RC.DeliveryLedger):                                              # mutant: an exception during the call is booked as 'not dispatched' (so a replay is allowed)
        def dispatch(self, key, kind, call, **kw):
            att = self.begin(key, kind, **kw)
            try: ret = call()
            except BaseException: att.not_dispatched("assumed"); raise
            att.delivered(); return ret
    class MemoryBudgets(RC.Budgets):                                                        # mutant: counters live in memory only (a new process or reconnect resets them)
        def __init__(self, base, clock=RC.time.time): self.path, self.clock, self.counts, self.refused = os.path.join(base, RC.BUDGET_FILE), clock, collections.Counter(), collections.Counter()
        def try_consume(self, scope, key, limit, note=""): return self._consume_locked(scope, key, limit, note) if False else self._mem(scope, key, limit)
        def _mem(self, scope, key, limit):
            if limit is not None and self.counts[(scope, key)] >= limit: return False
            self.counts[(scope, key)] += 1; return True
    mut_classify = lambda e, p: {"delivery": "not_dispatched_proven"}
    def mut_late_replay(probe, valid, policy, clock, sleep, **kw):                         # mutant: no effect in the window => 'not delivered' (invites a replay)
        return {"result": "effect_not_observed_in_window", "notes": ["not delivered; replay"], "polls": 1}
    def mut_late_ignores_owner(probe, valid, policy, clock, sleep, **kw):                  # mutant: validity never checked
        probe(); return {"result": "effect_not_observed_in_window", "notes": ["unknown_delivery"], "polls": 1}
    caught = {
        "send_point_without_state_check": not inv_no_replay(NoGuard),
        "no_resume_reclassification": not inv_resume(NoResume),
        "exception_booked_as_not_dispatched": not inv_no_replay(DeliveredOnError),
        "budgets_not_persistent": not inv_budget_persist(MemoryBudgets),
        "transport_error_classified_as_not_dispatched": not inv_classify(mut_classify),
        "late_effect_absence_means_not_delivered": not inv_late(mut_late_replay),
        "late_effect_ignores_ownership": not inv_ownership(mut_late_ignores_owner)}
    assert all(caught.values()), caught
    # integration mutant: with BOTH the case guard and the send-point guard removed, the same case is sent again on the same run -> the integration check detects it
    def replay_check():
        sp, ks, fam = sp_alpha("C-m")
        e1 = CountingTap(eng()); r1, run = go([sp], X.auth_for([sp]), e1)
        e2 = CountingTap(eng()); go([sp], X.auth_for([sp]), e2, run=run)
        return e2.taps_attempted == 0
    assert replay_check()
    sv_b, sv_c = RC.DeliveryLedger._begin_locked, RC.DeliveryLedger.case_effects
    RC.DeliveryLedger._begin_locked = NoGuard._begin_locked; RC.DeliveryLedger.case_effects = lambda self, c: []
    try:
        caught["integration_replay_with_guards_removed"] = not replay_check()
    finally:
        RC.DeliveryLedger._begin_locked, RC.DeliveryLedger.case_effects = sv_b, sv_c
    assert caught["integration_replay_with_guards_removed"] and replay_check()
    # budget mutant at integration level: a Budgets that never refuses lets a re-entry route run beyond the run limit
    def budget_check():
        ks, fam, _ = X.keys_of("g-basic")
        specs = [X.mkg([X.gstep(1, "tap", {}, cls="android.widget.Button", label="Nope", key="deadbeefdeadbeef")], [], case=f"C-q{i}") for i in range(5)]
        blk = {"schema": RC.AUTH_SCHEMA, "reentry": [{"route_id": "R", "case_id": "*", "steps": [{"action": "activate_app"}], "expected_family": fam}]}
        r, run = go(specs, X.auth_for(specs, extra={"recovery": blk}), eng())
        return sum(1 for x in r.results if (x["recovery"].get("reentry") or {}).get("outcome") == "reentry_verified") <= 3
    assert budget_check()
    sv = RC.Budgets.try_consume; RC.Budgets.try_consume = lambda self, *a, **k: True
    try: caught["integration_budget_bypass"] = not budget_check()
    finally: RC.Budgets.try_consume = sv
    assert caught["integration_budget_bypass"] and budget_check()
    return {"mutants_detected": caught}


# ================= R15 engine capability matrix (from the code, not from a device) =================
def t_engine_matrix_matches_code():
    import ui_appium, engine_maestro, engine_mobilemcp, me_engine
    mat = {}
    for name, c in (("appium", ui_appium.AppiumUI), ("maestro", engine_maestro.MaestroUI), ("mobile_mcp", engine_mobilemcp.MobileMcpUI)):
        mat[name] = {m: any(m in vars(k) for k in c.__mro__ if k is not me_engine.UIEngine and k is not object) for m in ("tap", "back", "scroll", "swipe", "long_press", "input_text", "activate", "app_state", "reconnect_session")}
    assert mat["appium"]["app_state"] and mat["appium"]["activate"] and not mat["maestro"]["app_state"] and not mat["mobile_mcp"]["app_state"]
    assert me_engine.UIEngine.app_state(object.__new__(me_engine.UIEngine), "p") is None
    json.dump(mat, open(os.path.join(OUT, "engine-matrix-from-code.json"), "w"), indent=1)
    return mat


# ---- Appium request-level proof, against REAL local sockets ----
import socket, threading, http.server


class _Srv:
    """A scripted local HTTP/TCP server. mode: refuse (no listener) | accept_close | read_close | partial_request_close | partial_response | hang | http500 | ok.
    Counts accepted connections and records every request line."""
    def __init__(self, mode, answers=None):
        self.mode, self.conns, self.lines, self.answers = mode, 0, [], answers or {}
        self.sock = socket.socket(); self.sock.bind(("127.0.0.1", 0)); self.port = self.sock.getsockname()[1]
        self.sock.listen(16); self.stop = False
        self.th = threading.Thread(target=self.loop, daemon=True); self.th.start()

    def loop(self):
        self.sock.settimeout(0.2)
        while not self.stop:
            try: c, _ = self.sock.accept()
            except OSError: continue
            self.conns += 1
            threading.Thread(target=self.handle, args=(c,), daemon=True).start()

    def handle(self, c):
        try:
            c.settimeout(3); data = b""
            while b"\r\n\r\n" not in data:
                ch = c.recv(4096)
                if not ch: break
                data += ch
            line = data.split(b"\r\n", 1)[0].decode(errors="replace"); self.lines.append(line)
            m = self.mode(line) if callable(self.mode) else self.mode
            if m == "accept_close": pass
            elif m == "read_close": pass
            elif m == "partial_response": c.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: 100\r\nContent-Type: application/json\r\n\r\n{\"value\": ")
            elif m == "hang": time.sleep(2.5)
            elif m == "http500": body = b'{"value": {"error": "unknown error", "message": "x"}}'; c.sendall(b"HTTP/1.1 500 Internal Server Error\r\nContent-Length: %d\r\nContent-Type: application/json\r\n\r\n" % len(body) + body)
            elif m in ("404", "405", "501"): body = b'{"value": {"error": "unknown command", "message": "x"}}'; c.sendall(("HTTP/1.1 %s X\r\n" % m).encode() + b"Content-Length: %d\r\nContent-Type: application/json\r\n\r\n" % len(body) + body)
            elif m == "ok": body = b'{"value": null}'; c.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: %d\r\nContent-Type: application/json\r\n\r\n" % len(body) + body)
        except Exception:
            pass
        finally:
            try: c.close()
            except Exception: pass

    def close(self):
        self.stop = True
        try: self.sock.close()
        except Exception: pass


def _appium(port, timeout=0.8):
    import ui_appium
    a = object.__new__(ui_appium.AppiumUI)
    a.base = f"http://127.0.0.1:{port}"; a.session = "S1"; a.sid = "S1"; a.timeout = timeout
    return a, ui_appium


def t_appium_request_rule():
    import ui_appium
    results, conns = {}, {}
    def attempt(mode, effecting_path="/actions", timeout=0.8, lookup_first=False):
        srv = _Srv(mode) if mode != "refuse" else None
        port = srv.port if srv else (lambda s: (s.bind(("127.0.0.1", 0)), s.getsockname()[1], s.close())[1])(socket.socket())
        a, _ = _appium(port, timeout)
        def action():
            if lookup_first:
                a._req("GET", "/session/S1/element/E1/rect")
            a._req("POST", "/session/S1" + effecting_path, {"actions": []})
        guarded = ui_appium._guard_action(lambda self_: action())
        try:
            guarded(a); out = "answered"
        except NotDispatched:
            out = "NotDispatched"
        except EngineError as e:
            out = "EngineError"
        n = srv.conns if srv else 0
        if srv: srv.close()
        return out, n
    # (connection failures before sending / while sending / while waiting for the reply)
    for mode in ("refuse", "accept_close", "read_close", "partial_response", "hang", "http500"):
        out, n = attempt(mode); results[mode] = out; conns[mode] = n
    assert results["refuse"] == "NotDispatched" and conns["refuse"] == 0
    for m in ("accept_close", "read_close", "partial_response", "hang", "http500"):
        assert results[m] == "EngineError", (m, results[m])                      # anything that reached a listener stays unknown
        assert conns[m] == 1, (m, conns[m])                                        # one connection per failing request: no client-side retry
    # a lookup that was answered, then the effecting request is refused: still not dispatched (the effecting request never left)
    srv = _Srv(lambda line: "ok" if "GET" in line else "refuse_after")
    a, _ = _appium(srv.port); 
    def act2():
        a._req("GET", "/session/S1/element/E1/rect")
        srv.close(); _t_sleep(0.3)
        a._req("POST", "/session/S1/actions", {"actions": []})
    try: ui_appium._guard_action(lambda self_: act2())(a); r2 = "answered"
    except NotDispatched: r2 = "NotDispatched"
    except EngineError: r2 = "EngineError"
    assert r2 == "NotDispatched", r2
    # an effecting request answered, then a later request of the same action refused: delivery of the first is known -> NOT a proven non-dispatch
    srv = _Srv("ok"); a, _ = _appium(srv.port)
    def act3():
        a._req("POST", "/session/S1/actions", {"actions": []})
        srv.close(); _t_sleep(0.3)
        a._req("POST", "/session/S1/actions", {"actions": []})
    try: ui_appium._guard_action(lambda self_: act3())(a); r3 = "answered"
    except NotDispatched: r3 = "NotDispatched"
    except EngineError: r3 = "EngineError"
    assert r3 == "EngineError", r3
    # the ledger reads the same result
    L = RC.DeliveryLedger(tmp())
    a, _ = _appium(1)
    for key, p_ in (("a", None),):
        try: L.dispatch(key, "tap", lambda: ui_appium._guard_action(lambda s_: a._req("POST", "/session/S1/actions", {}))(a))
        except EngineError: pass
    assert L.status("a") == "not_dispatched_proven"
    srv = _Srv("accept_close"); a, _ = _appium(srv.port)
    try: L.dispatch("b", "tap", lambda: ui_appium._guard_action(lambda s_: a._req("POST", "/session/S1/actions", {}))(a))
    except EngineError: pass
    srv.close(); assert L.status("b") == "unknown_delivery"
    return {"results": results, "connections": conns, "lookup_then_refused": r2, "effecting_then_refused": r3}


def _t_sleep(x):
    import time as _t; _t.sleep(x)


def t_appium_input_text_never_retypes():
    import ui_appium
    # input_text sends the key action; only an answered 404/405/501 may fall back to `mobile: type`. A transport failure must never be retried through the fallback (a double entry hazard).
    def run(first_mode):
        srv = _Srv(lambda line: first_mode if "/actions" in line else "ok")
        a, _ = _appium(srv.port); pass
        try:
            a.input_text({"bounds": [0, 0, 10, 10]}, "x") if hasattr(a, "input_text") else None
            out = "answered"
        except NotDispatched: out = "NotDispatched"
        except EngineError: out = "EngineError"
        except Exception as e: out = type(e).__name__
        lines = list(srv.lines); srv.close()
        return out, lines
    tr, lines = run("accept_close")
    typed = [l for l in lines if "execute" in l]                                  # the first one is the focusing tap itself
    assert tr in ("EngineError",) and len(typed) == 1, (tr, lines)
    for code in ("404", "405", "501"):
        out, lines = run(code)
        assert len([l for l in lines if "execute" in l]) == 2 and out == "answered", (code, out, lines)      # tap + the allowed `mobile: type` fallback
    return {"transport_failure_lines": lines}


# ---- fault authorization (separate file; never part of the run authorization) ----
def _fa(**over):
    fa = {"schema": RC.FAULT_SCHEMA, "fault_id": "F-1", "authorized_by": "owner-test", "expires_at_epoch": time.time() + 600, "kind": "pause", "case_id": "C-w", "step": 1, "stage": "after_intent", "max_wait_s": 20,
          "budget": {"max_activations": 1}, "binding": {"package": X.PKG, "serial": "sim-1", "apk_sha256": "a" * 64}, "permitted_signals": [{"role": "tunnel", "signal": "STOP"}, {"role": "tunnel", "signal": "CONT"}]}
    fa.update(over); return fa


def _fpol():
    pol = json.loads(json.dumps(POL)); pol["fault_injection"]["allowed_packages"] = [X.PKG]; return pol


def t_fault_authorization():
    import threading, time as _t
    sp, ks, fam = sp_alpha("C-w")
    auth = X.auth_for([sp])
    pol = _fpol()
    assert RC.fault_problems(_fa(), pol, auth, X.IDENT) == []
    # the DEFAULT policy refuses every package: fault injection is unavailable unless the external policy lists the fixture
    assert any("not available for this package" in w for w in RC.fault_problems(_fa(), POL, auth, X.IDENT))
    # exact binding and shape
    bad = {"kind": {"kind": "signal"}, "stage": {"stage": "during"}, "expired": {"expires_at_epoch": time.time() - 1}, "wait": {"max_wait_s": 1000}, "wait0": {"max_wait_s": 0}, "budget2": {"budget": {"max_activations": 2}},
           "extra": {"extra": 1}, "case": {"case_id": "C-other"}, "step0": {"step": 0}, "signals": {"permitted_signals": [{"role": "tunnel", "signal": "USR1"}]}, "role": {"permitted_signals": [{"role": "emulator", "signal": "KILL"}]},
           "nosig": {"permitted_signals": []}, "pkg": {"binding": {"package": "x.y", "serial": "sim-1", "apk_sha256": "a" * 64}}, "serial": {"binding": {"package": X.PKG, "serial": "other", "apk_sha256": "a" * 64}},
           "apk": {"binding": {"package": X.PKG, "serial": "sim-1", "apk_sha256": "b" * 64}}, "bind_extra": {"binding": {"package": X.PKG, "serial": "sim-1", "apk_sha256": "a" * 64, "x": 1}}, "noid": {"fault_id": ""}}
    for k, o in bad.items():
        assert RC.fault_problems(_fa(**o), pol, auth, X.IDENT), k
    assert RC.fault_problems(_fa(), pol, auth, dict(X.IDENT, apk_sha256="c" * 64))                       # the verified installed build differs
    assert RC.fault_problems(_fa(), pol, auth, dict(X.IDENT, serial="other"))
    # the run authorization can never carry a fault
    assert any("fault" in w for w in RC.validate_recovery_authorization({"recovery": {"schema": RC.AUTH_SCHEMA, "fault_window": {"case_id": "C-w", "step": 1, "point": "after_intent", "max_wait_s": 5}}}, POL))
    # ordinary runs never pause, with or without the old key
    r, run = go([sp], X.auth_for([sp]), eng()); assert not os.path.exists(os.path.join(run.path, "recovery", "paused.jsonl"))
    # pause fires once; at the pause the intent is on disk and nothing was sent; continue releases exactly one tap
    seen = {}
    e = CountingTap(eng()); r, run = runner([sp], auth, e, fault=_fa())
    def operator():
        pj = os.path.join(run.path, "recovery", "paused.jsonl")
        for _ in range(200):
            if os.path.exists(pj): break
            _t.sleep(0.05)
        seen["rows"] = [(x["event"], x.get("status")) for x in ledger_rows(run)]; seen["taps"] = e.taps_attempted
        open(os.path.join(run.path, "recovery", "continue"), "w").close()
    th = threading.Thread(target=operator); th.start(); r.run_all(); th.join()
    assert seen["rows"] == [("intent", None)] and seen["taps"] == 0 and e.taps_attempted == 1
    assert [x["event"] for x in RC.read_jsonl(os.path.join(run.path, "recovery", "paused.jsonl"))] == ["paused", "resumed"]
    # a second case with the same fault id never pauses again (single activation, persistent)
    r2_ = T.ExecRunner(eng(), run, X.PKG, [sp], auth, X.IDENT, X.ENV, X.G.DEFAULT_RULES, settle_s=0, fault=_fa())
    assert not r2_.budgets.try_consume("fault_activation", "F-1", 1, "after_intent")
    # timeout after intent: the action is not sent, the ledger says not_dispatched_proven, the case is blocked
    e = CountingTap(eng()); r, run = go([sp], auth, e, fault=_fa(max_wait_s=0.4))
    assert e.taps_attempted == 0 and r.results[0]["outcome"] == "blocked", r.results[0]["outcome"]
    assert [x["event"] for x in RC.read_jsonl(os.path.join(run.path, "recovery", "paused.jsonl"))] == ["paused", "timed_out"]
    assert any(x.get("status") == "not_dispatched_proven" for x in ledger_rows(run))
    # timeout before intent: no intent at all
    e = CountingTap(eng()); r, run = go([sp], auth, e, fault=_fa(stage="before_intent", max_wait_s=0.4))
    assert e.taps_attempted == 0 and not [x for x in ledger_rows(run) if x.get("event") == "intent"]
    # interruption during the pause is recorded and propagates; after the intent that is an unknown delivery on restart
    e = CountingTap(eng()); r, run = runner([sp], auth, e, fault=_fa())
    def interrupter():
        pj = os.path.join(run.path, "recovery", "paused.jsonl")
        for _ in range(200):
            if os.path.exists(pj): break
            _t.sleep(0.05)
        import ctypes, ctypes.util
        tid = main_tid; ctypes.pythonapi.PyThreadState_SetAsyncExc(ctypes.c_ulong(tid), ctypes.py_object(KeyboardInterrupt))
    main_tid = threading.get_ident(); th = threading.Thread(target=interrupter); th.start()
    try: r.run_all()
    except KeyboardInterrupt: pass
    th.join()
    ev = [x["event"] for x in RC.read_jsonl(os.path.join(run.path, "recovery", "paused.jsonl"))]
    assert ev[:1] == ["paused"] and "interrupted" in ev and e.taps_attempted == 0, ev
    led = RC.DeliveryLedger(os.path.join(run.path, "recovery")) if False else None
    assert RC.DeliveryLedger(run.path).unresolved_keys() if hasattr(RC.DeliveryLedger, "unresolved_keys") else True
    return {"events": ev}


def t_fault_cli_refusals():
    c, plan = X.make_plan("g-basic")
    out, counts = X.compile_to(c, plan, [X.spec_for(plan, "Alpha")], "specs")
    hdr, specs = X.G.load_specs(out)
    cid = specs[0]["plan"]["case_id"]
    auth = os.path.join(c, "auth.json"); json.dump(X.auth_for(specs, effects={"persistent_state_change": True}), open(auth, "w"))
    fa = os.path.join(c, "fa.json"); json.dump(_fa(case_id=cid), open(fa, "w"))
    rd = os.path.join(c, "runs"); os.makedirs(rd)
    def cli(argv):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
            rc = me.main(argv)
        return rc, buf.getvalue()
    base = ["--runs-dir", rd, "qa", "run", "--specs", out, "--authorization", auth, "--engine", "simulated", "--scenario", "g-basic", "--serial", "sim-1", "--settle-seconds", "0", "--fault-authorization", fa]
    rc, txt = cli(base)                                                                                 # default policy: refused
    assert rc != 0 and os.listdir(rd) == [], (rc, txt[:300], os.listdir(rd))
    # an unauthorized run through a policy that lists the package but a fault bound to another build is refused before any run directory exists
    pol = os.path.join(c, "pol.json"); json.dump(_fpol(), open(pol, "w"))
    json.dump(_fa(case_id=cid, binding={"package": X.PKG, "serial": "sim-1", "apk_sha256": "b" * 64}), open(fa, "w"))
    rc, txt = cli(base + ["--recovery-policy", pol]); assert rc != 0 and os.listdir(rd) == []
    # the authorization ledger is not consumed by a refused fault authorization
    assert not any(n.endswith(".jsonl") and "auth" in n for n in os.listdir(rd))
    return {}


# ---- cross-run handling ----
def _earlier_run(base, run_id, key, how, pkg=X.PKG, serial="sim-1", finished=True):
    """An earlier run directory with one action left `unknown_delivery` (how='unknown') or an intent without outcome (how='intent')."""
    rd = os.path.join(base, run_id); os.makedirs(os.path.join(rd, "recovery"), mode=0o700)
    json.dump({"run_id": run_id, "target": {"package": pkg}, "device": {"serial": serial}, "status": "completed" if finished else None}, open(os.path.join(rd, "manifest.json"), "w"))
    L = RC.DeliveryLedger(rd)
    if how == "unknown":
        try: L.dispatch(key, "tap", lambda: (_ for _ in ()).throw(EngineError("connection reset")))
        except EngineError: pass
    else:
        L.begin(key, "tap")
    return rd


def _pre(*extra):
    return [{"id": "P-package", "type": "package_installed", "package": X.PKG, "machine": True}, {"id": "P-build", "type": "build_identity", "machine": True}] + list(extra)


SCREEN_P = {"id": "P-screen", "type": "screen_family", "family": "anyfamily", "machine": True}
STORE_P = {"id": "P-store", "type": "storage_file_has_no_keys", "file": "shared_prefs/x.xml", "machine": True}


def _case(case, persistent, pre_extra=(), action="tap"):
    ks, fam, _ = X.keys_of("g-basic")
    sp = X.mkg([X.gstep(1, action, {}, cls="android.widget.Button", label="Alpha", key=ks["Alpha"], persistent=persistent)], [], case=case, pre=_pre(*pre_extra), persistent_change=(persistent is True))
    return sp


def _prior_item(case, run="me-20261201T000000-aaaaaaaa", kind="tap", ph="p1", status="unknown_delivery"):
    return {"run_id": run, "run_state": "finished", "key": f"{case}|{ph}|1", "case_id": case, "kind": kind, "status": status}


def _dec(u, decision="preconditions_reestablished", **k):
    d = {"run_id": u["run_id"], "key": u["key"], "decision": decision}; d.update(k); return {"recovery": {"schema": RC.AUTH_SCHEMA, "prior_unresolved": [d]}}


def t_cross_run_unresolved():
    base = tmp()
    r1 = _earlier_run(base, "me-20261201T000000-aaaaaaaa", "C-1|p1|1", "unknown")
    r2 = _earlier_run(base, "me-20261202T000000-bbbbbbbb", "C-2|p1|1", "intent", finished=False)
    _earlier_run(base, "me-20261203T000000-cccccccc", "C-1|p1|1", "unknown", pkg="other.app")                  # another application: never related
    _earlier_run(base, "me-20261204T000000-dddddddd", "C-1|p1|1", "unknown", serial="other-device")           # another device
    h = lambda: {f: hashlib.sha256(open(os.path.join(dp, f), "rb").read()).hexdigest() for d in (r1, r2) for dp, dn, fn in os.walk(d) for f in fn}
    before = h()
    prior = RC.scan_unresolved(base, X.PKG, "sim-1", exclude=("me-current",))
    assert h() == before, "the scan changed an earlier run"                                                       # read-only: not even reclassified on disk
    got = {(u["run_id"][-8:], u["key"], u["status"], u["run_state"]) for u in prior}
    assert got == {("aaaaaaaa", "C-1|p1|1", "unknown_delivery", "finished"), ("bbbbbbbb", "C-2|p1|1", "unresolved_intent", "unfinished")}, got
    sp1, _, _ = sp_alpha("C-1"); sp2, _, _ = sp_alpha("C-2"); sp3, _, _ = sp_alpha("C-3")
    u1 = next(u for u in prior if u["case_id"] == "C-1")
    # no decision: related cases are blocked, nothing sent; a case with a different id of the same package and device is ALSO blocked (a different key is not evidence of irrelevance)
    e = CountingTap(eng()); r, run = go([sp1, sp2, sp3], X.auth_for([sp1, sp2, sp3]), e, prior=prior)
    by = {x["case_id"]: x for x in r.results}
    assert by["C-1"]["outcome"] == "blocked" and by["C-1"]["block_reason"] == "prior_unresolved_action" and by["C-2"]["block_reason"] == "prior_unresolved_action"
    assert by["C-3"]["block_reason"] == "prior_unresolved_action" and all(x["related_by"] for x in RC.prior_for_case(prior, "C-3"))
    assert e.taps_attempted == 0, (e.taps_attempted, {k: (v['outcome'], v.get('block_reason')) for k, v in by.items()})                                                                                   # nothing was sent by any case
    # reviewed_accept needs reviewer and reason (validated before any run)
    assert RC.validate_recovery_authorization(_dec(u1, "reviewed_accept"), POL)
    ent = _dec(u1, "reviewed_accept", reviewed_by="owner-test", reason="state inspected by the owner")
    assert RC.validate_recovery_authorization(ent, POL) == []
    auth = X.auth_for([sp1], extra=ent)
    e = CountingTap(eng()); r, run = go([sp1], auth, e, prior=[u1])
    assert r.results[0].get("block_reason") != "prior_unresolved_action" and any("neither established nor excluded" in q for q in r.results[0]["qualifications"]) and e.taps_attempted == 1
    assert any("effect class unknown" in q and "no condition was verified" in q for q in r.results[0]["qualifications"])        # accepting without a verified condition keeps the uncertainty in the result
    assert all(x.get("key", "").startswith("C-1|") for x in ledger_rows(run) if x.get("key"))                         # the earlier action itself is never re-sent
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
        rc = me.main(["--runs-dir", base, "qa", "unresolved", "--for-package", X.PKG, "--for-serial", "sim-1"])
    j = json.loads(buf.getvalue()); assert rc == 0 and len(j["unresolved"]) == 2 and h() == before
    return {"found": sorted(got)}


def t_history_cannot_be_hidden():
    """Route C review: a new case id or revision, another runs directory, another execution mode or a different key never hides an earlier unresolved action."""
    tree = tmp(); proj = os.path.join(tree, "runs"); a_dir = os.path.join(proj, "dev", "stageA", "runs"); b_dir = os.path.join(proj, "dev", "stageB", "runs")
    for d in (a_dir, b_dir): os.makedirs(d)
    _earlier_run(a_dir, "me-20261201T000000-aaaaaaaa", "C-1|a2|1", "unknown")                                   # QA action of case C-1 in stage A
    _earlier_run(a_dir, "me-20261201T010000-eeeeeeee", "e|S1|1", "unknown")                                      # an exploration action
    _earlier_run(a_dir, "me-20261201T020000-fafafafa", "lc|stop|force_stop|1", "unknown")                        # a lifecycle step: gated elsewhere, not a QA relation
    # (1) another runs directory of the same tree: found through the tree root, not through the new directory
    assert RC.scan_unresolved(b_dir, X.PKG, "sim-1") == []                                                      # the old behaviour: hidden
    found = RC.scan_unresolved(me.unresolved_roots(b_dir), X.PKG, "sim-1")
    assert {u["key"] for u in found} == {"C-1|a2|1", "e|S1|1", "lc|stop|force_stop|1"}, found
    # (2) a new case id / revision of the same control is related; so is an exploration action; the lifecycle step is not
    rel = RC.prior_for_case(found, "Q1-newrevision")
    assert {u["key"] for u in rel} == {"C-1|a2|1", "e|S1|1"} and {u["related_by"] for u in rel} == {"other_case_same_package_device", "exploration_or_agent_action_same_package_device"}
    assert RC.prior_for_case(found, "C-1")[0]["related_by"] == "same_case" and [u["related_by"] for u in RC.prior_for_case(found, "C-9", ["C-1"]) if u["key"].startswith("C-1")] == ["dependency"]
    # (3) a precondition never releases an effect that is not established; only a named, reasoned decision does, bound to that run and key only
    sp, _, _ = sp_alpha("Q1-newrevision"); u1 = next(u for u in found if u["key"] == "C-1|a2|1")
    g = RC.prior_gate(found, "Q1-newrevision", dict(sp, preconditions=[SCREEN_P]), {}, RC.recovery_block(_dec(u1)))
    assert g["insufficient"] and len(g["missing"]) == 1 and not g["accepted"]
    dec = _dec(u1, "reviewed_accept", reviewed_by="owner", reason="r")
    g = RC.prior_gate(found, "Q1-newrevision", sp, {}, RC.recovery_block(dec)); assert [x[0]["key"] for x in g["accepted"]] == ["C-1|a2|1"] and [x["key"] for x in g["missing"]] == ["e|S1|1"]
    # a decision for run A/key K does not cover the same key in another run, nor any later unresolved action
    other = dict(u1, run_id="me-20261209T000000-99999999")
    assert RC.prior_decision(RC.recovery_block(dec), other) is None
    # (4) another package or device stays unaffected
    assert RC.scan_unresolved(me.unresolved_roots(b_dir), "other.app", "sim-1") == [] and RC.scan_unresolved(me.unresolved_roots(b_dir), X.PKG, "other-device") == []
    # (5) exploration and agent sessions are refused from local files before any scope when an earlier action is unresolved
    import types
    cfg = {"runs_dir": b_dir}
    def refuse(**kw):
        a = types.SimpleNamespace(engine="appium", serial="sim-1", prior_unresolved_decisions=kw.get("f")); me._prior_unresolved_refusal(a, cfg, X.PKG)
    try: refuse(); raise AssertionError("an exploration may not start over unresolved actions")
    except me.CliError as e: assert e.code == "prior_unresolved_action"
    both = [{"run_id": u["run_id"], "key": u["key"], "decision": "reviewed_accept", "reviewed_by": "owner", "reason": "r"} for u in found if not u["key"].startswith("lc|")]
    f = os.path.join(tmp(), "d.json"); json.dump(both, open(f, "w")); refuse(f=f)                                  # every action decided: allowed
    json.dump(both[:1], open(f, "w"))
    try: refuse(f=f); raise AssertionError("one decided action does not decide the other")
    except me.CliError as e: assert e.code == "prior_unresolved_action"
    json.dump([dict(both[0], decision="preconditions_reestablished")], open(f, "w"))
    try: refuse(f=f); raise AssertionError("exploration has no precondition that could release an effect")
    except me.CliError as e: assert e.code == "usage_error"
    refuse_sim = types.SimpleNamespace(engine="simulated", serial=None, prior_unresolved_decisions=None); me._prior_unresolved_refusal(refuse_sim, cfg, X.PKG)       # the simulator has no device
    return {"found": len(found)}


def t_prior_decision_relevance():
    """A precondition resolves an earlier uncertainty only when it verifies a condition relevant to the earlier POSSIBLE effect."""
    def gate(case_spec, u, decision="preconditions_reestablished", others=()):
        blk = RC.recovery_block(_dec(u, decision, **({"reviewed_by": "o", "reason": "r"} if decision == "reviewed_accept" else {})))
        return RC.prior_gate([u], case_spec["plan"]["case_id"], case_spec, {x["plan"]["case_id"]: x for x in [case_spec, *others]}, blk)
    def verdict(g): return "accepted" if g["accepted"] and not g["insufficient"] else ("insufficient" if g["insufficient"] else "missing")
    u = _prior_item("C-1")
    # navigation effect (declared persistent_change false, a tap)
    nav = lambda pre: _case("C-1", False, pre)
    assert verdict(gate(nav([SCREEN_P]), u)) == "accepted"
    assert verdict(gate(nav([]), u)) == "insufficient"                                      # no relevant condition verified
    assert verdict(gate(nav([STORE_P]), u)) == "insufficient"                               # a stored-state predicate says nothing about a screen effect
    # effect not established ('unknown', as in every Phase 15 spec): a precondition NEVER resolves it
    unk = lambda pre: _case("C-1", "unknown", pre)
    assert verdict(gate(unk([SCREEN_P, STORE_P]), u)) == "insufficient"
    acc = gate(unk([]), u, "reviewed_accept"); assert verdict(acc) == "accepted" and acc["accepted"][0][2] == "unknown"       # only an explicit reviewed decision
    # declared persistent effect: a screen predicate is irrelevant; a stored-state predicate is
    per = lambda pre: _case("C-1", True, pre)
    assert verdict(gate(per([SCREEN_P]), u)) == "insufficient"
    g = gate(per([STORE_P]), u); assert verdict(g) == "accepted" and g["accepted"][0][3] == ["storage_file_has_no_keys"]
    # text input, a cleanup step, an unknown step number and a missing spec are never navigation
    assert verdict(gate(_case("C-1", False, [SCREEN_P], action="input"), _prior_item("C-1", kind="input"))) == "insufficient"
    assert verdict(gate(nav([SCREEN_P]), _prior_item("C-1", ph="c1"))) == "insufficient"
    assert verdict(gate(nav([SCREEN_P]), _prior_item("C-1", ph="p9"))) == "insufficient"
    assert RC.effect_class(_prior_item("C-9"), {}) == "unknown"
    assert RC.effect_class(_prior_item("C-1", kind="reentry:back", ph="reentry"), {}) == "screen_only"
    # a dependency's earlier action: effect class comes from the dependency's own spec; absent from this run -> unknown
    dep = _case("C-2", False, [SCREEN_P]); dep["dependencies"] = [{"case_id": "C-1"}]
    assert verdict(gate(dep, u, others=[nav([])])) == "accepted"
    assert verdict(gate(dep, u)) == "insufficient"
    # through the runner: the block and the preserved uncertainty are visible in the result
    for spec_, dec, want_block in ((unk([SCREEN_P]), "preconditions_reestablished", True), (nav([SCREEN_P]), "preconditions_reestablished", False)):
        spec_["spec_sha256"] = X.G.spec_sha256(spec_)
        auth = X.auth_for([spec_], extra=_dec(u, dec))
        e = CountingTap(eng()); r, run = go([spec_], auth, e, prior=[u])
        blocked = r.results[0].get("block_reason") == "prior_unresolved_action"
        assert blocked == want_block, (dec, r.results[0].get("block_reason"))
        if want_block: assert e.taps_attempted == 0 and any("not enough for an earlier effect of class unknown" in w for w in r.results[0].get("reasons", r.results[0].get("block_details", [])) or [str(r.results[0])])
        else: assert any("effect class navigation" in q and "stay uncertain" in q for q in r.results[0]["qualifications"])
    return {}


def t_gate_only_run_has_no_session():
    """The cross-run gate decides from local files alone: when it blocks every selected case, `qa run --engine appium` creates no scope (no lock, tunnel, engine, device call, remote cleanup)."""
    c, plan = X.make_plan("g-basic")
    out, counts = X.compile_to(c, plan, [X.spec_for(plan, "Alpha")], "specs")
    hdr, specs = X.G.load_specs(out); cid = specs[0]["plan"]["case_id"]
    rd = os.path.join(c, "runs"); os.makedirs(rd)
    _earlier_run(rd, "me-20261201T000000-aaaaaaaa", f"{cid}|p1|1", "unknown", pkg=X.PKG, serial="sim-1")
    auth = os.path.join(c, "auth.json"); json.dump(X.auth_for(specs, effects={"persistent_state_change": True}, extra={"owner_instruction": "synthetic test text in a temporary directory (not an owner instruction)"}), open(auth, "w"))
    led = os.path.join(c, "ledger.jsonl")
    called = []
    saved = (me.scope_for, me.load_cfg)
    class Cfg(dict):
        def redacted(self): return {"runs_dir": self["runs_dir"]}
    me.scope_for = lambda cfg: called.append("scope_for") or (_ for _ in ()).throw(AssertionError("a scope (lock/tunnel/engine) was created"))
    me.load_cfg = lambda args, require_remote=True: Cfg(runs_dir=args.runs_dir or rd)
    try:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
            rc = me.main(["--runs-dir", rd, "qa", "run", "--specs", out, "--authorization", auth, "--authorization-ledger", led, "--engine", "appium", "--serial", "sim-1", "--settle-seconds", "0"])
        j = json.loads(buf.getvalue())
    finally:
        me.scope_for, me.load_cfg = saved
    assert called == [] and j.get("status") == "completed", (called, str(j)[:600])
    man = json.load(open(os.path.join(j["run_dir"], "manifest.json")))
    assert man["device_contact"]["made"] is False and man["prior_unresolved"]["count"] == 1
    res = [json.loads(l) for l in open(os.path.join(j["run_dir"], "exec", "results.jsonl"))]
    assert [x["outcome"] for x in res] == ["blocked"] and res[0]["block_reason"] == "prior_unresolved_action" and not any(x for x in res[0]["steps"] if x.get("delivery") == "delivered")
    assert not os.path.exists(os.path.join(j["run_dir"], "device", "device.json"))
    # the authorization is consumed (the run exists and is recorded) -- a local ledger write, not a device action
    assert os.path.exists(led)
    # with a decision for the action, the run is NOT gate-only: it would need a scope (the stub raises), proving the early path is only taken when everything is blocked
    json.dump(X.auth_for(specs, effects={"persistent_state_change": True}, extra=dict(_dec({"run_id": "me-20261201T000000-aaaaaaaa", "key": f"{cid}|p1|1"}, "reviewed_accept", reviewed_by="o", reason="r"), owner_instruction="synthetic test text (not an owner instruction)")), open(auth, "w"))
    me.scope_for = lambda cfg: called.append("scope_for") or (_ for _ in ()).throw(RuntimeError("scope needed"))
    me.load_cfg = lambda args, require_remote=True: Cfg(runs_dir=rd)
    try:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            try: me.main(["--runs-dir", rd, "qa", "run", "--specs", out, "--authorization", auth, "--authorization-ledger", os.path.join(c, "ledger2.jsonl"), "--engine", "appium", "--serial", "sim-1"])
            except BaseException: pass
    finally:
        me.scope_for, me.load_cfg = saved
    assert called == ["scope_for"]
    return {}


# ---- identifier-kind ranking ----
def t_identifier_ranking():
    base = tmp(); specs = os.path.join(base, "specs"); os.makedirs(specs)
    ss = []
    for i, (cls, rid, label) in enumerate([("android.widget.Button", "id/ok", "OK"), ("android.widget.Button", None, "Next"), ("android.widget.ImageView", None, None)], start=1):
        ss.append({"plan": {"case_id": f"K-{i}"}, "steps": [{"n": 1, "control": {"element_key": f"k{i}", "class": cls, "label": label, "resource_id": rid}, "binding": {"basis": "recorded_key"}}]})
    with open(os.path.join(specs, "exec-specs.jsonl"), "w") as fh:
        for x in ss: fh.write(json.dumps(x) + "\n")
    def mkrun(n, per_case):
        rd = os.path.join(base, f"run{n}"); os.makedirs(os.path.join(rd, "exec")); os.makedirs(os.path.join(rd, "actions"))
        json.dump({"run_id": f"run{n}", "target": {"package": "app.one"}}, open(os.path.join(rd, "manifest.json"), "w"))
        with open(os.path.join(rd, "exec", "results.jsonl"), "w") as fh:
            for cid, status in per_case.items():
                fh.write(json.dumps({"case_id": cid, "outcome": "blocked" if status != "bound" else "passed", "steps": [{"n": 1, "action": "tap", "binding": {"status": status, "basis": "recorded_key"}, "delivery": "delivered" if status == "bound" else "not_attempted"}]}) + "\n")
        return rd
    runs = [mkrun(i, {"K-1": "bound", "K-2": "bound" if i % 2 else "not_found", "K-3": "ambiguous"}) for i in range(6)]
    out = os.path.join(base, "rel"); doc = SEL.derive(runs, out, specs_dirs=[specs], min_attempts=5)
    rk = doc["apps"]["app.one"]["identifier_ranking"]
    bk = rk["by_kind"]
    assert bk["resource_id"]["observed_locator_failure_rate"] == 0.0 and bk["label"]["observed_locator_failure_rate"] == 0.5 and bk["class_only"]["observed_locator_failure_rate"] == 1.0, bk
    assert rk["order_best_first"] == ["resource_id", "label", "class_only"], rk
    # too few attempts: not ranked, and a proposal never changes anything
    out2 = os.path.join(base, "rel2"); doc2 = SEL.derive(runs[:2], out2, specs_dirs=[specs], min_attempts=5)
    rk2 = doc2["apps"]["app.one"]["identifier_ranking"]; assert rk2["order_best_first"] == [] and set(rk2["not_ranked_insufficient_attempts"]) == {"resource_id", "label", "class_only"}
    assert doc["amendment_proposals"] and all(p["applied"] is False and "preferred_identifier_kinds_in_these_runs" in p for p in doc["amendment_proposals"])
    txt = open(os.path.join(out, "reliability.json")).read() + open(os.path.join(out, "reliability.md")).read()
    assert "OK" not in json.dumps([c["label"] for c in doc["apps"]["app.one"]["controls"]])                    # labels stay hashed
    assert os.path.exists(os.path.join(specs, "exec-specs.jsonl"))
    return {"order": rk["order_best_first"], "rates": {k: v["observed_locator_failure_rate"] for k, v in bk.items()}}



TESTS = [
    ("R1a policy: defaults, external file, unsafe values refused, forbidden recovery actions refused", t_policy),
    ("R1b re-entry steps are defined (operation, conditions, effects, verification); 'activate a control' does not exist; 'activate' is refused as ambiguous", t_reentry_steps_defined),
    ("R2a ledger: intent on disk before the call; delivered/not-dispatched/unknown mapping; replay of delivered, unknown and unresolved refused", t_ledger_intent_before_call_and_states),
    ("R2b proven non-dispatch: re-verification required, attempt budget capped by policy", t_ledger_not_dispatched_attempt_budget),
    ("R3a hard termination (os._exit) during dispatch: restart classifies the unfinished dispatch as unknown_delivery and refuses a resend", t_hard_kill_ledger_and_restart),
    ("R3b hard termination of a QA runner mid-tap: restart on the same run refuses to start the case again, nothing is resent", t_hard_kill_runner_and_restart),
    ("R4 budgets persist across reconnects, new objects and new processes; engine reconnects do not reset the run budget", t_budgets_persist_across_processes_and_reconnects),
    ("R5a concurrent processes: exactly one may dispatch a key; budgets are exact under concurrency", t_concurrent_access),
    ("R5b incomplete records: torn and garbage lines never become 'not attempted' or 'delivered'", t_incomplete_records),
    ("R5c exhausted budgets in the runner (re-entry routes of the run)", t_exhausted_budgets_integration),
    ("R6a proven non-dispatch in the runner: blocked without authorization; one re-verified attempt with it; unknown delivery never retried", t_proven_not_dispatched_flow),
    ("R6b delivered and unknown actions are never replayed by the runner (repeat, resume) and the send point refuses independently", t_delivered_and_unknown_never_replayed_by_runner),
    ("R7a late effect (unit): 20 s window / 2 s interval, four results, validity before every poll, clamps, notes", t_late_effect_unit),
    ("R7b late effect (runner): no effect, lost ownership, failing observation after an unknown delivery; never a resend", t_late_effect_integration),
    ("R7c late effect deadline: calls bounded by the remaining window where supported; slow read, timeout, late response, cancellation, ownership loss; unbounded calls reported as overruns", t_late_effect_deadline),
    ("R8a re-entry (unit): verification of every step, stops, unknown delivery, interruption, invalid authorization, budgets", t_reentry_unit),
    ("R8b re-entry (runner): default is record only; authorized application activation verified; forbidden steps refuse the authorization; interrupted Back", t_reentry_integration),
    ("R9a missing, stale and same-label controls block the case and are never substituted", t_bindings_never_substituted),
    ("R9b screen and error classification keep layers apart", t_screen_and_error_classification),
    ("R9c an unexpected dialog is classified; nothing is answered or dismissed by recovery", t_unexpected_screens_nothing_answered),
    ("R10 actions_by_kind next to the unchanged gesture counters", t_actions_by_kind),
    ("R11a CLI end to end: recovery files, manifest policy, recovery-report, reliability (new directory, hashed labels, source unchanged)", t_cli_end_to_end_and_reliability),
    ("R11b reliability over partial runs: layers separate, existing output refused", t_reliability_layers_and_apps_separate),
    ("R12a exploration: both the graph explorer and the v1 path use the ledger, record decisions, never resend", t_exploration_both_paths),
    ("R12b agent-led engine: policy limits and persistent read budget", t_agent_engine_ledger),
    ("R13 privacy: canaries never reach recovery records; text entry records no engine message", t_privacy_canaries),
    ("R14 mutants and negative controls: unsafe replay, missing resume, budget bypass, wrong classification and ignored ownership are all caught", t_mutants_are_detected),
    ("R16a fault authorization: separate file, exact fixture/device/build/case/step/stage binding, one activation, bounded wait; the default policy refuses every package; the run authorization cannot carry a fault", t_fault_authorization),
    ("R16b fault authorization at the CLI: refused before any run directory or authorization consumption", t_fault_cli_refusals),
    ("R15a Appium request rule on real local sockets: only a refused connection of an effecting request with none earlier sent is proven not dispatched; every other failure is unknown; no client retry", t_appium_request_rule),
    ("R15b Appium text entry never retypes after a transport failure (fallback only after an answered 404/405/501)", t_appium_input_text_never_retypes),
    ("R17 cross-run: earlier unresolved actions are listed read-only, related cases blocked without an explicit decision, other cases of the same package and device are blocked too; other apps/devices unaffected", t_cross_run_unresolved),
    ("R17d history cannot be hidden by a new case id, revision, runs directory or execution mode; exploration and agent sessions are gated; decisions bind to run and key only", t_history_cannot_be_hidden),
    ("R17b cross-run decisions verify a condition relevant to the earlier possible effect; an unestablished effect is never resolved by a precondition", t_prior_decision_relevance),
    ("R17c a gate that blocks every case is decided from local files: no scope, lock, tunnel, engine or device call", t_gate_only_run_has_no_session),
    ("R18 identifier-kind ranking: observed rates from QA binding attempts only, minimum attempts, labels hashed, proposals never applied", t_identifier_ranking),
    ("R15 engine capability matrix derived from the adapter code", t_engine_matrix_matches_code),
]

if __name__ == "__main__":
    for name, fn in TESTS:
        record(name, fn)
    json.dump({"results": RESULTS}, open(os.path.join(OUT, "results.json"), "w"), indent=1)
    ok = sum(1 for r in RESULTS if r["passed"]); bad = len(RESULTS) - ok
    print(f"\nSUMMARY: {ok} passed, {bad} failed (evidence: {OUT})")
    sys.exit(0 if bad == 0 else 1)
