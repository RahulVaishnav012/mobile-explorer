"""Phase 15 (offline): compile APPROVED Phase 14 plan cases into declarative executable specifications (me.qa-exec/1).

A spec is data, interpreted by me_testrun.py; there is no generated code. Only cases with an explicit approval record bound to the case's own hash are compiled (a changed case loses its approval).
Nothing is invented: a case whose step has no control identity, whose kind or action is unsupported, or whose verdict approval has no executable expectation is REFUSED with the reason.
Specs carry data-reference NAMES only, never values. Output goes to a NEW owner-only directory.
"""
import collections, copy, hashlib, json, os, re, shutil, time
import me_model as M
import me_privacy as PV
import me_redact as R

SPEC_SCHEMA, APPROVAL_SCHEMA, HEADER_SCHEMA, CLEANUP_SCHEMA = "me.qa-exec/1", "me.qa-exec-approvals/1", "me.qa-exec-set/1", "me.qa-exec-cleanup/1"
DEFAULT_RULES = {
    "supported_kinds": ["navigation_transition", "state_changing_operation", "workflow_replay", "specification_only_proposal", "operation_contract"],
    "supported_actions": ["tap", "back", "input", "scroll", "swipe", "long_press", "permission_inspect", "permission_set", "permission_prompt", "network_scenario"],
    "gesture_bounds": {"directions": ["up", "down", "left", "right"], "scroll_percent": [0.1, 0.9], "swipe_percent": [0.1, 0.9], "long_press_ms": [300, 5000], "scroll_until_max_attempts": 15},
    "permission_choices": ["allow", "allow-while-using", "allow-always", "deny", "deny-dont-ask"], "network_scenarios": ["network"],
    "assertion_text_present_fields": ["postcondition_visible", "expect_texts"],
    "assertion_text_absent_fields": ["postcondition_absent", "expect_absent"],
    "max_steps": 20, "max_observation_delay_s": 30.0}
NEGATIVE_KINDS = ("wrong_expected_text", "wrong_family", "missing_trigger")


def canon(o):
    return json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sha(o):
    return hashlib.sha256(canon(o).encode("utf-8")).hexdigest()


def case_sha256(case):
    """The revision of a case: the hash of the case exactly as the plan holds it."""
    return sha(case)


def spec_sha256(spec):
    return sha({k: v for k, v in spec.items() if k != "spec_sha256"})


def _jl(path):
    return [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]


def load_rules(path):
    r = json.loads(json.dumps(DEFAULT_RULES))
    if path:
        r.update({k: v for k, v in M.read_json(path).items() if k in DEFAULT_RULES})
    return r


def load_plan(plan_dir):
    hdr = M.read_json(os.path.join(plan_dir, "qa.json"))
    cases = _jl(os.path.join(plan_dir, "test-cases.jsonl"))
    ev = {e["id"]: e for e in _jl(os.path.join(plan_dir, "evidence.jsonl"))} if os.path.exists(os.path.join(plan_dir, "evidence.jsonl")) else {}
    return hdr, cases, ev


def case_hashes(plan_dir):
    _, cases, _ = load_plan(plan_dir)
    return [{"case_id": c["id"], "case_sha256": case_sha256(c), "kind": c["kind"], "status": c["status"], "title": c["title"][:90]} for c in cases]


# ---- approvals ---------------------------------------------------------------------------------------------------------------------
def read_approvals(path):
    d = M.read_json(path)
    if d.get("schema") != APPROVAL_SCHEMA:
        raise ValueError(f"approvals file must have schema {APPROVAL_SCHEMA}")
    return d, d.get("records") or []


def _approval_problem(rec, case):
    if not isinstance(rec.get("approved_by"), str) or not rec["approved_by"].strip():
        return "the approval names no approver"
    if rec.get("mode") not in ("verdict", "observation_only"):
        return "mode must be 'verdict' or 'observation_only'"
    if case is None:
        return "no such case in this plan"
    if rec.get("case_sha256") != case_sha256(case):
        return f"stale approval: the case changed after it was approved (approved revision {str(rec.get('case_sha256'))[:12]}, current {case_sha256(case)[:12]})"
    return None


# ---- extraction (nothing is invented) ----------------------------------------------------------------------------------------------
def _ctrl(c):
    return {"class": c.get("class") or None, "label": c.get("label"), "element_key": c.get("element_key"), "field": c.get("field"), "resource_id": c.get("resource_id")}


def _effects(case):
    cls = (case.get("state_change") or {}).get("classification")
    if cls in ("state_changing_declared", "state_changing_signalled", "state_changing_suspected") or case["kind"] == "state_changing_operation":
        return {"persistent_change": "possible", "basis": cls or case["kind"]}
    return {"persistent_change": "unknown", "basis": cls or "no_state_change_statement", "note": "no signal is not evidence that nothing is stored"}


def _step(n, action, ctrl, role, intent, basis, case, data_ref=None, fields_before=None):
    s = {"n": n, "action": action, "role": role, "intent": intent[:200], "control": ctrl, "binding": {"basis": basis}, "effects": _effects(case)}
    if data_ref:
        s["data_ref"] = data_ref
    if fields_before:
        s["fields_before"] = fields_before
    return s


def extract_steps(case, reasons, rules):
    kind, steps = case["kind"], []
    if kind in ("navigation_transition", "state_changing_operation"):
        c = case.get("control") or {}
        if c.get("type") == "back":
            steps.append(_step(1, "back", {"class": None, "label": "BACK", "element_key": "back", "field": None, "resource_id": None}, "action", "press the system Back control", "system_back", case))
        elif c.get("type") == "tap" and c.get("element_key"):
            steps.append(_step(1, "tap", _ctrl(c), "action", f"tap '{c.get('label')}'", "recorded_key", case))
        elif c.get("type") == "scroll" and c.get("element_key"):
            steps.append(_step(1, "scroll", _ctrl(c), "action", "scroll the recorded container", "recorded_key", case))
        else:
            reasons.append(f"the control type {c.get('type')!r} or its identity is not supported: no step was invented")
    elif kind == "operation_contract":
        pass                                                           # an operation-only case: every step comes from the approval record's extra_steps (guarded operations); the plan holds no screen step and none is invented
    elif kind == "workflow_replay":
        for n, st in enumerate(case.get("step_plan") or [], 1):
            c = st.get("control") or {}
            if c.get("field"):
                m = re.search(r"\(data: ([^,)]+)", st.get("text") or "")
                if not m or not c.get("element_key"):
                    reasons.append(f"step {n}: an input step needs a data reference name and a recorded control key")
                    continue
                steps.append(_step(n, "input", _ctrl(c), st.get("role") or "workflow_step", st.get("text") or "", "recorded_key", case, data_ref=m.group(1).strip()))
            elif c.get("type") == "tap" and c.get("element_key"):
                steps.append(_step(n, "tap", _ctrl(c), st.get("role") or "workflow_step", st.get("text") or "", "recorded_key", case))
            elif c.get("type") == "back":
                steps.append(_step(n, "back", {"class": None, "label": "BACK", "element_key": "back", "field": None, "resource_id": None}, "workflow_step", "press the system Back control", "system_back", case))
            elif c.get("type") == "scroll" and c.get("element_key"):
                steps.append(_step(n, "scroll", _ctrl(c), st.get("role") or "workflow_step", "scroll the recorded container", "recorded_key", case))
            elif c.get("type") == "tap":
                reasons.append(f"step {n}: the recorded step has no control key; a label alone is not a control identity and none is invented")
            else:
                reasons.append(f"step {n}: no supported control (type {c.get('type')!r}); the step is not simplified away")
    elif kind == "specification_only_proposal":
        fields = [d["control_identity"]["field_key"] for d in case.get("steps_detail") or [] if (d.get("control_identity") or {}).get("field_key")]
        for d in case.get("steps_detail") or []:
            ci, n = d.get("control_identity"), d.get("n")
            if not ci:
                reasons.append(f"step {n}: no control identity was observed for this contract event; none is invented ({d.get('identity_unresolved') or 'not resolved'})")
                continue
            if ci.get("field_key"):
                steps.append(_step(n, "input", {"class": ci.get("class"), "label": None, "element_key": None, "field": ci["field_key"], "resource_id": None}, d.get("role") or "input_field", d.get("intent") or "", "observed_identity", case, data_ref=ci["field_key"]))
            else:
                steps.append(_step(n, "tap", {"class": ci.get("class"), "label": ci.get("label"), "element_key": None, "field": None, "resource_id": None}, d.get("role") or "action", d.get("intent") or "", "observed_identity", case,
                                   fields_before=fields if d.get("role") == "submit" else None))
    else:
        reasons.append(f"the case kind {kind!r} is not supported by the executable specification (supported: {', '.join(rules['supported_kinds'])})")
    if len(steps) > rules["max_steps"]:
        reasons.append(f"{len(steps)} steps exceed the supported {rules['max_steps']}")
    return steps


