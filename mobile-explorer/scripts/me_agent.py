"""Agent-led exploration (Phase 4, substage 4b): a local session service that captures evidence, validates and performs ONE requested action per call,
records the result and returns control to the agent (Claude), which chooses every step.

What the service does:  capture, compare states, validate (safety, staleness, authorization), execute exactly the requested action, verify the outcome,
persist memory, report candidates and capabilities.
What it never does:     choose a branch, scroll to find more, continue exploring, press a key or tap nothing that was requested. Every device-affecting
engine call goes through `AuditedEngine`, which refuses calls made outside a client request and logs each call with the request that caused it.

The mechanisms (identity, safety policy, dialog assessment, evidence, memory) are those of the runtime-led explorer (`me_dfs.GraphExplorer`, used as a library;
its `explore()` is disabled here). The runtime-led mode is unchanged.
"""
import collections, contextlib, hashlib, json, os, secrets, socket, struct, time
from me_engine import EngineError, UIEngine
from me_dfs import GraphExplorer, DIALOG_KINDS, ROW_TOL, PERMISSION_PACKAGES
from me_run import iso
import me_state as S

MEMORY_SCHEMA = "me.agent-memory/1"
NAV_ACTIONS = ("tap", "type", "scroll", "back", "activate", "restore")
ACTIONS = ("tap", "type", "scroll", "back", "activate", "restore", "mark", "stop")
DIRECTIONS = ("up", "down", "left", "right")
MARK_KINDS = ("unsupported_action", "out_of_scope", "note")
REASON_MAX = 200
LINK_RETRIES = 3                      # bounded recovery of read-only calls after a link drop (tunnel re-opened); a sent action is never retried
KEEPALIVE_S = {"appium": 25.0}        # Appium ends a session after 60 s without a command; a read-only observation between decisions keeps it alive
VIEW_ALPHABET = "ACDEFGHJKLMNPQRSTUVWXYZ2345679"        # no 0 O 1 I 8 B: glyphs that are easy to confuse in a small banner
ACTION_DEFS = {
    "tap": {"params": {"element": "E<n> from the latest digest"}, "navigation": True,
            "notes": "one tap at the centre of the element; the element, the screen and the safety policy are re-checked immediately before the tap"},
    "type": {"params": {"element": "E<n> of an editable field"}, "navigation": True,
             "notes": "types the value defined by the input policy rule that identifies the field (the agent never supplies a value); nothing is submitted; "
                      "needs --input-policy at session start"},
    "scroll": {"params": {"container": "C<n>", "direction": "up|down|left|right"}, "navigation": True,
               "notes": "exactly one gesture; never a scan; the result reports whether the content moved and what the engine knows about the end"},
    "back": {"params": {}, "navigation": True, "notes": "one BACK key press (refused while a permission dialog is shown)"},
    "activate": {"params": {}, "navigation": True, "notes": "bring the target app to the foreground (no restart, no data clearing; never answers a permission dialog)"},
    "restore": {"params": {"to": "state id (S0003)", "plan_only": "optional: return the planned steps without acting"}, "navigation": True,
                "notes": "compound recovery along the recorded path to a state the agent names; every step is validated, recorded and verified; stops on an "
                         "unexpected screen, a refusal or an unknown delivery; never replays typing; only steps whose target is visible without scrolling"},
    "mark": {"params": {"kind": "unsupported_action|out_of_scope|note", "element": "optional E<n>", "reason": "text"}, "navigation": False,
             "notes": "records a frontier note (for example an unsupported action) with evidence; performs no device action"},
    "stop": {"params": {"reason": "text", "evidence": "comma separated state ids / capture ids that support the reason"}, "navigation": False,
             "notes": "the agent ends the exploration; the frontier left open is reported, never declared exhausted by this call"},
}
NOT_OFFERED = ["raw coordinates", "shell commands", "arbitrary engine calls", "--allow-risky", "typing a value chosen by the agent", "automatic scroll-until-end",
               "answering permission dialogs"]
ENGINE_NOTES = {
    "appium": {"window_kind": "inferred from the hierarchy", "scroll_end_signal": "provided by the engine", "clickable_scrollable": "from the UiAutomator hierarchy",
               "tree": "UiAutomator tree"},
}


class AgentError(Exception):
    def __init__(self, code, message, **extra):
        super().__init__(message)
        self.code, self.extra = code, extra


# ---- audited engine: nothing reaches the device except through a request ------------------------------------------------------------
class AuditedEngine:
    """Wraps the UI engine. Device-affecting calls (tap, back, scroll, input_text, activate) are allowed only while a request is being served and each one
    is logged with that request's id; a call outside a request is refused and recorded as a violation. Read-only calls pass through."""

    def __init__(self, engine, log, sleep=time.sleep, recovery=None):
        self._e, self._log, self.rid, self.violations, self.calls = engine, log, None, [], 0
        self._sleep, self.recoveries = sleep, 0
        self._rcv, self._ord = recovery, collections.Counter()          # Phase 16: shared delivery ledger, persistent read budget and decision records (None: the Phase 4 behaviour)

    @staticmethod
    def _link_error(e):
        return "unreachable" in str(e)

    def _read(self, name, *args, **kw):
        """Read-only call with a bounded recovery: when the link dropped, re-open the tunnel (engines that can) and try again. Never used for actions."""
        per_call = self._rcv.policy["agent_read_retry"]["per_call"] if self._rcv else LINK_RETRIES
        t0 = time.time()
        for attempt in range(per_call + 1):
            try:
                out = getattr(self._e, name)(*args, **kw)
                if self._rcv:
                    self._rcv.timing.record(name, True, time.time() - t0)
                return out
            except EngineError as e:
                if attempt >= per_call or not self._link_error(e) or not hasattr(self._e, "reconnect_tunnel"):
                    if self._rcv:
                        self._rcv.timing.record(name, False, time.time() - t0, e.__class__.__name__)
                    raise
                if self._rcv and not self._rcv.budgets.try_consume("agent_read_run", "", self._rcv.policy["agent_read_retry"]["per_run"], name):
                    self._rcv.decisions.record("link_error_on_read", {"class": "observation_unavailable"}, ["retry", "stop"], "stop", "recovery policy (agent_read_retry.per_run)", "the run-wide read-retry budget is exhausted", call=name)
                    raise
                if self._rcv:
                    self._rcv.decisions.record("link_error_on_read", {"class": "observation_unavailable"}, ["stop", "reopen_tunnel_and_retry_read_only"], "reopen_tunnel_and_retry_read_only", "recovery policy", f"attempt {attempt + 1}", call=name)
                self.recoveries += 1
                self._log({"t": iso(), "rid": self.rid, "kind": "link_recovery", "call": name, "attempt": attempt + 1, "error": str(e)[:120]})
                self._sleep(2.0)
                with contextlib.suppress(EngineError):
                    self._e.reconnect_tunnel()

    def maintain(self):
        """Engine maintenance between requests: an engine that must re-open its own session periodically (Maestro) does it here, so an idle session survives.
        Not a device action: no screen, key or app is touched."""
        e = self._e
        if hasattr(e, "recycle_if_due") and e.recycle_due():
            self._log({"t": iso(), "rid": None, "kind": "engine_recycle", "engine": getattr(e, "name", "?")})
            e.recycle_if_due()
            return True
        return False

    def observe(self):
        return self._read("observe")

    def screenshot(self):
        return self._read("screenshot")

    def window_info(self, deep=True):
        return self._read("window_info", deep=deep)

    def __getattr__(self, name):
        return getattr(self._e, name)

    @staticmethod
    def _brief(args):
        out = []
        for a in args:
            if isinstance(a, dict):
                out.append({k: a.get(k) for k in ("key", "label", "text", "bounds") if a.get(k) is not None})
            else:
                out.append(a if isinstance(a, (str, int, float, type(None))) else type(a).__name__)
        return out

    def _dev(self, name, args, kw, brief=None):
        entry = {"t": iso(), "rid": self.rid, "call": name, "arg": brief if brief is not None else self._brief(args)}
        if self.rid is None:
            entry["violation"] = "device action outside a client request"
            self.violations.append(entry)
            self._log(entry)
            raise EngineError("refused: a device action is only performed while serving a client request")
        self.calls += 1
        if self._rcv is None:
            self._log(entry)
            return getattr(self._e, name)(*args, **kw)
        self._ord[self.rid] += 1
        key = f"a|{self._rcv.token}|{self.rid}|{self._ord[self.rid]}"            # one key per device call of one request: a request served twice is refused at the send point
        entry["ledger_key"] = key
        self._log(entry)
        return self._rcv.ledger.dispatch(key, name, lambda: getattr(self._e, name)(*args, **kw))

    def tap(self, element):
        return self._dev("tap", (element,), {})

    def back(self):
        return self._dev("back", (), {})

    def scroll(self, container, direction="down", percent=0.6):
        return self._dev("scroll", (container, direction), {"percent": percent}, [self._brief([container])[0], direction])

    def input_text(self, element, text, account=False):
        return self._dev("input_text", (element, text), {"account": True} if account else {}, [self._brief([element])[0], "<account value by reference>" if account else "<value from the input policy>"])

    def activate(self, package):
        return self._dev("activate", (package,), {})


# ---- mechanics: the runtime-led explorer used as a library -------------------------------------------------------------------
class AgentMechanics(GraphExplorer):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.unsupported = []                  # explicit unsupported-action frontiers

    def explore(self):
        raise RuntimeError("agent-led mode never explores on its own: every action is requested by the agent")

    def _finished(self):
        return (self.termination or {}).get("reason") == "agent_stop"

    def _exploration_complete(self):
        return super()._exploration_complete() and not self.unsupported


# ---- view image: a downscaled copy with a code that only reading the image reveals ---------------------------------------------
def make_view(png_bytes, code, version, out_path, max_side=960):
    """Write a JPEG viewing copy (the original screenshot is never modified) with a banner holding `code`. -> (ok, note)."""
    try:
        from PIL import Image, ImageDraw, ImageFont
        import io
        im = Image.open(io.BytesIO(png_bytes)).convert("RGB")
        scale = min(1.0, max_side / max(im.size))
        if scale < 1.0:
            im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))))
        bh = 64
        canvas = Image.new("RGB", (max(im.width, 480), im.height + bh), (20, 20, 20))      # the banner stays readable whatever the screenshot size
        canvas.paste(im, (0, 0))
        d = ImageDraw.Draw(canvas)
        try:
            font = ImageFont.load_default(size=44)
        except TypeError:
            font = ImageFont.load_default()
        d.text((12, im.height + 8), f"ME VIEW {code}  v{version}", fill=(255, 255, 255), font=font)
        canvas.save(out_path, "JPEG", quality=72)
        return True, f"{canvas.width}x{canvas.height} (original {int(im.width / scale)}x{int(im.height / scale)})"
    except Exception as e:                                          # no Pillow or an unreadable image: reported, never silently degraded
        return False, f"{type(e).__name__}: {e}"[:160]


def _short(s, n=60):
    s = " ".join(str(s or "").split())
    return s if len(s) <= n else s[:n - 1] + "…"


