"""Phase 16 locator intelligence: stale-control detection and an OFFLINE, derived selector-reliability report. Standard library only; read-only on run directories.

Nothing here changes a case or heals a binding. A report names what was observed in the runs it was given, separates locator failures from transport failures,
unavailable observations and uncertain delivery, states sample sizes, and writes a NEW derived directory (no persistent database)."""
import collections, hashlib, json, os, time

SCHEMA = "me.selector-reliability/1"
LOCATOR = ("locator_ambiguous", "locator_not_found", "locator_stale", "locator_disagrees")
SCOPE_NOTE = ("counts describe only the runs listed in `sources`; they say nothing about other runs, builds, devices or applications; "
              "an observed rate over few attempts is not a reliability claim")


def stale_status(control, rows, seen_keys):
    """Binding status for a recorded key that no current control carries. `stale` only on evidence: the key was seen earlier in THIS run (the control existed and is now gone or changed).
    A control with the same label but another key is reported as a count, never accepted as a substitute. -> (status, details)."""
    key = control.get("element_key")
    same_label = [r for r in rows if control.get("label") and (r.get("text") or r.get("desc") or r.get("label") or "").strip() == control["label"] and (not control.get("class") or r["class"] == control["class"])]
    if key and key in seen_keys:
        return "stale", {"seen_earlier_in_run": seen_keys[key], "same_label_candidates": len(same_label), "evidence": "the recorded key was observed earlier in this run and is not on the current screen"}
    return "not_found", {"same_label_candidates": len(same_label)}


def _jl(path):
    out = []
    try:
        with open(path) as fh:
            for line in fh:
                if line.strip():
                    try:
                        out.append(json.loads(line))
                    except ValueError:
                        pass
    except OSError:
        pass
    return out


def _find_qa_dirs(run_dir):
    """QA run directories under `run_dir` (a qa run dir itself, or a folder holding some): those that contain exec/results.jsonl."""
    if os.path.exists(os.path.join(run_dir, "exec", "results.jsonl")):
        return [run_dir]
    found = []
    for root, dirs, files in os.walk(run_dir):
        if root.endswith(os.sep + "exec") and "results.jsonl" in files:
            found.append(os.path.dirname(root))
    return sorted(found)


def id_kind(ctl):
    """The kind of identifier a control offers, strongest first: resource_id, content_desc, text, label (kind unspecified), or class_only. Reported as observed; no kind is assumed stable."""
    if ctl.get("resource_id"):
        return "resource_id"
    if ctl.get("desc"):
        return "content_desc"
    if ctl.get("text"):
        return "text"
    if ctl.get("label"):
        return "label"
    if ctl.get("class"):
        return "class_only"
    return "unknown"                                      # the control of the row could not be identified (no matching spec step): never counted as a kind


def _tag(label, include_labels):
    if not label:
        return None
    return label if include_labels else "sha256:" + hashlib.sha256(label.encode()).hexdigest()[:10]


def _spec_controls(specs_dir):
    """(case_id, step n) -> control identity from an exec-specs directory (optional; enriches locator failures that never reached a control)."""
    out = {}
    for s in _jl(os.path.join(specs_dir, "exec-specs.jsonl")) if specs_dir else []:
        for st in s.get("steps") or []:
            c = st.get("control") or {}
            out[(s["plan"]["case_id"], st["n"])] = {"element_key": c.get("element_key"), "class": c.get("class"), "label": c.get("label"), "resource_id": c.get("resource_id"), "basis": (st.get("binding") or {}).get("basis")}
    return out


