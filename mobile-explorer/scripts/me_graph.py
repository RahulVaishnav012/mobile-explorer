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


def _labels_of(family):
    """The digit-masked labels of the controls outside containers recorded for a family (engine-neutral; class and id differ between engines)."""
    return tuple(sorted({x.split("|", 2)[2] for x in family.get("labels", []) if x.count("|") >= 2 and x.split("|", 2)[2] and not x.startswith("text|")}))


def engine_profile(run_dir):
    """Engine-neutral profile of one `explore` run: screens by label signature, edges by labels, order, outcomes, evidence quality, reliability, timing."""
    t = load(run_dir)
    tr = json.load(open(os.path.join(run_dir, "traversal.json")))
    man = json.load(open(os.path.join(run_dir, "manifest.json")))
    sig = {}
    for sid in tr["visit_order"]:
        st = json.load(open(os.path.join(run_dir, "states", sid + ".json")))
        sig[sid] = _labels_of(tr["families"][st["family"]])
    acts = [json.loads(l) for l in open(os.path.join(run_dir, "actions", "actions.jsonl"))] if os.path.exists(os.path.join(run_dir, "actions", "actions.jsonl")) else []
    edges = set()
    for e in tr["edges"]:
        a = next((x for x in acts if x["id"] == e["action"]), None)
        lab = (a["element"].get("label") or a["element"].get("text") or "") if a else ""
        edges.add((sig[e["from"]], lab if a and a.get("type") != "back" else "BACK", sig[e["to"]]))
    caps = [json.load(open(c)) for c in sorted(__import__("glob").glob(os.path.join(run_dir, "captures", "C*.json")))]
    n_el = sum(len(c["elements"]) for c in caps) or 1
    quality = {"captures": len(caps), "elements_with_resource_id": round(sum(1 for c in caps for e in c["elements"] if e["resource_id"]) / n_el, 3),
               "elements_with_description": round(sum(1 for c in caps for e in c["elements"] if e["desc"]) / n_el, 3),
               "captures_without_screenshot": sum(1 for c in caps if not (c["evidence"]["screenshot"] or {}).get("path")),
               "window_kind_known": round(sum(1 for c in caps if c["window"]["kind"] != "unknown") / (len(caps) or 1), 3),
               "scroll_containers_detected": sum(len(c["scroll"]["containers"]) for c in caps)}
    return {"run": os.path.basename(run_dir.rstrip("/")), "engine": man.get("engine"), "package": (man.get("target") or {}).get("package"), "signatures": [list(sig[s]) for s in tr["visit_order"]],
            "edges": edges, "counts": tr["counts"], "result_class": tr.get("result_class"), "termination": tr["termination"]["reason"],
            "capabilities": (tr.get("engine_capabilities") or {}), "quality": quality, "started": man.get("started_at"), "finished": man.get("finished_at"),
            "outcomes": tr["counts"].get("outcomes"), "unresolved": [(c.get("stop"), c.get("note")) for c in tr.get("unresolved_coverage", [])],
            "inputs": [(i["field"].get("label"), i["observed_field_text"], i["typed_ok"]) for i in tr.get("inputs", [])]}


def engine_compare(runs):
    """Compare runs of DIFFERENT engines on the same target with the same intended scope. Screens are matched by their label signature, never by identity
    hash, and no equivalence is claimed where the engines expose different evidence: every difference is listed with the capabilities each engine reports."""
    prof = [engine_profile(r) for r in runs]
    def secs(p):
        import time
        try:
            f = lambda s: time.mktime(time.strptime(s[:19], "%Y-%m-%dT%H:%M:%S"))
            return round(f(p["finished"]) - f(p["started"]))
        except Exception:
            return None
    base = prof[0]
    bsig = {tuple(s) for s in base["signatures"]}
    rows = []
    for p in prof:
        psig = {tuple(s) for s in p["signatures"]}
        rows.append({"engine": p["engine"], "run": p["run"], "screens": len(p["signatures"]), "screens_only_vs_first": sorted(map(list, psig - bsig))[:10], "screens_missing_vs_first": sorted(map(list, bsig - psig))[:10],
                     "edges": len(p["edges"]), "edges_only_vs_first": sorted(map(list, p["edges"] - base["edges"]))[:10], "edges_missing_vs_first": sorted(map(list, base["edges"] - p["edges"]))[:10],
                     "dfs_order_same_as_first": p["signatures"] == base["signatures"], "result_class": p["result_class"], "termination": p["termination"], "seconds": secs(p),
                     "actions": p["counts"].get("actions_attempted"), "outcomes": p["outcomes"], "retries": p["counts"].get("retries"), "recovery": p["counts"].get("recovery"),
                     "unresolved": p["unresolved"], "quality": p["quality"], "capabilities": p["capabilities"], "inputs": p["inputs"]})
    return {"first": base["engine"], "rows": rows, "note": "screens matched by label signature; engines expose different evidence, so equivalence is not claimed"}
