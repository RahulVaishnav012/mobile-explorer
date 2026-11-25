"""Phase 9: network capture engines and the capture manager. Standard library only (mitmproxy runs on the capture host, never imported here).

Responsibilities: a generic `CaptureEngine` interface; the mitmproxy adapter (a managed mitmdump process owned by one capture session: found and stopped by an environment marker, never by a
broad kill); the passive adapter (the existing sockets, counters and log observation, run as a managed host loop); the manager that applies an approved network policy, sets and restores the device
proxy through the journal, degrades to passive observation when interception fails, and writes the evidence under `runs/<id>/network/`.

The observer may poll, stream and monitor health. It never chooses a navigation action, scans the UI or loops over the app: no device input is issued from here, and no exploration limit
(depth, actions, time) is created by a storage limit."""
import base64, json, os, re, shlex, subprocess, threading, time, uuid

import me_network as N
import me_netproxy as P

POLICY_KEYS = {"mode", "capture_host", "proxy", "https", "bodies", "raw", "exclude_hosts", "preauthorized", "fallback", "cache_file", "poll_seconds", "passive_interval", "drop_hosts", "allowed_upstream", "request_id_header", "start_order", "lease_seconds", "full_capture", "preflight", "attribution_headers"}
MODES = ("off", "passive", "proxy")
HTTPS_MODES = ("auto", "intercept", "passthrough")
PROTOCOL_STATUS = {
    "http1_plain": {"implemented": True, "validated": False},
    "https_decrypted_http1": {"implemented": True, "validated": False},
    "http2": {"implemented": "carried by mitmproxy; recorded as http_version", "validated": False},
    "websocket": {"implemented": "handshake and message counts; samples when bodies are enabled", "validated": False},
    "tls_metadata_and_failures": {"implemented": True, "validated": False},
    "dns": {"implemented": "passive log mentions only", "validated": False},
    "quic_http3": {"implemented": False, "validated": False, "note": "UDP is not carried by the HTTP proxy: traffic is invisible to it; passive sockets may show UDP endpoints"},
    "physical_usb_device": {"implemented": "routing design and checks only", "validated": False, "note": "no physical device available at this stage"},
    "physical_wifi_device": {"implemented": "routing design and checks only", "validated": False, "note": "no physical device available at this stage"},
}


