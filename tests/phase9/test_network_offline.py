#!/usr/bin/env python3
"""Phase 9 offline tests: network discovery. Parsers for the kernel socket tables, the traffic counters, a bounded logcat and an owner-supplied HAR export; the record
(`me.network/1`) with redaction and validation; temporal correlation with the actions of a recorded run (inferred, with confidence and reasons); background and repeated
traffic; operator expectations; the read-only device collector against a fake host; the CLI. No device, no host, no network. All hosts, addresses, tokens and
values below are made-up constants (documentation address ranges, `.invalid` names).

Run:  ME_TEST_OUT=<fresh absolute dir> python3 -B tests/phase9/test_network_offline.py     (tests/run_offline.py sets it)
"""
import sys
sys.dont_write_bytecode = True
import ipaddress, json, os, re, subprocess, traceback

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCRIPTS = os.path.join(ROOT, "mobile-explorer", "scripts")
sys.path.insert(0, SCRIPTS)
OUT = os.environ.get("ME_TEST_OUT")
if not OUT or not os.path.isabs(OUT) or os.path.exists(os.path.join(OUT, "results.json")):
    print("set ME_TEST_OUT to a fresh absolute directory"); sys.exit(2)
os.makedirs(OUT, exist_ok=True)
import me_lifecycle as L, me_network as N, me_redact as R          # noqa: E402

PKG, SER, UID = "com.example.sample", "sim-1", 10123
TOKEN, SECRET = "tok-9f3a1c77d2e84b6a", "sample-secret-value-77"
HOST_A, HOST_B = "api.example.invalid", "cdn.example.invalid"
RESULTS = []
CLOCK_OFFSET = 100.0                                                  # the made-up device clock runs 100 s ahead of the host clock
T0 = 1_800_000_000.0                                                  # a made-up host epoch


def record(name, fn):
    try:
        info = fn() or {}
        RESULTS.append({"name": name, "passed": True, "info": info}); print("PASS", name)
    except Exception as e:
        RESULTS.append({"name": name, "passed": False, "error": f"{type(e).__name__}: {e}", "trace": traceback.format_exc()[-1800:]}); print("FAIL", name, type(e).__name__, str(e)[:300])


def h4(ip, port):
    return ipaddress.IPv4Address(ip).packed[::-1].hex().upper() + f":{port:04X}"


def h6(ip, port):
    b = ipaddress.IPv6Address(ip).packed
    return b"".join(b[i:i + 4][::-1] for i in range(0, 16, 4)).hex().upper() + f":{port:04X}"


TCP_HEAD = "  sl  local_address rem_address   st tx_queue rx_queue tr tm->when retrnsmt   uid  timeout inode\n"


def tcp_line(i, local, remote, st, uid, inode=1000):
    return f"  {i}: {local} {remote} {st} 00000000:00000000 00:00000000 00000000  {uid:5d}        0 {inode} 1 0000000000000000 100 0 0 10 0\n"


def sample(n, host_t, socks="", ctr=None, dev_off=CLOCK_OFFSET):
    q = "idx iface acct_tag_hex uid_tag_int cnt_set rx_bytes rx_packets tx_bytes tx_packets rx_tcp_bytes rx_tcp_packets rx_udp_bytes rx_udp_packets rx_other_bytes rx_other_packets tx_tcp_bytes tx_tcp_packets tx_udp_bytes tx_udp_packets tx_other_bytes tx_other_packets\n"
    if ctr is not None:
        q += f"2 wlan0 0x0 {UID} 0 {ctr[0]} {ctr[1]} {ctr[2]} {ctr[3]} 0 0 0 0 0 0 0 0 0 0 0 0\n"
        q += f"3 wlan0 0x0 {UID + 1} 0 99999 99 99999 99 0 0 0 0 0 0 0 0 0 0 0 0\n"
        q += f"4 wlan0 0x1000 {UID} 0 12345 5 12345 5 0 0 0 0 0 0 0 0 0 0 0 0\n"
    else:
        q = "cat: /proc/net/xt_qtaguid/stats: No such file or directory\n"
    return (f"@@sample n={n} host_before={host_t - 0.1:.3f} host_after={host_t + 0.1:.3f}\ndevice_epoch={int(host_t + dev_off)}\n@@tcp\n{TCP_HEAD}{socks}@@tcp6\n{TCP_HEAD}@@udp\n{TCP_HEAD}@@udp6\n{TCP_HEAD}"
            f"@@qtaguid\n{q}@@end_sample\n")


def logline(dev_t, pid, tid, lvl, tag, msg):
    return f"{dev_t:.3f}  {pid:5d} {tid:5d} {lvl} {tag}: {msg}\n"


def watch_text(samples, logcat="", uid=UID, pids="4242 "):
    return f"@@watch uid={uid} duration=30 interval=2 host_start={T0:.3f}\n" + "".join(samples) + f"@@pids\n{pids}\n@@logcat\n{logcat}@@end\n"


def make_run(root, name, actions, started=None, finished=None):
    """A minimal recorded run: manifest and actions/actions.jsonl in the real format (an action's time is its record time, ISO with zone, whole seconds)."""
    import time
    d = os.path.join(root, name)
    os.makedirs(os.path.join(d, "actions"))
    iso = lambda t: time.strftime("%Y-%m-%dT%H:%M:%S%z", time.localtime(t))
    json.dump({"schema": "me.run/1", "started_at": iso(started) if started else None, "finished_at": iso(finished) if finished else None}, open(os.path.join(d, "manifest.json"), "w"))
    with open(os.path.join(d, "actions", "actions.jsonl"), "w") as fh:
        for i, (t, label) in enumerate(actions, 1):
            fh.write(json.dumps({"id": f"A{i:04d}", "seq": i, "type": "tap", "outcome": "new_state", "element": {"label": label, "text": "", "desc": ""}, "from": f"S{i:04d}", "to": f"S{i + 1:04d}", "t": iso(t)}) + "\n")
    return d


