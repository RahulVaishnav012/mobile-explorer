#!/usr/bin/env python3
"""Independent verification of the final-code wdiodemoapp recording (own code). Usage: verify_final3.py ROOT OUT_JSON"""
import sys, os, json, glob, re, collections
root, outp = sys.argv[1:3]; O = "runs/dev/phase14-qa-final3-20261201/"; P = lambda *a: os.path.join(root, *a)
rj = lambda p: [json.loads(l) for l in open(p) if l.strip()]
run = glob.glob(P(O, "wdio/me-*fcbf275c"))[0]; res, diffs = {}, []
d_ = diffs.append
man = json.load(open(run + "/manifest.json")); res["run"] = {"id": man["run_id"], "serial": man["device"]["serial"], "package": man["target"]["package"], "status": man["status"]}
if res["run"]["serial"] != "emulator-5556" or res["run"]["package"] != "com.wdiodemoapp": d_("wrong device or package")
acts = rj(run + "/actions/actions.jsonl"); caps = {os.path.basename(p)[:-5]: json.load(open(p)) for p in glob.glob(run + "/captures/C*.json")}
if len(acts) != 1 or acts[0]["type"] != "tap" or acts[0]["element"].get("label") != "Forms": d_("not exactly one Forms tap")
a = acts[0]; b, f = caps[a["before_capture_id"]], caps[a["after_capture_id"]]; po = a["capture_check"]["pre_action_observation"]
r = {"scheme_recorded": po["fingerprint_scheme"], "scheme_in_before_capture": b["fingerprints"]["scheme"], "layers_recorded": po["fingerprint_layers_compared"], "fresh_fingerprints_stored": po["fresh_fingerprints"]}
recomputed = all(po["fresh_fingerprints"][k] == b["fingerprints"][k] for k in po["fingerprint_layers_compared"])
r["equality_recorded"] = po["fingerprints_equal_to_before_capture"]; r["equality_recomputed_from_capture_file"] = recomputed
r["layers_where_after_capture_differs_from_before"] = [k for k in ("l1", "l2", "l3") if f["fingerprints"][k] != b["fingerprints"][k]]
if r["equality_recorded"] != recomputed or po["fingerprint_scheme"] != b["fingerprints"]["scheme"] or po["fingerprint_layers_compared"] != ["l1", "l2", "l3"]: d_("pre-action equality, scheme or layers wrong")
r["timeline_s_relative_to_action_start"] = {"before_capture": round(b["ts_epoch"] - a["t_start"], 3), "pre_action_observation": round(po["t_epoch"] - a["t_start"], 3), "action_start": 0.0, "action_end": round(a["t_end"] - a["t_start"], 3), "after_capture": round(f["ts_epoch"] - a["t_start"], 3)}
tl = r["timeline_s_relative_to_action_start"]
if not (tl["before_capture"] < tl["pre_action_observation"] <= 0 <= tl["action_end"] < tl["after_capture"]): d_("timestamps are not in the expected order")
if abs(a["capture_check"]["before_capture_age_s"] - (a["t_start"] - b["ts_epoch"])) > 0.06 or abs(po["age_of_before_capture_at_check_s"] - (po["t_epoch"] - b["ts_epoch"])) > 0.06: d_("recorded ages differ from the raw computation")
near = [k for k, c in caps.items() if abs(c["ts_epoch"] - po["t_epoch"]) < 2.0]; r["stored_captures_within_2s_of_the_pre_action_observation"] = near
if near: d_("a stored capture sits at the pre-action observation time (the in-memory observation must not be a stored capture)")
r["retained_as_capture"] = po["retained_as_capture"]; r["before_capture_files"] = sorted(os.path.basename(x) for x in glob.glob(run + f"/captures/{a['before_capture_id']}.*"))
r["distinction"] = "the stored before-capture (screenshot, hierarchy and json) is the only retained pre-action screen; the pre-action observation is a time and fingerprint record of an in-memory observation"
res["pre_action_observation"] = r
# stage timings from available records
ev = rj(run + "/logs/events.jsonl"); t_end = a["t_end"]; after = f["ts_epoch"]
execs = {}
for e in ev:
    if e["kind"] in ("exec_start", "exec_end") and t_end - 1 <= e["t"] <= after + 1:
        execs.setdefault(e["idx"], {})[e["kind"]] = e["t"]
        if e["kind"] == "exec_start": execs[e["idx"]]["timeout_s"] = e.get("timeout_s")
