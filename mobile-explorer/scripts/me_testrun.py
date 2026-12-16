"""Phase 15: the interpreter for declarative executable specifications (me.qa-exec/1), and the result, cleanup and repeatability records.

The interpreter reuses the existing engine layer, recorder and screen-family mechanics (AgentMechanics as a library). It never chooses an action: every step comes from an approved, authorized spec.
Before acting it verifies the starting conditions, observes, resolves exactly one control by its recorded identity and checks that the control agrees with the intended action. Anything uncertain is
classified (blocked or inconclusive) and never improvised: no first-match fallback, no locator healing, no replay of a delivered or unknown-delivery action, no destructive fallback.
Values of private data are resolved from the environment inside the engine call only and are never written to a result, log, report or error.
"""
import hashlib, collections, json, os, time
import me_testgen as G
import me_privacy as PV
from me_engine import NotDispatched,  EngineError
import me_recovery as RC
import me_selectors as SEL

AUTH_SCHEMA = "me.qa-run-authorization/1"
OUTCOMES = ("pass", "fail", "blocked", "inconclusive")
CAUSES = ("application", "infrastructure", "test_defect", "unclassified")
RAW_DIRS = ("captures", "hierarchy", "screenshots", "views", "states", "transitions", "storage", "device", "logs", "errors")


# ---- authorization ------------------------------------------------------------------------------------------------------------------
def load_auth(path):
    a = json.load(open(path))
    if a.get("schema") != AUTH_SCHEMA:
        raise ValueError(f"the authorization must have schema {AUTH_SCHEMA}")
    return a


SPECIAL_ACCESS = ("BIND_ACCESSIBILITY_SERVICE", "BIND_DEVICE_ADMIN", "BIND_VPN_SERVICE", "BIND_NOTIFICATION_LISTENER_SERVICE", "SYSTEM_ALERT_WINDOW", "WRITE_SETTINGS", "MANAGE_EXTERNAL_STORAGE", "REQUEST_INSTALL_PACKAGES", "PACKAGE_USAGE_STATS", "ACCESS_ALL_FILES", "CERTIFICATE", "ROOT", "SUPERUSER", "INSTALL_PACKAGES", "MANAGE_DEVICE_ADMINS")


def check_permission_policy(policy, auth, identity, package, kind, permission, choice=None, action=None, used=None, now=None):
    """The external test policy for expected permission handling: which package, device and build, which exact permission, which choice or set action, how many operations, until when. -> list of MISMATCHES (empty: the step may proceed to the operation's own guards). Special-access settings are never handled by a runtime-permission policy. `used` is the budget counter (mutated: an attempt consumes its budget even if the operation is later refused)."""
    why = []
    if (policy or {}).get("schema") != "me.permission-policy/1":
        return ["the permission policy has no schema me.permission-policy/1"]
    if str(permission or "").split(".")[-1].upper() in SPECIAL_ACCESS or any(x in str(permission or "").upper() for x in ("ACCESSIBILITY", "DEVICE_ADMIN", "VPN", "CERTIFICATE", "ROOT")):
        return [f"{permission!r} is a special-access setting: an ordinary runtime-permission policy never approves it"]
    if policy.get("package") != package:
        why.append(f"the policy is for package {policy.get('package')!r}, not {package!r}")
    if policy.get("serial") != identity.get("serial"):
        why.append(f"the policy is for device {policy.get('serial')!r}, not {identity.get('serial')!r}")
    if policy.get("build_apk_sha256") and policy["build_apk_sha256"] != identity.get("apk_sha256"):
        why.append("the policy names a different build (apk sha256)")
    if policy.get("run_label") and policy["run_label"] != auth.get("run_label"):
        why.append(f"the policy is bound to run {policy.get('run_label')!r}, not {auth.get('run_label')!r}")
    exp = policy.get("expires_at_epoch")
    if exp is not None and (now if now is not None else time.time()) > exp:
        why.append("the policy has expired")
    rule = next((r for r in policy.get("rules") or [] if r.get("permission") == permission), None)
    if rule is None:
        why.append(f"the policy names no rule for permission {permission!r}")
        return why
    if kind == "prompt" and choice not in (rule.get("choices") or []):
        why.append(f"choice {choice!r} is not an allowed choice for {permission} (allowed: {rule.get('choices')}); nothing is granted or denied by default")
    if kind == "set" and action not in (rule.get("set_actions") or []):
        why.append(f"set action {action!r} is not allowed for {permission} (allowed: {rule.get('set_actions')})")
    key = (permission, kind); budget = int((rule.get("budget") or {}).get("prompts" if kind == "prompt" else "sets", 0))
    if used is not None:
        used[key] = used.get(key, 0) + 1
        if used[key] > budget:
            why.append(f"the operation budget for {permission} {kind} is {budget} and is exhausted")
    return why


def grant_identity(a):
    """What an allowance is: the run label with the exact package, device, build and (case, spec hash) pairs. Wording of the quoted instruction, expiry, effects and recovery decisions are NOT part of it,
    so an amended or re-dated copy of a grant that was spent is the same grant and is refused (Phase 16: the original and an amended file cannot both spend one allowance)."""
    ident = {"label": a.get("run_label"), "package": a.get("package"), "serial": (a.get("device") or {}).get("serial"), "build": a.get("build"),
             "cases": sorted((c.get("case_id"), c.get("spec_sha256")) for c in a.get("cases") or [])}
    return hashlib.sha256(json.dumps(ident, sort_keys=True).encode()).hexdigest()


def consume_authorization(auth_path, ledger_path, run_id, now=None):
    """A run authorization is SINGLE-USE and must quote the owner instruction it rests on. Writing an authorization file is not owner authorization: a live run refuses a file without `owner_instruction`, and a file whose sha256 the ledger already holds (so no second run, replacement or retry can reuse it silently). The entry is written BEFORE any device contact. -> the ledger record."""
    raw = open(auth_path, "rb").read()
    a = json.loads(raw)
    if not str(a.get("owner_instruction") or "").strip():
        raise ValueError("the authorization names no owner_instruction: a run authorization file is not itself owner authorization; quote the instruction it rests on")
    h, gid = hashlib.sha256(raw).hexdigest(), grant_identity(a)
    if os.path.exists(ledger_path):
        for l in open(ledger_path):
            if not l.strip():
                continue
            row = json.loads(l)
            if row.get("authorization_sha256") == h:
                raise ValueError(f"authorization_already_used: this authorization file was already consumed by run {row.get('run_id')}; a repeat, replacement or retry needs a NEW owner-instructed authorization")
            if row.get("grant_id") == gid:
                raise ValueError(f"authorization_already_used: the grant (run label {a.get('run_label')!r}, package, device, build and cases) was already spent (run {row.get('run_id')}) under another file; an amended, re-dated or re-worded copy is the same grant: a repeat, replacement or retry needs a NEW owner-instructed authorization with its own run label")
    rec = {"authorization_sha256": h, "grant_id": gid, "run_label": a.get("run_label"), "run_id": run_id, "owner_instruction": a["owner_instruction"][:400], "at": now or time.strftime("%Y-%m-%dT%H:%M:%S%z")}
    with open(ledger_path, "a") as fh:
        fh.write(json.dumps(rec, sort_keys=True) + "\n")
    os.chmod(ledger_path, 0o600)
    return rec


def authorize(spec, auth, selected_serial, identity, environ, now=None, policy=None):
    """-> list of reasons the spec may NOT run under this authorization (empty: authorized). Nothing here reads a secret: only the presence of a named variable is checked.
    An authorization grants PERMISSION; it never proves an application state."""
    why = []
    if not str(auth.get("authorized_by") or "").strip():
        why.append("the authorization names no authorizer")
    exp = auth.get("expires_at_epoch")
    if exp is not None and (now if now is not None else time.time()) > float(exp):
        why.append("the authorization has expired")
    ent = [c for c in auth.get("cases") or [] if c.get("case_id") == spec["plan"]["case_id"]]
    if not ent:
        why.append("the authorization does not name this case")
    elif not any(c.get("spec_sha256") == spec["spec_sha256"] for c in ent):
        why.append("the authorization is bound to a different spec revision (stale): it does not cover this spec hash")
    if (auth.get("package") or "") != spec["scope"]["package"]:
        why.append("the authorization is for a different package")
    if (auth.get("device") or {}).get("serial") != selected_serial:
        why.append("the authorization is for a different device serial")
    b = auth.get("build") or {}
    if not (b.get("apk_sha256") or (b.get("version_name") and b.get("version_code") is not None)):
        why.append("the authorization names no build (apk hash, or version name and code)")
    eff = auth.get("permitted_effects") or {}
    need = spec["authorization_needs"]
    if need.get("persistent_change") and not eff.get("persistent_state_change"):
        why.append("the case may change persistent state and the authorization does not permit persistent state changes")
    if need.get("cleanup") and not eff.get("cleanup"):
        why.append("the case has cleanup steps and the authorization does not permit cleanup")
    if need.get("permission_operations") and not eff.get("permission_operations"):
        why.append("the case changes permissions and the authorization does not permit permission operations")
    if need.get("network_changes") and not eff.get("network_changes"):
        why.append("the case changes connectivity and the authorization does not permit network changes")
    g = need.get("gestures") or {}
    if g.get("swipe") and not eff.get("swipe_gestures"):
        why.append("the case swipes (a swipe may dismiss, delete or refresh) and the authorization does not permit swipe gestures")
    if g.get("long_press") and not eff.get("long_press_gestures"):
        why.append("the case long-presses and the authorization does not permit long-press gestures")
    toks = set(auth.get("operation_tokens") or [])
    for tk in need.get("operation_tokens") or []:
        if tk not in toks:
            why.append(f"the guarded operation token {tk!r} is not in the authorization's operation_tokens (a test-run authorization never replaces an operation's own token)")
    for pat in need.get("operation_token_patterns") or []:
        want = pat.replace("<serial>", str(selected_serial))
        if want not in toks:
            why.append(f"the guarded operation token {want!r} is not in the authorization's operation_tokens")
    binds = auth.get("data_bindings") or {}
    for ref in need.get("data_references") or []:
        spec_ref = binds.get(ref)
        if not (isinstance(spec_ref, str) and spec_ref.startswith("env:") and spec_ref[4:] in environ):
            why.append(f"data reference {ref!r} has no usable environment binding (name only is checked; the value is never read here)")
    if spec.get("execution_blockers") and spec["plan"]["case_id"] not in (auth.get("acknowledged_dependencies") or []):
        why.append("the plan records execution blockers or dependencies that the authorization does not acknowledge")
    why += RC.validate_recovery_authorization(auth, policy or RC.DEFAULT_POLICY)          # a malformed or over-broad recovery block refuses the case (no re-entry step beyond back, activate_app, launch)
    return why


def identity_problems(auth, identity):
    why = []
    if identity.get("serial") != (auth.get("device") or {}).get("serial"):
        why.append(f"the selected device {identity.get('serial')!r} is not the authorized one")
    if identity.get("package") != auth.get("package") or not identity.get("installed"):
        why.append("the authorized package is not installed on the device")
    b = auth.get("build") or {}
    if b.get("apk_sha256") and identity.get("apk_sha256") != b["apk_sha256"]:
        why.append("the installed build's apk hash differs from the authorized build")
    elif not b.get("apk_sha256") and (b.get("version_name") != identity.get("version_name") or b.get("version_code") != identity.get("version_code")):
        why.append("the installed version differs from the authorized build")
    return why


# ---- observation helpers ------------------------------------------------------------------------------------------------------------
def visible_texts(snap):
    out = set()
    for e in snap["elements"]:
        if "editable" in e["flags"]:
            continue
        t = (e["text"] or e["desc"] or "").strip()
        if t:
            out.add(t)
    return out


def observation_from_capture(doc):
    """A comparable observation from a RECORDED capture file (used by offline evaluator controls). Editable text is never read."""
    texts = {(e.get("text") or e.get("desc") or "").strip() for e in doc.get("elements") or [] if not (e.get("editable") or "editable" in (e.get("flags") or []))}
    return {"texts": {t for t in texts if t}, "family": None}


def evaluate(assertions, obs, delay_s, max_delay_s):
    """-> list of assertion records. obs = {"texts": set, "family": str|None}. The observed value kept is limited to the expected texts' presence and the family identifier."""
    out = []
    for a in assertions:
        r = {"id": a["id"], "kind": a["kind"], "source": a["source"], "authority": a["authority"], "scope": a["scope"], "expected": a["expected"], "limits": a["limits"], "after_capture_delay_s": delay_s}
        if a["kind"] in ("texts_present", "texts_absent") and a["expected"].get("match", "exact") != "exact":
            r["observed"] = None; r["result"] = "not_evaluable"; r["why"] = f"unsupported match mode {a['expected'].get('match')!r}: only exact whole-string matching is implemented"
        elif a["kind"] == "texts_present":
            found = [t for t in a["expected"]["texts"] if t in obs["texts"]]
            r["observed"] = {"expected_texts_found": found, "expected_texts_missing": [t for t in a["expected"]["texts"] if t not in found]}
            r["result"] = "held" if len(found) == len(a["expected"]["texts"]) else "not_held"
        elif a["kind"] == "texts_absent":
            seen = [t for t in a["expected"]["texts"] if t in obs["texts"]]
            r["observed"] = {"expected_absent_texts_seen": seen}
            r["result"] = "held" if not seen else "not_held"
        elif a["kind"] == "family_equals":
            if obs.get("family") is None:
                r["observed"] = {"family": None}; r["result"] = "not_evaluable"; r["why"] = "the observation carries no screen family"
            else:
                r["observed"] = {"family": obs["family"]}
                r["result"] = "held" if obs["family"] == a["expected"]["family"] or (len(a["expected"]["family"]) in (8, 16) and obs["family"].startswith(a["expected"]["family"])) else "not_held"
        else:
            r["observed"] = None; r["result"] = "not_evaluable"; r["why"] = f"unsupported assertion kind {a['kind']!r}"
        if delay_s is not None and delay_s > max_delay_s and r["result"] != "not_evaluable":
            r["result"] = "not_evaluable"; r["why"] = f"the observation was taken {delay_s} s after the action (limit {max_delay_s} s): it is a later state, not the immediate result"
        r["note"] = "the observation is the state at capture time, not necessarily the immediate result of the action; family equality is structural, not a value-by-value comparison"
        out.append(r)
    return out



def bounds_shift(before, after, min_px=8):
    """Elements that moved between two observations, matched by (class, whole text or description) and only where that pair is unique in BOTH. A horizontal carousel changes positions without changing the visible text set, so text equality alone would read it as 'no response'."""
    def idx(snap):
        d = {}
        for e in snap.get("elements") or []:
            k = (e.get("class"), (e.get("text") or e.get("desc") or "").strip())
            if k[1] and not e.get("flags") or k[1] and "editable" not in (e.get("flags") or []):
                d.setdefault(k, []).append(e.get("bounds"))
        return {k: v[0] for k, v in d.items() if len(v) == 1 and v[0] and len(v[0]) == 4}
    b, a = idx(before), idx(after)
    moved = [(abs(a[k][0] - b[k][0]), abs(a[k][1] - b[k][1])) for k in b if k in a and (abs(a[k][0] - b[k][0]) >= min_px or abs(a[k][1] - b[k][1]) >= min_px)]
    return {"compared": len([k for k in b if k in a]), "moved": len(moved), "max_dx": max((x for x, _ in moved), default=0), "max_dy": max((y for _, y in moved), default=0), "min_px": min_px}


def permission_differences(before, after):
    """Grant state, flags and app-op mode compared separately. Nothing is assumed restorable or permanently changed: each dimension is measured, equal, different, or not measured."""
    def dim(b, a):
        if b is None or a is None:
            return {"before": b, "after": a, "result": "not_measured"}
        return {"before": b, "after": a, "result": "equal" if b == a else "different"}
    if before is None or after is None:
        return {"grant_state": dim(None, None), "flags": {"result": "not_measured"}, "appop_mode": dim(None, None), "decision": dim(None, None)}
    fb, fa = before.get("flags"), after.get("flags")
    fl = {"result": "not_measured"} if fb is None or fa is None else {"result": "equal" if fb == fa else "different", "added": sorted(set(fa) - set(fb)), "removed": sorted(set(fb) - set(fa))}
    return {"grant_state": dim(before.get("grant_state"), after.get("grant_state")), "flags": fl, "appop_mode": dim(before.get("appop_mode"), after.get("appop_mode")), "decision": dim(before.get("decision"), after.get("decision")),
            "meaning": "flags and the app-op mode are recorded by the platform when a decision is made; this tool sets the grant state only and cannot clear flags, so a difference is reported as observed, never assumed away"}


PERM_DIMENSIONS = ("grant_state", "flags", "appop_mode", "decision")


def _dim_values(b, a, key):
    vb, va = (b or {}).get(key), (a or {}).get(key)
    if vb is None or va is None:
        return "not_measured", vb, va
    return ("equal_to_start" if vb == va else "different_from_start"), vb, va


def _changed_dims(res, perm):
    """Dimensions this run's own permission operations moved (from the recorded before/after of each delivered set or prompt answer), so 'restored' is only said of something the run changed."""
    moved = set()
    recs = [s.get("delegated") or {} for s in res.get("steps") or []] + [(p.get("delegated") or {}) for p in ((res.get("cleanup") or {}).get("performed") or [])]
    for d in recs:
        if (d.get("requested") or {}).get("permission") != perm and not (d.get("permission_before") or d.get("permission_after")):
            continue
        b, a = d.get("permission_before"), d.get("permission_after")
        if b is None or a is None:
            continue
        for k in PERM_DIMENSIONS:
            if b.get(k) is not None and a.get(k) is not None and b.get(k) != a.get(k):
                moved.add(k)
    return moved


