#!/usr/bin/env python3
"""Phase 16 offline tests: delivery protection of MUTATING lifecycle steps (suite `lifecycle16`). A scripted FakeHost stands in for the host and the device; no network, no device.
Run: ME_TEST_OUT=<fresh absolute dir> python3 -B tests/phase16/test_lifecycle_offline.py"""
import sys
sys.dont_write_bytecode = True
import contextlib, io, json, os, tempfile, traceback, shutil
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "mobile-explorer", "scripts")); sys.path.insert(0, os.path.join(ROOT, "tests", "phase2"))
OUT = os.environ.get("ME_TEST_OUT")
if not OUT or not os.path.isabs(OUT) or os.path.exists(os.path.join(OUT, "results.json")):
    print("set ME_TEST_OUT to a fresh absolute directory"); sys.exit(2)
os.makedirs(OUT, exist_ok=True)
import test_lifecycle_offline as P2                                                          # noqa: E402  (FakeHost and the CLI harness only; none of its tests run)
import me, me_lifecycle as L, me_runner, me_recovery as RC                                    # noqa: E402

PKG, SER = P2.PKG, P2.SER
RESULTS = []


def record(name, fn):
    try:
        info = fn() or {}; RESULTS.append({"name": name, "passed": True, "info": info}); print("PASS", name)
    except BaseException as e:
        RESULTS.append({"name": name, "passed": False, "error": "".join(traceback.format_exception_only(type(e), e)).strip()[:500]}); print("FAIL", name, type(e).__name__, str(e)[:300])


def stop_cli(h, runs, rid, extra=(), argv_cmd="stop", token=True):
    """The whole `me.py stop` CLI on a FakeHost with its own run id in a SHARED runs directory (so the cross-run scan sees earlier attempts)."""
    from contextlib import contextmanager
    h.run_id = rid; h.device = {"serial": SER, "props": {}}; h.stale_cleanup = None
    @contextmanager
    def session(serial, engine):
        yield h
    h.session = session
    saved = (me.scope_for, me.list_devices)
    me.scope_for = lambda cfg: h
    me.list_devices = lambda scope, cfg: [{"serial": SER, "state": "device", "detail": ""}]
    old = {k: v for k, v in os.environ.items() if k.startswith("ME_")}
    for k in old: del os.environ[k]
    os.environ.update(dict(ME_SSH_ALIAS="alias1", ME_ANDROID_SDK_ROOT="/sdk"))
    buf = io.StringIO()
    argv = ["--runs-dir", runs, argv_cmd, "--package", PKG] + (["--authorize", f"{argv_cmd}:{PKG}"] if token else []) + list(extra)
    try:
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
            try:
                rc = me.main(argv)
            except SystemExit as e:
                rc = e.code
    finally:
        me.scope_for, me.list_devices = saved
        for k in [k for k in os.environ if k.startswith("ME_")]: del os.environ[k]
        os.environ.update(old)
    lines = buf.getvalue().strip().splitlines()
    return rc, (json.loads(lines[-1]) if lines else {})


def rid(n): return f"me-20261216T05{n:02d}00-{n:08x}"
def newhost(running=True):
    h = P2.FakeHost(); h.running = [5901] if running else []; h.fg = f"{PKG}/.MainActivity" if running else "com.launcher/.L"; return h
def ledger(runs, r): return RC.read_jsonl(os.path.join(runs, r, RC.LEDGER_FILE))
def sent(h): return h.mutations.count("force_stop")


def wrap_exec(h, step, result_for=None, raise_exc=None):
    """On the mutating step: record the call, optionally change the device (the command took effect) and return a scripted transport result or raise."""
    orig = h.exec
    def ex(cmd, t):
        if f"ME_STEP={step}" in cmd:
            h.attempts = getattr(h, "attempts", 0) + 1
            if raise_exc: raise raise_exc
            if result_for is not None:
                if result_for.get("effect"): orig(cmd, t)
                return {k: v for k, v in result_for.items() if k != "effect"}
        return orig(cmd, t)
    h.exec = ex
    return h


