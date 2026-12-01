#!/usr/bin/env python3
"""Independent verification of the new navigation recordings and comparison with the existing AuthLab run (own code). Usage: verify_nav.py ROOT OUT_JSON"""
import sys, os, json, glob, re, subprocess, hashlib, collections, time
root, outp = sys.argv[1:3]; R = "runs/dev/phase14-qa-nav-20261201/"; P = lambda *a: os.path.join(root, *a)
rj = lambda p: [json.loads(l) for l in open(p) if l.strip()]
RUNS = {"authlab_existing": (glob.glob(P("runs/dev/phase14-qa-live-20261201/rec/me-20261201T002226-*"))[0], None, None),
        "nia_new": (glob.glob(P(R, "nia/me-20261201T012928-*"))[0], "m/10-nia-model", "m/12-nia-plan"), "wdio_new": (glob.glob(P(R, "wdio/me-20261201T013305-*"))[0], "m/20-wdio-model", "m/22-wdio-plan")}
res, diffs = {}, []
def d_(a, m): diffs.append(f"{a}: {m}")
for name, (run, mdl, plan) in RUNS.items():
    r = {}; acts = rj(run + "/actions/actions.jsonl"); caps = {os.path.basename(p)[:-5]: json.load(open(p)) for p in glob.glob(run + "/captures/C*.json")}
    man = json.load(open(run + "/manifest.json")); r["run_status"] = man["status"]; r["serial"] = man["device"]["serial"]; r["engine"] = man["device"].get("engine")
    if r["serial"] != "emulator-5556": d_(name, "device is not the intended emulator-5556")
    rows = []
    for a in acts:
        b, f = caps.get(a.get("before_capture_id")), caps.get(a.get("after_capture_id"))
        ok = bool(b and f and b["ts_epoch"] <= a["t_start"] <= a["t_end"] <= f["ts_epoch"] and b.get("device") == f.get("device") and a["capture_check"]["brackets"] == "yes")
        if not ok: d_(name, f"{a['id']} not bracketed by its recorded captures")
        rows.append({"action": a["id"], "type": a["type"], "before": a["before_capture_id"], "after": a["after_capture_id"], "action_ms": round((a["t_end"] - a["t_start"]) * 1000), "before_gap_s": round(a["t_start"] - b["ts_epoch"], 1) if b else None, "after_gap_s": round(f["ts_epoch"] - a["t_end"], 1) if f else None, "overhead_ms": a.get("recording_overhead_ms"), "verified_from_raw": ok})
    r["actions"] = rows; r["recording_summary"] = {"n_actions": len(rows), "all_bracketed_from_raw": all(x["verified_from_raw"] for x in rows), "max_overhead_ms": max(x["overhead_ms"] or 0 for x in rows), "max_before_gap_s": max(x["before_gap_s"] or 0 for x in rows)}
    # snapshot association (new sessions)
    sf = run + "/agent/snapshots.jsonl"
    if os.path.exists(sf):
        sn = rj(sf); reqs = rj(run + "/agent/requests.jsonl"); calls = rj(run + "/agent/device-calls.jsonl"); srid = {x["rid"] for x in reqs if x.get("cmd") == "snapshot"}
        s0 = sn[0]; first_t = min(a["t_start"] for a in acts)
        r["snapshot"] = {"count": len(sn), "outcome": s0["outcome"], "after_completed_action": s0["after_completed_action"], "completed_actions": s0["completed_actions"], "before_first_action": s0["t_end_epoch"] < first_t, "engine_calls_by_request": s0["engine_calls_by_this_request"], "device_calls_in_snapshot_requests": sum(1 for c in calls if c.get("rid") in srid),
                         "sha256_matches_file": hashlib.sha256(open(run + "/" + s0["file"], "rb").read()).hexdigest() == s0["sha256"], "access_used": s0["access_used"], "evidence_completeness": s0["evidence_completeness"], "chosen_next_action": s0["chosen_next_action"], "seconds": s0["seconds"]}
        S = r["snapshot"]
        if not (S["outcome"] == "collected" and S["before_first_action"] and S["engine_calls_by_request"] == 0 and S["device_calls_in_snapshot_requests"] == 0 and S["sha256_matches_file"] and S["chosen_next_action"] is None and S["after_completed_action"] is None): d_(name, "snapshot association failed")
        aud = subprocess.run([sys.executable, "-B", P("mobile-explorer/scripts/me.py"), "agent", "audit", "--run", run], cwd=root, stdin=subprocess.DEVNULL, capture_output=True, text=True).stdout
        r["agent_audit_ok"] = '"ok": true' in aud
        if not r["agent_audit_ok"]: d_(name, "agent audit not ok")
    if mdl:
        mdir = P(R, mdl); ev = rj(mdir + "/evidence.jsonl"); r["evidence_by_seal"] = dict(collections.Counter(e["seal"]["state"] for e in ev))
        if set(r["evidence_by_seal"]) - {"sealed_verified"}: d_(name, f"evidence not all sealed_verified: {r['evidence_by_seal']}")
        ents = {e["id"]: e for e in rj(mdir + "/entities.jsonl")}; rels = rj(mdir + "/relationships.jsonl"); obs = rj(mdir + "/observations.jsonl")
        rb = [x for x in rels if x["type"] == "run_of_build"]; r["run_of_build"] = [(x["state"], x.get("rule")) for x in rb]
        hashes = sorted({(o["value"] or {}).get("apk_sha256") for o in obs if o["kind"] == "installation_marker" and (o["value"] or {}).get("apk_sha256")})
        r["direct_hash_records"] = len([o for o in obs if o["kind"] == "installation_marker" and (o["value"] or {}).get("apk_sha256")]); r["distinct_hashes"] = [h[:12] for h in hashes]
        if len(hashes) != 1 or not rb or rb[0]["state"] != "inferred": d_(name, "build identity chain missing or not marked as inferred")
        # plan
        cs = rj(P(R, plan, "test-cases.jsonl")); led = rj(P(R, plan, "ledger.jsonl")); sizes = {"states": sum(1 for e in ents.values() if e["type"] == "state"), "transitions": sum(1 for e in ents.values() if e["type"] == "action")}
        lc = collections.Counter(x["population"] for x in led); r["ledger_vs_model"] = {k: [lc.get(k, 0), v] for k, v in sizes.items()}
        for k, v in sizes.items():
            if lc.get(k, 0) != v: d_(name, f"ledger {k} differs from the model")
        r["unaccounted"] = sum(1 for x in led if x["disposition"] == "unaccounted")
        vcs = [(c["title"][:70], v) for c in cs if c["kind"] in ("navigation_transition", "state_changing_operation") for v in c["outcome_semantics"]["visible_change"]]
        r["visible_change"] = [{"case": t, "link_basis": v.get("link_basis"), "status": v["status"], "before": v.get("before_capture"), "after": v.get("after_capture"), "added": v.get("added_short_labels"), "removed": v.get("removed_short_labels")} for t, v in vcs]
        if any(v.get("link_basis") != "recorded_capture_ids" for _, v in vcs): d_(name, "a visible comparison does not rest on recorded capture ids")
        r["scope_runs"] = sorted({x for c in cs for x in c["scope"]["runs"]}); 
        if r["scope_runs"] != [os.path.basename(run)]: d_(name, f"plan scope mixes runs: {r['scope_runs']}")
        r["build_identity_blocks"] = sorted({(b["run_to_build"]["basis"], b["direct_for_this_run"]) for c in cs for b in c["scope"].get("build_identity") or []})
        r["cases"] = len(cs); r["by_package"] = json.load(open(P(R, plan, "qa.json")))["counts"]["by_package"]
        r["approved"] = sum(1 for c in cs if c["status"] == "approved"); r["authorized"] = sum(1 for c in cs if c["execution_readiness"]["authorized"])
        if r["approved"] or r["authorized"]: d_(name, "approval or authorization present")
    res[name] = r