def permission_cleanup_report(res):
    """The measured permission restoration, derived ONLY from the recorded case-start and case-end rows (`permission_restoration`) and from what the run's own operations moved. Pure: the live runner and the re-derivation of an old run use this one function.
    Each dimension is `restored` (equal to the start and moved by this run), `unchanged_by_this_run` (equal, never moved), `equal_to_start` (equal; whether it moved is not recorded), `not_restored`, or `not_measured`; several permissions that disagree read `mixed` or `partially_measured`. Nothing here speaks for application data or system state."""
    pr = res.get("permission_restoration") or {}
    dims = {}
    for k in PERM_DIMENSIONS:
        per, items = {}, []
        for perm, v in sorted(pr.items()):
            st, vb, va = _dim_values(v.get("at_case_start"), v.get("at_case_end"), k)
            moved = k in _changed_dims(res, perm)
            eq = "restored" if moved else ("unchanged_by_this_run" if _moved_known(res) else "equal_to_start")
            state = {"equal_to_start": eq, "different_from_start": "not_restored", "not_measured": "not_measured"}[st]
            per[perm] = {"state": state, "at_case_start": vb, "at_case_end": va, "moved_by_this_run": moved}
            items.append(state)
        uniq = set(items)
        agg = "not_measured" if not items else (items[0] if len(uniq) == 1 else ("mixed" if ("not_restored" in uniq and uniq & {"restored", "unchanged_by_this_run", "equal_to_start"}) else "partially_measured"))
        dims[k] = {"state": agg, "per_permission": per}
    bad = [k for k, v in dims.items() if v["state"] in ("not_restored", "mixed")]
    unmeasured = [k for k, v in dims.items() if v["state"] in ("not_measured", "partially_measured")]
    return {"dimensions": dims, "residual_differences": bad, "unmeasured_dimensions": unmeasured,
            "not_established": ["application data and storage", "system state beyond the measured permission dimensions"],
            "meaning": "permission grant state, flags, app-op mode and decision measured at case start and case end; equality of these is not restoration of the application or the system"}


def _moved_known(res):
    return any((s.get("delegated") or {}).get("permission_before") is not None for s in res.get("steps") or []) or any(((p.get("delegated") or {}).get("permission_before") is not None) for p in ((res.get("cleanup") or {}).get("performed") or []))


def apply_permission_cleanup(res):
    """Add the measured per-dimension report to a result and, for a permission-only cleanup that ran, replace the blanket `performed_uncertain` with what was measured. -> the result (mutated)."""
    cl = res.get("cleanup")
    if not cl or not res.get("permission_restoration"):
        return res
    rep = permission_cleanup_report(res)
    cl["permission_dimensions"] = rep
    lv = cl.setdefault("restoration_levels", {})
    names = {"grant_state": "permission_grant_state", "flags": "permission_flags", "appop_mode": "permission_appop", "decision": "permission_decision"}
    for k, v in rep["dimensions"].items():
        lv[names[k]] = v["state"]
    perf = cl.get("performed") or []
    only_perm = bool(perf) and all(p.get("action") == "permission_set" and p.get("status") == "delivered" for p in perf) and cl.get("visible", "not_checked") == "not_checked" and not cl.get("storage")
    if cl.get("outcome") == "performed_uncertain" and only_perm:
        g = rep["dimensions"]["grant_state"]["state"]
        allm = not rep["residual_differences"] and not rep["unmeasured_dimensions"]
        cl["outcome"] = "performed_permission_dimensions_equal_to_start" if allm else "performed_permission_dimensions_partial"
        cl["state_uncertain"] = (g not in ("restored", "unchanged_by_this_run", "equal_to_start")) or bool(rep["unmeasured_dimensions"])
        cl["blocks_dependents"] = bool(cl["state_uncertain"])
        cl["restoration_scope"] = ("permission dimensions measured at case start and case end: " + ", ".join(f"{k} {v['state']}" for k, v in rep["dimensions"].items())
                                   + "; application data, storage and system state are not established; full restoration is not established")
    return res


def execution_provenance(configured_engine, specs, engines_opened, results=None, ui_session_expected=None):
    """What actually ran, apart from what was configured: the configured engine name, the execution mode, the engines actually opened and the guarded operations used. A run with no UI session has no screen evidence and says so."""
    ui = [not s_.get("ui_free") for s_ in specs]
    mode = "operation_only" if ui and not any(ui) else ("ui" if all(ui) else "mixed")
    ops = set()
    for r in results or []:
        for st in r.get("steps") or []:
            if (st.get("delegated") or {}).get("operation"):
                ops.add(st["delegated"]["operation"])
        for p in ((r.get("cleanup") or {}).get("performed") or []):
            if (p.get("delegated") or {}).get("operation"):
                ops.add(p["delegated"]["operation"])
        if r.get("permission_restoration") or (r.get("preconditions") or {}).get("observed"):
            ops.add("permissions")
    return {"schema": "me.execution-provenance/1", "configured_engine": configured_engine, "execution_mode": mode, "engines_opened": list(engines_opened), "ui_session_opened": bool(engines_opened),
            "operations_used": sorted(ops), "screen_evidence": "none: no UI session was opened" if not engines_opened else "captures come from the opened engine session",
            "meaning": "configured_engine is the name given on the command line; engines_opened lists only sessions that were actually opened"}


def summarize_storage(data):
    """A comparable, value-free summary of one storage snapshot: preference key identities (file, keyed digest, type; the name only as the collector exposes it), entry identities, completeness."""
    keys = [[f.get("path"), k.get("mac"), k.get("type"), k.get("name")] for f in data.get("preferences") or [] for k in f.get("keys") or []]
    entries = [[e.get("path"), e.get("type"), e.get("class")] for e in data.get("entries") or []]
    return {"completeness": (data.get("evidence_completeness") or {}).get("state"), "access": (data.get("access") or {}).get("internal_and_device_protected"), "keys": keys, "entries": entries,
            "counts": {k: (data.get("counts") or {}).get(k) for k in ("entries", "databases", "preference_files", "preference_keys")}}


def snapshot_probe(collector, label):
    """-> a storage summary, or an explicit failure record. `collector(label)` returns the snapshot data (live: me_storage.op_snapshot through the session's scope). A failure is never read as an empty state."""
    try:
        data = collector(label)
    except Exception as e:                                                  # link loss, no access, collector refusal
        return {"error": f"{e.__class__.__name__}: {str(e)[:120]}", "completeness": "unavailable", "keys": [], "entries": [], "counts": {}}
    if not isinstance(data, dict) or "preferences" not in data:
        return {"error": "the collector returned no snapshot", "completeness": "unavailable", "keys": [], "entries": [], "counts": {}}
    return summarize_storage(data)


def _key_matches(k, spec):
    return k[0] == spec["file"] and ((spec.get("name") is not None and k[3] == spec["name"]) or (spec.get("mac") is not None and k[1] == spec["mac"])) and (not spec.get("type") or k[2] == spec["type"])


def verify_storage(base, mid, post, vf):
    """Verify the APPROVED cleanup postcondition from three storage summaries (before the case, after the case, after the cleanup). Account, file and system levels stay apart; counts only corroborate."""
    out = {"account": {"state": "not_measured"}, "file": {"state": "not_measured"}, "system": {"state": "not_measured", "why": "no system-level measurement is supported by this runner"}, "predicates": [], "residual": None, "corroboration": None, "unavailable": []}
    for name, s in (("before_the_case", base), ("after_the_case", mid), ("after_cleanup", post)):
        if s is None or s.get("error") or s.get("completeness") != "complete":
            out["unavailable"].append({"snapshot": name, "why": (s or {}).get("error") or (f"evidence {(s or {}).get('completeness')}" if s else "not taken")})
    if base is None or post is None or any(u["snapshot"] in ("before_the_case", "after_cleanup") for u in out["unavailable"]):
        out["account"]["why"] = out["file"]["why"] = "a required snapshot is missing, failed or incomplete: nothing is concluded"
        return out
    ident = lambda k: (k[0], k[1], k[2])
    B, P = {ident(k) for k in base["keys"]}, {ident(k) for k in post["keys"]}
    M = {ident(k) for k in mid["keys"]} if mid is not None and not any(u["snapshot"] == "after_the_case" for u in out["unavailable"]) else None
    for kk in vf.get("keys_absent_after") or []:
        named = [k for k in post["keys"] if k[0] == kk["file"]]
        masked = kk.get("name") is not None and any(str(k[3] or "").startswith("{name:") for k in named)
        present = any(_key_matches(k, kk) for k in post["keys"])
        res = "not_held" if present else ("not_measured_names_masked" if masked and kk.get("mac") is None else "held")
        out["predicates"].append({"predicate": "key_absent_after_cleanup", "file": kk["file"], "key": kk.get("name") or kk.get("mac"), "result": res})
    if vf.get("created_state_removed"):
        if M is None:
            out["predicates"].append({"predicate": "keys_created_by_the_case_are_gone", "result": "not_measured", "why": "the state after the case was not measured"})
        else:
            created = M - B; remaining = created & P
            out["predicates"].append({"predicate": "keys_created_by_the_case_are_gone", "created_identities": len(created), "remaining_identities": len(remaining),
                                      "result": "not_applicable_no_keys_created_observed" if not created else ("held" if not remaining else "not_held")})
    if vf.get("baseline_state_preserved"):
        lost = B - P
        out["predicates"].append({"predicate": "baseline_keys_preserved_with_their_types", "lost_identities": len(lost), "result": "held" if not lost else "not_held"})
    rs = [p["result"] for p in out["predicates"]]
    out["account"]["state"] = ("not_measured" if not rs else "predicates_not_held" if "not_held" in rs else "partially_measured" if any(r != "held" for r in rs) else "predicates_held")
    if not rs:
        out["account"]["why"] = "no account or state predicate was approved: counts alone are not accepted"
    Eb, Ep = {tuple(e) for e in base["entries"]}, {tuple(e) for e in post["entries"]}
    added, removed = sorted(Ep - Eb), sorted(Eb - Ep)
    out["residual"] = {"entries_added": [list(e) for e in added[:25]], "entries_removed": [list(e) for e in removed[:25]], "added_count": len(added), "removed_count": len(removed)}
    declared = {tuple(x) if isinstance(x, list) else x for x in vf.get("declared_residue") or []}
    out["residual"]["declared_residue_matches"] = (all(e[0] in declared or tuple(e) in declared for e in added + removed) if (added or removed) and declared else None)
    out["file"]["state"] = "no_residual_differences_measured" if not (added or removed) else "residual_differences_measured"
    out["corroboration"] = {"counts_equal": {k: (base["counts"].get(k) == post["counts"].get(k)) for k in ("entries", "preference_files", "preference_keys", "databases")},
                            "meaning": "counts only corroborate; they cannot establish that account or file state is equivalent"}
    return out


def chain_report(specs):
    """Adjacent specs in RUN ORDER: the expected final family of one (family_equals assertion) against the next one's required start family. verified | contradicted | unknown."""
    out = []
    for a, b in zip(specs, specs[1:]):
        end = next((x["expected"]["family"] for x in a["assertions"] if x["kind"] == "family_equals"), None)
        start = next((p["family"] for p in b["preconditions"] if p["type"] == "screen_family"), None)
        st = "unknown" if not (end and start) else ("verified" if (end.startswith(start) or start.startswith(end)) else "contradicted")
        out.append({"from": a["id"], "to": b["id"], "end_family_expected": end, "start_family_required": start, "status": st})
    return out


def order_specs(specs, auth):
    """Run order = the order of the authorization's cases list (explicit). Specs the authorization does not list are not run."""
    pos = {}
    for i, c in enumerate(auth.get("cases") or []):
        pos.setdefault((c.get("case_id"), c.get("spec_sha256")), i)
    listed = [s for s in specs if (s["plan"]["case_id"], s["spec_sha256"]) in pos]
    return sorted(listed, key=lambda s: pos[(s["plan"]["case_id"], s["spec_sha256"])])


# ---- the runner -----------------------------------------------------------------------------------------------------------------------
GESTURES = ("scroll", "swipe", "long_press")
GUARDED = ("permission_inspect", "permission_set", "permission_prompt", "network_scenario")


class _AfterObservationFailed(Exception):
    def __init__(self, rec, err):
        super().__init__(str(err)); self.rec, self.err = rec, err


def store_guarded_artifact(run, counter, artifact):
    """The ONE writer of a guarded operation's artifact inside a QA run: a numbered audit name (several calls of the same operation, e.g. two permission-set, keep every record). Returns (path relative to the run, data).
    The reader of the prompt inspection is given exactly this returned path (`me_permissions.inspection_record_path`); there is no second copy and no alternative file name."""
    counter[0] += 1
    path = artifact["path"]; art = f"{os.path.dirname(path)}/{counter[0]:02d}-{os.path.basename(path)}"
    run.write_json(art, artifact["data"])
    return art, artifact["data"]


def make_guarded(execute, make_ops, run):
    """The guarded-operation callable the runner uses: runs ONE existing lifecycle operation, stores its artifact with `store_guarded_artifact` and returns the normalised record
    {outcome, error, checks_failed, summary, artifact (relative path), data}. `execute` is lifecycle.execute and `make_ops` builds its Ops bound to this run's sink."""
    counter = [0]

    def guarded(op, gargs):
        o3 = make_ops(); o3.sink = run
        rec_ = execute(op, o3, dict(gargs))
        res_ = rec_.get("result") if isinstance(rec_.get("result"), dict) else {}
        data, art = None, None
        if res_.get("artifact"):
            art, data = store_guarded_artifact(run, counter, res_.pop("artifact"))
        return {"outcome": rec_["outcome"], "error": rec_.get("error"), "checks_failed": [c["check"] for c in rec_.get("checks", []) if not c["ok"]], "summary": res_.get("summary"), "artifact": art, "data": data}
    return guarded


def file_ack_provider(run, timeout_s=300, poll_s=2.0, sleep=time.sleep, clock=time.time, agent_ack_allowed=False):
    """Acknowledgement of a permission-prompt image: the runner writes exec/pending-ack-N.json (where the image is) and waits for exec/ack-N.json {"seen": CODE} written by whoever READ the image. No file in time = no answer."""
    n = [0]

    def provide(info):
        n[0] += 1
        run.write_json(f"exec/pending-ack-{n[0]}.json", {"inspection": info, "needs": "open the view image of this inspection and write exec/ack-%d.json as {\"seen\": \"<code in the banner>\"}" % n[0]})
        t0 = clock()
        while clock() - t0 < timeout_s:
            p = run.p(f"exec/ack-{n[0]}.json")
            if os.path.exists(p) and os.path.getmtime(p) < os.path.getmtime(run.p(f"exec/pending-ack-{n[0]}.json")) - 0.001:
                return None                                                # an acknowledgement older than this request cannot be for this image: never reused
            if os.path.exists(p):
                try:
                    ack = json.load(open(p))
                except (OSError, ValueError):
                    return None
                if ack.get("acknowledged_by") == "agent":                  # the agent's own acknowledgement after genuinely viewing the image: only where the test policy allows it, and only for THIS inspection's image
                    if not agent_ack_allowed or not ack.get("viewed_image") or ack.get("viewed_image") != (info or {}).get("view"):
                        return None
                return str(ack.get("seen") or "").strip() or None
            sleep(poll_s)
        return None
    return provide