# ---- the session ----------------------------------------------------------------------------------------------------------------
class AgentSession:
    def __init__(self, engine, run, package, recorder_factory, activity=None, deny_pattern=None, input_policy=None, dialog_exceptions=None, settle_s=1.0,
                 allow_text_only=False, allow_engines=(), engine_name="engine", engine_factory=None, scope=None, idle_s=1200.0, clock=time.monotonic,
                 sleep=time.sleep, log=None, policy_info=None, resume_from=None, control_exceptions=None, device_serial=None, auth_flow=None, environ=None, snapshot_fn=None, recovery_policy=None):
        self.run, self.package, self.activity, self.scope = run, package, activity, scope
        self.snapshot_fn, self.snapshots = snapshot_fn, []       # a read-only storage collector bound to this session's device, package and run (None: the session cannot take one)
        # Scoped control exceptions (policy `control_actions`): each lifts ONLY the toggle exclusion for one named control, on one screen, of one package, on one device,
        # for at most `max_taps` taps in this session. Destructive/deny rules, dialogs and every other control are unchanged. Never applied to a resumed session.
        self.control_exceptions = [dict(x, used=0) for x in (control_exceptions or [])] if resume_from is None else []
        self.device_serial = device_serial
        # Scoped account policy (policy key `auth_flow`, Phase 8): the credential fields of ONE login form and the submit / logout controls of ONE approved account, on one screen of one
        # package on one device. Values are references to environment variables, resolved at the moment of typing and never written anywhere; resumed sessions get none.
        self.auth_flow = [dict(x, typed={}, taps={}) for x in (auth_flow or [])] if resume_from is None else []
        self.environ = environ if environ is not None else os.environ
        self._last_secret = None
        os.makedirs(run.p("agent"), exist_ok=True)
        os.makedirs(run.p("views"), exist_ok=True)
        import me_recovery
        self.rcv = me_recovery.ExplorationRecovery(run.path, recovery_policy)
        self.engine = AuditedEngine(engine, lambda e: run.append_jsonl("agent/device-calls.jsonl", e), sleep=sleep, recovery=self.rcv)
        self.engine_name, self.engine_factory, self.allow_engines = engine_name, engine_factory, tuple(allow_engines)
        self._recorder_factory = recorder_factory
        self._log = log or (lambda m: None)
        self.settings = {"settle_s": settle_s, "allow_text_only": bool(allow_text_only), "deny_pattern": deny_pattern, "policy": policy_info,
                         "input_policy": input_policy.public() if input_policy else None}
        self.recorder = recorder_factory(self.engine)
        self.m = AgentMechanics(self.engine, run, package, None, False, deny_pattern, settle_s, log=self._log, recorder=self.recorder, scroll=False,
                                input_policy=input_policy, back_actions=True, dialog_exceptions=dialog_exceptions, sleep=sleep, clock=clock)
        self.m.recovery_ctx = self.rcv
        self.clock, self.idle_s, self.last_activity, self.t_start = clock, (None if not idle_s else float(idle_s)), clock(), clock()
        self.rid = 0
        self.version, self.digest = 0, None
        self.cur = None                        # current state id (None until the first capture or after an unknown screen)
        self.view_codes = {}                   # version -> code (the code appears only inside the viewing image)
        self.offs, self.epoch, self.cov = {}, {}, {}
        self.decisions, self.refusals, self.requests = 0, [], 0
        self.recent = []
        self.done, self.final = False, None
        self.resume_info = None
        self._resume_from = resume_from
        self._started = False
        self.stop_info = None
        self.last_engine_io, self.keepalives = clock(), 0

    # ---- bookkeeping ----------------------------------------------------------------------------------------------------------
    def _req_log(self, rec):
        self.run.append_jsonl("agent/requests.jsonl", rec)

    def _decision(self, rec):
        self.decisions += 1
        rec = {"step": self.decisions, "t": iso(), **rec}
        self.run.append_jsonl("agent/decisions.jsonl", rec)
        self.recent = (self.recent + [rec])[-8:]
        return rec

    def idle_remaining(self):
        return None if self.idle_s is None else max(0.0, self.idle_s - (self.clock() - self.last_activity))

    # ---- start / resume -------------------------------------------------------------------------------------------------------
    def start(self):
        """Take the first capture and register the screen. When resuming, load the previous memory first (the device is observed, not changed)."""
        if self._resume_from:
            self.m.resume_from(self._resume_from)
            self.m._load_memory()
            extra = os.path.join(self._resume_from, "agent-memory.json")
            prev = {}
            with contextlib.suppress(OSError, ValueError):
                prev = json.load(open(extra))
            self.refusals = prev.get("refusals", [])[-50:]
            self.m.unsupported = prev.get("unsupported_frontiers", [])
            self.decisions = int(prev.get("decisions", 0))
            self.resume_info = {"from": os.path.basename(self._resume_from.rstrip("/")), "states": len(self.m.order), "decisions_carried": self.decisions,
                                "frontier": len(self.m._frontier()), "note": "memory loaded; the device was observed only; nothing was replayed"}
        self._started = True
        out = self._capture_digest("start" if not self._resume_from else "resume", allow_register=True)
        if self.resume_info is not None:
            self.resume_info["position"] = self.digest["state_ref"]
        self._persist()
        return out

    # ---- capture and digest ---------------------------------------------------------------------------------------------------
    def _capture_digest(self, note, allow_register=False, post=None):
        """Capture (or reuse the capture of an action's outcome) and build the digest the agent receives."""
        if post is None:
            obs, snap = self.m._look(capture=True, note=note)
        else:
            obs, snap = post
            if not obs.get("capture"):
                obs["capture"] = self.recorder.capture(obs, None, None, note, None, snap=snap)
        cid = obs.get("capture")
        fam, dec, det = self.m._resolve(snap)
        state = self.m.states.get(fam)
        created = False
        if state is None and snap["window"]["kind"] != "other_package":
            depth = 0 if not self.m.order else (self.m.by_id[self.cur]["depth"] + 1 if self.cur in self.m.by_id else 1)
            parent = self.cur if self.cur in self.m.by_id else None
            path = [] if not self.m.order else None
            state = self.m._new_state(obs, snap, fam, dec, det, depth, parent, None, path)
            state["arrival"] = "observed_without_a_recorded_action" if self.m.order else "first_capture"
            created = True
        if state is not None:
            self.m._attach(state, cid)
        self.cur = state["id"] if state is not None else None
        rows, dlg = [], None
        if state is not None:
            self._init_offsets(state, obs, snap, created)
            rows, dlg = self._register(state, obs, snap)
            self.m._write_state(state)
        self.version += 1
        code = "".join(secrets.choice(VIEW_ALPHABET) for _ in range(5))
        png = None
        if cid:
            sp = self.recorder.records[cid]["evidence"]["screenshot"].get("path")
            if sp:
                with contextlib.suppress(OSError):
                    png = open(self.run.p(sp), "rb").read()
        view_rel, vnote = None, "no screenshot was captured"
        if png:
            view_rel = f"views/V{self.version:04d}.jpg"
            ok, vnote = make_view(png, code, self.version, self.run.p(view_rel))
            if not ok:
                view_rel = None
        self.view_codes[self.version] = code if view_rel else None
        self.digest = self._build_digest(state, obs, snap, fam, cid, view_rel, vnote, created, rows, dlg)
        return self.digest

    def _init_offsets(self, state, obs, snap, created):
        sid = state["id"]
        for cref in self.m._cref(snap):
            k = (sid, cref)
            if k not in self.cov:
                prev = next((c for c in (state.get("coverage") or []) if c.get("container") == cref), None)      # a record carried over from a resumed run
                if prev is not None:
                    prev.setdefault("end_reported", {})
                    prev.setdefault("identity", {"multi_label_groups": 0, "ambiguous_groups": 0, "merged_same_row": 0})
                    self.cov[k] = prev
                else:
                    rec = {"state": sid, "container": cref, "axis": None, "stop": "not_scanned", "resolved": False, "viewports": 1, "gestures": 0, "stall_k": None,
                           "end_reported": {}, "identity": {"multi_label_groups": 0, "ambiguous_groups": 0, "merged_same_row": 0},
                           "note": "agent-led: the container is scrolled only when the agent requests a gesture; coordinates are relative to the first observed viewport"}
                    self.cov[k] = rec
                    self.m.coverage.append(rec)
                    state.setdefault("coverage", []).append(rec)
                self.offs[k] = (0, 0) if (created and prev is None) else None
            if self.offs.get(k) is None:
                inferred = self._infer_offset(state, snap, cref, obs)
                if inferred is not None:
                    self.offs[k] = inferred

    def _infer_offset(self, state, snap, cref, obs):
        """After re-entering a known screen the container offset is unknown; recover it from a row with a unique key whose absolute position was recorded."""
        sid = state["id"]
        tab = self.m.tab.get(sid, [])
        rows = [r for r in self.m._keys(snap, obs, 0, self.m.positional.get(sid, frozenset())) if r["container"] == cref]
        counts = {}
        for r in rows:
            counts[r["key"]] = counts.get(r["key"], 0) + 1
        for r in rows:
            if counts[r["key"]] != 1:
                continue
            cands = [e for e in tab if e.get("base") == r["key"] and e.get("abs") is not None]
            if len(cands) == 1:
                ay, ax = cands[0]["abs"]
                return (ay - r["bounds"][1], ax - r["bounds"][0])
        return None

    # ---- candidates -----------------------------------------------------------------------------------------------------------
    def _exception_for(self, snap, el):
        """The scoped control exception that applies to `el` on this screen right now, or None. Exact match of device, package, control (content description and
        class) and screen marker (an element with the marker's content description plus its required visible texts); an exhausted exception no longer applies."""
        for x in self.control_exceptions:
            if x["used"] >= x["max_taps"] or x["package"] != self.package or not x["serial"] or x["serial"] != self.device_serial:
                continue
            if x["control_desc"] and (el.get("desc") or "") != x["control_desc"]:
                continue
            if x.get("control_label") and (el.get("label") or "").strip() != x["control_label"]:
                continue
            if not (el.get("class") or "").endswith(x["control_class"]):
                continue
            els = snap["elements"]
            if x["screen_desc"] and not any((e.get("desc") or "") == x["screen_desc"] for e in els):
                continue
            seen = {(e.get("text") or "").strip() for e in els}
            if all(t in seen for t in x["screen_texts"]):
                return x
        return None

    # ---- scoped account policy (Phase 8) ----------------------------------------------------------------------------------------
    def _auth_screen_ok(self, snap, spec):
        els = snap["elements"]
        if spec.get("screen_desc") and not any((e.get("desc") or "") == spec["screen_desc"] for e in els):
            return False
        seen = {(e.get("text") or "").strip() for e in els} | {(e.get("desc") or "").strip() for e in els}
        return all(t in seen for t in spec.get("screen_texts") or [])

    def _auth_base(self, snap, x, spec=None):
        """Package, device and screen. A control may carry its own screen marker (a logout lives on another screen than the login form)."""
        return x["package"] == self.package and bool(x["serial"]) and x["serial"] == self.device_serial and self._auth_screen_ok(snap, spec or x)

    def _auth_field(self, snap, el):
        """-> (flow, field rule) for an editable element that a field rule of the account policy identifies exactly, else None. A rule whose secret is not set in the
        environment, or a field that reached its input budget, gives (flow, None): the field is refused with that reason."""
        for x in self.auth_flow:
            if not self._auth_base(snap, x) or not el.get("editable"):
                continue
            for r in x["fields"]:
                rid = el.get("resource_id") or ""
                if (r.get("resource_id") and rid != r["resource_id"] and rid.split("/")[-1] != r["resource_id"]) or (r.get("desc") and (el.get("desc") or "") != r["desc"]):
                    continue
                if x["typed"].get(r["id"], 0) >= x["max_inputs"] or not self.environ.get(r["secret"].split(":", 1)[1]):
                    return x, None
                return x, r
        return None

    def _auth_control(self, snap, el):
        """-> (flow, control) for a clickable element that an account-policy control names exactly: `submit` only after every credential field was typed, `logout` always."""
        for x in self.auth_flow:
            if el.get("editable"):
                continue
            label = (el.get("desc") or el.get("text") or el.get("label") or "").strip()
            for c in x["controls"]:
                if not self._auth_base(snap, x, c if (c.get("screen_desc") or c.get("screen_texts")) else None):
                    continue
                if label != c["label"] or x["taps"].get(c["label"], 0) >= c["max_taps"]:
                    continue
                if c["kind"] == "submit" and not all(x["typed"].get(r["id"], 0) >= 1 for r in x["fields"]):
                    continue
                return x, c
        return None

    def _auth_control_blocked(self, snap, el):
        """A submit control of the account policy that is NOT usable now (a credential field was not typed yet, or its taps are used): refused with the reason."""
        for x in self.auth_flow:
            if el.get("editable"):
                continue
            label = (el.get("desc") or el.get("text") or el.get("label") or "").strip()
            for c in x["controls"]:
                if not self._auth_base(snap, x, c if (c.get("screen_desc") or c.get("screen_texts")) else None):
                    continue
                if c["kind"] == "submit" and label == c["label"]:
                    if x["taps"].get(label, 0) >= c["max_taps"]:
                        return "the account policy's submit control has no taps left"
                    if not all(x["typed"].get(r["id"], 0) >= 1 for r in x["fields"]):
                        return "the account policy's submit control needs every credential field typed first"
        return None

    def _verdict(self, snap, obs, el, dlg, scoped=True):
        """-> (verdict string, decision tuple or None). The same rules as the runtime-led explorer."""
        m = self.m
        if el["editable"]:
            if dlg is not None:
                return "denied: text input inside a dialog is not supported", ("skipped_input", "text input inside a dialog is not supported")
            hit = self._auth_field(snap, el) if scoped else None
            if hit is not None:
                if hit[1] is None:
                    return "denied: the account policy field is out of budget or its secret reference is not set", ("skipped_input", "account field refused: input budget used or secret reference not set in the environment")
                return f"type: account rule {hit[1]['id']}", None
            flags = ("password",) if m._is_password(snap, el) else ()
            dec, det = (m.input_policy.decide(el, flags) if m.input_policy else ("skip", {"reason": "text input is off (no input policy)"}))
            if dec == "type":
                return f"type: rule {det['rule']}", None
            return "denied: " + det["reason"], ("skipped_input", det["reason"])
        why = m._policy(el)
        if scoped and why is not None and why[0] == "skipped_state_change" and dlg is None and self._exception_for(snap, el) is not None:
            why = None                                              # only the toggle exclusion is lifted, and only for the one control the exception names
        if scoped and why is not None and why[0] in ("skipped_risky", "skipped_destructive") and dlg is None and self._auth_control(snap, el) is not None:
            lab = " ".join(str(el.get(k) or "") for k in ("text", "desc", "label")).strip()
            if not (m.deny and m.deny.search(lab)):                  # a deny pattern still wins; only the risky / logout words are lifted, for the one control the account policy names
                why = None
        label = (el.get("text") or el.get("desc") or el.get("label") or "").strip()
        if scoped and why is None and dlg is None:
            blocked = self._auth_control_blocked(snap, el)
            if blocked:
                why = ("skipped_risky", blocked)
        if why is None and dlg is not None:
            if not dlg["supported"]:
                why = ("skipped_dialog_unsupported", "unsupported or ambiguous dialog: " + dlg["reason"])
            elif not m._dialog_safe(label, snap["window"]["kind"]):
                why = ("skipped_dialog_unsupported", "dialog control is not a clearly understood, non-consequential action")
        if why is None:
            return "ok", None
        if why[0] == "not_actionable":
            return "not_actionable", why
        return f"denied: {why[0]}", why

    def _ident(self, sid, el):
        """Identity of a candidate across viewports: the stable key, plus its absolute position (relative to the first viewport) for rows inside a container.
        -> (entry key, base, abs or None, note)."""
        base = el["key"]
        if el["container"] is None:
            return base, base, None, None
        k = (sid, el["container"])
        off = self.offs.get(k)
        tab = self.m.tab.get(sid, [])
        cands = [e for e in tab if e.get("base") == base]
        if off is not None:
            ay, ax = el["bounds"][1] + off[0], el["bounds"][0] + off[1]
            for e in cands:
                if e.get("abs") is not None and abs(e["abs"][0] - ay) <= ROW_TOL and abs(e["abs"][1] - ax) <= ROW_TOL:
                    return e["key"], base, e["abs"], None
            return f"{base}@{ay}:{ax}", base, (ay, ax), None
        if len(cands) == 1:
            self.cov[k]["identity"]["ambiguous_groups"] += 1
            return cands[0]["key"], base, cands[0].get("abs"), "matched by label and key only: the scroll offset is unknown, it may be a different row with the same label"
        self.cov[k]["identity"]["ambiguous_groups"] += 1
        return f"{base}@u{self.epoch.get(k, 0)}x{len(cands)}", base, None, "scroll offset unknown and rows share a label: identity is uncertain"

    def _register(self, state, obs, snap):
        m = self.m
        sid = state["id"]
        tab = m.tab.setdefault(sid, [])
        is_dialog = snap["window"]["kind"] in DIALOG_KINDS
        dlg = m._dialog_assess(snap, obs) if is_dialog else None
        state["dialog"] = dlg
        if dlg and not dlg["supported"] and not any(b.get("state") == sid and b.get("where") == "dialog" for b in m.blocked):
            m.blocked.append({"state": sid, "where": "dialog", "reason": dlg["reason"], "window_kind": snap["window"]["kind"], "texts": dlg["texts"],
                              "permission_dialog": False, "t": iso()})
        rows = []
        for el in m._keys(snap, obs, 0, m.positional.get(sid, frozenset())):
            verdict, why = self._verdict(snap, obs, el, dlg)
            if verdict == "not_actionable":
                el["_verdict"] = verdict
                rows.append(el)
                continue
            ident, base, ab, note = self._ident(sid, el)
            el["_ident"], el["_verdict"] = ident, verdict
            rows.append(el)
            e = next((x for x in tab if x["key"] == ident), None)
            if e is not None:
                e["seen"] = e.get("seen", 1) + 1
                continue
            label = (el.get("text") or el.get("desc") or el.get("label") or "").strip()
            if el["editable"] and verdict.startswith("type: account"):
                fx, fr = self._auth_field(snap, el)
                e = m._entry(state, "input", ident, label, None, el, inp={"value": "<redacted>", "secret": True, "secret_ref": fr["secret"], "account": fx["account"], "rule": "account:" + fr["id"],
                                                                           "flow": fx["id"], "field_id": fr["id"], "note": "account value by reference; never recorded",
                                                                           "field": {k: el.get(k) for k in ("class", "resource_id", "desc", "text", "label")}})
            elif el["editable"] and verdict.startswith("type"):
                dec, det = m.input_policy.decide(el, ("password",) if m._is_password(snap, el) else ())
                e = m._entry(state, "input", ident, label, None, el, inp={"value": det["value"], "rule": det["rule"], "note": det.get("note"),
                                                                           "field": {k: el.get(k) for k in ("class", "resource_id", "desc", "text", "label")}})
            elif verdict == "ok":
                e = m._entry(state, "tap", ident, label, None, el)
            else:
                blocked_whole = bool(why and why[0] == "skipped_dialog_unsupported" and dlg is not None and not dlg["supported"])
                e = m._entry(state, "tap", ident, label, None, el, "blocked" if blocked_whole else "skipped", why[0], why[1])
                m.skipped.append({"state": sid, "element": el.get("key"), "reason": why[0]})
            e.update(base=base, abs=list(ab) if ab else None, seen=1, ref=({"c": el["container"], "offset": list(self.offs.get((sid, el["container"])) or [])}
                                                                           if el["container"] is not None else None))
            if note:
                e["identity_note"] = note
        if state["depth"] > 0 and not any(x["type"] == "back" for x in tab):
            m._entry(state, "back", "back", "BACK", None, None)
        return rows, dlg

    # ---- digest ----------------------------------------------------------------------------------------------------------------
    def _build_digest(self, state, obs, snap, fam, cid, view_rel, vnote, created, rows, dlg):
        m = self.m
        sid = state["id"] if state else None
        window = snap["window"]
        perm = window["kind"] == "other_package" and window.get("package") in m.permission_packages
        crefs = m._cref(snap)
        elements, texts, emap, cmap = [], [], {}, {}
        for i, c in enumerate(snap["containers"]):
            cid_ = f"C{i + 1}"
            cmap[cid_] = {"cref": crefs[i], "bounds": c["bounds"], "class": c["class"], "resource_id": c["resource_id"]}
        n = 0
        known = {str(i.get("value")) for i in m.inputs if i.get("value") not in (None, "")}                  # values this session typed
        for fx in self.auth_flow:
            for fr in fx.get("fields") or []:
                v_ = self.environ.get(str(fr.get("secret", "")).split(":", 1)[-1])
                if v_:
                    known.add(v_)
        known = sorted((k for k in known if len(k) >= 3), key=len, reverse=True)

        def _mask(t):
            for k in known:
                t = t.replace(k, "(typed value withheld)")
            return t
        for el in rows:
            label = (el.get("text") or el.get("desc") or el.get("label") or "").strip()
            if not (el["clickable"] or el["editable"] or el.get("toggle")):
                if label:
                    texts.append(_mask(_short(label, 50)))
                continue
            verdict = el.get("_verdict", "not_actionable")
            if verdict == "not_actionable":
                if label:
                    texts.append(_mask(_short(label, 50)))
                continue
            n += 1
            eid = f"E{n}"
            ident = el["_ident"]
            ci = next((k for k, v in cmap.items() if v["cref"] == el["container"]), None) if el["container"] is not None else None
            elements.append({"id": eid, "label": _mask(_short(label, 60)), "class": el["class"].split(".")[-1], "resource_id": el["resource_id"].split("/")[-1],
                             "bounds": el["bounds"], "container": ci, "editable": bool(el["editable"]), "toggle": bool(el.get("toggle")), "verdict": verdict, "scoped_exception": (lambda x: x["id"] if x else None)(self._exception_for(snap, el)) if el.get("toggle") else None,
                             "scoped_auth": (lambda h: (h[0]["id"] + (":" + h[1]["id"] if isinstance(h[1], dict) and "id" in h[1] and h[1].get("secret") else (":" + h[1]["label"] if isinstance(h[1], dict) and "label" in h[1] else ""))) if h else None)(self._auth_field(snap, el) if el.get("editable") else self._auth_control(snap, el)),
                             "tried": next((x["status"] for x in m.tab.get(sid, []) if x["key"] == ident and x["status"] not in ("pending",)), None)})
            emap[eid] = {"el": el, "ident": ident, "label": label, "container": el["container"]}
        seen_t = set()
        texts = []
        for e in snap["elements"]:                                  # static texts come from the snapshot (the engine's element list keeps controls only)
            t = _mask(_short(e["text"] or e["desc"], 50))
            if not e["interactive"] and t and t not in seen_t:
                seen_t.add(t)
                texts.append(t)
        tab = m.tab.get(sid, []) if sid else []
        digest = {
            "version": self.version, "state_ref": sid or "none", "new_state": bool(created), "family": fam, "capture": cid,
            "package": obs.get("package") or snap["package"], "activity": obs.get("activity"),
            "window": {"kind": window["kind"], "marking": window.get("marking"), "confidence": window.get("confidence")},
            "keyboard": snap["keyboard"]["state"], "permission_dialog": perm,
            "dialog": ({"supported": dlg["supported"], "reason": dlg["reason"], "texts": dlg["texts"]} if dlg else None),
            "elements": elements, "texts": texts[:15],
            "containers": [{"id": k, "class": v["class"].split(".")[-1], "resource_id": v["resource_id"].split("/")[-1], "bounds": v["bounds"],
                            "coverage": self._cov_brief(sid, v["cref"])} for k, v in cmap.items()],
            "frontier_here": {"pending": len([x for x in tab if x["status"] == "pending"]), "tried": len([x for x in tab if x["status"] in ("done", "failed")]),
                              "skipped_or_blocked": len([x for x in tab if x["status"] in ("skipped", "blocked")])},
            "evidence": {"capture": cid, "screenshot": (self.recorder.records[cid]["evidence"]["screenshot"].get("path") if cid else None),
                         "hierarchy": (self.recorder.records[cid]["evidence"]["hierarchy"].get("path") if cid else None), "view": view_rel, "view_note": vnote},
            "visited_states": len(m.order), "idle_remaining_s": self.idle_remaining(),
            "instructions": "open evidence.view with the image-reading tool and pass the code printed in its banner as --seen with --version " + str(self.version)}
        self._emap, self._cmap = emap, cmap
        if view_rel is None:
            digest["view_unavailable"] = vnote
        return digest

    def _cov_brief(self, sid, cref):
        c = self.cov.get((sid, cref))
        if not c:
            return None
        return {"gestures": c["gestures"], "viewports": c["viewports"], "resolved": c["resolved"], "stop": c["stop"], "end_reported": c["end_reported"]}

    # ---- request dispatch ------------------------------------------------------------------------------------------------------
    def handle(self, req, client=None):
        """Serve one request (serialised by the caller). Never chooses anything."""
        t0 = self.clock()
        self.requests += 1
        self.rid += 1
        rid = self.rid
        self.last_activity = self.clock()
        cmd = req.get("cmd")
        self._req_log({"rid": rid, "phase": "started", "t": iso(), "cmd": cmd, "action": req.get("action"), "client_pid": (client or {}).get("pid"), "service_pid": os.getpid()})
        self.engine.rid = rid if cmd in ("act", "switch_engine", "start_probe") else None
        before = self.engine.calls
        verdict = "ok"
        try:
            fn = {"look": self._look, "capabilities": self._capabilities, "act": self._act, "memory": self._memory, "renew": self._renew,
                  "switch_engine": self._switch_engine, "status": self._status, "end": self._end, "snapshot": self._snapshot}.get(cmd)
            if fn is None:
                raise AgentError("unknown_command", f"unknown command {cmd!r}")
            out = fn(req)
            verdict = out.get("verdict", "ok") if isinstance(out, dict) else "ok"
        except AgentError as e:
            out = {"ok": False, "verdict": "error", "error": {"code": e.code, "message": str(e), **e.extra}}
            verdict = "error:" + e.code
        except EngineError as e:
            out = {"ok": False, "verdict": "engine_error", "error": {"code": "engine_failure", "message": str(e)[:300]}}
            verdict = "engine_error"
        except Exception as e:                                       # a bug or an unexpected library error must never crash the service or lose the session
            import traceback
            self.run.append_jsonl("agent/service-errors.jsonl", {"t": iso(), "rid": rid, "cmd": cmd, "error": f"{type(e).__name__}: {e}"[:300], "trace": traceback.format_exc()[-1500:]})
            out = {"ok": False, "verdict": "error", "error": {"code": "internal_error", "message": f"{type(e).__name__}: {e}"[:300],
                                                               "note": "the session is still running; look again to re-sync"}}
            verdict = "error:internal"
        finally:
            self.engine.rid = None
        self.last_engine_io = self.clock()
        self._req_log({"rid": rid, "phase": "finished", "t": iso(), "cmd": cmd, "action": req.get("action"), "client_pid": (client or {}).get("pid"), "service_pid": os.getpid(),
                       "verdict": verdict, "device_calls": self.engine.calls - before, "ms": int((self.clock() - t0) * 1000)})
        self._persist(final=self.final is not None)               # a request served after finalize (the stop or end itself) must not undo the final flag
        return out

    # ---- read-only requests ----------------------------------------------------------------------------------------------------
    def _look(self, req):
        digest = self._capture_digest("look")
        return {"ok": True, "verdict": "ok", "digest": digest}

    def _capabilities(self, req):
        eng = self.engine_name
        eng_caps = getattr(self.engine._e, "capabilities", None) or ENGINE_NOTES.get(eng, {})
        acts = []
        for name in ACTIONS:
            d = ACTION_DEFS[name]
            sup, note = True, d["notes"]
            if name == "type":
                if (not self.m.input_policy or not self.m.input_policy.enabled) and not self.auth_flow:
                    sup, note = False, "no input policy was given at session start; typing is off"
                elif type(self.engine._e).input_text is UIEngine.input_text:
                    sup, note = False, "this engine does not support text input"
            acts.append({"action": name, "params": d["params"], "supported": sup, "requires_image_ack": d["navigation"] and not self.settings["allow_text_only"],
                         "authorization": "session was started with --authorized; policy-bound" if d["navigation"] else "none (no device action)", "notes": note})
        return {"ok": True, "verdict": "ok", "engine": eng, "engine_capabilities": eng_caps, "actions": acts, "not_offered": NOT_OFFERED,
                "other_engines": [{"engine": e, "switch_allowed": e in self.allow_engines and e != eng, "note": "only when named in --allow-engines at start; one engine at a time"}
                                  for e in sorted(set(self.allow_engines) | {"appium", "mobilemcp", "maestro"}) if e != eng],
                "text_only_mode": self.settings["allow_text_only"], "idle_remaining_s": self.idle_remaining(),
                "limits": ["scroll end is unknown on engines that do not report it" if eng != "appium" else "scroll end is reported by the engine",
                           "window kind is inferred" if eng == "appium" else "window kind is not provided by this engine"]}

    def _status(self, req):
        return {"ok": True, "verdict": "ok", "run_id": self.run.run_id, "engine": self.engine_name, "state": self.cur, "version": self.version, "decisions": self.decisions,
                "requests": self.requests, "states": len(self.m.order), "idle_remaining_s": self.idle_remaining(), "pid": os.getpid(), "keepalives": self.keepalives, "link_recoveries": self.engine.recoveries}

    def _snapshot(self, req):
        """A read-only storage snapshot taken by the OWNING session between requested actions: the session's own device, package and run, the existing read-only collector, no engine call, no action, no state change.
        Its position is recorded relative to the last completed action. A collection failure is reported and recorded; the session, its lock and its memory are untouched. It never chooses the next action."""
        import re as _re
        label = req.get("label") or f"mid{len(self.snapshots) + 1}"
        series = req.get("series") or "default"
        if not _re.match(r"^[A-Za-z0-9._-]{1,40}$", str(label)) or not _re.match(r"^[a-z0-9_-]{1,40}$", str(series)):
            raise AgentError("usage_error", "label must match [A-Za-z0-9._-] and series [a-z0-9_-]")
        if self.final is not None:
            raise AgentError("session_ended", "the session has ended")
        m = self.m
        if m._inflight_entry is not None and m._inflight_entry.get("status") == "in_flight":
            raise AgentError("action_in_flight", "an action is still in flight; take the snapshot after it completed")
        if self.snapshot_fn is None:
            return {"ok": False, "verdict": "unsupported", "error": {"code": "snapshot_unsupported", "message": "this session has no device scope or storage collector (for example the simulated engine): no snapshot was taken, nothing was changed"}}
        if any(x.get("label") == label for x in self.snapshots):
            raise AgentError("label_in_use", f"a snapshot labelled {label!r} was already taken in this session")
        ap = self.run.p("actions/actions.jsonl"); done = []
        if os.path.exists(ap):
            done = [json.loads(l) for l in open(ap) if l.strip()]
        last = done[-1]["id"] if done else None
        t0 = time.time(); rec = {"n": len(self.snapshots) + 1, "label": label, "series": series, "after_completed_action": last, "completed_actions": len(done), "state_ref": self.cur, "t_start": iso(), "t_start_epoch": round(t0, 3),
                                 "position": "between the last completed action and the next requested action; no action was in flight",
                                 "association_meaning": "position only: the snapshot was taken after the named action completed and before the next request. It does not say that the action caused any difference from another snapshot: background writes, lifecycle effects and timing are not excluded.",
                                 "engine_calls_by_this_request": 0, "chosen_next_action": None}
        try:
            res = self.snapshot_fn(label, series)
            art = res["artifact"]
            os.makedirs(self.run.p("storage"), exist_ok=True)
            self.run.write_json(art["path"], art["data"])
            rec.update(outcome="collected", file=art["path"], sha256=hashlib.sha256(open(self.run.p(art["path"]), "rb").read()).hexdigest(), access_used=res["summary"].get("access_used"),
                       evidence_completeness=res["summary"].get("evidence_completeness"), gaps=res["summary"].get("gaps"), counts={k: res["summary"].get(k) for k in ("entries", "databases", "preference_files", "preference_keys") if k in res["summary"]},
                       capabilities=res["summary"].get("capabilities"))
            out = {"ok": True, "verdict": "performed" if rec["evidence_completeness"] == "complete" else "partial", "snapshot": {k: rec[k] for k in ("label", "file", "sha256", "access_used", "evidence_completeness", "gaps", "counts", "after_completed_action")},
                   "note": "read-only; not an action; the session continues unchanged"}
            if rec["evidence_completeness"] != "complete":
                out["note"] += "; the evidence is " + str(rec["evidence_completeness"]) + " (see gaps in the snapshot file): not a complete picture of the stored state"
        except Exception as e:                                         # collection failure never ends or damages the session
            rec.update(outcome="unavailable", error=f"{type(e).__name__}: {e}"[:300])
            out = {"ok": False, "verdict": "unavailable", "error": {"code": "snapshot_unavailable", "message": rec["error"], "note": "nothing was changed; the session is still running"}}
        rec.update(t_end=iso(), t_end_epoch=round(time.time(), 3), seconds=round(time.time() - t0, 2))
        self.snapshots.append(rec)
        self.run.append_jsonl("agent/snapshots.jsonl", rec)
        return out

    def _renew(self, req):
        v = req.get("idle")
        if v in ("off", "disable", 0, "0"):
            self.idle_s = None
        elif v is None:
            pass
        else:
            try:
                self.idle_s = float(v) * 60.0 if not req.get("seconds") else float(v)
            except (TypeError, ValueError):
                raise AgentError("bad_value", "idle must be a number of minutes or 'off'")
            if self.idle_s <= 0:
                raise AgentError("bad_value", "idle must be positive or 'off'")
        self.last_activity = self.clock()
        self.settings["idle_minutes"] = None if self.idle_s is None else self.idle_s / 60.0
        return {"ok": True, "verdict": "ok", "idle_s": self.idle_s, "idle_disabled": self.idle_s is None}

    def _memory(self, req):
        m = self.m
        states = []
        for sid in m.order:
            st = m.by_id[sid]
            tab = m.tab.get(sid, [])
            row = {"id": sid, "depth": st["depth"], "parent": st["parent"], "via": st["via_action"], "status": st.get("status"), "window": st["window"]["kind"],
                   "labels": [_short(e["label"], 30) for e in tab if e["type"] != "back"][:8], "pending": len([e for e in tab if e["status"] == "pending"]),
                   "path_known": st.get("path") is not None, "arrival": st.get("arrival")}
            if not req.get("brief"):
                row["actions"] = tab
            states.append(row)
        front = [{"state": f["state"], "key": f["action"], "label": f["label"], "status": f["status"], "reason": f.get("reason")} for f in m._frontier()]
        lim = 40 if req.get("brief") else None
        return {"ok": True, "verdict": "ok", "run_id": self.run.run_id, "package": self.package, "engine": self.engine_name, "current_state": self.cur, "version": self.version,
                "counters": {"decisions": self.decisions, "actions_attempted": m.n_actions, "scroll_gestures": m.n_gestures, "refusals": len(self.refusals),
                             "recovery": dict(m.recovery)},
                "states": states, "frontier": front[:lim], "frontier_total": len(front), "unsupported_frontiers": m.unsupported[:lim], "blocked_frontiers": m.blocked[:lim],
                "unresolved_coverage": [{k: c[k] for k in ("state", "container", "stop", "gestures", "end_reported")} for c in m._unresolved()][:lim],
                "recent_decisions": self.recent, "resumed": self.resume_info, "idle_remaining_s": self.idle_remaining(),
                "digest_version": self.digest["version"] if self.digest else None,
                "note": "the frontier lists known candidates only; off-screen controls are unknown until the agent scrolls; nothing here implies full coverage"}

    # ---- the one-action request ------------------------------------------------------------------------------------------------
    def _refuse(self, req, code, detail, **extra):
        rec = {"rule": code, "detail": detail, "action": req.get("action"), "element": req.get("element"), "at": iso(), "state": self.cur}
        self.refusals.append(rec)
        self._decision({"rid": self.rid, "action": req.get("action"), "params": self._params(req), "reason": _short(req.get("reason"), REASON_MAX),
                        "verdict": "refused", "rule": code, "detail": _short(detail, 160), "state_before": self.cur, "version": req.get("version")})
        return {"ok": False, "verdict": "refused", "refusal": {"rule": code, "detail": detail, **extra}, "version": self.version,
                "note": "nothing was done on the device"}

    @staticmethod
    def _params(req):
        return {k: req[k] for k in ("element", "container", "direction", "to", "plan_only", "kind", "evidence") if req.get(k) is not None}

    def _act(self, req):
        action = req.get("action")
        if action not in ACTIONS:
            raise AgentError("unknown_action", f"unknown action {action!r}; supported: {list(ACTIONS)}")
        reason = (req.get("reason") or "").strip()
        if not reason:
            return self._refuse(req, "reason_required", "every action needs a concise reason (no chain-of-thought)")
        if len(reason) > REASON_MAX:
            return self._refuse(req, "reason_too_long", f"the reason is limited to {REASON_MAX} characters")
        if action in ("mark", "stop"):
            return self._mark(req) if action == "mark" else self._stop(req)
        # navigation: version, then image acknowledgement
        if req.get("version") != self.version or self.digest is None:
            return self._refuse(req, "stale_version", f"the latest digest is version {self.version}; the request cites {req.get('version')!r}")
        code = self.view_codes.get(self.version)
        seen = (req.get("seen") or "").strip().upper()
        ack = None
        if seen:
            if code is None or seen != code:
                return self._refuse(req, "view_not_confirmed", "the code does not match the image of the latest version; open evidence.view and read the banner")
            ack = "image_code"
        elif req.get("text_only_reason"):
            if not self.settings["allow_text_only"]:
                return self._refuse(req, "text_only_not_enabled", "text-only decisions are off; start the session with --allow-text-only to accept a stated limitation")
            ack = "text_only:" + _short(req["text_only_reason"], 100)
        else:
            return self._refuse(req, "view_required", "open evidence.view with the image-reading tool and pass --seen <code>; a path in JSON is not proof of viewing")
        # fresh observation: the screen the agent saw must still be the screen in front of the device
        obs, snap = self.m._look()
        fam = self.m._family(snap)[0]
        if fam != self.digest["family"] and action != "activate":
            return self._refuse(req, "stale_screen", "the screen changed since the digest; look again", now_family=fam)
        w = snap["window"]
        if w["kind"] == "other_package" and w.get("package") in self.m.permission_packages and action in ("tap", "type", "scroll", "back", "restore"):
            self.m._note_blocked(self.m.by_id[self.cur] if self.cur in self.m.by_id else {"id": None}, snap, "permission_dialog")
            return self._refuse(req, "permission_dialog", "a permission dialog is in front; it is never answered, denied or dismissed by this tool")
        fn = {"tap": self._tap, "type": self._tap, "scroll": self._scroll, "back": self._back, "activate": self._activate, "restore": self._restore}[action]
        self.m._fresh_pre = {"t_epoch": round(time.time(), 3), "fingerprints": {k: snap["fingerprints"].get(k) for k in ("l1", "l2", "l3")}, "fingerprint_scheme": snap["fingerprints"].get("scheme"), "family_equals_digest": fam == self.digest["family"]}
        res = fn(req, obs, snap, ack)
        return res

    def _target(self, req, obs, snap, need_editable=None):
        eid = req.get("element")
        item = getattr(self, "_emap", {}).get(eid)
        if item is None:
            return None, self._refuse(req, "unknown_element", f"{eid!r} is not in the latest digest")
        rows = self.m._keys(snap, obs, 0, self.m.positional.get(self.cur, frozenset()))
        want = item["el"]
        match = [r for r in rows if r["key"] == want["key"] and max(abs(r["bounds"][i] - want["bounds"][i]) for i in range(4)) <= 12
                 and (r.get("text") or r.get("desc") or "") == (want.get("text") or want.get("desc") or "")]
        if len(match) != 1:
            return None, self._refuse(req, "stale_target", "the element is no longer at the digest position or its label changed" if not match else "the element is ambiguous now")
        el = match[0]
        if need_editable is True and not el["editable"]:
            return None, self._refuse(req, "not_editable", "type needs an editable field")
        if need_editable is False and el["editable"]:
            return None, self._refuse(req, "use_type", "this is a text field; use the type action (policy-bound)")
        dlg = self.m._dialog_assess(snap, obs) if snap["window"]["kind"] in DIALOG_KINDS else None
        verdict, why = self._verdict(snap, obs, el, dlg)
        if verdict != "ok" and not verdict.startswith("type"):
            return None, self._refuse(req, (why[0] if why else "denied"), (why[1] if why else verdict), verdict=verdict)
        return (item, el, dlg), None

    def _begin(self, kind, req, entry, state_id):
        m = self.m
        m.n_actions += 1
        aid = m._next_aid()
        el_rec = entry["el"] if entry and entry.get("el") else {"key": (entry or {}).get("key", kind), "class": "", "resource_id": "", "text": (entry or {}).get("label", kind),
                                                                  "label": (entry or {}).get("label", kind), "desc": "", "bounds": None}
        rec = dict(id=aid, seq=m.n_actions, depth=m.by_id[state_id]["depth"] if state_id in m.by_id else 0, element=m._el(el_rec), to=None, error=None, restore=None,
                   stack_depth=None, reason=_short(req.get("reason"), REASON_MAX), action_key=(entry or {}).get("key", kind), viewport=(entry or {}).get("ref"), type=kind,
                   rid=self.rid, **{"from": state_id})
        return aid, rec

    def _tap(self, req, obs, snap, ack):
        m = self.m
        typing = req.get("action") == "type"
        got, refusal = self._target(req, obs, snap, need_editable=True if typing else False)
        if refusal:
            return refusal
        item, el, dlg = got
        state = m.by_id[self.cur]
        entry = next((x for x in m.tab[state["id"]] if x["key"] == item["ident"]), None)
        if entry is None:
            return self._refuse(req, "no_candidate", "the element is not in this state's action table")
        if typing and entry["type"] != "input":
            return self._refuse(req, "input_not_allowed", "no input policy rule allows this field")
        secret_val = None
        if typing and entry["input"].get("secret"):                 # an account value: resolved from its environment reference now, used once, never recorded
            secret_val = self.environ.get(str(entry["input"]["secret_ref"]).split(":", 1)[1]) or None
            fx = next((x for x in self.auth_flow if x["id"] == entry["input"].get("flow")), None)
            if secret_val is None or fx is None or fx["typed"].get(entry["input"]["field_id"], 0) >= fx["max_inputs"]:
                return self._refuse(req, "secret_unavailable", "the account field's secret reference is not set in the environment, or its input budget is used")
        aid, rec = self._begin("input" if typing else "tap", req, entry, state["id"])
        if typing:
            rec["input"] = {"rule": entry["input"]["rule"], "value": entry["input"]["value"], "field": entry["input"]["field"]}
            if secret_val is not None:
                rec["input"].update(secret=True, secret_ref=entry["input"]["secret_ref"], account=entry["input"].get("account"))
        entry.update(status="in_flight", aid=aid)
        entry["attempts"] = entry.get("attempts", 0) + 1
        m._inflight_entry = entry
        self._persist()
        try:
            exc = None if typing else self._exception_for(snap, el)
            if exc is not None:                                     # the tap is counted as used as soon as it is sent: a possibly delivered tap is never repeated
                exc["used"] += 1
                rec["control_exception"] = {"id": exc["id"], "serial": exc["serial"], "control": exc["control_desc"] or exc.get("control_label"), "screen": exc["screen_desc"] or exc["screen_texts"], "tap": exc["used"], "of": exc["max_taps"]}
                self.run.write_json("agent/control-exceptions.json", [{k: v for k, v in x.items()} for x in self.control_exceptions])
            ctl = None if typing else self._auth_control(snap, el)
            if ctl is not None:                                     # a named account control (submit or logout): counted when sent, like the toggle exception
                ctl[0]["taps"][ctl[1]["label"]] = ctl[0]["taps"].get(ctl[1]["label"], 0) + 1
                rec["auth_flow"] = {"flow": ctl[0]["id"], "account": ctl[0]["account"], "control": ctl[1]["label"], "kind": ctl[1]["kind"], "tap": ctl[0]["taps"][ctl[1]["label"]], "of": ctl[1]["max_taps"]}
                self._save_auth_flow()
            if secret_val is not None:
                fx["typed"][entry["input"]["field_id"]] = fx["typed"].get(entry["input"]["field_id"], 0) + 1
                self._save_auth_flow()
            rec["t_start"] = round(time.time(), 3)                  # gesture start and end (epoch seconds): action boundaries for network correlation; `t` stays the record time
            if typing:
                if secret_val is not None:
                    self.engine.input_text(el, secret_val, account=True)
                else:
                    self.engine.input_text(el, entry["input"]["value"])
            else:
                self.engine.tap(el)
            rec["t_end"] = round(time.time(), 3)
            nobs, nsnap = m._look(capture=True)
            m._link_captures(rec, state, nobs.get("capture"))
        except EngineError as e:
            m._save_screenshot(f"errors/{aid}-failure.png")
            unsupported = "does not support" in str(e)
            entry.update(status="failed" if unsupported else "unknown_delivery", outcome="unsupported_action" if unsupported else "failed", reason=str(e)[:300])
            if unsupported:
                m.unsupported.append({"state": state["id"], "action": req.get("action"), "element": entry["label"], "key": entry["key"], "reason": str(e)[:200],
                                      "capture": (state["captures"] or [None])[-1], "at": iso()})
            m._transition(rec, state, None, "failed", None)
            m._record_final(outcome="failed", **{**rec, "error": str(e)[:300]})
            m._inflight_entry = None
            self._decision({"rid": self.rid, "action": req.get("action"), "params": self._params(req), "reason": _short(req.get("reason"), REASON_MAX), "verdict":
                            "unsupported" if unsupported else "unknown_delivery", "state_before": state["id"], "version": req.get("version"), "image_ack": ack, "error": str(e)[:200]})
            return {"ok": False, "verdict": "unsupported" if unsupported else "unknown_delivery", "error": {"message": str(e)[:300]},
                    "note": ("the action is recorded as an unsupported-action frontier" if unsupported else "the action may or may not have been delivered; it is not repeated"),
                    "version": self.version}
        self._last_secret = secret_val
        out = self._settle_outcome(req, state, entry, rec, aid, nobs, nsnap, ack, typing)
        self._last_secret = None
        m._inflight_entry = None
        return out

    def _settle_outcome(self, req, state, entry, rec, aid, nobs, nsnap, ack, typing):
        """Classify the result of one performed tap/type exactly as the runtime-led explorer does; no restore, no next step."""
        m = self.m
        cid = nobs.get("capture")
        fam, dec, det = m._resolve(nsnap)
        step = {"type": "input" if typing else "tap", "key": entry["key"], "ref": entry.get("ref"), "to_family": fam, "from_state": state["id"], "from_family": state["family"]}
        to_state, outcome, effect, note = None, None, None, None
        created, typed = False, None
        if nsnap["window"]["kind"] == "other_package":
            m._note_blocked(state, nsnap, "after_tap", aid)
            outcome, effect = "left_app", "left_app"
            note = f"foreground became {nsnap['window'].get('package')}" + (" (permission dialog; not operated)" if nsnap["window"].get("package") in m.permission_packages else "")
            entry.update(status="done", outcome=outcome, effect=effect, reason=note)
        else:
            if dec == "qualified_merge":
                m.qualified_merges.append({"action": aid, **det})
            k3 = (state["family"], entry["key"], fam)
            m.edge_counts[k3] = m.edge_counts.get(k3, 0) + 1
            typed = None
            if typing:                                           # what the field shows after typing is reported whatever else changed (for example the keyboard)
                typed = self._typed_result(entry, nobs, nsnap, state, self._last_secret)
                m.inputs.append({"action": aid, "state": state["id"], **typed})
                typed_note = f"typed {typed['value']!r}; observed field text {typed['observed_field_text']!r}; keyboard {nsnap['keyboard']['state']}"
            if fam == state["family"]:
                local = S.classify(m.fams[fam]["rep"], nsnap)
                m._attach(state, cid)
                if typing:
                    outcome = "input_done" if typed["typed_ok"] else "input_unverified"
                    effect, note = "input", typed_note
                elif local["differs_in"]:
                    outcome, effect, note = "no_change", "local_content", "local content effect: " + ",".join(local["differs_in"])
                elif entry["type"] == "back":
                    outcome, effect, note = "no_change", "none", "BACK did not leave the screen (for example it closed the keyboard)"
                else:
                    outcome, effect, note = "no_change", "none", "ineffective: the screen did not change"
                    m.ineffective.append({"action": aid, "state": state["id"], "key": entry["key"], "label": entry["label"]})
                to_state = state["id"]
            elif fam in m.states:
                known = m.states[fam]
                m._attach(known, cid)
                to_state, outcome, effect = known["id"], "known_state", "navigation"
                m.edges.append({"from": state["id"], "action": aid, "to": known["id"], "outcome": "known_state", "decision": dec, "loop": False, "count": m.edge_counts[k3],
                                "kind": entry["type"], "key": entry["key"]})
            else:
                path = (state["path"] + [step]) if state.get("path") is not None else None
                new = m._new_state(nobs, nsnap, fam, dec, det, state["depth"] + 1, state["id"], aid, path)
                new["arrival"] = "action" if path is not None else "action_from_a_state_without_a_recorded_path"
                created = True
                to_state, outcome, effect = new["id"], "new_state", "navigation"
                m.edges.append({"from": state["id"], "action": aid, "to": new["id"], "outcome": "new_state", "decision": dec, "count": 1, "kind": entry["type"], "key": entry["key"]})
            if typed is not None and effect == "navigation":
                note = ("the screen family changed after typing (for example the keyboard appeared): " + typed_note)
            entry.update(status="done", outcome=outcome, effect=effect, to=to_state if effect == "navigation" else None, reason=note)
        m._transition(rec, state, cid, outcome, to_state if effect == "navigation" else None)
        m._record_final(outcome=outcome, **{**rec, "to": to_state if effect == "navigation" else None, "reason": note or rec.get("reason")})
        m._write_state(state)
        digest = self._capture_digest("after " + req.get("action", "action"), post=(nobs, nsnap))
        self._decision({"rid": self.rid, "action": req.get("action"), "params": self._params(req), "reason": _short(req.get("reason"), REASON_MAX), "verdict": "performed",
                        "outcome": outcome, "state_before": state["id"], "state_after": to_state if to_state else self.cur, "version": req.get("version"), "image_ack": ack,
                        "action_id": aid, "evidence": {"capture": cid}})
        return {"ok": True, "verdict": "performed", "action_id": aid, "outcome": outcome, "effect": effect, "note": note, "input": typed, "from_state": state["id"],
                "to_state": to_state, "new_state": created, "evidence": {"capture": cid, "transition": f"T{m.recorder.n_tr:04d}"},
                "frontier": {"pending": len([f for f in m._frontier() if f["status"] == "pending"])}, "digest": digest}

    def _save_auth_flow(self):
        """Counters and the sensitivity flag; never a value or a secret reference's content."""
        self.run.write_json("agent/auth-flow.json", [{"id": x["id"], "account": x["account"], "package": x["package"], "serial": x["serial"], "typed": x["typed"], "control_taps": x["taps"]} for x in self.auth_flow])
        self.run.update_manifest(sensitive_evidence={"credentials_entered": any(x["typed"] for x in self.auth_flow), "accounts": sorted({x["account"] for x in self.auth_flow}),
                                                     "note": "typed account values may appear in this run's raw hierarchy and screenshots (password fields are masked by the app); share only a redacted workflow export"})

    def _typed_result(self, entry, nobs, nsnap, state, secret=None):
        """What the typed field shows now. The field is found by its stable base key (a container row's entry key also carries its position), the nearest
        one when several rows share the key."""
        rows = self.m._keys(nsnap, nobs, 0, self.m.positional.get(state["id"], frozenset()))
        base = entry.get("base", entry["key"])
        cands = [r for r in rows if r["key"] == base]
        ob = (entry.get("el") or {}).get("bounds")
        if len(cands) > 1 and ob:
            cands.sort(key=lambda r: abs(r["bounds"][1] - ob[1]) + abs(r["bounds"][0] - ob[0]))
        shown = cands[0]["text"] if cands else None
        value = entry["input"]["value"]
        if secret is not None:                                      # the real value is compared and never returned: the recorded value and the shown text are redacted
            ok = bool(shown) and secret in shown
            masked = bool(shown) and not ok and set(shown) <= set("\u2022*\u25cf\u00b7")
            return {"field": entry["input"]["field"], "rule": entry["input"]["rule"], "value": "<redacted>", "secret": True, "account": entry["input"].get("account"),
                    "observed_field_text": "<redacted>" if ok else ("<masked by the app>" if masked else shown), "typed_ok": ok, "masked_by_app": masked,
                    "note": "a password field shows masked text: the typed value cannot be confirmed from the screen" if masked else None, "keyboard": nsnap["keyboard"], "t": iso()}
        return {"field": entry["input"]["field"], "rule": entry["input"]["rule"], "value": value, "observed_field_text": shown,
                "typed_ok": bool(shown) and value in shown, "keyboard": nsnap["keyboard"], "t": iso()}

    def _back(self, req, obs, snap, ack):
        m = self.m
        state = m.by_id[self.cur] if self.cur in m.by_id else None
        if state is None:
            return self._refuse(req, "no_state", "BACK needs a known current screen")
        entry = next((x for x in m.tab[state["id"]] if x["type"] == "back"), None) or m._entry(state, "back", "back", "BACK", None, None)
        aid, rec = self._begin("back", req, entry, state["id"])
        entry["attempts"] = entry.get("attempts", 0) + 1
        entry.update(status="in_flight", aid=aid)
        m._inflight_entry = entry
        self._persist()
        try:
            rec["t_start"] = round(time.time(), 3)
            self.engine.back()
            rec["t_end"] = round(time.time(), 3)
            m.recovery["back_presses"] += 0                    # an ordinary BACK chosen by the agent is not recovery
            nobs, nsnap = m._look(capture=True)
            m._link_captures(rec, state, nobs.get("capture"))
        except EngineError as e:
            entry.update(status="unknown_delivery", outcome="failed", reason=str(e)[:300])
            m._record_final(outcome="failed", **{**rec, "error": str(e)[:300]})
            m._inflight_entry = None
            return {"ok": False, "verdict": "unknown_delivery", "error": {"message": str(e)[:300]}, "version": self.version}
        out = self._settle_outcome(req, state, entry, rec, aid, nobs, nsnap, ack, False)
        m._inflight_entry = None
        return out

    def _activate(self, req, obs, snap, ack):
        m = self.m
        state = m.by_id[self.cur] if self.cur in m.by_id else None
        aid = m._next_aid()
        m.n_actions += 1
        try:
            self.engine.activate(self.package)
            m.recovery["activations"] += 1
            nobs, nsnap = m._look(capture=True)
        except EngineError as e:
            return {"ok": False, "verdict": "failed", "error": {"message": str(e)[:300]}, "version": self.version}
        m._record_final(outcome="activated", id=aid, seq=m.n_actions, element={"key": "activate", "text": "activate app"}, to=None, error=None, restore=None, type="activate",
                        reason=_short(req.get("reason"), REASON_MAX), rid=self.rid, **{"from": self.cur})
        digest = self._capture_digest("after activate", post=(nobs, nsnap))
        self._decision({"rid": self.rid, "action": "activate", "params": {}, "reason": _short(req.get("reason"), REASON_MAX), "verdict": "performed", "outcome": "activated",
                        "state_before": state["id"] if state else None, "state_after": self.cur, "version": req.get("version"), "image_ack": ack, "action_id": aid,
                        "evidence": {"capture": nobs.get("capture")}})
        return {"ok": True, "verdict": "performed", "action_id": aid, "outcome": "activated", "digest": digest}

    def _scroll(self, req, obs, snap, ack):
        m = self.m
        state = m.by_id[self.cur] if self.cur in m.by_id else None
        if state is None:
            return self._refuse(req, "no_state", "scroll needs a known current screen")
        direction, cid_ = req.get("direction"), req.get("container")
        if direction not in DIRECTIONS:
            return self._refuse(req, "bad_direction", f"direction must be one of {DIRECTIONS}")
        c = getattr(self, "_cmap", {}).get(cid_)
        if c is None:
            return self._refuse(req, "unknown_container", f"{cid_!r} is not in the latest digest")
        crefs = m._cref(snap)
        if c["cref"] not in crefs:
            return self._refuse(req, "stale_target", "the container is no longer present")
        ci = crefs.index(c["cref"])
        cb = snap["containers"][ci]["bounds"]
        if max(abs(cb[i] - c["bounds"][i]) for i in range(4)) > 12:
            return self._refuse(req, "stale_target", "the container moved since the digest")
        aid = m._next_aid()
        m.n_actions += 1
        before_cur = (obs, snap)
        try:
            obs2, snap2, moved, res = m._scroll(c["cref"], direction, before_cur, f"agent request {self.rid}", state["id"])        # exactly one gesture
            obs2["capture"] = m.recorder.capture(obs2, m.n_gestures, {"container": c["cref"], "direction": direction, "why": "agent request"}, f"{state['id']} scroll {direction}",
                                                 None, snap=snap2)
        except EngineError as e:
            unsupported = "does not support" in str(e)
            if unsupported:
                m.unsupported.append({"state": state["id"], "action": "scroll", "element": c["cref"], "reason": str(e)[:200], "capture": (state["captures"] or [None])[-1], "at": iso()})
            return {"ok": False, "verdict": "unsupported" if unsupported else "failed", "error": {"message": str(e)[:300]}, "version": self.version}
        k = (state["id"], c["cref"])
        off = self.offs.get(k)
        dy, dx = res.get("_dy"), res.get("_dx")
        ambiguous = bool(res.get("_ambiguous"))
        if moved:
            if off is not None and dy is not None and dx is not None:
                self.offs[k] = (off[0] + dy, off[1] + dx)
            else:
                self.offs[k] = None
                self.epoch[k] = self.epoch.get(k, 0) + 1
        cov = self.cov[k]
        cov["gestures"] += 1
        if moved:
            cov["viewports"] += 1
        axis = "vertical" if direction in ("up", "down") else "horizontal"
        cov["axis"] = axis if moved else cov["axis"]
        if ambiguous:
            cov.update(stop="ambiguous_motion", note="a gesture moved the container's own bounds (a drawer, pager or header); not a scroll of its content")
        else:
            cov["end_reported"][direction] = (res.get("can_scroll_more") is False) if res.get("can_scroll_more") is not None else None
            pair = ("up", "down") if axis == "vertical" else ("left", "right")
            if cov["stop"] != "ambiguous_motion" and all(cov["end_reported"].get(d) is True for d in pair):
                cov.update(stop="engine_end_both_directions", resolved=True, note="the engine reported the end in both directions of the axis")
            elif cov["stop"] == "not_scanned":
                cov.update(stop="partially_scrolled")
        m._record_final(outcome="scrolled" if moved else "scroll_no_motion", id=aid, seq=m.n_actions, element={"key": c["cref"], "text": f"scroll {direction}"}, to=None, error=None,
                        restore=None, type="scroll", reason=_short(req.get("reason"), REASON_MAX), rid=self.rid, moved=moved, basis=res.get("_basis"), ambiguous=ambiguous,
                        **{"from": state["id"]})
        digest = self._capture_digest("after scroll", post=(obs2, snap2))
        self._decision({"rid": self.rid, "action": "scroll", "params": self._params(req), "reason": _short(req.get("reason"), REASON_MAX), "verdict": "performed",
                        "outcome": "scrolled" if moved else "no_motion", "state_before": state["id"], "state_after": self.cur, "version": req.get("version"), "image_ack": ack,
                        "action_id": aid, "evidence": {"capture": obs2.get("capture")}})
        return {"ok": True, "verdict": "performed", "action_id": aid, "outcome": "scrolled" if moved else "no_motion",
                "gesture": {"container": c["cref"], "direction": direction, "moved": moved, "basis": res.get("_basis"), "dy": dy, "dx": dx, "ambiguous_motion": ambiguous,
                            "engine_can_scroll_more": res.get("can_scroll_more")},
                "coverage": self._cov_brief(state["id"], c["cref"]), "digest": digest}

    # ---- compound recovery: restore ---------------------------------------------------------------------------------------------
    def _plan(self, target_id, snap):
        """The planned recovery path to a state the agent named. -> (steps, problem). Every step is a primitive the executor will validate again."""
        m = self.m
        target = m.by_id.get(target_id)
        if target is None:
            return None, f"{target_id!r} is not a known state"
        cur_fam = m._family(snap)[0]
        if cur_fam == target["family"]:
            return [], None
        path = target.get("path")
        if path is None:
            return None, "the state was observed without a recorded action path; restore cannot reach it"
        steps = []
        k = m._ancestor_index(target, cur_fam)
        if k is None:
            cur = m.states.get(cur_fam)
            if cur is None:
                return None, "the current screen is not a known state; use back/activate first, then ask again"
            chain, s, why_not = [], cur, None
            while s["parent"] is not None and s["depth"] > 0 and s["id"] != target_id:
                p = m.by_id.get(s["parent"])
                if p is None:
                    break
                ok, why = m._back_hop_ok(s, p)
                if not ok:
                    why_not = why_not or why
                chain.append(("back", s, p))
                s = p
            reached = s["id"] == target_id or (m.order and s["id"] == m.order[0])
            if why_not is None and reached:                           # BACK is trusted on every hop: the stack-navigation plan
                steps = [{"kind": "back", "from_state": s0["id"], "expect_state": p["id"], "expect_family": p["family"], "describe": f"BACK from {s0['id']} towards {p['id']}"}
                         for _, s0, p in chain]
                if s["id"] == target_id:
                    return steps, None
                k = 0
            else:                                                     # BACK is not trusted (or no chain): the recorded-tap route, then an inferred global control
                route = m._tap_route(cur, target_id)
                if route:
                    return route, None
                inferred = m._inferred_control(cur, target)
                if inferred:
                    return [inferred], None
                return None, ((why_not or "no recorded BACK chain reaches the destination") + "; no recorded tap route and no matching control on this screen: choose the next step yourself")
        for i, st in enumerate(path[k:], start=k):
            if st.get("type", "tap") != "tap":
                return None, f"the path contains a {st.get('type')} step; typing is never replayed"
            ref = st.get("ref")
            if ref is not None and ref.get("offset") not in ([0, 0], (0, 0)):
                return None, f"path step {i + 1} targets a row that needs a scrolled viewport; restore only replays steps visible without scrolling"
            entry = next((e for e in m.tab.get(st["from_state"], []) if e["key"] == st["key"]), None)
            nxt = next((sid for sid in m.order if m.by_id[sid]["family"] == st["to_family"]), None)
            steps.append({"kind": "tap", "from_state": st["from_state"], "key": st["key"], "label": (entry or {}).get("label"), "expect_state": nxt, "expect_family": st["to_family"],
                          "describe": f"tap {(entry or {}).get('label')!r} in {st['from_state']}"})
        return steps, None

    def _restore(self, req, obs, snap, ack):
        m = self.m
        to = req.get("to")
        steps, problem = self._plan(to, snap)
        plan = [{k: v for k, v in s.items() if k in ("kind", "from_state", "key", "label", "expect_state", "inferred", "describe")} for s in (steps or [])]
        if problem:
            return self._refuse(req, "restore_unavailable", problem, destination=to)
        if req.get("plan_only"):
            self._decision({"rid": self.rid, "action": "restore", "params": self._params(req), "reason": _short(req.get("reason"), REASON_MAX), "verdict": "plan_only",
                            "state_before": self.cur, "version": req.get("version"), "image_ack": ack, "plan": plan})
            return {"ok": True, "verdict": "plan_only", "destination": to, "plan": plan, "note": "nothing was done on the device; pass the same request without plan_only to execute",
                    "version": self.version}
        done, stopped = [], None
        m.recovery["restores"] += 1
        last = (obs, snap)
        for i, st in enumerate(steps):
            cobs, csnap = m._look()
            fam_now = m._family(csnap)[0]
            exp_from = m.by_id[st["from_state"]]["family"]
            if fam_now != exp_from:
                stopped = {"step": i + 1, "reason": "unexpected_state", "detail": "the screen is not the one the plan expects before this step"}
                break
            if csnap["window"]["kind"] == "other_package":
                stopped = {"step": i + 1, "reason": "left_app", "detail": "the target app is not in front"}
                break
            try:
                if st["kind"] == "back":
                    self.engine.back()
                    m.recovery["back_presses"] += 1
                else:
                    rows = m._keys(csnap, cobs, 0, m.positional.get(st["from_state"], frozenset()))
                    base, _, absr = st["key"].partition("@")
                    ay = ax = None
                    if absr and ":" in absr and not absr.startswith("u"):
                        with contextlib.suppress(ValueError):
                            ay, ax = (int(v) for v in absr.split(":"))
                    el = next((r for r in rows if r["key"] == base and (ay is None or (abs(r["bounds"][1] - ay) <= ROW_TOL and abs(r["bounds"][0] - ax) <= ROW_TOL))), None)
                    if el is None:
                        stopped = {"step": i + 1, "reason": "target_not_found", "detail": "the step's control was not found on this screen"}
                        break
                    dlg = m._dialog_assess(csnap, cobs) if csnap["window"]["kind"] in DIALOG_KINDS else None
                    verdict, why = self._verdict(csnap, cobs, el, dlg, scoped=False)
                    if verdict != "ok":
                        stopped = {"step": i + 1, "reason": "refused", "detail": f"the safety policy now refuses this step: {verdict}"}
                        break
                    self.engine.tap(el)
                    m.recovery["replays"] += 1
                last = m._look(capture=True)
            except EngineError as e:
                stopped = {"step": i + 1, "reason": "unknown_delivery", "detail": str(e)[:200]}
                break
            fam_after = m._family(last[1])[0]
            ok = fam_after == st["expect_family"]
            rec = {"rid": self.rid, "step": i + 1, "kind": st["kind"], "from_state": st["from_state"], "expect": st["expect_state"], "ok": ok, "capture": last[0].get("capture"), "t": iso()}
            self.run.append_jsonl("agent/recovery.jsonl", rec)
            done.append(rec)
            if not ok:
                stopped = {"step": i + 1, "reason": "unexpected_state", "detail": "the step led to a different screen than recorded"}
                break
        digest = self._capture_digest("after restore", post=last if not done else last)
        reached = self.cur == to
        self._decision({"rid": self.rid, "action": "restore", "params": self._params(req), "reason": _short(req.get("reason"), REASON_MAX), "verdict": "performed" if reached else "stopped",
                        "state_before": digest["state_ref"], "state_after": self.cur, "version": req.get("version"), "image_ack": ack, "executed_steps": len(done),
                        "planned_steps": len(plan), "stopped": stopped})
        return {"ok": reached, "verdict": "performed" if reached else "stopped", "destination": to, "plan": plan, "executed": done, "stopped": stopped, "reached": reached,
                "digest": digest}

    # ---- mark and stop (no device action) ------------------------------------------------------------------------------------------
    def _mark(self, req):
        kind = req.get("kind")
        if kind not in MARK_KINDS:
            return self._refuse(req, "bad_kind", f"kind must be one of {MARK_KINDS}")
        state = self.m.by_id.get(self.cur)
        cap = (state["captures"] or [None])[-1] if state else None
        label, key = None, None
        item = getattr(self, "_emap", {}).get(req.get("element")) if req.get("element") else None
        if req.get("element") and item is None:
            return self._refuse(req, "unknown_element", f"{req.get('element')!r} is not in the latest digest")
        if item:
            label, key = item["label"], item["ident"]
        rec = {"kind": kind, "state": self.cur, "element": label, "key": key, "reason": _short(req.get("reason"), REASON_MAX), "capture": cap, "at": iso()}
        if kind == "unsupported_action":
            self.m.unsupported.append({"state": self.cur, "action": req.get("action_name") or "unspecified", "element": label, "key": key, "reason": rec["reason"], "capture": cap, "at": iso()})
            entry = next((x for x in self.m.tab.get(self.cur, []) if key and x["key"] == key), None)
            if entry:
                entry.update(status="blocked", outcome="unsupported_action", reason=rec["reason"])
        elif kind == "out_of_scope" and key:
            entry = next((x for x in self.m.tab.get(self.cur, []) if x["key"] == key), None)
            if entry and entry["status"] == "pending":
                entry.update(status="skipped", outcome="skipped_out_of_scope", reason=rec["reason"])
        self._decision({"rid": self.rid, "action": "mark", "params": self._params(req), "reason": rec["reason"], "verdict": "performed", "state_before": self.cur, "evidence": {"capture": cap}})
        return {"ok": True, "verdict": "performed", "recorded": rec}

    def _stop(self, req):
        ev = [x.strip() for x in str(req.get("evidence") or "").split(",") if x.strip()]
        valid = [x for x in ev if x in self.m.by_id or x in self.recorder.records]
        if not ev or len(valid) != len(ev):
            return self._refuse(req, "evidence_required", "name existing state ids or capture ids that support the reason (comma separated)", unknown=[x for x in ev if x not in valid])
        self.stop_info = {"reason": _short(req.get("reason"), REASON_MAX), "evidence": ev, "at": iso()}
        self.m.termination = {"reason": "agent_stop", "detail": self.stop_info["reason"], "evidence": ev}
        self._decision({"rid": self.rid, "action": "stop", "params": {"evidence": ev}, "reason": self.stop_info["reason"], "verdict": "performed", "state_before": self.cur})
        self.done = True
        fin = self.finalize()
        return {"ok": True, "verdict": "performed", "stop": self.stop_info, "result_class": fin["result_class"], "exploration_complete": fin["exploration_complete"], "frontier_open": len([f for f in self.m._frontier() if f["status"] in ("pending", "in_flight", "unknown_delivery")]),
                "note": "the frontier left open is reported as such; this stop is the agent's decision, not a claim of full coverage"}

    # ---- engine switching (only when authorised at start) --------------------------------------------------------------------------
    def _switch_engine(self, req):
        to = req.get("to")
        if to not in self.allow_engines:
            return self._refuse({**req, "action": "switch_engine"}, "switch_not_authorized", f"{to!r} is not in --allow-engines for this session")
        if to == self.engine_name:
            return self._refuse({**req, "action": "switch_engine"}, "same_engine", "already using this engine")
        if self.engine_factory is None:
            return self._refuse({**req, "action": "switch_engine"}, "switch_unavailable", "this session has no engine factory")
        old = self.engine._e
        try:
            old.close()                                           # one engine at a time: the old session is closed before the new one opens
        except Exception:
            pass
        new = self.engine_factory(to)
        new.open(self.package, self.activity)
        self.engine._e, self.engine_name = new, to
        digest = self._capture_digest("after engine switch")
        self._decision({"rid": self.rid, "action": "switch_engine", "params": {"to": to}, "reason": _short(req.get("reason"), REASON_MAX), "verdict": "performed",
                        "state_before": self.cur, "evidence": {"capture": digest["capture"]}})
        return {"ok": True, "verdict": "performed", "engine": to, "digest": digest}

    # ---- end / persistence ------------------------------------------------------------------------------------------------------------
    def _end(self, req):
        reason = _short(req.get("reason") or "ended by the client", REASON_MAX)
        if (self.m.termination or {}).get("reason") is None:
            self.m.termination = {"reason": "client_end", "detail": reason}
        self.done = True
        fin = self.finalize()
        return {"ok": True, "verdict": "performed", "ending": True, "summary": fin}

    def finalize(self, reason=None, detail=None):
        """Write the final evidence; idempotent. The frontier is never marked exhausted by a timeout, interruption or crash."""
        if self.final is not None:
            return self.final
        m = self.m
        if reason and (m.termination or {}).get("reason") is None:
            m.termination = {"reason": reason, "detail": detail}
        elif (m.termination or {}).get("reason") is None:
            m.termination = {"reason": "client_end", "detail": "session ended"}
        if m._inflight_entry is not None and m._inflight_entry.get("status") == "in_flight":
            m._inflight_entry["status"] = "unknown_delivery"
            m._inflight_entry["reason"] = "interrupted after the action was sent; delivery unknown, not repeated"
        for sid in m.order:
            m._write_state(m.by_id[sid])
        m._write_traversal()
        m._persist(final=True)
        self._persist(final=True)
        summary = m.summary()
        resumable = m.termination["reason"] != "agent_stop"
        self.final = {"termination": m.termination, "result_class": summary["result_class"], "exploration_complete": summary["exploration_complete"], "states": summary["states"],
                      "decisions": self.decisions, "refusals": len(self.refusals), "unsupported_frontiers": len(m.unsupported), "pending_frontier": summary["pending_frontier"],
                      "unresolved_coverage": summary["unresolved_coverage"], "resumable": resumable, "violations": len(self.engine.violations),
                      "note": "an agent-led run is not complete application coverage; the open frontier is reported, never declared exhausted by a timeout"}
        self.run.write_json("agent/summary.json", self.final)
        return self.final

    def tick(self):
        """Called by the service loop between requests: idle timeout and lock loss. Never touches the device."""
        if not self.done:
            try:
                self.engine.maintain()
            except Exception as e:                           # the engine session could not be re-opened: fail closed, memory is saved, resumable
                self.m.termination = {"reason": "engine_failure", "detail": f"re-opening the engine session failed: {type(e).__name__}: {str(e)[:160]}; memory saved, resume with agent resume"}
                self.done = True
        ka = KEEPALIVE_S.get(self.engine_name)
        if ka and not self.done and self.clock() - self.last_engine_io > ka:
            self.last_engine_io = self.clock()
            try:
                self.engine.observe()                        # read-only (with the bounded link recovery): no device action, does not renew the idle timer
                self.keepalives += 1
            except Exception as e:                           # EngineError or anything unexpected: fail closed, memory is saved, the session is resumable
                self.m.termination = {"reason": "engine_failure", "detail": f"the engine session was lost while waiting: {type(e).__name__}: {str(e)[:160]}; memory saved, resume with agent resume"}
                self.done = True
        if self.done:
            return
        if self.scope is not None and getattr(self.scope, "lock_lost", False):
            self.m.termination = {"reason": "lock_lost", "detail": "the device lock is no longer ours"}
            self.done = True
        elif self.idle_s is not None and self.clock() - self.last_activity > self.idle_s:
            self.m.termination = {"reason": "idle_timeout", "detail": f"no request for {int(self.idle_s)}s; memory saved, the frontier is NOT exhausted; resume with agent resume"}
            self.done = True

    def _persist(self, final=False):
        m = self.m
        with contextlib.suppress(Exception):
            m._persist(final=final)
        mem = {"schema": MEMORY_SCHEMA, "run_id": self.run.run_id, "package": self.package, "mode": "agent_led", "updated": iso(), "engine": self.engine_name, "final": final,
               "current_state": self.cur, "version": self.version, "decisions": self.decisions, "refusals": self.refusals[-50:], "unsupported_frontiers": m.unsupported,
               "offsets": {f"{k[0]}|{k[1]}": v for k, v in self.offs.items()}, "stop": self.stop_info, "termination": m.termination,
               "settings": {k: v for k, v in self.settings.items() if k != "policy"}, "policy": self.settings.get("policy")}
        self.run.write_json("agent-memory.json", mem)


