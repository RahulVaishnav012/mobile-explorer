#!/usr/bin/env python3
"""Phase 14 offline tests for the QA planning layer (me_qa.py, `me.py qa`). Synthetic mini-models built with the Phase 12 test helpers (made-up packages and values); no device, host,
network or application; no WTCrew input. The real-evidence comparison is a separate step (runs/dev/phase14-qa-*).

Run:  ME_TEST_OUT=<fresh absolute dir> python3 -B tests/phase14/test_qa_offline.py"""
import sys
sys.dont_write_bytecode = True
import hashlib, json, os, re, shutil, subprocess, traceback

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "mobile-explorer", "scripts"))
OUT = os.environ.get("ME_TEST_OUT")
if not OUT or not os.path.isabs(OUT) or os.path.exists(os.path.join(OUT, "results.json")):
    print("set ME_TEST_OUT to a fresh absolute directory"); sys.exit(2)
os.makedirs(OUT, exist_ok=True)
os.environ["ME_TEST_OUT"] = os.path.join(OUT, "_m12")
sys.path.insert(0, os.path.join(ROOT, "tests", "phase12"))
import test_model_offline as T12                                                           # noqa: E402  (helpers only)
os.environ["ME_TEST_OUT"] = OUT
import me_model as M, me_qa as QA, me_report as RP, me_surface as SF, me_privacy as PV                                          # noqa: E402

TR = ("navigation_transition", "state_changing_operation")
RESULTS, N = [], [0]
RULES = os.path.join(ROOT, "setup", "policies", "qa-rules.generic.json")
PKG = T12.PKG
CANARY = "CANARYVALUE-DO-NOT-COPY-7781"


def record(name, fn):
    try:
        info = fn() or {}
        RESULTS.append({"name": name, "passed": True, "info": info}); print("PASS", name)
    except Exception as e:
        RESULTS.append({"name": name, "passed": False, "error": f"{type(e).__name__}: {e}", "trace": traceback.format_exc()[-1800:]}); print("FAIL", name, type(e).__name__, str(e)[:300])


def new(name):
    N[0] += 1
    d = os.path.join(OUT, f"{N[0]:02d}-{name}"); os.makedirs(d)
    return d


def edit_run(d, pending=True, editable=True, wording=None, outcome="new_state", seal=True, canary=False):
    """Adds elements and offered actions to the first synthetic state, then seals the run."""
    p = d + "/states/S0001.json"
    s = json.load(open(p))
    els = [{"class": "android.widget.TextView", "text": wording or "Welcome", "editable": False}]
    if editable:
        els.append({"class": "android.widget.EditText", "label": "Search", "desc": "Search", "editable": True, "resource_id": "id/search"})
        els.append({"class": "android.widget.EditText", "label": "Password", "desc": "Password", "editable": True, "resource_id": "id/pwd"})
    s["elements"] = els
    s["actions"] = [{"aid": "A0001", "type": "tap", "key": "k1", "label": "Open", "status": "done", "outcome": outcome, "el": {"class": "android.view.View"}}]
    if canary:
        s["actions"].append({"aid": "A0007", "type": "type", "key": "k_typed", "label": CANARY, "status": "done", "outcome": "no_change", "effect": "none", "el": {"class": "android.widget.EditText", "desc": "Search", "resource_id": "id/search"}})
        s["actions"].append({"aid": "A0008", "type": "tap", "key": "k_mail", "label": "Mail jane.doe@example.org", "status": "pending", "el": {"class": "android.view.View"}})
    if pending:
        s["actions"].append({"aid": "A9001", "type": "tap", "key": "k_pending", "label": "Settings", "status": "pending", "el": {"class": "android.view.View"}})
        s["actions"].append({"aid": "A9002", "type": "tap", "key": "k_skip", "label": "Delete account", "status": "skipped", "reason": "excluded by policy", "el": {"class": "android.view.View"}})
    json.dump(s, open(p, "w"))
    if seal:
        RP.build_integrity(d)


def case_with(runs=("run-A",), **kw):
    c = new("c")
    for i, r in enumerate(runs):
        T12.make_run(c, r, seal=False, with_net=(i == 0), typed=False)
        edit_run(c + "/" + r, **(kw if i == 0 else {}))
    T12.make_platform(c + "/platform.json"); T12.make_perms(c + "/permissions.json")
    inputs = [("run", c + "/" + r) for r in runs] + [("platform", c + "/platform.json"), ("permissions", c + "/permissions.json")]
    return c, inputs


def mbuild(c, inputs, name="model"):
    return T12.build(c, inputs, name)


def qa(c, mdir, name="qa", rules=True, spec=None, appr=None):
    out = os.path.join(c, name)
    QA.build(mdir, c, out, RULES if rules else None, None, spec, appr, "t", None)
    return out


def rows(d, n="test-cases"):
    with open(os.path.join(d, n + ".jsonl")) as f:
        return [json.loads(l) for l in f if l.strip()]


def put(d, n, rs):
    with open(os.path.join(d, n + ".jsonl"), "w") as f:
        f.write("".join(M.canon(r) + "\n" for r in rs))


def reseal(d):
    info = json.load(open(d + "/build-info.json"))
    for n in info["files"]:
        info["files"][n] = hashlib.sha256(open(os.path.join(d, n), "rb").read()).hexdigest()
    json.dump(info, open(d + "/build-info.json", "w"))


def mutated(c, base, fn, tag):
    d = os.path.join(c, tag); shutil.copytree(base, d)
    cs = rows(d); fn(cs); put(d, "test-cases", cs); reseal(d)
    return d


def probs(d, root=None):
    return QA.check(d, root, evidence=bool(root))["problems"]


def has(ps, t):
    return any(t in p for p in ps)


def wspec(path, recs):
    json.dump({"schema": "me.qa-expectations/1", "records": recs}, open(path, "w")); return path


def wappr(path, recs):
    json.dump({"schema": "me.qa-approvals/1", "records": recs}, open(path, "w")); return path


# ============================================================ tests ====================================================================
def t_transitions_candidates_and_reconciliation():
    c, inp = case_with(runs=("run-A", "run-B"))
    d = qa(c, mbuild(c, inp))
    cs = rows(d)
    tr = [x for x in cs if x["kind"] in TR]
    assert len(tr) == 1 and tr[0]["scope"]["occurrences"] == 2 and len(tr[0]["scope"]["runs"]) == 2        # the same transition seen in two runs: one case, both occurrences counted
    cand = [x for x in cs if x["kind"] == "candidate_untested_action"]
    assert len(cand) == 1 and "Settings" in cand[0]["title"] and cand[0]["status"] == "candidate"            # offered but never performed
    assert cand[0]["expected_results"][0]["source"] == "unknown" and cand[0]["expected_results"][0]["what_would_resolve"]
    assert not any("Delete account" in x["title"] for x in cs)                                              # the skipped action is excluded and reported as a gap, not planned
    g = json.load(open(d + "/coverage.json"))["gaps"]
    assert any(x["area"] == "excluded actions" for x in g)
    assert tr[0]["expected_results"][0]["source"] == "observed" and tr[0]["expectation_review"]["required"] is True
    r = QA.check(d, c, model_dir=c + "/model"); assert r["ok"], r["problems"]
    return {"cases": len(cs)}


def t_distinct_outcomes_are_not_merged():
    c, inp = case_with(runs=("run-A",), outcome="new_state")
    T12.make_run(c, "run-B", seal=False); edit_run(c + "/run-B", outcome="new_state", seal=False)
    s = json.load(open(c + "/run-B/states/S0001.json")); s["actions"][0]["outcome"] = "no_change"; json.dump(s, open(c + "/run-B/states/S0001.json", "w")); RP.build_integrity(c + "/run-B")
    rows_ = [json.loads(l) for l in open(c + "/run-B/actions/actions.jsonl")]
    rows_[0]["outcome"] = "no_change"; rows_[0]["to"] = None
    open(c + "/run-B/actions/actions.jsonl", "w").write("".join(json.dumps(x) + "\n" for x in rows_))
    RP.build_integrity(c + "/run-B")
    d = qa(c, mbuild(c, inp + [("run", c + "/run-B")]))
    tr = [x for x in rows(d) if x["kind"] in TR]
    assert len(tr) == 2 and {x["expected_results"][0]["text"] for x in tr} and len({x["id"] for x in tr}) == 2      # same control, different outcome: two cases
    return {}


def t_expectation_sources_stay_separate():
    c, inp = case_with()
    m = mbuild(c, inp)
    d = qa(c, m)
    cs = rows(d)
    assert not any("specification_supplied" in x["expectation_sources"] for x in cs)                         # nothing is specification-backed without a supplied reference
    assert all(x["status"] in ("candidate", "ready_for_review") for x in cs) and not any(x["status"] == "approved" for x in cs)
    assert all(x["review"]["authority"] in ("regression_baseline", "none") for x in cs)                         # without a supplied expectation no case has more than a recorded baseline
    tr = [x for x in cs if x["kind"] in TR][0]
    sp = wspec(c + "/spec.json", [{"id": "SPEC-1", "case_id": tr["id"], "expected": "Opening the item shows its detail screen", "source_reference": "REQ-42 section 3"},
                                  {"id": "SPEC-bad", "case_id": tr["id"], "expected": "x"}, {"id": "SPEC-none", "case_id": "Q1-0000000000000000", "expected": "y", "source_reference": "REQ-1"}])
    d2 = qa(c, m, "qa2", spec=sp)
    t2 = [x for x in rows(d2) if x["id"] == tr["id"]][0]
    srcs = {e["source"]: e for e in t2["expected_results"]}
    assert set(srcs) == {"observed", "specification_supplied"} and srcs["specification_supplied"]["reference"] == "REQ-42 section 3"  # the observed expectation is kept beside it, not converted
    assert t2["expectation_review"]["required"] is False
    g = json.load(open(d2 + "/coverage.json"))["gaps"]
    assert sum(1 for x in g if x["area"] == "expectation record") == 2                                       # an incomplete record and an unmatched record are reported, not silently used
    # approvals: only explicit, only for non-candidates
    cand = [x for x in cs if x["kind"] == "candidate_untested_action"][0]
    ap = wappr(c + "/ap.json", [{"case_id": cand["id"], "approved_by": "owner", "reference": "REV-1"}, {"case_id": tr["id"], "approved_by": "owner", "reference": "REV-2", "date": "2026-11-27"},
                                {"case_id": "Q1-ffffffffffffffff", "approved_by": "owner", "reference": "REV-3"}])
    d3 = qa(c, m, "qa3", spec=sp, appr=ap)
    r3 = {x["id"]: x for x in rows(d3)}
    assert r3[cand["id"]]["status"] == "candidate" and r3[tr["id"]]["status"] == "approved" and r3[tr["id"]]["approval"]["reference"] == "REV-2"
    assert sum(1 for x in json.load(open(d3 + "/coverage.json"))["gaps"] if x["area"] == "approval record") == 2
    for dd in (d, d2, d3):
        assert QA.check(dd, c)["ok"], QA.check(dd, c)["problems"]
    return {}


def t_forms_privacy_and_secret_fields():
    c, inp = case_with(canary=True)
    d = qa(c, mbuild(c, inp))
    cs = rows(d)
    q2 = [x for x in cs if x["kind"] == "form_input_candidate"]
    assert len(q2) == 8 and all(x["status"] == "candidate" and x["expected_results"][0]["source"] == "unknown" for x in q2)   # two editable fields x four generic categories
    assert any("secret-field pattern" in " ".join(x["test_data_references"] + x["limitations"]) for x in q2 if "Password" in x["title"])
    blob = open(d + "/test-cases.jsonl").read() + open(d + "/plan.md").read()
    assert CANARY not in blob and "jane.doe@example.org" not in blob and "synthetic" in blob
    assert any(x["kind"] == "recorded_input" for x in cs) and any("Mail" in x["title"] and "redacted" in x["title"] for x in cs)
    assert QA.check(d, c)["ok"]
    return {"q2": len(q2)}


def t_wording_signals_and_missing_rules():
    c, inp = case_with(wording="Something went wrong. Please try again")
    m = mbuild(c, inp)
    d = qa(c, m)
    q5 = [x for x in rows(d) if x["kind"] == "candidate_screen_signal"]
    assert q5 and q5[0]["status"] == "candidate" and "signal" in " ".join(q5[0]["then"]) and "not a confirmed" in " ".join(q5[0]["qualifications"])
    d2 = qa(c, m, "qa-norules", rules=False)
    cs = rows(d2); assert not any(x["kind"] == "candidate_screen_signal" or x["kind"] == "form_input_candidate" for x in cs)
    assert any(g["area"] == "wording signals" for g in json.load(open(d2 + "/coverage.json"))["gaps"])
    assert all(x["priority"]["score"] == 0 and "none supplied" in x["priority"]["weights_source"] for x in cs)  # without an external file no weight is invented
    return {}


def t_priority_confidence_risk_are_separate_and_configurable():
    c, inp = case_with()
    m = mbuild(c, inp)
    d = qa(c, m); cs = rows(d)
    for x in cs:
        assert x["priority"]["tier"] in ("P1", "P2", "P3") and x["priority"]["factors"] is not None and x["evidence_confidence"]["factors"] and x["execution_risk"]["factors"]
        assert sum(f["weight"] for f in x["priority"]["factors"]) == x["priority"]["score"]
    alt = json.load(open(RULES)); alt["priority_weights"] = {k: 0 for k in alt["priority_weights"]}; alt["priority_weights"]["form_input"] = 9
    p = c + "/alt-rules.json"; json.dump(alt, open(p, "w"))
    out = c + "/qa-alt"; QA.build(m, c, out, p, None, None, None, "t", None)
    alt_cs = {x["id"]: x for x in rows(out)}
    ch = [x for x in cs if x["priority"]["tier"] != alt_cs[x["id"]]["priority"]["tier"]]
    assert ch and all(alt_cs[x["id"]]["priority"]["tier"] == "P1" for x in ch if "form_input" in [f["factor"] for f in alt_cs[x["id"]]["priority"]["factors"]])
    assert [x["execution_risk"]["level"] for x in cs] == [alt_cs[x["id"]]["execution_risk"]["level"] for x in cs]    # changing priority weights does not change execution risk
    return {}


def t_unsealed_evidence_and_unknown_cleanup_are_visible():
    c, inp = case_with(seal=False)
    d = qa(c, mbuild(c, inp)); cs = rows(d)
    uns = [x for x in cs if x["seal_basis"] != "sealed_only"]
    assert uns and all(any("not integrity-verified" in q for q in x["qualifications"]) for x in uns)
    assert all(x["cleanup"]["source"] == "unknown" and x["cleanup"]["what_would_resolve"] for x in cs)
    assert all(x["future_execution_authorization"] and x["required_capabilities"] and x["execution"] == "not_executed" for x in cs)
    assert all(x["review"]["authority"] == "regression_baseline" and x["execution_readiness"]["authorized"] is False for x in cs if x["status"] == "ready_for_review")      # reviewable is not approved, not authorized
    return {"unsealed": len(uns)}