def _qa_attempts(run_dir, controls, include_labels):
    man = {}
    try:
        man = json.load(open(os.path.join(run_dir, "manifest.json")))
    except (OSError, ValueError):
        pass
    package = ((man.get("target") or {}).get("package")) or None
    acts = {a.get("spec_step"): a for a in _jl(os.path.join(run_dir, "actions", "actions.jsonl")) if a.get("spec_step") is not None}
    rows = []
    for r in _jl(os.path.join(run_dir, "exec", "results.jsonl")):
        if r.get("negative_control"):
            continue
        cid = r["case_id"]
        for st in r.get("steps") or []:
            b = st.get("binding") or {}
            ctl = dict(controls.get((cid, st["n"])) or {})
            act = acts.get(st["n"]) if len(r.get("steps") or []) == 1 or st.get("delivery") == "delivered" else None
            if act and act.get("element", {}).get("key"):
                ctl.setdefault("element_key", act["element"]["key"])
            bstatus = b.get("status")
            if bstatus in ("ambiguous", "not_found", "stale", "disagrees"):
                cat = "locator_" + bstatus
            elif bstatus == "bound":
                cat = {"delivered": "bound_delivered", "unknown_delivery": "bound_unknown_delivery", "not_attempted": "bound_not_dispatched"}.get(st.get("delivery"), "bound_other")
                if cat == "bound_delivered" and st.get("status") == "completed_unobserved":
                    cat = "bound_delivered_observation_unavailable"
            elif str(r.get("block_reason") or "").startswith("observation_failed_before") and st.get("delivery") == "not_attempted" and st["n"] == (r.get("steps_attempted") or 0) + 1:
                cat = "observation_unavailable"
            elif str(r.get("block_reason") or "").startswith("capability_unavailable"):
                cat = "capability_unavailable"
            else:
                continue
            rows.append({"app": package, "case_id": cid, "step": st["n"], "action": st.get("action"), "run": man.get("run_id") or os.path.basename(run_dir), "category": cat, "basis": b.get("basis") or ctl.get("basis"),
                         "element_key": ctl.get("element_key"), "class": ctl.get("class"), "label": _tag(ctl.get("label"), include_labels), "id_kind": id_kind(ctl)})
    return package, man, rows


def _exploration_attempts(run_dir, include_labels):
    man = {}
    try:
        man = json.load(open(os.path.join(run_dir, "manifest.json")))
    except (OSError, ValueError):
        return None, {}, []
    package = ((man.get("target") or {}).get("package")) or None
    rows = []
    for a in _jl(os.path.join(run_dir, "actions", "actions.jsonl")):
        o = a.get("outcome")
        if o is None or not isinstance(a.get("element"), dict):
            continue
        if str(o).startswith("skipped"):
            continue
        cat = {"new_state": "performed_observed", "known_state": "performed_observed", "no_change": "performed_observed", "scrolled": "performed_observed", "input_done": "performed_observed",
               "failed": "action_failed", "left_app": "left_application", "interrupted_unknown": "unknown_delivery", "interrupted_before_tap": "not_dispatched"}.get(o)
        if cat is None:
            continue
        e = a["element"]
        rows.append({"app": package, "case_id": None, "step": a.get("id"), "action": "tap", "run": man.get("run_id") or os.path.basename(run_dir), "category": cat, "basis": "exploration_live_key",
                     "element_key": e.get("key"), "class": e.get("class"), "label": _tag(e.get("label"), include_labels), "id_kind": id_kind(e)})
    return package, man, rows


