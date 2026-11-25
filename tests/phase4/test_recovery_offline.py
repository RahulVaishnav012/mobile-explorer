#!/usr/bin/env python3
"""Phase 4 follow-up: runtime-led recovery after gestures that change the screen, and recovery along verified recorded tap routes (target-neutral).
Reproduces the old defects on the pre-fix scripts (ME_BEFORE_RECOVERY = the directory holding the pre-fix `scripts`) and shows the corrected code does not have them.

Run:  ME_BEFORE_RECOVERY=<dir> ME_TEST_OUT=<fresh absolute dir> python3 -B tests/phase4/test_recovery_offline.py     (tests/run_offline.py sets both)
"""
import sys
sys.dont_write_bytecode = True
import importlib, json, os, shutil, subprocess, tempfile, traceback

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCRIPTS = os.path.join(ROOT, "mobile-explorer", "scripts")
OUT = os.environ.get("ME_TEST_OUT")
BEFORE = os.environ.get("ME_BEFORE_RECOVERY")
if not OUT or not os.path.isabs(OUT) or os.path.exists(os.path.join(OUT, "results.json")):
    print("set ME_TEST_OUT to a fresh absolute directory"); sys.exit(2)
if not BEFORE or not os.path.isfile(os.path.join(BEFORE, "me_dfs.py")):
    print("set ME_BEFORE_RECOVERY to the directory holding the pre-fix scripts (me_dfs.py)"); sys.exit(2)
os.makedirs(OUT, exist_ok=True)
RESULTS, PKG = [], "com.sim.app"


def record(name, fn):
    try:
        info = fn() or {}
        RESULTS.append({"name": name, "passed": True, "info": info}); print("PASS", name)
    except Exception as e:
        RESULTS.append({"name": name, "passed": False, "error": f"{type(e).__name__}: {e}", "trace": traceback.format_exc()[-1800:]}); print("FAIL", name, type(e).__name__, str(e)[:300])


def run_explorer(scripts, scenario):
    """Run the runtime-led explorer from `scripts` on a simulator scenario in a fresh interpreter (the two code bases share module names). -> dict"""
    d = tempfile.mkdtemp(dir=OUT)
    code = f'''
import sys, json
sys.dont_write_bytecode = True
sys.path.insert(0, {scripts!r})
import me_dfs
from me_sim import GraphSimEngine
from me_run import RunDir
from me_capture import Recorder
run = RunDir({d!r}, "r")
e = GraphSimEngine({scenario!r}); e.open({PKG!r}, ".Home")
ex = me_dfs.GraphExplorer(e, run, {PKG!r}, settle_s=0, recorder=Recorder(run, e, {PKG!r}, "simulated"), log=lambda m: None, sleep=lambda x: None)
r = ex.explore()
print(json.dumps({{"class": r["result_class"], "termination": r["termination"]["reason"], "states": r["states"], "recovery": r["recovery"],
    "coverage": [(c["state"], c["stop"]) for c in ex.coverage], "log": ex.recovery_log if hasattr(ex, "recovery_log") else None,
    "tables": {{sid: [(a["type"], a["label"], a["status"]) for a in ex.tab[sid] if a["type"] != "back"] for sid in ex.order}},
    "edges": sorted((x["from"], x["to"], x.get("key")) for x in ex.edges), "run_dir": run.path}}))
'''
    r = subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, text=True, timeout=300)
    if r.returncode != 0:
        raise AssertionError(r.stderr[-600:])
    return json.loads(r.stdout.strip().splitlines()[-1])


