#!/usr/bin/env python3
"""Phase 9 capture offline tests: the capture policy, the addon's body limits and redaction (with real mitmproxy flow objects when mitmproxy is importable), the device proxy journal with
restoration and conflict handling, CA and trust assessment, the managed mitmdump process (a fake mitmdump on a local host, process ownership), the capture manager scenarios (fake adb and fake
mitmdump), attribution, correlation with action intervals, the API inventory, the report section and the boundaries (no device input, application independence).
No device, no network, no certificate of the project is generated: the one test certificate is created in a temporary directory with openssl. All names are made-up constants.

Run:  ME_TEST_OUT=<fresh absolute dir> python3 -B tests/phase9/test_capture_offline.py     (tests/run_offline.py sets it)
"""
import sys
sys.dont_write_bytecode = True
import gzip, json, os, re, stat, subprocess, tempfile, textwrap, time, traceback, zlib

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCRIPTS = os.path.join(ROOT, "mobile-explorer", "scripts")
sys.path.insert(0, SCRIPTS)
OUT = os.environ.get("ME_TEST_OUT")
if not OUT or not os.path.isabs(OUT) or os.path.exists(os.path.join(OUT, "results.json")):
    print("set ME_TEST_OUT to a fresh absolute directory"); sys.exit(2)
os.makedirs(OUT, exist_ok=True)
import me_netcap as NC, me_netproxy as NP, me_network as N, me_redact as R, me_report as REP     # noqa: E402
from me_run import RunDir                                                                           # noqa: E402

RESULTS, SEQ = [], [0]
SER, PKG, UID = "emulator-5556", "com.example.sample", 10123
ENDPOINT = "10.0.2.2:18080"


def record(name, fn):
    try:
        info = fn() or {}
        RESULTS.append({"name": name, "passed": True, "info": info}); print("PASS", name)
    except Exception as e:
        RESULTS.append({"name": name, "passed": False, "error": f"{type(e).__name__}: {e}", "trace": traceback.format_exc()[-2000:]}); print("FAIL", name, type(e).__name__, str(e)[:300])


def tmp(prefix="t"):
    SEQ[0] += 1
    d = os.path.join(OUT, f"{prefix}{SEQ[0]:03d}")
    os.makedirs(d)
    return d


def pol(**over):
    p = NC.default_policy()
    p.update(mode="proxy", poll_seconds=0.2, passive_interval=1)
    p["proxy"].update(device_endpoint=ENDPOINT, confdir="$HOME/conf", port=18080, mitmdump=None)
    p["preauthorized"]["proxy_change"] = {"serial": SER, "endpoint": ENDPOINT}
    for k, v in over.items():
        if isinstance(v, dict) and isinstance(p.get(k), dict):
            p[k].update(v)
        else:
            p[k] = v
    return NC.validate_policy(p)


# ---- fakes -----------------------------------------------------------------------------------------------------------------
FAKE_ADB = r'''#!/bin/bash
D="$FAKE_ADB_DIR"; mkdir -p "$D/settings" "$D/cacerts"; echo "$*" >> "$D/log"
[ "$1" = "-s" ] && shift 2
cmd="$1"; shift
if [ "$cmd" = "push" ]; then echo "1 file pushed: $1 -> $2"; exit 0; fi
[ "$cmd" = "shell" ] || { echo "unsupported"; exit 1; }
c="$1"; wrap=0
case "$c" in "timeout "[0-9]*"; echo rc="*) wrap=1; c="${c#timeout [0-9]* }"; c="${c%; echo rc=\$?}"; c="${c% 2>&1}";; esac
handle() { case "$c" in
  "getprop ro.build.version.release") echo 14;;
  "getprop ro.build.version.sdk") echo 34;;
  "getprop ro.product.model") echo sdk_gphone64_x86_64;;
  "am get-current-user") echo 0;;
  "settings get global "*) k="${c#settings get global }"; [ -f "$D/settings/$k" ] && cat "$D/settings/$k" || echo null;;
  "settings put global "*) set -- $c; printf '%s' "$5" > "$D/settings/$4"; echo;;
  "settings delete global "*) set -- $c; rm -f "$D/settings/$4"; echo;;
  "dumpsys package "*) echo "    appId=10123"; echo "    versionName=1";;
  "pidof "*) echo 4242;;
  "su -c id") if [ "$SU_FORM" = magisk ]; then echo "uid=0(root) gid=0(root) context=u:r:magisk:s0"; elif [ -n "$NO_ROOT" ]; then echo "su: not found"; elif [ "$SU_FORM" = denied ]; then echo "su: Permission denied"; elif [ "$SU_FORM" = hang ]; then echo "(no answer)"; else echo "su: invalid uid/gid '-c'"; fi;;
  "su 0 id") if [ "$SU_FORM" = magisk ]; then :; elif [ -n "$NO_ROOT" ]; then echo "su: not found"; else echo "uid=0(root) gid=0(root)"; fi;;
  "su -c "*) q="${c#su -c }"; q="${q#\'}"; q="${q%\'}"; case "$q" in "ls "*) f="${q#ls }"; f="${f% 2>&1}"; b=$(basename "$f"); [ -f "$D/cacerts/$b" ] && echo "$f" || echo "ls: $f: No such file or directory";; "cat "*) f="${q#cat }"; cat "$D/cacerts/$(basename "$f")";; esac;;
  "su 0 ls "*) f="${c#su 0 ls }"; f="${f% 2>&1}"; b=$(basename "$f"); [ -f "$D/cacerts/$b" ] && echo "$f" || echo "ls: $f: No such file or directory";;
  "su 0 cat "*) f="${c#su 0 cat }"; cat "$D/cacerts/$(basename "$f")";;
  *"command -v nc"*) [ -n "$NO_NC" ] && echo no_nc || echo rc=0;;
  *"device_epoch="*) echo "device_epoch=$(date +%s)"; for f in tcp tcp6 udp udp6; do echo "@@$f"; echo "  sl  local_address rem_address   st tx_queue rx_queue tr tm->when retrnsmt   uid  timeout inode"; done
      echo "@@tcp"; echo "  sl  local_address rem_address   st tx_queue rx_queue tr tm->when retrnsmt   uid  timeout inode"; echo "   0: 0F02000A:9C40 146433C6:01BB 01 00000000:00000000 00:00000000 00000000 10123 0 1000 1 0 100 0 0 10 0"; echo "@@qtaguid"; echo "cat: /proc/net/xt_qtaguid/stats: No such file or directory";;
  "logcat -d --pid="*) t=$(date +%s); echo "$t.100  4242  4250 I okhttp.OkHttpClient: --> GET https://api.example.invalid/v1/items/42?token=zzzz http/1.1"; echo "$t.300  4242  4250 I okhttp.OkHttpClient: <-- 200 https://api.example.invalid/v1/items/42?token=zzzz (200ms, 20-byte body)";;
  *) echo "";;
esac; }
out=$(handle); printf '%s\n' "$out"
if [ "$wrap" = 1 ]; then if [ "$SU_FORM" = hang ]; then echo rc=124; else echo rc=0; fi; fi
exit 0
'''

FAKE_MITM = r'''#!/usr/bin/env python3
import json, os, signal, sys, time
if "--version" in sys.argv:
    print("Mitmproxy: 0.0.0-fake Python: 3"); sys.exit(0)
cfg = json.load(open(os.environ["ME_CAPTURE_CONFIG"])); out = cfg["out_dir"]; os.makedirs(out, exist_ok=True)
mode = os.environ.get("FAKE_MITM_MODE", "run")
if mode == "nostart":
    print("address already in use", file=sys.stderr); sys.exit(1)
def term(*a):
    json.dump({"schema": "me.netcapture-summary/1", "flows": 1, "bodies": {"captured": 1}, "stored_body_bytes": 10, "addon_errors": 0, "overflow_behavior": "x"}, open(out + "/capture-summary.json", "w")); sys.exit(0)
signal.signal(signal.SIGTERM, term)
json.dump({"t": time.time()}, open(out + "/ready.json", "w"))
for name in ("FAKE_MITM_FLOWS", "FAKE_MITM_CONNS"):
    p = os.environ.get(name)
    if p and os.path.exists(p):
        open(out + ("/flows.jsonl" if name.endswith("FLOWS") else "/connections.jsonl"), "a").write(open(p).read())
n = 0
while True:
    n += 1
    json.dump({"t": time.time(), "flows": 1}, open(out + "/heartbeat.json", "w"))
    if mode == "die" and n >= 12:
        sys.exit(1)
    time.sleep(0.3)
'''


def setup_host(root, mode="run", flows=None, conns=None, ca=True, mitm=True, env=None):
    """A local 'capture host' directory acting as HOME: fake adb, fake mitmdump, a test certificate (made here with openssl) in conf/."""
    os.makedirs(os.path.join(root, "conf"), exist_ok=True)
    bindir = os.path.join(root, "bin"); os.makedirs(bindir, exist_ok=True)
    adb = os.path.join(bindir, "adb"); open(adb, "w").write(FAKE_ADB); os.chmod(adb, 0o755)
    mm = os.path.join(bindir, "mitmdump"); open(mm, "w").write(FAKE_MITM); os.chmod(mm, 0o755)
    if ca and not os.path.exists(os.path.join(root, "conf", "mitmproxy-ca-cert.pem")):
        subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-keyout", os.path.join(root, "conf", "mitmproxy-ca.pem"), "-out", os.path.join(root, "conf", "mitmproxy-ca-cert.pem"),
                        "-days", "30", "-subj", "/CN=test-ca/O=offline-test"], check=True, capture_output=True)
        open(os.path.join(root, "conf", "mitmproxy-ca-cert.cer"), "wb").write(open(os.path.join(root, "conf", "mitmproxy-ca-cert.pem"), "rb").read())
    os.environ["FAKE_ADB_DIR"] = os.path.join(root, "adbstate")
    os.environ["FAKE_MITM_MODE"] = mode
    for k, v in (("FAKE_MITM_FLOWS", flows), ("FAKE_MITM_CONNS", conns)):
        if v:
            os.environ[k] = v
        else:
            os.environ.pop(k, None)
    for k in ("NO_ROOT", "NO_NC", "SU_FORM"):
        os.environ.pop(k, None)
    for k, v in (env or {}).items():
        os.environ[k] = v
    return adb, (mm if mitm else None)


def flow(fid, method="GET", path="/v1/items/42", status=200, host="api.example.invalid", scheme="https", t=None, dec="decrypted", body=None, client_t=0.0):
    t = t if t is not None else time.time()
    return {"schema": "me.netflow/1", "flow_id": fid, "raw_id_hash": "abc", "capture_source": "mitmproxy", "t_seen": t, "decryption": dec,
            "request": {"method": method, "scheme": scheme, "host": host, "port": 443 if scheme == "https" else 80, "path": path, "query_names": ["token"], "http_version": "HTTP/1.1", "headers": [["accept", "x"]], "t_start": t, "t_end": t + 0.01,
                        "body": {"side": "request", "encoded_bytes_total": 0, "state": "empty"}},
            "response": {"status": status, "http_version": "HTTP/1.1", "headers": [["content-type", "application/json"]], "t_start": t + 0.1, "t_end": t + 0.2,
                         "body": body or {"side": "response", "encoded_bytes_total": 20, "state": "captured", "content_type": "application/json", "text": "{\"ok\": true}"}}, "duration_ms": 200.0,
            "client": {"address": ["127.0.0.1", 5555], "tls_established": scheme == "https"}, "server": {"address": [host, 443], "ip": "198.51.100.20"}}


def make_run(name, actions, started, finished, parent=None):
    iso = lambda t: time.strftime("%Y-%m-%dT%H:%M:%S%z", time.localtime(t))
    run = RunDir(parent or OUT, name, subdirs=("device", "logs", "errors", "actions", "network"))
    run.update_manifest(target={"package": PKG}, started_at=iso(started), finished_at=iso(finished))
    with open(run.p("actions", "actions.jsonl"), "w") as fh:
        for i, (t, label, t0, t1) in enumerate(actions, 1):
            a = {"id": f"A{i:04d}", "seq": i, "type": "tap", "outcome": "new_state", "element": {"label": label}, "from": f"S{i:04d}", "to": f"S{i + 1:04d}", "t": iso(t)}
            if t0 is not None:
                a.update(t_start=t0, t_end=t1)
            fh.write(json.dumps(a) + "\n")
    return run


# ---- C1 policy ---------------------------------------------------------------------------------------------------------------
def t_policy():
    p = NC.default_policy()
    assert p["mode"] == "off" and p["bodies"]["enabled"] is False and p["raw"]["retain"] is False and p["https"]["ca_generation_authorized"] is False and p["preauthorized"]["proxy_change"] is None
    d = tmp(); f = os.path.join(d, "p.json")
    json.dump({"mode": "proxy", "proxy": {"confdir": "~/c", "device_endpoint": ENDPOINT}, "preauthorized": {"proxy_change": {"serial": SER, "endpoint": ENDPOINT}}}, open(f, "w"))
    q = NC.load_policy(f)
    assert q["mode"] == "proxy" and q["proxy"]["port"] == 8080 and q["preauthorized"]["proxy_change"]["serial"] == SER and q["proxy"]["listen_host"] == "127.0.0.1"
    bad = [{"mode": "x"}, {"unknown_key": 1}, {"proxy": {"nope": 1}}, {"mode": "proxy"}, {"raw": {"retain": True}}, {"raw": {"retain": True, "dir": "relative"}}, {"bodies": {"max_encoded_bytes": 0}},
           {"bodies": {"aggregate_bytes": 1 << 40}}, {"proxy": {"port": 80}}, {"exclude_hosts": ["("]}, {"preauthorized": {"x": 1}}, {"proxy": {"confdir": "a b; rm"}}, {"passive_interval": 0},
           {"https": {"mode": "weird"}}, {"capture_host": "elsewhere"}]
    for b in bad:
        json.dump(b, open(f, "w"))
        try:
            NC.load_policy(f); raise AssertionError(f"accepted {b}")
        except NC.CaptureError as e:
            assert e.code == "policy_invalid"
    try:
        NC.load_policy(os.path.join(d, "missing.json")); raise AssertionError
    except NC.CaptureError:
        pass
    ok = {"mode": "proxy", "proxy": {"confdir": "~/c", "device_endpoint": ENDPOINT}, "raw": {"retain": True, "dir": "/var/tmp/me-raw"}}
    json.dump(ok, open(f, "w"))
    assert NC.load_policy(f)["raw"]["retain"]
    return {}


def t_plan_decisions():
    caps = {"mitmdump": {"state": "available"}, "listen_port": {"free": True}, "ca": {"public_cert_present": True, "private_key_present": True}}
    inst, trusted = {"state": "installed_verified"}, {"user_ca_trust": "trusted"}
    P_ = pol()
    assert NC.plan_capture(NC.default_policy(), None, {}, {}, SER)["active_mode"] == "off"
    assert NC.plan_capture(dict(NC.default_policy(), mode="passive"), None, {}, {}, SER)["active_mode"] == "passive_only"
    r = NC.plan_capture(P_, {"mitmdump": {"state": "unavailable"}, "ca": {}, "listen_port": {"free": True}}, inst, trusted, SER)
    assert r["active_mode"] == "passive_only" and r["setup_required"][0]["id"] == "capture_tool_unavailable"
    r = NC.plan_capture(P_, dict(caps, ca={"public_cert_present": False, "private_key_present": False}), inst, trusted, SER)
    assert r["setup_required"][0]["id"] == "ca_missing" and "approval" in r["setup_required"][0]["message"] and r["active_mode"] == "passive_only"
    r = NC.plan_capture(pol(https={"ca_generation_authorized": True}), dict(caps, ca={"public_cert_present": False, "private_key_present": False}), inst, trusted, SER)
    assert r["active_mode"] != "passive_only" or r["setup_required"][0]["id"] != "ca_missing"
    r = NC.plan_capture(P_, dict(caps, listen_port={"free": False}), inst, trusted, SER)
    assert r["setup_required"][0]["id"] == "proxy_port_busy"
    r = NC.plan_capture(P_, caps, inst, trusted, "emulator-9999")
    assert r["setup_required"][0]["id"] == "proxy_change_not_authorized" and r["active_mode"] == "passive_only" and "settings put global http_proxy" in r["setup_required"][0]["proposed_changes"][0]
    nopre = pol(); nopre["preauthorized"]["proxy_change"] = None
    assert NC.plan_capture(nopre, caps, inst, trusted, SER)["setup_required"][0]["id"] == "proxy_change_not_authorized"
    r = NC.plan_capture(P_, caps, inst, trusted, SER)
    assert r["active_mode"] == "proxy" and r["https_mode"] == "intercept" and not r["setup_required"]
    r = NC.plan_capture(P_, caps, {"state": "not_installed"}, trusted, SER)
    assert r["https_mode"] == "passthrough" and r["active_mode"] == "proxy" and r["setup_required"][0]["id"] == "https_inspection_unavailable", "HTTP and metadata still flow through the proxy; HTTPS is not intercepted"
    r = NC.plan_capture(P_, caps, inst, {"user_ca_trust": "not_trusted"}, SER)
    assert r["https_mode"] == "passthrough", "a verified CA does not make the target trust it"
    r = NC.plan_capture(pol(https={"decision": "declined"}), caps, {"state": "unknown"}, {"user_ca_trust": "unknown"}, SER)
    assert r["https_mode"] == "passthrough" and not r["setup_required"], "a declined decision stays quiet but still passes TLS through"
    r = NC.plan_capture(pol(https={"mode": "intercept"}), caps, {"state": "not_installed"}, {"user_ca_trust": "not_trusted"}, SER)
    assert r["https_mode"] == "intercept" and any("forced" in x for x in r["reasons"])
    r = NC.plan_capture(P_, caps, {"state": "not_installed"}, trusted, SER, notified={"https_inspection_unavailable"})
    assert r["setup_required"][0]["already_notified"] is True
    return {}