class ExecRunner:
    def __init__(self, engine, run, package, specs, auth, identity, environ, rules=None, settle_s=1.0, storage_probe=None, clock=time.time, sleep=time.sleep, guarded_exec=None, ack_provider=None, policy=None, ownership_check=None, fault=None, prior_unresolved=None):
        import me_agent, me_capture
        self.engine, self.run, self.package, self.specs, self.auth, self.identity, self.environ = engine, run, package, specs, auth, identity, environ
        self.rules = rules or G.DEFAULT_RULES
        self.storage_probe, self.clock, self.guarded_exec, self.ack_provider = storage_probe, clock, guarded_exec, ack_provider
        self.recorder = me_capture.Recorder(run, engine, package, "simulated" if getattr(engine, "name", "") == "simulated" or engine.__class__.__name__ == "GraphSimEngine" else "device")
        self.m = me_agent.AgentMechanics(engine, run, package, None, False, None, settle_s, log=lambda *_: None, recorder=self.recorder, scroll=False, sleep=sleep)
        self.results, self.n_actions, self.uncertain, self.used_secrets, self.interrupted = [], 0, None, set(), False
        self._perm_start = {}; self._perm_changed = set()
        self.retry_events = []; self._known_package = None
        self.sensitive_inputs, self.chain = False, []
        self.policy, self._sleep, self.ownership_check = policy or RC.DEFAULT_POLICY, sleep, ownership_check
        self.ledger, self.budgets = RC.DeliveryLedger(run.path, self.policy, clock), RC.Budgets(run.path, clock)       # durable: a new process on the same run directory reads the same files
        self.decisions, self.timing = RC.DecisionLog(run.path, clock), RC.TimingLog(run.path, self.policy, clock)
        self._ord, self._case_id, self._reverified, self._extra_attempts = collections.Counter(), None, False, 0
        self._seen_keys, self._next_spec = {}, None
        self.fault, self.prior_unresolved = fault, list(prior_unresolved or [])           # fault: a VALIDATED me.fault-authorization/1 (None in every ordinary run); prior_unresolved: scan of earlier runs
        self.ledger.scrub = self._safe                                                  # ledger reasons never carry a resolved private value
        for d in ("actions", "exec"):
            os.makedirs(run.p(d), exist_ok=True)

    def _safe(self, text):
        """Withhold every resolved private value from any text that may reach a result, note or message."""
        text = str(text)
        for v in self.used_secrets:
            if v:
                text = text.replace(v, "<withheld>")
        return text

    # -- binding --
    def _note_rows(self, rows, obs, family):
        seen = self._seen_keys.setdefault(family, {})
        for r in rows:
            seen.setdefault(r["key"], obs.get("capture") or "observed")

    def _bind(self, step, rows, family=None):
        c, act = step["control"], step["action"]
        if act == "back":
            return None, {"status": "bound", "basis": "system_back"}
        basis = step["binding"]["basis"]
        lab = lambda r: (r.get("text") or r.get("desc") or r.get("label") or "").strip()
        if basis == "recorded_key":
            same = [r for r in rows if r["key"] == c["element_key"]]
            if len(same) > 1:
                return None, {"status": "ambiguous", "basis": basis, "reason": f"{len(same)} controls carry the recorded key", "cause_hint": "unclassified"}
            if not same:
                alt = [r for r in rows if c.get("label") and lab(r) == c["label"] and (not c.get("class") or r["class"] == c["class"])]
                st_, det = SEL.stale_status(c, rows, self._seen_keys.get(family, {}) if family else {})
                b = {"status": st_, "basis": basis, "reason": "no control carries the recorded key" + (" (it was observed earlier in this run on this screen family: stale)" if st_ == "stale" else ""), "same_label_candidates": len(alt),
                     "note": "a control with the same label is NOT accepted in place of the recorded one (a different control, for example a tab, may share a label)", "cause_hint": "unclassified"}
                if st_ == "stale":
                    b["stale"] = det
                return None, b
            row = same[0]
        else:
            if act == "input":
                cand = [r for r in rows if r["editable"] and c.get("field") in (r.get("desc"), (r.get("resource_id") or "").split("/")[-1]) and (not c.get("class") or r["class"] == c["class"])]
            else:
                cand = [r for r in rows if not r["editable"] and lab(r) == c.get("label") and (not c.get("class") or r["class"] == c["class"])]
            if len(cand) != 1:
                return None, {"status": "ambiguous" if cand else "not_found", "basis": basis, "reason": f"{len(cand)} controls match the observed identity", "cause_hint": "unclassified"}
            row = cand[0]
        want_edit = act == "input"
        checks = {"class": (not c.get("class")) or row["class"] == c["class"], "action_kind": row["editable"] == want_edit, "enabled": bool(row.get("enabled", True))}
        if act != "input" and c.get("label"):
            checks["label"] = lab(row) == c["label"]
        if act == "input" and c.get("field"):
            checks["field"] = c["field"] in (row.get("desc"), (row.get("resource_id") or "").split("/")[-1])
        if not all(checks.values()):
            return None, {"status": "disagrees", "basis": basis, "checks": checks, "reason": "the control found does not agree with the intended action", "cause_hint": "test_defect"}
        if step.get("fields_before") and basis == "observed_identity":
            have = {r.get("desc") for r in rows if r["editable"]} | {(r.get("resource_id") or "").split("/")[-1] for r in rows if r["editable"]}
            missing = [f for f in step["fields_before"] if f not in have]
            if missing:
                return None, {"status": "disagrees", "basis": basis, "reason": "the submit control is not on the screen that holds the declared fields", "missing_fields": missing, "cause_hint": "unclassified"}
        return row, {"status": "bound", "basis": basis, "checks": checks, "candidates_considered": len(rows)}

    def _bind_surface(self, step, rows, snap):
        """A gesture surface: a container (scroll) or an element or container (swipe, long-press) with exactly one match; its CURRENT bounds must be positive. Geometry never comes from fixed device coordinates.
        `rows` are the INTERACTIVE elements; a swipe or long-press surface (a card, a carousel) is often not interactive, so the whole snapshot's non-editable elements are candidates too, and `contains_text` is counted over the whole snapshot."""
        c, act = step["control"], step["action"]
        crefs = self.m._cref(snap)
        def _enrich(x):                                              # a container entry carries no description: take it from the single element of the same class and bounds
            same = [e for e in snap.get("elements") or [] if e["class"] == x["class"] and list(e["bounds"]) == list(x["bounds"])]
            return {"desc": (same[0].get("desc") or "") if len(same) == 1 else "", "text": (same[0].get("text") or "") if len(same) == 1 else ""}
        conts = [dict(x, cref=crefs[i], key=crefs[i], **{k: v for k, v in _enrich(x).items() if k not in x}) for i, x in enumerate(snap["containers"])]
        tail = lambda r: (r or "").split("/")[-1]
        lab = lambda r: (r.get("text") or r.get("desc") or r.get("label") or "").strip()
        allel = [{"class": e["class"], "text": e.get("text") or "", "desc": e.get("desc") or "", "label": e.get("label") or "", "resource_id": e.get("resource_id") or "", "bounds": e["bounds"], "editable": "editable" in (e.get("flags") or []), "enabled": True, "key": None, "flags": e.get("flags") or []} for e in snap.get("elements") or []]
        inside = lambda r, x: x["bounds"][0] <= r["bounds"][0] and x["bounds"][1] <= r["bounds"][1] and x["bounds"][2] >= r["bounds"][2] and x["bounds"][3] >= r["bounds"][3]
        ok = lambda x: ((not c.get("class") or x["class"] == c["class"]) and (not c.get("label") or lab(x) == c["label"]) and (not c.get("resource_id") or tail(x.get("resource_id")) == tail(c["resource_id"]))
                        and (not c.get("element_key") or x.get("key") == c["element_key"])
                        and (not c.get("contains_text") or sum(1 for r in allel if not r["editable"] and lab(r) == c["contains_text"] and inside(r, x)) == 1))
        have = {(r["class"], tuple(r["bounds"])) for r in rows}
        extra = [x for x in allel if not x["editable"] and (x["class"], tuple(x["bounds"])) not in have]
        if act == "scroll":
            pool = conts
        else:
            base = [r for r in rows if not r["editable"]] + ([] if act == "long_press" and not c.get("contains_text") else extra)
            # a scrollable element is both an interactive row and a container entry with the same class and bounds: ONE surface (found live: "2 surfaces match" for the list). Two entries are the same surface only
            # when no attribute CONFLICTS (a non-empty description, text, resource id or label that differs): a conflict is never merged away, both stay candidates and the match is ambiguous.
            def same(a, b):
                return a["class"] == b["class"] and list(a["bounds"]) == list(b["bounds"]) and not any(a.get(k) and b.get(k) and a[k] != b[k] for k in ("desc", "text", "resource_id", "label"))
            pool, merged = list(base), 0
            if act != "long_press":
                for x in conts:
                    if any(same(x, b) for b in base):
                        merged += 1
                    else:
                        pool.append(x)
        cand = [x for x in pool if ok(x)]
        if len(cand) != 1:
            alt = [x for x in pool if c.get("label") and lab(x) == c["label"]]
            return None, {"status": "ambiguous" if cand else "not_found", "basis": step["binding"]["basis"], "reason": f"{len(cand)} surfaces match the intended identity", "same_label_candidates": len(alt),
                          "note": "a surface with the same label but another recorded key is NOT accepted in place of the recorded one", "cause_hint": "unclassified"}
        t = cand[0]; l, tp, r, b = t["bounds"]
        if r <= l or b <= tp:
            return None, {"status": "disagrees", "basis": step["binding"]["basis"], "reason": "the surface's current bounds are empty", "cause_hint": "unclassified"}
        return t, {"status": "bound", "basis": step["binding"]["basis"], "current_bounds": [l, tp, r, b], "candidates_considered": len(pool), **({"duplicate_representations_merged": merged} if act in ("swipe",) else {})}

    # -- bounded recovery of READ-ONLY requests ------------------------------------------------------------------------------------
    RETRY_WHITELIST = ("engine_observe", "guarded_permissions_inventory")        # explicitly read-only requests; nothing else is ever retried (no action, answer, grant, revoke, launch, stop or network change)
    RETRY_PER_REQUEST, RETRY_PER_RUN = 1, 2
    LINK_ERRORS = ("unreachable", "connection refused", "connection reset", "reset by peer", "timed out", "broken pipe", "remote end closed")

    def _retry_eligible(self, op, err):
        """Retrying a read-only OBSERVATION is not resending an action. Eligible: an operation the policy lists, a transport-like error, and budget left (this run's list AND the persistent counter)."""
        evs = getattr(self, "retry_events", None)
        if evs is None:
            evs = self.retry_events = []
        o = self.policy["observation_retry"]
        return op in o["operations"] and len(evs) < o["per_run"] and self.budgets.used("observation_run") < o["per_run"] and RC._has(err, self.policy["transport_error_markers"])

    def _consume_retry(self, op):
        """The budget is consumed when the retry STARTS (a failed reconnect also counts); persistent, so a reconnect, a new process or a resumed run cannot reset it."""
        o = self.policy["observation_retry"]
        rid = f"{op}#{time.time_ns()}"
        return self.budgets.try_consume("observation_request", rid, o["per_request"], op) and self.budgets.try_consume("observation_run", "", o["per_run"], op)

    def _retry_event(self, op, err, **kw):
        ev = dict({"operation": op, "error_class": err.__class__.__name__, "n": len(self.retry_events) + 1}, **kw)
        self.retry_events.append(ev); return ev

    def _verify_after_reconnect(self):
        """Same device, same run ownership, same relevant state: otherwise the request is NOT retried. Returns a dict of what was verified."""
        want = (self.identity or {}).get("serial"); have = getattr(self.engine, "serial", None)
        if have is not None and want is not None and have != want:
            raise EngineError(f"reconnect_device_mismatch: the engine is bound to {have!r}, the run to {want!r}")
        ro = self.engine.observe()                                                     # one fresh read-only observation
        pkg_now = (ro or {}).get("package")
        known = getattr(self, "_known_package", None)
        if known and pkg_now and pkg_now != known and not str(pkg_now).startswith("com.android.permissioncontroller"):
            raise EngineError(f"reconnect_state_mismatch: the foreground package is {pkg_now!r}, the run last saw {known!r}")
        return {"device": have or want, "run": getattr(self.run, "run_id", None) or "same process and run directory", "package_before": known, "package_after": pkg_now}

    def _look(self, note, capture=True):
        t0 = self.clock()
        try:
            res = self._look_inner(note, capture)
        except EngineError as e:
            self.timing.record("engine_observe", False, self.clock() - t0, e.__class__.__name__)
            raise
        self.timing.record("engine_observe", True, self.clock() - t0)
        return res

    def _look_inner(self, note, capture=True):
        try:
            res = self.m._look(capture=capture, note=note)
        except EngineError as e:
            if getattr(self, "_late_deadline", False) or not self._retry_eligible("engine_observe", e) or not hasattr(self.engine, "reconnect_session"):
                raise
            if not self._consume_retry("engine_observe"):
                raise
            try:
                ok = self.engine.reconnect_session()
            except Exception as e2:
                self._retry_event("engine_observe", e, result="reconnect_failed", detail=e2.__class__.__name__); raise e
            if not ok:
                raise e
            try:
                ver = self._verify_after_reconnect()
            except EngineError as ev:
                self._retry_event("engine_observe", e, result="verification_failed", detail=str(ev)[:160]); raise ev
            self._retry_event("engine_observe", e, result="retried_once", verified=ver)
            res = self.m._look(capture=capture, note=note + " (the one retry of this read-only observation, after reconnection and verification)")     # a second failure propagates: nothing more is retried
        try:
            self._known_package = (res[1]["fingerprints"].get("parts") or {}).get("package") or self._known_package
        except Exception:
            pass
        return res

    def _next_key(self, step):
        cid = self._case_id or "-"
        tag = f"{step.get('phase', 'plan')[:1]}{step['n']}"
        self._ord[(cid, tag)] += 1
        return f"{cid}|{tag}|{self._ord[(cid, tag)]}"

    def _gesture(self, step, target, value):
        m = self.m
        self.n_actions += 1
        aid = f"A{self.n_actions:04d}"
        act, prm = step["action"], step.get("params") or {}
        rec = {"id": aid, "type": "tap" if act == "tap" else act, "element": {"key": (target or {}).get("key"), "class": (target or {}).get("class"), "label": None if act == "input" else step["control"].get("label")},
               "from": None, "to": None, "spec_step": step["n"]}
        if act in GESTURES:
            rec["params"] = {k: v for k, v in prm.items() if k != "until"}
            rec["geometry"] = {"bounds": (target or {}).get("bounds")}
        m._fresh_pre = {"t_epoch": round(self.clock(), 3), "fingerprints": {k: self._last_snap["fingerprints"].get(k) for k in ("l1", "l2", "l3")}, "fingerprint_scheme": self._last_snap["fingerprints"].get("scheme"), "family_equals_digest": True}
        rec["t_start"] = round(self.clock(), 3)
        ret = None
        key = self._next_key(step)
        rec["ledger_key"] = key

        def call():
            nonlocal ret
            if act == "tap":
                self.engine.tap(target)
            elif act == "back":
                self.engine.back()
            elif act == "input":
                self.engine.input_text(target, value, account=str(step.get("data_ref") or "").startswith("account:"))      # an account reference is an account value (printable ASCII), exactly as in the agent-led account path
            elif act == "long_press":
                ret = self.engine.long_press(target, prm["duration_ms"])
            elif act == "swipe":
                ret = self.engine.swipe(target, prm["direction"], prm["percent"])
            elif act == "scroll":
                if prm.get("area_fallback") and not prm.get("variant"):
                    ret = self.engine.scroll(target, prm["direction"], prm["percent"], area_fallback=True)
                elif prm.get("variant"):
                    try:
                        ret = self.engine.scroll(target, prm["direction"], prm["percent"], variant=prm["variant"])
                    except TypeError:
                        raise EngineError(f"capability_unavailable: this engine has no scroll variant {prm['variant']!r}")
                else:
                    ret = self.engine.scroll(target, prm["direction"], prm["percent"])
        inner = call
        def call():
            self._fault_pause(step, "after_intent")                      # test-only pause point (off unless the run authorization names it): the intent is on disk, the engine call has not started
            return inner()
        try:
            self._fault_pause(step, "before_intent")
            self.ledger.dispatch(key, act, call, reverified=self._reverified, extra_attempts=self._extra_attempts)      # intent is written BEFORE the engine call; an interruption leaves an unknown delivery
            rec["t_end"] = round(self.clock(), 3)
            self.timing.record(f"dispatch:{act}", True, rec["t_end"] - rec["t_start"])
            return rec, None, ret
        except EngineError as e:
            rec["t_end"] = round(self.clock(), 3)
            self.timing.record(f"dispatch:{act}", False, rec["t_end"] - rec["t_start"], e.__class__.__name__)
            rec["ledger_status"] = self.ledger.status(key)
            if isinstance(e, RC.ReplayRefused):
                rec["refused_before_delivery"] = rec["replay_refused"] = True      # the send point refused: nothing reached the device
            elif getattr(e, "fault_timeout", False):
                rec["refused_before_delivery"] = rec["not_dispatched_proven"] = True        # the pause ended before the engine call
            elif str(e).startswith("refusing to type"):
                rec["refused_before_delivery"] = True                   # the typing boundary refused the value BEFORE any input reached the device
            elif rec["ledger_status"] == "not_dispatched_proven":
                rec["refused_before_delivery"] = rec["not_dispatched_proven"] = True
            return rec, e, ret

    def _fault_pause(self, step, point):
        """Phase 16 test-only pause point. Active ONLY with a validated fault authorization (separate file, fixture-bound, single activation, bounded wait). It sends nothing and changes
        nothing: it records recovery/paused.jsonl (runner pid, case, step, stage), then waits until recovery/continue exists or the bounded wait ends.
        - timeout: the action is NOT sent (NotDispatched raised before the engine call: provably not dispatched) and the case ends blocked;
        - interruption (cancel, SIGINT, SIGTERM): recorded, the exception propagates; after the intent that is an unknown delivery, before it nothing happened;
        - the pause fires once per run (persistent budget), whatever happens."""
        fa = self.fault
        if not fa or fa["case_id"] != self._case_id or fa["step"] != step["n"] or fa["stage"] != point:
            return
        if not self.budgets.try_consume("fault_activation", fa["fault_id"], 1, point):
            return
        base = os.path.join(self.run.path, "recovery"); os.makedirs(base, mode=0o700, exist_ok=True)
        pj, wait_file = os.path.join(base, "paused.jsonl"), os.path.join(base, "continue")
        RC.durable_append(pj, {"event": "paused", "fault_id": fa["fault_id"], "pid": os.getpid(), "case_id": self._case_id, "step": step["n"], "stage": point, "max_wait_s": fa["max_wait_s"], "t": round(self.clock(), 3)})
        self.decisions.record("fault_window", {"class": "authorized_test_fault"}, ["continue", "wait"], "wait", f"fault authorization {fa['fault_id']}", f"paused at {point} of step {step['n']}", case_id=self._case_id)
        t0 = time.time()
        try:
            while not os.path.exists(wait_file):
                if time.time() - t0 >= fa["max_wait_s"]:
                    RC.durable_append(pj, {"event": "timed_out", "waited_s": round(time.time() - t0, 2), "t": round(self.clock(), 3)})
                    e = NotDispatched(f"the fault window timed out after {fa['max_wait_s']} s before the engine call: the action was not sent")
                    e.fault_timeout = True
                    raise e
                time.sleep(0.2)
        except NotDispatched:
            raise
        except BaseException as e:
            RC.durable_append(pj, {"event": "interrupted", "error": e.__class__.__name__, "waited_s": round(time.time() - t0, 2), "t": round(self.clock(), 3)})
            raise
        RC.durable_append(pj, {"event": "resumed", "waited_s": round(time.time() - t0, 2), "t": round(self.clock(), 3)})

    def _gesture_and_observe(self, step, target, value, obs):
        """One delivered gesture with its before capture (the screen just observed) and an after capture; raises _AfterObservationFailed when delivery happened but the screen cannot be observed."""
        rec, err, ret = self._gesture(step, target, value)
        if err is not None:
            rec["delivery"] = "not_attempted" if rec.get("refused_before_delivery") else "unknown_delivery"; self.run.append_jsonl("actions/actions.jsonl", rec)
            return rec, err, ret, None, None
        try:
            nobs, nsnap = self._look(f"after step {step['n']}")
        except EngineError as e:
            rec["delivery"] = "delivered"; self.run.append_jsonl("actions/actions.jsonl", rec)
            raise _AfterObservationFailed(rec, e)
        self._last_snap = nsnap; self._state_known = True
        self.m._link_captures(rec, {"captures": [obs.get("capture")]}, nobs.get("capture"))
        rec["delivery"] = "delivered"; self.run.append_jsonl("actions/actions.jsonl", rec)
        return rec, None, ret, nobs, nsnap

    def _acked(self, spec):
        """Declared preconditions that the authorization ATTESTS were verified by other means: an owner attestation with its evidence text. It grants nothing and proves nothing about the application state."""
        out = {}
        for x in self.auth.get("attested_preconditions") or []:
            if x.get("case_id") == spec["plan"]["case_id"] and str(x.get("evidence") or "").strip():
                for i in x.get("precondition_ids") or []:
                    out[i] = {"evidence": str(x["evidence"])[:200], "attested_by": str(x.get("attested_by") or self.auth.get("authorized_by") or "")[:80]}
        return out

    def _result(self, spec):
        att = self._acked(spec); classes = {}
        for p in spec["preconditions"]:
            if p["machine"]:
                continue
            classes[p["id"]] = "owner_attested" if p["id"] in att else ("inferred" if p.get("source") == "inferred" else "unknown")
        return {"spec_id": spec["id"], "case_id": spec["plan"]["case_id"], "case_sha256": spec["plan"]["case_sha256"], "spec_sha256": spec["spec_sha256"], "mode": spec["mode"], "negative_control": spec.get("negative_control"),
                "outcome": None, "cause": None, "cause_evidence": [], "block_reason": None,
                "preconditions": {"verified": [], "failed": [], "classes": classes, "declared_unverified": sorted(classes), "owner_attested": [{"id": i, **att[i]} for i in sorted(att) if i in classes],
                                  "meaning": "runtime_verified = checked by this run; owner_attested = the authorization states it (permission, not proof); inferred = a deduction; unknown = declared and unverified"},
                "steps": [{"n": s["n"], "action": s["action"], "phase": s.get("phase", "plan"), "status": "not_attempted", "delivery": "not_attempted"} for s in spec["steps"]], "steps_attempted": 0, "steps_completed": 0, "last_completed_step": None,
                "assertions": [], "persistent_changes_may_remain": "no_action_delivered", "cleanup": None, "final_state": {"verified": False, "family": None, "capture": None, "note": "no observation after the last step"}, "retry": None,
                "repeatability": "not_assessed: a single run says nothing about flakiness", "observation_only": spec["mode"] == "observation_only", "qualifications": list(spec["qualifications"]), "notes": [], "after_uncertain_state": self.uncertain,
                "recovery": {"classifications": [], "decisions": [], "late_effect": None, "reentry": None}}

    def _finish(self, res, outcome, cause=None, reason=None, evidence=None):
        res["outcome"], res["cause"], res["block_reason"] = outcome, cause, reason
        if evidence:
            res["cause_evidence"] = evidence
        return res

    def _persist_flag(self, spec, res):
        delivered = [s for s in res["steps"] if s["delivery"] in ("delivered", "unknown_delivery")]
        if not delivered:
            return "no_action_delivered"
        eff = {st["n"]: st["effects"]["persistent_change"] for st in spec["steps"]}
        if any(s["delivery"] == "unknown_delivery" for s in delivered):
            return "unknown_delivery"
        return "possible" if any(eff.get(s["n"]) == "possible" for s in delivered) else "unknown_no_signal"

    def _viewport(self, snap):
        f = snap["fingerprints"]
        return (f.get("viewport"), f.get("order"), tuple(sorted(visible_texts(snap))))

    # -- guarded operations (existing, separately guarded mechanisms; this runner never loosens their rules) --
    def _guard(self, step):
        import me_lifecycle as L
        act, prm, pkg = step["action"], step.get("params") or {}, self.package
        ser = self.identity.get("serial")
        if act == "permission_set":
            op, exact = "permission-set", G.expected_token("permission_set", pkg, prm)
        elif act == "network_scenario":
            op, exact = "device-behavior", G.expected_token("network_scenario", pkg, prm)
        elif act == "permission_prompt":
            op, exact = "permission-prompt", G.expected_token("permission_prompt", pkg, prm, ser)
        else:
            return None
        given = exact if exact in set(self.auth.get("operation_tokens") or []) else None
        L.check_authorization(op, pkg, given, exact)               # the operation's own guard: exact token or refusal
        pol = self.auth.get("permission_policy")
        if pol is not None and act in ("permission_set", "permission_prompt"):
            self._perm_budget = getattr(self, "_perm_budget", {})
            mm = check_permission_policy(pol, self.auth, self.identity, pkg, "set" if act == "permission_set" else "prompt", prm.get("permission"), choice=prm.get("choice"), action=prm.get("action"), used=self._perm_budget)
            if mm:
                raise L.LifecycleError("permission_policy_refused", "the permission policy does not cover this step: " + "; ".join(mm), 64, {"mismatches": mm})
        L.check_package_allowed(pkg)                                # protected packages stay protected
        return op

    def _inventory_rec(self):
        """The read-only permission inventory (the only guarded operation on the retry whitelist): one retry on the same locked device after a transport failure; a second failure is reported."""
        rec = self.guarded_exec("permissions", {"platform": None})
        if rec["outcome"] != "ok" and self._retry_eligible("guarded_permissions_inventory", (rec.get("error") or {}).get("message", "") if isinstance(rec.get("error"), dict) else str(rec.get("error"))) and self._consume_retry("guarded_permissions_inventory"):
            self._retry_event("guarded_permissions_inventory", EngineError("read-only inventory failed"), result="retried_once", verified={"device": (self.identity or {}).get("serial")})
            rec = self.guarded_exec("permissions", {"platform": None})
        return rec

    def _permission_row(self, name):
        """The three separate permission dimensions from one read-only inventory: grant state, flags, app-op mode. A dimension the inventory does not report is None (not measured), never 'unchanged'."""
        rec = self._inventory_rec()
        if rec["outcome"] != "ok":
            return None
        return self._row_of(rec, name)

    @staticmethod
    def _row_of(rec, name):
        row = next((r for r in ((rec.get("data") or {}).get("permissions") or []) if r.get("name") == name), None)
        if row is None:
            return None
        return {"grant_state": row.get("state"), "flags": sorted(row["flags"]) if isinstance(row.get("flags"), list) else None, "appop_mode": (row.get("appop") or {}).get("mode") if "appop" in row else None, "decision": row.get("decision")}

    def _permission_state(self, name):
        row = self._permission_row(name)
        return (row or {}).get("grant_state")

    def _guarded_step(self, step):
        """-> (status, info). Operations that read the screen themselves (prompt inspection and answer, the Wi-Fi scenario's snapshot) cannot do so while this runner's own engine session holds the UI automation server (found live: `no_hierarchy`, `screen_dump_available: false`): the engine session is released around them and resumed after; a failed resume is reported, never hidden."""
        needs_dump = step["action"] in ("permission_prompt", "network_scenario") and hasattr(self.engine, "release_session")
        diag = None
        if needs_dump and hasattr(self.engine, "screenshot"):
            try:                                                      # an independent diagnostic image BEFORE the session is released (UNVERIFIED: never an answer authorization)
                png = self.engine.screenshot()
                if png:
                    self._diag_n = getattr(self, "_diag_n", 0) + 1
                    self.run.write_bytes(f"exec/diag-before-op-{self._diag_n}.png", png)
                    diag = f"exec/diag-before-op-{self._diag_n}.png"
            except Exception:
                diag = None
        released = bool(needs_dump and self.engine.release_session())          # only the automation session: the ME device lock and this run's ownership are NOT touched
        self._resume_error = None
        try:
            st, info = self._guarded_step_inner(step)
        finally:
            if released:
                try:
                    self.engine.resume_session()                      # bounded inside the engine (a fixed small number of attempts)
                except Exception as e:                               # never silently continue: the failure is recorded and the next step re-observes (and fails as infrastructure) before it acts
                    self._resume_error = f"{e.__class__.__name__}"
        if released:
            info["engine_session_released_during_operation"] = True
            if diag:
                info["diagnostic_screenshot"] = {"path": diag, "status": "unverified image: never an answer authorization on its own"}
            if self._resume_error:
                info["engine_session_resume_error"] = self._resume_error
                self._state_known = False
            else:
                try:                                                  # screen, package and bindings are re-observed after the reconnection; nothing uncertain is replayed
                    ro, rs = self._look("after the engine session was resumed"); self._last_snap = rs; self._state_known = True
                    info["reobserved_after_reconnect"] = {"package": rs["fingerprints"].get("parts", {}).get("package"), "family": self.m._family(rs)[0], "capture": ro.get("capture")}
                except Exception as e:
                    info["reobserved_after_reconnect"] = {"error": f"{e.__class__.__name__}"}; self._state_known = False
        return st, info

    def _pre_answer_recheck(self, summ, prm, state_before, inspected_at):
        """-> None when the inspected prompt is still what the answer needs, else (code, text). Checked from the inspection record and a fresh read-only inventory, immediately before the answer."""
        import me_permissions as MP
        if not summ.get("prompt_present"):
            return ("prompt_absent_at_inspection", "the inspection recorded no permission prompt")
        if (summ.get("launched_from") or []) != [self.package]:
            return ("requester_mismatch", f"the prompt was launched by {summ.get('launched_from') or 'an unknown package'}, not by {self.package}")
        if summ.get("category") != MP.category_of(prm["permission"]):
            return ("permission_mismatch", f"the prompt category {summ.get('category')!r} does not match {prm['permission']}")
        want = [o for o in (summ.get("offered") or []) if o.get("choice") == prm["choice"]]
        if len(want) != 1:
            return ("choice_not_uniquely_offered", f"the inspected prompt offers {len(want)} button(s) for {prm['choice']!r}")
        if time.time() - inspected_at > MP.INSPECTION_MAX_AGE_S - 5:
            return ("stale_inspection", "the inspection is too old to answer from; it must be repeated")
        if state_before is None:
            return ("pre_answer_state_unreadable", "the permission state could not be read immediately before the answer")
        if state_before != "denied":
            return ("permission_state_changed_before_answer", f"the permission is {state_before!r}, not 'denied', although a prompt was inspected: something other than this runner changed it first")
        return None

    def _guarded_step_inner(self, step):
        """-> (status, info). status: refused (guard refused before any change), failed (operation reported failure), ok. Never raises for an operation outcome."""
        act, prm = step["action"], step.get("params") or {}
        info = {"operation": None, "requested": {k: v for k, v in prm.items()}}
        if self.guarded_exec is None:
            return "unavailable", dict(info, reason="guarded operations are not available in this run")
        try:
            op = self._guard(step)
        except Exception as e:
            return "refused", dict(info, reason=self._safe(e)[:200], code=getattr(e, "code", None))
        try:
            if act == "permission_inspect":
                rec = self._inventory_rec(); info["operation"] = "permissions"
                if prm.get("permission"):
                    row = next((r for r in ((rec.get("data") or {}).get("permissions") or []) if r.get("name") == prm["permission"]), None)
                    info["permission_state"] = (row or {}).get("state", "not_reported")
                    info["permission_row"] = self._row_of(rec, prm["permission"])              # grant state, flags, app-op mode and decision as three separate dimensions (None: not reported)
            elif act == "permission_set":
                info["operation"] = op
                rb = self._permission_row(prm["permission"]); before = (rb or {}).get("grant_state")
                self._perm_start.setdefault(prm["permission"], rb)
                rec = self._guarded_dispatch(step, op, {"permission": prm["permission"], "action": prm["action"], "platform": None})
                ra = self._permission_row(prm["permission"]) if rec["outcome"] == "ok" else None; after = (ra or {}).get("grant_state")
                want = "granted" if prm["action"] == "grant" else "denied"
                info["command_run"] = (rec.get("data") or {}).get("changed")                  # False: the platform was already in the requested state and no command was run
                if rec["outcome"] == "ok" and before is not None and after is not None and before != after: self._perm_changed.add(prm["permission"])
                info.update({"permission_before": rb, "permission_after": ra, "permission_differences": permission_differences(rb, ra), "permission_state_before": before, "permission_state_after": after, "matches_requested": (after == want) if after is not None else None,
                             "meaning": "a changed permission state is not proof that the app's feature works; flags set by the change cannot be cleared by this tool"})
            elif act == "permission_prompt":
                info["operation"] = op
                ins_t = time.time(); ins = self.guarded_exec("permission-prompt-inspect", {})
                if ins["outcome"] != "ok":
                    return "failed", dict(info, reason="the prompt could not be inspected", inspect_outcome=ins["outcome"], error=ins.get("error"))
                code = self.ack_provider(ins.get("summary")) if self.ack_provider else None
                if not code:
                    return "refused", dict(info, reason="acknowledgement_not_received: the inspection image was not confirmed, so no answer was given", code="acknowledgement_not_received")
                rb = self._permission_row(prm["permission"]); before = (rb or {}).get("grant_state")
                self._perm_start.setdefault(prm["permission"], rb)
                # RECHECK IMMEDIATELY BEFORE ANSWERING (the inspection, its acknowledgement and the state must still describe the screen). Any change = the answer is NOT attempted; the guarded
                # operation repeats the screen checks (fingerprint twice, requester, category, unique button) and refuses before any tap; nothing is sent to a different or missing screen.
                why = self._pre_answer_recheck(ins.get("summary") or {}, prm, before, ins_t)
                if why:
                    cls = {"permission_state_changed_before_answer": "an external change resolved or altered the request before the answer; the cause of that change is not established here"}.get(why[0], "")
                    return "refused", dict(info, reason=f"{why[0]}: {why[1]}", code=why[0], answer_delivery="not_attempted", classification="blocked_by_changed_state", observed_pre_answer_state=before, note=cls,
                                           permission_before=rb, attribution_of_change="unknown" if why[0] == "permission_state_changed_before_answer" else None,
                                           meaning="no answer was sent; a grant or other change seen before the answer is never counted as an ME prompt-answer success")
                rec = self._guarded_dispatch(step, op, {"permission": prm["permission"], "choice": prm["choice"], "seen": code, "inspection": os.path.join(self.run.path, ins["artifact"]) if ins.get("artifact") else None})      # the inspection record exactly as stored by the writer (one contract: me_permissions.inspection_record_path)
                ra = self._permission_row(prm["permission"]) if rec["outcome"] == "ok" else None; after = (ra or {}).get("grant_state")
                if rec["outcome"] == "ok" and before is not None and after is not None and before != after: self._perm_changed.add(prm["permission"])
                info.update({"permission_before": rb, "permission_after": ra, "permission_differences": permission_differences(rb, ra), "permission_state_before": before, "permission_state_after": after, "choice": prm["choice"],
                             "meaning": "the state after the answer is recorded; it is not proof that the app's feature works"})
            else:                                                    # network_scenario
                info["operation"] = op
                rec = self._guarded_dispatch(step, op, {"scenario": prm["scenario"]})
                rs = (rec.get("data") or {}).get("restoration") or (rec.get("summary") or {}).get("restoration") or {}
                info.update({"restoration_complete": bool(rs.get("complete")), "restoration": {k: rs.get(k) for k in ("original", "now", "complete", "error")},
                             "meaning": "connectivity settings are not proof of effective internet reachability; Wi-Fi only, mobile data and airplane mode are never changed"})
                steps = (rec.get("data") or {}).get("steps") or []
                off = next((s for s in steps if s.get("step") == "offline"), None)
                info["offline_snapshot_texts"] = sorted((off or {}).get("snapshot", {}).get("visible_texts") or []) if off else None
                info["offline_screenshot"] = ((off or {}).get("snapshot") or {}).get("screenshot_file") if off else None
                info["offline_capture"] = {"hierarchy_usable": bool(((off or {}).get("snapshot") or {}).get("screen_dump_available")), "screenshot_usable": bool(info["offline_screenshot"]), "note": "configuration restoration, a usable capture and the app's behaviour are three separate facts; no visible change is an observation, not proof that the app works offline"}
        except RC.ReplayRefused as e:
            return "refused", dict(info, reason=str(e)[:200], code="replay_refused", answer_delivery="not_attempted")
        except Exception as e:
            return "failed", dict(info, reason=self._safe(f"{e.__class__.__name__}: {e}")[:200])
        info.update({"outcome": rec["outcome"], "checks_failed": rec.get("checks_failed") or [], "error": rec.get("error"), "artifact": rec.get("artifact")})
        if rec["outcome"] == "refused":
            code_ = (rec.get("error") or {}).get("code")
            if act == "permission_prompt" and code_ in ("stale_prompt", "no_permission_prompt", "permission_already_granted", "requesting_package_mismatch", "prompt_permission_mismatch", "choice_not_offered", "ambiguous_prompt", "stale_inspection"):
                info.update(answer_delivery="not_attempted", classification="blocked_by_changed_state")
            return "refused", dict(info, reason=(rec.get("error") or {}).get("message", "the operation refused before any change"), code=code_)
        if rec["outcome"] not in ("ok",):
            return "failed", info
        return "ok", info

    # -- scroll, optionally until a target --
    def _scroll_step(self, step, container, obs, snap, i, res):
        prm = step["params"]; u = prm.get("until"); maxa = u["max_attempts"] if u else 1
        stop_on = set((u or {}).get("stop_on") or [])
        st = res["steps"][i]; st["scroll"] = {"attempts": [], "outcome": None, "target": (u or {}).get("text"), "bounded_to": maxa}
        if u and u["text"] in visible_texts(snap):
            st["scroll"]["outcome"] = "target_already_visible"; return "found", obs, snap, None
        seen, last = {self._viewport(snap)}, self._viewport(snap)
        rec_vis = bool(prm.get("record_visible_texts"))
        for a in range(maxa):
            before_rows = sorted(visible_texts(snap))[:60] if rec_vis else None
            self._state_known = False
            try:
                rec, err, ret, nobs, nsnap = self._gesture_and_observe(step, container, None, obs)
            except _AfterObservationFailed as e:
                st["scroll"]["outcome"] = "unknown"; return "after_failed", obs, snap, e
            res["steps_attempted"] += 1 if a == 0 else 0
            self._last_gesture_end = rec.get("t_end")                      # when the last gesture of this step ended (the timing of an observation after a scroll step is measured from here)
            if err is not None:
                st["scroll"]["attempts"].append({"n": a + 1, "delivery": "unknown_delivery"}); st["scroll"]["outcome"] = "unknown"; return "unknown_delivery", obs, snap, err
            dig = self._viewport(nsnap); moved = dig != last; repeated = dig in seen
            more = (ret or {}).get("can_scroll_more")
            cc = rec.get("capture_check") or {}
            att = {"n": a + 1, "delivery": "delivered", "before_capture": obs.get("capture"), "after_capture": nobs.get("capture"), "viewport_changed": moved, "viewport_repeated": repeated, "can_scroll_more": more,
                   "boundary_reported": more is False, "brackets": cc.get("brackets"), "params": {k: v for k, v in prm.items() if k != "until"}, "arguments_sent": (ret or {}).get("arguments_sent"), "variant": prm.get("variant"), "form": (ret or {}).get("form")}
            if rec_vis:
                after_rows = sorted(visible_texts(nsnap))[:60]; att["visible_before"] = before_rows; att["visible_after"] = after_rows
                att["rows_entered"] = sorted(set(after_rows) - set(before_rows)); att["rows_left"] = sorted(set(before_rows) - set(after_rows))
            st["scroll"]["attempts"].append(att)
            if moved:
                self._scroll_effective = True                           # content demonstrably moved under this runner's gestures
            seen.add(dig); last = dig; obs, snap = nobs, nsnap
            if not u:
                st["scroll"]["outcome"] = "single_gesture_performed"; return "done", obs, snap, None
            if u["text"] in visible_texts(snap):
                st["scroll"]["outcome"] = "target_found"; return "found", obs, snap, None
            # An end of the list is concluded only from TWO signals (the engine says it cannot scroll further AND this gesture moved nothing) plus evidence that gestures DO move this content
            # (an earlier gesture of this run moved the viewport). One engine return value never establishes a boundary; no motion from the very first gesture is a stall of unknown cause.
            if not moved and more is False and getattr(self, "_scroll_effective", False) and ("boundary" in stop_on or "target_found" in stop_on or "no_motion" in stop_on):
                st["scroll"]["outcome"] = "not_found_at_boundary"; att["boundary_basis"] = "engine_reported_no_further_scroll_and_no_movement_after_earlier_movement"; return "not_found", obs, snap, None
            if more is False and moved:
                att["engine_boundary_flag_contradicted_by_movement"] = True
            if not moved and "no_motion" in stop_on:
                st["scroll"]["outcome"] = "stalled_no_motion"; att["stall_note"] = "no movement" + (" although the engine reported no further scroll" if more is False else "") + (" and no earlier gesture moved this content: the effect of the gesture is unverified, so no end boundary is concluded" if not getattr(self, "_scroll_effective", False) else "")
                return "stalled", obs, snap, None
            if moved and repeated and "repeated_viewport" in stop_on:
                st["scroll"]["outcome"] = "stalled_repeated_viewport"; return "stalled", obs, snap, None
        st["scroll"]["outcome"] = "attempts_exhausted_outcome_unknown"
        return "unknown", obs, snap, None

    def _dependent_check(self, spec, res):
        """After an uncertain earlier state: this case runs only if its own required starting conditions are RUNTIME-verified (a screen or stored-state condition checked by this run) and no declared precondition is left unverified."""
        if not self.uncertain:
            return None
        starts = [p for p in spec["preconditions"] if p["type"] in ("screen_family", "screen_texts", "storage_keys_absent", "storage_file_has_no_keys", "permission_state")]
        unresolved = res["preconditions"]["declared_unverified"]
        if self.auth.get("strict_dependents"):
            return "strict_dependents policy: an earlier case left the application state uncertain"
        if not starts:
            return "this case states no machine-verifiable starting condition, so its independence from the uncertain state is not established"
        if unresolved:
            return f"declared preconditions {unresolved} are not runtime-verified and may depend on the uncertain state"
        return None

    def _attempt_ui_free(self, spec, res):
        """An operation-only case (operation_contract): guarded permission operations and permission-state assertions only. No screen is observed, no UI-automation session is used and no gesture exists in the spec.
        Before a grant the permission state is read again: anything other than the verified starting state means NO grant is sent (attribution of the change stays unknown)."""
        self._state_known, self._after_obs, self._scroll_effective, self._perm_changed = False, {}, False, set()
        res["final_state"] = {"verified": False, "family": None, "capture": None, "note": "operation-only case: no screen was observed or claimed"}
        if self.guarded_exec is None:
            return self._finish(res, "blocked", "infrastructure", "guarded_operations_unavailable", ["guarded operations are not available in this run"])
        last_state = None
        for p in spec["preconditions"]:
            if p["type"] in ("package_installed", "build_identity"):
                res["preconditions"]["verified"].append(p["id"]); continue
            if not p["machine"]:
                continue
            if p["type"] != "permission_state":
                return self._finish(res, "blocked", "unclassified", "start_state_not_verifiable", [f"precondition {p['id']} ({p['type']}) needs a screen or storage observation, which an operation-only case does not have"])
            row = self._permission_row(p["permission"])
            if row is None:
                res["preconditions"]["failed"].append(p["id"]); res["notes"].append(f"runtime precondition {p['id']} could not be verified (the permission state was not read)")
                return self._finish(res, "blocked", "infrastructure", "start_state_not_verifiable", [f"runtime precondition {p['id']} needs a read of the permission state before the case"])
            ok = row.get("grant_state") == p["grant_state"] and (not p.get("decision") or row.get("decision") == p["decision"])
            res["preconditions"].setdefault("observed", {})[p["id"]] = {"grant_state": row.get("grant_state"), "decision": row.get("decision"), "flags": row.get("flags"), "appop_mode": row.get("appop_mode")}
            (res["preconditions"]["verified"] if ok else res["preconditions"]["failed"]).append(p["id"])
            last_state = row.get("grant_state") if ok else last_state
            if ok and p.get("verifies_declared"):
                for d in p["verifies_declared"]:
                    if d in res["preconditions"]["classes"]:
                        res["preconditions"]["classes"][d] = "runtime_verified"
                        if d in res["preconditions"]["declared_unverified"]:
                            res["preconditions"]["declared_unverified"].remove(d)
        if res["preconditions"]["failed"]:
            return self._finish(res, "blocked", "unclassified", "start_state_not_reached", [f"precondition {x} not met" for x in res["preconditions"]["failed"]])
        dep = self._dependent_check(spec, res)
        if dep:
            return self._finish(res, "blocked", None, "dependent_prerequisites_not_verified", [dep, f"earlier state uncertainty: {self.uncertain}"])
        for i, step in enumerate(spec["steps"]):
            st, prm = res["steps"][i], step.get("params") or {}
            if step["action"] == "permission_set" and prm.get("action") == "grant" and last_state is not None:
                row = self._permission_row(prm["permission"])
                if row is None or row.get("grant_state") != last_state:
                    st["status"] = "blocked"
                    res["notes"].append(f"the permission state read before the grant was {None if row is None else row.get('grant_state')!r}, not the verified {last_state!r}: no grant was sent")
                    return self._finish(res, "blocked", None, "permission_state_changed_before_grant" if row is not None else "start_state_not_verifiable",
                                        [f"the state of {prm['permission']} changed or could not be read between the verified start and the grant; the cause is not established (attribution unknown); no grant was sent and dependent operations were stopped"])
            self._state_known = False
            status, info = self._guarded_step(step)
            res["steps_attempted"] += 1
            st["delegated"] = info
            if status in ("refused", "unavailable"):
                st["status"] = "blocked"
                return self._finish(res, "blocked", None, f"guarded_operation_{status}", [info.get("reason", "")])
            st.update({"status": "completed" if status == "ok" else "failed", "delivery": "delivered" if info.get("operation") not in (None, "permissions") else "not_attempted"})
            if info.get("operation") not in (None, "permissions"):
                st["delivery"] = "delivered" if status == "ok" else "unknown_delivery"
            res["persistent_changes_may_remain"] = self._persist_flag(spec, res)
            if status == "failed":
                return self._finish(res, "inconclusive", "unclassified", "guarded_operation_failed", [str(info.get("reason") or info.get("checks_failed") or info.get("outcome"))[:200]])
            res["steps_completed"] += 1; res["last_completed_step"] = step["n"]
            seen = info.get("permission_state_after") if step["action"] == "permission_set" else info.get("permission_state")
            self._state_known = seen not in (None, "not_reported")                # the permission state was read by the operation itself; an unread state makes the inverse unsafe
            last_state = seen if self._state_known else last_state
        res["persistent_changes_may_remain"] = self._persist_flag(spec, res)
        if spec["mode"] == "observation_only":
            return self._finish(res, "inconclusive", None, "observation_only: no expectation, so no pass or fail", None)
        res["assertions"] = []
        for a in spec["assertions"]:
            ref = a.get("evaluate_after_step"); idx = [k for k, x in enumerate(spec["steps"]) if x["n"] == ref]
            r = {"id": a["id"], "kind": a["kind"], "source": a["source"], "authority": a["authority"], "scope": a["scope"], "expected": a["expected"], "limits": a["limits"], "after_capture_delay_s": None, "observed": None, "observed_after_step": ref, "note": ""}
            if a["kind"] != "permission_state" or len(idx) != 1 or not (res["steps"][idx[0]].get("delegated")):
                r.update(result="not_evaluable", why="the assertion is not a permission_state assertion, or the step it names is absent, ambiguous or was not run: no other step is substituted")
            else:
                d = res["steps"][idx[0]]["delegated"]
                obs = d.get("permission_state_after") if spec["steps"][idx[0]]["action"] == "permission_set" else d.get("permission_state")
                if obs in (None, "not_reported"):
                    r.update(result="not_evaluable", why="the operation did not report the grant state of the named permission")
                else:
                    r.update(observed={"grant_state": obs}, result="held" if obs == a["expected"]["grant_state"] else "not_held")
            res["assertions"].append(r)
        rs = [a["result"] for a in res["assertions"]]
        if "not_evaluable" in rs:
            return self._finish(res, "inconclusive", "unclassified", "assertion_not_evaluable", [a.get("why", "") for a in res["assertions"] if a["result"] == "not_evaluable"])
        if "not_held" in rs:
            return self._finish(res, "fail", "unclassified", "assertion_not_held", [f"assertion {a['id']} did not hold: observed {a['observed']}, expected {a['expected']['grant_state']}" for a in res["assertions"] if a["result"] == "not_held"] + ["the operation contract was not met; the cause is not established"])
        return self._finish(res, "pass", None, None, None)

    def _attempt(self, spec, res):
        if spec.get("ui_free"):
            return self._attempt_ui_free(spec, res)
        m, steps = self.m, spec["steps"]
        self._state_known = False
        self._after_obs = {}
        self._scroll_effective = False; self._perm_changed = set()
        main = [s for s in steps]
        try:
            obs, snap = self._look("precondition observation")
        except EngineError as e:
            return self._finish(res, "blocked", "infrastructure", "observation_failed_before_any_action", [self._safe(e)[:160]])
        self._last_snap = snap; self._state_known = True
        fam = m._family(snap)[0]; texts = visible_texts(snap)
        res["final_state"] = {"verified": True, "family": fam, "capture": obs.get("capture"), "note": "the starting observation"}
        base = getattr(self, "_baseline", None)
        for p in spec["preconditions"]:
            if p["type"] in ("package_installed", "build_identity"):
                res["preconditions"]["verified"].append(p["id"]); continue
            if not p["machine"]:
                continue
            if p["type"] == "screen_family":
                ok = fam.startswith(p["family"]) or p["family"].startswith(fam[:8])
            elif p["type"] == "screen_texts":
                ok = all(t in texts for t in p["texts"])
            elif p["type"] in ("storage_keys_absent", "storage_file_has_no_keys"):
                if base is None or base.get("error") or base.get("completeness") != "complete":
                    res["preconditions"]["failed"].append(p["id"]); res["notes"].append(f"runtime precondition {p['id']} could not be verified (storage not measured)")
                    return self._finish(res, "blocked", "infrastructure" if (base or {}).get("error") else "unclassified", "start_state_not_verifiable", [f"runtime precondition {p['id']} needs a complete storage snapshot before the case: {(base or {}).get('error') or 'not available'}"])
                ok = (not any(_key_matches(k, kk) for k in base["keys"] for kk in p["keys"])) if p["type"] == "storage_keys_absent" else not any(k[0] == p["file"] for k in base["keys"])
            elif p["type"] == "permission_state":
                row = self._permission_row(p["permission"]) if self.guarded_exec is not None else None
                if row is None:
                    res["preconditions"]["failed"].append(p["id"]); res["notes"].append(f"runtime precondition {p['id']} could not be verified (the permission state was not read)")
                    return self._finish(res, "blocked", "infrastructure", "start_state_not_verifiable", [f"runtime precondition {p['id']} needs a read of the permission state before the case"])
                ok = row.get("grant_state") == p["grant_state"] and (not p.get("decision") or row.get("decision") == p["decision"])
                res["preconditions"].setdefault("observed", {})[p["id"]] = {"grant_state": row.get("grant_state"), "decision": row.get("decision"), "flags": row.get("flags"), "appop_mode": row.get("appop_mode")}
            else:
                continue
            (res["preconditions"]["verified"] if ok else res["preconditions"]["failed"]).append(p["id"])
            if ok and p.get("verifies_declared"):
                for d in p["verifies_declared"]:
                    if d in res["preconditions"]["classes"]:
                        res["preconditions"]["classes"][d] = "runtime_verified"
                        if d in res["preconditions"]["declared_unverified"]:
                            res["preconditions"]["declared_unverified"].remove(d)
        if res["preconditions"]["failed"]:
            return self._finish(res, "blocked", "unclassified", "start_state_not_reached", [f"precondition {x} not met" for x in res["preconditions"]["failed"]])
        dep = self._dependent_check(spec, res)
        if dep:
            return self._finish(res, "blocked", None, "dependent_prerequisites_not_verified", [dep, f"earlier state uncertainty: {self.uncertain}"])
        last_rec, last_obs, nxt_fresh = None, (obs, snap), True
        for i, step in enumerate(main):
            act = step["action"]
            st = res["steps"][i]
            if act in GUARDED:
                self._state_known = False
                status, info = self._guarded_step(step)
                res["steps_attempted"] += 1
                st["delegated"] = info
                if status in ("refused", "unavailable"):
                    st["status"] = "blocked"
                    return self._finish(res, "blocked", None, f"guarded_operation_{status}", [info.get("reason", "")])
                st.update({"status": "completed" if status == "ok" else "failed", "delivery": "delivered" if info.get("operation") not in (None, "permissions") else "not_attempted"})
                if info.get("operation") not in (None, "permissions"):
                    st["delivery"] = "delivered" if status == "ok" else "unknown_delivery"
                res["persistent_changes_may_remain"] = self._persist_flag(spec, res)
                if act == "network_scenario" and not info.get("restoration_complete"):
                    self.uncertain = f"{spec['id']}: connectivity restoration not verified"
                    res["notes"].append("connectivity restoration was not verified: dependent cases are blocked until the state is verified")
                if status == "failed":
                    if st.get("delivery") == "unknown_delivery":
                        self._after_unknown_guarded(res, step, st)
                    return self._finish(res, "inconclusive", "unclassified", "guarded_operation_failed", [str(info.get("reason") or info.get("checks_failed") or info.get("outcome"))[:200]])
                res["steps_completed"] += 1; res["last_completed_step"] = step["n"]
                try:
                    nobs, nsnap = self._look(f"after step {step['n']}"); self._last_snap = nsnap; self._state_known = True; last_obs = (nobs, nsnap); obs, snap = nobs, nsnap
                    self._after_obs[step['n']] = (nobs, nsnap, None)                 # a guarded step's observation (no gesture end, so no delay is measured)
                except EngineError as e:
                    return self._finish(res, "inconclusive", "infrastructure", "observation_failed_after_delivery", ["the guarded operation completed; the screen could not be observed", self._safe(e)[:160]])
                if act == "network_scenario":
                    res["network"] = {"offline_snapshot_texts": info.get("offline_snapshot_texts"), "restoration_complete": info.get("restoration_complete")}
                continue
            if act in GESTURES and not self.engine.supports(act):
                st["status"] = "blocked"
                return self._finish(res, "blocked", None, f"capability_unavailable:{act}", [f"the {getattr(self.engine, 'name', 'engine')} engine does not implement {act}: no fallback gesture is substituted"])
            if i > 0 and not nxt_fresh:
                pass
            if i > 0:
                try:
                    obs, snap = self._look(f"before step {step['n']}")
                except EngineError as e:
                    st["status"] = "blocked"
                    return self._finish(res, "blocked", "infrastructure", f"observation_failed_before_step_{step['n']}", [self._safe(e)[:160]])
                self._last_snap = snap; self._state_known = True
            rows = m._keys(snap, obs, 0, frozenset())
            if act in GESTURES:
                target, bind = self._bind_surface(step, rows, snap)
            else:
                target, bind = self._bind(step, rows, family=m._family(snap)[0])
            self._note_rows(rows, obs, m._family(snap)[0])
            st["binding"] = bind
            if target is None and act != "back":
                st["status"] = "blocked"
                self._classify_binding_failure(res, step, bind, snap)
                return self._finish(res, "blocked", bind.get("cause_hint", "unclassified"), f"control_binding_{bind['status']}", [bind.get("reason", "")])
            value = None
            if act == "input":
                ref = (self.auth.get("data_bindings") or {}).get(step["data_ref"])
                value = self.environ.get(ref[4:]) if isinstance(ref, str) and ref.startswith("env:") else None
                if value is None:
                    st["status"] = "blocked"
                    return self._finish(res, "blocked", "unclassified", "data_reference_unavailable", [f"data reference {step['data_ref']!r} could not be resolved at run time"])
                self.used_secrets.add(value); self.sensitive_inputs = True
            st.update({"before_capture": obs.get("capture"), "status": "in_flight", "delivery": "unknown_delivery"})
            self._state_known = False
            res["steps_attempted"] += 1 if act != "scroll" else 0
            if act == "scroll":
                res["steps_attempted"] += 1
                outc, obs2, snap2, extra = self._scroll_step(step, target, obs, snap, i, res)
                if outc == "after_failed":
                    st.update({"status": "completed_unobserved", "delivery": "delivered"}); res["steps_completed"] += 1; res["last_completed_step"] = step["n"]
                    res["persistent_changes_may_remain"] = self._persist_flag(spec, res)
                    return self._finish(res, "inconclusive", "infrastructure", "observation_failed_after_delivery", ["a scroll was delivered; the screen after it could not be observed", self._safe(extra.err)[:160]])
                if outc == "unknown_delivery":
                    st.update({"status": "unknown_delivery", "delivery": "unknown_delivery", "error_class": "link" if "unreachable" in str(extra) else "engine"})
                    res["persistent_changes_may_remain"] = self._persist_flag(spec, res)
                    self._after_unknown(res, step, st, snap2, extra)
                    return self._finish(res, "inconclusive", "infrastructure" if "unreachable" in str(extra) else "unclassified", "unknown_delivery", ["the scroll may or may not have been delivered; it is not repeated", self._safe(extra)[:160]])
                delivered = bool(st["scroll"]["attempts"])
                st.update({"status": "completed" if outc in ("found", "done") else "completed_target_not_reached", "delivery": "delivered" if delivered else "not_attempted"})
                if outc in ("found", "done"):
                    res["steps_completed"] += 1; res["last_completed_step"] = step["n"]
                obs, snap = obs2, snap2
                self._state_known = True; last_obs = (obs2, snap2)
                if getattr(self, "_last_gesture_end", None) is not None and st["scroll"]["attempts"]:
                    last_rec = {"t_end": self._last_gesture_end}            # FOUND LIVE: a scroll step did not update the last-action time nor the per-step observation, so assertions after it were judged 69 s late and were not evaluable
                    self._after_obs[step["n"]] = (obs2, snap2, self._last_gesture_end)
                res["persistent_changes_may_remain"] = self._persist_flag(spec, res)
                if outc == "not_found":
                    ta = ((step.get("params") or {}).get("until") or {}).get("target_authority", "inferred")
                    if ta in ("observed", "specification"):
                        return self._finish(res, "fail", "unclassified", "scroll_target_not_found", ["the target was not seen before the scrollable boundary; the cause is not established (the target may not exist, or the viewport may not show it)"])
                    return self._finish(res, "inconclusive", "unclassified", "scroll_target_not_found_exploratory", ["the exploratory target was not seen before the scrollable boundary the engine reported; its presence was never verified (authority: inferred), so this is neither an application defect nor evidence that the executor failed"])
                if outc == "stalled":
                    return self._finish(res, "inconclusive", "unclassified", "scroll_stalled", [f"the scroll made no progress ({st['scroll']['outcome']}): the target was not reached and the boundary was not reported"])
                if outc == "unknown":
                    return self._finish(res, "inconclusive", "unclassified", "scroll_outcome_unknown", ["the attempts were exhausted while the view kept moving and no boundary was reported"])
                continue
            try:
                rec, err, ret, nobs, nsnap = self._gesture_and_observe(step, target, value, obs)
            except _AfterObservationFailed as e:
                st.update({"status": "completed_unobserved", "delivery": "delivered"}); res["steps_completed"] += 1; res["last_completed_step"] = step["n"]
                res["persistent_changes_may_remain"] = self._persist_flag(spec, res)
                return self._finish(res, "inconclusive", "infrastructure", "observation_failed_after_delivery", ["the action was delivered; the screen after it could not be observed", self._safe(e.err)[:160]])
            if err is not None and rec.get("refused_before_delivery"):
                kind_ = "replay" if rec.get("replay_refused") else ("typing" if str(err).startswith("refusing to type") else "not_dispatched")
                st.update({"status": "blocked", "delivery": "not_attempted", "error_class": {"typing": "typing_boundary", "replay": "replay_refused", "not_dispatched": "not_dispatched_proven"}[kind_]})
                res["persistent_changes_may_remain"] = self._persist_flag(spec, res)
                if kind_ == "typing":
                    return self._finish(res, "blocked", "unclassified", "typing_value_refused", ["the typing boundary refused the referenced value before any input was delivered (the value is never shown); later steps were not attempted"])
                cls_ = RC.classify_dispatch_error(err, self.policy)
                res["recovery"]["classifications"].append(dict(cls_, step=step["n"]))
                self._decide(res, "dispatch_error", cls_, ["attempt_again", "block_case"], "block_case", "the action was proven not dispatched" if kind_ == "not_dispatched" else "the send point refused a replay", step=step["n"], ledger_key=rec.get("ledger_key"))
                if kind_ == "replay":
                    return self._finish(res, "blocked", None, "replay_refused", [self._safe(err)[:160], "the ledger forbids another dispatch of this action"])
                return self._finish(res, "blocked", "infrastructure" if RC._has(err, self.policy["transport_error_markers"]) else "unclassified", "action_not_dispatched", ["the action was proven not dispatched (nothing reached the device): " + self._safe(err)[:140]])
            if err is not None:
                st.update({"status": "unknown_delivery", "delivery": "unknown_delivery", "error_class": "link" if "unreachable" in str(err) else "engine"})
                res["persistent_changes_may_remain"] = self._persist_flag(spec, res)
                self._after_unknown(res, step, st, snap, err)
                return self._finish(res, "inconclusive", "infrastructure" if "unreachable" in str(err) else "unclassified", "unknown_delivery",
                                    ["the action may or may not have been delivered; it is not repeated", self._safe(err)[:160]])
            cc = rec.get("capture_check") or {}
            st.update({"status": "completed", "delivery": "delivered", "after_capture": nobs.get("capture"), "timing": {"t_start": rec["t_start"], "t_end": rec["t_end"], "before_capture_age_s": cc.get("before_capture_age_s")},
                       "capture_check": {k: cc.get(k) for k in ("brackets", "device_match", "before_capture_age_s")}, "pre_action_observation": cc.get("pre_action_observation")})
            if act in ("swipe", "long_press"):
                before_texts = visible_texts(snap); after_texts = visible_texts(nsnap)
                st["response"] = {"geometry": (ret or {}).get("geometry"), "family_changed": m._family(nsnap)[0] != m._family(snap)[0], "new_visible_texts": len(after_texts - before_texts), "removed_visible_texts": len(before_texts - after_texts),
                                  "bounds_shift": bounds_shift(snap, nsnap),
                                  "observed_response": ("elements_moved" if bounds_shift(snap, nsnap)["moved"] else "none_observed") if after_texts == before_texts and m._family(nsnap)[0] == m._family(snap)[0] else "screen_changed",
                                  "note": "no resulting menu item, dialog button or selection is chosen by this step; lack of a response is recorded as such"}
                st["response"]["surface_bounds_before"] = list((target or {}).get("bounds") or [])
                ct = step["control"].get("contains_text")
                if ct:                                               # the position of the surface's identifying text before and after: the final carousel position is recorded, restoration is never claimed
                    pos = lambda sn: [list(e["bounds"]) for e in sn.get("elements") or [] if (e.get("text") or e.get("desc") or "").strip() == ct and "editable" not in (e.get("flags") or [])]
                    st["response"]["contained_text_bounds"] = {"text": ct, "before": pos(snap), "after": pos(nsnap), "note": "the final position is an observation; no restoration is performed or claimed"}
            res["steps_completed"] += 1; res["last_completed_step"] = step["n"]
            last_obs = (nobs, nsnap); last_rec = rec; obs, snap = nobs, nsnap
            self._after_obs[step["n"]] = (nobs, nsnap, rec["t_end"])
        res["persistent_changes_may_remain"] = self._persist_flag(spec, res)
        nobs, nsnap = last_obs
        nfam = m._family(nsnap)[0]
        res["final_state"] = {"verified": True, "family": nfam, "capture": nobs.get("capture"), "note": "the last observation after the last step; a later state than the immediate result"}
        ep = self.recorder.records[nobs["capture"]].get("ts_epoch") if nobs.get("capture") in self.recorder.records else None
        delay = round(ep - last_rec["t_end"], 2) if (isinstance(ep, (int, float)) and last_rec) else None
        res["notes"].append(f"the final observation was taken {delay} s after the last action ended")
        if spec["mode"] == "observation_only":
            res["observation"] = {"after_capture_delay_s": delay, "family": nfam}
            return self._finish(res, "inconclusive", None, "observation_only: no expectation, so no pass or fail", None)
        net = res.get("network") or {}
        res["assertions"] = []
        for a in spec["assertions"]:
            if a.get("observed_during") == "network_offline_snapshot":
                ot = net.get("offline_snapshot_texts")
                obs_ = {"texts": set(ot or []), "family": None}
                r = evaluate([a], obs_, None, self.rules["max_observation_delay_s"])[0] if ot is not None else {"id": a["id"], "kind": a["kind"], "source": a["source"], "authority": a["authority"], "scope": a["scope"], "expected": a["expected"], "limits": a["limits"], "after_capture_delay_s": None, "observed": None, "result": "not_evaluable", "why": "the operation record carries no offline snapshot texts", "note": ""}
                res["assertions"].append(r)
            else:
                # ONE RULE: an assertion is evaluated against the observation recorded for the step it NAMES (`evaluate_after_step`), never against a later capture and never against a default.
                # A missing, unknown or ambiguous step reference, or a named step with no recorded observation, is not_evaluable (the assertion is neither weakened nor re-pointed).
                ref = a.get("evaluate_after_step"); nums = [x["n"] for x in spec["steps"]]
                nev = lambda why: {"id": a["id"], "kind": a["kind"], "source": a["source"], "authority": a["authority"], "scope": a["scope"], "expected": a["expected"], "limits": a["limits"], "after_capture_delay_s": None, "observed": None, "result": "not_evaluable", "why": why, "note": "", "observed_after_step": ref}
                if isinstance(ref, bool) or not isinstance(ref, int):
                    res["assertions"].append(nev("the assertion names no step (evaluate_after_step is missing or not a step number): it is not evaluated against a default or a later capture")); continue
                if nums.count(ref) != 1:
                    res["assertions"].append(nev(f"the assertion names step {ref}, which is {'absent from' if ref not in nums else 'ambiguous in'} this spec: it is not evaluated against another step")); continue
                pt = self._after_obs.get(ref)
                if not pt:
                    res["assertions"].append(nev(f"no observation was recorded for the named step {ref}: a later capture is not substituted")); continue
                pn, ps, pend = pt
                pep = self.recorder.records[pn["capture"]].get("ts_epoch") if pn.get("capture") in self.recorder.records else None
                pdelay = round(pep - pend, 2) if (isinstance(pep, (int, float)) and isinstance(pend, (int, float))) else None
                r = evaluate([a], {"texts": visible_texts(ps), "family": m._family(ps)[0]}, pdelay, self.rules["max_observation_delay_s"])[0]
                r["observed_after_step"] = ref; r["observed_capture"] = pn.get("capture")
                res["assertions"].append(r)
        rs = [a["result"] for a in res["assertions"]]
        if "not_evaluable" in rs:
            return self._finish(res, "inconclusive", "unclassified", "assertion_not_evaluable", [a.get("why", "") for a in res["assertions"] if a["result"] == "not_evaluable"])
        if "not_held" in rs:
            ev = [f"assertion {a['id']} ({a['authority']}) did not hold" for a in res["assertions"] if a["result"] == "not_held"]
            auths = {a["authority"] for a in res["assertions"] if a["result"] == "not_held"}
            unresolved = res["preconditions"]["declared_unverified"]
            bound = all(s.get("binding", {}).get("status") == "bound" or s["action"] in GUARDED or s.get("delegated") for s in res["steps"] if s["delivery"] != "not_attempted")
            if auths == {"specification"} and bound and not res["preconditions"]["failed"] and not unresolved:
                return self._finish(res, "fail", "application", "assertion_not_held", ev + ["authority is an explicit specification; the start state, binding and delivery were verified at run time and no declared precondition is left unverified"])
            if unresolved:
                att = [p["id"] for p in res["preconditions"]["owner_attested"]]
                ev = ev + [f"declared preconditions {unresolved} were not verified at run time" + (f" (owner-attested: {att}; an attestation grants permission, it does not prove the state)" if att else "") + ", so the failure may come from the starting data or state and is not attributed to the application"]
            return self._finish(res, "fail", "unclassified", "assertion_not_held", ev + ["the cause is not established: a regression baseline or deduction differing from the observation can come from the app, the data, the environment or the baseline itself"])
        return self._finish(res, "pass", None, None, None)

    def _revokes_unneeded(self, steps, res):
        """True when every cleanup step is a permission revoke and this run delivered (or may have delivered) no permission change: nothing was granted by the run, so nothing needs to be revoked."""
        if not steps or any(not (x["action"] == "permission_set" and (x.get("params") or {}).get("action") == "revoke") for x in steps):
            return False
        return not any(x["action"] in ("permission_prompt", "permission_set") and x["delivery"] in ("delivered", "unknown_delivery") for x in res["steps"])

    def _cleanup_step(self, st):
        """One approved cleanup step through the same binding and guards as the case steps. -> (ok, record)."""
        act = st["action"]
        if act in GUARDED:
            status, info = self._guarded_step(st)
            return status == "ok", {"n": st["n"], "action": act, "status": "delivered" if status == "ok" else status, "delegated": info}
        if act in GESTURES and not self.engine.supports(act):
            return False, {"n": st["n"], "action": act, "status": "blocked", "reason": f"capability_unavailable:{act}"}
        obs, snap = self._look(f"before cleanup step {st['n']}"); self._last_snap = snap
        rows = self.m._keys(snap, obs, 0, frozenset())
        row, bind = self._bind_surface(st, rows, snap) if act in GESTURES else self._bind(st, rows)
        if row is None and act != "back":
            return False, {"n": st["n"], "action": act, "status": "blocked", "binding": bind}
        rec, err, ret = self._gesture(st, row, None)
        return err is None, {"n": st["n"], "action": act, "status": "delivered" if err is None else "unknown_delivery"}

    def _cleanup(self, spec, res, auth):
        cl = spec["cleanup"]; rep = {"class": cl["class"], "executable_steps": len(cl["steps"]), "performed": [], "visible": "not_checked", "restoration_levels": {"visible": "not_checked", "account": "not_measured", "file": "not_measured", "system": "not_measured"},
                                     "restoration_scope": "not_established", "blocks_dependents": False, "note": "back navigation, a matching screen or matching values do not establish full restoration; counts only corroborate"}
        may = res["persistent_changes_may_remain"]
        if res["steps"] and not any(s["delivery"] in ("delivered", "unknown_delivery") for s in res["steps"]):
            rep["outcome"] = "not_needed_no_action_delivered"
        elif not cl["steps"]:
            if cl["class"] == "no_cleanup_required":
                rep["outcome"] = "not_needed_by_plan"; rep["note"] += "; the plan states conditions for 'no cleanup required': they are not measured by this run"
            else:
                rep["outcome"] = "not_performed_no_executable_cleanup"
                rep["note"] += "; the plan's cleanup is not executable here, so the final stored state is uncertain"
                rep["state_uncertain"] = may != "no_action_delivered"
        elif not (auth.get("permitted_effects") or {}).get("cleanup"):
            rep["outcome"] = "not_authorized"; rep["state_uncertain"] = True
        elif self._revokes_unneeded(cl["steps"], res):
            rep["performed"] = [{"n": st["n"], "action": st["action"], "status": "skipped_not_needed", "delivery": "not_attempted", "reason": "this run delivered no permission change, so there is nothing to revoke; a revoke would only be a no-op and is not presented as a restoration"} for st in cl["steps"]]
            rep["outcome"] = "skipped_not_needed_nothing_granted_by_this_run"; rep["state_uncertain"] = False
            rep["note"] += "; permission cleanup was not needed: no grant was made by this run (a permission state found granted by something else is reported, never changed here)"
        elif not self._state_known:
            rep["outcome"] = "skipped_unknown_state"; rep["state_uncertain"] = True
            rep["note"] += "; the application state after the last action is unknown, so an inverse action is not safe"
        else:
            vf = (cl.get("verify") or {}); want_storage = bool(vf.get("storage")) and self.storage_probe is not None
            mid = self.storage_probe("after-case") if want_storage else None
            ok_all = True
            for st in cl["steps"]:
                try:
                    ok, r = self._cleanup_step(st)
                except EngineError:
                    ok, r = False, {"n": st["n"], "status": "observation_failed"}
                rep["performed"].append(r)
                if not ok:
                    ok_all = False; break
            if ok_all and vf.get("texts_present"):
                try:
                    obs, snap = self._look("cleanup verification"); rep["visible"] = "held" if all(t in visible_texts(snap) for t in vf["texts_present"]) else "not_held"
                except EngineError:
                    rep["visible"] = "not_checked"
            rep["restoration_levels"]["visible"] = rep["visible"]
            storage_ok = True
            if want_storage and ok_all:
                post = self.storage_probe("after-cleanup")
                v = verify_storage(getattr(self, "_baseline", None), mid, post, vf["storage"])
                rep["storage"] = v
                rep["restoration_levels"]["account"] = v["account"]["state"]; rep["restoration_levels"]["file"] = v["file"]["state"]; rep["restoration_levels"]["system"] = v["system"]["state"]
                storage_ok = v["account"]["state"] == "predicates_held" and v["file"]["state"] == "no_residual_differences_measured" and not v["unavailable"]
            elif vf.get("storage"):
                storage_ok = False; rep["storage"] = {"account": {"state": "not_measured"}, "file": {"state": "not_measured"}, "system": {"state": "not_measured"}, "unavailable": [{"snapshot": "all", "why": "no storage probe or the steps did not complete"}]}
            ok = ok_all and rep["visible"] != "not_held" and storage_ok
            has_storage = bool(vf.get("storage"))
            verified = ok and has_storage and (rep["visible"] == "held" or not vf.get("texts_present"))
            rep["outcome"] = ("performed_verified_within_measured_levels" if verified else
                              "performed_visible_only_stored_state_not_verified" if (ok_all and not has_storage and rep["visible"] == "held") else
                              "performed_uncertain" if ok_all else "failed_or_incomplete")
            rep["state_uncertain"] = rep["outcome"] != "performed_verified_within_measured_levels"
            rep["restoration_scope"] = "levels with every approved predicate held: " + (", ".join(k for k, val in rep["restoration_levels"].items() if val in ("held", "predicates_held", "no_residual_differences_measured")) or "none") + "; full restoration is not established"
        if (res.get("network") or {}).get("restoration_complete") is False:
            rep["state_uncertain"] = True; rep["restoration_levels"]["system"] = "connectivity_restoration_not_verified"
            rep["note"] += "; the connectivity restoration was not verified"
        if may == "unknown_delivery" and rep.get("outcome") in ("not_needed_by_plan", "not_performed_no_executable_cleanup"):
            rep["state_uncertain"] = True; rep["note"] += "; an action's delivery is unknown, so the stored and device state cannot be verified even where the plan needs no cleanup"
        rep["blocks_dependents"] = bool(rep.get("state_uncertain"))              # an uncertain state is recorded; whether a later case runs depends on ITS verified starting conditions (see _dependent_check)
        return rep

    # -- Phase 16: recovery (classification, late effect, verified re-entry, decisions) --
    def _recovery_valid(self):
        """Identity, ownership and authorization, re-checked before every late-effect poll and every re-entry step. -> (ok, reason)."""
        bad = identity_problems(self.auth, self.identity)
        if bad:
            return False, "identity: " + "; ".join(bad)[:160]
        exp = self.auth.get("expires_at_epoch")
        if exp is not None and self.clock() > float(exp):
            return False, "the authorization has expired"
        want, have = (self.identity or {}).get("serial"), getattr(self.engine, "serial", None)
        if want is not None and have is not None and want != have:
            return False, f"the engine is bound to another device ({have!r} instead of {want!r})"
        if self.ownership_check is not None and not self.ownership_check():
            return False, "device ownership is lost (the run no longer holds the device lock)"
        if self.interrupted:
            return False, "the run was interrupted"
        return True, None

    def _decide(self, res, trigger, cls, options, chosen, result, authority="recovery policy", **refs):
        rec = self.decisions.record(trigger, cls, options, chosen, authority, result, case_id=res["case_id"], **refs)
        res["recovery"]["decisions"].append(rec["seq"])
        return rec

    def _classify_binding_failure(self, res, step, bind, snap):
        cls = RC.classify_binding(bind)
        if cls:
            res["recovery"]["classifications"].append(dict(cls, step=step["n"]))
        try:
            scr = RC.classify_screen((snap["fingerprints"].get("parts") or {}).get("package"), (snap.get("window") or {}).get("kind"), sorted(visible_texts(snap))[:200], self.package, self.policy, self.engine)
        except Exception:
            scr = None
        if scr:
            res["recovery"]["classifications"].append(dict(scr, step=step["n"]))
        self._decide(res, f"binding_{bind.get('status')}", [c for c in (cls, scr) if c] or [{"class": "locator"}], ["heal_or_substitute", "block_case"], "block_case", "the case is blocked; no control is substituted; a better binding needs a new case revision and its approval", step=step["n"])

    def _late_probe_ui(self, step, before_snap):
        act = step["action"]
        fam0, texts0, vp0 = self.m._family(before_snap)[0], visible_texts(before_snap), self._viewport(before_snap)
        tol = set(self.policy["screen_classes"]["tolerated_foreground_packages"])

        def probe():
            if act == "input":
                return "unobservable", {"reason": "typed values are never read back: there is no observable effect predicate for input"}
            obs, snap = self._look("late-effect observation (read-only)", capture=False)
            pkg_now = (snap["fingerprints"].get("parts") or {}).get("package")
            if pkg_now and pkg_now != self.package and pkg_now not in tol:
                return "ambiguous", {"foreground": pkg_now}
            fam, texts = self.m._family(snap)[0], visible_texts(snap)
            if fam != fam0 or texts != texts0 or (act == "scroll" and self._viewport(snap) != vp0):
                return "effect", {"family_changed": fam != fam0, "texts_added": len(texts - texts0), "texts_removed": len(texts0 - texts), "family_now": fam}
            return "no_effect", {}
        return probe

    def _late_effect(self, res, step, st, probe):
        blk = RC.recovery_block(self.auth).get("late_effect") or {}
        bind = getattr(self.engine, "set_call_deadline", None)
        self._late_deadline = True                                    # while set, the one reconnect-and-retry of a failed read is never used: it would run outside the window
        try:
            out = RC.observe_late_effect(probe, self._recovery_valid, self.policy, clock=self.clock, sleep=self._sleep, window_s=blk.get("window_s"), interval_s=blk.get("interval_s"), bind_deadline=bind)
        finally:
            self._late_deadline = False
        st["late_effect"] = out
        res["recovery"]["late_effect"] = {"step": step["n"], "result": out["result"], "polls": len(out["polls"]), "elapsed_s": out["elapsed_s"], "reason": out["reason"],
                                          "calls_bounded_by_deadline": out["calls_bounded_by_deadline"], "overrun_s": out["overrun_s"]}
        if out["overrun_s"] or not out["calls_bounded_by_deadline"]:
            res["notes"].append(f"late-effect window: {'an observation call overran the window by ' + str(out['overrun_s']) + ' s and was not counted as an in-window observation' if out['overrun_s'] else 'no overrun measured'}; "
                                f"{'engine calls were timed out at the remaining window' if out['calls_bounded_by_deadline'] else 'this engine cannot bound its calls by the window: a slow call can only be classified after it returns'}")
        self._decide(res, "unknown_delivery", {"class": "late_effect_observation"}, ["no_observation", "read_only_late_effect_observation"], "read_only_late_effect_observation", out["result"], step=step["n"], polls=len(out["polls"]))
        res["notes"].append(f"late-effect observation after the unknown delivery of step {step['n']}: {out['result']} (read-only; the action is not repeated; neither delivery nor absence of persistent changes is established)")
        return out

    def _after_unknown(self, res, step, st, before_snap, err):
        cls = RC.classify_dispatch_error(err, self.policy)
        cls["scope"] = RC.scope_of(str(err), self.policy, self.engine, step["action"])
        res["recovery"]["classifications"].append(dict(cls, step=step["n"]))
        self._decide(res, "dispatch_error", cls, ["resend", "record_and_observe"], "record_and_observe (never resend)", "unknown_delivery kept", step=step["n"])
        if self.interrupted:
            return
        self._late_effect(res, step, st, self._late_probe_ui(step, before_snap))

    def _after_unknown_guarded(self, res, step, st):
        act, prm = step["action"], step.get("params") or {}
        cls = {"class": "unknown_delivery", "delivery": "unknown_delivery", "error_kind": "engine", "scope": "unknown"}
        res["recovery"]["classifications"].append(dict(cls, step=step["n"]))
        self._decide(res, "guarded_operation_failed", cls, ["resend", "record_and_observe"], "record_and_observe (never resend)", "unknown_delivery kept", step=step["n"])
        if act == "permission_set" and self.guarded_exec is not None:
            perm, target = prm["permission"], ("granted" if prm["action"] == "grant" else "denied")
            before = (self._perm_start.get(perm) or {}).get("grant_state")

            def probe():
                row = self._permission_row(perm)
                if row is None:
                    raise EngineError("the permission state could not be read")
                now = row.get("grant_state")
                if before is None:
                    return "ambiguous", {"reason": "the state before the operation was not measured"}
                if now == before:
                    return "no_effect", {}
                return ("effect", {"grant_state_now": now}) if now == target else ("ambiguous", {"grant_state_now": now})
        else:
            probe = lambda: ("unobservable", {"reason": f"no observable effect predicate for {act}"})
        self._late_effect(res, step, st, probe)

    REENTRY_TRIGGERS = ("unknown_delivery", "observation_failed_after_delivery", "observation_failed_before_step", "control_binding_", "start_state_not_reached", "scroll_stalled", "scroll_outcome_unknown")

    def _next_start_family(self):
        for p in (self._next_spec or {}).get("preconditions") or []:
            if p.get("type") == "screen_family":
                return p.get("family")
        return None

    VERIFYING_PRECONDITIONS = ("screen_family", "screen_texts", "storage_keys_absent", "storage_file_has_no_keys")

    def _prior_unresolved_gate(self, spec, res):
        """Earlier runs left an action of this case (or of a case it depends on) with unknown delivery or an unresolved intent. The case never runs on the assumption that nothing
        happened: it needs, per earlier action, an explicit decision in the run authorization, and a `preconditions_reestablished` decision counts only when the case verifies a condition
        relevant to the earlier possible effect (`RC.prior_gate`); `reviewed_accept` needs a named reviewer and a reason and keeps the uncertainty in the result.
        Returns True when the case was blocked (res is finished)."""
        cid = spec["plan"]["case_id"]
        g = RC.prior_gate(self.prior_unresolved, cid, spec, {x["plan"]["case_id"]: x for x in self.specs}, RC.recovery_block(self.auth))
        if not g["related"]:
            return False
        if g["missing"] or g["insufficient"]:
            why = [f"run {u['run_id']} left the action {u['key']} as {u['status']} (run {u['run_state']}); the application state after it is not established and nothing is replayed or assumed" for u in g["missing"]]
            for u, cls, need in g["insufficient"]:
                why.append(f"run {u['run_id']}, action {u['key']} ({u['status']}): the decision preconditions_reestablished is not enough for an earlier effect of class {cls}; it needs {need}, or a reviewed_accept decision that keeps the uncertainty")
            self._finish(res, "blocked", None, "prior_unresolved_action", why)
            self._decide(res, "prior_unresolved", {"class": "earlier_unknown_delivery"}, ["run_case", "block_case"], "block_case", "blocked: no explicit, relevant decision for the earlier unresolved action", runs=sorted({u["run_id"] for u in g["missing"]} | {x[0]["run_id"] for x in g["insufficient"]}))
            res["persistent_changes_may_remain"] = "unknown_delivery"
            res["cleanup"] = {"outcome": "not_needed_no_action_delivered", "blocks_dependents": False, "restoration_scope": "not_established"}      # this run sent nothing: unrelated cases are not affected
            return True
        for u, d, cls, verified in g["accepted"]:
            how = (f"; the case verifies {', '.join(verified)} (relevant to a {cls} effect); effects outside that predicate stay uncertain") if verified else "; no condition was verified for it"
            res["qualifications"].append(f"an earlier action of this case is unresolved (run {u['run_id']}, {u['key']}, {u['status']}, effect class {cls}); decision {d['decision']}"
                                         + (f" by {d['reviewed_by']}" if d.get("reviewed_by") else "") + how + ": the earlier effect is neither established nor excluded")
            self._decide(res, "prior_unresolved", {"class": "earlier_unknown_delivery"}, ["run_case", "block_case"], "run_case", f"run under decision {d['decision']}", authority="run authorization recovery.prior_unresolved", runs=[u["run_id"]])
            if cls in ("persistent", "unknown"):
                res["persistent_changes_may_remain"] = "unknown_delivery"
        return False

    def _maybe_reentry(self, spec, res):
        """Detection and recording are the default. A re-entry route runs only when the run authorization lists it for this case; Back, application activation (activate_app) and launch are never assumed harmless."""
        if res.get("interrupted") or res["outcome"] not in ("blocked", "inconclusive") or self.engine.__class__.__name__ == "UIEngine":
            return
        reason = str(res.get("block_reason") or "")
        if not any(reason.startswith(t) for t in self.REENTRY_TRIGGERS):
            return
        cid = spec["plan"]["case_id"]
        routes = RC.routes_for(self.auth, cid)
        if not routes:
            self._decide(res, reason, {"class": "position_uncertain"}, ["record_only", "authorized_reentry_route"], "record_only", "no re-entry route is authorized for this case: nothing was sent", authority="run authorization (no recovery.reentry route)")
            return
        route = routes[0]
        pkg = self.package
        perform = {"back": lambda: self.engine.back(), "activate_app": lambda: self.engine.activate(pkg)}
        if self.guarded_exec is not None and f"launch:{pkg}" in set(self.auth.get("operation_tokens") or []):
            def launch():
                rec_ = self.guarded_exec("launch", {})
                if rec_["outcome"] != "ok":
                    raise EngineError(f"launch did not complete ({rec_['outcome']})")
            perform["launch"] = launch

        def observe():
            obs, snap = self._look("re-entry observation")
            return self.m._family(snap)[0], (snap["fingerprints"].get("parts") or {}).get("package")
        ctx = {"case_id": cid, "package": pkg, "policy": self.policy, "ledger": self.ledger, "budgets": self.budgets, "decisions": self.decisions, "valid": self._recovery_valid, "observe": observe,
               "perform": perform, "expected_family": route.get("expected_family") or self._next_start_family(), "trigger": reason}
        try:
            out = RC.run_reentry(route, ctx)
        except BaseException as e:                                          # an interrupted re-entry step: keep the route record, mark the run interrupted, never repeat the step
            res["recovery"]["reentry"] = getattr(e, "reentry", None) or {"route_id": route["route_id"], "outcome": "reentry_interrupted", "steps": []}
            res["interrupted"] = True
            res["notes"].append(f"re-entry route {route['route_id']} was interrupted ({e.__class__.__name__}); the step is recorded as unknown delivery and is not repeated")
            self._state_known = False
            if isinstance(e, KeyboardInterrupt) or e.__class__.__name__ == "Cancelled":
                self.interrupted = True
                return
            raise
        res["recovery"]["reentry"] = out
        res["notes"].append(f"re-entry route {route['route_id']}: {out['outcome']} (a screen was reached or not; account, storage, server and session state are not established; the uncertainty of the case is unchanged)")
        self._state_known = False

    def recovery_summary(self):
        les, cls, reent, rk = collections.Counter(), collections.Counter(), [], collections.Counter()
        for r in self.results:
            rc = r.get("recovery") or {}
            if rc.get("late_effect"):
                les[rc["late_effect"]["result"]] += 1
            for c in rc.get("classifications") or []:
                cls[c.get("class")] += 1
            if rc.get("reentry"):
                reent.append({"case_id": r["case_id"], "route_id": rc["reentry"]["route_id"], "outcome": rc["reentry"]["outcome"], "steps": [s["action"] + ":" + s.get("delivery", "?") for s in rc["reentry"]["steps"]]})
                for st_ in rc["reentry"]["steps"]:
                    if st_.get("delivery") == "delivered":
                        rk[st_["action"]] += 1
        tim = [x for x in RC.read_jsonl(self.timing.path) if "op" in x]
        return {"policy_schema": self.policy["schema"], "ledger": {"by_status_and_kind": self.ledger.counts(), "unresolved_found_on_open_reclassified_unknown": list(self.ledger.resumed), "replays_refused": list(self.ledger.refusals)},
                "budgets": self.budgets.snapshot(), "decisions_recorded": self.decisions.n, "classifications": dict(sorted(cls.items(), key=lambda x: str(x[0]))), "late_effects": dict(les), "reentry": reent, "reentry_actions_by_kind": dict(rk),
                "transport_timing": {"calls": len(tim), "failed": sum(1 for x in tim if not x["ok"]), "max_s": max([x["duration_s"] for x in tim] or [0]), "stall_suspected": sum(1 for x in tim if x.get("stall_suspected")),
                                     "note": "structural timing only; a long call is recorded as suspected, no cause is established"}}

    def _guarded_dispatch(self, step, op, gargs):
        """A state-changing guarded operation, with its dispatch intent recorded BEFORE the call and its delivery state after (ok = delivered, refused = proven not dispatched, anything else = unknown)."""
        key = self._next_key(step)
        att = self.ledger.begin(key, step["action"], reverified=self._reverified, extra_attempts=self._extra_attempts)
        t0 = self.clock()
        try:
            rec = self.guarded_exec(op, gargs)
        except BaseException as e:
            att.from_exception(e)
            self.timing.record(f"guarded:{op}", False, self.clock() - t0, e.__class__.__name__)
            raise
        self.timing.record(f"guarded:{op}", rec["outcome"] == "ok", self.clock() - t0, None if rec["outcome"] == "ok" else str(rec["outcome"]))
        if rec["outcome"] == "ok":
            att.delivered()
        elif rec["outcome"] == "refused":
            att.not_dispatched("the operation refused before any change")
        else:
            att.unknown(f"the operation ended with outcome {rec['outcome']}")
        return rec

    def run_case(self, spec):
        res = self._result(spec)
        why = authorize(spec, self.auth, self.identity.get("serial"), self.identity, self.environ, policy=self.policy)
        if why:
            self._finish(res, "blocked", None, "not_authorized_or_prerequisite_missing", why)
            res["cleanup"] = {"outcome": "not_needed_no_action_delivered", "blocks_dependents": False}
            return res
        self._case_id = spec["plan"]["case_id"]; self._ord = collections.Counter(); self._reverified, self._extra_attempts = False, 0
        blocked = self._prior_unresolved_gate(spec, res)
        if blocked:
            return res
        prior = self.ledger.case_effects(self._case_id)
        if prior:                                                           # a resumed run (or a repeated case): delivered, unknown or unresolved actions are never started over
            self._finish(res, "blocked", None, "replay_refused_prior_delivery_state", [f"the delivery ledger of this run shows {len(prior)} delivered, unknown or unresolved action(s) of this case; nothing is replayed and the case is not started again"])
            self._decide(res, "case_restart", {"class": "prior_delivery_state"}, ["restart_case", "refuse"], "refuse", "refused: prior delivery state", keys=prior[:6])
            res["persistent_changes_may_remain"] = "unknown_delivery"
            res["cleanup"] = {"outcome": "not_performed_prior_delivery_state", "blocks_dependents": True, "restoration_scope": "not_established"}
            self.uncertain = f"{spec['id']}: prior delivery state in the ledger; the application state is not established"
            return res
        need_base = bool(self.storage_probe) and bool((spec["cleanup"].get("verify") or {}).get("storage") or any(p["type"] in ("storage_keys_absent", "storage_file_has_no_keys") for p in spec["preconditions"]))
        self._baseline = self._probe("before-case") if need_base else None          # the stored-state baseline BEFORE the first action
        self._perm_start = {}
        try:
            self._attempt(spec, res)
            retry = (self.auth.get("retry") or {})
            if (res["outcome"] == "blocked" and res["cause"] == "infrastructure" and res["persistent_changes_may_remain"] == "no_action_delivered" and int(retry.get("infrastructure_retry") or 0) >= 1 and not self.ledger.case_effects(spec["plan"]["case_id"])
                    and any(x.get("case_id") == spec["plan"]["case_id"] and str(x.get("evidence") or "").strip() for x in retry.get("safe_reentry") or [])):
                first = {"reason": res["block_reason"], "evidence": [e for e in res["cause_evidence"]][:1]}
                ev = [x for x in retry["safe_reentry"] if x.get("case_id") == spec["plan"]["case_id"]][0]["evidence"]
                res = self._result(spec)
                res["retry"] = {"attempt": 2, "of": 2, "first_failure": first, "authorization_evidence_for_safe_reentry": ev, "meaning": "one bounded infrastructure retry where the authorization states evidence that re-entry is safe; the starting state is verified again before any action; no delivered or unknown-delivery action is replayed"}
                self._reverified, self._extra_attempts = True, max(1, int(RC.recovery_block(self.auth).get("action_attempts_after_not_dispatched", 0)))      # the start state is re-verified by the attempt; only an action proven not dispatched may be attempted again
                self._ord = collections.Counter()
                self._attempt(spec, res)
        except (KeyboardInterrupt, Exception) as e:                          # cancellation or an unexpected error: preserve what happened, never replay
            if not isinstance(e, KeyboardInterrupt) and e.__class__.__name__ != "Cancelled":
                res["notes"].append(f"unexpected {e.__class__.__name__}: {self._safe(e)[:120]}")
            res["persistent_changes_may_remain"] = self._persist_flag(spec, res)
            self._finish(res, "inconclusive", "infrastructure" if (isinstance(e, KeyboardInterrupt) or e.__class__.__name__ == "Cancelled") else "unclassified", "execution_incomplete", ["the run was interrupted or failed unexpectedly; partial evidence is preserved"])
            res["interrupted"] = True; self.interrupted = isinstance(e, KeyboardInterrupt) or e.__class__.__name__ == "Cancelled"
        res["persistent_changes_may_remain"] = self._persist_flag(spec, res)
        res["cleanup"] = self._cleanup(spec, res, self.auth)
        if self._perm_start and self.guarded_exec is not None:
            pr = {}
            for perm, start in sorted(self._perm_start.items()):
                end = self._permission_row(perm); d = permission_differences(start, end)
                pr[perm] = {"at_case_start": start, "at_case_end": end, "differences": d,
                            "grant_state_restored": {"equal": True, "different": False}.get(d["grant_state"]["result"]), "flags_restored": {"equal": True, "different": False}.get(d["flags"]["result"]), "appop_restored": {"equal": True, "different": False}.get(d["appop_mode"]["result"])}
                if pr[perm]["grant_state_restored"] is not True:
                    self.uncertain = f"{spec['id']}: the grant state of {perm} was not verified as restored"
            res["permission_restoration"] = pr
            res["cleanup"].setdefault("restoration_levels", {}).update({"permission_grant_state": ("restored" if all(v["grant_state_restored"] is True and k in self._perm_changed for k, v in pr.items()) else "unchanged_by_this_run_nothing_to_restore" if all(v["grant_state_restored"] is True and k not in self._perm_changed for k, v in pr.items()) else "restored" if all(v["grant_state_restored"] is True for v in pr.values()) else "not_restored_or_not_measured"),
                                                                       "permission_flags": "equal" if all(v["flags_restored"] is True for v in pr.values()) else "different_or_not_measured", "permission_appop": "equal" if all(v["appop_restored"] is True for v in pr.values()) else "different_or_not_measured"})
        apply_permission_cleanup(res)
        self._maybe_reentry(spec, res)
        if res["cleanup"]["blocks_dependents"]:
            self.uncertain = (self.uncertain + "; " if self.uncertain and spec["id"] in self.uncertain else "") + f"{spec['id']}: {res['cleanup']['outcome']}"
        return res

    def _probe(self, label):
        try:
            data = self.storage_probe(label)
        except Exception as e:
            return {"error": f"{e.__class__.__name__}: {str(e)[:120]}", "completeness": "unavailable", "keys": [], "entries": [], "counts": {}}
        return data if isinstance(data, dict) and ("keys" in data or "error" in data) else {"error": "the probe returned no summary", "completeness": "unavailable", "keys": [], "entries": [], "counts": {}}

    def run_all(self):
        bad = [] if self.identity.get("no_device_contact") else identity_problems(self.auth, self.identity)       # a gate-only run (every case blocked by an earlier unresolved action) verified nothing and touches nothing
        self.chain = chain_report(self.specs)
        for idx, spec in enumerate(self.specs):
            if bad:
                res = self._result(spec); self._finish(res, "blocked", None, "identity_mismatch", bad); res["cleanup"] = {"outcome": "not_needed_no_action_delivered", "blocks_dependents": False}
            elif self.interrupted:
                res = self._result(spec); self._finish(res, "blocked", None, "suite_interrupted_before_start", ["an earlier case was interrupted"]); res["cleanup"] = {"outcome": "not_needed_no_action_delivered", "blocks_dependents": False}
            elif idx > 0 and self.chain[idx - 1]["status"] == "contradicted":
                res = self._result(spec); self._finish(res, "blocked", None, "execution_order_contradicted", [f"the previous case is expected to end on screen family {self.chain[idx - 1]['end_family_expected']} but this case requires {self.chain[idx - 1]['start_family_required']}; no step is inserted or altered"])
                res["cleanup"] = {"outcome": "not_needed_no_action_delivered", "blocks_dependents": False}
            else:
                self._next_spec = self.specs[idx + 1] if idx + 1 < len(self.specs) else None
                res = self.run_case(spec)
            self.results.append(res)
            self.run.append_jsonl("exec/results.jsonl", res)
        return self.results


