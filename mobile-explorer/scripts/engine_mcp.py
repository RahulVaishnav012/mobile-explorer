"""Shared base for UI engines that speak the Model Context Protocol over stdio (Mobile MCP, Maestro MCP).

Run ownership and exclusivity (ADR-ME-015): an adapter is bound to the device protected by the run's lock (construct it inside `RunScope.session()`),
the remote server process carries this run's ME_RUN_ID so the runner's cleanup reaps it, and only tools on an explicit allow-list can be called:
install, uninstall, cloud, location, clipboard, URL, log and recording tools are never reachable through an adapter.
"""
import json, re, subprocess, threading, time
from me_engine import EngineError
from me_runner import RunnerError, DeviceMismatch

SAFE_TOKEN = re.compile(r"[A-Za-z0-9_./:=@ ~-]+")


class McpStdio:
    def __init__(self, scope, command, allowed, name, serial=None, opener=None):
        if scope.lock is None:
            raise RunnerError(f"{name} adapter requires an exclusive device lock (create it inside RunScope.session())")
        locked = scope.lock[0]
        if serial is not None and serial != locked:
            scope.log("device_mismatch_rejected", requested=serial, locked=locked, where=f"{name}.__init__")
            raise DeviceMismatch(f"adapter target {serial!r} != locked device {locked!r}")
        if not SAFE_TOKEN.fullmatch(command.replace("$PATH", "").replace("$HOME", "")):      # only these two shell variables are allowed in the command
            raise RunnerError("unsafe engine command")
        self.scope, self.serial, self.command, self.allowed, self.name = scope, locked, command, frozenset(allowed), name
        self.p, self._id, self.err = None, 0, []
        self._opener = opener                                    # tests inject a local fake server; real runs use ssh to the execution host

    def start(self, timeout=120):
        cmd = f"export ME_RUN_ID={self.scope.run_id}; {self.command}"
        argv = self._opener(cmd) if self._opener else ["ssh", "-o", "BatchMode=yes", self.scope.host, cmd]
        self.p = subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, bufsize=1)
        threading.Thread(target=lambda: [self.err.append(l) for l in self.p.stderr if len(self.err) < 4000], daemon=True).start()
        self.scope.log("mcp_engine_started", engine=self.name)
        self._rpc("initialize", {"protocolVersion": "2025-03-26", "capabilities": {}, "clientInfo": {"name": "mobile-explorer", "version": "0"}}, timeout)
        self.p.stdin.write(json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}) + "\n")
        self.p.stdin.flush()

    def tools(self):
        return [t["name"] for t in self._rpc("tools/list", {}, 60).get("tools", [])]

    def _rpc(self, method, params, timeout):
        if self.p is None or self.p.poll() is not None:
            raise EngineError(f"{self.name} server is not running: " + "".join(self.err)[-200:])
        self._id += 1
        i = self._id
        try:
            self.p.stdin.write(json.dumps({"jsonrpc": "2.0", "id": i, "method": method, "params": params}) + "\n")
            self.p.stdin.flush()
        except (BrokenPipeError, OSError) as e:
            raise EngineError(f"{self.name} server pipe closed: {e}")
        t0 = time.time()
        while time.time() - t0 < timeout:
            line = self.p.stdout.readline()
            if not line:
                raise EngineError(f"{self.name} server closed: " + "".join(self.err)[-200:])
            try:
                m = json.loads(line)
            except ValueError:
                continue
            if m.get("id") == i:
                if "error" in m:
                    raise EngineError(f"{self.name} error: " + json.dumps(m["error"])[:300])
                return m.get("result") or {}
        raise EngineError(f"{self.name} {method} timed out after {timeout}s")

    def call(self, tool, args=None, timeout=90):
        """Call an allow-listed tool; the result is returned as the raw MCP result (content list)."""
        if tool not in self.allowed:
            raise EngineError(f"tool {tool!r} is not on the {self.name} allow-list and is never called")
        res = self._rpc("tools/call", {"name": tool, "arguments": args or {}}, timeout)
        if res.get("isError"):
            raise EngineError(f"{self.name} {tool} failed: " + self.text(res)[:300])
        return res

    @staticmethod
    def text(res):
        return "".join(c.get("text", "") for c in res.get("content", []) if c.get("type") == "text")

    @staticmethod
    def image(res):
        import base64
        for c in res.get("content", []):
            if c.get("type") == "image":
                return base64.b64decode(c["data"])
        raise EngineError("the engine returned no image")

    def diagnostics(self):
        """What the engine server reported and how it ended, for the run's evidence (bounded)."""
        return {"engine": self.name, "returncode": (self.p.poll() if self.p is not None else None), "stderr_lines": len(self.err), "stderr_tail": "".join(self.err[-60:])[-6000:],
                "stderr_head": "".join(self.err[:12])[:1500]}

    def close(self, wait_s=30):
        """Close the server (stdin EOF, then terminate) and wait for it to exit so its own cleanup (for Maestro: removing its driver) is finished."""
        try:
            if self.p is not None:
                self.p.stdin.close()
                self.p.terminate()
                try:
                    self.p.wait(timeout=wait_s)
                except Exception:
                    self.p.kill()
        except Exception:
            pass


