"""Phase 8: recorded workflows (`me.workflow/1`), authentication-gate detection, replay comparison, a replay plan and redacted evidence export.
Offline: everything here reads the files of a finished (usually agent-led) run and writes new files; it never touches a device and never modifies a run.

A workflow is an evidence-backed sequence that Claude chose and ME recorded: ordered steps (the performed actions of the run, in order, state-connected),
preconditions (the first screen and the declared authentication state), transitions and postconditions (what must be visible at the end). Every claim that
the tool can check is checked against the run's files: a postcondition text must be visible in the final state's hierarchy, a declared authentication state
needs evidence texts that are visible, the steps must connect state to state. What cannot be checked is stored as declared by Claude and marked so.
Credentials are never part of a record: typed account values are replaced by their source reference; redaction is applied to the record and to exports.
Replay is not automated: Claude repeats the steps in a new run (the agent-led service), and `compare` judges that run against the record."""
import glob, hashlib, json, os, re, time
import xml.etree.ElementTree as ET

import me_redact as R

SCHEMA = "me.workflow/1"
KINDS = ("login", "logout", "registration", "password_reset", "session_expiry", "auth_failure", "business_flow", "navigation_gate")
AUTH_KINDS = ("login", "logout", "registration", "password_reset", "session_expiry", "auth_failure")
AUTH_STATES = ("anonymous", "authenticated", "expired", "failed", "unknown")
SYNTHETIC_RE = re.compile(r"ME[-_ ][A-Za-z0-9 ._-]{0,36}")
STEP_TYPES = ("tap", "input", "scroll", "back")

SIGNALS = (
    ("login_form", None),                     # computed from fields, see classify_state
    ("registration_form", re.compile(r"(?i)\b(sign ?up|register|create (an )?account)\b")),
    ("password_reset", re.compile(r"(?i)\b(forgot (your )?password|reset (your )?password|send reset)")),
    ("logout_control", re.compile(r"(?i)\b(log ?out|sign ?out)\b")),
    ("authenticated_marker", re.compile(r"(?i)\b(welcome back|signed in as|logged in as|you are logged in|my account)\b")),
    ("auth_error", re.compile(r"(?i)\b(invalid (e-?mail|credentials|password|username|login)|incorrect (password|e-?mail)|wrong password|login failed|authentication failed|unauthori[sz]ed)\b")),
    ("session_expired", re.compile(r"(?i)\b(session (has )?(expired|timed out)|please (log|sign) in again|sign(ed)? in again|token expired)\b")),
    ("gate_message", re.compile(r"(?i)\b(please (log|sign) in( to continue)?|login required|sign in to continue|you must be (logged|signed) in)\b")),
)
LOGIN_LABEL_RE = re.compile(r"(?i)\b(log ?in|sign ?in)\b")


