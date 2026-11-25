#!/usr/bin/env python3
"""Phase 4 follow-up offline tests: report classes, list-action identity across viewports, scroll axis ambiguity, recovery accounting, the explicit
fixture dialog exception. Simulated scenarios (source=simulated); the defect reproductions run the saved pre-follow-up scripts.

Run:  ME_TEST_OUT=<fresh absolute dir> ME_BEFORE_SCRIPTS=<dir with the pre-follow-up scripts> python3 -B tests/phase4/test_followup_offline.py
"""
import sys
sys.dont_write_bytecode = True
import contextlib, glob, io, json, os, re, tempfile, traceback, types

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCRIPTS = os.path.join(ROOT, "mobile-explorer", "scripts")
sys.path.insert(0, SCRIPTS)
OUT = os.environ.get("ME_TEST_OUT")
if not OUT or not os.path.isabs(OUT) or os.path.exists(os.path.join(OUT, "results.json")):
    print("set ME_TEST_OUT to a fresh absolute directory"); sys.exit(2)
os.makedirs(OUT, exist_ok=True)
import me, me_dfs                                                                     # noqa: E402
from me_capture import Recorder                                                       # noqa: E402
from me_run import RunDir                                                             # noqa: E402
from me_sim import GraphSimEngine                                                     # noqa: E402

PKG = "com.sim.app"
RESULTS = []


def record(name, fn):
    try:
        info = fn() or {}
        RESULTS.append({"name": name, "passed": True, "info": info}); print("PASS", name)
    except Exception as e:
        RESULTS.append({"name": name, "passed": False, "error": f"{type(e).__name__}: {e}", "trace": traceback.format_exc()[-1800:]}); print("FAIL", name, type(e).__name__, str(e)[:300])


def go(scenario, engine=None, cls=None, budget=None, **kw):
    d = tempfile.mkdtemp(dir=OUT); run = RunDir(d, "r")
    e = engine or GraphSimEngine(scenario)
    e.open(PKG, ".Home")
    ex = (cls or me_dfs.GraphExplorer)(e, run, PKG, budget, settle_s=0, recorder=Recorder(run, e, PKG, "simulated"), log=lambda m: None, **kw)
    return ex, ex.explore(), e, run


def jl(run, rel):
    p = run.p(rel)
    return [json.loads(l) for l in open(p)] if os.path.exists(p) else []


def cli(argv):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
        rc = me.main(argv)
    return rc, json.loads(buf.getvalue())


def old_explorer():
    """The explorer exactly as it was before this follow-up (saved scripts), to reproduce the defects."""
    before = os.environ.get("ME_BEFORE_SCRIPTS")
    assert before and os.path.exists(os.path.join(before, "me_dfs.py")), "ME_BEFORE_SCRIPTS must hold the pre-follow-up me_dfs.py"
    mod = types.ModuleType("me_dfs_before")
    exec(compile(open(os.path.join(before, "me_dfs.py")).read(), "me_dfs_before", "exec"), mod.__dict__)
    return mod.GraphExplorer


# ---- F1 the three report classes ----------------------------------------------------------------------------------------
def t_result_classes():
    ex, r, e, run = go("g-basic")
    assert r["result_class"] == "complete_no_unresolved" and r["eligible_traversal_finished"] is True and r["exploration_complete"] is True
    ex2, r2, _, run2 = go("g-gap")                                   # traversal finished, scroll coverage unresolved
    assert r2["result_class"] == "partial_unresolved_or_blocked" and r2["eligible_traversal_finished"] is True
    ex3, r3, _, _ = go("g-sheet")                                    # blocked sheet
    assert r3["result_class"] == "partial_unresolved_or_blocked" and r3["blocked_frontiers"] == 1
    ex4, r4, _, run4 = go("g-basic", budget={"max_actions": 2})      # stopped early
    assert r4["result_class"] == "incomplete_stopped" and r4["eligible_traversal_finished"] is False
    t = json.load(open(run2.p("traversal.json")))
    assert t["result_class"] == "partial_unresolved_or_blocked" and t["completeness"] == "partial" and t["eligible_traversal_finished"] is True
    rc, b = cli(["--runs-dir", tempfile.mkdtemp(dir=OUT), "explore", "--engine", "simulated", "--scenario", "g-gap", "--settle-seconds", "0"])
    assert rc == 3 and b["status"] == "partial" and b["counts"]["result_class"] == "partial_unresolved_or_blocked" and b["counts"]["eligible_traversal_finished"] is True
    rc, b = cli(["--runs-dir", tempfile.mkdtemp(dir=OUT), "explore", "--engine", "simulated", "--scenario", "g-basic", "--settle-seconds", "0"])
    assert rc == 0 and b["counts"]["result_class"] == "complete_no_unresolved"
    return {"classes": [r["result_class"], r2["result_class"], r3["result_class"], r4["result_class"]]}