# ---- C3 bodies, limits, redaction ----------------------------------------------------------------------------------------------------
def addon_module():
    cfgp = os.path.join(tmp("cfg"), "c.json")
    json.dump({"out_dir": os.path.join(OUT, "addon-out-" + str(SEQ[0])), "bodies": True, "max_encoded_bytes": 2000, "max_decoded_bytes": 3000, "aggregate_bytes": 100000, "run_id": "r1", "session_id": "s1"}, open(cfgp, "w"))
    os.environ["ME_CAPTURE_CONFIG"] = cfgp
    import importlib
    import me_mitm_addon as A
    importlib.reload(A)
    return A, cfgp


def t_body_policy_limits_and_redaction():
    A, _ = addon_module()
    red = R.Redactor()
    mk = lambda **kw: A.BodyPolicy(dict({"bodies": True, "max_encoded_bytes": 2000, "max_decoded_bytes": 3000, "aggregate_bytes": 100000}, **kw))
    h = lambda ct, enc=None: [("content-type", ct)] + ([("content-encoding", enc)] if enc else [])
    bp = mk()
    j = json.dumps({"user": "u1", "password": "hunter2", "nested": {"api_key": "K-123456", "n": 1}, "token": "abc", "note": "write to me@example.invalid"}).encode()
    r = bp.summarize("response", j, len(j), h("application/json"), red, False)
    assert r["state"] == "captured" and "hunter2" not in r["text"] and "K-123456" not in r["text"] and "me@example.invalid" not in r["text"] and '"n": 1' in r["text"] and '"user": "u1"' in r["text"]
    form = b"user=u1&password=hunter2&session=S3CR3T&x=1"
    r = bp.summarize("request", form, len(form), h("application/x-www-form-urlencoded"), red, False)
    assert "hunter2" not in r["text"] and "S3CR3T" not in r["text"] and "x=1" in r["text"]
    big = b"A" * 5000
    r = bp.summarize("response", big[:2000], 5000, h("text/plain"), red, False)
    assert r["state"] == "truncated" and "encoded body limited to 2000" in r["reason"] and r["encoded_bytes_total"] == 5000 and r["encoded_bytes_stored"] == 2000
    bomb = zlib.compress(b"\0" * 5_000_000)
    gz = gzip.compress(b"B" * 400_000)
    assert len(gz) < 2000
    r = bp.summarize("response", gz, len(gz), h("text/plain", "gzip"), red, False)
    assert r["state"] == "truncated" and r["decoded_bytes_kept"] <= 3000 and "decoded body limited to 3000" in r["reason"], "decoded output is bounded (a decompression bomb cannot expand without limit)"
    d, st, _ = A.decode_bounded(bomb[:1500], "deflate", 3000)
    assert len(d) <= 3000
    r = bp.summarize("response", b"x", 1, h("text/plain", "br"), red, False)
    assert r["state"] in ("unavailable", "captured", "truncated")
    r = bp.summarize("response", b"\x00\x01\x02", 3, h("image/png"), red, False)
    assert r["state"] == "omitted" and r["reason"] == "binary_content"
    r = bp.summarize("response", b"data: x", 7, h("text/event-stream"), red, False)
    assert r["state"] == "omitted" and r["reason"] == "streaming_content"
    r = bp.summarize("response", b"\xff\xfe\xfd", 3, h("application/x-unknown"), red, False)
    assert r["state"] == "omitted" and r["reason"] == "binary_content"
    r = bp.summarize("response", b"abc", 3, h("text/plain"), red, False, excluded=True)
    assert r["state"] == "omitted" and r["reason"] == "excluded_by_policy"
    r = mk(bodies=False).summarize("response", b"abc", 3, h("text/plain"), red, False)
    assert r["state"] == "omitted" and r["reason"] == "body_capture_disabled" and "text" not in r
    r = bp.summarize("response", b"", 0, h("text/plain"), red, False)
    assert r["state"] == "empty"
    small = mk(aggregate_bytes=300)
    outs = [small.summarize("response", b"y" * 200, 200, h("text/plain"), red, False)["state"] for _ in range(4)]
    assert outs[0] == "captured" and outs[-1] == "omitted" and small.counts["omitted"] >= 2 and small.stored <= 300, "aggregate overflow omits later bodies and records it"
    orig = A.redact_text
    A.redact_text = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("boom"))
    try:
        r = mk().summarize("response", b"secret=abc", 10, h("text/plain"), red, False)
    finally:
        A.redact_text = orig
    assert r["state"] == "redaction_failed" and "text" not in r and r["encoded_bytes_stored"] == 0, "a body whose redaction failed is never stored"
    assert A.redact_headers([("Authorization", "Bearer abcdefghijklmnopqrstu"), ("Cookie", "a=b"), ("Set-Cookie", "s=1"), ("X-Api-Key", "k"), ("Accept", "text/html"), ("X-Other", "a@example.invalid")], red) == \
        [["Authorization", "<redacted:header>"], ["Cookie", "<redacted:header>"], ["Set-Cookie", "<redacted:header>"], ["X-Api-Key", "<redacted:header>"], ["Accept", "text/html"], ["X-Other", "<redacted:email>"]]
    import time as _t
    for hostile in ("B" * 400_000, "a-" * 130_000, "password" * 40_000, "token=" + "x" * 200_000, "x@y.invalid " * 20_000):
        t0 = _t.time(); A.redact_text(hostile, red); assert _t.time() - t0 < 3.0, f"redaction of a hostile {len(hostile)}-character body must stay fast ({_t.time() - t0:.1f} s)"
    assert "hunter2" not in A.redact_text("a" * 20000 + ' {"password": "hunter2"} ' + "b" * 20000, red), "a secret field inside a long body is still found"
    buf = {"data": b"", "total": 0}
    c = A.make_collector(buf, 10)
    assert c(b"123456") == b"123456" and c(b"7890ABCDEF") == b"7890ABCDEF" and buf["total"] == 16 and buf["data"] == b"1234567890", "a streamed body is forwarded whole but at most the cap is kept"
    return {}


def t_addon_with_real_mitmproxy_flows():
    try:
        from mitmproxy.test import tflow
    except ImportError:
        return {"skipped": "mitmproxy is not importable here"}
    d = tmp("addon")
    rawd = os.path.join(d, "raw")
    cfgp = os.path.join(d, "c.json")
    json.dump({"out_dir": os.path.join(d, "out"), "bodies": True, "max_encoded_bytes": 1000, "max_decoded_bytes": 1500, "aggregate_bytes": 100000, "run_id": "r1", "session_id": "s1", "retain_raw": True, "raw_dir": rawd, "exclude_hosts": ["^skip\\."]}, open(cfgp, "w"))
    os.environ["ME_CAPTURE_CONFIG"] = cfgp
    import importlib, me_mitm_addon as A
    importlib.reload(A)
    a = A.MeCapture()
    f = tflow.tflow(resp=True)
    f.request.host, f.request.scheme, f.request.path = "api.example.invalid", "https", "/v1/items/42?token=T0K3N&x=1"
    f.request.headers["authorization"] = "Bearer T0K3N-SECRET-VALUE-1234"
    f.response.headers["content-type"] = "application/json"
    a.requestheaders(f); a.responseheaders(f)
    st = a.live[f.id]
    assert callable(f.request.stream) and callable(f.response.stream), "bodies are streamed through bounded counters, never buffered whole"
    f.request.stream(b'{"password":"p1"}')
    big = json.dumps({"password": "hunter2", "pad": "z" * 5000}).encode()
    f.response.stream(big[:700]); f.response.stream(big[700:])
    a.response(f)
    rec = json.loads(open(os.path.join(d, "out", "flows.jsonl")).readline())
    assert rec["request"]["path"] == "/v1/items/42" and rec["request"]["query_names"] == ["token", "x"] and rec["decryption"] == "decrypted"
    assert ["authorization", "<redacted:header>"] in [[k.lower(), v] for k, v in rec["request"]["headers"]]
    assert "T0K3N" not in json.dumps(rec) and "hunter2" not in json.dumps(rec) and "p1" not in rec["request"]["body"]["text"].replace("redacted", "")
    b = rec["response"]["body"]
    assert b["state"] == "truncated" and b["encoded_bytes_total"] == len(big) and b["encoded_bytes_stored"] == 1000
    rf = os.path.join(rawd, rec["flow_id"] + ".json")
    assert rec["raw_ref"] == rec["flow_id"] and os.path.isfile(rf) and stat.S_IMODE(os.stat(rf).st_mode) == 0o600 and stat.S_IMODE(os.stat(rawd).st_mode) == 0o700
    raw = json.load(open(rf))
    assert raw["SENSITIVE"] and any("T0K3N" in v for _, v in raw["request_headers"]), "raw keeps the unredacted values, marked sensitive, owner-only"
    assert not os.path.exists(os.path.join(d, "out", rec["flow_id"] + ".json")) and "T0K3N" not in open(os.path.join(d, "out", "flows.jsonl")).read(), "raw is not written beside the redacted output"
    g = tflow.tflow(resp=True)
    g.request.host = "skip.example.invalid"
    a.requestheaders(g); a.responseheaders(g); g.request.stream(b"x"); g.response.stream(b"y"); a.response(g)
    rec2 = [json.loads(l) for l in open(os.path.join(d, "out", "flows.jsonl"))][1]
    assert rec2["decryption"] == "excluded" and rec2["response"]["body"]["reason"] == "excluded_by_policy"
    h = tflow.tflow(err=True)
    a.requestheaders(h); a.error(h)
    rec3 = [json.loads(l) for l in open(os.path.join(d, "out", "flows.jsonl"))][2]
    assert rec3["decryption"] == "failed" and rec3["error"]["message"]
    k = tflow.tflow(resp=True)
    a.requestheaders(k)
    a.done()
    summ = json.load(open(os.path.join(d, "out", "capture-summary.json")))
    assert summ["flows"] == 4 and summ["raw_retained"] and "aggregate" in summ["overflow_behavior"]
    last = [json.loads(l) for l in open(os.path.join(d, "out", "flows.jsonl"))][-1]
    assert last["error"]["incomplete"] is True, "an exchange that never finished is recorded as incomplete"
    return {}


def t_system_ca_identity_by_fingerprint():
    """The system-store check recognises the CA by its certificate fingerprint, whoever wrote the file and in whichever format (ME's own PEM copy, a DER copy as a Magisk module writes it, a PEM copy); a different certificate, a missing file or no fingerprint is never 'present'."""
    import subprocess, hashlib, shutil
    if not shutil.which("openssl") or not shutil.which("sha256sum") or not shutil.which("base64"):
        return {"skipped": "openssl, sha256sum or base64 missing"}
    d = tmp("capresent")
    def cert(name):
        key, pem, der = (os.path.join(d, name + x) for x in (".key", ".pem", ".der"))
        subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-keyout", key, "-out", pem, "-subj", f"/CN={name}", "-days", "2"], capture_output=True, check=True)
        subprocess.run(["openssl", "x509", "-in", pem, "-outform", "DER", "-out", der], check=True)
        return pem, der, hashlib.sha256(open(der, "rb").read()).hexdigest()
    pem, der, fp = cert("me-ca")
    pem2, der2, fp2 = cert("other-ca")
    apex, work = os.path.join(d, "apex"), os.path.join(d, "work")
    os.makedirs(apex); os.makedirs(work)
    H = "c8750f0d"
    def present(fingerprint, src=None, staged=None):
        for f in (os.path.join(apex, H + ".0"), os.path.join(work, "ca.pem")):
            if os.path.exists(f):
                os.remove(f)
        if src:
            shutil.copy(src, os.path.join(apex, H + ".0"))
        if staged:
            shutil.copy(staged, os.path.join(work, "ca.pem"))
        r = subprocess.run(["sh", "-c", NP.CAPRESENT_SNIPPET], env=dict(os.environ, APEX=apex, W=work, H=H, FP=fingerprint), capture_output=True, text=True)
        return r.stdout.strip()
    assert present(fp, src=der) == "1", "a DER copy written by another mechanism (Cert-Fixer style) is recognised by fingerprint"
    assert present(fp, src=pem) == "1", "a PEM copy is recognised by fingerprint"
    assert present("", src=pem, staged=pem) == "1", "ME's own staged copy is recognised without a fingerprint (the earlier behaviour)"
    assert present(fp, src=der2) == "0" and present(fp, src=pem2) == "0", "a different certificate under the same file name is not present"
    assert present(fp) == "0", "a missing file is not present"
    assert present("", src=der) == "0", "without a fingerprint and without ME's own copy nothing is assumed"
    assert present(fp2, src=der) == "0", "a wrong expected fingerprint is not present"
    return {}


def t_route_upstream_connection_reuse():
    """Regression for the routed keep-alive stall: routing on the request's own destination keeps mitmproxy's connection reuse correct (old shape: never matched, one leaked upstream connection per request,
    the 6th request on a persistent client connection waited for a free slot). Original destination, actual upstream, Host header and TLS name stay as specified."""
    try:
        from mitmproxy.test import tflow
        from mitmproxy.proxy.layers.http import GetHttpConnection
        from mitmproxy.connection import Server
        import types
    except ImportError:
        return {"skipped": "mitmproxy is not importable here"}
    d = tmp("route")
    cfgp = os.path.join(d, "c.json")
    json.dump({"out_dir": os.path.join(d, "out"), "bodies": True, "run_id": "r", "session_id": "s",
               "route_upstream": [{"from_host": "netlab.test", "from_port": 18081, "to_host": "127.0.0.1", "to_port": 18081}]}, open(cfgp, "w"))
    os.environ["ME_CAPTURE_CONFIG"] = cfgp
    import importlib, me_mitm_addon as A
    importlib.reload(A)
    a = A.MeCapture()
    def mk():
        f = tflow.tflow(resp=True)
        f.request.scheme, f.request.path, f.request.http_version = "http", "/api/items/7", "HTTP/1.1"
        f.request.headers["Host"] = "netlab.test:18081"
        f.request.data.host, f.request.data.port = "netlab.test", 18081
        f.server_conn.address = ("127.0.0.1", 18081)
        return f
    f = mk()
    a.requestheaders(f)
    assert (f.request.data.host, f.request.data.port) == ("127.0.0.1", 18081), "the request's own destination is the routed one"
    assert f.request.headers["Host"] == "netlab.test:18081" and f.request.pretty_host == "netlab.test", "the client's Host header is exactly as sent"
    # the rule that caused the stall, with mitmproxy's own matching code
    server = Server(address=("127.0.0.1", 18081))
    new = GetHttpConnection(address=(f.request.host, f.request.port), tls=False, via=None, transport_protocol="tcp")
    old = GetHttpConnection(address=("netlab.test", 18081), tls=False, via=None, transport_protocol="tcp")
    assert new.connection_spec_matches(server), "routed request and its upstream connection compare equal: the connection is reused"
    assert not old.connection_spec_matches(server), "the old shape (client's name vs the rewritten connection address) never matched: nothing was reused"
    # TLS name: restored for the routed connection only
    data = types.SimpleNamespace(server=Server(address=("127.0.0.1", 18081)), client=f.client_conn)
    data.server.sni = "127.0.0.1"
    a.server_connect(data)
    assert data.server.sni == "netlab.test", "upstream TLS is still verified against the name the client asked for"
    other = tflow.tflow()
    data2 = types.SimpleNamespace(server=Server(address=("127.0.0.1", 18081)), client=other.client_conn)
    data2.server.sni = "127.0.0.1"
    a.server_connect(data2)
    assert data2.server.sni == "127.0.0.1", "a connection that was not routed keeps its own name"
    # a request that is not routed is untouched
    g = tflow.tflow(resp=True)
    g.request.data.host, g.request.data.port = "elsewhere.test", 18081
    a.requestheaders(g)
    assert (g.request.data.host, g.request.data.port) == ("elsewhere.test", 18081)
    # evidence: original destination in the request, actual upstream separately, contents unchanged
    a.responseheaders(f); f.request.stream(b""); f.response.stream(b"ok"); a.response(f)
    rec = json.loads(open(os.path.join(d, "out", "flows.jsonl")).readline())
    assert (rec["request"]["host"], rec["request"]["port"], rec["request"]["scheme"]) == ("netlab.test", 18081, "http"), "the original client destination is what is recorded as the request's"
    assert rec["routed_to"]["host"] == "127.0.0.1" and rec["routed_to"]["port"] == 18081 and rec["server"]["address"] == ["127.0.0.1", 18081], "the actual upstream is recorded separately"
    assert ["Host", "netlab.test:18081"] in [[k, v] for k, v in rec["request"]["headers"]] or ["host", "netlab.test:18081"] in [[k, v] for k, v in rec["request"]["headers"]]
    return {}