# ---- normalised tree -> UiAutomator-style hierarchy XML, shared by the adapters ------------------------------------------------------
from xml.sax.saxutils import quoteattr
from me_engine import UIEngine, parse_hierarchy

_BOUNDS = re.compile(r"\[(-?\d+),(-?\d+)\]\[(-?\d+),(-?\d+)\]")


def to_xml(roots, package_of_root, width, height):
    """Build the hierarchy text the shared parser and the Phase 3 snapshot read. roots: list of normalised nodes
    {cls, text, desc, rid, bounds [l,t,r,b], clickable, scrollable, enabled, checked, focused, children[]}; package_of_root(root) -> package."""
    def node(n, pkg):
        b = n["bounds"]
        kids = "".join(node(c, pkg) for c in n.get("children", []))
        return (f'<{n["cls"]} package={quoteattr(pkg)} class={quoteattr(n["cls"])} text={quoteattr(n.get("text", ""))} resource-id={quoteattr(n.get("rid", ""))} '
                f'content-desc={quoteattr(n.get("desc", ""))} checkable="{str(bool(n.get("checkable"))).lower()}" checked="{str(bool(n.get("checked"))).lower()}" '
                f'clickable="{str(bool(n.get("clickable"))).lower()}" enabled="{str(n.get("enabled", True)).lower()}" focusable="false" focused="{str(bool(n.get("focused"))).lower()}" '
                f'long-clickable="false" password="{str(bool(n.get("password"))).lower()}" scrollable="{str(bool(n.get("scrollable"))).lower()}" selected="false" '
                f'bounds="[{b[0]},{b[1]}][{b[2]},{b[3]}]" displayed="true">{kids}</{n["cls"]}>')
    body = "".join(node(r, package_of_root(r)) for r in roots)
    return f'<?xml version="1.0" encoding="UTF-8"?><hierarchy rotation="0" width="{width}" height="{height}">{body}</hierarchy>'


def nest_flat(items):
    """Rebuild a tree from a flat, document-ordered element list using bounds containment (no depth information is available): each element becomes a child
    of the nearest earlier element whose bounds contain it. An approximation, recorded as such in the engine capabilities."""
    roots, stack = [], []
    for it in items:
        it = {**it, "children": []}
        b = it["bounds"]
        while stack and not (stack[-1]["bounds"][0] <= b[0] and stack[-1]["bounds"][1] <= b[1] and stack[-1]["bounds"][2] >= b[2] and stack[-1]["bounds"][3] >= b[3]):
            stack.pop()
        (stack[-1]["children"] if stack else roots).append(it)
        stack.append(it)
    return roots


