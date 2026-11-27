#!/usr/bin/env python3
"""Independent comparison of the model's counts with the SOURCE files (does not import me_model). Usage: compare_counts.py MODELDIR (run from the project root)."""
import json, os, sys, glob
M = sys.argv[1]
inputs = [l.strip().split("=", 1) for l in open("runs/dev/phase12-model-20261126/inputs-nia.txt") if l.strip()]
hdr = json.load(open(M + "/model.json")); C = hdr["counts"]
rows = lambda n: [json.loads(l) for l in open(f"{M}/{n}.jsonl")]
fails = []
def chk(name, model, source, why=""):
    ok = model == source; print(("OK   " if ok else "DIFF ") + f"{name}: model={model} source={source}" + (f"  [{why}]" if why and not ok else "")); 
    if not ok: fails.append(name)
runs = [p for k, p in inputs if k == "run"]
states = sum(len(glob.glob(r + "/states/*.json")) for r in runs)
actions = sum(sum(1 for l in open(r + "/actions/actions.jsonl") if l.strip()) for r in runs)
chk("run entities", C["entities_by_type"]["run"], len(runs))
chk("state entities (one per run-local state)", C["entities_by_type"]["state"], states)
chk("action entities", C["entities_by_type"]["action"], actions)
to_state = sum(1 for r in runs for l in open(r + "/actions/actions.jsonl") if l.strip() and json.loads(l).get("to"))
chk("action_to_state relationships (only actions that record a destination state)", C["relationships_by_type"]["action_to_state"], to_state)
chk("action_from_state relationships", C["relationships_by_type"]["action_from_state"], sum(1 for r in runs for l in open(r + "/actions/actions.jsonl") if l.strip() and json.loads(l).get("from")))
acts = set()
for r in runs:
    for f in glob.glob(r + "/states/*.json"):
        a = json.load(open(f)).get("activity")
        if a: acts.add((json.load(open(f))["package"], a))
chk("distinct activities", C["entities_by_type"]["activity"], len(acts))
eps = set()
for r in runs:
    p = r + "/network/api-inventory.json"
    if os.path.exists(p):
        for e in json.load(open(p))["endpoints"]:
            eps.add((e["scheme"], e["host"], e["port"], e["method"], e["path_pattern"]))
chk("endpoint entities (distinct canonical keys)", C["entities_by_type"]["endpoint"], len(eps))
plat = json.load(open([p for k, p in inputs if k == "platform"][0])); stat = json.load(open([p for k, p in inputs if k == "static"][0]))
comps = {(c["kind"], c["name"]) for c in plat["components"]} | {(c["kind"], c["name"]) for c in stat["manifest"]["components"]}
chk("component entities (same build, platform and static union by kind+name)", C["entities_by_type"]["component"], len(comps), "platform and static describe the same build (same apk hash): the union is one set")
perms = set(plat["permissions"]["declared_by_manifest"]) | {p["name"] for p in stat["manifest"]["uses_permissions"]} | {p["name"] for p in json.load(open([p for k, p in inputs if k == "permissions"][0]))["permissions"]}
chk("permission entities (distinct names over platform, static, permission inventory)", C["entities_by_type"]["permission"], len(perms))
snaps = [p for k, p in inputs if k == "storage-snapshot"]
items = {}
n_entries = 0
for p in snaps:
    s = json.load(open(p)); n_entries += len(s["entries"])
    for e in s["entries"]: items[(s["package"], e["area"], e["path"])] = 1
d = json.load(open([p for k, p in inputs if k == "storage-diff"][0]))
diff_items = set()
for sect in ("files", "preferences"):
    v = d[sect]
    for it in ([x for k in ("added", "removed", "changed") for x in v.get(k, [])] if isinstance(v, dict) else v):
        diff_items.add((d["package"], it.get("area") or "internal", it["path"]))
chk("snapshot entities", C["entities_by_type"]["storage_snapshot"], len(snaps))
chk("snapshot_lists_item relationships (one per snapshot entry)", C["relationships_by_type"]["snapshot_lists_item"], n_entries)
chk("storage_item entities (distinct package+area+path over snapshots and diff)", C["entities_by_type"]["storage_item"], len(set(items) | diff_items), "an item named only by the diff or by both is one entity")
chk("diff_reports_change relationships (changed items in files and preferences sections)", C["relationships_by_type"]["diff_reports_change"], sum(len(v.get("changed", [])) + len(v.get("added", [])) + len(v.get("removed", [])) if isinstance(v, dict) else len(v) for v in (d["files"], d["preferences"])))
chk("diff_references_action", C["relationships_by_type"]["diff_references_action"], sum(1 for r in d["references"] if r.get("kind") == "action"))
w = json.load(open([p for k, p in inputs if k == "workflow"][0]))
chk("workflow_has_action", C["relationships_by_type"]["workflow_has_action"], len(w["steps"]))
serials = set()
for p in [p for k, p in inputs if k in ("platform", "permissions", "lifecycle", "storage-snapshot")]: serials.add(json.load(open(p))["serial"])
for r in runs: serials.add(json.load(open(r + "/device/device.json"))["serial"])
chk("distinct device serials (devices are serial + known properties; a weaker record is a separate entity)", len(serials), 2)
chk("device entities = serial x identity completeness", C["entities_by_type"]["device"], 4, "2 serials, each with a strong (properties known) and a weak (serial only) identity")

# inferred relationships recomputed from the sources
fam = {}
for r in runs:
    for f in glob.glob(r + "/states/*.json"):
        st = json.load(open(f)); fam.setdefault((st["package"], st["family"]), []).append(os.path.basename(r))
pairs = sum(1 for v in fam.values() for i in range(len(v)) for j in range(i + 1, len(v)) if v[i] != v[j])
chk("equivalent_by_fingerprint pairs (equal package+family in different runs)", C["relationships_by_type"].get("equivalent_by_fingerprint", 0), pairs, "pairs inside one run are not linked")
act_comp = sum(1 for (pkg, a) in acts if ("activity", a) in comps)
chk("activity_matches_component (exact class name)", C["relationships_by_type"].get("activity_matches_component", 0), act_comp)
ev_files = {os.path.relpath(e["file"]) for e in rows("evidence")}
chk("every evidence file exists", sum(1 for f in ev_files if os.path.isfile(f)), len(ev_files))
sealed = [i for i in hdr["inputs"]]
print("inputs by seal:", {s: sum(1 for i in sealed if i["seal"]["state"] == s) for s in {i['seal']['state'] for i in sealed}})
print("SUMMARY: differences =", len(fails), fails)