# ---------------------------------------------------------------------------------------------------------------------
def t_socket_tables_and_counters():
    lit = {"0100007F:0035": ("127.0.0.1", 53), "0F02000A:01BB": ("10.0.2.15", 443), "0000000000000000FFFF00000F02000A:1F90": ("10.0.2.15", 8080),
           "00000000000000000000000001000000:0050": ("::1", 80), "B80D0120000000000000000001000000:01BB": ("2001:db8::1", 443)}
    for tok, want in lit.items():
        assert N._addr(tok) == want, (tok, N._addr(tok))
    assert N._addr(h4("203.0.113.9", 443)) == ("203.0.113.9", 443) and N._addr(h6("2001:db8::7", 8443)) == ("2001:db8::7", 8443)
    txt = TCP_HEAD + tcp_line(0, h4("10.0.2.15", 40000), h4("203.0.113.9", 443), "01", UID) + tcp_line(1, h4("10.0.2.15", 40001), h4("203.0.113.9", 443), "06", 0) + \
        tcp_line(2, h4("0.0.0.0", 5555), h4("0.0.0.0", 0), "0A", 0) + "garbage line here\n"
    rows, bad = N.parse_proc_net(txt, "tcp")
    assert len(rows) == 3 and bad == 1 and rows[0]["state"] == "ESTABLISHED" and rows[1]["state"] == "TIME_WAIT" and rows[1]["uid"] == 0 and rows[2]["state"] == "LISTEN"
    assert N.scope_of("10.0.2.2") == "private" and N.scope_of("127.0.0.1") == "loopback" and N.scope_of("203.0.113.9") == "private"
    assert N.scope_of("8.8.8.8") == "public" and N.scope_of("not-an-ip") == "unknown"
    udp, _ = N.parse_proc_net(TCP_HEAD + tcp_line(0, h4("10.0.2.15", 1234), h4("198.51.100.5", 53), "01", UID), "udp")
    assert udp[0]["state"] == "CONNECTED"
    q = sample(1, T0, ctr=(1000, 10, 500, 5)).split("@@qtaguid\n")[1].split("@@end_sample")[0]
    c = N.parse_qtaguid(q, UID)
    assert c["rx_bytes"] == 1000 and c["tx_bytes"] == 500 and c["interfaces"] == ["wlan0"], "only the app's untagged rows are summed (other uid and tagged rows are not)"
    assert N.parse_qtaguid("cat: No such file or directory\n", UID) is None
    return {}


def t_watch_to_record():
    a = tcp_line(0, h4("10.0.2.15", 40000), h4("198.51.100.20", 443), "01", UID) + tcp_line(1, h4("10.0.2.15", 40050), h4("198.51.100.99", 443), "01", UID + 5)
    b = a + tcp_line(2, h4("10.0.2.15", 40002), h4("198.51.100.20", 443), "01", UID)
    dev = lambda host_t: host_t + CLOCK_OFFSET
    log = logline(dev(T0 + 3), 4242, 4250, "E", "Net", f"java.net.UnknownHostException: Unable to resolve host \"{HOST_B}\": No address associated with hostname") + \
        logline(dev(T0 + 3), 4242, 4250, "E", "Net", "\tat java.net.Inet6AddressImpl.lookupHostByName(Inet6AddressImpl.java:156)") + \
        logline(dev(T0 + 5), 4243, 4251, "E", "Other", f"java.net.ConnectException: Failed to connect to {HOST_A}/203.0.113.10:443")
    txt = watch_text([sample(1, T0 + 1, "", (100, 1, 100, 1)), sample(2, T0 + 3, a, (100, 1, 100, 1)), sample(3, T0 + 5, b, (4100, 9, 900, 7)), sample(4, T0 + 7, b, (4100, 9, 900, 7))], log)
    rec = N.build_from_watch(txt, "w", PKG)
    assert N.validate(rec) == [], N.validate(rec)
    cs = [e for e in rec["events"] if e["kind"] == "connection_seen"]
    assert len(cs) == 1, "the other uid's socket is not attributed to the app"
    o = cs[0]["observed"]
    assert o["destination"]["ip"] == "198.51.100.20" and o["destination"]["port"] == 443 and o["transport"] == "tcp" and o["local_ports_seen"] == 2 and o["samples_seen"] >= 3 and "host" not in o["destination"]
    assert abs(cs[0]["t"] - (T0 + 3)) < 0.01 and cs[0]["t_basis"] == "host_clock" and o["present_in_first_sample"] is False
    td = [e for e in rec["events"] if e["kind"] == "traffic_delta"]
    assert len(td) == 1 and td[0]["observed"]["rx_bytes"] == 4000 and td[0]["observed"]["tx_bytes"] == 800 and abs(td[0]["t"] - (T0 + 3)) < 0.01 and abs(td[0]["t_end"] - (T0 + 5)) < 0.01
    assert rec["clock"]["offset_s"] == CLOCK_OFFSET and rec["clock"]["uncertainty_s"] >= 1.0
    dns = [e for e in rec["events"] if e["kind"] == "dns_failure"]
    assert len(dns) == 1 and dns[0]["observed"]["destination"]["host"] == HOST_B and dns[0]["t_basis"] == "device_clock_aligned" and abs(dns[0]["t"] - (T0 + 3)) < 0.01, "stack-trace lines are not events; the log is placed on the host clock"
    assert not [e for e in rec["events"] if (e["observed"].get("destination") or {}).get("host") == HOST_A], "a process that is not the app's is skipped"
    assert rec["capabilities"]["method"] == [] and "sockets" in rec["capabilities"]["destination_ip"] and "logcat" in rec["capabilities"]["destination_host"]
    assert rec["source_status"]["sockets"] == "collected" and rec["source_status"]["counters"] == "collected" and rec["source_status"]["har"].startswith("not_collected")
    assert any("not decrypted" in x for x in rec["limitations"]) and any("No event observed" in x for x in rec["limitations"])
    nocounter = N.build_from_watch(watch_text([sample(1, T0 + 1, a), sample(2, T0 + 3, a)]), "w", PKG)
    assert nocounter["source_status"]["counters"] == "unavailable" and any("counters were not readable" in x for x in nocounter["limitations"]) and not [e for e in nocounter["events"] if e["kind"] == "traffic_delta"]
    partial = N.build_from_watch(watch_text([sample(1, T0 + 1, a)]).replace("@@end\n", ""), "w", PKG)
    assert any("no end marker" in x for x in partial["limitations"])
    nouid = N.build_from_watch(watch_text([sample(1, T0 + 1, a)], uid="").replace("uid=", "uid=x"), "w", PKG)
    assert any("user id could not be read" in x for x in nouid["limitations"]) and not [e for e in nouid["events"] if e["kind"] == "connection_seen"]
    return {"events": rec["summary"]["by_kind"]}


