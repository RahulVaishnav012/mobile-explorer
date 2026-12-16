"""Phase 16 shared recovery foundation: one policy, one durable delivery ledger, persistent budgets, failure classification, late-effect observation,
verified re-entry and recovery decision records. Standard library only; application- and device-independent (every name, limit and marker comes from an
external policy file or from the run authorization, never from a target).

Three rules are enforced here and nowhere else:
1. An action is never sent twice on a guess. Dispatch INTENT is written (and fsynced) before the engine call; an intent without an outcome is an unknown
   delivery, also after a crash or a restart. Only an action PROVEN not dispatched may be attempted again, after re-verification and within its budget.
2. Budgets only ever go up. They live in an append-only file of the run, so a reconnect, a new process or a resumed run cannot reset them.
3. Re-entry uses only steps the run authorization lists, each verified; it restores a SCREEN, never a claim about account, storage, server or session state.
"""
import contextlib, copy, fcntl, json, os, time, collections

from me_engine import EngineError

POLICY_SCHEMA = "me.recovery-policy/1"
AUTH_SCHEMA = "me.recovery-authorization/1"
LEDGER_FILE, BUDGET_FILE, DECISION_FILE, TIMING_FILE = "recovery/delivery.jsonl", "recovery/budget.jsonl", "recovery/decisions.jsonl", "recovery/timing.jsonl"
# The ONLY re-entry steps that can ever exist; a policy may allow fewer, never more. Each step is defined completely here: its operation, what must hold before it,
# what it may change, and how its result is verified. There is NO "activate a control" step: tapping or otherwise operating a control is never a recovery action.
STEP_CATALOG = {
    "back": {"operation": "engine.back(): ONE system Back key event",
             "preconditions": ["the screen was observed immediately before", "the foreground package is the target application", "ownership and authorization still valid"],
             "may_change": ["the visible screen; may also dismiss a dialog or leave the application; may discard unsaved input on the screen it leaves"],
             "verification": "observe the screen: foreground package and screen family; leaving the application ends the route (reentry_left_application)"},
    "activate_app": {"operation": "engine.activate(<target package>): application activation only (Appium mobile: activateApp), i.e. bring the already running target application to the foreground without restart; it taps nothing and operates no control",
                     "preconditions": ["the step names no package, or exactly the target package", "ownership and authorization still valid"],
                     "may_change": ["which application is in the foreground; the application may resume on whatever screen it last showed"],
                     "verification": "observe the screen: foreground package must be the target application and the screen family is compared with the expected one"},
    "launch": {"operation": "guarded operation 'launch' for the target package (existing lifecycle code, not a restart-with-clearing)",
               "preconditions": ["the run authorization lists the token launch:<package> in operation_tokens", "the guarded operation is available", "ownership and authorization still valid"],
               "may_change": ["starts the target application if it is not running, otherwise brings it forward"],
               "verification": "observe the screen: foreground package must be the target application and the screen family is compared with the expected one"},
}
REENTRY_ACTIONS = tuple(STEP_CATALOG)
STEP_FIELDS = {"action", "package", "note"}                         # nothing else: no control, selector, coordinates, text or value can ride along on a step

DEFAULT_POLICY = {
    "schema": POLICY_SCHEMA,
    "observation_retry": {"operations": ["engine_observe", "guarded_permissions_inventory"], "per_request": 1, "per_run": 2},
    "agent_read_retry": {"per_call": 3, "backoff_s": 2.0, "per_run": None},
    "transport_error_markers": ["unreachable", "connection refused", "connection reset", "reset by peer", "timed out", "broken pipe", "remote end closed"],
    "proven_not_dispatched_markers": ["refusing to type", "capability_unavailable", "does not support"],
    "device_specific_markers": ["capability_unavailable", "does not support", "no scroll variant"],
    "late_effect": {"window_s": 20.0, "interval_s": 2.0, "max_window_s": 60.0, "min_interval_s": 0.5},
    "reentry": {"allowed_actions": ["back", "activate_app", "launch"], "max_steps_per_route": 4, "max_routes_per_case": 1, "max_routes_per_run": 3},
    "action_attempts": {"max_extra_attempts_after_not_dispatched": 1},
    "screen_classes": {"window_kinds": ["dialog", "bottom_sheet", "partial_window"], "not_responding_markers": ["isn't responding", "not responding", "has stopped", "keeps stopping"],
                       "tolerated_foreground_packages": ["com.android.permissioncontroller", "com.google.android.permissioncontroller"]},
    "stall": {"call_s": 60.0},
    "fault_injection": {"allowed_packages": [], "max_wait_s": 300.0, "allowed_signals": ["TERM", "STOP", "CONT", "KILL"], "allowed_roles": ["tunnel", "runner"]},
    "selector_ranking": {"min_attempts": 5},
}


def _merge(base, over, path=""):
    for k, v in over.items():
        if k not in base:
            raise ValueError(f"unknown recovery policy field {path}{k!r}")
        if isinstance(base[k], dict) and isinstance(v, dict):
            _merge(base[k], v, path + k + ".")
        else:
            base[k] = v
    return base


def policy_problems(p):
    why = []
    num = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool)
    o = p["observation_retry"]
    for k in ("per_request", "per_run"):
        if not (isinstance(o[k], int) and not isinstance(o[k], bool) and o[k] >= 0):
            why.append(f"observation_retry.{k} must be a non-negative integer")
    r = p["agent_read_retry"]
    if not (isinstance(r["per_call"], int) and r["per_call"] >= 0) or not num(r["backoff_s"]) or r["backoff_s"] < 0:
        why.append("agent_read_retry needs a non-negative integer per_call and a non-negative backoff_s")
    if r["per_run"] is not None and not (isinstance(r["per_run"], int) and r["per_run"] >= 0):
        why.append("agent_read_retry.per_run must be null or a non-negative integer")
    le = p["late_effect"]
    if not all(num(le[k]) and le[k] > 0 for k in ("window_s", "interval_s", "max_window_s", "min_interval_s")):
        why.append("late_effect values must be positive numbers")
    elif not (le["min_interval_s"] <= le["interval_s"] <= le["window_s"] <= le["max_window_s"]):
        why.append("late_effect needs min_interval_s <= interval_s <= window_s <= max_window_s")
    re_ = p["reentry"]
    bad = [a for a in re_["allowed_actions"] if a not in REENTRY_ACTIONS]
    if bad:
        why.append(f"reentry.allowed_actions may only name {list(REENTRY_ACTIONS)}; refused: {bad} (no force-stop, clear, reset, install, typing, permission, network or tunnel action is ever a recovery fallback)")
    for k in ("max_steps_per_route", "max_routes_per_case", "max_routes_per_run"):
        if not (isinstance(re_[k], int) and not isinstance(re_[k], bool) and re_[k] >= 0):
            why.append(f"reentry.{k} must be a non-negative integer")
    if not (isinstance(p["action_attempts"]["max_extra_attempts_after_not_dispatched"], int) and p["action_attempts"]["max_extra_attempts_after_not_dispatched"] >= 0):
        why.append("action_attempts.max_extra_attempts_after_not_dispatched must be a non-negative integer")
    if not num(p["stall"]["call_s"]) or p["stall"]["call_s"] <= 0:
        why.append("stall.call_s must be a positive number")
    fi = p["fault_injection"]
    if not (isinstance(fi["allowed_packages"], list) and all(isinstance(x, str) and x for x in fi["allowed_packages"])):
        why.append("fault_injection.allowed_packages must be a list of package names (empty = fault injection unavailable)")
    if not (num(fi["max_wait_s"]) and 0 < fi["max_wait_s"] <= 300):
        why.append("fault_injection.max_wait_s must be a number from 0 to 300")
    if not set(fi["allowed_signals"]) <= {"TERM", "STOP", "CONT", "KILL"} or not set(fi["allowed_roles"]) <= {"tunnel", "runner"}:
        why.append("fault_injection allows only the signals TERM, STOP, CONT, KILL and the roles tunnel, runner")
    sr = p["selector_ranking"]
    if not (isinstance(sr["min_attempts"], int) and not isinstance(sr["min_attempts"], bool) and sr["min_attempts"] >= 1):
        why.append("selector_ranking.min_attempts must be a positive integer")
    for k in ("transport_error_markers", "proven_not_dispatched_markers", "device_specific_markers"):
        if not (isinstance(p[k], list) and all(isinstance(x, str) and x for x in p[k])):
            why.append(f"{k} must be a list of non-empty strings")
    return why