def _json_file(root, ev, case, want_schema=None):
    for r in case.get("evidence") or []:
        rec = ev.get(r.get("e"))
        if rec and rec.get("file", "").endswith(".json"):
            try:
                d = M.read_json(os.path.join(root, rec["file"]))
            except (OSError, ValueError):
                continue
            if isinstance(d, dict) and (want_schema is None or d.get("schema") == want_schema):
                return d, rec
    return None, None


def extract_assertions(case, root, ev, rules, nsteps):
    """-> (assertions, notes). Only structured expectations that the plan's evidence holds; sentences are never parsed."""
    out, notes = [], []
    srcs = case.get("expectation_sources") or []
    top = next((x for x in ("specification_supplied", "inferred", "observed") if x in srcs), None)
    authority = (case.get("review") or {}).get("authority") or "none"

    def add(kind, expected, scope, source, auth, provenance, limits):
        if kind in ("texts_present", "texts_absent"):
            expected = dict(expected, match="exact")                         # whole visible string, no substring or case folding (reference/qa-execution.md)
        out.append({"id": f"{case['id']}-X{len(out) + 1}", "kind": kind, "expected": expected, "scope": scope, "source": source, "authority": auth, "evaluate_after_step": nsteps, "provenance": provenance, "limits": limits})
    if case["kind"] in ("navigation_transition", "state_changing_operation"):
        sem = case.get("outcome_semantics") or {}
        fam = (sem.get("explorer_state_family") or {})
        if fam.get("to_family"):
            add("family_equals", {"family": fam["to_family"]}, "the screen family after the step", "observed", "regression_baseline", {"case_assertion": (case.get("assertions") or [{}])[0].get("id"), "basis": "explorer_state_family.to_family"},
                ["a regression baseline: the family identifier is a structural hash of the screen model, not a value-by-value comparison and not a statement of correctness"])
        for v in sem.get("visible_change") or []:
            if v.get("link_basis") == "recorded_capture_ids" and v.get("status") == "changed" and (v.get("added_short_labels") or v.get("removed_short_labels")):
                if v.get("added_short_labels"):
                    add("texts_present", {"texts": v["added_short_labels"]}, "the screen after the step (a subset: the plan keeps at most five short labels)", "observed", "regression_baseline", {"visible_change": {"before": v.get("before_capture"), "after": v.get("after_capture")}},
                        ["a recorded visible change; a later observation may show it, an immediate result is not claimed"])
                if v.get("removed_short_labels"):
                    add("texts_absent", {"texts": v["removed_short_labels"]}, "the screen after the step (a subset)", "observed", "regression_baseline", {"visible_change": {"before": v.get("before_capture"), "after": v.get("after_capture")}},
                        ["a recorded visible change; a subset of the labels that disappeared"])
    elif case["kind"] == "workflow_replay":
        wf, rec = _json_file(root, ev, case, "me.workflow/1")
        post = (wf or {}).get("postconditions") or {}
        if post.get("expect_texts"):
            add("texts_present", {"texts": [t for t in post["expect_texts"] if t]}, "the final screen after the last step", top or "observed", authority if authority != "none" else "regression_baseline", {"workflow_file": (rec or {}).get("file"), "workflow_sha256": (rec or {}).get("sha256")},
                ["postconditions of the whole recorded sequence at its final screen"])
        if post.get("expect_absent"):
            add("texts_absent", {"texts": [t for t in post["expect_absent"] if t]}, "the final screen after the last step", top or "observed", authority if authority != "none" else "regression_baseline", {"workflow_file": (rec or {}).get("file"), "workflow_sha256": (rec or {}).get("sha256")},
                ["postconditions of the whole recorded sequence at its final screen"])
    elif case["kind"] == "specification_only_proposal":
        for e in case.get("expected_results") or []:
            for f in ((e.get("provenance") or {}).get("files") or []):
                loc = f.get("locator") or ""
                if not loc.startswith("json:/") or not os.path.isfile(os.path.join(root, f.get("path", ""))):
                    continue
                if f.get("sha256") != M.sha256_file(os.path.join(root, f["path"])):
                    notes.append(f"{f.get('path')} changed since the plan was built: its structured expectation was not used")
                    continue
                ok, row = M.ptr_get(M.read_json(os.path.join(root, f["path"])), loc[5:])
                if not ok or not isinstance(row, dict):
                    continue
                pres = [t for k in rules["assertion_text_present_fields"] for t in (row.get(k) or []) if isinstance(t, str)]
                absn = [t for k in rules["assertion_text_absent_fields"] for t in (row.get(k) or []) if isinstance(t, str)]
                src = "specification_supplied" if e.get("source") == "specification_supplied" else "inferred"
                if pres:
                    add("texts_present", {"texts": pres}, "the screen after the contract event", src, "specification" if src == "specification_supplied" else "source_deduction", {"contract_file": f["path"], "contract_sha256": f["sha256"], "locator": loc}, ["the contract row's visible postcondition; runtime behaviour was not observed when the plan was written"])
                if absn:
                    add("texts_absent", {"texts": absn}, "the screen after the contract event", src, "specification" if src == "specification_supplied" else "source_deduction", {"contract_file": f["path"], "contract_sha256": f["sha256"], "locator": loc}, ["the contract row's absent text"])
    present = {t for a in out if a["kind"] == "texts_present" for t in a["expected"]["texts"]}
    absent = {t for a in out if a["kind"] == "texts_absent" for t in a["expected"]["texts"]}
    if present & absent:
        notes.append("the same text is expected both present and absent: the contradictory assertion pair was not compiled")
        out = []
    return out, notes


def _start_conditions(case, steps):
    pre = [{"id": "P-package", "type": "package_installed", "package": case["scope"]["package"], "machine": True},
           {"id": "P-build", "type": "build_identity", "plan_build_links": case["scope"].get("build_links"), "machine": True,
            "plan_direct_hash_prefixes": sorted({r["apk_sha256_prefix"] for b in case["scope"].get("build_identity") or [] for r in b.get("direct_apk_hash_records") or []})}]
    fam = (case.get("trigger_state") or {}).get("family")
    if not fam and case["kind"] == "navigation_transition":
        fam = ((case.get("outcome_semantics") or {}).get("explorer_state_family") or {}).get("from_family")
    if fam:
        pre.append({"id": "P-start", "type": "screen_family", "family": fam, "machine": True, "basis": "the recorded trigger state's screen family"})
    sc = case.get("starting_condition") or {}
    texts = (sc.get("screen_observed_in") or {}).get("texts_found") or []
    if texts:
        pre.append({"id": "P-screen", "type": "screen_texts", "texts": texts, "machine": True, "basis": "texts of the cited capture of the starting screen"})
    for i, p in enumerate(case.get("preconditions") or [], 1):
        pre.append({"id": f"D{i}", "type": "declared", "text": str(p.get("text"))[:300], "source": p.get("source"), "machine": False, "note": "declared by the plan; not machine-verified by the runner"})
    return pre