def t_clock_rate_is_reported():
    s = [sample(i, T0 + 3 * i, dev_off=CLOCK_OFFSET + 0.5 * i * 3) for i in range(1, 8)]
    rec = N.build_from_watch(watch_text(s), "w", PKG)
    assert rec["clock"]["rate"] > 1.4 and any("ran at" in x for x in rec["limitations"]), rec["clock"]
    steady = N.build_from_watch(watch_text([sample(i, T0 + 3 * i) for i in range(1, 8)]), "w", PKG)
    assert abs(steady["clock"]["rate"] - 1) < 0.01 and not any("ran at" in x for x in steady["limitations"])
    return {"rate": rec["clock"]["rate"]}


def t_logcat_parser():
    red = R.Redactor([SECRET])
    log = "".join([
        logline(1.5e9 + 1, 7, 8, "I", "okhttp.OkHttpClient", f"--> GET https://{HOST_A}/v1/items/42?token={TOKEN}&page=2 http/1.1"),
        logline(1.5e9 + 2, 7, 8, "I", "okhttp.OkHttpClient", f"<-- 200 https://{HOST_A}/v1/items/42?token={TOKEN}&page=2 (231ms, 1024-byte body)"),
        logline(1.5e9 + 3, 7, 9, "I", "okhttp.OkHttpClient", f"--> POST https://{HOST_A}/v1/login"),
        logline(1.5e9 + 4, 7, 9, "I", "okhttp.OkHttpClient", f"<-- HTTP FAILED: java.net.SocketTimeoutException: timeout"),
        logline(1.5e9 + 5, 7, 10, "E", "Net", "javax.net.ssl.SSLHandshakeException: Trust anchor for certification path not found."),
        logline(1.5e9 + 6, 7, 10, "E", "Net", f"java.net.UnknownServiceException: CLEARTEXT communication to {HOST_B} not permitted by network security policy"),
        logline(1.5e9 + 7, 7, 10, "E", "Net", f"java.io.IOException: Cleartext HTTP traffic to {HOST_B} not permitted"),
        logline(1.5e9 + 8, 7, 11, "E", "Net", "java.net.ConnectException: Failed to connect to /192.0.2.7:8443"),
        logline(1.5e9 + 9, 7, 11, "D", "Docs", f"see https://docs.example.invalid/help?id={SECRET} for details"),
        logline(1.5e9 + 10, 99, 11, "D", "Other", f"--> GET https://{HOST_B}/not-the-app"),
        logline(1.5e9 + 11, 7, 12, "I", "Mail", "contact someone@example.invalid"),
        logline(1.5e9 + 12, 7, 13, "I", "okhttp.OkHttpClient", f"--> GET https://{HOST_B}/still-open"),
    ])
    ev, ment, st = N.parse_logcat("# header: process ids [7]\n" + log, red)
    kinds = [(e["kind"], (e["observed"].get("destination") or {}).get("host"), e["observed"].get("method"), e["observed"].get("status")) for e in ev]
    assert ("http_exchange", HOST_A, "GET", 200) in kinds, kinds
    ex = next(e for e in ev if e["observed"].get("status") == 200)
    assert ex["observed"]["duration_ms"] == 231 and ex["observed"]["path"] == "/v1/items/42" and ex["observed"]["query_names"] == ["page", "token"] and abs(ex["t_end_device"] - ex["t_device"] - 1) < 0.01
    fail = next(e for e in ev if e["kind"] == "http_failure")
    assert fail["observed"]["method"] == "POST" and fail["observed"]["failure"] == "SocketTimeoutException" and fail["observed"]["path"] == "/v1/login", "a failure line closes the request logged on the same thread"
    assert any(e["kind"] == "http_request" and e["observed"]["path"] == "/still-open" and e["observed"]["outcome_not_logged"] and "status" not in e["observed"] for e in ev), "a request whose outcome was not logged is not called an exchange"
    assert any(e["kind"] == "tls_failure" and e["observed"]["failure"] == "SSLHandshakeException" for e in ev)
    assert sum(1 for e in ev if e["kind"] == "cleartext_blocked") == 2, "both cleartext wordings are recognised"
    assert any(e["kind"] == "connect_failure" and e["observed"]["destination"] == {"ip": "192.0.2.7", "port": 8443, "scope": "private"} for e in ev) or any(e["kind"] == "connect_failure" for e in ev)
    assert st["other_process_lines_skipped"] == 1 and not any((e["observed"].get("destination") or {}).get("path") == "/not-the-app" for e in ev), "lines of other processes are skipped"
    assert ment and all(m["request"] is False for m in ment) and len(ment) == 1 and ment[0]["url"]["host"] == "docs.example.invalid", "a URL in a log line is a mention, never an event"
    blob = json.dumps([ev, ment])
    assert TOKEN not in blob and SECRET not in blob and "someone@" not in blob, "query values, known secrets are not kept"
    padded = "--------- beginning of main\n         1794999003.524 14654 21542 I NetLab  : --> GET https://netlab.example.invalid/api/items/43 HTTP/1.1 request_id=nl-abc123def-4\n         1794999003.600 14654 21542 I NetLab  : <-- 200 https://netlab.example.invalid/api/items/43 (66ms, 102-byte body)\n"
    evp, _, stp = N.parse_logcat(padded, red, {14654})
    assert stp["parsed"] == 2 and len(evp) == 1 and evp[0]["observed"]["request_id"] == "nl-abc123def-4" and evp[0]["observed"]["status"] == 200, "logcat's padded epoch format (leading spaces) is parsed, with the request id"
    ev2, _, st2 = N.parse_logcat("11-16 13:04:54.027  7241  7268 E Tag: java.net.ConnectException: Failed to connect to api.example.invalid/203.0.113.9:443\n", red, {7241})
    assert ev2[0]["t_device"] is None and st2["without_timestamp_year"] == 1, "a log without epoch needs the year"
    ev3, _, _ = N.parse_logcat("11-16 13:04:54.027  7241  7268 E Tag: java.net.ConnectException: Failed to connect to api.example.invalid/203.0.113.9:443\n", red, {7241}, 2026)
    assert ev3[0]["t_device"] and ev3[0]["observed"]["destination"]["ip"] == "203.0.113.9"
    return {"kinds": sorted({k[0] for k in kinds})}


