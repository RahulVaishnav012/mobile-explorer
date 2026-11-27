"""Phase 14: tool-neutral QA PLANS generated offline from a Phase 12 relationship model and the evidence it references. Nothing is executed, no device, host or network is touched, protected evidence is never
opened, and no credential, typed value, token or personal content is copied. Output goes to a NEW directory. Application-independent: no application, host or package name is built in; generic parameters
(English wording signals, generic input categories, priority weights and thresholds, confidence and execution-risk tables) live in an external file.

Files written (JSON/JSONL; deterministic apart from build-info.json):
  test-cases.jsonl   the cases (plans, not results)
  plan.md            the readable plan (Given / When / Then, tool-neutral)
  coverage.json      unexplored, unsupported, excluded and unused areas, stated explicitly
  evidence.jsonl     one record per evidence file used (sha256, seal status)
  qa.json            header: counts by rule, status and expectation source; standing statements; inputs
  build-info.json    build time and the sha256 of every other file
Expected results come from four SEPARATE sources and are never converted into one another:
  specification_supplied  an explicit owner or specification reference (`--expectations`)
  observed                behaviour recorded in evidence; a recorded outcome is NOT automatically correct product behaviour
  inferred                a documented rule and its premises
  unknown                 no supported expectation (what would resolve it is stated)
Case status: candidate (no supported expectation, or an untested idea) / planned (observed or inferred expectation only) / ready_for_review (a specification-supplied expectation is attached; a human can review it) / approved (only with an explicit
approval record). Nothing is marked executed, passed or covered: every case says `not_executed`. Priority (P1-P3, transparent factors, external weights), evidence confidence and execution risk are three
separate assessments. Plans are metadata and can be sensitive: not claimed safe to share."""
import datetime, hashlib, json, os, re
import me_model as M
import me_surface as SF
import me_redact as R

SCHEMA = "me.qa/1"
TOOL_VERSION = 1
SOURCES = ("specification_supplied", "observed", "inferred", "unknown")
SUPPORTED = ("specification_supplied", "observed", "inferred")
STATUSES = ("candidate", "planned", "ready_for_review", "approved")
TIERS = ("P1", "P2", "P3")
LEVELS = ("high", "medium", "low", "none")
RISKS = ("low", "medium", "high")
RULE_TEXT = {
    "Q1": "testable screens and transitions (recorded transitions; untested candidate actions)",
    "Q2": "forms and validation (editable fields; recorded inputs; generic input-category candidates)",
    "Q3": "authentication and session (recorded workflows)",
    "Q4": "permission-dependent behaviour (recorded permission states and dialogs; future authorization required)",
    "Q5": "error, empty and network-failure (wording signals; recorded error responses; network-failure candidates)",
    "Q6": "priority, evidence confidence and execution risk (applied to every case, with factors)"}
CLAIM_TERMS = re.compile(r"(?i)\b(executed|passed|covered|verified behaviour|correct behaviour|vulnerab\w*|confirmed|proven)\b")
NEG = re.compile(r"(?i)\b(not|no|never|nothing|none|neither|nor|cannot|without|isn't|doesn't|unless|until)\b")
NOCHANGE_CLAIM = re.compile(r"(?i)\b(nothing changed|no change occurred|no (user-)?visible change occurred|nothing happened|did not change)\b")
NO_EXEC_KEYS = {"executed", "passed", "failed", "result", "verdict", "covered", "coverage_percent"}
DEFAULT_AUTH = "the owner's authorization for the application, the device and the run (as for any execution; none is given by this plan)"


def canon(o):
    return M.canon(o)


def d16(o):
    return M.d16(o)


def claim_violations(text):
    """Contextual wording check for ME-authored text: an unsupported claim of execution, a pass, coverage, correctness, vulnerability or confirmation is rejected; negated or quoted mentions are accepted."""
    out = []
    if not isinstance(text, str):
        return out
    for m in CLAIM_TERMS.finditer(text):
        before = text[:m.start()]
        if before[-1:] in ("'", '"', "`") or text[m.end():m.end() + 1] in ("'", '"', "`"):
            continue
        clause = re.split(r"[;:.,(]", before)[-1]
        if not NEG.search(clause):
            out.append(m.group(0))
    return out


def load_rules(path):
    if not path:
        return {}
    d = M.read_json(path)
    if d.get("schema") != "me.qa-rules/1":
        raise ValueError("the rules file is not a me.qa-rules/1 file")
    for g in (d.get("signal_patterns") or {}).values():
        for p in g:
            re.compile(p)
    for p in d.get("secret_field_patterns") or []:
        re.compile(p)
    return d


def load_records(path, schema, key):
    if not path:
        return []
    d = M.read_json(path)
    if d.get("schema") != schema:
        raise ValueError(f"the file is not a {schema} record")
    return list(d.get(key) or [])


class Ctx(SF.Ctx):
    def __init__(self, model_dir, root, rules, surface_dir=None):
        super().__init__(model_dir, root, rules)
        self.cases, self.gaps, self.counters = {}, {}, {}
        self.rundata, self.tokens = {}, {}
        self.red = R.Redactor()
        self.surface = SF.load(surface_dir) if surface_dir else None
        self.surface_dir = surface_dir
        self.action_run, self.run_device = {}, {}
        for r in self.rel_by_type.get("action_in_run", []):
            self.action_run[r["from"]] = r["to"]
        for r in self.rel_by_type.get("run_on_device", []):
            self.run_device[r["from"]] = r["to"]
        self.rel_from = {r["from"]: r["to"] for r in self.rel_by_type.get("action_from_state", [])}
        self.rel_to = {r["from"]: r["to"] for r in self.rel_by_type.get("action_to_state", [])}
        self.exec_obs = {}
        for o in self.obs:
            if o["kind"] == "executed":
                self.exec_obs[o["subject"]] = o
        self.timing = {}
        for r in self.rel_by_type.get("action_timing_overlaps_endpoint", []):
            self.timing.setdefault(r["from"], []).append(r)
        self.storage_change = {}
        for r in self.rel_by_type.get("diff_references_action", []):
            self.storage_change.setdefault(r["to"], []).append(r["from"])
        self.wf_of_action = {}
        for r in self.rel_by_type.get("workflow_has_action", []):
            self.wf_of_action.setdefault(r["to"], []).append(r["from"])
        self.hyp = {}                                           # (package, activity class) -> Phase 13 hypothesis ids (review input only)
        if self.surface:
            comp = {}
            for e in self.by_type.get("component", []):
                comp[e["id"]] = (self.ents[e["key"]["build"]]["key"]["package"], e["key"]["name"])
            for r in self.surface["concern-hypotheses"]:
                if r.get("classification") == "concern_hypothesis" and r["rule"] in ("S1", "S2"):
                    for i in r["subject"].get("ids", []):
                        if i in comp:
                            self.hyp.setdefault(comp[i], []).append(r["id"])

    # ---- helpers over the model ----
    def run_dir(self, run_ent):
        ref = run_ent["evidence"][0] if run_ent["evidence"] else None
        return os.path.dirname(self.evs[ref["e"]]["file"]) if ref else None

    def device_serial(self, run_id):
        d = self.ents.get(self.run_device.get(run_id))
        return d["key"]["serial"] if d else None

    def safe(self, text, limit=80):
        t = self.red.text(str(text or ""))
        return t if len(t) <= limit else t[:limit] + "..."

    def secret_field(self, *texts):
        pats = self.rules.get("secret_field_patterns") or []
        return any(re.search(p, t or "") for p in pats for t in texts)

    def run_scope(self, run_ent):
        link = self.run_link(run_ent["id"])
        return {"run": run_ent["key"]["run_id"], "device": self.device_serial(run_ent["id"]), "build_link": link}


# ================================ case construction ================================
def make_case(ctx, rule, kind, title, key, *, given, when, then, expected, data_refs, cleanup=None, capabilities, authorization=None, factors, evidence, model_refs, scope, quals=None, limits=None, resolving=None,
              extra=None, supported_basis=True):
    """Builds one case with its separate assessments. `expected` is a list of {source, text, ...}; the sources stay separate."""
    cid = rule + "-" + d16([rule, kind, key])
    evidence = list({canon(x): x for x in evidence}.values())
    if cid in ctx.cases:                                        # a genuine duplicate: occurrences were reconciled by the caller; an identical id is never overwritten
        return cid
    exp = [dict(e) for e in expected] or [{"source": "unknown", "text": "no supported expectation: the expected result is not recorded and must be supplied by the owner or a specification",
                                           "what_would_resolve": "an explicit expected result from a specification or the owner (an expectations file), or a recorded, reviewed observation"}]
    seals = sorted({ctx.seal_of_ref(x) for x in evidence}) if evidence else []
    unsealed = [s for s in seals if s != "sealed_verified"]
    case = {"id": cid, "rule": rule, "kind": kind, "title": title, "given": given, "when": when, "then": then, "expected_results": exp, "test_data_references": data_refs,
            "cleanup": cleanup or {"source": "unknown", "text": "cleanup is not recorded: returning to the starting screen and the data state before the test are unknown", "what_would_resolve": "a recorded recovery step or an owner-supplied cleanup"},
            "required_capabilities": capabilities, "future_execution_authorization": authorization or [DEFAULT_AUTH], "evidence": evidence, "model_refs": sorted(set(model_refs)), "scope": scope,
            "qualifications": sorted(set((quals or []) + (["evidence includes input(s) that are not integrity-verified (" + ", ".join(unsealed) + "): their current digest does not verify them retrospectively"] if unsealed else []))),
            "limitations": ["a plan, not a result: the case was not executed", "a recorded outcome is not automatically correct product behaviour"] + list(limits or []),
            "resolving_evidence": list(resolving or []), "seal_basis": "sealed_only" if not unsealed else "includes_unsealed_or_unverified_seal", "execution": "not_executed", "key": key}
    if extra:
        case.update(extra)
    case["_factors"] = factors
    ctx.cases[cid] = case
    return cid


def source_set(case):
    return {e["source"] for e in case["expected_results"]}


