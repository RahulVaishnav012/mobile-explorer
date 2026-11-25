"""Read-only comparison of exploration graphs (Phase 4): families, edges and coverage of two or more runs. No device, no host, no configuration."""
import json, os


def load(run_dir):
    p = os.path.join(run_dir, "traversal.json")
    with open(p, encoding="utf-8") as fh:
        t = json.load(fh)
    if t.get("schema") != "me.traversal/2":
        raise ValueError(f"{p}: not a family-strategy traversal (schema {t.get('schema')})")
    states = {}
    for sid in t["visit_order"]:
        with open(os.path.join(run_dir, "states", sid + ".json"), encoding="utf-8") as fh:
            st = json.load(fh)
        states[sid] = st
    fam_of = {sid: st["family"] for sid, st in states.items()}
    acts = {}
    ap = os.path.join(run_dir, "actions", "actions.jsonl")
    if os.path.exists(ap):
        for line in open(ap, encoding="utf-8"):
            a = json.loads(line)
            acts[a["id"]] = a
    edges = set()
    for e in t["edges"]:
        a = acts.get(e["action"], {})
        edges.add((fam_of[e["from"]], e.get("key") or a.get("action_key"), fam_of[e["to"]], e["outcome"]))
    cov = sorted((fam_of.get(c["state"]), c.get("container"), c.get("stop"), bool(c.get("resolved", True))) for c in t.get("coverage", []))
    outcomes = {}
    for a in acts.values():
        k = (fam_of.get(a["from"]), a.get("action_key"), a["outcome"])
        outcomes[k] = outcomes.get(k, 0) + 1
    return {"families": set(fam_of.values()), "edges": edges, "coverage": cov, "outcomes": outcomes, "termination": t["termination"]["reason"],
            "completeness": t.get("completeness"), "counts": t.get("counts", {})}


def compare(run_dirs):
    """Compare each run with the first. Every difference is listed (nothing is averaged away); `identical` is true only if families, edges and
    coverage are equal. Differences must be explained by the caller (content variants, popups, host faults)."""
    graphs = [load(r) for r in run_dirs]
    base = graphs[0]
    rows = []
    for r, g in zip(run_dirs[1:], graphs[1:]):
        rows.append({"run": r, "families_only_in_first": len(base["families"] - g["families"]), "families_only_in_this": len(g["families"] - base["families"]),
                     "edges_only_in_first": sorted(map(list, base["edges"] - g["edges"]))[:20], "edges_only_in_this": sorted(map(list, g["edges"] - base["edges"]))[:20],
                     "coverage_equal": base["coverage"] == g["coverage"], "termination": [base["termination"], g["termination"]],
                     "identical": base["families"] == g["families"] and base["edges"] == g["edges"] and base["coverage"] == g["coverage"]})
    return {"runs": run_dirs, "families": [len(g["families"]) for g in graphs], "edges": [len(g["edges"]) for g in graphs],
            "completeness": [g["completeness"] for g in graphs], "comparisons": rows, "all_identical": all(r["identical"] for r in rows)}