_PERM_RE = re.compile(r"^[A-Za-z0-9_.]{3,120}$")
_GUARDED = ("permission_inspect", "permission_set", "permission_prompt", "network_scenario")


def expected_token(action, package, params, serial=None):
    """The exact token of the EXISTING guarded operation that a step needs: this is a validated translation, never a looser one."""
    if action == "permission_set":
        return f"permission-set:{package}:{params['permission']}:{params['action']}"
    if action == "permission_prompt":
        return f"permission-prompt:{serial or '<device serial>'}:{package}:{params['permission']}:{params['choice']}"
    if action == "network_scenario":
        return f"device-behavior:{params['scenario']}:{package}"
    return None


def _check_params(action, params, rules, why, where):
    gb = rules["gesture_bounds"]; params = params or {}
    if action in ("scroll", "swipe"):
        if params.get("direction") not in gb["directions"]:
            why.append(f"{where}: {action} needs a direction from {gb['directions']}")
        lo, hi = gb[f"{action}_percent"]
        if not isinstance(params.get("percent"), (int, float)) or isinstance(params.get("percent"), bool) or not (lo <= params["percent"] <= hi):
            why.append(f"{where}: {action} needs a percent in [{lo}, {hi}]")
        if "variant" in params and (action != "scroll" or params["variant"] not in ("percent_x100", "element_origin", "inset_area")):
            why.append(f"{where}: variant is a diagnostic form accepted only for a scroll (percent_x100, element_origin or inset_area)")
        if "record_visible_texts" in params and not isinstance(params["record_visible_texts"], bool):
            why.append(f"{where}: record_visible_texts must be true or false")
        u = params.get("until")
        if u is not None:
            if action != "scroll":
                why.append(f"{where}: only a scroll can run until a target")
            elif not (isinstance(u, dict) and isinstance(u.get("text"), str) and u["text"].strip() and isinstance(u.get("max_attempts"), int) and not isinstance(u.get("max_attempts"), bool) and 1 <= u["max_attempts"] <= gb["scroll_until_max_attempts"]
                      and set(u.get("stop_on") or []) <= {"target_found", "no_motion", "repeated_viewport", "boundary"} and u.get("stop_on")):
                why.append(f"{where}: scroll-until needs an explicit target text, a bounded max_attempts (1-{gb['scroll_until_max_attempts']}) and stop_on conditions")
            elif u.get("target_authority", "inferred") not in ("inferred", "observed", "specification"):
                why.append(f"{where}: target_authority must be inferred, observed or specification (default inferred: an exploratory target whose presence was never verified)")
    elif action == "long_press":
        lo, hi = gb["long_press_ms"]
        if not isinstance(params.get("duration_ms"), int) or isinstance(params.get("duration_ms"), bool) or not (lo <= params["duration_ms"] <= hi):
            why.append(f"{where}: long_press needs duration_ms in [{lo}, {hi}]")
    elif action == "permission_set":
        if not _PERM_RE.match(str(params.get("permission") or "")) or params.get("action") not in ("grant", "revoke"):
            why.append(f"{where}: permission_set needs a permission name and action grant|revoke")
    elif action == "permission_prompt":
        if not _PERM_RE.match(str(params.get("permission") or "")) or params.get("choice") not in rules["permission_choices"]:
            why.append(f"{where}: permission_prompt needs a permission name and one choice of {rules['permission_choices']}")
    elif action == "network_scenario":
        if params.get("scenario") not in rules["network_scenarios"]:
            why.append(f"{where}: network_scenario supports only {rules['network_scenarios']} (Wi-Fi only; mobile data and airplane mode are never changed)")
    elif action == "permission_inspect":
        if params.get("permission") is not None and not _PERM_RE.match(str(params["permission"])):
            why.append(f"{where}: invalid permission name")


def _identity_in_capture(root, obs, ident, why, where):
    p = os.path.join(root, (obs or {}).get("path", ""))
    if not os.path.isfile(p) or M.sha256_file(p) != (obs or {}).get("sha256"):
        why.append(f"{where}: the cited capture is missing or changed"); return False
    doc = M.read_json(p)
    pool = list(doc.get("elements") or []) + list(doc.get("containers") or []) + list((doc.get("scroll") or {}).get("containers") or [])
    tail = lambda r: (r or "").split("/")[-1]
    inside = lambda a, b: a and b and len(a) == 4 and len(b) == 4 and b[0] <= a[0] and b[1] <= a[1] and b[2] >= a[2] and b[3] >= a[3]
    ct = ident.get("contains_text")
    hit = [e for e in pool if (not ct or sum(1 for d in doc.get("elements") or [] if (d.get("text") or d.get("desc") or "").strip() == ct and inside(d.get("bounds"), e.get("bounds"))) == 1) and (not ident.get("class") or e.get("class") == ident["class"]) and ((ident.get("label") and (e.get("text") == ident["label"] or e.get("desc") == ident["label"])) or (ident.get("resource_id") and tail(e.get("resource_id")) == tail(ident["resource_id"])))]
    if not hit:
        why.append(f"{where}: the control identity is not in the cited capture; none is invented"); return False
    uniq = {(e.get("class"), tail(e.get("resource_id")), tuple(e.get("bounds") or ()), e.get("text") or "", e.get("desc") or "") for e in hit if e.get("bounds") or True}
    uniq = {u for u in uniq if not (u[3] == "" and u[4] == "" and any(v[:3] == u[:3] and (v[3] or v[4]) for v in uniq))}
    if len(uniq) > 1:
        why.append(f"{where}: the control identity matches {len(uniq)} elements in the cited capture; none is chosen (name the one wanted with contains_text, a resource id or another recorded identity)"); return False
    return True


