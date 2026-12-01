#!/usr/bin/env python3
"""Independent verification of the live recording (own code). Usage: verify_live.py ROOT OUT_JSON"""
import sys, json, os, glob, hashlib
root, outp = sys.argv[1:3]; L = "runs/dev/phase14-qa-live-20261201/"
J = lambda p: json.load(open(os.path.join(root, p))); errs = []; res = {}
run = [os.path.dirname(os.path.dirname(p)) for p in glob.glob(os.path.join(root, L, "rec/me-*/actions/actions.jsonl"))][0]
acts = [json.loads(l) for l in open(run + "/actions/actions.jsonl") if l.strip()]
caps = {os.path.basename(p)[:-5]: json.load(open(p)) for p in glob.glob(run + "/captures/C*.json")}
rows = []
for a in acts:
    b, f = caps.get(a.get("before_capture_id")), caps.get(a.get("after_capture_id"))
    ok = bool(b and f and b["ts_epoch"] <= a["t_start"] <= a["t_end"] <= f["ts_epoch"] and b.get("device") == f.get("device"))
    if not ok: errs.append(a["id"] + ": captures do not bracket the action in the raw files")
    rows.append({"action": a["id"], "type": a["type"], "before": a["before_capture_id"], "after": a["after_capture_id"], "start_to_end_ms": round((a["t_end"] - a["t_start"]) * 1000), "before_gap_ms": round((a["t_start"] - b["ts_epoch"]) * 1000), "after_gap_ms": round((f["ts_epoch"] - a["t_end"]) * 1000), "brackets_recorded": a["capture_check"]["brackets"], "overhead_ms": a["recording_overhead_ms"], "bracket_verified_from_raw_files": ok})
res["actions"] = rows
man = json.load(open(run + "/manifest.json")); res["run_device"] = man["device"]["serial"]; res["run_status"] = man["status"]
if man["device"]["serial"] != "emulator-5556": errs.append("run device")
# seals
sealed = {}
for name, d in (("workflow", L + "workflow-registration"), ("diff", L + "diff-pre-post")):
    ig = J(d + "/integrity.json")["files_sha256"]; sealed[name] = {k: hashlib.sha256(open(os.path.join(root, d, k), "rb").read()).hexdigest() == v for k, v in ig.items()}
    if not all(sealed[name].values()): errs.append(name + " seal mismatch")
res["seals"] = sealed
mod = [json.loads(l) for l in open(os.path.join(root, L, "model/10-live-model/evidence.jsonl"))]; res["model_evidence_by_seal"] = {s: sum(1 for e in mod if e["seal"]["state"] == s) for s in {e["seal"]["state"] for e in mod}}
if set(res["model_evidence_by_seal"]) != {"sealed_verified"}: errs.append("not every evidence file of the live model is sealed_verified")
# build identity: platform before and after, APK hash
pp = [J(os.path.relpath(p, root)) for p in sorted(glob.glob(os.path.join(root, L, "*/*/device/platform.json")))]
ident = [{"collected_at": p.get("collected_at"), "apk_sha256": (p.get("apk") or {}).get("sha256"), "last_update": (p.get("package_info") or {}).get("last_update_time"), "version": (p.get("package_info") or {}).get("version_code"), "serial": p.get("serial")} for p in pp]
res["identity_records"] = ident
if len(ident) != 2 or len({(i["apk_sha256"], i["last_update"], i["version"]) for i in ident}) != 1 or ident[0]["apk_sha256"] != "6f354650cf185de9c6dfd606c86832d62a29cb53e91def2b30b3d8f2f93fc996": errs.append("build identity records differ or the APK is not the documented build")
ents = {e["id"]: e for e in map(json.loads, open(os.path.join(root, L, "model/10-live-model/entities.jsonl")))}; rels = [json.loads(l) for l in open(os.path.join(root, L, "model/10-live-model/relationships.jsonl"))]
rb = [r for r in rels if r["type"] == "run_of_build"]; res["run_of_build"] = [(r["state"], r.get("rule"), (r.get("claim") or {}).get("marker_strength")) for r in rb]
if not rb: errs.append("no run-to-build link in the model")
# storage
pre = J(os.path.relpath(glob.glob(os.path.join(root, L, "pre/*/storage/snapshot-pre.json"))[0], root)); post = J(os.path.relpath(glob.glob(os.path.join(root, L, "post/*/storage/snapshot-post.json"))[0], root))
res["storage"] = {"pre": pre["counts"], "post": post["counts"], "preference_keys_pre_post": [pre["counts"]["preference_keys"], post["counts"]["preference_keys"]]}
if pre["counts"]["preference_keys"] != 0 or pre["counts"]["preference_files"] != 0: errs.append("the starting state was not empty")
d = J(L + "diff-pre-post/storage-diff.json"); res["diff"] = d["counts"]
res["account_level_restored"] = post["counts"]["preference_keys"] == 0 and any("Test account forgotten" in (e.get("text") or "") for e in caps["C0009"]["elements"])
res["file_level_differences_remain"] = d["counts"]["files_added"] > 0
# visible registration and removal
res["visible"] = {"registration": any("Account created (local fixture)" in (e.get("text") or "") for e in caps["C0006"]["elements"]), "removal": res["account_level_restored"]}
if not all(res["visible"].values()): errs.append("visible evidence of registration or removal missing")
# the plan
qa = os.path.join(root, L, "model/14-live-plan"); cs = [json.loads(l) for l in open(qa + "/test-cases.jsonl")]
w = [c for c in cs if c["kind"] == "workflow_replay"][0]; cl = w["cleanup"]
res["plan_case"] = {"id": w["id"], "authority": w["review"]["authority"], "cleanup_class": cl["class"], "cleanup_tier": cl["verification"]["link_tiers"], "link_verified": cl["verification"]["link_verified"], "effect_status": cl["effect_status"], "measured_scope_present": bool(cl.get("measured_scope")),
                    "conditions": [c_ for c_ in w["approval_conditions"] if "cleanup" in c_ or "link" in c_], "build_links": w["scope"]["build_links"], "status": w["status"], "authorized": w["execution_readiness"]["authorized"]}
if not (cl.get("measured_scope") and cl["verification"]["link_verified"] is False and w["scope"]["build_links"] == ["inferred_R4_install_token_and_last_update"]): errs.append("plan case lacks measured scope, unverified link or the identity chain")
vc = [v["link_basis"] for c in cs if c["kind"] in ("navigation_transition", "state_changing_operation") for v in c["outcome_semantics"]["visible_change"]]
res["visible_change_link_basis"] = {k: vc.count(k) for k in set(vc)}
res["differences"] = errs; json.dump(res, open(os.path.join(root, outp), "w"), indent=1)
print(json.dumps({k: res[k] for k in ("seals", "model_evidence_by_seal", "identity_records", "run_of_build", "storage", "diff", "account_level_restored", "file_level_differences_remain", "visible", "plan_case", "visible_change_link_basis")}, indent=1)); print("actions"); [print(" ", r) for r in rows]; print("DIFFERENCES:", errs)
sys.exit(1 if errs else 0)
