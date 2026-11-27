#!/usr/bin/env python3
"""Independent verification of a surface output (does not import me_model or me_surface). Recomputes representative counts from the SOURCE files and traces EVERY result and
gap to its evidence. Usage: verify_surface.py SURFACEDIR INPUTSFILE (run from the project root)."""
import json, os, re, sys, glob, hashlib
S, INPUTS = sys.argv[1], sys.argv[2]
inputs = [l.strip().split("=", 1) for l in open(INPUTS) if l.strip()]
rules = json.load(open("setup/policies/surface-rules.generic.json"))
pats = [re.compile(p["pattern"]) for p in rules["sensitive_name_patterns"]]
J = lambda p: json.load(open(p)); rows = lambda n: [json.loads(l) for l in open(f"{S}/{n}.jsonl")]
items, conc, ev = rows("surface-items"), rows("concern-hypotheses"), {e["id"]: e for e in rows("evidence")}
gaps = J(S + "/coverage.json")["gaps"]
fails = []
def chk(n, a, b):
    ok = a == b; print(("OK   " if ok else "DIFF ") + f"{n}: output={a} independent={b}")
    if not ok: fails.append(n)
sha256 = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
def ptr(doc, loc):
    cur = doc
    for t in loc[5:].strip("/").split("/"):
        if t == "": continue
        t = t.replace("~1", "/").replace("~0", "~"); cur = cur[int(t)] if isinstance(cur, list) else cur[t]
    return cur
