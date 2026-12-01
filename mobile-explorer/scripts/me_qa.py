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
import collections, datetime, hashlib, json, os, re
import me_privacy as PV
import me_model as M
import me_surface as SF
import me_redact as R

SCHEMA = "me.qa/1"
TRANSITION_KINDS = ("navigation_transition", "state_changing_operation")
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
    "Q6": "priority, evidence confidence and execution risk (applied to every case, with factors)",
    "Q7": "specification-only proposals from authoritative contract rows that no recorded run exercised (a proposal, not a performed workflow)"}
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
        self.rundata, self.tokens, self.wfdocs, self.links, self.not_performed, self.typed_cache = {}, {}, {}, [], {}, {}
        self.control_case, self.field_items, self.workflow_case, self.perm_items, self.offline_case, self.journeys = {}, [], {}, [], {}, []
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

    def unavailable_populations(self):
        have = {"states": bool(self.by_type.get("state")), "transitions": bool(self.by_type.get("action")), "workflows": bool(self.by_type.get("workflow")), "network_endpoints": bool(self.by_type.get("endpoint")),
                "permission_scenarios": bool(self.surface and any(r["rule"] == "S4" for r in self.surface["surface-items"])), "forms_fields": bool(self.field_items)}
        return {k: "no input of this population was supplied or discovered: nothing can be planned or accounted for it" for k, v in have.items() if not v}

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


def state_changing_case(c):
    return c.get("kind") == "state_changing_operation" or (c.get("state_change") or {}).get("classification") in ("state_changing_signalled", "state_changing_suspected", "contains_state_changing_steps", "state_changing_declared")


CLEANUP_CLASSES = ("no_cleanup_required", "supported_inverse_action", "supported_cleanup_sequence", "isolated_state_required", "unknown")


def apply_control_effects(ctx, c):
    """Systematic cleanup assessment from a SOURCE table of what each control writes (me.qa-control-effects/1, derived from inspected source by the author of the file): a control whose code path writes no stored value
    gets 'no cleanup required' with its conditions; a control that writes keys keeps the cleanup unknown but the missing information names the keys. One table replaces a statement per case."""
    tbl = getattr(ctx, "control_effects", None)
    if not tbl or c["cleanup"]["source"] != "unknown" or c["kind"] not in TRANSITION_KINDS + ("candidate_untested_action", "form_input_candidate"):
        return
    pkg = c["scope"]["package"]
    lab = (c.get("control") or {}).get("label") if c["kind"] != "form_input_candidate" else (c.get("form") or {}).get("submit_control")
    if not lab:
        return
    r = next((x for x in tbl["records"] if x.get("package") == pkg and x.get("label") == lab), None)
    if not r:
        return
    refs = [ctx.own_ref(f["path"], "file") for f in r.get("source_refs") or []]
    files = [{"path": f["path"], "sha256": f["sha256"], "locator": f.get("locator"), "verified_at_build": True} for f in r.get("source_refs") or []]
    c["control_effect"] = {"writes": list(r.get("writes") or []), "conditional_on": ctx.safe(r.get("conditional_on") or "", 200) or None, "basis": "source_deduction", "reference": [f["path"] + " " + str(f.get("locator")) for f in files], "note": ctx.safe(r.get("note") or "", 240)}
    if not r.get("writes"):
        c["cleanup"] = {"source": "inferred", "kind": "no_cleanup_required", "rule": "R-src5: a control whose code path writes no stored value leaves nothing to restore", "text": "no cleanup required: " + ctx.safe(r.get("note") or "the control writes no stored value", 200),
                        "premises": [ctx.safe(x, 300) for x in r.get("premises") or ["the cited source lines"]], "conditions": [ctx.safe(x, 240) for x in r.get("conditions") or []], "residue": [ctx.safe(x, 240) for x in r.get("residue") or ["the screen position is UI residue, not stored state"]],
                        "applies_to": {"package": pkg, "starting_condition": ctx.safe(r.get("applies_when") or "as stated in the conditions", 240)}, "limitations": ["a deduction from source code by ME for the build the source belongs to; not an explicit specification row", "valid only under the stated conditions"],
                        "evidence": refs, "provenance": {"files": files, "mapping_basis": "the control table of the inspected source", "derived_by": "ME (Claude); a proposal, not reviewed by the owner"}, "proposal_status": "proposed_not_owner_reviewed"}


def classify_cleanup(ctx, c):
    """Systematic cleanup assessment from a case's effects and scope, not a statement per case. Same-screen appearance, an HTTP method, Back or a suggested inverse control never prove restoration; a snapshot
    measures a state and does not establish isolation."""
    cl = c["cleanup"]; ef = cl.get("effects") or {}
    if cl.get("kind") == "no_cleanup_required":
        cl["class"] = "no_cleanup_required"
        cl.setdefault("residue", ["the screen position and any text still shown in a field are UI residue, not stored state"])
    elif cl["source"] == "unknown":
        cl["class"] = "unknown"
        k = c["kind"]
        ce_ = c.get("control_effect")
        cl["missing_information"] = (f"a recorded or specified restore for the stored keys the source says this control writes ({', '.join(ce_['writes'])}" + (f"; {ce_['conditional_on']}" if ce_.get("conditional_on") else "") + "): navigation recovery does not undo them" if ce_ and ce_.get("writes") else "whether the control writes stored state: a source or specification statement about this control (none is recorded). Until then no cleanup requirement can be justified; the only residue on any path is the screen position" if k == "navigation_transition" else
                                     "what the operation stores and how to restore exactly: a recorded or specified restore for this operation (navigation recovery does not undo it)" if k == "state_changing_operation" else
                                     "the action was never performed: nothing is known about what it stores" if k.startswith("candidate") else
                                     "whether submitting stores anything and how to restore it (typed text stays on screen only)" if k == "form_input_candidate" else
                                     "cleanup of each step: see the step cases" if k == "recorded_sequence" else "a recorded or specified restore for this case")
    elif ef and (ef.get("also_affects") or (not ef.get("exact_inverse") and ef.get("differences"))):
        cl["class"] = "isolated_state_required"
        cl["isolation_note"] = "exact restoration cannot be supported from the record: the cleanup also affects other state, or leaves differences. An isolated or disposable starting state is required; a snapshot measures state, it does not establish isolation"
        if not c.get("execution_blockers"):
            c["execution_blockers"] = [{"text": "exact restoration cannot be supported: " + "; ".join((ef.get("also_affects") or []) + (ef.get("differences") or []))[:260], "resolution": "an isolated or disposable fixture state (a read-only snapshot only measures the starting state); separate authorization for the cleanup", "source": cl.get("reference")}]
        if not any("separate authorization" in a_ for a_ in c["future_execution_authorization"]):
            c["future_execution_authorization"].append("separate authorization for the cleanup (it is not an exact inverse)")
    elif cl["source"] == "observed" and (cl.get("rule") or "").startswith("QC1"):
        cl["class"] = "supported_inverse_action"
    elif cl["source"] == "observed":
        cl["class"] = "supported_cleanup_sequence"
    elif cl.get("class") in CLEANUP_CLASSES:
        pass
    else:
        cl["class"] = "supported_inverse_action" if ef.get("exact_inverse") or (cl.get("rule") or "").startswith("QC2") else "supported_cleanup_sequence"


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
                ded = rec.get("basis") == "source_deduction"
                prov = rec.get("provenance"); pv = None
                if prov:
                    pv = {"files": prov["_verified"], "mapping_basis": ctx.safe(prov.get("mapping_basis"), 400), "derived_by": ctx.safe(prov.get("derived_by"), 80)}
                pstat = (prov or {}).get("proposal_status") or ("proposed_not_owner_reviewed" if ded else (rec.get("proposal_status") or "supplied"))
                if ded:
                    e = {"source": "inferred", "text": ctx.safe(rec["expected"], 400), "rule": ctx.safe(rec["rule"], 300), "premises": [ctx.safe(x, 300) for x in rec["premises"]], "reference": rec["source_reference"], "record_id": rec.get("id"),
                         "derivation": (prov or {}).get("derivation") or "source_deduction", "proposal_status": pstat, "provenance": pv, "note": "a deduction from source code and documentation by ME; NOT an explicit specification row"}
                else:
                    e = {"source": "specification_supplied", "text": ctx.safe(rec["expected"], 400), "reference": rec["source_reference"], "record_id": rec.get("id"), "proposal_status": pstat}
                    if prov:
                        e.update({"derivation": prov.get("derivation"), "provenance": pv})
                c["expected_results"] = [x for x in c["expected_results"] if x["source"] != "unknown"] + [e]
                if rec.get("state_change_declared"):
                    scd = rec["state_change_declared"]
                    if c.get("kind") == "state_changing_operation":
                        c["state_change"]["signals"].append({"kind": "specification_declares_state_change", "strength": "structural", "note": ctx.safe(scd.get("text"), 240), "reference": scd.get("reference")})
                        c["state_change"]["classification"] = "state_changing_signalled"
                    elif c.get("kind") == "workflow_replay":
                        scw = c.setdefault("state_change", {"classification": "contains_state_changing_steps", "steps": [], "note": "a specification or source statement declares that the workflow changes stored data; signals justify caution and never prove harmlessness or full restoration"})
                        scw.setdefault("signals", []).append({"kind": "specification_declares_state_change", "strength": "structural", "note": ctx.safe(scd.get("text"), 240), "reference": scd.get("reference")})
                        if "persistent_change" not in c["required_capabilities"]:
                            c["required_capabilities"].append("persistent_change")
                        if not any("state-changing" in a_ for a_ in c["future_execution_authorization"]):
                            c["future_execution_authorization"].append("the owner's authorization for possibly state-changing steps (navigation recovery does not undo them)")
                    else:
                        gap(ctx, "expectation record", f"the state-change declaration of record {rec.get('id')} was not applied: case {c['id']} has no state-change signal and is planned as navigation; its kind is fixed by the evidence signals", [], [], ["a signal in the evidence, or a re-plan after the case is classified"])
                if any("expected result is unknown" in t for t in c["then"]):
                    c["then"] = [("the source-deduced" if ded else "the specification-supplied") + " expected result applies (see the expected results): " + e["text"][:220]]
                for sc in rec.get("starting_conditions") or []:
                    cmpr = {"result": "not_comparable", "why": "no comparison requested"}
                    if sc.get("compare_to"):
                        v = ctx.wfdocs.get(c["id"]); cur = v
                        for part in str(sc["compare_to"].get("workflow_field", "")).split("."):
                            cur = cur.get(part) if isinstance(cur, dict) else None
                        if v is None or cur is None:
                            cmpr = {"result": "not_comparable", "why": "the recorded workflow does not carry that field"}
                        else:
                            cmpr = {"result": "agree" if cur == sc["compare_to"].get("equals") else "conflict", "recorded_value": (ctx.safe(cur, 80) if isinstance(cur, str) else cur), "specified_value": sc["compare_to"].get("equals")}
                    ent = {"text": ctx.safe(sc["text"], 240), "source": "inferred" if sc.get("basis") == "source_deduction" else "specification_supplied", "reference": sc.get("reference") or rec["source_reference"], "comparison": cmpr, "record_id": rec.get("id")}
                    c.setdefault("preconditions", []).append(ent)
                    c["given"].append(f"{ent['text']} [{ent['source']}" + ("; CONFLICTS with the recorded workflow precondition" if cmpr["result"] == "conflict" else "") + "]")
                if c["kind"] == "form_input_candidate":
                    render_form(c, rec)
                if c.get("step_plan") is not None:
                    for item in c["step_plan"]:
                        if item["role"] == "workflow_step":
                            for sub, role in (rec.get("step_roles") or {}).items():
                                if sub in item["text"]:
                                    item["role"] = role; item["source"] = "role assigned by " + str(rec.get("id"))
                    for ins in rec.get("inserted_steps") or []:
                        it = {"role": ins.get("role") or "inserted", "text": ctx.safe(ins["text"], 300), "source": "specification_supplied: " + str(ins.get("reference") or rec["source_reference"])}
                        pos = next((k for k, x in enumerate(c["step_plan"]) if ins.get("before") and ins["before"] in x["text"]), len(c["step_plan"]))
                        c["step_plan"].insert(pos, it)
                    render_steps(c)
                if rec.get("contract_rows"):
                    c["contract_rows"] = sorted(set(c.get("contract_rows", []) + list(rec["contract_rows"])))
                for dep in rec.get("dependencies") or []:
                    c.setdefault("dependencies", []).append({"text": ctx.safe(dep["text"], 240), "reference": dep.get("reference") or rec["source_reference"], "basis": dep.get("basis") or "documented_contract", "joined_sessions": False,
                                                              "note": "a dependency on state that another session or step is expected to have established; the sessions are NOT joined into one continuous workflow"})
                for dr in rec.get("data_references") or []:
                    c.setdefault("data_reference_notes", []).append(ctx.safe(dr, 300))
                for ax in rec.get("authorization_extra") or []:
                    c["future_execution_authorization"].append(ctx.safe(ax, 300))
                for eb in rec.get("execution_blockers") or []:
                    c.setdefault("execution_blockers", []).append({"text": ctx.safe(eb["text"], 300), "resolution": ctx.safe(eb["resolution"], 300), "source": rec["source_reference"]})
                if rec.get("cleanup"):
                    cb = rec.get("cleanup_basis") or "specification"
                    cl = {"source": "specification_supplied" if cb == "specification" else "inferred", "kind": rec.get("cleanup_kind") or "restore", "text": ctx.safe(rec["cleanup"], 300), "reference": rec.get("cleanup_reference") or rec["source_reference"], "record_id": rec.get("id"),
                          "applies_to": {"package": c["scope"].get("package"), "starting_condition": ctx.safe(rec.get("cleanup_applies_when") or "as defined by the referenced specification", 240)}}
                    if rec.get("cleanup_class") in CLEANUP_CLASSES:
                        cl["class"] = rec["cleanup_class"]                       # a stated class; the systematic assessment still overrides it when the effects contradict it
                    if cl["kind"] == "no_cleanup_required":
                        cl["conditions"] = [ctx.safe(x, 240) for x in rec.get("cleanup_conditions") or []]
                        if rec.get("cleanup_residue"):
                            cl["residue"] = [ctx.safe(x, 240) for x in rec["cleanup_residue"]]
                    if cb != "specification":
                        cl.update({"rule": ctx.safe(rec.get("cleanup_rule") or "source deduction", 300), "premises": [ctx.safe(x, 300) for x in rec.get("cleanup_premises") or []], "limitations": ["a deduction from source code by ME, not an explicit specification row", "valid only under the stated conditions and package"]})
                    if pv:
                        cl.update({"derivation": (prov or {}).get("derivation"), "proposal_status": pstat, "provenance": pv})
                    if rec.get("cleanup_effects"):
                        ce = rec["cleanup_effects"]
                        cl["effects"] = {"restores": [ctx.safe(x, 200) for x in ce.get("restores") or []], "also_affects": [ctx.safe(x, 240) for x in ce.get("also_affects") or []], "not_affected": [ctx.safe(x, 160) for x in ce.get("not_affected") or []],
                                         "differences": [ctx.safe(x, 240) for x in ce.get("differences") or []], "exact_inverse": bool(ce.get("exact_inverse")), "exact_only_if": ctx.safe(ce.get("exact_only_if") or "", 240) or None, "reference": ce.get("reference") or rec["source_reference"]}
                    if c["cleanup"]["source"] == "observed":
                        c["cleanup"].setdefault("alternatives", []).append(cl)
                    else:
                        c["cleanup"] = cl
                rec["_used"] = rec.get("_used", 0) + 1
        apply_control_effects(ctx, c)
        classify_cleanup(ctx, c)
        srcs = source_set(c)
        best = "specification_supplied" if "specification_supplied" in srcs else ("observed" if "observed" in srcs else ("inferred" if "inferred" in srcs else "unknown"))
        pts = [("expectation_" + best, CP.get("expectation_" + best, 0))]
        pts.append(("evidence_sealed" if c["seal_basis"] == "sealed_only" else "evidence_not_sealed", CP.get("evidence_sealed", 0) if c["seal_basis"] == "sealed_only" else 0))
        links = c["scope"].get("build_links") or []
        strong = bool(links) and all(l.startswith("inferred_R4_install_token") for l in links)
        pts.append(("identity_strong_chain" if strong else "identity_not_established", CP.get("identity_strong_chain", 0) if strong else 0))
        perf = c["kind"] in ("navigation_transition", "state_changing_operation", "recorded_sequence", "recorded_input", "workflow_replay", "permission_state_recorded", "permission_dialog_observed", "permission_dialog_answered", "permission_configuration_change")
        pts.append(("path_performed" if perf else "path_not_performed", CP.get("path_performed", 0) if perf else 0))
        total = sum(p for _, p in pts)
        lvl = "high" if total >= CT.get("high", 5) else ("medium" if total >= CT.get("medium", 3) else ("low" if total >= CT.get("low", 1) else "none"))
        c["evidence_confidence"] = {"level": lvl, "points": total, "factors": [{"factor": k, "points": p} for k, p in pts], "note": "confidence in the evidence behind the case; separate from priority and execution risk"}
        levels = [RK.get(x, "medium") for x in c["required_capabilities"]]
        risk = "high" if "high" in levels else ("medium" if "medium" in levels else "low")
        c["execution_risk"] = {"level": risk, "factors": [{"capability": x, "risk": RK.get(x, "medium")} for x in c["required_capabilities"]], "note": "the risk of EXECUTING the case later; separate from priority and confidence; assessed from the capabilities it needs, not from any run"}
        spec_e = [e for e in c["expected_results"] if e["source"] == "specification_supplied"]
        ded_e = [e for e in c["expected_results"] if e["source"] == "inferred" and e.get("derivation")]
        props = [e for e in spec_e + ded_e if str(e.get("proposal_status", "")).startswith("proposed")]
        cl_prop = str(c["cleanup"].get("proposal_status", "")).startswith("proposed")
        proposal = bool(props)
        c["expectation_sources"] = sorted(source_set(c))
        c["expectation_review"] = {"required": (not spec_e) or proposal or bool(ded_e),
                                   "meaning": ("no specification-supplied expectation: the expected result must be reviewed; an observed or inferred expectation is not specification-backed" + ("; the inferred expectation is a deduction from source code, not an explicit specification row" if ded_e else "") if not spec_e else
                                               ("the expectation is a PROPOSAL derived from documentation or source by ME and has not been reviewed by the owner" if proposal else "a specification reference is attached; the mapping of that reference to this case can still be reviewed"))}
        obs_e = [e for e in c["expected_results"] if e["source"] == "observed"]
        authority = "specification" if spec_e else ("source_deduction" if ded_e else ("regression_baseline" if obs_e else "none"))
        akind = {"specification": "specification_correctness", "source_deduction": "deduced_intent_unconfirmed", "regression_baseline": "regression_consistency", "none": "none"}[authority]
        review_blockers = []
        if authority == "none":
            review_blockers.append("no supported expectation: there is nothing yet to review (the expected result is unknown)")
        if any((p_.get("comparison") or {}).get("result") == "conflict" for p_ in c.get("preconditions") or []):
            review_blockers.append("a specification precondition conflicts with the recorded workflow precondition")
        conds = []
        if c["cleanup"]["source"] == "unknown":
            conds.append("cleanup is unknown")
        if c["cleanup"].get("effect_status") == "unconfirmed":
            conds.append("the effect of the linked cleanup is unconfirmed")
        elif c["cleanup"].get("effect_status") == "visible_only":
            conds.append("the effect of the linked cleanup is confirmed by a visible message only (the stored value is not verified)")
        for l in getattr(ctx, "links", []):
            if l.get("role") == "setup" and any(x.get("link") == l["id"] for x in c.get("step_plan") or []):
                conds.append("the effect of the linked setup is unconfirmed" if l["effect"] == "unconfirmed" else "the effect of the linked setup is confirmed by a visible message only (the stored value is not verified)")
        if (c["cleanup"].get("verification") or {}).get("free_text_declared"):
            conds.append("the cleanup link rests on free-text action reasons: declared, not verified")
        if any(x.get("link_tier") == "declared_free_text" for x in c.get("step_plan") or []):
            conds.append("the setup link rests on free-text action reasons: declared, not verified")
        for l in getattr(ctx, "links", []):
            if l["_conflicts"] and (any(x.get("link") == l["id"] for x in c.get("step_plan") or []) or any(y.get("id") == l["id"] for y in (c["cleanup"].get("links") or []))):
                conds.append("a link's expected confirmation was not found in the recorded captures (conflict kept)")
        msc = c["cleanup"].get("measured_scope")
        if msc and (msc.get("file_level_differences") or msc.get("system_state_differences")):
            conds.append("the cleanup left measured file-level or system-state differences: account-level restoration is not complete restoration")
        if c["seal_basis"] != "sealed_only":
            conds.append("evidence is not integrity-verified (unsealed or unverified seal)")
        if any(("identity is unverified" in q or "not established" in q or "weaker" in q) for q in c["qualifications"]):
            conds.append("identity or attribution is qualified")
        if proposal or cl_prop:
            conds.append("a specification or source-derived expectation or cleanup is a proposal not yet reviewed by the owner")
        if ded_e:
            conds.append("the expected result is a source deduction, not an explicit specification row")
        if (c.get("control_effect") or {}).get("writes"):
            conds.append("the source shows this control writes stored state (" + ", ".join(c["control_effect"]["writes"]) + "): it is not a navigation-only control")
        if c["cleanup"].get("class") == "isolated_state_required":
            conds.append("an isolated or disposable starting state is required (a snapshot measures state, it does not establish isolation)")
        ef = (c["cleanup"].get("effects") or {})
        if ef and not ef.get("exact_inverse"):
            conds.append("the cleanup is not an exact inverse: it also affects state this test did not change" if ef.get("also_affects") else "the cleanup is not an exact inverse")
        if c.get("dependencies"):
            conds.append("the case depends on state established elsewhere; the sessions are not joined")
        if authority == "regression_baseline":
            conds.append("the expected result is a recorded baseline: it shows consistency with a recorded run, not that the business behaviour is correct")
        if state_changing_case(c) and c["cleanup"]["source"] == "unknown":
            conds.append("a possibly state-changing operation has no evidenced cleanup")
        c["review_blockers"] = review_blockers
        c["review"] = {"reviewable": False, "authority": authority, "assertion_kind": akind, "evidence_confidence": c["evidence_confidence"]["level"],
                       "business_expectation": ("unknown: no specification, deduction or owner statement says what the business behaviour should be" if authority in ("regression_baseline", "none") else ("deduced from source by ME, not an explicit specification row" if authority == "source_deduction" else "specification-supplied (a proposal until the owner reviews it)" if proposal else "specification-supplied")),
                       "what_a_review_decides": {"specification": "whether the mapping of the specification to this case is right", "source_deduction": "whether the source deduction reflects the intended behaviour", "regression_baseline": "whether the recorded behaviour is acceptable as a regression baseline (this is NOT a statement that it is correct business behaviour)", "none": "nothing yet: supply an expectation"}[authority]}
        c["approval_conditions"] = conds
        if authority == "none":
            status = "candidate"
        elif review_blockers:
            status = "planned"
        else:
            status = "ready_for_review"
        c["status"] = status
        c["review"]["reviewable"] = status == "ready_for_review"
        ap = next((a for a in approvals if a.get("case_id") == c["id"]), None)
        if ap is not None:
            if status == "ready_for_review" and ap.get("approved_by") and ap.get("reference"):
                c["status"] = "approved"; c["approval"] = {"approved_by": ap["approved_by"], "reference": ap["reference"], "date": ap.get("date"), "scope": authority, "meaning": ({"specification": "approval of the plan and its specification-supplied expectation", "source_deduction": "approval of the plan with a source-deduced expectation (not a specification)", "regression_baseline": "acceptance of the recorded outcome as a regression baseline only; it does not say the business behaviour is correct"}[authority]) + "; it is not an authorization to execute"}; ap["_used"] = True
            else:
                ap["_rejected"] = ("only a case that is ready for review can be approved (this one is " + status + ")") if status != "ready_for_review" else "the approval record needs approved_by and reference"
        c["execution_readiness"] = {"authorized": False, "ready_for_execution": False,
                                    "reasons": ["no execution is authorized: an approved plan is not an authorization", "an execution needs the authorization named in future_execution_authorization"] + (["status is " + c["status"] + ", not approved"] if c["status"] != "approved" else []) + list(conds) + [("BLOCKED: " + b_["text"]) for b_ in c.get("execution_blockers") or []],
                                    "blocked": bool(c.get("execution_blockers"))}
    return ctx