def _apply_extensions(spec, rec, case, root, rules):
    """Owner-approved additions carried by the approval record (hash-bound with it): gesture parameters for recorded scroll steps, extra gesture and guarded-operation steps, runtime preconditions.
    Nothing is derived: each addition names its target, parameters and provenance; unsupported or unbounded ones are refused."""
    why = []
    sp = rec.get("step_parameters") or {}
    for st in spec["steps"]:
        prm = sp.get(str(st["n"]))
        if st["action"] in ("scroll",):
            if prm is None:
                why.append(f"step {st['n']}: a recorded scroll needs approved gesture parameters (direction, percent): the plan does not record them and none is invented")
            else:
                _check_params("scroll", prm, rules, why, f"step {st['n']}"); st["params"] = prm
        elif prm is not None:
            why.append(f"step {st['n']}: parameters are accepted only for a scroll step")
    for k in sp:
        if not any(str(st["n"]) == k for st in spec["steps"]):
            why.append(f"step_parameters names a step {k} that does not exist")
    before, after, cleanup = [], [], []
    created = {}
    for j, ex in enumerate(rec.get("extra_steps") or [], 1):
        a, pos = ex.get("action"), ex.get("position")
        where = f"extra step {j}"
        if a not in ("scroll", "swipe", "long_press", "tap", "back") + _GUARDED or pos not in ("before", "after", "cleanup") or not str(ex.get("purpose") or "").strip():
            why.append(f"{where}: an action, a position (before|after|cleanup) and a purpose are required (supported: tap with a recorded key, back, scroll, swipe, long_press and guarded operations)"); continue
        _check_params(a, ex.get("params"), rules, why, where)
        step = {"n": 0, "action": a, "role": "owner_approved_extra", "intent": str(ex["purpose"])[:200], "params": ex.get("params") or {}, "phase": pos if pos != "cleanup" else "cleanup", "binding": {"basis": "observed_identity"},
                "effects": {"persistent_change": "possible" if a in ("swipe", "permission_set", "permission_prompt", "network_scenario") else "unknown", "basis": "owner_approved_extra"}, "provenance": {"source": "owner_approved_extra", "record": "approval"}}
        if a == "back":
            step["control"] = {"class": None, "label": "BACK", "element_key": "back", "field": None, "resource_id": None}
            step["binding"] = {"basis": "system_back"}
            step["effects"] = {"persistent_change": "unknown", "basis": "owner_approved_extra"}
        elif a in ("scroll", "swipe", "long_press", "tap"):
            ident = ex.get("control") or {}
            if not (ident.get("class") and (ident.get("label") or ident.get("resource_id"))):
                why.append(f"{where}: a gesture needs a control identity (class and label or resource id)"); continue
            if a in ("swipe", "long_press") and ident.get("element_key"):
                why.append(f"{where}: a {a} surface is bound among the current rows by class, label, resource id and contains_text; a capture's element key is not a run-time key and could never match (name the surface without element_key)"); continue
            if a == "scroll" and ident.get("element_key") and "|" not in str(ident["element_key"]):
                why.append(f"{where}: a scroll container is named by its container reference (class|resource id|index, as in a recorded scroll gesture) or by class and resource id; a capture's element key is not a run-time key"); continue
            if a == "tap":
                if not ident.get("element_key") and not (ex.get("trigger") == "permission_request" and ident.get("class") and ident.get("label")):
                    why.append(f"{where}: an extra tap needs the recorded element key of its control (a label alone is never enough to tap); only a permission-request trigger may be named by class and description, and it must then be unique on the screen at run time"); continue
                if ex.get("trigger") not in (None, "permission_request"):
                    why.append(f"{where}: trigger must be permission_request when given"); continue
                if ex.get("trigger"):
                    step["trigger"] = ex["trigger"]
            _src = ex.get("source_declared_in") if not ex.get("observed_in") else None
            if _identity_in_capture(root, ex.get("observed_in") or _src, ident, why, where):
                step["control"] = {"class": ident.get("class"), "label": ident.get("label"), "element_key": ident.get("element_key"), "field": None, "resource_id": ident.get("resource_id")}
                if ident.get("contains_text"):
                    step["control"]["contains_text"] = ident["contains_text"]
                _ref = ex.get("observed_in") or _src
                step["binding"] = {"basis": "recorded_key" if ident.get("element_key") else ("source_declared_identity" if _src else "observed_identity"), ("source_declared_in" if _src else "observed_in"): {"path": _ref["path"], "sha256": _ref["sha256"]}}
        else:
            step["control"] = {"class": None, "label": None, "element_key": None, "field": None, "resource_id": None}
            step["binding"] = {"basis": "guarded_operation"}
            tok = expected_token(a, spec["scope"]["package"], ex.get("params") or {}) if a in _GUARDED else None
            if a == "permission_prompt":
                tok = None                                   # bound to the device serial: the authorization supplies the exact token; the serial is checked at run time
                step["token_pattern"] = f"permission-prompt:<serial>:{spec['scope']['package']}:{ex['params']['permission']}:{ex['params']['choice']}" if not why else None
            step["required_token"] = tok
        step["_xj"] = j
        created[j] = step
        (before if pos == "before" else after if pos == "after" else cleanup).append(step)
    if why:
        return why
    plan = [dict(s, phase="plan") for s in spec["steps"]]
    allsteps = [dict(s, phase="before") for s in before] + plan + [dict(s, phase="after") for s in after]
    for n, s in enumerate(allsteps, 1):
        s["n"] = n
    spec["steps"] = allsteps
    nmap = {x["_xj"]: x["n"] for x in allsteps if "_xj" in x}
    for k, xa in enumerate(rec.get("extra_assertions") or [], 1):
        j = xa.get("after_extra_step")
        if spec["mode"] != "verdict":
            why.append("extra_assertions need a verdict approval"); break
        if xa.get("kind") == "permission_state":
            cj = created.get(j)
            if case["kind"] != "operation_contract" or cj is None or cj["phase"] == "cleanup" or cj["action"] not in ("permission_inspect", "permission_set") or (cj.get("params") or {}).get("permission") != xa.get("permission") \
                    or not _PERM_RE.match(str(xa.get("permission") or "")) or xa.get("grant_state") not in ("granted", "denied") or xa.get("authority") != "specification" or not str(xa.get("source") or "").strip():
                why.append(f"extra assertion {k}: a permission_state assertion belongs to an operation_contract case and needs after_extra_step naming a non-cleanup permission_inspect or permission_set step for the same permission, grant_state granted|denied, authority specification and a source statement"); continue
            spec["assertions"].append({"id": f"{case['id']}-E{k}", "kind": "permission_state", "expected": {"permission": xa["permission"], "grant_state": xa["grant_state"]}, "scope": f"the grant state measured by owner-approved extra step {j} ({cj['action']})", "source": "specification_supplied", "authority": "specification",
                                       "evaluate_after_step": nmap[j], "provenance": {"owner_approved_extra_assertion": True, "source": str(xa["source"])[:300]},
                                       "limits": ["an expectation supplied with the approval record; a changed grant state is not proof that the application's feature works; flags and the app-op mode are separate measurements"]})
            continue
        if j not in created or created[j]["phase"] == "cleanup" or xa.get("kind") not in ("texts_present", "texts_absent") or not (isinstance(xa.get("texts"), list) and xa["texts"] and all(isinstance(t, str) and t.strip() for t in xa["texts"])) \
                or xa.get("authority") != "specification" or not str(xa.get("source") or "").strip():
            why.append(f"extra assertion {k}: needs after_extra_step naming a non-cleanup extra step, kind texts_present|texts_absent, a non-empty text list, authority specification and a source statement"); continue
        spec["assertions"].append({"id": f"{case['id']}-E{k}", "kind": xa["kind"], "expected": {"texts": xa["texts"], "match": "exact"}, "scope": f"the screen after owner-approved extra step {j} ({created[j]['action']})", "source": "specification_supplied", "authority": "specification",
                                   "evaluate_after_step": nmap[j], "provenance": {"owner_approved_extra_assertion": True, "source": str(xa["source"])[:300]}, "limits": ["an expectation supplied with the approval record; it is not derived from any recorded run"]})
    for x in allsteps + cleanup:
        x.pop("_xj", None)
    if why:
        return why
    last_plan = max((s["n"] for s in allsteps if s["phase"] == "plan"), default=None)
    if last_plan:
        for a in spec["assertions"]:
            if a.get("observed_during") is None and not (a.get("provenance") or {}).get("owner_approved_extra_assertion"):
                a["evaluate_after_step"] = last_plan                 # the case's own assertions belong to the state after its last plan step, whatever extra steps follow
    if len(allsteps) > rules["max_steps"]:
        return [f"{len(allsteps)} steps exceed the supported {rules['max_steps']}"]
    if spec.get("ui_free"):
        bad_ = sorted({x["action"] for x in allsteps + cleanup if x["action"] not in ("permission_inspect", "permission_set")})
        if bad_ or not any(x["action"] == "permission_set" for x in allsteps):
            return [f"an operation_contract case supports only permission_inspect and permission_set steps and needs at least one permission_set (unsupported here: {bad_ or 'none'}); no screen step is allowed in an operation-only case"]
        if spec["mode"] == "verdict" and not any(a["kind"] == "permission_state" for a in spec["assertions"]):
            return ["an operation_contract verdict case needs at least one permission_state assertion"]
    if cleanup:
        if not str(rec.get("cleanup_approved_by") or "").strip():
            return ["extra cleanup steps need cleanup_approved_by"]
        for n, s in enumerate(cleanup, 1):
            s["n"], s["phase"] = n, "cleanup"
        spec["cleanup"]["steps"] = (spec["cleanup"].get("steps") or []) + cleanup
        spec["cleanup"]["executable"] = True
        spec["cleanup"]["approved_by"] = rec["cleanup_approved_by"]
        spec["cleanup"]["reason"] = "owner-approved cleanup steps carried by the approval record"
    # runtime preconditions: verified at run time from a storage snapshot, never attested
    for r in rec.get("runtime_preconditions") or []:
        ks = r.get("keys") or []
        if r.get("type") == "permission_state":
            if not r.get("id") or not _PERM_RE.match(str(r.get("permission") or "")) or r.get("grant_state") not in ("granted", "denied") or r.get("decision") not in (None, "not_granted_no_decision_recorded", "denied_by_user", "granted_by_user", "granted_without_recorded_user_decision"):
                return ["a permission_state runtime precondition needs an id, a permission name, grant_state granted|denied and optionally a recorded decision"]
            spec["preconditions"].append({"id": r["id"], "type": "permission_state", "permission": r["permission"], "grant_state": r["grant_state"], "decision": r.get("decision"), "machine": True, "requires_probe": False, "verifies_declared": list(r.get("verifies_declared") or []),
                                          "text": str(r.get("text") or "")[:200], "source": "owner_approved_runtime_predicate"})
            continue
        if not r.get("id") or r.get("type") not in ("storage_keys_absent", "storage_file_has_no_keys"):
            return ["a runtime precondition needs an id and a type: storage_keys_absent (keys: file and name or keyed digest), storage_file_has_no_keys (file) or permission_state (permission, grant_state)"]
        if r["type"] == "storage_keys_absent" and (not ks or not all(isinstance(k, dict) and k.get("file") and (k.get("name") or k.get("mac")) for k in ks)):
            return ["storage_keys_absent needs keys (file and name or mac)"]
        if r["type"] == "storage_file_has_no_keys" and not r.get("file"):
            return ["storage_file_has_no_keys needs a file"]
        spec["preconditions"].append({"id": r["id"], "type": r["type"], "keys": ks, "file": r.get("file"), "machine": True, "requires_probe": True, "verifies_declared": list(r.get("verifies_declared") or []), "text": str(r.get("text") or "")[:200],
                                      "source": "owner_approved_runtime_predicate"})
    n = spec["authorization_needs"]; acts = {s["action"] for s in allsteps} | {s["action"] for s in cleanup}
    n["gestures"] = {"swipe": "swipe" in acts, "long_press": "long_press" in acts}
    n["permission_operations"] = bool(acts & {"permission_set", "permission_prompt"}) or any(s.get("trigger") == "permission_request" for s in allsteps)
    n["network_changes"] = "network_scenario" in acts
    n["operation_tokens"] = sorted({s["required_token"] for s in allsteps + cleanup if s.get("required_token")})
    n["operation_token_patterns"] = sorted({s["token_pattern"] for s in allsteps + cleanup if s.get("token_pattern")})
    if cleanup:
        n["cleanup"] = True
    if n["permission_operations"] or n["network_changes"] or n["gestures"]["swipe"]:
        n["persistent_change"] = True
    spec["capabilities"] = sorted(acts)
    spec["spec_sha256"] = spec_sha256(spec)
    return []