def load_policy(path=None):
    """The recovery policy: built-in defaults, overridden field by field from an external me.recovery-policy/1 file. Unknown fields and unsafe values are refused."""
    p = copy.deepcopy(DEFAULT_POLICY)
    if path:
        with open(path) as fh:
            over = json.load(fh)
        if over.get("schema") != POLICY_SCHEMA:
            raise ValueError(f"the recovery policy must have schema {POLICY_SCHEMA}")
        over = {k: v for k, v in over.items() if k not in ("schema", "_note", "_comment")}
        _merge(p, over)
    bad = policy_problems(p)
    if bad:
        raise ValueError("recovery policy refused: " + "; ".join(bad))
    return p


# ---- durable records -----------------------------------------------------------------------------------------------------------------
def durable_append(path, rec):
    os.makedirs(os.path.dirname(path), mode=0o700, exist_ok=True)
    fd = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
    try:
        size = os.fstat(fd).st_size
        if size:                                                         # a torn last line (crash while writing) must not swallow this record: start a new line
            with open(path, "rb") as rd:
                rd.seek(size - 1)
                if rd.read(1) != b"\n":
                    os.write(fd, b"\n")
        os.write(fd, (json.dumps(rec, sort_keys=True) + "\n").encode())
        os.fsync(fd)
    finally:
        os.close(fd)


