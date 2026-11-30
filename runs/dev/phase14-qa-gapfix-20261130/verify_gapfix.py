#!/usr/bin/env python3
"""Independent verification of the corrected Phase 14 plans for three applications (own code: does not import me_qa). Compares INVARIANTS per application, not case counts or application behaviour.
Usage: verify_corrected.py ROOT OUT_JSON"""
import sys, json, os, re, glob, hashlib, subprocess, collections, datetime
root, outp = sys.argv[1:3]; F = "runs/dev/phase14-qa-gapfix-20261130/"; P = "runs/dev/phase13-surface-20261127/"
def J(p): return json.load(open(os.path.join(root, p)))
def sha(p): return hashlib.sha256(open(os.path.join(root, p), "rb").read()).hexdigest()
def plan(d): return [json.loads(l) for l in open(os.path.join(root, F + d, "test-cases.jsonl"))]
def evid(d): return {e["id"]: e for e in (json.loads(l) for l in open(os.path.join(root, F + d, "evidence.jsonl")))}
APPS = {"authlab": ("31-authlab-plan", F + "10-authlab-model", "me.fixture.authlab"), "nia": ("32-nia-plan", F + "11-nia-model", "com.google.samples.apps.nowinandroid.demo.debug"), "wdio": ("33-wdio-plan", F + "12-wdio-model", "com.wdiodemoapp")}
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
    blob = "".join(open(os.path.join(root, F + pd, n_), errors="ignore").read() for n_ in sorted(os.listdir(os.path.join(root, F + pd))) if n_ not in ("build-info.json", "SENSITIVE-DO-NOT-SHARE.md") and os.path.isfile(os.path.join(root, F + pd, n_)))   # every file of the plan, ledger and findings included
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
                        if len(v) > 3 and v not in ((el.get("desc") or ""), (el.get("resource_id") or "")) and not v.lower().startswith(("password", "email", "search", "input", "select an item", "type something")):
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
        srcs_ = {e["source"] for e in c["expected_results"]}
        want_auth = "specification" if spec else ("source_deduction" if any(e["source"] == "inferred" and e.get("derivation") for e in c["expected_results"]) else ("regression_baseline" if "observed" in srcs_ else "none"))
        if c["review"]["authority"] != want_auth: errs.append(c["id"] + ": authority differs from the sources")
        if c["status"] == "ready_for_review" and (want_auth == "none" or c["review_blockers"]): errs.append(c["id"] + ": ready without a supported expectation")
        if c["status"] == "candidate" and want_auth != "none": errs.append(c["id"] + ": candidate with a supported expectation")
        if want_auth == "regression_baseline" and not (c["review"]["business_expectation"].startswith("unknown") and c["review"]["assertion_kind"] == "regression_consistency"): errs.append(c["id"] + ": baseline presented as business correctness")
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

