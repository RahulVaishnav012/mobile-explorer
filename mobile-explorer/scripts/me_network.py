"""Phase 9: network discovery. Parsers for what an authorized device, a log and an owner-supplied capture show about an app's network use, the record
(`me.network/1`) with the source of every observation, and the offline correlation of a record with the actions of a recorded exploration run.
Standard library only; nothing here touches a device (the collector lives in me_lifecycle.Ops.network_watch).

What it never does: decrypt traffic, install a certificate, change a proxy, VPN or device setting, or contact a destination. Observed facts (an event with the
fields its source really gave) and inferred statements (a link between an action and an event) are kept in separate structures."""
import datetime, hashlib, ipaddress, json, os, re, statistics, urllib.parse

import me_redact

SCHEMA = "me.network/1"
SCHEMA2 = "me.network/2"                       # adds proxy-captured events and flow references; /1 records stay valid
INVENTORY_SCHEMA = "me.api-inventory/1"
CORR2_SCHEMA = "me.network.correlation/2"
CORR_SCHEMA = "me.network.correlation/1"
TCP_STATES = {"01": "ESTABLISHED", "02": "SYN_SENT", "03": "SYN_RECV", "04": "FIN_WAIT1", "05": "FIN_WAIT2", "06": "TIME_WAIT", "07": "CLOSE",
              "08": "CLOSE_WAIT", "09": "LAST_ACK", "0A": "LISTEN", "0B": "CLOSING"}
FIELDS = ("destination_host", "destination_ip", "port", "method", "path", "status", "timing", "bytes", "failure")
MAX_DURATION, MAX_INTERVAL = 300, 30
BASE_LIMITATIONS = (
    "Encrypted traffic is not decrypted: no certificate was installed, no proxy or VPN was configured and no TLS protection was bypassed. Methods, paths, status codes and bodies of HTTPS traffic are visible only where the app itself logs them or an authorized capture supplies them.",
    "A socket table shows addresses and ports, not host names, and only the connections open when it was sampled: a connection shorter than the sampling interval can be missed, and a closing connection loses its owner.",
    "All processes of an app share one user id, so an observed connection belongs to the app, not to a particular screen, library or request.",
    "A log is written by the app and is bounded: a request that was not logged is not seen, and a URL mentioned in a log line is not evidence that a request was made.",
    "No event observed in a window is not evidence that no request was made.",
    "A link between an action and an event is inferred from timing only. It never states why the request was made and never proves that the action caused it.",
    "Redaction recognises the given secrets, token shapes and e-mail addresses in the fields kept here; other sensitive text is not detected. Request and response bodies, header values and cookies are never copied into a record.",
)
SOURCE_NOTES = {
    "sockets": "uid-owned TCP and UDP sockets from the kernel tables, sampled at an interval: addresses and ports only; no host names, methods, paths or status codes.",
    "counters": "per-uid byte and packet counters between samples: shows that traffic flowed and how much, not where, and not whether it was one request.",
    "logcat": "log lines of the app's processes: only what the app or its libraries chose to log.",
    "proxy": "flows seen by the capture proxy: decrypted only where the client trusts the proxy CA and the traffic uses the system proxy; metadata-only otherwise; the proxy also carries other apps and services, so ownership is a separate, evidenced question.",
    "har": "an owner-supplied capture export: bodies, header values and cookies are dropped on import; its clock is the capture tool's clock.",
}