host = [{"idx": i, "start_s": round(v["exec_start"] - t_end, 3), "end_s": round(v["exec_end"] - t_end, 3), "seconds": round(v["exec_end"] - v["exec_start"], 3), "timeout_s": v["timeout_s"]} for i, v in sorted(execs.items()) if "exec_start" in v and "exec_end" in v]
total = after - t_end; hs = sum(x["seconds"] for x in host)
pre = host[0]["start_s"] if host else None; post = round(total - host[-1]["end_s"], 3) if host else None
res["delay"] = {"action_end_to_after_capture_s": round(total, 3), "host_exec_calls_in_window": host, "host_exec_seconds": round(hs, 3), "share_host_exec": round(hs / total, 2), "before_first_host_exec_s": pre, "after_last_host_exec_to_capture_record_s": post,
                "configured_settle_s": 1.0, "settle_basis": "code default of --settle-seconds; not overridden on the command line (me_explorer._observe sleeps it before every observation)",
                "stages": {"settle_sleep": 1.0, "other_before_host_exec(observe: page source, keyboard command)": round((pre or 0) - 1.0, 3), "host_exec(inferred `dumpsys input_method` window check: timeout 20 s)": round(hs, 3), "after_host_exec(screenshot and capture write)": post},
                "unknown_stage": "the split inside 'other_before_host_exec' and 'after_host_exec' (Appium page source, keyboard command, screenshot, file writes) has no stage timestamps",
                "inference_note": "the host exec is identified by its 20 s timeout and its position in the capture sequence; the command text is not logged"}
rq = rj(run + "/agent/requests.jsonl"); act = [x for x in rq if x["cmd"] == "act" and x["phase"] == "finished"][0]
res["delay"]["act_request_total_s"] = round(act["ms"] / 1000, 2)
# plan
plan = P(O, "m/12-wdio-plan"); cs = rj(plan + "/test-cases.jsonl")
vcs = [v for c in cs if c["kind"] in ("navigation_transition", "state_changing_operation") for v in c["outcome_semantics"]["visible_change"]]
res["plan"] = [{"basis": v.get("link_basis"), "status": v["status"], "age": v["freshness"]["before_capture_age_s"], "after_delay": v["freshness"]["after_capture_delay_s"], "statement": v["freshness"]["statement"]} for v in vcs]
if not vcs or any(v.get("link_basis") != "recorded_capture_ids" or "not necessarily the immediate result" not in v["freshness"]["statement"] or "not proof that every visible value was unchanged" not in v["freshness"]["statement"] for v in vcs): d_("plan wording lacks the delayed-observation or structural-equality qualifications")
if any(abs(v["freshness"]["after_capture_delay_s"] - total) > 0.06 for v in vcs): d_("plan after-capture delay differs from the raw computation")
ev_ = rj(P(O, "m/10-wdio-model/evidence.jsonl")); res["seals"] = dict(collections.Counter(e["seal"]["state"] for e in ev_))
if set(res["seals"]) - {"sealed_verified"}: d_("not all evidence sealed_verified")
st = json.load(open(P(O, "wdio-stop.json"))); op = json.load(open(st["operation_file"]))
res["stop"] = {"outcome": op["outcome"], "poll_history": op["result"]["poll_history"], "residual_process": op["result"]["residual_process"]}
if op["outcome"] != "ok": d_("stop not verified")
ident = [(json.load(open(p))["apk"]["sha256"][:12], json.load(open(p))["package_info"]["version_name"]) for p in sorted(glob.glob(P(O, "wdio-pre/*/device/platform.json")) + glob.glob(P(O, "wdio/*/device/platform.json")))]
res["identity"] = ident
if len(set(ident)) != 1 or ident[0] != ("fe1d605ce099", "2.2.0"): d_("identity changed")
typed = sum(1 for x in acts if x.get("input")); res["typed_inputs"] = typed
if typed: d_("typed input")
res["plan_scope_runs"] = sorted({x for c in cs for x in c["scope"]["runs"]}); res["approved"] = sum(1 for c in cs if c["status"] == "approved"); res["authorized"] = sum(1 for c in cs if c["execution_readiness"]["authorized"])
if res["plan_scope_runs"] != [man["run_id"]] or res["approved"] or res["authorized"]: d_("scope, approval or authorization wrong")
vals = set()
for fp in glob.glob(P("runs/dev/phase14-qa-live-20261201/rec/me-*/captures/C*.json")):
    for el in json.load(open(fp)).get("elements") or []:
        if str(el.get("class", "")).endswith("EditText") and "@" in (el.get("text") or ""): vals.add(el["text"])
hits = []; n = 0
for fp in glob.glob(P(O) + "/**/*", recursive=True):
    if not os.path.isfile(fp) or fp.endswith((".png", ".jpg")) or "/wdio/" in fp or "/wdio-pre/" in fp: continue
    n += 1; t = open(fp, errors="ignore").read(); hits += [fp for v in vals if v in t]
res["privacy"] = {"derived_and_helper_files_scanned": n, "canary_hits": hits}
if hits: d_("canary found")
res["differences"] = diffs; json.dump(res, open(P(outp), "w"), indent=1); print(json.dumps(res, indent=1)[:6500]); print("DIFFERENCES:", diffs); sys.exit(1 if diffs else 0)