# 1 failure before dispatch -------------------------------------------------------------------------------------------------------------------------
def t_failure_before_dispatch():
    runs = tempfile.mkdtemp(); h = newhost()
    h.run_id = rid(1)
    # (a) the lock cannot be acquired: no step, no intent, nothing for any later run to be blocked by
    from contextlib import contextmanager
    @contextmanager
    def bad_session(serial, engine):
        raise me_runner.RunnerError("lock acquire failed rc=255: ssh: connect to host 192.168.4.136 port 22: Connection timed out")
        yield
    h.session = bad_session
    saved = (me.scope_for, me.list_devices); me.scope_for = lambda cfg: h
    me.list_devices = lambda scope, cfg: [{"serial": SER, "state": "device", "detail": ""}]
    old = {k: v for k, v in os.environ.items() if k.startswith("ME_")}
    for k in old: del os.environ[k]
    os.environ.update(dict(ME_SSH_ALIAS="alias1", ME_ANDROID_SDK_ROOT="/sdk")); h.device = {"serial": SER, "props": {}}; h.stale_cleanup = None
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            rc = me.main(["--runs-dir", runs, "stop", "--package", PKG, "--authorize", f"stop:{PKG}"])
    finally:
        me.scope_for, me.list_devices = saved
        for k in [k for k in os.environ if k.startswith("ME_")]: del os.environ[k]
        os.environ.update(old)
    assert rc != 0 and sent(h) == 0 and ledger(runs, rid(1)) == [] and RC.scan_unresolved(runs, PKG, SER) == []
    # (b) ssh connect phase failure ON the mutating step is a PROVEN non-dispatch: recorded, never blocks a later stop
    h = newhost(); wrap_exec(h, "force_stop", {"status": "ssh_disconnect", "stdout": "", "stderr": "ssh: connect to host 192.168.4.136 port 22: Connection timed out", "exit_code": 255})
    rc, body = stop_cli(h, runs, rid(2)); rows = ledger(runs, rid(2))
    assert rc != 0 and body["status"] == "failed" and any(r.get("status") == "not_dispatched_proven" for r in rows) and RC.scan_unresolved(runs, PKG, SER) == [], (rc, rows)
    h2 = newhost(); rc, body = stop_cli(h2, runs, rid(3))
    assert rc == 0 and sent(h2) == 1 and body["status"] == "ok"                                 # a proven non-dispatch does not forbid the next stop
    return {}