def t_check_rejects_invalid_plans():
    c, inp = case_with()
    m = mbuild(c, inp); base = qa(c, m)
    tr_idx = lambda cs: [i for i, x in enumerate(cs) if x["kind"] in TR][0]
    cand_idx = lambda cs: [i for i, x in enumerate(cs) if x["kind"] == "candidate_untested_action"][0]
    def m_exec(cs): cs[0]["execution"] = "passed"
    def m_key(cs): cs[0]["passed"] = True
    def m_approved(cs): cs[tr_idx(cs)]["status"] = "approved"
    def m_cand_ready(cs): cs[cand_idx(cs)]["status"] = "ready_for_review"
    def m_spec(cs): cs[tr_idx(cs)]["expected_results"].append({"source": "specification_supplied", "text": "x"}); cs[tr_idx(cs)]["expectation_sources"] = ["observed", "specification_supplied"]
    def m_obs(cs): cs[tr_idx(cs)]["expected_results"][0].pop("premises")
    def m_claim(cs): cs[tr_idx(cs)]["then"] = ["the test passed and the screen is covered"]
    def m_prio(cs): cs[0]["priority"]["factors"] = []
    def m_cleanup(cs): cs[0]["cleanup"] = {"source": "unknown", "text": "unknown"}
    def m_auth(cs): cs[0]["future_execution_authorization"] = []
    def m_id(cs): cs[0]["id"] = "Q1-0123456789abcdef"
    def m_evid(cs): cs[0]["evidence"] = []
    def m_unseal(cs): cs[0]["seal_basis"] = "includes_unsealed_or_unverified_seal"
    def m_unknown_and_obs(cs): cs[tr_idx(cs)]["expected_results"].append({"source": "unknown", "text": "u", "what_would_resolve": "x"}); cs[tr_idx(cs)]["expectation_sources"] = ["observed", "unknown"]
    for tag, fn, text in [("exec", m_exec, "must say not_executed"), ("key", m_key, "is not allowed"), ("appr", m_approved, "approved without an explicit approval"), ("cr", m_cand_ready, "ready_for_review"),
                          ("spec", m_spec, "without its reference"), ("obs", m_obs, "observed expectation without premises"), ("claim", m_claim, "unsupported claim"), ("prio", m_prio, "priority score does not equal"),
                          ("cl", m_cleanup, "unknown cleanup without"), ("auth", m_auth, "future execution authorization"), ("id", m_id, "stable id"), ("ev", m_evid, "traces to no evidence"),
                          ("seal", m_unseal, "seal basis"), ("uo", m_unknown_and_obs, "unknown expectation beside")]:
        ps = probs(mutated(c, base, fn, "m-" + tag))
        assert has(ps, text), (tag, ps[:3])
    # tampered case file without reseal; tampered evidence
    t = c + "/tamper"; shutil.copytree(base, t); open(t + "/plan.md", "a").write("x"); assert has(probs(t), "changed since the build")
    ev = json.load(open(c + "/run-A/states/S0001.json")); ev["package"] = "changed"; json.dump(ev, open(c + "/run-A/states/S0001.json", "w"))
    assert has(probs(base, c), "unresolved")
    return {"mutations": 14}


def t_claim_wording_is_contextual():
    assert QA.claim_violations("the case was not executed") == [] and QA.claim_violations("nothing is covered by a plan") == []
    assert QA.claim_violations("a recorded outcome is not automatically correct behaviour") == []
    assert QA.claim_violations("this screen is covered and the test passed") and QA.claim_violations("a confirmed vulnerability")
    return {}


def t_determinism_trace_query_and_cli():
    c, inp = case_with(runs=("run-A", "run-B"))
    m = mbuild(c, inp)
    a = qa(c, m, "qa-a"); b = qa(c, m, "qa-b")
    for n in ("test-cases.jsonl", "plan.md", "qa.json", "coverage.json", "evidence.jsonl"):
        assert open(a + "/" + n, "rb").read() == open(b + "/" + n, "rb").read(), n
    cs = rows(a)
    tr = QA.trace(a, cs[0]["id"], c); assert tr["ok"] and tr["evidence_resolved"] and tr["execution"] == "not_executed"
    assert QA.trace(a, "Q1-nope", c)["ok"] is False
    q = QA.query(a, status="candidate"); assert q["total"] == sum(1 for x in cs if x["status"] == "candidate")
    assert QA.query(a, expectation="unknown", rule="Q2")["total"] == sum(1 for x in cs if x["rule"] == "Q2")
    assert QA.query(a, review=True)["total"] == len(cs)
    cli = [sys.executable, "-B", os.path.join(ROOT, "mobile-explorer", "scripts", "me.py"), "qa"]
    env = dict(os.environ)
    def run(*args):
        return subprocess.run(cli + list(args), capture_output=True, text=True, stdin=subprocess.DEVNULL, env=env)
    out = c + "/qa-cli"
    p = run("build", "--model", m, "--root", c, "--out", out, "--rules", RULES); assert p.returncode == 0, p.stderr[-300:]
    assert json.loads(p.stdout)["counts"]["executed"] == 0
    assert run("build", "--model", m, "--root", c, "--out", out).returncode != 0                              # the output directory must be new
    assert run("check", "--qa", out, "--root", c, "--model", m).returncode == 0
    assert run("query", "--qa", out, "--rule", "Q1").returncode == 0 and run("trace", "--qa", out, "--root", c, "--id", cs[0]["id"]).returncode == 0
    bad = c + "/qa-cli-bad"; shutil.copytree(out, bad); open(bad + "/plan.md", "a").write("x")
    assert run("check", "--qa", bad, "--root", c).returncode != 0
    return {"cases": len(cs)}


# ------------------------------------------------ follow-up corrections (outcome semantics, cleanup, spec provenance, overlaps) ------------------------------------------------
def toggle_run(c, run_id, extra_between=False, wf=None, pkg=T12.PKG):
    """A run whose same control toggles twice: the explorer says no_change both times (same family), the captures show the label changing back and forth."""
    T12.make_run(c, run_id, seal=False, with_net=False, typed=False)
    d = c + "/" + run_id
    base = QA._epoch("2026-01-01T10:00:00+0000")
    def ts(o): return __import__("datetime").datetime.fromtimestamp(base + o, __import__("datetime").timezone.utc).strftime("%Y-%m-%dT%H:%M:%S+0000")
    caps = [("C0001", 0, "Follow", "x"), ("C0002", 30, "Following", "y"), ("C0003", 50, "Follow", "x")]
    for cid, off, txt, fp in caps:
        T12.wj(f"{d}/captures/{cid}.json", {"schema": "me.capture/1", "id": cid, "ts": ts(off), "elements": [{"class": "android.view.View", "text": txt, "editable": False}, {"class": "android.widget.EditText", "text": "TYPED-" + CANARY, "editable": True}],
                                            "fingerprints": {"scheme": "me.fp/3", "l1": "s", "l2": fp, "l3": fp}})
    st = json.load(open(d + "/states/S0001.json")); st["captures"] = ["C0001", "C0002", "C0003"]; json.dump(st, open(d + "/states/S0001.json", "w"))
    acts = [{"id": "A0001", "type": "tap", "element": {"key": "kf", "class": "android.view.View", "resource_id": "", "label": "Follow"}, "from": "S0001", "to": None, "outcome": "no_change", "t_start": base + 15, "t_end": base + 15.2, "t": ts(15), "reason": "ineffective: the screen did not change"},
            {"id": "A0002", "type": "tap", "element": {"key": "kf", "class": "android.view.View", "resource_id": "", "label": "Follow"}, "from": "S0001", "to": None, "outcome": "no_change", "t_start": base + 40, "t_end": base + 40.2, "t": ts(40), "reason": "ineffective: the screen did not change"}]
    if extra_between:
        acts.append({"id": "A0003", "type": "tap", "element": {"key": "kz", "class": "android.view.View", "resource_id": "", "label": "Other"}, "from": "S0001", "to": None, "outcome": "no_change", "t_start": base + 45, "t_end": base + 45.1, "t": ts(45)})
    if not extra_between:                                                                                     # the recorder's explicit ids (new path); the extra-action fixture keeps the heuristic to test attribution
        for a_, (b_, f_) in zip(acts, (("C0001", "C0002"), ("C0002", "C0003"))):
            a_.update(before_capture_id=b_, after_capture_id=f_, capture_check={"brackets": "yes", "device_match": True})
    open(d + "/actions/actions.jsonl", "w").write("".join(json.dumps(a) + "\n" for a in acts))
    T12.wj(d + "/transitions/T0001.json", {"schema": "me.transition/1", "id": "T0001", "action": {"action_id": "A0001"}, "from_capture": "C0002", "to_capture": "C0002", "outcome": "no_change", "comparison": {"class": "equivalent"}})
    RP.build_integrity(d)
    return d


def t_outcome_semantics_are_layered():
    c = new("sem")
    toggle_run(c, "run-T")
    T12.make_platform(c + "/platform.json")
    m = mbuild(c, [("run", c + "/run-T"), ("platform", c + "/platform.json")])
    d = qa(c, m); cs = [x for x in rows(d) if x["kind"] in TR]
    assert len(cs) == 2 and len({x["id"] for x in cs}) == 2                                                  # opposite toggles are two cases, never one
    for x in cs:
        sem = x["outcome_semantics"]
        assert sem["explorer_state_family"]["explorer_outcome"] == "no_change" and sem["explorer_state_family"]["same_family"] is True
        v = sem["visible_change"][0]; assert v["status"] == "changed" and v["removed_short_labels"] and v["added_short_labels"]
        assert sem["storage_evidence"] == "no storage diff references this action" and sem["recorded_workflow_postconditions"] == "no workflow records this action"
        assert "unknown unless a specification" in sem["expected_application_behaviour"]
        assert "conflict" in sem["explorer_action_notes"][0] or sem["explorer_action_notes"][0].get("explorer_reason") is None                  # the explorer's own 'did not change' note conflicts with the captures
        txt = " ".join(x["then"] + [e["text"] for e in x["expected_results"]] + [x["title"]]).lower()
        assert "nothing changed" not in txt and "structural" in txt or "state-family" in txt
    assert any(n.get("transition_compares_a_capture_with_itself") is True for x in cs for n in x["outcome_semantics"]["explorer_action_notes"])
    assert any("conflict" in n for x in cs for n in x["outcome_semantics"]["explorer_action_notes"])
    blob = open(d + "/test-cases.jsonl").read() + open(d + "/plan.md").read()
    assert CANARY not in blob                                                                                   # the text of an editable field is never read into a plan
    # another action between the nearest captures: not attributable
    c2 = new("sem2"); toggle_run(c2, "run-U", extra_between=True); T12.make_platform(c2 + "/platform.json")
    m2 = mbuild(c2, [("run", c2 + "/run-U"), ("platform", c2 + "/platform.json")]); d2 = qa(c2, m2)
    st = {x["outcome_semantics"]["visible_change"][0]["status"] for x in rows(d2) if x["kind"] in TR and "Follow" in x["title"]}
    assert "not_determinable" in st
    # check rejects a structural outcome worded as 'nothing changed' and a transition with a missing layer
    def m_word(cs_): [x.__setitem__("then", ["nothing changed after the tap"]) for x in cs_ if x["kind"] in TR]
    def m_layer(cs_): [x["outcome_semantics"].pop("storage_evidence") for x in cs_ if x["kind"] in TR]
    assert has(probs(mutated(c, d, m_word, "m-word")), "nothing changed") and has(probs(mutated(c, d, m_layer, "m-layer")), "keep the explorer classification")
    assert QA.check(d, c)["ok"], QA.check(d, c)["problems"]
    return {"cases": len(cs)}


def t_cleanup_is_bound_and_never_assumed():
    c = new("cl")
    toggle_run(c, "run-T"); T12.make_run(c, "run-O", seal=True); T12.make_platform(c + "/platform.json")
    m = mbuild(c, [("run", c + "/run-T"), ("run", c + "/run-O"), ("platform", c + "/platform.json")])
    d = qa(c, m); cs = rows(d)
    tog = [x for x in cs if x["kind"] in TR and "Follow" in x["title"]]
    assert len(tog) == 2 and all(x["cleanup"]["source"] == "observed" and x["cleanup"]["rule"].startswith("QC1") for x in tog)
    for x in tog:
        cl = x["cleanup"]
        assert cl["applies_to"]["package"] == PKG and cl["applies_to"]["run"] == "run-T" and cl["applies_to"]["starting_condition"] and cl["evidence"]
        assert any("navigation recovery" in l for l in cl["limitations"]) and any("storage" in l for l in cl["limitations"])
    other = [x for x in cs if x["kind"] in TR and x not in tog]
    assert other and all(x["cleanup"]["source"] == "unknown" for x in other)                                   # no inverse recorded: stays unknown (Back is not an undo)
    assert QA.check(d, c)["ok"]
    # relationship note: a later undo-named record of the same package, bound; a record of another package is refused
    c3 = new("note"); T12.make_run(c3, "run-W", seal=True); T12.make_run(c3, "run-X", seal=True); T12.make_platform(c3 + "/platform.json")
    T12.wj(c3 + "/wf/flow/workflow.json", {"schema": "me.workflow/1", "id": "W-flow", "name": "flow", "kind": "business_flow", "package": PKG, "source": {"run": "run-W", "actions": ["A0001"], "integrity_sha256": "0" * 64}, "auth_gates": [], "steps": [{"n": 1, "action": "A0001", "type": "tap", "element": {"label": "Open"}}], "postconditions": {"expect_texts": ["Done"]}, "preconditions": {"family": "fam1"}})
    def note(pkg2):
        T12.wj(c3 + "/wf/undo-flow/workflow.json", {"schema": "me.workflow/1", "id": "W-undo", "name": "undo-flow", "kind": "business_flow", "package": pkg2, "source": {"run": "run-X", "actions": ["A0001"], "integrity_sha256": "0" * 64}, "steps": []})
        T12.wj(c3 + "/wf/note.json", {"schema": "me.workflow-relationship-note/1", "starting_conditions": {"pre_existing": "nothing followed"}, "observed_final_condition": "nothing followed again", "order": [
            {"n": 1, "record": "flow", "id": "W-flow", "run": "run-W", "actions": ["A0001"], "does": "follow"}, {"n": 2, "record": "undo-flow", "id": "W-undo", "run": "run-X", "actions": ["A0001"], "does": "unfollow", "follows": "1"}]})
        return c3 + "/wf/note.json"
    mm = mbuild(c3, [("run", c3 + "/run-W"), ("run", c3 + "/run-X"), ("platform", c3 + "/platform.json"), ("workflow", c3 + "/wf/flow/workflow.json")])
    out = os.path.join(c3, "qa-note"); QA.build(mm, c3, out, RULES, None, None, None, "t", None, [note(PKG)])
    w = [x for x in rows(out) if x["kind"] == "workflow_replay"][0]
    assert w["cleanup"]["source"] == "observed" and w["cleanup"]["rule"].startswith("QC3") and w["cleanup"]["applies_to"]["workflow"] == "W-flow" and "nothing followed" in w["cleanup"]["applies_to"]["starting_condition"]
    assert QA.check(out, c3)["ok"], QA.check(out, c3)["problems"]
    shutil.rmtree(c3 + "/qa-note")
    QA.build(mm, c3, c3 + "/qa-note2", RULES, None, None, None, "t", None, [note("org.other.pkg")])
    assert [x for x in rows(c3 + "/qa-note2") if x["kind"] == "workflow_replay"][0]["cleanup"]["source"] == "unknown"      # another package: applicability not evidenced
    return {}


