#!/usr/bin/env python3
"""Independent verification of the one-action wdiodemoapp session (own code). Usage: verify_one.py ROOT OUT_JSON"""
import sys, os, json, glob, hashlib, collections, re
root, outp = sys.argv[1:3]; O = "runs/dev/phase14-qa-one-20261201/"; P = lambda *a: os.path.join(root, *a)
rj = lambda p: [json.loads(l) for l in open(p) if l.strip()]
run = glob.glob(P(O, "wdio/me-*381539d4"))[0]; res, diffs = {}, []
def d_(m): diffs.append(m)
man = json.load(open(run + "/manifest.json")); res["run"] = {"id": man["run_id"], "status": man["status"], "serial": man["device"]["serial"], "engine": man["device"].get("engine"), "package": (man.get("target") or {}).get("package")}
if res["run"]["serial"] != "emulator-5556" or res["run"]["package"] != "com.wdiodemoapp": d_("wrong device or package")
acts = rj(run + "/actions/actions.jsonl"); caps = {os.path.basename(p)[:-5]: json.load(open(p)) for p in glob.glob(run + "/captures/C*.json")}
if len(acts) != 1: d_(f"expected exactly one action, found {len(acts)}")
a = acts[0]; b, f = caps[a["before_capture_id"]], caps[a["after_capture_id"]]; cc = a["capture_check"]
res["action"] = {"id": a["id"], "type": a["type"], "label": a["element"].get("label"), "before": a["before_capture_id"], "after": a["after_capture_id"], "action_ms": round((a["t_end"] - a["t_start"]) * 1000), "before_gap_s": round(a["t_start"] - b["ts_epoch"], 2), "after_gap_s": round(f["ts_epoch"] - a["t_end"], 2),
                 "bracketed_from_raw": b["ts_epoch"] <= a["t_start"] <= a["t_end"] <= f["ts_epoch"], "same_device": b.get("device") == f.get("device"), "overhead_ms": a["recording_overhead_ms"]}
if a["type"] != "tap" or a["element"].get("label") != "Forms": d_("the action is not the single Forms tap")
if not res["action"]["bracketed_from_raw"] or not res["action"]["same_device"]: d_("captures do not bracket the action on one device")
if abs(cc["before_capture_age_s"] - res["action"]["before_gap_s"]) > 0.06: d_("before_capture_age_s differs from the raw computation")
po = cc["pre_action_observation"]; fp_same = all(po["fresh_fingerprints"][k] == b["fingerprints"][k] for k in ("l1", "l2", "l3")) if "fresh_fingerprints" in po else None
res["pre_action_observation"] = {"t_epoch": po["t_epoch"], "between_before_capture_and_action_start": b["ts_epoch"] <= po["t_epoch"] <= a["t_start"], "seconds_before_action_start": round(a["t_start"] - po["t_epoch"], 3), "recorded_equal": po["fingerprints_equal_to_before_capture"], "equal_recomputed_from_capture_file": fp_same,
                                  "fresh_fingerprint_values_stored": "fresh_fingerprints" in po, "retained_as_capture": po["retained_as_capture"], "layers_in_record": po.get("fingerprint_layers_compared"),
                                  "note": "this run was recorded before the record carried the fresh fingerprint values and the layer list: only the boolean and the time were stored, so equality cannot be re-computed for this run" if "fresh_fingerprints" not in po else "re-computed from the stored values"}
if not res["pre_action_observation"]["between_before_capture_and_action_start"] or po["retained_as_capture"] is not False: d_("pre-action observation time or retention flag wrong")
if os.path.exists(run + f"/captures/{po.get('capture', 'none')}.json"): d_("an in-memory observation is stored as a capture")
# snapshot association
sn = rj(run + "/agent/snapshots.jsonl")[0]; ssh = hashlib.sha256(open(run + "/" + sn["file"], "rb").read()).hexdigest()
res["snapshot"] = {"after_completed_action": sn["after_completed_action"], "completed_actions": sn["completed_actions"], "starts_after_action_end": sn["t_start_epoch"] >= a["t_end"], "seconds_after_action_end": round(sn["t_start_epoch"] - a["t_end"], 1), "sha_ok": ssh == sn["sha256"], "evidence_completeness": sn["evidence_completeness"], "access": sn["access_used"],
                   "engine_calls": sn["engine_calls_by_this_request"], "chosen_next_action": sn["chosen_next_action"], "causation_disclaimer": "does not say that the action caused" in sn["association_meaning"]}
