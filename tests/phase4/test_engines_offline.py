#!/usr/bin/env python3
"""Phase 4 follow-up offline tests for roadmap item 3b: the Maestro and Mobile MCP adapters run the same reusable DFS core. A local fake MCP server (backed by
the graph simulator) stands in for the engines, so allow-lists, device binding, conversion, end-to-end DFS and the engine comparison are tested without a device.
Live engine runs are reported separately.

Run:  ME_TEST_OUT=<fresh absolute dir> python3 -B tests/phase4/test_engines_offline.py
"""
import sys
sys.dont_write_bytecode = True
import contextlib, glob, io, json, os, re, subprocess, tempfile, traceback

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCRIPTS = os.path.join(ROOT, "mobile-explorer", "scripts")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPTS)
OUT = os.environ.get("ME_TEST_OUT")
if not OUT or not os.path.isabs(OUT) or os.path.exists(os.path.join(OUT, "results.json")):
    print("set ME_TEST_OUT to a fresh absolute directory"); sys.exit(2)
os.makedirs(OUT, exist_ok=True)
import me, me_dfs, me_graph, me_state as S, engine_mcp, engine_mobilemcp, engine_maestro  # noqa: E402
from me_capture import Recorder                                                       # noqa: E402
from me_engine import EngineError                                                     # noqa: E402
from me_run import RunDir                                                             # noqa: E402
from me_runner import RunnerError, DeviceMismatch                                     # noqa: E402

PKG = "com.sim.app"
RESULTS = []
PHASE3 = os.path.join(ROOT, "runs/dev/phase4-followup-20261023-022241/02-engine-inspection")


def record(name, fn):
    try:
        info = fn() or {}
        RESULTS.append({"name": name, "passed": True, "info": info}); print("PASS", name)
    except Exception as e:
        RESULTS.append({"name": name, "passed": False, "error": f"{type(e).__name__}: {e}", "trace": traceback.format_exc()[-1800:]}); print("FAIL", name, type(e).__name__, str(e)[:300])


class FakeScope:
    """The parts of RunScope the adapters use. device_shell answers read-only system queries from the fake server's state file."""
    def __init__(self, statep, locked=True):
        self.lock = ("emulator-5554", "me-test", "x", 0) if locked else None
        self.run_id, self.host, self.device, self.statep, self.events = "me-20261023T000000-abcdef12", "fake-host", {"props": {"ro.product.model": "M"}}, statep, []

    def log(self, *a, **k):
        self.events.append((a, k))

    def device_shell(self, serial, cmd, timeout=20):
        st = json.load(open(self.statep)) if os.path.exists(self.statep) else {"package": PKG, "activity": ".Home", "kb": False}
        if cmd == "dumpsys activity activities":
            out = f"  mResumedActivity: ActivityRecord{{abc u0 {st['package']}/{st['activity']} t1}}\n"
        elif cmd == "dumpsys input_method":
            out = f"  mInputShown={'true' if st['kb'] else 'false'}\n"
        elif cmd == "wm size":
            out = "Physical size: 1080x2160\n"
        else:
            return {"status": "failed", "stdout": ""}
        return {"status": "ok", "stdout": out}


def adapter(kind, scenario="g-basic", locked=True):
    d = tempfile.mkdtemp(dir=OUT)
    logp = os.path.join(d, "calls.jsonl"); statep = logp + ".state"
    scope = FakeScope(statep, locked)
    mode = "mobile" if kind == "mobilemcp" else "maestro"
    cmds = []
    def opener(cmd):
        cmds.append(cmd)
        return [sys.executable, "-B", os.path.join(HERE, "fake_mcp_server.py"), mode, scenario, logp]
    cls = engine_mobilemcp.MobileMcpUI if kind == "mobilemcp" else engine_maestro.MaestroUI
    kw = {"sdk": "/sdk", "opener": opener}
    if kind == "maestro":
        kw["java"] = "/jdk"
    return cls(scope, "emulator-5554", **kw), scope, logp, cmds


def calls(logp):
    return [json.loads(l) for l in open(logp)] if os.path.exists(logp) else []


def explore(kind, scenario="g-basic", **kw):
    eng, scope, logp, cmds = adapter(kind, scenario)
    d = tempfile.mkdtemp(dir=OUT); run = RunDir(d, "r")
    eng.open(PKG, ".Home")
    ex = me_dfs.GraphExplorer(eng, run, PKG, settle_s=0, recorder=Recorder(run, eng, PKG, "simulated"), log=lambda m: None, **kw)
    try:
        r = ex.explore()
    finally:
        eng.close()
    return ex, r, run, calls(logp), cmds


