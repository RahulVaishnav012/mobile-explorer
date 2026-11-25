"""Phase 9: metadata-only shareable export of a finished network capture run. Offline, standard library, read-only on the run.

Why it exists: the normal shareable `network/flows.jsonl` keeps REDACTED body text and header values. Redaction is key-name and token-shape based; it cannot recognise the same text under an innocent
field name, so it is never zero-risk. This export is the conservative alternative: it is built from a WHITELIST of fields and carries no body text, no header or cookie values, no query values, no raw
application log messages and no body hashes (a hash of a short or guessable body can confirm a guess). It keeps what is useful for review: methods, hosts, sanitized paths, query and header NAMES, status codes,
timing, sizes, completeness states, failure classes and references to the protected evidence.

What it does NOT do: it does not prove the result free of sensitive data (a host name, a path word or a query name can still be sensitive in an unusual application; the self-check below only catches
token, e-mail and secret-pair shapes); it never reads the protected store; it never modifies the run or the protected originals; it refuses an existing output directory and an output inside the run.
Incomplete, partial, unavailable and failed exchanges are carried through and counted; the export never reports "all complete" unless that is what the source says."""
import hashlib, json, os, re
import me_redact as R

SCHEMA = "me.network-metadata-export/1"
SAFE_NAME = re.compile(r"^[A-Za-z0-9_.\[\]-]{1,48}$")
HEXISH = re.compile(r"^[0-9a-fA-F-]{12,}$")
STATUS_CLASS = {1: "1xx", 2: "2xx", 3: "3xx", 4: "4xx", 5: "5xx"}
ERROR_CLASSES = (("client_disconnected", re.compile(r"(?i)client disconnect")), ("stream_reset", re.compile(r"(?i)stream reset|rst_stream|cancel")),
                 ("tls_failure", re.compile(r"(?i)\btls\b|ssl|handshake|certificate")), ("timeout", re.compile(r"(?i)time[d ]?-?out")),
                 ("connection_closed", re.compile(r"(?i)closed|reset by peer|connection (lost|aborted)")), ("server_disconnected", re.compile(r"(?i)server disconnect")))
LIMITATIONS = (
    "Metadata only: no request or response body text, no header values, no cookies, no query values, no raw application log messages and no body hashes are included. The complete originals, where they were kept, are in the protected evidence named in `evidence`.",
    "Not zero-risk: hosts, path words, query names and header names are kept as observed (after shape-based sanitizing of ids and tokens) and can still be sensitive in an unusual application; review them before sharing outside the owner's team.",
    "'Complete' means the message as the capture proxy exposed it, not wire bytes; traffic that bypassed the proxy or was pinned is invisible. The export cannot show that every application request was captured.",
    "Times are seconds after the first exchange on the capture host's clock; a sequence of times does not show which user action caused a request.")


def _sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def _tokenish(s):
    return any(p.search(s) for _, p in R.TOKEN_PATTERNS if _ != "masked_password") or bool(R.EMAIL_RE.search(s))


def sanitize_segment(seg):
    """A path segment that looks like an identifier, a token or an address is replaced by a placeholder; word-like segments stay. The file extension of a replaced segment is kept."""
    if not seg:
        return seg
    stem, dot, ext = seg.rpartition(".")
    base, tail = (stem, dot + ext) if dot and 1 <= len(ext) <= 5 and ext.isalnum() else (seg, "")
    if "@" in base or "%40" in base:
        return "{email}" + tail
    if base.isdigit():
        return "{num}" + tail
    if HEXISH.match(base):
        return "{id}" + tail
    if len(base) >= 20 and re.search(r"[A-Za-z]", base) and re.search(r"\d", base):
        return "{token}" + tail
    if _tokenish(base):
        return "{token}" + tail
    return seg


def sanitize_path(path):
    return "/".join(sanitize_segment(s) for s in (path or "").split("/"))[:300]


def safe_name(n):
    return n if isinstance(n, str) and SAFE_NAME.match(n) and not _tokenish(n) else "{name}"


def _ctype(v):
    t = (v or "").split(";")[0].strip().lower()
    return t if re.match(r"^[a-z0-9.+-]+/[a-z0-9.+*-]+$", t) else None


def error_class(err):
    if not err:
        return None
    msg = (err.get("message") if isinstance(err, dict) else str(err)) or ""
    for name, rx in ERROR_CLASSES:
        if rx.search(msg):
            return name
    return "other"


def _body(b):
    if not b:
        return None
    f = b.get("full") or {}
    ln = f.get("length_check") or {}
    return {"state": b.get("state"), "full_state": f.get("state"), "bytes_seen": f.get("bytes_seen"), "bytes_stored": f.get("bytes_stored"), "bytes_lost": f.get("bytes_lost"),
            "encoded_bytes_total": b.get("encoded_bytes_total"), "decoded_bytes": (f.get("decoded") or {}).get("bytes"), "decode_state": (f.get("decoded") or {}).get("state"),
            "content_type": _ctype(b.get("content_type")), "content_encoding": b.get("content_encoding"), "declared_length_matches": ln.get("match"), "reason": b.get("reason") or f.get("reason")}