def assess(ctx, spec, approvals, rules):
    """Priority, evidence confidence, execution risk and status: three separate assessments plus the case status. Transparent factors; weights and tables are external.
    Status meaning (kept apart on purpose):
      ready_for_review   a human can review the case: a specification-supplied expectation (owner or documented-contract derived) is attached. Open approval conditions are shown, not hidden.
      approved           an explicit approval record exists. It approves the plan and its expectation, never an execution.
      execution_readiness is always false here: no execution is authorized by a plan."""
    W = rules.get("priority_weights") or {}; TH = rules.get("priority_thresholds") or {"P1": 6, "P2": 3}
    CP = rules.get("confidence_points") or {}; CT = rules.get("confidence_thresholds") or {"high": 5, "medium": 3, "low": 1}
    RK = rules.get("execution_risk_by_capability") or {}
    for c in ctx.cases.values():
        factors = c.pop("_factors")
        present = sorted(k for k, v in factors.items() if v)
        score = sum(W.get(k, 0) for k in present)
        tier = "P1" if score >= TH.get("P1", 6) else ("P2" if score >= TH.get("P2", 3) else "P3")
        c["priority"] = {"tier": tier, "score": score, "factors": [{"factor": k, "weight": W.get(k, 0)} for k in present], "thresholds": TH, "weights_source": "external rules file" if W else "none supplied: every weight is 0",
                         "note": "priority says what to look at first; it is not evidence confidence and not execution risk"}
        for rec in spec:
            if _spec_matches(rec, c):
                e = {"source": "specification_supplied", "text": ctx.safe(rec["expected"], 400), "reference": rec["source_reference"], "record_id": rec.get("id")}
                prov = rec.get("provenance")
                if prov:
                    e.update({"derivation": prov.get("derivation"), "proposal_status": prov.get("proposal_status") or "proposed_not_owner_reviewed", "provenance": {"files": prov["_verified"], "mapping_basis": ctx.safe(prov.get("mapping_basis"), 300), "derived_by": ctx.safe(prov.get("derived_by"), 80)}})
                else:
                    e["proposal_status"] = rec.get("proposal_status") or "supplied"
                c["expected_results"] = [x for x in c["expected_results"] if x["source"] != "unknown"] + [e]
                if rec.get("cleanup"):
                    cl = {"source": "specification_supplied", "text": ctx.safe(rec["cleanup"], 300), "reference": rec.get("cleanup_reference") or rec["source_reference"], "record_id": rec.get("id"),
                          "applies_to": {"package": c["scope"].get("package"), "starting_condition": ctx.safe(rec.get("cleanup_applies_when") or "as defined by the referenced specification", 200)}}
                    if prov:
                        cl.update({"derivation": prov.get("derivation"), "proposal_status": e["proposal_status"], "provenance": e["provenance"]})
                    c["cleanup"] = cl
                rec["_used"] = rec.get("_used", 0) + 1
        srcs = source_set(c)
        best = "specification_supplied" if "specification_supplied" in srcs else ("observed" if "observed" in srcs else ("inferred" if "inferred" in srcs else "unknown"))
        pts = [("expectation_" + best, CP.get("expectation_" + best, 0))]
        pts.append(("evidence_sealed" if c["seal_basis"] == "sealed_only" else "evidence_not_sealed", CP.get("evidence_sealed", 0) if c["seal_basis"] == "sealed_only" else 0))
        links = c["scope"].get("build_links") or []
        strong = bool(links) and all(l.startswith("inferred_R4_install_token") for l in links)
        pts.append(("identity_strong_chain" if strong else "identity_not_established", CP.get("identity_strong_chain", 0) if strong else 0))
        perf = c["kind"] in ("navigation_transition", "recorded_input", "workflow_replay", "permission_state_recorded", "permission_dialog_observed", "permission_dialog_answered", "permission_configuration_change")
        pts.append(("path_performed" if perf else "path_not_performed", CP.get("path_performed", 0) if perf else 0))
        total = sum(p for _, p in pts)
        lvl = "high" if total >= CT.get("high", 5) else ("medium" if total >= CT.get("medium", 3) else ("low" if total >= CT.get("low", 1) else "none"))
        c["evidence_confidence"] = {"level": lvl, "points": total, "factors": [{"factor": k, "points": p} for k, p in pts], "note": "confidence in the evidence behind the case; separate from priority and execution risk"}
        levels = [RK.get(x, "medium") for x in c["required_capabilities"]]
        risk = "high" if "high" in levels else ("medium" if "medium" in levels else "low")
        c["execution_risk"] = {"level": risk, "factors": [{"capability": x, "risk": RK.get(x, "medium")} for x in c["required_capabilities"]], "note": "the risk of EXECUTING the case later; separate from priority and confidence; assessed from the capabilities it needs, not from any run"}
        spec_e = [e for e in c["expected_results"] if e["source"] == "specification_supplied"]
        proposal = bool(spec_e) and any(str(e.get("proposal_status", "")).startswith("proposed") for e in spec_e)
        c["expectation_sources"] = sorted(srcs)
        c["expectation_review"] = {"required": (not spec_e) or proposal,
                                   "meaning": ("no specification-supplied expectation: the expected result must be reviewed; an observed or inferred expectation is not specification-backed" if not spec_e else
                                               ("the expectation is a PROPOSAL derived from documentation or source by ME and has not been reviewed by the owner" if proposal else "a specification reference is attached; the mapping of that reference to this case can still be reviewed"))}
        review_blockers = []
        if not spec_e:
            review_blockers.append("no specification-supplied expectation (observed and inferred expectations are not specification-backed)")
        conds = []
        if c["cleanup"]["source"] == "unknown":
            conds.append("cleanup is unknown")
        if c["seal_basis"] != "sealed_only":
            conds.append("evidence is not integrity-verified (unsealed or unverified seal)")
        if any(("identity is unverified" in q or "not established" in q or "weaker" in q) for q in c["qualifications"]):
            conds.append("identity or attribution is qualified")
        if proposal:
            conds.append("the specification expectation is a proposal not yet reviewed by the owner")
        c["review_blockers"] = review_blockers
        c["approval_conditions"] = conds
        iscand = c["kind"].startswith("candidate") or c["kind"].endswith("_candidate")
        if not (srcs & set(SUPPORTED)) or (iscand and not spec_e):
            status = "candidate"
        elif review_blockers:
            status = "planned"
        else:
            status = "ready_for_review"
        c["status"] = status
        ap = next((a for a in approvals if a.get("case_id") == c["id"]), None)
        if ap is not None:
            if status == "ready_for_review" and ap.get("approved_by") and ap.get("reference"):
                c["status"] = "approved"; c["approval"] = {"approved_by": ap["approved_by"], "reference": ap["reference"], "date": ap.get("date"), "meaning": "approval of the plan and its expectation; it is not an authorization to execute"}; ap["_used"] = True
            else:
                ap["_rejected"] = ("only a case that is ready for review can be approved (this one is " + status + ")") if status != "ready_for_review" else "the approval record needs approved_by and reference"
        c["execution_readiness"] = {"authorized": False, "ready_for_execution": False,
                                    "reasons": ["no execution is authorized: an approved plan is not an authorization", "an execution needs the authorization named in future_execution_authorization"] + (["status is " + c["status"] + ", not approved"] if c["status"] != "approved" else []) + list(conds)}
    return ctx


def _spec_matches(rec, c):
    if rec.get("case_id"):
        return rec["case_id"] == c["id"]
    m = rec.get("match") or {}
    if not m:
        return False
    return all(c.get(k, c.get("scope", {}).get(k)) == v or (k == "category" and c.get("category") == v) or (k == "package" and c.get("scope", {}).get("package") == v) for k, v in m.items())


def note_cleanup(ctx, v):
    """Cleanup from an existing relationship note (me.workflow-relationship-note/1): only a later, undo-named record of the SAME package whose workflow file exists, listed after the case's own workflow and run in the note's order."""
    pats = ctx.rules.get("cleanup_record_name_patterns") or []
    for note in getattr(ctx, "notes", []):
        order = note["doc"].get("order") or []
        idx = next((i for i, o in enumerate(order) if o.get("id") == v.get("id") and o.get("run") == (v.get("source") or {}).get("run")), None)
        if idx is None or not pats or not note["doc"].get("observed_final_condition"):
            continue
        undo = [o for o in order[idx + 1:] if any(re.search(p, o.get("record", "")) for p in pats)]
        steps, refs, ok = [], [], bool(undo)
        for o in undo:
            wp = os.path.join(note["dir"], o.get("record", ""), "workflow.json")
            wd = M.read_json(wp) if os.path.isfile(wp) else None
            if not wd or wd.get("package") != v.get("package") or (wd.get("source") or {}).get("run") != o.get("run"):
                ok = False; break
            refs.append(ctx.own_ref(os.path.relpath(wp, ctx.root), "json:/"))
            steps.append(f"{o['record']} (run {o['run']}, actions {', '.join(o.get('actions') or [])}): {ctx.safe(o.get('does'), 100)}")
        if not ok:
            continue
        refs.append(ctx.own_ref(note["rel"], "json:/order"))
        start = (note["doc"].get("starting_conditions") or {}).get("pre_existing")
        return {"source": "observed", "rule": "QC3: the undo records the existing relationship note lists after this workflow",
                "text": "perform the recorded undo sequence, then compare with the recorded final condition: " + "; ".join(steps) + f"; recorded final condition: {ctx.safe(note['doc'].get('observed_final_condition'), 260)}",
                "applies_to": {"package": v.get("package"), "workflow": v.get("id"), "source_runs": sorted({o.get("run") for o in undo} | {(v.get("source") or {}).get("run")}),
                               "starting_condition": ctx.safe(start, 240) if start else "the note records no starting condition"},
                "evidence": refs,
                "limitations": ["recorded once, in separate sessions that the note says are not joined into one sequence", "the final condition is partly image-only evidence in the note's own words; storage and server-side state are not recorded",
                                "the note does not state the device or build of the undo sessions beyond package and run names", "valid only from the recorded starting condition; navigation recovery is not assumed to undo a persistent change", "no typing is replayed"]}
    return None


def overlaps(ctx):
    """Cases that cover the same performed action under another rule (a typed action is a Q1 transition and a Q2 recorded input; a workflow step is also a Q1 transition). Visible, so the sum of cases is never read as unique features."""
    by_tok = {}
    for cid, toks in ctx.tokens.items():
        for t in toks:
            by_tok.setdefault(t, set()).add(cid)
    for cid, c in ctx.cases.items():
        others = sorted({o for t in ctx.tokens.get(cid, ()) for o in by_tok.get(t, ()) if o != cid and ctx.cases[o]["rule"] != c["rule"]})   # only across rules: two Q1 cases of one control (for example opposite toggles) are distinct cases, not duplicates
        c["also_covered_by"] = [{"id": o, "rule": ctx.cases[o]["rule"], "kind": ctx.cases[o]["kind"]} for o in others]


def gap(ctx, area, statement, evidence=None, model_refs=None, resolving=None, extra=None):
    g = {"area": area, "statement": statement, "evidence": evidence or [], "model_refs": sorted(set(model_refs or [])), "resolving_evidence": resolving or [], "meaning": "not planned or not supported here; absence of evidence is not evidence of absence and not a statement that the area is covered"}
    if extra:
        g.update(extra)
    g["id"] = "QG:" + d16([area, statement, g["model_refs"]])
    ctx.gaps[g["id"]] = g
    return g["id"]


# ================================ Q1: transitions and untested candidate actions ================================
def _state_doc(ctx, st):
    for ref in st["evidence"]:
        v, s = ctx.source(ref)
        if s == "resolved" and isinstance(v, dict) and v.get("schema") == "me.state/2":
            return v, ref
    return None, None


def _act_short(a):
    return (a or "").split(".")[-1]


def _epoch(ts):
    try:
        return datetime.datetime.strptime(ts, "%Y-%m-%dT%H:%M:%S%z").timestamp()
    except (TypeError, ValueError):
        return None


FP_LAYERS = ("l1", "l2", "l3", "viewport", "order", "content_outside")


def run_data(ctx, run_ent):
    """Read-only, cached access to a run's capture documents, action records and transition records (existing files in the run directory, nothing is run or protected)."""
    rid = run_ent["id"]
    if rid in ctx.rundata:
        return ctx.rundata[rid]
    rd = {"dir": ctx.run_dir(run_ent), "actions": {}, "caps": [], "trans": {}}
    base = os.path.join(ctx.root, rd["dir"]) if rd["dir"] else None
    if base and os.path.isdir(base):
        try:
            with open(os.path.join(base, "actions", "actions.jsonl"), encoding="utf-8") as f:
                for l in f:
                    if l.strip():
                        x = json.loads(l); rd["actions"][x.get("id")] = x
        except (OSError, ValueError):
            pass
        cd = os.path.join(base, "captures")
        if os.path.isdir(cd):
            for n in sorted(os.listdir(cd)):
                if n.endswith(".json"):
                    try:
                        doc = M.read_json(os.path.join(cd, n)); ep = _epoch(doc.get("ts"))
                        if ep is not None:
                            rd["caps"].append((ep, doc.get("id") or n[:-5], os.path.join(rd["dir"], "captures", n), doc))
                    except (OSError, ValueError):
                        pass
            rd["caps"].sort(key=lambda c: (c[0], c[1]))
        td = os.path.join(base, "transitions")
        if os.path.isdir(td):
            for n in sorted(os.listdir(td)):
                try:
                    t = M.read_json(os.path.join(td, n)); rd["trans"][(t.get("action") or {}).get("action_id")] = (t, os.path.join(rd["dir"], "transitions", n))
                except (OSError, ValueError):
                    pass
    ctx.rundata[rid] = rd
    return rd


def _texts(doc):
    out = {}
    for e in doc.get("elements") or []:
        if e.get("editable"):
            continue
        t = (e.get("text") or e.get("desc") or "").strip()
        if t:
            out[t] = out.get(t, 0) + 1
    return out


def visible_change(ctx, run_ent, aid):
    """The visible effect of one action between the nearest captures before and after it (by time). Control and text labels only; editable fields are never read; this is separate from the explorer's state-family outcome."""
    rd = run_data(ctx, run_ent); a = rd["actions"].get(aid)
    if not a or not rd["caps"]:
        return {"status": "not_determinable", "reason": "no action record or no captures with timestamps in the run directory"}
    t0 = a.get("t_start") if isinstance(a.get("t_start"), (int, float)) else _epoch(a.get("t"))
    t1 = a.get("t_end") if isinstance(a.get("t_end"), (int, float)) else t0
    if t0 is None:
        return {"status": "not_determinable", "reason": "the action has no usable time"}
    amb = [c for c in rd["caps"] if int(t0) <= c[0] <= int(t1)]
    if amb:
        return {"status": "not_determinable", "reason": f"capture timestamps have one-second resolution and capture {amb[0][1]} falls in the same second as the action, so its order relative to the action is not established"}
    bef = [c for c in rd["caps"] if c[0] < int(t0)]; aft = [c for c in rd["caps"] if c[0] > int(t1)]
    if not bef or not aft:
        return {"status": "not_determinable", "reason": "no capture before and after the action by time"}
    b, f = bef[-1], aft[0]
    between = 0
    for oid, o in rd["actions"].items():
        if oid == aid:
            continue
        ot = o.get("t_start") if isinstance(o.get("t_start"), (int, float)) else _epoch(o.get("t"))
        if ot is not None and b[0] <= ot <= f[0] + 1:
            between += 1
    if between and b[1] != f[1]:
        return {"status": "not_determinable", "reason": f"{between} other action(s) of the run happened between the nearest captures ({b[1]} and {f[1]}), so a difference cannot be attributed to this action"}
    if b[1] == f[1]:
        return {"status": "same_capture", "before_capture": b[1], "after_capture": f[1], "signature": None, "refs": [b[2]]}
    fb, ff = b[3].get("fingerprints") or {}, f[3].get("fingerprints") or {}
    layers = [k for k in FP_LAYERS if fb.get(k) != ff.get(k)]
    tb, tf = _texts(b[3]), _texts(f[3])
    rem = sorted(k for k in tb if tb[k] > tf.get(k, 0)); add = sorted(k for k in tf if tf[k] > tb.get(k, 0))
    def short(xs):
        return [ctx.safe(x, 40) for x in xs if len(x) <= 40][:5]
    return {"status": "changed" if (layers or rem or add) else "no_difference_found", "before_capture": b[1], "after_capture": f[1], "layers_changed": layers, "texts_removed": len(rem), "texts_added": len(add),
            "removed_short_labels": short(rem), "added_short_labels": short(add), "signature": [fb.get("l1"), fb.get("l2"), fb.get("l3"), ff.get("l1"), ff.get("l2"), ff.get("l3")], "refs": [b[2], f[2]]}