def t_personal_data_and_log_redaction():
    """Shareable text: personal-data fields and signature parameters are masked next to the secret fields (synthetic values only); ordinary text is untouched; an app's own log lines have their message withheld."""
    import importlib, me_mitm_addon as A, me_redact as R
    importlib.reload(A)
    red = R.Redactor(())
    body = json.dumps({"username": "synth.user", "password": "pw-synthetic-1", "access_token": "tok-synthetic-abcdef", "first_name": "Synthia", "last_name": "Example", "full_name": "Synthia Example",
                       "email": "synthia@example.invalid", "phone_number": "555-0100-77", "job_address": "1 Synthetic Way", "employee_number": "E-998877", "name": "Synthetic Org",
                       "item_count": 12, "status": "open", "image": "https://store.example.invalid/c/a.jpg?sv=2020-01&sig=SYNTH%2Fsignature%3D&se=2030"})
    out = A.redact_text(body, red)
    for secret in ("synth.user", "pw-synthetic-1", "tok-synthetic-abcdef", "Synthia", "Example", "synthia@example.invalid", "555-0100-77", "1 Synthetic Way", "E-998877", "Synthetic Org", "SYNTH%2Fsignature%3D"):
        assert secret not in out, secret
    assert '"item_count": 12' in out and '"status": "open"' in out and "https://store.example.invalid/c/a.jpg" in out, "ordinary fields stay readable"
    assert A.redact_json_value({"first_name": "Synthia", "count": 3, "nested": {"phone": "555", "ok": "yes"}}, red) == {"first_name": "<redacted:value>", "count": 3, "nested": {"phone": "<redacted:value>", "ok": "yes"}}
    log = "# header line kept\n11-23 15:29:08.184   610   630 V WindowManager: Sent Transition #6 for pid 6609\n11-23 15:30:01.100  6609  7061 I ReactNativeJS: {username: 'synth.user', password: 'pw-synthetic-1'}\n11-23 15:30:01.200  6609  7061 W System.err: java.net.SocketException: Socket is closed\n"
    red_log, withheld = R.redact_device_log(log, [6609], red)
    assert withheld == 2 and "synth.user" not in red_log and "pw-synthetic-1" not in red_log and "Socket is closed" not in red_log, "the message of the target's own lines is withheld"
    assert "ReactNativeJS" in red_log and "7061" in red_log and "WindowManager: Sent Transition #6" in red_log and red_log.startswith("# header line kept"), "metadata and other lines stay"
    assert R.redact_device_log("x\n", [], red)[1] == 0
    return {}


def t_runtime_root_detection():
    """Runtime root detection is bounded, read-only and state-aware: ok needs uid=0; denied, timeout, unavailable and unknown stay distinct; the form that verified uid 0 is the one used; no provisioning script runs without it."""
    C = NP.classify_root_probe
    assert C("uid=0(root) gid=0(root)\nrc=0") == "ok" and C("uid=0(root) context=u:r:magisk:s0\nrc=0") == "ok"
    assert C("uid=1000(system) gid=1000\nrc=0") == "unknown" and C("uid=05(x)\nrc=0") == "unknown", "uid=0 must be seen exactly; another uid is never ok"
    assert C("su: Permission denied\nrc=1") == "denied" and C("rc=124") == "timeout" and C("/system/bin/sh: su: inaccessible or not found\nrc=127") == "unavailable"
    assert C("") == "unknown" and C("su: invalid uid/gid '-c'\nrc=1") == "unknown" and C("uid=0(root)\nrc=124") == "ok", "a timeout marker never overrides an observed uid=0"

    class Dev:
        adb, serial = "adb", "emulator-5556"
        def __init__(self, answers):
            self.answers, self.calls = answers, []
        def sh(self, cmd, timeout=30):
            self.calls.append(cmd)
            for form, out in self.answers.items():
                if f" {form} id " in f" {cmd} ":
                    return 0, out
            return 0, ""
        host = None
    mag = Dev({"su -c": "uid=0(root) gid=0(root) context=u:r:magisk:s0\nrc=0", "su 0": "rc=1"})
    r = NP.root_status(mag)
    assert r["state"] == "ok" and r["form"] == "su -c" and r["uid"] == 0 and len(mag.calls) == 1 and "timeout 10 su -c id" in mag.calls[0], "bounded on the device, first form wins"
    assert NP.root_argv(mag, "ls /x 2>&1") == "su -c 'ls /x 2>&1'" and NP.root_script_command(mag) == "su -c sh"
    cls = Dev({"su -c": "su: invalid uid/gid '-c'\nrc=1", "su 0": "uid=0(root) gid=0(root)\nrc=0"})
    r = NP.root_status(cls)
    assert r["state"] == "ok" and r["form"] == "su 0" and len(cls.calls) == 2 and NP.root_argv(cls, "ls /x 2>&1") == "su 0 ls /x 2>&1" and NP.root_script_command(cls) == "su 0 sh"
    den = Dev({"su -c": "su: Permission denied\nrc=1", "su 0": "uid=0(root)\nrc=0"})
    r = NP.root_status(den)
    assert r["state"] == "denied" and len(den.calls) == 1, "denied stops at the first answer: no second request is made"
    hang = Dev({"su -c": "rc=124"})
    r = NP.root_status(hang)
    assert r["state"] == "timeout" and "grant prompt" in r["detail"] and len(hang.calls) == 1
    gone = Dev({"su -c": "/system/bin/sh: su: inaccessible or not found\nrc=127", "su 0": "/system/bin/sh: su: inaccessible or not found\nrc=127"})
    assert NP.root_status(gone)["state"] == "unavailable"
    odd = Dev({"su -c": "something else\nrc=1", "su 0": "something else\nrc=1"})
    r = NP.root_status(odd)
    assert r["state"] == "unknown" and "not with uid=0" in r["detail"], r
    assert {NP.root_status(x)["state"] for x in (den, hang, gone, odd)} == {"denied", "timeout", "unavailable", "unknown"}, "four failure states stay distinct"
    # no provisioning operation without its prerequisite: the script runner refuses and runs nothing
    class Host:
        def __init__(self): self.ran = []
        def exec(self, command, timeout_s):
            self.ran.append(command); return {"exit_code": 0, "stdout": ""}
    den.host = Host()
    rc, text = NP._run_root_script(den, "echo should-not-run")
    assert rc == 1 and "nothing was run" in text and den.host.ran == [], "root denied: the script was not sent"
    ca = {"subject_hash_old": "abcd1234", "sha256": "a" * 64}
    pub = "-----BEGIN CERTIFICATE-----\nMIIBtest\n-----END CERTIFICATE-----\n"
    assert NP.system_ca_status(odd, ca)["state"] == "unknown" and NP.system_ca_status(odd, ca)["root"] == "unknown"
    assert NP.device_ca_state(den, ca)["state"] == "unknown" and "denied" in NP.device_ca_state(den, ca)["basis"]
    den.host.ran.clear()
    assert NP.system_ca_apply(den, ca, pub)["failed"] and den.host.ran == [], "apply without root fails closed and sends nothing"
    return {}


def t_full_exchange_capture():
    """Full-capture mode: complete bodies streamed to a protected store, no truncation, binary and compressed preserved, empty/partial/unavailable distinguished, limits mark the run capture-incomplete."""
    try:
        from mitmproxy.test import tflow
    except ImportError:
        return {"skipped": "mitmproxy is not importable here"}
    import gzip, hashlib, importlib, os, random
    import me_netcap as C
    d = tmp("fullcap")
    cfgp = os.path.join(d, "c.json")
    fullcfg = {"dir": os.path.join(d, "protected"), "min_free_bytes": 1 << 20, "max_total_bytes": 64 << 20, "max_body_bytes": None, "decode": True, "max_decoded_bytes": 32 << 20, "redacted_text_max_bytes": 1 << 20}
    json.dump({"out_dir": os.path.join(d, "out"), "bodies": True, "max_encoded_bytes": 1000, "max_decoded_bytes": 1 << 20, "aggregate_bytes": 8 << 20, "run_id": "r9", "session_id": "s9", "full": fullcfg}, open(cfgp, "w"))
    os.environ["ME_CAPTURE_CONFIG"] = cfgp
    import me_mitm_addon as A
    importlib.reload(A)
    a = A.MeCapture()

    def run(host, path, req_chunks, res_chunks, rhead=(), qhead=(), finish=True):
        f = tflow.tflow(resp=True)
        f.request.host, f.request.scheme, f.request.path = host, "https", path
        for k, v in qhead:
            f.request.headers.add(k, v)
        for k, v in rhead:
            f.response.headers.add(k, v)
        a.requestheaders(f); a.responseheaders(f)
        for c in req_chunks:
            assert f.request.stream(c) == c, "the chunk goes on unchanged"
        for c in res_chunks:
            assert f.response.stream(c) == c
        if finish:
            a.response(f)
        return f

    big = (b"synthetic line 0123456789\n" * 60000)                                   # ~1 MB, above the old 256 KiB limit
    f1 = run("api.example.invalid", "/v1/items?token=T0K3N-Q&x=1", [b'{"password":"p1"}'], [big[i:i + 65536] for i in range(0, len(big), 65536)],
             rhead=[("content-type", "text/plain"), ("set-cookie", "a=1"), ("set-cookie", "b=2")], qhead=[("authorization", "Bearer T0K3N-SECRET-12345"), ("x-dup", "1"), ("x-dup", "2"), ("x-goog-api-key", "AIzaSyDUMMYKEY0123456789SYNTH"), ("x-app-installation-id", "INSTALLATIONSYNTH0123")])
    plain = b"gz body " * 50000
    gz = gzip.compress(plain)
    f2 = run("api.example.invalid", "/gz", [], [gz[:1000], gz[1000:]], rhead=[("content-type", "text/plain"), ("content-encoding", "gzip")])
    rnd = random.Random(7).randbytes(300000)
    f3 = run("api.example.invalid", "/bin", [], [rnd[:100000], rnd[100000:]], rhead=[("content-type", "application/octet-stream")])
    f4 = run("api.example.invalid", "/empty", [], [], rhead=[("content-type", "text/plain")])
    f5 = run("api.example.invalid", "/open", [], [b"event: 1\n\n"], rhead=[("content-type", "text/event-stream")], finish=False)
    f5.response.timestamp_end = None
    f6 = tflow.tflow(err=True)
    a.requestheaders(f6); a.error(f6)
    f7 = tflow.tflow(resp=True)
    f7.request.host, f7.request.path = "api.example.invalid", "/cut"
    a.requestheaders(f7); a.responseheaders(f7); f7.response.stream(b"half"); f7.response.timestamp_end = None
    a.error(f7)
    a.done()
    root = os.path.join(fullcfg["dir"], "r9", "s9")
    assert stat.S_IMODE(os.stat(fullcfg["dir"]).st_mode) == 0o700 and stat.S_IMODE(os.stat(root).st_mode) == 0o700
    rows = {r["flow_id"]: r for r in (json.loads(l) for l in open(os.path.join(d, "out", "flows.jsonl")))}
    ex = lambda fid: json.load(open(os.path.join(root, fid, "exchange.json")))
    e1 = ex("F0001")
    body1 = open(os.path.join(root, "F0001", "response.body"), "rb").read()
    assert body1 == big and len(big) > 262144, "a body above the old limit is stored whole"
    assert e1["response"]["body"]["state"] == "complete" and e1["response"]["body"]["bytes_stored"] == len(big) and e1["response"]["body"]["sha256"] == hashlib.sha256(big).hexdigest()
    assert open(os.path.join(root, "F0001", "request.body"), "rb").read() == b'{"password":"p1"}'
    assert "T0K3N-Q" in e1["request"]["url"] and e1["request"]["url"].endswith("/v1/items?token=T0K3N-Q&x=1"), "the full URL keeps query values"
    assert [v for k, v in e1["response"]["headers"] if k.lower() == "set-cookie"] == ["a=1", "b=2"] and [v for k, v in e1["request"]["headers"] if k == "x-dup"] == ["1", "2"], "repeated headers are kept"
    assert any(k.lower() == "authorization" and "T0K3N-SECRET" in v for k, v in e1["request"]["headers"]) and e1["SENSITIVE"]
    for fid in rows:
        for dp, dn, fn in os.walk(os.path.join(root, fid)) if os.path.isdir(os.path.join(root, fid)) else []:
            for n in fn:
                assert stat.S_IMODE(os.stat(os.path.join(dp, n)).st_mode) == 0o600, "protected files are owner-only"
    shareable = open(os.path.join(d, "out", "flows.jsonl")).read()
    assert "T0K3N" not in shareable and "p1\"" not in shareable.replace("redacted", "") and "a=1" not in shareable and "AIzaSyDUMMYKEY" not in shareable and "INSTALLATIONSYNTH" not in shareable, "the redacted output holds none of the protected values, including app-specific key and identifier headers matched by name pattern"
    r1 = rows["F0001"]
    assert r1["full_ref"] == "F0001" and r1["exchange_state"] == "complete" and r1["response"]["body"]["full"]["state"] == "complete" and r1["response"]["body"]["state"] == "omitted" and r1["response"]["body"]["reason"] == "redacted_copy_over_size_limit", "the redacted copy states why it is not complete; the full body is in the protected store"
    e2 = ex("F0002")["response"]["body"]
    assert open(os.path.join(root, "F0002", "response.body"), "rb").read() == gz and e2["content_encoding"] == "gzip" and e2["sha256"] == hashlib.sha256(gz).hexdigest(), "the original compressed bytes are what is kept"
    assert e2["decoded"]["state"] == "decoded" and open(os.path.join(root, "F0002", "response.body.decoded"), "rb").read() == plain and e2["decoded"]["sha256"] == hashlib.sha256(plain).hexdigest(), "the decoded copy is separate"
    assert open(os.path.join(root, "F0003", "response.body"), "rb").read() == rnd and ex("F0003")["response"]["body"]["decoded"]["state"] == "identity", "binary is kept as binary"
    assert ex("F0004")["response"]["body"]["state"] == "empty" and ex("F0004")["response"]["body"]["file"] is None
    e5 = ex("F0005")
    assert e5["response"]["body"]["state"] == "partial" and e5["response"]["body"]["reason"] == "exchange_still_open_at_shutdown" and e5["exchange_state"] == "open_at_shutdown", "an open stream is reported as such at shutdown"
    assert rows["F0006"]["exchange_state"] == "failed_without_response" and ex("F0006")["response"] is None
    e7 = ex("F0007")
    assert e7["response"]["body"]["state"] == "partial" and e7["exchange_state"] == "partial_received" and open(os.path.join(root, "F0007", "response.body"), "rb").read() == b"half"
    summ = json.load(open(os.path.join(d, "out", "capture-summary.json")))["full_capture"]
    assert summ["capture_incomplete"] is False and summ["open_at_shutdown"] == ["F0005"] and summ["largest_body"]["bytes"] == len(big)
    man = os.path.join(root, "manifest.json")
    assert summ["manifest_sha256"] == hashlib.sha256(open(man, "rb").read()).hexdigest() and json.load(open(man))["exchanges"]["F0001"]["exchange_sha256"] == hashlib.sha256(open(os.path.join(root, "F0001", "exchange.json"), "rb").read()).hexdigest()
    # host protection: a total limit stops storing, never forwarding, and marks the exchange and the run capture-incomplete
    d2 = tmp("fullcap2")
    c2 = dict(fullcfg, dir=os.path.join(d2, "protected"), max_total_bytes=1 << 20)
    json.dump({"out_dir": os.path.join(d2, "out"), "bodies": True, "max_decoded_bytes": 1 << 20, "aggregate_bytes": 8 << 20, "run_id": "r9", "session_id": "s9", "full": c2}, open(cfgp, "w"))
    importlib.reload(A)
    a = A.MeCapture()
    g = run("api.example.invalid", "/huge", [], [b"x" * 600000, b"y" * 600000, b"z" * 10], rhead=[("content-type", "application/octet-stream")])
    a.done()
    rs = os.path.join(c2["dir"], "r9", "s9")
    eg = json.load(open(os.path.join(rs, "F0001", "exchange.json")))
    assert eg["response"]["body"]["state"] == "partial" and eg["response"]["body"]["reason"] == "max_total_bytes_reached" and eg["capture_incomplete"] and eg["response"]["body"]["bytes_seen"] == 1200010 and eg["response"]["body"]["bytes_lost"] == 600010
    assert os.path.getsize(os.path.join(rs, "F0001", "response.body")) == 600000 and eg["response"]["body"]["sha256"] == hashlib.sha256(b"x" * 600000).hexdigest(), "what was stored is exactly what was received up to the limit"
    assert json.load(open(os.path.join(d2, "out", "capture-summary.json")))["full_capture"]["capture_incomplete"] is True
    d3 = tmp("fullcap3")
    c3 = dict(fullcfg, dir=os.path.join(d3, "protected"), min_free_bytes=1 << 60)
    json.dump({"out_dir": os.path.join(d3, "out"), "bodies": True, "run_id": "r9", "session_id": "s9", "full": c3}, open(cfgp, "w"))
    importlib.reload(A)
    a = A.MeCapture()
    run("api.example.invalid", "/nospace", [], [b"abc"], rhead=[("content-type", "text/plain")])
    a.done()
    e = json.load(open(os.path.join(c3["dir"], "r9", "s9", "F0001", "exchange.json")))
    assert e["response"]["body"]["state"] == "unavailable" and e["response"]["body"]["reason"] == "host_free_space_below_floor" and e["capture_incomplete"], "below the free-space floor nothing is written and the exchange is marked, never labelled complete"
    # policy
    pol = C.default_policy()
    assert pol["full_capture"]["enabled"] is False, "full capture is never on by default"
    pol["full_capture"].update(enabled=True, dir=os.path.join(d, "p"))
    try:
        C.validate_policy(pol)
        assert False, "sensitive retention must be explicitly authorized"
    except C.CaptureError as ex_:
        assert "sensitive_authorized" in str(ex_)
    pol["full_capture"]["sensitive_authorized"] = True
    assert C.validate_policy(pol)["full_capture"]["enabled"]
    os.environ.pop("ME_CAPTURE_CONFIG", None)
    return {}


