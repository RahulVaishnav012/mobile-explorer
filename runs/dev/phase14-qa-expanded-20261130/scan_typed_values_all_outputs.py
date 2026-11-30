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
outs = sorted(set(os.path.dirname(p) for p in glob.glob(os.path.join(root, "runs/dev/phase1[234]-*/**/build-info.json"), recursive=True)))
res = {"distinct_typed_values_found_in_evidence": len(vals), "derived_outputs_scanned": len(outs), "hits": {}}
for p in outs:
    blob = ""
    for fn in sorted(os.listdir(p)):
        fp = os.path.join(p, fn)
        if fn in ("build-info.json",) or not os.path.isfile(fp):
            continue
        try:
            blob += open(fp, encoding="utf-8", errors="ignore").read()
        except OSError:
            pass
    h = sorted(v for v in vals if v in blob)
    if h:
        res["hits"][os.path.relpath(p, root)] = {"typed_values_present": [("<value of %d chars>" % len(v)) for v in h], "count": len(h)}
json.dump(res, open(os.path.join(root, out), "w"), indent=1)
print(json.dumps({k: v for k, v in res.items() if k != "hits"}), "\noutputs with hits:", len(res["hits"])); [print(" ", k, v["count"]) for k, v in res["hits"].items()]