def _vis_summary(v):
    if v["status"] == "changed":
        return f"between captures {v['before_capture']} and {v['after_capture']} the visible texts changed ({v['texts_removed']} removed, {v['texts_added']} added" + (f"; control/text labels {v['removed_short_labels']} replaced by {v['added_short_labels']}" if v["removed_short_labels"] or v["added_short_labels"] else "") + f"; fingerprint layers differing: {', '.join(v['layers_changed']) or 'none'})"
    if v["status"] == "no_difference_found":
        return f"between captures {v['before_capture']} and {v['after_capture']} no difference was found in the visible texts or fingerprint layers (this covers visible texts only)"
    if v["status"] == "same_capture":
        return f"the nearest captures before and after the action are the same capture ({v['before_capture']}): no visible comparison is possible"
    return "no visible comparison is possible (" + v.get("reason", "") + ")"


def _vis_title(v):
    if v["status"] == "changed" and (v["removed_short_labels"] or v["added_short_labels"]):
        return f" [visible text: {v['removed_short_labels']} -> {v['added_short_labels']}]"
    if v["status"] == "changed":
        return " [visible change recorded]"
    if v["status"] == "same_capture":
        return " [no visible comparison possible]"
    return ""


def _workflow_postconditions(ctx, aid):
    out = []
    for wid in ctx.wf_of_action.get(aid, []):
        w = ctx.ents[wid]
        for ref in w["evidence"]:
            v, st = ctx.source(ref)
            if st == "resolved" and isinstance(v, dict):
                post = v.get("postconditions") or {}
                step = next((r["claim"].get("step") for r in ctx.rel_by_type.get("workflow_has_action", []) if r["from"] == wid and r["to"] == aid), None)
                out.append({"workflow": w["attributes"].get("name"), "step": step, "workflow_final_expect_texts": [ctx.safe(t, 60) for t in (post.get("expect_texts") or [])[:5]],
                            "meaning": "postconditions of the WHOLE recorded sequence at its final screen, not of this step"})
                break
    return out


def _storage_evidence(ctx, aid):
    out = []
    for did in ctx.storage_change.get(aid, []):
        d = ctx.ents[did]; counts = None
        for ref in d["evidence"]:
            v, st = ctx.source(ref)
            if st == "resolved" and isinstance(v, dict):
                counts = v.get("counts"); break
        out.append({"diff": d["label"], "association": "declared_reference", "causation": "not_established", "counts": counts, "meaning": "the diff declares this action as one of its references; it compares two snapshots across a window and does not show this action changed storage"})
    return out


def rule_q1(ctx):
    groups = {}
    occ_meta = {}
    for a in sorted(ctx.by_type.get("action", []), key=lambda x: x["id"]):
        fs, ts = ctx.rel_from.get(a["id"]), ctx.rel_to.get(a["id"])
        run_id = ctx.action_run.get(a["id"])
        if not fs or not run_id:
            ctx.counters["actions_without_from_state"] = ctx.counters.get("actions_without_from_state", 0) + 1
            continue
        st_from, st_to, run = ctx.ents[fs], ctx.ents.get(ts), ctx.ents[run_id]
        o = ctx.exec_obs.get(a["id"]); outcome = (o["value"] or {}).get("outcome") if o else None
        at = a["attributes"]
        vis = visible_change(ctx, run, a["key"]["action"])
        occ_meta[a["id"]] = vis
        key = [st_from["attributes"].get("package"), ctx.device_serial(run_id), st_from["attributes"].get("family"), at.get("type"), at.get("element_key"), outcome, st_to["attributes"].get("family") if st_to else None, vis.get("signature")]
        groups.setdefault(d16(key), {"key": key, "occ": []})["occ"].append((a, st_from, st_to, run, outcome))
    ctx.performed = set()
    # inverse recorded actions inside one run: the same control whose visible effect reversed this one (an observed reversal, bound to that run)
    by_run_ctrl = {}
    for gk, g in groups.items():
        for (a, sf_, st_, run_, oc_) in g["occ"]:
            by_run_ctrl.setdefault((run_["id"], a["attributes"].get("element_key")), []).append((a, occ_meta[a["id"]]))
    def inverse_of(a, run_):
        mine = occ_meta[a["id"]].get("signature")
        if not mine or mine[:3] == mine[3:]:
            return None
        for (b, vb) in by_run_ctrl.get((run_["id"], a["attributes"].get("element_key")), []):
            sb = vb.get("signature")
            if b["id"] != a["id"] and sb and sb[:3] == mine[3:] and sb[3:] == mine[:3]:
                return b
        return None
    for g in sorted(groups.values(), key=lambda x: canon(x["key"])):
        pkg, serial, fam, typ, ekey, outcome, tofam, sig = g["key"]
        a0, sf, stt, run0, _ = g["occ"][0]
        sdoc, sref = _state_doc(ctx, sf)
        act = _act_short(sf["attributes"].get("activity")); dact = _act_short(stt["attributes"].get("activity")) if stt else None
        label = ctx.safe(a0["attributes"].get("element_label") or ("(label not copied)" if typ in ("input", "type") else "(unlabelled control)"), 60)
        cls = (a0["attributes"].get("element_class") or "control").split(".")[-1]
        vis0 = occ_meta[a0["id"]]
        ev = []
        for (a, f_, t_, r_, oc) in g["occ"][:6]:
            for ref in a["evidence"][:1] + f_["evidence"][:1]:
                ev.append(ctx.own_ref(ctx.evs[ref["e"]]["file"], ref["loc"]))
            for rel in (occ_meta[a["id"]].get("refs") or []):
                ev.append(ctx.own_ref(rel, "json:/"))
            tr_ = run_data(ctx, r_)["trans"].get(a["key"]["action"])
            if tr_:
                ev.append(ctx.own_ref(tr_[1], "json:/"))
        scopes = [ctx.run_scope(x[3]) for x in g["occ"]]
        links = sorted({s["build_link"] for s in scopes})
        # the layers, kept apart (explorer family classification, visible change, workflow postconditions, storage association, expected behaviour)
        per_occ, notes, wf, stg = [], [], [], []
        for (a, f_, t_, r_, oc) in g["occ"][:6]:
            v = occ_meta[a["id"]]
            per_occ.append({"run": r_["key"]["run_id"], "action": a["key"]["action"], **{k: v[k] for k in v if k not in ("signature", "refs")}})
            rec = run_data(ctx, r_)["actions"].get(a["key"]["action"]) or {}
            tr_ = run_data(ctx, r_)["trans"].get(a["key"]["action"])
            n = {"run": r_["key"]["run_id"], "action": a["key"]["action"], "explorer_reason": ctx.safe(rec.get("reason") or "", 120) or None}
            if tr_:
                t = tr_[0]; n.update({"transition_record_comparison": (t.get("comparison") or {}).get("class"), "transition_from_capture": t.get("from_capture"), "transition_to_capture": t.get("to_capture"), "transition_compares_a_capture_with_itself": t.get("from_capture") == t.get("to_capture")})
            if v.get("status") == "changed" and re.search(r"(?i)did not change|ineffective|no change", rec.get("reason") or ""):
                n["conflict"] = "the explorer's own reason says the screen did not change, but the nearest captures show a visible text difference: the explorer's classification and the captures disagree, both are kept"
            notes.append(n); wf += _workflow_postconditions(ctx, a["id"]); stg += _storage_evidence(ctx, a["id"])
        selfcmp = any(n.get("transition_compares_a_capture_with_itself") for n in notes)
        semantics = {"explorer_state_family": {"from_family": fam, "to_family": tofam, "same_family": True if outcome == "no_change" else ((fam == tofam) if tofam else None), "same_family_basis": ("implied by the explorer outcome no_change: the record has no destination state" if outcome == "no_change" else "compared family identifiers"), "explorer_outcome": outcome,
                                               "meaning": "the explorer's structural classification of the screen family after the action; it is not a statement that nothing changed visibly or in storage"},
                     "visible_change": per_occ, "explorer_action_notes": notes, "recorded_workflow_postconditions": wf or "no workflow records this action", "storage_evidence": stg or "no storage diff references this action",
                     "expected_application_behaviour": "unknown unless a specification-supplied expectation is attached"}
        vs = "; ".join(_vis_summary(x) for x in [vis0])
        factors = {"path_performed": True, "form_input": typ in ("input", "type"), "network_dependent": any(a["id"] in ctx.timing for a, *_ in g["occ"]), "storage_change": any(a["id"] in ctx.storage_change for a, *_ in g["occ"]),
                   "auth_or_session": any(w for a, *_ in g["occ"] for w in ctx.wf_of_action.get(a["id"], [])), "linked_concern_hypothesis": bool(ctx.hyp.get((pkg, sf["attributes"].get("activity")))),
                   "error_or_empty_signal": False, "permission_dependent": False}
        caps = ["navigation"] + (["type_input"] if typ in ("input", "type") else []) + (["persistent_change"] if factors["storage_change"] else [])
        hyp_ids = ctx.hyp.get((pkg, sf["attributes"].get("activity")), [])
        cleanup = None
        for (a, f_, t_, r_, oc) in g["occ"]:
            inv = inverse_of(a, r_)
            if inv is not None:
                vb = occ_meta[inv["id"]]
                cleanup = {"source": "observed", "rule": "QC1: an inverse recorded action of the same control in the same run",
                           "text": f"perform the same control again as run {r_['key']['run_id']} action {inv['key']['action']} did: it returned the visible screen condition to the one recorded before action {a['key']['action']} (captures {occ_meta[a['id']]['before_capture']} and {vb['after_capture']} have the same fingerprint layers)",
                           "applies_to": {"package": pkg, "device": serial, "run": r_["key"]["run_id"], "starting_condition": f"the visible screen condition of capture {occ_meta[a['id']]['before_capture']}"},
                           "evidence": [ctx.own_ref(ctx.evs[x["e"]]["file"], x["loc"]) for x in inv["evidence"][:1]] + [ctx.own_ref(rel, "json:/") for rel in (vb.get("refs") or [])],
                           "limitations": ["only the visible screen condition is shown to be restored: storage and server-side state are not shown to be restored", "recorded once in one run; it does not apply to another build, device or starting condition",
                                           "navigation recovery (for example Back) is not treated as undoing a persistent change", "no typing is replayed"]}
                break
        quals = []
        if not all(l.startswith("inferred_R4_install_token") for l in links):
            quals.append("build identity of the observing run(s) is not established by a strong chain (" + ", ".join(links) + ")")
        cid1 = make_case(ctx, "Q1", "navigation_transition", f"From the {act} screen, {typ} '{label}' ({cls}): explorer outcome {outcome}" + (" (same screen family)" if (tofam and tofam == fam) or outcome == "no_change" else "") + _vis_title(vis0),
                  g["key"], given=[f"the application {pkg} is on the {act} screen (screen family {fam[:8] if fam else 'unknown'}) as recorded in state {sf['key']['state']} of run {sf['key']['run']}", "the application and device state before the test are as in the recorded run (not otherwise recorded)"],
                  when=[f"{typ} the control '{label}' ({cls})"],
                  then=[f"the explorer classified the result as '{outcome}'" + (f" (the {dact} screen, screen family {tofam[:8]})" if tofam else " with no new screen recorded"), "visible change: " + vs,
                        "expected application behaviour is not recorded as an expectation (unknown unless a specification is supplied)"],
                  expected=[{"source": "observed", "text": f"explorer outcome '{outcome}' (a state-family classification) and visible change: {vs}", "premises": [f"{len(g['occ'])} recorded occurrence(s) in {len({x[3]['id'] for x in g['occ']})} run(s)"],
                             "note": "a recorded structural classification and recorded visible texts, not a specification and not a statement about storage or about behaviour not captured"}],
                  data_refs=["no test data: the control is operated without typed values" if typ not in ("input", "type") else "a synthetic marker value or an account reference as defined for the test (never a stored credential)"],
                  cleanup=cleanup, capabilities=caps, factors=factors, evidence=ev, model_refs=[sf["id"]] + [a["id"] for a, *_ in g["occ"][:6]], scope={"package": pkg, "device": serial, "runs": sorted({s["run"] for s in scopes}), "build_links": links, "occurrences": len(g["occ"])},
                  quals=quals, limits=["occurrences from several runs on one device are reconciled only when package, device, starting screen family, control, explorer outcome, destination and the visible before/after fingerprint layers are identical"] +
                  (["the transition record compares a capture with itself, so its comparison class cannot show a change"] if selfcmp else []), resolving=[],
                  extra={"category": None, "linked_review_inputs": ({"phase13_hypotheses": hyp_ids, "meaning": "qualified review input only: a hypothesis raises care, it is not evidence of a vulnerability"} if hyp_ids else None), "outcome_semantics": semantics})
        ctx.tokens.setdefault(cid1, set()).update([("ctrl", pkg, serial, fam, typ, ekey)] + [("act", a["id"]) for a, *_ in g["occ"]])
        ctx.performed.add((pkg, serial, fam, typ, ekey))
    # untested candidate actions (pending) and excluded (skipped) actions
    pend, skipped = {}, {}
    for st in sorted(ctx.by_type.get("state", []), key=lambda x: x["id"]):
        doc, sref = _state_doc(ctx, st)
        if not doc:
            continue
        run = ctx.ents.get(eid_run(ctx, st)); serial = ctx.device_serial(run["id"]) if run else None
        for a in doc.get("actions") or []:
            k = (st["attributes"].get("package"), serial, st["attributes"].get("family"), a.get("type"), a.get("key"))
            if a.get("status") == "pending":
                if k in ctx.performed:
                    ctx.counters["pending_but_performed_in_another_run"] = ctx.counters.get("pending_but_performed_in_another_run", 0) + 1
                    continue
                pend.setdefault(k, []).append((st, a, sref))
            elif a.get("status") == "skipped":
                skipped.setdefault((st["attributes"].get("package"), serial), []).append(a)
    for k, occ in sorted(pend.items(), key=lambda x: canon(x[0])):
        pkg, serial, fam, typ, ekey = k
        st, a, sref = occ[0]
        label = ctx.safe(a.get("label") or "(unlabelled control)", 60) if typ not in ("input", "type") else "(label not copied)"
        cls = ((a.get("el") or {}).get("class") or "control").split(".")[-1]
        act = _act_short(st["attributes"].get("activity"))
        make_case(ctx, "Q1", "candidate_untested_action", f"Candidate: from the {act} screen, {typ} '{label}' ({cls}) was offered but not performed in the recorded evidence",
                  k, given=[f"the application {pkg} is on the {act} screen (screen family {fam[:8] if fam else 'unknown'})"], when=[f"{typ} the control '{label}' ({cls})"],
                  then=["the expected result is unknown: the action was not performed in the recorded evidence"], expected=[], data_refs=["to be defined by the test author (no value recorded)"], capabilities=["navigation"] + (["type_input"] if typ in ("input", "type") else []),
                  factors={"candidate_untested": True, "linked_concern_hypothesis": bool(ctx.hyp.get((pkg, st["attributes"].get("activity"))))}, evidence=[ctx.own_ref(ctx.evs[sref["e"]]["file"], sref["loc"])], model_refs=[st["id"]],
                  scope={"package": pkg, "device": serial, "runs": sorted({o[0]["key"]["run"] for o in occ}), "build_links": [], "occurrences": len(occ)}, quals=["an untested candidate: it was never performed, so nothing about its outcome is recorded"],
                  limits=["an offered but unperformed action: absence of a recorded result is not a result"], resolving=["performing the action in an authorized run, or an expected result supplied by the owner"], extra={"category": None, "linked_review_inputs": None})
    for (pkg, serial), acts in sorted(skipped.items(), key=lambda x: canon(x[0])):
        reasons = {}
        for a in acts:
            r = ctx.safe(a.get("reason") or "no reason recorded", 90); reasons[r] = reasons.get(r, 0) + 1
        gap(ctx, "excluded actions", f"{len(acts)} offered actions of {pkg} on {serial} were skipped (excluded by policy or safety, or unsupported); they are not planned as cases", [], [], ["a policy that permits them, or an owner decision"],
            {"counts": {"skipped": len(acts)}, "top_reasons": dict(sorted(reasons.items(), key=lambda kv: -kv[1])[:5])})


