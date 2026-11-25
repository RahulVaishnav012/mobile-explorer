import json, urllib.request, base64, time
class Appium:
    def __init__(self, base="http://127.0.0.1:14723"): self.base = base; self.sid = None
    def _req(self, method, path, body=None, timeout=180):
        data = json.dumps(body).encode() if body is not None else None
        r = urllib.request.Request(self.base + path, data=data, method=method, headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(r, timeout=timeout) as f: return json.loads(f.read())["value"]
        except urllib.error.HTTPError as e:
            raise RuntimeError(f"HTTP {e.code} {e.read().decode()[:300]}")
    def start(self, caps):
        v = self._req("POST", "/session", {"capabilities": {"alwaysMatch": caps}}, timeout=300)
        self.sid = v["sessionId"]; return v
    def source(self): return self._req("GET", f"/session/{self.sid}/source")
    def screenshot(self): return base64.b64decode(self._req("GET", f"/session/{self.sid}/screenshot"))
    def find(self, using, value): return self._req("POST", f"/session/{self.sid}/elements", {"using": using, "value": value})
    def click(self, eid): return self._req("POST", f"/session/{self.sid}/element/{eid}/click", {})
    def send_keys(self, eid, text): return self._req("POST", f"/session/{self.sid}/element/{eid}/value", {"text": text})
    def text(self, eid): return self._req("GET", f"/session/{self.sid}/element/{eid}/text")
    def back(self): return self._req("POST", f"/session/{self.sid}/back", {})
    def script(self, name, args=None): return self._req("POST", f"/session/{self.sid}/execute/sync", {"script": name, "args": args or [{}]})
    def stop(self):
        if self.sid: self._req("DELETE", f"/session/{self.sid}"); self.sid = None