class McpUI(UIEngine):
    """Common behaviour of the stdio engines: foreground package and activity and the keyboard state come from read-only system queries (not from the
    engine), the observation is rebuilt as a hierarchy XML so the unchanged DFS core runs on it. Subclasses supply the engine-specific primitives."""
    name = "abstract-mcp"
    capabilities = {}

    recycle_s = None            # seconds after which this engine's own session must be re-opened (set by a subclass that needs it; see MaestroUI)
    LOST_RE = re.compile(r"UiAutomation not connected")

    def __init__(self, scope, serial=None, clock=time.monotonic, recycle_s=None, **kw):
        self.scope, self.serial = scope, (scope.lock[0] if scope.lock else None)
        self.package, self.size = None, None
        self.mcp = None
        self._clock, self._session_t, self.recycles = clock, None, []
        if recycle_s is not None:
            self.recycle_s = recycle_s

    def diagnostics(self):
        return self.mcp.diagnostics() if self.mcp is not None else None

    # -- session recycling (the engine session ME itself started; never another process) ---------------------------------------------
    def recycle_due(self):
        return bool(self.recycle_s) and self._session_t is not None and self._clock() - self._session_t >= self.recycle_s

    def _reopen(self):
        raise NotImplementedError

    def recycle(self, why):
        """Close this engine's own server and start a fresh one. Between operations only: the app and the screen are not touched."""
        self.scope.log("engine_recycle", engine=self.name, why=why)
        self.recycles.append({"why": why, "t": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "after_s": round(self._clock() - self._session_t, 1) if self._session_t is not None else None})
        self._reopen()
        self._session_t = self._clock()

    def recycle_if_due(self):
        if self.recycle_due():
            self.recycle("scheduled: before the emulator's livelock watchdog can kill adbd")
            return True
        return False

    def _read_with_recovery(self, fn):
        """A read-only call; when the driver lost its UiAutomation connection, recycle the session once and try again (a sent action is never retried)."""
        self.recycle_if_due()
        try:
            return fn()
        except EngineError as e:
            if not self.LOST_RE.search(str(e)):
                raise
            self.recycle("recovery: UiAutomation not connected")
            return fn()

    # -- system queries (read-only adb through the locked session) --------------------------------------------------------------------
    def _shell(self, cmd, timeout=30):
        r = self.scope.device_shell(self.serial, cmd, timeout)
        if r.get("status") != "ok":
            raise EngineError(f"device query failed: {cmd}")
        return r.get("stdout", "")

    def _foreground(self):
        out = self._shell("dumpsys activity activities", 40)
        m = re.search(r"mResumedActivity: ActivityRecord\{[^ ]+ u\d+ ([A-Za-z0-9_.]+)/([A-Za-z0-9_.$]+)", out)
        if not m:
            return None, None
        pkg, act = m.group(1), m.group(2)
        return pkg, (act if act.startswith(".") else (act[len(pkg):] if act.startswith(pkg + ".") else act))

    def window_info(self, deep=True):
        try:
            m = re.search(r"mInputShown=(true|false)", self._shell("dumpsys input_method", 30))
            return {"keyboard": (m.group(1) == "true") if m else None, "keyboard_check": None}
        except EngineError:
            return {"keyboard": None, "keyboard_check": None}

    def device_info(self):
        props = (getattr(self.scope, "device", None) or {}).get("props", {}) or {}
        keys = {"model": "ro.product.model", "android_release": "ro.build.version.release", "sdk": "ro.build.version.sdk", "abi": "ro.product.cpu.abi"}
        return {k: props.get(v, "unknown") for k, v in keys.items()}

    def observe(self):
        roots, width, height = self._read_with_recovery(self._tree)
        fg, activity = self._foreground()
        roots = self._group_app_roots(roots, fg)
        xml = to_xml(roots, lambda r: self._root_package(r, fg), width, height)
        pkg, elements = parse_hierarchy(xml, self.package)
        return {"package": fg or pkg, "activity": activity, "elements": elements, "hierarchy_xml": xml}

    @classmethod
    def _group_app_roots(cls, roots, fg):
        """These engines give no window structure, so a flat list can yield several top-level nodes for one app window. Wrap the non-system roots in one
        synthetic window node (bounds = their union) so the window-kind inference sees a single window, as it does for a UiAutomator hierarchy."""
        app = [r for r in roots if cls._root_package(r, fg) != "com.android.systemui"]
        if len(app) < 2:
            return roots
        b = [min(r["bounds"][0] for r in app), min(r["bounds"][1] for r in app), max(r["bounds"][2] for r in app), max(r["bounds"][3] for r in app)]
        win = {"cls": "android.widget.FrameLayout", "text": "", "desc": "", "rid": "", "bounds": b, "children": app}
        return [win] + [r for r in roots if r not in app]

    @staticmethod
    def _root_package(root, fg):
        def has_systemui(n):
            return str(n.get("rid", "")).startswith("com.android.systemui") or any(has_systemui(c) for c in n.get("children", []))
        return "com.android.systemui" if has_systemui(root) else (fg or "unknown")

    def scroll(self, container, direction="down", percent=0.6):
        l, t, r, b = container["bounds"]
        cx, cy, w, h = (l + r) // 2, (t + b) // 2, r - l, b - t
        dx, dy = {"down": (0, -1), "up": (0, 1), "right": (-1, 0), "left": (1, 0)}[direction]
        x0, y0 = cx - int(dx * w * percent / 2), cy - int(dy * h * percent / 2)
        x1, y1 = cx + int(dx * w * percent / 2), cy + int(dy * h * percent / 2)
        self.recycle_if_due()
        self._swipe(x0, y0, x1, y1)
        return {"performed": True, "can_scroll_more": None}               # these engines do not report whether more content remains

    def tap(self, element):
        l, t, r, b = element["bounds"]
        self.recycle_if_due()
        self._tap((l + r) // 2, (t + b) // 2)

    def close(self):
        if self.mcp is not None:
            self.mcp.close()
