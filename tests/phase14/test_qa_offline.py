#!/usr/bin/env python3
"""Phase 14 offline tests for the QA planning layer (me_qa.py, `me.py qa`). Synthetic mini-models built with the Phase 12 test helpers (made-up packages and values); no device, host,
network or application; no WTCrew input. The real-evidence comparison is a separate step (runs/dev/phase14-qa-*).

Run:  ME_TEST_OUT=<fresh absolute dir> python3 -B tests/phase14/test_qa_offline.py"""
import sys
sys.dont_write_bytecode = True
import hashlib, json, os, shutil, subprocess, traceback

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
import me_model as M, me_qa as QA, me_report as RP                                          # noqa: E402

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
    tr = [x for x in cs if x["kind"] == "navigation_transition"]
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
    tr = [x for x in rows(d) if x["kind"] == "navigation_transition"]
    assert len(tr) == 2 and {x["expected_results"][0]["text"] for x in tr} and len({x["id"] for x in tr}) == 2      # same control, different outcome: two cases
    return {}


def t_expectation_sources_stay_separate():
    c, inp = case_with()
    m = mbuild(c, inp)
    d = qa(c, m)
    cs = rows(d)
    assert not any("specification_supplied" in x["expectation_sources"] for x in cs)                         # nothing is specification-backed without a supplied reference
    assert all(x["status"] in ("candidate", "planned") for x in cs) and not any(x["status"] == "approved" for x in cs)
    tr = [x for x in cs if x["kind"] == "navigation_transition"][0]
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
    assert not any(x["status"] == "ready_for_review" for x in cs)
    return {"unsealed": len(uns)}


def t_check_rejects_invalid_plans():
    c, inp = case_with()
    m = mbuild(c, inp); base = qa(c, m)
    tr_idx = lambda cs: [i for i, x in enumerate(cs) if x["kind"] == "navigation_transition"][0]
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
    open(d + "/actions/actions.jsonl", "w").write("".join(json.dumps(a) + "\n" for a in acts))
    T12.wj(d + "/transitions/T0001.json", {"schema": "me.transition/1", "id": "T0001", "action": {"action_id": "A0001"}, "from_capture": "C0002", "to_capture": "C0002", "outcome": "no_change", "comparison": {"class": "equivalent"}})
    RP.build_integrity(d)
    return d


def t_outcome_semantics_are_layered():
    c = new("sem")
    toggle_run(c, "run-T")
    T12.make_platform(c + "/platform.json")
    m = mbuild(c, [("run", c + "/run-T"), ("platform", c + "/platform.json")])
    d = qa(c, m); cs = [x for x in rows(d) if x["kind"] == "navigation_transition"]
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
    st = {x["outcome_semantics"]["visible_change"][0]["status"] for x in rows(d2) if x["kind"] == "navigation_transition" and "Follow" in x["title"]}
    assert "not_determinable" in st
    # check rejects a structural outcome worded as 'nothing changed' and a transition with a missing layer
    def m_word(cs_): [x.__setitem__("then", ["nothing changed after the tap"]) for x in cs_ if x["kind"] == "navigation_transition"]
    def m_layer(cs_): [x["outcome_semantics"].pop("storage_evidence") for x in cs_ if x["kind"] == "navigation_transition"]
    assert has(probs(mutated(c, d, m_word, "m-word")), "nothing changed") and has(probs(mutated(c, d, m_layer, "m-layer")), "keep the explorer classification")
    assert QA.check(d, c)["ok"], QA.check(d, c)["problems"]
    return {"cases": len(cs)}


def t_cleanup_is_bound_and_never_assumed():
    c = new("cl")
    toggle_run(c, "run-T"); T12.make_run(c, "run-O", seal=True); T12.make_platform(c + "/platform.json")
    m = mbuild(c, [("run", c + "/run-T"), ("run", c + "/run-O"), ("platform", c + "/platform.json")])
    d = qa(c, m); cs = rows(d)
    tog = [x for x in cs if x["kind"] == "navigation_transition" and "Follow" in x["title"]]
    assert len(tog) == 2 and all(x["cleanup"]["source"] == "observed" and x["cleanup"]["rule"].startswith("QC1") for x in tog)
    for x in tog:
        cl = x["cleanup"]
        assert cl["applies_to"]["package"] == PKG and cl["applies_to"]["run"] == "run-T" and cl["applies_to"]["starting_condition"] and cl["evidence"]
        assert any("navigation recovery" in l for l in cl["limitations"]) and any("storage" in l for l in cl["limitations"])
    other = [x for x in cs if x["kind"] == "navigation_transition" and x not in tog]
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
    tr = [x for x in rows(base) if x["kind"] == "navigation_transition"][0]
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
    for tag, fn, text in [("np", m_noprov, "verified provenance"), ("rd", m_ready, "ready_for_review without a specification"), ("au", m_auth, "execution readiness"), ("co", m_cond, "unknown cleanup is not listed")]:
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
    assert sc["transition_cases"] == sum(1 for x in cs if x["kind"] == "navigation_transition") == 2 and sc["recorded_input_cases"] == 1 and sc["workflow_cases"] == 0
    assert "not of unique application features" in h["counts_statement"] and h["cases_overlapping_another_rule_or_case"] == 2
    ri = [x for x in cs if x["kind"] == "recorded_input"][0]
    assert [o["rule"] for o in ri["also_covered_by"]] == ["Q1"]                                                  # a typed action is both a Q1 transition and a Q2 recorded input: visible
    q1 = [x for x in cs if x["kind"] == "navigation_transition" and any(o["id"] == ri["id"] for o in x["also_covered_by"])]; assert len(q1) == 1
    assert not any(o["id"] == x["id"] for x in cs for o in x["also_covered_by"])
    forms = [x for x in cs if x["kind"] == "form_input_candidate"]
    assert forms and all("TYPED" not in x["title"] and CANARY not in json.dumps(x) for x in forms + [ri])      # an editable field is named by its description or resource id only
    assert "Q4" not in {x["rule"] for x in cs}
    assert [x for x in json.load(open(d + "/coverage.json"))["gaps"] if x["area"] == "surface report"]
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
         ("J14 separate counts, visible overlaps across rules, editable-field text never read", t_counts_overlaps_and_label_privacy)]

if __name__ == "__main__":
    for name, fn in TESTS:
        record(name, fn)
    json.dump({"results": RESULTS}, open(os.path.join(OUT, "results.json"), "w"), indent=1)
    ok = sum(1 for r in RESULTS if r["passed"]); bad = len(RESULTS) - ok
    print(f"\nSUMMARY: {ok} passed, {bad} failed (evidence: {OUT})")
    sys.exit(0 if bad == 0 else 1)