def derive(run_dirs, out_dir, *, specs_dirs=(), include_labels=False, clock=time.time, min_attempts=5):
    """Write a NEW derived directory out_dir (refused when it exists) with reliability.json and reliability.md from existing runs; the sources are never modified."""
    if os.path.exists(out_dir):
        raise FileExistsError(f"{out_dir} exists: a derived report always goes to a new directory")
    controls = {}
    for sd in specs_dirs:
        controls.update(_spec_controls(sd))
    sources, rows = [], []
    for rd in run_dirs:
        qdirs = _find_qa_dirs(rd)
        if qdirs:
            for q in qdirs:
                pkg, man, rr = _qa_attempts(q, controls, include_labels)
                sources.append({"run_dir": q, "kind": "qa_execution", "app": pkg, "attempts": len(rr)}); rows += rr
        else:
            pkg, man, rr = _exploration_attempts(rd, include_labels)
            sources.append({"run_dir": rd, "kind": "exploration" if man else "unreadable", "app": pkg, "attempts": len(rr)}); rows += rr
    apps = {}
    for app in sorted({r["app"] or "unknown" for r in rows}):
        ar = [r for r in rows if (r["app"] or "unknown") == app]
        cat = collections.Counter(r["category"] for r in ar)
        loc = sum(v for k, v in cat.items() if k in LOCATOR)
        bound = sum(v for k, v in cat.items() if k.startswith("bound_"))
        by_basis = {}
        for b in sorted({r["basis"] or "unknown" for r in ar}):
            br = [r for r in ar if (r["basis"] or "unknown") == b]
            c = collections.Counter(x["category"] for x in br)
            by_basis[b] = {"binding_attempts": sum(v for k, v in c.items() if k in LOCATOR or k.startswith("bound_")), "locator_failures": sum(v for k, v in c.items() if k in LOCATOR), "categories": dict(sorted(c.items()))}
        per = collections.defaultdict(list)
        for r in ar:
            per[(r["case_id"], r["step"], r["element_key"] or "unbound")].append(r)
        controls_out = []
        for (cid, step, key), rs in sorted(per.items(), key=lambda x: str(x[0])):
            c = collections.Counter(x["category"] for x in rs)
            nl = sum(v for k, v in c.items() if k in LOCATOR)
            controls_out.append({"case_id": cid, "step": step, "element_key": None if key == "unbound" else key, "class": rs[0]["class"], "label": rs[0]["label"], "attempts": len(rs), "runs": len({x["run"] for x in rs}),
                                 "categories": dict(sorted(c.items())), "locator_failures": nl, "observed_locator_failure_rate": round(nl / (nl + sum(v for k, v in c.items() if k.startswith("bound_"))), 3) if (nl + sum(v for k, v in c.items() if k.startswith("bound_"))) else None,
                                 "sample_size_note": "rate over the binding attempts of this control in these runs only"})
        # identifier-kind ranking: ONLY from QA binding attempts (a recorded control was looked up on a live screen); exploration rows have no binding outcome and only show availability
        kinds = {}
        for k in sorted({r.get("id_kind") or "unknown" for r in ar}):
            kr = [r for r in ar if (r.get("id_kind") or "unknown") == k]
            kc = collections.Counter(x["category"] for x in kr)
            kl, kb = sum(v for c_, v in kc.items() if c_ in LOCATOR), sum(v for c_, v in kc.items() if c_.startswith("bound_"))
            kinds[k] = {"controls_seen": len({x["element_key"] for x in kr if x["element_key"]}), "rows": len(kr), "binding_attempts": kl + kb, "locator_failures": kl,
                        "observed_locator_failure_rate": round(kl / (kl + kb), 3) if (kl + kb) else None, "enough_attempts_to_rank": (kl + kb) >= min_attempts}
        ranked = sorted([k for k, v in kinds.items() if v["enough_attempts_to_rank"] and k != "unknown"], key=lambda k: (kinds[k]["observed_locator_failure_rate"], k))
        ranking = {"min_attempts": min_attempts, "order_best_first": ranked, "not_ranked_insufficient_attempts": sorted(k for k, v in kinds.items() if not v["enough_attempts_to_rank"] or k == "unknown"), "by_kind": kinds,
                   "meaning": "ordered by the OBSERVED locator failure rate in these runs only; a kind with fewer than min_attempts binding attempts is not ranked; this is not a claim that any kind is stable in general"}
        apps[app] = {"attempts": len(ar), "identifier_ranking": ranking, "runs": len({r["run"] for r in ar}), "categories": dict(sorted(cat.items())), "binding_attempts": loc + bound, "locator_failures": loc,
                     "layers": {"locator": loc, "transport_or_delivery_uncertainty": cat.get("bound_unknown_delivery", 0) + cat.get("unknown_delivery", 0), "observation_unavailable": cat.get("observation_unavailable", 0) + cat.get("bound_delivered_observation_unavailable", 0),
                                "not_dispatched": cat.get("bound_not_dispatched", 0) + cat.get("not_dispatched", 0), "capability_unavailable": cat.get("capability_unavailable", 0)},
                     "by_binding_basis": by_basis, "controls": controls_out, "claim_limit": SCOPE_NOTE}
    props = []
    for app, a in apps.items():
        order = a["identifier_ranking"]["order_best_first"]
        for c in a["controls"]:
            if c["locator_failures"]:
                props.append({"app": app, "case_id": c["case_id"], "step": c["step"], "element_key": c["element_key"], "evidence": c["categories"],
                              "proposal": "review the binding of this step; a different binding would be a NEW case revision (new hash) that needs its own approval; nothing was changed",
                              "preferred_identifier_kinds_in_these_runs": order[:3], "applied": False})
    rep = {"schema": SCHEMA, "created_at": time.strftime("%Y-%m-%dT%H:%M:%S%z", time.localtime(clock())), "sources": sources, "labels": "included" if include_labels else "hashed (sha256 prefix); labels can be sensitive",
           "apps": apps, "amendment_proposals": props, "scope": SCOPE_NOTE, "derived_from": "existing run files, read-only; no persistent database; applications are reported separately and never pooled"}
    os.makedirs(out_dir, mode=0o700)
    with open(os.path.join(out_dir, "reliability.json"), "w") as fh:
        json.dump(rep, fh, indent=1)
    os.chmod(os.path.join(out_dir, "reliability.json"), 0o600)
    lines = ["# Selector reliability (derived, read-only)", "", f"Scope: {SCOPE_NOTE}.", ""]
    for app, a in apps.items():
        lines += [f"## {app}", f"- attempts {a['attempts']} in {a['runs']} run(s); binding attempts {a['binding_attempts']}; locator failures {a['locator_failures']}",
                  f"- layers: {json.dumps(a['layers'])}", f"- by binding basis: {json.dumps({k: [v['binding_attempts'], v['locator_failures']] for k, v in a['by_binding_basis'].items()})} (binding attempts, locator failures)",
                  f"- identifier kinds, best first (observed, at least {min_attempts} binding attempts): {json.dumps(a['identifier_ranking']['order_best_first'])}; not ranked: {json.dumps(a['identifier_ranking']['not_ranked_insufficient_attempts'])}", ""]
    lines.append(f"Amendment proposals (none applied): {len(props)}")
    with open(os.path.join(out_dir, "reliability.md"), "w") as fh:
        fh.write("\n".join(lines) + "\n")
    os.chmod(os.path.join(out_dir, "reliability.md"), 0o600)
    return rep