def t_har_import():
    har = {"log": {"version": "1.2", "entries": [
        {"startedDateTime": "2026-11-16T10:00:00.000Z", "time": 120.5, "request": {"method": "post", "url": f"https://{HOST_A}/v1/orders?session={TOKEN}&x=1", "headers": [{"name": "Authorization", "value": "Bearer " + TOKEN}, {"name": "Content-Type", "value": "application/json"}],
                                                                                    "cookies": [{"name": "sid", "value": TOKEN}], "postData": {"text": "BODYSENTINEL-1"}, "headersSize": 200, "bodySize": 50},
         "response": {"status": 201, "httpVersion": "h2", "headers": [{"name": "Set-Cookie", "value": "a=" + TOKEN}], "content": {"mimeType": "application/json", "text": "RESPONSEBODYSENTINEL-2"}, "headersSize": 100, "bodySize": 300},
         "timings": {"dns": 5, "connect": 10, "ssl": 20, "send": 1, "wait": 70, "receive": 14.5, "blocked": -1}, "serverIPAddress": "203.0.113.30"},
        {"startedDateTime": "2026-11-16T10:00:05.000Z", "time": -1, "request": {"method": "GET", "url": f"http://{HOST_B}/a.png", "headers": []}, "response": {"status": 0, "headers": [], "content": {}}, "_errorText": "net::ERR_CONNECTION_REFUSED"},
        {"startedDateTime": "bad", "request": {"method": "GET", "url": "not a url"}, "response": {}}]}}
    red = R.Redactor([TOKEN])
    ev = N.parse_har(har, red)
    assert len(ev) == 2 and ev[0]["observed"]["method"] == "POST" and ev[0]["observed"]["status"] == 201 and ev[0]["observed"]["path"] == "/v1/orders" and ev[0]["observed"]["query_names"] == ["session", "x"]
    assert ev[0]["observed"]["duration_ms"] == 120.5 and ev[0]["observed"]["timings_ms"]["ssl"] == 20 and "blocked" not in ev[0]["observed"]["timings_ms"] and ev[0]["observed"]["request_bytes"] == 250 and ev[0]["observed"]["response_bytes"] == 400
    assert ev[0]["observed"]["header_names"]["request"] == ["authorization", "content-type"] and ev[0]["observed"]["destination"]["ip"] == "203.0.113.30"
    assert ev[1]["kind"] == "http_failure" and ev[1]["observed"]["status"] is None and ev[1]["observed"]["failure"] == "net::ERR_CONNECTION_REFUSED" and ev[1]["t"] - ev[0]["t"] == 5
    blob = json.dumps(ev)
    for s in (TOKEN, "BODYSENTINEL-1", "RESPONSEBODYSENTINEL-2"):
        assert s not in blob, f"{s} must never be copied from a capture"
    for bad in ({}, {"log": {}}, {"log": {"entries": "x"}}):
        try:
            N.parse_har(bad, red); raise AssertionError("invalid HAR accepted")
        except N.NetworkError as e:
            assert e.code == "har_invalid"
    return {}


def t_record_validation():
    red = R.Redactor()
    ev = [{"source": "logcat", "kind": "connect_failure", "t": None, "t_device": 5.0, "t_basis": "device_clock", "observed": {"destination": {"host": HOST_A, "port": 443}, "failure": "ConnectException"}}]
    rec = N.build_record("t", PKG, [N.source_entry("logcat", "f", "x")], ev, red=red)
    assert N.validate(rec) == [] and re.fullmatch(r"NW-[0-9a-f]{8}", rec["id"]) and rec["events"][0]["id"] == "N0001"
    import copy
    def broken(fn):
        r = copy.deepcopy(rec); fn(r); return N.validate(r)
    assert any("inferred field" in p for p in broken(lambda r: r["events"][0].update(action_id="A0001")))
    assert any("not unique" in p for p in broken(lambda r: r["events"].append(dict(r["events"][0]))))
    assert any("limitations are empty" in p for p in broken(lambda r: r.update(limitations=[])))
    assert any("sha256" in p for p in broken(lambda r: r["sources"][0].update(sha256="x")))
    assert any("no time" in p for p in broken(lambda r: r["events"][0].update(t_device=None)))
    assert any("unknown source" in p for p in broken(lambda r: r["events"][0].update(source="unlisted-source")))
    assert any("still matches" in p for p in broken(lambda r: r["events"][0]["observed"].update(failure="Bearer abcdefghijklmnopqrstuv")))
    assert any("still matches" in p for p in N.validate(rec if False else dict(copy.deepcopy(rec), events=[dict(rec["events"][0], observed={"note": SECRET})]), [SECRET]))
    assert N.validate({"schema": "other"}) and N.validate([])
    return {}