# platform identity before/after
def plat(g): return [json.load(open(p)) for p in sorted(glob.glob(P(R, g)))]
for app, groups in (("nia", ("nia-pre/*/device/platform.json", "nia/*/device/platform.json")), ("wdio", ("wdio-pre/*/device/platform.json", "wdio/*/device/platform.json"))):
    pl = [x for g in groups for x in plat(g)]; ident = [{"at": x["collected_at"], "sha": x["apk"]["sha256"][:12], "version": x["package_info"]["version_name"] + " (" + str(x["package_info"]["version_code"]) + ")", "last_update": x["package_info"]["last_update_time"]} for x in pl]
    res[app + "_identity_records"] = ident
    if len({(i["sha"], i["version"], i["last_update"]) for i in ident}) != 1: d_(app, "identity records differ")
nia_doc = "5a3ac7e9f650"; 
if res["nia_identity_records"][0]["sha"] != nia_doc: d_("nia", "installed apk hash differs from the documented build")
res["wdio_note"] = "no historical hash exists in earlier evidence: the identity above is established now and is NOT claimed to match older wdiodemoapp runs"
# storage windows (lifecycle-generated versus navigation)
for app in ("nia", "wdio"):
    w = {}
    for p_ in ("pre-mid", "mid-post", "pre-post"):
        d = json.load(open(P(R, f"diff-{app}-{p_}", "storage-diff.json"))); w[p_] = d["counts"]
        ig = json.load(open(P(R, f"diff-{app}-{p_}", "integrity.json")))["files_sha256"]
        if not all(hashlib.sha256(open(P(R, f"diff-{app}-{p_}", k), "rb").read()).hexdigest() == v for k, v in ig.items()): d_(app, f"diff {p_} seal mismatch")
    res[app + "_storage_windows"] = w