class NetworkError(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


# ---- addresses and scopes --------------------------------------------------------------------------------------------
def _addr(tok):
    h, p = tok.split(":")
    b = bytes.fromhex(h)
    if len(b) == 4:
        ip = ipaddress.IPv4Address(b[::-1])
    elif len(b) == 16:
        v6 = ipaddress.IPv6Address(b"".join(b[i:i + 4][::-1] for i in range(0, 16, 4)))
        ip = v6.ipv4_mapped or v6
    else:
        raise ValueError("address length")
    return str(ip), int(p, 16)


def scope_of(ip):
    try:
        a = ipaddress.ip_address(ip)
    except ValueError:
        return "unknown"
    if a.is_unspecified:
        return "unspecified"
    if a.is_loopback:
        return "loopback"
    if a.is_link_local:
        return "link_local"
    if a.is_private:
        return "private"
    return "public"


# ---- device sources ----------------------------------------------------------------------------------------------------
def parse_proc_net(text, proto):
    """Sockets of /proc/net/{tcp,tcp6,udp,udp6}. Lines that cannot be read are counted, not guessed."""
    rows, bad = [], 0
    for line in text.splitlines()[1:]:
        f = line.split()
        if len(f) < 10 or not f[0].endswith(":"):
            bad += 1 if line.strip() else 0
            continue
        try:
            lip, lport = _addr(f[1])
            rip, rport = _addr(f[2])
            rows.append({"proto": proto, "local": {"ip": lip, "port": lport}, "remote": {"ip": rip, "port": rport}, "state": TCP_STATES.get(f[3].upper(), f[3]) if proto.startswith("tcp") else ("CONNECTED" if f[3] == "01" else "UNCONNECTED"),
                         "uid": int(f[7]), "inode": f[9]})
        except (ValueError, IndexError):
            bad += 1
    return rows, bad


def parse_qtaguid(text, uid):
    """Untagged per-uid totals of /proc/net/xt_qtaguid/stats (Android releases that still have it). None when the table is absent or has no row for the uid."""
    tot, rows, ifaces = {"rx_bytes": 0, "rx_packets": 0, "tx_bytes": 0, "tx_packets": 0}, 0, set()
    for line in text.splitlines()[1:]:
        f = line.split()
        if len(f) < 9:
            continue
        try:
            if int(f[3]) != uid or int(f[2], 16) != 0:
                continue
            tot["rx_bytes"] += int(f[5]); tot["rx_packets"] += int(f[6]); tot["tx_bytes"] += int(f[7]); tot["tx_packets"] += int(f[8])
        except ValueError:
            continue
        rows += 1
        ifaces.add(f[1])
    return (dict(tot, interfaces=sorted(ifaces)) if rows else None)


def _kv(line):
    return dict(re.findall(r"(\w+)=(\S+)", line))


def parse_watch(text):
    """The output of the device collector: -> {'uid', 'samples', 'logcat', 'complete', 'problems'}. Each sample carries both clocks."""
    out = {"uid": None, "package_pids": [], "samples": [], "logcat": "", "complete": False, "problems": [], "duration": None, "interval": None}
    section, cur, buf, logbuf = None, None, [], []

    def close_section():
        nonlocal buf
        if cur is not None and section in ("tcp", "tcp6", "udp", "udp6", "qtaguid"):
            cur["raw"][section] = "\n".join(buf)
        buf = []

    for line in text.splitlines():
        if line.startswith("@@watch"):
            kv = _kv(line)
            out["uid"] = int(kv["uid"]) if kv.get("uid", "").isdigit() else None
            out["duration"], out["interval"] = kv.get("duration"), kv.get("interval")
            out["host_start"] = float(kv["host_start"]) if re.fullmatch(r"\d+(\.\d+)?", kv.get("host_start", "")) else None
        elif line.startswith("@@sample"):
            kv = _kv(line)
            cur = {"n": int(kv.get("n", 0)), "host_before": float(kv["host_before"]), "host_after": float(kv["host_after"]), "device_t": None, "raw": {}}
            section = None
        elif line.startswith("@@end_sample"):
            close_section()
            if cur is not None:
                out["samples"].append(cur)
            cur, section = None, None
        elif line.startswith("@@logcat"):
            section = "logcat"
        elif line.startswith("@@pids"):
            section = "pids"
        elif line.startswith("@@end"):
            out["complete"] = True
            break
        elif line.startswith("@@") and cur is not None:
            close_section()
            section = line[2:].strip()
        elif section == "logcat":
            logbuf.append(line)
        elif section == "pids":
            out["package_pids"] = sorted({int(x) for x in line.split() if x.isdigit()})
        elif cur is not None and section is None and line.startswith("device_epoch="):
            v = line.split("=", 1)[1].strip()
            cur["device_t"] = int(v) if v.isdigit() else None
        elif cur is not None and section is not None:
            buf.append(line)
    out["logcat"] = "\n".join(logbuf)
    if not out["complete"]:
        out["problems"].append("the collector output has no end marker: the window is partial")
    if out["uid"] is None:
        out["problems"].append("the app's user id could not be read: sockets and counters cannot be attributed")
    return out


def samples_from(watch):
    """Parse the raw sections of each sample and attribute them to the app's uid. -> (samples, capabilities, clock)."""
    uid, samples, caps = watch["uid"], [], {"sockets": False, "counters": False}
    for s in watch["samples"]:
        socks, bad = [], 0
        for proto in ("tcp", "tcp6", "udp", "udp6"):
            raw = s["raw"].get(proto, "")
            if not raw.strip() or "No such file" in raw or "Permission denied" in raw:
                continue
            rows, b = parse_proc_net(raw, proto)
            bad += b
            socks += [r for r in rows if uid is not None and r["uid"] == uid]
            caps["sockets"] = True
        raw = s["raw"].get("qtaguid", "")
        ctr = None if (not raw.strip() or "No such file" in raw or "Permission denied" in raw or uid is None) else parse_qtaguid(raw, uid)
        if ctr is not None:
            caps["counters"] = True
        samples.append({"n": s["n"], "host_t": round((s["host_before"] + s["host_after"]) / 2, 3), "host_err": round((s["host_after"] - s["host_before"]) / 2, 3),
                        "device_t": s["device_t"], "sockets": socks, "counters": ctr, "unreadable_lines": bad})
    pairs = [(x["device_t"] - x["host_t"], x["host_err"]) for x in samples if x["device_t"] is not None]
    clock = None
    if pairs:
        clock = {"offset_s": round(statistics.median(p[0] for p in pairs), 3), "uncertainty_s": round(max(1.0, max(p[1] for p in pairs)) + (max(p[0] for p in pairs) - min(p[0] for p in pairs)) / 2, 3),
                 "samples": len(pairs), "definition": "device clock minus host clock, in seconds; the device reports whole seconds"}
        pts = [(x["host_t"], x["device_t"]) for x in samples if x["device_t"] is not None]
        if len(pts) >= 3 and pts[-1][0] - pts[0][0] >= 10:
            mx, my = statistics.fmean(p[0] for p in pts), statistics.fmean(p[1] for p in pts)
            den = sum((p[0] - mx) ** 2 for p in pts)
            if den:
                clock["rate"] = round(sum((p[0] - mx) * (p[1] - my) for p in pts) / den, 4)
    return samples, caps, clock


def socket_events(samples, interval):
    """One event per remote endpoint the app's connected sockets were seen with."""
    groups = {}
    for s in samples:
        for k in s["sockets"]:
            if k["proto"].startswith("tcp") and k["state"] in ("LISTEN", "CLOSE", "TIME_WAIT"):
                continue
            if k["remote"]["port"] == 0 or scope_of(k["remote"]["ip"]) == "unspecified":
                continue
            key = ("tcp" if k["proto"].startswith("tcp") else "udp", k["remote"]["ip"], k["remote"]["port"])
            g = groups.setdefault(key, {"first": s["host_t"], "last": s["host_t"], "n": 0, "states": set(), "locals": set(), "first_n": s["n"], "err": s["host_err"]})
            g["last"] = s["host_t"]; g["n"] += 1; g["states"].add(k["state"]); g["locals"].add(k["local"]["port"]); g["err"] = max(g["err"], s["host_err"])
    ev = []
    first_n = min((s["n"] for s in samples), default=None)
    for (tr, ip, port), g in groups.items():
        ev.append({"source": "sockets", "kind": "connection_seen", "t": g["first"], "t_end": g["last"], "t_basis": "host_clock", "uncertainty_s": round(float(interval or 0) + g["err"], 3),
                   "observed": {"destination": {"ip": ip, "port": port, "scope": scope_of(ip)}, "transport": tr, "states_seen": sorted(g["states"]), "local_ports_seen": len(g["locals"]),
                                "samples_seen": g["n"], "present_in_first_sample": g["first_n"] == first_n}})
    return ev


def counter_events(samples, interval):
    ev, prev = [], None
    for s in samples:
        c = s["counters"]
        if c is None:
            prev = None
            continue
        if prev is not None:
            d = {k: c[k] - prev[1][k] for k in ("rx_bytes", "rx_packets", "tx_bytes", "tx_packets")}
            if all(v >= 0 for v in d.values()) and (d["rx_bytes"] or d["tx_bytes"]):
                ev.append({"source": "counters", "kind": "traffic_delta", "t": prev[0], "t_end": s["host_t"], "t_basis": "host_clock", "uncertainty_s": round(float(interval or 0) + s["host_err"], 3),
                           "observed": dict(d, interfaces=c.get("interfaces"))})
        prev = (s["host_t"], c)
    return ev


# ---- text, URL and log sources -----------------------------------------------------------------------------------------
def url_parts(url, red):
    """Scheme, host, port, redacted path and query parameter NAMES of a URL; user information, query values and fragments are dropped."""
    try:
        u = urllib.parse.urlsplit(url.strip())
        host, port = u.hostname, u.port
    except ValueError:
        return None
    if not u.scheme or not host:
        return None
    names = sorted({k for k, _ in urllib.parse.parse_qsl(u.query, keep_blank_values=True)})
    return {"scheme": u.scheme.lower(), "host": host.lower(), "port": port, "path": red.text(u.path or "/"), "query_names": [red.text(n) for n in names],
            "had_user_info": bool(u.username or u.password)}


def _hostport(tok):
    """'host/ip:port', '/ip:port', 'host:port', 'host' -> (host, ip, port)."""
    tok = tok.strip().strip("\"'.,;)")
    host = ip = port = None
    if "/" in tok:
        host, rest = tok.split("/", 1)
        host = host or None
    else:
        rest = tok
    m = re.fullmatch(r"\[?([0-9a-fA-F:.]+?)\]?:(\d+)", rest) if rest else None
    if m and ("/" in tok or scope_of(m.group(1)) != "unknown"):
        ip, port = m.group(1), int(m.group(2))
    else:
        m2 = re.fullmatch(r"([^:\s]+):(\d+)", rest or "")
        if m2:
            host = host or m2.group(1)
            port = int(m2.group(2))
        elif rest and not host:
            host = rest
    if ip and scope_of(ip) == "unknown":
        ip = None
    return host.lower() if host else None, ip, port


LOG_THREADTIME = re.compile(r"^\s*(?P<md>\d\d-\d\d)\s+(?P<hms>\d\d:\d\d:\d\d\.\d{3})\s+(?P<pid>\d+)\s+(?P<tid>\d+)\s+(?P<lvl>[VDIWEFA])\s+(?P<tag>.+?)\s*:\s(?P<msg>.*)$")
LOG_EPOCH = re.compile(r"^\s*(?P<ep>\d{9,11}\.\d{3})\s+(?P<pid>\d+)\s+(?P<tid>\d+)\s+(?P<lvl>[VDIWEFA])\s+(?P<tag>.+?)\s*:\s(?P<msg>.*)$")
EXC = re.compile(r"^(?:Caused by:\s*|<--\s+HTTP FAILED:\s*)?(?P<exc>(?:java\.net|javax\.net\.ssl|java\.security\.cert|javax\.security\.cert|android\.net|okhttp3|com\.android\.okhttp|java\.io)\.[\w$.]*?(?:Exception|Error))\b:?\s*(?P<rest>.*)$")
EXC_KIND = (("UnknownHostException", "dns_failure"), ("UnknownServiceException", "cleartext_blocked"), ("SocketTimeoutException", "timeout"), ("ConnectTimeoutException", "timeout"),
            ("SSLPeerUnverifiedException", "tls_failure"), ("SSLHandshakeException", "tls_failure"), ("SSLException", "tls_failure"), ("CertPathValidatorException", "tls_failure"),
            ("CertificateException", "tls_failure"), ("ConnectException", "connect_failure"), ("NoRouteToHostException", "connect_failure"), ("SocketException", "network_error"),
            ("EOFException", "network_error"))
URL_RE = re.compile(r"https?://[^\s\"'<>)\]]+")
RID_RE = re.compile(r"(?i)\brequest[_-]?id[=:]\s*([A-Za-z0-9._-]{6,64})")
OK_REQ = re.compile(r"-->\s+(?P<m>[A-Z]{3,7})\s+(?P<u>https?://\S+)")
OK_RES = re.compile(r"<--\s+(?P<c>\d{3})\s+(?:[^\s/]*\s+)?(?P<u>https?://\S+?)\s+\((?P<ms>\d+)ms")


def _device_epoch(md, hms, year):
    mm, dd = int(md[:2]), int(md[3:])
    h, m, s = hms.split(":")
    d = datetime.datetime(year, mm, dd, int(h), int(m), 0, tzinfo=datetime.timezone.utc)
    return d.timestamp() + float(s)


def parse_logcat(text, red, pids=None, year=None):
    """Network-relevant lines of a bounded logcat. -> (events, mentions, stats). `pids`: keep only lines of these processes (taken from the file header when absent);
    `year`: needed for a log without epoch timestamps (the device clock is read as written, in the time zone it printed)."""
    if pids is None:
        m = re.search(r"process ids \[([\d, ]*)\]", text[:600])
        pids = {int(x) for x in re.findall(r"\d+", m.group(1))} if m else None
    events, mentions, stats, pending = [], [], {"lines": 0, "parsed": 0, "other_process_lines_skipped": 0, "without_timestamp_year": 0}, []
    seen_exc = set()
    for n, line in enumerate(text.splitlines(), 1):
        stats["lines"] += 1
        m = LOG_EPOCH.match(line)
        t_dev, clock_text = None, None
        if m:
            t_dev, clock_text = float(m.group("ep")), None
        else:
            m = LOG_THREADTIME.match(line)
            if not m:
                continue
            clock_text = f"{m.group('md')} {m.group('hms')}"
            if year is not None:
                t_dev = _device_epoch(m.group("md"), m.group("hms"), year)
            else:
                stats["without_timestamp_year"] += 1
        stats["parsed"] += 1
        pid = int(m.group("pid"))
        if pids is not None and pid not in pids:
            stats["other_process_lines_skipped"] += 1
            continue
        tag, msg = m.group("tag").strip(), m.group("msg")
        base = {"source": "logcat", "t": None, "t_device": t_dev, "t_basis": "device_clock", "evidence": {"file": "logcat", "line": n}, "process": {"pid": pid, "tid": int(m.group("tid")), "tag": tag}}
        if clock_text:
            base["evidence"]["device_clock_text"] = clock_text
        q = OK_REQ.search(msg)
        if q:
            up = url_parts(q.group("u"), red)
            if up:
                rid = RID_RE.search(msg)
                pending.append((int(m.group("tid")), q.group("u"), dict(base, kind="http_exchange", observed=dict({"destination": {k: up[k] for k in ("scheme", "host", "port")}, "method": q.group("m"), "path": up["path"], "query_names": up["query_names"]},
                                                                                                                 **({"request_id": rid.group(1)} if rid else {})))))
            continue
        q = OK_RES.search(msg)
        if q:
            hit = next((p for p in reversed(pending) if p[2]["process"]["pid"] == pid and p[1] == q.group("u") and "status" not in p[2]["observed"]), None)
            if hit:
                hit[2]["observed"].update(status=int(q.group("c")), duration_ms=int(q.group("ms")))
                hit[2]["t_end_device"] = t_dev
                events.append(hit[2]); pending.remove(hit)
            else:
                up = url_parts(q.group("u"), red)
                if up:
                    events.append(dict(base, kind="http_exchange", observed={"destination": {k: up[k] for k in ("scheme", "host", "port")}, "path": up["path"], "status": int(q.group("c")), "duration_ms": int(q.group("ms")), "request_line_missing": True}))
            continue
        q = EXC.match(msg.strip())
        if q:
            kind = next((k for suffix, k in EXC_KIND if q.group("exc").endswith(suffix)), None)
            if "cleartext" in q.group("rest").lower():
                kind = "cleartext_blocked"
            if kind is None:
                continue
            rest = q.group("rest")
            host = ip = port = None
            for rx in (r"Failed to connect to\s+(\S+)", r"Unable to resolve host\s+\"([^\"]+)\"", r"(?i:cleartext (?:http traffic|communication) to)\s+(\S+)\s+not permitted", r"failed to connect to\s+(\S+)", r"Connect to\s+(\S+)"):
                mm = re.search(rx, rest)
                if mm:
                    host, ip, port = _hostport(mm.group(1))
                    break
            dest = {k: v for k, v in (("host", host), ("ip", ip), ("port", port)) if v is not None}
            if ip:
                dest["scope"] = scope_of(ip)
            if msg.lstrip().startswith("<-- HTTP FAILED"):                  # an OkHttp failure line closes the request logged on the same thread
                hit = next((p for p in reversed(pending) if p[0] == int(m.group("tid")) and p[2]["process"]["pid"] == pid), None)
                if hit:
                    hit[2]["kind"] = "http_failure"
                    hit[2]["observed"].update(failure=q.group("exc").rsplit(".", 1)[-1], failure_class=q.group("exc"))
                    hit[2]["observed"]["destination"].update({k: v for k, v in dest.items() if k in ("ip", "port", "scope")})
                    hit[2]["failure_kind"] = kind
                    hit[2]["t_end_device"] = t_dev
                    events.append(hit[2]); pending.remove(hit)
                    continue
            key = (pid, q.group("exc"), host, ip, port, round(t_dev or 0))
            if key in seen_exc:
                continue
            seen_exc.add(key)
            events.append(dict(base, kind=kind, observed={"destination": dest or None, "failure": q.group("exc").rsplit(".", 1)[-1], "failure_class": q.group("exc")}))
            continue
        for u in URL_RE.findall(msg):
            up = url_parts(u, red)
            if up and len(mentions) < 200:
                mentions.append({"source": "logcat", "request": False, "t_device": t_dev, "evidence": base["evidence"], "process": base["process"],
                                 "url": {k: up[k] for k in ("scheme", "host", "port", "path", "query_names")}})
    for p in pending:                                                  # a request without a logged response
        events.append(dict(p[2], kind="http_request", observed=dict(p[2]["observed"], outcome_not_logged=True)))
    return events, mentions, stats


# ---- owner-supplied capture ------------------------------------------------------------------------------------------
def _iso_epoch(s):
    try:
        d = datetime.datetime.fromisoformat(s.replace("Z", "+00:00"))
    except (ValueError, AttributeError):
        return None
    if d.tzinfo is None:
        return None
    return d.timestamp()


def parse_har(obj, red):
    """Entries of a HAR 1.2 export. Bodies, header values, cookies and post data are never read into the result."""
    try:
        entries = obj["log"]["entries"]
    except (KeyError, TypeError):
        raise NetworkError("har_invalid", "not a HAR file: log.entries is missing")
    if not isinstance(entries, list):
        raise NetworkError("har_invalid", "log.entries is not a list")
    ev = []
    for i, e in enumerate(entries):
        req, res = e.get("request") or {}, e.get("response") or {}
        up = url_parts(req.get("url") or "", red)
        if not up:
            continue
        status = res.get("status")
        names = lambda h: sorted({str(x.get("name", "")).lower() for x in (h or []) if isinstance(x, dict) and x.get("name")})
        tm = {k: v for k, v in (e.get("timings") or {}).items() if isinstance(v, (int, float)) and v >= 0 and k in ("blocked", "dns", "connect", "ssl", "send", "wait", "receive")}
        rb = [x for x in (res.get("headersSize"), res.get("bodySize")) if isinstance(x, int) and x >= 0]
        qb = [x for x in (req.get("headersSize"), req.get("bodySize")) if isinstance(x, int) and x >= 0]
        failed = (status in (0, None)) or bool(e.get("_error") or e.get("_errorText"))
        obs = {"destination": {"scheme": up["scheme"], "host": up["host"], "port": up["port"]}, "method": str(req.get("method", "")).upper() or None, "path": up["path"], "query_names": up["query_names"],
               "status": None if status in (0, None) else int(status), "duration_ms": e.get("time") if isinstance(e.get("time"), (int, float)) and e["time"] >= 0 else None, "timings_ms": tm or None,
               "request_bytes": sum(qb) if qb else None, "response_bytes": sum(rb) if rb else None, "mime_type": red.text(str((res.get("content") or {}).get("mimeType", "")) or "") or None,
               "http_version": res.get("httpVersion") or req.get("httpVersion"), "header_names": {"request": names(req.get("headers")), "response": names(res.get("headers"))}}
        if e.get("serverIPAddress"):
            obs["destination"]["ip"] = str(e["serverIPAddress"])
        if failed:
            obs["failure"] = red.text(str(e.get("_errorText") or e.get("_error") or "no response")[:120])
        ev.append({"source": "har", "kind": "http_failure" if failed else "http_exchange", "t": _iso_epoch(e.get("startedDateTime")), "t_basis": "capture_tool_clock", "observed": obs,
                   "evidence": {"file": "har", "entry": i}})
    return ev


# ---- the record ---------------------------------------------------------------------------------------------------------
def sha256_text(text):
    return hashlib.sha256(text.encode("utf-8", "replace")).hexdigest()


def source_entry(kind, name, text, **extra):
    return dict({"kind": kind, "name": name, "sha256": sha256_text(text), "bytes": len(text.encode("utf-8", "replace")), "note": SOURCE_NOTES.get(kind)}, **extra)


def _field_presence(ev):
    o = ev.get("observed") or {}
    d = o.get("destination") or {}
    return {"destination_host": bool(d.get("host")), "destination_ip": bool(d.get("ip")), "port": d.get("port") is not None, "method": bool(o.get("method")),
            "path": bool(o.get("path")), "status": o.get("status") is not None, "timing": o.get("duration_ms") is not None or "rx_bytes" in o or bool(o.get("timings_ms")),
            "bytes": any(o.get(k) is not None for k in ("rx_bytes", "tx_bytes", "request_bytes", "response_bytes")), "failure": bool(o.get("failure"))}


def repetition(events, min_repeats=3):
    """Destinations seen more than once (events closer than 1 s count as one occurrence), on the host clock where known, else on the device clock. Observed repetition only."""
    g = {}
    for e in events:
        k = _dest_key(e)
        t = e.get("t") if e.get("t") is not None else e.get("t_device")
        if k and t is not None:
            g.setdefault(k, []).append(t)
    out = []
    for k, ts in g.items():
        ts.sort()
        on = [ts[0]]
        for t in ts[1:]:
            if t - on[-1] > 1.0:
                on.append(t)
        gaps = [b - a for a, b in zip(on, on[1:])]
        med = statistics.median(gaps) if gaps else None
        if len(on) >= 2:
            out.append({"destination": k, "occurrences": len(on), "median_interval_s": round(med, 2), "periodic": bool(len(on) >= min_repeats and med > 0 and max(abs(x - med) for x in gaps) <= 0.25 * med),
                        "basis": "observed repetition; periodic is inferred from the spacing"})
    return sorted(out, key=lambda r: (-r["occurrences"], r["destination"]))


def build_record(label, package, sources, events, mentions=(), clock=None, observation=None, source_status=None, extra_limitations=(), collected_at=None, red=None, schema=SCHEMA):
    """The `me.network/1` record. Events are ordered by time and numbered; the capability table says which source gave which field."""
    red = red or me_redact.Redactor()
    evs = []
    for e in events:
        e = dict(e)
        if e.get("t") is None and e.get("t_device") is not None and clock:
            e["t"] = round(e["t_device"] - clock["offset_s"], 3)
            e["t_basis"] = "device_clock_aligned"
            e["uncertainty_s"] = clock["uncertainty_s"]
            if e.get("t_end_device") is not None:
                e["t_end"] = round(e["t_end_device"] - clock["offset_s"], 3)
        evs.append(e)
    evs.sort(key=lambda e: (e["t"] if e.get("t") is not None else (e.get("t_device") or 0), e["source"]))
    for i, e in enumerate(evs, 1):
        e["id"] = f"N{i:04d}"
    cap = {f: sorted({e["source"] for e in evs if _field_presence(e)[f]}) for f in FIELDS}
    dests = {}
    for e in evs:
        d = (e.get("observed") or {}).get("destination")
        if d:
            k = f"{d.get('host') or d.get('ip')}:{d.get('port') if d.get('port') is not None else '?'}"
            x = dests.setdefault(k, {"events": 0, "kinds": {}, "methods": [], "statuses": [], "failures": []})
            x["events"] += 1
            x["kinds"][e["kind"]] = x["kinds"].get(e["kind"], 0) + 1
            o = e["observed"]
            for key, fld in (("methods", "method"), ("statuses", "status"), ("failures", "failure")):
                if o.get(fld) is not None and o[fld] not in x[key]:
                    x[key].append(o[fld])
    lim = list(BASE_LIMITATIONS) + [x for x in extra_limitations if x]
    rec = {"schema": schema, "label": label, "package": package, "collected_at": collected_at, "clock": clock, "observation": observation or {},
           "sources": list(sources), "source_status": source_status or {}, "events": evs, "mentions": list(mentions),
           "summary": {"events": len(evs), "by_kind": {k: sum(1 for e in evs if e["kind"] == k) for k in sorted({e["kind"] for e in evs})}, "destinations": dests, "mentions": len(mentions), "repeated": repetition(evs)},
           "capabilities": cap, "omitted": ["request and response bodies", "header values", "cookies", "query-string values", "URL user information"],
           "redaction": red.report(), "limitations": lim}
    rec["id"] = "NW-" + hashlib.sha256(json.dumps({k: rec[k] for k in ("label", "package", "sources", "events")}, sort_keys=True).encode()).hexdigest()[:8]
    return rec


def build_from_watch(watch_text, label, package, year=None, secrets=(), collected_at=None):
    """Record from the device collector's raw output (`me_lifecycle.Ops.network_watch`)."""
    red = me_redact.Redactor(secrets)
    w = parse_watch(watch_text)
    samples, caps, clock = samples_from(w)
    ev = socket_events(samples, w["interval"]) + counter_events(samples, w["interval"])
    logev, mentions, st = parse_logcat(w["logcat"], red, set(w["package_pids"]) if w["package_pids"] else None, year)
    sources = [source_entry("sockets", "samples", watch_text, samples=len(samples), interval_s=w["interval"], uid=w["uid"]),
               source_entry("logcat", "logcat", w["logcat"], **st)]
    status = {"sockets": "collected" if caps["sockets"] else "unavailable", "counters": "collected" if caps["counters"] else "unavailable", "logcat": "collected" if w["logcat"].strip() else "unavailable",
              "har": "not_collected: needs an authorized capture (proxy and certificate); see setup/PHASE9_SCOPE.md"}
    lim = list(w["problems"])
    if not caps["counters"]:
        lim.append("per-uid traffic counters were not readable on this device: byte volumes are not available")
    if not caps["sockets"]:
        lim.append("the kernel socket tables were not readable: no connection list is available")
    if clock is None:
        lim.append("the device clock was not read: log events cannot be placed on the host clock")
    elif clock.get("rate") is not None and abs(clock["rate"] - 1) > 0.01:
        lim.append(f"the device clock ran at {clock['rate']} times the host clock during the window: the offset is valid only near the samples")
    if st["without_timestamp_year"]:
        lim.append("log lines without an epoch timestamp need the device year; they were not placed in time")
    obs = {"host_start": w.get("host_start"), "host_end": samples[-1]["host_t"] if samples else None, "sample_count": len(samples), "app_pids": w["package_pids"]}
    return build_record(label, package, sources, ev + logev, mentions, clock, obs, status, lim, collected_at, red)


def build_from_files(label, package, logcat=None, har=None, year=None, clock_offset_s=None, clock_uncertainty_s=None, secrets=(), collected_at=None):
    """Record from existing evidence files (a logcat text file, a HAR export). A device clock offset (device minus host, seconds) is needed to place log events on the host clock."""
    red = me_redact.Redactor(secrets)
    ev, mentions, sources, status, lim, clock = [], [], [], {}, [], None
    if logcat:
        text = open(logcat, encoding="utf-8", errors="replace").read()
        le, mentions, st = parse_logcat(text, red, None, year)
        ev += le
        sources.append(source_entry("logcat", os.path.basename(logcat), text, **st))
        status["logcat"] = "collected"
        if clock_offset_s is not None:
            clock = {"offset_s": float(clock_offset_s), "uncertainty_s": float(clock_uncertainty_s if clock_uncertainty_s is not None else 5.0), "samples": 0,
                     "definition": "device clock minus host clock, in seconds; supplied by the operator, not measured during this collection"}
        else:
            lim.append("no device clock offset was given: log events carry the device clock only and cannot be linked to actions")
        if st["without_timestamp_year"]:
            lim.append("log lines without an epoch timestamp need the device year (--year); they were not placed in time")
        if st["other_process_lines_skipped"]:
            lim.append(f"{st['other_process_lines_skipped']} log lines of other processes were skipped")
    if har:
        text = open(har, encoding="utf-8").read()
        try:
            ev += parse_har(json.loads(text), red)
        except ValueError:
            raise NetworkError("har_invalid", "the HAR file is not valid JSON")
        sources.append(source_entry("har", os.path.basename(har), text))
        status["har"] = "collected"
        lim.append("HAR times are the capture tool's clock; they are treated as the host clock only if the tool ran on the host (not verified)")
    if not sources:
        raise NetworkError("usage_error", "give at least one source file")
    return build_record(label, package, sources, ev, mentions, clock, {}, status, lim, collected_at, red)


def validate(rec, secrets=()):
    """Structural and consistency problems of a record (empty list: consistent). It does not prove that the evidence is complete."""
    p = []
    if not isinstance(rec, dict) or rec.get("schema") not in (SCHEMA, SCHEMA2):
        return ["schema is not " + SCHEMA + " or " + SCHEMA2]
    ids = [e.get("id") for e in rec.get("events", [])]
    if len(ids) != len(set(ids)):
        p.append("event ids are not unique")
    for e in rec.get("events", []):
        if not re.fullmatch(r"N\d{4,}", str(e.get("id"))):
            p.append(f"bad event id {e.get('id')}")
        if e.get("source") not in SOURCE_NOTES:
            p.append(f"{e.get('id')}: unknown source {e.get('source')}")
        if not isinstance(e.get("observed"), dict):
            p.append(f"{e.get('id')}: no observed facts")
        for bad in ("link", "inferred", "action", "action_id", "causes", "purpose"):
            if bad in e:
                p.append(f"{e.get('id')}: inferred field '{bad}' inside an observed event")
        if e.get("t") is None and e.get("t_device") is None:
            p.append(f"{e.get('id')}: no time")
        if e.get("source") == "proxy" and not e.get("flow_id") and e.get("kind") not in ("connection_seen", "tls_failure"):          # connection-level events have no flow
            p.append(f"{e.get('id')}: a proxy event needs its flow_id")
        if e.get("t_basis") not in ("host_clock", "device_clock", "device_clock_aligned", "capture_tool_clock", "capture_host_clock"):
            p.append(f"{e.get('id')}: bad time basis")
    for s in rec.get("sources", []):
        if not re.fullmatch(r"[0-9a-f]{64}", str(s.get("sha256"))):
            p.append(f"source {s.get('name')}: sha256 missing")
    if not rec.get("limitations"):
        p.append("limitations are empty")
    chk = me_redact.Redactor(secrets, emails=True)
    blob = json.dumps({"events": rec.get("events"), "mentions": rec.get("mentions")})
    if chk.obj(json.loads(blob)) != json.loads(blob):
        p.append("a value in the events still matches a secret, token shape or e-mail pattern")
    return p


# ---- correlation with an exploration run --------------------------------------------------------------------------------
def _strp(s):
    for f in ("%Y-%m-%dT%H:%M:%S%z",):
        try:
            return datetime.datetime.strptime(s, f).timestamp()
        except (ValueError, TypeError):
            pass
    return None


def load_actions(run_dir):
    acts, p = [], os.path.join(run_dir, "actions", "actions.jsonl")
    if not os.path.isfile(p):
        raise NetworkError("run_invalid", "the run has no actions/actions.jsonl")
    for line in open(p, encoding="utf-8"):
        try:
            a = json.loads(line)
        except ValueError:
            continue
        t = _strp(a.get("t"))
        el = a.get("element") or {}
        if t is None or not a.get("id"):
            continue
        acts.append({"id": a["id"], "t": t, "type": a.get("type"), "outcome": a.get("outcome"), "label": el.get("label") or el.get("text") or el.get("desc") or "", "from": a.get("from"), "to": a.get("to")})
    acts.sort(key=lambda a: a["t"])
    man = {}
    try:
        man = json.load(open(os.path.join(run_dir, "manifest.json")))
    except (OSError, ValueError):
        pass
    return acts, _strp(man.get("started_at")), _strp(man.get("finished_at"))


def event_time(e, offset=None):
    """(host time, uncertainty, basis) of an event, or (None, None, reason)."""
    if e.get("t") is not None:
        return e["t"], e.get("uncertainty_s") or 0.0, e.get("t_basis")
    if e.get("t_device") is not None and offset is not None:
        return e["t_device"] - offset, 5.0, "device_clock_offset_given"
    return None, None, "device_clock_not_aligned"


def _dest_key(e):
    d = (e.get("observed") or {}).get("destination")
    return None if not d else f"{d.get('host') or d.get('ip')}:{d.get('port') if d.get('port') is not None else '?'}"


CAPTURE_CLOCK_BASES = ("capture_host_clock", "host_clock", "device_clock_aligned")


def capture_clock_offsets(run_dir):
    """The host-minus-ME clock offsets a capture measured for this run (network/capture-summary.json), as {basis: offset_s} plus an uncertainty, or None. Actions are stamped by the ME machine and proxy events by the capture host; when the two clocks differ the offset is needed to compare them."""
    try:
        c = json.load(open(os.path.join(run_dir, "network", "capture-summary.json"), encoding="utf-8")).get("clock") or {}
        offs = c.get("offsets_host_minus_me_s") or {}
        out = {b: offs[b] for b in CAPTURE_CLOCK_BASES if isinstance(offs.get(b), (int, float))}
        if "device_clock_aligned" not in out and "host_clock" in out:
            out["device_clock_aligned"] = out["host_clock"]
        return {"offsets": out, "uncertainty_s": float(c.get("uncertainty_s") or 0.0), "source": "network/capture-summary.json"} if out else None
    except (OSError, ValueError):
        return None


def correlate(rec, run_dir, lookback=10.0, settle=3.0, offset=None, expect=None, min_repeats=3, clock=None):
    """Temporal correlation of a record's events with the actions of a run. Every link is inferred and carries its basis, confidence and reasons.
    clock: optional {"offsets": {basis: host-minus-ME seconds}, "uncertainty_s": s}; event times are then compared in the ME clock domain (me_time = event time - offset) with the offset's uncertainty added."""
    acts, run_start, run_end = load_actions(run_dir)
    if not acts:
        raise NetworkError("run_invalid", "the run has no timed actions")
    wins = []
    for i, a in enumerate(acts):
        start = max(acts[i - 1]["t"] if i else (run_start if run_start is not None else a["t"] - lookback), a["t"] - lookback)
        wins.append({"action": a["id"], "start": start, "end": a["t"] + settle})
    first_start = wins[0]["start"]
    placed = []
    cl_offs = (clock or {}).get("offsets") or {}
    cl_unc = float((clock or {}).get("uncertainty_s") or 0.0)
    for e in rec["events"]:
        t, u, basis = event_time(e, offset)
        if t is not None and basis in cl_offs:
            t, u = t - cl_offs[basis], (u or 0.0) + cl_unc
        placed.append((e, t, u, basis))
    obs = rec.get("observation") or {}
    span = [x - cl_offs.get("host_clock", 0.0) for x in (obs.get("host_start"), obs.get("host_end")) if x is not None] or [t for _, t, _, _ in placed if t is not None]
    idle = 0.0
    if len(span) >= 2:
        lo, hi = min(span), max(span)
        cover = sum(max(0.0, min(hi, w["end"]) - max(lo, w["start"])) for w in wins)
        idle = max(0.0, (hi - lo) - cover)
    rows, by_action, groups = [], {a["id"]: [] for a in acts}, {}
    for e, t, u, basis in placed:
        row = {"event": e["id"], "source": e["source"], "kind": e["kind"], "destination": _dest_key(e), "time_basis": basis, "host_time": None if t is None else round(t, 3)}
        if t is None:
            row.update(classification="time_unaligned", actions=[], confidence=None, reasons=["the event has only the device clock and no offset to the host clock is known"])
        else:
            hit = [w["action"] for w in wins if w["start"] - u <= t <= w["end"] + u]
            if len(hit) == 1:
                row.update(classification="linked_candidate", actions=hit)
            elif len(hit) > 1:
                row.update(classification="ambiguous", actions=hit, confidence="low", reasons=["the event falls in the windows of several actions"])
            elif run_start is not None and t + u < run_start:
                row.update(classification="before_run_start", actions=[], reasons=["before this run started: it belongs to earlier activity of the app process, not to this run"])
            elif t < first_start:
                row.update(classification="before_first_action", actions=[], reasons=["before the first action window: app launch or earlier activity, not a UI action"])
            else:
                row.update(classification="outside_action_windows", actions=[], reasons=["between or after the action windows"])
        row.setdefault("confidence", None)
        row.setdefault("reasons", [])
        rows.append(row)
        if row["destination"] and t is not None:
            groups.setdefault(row["destination"], []).append((t, row))
    repeated = []
    for k, items in groups.items():
        items.sort(key=lambda x: x[0])
        onsets = [items[0][0]]
        for t, _ in items[1:]:
            if t - onsets[-1] > 1.0:
                onsets.append(t)
        gaps = [b - a for a, b in zip(onsets, onsets[1:])]
        regular = len(onsets) >= min_repeats and statistics.median(gaps) > 0 and max(abs(g - statistics.median(gaps)) for g in gaps) <= 0.25 * statistics.median(gaps)
        n_idle = sum(1 for _, r in items if r["classification"] in ("before_first_action", "outside_action_windows", "before_run_start"))
        if len(onsets) >= 2 or n_idle:
            repeated.append({"destination": k, "occurrences": len(onsets), "events": [r["event"] for _, r in items], "outside_action_windows": n_idle,
                             "median_interval_s": round(statistics.median(gaps), 2) if gaps else None, "periodic": bool(regular), "basis": "inferred from timing"})
    recurring = {r["destination"] for r in repeated if r["outside_action_windows"] or r["periodic"] or r["occurrences"] >= min_repeats}
    for row in rows:
        if row["classification"] != "linked_candidate":
            continue
        a = row["actions"][0]
        same = [x for x in rows if x["destination"] and x["destination"] == row["destination"]]
        only_here = all(x["actions"] == [a] for x in same)
        if row["destination"] is None:
            row.update(confidence="low", reasons=["a traffic count has no destination: it shows that data moved in the window, not where"])
        elif row["destination"] in recurring:
            row.update(confidence="low", reasons=["the destination also appears outside this action's window or repeats: it may be background traffic"])
        elif only_here and idle >= 10:
            row.update(confidence="medium", reasons=["the destination appears only in this action's window and about %d s outside the windows were observed" % idle])
        else:
            row.update(confidence="low", reasons=["the destination appears only in this window, but too little time outside the windows was observed to rule out background traffic"])
        by_action[a].append(row["event"])
    for row in rows:
        if row["classification"] == "ambiguous":
            for a in row["actions"]:
                by_action[a].append(row["event"])
    actions = [{"action": a["id"], "label": a["label"], "type": a["type"], "outcome": a["outcome"], "window": {"start": round(w["start"], 3), "end": round(w["end"], 3)}, "events": by_action[a["id"]],
                "note": None if by_action[a["id"]] else "no event observed in the window; this is not evidence that no request was made"} for a, w in zip(acts, wins)]
    out = {"schema": CORR_SCHEMA, "record": rec.get("id"), "run": os.path.basename(os.path.normpath(run_dir)), "parameters": {"lookback_s": lookback, "settle_s": settle, "device_clock_offset_s": offset, "min_repeats": min_repeats, "capture_clock": clock},
           "action_time_meaning": "an action's time is when its record was written, after the gesture and the capture; the window reaches back by `lookback_s` (not before the previous action) and forward by `settle_s`",
           "actions": actions, "events": rows, "repeated_or_background": repeated, "idle_seconds_observed": round(idle, 1),
           "counts": {k: sum(1 for r in rows if r["classification"] == k) for k in sorted({r["classification"] for r in rows})},
           "meaning": "Events are observed facts (see the record). Links, background labels and periodicity are inferred from timing; confidence is never high without a source that names the action.",
           "limitations": ["Linked is a candidate, not a cause: an unrelated request in the same window gets the same link.", "Clock error between sources is added to each window; coarse clocks widen it."]}
    if expect is not None:
        out["expectations"] = judge_expectations(expect, out, rec)
    return out


def judge_expectations(expect, corr, rec):
    """Operator-supplied expectations (a known action should show a matching event). The expectation file, not this module, names destinations."""
    evs = {e["id"]: e for e in rec["events"]}
    res = []
    for x in expect:
        acts = [a for a in corr["actions"] if (not x.get("action") or a["action"] == x["action"]) and (not x.get("label_regex") or re.search(x["label_regex"], a["label"] or ""))]
        got, amb = [], []
        for a in acts:
            for eid in a["events"]:
                row = next(r for r in corr["events"] if r["event"] == eid)
                o = evs[eid]["observed"]
                d = o.get("destination") or {}
                ok = (not x.get("destination_regex") or re.search(x["destination_regex"], f"{d.get('host') or ''} {d.get('ip') or ''}")) and (not x.get("method") or o.get("method") == x["method"]) \
                    and (x.get("status") is None or o.get("status") == x["status"]) and (not x.get("kind") or evs[eid]["kind"] == x["kind"])
                if ok:
                    (amb if row["classification"] == "ambiguous" else got).append({"action": a["action"], "event": eid, "confidence": row["confidence"]})
        verdict = "matched" if len(got) >= x.get("min_events", 1) else ("matched_ambiguous" if amb else ("no_action_matched" if not acts else "not_observed"))
        res.append({"id": x.get("id"), "verdict": verdict, "matches": got, "ambiguous_matches": amb, "actions_considered": [a["action"] for a in acts],
                    "meaning": "not_observed means no matching event was seen in the window of the action; it does not mean the request did not happen"})
    return res


def render_summary(rec, corr=None):
    L = [f"# Network discovery: {rec.get('label')} ({rec.get('id')})", "",
         f"Events: {rec['summary']['events']} ({', '.join(f'{k} {v}' for k, v in rec['summary']['by_kind'].items()) or 'none'}); log mentions that are not requests: {rec['summary']['mentions']}", ""]
    if rec["summary"]["destinations"]:
        L += ["## Destinations observed", ""]
        for k, v in sorted(rec["summary"]["destinations"].items()):
            L.append(f"- `{k}`: {v['events']} event(s), {', '.join(f'{a} {b}' for a, b in v['kinds'].items())}" + (f"; failures {', '.join(v['failures'])}" if v["failures"] else "") + (f"; statuses {v['statuses']}" if v["statuses"] else ""))
        L.append("")
    L += ["## What each source could show", ""] + [f"- {f}: {', '.join(s) or 'no source gave it'}" for f, s in rec["capabilities"].items()] + [""]
    if corr:
        L += ["## Actions and linked events (inferred from timing)", ""]
        for a in corr["actions"]:
            L.append(f"- {a['action']} {a['label']!r}: " + (", ".join(a["events"]) if a["events"] else "no event observed in the window"))
        L.append("")
    L += ["## Limitations", ""] + [f"- {x}" for x in rec["limitations"]]
    return "\n".join(L) + "\n"


# ---- Phase 9 capture: proxy flows, attribution, inventory, correlation with action intervals ------------------------------------
DIAGNOSES = ({"hypothesis": "ca_not_trusted_by_app", "note": "the app or the device does not trust the proxy CA (not installed, or the app ignores user CAs)"},
             {"hypothesis": "certificate_pinning", "note": "the app pins its server certificate or key"},
             {"hypothesis": "custom_trust_configuration", "note": "the app uses its own trust store or network security configuration"})


def flows_to_events(flows, connections=(), host_offset_note=None, request_id_header=None, package_headers=None):
    """Events from the capture addon's flow records (me.netflow/1) and connection metadata. Times stay on the capture host's clock (`capture_host_clock`); bodies stay in the flow file."""
    ev = []
    for f in flows:
        rq, rs = f.get("request") or {}, f.get("response")
        hdr = lambda side: sorted({str(h[0]).lower() for h in (side or {}).get("headers", [])})
        o = {"destination": {"scheme": rq.get("scheme"), "host": rq.get("host"), "port": rq.get("port"), **({"ip": f["server"]["ip"]} if (f.get("server") or {}).get("ip") else {})},
             "method": rq.get("method"), "path": rq.get("path"), "query_names": rq.get("query_names", []), "status": rs.get("status") if rs else None, "duration_ms": f.get("duration_ms"),
             "http_version": (rs or rq).get("http_version"), "header_names": {"request": hdr(rq), "response": hdr(rs)}, "decryption": f.get("decryption"),
             "request_bytes": (rq.get("body") or {}).get("encoded_bytes_total"), "response_bytes": ((rs or {}).get("body") or {}).get("encoded_bytes_total"),
             "bodies": {"request": {k: v for k, v in (rq.get("body") or {}).items() if k != "text"}, "response": {k: v for k, v in ((rs or {}).get("body") or {}).items() if k != "text"}},
             "content_type": ((rs or {}).get("body") or {}).get("content_type")}
        if rs and rs.get("redirect"):
            o["redirect"] = rs["redirect"]
        if request_id_header:
            rid = next((h[1] for h in rq.get("headers", []) if str(h[0]).lower() == request_id_header.lower() and isinstance(h[1], str) and h[1] and not h[1].startswith("<redacted")), None)
            if rid:
                o["request_id"] = rid
        if package_headers:
            names = {str(x).lower() for x in package_headers}
            dp = next((h[1] for h in rq.get("headers", []) if str(h[0]).lower() in names and isinstance(h[1], str) and h[1] and not h[1].startswith("<redacted")), None)
            if dp:
                o["declared_package"] = dp[:200]
        if f.get("routed_to"):
            o["routed_to"] = f["routed_to"]
        if f.get("error"):
            o["failure"] = f["error"].get("message")
        if f.get("excluded_by_policy"):
            o["excluded_by_policy"] = True
        ev.append({"source": "proxy", "kind": "http_exchange" if rs else "http_failure", "t": rq.get("t_start") or f.get("t_seen"), "t_end": (rs or {}).get("t_end"), "t_basis": "capture_host_clock",
                   "flow_id": f.get("flow_id"), "raw_id_hash": f.get("raw_id_hash"), "observed": o, "evidence": {"file": "flows.jsonl", "flow_id": f.get("flow_id")}, "client": (f.get("client") or {}).get("address")})
    seen = set()
    closed = {}                                                                    # (server, client) -> the close record of that upstream connection
    for c in connections:
        if c.get("event") == "server_disconnected":
            closed[(tuple(c.get("server") or []), tuple(c.get("client") or []))] = c
    for c in connections:
        srv = c.get("server") or [None, None]
        if c.get("event") == "tls_failed_client":
            ev.append({"source": "proxy", "kind": "tls_failure", "t": c["t"], "t_basis": "capture_host_clock", "flow_id": None,
                       "observed": {"destination": {"host": c.get("sni") or srv[0], "port": srv[1]}, "failure": c.get("error") or "client TLS handshake failed", "decryption": "failed",
                                    "diagnosis": [dict(d, supported_by=[], status="unproven") for d in DIAGNOSES], "diagnosis_note": "a TLS failure alone does not show certificate pinning"}, "evidence": {"file": "connections.jsonl"}})
        elif c.get("event") == "server_connected":
            key = (tuple(srv), tuple(c.get("client") or []))
            if key in seen:
                continue
            seen.add(key)
            cl = closed.get(key)
            obs = {"destination": {"host": c.get("sni") or (srv[0] if srv[0] and not re.fullmatch(r"[0-9.:a-f]+", str(srv[0])) else None), "ip": srv[0] if srv[0] and re.fullmatch(r"[0-9.:a-f]+", str(srv[0])) else None, "port": srv[1]},
                   "decryption": "metadata_only"}
            if cl:                                                                 # close record: duration and whether any HTTP message was inspected on this connection
                obs["duration_s"] = cl.get("duration_s")
                obs["http_messages_seen"] = cl.get("flows_seen")
                obs["inspection"] = "payload_not_inspected (passthrough or no HTTP message seen)" if not cl.get("flows_seen") else "http_messages_inspected_see_exchanges"
                obs["bytes"] = "unavailable (not exposed by the proxy for connections it relays without inspection)"
                if cl.get("error"):
                    obs["failure"] = cl["error"]
            ev.append({"source": "proxy", "kind": "connection_seen", "t": c["t"], "t_end": (cl or {}).get("t"), "t_basis": "capture_host_clock", "flow_id": None,
                       "observed": obs, "evidence": {"file": "connections.jsonl"}})
    return ev


def attribute(events, tol_s=2.0, window_s=10.0, same_clock_domain=True, package=None):
    """Package attribution of proxy events, kept apart from the events. verified: the app's own log names the same method, host and path at about the same time (a hostname and a time alone
    are never enough); inferred: the app's own logs or sockets show the same destination near that time; unknown otherwise. -> {event id: {state, basis, evidence}}"""
    app = [e for e in events if e["source"] in ("logcat", "sockets")]
    out = {}
    for e in events:
        if e["source"] != "proxy":
            continue
        o, d = e["observed"], (e["observed"].get("destination") or {})
        t = e.get("t") if same_clock_domain else None
        res = {"state": "unknown", "basis": "a device-wide proxy carries traffic of every app and service; nothing ties this exchange to the package", "evidence": []}
        if t is not None and d.get("host"):
            ver = [a["id"] for a in app if a["source"] == "logcat" and o.get("request_id") and a["observed"].get("request_id") == o.get("request_id") and a["observed"].get("method") == o.get("method") and o.get("method")
                   and (a["observed"].get("destination") or {}).get("host") == d["host"] and a["observed"].get("path") == o.get("path") and a.get("t") is not None and abs(a["t"] - t) <= tol_s + (a.get("uncertainty_s") or 0)]
            inf = [a["id"] for a in app if (a["observed"].get("destination") or {}).get("host") == d["host"] and a.get("t") is not None and abs(a["t"] - t) <= window_s]
            if ver:
                res = {"state": "verified", "basis": "the app's own log line carries the same unique request identifier as the proxied exchange, with the same method, host and path", "evidence": ver[:5]}
            elif inf:
                res = {"state": "inferred", "basis": "the app's own logs or sockets show the same destination near this time; this does not identify the exchange", "evidence": inf[:5]}
        if res["state"] not in ("verified",) and package and o.get("declared_package") == package:
            res = {"state": "declared_by_request", "basis": "the request itself names this package in a header the client sent (configured in the policy). It separates this request from other apps' traffic but is a client-supplied claim: it is not the app's own log of the exchange and not proof against a client that sets it falsely", "evidence": [e["id"]]}
        out[e["id"]] = res
    return out


_UUID = re.compile(r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$")


def _seg_class(seg):
    if re.fullmatch(r"\d+", seg):
        return "int"
    if _UUID.match(seg):
        return "uuid"
    if re.fullmatch(r"[0-9a-fA-F]{16,}", seg):
        return "hex"
    if len(seg) >= 22 and re.fullmatch(r"[A-Za-z0-9_-]+", seg) and re.search(r"\d", seg) and re.search(r"[A-Za-z]", seg):
        return "token"
    return None


_UNRESERVED = set("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-._~")


def canon_path(path):
    """Comparison form of a URL path: percent-escapes of unreserved characters and of ':' and '@' (legal inside a segment) become the character, other escapes keep their meaning with upper-case hex. "%2F" stays an escape: it is not a path separator."""
    def fix(m):
        ch = chr(int(m.group(1), 16))
        return ch if (ch in _UNRESERVED or ch in ":@") else "%" + m.group(1).upper()
    return re.sub(r"%([0-9A-Fa-f]{2})", fix, path)


def pair_app_log_with_proxy(ex, window=15.0):
    """One-to-one pairing of an app-logged request with the proxy exchange it corroborates: same method, host and path, nearest in time within `window` seconds, each side used once. Exchanges that do not pair stay separate; matching method and path alone never merges anything.
    -> {log event id: proxy event id}"""
    prox = [e for e in ex if e["source"] == "proxy"]
    logs = sorted([e for e in ex if e["source"] == "logcat" and e.get("t") is not None], key=lambda e: e["t"])
    used, out = set(), {}

    def ident(e):
        o, d = e["observed"], e["observed"].get("destination") or {}
        return (o.get("method"), d.get("host") or d.get("ip"), canon_path(o.get("path") or "/"))
    for lg in logs:
        best = None
        for pe in prox:
            if pe["id"] in used or pe.get("t") is None or ident(pe) != ident(lg):
                continue
            dt = abs(pe["t"] - lg["t"])
            if dt <= window and (best is None or dt < best[0]):
                best = (dt, pe)
        if best:
            used.add(best[1]["id"])
            out[lg["id"]] = best[1]["id"]
    return out


def build_inventory(events, correlation=None, attribution=None, flow_events_only=True):
    """Observed endpoints from proxy exchanges (and app-logged requests): grouped by method, host and path. A path segment becomes a placeholder only when at least two different values
    were observed in that position; a single observation stays literal. Everything here is observed; inferred endpoints are not produced."""
    outside = {r["event"] for r in (correlation or {}).get("events", []) if r.get("class") in ("before_run_start", "after_run_end")}      # earlier or later activity of the app process is not this run's
    ex = [e for e in events if e["kind"] in ("http_exchange", "http_failure", "http_request") and (e["observed"].get("method")) and e["id"] not in outside]
    paired = pair_app_log_with_proxy(ex)                                   # app-log rows that only corroborate a proxy exchange: kept as evidence, not counted as another exchange
    corro = {}
    for lid, pid in paired.items():
        corro.setdefault(pid, []).append(lid)
    all_rows = ex
    ex = [e for e in ex if e["id"] not in paired]
    groups = {}
    for e in ex:
        o, d = e["observed"], e["observed"].get("destination") or {}
        path = canon_path(o.get("path") or "/")
        segs = [x for x in path.split("/")]
        skel = "/".join("{" + c + "}" if (c := _seg_class(x)) else x for x in segs)
        key = (o["method"], d.get("scheme"), d.get("host") or d.get("ip"), d.get("port"), skel)
        groups.setdefault(key, []).append(e)
    by_event = {}
    if correlation:
        for r in correlation.get("events", []):
            by_event[r["event"]] = r
    inv = []
    for (method, scheme, host, port, skel), evs in sorted(groups.items(), key=lambda kv: (kv[0][2] or "", kv[0][4], kv[0][0])):
        concrete = sorted({canon_path(x["observed"].get("path") or "/") for x in evs})
        normalized = "{" in skel and len(concrete) >= 2
        pattern = skel if normalized else (concrete[0] if len(concrete) == 1 else None)
        entries = [(pattern, evs)] if pattern else [(c, [x for x in evs if canon_path(x["observed"].get("path") or "/") == c]) for c in concrete]
        for pat, es in entries:
            st, dur, ct, dec, atts, assoc = {}, [], set(), {}, {}, {}
            qn = set()
            for x in es:
                o = x["observed"]
                sk = "none" if o.get("status") is None else str(o["status"])
                st[sk] = st.get(sk, 0) + 1
                if o.get("duration_ms") is not None:
                    dur.append(o["duration_ms"])
                if o.get("content_type"):
                    ct.add(o["content_type"].split(";")[0])
                dec[o.get("decryption") or x["source"]] = dec.get(o.get("decryption") or x["source"], 0) + 1
                qn.update(o.get("query_names") or [])
                a = (attribution or {}).get(x["id"], {}).get("state")
                if a:
                    atts[a] = atts.get(a, 0) + 1
                r = by_event.get(x["id"])
                if r and r.get("actions"):
                    for aid in r["actions"]:
                        assoc.setdefault(aid, set()).add(r["class"])
            cor = [lid for x in es for lid in corro.get(x["id"], [])]
            cts = sorted(ct)
            cclass = "unknown" if not cts else ("media_static" if all(c.startswith(("image/", "audio/", "video/", "font/")) for c in cts) else "api_like")
            inv.append({"endpoint": f"E{len(inv) + 1:03d}", "kind": "observed", "content_class": cclass,
                        "sources": {"proxy": sum(1 for x in es if x["source"] == "proxy"), "app_log_only": sum(1 for x in es if x["source"] != "proxy"), "app_log_corroborating_proxy_exchanges": len(cor)},
                        "corroborating_app_log_events": cor[:30], "method": method, "scheme": scheme, "host": host, "port": port, "path_pattern": pat,
                        "normalization": ({"applied": True, "distinct_paths_observed": len(concrete), "rule": "segments that are integers, UUIDs, long hex strings or long identifier-like tokens, replaced only because two or more different values were observed"}
                                          if normalized and pat == skel else {"applied": False, "reason": "fewer than two distinct values observed in an id-like position, or no id-like segment"}),
                        "observed_paths": (concrete if len(concrete) <= 20 else concrete[:20] + [f"... {len(concrete) - 20} more"]) if (normalized and pat == skel) else [pat],
                        "query_param_names": sorted(qn), "request_count": len(es), "response_count": sum(1 for x in es if x["observed"].get("status") is not None),
                        "status_codes": st, "failures": sum(1 for x in es if x["observed"].get("failure")),
                        "timing_ms": ({"min": min(dur), "median": statistics.median(dur), "max": max(dur)} if dur else None), "content_types": sorted(ct), "decryption": dec, "attribution": atts,
                        "actions": {k: sorted(v) for k, v in sorted(assoc.items())}, "evidence_events": [x["id"] for x in es][:30], "evidence_flows": [x.get("flow_id") for x in es if x.get("flow_id")][:30]})
    n_proxy = sum(1 for e in all_rows if e["source"] == "proxy")
    n_log = sum(1 for e in all_rows if e["source"] == "logcat")
    res_keys = {(e["observed"]["method"], (e["observed"].get("destination") or {}).get("host") or (e["observed"].get("destination") or {}).get("ip"), canon_path(e["observed"].get("path") or "/")) for e in all_rows}
    counts = {"observation_rows": len(all_rows), "proxy_exchanges": n_proxy, "app_log_observations": n_log, "app_log_paired_with_a_proxy_exchange": len(paired), "app_log_only": n_log - len(paired),
              "exchanges": len(ex), "distinct_resources": len(res_keys), "endpoint_entries": len(inv), "endpoint_entries_by_class": {c: sum(1 for x in inv if x["content_class"] == c) for c in ("api_like", "media_static", "unknown")},
              "business_apis": None}
    definitions = {"observation_rows": "every proxy exchange and every app-logged request considered, before reconciliation", "exchanges": "proxy exchanges plus app-logged requests with no proxy exchange to pair with (a paired app-log row corroborates, it is not a second exchange)",
                   "distinct_resources": "different method + host + path (query ignored; %3A and ':' are the same)", "endpoint_entries": "inventory rows: one per method + host + path pattern; a path becomes a pattern only when two or more values were seen",
                   "business_apis": "not determinable from traffic: an image URL or a repeated request is not a business API, and an entry count is not an API count (null = not counted)"}
    return {"schema": INVENTORY_SCHEMA, "counts": counts, "definitions": definitions, "endpoints": inv, "inferred_endpoints": [],
            "meaning": "Endpoints observed in captured exchanges (and requests the app logged); not a list of the application's APIs. Counts are of what was seen; encrypted or bypassing traffic is absent. Nothing here is inferred except path normalization, which states its evidence."}


def correlate_capture(rec, run_dir, attribution=None, offsets=None, uncertainty_s=1.0, lookback=10.0, settle=3.0, min_repeats=3):
    """Link events to the actions of a run. Action boundaries come from the gesture start and end times when the action record has them (`t_start`, `t_end`); otherwise from the record time,
    which is written after the gesture and the capture, with a look-back window. Classes: directly_correlated (the app's own log names the exchange AND exactly one action interval fits AND the
    destination is not seen outside action intervals), temporally_associated, background, unknown. None of them states a cause. `offsets`: {basis: host-minus-ME-machine seconds}."""
    acts, run_start, run_end = load_actions(run_dir)
    raw = {}
    pth = os.path.join(run_dir, "actions", "actions.jsonl")
    for line in open(pth, encoding="utf-8"):
        try:
            a = json.loads(line)
            raw[a["id"]] = a
        except (ValueError, KeyError):
            pass
    offsets = offsets or {}
    iv = []
    for i, a in enumerate(acts):
        r = raw.get(a["id"], {})
        if isinstance(r.get("t_start"), (int, float)) and isinstance(r.get("t_end"), (int, float)):
            s0, s1, basis = r["t_start"], r["t_end"], "gesture_start_end"
        else:
            prev = acts[i - 1]["t"] if i else (run_start if run_start is not None else a["t"] - lookback)
            s0, s1, basis = max(prev, a["t"] - lookback), a["t"], "record_time_lookback (record time is after the gesture and the capture)"
        iv.append({"action": a["id"], "label": a["label"], "type": a["type"], "from": a["from"], "to": a["to"], "start": s0, "end": s1 + settle, "gesture_end": s1, "basis": basis})
    first = min(x["start"] for x in iv)

    series = offsets.get("series") or []

    def offset_at(t_host, base):
        if len(series) < 2:
            return base
        est = t_host - base                                              # first estimate of the ME-clock time, then the offset measured around that time
        if est <= series[0][0]:
            return series[0][1]
        if est >= series[-1][0]:
            return series[-1][1]
        for (t0, o0, _), (t1, o1, _) in zip(series, series[1:]):
            if t0 <= est <= t1:
                return o0 + (o1 - o0) * (est - t0) / (t1 - t0) if t1 > t0 else o0
        return base

    def me_time(e):
        if e.get("t") is None:
            return None, None
        b = e.get("t_basis")
        dom = "capture_host_clock" if b == "capture_host_clock" else "host_clock"
        if dom not in offsets and b in ("capture_host_clock",):
            return None, None
        return e["t"] - offset_at(e["t"], offsets.get(dom, 0.0)), (e.get("uncertainty_s") or 0.0) + uncertainty_s
    rows, groups = [], {}
    for e in rec["events"]:
        t, u = me_time(e)
        d = (e["observed"].get("destination") or {})
        key = f"{d.get('host') or d.get('ip')}:{d.get('port') if d.get('port') is not None else '?'}" if d else None
        row = {"event": e["id"], "source": e["source"], "kind": e["kind"], "flow_id": e.get("flow_id"), "destination": key, "time_basis": e.get("t_basis"), "me_time": None if t is None else round(t, 3)}
        if t is None:
            row.update({"class": "unknown", "actions": [], "reasons": ["the event cannot be placed on the ME clock (no clock offset or no time)"]})
        else:
            hit = [w["action"] for w in iv if w["start"] - u <= t <= w["end"] + u]
            row.update(actions=hit)
            if run_start is not None and t + u < run_start:
                row.update({"class": "before_run_start", "reasons": ["before this run started: it belongs to earlier activity of the app process (logs outlive a run), not to this run"]})
                rows.append(row)
                continue
            if run_end is not None and t - u > run_end + settle:
                row.update({"class": "after_run_end", "reasons": ["after this run ended"]})
                rows.append(row)
                continue
            if not hit:
                row.update({"class": "background", "reasons": ["outside every action interval" + (" (before the first action)" if t < first else "")]})
            else:
                row.update({"class": "temporally_associated", "reasons": ["inside an action interval; timing does not show cause"] + (["falls in the intervals of several actions"] if len(hit) > 1 else [])})
            if key and e["kind"] != "traffic_delta":
                groups.setdefault(key, []).append((t, row))
        rows.append(row)
    repeated = []
    for k, items in groups.items():
        items.sort(key=lambda x: x[0])
        on = [items[0][0]]
        for t, _ in items[1:]:
            if t - on[-1] > 1.0:
                on.append(t)
        gaps = [b - a for a, b in zip(on, on[1:])]
        med = statistics.median(gaps) if gaps else None
        idle = [r for _, r in items if r["class"] == "background"]
        periodic = bool(len(on) >= min_repeats and med and med > 0 and max(abs(g - med) for g in gaps) <= 0.25 * med)
        if len(on) >= 2 or idle:
            repeated.append({"destination": k, "occurrences": len(on), "outside_action_intervals": len(idle), "median_interval_s": round(med, 2) if med else None, "periodic": periodic, "basis": "observed repetition; periodic is inferred from spacing"})
    recurring = {r["destination"] for r in repeated if r["outside_action_intervals"] or r["periodic"]}
    att = attribution or {}
    for row in rows:
        if row["class"] != "temporally_associated":
            continue
        verified = att.get(row["event"], {}).get("state") == "verified"
        if row["destination"] in recurring:
            row["class"] = "background"
            row["reasons"].append("the destination also appears outside action intervals or repeats regularly")
        elif verified and len(row["actions"]) == 1:
            row["class"] = "directly_correlated"
            row["reasons"] = ["the app's own log names the exchange and exactly one action interval fits; this is the strongest class available and still does not prove the action caused it"]
    by_action = {w["action"]: [] for w in iv}
    for row in rows:
        for a in row["actions"]:
            by_action[a].append({"event": row["event"], "flow_id": row["flow_id"], "class": row["class"], "destination": row["destination"]})
    events = {e["id"]: e for e in rec["events"]}
    chains = []
    for w in iv:
        for l in by_action[w["action"]]:
            o = events[l["event"]]["observed"]
            chains.append({"action": w["action"], "source_state": w["from"], "destination_state": w["to"], "event": l["event"], "flow_id": l["flow_id"], "endpoint": f"{o.get('method') or ''} {l['destination']}{o.get('path') or ''}".strip(),
                           "status": o.get("status"), "class": l["class"], "attribution": att.get(l["event"], {}).get("state")})
    return {"schema": CORR2_SCHEMA, "record": rec.get("id"), "run": os.path.basename(os.path.normpath(run_dir)), "parameters": {"lookback_s": lookback, "settle_s": settle, "offsets": offsets, "uncertainty_s": uncertainty_s},
            "actions": [{"action": w["action"], "label": w["label"], "type": w["type"], "source_state": w["from"], "destination_state": w["to"], "interval": {"start": round(w["start"], 3), "end": round(w["end"], 3), "basis": w["basis"]},
                         "links": by_action[w["action"]], "note": None if by_action[w["action"]] else "no event observed in the interval; this is not evidence that no request was made"} for w in iv],
            "chains": chains, "events": rows, "repeated_or_background": repeated, "counts": {k: sum(1 for r in rows if r["class"] == k) for k in sorted({r["class"] for r in rows})},
            "meaning": "Events are observations; classes and links are inferred from timing and, where stated, the app's own log. An action marker is a boundary, not a cause."}