class WorkflowError(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def _read(path, default=None):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return default


def run_files(run):
    actions = []
    p = os.path.join(run, "actions", "actions.jsonl")
    if os.path.isfile(p):
        for line in open(p, encoding="utf-8"):
            line = line.strip()
            if line:
                try:
                    actions.append(json.loads(line))
                except ValueError:
                    pass
    return actions


def hierarchy_info(run, rel):
    """-> {"texts": [...], "password": bool, "editable": n, "clickable_labels": [...]} from a stored hierarchy file; None when it cannot be read."""
    if not rel:
        return None
    path = os.path.join(run, rel)
    try:
        root = ET.fromstring(open(path, encoding="utf-8").read())
    except (OSError, ET.ParseError):
        return None
    texts, labels, pw, ed = [], [], False, 0
    for n in root.iter():
        t, d = (n.get("text") or "").strip(), (n.get("content-desc") or "").strip()
        for v in (t, d):
            if v and v not in texts:
                texts.append(v)
        if n.get("password") == "true":
            pw = True
        if (n.get("class") or "").endswith("EditText"):
            ed += 1
        if n.get("clickable") == "true" and (t or d):
            labels.append(t or d)
    return {"texts": texts, "password": pw, "editable": ed, "clickable_labels": labels}


def capture_info(run, capture_id):
    """The screen exactly as captured right after an action (or before it): needed because a revisited state keeps the hierarchy of its FIRST capture, while the text on it
    (a message, a count) may have changed. -> same shape as hierarchy_info plus the capture id, or None."""
    if not capture_id:
        return None
    cap = _read(os.path.join(run, "captures", f"{capture_id}.json"))
    ev = ((cap or {}).get("evidence") or {}).get("hierarchy")
    rel = ev.get("path") if isinstance(ev, dict) else None
    info = hierarchy_info(run, rel)
    return None if info is None else {"capture": capture_id, **info}


def pre_capture_id(transition):
    """The capture taken BEFORE the action. For an action with no screen change the recorder stores the same (after-action) capture as from_capture and to_capture, so the
    capture just before it in the run's sequence is the pre-action screen; otherwise from_capture is it."""
    frm, to = (transition or {}).get("from_capture"), (transition or {}).get("to_capture")
    m = re.fullmatch(r"C(\d+)", frm or "")
    if frm and frm == to and m and int(m.group(1)) > 1:
        return f"C{int(m.group(1)) - 1:0{len(m.group(1))}d}"
    return frm


def transition_for(run, action_id):
    for p in glob.glob(os.path.join(run, "transitions", "T*.json")):
        t = _read(p) or {}
        if (t.get("action") or {}).get("action_id") == action_id:
            return t
    return None


def state_info(run, sid):
    st = _read(os.path.join(run, "states", f"{sid}.json"))
    if not st:
        return None
    info = hierarchy_info(run, st.get("hierarchy")) or {"texts": [], "password": False, "editable": 0, "clickable_labels": []}
    return {"id": sid, "family": st.get("family"), "package": st.get("package"), "activity": st.get("activity"), "screenshot": st.get("screenshot"), "hierarchy": st.get("hierarchy"), **info}


SIGNAL_NAMES = tuple(k for k, _ in SIGNALS) + ("login_label",)


def compile_extra(spec):
    """Extra wording for the signals, supplied from OUTSIDE the code (a JSON file {"gate_message": ["regex", ...], "login_label": [...], ...}): another language, an app's own
    labels. -> {signal: [compiled]}. The built-in rules are generic English; nothing app-specific lives in this module."""
    out = {}
    for k, v in (spec or {}).items():
        if k not in SIGNAL_NAMES:
            raise WorkflowError("usage_error", f"signals: unknown signal {k!r} (known: {', '.join(SIGNAL_NAMES)})")
        if not isinstance(v, list) or not 1 <= len(v) <= 20 or not all(isinstance(x, str) and 1 <= len(x) <= 120 for x in v):
            raise WorkflowError("usage_error", f"signals.{k}: one to twenty patterns of at most 120 characters")
        try:
            out[k] = [re.compile(x, re.I) for x in v]
        except re.error as e:
            raise WorkflowError("usage_error", f"signals.{k}: invalid pattern: {e}")
    return out


def classify_state(info, extra=None):
    """Authentication-related signals of one recorded screen. Inferred from visible text and fields: never a statement about what the app does."""
    extra = extra or {}
    texts = " | ".join(info["texts"])
    out = []
    labels = " | ".join(info["clickable_labels"])
    login_rx = [LOGIN_LABEL_RE] + extra.get("login_label", [])
    if info["password"] and info["editable"] and any(rx.search(labels) or rx.search(texts) for rx in login_rx):
        out.append("login_form")
    for kind, rx in SIGNALS[1:]:
        scope = labels if kind == "logout_control" else texts
        if rx.search(scope) or any(x.search(scope) for x in extra.get(kind, [])):
            out.append(kind)
    return out


def find_gates(run, extra=None):
    """Authentication gates and auth-related screens of a run: per-state signals plus gated navigations (an action whose result is a gate or login screen although the
    control is not itself a login control). All entries are inferred and carry the state ids and texts they rest on."""
    run = os.path.abspath(run)
    states = {}
    for p in sorted(glob.glob(os.path.join(run, "states", "S*.json"))):
        sid = os.path.basename(p)[:-5]
        info = state_info(run, sid)
        if info:
            sig = classify_state(info, extra)
            if sig:
                states[sid] = {"signals": sig, "texts": [t for t in info["texts"] if len(t) <= 80][:12]}
    gates = []
    for a in run_files(run):
        to = a.get("to")
        if not to or to not in states:
            continue
        el = a.get("element") or {}
        label = el.get("label") or el.get("desc") or el.get("text") or ""
        sig = states[to]["signals"]
        if ("gate_message" in sig or "login_form" in sig) and not any(rx.search(label) for rx in [LOGIN_LABEL_RE] + (extra or {}).get("login_label", [])) and a.get("from") != to:
            gates.append({"kind": "gated_navigation", "action": a.get("id"), "control": label, "from_state": a.get("from"), "gate_state": to, "signals": sig,
                          "basis": "inferred: the action led to a screen that asks for authentication although the control is not a login control"})
    return {"schema": "me.auth-gates/1", "run": os.path.basename(run), "states": states, "gates": gates, "coverage": coverage_context(run), "extra_signals_used": sorted((extra or {}).keys()),
            "meaning": "Signals come from visible text and fields of recorded screens (keyword and field rules); they are inferred, may miss gates that use other wording and may over-report. A gate is only shown when a recorded action led to a gate or login screen.",
            "limitations": ["only the screens and actions of this run are considered", "wording in other languages or images without text is not recognised"]}


def coverage_context(run):
    """What the source run covered and left open, with the distinctions kept apart. A workflow or a gate report is evidence about this run, never complete testing."""
    run = os.path.abspath(run)
    c = {"explored": 0, "excluded_by_policy_or_safety": 0, "blocked": 0, "unsupported": 0, "failed_or_unknown_delivery": 0, "pending_untested": 0, "other": 0}
    states = 0
    for p in glob.glob(os.path.join(run, "states", "S*.json")):
        st = _read(p) or {}
        states += 1
        for a in st.get("actions") or []:
            status, outcome = a.get("status"), a.get("outcome")
            if outcome == "unsupported_action":
                c["unsupported"] += 1
            elif status == "done":
                c["explored"] += 1
            elif status == "skipped":
                c["excluded_by_policy_or_safety"] += 1
            elif status == "blocked":
                c["blocked"] += 1
            elif status in ("failed", "unknown_delivery", "in_flight"):
                c["failed_or_unknown_delivery"] += 1
            elif status == "pending":
                c["pending_untested"] += 1
            else:
                c["other"] += 1
    man = _read(os.path.join(run, "manifest.json")) or {}
    return {"states_recorded": states, "candidate_actions": c, "run_status": man.get("status"),
            "note": "candidate actions of the recorded screens only: 'explored' = performed, 'excluded' = refused by the safety or target policy, 'blocked' = a dialog or similar stopped it, 'pending_untested' = never tried. Screens never reached are not counted. This is not a measure of application coverage and exhausting the recorded graph would not make it one."}


def _step(a, actions_by_id):
    el = a.get("element") or {}
    inp = a.get("input") or {}
    step = {"n": None, "action": a.get("id"), "type": a.get("type"), "outcome": a.get("outcome"), "from_state": a.get("from"), "to_state": a.get("to"),
            "element": {k: el.get(k) for k in ("label", "class", "resource_id", "desc", "key")}, "reason": a.get("reason"), "t": a.get("t")}
    if a.get("type") == "input":
        v = inp.get("value")
        secret = bool(inp.get("secret")) or not (isinstance(v, str) and SYNTHETIC_RE.fullmatch(v))
        step["input"] = {"rule": inp.get("rule"), "field": inp.get("field"), "value": "<redacted>" if secret else v, "secret": secret, "secret_ref": inp.get("secret_ref"),
                         "account": inp.get("account")}
    return step


def build(run, name, kind, action_ids, annotations=None, environ=None, extra=None):
    """-> workflow record. Raises WorkflowError with a code when the evidence does not support the request. `annotations` (written by Claude after inspecting the
    screens): {"account": {"ref", "approved"}, "auth_state_before": {"state", "evidence_texts"}, "auth_state_after": {...}, "expect_texts": [...], "expect_absent": [...],
    "preconditions": [str], "notes": str, "secret_env": [names]}."""
    run = os.path.abspath(run)
    ann = annotations or {}
    environ = environ if environ is not None else os.environ
    if kind not in KINDS:
        raise WorkflowError("usage_error", f"kind must be one of {', '.join(KINDS)}")
    if not name or not re.fullmatch(r"[A-Za-z0-9 ._-]{1,60}", name):
        raise WorkflowError("usage_error", "name: 1-60 letters, digits, spaces, dot, dash, underscore")
    actions = run_files(run)
    byid = {a.get("id"): a for a in actions}
    if not action_ids:
        raise WorkflowError("usage_error", "name at least one action")
    missing = [x for x in action_ids if x not in byid]
    if missing:
        raise WorkflowError("unknown_action", f"not in the run: {', '.join(missing)}")
    chosen = [byid[x] for x in action_ids]
    seqs = [a.get("seq") for a in chosen]
    if seqs != sorted(seqs) or len(set(seqs)) != len(seqs):
        raise WorkflowError("steps_out_of_order", "actions must be listed in the order they were performed, once each")
    allseq = sorted(a.get("seq") for a in actions if isinstance(a.get("seq"), int))
    pos = {q: i for i, q in enumerate(allseq)}
    for prev, nxt in zip(chosen, chosen[1:]):
        if pos.get(nxt.get("seq"), -9) - pos.get(prev.get("seq"), -99) != 1:
            skipped = [a.get("id") for a in actions if prev.get("seq") < a.get("seq") < nxt.get("seq")]
            raise WorkflowError("steps_not_contiguous", f"{', '.join(skipped) or 'another action'} was performed between {prev.get('id')} and {nxt.get('id')} and is not part of the workflow: a workflow is a run of consecutive performed actions")
    for a in chosen:
        if a.get("type") not in STEP_TYPES:
            raise WorkflowError("step_type_unsupported", f"{a.get('id')}: type {a.get('type')!r} is not a workflow step (tap, input, scroll, back)")
        if a.get("outcome") in (None, "failed", "unknown_delivery", "unsupported_action") or a.get("error"):
            raise WorkflowError("step_not_performed", f"{a.get('id')}: outcome {a.get('outcome')!r} is not a verified, performed step")
    for prev, nxt in zip(chosen, chosen[1:]):
        at = prev.get("to") or prev.get("from")
        if nxt.get("from") != at:
            raise WorkflowError("steps_not_connected", f"{prev.get('id')} ends in {at} but {nxt.get('id')} starts in {nxt.get('from')}")
        if prev.get("outcome") == "left_app":
            raise WorkflowError("steps_not_connected", f"{prev.get('id')} left the app: the sequence cannot continue from it")
    def secs(a):
        try:
            return time.mktime(time.strptime(a.get("t", "")[:19], "%Y-%m-%dT%H:%M:%S"))
        except (ValueError, TypeError):
            return None
    steps = []
    for i, a in enumerate(chosen, 1):
        s = _step(a, byid)
        s["n"] = i
        prev_t = secs(chosen[i - 2]) if i > 1 else None
        s["seconds_since_previous_step"] = round(secs(a) - prev_t) if (prev_t is not None and secs(a) is not None) else None   # evidence for time-dependent behavior such as session expiry
        s["from_family"] = (state_info(run, a.get("from")) or {}).get("family")
        s["to_family"] = (state_info(run, a.get("to")) or {}).get("family") if a.get("to") else None
        steps.append(s)
    first_state = chosen[0].get("from")
    final_state = chosen[-1].get("to") or chosen[-1].get("from")
    pre = state_info(run, first_state)
    post = state_info(run, final_state)
    if not pre or not post:
        raise WorkflowError("state_missing", f"state file for {first_state if not pre else final_state} is missing")
    t_first, t_last = transition_for(run, chosen[0].get("id")), transition_for(run, chosen[-1].get("id"))
    cap_pre, cap_post = capture_info(run, pre_capture_id(t_first)), capture_info(run, (t_last or {}).get("to_capture"))
    if cap_pre:
        pre = {**pre, **{k: cap_pre[k] for k in ("texts", "password", "editable", "clickable_labels")}, "capture": cap_pre["capture"]}
    if cap_post:
        post = {**post, **{k: cap_post[k] for k in ("texts", "password", "editable", "clickable_labels")}, "capture": cap_post["capture"]}
    # postconditions are checked against what the final screen showed
    exp = list(ann.get("expect_texts") or [])
    absent = list(ann.get("expect_absent") or [])
    not_seen = [t for t in exp if t not in post["texts"]]
    if not_seen:
        raise WorkflowError("postcondition_not_observed", f"text not visible in {final_state}: {', '.join(repr(t) for t in not_seen)}")
    seen_absent = [t for t in absent if t in post["texts"]]
    if seen_absent:
        raise WorkflowError("postcondition_not_observed", f"text expected to be absent is visible in {final_state}: {', '.join(repr(t) for t in seen_absent)}")
    if not exp and not absent:
        raise WorkflowError("postcondition_required", "give at least one expect_texts or expect_absent entry that the final screen supports")

    def auth_claim(key, info):
        c = ann.get(key)
        if not c:
            return {"state": "unknown", "support": "none declared"}
        st = c.get("state")
        if st not in AUTH_STATES:
            raise WorkflowError("usage_error", f"{key}.state must be one of {', '.join(AUTH_STATES)}")
        ev = list(c.get("evidence_texts") or [])
        ok = bool(ev) and all(t in info["texts"] for t in ev)
        return {"state": st, "evidence_texts": ev, "support": "observed: every evidence text is visible in the recorded screen" if ok else "declared by Claude: no (or not all) evidence texts visible; not established"}
    acct = ann.get("account") or {}
    typed_secret = [s for s in steps if s["type"] == "input" and s["input"]["secret"]]
    if (kind in AUTH_KINDS or typed_secret) and typed_secret and not acct.get("ref"):
        raise WorkflowError("account_reference_required", "a workflow that types account values needs annotations.account.ref (a reference to an approved test account, never the credentials)")
    if acct and not re.fullmatch(r"[A-Za-z0-9_.-]{1,40}", str(acct.get("ref") or "x")):
        raise WorkflowError("usage_error", "account.ref: letters, digits, dot, dash, underscore")
    secrets, miss = R.load_secrets(ann.get("secret_env") or [], environ)
    red = R.Redactor(secrets)
    gates = find_gates(run, extra)
    rel_gates = [g for g in gates["gates"] if g["action"] in action_ids or g["gate_state"] in (first_state, final_state)]
    wid = "W-" + hashlib.sha256((os.path.basename(run) + "|" + ",".join(action_ids)).encode()).hexdigest()[:8]
    integ = os.path.join(run, "integrity.json")
    rec = {
        "schema": SCHEMA, "id": wid, "name": name, "kind": kind, "package": pre["package"], "created_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "source": {"run": os.path.basename(run), "actions": list(action_ids), "run_sealed": os.path.isfile(integ),
                   "integrity_sha256": hashlib.sha256(open(integ, "rb").read()).hexdigest() if os.path.isfile(integ) else None},
        "account": {"ref": acct.get("ref"), "approved": bool(acct.get("approved")), "note": "a reference only: credentials are never stored in a workflow record"} if acct else None,
        "preconditions": {"state": first_state, "observed_capture": pre.get("capture"), "family": pre["family"], "activity": pre["activity"], "visible_texts": [t for t in pre["texts"] if len(t) <= 80][:20],
                          "auth_state": auth_claim("auth_state_before", pre), "declared_by_claude": list(ann.get("preconditions") or []),
                          "signals": classify_state(pre, extra)},
        "steps": steps,
        "transitions": [{"action": s["action"], "from": s["from_state"], "to": s["to_state"], "outcome": s["outcome"]} for s in steps],
        "postconditions": {"state": final_state, "family": post["family"], "expect_texts": exp, "expect_absent": absent, "observed_in": final_state, "observed_capture": post.get("capture"),
                           "auth_state": auth_claim("auth_state_after", post), "signals": classify_state(post, extra), "note": "expect_texts and expect_absent were checked against the final screen's recorded hierarchy"},
        "auth_gates": rel_gates,
        "source_coverage": coverage_context(run),
        "evidence": {"states": sorted({x for s in steps for x in (s["from_state"], s["to_state"]) if x}), "screenshots": [x for x in (pre.get("screenshot"), post.get("screenshot")) if x],
                     "hierarchy": [x for x in (pre.get("hierarchy"), post.get("hierarchy")) if x],
                     "note": "paths are relative to the source run; copies without credentials come from `workflow export`"},
        "notes": ann.get("notes"),
        "limitations": ["a record shows one sequence that was performed once; it is not a model of the app and says nothing about the screens and actions the run left untested (see source_coverage)", "declared items (auth state without visible evidence, preconditions) are Claude's statements",
                        "the source run's raw evidence can contain typed values: treat it as sensitive and share only the redacted export"],
        "replay": {"verified": None, "how": "repeat the steps in a new agent-led run, then `workflow compare`"},
    }
    if typed_secret:
        rec["limitations"].append("account values were typed by reference; the source run's hierarchy files may show non-password values: use `workflow export`")
    rec = red.obj(rec)
    rec["redaction"] = red.report() | {"secret_refs_missing": miss}
    text = json.dumps(rec)
    if R.contains_secret(text, secrets):
        raise WorkflowError("redaction_failed", "a secret value is still present in the record")
    return rec