def _spec_matches(rec, c):
    if rec.get("case_id"):
        return rec["case_id"] == c["id"]
    m = rec.get("match") or {}
    if not m:
        return False
    return all(c.get(k, c.get("scope", {}).get(k)) == v or (k == "category" and c.get("category") == v) or (k == "package" and c.get("scope", {}).get("package") == v) for k, v in m.items())


LINK_TIERS = {"recorded_link": "structured_record", "recorded_reason": "declared_free_text", "owner_statement": "owner_statement", "same_run_only": "none"}
LINK_BASES = {"recorded_link": "a structural link recorded in an existing record", "recorded_reason": "declared in the run's own action reasons (free text written by the agent), not a structural record",
              "owner_statement": "a statement supplied by the owner", "same_run_only": "same run only: applicability is NOT established"}


def load_links(ctx, path):
    """me.qa-links/1: explicit links of recorded actions to a workflow as setup, cleanup or a related sibling observation. A position in a run (earlier or later) is never a link."""
    ctx.links = []
    if not path:
        return
    d = M.read_json(path)
    if d.get("schema") != "me.qa-links/1":
        raise ValueError("the links file is not a me.qa-links/1 file")
    for r in d.get("records") or []:
        why = []
        rid = r.get("id")
        if r.get("role") not in ("setup", "cleanup", "sibling_observation"):
            why.append("role must be setup, cleanup or sibling_observation")
        if r.get("basis") not in LINK_BASES:
            why.append("basis must be one of " + ", ".join(sorted(LINK_BASES)) + " (a position in the run is not a link)")
        elif r.get("role") in ("setup", "cleanup") and r["basis"] == "same_run_only":
            why.append("a setup or cleanup link cannot rest on the same run alone")
        if "effect" in r:
            why.append("the effect is computed from effect_checks, not stated")
        run_ent = ctx.ents.get(eid_run_id(r.get("run")))
        if not run_ent:
            why.append("the run is not in the model")
        elif run_ent["attributes"].get("package") != r.get("package"):
            why.append("the run's package differs from the link's package")
        acts, detail = [], []
        if run_ent and not why:
            rd = run_data(ctx, run_ent)
            for aid in r.get("actions") or []:
                a = rd["actions"].get(aid)
                if not a:
                    why.append(f"action {aid} is not in the run's action records"); continue
                e = a.get("element") or {}
                detail.append({"id": aid, "type": a.get("type"), "label": safe_label(ctx, run_ent, e.get("label") or e.get("text"), e.get("class"), a.get("type"), 50), "outcome": a.get("outcome"), "reason": ctx.safe(scrub(ctx, run_ent, a.get("reason") or ""), 200) or None})
                if r.get("basis") == "recorded_reason" and not (a.get("reason") or "").strip():
                    why.append(f"action {aid} records no reason, so a recorded-reason link has nothing to rest on")
        if not r.get("actions"):
            why.append("no actions listed")
        ev = []
        for f in r.get("evidence") or []:
            pth = os.path.join(ctx.root, f.get("path", ""))
            if not os.path.isfile(pth) or M.sha256_file(pth) != f.get("sha256"):
                why.append(f"evidence file {f.get('path')} is missing or changed")
            else:
                ev.append(ctx.own_ref(f["path"], f.get("locator") or "file"))
        if not r.get("evidence"):
            why.append("no evidence files listed")
        checks_ok = []
        for ck in r.get("effect_checks") or []:
            pth = os.path.join(ctx.root, ck.get("path", ""))
            ok_ = False
            if os.path.isfile(pth):
                try:
                    doc = M.read_json(pth)
                    ok_ = ck.get("text") in {(e.get("text") or e.get("desc") or "").strip() for e in doc.get("elements") or [] if not e.get("editable")}
                    ev.append(ctx.own_ref(ck["path"], "json:/"))
                except (OSError, ValueError):
                    pass
            checks_ok.append(ok_)
        if why:
            gap(ctx, "link record", f"link record {rid} was not used: " + "; ".join(why), [], [], ["a link record whose run, actions, package and evidence resolve, with a recorded basis (not a position)"])
            continue
        effect = "visible_confirmed" if checks_ok and all(checks_ok) else "unconfirmed"
        conflicts = [f"the confirming text '{ck.get('text')}' was not found in {ck.get('path')}" for ck, o in zip(r.get("effect_checks") or [], checks_ok) if not o]
        ms = r.get("measured_scope")
        if ms is not None and not (ms.get("evidence") and ms.get("account_level")):
            gap(ctx, "link record", f"link record {rid}: measured_scope needs evidence and an account-level statement; it was ignored", [], [], ["the snapshot or diff files and an account-level statement"]); ms = None
        ctx.links.append(dict(r, _measured=ms, effect=effect, _tier=LINK_TIERS[r["basis"]], _conflicts=conflicts, _checks=[{"path": ck.get("path"), "text": ck.get("text"), "found": o} for ck, o in zip(r.get("effect_checks") or [], checks_ok)], _detail=detail, _evidence=ev, _strength=LINK_BASES[r["basis"]]))