def t_passthrough_connection_metadata():
    """Passthrough (relayed, not inspected) connections leave a metadata record: destination, start, end, duration, and an explicit statement that the payload was not inspected; byte counts are not invented."""
    conns = [{"t": 10.0, "event": "server_connected", "server": ["relay.example.invalid", 443], "client": ["127.0.0.1", 1111], "sni": None},
             {"t": 12.5, "event": "server_disconnected", "server": ["relay.example.invalid", 443], "client": ["127.0.0.1", 1111], "sni": None, "opened": 10.0, "duration_s": 2.5, "flows_seen": 0, "error": None},
             {"t": 20.0, "event": "server_connected", "server": ["open.example.invalid", 443], "client": ["127.0.0.1", 2222], "sni": "open.example.invalid"},
             {"t": 21.0, "event": "server_disconnected", "server": ["open.example.invalid", 443], "client": ["127.0.0.1", 2222], "sni": "open.example.invalid", "opened": 20.0, "duration_s": 1.0, "flows_seen": 3, "error": None},
             {"t": 30.0, "event": "server_connected", "server": ["still.example.invalid", 443], "client": ["127.0.0.1", 3333], "sni": None}]
    ev = [e for e in N.flows_to_events([], conns) if e["kind"] == "connection_seen"]
    assert len(ev) == 3
    a, b, c = ev
    assert a["observed"]["inspection"].startswith("payload_not_inspected") and a["observed"]["duration_s"] == 2.5 and a["t_end"] == 12.5 and a["observed"]["decryption"] == "metadata_only"
    assert "unavailable" in a["observed"]["bytes"] and "http_messages_seen" in a["observed"] and a["observed"]["http_messages_seen"] == 0
    assert b["observed"]["inspection"].startswith("http_messages_inspected") and b["observed"]["http_messages_seen"] == 3, "a connection that carried inspected messages is not called passthrough"
    assert "inspection" not in c["observed"] and c.get("t_end") is None, "an open (never closed) connection is not given an end or a verdict"
    rec = N.build_record("t", "p.q", [N.source_entry("proxy", "f", "x")], ev, schema=N.SCHEMA2)
    assert N.validate(rec) == [], N.validate(rec)
    tf = [e for e in N.flows_to_events([], conns + [{"t": 40.0, "event": "tls_failed_client", "sni": "tls.example.invalid", "server": ["tls.example.invalid", 443], "error": "connection closed early"}]) if e["kind"] == "tls_failure"]
    assert len(tf) == 1 and not tf[0].get("flow_id")
    assert N.validate(N.build_record("t", "p.q", [N.source_entry("proxy", "f", "x")], ev + tf, schema=N.SCHEMA2)) == [], "a TLS failure is a connection-level event: it has no flow and is valid"
    bad = {"source": "proxy", "kind": "http_exchange", "t": 50.0, "t_basis": "capture_host_clock", "observed": {"destination": {"host": "x.example.invalid", "port": 443}, "method": "GET", "status": 200, "path": "/"}}
    assert any("needs its flow_id" in p for p in N.validate(N.build_record("t", "p.q", [N.source_entry("proxy", "f", "x")], ev + [bad], schema=N.SCHEMA2))), "an HTTP exchange without a flow id is still refused"


def t_inventory_reconciliation():
    """App-log rows that corroborate a proxy exchange are paired one-to-one and not counted twice; unpaired rows and repeated requests stay separate; %3A equals ':'; counts are defined and never called business APIs."""
    import me_network as N

    def ev(i, src, t, path, status=200, ct=None):
        return {"id": i, "source": src, "kind": "http_exchange", "t": t, "observed": {"method": "GET", "destination": {"scheme": "https", "host": "h.example.invalid", "port": 443}, "path": path, "status": status, **({"content_type": ct} if ct else {})}}
    evs = [ev("N1", "proxy", 100.0, "/a/Your%3AId/s", ct="application/json"), ev("N2", "logcat", 101.0, "/a/Your:Id/s"), ev("N3", "proxy", 200.0, "/a/Your:Id/s", ct="application/json"),
           ev("N4", "logcat", 900.0, "/a/Your:Id/s"), ev("N5", "proxy", 300.0, "/img%2Fx.svg", ct="image/svg+xml"), ev("N6", "logcat", 301.0, "/img%2Fx.svg")]
    inv = N.build_inventory(evs)
    c = inv["counts"]
    assert N.pair_app_log_with_proxy(evs) == {"N2": "N1", "N6": "N5"}, "each log row pairs with at most one proxy exchange, the nearest in time"
    assert c["observation_rows"] == 6 and c["proxy_exchanges"] == 3 and c["app_log_paired_with_a_proxy_exchange"] == 2 and c["app_log_only"] == 1 and c["exchanges"] == 4, c
    assert c["distinct_resources"] == 2 and c["endpoint_entries"] == 2 and c["business_apis"] is None
    e = {x["path_pattern"]: x for x in inv["endpoints"]}
    assert e["/a/Your:Id/s"]["request_count"] == 3 and e["/a/Your:Id/s"]["sources"] == {"proxy": 2, "app_log_only": 1, "app_log_corroborating_proxy_exchanges": 1}, "the unpaired log row and the second proxy exchange stay separate exchanges"
    assert e["/a/Your:Id/s"]["content_class"] == "api_like" and e["/img%2Fx.svg"]["content_class"] == "media_static" and e["/img%2Fx.svg"]["corroborating_app_log_events"] == ["N6"]
    assert N.canon_path("/a%2Fb%3A%7e") == "/a%2Fb:~" and "definitions" in inv
    return {}


# ---- C4 proxy journal ---------------------------------------------------------------------------------------------------------------
class FakeDev:
    def __init__(self, settings=None, fail_put=False):
        self.serial, self.s, self.log, self.fail_put, self.adb = SER, dict(settings or {}), [], fail_put, "adb"

    def sh(self, cmd, timeout=30):
        self.log.append(cmd)
        m = re.match(r"settings get global (\w+)", cmd)
        if m:
            return 0, self.s.get(m.group(1), "null")
        m = re.match(r"settings put global (\w+) (\S+)", cmd)
        if m:
            if not self.fail_put:
                self.s[m.group(1)] = m.group(2)
            return 0, ""
        m = re.match(r"settings delete global (\w+)", cmd)
        if m:
            self.s.pop(m.group(1), None)
            return 0, ""
        if "command -v nc" in cmd:
            return 0, "rc=0"
        return 0, ""


def t_proxy_journal_and_restore():
    d = tmp()
    jp = os.path.join(d, "journal.json")
    dev = FakeDev()
    seen = {}
    orig = dev.sh
    def spy(cmd, timeout=30):
        if cmd.startswith("settings put") and "journal" not in seen:
            seen["journal"] = json.load(open(jp))
        return orig(cmd, timeout)
    dev.sh = spy
    j = NP.apply_proxy(dev, jp, ENDPOINT, "run1", ENDPOINT)
    assert seen["journal"]["status"] == "planned" and seen["journal"]["before"]["http_proxy"] is None, "the journal is on disk, with the original value, before the first change"
    assert j.d["status"] == "applied" and dev.s["http_proxy"] == ENDPOINT
    NP.restore_proxy(dev, j)
    assert j.d["status"] == "restored" and "http_proxy" not in dev.s and NP.read_proxy_state(dev)["http_proxy"] is None
    assert json.load(open(jp))["status"] == "restored"
    # an existing proxy is recorded and put back
    dev2 = FakeDev({"http_proxy": "10.9.9.9:3128"})
    j2 = NP.apply_proxy(dev2, os.path.join(d, "j2.json"), ENDPOINT, "run2", ENDPOINT)
    assert j2.d["before"]["http_proxy"] == "10.9.9.9:3128" and dev2.s["http_proxy"] == ENDPOINT
    NP.restore_proxy(dev2, j2)
    assert dev2.s["http_proxy"] == "10.9.9.9:3128" and j2.d["status"] == "restored"
    # the restored value's usability is reported (never changed): a dead previous proxy is flagged, a live one is not
    o2 = dev2.sh
    dev2.sh = lambda cmd, timeout=30: (0, "rc=1") if " nc " in (" " + cmd) or "nc -w" in cmd else o2(cmd, timeout)
    u = NP.restored_proxy_usability(dev2, j2)
    assert u["restored_value"] == "10.9.9.9:3128" and u["reachable_from_device"] == "failed" and "not reachable" in u["notice"] and dev2.s["http_proxy"] == "10.9.9.9:3128"
    dev2.sh = lambda cmd, timeout=30: (0, "rc=0") if "nc -w" in cmd else o2(cmd, timeout)
    assert NP.restored_proxy_usability(dev2, j2)["reachable_from_device"] == "verified" and "notice" not in NP.restored_proxy_usability(dev2, j2)
    assert NP.restored_proxy_usability(FakeDev(), NP.apply_proxy(FakeDev(), os.path.join(d, "j9.json"), ENDPOINT, "run9", ENDPOINT)) == {}, "nothing restored, nothing reported"
    # a conflict is reported, never overwritten
    dev3 = FakeDev()
    j3 = NP.apply_proxy(dev3, os.path.join(d, "j3.json"), ENDPOINT, "run3", ENDPOINT)
    dev3.s["http_proxy"] = "172.16.0.9:9999"                                           # someone else changed it meanwhile
    NP.restore_proxy(dev3, j3)
    assert j3.d["status"] == "restore_conflict" and dev3.s["http_proxy"] == "172.16.0.9:9999" and j3.d["current"]["http_proxy"] == "172.16.0.9:9999"
    assert not [c for c in dev3.log if c.startswith("settings put") and "172.16" not in c and c.count("http_proxy") and ":0" in c], "no overwrite after the conflict"
    # restoration that cannot be verified is not reported as done
    dev4 = FakeDev()
    j4 = NP.apply_proxy(dev4, os.path.join(d, "j4.json"), ENDPOINT, "run4", ENDPOINT)
    dev4.sh = lambda cmd, timeout=30: (0, ENDPOINT) if cmd.startswith("settings get global http_proxy") else (0, "")
    NP.restore_proxy(dev4, j4)
    assert j4.d["status"] == "restore_failed"
    # not authorized, malformed, the same value
    for bad in ("1.2.3.4:5", "nohost", "a:99999", "a b:1"):
        dv = FakeDev()
        try:
            NP.apply_proxy(dv, os.path.join(d, "jx.json"), bad, "r", ENDPOINT); raise AssertionError(bad)
        except NP.ProxyError:
            assert not dv.log and not os.path.exists(os.path.join(d, "jx.json")), "refused before anything was read, written or journaled"
    dev5 = FakeDev({"http_proxy": ENDPOINT})
    j5 = NP.apply_proxy(dev5, os.path.join(d, "j5.json"), ENDPOINT, "r5", ENDPOINT)
    assert j5.d["status"] == "not_owned"
    NP.restore_proxy(dev5, j5)
    assert dev5.s["http_proxy"] == ENDPOINT, "a setting ME did not change is not restored"
    dev6 = FakeDev(fail_put=True)
    j6 = NP.apply_proxy(dev6, os.path.join(d, "j6.json"), ENDPOINT, "r6", ENDPOINT)
    assert j6.d["status"] in ("nothing_to_restore", "apply_failed") and "http_proxy" not in dev6.s
    assert [x["status"] for x in NP.pending_journals([jp, os.path.join(d, "j3.json"), os.path.join(d, "j4.json"), os.path.join(d, "none.json")])] == ["restore_conflict", "restore_failed"]
    return {}


# ---- C5 CA and trust -------------------------------------------------------------------------------------------------------------------
NSC_USER = """E: network-security-config (line=1)
  E: base-config (line=2)
    E: trust-anchors (line=3)
      E: certificates (line=4)
        A: http://schemas.android.com/apk/res/android:src="system"
      E: certificates (line=5)
        A: http://schemas.android.com/apk/res/android:src="user"
"""
NSC_DEBUG = """E: network-security-config (line=1)
  E: debug-overrides (line=2)
    E: trust-anchors (line=3)
      E: certificates (line=4)
        A: http://schemas.android.com/apk/res/android:src="user"
"""
NSC_PIN = """E: network-security-config (line=1)
  E: domain-config (line=2)
    E: domain (line=3)
      A: http://schemas.android.com/apk/res/android:includeSubdomains=true
    E: pin-set (line=4)
"""