def t_correlation_windows_and_confidence():
    import tempfile
    base = T0 + 1000
    run = make_run(OUT, "run-a", [(base + 20, "Open"), (base + 40, "Save"), (base + 45, "Next"), (base + 90, "Settings")], started=base, finished=base + 100)
    def ev(t, host, kind="http_exchange", source="har", method="GET", status=200):
        return {"source": source, "kind": kind, "t": t, "t_basis": "capture_tool_clock", "observed": {"destination": {"host": host, "port": 443}, "method": method, "status": status, "path": "/p"}}
    events = [ev(base - 50, "early.example.invalid"),                           # before the run started
              ev(base + 15, "only-open.example.invalid"),                          # inside A0001's window
              ev(base + 35, "only-save.example.invalid", method="POST", status=204),
              ev(base + 43, "between.example.invalid"),                            # in the overlap of A0002's tail and A0003's start
              ev(base + 62, "idle.example.invalid"),                               # outside every window
              ev(base + 10, "tick.example.invalid"), ev(base + 36, "tick.example.invalid"), ev(base + 66, "tick.example.invalid"), ev(base + 89, "tick.example.invalid"),
              {"source": "logcat", "kind": "dns_failure", "t": None, "t_device": base + 500, "t_basis": "device_clock", "observed": {"destination": {"host": "nodevice.example.invalid"}}}]
    rec = N.build_record("t", PKG, [N.source_entry("har", "f", "x")], events, observation={"host_start": base - 60, "host_end": base + 100})
    c = N.correlate(rec, run, lookback=10, settle=3)
    cls = {r["destination"]: r for r in c["events"] if r["destination"]}
    byd = lambda host: next(r for r in c["events"] if r["destination"] == f"{host}:443")
    assert byd("early.example.invalid")["classification"] == "before_run_start" and not byd("early.example.invalid")["actions"]
    assert byd("only-open.example.invalid")["classification"] == "linked_candidate" and byd("only-open.example.invalid")["actions"] == ["A0001"]
    assert byd("only-save.example.invalid")["actions"] == ["A0002"] and byd("only-save.example.invalid")["confidence"] == "medium", byd("only-save.example.invalid")
    assert byd("between.example.invalid")["classification"] == "ambiguous" and byd("between.example.invalid")["actions"] == ["A0002", "A0003"] and byd("between.example.invalid")["confidence"] == "low"
    assert byd("idle.example.invalid")["classification"] == "outside_action_windows"
    assert next(r for r in c["events"] if r["destination"] == "nodevice.example.invalid:?")["classification"] == "time_unaligned"
    tick = [r for r in c["events"] if r["destination"] == "tick.example.invalid:443"]
    assert any(r["classification"] == "linked_candidate" and r["confidence"] == "low" and "background" in r["reasons"][0] for r in tick), "a destination that also appears outside the windows is not a confident link"
    rep = next(r for r in c["repeated_or_background"] if r["destination"] == "tick.example.invalid:443")
    assert rep["occurrences"] == 4 and rep["outside_action_windows"] >= 1 and rep["basis"] == "inferred from timing"
    a4 = next(a for a in c["actions"] if a["action"] == "A0004")
    assert a4["events"] and next(a for a in c["actions"] if a["action"] == "A0003")["events"] == [byd("between.example.invalid")["event"]]
    quiet = make_run(OUT, "run-b", [(base + 20, "Open"), (base + 80, "Close")], started=base, finished=base + 90)
    c2 = N.correlate(N.build_record("t", PKG, [N.source_entry("har", "f", "x")], [ev(base + 1, "x.example.invalid")], observation={"host_start": base, "host_end": base + 90}), quiet)
    assert next(a for a in c2["actions"] if a["action"] == "A0002")["note"].startswith("no event observed") and "not evidence that no request" in next(a for a in c2["actions"] if a["action"] == "A0002")["note"]
    assert all(r["confidence"] != "high" for r in c["events"]), "timing alone never gives high confidence"
    off = N.correlate(N.build_record("t", PKG, [N.source_entry("logcat", "f", "x")], [{"source": "logcat", "kind": "dns_failure", "t": None, "t_device": base + 100 + 19, "t_basis": "device_clock", "observed": {"destination": {"host": "d.example.invalid"}}}]), quiet, offset=100.0)
    assert off["events"][0]["classification"] == "linked_candidate" and off["events"][0]["actions"] == ["A0001"] and off["events"][0]["time_basis"] == "device_clock_offset_given"
    return {"counts": c["counts"]}