# ---- retrospective recovery analysis over EXISTING runs --------------------------------------------------------------------------------
RETRO_NOTE = ("RETROSPECTIVE: these runs were made before the Phase 16 recovery code existed (unless a run lists recovery/delivery.jsonl). The counts come from their recorded results and actions; "
              "the Phase 16 ledger, budgets, late-effect observation and re-entry did NOT execute in them, so nothing here demonstrates those behaviours. They show what the old runs recorded about failures and uncertain delivery.")


def retrospective_recovery(run_dirs, out_dir, clock=time.time):
    """Read-only, per application: what existing QA-execution and exploration runs recorded about blocked cases, causes, delivery uncertainty, retries and interruptions. Writes a NEW directory."""
    if os.path.exists(out_dir):
        raise FileExistsError(f"{out_dir} exists: a derived report always goes to a new directory")
    apps, sources = {}, []
    def app_of(pkg):
        return apps.setdefault(pkg or "unknown", {"qa_runs": 0, "explore_runs": 0, "cases": 0, "outcomes": collections.Counter(), "causes": collections.Counter(), "block_reasons": collections.Counter(),
                                                  "step_delivery": collections.Counter(), "steps_by_action": collections.Counter(), "cases_with_retry": 0, "cases_interrupted": 0, "persistent_changes_may_remain": collections.Counter(),
                                                  "exploration_action_outcomes": collections.Counter(), "exploration_counters": collections.Counter(), "runs_with_phase16_ledger": 0})
    for rd in run_dirs:
        qdirs = _find_qa_dirs(rd)
        for q in (qdirs or [rd]):
            try:
                man = json.load(open(os.path.join(q, "manifest.json")))
            except (OSError, ValueError):
                sources.append({"run_dir": q, "kind": "unreadable"}); continue
            pkg = (man.get("target") or {}).get("package")
            a = app_of(pkg)
            has16 = os.path.exists(os.path.join(q, "recovery", "delivery.jsonl")); a["runs_with_phase16_ledger"] += int(has16)
            if qdirs:
                a["qa_runs"] += 1
                for r in _jl(os.path.join(q, "exec", "results.jsonl")):
                    if r.get("negative_control"):
                        continue
                    a["cases"] += 1; a["outcomes"][r.get("outcome")] += 1; a["causes"][r.get("cause")] += 1
                    if r.get("block_reason"):
                        a["block_reasons"][r["block_reason"]] += 1
                    for st in r.get("steps") or []:
                        a["step_delivery"][st.get("delivery")] += 1; a["steps_by_action"][st.get("action")] += 1
                    a["cases_with_retry"] += int(bool(r.get("retry"))); a["cases_interrupted"] += int(bool(r.get("interrupted")))
                    a["persistent_changes_may_remain"][str(r.get("persistent_changes_may_remain"))] += 1
                sources.append({"run_dir": q, "kind": "qa_execution", "app": pkg, "phase16_ledger_present": has16})
            else:
                a["explore_runs"] += 1
                for x in _jl(os.path.join(q, "actions", "actions.jsonl")):
                    if x.get("outcome") is not None:
                        a["exploration_action_outcomes"][x["outcome"]] += 1
                try:
                    t = json.load(open(os.path.join(q, "traversal.json")))
                    for k in ("restores", "backtracks"):
                        a["exploration_counters"][k] += int(t.get(k) or 0)
                    for k, v in (t.get("counts") or {}).items():
                        if k in ("retries", "actions_attempted", "gestures_delivered", "actions_delivered"):
                            a["exploration_counters"][k] += int(v or 0)
                except (OSError, ValueError, TypeError):
                    pass
                sources.append({"run_dir": q, "kind": "exploration", "app": pkg, "phase16_ledger_present": has16})
    out_apps = {k: {kk: (dict(sorted(vv.items(), key=lambda x: str(x[0]))) if isinstance(vv, collections.Counter) else vv) for kk, vv in v.items()} for k, v in sorted(apps.items())}
    rep = {"schema": "me.retrospective-recovery/1", "created_at": time.strftime("%Y-%m-%dT%H:%M:%S%z", time.localtime(clock())), "analysis": "retrospective", "note": RETRO_NOTE, "sources": sources, "apps": out_apps,
           "derived_from": "existing run files, read-only; applications are reported separately and never pooled; counts describe only the listed runs"}
    os.makedirs(out_dir, mode=0o700)
    with open(os.path.join(out_dir, "recovery-retrospective.json"), "w") as fh:
        json.dump(rep, fh, indent=1)
    os.chmod(os.path.join(out_dir, "recovery-retrospective.json"), 0o600)
    lines = ["# Recovery-related records of existing runs (retrospective, derived, read-only)", "", RETRO_NOTE, ""]
    for app, v in out_apps.items():
        lines += [f"## {app}", f"- QA runs {v['qa_runs']} ({v['cases']} cases), exploration runs {v['explore_runs']}; runs that contain a Phase 16 ledger: {v['runs_with_phase16_ledger']}",
                  f"- outcomes {json.dumps(v['outcomes'])}; causes {json.dumps(v['causes'])}", f"- block reasons {json.dumps(v['block_reasons'])}", f"- step delivery {json.dumps(v['step_delivery'])}; retried cases {v['cases_with_retry']}; interrupted cases {v['cases_interrupted']}",
                  f"- exploration action outcomes {json.dumps(v['exploration_action_outcomes'])}; counters {json.dumps(v['exploration_counters'])}", ""]
    with open(os.path.join(out_dir, "recovery-retrospective.md"), "w") as fh:
        fh.write("\n".join(lines) + "\n")
    os.chmod(os.path.join(out_dir, "recovery-retrospective.md"), 0o600)
    return rep