def t_drawer_stale_container():
    old, new = run_explorer(BEFORE, "g-tabdrawer"), run_explorer(SCRIPTS, "g-tabdrawer")
    menu_old, menu_new = old["tables"]["S0003"], new["tables"]["S0003"]
    assert any(l.startswith("Line ") for _, l, _ in menu_old), "the old explorer attributes the underlying page's rows to the drawer (stale container information)"
    assert not any(l in ("Open Home", "Open Page") for _, l, _ in menu_old), "and never finds the drawer's own items"
    assert [l for _, l, _ in menu_new] == ["Open Home", "Open Page"] and all(st == "done" for _, _, st in menu_new), menu_new
    assert not any(l.startswith("Line ") for _, l, _ in menu_new)
    assert ("S0003", "screen_changed") in [tuple(c) for c in new["coverage"]] and ("S0003", "screen_changed") not in [tuple(c) for c in old["coverage"]]
    assert new["termination"] == "completed" and new["class"] == "partial_unresolved_or_blocked", "the screen change is unresolved coverage, reported"
    return {"old_menu": [l for _, l, _ in menu_old], "new_menu": [l for _, l, _ in menu_new]}


def t_tab_bar_recovery_without_back():
    old, new = run_explorer(BEFORE, "g-tabs"), run_explorer(SCRIPTS, "g-tabs")
    assert old["recovery"]["back_presses"] > 0, "the old explorer recovers with BACK presses across a tab bar"
    assert new["recovery"]["back_presses"] == 0 and new["recovery"]["routes"] >= 1, new["recovery"]
    assert old["states"] == new["states"] == 3 and old["edges"] == new["edges"] and new["class"] == old["class"], "same graph, same class"
    ev = [x["event"] for x in new["log"]]
    assert "route_planned" in ev and "step" in ev, "every recovery step is traced"
    planned = [x for x in new["log"] if x["event"] == "route_planned"][0]
    assert planned["back_untrusted"] and planned["steps"]
    return {"old_back": old["recovery"]["back_presses"], "new_routes": new["recovery"]["routes"]}


def t_stack_apps_unchanged():
    for sc in ("g-basic", "g-menu", "g-sheet", "g-dialogs", "g-cycle"):
        old, new = run_explorer(BEFORE, sc), run_explorer(SCRIPTS, sc)
        assert old["states"] == new["states"] and old["edges"] == new["edges"] and old["class"] == new["class"] and old["termination"] == new["termination"], (sc, old["class"], new["class"])
    return {}


def t_scroll_reports_screen_change():
    sys.path.insert(0, SCRIPTS)
    import me_dfs
    from me_sim import GraphSimEngine
    from me_run import RunDir
    from me_capture import Recorder
    run = RunDir(OUT, "unit")
    e = GraphSimEngine("g-tabdrawer"); e.open(PKG, ".Home")
    ex = me_dfs.GraphExplorer(e, run, PKG, settle_s=0, recorder=Recorder(run, e, PKG, "simulated"), log=lambda m: None, sleep=lambda x: None)
    e.stack = ["HOME", "PAGE", "MENU"]
    cur = ex._look()
    cref = ex._cref(cur[1])[0]
    obs, snap, moved, res = ex._scroll(cref, "left", cur, "test", None)
    assert res["_screen_changed"] is True, "a gesture that closes the drawer is reported as a changed screen"
    e.stack = ["HOME", "PAGE"]
    cur = ex._look()
    obs, snap, moved, res = ex._scroll(ex._cref(cur[1])[0], "down", cur, "test", None)
    assert res["_screen_changed"] is False, "an ordinary scroll is not"
    return {}


def t_route_never_replays_typing():
    sys.path.insert(0, SCRIPTS)
    import me_dfs
    from me_sim import GraphSimEngine
    from me_run import RunDir
    from me_capture import Recorder
    run = RunDir(OUT, "unit2")
    e = GraphSimEngine("g-tabs"); e.open(PKG, ".Home")
    ex = me_dfs.GraphExplorer(e, run, PKG, settle_s=0, recorder=Recorder(run, e, PKG, "simulated"), log=lambda m: None, sleep=lambda x: None)
    ex.explore()
    a, b = ex.by_id["S0001"], ex.by_id["S0003"]
    ex.edges = [x for x in ex.edges if not (x["from"] == "S0001" and x["to"] == "S0003")]
    ex.edges.append({"from": "S0001", "to": "S0003", "kind": "input", "key": "typed", "action": "A9999", "outcome": "new_state"})
    assert ex._tap_route(a, "S0003") is None or all(s["type"] == "tap" and s["key"] != "typed" for s in ex._tap_route(a, "S0003")), "an input edge is never part of a recovery route"
    return {}


