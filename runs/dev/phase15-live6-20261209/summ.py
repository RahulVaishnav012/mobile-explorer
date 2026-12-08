#!/usr/bin/env python3
"""Compact result of one live run. Usage: summ.py LABEL"""
import sys, json, glob, os
L = "runs/dev/phase15-live6-20261209"; lab = sys.argv[1]; R = f"{L}/r-{lab}"
ex = glob.glob(R + "/exec/me-*/exec/results.jsonl")
if not ex: print(lab, "no results file"); sys.exit()
rd = os.path.dirname(os.path.dirname(ex[0]))
for l in open(ex[0]):
    r = json.loads(l)
    print(f"{lab} {r['case_id']} spec {r['spec_sha256'][:12]} -> {r['outcome']} cause={r['cause']} reason={r['block_reason']}")
    print("   start:", r["preconditions"]["verified"], "failed", r["preconditions"]["failed"], "| steps", [(s["n"], s["status"], s["delivery"], (s.get("binding") or {}).get("status")) for s in r["steps"]])
    print("   assertions:", [(a["kind"], a["authority"], a["result"]) for a in r["assertions"]], "| persistent:", r.get("persistent_changes_may_remain"), "| cleanup:", (r.get("cleanup") or {}).get("outcome"))
    if r.get("cause_evidence"): print("   evidence:", str(r["cause_evidence"])[:300])
print("run dir", rd)