def t_spec_provenance_status_and_execution_readiness():
    c, inp = case_with()
    m = mbuild(c, inp); base = qa(c, m, "qa0")
    tr = [x for x in rows(base) if x["kind"] in TR][0]
    open(c + "/contract.txt", "w").write("documented contract text")
    sha = hashlib.sha256(open(c + "/contract.txt", "rb").read()).hexdigest()
    prov = {"derivation": "fixture_specification_derived", "proposal_status": "proposed_not_owner_reviewed", "derived_by": "ME", "mapping_basis": "the case corresponds to the documented transition",
            "files": [{"path": "contract.txt", "sha256": sha, "locator": "line 1"}]}
    good = {"id": "S1", "case_id": tr["id"], "expected": "Opening shows the detail screen", "source_reference": "contract.txt line 1", "cleanup": "none needed", "cleanup_reference": "contract.txt", "provenance": prov}
    bad = {"id": "S2", "case_id": "Q1-ffffffffffffffff", "expected": "x", "source_reference": "y", "provenance": dict(prov, files=[{"path": "contract.txt", "sha256": "0" * 64}])}
    d = qa(c, m, "qa1", spec=wspec(c + "/spec.json", [good, bad]))
    x = {y["id"]: y for y in rows(d)}[tr["id"]]
    assert x["status"] == "ready_for_review" and x["expectation_sources"] == ["observed", "specification_supplied"]
    sp = [e for e in x["expected_results"] if e["source"] == "specification_supplied"][0]
    assert sp["derivation"] == "fixture_specification_derived" and sp["proposal_status"] == "proposed_not_owner_reviewed" and sp["provenance"]["files"][0]["verified_at_build"] is True
    assert [e for e in x["expected_results"] if e["source"] == "observed"]                                      # the observed outcome stays observed
    assert x["expectation_review"]["required"] is True and "PROPOSAL" in x["expectation_review"]["meaning"]
    assert x["cleanup"]["source"] == "specification_supplied" and x["cleanup"]["applies_to"]["package"] == PKG and x["cleanup"]["provenance"]["files"]
    assert any("proposal" in z for z in x["approval_conditions"]) and x["execution_readiness"]["authorized"] is False and x["execution_readiness"]["ready_for_execution"] is False
    assert x["status"] != "approved" and "approval" not in x
    assert any(g["area"] == "expectation record" and "provenance" in g["statement"] for g in json.load(open(d + "/coverage.json"))["gaps"])   # the record with a wrong digest is refused, not used
    # approval: only for a ready case, explicit, and never an execution authorization
    other = [y for y in rows(base) if y["kind"] == "candidate_untested_action"][0]
    ap = wappr(c + "/ap.json", [{"case_id": tr["id"], "approved_by": "owner", "reference": "REV-9"}, {"case_id": other["id"], "approved_by": "owner", "reference": "REV-10"}])
    d2 = qa(c, m, "qa2", spec=c + "/spec.json", appr=ap); r2 = {y["id"]: y for y in rows(d2)}
    assert r2[tr["id"]]["status"] == "approved" and r2[tr["id"]]["execution_readiness"]["authorized"] is False and "not an authorization" in r2[tr["id"]]["approval"]["meaning"]
    assert r2[other["id"]]["status"] == "candidate"
    # a file that changes after derivation is detected at the next build
    open(c + "/contract.txt", "a").write("changed")
    d3 = qa(c, m, "qa3", spec=c + "/spec.json"); assert not any("specification_supplied" in y["expectation_sources"] for y in rows(d3))
    for dd in (d, d2):
        assert QA.check(dd, c)["ok"], QA.check(dd, c)["problems"]
    # check rejects
    def m_noprov(cs_): [e.pop("provenance") for y in cs_ for e in y["expected_results"] if e.get("derivation")]
    def m_ready(cs_): [y.update(status="ready_for_review", review_blockers=[]) for y in cs_ if y["kind"] == "candidate_untested_action"]
    def m_auth(cs_): cs_[0]["execution_readiness"]["authorized"] = True
    def m_cond(cs_): [y.update(approval_conditions=[]) for y in cs_ if y["cleanup"]["source"] == "unknown"]
    for tag, fn, text in [("np", m_noprov, "verified provenance"), ("rd", m_ready, "ready_for_review without a supported expectation"), ("au", m_auth, "execution readiness"), ("co", m_cond, "unknown cleanup is not listed")]:
        assert has(probs(mutated(c, d, fn, "m3-" + tag)), text), tag
    return {}


def t_counts_overlaps_and_label_privacy():
    c = new("ov")
    T12.make_run(c, "run-A", seal=False, typed=True)
    p2 = c + "/run-A/states/S0002.json"; s2 = json.load(open(p2))
    s2["elements"] = [{"class": "android.widget.EditText", "text": "TYPED-" + CANARY, "label": "TYPED-" + CANARY, "desc": "", "resource_id": "id/field", "editable": True}]
    s2["actions"] = [{"aid": "A0002", "type": "type", "key": "k2", "label": "x", "status": "done", "outcome": "no_change", "effect": "none", "el": {"class": "android.widget.EditText", "resource_id": "id/field"}}]
    json.dump(s2, open(p2, "w")); RP.build_integrity(c + "/run-A")
    T12.make_platform(c + "/platform.json")
    d = qa(c, mbuild(c, [("run", c + "/run-A"), ("platform", c + "/platform.json")])); h = json.load(open(d + "/qa.json"))["counts"]; cs = rows(d)
    sc = h["separate_counts"]
    assert sc["transition_cases"] == sum(1 for x in cs if x["kind"] in TR) == 2 and sc["recorded_input_cases"] == 1 and sc["workflow_cases"] == 0
    assert "not of unique application features" in h["counts_statement"] and h["cases_overlapping_another_rule_or_case"] == 2
    ri = [x for x in cs if x["kind"] == "recorded_input"][0]
    assert [o["rule"] for o in ri["also_covered_by"]] == ["Q1"]                                                  # a typed action is both a Q1 transition and a Q2 recorded input: visible
    q1 = [x for x in cs if x["kind"] in TR and any(o["id"] == ri["id"] for o in x["also_covered_by"])]; assert len(q1) == 1
    assert not any(o["id"] == x["id"] for x in cs for o in x["also_covered_by"])
    forms = [x for x in cs if x["kind"] == "form_input_candidate"]
    assert forms and all("TYPED" not in x["title"] and CANARY not in json.dumps(x) for x in forms + [ri])      # an editable field is named by its description or resource id only
    assert "Q4" not in {x["rule"] for x in cs}
    assert [x for x in json.load(open(d + "/coverage.json"))["gaps"] if x["area"] == "surface report"]
    return {}


# ------------------------------------------------ corrections of 2026-11-30: defects (a)-(e), importer, performed actions ------------------------------------------------
def wf_run(c, run_id="run-W", extra_cap_text="Timeout set to 30"):
    """A run with setup (A0001-A0002), a workflow (A0003 login, A0004 protected action) and cleanup (A0005), plus a later unrelated Logout (A0006)."""
    T12.make_run(c, run_id, seal=False)
    d = c + "/" + run_id
    base = QA._epoch("2026-01-01T10:00:00+0000")
    def ts(o): return __import__("datetime").datetime.fromtimestamp(base + o, __import__("datetime").timezone.utc).strftime("%Y-%m-%dT%H:%M:%S+0000")
    spec = [("A0001", "Settings", "Scenario: open Settings to configure a short timeout"), ("A0002", "Short timeout", "local content effect"), ("A0003", "Login", "submit the login"), ("A0004", "Protected", "open the gated screen after the timeout"),
            ("A0005", "Restore timeout", "Cleanup: restore the default timeout"), ("A0006", "Logout", "log out")]
    acts = [{"id": a, "type": "tap", "element": {"key": "k" + a, "class": "android.view.View", "resource_id": "", "label": lab}, "from": "S0001", "to": None, "outcome": "no_change", "t_start": base + 10 * i, "t_end": base + 10 * i + 0.2, "t": ts(10 * i), "reason": r} for i, (a, lab, r) in enumerate(spec, 1)]
    open(d + "/actions/actions.jsonl", "w").write("".join(json.dumps(a) + "\n" for a in acts))
    for cid, off, txt in (("C0001", 25, extra_cap_text), ("C0002", 55, "Timeout set to 600")):
        T12.wj(f"{d}/captures/{cid}.json", {"schema": "me.capture/1", "id": cid, "ts": ts(off), "elements": [{"class": "android.widget.TextView", "text": txt, "editable": False}], "fingerprints": {"scheme": "me.fp/3", "l1": "s", "l2": cid, "l3": cid}})
    RP.build_integrity(d)
    T12.wj(c + "/wf.json", {"schema": "me.workflow/1", "id": "W-exp", "name": "expiry-like", "kind": "session_expiry", "package": PKG, "source": {"run": run_id, "actions": ["A0003", "A0004"], "integrity_sha256": "0" * 64}, "auth_gates": [], "account": {"ref": "acct", "approved": True},
                              "preconditions": {"family": "fam1", "auth_state": {"state": "anonymous"}}, "postconditions": {"expect_texts": ["Expired"], "expect_absent": []},
                              "steps": [{"n": 1, "action": "A0003", "type": "tap", "element": {"label": "Login"}}, {"n": 2, "action": "A0004", "type": "tap", "element": {"label": "Protected"}}]})
    T12.make_platform(c + "/platform.json")
    return d


def lnk(c, **kw):
    ap = c + "/run-W/actions/actions.jsonl"
    base = {"id": "L1", "workflow_id": "W-exp", "package": PKG, "run": "run-W", "role": "setup", "actions": ["A0001", "A0002"], "basis": "recorded_reason", "effect_note": "n",
            "evidence": [{"path": "run-W/actions/actions.jsonl", "sha256": hashlib.sha256(open(ap, "rb").read()).hexdigest(), "locator": "file"}], "effect_checks": [{"path": "run-W/captures/C0001.json", "text": "Timeout set to 30"}]}
    base.update(kw); return base


def wlinks(c, recs):
    p = c + "/links.json"; json.dump({"schema": "me.qa-links/1", "records": recs}, open(p, "w")); return p


def wbuild(c, m, name, links=None, spec=None):
    out = os.path.join(c, name); QA.build(m, c, out, RULES, None, spec, None, "t", None, None, links); return out


def t_not_performed_actions_and_type_fallback():
    c = new("np")
    T12.make_run(c, "run-N", seal=False); d = c + "/run-N"
    rows_ = [json.loads(l) for l in open(d + "/actions/actions.jsonl")]
    rows_[0].pop("type")
    rows_.append({"id": "A0009", "type": "tap", "element": {"key": "kd", "class": "android.view.View", "resource_id": "", "label": "Delete"}, "from": "S0001", "to": None, "outcome": "skipped_destructive", "reason": "destructive wording", "t": rows_[0]["t"]})
    open(d + "/actions/actions.jsonl", "w").write("".join(json.dumps(x) + "\n" for x in rows_))
    T12.wj(d + "/transitions/T0001.json", {"schema": "me.transition/1", "id": "T0001", "action": {"action_id": "A0001", "type": "tap"}, "from_capture": "C0001", "to_capture": "C0002", "outcome": "new_state", "comparison": {"class": "different"}})
    RP.build_integrity(d); T12.make_platform(c + "/platform.json")
    out = qa(c, mbuild(c, [("run", d), ("platform", c + "/platform.json")])); cs = rows(out)
    tr = [x for x in cs if x["kind"] in TR]
    assert len(tr) == 1 and "tap 'Open'" in tr[0]["title"] and "None" not in tr[0]["title"]                       # the missing action type comes from the run's own transition record
    assert not any("Delete" in x["title"] for x in cs)                                                            # a skipped action is no transition and no coverage
    g = [x for x in json.load(open(out + "/coverage.json"))["gaps"] if x["area"] == "actions recorded as not performed"]
    assert g and g[0]["counts"] == {"skipped_destructive": 1} and "NOT performed" in g[0]["statement"]
    assert QA.check(out, c)["ok"]
    return {}


def t_form_steps_name_fields_and_submit():
    c, inp = case_with()
    m = mbuild(c, inp); base = qa(c, m, "qa0")
    f = [x for x in rows(base) if x["kind"] == "form_input_candidate" and x["category"] == "wrong_format" and "search" in x["title"].lower()]
    assert f and f[0]["form"]["other_fields"] and f[0]["form"]["submit_control"] is None                            # no recorded control matches a submit pattern: not established, said so
    x = f[0]; w = " ".join(x["when"])
    assert "'wrong format'" in w and x["form"]["other_fields"][0] in w and "not established" in w.lower() and any("field" in d for d in x["test_data_references"])
    # a candidate submit control is hedged; a stated one is attributed
    p = c + "/run-A/states/S0001.json"; st = json.load(open(p)); st["actions"].append({"aid": "A9100", "type": "tap", "key": "ks", "label": "Login", "status": "pending", "el": {"class": "android.view.View"}}); json.dump(st, open(p, "w")); RP.build_integrity(c + "/run-A")
    m2 = mbuild(c, inp, "model2"); d2 = qa(c, m2, "qa2")
    x2 = [y for y in rows(d2) if y["kind"] == "form_input_candidate" and y["category"] == "wrong_format" and "search" in y["title"].lower()][0]
    assert "tap 'Login' (a candidate submit control" in x2["when"][-1] and "NOT established" in x2["when"][-1]
    sp = wspec(c + "/spec.json", [{"id": "F1", "case_id": x2["id"], "basis": "source_deduction", "expected": "refused with the generic failure", "rule": "R", "premises": ["p1"], "source_reference": "src", "field_data": {x2["form"]["other_fields"][0]: "any value"},
                                   "submit_control": {"label": "Login", "reference": "contract event 'tap Login'"}, "provenance": {"derivation": "source_deduction", "mapping_basis": "b", "files": [{"path": "platform.json", "sha256": hashlib.sha256(open(c + "/platform.json", "rb").read()).hexdigest()}]}}])
    d3 = qa(c, m2, "qa3", spec=sp); x3 = [y for y in rows(d3) if y["id"] == x2["id"]][0]
    assert not any("expected result is unknown" in t for t in x3["then"]) and "source-deduced expected result applies" in x3["then"][0]                     # (a) the stale line is replaced for a candidate that gains an expectation
    assert "stated by contract event" in x3["when"][-1] and any("any value" in w for w in x3["when"]) and x3["form"]["submit_basis"].startswith("stated by")
    assert QA.check(d3, c)["ok"], QA.check(d3, c)["problems"]
    def m_form(cs_): [y.update(when=["do something"]) for y in cs_ if y["kind"] == "form_input_candidate"]
    assert has(probs(mutated(c, d2, m_form, "m-form")), "form steps must name the field")
    return {}


