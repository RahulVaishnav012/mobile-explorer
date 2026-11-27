#!/usr/bin/env python3
"""Independent counts for the v3 model (does not import me_model). Usage: compare_counts_v3.py MODELDIR (from the project root)."""
import json, glob, os, sys
M = sys.argv[1]; H = json.load(open(M + "/model.json")); C = H["counts"]
inputs = [l.strip().split("=", 1) for l in open("runs/dev/phase12-model-20261126/inputs-v3.txt") if l.strip()]
fails = []
def chk(n, a, b, why=""):
    ok = a == b; print(("OK   " if ok else "DIFF ") + f"{n}: model={a} source={b}" + (f" [{why}]" if why and not ok else ""))
    if not ok: fails.append(n)
runs = [p for k, p in inputs if k == "run"]
chk("run entities", C["entities_by_type"]["run"], len(runs))
chk("state entities", C["entities_by_type"]["state"], sum(len(glob.glob(r + "/states/*.json")) for r in runs))
chk("action entities", C["entities_by_type"]["action"], sum(sum(1 for l in open(r + "/actions/actions.jsonl") if l.strip()) for r in runs))
eps = set()
for r in runs:
    p = r + "/network/api-inventory.json"
    if os.path.exists(p):
        for e in json.load(open(p))["endpoints"]: eps.add((e["scheme"], e["host"], e["port"], e["method"], e["path_pattern"]))
chk("endpoint entities", C["entities_by_type"]["endpoint"], len(eps))
refs, rows_n = set(), 0
for k, p in inputs:
    if k != "static": continue
    i = json.load(open(p)); b = (i["identity"]["package"], i["identity"]["base_apk_sha256"])
    for u in i["references"]["exact_urls"]:
        if u["well_known_namespace"]: continue
        refs.add((b, "url", u["scheme"], u["host"], u["port"], u["path"] or "")); rows_n += 1
    for x in i["references"]["exact_path_strings"]: refs.add((b, "path_string", None, None, None, x["path"])); rows_n += 1
    for x in i["references"]["inferred_endpoint_patterns"]: refs.add((b, "pattern", None, None, None, x["pattern"])); rows_n += 1
chk("static_reference entities (distinct build + kind + scheme + host + port + path)", C["entities_by_type"]["static_reference"], len(refs), "")
chk("static_reference_in_build relationships (one per distinct reference)", C["relationships_by_type"]["static_reference_in_build"], len(refs))
O = [json.loads(l) for l in open(M + "/observations.jsonl")]
chk("static_listing observations (one per inventory row)", sum(1 for o in O if o["kind"] == "static_listing"), rows_n, "duplicate rows of one reference are separate observations")
chk("device identities (serial x completeness), unchanged by the new inputs", C["entities_by_type"]["device"] >= 4, True)
chk("installation_marker observations (platform + lifecycle records among the inputs)", sum(1 for o in O if o["kind"] == "installation_marker"), sum(1 for k, p in inputs if k in ("platform", "lifecycle")))
chk("run_of_build + unchained runs account for every run with a device", C["relationships_by_type"].get("run_of_build", 0) + len({r["from"] for r in map(json.loads, open(M + "/relationships.jsonl")) if r["type"] == "run_possibly_of_build"}) + sum(1 for l in open(M + "/unresolved.jsonl") if json.loads(l)["kind"] == "run_build"), len(runs), "a run is chained, a candidate-only run, or unresolved")
print("SUMMARY: differences =", len(fails), fails)
