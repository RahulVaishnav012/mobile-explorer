"""Appium + UiAutomator2 implementation of the `UIEngine` interface (ADR-ME-014: primary engine).

Subclasses the promoted `AppiumAdapter` (unchanged) and so inherits its device-identity binding, server/tunnel lifecycle
and cleanup. It only adds UI operations. Every failure is reported as `EngineError`. Requires a held device lock
(construct it inside `RunScope.session()`); a mismatched device is rejected by the base class before any command runs.
"""
import base64
from engine_appium import AppiumAdapter
from me_engine import UIEngine, EngineError, parse_hierarchy
from me_runner import RunnerError


class AppiumUI(AppiumAdapter, UIEngine):
    name = "appium"

    def __init__(self, scope, serial=None, **kw):
        AppiumAdapter.__init__(self, scope, serial, **kw)       # binds to the locked serial; raises without a lock
        self.package = None
        self._activity_supported = True

    def _call(self, fn, *a, **kw):
        try:
            return fn(*a, **kw)
        except RunnerError as e:
            raise EngineError(str(e)[:300])

    def _script(self, name, args):
        return self._call(self._req, "POST", f"/session/{self.sid}/execute/sync", {"script": name, "args": [args]}, 60)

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

    def back(self):
        self._call(self._req, "POST", f"/session/{self.sid}/back", {}, 30)

    def close(self):
        try:
            self.delete_session()
        except RunnerError:
            pass                                                  # the scope cleanup reaps the server/tunnel/forwards anyway