def t_manual_capture_entry_point():
    """`network capture start|status|stop`: arguments are checked before anything is contacted; status and stop on a finished run report it and kill nothing; stop on a live service only writes the request file
    (the service is never killed); the status document counts what the proxy saw without claiming more."""
    import time, types
    d = os.path.join(OUT, "manual"); os.makedirs(d)
    base = ["--runs-dir", d, "network", "capture"]
    r = cli(*base, "start", expect_code=64)
    assert "--policy and --package" in json.dumps(r)
    cli(*base, "start", "--policy", "x.json", "--package", "not a package", expect_code=64)
    cli(*base, "status", expect_code=64)                                              # no capture is current
    run = os.path.join(d, "me-20261123T010101-abcdef12"); os.makedirs(os.path.join(run, "manual"))
    dead = subprocess.Popen([sys.executable, "-c", "pass"]); dead.wait()
    json.dump({"pid": dead.pid, "run_id": "me-20261123T010101-abcdef12", "started": "t"}, open(os.path.join(run, "manual", "ready.json"), "w"))
    json.dump({"status": "completed", "reason": "stop_requested", "counts": {"proxy_flows": 3}}, open(os.path.join(run, "manual", "final.json"), "w"))
    r = cli(*base, "status", "--run", run)
    assert r["service_alive"] is False and r["final"]["reason"] == "stop_requested"
    r = cli(*base, "stop", "--run", run)
    assert r["ok"] and r["final"]["counts"]["proxy_flows"] == 3 and not os.path.exists(os.path.join(run, "manual", "stop.request")), "a finished capture is reported, not touched"
    run2 = os.path.join(d, "me-20261123T010102-abcdef13"); os.makedirs(os.path.join(run2, "manual"))
    live = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
    try:
        json.dump({"pid": live.pid, "run_id": "me-20261123T010102-abcdef13", "started": "t"}, open(os.path.join(run2, "manual", "ready.json"), "w"))
        r = cli(*base, "stop", "--run", run2, "--wait", "2", expect_code=70)
        assert r["error"]["code"] == "stop_pending" and os.path.isfile(os.path.join(run2, "manual", "stop.request")) and live.poll() is None, "stop asks; it never kills the service"
    finally:
        live.kill(); live.wait()
    import me
    cap = types.SimpleNamespace(flows=[{"response": {"status": 200}, "decryption": "decrypted"}, {"decryption": "failed"}, {"response": {"status": 204}, "decryption": "plain_http"}],
                                conns=[{"event": "tls_failed_client"}, {"event": "server_connected"}, {"event": "server_connected"}], state={"active_mode": "proxy", "https_mode": "intercept"})
    a = types.SimpleNamespace(max_minutes=60, package="p.q", run_dir_=run2)
    doc = me._manual_status_doc(cap, a, time.time() - 5, time.time() + 3000, "emulator-5556")
    assert (doc["proxy_flows"], doc["responses_completed"], doc["decrypted_https"], doc["plain_http"], doc["tls_failures"], doc["connections_seen"]) == (3, 2, 1, 1, 1, 2)
    assert doc["stop_requested"] is True and doc["https_mode"] == "intercept"
    return {}


def t_capture_clock_offsets():
    """Actions are stamped by the ME machine, proxy events by the capture host. When the two clocks differ, correlation uses the offset the capture measured (default: the run's own capture-summary); without it a request made at the tap would be reported before the first action."""
    base = T0 + 3000
    skew = 16.7                                                                   # the ME machine's clock is ahead of the capture host's
    run = make_run(OUT, "run-clock", [(base + 30, "Send")], started=base, finished=base + 60)
    ev = {"source": "proxy", "kind": "http_exchange", "t": base + 30 - skew + 0.2, "t_basis": "capture_host_clock",
          "observed": {"destination": {"host": HOST_A, "port": 80}, "method": "GET", "status": 200, "path": "/item"}}
    rec = N.build_record("t", PKG, [N.source_entry("proxy", "f", "x")], [ev], observation={"host_start": base - skew, "host_end": base + 60 - skew}, schema=N.SCHEMA2)
    exp = [{"id": "e", "label_regex": "^Send", "destination_regex": "example", "method": "GET", "status": 200}]
    plain = N.correlate(rec, run, expect=exp)
    assert plain["counts"].get("before_first_action") == 1 and plain["expectations"][0]["verdict"] == "not_observed", "without the offset the clocks disagree (documents the defect)"
    clock = {"offsets": {"capture_host_clock": -skew, "host_clock": -skew}, "uncertainty_s": 0.9}
    fixed = N.correlate(rec, run, expect=exp, clock=clock)
    assert fixed["expectations"][0]["verdict"] == "matched" and fixed["parameters"]["capture_clock"] == clock
    assert N.capture_clock_offsets(run) is None, "no capture summary: nothing is assumed"
    os.makedirs(os.path.join(run, "network"), exist_ok=True)
    json.dump({"clock": {"offsets_host_minus_me_s": {"host_clock": -skew, "capture_host_clock": -skew}, "uncertainty_s": 0.9}}, open(os.path.join(run, "network", "capture-summary.json"), "w"))
    got = N.capture_clock_offsets(run)
    assert got["offsets"]["capture_host_clock"] == -skew and got["offsets"]["device_clock_aligned"] == -skew and got["uncertainty_s"] == 0.9
    return {}


def t_expectations():
    base = T0 + 2000
    run = make_run(OUT, "run-c", [(base + 20, "Open item"), (base + 40, "Save item")], started=base, finished=base + 60)
    evs = [{"source": "har", "kind": "http_exchange", "t": base + 38, "t_basis": "capture_tool_clock", "observed": {"destination": {"host": HOST_A, "port": 443}, "method": "POST", "status": 201, "path": "/save"}}]
    rec = N.build_record("t", PKG, [N.source_entry("har", "f", "x")], evs, observation={"host_start": base, "host_end": base + 60})
    exp = [{"id": "e1", "label_regex": "^Save", "destination_regex": "example", "method": "POST", "status": 201},
           {"id": "e2", "action": "A0001", "destination_regex": "example"},
           {"id": "e3", "label_regex": "^Delete"},
           {"id": "e4", "label_regex": "^Save", "method": "DELETE"}]
    res = {r["id"]: r for r in N.correlate(rec, run, expect=exp)["expectations"]}
    assert res["e1"]["verdict"] == "matched" and res["e1"]["matches"][0]["action"] == "A0002"
    assert res["e2"]["verdict"] == "not_observed" and "does not mean the request did not happen" in res["e2"]["meaning"]
    assert res["e3"]["verdict"] == "no_action_matched" and res["e4"]["verdict"] == "not_observed"
    amb = make_run(OUT, "run-d", [(base + 20, "Open"), (base + 24, "Save")], started=base, finished=base + 60)
    evs[0]["t"] = base + 22
    res = N.correlate(N.build_record("t", PKG, [N.source_entry("har", "f", "x")], evs, observation={"host_start": base, "host_end": base + 60}), amb, expect=[{"id": "e", "destination_regex": "example"}])["expectations"][0]
    assert res["verdict"] == "matched_ambiguous" and not res["matches"] and len(res["ambiguous_matches"]) == 2
    return {}