# ---- summary, report, privacy, repeatability ------------------------------------------------------------------------------------------
def summarize(results):
    suite = [r for r in results if not r.get("negative_control")]
    nc = [r for r in results if r.get("negative_control")]
    s = {"suite": {"cases": len(suite), "by_outcome": dict(collections.Counter(r["outcome"] for r in suite)), "by_cause_of_non_pass": dict(collections.Counter(r["cause"] or "none" for r in suite if r["outcome"] != "pass")),
                   "observation_only": sum(1 for r in suite if r["observation_only"])},
         "negative_controls": {"count": len(nc), "results": [{"spec_id": r["spec_id"], "of": r["negative_control"]["of"], "perturbation": r["negative_control"]["perturbation"], "expected": r["negative_control"]["expected_result"], "outcome": r["outcome"]} for r in nc],
                               "note": "deliberate failures of faulty twins; they are not application failures and are not part of the suite pass rate"}}
    base = {r["spec_id"]: r for r in suite}
    for x in s["negative_controls"]["results"]:
        b = base.get(x["of"])
        x["base_outcome"] = b["outcome"] if b else "not_in_this_run"
        x["sensitivity"] = "demonstrated" if (b and b["outcome"] == "pass" and x["outcome"] == x["expected"]) else "not_demonstrated"
    return s