# ---- E1 safety: lock binding, allow-lists, command hygiene ------------------------------------------------------------------------
def t_safety():
    for kind in ("mobilemcp", "maestro"):
        try:
            adapter(kind, locked=False); raise AssertionError("an adapter without a device lock was accepted")
        except RunnerError:
            pass
    eng, scope, logp, cmds = adapter("mobilemcp")
    scope.lock = ("other-9999", "x", "x", 0)
    try:
        engine_mobilemcp.MobileMcpUI(scope, "emulator-5554", sdk="/sdk"); raise AssertionError("mismatch accepted")
    except DeviceMismatch:
        pass
    # tools outside the allow-list are never callable (install, uninstall, cloud, location, clipboard, URL, logs, recording, ...)
    forbidden = ["mobile_install_app", "mobile_uninstall_app", "mobile_login_to_cloud_provider", "mobile_allocate_remote_device", "mobile_set_location", "mobile_clipboard",
                 "mobile_open_url", "mobile_get_device_logs", "mobile_start_screen_recording", "mobile_terminate_app", "mobile_fold_device", "mobile_set_orientation",
                 "mobile_batch_commands", "get_more_tools"]
    eng.open(PKG, ".Home")
    for t in forbidden:
        try:
            eng.mcp.call(t, {}); raise AssertionError(t)
        except EngineError as e:
            assert "allow-list" in str(e), t
    eng.close()
    em, _, logm, _ = adapter("maestro"); em.open(PKG, ".Home")
    for t in ("run_on_cloud", "list_cloud_devices", "get_cloud_run_status", "describe_cloud_run", "open_maestro_viewer", "cheat_sheet"):
        try:
            em.mcp.call(t, {}); raise AssertionError(t)
        except EngineError as e:
            assert "allow-list" in str(e), t
    em.close()
    assert set(engine_mobilemcp.ALLOWED) == {"mobile_list_available_devices", "mobile_get_foreground_app", "mobile_launch_app", "mobile_get_screen_size",
                                              "mobile_click_on_screen_at_coordinates", "mobile_list_elements_on_screen", "mobile_press_button", "mobile_swipe_on_screen",
                                              "mobile_type_keys", "mobile_take_screenshot"}
    assert set(engine_maestro.ALLOWED) == {"list_devices", "take_screenshot", "inspect_screen", "run"}
    # only the target package is activated, only plain synthetic text is typed, only BACK is pressed
    eng2, _, log2, _ = adapter("mobilemcp"); eng2.open(PKG, ".Home")
    for bad in ("hello\n", "é", "", "x;y", "a" * 70):
        try:
            eng2.input_text({"bounds": [0, 0, 10, 10]}, bad); raise AssertionError(bad)
        except EngineError as e:
            assert "refusing to type" in str(e)
    try:
        eng2.activate("other.app"); raise AssertionError
    except EngineError:
        pass
    eng2.back()
    assert [c["args"].get("button") for c in calls(log2) if c["tool"] == "mobile_press_button"] == ["BACK"]
    eng2.close()
    # the remote server carries this run's id (the runner reaps by it) and the command only contains the two allowed shell variables
    assert cmds and all(c.startswith("export ME_RUN_ID=me-20261023T000000-abcdef12; ") for c in cmds), cmds     # the remote server is tagged with this run's id
    assert "ME_RUN_ID" in open(os.path.join(SCRIPTS, "engine_mcp.py")).read()
    try:
        engine_mcp.McpStdio(FakeScope("/x"), "node x; rm -rf /", [], "t"); raise AssertionError("unsafe command accepted")
    except RunnerError:
        pass
    src = "".join(open(os.path.join(SCRIPTS, f)).read() for f in ("engine_mobilemcp.py", "engine_maestro.py", "engine_mcp.py"))
    for bad in ("install", "uninstall", "clear", "pm clear", "run_on_cloud", "mobile_open_url", "set_location"):
        assert not re.search(r'call\("' + bad, src), bad
    return {}