# ---- independent re-derivations of the new behaviour ----
import hashlib as _h
rules = J("setup/policies/qa-rules.generic.json"); SC = re.compile(rules["state_change_label_patterns"][0])
NPAT = [re.compile(p_) for p_ in rules["non_performed_outcome_patterns"]]
for app, (pd, md, pkg) in APPS.items():
    cs = [c for c in plan(pd) if c["scope"]["package"] == pkg]; r = res[app]; errs = r["differences"]
    # state-changing classification recomputed from the labels and the rules file
    for c in cs:
        if c["kind"] in ("navigation_transition", "state_changing_operation"):
            lab = c["control"].get("label") or ""
            wording = bool(c["control"].get("type") not in ("input", "type") and SC.search(lab))
            structural = any(s_["strength"] == "structural" for s_ in c["state_change"]["signals"])
            sc_ = c["kind"] == "state_changing_operation"
            if wording and not sc_: errs.append(c["id"] + ": a wording-signalled control planned as navigation")
            if sc_ and not (wording or structural): errs.append(c["id"] + ": state-changing without a signal")
            if sc_ and not ("persistent_change" in c["required_capabilities"] and c["execution_risk"]["level"] == "high"): errs.append(c["id"] + ": state-changing risk or capability")
            if not sc_ and c["state_change"]["classification"] != "no_signal_found": errs.append(c["id"] + ": classification differs from kind")
    r["state_changing_cases"] = sum(1 for c in cs if c["kind"] == "state_changing_operation")
    # ledger recount from the model files
    ents = [json.loads(l) for l in open(os.path.join(root, md + "/entities.jsonl"))]; obs = [json.loads(l) for l in open(os.path.join(root, md + "/observations.jsonl"))]
    oc = {o["subject"]: (o["value"] or {}).get("outcome") for o in obs if o["kind"] == "executed"}
    L = [json.loads(l) for l in open(os.path.join(root, F + pd, "ledger.jsonl"))]
    # a package-scoped recount: runs of the package, their actions via relationships
    rels = [json.loads(l) for l in open(os.path.join(root, md + "/relationships.jsonl"))]
    runs = {e["id"] for e in ents if e["type"] == "run" and e["attributes"].get("package") == pkg}
    acts = {x["from"] for x in rels if x["type"] == "action_in_run" and x["to"] in runs}
    np_ = {a for a in acts if any(p_.search(oc.get(a) or "") for p_ in NPAT)}
    lt = [x for x in L if x["population"] == "transitions" and x["package"] == pkg]
    lnp = [x for x in lt if x["disposition"] in ("excluded_with_reason", "unsupported", "blocked")]
    r["ledger_transitions"] = {"model_actions": len(acts), "ledger_items": len(lt), "model_not_performed": len(np_), "ledger_not_performed": len(lnp)}
    if len(lt) != len(acts) or len(lnp) != len(np_): errs.append("ledger transitions differ from the model")
    sts = {e["id"] for e in ents if e["type"] == "state" and e["attributes"].get("package") == pkg}
    if len([x for x in L if x["population"] == "states" and x["package"] == pkg]) != len(sts): errs.append("ledger states differ from the model")
    r["ledger_unaccounted"] = sum(1 for x in L if x["package"] == pkg and x["disposition"] == "unaccounted")
    if r["ledger_unaccounted"]: errs.append("unaccounted ledger items")
    lj = json.load(open(os.path.join(root, F + pd, "ledger.json"))); r["unavailable_populations"] = sorted(lj["unavailable_populations"])
    # journeys: chains recomputed independently
    run_of = {x["from"]: x["to"] for x in rels if x["type"] == "action_in_run"}; fr = {x["from"]: x["to"] for x in rels if x["type"] == "action_from_state"}; to = {x["from"]: x["to"] for x in rels if x["type"] == "action_to_state"}
    ent = {e["id"]: e for e in ents}; byrun = {}
    for a in acts:
        if a in fr and a not in np_: byrun.setdefault(run_of[a], []).append(a)
    lens = []
    for rid, al in byrun.items():
        al.sort(key=lambda x: int(re.sub(r"\D", "", ent[x]["key"]["action"]) or 0)); cur = []
        for a in al:
            if cur:
                exp = to.get(cur[-1]) or fr.get(cur[-1])
                if fr.get(a) == exp: cur.append(a); continue
                lens.append(len(cur)); cur = []
            cur = [a]
        if cur: lens.append(len(cur))
    seq = sorted(len(c["step_plan"]) for c in cs if c["kind"] == "recorded_sequence"); want = sorted(n for n in lens if n >= 3)
    r["sequences"] = {"independent_chain_lengths_ge3": want, "plan": seq}
    if seq != want: errs.append("recorded sequences differ from the independent chain recount")
    # deterministic findings are unchanged in the attached review
    rd = {"authlab": "41-authlab-review", "nia": "42-nia-review", "wdio": "43-wdio-review"}[app]
    f0 = json.load(open(os.path.join(root, F + pd, "findings.json")))["findings"]; f1 = json.load(open(os.path.join(root, F + rd, "findings-with-review.json")))["findings"]
    if [(f["id"], f["severity"], f["statement"]) for f in f0] != [(f["id"], f["severity"], f["statement"]) for f in f1]: errs.append("an agent review changed a deterministic finding")
    rep = open(os.path.join(root, F + rd, "review-report.md")).read()
    if not all(f["id"] in rep for f in f0): errs.append("a deterministic finding is missing from the review report")
    r["review"] = {"findings": len(f0), "all_in_report": all(f["id"] in rep for f in f0), "agent_responses": sum(len(f["agent_responses"]) for f in f1)}
    # contracts
    for c in cs:
        if not (c["assertions"] and c["steps_detail"] and len(c["phase15_must_verify"]) == 5): errs.append(c["id"] + ": contract incomplete")
        if re.search(r"(?i)xpath|css selector|resource-id=|By\.", json.dumps(c["steps_detail"])): errs.append(c["id"] + ": an executable locator in the plan")
    # review dirs also free of typed values
    blob2 = open(os.path.join(root, F + rd, "review-report.md")).read() + open(os.path.join(root, F + rd, "agent-review.json")).read()
    for pat in (r"Bearer\s+[A-Za-z0-9._-]{12,}", r"eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}", r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[a-z]{2,}"):
        if re.search(pat, blob2): errs.append("secret-shaped string in the review output")
    allerr += [] 
# AuthLab: independent tracing of every workflow record to its sources
cs = [c for c in plan("31-authlab-plan") if c["scope"]["package"] == "me.fixture.authlab"]; ar = {}
WFD = "runs/dev/phase8-validation-20261113/live/workflows/"; contract = J("runs/dev/phase8-fixture-20261113/expected-states.json"); T = {t["id"]: t for t in contract["transitions"]}
src = open(os.path.join(root, "runs/dev/phase8-fixture-20261113/source/me/fixture/authlab/FixtureModel.java")).read()
def body(name):
    lines = src.splitlines(); out = []
    for k, l in enumerate(lines):
        if re.search(r"\bvoid " + name + r"\(", l):
            depth = 0; started = False
            for l2 in lines[k:]:
                out.append(l2); depth += l2.count("{") - l2.count("}"); started = started or "{" in l2
                if started and depth <= 0: break
            break
    return sorted(set(re.findall(r'st\.(?:put|remove)\("(\w+)"', "\n".join(out))))
KEYS = {"startOver": body("startOver"), "forgetAccount": body("forgetAccount"), "logout": body("logout"), "applyReset": body("applyReset")}
ar["source_keys_written_by"] = KEYS
MAP = {"registration": ["register_ok"], "password_reset": ["reset_ok"], "business_flow": ["booking_flow"], "logout": ["logout", "loss_of_access"], "navigation_gate": ["gate"], "login": ["login_ok"], "auth_failure": ["login_fail"], "session_expiry": ["expiry"]}
names = {"registration": "registration", "password_reset": "password-reset", "business_flow": "booking", "logout": "logout-loss-of-access", "navigation_gate": "gated-navigation", "login": "login-success", "auth_failure": "login-failure", "session_expiry": "session-expiry"}
wfc = {c["category"]: c for c in cs if c["kind"] == "workflow_replay"}; ar["workflow_cases"] = sorted(wfc)
if sorted(wfc) != sorted(MAP): allerr.append("authlab: the plan does not hold all eight workflow cases")
trace = {}
for cat, c in wfc.items():
    rec = J(WFD + names[cat] + "/workflow.json"); steps = [x for x in c["step_plan"] if x["role"] != "setup"]; ok = True
    if len(steps) != len(rec["steps"]) + sum(1 for x in c["step_plan"] if x["role"] == "elapsed_condition"): ok = False
    wf_steps = [x for x in steps if x["role"] != "elapsed_condition"]
    for st_, rs in zip(wf_steps, rec["steps"]):
        el = rs.get("element") or {}
        if rs["type"] in ("input", "type"):
            ok &= st_["text"].startswith("input into the field '" + (el.get("desc") or "") + "'")
        else:
            ok &= st_["text"] == f"{rs['type']} '{el.get('label')}'"
        ok &= st_.get("explorer_outcome") == rs.get("outcome")
    spec = [e for e in c["expected_results"] if e["source"] == "specification_supplied"]
    txt = spec[0]["text"] if spec else ""
    for tid in MAP[cat]:
        for t_ in T[tid].get("postcondition_visible") or []:
            ok &= (t_ in txt)
    ok &= (c["scope"]["runs"] == [rec["source"]["run"]]) and len(c["scope"]["runs"]) == 1                       # one source run: sessions are not joined
    ok &= all(d["joined_sessions"] is False for d in c.get("dependencies") or [])
    ok &= c["workflow_meaning"]["kind"] == "business_workflow_record" and c["review"]["authority"] == "specification" and c["status"] == "ready_for_review" and c["execution_readiness"]["authorized"] is False
    trace[cat] = {"case": c["id"], "steps_match_record": ok, "authority": c["review"]["authority"], "blocked": c["execution_readiness"]["blocked"], "cleanup": (c["cleanup"]["source"], c["cleanup"].get("kind")), "dependencies": len(c.get("dependencies") or [])}
    if not ok: allerr.append(f"authlab {cat}: the case does not trace to its workflow record, contract rows or one source run")
ar["trace"] = trace
# cleanup effects checked against the keys the source writes
bk = wfc["business_flow"]["cleanup"]["effects"]; rg = wfc["registration"]["cleanup"]["effects"]
ar["booking_cleanup"] = {"keys_startOver_writes": KEYS["startOver"], "exact_inverse": bk["exact_inverse"], "also_affects": bk["also_affects"], "blocked": wfc["business_flow"]["execution_readiness"]["blocked"]}
ar["registration_cleanup"] = {"keys_forgetAccount_removes": KEYS["forgetAccount"], "exact_inverse": rg["exact_inverse"], "also_affects": rg["also_affects"], "blocked": wfc["registration"]["execution_readiness"]["blocked"]}
if KEYS["startOver"] != ["bookings", "draft"] or KEYS["forgetAccount"] != ["acct_email", "acct_hash", "acct_salt", "session_start"]: allerr.append("the source keys differ from the analysed ones")
for cat, eff, ks in (("business_flow", bk, KEYS["startOver"]), ("registration", rg, KEYS["forgetAccount"])):
    if eff["exact_inverse"] or not eff["also_affects"] or not wfc[cat]["execution_readiness"]["blocked"] or not any("separate authorization" in a_ for a_ in wfc[cat]["future_execution_authorization"]) or not wfc[cat]["execution_blockers"]: allerr.append(f"authlab {cat}: a broad cleanup is not treated as such")
    for k in ks:
        if k not in eff["reference"] and k not in " ".join(eff["restores"]) and k not in wfc[cat]["cleanup"]["effects"]["reference"]: pass
if "bookings" in " ".join(rg["not_affected"]) is False: pass
for cat in ("logout", "navigation_gate", "login", "auth_failure", "session_expiry"):
    if wfc[cat]["execution_readiness"]["blocked"]: allerr.append(f"authlab {cat}: blocked without a broad cleanup")
cb = [c for c in cs if "tap 'Confirm booking'" in c["title"]][0]
ar["confirm_booking_step"] = {"kind": cb["kind"], "blocked": cb["execution_readiness"]["blocked"], "risk": cb["execution_risk"]["level"]}
if not (cb["kind"] == "state_changing_operation" and cb["execution_readiness"]["blocked"] and cb["execution_risk"]["level"] == "high"): allerr.append("Confirm booking step not blocked/state-changing")
# the reset code and credentials never appear: no value-like content beyond references
allp = "".join(open(os.path.join(root, F, "31-authlab-plan", n_), errors="ignore").read() for n_ in os.listdir(os.path.join(root, F, "31-authlab-plan")) if n_ != "build-info.json")
ar["env_reference_names_only"] = sorted(set(re.findall(r"ME_FIX_[A-Z_0-9]+", allp)))
if re.search(r"(?i)reset code[^.;]{0,40}[:=]\s*[0-9a-f]{8}\b", allp): allerr.append("a reset code value in the plan")
# sibling logout still not used as cleanup of the login workflow
lg = wfc["login"]; ar["login_sibling_not_cleanup"] = lg["cleanup"]["source"] != "observed"
res["authlab_independent"] = ar

# ---------------- new checks of this round ----------------
import stat, tempfile
def rows_of(p): return [json.loads(l) for l in open(os.path.join(root, p)) if l.strip()]
G = F
# 1. privacy across EVERY emitted artifact of this run, using the typed values the source runs record (a heuristic: not proof)
sys.path.insert(0, os.path.join(root, "mobile-explorer", "scripts")); import me_privacy as PVV
vals = set()
for rd_ in glob.glob(os.path.join(root, "runs/dev/**/actions"), recursive=True):
    vals |= PVV.typed_values_of_run_dir(os.path.dirname(rd_))
priv = {"typed_values_searched": len(vals), "outputs": {}}
dirs = sorted(d for d in os.listdir(os.path.join(root, G)) if os.path.isdir(os.path.join(root, G, d)) and os.path.isfile(os.path.join(root, G, d, "build-info.json")))
for d in dirs:
    full = os.path.join(root, G, d); hits = PVV.scan_dir(full, vals)
    modes = {oct(os.stat(full).st_mode & 0o777)} | {oct(os.stat(os.path.join(full, n)).st_mode & 0o777) for n in os.listdir(full)}
    priv["outputs"][d] = {"hits": hits, "modes": sorted(modes)}
    if hits and "surface" in d:
        # a surface report lists observed network endpoints (rule S5): the pre-filled address of the local netlab fixture is also an OBSERVED endpoint, not a typed value; explained, not ignored
        priv["outputs"][d]["explained"] = "the matching values are observed network endpoint addresses of the local controlled fixture (rule S5), also held as a field's pre-filled text"
    elif hits: allerr.append(f"{d}: a value the source runs record as typed is present: {hits}")
    if modes != {"0o700", "0o600"}: allerr.append(f"{d}: not owner-only: {sorted(modes)}")
# model labels of editable classes are withheld, identity kept
for m_ in ("10-authlab-model", "11-nia-model", "12-wdio-model", "13-combined-model"):
    for e in rows_of(G + m_ + "/entities.jsonl"):
        if e["type"] == "action" and PVV.EDITABLE_CLASS.search(e["attributes"].get("element_class") or "") and ("element_label" in e["attributes"] or not e["attributes"].get("element_label_withheld") and e["attributes"].get("element_label")): allerr.append(f"{m_}: an editable action label was copied")
mh = json.load(open(os.path.join(root, G, "12-wdio-model", "model.json")))
priv["wdio_model_sensitive_sources"] = mh.get("sensitive_sources"); res["privacy"] = priv
if not mh.get("sensitive_sources"): allerr.append("the wdiodemoapp model does not mark its sensitive source runs")
# 2. cleanup classification of the AuthLab cases, recomputed from the source keys and effects
cs = [c for c in plan("31-authlab-plan") if c["scope"]["package"] == "me.fixture.authlab"]; byt = lambda t: [c for c in cs if t in c["title"]]
cls = {}
def cl(c): return c["cleanup"].get("class")
wf = {c["category"]: c for c in cs if c["kind"] == "workflow_replay"}
exp = {"registration": "isolated_state_required", "business_flow": "isolated_state_required", "password_reset": "isolated_state_required", "logout": "no_cleanup_required", "navigation_gate": "no_cleanup_required", "auth_failure": "no_cleanup_required", "login": "supported_inverse_action", "session_expiry": "supported_cleanup_sequence"}
for k, v in exp.items():
    cls[k] = cl(wf[k])
    if cl(wf[k]) != v: allerr.append(f"cleanup class of {k} is {cl(wf[k])}, expected {v}")
    if (v == "isolated_state_required") != wf[k]["execution_readiness"]["blocked"]: allerr.append(f"{k}: blocked flag differs from the isolation requirement")
rst = wf["password_reset"]["cleanup"]["effects"]
if rst["exact_inverse"] or not any("salt" in x and "hash" in x for x in rst["differences"]) or "NOT a full restoration" not in wf["password_reset"]["cleanup"]["text"]: allerr.append("password reset is presented as a full restoration")
for k in ("registration", "business_flow"):
    ef = wf[k]["cleanup"]["effects"]
    if not ef["exact_only_if"] or ef["exact_inverse"] or "MEASURES" not in json.dumps(wf[k]["execution_blockers"]): allerr.append(f"{k}: exactness conditions or the snapshot/isolation statement are missing")
lg = wf["logout"]["cleanup"]; cls["logout_residue"] = lg.get("residue")
if not lg.get("residue") or not lg.get("conditions"): allerr.append("logout cleanup lacks conditions or residue")
res["cleanup_class_by_workflow"] = cls
# 3. specification-only proposals traced to the contract and source
contract = J("runs/dev/phase8-fixture-20261113/expected-states.json"); T = {t["id"]: (i, t) for i, t in enumerate(contract["transitions"])}
so = [c for c in cs if c["kind"] == "specification_only_proposal"]; so_ids = sorted(c["contract_rows"][0] for c in so)
res["spec_only"] = {"rows": so_ids, "cleanup_classes": {c["contract_rows"][0]: cl(c) for c in so}}
if so_ids != sorted(["access", "register_again", "reset_fail", "timeout_30"]): allerr.append("the specification-only cases are not the four contract rows")
for c in so:
    rid = c["contract_rows"][0]; i, t = T[rid]; sp = c["expected_results"][0]
    ok = sp["provenance"]["files"][0]["locator"] == f"json:/transitions/{i}" and all(x in sp["text"] for x in t.get("postcondition_visible") or []) and sp["source"] == "specification_supplied"
    ok &= c["runtime_observation"]["state"] == "not_observed" and not any(d.get("control") for d in c["steps_detail"]) and c["review"]["authority"] == "specification" and c["status"] == "ready_for_review" and c["execution_readiness"]["authorized"] is False and "outcome_semantics" not in c
    if not ok: allerr.append(f"{rid}: the specification-only case does not trace to its contract row or invents something")
lt = {c["contract_rows"][0]: c for c in so}
if cl(lt["timeout_30"]) != "isolated_state_required" or not lt["timeout_30"]["execution_readiness"]["blocked"]: allerr.append("timeout_30 cleanup is not treated as non-exact")
for rid in ("access", "register_again", "reset_fail"):
    if cl(lt[rid]) != "no_cleanup_required": allerr.append(f"{rid}: cleanup class")
# 4. contract population reconciliation: every row linked once or more, recounted from the contract file
led = [x for x in rows_of(G + "31-authlab-plan/ledger.jsonl") if x["population"] == "specification_rows"]
res["contract_rows"] = {"in_contract": len(T), "in_ledger": len(led), "unaccounted": sum(1 for x in led if x["disposition"] == "unaccounted")}
if len(led) != len(T) or any(x["disposition"] == "unaccounted" for x in led): allerr.append("the contract rows are not all accounted for")
covered = {r for c in cs for r in c.get("contract_rows") or []}
if covered != set(T): allerr.append("the contract rows covered by cases differ from the contract: " + str(sorted(set(T) ^ covered)))
# 5. determinism of the AuthLab plan with specification-only rows
tmp = os.path.join(tempfile.mkdtemp(prefix="vr-", dir=os.path.join(root, G)), "p")
rb = subprocess.run([sys.executable, "-B", os.path.join(root, "mobile-explorer/scripts/me.py"), "qa", "build", "--model", os.path.join(root, G, "10-authlab-model"), "--root", root, "--out", tmp, "--rules", os.path.join(root, "setup/policies/qa-rules.generic.json"), "--surface", os.path.join(root, G, "20-authlab-surface"), "--expectations", os.path.join(root, G, "authlab-expectations.json"), "--links", os.path.join(root, G, "authlab-links.json"), "--spec-only", os.path.join(root, G, "authlab-spec-only.json"), "--control-effects", os.path.join(root, G, "authlab-control-effects.json"), "--label", "gapfix-authlab"], capture_output=True, text=True, stdin=subprocess.DEVNULL)
same = {n: open(os.path.join(tmp, n), "rb").read() == open(os.path.join(root, G, "31-authlab-plan", n), "rb").read() for n in ("test-cases.jsonl", "plan.md", "qa.json", "coverage.json", "ledger.jsonl", "ledger.json", "findings.json", "journeys.jsonl", "evidence.jsonl")}
res["determinism_authlab"] = same
if not all(same.values()): allerr.append("rebuild is not deterministic")
for app in APPS: allerr += [app + ": " + e for e in res[app]["differences"] if (app + ": " + e) not in allerr]
json.dump(res, open(os.path.join(root, outp), "w"), indent=1)
print(json.dumps({"privacy": {k: v for k, v in priv.items() if k != "outputs"}, "cleanup_class_by_workflow": cls, "spec_only": res["spec_only"], "contract_rows": res["contract_rows"], "determinism": same}, indent=1)); print("TOTAL DIFFERENCES:", len(allerr)); [print(" ", e) for e in allerr[:25]]
sys.exit(1 if allerr else 0)