def build_spec(case, rec, root, ev, rules, plan_sha):
    reasons = []
    if case["kind"] not in rules["supported_kinds"]:
        return None, [f"the case kind {case['kind']!r} is not supported by the executable specification (supported: {', '.join(rules['supported_kinds'])})"]
    steps = extract_steps(case, reasons, rules)
    asserts, notes = extract_assertions(case, root, ev, rules, len(steps))
    opc = case["kind"] == "operation_contract"
    if opc and not (rec.get("extra_steps") and rec.get("extra_assertions")) and rec["mode"] == "verdict":
        reasons.append("an operation_contract verdict case takes its steps and its expectations from the approval record (extra_steps and extra_assertions); none is invented")
    if rec["mode"] == "verdict" and not asserts and not opc:
        reasons.append("a verdict approval needs an executable expectation; this case has none (an unknown expectation allows an observation-only approval, which gives no pass or fail)")
    if not steps and not reasons and not (opc and rec.get("extra_steps")):
        reasons.append("no executable step")
    if reasons:
        return None, reasons
    cl = case.get("cleanup") or {}
    ef = cl.get("effects") or {}
    persistent = any(s["effects"]["persistent_change"] == "possible" for s in steps) or (cl.get("class") in ("supported_inverse_action", "supported_cleanup_sequence", "isolated_state_required"))       # an UNKNOWN cleanup class is recorded as uncertainty, not as a declared change
    spec = {"schema": SPEC_SCHEMA, "id": "X-" + case["id"], "mode": rec["mode"], "verdict_allowed": rec["mode"] == "verdict",
            "plan": {"case_id": case["id"], "case_sha256": case_sha256(case), "case_kind": case["kind"], "case_status": case["status"], "plan_test_cases_sha256": plan_sha, "rule": case.get("rule")},
            "approval": {"mode": rec["mode"], "approved_by": rec["approved_by"], "approved_at": rec.get("approved_at"), "record_sha256": sha(rec), "bound_case_sha256": rec["case_sha256"]},
            "scope": {"package": case["scope"]["package"], "recorded_device": case["scope"].get("device"), "build_links": case["scope"].get("build_links")},
            "preconditions": _start_conditions(case, steps), "steps": steps,
            "assertions": asserts if rec["mode"] == "verdict" else [], "assertions_not_executed": len(asserts) if rec["mode"] != "verdict" else 0,
            "expectation": {"sources": case.get("expectation_sources"), "review_authority": (case.get("review") or {}).get("authority"), "business_expectation": "unknown unless a specification-supplied expectation is attached"},
            "cleanup": {"class": cl.get("class"), "steps": [], "executable": False, "reason": "the plan describes the cleanup in words; it carries no control identity or ordered steps, and none is invented",
                        "restoration_claim": {"exact_inverse": bool(ef.get("exact_inverse")), "differences": ef.get("differences"), "residue": cl.get("residue"), "residual_state": cl.get("residual_state"), "measured_scope": cl.get("measured_scope")}},
            "capabilities": sorted({s["action"] for s in steps}), "authorization_needs": {"persistent_change": bool(persistent), "cleanup": False, "permission_operations": False, "network_changes": False, "gestures": {"swipe": False, "long_press": False}, "operation_tokens": [], "operation_token_patterns": [],
                                                                                         "data_references": sorted({s["data_ref"] for s in steps if s.get("data_ref")})},
            "execution_blockers": case.get("execution_blockers") or [], "dependencies": [d.get("text") for d in case.get("dependencies") or []],
            "qualifications": list(case.get("qualifications") or []) + notes, "evidence_refs": [r.get("e") for r in case.get("evidence") or []], "negative_control": None}
    if opc:
        spec["ui_free"] = True              # present ONLY on an operation-only spec (other specs keep their hashes): no screen is observed and no UI-automation session is needed
    spec["spec_sha256"] = spec_sha256(spec)
    return spec, []