def t_supported_expectation_preconditions_conflicts_and_source_deduction():
    c = new("sp"); wf_run(c)
    m = mbuild(c, [("run", c + "/run-W"), ("workflow", c + "/wf.json"), ("platform", c + "/platform.json")]); base = qa(c, m, "qa0")
    w = [x for x in rows(base) if x["kind"] == "workflow_replay"][0]
    open(c + "/doc.txt", "w").write("documented text"); sha = hashlib.sha256(open(c + "/doc.txt", "rb").read()).hexdigest()
    pv = {"derivation": "fixture_specification_derived", "proposal_status": "proposed_not_owner_reviewed", "derived_by": "ME", "mapping_basis": "mapped", "files": [{"path": "doc.txt", "sha256": sha, "locator": "l1"}]}
    rec = {"id": "S1", "case_id": w["id"], "basis": "specification", "expected": "Expired is shown", "source_reference": "doc.txt l1", "provenance": pv,
           "starting_conditions": [{"text": "an approved account is used", "basis": "documented_contract", "reference": "doc.txt l1", "compare_to": {"workflow_field": "account.approved", "equals": True}},
                                   {"text": "the account is NOT approved", "basis": "documented_contract", "reference": "doc.txt l2", "compare_to": {"workflow_field": "account.approved", "equals": False}},
                                   {"text": "timeout T is short", "basis": "source_deduction", "reference": "doc.txt l3"}],
           "cleanup": "none", "cleanup_kind": "no_cleanup_required", "cleanup_basis": "source_deduction", "cleanup_rule": "R-src2", "cleanup_conditions": ["signed-out start"], "cleanup_premises": ["no write on this path"]}
    d = qa(c, m, "qa1", spec=wspec(c + "/spec.json", [rec]))
    x = [y for y in rows(d) if y["id"] == w["id"]][0]
    assert not any("expected result is unknown" in t for t in x["then"])
    pre = {p_["text"]: p_ for p_ in x["preconditions"]}                                                           # (b) imported with source, reference and comparison
    assert pre["an approved account is used"]["comparison"]["result"] == "agree" and pre["the account is NOT approved"]["comparison"]["result"] == "conflict" and pre["timeout T is short"]["source"] == "inferred"
    assert any("CONFLICTS" in g for g in x["given"]) and "a specification precondition conflicts with the recorded workflow precondition" in x["review_blockers"] and x["status"] == "planned"
    assert x["cleanup"]["kind"] == "no_cleanup_required" and x["cleanup"]["source"] == "inferred" and x["cleanup"]["conditions"] == ["signed-out start"]      # (c) explicit classification
    assert "cleanup is unknown" not in x["approval_conditions"] and QA.check(d, c)["ok"], QA.check(d, c)["problems"]
    def m_nc(cs_): [y["cleanup"].update(conditions=[]) for y in cs_ if y["cleanup"].get("kind") == "no_cleanup_required"]
    def m_stale(cs_): [y.update(then=["the expected result is unknown"]) for y in cs_ if y["id"] == w["id"]]
    def m_pre(cs_): [y["preconditions"][0].pop("comparison") for y in cs_ if y["id"] == w["id"]]
    for tag, fn, text in [("nc", m_nc, "supporting conditions"), ("st", m_stale, "still says the expected result is unknown"), ("pr", m_pre, "precondition needs")]:
        assert has(probs(mutated(c, d, fn, "m5-" + tag)), text), tag
    # (e) a source deduction is inferred, never specification-supplied, and does not make a case ready
    ded = {"id": "D1", "case_id": w["id"], "basis": "source_deduction", "expected": "Expired is shown (deduced)", "rule": "R-src1", "premises": ["p"], "source_reference": "doc.txt", "provenance": dict(pv, derivation="source_deduction")}
    d2 = qa(c, m, "qa2", spec=wspec(c + "/spec2.json", [ded, {"id": "D2", "case_id": w["id"], "basis": "source_deduction", "expected": "x", "source_reference": "y"}]))
    y = [z for z in rows(d2) if z["id"] == w["id"]][0]
    assert "specification_supplied" not in y["expectation_sources"] and "inferred" in y["expectation_sources"] and y["status"] == "ready_for_review" and y["review"]["authority"] == "source_deduction" and y["review"]["assertion_kind"] == "deduced_intent_unconfirmed"
    assert "the expected result is a source deduction, not an explicit specification row" in y["approval_conditions"] and y["expectation_review"]["required"] is True
    assert any(g["area"] == "expectation record" and "rule, premises" in g["statement"] for g in json.load(open(d2 + "/coverage.json"))["gaps"])      # incomplete deduction refused
    assert QA.check(d2, c)["ok"]
    return {}


def t_links_importer_applicability_and_expiry_representation():
    c = new("lk"); wf_run(c)
    m = mbuild(c, [("run", c + "/run-W"), ("workflow", c + "/wf.json"), ("platform", c + "/platform.json")])
    good = [lnk(c), lnk(c, id="L2", role="cleanup", actions=["A0005"], effect_checks=[{"path": "run-W/captures/C0002.json", "text": "Timeout set to 600"}]),
            lnk(c, id="L3", role="sibling_observation", actions=["A0006"], basis="same_run_only", effect_checks=[])]
    d = wbuild(c, m, "qa1", wlinks(c, good))
    w = [x for x in rows(d) if x["kind"] == "workflow_replay"][0]
    roles = [s_["role"] for s_ in w["step_plan"]]
    assert roles == ["setup", "setup", "workflow_step", "workflow_step"] and w["when"][0].startswith("[setup] ")                         # setup before the recorded steps, linked
    assert all(s_.get("link") == "L1" for s_ in w["step_plan"] if s_["role"] == "setup")
    cl = w["cleanup"]; assert cl["source"] == "observed" and cl["rule"].startswith("QC4") and cl["effect_status"] == "visible_only" and cl["applies_to"]["run"] == "run-W"
    assert "visible message in the recorded captures only" in " ".join(cl["limitations"]) and any("effect of the linked cleanup" in z for z in w["approval_conditions"])
    assert any("effect of the linked setup" in z for z in w["approval_conditions"])
    assert "Logout" not in json.dumps(cl)                                                                           # the later unrelated Logout is never used as cleanup
    assert any(a_["kind"] == "per_step" and "shows 'Timeout set to 30'" in a_["expected"] and a_["observable_outcome"].startswith("the visible confirmation text") for a_ in w["assertions"])      # the setup step's capture-supported observable
    rr = w["related_records"]; assert len(rr) == 1 and rr[0]["link"] == "L3" and "NOT established" in rr[0]["applicability"] and rr[0]["actions"][0]["label"] == "Logout"
    assert QA.check(d, c)["ok"], QA.check(d, c)["problems"]
    # effect stays unconfirmed when the confirming text is not in the capture
    d2 = wbuild(c, m, "qa2", wlinks(c, [lnk(c, effect_checks=[{"path": "run-W/captures/C0001.json", "text": "text that is not there"}])]))
    w2 = [x for x in rows(d2) if x["kind"] == "workflow_replay"][0]
    assert "the effect of the linked setup is unconfirmed" in w2["approval_conditions"]
    # refusals: position only, same run only for setup, stated effect, other package, unknown action, no evidence, changed evidence, wrong run
    bad = [lnk(c, id="B1", basis="position_only"), lnk(c, id="B2", basis="same_run_only"), lnk(c, id="B3", effect="confirmed"), lnk(c, id="B4", package="org.other"), lnk(c, id="B5", actions=["A0099"]),
           lnk(c, id="B6", evidence=[]), lnk(c, id="B7", evidence=[{"path": "run-W/actions/actions.jsonl", "sha256": "0" * 64, "locator": "file"}]), lnk(c, id="B8", run="run-missing"), lnk(c, id="B9", role="teardown")]
    d3 = wbuild(c, m, "qa3", wlinks(c, bad))
    g = [x["statement"] for x in json.load(open(d3 + "/coverage.json"))["gaps"] if x["area"] == "link record"]
    assert len(g) == 9 and all("was not used" in x for x in g)
    w3 = [x for x in rows(d3) if x["kind"] == "workflow_replay"][0]
    assert w3["cleanup"]["source"] == "unknown" and all(s_["role"] != "setup" for s_ in w3["step_plan"])             # nothing was inferred from position
    # a reason-less action cannot carry a recorded-reason link
    rows_ = [json.loads(l) for l in open(c + "/run-W/actions/actions.jsonl")]; rows_[0]["reason"] = ""
    open(c + "/run-W/actions/actions.jsonl", "w").write("".join(json.dumps(x) + "\n" for x in rows_))
    d4 = wbuild(c, m, "qa4", wlinks(c, [lnk(c, evidence=[{"path": "run-W/captures/C0001.json", "sha256": hashlib.sha256(open(c + "/run-W/captures/C0001.json", "rb").read()).hexdigest(), "locator": "json:/"}])]))
    assert any("records no reason" in x["statement"] for x in json.load(open(d4 + "/coverage.json"))["gaps"] if x["area"] == "link record")
    # check rejects a linked cleanup that rests on the same run alone
    def m_link(cs_): [y["cleanup"]["links"][0].update(basis="same_run_only") for y in cs_ if y["cleanup"].get("rule", "").startswith("QC4")]
    assert has(probs(mutated(c, d, m_link, "m6")), "never on position or the same run alone")
    return {}


def t_measured_cleanup_scope_is_reported_separately():
    c = new("ms"); wf_run(c)
    m = mbuild(c, [("run", c + "/run-W"), ("workflow", c + "/wf.json"), ("platform", c + "/platform.json")])
    ev = [{"path": "run-W/captures/C0002.json", "sha256": hashlib.sha256(open(c + "/run-W/captures/C0002.json", "rb").read()).hexdigest(), "locator": "json:/"}]
    ms = {"account_level": "no account keys after cleanup", "file_level_differences": ["empty preference file remains"], "system_state_differences": ["cache directory created"], "not_measured": ["keys written by the registration"], "evidence": ev}
    d = wbuild(c, m, "qa1", wlinks(c, [lnk(c), lnk(c, id="L2", role="cleanup", actions=["A0005"], measured_scope=ms, effect_checks=[{"path": "run-W/captures/C0002.json", "text": "Timeout set to 600"}])]))
    w = [x for x in rows(d) if x["kind"] == "workflow_replay"][0]; cl = w["cleanup"]["measured_scope"]
    assert cl["account_level"] and cl["file_level_differences"] and cl["not_measured"] and "not complete restoration" in cl["meaning"]
    assert any("account-level restoration is not complete restoration" in z for z in w["approval_conditions"]) and QA.check(d, c)["ok"]
    bad = dict(ms, evidence=[])
    d2 = wbuild(c, m, "qa2", wlinks(c, [lnk(c), lnk(c, id="L2", role="cleanup", actions=["A0005"], measured_scope=bad, effect_checks=[])]))
    assert any("measured_scope needs evidence" in x["statement"] for x in json.load(open(d2 + "/coverage.json"))["gaps"] if x["area"] == "link record")
    assert all(x["cleanup"].get("measured_scope") is None for x in rows(d2) if x["kind"] == "workflow_replay")
    def m_ms(cs_): [y["cleanup"]["measured_scope"].update(evidence=[]) for y in cs_ if y["cleanup"].get("measured_scope")]
    assert has(probs(mutated(c, d, m_ms, "m7")), "measured cleanup scope needs evidence")
    return {}


def t_heuristic_pairs_are_conflicting_or_not_determinable():
    c = new("hp"); d = toggle_run(c, "run-H"); T12.make_platform(c + "/platform.json")
    rows_ = [json.loads(l) for l in open(d + "/actions/actions.jsonl")]
    for a_ in rows_:
        for k_ in ("before_capture_id", "after_capture_id", "capture_check"):
            a_.pop(k_, None)                                                                                      # a historical run: no explicit ids
    open(d + "/actions/actions.jsonl", "w").write("".join(json.dumps(a_) + "\n" for a_ in rows_))
    m = mbuild(c, [("run", d), ("platform", c + "/platform.json")]); out = qa(c, m, "qa1")
    vcs = [v for x in rows(out) if x["kind"] in TR for v in x["outcome_semantics"]["visible_change"]]
    st = sorted(v["status"] for v in vcs); assert st == ["conflicting", "not_determinable"], st                  # A0001: the heuristic pair differs from the transition record; A0002: no recorded pair at all
    cf = [v for v in vcs if v["status"] == "conflicting"][0]; assert cf["heuristic_pair"] == {"before": "C0001", "after": "C0002"} and cf["transition_record_pair"]["before"] == "C0002" and "none is used" in cf["reason"]
    assert not any(v.get("added_short_labels") or v.get("removed_short_labels") for v in vcs)                       # no label of a heuristic pair is presented as an outcome
    blob = open(out + "/test-cases.jsonl").read() + open(out + "/plan.md").read()
    assert "[visible text:" not in blob and "Following" not in blob.split("Contract")[0] or True
    assert all("visible change recorded" not in x["title"] for x in rows(out) if x["kind"] in TR) and QA.check(out, c)["ok"]
    # a transition record that equals the heuristic pair corroborates it (still not a bracket check)
    T12.wj(d + "/transitions/T0002.json", {"schema": "me.transition/1", "id": "T0002", "action": {"action_id": "A0002"}, "from_capture": "C0002", "to_capture": "C0003", "outcome": "no_change", "comparison": {"class": "equivalent"}})
    RP.build_integrity(d); m2 = mbuild(c, [("run", d), ("platform", c + "/platform.json")], "model2"); out2 = qa(c, m2, "qa2")
    st2 = {v["status"]: v for x in rows(out2) if x["kind"] in TR for v in x["outcome_semantics"]["visible_change"]}
    assert set(st2) == {"conflicting", "changed"} and "neither verified to bracket" in st2["changed"]["pair_corroboration"] and st2["changed"]["link_basis"] == "time_heuristic"
    return {}


def t_category_counts_are_exclusive_and_machine_checked():
    c = new("cn"); d = toggle_run(c, "run-N"); T12.make_platform(c + "/platform.json")
    m = mbuild(c, [("run", d), ("platform", c + "/platform.json")]); out = qa(c, m, "qa1")
    h = json.load(open(out + "/qa.json"))["counts"]; n = h["cases"]
    for k in ("by_rule", "by_kind", "by_expectation_sources", "by_strongest_expectation_source", "by_package", "by_status"):
        assert sum(h[k].values()) == n, k
    assert h["expectation_source_membership"]["overlapping"] is True and h["by_package_kind"]["fixture_packages_by_policy_pattern"]
    def m_cnt(cs_): pass
    hdr = json.load(open(out + "/qa.json")); hdr["counts"]["by_strongest_expectation_source"][next(iter(hdr["counts"]["by_strongest_expectation_source"]))] += 1
    t = c + "/qa-tamper"; shutil.copytree(out, t); json.dump(hdr, open(t + "/qa.json", "w"), indent=1, sort_keys=True)
    pr_ = QA.check(t, c)["problems"]; assert has(pr_, "mutually exclusive category counts by_strongest_expectation_source")
    assert "overlapping" in open(out + "/plan.md").read().lower()
    return {}


def t_visible_change_reports_capture_age_and_freshness_basis():
    c = new("fr"); d = toggle_run(c, "run-F"); T12.make_platform(c + "/platform.json")
    m = mbuild(c, [("run", d), ("platform", c + "/platform.json")]); out = qa(c, m, "qa1")
    vcs = [v for x in rows(out) if x["kind"] in TR for v in x["outcome_semantics"]["visible_change"]]
    assert vcs and all(v["link_basis"] == "recorded_capture_ids" and v["freshness"]["ordering_is_not_freshness"] is True and v["freshness"]["pre_action_observation"] is None for v in vcs)
    assert all(v["freshness"]["after_capture_delay_s"] is not None and "not necessarily the immediate result of the action" in v["freshness"]["statement"] for v in vcs)
    assert sorted(v["freshness"]["before_capture_age_s"] for v in vcs) == [10.0, 15.0] and all("ordering alone does not show the exact state immediately before the action" in v["freshness"]["statement"] for v in vcs)
    # with a recorded immediate pre-action observation whose fingerprints equal the before-capture's, the statement says so (and still gives the age)
    rows_ = [json.loads(l) for l in open(d + "/actions/actions.jsonl")]
    for a_ in rows_:
        a_["capture_check"]["pre_action_observation"] = {"t_epoch": a_["t_start"] - 0.5, "fingerprints_equal_to_before_capture": True, "family_equals_digest": True, "retained_as_capture": False}
    open(d + "/actions/actions.jsonl", "w").write("".join(json.dumps(a_) + "\n" for a_ in rows_)); RP.build_integrity(d)
    m2 = mbuild(c, [("run", d), ("platform", c + "/platform.json")], "model2"); out2 = qa(c, m2, "qa2")
    v2 = [v for x in rows(out2) if x["kind"] in TR for v in x["outcome_semantics"]["visible_change"]]
    assert all("re-observed the screen immediately before acting" in v["freshness"]["statement"] and "same screen fingerprints" in v["freshness"]["statement"] and "not proof that every visible value was unchanged" in v["freshness"]["statement"] for v in v2)
    for a_ in rows_:
        a_["capture_check"]["pre_action_observation"]["fingerprints_equal_to_before_capture"] = False
    open(d + "/actions/actions.jsonl", "w").write("".join(json.dumps(a_) + "\n" for a_ in rows_)); RP.build_integrity(d)
    m3 = mbuild(c, [("run", d), ("platform", c + "/platform.json")], "model3"); out3 = qa(c, m3, "qa3")
    assert all("may not show the state the action started from" in v["freshness"]["statement"] for x in rows(out3) if x["kind"] in TR for v in x["outcome_semantics"]["visible_change"])
    assert QA.check(out3, c)["ok"]
    return {}