def eid_run_id(run_id):
    return M.eid("run", {"run_id": run_id})


def eid_run(ctx, st):
    return M.eid("run", {"run_id": st["key"]["run"]})


# ================================ Q2: forms and validation ================================
def rule_q2(ctx):
    cats = ctx.rules.get("input_categories") or []
    forms = {}
    for st in sorted(ctx.by_type.get("state", []), key=lambda x: x["id"]):
        doc, sref = _state_doc(ctx, st)
        if not doc:
            continue
        run = ctx.ents.get(eid_run(ctx, st))
        if not run:
            continue
        serial = ctx.device_serial(run["id"]); pkg = st["attributes"].get("package"); fam = st["attributes"].get("family")
        inputs = {}
        rd = ctx.run_dir(run)
        if rd and os.path.isfile(os.path.join(ctx.root, rd, "traversal.json")):
            t = M.read_json(os.path.join(ctx.root, rd, "traversal.json"))
            for i in t.get("inputs") or []:
                inputs[i.get("action")] = i
        for el in doc.get("elements") or []:
            if not el.get("editable"):
                continue
            fk = [pkg, serial, fam, el.get("class"), el.get("desc") or el.get("resource_id")]                  # never the label or text of an editable field: it can hold what was typed
            f = forms.setdefault(d16(fk), {"fk": fk, "els": [], "sts": [], "acts": []})
            f["els"].append(el); f["sts"].append((st, sref, run))
        for a in doc.get("actions") or []:
            if a.get("type") in ("input", "type") and a.get("status") == "done":
                el = a.get("el") or {}
                fk = [pkg, serial, fam, el.get("class"), el.get("desc") or el.get("resource_id")]
                forms.setdefault(d16(fk), {"fk": fk, "els": [], "sts": [], "acts": []})["acts"].append((a, st, sref, run, inputs.get(a.get("aid"))))
    for f in sorted(forms.values(), key=lambda x: canon(x["fk"])):
        pkg, serial, fam, cls, ident = f["fk"]
        if not f["sts"]:
            continue
        st, sref, run = f["sts"][0]; el = f["els"][0]
        short = (cls or "field").split(".")[-1]
        label = ctx.safe(el.get("desc") or (el.get("resource_id") or "").split("/")[-1] or "(unlabelled field)", 50)
        secret = ctx.secret_field(el.get("label"), el.get("desc"), el.get("resource_id"))
        act = _act_short(st["attributes"].get("activity"))
        own = [ctx.own_ref(ctx.evs[sref["e"]]["file"], sref["loc"])]
        base_f = {"form_input": True, "linked_concern_hypothesis": bool(ctx.hyp.get((pkg, st["attributes"].get("activity"))))}
        scope = {"package": pkg, "device": serial, "runs": sorted({x[2]["key"]["run_id"] for x in f["sts"]}), "build_links": sorted({ctx.run_link(x[2]["id"]) for x in f["sts"]}), "occurrences": len(f["sts"])}
        quals = ["build identity of the observing run(s) is not established by a strong chain"] if not all(l.startswith("inferred_R4_install_token") for l in scope["build_links"]) else []
        # observed: recorded inputs and their outcomes
        seen = set()
        for (a, st_, sref_, run_, inp) in f["acts"]:
            ok = (a.get("outcome"), a.get("effect"))
            if ok in seen:
                continue
            seen.add(ok)
            dref = ("the account reference " + str(inp.get("account")) + " (rule " + str(inp.get("rule")) + "; the value is never stored)") if inp and inp.get("account") else ("a synthetic marker as typed by the recorded run (rule " + str((inp or {}).get("rule")) + "; the value is not stored)")
            cid2 = make_case(ctx, "Q2", "recorded_input", f"On the {act} screen, enter a value in the {short} '{label}': recorded outcome {a.get('outcome')} ({a.get('effect')})",
                      f["fk"] + ["recorded", a.get("outcome"), a.get("effect")], given=[f"the application {pkg} shows the {act} screen with the editable field '{label}' ({short})"], when=[f"type a value into '{label}' (data: {dref})"],
                      then=[f"the recorded outcome was '{a.get('outcome')}' with effect '{a.get('effect')}'"], expected=[{"source": "observed", "text": f"recorded outcome '{a.get('outcome')}' with effect '{a.get('effect')}'", "premises": ["a recorded input action of a performed run"], "note": "a recorded outcome, not a specification; whether the value was valid is not recorded"}],
                      data_refs=[dref], capabilities=["navigation", "type_input"] + (["account_use"] if inp and inp.get("account") else []), factors=dict(base_f, path_performed=True, auth_or_session=bool(inp and inp.get("account"))),
                      evidence=own + [ctx.own_ref(ctx.evs[sref_["e"]]["file"], sref_["loc"])], model_refs=[st_["id"]], scope=scope, quals=quals, limits=["the typed value is not recorded (redacted at collection); a secret field is never reproduced"] + (["the field matches a secret-field pattern: use a synthetic marker, never a real credential"] if secret else []),
                      resolving=[], authorization=[DEFAULT_AUTH] + (["an approved test account and its scoped account policy (reference only)"] if inp and inp.get("account") else []), extra={"category": None, "linked_review_inputs": None})
            ctx.tokens.setdefault(cid2, set()).add(("ctrl", pkg, serial, fam, a.get("type"), a.get("key")))
        for c in cats:
            make_case(ctx, "Q2", "form_input_candidate", f"Candidate: on the {act} screen, enter a '{c['label']}' value in the {short} '{label}'", f["fk"] + ["candidate", c["id"]],
                      given=[f"the application {pkg} shows the {act} screen with the editable field '{label}' ({short})"], when=[f"enter a value of the category '{c['label']}' ({c['description']}) into '{label}' and submit if the screen offers a submit control"],
                      then=["the expected result is unknown: the application's validation behaviour for this category is not recorded"], expected=[], data_refs=["a synthetic value of this category chosen by the test author (never a real credential)" + ("; the field matches a secret-field pattern" if secret else "")],
                      capabilities=["navigation", "type_input"], factors=dict(base_f, candidate_untested=True), evidence=own, model_refs=[st["id"]], scope=scope, quals=quals + ["a generic category candidate: nothing about the application's validation was observed"],
                      limits=["a generic input category is a candidate idea, not an observation of this application"], resolving=["an expected validation result from a specification or the owner"], extra={"category": c["id"], "linked_review_inputs": None})
    # editable fields never exercised
    for f in forms.values():
        if f["sts"] and not f["acts"]:
            gap(ctx, "forms not exercised", f"the editable field {f['fk'][3] and f['fk'][3].split('.')[-1]} '{ctx.safe(f['els'][0].get('desc') or '(unlabelled)', 40)}' of {f['fk'][0]} was never typed into in the recorded evidence: validation behaviour is unobserved", [], [f["sts"][0][0]["id"]], ["an authorized run that exercises the field"])