# privacy: every derived file and every text/helper output of the directory for the AuthLab live e-mail (cross-scope) and for any typed value recorded in these runs (none expected)
vals = set()
for f in glob.glob(P("runs/dev/phase14-qa-live-20261201/rec/me-*/captures/C*.json")):
    for el in json.load(open(f)).get("elements") or []:
        if str(el.get("class", "")).endswith("EditText") and "@" in (el.get("text") or ""): vals.add(el["text"])
typed = 0
for name in ("nia_new", "wdio_new"):
    for a in rj(RUNS[name][0] + "/actions/actions.jsonl"):
        typed += sum(1 for x in (a.get("input"), ) if x) + len(re.findall(r"typed '", a.get("reason") or ""))
res["typed_actions_in_new_runs"] = typed
if typed: d_("privacy", "a new run contains a typed input")
hits, n = [], 0
for f in glob.glob(P(R) + "/**/*", recursive=True):
    if not os.path.isfile(f) or "/nia/" in f or "/wdio/" in f or "/nia-pre/" in f or "/wdio-pre/" in f: continue            # raw run directories are source evidence, scanned separately below
    if f.endswith((".png", ".jpg", ".jpeg")): continue
    n += 1; b = open(f, errors="ignore").read(); hits += [(f, "authlab-live-email") for v in vals if v in b]
res["privacy"] = {"derived_and_helper_files_scanned": n, "cross_scope_canary_hits": hits, "password_values": "not scanned (private file not read); canary tests cover the withholding paths"}
raw_hits = [f for f in glob.glob(P(R) + "/**/*", recursive=True) if os.path.isfile(f) and not f.endswith((".png", ".jpg")) and any(v in open(f, errors="ignore").read() for v in vals)]
res["privacy"]["raw_run_files_with_authlab_email"] = raw_hits
if hits or raw_hits: d_("privacy", f"AuthLab canary found: {hits or raw_hits}")
# the earlier matrix directory is untouched by this round
res["old_matrix_untouched"] = max(os.path.getmtime(f) for f in glob.glob(P("runs/dev/phase14-qa-matrix-20261201") + "/**/*", recursive=True) if os.path.isfile(f)) < os.path.getmtime(P(R, "env-nav.sh"))
if not res["old_matrix_untouched"]: d_("scope", "the earlier matrix directory was modified after this round started")
res["differences"] = diffs; json.dump(res, open(P(outp), "w"), indent=1); print(json.dumps(res, indent=1)[:9000]); print("DIFFERENCES:", diffs); sys.exit(1 if diffs else 0)