# ---- E2 conversion of real engine output --------------------------------------------------------------------------------------------
def t_conversion_real_output():
    mm = open(os.path.join(PHASE3, "mobilemcp", "mobile_list_elements_on_screen.txt")).read()
    items = engine_mobilemcp.parse_elements(mm)
    assert len(items) > 20 and all(len(i["bounds"]) == 4 for i in items)
    roots = engine_mcp.nest_flat(items)
    assert roots and sum(1 for _ in roots) < len(items), "containment nests the flat list"
    xml = engine_mcp.to_xml(roots, lambda r: "com.android.systemui", 1080, 2160)
    snap = S.snapshot(xml, "com.google.android.apps.nexuslauncher")
    assert snap["window"]["kind"] == "other_package"
    ma = json.loads(open(os.path.join(PHASE3, "maestro", "inspect_screen.txt")).read())
    tree = engine_maestro.convert(ma["elements"])
    assert tree and any(n["clickable"] for n in _flat(tree))
    xml2 = engine_mcp.to_xml(tree, lambda r: engine_mcp.McpUI._root_package(r, "com.google.android.apps.nexuslauncher"), 1080, 2160)
    assert 'package="com.android.systemui"' in xml2 and 'package="com.google.android.apps.nexuslauncher"' in xml2
    s2 = S.snapshot(xml2, "com.google.android.apps.nexuslauncher", ".Launcher")
    assert s2["display"] == [1080, 2160] and s2["elements"]
    return {"mobilemcp_items": len(items), "maestro_root_nodes": len(_flat(tree))}


def _flat(nodes):
    out = []
    for n in nodes:
        out.append(n); out += _flat(n.get("children", []))
    return out


def t_window_grouping():
    """Regression (live finding): a flat element list gives several top-level app nodes; the window kind must still be `main`, not a dialog."""
    def n(b, rid="", cls="android.widget.Button", text="x"):
        return {"cls": cls, "text": text, "desc": "", "rid": rid, "bounds": b, "clickable": True, "children": []}
    roots = [n([0, 0, 1080, 200], "a:id/t"), n([0, 200, 1080, 900], "a:id/b"), n([0, 900, 1080, 2028], "a:id/c"), n([0, 2028, 1080, 2160], "com.android.systemui:id/navigation_bar_frame")]
    pk = lambda r: engine_mcp.McpUI._root_package(r, "a")
    raw = S.snapshot(engine_mcp.to_xml(roots, pk, 1080, 2160), "a")
    grouped = S.snapshot(engine_mcp.to_xml(engine_mcp.McpUI._group_app_roots(roots, "a"), pk, 1080, 2160), "a")
    assert raw["window"]["kind"] != "main", "the defect this test pins down"
    assert grouped["window"]["kind"] == "main" and len(grouped["elements"]) == len(raw["elements"])
    one = engine_mcp.McpUI._group_app_roots(roots[:1] + roots[3:], "a")
    assert len(one) == 2, "a single app root is left alone"
    return {"raw_kind": raw["window"]["kind"], "grouped_kind": grouped["window"]["kind"]}


# ---- E3 the same reusable DFS core runs on both adapters ------------------------------------------------------------------------------
def t_dfs_on_adapters():
    d = tempfile.mkdtemp(dir=OUT); run = RunDir(d, "ref")
    from me_sim import GraphSimEngine
    e = GraphSimEngine("g-basic"); e.open(PKG, ".Home")
    ref = me_dfs.GraphExplorer(e, run, PKG, settle_s=0, recorder=Recorder(run, e, PKG, "simulated"), log=lambda m: None)
    rr = ref.explore()
    out = {}
    for kind in ("mobilemcp", "maestro"):
        ex, r, rn, cl, cmds = explore(kind)
        assert r["states"] == rr["states"] == 6 and r["termination"]["reason"] == "completed", (kind, r)
        names = {c["tool"] for c in cl}
        assert names <= (set(engine_mobilemcp.ALLOWED) if kind == "mobilemcp" else set(engine_maestro.ALLOWED) | {"run.yaml"}), names
        t = json.load(open(rn.p("traversal.json")))
        assert t["engine_capabilities"]["engine"] in ("Mobile MCP", "Maestro")
        # the engines cannot report the end of a scroll: the scan ends on an unchanged viewport and says so (unresolved), instead of claiming completeness
        cov = ex.coverage[0]
        assert cov["stop"] == "repeated_viewport" and cov["resolved"] is False and "did not confirm the end" in cov["note"], cov
        assert r["result_class"] == "partial_unresolved_or_blocked"
        out[kind] = {"states": r["states"], "calls": len(cl), "stop": cov["stop"]}
    # tool calls are the only way the adapters act: a tap is a coordinate tap, BACK is the BACK key
    exm, rm, rnm, clm, _ = explore("mobilemcp")
    assert any(c["tool"] == "mobile_click_on_screen_at_coordinates" for c in clm) and any(c["tool"] == "mobile_press_button" and c["args"]["button"] == "BACK" for c in clm)
    exa, ra, rna, cla, _ = explore("maestro")
    y = [c["args"]["yaml"] for c in cla if c["tool"] == "run"]
    assert all(re.fullmatch(r"\d+%,\d+%", m) for x in [c["args"]["yaml"] for c in cla if c["tool"] == "run"] for m in re.findall(r'(?:point|start|end): "([^"]*)"', x)), "percent points are whole numbers"
    assert y and all(x.startswith("appId: " + PKG + "\n---\n") for x in y), "every flow carries the config section Maestro requires"
    y = [x.split("---\n", 1)[1] for x in y]
    assert any("tapOn" in x and "point:" in x for x in y) and any(x.strip() == "- back" for x in y) and not any("clearState" in x or "uninstall" in x.lower() for x in y)
    assert all("stopApp: false" in x for x in y if "launchApp" in x)
    return out