def render_report(results, summary, header):
    L = ["# QA execution report", "", header, "", f"Suite cases: {summary['suite']['cases']}; outcomes: {json.dumps(summary['suite']['by_outcome'], sort_keys=True)}; causes of non-pass: {json.dumps(summary['suite']['by_cause_of_non_pass'], sort_keys=True)}.",
         "A pass means the verified steps ran and the assertions held at observation time; it is not a statement about correctness beyond the assertion's own authority (a regression baseline is not a specification). An observation-only case never passes or fails.", ""]
    for r in results:
        if r.get("negative_control"):
            continue
        L += [f"## {r['spec_id']}: {r['outcome']}" + (f" (cause: {r['cause']})" if r["cause"] else ""), f"- case {r['case_id']} revision {r['case_sha256'][:12]}; mode {r['mode']}" + (f"; {r['block_reason']}" if r["block_reason"] else ""),
              f"- steps attempted {r['steps_attempted']}, completed {r['steps_completed']}, last completed {r['last_completed_step']}; persistent changes may remain: {r['persistent_changes_may_remain']}",
              f"- assertions: " + (", ".join(f"{a['id'].split('-X')[-1]}={a['result']} [{a['authority']}]" for a in r["assertions"]) or "none"),
              f"- cleanup: {(r['cleanup'] or {}).get('outcome')}; scope: {(r['cleanup'] or {}).get('restoration_scope', 'not established')}"]
        pdm = ((r["cleanup"] or {}).get("permission_dimensions") or {})
        if pdm:
            L.append("- permission dimensions (measured at case start and end): " + ", ".join(f"{k} {v['state']}" for k, v in pdm["dimensions"].items()) + "; not established: " + "; ".join(pdm["not_established"]))
        rcv = r.get("recovery") or {}
        if rcv.get("late_effect") or rcv.get("reentry"):
            L.append("- recovery: " + "; ".join(x for x in (("late effect " + rcv["late_effect"]["result"]) if rcv.get("late_effect") else "", ("re-entry " + rcv["reentry"]["outcome"]) if rcv.get("reentry") else "") if x) + " (the delivery state of the action stays as recorded; nothing was replayed)")
        L += [f"- final state verified: {r['final_state']['verified']}", ""]
    nc = summary["negative_controls"]
    if nc["count"]:
        L += ["## Negative controls (kept apart from the suite)"] + [f"- {x['spec_id']}: outcome {x['outcome']} (expected {x['expected']}), base {x['base_outcome']}, sensitivity {x['sensitivity']}" for x in nc["results"]] + [""]
    return "\n".join(L) + "\n"


