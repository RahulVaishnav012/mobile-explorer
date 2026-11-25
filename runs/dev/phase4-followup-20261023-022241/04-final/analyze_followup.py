"""Summarize the Phase 4 follow-up live stages (read-only). Usage: python3 -B analyze_followup.py <followup evidence dir>  (run from the project root)."""
import json, sys, os, glob, collections
sys.path.insert(0, "mobile-explorer/scripts")
import me_graph
P5 = sys.argv[1]; S = P5 + "/03-live/stages"
def stage(n):
    try: return json.load(open(f"{S}/{n}.json"))
    except Exception: return None
def row(n):
    d = stage(n)
    if not d or "run_dir" not in d: return {"stage": n, "status": "no result"}
    c = d.get("counts", {}); R = d["run_dir"]
    t = json.load(open(R + "/traversal.json")) if os.path.exists(R + "/traversal.json") else {}
    sg = [json.loads(l) for l in open(R + "/actions/scroll.jsonl")] if os.path.exists(R + "/actions/scroll.jsonl") else []
    man = json.load(open(R + "/manifest.json"))
    return {"stage": n, "run": os.path.basename(R), "engine": man.get("engine"), "status": d["status"], "exit": d.get("exit_code"), "result_class": c.get("result_class"),
            "finished": c.get("eligible_traversal_finished"), "states": c.get("states"), "actions": c.get("actions_attempted"), "skipped": c.get("actions_skipped"),
            "gestures": c.get("scroll_gestures"), "ambiguous_gestures": sum(1 for x in sg if x.get("ambiguous")), "backtracks": c.get("backtracks"), "restores": c.get("restores"),
            "recovery": c.get("recovery"), "ineffective": c.get("ineffective_actions"), "dead_ends": c.get("dead_ends"), "inputs": c.get("inputs_typed"),
            "blocked": c.get("blocked_frontiers"), "unresolved": c.get("unresolved_coverage"), "outcomes": c.get("outcomes"), "started": man.get("started_at"),
            "finished_at": man.get("finished_at"), "coverage": [(x.get("stop"), x.get("resolved"), x.get("axis")) for x in t.get("coverage", [])], "dir": R}
names = [n for n in ("FU-FX-dfs1", "FU-WD-dfs1", "FU-WD-dfs2", "FU-WD-dfs3", "FU-WD-dfs4", "FU-WD-dfs5", "MM-FX-dfs1", "MM-WD-dfs1", "MM2-FX-dfs1", "MM2-WD-dfs1", "MA-FX-dfs1", "MA-WD-dfs1", "MA2-FX-dfs1", "MA2-WD-dfs1", "MA3-FX-dfs1", "MA3-WD-dfs1", "MA3-WD-dfs1-resume")]
rows = {n: row(n) for n in names}
for n, r in rows.items(): print(n, {k: v for k, v in r.items() if k not in ("dir", "started", "finished_at")})
def cmp(ns):
    dirs = [rows[n]["dir"] for n in ns if rows[n].get("dir") and os.path.exists(rows[n]["dir"] + "/traversal.json")]
    if len(dirs) < 2: return None
    c = me_graph.compare(dirs)
    return {"runs": ns, "families": c["families"], "edges": c["edges"], "all_identical": c["all_identical"],
            "differences": [{k: v for k, v in x.items() if k in ("families_only_in_first", "families_only_in_this", "edges_only_in_first", "edges_only_in_this", "coverage_equal", "termination")} for x in c["comparisons"]]}
out = {"appium_wdiodemoapp": cmp(["FU-WD-dfs3", "FU-WD-dfs4", "FU-WD-dfs5"])}
print("wdiodemoapp appium graph comparison:", json.dumps(out["appium_wdiodemoapp"])[:800])
for app, ns in (("wdiodemoapp", ["FU-WD-dfs4", "MM2-WD-dfs1", "MA3-WD-dfs1-resume"]), ("fixture", ["FU-FX-dfs1", "MM2-FX-dfs1", "MA3-FX-dfs1"])):
    dirs = [rows[n]["dir"] for n in ns if rows[n].get("dir")]
    if len(dirs) >= 2:
        try:
            c = me_graph.engine_compare(dirs); out["engines_" + app] = c
            for r in c["rows"]: print(app, r["engine"], "screens", r["screens"], "edges", r["edges"], "order_same", r["dfs_order_same_as_first"], r["result_class"], "sec", r["seconds"], "missing", r["screens_missing_vs_first"][:2], "only", r["screens_only_vs_first"][:2])
        except Exception as e: print("engine compare failed", app, e)
json.dump({"rows": rows, "comparisons": out}, open(P5 + "/04-final/live-summary.json", "w"), indent=1, default=str)