class CaptureError(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


# ---- policy ------------------------------------------------------------------------------------------------------------
def default_policy():
    return {"mode": "off", "capture_host": "execution",
            "proxy": {"listen_host": "127.0.0.1", "port": 8080, "device_endpoint": None, "confdir": None, "mitmdump": None, "max_seconds": 86400, "ssl_verify_upstream_trusted_ca": None, "passthrough_ports": [443], "map_remote": [], "route_upstream": [], "connection_strategy": None, "upstream_cert": None, "device_route": "direct", "reverse": {"device_port": 18080}, "extra_reverse": []},
            "https": {"mode": "auto", "decision": "unknown", "ca_generation_authorized": False, "provisioning": "user"},
            "bodies": {"enabled": False, "max_encoded_bytes": 262144, "max_decoded_bytes": 262144, "aggregate_bytes": 16777216, "websocket_samples": 10},
            "raw": {"retain": False, "dir": None, "max_bytes": 1048576},
            "full_capture": {"enabled": False, "sensitive_authorized": False, "dir": None, "min_free_bytes": 1073741824, "max_total_bytes": 8589934592, "max_body_bytes": None, "decode": True, "max_decoded_bytes": 1073741824, "redacted_text_max_bytes": 8388608},
            "exclude_hosts": [], "drop_hosts": [], "allowed_upstream": None, "request_id_header": None, "start_order": "before_engine", "lease_seconds": None, "preauthorized": {"proxy_change": None, "ca_push": None, "system_ca_reprovision": None}, "preflight": {"internet_probes": [], "require_internet": False}, "attribution_headers": [], "fallback": {"after_tls_failures": 3, "tls_failure_hosts": None}, "cache_file": None, "poll_seconds": 10, "passive_interval": 2}


def _merge(base, over, path=""):
    for k, v in over.items():
        if k not in base:
            raise CaptureError("policy_invalid", f"unknown policy key {path + k!r}")
        if isinstance(base[k], dict) and isinstance(v, dict) and base[k]:
            _merge(base[k], v, path + k + ".")
        else:
            base[k] = v
    return base


def load_policy(path):
    pol = default_policy()
    if path:
        try:
            over = json.load(open(path, encoding="utf-8"))
        except (OSError, ValueError) as e:
            raise CaptureError("policy_invalid", f"cannot read the policy: {e}"[:200])
        if not isinstance(over, dict):
            raise CaptureError("policy_invalid", "the policy must be a JSON object")
        pre = dict(over.get("preauthorized") or {})
        _merge(pol, {k: v for k, v in over.items() if k != "preauthorized"})
        if pre:
            for k, v in pre.items():
                if k not in pol["preauthorized"]:
                    raise CaptureError("policy_invalid", f"unknown policy key 'preauthorized.{k}'")
                pol["preauthorized"][k] = v
    return validate_policy(pol)


def validate_policy(pol):
    prob = []
    if pol["mode"] not in MODES:
        prob.append(f"mode must be one of {MODES}")
    if pol["capture_host"] not in ("execution", "local"):
        prob.append("capture_host must be 'execution' or 'local'")
    if pol["https"]["mode"] not in HTTPS_MODES:
        prob.append(f"https.mode must be one of {HTTPS_MODES}")
    if pol["https"]["decision"] not in ("unknown", "declined", "setup_required", "approved"):
        prob.append("https.decision must be unknown, declined, setup_required or approved")
    b = pol["bodies"]
    for k, hi in (("max_encoded_bytes", 16 << 20), ("max_decoded_bytes", 64 << 20), ("aggregate_bytes", 1 << 30)):
        if not (isinstance(b[k], int) and 1 <= b[k] <= hi):
            prob.append(f"bodies.{k} must be an integer from 1 to {hi}")
    if pol["raw"]["retain"] and not (pol["raw"]["dir"] and os.path.isabs(pol["raw"]["dir"])):
        prob.append("raw retention needs an explicit absolute raw.dir on the capture host")
    fc = pol["full_capture"]
    if fc["enabled"]:
        if fc["sensitive_authorized"] is not True:
            prob.append("full_capture.enabled needs full_capture.sensitive_authorized: true (the protected evidence holds credentials and personal data unredacted; it must be chosen explicitly for this policy)")
        if not (isinstance(fc["dir"], str) and os.path.isabs(fc["dir"]) and SAFE_PATH.match(fc["dir"])):
            prob.append("full_capture.dir must be an absolute path with safe characters on the capture host (a protected location separate from the run's results)")
        for k, lo in (("min_free_bytes", 16 << 20), ("max_total_bytes", 1 << 20), ("max_decoded_bytes", 1 << 20), ("redacted_text_max_bytes", 1 << 10)):
            if not (isinstance(fc[k], int) and fc[k] >= lo):
                prob.append(f"full_capture.{k} must be an integer of at least {lo}")
        if fc["max_body_bytes"] is not None and not (isinstance(fc["max_body_bytes"], int) and fc["max_body_bytes"] >= 1):
            prob.append("full_capture.max_body_bytes must be null (no per-body limit) or a positive integer")
        if not isinstance(fc["decode"], bool):
            prob.append("full_capture.decode must be true or false")
        if pol["raw"]["retain"]:
            prob.append("raw.retain and full_capture are alternatives: full_capture already keeps the unredacted exchange in its protected directory")
    px = pol["proxy"]
    if not (isinstance(px["port"], int) and 1024 <= px["port"] <= 65535):
        prob.append("proxy.port must be 1024 to 65535")
    if px["device_endpoint"] is not None and not P.valid_endpoint(px["device_endpoint"]):
        prob.append("proxy.device_endpoint must be host:port")
    if px["confdir"] is not None and not re.fullmatch(r"[A-Za-z0-9_./~$-]+", px["confdir"]):
        prob.append("proxy.confdir has unsafe characters")
    if px["mitmdump"] is not None and not re.fullmatch(r"[A-Za-z0-9_./~$-]+", px["mitmdump"]):
        prob.append("proxy.mitmdump has unsafe characters")
    if px["connection_strategy"] not in (None, "lazy", "eager"):
        prob.append("proxy.connection_strategy must be null, 'lazy' or 'eager'")
    if px["upstream_cert"] not in (None, True, False):
        prob.append("proxy.upstream_cert must be null, true or false")
    if px["device_route"] not in ("direct", "adb_reverse"):
        prob.append("proxy.device_route must be 'direct' or 'adb_reverse'")
    for rv in [px["reverse"]] + list(px["extra_reverse"]):
        if not (isinstance(rv, dict) and isinstance(rv.get("device_port"), int) and 1024 <= rv["device_port"] <= 65535 and (rv.get("host_port") is None or (isinstance(rv["host_port"], int) and 1024 <= rv["host_port"] <= 65535))):
            prob.append("proxy.reverse and proxy.extra_reverse entries need device_port (and for extra_reverse host_port) from 1024 to 65535")
    if pol["request_id_header"] is not None and not re.fullmatch(r"[A-Za-z0-9-]{3,64}", str(pol["request_id_header"])):
        prob.append("request_id_header must be a header name")
    for ru in px["route_upstream"]:
        if not (isinstance(ru, dict) and set(ru) == {"from_host", "from_port", "to_host", "to_port"} and isinstance(ru["from_port"], int) and isinstance(ru["to_port"], int)
                and re.fullmatch(r"[A-Za-z0-9._-]{1,253}", str(ru["from_host"])) and re.fullmatch(r"[A-Za-z0-9._:-]{1,253}", str(ru["to_host"]))):
            prob.append("proxy.route_upstream entries need from_host, from_port, to_host, to_port")
    for mr in px["map_remote"]:
        if not (isinstance(mr, str) and re.fullmatch(r"[|/@#][A-Za-z0-9_.:^$\\/|@#-]{3,200}", mr) and mr.count(mr[0]) in (2, 3)):
            prob.append("proxy.map_remote entries must look like |^origin/|target/ with two or three separators and safe characters")
    for k in ("ssl_verify_upstream_trusted_ca",):
        if px[k] is not None and not SAFE_PATH.match(str(px[k])):
            prob.append(f"proxy.{k} has unsafe characters")
    for k in ("listen_host",):
        if not re.fullmatch(r"[A-Za-z0-9._:-]+", px[k]):
            prob.append(f"proxy.{k} has unsafe characters")
    if pol["lease_seconds"] is not None and not (isinstance(pol["lease_seconds"], int) and 30 <= pol["lease_seconds"] <= 600):
        prob.append("lease_seconds must be null or an integer from 30 to 600 (the device-lock lease; a longer lease tolerates a longer host-link stall or clock adjustment)")
    if pol["start_order"] not in ("before_engine", "after_engine"):
        prob.append("start_order must be 'before_engine' or 'after_engine'")
    fh = pol["fallback"].get("tls_failure_hosts")
    if fh is not None and not (isinstance(fh, list) and all(isinstance(x, str) for x in fh)):
        prob.append("fallback.tls_failure_hosts must be null or a list of host patterns")
    if pol["https"]["provisioning"] not in ("user", "system"):
        prob.append("https.provisioning must be 'user' or 'system'")
    pf = pol["preflight"]
    if not (isinstance(pf.get("internet_probes"), list) and all(isinstance(x, dict) and re.fullmatch(r"https?://[A-Za-z0-9._-]{1,253}(:\d{1,5})?(/[A-Za-z0-9._~/%-]{0,200})?", str(x.get("url", ""))) for x in pf["internet_probes"])):
        prob.append("preflight.internet_probes must be a list of {url, expect_status} with plain http(s) URLs")
    if not (isinstance(pol["attribution_headers"], list) and all(isinstance(x, str) and re.fullmatch(r"[A-Za-z0-9-]{3,64}", x) for x in pol["attribution_headers"])):
        prob.append("attribution_headers must be a list of header names")
    sr = pol["preauthorized"].get("system_ca_reprovision")
    if sr is not None and not (isinstance(sr, dict) and set(sr) == {"serial", "ca_sha256"} and all(isinstance(v, str) and v for v in sr.values())):
        prob.append("preauthorized.system_ca_reprovision must be {serial, ca_sha256} (the exact device and CA fingerprint)")
    if pol["allowed_upstream"] is not None and not isinstance(pol["allowed_upstream"], list):
        prob.append("allowed_upstream must be a list of host patterns or null")
    for rx in list(pol["exclude_hosts"]) + list(pol["drop_hosts"]) + list(pol["allowed_upstream"] or []):
        try:
            re.compile(rx)
        except re.error:
            prob.append(f"exclude_hosts: {rx!r} is not a valid regular expression")
    if not (isinstance(pol["passive_interval"], int) and 1 <= pol["passive_interval"] <= 30):
        prob.append("passive_interval must be 1 to 30 seconds")
    if not (isinstance(pol["poll_seconds"], (int, float)) and 0.2 <= pol["poll_seconds"] <= 300):
        prob.append("poll_seconds must be 0.2 to 300")
    if pol["mode"] == "proxy" and (not px["confdir"] or not px["device_endpoint"]):
        prob.append("proxy mode needs proxy.confdir (the capture host's mitmproxy directory) and proxy.device_endpoint (how the device reaches the proxy)")
    if prob:
        raise CaptureError("policy_invalid", "; ".join(prob))
    return pol


def plan_capture(pol, caps, ca_state, trust, serial, notified=(), system_ca=None):
    """Pure decision: which capture mode can run now, which HTTPS mode, and which notices (setup_required) apply. Every unmet prerequisite applies the fallback immediately; nothing waits for input."""
    out = {"requested": pol["mode"], "active_mode": pol["mode"], "https_mode": "none", "setup_required": [], "reasons": []}
    if pol["mode"] != "proxy":
        out["active_mode"] = "passive_only" if pol["mode"] == "passive" else "off"
        return out
    px, https = pol["proxy"], pol["https"]

    def need(i, msg, proposed=None):
        out["setup_required"].append({"id": i, "message": msg, "proposed_changes": proposed or [], "already_notified": i in notified})
        out["active_mode"] = "passive_only"
        out["reasons"].append(msg)
    if not caps or caps.get("mitmdump", {}).get("state") != "available":
        need("capture_tool_unavailable", "mitmdump is not available on the capture host: proxy capture cannot start; passive observation continues")
        return out
    if not caps["ca"]["public_cert_present"] or not caps["ca"]["private_key_present"]:
        if not https.get("ca_generation_authorized"):
            need("ca_missing", "no mitmproxy CA exists in the configured directory and generating one needs your approval; passive observation continues", ["generate the mitmproxy CA in " + px["confdir"]])
            return out
    if not caps["listen_port"]["free"]:
        lp = caps["listen_port"]
        who = ("an ME capture session (pid %s)" % lp.get("owner_pid")) if lp.get("owner_is_me") else ("a process that ME did not start (pid %s: %s)" % (lp.get("owner_pid"), (lp.get("owner_cmd") or "unknown")[:120]))
        need("proxy_port_busy", f"port {px['port']} is in use on the capture host by {who}. ME does not stop or adopt it. Either stop it yourself, or set proxy.port (and proxy.reverse.device_port) in the policy to a free port; the device proxy is restored to its previous value afterwards", [f"handover: stop pid {lp.get('owner_pid')} yourself, or choose another proxy.port in the policy"])
        return out
    pc = pol["preauthorized"].get("proxy_change")
    if not pc or pc.get("serial") != serial or pc.get("endpoint") != px["device_endpoint"]:
        need("proxy_change_not_authorized", "changing the device's system proxy needs authorization for this device and endpoint", [f"on {serial}: settings put global http_proxy {px['device_endpoint']} (restored afterwards)"])
        return out
    if https.get("provisioning") == "system":
        can_intercept = (system_ca or {}).get("state") == "applied_verified" and trust.get("system_ca_trust") in ("trusted", "domain_specific")
        ca_state = {"state": "installed_verified" if can_intercept else (system_ca or {}).get("state", "unknown")}
        trust = dict(trust, user_ca_trust=trust.get("system_ca_trust"))
    else:
        can_intercept = ca_state.get("state") == "installed_verified" and trust.get("user_ca_trust") in ("trusted", "domain_specific")
    forced = https["mode"]
    if forced == "intercept" or (forced == "auto" and can_intercept):
        out["https_mode"] = "intercept"
        if forced == "intercept" and not can_intercept:
            out["reasons"].append("HTTPS interception was forced by the policy (explicitly authorized) while CA installation and target trust are UNKNOWN or unverified (for example no root shell to inspect the protected store). The attempt proceeds; effective trust is judged only from decrypted exchanges of the target app, and TLS failures may break the app's HTTPS connectivity")
    else:
        out["https_mode"] = "passthrough"
        if https["decision"] != "declined" and forced == "auto":
            need("https_inspection_unavailable", "HTTPS inspection is not available: " + ("the CA is not verified as installed" if ca_state.get("state") != "installed_verified" else "the target does not trust the provisioned CA type"))
            out["active_mode"] = "proxy"                                                   # HTTP and metadata still go through the proxy
    return out


# ---- hosts ---------------------------------------------------------------------------------------------------------------
class LocalHost:
    """The capture host is this machine (also used by the offline tests). Same interface as the runner scope: exec, start_daemon, log."""

    def __init__(self, root, run_id):
        self.root, self.run_id, self.events, self._procs = root, run_id, [], []
        os.makedirs(root, exist_ok=True)

    def log(self, kind, **kw):
        self.events.append(dict(t=round(time.time(), 3), kind=kind, **kw))

    def exec(self, command, timeout_s):
        try:
            r = subprocess.run(["bash", "-c", command], capture_output=True, text=True, timeout=timeout_s, env=dict(os.environ, HOME=self.root, ME_RUN_ID=self.run_id))
            return {"status": "ok", "stdout": r.stdout, "stderr": r.stderr, "exit_code": r.returncode}
        except subprocess.TimeoutExpired:
            return {"status": "timeout", "stdout": "", "stderr": "", "exit_code": 124}

    def start_daemon(self, name, command, wait_s=20, max_s=86400, lease_bound=True):
        log = os.path.join(self.root, f".me-runs/{self.run_id}")
        os.makedirs(log, exist_ok=True)
        p = subprocess.Popen(["bash", "-c", command], stdout=open(os.path.join(log, name + ".log"), "w"), stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, start_new_session=True,
                             env=dict(os.environ, HOME=self.root, ME_RUN_ID=self.run_id))
        self._procs.append(p)
        return p.pid

    def close(self):
        for p in self._procs:
            if p.poll() is None:
                p.terminate()
            try:
                p.wait(timeout=5)
            except Exception:                                                           # noqa: BLE001
                pass


class NonReapingHost:
    """The capture observer's view of the execution host. `RunScope.exec` reaps EVERY process of the run (Appium, the collector, the passive observer) when one command ends in a timeout or an ssh
    disconnect; a flaky link must not turn one lost poll into the loss of the whole run. This wrapper runs the observer's commands through a plain ssh call that never reaps: a failure is reported as a
    status (`timeout`, `ssh_disconnect`) and the caller decides. Daemon start and the audit log are delegated to the scope."""

    def __init__(self, scope, runner=None):
        import me_runner
        self.scope, self._runner = scope, runner or me_runner
        self.run_id = scope.run_id

    def log(self, kind, **kw):
        self.scope.log(kind, **kw)

    def start_daemon(self, *a, **k):
        return self.scope.start_daemon(*a, **k)

    def exec(self, command, timeout_s):
        try:
            rc, out, err = self._runner._quick(self.scope.host, command, [], timeout=timeout_s + 5)
        except subprocess.TimeoutExpired:
            return {"status": "timeout", "stdout": "", "stderr": "", "exit_code": None}
        except Exception as e:                                                          # noqa: BLE001
            return {"status": "spawn_error", "stdout": "", "stderr": f"{type(e).__name__}: {e}"[:200], "exit_code": None}
        if rc == 255:
            return {"status": "ssh_disconnect", "stdout": out, "stderr": err, "exit_code": None}
        return {"status": "ok" if rc == 0 else "nonzero_exit", "stdout": out, "stderr": err, "exit_code": rc}


def _q(s):
    return shlex.quote(str(s))


SAFE_PATH = re.compile(r"^[A-Za-z0-9_./~$-]+$")


def _path(s):
    """A policy path (validated to the safe set) left unquoted so the capture host's shell expands $HOME and ~."""
    if not SAFE_PATH.match(str(s)):
        raise CaptureError("policy_invalid", f"unsafe path {s!r}")
    return str(s)


def write_host_file(host, path, text, mode="600"):
    """Create a file on the capture host in small base64 pieces (the runner limits command size)."""
    b = base64.b64encode(text.encode("utf-8")).decode()
    r = host.exec(f"mkdir -p {_q(os.path.dirname(path))} && : > {_q(path)} && chmod {mode} {_q(path)}", 30)
    if r["exit_code"] != 0:
        raise CaptureError("host_write_failed", r["stderr"][:150])
    for i in range(0, len(b), 12000):
        r = host.exec(f"printf %s {_q(b[i:i + 12000])} | base64 -d >> {_q(path)}", 30)
        if r["exit_code"] != 0:
            raise CaptureError("host_write_failed", r["stderr"][:150])


def owned_pids(host, marker, value):
    """Process ids whose environment carries exactly marker=value (the only way ME finds a process to stop)."""
    script = ("for p in /proc/[0-9]*; do [ -r $p/environ ] && tr '\\0' '\\n' < $p/environ 2>/dev/null | grep -qx " + _q(f"{marker}={value}") + " && echo ${p#/proc/}; done; true")
    r = host.exec(script, 30)
    return [int(x) for x in r["stdout"].split() if x.isdigit()]


def stop_owned(host, marker, value, sleep=time.sleep, grace=8):
    """TERM then KILL, only for processes found by owned_pids. -> {'found': [...], 'survivors': [...]}"""
    pids = owned_pids(host, marker, value)
    if pids:
        host.exec("kill -TERM " + " ".join(map(str, pids)) + " 2>/dev/null; true", 15)
        for _ in range(grace):
            sleep(1)
            if not owned_pids(host, marker, value):
                break
        left = owned_pids(host, marker, value)
        if left:
            host.exec("kill -KILL " + " ".join(map(str, left)) + " 2>/dev/null; true", 15)
            sleep(1)
    return {"found": pids, "survivors": owned_pids(host, marker, value)}


def measure_host_clock(host, clock=time.time):
    """Capture-host clock minus this machine's clock, with the round-trip half-width as uncertainty."""
    t0 = clock()
    r = host.exec("date +%s.%N", 30)
    t1 = clock()
    try:
        ht = float(r["stdout"].strip().splitlines()[-1])
    except (ValueError, IndexError):
        return None
    return {"offset_s": round(ht - (t0 + t1) / 2, 3), "uncertainty_s": round(max(0.05, (t1 - t0) / 2), 3), "measured_at": round(t1, 3)}


# ---- engines -------------------------------------------------------------------------------------------------------------
class CaptureEngine:
    """The interface every capture source implements (mitmproxy today, others later)."""
    name = "engine"

    def check_capabilities(self): raise NotImplementedError
    def initialize(self): raise NotImplementedError
    def start_capture(self): raise NotImplementedError
    def check_capture_health(self): raise NotImplementedError
    def collect_events(self): raise NotImplementedError
    def stop_capture(self): raise NotImplementedError
    def export_evidence(self, dest): raise NotImplementedError
    def cleanup(self): raise NotImplementedError


CAPS_SCRIPT = r'''
MD=@MD@
if [ -n "$MD" ]; then [ -x "$MD" ] || MD=""; else for c in "$(command -v mitmdump 2>/dev/null)" "$HOME/me-engines/mitmproxy/bin/mitmdump"; do [ -n "$c" ] && [ -x "$c" ] && { MD="$c"; break; }; done; fi
echo "mitmdump=$MD"
[ -n "$MD" ] && echo "version=$("$MD" --version 2>&1 | head -2 | tr '\n' ' ')"
if ss -ltn 2>/dev/null | grep -q ":@PORT@ "; then
  echo port_busy=1; PID=$(ss -ltnp 2>/dev/null | grep ":@PORT@ " | head -1 | sed -n 's/.*pid=\([0-9]*\).*/\1/p'); echo "port_owner_pid=$PID"
  if [ -n "$PID" ]; then echo "port_owner_cmd=$(tr '\0' ' ' </proc/$PID/cmdline 2>/dev/null | cut -c1-200)"; tr '\0' '\n' </proc/$PID/environ 2>/dev/null | grep -q '^ME_CAPTURE_SESSION=' && echo port_owner_me=1 || echo port_owner_me=0; fi
else echo port_busy=0; fi
CD=@CONFDIR@
[ -f "$CD/mitmproxy-ca-cert.pem" ] && echo cert=1 || echo cert=0
[ -f "$CD/mitmproxy-ca.pem" ] && echo key=1 || echo key=0
if [ -f "$CD/mitmproxy-ca-cert.pem" ]; then
  echo "subject=$(openssl x509 -in "$CD/mitmproxy-ca-cert.pem" -noout -subject 2>/dev/null | sed 's/^subject=//')"
  echo "fingerprint=$(openssl x509 -in "$CD/mitmproxy-ca-cert.pem" -noout -fingerprint -sha256 2>/dev/null)"
  echo "not_after=$(openssl x509 -in "$CD/mitmproxy-ca-cert.pem" -noout -enddate 2>/dev/null | sed 's/^notAfter=//')"
  echo "hash=$(openssl x509 -in "$CD/mitmproxy-ca-cert.pem" -noout -subject_hash_old 2>/dev/null)"
fi
'''


def session_dir_expr(run_id, sid):
    return f"$HOME/.me-runs/{run_id}/netcap/{sid}"


class MitmproxyEngine(CaptureEngine):
    name = "mitmproxy"

    def __init__(self, host, policy, run_id, session_id=None, addon_src=None, redact_src=None, sleep=time.sleep):
        self.host, self.pol, self.run_id = host, policy, run_id
        self.sid = session_id or ("s" + uuid.uuid4().hex[:10])
        self.dir = session_dir_expr(run_id, self.sid)
        here = os.path.dirname(os.path.abspath(__file__))
        self.addon_src = addon_src or os.path.join(here, "me_mitm_addon.py")
        self.redact_src = redact_src or os.path.join(here, "me_redact.py")
        self.sleep, self.offsets, self.pid, self.mitmdump, self.started = sleep, {"flows.jsonl": 0, "connections.jsonl": 0, "websocket.jsonl": 0}, None, None, False

    def _hostdir(self):
        r = self.host.exec(f"echo {self.dir}", 15)
        return r["stdout"].strip()

    def check_capabilities(self):
        px = self.pol["proxy"]
        r = self.host.exec(CAPS_SCRIPT.replace("@MD@", _path(px["mitmdump"]) if px["mitmdump"] else "''").replace("@PORT@", str(int(px["port"]))).replace("@CONFDIR@", _path(px["confdir"] or "/nonexistent")), 60)
        kv = dict(re.findall(r"^([a-z_]+)=(.*)$", r["stdout"], re.M))
        ca = P.parse_ca_info(r["stdout"])
        ca["origin"] = (px["confdir"] or "") + "/mitmproxy-ca-cert.pem"
        self.mitmdump = kv.get("mitmdump") or None
        return {"mitmdump": {"state": "available" if self.mitmdump else "unavailable", "path": self.mitmdump, "version": kv.get("version")}, "listen_port": {"port": px["port"], "free": kv.get("port_busy") == "0", "owner_pid": kv.get("port_owner_pid") or None, "owner_cmd": kv.get("port_owner_cmd") or None, "owner_is_me": kv.get("port_owner_me") == "1"},
                "ca": ca, "checked_by": "read-only commands on the capture host; no CA was generated and nothing was installed"}

    def initialize(self):
        if not self.mitmdump:
            raise CaptureError("capture_tool_unavailable", "mitmdump was not found on the capture host")
        raw = self.pol["raw"]
        b = self.pol["bodies"]
        cfg = {"out_dir": self._hostdir() + "/out", "run_id": self.run_id, "session_id": self.sid, "bodies": bool(b["enabled"]), "max_encoded_bytes": b["max_encoded_bytes"], "max_decoded_bytes": b["max_decoded_bytes"],
               "aggregate_bytes": b["aggregate_bytes"], "websocket_samples": b["websocket_samples"], "exclude_hosts": self.pol["exclude_hosts"], "drop_hosts": self.pol["drop_hosts"], "allowed_upstream": self.pol["allowed_upstream"], "route_upstream": self.pol["proxy"]["route_upstream"], "retain_raw": bool(raw["retain"]), "raw_dir": raw["dir"], "raw_max_bytes": raw["max_bytes"], "full": None}
        fc = self.pol["full_capture"]
        if fc["enabled"]:
            self._full_precheck(fc)
            cfg["full"] = {k: fc[k] for k in ("dir", "min_free_bytes", "max_total_bytes", "max_body_bytes", "decode", "max_decoded_bytes", "redacted_text_max_bytes")}
            cfg["bodies"] = bool(b["enabled"])
            cfg["max_decoded_bytes"] = fc["redacted_text_max_bytes"]                       # bounds the redacted copy's in-memory decoding only; the protected copy has its own limit
        d = self._hostdir()
        r = self.host.exec(f"mkdir -p {_q(d)} && chmod 700 {_q(d)} && mkdir -p -m 700 {_q(d)}/out", 15)
        if r["exit_code"] != 0:
            raise CaptureError("host_write_failed", r["stderr"][:150])
        write_host_file(self.host, d + "/me_mitm_addon.py", open(self.addon_src, encoding="utf-8").read(), "600")
        write_host_file(self.host, d + "/me_redact.py", open(self.redact_src, encoding="utf-8").read(), "600")
        write_host_file(self.host, d + "/capture-config.json", json.dumps(cfg), "600")
        return {"session_dir": d, "session_id": self.sid}

    def _full_precheck(self, fc):
        """Refuse to start full capture when the capture host cannot hold it safely: creates the protected directory owner-only and compares its free space with the floor."""
        r = self.host.exec(f"umask 077 && mkdir -p {_q(fc['dir'])} && chmod 700 {_q(fc['dir'])} && df -Pk {_q(fc['dir'])} | tail -1 | awk '{{print $4}}'", 20)
        try:
            free = int(r["stdout"].strip().splitlines()[-1]) * 1024
        except (ValueError, IndexError):
            raise CaptureError("full_capture_storage_unknown", "the free space of the protected evidence directory could not be read: " + (r["stderr"] or "")[:100])
        self.full_free_at_start = free
        if free < fc["min_free_bytes"] + (64 << 20):
            raise CaptureError("full_capture_storage_insufficient", f"the protected evidence directory has {free} bytes free, below the policy floor of {fc['min_free_bytes']} plus a 64 MiB working margin; full capture was not started")

    def command(self, https_mode):
        px, d = self.pol["proxy"], self._hostdir()
        parts = [_path(self.mitmdump), "--listen-host", _q(px["listen_host"]), "--listen-port", str(int(px["port"])), "--set", "confdir=" + _path(px["confdir"]), "-s", _q(d + "/me_mitm_addon.py"),
                 "--set", "termlog_verbosity=warn", "--set", "flow_detail=0"]
        if px.get("connection_strategy"):
            parts += ["--set", "connection_strategy=" + px["connection_strategy"]]
        if px.get("upstream_cert") is not None:
            parts += ["--set", "upstream_cert=" + ("true" if px["upstream_cert"] else "false")]
        for mr in px.get("map_remote") or []:                                  # routing aid for a controlled endpoint: the client's destination is still what is recorded
            parts += ["--map-remote", _q(mr)]
        if px.get("ssl_verify_upstream_trusted_ca"):
            parts += ["--set", "ssl_verify_upstream_trusted_ca=" + _path(px["ssl_verify_upstream_trusted_ca"])]
        if https_mode == "passthrough":
            ports = "|".join(str(int(x)) for x in px["passthrough_ports"])
            parts += ["--ignore-hosts", _q(f".*:({ports})$")]
        return f"ME_CAPTURE_CONFIG={_q(d + '/capture-config.json')} ME_CAPTURE_SESSION={_q(self.sid)} exec " + " ".join(parts)

    def start_capture(self, https_mode="passthrough", wait_s=25):
        d = self._hostdir()
        self.pid = self.host.start_daemon("netcap-" + self.sid, self.command(https_mode), wait_s=20, max_s=int(self.pol["proxy"]["max_seconds"]), lease_bound=True)
        for _ in range(wait_s):
            r = self.host.exec(f"test -f {_q(d)}/out/ready.json && echo ready || echo waiting", 15)
            if "ready" in r["stdout"]:
                self.started = True
                return {"pid": self.pid, "ready": True, "https_mode": https_mode, "owned_pids": owned_pids(self.host, "ME_CAPTURE_SESSION", self.sid)}
            if not owned_pids(self.host, "ME_CAPTURE_SESSION", self.sid):
                break
            self.sleep(1)
        log = self.host.exec(f"tail -c 600 $HOME/.me-runs/{self.run_id}/netcap-{self.sid}.log 2>/dev/null", 15)["stdout"]
        raise CaptureError("proxy_start_failed", "mitmdump did not become ready: " + log.strip()[-300:])

    def check_capture_health(self):
        d = self._hostdir()
        pids = owned_pids(self.host, "ME_CAPTURE_SESSION", self.sid)
        r = self.host.exec(f"cat {_q(d)}/out/heartbeat.json 2>/dev/null; true", 15)
        hb = None
        try:
            hb = json.loads(r["stdout"])
        except ValueError:
            pass
        age = None if not hb else round(self.host_now() - hb["t"], 1)
        return {"alive": bool(pids), "owned_pids": pids, "heartbeat_age_s": age, "flows": (hb or {}).get("flows"), "healthy": bool(pids) and (age is None or age < 30)}

    def host_now(self):
        r = self.host.exec("date +%s.%N", 15)
        try:
            return float(r["stdout"].strip())
        except ValueError:
            return time.time()

    def collect_events(self):
        d, out = self._hostdir(), {}
        for name in ("flows.jsonl", "connections.jsonl", "websocket.jsonl"):
            r = self.host.exec(f"tail -c +{self.offsets[name] + 1} {_q(d)}/out/{name} 2>/dev/null | head -c 4000000; true", 60)
            txt = r["stdout"]
            nl = txt.rfind("\n")
            if nl < 0:
                out[name] = []
                continue
            body = txt[:nl + 1]
            self.offsets[name] += len(body.encode("utf-8"))
            rows = []
            for line in body.splitlines():
                try:
                    rows.append(json.loads(line))
                except ValueError:
                    rows.append({"unreadable_line": True})
            out[name] = rows
        return {"flows": out["flows.jsonl"], "connections": out["connections.jsonl"], "websocket": out["websocket.jsonl"]}

    def stop_capture(self):
        res = stop_owned(self.host, "ME_CAPTURE_SESSION", self.sid, self.sleep)
        self.started = False
        return res

    def export_evidence(self, dest):
        """Copy the redacted outputs (never the raw directory) into the run's network directory."""
        d, got = self._hostdir(), {}
        os.makedirs(dest, exist_ok=True)
        for name in ("flows.jsonl", "connections.jsonl", "websocket.jsonl", "errors.jsonl", "capture-summary.json"):
            r = self.host.exec(f"head -c 30000000 {_q(d)}/out/{name} 2>/dev/null; true", 120)
            if r["stdout"]:
                open(os.path.join(dest, "addon-" + name if name == "capture-summary.json" else name), "w", encoding="utf-8").write(r["stdout"])
                got[name] = len(r["stdout"])
        return got

    def cleanup(self):
        """Remove the session directory (addon, config, output) from the capture host. A retained raw directory named by the policy is left alone on purpose."""
        d = self._hostdir()
        if d and "/.me-runs/" in d and "/netcap/" in d:
            self.host.exec(f"rm -rf {_q(d)}", 30)
        return {"removed": d}


PASSIVE_SCRIPT = r'''
D=@DIR@; OUT="$D/passive.out"; PKG=@PKG@; ADB=@ADB@; SER=@SER@; INT=@INT@
dev(){ "$ADB" -s "$SER" shell "$1" </dev/null 2>&1 | tr -d '\r'; }
UIDN=$(dev "dumpsys package $PKG" | grep -m1 -oE '(userId|appId)=[0-9]+' | head -1 | cut -d= -f2)
PIDS0=$(dev "pidof $PKG")
echo "@@watch uid=$UIDN duration=0 interval=$INT host_start=$(date +%s.%N)" > "$OUT"
N=0
while [ ! -f "$D/passive.stop" ]; do
  N=$((N+1)); B=$(date +%s.%N)
  X=$("$ADB" -s "$SER" shell 'echo device_epoch=$(date +%s); for f in tcp tcp6 udp udp6; do echo "@@$f"; head -c 200000 /proc/net/$f 2>&1; done; echo "@@qtaguid"; head -c 200000 /proc/net/xt_qtaguid/stats 2>&1' </dev/null 2>&1 | tr -d '\r')
  A=$(date +%s.%N)
  { echo "@@sample n=$N host_before=$B host_after=$A"; echo "$X"; echo "@@end_sample"; } >> "$OUT"
  sleep "$INT"
done
PIDS1=$(dev "pidof $PKG")
{ echo "@@pids"; echo "$PIDS0 $PIDS1"; echo "@@logcat"; for P in $(echo "$PIDS0 $PIDS1" | tr ' ' '\n' | sort -u); do dev "logcat -d --pid=$P -v threadtime -v epoch -t 4000"; done; echo "@@end"; } >> "$OUT"
'''


class PassiveEngine(CaptureEngine):
    """The passive sources (sockets, counters, app log) observed by a managed host loop. It reads; it never taps, types or scrolls."""
    name = "passive"

    def __init__(self, host, run_id, adb, serial, package, interval=2, session_id=None, sleep=time.sleep):
        self.host, self.run_id, self.adb, self.serial, self.package, self.interval = host, run_id, adb, serial, package, int(interval)
        self.sid = session_id or ("p" + uuid.uuid4().hex[:10])
        self.dir = session_dir_expr(run_id, self.sid)
        self.sleep, self.started = sleep, False

    def check_capabilities(self):
        return {"passive": {"state": "available", "note": "read-only: kernel socket tables, per-uid counters where present, app-process log"}}

    def initialize(self):
        d = self.host.exec(f"echo {self.dir}", 15)["stdout"].strip()
        self.hdir = d
        script = PASSIVE_SCRIPT.replace("@DIR@", _q(d)).replace("@PKG@", _q(self.package)).replace("@ADB@", _q(self.adb)).replace("@SER@", _q(self.serial)).replace("@INT@", str(self.interval))
        write_host_file(self.host, d + "/passive.sh", script, "700")
        return {"session_dir": d}

    def start_capture(self):
        pid = self.host.start_daemon("netpassive-" + self.sid, f"ME_CAPTURE_SESSION={_q(self.sid)} exec bash {_q(self.hdir)}/passive.sh", wait_s=20, max_s=86400, lease_bound=True)
        self.started = True
        return {"pid": pid}

    def check_capture_health(self):
        pids = owned_pids(self.host, "ME_CAPTURE_SESSION", self.sid)
        r = self.host.exec(f"stat -c %s {_q(self.hdir)}/passive.out 2>/dev/null || echo 0", 15)
        return {"alive": bool(pids), "owned_pids": pids, "output_bytes": int(r["stdout"].strip() or 0), "healthy": bool(pids)}

    def collect_events(self):
        return {}                                           # read once at stop: the observation is a single file

    def stop_capture(self, wait_s=40):
        d = self.hdir
        self.host.exec(f"touch {_q(d)}/passive.stop", 15)
        for _ in range(wait_s):
            if not owned_pids(self.host, "ME_CAPTURE_SESSION", self.sid):
                break
            self.sleep(1)
        res = stop_owned(self.host, "ME_CAPTURE_SESSION", self.sid, self.sleep, grace=5)
        self.started = False
        return res

    def read_output(self):
        r = self.host.exec(f"head -c 40000000 {_q(self.hdir)}/passive.out 2>/dev/null; true", 180)
        return r["stdout"]

    def export_evidence(self, dest):
        return {}

    def cleanup(self):
        if getattr(self, "hdir", None) and "/.me-runs/" in self.hdir and "/netcap/" in self.hdir:
            self.host.exec(f"rm -rf {_q(self.hdir)}", 30)
        return {"removed": getattr(self, "hdir", None)}


# ---- provisioning cache --------------------------------------------------------------------------------------------------
class ProvisioningCache:
    """Remembered HTTPS decision per device identity, user, CA fingerprint and proxy endpoint. A hint only: it silences repeated notices, never skips a check or grants authorization."""

    def __init__(self, path):
        self.path = path

    def get(self, key):
        try:
            return json.load(open(self.path)).get(key)
        except (OSError, ValueError, TypeError):
            return None

    def put(self, key, value):
        try:
            d = json.load(open(self.path))
        except (OSError, ValueError):
            d = {}
        d[key] = dict(value, remembered_at=time.strftime("%Y-%m-%dT%H:%M:%S%z"), note="a cache, not proof of current readiness or authorization")
        os.makedirs(os.path.dirname(os.path.abspath(self.path)), exist_ok=True)
        json.dump(d, open(self.path, "w"), indent=1)


# ---- the manager ----------------------------------------------------------------------------------------------------------
class CaptureManager:
    """One capture session for one run: applies the approved policy, observes, degrades safely, restores only ME's own change, exports evidence. `begin` and `end` are idempotent and
    `end` runs on every exit path. It never issues a device input."""

    def __init__(self, host, run, policy, serial, package, adb, trust_probe=None, clock=time.time, sleep=time.sleep, cache=None, poll=True):
        self.host, self.run, self.pol, self.serial, self.package, self.adb = host, run, policy, serial, package, adb
        self.trust_probe, self.clock, self.sleep, self.cache, self.poll_enabled = trust_probe, clock, sleep, cache, poll
        self.dev = P.DeviceShell(host, adb, serial)
        self.dir = run.p("network")
        self.mitm = self.passive = self.journal = None
        self.flows, self.conns, self.ws, self.errors, self.notified, self.intervals = [], [], [], [], set(), []
        self.state = {"requested_mode": policy["mode"], "active_mode": "off", "https_mode": "none", "passive_fallback": None, "degraded": None}
        self.plan = self.caps = self.ca_state = self.trust = None
        self.clocks = {}
        self._begun = self._ended = False
        self._lock = threading.RLock()
        self._stop = threading.Event()
        self._thread = None
        self.result_ = None

    # -- helpers
    def _err(self, where, e):
        self.errors.append({"t": round(self.clock(), 3), "where": where, "error": f"{type(e).__name__}: {e}"[:300]})

    def _write(self, rel, obj):
        os.makedirs(self.dir, exist_ok=True)
        with open(os.path.join(self.dir, rel), "w", encoding="utf-8") as fh:
            json.dump(obj, fh, indent=1)

    def device_facts(self):
        f = {"serial": self.serial}
        for k, p in (("android_release", "ro.build.version.release"), ("sdk", "ro.build.version.sdk"), ("model", "ro.product.model")):
            f[k] = self.dev.sh(f"getprop {p}")[1] or None
        f["kind"] = "emulator" if self.serial.startswith("emulator-") else "physical_or_other"
        f["android_user"] = (self.dev.sh("am get-current-user")[1] or "0").strip().split()[0]
        return f

    def _pending_elsewhere(self):
        import glob
        base = os.path.dirname(self.run.path)
        paths = [p for pat in ("proxy-recovery-journal.json", "reverse-journal.json") for p in glob.glob(os.path.join(base, "*", "network", pat)) if os.path.dirname(os.path.dirname(p)) != self.run.path]
        return [x for x in P.pending_journals(paths) if x["serial"] == self.serial]

    def _preflight(self):
        drop = [re.compile(x) for x in self.pol["drop_hosts"]]
        try:
            return {"internet": P.host_internet_check(self.host, self.pol["preflight"]["internet_probes"], skip=lambda h: any(r.search(h) for r in drop))}
        except Exception as e:                                                          # noqa: BLE001
            self._err("preflight", e)
            return {"internet": {"checked": False, "all_ok": False, "probes": [], "error": str(e)[:120]}}

    def _recover_abandoned(self, pend):
        """Finish an earlier ME run's pending restoration through its own journals (conflict-aware); whatever remains pending still blocks a new proxy change and is reported."""
        pj = [x["journal"] for x in pend if os.path.basename(x["journal"]) == "proxy-recovery-journal.json"]
        rj = [x["journal"] for x in pend if os.path.basename(x["journal"]) == "reverse-journal.json"]
        try:
            self.recovery = P.recover_abandoned(self.dev, pj, rj)
        except Exception as e:                                                          # noqa: BLE001
            self._err("recover_abandoned", e)
            self.recovery = [{"action": "failed", "error": str(e)[:120]}]
        self.state["abandoned_recovery"] = self.recovery
        return self._pending_elsewhere()

    def _reprovision(self, status):
        """Automatic REPROVISIONING (not a persistent certificate): when the policy pre-authorized exactly this device and CA fingerprint and the temporary system-CA mount is missing (it is lost at every
        reboot), apply it again with the same reviewed method. Apps started before it keep their old view and must be restarted."""
        sr = self.pol["preauthorized"].get("system_ca_reprovision")
        ca = (self.caps or {}).get("ca") or {}
        if status.get("state") == "applied_verified" or not sr or sr["serial"] != self.serial or sr["ca_sha256"].replace(":", "").lower() != (ca.get("sha256") or "x"):
            return status
        if status.get("state") == "unknown":                                            # no root shell (or unreadable): the operation's prerequisite is missing, so it is not attempted
            self.state["system_ca_reprovision"] = {"skipped": True, "reason": "prerequisite unavailable: " + str(status.get("basis") or "system-CA state unknown"),
                                                   "note": "trust inspection stays unknown; it is not evidence of failure or of success"}
            return status
        pem = self.host.exec(f"cat {_path(self.pol['proxy']['confdir'])}/mitmproxy-ca-cert.pem", 30)["stdout"]
        res = P.system_ca_apply(self.dev, ca, pem, [self.package])
        after = P.system_ca_status(self.dev, ca, [self.package])
        self.state["system_ca_reprovision"] = {"label": "automatic reprovisioning of a TEMPORARY system-trust mount (not a persistent certificate)", "before": status.get("state"), "after": after.get("state"), "failed": res.get("failed"),
                                               "target_restart_needed": "an app already running keeps its old view until it is restarted"}
        return after

    # -- begin
    def begin(self):
        with self._lock:
            if self._begun:
                return self.result_
            self._begun = True
            mode = self.pol["mode"]
            if mode == "off":
                self.result_ = {"status": "off"}
                return self.result_
            os.makedirs(self.dir, exist_ok=True)
            self.clocks["begin"] = measure_host_clock(self.host, self.clock)
            self.clock_series = getattr(self, "clock_series", [])
            if self.clocks["begin"]:
                self.clock_series.append([self.clocks["begin"]["measured_at"], self.clocks["begin"]["offset_s"], self.clocks["begin"]["uncertainty_s"]])
            self.device = self.device_facts()
            self.ca_state, self.trust = {"state": "unknown", "basis": "not checked in this mode"}, {"user_ca_trust": "unknown", "basis": ["not assessed in this mode"]}
            pend = self._pending_elsewhere()
            if mode == "proxy" and pend:
                pend = self._recover_abandoned(pend)
            if mode == "proxy":
                self.preflight = self._preflight()
                self.mitm = MitmproxyEngine(self.host, self.pol, self.run.run_id, sleep=self.sleep)
                try:
                    self.caps = self.mitm.check_capabilities()
                except Exception as e:                                                  # noqa: BLE001
                    self._err("capabilities", e)
                    self.caps = None
                if self.caps:
                    self.ca_state = P.device_ca_state(self.dev, self.caps["ca"])
                    if self.pol["https"]["provisioning"] == "system":
                        try:
                            self.system_ca = P.system_ca_status(self.dev, self.caps["ca"], [self.package])
                            self.system_ca = self._reprovision(self.system_ca)
                        except Exception as e:                                          # noqa: BLE001
                            self._err("system_ca_status", e)
                            self.system_ca = {"state": "unknown", "basis": f"could not be read: {type(e).__name__}"}
                if self.trust_probe:
                    try:
                        self.trust = self.trust_probe()
                    except Exception as e:                                              # noqa: BLE001
                        self._err("trust_probe", e)
                        self.trust = {"user_ca_trust": "unknown", "basis": [f"the target's network security config could not be assessed: {type(e).__name__}"]}
            key = P.device_key(self.serial, self.device["android_user"], (self.caps or {}).get("ca", {}).get("sha256"), self.pol["proxy"]["device_endpoint"])
            cached = self.cache.get(key) if self.cache else None
            self.plan = plan_capture(self.pol, self.caps, self.ca_state, self.trust, self.serial, self.notified, getattr(self, "system_ca", None))
            if pend and self.plan["active_mode"] in ("proxy",):
                self.plan.update(active_mode="passive_only", https_mode="none")
                self.plan["setup_required"].append({"id": "restoration_pending", "message": "an earlier run left the device proxy restoration pending; resolve it with `network restore` before a new proxy change", "pending": pend, "proposed_changes": []})
            inet = (getattr(self, "preflight", None) or {}).get("internet")
            if inet and inet.get("checked") and not inet.get("all_ok"):
                bad = [f"{x['url']}: {x['state']}" for x in inet["probes"] if x["state"] != "ok"]
                note = {"id": "host_internet_unusable", "message": "the capture host's connectivity check found a problem (" + "; ".join(bad) + "): a captive portal or a network that re-signs HTTPS blocks real traffic. ME does not bypass it", "proposed_changes": ["finish the network's sign-in on the capture host, then rerun"]}
                self.plan["setup_required"].append(note)
                if self.pol["preflight"]["require_internet"] and self.plan["active_mode"] == "proxy":
                    self.plan.update(active_mode="passive_only", https_mode="none")
            if cached and cached.get("decision") == "declined":
                for n in self.plan["setup_required"]:
                    if n["id"] == "https_inspection_unavailable":
                        n["already_notified"] = True
            for n in self.plan["setup_required"]:
                self.notified.add(n["id"])
            self.state.update(active_mode=self.plan["active_mode"], https_mode=self.plan["https_mode"])
            self._write_capability(stage="begin")
            if self.plan["active_mode"] == "proxy":
                self._start_proxy()
            self._start_passive()
            self.state["begun_at"] = round(self.clock(), 3)
            if self.state["active_mode"] == "proxy" and self.poll_enabled:
                self._thread = threading.Thread(target=self._poll_loop, daemon=True)
                self._thread.start()
            self._write("capture-state.json", self.snapshot())
            self.result_ = self.snapshot()
            return self.result_

    def _start_proxy(self):
        px = self.pol["proxy"]
        try:
            self.mitm.initialize()
            self.state["proxy_start"] = self.mitm.start_capture(self.plan["https_mode"])
        except Exception as e:                                                          # noqa: BLE001
            self._err("proxy_start", e)
            self.state.update(active_mode="passive_only", https_mode="none", proxy_start={"error": str(e)[:200]})
            self.plan["setup_required"].append({"id": "proxy_start_failed", "message": f"the capture proxy did not start ({e}); passive observation continues and the device proxy was not changed", "proposed_changes": []})
            self._safe_stop_mitm()
            return
        pc = self.pol["preauthorized"]["proxy_change"]
        endpoint = px["device_endpoint"]
        if px["device_route"] == "adb_reverse":
            maps = [(px["reverse"]["device_port"], px["port"])] + [(r["device_port"], r["host_port"] or r["device_port"]) for r in px["extra_reverse"]]
            try:
                self.rjournal = P.apply_reverse(self.dev, self.run.p("network", "reverse-journal.json"), maps, self.run.run_id)
            except Exception as e:                                                      # noqa: BLE001
                self._err("apply_reverse", e)
                self.state.update(active_mode="passive_only", https_mode="none", route={"error": str(e)[:200]})
                self.plan["setup_required"].append({"id": "proxy_route_failed", "message": f"the adb reverse route could not be set up ({e}); passive observation continues and the device proxy was not changed", "proposed_changes": []})
                self._restore_reverse()
                self._safe_stop_mitm()
                return
            used = self.rjournal.d["resolved"][str(px["reverse"]["device_port"])]
            endpoint = f"127.0.0.1:{used}"
            self.state["route"] = {"mode": "adb_reverse", "created": self.rjournal.d["created"], "resolved": self.rjournal.d["resolved"], "status": self.rjournal.d["status"], "device_endpoint": endpoint}
            if endpoint != pc["endpoint"] and not (pc.get("allow_alternate_port") and endpoint.rsplit(":", 1)[0] == pc["endpoint"].rsplit(":", 1)[0]):
                self._err("apply_proxy", ValueError(f"the route needs {endpoint}, which is not the authorized proxy endpoint {pc['endpoint']}"))
                self.state.update(active_mode="passive_only", https_mode="none")
                self.plan["setup_required"].append({"id": "proxy_change_not_authorized", "message": f"the device port moved to {used} (conflict) and {endpoint} is not authorized", "proposed_changes": [f"settings put global http_proxy {endpoint}"]})
                self._restore_reverse()
                self._safe_stop_mitm()
                return
        host, port = endpoint.rsplit(":", 1)
        try:
            self.journal = P.apply_proxy(self.dev, self.run.p("network", "proxy-recovery-journal.json"), endpoint, self.run.run_id, endpoint)
        except Exception as e:                                                          # noqa: BLE001
            self._err("apply_proxy", e)
            self.state.update(active_mode="passive_only", https_mode="none", proxy_apply={"error": str(e)[:200]})
            self._restore_reverse()
            self._safe_stop_mitm()
            return
        self.state["proxy_apply"] = {"status": self.journal.d["status"], "endpoint": endpoint}
        if self.journal.d["status"] not in ("applied", "not_owned"):
            self.state.update(active_mode="passive_only", https_mode="none")
            self._restore_reverse()
            self._safe_stop_mitm()
            return
        self.state["proxy_applied_at"] = round(self.clock(), 3)
        self.state["device_to_proxy"] = P.probe_device_to_proxy(self.dev, host, port)

    def _safe_stop_mitm(self):
        try:
            if self.mitm:
                self.mitm.stop_capture()
        except Exception as e:                                                          # noqa: BLE001
            self._err("stop_mitm", e)

    def _start_passive(self):
        try:
            self.passive = PassiveEngine(self.host, self.run.run_id, self.adb, self.serial, self.package, interval=self.pol["passive_interval"], sleep=self.sleep)
            self.passive.initialize()
            self.state["passive_start"] = self.passive.start_capture()
        except Exception as e:                                                          # noqa: BLE001
            self._err("passive_start", e)
            self.passive = None
            self.state["passive_start"] = {"error": str(e)[:200]}

    # -- polling and degradation
    def _poll_loop(self):
        while not self._stop.wait(float(self.pol["poll_seconds"])):
            try:
                self.poll_once()
            except Exception as e:                                                      # noqa: BLE001
                self._err("poll", e)

    def _sample_clock(self):
        m = measure_host_clock(self.host, self.clock)
        if m:
            self.clock_series.append([m["measured_at"], m["offset_s"], m["uncertainty_s"]])
        return m

    def poll_once(self):
        with self._lock:
            if len(getattr(self, "_polls", [])) % 3 == 0:
                try:
                    self._sample_clock()
                except Exception as e:                                                  # noqa: BLE001
                    self._err("clock", e)
            self._polls = getattr(self, "_polls", []) + [1]
            if self._ended or self.state["active_mode"] != "proxy" or not self.mitm:
                return
            h = self.mitm.check_capture_health()
            self.state["last_health"] = dict(h, at=round(self.clock(), 3))
            ev = self.mitm.collect_events()
            self.flows += ev["flows"]; self.conns += ev["connections"]; self.ws += ev["websocket"]
            if not h["alive"]:
                return self.degrade("proxy_process_ended")
            if self.state["https_mode"] == "intercept":
                pats = self.pol["fallback"].get("tls_failure_hosts")                 # a device-wide proxy also carries other processes: only failures for these hosts count (null: all)
                counts = lambda host: pats is None or any(re.search(x, host or "") for x in pats)
                fails = sum(1 for c in self.conns if c.get("event") == "tls_failed_client" and counts(c.get("sni") or (c.get("server") or [None])[0]))
                ok = sum(1 for f in self.flows if f.get("decryption") == "decrypted" and counts((f.get("request") or {}).get("host")))
                if fails >= int(self.pol["fallback"]["after_tls_failures"]) and fails > ok:
                    return self.degrade("tls_failures_exceeded_threshold")

    def degrade(self, reason):
        """Interception is breaking or broken: stop the proxy, restore the previous proxy state, verify it, continue with passive observation. Passive fallback is claimed only when the restore is verified."""
        with self._lock:
            if self.state["degraded"]:
                return
            t0 = self.clock()
            self.state["degraded"] = {"reason": reason, "at": round(t0, 3)}
            self._safe_stop_mitm()
            restored = self._restore_proxy()
            self.state["active_mode"] = "passive_only"
            self.state["https_mode"] = "none"
            self.intervals.append({"from": self.state.get("proxy_applied_at"), "to": round(self.clock(), 3), "reason": reason, "meaning": "the capture proxy was configured: application connectivity may have been altered (for example failed TLS connections) during this interval"})
            self.state["passive_fallback"] = "active" if restored else "not_assured: the previous proxy state is not verified restored, so the app may still be routed through a broken proxy"
            self._write("capture-state.json", self.snapshot())

    def _restore_reverse(self):
        j = getattr(self, "rjournal", None)
        if not j:
            return True
        try:
            P.restore_reverse(self.dev, j)
        except Exception as e:                                                          # noqa: BLE001
            self._err("restore_reverse", e)
            return False
        self.state["route_restore"] = {"status": j.d["status"]}
        return j.d["status"] in ("restored", "not_owned")

    def _restore_proxy(self):
        if not self.journal:
            return True
        try:
            P.restore_proxy(self.dev, self.journal)
        except Exception as e:                                                          # noqa: BLE001
            self._err("restore_proxy", e)
            return False
        self.state["proxy_restore"] = {"status": self.journal.d["status"], "note": self.journal.d.get("note")}
        try:
            use = P.restored_proxy_usability(self.dev, self.journal)
            if use:
                self.state["proxy_restore"]["restored_value_usability"] = use
        except Exception as e:                                                          # noqa: BLE001
            self._err("restored_proxy_usability", e)
        ok = self.journal.d["status"] in ("restored", "not_owned", "nothing_to_restore")
        self._restore_reverse()                                                         # the setting is put back first; then the route ME created is removed
        return ok and (not getattr(self, "rjournal", None) or self.rjournal.d["status"] in ("restored", "not_owned"))

    # -- end
    def end(self):
        with self._lock:
            if self._ended or not self._begun:
                return self.result_
            self._ended = True
            self._stop.set()
        if self._thread:
            self._thread.join(timeout=15)
        with self._lock:
            if self.pol["mode"] == "off":
                return self.result_
            if self.mitm and self.state["active_mode"] == "proxy":
                try:
                    ev = self.mitm.collect_events()
                    self.flows += ev["flows"]; self.conns += ev["connections"]; self.ws += ev["websocket"]
                except Exception as e:                                                  # noqa: BLE001
                    self._err("final_collect", e)
            self._safe_stop_mitm()
            if self.mitm:
                try:
                    ev = self.mitm.collect_events()
                    self.flows += ev["flows"]; self.conns += ev["connections"]; self.ws += ev["websocket"]
                    self.mitm.export_evidence(self.dir)
                except Exception as e:                                                  # noqa: BLE001
                    self._err("export", e)
            if (self.journal or getattr(self, "rjournal", None)) and not self.state.get("degraded"):
                self._restore_proxy()
            raw = ""
            if self.passive:
                try:
                    self.passive.stop_capture()
                    raw = self.passive.read_output()
                except Exception as e:                                                  # noqa: BLE001
                    self._err("passive_stop", e)
            self.clocks["end"] = measure_host_clock(self.host, self.clock)
            if self.clocks["end"]:
                self.clock_series.append([self.clocks["end"]["measured_at"], self.clocks["end"]["offset_s"], self.clocks["end"]["uncertainty_s"]])
            self._finish(raw)
            for eng in (self.mitm, self.passive):
                try:
                    if eng:
                        eng.cleanup()
                except Exception as e:                                                  # noqa: BLE001
                    self._err("cleanup", e)
            self.result_ = self.snapshot()
            return self.result_

    def offsets(self):
        b, e = self.clocks.get("begin"), self.clocks.get("end")
        ms = [m for m in (b, e) if m]
        if not ms:
            return {}, None
        off = sum(m["offset_s"] for m in ms) / len(ms)
        unc = max(m["uncertainty_s"] for m in ms) + (abs(ms[0]["offset_s"] - ms[-1]["offset_s"]) / 2 if len(ms) > 1 else 0)
        same = self.pol["capture_host"] == "execution"
        series = sorted(self.clock_series)
        out = {"host_clock": round(off, 3), "capture_host_clock": round(off if same else 0.0, 3)}
        if len(series) >= 2 and same:
            out["series"] = series                              # offset measured through the run: interpolated at each event time (the clocks drift)
            unc = max(x[2] for x in series) + 0.5
        return (out, round(unc, 3))

    def _finish(self, passive_raw):
        events, mentions, sources, status, lim, clock, obs = [], [], [], {}, [], None, {}
        if passive_raw:
            prec = N.build_from_watch(passive_raw, "capture", self.package)
            events += prec["events"]; mentions = prec["mentions"]; sources += prec["sources"]; status.update(prec["source_status"]); lim += prec["limitations"][len(N.BASE_LIMITATIONS):]
            clock, obs = prec["clock"], prec["observation"]
        else:
            status["sockets"] = status["logcat"] = "not_collected: the passive observer produced no output"
        if self.pol["mode"] == "proxy":
            pe = N.flows_to_events(self.flows, self.conns, request_id_header=self.pol["request_id_header"], package_headers=self.pol["attribution_headers"])
            events += pe
            sources.append(N.source_entry("proxy", "flows.jsonl", "".join(json.dumps(f, sort_keys=True) for f in self.flows), flows=len(self.flows), connections=len(self.conns)))
            status["proxy"] = "collected" if self.flows or self.conns else ("not_collected: the proxy produced no events" if self.state.get("proxy_start", {}).get("ready") else "not_collected: the proxy did not run (see capture-state.json)")
        offs, unc = self.offsets()
        rec = N.build_record("capture", self.package, sources, events, mentions, clock, obs, status, lim + [x["message"] for x in (self.plan or {}).get("setup_required", [])], time.strftime("%Y-%m-%dT%H:%M:%S%z"), schema=N.SCHEMA2)
        att = N.attribute(rec["events"], same_clock_domain=self.pol["capture_host"] == "execution", package=self.package)
        corr = None
        if not os.path.isfile(os.path.join(self.run.path, "actions", "actions.jsonl")):
            self.state["correlation"] = "not_run: this run has no action records (for example a manual-interaction capture): there is nothing to correlate with, and a timestamp sequence alone is not evidence of which action caused a request"
        else:
            try:
                corr = N.correlate_capture(rec, self.run.path, att, offs, unc or 1.0)
            except N.NetworkError as e:
                self._err("correlate", e)
        inv = N.build_inventory(rec["events"], corr, att)
        rec["attribution"] = att
        problems = N.validate(rec)
        if problems:
            self._err("validate", ValueError("; ".join(problems)[:250]))
        self._write("network.json", rec)
        self._write("api-inventory.json", inv)
        if corr:
            self._write("correlation.json", corr)
        self._write_capability(stage="end", record=rec, attribution=att)
        with open(os.path.join(self.dir, "capture-errors.jsonl"), "a", encoding="utf-8") as fh:
            for e in self.errors:
                fh.write(json.dumps(e) + "\n")
        summ = self._summary(rec, inv, corr, att, offs, unc)
        self._write("capture-summary.json", summ)
        needs_guide = any(n["id"] in ("ca_missing", "https_inspection_unavailable", "proxy_change_not_authorized") for n in (self.plan or {}).get("setup_required", [])) or self.pol["https"]["decision"] in ("setup_required", "approved")
        if needs_guide and self.caps:
            open(os.path.join(self.dir, "https-setup-guide.md"), "w").write(P.setup_guide(self.device, self.caps["ca"], self.pol["proxy"]["device_endpoint"], self.trust, self.caps["ca"].get("origin")))

    def _write_capability(self, stage, record=None, attribution=None):
        ca = (self.caps or {}).get("ca")
        cap = {"schema": "me.https-capability/1", "stage": stage, "device": getattr(self, "device", None), "proxy_ca": ({k: ca.get(k) for k in ("subject", "sha256", "not_after", "state", "public_cert_present", "private_key_present", "origin")} if ca else None),
               "capture_tool": (self.caps or {}).get("mitmdump"), "device_proxy": {"requested_endpoint": self.pol["proxy"]["device_endpoint"], "journal": (self.journal.d["status"] if self.journal else None), "device_to_proxy": self.state.get("device_to_proxy"),
                                "route": self.state.get("route"), "route_journal": (self.rjournal.d["status"] if getattr(self, "rjournal", None) else None)},
               "device_ca": self.ca_state, "device_system_ca": getattr(self, "system_ca", None), "root": getattr(getattr(self, "dev", None), "_me_root_status", None), "provisioning_method": self.pol["https"]["provisioning"],
               "trust_evidence_kept_apart": ["certificate file and mount evidence (device_ca / device_system_ca)", "effective trust observed from an app process (a decrypted exchange from that app)", "controlled HTTPS capture success (fixture)", "target application capture success (target_app_https)"],
               "controlled_https_test": {"state": "not_run", "note": "a fixture or browser success shows the device and that client trust the CA; it never marks the target app as trusting it"},
               "target_trust_assessment": self.trust, "plan": self.plan, "provisioning": {"decision": self.pol["https"]["decision"], "note": "remembered information is a cache; it is re-checked on every run"}}
        if record is not None:
            https = [e for e in record["events"] if e["source"] == "proxy" and (e["observed"].get("destination") or {}).get("scheme") == "https"]
            dec = [e for e in https if e["observed"].get("decryption") == "decrypted"]
            ver = [e for e in dec if (attribution or {}).get(e["id"], {}).get("state") == "verified"]
            decl = [e for e in dec if (attribution or {}).get(e["id"], {}).get("state") == "declared_by_request"]
            tlsf = [e for e in record["events"] if e["kind"] == "tls_failure"]
            app_hosts = {(e["observed"].get("destination") or {}).get("host") for e in record["events"] if e["source"] in ("logcat", "sockets") and (e["observed"].get("destination") or {}).get("host")}
            mine = [e for e in tlsf if (e["observed"].get("destination") or {}).get("host") in app_hosts]          # failures for hosts the app's own log shows it contacting
            other = [e for e in tlsf if e not in mine]
            cap["target_app_https"] = {"state": ("captured_verified_target_traffic" if ver else ("decrypted_and_declared_by_request_not_verified" if decl else "decrypted_but_not_verified_as_target") if dec else ( ("tls_failed_for_hosts_the_app_contacts" if mine else "no_target_traffic_observed"))),
                                       "decrypted_exchanges": len(dec), "verified_as_target": len(ver), "declared_by_request": len(decl), "tls_failures_for_hosts_the_app_logged": len(mine),
                                       "unattributed_tls_failures": {"count": len(other), "hosts": sorted({(e["observed"].get("destination") or {}).get("host") or "?" for e in other}),
                                                                     "meaning": "a device-wide proxy also carries other processes (system services outside the patched namespaces do not trust the CA); nothing ties these failures to the target"}}
            cap["possible_pinning_or_custom_trust"] = ([{"hosts": sorted({(e["observed"].get("destination") or {}).get("host") or "?" for e in mine}), "diagnosis": mine[0]["observed"].get("diagnosis"),
                                                         "note": "TLS failures alone do not show pinning; the target's declared trust configuration and the CA installation state are the evidence to read first"}] if mine else [])
            prx = self.pol["proxy"]["device_endpoint"]
            direct = sorted({f"{(e['observed'].get('destination') or {}).get('ip')}:{(e['observed'].get('destination') or {}).get('port')}" for e in record["events"]
                             if e["source"] == "sockets" and (e["observed"].get("destination") or {}).get("scope") in ("public", "private")
                             and f"{(e['observed'].get('destination') or {}).get('ip')}:{(e['observed'].get('destination') or {}).get('port')}" != prx}) if self.pol["mode"] == "proxy" else []
            cap["possible_proxy_bypass"] = {"direct_public_connections_seen": direct, "basis": "inferred: the app's sockets reached addresses other than the proxy while the system proxy was configured (this can include emulator infrastructure addresses); apps that ignore the system proxy, QUIC and non-HTTP protocols are not carried by the proxy", "proxy": prx} if direct else {"direct_public_connections_seen": [], "basis": "none seen by the passive observer (which cannot see short connections)"}
        self._write("https-capability.json", cap)

    def _summary(self, rec, inv, corr, att, offs, unc):
        addon = {}
        try:
            addon = json.load(open(os.path.join(self.dir, "addon-capture-summary.json")))
        except (OSError, ValueError):
            pass
        px = [e for e in rec["events"] if e["source"] == "proxy"]
        dec = sum(1 for e in px if e["observed"].get("decryption") == "decrypted")
        plain = sum(1 for e in px if e["observed"].get("decryption") == "plain_http")
        tlsf = sum(1 for e in rec["events"] if e["kind"] == "tls_failure")
        meta = sum(1 for e in px if e["kind"] == "connection_seen")
        return {"schema": "me.netcapture-summary/2", "run_id": self.run.run_id, "device": getattr(self, "device", None), "requested_mode": self.pol["mode"], "active_mode_at_end": self.state["active_mode"], "state": self.snapshot(),
                "plan": self.plan, "capture_altered_application_behavior": self.intervals, "proxy_restore": self.state.get("proxy_restore"), "route": self.state.get("route"), "route_restore": self.state.get("route_restore"), "clock": {"offsets_host_minus_me_s": offs, "uncertainty_s": unc, "begin": self.clocks.get("begin"), "end": self.clocks.get("end")},
                "counts": {"events": len(rec["events"]), "proxy_flows": len(self.flows), "decrypted_https": dec, "plain_http": plain, "tls_failures": tlsf, "metadata_only_connections": meta, "endpoints": len(inv["endpoints"]),
                           "correlation": (corr or {}).get("counts")},
                "full_capture": self._full_summary(addon),
                "bodies": {"policy": self.pol["bodies"], "addon": addon.get("bodies"), "stored_body_bytes": addon.get("stored_body_bytes"), "overflow_behavior": addon.get("overflow_behavior")},
                "raw_retention": {"retained": bool(self.pol["raw"]["retain"]), "dir": self.pol["raw"]["dir"] if self.pol["raw"]["retain"] else None,
                                  "note": "raw flows stay on the capture host in the named directory, owner-only and marked sensitive; they are never copied into this run or its report" if self.pol["raw"]["retain"] else "no raw flows were kept"},
                "protocols": PROTOCOL_STATUS,
                "completeness": {"ui_exploration": "see the exploration section of this report: coverage, unresolved areas and stop reason are reported there; this capture says nothing about it",
                                 "network_capture": f"mode at end: {self.state['active_mode']}; sources: {rec['source_status']}; intervals where capture may have altered behavior: {len(self.intervals)}",
                                 "api_discovery": f"{len(inv['endpoints'])} inventory entr(ies) from {(inv.get('counts') or {}).get('exchanges', '?')} exchange(s) ({(inv.get('counts') or {}).get('observation_rows', '?')} observation row(s) before reconciling app-log rows with proxy exchanges); entries are method+host+path patterns, not business APIs, and this is what was seen, not the application's API surface",
                                 "https_inspection": f"{dec} decrypted exchange(s), {tlsf} TLS failure(s), {meta} metadata-only connection(s); decrypted traffic is verified as the target's only where evidence ties it to the package"},
                "limitations": rec["limitations"], "addon_errors": addon.get("addon_errors"), "manager_errors": len(self.errors)}

    def _full_summary(self, addon):
        fc = self.pol["full_capture"]
        if not fc["enabled"]:
            return {"enabled": False}
        a = addon.get("full_capture") or {}
        return {"enabled": True, "SENSITIVE_EVIDENCE": "the protected directory holds unredacted exchanges (credentials, tokens, cookies, personal data); it is never copied into this run, its report or an export",
                "protected_dir_on_capture_host": a.get("dir"), "owner_only": True, "meaning_of_complete": "the whole message as mitmproxy exposes it; not wire bytes, HTTP framing or TLS records",
                "exchanges": a.get("exchanges"), "body_states": a.get("body_states"), "bytes_written": a.get("bytes_written"), "largest_body": a.get("largest_body"), "capture_incomplete": a.get("capture_incomplete") if a else True,
                "incomplete_reasons": a.get("incomplete_reasons"), "open_at_shutdown": a.get("open_at_shutdown"), "manifest_sha256": a.get("manifest_sha256"), "limits": a.get("limits"), "websocket": a.get("websocket"),
                "summary_available": bool(a), "note": None if a else "the addon summary is missing (the proxy did not shut down cleanly): the protected files may be incomplete and their manifest was not written"}

    def snapshot(self):
        return {"requested_mode": self.pol["mode"], **{k: v for k, v in self.state.items()}, "setup_required": (self.plan or {}).get("setup_required", []), "notices_once_per_run": sorted(self.notified)}