def scan_outputs(run_path, secret_values):
    """Scan every DERIVED file (not the raw evidence directories) for the resolved private values. -> {relative file: count}; values are never returned."""
    hits, vs = {}, [v for v in secret_values if v]
    for dp, dn, fn in os.walk(run_path):
        rel = os.path.relpath(dp, run_path)
        if rel.split(os.sep)[0] in RAW_DIRS:
            dn[:] = []; continue
        for f in fn:
            p = os.path.join(dp, f)
            try:
                t = open(p, encoding="utf-8", errors="ignore").read()
            except OSError:
                continue
            c = sum(1 for v in vs if v in t)
            if c:
                hits[os.path.relpath(p, run_path)] = c
    return hits


def finish_run(runner, run, auth, spec_header):
    results = runner.results
    summary = summarize(results)
    hits = scan_outputs(run.path, runner.used_secrets)
    summary["privacy"] = {"derived_files_with_private_values": hits, "scan": "heuristic over derived files; raw captures, hierarchy and screenshots are sensitive source evidence and are not scanned or shared"}
    summary["identity"] = {k: runner.identity.get(k) for k in ("serial", "package", "apk_sha256", "version_name", "version_code")}
    summary["authorization"] = {"authorized_by": auth.get("authorized_by"), "run_label": auth.get("run_label"), "spec_hashes": sorted({r["spec_sha256"] for r in results}), "data_binding_names": sorted((auth.get("data_bindings") or {}))}
    summary["interrupted"] = runner.interrupted
    summary["observation_retries"] = list(getattr(runner, "retry_events", []))
    gest = actions = 0
    for r in results:
        for st in r.get("steps") or []:
            if st.get("delivery") == "delivered":
                actions += 1
                if st.get("action") in GESTURES:
                    gest += max(1, len((st.get("scroll") or {}).get("attempts") or [])) if st.get("action") == "scroll" else 1
    summary["delivery_counts"] = {"actions_delivered": actions, "gestures_delivered": gest, "note": "delivered actions and gestures are counted apart from run attempts and from preparation checks"}
    summary["delivery_counts"]["actions_by_kind"] = RC.actions_by_kind(results)
    summary["recovery"] = runner.recovery_summary() if hasattr(runner, "recovery_summary") else None
    summary["chain"] = runner.chain
    summary["uncertain_state_at_end"] = runner.uncertain
    run.write_json("exec/summary.json", summary)
    with open(run.p("report.md"), "w") as fh:
        fh.write(render_report(results, summary, f"Run {run.run_id}; spec set {spec_header['plan']['test_cases_sha256'][:12]}; authorized by {auth.get('authorized_by')}"))
    if runner.sensitive_inputs:
        run.update_manifest(sensitive_evidence={"credentials_entered": True, "note": "raw captures, hierarchy and screenshots may show entered values: sensitive source evidence"})
    return summary


