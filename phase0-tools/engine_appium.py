"""Appium + UiAutomator2 adapter for the Phase 0 runner prototype (ADR-ME-015: adapters are kept
separate from the runner core). Server and SSH tunnel are RUN-OWNED: started inside a RunScope and
torn down by scope.cleanup(). Paths come from ME_ENGINES_DIR / ME_ANDROID_SDK_ROOT / ME_JAVA_HOME.
"""
import base64, json, os, time, urllib.request, urllib.error
from me_runner import RunnerError, DeviceMismatch, _adb


class AppiumAdapter:
    def __init__(self, scope, serial=None, remote_port=4733, local_port=14733, system_port=8211):
        # Bind to the EXACT device protected by this run's device lock (OBS-016). No lock => no adapter.
        if scope.lock is None:
            raise RunnerError("AppiumAdapter requires an exclusive device lock (create it inside RunScope.session())")
        locked = scope.lock[0]
        if serial is not None and serial != locked:
            scope.log("device_mismatch_rejected", requested=serial, locked=locked, where="AppiumAdapter.__init__")
            raise DeviceMismatch(f"adapter target {serial!r} != locked device {locked!r}")
        self.scope, self.serial = scope, locked
        self.system_port = int(system_port)        # UiAutomator2 server forward (host tcp:<system_port> -> device tcp:6790)
        self.rp, self.lp = int(remote_port), int(local_port)
        self.base = f"http://127.0.0.1:{self.lp}"
        self.sid = None
        self.server_pid = None

    def start_server(self):
        eng = os.environ.get("ME_ENGINES_DIR", "$HOME/me-engines")
        sdk = os.environ["ME_ANDROID_SDK_ROOT"]
        java = os.environ.get("ME_JAVA_HOME", "")
        env = f"APPIUM_HOME={eng}/appium-home ANDROID_HOME={sdk} ANDROID_SDK_ROOT={sdk}" + (f" JAVA_HOME={java}" if java else "")
        cmd = (f"cd {eng} && exec env {env} {eng}/appium/node_modules/.bin/appium "
               f"--address 127.0.0.1 --port {self.rp} --log-level info")
        self.server_pid = self.scope.start_daemon("appium", cmd)
        r = self.scope.exec(f"for i in $(seq 1 40); do curl -sf http://127.0.0.1:{self.rp}/status && exit 0; sleep 0.5; done; exit 1", 40)
        if r["status"] != "ok":
            raise RunnerError("appium server did not become ready: " + r["stderr"][:200])
        self.scope.local_tunnel(self.lp, self.rp)

    def _req(self, method, path, body=None, timeout=120):
        data = json.dumps(body).encode() if body is not None else None
        rq = urllib.request.Request(self.base + path, data=data, method=method, headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(rq, timeout=timeout) as f:
                return json.loads(f.read())["value"]
        except urllib.error.HTTPError as e:
            raise RunnerError(f"appium HTTP {e.code}: {e.read().decode()[:250]}")
        except (urllib.error.URLError, ConnectionError, TimeoutError) as e:
            raise RunnerError(f"appium unreachable: {e}")

    def create_session(self, package=None, activity=None, udid=None, caps_extra=None):
        if udid is not None and udid != self.serial:               # reject BEFORE any HTTP/device command
            self.scope.log("device_mismatch_rejected", requested=udid, locked=self.serial, where="AppiumAdapter.create_session")
            raise DeviceMismatch(f"session target {udid!r} != bound device {self.serial!r}")
        caps = {"platformName": "Android", "appium:automationName": "UiAutomator2", "appium:udid": self.serial,
                "appium:noReset": True, "appium:newCommandTimeout": 60, "appium:adbExecTimeout": 30000,
                "appium:systemPort": self.system_port}
        if package:
            caps.update({"appium:appPackage": package, "appium:appActivity": activity})
        if caps_extra:
            caps.update(caps_extra)                                # tests only (e.g. an invalid driver name)
        if not getattr(self, "_registered", False):
            self._registered = True
            self.scope.own_forward(self.serial, f"tcp:{self.system_port}", "tcp:6790")   # declared + persisted
            self.scope.add_cleanup("appium_uiautomator2_server",
                                   lambda: self.scope.device_shell(self.serial, "am force-stop io.appium.uiautomator2.server"),
                                   descriptor=dict(kind="device_shell", serial=self.serial, command="am force-stop io.appium.uiautomator2.server"))
        v = self._req("POST", "/session", {"capabilities": {"alwaysMatch": caps}}, timeout=120)
        self.sid = v["sessionId"]
        return v

    def source(self):
        return self._req("GET", f"/session/{self.sid}/source")

    def screenshot(self):
        return base64.b64decode(self._req("GET", f"/session/{self.sid}/screenshot"))

    def delete_session(self):
        if self.sid:
            try:
                self._req("DELETE", f"/session/{self.sid}", timeout=30)
            finally:
                self.sid = None

    def kill_server_for_test(self):
        """Test hook: crash the run-owned Appium server. server_pid is the daemon WRAPPER; the Appium process is its
        direct child (the command execs into node), so kill that child by pid, not by name."""
        return self.scope.exec(f"kill -9 $(pgrep -P {int(self.server_pid)})", 10)