def resume_with_empty_stack(scripts, prev):
    """Resume `prev` (a run directory whose memory has an empty stack and pending actions) with the code in `scripts`, in a fresh interpreter."""
    d = tempfile.mkdtemp(dir=OUT)
    code = f'''
import sys, json
sys.dont_write_bytecode = True
sys.path.insert(0, {scripts!r})
import me_dfs
from me_sim import GraphSimEngine
from me_run import RunDir
from me_capture import Recorder
run = RunDir({d!r}, "r")
e = GraphSimEngine("g-basic"); e.open({PKG!r}, ".Home")
ex = me_dfs.GraphExplorer(e, run, {PKG!r}, settle_s=0, recorder=Recorder(run, e, {PKG!r}, "simulated"), log=lambda m: None, sleep=lambda x: None)
ex.resume_from({prev!r})
r = ex.explore()
m = json.load(open(run.p("memory.json")))
print(json.dumps({{"termination": r["termination"]["reason"], "taps": len([c for c in e.log if c[0] == "tap"]), "pending": [f["label"] for f in m["frontier"] if f["status"] == "pending"]}}))
'''
    r = subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, text=True, timeout=300)
    if r.returncode != 0:
        raise AssertionError(r.stderr[-600:])
    return json.loads(r.stdout.strip().splitlines()[-1])


def t_resume_with_empty_stack_not_completed():
    """A run interrupted before it had a stack leaves pending actions and an empty stack: the old resume ended 'completed' without a single action."""
    done = run_explorer(SCRIPTS, "g-basic")["run_dir"]
    prev = tempfile.mkdtemp(dir=OUT)
    for f in os.listdir(done):
        src = os.path.join(done, f)
        (shutil.copytree if os.path.isdir(src) else shutil.copy)(src, os.path.join(prev, f))
    mem = json.load(open(os.path.join(prev, "memory.json")))
    n = 0
    for sid in mem["order"]:
        for a in mem["states"][sid]["actions"]:
            if a["type"] == "tap" and a["status"] == "done" and n < 3:
                a["status"], n = "pending", n + 1
    mem["stack"], mem["termination"] = [], {"reason": "interrupted", "detail": "Cancelled"}
    json.dump(mem, open(os.path.join(prev, "memory.json"), "w"))
    old, new = resume_with_empty_stack(BEFORE, prev), resume_with_empty_stack(SCRIPTS, prev)
    assert old["termination"] == "completed" and old["taps"] == 0 and len(old["pending"]) == 3, old
    assert new["taps"] >= 1 and not new["pending"] and new["termination"] == "completed", new
    return {"old": old, "new": new}


TESTS = [("R1 a gesture that closes a modal drawer: the old explorer uses stale container information, the corrected one stops, re-verifies and keeps the drawer's own candidates", t_drawer_stale_container),
         ("R2 tab bar: recovery along verified recorded tap routes instead of BACK presses, same graph and class", t_tab_bar_recovery_without_back),
         ("R3 stack-navigation scenarios give identical graphs and classes before and after", t_stack_apps_unchanged),
         ("R4 a scroll reports whether the screen itself changed", t_scroll_reports_screen_change),
         ("R5 recovery routes never include typing", t_route_never_replays_typing),
         ("R6 a resume from a memory with an empty stack and pending actions attempts them (the old resume ended 'completed' after zero actions)", t_resume_with_empty_stack_not_completed)]

if __name__ == "__main__":
    for name, fn in TESTS:
        record(name, fn)
    json.dump({"results": RESULTS}, open(os.path.join(OUT, "results.json"), "w"), indent=1)
    ok = sum(1 for r in RESULTS if r["passed"]); bad = len(RESULTS) - ok
    print(f"\nSUMMARY: {ok} passed, {bad} failed (evidence: {OUT})")
    sys.exit(0 if bad == 0 else 1)