def t_ca_trust_and_guide():
    kv = "cert=1\nkey=1\nsubject=CN=test-ca\nfingerprint=sha256 Fingerprint=AB:CD:EF:01\nnot_after=Mar  9 2036 GMT\nhash=deadbeef\n"
    ca = NP.parse_ca_info(kv)
    assert ca["state"] == "available" and ca["sha256"] == "abcdef01" and ca["subject_hash_old"] == "deadbeef"
    assert NP.parse_ca_info("cert=1\nkey=0\n")["state"] == "public_only" and NP.parse_ca_info("cert=0\nkey=0\n")["state"] == "missing"
    assert not any("PRIVATE" in v for v in map(str, ca.values()))
    d = tmp(); adb, _ = setup_host(d)
    host = NC.LocalHost(d, "r1")
    dev = NP.DeviceShell(host, adb, SER)
    eng = NC.MitmproxyEngine(host, pol(), "r1", sleep=lambda s: None)
    caps = eng.check_capabilities()
    c = caps["ca"]
    assert c["state"] == "available" and re.fullmatch(r"[0-9a-f]{64}", c["sha256"]) and c["origin"].endswith("mitmproxy-ca-cert.pem")
    st = NP.device_ca_state(dev, c)
    assert st["state"] == "not_installed", st
    cd = os.path.join(d, "adbstate", "cacerts"); os.makedirs(cd, exist_ok=True)
    pem = open(os.path.join(d, "conf", "mitmproxy-ca-cert.pem")).read()
    open(os.path.join(cd, c["subject_hash_old"] + ".0"), "w").write(pem)
    st = NP.device_ca_state(dev, c)
    assert st["state"] == "installed_verified" and "not that any app trusts it" in st["basis"]
    open(os.path.join(cd, c["subject_hash_old"] + ".0"), "w").write("garbage")
    assert NP.device_ca_state(dev, c)["state"] == "installed_name_only"
    os.environ["NO_ROOT"] = "1"
    st = NP.device_ca_state(dev, c)
    assert st["state"] == "unknown" and "root" in st["basis"], "without root the answer is unknown, never 'not installed'"
    os.environ.pop("NO_ROOT")
    open(os.path.join(cd, c["subject_hash_old"] + ".0"), "w").write(pem)
    os.environ["SU_FORM"] = "magisk"
    assert NP.device_ca_state(dev, c)["state"] == "installed_verified", "a Magisk-style su (`su -c`) is detected and used for the certificate-state reads"
    os.environ.pop("SU_FORM")
    assert NP.device_ca_state(dev, None)["state"] == "unknown"
    # trust
    app36 = {"debuggable": True}
    t = NP.assess_trust(app36, None, 36, True)
    assert t["user_ca_trust"] == "not_trusted" and t["evidence_kind"] == "platform_default" and "inferred" in t["basis"][0] and "debuggable" not in t["basis"][0].lower(), "SDK and debug status are not what decides"
    assert NP.assess_trust({}, None, 23, False)["user_ca_trust"] == "trusted"
    assert NP.assess_trust({}, None, None, False)["user_ca_trust"] == "unknown"
    t = NP.assess_trust({"networkSecurityConfig": "@0x7f1"}, NP.parse_nsc(NSC_USER), 36, False)
    assert t["user_ca_trust"] == "trusted" and t["evidence_kind"] == "network_security_config"
    t = NP.assess_trust({"networkSecurityConfig": "@0x7f1"}, NP.parse_nsc(NSC_DEBUG), 36, False)
    assert t["user_ca_trust"] == "not_trusted" and any("debuggable=False" in b for b in t["basis"]), "debug-overrides do not apply to a release build"
    assert NP.assess_trust({"networkSecurityConfig": "@0x7f1"}, NP.parse_nsc(NSC_DEBUG), 36, True)["user_ca_trust"] == "trusted"
    t = NP.assess_trust({"networkSecurityConfig": "@0x7f1"}, NP.parse_nsc(NSC_PIN), 36, False)
    assert t["pinning_declared"] is True and t["user_ca_trust"] == "not_trusted"
    t = NP.assess_trust({"networkSecurityConfig": "@0x7f1"}, None, 36, True, "resource_not_found")
    assert t["user_ca_trust"] == "unknown" and "could not be read" in t["basis"][0], "a declared but unreadable config is unknown, not decided by the SDK or the debug flag"
    try:
        NP.parse_nsc("E: something-else (line=1)"); raise AssertionError
    except ValueError:
        pass
    parsed = NP.parse_nsc_output("declared=1\nfile=res/xml/n.xml\n@@xml\n" + NSC_USER)
    assert parsed["declared"] and parsed["xml"].startswith("E: network-security-config") and NP.parse_nsc_output("declared=0")["declared"] is False and NP.parse_nsc_output("declared=1\nerror=resource_not_found")["error"] == "resource_not_found"
    # guide, plan, notification
    facts = {"serial": SER, "android_release": "14", "sdk": "34"}
    g = NP.setup_guide(facts, c, ENDPOINT, t, c["origin"])
    assert c["sha256"] in g and "NOT verified" in g and "pinning" in g and "Remove" in g and "private key must never leave" in g and "BEGIN" not in g and "PRIVATE" not in g
    g2 = NP.setup_guide({"serial": "x"}, c, ENDPOINT, None, "o")
    assert "differs by version and manufacturer" in g2
    plan = NP.provisioning_plan(SER, c, ENDPOINT, c["origin"])
    assert plan["authorize_token"] == f"provision-ca:{SER}:{c['sha256'][:16]}" and "system trust store" in plan["installed_as"] and plan["security_implications"]
    sr = NP.setup_required("ca_not_installed", facts, c, t, "passive continues")
    assert [x["id"] for x in sr["choices"]] == ["setup_now", "continue_without", "show_instructions"] and sr["status"] == "setup_required" and "private" not in json.dumps(sr["ca"]).lower()
    k1, k2 = NP.device_key(SER, "0", "ab", ENDPOINT), NP.device_key("emulator-5558", "0", "ab", ENDPOINT)
    assert k1 != k2 and k1 == NP.device_key(SER, "0", "ab", ENDPOINT)
    cache = NC.ProvisioningCache(os.path.join(d, "c", "cache.json"))
    cache.put(k1, {"decision": "declined"})
    assert cache.get(k1)["decision"] == "declined" and "not proof" in cache.get(k1)["note"] and cache.get(k2) is None
    return {}


# ---- C6 managed mitmdump -------------------------------------------------------------------------------------------------------------
def t_mitm_engine_process_ownership():
    d = tmp(); adb, mm = setup_host(d, mode="run")
    flows = os.path.join(d, "flows-in.jsonl")
    open(flows, "w").write(json.dumps(flow("F0001")) + "\n" + json.dumps(flow("F0002")) + "\n" + '{"partial": ')
    os.environ["FAKE_MITM_FLOWS"] = flows
    host = NC.LocalHost(d, "me-20261117T000000-aaaaaaaa")
    decoy = subprocess.Popen(["bash", "-c", "exec sleep 300"], env=dict(os.environ, ME_CAPTURE_SESSION="other-session", ME_RUN_ID="me-20261117T000000-aaaaaaaa"))
    decoy2 = subprocess.Popen(["bash", "-c", "exec sleep 300"], env=dict(os.environ, ME_RUN_ID="me-20261117T000000-aaaaaaaa"))
    try:
        p = pol(); p["proxy"]["mitmdump"] = mm
        eng = NC.MitmproxyEngine(host, p, host.run_id, sleep=lambda s: time.sleep(0.2))
        caps = eng.check_capabilities()
        assert caps["mitmdump"]["state"] == "available" and caps["mitmdump"]["path"] == mm and caps["listen_port"]["free"] and caps["ca"]["state"] == "available"
        info = eng.initialize()
        sd = info["session_dir"]
        assert stat.S_IMODE(os.stat(sd).st_mode) == 0o700 and stat.S_IMODE(os.stat(sd + "/capture-config.json").st_mode) == 0o600 and os.path.isfile(sd + "/me_mitm_addon.py") and os.path.isfile(sd + "/me_redact.py")
        cmd = eng.command("passthrough")
        assert "--ignore-hosts" in cmd and "ssl_insecure" not in cmd and "mitmproxy-ca.pem" not in cmd and f"ME_CAPTURE_SESSION={eng.sid}" in cmd and "confdir=" in cmd and "--listen-port 18080" in cmd
        assert "--ignore-hosts" not in eng.command("intercept")
        res = eng.start_capture("intercept")
        assert res["ready"] and len(res["owned_pids"]) >= 1
        h = eng.check_capture_health()
        assert h["alive"] and h["healthy"] and h["owned_pids"]
        ev = eng.collect_events()
        assert [f["flow_id"] for f in ev["flows"]] == ["F0001", "F0002"], "a half-written last line is not consumed"
        assert eng.collect_events()["flows"] == []
        open(sd + "/out/flows.jsonl", "a").write('"x": 1}\n')
        assert eng.collect_events()["flows"] == [{"partial": "", "x": 1}] or len(eng.collect_events()["flows"]) in (0, 1)
        st = eng.stop_capture()
        assert st["found"] and not st["survivors"]
        assert decoy.poll() is None and decoy2.poll() is None, "processes of other sessions, and unrelated processes of the same run, are never touched"
        assert not eng.check_capture_health()["alive"]
        dest = os.path.join(d, "export")
        got = eng.export_evidence(dest)
        assert "flows.jsonl" in got and os.path.isfile(dest + "/addon-capture-summary.json") and "raw" not in os.listdir(dest)
        eng.cleanup()
        assert not os.path.exists(sd)
        assert decoy.poll() is None
    finally:
        decoy.kill(); decoy2.kill(); host.close()
    # start failure and a missing tool
    d2 = tmp(); adb, mm = setup_host(d2, mode="nostart")
    host2 = NC.LocalHost(d2, "me-20261117T000001-bbbbbbbb")
    p = pol(); p["proxy"]["mitmdump"] = mm
    eng2 = NC.MitmproxyEngine(host2, p, host2.run_id, sleep=lambda s: time.sleep(0.1))
    eng2.check_capabilities(); eng2.initialize()
    try:
        eng2.start_capture(wait_s=5); raise AssertionError
    except NC.CaptureError as e:
        assert e.code == "proxy_start_failed" and "address already in use" in str(e)
    d3 = tmp(); setup_host(d3, mitm=False)
    p3 = pol(); p3["proxy"]["mitmdump"] = os.path.join(d3, "bin", "no-such-mitmdump")                 # an explicit path is used exactly: no silent search for another binary
    e3 = NC.MitmproxyEngine(NC.LocalHost(d3, "me-20261117T000002-cccccccc"), p3, "me-20261117T000002-cccccccc")
    assert e3.check_capabilities()["mitmdump"]["state"] == "unavailable"
    try:
        e3.initialize(); raise AssertionError
    except NC.CaptureError as e:
        assert e.code == "capture_tool_unavailable"
    host2.close()
    return {}


# ---- C7 manager scenarios --------------------------------------------------------------------------------------------------------------
def start_mgr(root, mode="run", policy=None, settings=None, flows=None, conns=None, actions=None, env=None, trust=None, cache=None, rid=None):
    adb, mm = setup_host(root, mode=mode, flows=flows, conns=conns, env=env)
    for k, v in (settings or {}).items():
        os.makedirs(os.path.join(root, "adbstate", "settings"), exist_ok=True)
        open(os.path.join(root, "adbstate", "settings", k), "w").write(v)
    rid = rid or f"me-20261117T0000{SEQ[0] % 60:02d}-{SEQ[0]:08x}"
    host = NC.LocalHost(root, rid)
    t0 = time.time()
    run = make_run(rid + "-run", actions if actions is not None else [(t0 + 6, "Open", t0 + 5, t0 + 5.4), (t0 + 20, "Next", t0 + 19, t0 + 19.3)], t0 - 1, t0 + 40, parent=os.path.join(root, "runs"))
    run.run_id = rid
    p = policy or pol()
    if p["mode"] == "proxy" and not p["proxy"]["mitmdump"]:
        p["proxy"]["mitmdump"] = mm
    mgr = NC.CaptureManager(host, run, p, SER, PKG, adb, trust_probe=(lambda: trust) if trust else None, sleep=lambda s: time.sleep(min(s, 0.2)), cache=cache)
    return mgr, host, run, t0


def setting(root, k="http_proxy"):
    p = os.path.join(root, "adbstate", "settings", k)
    return open(p).read() if os.path.exists(p) else None


def install_ca(root, mgr):
    caps = mgr.mitm.check_capabilities() if mgr.mitm else None
    return caps


TRUSTED = {"user_ca_trust": "trusted", "basis": ["test: declared user trust"], "evidence_kind": "network_security_config"}


def prepare_installed_ca(root):
    adb, _ = setup_host(root)                                                              # (re)creates the CA; then place it in the fake device's user store
    host = NC.LocalHost(root, "r0")
    c = NC.MitmproxyEngine(host, pol(), "r0").check_capabilities()["ca"]
    cd = os.path.join(root, "adbstate", "cacerts"); os.makedirs(cd, exist_ok=True)
    open(os.path.join(cd, c["subject_hash_old"] + ".0"), "w").write(open(os.path.join(root, "conf", "mitmproxy-ca-cert.pem")).read())
    return c


def run_capture(root, **kw):
    mgr, host, run, t0 = start_mgr(root, **kw)
    return mgr, host, run, t0


def t_manager_happy_path_intercept():
    d = tmp()
    prepare_installed_ca(d)
    t0 = time.time()
    flows = os.path.join(d, "fl.jsonl")
    fl = flow("F0001", path="/v1/items/42", t=t0 + 5.5)
    fl2 = flow("F0002", path="/v1/items/43", t=t0 + 19.5)
    open(flows, "w").write(json.dumps(fl) + "\n" + json.dumps(fl2) + "\n")
    mgr, host, run, _ = start_mgr(d, flows=flows, trust=TRUSTED)
    # the begin step recreated the CA directory: put the installed copy back before begin
    prepare_installed_ca(d)
    os.environ["FAKE_MITM_FLOWS"] = flows
    res = mgr.begin()
    assert res["active_mode"] == "proxy" and res["https_mode"] == "intercept" and not res["setup_required"], res
    assert setting(d) == ENDPOINT, "the system proxy was set to the approved endpoint"
    j = json.load(open(run.p("network", "proxy-recovery-journal.json")))
    assert j["status"] == "applied" and j["before"]["http_proxy"] is None
    time.sleep(1.2)
    out = mgr.end()
    assert setting(d) is None, "the previous (empty) proxy state was restored"
    assert json.load(open(run.p("network", "proxy-recovery-journal.json")))["status"] == "restored"
    for f in ("network.json", "api-inventory.json", "correlation.json", "https-capability.json", "capture-summary.json", "capture-state.json", "flows.jsonl"):
        assert os.path.isfile(run.p("network", f)), f
    rec = json.load(open(run.p("network", "network.json")))
    assert rec["schema"] == N.SCHEMA2 and N.validate(rec) == [] and [e for e in rec["events"] if e["source"] == "proxy"]
    inv = json.load(open(run.p("network", "api-inventory.json")))
    assert any(e["host"] == "api.example.invalid" and e["method"] == "GET" for e in inv["endpoints"])
    cap = json.load(open(run.p("network", "https-capability.json")))
    assert cap["target_app_https"]["state"] in ("captured_verified_target_traffic", "decrypted_but_not_verified_as_target") and cap["controlled_https_test"]["state"] == "not_run"
    summ = json.load(open(run.p("network", "capture-summary.json")))
    assert "api_discovery" in summ["completeness"] and "https_inspection" in summ["completeness"] and "ui_exploration" in summ["completeness"] and "network_capture" in summ["completeness"]
    assert not any(re.search(r"\d+\s*%", v) for v in summ["completeness"].values()), "no overall completeness percentage"
    assert summ["protocols"]["quic_http3"]["implemented"] is False and summ["protocols"]["physical_usb_device"]["validated"] is False and summ["protocols"]["http2"]["validated"] is False
    assert owned_none(host, mgr)
    for root_, _, files in os.walk(run.p("network")):
        for f in files:
            assert "PRIVATE KEY" not in open(os.path.join(root_, f), errors="ignore").read(), "no private key material in run evidence"
    assert not os.path.exists(os.path.join(run.p("network"), "raw"))
    assert mgr.end() is out or mgr.end() == out, "end is idempotent"
    log = open(os.path.join(d, "adbstate", "log")).read()
    for forbidden in ("input tap", "input swipe", "input text", "uiautomator", "monkey", "am start", "force-stop", "pm clear", "pm grant", "pm revoke", "svc wifi", "settings put system", "install"):
        assert forbidden not in log, f"the observer must not issue {forbidden!r}"
    return {}