def validate(rec):
    """Structural and consistency problems of a record (empty list = consistent). Does not look at the source run."""
    p = []
    if rec.get("schema") != SCHEMA:
        p.append("schema")
    for k in ("id", "name", "kind", "package", "steps", "preconditions", "postconditions", "source", "limitations", "source_coverage"):
        if k not in rec:
            p.append(f"missing {k}")
    if rec.get("kind") not in KINDS:
        p.append("kind")
    steps = rec.get("steps") or []
    for i, s in enumerate(steps, 1):
        if s.get("n") != i:
            p.append(f"step {i}: numbering")
        if s.get("type") not in STEP_TYPES:
            p.append(f"step {i}: type")
        if s.get("type") == "input":
            v = (s.get("input") or {}).get("value")
            if not (v == "<redacted>" or (isinstance(v, str) and SYNTHETIC_RE.fullmatch(v))):
                p.append(f"step {i}: a typed value is neither redacted nor a synthetic marker")
    for a, b in zip(steps, steps[1:]):
        if b.get("from_state") != (a.get("to_state") or a.get("from_state")):
            p.append(f"steps {a.get('n')}-{b.get('n')}: not connected")
    po = rec.get("postconditions") or {}
    if not (po.get("expect_texts") or po.get("expect_absent")):
        p.append("no postcondition")
    if any(s.get("type") == "input" and (s.get("input") or {}).get("secret") for s in steps) and not (rec.get("account") or {}).get("ref"):
        p.append("typed account values without an account reference")
    return p


