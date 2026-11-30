#!/usr/bin/env python3
"""Inventory of what each existing evidence set can actually exercise, read from the EVIDENCE (models and run directories), not from the plans. Usage: inventory_evidence.py ROOT OUT_JSON"""
import sys, json, os, glob, collections
root, out = sys.argv[1:3]
def J(p): return json.load(open(os.path.join(root, p)))
def rows(p): return [json.loads(l) for l in open(os.path.join(root, p)) if l.strip()]
APPS = {"AuthLab (me.fixture.authlab)": ("runs/dev/phase13-surface-20261127/03-fixtures-model", "me.fixture.authlab"), "Now in Android (com.google.samples.apps.nowinandroid.demo.debug)": ("runs/dev/phase12-model-20261126/08-model-v4", "com.google.samples.apps.nowinandroid.demo.debug"),
        "wdiodemoapp (com.wdiodemoapp)": ("runs/dev/phase14-qa-corrected-20261130/30-wdio-model", "com.wdiodemoapp")}
res = {}
for name, (md, pkg) in APPS.items():
    ents = rows(md + "/entities.jsonl"); rels = rows(md + "/relationships.jsonl"); obs = rows(md + "/observations.jsonl"); evs = {e["id"]: e for e in rows(md + "/evidence.jsonl")}
    runs = [e for e in ents if e["type"] == "run" and e["attributes"].get("package") == pkg]; rid = {e["id"] for e in runs}
    acts_in = {r["from"] for r in rels if r["type"] == "action_in_run" and r["to"] in rid}
    outcome = {o["subject"]: (o["value"] or {}).get("outcome") for o in obs if o["kind"] == "executed"}
    perf = collections.Counter(); notperf = collections.Counter()
    for a in acts_in:
        oc = outcome.get(a) or "unknown"
        (notperf if oc.startswith(("skipped", "denied", "blocked", "unsupported")) else perf)[oc] += 1
    states = [e for e in ents if e["type"] == "state" and e["attributes"].get("package") == pkg]
    editable = 0; pending = 0; skipped_states = 0; typed = 0
    for st in states:
        for ref in st["evidence"]:
            ev = evs[ref["e"]]
            try: d = J(ev["file"])
            except Exception: continue
            if isinstance(d, dict) and d.get("schema") == "me.state/2":
                editable += sum(1 for e in d.get("elements") or [] if e.get("editable")); pending += sum(1 for a in d.get("actions") or [] if a.get("status") == "pending")
                skipped_states += sum(1 for a in d.get("actions") or [] if a.get("status") == "skipped"); typed += sum(1 for a in d.get("actions") or [] if a.get("type") in ("input", "type") and a.get("status") == "done"); break
    wfs = [e for e in ents if e["type"] == "workflow"]
    wf_pkg = []
    for e in wfs:
        try:
            d = J(evs[e["evidence"][0]["e"]]["file"]); wf_pkg.append(d.get("package"))
        except Exception: pass
    seals = collections.Counter(e["seal"]["state"] for e in evs.values())
    res[name] = {"model": md, "runs": len(runs), "run_ids": sorted(e["key"]["run_id"] for e in runs), "states": len(states), "actions": len(acts_in), "performed_outcomes": dict(perf), "not_performed_outcomes": dict(notperf),
                 "editable_elements_in_states": editable, "recorded_typed_inputs": typed, "pending_offered_actions": pending, "skipped_offered_actions": skipped_states, "workflows_in_model": sum(1 for p in wf_pkg if p == pkg),
                 "permission_states": sum(1 for r in rels if r["type"] == "app_permission_state" and r["from"] in {e["id"] for e in ents if e["type"] == "app" and (e["key"].get("package") or "").startswith(pkg.rsplit(".debug", 1)[0])}),
                 "network_endpoints": len({r["to"] for r in rels if r["type"] == "run_observed_endpoint" and r["from"] in rid}), "storage_diffs": sum(1 for e in ents if e["type"] == "storage_diff" and e["key"].get("package") == pkg),
                 "devices": sorted({e["key"]["serial"] for e in ents if e["type"] == "device"}), "run_build_chains": sum(1 for r in rels if r["type"] == "run_of_build" and r["from"] in rid), "evidence_seals": dict(seals)}
# capability judgement from the counts (what can be exercised, stated as availability, not as correctness)
for name, r in res.items():
    r["capabilities"] = {"Q1 transitions": r["performed_outcomes"] != {}, "Q1 untested candidates": r["pending_offered_actions"] > 0, "Q2 recorded inputs": r["recorded_typed_inputs"] > 0, "Q2 form candidates": r["editable_elements_in_states"] > 0,
                         "Q3 workflows": r["workflows_in_model"] > 0, "Q4 permissions (needs a surface report)": r["permission_states"] > 0, "Q5 network": r["network_endpoints"] > 0, "storage association": r["storage_diffs"] > 0, "build identity chain": r["run_build_chains"] > 0}
# per-package extra evidence outside the models (existing records)
wfdir = "runs/dev/phase8-validation-20261113/live/workflows/"
by = collections.Counter()
for p in glob.glob(os.path.join(root, wfdir + "*/workflow.json")):
    by[json.load(open(p)).get("package")] += 1
res["_workflow_records_on_disk_by_package"] = dict(by)
res["_wdiodemoapp_missing_inputs"] = ["no workflow records for com.wdiodemoapp (Q3 cannot be planned)", "no network records (Q5 error and failure cases from responses cannot be planned)", "no build identity records for its runs (identity stays unresolved)",
                                      "no specification or contract document for the application (no specification-supplied expectation, no source deduction possible)", "no setup/cleanup link records or relationship note (cleanup stays unknown except the permission before-state)"]
json.dump(res, open(out, "w"), indent=1); print(json.dumps({k: (v if k.startswith("_") else {x: v[x] for x in ("runs", "states", "actions", "performed_outcomes", "not_performed_outcomes", "editable_elements_in_states", "recorded_typed_inputs", "pending_offered_actions", "workflows_in_model", "permission_states", "network_endpoints", "storage_diffs", "run_build_chains", "capabilities")}) for k, v in res.items()}, indent=1))