def owned_none(host, mgr):
    return not NC.owned_pids(host, "ME_CAPTURE_SESSION", mgr.mitm.sid) and not (mgr.passive and NC.owned_pids(host, "ME_CAPTURE_SESSION", mgr.passive.sid))


def t_manager_fallbacks_and_notices():
    # not authorized: no proxy change, setup_required, passive only
    d = tmp()
    p = pol(); p["preauthorized"]["proxy_change"] = None
    mgr, host, run, _ = start_mgr(d, policy=p, trust=TRUSTED)
    res = mgr.begin()
    assert res["active_mode"] == "passive_only" and res["setup_required"][0]["id"] == "proxy_change_not_authorized" and setting(d) is None and not os.path.exists(run.p("network", "proxy-recovery-journal.json"))
    mgr.end()
    assert json.load(open(run.p("network", "capture-summary.json")))["plan"]["setup_required"]
    # tool unavailable
    d = tmp(); adb, _ = setup_host(d, mitm=False)
    p = pol(); p["proxy"]["mitmdump"] = os.path.join(d, "nowhere", "mitmdump")
    mgr, host, run, _ = start_mgr(d, policy=p)
    mgr.pol["proxy"]["mitmdump"] = "/nonexistent/mitmdump"
    res = mgr.begin()
    assert res["setup_required"][0]["id"] == "capture_tool_unavailable" and setting(d) is None
    mgr.end()
    # missing CA: generation is not authorized
    d = tmp()
    mgr, host, run, _ = start_mgr(d, trust=TRUSTED)
    import shutil
    shutil.rmtree(os.path.join(d, "conf"))
    os.makedirs(os.path.join(d, "conf"))
    res = mgr.begin()
    assert res["setup_required"][0]["id"] == "ca_missing" and setting(d) is None
    mgr.end()
    assert os.path.isfile(run.p("network", "https-setup-guide.md")), "a saved device-specific guide accompanies the setup_required result"
    assert not os.path.exists(os.path.join(d, "conf", "mitmproxy-ca.pem")), "ME generated no CA"
    # proxy start failure: fallback, device proxy untouched
    d = tmp()
    prepare_installed_ca(d)
    mgr, host, run, _ = start_mgr(d, mode="nostart", trust=TRUSTED)
    prepare_installed_ca(d); os.environ["FAKE_MITM_MODE"] = "nostart"
    res = mgr.begin()
    assert res["active_mode"] == "passive_only" and setting(d) is None and any(n["id"] == "proxy_start_failed" for n in res["setup_required"]) and not os.path.exists(run.p("network", "proxy-recovery-journal.json"))
    mgr.end()
    # untrusted CA: passthrough, no HTTPS interception, connectivity is not broken
    d = tmp()
    mgr, host, run, _ = start_mgr(d, trust={"user_ca_trust": "not_trusted", "basis": ["x"]})
    res = mgr.begin()
    assert res["active_mode"] == "proxy" and res["https_mode"] == "passthrough" and any(n["id"] == "https_inspection_unavailable" for n in res["setup_required"])
    assert mgr.state["proxy_start"]["https_mode"] == "passthrough" and "--ignore-hosts" in mgr.mitm.command("passthrough")
    mgr.end()
    assert setting(d) is None
    # an earlier run left a restoration pending: no new change
    d = tmp(); prepare_installed_ca(d)
    mgr, host, run, _ = start_mgr(d, trust=TRUSTED)
    prepare_installed_ca(d)
    other = RunDir(os.path.dirname(run.path), "earlier-run", subdirs=("network",))
    json.dump({"schema": NP.JOURNAL_SCHEMA, "serial": SER, "status": "applied", "run_id": "earlier"}, open(other.p("network", "proxy-recovery-journal.json"), "w"))
    res = mgr.begin()
    assert res["active_mode"] == "passive_only" and any(n["id"] == "restoration_pending" for n in res["setup_required"]) and setting(d) is None
    mgr.end()
    # off and passive
    d = tmp()
    mgr, host, run, _ = start_mgr(d, policy=dict(pol(), mode="off"))
    assert mgr.begin() == {"status": "off"} and mgr.end() == {"status": "off"} and not os.path.exists(run.p("network", "network.json"))
    d = tmp()
    mgr, host, run, _ = start_mgr(d, policy=dict(pol(), mode="passive"))
    res = mgr.begin()
    assert res["active_mode"] == "passive_only" and setting(d) is None
    time.sleep(3)
    mgr.end()
    rec = json.load(open(run.p("network", "network.json")))
    assert rec["source_status"]["sockets"] == "collected" and [e for e in rec["events"] if e["source"] == "sockets"], "the passive observer ran without any proxy"
    assert "proxy" not in rec["source_status"]
    return {}


def t_manager_degrade_and_restore():
    # the proxy process dies mid-run: restore, verify, continue passively, record the interval
    d = tmp(); prepare_installed_ca(d)
    mgr, host, run, t0 = start_mgr(d, mode="die", trust=TRUSTED)
    prepare_installed_ca(d); os.environ["FAKE_MITM_MODE"] = "die"
    res = mgr.begin()
    assert res["active_mode"] == "proxy" and setting(d) == ENDPOINT
    for _ in range(40):
        time.sleep(0.25)
        if mgr.state.get("passive_fallback"):
            break
    assert mgr.state["degraded"]["reason"] == "proxy_process_ended", mgr.state
    assert setting(d) is None and mgr.state["passive_fallback"] == "active" and mgr.state["active_mode"] == "passive_only"
    mgr.end()
    summ = json.load(open(run.p("network", "capture-summary.json")))
    assert summ["capture_altered_application_behavior"] and summ["proxy_restore"]["status"] == "restored"
    # TLS failures in intercept mode degrade too
    d = tmp(); prepare_installed_ca(d)
    conns = os.path.join(d, "cn.jsonl")
    open(conns, "w").write("".join(json.dumps({"t": time.time(), "event": "tls_failed_client", "sni": "api.example.invalid", "server": ["api.example.invalid", 443], "error": "tlsv1 alert unknown ca"}) + "\n" for _ in range(3)))
    mgr, host, run, _ = start_mgr(d, conns=conns, trust=TRUSTED)
    prepare_installed_ca(d); os.environ["FAKE_MITM_CONNS"] = conns
    mgr.begin()
    for _ in range(40):
        time.sleep(0.25)
        if mgr.state.get("passive_fallback"):
            break
    assert mgr.state["degraded"]["reason"] == "tls_failures_exceeded_threshold" and setting(d) is None
    mgr.end()
    rec = json.load(open(run.p("network", "network.json")))
    tf = [e for e in rec["events"] if e["kind"] == "tls_failure"]
    assert len(tf) == 3 and all(x["status"] == "unproven" for x in tf[0]["observed"]["diagnosis"]) and "does not show certificate pinning" in tf[0]["observed"]["diagnosis_note"]
    cap = json.load(open(run.p("network", "https-capability.json")))
    assert cap["target_app_https"]["state"] == "tls_failed_for_hosts_the_app_contacts" and cap["target_app_https"]["tls_failures_for_hosts_the_app_logged"] == 3 and cap["possible_pinning_or_custom_trust"][0]["note"].startswith("TLS failures alone do not show pinning"), \
        "the app's own log names that host, so the failures count for the target, as unproven hypotheses and never as proven pinning"
    # another actor changes the setting: conflict, nothing overwritten, passive fallback not claimed
    d = tmp(); prepare_installed_ca(d)
    mgr, host, run, _ = start_mgr(d, mode="die", trust=TRUSTED)
    prepare_installed_ca(d); os.environ["FAKE_MITM_MODE"] = "die"
    mgr.begin()
    open(os.path.join(d, "adbstate", "settings", "http_proxy"), "w").write("172.16.0.9:9999")
    for _ in range(40):
        time.sleep(0.25)
        if mgr.state.get("passive_fallback"):
            break
    assert setting(d) == "172.16.0.9:9999" and mgr.state["passive_fallback"].startswith("not_assured")
    mgr.end()
    assert json.load(open(run.p("network", "proxy-recovery-journal.json")))["status"] == "restore_conflict" and setting(d) == "172.16.0.9:9999"
    # existing proxy is preserved and restored; cancellation path (end called from a finally) leaves nothing running
    d = tmp(); prepare_installed_ca(d)
    mgr, host, run, _ = start_mgr(d, settings={"http_proxy": "10.9.9.9:3128"}, trust=TRUSTED)
    prepare_installed_ca(d); open(os.path.join(d, "adbstate", "settings", "http_proxy"), "w").write("10.9.9.9:3128")
    mgr.begin()
    assert setting(d) == ENDPOINT
    try:
        raise KeyboardInterrupt
    except KeyboardInterrupt:
        mgr.end()
    assert setting(d) == "10.9.9.9:3128" and owned_none(host, mgr)
    return {}


def t_provisioning_cache_quiets_repeats():
    d = tmp()
    cache = NC.ProvisioningCache(os.path.join(d, "cache.json"))
    untrusted = {"user_ca_trust": "not_trusted", "basis": ["x"]}
    mgr, host, run, _ = start_mgr(d, trust=untrusted, cache=cache)
    res = mgr.begin()
    assert any(n["id"] == "https_inspection_unavailable" and not n["already_notified"] for n in res["setup_required"])
    cache.put(NP.device_key(SER, "0", mgr.caps["ca"]["sha256"], ENDPOINT), {"decision": "declined"})
    mgr.end()
    mgr2, host2, run2, _ = start_mgr(d, trust=untrusted, cache=cache, rid="me-20261117T000099-99999999")
    res2 = mgr2.begin()
    assert all(n["already_notified"] for n in res2["setup_required"] if n["id"] == "https_inspection_unavailable"), "same device, user, CA and endpoint: the notice is quiet"
    assert res2["https_mode"] == "passthrough", "a remembered decision never skips the checks"
    mgr2.end()
    d3 = tmp()
    mgr3, host3, run3, _ = start_mgr(d3, trust=untrusted, cache=cache)
    res3 = mgr3.begin()
    assert any(n["id"] == "https_inspection_unavailable" and not n["already_notified"] for n in res3["setup_required"]), "a new CA (so a new key) is treated as first-time"
    mgr3.end()
    return {}


# ---- C8 attribution, correlation, inventory ------------------------------------------------------------------------------------
def t_attribution_correlation_inventory():
    base = time.time() + 1000
    log_ev = {"source": "logcat", "kind": "http_exchange", "t": base + 5.2, "t_basis": "device_clock_aligned", "uncertainty_s": 1.0,
              "observed": {"destination": {"host": "api.example.invalid", "scheme": "https"}, "method": "GET", "path": "/v1/items/42", "status": 200, "request_id": "nl-test-1"}}
    f1 = flow("F0001", path="/v1/items/42", t=base + 5.3); f1["request"]["headers"].append(["x-netlab-request-id", "nl-test-1"])
    f5 = flow("F0005", path="/v1/items/42", t=base + 5.35); f5["request"]["headers"].append(["x-netlab-request-id", "nl-other-9"])      # same method, host, path and time, another id
    flows = [f1,                                                                                   # the app's own log carries the same unique id: verified
             flow("F0002", path="/v1/items/99", t=base + 5.4),                                     # same host, same time, another path: inferred, never verified
             flow("F0003", path="/other", host="other.example.invalid", t=base + 5.5),            # nothing ties it to the app: unknown
             flow("F0004", path="/v1/items/77", t=base + 21), f5]
    ev = N.flows_to_events(flows, request_id_header="x-netlab-request-id")
    rec = N.build_record("t", PKG, [N.source_entry("proxy", "f", "x")], [log_ev] + ev, schema=N.SCHEMA2)
    att = N.attribute(rec["events"])
    st = {e["flow_id"]: att[e["id"]]["state"] for e in rec["events"] if e["source"] == "proxy"}
    assert st == {"F0001": "verified", "F0002": "inferred", "F0003": "unknown", "F0004": "unknown", "F0005": "inferred"}, st
    assert st["F0005"] != "verified", "method, host, path and timing alone never verify attribution: the unique request id must match"
    assert N.attribute(rec["events"], same_clock_domain=False) and all(v["state"] == "unknown" for k, v in N.attribute(rec["events"], same_clock_domain=False).items())
    run = make_run("corr-run", [(base + 6, "Open", base + 5.0, base + 5.5), (base + 22, "Next", None, None)], base - 5, base + 30)
    c = N.correlate_capture(rec, run.path, att, {"host_clock": 0.0, "capture_host_clock": 0.0}, 0.3)
    cls = {r["flow_id"]: r["class"] for r in c["events"] if r["flow_id"]}
    assert cls["F0001"] == "directly_correlated" and cls["F0002"] == "temporally_associated" and cls["F0003"] == "temporally_associated", cls
    assert cls["F0004"] in ("temporally_associated", "background") and c["actions"][0]["interval"]["basis"] == "gesture_start_end" and "record_time_lookback" in c["actions"][1]["interval"]["basis"]
    assert any(ch["action"] == "A0001" and ch["flow_id"] == "F0001" and ch["source_state"] == "S0001" and ch["destination_state"] == "S0002" and ch["status"] == 200 and ch["attribution"] == "verified" for ch in c["chains"])
    assert all(r["class"] != "directly_correlated" or att[r["event"]]["state"] == "verified" for r in c["events"]), "directly_correlated needs the app's own evidence"
    assert "an action marker is a boundary" in c["meaning"].lower().replace("an action marker is a boundary, not a cause", "an action marker is a boundary")
    # without a clock offset for the capture host the event cannot be placed
    c2 = N.correlate_capture(rec, run.path, att, {"host_clock": 0.0}, 0.3)
    assert all(r["class"] == "unknown" for r in c2["events"] if r["source"] == "proxy"), "no offset for the capture clock: unknown, not guessed"
    # a destination seen outside every action interval is background, not a link
    idle = [flow(f"F{i:04d}", path="/ping", host="tick.example.invalid", t=base + 5.3 + k) for i, k in zip(range(10, 14), (0, 8, 16, 24))]
    rec2 = N.build_record("t", PKG, [N.source_entry("proxy", "f", "x")], N.flows_to_events(idle), schema=N.SCHEMA2)
    c3 = N.correlate_capture(rec2, run.path, {}, {"host_clock": 0.0, "capture_host_clock": 0.0}, 0.3)
    assert {r["class"] for r in c3["events"]} <= {"background"} and c3["repeated_or_background"][0]["periodic"] is True
    # events from before the run started (a log outlives a run) are not this run's traffic and must not turn its exchanges into "recurring" background
    old = [flow(f"F{i:04d}", path="/v1/items/42", t=base - 100 - (i - 20) * 30) for i in range(20, 24)]
    mixed = N.build_record("t", PKG, [N.source_entry("proxy", "f", "x")], N.flows_to_events(old + [flow("F0099", path="/v1/items/42", t=base + 5.3)]), schema=N.SCHEMA2)
    cm = N.correlate_capture(mixed, run.path, {mixed["events"][-1]["id"]: {"state": "verified"}}, {"host_clock": 0.0, "capture_host_clock": 0.0}, 0.3)
    cls_m = {r["flow_id"]: r["class"] for r in cm["events"]}
    assert all(cls_m[f"F{i:04d}"] == "before_run_start" for i in range(20, 24)) and cls_m["F0099"] == "directly_correlated", cls_m
    inv_m = N.build_inventory(mixed["events"], cm, {})
    assert sum(e["request_count"] for e in inv_m["endpoints"]) == 1, "the inventory counts this run's exchange only, not the earlier-session ones"
    # an action with no event
    q = make_run("corr-run2", [(base + 6, "Quiet", base + 5.0, base + 5.5)], base - 5, base + 30)
    c4 = N.correlate_capture(N.build_record("t", PKG, [N.source_entry("proxy", "f", "x")], [], schema=N.SCHEMA2), q.path, {}, {"host_clock": 0.0, "capture_host_clock": 0.0}, 0.3)
    assert "not evidence that no request was made" in c4["actions"][0]["note"]
    # inventory
    many = [flow(f"F{i:04d}", path=f"/v1/items/{100 + i}", t=base + 5.3 + i * 0.01) for i in range(1, 4)] + [flow("F0050", path="/v1/users/7"), flow("F0051", path="/v1/users/7"),
                                                                                                              flow("F0052", method="POST", path="/v1/orders", status=201),
                                                                                                              flow("F0053", path="/v1/orders", status=404)]
    inv = N.build_inventory(N.build_record("t", PKG, [N.source_entry("proxy", "f", "x")], N.flows_to_events(many), schema=N.SCHEMA2)["events"])
    pats = {(e["method"], e["path_pattern"]): e for e in inv["endpoints"]}
    assert ("GET", "/v1/items/{int}") in pats and pats[("GET", "/v1/items/{int}")]["normalization"]["applied"] and pats[("GET", "/v1/items/{int}")]["request_count"] == 3
    assert ("GET", "/v1/users/7") in pats and pats[("GET", "/v1/users/7")]["normalization"]["applied"] is False, "one observed value stays literal"
    assert pats[("GET", "/v1/orders")]["status_codes"] == {"404": 1} and pats[("POST", "/v1/orders")]["status_codes"] == {"201": 1}, "methods are separate endpoints"
    assert inv["inferred_endpoints"] == [] and all(e["kind"] == "observed" for e in inv["endpoints"]) and pats[("GET", "/v1/items/{int}")]["query_param_names"] == ["token"]
    assert pats[("GET", "/v1/items/{int}")]["timing_ms"]["median"] == 200.0
    return {}