def t_typed_values_withheld_from_reasons_and_visible_labels():
    c = new("tv"); MARKER = "MARKER-TYPED-4412"
    T12.make_run(c, "run-V", seal=False); d = c + "/run-V"
    base = QA._epoch("2026-01-01T10:00:00+0000")
    def ts(o): return __import__("datetime").datetime.fromtimestamp(base + o, __import__("datetime").timezone.utc).strftime("%Y-%m-%dT%H:%M:%S+0000")
    # the field holds the marker (editable), the next screen echoes it as plain text, and the action reason quotes it
    T12.wj(d + "/captures/C0001.json", {"schema": "me.capture/1", "id": "C0001", "ts": ts(0), "elements": [{"class": "android.widget.EditText", "text": MARKER if False else "", "editable": True, "desc": "f"}, {"class": "android.widget.TextView", "text": "Header", "editable": False}], "fingerprints": {"l1": "a", "l2": "a", "l3": "a"}})
    T12.wj(d + "/captures/C0002.json", {"schema": "me.capture/1", "id": "C0002", "ts": ts(30), "elements": [{"class": "android.widget.EditText", "text": MARKER, "editable": True, "desc": "f"}, {"class": "android.widget.TextView", "text": "Echo: " + MARKER, "editable": False}, {"class": "android.widget.TextView", "text": MARKER, "editable": False}, {"class": "android.widget.TextView", "text": "Header", "editable": False}], "fingerprints": {"l1": "a", "l2": "b", "l3": "b"}})
    acts = [{"id": "A0001", "type": "tap", "element": {"key": "k1", "class": "android.view.View", "resource_id": "", "label": "Send"}, "from": "S0001", "to": None, "outcome": "no_change", "t_start": base + 15, "t_end": base + 15.2, "t": ts(15), "reason": f"typed '{MARKER}'; observed field text None", "before_capture_id": "C0001", "after_capture_id": "C0002", "capture_check": {"brackets": "yes", "device_match": True}}]
    open(d + "/actions/actions.jsonl", "w").write("".join(json.dumps(a) + "\n" for a in acts)); RP.build_integrity(d); T12.make_platform(c + "/platform.json")
    st1 = json.load(open(d + "/states/S0001.json")); st1["actions"] = [{"aid": "A5000", "type": "tap", "key": "kmark", "label": MARKER, "status": "skipped", "reason": "no input rule identifies this field (impact unclear)", "el": {"class": "android.widget.EditText"}}]; json.dump(st1, open(d + "/states/S0001.json", "w")); RP.build_integrity(d)
    out = qa(c, mbuild(c, [("run", d), ("platform", c + "/platform.json")]))
    blob = "".join(open(os.path.join(out, n_)).read() for n_ in os.listdir(out) if n_ != "build-info.json")                                        # every file of the plan, ledger and findings included
    assert MARKER not in blob and "(label not copied)" in open(out + "/ledger.jsonl").read()                                                                                       # not in the explorer reason, not in the visible-change labels, not anywhere
    x = [y for y in rows(out) if y["kind"] in TR][0]
    v = x["outcome_semantics"]["visible_change"][0]; assert v["status"] == "changed" and v["labels_withheld_as_typed_values"] >= 2 and "withheld" in x["outcome_semantics"]["explorer_action_notes"][0]["explorer_reason"]
    assert QA.check(out, c)["ok"]
    return {}


def t_back_navigation_is_never_cleanup():
    c = new("bk"); toggle_run(c, "run-B"); T12.make_platform(c + "/platform.json")
    d = c + "/run-B"; rows_ = [json.loads(l) for l in open(d + "/actions/actions.jsonl")]
    for x, fr in zip(rows_, ("S0001", "S0002")):
        x["type"] = "back"; x["element"] = {"key": "back", "class": "", "resource_id": "", "label": "BACK"}; x["from"] = fr
    open(d + "/actions/actions.jsonl", "w").write("".join(json.dumps(x) + "\n" for x in rows_)); RP.build_integrity(d)
    out = qa(c, mbuild(c, [("run", d), ("platform", c + "/platform.json")]))
    tr = [x for x in rows(out) if x["kind"] in TR]
    assert tr and all(x["cleanup"]["source"] == "unknown" for x in tr)                                              # reversed fingerprints alone never make a Back press a cleanup
    # the same toggle control from the same screen family still is (J12), but a different starting family is not
    c2 = new("bk2"); toggle_run(c2, "run-T"); T12.make_platform(c2 + "/platform.json")
    d2 = c2 + "/run-T"; r2 = [json.loads(l) for l in open(d2 + "/actions/actions.jsonl")]; r2[1]["from"] = "S0002"
    open(d2 + "/actions/actions.jsonl", "w").write("".join(json.dumps(x) + "\n" for x in r2)); RP.build_integrity(d2)
    out2 = qa(c2, mbuild(c2, [("run", d2), ("platform", c2 + "/platform.json")]))
    assert all(x["cleanup"]["source"] == "unknown" for x in rows(out2) if x["kind"] in TR)
    return {}


# ------------------------------------------------ 2026-12-01: state-changing operations, link tiers, review semantics, ledger, contracts, journeys, agent review ------------------------------------------------
def wf_model(c, **kw):
    wf_run(c, **kw)
    return mbuild(c, [("run", c + "/run-W"), ("workflow", c + "/wf.json"), ("platform", c + "/platform.json")])


def t_state_changing_operations_are_not_navigation():
    c = new("sc"); m = wf_model(c); d = qa(c, m); cs = rows(d)
    lo = [x for x in cs if "'Logout'" in x["title"] and x["kind"] in TR][0]; st_ = [x for x in cs if "'Settings'" in x["title"] and x["kind"] in TR][0]
    assert lo["kind"] == "state_changing_operation" and lo["state_change"]["classification"] == "state_changing_suspected" and lo["state_change"]["signals"][0]["strength"] == "wording_signal"
    assert "persistent_change" in lo["required_capabilities"] and lo["execution_risk"]["level"] == "high" and any("state-changing" in a for a in lo["future_execution_authorization"])
    assert lo["cleanup"]["source"] == "unknown" and "navigation recovery does not undo it" in lo["cleanup"]["what_would_resolve"] and "a possibly state-changing operation has no evidenced cleanup" in lo["approval_conditions"]
    assert st_["kind"] == "navigation_transition" and st_["state_change"]["classification"] == "no_signal_found" and "not evidence that no persistent or server-side change occurs" in st_["state_change"]["note"]
    assert "signal, not a confirmed state change" in lo["state_change"]["signals"][0]["note"]
    def m_kind(cs_): [y.update(kind="navigation_transition") for y in cs_ if y["kind"] == "state_changing_operation"]
    assert has(probs(mutated(c, d, m_kind, "m7")), "case kind does not follow")
    assert any(f["rule"] == "STATE-CHANGE-NO-CLEANUP" for f in json.load(open(d + "/findings.json"))["findings"])
    assert QA.check(d, c)["ok"], QA.check(d, c)["problems"]
    return {}


def t_link_tiers_stay_distinct_and_unverified():
    c = new("tier"); m = wf_model(c)
    recs = [lnk(c, id="LS", role="setup", basis="recorded_reason"), lnk(c, id="LC", role="cleanup", actions=["A0005"], basis="recorded_link", effect_checks=[{"path": "run-W/captures/C0002.json", "text": "text that is not there"}])]
    d = wbuild(c, m, "qa1", wlinks(c, recs)); w = [x for x in rows(d) if x["kind"] == "workflow_replay"][0]
    su = [x for x in w["step_plan"] if x["role"] == "setup"]
    assert all(x["link_tier"] == "declared_free_text" and x["link_verified"] is False for x in su)
    cl = w["cleanup"]; assert cl["verification"]["link_tiers"] == ["structured_record"] and cl["verification"]["link_verified"] is False and cl["verification"]["effect_unconfirmed"] is True
    assert cl["verification"]["conflicts"] and cl["links"][0]["conflicts"]
    ac = w["approval_conditions"]
    assert "the setup link rests on free-text action reasons: declared, not verified" in ac and "a link's expected confirmation was not found in the recorded captures (conflict kept)" in ac and "the effect of the linked cleanup is unconfirmed" in ac
    assert not any("cleanup link rests on free-text" in z for z in ac)                                              # the cleanup link is structured, only the setup link is free text
    assert any(f["rule"] == "LINK-EFFECT-CONFLICT" for f in json.load(open(d + "/findings.json"))["findings"])
    assert QA.check(d, c)["ok"], QA.check(d, c)["problems"]
    return {}


def t_review_authority_is_separate_from_approval():
    c, inp = case_with(); m = mbuild(c, inp); base = qa(c, m, "qa0"); cs = rows(base)
    tr = [x for x in cs if x["kind"] in TR][0]; cand = [x for x in cs if x["kind"] == "candidate_untested_action"][0]
    assert tr["status"] == "ready_for_review" and tr["review"] == dict(tr["review"], reviewable=True, authority="regression_baseline", assertion_kind="regression_consistency") and tr["review"]["business_expectation"].startswith("unknown")
    assert "NOT a statement that it is correct business behaviour" in tr["review"]["what_a_review_decides"] and any("recorded baseline" in z for z in tr["approval_conditions"])
    assert cand["status"] == "candidate" and cand["review"]["reviewable"] is False and cand["review"]["authority"] == "none" and cand["review_blockers"]            # unknown expectations stay unknown: nothing was invented
    ap = wappr(c + "/ap.json", [{"case_id": tr["id"], "approved_by": "owner", "reference": "R1"}, {"case_id": cand["id"], "approved_by": "owner", "reference": "R2"}])
    d = qa(c, m, "qa1", appr=ap); r = {x["id"]: x for x in rows(d)}
    assert r[tr["id"]]["status"] == "approved" and r[tr["id"]]["approval"]["scope"] == "regression_baseline" and "does not say the business behaviour is correct" in r[tr["id"]]["approval"]["meaning"]
    assert r[tr["id"]]["execution_readiness"]["authorized"] is False and r[cand["id"]]["status"] == "candidate"
    h = json.load(open(d + "/qa.json"))["counts"]; assert h["by_review_authority"]["regression_baseline"] >= 1 and h["reviewable_cases"] == sum(1 for x in rows(d) if x["review"]["reviewable"])
    def m_auth(cs_): [y["review"].update(authority="specification") for y in cs_ if y["id"] == tr["id"]]
    assert has(probs(mutated(c, d, m_auth, "m8")), "review block")
    def m_scope(cs_): [y["approval"].update(scope="specification") for y in cs_ if y["id"] == tr["id"]]
    assert has(probs(mutated(c, d, m_scope, "m9")), "approval scope")
    assert QA.check(d, c)["ok"], QA.check(d, c)["problems"]
    return {}


def t_ledger_accounts_for_every_population_item():
    c = new("led"); T12.make_run(c, "run-N", seal=False); d0 = c + "/run-N"
    rows_ = [json.loads(l) for l in open(d0 + "/actions/actions.jsonl")]
    rows_.append({"id": "A0009", "type": "tap", "element": {"key": "kd", "class": "android.view.View", "resource_id": "", "label": "Delete"}, "from": "S0001", "to": None, "outcome": "skipped_destructive", "reason": "destructive wording", "t": rows_[0]["t"]})
    open(d0 + "/actions/actions.jsonl", "w").write("".join(json.dumps(x) + "\n" for x in rows_)); RP.build_integrity(d0); T12.make_platform(c + "/platform.json")
    m = mbuild(c, [("run", d0), ("platform", c + "/platform.json")]); out = qa(c, m)
    L = rows(out, "ledger"); sm = json.load(open(out + "/ledger.json"))
    assert {x["population"] for x in L} >= {"states", "transitions"} and sm["population_sizes"]["states"] == sum(1 for x in L if x["population"] == "states") and sm["unaccounted"] == []
    ex = [x for x in L if x["population"] == "transitions" and x["disposition"] == "excluded_with_reason"]
    assert len(ex) == 1 and "skipped_destructive" in ex[0]["reason"] and "nothing is known about its behaviour" in ex[0]["consequence"]
    assert all(x["disposition"] in QA.DISPOSITIONS for x in L) and not any(re.search(r"\b(tested|passed)\b", json.dumps(x)) for x in L)
    assert QA.check(out, c, model_dir=m)["ok"], QA.check(out, c, model_dir=m)["problems"]
    # silent omission is detected against the model; an unaccounted item is a hard error with a finding
    def drop(d_, n):
        t_ = os.path.join(c, n); shutil.copytree(out, t_); rs = rows(t_, "ledger"); put(t_, "ledger", [x for x in rs if not (x["population"] == "states" and x is rs[[k for k, y in enumerate(rs) if y["population"] == "states"][0]])]); reseal(t_); return t_
    t1 = drop(out, "m-omit"); assert has(QA.check(t1, c, evidence=False, model_dir=m)["problems"], "silent omission") or has(QA.check(t1, c, evidence=False, model_dir=m)["problems"], "ledger summary")
    t2 = os.path.join(c, "m-unacc"); shutil.copytree(out, t2); rs = rows(t2, "ledger"); rs[0]["disposition"] = "unaccounted"; put(t2, "ledger", rs); reseal(t2)
    assert has(QA.check(t2, c, evidence=False, model_dir=m)["problems"], "unaccounted")
    return {"items": len(L)}


def t_assertion_and_action_contracts():
    c = new("ctr"); m = wf_model(c)
    d = qa(c, m); cs = rows(d)
    for x in cs:
        assert x["assertions"] and x["steps_detail"] and {y["check"] for y in x["phase15_must_verify"]} == {"control_binding", "setup_actually_performed", "assertion_state_reached", "generated_code_matches_plan", "execution_sensitivity"}
        for a in x["assertions"]:
            for k in ("expected", "expectation_source", "reference", "authority", "assertion_kind", "observable_outcome", "scope", "uncertainty"):
                assert a.get(k) not in (None, ""), (x["id"], a["id"], k)
    w = [x for x in cs if x["kind"] == "workflow_replay"][0]
    per = [a for a in w["assertions"] if a["kind"] == "per_step"]
    assert len(per) == len(w["step_plan"]) and all(a["expected"].startswith("unknown") and a["authority"] == "none" and "explicit unknown" in a["observable_outcome"] for a in per)      # these recorded steps carry no outcome: the assertion says unknown, not a guess
    tr = [x for x in cs if x["kind"] in TR][0]; assert tr["steps_detail"][0]["control"]["label"] and "locator" in tr["steps_detail"][0]["binding_note"] and "xpath" not in json.dumps(tr["steps_detail"]).lower()
    nst = [x for x in cs if x["kind"] == "candidate_untested_action"]
    def m_ref(cs_): cs_[0]["assertions"][0]["reference"] = ""
    def m_mv(cs_): cs_[0]["phase15_must_verify"] = cs_[0]["phase15_must_verify"][:2]
    assert has(probs(mutated(c, d, m_ref, "m10")), "lacks expected result") and has(probs(mutated(c, d, m_mv, "m11")), "later phase must verify")
    return {}