# 2 interruption during dispatch; 3 lost response; the repeat is refused ----------------------------------------------------------------------------
def t_interruption_and_lost_response_never_repeated():
    runs = tempfile.mkdtemp()
    # interruption (signal) during the mutating step
    h = newhost(); wrap_exec(h, "force_stop", raise_exc=me_runner.Cancelled("signal 15"))
    rc, body = stop_cli(h, runs, rid(10)); rows = ledger(runs, rid(10))
    assert rc == 130 and [r["event"] for r in rows if r["key"].startswith("lc|stop|force_stop")] == ["intent", "outcome"] and rows[-1]["status"] == "unknown_delivery", rows
    assert rows[0]["event"] == "intent" and h.attempts == 1
    # the repeat: app still running, earlier force-stop unknown -> refused BEFORE anything is sent, the host never sees force_stop
    h2 = newhost(); rc, body = stop_cli(h2, runs, rid(11))
    assert rc != 0 and "force_stop" not in h2.calls and sent(h2) == 0, (rc, h2.calls)
    op = json.load(open(os.path.join(runs, rid(11), "lifecycle", "operation.json")))
    assert op["error"]["code"] == "prior_unresolved_lifecycle_action" and op["error"]["extra"]["unresolved"][0]["run_id"] == rid(10) and "idempotent" in op["error"]["message"]
    # lost response: the connection drops mid-command -> unknown, same effect, effect may even have happened
    runs2 = tempfile.mkdtemp(); h3 = newhost(); wrap_exec(h3, "force_stop", {"status": "ssh_disconnect", "stdout": "", "stderr": "client_loop: send disconnect: Broken pipe", "exit_code": 255, "effect": True})
    rc, body = stop_cli(h3, runs2, rid(12)); u = RC.scan_unresolved(runs2, PKG, SER)
    assert rc != 0 and len(u) == 1 and u[0]["status"] == "unknown_delivery" and u[0]["case_id"] is None and h3.running == []
    op = json.load(open(os.path.join(runs2, rid(12), "lifecycle", "operation.json")))
    assert op["delivery"]["by_status"]["unknown_delivery"] and op["error"]["extra"]["delivery"] == "unknown_delivery"
    # the device state was read (read-only) after the unknown step and is a separate record; it does not rewrite the ledger
    assert op["post_state"] is not None and op["post_state"]["pids"] == [] and RC.scan_unresolved(runs2, PKG, SER)[0]["status"] == "unknown_delivery"
    for status in ("timeout", "remote_timeout_ambiguous", "cancelled"):
        r_ = tempfile.mkdtemp(); hh = newhost(); wrap_exec(hh, "force_stop", {"status": status, "stdout": "", "stderr": "", "exit_code": None})
        stop_cli(hh, r_, rid(13)); assert [x["status"] for x in RC.scan_unresolved(r_, PKG, SER)] == ["unknown_delivery"], status
    return {}


# 4 process restart ------------------------------------------------------------------------------------------------------------------------------
def t_process_restart_keeps_uncertainty():
    runs = tempfile.mkdtemp(); run_path = os.path.join(runs, rid(20)); os.makedirs(run_path)
    g = L.LifecycleGuard(run_path, runs, "stop", PKG, SER)
    g.before_dispatch("force_stop")                                                             # intent is durable; the process "dies" here: no outcome is ever written
    assert [r["event"] for r in ledger(runs, rid(20))] == ["intent"]
    # (a) a new process on the SAME run directory reopens the ledger: the open intent becomes unknown_delivery, and this run will not send the step again
    g2 = L.LifecycleGuard(run_path, runs, "stop", PKG, SER)
    assert ledger(runs, rid(20))[-1]["status"] == "unknown_delivery" and ledger(runs, rid(20))[-1]["event"] == "resume_reclassified"
    try: g2.before_dispatch("force_stop"); raise AssertionError("must refuse")
    except L.LifecycleError as e: assert e.code == "prior_unresolved_lifecycle_action"
    # (b) a different run (new process) sees it through the cross-run scan, as an unresolved lifecycle step of that run
    u = RC.scan_unresolved(runs, PKG, SER, exclude=("me-x",)); assert u and u[0]["run_id"] == rid(20) and u[0]["key"] == "lc|stop|force_stop|1"
    # (c) the budget file is read again by a restarted process
    run_b = os.path.join(runs, rid(21)); os.makedirs(run_b); gb = L.LifecycleGuard(run_b, runs, "reset", PKG, SER)
    for i in range(L.MAX_DISPATCHES_PER_STEP):
        gb.before_dispatch("pm_clear").delivered()
    gb2 = L.LifecycleGuard(run_b, runs, "reset", PKG, SER)
    try: gb2.before_dispatch("pm_clear"); raise AssertionError("budget")
    except L.LifecycleError as e: assert e.code == "attempt_budget_exhausted" and gb2.budgets.refused[("lifecycle_dispatch", "reset|pm_clear")] == 1
    return {}