@contextlib.contextmanager
def file_lock(path):
    """Exclusive advisory lock (separate lock file) so that check-then-write sequences of two processes on the same run records cannot interleave."""
    os.makedirs(os.path.dirname(path), mode=0o700, exist_ok=True)
    fd = os.open(path + ".lock", os.O_WRONLY | os.O_CREAT, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        os.close(fd)                                                   # closing releases the lock


def read_jsonl(path):
    out = []
    if os.path.exists(path):
        with open(path) as fh:
            for line in fh:
                line = line.strip()
                if line:
                    try:
                        out.append(json.loads(line))
                    except ValueError:
                        out.append({"event": "unreadable_line"})
    return out


# ---- the delivery ledger -------------------------------------------------------------------------------------------------------------
class ReplayRefused(EngineError):
    """An action was refused at the send point: its ledger state forbids another dispatch. Nothing reached the device."""
    dispatched = False


class DeliveryLedger:
    """Per action key: `delivered`, `not_dispatched_proven` or `unknown_delivery` (and the transient `intent_recorded`). Append-only, fsynced.
    Opening an existing ledger reclassifies every unresolved intent as `unknown_delivery` (a crash during dispatch is never `not_attempted`)."""

    def __init__(self, base, policy=None, clock=time.time):
        self.path, self.clock, self.policy = os.path.join(base, LEDGER_FILE), clock, policy or DEFAULT_POLICY
        self.keys, self.resumed, self.refusals, self.scrub = {}, [], [], None
        for rec in read_jsonl(self.path):
            self._apply(rec)
        for k, v in sorted(self.keys.items()):
            if v["status"] == "intent_recorded":
                self._write({"event": "resume_reclassified", "key": k, "status": "unknown_delivery", "reason": "an intent without an outcome was found when the ledger was reopened (interruption, crash or restart)"})
                self.resumed.append(k)

    def _reload(self):
        self.keys = {}
        for rec in read_jsonl(self.path):
            self._apply(rec)

    def _apply(self, rec):
        k = rec.get("key")
        if not k:
            return
        v = self.keys.setdefault(k, {"status": None, "attempts": 0, "kind": rec.get("kind"), "events": 0})
        v["events"] += 1
        if rec.get("event") == "intent":
            v["status"], v["attempts"], v["kind"] = "intent_recorded", v["attempts"] + 1, rec.get("kind") or v["kind"]
        elif rec.get("event") in ("outcome", "resume_reclassified") and rec.get("status") in ("delivered", "not_dispatched_proven", "unknown_delivery"):
            v["status"] = rec["status"]

    def _write(self, rec):
        rec = dict(rec, t=round(self.clock(), 3))
        durable_append(self.path, rec)
        self._apply(rec)

    def status(self, key):
        return (self.keys.get(key) or {}).get("status")

    def begin(self, key, kind, *, reverified=False, extra_attempts=0, extra=None):
        """Record the dispatch intent BEFORE the engine call. Refused when the key was delivered, is unknown, or is still unresolved; a key proven not dispatched may be
        attempted again only after re-verification and within the attempt budget."""
        with file_lock(self.path):                                       # another process on the same records cannot pass the same check at the same time
            self._reload()
            return self._begin_locked(key, kind, reverified, extra_attempts, extra)

    def _begin_locked(self, key, kind, reverified, extra_attempts, extra=None):
        v = self.keys.get(key)
        if v:
            if v["status"] in ("delivered", "unknown_delivery", "intent_recorded"):
                self.refusals.append({"key": key, "reason": v["status"]})
                raise ReplayRefused(f"replay refused: action {key!r} is {v['status']} (never resent automatically)")
            cap = 1 + min(max(int(extra_attempts), 0), self.policy["action_attempts"]["max_extra_attempts_after_not_dispatched"])
            if not reverified:
                self.refusals.append({"key": key, "reason": "not_reverified"})
                raise ReplayRefused(f"replay refused: action {key!r} was proven not dispatched, but the device, session and screen were not re-verified")
            if v["attempts"] >= cap:
                self.refusals.append({"key": key, "reason": "attempt_budget_exhausted"})
                raise ReplayRefused(f"replay refused: the attempt budget of action {key!r} is exhausted ({v['attempts']} of {cap})")
        t0 = self.clock()
        self._write(dict(extra or {}, event="intent", key=key, kind=kind, attempt=(v["attempts"] if v else 0) + 1))
        return _Attempt(self, key, kind, t0)

    def dispatch(self, key, kind, call, *, reverified=False, extra_attempts=0):
        """begin -> call -> outcome, with the mapping of an exception to a delivery state. KeyboardInterrupt and every other BaseException during the call leave an
        UNKNOWN delivery (never `not_attempted`) and propagate."""
        att = self.begin(key, kind, reverified=reverified, extra_attempts=extra_attempts)
        try:
            ret = call()
        except BaseException as e:
            att.from_exception(e)
            raise
        att.delivered()
        return ret

    def case_effects(self, case_id):
        """Keys of this case whose delivery state forbids starting the case over: delivered, unknown or unresolved."""
        pre = f"{case_id}|"
        return sorted(k for k, v in self.keys.items() if k.startswith(pre) and v["status"] in ("delivered", "unknown_delivery", "intent_recorded"))

    def counts(self):
        c = {s: collections.Counter() for s in ("delivered", "not_dispatched_proven", "unknown_delivery")}
        for v in self.keys.values():
            if v["status"] in c:
                c[v["status"]][v["kind"] or "unknown"] += 1
        return {s: dict(sorted(x.items())) for s, x in c.items()}


class _Attempt:
    def __init__(self, ledger, key, kind, t0):
        self.ledger, self.key, self.kind, self.t0, self.done = ledger, key, kind, t0, False

    def _out(self, status, **kw):
        if self.done:
            return
        self.done = True
        self.ledger._write(dict({"event": "outcome", "key": self.key, "kind": self.kind, "status": status, "duration_s": round(self.ledger.clock() - self.t0, 3)}, **kw))

    def delivered(self, **kw):
        self._out("delivered", **kw)

    def _reason(self, reason):
        """Reasons are structural. Text entry never records an engine message (it could quote the typed value); other messages pass the ledger's scrub hook (the runner withholds resolved private values)."""
        if self.kind in ("input", "input_text", "type"):
            return str(reason).split(":", 1)[0][:60] + " (message withheld for text entry)"
        scrub = getattr(self.ledger, "scrub", None)
        return (scrub(reason) if scrub else str(reason))[:160]

    def not_dispatched(self, reason):
        self._out("not_dispatched_proven", reason=self._reason(reason))

    def unknown(self, reason):
        self._out("unknown_delivery", reason=self._reason(reason))

    def from_exception(self, e):
        if isinstance(e, EngineError):
            c = classify_dispatch_error(e, self.ledger.policy)
            if c["delivery"] == "delivered":
                self.delivered(note=f"the adapter proves delivery; the call then failed: {e.__class__.__name__}")
            else:
                (self.not_dispatched if c["delivery"] == "not_dispatched_proven" else self.unknown)(f"{e.__class__.__name__}: {e}")
        else:
            self.unknown(f"interrupted during dispatch: {e.__class__.__name__}")


# ---- budgets: only ever go up --------------------------------------------------------------------------------------------------------
class Budgets:
    """Append-only counters of the run. What consumes what:
    - observation_request[request id]  one verified retry of a read-only request (limit observation_retry.per_request); a failed reconnect also consumes it
    - observation_run                  every retry attempt of the run, whatever the request (limit observation_retry.per_run)
    - reentry_routes_case[case]        a route started for the case; reentry_routes_run: routes of the run; reentry_steps[case|route]: steps started
    - action attempts live in the delivery ledger (a re-attempt of a proven-not-dispatched action)
    Reconnecting, a new process or a resumed run reads the same file, so nothing is ever reset."""

    def __init__(self, base, clock=time.time):
        self.path, self.clock, self.counts, self.refused = os.path.join(base, BUDGET_FILE), clock, collections.Counter(), collections.Counter()
        for rec in read_jsonl(self.path):
            if rec.get("event") == "consume":
                self.counts[(rec["scope"], rec.get("key", ""))] += 1
            elif rec.get("event") == "refused":
                self.refused[(rec["scope"], rec.get("key", ""))] += 1

    def used(self, scope, key=""):
        return self.counts[(scope, key)]

    def try_consume(self, scope, key, limit, note=""):
        with file_lock(self.path):
            self.counts = collections.Counter()
            for rec in read_jsonl(self.path):
                if rec.get("event") == "consume":
                    self.counts[(rec["scope"], rec.get("key", ""))] += 1
            return self._consume_locked(scope, key, limit, note)

    def _consume_locked(self, scope, key, limit, note=""):
        if limit is not None and self.counts[(scope, key)] >= limit:
            self.refused[(scope, key)] += 1
            durable_append(self.path, {"event": "refused", "scope": scope, "key": key, "limit": limit, "used": self.counts[(scope, key)], "t": round(self.clock(), 3)})
            return False
        self.counts[(scope, key)] += 1
        durable_append(self.path, {"event": "consume", "scope": scope, "key": key, "limit": limit, "used": self.counts[(scope, key)], "note": str(note)[:100], "t": round(self.clock(), 3)})
        return True

    def snapshot(self):
        return {"used": {f"{s}|{k}" if k else s: n for (s, k), n in sorted(self.counts.items())}, "refused": {f"{s}|{k}" if k else s: n for (s, k), n in sorted(self.refused.items())},
                "note": "counters only increase; reconnects, new processes and resumed runs read the same file"}


class DecisionLog:
    """recovery/decisions.jsonl: what happened, what was considered, what was chosen, on whose authority, and the result. Structural only: no values, no credentials."""

    def __init__(self, base, clock=time.time):
        self.path, self.clock = os.path.join(base, DECISION_FILE), clock
        self.n = len(read_jsonl(self.path))

    def record(self, trigger, classification, options, chosen, authority, result, **refs):
        self.n += 1
        rec = {"seq": self.n, "t": round(self.clock(), 3), "trigger": trigger, "classification": classification, "options_considered": list(options), "chosen": chosen, "authority": authority, "result": result}
        rec.update({k: v for k, v in refs.items() if v is not None})
        durable_append(self.path, rec)
        return rec


class TimingLog:
    """recovery/timing.jsonl: duration of device and observation calls (structural diagnostics; collected so that slow or stalled links leave evidence; no cause is claimed)."""

    def __init__(self, base, policy=None, clock=time.time):
        self.path, self.policy, self.clock = os.path.join(base, TIMING_FILE), policy or DEFAULT_POLICY, clock

    def record(self, op, ok, duration_s, error_class=None, **kw):
        rec = {"op": op, "ok": bool(ok), "duration_s": round(duration_s, 3), "t": round(self.clock(), 3)}
        if error_class:
            rec["error_class"] = error_class
        if duration_s >= self.policy["stall"]["call_s"]:
            rec["stall_suspected"] = {"threshold_s": self.policy["stall"]["call_s"], "note": "a long call is recorded as a suspected stall; its cause is not established"}
        rec.update(kw)
        durable_append(self.path, rec)
        return rec


# ---- classification ------------------------------------------------------------------------------------------------------------------
def _has(text, markers):
    t = str(text).lower()
    return any(m.lower() in t for m in markers)


def classify_dispatch_error(err, policy):
    """The delivery state of a device action whose engine call raised `err`: proven not dispatched (the adapter says so, or a documented refusal), otherwise UNKNOWN."""
    disp = getattr(err, "dispatched", None)
    text = str(err)
    if disp is False or _has(text, policy["proven_not_dispatched_markers"]):
        return {"class": "failed_before_dispatch", "delivery": "not_dispatched_proven", "error_kind": "refused", "scope": scope_of(text, policy)}
    if disp is True:
        return {"class": "failed_after_delivery", "delivery": "delivered", "error_kind": "engine", "scope": "unknown"}
    return {"class": "unknown_delivery", "delivery": "unknown_delivery", "error_kind": "link" if _has(text, policy["transport_error_markers"]) else "engine", "scope": scope_of(text, policy)}


def scope_of(text, policy, engine=None, action=None):
    """`device_specific` only on evidence (a documented capability marker, or the engine declaring it does not support the action); `unknown` otherwise; never inferred."""
    if _has(text, policy["device_specific_markers"]):
        return "device_specific"
    if engine is not None and action and hasattr(engine, "supports") and action in ("scroll", "swipe", "long_press", "input", "tap", "back") and not engine.supports(action):
        return "device_specific"
    return "unknown"


def classify_observation_error(err, policy, after_delivery=False):
    return {"class": "delivered_observation_unavailable" if after_delivery else "observation_unavailable", "delivery": "delivered" if after_delivery else "not_applicable",
            "error_kind": "link" if _has(err, policy["transport_error_markers"]) else "engine", "scope": "unknown"}


def classify_binding(bind):
    """locator failures are their own layer: never mixed with transport or delivery classes."""
    st = (bind or {}).get("status")
    if st in ("ambiguous", "not_found", "stale", "disagrees"):
        return {"class": f"locator_{st}", "layer": "locator", "delivery": "not_applicable"}
    return None


def classify_screen(package_now, window_kind, texts, target_package, policy, engine=None):
    """What stands in front of the case: an unexpected dialog, a not-responding or crash dialog, or another foreground package. Recorded; never answered.
    The process state is read only if the engine offers a read-only `app_state` (None = not established)."""
    sc = policy["screen_classes"]
    low = [str(t).lower() for t in texts or []]
    if any(m.lower() in t for t in low for m in sc["not_responding_markers"]):
        return {"class": "app_not_responding_or_crashed_dialog", "layer": "application_or_system", "window_kind": window_kind, "foreground": package_now}
    if package_now and package_now != target_package and package_now not in sc["tolerated_foreground_packages"]:
        pstate = None
        if engine is not None and hasattr(engine, "app_state"):
            try:
                pstate = engine.app_state(target_package)
            except Exception:
                pstate = None
        return {"class": "process_not_running" if pstate == "not_running" else "foreground_lost", "layer": "application_or_system", "foreground": package_now, "process_state": pstate or "not_established"}
    if window_kind in sc["window_kinds"]:
        return {"class": "unexpected_dialog", "layer": "application_or_system", "window_kind": window_kind, "foreground": package_now}
    return None


# ---- late-effect observation ---------------------------------------------------------------------------------------------------------
LATE_NOTES = ["the delivery status stays unknown_delivery: an observed effect does not make it delivered, and no effect does not make it not dispatched",
              "persistent changes are neither established nor excluded", "causation is not established: the effect may have another source",
              "the action is never replayed because of this result"]


def observe_late_effect(probe, valid, policy, clock=time.time, sleep=time.sleep, window_s=None, interval_s=None, bind_deadline=None):
    """Read-only observation of the consequence of an action whose delivery is unknown, for at most the policy window (default 20 s, every 2 s).
    probe() -> (verdict, evidence) with verdict 'effect' | 'no_effect' | 'ambiguous' | 'unobservable'; it may raise EngineError.
    valid() -> (ok, reason): identity, ownership and authorization, checked before EVERY poll; an invalid one stops the observation.
    bind_deadline(fn|None): when the engine supports it, fn() = seconds left in the window is bound for the duration of the observation so each engine call is timed out at the
    remaining time (and none is started without time). A call that cannot be bounded (a response that trickles in, a request the server keeps running) still returns late: its end is
    measured, it is reported as an OVERRUN, and it never counts as an observation inside the window.
    Results: effect_observed | effect_not_observed_in_window | indeterminate | stopped_invalid."""
    cfg = policy["late_effect"]
    w = min(float(window_s if window_s is not None else cfg["window_s"]), cfg["max_window_s"])
    iv = max(float(interval_s if interval_s is not None else cfg["interval_s"]), cfg["min_interval_s"])
    max_polls = int(w / iv) + 2
    t0, polls, no_effect, ambiguous, errors, timed_out, overruns, result, reason, evidence = clock(), [], 0, 0, 0, 0, [], None, None, None
    left = lambda: w - (clock() - t0)
    if bind_deadline:
        bind_deadline(left)
    try:
        while len(polls) < max_polls:
            ok, why = valid()
            if not ok:
                result, reason = "stopped_invalid", why
                break
            if polls and left() < 0:
                break                                                  # never start an observation outside the window (the first one always starts: it is the minimum evidence)
            off = round(clock() - t0, 3)
            try:
                verdict, ev = probe()
            except EngineError as e:
                dl = e.__class__.__name__ == "ObservationDeadline"
                timed_out += 1 if dl else 0
                errors += 0 if dl else 1                               # a call cut off by the window's own end is not conflicting evidence
                polls.append({"n": len(polls) + 1, "t_offset_s": off, "t_end_offset_s": round(clock() - t0, 3), "verdict": "observation_timed_out" if dl else "observation_failed", "error_class": e.__class__.__name__})
            else:
                end = round(clock() - t0, 3)
                polls.append({"n": len(polls) + 1, "t_offset_s": off, "t_end_offset_s": end, "verdict": verdict})
                if end > w:
                    overruns.append({"poll": len(polls), "over_s": round(end - w, 3)})
                if verdict == "effect" and end <= w:
                    result, evidence = "effect_observed", ev
                    break
                if verdict == "effect":                                # completed after the window: shows the state then, not an in-window effect
                    ambiguous += 1
                elif verdict == "unobservable":
                    result, reason = "indeterminate", (ev or {}).get("reason") or "no observable effect predicate for this action"
                    break
                elif verdict == "ambiguous":
                    ambiguous += 1
                elif verdict == "no_effect":
                    no_effect += 1
            if clock() - t0 + iv > w:
                break
            sleep(iv)
    finally:
        if bind_deadline:
            bind_deadline(None)
    if result is None:
        in_window = any(x["verdict"] == "no_effect" and x["t_end_offset_s"] <= w for x in polls)
        if in_window and not ambiguous and not errors:
            result = "effect_not_observed_in_window"
        elif no_effect and not in_window and not ambiguous and not errors:
            result, reason = "indeterminate", f"every observation that showed no effect completed after the {w:g} s window (a slow read): it shows the state then, not during the window"
        elif ambiguous or errors or timed_out:
            result, reason = "indeterminate", f"incomplete or conflicting evidence: {ambiguous} ambiguous or late, {errors} failed and {timed_out} cut off at the window's end, in {len(polls)} polls"
            if in_window:
                reason += "; an earlier no-effect observation inside the window exists but later evidence conflicts"
        else:
            result, reason = "indeterminate", "no observation was obtained"
    return {"result": result, "reason": reason, "window_s": w, "interval_s": iv, "polls": polls, "elapsed_s": round(clock() - t0, 3), "evidence": evidence,
            "calls_bounded_by_deadline": bool(bind_deadline), "overruns": overruns, "overrun_s": max([o["over_s"] for o in overruns] or [0]),
            "delivery_status": "unknown_delivery", "replay_allowed": False, "notes": list(LATE_NOTES)}


# ---- authorization of recovery and verified re-entry ---------------------------------------------------------------------------------
def recovery_block(auth):
    return (auth or {}).get("recovery") or {}


def validate_recovery_authorization(auth, policy):
    """Problems with the `recovery` block of a run authorization (empty list = valid or absent). Routes may only name steps the policy allows."""
    blk = recovery_block(auth)
    if not blk:
        return []
    why = []
    if blk.get("schema") != AUTH_SCHEMA:
        why.append(f"recovery.schema must be {AUTH_SCHEMA}")
    allowed = set(policy["reentry"]["allowed_actions"])
    for r in blk.get("reentry") or []:
        if not (isinstance(r.get("route_id"), str) and r["route_id"]):
            why.append("every re-entry route needs a route_id")
        if not (r.get("case_id") == "*" or (isinstance(r.get("case_id"), str) and r["case_id"])):
            why.append(f"route {r.get('route_id')!r} needs a case_id or '*'")
        steps = r.get("steps")
        if not (isinstance(steps, list) and steps):
            why.append(f"route {r.get('route_id')!r} lists no steps")
            continue
        if len(steps) > policy["reentry"]["max_steps_per_route"]:
            why.append(f"route {r.get('route_id')!r} has {len(steps)} steps; the policy allows {policy['reentry']['max_steps_per_route']}")
        for s in steps:
            if s.get("action") == "activate":
                why.append(f"route {r.get('route_id')!r}: 'activate' is ambiguous and refused; the only activation step is 'activate_app' (application activation, no control is tapped or operated)")
            elif s.get("action") not in REENTRY_ACTIONS:
                why.append(f"route {r.get('route_id')!r} names the step {s.get('action')!r}; only back, activate_app and launch can be re-entry steps")
            elif s["action"] not in allowed:
                why.append(f"route {r.get('route_id')!r} names {s['action']!r}, which the policy does not allow")
            extra = sorted(set(s) - STEP_FIELDS)
            if extra:
                why.append(f"route {r.get('route_id')!r} step {s.get('action')!r} carries {extra}; a re-entry step has no control, selector, coordinate, text or value")
        if r.get("max_uses") is not None and not (isinstance(r["max_uses"], int) and r["max_uses"] >= 1):
            why.append(f"route {r.get('route_id')!r}: max_uses must be a positive integer")
    if "fault_window" in blk:
        why.append("fault injection is never configured in the run authorization; it needs its own authorization (me.fault-authorization/1, option --fault-authorization)")
    pu = blk.get("prior_unresolved", [])
    if not isinstance(pu, list):
        why.append("recovery.prior_unresolved must be a list")
        pu = []
    for d in pu:
        if not (isinstance(d, dict) and set(d) <= {"run_id", "key", "decision", "reviewed_by", "reason"} and isinstance(d.get("run_id"), str) and d["run_id"] and isinstance(d.get("key"), str) and d["key"]):
            why.append("every recovery.prior_unresolved entry needs run_id, key, decision and nothing else except reviewed_by and reason")
        elif d.get("decision") not in ("preconditions_reestablished", "reviewed_accept"):
            why.append("prior_unresolved decision must be preconditions_reestablished or reviewed_accept")
        elif d["decision"] == "reviewed_accept" and not (str(d.get("reviewed_by") or "").strip() and str(d.get("reason") or "").strip()):
            why.append("a reviewed_accept decision needs reviewed_by and a reason")
    xa = blk.get("action_attempts_after_not_dispatched", 0)
    if not (isinstance(xa, int) and not isinstance(xa, bool) and 0 <= xa <= policy["action_attempts"]["max_extra_attempts_after_not_dispatched"]):
        why.append(f"action_attempts_after_not_dispatched must be an integer from 0 to {policy['action_attempts']['max_extra_attempts_after_not_dispatched']}")
    le = blk.get("late_effect")
    if le is not None:
        lim = policy["late_effect"]
        w, iv = le.get("window_s", lim["window_s"]), le.get("interval_s", lim["interval_s"])
        if not (isinstance(w, (int, float)) and isinstance(iv, (int, float)) and lim["min_interval_s"] <= iv <= w <= lim["max_window_s"]):
            why.append("recovery.late_effect must stay within the policy bounds (min_interval_s <= interval_s <= window_s <= max_window_s)")
    return why


def routes_for(auth, case_id):
    return [r for r in recovery_block(auth).get("reentry") or [] if r.get("case_id") in (case_id, "*")]


def run_reentry(route, ctx):
    """Execute ONE authorized route and verify every step. ctx is a dict:
    case_id, package, policy, ledger, budgets, decisions, valid() -> (ok, why), observe() -> (family, foreground_package) [may raise EngineError],
    perform: {action: callable}, expected_family (str prefix or None), trigger (what led here).
    Outcomes: reentry_verified | reentry_performed_target_unverified | reentry_not_reached | reentry_refused | reentry_stopped_unknown_delivery |
    reentry_stopped_not_dispatched | reentry_stopped_invalid | reentry_left_application | reentry_interrupted. No step is ever repeated; an unknown delivery stops the route."""
    pol, case, rid = ctx["policy"], ctx["case_id"], route["route_id"]
    out = {"route_id": rid, "case_id": case, "trigger": ctx.get("trigger"), "steps": [], "expected_family": ctx.get("expected_family"), "reached_family": None, "outcome": None, "reason": None,
           "scope": "screen_only", "notes": ["reaching the expected screen does not establish restoration of account, storage, server or session state",
                                             "the uncertainty of the action that led here is unchanged; dependent cases verify their own conditions before they run"]}

    def finish(outcome, reason=None):
        out["outcome"], out["reason"] = outcome, reason
        ctx["decisions"].record(ctx.get("trigger") or "reentry", {"class": "reentry"}, ["record_only", "authorized_reentry_route"], f"route:{rid}", "run authorization recovery.reentry", outcome, case_id=case, steps=[s["action"] for s in out["steps"]], reason=reason)
        return out

    ok, why = ctx["valid"]()
    if not ok:
        return finish("reentry_refused", f"start condition: {why}")
    max_uses = min(route.get("max_uses") or pol["reentry"]["max_routes_per_case"], pol["reentry"]["max_routes_per_case"])
    if not ctx["budgets"].try_consume("reentry_routes_case", case, max_uses, rid):
        return finish("reentry_refused", "the re-entry budget of this case is exhausted")
    if not ctx["budgets"].try_consume("reentry_routes_run", "", pol["reentry"]["max_routes_per_run"], rid):
        return finish("reentry_refused", "the re-entry budget of this run is exhausted")
    try:
        fam, fg = ctx["observe"]()
    except EngineError as e:
        return finish("reentry_refused", f"start condition: the screen could not be observed ({e.__class__.__name__})")
    out["start"] = {"family": fam, "foreground": fg}
    for i, step in enumerate(route["steps"], 1):
        act = step["action"]
        ok, why = ctx["valid"]()
        if not ok:
            return finish("reentry_stopped_invalid", why)
        if act not in pol["reentry"]["allowed_actions"] or act not in ctx["perform"]:
            return finish("reentry_refused", f"step {i} ({act}) is not available or not allowed")
        if step.get("package") not in (None, ctx["package"]):
            return finish("reentry_refused", f"step {i}: the step names a package other than the target application")
        if act == "back" and fg != ctx["package"]:
            return finish("reentry_refused", f"step {i}: Back is not applied while the foreground is not the target application ({fg!r})")
        if not ctx["budgets"].try_consume("reentry_steps", f"{case}|{rid}", pol["reentry"]["max_steps_per_route"], f"step {i}"):
            return finish("reentry_refused", "the step budget of this route is exhausted")
        key = f"{case}|reentry|{rid}|{i}"
        st = {"n": i, "action": act, "ledger_key": key}
        out["steps"].append(st)
        try:
            ctx["ledger"].dispatch(key, f"reentry:{act}", ctx["perform"][act], reverified=True)
        except ReplayRefused as e:
            st["delivery"] = "not_attempted"
            return finish("reentry_refused", str(e))
        except EngineError as e:
            c = classify_dispatch_error(e, pol)
            st["delivery"] = c["delivery"]
            return finish("reentry_stopped_not_dispatched" if c["delivery"] == "not_dispatched_proven" else "reentry_stopped_unknown_delivery", f"{e.__class__.__name__}: {str(e)[:100]} (the step is not repeated)")
        except BaseException as e:                                       # cancellation or an unexpected failure inside a step: the ledger holds an unknown delivery; the record of the route is kept
            st["delivery"] = "unknown_delivery"
            e.reentry = finish("reentry_interrupted", f"{e.__class__.__name__} during step {i}; the step is not repeated")
            raise
        st["delivery"] = "delivered"
        try:
            fam, fg = ctx["observe"]()
        except EngineError as e:
            st["observation"] = "unavailable"
            return finish("reentry_not_reached", f"step {i} was delivered; the result could not be observed ({e.__class__.__name__})")
        st["result"] = {"family": fam, "foreground": fg}
        out["reached_family"] = fam
        if fg != ctx["package"] and act == "back":
            return finish("reentry_left_application", f"after step {i} the foreground is {fg!r}")
        exp = ctx.get("expected_family")
        if exp and fam and (fam.startswith(exp) or exp.startswith(fam[:8])) and fg == ctx["package"]:
            return finish("reentry_verified")
    if ctx.get("expected_family"):
        return finish("reentry_not_reached", "the last step did not reach the expected screen family")
    return finish("reentry_performed_target_unverified", "no expected screen was named; every step was individually verified")


# ---- diagnostics helpers -------------------------------------------------------------------------------------------------------------
def kind_of_step(step):
    """The counting kind of a delivered step: tap, input, back, scroll, swipe, long_press, or the guarded operation name."""
    return step.get("action") or "unknown"


def actions_by_kind(results):
    """Delivered, unknown-delivery and not-attempted steps by kind (scroll counts each delivered attempt). Existing counters keep their meaning."""
    d, u, n = collections.Counter(), collections.Counter(), collections.Counter()
    for r in results:
        for st in r.get("steps") or []:
            k = kind_of_step(st)
            if st.get("delivery") == "delivered":
                d[k] += max(1, len((st.get("scroll") or {}).get("attempts") or [])) if k == "scroll" else 1
            elif st.get("delivery") == "unknown_delivery":
                u[k] += 1
            elif st.get("delivery") == "not_attempted":
                n[k] += 1
    return {"delivered": dict(sorted(d.items())), "unknown_delivery": dict(sorted(u.items())), "not_attempted": dict(sorted(n.items())),
            "note": "delivered counts include taps, input, Back, scrolls (each delivered attempt), swipes, long-presses and guarded operations; `gestures_delivered` counts only scroll, swipe and long-press"}


# ---- read-only report of a finished run ----------------------------------------------------------------------------------------------
def recovery_report(run_dir):
    """What a run's recovery records say (read-only: nothing is opened for writing, so a sealed run is not modified; an unresolved intent is reported as such)."""
    keys = {}
    for rec in read_jsonl(os.path.join(run_dir, LEDGER_FILE)):
        k = rec.get("key")
        if not k:
            continue
        v = keys.setdefault(k, {"status": None, "kind": rec.get("kind"), "attempts": 0})
        if rec.get("event") == "intent":
            v["status"], v["attempts"] = "intent_recorded", v["attempts"] + 1
        elif rec.get("status"):
            v["status"] = rec["status"]
    by = collections.defaultdict(collections.Counter)
    for v in keys.values():
        by[v["status"] or "unknown"][v["kind"] or "unknown"] += 1
    budget = collections.Counter()
    refused = collections.Counter()
    for rec in read_jsonl(os.path.join(run_dir, BUDGET_FILE)):
        (budget if rec.get("event") == "consume" else refused)[rec.get("scope")] += 1
    dec = read_jsonl(os.path.join(run_dir, DECISION_FILE))
    tim = [x for x in read_jsonl(os.path.join(run_dir, TIMING_FILE)) if "op" in x]
    return {"run_dir": run_dir, "ledger": {s: dict(sorted(c.items())) for s, c in sorted(by.items())}, "unresolved_intents": sorted(k for k, v in keys.items() if v["status"] == "intent_recorded"),
            "budgets_consumed": dict(budget), "budget_refusals": dict(refused),
            "decisions": [{"seq": d.get("seq"), "trigger": d.get("trigger"), "classification": (d.get("classification") or {}).get("class") if isinstance(d.get("classification"), dict) else [c.get("class") for c in d.get("classification") or []],
                           "chosen": d.get("chosen"), "result": d.get("result"), "authority": d.get("authority")} for d in dec],
            "timing": {"calls": len(tim), "failed": sum(1 for x in tim if not x["ok"]), "max_s": max([x["duration_s"] for x in tim] or [0]), "stall_suspected": sum(1 for x in tim if x.get("stall_suspected"))},
            "note": "structural records only; no values; a long call is a suspected stall of unestablished cause"}


# ---- exploration integration ---------------------------------------------------------------------------------------------------------
class ExplorationRecovery:
    """The same ledger, budgets, decisions and timing for exploration runs (runtime-led and agent-led). The policy comes from ME_RECOVERY_POLICY (a file path) or the built-in values."""

    def __init__(self, run_path, policy=None, clock=time.time):
        self.policy = policy or load_policy(os.environ.get("ME_RECOVERY_POLICY") or None)
        self.clock, self.run_path = clock, run_path
        self.ledger, self.budgets = DeliveryLedger(run_path, self.policy, clock), Budgets(run_path, clock)
        self.decisions, self.timing = DecisionLog(run_path, clock), TimingLog(run_path, self.policy, clock)
        self.token, self.seq = f"{int(clock() * 1000):x}", 0

    def next_key(self, prefix="x"):
        self.seq += 1
        return f"{prefix}|{self.token}|{self.seq}"


class RecordingEngine:
    """Wraps an engine for exploration: every device action goes through the delivery ledger (intent before the call; an interruption or an unknown failure is an unknown delivery),
    and observations are timed. Behaviour is otherwise unchanged: no retry is added and no action is ever resent."""
    DEVICE = ("tap", "back", "scroll", "swipe", "long_press", "input_text", "activate")   # engine method names; engine.activate is application activation
    READ = ("observe", "screenshot", "window_info")

    def __init__(self, engine, rcv):
        self._e, self._r = engine, rcv

    def __getattr__(self, name):
        attr = getattr(self._e, name)
        if name in self.DEVICE and callable(attr):
            def dev(*a, **k):
                return self._r.ledger.dispatch(self._r.next_key("e"), name, lambda: attr(*a, **k))
            return dev
        if name in self.READ and callable(attr):
            def rd(*a, **k):
                t0 = self._r.clock()
                try:
                    out = attr(*a, **k)
                except EngineError as e:
                    self._r.timing.record(name, False, self._r.clock() - t0, e.__class__.__name__)
                    raise
                self._r.timing.record(name, True, self._r.clock() - t0)
                return out
            return rd
        return attr


# ---- fault injection: a separate, exact authorization --------------------------------------------------------------------------------
FAULT_SCHEMA = "me.fault-authorization/1"


def fault_problems(fa, policy, auth, identity, now=None):
    """Problems that refuse a fault authorization (empty = valid). Fault injection is a TEST facility: it is available only for packages the external policy lists as fixtures
    (default: none), only with this separate authorization, bound to the exact fixture build, device, case, step and stage, single activation, bounded wait, listed signals only."""
    now = time.time() if now is None else now
    why = []
    if not isinstance(fa, dict) or fa.get("schema") != FAULT_SCHEMA:
        return [f"the fault authorization must be a JSON object with schema {FAULT_SCHEMA}"]
    allowed_keys = {"schema", "fault_id", "authorized_by", "expires_at_epoch", "kind", "case_id", "step", "stage", "max_wait_s", "budget", "binding", "permitted_signals", "note"}
    extra = sorted(set(fa) - allowed_keys)
    if extra:
        why.append(f"unknown fields {extra}")
    fi = policy["fault_injection"]
    for k in ("fault_id", "authorized_by"):
        if not (isinstance(fa.get(k), str) and fa[k].strip()):
            why.append(f"{k} is required")
    if not (isinstance(fa.get("expires_at_epoch"), (int, float)) and not isinstance(fa.get("expires_at_epoch"), bool) and fa["expires_at_epoch"] > now):
        why.append("expires_at_epoch is required and must be in the future")
    if fa.get("kind") != "pause":
        why.append("kind must be pause (the only supported fault facility: a bounded pause at an exact point; the fault itself is applied by the audited signal tool)")
    if fa.get("stage") not in ("before_intent", "after_intent"):
        why.append("stage must be before_intent or after_intent")
    if not (isinstance(fa.get("step"), int) and not isinstance(fa.get("step"), bool) and fa["step"] >= 1) or not (isinstance(fa.get("case_id"), str) and fa["case_id"]):
        why.append("case_id and step are required")
    if not (isinstance(fa.get("max_wait_s"), (int, float)) and not isinstance(fa.get("max_wait_s"), bool) and 0 < fa["max_wait_s"] <= fi["max_wait_s"]):
        why.append(f"max_wait_s must be a number from 0 to {fi['max_wait_s']}")
    if fa.get("budget") != {"max_activations": 1}:
        why.append("budget must be exactly {\"max_activations\": 1}")
    b = fa.get("binding") or {}
    if not (isinstance(b, dict) and set(b) == {"package", "serial", "apk_sha256"} and all(isinstance(b[k], str) and b[k] for k in b)):
        why.append("binding must hold package, serial and apk_sha256")
    else:
        if b["package"] not in fi["allowed_packages"]:
            why.append("fault injection is not available for this package (the external policy lists the fixture packages that allow it; the default list is empty)")
        if b["package"] != (auth or {}).get("package") or b["package"] != (identity or {}).get("package"):
            why.append("the binding package differs from the run authorization or the verified identity")
        if b["serial"] != ((auth or {}).get("device") or {}).get("serial") or b["serial"] != (identity or {}).get("serial"):
            why.append("the binding serial differs from the run authorization or the verified device")
        if b["apk_sha256"] != ((auth or {}).get("build") or {}).get("apk_sha256") or b["apk_sha256"] != (identity or {}).get("apk_sha256"):
            why.append("the binding apk_sha256 differs from the run authorization or the installed build")
    if fa.get("case_id") not in [c.get("case_id") for c in (auth or {}).get("cases") or []]:
        why.append("the fault case is not a case of this run authorization")
    ps = fa.get("permitted_signals")
    if not (isinstance(ps, list) and ps and all(isinstance(x, dict) and set(x) == {"role", "signal"} and x["role"] in fi["allowed_roles"] and x["signal"] in fi["allowed_signals"] for x in ps)):
        why.append("permitted_signals must list role and signal pairs within the policy")
    return why


# ---- unresolved actions of earlier runs ----------------------------------------------------------------------------------------------
def run_dirs_with_ledger(roots, max_depth=10):
    """Every run directory (a directory holding manifest.json or a delivery ledger) under the given roots that has a delivery ledger. A root may be a runs directory or a tree of them (the project runs tree), so another
    runs directory under the same tree does not hide an earlier unresolved action. Read-only; run directories are not descended into."""
    seen, out = set(), []
    for root in ([roots] if isinstance(roots, str) else list(roots)):
        root = os.path.realpath(root)
        base_depth = root.rstrip(os.sep).count(os.sep)
        for dp, dn, fn in os.walk(root):
            if dp.count(os.sep) - base_depth >= max_depth:
                dn[:] = []
            has_ledger = os.path.exists(os.path.join(dp, LEDGER_FILE))
            if "manifest.json" in fn or has_ledger:                          # a run directory (a torn one without a manifest still counts when it holds a ledger)
                dn[:] = []
                if has_ledger and dp not in seen:
                    seen.add(dp); out.append(dp)
    return sorted(out, key=lambda d: (os.path.basename(d), d))


def scan_unresolved(runs_dir, package=None, serial=None, exclude=()):
    """Read-only. Actions of OTHER runs in `runs_dir` (same package and, when known, same device) whose delivery is unresolved: `unknown_delivery`, or an intent without an outcome
    (a run killed during dispatch). Nothing is reclassified or written. -> list of {run_id, run_state, key, case_id, kind, status}."""
    out, superseded = [], set()
    for rd in run_dirs_with_ledger(runs_dir):
        n = os.path.basename(rd)
        if n in exclude:
            for rec in read_jsonl(os.path.join(rd, LEDGER_FILE)):          # the excluded (current) run still supersedes what its own tokens name
                for rp in rec.get("replay_of") or []:
                    superseded.add((rp.get("run_id"), rp.get("key")))
            continue
        try:
            man = json.load(open(os.path.join(rd, "manifest.json")))
        except (OSError, ValueError):
            man = {}
        pkg = (man.get("target") or {}).get("package")
        ser = ((man.get("device") or {}).get("serial")) or None
        if not ser:
            try:
                ser = json.load(open(os.path.join(rd, "exec", "identity.json"))).get("serial")
            except (OSError, ValueError):
                ser = None
        if package and pkg and pkg != package:
            continue
        if serial and ser and ser != serial:
            continue
        keys = {}
        for rec in read_jsonl(os.path.join(rd, LEDGER_FILE)):
            k = rec.get("key")
            if not k:
                continue
            v = keys.setdefault(k, {"status": None, "kind": rec.get("kind")})
            if rec.get("event") == "intent":
                v["status"] = "intent_recorded"
                for rp in rec.get("replay_of") or []:                      # an owner-authorized replay of an earlier unknown lifecycle step supersedes it (recorded in the replaying run, never silently)
                    superseded.add((rp.get("run_id"), rp.get("key")))
            elif rec.get("status") in ("delivered", "not_dispatched_proven", "unknown_delivery"):
                v["status"] = rec["status"]
        state = "finished" if man.get("status") in ("completed", "failed", "partial", "finished", "stopped") or man.get("finished_at") else "unfinished"
        for k, v in sorted(keys.items()):
            if v["status"] in ("unknown_delivery", "intent_recorded"):
                out.append({"run_id": n, "run_state": state, "run_package": pkg, "run_serial": ser, "key": k, "case_id": k.split("|", 1)[0] if not k.startswith(("e|", "a|", "lc|")) else None,
                            "kind": v["kind"], "status": "unknown_delivery" if v["status"] == "unknown_delivery" else "unresolved_intent"})
    return [u for u in out if (u["run_id"], u["key"]) not in superseded]


def prior_for_case(prior, case_id, dependencies=()):
    """Earlier unresolved actions that must be decided before a case runs. Relatedness is NOT decided by the case id or the action key: a new case id, a new revision, another runs directory or another
    execution mode (QA, exploration, agent) must not hide a materially relevant earlier possible effect, and a different key is no evidence that the effect is irrelevant. So every unresolved
    action of the same package (and, when known, the same device) relates to the case; `related_by` says how it was found. Only lifecycle steps (`lc|` keys: process state, gated separately)
    and other packages or devices are outside. What can release an action is an explicit decision, never a difference of identifiers."""
    deps, out = set(dependencies or ()), []
    for u in prior:
        if str(u.get("key") or "").startswith("lc|"):
            continue
        cid = u.get("case_id")
        by = "same_case" if cid and cid == case_id else ("dependency" if cid and cid in deps else ("other_case_same_package_device" if cid else "exploration_or_agent_action_same_package_device"))
        out.append(dict(u, related_by=by))
    return out


def prior_decision(blk, unresolved):
    return next((d for d in (blk.get("prior_unresolved") or []) if d.get("run_id") == unresolved["run_id"] and d.get("key") == unresolved["key"]), None)


SCREEN_PRECONDITIONS = ("screen_family", "screen_texts")
STORAGE_PRECONDITIONS = ("storage_keys_absent", "storage_file_has_no_keys")
NAVIGATION_KINDS = ("tap", "back", "scroll", "swipe", "long_press")


def effect_class(u, specs_by_case):
    """What the earlier possible effect could have been, from the DECLARED effect of the spec step and the kind of action (never from the outcome, which is unknown):
    `screen_only` (a re-entry step), `navigation` (a tap/Back/scroll/swipe/long-press whose step declares persistent_change false), `persistent` (declared true, an input, a cleanup or
    guarded operation) or `unknown` (effect not established, spec or step not available: the usual case for Phase 15 specs, which declare 'unknown')."""
    kind, key = str(u.get("kind") or ""), str(u.get("key") or "")
    if kind.startswith("reentry:") or "|reentry|" in key:
        return "screen_only"
    parts = key.split("|")
    cid = u.get("case_id")
    if len(parts) < 3 or not cid:
        return "unknown"
    ph = parts[1]
    if ph[:1] == "c":
        return "persistent"                                                      # a cleanup step exists to change state
    if ph[:1] != "p" or not ph[1:].isdigit():
        return "unknown"
    st = next((x for x in (specs_by_case.get(cid) or {}).get("steps") or [] if x.get("n") == int(ph[1:])), None)
    if st is None:
        return "unknown"
    pc = (st.get("effects") or {}).get("persistent_change")
    if kind == "input" or st.get("action") == "input":
        return "persistent"
    if kind in NAVIGATION_KINDS and pc is False:
        return "navigation"
    if pc is True:
        return "persistent"
    return "unknown"


def prior_gate(prior, case_id, spec, specs_by_case, blk):
    """Pure decision for one case (no device, no engine): which earlier unresolved actions relate to it and whether the run authorization resolves each one.
    `preconditions_reestablished` is accepted only when the case verifies a condition RELEVANT to the earlier possible effect: a screen predicate for a navigation-only effect, a stored-state
    predicate for a declared persistent effect; an effect that is not established (`unknown`) is never resolved by a precondition (only by `reviewed_accept`, which keeps the uncertainty)."""
    deps = [d.get("case_id") if isinstance(d, dict) else d for d in spec.get("dependencies") or []]
    rel = prior_for_case(prior, case_id, deps)
    pres = {p.get("type") for p in spec.get("preconditions") or []}
    out = {"related": rel, "missing": [], "insufficient": [], "accepted": []}
    for u in rel:
        d = prior_decision(blk, u)
        if d is None:
            out["missing"].append(u); continue
        cls = effect_class(u, specs_by_case)
        if d["decision"] == "reviewed_accept":
            out["accepted"].append((u, d, cls, None)); continue
        if cls == "screen_only" or cls == "navigation":
            ok, need, why = bool(pres & set(SCREEN_PRECONDITIONS)), SCREEN_PRECONDITIONS, "a screen predicate"
        elif cls == "persistent":
            ok, need, why = bool(pres & set(STORAGE_PRECONDITIONS)), STORAGE_PRECONDITIONS, "a stored-state predicate"
        else:
            ok, need, why = False, (), "nothing: the earlier possible effect is not established as navigation-only or as a declared persistent change"
        if ok:
            out["accepted"].append((u, d, cls, sorted(pres & set(need))))
        else:
            out["insufficient"].append((u, cls, why))
    return out