def link_cleanup(ctx, v, links):
    if not links:
        return None
    steps = []; refs = []
    for l in links:
        steps.append("; ".join(f"{x['type']} '{x['label']}' (action {x['id']}" + (f", recorded reason: {x['reason']}" if x["reason"] else "") + ")" for x in l["_detail"]))
        refs += l["_evidence"]
    unconf = any(l["effect"] == "unconfirmed" for l in links)
    status = "unconfirmed" if unconf else "visible_only"
    return {"source": "observed", "kind": "restore", "rule": "QC4: recorded actions explicitly linked to this workflow as cleanup",
            "text": "perform the linked recorded cleanup actions: " + " | ".join(steps),
            "applies_to": {"package": v.get("package"), "workflow": v.get("id"), "run": links[0]["run"], "starting_condition": "the state left by the workflow in the linked run"},
            "links": [{"id": l["id"], "basis": l["basis"], "tier": l["_tier"], "strength": l["_strength"], "effect": l["effect"], "effect_note": ctx.safe(l.get("effect_note"), 200), "conflicts": l["_conflicts"]} for l in links],
            "measured_scope": next(({"account_level": ctx.safe(l["_measured"]["account_level"], 300), "file_level_differences": [ctx.safe(x, 200) for x in l["_measured"].get("file_level_differences") or []], "system_state_differences": [ctx.safe(x, 200) for x in l["_measured"].get("system_state_differences") or []],
                                  "not_measured": [ctx.safe(x, 200) for x in l["_measured"].get("not_measured") or []], "evidence": [ctx.safe(x, 200) for x in l["_measured"]["evidence"]],
                                  "meaning": "measured by snapshots before and after: account-level restoration is reported separately from file-level and system-state differences; an absent account is not complete restoration"} for l in links if l.get("_measured")), None),
            "verification": {"link_tiers": sorted({l["_tier"] for l in links}), "link_verified": False, "meaning": "a link is a recorded or declared association; it is never a verification that the cleanup restores anything", "effect_supported_by_captures": not unconf, "effect_unconfirmed": unconf,
                             "free_text_declared": any(l["_tier"] == "declared_free_text" for l in links), "conflicts": [c_ for l in links for c_ in l["_conflicts"]]}, "effect_status": status, "effect_checks": [c_ for l in links for c_ in l["_checks"]], "evidence": refs,
            "limitations": ["recorded once in one run; valid only from the state the linked run left, for the same package"] + (["the effect of the restoration is NOT confirmed by the run's evidence: whether the earlier state was restored is unknown"] if unconf else ["the restoration is confirmed by a visible message in the recorded captures only; the stored value itself is not verified"]) +
                           [f"link strength: {l['_strength']}" for l in links if l["basis"] != "recorded_link"] + ["no typing is replayed"]}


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
        return {"source": "observed", "kind": "restore", "rule": "QC3: the undo records the existing relationship note lists after this workflow",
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


def _bt(typ):
    return "input" if typ in ("input", "type") else typ


def _bk(key):
    """The element key without the on-screen position suffix a state record may add (key@x:y)."""
    return (key or "").split("@")[0]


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


def typed_values(ctx, run_ent):
    """Values that were typed in a run, as far as the run's own records show them: quoted in an action reason ("typed 'x'") or held as the text of an editable element in its captures. Used only to WITHHOLD them from a plan."""
    rid = run_ent["id"]
    if rid in ctx.typed_cache:
        return ctx.typed_cache[rid]
    vals = set(); rd = run_data(ctx, run_ent)
    for a in rd["actions"].values():
        for m_ in re.finditer(r"typed '([^']{1,80})'", a.get("reason") or ""):
            v = m_.group(1)
            if v and not v.startswith("<"):
                vals.add(v)
    for (_, _, _, doc) in rd["caps"]:
        for e in doc.get("elements") or []:
            if e.get("editable"):
                for k in ("text", "label"):
                    v = (e.get(k) or "").strip()
                    if len(v) >= 3 and v != (e.get("desc") or "") and not v.startswith("<") and v != (e.get("resource_id") or ""):
                        vals.add(v)
    if rd["dir"]:
        vals |= PV.typed_values_of_run_dir(os.path.join(ctx.root, rd["dir"]))
    ctx.typed_cache[rid] = sorted(vals, key=len, reverse=True)
    return ctx.typed_cache[rid]


def scrub(ctx, run_ent, text):
    t = text or ""
    for v in typed_values(ctx, run_ent):
        t = t.replace(v, "<typed value withheld>")
    return re.sub(r"typed '[^<'][^']*'", "typed '<withheld>'", t)


def safe_label(ctx, run_ent, label, cls, typ, limit=60, fallback="(unlabelled control)"):
    """A control label for a plan: an input control, an editable class (EditText) or a label containing a value typed in the run is never copied (an editable field's label can be what was typed)."""
    if typ in ("input", "type") or re.search(r"(?i)edittext|textfield|textinput|autocomplete", cls or ""):
        return "(label not copied)"
    if not label:
        return fallback
    t = scrub(ctx, run_ent, label) if run_ent else label
    return ctx.safe(t, limit) if t == label else "(label not copied)"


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
    chk = a.get("capture_check") or {}
    by_id = {c[1]: c for c in rd["caps"]}
    link = "time_heuristic"; fresh_rec = None
    if a.get("before_capture_id") in by_id and a.get("after_capture_id") in by_id and chk.get("brackets") == "yes" and chk.get("device_match") is not False:
        b, f = by_id[a["before_capture_id"]], by_id[a["after_capture_id"]]; link = "recorded_capture_ids"      # explicit ids written by the recorder, verified to bracket the action
        age = round(a["t_start"] - b[0], 1) if isinstance(a.get("t_start"), (int, float)) else None
        epb = (b[3] or {}).get("ts_epoch"); age = round(a["t_start"] - epb, 1) if isinstance(epb, (int, float)) and isinstance(a.get("t_start"), (int, float)) else age
        po = chk.get("pre_action_observation")
        if po and po.get("fingerprints_equal_to_before_capture") is True:
            fresh = f"the service re-observed the screen immediately before acting (in memory) and its fingerprints equal the before-capture's: the before-capture had the same screen fingerprints at that moment (it was {age} s old; fingerprints are structural hashes of layers l1-l3, not proof that every visible value was unchanged)"
        elif po and po.get("fingerprints_equal_to_before_capture") is False:
            fresh = f"the immediate pre-action observation differs from the before-capture ({age} s old): the before-capture may not show the state the action started from"
        else:
            fresh = f"no immediate pre-action observation was recorded; the before-capture is {age} s older than the action, and ordering alone does not show the exact state immediately before the action"
        epf = (f[3] or {}).get("ts_epoch"); epf = epf if isinstance(epf, (int, float)) else f[0]; adel = round(epf - a["t_end"], 1) if isinstance(epf, (int, float)) and isinstance(a.get("t_end"), (int, float)) else None
        if adel is not None:
            fresh += f"; the after-capture was taken {adel} s after the action ended, so it shows the screen at that later time and is not necessarily the immediate result of the action"
        fresh_rec = {"before_capture_age_s": age, "after_capture_delay_s": adel, "pre_action_observation": po, "statement": fresh, "ordering_is_not_freshness": True}
    else:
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
        tr_ = rd["trans"].get(aid); rec_ = ((tr_[0].get("from_capture"), tr_[0].get("to_capture")), tr_[1]) if tr_ else None      # the explorer's own transition record, written when the action ran
        heur_ = {"before": b[1], "after": f[1]}
        if rec_ is None or not (rec_[0][0] and rec_[0][1]):
            return {"status": "not_determinable", "link_basis": "time_heuristic", "heuristic_pair": heur_, "reason": "the pair would rest on a time heuristic alone and no recorded pair corroborates it, so no visible outcome is stated",
                    "refs": [b[2], f[2]]}
        if (b[1], f[1]) != rec_[0]:
            return {"status": "conflicting", "link_basis": "time_heuristic", "heuristic_pair": heur_, "transition_record_pair": {"before": rec_[0][0], "after": rec_[0][1], "record": rec_[1]},
                    "reason": f"the time heuristic selects captures {b[1]} and {f[1]} but the explorer's transition record names {rec_[0][0]} and {rec_[0][1]}; neither pair is verified to bracket the action, so none is used and no visible outcome is stated",
                    "refs": sorted({b[2], f[2]})}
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
    tv = typed_values(ctx, run_ent)
    withheld = [0]
    def short(xs):
        keep = []
        for x in xs:
            if len(x) > 40:
                continue
            if any(v in x or x in v for v in tv if len(v) >= 3):
                withheld[0] += 1; continue
            keep.append(ctx.safe(x, 40))
        return keep[:5]
    return {"status": "changed" if (layers or rem or add) else "no_difference_found", "link_basis": link, "freshness": fresh_rec, "pair_corroboration": ("the time-heuristic pair equals the explorer's transition record pair (neither verified to bracket the action)" if link == "time_heuristic" else None), "before_capture": b[1], "after_capture": f[1], "layers_changed": layers, "texts_removed": len(rem), "texts_added": len(add),
            "removed_short_labels": short(rem), "added_short_labels": short(add), "labels_withheld_as_typed_values": withheld[0], "signature": [fb.get("l1"), fb.get("l2"), fb.get("l3"), ff.get("l1"), ff.get("l2"), ff.get("l3")], "refs": [b[2], f[2]]}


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
        at = dict(a["attributes"])
        if any(re.search(pt, outcome or "") for pt in (ctx.rules.get("non_performed_outcome_patterns") or [])):
            ctx.not_performed.setdefault((st_from["attributes"].get("package"), ctx.device_serial(run_id)), []).append((outcome, scrub(ctx, run, (run_data(ctx, run)["actions"].get(a["key"]["action"]) or {}).get("reason")), a))
            continue                                                                                     # recorded as NOT performed: it is no transition and no coverage
        if not at.get("type"):
            tr0 = run_data(ctx, run)["trans"].get(a["key"]["action"])
            at["type"] = ((tr0[0].get("action") or {}).get("type") if tr0 else None) or "unknown"
        vis = visible_change(ctx, run, a["key"]["action"])
        occ_meta[a["id"]] = vis
        key = [st_from["attributes"].get("package"), ctx.device_serial(run_id), st_from["attributes"].get("family"), at.get("type"), at.get("element_key"), outcome, st_to["attributes"].get("family") if st_to else None, vis.get("signature")]
        groups.setdefault(d16(key), {"key": key, "occ": []})["occ"].append((a, st_from, st_to, run, outcome))
    ctx.performed = set()
    # inverse recorded actions inside one run: the same control whose visible effect reversed this one (an observed reversal, bound to that run)
    by_run_ctrl = {}
    for gk, g in groups.items():
        for (a, sf_, st_, run_, oc_) in g["occ"]:
            by_run_ctrl.setdefault((run_["id"], a["attributes"].get("element_key")), []).append((a, occ_meta[a["id"]], g["key"][2], g["key"][3]))
    def inverse_of(a, run_, fam_a, typ_a):
        mine = occ_meta[a["id"]].get("signature")
        if not mine or mine[:3] == mine[3:] or typ_a in ("back", "scroll", "unknown"):
            return None                                                                                  # navigation controls are never treated as undoing anything
        for (b, vb, fam_b, typ_b) in by_run_ctrl.get((run_["id"], a["attributes"].get("element_key")), []):
            sb = vb.get("signature")
            if b["id"] != a["id"] and fam_b == fam_a and typ_b == typ_a and sb and sb[:3] == mine[3:] and sb[3:] == mine[:3]:     # same control, same starting screen family, reversed visible effect
                return b
        return None
    for g in sorted(groups.values(), key=lambda x: canon(x["key"])):
        pkg, serial, fam, typ, ekey, outcome, tofam, sig = g["key"]
        a0, sf, stt, run0, _ = g["occ"][0]
        sdoc, sref = _state_doc(ctx, sf)
        act = _act_short(sf["attributes"].get("activity")); dact = _act_short(stt["attributes"].get("activity")) if stt else None
        label = safe_label(ctx, run0, a0["attributes"].get("element_label"), a0["attributes"].get("element_class"), typ)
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
            n = {"run": r_["key"]["run_id"], "action": a["key"]["action"], "explorer_reason": ctx.safe(scrub(ctx, r_, rec.get("reason") or ""), 120) or None}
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
        sc_sig = []
        if factors["storage_change"]:
            sc_sig.append({"kind": "storage_diff_reference", "strength": "structural", "note": "a storage diff declares this action as a reference (causation not established)"})
        nonget = sorted({ctx.ents[r["to"]]["key"].get("method") for a, *_ in g["occ"] for r in ctx.timing.get(a["id"], []) if ctx.ents[r["to"]]["key"].get("method") in ("POST", "PUT", "PATCH", "DELETE")})
        if nonget:
            sc_sig.append({"kind": "non_get_request_timing", "strength": "structural", "note": f"an exchange with method(s) {', '.join(nonget)} overlapped this action in time (timing only)"})
        lab_raw = a0["attributes"].get("element_label") or ""
        if typ not in ("input", "type") and any(re.search(pt, lab_raw) for pt in (ctx.rules.get("state_change_label_patterns") or [])):
            sc_sig.append({"kind": "label_wording_signal", "strength": "wording_signal", "note": "the control's label matches an English wording signal from the external rules: a signal, not a confirmed state change"})
        sc_class = "state_changing_signalled" if any(x["strength"] == "structural" for x in sc_sig) else ("state_changing_suspected" if sc_sig else "no_signal_found")
        is_sc = sc_class != "no_signal_found"
        factors["state_changing"] = is_sc
        state_change = {"classification": sc_class, "signals": sc_sig,
                        "note": ("treated as a possibly state-changing business operation: it may create, change or delete stored or server-side data, and navigation recovery does not undo it" if is_sc else
                                 "no state-change signal was found; that is not evidence that no persistent or server-side change occurs (a GET request does not prove harmlessness, and no visible change does not prove no stored change)")}
        caps = ["navigation"] + (["type_input"] if typ in ("input", "type") else []) + (["persistent_change"] if (factors["storage_change"] or is_sc) else [])
        hyp_ids = ctx.hyp.get((pkg, sf["attributes"].get("activity")), [])
        cleanup = None
        for (a, f_, t_, r_, oc) in g["occ"]:
            inv = inverse_of(a, r_, fam, typ)
            if inv is not None:
                vb = occ_meta[inv["id"]]
                cleanup = {"source": "observed", "kind": "restore", "rule": "QC1: an inverse recorded action of the same control in the same run",
                           "text": f"perform the same control again as run {r_['key']['run_id']} action {inv['key']['action']} did: it returned the visible screen condition to the one recorded before action {a['key']['action']} (captures {occ_meta[a['id']]['before_capture']} and {vb['after_capture']} have the same fingerprint layers)",
                           "applies_to": {"package": pkg, "device": serial, "run": r_["key"]["run_id"], "starting_condition": f"the visible screen condition of capture {occ_meta[a['id']]['before_capture']}"},
                           "evidence": [ctx.own_ref(ctx.evs[x["e"]]["file"], x["loc"]) for x in inv["evidence"][:1]] + [ctx.own_ref(rel, "json:/") for rel in (vb.get("refs") or [])],
                           "limitations": ["only the visible screen condition is shown to be restored: storage and server-side state are not shown to be restored", "recorded once in one run; it does not apply to another build, device or starting condition",
                                           "navigation recovery (for example Back) is not treated as undoing a persistent change", "no typing is replayed"]}
                break
        quals = []
        if not all(l.startswith("inferred_R4_install_token") for l in links):
            quals.append("build identity of the observing run(s) is not established by a strong chain (" + ", ".join(links) + ")")
        if is_sc and cleanup is None:
            cleanup = {"source": "unknown", "text": "cleanup of a possibly state-changing operation is not recorded: returning to the starting screen does not undo a stored or server-side change", "what_would_resolve": "a recorded restore, a specification-stated restore or an owner-supplied cleanup for this operation (navigation recovery does not undo it)"}
        cid1 = make_case(ctx, "Q1", "state_changing_operation" if is_sc else "navigation_transition", f"From the {act} screen, {typ} '{label}' ({cls}): explorer outcome {outcome}" + (" (same screen family)" if (tofam and tofam == fam) or outcome == "no_change" else "") + _vis_title(vis0) + (" [state-changing: " + sc_class.replace("_", " ") + "]" if is_sc else ""),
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
                  extra={"category": None, "linked_review_inputs": ({"phase13_hypotheses": hyp_ids, "meaning": "qualified review input only: a hypothesis raises care, it is not evidence of a vulnerability"} if hyp_ids else None), "outcome_semantics": semantics, "state_change": state_change, "control": {"type": typ, "class": a0["attributes"].get("element_class"), "label": label, "element_key": ekey, "resource_id": a0["attributes"].get("element_resource_id")}, "trigger_state": {"family": fam, "activity": act}}, authorization=([DEFAULT_AUTH, "the owner's authorization for a possibly state-changing operation: it may create, change or delete stored or server-side data (navigation recovery does not undo it); a scoped account policy naming the control may be needed"] if is_sc else None))
        ctx.tokens.setdefault(cid1, set()).update([("ctrl", pkg, serial, fam, _bt(typ), ekey)] + [("act", a["id"]) for a, *_ in g["occ"]])
        ctx.control_case[(pkg, serial, fam, _bt(typ), ekey)] = cid1
        ctx.performed.add((pkg, serial, fam, _bt(typ), ekey))
    for (pkg_, ser_), lst in sorted(ctx.not_performed.items(), key=lambda x: canon(x[0])):
        oc = {}; rs = {}
        for (o_, r_, a_) in lst:
            oc[o_] = oc.get(o_, 0) + 1
            k_ = ctx.safe(r_ or "no reason recorded", 90); rs[k_] = rs.get(k_, 0) + 1
        gap(ctx, "actions recorded as not performed", f"{len(lst)} action record(s) of {pkg_} on {ser_} say the action was NOT performed ({', '.join(f'{k}: {v}' for k, v in sorted(oc.items()))}): they are not transitions, were not planned as cases and are not coverage",
            [], [a_["id"] for (_, _, a_) in lst[:6]], ["a policy or authorization that permits those actions, or an owner decision"], {"counts": oc, "top_reasons": dict(sorted(rs.items(), key=lambda kv: -kv[1])[:5])})
    # untested candidate actions (pending) and excluded (skipped) actions
    pend, skipped = {}, {}
    for st in sorted(ctx.by_type.get("state", []), key=lambda x: x["id"]):
        doc, sref = _state_doc(ctx, st)
        if not doc:
            continue
        run = ctx.ents.get(eid_run(ctx, st)); serial = ctx.device_serial(run["id"]) if run else None
        for a in doc.get("actions") or []:
            k = (st["attributes"].get("package"), serial, st["attributes"].get("family"), _bt(a.get("type")), _bk(a.get("key")))
            if a.get("status") == "pending":
                if k in ctx.performed:
                    ctx.counters["pending_but_performed_in_another_run"] = ctx.counters.get("pending_but_performed_in_another_run", 0) + 1
                    continue
                pend.setdefault(k, []).append((st, a, sref))
            elif a.get("status") == "skipped":
                skipped.setdefault((st["attributes"].get("package"), serial), []).append((a, run))
    for k, occ in sorted(pend.items(), key=lambda x: canon(x[0])):
        pkg, serial, fam, typ, ekey = k
        st, a, sref = occ[0]
        run_c = ctx.ents.get(eid_run(ctx, st))
        label = safe_label(ctx, run_c, a.get("label"), (a.get("el") or {}).get("class"), typ)
        cls = ((a.get("el") or {}).get("class") or "control").split(".")[-1]
        act = _act_short(st["attributes"].get("activity"))
        cidc = make_case(ctx, "Q1", "candidate_untested_action", f"Candidate: from the {act} screen, {typ} '{label}' ({cls}) was offered but not performed in the recorded evidence",
                  k, given=[f"the application {pkg} is on the {act} screen (screen family {fam[:8] if fam else 'unknown'})"], when=[f"{typ} the control '{label}' ({cls})"],
                  then=["the expected result is unknown: the action was not performed in the recorded evidence"], expected=[], data_refs=["to be defined by the test author (no value recorded)"], capabilities=["navigation"] + (["type_input"] if typ in ("input", "type") else []),
                  factors={"candidate_untested": True, "linked_concern_hypothesis": bool(ctx.hyp.get((pkg, st["attributes"].get("activity"))))}, evidence=[ctx.own_ref(ctx.evs[sref["e"]]["file"], sref["loc"])], model_refs=[o_[0]["id"] for o_ in occ],
                  scope={"package": pkg, "device": serial, "runs": sorted({o[0]["key"]["run"] for o in occ}), "build_links": [], "occurrences": len(occ)}, quals=["an untested candidate: it was never performed, so nothing about its outcome is recorded"],
                  limits=["an offered but unperformed action: absence of a recorded result is not a result"], resolving=["performing the action in an authorized run, or an expected result supplied by the owner"], extra={"category": None, "linked_review_inputs": None, "control": {"type": typ, "class": cls, "label": label, "element_key": ekey}})
        ctx.tokens.setdefault(cidc, set()).add(("ctrl", pkg, serial, fam, _bt(typ), ekey))
        ctx.control_case[(pkg, serial, fam, _bt(typ), ekey)] = cidc
    for (pkg, serial), acts in sorted(skipped.items(), key=lambda x: canon(x[0])):
        reasons = {}
        for a, run_s in acts:
            r = ctx.safe(scrub(ctx, run_s, a.get("reason")) or "no reason recorded", 90); reasons[r] = reasons.get(r, 0) + 1
        gap(ctx, "excluded actions", f"{len(acts)} offered actions of {pkg} on {serial} were skipped (excluded by policy or safety, or unsupported); they are not planned as cases", [], [], ["a policy that permits them, or an owner decision"],
            {"counts": {"skipped": len(acts)}, "top_reasons": dict(sorted(reasons.items(), key=lambda kv: -kv[1])[:5])})


def eid_run_id(run_id):
    return M.eid("run", {"run_id": run_id})


def eid_run(ctx, st):
    return M.eid("run", {"run_id": st["key"]["run"]})


# ================================ Q2: forms and validation ================================
def render_steps(c):
    """`when` from the step plan; a role prefix appears only when the plan has more than plain workflow steps."""
    sp = c.get("step_plan") or []
    plain = all(x["role"] == "workflow_step" for x in sp)
    c["when"] = [x["text"] if plain else f"[{x['role']}] {x['text']}" for x in sp]


def render_form(c, spec_rec):
    """Steps for a form candidate: the target field and its category, a value or reference for every other field on the screen, and the submit control (or the explicit statement that it is not established)."""
    f = c["form"]; fd = (spec_rec or {}).get("field_data") or {}
    steps = [f"put a '{f['category_label']}' value into the field '{f['target_field']}'"]
    data = [f"field '{f['target_field']}': a synthetic value of the category '{f['category_label']}' chosen by the test author (never a real credential)" + ("; the field matches a secret-field pattern" if c.get("secret_field") else "")]
    for o in f["other_fields"]:
        t = fd.get(o)
        steps.append(f"put a value into the field '{o}'" + (f": {t}" if t else ": not specified by this case (a synthetic value or an account reference chosen by the test author)"))
        data.append(f"field '{o}': " + (t if t else "not specified by this case; a synthetic value or an account reference, never a stored credential"))
    sc_ = (spec_rec or {}).get("submit_control")
    if sc_:
        f["submit_control"] = sc_["label"]; f["submit_basis"] = "stated by " + str(sc_.get("reference"))
        steps.append(f"tap '{sc_['label']}' (the submit control, stated by {sc_.get('reference')})")
    elif f["submit_control"]:
        steps.append(f"tap '{f['submit_control']}' (a candidate submit control: it is the only control of the recorded screen whose label matches a submit pattern; that it submits this form is NOT established)")
    else:
        steps.append("submit: " + f["submit_basis"])
    c["when"] = steps; c["test_data_references"] = data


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
        fields_here = [(e.get("desc") or (e.get("resource_id") or "").split("/")[-1] or "(unlabelled field)") for e in doc.get("elements") or [] if e.get("editable")]
        controls_here = sorted({(a.get("label") or "").strip() for a in doc.get("actions") or [] if a.get("type") == "tap" and a.get("label") and len(a.get("label")) <= 40})
        for el in doc.get("elements") or []:
            if not el.get("editable"):
                continue
            fk = [pkg, serial, fam, el.get("class"), el.get("desc") or el.get("resource_id")]                  # never the label or text of an editable field: it can hold what was typed
            f = forms.setdefault(d16(fk), {"fk": fk, "els": [], "sts": [], "acts": [], "screen": None})
            f["els"].append(el); f["sts"].append((st, sref, run))
            if f["screen"] is None:
                f["screen"] = {"fields": sorted(set(fields_here)), "controls": controls_here}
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
        fcases = []
        seen = set()
        for (a, st_, sref_, run_, inp) in f["acts"]:
            ok = (a.get("outcome"), a.get("effect"))
            if ok in seen:
                continue
            seen.add(ok)
            dref = ("the account reference " + str(inp.get("account")) + " (rule " + str(inp.get("rule")) + "; the value is never stored)") if inp and inp.get("account") else ("a synthetic marker as typed by the recorded run (" + (("rule " + str((inp or {}).get("rule"))) if (inp or {}).get("rule") else "no data rule recorded") + "; the value is not stored)")
            cid2 = make_case(ctx, "Q2", "recorded_input", f"On the {act} screen, enter a value in the {short} '{label}': recorded outcome {a.get('outcome')} ({a.get('effect')})",
                      f["fk"] + ["recorded", a.get("outcome"), a.get("effect")], given=[f"the application {pkg} shows the {act} screen with the editable field '{label}' ({short})"], when=[f"type a value into '{label}' (data: {dref})"],
                      then=[f"the recorded outcome was '{a.get('outcome')}' with effect '{a.get('effect')}'"], expected=[{"source": "observed", "text": f"recorded outcome '{a.get('outcome')}' with effect '{a.get('effect')}'", "premises": ["a recorded input action of a performed run"], "note": "a recorded outcome, not a specification; whether the value was valid is not recorded"}],
                      data_refs=[dref], capabilities=["navigation", "type_input"] + (["account_use"] if inp and inp.get("account") else []), factors=dict(base_f, path_performed=True, auth_or_session=bool(inp and inp.get("account"))),
                      evidence=own + [ctx.own_ref(ctx.evs[sref_["e"]]["file"], sref_["loc"])], model_refs=[st_["id"]], scope=scope, quals=quals, limits=["the typed value is not recorded (redacted at collection); a secret field is never reproduced"] + (["the field matches a secret-field pattern: use a synthetic marker, never a real credential"] if secret else []),
                      resolving=[], authorization=[DEFAULT_AUTH] + (["an approved test account and its scoped account policy (reference only)"] if inp and inp.get("account") else []), extra={"category": None, "linked_review_inputs": None})
            ctx.tokens.setdefault(cid2, set()).add(("ctrl", pkg, serial, fam, _bt(a.get("type")), _bk(a.get("key"))))
            fcases.append(cid2)
        scr = f["screen"] or {"fields": [], "controls": []}
        subs = [c for c in scr["controls"] if any(re.search(pt, c) for pt in (ctx.rules.get("submit_control_patterns") or []))]
        submit = subs[0] if len(subs) == 1 else None
        tgt = (el.get("desc") or (el.get("resource_id") or "").split("/")[-1] or "(unlabelled field)")
        for c in cats:
            form = {"target_field": tgt, "category": c["id"], "category_label": c["label"], "other_fields": [x for x in scr["fields"] if x != tgt], "submit_control": submit, "submit_candidates": subs if len(subs) != 1 else [],
                    "submit_basis": ("the only recorded control of the screen whose label matches a submit pattern from the external rules" if submit else ("several controls match a submit pattern: " + ", ".join(subs) if subs else "no recorded control of the screen matches a submit pattern: the submit action is not established"))}
            cidf = make_case(ctx, "Q2", "form_input_candidate", f"Candidate: on the {act} screen, enter a '{c['label']}' value in the {short} '{label}'", f["fk"] + ["candidate", c["id"]],
                      given=[f"the application {pkg} shows the {act} screen with the editable field '{label}' ({short})"], when=["(rendered from the form description)"],
                      then=["the expected result is unknown: the application's validation behaviour for this category is not recorded"], expected=[], data_refs=["(rendered from the form description)"],
                      capabilities=["navigation", "type_input"], factors=dict(base_f, candidate_untested=True), evidence=own, model_refs=[x_[0]["id"] for x_ in f["sts"]], scope=scope, quals=quals + ["a generic category candidate: nothing about the application's validation was observed"] + (["the field matches a secret-field pattern: use a synthetic marker, never a real credential"] if secret else []),
                      limits=["a generic input category is a candidate idea, not an observation of this application"], resolving=["an expected validation result from a specification or the owner"], extra={"category": c["id"], "linked_review_inputs": None, "form": form, "secret_field": secret})
            render_form(ctx.cases[cidf], {})
            fcases.append(cidf)
        ctx.field_items.append({"package": pkg, "device": serial, "field": tgt, "family": fam, "cases": list(fcases), "recorded_input": bool(f["acts"]), "states": len(f["sts"])})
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
        step_plan = []
        run_ent0 = ctx.ents.get(eid_run_id((v.get("source") or {}).get("run")))
        for s in steps:
            el_ = s.get("element") or {}
            if s.get("type") in ("input", "type"):
                fid = el_.get("desc") or (el_.get("resource_id") or "").split("/")[-1] or "(unidentified field)"            # the field's description or id only: its label or text can hold what was typed
                rule_ = (s.get("input") or {}).get("rule")
                text_ = f"{s.get('type')} into the field '{ctx.safe(fid, 50)}'" + (f" (data: {ctx.safe(rule_, 40)}, by reference; no value in the plan)" if rule_ else " (data: a synthetic marker or reference; no value in the plan)")
            else:
                text_ = f"{s.get('type')} '{safe_label(ctx, run_ent0, el_.get('label') or el_.get('desc'), el_.get('class'), s.get('type'), 50)}'"
            step_txt.append(text_)
            step_plan.append({"role": "workflow_step", "text": text_, "source": "the recorded workflow step", "explorer_outcome": s.get("outcome"),
                              "control": ({"field": ctx.safe(fid, 50), "class": el_.get("class"), "element_key": el_.get("key")} if s.get("type") in ("input", "type") else {"type": s.get("type"), "label": safe_label(ctx, run_ent0, el_.get("label") or el_.get("desc"), el_.get("class"), s.get("type"), 50, ""), "class": el_.get("class"), "element_key": el_.get("key")})})
        run_ent = ctx.ents.get(eid_run_id((v.get("source") or {}).get("run")))
        wlinks = [ctx.run_link(run_ent["id"])] if run_ent else []
        wstrong = bool(wlinks) and all(l.startswith("inferred_R4_install_token") for l in wlinks)
        quals = ["the workflow record is not integrity-verified" if sref and ctx.evs[sref["e"]]["seal"]["state"] != "sealed_verified" else None,
                 None if wstrong else "build identity of the source run is not established by a strong chain (" + (", ".join(wlinks) if wlinks else "the source run is not in the model") + ")"]
        quals = [q for q in quals if q]
        wl = [l for l in getattr(ctx, "links", []) if l.get("workflow_id") == v.get("id") and l["package"] == pkg and (l["run"] == (v.get("source") or {}).get("run") or l["basis"] == "recorded_link")]
        setups = [l for l in wl if l["role"] == "setup"]; cleans = [l for l in wl if l["role"] == "cleanup"]; sibs = [l for l in wl if l["role"] == "sibling_observation"]
        wcleanup = link_cleanup(ctx, v, cleans); ncl = note_cleanup(ctx, v)
        if wcleanup and ncl:
            wcleanup["alternatives"] = [ncl]
        wcleanup = wcleanup or ncl
        expected = [{"source": "observed", "text": "the recorded final screen showed: " + ("; ".join(texts) or "(no text recorded)") + ("; and did not show: " + "; ".join(absent) if absent else "") + f"; recorded authentication state: {(post.get('auth_state') or {}).get('state', 'unknown')}",
                     "observed_texts": texts, "observed_absent_texts": absent, "premises": ["postconditions annotated after inspecting the recorded final screen (Phase 8) and checked against its hierarchy"], "note": "a recorded outcome, not a specification"}]
        for l in setups:
            own += l["_evidence"]
            for x in l["_detail"]:
                step_plan.insert(len([q for q in step_plan if q["role"] == "setup"]), {"role": "setup", "text": f"{x['type']} '{x['label']}'", "source": f"linked setup record {l['id']} ({l['_strength']}); effect {l['effect']}", "link": l["id"], "link_tier": l["_tier"], "link_verified": False, "reason": x["reason"],
                                                                                                         "effect_text": next((c_["text"] for c_ in l["_checks"] if c_["found"]), None) if x is l["_detail"][-1] else None})
        for l in sibs:
            own += l["_evidence"]
        cid3 = make_case(ctx, "Q3", "workflow_replay", f"Workflow '{ctx.safe(w['attributes'].get('name'), 60)}' ({v.get('kind')}): repeat the {len(steps)} recorded step(s)", [w["id"]],
                  given=[f"the application {pkg} is on screen family {str(pre.get('family'))[:8]} ({_act_short(pre.get('activity'))}) with authentication state {(pre.get('auth_state') or {}).get('state', 'unknown') if isinstance(pre.get('auth_state'), dict) else pre.get('auth_state', 'unknown')}", "an approved test account is available by reference (never a credential value)"],
                  when=step_txt, then=["the final screen matches the recorded postconditions (see the expected result and its source)"], expected=expected,
                  data_refs=[f"account reference {acct.get('ref')} (approved: {acct.get('approved')}); typed values are synthetic markers or references"], capabilities=["navigation", "type_input", "account_use"] + (["persistent_change"] if v.get("kind") in ("registration", "business_flow") else []),
                  factors={"path_performed": True, "auth_or_session": auth_kind, "form_input": any(s.get("type") in ("input", "type") for s in steps), "linked_concern_hypothesis": False},
                  evidence=own, model_refs=[w["id"]], scope={"package": pkg, "device": ctx.device_serial(run_ent["id"]) if run_ent else None, "runs": [(v.get("source") or {}).get("run")], "build_links": wlinks, "occurrences": 1}, quals=quals + [f"setup actions are linked by {l['_strength']} (effect {l['effect']})" for l in setups], cleanup=wcleanup,
                  limits=["a workflow records one sequence performed once; it says nothing about untested screens and actions", "gates are inferred by the workflow phase from screen signals"],
                  resolving=[], authorization=[DEFAULT_AUTH, "an approved test account and its scoped account policy: credentials are supplied by environment reference at execution and never stored in a plan"], extra={"category": v.get("kind"), "linked_review_inputs": None, "step_plan": step_plan, "related_records": [{"link": l["id"], "role": "sibling_observation", "basis": l["basis"], "strength": l["_strength"], "actions": l["_detail"], "applicability": "NOT established: shown for the reviewer, not used as cleanup or setup", "note": ctx.safe(l.get("effect_note"), 200)} for l in sibs]})
        ctx.wfdocs[cid3] = v
        ctx.workflow_case[w["id"]] = cid3
        c3 = ctx.cases[cid3]
        c3["workflow_meaning"] = {"kind": "business_workflow_record", "purpose": ctx.safe(w["attributes"].get("name"), 80), "workflow_kind": v.get("kind"),
                                  "purpose_basis": "the name and kind of a recorded workflow record annotated by an agent in an earlier phase; the purpose is declared, not verified by an owner or a specification"}
        qc = {}
        for cid_, toks_ in ctx.tokens.items():
            if cid_.startswith("Q1-") and cid_ in ctx.cases and ctx.cases[cid_]["kind"] == "state_changing_operation":
                for t_ in toks_:
                    if t_[0] == "act":
                        qc[t_[1]] = cid_
        sc_steps = sorted({qc[r["to"]] for r in ctx.rel_by_type.get("workflow_has_action", []) if r["from"] == w["id"] and r["to"] in qc})
        if sc_steps:
            c3["state_change"] = {"classification": "contains_state_changing_steps", "steps": sc_steps, "note": "one or more steps carry a state-change signal: the workflow may create, change or delete stored or server-side data; signals justify caution and never prove harmlessness or full restoration"}
            if "persistent_change" not in c3["required_capabilities"]:
                c3["required_capabilities"].append("persistent_change")
            c3["_factors"]["state_changing"] = True
            c3["future_execution_authorization"].append("the owner's authorization for possibly state-changing steps (navigation recovery does not undo them)")
        render_steps(ctx.cases[cid3])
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
                          cleanup={"source": "inferred", "kind": "restore", "text": f"restore {sh} to the recorded earlier state {json.dumps(f.get('before'))[:100]}", "rule": "QC2: the recorded 'before' state of the operation is the state to restore", "premises": ["the operation record's before state"], "limitation": "a decision label may not be restorable without clearing application data", "applies_to": {"package": pk, "device": dv, "starting_condition": "the platform permission state recorded before the operation"}, "evidence": refs([r])},
                          extra={"category": sh, "linked_review_inputs": {"surface_result": r["id"]}})
            elif ev_ == "configuration_change":
                make_case(ctx, "Q4", "permission_configuration_change", f"Change {sh} ({f.get('action')}) with the permission command: recorded platform state afterwards", r["id"], given=[f"{pk} on {dv}; recorded state before: {json.dumps(f.get('before'))[:120]}"], when=[f"{f.get('action')} {sh} through the platform permission command"],
                          then=[f"the platform records state/decision {json.dumps(f.get('after'))[:140]}"], expected=[{"source": "observed", "text": f"after the change the platform recorded {json.dumps(f.get('after'))[:160]}", "premises": ["an operation record of a configuration change by the authorized operation"], "note": "a configuration change, not behaviour of the application"}],
                          data_refs=["no test data"], capabilities=["permission_change"], factors={"path_performed": True, "permission_dependent": True}, evidence=refs([r]), model_refs=[], scope=sc, quals=common_q, limits=["a configuration change made by the operation: not application behaviour"], resolving=[], authorization=auth,
                          cleanup={"source": "inferred", "kind": "restore", "text": f"restore {sh} to the recorded earlier state {json.dumps(f.get('before'))[:100]}", "rule": "QC2: the recorded 'before' state of the operation is the state to restore", "premises": ["the operation record's before state"], "limitation": "a decision label may not be restorable without clearing application data", "applies_to": {"package": pk, "device": dv, "starting_condition": "the platform permission state recorded before the operation"}, "evidence": refs([r])},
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
        ctx.offline_case[pkg] = make_case(ctx, "Q5", "candidate_network_failure", f"Candidate: start {pkg} with no network connectivity", [pkg, "offline_start"], given=[f"{pkg} is installed; the network path is unavailable"], when=["launch the application and use its first screens"],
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
        if r.get("basis") == "source_deduction" and (not str(r.get("rule") or "").strip() or not r.get("premises") or r.get("provenance") is None):
            gap(ctx, "expectation record", f"expectation record {r.get('id')} was not used: a source deduction needs a rule, premises and provenance files", [], [], ["the rule, its premises and the source files the deduction rests on"])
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



# ================================ journeys: workflow-first planning, recorded sequences, contracts ================================
def rule_sequences(ctx):
    """Recorded sequences: consecutive PERFORMED actions of one run whose states connect (the next action starts where the previous one ended). They are recorded, not annotated workflows: no postconditions,
    no purpose. A journey is never built from disconnected screens, and no inferred candidate workflow is generated here (an inferred journey would need a recorded link or an owner statement)."""
    act_case = {}
    for cid, toks in ctx.tokens.items():
        if cid.startswith("Q1-"):
            for t in toks:
                if t[0] == "act":
                    act_case[t[1]] = cid
    outc = {}
    for o in ctx.obs:
        if o["kind"] == "executed":
            outc[o["subject"]] = (o["value"] or {}).get("outcome")
    byrun = {}
    for aid, rid in ctx.action_run.items():
        if aid in ctx.rel_from and aid in act_case:
            byrun.setdefault(rid, []).append(aid)
    minlen = int(ctx.rules.get("sequence_min_length") or 3)
    ctx.sequence_fragments = 0
    for rid, al in sorted(byrun.items()):
        al.sort(key=lambda x: int(re.sub(r"\D", "", ctx.ents[x]["key"]["action"]) or 0))
        chains, cur = [], []
        for aid in al:
            if cur:
                prev = cur[-1]; exp = ctx.rel_to.get(prev) or ctx.rel_from.get(prev)
                if ctx.rel_from.get(aid) == exp:
                    cur.append(aid); continue
                chains.append(cur); cur = []
            cur = [aid]
        if cur:
            chains.append(cur)
        run = ctx.ents[rid]; pkg = run["attributes"].get("package"); serial = ctx.device_serial(rid)
        for ch in chains:
            if len(ch) < minlen:
                ctx.sequence_fragments += 1; continue
            cases = [ctx.cases[act_case[a]] for a in ch]
            steps = []
            for n, (a, c) in enumerate(zip(ch, cases), 1):
                v = next((x for x in c["outcome_semantics"]["visible_change"] if x["action"] == ctx.ents[a]["key"]["action"] and x["run"] == run["key"]["run_id"]), None)
                oc_ = outc.get(a)
                steps.append({"role": "sequence_step", "text": c["when"][0], "source": "recorded action " + ctx.ents[a]["key"]["action"] + " of run " + run["key"]["run_id"], "case_ref": c["id"], "explorer_outcome": oc_, "control": c.get("control"),
                              "visible_change_status": (v or {}).get("status", "not_determinable"), "state_changing": state_changing_case(c)})
            sc_any = any(x["state_changing"] for x in steps)
            caps = sorted({k for c in cases for k in c["required_capabilities"]})
            ev = []
            for c in cases:
                ev += c["evidence"][:2]
            lab = lambda c: (c.get("control") or {}).get("label") or (c.get("control") or {}).get("field") or "control"
            cid = make_case(ctx, "Q3", "recorded_sequence", f"Recorded sequence of {len(ch)} performed steps in run {run['key']['run_id']}: {lab(cases[0])} ... {lab(cases[-1])}" + (" [contains possibly state-changing steps]" if sc_any else ""),
                            [run["key"]["run_id"], ch[0], ch[-1]], given=[f"the application {pkg} is on the screen where the first recorded step started (screen family {str((cases[0].get('trigger_state') or {}).get('family'))[:8]})", "the application and device state before the run are not recorded beyond that screen"],
                            when=[x["text"] for x in steps], then=["each step ends as recorded (explorer outcome per step); no end-to-end business outcome is recorded for this sequence"],
                            expected=[{"source": "observed", "text": "per-step explorer outcomes: " + ", ".join(str(x["explorer_outcome"]) for x in steps), "premises": [f"{len(ch)} consecutive performed actions of one run with state continuity"], "note": "a recorded sequence, not an annotated workflow: it has no postconditions and no stated purpose; it shows regression consistency only"}],
                            data_refs=["as for each step case (no values in the plan)"], capabilities=caps, factors={"path_performed": True, "state_changing": sc_any, "form_input": any(x["control"] and "field" in (x["control"] or {}) for x in steps), "auth_or_session": any(ctx.wf_of_action.get(a) for a in ch)},
                            evidence=ev, model_refs=[a for a in ch], scope={"package": pkg, "device": serial, "runs": [run["key"]["run_id"]], "build_links": [ctx.run_link(rid)], "occurrences": 1},
                            quals=["a recorded sequence: not an annotated workflow (no postconditions, no purpose)"] + (["build identity of the run is not established by a strong chain (" + ctx.run_link(rid) + ")"] if not ctx.run_link(rid).startswith("inferred_R4_install_token") else []),
                            limits=["only consecutive performed steps with state continuity are joined; screens or runs that do not connect are never joined into a journey", "the end-to-end business expectation is unknown"], resolving=[],
                            authorization=[DEFAULT_AUTH] + (["the owner's authorization for possibly state-changing steps (navigation recovery does not undo them)"] if sc_any else []),
                            extra={"category": "recorded_sequence", "linked_review_inputs": None, "step_plan": steps, "journey_kind": "recorded_sequence",
                                   "workflow_meaning": {"kind": "recorded_sequence", "purpose": None, "purpose_basis": "none: consecutive performed actions of one run have no stated purpose and are not a business workflow"}})
            ctx.tokens.setdefault(cid, set()).update(("act", a) for a in ch)
            ctx.journeys.append({"kind": "recorded_sequence", "case_id": cid, "package": pkg, "run": run["key"]["run_id"], "steps": len(ch), "state_changing_steps": sum(1 for x in steps if x["state_changing"]), "basis": "consecutive performed actions with state continuity; not annotated as a workflow"})



def _observed_identity(ctx, spec, kind):
    """Identity of a control or field as OBSERVED on a captured screen of an earlier run (class, label or field key, capture, hash). It is never a locator and the contract row was not exercised there. Editable text is never read."""
    ob = (spec or {}).get("observed_in") or {}
    pth = os.path.join(ctx.root, ob.get("path", ""))
    if not os.path.isfile(pth):
        return None, f"{ob.get('path')} is missing"
    doc = M.read_json(pth)
    for el in doc.get("elements") or []:
        edit = str(el.get("class", "")).endswith("EditText")
        if kind == "field" and edit and el.get("desc") and el.get("desc") == spec.get("field_key"):
            ident = {"field_key": el["desc"], "class": el.get("class")}
        elif kind == "control" and not edit and el.get("text") == spec.get("label") and str(el.get("class", "")).endswith("Button"):
            ident = {"label": ctx.safe(el.get("text"), 80), "class": el.get("class"), "content_desc": el.get("desc") or None}
        else:
            continue
        ident.update({"observed_in": {"path": ob["path"], "capture": doc.get("id"), "sha256": M.sha256_file(pth), "screen_activity": doc.get("activity")}, "exercised_for_this_row": False,
                      "binding": "the identity of an element visible on a captured screen of an earlier run; this contract row was not exercised there; a later phase must bind it on the live screen"})
        return ident, None
    return None, f"no matching element in {ob.get('path')}"


def rule_spec_only(ctx):
    """Specification-only proposals (Q7): one case per supplied contract row that no recorded run exercised. They cite the exact contract row and source lines, say runtime_observation is not_observed, carry NO control,
    locator or recorded outcome, and are proposals: approval and execution authorization stay separate."""
    so = getattr(ctx, "spec_only", None)
    if not so:
        return
    pkg = so.get("package")
    for r in so.get("rows") or []:
        why = []
        cref = r.get("contract_ref") or {}
        for f in [cref] + list(r.get("source_refs") or []):
            pth = os.path.join(ctx.root, f.get("path", ""))
            if not os.path.isfile(pth) or M.sha256_file(pth) != f.get("sha256"):
                why.append(f"{f.get('path')} is missing or changed")
        if r.get("basis") not in ("explicit_contract", "source_deduction") or not r.get("expected") or not cref.get("locator"):
            why.append("a row needs basis explicit_contract or source_deduction, an expected result and the exact contract locator")
        if why:
            gap(ctx, "specification-only row", f"row {r.get('id')} was not planned: " + "; ".join(why), [], [], ["the contract row with an unchanged file and the exact locator"])
            continue
        ev = [ctx.own_ref(cref["path"], cref["locator"])] + [ctx.own_ref(f["path"], "file") for f in r.get("source_refs") or []]
        ded = r["basis"] == "source_deduction"
        files = [{"path": f["path"], "sha256": f["sha256"], "locator": f.get("locator"), "verified_at_build": True} for f in [cref] + list(r.get("source_refs") or [])]
        e = {"source": "inferred" if ded else "specification_supplied", "text": ctx.safe(r["expected"], 400), "reference": f"{cref['path']} {cref['locator']}", "record_id": r["id"], "proposal_status": "proposed_not_owner_reviewed",
             "derivation": "contract_row" if not ded else "source_deduction", "provenance": {"files": files, "mapping_basis": ctx.safe(r.get("mapping_basis") or "the contract row is the case", 300), "derived_by": "ME (Claude): a proposal from the contract row; not reviewed by the owner"}}
        if ded:
            e.update({"rule": ctx.safe(r.get("rule") or "source deduction", 300), "premises": [ctx.safe(x, 300) for x in r.get("premises") or ["the cited source lines"]], "note": "a deduction from source code by ME, NOT an explicit contract row"})
        cl = r.get("cleanup") or {}
        cleanup = None
        if cl:
            cleanup = {"source": "specification_supplied" if cl.get("basis", "specification") == "specification" else "inferred", "kind": cl.get("kind") or "restore", "text": ctx.safe(cl["text"], 300), "reference": cl.get("reference") or e["reference"],
                       "applies_to": {"package": pkg, "starting_condition": ctx.safe(cl.get("applies_when") or "as defined by the cited rows", 240)}, "derivation": e["derivation"], "proposal_status": "proposed_not_owner_reviewed", "provenance": e["provenance"]}
            if cleanup["source"] == "inferred":
                cleanup.update({"rule": ctx.safe(cl.get("rule") or "source deduction", 300), "premises": [ctx.safe(x, 300) for x in cl.get("premises") or []], "limitations": ["a deduction from source code by ME, not an explicit contract row"]})
            if cleanup["kind"] == "no_cleanup_required":
                cleanup["conditions"] = [ctx.safe(x, 240) for x in cl.get("conditions") or []]
                cleanup["residue"] = [ctx.safe(x, 200) for x in cl.get("residue") or []]
            if cl.get("effects"):
                ce = cl["effects"]
                cleanup["effects"] = {"restores": [ctx.safe(x, 200) for x in ce.get("restores") or []], "also_affects": [ctx.safe(x, 240) for x in ce.get("also_affects") or []], "not_affected": [ctx.safe(x, 160) for x in ce.get("not_affected") or []],
                                      "differences": [ctx.safe(x, 240) for x in ce.get("differences") or []], "exact_inverse": bool(ce.get("exact_inverse")), "exact_only_if": ctx.safe(ce.get("exact_only_if") or "", 240) or None, "reference": ce.get("reference") or e["reference"]}
        caps = list(r.get("capabilities") or ["navigation"])
        auth = [DEFAULT_AUTH] + [ctx.safe(x, 300) for x in r.get("authorization_extra") or []]
        sc = r.get("state_change") or {"classification": "no_signal_found", "note": "no state-change statement for this row; no signal is not evidence that nothing is stored"}
        steps, fdata, extra_ev, miss = [], [], [], []
        for fld in r.get("fields") or []:
            ident, w_ = _observed_identity(ctx, fld, "field")
            if w_:
                miss.append(w_)
            steps.append({"n": len(steps) + 1, "role": "input_field", "intent": ctx.safe(fld.get("intent") or f"enter the value for the field '{fld.get('name')}'", 300), "control_identity": ident, "identity_unresolved": w_, "data_reference": ctx.safe(fld.get("data_reference"), 200), "secret_field": bool(fld.get("secret")),
                          "binding_note": "the field identity is observed on an earlier captured screen; the value comes from the named private reference and is never stored in the plan"})
            fdata.append(ctx.safe(f"{fld.get('name')}: {fld.get('data_reference')}", 300))
            if ident:
                extra_ev.append(ctx.own_ref(ident["observed_in"]["path"], "file"))
        if r.get("control"):
            ident, w_ = _observed_identity(ctx, r["control"], "control")
            if w_:
                miss.append(w_)
            steps.append({"n": len(steps) + 1, "role": "submit" if r.get("fields") else "action", "intent": ctx.safe(r.get("event"), 300), "control_identity": ident, "identity_unresolved": w_,
                          "binding_note": "the control identity is observed on an earlier captured screen; this contract row was not exercised there; a later phase must bind it on the live screen"})
            if ident:
                extra_ev.append(ctx.own_ref(ident["observed_in"]["path"], "file"))
        if not steps:
            steps = [{"n": 1, "role": "contract_event", "intent": ctx.safe(r.get("event"), 300), "control": None, "binding_note": "no recorded run exercised this contract row: the control, its attributes and any locator are NOT known; a later phase must bind them from the application"}]
        if miss:
            gap(ctx, "specification-only row", f"row {r.get('id')}: control identity not resolved: " + "; ".join(miss), [], [], ["the captured screen that shows the control, with an unchanged file"])
        ev = ev + [x for i_, x in enumerate(extra_ev) if x not in extra_ev[:i_] and x not in ev]
        stc = r.get("starting_condition") or {}
        start = None
        if stc:
            ob_ = stc.get("observed_screen") or {}
            found_, missing_ = [], []
            pth_ = os.path.join(ctx.root, ob_.get("path", ""))
            if os.path.isfile(pth_):
                seen_ = {str(e_.get("text") or "") for e_ in M.read_json(pth_).get("elements") or [] if not str(e_.get("class", "")).endswith("EditText")}
                for t_ in ob_.get("texts") or []:
                    (found_ if t_ in seen_ else missing_).append(ctx.safe(t_, 80))
            else:
                missing_ = [f"{ob_.get('path')} is missing"]
            start = {"screen": ctx.safe(stc.get("screen"), 160), "supported_when": [ctx.safe(x, 240) for x in stc.get("supported_when") or []], "basis": ctx.safe(stc.get("basis") or "documented_contract", 120), "reference": stc.get("reference") or e["reference"],
                     "screen_observed_in": {"path": ob_.get("path"), "texts_found": found_, "texts_missing": missing_}}
            if missing_:
                gap(ctx, "specification-only row", f"row {r.get('id')}: the starting screen texts were not all found in the cited capture: {missing_}", [], [], ["the captured screen that shows the starting screen"])
            elif ob_.get("path"):
                ev = ev + [x for x in [ctx.own_ref(ob_["path"], "file")] if x not in ev]
        if cleanup is not None:
            cleanup["residual_state"] = [ctx.safe(x, 240) for x in cl.get("residual_state") or []]
        given = [f"the application {pkg} is in the state named by the contract row: {ctx.safe(r.get('from'), 200)}"] + ([f"starting screen: {start['screen']}; supported when: " + "; ".join(start["supported_when"])] if start else []) + [ctx.safe(x["text"], 240) + f" [{x.get('basis') or 'documented_contract'}]" for x in r.get("preconditions") or []]
        cid = make_case(ctx, "Q7", "specification_only_proposal", f"Specification-only proposal ({r['id']}): {ctx.safe(r.get('event'), 120)}", [pkg, "spec_only", r["id"]], given=given, when=([f"{x['intent']} ({'field' if x['role'] == 'input_field' else 'control'} identity observed on an earlier captured screen; not exercised for this row)" for x in steps] if any(x.get("control_identity") for x in steps) else [ctx.safe(r.get("event"), 300) + " (a contract event: no control is recorded)"]),
                        then=["the expected result of the contract row applies (see the expected results); runtime behaviour was not observed"], expected=[e], data_refs=fdata or [ctx.safe(x, 300) for x in r.get("data_references") or ["no typed value is named by the row"]], cleanup=cleanup,
                        capabilities=caps, authorization=auth, factors={"state_changing": sc.get("classification") in ("state_changing_declared", "state_changing_signalled"), "permission_dependent": False},
                        evidence=ev, model_refs=[], scope={"package": pkg, "device": None, "runs": [], "build_links": [], "occurrences": 0},
                        quals=["a specification-only proposal: no recorded run exercised this contract row; nothing was observed", "the application build and device are not part of this proposal's evidence"],
                        limits=["a proposal, not a performed workflow", "controls and locators are unknown until a later phase binds them", "the contract states the application's intended behaviour; whether the installed build follows it is unverified"], resolving=["a later authorized execution that observes the behaviour"],
                        extra={"category": "specification_only", "linked_review_inputs": None, "runtime_observation": {"state": "not_observed", "meaning": "no recorded run exercised this contract row; no outcome, control or locator was observed"},
                               "state_change": {"classification": sc["classification"], "note": ctx.safe(sc.get("note"), 300), "signals": ([{"kind": "specification_declares_state_change", "strength": "structural", "note": ctx.safe(sc.get("note"), 240), "reference": sc.get("reference")}] if sc.get("classification") == "state_changing_declared" else [])},
                               "contract_rows": [r.get("contract_row_id") or r["id"]], "variant": r.get("variant"), "starting_condition": start, "dependencies": [{"text": ctx.safe(d["text"], 240), "reference": d.get("reference") or e["reference"], "basis": d.get("basis") or "documented_contract", "joined_sessions": False, "note": "a dependency on state another session or step is expected to have established; the sessions are NOT joined"} for d in r.get("dependencies") or []] or None,
                               "execution_blockers": [{"text": ctx.safe(b["text"], 300), "resolution": ctx.safe(b["resolution"], 300), "source": e["reference"]} for b in r.get("execution_blockers") or []] or None, "steps_override": steps})
        c = ctx.cases[cid]
        for k in ("dependencies", "execution_blockers"):
            if c.get(k) is None:
                c.pop(k, None)


def contracts(ctx):
    """Assertion and action contracts per case. They carry what a later phase needs to bind and verify; they contain no executable locator and nothing runs here."""
    OBS = {"navigation_transition": "the explorer's screen-family classification after the action and the visible control/text change between the nearest captures",
           "state_changing_operation": "the explorer's screen-family classification after the operation and the visible change; stored or server-side effects are NOT observed",
           "recorded_sequence": "per step, the explorer's outcome class and the visible change; no end-to-end outcome is recorded",
           "recorded_input": "the explorer's recorded outcome and effect of the input", "workflow_replay": "the final screen's recorded postcondition texts (visible and absent)",
           "form_input_candidate": "the screen shown after submission (message texts) once an expectation is supplied", "candidate_untested_action": "the result of the action, which was never observed",
           "candidate_screen_signal": "the application behaviour on this screen, which is not recorded", "candidate_error_response": "the application behaviour when the server answers with an error, which is not recorded",
           "candidate_network_failure": "the application behaviour without a network, which is not recorded",
           "specification_only_proposal": "the behaviour named by the contract row, which no recorded run exercised (runtime observation: not_observed)"}
    AUTH = {"specification_supplied": "specification", "inferred": "source_deduction", "observed": "regression_baseline", "unknown": "none"}
    for c in ctx.cases.values():
        cs = c["scope"]; subj = {"package": cs.get("package"), "device": cs.get("device"), "runs": cs.get("runs"), "build_links": cs.get("build_links"), "occurrences": cs.get("occurrences")}
        trig = c.get("trigger_state") or {"description": c["given"][0] if c["given"] else None}
        asr = []
        for n, e in enumerate(c["expected_results"], 1):
            auth = AUTH[e["source"]]
            asr.append({"id": f"{c['id']}-A{n}", "kind": "case", "expected": e["text"], "expectation_source": e["source"], "reference": e.get("reference") or ("; ".join((e.get("premises") or [])[:2]) or "recorded evidence of this case"), "authority": auth,
                        "assertion_kind": {"specification": "specification_correctness", "source_deduction": "deduced_intent_unconfirmed", "regression_baseline": "regression_consistency", "none": "none"}[auth],
                        "preconditions": list(c["given"]), "trigger_state": trig, "observable_outcome": OBS.get(c["kind"], "the behaviour named by the case, as far as it is recorded"), "scope": subj,
                        "uncertainty": (c["qualifications"] + c["limitations"])[:4], "business_expectation": ("unknown" if auth in ("none", "regression_baseline") else auth)})
        for n, st in enumerate(c.get("step_plan") or [], 1):
            oc = st.get("explorer_outcome")
            eff = st.get("effect_text")
            known = oc is not None or eff is not None
            asr.append({"id": f"{c['id']}-S{n}", "kind": "per_step", "step": n, "role": st["role"], "expected": (f"regression baseline: the recorded capture after this step shows '{eff}' (a visible message, not a stored value)" if eff else (f"regression baseline: the explorer recorded outcome class '{oc}' for this step" if known else "unknown: no per-step observable outcome is recorded")),
                        "expectation_source": "observed" if known else "unknown", "reference": st.get("source"), "authority": "regression_baseline" if known else "none", "assertion_kind": "regression_consistency" if known else "none",
                        "observable_outcome": (("the visible confirmation text in the recorded capture" if eff else "the explorer's outcome class for this step") + (f"; visible change status: {st['visible_change_status']}" if st.get("visible_change_status") else "")) if known else "none recorded (explicit unknown assertion)",
                        "scope": subj, "uncertainty": ["a per-step outcome class is structural: it says nothing about visible text, stored data or business correctness"], "business_expectation": "unknown"})
        c["assertions"] = asr
        det = []
        if c.get("steps_override"):
            det = c.pop("steps_override")
        elif c.get("step_plan"):
            for n, st in enumerate(c["step_plan"], 1):
                det.append({"n": n, "role": st["role"], "intent": st["text"], "control": st.get("control"), "source": st.get("source")})
        elif c.get("control"):
            det.append({"n": 1, "role": "action", "intent": c["when"][0] if c["when"] else None, "control": c["control"]})
        elif c.get("form"):
            f = c["form"]
            det.append({"n": 1, "role": "target_field", "intent": c["when"][0], "control": {"field": f["target_field"], "category": f["category"]}})
            for k, o in enumerate(f["other_fields"], 2):
                det.append({"n": k, "role": "other_field", "intent": c["when"][k - 1] if k - 1 < len(c["when"]) else None, "control": {"field": o}})
            det.append({"n": len(det) + 1, "role": "submit", "intent": c["when"][-1], "control": ({"label": f["submit_control"]} if f["submit_control"] else None), "binding_note": f["submit_basis"]})
        else:
            det = [{"n": n, "role": "step", "intent": w, "control": None, "binding_note": "no control is recorded for this step: it cannot be bound from the plan alone"} for n, w in enumerate(c["when"], 1)]
        for d in det:
            d.setdefault("binding_note", "an executable locator is not part of the plan: a later phase binds the control from these attributes against the target build" if d.get("control") else "no control attributes recorded")
        c["steps_detail"] = det
        setup = [x for x in c.get("step_plan") or [] if x["role"] == "setup"]
        c["phase15_must_verify"] = [
            {"check": "control_binding", "detail": [d["control"] for d in det if d.get("control")][:12] or "no control attributes recorded: binding cannot be verified from this plan"},
            {"check": "setup_actually_performed", "detail": ([x["text"] for x in setup] if setup else ["the preconditions: " + "; ".join(c["given"][:3])]), "note": "setup must be shown performed in the execution record, not assumed"},
            {"check": "assertion_state_reached", "detail": trig, "note": "the trigger state of each assertion must be shown reached before it is evaluated"},
            {"check": "generated_code_matches_plan", "detail": "every step, data reference and assertion of this case appears in the generated test, none added, none dropped"},
            {"check": "execution_sensitivity", "detail": "a perturbed variant (negative control) must make each assertion fail, otherwise it is vacuous; not run in this phase"}]



# ================================ planning coverage ledger and deterministic findings ================================
DISPOSITIONS = ("linked_to_planned_case", "candidate_requiring_information", "blocked", "excluded_with_reason", "unsupported", "unaccounted")


def build_ledger(ctx):
    """Every discovered item of the input populations ends in exactly one PLANNING disposition. Nothing is tested or passed in this phase; 'linked' means a plan entry exists. An item the generator cannot place is
    reported as `unaccounted` (a defect), never dropped."""
    items = []
    seen_ids = {}
    def add(pop, pkg, subject, disp, reason, cases=None, consequence=None, refs=None, extra=None, ident=None):
        base = d16([pop, pkg, subject, refs or [], ident])
        seen_ids[base] = seen_ids.get(base, 0) + 1                                                      # two distinct controls may share a label: the order of discovery keeps ids stable and unique
        it = {"id": "L:" + (base if seen_ids[base] == 1 else d16([base, seen_ids[base]])), "population": pop, "package": pkg, "subject": subject, "disposition": disp, "reason": reason, "case_ids": sorted(set(cases or [])), "consequence": consequence, "model_refs": sorted(set(refs or []))}
        if extra:
            it.update(extra)
        items.append(it)
    fam_cases = {}
    cases_by_model = {}
    for c in ctx.cases.values():
        for m in c["model_refs"]:
            cases_by_model.setdefault(m, set()).add(c["id"])
        sem = c.get("outcome_semantics")
        if sem:
            for k in ("from_family", "to_family"):
                f_ = sem["explorer_state_family"].get(k)
                if f_:
                    fam_cases.setdefault((c["scope"]["package"], f_), set()).add(c["id"])
    act_case = {}
    for cid, toks in ctx.tokens.items():
        for t in toks:
            if t[0] == "act":
                act_case.setdefault(t[1], set()).add(cid)
    NP = ctx.rules.get("non_performed_outcome_patterns") or []
    UNSUP = re.compile(r"(?i)unsupported|skipped_input")
    outc = {o["subject"]: (o["value"] or {}).get("outcome") for o in ctx.obs if o["kind"] == "executed"}
    # states
    for st in sorted(ctx.by_type.get("state", []), key=lambda x: x["id"]):
        pkg = st["attributes"].get("package"); cs = set(cases_by_model.get(st["id"], set())) | fam_cases.get((pkg, st["attributes"].get("family")), set())
        doc_, _ = _state_doc(ctx, st)
        empty = bool(doc_) and all(a_.get("status") in ("skipped", "blocked", "unknown_delivery") for a_ in (doc_.get("actions") or []))
        disp = "linked_to_planned_case" if cs else ("excluded_with_reason" if empty else "unaccounted")
        add("states", pkg, f"state {st['key']['state']} of run {st['key']['run']} (screen family {str(st['attributes'].get('family'))[:8]})", disp,
            "a plan entry references this screen" if cs else ("every control the recorded state offers is skipped, blocked or of unknown delivery (or none is offered), and no transition reaches or leaves its family" if empty else "no plan entry references this screen or its family"), cs,
            None if cs or not empty else "the content of this screen is unplanned: nothing recorded can be planned from it", refs=[st["id"]])
    # transitions (action records)
    for a in sorted(ctx.by_type.get("action", []), key=lambda x: x["id"]):
        rid = ctx.action_run.get(a["id"]); run = ctx.ents.get(rid) if rid else None
        pkg = (run or {"attributes": {}})["attributes"].get("package"); oc = outc.get(a["id"]) or "unknown"
        label = f"action {a['key']['action']} of run {a['key']['run']}"
        if any(re.search(pt, oc) for pt in NP):
            rd = run_data(ctx, run) if run else {"actions": {}}
            rs = ctx.safe(scrub(ctx, run, (rd["actions"].get(a["key"]["action"]) or {}).get("reason")), 100) if run else ""
            disp = "unsupported" if UNSUP.search(oc) else ("blocked" if re.search(r"^(blocked|denied)", oc) else "excluded_with_reason")
            add("transitions", pkg, label, disp, f"recorded as not performed: {oc}" + (f" ({rs})" if rs else ""), None, "the action was not performed: nothing is known about its behaviour and no plan entry covers it", refs=[a["id"]])
        elif a["id"] in ctx.rel_from:
            cs = act_case.get(a["id"], set())
            add("transitions", pkg, label, "linked_to_planned_case" if cs else "unaccounted", "a performed action with a plan entry" if cs else "a performed action with no plan entry", cs, refs=[a["id"]])
        else:
            add("transitions", pkg, label, "excluded_with_reason", "the action record has no starting state in the model", None, "it cannot be placed in a screen and is not planned", refs=[a["id"]])
    # controls offered on screens
    seenc = set()
    for st in sorted(ctx.by_type.get("state", []), key=lambda x: x["id"]):
        doc, _ = _state_doc(ctx, st)
        if not doc:
            continue
        run = ctx.ents.get(eid_run(ctx, st)); serial = ctx.device_serial(run["id"]) if run else None; pkg = st["attributes"].get("package"); fam = st["attributes"].get("family")
        for a in doc.get("actions") or []:
            k = (pkg, serial, fam, _bt(a.get("type")), _bk(a.get("key")))
            if k in seenc:
                continue
            seenc.add(k)
            label = f"{a.get('type')} control '{safe_label(ctx, run, a.get('label'), (a.get('el') or {}).get('class'), a.get('type'), 40, '(unlabelled)')}' on screen family {str(fam)[:8]}"
            cid = ctx.control_case.get(k); stt = a.get("status")
            if stt == "blocked":
                rs = ctx.safe(scrub(ctx, run, a.get("reason")), 100) if run else ""
                add("controls", pkg, label, "blocked", f"offered but blocked: {rs or 'no reason recorded'}", None, "the control was never operated: its behaviour is unknown and no plan entry covers it", refs=[st["id"]], ident=list(k))
            elif stt == "skipped":
                rs = ctx.safe(scrub(ctx, run, a.get("reason")), 100) if run else ""
                add("controls", pkg, label, "unsupported" if UNSUP.search(rs) or "not supported" in rs else "excluded_with_reason", f"offered but skipped: {rs or 'no reason recorded'}", None, "the control was never operated: its behaviour is unknown and no plan entry covers it", refs=[st["id"]], ident=list(k))
            elif stt not in ("pending", "done") and not cid:
                rs = ctx.safe(scrub(ctx, run, a.get("reason")), 100) if run else ""
                add("controls", pkg, label, "excluded_with_reason", f"recorded with status '{stt}': it is not known that the action reached the application ({rs or 'no reason recorded'})", None, "the control's behaviour is unknown and no plan entry covers it", refs=[st["id"]], ident=list(k))
            elif cid:
                add("controls", pkg, label, "candidate_requiring_information" if stt == "pending" else "linked_to_planned_case", "offered but never performed: a candidate entry exists, its expected result is unknown" if stt == "pending" else "performed: a plan entry exists", [cid], refs=[st["id"]], ident=list(k))
            elif stt == "done":
                add("controls", pkg, label, "excluded_with_reason", "the state record says this control was performed but no action record of the model matches its key (a historical inconsistency between the state and action records)", None, "its performed behaviour cannot be tied to an action record and is not planned", refs=[st["id"]], ident=list(k), extra={"historical_inconsistency": True})
            else:
                add("controls", pkg, label, "unaccounted", f"an offered control (status {stt}) with no plan entry", None, refs=[st["id"]], ident=list(k))
    # forms and fields
    for f in ctx.field_items:
        cs = f["cases"]
        add("forms_fields", f["package"], f"editable field '{f['field']}' on screen family {str(f['family'])[:8]}", "linked_to_planned_case" if f["recorded_input"] else ("candidate_requiring_information" if cs else "unaccounted"),
            "an input was recorded and has a plan entry (its validation behaviour is still unknown)" if f["recorded_input"] else ("never typed into: candidate entries only, expected validation results unknown" if cs else "an editable field with no plan entry"), cs)
    # workflows
    for w in sorted(ctx.by_type.get("workflow", []), key=lambda x: x["id"]):
        cid = ctx.workflow_case.get(w["id"]); pkg = None
        for ref in w["evidence"]:
            v, stt = ctx.source(ref)
            if stt == "resolved" and isinstance(v, dict):
                pkg = v.get("package"); break
        add("workflows", pkg, f"workflow record '{ctx.safe(w['attributes'].get('name'), 60)}'", "linked_to_planned_case" if cid else "unaccounted", "a workflow case exists" if cid else "a workflow record with no plan entry", [cid] if cid else None, refs=[w["id"]])
    for j in ctx.journeys:
        add("recorded_sequences", j["package"], f"recorded sequence of {j['steps']} steps in run {j['run']}", "linked_to_planned_case", "a sequence case exists (a recorded sequence, not an annotated workflow)", [j["case_id"]])
    # permission scenarios
    seenp = {}
    for c in ctx.cases.values():
        if c["rule"] == "Q4":
            seenp.setdefault((c["scope"]["package"], c["scope"].get("device"), c.get("category")), []).append(c)
    for (pkg, dev, perm), cl in sorted(seenp.items(), key=lambda x: canon(x[0])):
        real = [c for c in cl if not c["kind"].endswith("_candidate")]
        add("permission_scenarios", pkg, f"permission {perm} on {dev}", "linked_to_planned_case" if real else "candidate_requiring_information", "recorded permission state, dialog or change with plan entries (historical, device and version scoped)" if real else "only a behaviour candidate: the behaviour with the permission denied or granted is unknown", [c["id"] for c in cl])
    for g in ctx.gaps.values():
        if g["area"] == "permission dialog absent at inspection":
            add("permission_scenarios", None, "inspection(s) that saw no permission dialog", "excluded_with_reason", g["statement"][:160], None, "no plan entry: a dialog absent at one inspection shows nothing about other situations")
    # network and error scenarios
    err_cases = {}
    for c in ctx.cases.values():
        if c["kind"] == "candidate_error_response":
            for m in c["model_refs"]:
                err_cases.setdefault(m, []).append(c["id"])
    run_pkg = {r["id"]: r["attributes"].get("package") for r in ctx.by_type.get("run", [])}
    ep_runs = {}
    for r in ctx.rel_by_type.get("run_observed_endpoint", []):
        ep_runs.setdefault(r["to"], set()).add(r["from"])
    for e in sorted(ctx.by_type.get("endpoint", []), key=lambda x: x["id"]):
        pkgs = sorted({run_pkg.get(r) for r in ep_runs.get(e["id"], [])} - {None})
        for pkg in pkgs or [None]:
            cs = list(err_cases.get(e["id"], [])) or ([ctx.offline_case[pkg]] if pkg in ctx.offline_case else [])
            k = e["key"]
            add("network_endpoints", pkg, f"{k['method']} {k['host']}{k['path_pattern']}", "candidate_requiring_information" if cs else "unaccounted",
                ("an error response was recorded: a candidate entry asks what the application does" if err_cases.get(e["id"]) else "observed network use: the generic offline-start candidate entry covers it; its failure behaviour is unknown") if cs else "an observed endpoint with no plan entry", cs, refs=[e["id"]])
    so = getattr(ctx, "spec_only", None)
    if so and so.get("population"):
        pop_ = so["population"]; pth = os.path.join(ctx.root, pop_["path"])
        if os.path.isfile(pth) and M.sha256_file(pth) == pop_.get("sha256"):
            doc_ = M.read_json(pth); ok_, rows_ = M.ptr_get(doc_, pop_["locator"][5:])
            by_row = {}
            for c_ in ctx.cases.values():
                for rid_ in c_.get("contract_rows") or []:
                    by_row.setdefault(rid_, []).append(c_["id"])
            for row_ in (rows_ if ok_ else []):
                rid_ = row_.get(pop_.get("id_field", "id")); cs_ = by_row.get(rid_, [])
                so_case = [x for x in cs_ if ctx.cases[x]["kind"] == "specification_only_proposal"]
                add("specification_rows", so.get("package"), f"contract row '{rid_}'", "linked_to_planned_case" if cs_ else "unaccounted",
                    ("a specification-only proposal exists (runtime observation: not_observed)" if so_case else "a recorded workflow case carries this row's expectation") if cs_ else "a contract row with no plan entry", cs_, refs=None, ident=rid_)
        else:
            add("specification_rows", so.get("package"), "the contract file of the specification population", "unaccounted", "the population file is missing or changed", None)
    items.sort(key=lambda x: x["id"])
    summ = {}
    for it in items:
        d = summ.setdefault(it["population"], {"discovered": 0, **{x: 0 for x in DISPOSITIONS}})
        d["discovered"] += 1; d[it["disposition"]] += 1
    return items, summ


def population_sizes(model_dir, root):
    """What the ledger must account for, recomputed from the model files alone (the silent-omission check)."""
    m = M.load_model(model_dir)
    ents = {e["id"]: e for e in m["entities"]}
    out = {"states": sum(1 for e in ents.values() if e["type"] == "state"), "transitions": sum(1 for e in ents.values() if e["type"] == "action"), "workflows": sum(1 for e in ents.values() if e["type"] == "workflow")}
    run_pkg = {e["id"]: e["attributes"].get("package") for e in ents.values() if e["type"] == "run"}
    eps = {}
    for r in m["relationships"]:
        if r["type"] == "run_observed_endpoint":
            eps.setdefault(r["to"], set()).add(run_pkg.get(r["from"]))
    out["network_endpoints"] = sum(max(1, len(v - {None})) for v in eps.values())
    return out


def build_findings(ctx, ledger, summ):
    """Deterministic findings: always shown, never removed or downgraded by an agent review. Errors are consistency defects; warnings are evidence-based review prompts with their measured values."""
    F = []
    def fnd(sev, rule, subject, statement, measured=None, threshold=None):
        F.append({"id": "FD:" + d16([rule, subject, statement]), "severity": sev, "rule": rule, "subject": subject, "statement": statement, "measured": measured, "threshold": threshold, "origin": "deterministic"})
    th = ctx.rules.get("warning_thresholds") or {}
    for it in ledger:
        if it["disposition"] == "unaccounted":
            fnd("error", "LED-UNACCOUNTED", it["id"], f"{it['population']}: {it['subject']} is not accounted for ({it['reason']}): silent omission is a generator defect")
    by_pkg = {}
    for it in ledger:
        by_pkg.setdefault((it["package"], it["population"]), []).append(it)
    for (pkg, pop), L_ in sorted(by_pkg.items(), key=lambda x: canon(x[0])):
        n = len(L_)
        ex = sum(1 for x in L_ if x["disposition"] in ("excluded_with_reason", "unsupported", "blocked")); cand = sum(1 for x in L_ if x["disposition"] == "candidate_requiring_information")
        if n >= 5 and ex / n > th.get("excluded_share", 0.3):
            fnd("warning", "LED-HIGH-EXCLUSION", f"{pkg}/{pop}", f"{ex} of {n} {pop} items of {pkg} are excluded, unsupported or blocked: the plan says nothing about their behaviour", {"excluded": ex, "discovered": n, "share": round(ex / n, 3)}, th.get("excluded_share", 0.3))
        if pop in ("controls", "forms_fields") and n >= 5 and cand / n > th.get("candidate_share", 0.5):
            fnd("warning", "LED-CANDIDATE-DOMINATES", f"{pkg}/{pop}", f"{cand} of {n} {pop} items of {pkg} only have a candidate entry with an unknown expected result", {"candidate": cand, "discovered": n, "share": round(cand / n, 3)}, th.get("candidate_share", 0.5))
        if pop == "workflows":
            no = [x for x in L_ if not x["case_ids"]]
            if no:
                fnd("warning", "LED-WORKFLOW-WITHOUT-CASE", f"{pkg}/{pop}", f"{len(no)} workflow record(s) of {pkg} have no planned case", {"workflows": len(no)}, th.get("workflow_without_case", 1))
    for pkg in sorted({x["package"] for x in ledger if x["package"]}):
        if not any(x["population"] in ("workflows", "recorded_sequences") and x["package"] == pkg for x in ledger) and any(x["population"] == "transitions" and x["package"] == pkg for x in ledger):
            fnd("warning", "NO-JOURNEY", pkg, f"no workflow record or recorded sequence of {pkg} supports an ordered journey: planning is per transition only (no journey was invented)")
    sc = [c for c in ctx.cases.values() if state_changing_case(c)]
    nocl = [c for c in sc if c["cleanup"]["source"] == "unknown"]
    if nocl:
        fnd("warning", "STATE-CHANGE-NO-CLEANUP", "cases", f"{len(nocl)} of {len(sc)} possibly state-changing cases have no evidenced cleanup", {"without_cleanup": len(nocl), "state_changing": len(sc)})
    confl = [c for c in ctx.cases.values() if any((p_.get("comparison") or {}).get("result") == "conflict" for p_ in c.get("preconditions") or [])]
    if confl:
        fnd("warning", "PRECONDITION-CONFLICT", "cases", f"{len(confl)} case(s) have a specification precondition that conflicts with the recorded workflow precondition", {"cases": [c["id"] for c in confl][:10]})
    lc = [l for l in ctx.links if l["_conflicts"]]
    if lc:
        fnd("warning", "LINK-EFFECT-CONFLICT", "links", f"{len(lc)} link record(s) name a confirming text that is not in the recorded capture", {"links": [l["id"] for l in lc]})
    inp = ctx.model["header"]["inputs"]; uns = sum(1 for i in inp if i["seal"]["state"] != "sealed_verified")
    if inp and uns / len(inp) > th.get("unsealed_share", 0.5):
        fnd("warning", "UNSEALED-INPUTS", "inputs", f"{uns} of {len(inp)} inputs are not integrity-verified", {"unsealed": uns, "inputs": len(inp)}, th.get("unsealed_share", 0.5))
    hi = [it for it in ledger if it.get("historical_inconsistency")]
    if hi:
        fnd("warning", "HISTORICAL-INCONSISTENCY", "ledger", f"{len(hi)} control(s) are recorded as performed in a state record without a matching action record: the old records disagree and the control stays unplanned", {"controls": len(hi)})
    fl = getattr(ctx, "sequence_fragments", 0)
    if fl:
        fnd("info", "SEQUENCE-FRAGMENTS", "journeys", f"{fl} chain(s) of performed actions are shorter than the minimum sequence length and are planned per transition only")
    npf = sum(1 for it in ledger if it["population"] == "transitions" and it["disposition"] in ("excluded_with_reason", "unsupported", "blocked"))
    if npf:
        fnd("info", "NOT-PERFORMED", "transitions", f"{npf} action record(s) say the action was not performed: they are excluded, not covered")
    F.sort(key=lambda x: ({"error": 0, "warning": 1, "info": 2}[x["severity"]], x["id"]))
    return F


# ================================ build and write ================================
def finalize_spec_only(ctx):
    """For each specification-only proposal: review, approval and execution kept as separate statements, with the blockers and the case-specific prerequisites."""
    for c in ctx.cases.values():
        if c.get("kind") != "specification_only_proposal":
            continue
        er = c.get("execution_readiness") or {}
        c["review_and_execution"] = {"review": {"authority": (c.get("review") or {}).get("authority"), "status": c.get("status"), "approved_by_owner": False},
                                     "execution": {"authorized": False, "ready_for_execution": False, "blocked": bool(er.get("blocked")), "reasons": er.get("reasons")},
                                     "execution_blockers": c.get("execution_blockers") or [], "case_specific_prerequisites": [d["text"] for d in c.get("dependencies") or []] + [x for x in (c.get("starting_condition") or {}).get("supported_when") or []],
                                     "meaning": "review is not approval and approval is not execution authorization; none of the three has been given"}


def attach_build_identity(ctx):
    """scope.build_identity: the DIRECT apk-hash records (platform inventories on the device, each a separate observation of the installed package at its own time) are listed apart from the run-to-build link, which stays an inference
    from bracketing records. A run that did not record its own build is never directly tied to a hash."""
    run_ent = {e["key"]["run_id"]: e for e in ctx.by_type.get("run", [])}
    for c in ctx.cases.values():
        ids = (c["scope"].get("runs") or [])
        out = []
        for rid in ids:
            re_ = run_ent.get(rid)
            if not re_:
                continue
            rel = next((r for r in ctx.rel_by_type.get("run_of_build", []) if r["from"] == re_["id"]), None)
            if not rel:
                out.append({"run": rid, "run_to_build": {"basis": "no_link", "link": ctx.run_link(re_["id"])}, "direct_apk_hash_records": [], "direct_for_this_run": False})
                continue
            build = ctx.ents[rel["to"]]; eids = {x["e"] for x in rel.get("evidence") or []}; recs = []
            for o in ctx.obs:
                v = o.get("value") or {}
                if o["kind"] == "installation_marker" and v.get("apk_sha256") and v["apk_sha256"] == build["key"].get("apk_sha256") and any(x["e"] in eids for x in o["evidence"]):
                    ev0 = ctx.evs[o["evidence"][0]["e"]]
                    recs.append({"collected_at": o["ts"], "apk_sha256_prefix": v["apk_sha256"][:12], "evidence_file": ev0["file"], "seal": (ev0.get("seal") or {}).get("state")})
            recs.sort(key=lambda x: x["collected_at"] or "")
            out.append({"run": rid, "direct_apk_hash_records": recs, "run_to_build": {"basis": "inferred_continuity", "link": ctx.run_link(re_["id"]), "rule": rel.get("rule")}, "direct_for_this_run": False,
                        "meaning": "each hash record observes the installed package at its own time; that this run used that apk is an inference from the records bracketing it (installation marker), not a direct verification"})
        if out:
            c["scope"]["build_identity"] = out


def _pkg_kind(ctx, pkg):
    pats = ctx.rules.get("fixture_package_patterns") or []
    return "fixture" if pkg and any(re.search(p_, pkg) for p_ in pats) else "application_or_unclassified"


def build(model_dir, root, out_dir, rules_path=None, surface_dir=None, expectations=None, approvals=None, label=None, time_stamp=None, cleanup_notes=None, links=None, spec_only=None, control_effects=None):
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
    ctx.control_effects = M.read_json(control_effects) if control_effects else None
    if ctx.control_effects is not None:
        if ctx.control_effects.get("schema") != "me.qa-control-effects/1":
            raise ValueError("the control-effects file is not a me.qa-control-effects/1 file")
        for r_ in ctx.control_effects.get("records") or []:
            for f_ in r_.get("source_refs") or []:
                pth_ = os.path.join(ctx.root, f_.get("path", ""))
                if not os.path.isfile(pth_) or M.sha256_file(pth_) != f_.get("sha256"):
                    raise ValueError(f"control-effects source {f_.get('path')} is missing or changed")
    ctx.spec_only = M.read_json(spec_only) if spec_only else None
    if ctx.spec_only is not None and ctx.spec_only.get("schema") != "me.qa-spec-only/1":
        raise ValueError("the spec-only file is not a me.qa-spec-only/1 file")
    load_links(ctx, links)
    spec, appr = read_spec(ctx, expectations, approvals)
    rule_q1(ctx); rule_q2(ctx); rule_q3(ctx); rule_q4(ctx); rule_q5(ctx); rule_sequences(ctx); rule_spec_only(ctx); attach_build_identity(ctx); rule_coverage(ctx)
    assess(ctx, spec, appr, ctx.rules)
    finalize_spec_only(ctx)
    overlaps(ctx)
    contracts(ctx)
    for r in spec:
        if not r.get("_used"):
            gap(ctx, "expectation record", f"expectation record {r.get('id')} matched no case and was not used", [], [], ["a record whose case_id or match corresponds to a generated case"])
    for a in appr:
        if a.get("_rejected") or not a.get("_used"):
            gap(ctx, "approval record", f"approval record for {a.get('case_id')} was not used: {a.get('_rejected') or 'no such case'}; nothing was approved by it", [], [], ["an explicit approval of an existing, non-candidate case"])
    ctx.ledger, ctx.ledger_summary = build_ledger(ctx)
    ctx.findings = build_findings(ctx, ctx.ledger, ctx.ledger_summary)
    return write(ctx, out_dir, label, time_stamp, rules_path, surface_dir, expectations, approvals, cleanup_notes, links, spec_only)


def write(ctx, out_dir, label, time_stamp, rules_path, surface_dir, expectations, approvals, cleanup_notes=None, links=None, spec_only=None):
    cases = [ctx.cases[k] for k in sorted(ctx.cases)]
    gaps = [ctx.gaps[k] for k in sorted(ctx.gaps)]
    evs = [ctx.B.evidence[k] for k in sorted(ctx.B.evidence)]
    for e in evs:
        e.pop("inputs", None)
    cnt = {"cases": len(cases), "by_rule": M._count(cases, "rule"), "by_status": M._count(cases, "status"), "by_kind": M._count(cases, "kind"), "by_priority_tier": M._count([{"t": c["priority"]["tier"]} for c in cases], "t"),
           "by_evidence_confidence": M._count([{"t": c["evidence_confidence"]["level"]} for c in cases], "t"), "by_execution_risk": M._count([{"t": c["execution_risk"]["level"]} for c in cases], "t"),
           "by_expectation_sources": M._count([{"t": "+".join(c["expectation_sources"])} for c in cases], "t"),
           "by_strongest_expectation_source": M._count([{"t": next(x for x in ("specification_supplied", "inferred", "observed", "unknown") if x in c["expectation_sources"])} for c in cases], "t"),
           "expectation_source_membership": {"counts": dict(sorted(collections.Counter(x for c in cases for x in set(c["expectation_sources"])).items())), "overlapping": True,
                                             "meaning": "how many cases carry each source; a case with two sources is counted under both, so these do not add up to the case count (by_expectation_sources and by_strongest_expectation_source do)"},
           "by_package": M._count([{"t": c["scope"].get("package") or "(no package)"} for c in cases], "t"),
           "by_package_kind": {"fixture_packages_by_policy_pattern": M._count([{"t": _pkg_kind(ctx, c["scope"].get("package"))} for c in cases], "t"),
                               "meaning": "a package is a fixture only when it matches a pattern of the external rules file (fixture_package_patterns); a fixture's cases are not application cases"}, "expectation_review_required": sum(1 for c in cases if c["expectation_review"]["required"]),
           "cleanup_unknown": sum(1 for c in cases if c["cleanup"]["source"] == "unknown"), "executed": 0, "covered_by_execution": 0, "coverage_gaps": len(gaps), "evidence_files": len(evs),
           "cases_with_unsealed_evidence": sum(1 for c in cases if c["seal_basis"] != "sealed_only"), "occurrences_reconciled": sum(max(0, c["scope"].get("occurrences", 1) - 1) for c in cases if c["kind"] in TRANSITION_KINDS + ("candidate_untested_action",)),
           "rule_notes": {k: v for k, v in sorted(ctx.counters.items())},
           "separate_counts": {"transition_cases": sum(1 for c in cases if c["kind"] in TRANSITION_KINDS), "state_changing_operation_cases": sum(1 for c in cases if c["kind"] == "state_changing_operation"), "recorded_sequence_cases": sum(1 for c in cases if c["kind"] == "recorded_sequence"), "recorded_input_cases": sum(1 for c in cases if c["kind"] == "recorded_input"),
                               "workflow_cases": sum(1 for c in cases if c["kind"] == "workflow_replay"), "permission_cases": sum(1 for c in cases if c["rule"] == "Q4" and not c["kind"].endswith("_candidate")),
                               "candidates_by_kind": M._count([c for c in cases if c["kind"].startswith("candidate") or c["kind"].endswith("_candidate")], "kind"), "coverage_gaps": len(gaps)},
           "cases_overlapping_another_rule_or_case": sum(1 for c in cases if c.get("also_covered_by")),
           "cleanup_by_source": M._count([{"t": c["cleanup"]["source"]} for c in cases], "t"), "cleanup_by_class": M._count([{"t": c["cleanup"].get("class") or "unclassified"} for c in cases], "t"), "cleanup_requests": [{"missing_information": k_, "cases": n_} for k_, n_ in sorted(collections.Counter(c["cleanup"]["missing_information"] for c in cases if c["cleanup"].get("class") == "unknown").items(), key=lambda kv: -kv[1])],
           "cleanup_by_kind": M._count([{"t": c["cleanup"].get("kind") or "unknown"} for c in cases], "t"),
           "approval_conditions_open": M._count([{"t": x} for c in cases for x in c.get("approval_conditions", [])], "t"),
           "by_review_authority": M._count([{"t": c["review"]["authority"]} for c in cases], "t"), "reviewable_cases": sum(1 for c in cases if c["review"]["reviewable"]),
           "ledger": ctx.ledger_summary, "ledger_items": len(ctx.ledger), "ledger_unaccounted": sum(1 for x in ctx.ledger if x["disposition"] == "unaccounted"),
           "findings": M._count([{"t": f["severity"]} for f in ctx.findings], "t"), "journeys": M._count([{"t": j["kind"]} for j in ctx.journeys], "t"), "inferred_candidate_workflows": 0,
           "counts_statement": "the case total is a count of PLAN ENTRIES, not of unique application features: a typed action is both a Q1 transition and a Q2 recorded input, a workflow step is also a Q1 transition, and a candidate is not coverage; cases_overlapping_another_rule_or_case says how many entries share a performed action with another entry"}
    header = {"schema": SCHEMA, "label": label, "model": {"label": ctx.model["header"].get("label"), "sha256_model_json": M.sha256_file(os.path.join(ctx.model_dir, "model.json")), "counts": ctx.model["header"]["counts"]},
              "rules_file": os.path.basename(rules_path) if rules_path else None, "surface_report": (SF.load(surface_dir)["header"]["counts"] if surface_dir else None), "expectations_file": ({"sha256": M.sha256_file(expectations)} if expectations else False), "approvals_file": bool(approvals),
              "links_file": ({"sha256": M.sha256_file(links), "records_used": len(ctx.links)} if links else False), "cleanup_notes": [{"file": n["rel"], "sha256": n["sha256"]} for n in getattr(ctx, "notes", [])], "rules": RULE_TEXT, "counts": cnt,
              "expectation_sources": {"specification_supplied": "an explicit owner or specification reference", "observed": "behaviour recorded in evidence; not automatically correct product behaviour", "inferred": "a documented rule and its premises", "unknown": "no supported expectation"},
              "statuses": {"candidate": "no supported expectation, or an untested idea", "planned": "a supported expectation exists but a review blocker is open (for example a precondition conflict)", "ready_for_review": "a supported expectation of any authority (specification, source deduction or recorded regression baseline) is attached and nothing blocks review; the authority is stated and is NOT upgraded; open approval conditions are listed",
                           "approved": "only with an explicit approval record; approves the plan and its expectation, never an execution"},
              "execution": "no execution is authorized by anything here: every case says execution_readiness.authorized false",
              "standing_statements": ["these are plans, not results: no case was executed and none is marked passed, failed or covered", "an observed expectation is not specification-backed and not automatically correct product behaviour",
                                      "priority, evidence confidence and execution risk are separate assessments", "no device, host or network was touched; no protected evidence was opened; no credential, typed value or token is copied",
                                      "Phase 13 reports are qualified review input only, never proof of a vulnerability", "plans and metadata can be sensitive: review before sharing; not claimed safe to share"]}
    old = os.umask(0o077)                                                  # owner-only: directory 700, files 600
    os.makedirs(out_dir)
    try:
        files = {"qa.json": json.dumps(header, indent=1, sort_keys=True) + "\n", "test-cases.jsonl": "".join(canon(c) + "\n" for c in cases), "evidence.jsonl": "".join(canon(e) + "\n" for e in evs),
                 "coverage.json": json.dumps({"schema": SCHEMA + "-coverage", "meaning": "unexplored, unsupported, excluded and unused areas; nothing here is a statement that an area is covered", "gaps": gaps}, indent=1, sort_keys=True) + "\n"}
        files["ledger.jsonl"] = "".join(canon(x) + "\n" for x in ctx.ledger)
        files["ledger.json"] = json.dumps({"schema": SCHEMA + "-ledger", "meaning": "planning dispositions only: nothing here is tested or passed; `linked_to_planned_case` means a plan entry exists", "dispositions": list(DISPOSITIONS), "summary": ctx.ledger_summary,
                                           "population_sizes": population_sizes(ctx.model_dir, ctx.root), "unaccounted": [x["id"] for x in ctx.ledger if x["disposition"] == "unaccounted"], "unavailable_populations": ctx.unavailable_populations()}, indent=1, sort_keys=True) + "\n"
        files["findings.json"] = json.dumps({"schema": SCHEMA + "-findings", "meaning": "deterministic findings: always shown; an agent review can add context but never removes or downgrades one", "findings": ctx.findings}, indent=1, sort_keys=True) + "\n"
        files["journeys.jsonl"] = "".join(canon(j) + "\n" for j in ctx.journeys)
        files["plan.md"] = render_plan(header, cases, gaps, ctx.findings, ctx.journeys, ctx.ledger_summary)
        for n, t in files.items():
            with open(os.path.join(out_dir, n), "w", encoding="utf-8") as f:
                f.write(t)
        info = {"schema": "me.qa-build-info/1", "built_at": time_stamp, "tool_version": TOOL_VERSION, "files": {n: hashlib.sha256(t.encode("utf-8")).hexdigest() for n, t in files.items()}, "note": "the only non-deterministic file"}
        with open(os.path.join(out_dir, "build-info.json"), "w", encoding="utf-8") as f:
            f.write(json.dumps(info, indent=1, sort_keys=True) + "\n")
    finally:
        os.umask(old)
    return cnt


def render_plan(h, cases, gaps, findings=None, journeys=None, ledger=None):
    c = h["counts"]
    L = ["# QA plan (offline, read-only; plans, not results)", "", "Every case below is a PLAN. None was executed; none is marked passed, failed or covered.", "", "## Read this first"] + [f"- {s}" for s in h["standing_statements"]] + [""]
    if findings is not None:
        L += ["## Deterministic findings (always shown; an agent review cannot remove or downgrade them)"] + ([f"- [{f['severity']}] {f['rule']}: {f['statement']}" for f in findings] or ["- none"]) + [""]
        L += ["## Planning coverage ledger (dispositions only: nothing is tested or passed)"] + [f"- {pop}: " + ", ".join(f"{k} {v}" for k, v in d.items()) for pop, d in sorted((ledger or {}).items())] + ["- unaccounted items are defects and appear in findings; the full ledger is in ledger.jsonl", ""]
        L += ["## Journeys (workflow-first)", f"- {json.dumps(h['counts']['journeys'], sort_keys=True)}; no inferred candidate workflow was generated: a journey needs recorded evidence of an ordered sequence (a recorded workflow, or consecutive performed actions with state continuity)", ""]
    L += ["## Counts", f"- cases: {c['cases']} (executed: 0; covered by execution: 0)", f"- by status: {json.dumps(c['by_status'], sort_keys=True)}", f"- by expectation source (mutually exclusive combinations, add up to the cases): {json.dumps(c['by_expectation_sources'], sort_keys=True)}", f"- by strongest expectation source (exclusive): {json.dumps(c.get('by_strongest_expectation_source'), sort_keys=True)}; source membership (OVERLAPPING, does not add up): {json.dumps(c.get('expectation_source_membership', {}).get('counts'), sort_keys=True)}", f"- by package: {json.dumps(c.get('by_package'), sort_keys=True)}; by package kind (fixtures are not application cases): {json.dumps(c.get('by_package_kind', {}).get('fixture_packages_by_policy_pattern'), sort_keys=True)}",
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
                  f"- Execution: not authorized (approval would not authorize it){'; also covered by ' + ', '.join(o['id'] for o in x['also_covered_by']) if x.get('also_covered_by') else ''}"]
            if x["kind"] == "specification_only_proposal":
                sc_ = x.get("starting_condition") or {}
                L += [f"- Starting condition: screen {sc_.get('screen')}; supported when: {'; '.join(sc_.get('supported_when') or []) or 'not stated'}; screen texts found in the cited capture: {sc_.get('screen_observed_in', {}).get('texts_found')}"]
                L += [f"- Step {d_['n']} ({d_['role']}): {d_['intent']}; identity: {json.dumps({k_: v_ for k_, v_ in (d_.get('control_identity') or {}).items() if k_ in ('label', 'field_key', 'class')}) if d_.get('control_identity') else 'not resolved'}" + (f"; data reference: {d_['data_reference']}" if d_.get('data_reference') else "") for d_ in x.get("steps_detail") or []]
                L += [f"- Residual state after cleanup: {'; '.join((x.get('cleanup') or {}).get('residual_state') or []) or 'not stated'}", f"- Review/approval/execution: {json.dumps(x.get('review_and_execution', {}).get('review'))}; execution authorized False; prerequisites: {'; '.join(x.get('review_and_execution', {}).get('case_specific_prerequisites') or []) or 'none'}"]
            L += [""]
        if len(rs) > 60:
            L += [f"... {len(rs) - 60} more in test-cases.jsonl", ""]
    L += ["## Coverage gaps and unsupported areas (nothing here means covered)"] + [f"- **{g['id']}** ({g['area']}) {g['statement']}; to resolve: {'; '.join(g['resolving_evidence'])}" for g in gaps[:80]] + [""]
    L += ["## Tracing", "`me.py qa trace --qa DIR --root ROOT --id ID` re-resolves a case's evidence and shows its expectation sources, qualifications and blockers.", ""]
    return "\n".join(L) + "\n"



# ================================ agent-authored review, kept beside the deterministic findings ================================
REVIEW_FORBIDDEN = {"downgrade", "remove", "removed", "resolved", "suppress", "suppressed", "severity", "dismiss", "dismissed", "waive", "waived"}
STANCES = ("agrees", "adds_context", "disputes")


def review(qa_dir, review_path, out_dir, root=None):
    """Attach an agent-authored review (me.qa-review/1) to a plan WITHOUT touching the plan: a new directory holds the review and a report that always lists every deterministic finding with its original
    severity. An agent can add context or dispute a finding in words; it cannot remove or downgrade one. Claude (the agent) writes the review file; no model is called here."""
    if os.path.exists(out_dir):
        raise ValueError("the output directory must be new")
    st = load(qa_dir); rv = M.read_json(review_path)
    if rv.get("schema") != "me.qa-review/1" or rv.get("author") != "agent":
        raise ValueError("the review must be a me.qa-review/1 file with author 'agent'")
    sha = M.sha256_file(os.path.join(qa_dir, "test-cases.jsonl"))
    if rv.get("plan_test_cases_sha256") != sha:
        raise ValueError("the review was written for a different plan (test-cases.jsonl digest differs)")
    ids = {c["id"] for c in st["test-cases"]} | {f["id"] for f in st["findings"]} | {x["id"] for x in st["ledger"]} | {g["id"] for g in st["coverage"]["gaps"]}
    problems, resp_by = [], {}
    for r in rv.get("responses") or []:
        bad = REVIEW_FORBIDDEN & set(r)
        if bad:
            problems.append(f"response to {r.get('target')} carries {sorted(bad)}: an agent review cannot remove, suppress or re-grade a deterministic finding")
        if r.get("target") not in ids:
            problems.append(f"response target {r.get('target')} does not exist in the plan")
        if r.get("stance") not in STANCES or not str(r.get("text") or "").strip():
            problems.append(f"response to {r.get('target')} needs a stance ({', '.join(STANCES)}) and text")
        v = claim_violations(r.get("text"))
        if v:
            problems.append(f"response to {r.get('target')}: an unsupported claim ({', '.join(sorted(set(v)))})")
        resp_by.setdefault(r.get("target"), []).append(r)
    for k in ("summary", "workflow_selection", "test_design_decisions", "recommendations", "risks"):
        if k not in rv:
            problems.append(f"the review has no '{k}' section")
    for sec in ("summary", "workflow_selection"):
        v = claim_violations(str(rv.get(sec) or ""))
        if v:
            problems.append(f"{sec}: an unsupported claim ({', '.join(sorted(set(v)))})")
    texts = json.dumps(rv, sort_keys=True)
    sh = PV.secret_shaped(texts)
    if sh:
        problems.append(f"the review contains a secret-shaped string ({', '.join(sh)})")
    if root:
        vals = set()
        for rd_ in PV.run_dirs_from_files(os.path.abspath(root), [e["file"] for e in st["evidence"]]):
            vals |= PV.typed_values_of_run_dir(rd_)
        if any(v in texts for v in vals):
            problems.append("the review contains a value that a source run records as typed")
    if problems:
        raise ValueError("; ".join(problems[:10]))
    unanswered = [f["id"] for f in st["findings"] if f["id"] not in resp_by]
    old = os.umask(0o077)                                                  # owner-only
    os.makedirs(out_dir)
    merged = [dict(f, agent_responses=resp_by.get(f["id"], [])) for f in st["findings"]]
    L = ["# Plan review: deterministic findings and agent review", "", f"Plan: test-cases.jsonl sha256 {sha}", "Register 1, MEASURED FACT: the deterministic findings below are produced by the generator and are unchanged. Register 2, AGENT INTERPRETATION and register 3, RECOMMENDATION are the agent's words and add context only.", "",
         "## Deterministic findings (unchanged, original severity)"]
    for f in merged:
        L.append(f"- [{f['severity']}] {f['rule']} ({f['id']}): {f['statement']}")
        for r in f["agent_responses"]:
            L.append(f"  - AGENT ({r['stance']}): {r['text']}" + (f" RECOMMENDATION: {r['proposed_action']}" if r.get("proposed_action") else ""))
    L += ["", f"Findings without an agent response: {len(unanswered)}", "", "## Agent responses to cases, ledger items and gaps"]
    for t, rs in sorted(resp_by.items()):
        if t not in {f["id"] for f in st["findings"]}:
            for r in rs:
                L.append(f"- {t} AGENT ({r['stance']}): {r['text']}" + (f" RECOMMENDATION: {r['proposed_action']}" if r.get("proposed_action") else ""))
    for k, title in (("summary", "Summary"), ("workflow_selection", "Workflow selection"), ("test_design_decisions", "Test-design decisions"), ("risks", "Risks"), ("recommendations", "Recommendations")):
        v = rv.get(k); L += ["", f"## Agent: {title}"] + ([f"- {x}" for x in v] if isinstance(v, list) else [str(v)])
    files = {"agent-review.json": json.dumps(dict(rv, validated={"plan_digest_matches": True, "targets_exist": True, "no_removal_or_downgrade": True}), indent=1, sort_keys=True) + "\n", "findings-with-review.json": json.dumps({"findings": merged, "findings_without_response": unanswered}, indent=1, sort_keys=True) + "\n", "review-report.md": "\n".join(L) + "\n"}
    try:
        for n, t in files.items():
            with open(os.path.join(out_dir, n), "w", encoding="utf-8") as f:
                f.write(t)
        with open(os.path.join(out_dir, "review-build-info.json"), "w", encoding="utf-8") as f:
            f.write(json.dumps({"schema": "me.qa-review-build-info/1", "plan_dir": os.path.basename(qa_dir.rstrip("/")), "plan_test_cases_sha256": sha, "files": {n: hashlib.sha256(t.encode("utf-8")).hexdigest() for n, t in files.items()}}, indent=1, sort_keys=True) + "\n")
    finally:
        os.umask(old)
    return {"findings": len(merged), "responses": len(rv.get("responses") or []), "findings_without_response": len(unanswered), "severity_counts_unchanged": M._count(st["findings"], "severity")}


# ================================ load, check, trace, query ================================
def load(d):
    out = {"header": M.read_json(os.path.join(d, "qa.json")), "coverage": M.read_json(os.path.join(d, "coverage.json")), "ledger_summary": M.read_json(os.path.join(d, "ledger.json")) if os.path.isfile(os.path.join(d, "ledger.json")) else None,
           "findings": (M.read_json(os.path.join(d, "findings.json")) or {}).get("findings") if os.path.isfile(os.path.join(d, "findings.json")) else None}
    for n_ in ("ledger", "journeys"):
        pth = os.path.join(d, n_ + ".jsonl")
        out[n_] = [json.loads(l) for l in open(pth, encoding="utf-8") if l.strip()] if os.path.isfile(pth) else None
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
            if not supported:
                problems.append(f"{i}: approved without a supported expectation")
            if (c.get("approval") or {}).get("scope") != (c.get("review") or {}).get("authority"):
                problems.append(f"{i}: the approval scope must name the authority of the expectation it approves")
        if c.get("status") == "ready_for_review" and (c.get("review_blockers") or not supported):
            problems.append(f"{i}: ready_for_review without a supported expectation, or with a review blocker")
        if c.get("status") in ("planned", "ready_for_review", "approved") and iscand and not supported:
            problems.append(f"{i}: a candidate presented as planned, ready or approved without a supported expectation")
        rv = c.get("review") or {}
        want = "specification" if spec_e else ("source_deduction" if any(e.get("source") == "inferred" and e.get("derivation") for e in exps) else ("regression_baseline" if "observed" in srcs else "none"))
        if rv.get("authority") != want or rv.get("reviewable") != (c.get("status") in ("ready_for_review", "approved")) or not rv.get("business_expectation") or not rv.get("what_a_review_decides"):
            problems.append(f"{i}: the review block (reviewable, authority, business expectation) does not follow from the expectation sources and status")
        if want == "regression_baseline" and not any("recorded baseline" in x for x in (c.get("approval_conditions") or [])):
            problems.append(f"{i}: a regression baseline must say it shows consistency, not correct business behaviour")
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
        ef_ = (cl0.get("effects") or {}) if (cl0 := c.get("cleanup") or {}) else {}
        if ef_ and not ef_.get("exact_inverse") and ef_.get("also_affects"):
            if not c.get("execution_blockers") or not all(b_.get("resolution") for b_ in c["execution_blockers"]):
                problems.append(f"{i}: a cleanup that also affects unrelated state needs an execution blocker with its resolution")
            if not any("separate authorization" in a_ for a_ in c.get("future_execution_authorization") or []):
                problems.append(f"{i}: a cleanup that also affects unrelated state needs a separate authorization requirement")
        if ef_ and ef_.get("exact_inverse") and ef_.get("also_affects"):
            problems.append(f"{i}: an exact inverse cannot also affect other state")
        if c.get("execution_blockers") and (c.get("execution_readiness") or {}).get("blocked") is not True:
            problems.append(f"{i}: execution blockers are not reflected in the execution readiness")
        if c.get("kind") == "specification_only_proposal":
            if (c.get("runtime_observation") or {}).get("state") != "not_observed":
                problems.append(f"{i}: a specification-only proposal must say runtime_observation is not_observed")
            if "observed" in srcs or any(d_.get("control") for d_ in c.get("steps_detail") or []) or c.get("outcome_semantics") or c.get("control"):
                problems.append(f"{i}: a specification-only proposal carries an observed outcome, a control or an outcome record that no run produced")
            if c.get("rule") != "Q7" or not (spec_e or any(e.get("derivation") for e in exps)):
                problems.append(f"{i}: a specification-only proposal needs rule Q7 and a contract or deduction expectation with provenance")
            if not any("no recorded run exercised" in q_ for q_ in c.get("qualifications") or []):
                problems.append(f"{i}: a specification-only proposal must say no recorded run exercised the row")
            for d_ in c.get("steps_detail") or []:
                ci_ = d_.get("control_identity")
                if d_.get("role") in ("input_field", "submit", "action") and not (not ci_ and d_.get("identity_unresolved")) and (not ci_ or ci_.get("exercised_for_this_row") is not False or not (ci_.get("observed_in") or {}).get("path")):
                    problems.append(f"{i}: a specification-only step names a control only as an identity observed on an earlier captured screen, never exercised for this row")
            if c.get("cleanup") and not (c["cleanup"].get("residual_state")):
                problems.append(f"{i}: a specification-only proposal's cleanup must state the residual state")
            if not c.get("review_and_execution") or c["review_and_execution"]["execution"].get("authorized") is not False:
                problems.append(f"{i}: a specification-only proposal must keep review, approval and execution authorization apart")
        if c.get("kind") in ("workflow_replay", "recorded_sequence") and not (c.get("workflow_meaning") or {}).get("purpose_basis"):
            problems.append(f"{i}: a workflow or sequence must say what its purpose rests on (or that it has none)")
        if (c.get("workflow_meaning") or {}).get("kind") == "recorded_sequence" and (c["workflow_meaning"].get("purpose") is not None):
            problems.append(f"{i}: a recorded sequence cannot carry a purpose")
        for dp_ in c.get("dependencies") or []:
            if dp_.get("joined_sessions") is not False or not dp_.get("reference"):
                problems.append(f"{i}: a dependency must keep sessions separate and carry its reference")
        er = c.get("execution_readiness") or {}
        if er.get("authorized") is not False or er.get("ready_for_execution") is not False or not er.get("reasons"):
            problems.append(f"{i}: execution readiness must state that nothing is authorized and why")
        if c.get("kind") in TRANSITION_KINDS:
            sem = c.get("outcome_semantics") or {}
            need = ("explorer_state_family", "visible_change", "explorer_action_notes", "recorded_workflow_postconditions", "storage_evidence", "expected_application_behaviour")
            if not all(k in sem for k in need):
                problems.append(f"{i}: a transition case must keep the explorer classification, visible change, workflow postconditions, storage evidence and expected behaviour apart")
            for t in [c.get("title")] + list(c.get("then") or []) + [e.get("text") or "" for e in exps]:
                if NOCHANGE_CLAIM.search(t or ""):
                    problems.append(f"{i}: a structural outcome is worded as a statement that nothing changed")
        cl0 = c.get("cleanup") or {}
        if cl0.get("class") not in CLEANUP_CLASSES:
            problems.append(f"{i}: the cleanup must be classified ({', '.join(CLEANUP_CLASSES)})")
        if cl0.get("class") == "unknown" and (cl0.get("source") != "unknown" or not cl0.get("missing_information")):
            problems.append(f"{i}: an unknown cleanup must state the exact missing information")
        if cl0.get("class") == "no_cleanup_required" and not (cl0.get("conditions") and cl0.get("residue")):
            problems.append(f"{i}: 'no cleanup required' needs its justified conditions and its remaining residue")
        if cl0.get("class") == "isolated_state_required" and (not c.get("execution_blockers") or not cl0.get("isolation_note")):
            problems.append(f"{i}: an isolated-state requirement needs its blocker and its isolation note")
        has_ev = bool(cl0.get("evidence")) or bool((cl0.get("provenance") or {}).get("files"))
        if cl0.get("source") in ("observed", "inferred") and not ((cl0.get("applies_to") or {}).get("package") and (cl0.get("applies_to") or {}).get("starting_condition") and (cl0.get("limitations") or cl0.get("limitation")) and has_ev):
            problems.append(f"{i}: recorded or inferred cleanup must be bound to a package and starting condition, carry evidence or provenance and state its limitations")
        if cl0.get("source") == "inferred" and not (cl0.get("rule") and cl0.get("premises")):
            problems.append(f"{i}: inferred cleanup needs its rule and premises")
        if cl0.get("source") == "specification_supplied" and not (cl0.get("applies_to") or {}).get("package"):
            problems.append(f"{i}: specification-supplied cleanup must be bound to a package")
        if cl0.get("kind") == "no_cleanup_required" and not (cl0.get("conditions") and has_ev):
            problems.append(f"{i}: 'no cleanup required' needs its supporting conditions and evidence or provenance")
        if cl0.get("kind") == "no_cleanup_required" and cl0.get("source") == "unknown":
            problems.append(f"{i}: 'no cleanup required' cannot be an unknown cleanup")
        if cl0.get("measured_scope") is not None and not (cl0["measured_scope"].get("evidence") and cl0["measured_scope"].get("account_level")):
            problems.append(f"{i}: a measured cleanup scope needs evidence and an account-level statement")
        if cl0.get("effect_status") in ("unconfirmed", "visible_only") and not any("effect of the linked cleanup" in x for x in (c.get("approval_conditions") or [])):
            problems.append(f"{i}: the limits of a linked cleanup's effect are not listed as an open approval condition")
        if cl0.get("rule", "").startswith("QC4") and not (cl0.get("links") and all(x.get("basis") in LINK_BASES and x.get("basis") != "same_run_only" for x in cl0["links"])):
            problems.append(f"{i}: linked cleanup must rest on a link with a recorded basis, never on position or the same run alone")
        if c.get("kind") in ("workflow_replay", "form_input_candidate", "recorded_input", "navigation_transition") or True:
            if (any(e.get("source") in ("specification_supplied", "inferred") and (e.get("derivation") or e.get("reference")) for e in exps)) and any("expected result is unknown" in t for t in (c.get("then") or [])):
                problems.append(f"{i}: a case with a supported expectation still says the expected result is unknown")
        for pr_ in c.get("preconditions") or []:
            if not (pr_.get("text") and pr_.get("source") in ("specification_supplied", "inferred") and pr_.get("reference") and "comparison" in pr_):
                problems.append(f"{i}: a precondition needs its text, source, reference and comparison")
        if c.get("kind") == "form_input_candidate":
            fm = c.get("form") or {}
            if not (fm.get("target_field") and fm.get("category") and (fm.get("submit_control") or fm.get("submit_basis"))) or not any(fm.get("target_field", "") in w for w in c.get("when") or []):
                problems.append(f"{i}: form steps must name the field, the category and the submit control (or state that it is not established)")
            if fm.get("other_fields") and not all(any(o in w for w in c.get("when") or []) for o in fm["other_fields"]):
                problems.append(f"{i}: form steps must cover every other field of the screen")
        sp_ = c.get("step_plan")
        if sp_ is not None and any(x.get("role") == "setup" and not x.get("link") for x in sp_):
            problems.append(f"{i}: a setup step without its link record")
        for rr in c.get("related_records") or []:
            if "NOT established" not in rr.get("applicability", ""):
                problems.append(f"{i}: a related record must state that its applicability is not established")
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
    # ---- contracts, state-change classification, journeys, ledger and findings ----
    cid_set = {c.get("id") for c in cases}
    ASR_KEYS = ("expected", "expectation_source", "reference", "authority", "assertion_kind", "observable_outcome", "scope", "uncertainty")
    for c in cases:
        i = c.get("id")
        asr = c.get("assertions") or []
        if not asr:
            problems.append(f"{i}: no assertion contract")
        for a_ in asr:
            if not all(k in a_ and a_[k] not in (None, "") for k in ASR_KEYS) or ("preconditions" not in a_ and a_.get("kind") == "case") or ("trigger_state" not in a_ and a_.get("kind") == "case"):
                problems.append(f"{i}: assertion {a_.get('id')} lacks expected result, source, reference, authority, preconditions, trigger state, observable outcome, scope or uncertainty")
            if a_.get("authority") == "regression_baseline" and a_.get("assertion_kind") != "regression_consistency":
                problems.append(f"{i}: a regression baseline assertion must be labelled regression_consistency")
            if a_.get("authority") == "specification" and a_.get("expectation_source") != "specification_supplied":
                problems.append(f"{i}: an assertion claims specification authority without a specification-supplied source")
        if not c.get("steps_detail"):
            problems.append(f"{i}: no step detail for later binding")
        mv = {x.get("check") for x in c.get("phase15_must_verify") or []}
        if mv != {"control_binding", "setup_actually_performed", "assertion_state_reached", "generated_code_matches_plan", "execution_sensitivity"}:
            problems.append(f"{i}: the list of what a later phase must verify is incomplete")
        sp_ = c.get("step_plan") or []
        if sp_ and not all(any(a_.get("step") == n for a_ in asr if a_.get("kind") == "per_step") for n in range(1, len(sp_) + 1)):
            problems.append(f"{i}: a step has neither an observable-outcome assertion nor an explicit unknown one")
        if c.get("journey_kind") == "recorded_sequence":
            if not all(x.get("case_ref") in cid_set for x in sp_) or c.get("journey_kind") == "inferred_candidate":
                problems.append(f"{i}: a recorded sequence must be built from existing step cases")
        if c.get("kind") in TRANSITION_KINDS:
            scg = c.get("state_change") or {}
            sig_ = scg.get("classification")
            if sig_ not in ("state_changing_signalled", "state_changing_suspected", "no_signal_found") or not scg.get("note"):
                problems.append(f"{i}: a transition needs a state-change classification and its note")
            elif (sig_ != "no_signal_found") != (c.get("kind") == "state_changing_operation"):
                problems.append(f"{i}: the case kind does not follow from the state-change classification")
            if c.get("kind") == "state_changing_operation":
                if "persistent_change" not in (c.get("required_capabilities") or []) or (c.get("execution_risk") or {}).get("level") != "high" or not any("state-changing" in x for x in c.get("future_execution_authorization") or []):
                    problems.append(f"{i}: a state-changing operation must carry persistent_change, high execution risk and its own authorization requirement")
                if c["cleanup"]["source"] == "unknown" and "a possibly state-changing operation has no evidenced cleanup" not in (c.get("approval_conditions") or []):
                    problems.append(f"{i}: a state-changing operation without cleanup evidence must say so as an open condition")
            if sig_ == "no_signal_found" and "not evidence that no persistent" not in scg.get("note", ""):
                problems.append(f"{i}: 'no signal found' must say it is not evidence of no persistent change")
    led, lsum, fnds = s.get("ledger"), s.get("ledger_summary"), s.get("findings")
    if led is None or lsum is None or fnds is None:
        problems.append("the plan has no coverage ledger or no findings file")
    else:
        seen_l = set()
        for x in led:
            if x.get("disposition") not in DISPOSITIONS:
                problems.append(f"{x.get('id')}: invalid ledger disposition")
            if x.get("id") in seen_l:
                problems.append(f"{x.get('id')}: duplicate ledger item")
            seen_l.add(x.get("id"))
            for t_ in (x.get("subject"), x.get("reason"), x.get("consequence")):
                if t_ and re.search(r"(?i)\b(tested|passed|verified behaviour)\b", t_) and not re.search(r"(?i)\b(not|nothing|never)\b", t_):
                    problems.append(f"{x.get('id')}: a ledger entry uses a result word (tested or passed): a plan accounts for plan entries only")
            if x["disposition"] == "linked_to_planned_case" and not (x.get("case_ids") and all(c_ in cid_set for c_ in x["case_ids"])):
                problems.append(f"{x.get('id')}: linked to a case that does not exist")
            if x["disposition"] in ("excluded_with_reason", "unsupported", "blocked") and not (x.get("reason") and x.get("consequence")):
                problems.append(f"{x.get('id')}: an exclusion needs its reason and its consequence")
            if x["disposition"] == "candidate_requiring_information" and not x.get("case_ids"):
                problems.append(f"{x.get('id')}: a candidate disposition without its candidate case")
        calc = {}
        for x in led:
            d_ = calc.setdefault(x["population"], {"discovered": 0, **{k: 0 for k in DISPOSITIONS}}); d_["discovered"] += 1; d_[x["disposition"]] = d_.get(x["disposition"], 0) + 1
        if calc != lsum.get("summary"):
            problems.append("the ledger summary does not equal the ledger items")
        un = [x["id"] for x in led if x["disposition"] == "unaccounted"]
        if sorted(un) != sorted(lsum.get("unaccounted") or []):
            problems.append("the unaccounted list does not equal the unaccounted ledger items")
        errs_f = {f.get("subject") for f in fnds if f.get("rule") == "LED-UNACCOUNTED"}
        for u in un:
            problems.append(f"{u}: an item is unaccounted: silent omission is a generator defect")
            if u not in errs_f:
                problems.append(f"{u}: an unaccounted item has no deterministic finding")
        for f in fnds:
            if f.get("severity") not in ("error", "warning", "info") or f.get("origin") != "deterministic" or not f.get("statement"):
                problems.append(f"{f.get('id')}: an invalid deterministic finding")
        if model_dir:
            try:
                ps = population_sizes(model_dir, root or ".")
                for pop, n in ps.items():
                    if calc.get(pop, {}).get("discovered", 0) != n:
                        problems.append(f"silent omission: the model holds {n} {pop} but the ledger accounts for {calc.get(pop, {}).get('discovered', 0)}")
            except (OSError, ValueError):
                problems.append("the model could not be read for the ledger population check")
    for g in s["coverage"]["gaps"]:
        if not g.get("resolving_evidence") or "not evidence of absence" not in g.get("meaning", ""):
            problems.append(f"{g.get('id')}: a coverage gap needs its resolving evidence and the absence statement")
    c0 = s["header"]["counts"]
    if c0["cases"] != len(cases) or c0["executed"] != 0 or c0["covered_by_execution"] != 0 or c0["coverage_gaps"] != len(s["coverage"]["gaps"]):
        problems.append("the counts differ from the files, or executed/covered is not zero")
    if sum(c0["by_status"].values()) != len(cases):
        problems.append("the status counts do not add up")
    for k_ in ("by_rule", "by_kind", "by_expectation_sources", "by_strongest_expectation_source", "by_package", "by_priority_tier", "by_evidence_confidence", "by_execution_risk", "cleanup_by_class", "cleanup_by_source"):
        if k_ in c0 and sum(c0[k_].values()) != len(cases):
            problems.append(f"the mutually exclusive category counts {k_} add up to {sum(c0[k_].values())}, not {len(cases)} cases")
    if "by_package_kind" in c0 and sum(c0["by_package_kind"]["fixture_packages_by_policy_pattern"].values()) != len(cases):
        problems.append("the package-kind counts do not add up")
    mem_ = (c0.get("expectation_source_membership") or {})
    if mem_ and mem_.get("overlapping") is not True:
        problems.append("the overlapping expectation-source membership must be labelled overlapping")
    if c0.get("by_package") is not None:
        exp_ = collections.Counter(c.get("scope", {}).get("package") or "(no package)" for c in cases)
        if dict(exp_) != c0["by_package"]:
            problems.append("the package counts differ from the cases")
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
    priv = "not run (no --root)"
    if root:
        vals = set()
        for rd_ in PV.run_dirs_from_files(os.path.abspath(root), [v_["file"] for v_ in s["evidence"]]):
            vals |= PV.typed_values_of_run_dir(rd_)
        for fn_, c_ in PV.scan_dir(qa_dir, vals).items():
            problems.append(f"{fn_}: {c_} value(s) that a source run records as typed are present in this plan file")
        priv = f"values the source runs record as typed ({len(vals)}) were searched for in every plan file; a clean result is not proof that nothing sensitive is present (values the records never show cannot be searched for)"
    return {"ok": not problems, "problems": problems[:100], "problem_count": len(problems), "counts": c0, "evidence": ev_stats,
            "privacy_scan": priv, "meaning_of_ok": "no consistency error was found: ids are stable, expectation sources are separate and justified, statuses follow the rules, priority, confidence and risk carry their factors, nothing claims execution, unsealed evidence is visible. It does NOT mean the plan is complete or correct, that any expected result is the right product behaviour, that unexplored areas are covered, or that anything was executed."}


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