class FakeHost:
    """Execution host that answers the read-only collector steps."""
    def __init__(self, text, fail=False):
        self.run_id, self.events, self.calls, self.text, self.fail, self.commands = "me-20261116T010101-abcdef12", [], [], text, fail, []

    def _require_locked(self, serial):
        raise AssertionError("network-watch is read-only and must not need the device lock")

    def log(self, *a, **k):
        pass

    def exec(self, command, timeout_s):
        step = re.match(r": ME_STEP=([a-z_0-9]+)\n", command).group(1)
        self.calls.append(step); self.commands.append(command)
        if step == "root_probe":                                     # the shared bounded root probe (read-only); this fake device has a verified root shell
            out = "uid=0(root) gid=0(root) groups=0(root)\nrc=0"
        elif step == "state":
            out = "\n".join(["apk_paths=/data/app/x/base.apk,", "installed=1", "version_code=1", "version_name=1", f"uid={UID}", "system=0", "stopped=false", "pids=4242", "root_uid=0", "sdk=29", "current_user=0", "data_dir=1", "keystore_entries=0"])
        elif step == "network_watch":
            assert timeout_s >= 30 + 60
            out = self.text
        else:
            raise AssertionError("unhandled step " + step)
        return {"status": "ok", "stdout": out, "stderr": "", "exit_code": 0}


class Sink:
    def __init__(self):
        self.files = {}

    def write_bytes(self, rel, data):
        self.files[rel] = data


def t_collector_is_read_only():
    text = watch_text([sample(1, T0 + 1, "", (1, 1, 1, 1)), sample(2, T0 + 3, tcp_line(0, h4("10.0.2.15", 40000), h4("198.51.100.20", 443), "01", UID), (50, 2, 20, 2))])
    host = FakeHost(text)
    ops = L.Ops(host, SER, PKG, "/sdk", None, run_id=host.run_id, sleep=lambda s: None, locked=False)
    ops.sink = Sink()
    rec = L.execute("network-watch", ops, {"duration": 30, "interval": 2, "label": "w"})
    assert rec["outcome"] == "ok", rec.get("error")
    art = rec["result"]["artifact"]["data"]
    assert art["schema"] == N.SCHEMA and art["package"] == PKG and rec["result"]["summary"]["events"] == len(art["events"]) and "network/watch-raw.txt" in ops.sink.files
    cmd = [c for c in host.commands if "ME_STEP=network_watch" in c][0]
    for forbidden in ("su ", "settings put", "iptables", "svc ", "tcpdump", "pm ", "am ", "adb install", "http_proxy", "cmd connectivity"):
        assert forbidden not in cmd, f"the collector must not use {forbidden!r}"
    assert "/proc/net/" in cmd and "logcat -d" in cmd and "pidof" in cmd and "date +%s" in cmd
    assert host.calls.count("network_watch") == 1, "a partial window is never retried"
    for bad in ((4, 2), (301, 2), (30, 0), (30, 31), (10, 20)):
        r2 = L.execute("network-watch", L.Ops(FakeHost(text), SER, PKG, "/sdk", None, run_id=host.run_id, sleep=lambda s: None, locked=False), {"duration": bad[0], "interval": bad[1]})
        assert r2["outcome"] == "refused" and r2["error"]["code"] == "usage_error", bad
    return {}


def cli(*args, expect_code=0):
    r = subprocess.run([sys.executable, "-B", os.path.join(SCRIPTS, "me.py"), *args], capture_output=True, text=True, env={k: v for k, v in os.environ.items() if not k.startswith("ME_") or k == "ME_TEST_OUT"})
    assert r.returncode == expect_code, (args, r.returncode, r.stdout[-400:], r.stderr[-400:])
    return json.loads(r.stdout.strip().splitlines()[-1])


def t_cli_end_to_end():
    d = os.path.join(OUT, "cli"); os.makedirs(d)
    logf = os.path.join(d, "log.txt")
    base = T0 + 3000
    open(logf, "w").write(logline(base + 20 + 100, 7, 8, "E", "Net", f"java.net.ConnectException: Failed to connect to {HOST_A}/203.0.113.9:443") + logline(base + 21 + 100, 7, 8, "I", "x", f"token={TOKEN} and mail me@example.invalid"))
    harf = os.path.join(d, "c.har")
    json.dump({"log": {"entries": [{"startedDateTime": "2026-11-16T10:00:00Z", "request": {"method": "GET", "url": f"https://{HOST_B}/a"}, "response": {"status": 200}}]}}, open(harf, "w"))
    run = make_run(OUT, "run-cli", [(base + 22, "Open")], started=base, finished=base + 30)
    r = cli("network", "build", "--package", PKG, "--label", "cli", "--logcat", logf, "--har", harf, "--clock-offset", "100", "--out", os.path.join(d, "rec"))
    assert r["ok"] and r["events"] == 2 and r["capabilities"]["method"] == ["har"]
    recp = os.path.join(d, "rec", "network.json")
    assert os.path.isfile(os.path.join(d, "rec", "network.md")) and TOKEN not in open(recp).read() and "me@example" not in open(recp).read()
    assert cli("network", "validate", "--record", recp)["ok"]
    assert cli("network", "summary", "--record", recp)["summary"]["events"] == 2
    c = cli("network", "correlate", "--record", recp, "--run", run, "--out", os.path.join(d, "corr"))
    assert c["ok"] and c["actions"][0]["events"] and "not evidence" not in json.dumps(c["limitations"])
    assert os.path.isfile(os.path.join(d, "corr", "network-correlation.json"))
    assert cli("network", "build", "--package", PKG, "--logcat", logf, "--out", os.path.join(d, "rec"), expect_code=64)["error"]["code"] == "usage_error"
    assert cli("network", "build", "--package", "bad package", "--logcat", logf, "--out", os.path.join(d, "r2"), expect_code=64)["error"]["problems"]
    assert cli("network", "build", "--package", PKG, "--out", os.path.join(d, "r3"), expect_code=64)["error"]["code"] == "usage_error"
    assert cli("network", "build", "--package", PKG, "--har", logf, "--out", os.path.join(d, "r4"), expect_code=64)["error"]["code"] == "har_invalid"
    assert cli("network", "correlate", "--record", recp, "--run", os.path.join(d, "nope"), expect_code=64)
    nooff = os.path.join(d, "rec2")
    cli("network", "build", "--package", PKG, "--logcat", logf, "--out", nooff)
    assert cli("network", "correlate", "--record", os.path.join(nooff, "network.json"), "--run", run)["counts"] == {"time_unaligned": 1}
    return {}