# ---- local socket service ----------------------------------------------------------------------------------------------------------
def socket_dir():
    d = os.path.join("/tmp", f"me-agent-{os.getuid()}")
    os.makedirs(d, mode=0o700, exist_ok=True)
    os.chmod(d, 0o700)
    st = os.stat(d)
    if st.st_uid != os.getuid() or (st.st_mode & 0o077):
        raise AgentError("socket_dir_unsafe", f"{d} is not private to this user")
    return d


def make_server(path):
    with contextlib.suppress(FileNotFoundError):
        os.unlink(path)
    srv = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    old = os.umask(0o177)
    try:
        srv.bind(path)
    finally:
        os.umask(old)
    os.chmod(path, 0o600)
    srv.listen(4)
    srv.settimeout(1.0)
    return srv


def peer(conn):
    """-> {"pid", "uid"} of the connecting process (SO_PEERCRED); the service accepts only its own user."""
    data = conn.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, struct.calcsize("3i"))
    pid, uid, _ = struct.unpack("3i", data)
    return {"pid": pid, "uid": uid}


def serve_forever(session, srv, on_tick=None):
    """The request loop: one connection at a time (device requests are serialised), one JSON line in, one JSON line out. Contains no exploration logic."""
    while not session.done:
        try:
            conn, _ = srv.accept()
        except socket.timeout:
            session.tick()
            if on_tick:
                on_tick()
            continue
        with conn:
            conn.settimeout(30)
            who = peer(conn)
            if who["uid"] != os.getuid():
                conn.sendall(b'{"ok": false, "error": {"code": "forbidden", "message": "only the owning user may use this session"}}\n')
                continue
            try:
                buf = b""
                while not buf.endswith(b"\n") and len(buf) < 1_000_000:
                    chunk = conn.recv(65536)
                    if not chunk:
                        break
                    buf += chunk
                req = json.loads(buf.decode() or "{}")
                out = session.handle(req, who)
            except (ValueError, UnicodeDecodeError):
                out = {"ok": False, "verdict": "error", "error": {"code": "bad_request", "message": "the request is not valid JSON"}}
            with contextlib.suppress(OSError):
                conn.sendall((json.dumps(out) + "\n").encode())
        session.tick()