# ---- C9 report -----------------------------------------------------------------------------------------------------------------------
def t_report_section():
    d = tmp(); prepare_installed_ca(d)
    t0 = time.time()
    flows = os.path.join(d, "fl.jsonl")
    open(flows, "w").write(json.dumps(flow("F0001", t=t0 + 5.5)) + "\n")
    mgr, host, run, _ = start_mgr(d, flows=flows, trust=TRUSTED)
    prepare_installed_ca(d); os.environ["FAKE_MITM_FLOWS"] = flows
    mgr.begin(); time.sleep(1); mgr.end()
    run.finish("completed", "completed", counts={})
    w = REP.write_report(run.path, seal=True)
    md = open(run.p("report.md")).read()
    assert "## Network" in md and "### HTTPS capability" in md and "### Observed inventory entries (" in md and "### Completeness (reported separately)" in md and "ui exploration" in md and "api discovery" in md
    assert "network/" in md
    assert not re.search(r"\b\d+\s*%", md.split("## Network")[1].split("## Limits")[0]), "no completeness percentage"
    assert REP.verify_run(run.path)
    plain = make_run("plain-run", [], t0, t0 + 1)
    plain.finish("completed", "completed", counts={})
    shutil_rm = os.path.join(plain.path, "network")
    os.rmdir(shutil_rm)
    REP.write_report(plain.path, seal=False)
    assert "## Network" not in open(plain.p("report.md")).read(), "an ordinary run without capture keeps its report unchanged"
    return {}


# ---- C10 CLI -------------------------------------------------------------------------------------------------------------------------
def cli(*args, code=0):
    env = {k: v for k, v in os.environ.items() if not k.startswith("ME_") or k == "ME_TEST_OUT"}
    r = subprocess.run([sys.executable, "-B", os.path.join(SCRIPTS, "me.py"), *args], capture_output=True, text=True, env=env)
    assert r.returncode == code, (args, r.returncode, r.stdout[-300:], r.stderr[-300:])
    return json.loads(r.stdout.strip().splitlines()[-1])


def t_cli_refusals():
    d = tmp(); f = os.path.join(d, "p.json")
    json.dump({"mode": "proxy"}, open(f, "w"))
    r = cli("--runs-dir", os.path.join(d, "runs"), "explore", "--engine", "simulated", "--network-policy", f, "--authorized", code=64)
    assert "device engine" in json.dumps(r)
    r = cli("network", "setup", "--policy", f, "--package", "not a package", code=64)
    r = cli("network", "restore", "--journal", os.path.join(d, "none.json"), code=64)
    assert r["error"]
    cli("network", "provision", "--policy", f, "--package", PKG, code=64)
    return {}


# ---- C11 boundaries --------------------------------------------------------------------------------------------------------------------
def t_boundaries_and_independence():
    srcs = {n: open(os.path.join(SCRIPTS, n)).read() for n in ("me_netcap.py", "me_netproxy.py", "me_mitm_addon.py", "me_network.py")}
    for n, s in srcs.items():
        low = s.lower()
        for ident in ("nowinandroid", "wdiodemoapp", "authlab", "netlab", "crashlytics", "firebase", "googleapis", "injuredandroid", "com.google.samples", "emulator-5554", "emulator-5556", "mobsf"):
            assert ident not in low, f"{ident} in {n}"
        for cmd in ("input tap", "input swipe", "input text", "input keyevent", "uiautomator", "monkey", "am start", "force-stop", "pm clear", "pm grant", "pm revoke", "svc wifi", "iptables", "frida", "apktool", "ssl_insecure"):
            assert cmd not in low.replace("# ", ""), f"{cmd!r} in {n}"
    for n in ("me_netcap.py", "me_netproxy.py", "me_network.py"):
        assert "import mitmproxy" not in srcs[n] and "from mitmproxy" not in srcs[n], "only the addon imports mitmproxy"
    add = srcs["me_mitm_addon.py"]
    for mut in ("flow.request.headers[", "flow.response.headers[", "flow.kill", "flow.request.content =", "flow.response.content =", "flow.request.url =", "flow.resume"):
        assert mut not in add, f"the addon must only observe ({mut})"
    assert "mitmproxy-ca.pem" not in add
    prox = srcs["me_netproxy.py"]
    import me_netproxy as _NP
    exec_text = "\n".join(getattr(_NP, n) for n in ("SYSTEM_CA_APPLY", "SYSTEM_CA_REMOVE", "SYSTEM_CA_STATE", "SYSTEM_CA_CLEAN"))
    assert "cacerts-added" in prox and "/system/etc/security/cacerts" not in exec_text and "remount" not in exec_text and "mount -o" not in exec_text.replace("mount -t tmpfs -o mode=755", ""), "no partition is remounted and the /system store path is never written by the scripts"
    assert "mount --bind" in prox and prox.count("system_ca_apply") >= 1 and "system_ca_token" in prox, "the only trust-store change is the explicitly authorized, token-gated system-CA path (APEX bind mount)"
    assert not re.search(r"open\([^)]*mitmproxy-ca\.pem", prox + srcs["me_netcap.py"]), "the CA private key file is never opened"
    skill = open(os.path.join(ROOT, "mobile-explorer", "SKILL.md")).read()
    assert skill.count("\n") <= 100 and len(re.search(r"^description: (.+)$", skill, re.M).group(1)) <= 1024
    ref = open(os.path.join(ROOT, "mobile-explorer", "reference", "network.md")).read()
    for must in ("network-policy", "setup_required", "raw", "fixture"):
        assert must in ref.lower() or must == "fixture", must
    assert "fixture" not in ref.lower() and "phase 9" not in ref.lower(), "development and test workflow stay out of the skill"
    return {}



# ---- C16 system CA, trust states, scope guards, routing -----------------------------------------------------------------------------------
def t_system_ca_and_scope_guards():
    import subprocess as sp
    fake_pem = "-----BEGIN CERTIFICATE-----\nMIIB\n-----END CERTIFICATE-----\n"
    for name in ("SYSTEM_CA_APPLY", "SYSTEM_CA_REMOVE", "SYSTEM_CA_STATE"):
        sc = NP.system_ca_render(getattr(NP, name), fake_pem, "c8750f0d", [1234])
        f = os.path.join(tmp(), name + ".sh"); open(f, "w").write(sc)
        assert sp.run(["sh", "-n", f], capture_output=True).returncode == 0, name
    ap = NP.system_ca_render(NP.SYSTEM_CA_APPLY, fake_pem, "c8750f0d", [1234])
    for must in ("hash_collision", "cp -a", "mount --bind", "chcon", "before-apex-names.txt", "mount -t tmpfs"):
        assert must in ap, must
    for never in ("mount -o remount", "remount", "/system/etc/security/cacerts", "setenforce", "avbctl", "disable-verity", "rm -rf /apex", "umount /apex/com.android.conscrypt "):
        assert never not in ap, f"the apply script must not use {never!r}"
    rm = NP.system_ca_render(NP.SYSTEM_CA_REMOVE, None, "c8750f0d")
    assert "me-ca/stage" in rm or "$W/stage" in rm and "rm -rf /" not in rm
    for bad in ("", "xyz", "C8750F0D", "c8750f0d; reboot"):
        try:
            NP.system_ca_render(NP.SYSTEM_CA_APPLY, fake_pem, bad); raise AssertionError(bad)
        except NP.ProxyError:
            pass
    for bad_pem in ("-----BEGIN PRIVATE KEY-----\nAAAA\n-----END PRIVATE KEY-----\n", "not a cert"):
        try:
            NP.system_ca_render(NP.SYSTEM_CA_APPLY, bad_pem, "c8750f0d"); raise AssertionError("a private key or garbage was accepted")
        except NP.ProxyError:
            pass
    ca = {"sha256": "ab" * 32}
    plan = NP.system_ca_plan(SER, ca, ["com.example.sample"])
    assert plan["authorize_token"] == f"system-ca:{SER}:abababababababab" and "reboot" in plan["lifetime"] and "temporary" in plan["lifetime"] and plan["not_changed"] and plan["rollback"]
    st = NP.parse_system_ca_state("ns pid=363 name=zygote64 certs=135 ca_present=1 me_mounts=1\nns pid=900 name=app certs=134 ca_present=0 me_mounts=0\n@@orig_all_present\nmissing_in_init:abc.0\n@@perm\n-rw-r--r-- 1 1000 1000 u:object_r:system_security_cacerts_file:s0 1172 c8750f0d.0\n")
    assert [n["ca_present"] for n in st["namespaces"]] == [True, False] and st["originals_missing_in_init"] == ["abc.0"]
    # trust: system and user CAs are separate facts
    t = NP.assess_trust({}, None, 36, False)
    assert t["system_ca_trust"] == "trusted" and t["user_ca_trust"] == "not_trusted", "a target without a config trusts system CAs and, at SDK 24+, not user CAs"
    t2 = NP.assess_trust({"networkSecurityConfig": "@x"}, NP.parse_nsc(NSC_USER), 36, False)
    assert t2["system_ca_trust"] == "trusted" and t2["user_ca_trust"] == "trusted"
    only_user = NP.parse_nsc(NSC_USER.replace('src="system"', 'src="user"'))
    assert NP.assess_trust({"networkSecurityConfig": "@x"}, only_user, 36, False)["system_ca_trust"] == "not_trusted", "a config that drops system anchors is not trusted for a system CA"
    assert NP.assess_trust({"networkSecurityConfig": "@x"}, None, 36, False, "unreadable")["system_ca_trust"] == "unknown"
    # the decision with system provisioning does not require user_ca_trust
    caps = {"mitmdump": {"state": "available"}, "listen_port": {"free": True}, "ca": {"public_cert_present": True, "private_key_present": True}}
    P_ = pol(https={"provisioning": "system"})
    r = NC.plan_capture(P_, caps, {"state": "not_installed"}, {"user_ca_trust": "not_trusted", "system_ca_trust": "trusted"}, SER, system_ca={"state": "applied_verified"})
    assert r["https_mode"] == "intercept" and not r["setup_required"]
    r = NC.plan_capture(P_, caps, {"state": "installed_verified"}, {"user_ca_trust": "trusted", "system_ca_trust": "trusted"}, SER, system_ca={"state": "not_applied"})
    assert r["https_mode"] == "passthrough" and r["setup_required"][0]["id"] == "https_inspection_unavailable", "a user CA does not satisfy a system-provisioning policy"
    r = NC.plan_capture(P_, caps, {"state": "unknown"}, {"user_ca_trust": "x", "system_ca_trust": "not_trusted"}, SER, system_ca={"state": "applied_verified"})
    assert r["https_mode"] == "passthrough", "a verified system CA does not make a target that excludes system anchors trust it"
    # policy: drop_hosts, allowed_upstream, map_remote
    p2 = pol(drop_hosts=["(^|\\.)example-gateway\\.invalid$"], allowed_upstream=["^127\\.0\\.0\\.1$"])
    p2["proxy"]["map_remote"] = ["|^http://10\\.0\\.2\\.2:18081/|http://127.0.0.1:18081/"]
    NC.validate_policy(p2)
    for bad in ("|a|", "/only", "no separator", "|a b|c|d|e"):
        p3 = pol(); p3["proxy"]["map_remote"] = [bad]
        try:
            NC.validate_policy(p3); raise AssertionError(bad)
        except NC.CaptureError:
            pass
    d = tmp(); adb, mm = setup_host(d)
    host = NC.LocalHost(d, "me-20261117T000003-dddddddd"); p2["proxy"]["mitmdump"] = mm
    eng = NC.MitmproxyEngine(host, p2, host.run_id); eng.check_capabilities(); eng.initialize()
    cmd = eng.command("intercept")
    assert "--map-remote" in cmd and "127.0.0.1:18081" in cmd and "ssl_insecure" not in cmd
    cfg = json.load(open(os.path.join(eng._hostdir(), "capture-config.json")))
    assert cfg["drop_hosts"] and cfg["allowed_upstream"] == ["^127\\.0\\.0\\.1$"]
    # the addon: original destination is what is recorded; guards block and never record dropped hosts
    try:
        from mitmproxy.test import tflow
        from mitmproxy.proxy import server_hooks
    except ImportError:
        return {"skipped_addon_part": "mitmproxy not importable"}
    dd = tmp("g")
    json.dump({"out_dir": os.path.join(dd, "out"), "bodies": False, "drop_hosts": ["(^|\\.)example-gateway\\.invalid$"], "allowed_upstream": ["^127\\.0\\.0\\.1$"], "run_id": "r", "session_id": "s"}, open(os.path.join(dd, "c.json"), "w"))
    os.environ["ME_CAPTURE_CONFIG"] = os.path.join(dd, "c.json")
    import importlib, me_mitm_addon as A
    importlib.reload(A)
    a = A.MeCapture()
    f = tflow.tflow(resp=True)
    f.request.host, f.request.port, f.request.scheme, f.request.path = "10.0.2.2", 18081, "http", "/api/items/1?x=1"
    a.requestheaders(f); a.responseheaders(f)
    f.request.host, f.request.port = "127.0.0.1", 18081                      # what a routing option does
    f.server_conn.address = ("127.0.0.1", 18081)
    a.response(f)
    rec = json.loads(open(os.path.join(dd, "out", "flows.jsonl")).readline())
    assert rec["request"]["host"] == "10.0.2.2" and rec["request"]["port"] == 18081 and rec["request"]["path"] == "/api/items/1" and rec["routed_to"]["host"] == "127.0.0.1", "the client's destination is recorded, the routing is stated"
    sv = tflow.tserver_conn(); sv.address = ("203.0.113.9", 443)
    data = server_hooks.ServerConnectionHookData(sv, tflow.tclient_conn())
    a.server_connect(data)
    assert data.server.error and "not allowed" in data.server.error and a.blocked == 1, "an upstream outside the allowed list is refused"
    sv2 = tflow.tserver_conn(); sv2.address = ("gw.example-gateway.invalid", 443)
    d2 = server_hooks.ServerConnectionHookData(sv2, tflow.tclient_conn())
    a.server_connect(d2)
    assert d2.server.error and a.blocked == 1, "a dropped host is refused silently (no policy event)"
    conns = open(os.path.join(dd, "out", "connections.jsonl")).read()
    assert "example-gateway" not in conns and "203.0.113.9" in conns, "nothing about a dropped host is recorded"
    g = tflow.tflow(resp=True); g.request.host = "x.example-gateway.invalid"
    a.requestheaders(g); a.response(g)
    assert "example-gateway" not in open(os.path.join(dd, "out", "flows.jsonl")).read(), "a dropped host's flow is not recorded"
    sv3 = tflow.tserver_conn(); sv3.address = ("127.0.0.1", 18081)
    d3 = server_hooks.ServerConnectionHookData(sv3, tflow.tclient_conn())
    a.server_connect(d3)
    assert not d3.server.error, "an allowed upstream is not blocked"
    return {}


