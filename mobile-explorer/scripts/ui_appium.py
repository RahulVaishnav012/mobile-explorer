"""Appium + UiAutomator2 implementation of the `UIEngine` interface (ADR-ME-014: primary engine).

Subclasses the promoted `AppiumAdapter` (unchanged) and so inherits its device-identity binding, server/tunnel lifecycle
and cleanup. It only adds UI operations. Every failure is reported as `EngineError`. Requires a held device lock
(construct it inside `RunScope.session()`); a mismatched device is rejected by the base class before any command runs.
"""
import functools, http.client, re
from engine_appium import AppiumAdapter
from me_engine import UIEngine, EngineError, NotDispatched, ObservationDeadline, parse_hierarchy
from me_runner import RunnerError


SYNTHETIC_TEXT_RE = re.compile(r"[A-Za-z0-9 ._-]{1,64}")
ACCOUNT_TEXT_RE = re.compile(r"[\x20-\x7e]{1,128}")


def check_typed_value(text, account=False):
    """The typing boundary of an engine: ordinary typing takes plain synthetic ASCII; an account value (scoped account policy only) takes printable ASCII. Never a newline or any control character."""
    rx = ACCOUNT_TEXT_RE if account else SYNTHETIC_TEXT_RE
    if not isinstance(text, str) or not rx.fullmatch(text):
        raise EngineError("refusing to type: the value is not plain synthetic ASCII" if not account else "refusing to type: an account value must be printable ASCII (no control characters, 1-128 characters)")