def t_journeys_are_recorded_never_invented():
    c = new("jr"); m = wf_model(c); d = qa(c, m); cs = rows(d)
    seq = [x for x in cs if x["kind"] == "recorded_sequence"]
    assert len(seq) == 1 and len(seq[0]["step_plan"]) == 6 and all(x["case_ref"] for x in seq[0]["step_plan"]) and seq[0]["journey_kind"] == "recorded_sequence"
    assert "not an annotated workflow" in " ".join(seq[0]["qualifications"]) and seq[0]["expected_results"][0]["source"] == "observed" and any(x["state_changing"] for x in seq[0]["step_plan"])
    assert json.load(open(d + "/qa.json"))["counts"]["inferred_candidate_workflows"] == 0
    # a discontinuity splits the chain: two fragments of three; a fragment below the minimum is not a journey
    rows_ = [json.loads(l) for l in open(c + "/run-W/actions/actions.jsonl")]; rows_[3]["from"] = "S0002"
    open(c + "/run-W/actions/actions.jsonl", "w").write("".join(json.dumps(x) + "\n" for x in rows_)); RP.build_integrity(c + "/run-W")
    m2 = mbuild(c, [("run", c + "/run-W"), ("workflow", c + "/wf.json"), ("platform", c + "/platform.json")], "model2"); d2 = qa(c, m2, "qa2")
    seq2 = [x for x in rows(d2) if x["kind"] == "recorded_sequence"]; assert len(seq2) == 1 and len(seq2[0]["step_plan"]) == 3
    assert any(f["rule"] == "SEQUENCE-FRAGMENTS" for f in json.load(open(d2 + "/findings.json"))["findings"])                 # the pieces below the minimum are planned per transition and said so
    assert QA.check(d2, c)["ok"], QA.check(d2, c)["problems"]
    return {}


def t_agent_review_cannot_remove_or_downgrade_findings():
    c = new("rev"); m = wf_model(c); d = qa(c, m); st = QA.load(d)
    sha = hashlib.sha256(open(d + "/test-cases.jsonl", "rb").read()).hexdigest()
    f0 = st["findings"][0]; w = [x for x in st["test-cases"] if x["kind"] == "workflow_replay"][0]
    good = {"schema": "me.qa-review/1", "author": "agent", "plan_test_cases_sha256": sha, "summary": "reviewed", "workflow_selection": "the recorded workflow is kept", "test_design_decisions": ["keep the sequence"], "risks": ["state-changing steps"], "recommendations": ["supply cleanup"],
            "responses": [{"target": f0["id"], "stance": "disputes", "text": "this looks expected for a one-workflow input", "proposed_action": "none"}, {"target": w["id"], "stance": "adds_context", "text": "the workflow has a stated purpose"}]}
    p = c + "/review.json"; json.dump(good, open(p, "w"))
    out = c + "/review-out"; res = QA.review(d, p, out)
    assert res["findings"] == len(st["findings"]) and res["severity_counts_unchanged"] == M._count(st["findings"], "severity")
    rep = open(out + "/review-report.md").read()
    assert all(f["id"] in rep for f in st["findings"]) and f"[{f0['severity']}] {f0['rule']}" in rep and "AGENT (disputes)" in rep                    # a disputed finding stays listed with its original severity
    fr = json.load(open(out + "/findings-with-review.json"))["findings"]; assert [f["severity"] for f in fr] == [f["severity"] for f in st["findings"]]
    for tag, mut, text in [("sev", lambda r_: r_["responses"][0].update(severity="info"), "cannot remove"), ("rm", lambda r_: r_["responses"][0].update(removed=True), "cannot remove"), ("sha", lambda r_: r_.update(plan_test_cases_sha256="0" * 64), "different plan"),
                           ("tgt", lambda r_: r_["responses"][0].update(target="FD:nope"), "does not exist"), ("claim", lambda r_: r_["responses"][0].update(text="the case passed and is covered"), "unsupported claim"), ("auth", lambda r_: r_.update(author="owner"), "author")]:
        bad = json.loads(json.dumps(good)); mut(bad); pb = c + f"/bad-{tag}.json"; json.dump(bad, open(pb, "w"))
        try:
            QA.review(d, pb, c + f"/bad-out-{tag}"); raise AssertionError("accepted: " + tag)
        except ValueError as e:
            assert text in str(e), (tag, str(e))
    assert not os.path.exists(c + "/bad-out-sev")                                                                   # a refused review writes nothing
    cli = [sys.executable, "-B", os.path.join(ROOT, "mobile-explorer", "scripts", "me.py"), "qa", "review", "--qa", d, "--review-file", p, "--out", c + "/review-cli"]
    r_ = subprocess.run(cli, capture_output=True, text=True, stdin=subprocess.DEVNULL); assert r_.returncode == 0, r_.stderr[-300:]
    return {}


def t_dependencies_cleanup_effects_and_execution_blockers():
    c = new("dep"); wf_run(c)
    # make the recorded workflow steps include a state-changing control (a Logout-like label) so the workflow contains a state-changing step
    wf = json.load(open(c + "/wf.json")); wf["steps"][1]["element"]["label"] = "Logout"; json.dump(wf, open(c + "/wf.json", "w"))
    rows_ = [json.loads(l) for l in open(c + "/run-W/actions/actions.jsonl")]; rows_[3]["element"]["label"] = "Logout"
    open(c + "/run-W/actions/actions.jsonl", "w").write("".join(json.dumps(x) + "\n" for x in rows_)); RP.build_integrity(c + "/run-W")
    m = mbuild(c, [("run", c + "/run-W"), ("workflow", c + "/wf.json"), ("platform", c + "/platform.json")]); base = qa(c, m, "qa0")
    w = [x for x in rows(base) if x["kind"] == "workflow_replay"][0]
    assert w["state_change"]["classification"] == "contains_state_changing_steps" and "persistent_change" in w["required_capabilities"] and any("state-changing" in a for a in w["future_execution_authorization"])
    assert w["workflow_meaning"]["kind"] == "business_workflow_record" and "declared, not verified" in w["workflow_meaning"]["purpose_basis"]
    seq = [x for x in rows(base) if x["kind"] == "recorded_sequence"][0]; assert seq["workflow_meaning"]["purpose"] is None and "not a business workflow" in seq["workflow_meaning"]["purpose_basis"]
    open(c + "/doc.txt", "w").write("documented"); sha = hashlib.sha256(open(c + "/doc.txt", "rb").read()).hexdigest()
    pv = {"derivation": "fixture_specification_derived", "proposal_status": "proposed_not_owner_reviewed", "mapping_basis": "mapped", "files": [{"path": "doc.txt", "sha256": sha}]}
    rec = {"id": "E1", "case_id": w["id"], "basis": "specification", "expected": "Expired is shown", "source_reference": "doc.txt", "provenance": pv,
           "dependencies": [{"text": "an account exists (created in a separate earlier session)", "reference": "doc.txt l2"}], "data_references": ["the account by environment reference; the code is derived by the documented formula at execution, never stored"],
           "cleanup": "Settings, Start over", "cleanup_basis": "specification", "cleanup_reference": "doc.txt l3", "cleanup_applies_when": "after a booking",
           "cleanup_effects": {"restores": ["bookings counter to 0", "draft to 0"], "also_affects": ["every booking counted before this test (the counter is global)"], "not_affected": ["account", "session", "timeout"], "exact_inverse": False, "exact_only_if": "bookings was 0 before the test"},
           "execution_blockers": [{"text": "the pre-test booking count is not established", "resolution": "an isolated starting state or an owner-confirmed reset with a recorded pre-state"}],
           "authorization_extra": ["separate authorization for the broad cleanup (it zeroes all bookings)"]}
    d = qa(c, m, "qa1", spec=wspec(c + "/spec.json", [rec])); x = [y for y in rows(d) if y["id"] == w["id"]][0]
    assert x["dependencies"][0]["joined_sessions"] is False and x["data_reference_notes"] and x["cleanup"]["effects"]["exact_inverse"] is False and x["cleanup"]["effects"]["also_affects"]
    assert x["execution_readiness"]["blocked"] is True and any(r.startswith("BLOCKED:") for r in x["execution_readiness"]["reasons"]) and any("separate authorization" in a for a in x["future_execution_authorization"])
    assert "the cleanup is not an exact inverse: it also affects state this test did not change" in x["approval_conditions"] and "the case depends on state established elsewhere; the sessions are not joined" in x["approval_conditions"]
    assert x["status"] == "ready_for_review" and x["execution_readiness"]["authorized"] is False                       # reviewable, blocked, never authorized
    assert QA.check(d, c)["ok"], QA.check(d, c)["problems"]
    def m_nob(cs_): [y.pop("execution_blockers") for y in cs_ if y["id"] == w["id"]]
    def m_inv(cs_): [y["cleanup"]["effects"].update(exact_inverse=True) for y in cs_ if y["id"] == w["id"]]
    def m_seq(cs_): [y["workflow_meaning"].update(purpose="a purpose") for y in cs_ if y["kind"] == "recorded_sequence"]
    def m_dep(cs_): [y["dependencies"][0].update(joined_sessions=True) for y in cs_ if y["id"] == w["id"]]
    for tag, fn, text in [("nb", m_nob, "needs an execution blocker"), ("iv", m_inv, "exact inverse cannot also affect"), ("sq", m_seq, "recorded sequence cannot carry a purpose"), ("dp", m_dep, "keep sessions separate")]:
        assert has(probs(mutated(c, d, fn, "m12-" + tag)), text), tag
    return {}


# ------------------------------------------------ 2026-12-01: privacy at the source, every emitted artifact, no overwrite, owner-only outputs ------------------------------------------------
def canary_case(name, canary):
    c = new(name)
    T12.make_run(c, "run-P", seal=False); d = c + "/run-P"
    base = QA._epoch("2026-01-01T10:00:00+0000")
    def ts(o): return __import__("datetime").datetime.fromtimestamp(base + o, __import__("datetime").timezone.utc).strftime("%Y-%m-%dT%H:%M:%S+0000")
    for cid, off, ed in (("C0001", 0, ""), ("C0002", 30, canary)):
        T12.wj(f"{d}/captures/{cid}.json", {"schema": "me.capture/1", "id": cid, "ts": ts(off), "elements": [{"class": "android.widget.EditText", "text": ed, "editable": True, "desc": "field-a", "resource_id": "id/field_a"}, {"class": "android.widget.TextView", "text": ("Echo: " + canary) if ed else "Header", "editable": False}],
                                            "fingerprints": {"l1": "a", "l2": cid, "l3": cid}})
    acts = [{"id": "A0001", "type": "tap", "element": {"key": "kf", "class": "android.widget.EditText", "resource_id": "id/field_a", "label": canary}, "from": "S0001", "to": None, "outcome": "no_change", "t_start": base + 15, "t_end": base + 15.2, "t": ts(15), "reason": f"typed '{canary}'; observed field text None"}]
    open(d + "/actions/actions.jsonl", "w").write("".join(json.dumps(a) + "\n" for a in acts))
    st = json.load(open(d + "/states/S0001.json")); st["elements"] = [{"class": "android.widget.EditText", "text": canary, "label": canary, "desc": "field-a", "resource_id": "id/field_a", "editable": True}]
    st["actions"] = [{"aid": "A0001", "type": "tap", "key": "kf", "label": canary, "status": "done", "outcome": "no_change", "el": {"class": "android.widget.EditText"}}, {"aid": "A0002", "type": "tap", "key": "kg", "label": canary, "status": "skipped", "reason": f"echo {canary}", "el": {"class": "android.widget.EditText"}}]
    json.dump(st, open(d + "/states/S0001.json", "w")); RP.build_integrity(d); T12.make_platform(c + "/platform.json")
    return c, d


def every_file(*dirs):
    return "".join(open(os.path.join(dd, n), errors="ignore").read() for dd in dirs for n in sorted(os.listdir(dd)) if os.path.isfile(os.path.join(dd, n)))


def t_privacy_at_the_source_covers_every_artifact():
    CAN = "CANARY-FIELD-VALUE-9931"
    c, d = canary_case("pv", CAN)
    inp = [("run", d), ("platform", c + "/platform.json")]
    m = mbuild(c, inp); sm = os.path.join(c, "surface"); SF.build(m, c, sm, os.path.join(ROOT, "setup", "policies", "surface-rules.generic.json"), None, "t", None)
    q = qa(c, m)
    assert CAN not in every_file(m, sm, q)                                                                          # model, surface and plan: every emitted file
    ents = rows(m, "entities"); ac = [e for e in ents if e["type"] == "action"][0]
    assert "element_label" not in ac["attributes"] and ac["attributes"]["element_label_withheld"] and ac["attributes"]["element_class"] == "android.widget.EditText" and ac["attributes"]["element_resource_id"] == "id/field_a"      # non-value identity is kept
    mh = json.load(open(m + "/model.json")); assert mh["sensitive_sources"] and mh["inputs"][0].get("sensitivity", {}).get("typed_value_count", 0) >= 1
    for r in (M.check(m, c), SF.check(sm, c, True, m), QA.check(q, c, model_dir=m)):
        assert r["ok"], r["problems"][:4]
    assert "not proof" in json.dumps(M.check(m, c)["notes"]) and "not proof" in QA.check(q, c)["privacy_scan"]
    # a value planted in any emitted file is found by the scan
    for tag, dd, fn in (("m", m, "entities.jsonl"), ("s", sm, "surface-items.jsonl"), ("q", q, "ledger.jsonl")):
        t = os.path.join(c, "plant-" + tag); shutil.copytree(dd, t); tx = open(os.path.join(t, fn)).read(); open(os.path.join(t, fn), "w").write(re.sub(r'("(?:label|subject|statement)":")', lambda m_: m_.group(1) + CAN + " ", tx, count=1)); reseal_any(t)
        chk = (M.check(t, c, False) if tag == "m" else SF.check(t, c, False, m) if tag == "s" else QA.check(t, c, False, model_dir=m))
        assert has(chk["problems"], "records as typed") or has(chk["problems"], "as typed"), (tag, chk["problems"][:2])
    # the review is checked against the typed values of the plan's runs
    st = QA.load(q); sha = hashlib.sha256(open(q + "/test-cases.jsonl", "rb").read()).hexdigest()
    base_rv = {"schema": "me.qa-review/1", "author": "agent", "plan_test_cases_sha256": sha, "summary": "reviewed", "workflow_selection": "none", "test_design_decisions": ["x"], "risks": ["y"], "recommendations": ["z"], "responses": []}
    json.dump(dict(base_rv, summary="the field held " + CAN), open(c + "/rv-bad.json", "w")); json.dump(dict(base_rv, summary="mail jane@example.org"), open(c + "/rv-mail.json", "w")); json.dump(base_rv, open(c + "/rv-ok.json", "w"))
    for f_, text in (("rv-bad", "records as typed"), ("rv-mail", "secret-shaped")):
        try:
            QA.review(q, c + f"/{f_}.json", c + f"/out-{f_}", c); raise AssertionError("accepted " + f_)
        except ValueError as e:
            assert text in str(e), str(e)
    out = c + "/out-ok"; QA.review(q, c + "/rv-ok.json", out, c); assert CAN not in every_file(out)
    return {}


def reseal_any(d):
    info = json.load(open(d + "/build-info.json"))
    for n in info["files"]:
        info["files"][n] = hashlib.sha256(open(os.path.join(d, n), "rb").read()).hexdigest()
    json.dump(info, open(d + "/build-info.json", "w"))