def perturb(spec, kind):
    """A negative-control twin of a spec: the SAME steps with one deliberate fault in the test (never in the app). It is flagged and kept apart from normal results."""
    if kind not in NEGATIVE_KINDS:
        raise ValueError("unknown perturbation")
    t = json.loads(json.dumps(spec))
    t["id"] = f"NC-{kind}-{spec['id']}"; t["negative_control"] = {"of": spec["id"], "perturbation": kind, "expected_result": "fail" if kind != "missing_trigger" else "blocked",
                                                                 "meaning": "a deliberately faulty twin: its failure demonstrates test sensitivity and is not an application failure"}
    if kind == "wrong_expected_text":
        a = next((a for a in t["assertions"] if a["kind"] == "texts_present"), None)
        if a is None:
            raise ValueError("no texts_present assertion to perturb")
        a["expected"]["texts"] = [a["expected"]["texts"][0] + " (perturbed)"] + a["expected"]["texts"][1:]
    elif kind == "wrong_family":
        a = next((a for a in t["assertions"] if a["kind"] == "family_equals"), None)
        if a is None:
            raise ValueError("no family_equals assertion to perturb")
        a["expected"]["family"] = "0" * 16
    elif kind == "missing_trigger":
        p = next((p for p in t["preconditions"] if p["type"] == "screen_family"), None)
        if p is None:
            raise ValueError("no start family to perturb")
        p["family"] = "f" * 16
    t["spec_sha256"] = spec_sha256(t)
    return t


# ---- generate / check -----------------------------------------------------------------------------------------------------------------
def _apply_cleanup(spec, cr, case, root):
    """Attach OWNER-APPROVED cleanup steps whose every step names a recorded action (file hash and action line verified). Nothing is derived or invented: a plan that only describes cleanup in words keeps no executable cleanup."""
    why = []
    if cr.get("case_sha256") != case_sha256(case):
        why.append("the cleanup record is bound to a different revision of the case (stale)")
    if not str(cr.get("approved_by") or "").strip():
        why.append("the cleanup record names no approver")
    steps = []
    for n, st in enumerate(cr.get("steps") or [], 1):
        c, src = st.get("control") or {}, st.get("source") or {}
        if st.get("action") not in ("tap", "back"):
            why.append(f"cleanup step {n}: unsupported action {st.get('action')!r}"); continue
        p = os.path.join(root, src.get("path", ""))
        if not os.path.isfile(p) or M.sha256_file(p) != src.get("sha256"):
            why.append(f"cleanup step {n}: the source file is missing or changed"); continue
        line = next((a for a in _jl(p) if a.get("id") == src.get("action_id")), None)
        want_type = "back" if st["action"] == "back" else "tap"
        if line is None or line.get("type") != want_type or (st["action"] == "tap" and ((line.get("element") or {}).get("key") != c.get("element_key") or not c.get("element_key"))):
            why.append(f"cleanup step {n}: the named recorded action does not match the step's action and control key"); continue
        ctrl = {"class": None, "label": "BACK", "element_key": "back", "field": None, "resource_id": None} if st["action"] == "back" else _ctrl(c)
        steps.append({"n": n, "action": st["action"], "role": "cleanup", "intent": f"cleanup step {n}", "control": ctrl, "binding": {"basis": "system_back" if st["action"] == "back" else "recorded_key"}, "effects": {"persistent_change": "possible", "basis": "cleanup"},
                      "source": {"path": src["path"], "sha256": src["sha256"], "action_id": src["action_id"]}})
    if not steps and not why:
        why.append("the cleanup record has no steps")
    vf = cr.get("verify") or {}; stg = vf.get("storage") or {}
    for kk in stg.get("keys_absent_after") or []:
        if not (isinstance(kk, dict) and kk.get("file") and (kk.get("name") or kk.get("mac"))):
            why.append("storage.keys_absent_after entries need a file and a key name or keyed digest")
    if "storage_counts" in vf:
        why.append("storage_counts alone cannot verify a cleanup: approve predicates (verify.storage) instead; counts only corroborate")
    if why:
        return why
    spec["cleanup"].update({"steps": steps, "executable": True, "reason": "steps taken from recorded actions named in an approved cleanup record",
                            "verify": {"texts_present": [t for t in vf.get("texts_present") or [] if isinstance(t, str)],
                                       "storage": ({"created_state_removed": bool(stg.get("created_state_removed")), "baseline_state_preserved": bool(stg.get("baseline_state_preserved")), "keys_absent_after": list(stg.get("keys_absent_after") or []),
                                                    "declared_residue": [x for x in stg.get("declared_residue") or [] if isinstance(x, str)]} if stg else {})},
                            "approved_by": cr["approved_by"], "record_sha256": sha(cr), "basis": cr.get("basis")})
    spec["authorization_needs"]["cleanup"] = True
    spec["authorization_needs"]["persistent_change"] = True
    spec["spec_sha256"] = spec_sha256(spec)
    return []


def _baseline_texts(path):
    """The visible whole strings of one RECORDED capture (editable fields never read): text, else description, stripped."""
    doc = M.read_json(path)
    return {(e.get("text") or e.get("desc") or "").strip() for e in doc.get("elements") or [] if not (e.get("editable") or "editable" in (e.get("flags") or []))} - {""}


def _contradictions(assertions, texts):
    out = []
    for a in assertions:
        if a["kind"] not in ("texts_present", "texts_absent"):
            continue
        want = a["kind"] == "texts_present"
        for t in a["expected"]["texts"]:
            if (t in texts) != want:
                out.append({"assertion_id": a["id"], "kind": a["kind"], "authority": a["authority"], "text": t, "recorded_baseline": "shown" if t in texts else "not_shown"})
    return out


def _baseline_filter(spec, cid, bmap, root):
    """Compare a verdict spec's text assertions with the case's OWN recorded capture. NOTHING IS REMOVED OR ALTERED.
    - observed-regression assertions (authority regression_baseline) the baseline contradicts: the case is REFUSED and a proposed amendment is returned; the approval stays bound to the unamended revision, so only an amended and newly approved revision can compile.
    - specification (or any other) authority the baseline contradicts: the disagreement is PRESERVED in the spec and evaluated at run time; the baseline may be the incorrect side.
    Returns (refusal reasons, amendment proposal or None)."""
    if not bmap or cid not in bmap:
        spec["baseline_check"] = {"checked": False, "why": "no recorded capture was supplied for this case: its text assertions were not compared with the baseline"}
        spec["spec_sha256"] = spec_sha256(spec)
        return [], None
    path = os.path.join(root, bmap[cid])
    try:
        texts = _baseline_texts(path)
    except (OSError, ValueError) as e:
        return [f"the baseline capture could not be read: {e.__class__.__name__}"], None
    con = _contradictions(spec["assertions"], texts)
    reg = [c for c in con if c["authority"] == "regression_baseline"]
    kept = [c for c in con if c["authority"] != "regression_baseline"]
    if reg and spec["mode"] == "verdict":
        prop = {"case_id": cid, "current_case_sha256": spec["plan"]["case_sha256"], "baseline_capture": bmap[cid], "baseline_capture_sha256": M.sha256_file(path), "contradictions": reg,
                "status": "proposed_not_approved", "how": "`me.py qa amend` writes an amended plan revision with its own hash; the owner approves that revision; only then does `qa generate` compile it"}
        return [f"baseline_contradiction: {len(reg)} observed-regression text assertion(s) contradict the case's own recorded capture ({', '.join(repr(c['text']) for c in reg)}); the approved revision is not compiled and nothing was altered; an amendment is proposed (amendments.jsonl) and needs its own approval"], prop
    spec["baseline_check"] = {"checked": True, "capture_file": bmap[cid], "capture_sha256": M.sha256_file(path), "match": "exact", "contradictions": [], "preserved_disagreements": kept,
                              "meaning": "no assertion was removed or changed; a specification-authority disagreement with the recorded baseline is preserved because the baseline may show incorrect application behaviour"}
    spec["spec_sha256"] = spec_sha256(spec)
    return [], None