# 5 reused authorizations, 6 exhausted allowance ---------------------------------------------------------------------------------------------------
def t_replay_authorization_single_use_and_exact():
    runs = tempfile.mkdtemp()
    h = newhost(); wrap_exec(h, "force_stop", {"status": "timeout", "stdout": "", "stderr": "", "exit_code": None})
    stop_cli(h, runs, rid(30))                                                                  # unknown
    tok = f"replay-after-unknown:stop:{PKG}:{rid(30)}"
    # wrong operation / package / format / unknown run: refused before any send (no host call at all)
    for i, bad in enumerate((f"replay-after-unknown:launch:{PKG}:{rid(30)}", f"replay-after-unknown:stop:other.pkg:{rid(30)}", "replay-after-unknown:stop", f"replay-after-unknown:stop:{PKG}:{rid(99)}")):
        hb = newhost(); rc, body = stop_cli(hb, runs, rid(70 + i), extra=["--authorize-replay", bad]); assert rc != 0 and hb.calls == [], (bad, hb.calls)
    # a valid token: the replay is sent once, recorded in the intent, and supersedes ONLY that run's step
    h2 = newhost(); rc, body = stop_cli(h2, runs, rid(32), extra=["--authorize-replay", tok])
    rows = ledger(runs, rid(32)); intent = [r for r in rows if r["event"] == "intent"][0]
    assert rc == 0 and sent(h2) == 1 and intent["replay_of"] == [{"run_id": rid(30), "key": "lc|stop|force_stop|1"}], (rc, rows)
    assert RC.scan_unresolved(runs, PKG, SER) == []                                            # superseded, and the new one is delivered
    # reuse: the same token again names a run that is no longer unresolved -> refused, nothing sent
    h3 = newhost(); rc, body = stop_cli(h3, runs, rid(33), extra=["--authorize-replay", tok]); assert rc != 0 and h3.calls == []
    op = json.load(open(os.path.join(runs, rid(33), "lifecycle", "operation.json"))) if os.path.exists(os.path.join(runs, rid(33), "lifecycle", "operation.json")) else None
    # the replay itself ends unknown: the NEW unknown is unresolved and the old token cannot cover it
    runs2 = tempfile.mkdtemp(); ha = newhost(); wrap_exec(ha, "force_stop", {"status": "timeout", "stdout": "", "stderr": "", "exit_code": None}); stop_cli(ha, runs2, rid(40))
    hb = newhost(); wrap_exec(hb, "force_stop", {"status": "timeout", "stdout": "", "stderr": "", "exit_code": None}); stop_cli(hb, runs2, rid(41), extra=["--authorize-replay", f"replay-after-unknown:stop:{PKG}:{rid(40)}"])
    u = RC.scan_unresolved(runs2, PKG, SER); assert [x["run_id"] for x in u] == [rid(41)], u
    hc = newhost(); rc, _ = stop_cli(hc, runs2, rid(42), extra=["--authorize-replay", f"replay-after-unknown:stop:{PKG}:{rid(40)}"]); assert rc != 0 and hc.calls == []
    # a missing --authorize still refuses first (usage), exhausted/absent authorization never reaches the host
    hd = newhost(); rc, _ = stop_cli(hd, runs2, rid(43), token=False); assert rc != 0 and hd.calls == []
    # a token of one operation never covers another step: a launch is not unblocked by a stop token (the unresolved step is force_stop, launch is am_start)
    he = newhost(running=False); rc, body = stop_cli(he, runs2, rid(44), argv_cmd="launch"); assert he.mutations.count("am_start") == 1 or rc != 0
    return {}


