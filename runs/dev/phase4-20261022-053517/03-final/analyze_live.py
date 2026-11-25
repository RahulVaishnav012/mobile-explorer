"""Summarize the Phase 4 live stages (read-only). Usage: python3 -B analyze_live.py <phase4 evidence dir>  (run from the project root)."""
import json, sys, os, glob
sys.path.insert(0, "mobile-explorer/scripts")
import me_graph
P4 = sys.argv[1]; S = P4 + "/02-live/stages"
def stage(n):
    p = f"{S}/{n}.json"
    try:
        return json.load(open(p))
    except Exception:
        return None
out = {}
def summarize(n):
    d = stage(n)
    if not d or "run_dir" not in d:
        return {"stage": n, "status": "no result", "rc": open(f"{S}/{n}.rc").read().strip() if os.path.exists(f"{S}/{n}.rc") else None}
    c = d.get("counts", {}); R = d["run_dir"]
    t = json.load(open(R + "/traversal.json")) if os.path.exists(R + "/traversal.json") else {}
    return {"stage": n, "run": os.path.basename(R), "status": d["status"], "termination": d.get("termination_reason"), "exit": d.get("exit_code"),
            "states": c.get("states"), "actions": c.get("actions_attempted"), "skipped": c.get("actions_skipped"), "gestures": c.get("scroll_gestures"),
            "backtracks": c.get("backtracks"), "dead_ends": c.get("dead_ends"), "ineffective": c.get("ineffective_actions"), "inputs": c.get("inputs_typed"),
            "blocked": c.get("blocked_frontiers"), "unresolved_coverage": c.get("unresolved_coverage"), "frontier_needs_review": c.get("frontier_needs_review"),
            "pending": c.get("pending_frontier"), "completeness": t.get("completeness"), "outcomes": c.get("outcomes"), "retries": c.get("retries"), "dir": R}
rows = {n: summarize(n) for n in ("FX-dfs1", "FX-dfs2", "FX-dfsI", "FX-resume", "WD-dfs1", "WD-dfs2", "WD-dfs3")}
for n, r in rows.items():
    print(n, {k: v for k, v in r.items() if k not in ("dir",)})
def cmp(names):
    dirs = [rows[n]["dir"] for n in names if rows[n].get("dir") and os.path.exists(rows[n]["dir"] + "/traversal.json")]
    if len(dirs) < 2:
        return None
    c = me_graph.compare(dirs)
    return {"runs": names, "families": c["families"], "edges": c["edges"], "all_identical": c["all_identical"],
            "differences": [{k: v for k, v in x.items() if k in ("families_only_in_first", "families_only_in_this", "edges_only_in_first", "edges_only_in_this", "coverage_equal", "termination")} for x in c["comparisons"]]}
for name, names in (("fixture", ["FX-dfs1", "FX-dfs2"]), ("wdiodemoapp", ["WD-dfs1", "WD-dfs2", "WD-dfs3"])):
    out[name] = cmp(names); print("graph comparison", name, json.dumps(out[name])[:900])
json.dump({"rows": rows, "comparisons": out}, open(P4 + "/03-final/live-summary.json", "w"), indent=1, default=str)
