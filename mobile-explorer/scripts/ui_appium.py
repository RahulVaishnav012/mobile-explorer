"""Appium + UiAutomator2 implementation of the `UIEngine` interface (ADR-ME-014: primary engine).

Subclasses the promoted `AppiumAdapter` (unchanged) and so inherits its device-identity binding, server/tunnel lifecycle
and cleanup. It only adds UI operations. Every failure is reported as `EngineError`. Requires a held device lock
(construct it inside `RunScope.session()`); a mismatched device is rejected by the base class before any command runs.
"""
import functools, http.client, re
from engine_appium import AppiumAdapter
from me_engine import UIEngine, EngineError, parse_hierarchy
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

    def _req(self, method, path, body=None, timeout=120):
        """The promoted adapter's request, with truncated or malformed HTTP reads (`IncompleteRead`, `BadStatusLine`: a link that dropped mid-response)
        classified as the same link error the adapter already reports for connection failures. The promoted adapter itself stays unchanged."""
        try:
            return AppiumAdapter._req(self, method, path, body, timeout)
        except http.client.HTTPException as e:
            raise RunnerError(f"appium unreachable: {type(e).__name__}: {e}"[:300])

    def _call(self, fn, *a, **kw):
        try:
            return fn(*a, **kw)
        except RunnerError as e:
            raise EngineError(str(e)[:300])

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
        self._call(self.start_server)
        self._call(self.create_session, package, activity)
        self.activate(package)                                    # foreground without restarting or clearing

    def activate(self, package):
        self._script("mobile: activateApp", {"appId": package})

    def _current_activity(self):
        if not self._activity_supported:
            return None
        try:
            v = self._script("mobile: getCurrentActivity", {})
            return v if isinstance(v, str) and v else None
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
        except EngineError:
            pass
        if not deep:
            return out
        try:
            r = self.scope.device_shell(self.serial, "dumpsys input_method", 20)
            m = re.search(r"mInputShown=(true|false)", r.get("stdout", "")) if r.get("status") == "ok" else None
            out["keyboard_check"] = (m.group(1) == "true") if m else None
        except Exception:
            pass
        return out

    def scroll(self, container, direction="down", percent=0.6):
        """One scrollGesture inside the container's bounds. Returns what the engine reported (can_scroll_more)."""
        l, t, r, b = container["bounds"]
        v = self._script("mobile: scrollGesture", {"left": l, "top": t, "width": r - l, "height": b - t,
                                                   "direction": direction, "percent": percent})
        return {"performed": True, "can_scroll_more": v if isinstance(v, bool) else None}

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

    def close(self):
        try:
            self.delete_session()
        except RunnerError:
            pass                                                  # the scope cleanup reaps the server/tunnel/forwards anyway