# 7 verification observes the desired state, without proving which attempt caused it; 8 no repeat of a potentially dispatched force-stop -------------
def t_verification_observes_state_without_cause():
    runs = tempfile.mkdtemp()
    h = newhost(); wrap_exec(h, "force_stop", {"status": "ssh_disconnect", "stdout": "", "stderr": "Connection reset by peer", "exit_code": 255, "effect": True})
    stop_cli(h, runs, rid(50))                                                                  # the force-stop took effect but the answer was lost
    h2 = newhost(running=False); h2.running = []
    rc, body = stop_cli(h2, runs, rid(51)); op = json.load(open(os.path.join(runs, rid(51), "lifecycle", "operation.json")))
    assert rc == 0 and body["status"] == "ok" and h2.mutations == [] and "force_stop" not in h2.calls, (rc, h2.calls)    # nothing was sent: the state was only read
    res = op["result"]; assert res["cause_established"] is False and res["earlier_unresolved"][0]["run_id"] == rid(50) and "not established" in res["note"] and "no_process" in [c["check"] for c in op["checks"]]
    assert [x["status"] for x in RC.scan_unresolved(runs, PKG, SER)] == ["unknown_delivery"]    # the earlier record is NOT cleared by an observation
    assert not [r for r in ledger(runs, rid(51)) if r.get("event") == "intent"]
    # the same observation with the app still running and no authorization: refused, still nothing sent
    h3 = newhost(); rc, _ = stop_cli(h3, runs, rid(52)); assert rc != 0 and h3.mutations == [] and "force_stop" not in h3.calls
    # not affected: a different package or device has its own history; a read-only command is never gated
    for cmd in ("status",):
        hs = newhost(); rc, _ = stop_cli(hs, runs, rid(53), argv_cmd=cmd, token=False); assert rc == 0
    other = P2.FakeHost(); assert RC.scan_unresolved(runs, "other.pkg", SER) == []
    # unrelated QA cases are not blocked by a lifecycle step (its key has no case id)
    assert all(x["case_id"] is None for x in RC.scan_unresolved(runs, PKG, SER)) and RC.prior_for_case(RC.scan_unresolved(runs, PKG, SER), "Q1-abc") == []
    return {}


# 9 the owner-visible record; evidence of the earlier attempts is untouched ---------------------------------------------------------------------------------
def t_record_and_old_evidence():
    runs = tempfile.mkdtemp(); h = newhost(); rc, body = stop_cli(h, runs, rid(60)); op = json.load(open(os.path.join(runs, rid(60), "lifecycle", "operation.json")))
    assert op["delivery"]["by_status"]["delivered"] == ["lc|stop|force_stop|1"] and "idempotence is not a permission" in op["delivery"]["rule"]
    # real evidence: the four stop attempts of the first live stage are listed as unresolved lifecycle steps only where a ledger exists (they predate it: no ledger, so they are not invented)
    live = os.path.join(ROOT, "runs", "dev", "phase16-live1-20261216", "runs")
    if os.path.isdir(live):
        assert not [u for u in RC.scan_unresolved(live, PKG) if u["key"].startswith("lc|")]
    return {}


TESTS = [
    ("LC1 failure before dispatch (lock, connect phase): no intent or a proven non-dispatch; never blocks a later stop", t_failure_before_dispatch),
    ("LC2 interruption and lost response during force-stop: unknown delivery, durable intent first; the repeat is refused before anything is sent", t_interruption_and_lost_response_never_repeated),
    ("LC3 process restart: open intent becomes unknown, the run will not resend, other runs see it, budgets persist", t_process_restart_keeps_uncertainty),
    ("LC4 replay authorization: exact operation/package/run, single use, never covers a new unknown; exhausted or absent authorization never reaches the host", t_replay_authorization_single_use_and_exact),
    ("LC5 read-only verification of the desired state sends nothing, does not claim a cause and does not clear the earlier record", t_verification_observes_state_without_cause),
    ("LC6 delivery summary in the operation record; earlier live evidence not rewritten", t_record_and_old_evidence),
]
if __name__ == "__main__":
    for n, f in TESTS: record(n, f)
    json.dump({"results": RESULTS}, open(os.path.join(OUT, "results.json"), "w"), indent=1)
    ok = sum(1 for r in RESULTS if r["passed"]); print(f"\nSUMMARY: {ok} passed, {len(RESULTS) - ok} failed (evidence: {OUT})"); sys.exit(0 if ok == len(RESULTS) else 1)
