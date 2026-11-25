"""Appium + UiAutomator2 adapter for the Phase 0 runner prototype (ADR-ME-015: adapters are kept
separate from the runner core). Server and SSH tunnel are RUN-OWNED: started inside a RunScope and
torn down by scope.cleanup(). Paths come from ME_ENGINES_DIR / ME_ANDROID_SDK_ROOT / ME_JAVA_HOME.
"""
import base64, json, os, time, urllib.request, urllib.error
from me_runner import RunnerError, _adb


class AppiumAdapter:
    def __init__(self, scope, serial, remote_port=4733, local_port=14733, system_port=8211):
        self.scope, self.serial = scope, serial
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

    def create_session(self, package=None, activity=None, udid=None):
        caps = {"platformName": "Android", "appium:automationName": "UiAutomator2", "appium:udid": udid or self.serial,
                "appium:noReset": True, "appium:newCommandTimeout": 60, "appium:adbExecTimeout": 30000,
                "appium:systemPort": self.system_port}
        self.scope.own_forward(udid or self.serial, f"tcp:{self.system_port}", "tcp:6790")   # declared so cleanup can remove it
        if not getattr(self, "_hook_registered", False):          # device-side residue after an engine crash (verified: EV-0xx probe)
            self._hook_registered = True
            ser = udid or self.serial
            self.scope.add_cleanup("appium_uiautomator2_server",
                                   lambda: self.scope.device_shell(ser, "am force-stop io.appium.uiautomator2.server"))
        if package:
            caps.update({"appium:appPackage": package, "appium:appActivity": activity})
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
        """Test hook: crash the run-owned Appium server (pid recorded by this run)."""
        return self.scope.exec(f"kill -9 {int(self.server_pid)}", 10)
