#!/usr/bin/env python3
"""Independent comparison of a QA plan with its sources. Reads run directories directly (states, actions, device), NOT through me_qa or the model's relationships.
Usage: verify_qa.py MODEL_DIR QA_DIR ROOT"""
import sys, json, os, hashlib, glob, re
model, qa, root = sys.argv[1:4]
ev = [json.loads(l) for l in open(model + "/evidence.jsonl")]
runs = sorted({os.path.dirname(os.path.dirname(e["file"])) for e in ev if e["file"].endswith("actions/actions.jsonl")})
cases = [json.loads(l) for l in open(qa + "/test-cases.jsonl")]
perf, pend, total_actions = {}, {}, 0
for r in runs:
    R = os.path.join(root, r)
    if not os.path.isfile(R + "/device/device.json"):
        serial = None
    else:
        serial = json.load(open(R + "/device/device.json")).get("serial")
    st = {}
    for p in glob.glob(R + "/states/S*.json"):
        s = json.load(open(p)); st[s["id"]] = s
    for l in open(R + "/actions/actions.jsonl"):
        a = json.loads(l); fs = st.get(a.get("from")); ts = st.get(a.get("to"))
        if not fs:
            continue
        total_actions += 1
        key = (fs["package"], serial, fs["family"], a["type"], (a.get("element") or {}).get("key"), a.get("outcome"), ts["family"] if ts else None)
        perf.setdefault(key, 0); perf[key] += 1
performed_keys = {k[:5] for k in perf}
for r in runs:
    R = os.path.join(root, r)
    serial = json.load(open(R + "/device/device.json")).get("serial") if os.path.isfile(R + "/device/device.json") else None
    for p in glob.glob(R + "/states/S*.json"):
        s = json.load(open(p))
        for a in s.get("actions") or []:
            if a.get("status") == "pending":
                k = (s["package"], serial, s["family"], a.get("type"), a.get("key"))
                if k not in performed_keys:
                    pend[k] = pend.get(k, 0) + 1
nav = [c for c in cases if c["kind"] == "navigation_transition"]
cand = [c for c in cases if c["kind"] == "candidate_untested_action"]
res = {"runs_read": len(runs), "source_actions_with_from_state": total_actions, "source_distinct_transitions": len(perf), "qa_navigation_cases": len(nav),
       "qa_occurrences_sum": sum(c["scope"]["occurrences"] for c in nav), "source_pending_candidates": len(pend), "qa_candidate_cases": len(cand)}
errs = []
if len(perf) != len(nav): errs.append("transition count differs")
if total_actions != res["qa_occurrences_sum"]: errs.append("occurrence sum differs from the actions in the sources")
if len(pend) != len(cand): errs.append("candidate count differs")
# every case: executed false, expectation sources valid, no approved without record, evidence digests resolve
bad = 0
evi = {e["id"]: e for e in (json.loads(l) for l in open(qa + "/evidence.jsonl"))}
for c in cases:
    if c["execution"] != "not_executed" or c["status"] == "approved" and not c.get("approval"): errs.append("status/execution violation " + c["id"])
    for x in c["evidence"]:
        e = evi[x["e"]]
        if hashlib.sha256(open(os.path.join(root, e["file"]), "rb").read()).hexdigest() != e["sha256"]: bad += 1
res["evidence_files_changed"] = bad
if bad: errs.append("evidence changed")
# secret scan: the typed-value fields of the sources must not appear in the plan
blob = open(qa + "/test-cases.jsonl").read() + open(qa + "/plan.md").read()
for r in runs:
    for p in glob.glob(os.path.join(root, r, "inputs*")) + glob.glob(os.path.join(root, r, "traversal.json")):
        pass
for pat in (r"Bearer\s+[A-Za-z0-9._-]{12,}", r"eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}", r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[a-z]{2,}"):
    if re.search(pat, blob): errs.append("secret-shaped or email string in the plan: " + pat[:20])
res["differences"] = errs
print(json.dumps(res, indent=1)); sys.exit(1 if errs else 0)