# ---- F2 list-action identity across viewports ----------------------------------------------------------------------------------
def t_list_identity():
    # defect reproduction: two different actionable rows with the same label, never visible together, were merged into one action
    Old = old_explorer()
    exo, ro, eo, runo = go("g-farrows", cls=Old)
    assert ro["states"] == 2, "the pre-follow-up explorer loses one of the two 'Edit' rows"
    ex, r, e, run = go("g-farrows")
    assert r["states"] == 3, "both distinct rows are explored"
    al = [a for a in jl(run, "actions/actions.jsonl") if a.get("type") == "tap" and a["element"]["text"] == "Edit"]
    assert len(al) == 2 and len({a["action_key"] for a in al}) == 2 and {a["outcome"] for a in al} == {"new_state"}, al
    cov = ex.coverage[0]
    assert cov["resolved"] and cov["identity"]["ambiguous_groups"] == 0 and cov["identity"]["merged_same_row"] >= 1, cov
    # the same row seen in two overlapping viewports is one action (known scroll distance), not two
    assert len([a for a in al if a["viewport"]["n"] >= 2]) == 1
    texts = {t for s in ex.by_id.values() for cid in s["captures"] for t in [e2["text"] for e2 in json.load(open(run.p("captures", cid + ".json")))["elements"]]}
    assert {"first edit", "second edit"} <= texts
    # rows that cannot be told apart (no anchor, unknown scroll distance): every occurrence is kept and the coverage is unresolved, never claimed complete
    ex2, r2, e2, run2 = go("g-repeat")
    c2 = ex2.coverage[0]
    assert r2["states"] == 10 and c2["resolved"] is False and c2["identity"]["ambiguous_groups"] == 1 and "cannot be told apart" in c2["note"], c2
    assert r2["result_class"] == "partial_unresolved_or_blocked" and r2["unresolved_coverage"] == 1
    # identical rows inside ONE viewport are different rows (position) and are not doubtful
    ex3, r3, _, _ = go("g-short")
    assert r3["unresolved_coverage"] == 0
    # tests that detect lost actions: every clickable target of the list is reached (or the loss is reported as unresolved)
    reached = {s["activity"] for s in ex.by_id.values()}
    assert {".E1", ".E2"} <= reached
    return {"old_states": ro["states"], "new_states": r["states"], "ambiguous_blind_rows": c2["identity"]}


# ---- F3 scroll axis ambiguity ------------------------------------------------------------------------------------------------------
def t_axis_ambiguity():
    Old = old_explorer()
    exo, ro, eo, runo = go("g-drawer", cls=Old)
    assert exo.coverage[0]["axis"] == "horizontal", "the pre-follow-up explorer took a sliding panel for a horizontal scroll axis"
    ex, r, e, run = go("g-drawer")
    c = ex.coverage[0]
    assert c["axis"] == "none" and c["stop"] == "ambiguous_motion" and c["resolved"] is False and "own bounds" in c["note"], c
    g = jl(run, "actions/scroll.jsonl")
    amb = [x for x in g if x.get("ambiguous")]
    assert amb and all(not x["moved"] and "container's own bounds changed" in x["basis"] for x in amb), g
    assert r["result_class"] == "partial_unresolved_or_blocked"
    # a genuine horizontal carousel is still recognised and resolved
    ex2, r2, _, _ = go("g-horizontal")
    assert ex2.coverage[0]["axis"] == "horizontal" and ex2.coverage[0]["resolved"] and not [x for x in jl(go("g-horizontal")[3], "actions/scroll.jsonl") if x.get("ambiguous")]
    return {"old_axis": exo.coverage[0]["axis"], "new_stop": c["stop"]}


# ---- F4 recovery accounting and correctness ---------------------------------------------------------------------------------------------
def t_recovery_accounting():
    ex, r, e, run = go("g-farrows")
    rec = r["recovery"]
    assert {"restores", "back_presses", "replays", "app_exits", "activations", "direct"} <= set(rec)
    al = jl(run, "actions/actions.jsonl")
    backs_in_actions = sum((a.get("restore") or {}).get("back_presses", 0) for a in al if a.get("seq"))
    assert rec["back_presses"] >= backs_in_actions - 0 and rec["restores"] >= len([a for a in al if a.get("restore")]), (rec, backs_in_actions)
    # ordinary BACK navigation (the BACK candidate action) is separate from recovery presses
    assert any(a.get("type") == "back" for a in al) and r["actions_attempted"] == len([a for a in al if a.get("seq")])
    # every restore reached the intended family: all recorded restores are ok, and no action failed at its verification
    assert all((a.get("restore") or {"ok": True}).get("ok") for a in al) and not any(a.get("reason") == "viewport_verify_failed" for a in al)
    # a restore from a known ancestor continues the recorded path instead of pressing BACK (no app exit in a stack-based app)
    assert rec["direct"] >= 1 and rec["app_exits"] == 0 and rec["replays"] == 0, rec
    # typed state is not lost by navigation in the simulated form app: the value is still there after the restores
    import me_input
    pol = me_input.InputPolicy({"enabled": True, "fields": [{"id": "demo", "resource_id": "id/field", "label": "type something", "value": "ME-test-1"}]})
    exf, rf, ef, runf = go("g-form", input_policy=pol)
    assert ef.values.get(("HOME", "id/field")) == "ME-test-1" and rf["recovery"]["restores"] >= 1
    # the traversal and memory carry the counters
    assert json.load(open(run.p("traversal.json")))["recovery"] == rec
    return {"recovery": rec}