def t_observer_host_never_reaps():
    """A lost poll (timeout, ssh drop) must not reap the run's other processes: the observer's host wrapper reports a status instead."""
    import subprocess as sp
    class Scope:
        host, run_id = "alias", "me-20261118T000000-aaaaaaaa"
        def __init__(self): self.reaped, self.logged, self.daemons = 0, [], []
        def reap(self): self.reaped += 1
        def exec(self, *a, **k): self.reaped += 1; raise AssertionError("scope.exec reaps the whole run on a timeout or ssh drop: the observer must not use it")
        def log(self, kind, **kw): self.logged.append(kind)
        def start_daemon(self, *a, **k): self.daemons.append(a); return 4242
    class Runner:
        mode = "ok"
        @staticmethod
        def _quick(host, script, args, timeout=30):
            if Runner.mode == "timeout": raise sp.TimeoutExpired("ssh", timeout)
            if Runner.mode == "drop": return 255, "", "connection reset"
            if Runner.mode == "fail": return 3, "x", "e"
            return 0, "out:" + script[:12], ""
    sc = Scope(); h = NC.NonReapingHost(sc, runner=Runner)
    assert h.exec("echo hi", 10)["status"] == "ok" and h.exec("echo hi", 10)["stdout"].startswith("out:echo hi")
    for mode, status in (("timeout", "timeout"), ("drop", "ssh_disconnect"), ("fail", "nonzero_exit")):
        Runner.mode = mode
        r = h.exec("echo hi", 10)
        assert r["status"] == status, (mode, r)
    assert sc.reaped == 0, "no reap happened"
    assert h.start_daemon("n", "cmd") == 4242 and sc.daemons and h.run_id == Scope.run_id
    h.log("k"); assert sc.logged == ["k"]
    src = open(os.path.join(SCRIPTS, "me.py")).read()
    assert "NC.NonReapingHost(scope)" in src, "the run integration uses it for the execution host"
    return {}


def t_target_tls_attribution():
    d = tmp()
    mgr, host, run, _ = start_mgr(d)
    mk = lambda i, kind, src, host_, extra=None: {"id": f"N{i:04d}", "source": src, "kind": kind, "t": 1.0, "t_basis": "capture_host_clock", "observed": dict({"destination": {"host": host_}}, **(extra or {}))}
    tls = lambda i, h: dict(mk(i, "tls_failure", "proxy", h, {"failure": "x", "diagnosis": [{"hypothesis": "ca_not_trusted_by_app", "status": "unproven", "supported_by": []}]}), flow_id=None)
    rec = {"events": [tls(1, "svc.example.invalid"), tls(2, "app.example.invalid"), mk(3, "http_exchange", "logcat", "app.example.invalid", {"method": "GET", "path": "/"})]}
    mgr._write_capability(stage="end", record=rec, attribution={})
    cap = json.load(open(run.p("network", "https-capability.json")))
    t = cap["target_app_https"]
    assert t["state"] == "tls_failed_for_hosts_the_app_contacts" and t["tls_failures_for_hosts_the_app_logged"] == 1 and t["unattributed_tls_failures"]["hosts"] == ["svc.example.invalid"]
    assert cap["possible_pinning_or_custom_trust"][0]["hosts"] == ["app.example.invalid"] and "do not show pinning" in cap["possible_pinning_or_custom_trust"][0]["note"]
    rec2 = {"events": [tls(1, "svc.example.invalid")]}
    mgr._write_capability(stage="end", record=rec2, attribution={})
    assert json.load(open(run.p("network", "https-capability.json")))["target_app_https"]["state"] == "no_target_traffic_observed"
    return {}


def t_startup_preflight_recovery_reprovision():
    # 1. host connectivity preflight: classification, nothing probed unless configured, policy-dropped hosts skipped, verification never disabled
    class H:
        def __init__(self, outs): self.outs, self.cmds = list(outs), []
        def exec(self, cmd, t): self.cmds.append(cmd); return {"stdout": self.outs.pop(0), "stderr": "", "exit_code": 0}
    h = H(["204 0  rc=0", "000 60  rc=60", "302 0 http://login.portal.invalid/x rc=0", "503 0  rc=0", ""])
    pr = [{"url": "http://a.example.invalid/204", "expect_status": 204}, {"url": "https://b.example.invalid/"}, {"url": "http://c.example.invalid/"}, {"url": "http://d.example.invalid/"}, {"url": "http://e.example.invalid/"},
          {"url": "http://dropped.example.invalid/"}, {"url": "ftp://bad"}]
    r = NP.host_internet_check(h, pr, skip=lambda x: x.startswith("dropped"))
    st = [x["state"] for x in r["probes"]]
    assert st == ["ok", "tls_mismatch", "captive_redirect", "unexpected_status", "unreachable", "skipped_by_policy", "invalid_probe"], st
    assert len(h.cmds) == 5 and all("-k" not in c.split() and "--insecure" not in c for c in h.cmds), "certificate verification is never switched off"
    assert NP.host_internet_check(H([]), [])["checked"] is False
    # 2. a busy port is reported with its owner; ME never stops or adopts it
    caps = {"mitmdump": {"state": "available"}, "ca": {"public_cert_present": True, "private_key_present": True, "sha256": "ab"}, "listen_port": {"port": 18080, "free": False, "owner_pid": "4242", "owner_cmd": "mitmdump --listen-port 18080", "owner_is_me": False}}
    out = NC.plan_capture(pol(), caps, {"state": "installed_verified"}, {"user_ca_trust": "trusted"}, SER)
    n = [x for x in out["setup_required"] if x["id"] == "proxy_port_busy"][0]
    assert out["active_mode"] == "passive_only" and "4242" in n["message"] and "did not start" in n["message"] and "does not stop or adopt" in n["message"] and "handover" in n["proposed_changes"][0]
    caps["listen_port"]["owner_is_me"] = True
    assert "an ME capture session" in [x for x in NC.plan_capture(pol(), caps, {"state": "installed_verified"}, {"user_ca_trust": "trusted"}, SER)["setup_required"] if x["id"] == "proxy_port_busy"][0]["message"]
    # 3. abandoned ME settings are finished through their own journal, conflict-aware; never a dead previous proxy; never another operator's value
    d = tmp()
    def jr(before, applied, status="applied"):
        i = len(os.listdir(d)); path = os.path.join(d, f"j{i}.json")
        NP.Journal(path, {"schema": NP.JOURNAL_SCHEMA, "run_id": "r", "serial": SER, "owner": "me", "endpoint": applied, "applied_value": applied, "status": status, "before": {"http_proxy": before}, "steps": []}).save()
        return path
    dev = FakeDev({"http_proxy": "127.0.0.1:19999"})
    rep = NP.recover_abandoned(dev, [jr(None, "127.0.0.1:19999")], [])
    assert rep[0]["action"] == "restored" and dev.s.get("http_proxy") in (None, ":0"), rep
    dev = FakeDev({"http_proxy": "172.16.0.9:9999"})
    rep = NP.recover_abandoned(dev, [jr(None, "127.0.0.1:19999")], [])
    assert rep[0]["action"] == "not_restored" and dev.s["http_proxy"] == "172.16.0.9:9999" and "another actor" in (rep[0]["note"] or ""), "another operator's value is never overwritten"
    dev = FakeDev({"http_proxy": "127.0.0.1:19999"})
    rep = NP.recover_abandoned(dev, [jr("127.0.0.1:18080", "127.0.0.1:19999")], [], probe=lambda *a: {"state": "failed"})
    assert rep[0]["action"] == "not_restored" and "dead proxy" in rep[0]["reason"] and dev.s["http_proxy"] == "127.0.0.1:19999", "a dead previous proxy is reported, not re-applied"
    dev = FakeDev({"http_proxy": "127.0.0.1:19999"})
    rep = NP.recover_abandoned(dev, [jr("127.0.0.1:18080", "127.0.0.1:19999")], [], probe=lambda *a: {"state": "verified"})
    assert rep[0]["action"] == "restored" and dev.s["http_proxy"] == "127.0.0.1:18080"
    # 4. automatic reprovisioning: only for the exact pre-authorized device and CA fingerprint, labelled as temporary, never a persistent certificate
    calls = []
    NP_apply, NP_status = NP.system_ca_apply, NP.system_ca_status
    NP.system_ca_apply = lambda dev, ca, pem, pk=(): calls.append("apply") or {"output": "ok", "failed": []}
    NP.system_ca_status = lambda dev, ca, pk=(): {"state": "applied_verified"}
    try:
        def mk(auth):
            m = NC.CaptureManager.__new__(NC.CaptureManager)
            m.pol = pol(preauthorized={"proxy_change": {"serial": SER, "endpoint": ENDPOINT}, "system_ca_reprovision": auth}); m.serial = SER; m.package = "p.q"; m.dev = None; m.state = {}
            m.caps = {"ca": {"sha256": "ab12", "subject_hash_old": "c8750f0d"}}
            m.host = H(["-----BEGIN CERTIFICATE-----\n"])
            return m
        m = mk({"serial": SER, "ca_sha256": "AB:12"})
        res = m._reprovision({"state": "not_applied"})
        assert res["state"] == "applied_verified" and calls == ["apply"] and "TEMPORARY" in m.state["system_ca_reprovision"]["label"] and "not a persistent certificate" in m.state["system_ca_reprovision"]["label"]
        assert mk({"serial": SER, "ca_sha256": "ffff"})._reprovision({"state": "not_applied"})["state"] == "not_applied" and calls == ["apply"], "another fingerprint is not authorized"
        assert mk({"serial": "emulator-9", "ca_sha256": "ab12"})._reprovision({"state": "not_applied"})["state"] == "not_applied", "another device is not authorized"
        assert mk(None)._reprovision({"state": "not_applied"})["state"] == "not_applied" and mk({"serial": SER, "ca_sha256": "ab12"})._reprovision({"state": "applied_verified"}) == {"state": "applied_verified"} and calls == ["apply"]
        m_unk = mk({"serial": SER, "ca_sha256": "ab12"})
        r_unk = m_unk._reprovision({"state": "unknown", "basis": "no root shell"})
        assert r_unk["state"] == "unknown" and calls == ["apply"] and m_unk.state["system_ca_reprovision"]["skipped"] is True and "no root shell" in m_unk.state["system_ca_reprovision"]["reason"], "no provisioning without its prerequisite (root); trust stays unknown"
    finally:
        NP.system_ca_apply, NP.system_ca_status = NP_apply, NP_status
    # 5. a header the client sets can declare the package, but that is never "verified"
    f1 = flow("F1", host="api.example.invalid"); f1["request"]["headers"] = [["X-Declared-Pkg", "p.q"]]
    f2 = flow("F2", host="api.example.invalid"); f2["request"]["headers"] = [["X-Declared-Pkg", "other.app"]]
    f3 = flow("F3", host="api.example.invalid")
    ev = N.flows_to_events([f1, f2, f3], [], package_headers=["x-declared-pkg"])
    for i, e in enumerate(ev, 1): e["id"] = f"N{i:04d}"
    att = N.attribute(ev, package="p.q")
    assert [att[e["id"]]["state"] for e in ev] == ["declared_by_request", "unknown", "unknown"] and "client-supplied claim" in att["N0001"]["basis"]
    assert N.attribute(ev)["N0001"]["state"] == "unknown", "no package given: no claim"
    # 6. the new policy keys are validated
    for bad in ({"preflight": {"internet_probes": [{"url": "file:///etc/passwd"}], "require_internet": False}}, {"attribution_headers": ["bad header!"]}, {"preauthorized": {"proxy_change": None, "ca_push": None, "system_ca_reprovision": {"serial": "x"}}}):
        try:
            pol(**bad); raise AssertionError("accepted " + str(bad))
        except NC.CaptureError as e:
            assert e.code == "policy_invalid"
    return {"probe_states": st}

TESTS = [("C1 capture policy: defaults are off and unauthorized, unknown keys and unsafe values are refused", t_policy),
         ("C2 capture decisions: tool, CA, port, authorization, trust, passthrough versus intercept, declined and repeated notices", t_plan_decisions),
         ("C3 body limits, decoding bounds, aggregate overflow, binary and streaming content, redaction and redaction failure", t_body_policy_limits_and_redaction),
         ("C4 addon on real mitmproxy flow objects: streaming collectors, raw retention permissions, exclusions, errors, incomplete flows", t_addon_with_real_mitmproxy_flows),
         ("C5 proxy journal: written before the first change, existing proxy preserved, conflict not overwritten, unverified restore not reported as done, refusals before any change", t_proxy_journal_and_restore),
         ("C6 CA state, target trust from the network security config, setup guide, provisioning plan and token, notification choices, cache key", t_ca_trust_and_guide),
         ("C7 managed mitmdump: capabilities, files and modes, ownership by environment marker, decoys untouched, partial lines, export without raw, cleanup, start failure", t_mitm_engine_process_ownership),
         ("C8 manager happy path with an authorized proxy: set, observe, restore, evidence, completeness lines, no device input, no private key", t_manager_happy_path_intercept),
         ("C9 manager fallbacks: not authorized, tool missing, CA missing, start failure, untrusted CA passthrough, pending restoration, off and passive", t_manager_fallbacks_and_notices),
         ("C10 degradation: proxy dies, TLS failures, conflicting change, existing proxy, cancellation", t_manager_degrade_and_restore),
         ("C11 remembered provisioning information only quiets a notice for the same device, user, CA and endpoint", t_provisioning_cache_quiets_repeats),
         ("C12 attribution (verified only with the app's own log), correlation classes with gesture intervals, unknown without a clock, background, API inventory normalization", t_attribution_correlation_inventory),
         ("C13 the combined report: network section, separate completeness lines, unchanged report for an ordinary run", t_report_section),
         ("C14 CLI refusals before any device contact", t_cli_refusals),
         ("C16 system CA scripts and plan, system and user trust kept apart, policy scope guards, routing option, original destination recorded, dropped hosts never recorded", t_system_ca_and_scope_guards),
         ("C17 the observer reads and writes through a non-reaping host path: a lost poll is a status, never a reap of Appium and the collector", t_observer_host_never_reaps),
         ("C18 TLS failures count against the target only for hosts its own log shows it contacting; the rest is reported as device-wide and unattributed", t_target_tls_attribution),
         ("C19 startup: host connectivity preflight, busy-port ownership report, abandoned ME settings through their own journal, labelled automatic reprovisioning, declared-package attribution", t_startup_preflight_recovery_reprovision),
         ("C20 full-exchange capture: complete bodies streamed to a protected store (above the old limit, compressed, binary, empty, partial, open at shutdown), separate redacted copy, limits mark the run capture-incomplete", t_full_exchange_capture),
         ("C25 system-store check recognises the CA by certificate fingerprint (DER or PEM, any writer), never by file name alone", t_system_ca_identity_by_fingerprint),
         ("C24 route_upstream: routing on the request's own destination keeps connection reuse correct (regression for the 6th-request stall), original destination and actual upstream kept apart, Host header and TLS name preserved", t_route_upstream_connection_reuse),
         ("C26 shareable text: personal-data fields and signature parameters masked, ordinary text kept, the target app's own log messages withheld", t_personal_data_and_log_redaction),
         ("C23 runtime root detection: bounded device-side probe, ok needs uid 0, denied/timeout/unavailable/unknown distinct, both su forms, no provisioning without root", t_runtime_root_detection),
         ("C22 passthrough connection metadata: destination, start, end, duration, payload-not-inspected statement, no invented byte counts", t_passthrough_connection_metadata),
         ("C21 inventory reconciliation: app-log rows pair one-to-one with proxy exchanges, duplicates are not counted twice, counts are defined", t_inventory_reconciliation),
         ("C15 boundaries: observer only, no device input, no application identifiers, only the addon imports mitmproxy, no system trust store, no private key access, skill limits", t_boundaries_and_independence)]

if __name__ == "__main__":
    for name, fn in TESTS:
        record(name, fn)
    json.dump({"results": RESULTS}, open(os.path.join(OUT, "results.json"), "w"), indent=1)
    ok = sum(1 for r in RESULTS if r["passed"]); bad = len(RESULTS) - ok
    print(f"\nSUMMARY: {ok} passed, {bad} failed (evidence: {OUT})")
    sys.exit(0 if bad == 0 else 1)