# ================================ Q3: authentication and session ================================
def rule_q3(ctx):
    pkgs_with_wf = set()
    for w in sorted(ctx.by_type.get("workflow", []), key=lambda x: x["id"]):
        v, sref = None, None
        for ref in w["evidence"]:
            vv, st = ctx.source(ref)
            if st == "resolved" and isinstance(vv, dict):
                v, sref = vv, ref; break
        if not v:
            continue
        pkg = v.get("package"); pkgs_with_wf.add(pkg)
        pre, post, steps = v.get("preconditions") or {}, v.get("postconditions") or {}, v.get("steps") or []
        acct = v.get("account") or {}
        gates = v.get("auth_gates") or []
        auth_kind = v.get("kind") in ("login", "logout", "registration", "password_reset", "session_expiry", "auth_failure", "navigation_gate") or bool(gates)
        texts = [ctx.safe(t, 80) for t in post.get("expect_texts") or []]; absent = [ctx.safe(t, 80) for t in post.get("expect_absent") or []]
        own = [ctx.own_ref(ctx.evs[sref["e"]]["file"], sref["loc"])]
        step_txt = []
        for s in steps:
            lab = "(label not copied)" if s.get("type") in ("input", "type") else ctx.safe((s.get("element") or {}).get("label") or (s.get("element") or {}).get("desc") or "(unlabelled control)", 50)
            step_txt.append(f"{s.get('type')} '{lab}'")
        run_ent = ctx.ents.get(eid_run_id((v.get("source") or {}).get("run")))
        wlinks = [ctx.run_link(run_ent["id"])] if run_ent else []
        wstrong = bool(wlinks) and all(l.startswith("inferred_R4_install_token") for l in wlinks)
        quals = ["the workflow record is not integrity-verified" if sref and ctx.evs[sref["e"]]["seal"]["state"] != "sealed_verified" else None,
                 None if wstrong else "build identity of the source run is not established by a strong chain (" + (", ".join(wlinks) if wlinks else "the source run is not in the model") + ")"]
        quals = [q for q in quals if q]
        wcleanup = note_cleanup(ctx, v)
        expected = [{"source": "observed", "text": "the recorded final screen showed: " + ("; ".join(texts) or "(no text recorded)") + ("; and did not show: " + "; ".join(absent) if absent else "") + f"; recorded authentication state: {(post.get('auth_state') or {}).get('state', 'unknown')}",
                     "observed_texts": texts, "observed_absent_texts": absent, "premises": ["postconditions annotated after inspecting the recorded final screen (Phase 8) and checked against its hierarchy"], "note": "a recorded outcome, not a specification"}]
        cid3 = make_case(ctx, "Q3", "workflow_replay", f"Workflow '{ctx.safe(w['attributes'].get('name'), 60)}' ({v.get('kind')}): repeat the {len(steps)} recorded step(s)", [w["id"]],
                  given=[f"the application {pkg} is on screen family {str(pre.get('family'))[:8]} ({_act_short(pre.get('activity'))}) with authentication state {(pre.get('auth_state') or {}).get('state', 'unknown') if isinstance(pre.get('auth_state'), dict) else pre.get('auth_state', 'unknown')}", "an approved test account is available by reference (never a credential value)"],
                  when=step_txt, then=["the final screen matches the recorded postconditions (see the expected result and its source)"], expected=expected,
                  data_refs=[f"account reference {acct.get('ref')} (approved: {acct.get('approved')}); typed values are synthetic markers or references"], capabilities=["navigation", "type_input", "account_use"] + (["persistent_change"] if v.get("kind") in ("registration", "business_flow") else []),
                  factors={"path_performed": True, "auth_or_session": auth_kind, "form_input": any(s.get("type") in ("input", "type") for s in steps), "linked_concern_hypothesis": False},
                  evidence=own, model_refs=[w["id"]], scope={"package": pkg, "device": ctx.device_serial(run_ent["id"]) if run_ent else None, "runs": [(v.get("source") or {}).get("run")], "build_links": wlinks, "occurrences": 1}, quals=quals, cleanup=wcleanup,
                  limits=["a workflow records one sequence performed once; it says nothing about untested screens and actions", "gates are inferred by the workflow phase from screen signals"],
                  resolving=[], authorization=[DEFAULT_AUTH, "an approved test account and its scoped account policy: credentials are supplied by environment reference at execution and never stored in a plan"], extra={"category": v.get("kind"), "linked_review_inputs": None})
        ctx.tokens.setdefault(cid3, set()).update(("act", r["to"]) for r in ctx.rel_by_type.get("workflow_has_action", []) if r["from"] == w["id"])
    for p in sorted({ctx.ents[e["key"]["build"]]["key"]["package"] for e in ctx.by_type.get("component", [])} - pkgs_with_wf):
        gap(ctx, "authentication and session", f"no workflow evidence was supplied for {p}: authentication and session cases were not planned", [], [], ["recorded workflows across the application's login and gated screens"])


# ================================ Q4: permission-dependent (qualified Phase 13 S4 input) ================================
def rule_q4(ctx):
    if not ctx.surface:
        gap(ctx, "permission-dependent", "no surface report was supplied: permission-dependent cases were not planned", [], [], ["a Phase 13 surface report with S4 facts (qualified review input)"])
        return
    evmap = {e["id"]: e for e in ctx.surface["evidence"]}
    facts = [r for r in ctx.surface["surface-items"] if r["rule"] == "S4"]
    if not facts:
        rn = (ctx.surface["header"]["counts"].get("rule_notes") or {})
        gap(ctx, "permission-dependent", f"the surface report holds no S4 permission facts (it read {rn.get('S4_permission_records_read', 0)} permission records, {rn.get('S4_sensitive_or_dangerous_among_them', 0)} of them sensitive or dangerous; permission operation records are not part of the Phase 12 model, so a surface report carries them only when they are supplied with --permission-event): permission-dependent cases were not planned. This is missing input, not evidence that the application has no permission-dependent functionality",
            [], [], ["a surface report built with the existing --permission-event pathway over the historical permission operation records, or permission inventories with sensitive or dangerous permissions"])
        return
    groups = {}
    for r in facts:
        f = r["facts"]; pk = r["identity_scope"].get("package"); dv = (r["identity_scope"].get("device") or "").split()[-1]
        perm = f.get("permission")
        groups.setdefault((pk, dv, perm), []).append(r)
    absent = [r for r in facts if r["facts"].get("event") == "prompt_absent_at_inspection"]
    for (pk, dv), n in sorted({(r["identity_scope"].get("package"), (r["identity_scope"].get("device") or "").split()[-1]): 0 for r in absent}.items()):
        k = [r for r in absent if r["identity_scope"].get("package") == pk and (r["identity_scope"].get("device") or "").split()[-1] == dv]
        gap(ctx, "permission dialog absent at inspection", f"{len(k)} inspection(s) of {pk} on {dv} saw no permission dialog: no case was planned from them (a dialog absent at one inspection does not show that none ever appears)", [], [], ["an authorized run that triggers the permission request"], {"counts": {"inspections": len(k)}})
    def refs(rs):
        out = []
        for r in rs[:4]:
            for x in r["evidence"][:1]:
                e = evmap[x["e"]]; out.append(ctx.own_ref(e["file"], x["loc"]))
        return out
    for (pk, dv, perm), rs in sorted(groups.items(), key=lambda x: canon(x[0])):
        sh = (perm or "").split(".")[-1]
        sdks = sorted({str(r["identity_scope"].get("device_sdk")) for r in rs if r["identity_scope"].get("device_sdk") is not None})
        vers = sorted({"/".join(map(str, r["identity_scope"]["installation"]["version"])) for r in rs if (r["identity_scope"].get("installation") or {}).get("version")})
        times = sorted(str(r["identity_scope"].get("record_time")) for r in rs if r["identity_scope"].get("record_time"))
        sc = {"package": pk, "device": dv, "runs": sorted({str(r["identity_scope"].get("run")) for r in rs if r["identity_scope"].get("run")}), "build_links": [], "occurrences": len(rs),
              "android_sdk": sdks or "not recorded in these records", "versions_recorded": vers or "not recorded", "record_time_span": [times[0], times[-1]] if times else None}
        common_q = ["input from a Phase 13 report: qualified review input only", "the permission evidence does not record the build or the installation (inventories) or identifies it by version only (operation records): a weaker identity",
                    f"Android version: {', '.join(sdks) if sdks else 'not recorded in these records'}; device: {dv}; package: {pk}: results from another Android version, device, package or build are separate",
                    "historical: these states and dialogs were recorded at the times shown and are not the current permission state of any device",
                    "this plan was built from the supplied permission evidence only: another application's or build's missing permission input is not evidence that the functionality does not exist"]
        auth = [DEFAULT_AUTH, "the owner's per-operation authorization for permission changes and dialog answers on this device (as for the Phase 7 operations)"]
        for r in rs:
            f = r["facts"]; ev_ = f.get("event")
            if ev_ == "prompt_observed":
                make_case(ctx, "Q4", "permission_dialog_observed", f"When {pk} requests {sh}, a permission dialog appears with the recorded choices", r["id"], given=[f"{pk} on {dv}; the permission {sh} is in the state recorded before the dialog"], when=[f"cause the application to request {sh}"],
                          then=[f"a permission dialog is shown (recorded choices: {', '.join(f.get('offered_choices') or [])})"], expected=[{"source": "observed", "text": f"a dialog of category {f.get('category')} with choices {', '.join(f.get('offered_choices') or [])} was visible in the recorded inspection", "premises": ["a Phase 13 S4 fact from an operation record"], "note": "a recorded observation, not a specification; what triggered the dialog is not recorded"}],
                          data_refs=["no test data"], capabilities=["permission_change", "navigation"], factors={"path_performed": True, "permission_dependent": True}, evidence=refs([r]), model_refs=[], scope=sc, quals=common_q, limits=["one inspection on one device and Android version"], resolving=[], authorization=auth, extra={"category": sh, "linked_review_inputs": {"surface_result": r["id"]}})
            elif ev_ == "prompt_response":
                make_case(ctx, "Q4", "permission_dialog_answered", f"Answer the {sh} dialog '{f.get('choice')}': recorded platform state afterwards", r["id"], given=[f"the dialog for {sh} is visible; recorded state before: {json.dumps(f.get('before'))[:120]}"], when=[f"choose '{f.get('choice')}' in the dialog"],
                          then=[f"the platform records state/decision {json.dumps(f.get('after'))[:140]}"], expected=[{"source": "observed", "text": f"after '{f.get('choice')}' the platform recorded {json.dumps(f.get('after'))[:160]}", "premises": ["an operation record answered by the authorized operation, not a person"], "note": "a recorded platform label, not a specification; labels such as 'by user' do not mean a person answered"}],
                          data_refs=["no test data"], capabilities=["permission_change", "prompt_answer"], factors={"path_performed": True, "permission_dependent": True}, evidence=refs([r]), model_refs=[], scope=sc, quals=common_q, limits=["the answer was given by an authorized operation"], resolving=[], authorization=auth,
                          cleanup={"source": "inferred", "text": f"restore {sh} to the recorded earlier state {json.dumps(f.get('before'))[:100]}", "rule": "QC2: the recorded 'before' state of the operation is the state to restore", "premises": ["the operation record's before state"], "limitation": "a decision label may not be restorable without clearing application data", "applies_to": {"package": pk, "device": dv, "starting_condition": "the platform permission state recorded before the operation"}, "evidence": refs([r])},
                          extra={"category": sh, "linked_review_inputs": {"surface_result": r["id"]}})
            elif ev_ == "configuration_change":
                make_case(ctx, "Q4", "permission_configuration_change", f"Change {sh} ({f.get('action')}) with the permission command: recorded platform state afterwards", r["id"], given=[f"{pk} on {dv}; recorded state before: {json.dumps(f.get('before'))[:120]}"], when=[f"{f.get('action')} {sh} through the platform permission command"],
                          then=[f"the platform records state/decision {json.dumps(f.get('after'))[:140]}"], expected=[{"source": "observed", "text": f"after the change the platform recorded {json.dumps(f.get('after'))[:160]}", "premises": ["an operation record of a configuration change by the authorized operation"], "note": "a configuration change, not behaviour of the application"}],
                          data_refs=["no test data"], capabilities=["permission_change"], factors={"path_performed": True, "permission_dependent": True}, evidence=refs([r]), model_refs=[], scope=sc, quals=common_q, limits=["a configuration change made by the operation: not application behaviour"], resolving=[], authorization=auth,
                          cleanup={"source": "inferred", "text": f"restore {sh} to the recorded earlier state {json.dumps(f.get('before'))[:100]}", "rule": "QC2: the recorded 'before' state of the operation is the state to restore", "premises": ["the operation record's before state"], "limitation": "a decision label may not be restorable without clearing application data", "applies_to": {"package": pk, "device": dv, "starting_condition": "the platform permission state recorded before the operation"}, "evidence": refs([r])},
                          extra={"category": sh, "linked_review_inputs": {"surface_result": r["id"]}})
        inv = [r for r in rs if r["facts"].get("kind_of_record") == "inventory"]
        if inv:
            states = sorted({(r["facts"]["state"], r["facts"]["decision"]) for r in inv})
            make_case(ctx, "Q4", "permission_state_recorded", f"{pk}: the platform records {sh} as one of {len(states)} state/decision combination(s) over time", [pk, dv, perm, "states"], given=[f"{pk} on {dv}"], when=["read the platform permission state"],
                      then=[f"the platform reports one of the recorded combinations: {', '.join(s + '/' + d for s, d in states)[:200]}"], expected=[{"source": "observed", "text": "recorded combinations: " + ", ".join(s + "/" + d for s, d in states)[:220], "premises": [f"{len(inv)} inventory record(s)"], "note": "historical states at their own times; none is the current state"}],
                      data_refs=["no test data"], capabilities=["permission_change"], factors={"path_performed": True, "permission_dependent": True}, evidence=refs(inv), model_refs=[], scope=sc, quals=common_q + ["historical states, device and version scoped"], limits=["states from different times are not merged"], resolving=[], authorization=auth,
                      extra={"category": sh, "linked_review_inputs": {"surface_results": [r["id"] for r in inv[:5]]}})
        make_case(ctx, "Q4", "permission_dependent_behaviour_candidate", f"Candidate: behaviour of {pk} features that need {sh} when it is denied and when it is granted", [pk, dv, perm, "behaviour"],
                  given=[f"{pk} on {dv}; {sh} set to denied (then granted)"], when=["use the features that need this permission"], then=["the expected behaviour is unknown: the application's behaviour with this permission denied or granted was not recorded"], expected=[],
                  data_refs=["no test data"], capabilities=["permission_change", "navigation"], factors={"permission_dependent": True, "candidate_untested": True}, evidence=refs(rs), model_refs=[], scope=sc, quals=common_q + ["a candidate: no application behaviour is recorded for this permission"],
                  limits=["recorded permission states say nothing about how the application behaves"], resolving=["an expected behaviour from a specification or the owner, and an authorized run"], authorization=auth, extra={"category": sh, "linked_review_inputs": {"surface_results": [r["id"] for r in rs[:5]]}})