def propose_amendments(plan_dir, root, case_ids, baseline_path, out_dir):
    """Write an AMENDED copy of the plan for named cases whose observed-regression text assertions their own recorded capture contradicts. The amended case gets a new revision hash (so any approval of the old revision is stale); each change is listed with its basis; nothing is approved. Specification-authority assertions are never amended. -> report."""
    if os.path.exists(out_dir):
        raise ValueError("the output directory must be new")
    bdoc = M.read_json(baseline_path)
    if bdoc.get("schema") != "me.qa-baseline-captures/1":
        raise ValueError("the baseline file must have schema me.qa-baseline-captures/1")
    bmap = bdoc.get("captures") or {}
    hdr, cases, ev = load_plan(plan_dir)
    rules = DEFAULT_RULES
    report, new_lines = [], []
    for c in cases:
        if c["id"] not in case_ids:
            new_lines.append(c); continue
        row = {"case_id": c["id"], "old_case_sha256": case_sha256(c), "status": "no_amendment_needed", "changes": [], "not_amended": []}
        if c["id"] not in bmap:
            row["status"] = "no_baseline_capture_given"; report.append(row); new_lines.append(c); continue
        path = os.path.join(root, bmap[c["id"]]); texts = _baseline_texts(path)
        steps = extract_steps(c, [], rules); asserts, _ = extract_assertions(c, root, ev, rules, len(steps))
        con = _contradictions(asserts, texts)
        amended = copy.deepcopy(c); changes = []
        for x in con:
            if x["authority"] != "regression_baseline":
                row["not_amended"].append(dict(x, why="specification-authority assertions are preserved, never weakened to match a baseline")); continue
            hit = False
            for i, v in enumerate((amended.get("outcome_semantics") or {}).get("visible_change") or []):
                if not isinstance(v, dict) or v.get("link_basis") != "recorded_capture_ids":
                    continue
                key = "added_short_labels" if x["kind"] == "texts_present" else "removed_short_labels"
                if x["text"] in (v.get(key) or []):
                    v[key] = [t for t in v[key] if t != x["text"]]
                    changes.append({"path": f"outcome_semantics.visible_change[{i}].{key}", "removed_text": x["text"], "assertion_kind": x["kind"], "recorded_baseline": x["recorded_baseline"]}); hit = True
            if not hit:
                row["not_amended"].append(dict(x, why="the assertion does not come from the case's own visible-change list (for example an external workflow file), so it cannot be amended here"))
        if changes:
            amended["amendments"] = list(amended.get("amendments") or []) + [{"schema": "me.qa-amendment/1", "status": "proposed_not_approved", "amended_from_case_sha256": row["old_case_sha256"], "baseline_capture": bmap[c["id"]], "baseline_capture_sha256": M.sha256_file(path),
                                                                              "changes": changes, "reason": "observed-regression text assertions contradicted by the case's own recorded capture", "approval": "none: this revision needs its own owner approval"}]
            row.update({"status": "amendment_proposed", "changes": changes, "new_case_sha256": case_sha256(amended)})
        report.append(row); new_lines.append(amended)
    os.makedirs(out_dir)
    dst = os.path.join(out_dir, "plan")
    shutil.copytree(plan_dir, dst)
    with open(os.path.join(dst, "test-cases.jsonl"), "w", encoding="utf-8") as fh:
        fh.write("".join(canon(x) + "\n" for x in new_lines))
    doc = {"schema": "me.qa-amendment-report/1", "source_plan": plan_dir, "source_test_cases_sha256": M.sha256_file(os.path.join(plan_dir, "test-cases.jsonl")), "amended_plan": dst, "amended_test_cases_sha256": M.sha256_file(os.path.join(dst, "test-cases.jsonl")), "cases": report,
           "meaning": "a PROPOSAL: the amended plan is a derived copy (its plan-level files are the source's and are not re-sealed); an old approval no longer matches an amended revision; nothing is approved"}
    with open(os.path.join(out_dir, "amendments.json"), "w") as fh:
        json.dump(doc, fh, indent=1, sort_keys=True)
    PV.restrict(out_dir)
    return doc


def generate(plan_dir, root, approvals_path, out_dir, rules_path=None, time_stamp=None, negatives=(), cleanup_path=None, baseline_path=None):
    if os.path.exists(out_dir):
        raise ValueError("the output directory must be new")
    rules = load_rules(rules_path)
    hdr, cases, ev = load_plan(plan_dir)
    by_id = {c["id"]: c for c in cases}
    plan_sha = M.sha256_file(os.path.join(plan_dir, "test-cases.jsonl"))
    ap_doc, recs = read_approvals(approvals_path)
    cdoc = M.read_json(cleanup_path) if cleanup_path else None
    if cdoc is not None and cdoc.get("schema") != CLEANUP_SCHEMA:
        raise ValueError(f"the cleanup file must have schema {CLEANUP_SCHEMA}")
    cmap = {r.get("case_id"): r for r in (cdoc or {}).get("records") or []}
    bdoc = M.read_json(baseline_path) if baseline_path else None
    if bdoc is not None and bdoc.get("schema") != "me.qa-baseline-captures/1":
        raise ValueError("the baseline file must have schema me.qa-baseline-captures/1")
    bmap = (bdoc or {}).get("captures") or {}
    specs, refused, seen, amendments = [], [], set(), []
    for rec in recs:
        cid = rec.get("case_id")
        if cid in seen:
            refused.append({"case_id": cid, "reasons": ["a second approval record for the same case: only one is accepted"]}); continue
        seen.add(cid)
        case = by_id.get(cid)
        prob = _approval_problem(rec, case)
        if prob:
            refused.append({"case_id": cid, "reasons": [prob]}); continue
        spec, why = build_spec(case, rec, root, ev, rules, plan_sha)
        if not why and (rec.get("step_parameters") or rec.get("extra_steps") or rec.get("runtime_preconditions") or any(s["action"] == "scroll" for s in spec["steps"])):
            why = _apply_extensions(spec, rec, case, root, rules)
        if not why and cid in cmap:
            why = _apply_cleanup(spec, cmap[cid], case, root)
        if not why:
            why, prop = _baseline_filter(spec, cid, bmap, root)
            if prop:
                amendments.append(prop)
        if why:
            refused.append({"case_id": cid, "reasons": why})
        else:
            specs.append(spec)
    for kind in negatives:
        for s in [x for x in specs if x["mode"] == "verdict" and not x["negative_control"]]:
            try:
                specs.append(perturb(s, kind))
            except ValueError:
                pass
    specs.sort(key=lambda s: s["id"])
    header = {"schema": HEADER_SCHEMA, "plan": {"test_cases_sha256": plan_sha, "qa_json_sha256": M.sha256_file(os.path.join(plan_dir, "qa.json")), "cases_in_plan": len(cases)}, "approvals_sha256": M.sha256_file(approvals_path), "cleanup_records_sha256": M.sha256_file(cleanup_path) if cleanup_path else None,
              "rules": {k: rules[k] for k in sorted(rules)}, "counts": {"approval_records": len(recs), "compiled": len(specs), "refused": len(refused), "not_approved_cases_not_compiled": len(cases) - len(seen & set(by_id)),
                                                                           "by_mode": dict(collections.Counter(s["mode"] for s in specs))},
              "meaning": "executable specifications, not results: nothing was run, approved or authorized by this file; a run needs its own authorization bound to these spec hashes"}
    files = {"exec-specs.jsonl": "".join(canon(s) + "\n" for s in specs), "refused.jsonl": "".join(canon(r) + "\n" for r in refused), "amendments.jsonl": "".join(canon(r) + "\n" for r in amendments), "exec.json": json.dumps(header, indent=1, sort_keys=True) + "\n"}
    blob = "\n".join(files.values())
    for kind, rx in R.TOKEN_PATTERNS:
        if kind not in ("long_hex", "masked_password", "long_b64") and rx.search(blob):
            raise ValueError(f"a secret-shaped string ({kind}) is in the generated specifications: nothing was written")
    os.makedirs(out_dir)
    for n, t in files.items():
        with open(os.path.join(out_dir, n), "w", encoding="utf-8") as fh:
            fh.write(t)
    with open(os.path.join(out_dir, "build-info.json"), "w") as fh:
        json.dump({"built_at": time_stamp or time.strftime("%Y-%m-%dT%H:%M:%S%z"), "files": {n: hashlib.sha256(t.encode()).hexdigest() for n, t in files.items()}, "note": "the only non-deterministic file"}, fh, indent=1)
    PV.restrict(out_dir)
    return header["counts"]