# ---- E4 text input, dialogs and counters through an adapter ------------------------------------------------------------------------------
def t_input_through_adapter():
    import me_input
    pol = me_input.InputPolicy({"enabled": True, "fields": [{"id": "demo", "resource_id": "id/field", "label": "type something", "value": "ME-test-1"}]})
    for kind in ("mobilemcp", "maestro"):
        eng, scope, logp, cmds = adapter(kind, "g-form")
        d = tempfile.mkdtemp(dir=OUT); run = RunDir(d, "r"); eng.open(PKG, ".Home")
        ex = me_dfs.GraphExplorer(eng, run, PKG, settle_s=0, recorder=Recorder(run, eng, PKG, "simulated"), log=lambda m: None, input_policy=pol)
        r = ex.explore(); eng.close()
        cl = calls(logp)
        typed = [c for c in cl if c["tool"] == "mobile_type_keys"] if kind == "mobilemcp" else [c for c in cl if c["tool"] == "run.yaml" and "inputText" in c["args"]["yaml"]]
        assert len(typed) == 1, (kind, typed)
        if kind == "mobilemcp":
            assert typed[0]["args"]["submit"] is False and typed[0]["args"]["text"] == "ME-test-1"
        assert r["inputs_typed"] == 1 and ex.inputs[0]["typed_ok"] and ex.inputs[0]["value"] == "ME-test-1", (kind, ex.inputs)
    return {}


# ---- E5 engine comparison tool -------------------------------------------------------------------------------------------------------------
def t_engine_compare():
    runs = []
    for kind in ("mobilemcp", "maestro"):
        ex, r, rn, cl, _ = explore(kind)
        man = json.load(open(rn.p("manifest.json"))) if os.path.exists(rn.p("manifest.json")) else {}
        rn.update_manifest(engine=kind, target={"package": PKG})
        runs.append(rn.path)
    d = tempfile.mkdtemp(dir=OUT); run = RunDir(d, "ref")
    from me_sim import GraphSimEngine
    e = GraphSimEngine("g-basic"); e.open(PKG, ".Home")
    ref = me_dfs.GraphExplorer(e, run, PKG, settle_s=0, recorder=Recorder(run, e, PKG, "simulated"), log=lambda m: None); ref.explore()
    run.update_manifest(engine="appium", target={"package": PKG})
    allruns = [run.path] + runs
    c = me_graph.engine_compare(allruns)
    assert [r["engine"] for r in c["rows"]] == ["appium", "mobilemcp", "maestro"]
    for row in c["rows"][1:]:
        assert row["screens"] == c["rows"][0]["screens"] and not row["screens_missing_vs_first"] and not row["screens_only_vs_first"], row
        assert row["unresolved"], "the engines cannot confirm the end of a scroll: reported"
        assert row["capabilities"] and "equivalence is not claimed" in c["note"]
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
        rc = me.main(["compare-engines"] + allruns)
    body = json.loads(buf.getvalue())
    assert rc == 0 and body["read_only"] and len(body["rows"]) == 3
    return {"rows": [r["engine"] for r in c["rows"]]}


# ---- E6 CLI guards ---------------------------------------------------------------------------------------------------------------------------
def t_cli_guards():
    for eng in ("maestro", "mobilemcp"):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
            rc = me.main(["--runs-dir", tempfile.mkdtemp(dir=OUT), "explore", "--engine", eng, "--package", "com.example.app"])
        b = json.loads(buf.getvalue())
        assert rc == 64 and b["error"]["code"] == "authorization_required", (eng, b)
    return {}