# ================================ Q5: error, empty and network failure ================================
def rule_q5(ctx):
    sig = ctx.rules.get("signal_patterns") or {}
    seen = {}
    for st in sorted(ctx.by_type.get("state", []), key=lambda x: x["id"]):
        doc, sref = _state_doc(ctx, st)
        if not doc:
            continue
        run = ctx.ents.get(eid_run(ctx, st)); serial = ctx.device_serial(run["id"]) if run else None
        pkg, fam = st["attributes"].get("package"), st["attributes"].get("family")
        texts = [ctx.safe(e.get("text") or e.get("label") or "", 200) for e in doc.get("elements") or [] if not e.get("editable")]
        for cat, pats in sorted(sig.items()):
            hit = sorted({p for p in pats for t in texts if re.search(p, t)})
            if hit and (pkg, serial, fam, cat) not in seen:
                seen[(pkg, serial, fam, cat)] = 1
                act = _act_short(st["attributes"].get("activity"))
                make_case(ctx, "Q5", "candidate_screen_signal", f"Candidate: the {act} screen was recorded with wording that matches the '{cat}' signal", [pkg, serial, fam, cat],
                          given=[f"the application {pkg} is on the {act} screen (screen family {fam[:8] if fam else 'unknown'})"], when=["bring the application to this screen and observe it"], then=[f"the expected result is unknown: the wording matched an English '{cat}' signal pattern, which is a signal and not a confirmed {cat.split('_')[0]} state"],
                          expected=[], data_refs=["no test data"], capabilities=["navigation"], factors={"error_or_empty_signal": True, "candidate_untested": True}, evidence=[ctx.own_ref(ctx.evs[sref["e"]]["file"], sref["loc"])], model_refs=[st["id"]],
                          scope={"package": pkg, "device": serial, "runs": [st["key"]["run"]], "build_links": [ctx.run_link(run["id"])] if run else [], "occurrences": 1}, quals=["an English wording signal: not a confirmed error, empty or loading state"],
                          limits=["wording patterns are signals and can match ordinary content"], resolving=["an expected result for this screen from a specification or the owner"], extra={"category": cat, "linked_review_inputs": None})
    # recorded error responses
    obs_by = {}
    for o in ctx.obs:
        if o["kind"] == "exchange_counts":
            obs_by[o["subject"]] = o
    for r in sorted(ctx.rel_by_type.get("run_observed_endpoint", []), key=lambda x: x["id"]):
        o = obs_by.get(r["id"]); codes = ((o or {}).get("value") or {}).get("status_codes") or {}
        bad = {k: v for k, v in codes.items() if str(k).isdigit() and int(k) >= 400}
        if not bad:
            continue
        e, run = ctx.ents[r["to"]], ctx.ents[r["from"]]; k = e["key"]
        make_case(ctx, "Q5", "candidate_error_response", f"Candidate: behaviour of the application when {k['method']} {k['host']}{k['path_pattern']} returns an error status", [e["id"], run["key"]["run_id"], sorted(bad)],
                  given=[f"the application {run['attributes'].get('package')} performs a request to {k['method']} {k['scheme']}://{k['host']}{k['path_pattern']}"], when=[f"the server answers with status {', '.join(sorted(bad))}"], then=["the expected application behaviour is unknown: only the response was recorded"],
                  expected=[], data_refs=["no test data"], capabilities=["network_manipulation"], factors={"network_dependent": True, "candidate_untested": True, "error_or_empty_signal": True}, evidence=[ctx.own_ref(ctx.evs[x["e"]]["file"], x["loc"]) for x in r["evidence"][:1]], model_refs=[e["id"], r["id"]],
                  scope={"package": run["attributes"].get("package"), "device": ctx.device_serial(run["id"]), "runs": [run["key"]["run_id"]], "build_links": [ctx.run_link(run["id"])], "occurrences": 1}, quals=["the exchange attribution to the application is as recorded in the network record (often unknown)", "the response is recorded; the application's reaction is not"],
                  limits=["a recorded error response is not an application defect"], resolving=["a controlled server or proxy response and an expected behaviour from the owner"], authorization=[DEFAULT_AUTH, "the owner's authorization to control or intercept the application's network path"], extra={"category": "error_response", "linked_review_inputs": None})
    # network-failure candidates: actions with a timing association, and one offline start per application
    done_pkgs = set()
    for aid, rels in sorted(ctx.timing.items()):
        a = ctx.ents[aid]; run = ctx.ents[ctx.action_run[aid]]; pkg = run["attributes"].get("package")
        fs = ctx.ents.get(ctx.rel_from.get(aid))
        lab = ctx.safe(a["attributes"].get("element_label") or "(unlabelled control)", 50)
        cidn = make_case(ctx, "Q5", "candidate_network_failure", f"Candidate: perform '{lab}' while the network is unavailable", [aid],
                  given=[f"the application {pkg} is on the screen where the action was recorded (screen family {str((fs or {'attributes': {}})['attributes'].get('family'))[:8]})", "the network path is unavailable (for example no connectivity or a blocked path)"], when=[f"{a['attributes'].get('type')} '{lab}'"],
                  then=["the expected behaviour is unknown: an exchange overlapped this action in time (timing only), but the application's behaviour without a network was not recorded"], expected=[], data_refs=["no test data"], capabilities=["network_manipulation", "navigation"],
                  factors={"network_dependent": True, "candidate_untested": True}, evidence=[ctx.own_ref(ctx.evs[x["e"]]["file"], x["loc"]) for x in rels[0]["evidence"][:1]], model_refs=[aid] + [r["id"] for r in rels[:2]],
                  scope={"package": pkg, "device": ctx.device_serial(run["id"]), "runs": [run["key"]["run_id"]], "build_links": [ctx.run_link(run["id"])], "occurrences": 1}, quals=["a timing association is not causation: whether this action needs the network is not established"],
                  limits=["a candidate resting on a timing-only association"], resolving=["an expected behaviour from the owner and a controlled network condition"], authorization=[DEFAULT_AUTH, "the owner's authorization to remove or block network connectivity for the application"], extra={"category": "network_failure", "linked_review_inputs": None})
        ctx.tokens.setdefault(cidn, set()).add(("act", aid))
        done_pkgs.add(pkg)
    for e in sorted(ctx.by_type.get("endpoint", []), key=lambda x: x["id"]):
        pass
    pk_runs = {}
    for run in ctx.by_type.get("run", []):
        pk_runs.setdefault(run["attributes"].get("package"), []).append(run)
    has_net = {ctx.ents[r["from"]]["attributes"].get("package") for r in ctx.rel_by_type.get("run_observed_endpoint", [])}
    for pkg in sorted(p for p in has_net if p):
        runs = pk_runs.get(pkg, [])
        make_case(ctx, "Q5", "candidate_network_failure", f"Candidate: start {pkg} with no network connectivity", [pkg, "offline_start"], given=[f"{pkg} is installed; the network path is unavailable"], when=["launch the application and use its first screens"],
                  then=["the expected behaviour is unknown: the application was observed making network exchanges, but its behaviour without a network was not recorded"], expected=[], data_refs=["no test data"], capabilities=["network_manipulation", "navigation"],
                  factors={"network_dependent": True, "candidate_untested": True}, evidence=[ctx.own_ref(ctx.evs[x["e"]]["file"], x["loc"]) for x in ctx.rel_by_type["run_observed_endpoint"][0]["evidence"][:1]] if False else [ctx.own_ref(ctx.evs[runs[0]["evidence"][0]["e"]]["file"], runs[0]["evidence"][0]["loc"])] if runs else [],
                  model_refs=[r["id"] for r in runs[:3]], scope={"package": pkg, "device": None, "runs": sorted(r["key"]["run_id"] for r in runs), "build_links": [], "occurrences": len(runs)}, quals=["a generic offline-start candidate derived from observed network use"],
                  limits=["a candidate: no offline behaviour was observed"], resolving=["an expected behaviour from the owner and a controlled network condition"], authorization=[DEFAULT_AUTH, "the owner's authorization to remove or block network connectivity for the application"], extra={"category": "offline_start", "linked_review_inputs": None})


# ================================ coverage gaps ================================
def rule_coverage(ctx):
    for r in sorted(ctx.by_type.get("run", []), key=lambda x: x["id"]):
        ref = r["evidence"][0] if r["evidence"] else None
        if not ref:
            continue
        tp = os.path.join(os.path.dirname(ctx.evs[ref["e"]]["file"]), "traversal.json")
        if not os.path.isfile(os.path.join(ctx.root, tp)):
            continue
        t = M.read_json(os.path.join(ctx.root, tp)); own = ctx.own_ref(tp, "json:/")
        u, b, p = len(t.get("unresolved_coverage") or []), len(t.get("blocked_frontiers") or []), len(t.get("frontier") or [])
        if u or b or p or t.get("result_class") != "complete":
            gap(ctx, "unexplored areas", f"run {r['key']['run_id']}: result {t.get('result_class')}; {u} unresolved scroll regions, {b} blocked frontiers, {p} pending frontier actions: parts of the application were not explored and no case describes their behaviour", [own], [r["id"]], ["a further authorized exploration"], {"counts": {"unresolved_coverage": u, "blocked_frontiers": b, "pending_frontier": p}})
    for i in ctx.model["header"]["inputs"]:
        if i["seal"]["state"] != "sealed_verified":
            gap(ctx, "unsealed input", f"input {i['input']} is {i['seal']['state']}: cases resting on it say so; its current digest does not verify it", [], [], ["an integrity record created when the input was written"], {"input": i["input"], "digest_sha256": i["sha256"]})
    for u in ctx.model["unresolved"]:
        if u["kind"] in ("run_build", "run_build_chain"):
            gap(ctx, "build identity", f"a run's build is not established ({u['kind']}): {u['reason']}", [], [u["subject"]], [u.get("smallest_missing_evidence") or "a build identity record for the run"])
    if not ctx.surface:
        gap(ctx, "surface report", "no Phase 13 surface report was supplied: no case has linked review inputs and permission-dependent cases were not planned", [], [], ["a Phase 13 surface report (qualified review input only)"])
    if not (ctx.rules.get("signal_patterns") or {}):
        gap(ctx, "wording signals", "no wording-signal file was supplied: error, empty and loading screen candidates were not produced", [], [], ["a generic external signals file"])


def read_spec(ctx, spec_path, approvals_path):
    spec = load_records(spec_path, "me.qa-expectations/1", "records")
    approvals = load_records(approvals_path, "me.qa-approvals/1", "records")
    ok = []
    for r in spec:
        if not str(r.get("expected") or "").strip() or not str(r.get("source_reference") or "").strip() or not (r.get("case_id") or r.get("match")):
            gap(ctx, "expectation record", f"expectation record {r.get('id')} was not used: it needs expected, source_reference and a case_id or match", [], [], ["a complete expectation record with a specification reference"])
            continue
        prov = r.get("provenance")
        if prov is not None:
            bad = []; ver = []
            for f in prov.get("files") or []:
                pth = os.path.join(ctx.root, f.get("path", ""))
                if not os.path.isfile(pth) or M.sha256_file(pth) != f.get("sha256"):
                    bad.append(f.get("path"))
                else:
                    ver.append({"path": f["path"], "sha256": f["sha256"], "locator": f.get("locator"), "verified_at_build": True})
            if not ver or bad or not prov.get("derivation") or not prov.get("mapping_basis"):
                gap(ctx, "expectation record", f"expectation record {r.get('id')} was not used: its provenance needs existing files with matching sha256 ({', '.join(map(str, bad)) or 'none given'}), a derivation label and a mapping basis", [], [], ["provenance files that exist unchanged, a derivation label and the basis of the mapping"])
                continue
            prov["_verified"] = ver
        ok.append(r)
    return ok, approvals


# ================================ build and write ================================
def build(model_dir, root, out_dir, rules_path=None, surface_dir=None, expectations=None, approvals=None, label=None, time_stamp=None, cleanup_notes=None):
    if os.path.exists(out_dir):
        raise ValueError("the output directory must be new")
    ctx = Ctx(model_dir, root, load_rules(rules_path), surface_dir)
    ctx.notes = []
    for n in cleanup_notes or []:
        d = M.read_json(n)
        if d.get("schema") != "me.workflow-relationship-note/1":
            raise ValueError("a cleanup note must be an existing me.workflow-relationship-note/1 file")
        ap = os.path.abspath(n)
        ctx.notes.append({"doc": d, "abs": ap, "rel": os.path.relpath(ap, ctx.root), "dir": os.path.dirname(ap), "sha256": M.sha256_file(ap)})
    spec, appr = read_spec(ctx, expectations, approvals)
    rule_q1(ctx); rule_q2(ctx); rule_q3(ctx); rule_q4(ctx); rule_q5(ctx); rule_coverage(ctx)
    assess(ctx, spec, appr, ctx.rules)
    overlaps(ctx)
    for r in spec:
        if not r.get("_used"):
            gap(ctx, "expectation record", f"expectation record {r.get('id')} matched no case and was not used", [], [], ["a record whose case_id or match corresponds to a generated case"])
    for a in appr:
        if a.get("_rejected") or not a.get("_used"):
            gap(ctx, "approval record", f"approval record for {a.get('case_id')} was not used: {a.get('_rejected') or 'no such case'}; nothing was approved by it", [], [], ["an explicit approval of an existing, non-candidate case"])
    return write(ctx, out_dir, label, time_stamp, rules_path, surface_dir, expectations, approvals, cleanup_notes)


