import json, subprocess, threading, time, os
HOST = os.environ.get("ME_SSH_ALIAS", "mobile-explorer-host")
class MCP:
    def __init__(self, sdk="/home/kali/Android/Sdk", server="~/me-engines/mobile-mcp/node_modules/.bin/mcp-server-mobile"):
        cmd = f"ANDROID_HOME={sdk} ANDROID_SDK_ROOT={sdk} PATH={sdk}/platform-tools:$PATH exec node {server}"
        self.p = subprocess.Popen(["ssh", "-o", "BatchMode=yes", HOST, cmd], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, bufsize=1)
        self.id = 0; self.err = []
        threading.Thread(target=lambda: [self.err.append(l) for l in self.p.stderr], daemon=True).start()
    def rpc(self, method, params=None, timeout=90):
        self.id += 1; i = self.id
        self.p.stdin.write(json.dumps({"jsonrpc": "2.0", "id": i, "method": method, "params": params or {}}) + "\n"); self.p.stdin.flush()
        t = time.time()
        while time.time() - t < timeout:
            line = self.p.stdout.readline()
            if not line: raise RuntimeError("server closed: " + "".join(self.err)[-300:])
            try: m = json.loads(line)
            except Exception: continue
            if m.get("id") == i:
                if "error" in m: raise RuntimeError(json.dumps(m["error"])[:300])
                return m["result"]
        raise TimeoutError(method)
    def init(self):
        r = self.rpc("initialize", {"protocolVersion": "2025-03-26", "capabilities": {}, "clientInfo": {"name": "me-phase0", "version": "0"}})
        self.p.stdin.write(json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}) + "\n"); self.p.stdin.flush(); return r
    def tools(self): return self.rpc("tools/list")["tools"]
    def call(self, name, args=None, timeout=90): return self.rpc("tools/call", {"name": name, "arguments": args or {}}, timeout)
    def close(self):
        try: self.p.stdin.close(); self.p.terminate()
        except Exception: pass
def text_of(res): return "".join(c.get("text", "") for c in res.get("content", []) if c.get("type") == "text")