def _norm_el(e):
    return (e.get("resource_id") or "", (e.get("desc") or "") if e.get("desc") else "", (e.get("label") or "") if not e.get("desc") else "")


def compare(rec, run2, start_action=None):
    """Judge a new run against a recorded workflow: steps in order (type, control identity, from and to screen family, outcome class) and the postconditions on the
    new final screen. -> {"verdict": reproduced | partial | diverged, "steps": [...], "postconditions": {...}}. Reads files only."""
    run2 = os.path.abspath(run2)
    acts = [a for a in run_files(run2) if a.get("type") in STEP_TYPES and a.get("outcome") not in (None, "failed", "unknown_delivery", "unsupported_action")]
    if start_action:
        ids = [a["id"] for a in acts]
        if start_action not in ids:
            raise WorkflowError("unknown_action", f"{start_action} is not a performed action of the new run")
        acts = acts[ids.index(start_action):]
    src_steps = rec["steps"]
    out, diverged_at = [], None
    first_family_new = None
    for i, s in enumerate(src_steps):
        if i >= len(acts):
            out.append({"n": s["n"], "match": False, "differences": ["the new run has no such step"]})
            diverged_at = diverged_at or s["n"]
            continue
        a = acts[i]
        diffs = []
        if a.get("type") != s["type"]:
            diffs.append(f"type {a.get('type')} != {s['type']}")
        if _norm_el(a.get("element") or {}) != _norm_el(s["element"]):
            diffs.append(f"control {_norm_el(a.get('element') or {})} != {_norm_el(s['element'])}")
        fam_from = (state_info(run2, a.get("from")) or {}).get("family")
        fam_to = (state_info(run2, a.get("to")) or {}).get("family") if a.get("to") else None
        if s.get("from_family") and fam_from != s["from_family"]:
            diffs.append("the screen before the step differs from the recorded one")
        if s.get("to_family") and fam_to != s["to_family"]:
            diffs.append("the screen after the step differs from the recorded one")
        if a.get("outcome") != s["outcome"]:
            diffs.append(f"outcome {a.get('outcome')} != {s['outcome']}")
        if s["type"] == "input":
            ra, rb = (a.get("input") or {}).get("rule"), (s.get("input") or {}).get("rule")
            if ra != rb:
                diffs.append(f"input rule {ra} != {rb}")
        out.append({"n": s["n"], "action": a.get("id"), "match": not diffs, "differences": diffs, "to_family": fam_to})
        if diffs and diverged_at is None:
            diverged_at = s["n"]
    last = acts[len(src_steps) - 1] if len(acts) >= len(src_steps) else (acts[-1] if acts else None)
    final_state = (last.get("to") or last.get("from")) if last else None
    post = state_info(run2, final_state) if final_state else None
    if post and last:
        cp = capture_info(run2, (transition_for(run2, last.get("id")) or {}).get("to_capture"))
        if cp:
            post = {**post, **{k: cp[k] for k in ("texts", "password", "editable", "clickable_labels")}}
    po = rec["postconditions"]
    pc = {"state": final_state, "checked": []}
    ok_post = False
    if post:
        res = []
        for t in po.get("expect_texts") or []:
            res.append({"text": t, "expected": "visible", "ok": t in post["texts"]})
        for t in po.get("expect_absent") or []:
            res.append({"text": t, "expected": "absent", "ok": t not in post["texts"]})
        pc["checked"] = res
        ok_post = bool(res) and all(r["ok"] for r in res)
    pc["ok"] = ok_post
    steps_ok = bool(out) and all(x["match"] for x in out)
    verdict = "reproduced" if steps_ok and ok_post else ("diverged" if (diverged_at or not ok_post) and not (steps_ok or ok_post) else "partial")
    return {"schema": "me.workflow-compare/1", "workflow": rec["id"], "new_run": os.path.basename(run2), "verdict": verdict, "steps": out, "postconditions": pc, "first_divergence": diverged_at,
            "meaning": "reproduced = every step matched in order and every postcondition holds on the new final screen; partial = either the steps or the postconditions failed; diverged = both failed. A reproduction shows this sequence was repeated once, nothing more."}