def compare_runs(run_dirs):
    """Repeatability across SEPARATELY authorized runs: only runs with equivalent identity, spec hash and data bindings are compared. A repeat is not a retry; agreement is not proof of absence of flakiness."""
    runs = []
    for d in run_dirs:
        s = json.load(open(os.path.join(d, "exec", "summary.json")))
        res = [json.loads(l) for l in open(os.path.join(d, "exec", "results.jsonl")) if l.strip()]
        runs.append({"dir": os.path.basename(d.rstrip("/")), "identity": s["identity"], "binds": s["authorization"]["data_binding_names"], "results": {r["spec_id"]: r for r in res}})
    ncs = [(r["dir"], x) for r in runs for x in r["results"].values() if x.get("negative_control")]
    for r in runs:
        r["results"] = {k: v for k, v in r["results"].items() if not v.get("negative_control")}
    out = {"runs": [r["dir"] for r in runs], "cases": {}, "equivalent_identity": len({json.dumps(r["identity"], sort_keys=True) for r in runs}) == 1 and len({tuple(r["binds"]) for r in runs}) == 1}
    ids = sorted(set().union(*[set(r["results"]) for r in runs])) if runs else []
    for i in ids:
        rs = [r["results"].get(i) for r in runs]
        if any(x is None for x in rs):
            out["cases"][i] = {"assessment": "not_comparable: missing from a run"}; continue
        if len({x["spec_sha256"] for x in rs}) != 1 or not out["equivalent_identity"]:
            out["cases"][i] = {"assessment": "not_comparable: spec, device, build or data bindings differ"}; continue
        sig = lambda x: (x["outcome"], x["cause"], tuple((a["id"], a["result"]) for a in x["assertions"]), x["steps_completed"])
        same = len({sig(x) for x in rs}) == 1
        out["cases"][i] = {"outcomes": [x["outcome"] for x in rs], "causes": [x["cause"] for x in rs],
                           "assessment": (f"consistent in {len(rs)} runs: not proof of absence of flakiness" if same else "inconsistent across runs: flaky candidate (the cause category of each run is kept)")}
    allbase = {k: v for r in runs for k, v in r["results"].items()}
    out["negative_control_pairs"] = [{"run": d, "spec_id": x["spec_id"], "of": x["negative_control"]["of"], "perturbation": x["negative_control"]["perturbation"], "expected": x["negative_control"]["expected_result"], "outcome": x["outcome"],
                                      "base_outcome": (allbase.get(x["negative_control"]["of"]) or {}).get("outcome", "not_in_these_runs"),
                                      "sensitivity": "demonstrated" if ((allbase.get(x["negative_control"]["of"]) or {}).get("outcome") == "pass" and x["outcome"] == x["negative_control"]["expected_result"]) else "not_demonstrated"} for d, x in ncs]
    out["meaning"] = "repeat runs under equivalent verified preconditions; independent of any cause category; negative-control twins are paired with their base results and never counted as suite results"
    return out