S = res["snapshot"]
if not (S["after_completed_action"] == a["id"] and S["starts_after_action_end"] and S["sha_ok"] and S["engine_calls"] == 0 and S["chosen_next_action"] is None and S["causation_disclaimer"]): d_("snapshot association failed")
# the plan: freshness uncertainty survives; no causal claim for storage differences
plan = P(O, "m/12-wdio-plan"); cs = rj(plan + "/test-cases.jsonl"); vcs = [(c["title"][:60], v) for c in cs if c["kind"] in ("navigation_transition", "state_changing_operation") for v in c["outcome_semantics"]["visible_change"]]
res["plan_visible_change"] = [{"case": t, "basis": v.get("link_basis"), "status": v["status"], "age": (v.get("freshness") or {}).get("before_capture_age_s"), "statement": (v.get("freshness") or {}).get("statement")} for t, v in vcs]
if not vcs or any(v.get("link_basis") != "recorded_capture_ids" or not v.get("freshness") or v["freshness"]["ordering_is_not_freshness"] is not True for _, v in vcs): d_("visible comparison not on recorded ids or freshness missing")
blob = open(plan + "/test-cases.jsonl").read() + open(plan + "/plan.md").read()
res["plan_causation_wording_hits"] = sorted(set(re.findall(r"(?i)(caused by the tap|because of the tap|the tap caused|result of the tap)", blob)))
if res["plan_causation_wording_hits"]: d_("causal wording about storage in the plan")
res["plan_storage_evidence"] = sorted({str(c["outcome_semantics"]["storage_evidence"])[:90] for c in cs if c["kind"] in ("navigation_transition", "state_changing_operation")})
# stop verification
st = json.load(open(P(O, "wdio-stop.json"))); op = json.load(open(st["operation_file"])); r = op["result"]
res["stop"] = {"outcome": op["outcome"], "checks": op["checks"], "poll_history": r["poll_history"], "residual_process": r["residual_process"]}
if op["outcome"] != "ok" or not r["poll_history"]: d_("stop not verified or no poll history")
# seals, build identity, privacy, scope
ev = rj(P(O, "m/10-wdio-model/evidence.jsonl")); res["evidence_by_seal"] = dict(collections.Counter(e["seal"]["state"] for e in ev))
if set(res["evidence_by_seal"]) - {"sealed_verified"}: d_(f"evidence not all sealed_verified {res['evidence_by_seal']}")
for p_ in ("pre-mid", "mid-post", "pre-post"):
    ig = json.load(open(P(O, f"diff-wdio-{p_}", "integrity.json")))["files_sha256"]
    if not all(hashlib.sha256(open(P(O, f"diff-wdio-{p_}", k), "rb").read()).hexdigest() == v for k, v in ig.items()): d_(f"diff {p_} seal mismatch")
res["storage_windows"] = {p_: json.load(open(P(O, f"diff-wdio-{p_}", "storage-diff.json")))["counts"] for p_ in ("pre-mid", "mid-post", "pre-post")}
ident = []
for g in ("wdio-pre/*/device/platform.json", "wdio/*/device/platform.json"):
    for p_ in sorted(glob.glob(P(O, g))):
        x = json.load(open(p_)); ident.append((x["collected_at"], x["apk"]["sha256"][:12], x["package_info"]["version_name"], x["package_info"]["version_code"]))
res["identity_records"] = ident
if len({i[1:] for i in ident}) != 1 or ident[0][1] != "fe1d605ce099" or ident[0][2] != "2.2.0": d_("identity differs from the one established on 2026-12-01")
ents = rj(P(O, "m/10-wdio-model/entities.jsonl")); rels = rj(P(O, "m/10-wdio-model/relationships.jsonl")); res["run_of_build"] = [(x["state"], x.get("rule")) for x in rels if x["type"] == "run_of_build"]
cases_runs = sorted({x for c in cs for x in c["scope"]["runs"]}); res["plan_scope_runs"] = cases_runs
if cases_runs != [man["run_id"]]: d_("plan scope mixes runs")
res["approved"] = sum(1 for c in cs if c["status"] == "approved"); res["authorized"] = sum(1 for c in cs if c["execution_readiness"]["authorized"])
if res["approved"] or res["authorized"]: d_("approval or authorization present")
led = rj(P(O, "m/12-wdio-plan/ledger.jsonl")); sizes = {"states": sum(1 for e in ents if e["type"] == "state"), "transitions": sum(1 for e in ents if e["type"] == "action")}; lc = collections.Counter(x["population"] for x in led)
res["ledger_vs_model"] = {k: [lc.get(k, 0), v] for k, v in sizes.items()}
if any(lc.get(k, 0) != v for k, v in sizes.items()) or any(x["disposition"] == "unaccounted" for x in led): d_("coverage reconciliation failed")
typed = sum(1 for x in acts if x.get("input")) + sum(len(re.findall(r"typed '", x.get("reason") or "")) for x in acts); res["typed_inputs"] = typed
if typed: d_("typed input present")
vals = set()
for fpath in glob.glob(P("runs/dev/phase14-qa-live-20261201/rec/me-*/captures/C*.json")):
    for el in json.load(open(fpath)).get("elements") or []:
        if str(el.get("class", "")).endswith("EditText") and "@" in (el.get("text") or ""): vals.add(el["text"])
hits = []; n = 0
for fpath in glob.glob(P(O) + "/**/*", recursive=True):
    if not os.path.isfile(fpath) or fpath.endswith((".png", ".jpg")) or "/wdio/" in fpath or "/wdio-pre/" in fpath: continue
    n += 1; t = open(fpath, errors="ignore").read(); hits += [fpath for v in vals if v in t]
res["privacy"] = {"derived_and_helper_files_scanned": n, "canary_hits": hits, "raw_run_note": "raw run screenshots, hierarchy and snapshots are sensitive source evidence"}
if hits: d_("canary found")
res["differences"] = diffs; json.dump(res, open(P(outp), "w"), indent=1); print(json.dumps(res, indent=1)[:7000]); print("DIFFERENCES:", diffs); sys.exit(1 if diffs else 0)
