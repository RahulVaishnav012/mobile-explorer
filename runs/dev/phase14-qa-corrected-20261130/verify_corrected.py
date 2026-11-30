#!/usr/bin/env python3
"""Independent verification of the corrected Phase 14 plans for three applications (own code: does not import me_qa). Compares INVARIANTS per application, not case counts or application behaviour.
Usage: verify_corrected.py ROOT OUT_JSON"""
import sys, json, os, re, glob, hashlib, subprocess, collections, datetime
root, outp = sys.argv[1:3]; F = "runs/dev/phase14-qa-corrected-20261130/"; P = "runs/dev/phase13-surface-20261127/"
def J(p): return json.load(open(os.path.join(root, p)))
def sha(p): return hashlib.sha256(open(os.path.join(root, p), "rb").read()).hexdigest()
def plan(d): return [json.loads(l) for l in open(os.path.join(root, F + d, "test-cases.jsonl"))]
def evid(d): return {e["id"]: e for e in (json.loads(l) for l in open(os.path.join(root, F + d, "evidence.jsonl")))}
APPS = {"authlab": ("12-authlab-plan", P + "03-fixtures-model", "me.fixture.authlab"), "nia": ("20-nia-plan", "runs/dev/phase12-model-20261126/08-model-v4", "com.google.samples.apps.nowinandroid.demo.debug"), "wdio": ("32-wdio-plan", F + "30-wdio-model", "com.wdiodemoapp")}
res = {}; allerr = []
def ep(t): return datetime.datetime.strptime(t, "%Y-%m-%dT%H:%M:%S%z").timestamp()
for app, (pd, md, pkg) in APPS.items():
    cs = [c for c in plan(pd) if c["scope"]["package"] == pkg]; ev = evid(pd); errs = []; r = {"cases_of_package": len(cs)}
    # I1 preconditions present and supported
    n_pre = 0
    for c in cs:
        if not c["given"]: errs.append(c["id"] + ": no preconditions")
        for pr in c.get("preconditions") or []:
            n_pre += 1
            m = re.match(r"(runs/[^ ;]+)", pr["reference"])
            if not (pr["text"] and pr["source"] in ("specification_supplied", "inferred") and m and os.path.isfile(os.path.join(root, m.group(1))) and "comparison" in pr): errs.append(c["id"] + ": precondition unsupported")
        for e in c["expected_results"]:
            for f in ((e.get("provenance") or {}).get("files") or []):
                if sha(f["path"]) != f["sha256"]: errs.append(c["id"] + ": provenance file changed")
    r["imported_preconditions"] = n_pre
    # I2 steps specific
    for c in cs:
        w = " | ".join(c["when"])
        if not c["when"] or "None" in w or "(rendered" in w: errs.append(c["id"] + ": unspecific steps")
        if c["kind"] == "form_input_candidate":
            f = c["form"]
            if not (f["target_field"] in w and f["category_label"] in w and ("submit" in w.lower() or "tap '" in w) and all(o in w for o in f["other_fields"])): errs.append(c["id"] + ": form steps incomplete")
        if c["kind"] == "workflow_replay" and not all(x.get("role") and x.get("text") for x in c["step_plan"]): errs.append(c["id"] + ": workflow plan roles")
        if c["kind"] == "navigation_transition" and not re.search(r"^(tap|back|scroll|input|type|swipe|unknown|long_tap|[a-z_]+) ", c["when"][0]): errs.append(c["id"] + ": transition step form")
    # I3 expectation source and wording agree
    for c in cs:
        srcs = sorted({e["source"] for e in c["expected_results"]})
        if srcs != c["expectation_sources"]: errs.append(c["id"] + ": sources differ from entries")
        for e in c["expected_results"]:
            if e["source"] == "inferred" and "specification-supplied" in e["text"].lower(): errs.append(c["id"] + ": inferred worded as specification")
            if e["source"] == "specification_supplied" and not e.get("reference"): errs.append(c["id"] + ": spec without reference")
            if e["source"] == "unknown" and not e.get("what_would_resolve"): errs.append(c["id"] + ": unknown without resolution")
            if e["source"] == "observed" and c["kind"] == "navigation_transition" and not e["text"].startswith("explorer outcome"): errs.append(c["id"] + ": structural outcome wording")
        if c["kind"] == "navigation_transition" and any("nothing changed" in t.lower() for t in c["then"] + [x["text"] for x in c["expected_results"]]): errs.append(c["id"] + ": 'nothing changed'")
        if c["supported_then"] if False else False: pass
        if any(e["source"] != "unknown" for e in c["expected_results"]) and any("expected result is unknown" in t for t in c["then"]): errs.append(c["id"] + ": stale unknown wording")
    # I4 setup and cleanup classification
    kinds = collections.Counter((c["cleanup"]["source"], c["cleanup"].get("kind") or "-") for c in cs); r["cleanup_classification"] = {f"{a}/{b}": n for (a, b), n in sorted(kinds.items())}
    for c in cs:
        cl = c["cleanup"]
        if cl["source"] == "unknown" and not cl.get("what_would_resolve"): errs.append(c["id"] + ": unknown cleanup unexplained")
        if cl["source"] in ("observed", "inferred") and not (cl["applies_to"]["package"] == pkg and cl["applies_to"]["starting_condition"]): errs.append(c["id"] + ": cleanup not bound")
        if cl.get("kind") == "no_cleanup_required" and not cl.get("conditions"): errs.append(c["id"] + ": no-cleanup without conditions")
        if "Logout" in json.dumps(cl) and cl["source"] == "observed" and c["kind"] == "workflow_replay": errs.append(c["id"] + ": a later logout used as observed cleanup")
    # QC1 (observed inverse action) re-checked from the raw run: same control key, same starting family, never Back or scroll
    qc1 = [c for c in cs if (c["cleanup"].get("rule") or "").startswith("QC1")]; r["qc1_cases"] = len(qc1)
    for c in qc1:
        if re.search(r"\b(back|scroll)\b", c["title"].split(":")[0].lower()): errs.append(c["id"] + ": QC1 on a navigation control")
        rn = c["cleanup"]["applies_to"]["run"]; rdirs = glob.glob(os.path.join(root, "runs/dev/**/" + rn), recursive=True)
        if not rdirs: errs.append(c["id"] + ": QC1 run not found"); continue
        rd = rdirs[0]; sts = {os.path.basename(p_)[:-5]: json.load(open(p_)) for p_ in glob.glob(rd + "/states/S*.json")}
        ac = [json.loads(l) for l in open(rd + "/actions/actions.jsonl")]
        mine = [a for a in ac if (a.get("element") or {}).get("label") and (a["element"].get("label") in c["title"]) and a.get("from") in sts]
        fams = {sts[a["from"]]["family"] for a in mine}
        if len(mine) < 2 or len(fams) != 1: errs.append(c["id"] + ": QC1 pair not on one starting family in the raw run")
    # I5 unknowns explicit
    r["unknown_cleanup"] = sum(1 for c in cs if c["cleanup"]["source"] == "unknown"); r["unknown_expectation_cases"] = sum(1 for c in cs if c["expectation_sources"] == ["unknown"])
    # I6 evidence references resolve (own hashing) + normal check
    bad = 0
    for c in cs:
        for x in c["evidence"]:
            e = ev[x["e"]]
            if not os.path.isfile(os.path.join(root, e["file"])) or sha(e["file"]) != e["sha256"]: bad += 1
    r["evidence_files_changed_or_missing"] = bad
    if bad: errs.append("evidence changed or missing")
    ck = subprocess.run([sys.executable, "-B", os.path.join(root, "mobile-explorer/scripts/me.py"), "qa", "check", "--qa", os.path.join(root, F + pd), "--root", root, "--model", os.path.join(root, md)], capture_output=True, text=True, stdin=subprocess.DEVNULL)
    ckj = json.loads(ck.stdout); r["qa_check"] = {"ok": ckj["ok"], "evidence": ckj["evidence"]}
    if not ckj["ok"] or ckj["evidence"]["unresolved"]: errs.append("qa check failed or unresolved evidence")
    # I7 no copied credentials or typed values: every editable element text/label in the package's state documents must be absent from the plan
    blob = open(os.path.join(root, F + pd, "test-cases.jsonl")).read() + open(os.path.join(root, F + pd, "plan.md")).read()
    leaks = 0; checked = 0
    ents = [json.loads(l) for l in open(os.path.join(root, md + "/entities.jsonl"))]
    evm = {e["id"]: e for e in (json.loads(l) for l in open(os.path.join(root, md + "/evidence.jsonl")))}
    for e in ents:
        if e["type"] == "state" and e["attributes"].get("package") == pkg:
            d = J(evm[e["evidence"][0]["e"]]["file"])
            for el in d.get("elements") or []:
                if el.get("editable"):
                    for k in ("text", "label"):
                        v = (el.get(k) or "").strip()
                        if len(v) > 3 and v not in ((el.get("desc") or ""), (el.get("resource_id") or "")) and not v.lower().startswith(("password", "email", "search", "input")):
                            checked += 1
                            if v in blob: leaks += 1
    for pat in (r"Bearer\s+[A-Za-z0-9._-]{12,}", r"eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}", r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[a-z]{2,}"):
        if re.search(pat, blob): leaks += 1
    r["editable_values_checked_against_plan"] = checked; r["leaks"] = leaks
    if leaks: errs.append("typed value or secret-shaped string in the plan")
    # I8 status and authorization separate
    st = collections.Counter(c["status"] for c in cs); r["status"] = dict(st)
    for c in cs:
        spec = any(e["source"] == "specification_supplied" for e in c["expected_results"])
        if c["status"] == "approved" or c["execution_readiness"]["authorized"] or c["execution_readiness"]["ready_for_execution"]: errs.append(c["id"] + ": approved or authorized")
        if c["status"] == "ready_for_review" and (not spec or c["review_blockers"]): errs.append(c["id"] + ": ready without specification")
        if c["status"] == "planned" and not c["review_blockers"]: errs.append(c["id"] + ": planned without blocker")
        if c["execution"] != "not_executed": errs.append(c["id"] + ": executed")
    # I9 counts and overlaps
    sep = collections.Counter(c["kind"] for c in cs); r["kinds"] = dict(sep)
    ids = {c["id"]: c for c in cs}
    for c in cs:
        for o in c.get("also_covered_by") or []:
            if o["id"] in ids and (c["id"] not in [x["id"] for x in ids[o["id"]]["also_covered_by"]] or ids[o["id"]]["rule"] == c["rule"]): errs.append(c["id"] + ": overlap not symmetric or within one rule")
    r["entries_with_overlap"] = sum(1 for c in cs if c.get("also_covered_by"))
    r["sum_of_entries"] = len(cs); r["note"] = "entries are plan entries, not unique application features"
    r["differences"] = errs; allerr += [app + ": " + e for e in errs]; res[app] = r
# ---- application-specific independent re-derivations ----
WF = "runs/dev/phase8-validation-20261113/live/"
cs = [c for c in plan("12-authlab-plan") if c["scope"]["package"] == "me.fixture.authlab"]
ex = [c for c in cs if c["kind"] == "workflow_replay" and c.get("category") == "session_expiry"][0]
run = WF + "runs/me-20261113T050830-378c27be/"
acts = {json.loads(l)["id"]: json.loads(l) for l in open(os.path.join(root, run + "actions/actions.jsonl"))}
caps = {os.path.basename(p)[:-5]: json.load(open(p)) for p in glob.glob(os.path.join(root, run + "captures/C*.json"))}
txt = lambda cid: {(e.get("text") or e.get("desc") or "").strip() for e in caps[cid]["elements"] if not e.get("editable")}
setup_ok = [(acts[a]["element"]["label"]) for a in ("A0001", "A0002", "A0003")] == ["Settings", "Timeout 30 seconds", "Back"] and "Session timeout set to 30 seconds" in txt("C0004") and acts["A0001"]["reason"].startswith("Expiry scenario")
clean_ok = [(acts[a]["element"]["label"]) for a in ("A0008", "A0009")] == ["Settings", "Timeout 600 seconds"] and "Session timeout set to 600 seconds" in txt("C0011") and acts["A0008"]["reason"].startswith("Cleanup")
gap_s = int(ep(acts["A0007"]["t"]) - ep(acts["A0006"]["t"]))
roles = [x["role"] for x in ex["step_plan"]]
exp_roles = ["setup", "setup", "setup", "workflow_step", "workflow_step", "login", "elapsed_condition", "protected_action"]
rep = {"setup_actions_independent_ok": setup_ok, "cleanup_actions_independent_ok": clean_ok, "recorded_wait_seconds_independent": gap_s, "plan_roles": roles, "plan_roles_expected": exp_roles, "plan_wait_in_step": f"{gap_s} s later" in " ".join(ex["when"]),
       "cleanup_rule": ex["cleanup"].get("rule"), "cleanup_effect_status": ex["cleanup"].get("effect_status"), "cleanup_alternatives": [a["text"][:60] for a in ex["cleanup"].get("alternatives", [])], "conditions": ex["approval_conditions"]}
if not (setup_ok and clean_ok and roles == exp_roles and rep["plan_wait_in_step"] and ex["cleanup"].get("rule", "").startswith("QC4") and ex["cleanup"]["effect_status"] == "visible_only"): allerr.append("authlab expiry representation differs from the independent reading")
lg = [c for c in cs if c["kind"] == "workflow_replay" and c.get("category") == "login"][0]
rep["login_success_cleanup"] = {"source": lg["cleanup"]["source"], "uses_sibling_logout_as_cleanup": "observed" == lg["cleanup"]["source"], "related_records": [(r_["link"], r_["basis"]) for r_ in lg.get("related_records", [])]}
if lg["cleanup"]["source"] == "observed" or not lg.get("related_records"): allerr.append("login success: sibling logout handled wrongly")
de = [c for c in cs if c["kind"] == "form_input_candidate" and c["status"] != "candidate" or (c["kind"] == "form_input_candidate" and "inferred" in c["expectation_sources"])]
rep["source_deduction_cases"] = [(c["id"], c["expectation_sources"], c["status"], c["cleanup"].get("kind")) for c in de]
if len(de) != 2 or any("specification_supplied" in c["expectation_sources"] or c["status"] == "ready_for_review" for c in de): allerr.append("source deductions handled as specification")
res["authlab_independent"] = rep
json.dump(res, open(os.path.join(root, outp), "w"), indent=1)
print(json.dumps({k: ({x: v[x] for x in ("cases_of_package", "status", "cleanup_classification", "unknown_cleanup", "entries_with_overlap", "leaks", "editable_values_checked_against_plan", "qa_check", "differences")} if k in APPS else v) for k, v in res.items()}, indent=1)); print("TOTAL DIFFERENCES:", len(allerr)); [print(" ", e) for e in allerr[:20]]
sys.exit(1 if allerr else 0)