def plan(rec):
    """A checklist for Claude to repeat the workflow in a new agent-led run: controls and expected effects, never values."""
    lines = [f"Workflow {rec['id']} '{rec['name']}' ({rec['kind']}) on {rec['package']}", f"Start: {rec['preconditions']['state']} with texts {rec['preconditions']['visible_texts'][:6]}; declared auth state {rec['preconditions']['auth_state']['state']}"]
    for s in rec["steps"]:
        what = f"{s['type']} {s['element'].get('label') or s['element'].get('desc')!r}"
        if s["type"] == "input":
            what += f" with account reference {s['input'].get('account') or (rec.get('account') or {}).get('ref')} (rule {s['input'].get('rule')}); the value comes from the policy, not from this plan"
        lines.append(f"{s['n']}. {what} (was {s['from_state']} -> {s['to_state']}, outcome {s['outcome']})")
    po = rec["postconditions"]
    lines.append(f"End: visible {po['expect_texts']}; absent {po['expect_absent']}; declared auth state {po['auth_state']['state']} ({po['auth_state']['support']})")
    return "\n".join(lines)


def export(rec, run, out, environ=None, secret_refs=()):
    """A redacted copy of the evidence the workflow rests on: states, hierarchy, captures, actions, transitions and screenshots (rectangles hidden). The original run
    is not modified. -> report dict. Screenshots need Pillow; without it they are not exported and the report says so."""
    run = os.path.abspath(run)
    out = os.path.abspath(out)
    if os.path.exists(out) and os.listdir(out):
        raise WorkflowError("output_exists", f"{out} exists and is not empty: give a new directory")
    environ = environ if environ is not None else os.environ
    secrets, miss = R.load_secrets(list(secret_refs), environ)
    red = R.Redactor(secrets)
    os.makedirs(out, exist_ok=True)
    wr = lambda rel, text: (os.makedirs(os.path.dirname(os.path.join(out, rel)), exist_ok=True), open(os.path.join(out, rel), "w", encoding="utf-8").write(text))
    files, shots, skipped = [], [], []
    for sid in rec["evidence"]["states"]:
        st = _read(os.path.join(run, "states", f"{sid}.json"))
        if not st:
            continue
        xml_rel = st.get("hierarchy")
        xml = open(os.path.join(run, xml_rel), encoding="utf-8").read() if xml_rel and os.path.isfile(os.path.join(run, xml_rel)) else ""
        rects = red.rects(xml) if xml else []
        st2 = red.obj({k: v for k, v in st.items() if k not in ("actions",)})
        wr(f"states/{sid}.json", json.dumps(st2, indent=1)); files.append(f"states/{sid}.json")
        if xml:
            wr(xml_rel, red.xml(xml)); files.append(xml_rel)
        shot = st.get("screenshot")
        if shot and os.path.isfile(os.path.join(run, shot)):
            try:
                data = red.png(open(os.path.join(run, shot), "rb").read(), rects)
                os.makedirs(os.path.dirname(os.path.join(out, shot)), exist_ok=True)
                open(os.path.join(out, shot), "wb").write(data); shots.append(shot)
            except Exception as e:                                                   # no Pillow or an unreadable image: reported, never silently dropped
                skipped.append({"screenshot": shot, "reason": f"{type(e).__name__}: {e}"[:120]})
    # the captures around every step: the screen before and after each action, redacted from their own hierarchy (a revisited state keeps only its first capture)
    cap_ids = []
    for st_ in rec["steps"]:
        t = transition_for(run, st_["action"]) or {}
        for c in (t.get("from_capture"), t.get("to_capture")):
            if c and c not in cap_ids:
                cap_ids.append(c)
    cap_shots = []
    for c in cap_ids:
        cj = _read(os.path.join(run, "captures", f"{c}.json"))
        if not cj:
            continue
        rel_json = f"captures/{c}.json"
        wr(rel_json, json.dumps(red.obj(cj), indent=1)); files.append(rel_json)
        xml_p = os.path.join(run, "captures", f"{c}.xml")
        cx = open(xml_p, encoding="utf-8").read() if os.path.isfile(xml_p) else ""
        if cx:
            wr(f"captures/{c}.xml", red.xml(cx)); files.append(f"captures/{c}.xml")
        png_p = os.path.join(run, "captures", f"{c}.png")
        if os.path.isfile(png_p):
            try:
                data = red.png(open(png_p, "rb").read(), red.rects(cx) if cx else [])
                os.makedirs(os.path.join(out, "captures"), exist_ok=True)
                open(os.path.join(out, "captures", f"{c}.png"), "wb").write(data); cap_shots.append(f"captures/{c}.png")
            except Exception as e:
                skipped.append({"screenshot": f"captures/{c}.png", "reason": f"{type(e).__name__}: {e}"[:120]})
    ids = {s["action"] for s in rec["steps"]}
    acts = [red.obj(a) for a in run_files(run) if a.get("id") in ids]
    wr("actions/actions.jsonl", "".join(json.dumps(a) + "\n" for a in acts)); files.append("actions/actions.jsonl")
    for t in sorted(glob.glob(os.path.join(run, "transitions", "T*.json"))):
        tj = _read(t)
        if tj and (tj.get("action") or {}).get("action_id") in ids:
            rel = f"transitions/{os.path.basename(t)}"; wr(rel, json.dumps(red.obj(tj), indent=1)); files.append(rel)
    wr("workflow.json", json.dumps(red.obj(rec), indent=1)); files.append("workflow.json")
    rep = red.report() | {"secret_refs_missing": miss, "files": files, "screenshots": shots + cap_shots, "state_screenshots": shots, "capture_screenshots": cap_shots, "screenshots_not_exported": skipped, "source_run": os.path.basename(run),
                          "note": "evidence copies for the workflow only; the source run is unchanged and may contain typed values"}
    wr("redaction-report.json", json.dumps(rep, indent=1))
    leaked = []
    for rel in files:
        txt = open(os.path.join(out, rel), encoding="utf-8").read()
        if R.contains_secret(txt, secrets):
            leaked.append(rel)
    if leaked:
        raise WorkflowError("redaction_failed", f"a secret value is still present in: {', '.join(leaked)}")
    import me_report as _RP
    rep["seal"] = _RP.seal_files(out, files + ["redaction-report.json"])
    return rep