def write(ctx, out_dir, label, time_stamp, rules_path, surface_dir, expectations, approvals, cleanup_notes=None):
    cases = [ctx.cases[k] for k in sorted(ctx.cases)]
    gaps = [ctx.gaps[k] for k in sorted(ctx.gaps)]
    evs = [ctx.B.evidence[k] for k in sorted(ctx.B.evidence)]
    for e in evs:
        e.pop("inputs", None)
    cnt = {"cases": len(cases), "by_rule": M._count(cases, "rule"), "by_status": M._count(cases, "status"), "by_kind": M._count(cases, "kind"), "by_priority_tier": M._count([{"t": c["priority"]["tier"]} for c in cases], "t"),
           "by_evidence_confidence": M._count([{"t": c["evidence_confidence"]["level"]} for c in cases], "t"), "by_execution_risk": M._count([{"t": c["execution_risk"]["level"]} for c in cases], "t"),
           "by_expectation_sources": M._count([{"t": "+".join(c["expectation_sources"])} for c in cases], "t"), "expectation_review_required": sum(1 for c in cases if c["expectation_review"]["required"]),
           "cleanup_unknown": sum(1 for c in cases if c["cleanup"]["source"] == "unknown"), "executed": 0, "covered_by_execution": 0, "coverage_gaps": len(gaps), "evidence_files": len(evs),
           "cases_with_unsealed_evidence": sum(1 for c in cases if c["seal_basis"] != "sealed_only"), "occurrences_reconciled": sum(max(0, c["scope"].get("occurrences", 1) - 1) for c in cases if c["kind"] in ("navigation_transition", "candidate_untested_action")),
           "rule_notes": {k: v for k, v in sorted(ctx.counters.items())},
           "separate_counts": {"transition_cases": sum(1 for c in cases if c["kind"] == "navigation_transition"), "recorded_input_cases": sum(1 for c in cases if c["kind"] == "recorded_input"),
                               "workflow_cases": sum(1 for c in cases if c["kind"] == "workflow_replay"), "permission_cases": sum(1 for c in cases if c["rule"] == "Q4" and not c["kind"].endswith("_candidate")),
                               "candidates_by_kind": M._count([c for c in cases if c["kind"].startswith("candidate") or c["kind"].endswith("_candidate")], "kind"), "coverage_gaps": len(gaps)},
           "cases_overlapping_another_rule_or_case": sum(1 for c in cases if c.get("also_covered_by")),
           "cleanup_by_source": M._count([{"t": c["cleanup"]["source"]} for c in cases], "t"),
           "approval_conditions_open": M._count([{"t": x} for c in cases for x in c.get("approval_conditions", [])], "t"),
           "counts_statement": "the case total is a count of PLAN ENTRIES, not of unique application features: a typed action is both a Q1 transition and a Q2 recorded input, a workflow step is also a Q1 transition, and a candidate is not coverage; cases_overlapping_another_rule_or_case says how many entries share a performed action with another entry"}
    header = {"schema": SCHEMA, "label": label, "model": {"label": ctx.model["header"].get("label"), "sha256_model_json": M.sha256_file(os.path.join(ctx.model_dir, "model.json")), "counts": ctx.model["header"]["counts"]},
              "rules_file": os.path.basename(rules_path) if rules_path else None, "surface_report": (SF.load(surface_dir)["header"]["counts"] if surface_dir else None), "expectations_file": ({"sha256": M.sha256_file(expectations)} if expectations else False), "approvals_file": bool(approvals),
              "cleanup_notes": [{"file": n["rel"], "sha256": n["sha256"]} for n in getattr(ctx, "notes", [])], "rules": RULE_TEXT, "counts": cnt,
              "expectation_sources": {"specification_supplied": "an explicit owner or specification reference", "observed": "behaviour recorded in evidence; not automatically correct product behaviour", "inferred": "a documented rule and its premises", "unknown": "no supported expectation"},
              "statuses": {"candidate": "no supported expectation, or an untested idea", "planned": "an observed or inferred expectation only: it needs a specification-supplied expectation before a human can review it", "ready_for_review": "a specification-supplied expectation (owner, or a proposal derived from documentation and not yet owner-reviewed) is attached; a human can review it; open approval conditions are listed",
                           "approved": "only with an explicit approval record; approves the plan and its expectation, never an execution"},
              "execution": "no execution is authorized by anything here: every case says execution_readiness.authorized false",
              "standing_statements": ["these are plans, not results: no case was executed and none is marked passed, failed or covered", "an observed expectation is not specification-backed and not automatically correct product behaviour",
                                      "priority, evidence confidence and execution risk are separate assessments", "no device, host or network was touched; no protected evidence was opened; no credential, typed value or token is copied",
                                      "Phase 13 reports are qualified review input only, never proof of a vulnerability", "plans and metadata can be sensitive: review before sharing; not claimed safe to share"]}
    os.makedirs(out_dir)
    old = os.umask(0o077)
    try:
        files = {"qa.json": json.dumps(header, indent=1, sort_keys=True) + "\n", "test-cases.jsonl": "".join(canon(c) + "\n" for c in cases), "evidence.jsonl": "".join(canon(e) + "\n" for e in evs),
                 "coverage.json": json.dumps({"schema": SCHEMA + "-coverage", "meaning": "unexplored, unsupported, excluded and unused areas; nothing here is a statement that an area is covered", "gaps": gaps}, indent=1, sort_keys=True) + "\n"}
        files["plan.md"] = render_plan(header, cases, gaps)
        for n, t in files.items():
            with open(os.path.join(out_dir, n), "w", encoding="utf-8") as f:
                f.write(t)
        info = {"schema": "me.qa-build-info/1", "built_at": time_stamp, "tool_version": TOOL_VERSION, "files": {n: hashlib.sha256(t.encode("utf-8")).hexdigest() for n, t in files.items()}, "note": "the only non-deterministic file"}
        with open(os.path.join(out_dir, "build-info.json"), "w", encoding="utf-8") as f:
            f.write(json.dumps(info, indent=1, sort_keys=True) + "\n")
    finally:
        os.umask(old)
    return cnt


def render_plan(h, cases, gaps):
    c = h["counts"]
    L = ["# QA plan (offline, read-only; plans, not results)", "", "Every case below is a PLAN. None was executed; none is marked passed, failed or covered.", "", "## Read this first"] + [f"- {s}" for s in h["standing_statements"]] + [""]
    L += ["## Counts", f"- cases: {c['cases']} (executed: 0; covered by execution: 0)", f"- by status: {json.dumps(c['by_status'], sort_keys=True)}", f"- by expectation source: {json.dumps(c['by_expectation_sources'], sort_keys=True)}",
          f"- expectation review required: {c['expectation_review_required']}; cleanup unknown: {c['cleanup_unknown']}", f"- priority tiers: {json.dumps(c['by_priority_tier'], sort_keys=True)}; evidence confidence: {json.dumps(c['by_evidence_confidence'], sort_keys=True)}; execution risk: {json.dumps(c['by_execution_risk'], sort_keys=True)}",
          f"- coverage gaps: {c['coverage_gaps']}; occurrences reconciled into existing cases: {c['occurrences_reconciled']}",
          f"- counted separately: {json.dumps(c['separate_counts'], sort_keys=True)}", f"- cleanup by source: {json.dumps(c['cleanup_by_source'], sort_keys=True)}; open approval conditions: {json.dumps(c['approval_conditions_open'], sort_keys=True)}",
          f"- {c['counts_statement']} ({c['cases_overlapping_another_rule_or_case']} entries overlap another entry)", ""]
    for rule, text in RULE_TEXT.items():
        if rule == "Q6":
            continue
        rs = [x for x in cases if x["rule"] == rule]
        L += [f"## {rule}: {text}", f"({len(rs)} cases)", ""]
        for x in rs[:60]:
            L += [f"### {x['id']} [{x['status']}] {x['title']}", f"- scope: package {x['scope'].get('package')}; device {x['scope'].get('device')}; occurrences {x['scope'].get('occurrences')}",
                  "- Given: " + "; ".join(x["given"]), "- When: " + "; ".join(x["when"]), "- Then: " + "; ".join(x["then"]),
                  "- Expected result sources: " + "; ".join(f"{e['source']}: {e['text'][:140]}" for e in x["expected_results"]), f"- Test data: {'; '.join(x['test_data_references'])}",
                  f"- Cleanup ({x['cleanup']['source']}): {x['cleanup']['text'][:140]}", f"- Needs: {', '.join(x['required_capabilities'])}; authorization: {'; '.join(a[:90] for a in x['future_execution_authorization'])}",
                  f"- Priority {x['priority']['tier']} (factors: {', '.join(f['factor'] for f in x['priority']['factors']) or 'none'}); evidence confidence {x['evidence_confidence']['level']}; execution risk {x['execution_risk']['level']}",
                  f"- Review: expectation review {'required' if x['expectation_review']['required'] else 'mapping only'}; review blockers: {'; '.join(x['review_blockers']) or 'none'}; open approval conditions: {'; '.join(x['approval_conditions']) or 'none'}",
                  f"- Execution: not authorized (approval would not authorize it){'; also covered by ' + ', '.join(o['id'] for o in x['also_covered_by']) if x.get('also_covered_by') else ''}", ""]
        if len(rs) > 60:
            L += [f"... {len(rs) - 60} more in test-cases.jsonl", ""]
    L += ["## Coverage gaps and unsupported areas (nothing here means covered)"] + [f"- **{g['id']}** ({g['area']}) {g['statement']}; to resolve: {'; '.join(g['resolving_evidence'])}" for g in gaps[:80]] + [""]
    L += ["## Tracing", "`me.py qa trace --qa DIR --root ROOT --id ID` re-resolves a case's evidence and shows its expectation sources, qualifications and blockers.", ""]
    return "\n".join(L) + "\n"


# ================================ load, check, trace, query ================================
def load(d):
    out = {"header": M.read_json(os.path.join(d, "qa.json")), "coverage": M.read_json(os.path.join(d, "coverage.json"))}
    for n in ("test-cases", "evidence"):
        with open(os.path.join(d, n + ".jsonl"), encoding="utf-8") as f:
            out[n] = [json.loads(l) for l in f if l.strip()]
    return out