def export_exchange(f, t0):
    rq, rs = f.get("request") or {}, f.get("response") or {}
    cl = f.get("client") or {}
    row = {"flow_id": f.get("flow_id"), "evidence_ref": f.get("full_ref"), "method": rq.get("method"), "scheme": rq.get("scheme"), "host": rq.get("host"), "port": rq.get("port"),
           "path": sanitize_path(rq.get("path")), "query_names": sorted({safe_name(n) for n in rq.get("query_names") or []}),
           "request_header_names": sorted({safe_name(h[0]) for h in rq.get("headers") or [] if h}), "response_header_names": sorted({safe_name(h[0]) for h in rs.get("headers") or [] if h}),
           "status": rs.get("status"), "status_class": STATUS_CLASS.get((rs.get("status") or 0) // 100), "http_version": rq.get("http_version"), "tls_version": cl.get("tls_version"), "alpn": cl.get("alpn"),
           "decryption": f.get("decryption"), "exchange_state": f.get("exchange_state"), "capture_incomplete": f.get("capture_incomplete"), "error_class": error_class(f.get("error")),
           "duration_ms": f.get("duration_ms"), "t_offset_s": round(f["t_seen"] - t0, 3) if isinstance(f.get("t_seen"), (int, float)) else None,
           "excluded_by_policy": f.get("excluded_by_policy"), "request_body": _body(rq.get("body")), "response_body": _body(rs.get("body")) if rs else None}
    return row


def _read_jsonl(path):
    rows = []
    for line in open(path, encoding="utf-8"):
        if line.strip():
            rows.append(json.loads(line))
    return rows


def _count(rows, key):
    out = {}
    for r in rows:
        out[str(key(r))] = out.get(str(key(r)), 0) + 1
    return dict(sorted(out.items()))


def body_complete(b):
    """True / False / None (cannot be judged). The capture's own `full_state` decides when the run kept complete bodies; `omitted` only says the shareable TEXT was left out (binary or large), not that the capture was incomplete."""
    if b is None:
        return True
    fs = b.get("full_state")
    if fs is not None:
        return fs in ("complete", "empty")
    st = b.get("state")
    if st in ("captured", "empty"):
        return True
    return None if st == "omitted" else False


def summarize(rows, conn_summary):
    bodies = {"request": [], "response": []}
    for r in rows:
        for side in bodies:
            b = r.get(side + "_body")
            if b is not None:
                bodies[side].append(b)
    capture_states = {s: _count(v, lambda b: b["full_state"] or ("not_stored_in_protected_form:" + str(b["state"]))) for s, v in bodies.items()}
    shareable_states = {s: _count(v, lambda b: b["state"]) for s, v in bodies.items()}
    not_complete, not_judged = [], []
    for r in rows:
        js = [body_complete(r["request_body"]), body_complete(r["response_body"])]
        if r["exchange_state"] != "complete" or r["capture_incomplete"] or False in js:
            not_complete.append(r["flow_id"])
        elif None in js:
            not_judged.append(r["flow_id"])
    return {"exchanges": len(rows), "by_decryption": _count(rows, lambda r: r["decryption"]), "by_exchange_state": _count(rows, lambda r: r["exchange_state"]), "by_method": _count(rows, lambda r: r["method"]),
            "by_status_class": _count(rows, lambda r: r["status_class"]), "by_host": _count(rows, lambda r: r["host"]),
            "body_capture_states": capture_states, "body_shareable_text_states": shareable_states,
            "bytes_lost_total": sum((b.get("bytes_lost") or 0) for v in bodies.values() for b in v),
            "exchanges_not_fully_complete": not_complete, "exchanges_whose_body_completeness_cannot_be_judged": not_judged,
            "all_exchanges_and_bodies_complete": not not_complete and not not_judged, "connections": conn_summary}


def connection_summary(path):
    if not os.path.isfile(path):
        return {"available": False}
    ev = _read_jsonl(path)
    fails = []
    for e in ev:
        if "fail" in str(e.get("event")) or "tls" in str(e.get("event")):
            srv = e.get("server") or [None, None]
            fails.append({"event": e.get("event"), "host": srv[0] if isinstance(srv, list) else None, "port": srv[1] if isinstance(srv, list) and len(srv) > 1 else None, "error_class": error_class(e.get("error"))})
    return {"available": True, "events_by_type": _count(ev, lambda e: e.get("event")), "failures": fails}


def leak_scan(texts):
    """Shape-based self-check of the finished export (tokens, secret pairs, e-mail addresses). A clean result is not proof of absence."""
    hits = []
    for name, text in texts.items():
        for kind, p in R.TOKEN_PATTERNS:
            if kind != "masked_password" and p.search(text):
                hits.append((name, kind))
        if R.EMAIL_RE.search(text):
            hits.append((name, "email"))
    return hits


def build_export(run_dir, out_dir, protected_location=None, protected_manifest_sha256=None, extra_review_note=None):
    run_dir = os.path.abspath(run_dir); out_dir = os.path.abspath(out_dir)
    if os.path.exists(out_dir):
        raise ValueError("--out must be a new directory")
    if out_dir == run_dir or out_dir.startswith(run_dir + os.sep):
        raise ValueError("--out must not be inside the run")
    flows_p = os.path.join(run_dir, "network", "flows.jsonl")
    if not os.path.isfile(flows_p):
        raise ValueError("the run has no network/flows.jsonl")
    before = _sha(flows_p)
    flows = _read_jsonl(flows_p)
    t0 = min((f["t_seen"] for f in flows if isinstance(f.get("t_seen"), (int, float))), default=0.0)
    rows = [export_exchange(f, t0) for f in flows]
    conns = connection_summary(os.path.join(run_dir, "network", "connections.jsonl"))
    summary = summarize(rows, conns)
    run_id = os.path.basename(run_dir.rstrip("/"))
    evidence = {"run_id": run_id, "source_flows_sha256": before, "protected_location": protected_location, "protected_manifest_sha256": protected_manifest_sha256,
                "note": "evidence_ref in each row is the exchange folder name inside the protected store; this export does not contain the protected content"}
    flows_text = "".join(json.dumps(r, sort_keys=True) + "\n" for r in rows)
    summary_doc = {"schema": SCHEMA, "run_id": run_id, "label": "METADATA-ONLY SHAREABLE EXPORT - not zero-risk, see limitations", "summary": summary, "limitations": list(LIMITATIONS) + ([extra_review_note] if extra_review_note else []), "evidence": evidence}
    summary_text = json.dumps(summary_doc, indent=1, sort_keys=True)
    hits = leak_scan({"exchanges-metadata.jsonl": flows_text, "export-summary.json": json.dumps({k: v for k, v in summary_doc.items() if k != "evidence"}, sort_keys=True)})   # the run-level hashes in `evidence` are deliberate
    if hits:
        raise ValueError("self-check found shapes that look like secrets; nothing was written: " + ", ".join(f"{n}:{k}" for n, k in hits[:5]))
    os.makedirs(out_dir, mode=0o750)
    open(os.path.join(out_dir, "exchanges-metadata.jsonl"), "w").write(flows_text)
    open(os.path.join(out_dir, "export-summary.json"), "w").write(summary_text + "\n")
    inv = {}
    for r in rows:
        k = (r["method"], r["host"], r["path"])
        e = inv.setdefault(k, {"method": r["method"], "host": r["host"], "path": r["path"], "exchanges": 0, "status": {}, "query_names": set(), "max_response_bytes": 0, "flows": []})
        e["exchanges"] += 1; e["flows"].append(r["flow_id"]); e["status"][str(r["status"])] = e["status"].get(str(r["status"]), 0) + 1; e["query_names"].update(r["query_names"])
        e["max_response_bytes"] = max(e["max_response_bytes"], ((r["response_body"] or {}).get("bytes_stored") or 0))
    inv_rows = [dict(v, query_names=sorted(v["query_names"])) for v in inv.values()]
    open(os.path.join(out_dir, "endpoints-metadata.json"), "w").write(json.dumps({"schema": SCHEMA + "/endpoints", "note": "one entry per method + host + sanitized path; an entry count is not an API count", "entries": inv_rows}, indent=1, sort_keys=True) + "\n")
    readme = ("# Metadata-only shareable export\n\n" + "\n".join("- " + x for x in summary_doc["limitations"]) + "\n\nFiles: `exchanges-metadata.jsonl` (one row per exchange), `endpoints-metadata.json` (deduplicated), `export-summary.json` (counts, completeness, evidence references), `EXPORT_MANIFEST.json` (file hashes).\n")
    open(os.path.join(out_dir, "README.md"), "w").write(readme)
    files = {n: _sha(os.path.join(out_dir, n)) for n in sorted(os.listdir(out_dir))}
    open(os.path.join(out_dir, "EXPORT_MANIFEST.json"), "w").write(json.dumps({"schema": SCHEMA + "/manifest", "files_sha256": files, "source_flows_sha256": before}, indent=1) + "\n")
    if _sha(flows_p) != before:
        raise RuntimeError("the source flows file changed during the export")
    return {"out": out_dir, "exchanges": len(rows), "endpoint_entries": len(inv_rows), "all_exchanges_and_bodies_complete": summary["all_exchanges_and_bodies_complete"],
            "exchanges_not_fully_complete": summary["exchanges_not_fully_complete"], "exchanges_whose_body_completeness_cannot_be_judged": summary["exchanges_whose_body_completeness_cannot_be_judged"], "files": sorted(files) + ["EXPORT_MANIFEST.json"], "self_check": "no secret-shaped strings found (shape-based; not proof)"}