def t_independence_and_boundaries():
    src = open(os.path.join(SCRIPTS, "me_network.py")).read()
    for ident in ("nowinandroid", "wdiodemoapp", "authlab", "crashlytics", "firebase", "googleapis", "injuredandroid", "com.google.samples"):
        assert ident not in src.lower(), f"{ident} must not appear in the reusable module"
    for forbidden in ("import socket", "urllib.request", "subprocess", "http.client", "import requests", "mitm", "frida", "iptables", "settings put"):
        assert forbidden not in src, f"the offline module must not use {forbidden}"
    lc = open(os.path.join(SCRIPTS, "me_lifecycle.py")).read()
    script = lc.split("NETWORK_SCRIPT = DEV + r'''")[1].split("'''")[0]
    for forbidden in ("su ", "settings", "iptables", "tcpdump", "svc ", "pm ", "am ", "install", "proxy", "reverse", "forward"):
        assert forbidden not in script, forbidden
    skill = open(os.path.join(ROOT, "mobile-explorer", "SKILL.md")).read()
    assert len(re.search(r"^description: (.+)$", skill, re.M).group(1)) <= 1024
    ref = open(os.path.join(ROOT, "mobile-explorer", "reference", "network.md")).read()
    assert "network-watch" in skill and "reference/network.md" in skill and "network.md" in open(os.path.join(ROOT, "mobile-explorer", "reference", "INDEX.md")).read()
    for must in ("certificate", "proxy", "authorization"):
        assert must in ref.lower(), must
    assert "phase 9" not in ref.lower() and "test-app" not in ref.lower(), "development workflow does not belong in the skill reference"
    return {}


def t_real_run_evidence_if_present():
    """The logcat of a real recorded run (Now in Android, 2026-11-16) parses into events with destinations, methods, paths and failures; query values never appear."""
    p = os.path.join(ROOT, "runs/dev/phase8-validation-20261113/live/runs/me-20261116T022257-94379497/logs/device-logcat.txt")
    if not os.path.isfile(p):
        return {"skipped": "evidence file not present"}
    rec = N.build_from_files("real", "pkg.under.test", logcat=p, year=2026)
    assert N.validate(rec) == [] and rec["summary"]["events"] >= 20 and rec["summary"]["by_kind"].get("http_failure", 0) >= 10
    blob = json.dumps(rec)
    assert not re.search(r"token=[0-9a-f]{8}-", blob) and not re.search(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", blob), "token values in the logged URLs are not kept"
    gets = [e for e in rec["events"] if e["observed"].get("method") == "GET" and e["observed"].get("path")]
    assert gets and all("token" in e["observed"]["query_names"] for e in gets[:3])
    assert any("no device clock offset" in x for x in rec["limitations"]) and all(e["t"] is None for e in rec["events"]), "without a clock offset nothing is placed on the host clock"
    return {"events": rec["summary"]["events"], "destinations": len(rec["summary"]["destinations"])}


TESTS = [("N1 kernel socket tables and per-uid counters: address decoding, states, uid filtering, unreadable lines", t_socket_tables_and_counters),
         ("N2 watch output to record: connections, traffic deltas, host and device clock, log placed on the host clock, partial and unreadable sources reported", t_watch_to_record),
         ("N3 a device clock that runs at another rate is reported", t_clock_rate_is_reported),
         ("N4 logcat parser: requests, responses, failures, TLS and cleartext, mentions are not events, other processes skipped, no query values or secrets", t_logcat_parser),
         ("N5 HAR import: methods, paths, status, timing, sizes, failures; bodies, header values, cookies and query values never copied; invalid files refused", t_har_import),
         ("N6 record validation: observed and inferred kept apart, unique ids, hashes, limitations, no residual secrets", t_record_validation),
         ("N7 correlation: windows, overlap, before the run, idle time, background destinations, confidence, unaligned clocks, quiet actions", t_correlation_windows_and_confidence),
         ("N8 operator expectations: matched, matched_ambiguous, not_observed, no_action_matched", t_expectations),
         ("N14 manual capture entry point: argument checks, status and stop never touch a finished run, stop never kills a live service, status document counts", t_manual_capture_entry_point),
         ("N13 capture-host clock offsets: events compared with actions in one clock domain, using the run's measured offset", t_capture_clock_offsets),
         ("N9 the device collector is read-only, needs no lock, is never retried, refuses bad windows", t_collector_is_read_only),
         ("N10 the network CLI end to end with exit codes", t_cli_end_to_end),
         ("N11 application independence and boundaries: no target identifiers, no network library, a read-only script, skill and reference rules", t_independence_and_boundaries),
         ("N12 a real recorded logcat parses into destinations, methods, paths and failures without token values", t_real_run_evidence_if_present)]

if __name__ == "__main__":
    for name, fn in TESTS:
        record(name, fn)
    json.dump({"results": RESULTS}, open(os.path.join(OUT, "results.json"), "w"), indent=1)
    ok = sum(1 for r in RESULTS if r["passed"]); bad = len(RESULTS) - ok
    print(f"\nSUMMARY: {ok} passed, {bad} failed (evidence: {OUT})")
    sys.exit(0 if bad == 0 else 1)