# ---- F5 the explicit fixture dialog exception --------------------------------------------------------------------------------------------
def policy_file(data):
    d = tempfile.mkdtemp(dir=OUT); p = os.path.join(d, "pol.json"); json.dump(data, open(p, "w")); return p


def t_dialog_exception():
    ex, r, e, run = go("g-sheet")
    assert r["blocked_frontiers"] == 1 and ("tap", "Close sheet") not in e.log, "without a policy exception the generic list does not know 'Close sheet'"
    sheet = next(s for s in ex.by_id.values() if s["dialog"] is not None)
    assert sheet["dialog"]["supported"] is False and sheet["status"] == "blocked_dialog"
    # with the explicit fixture-specific exception: dismissed, backtracking correct, frontier accurate, the look-alike button stays unsupported
    pol = policy_file({"target": PKG, "dialog_actions": [{"label": "^Close sheet$", "window_kinds": ["bottom_sheet"], "note": "fixture"}]})
    rc, b = cli(["--runs-dir", tempfile.mkdtemp(dir=OUT), "explore", "--engine", "simulated", "--scenario", "g-sheet", "--settle-seconds", "0", "--policy-file", pol])
    assert rc == 0 and b["counts"]["result_class"] == "complete_no_unresolved", b["counts"]
    run_dir = b["run_dir"]
    al = [json.loads(l) for l in open(run_dir + "/actions/actions.jsonl")]
    by = {(a["element"]["text"], a["outcome"]) for a in al}
    assert ("Close sheet", "known_state") in by and ("Close account", "skipped_dialog_unsupported") in by, by
    t = json.load(open(run_dir + "/traversal.json"))
    assert not t["blocked_frontiers"] and not [f for f in t["frontier"] if f["status"] in ("pending", "blocked", "unknown_delivery")], t["frontier"]
    sh = next(json.load(open(f)) for f in glob.glob(run_dir + "/states/S*.json") if json.load(open(f))["dialog"] is not None)
    assert sh["dialog"]["supported"] and sh["dialog"]["policy_exceptions_used"] == ["Close sheet"] and sh["status"] in ("exhausted", "dead_end")
    assert t["settings"]["dialog_exceptions"][0]["label"] == "^Close sheet$"
    # the HOME state is restored after the dismissal and the Tick button is still explored
    assert any(a["element"]["text"] == "Tick" and a["outcome"] == "no_change" for a in al)
    # the exception is explicit and narrow: broad, unanchored or wrong-target entries are refused
    for bad in ("close", "^close.*$", "^Close (sheet|dialog)$", ".*", "^Close sheet$\n"):
        rc, b2 = cli(["--runs-dir", tempfile.mkdtemp(dir=OUT), "explore", "--engine", "simulated", "--scenario", "g-sheet", "--settle-seconds", "0",
                      "--policy-file", policy_file({"target": PKG, "dialog_actions": [{"label": bad}]})])
        assert rc == 64 and "dialog_actions" in json.dumps(b2), (bad, rc)
    rc, b3 = cli(["--runs-dir", tempfile.mkdtemp(dir=OUT), "explore", "--engine", "simulated", "--scenario", "g-sheet", "--settle-seconds", "0",
                  "--policy-file", policy_file({"target": "other.pkg", "dialog_actions": [{"label": "^Close sheet$"}]})])
    assert rc == 64
    # the shipped fixture policy parses and names exactly one action
    fx = json.load(open(os.path.join(ROOT, "setup/policies/me.fixture.statelab.json")))
    assert fx["target"] == "me.fixture.statelab" and [a["label"] for a in fx["dialog_actions"]] == ["^Close sheet$"] and "deny_pattern" not in fx
    # an arbitrary 'close'-like button in a supported dialog is not allowed by the generic rules
    assert not me_dfs.DIALOG_SAFE.match("Close account")
    return {}


TESTS = [("F1 three report classes: finished without unresolved, partial (blocked or unresolved), incomplete (stopped)", t_result_classes),
         ("F2 list identity: distinct rows with a repeated label are not lost across viewports; undistinguishable rows stay unresolved", t_list_identity),
         ("F3 scroll axis: a sliding panel is not a scroll axis; genuine carousels still are", t_axis_ambiguity),
         ("F4 recovery accounting; restores reach the intended family; BACK actions separate from recovery; no state lost", t_recovery_accounting),
         ("F5 explicit fixture dialog exception: narrow, validated, dismisses the sheet, accurate frontier", t_dialog_exception)]

if __name__ == "__main__":
    for name, fn in TESTS:
        record(name, fn)
    json.dump({"results": RESULTS}, open(os.path.join(OUT, "results.json"), "w"), indent=1)
    ok = sum(1 for r in RESULTS if r["passed"]); bad = len(RESULTS) - ok
    print(f"\nSUMMARY: {ok} passed, {bad} failed (evidence: {OUT})")
    sys.exit(0 if bad == 0 else 1)