def client_request(sock_path, req, timeout=900):
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.settimeout(timeout)
    try:
        s.connect(sock_path)
        s.sendall((json.dumps(req) + "\n").encode())
        buf = b""
        while not buf.endswith(b"\n"):
            chunk = s.recv(65536)
            if not chunk:
                break
            buf += chunk
    finally:
        s.close()
    if not buf:
        raise AgentError("service_closed", "the session service closed the connection without an answer")
    return json.loads(buf.decode())


# ---- audit of a finished or running session (read-only) ---------------------------------------------------------------------------
def audit(run_dir):
    """Check, from the recorded request and device-call traces, that no navigation happened outside the agent's requests."""
    def jl(rel):
        p = os.path.join(run_dir, rel)
        if not os.path.exists(p):
            return []
        return [json.loads(l) for l in open(p) if l.strip()]
    allreq, calls, decs = jl("agent/requests.jsonl"), jl("agent/device-calls.jsonl"), jl("agent/decisions.jsonl")
    reqs = [r for r in allreq if r.get("phase", "finished") == "finished"]
    started = {r["rid"]: r for r in allreq if r.get("phase") == "started"}
    acts = jl("actions/actions.jsonl")
    by_rid = {**{r["rid"]: r for r in started.values()}, **{r["rid"]: r for r in reqs}}
    incidents = [{"kind": "request_started_but_not_finished", "rid": r["rid"], "cmd": r["cmd"], "action": r.get("action"),
                  "note": "the service stopped while this request was being served (a device action in it may have been delivered; memory marks it unknown_delivery)"}
                 for rid, r in started.items() if rid not in {x["rid"] for x in reqs}]
    problems, per_rid = [], {}
    calls = [c for c in calls if c.get("kind") not in ("link_recovery", "engine_recycle")]
    for c in calls:
        if c.get("violation") or c.get("rid") is None:
            problems.append({"kind": "device_call_outside_request", "call": c})
            continue
        r = by_rid.get(c["rid"])
        if r is None or r["cmd"] not in ("act", "switch_engine"):
            problems.append({"kind": "device_call_without_act_request", "call": c})
        per_rid.setdefault(c["rid"], []).append(c["call"])
    limits = {"tap": ("tap",), "type": ("input_text",), "scroll": ("scroll",), "back": ("back",), "activate": ("activate",)}
    for rid, cs in per_rid.items():
        r = by_rid.get(rid, {})
        a = r.get("action")
        if a in limits:
            if len(cs) > 1 or (cs and cs[0] not in limits[a]):
                problems.append({"kind": "unexpected_calls_for_action", "rid": rid, "action": a, "calls": cs})
    for r in reqs:
        if r.get("client_pid") is not None and r["client_pid"] == r.get("service_pid"):
            problems.append({"kind": "request_from_the_service_itself", "rid": r["rid"]})
    nav = [d for d in decs if d.get("action") in NAV_ACTIONS and d.get("verdict") in ("performed", "stopped", "unknown_delivery", "unsupported", "plan_only")]
    no_ack = [d["step"] for d in nav if not d.get("image_ack")]
    text_only = [d["step"] for d in nav if str(d.get("image_ack", "")).startswith("text_only")]
    bad_reason = [d["step"] for d in decs if not d.get("reason") or len(d["reason"]) > REASON_MAX]
    performed_acts = [r for r in reqs if r["cmd"] == "act" and r["verdict"] in ("performed", "stopped", "plan_only", "unsupported", "unknown_delivery")]
    action_lines = [a for a in acts if a.get("rid") is not None]
    for a in action_lines:
        if a["rid"] not in by_rid or by_rid[a["rid"]]["cmd"] != "act":
            problems.append({"kind": "action_without_request", "action": a.get("id")})
    if no_ack:
        problems.append({"kind": "navigation_without_image_acknowledgement", "steps": no_ack})
    if bad_reason:
        problems.append({"kind": "missing_or_overlong_reason", "steps": bad_reason})
    return {"ok": not problems, "incidents": incidents, "requests": len(reqs), "act_requests": len([r for r in reqs if r["cmd"] == "act"]), "device_calls": len(calls),
            "navigation_decisions": len(nav), "image_acknowledged": len(nav) - len(no_ack) - len(text_only), "text_only_decisions": len(text_only), "decisions": len(decs),
            "performed_act_requests": len(performed_acts), "action_lines": len(action_lines), "problems": problems}