d16 = lambda o: hashlib.sha256(json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()[:16]
# ---- 1. trace every result and gap to its evidence (independent resolver)
bad = 0; n = 0
for r in items + conc + gaps:
    for x in r.get("evidence") or []:
        n += 1; v = ev[x["e"]]; p = v["file"]
        if not os.path.isfile(p) or sha256(p) != v["sha256"]: bad += 1; continue
        try:
            val = ptr(J(p), x["loc"]) if x["loc"].startswith("json:") else None
            if val is None or d16(val) != x["digest"]: bad += 1
        except (KeyError, IndexError, ValueError, TypeError): bad += 1
chk("evidence references traced to source files and digests", (n, bad), (n, 0))
chk("every result and gap has evidence or is a documented gap without a file (gaps may cite none)", all(r.get("evidence") for r in items + conc), True)
# ---- 2. classification invariants, recomputed
banned = re.compile(r"(?i)vulnerab|exploitable|\bconfirmed\b|not vulnerable|\bis safe\b|\bare safe\b|\bunused\b|\bsecure\b")
chk("no banned wording in statements, impacts or preconditions", not any(banned.search(r.get("statement", "")) or banned.search(r.get("potential_impact") or "") or any(banned.search(p["text"]) for p in r.get("preconditions") or []) for r in items + conc), True)
chk("facts carry no preconditions or impact", not any(r.get("preconditions") or r.get("potential_impact") for r in items if r["classification"] == "observed_fact"), True)
chk("every hypothesis has statused preconditions and a conditional impact", all(r["preconditions"] and all(p["status"] in ("supported", "unsupported", "unknown") for p in r["preconditions"]) and r["potential_impact"].startswith("If ") for r in conc if r["classification"] == "concern_hypothesis"), True)
chk("every hypothesis keeps at least one precondition unsupported or unknown (none is presented as established)", all(any(p["status"] != "supported" for p in r["preconditions"]) for r in conc if r["classification"] == "concern_hypothesis"), True)
chk("no reproduced behaviour without a supplied record", sum(1 for r in conc if r["classification"] == "reproduced_behaviour"), 0)
chk("unsealed evidence visible", all((r["seal_basis"] == "sealed_only") == (all(ev[x["e"]]["seal"]["state"] == "sealed_verified" for x in r["evidence"])) for r in items + conc), True)
# ---- 3. representative counts from the sources
builds = {}                                                   # (package, sha) -> {(kind,name): record}
apps = {}
for k, p in inputs:
    if k == "static":
        i = J(p); key = (i["identity"]["package"], i["identity"]["base_apk_sha256"]); b = builds.setdefault(key, {})
        for c in i["manifest"]["components"]: b.setdefault((c["kind"], c["name"]), c)
        apps[key] = i["manifest"].get("application") or {}
    if k == "platform":
        d = J(p); key = (d["package_info"]["name"], d["apk"]["sha256"]); b = builds.setdefault(key, {})
        for c in d["components"]: b.setdefault((c["kind"], c["name"]), c)
        apps.setdefault(key, d.get("application_flags") or {})
def launcher_only(c):
    fs = c.get("intent_filters") or []
    sch = any(x.get("scheme") for f in fs for x in f.get("data") or [])
    return c.get("entry_point") == "launcher" and all(set(f.get("actions") or []) <= {"android.intent.action.MAIN"} for f in fs if f.get("actions")) and not sch
exp = [c for b in builds.values() for c in b.values() if c.get("exported")]
chk("S1 exported-component facts", sum(1 for r in items if r["rule"] == "S1"), len(exp))
chk("S1 hypotheses (exported, no permission, not launcher-only)", sum(1 for r in conc if r["rule"] == "S1"), sum(1 for c in exp if not c.get("permission") and not launcher_only(c)))
def links(c): return [f for f in c.get("intent_filters") or [] if "android.intent.action.VIEW" in (f.get("actions") or []) and (any(x.get("scheme") for x in f.get("data") or []) or "android.intent.category.BROWSABLE" in (f.get("categories") or []))]
chk("S2 declared deep-link facts", sum(1 for r in items if r["rule"] == "S2"), sum(1 for b in builds.values() for c in b.values() if links(c)))
chk("S2 hypotheses (exported and browsable)", sum(1 for r in conc if r["rule"] == "S2"), sum(1 for b in builds.values() for c in b.values() if c.get("exported") and any("android.intent.category.BROWSABLE" in (f.get("categories") or []) for f in links(c))))
# network
eps = {}; runs = []
for k, p in inputs:
    if k == "run":
        man = J(p + "/manifest.json"); ip = p + "/network/api-inventory.json"; runs.append((p, man))
        if os.path.exists(ip):
            for e in J(ip)["endpoints"]: eps.setdefault((e["scheme"], e["host"], e["port"], e["method"], e["path_pattern"]), []).append(e)
chk("S5 observed-endpoint facts", sum(1 for r in items if r["rule"] == "S5" and r["category"] == "observed endpoint"), len(eps))
chk("S5 cleartext hypotheses", sum(1 for r in conc if r["rule"] == "S5"), sum(1 for e in eps if e[0] == "http"))
nm = 0
for ek, es in eps.items():
    hits = set()
    for e in es:
        for q in e.get("query_param_names") or []:
            for i, pt in enumerate(pats):
                if pt.search(q): hits.add(("q", q, i))
    for seg in [s_ for s_ in ek[4].split("/") if s_]:
        for i, pt in enumerate(pats):
            if pt.search(seg): hits.add(("p", seg, i))
    nm += len(hits)
chk("S5 sensitive-looking name indicators", sum(1 for r in items if r["rule"] == "S5" and r["category"] == "sensitive-looking name"), nm)
# storage
sn = 0; hy = 0; masked = 0
for k, p in inputs:
    if k == "storage-snapshot":
        for e in J(p)["entries"]:
            nme = e.get("path") or ""
            ms = [i for i, pt in enumerate(pats) if pt.search(nme)]
            sn += len(ms)
            try: m = int(str(e.get("mode"))[-3:], 8)
            except ValueError: m = 0
            if ms and (str(e.get("area", "")).startswith("external") or m & 4): hy += len(ms)
chk("S6 sensitive-looking name indicators (names only)", sum(1 for r in items if r["rule"] == "S6" and r["category"] == "sensitive-looking name"), sn)
flags = sum(1 for v in apps.values() for f in ("allowBackup", "debuggable") if v.get(f) is True)
chk("S6 application-flag facts", sum(1 for r in items if r["rule"] == "S6" and r["category"] == "application flag"), flags)
chk("S6 hypotheses (accessible names plus flags)", sum(1 for r in conc if r["rule"] == "S6"), hy + flags)
# auth gates
g = 0
for k, p in inputs:
    if k == "workflow": g += len(J(p).get("auth_gates") or [])
chk("S3 recorded-gate indicators", sum(1 for r in items if r["rule"] == "S3"), g)
# coverage
unexp = 0
for p, man in runs:
    tp = p + "/traversal.json"
    if os.path.exists(tp):
        t = J(tp)
        if t.get("unresolved_coverage") or t.get("blocked_frontiers") or t.get("frontier") or t.get("result_class") != "complete": unexp += 1
chk("S7 unexplored-UI gaps (one per incomplete run)", sum(1 for x in gaps if x["area"] == "unexplored UI"), unexp)
chk("every coverage gap states the absence meaning and what would resolve it", all("not evidence of absence" in x["meaning"] and x["resolving_evidence"] for x in gaps), True)
# privacy: no stored values or bodies
blob = open(S + "/surface-items.jsonl").read() + open(S + "/concern-hypotheses.jsonl").read() + open(S + "/coverage.json").read() + open(S + "/report.md").read()
chk("no request or response body field and no credential-shaped field in the outputs", not re.search(r'"(request_body|response_body|password|authorization|cookie)"\s*:', blob), True)
print("SUMMARY: differences =", len(fails), fails)