def t_engine_diagnostics():
    eng, scope, logp, cmds = adapter("maestro")
    eng.open(PKG, ".Home")
    eng.observe()
    d = eng.diagnostics()
    assert d["engine"] == "maestro" and d["returncode"] is None and "stderr_tail" in d, d
    eng.mcp.p.terminate(); eng.mcp.p.wait(timeout=10)
    d2 = eng.diagnostics()
    assert d2["returncode"] is not None, "the exit status of a server that ended is kept"
    import me
    run = RunDir(tempfile.mkdtemp(dir=OUT), "diag")
    me._save_engine_diagnostics(run, eng)
    assert json.load(open(run.p("logs", "engine-diagnostics.json")))["returncode"] == d2["returncode"]
    eng.close()
    return {}


def t_maestro_recycle():
    """The emulator's livelock watchdog kills adbd about 10 minutes into a Maestro session (found live). ME re-opens its own session on a schedule and once after a
    lost UiAutomation read; an action is never retried."""
    d = tempfile.mkdtemp(dir=OUT)
    logp, failp, starts, procs, now = os.path.join(d, "calls.jsonl"), os.path.join(d, "fail"), [], [], [0.0]
    scope = FakeScope(logp + ".state")
    def opener(cmd):
        starts.append(cmd)
        p = [sys.executable, "-B", os.path.join(HERE, "fake_mcp_server.py"), "maestro", "g-basic", logp, failp]
        procs.append(p)
        return p
    eng = engine_maestro.MaestroUI(scope, "emulator-5554", sdk="/sdk", java="/jdk", opener=opener, clock=lambda: now[0], recycle_s=100.0)
    eng.open(PKG, ".Home")
    old = eng.mcp
    assert len(starts) == 1 and eng.observe()["elements"]
    now[0] = 50.0
    eng.observe()
    assert len(starts) == 1 and not eng.recycles, "not due yet"
    now[0] = 110.0
    assert eng.observe()["elements"] and len(starts) == 2 and eng.recycles[0]["why"].startswith("scheduled"), eng.recycles
    assert old.p.poll() is not None, "the old session was closed and has exited before the new one started"
    # a lost UiAutomation read recycles once and succeeds
    open(failp, "w").write("1")
    now[0] = 120.0
    assert eng.observe()["elements"] and eng.recycles[-1]["why"].startswith("recovery") and len(starts) == 3
    # it recycles once only: a second consecutive failure is reported
    open(failp, "w").write("2")
    try:
        eng.observe()
        raise AssertionError("a second consecutive loss must be reported")
    except EngineError as e:
        assert "UiAutomation not connected" in str(e)
    open(failp, "w").write("0")
    # an action is never retried through a recycle
    n = len(starts)
    eng.tap({"key": "k", "bounds": [10, 10, 20, 20]})
    assert len(starts) == n
    assert "session_recycle" in engine_maestro.MaestroUI.capabilities
    # Mobile MCP has no such limit and is never recycled
    m, mscope, mlog, mcmds = adapter("mobilemcp")
    m.open(PKG, ".Home")
    assert m.recycle_s is None and not m.recycle_due()
    eng.close()
    return {"recycles": len(eng.recycles)}


TESTS = [("E1 adapters: device lock binding, tool allow-lists, command hygiene, synthetic text only, BACK only", t_safety),
         ("E2 conversion of real Mobile MCP and Maestro output into the shared hierarchy model", t_conversion_real_output),
         ("E3 the same reusable DFS core runs on both adapters; unsupported end-of-scroll signal reported, not hidden", t_dfs_on_adapters),
         ("E4 allow-listed text input through both adapters, nothing submitted", t_input_through_adapter),
         ("E5 engine comparison: screens matched by label signature, capabilities listed, no equivalence claimed", t_engine_compare),
         ("E6 CLI: real engines need --authorized", t_cli_guards),
         ("E9 an engine failure keeps the server's own output and exit status with the run", t_engine_diagnostics),
         ("E8 Maestro: own session re-opened on a schedule and after a lost UiAutomation read; actions never retried", t_maestro_recycle),
         ("E7 flat element lists: the app's top-level nodes form one window (no false dialog)", t_window_grouping)]

if __name__ == "__main__":
    for name, fn in TESTS:
        record(name, fn)
    json.dump({"results": RESULTS}, open(os.path.join(OUT, "results.json"), "w"), indent=1)
    ok = sum(1 for r in RESULTS if r["passed"]); bad = len(RESULTS) - ok
    print(f"\nSUMMARY: {ok} passed, {bad} failed (evidence: {OUT})")
    sys.exit(0 if bad == 0 else 1)