class AppiumUI(AppiumAdapter, UIEngine):
    name = "appium"

    def __init__(self, scope, serial=None, daemon_max_s=86400, **kw):
        AppiumAdapter.__init__(self, scope, serial, **kw)       # binds to the locked serial; raises without a lock
        self.daemon_max_s = int(daemon_max_s)                   # runner backstop for the Appium daemon (see start_server)
        self.package = None
        self._activity_supported = True

    # ---- Phase 16: what is PROVEN about an action request ------------------------------------------------------------------------------
    # Every HTTP attempt of the current device action is logged as (effecting, outcome). `refused` = the TCP connect to the local Appium port was refused ([Errno 111]): not one byte
    # of that request left this process. Every other failure is `unknown` (a reset while sending, a partial write, a timeout while waiting, a truncated or missing response: the
    # request may or may not have been executed), and any answer is `answered` (the server saw the request). An action is PROVEN not dispatched only when no effecting request of
    # it was ever answered or unknown, and the request that failed was refused. A client-side retry inside one action (a second request after a failed one) is therefore
    # visible: a retry after an unknown request is never claimed as "not dispatched", and a fallback request is only sent when the first one was proven unsent or definitively
    # rejected as unsupported.
    _NEVER_SENT = ("[errno 111]", "connection refused")
    _NON_EFFECTING_SUFFIXES = ("/element", "/elements", "/source", "/rect", "/screenshot", "/window/rect")

    def _log(self):
        return self.__dict__.setdefault("_reqlog", [])

    @classmethod
    def _is_effecting(cls, method, path):
        return not (method == "GET" or path.endswith(cls._NON_EFFECTING_SUFFIXES))

    # ---- Phase 16: a deadline for read-only observations (the late-effect window) ----------------------------------------------------------
    # While a deadline function is bound, every request and every device shell command of the observation gets min(its own timeout, remaining time) and nothing is started
    # with no time left. The socket timeout bounds each blocking socket operation (connect, one read), not the total wall time of a response that trickles in; and a request
    # already sent is NOT cancelled on the Appium side. The caller therefore still measures the end of every call and reports an overrun (see me_recovery.observe_late_effect).
    deadline_bounded = True

    def set_call_deadline(self, remaining_fn):
        self._deadline_fn = remaining_fn

    def _capped(self, timeout, what):
        fn = getattr(self, "_deadline_fn", None)
        if fn is None:
            return timeout
        rem = fn()
        if rem <= 0.25:
            raise ObservationDeadline(f"the observation window has no time left: {what} was not started")
        return min(timeout, rem)

    def _req(self, method, path, body=None, timeout=120):
        """The promoted adapter's request, with truncated or malformed HTTP reads (`IncompleteRead`, `BadStatusLine`: a link that dropped mid-response)
        classified as the same link error the adapter already reports for connection failures. The promoted adapter itself stays unchanged."""
        eff, log = self._is_effecting(method, path), self._log()
        timeout = self._capped(timeout, f"{method} {path.rsplit('/', 1)[-1]}")
        try:
            out = AppiumAdapter._req(self, method, path, body, timeout)
        except http.client.HTTPException as e:
            log.append((eff, "unknown", None)); del log[:-60]
            raise RunnerError(f"appium unreachable: {type(e).__name__}: {e}"[:300])
        except RunnerError as e:
            m = str(e)
            code = int(m.split("HTTP ", 1)[1].split(":", 1)[0]) if m.startswith("appium HTTP ") and m.split("HTTP ", 1)[1].split(":", 1)[0].isdigit() else None
            if code is not None:
                log.append((eff, "answered", code))
            elif m.startswith("appium unreachable") and any(x in m.lower() for x in self._NEVER_SENT):
                log.append((eff, "refused", None))
            else:
                log.append((eff, "unknown", None))
            del log[:-60]
            raise
        log.append((eff, "answered", 200)); del log[:-60]
        return out

    def _failure(self, msg):
        """EngineError for a failed request of the current action: NotDispatched only when it is PROVEN that no effecting request of this action reached the server."""
        log = self._log()
        refused_now = bool(log) and log[-1][1] == "refused"
        earlier_effecting_sent = any(eff and out != "refused" for eff, out, _ in log[:-1])
        if refused_now and not earlier_effecting_sent:
            return NotDispatched(msg + " (the connection to the local Appium port was refused and no earlier request of this action was sent: the action was never sent)")
        return EngineError(msg)

    def _call(self, fn, *a, **kw):
        try:
            return fn(*a, **kw)
        except RunnerError as e:
            raise self._failure(str(e)[:300])

    def _script(self, name, args):
        return self._call(self._req, "POST", f"/session/{self.sid}/execute/sync", {"script": name, "args": [args]}, 60)

    def start_server(self):
        """Start Appium through the unchanged promoted adapter, but give its daemon the configured maximum lifetime.

        The promoted runner caps every daemon at 1800 s by default (a backstop, layer 2). Exploration itself has no
        duration cap, so the Appium daemon gets `daemon_max_s` (default 86400 s = the runner's ceiling). Only this one
        call is changed: lock/heartbeat, lease-bound termination, ownership-based reaping and command timeouts remain.
        """
        orig = self.scope.start_daemon
        self.scope.start_daemon = functools.partial(orig, max_s=self.daemon_max_s)      # instance attribute, removed below
        try:
            return AppiumAdapter.start_server(self)
        finally:
            self.scope.__dict__.pop("start_daemon", None)

    def open(self, package, activity):
        self.package = package
        self._activity = activity
        self._call(self.start_server)
        self._call(self.create_session, package, activity)
        self.activate(package)                                    # foreground without restarting or clearing

    def activate(self, package):
        self._script("mobile: activateApp", {"appId": package})

    APP_STATES = {0: "not_installed", 1: "not_running", 2: "background", 3: "background", 4: "foreground"}

    def app_state(self, package):
        """Read-only (`mobile: queryAppState`): the process state of the package; None when the engine cannot tell. Implemented and offline-tested only; not live-demonstrated."""
        try:
            v = self._script("mobile: queryAppState", {"appId": package})
        except ObservationDeadline:
            raise
        except EngineError:
            return None
        return self.APP_STATES.get(v) if isinstance(v, int) else None

    def _current_activity(self):
        if not self._activity_supported:
            return None
        try:
            v = self._script("mobile: getCurrentActivity", {})
            return v if isinstance(v, str) and v else None
        except ObservationDeadline:
            raise
        except EngineError:
            self._activity_supported = False                      # not available on this engine/device: fingerprint without it
            return None

    def observe(self):
        xml = self._call(self.source)
        fg, elements = parse_hierarchy(xml, self.package)
        return {"package": fg, "activity": self._current_activity(), "elements": elements, "hierarchy_xml": xml}

    def tap(self, element):
        l, t, r, b = element["bounds"]
        self._script("mobile: clickGesture", {"x": (l + r) // 2, "y": (t + b) // 2})

    def window_info(self, deep=True):
        """Keyboard visibility from two independent sources (the second only when deep): the UiAutomator2 command and a read-only system query
        (`dumpsys input_method`). Each may be unsupported (None); disagreement is resolved to unknown by the state model."""
        out = {"keyboard": None, "keyboard_check": None}
        try:
            v = self._script("mobile: isKeyboardShown", {})
            out["keyboard"] = bool(v) if isinstance(v, bool) else None
        except ObservationDeadline:
            raise
        except EngineError:
            pass
        if not deep:
            return out
        try:
            r = self.scope.device_shell(self.serial, "dumpsys input_method", self._capped(20, "dumpsys input_method"))
            m = re.search(r"mInputShown=(true|false)", r.get("stdout", "")) if r.get("status") == "ok" else None
            out["keyboard_check"] = (m.group(1) == "true") if m else None
        except ObservationDeadline:
            raise
        except Exception:
            pass
        return out

    SCROLL_VARIANTS = ("percent_x100", "element_origin", "inset_area")

    def scroll(self, container, direction="down", percent=0.6, variant=None, area_fallback=False):
        """One scrollGesture inside the container's bounds. Returns what the engine reported (can_scroll_more) and the exact arguments sent.
        `variant` is a DIAGNOSTIC comparison form (never the default): percent_x100 (the percent as a number of hundredths: the installed driver's own comment says 0-100 while its documentation says 1.0 is 100 percent), element_origin (the scrollable found by its description and used as the gesture origin instead of an area), inset_area (an area inset from the container's edges)."""
        if variant not in (None,) + self.SCROLL_VARIANTS:
            raise EngineError(f"unknown scroll variant {variant!r}")
        if variant is None:
            # FOUND BY THE DIAGNOSIS (ScrollLab runs, 2026-12-10): the area-only form of `mobile: scrollGesture` (left/top/width/height) moved nothing on a plain ScrollView and ListView and returned false, while the same gesture with the
            # scrollable ELEMENT as its origin moved the content (rows left and entered, canScrollMore true). The element form is therefore the default; the area form is only a flagged fallback when no unique element can be found.
            eid, how = self._find_scrollable(container)
            if eid:
                v = self._script("mobile: scrollGesture", {"elementId": eid, "direction": direction, "percent": percent})
                return {"performed": True, "can_scroll_more": v if isinstance(v, bool) else None, "arguments_sent": {"direction": direction, "percent": percent}, "variant": None, "form": f"element_origin({how})"}
            if not area_fallback:
                raise EngineError("capability_unavailable: no unique scrollable element was found for the element-origin form; the area-only form (known to move nothing here) is NOT used without an explicit approved fallback")
        l, t, r, b = container["bounds"]
        args = {"left": l, "top": t, "width": r - l, "height": b - t, "direction": direction, "percent": percent}
        if variant == "percent_x100":
            args["percent"] = percent * 100
        elif variant == "inset_area":
            w, h = r - l, b - t
            args.update({"left": l + int(0.10 * w), "top": t + int(0.10 * h), "width": int(0.80 * w), "height": int(0.70 * h)})
        elif variant == "element_origin":
            desc = (container.get("desc") or "").strip()
            if not desc:
                raise EngineError("element_origin needs the container's description (none was observed)")
            el = self._req("POST", f"/session/{self.sid}/element", {"using": "accessibility id", "value": desc})
            eid = (el or {}).get("element-6066-11e4-a52e-4f735466cecf") or (el or {}).get("ELEMENT")
            if not eid:
                raise EngineError("element_origin: the container element was not found by its description")
            args = {"elementId": eid, "direction": direction, "percent": percent}
        v = self._script("mobile: scrollGesture", args)
        return {"performed": True, "can_scroll_more": v if isinstance(v, bool) else None, "arguments_sent": {k: x for k, x in args.items() if k != "elementId"}, "variant": variant, "form": "element_origin(variant)" if "elementId" in args else ("area_fallback" if variant is None else f"area({variant})")}

    def _find_scrollable(self, container):
        """The scrollable element of a bound container: by its content description (accessibility id) when it has one, else by class and an exact bounds match. -> (element id, how) or (None, None); never a guess among several."""
        def eid_of(el):
            return (el or {}).get("element-6066-11e4-a52e-4f735466cecf") or (el or {}).get("ELEMENT")
        desc = (container.get("desc") or "").strip()
        try:
            if desc:
                e = eid_of(self._req("POST", f"/session/{self.sid}/element", {"using": "accessibility id", "value": desc}))
                if e:
                    return e, "accessibility id"
            rid = (container.get("resource_id") or "").strip()
            if rid:
                byrid = self._req("POST", f"/session/{self.sid}/elements", {"using": "-android uiautomator", "value": f'new UiSelector().resourceId("{rid}")'}) or []
                ids = [eid_of(x) for x in byrid if eid_of(x)]
                if len(ids) == 1:
                    return ids[0], "resource id"
            found = self._req("POST", f"/session/{self.sid}/elements", {"using": "class name", "value": container["class"]}) or []
            l, t, r, b = container["bounds"]; hits = []
            for el in found[:80]:
                e = eid_of(el)
                rc = self._req("GET", f"/session/{self.sid}/element/{e}/rect") if e else None
                if rc and (rc["x"], rc["y"], rc["x"] + rc["width"], rc["y"] + rc["height"]) == (l, t, r, b):
                    hits.append(e)
            return (hits[0], "class and bounds") if len(hits) == 1 else (None, None)
        except Exception:
            return None, None

    def swipe(self, surface, direction, percent=0.6):
        """One swipeGesture inside the bound surface's current bounds (a swipe interaction, not a container scroll). Returns the gesture geometry."""
        l, t, r, b = surface["bounds"]
        if r <= l or b <= t or direction not in ("up", "down", "left", "right") or not (0.0 < percent <= 1.0):
            raise EngineError("swipe needs positive surface bounds, a direction and a percent in (0, 1]")
        self._script("mobile: swipeGesture", {"left": l, "top": t, "width": r - l, "height": b - t, "direction": direction, "percent": percent})
        return {"performed": True, "geometry": {"bounds": [l, t, r, b], "direction": direction, "percent": percent}}

    def long_press(self, element, duration_ms=1000):
        """One longClickGesture at the centre of the element for duration_ms. Nothing that appears is selected."""
        l, t, r, b = element["bounds"]
        if not (200 <= int(duration_ms) <= 10000):
            raise EngineError("long-press duration must be between 200 and 10000 ms")
        self._script("mobile: longClickGesture", {"x": (l + r) // 2, "y": (t + b) // 2, "duration": int(duration_ms)})
        return {"performed": True, "geometry": {"x": (l + r) // 2, "y": (t + b) // 2, "duration_ms": int(duration_ms)}}

    def device_info(self):
        props = (getattr(self.scope, "device", None) or {}).get("props", {}) or {}
        keys = {"model": "ro.product.model", "android_release": "ro.build.version.release", "sdk": "ro.build.version.sdk",
                "abi": "ro.product.cpu.abi"}
        return {k: props.get(v, "unknown") for k, v in keys.items()}

    def input_text(self, element, text, account=False):
        """Focus the field (a tap at its centre) and type `text` through W3C key actions, falling back to `mobile: type`. Ordinary typing: plain synthetic ASCII only.
        `account=True` is passed only by the scoped account policy of the agent-led service: printable ASCII (no control characters, no newline) so that an e-mail address or a
        generated password can be typed. No Enter and no newline either way: nothing is ever submitted here."""
        check_typed_value(text, account)
        self.tap(element)
        acts = []
        for ch in text:
            acts += [{"type": "keyDown", "value": ch}, {"type": "keyUp", "value": ch}]
        try:
            self._call(self._req, "POST", f"/session/{self.sid}/actions", {"actions": [{"type": "key", "id": "keyboard", "actions": acts}]}, 30)
            self._call(self._req, "DELETE", f"/session/{self.sid}/actions", None, 30)
            return {"typed": len(text), "method": "w3c key actions"}
        except EngineError:
            eff = [x for x in self._log() if x[0]]
            if not (eff and eff[-1][1] == "answered" and eff[-1][2] in (404, 405, 501)):
                raise                                                     # a transport failure of the key-action request is an unknown delivery: typing is NEVER repeated through the fallback
            self._script("mobile: type", {"text": text})
            return {"typed": len(text), "method": "mobile: type"}

    def back(self):
        self._call(self._req, "POST", f"/session/{self.sid}/back", {}, 30)

    def reconnect_tunnel(self):
        """Re-open the local tunnel to the run-owned Appium server after a link drop (read-only recovery; the Appium session itself is untouched).
        -> True when a new tunnel was started, False when the tunnel is still alive."""
        if any(p.poll() is None for p in self.scope.tunnels):
            return False
        self._call(self.scope.local_tunnel, self.lp, self.rp)
        return True

    def release_session(self):
        """End the UiAutomator2 session (the server stays up) so that a guarded device operation that needs its own UI dump can read the screen; `resume_session` opens a new one. Nothing is stopped or cleared by this layer."""
        try:
            self.delete_session()
        except RunnerError:
            pass
        return True

    def reconnect_session(self):
        """After a transport failure on a READ-ONLY request: make sure the already-configured Appium server and forward are up (the existing start routine, no configuration change), drop the dead session and open a new one on the same package. Nothing is stopped, cleared or restarted on the device."""
        self._call(self.start_server)
        try:
            self.delete_session()
        except Exception:
            self.sid = None
        self._call(self.create_session, self.package, getattr(self, "_activity", None))
        return True

    def resume_session(self, attempts=2):
        """Open a new UiAutomator2 session on the same package, at most `attempts` times (bounded); the app is not restarted or cleared (noReset)."""
        last = None
        for _ in range(max(1, int(attempts))):
            try:
                self._call(self.create_session, self.package, getattr(self, "_activity", None))
                return True
            except Exception as e:
                last = e
        raise EngineError(f"the engine session could not be resumed after {attempts} attempts: {last.__class__.__name__}")

    def close(self):
        try:
            self.delete_session()
        except RunnerError:
            pass                                                  # the scope cleanup reaps the server/tunnel/forwards anyway


def _guard_action(fn):
    """Each device action starts a fresh request log; any RunnerError escaping a direct request becomes the classified EngineError (never a bare RunnerError)."""
    @functools.wraps(fn)
    def wrapper(self, *a, **kw):
        self._log().clear()
        try:
            return fn(self, *a, **kw)
        except RunnerError as e:
            raise self._failure(str(e)[:300])
    return wrapper


for _n in ("tap", "back", "scroll", "swipe", "long_press", "input_text", "activate"):
    setattr(AppiumUI, _n, _guard_action(getattr(AppiumUI, _n)))