def check(qa_dir, root=None, evidence=True, model_dir=None):
    problems = []
    try:
        s = load(qa_dir); info = M.read_json(os.path.join(qa_dir, "build-info.json"))
    except (OSError, ValueError) as e:
        return {"ok": False, "problems": [f"cannot read the QA output ({type(e).__name__})"]}
    if s["header"].get("schema") != SCHEMA:
        problems.append("wrong or missing schema")
    for n, h in (info.get("files") or {}).items():
        p = os.path.join(qa_dir, n)
        if not os.path.isfile(p) or M.sha256_file(p) != h:
            problems.append(f"{n}: changed since the build")
    evs = {v["id"]: v for v in s["evidence"]}; seen = set(); cases = s["test-cases"]
    for c in cases:
        i = c.get("id")
        if i in seen:
            problems.append(f"duplicate case id {i}")
        seen.add(i)
        if c.get("id") != c.get("rule", "") + "-" + d16([c.get("rule"), c.get("kind"), c.get("key")]):
            problems.append(f"{i}: the id is not the stable id of its identity key")
        if c.get("rule") not in RULE_TEXT or c["rule"] == "Q6":
            problems.append(f"{i}: unknown rule")
        if c.get("status") not in STATUSES:
            problems.append(f"{i}: invalid status {c.get('status')}")
        if not c.get("evidence"):
            problems.append(f"{i}: a case that traces to no evidence")
        for x in c.get("evidence") or []:
            if x.get("e") not in evs:
                problems.append(f"{i}: evidence reference to an unknown evidence record")
        exps = c.get("expected_results") or []
        if not exps:
            problems.append(f"{i}: no expected-result entry (an unknown one is required when nothing is supported)")
        for e in exps:
            src = e.get("source")
            if src not in SOURCES:
                problems.append(f"{i}: invalid expectation source {src}"); continue
            if src == "specification_supplied" and not e.get("reference"):
                problems.append(f"{i}: a specification-supplied expectation without its reference")
            if src == "observed" and not (e.get("premises") and c.get("evidence")):
                problems.append(f"{i}: an observed expectation without premises and evidence")
            if src == "inferred" and not (e.get("rule") and e.get("premises")):
                problems.append(f"{i}: an inferred expectation without rule and premises")
            if src == "unknown" and not e.get("what_would_resolve"):
                problems.append(f"{i}: an unknown expectation without what would resolve it")
        srcs = {e.get("source") for e in exps}
        if sorted(srcs) != c.get("expectation_sources"):
            problems.append(f"{i}: the expectation sources do not follow from the expected results")
        if "unknown" in srcs and srcs & set(SUPPORTED):
            problems.append(f"{i}: an unknown expectation beside a supported one")
        spec_e = [e for e in exps if e.get("source") == "specification_supplied"]
        proposal = bool(spec_e) and any(str(e.get("proposal_status", "")).startswith("proposed") for e in spec_e)
        review = (c.get("expectation_review") or {}).get("required")
        if review != ((not spec_e) or proposal):
            problems.append(f"{i}: the expectation-review flag does not follow from the sources and the proposal status")
        for e in spec_e:
            if e.get("derivation") and not (((e.get("provenance") or {}).get("files")) and all(f.get("sha256") and f.get("verified_at_build") for f in e["provenance"]["files"]) and (e.get("provenance") or {}).get("mapping_basis")):
                problems.append(f"{i}: a derived specification expectation without verified provenance files and a mapping basis")
            if e.get("derivation") and not str(e.get("proposal_status", "")).startswith(("proposed", "owner_reviewed")):
                problems.append(f"{i}: a derived expectation must say whether it is a proposal or owner-reviewed")
        supported = bool(srcs & set(SUPPORTED))
        iscand = str(c.get("kind", "")).startswith("candidate") or str(c.get("kind", "")).endswith("_candidate")
        if c.get("status") == "approved":
            if not (c.get("approval") or {}).get("approved_by") or not (c.get("approval") or {}).get("reference"):
                problems.append(f"{i}: approved without an explicit approval record")
            if not spec_e:
                problems.append(f"{i}: approved without a specification-supplied expectation")
        if c.get("status") == "ready_for_review" and (c.get("review_blockers") or not spec_e):
            problems.append(f"{i}: ready_for_review without a specification-supplied expectation, or with a review blocker")
        if c.get("status") in ("planned", "ready_for_review", "approved") and iscand and not spec_e:
            problems.append(f"{i}: a candidate presented as planned, ready or approved without a specification-supplied expectation")
        if c.get("status") == "planned" and not c.get("review_blockers"):
            problems.append(f"{i}: planned without a stated blocker")
        if supported is False and c.get("status") != "candidate":
            problems.append(f"{i}: a case without a supported expectation must be a candidate")
        conds = c.get("approval_conditions")
        if conds is None:
            problems.append(f"{i}: approval conditions must be listed")
        else:
            if (c.get("cleanup") or {}).get("source") == "unknown" and "cleanup is unknown" not in conds:
                problems.append(f"{i}: unknown cleanup is not listed as an open approval condition")
            if c.get("seal_basis") != "sealed_only" and not any("integrity-verified" in x for x in conds):
                problems.append(f"{i}: unsealed evidence is not listed as an open approval condition")
            if proposal and not any("proposal" in x for x in conds):
                problems.append(f"{i}: a proposal expectation is not listed as an open approval condition")
        er = c.get("execution_readiness") or {}
        if er.get("authorized") is not False or er.get("ready_for_execution") is not False or not er.get("reasons"):
            problems.append(f"{i}: execution readiness must state that nothing is authorized and why")
        if c.get("kind") == "navigation_transition":
            sem = c.get("outcome_semantics") or {}
            need = ("explorer_state_family", "visible_change", "explorer_action_notes", "recorded_workflow_postconditions", "storage_evidence", "expected_application_behaviour")
            if not all(k in sem for k in need):
                problems.append(f"{i}: a transition case must keep the explorer classification, visible change, workflow postconditions, storage evidence and expected behaviour apart")
            for t in [c.get("title")] + list(c.get("then") or []) + [e.get("text") or "" for e in exps]:
                if NOCHANGE_CLAIM.search(t or ""):
                    problems.append(f"{i}: a structural outcome is worded as a statement that nothing changed")
        cl0 = c.get("cleanup") or {}
        if cl0.get("source") in ("observed", "inferred") and not (cl0.get("applies_to", {}).get("package") and cl0.get("applies_to", {}).get("starting_condition") and (cl0.get("limitations") or cl0.get("limitation")) and cl0.get("evidence")):
            problems.append(f"{i}: recorded or inferred cleanup must be bound to a package and starting condition, carry evidence and state its limitations")
        if cl0.get("source") == "specification_supplied" and not (cl0.get("applies_to") or {}).get("package"):
            problems.append(f"{i}: specification-supplied cleanup must be bound to a package")
        if c.get("execution") != "not_executed":
            problems.append(f"{i}: a case must say not_executed")
        for k in c:
            if k in NO_EXEC_KEYS or k in M.FORBIDDEN_KEYS:
                problems.append(f"{i}: field {k} is not allowed")
        cl = c.get("cleanup") or {}
        if cl.get("source") not in SOURCES or not cl.get("text"):
            problems.append(f"{i}: cleanup must state its source (or an explicit unknown)")
        if cl.get("source") == "unknown" and not cl.get("what_would_resolve"):
            problems.append(f"{i}: unknown cleanup without what would resolve it")
        if cl.get("source") == "specification_supplied" and not cl.get("reference"):
            problems.append(f"{i}: specification-supplied cleanup without a reference")
        if not c.get("future_execution_authorization") or not c.get("required_capabilities"):
            problems.append(f"{i}: required capabilities and future execution authorization must be stated")
        pr = c.get("priority") or {}
        if pr.get("tier") not in TIERS or "factors" not in pr or not isinstance(pr.get("thresholds"), dict):
            problems.append(f"{i}: priority needs a tier, its factors and thresholds")
        elif sum(f["weight"] for f in pr["factors"]) != pr.get("score"):
            problems.append(f"{i}: the priority score does not equal the sum of its factor weights")
        if (c.get("evidence_confidence") or {}).get("level") not in LEVELS or not (c.get("evidence_confidence") or {}).get("factors"):
            problems.append(f"{i}: evidence confidence needs a level and factors")
        if (c.get("execution_risk") or {}).get("level") not in RISKS or not (c.get("execution_risk") or {}).get("factors"):
            problems.append(f"{i}: execution risk needs a level and factors")
        if not (c.get("given") and c.get("when") and c.get("then")):
            problems.append(f"{i}: given, when and then are required")
        seals = {evs[x["e"]]["seal"]["state"] for x in c.get("evidence") or [] if x.get("e") in evs}
        if (seals <= {"sealed_verified"}) != (c.get("seal_basis") == "sealed_only"):
            problems.append(f"{i}: the seal basis does not follow from the evidence seals")
        if c.get("seal_basis") != "sealed_only" and not any("not integrity-verified" in q for q in c.get("qualifications") or []):
            problems.append(f"{i}: unsealed evidence is not visible in the qualifications")
        authored = [c.get("title")] + list(c.get("given") or []) + list(c.get("when") or []) + list(c.get("then") or []) + list(c.get("limitations") or []) + list(c.get("qualifications") or [])
        for e in exps:
            authored.append(e.get("note") or "")
        for t in authored:
            v = claim_violations(t)
            if v:
                problems.append(f"{i}: an unsupported claim ({', '.join(sorted(set(v)))}) in ME-authored text: nothing is executed, passed or covered by a plan")
    for g in s["coverage"]["gaps"]:
        if not g.get("resolving_evidence") or "not evidence of absence" not in g.get("meaning", ""):
            problems.append(f"{g.get('id')}: a coverage gap needs its resolving evidence and the absence statement")
    c0 = s["header"]["counts"]
    if c0["cases"] != len(cases) or c0["executed"] != 0 or c0["covered_by_execution"] != 0 or c0["coverage_gaps"] != len(s["coverage"]["gaps"]):
        problems.append("the counts differ from the files, or executed/covered is not zero")
    if sum(c0["by_status"].values()) != len(cases):
        problems.append("the status counts do not add up")
    blob = "\n".join(canon(c) for c in cases)
    for kind, rx in R.TOKEN_PATTERNS:
        if kind in ("long_hex", "masked_password", "long_b64"):
            continue
        if rx.search(blob):
            problems.append(f"a secret-shaped string ({kind}) in the cases: heuristic check")
    if model_dir:
        try:
            if M.sha256_file(os.path.join(model_dir, "model.json")) != s["header"]["model"]["sha256_model_json"]:
                problems.append("the model differs from the one the plan was built from")
            m = M.load_model(model_dir); mids = {e["id"] for e in m["entities"]} | {r["id"] for r in m["relationships"]}
            for c in cases:
                for x in c.get("model_refs") or []:
                    if x not in mids:
                        problems.append(f"{c['id']}: model reference {x} does not exist")
        except (OSError, ValueError):
            problems.append("the model could not be read")
    ev_stats = {}
    if evidence and root:
        ev_stats = {"references": 0, "resolved": 0, "unresolved": 0}
        fs = {i: (os.path.isfile(os.path.join(os.path.abspath(root), v["file"])) and M.sha256_file(os.path.join(os.path.abspath(root), v["file"])) == v["sha256"]) for i, v in evs.items()}
        for c in cases:
            for x in c.get("evidence") or []:
                ev_stats["references"] += 1; v = evs.get(x["e"]); ok = False
                if v and fs.get(x["e"]):
                    st, dg = M.resolve_locator(os.path.join(os.path.abspath(root), v["file"]), x["loc"]); ok = st == "resolved" and dg == x.get("digest")
                ev_stats["resolved" if ok else "unresolved"] += 1
        if ev_stats["unresolved"]:
            problems.append(f"{ev_stats['unresolved']} evidence references are unresolved: the cases that rely on them are not traceable")
    return {"ok": not problems, "problems": problems[:100], "problem_count": len(problems), "counts": c0, "evidence": ev_stats,
            "meaning_of_ok": "no consistency error was found: ids are stable, expectation sources are separate and justified, statuses follow the rules, priority, confidence and risk carry their factors, nothing claims execution, unsealed evidence is visible. It does NOT mean the plan is complete or correct, that any expected result is the right product behaviour, that unexplored areas are covered, or that anything was executed."}


def trace(qa_dir, target, root):
    s = load(qa_dir); cases = {c["id"]: c for c in s["test-cases"]}; gaps = {g["id"]: g for g in s["coverage"]["gaps"]}; evs = {v["id"]: v for v in s["evidence"]}
    c = cases.get(target) or gaps.get(target)
    if c is None:
        return {"ok": False, "error": "no case or coverage gap has that id"}
    out = []
    for x in c.get("evidence") or []:
        v = evs.get(x["e"])
        if v is None:
            out.append({"loc": x["loc"], "status": "unknown_evidence"}); continue
        p = os.path.join(os.path.abspath(root), v["file"])
        if not os.path.isfile(p): st = "file_missing"
        elif M.sha256_file(p) != v["sha256"]: st = "file_changed"
        else:
            s2, dg = M.resolve_locator(p, x["loc"]); st = s2 if s2 != "resolved" else ("resolved" if dg == x.get("digest") else "digest_mismatch")
        out.append({"file": v["file"], "loc": x["loc"], "status": st, "seal": v["seal"]["state"]})
    res = {"ok": True, "id": target, "evidence": out, "evidence_resolved": bool(out) and all(e["status"] == "resolved" for e in out)}
    if target in cases:
        for k in ("rule", "kind", "title", "status", "given", "when", "then", "expected_results", "expectation_sources", "expectation_review", "review_blockers", "approval_conditions", "execution_readiness", "outcome_semantics", "also_covered_by", "approval", "test_data_references", "cleanup", "required_capabilities", "future_execution_authorization", "priority",
                  "evidence_confidence", "execution_risk", "qualifications", "limitations", "resolving_evidence", "scope", "seal_basis", "model_refs", "execution", "linked_review_inputs"):
            res[k] = c.get(k)
    else:
        res.update({"rule": "coverage", "statement": c["statement"], "resolving_evidence": c["resolving_evidence"], "meaning": c["meaning"]})
    res["note"] = "the referenced records exist with the recorded digests; this does not make the case correct, executed or covered" if res["evidence_resolved"] else "evidence NOT fully resolved: the case is not traceable"
    return res


def query(qa_dir, rule=None, status=None, expectation=None, tier=None, kind=None, review=None, confidence=None, risk=None, package=None, limit=50):
    s = load(qa_dir); rows = s["test-cases"]
    if rule: rows = [c for c in rows if c["rule"] == rule]
    if status: rows = [c for c in rows if c["status"] == status]
    if expectation: rows = [c for c in rows if expectation in c["expectation_sources"]]
    if tier: rows = [c for c in rows if c["priority"]["tier"] == tier]
    if kind: rows = [c for c in rows if c["kind"] == kind]
    if review is not None: rows = [c for c in rows if c["expectation_review"]["required"] == review]
    if confidence: rows = [c for c in rows if c["evidence_confidence"]["level"] == confidence]
    if risk: rows = [c for c in rows if c["execution_risk"]["level"] == risk]
    if package: rows = [c for c in rows if c["scope"].get("package") == package]
    return {"ok": True, "total": len(rows), "results": [{"id": c["id"], "rule": c["rule"], "kind": c["kind"], "status": c["status"], "title": c["title"], "tier": c["priority"]["tier"], "confidence": c["evidence_confidence"]["level"], "execution_risk": c["execution_risk"]["level"], "expectation_sources": c["expectation_sources"]} for c in rows[:limit]]}