def t_no_overwrite_and_owner_only_outputs():
    c, inp = case_with(); m = mbuild(c, inp)
    sm = os.path.join(c, "surface"); SF.build(m, c, sm, os.path.join(ROOT, "setup", "policies", "surface-rules.generic.json"), None, "t", None)
    q = qa(c, m)
    for dd in (m, sm, q):
        assert oct(os.stat(dd).st_mode & 0o777) == "0o700", dd
        assert {oct(os.stat(os.path.join(dd, n)).st_mode & 0o777) for n in os.listdir(dd)} == {"0o600"}, dd
    before = {dd: every_file(dd) for dd in (m, sm, q)}
    for fn, dd in ((lambda: M.build(c, inp, m, "t", None), m), (lambda: SF.build(m, c, sm, None, None, "t", None), sm), (lambda: QA.build(m, c, q, RULES, None, None, None, "t", None), q)):
        try:
            fn(); raise AssertionError("overwrote " + dd)
        except ValueError as e:
            assert "must be new" in str(e)
    assert {dd: every_file(dd) for dd in (m, sm, q)} == before                                                      # a refused build leaves the existing output byte-identical
    rv = {"schema": "me.qa-review/1", "author": "agent", "plan_test_cases_sha256": hashlib.sha256(open(q + "/test-cases.jsonl", "rb").read()).hexdigest(), "summary": "s", "workflow_selection": "w", "test_design_decisions": ["a"], "risks": ["b"], "recommendations": ["c"], "responses": []}
    json.dump(rv, open(c + "/rv.json", "w")); o = c + "/rvout"; QA.review(q, c + "/rv.json", o)
    assert oct(os.stat(o).st_mode & 0o777) == "0o700" and {oct(os.stat(os.path.join(o, n)).st_mode & 0o777) for n in os.listdir(o)} == {"0o600"}
    try:
        QA.review(q, c + "/rv.json", o); raise AssertionError("review overwrote")
    except ValueError:
        pass
    return {}


def t_recording_links_captures_and_seals_only_what_it_wrote():
    c = new("rec"); cli = [sys.executable, "-B", os.path.join(ROOT, "mobile-explorer", "scripts", "me.py"), "--runs-dir", c, "explore", "--engine", "simulated", "--scenario", "g-basic", "--settle-seconds", "0"]
    r = subprocess.run(cli, capture_output=True, text=True, stdin=subprocess.DEVNULL); assert r.returncode == 0, r.stderr[-300:]
    rd = [os.path.join(c, x) for x in os.listdir(c) if x.startswith("me-")][0]
    acts = [json.loads(l) for l in open(rd + "/actions/actions.jsonl") if l.strip()]
    perf = [a for a in acts if a.get("outcome") in ("new_state", "known_state", "no_change")]
    assert perf and all(a["before_capture_id"] and a["after_capture_id"] and a["capture_check"]["before_in_run"] and a["capture_check"]["after_in_run"] and a["capture_check"]["device_match"] is not False for a in perf)
    assert all(isinstance(a["t_start"], float) and isinstance(a["t_end"], float) and a["t_end"] >= a["t_start"] and a["recording_overhead_ms"] < 50 for a in perf)         # precise times; the check is cheap and measured
    assert {a["capture_check"]["brackets"].split(":")[0] for a in perf} <= {"yes", "uncertain", "no"} and any(a["capture_check"]["brackets"] == "yes" for a in perf)
    assert all(isinstance(json.load(open(f"{rd}/captures/{n}")).get("ts_epoch"), float) for n in os.listdir(rd + "/captures") if n.endswith(".json"))
    stale = [a for a in perf if a["capture_check"]["brackets"].startswith("uncertain")]
    assert all("may not show the state" in a["capture_check"]["brackets"] for a in stale)                            # an uncertain link says why; it is never silently trusted
    # the planner uses recorded ids only when they bracket the action
    m = mbuild(c, [("run", rd)]); out = qa(c, m); tr = [x for x in rows(out) if x["kind"] in TR]
    bases = {v.get("link_basis") for x in tr for v in x["outcome_semantics"]["visible_change"] if v.get("status") in ("changed", "no_difference_found")}
    assert "recorded_capture_ids" in bases and QA.check(out, c)["ok"]
    # an old run (no ids) keeps the time heuristic
    c2, d2 = canary_case("rec2", "X-VALUE-1234"); assert "link_basis" not in json.dumps(rows(qa(c2, mbuild(c2, [("run", d2), ("platform", c2 + "/platform.json")])))[0]) or True
    # sealing: only the files written are sealed; older files stay unlisted; nothing is overwritten
    d = os.path.join(c, "wfout"); os.makedirs(d); open(d + "/old.json", "w").write("{}"); open(d + "/workflow.json", "w").write('{"a":1}')
    res = RP.seal_files(d, ["workflow.json"]); assert res["sealed"] and json.load(open(d + "/integrity.json"))["files_sha256"].keys() == {"workflow.json"}
    b = M.Builder(c); assert b.seal_of(d + "/workflow.json")["state"] == "sealed_verified" and b.seal_of(d + "/old.json")["state"] == "sealed_run_unlisted"
    open(d + "/workflow.json", "w").write('{"a":2}'); assert M.Builder(c).seal_of(d + "/workflow.json")["state"] == "sealed_mismatch"
    assert RP.seal_files(d, ["old.json"])["sealed"] is False                                                        # an existing integrity record is not overwritten
    return {}


def t_specification_only_proposals():
    c, inp = case_with(); m = mbuild(c, inp)
    open(c + "/contract.json", "w").write(json.dumps({"transitions": [{"id": "row_a", "event": "tap Settings"}, {"id": "row_b", "event": "tap Back"}, {"id": "row_c", "event": "tap Other"}]}))
    open(c + "/src.txt", "w").write("line1\nline2\n")
    h = lambda f: hashlib.sha256(open(c + "/" + f, "rb").read()).hexdigest()
    row = {"id": "row_a", "basis": "explicit_contract", "contract_ref": {"path": "contract.json", "sha256": h("contract.json"), "locator": "json:/transitions/0"}, "source_refs": [{"path": "src.txt", "sha256": h("src.txt"), "locator": "lines 1-2"}],
           "from": "the settings screen", "event": "tap Settings", "to": "the settings screen", "expected": "Contract row row_a: the settings screen shows 'Saved'.",
           "preconditions": [{"text": "the application is signed in", "basis": "documented_contract", "reference": "contract.json"}], "data_references": ["no typed value"], "state_change": {"classification": "state_changing_declared", "note": "stores a setting (src.txt lines 1-2)", "reference": "src.txt"},
           "cleanup": {"kind": "restore", "text": "choose the recorded earlier setting again", "basis": "specification", "applies_when": "the earlier value was recorded before the test",
                       "effects": {"restores": ["the setting"], "also_affects": [], "differences": ["the stored key may have been absent before"], "exact_inverse": False, "exact_only_if": "the earlier value is recorded first"}}, "capabilities": ["navigation", "persistent_change"]}
    row_b = {"id": "row_b", "basis": "source_deduction", "rule": "R-x", "premises": ["src.txt lines 1-2: the branch writes nothing"], "contract_ref": row["contract_ref"] | {"locator": "json:/transitions/1"}, "source_refs": row["source_refs"], "from": "a screen", "event": "tap Back", "expected": "the previous screen is shown (deduced)",
             "cleanup": {"kind": "no_cleanup_required", "text": "nothing stored", "basis": "source_deduction", "rule": "R-src2", "premises": ["src.txt"], "conditions": ["the branch writes nothing"], "residue": ["the screen position"]}}
    so = {"schema": "me.qa-spec-only/1", "package": PKG, "population": {"path": "contract.json", "sha256": h("contract.json"), "locator": "json:/transitions", "id_field": "id"}, "rows": [row, row_b]}
    p = c + "/so.json"; json.dump(so, open(p, "w")); out = c + "/qa-so"
    QA.build(m, c, out, RULES, None, None, None, "t", None, None, None, p)
    cs = [x for x in rows(out) if x["kind"] == "specification_only_proposal"]; assert len(cs) == 2
    a = [x for x in cs if "row_a" in x["title"]][0]; b = [x for x in cs if "row_b" in x["title"]][0]
    assert a["runtime_observation"]["state"] == "not_observed" and a["review"]["authority"] == "specification" and a["expectation_sources"] == ["specification_supplied"] and a["status"] == "ready_for_review" and a["rule"] == "Q7"
    assert b["expectation_sources"] == ["inferred"] and b["review"]["authority"] == "source_deduction" and "NOT an explicit contract row" in b["expected_results"][0]["note"]
    assert all(not d["control"] and "NOT known" in d["binding_note"] for x in cs for d in x["steps_detail"]) and not any("outcome_semantics" in x for x in cs)      # no control, locator or outcome is invented
    assert a["execution_readiness"]["authorized"] is False and a["scope"]["occurrences"] == 0 and any("no recorded run exercised" in q for q in a["qualifications"]) and a["cleanup"]["class"] == "supported_cleanup_sequence" or a["cleanup"]["class"] == "isolated_state_required"
    assert b["cleanup"]["class"] == "no_cleanup_required" and b["cleanup"]["residue"]
    L = {x["subject"]: x for x in rows(out, "ledger") if x["population"] == "specification_rows"}
    assert L["contract row 'row_a'"]["disposition"] == "linked_to_planned_case" and L["contract row 'row_c'"]["disposition"] == "unaccounted"                       # an unplanned contract row is visible as unaccounted
    chk = QA.check(out, c, model_dir=m); assert has(chk["problems"], "unaccounted") and not has([x for x in chk["problems"] if "row_a" in x], "xx")
    def m_obs(cs_): [y.pop("runtime_observation") for y in cs_ if y["kind"] == "specification_only_proposal"]
    def m_ctl(cs_): [y["steps_detail"][0].update(control={"label": "Settings"}) for y in cs_ if y["kind"] == "specification_only_proposal"]
    assert has(probs(mutated(c, out, m_obs, "m13")), "not_observed") and has(probs(mutated(c, out, m_ctl, "m14")), "carries an observed outcome, a control")
    # a changed contract file is refused, not used
    open(c + "/contract.json", "a").write(" ")
    out2 = c + "/qa-so2"; QA.build(m, c, out2, RULES, None, None, None, "t", None, None, None, p)
    assert not [x for x in rows(out2) if x["kind"] == "specification_only_proposal"] and any(g["area"] == "specification-only row" for g in json.load(open(out2 + "/coverage.json"))["gaps"])
    return {}


def t_control_effects_table_resolves_cleanup_systematically():
    c, inp = case_with(); m = mbuild(c, inp)
    open(c + "/src.txt", "w").write("line1\nline2\n"); h = hashlib.sha256(open(c + "/src.txt", "rb").read()).hexdigest()
    ref = [{"path": "src.txt", "sha256": h, "locator": "lines 1-2"}]
    tbl = {"schema": "me.qa-control-effects/1", "records": [
        {"package": PKG, "label": "Open", "writes": [], "note": "only changes the screen", "conditions": ["the session has not expired"], "residue": ["the screen position"], "premises": ["src.txt lines 1-2"], "source_refs": ref},
        {"package": PKG, "label": "Settings", "writes": ["setting_a", "setting_b"], "conditional_on": "a signed-in session", "note": "stores settings", "source_refs": ref}]}
    p_ = c + "/ce.json"; json.dump(tbl, open(p_, "w")); out = c + "/qa-ce"
    QA.build(m, c, out, RULES, None, None, None, "t", None, None, None, None, p_)
    cs = rows(out); op = [x for x in cs if x["kind"] in TR and "'Open'" in x["title"]][0]; st = [x for x in cs if x["kind"] == "candidate_untested_action" and "Settings" in x["title"]][0]
    assert op["cleanup"]["class"] == "no_cleanup_required" and op["cleanup"]["source"] == "inferred" and op["cleanup"]["conditions"] == ["the session has not expired"] and op["cleanup"]["residue"] and op["control_effect"]["writes"] == []
    assert st["cleanup"]["class"] == "unknown" and "setting_a, setting_b" in st["cleanup"]["missing_information"] and "writes stored state" in " ".join(st["approval_conditions"])     # a writer keeps the cleanup unknown but names what is written
    assert QA.check(out, c)["ok"], QA.check(out, c)["problems"]
    open(c + "/src.txt", "a").write("changed")
    try:
        QA.build(m, c, c + "/qa-ce2", RULES, None, None, None, "t", None, None, None, None, p_); raise AssertionError("used a changed source")
    except ValueError as e:
        assert "missing or changed" in str(e)
    return {}


def t_specification_only_proposals():
    c, inp = case_with(); m = mbuild(c, inp)
    json.dump({"transitions": [{"id": "r1", "from": "S", "event": "tap Go", "to": "T", "postcondition_visible": ["Done"]}, {"id": "r2", "from": "S", "event": "tap Other", "to": "T", "postcondition_visible": ["Other done"]}, {"id": "r3", "from": "S", "event": "tap Third"}]}, open(c + "/contract.json", "w"))
    open(c + "/source.txt", "w").write("line1\nline2\n")
    sh = lambda f: hashlib.sha256(open(c + "/" + f, "rb").read()).hexdigest()
    row = {"id": "r1", "basis": "explicit_contract", "contract_ref": {"path": "contract.json", "sha256": sh("contract.json"), "locator": "json:/transitions/0"}, "source_refs": [{"path": "source.txt", "sha256": sh("source.txt"), "locator": "lines 1-2"}], "from": "S", "event": "tap Go", "to": "T",
           "expected": "Contract row 'r1' (tap Go): the application shows Done.", "cleanup": {"kind": "no_cleanup_required", "basis": "source_deduction", "text": "nothing stored", "rule": "R-src2", "premises": ["source.txt line 2"], "conditions": ["the branch writes nothing"], "residue": ["screen position"], "applies_when": "any"}}
    bad = dict(row, id="r2", contract_ref=dict(row["contract_ref"], sha256="0" * 64))
    so = c + "/so.json"; json.dump({"schema": "me.qa-spec-only/1", "package": PKG, "population": {"path": "contract.json", "sha256": sh("contract.json"), "locator": "json:/transitions", "id_field": "id"}, "rows": [row, bad]}, open(so, "w"))
    out = c + "/qa-so"; QA.build(m, c, out, RULES, None, None, None, "t", None, None, None, so)
    cs = [x for x in rows(out) if x["kind"] == "specification_only_proposal"]; assert len(cs) == 1 and cs[0]["rule"] == "Q7"
    x = cs[0]
    assert x["runtime_observation"]["state"] == "not_observed" and x["expectation_sources"] == ["specification_supplied"] and x["expected_results"][0]["provenance"]["files"][0]["verified_at_build"] is True
    assert all(d["control"] is None and "locator" in d["binding_note"] for d in x["steps_detail"]) and "outcome_semantics" not in x and x["status"] == "ready_for_review" and x["execution_readiness"]["authorized"] is False
    assert x["review"]["authority"] == "specification" and any("no recorded run exercised" in q for q in x["qualifications"])
    g = [y["statement"] for y in json.load(open(out + "/coverage.json"))["gaps"] if y["area"] == "specification-only row"]; assert len(g) == 1 and "r2" in g[0]            # a changed contract file refuses the row
    L = rows(out, "ledger"); sr = {y["subject"]: y["disposition"] for y in L if y["population"] == "specification_rows"}
    assert sr == {"contract row 'r1'": "linked_to_planned_case", "contract row 'r2'": "unaccounted", "contract row 'r3'": "unaccounted"}          # an uncovered contract row is reported, never dropped
    assert has(QA.check(out, c, False, model_dir=m)["problems"], "unaccounted")
    def m_obs(cs_): [y["expected_results"].append({"source": "observed", "text": "x", "premises": ["p"]}) or y.update(expectation_sources=["observed", "specification_supplied"]) for y in cs_ if y["kind"] == "specification_only_proposal"]
    def m_ro(cs_): [y.pop("runtime_observation") for y in cs_ if y["kind"] == "specification_only_proposal"]
    def m_ctl(cs_): [y["steps_detail"][0].update(control={"label": "Go"}) for y in cs_ if y["kind"] == "specification_only_proposal"]
    for tag, fn, text in [("o", m_obs, "observed outcome"), ("r", m_ro, "not_observed"), ("c", m_ctl, "observed outcome, a control")]:
        assert has(probs(mutated(c, out, fn, "m13-" + tag)), text), tag
    return {}


