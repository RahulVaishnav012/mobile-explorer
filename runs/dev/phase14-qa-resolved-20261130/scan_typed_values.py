#!/usr/bin/env python3
"""Read-only scan of every existing Phase 14 plan directory for typed values that the evidence itself shows (quoted in an action reason as typed '...' or held as the text of an editable element).
Does not modify anything. Usage: scan_typed_values.py ROOT OUT_JSON"""
import sys, os, re, json, glob
root, out = sys.argv[1:3]
vals = {}
for rd in glob.glob(os.path.join(root, "runs/dev/**/actions/actions.jsonl"), recursive=True):
    run = os.path.dirname(os.path.dirname(rd))
    try:
        for l in open(rd, encoding="utf-8"):
            for m in re.finditer(r"typed '([^'<][^']{2,80})'", json.loads(l).get("reason") or ""):
                vals.setdefault(m.group(1), set()).add(os.path.relpath(run, root))
    except Exception:
        pass
for sd in glob.glob(os.path.join(root, "runs/dev/**/states/S*.json"), recursive=True):
    try:
        d = json.load(open(sd))
    except Exception:
        continue
    for e in d.get("elements") or []:
        if e.get("editable"):
            for k in ("text", "label"):
                v = (e.get(k) or "").strip()
                if len(v) >= 4 and not v.startswith("<") and v not in (e.get("desc") or "", e.get("resource_id") or "") and "•" not in v and not v.lower().startswith(("password", "email", "search", "input", "type something", "select an item")):
                    vals.setdefault(v, set()).add(os.path.relpath(os.path.dirname(os.path.dirname(sd)), root))
plans = sorted(p for p in glob.glob(os.path.join(root, "runs/dev/phase14-qa-*/*")) if os.path.isfile(os.path.join(p, "test-cases.jsonl")))
res = {"distinct_typed_values_found_in_evidence": len(vals), "plans_scanned": len(plans), "hits": {}}
for p in plans:
    blob = open(os.path.join(p, "test-cases.jsonl"), encoding="utf-8").read() + (open(os.path.join(p, "plan.md"), encoding="utf-8").read() if os.path.isfile(os.path.join(p, "plan.md")) else "")
    h = sorted(v for v in vals if v in blob)
    emails = sorted(set(re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[a-z]{2,}", blob)))
    if h or emails:
        res["hits"][os.path.relpath(p, root)] = {"typed_values_present": [("<value of %d chars>" % len(v)) for v in h], "count": len(h), "email_shaped": len(emails)}
json.dump(res, open(os.path.join(root, out), "w"), indent=1)
print(json.dumps({k: v for k, v in res.items() if k != "hits"}), "\nplans with hits:", len(res["hits"])); [print(" ", k, v["count"], v["email_shaped"]) for k, v in res["hits"].items()]