def _sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for b in iter(lambda: fh.read(65536), b""):
            h.update(b)
    return h.hexdigest()


def rederive_run(run_path, out_dir):
    """Corrected DERIVED reports for an existing, sealed qa run, written to a NEW directory. The original files are only read (their hashes are recorded before and after); nothing of the original is rewritten, and no screenshot or UI evidence is created.
    Applies the same pure functions as the live runner: the per-dimension permission cleanup report and the execution provenance (from the record: captures, actions, step kinds)."""
    if os.path.exists(out_dir):
        raise ValueError("the output directory must be new")
    src = {n: os.path.join(run_path, n) for n in ("manifest.json", "exec/results.jsonl", "exec/summary.json", "report.md", "integrity.json")}
    missing = [n for n, p in src.items() if not os.path.isfile(p)]
    if missing:
        raise ValueError(f"not a sealed qa run directory (missing {missing})")
    before = {n: _sha(p) for n, p in src.items()}
    man = json.load(open(src["manifest.json"]))
    results = [json.loads(l) for l in open(src["exec/results.jsonl"]) if l.strip()]
    old_cleanup = [{"spec_id": r["spec_id"], "outcome": (r.get("cleanup") or {}).get("outcome"), "state_uncertain": (r.get("cleanup") or {}).get("state_uncertain"), "restoration_levels": (r.get("cleanup") or {}).get("restoration_levels")} for r in results]
    new = []
    for r in results:
        r2 = json.loads(json.dumps(r)); apply_permission_cleanup(r2); new.append(r2)
    cap_dir, act = os.path.join(run_path, "captures"), os.path.join(run_path, "actions", "actions.jsonl")
    ncap = len([n for n in os.listdir(cap_dir)]) if os.path.isdir(cap_dir) else 0
    nact = sum(1 for l in open(act) if l.strip()) if os.path.isfile(act) else 0
    op_steps = all(st.get("action") in ("permission_inspect", "permission_set") for r in results for st in (r.get("steps") or []))
    no_ui = ncap == 0 and nact == 0 and op_steps and all("operation-only" in ((r.get("final_state") or {}).get("note") or "") for r in results)
    prov = execution_provenance(man.get("engine"), [{"ui_free": True} if no_ui else {}] * max(1, len(results)), [] if no_ui else [man.get("engine")], new)
    prov.update({"derived_from_record": True, "mode_basis": ({"captures": ncap, "actions_records": nact, "all_steps_are_permission_operations": op_steps, "final_state_notes": "operation-only"} if no_ui else "UI evidence is present or the record does not show an operation-only run: the original claim is kept"),
                 "original_manifest_engine_field": man.get("engine"), "note": "the original manifest was written by a version that recorded the configured engine name only; this block is derived from the preserved record"})
    summary = summarize(new)
    os.makedirs(out_dir)
    def w(name, text):
        with open(os.path.join(out_dir, name), "w") as fh:
            fh.write(text)
    w("results.corrected.jsonl", "".join(json.dumps(r, sort_keys=True) + "\n" for r in new))
    w("summary.corrected.json", json.dumps(summary, indent=1, sort_keys=True) + "\n")
    w("provenance.corrected.json", json.dumps(prov, indent=1, sort_keys=True) + "\n")
    w("report.corrected.md", render_report(new, summary, f"Run {man.get('run_id')} (corrected derived report; the sealed original is unchanged)"))
    after = {n: _sha(p) for n, p in src.items()}
    chg = [{"spec_id": o["spec_id"], "was": {k: o[k] for k in ("outcome", "state_uncertain")}, "now": {"outcome": n["cleanup"].get("outcome"), "state_uncertain": n["cleanup"].get("state_uncertain")}} for o, n in zip(old_cleanup, new)]
    note = ["# Correction note", "", f"Source run: `{os.path.basename(run_path.rstrip('/'))}` (sealed; not modified: every source hash below is identical before and after).", "",
            "Inaccurate fields in the original, preserved as they are:",
            f"- manifest `engine` = `{man.get('engine')}`: it records the configured engine name; the record shows " + ("no UI session (captures: %d, action records: %d, only permission operations)" % (ncap, nact) if no_ui else "UI evidence") + ".",
            "- cleanup outcome and level fields: " + json.dumps(chg, sort_keys=True), "",
            "Derived replacements are in `results.corrected.jsonl`, `report.corrected.md`, `summary.corrected.json` and `provenance.corrected.json`. They contain no screenshot or UI evidence. Permission equality is not restoration of the application or the system.", "",
            "Source hashes (sha256), before and after this derivation:"]
    note += [f"- {n}: {before[n]} / {after[n]} ({'unchanged' if before[n] == after[n] else 'CHANGED'})" for n in before]
    w("CORRECTION-NOTE.md", "\n".join(note) + "\n")
    PV.restrict(out_dir)
    return {"out": out_dir, "source_unchanged": before == after, "provenance": prov, "cleanup_changes": chg}