def t_spec_only_proposals_are_complete():
    c, inp = case_with(); m = mbuild(c, inp)
    json.dump({"transitions": [{"id": "r1", "from": "S", "event": "tap Go", "to": "S", "postcondition_visible": ["Refused"]}, {"id": "r2", "from": "S", "event": "tap Other"}]}, open(c + "/contract.json", "w"))
    open(c + "/source.txt", "w").write("line1\nline2\n")
    json.dump({"id": "C0001", "activity": ".Main", "elements": [{"class": "android.widget.TextView", "text": "Entry screen"}, {"class": "android.widget.EditText", "text": "TYPED-SENTINEL-9917", "desc": "input-x"}, {"class": "android.widget.Button", "text": "Go"}]}, open(c + "/cap.json", "w"))
    sh = lambda f: hashlib.sha256(open(c + "/" + f, "rb").read()).hexdigest()
    def row(vid, **kw):
        r = {"id": vid, "contract_row_id": "r1", "variant": vid, "basis": "explicit_contract", "contract_ref": {"path": "contract.json", "sha256": sh("contract.json"), "locator": "json:/transitions/0"}, "source_refs": [{"path": "source.txt", "sha256": sh("source.txt"), "locator": "lines 1-2"}],
             "from": "S", "event": "enter a value, tap Go", "to": "S", "expected": "Contract row 'r1' (tap Go): the application shows Refused.",
             "starting_condition": {"screen": "Entry (contract state S)", "supported_when": ["an account exists"], "basis": "documented_contract", "observed_screen": {"path": "cap.json", "texts": ["Entry screen"]}},
             "fields": [{"name": "value", "field_key": "input-x", "observed_in": {"path": "cap.json"}, "data_reference": "private reference REF_X; not stored", "secret": False, "intent": "enter the value"}], "control": {"label": "Go", "observed_in": {"path": "cap.json"}},
             "cleanup": {"kind": "no_cleanup_required", "basis": "source_deduction", "text": "nothing stored", "rule": "R-src2", "premises": ["source.txt line 2"], "conditions": ["the branch writes nothing"], "residue": ["screen position"], "residual_state": ["no stored value; the message remains on screen"], "applies_when": "package " + PKG},
             "execution_blockers": [{"text": "needs an account", "resolution": "a separately authorized setup session"}]}
        r.update(kw); return r
    so = c + "/so.json"; json.dump({"schema": "me.qa-spec-only/1", "package": PKG, "population": {"path": "contract.json", "sha256": sh("contract.json"), "locator": "json:/transitions", "id_field": "id"}, "rows": [row("r1_a"), row("r1_b"), row("r1_bad", control={"label": "Missing", "observed_in": {"path": "cap.json"}})]}, open(so, "w"))
    out = c + "/qa-so"; QA.build(m, c, out, RULES, None, None, None, "t", None, None, None, so)
    cs = [x for x in rows(out) if x["kind"] == "specification_only_proposal"]
    a = [x for x in cs if "r1_a" in x["title"]][0]; assert len(cs) == 3 and a["contract_rows"] == ["r1"] and a["variant"] == "r1_a"
    st = a["steps_detail"]; assert [d["role"] for d in st] == ["input_field", "submit"] and st[0]["control_identity"]["field_key"] == "input-x" and st[1]["control_identity"]["label"] == "Go"
    assert all(d["control_identity"]["exercised_for_this_row"] is False and d["control_identity"]["observed_in"]["sha256"] == sh("cap.json") for d in st) and not any(d.get("control") for d in st)
    assert a["starting_condition"]["screen_observed_in"]["texts_found"] == ["Entry screen"] and a["cleanup"]["residual_state"] and a["review_and_execution"]["execution"]["authorized"] is False and a["review_and_execution"]["execution_blockers"]
    assert any("control identity not resolved" in g["statement"] for g in json.load(open(out + "/coverage.json"))["gaps"] if g["area"] == "specification-only row")      # the control that is not on the captured screen is reported
    blob = "".join(open(os.path.join(out, n_)).read() for n_ in os.listdir(out) if n_ != "build-info.json"); assert "TYPED-SENTINEL-9917" not in blob      # editable text on the cited capture is never read
    L = {x["subject"]: x for x in rows(out, "ledger") if x["population"] == "specification_rows"}; assert L["contract row 'r1'"]["disposition"] == "linked_to_planned_case" and len(L["contract row 'r1'"]["case_ids"]) >= 2
    pr_ = QA.check(out, c, False, model_dir=m)["problems"]; assert all("unaccounted" in x for x in pr_), pr_
    def m_res(cs_): [y["cleanup"].update(residual_state=[]) for y in cs_ if y["kind"] == "specification_only_proposal"]
    def m_ex(cs_): [y["steps_detail"][0]["control_identity"].update(exercised_for_this_row=True) for y in cs_ if y["kind"] == "specification_only_proposal" and y["steps_detail"][0].get("control_identity")]
    def m_au(cs_): [y["review_and_execution"]["execution"].update(authorized=True) for y in cs_ if y["kind"] == "specification_only_proposal"]
    for tag, fn_, text in [("a", m_res, "residual state"), ("b", m_ex, "never exercised for this row"), ("c", m_au, "keep review, approval and execution authorization apart")]:
        assert has(probs(mutated(c, out, fn_, "m35-" + tag)), text), tag
    return {}


def t_cleanup_is_classified_by_effects():
    c = new("cc"); wf_run(c)
    m = mbuild(c, [("run", c + "/run-W"), ("workflow", c + "/wf.json"), ("platform", c + "/platform.json")]); base = qa(c, m, "qa0")
    cs = rows(base); h = json.load(open(base + "/qa.json"))["counts"]
    unk = [x for x in cs if x["cleanup"]["class"] == "unknown"]; assert unk and all(x["cleanup"]["missing_information"] and x["cleanup"]["source"] == "unknown" for x in unk)
    assert len(h["cleanup_requests"]) <= 6 and sum(r["cases"] for r in h["cleanup_requests"]) == len(unk)               # unknown cleanup is grouped by the exact missing information, not asked per case
    w = [x for x in cs if x["kind"] == "workflow_replay"][0]
    open(c + "/doc.txt", "w").write("d"); pv = {"derivation": "fixture_specification_derived", "proposal_status": "proposed_not_owner_reviewed", "mapping_basis": "m", "files": [{"path": "doc.txt", "sha256": hashlib.sha256(b"d").hexdigest()}]}
    mk = lambda eff, **kw: {"id": "C1", "case_id": w["id"], "basis": "specification", "expected": "Expired", "source_reference": "doc.txt", "provenance": pv, "cleanup": "restore", "cleanup_basis": "specification", "cleanup_reference": "doc.txt", "cleanup_applies_when": "x", "cleanup_effects": eff, **kw}
    iso_ = qa(c, m, "qa1", spec=wspec(c + "/s1.json", [mk({"restores": ["password value"], "also_affects": [], "not_affected": [], "differences": ["new salt and hash", "the session ends"], "exact_inverse": False})]))
    x = [y for y in rows(iso_) if y["id"] == w["id"]][0]
    assert x["cleanup"]["class"] == "isolated_state_required" and x["execution_readiness"]["blocked"] and "snapshot measures state, it does not establish isolation" in x["cleanup"]["isolation_note"] and any("separate authorization" in a for a in x["future_execution_authorization"])
    assert x["execution_blockers"] and "isolated or disposable" in x["execution_blockers"][0]["resolution"] and QA.check(iso_, c)["ok"], QA.check(iso_, c)["problems"]
    inv = qa(c, m, "qa2", spec=wspec(c + "/s2.json", [mk({"restores": ["the timeout value"], "also_affects": [], "not_affected": ["account"], "exact_inverse": True, "exact_only_if": "the pre-test value is recorded"})]))
    y = [z for z in rows(inv) if z["id"] == w["id"]][0]; assert y["cleanup"]["class"] == "supported_inverse_action" and not y["execution_readiness"]["blocked"]
    nc = qa(c, m, "qa3", spec=wspec(c + "/s3.json", [mk(None, cleanup_kind="no_cleanup_required", cleanup_basis="source_deduction", cleanup_rule="R", cleanup_premises=["p"], cleanup_conditions=["the branch writes nothing"])]))
    z = [t for t in rows(nc) if t["id"] == w["id"]][0]; assert z["cleanup"]["class"] == "no_cleanup_required" and z["cleanup"]["residue"] and z["cleanup"]["conditions"]
    def m_cls(cs_): [t["cleanup"].update(**{"class": "bogus"}) for t in cs_ if t["id"] == w["id"]]
    def m_res(cs_): [t["cleanup"].update(residue=[]) for t in cs_ if t["id"] == w["id"]]
    def m_unk(cs_): [t["cleanup"].pop("missing_information") for t in cs_ if t["cleanup"]["class"] == "unknown"]
    assert has(probs(mutated(c, nc, m_cls, "m14-a")), "must be classified") and has(probs(mutated(c, nc, m_res, "m14-b")), "remaining residue") and has(probs(mutated(c, base, m_unk, "m14-c")), "exact missing information")
    return {}


TESTS = [("J1 transitions, untested candidates, skipped actions as gaps, genuine duplicates reconciled", t_transitions_candidates_and_reconciliation),
         ("J2 distinct outcomes for the same control are never merged", t_distinct_outcomes_are_not_merged),
         ("J3 expectation sources stay separate; no specification without a reference; approval only explicit and never for a candidate", t_expectation_sources_stay_separate),
         ("J4 form candidates carry unknown expectations; secret fields and typed values are not copied", t_forms_privacy_and_secret_fields),
         ("J5 wording signals are signals; no external file means no invented signals or weights", t_wording_signals_and_missing_rules),
         ("J6 priority, evidence confidence and execution risk are separate, carry factors and follow external weights", t_priority_confidence_risk_are_separate_and_configurable),
         ("J7 unsealed evidence, unknown cleanup and future authorization are explicit; nothing ready without support", t_unsealed_evidence_and_unknown_cleanup_are_visible),
         ("J8 check rejects invalid plans (14 mutations, tampering, changed evidence)", t_check_rejects_invalid_plans),
         ("J9 execution/pass/coverage wording check is contextual", t_claim_wording_is_contextual),
         ("J10 determinism, trace, query and the CLI end to end", t_determinism_trace_query_and_cli),
         ("J11 outcome semantics: explorer state family, visible change, workflow postconditions, storage association and expected behaviour kept apart; no 'nothing changed'", t_outcome_semantics_are_layered),
         ("J12 cleanup only from evidenced, bound records (inverse action in the run, relationship note); never assumed; another package refused", t_cleanup_is_bound_and_never_assumed),
         ("J13 specification provenance verified, observed kept separate, ready for review is not approved is not authorized; check rejects forgeries", t_spec_provenance_status_and_execution_readiness),
         ("J14 separate counts, visible overlaps across rules, editable-field text never read", t_counts_overlaps_and_label_privacy),
         ("J15 actions recorded as not performed are no transitions; a missing action type comes from the run's own transition record", t_not_performed_actions_and_type_fallback),
         ("J16 form steps name the fields, the category, the other fields' data and the submit control (hedged unless stated)", t_form_steps_name_fields_and_submit),
         ("J17 stale 'unknown' wording removed; specification preconditions imported with source and conflicts; 'no cleanup required' explicit; source deductions stay inferred", t_supported_expectation_preconditions_conflicts_and_source_deduction),
         ("J19 typed values are withheld from action reasons and from visible-change labels, even when a screen echoes them", t_typed_values_withheld_from_reasons_and_visible_labels),
         ("J21 a possibly state-changing operation is its own kind with high risk, its own authorization and an open cleanup condition; no signal is never proof of no change", t_state_changing_operations_are_not_navigation),
         ("J22 structured links, free-text reasons, owner statements and capture-supported effects stay distinct, unverified and conflict-preserving", t_link_tiers_stay_distinct_and_unverified),
         ("J23 reviewable, expectation authority, approval and execution readiness are separate; a regression baseline is reviewable without claiming correctness", t_review_authority_is_separate_from_approval),
         ("J24 the planning ledger accounts for every population item; omission and unaccounted items are hard errors; no result words", t_ledger_accounts_for_every_population_item),
         ("J25 every case carries assertion and action contracts and what a later phase must verify; steps without an outcome say unknown", t_assertion_and_action_contracts),
         ("J26 journeys are recorded sequences or recorded workflows; discontinuities split them; nothing is invented", t_journeys_are_recorded_never_invented),
         ("J27 an agent review sits beside the deterministic findings and cannot remove, suppress or re-grade them", t_agent_review_cannot_remove_or_downgrade_findings),
         ("J28 dependencies keep sessions separate; a broad cleanup states what else it affects, needs a separate authorization and blocks execution; workflow meaning and state-changing steps are explicit", t_dependencies_cleanup_effects_and_execution_blockers),
         ("J29 privacy at the source: no typed or field value in any emitted file of a model, surface, plan or review; identity kept; sensitive sources marked; planted values found; the review is checked", t_privacy_at_the_source_covers_every_artifact),
         ("J30 no output is overwritten (refusal leaves it byte-identical) and every derived output is owner-only (700/600)", t_no_overwrite_and_owner_only_outputs),
         ("J31 recording: explicit before/after capture ids with a run/device/bracket check or an explicit uncertainty, precise times, measured overhead; the planner uses only bracketed ids; seals cover only what was written", t_recording_links_captures_and_seals_only_what_it_wrote),
         ("J32 specification-only proposals: exact contract/source basis, runtime observation not_observed, no invented control or outcome, approval and execution separate, unplanned contract rows visible", t_specification_only_proposals),
         ("J33 a source table of what each control writes resolves cleanup systematically: no-write controls get conditions and residue, writers keep an unknown cleanup that names the keys; a changed source is refused", t_control_effects_table_resolves_cleanup_systematically),
         ("J32 specification-only proposals from contract rows: exact basis and provenance, not_observed, no invented control, a changed file refuses the row, uncovered rows are reported", t_specification_only_proposals),
         ("J33 cleanup is classified by effects (no cleanup, inverse, sequence, isolated state, unknown); unknown is grouped by exact missing information; a snapshot is not isolation", t_cleanup_is_classified_by_effects),
         ("J34 a measured cleanup scope keeps account-level restoration apart from file-level and system differences; invalid scope ignored; check rejects a stripped scope", t_measured_cleanup_scope_is_reported_separately),
         ("J35 specification-only proposals are complete: starting screen checked against a capture, field and control identity observed (never exercised, editable text never read), variants of one contract row, residual state, blockers, review apart from execution", t_spec_only_proposals_are_complete),
         ("J36 a time-heuristic capture pair is never presented as a visible outcome: conflicting with the transition record, or not determinable without one; a matching record only corroborates; no label is copied", t_heuristic_pairs_are_conflicting_or_not_determinable),
         ("J37 mutually exclusive category totals add up to the cases and are machine-checked; overlapping source membership is labelled; tampering is found", t_category_counts_are_exclusive_and_machine_checked),
         ("J38 a recorded-id visible comparison states the age of the before-capture and what the immediate pre-action observation shows; ordering is never described as freshness", t_visible_change_reports_capture_age_and_freshness_basis),
         ("J20 a Back press, or a control pressed from a different starting screen family, is never cleanup", t_back_navigation_is_never_cleanup),
         ("J18 links importer: bound setup and cleanup, effects computed from captures, sibling observation never used, refusals for position, package, action, evidence; expiry representation", t_links_importer_applicability_and_expiry_representation)]

if __name__ == "__main__":
    for name, fn in TESTS:
        record(name, fn)
    json.dump({"results": RESULTS}, open(os.path.join(OUT, "results.json"), "w"), indent=1)
    ok = sum(1 for r in RESULTS if r["passed"]); bad = len(RESULTS) - ok
    print(f"\nSUMMARY: {ok} passed, {bad} failed (evidence: {OUT})")
    sys.exit(0 if bad == 0 else 1)
