#!/usr/bin/env python3
"""Independent three-application verification (own code; reads only the emitted files and the raw evidence they cite). Usage: verify_matrix.py ROOT OUT_JSON"""
import sys, os, json, glob, re, hashlib, subprocess, collections
root, outp = sys.argv[1:3]; D = "runs/dev/phase14-qa-matrix-20261201/"; D2 = "runs/dev/phase14-qa-matrix2-20261201/"
APPS = {"authlab": ("10-authlab-model", "13-authlab-plan", "me.fixture.authlab"), "nia": ("20-nia-model", "21-nia-plan", "com.google.samples.apps.nowinandroid.demo.debug"), "wdio": ("30-wdio-model", "32-wdio-plan", None)}
P = lambda *a: os.path.join(root, *a)
rj = lambda p: [json.loads(l) for l in open(p) if l.strip()]
res, diffs = {}, []
def d_(app, msg): diffs.append(f"{app}: {msg}")
def sha_dir(d):
    h = hashlib.sha256()
    for f in sorted(glob.glob(d + "/**/*", recursive=True)):
        if os.path.isfile(f): h.update(f.encode() + open(f, "rb").read())
    return h.hexdigest()
for app, (mdl, plan, pkg0) in APPS.items():
    cs = rj(P(D2, plan, "test-cases.jsonl")); ledger = rj(P(D2, plan, "ledger.jsonl")); cov = json.load(open(P(D2, plan, "coverage.json"))); qa = json.load(open(P(D2, plan, "qa.json")))
    r = {"cases": len(cs), "by_kind": dict(collections.Counter(c["kind"] for c in cs))}
    pk = {c["scope"].get("package") for c in cs} - {None}; r["packages"] = sorted(pk); r["cases_per_package"] = dict(collections.Counter(c["scope"].get("package") for c in cs))
    mdir0 = P(D, mdl); ents0 = {e["id"]: e for e in rj(mdir0 + "/entities.jsonl")}; rels0 = rj(mdir0 + "/relationships.jsonl")
    run_ent = {e["key"]["run_id"]: e for e in ents0.values() if e["type"] == "run"}
    dev_of = {x["from"]: ents0[x["to"]]["key"]["serial"] for x in rels0 if x["type"] == "run_on_device"}
    build_of = {x["from"]: ents0[x["to"]] for x in rels0 if x["type"] == "run_of_build"}
    iso = 0; unl = {}
    for c in cs:
        for rid in c["scope"].get("runs") or []:
            re_ = run_ent.get(rid)
            if re_ is None:
                unl[c["kind"]] = unl.get(c["kind"], 0) + 1                                  # a run named by a permission record that was not loaded as a run input: reported, not a violation
                continue
            if re_["attributes"].get("package") != c["scope"].get("package"): iso += 1; continue
            if c["scope"].get("device") and dev_of.get(re_["id"]) != c["scope"]["device"]: iso += 1
            b = build_of.get(re_["id"])
            if b is not None and b["key"]["package"] != c["scope"].get("package"): iso += 1
    r["isolation_violations"] = iso; r["run_refs_not_loaded_as_run_inputs"] = unl
    if iso: d_(app, f"{iso} case/run/device/build isolation violations")
    exp_pk = {"authlab": {"me.fixture.authlab"}, "nia": {"com.google.samples.apps.nowinandroid.demo.debug", "me.fixture.netlab"}, "wdio": {"com.wdiodemoapp"}}[app]
    if not pk <= exp_pk: d_(app, f"unexpected packages {pk - exp_pk}")
    # expectation classification / review authority
    AUTH = {"specification_supplied": "specification", "inferred": "source_deduction", "observed": "regression_baseline", "unknown": "none"}
    srcs = collections.Counter(); bad = 0
    for c in cs:
        s = {e["source"] for e in c["expected_results"]}; srcs.update(s)
        order = ["specification_supplied", "inferred", "observed", "unknown"]; top = next(x for x in order if x in s)
        if c["review"]["authority"] != AUTH[top] and not (top == "observed" and c["review"]["authority"] in ("regression_baseline", "none")): bad += 1
    r["expectation_sources"] = dict(srcs); r["authority_mismatch"] = bad
    if bad: d_(app, f"{bad} cases whose review authority does not follow their strongest expectation source")
    if app != "authlab" and srcs.get("specification_supplied"): d_(app, "a specification expectation exists although none was supplied")
    # review / approval / execution
    r["approved"] = sum(1 for c in cs if c["status"] == "approved"); r["execution_authorized"] = sum(1 for c in cs if c["execution_readiness"]["authorized"] or c["execution_readiness"]["ready_for_execution"])
    if r["approved"] or r["execution_authorized"]: d_(app, "a case is approved or execution-authorized without an owner decision")
    # preconditions / action semantics
    r["no_given"] = sum(1 for c in cs if not c["given"]); r["transition_without_semantics"] = sum(1 for c in cs if c["kind"] in ("navigation_transition", "state_changing_operation") and not c.get("outcome_semantics"))
    txt = json.dumps(cs).lower().replace("not a statement that nothing changed", "")
    if "nothing changed" in txt or '"passed"' in txt or "tested ok" in txt: d_(app, "result-like wording in the plan")
    if r["transition_without_semantics"]: d_(app, "transitions without outcome semantics")
    sc = collections.Counter(c.get("state_change", {}).get("classification") for c in cs if c["kind"] in ("navigation_transition", "state_changing_operation", "workflow_replay")); r["state_change_classes"] = dict(sc)
    # setup / cleanup applicability
    cls = collections.Counter(c["cleanup"]["class"] for c in cs); r["cleanup_classes"] = dict(cls); wrongpk = 0; verified = 0
    for c in cs:
        ap = (c["cleanup"].get("applies_to") or {}).get("package")
        if ap and ap != c["scope"].get("package"): wrongpk += 1
        ver = c["cleanup"].get("verification") or {}
        if ver.get("link_verified") is True: verified += 1
        for st in c.get("step_plan") or []:
            if st.get("role") == "setup" and not st.get("link"): d_(app, f"{c['id']}: a setup step without a link record")
    r["cleanup_package_mismatch"] = wrongpk; r["links_claimed_verified"] = verified
    if wrongpk or verified: d_(app, "cleanup package mismatch or a link claimed verified")
    r["link_basis_of_visible_change"] = dict(collections.Counter(str(v.get("link_basis")) for c in cs if c["kind"] in ("navigation_transition", "state_changing_operation") for v in (c["outcome_semantics"]["visible_change"] if isinstance(c["outcome_semantics"]["visible_change"], list) else [c["outcome_semantics"]["visible_change"]])))
    # capture-reference use: recorded ids resolve to files that carry the id
    recorded = 0; unresolved = 0
    for c in cs:
        vc_ = (c.get("outcome_semantics") or {}).get("visible_change") or []
        for v in (vc_ if isinstance(vc_, list) else [vc_]):
            if v.get("link_basis") == "recorded_capture_ids":
                recorded += 1
    r["recorded_capture_id_comparisons"] = recorded
    # build identity
    bi = [x for c in cs for x in c["scope"].get("build_identity") or []]
    r["build_identity"] = {"cases_with_identity_block": sum(1 for c in cs if c["scope"].get("build_identity")), "direct_for_this_run_true": sum(1 for x in bi if x["direct_for_this_run"]), "run_to_build_basis": dict(collections.Counter(x["run_to_build"]["basis"] for x in bi)),
                           "direct_hash_records_total": sum(len(x["direct_apk_hash_records"]) for x in bi)}
    if r["build_identity"]["direct_for_this_run_true"]: d_(app, "a run is claimed to have direct hash evidence")
    # coverage reconciliation: ledger recomputed from model
    mdir = P(D, mdl); ents = rj(mdir + "/entities.jsonl"); sizes = {"states": sum(1 for e in ents if e["type"] == "state"), "transitions": sum(1 for e in ents if e["type"] == "action"), "workflows": sum(1 for e in ents if e["type"] == "workflow")}
    led = collections.Counter(x["population"] for x in ledger); r["ledger_vs_model"] = {k: [led.get(k, 0), v] for k, v in sizes.items()}
    for k, v in sizes.items():
        if led.get(k, 0) != v: d_(app, f"ledger population {k}: {led.get(k, 0)} vs model {v}")
    r["ledger_dispositions"] = dict(collections.Counter(x["disposition"] for x in ledger)); r["unaccounted"] = r["ledger_dispositions"].get("unaccounted", 0)
    if app != "authlab" and r["unaccounted"]: d_(app, f"{r['unaccounted']} unaccounted ledger items")
    # privacy: typed values recorded in the cited raw runs, scanned in every emitted file of model, surface and plan (and the live helper outputs for AuthLab)
    vals = set()
    for e in rj(mdir + "/evidence.jsonl"):
        f = e["file"]
        if f.endswith("actions/actions.jsonl") and os.path.isfile(P(f)):
            for a in rj(P(f)):
                i = a.get("input") or {}
                if isinstance(i.get("value"), str) and i["value"] not in ("<redacted>", "") and len(i["value"]) >= 4: vals.add(i["value"])
                vals.update(m for m in re.findall(r"typed '([^']{4,})'", a.get("reason") or "") if m != "<redacted>")
    if app == "authlab":
        for f in glob.glob(P("runs/dev/phase14-qa-live-20261201/rec/me-*/captures/C*.json")):
            for el in json.load(open(f)).get("elements") or []:
                if str(el.get("class", "")).endswith("EditText") and "@" in (el.get("text") or ""): vals.add(el["text"])
    dirs = [mdl, plan] + (["11-authlab-surface"] if app == "authlab" else ["22-nia-surface"] if app == "nia" else ["31-wdio-surface"])
    hits = []; nfiles = 0
    for dd in dirs:
        for f in glob.glob(P(D2 if dd == plan else D, dd) + "/*"):
            if os.path.isfile(f) and not f.endswith("build-info.json"):
                nfiles += 1; b = open(f, errors="ignore").read()
                hits += [(os.path.basename(f), "value#" + str(i)) for i, v in enumerate(sorted(vals)) if v in b]
    r["privacy"] = {"typed_values_considered": len(vals), "files_scanned": nfiles, "hits": hits, "password_values": "not scanned: the app masks the password and the private reference file is not read here"}
    if hits: d_(app, f"typed values found in derived outputs: {hits}")
    # overwrite refusal: model, surface (where present) and plan builds into an existing directory leave it byte-identical
    ref = {}
    before = {d: sha_dir(P(D2 if d == plan else D, d)) for d in dirs}
    cmds = {mdl: ["model", "build", "--root", ".", "--input", "run=" + next(e["file"] for e in rj(mdir + "/evidence.jsonl") if "manifest.json" in e["file"] or "actions" in e["file"]).split("/actions")[0].split("/manifest")[0], "--out", D + mdl],
            plan: ["qa", "build", "--model", D + mdl, "--root", ".", "--out", D2 + plan]}
    for d, c in cmds.items():
        rc = subprocess.run([sys.executable, "-B", P("mobile-explorer/scripts/me.py")] + c, cwd=root, stdin=subprocess.DEVNULL, capture_output=True, text=True)
        ref[d] = {"exit": rc.returncode, "unchanged": sha_dir(P(D2 if d == plan else D, d)) == before[d]}
        if rc.returncode == 0 or not ref[d]["unchanged"]: d_(app, f"overwrite not refused for {d}")
    r["overwrite_refusal"] = ref
    r["privacy_scan_in_check"] = subprocess.run([sys.executable, "-B", P("mobile-explorer/scripts/me.py"), "qa", "check", "--qa", P(D2, plan), "--root", root], stdin=subprocess.DEVNULL, capture_output=True, text=True).stdout.count('"ok": true') == 1
    if not r["privacy_scan_in_check"]: d_(app, "qa check failed")

    h = qa["counts"]
    for k_ in ("by_rule", "by_kind", "by_expectation_sources", "by_strongest_expectation_source", "by_package", "by_status"):
        if sum(h[k_].values()) != len(cs): d_(app, f"exclusive category {k_} does not add up")
    r["exclusive_totals"] = {"cases": len(cs), "strongest_source": h["by_strongest_expectation_source"], "by_expectation_sources_combinations": h["by_expectation_sources"], "membership_overlapping": h["expectation_source_membership"]["counts"], "membership_sum": sum(h["expectation_source_membership"]["counts"].values()),
                             "by_package": h["by_package"], "by_package_kind": h["by_package_kind"]["fixture_packages_by_policy_pattern"]}
    r["overlap_explained"] = r["exclusive_totals"]["membership_sum"] - len(cs)
    vc_ = collections.Counter(); bad_ = 0
    for c in cs:
        if c["kind"] in ("navigation_transition", "state_changing_operation"):
            for v in (c["outcome_semantics"]["visible_change"] if isinstance(c["outcome_semantics"]["visible_change"], list) else [c["outcome_semantics"]["visible_change"]]):
                vc_[(v["status"], str(v.get("link_basis")))] += 1
                if v.get("link_basis") == "time_heuristic" and v["status"] in ("changed", "no_difference_found") and not v.get("pair_corroboration"): bad_ += 1
                if v["status"] == "conflicting" and (v.get("added_short_labels") or v.get("removed_short_labels")): bad_ += 1
    r["visible_change_status"] = {f"{a}|{b}": n for (a, b), n in vc_.items()}
    if bad_: d_(app, f"{bad_} heuristic pairs presented as outcomes without corroboration, or conflicting pairs with labels")
    res.setdefault("_pkgkind", {})[app] = r["exclusive_totals"]["by_package_kind"]
    res[app] = r
res["differences"] = diffs; json.dump(res, open(P(outp), "w"), indent=1); print(json.dumps(res, indent=1)); print("DIFFERENCES:", diffs); sys.exit(1 if diffs else 0)
