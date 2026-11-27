#!/usr/bin/env python3
"""Independent reconciliation of static references and match relationships (does not import me_model). Recomputes every candidate match from the SOURCE files and compares
with the model: nothing missing, nothing extra, strength and qualification as documented. Usage: reconcile_static_v4.py MODELDIR (from the project root)."""
import json, glob, os, sys
M = sys.argv[1]
H = json.load(open(M + "/model.json")); SM = H["summaries"]["static_reference_matching"]
inputs = [l.strip().split("=", 1) for l in open("runs/dev/phase12-model-20261126/inputs-v3.txt") if l.strip()]
rows = lambda n: [json.loads(l) for l in open(f"{M}/{n}.jsonl")]
E = {e["id"]: e for e in rows("entities")}; R = rows("relationships")
fails = []
def chk(n, a, b):
    ok = a == b; print(("OK   " if ok else "DIFF ") + f"{n}: model={a} independent={b}")
    if not ok: fails.append(n)
# 1. static inventories
refs, rows_seen, wk = {}, 0, 0
for k, p in inputs:
    if k != "static": continue
    inv = json.load(open(p)); pkg = inv["identity"]["package"]; sha = inv["identity"]["base_apk_sha256"]; r = inv["references"]
    for u in r["exact_urls"]:
        rows_seen += 1
        if u["well_known_namespace"]: wk += 1; continue
        refs[(pkg, sha, "url", u["scheme"], u["host"], u["port"], u["path"] or "")] = 1
    for x in r["exact_path_strings"]: rows_seen += 1; refs[(pkg, sha, "path_string", None, None, None, x["path"])] = 1
    for x in r["inferred_endpoint_patterns"]: rows_seen += 1; refs[(pkg, sha, "pattern", None, None, None, x["pattern"])] = 1
considered = {k: 1 for k in refs if k[2] in ("url", "path_string")}
chk("inventory rows seen", SM["inventory_rows_seen"], rows_seen); chk("well-known rows excluded", SM["well_known_namespace_rows_excluded"], wk)
chk("unique static references", SM["unique_static_references"], len(refs)); chk("considered (url and path_string)", SM["considered"], len(considered))
chk("not matchable (pattern kind)", sum(SM["not_matchable"].values()), len(refs) - len(considered))
# 2. endpoints per package (runs of that package)
eps = {}
for k, p in inputs:
    if k != "run": continue
    man = json.load(open(p + "/manifest.json")); pkg = man["target"]["package"]; ip = p + "/network/api-inventory.json"
    if os.path.exists(ip):
        for e in json.load(open(ip))["endpoints"]:
            eps.setdefault(pkg, {}).setdefault((e["scheme"], e["host"], e["port"], e["method"], e["path_pattern"]), set()).update(e.get("observed_paths") or [])
segs = lambda p: [x for x in (p or "").split("?")[0].split("/") if x]
ph = lambda x: x.startswith("{") and x.endswith("}")
def pm(sp, ep):
    a, b = segs(sp), segs(ep)
    if not a or len(a) != len(b): return None
    star = False
    for x, y in zip(a, b):
        if x == y: continue
        if ph(x): star = True; continue
        return None
    return "pattern" if star else "exact"
port = lambda s, p: p if p is not None else {"http": 80, "https": 443}.get(s)
exp = {}
for k in considered:
    pkg, sha, kind, sch, host, prt, path = k
    for ek, obsp in eps.get(pkg, {}).items():
        paths = {ek[4]} | set(obsp)
        if kind == "url":
            if host != ek[1] or port(sch, prt) != port(ek[0], ek[2]): continue
            if path in ("", "/"): cls = "host_only"
            else:
                m = [x for x in (pm(path, q) for q in paths) if x]
                cls = ("exact" if "exact" in m else "pattern") if (m and sch == ek[0]) else "host_only"
        else:
            m = [x for x in (pm(path, q) for q in paths) if x]
            if not m: continue
            cls = "path_only"
        exp[(k, ek)] = cls
got = {}
for r in R:
    if r["type"] != "static_reference_matches_endpoint": continue
    s, e = E[r["from"]], E[r["to"]]; sk = s["key"]; b = E[sk["build"]]["key"]
    k = (b["package"], b["apk_sha256"], sk["ref_kind"], sk["scheme"], sk["host"], sk["port"], sk["path"])
    ek = e["key"]; got[(k, (ek["scheme"], ek["host"], ek["port"], ek["method"], ek["path_pattern"]))] = r
chk("match relationships (recomputed pairs)", len(got), len(exp))
chk("no missing and no extra pair", sorted(map(str, got)) == sorted(map(str, exp)), True)
chk("match class of every pair", all(got[x]["claim"]["match_class"] == exp[x] for x in exp if x in got), True)
chk("unique matched references", SM["matched_unique_references"], len({k for k, e in exp.items()}) if False else len({x[0] for x in exp}))
chk("unmatched = considered - matched", SM["unmatched_unique_references"], len(considered) - len({x[0] for x in exp}))
chk("match relationships by class", SM["match_relationships_by_class"], {c: sum(1 for v in exp.values() if v == c) for c in set(exp.values())})
weak = [r for r in got.values() if r["claim"]["match_class"] in ("host_only", "path_only")]
chk("every host_only and path_only match is qualified and labelled weaker", all(r["qualified"] and r["claim"]["match_strength"] in ("weakest", "weak") for r in weak), True)
chk("an exact match is labelled strongest", all(r["claim"]["match_strength"] == "strongest" for r in got.values() if r["claim"]["match_class"] == "exact"), True)
chk("unknown attribution is explicit on every such match", all((r["claim"]["attribution_state"] == "not_established") == (("verified" not in r["claim"]["endpoint_attribution"])) and (r["claim"]["attribution_state"] == "established" or any("attribution" in q for q in r["qualifications"])) for r in got.values()), True)
chk("no match is unqualified without a strong chain and verified attribution", all(r["qualified"] or (any(x["build_link"] == "chained_R4_token_and_last_update" for x in r["claim"]["observing_runs"]) and r["claim"]["attribution_state"] == "established" and r["claim"]["match_class"] in ("exact", "pattern")) for r in got.values()), True)
print("SUMMARY: differences =", len(fails), fails)