def load_specs(spec_dir):
    return M.read_json(os.path.join(spec_dir, "exec.json")), _jl(os.path.join(spec_dir, "exec-specs.jsonl"))


def check(spec_dir, plan_dir=None, root=None):
    problems = []
    try:
        hdr, specs = load_specs(spec_dir)
    except (OSError, ValueError) as e:
        return {"ok": False, "problems": [f"unreadable: {e}"]}
    if hdr.get("schema") != HEADER_SCHEMA:
        problems.append("wrong header schema")
    bi = os.path.join(spec_dir, "build-info.json")
    if os.path.exists(bi):
        for n, h in (M.read_json(bi).get("files") or {}).items():
            if M.sha256_file(os.path.join(spec_dir, n)) != h:
                problems.append(f"{n} differs from its recorded hash")
    cases = {}
    if plan_dir:
        _, pc, _ = load_plan(plan_dir)
        cases = {c["id"]: c for c in pc}
        if M.sha256_file(os.path.join(plan_dir, "test-cases.jsonl")) != hdr["plan"]["test_cases_sha256"]:
            problems.append("the plan's test-cases.jsonl differs from the one the specifications were compiled from")
    seen = set()
    for s in specs:
        i = s.get("id")
        if i in seen:
            problems.append(f"{i}: duplicate spec id")
        seen.add(i)
        if s.get("schema") != SPEC_SCHEMA or s.get("spec_sha256") != spec_sha256(s):
            problems.append(f"{i}: schema or spec hash wrong"); continue
        if s["mode"] == "verdict" and not s["assertions"]:
            problems.append(f"{i}: a verdict spec has no assertion")
        if s["mode"] == "observation_only" and (s["assertions"] or s["verdict_allowed"]):
            problems.append(f"{i}: an observation-only spec carries assertions or allows a verdict")
        if s["verdict_allowed"] != (s["mode"] == "verdict"):
            problems.append(f"{i}: verdict_allowed disagrees with the mode")
        if not s["steps"] or [x["n"] for x in s["steps"]] != sorted(x["n"] for x in s["steps"]):
            problems.append(f"{i}: steps missing or not ordered")
        for st in s["steps"]:
            c = st["control"]
            if st["action"] not in DEFAULT_RULES["supported_actions"]:
                problems.append(f"{i}: step {st['n']} has an unsupported action {st['action']!r}")
            if st["action"] not in ("back",) + _GUARDED and not (c.get("element_key") or c.get("label") or c.get("field") or c.get("resource_id")):
                problems.append(f"{i}: step {st['n']} has no control identity")
            if st["action"] in ("scroll", "swipe", "long_press"):
                ww = []; _check_params(st["action"], st.get("params"), DEFAULT_RULES, ww, f"step {st['n']}")
                problems += [f"{i}: {x}" for x in ww]
            if st["action"] in ("tap", "back", "input") and st.get("params"):
                problems.append(f"{i}: step {st['n']} carries parameters although {st['action']} takes none (an old step is never reinterpreted as another action)")
            if st["action"] in ("permission_set", "network_scenario") and not st.get("required_token"):
                problems.append(f"{i}: step {st['n']} needs the exact token of the guarded operation it translates")
            if st["binding"]["basis"] == "recorded_key" and not c.get("element_key"):
                problems.append(f"{i}: step {st['n']} claims a recorded key but has none")
            if st["action"] == "input" and not st.get("data_ref"):
                problems.append(f"{i}: input step {st['n']} has no data reference name")
            if "value" in st or "secret" in st or "value" in c:
                problems.append(f"{i}: step {st['n']} carries a value field: values never belong in a spec")
        if s.get("ui_free"):
            if s["plan"].get("case_kind") != "operation_contract" or any(x["action"] not in ("permission_inspect", "permission_set") for x in s["steps"] + (s["cleanup"].get("steps") or [])):
                problems.append(f"{i}: an operation-only (ui_free) spec may hold only an operation_contract case with permission_inspect and permission_set steps")
        elif s["plan"].get("case_kind") == "operation_contract":
            problems.append(f"{i}: an operation_contract spec must be marked ui_free")
        cl = s["cleanup"]
        if cl.get("executable") != bool(cl.get("steps")):
            problems.append(f"{i}: cleanup.executable disagrees with its steps")
        for st in cl.get("steps") or []:
            if st["action"] in ("tap", "back") and (not st.get("source") or (st["action"] == "tap" and not st["control"].get("element_key"))):
                problems.append(f"{i}: a cleanup step lacks a control key or its recorded source")
            elif st["action"] not in ("tap", "back") and st["action"] not in DEFAULT_RULES["supported_actions"]:
                problems.append(f"{i}: a cleanup step has an unsupported action")
        if cl.get("steps") and not (s["authorization_needs"]["cleanup"] and cl.get("approved_by")):
            problems.append(f"{i}: executable cleanup needs its own approver and authorization need")
        for a in s["assertions"]:
            if not a.get("source") or not a.get("authority") or not a.get("scope") or not a.get("provenance"):
                problems.append(f"{i}: assertion {a.get('id')} lacks source, authority, scope or provenance")
        an = s["authorization_needs"]
        acts_ = {x["action"] for x in s["steps"]} | {x["action"] for x in s["cleanup"].get("steps") or []}
        gs_ = an.get("gestures") or {}                                    # specs made before gestures existed carry no gestures block: read as none
        if bool(an.get("permission_operations")) != (bool(acts_ & {"permission_set", "permission_prompt"}) or any(x.get("trigger") == "permission_request" for x in s["steps"])) or bool(an.get("network_changes")) != ("network_scenario" in acts_) or bool(gs_.get("swipe")) != ("swipe" in acts_) or bool(gs_.get("long_press")) != ("long_press" in acts_):
            problems.append(f"{i}: the authorization needs disagree with the steps")
        if cases:
            c = cases.get(s["plan"]["case_id"])
            if c is None or case_sha256(c) != s["plan"]["case_sha256"] or s["approval"]["bound_case_sha256"] != s["plan"]["case_sha256"]:
                problems.append(f"{i}: the spec does not correspond to the current plan case (changed or missing)")
        if s["negative_control"] and not s["id"].startswith("NC-"):
            problems.append(f"{i}: a negative control must be marked by its id")
    blob = "\n".join(canon(s) for s in specs)
    for kind, rx in R.TOKEN_PATTERNS:
        if kind not in ("long_hex", "masked_password", "long_b64") and rx.search(blob):
            problems.append(f"a secret-shaped string ({kind}) in the specifications: heuristic check")
    return {"ok": not problems, "problems": problems, "specs": len(specs),
            "meaning": "structure, hashes and correspondence only; it does not show that a spec is correct, approved for a run or safe to share"}
