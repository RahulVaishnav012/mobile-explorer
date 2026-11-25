"""Phase 9: mitmdump addon. Loaded with `mitmdump -s me_mitm_addon.py`; the ONLY ME file that is meant to run inside mitmproxy.

It observes; it never changes a request or a response and never chooses anything on the device. Bodies are streamed through bounded counters, so a large or endless body cannot be
buffered without limit: at most `max_encoded_bytes` of each body are kept while it passes, then only its size is counted. Decoding (gzip/deflate; br and zstd when their libraries exist)
is bounded by `max_decoded_bytes`, which stops a decompression bomb. Redaction happens before anything is written to the flow file; when it fails the body is omitted and the failure recorded.
One JSON line per finished flow goes to `<out>/flows.jsonl` (`me.netflow/1`); connections, errors, a heartbeat and a summary have their own files. Configuration: the JSON file named by
ME_CAPTURE_CONFIG (written by the capture manager).

FULL-EXCHANGE MODE (policy `full_capture`, off unless a policy selects it): every request and response body that passes through mitmproxy is streamed to its own owner-only file in a protected directory,
chunk by chunk and unchanged, so nothing is held in memory and nothing is truncated; the exchange's unredacted headers and full URL go to an `exchange.json` beside the bodies. The redacted flows.jsonl stays the
shareable output and only points at the protected exchange. "Complete" means the whole message as mitmproxy exposes it (HTTP semantics after parsing), not wire bytes, HTTP framing or TLS records. Standard library plus mitmproxy; me_redact.py must sit next to this file."""
import asyncio, base64, errno, hashlib, json, os, re, shutil, sys, time, zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import me_redact                                                     # noqa: E402  (stdlib only, shipped next to this file)

FLOW_SCHEMA = "me.netflow/1"
SENSITIVE_HEADERS = {"authorization", "proxy-authorization", "cookie", "set-cookie", "x-api-key", "x-auth-token", "x-csrf-token", "x-xsrf-token", "x-access-token", "x-amz-security-token"}
SENSITIVE_KEY = re.compile(r"(pass(word|wd|phrase)?|pwd|secret|token|authorization|api[_-]?key|session(id)?|sid|cookie|credential|private[_-]?key|otp|pin|installation[_-]?id|device[_-]?id|instance[_-]?id|(?<![a-z])fid(?![a-z])|e[_-]?mail|phone|mobile|msisdn|(?:first|last|full|user|display|nick|given|family)[_-]?name|(?<![A-Za-z])name(?![A-Za-z])|address|birth|ssn|employee|badge|(?<![A-Za-z])sig(?:nature)?(?![A-Za-z]))", re.I)   # secrets, then personal-data field names and signature parameters (conservative: a business `name` is masked too)
KV_RE = re.compile(r"""(?P<k>["']?[A-Za-z0-9_.-]*(?:pass(?:word|wd|phrase)?|pwd|secret|token|authorization|api[_-]?key|session(?:id)?|sid|cookie|credential|otp)[A-Za-z0-9_.-]*["']?\s*[:=]\s*)(?P<v>"[^"]*"|'[^']*'|[^\s,&;}\]]+)""", re.I)
BINARY_TYPES = ("image/", "audio/", "video/", "font/", "application/octet-stream", "application/pdf", "application/zip", "application/gzip", "application/x-protobuf", "application/grpc", "application/wasm")
STREAM_TYPES = ("text/event-stream",)
DEFAULTS = {"bodies": False, "max_encoded_bytes": 262144, "max_decoded_bytes": 262144, "aggregate_bytes": 16777216, "exclude_hosts": [], "retain_raw": False, "raw_dir": None, "raw_max_bytes": 1048576,
            "websocket_samples": 10, "full": None, "drop_hosts": [], "allowed_upstream": None, "route_upstream": [], "out_dir": None, "run_id": None, "session_id": None}


def now():
    return round(time.time(), 6)


def load_config():
    cfg = dict(DEFAULTS)
    p = os.environ.get("ME_CAPTURE_CONFIG")
    if p:
        cfg.update(json.load(open(p, encoding="utf-8")))
    if not cfg.get("out_dir"):
        raise RuntimeError("ME_CAPTURE_CONFIG must name a file with out_dir")
    return cfg


# ---- pure helpers (unit-tested without mitmproxy) ---------------------------------------------------------------------
SENSITIVE_HEADER_NAME = re.compile(r"auth|token|secret|api[-_]?key|apikey|cookie|session|credential|passw|installation[-_]?id|device[-_]?id|instance[-_]?id|(?:^|[-_])fid(?:$|[-_])", re.I)   # by name pattern, so an app-specific header (x-goog-api-key, x-...-installation-id) is covered without a list entry


def redact_headers(headers, red):
    """[(name, value)] -> [[name, redacted value]]. Sensitive header values never survive; the rest still go through the token-shape redaction."""
    out = []
    for k, v in headers:
        k, v = str(k), str(v)
        out.append([k, "<redacted:header>" if (k.lower() in SENSITIVE_HEADERS or SENSITIVE_HEADER_NAME.search(k)) else red.text(v)])
    return out


KEYWORD_RE = re.compile(r"pass(?:word|wd|phrase)?|pwd|secret|token|authorization|api[_-]?key|session(?:id)?|sid|cookie|credential|otp|e[_-]?mail|phone|mobile|msisdn|(?:first|last|full|user|display|nick|given|family)[_-]?name|(?<![A-Za-z])name(?![A-Za-z])|address|birth|ssn|employee|badge|(?<![A-Za-z])sig(?:nature)?(?![A-Za-z])", re.I)
KEY_CH = frozenset("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_.-")
VALUE_END = frozenset(" \t\r\n,&;}]")
NO_B64 = ("long_b64",)            # that token shape rescans a long run from every word boundary (quadratic): bodies skip it, secret-named fields are redacted by key instead


def redact_text(text, red):
    """Key/value redaction by scanning for secret-like key words, then the token shapes. Linear in the text length (bounded windows), so a large or hostile body cannot stall the proxy."""
    out, i, n = [], 0, len(text)
    for m in KEYWORD_RE.finditer(text):
        if m.start() < i:
            continue
        k, c = m.end(), 0
        while k < n and c < 40 and text[k] in KEY_CH:
            k += 1; c += 1
        q = k + 1 if k < n and text[k] in "\"'" else k
        r, c = q, 0
        while r < n and c < 20 and text[r] in " \t\r\n":
            r += 1; c += 1
        if r >= n or text[r] not in ":=":
            continue
        r += 1
        c = 0
        while r < n and c < 20 and text[r] in " \t\r\n":
            r += 1; c += 1
        if r >= n:
            break
        if text[r] in "\"'":
            e = text.find(text[r], r + 1, r + 1 + 8192)
            end, marker = (r + 1 + 8192 if e < 0 else e + 1), '"<redacted:value>"'
        else:
            end = r
            while end < n and end - r < 8192 and text[end] not in VALUE_END:
                end += 1
            marker = "<redacted:value>"
        out.append(text[i:r]); out.append(marker); i = end
    out.append(text[i:])
    return _chunked_shapes("".join(out), red)


def _chunked_shapes(text, red, size=2048):
    """The token-shape and e-mail patterns run on pieces of at most `size` characters (cut at a separator when there is one), which bounds the worst case of their backtracking. A token that spans a cut is not recognised: a stated limit."""
    if len(text) <= size:
        return red.text(text, skip=NO_B64)
    parts, i, n = [], 0, len(text)
    while i < n:
        j = min(n, i + size)
        if j < n:
            cut = max(text.rfind(c, i + size // 2, j) for c in (" ", "\n", ",", "&", ";", "\""))
            if cut > i:
                j = cut + 1
        parts.append(red.text(text[i:j], skip=NO_B64))
        i = j
    return "".join(parts)


def redact_json_value(o, red, key=""):
    if isinstance(o, dict):
        return {k: ("<redacted:value>" if SENSITIVE_KEY.search(str(k)) and not isinstance(v, (dict, list)) else redact_json_value(v, red, str(k))) for k, v in o.items()}
    if isinstance(o, list):
        return [redact_json_value(x, red, key) for x in o]
    return _chunked_shapes(o, red) if isinstance(o, str) else o


def query_names(path):
    q = path.split("?", 1)[1] if "?" in path else ""
    return sorted({p.split("=", 1)[0] for p in q.split("&") if p})


def decode_bounded(data, encoding, max_out):
    """-> (decoded bytes, state, note). state: identity | decoded | decoded_truncated | unsupported | error. Never produces more than max_out bytes."""
    enc = (encoding or "").strip().lower()
    if enc in ("", "identity"):
        return data[:max_out], ("identity" if len(data) <= max_out else "decoded_truncated"), None
    if enc in ("gzip", "x-gzip", "deflate"):
        d = zlib.decompressobj(47 if enc != "deflate" else 15)
        try:
            out = d.decompress(data, max_out)
        except zlib.error as e:
            if enc == "deflate":
                try:
                    d = zlib.decompressobj(-15)
                    out = d.decompress(data, max_out)
                except zlib.error as e2:
                    return b"", "error", f"decompression failed: {e2}"[:120]
            else:
                return b"", "error", f"decompression failed: {e}"[:120]
        truncated = bool(d.unconsumed_tail) or len(out) >= max_out
        return out, ("decoded_truncated" if truncated else "decoded"), None
    if enc == "br":
        try:
            import brotli                                          # noqa: F401
            d = brotli.Decompressor()
            out = d.process(data)[:max_out]
            return out, ("decoded_truncated" if len(out) >= max_out else "decoded"), "brotli output size was not bounded during decoding"
        except ImportError:
            return b"", "unsupported", "brotli library not available"
        except Exception as e:                                      # noqa: BLE001
            return b"", "error", f"decompression failed: {type(e).__name__}"
    if enc == "zstd":
        try:
            import zstandard
            out = zstandard.ZstdDecompressor().decompressobj().decompress(data)[:max_out]
            return out, ("decoded_truncated" if len(out) >= max_out else "decoded"), "zstd output size was not bounded during decoding"
        except ImportError:
            return b"", "unsupported", "zstandard library not available"
        except Exception as e:                                      # noqa: BLE001
            return b"", "error", f"decompression failed: {type(e).__name__}"
    return b"", "unsupported", f"content-encoding {enc!r} is not supported"


def classify_kind(content_type):
    ct = (content_type or "").split(";")[0].strip().lower()
    if ct.startswith(STREAM_TYPES):
        return "stream"
    if ct.startswith(BINARY_TYPES):
        return "binary"
    if ct.endswith("json") or ct.endswith("+json"):
        return "json"
    if ct in ("application/x-www-form-urlencoded",):
        return "form"
    if ct.startswith("text/") or ct.endswith("xml") or ct in ("application/javascript",):
        return "text"
    return "unknown"


class BodyPolicy:
    """Per-capture body limits and the aggregate storage counter. Overflow of the aggregate limit omits later bodies (recorded); it never stops the capture or the exploration."""

    def __init__(self, cfg):
        self.cfg, self.stored, self.counts = cfg, 0, {"captured": 0, "truncated": 0, "omitted": 0, "unavailable": 0, "redaction_failed": 0}

    def summarize(self, side, raw, total, headers, red, streamed_stopped, excluded=False):
        """raw: bytes kept while streaming (at most max_encoded_bytes); total: bytes seen. -> body record (never raw bytes)."""
        ctype = next((v for k, v in headers if k.lower() == "content-type"), None)
        encoding = next((v for k, v in headers if k.lower() == "content-encoding"), None)
        rec = {"side": side, "encoded_bytes_total": total, "encoded_bytes_stored": 0, "content_type": ctype, "content_encoding": encoding, "state": None, "reason": None}
        if total == 0:
            rec.update(state="empty")
            return rec
        if excluded:
            return self._omit(rec, "excluded_by_policy")
        if not self.cfg["bodies"]:
            return self._omit(rec, "body_capture_disabled")
        kind = classify_kind(ctype)
        rec["kind"] = kind
        if kind == "stream":
            return self._omit(rec, "streaming_content")
        if kind == "binary":
            return self._omit(rec, "binary_content")
        rec["encoded_bytes_stored"] = len(raw)
        data, st, note = decode_bounded(raw, encoding, self.cfg["max_decoded_bytes"])
        if st in ("unsupported", "error"):
            rec.update(state="unavailable", reason=note or st)
            self.counts["unavailable"] += 1
            return rec
        if kind == "unknown":
            try:
                data.decode("utf-8")
            except UnicodeDecodeError:
                return self._omit(rec, "binary_content")
        try:
            text = data.decode("utf-8", "replace")
            rec["decoded_bytes_kept"] = len(data)
            if kind == "json" and st in ("identity", "decoded") and len(raw) == total:
                try:
                    text = json.dumps(redact_json_value(json.loads(text), red), ensure_ascii=False)
                except ValueError:
                    text = redact_text(text, red)
            else:
                text = redact_text(text, red)
        except Exception as e:                                       # noqa: BLE001
            rec.update(state="redaction_failed", reason=f"{type(e).__name__}: body omitted"[:100])
            self.counts["redaction_failed"] += 1
            rec["encoded_bytes_stored"] = 0
            return rec
        size = len(text.encode("utf-8"))
        if self.stored + size > self.cfg["aggregate_bytes"]:
            return self._omit(rec, "aggregate_storage_limit")
        self.stored += size
        truncated = (len(raw) < total) or st == "decoded_truncated"
        rec.update(state="truncated" if truncated else "captured", text=text, text_bytes=size)
        if truncated:
            why = []
            if len(raw) < total:
                why.append(f"encoded body limited to {self.cfg['max_encoded_bytes']} bytes")
            if st == "decoded_truncated":
                why.append(f"decoded body limited to {self.cfg['max_decoded_bytes']} bytes")
            rec["reason"] = "; ".join(why)
        if note:
            rec["note"] = note
        self.counts["truncated" if truncated else "captured"] += 1
        return rec

    def _omit(self, rec, reason):
        rec.update(state="omitted", reason=reason)
        self.counts["omitted"] += 1
        rec["encoded_bytes_stored"] = 0
        return rec


def make_collector(buf, cap):
    """Chunk callback for mitmproxy streaming: keeps at most `cap` bytes in buf['data'], counts all bytes in buf['total'], forwards the chunk unchanged."""
    def collect(chunk):
        if isinstance(chunk, (bytes, bytearray)):
            buf["total"] += len(chunk)
            room = cap - len(buf["data"])
            if room > 0:
                buf["data"] += bytes(chunk[:room])
        return chunk
    return collect


# ---- full-exchange store (policy `full_capture`) -------------------------------------------------------------------------
def sha_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for blk in iter(lambda: fh.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


class FullStore:
    """Protected, owner-only store for complete exchanges, with host-protection limits. `total` counts every byte written (captured bodies and decoded copies)."""

    def __init__(self, cfg, run_id, session_id):
        self.cfg = cfg
        self.root = os.path.join(cfg["dir"], str(run_id), str(session_id))
        old_umask = os.umask(0o077)                                   # every directory made here, parents included, is owner-only
        try:
            for d in (cfg["dir"], os.path.dirname(self.root), self.root):
                os.makedirs(d, mode=0o700, exist_ok=True)
                os.chmod(d, 0o700)
        finally:
            os.umask(old_umask)
        self.total, self.incomplete, self.reasons, self.stopped_writes = 0, False, {}, 0

    def mark(self, reason):
        self.incomplete = True
        self.reasons[reason] = self.reasons.get(reason, 0) + 1

    def room(self, want):
        """None when `want` more bytes may be written; else the reason they may not. Checked before every write, so this capture never takes the host's free space below the policy floor."""
        c = self.cfg
        if self.total + want > c["max_total_bytes"]:
            return "max_total_bytes_reached"
        try:
            if shutil.disk_usage(self.root).free - want < c["min_free_bytes"]:
                return "host_free_space_below_floor"
        except OSError:
            return "free_space_unreadable"
        return None

    def exchange_dir(self, fid):
        d = os.path.join(self.root, fid)
        os.makedirs(d, mode=0o700, exist_ok=True)
        os.chmod(d, 0o700)
        return d


class BodyWriter:
    """Streams one message body to disk as it passes: unchanged bytes, running hash, never held in memory. A refusal (limit or write error) stops storing but never the forwarding; it is recorded."""

    def __init__(self, store, d, name):
        self.store, self.path, self.name = store, os.path.join(d, name), name
        self.seen, self.stored, self.sha, self.fh, self.stop_reason, self.lost = 0, 0, hashlib.sha256(), None, None, 0

    def write(self, chunk):
        n = len(chunk)
        self.seen += n
        if not n:
            return
        if self.stop_reason is None:
            lim = self.store.cfg.get("max_body_bytes")
            why = ("max_body_bytes_reached" if lim is not None and self.stored + n > lim else self.store.room(n))
            if why is None:
                try:
                    if self.fh is None:
                        self.fh = os.fdopen(os.open(self.path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb")
                    self.fh.write(chunk)
                    self.stored += n
                    self.store.total += n
                    self.sha.update(chunk)
                    return
                except OSError as e:
                    why = "write_error_" + errno.errorcode.get(e.errno, str(e.errno)).lower()
            self.stop_reason = why
            self.store.stopped_writes += 1
        self.lost += n

    def close(self):
        if self.fh is not None:
            try:
                self.fh.close()
            except OSError as e:
                self.stop_reason = self.stop_reason or "close_error_" + errno.errorcode.get(e.errno, "x").lower()
            self.fh = None


def decode_file(src, dst, enc, store, limit):
    """Streams a decoded copy of `src` into `dst` (the original is never touched). -> record with state identity | decoded | decoded_incomplete | error | unsupported, byte count and hash."""
    enc = (enc or "").strip().lower()
    rec = {"encoding": enc or None, "state": None, "bytes": 0, "sha256": None, "file": os.path.basename(dst), "reason": None}
    if enc in ("", "identity"):
        rec.update(state="identity", file=None)
        return rec
    if enc not in ("gzip", "x-gzip", "deflate", "br", "zstd"):
        rec.update(state="unsupported", file=None, reason=f"content-encoding {enc!r} is not supported")
        return rec

    def make(raw_deflate=False):
        if enc in ("gzip", "x-gzip"):
            return zlib.decompressobj(47)
        if enc == "deflate":
            return zlib.decompressobj(-15 if raw_deflate else 15)
        if enc == "br":
            import brotli
            return brotli.Decompressor()
        import zstandard
        return zstandard.ZstdDecompressor().decompressobj()

    def run(o):
        h, out, total, hit = hashlib.sha256(), None, 0, None
        try:
            with open(src, "rb") as fh:
                while True:
                    blk = fh.read(1 << 16)
                    if not blk:
                        break
                    if enc in ("br", "zstd"):
                        chunks = [o.process(blk) if enc == "br" else o.decompress(blk)]
                    else:
                        chunks, data = [], blk
                        while data:
                            chunks.append(o.decompress(data, 1 << 20))
                            data = o.unconsumed_tail
                    for c in chunks:
                        if not c:
                            continue
                        why = "max_decoded_bytes_reached" if total + len(c) > limit else store.room(len(c))
                        if why:
                            hit = why
                            raise StopIteration
                        if out is None:
                            out = os.fdopen(os.open(dst, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb")
                        out.write(c)
                        h.update(c)
                        total += len(c)
                        store.total += len(c)
        except StopIteration:
            pass
        finally:
            if out is not None:
                out.close()
        return total, h.hexdigest(), hit

    try:
        try:
            total, digest, hit = run(make())
        except zlib.error:
            if enc != "deflate":
                raise
            if os.path.exists(dst):
                os.unlink(dst)
            total, digest, hit = run(make(True))
    except ImportError as e:
        rec.update(state="unsupported", file=None, reason=f"{e.name} library not available on the capture host")
        return rec
    except Exception as e:                                           # noqa: BLE001
        rec.update(state="error", reason=f"decoding failed: {type(e).__name__}", file=os.path.basename(dst) if os.path.exists(dst) else None)
        return rec
    rec.update(state="decoded_incomplete" if hit else "decoded", bytes=total, sha256=digest if total else None, reason=hit, file=rec["file"] if total else None)
    return rec


# ---- the addon ---------------------------------------------------------------------------------------------------------
class MeCapture:
    def __init__(self):
        self.cfg = load_config()
        self.out = self.cfg["out_dir"]
        self.client_route = {}                                        # client connection id -> {(routed host, port): original host}: the name upstream TLS must still be verified against
        self.conn_opened, self.flows_per_server = {}, {}              # upstream connection id -> open time / number of HTTP messages seen on it
        os.makedirs(self.out, mode=0o700, exist_ok=True)
        self.red = me_redact.Redactor(())
        self.policy = BodyPolicy(self.cfg)
        self.excl = [re.compile(x) for x in self.cfg.get("exclude_hosts") or []]
        self.drop = [re.compile(x) for x in self.cfg.get("drop_hosts") or []]          # never contacted and never recorded
        self.allow = None if self.cfg.get("allowed_upstream") is None else [re.compile(x) for x in self.cfg["allowed_upstream"]]
        self.blocked = 0
        self.routes = [(r["from_host"].lower(), int(r["from_port"]), r["to_host"], int(r["to_port"])) for r in self.cfg.get("route_upstream") or []]
        self.n = 0
        self.live = {}                                               # mitmproxy flow id -> state
        self.t0 = now()
        self.errors = 0
        self.finished = 0
        self.tls_failures = 0
        self.full = FullStore(self.cfg["full"], self.cfg.get("run_id"), self.cfg.get("session_id")) if self.cfg.get("full") else None     # a failure here stops the proxy start: never capture "fully" silently without the store
        self.fidx, self.largest, self.open_at_shutdown = {}, None, []
        self.raw_dir = None
        if self.cfg["retain_raw"] and not self.full and self.cfg.get("raw_dir"):
            self.raw_dir = self.cfg["raw_dir"]
            os.makedirs(self.raw_dir, mode=0o700, exist_ok=True)
            os.chmod(self.raw_dir, 0o700)

    # files
    def _append(self, name, obj):
        with open(os.path.join(self.out, name), "a", encoding="utf-8") as fh:
            fh.write(json.dumps(obj, ensure_ascii=False) + "\n")

    def _err(self, where, e):
        self.errors += 1
        try:
            self._append("errors.jsonl", {"t": now(), "where": where, "error": f"{type(e).__name__}: {e}"[:300]})
        except Exception:                                            # noqa: BLE001
            pass

    def _write(self, name, obj):
        tmp = os.path.join(self.out, name + ".tmp")
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(obj, fh, indent=1)
        os.replace(tmp, os.path.join(self.out, name))

    # lifecycle
    def running(self):
        try:
            self._write("ready.json", {"t": now(), "pid": os.getpid(), "run_id": self.cfg.get("run_id"), "session_id": self.cfg.get("session_id")})
            asyncio.get_event_loop().create_task(self._beat())
        except Exception as e:                                       # noqa: BLE001
            self._err("running", e)

    async def _beat(self):
        while True:
            try:
                self._write("heartbeat.json", {"t": now(), "flows": self.n, "finished": self.finished, "stored_body_bytes": self.policy.stored, "errors": self.errors})
            except Exception as e:                                   # noqa: BLE001
                self._err("heartbeat", e)
            await asyncio.sleep(5)

    def done(self):
        try:
            for fid, st in list(self.live.items()):
                self._finish(st["flow"], st, error="capture ended before the exchange finished", incomplete=True)
            fsum = self._full_finalize() if self.full else None
            self._write("capture-summary.json", {"schema": "me.netcapture-summary/1", "run_id": self.cfg.get("run_id"), "session_id": self.cfg.get("session_id"), "started": self.t0, "ended": now(),
                                                 "flows": self.n, "finished": self.finished, "tls_failures": self.tls_failures, "upstream_blocked_by_policy": self.blocked, "addon_errors": self.errors, "bodies": self.policy.counts,
                                                 "stored_body_bytes": self.policy.stored, "limits": {k: self.cfg[k] for k in ("bodies", "max_encoded_bytes", "max_decoded_bytes", "aggregate_bytes")},
                                                 "raw_retained": bool(self.raw_dir), "full_capture": fsum, "overflow_behavior": "bodies beyond the aggregate limit are omitted and recorded; capture and exploration continue"})
        except Exception as e:                                       # noqa: BLE001
            self._err("done", e)

    # flows
    def _state(self, flow):
        st = self.live.get(flow.id)
        if st is None:
            self.n += 1
            st = {"fid": f"F{self.n:04d}", "flow": flow, "req": {"data": b"", "total": 0}, "res": {"data": b"", "total": 0}, "t_seen": now(), "excluded": False,
                  "orig": {"scheme": flow.request.scheme, "host": (getattr(flow.request, "pretty_host", "") or flow.request.host or "").lower(), "port": flow.request.port, "path": flow.request.path}}
            host = getattr(flow.request, "pretty_host", "") or ""
            st["excluded"] = any(rx.search(host) for rx in self.excl)
            st["w"] = {}
            self.live[flow.id] = st
        return st

    def _tee(self, st, flow, side):
        """Full mode: stream this side's body to its own file; the chunk goes on unchanged."""
        w = BodyWriter(self.full, self.full.exchange_dir(st["fid"]), side + ".body")
        st["w"][side] = w

        def tee(chunk):
            if isinstance(chunk, (bytes, bytearray)):
                try:
                    w.write(bytes(chunk))
                except Exception as e:                                # noqa: BLE001  (a store failure must never change what the app or server receives)
                    w.stop_reason = w.stop_reason or "store_error_" + type(e).__name__
                    self._err("tee", e)
            return chunk
        return tee

    def _route_request(self, flow, st):
        """Routing aid for a controlled endpoint (policy `route_upstream`). The routing is done on the request's own destination, BEFORE mitmproxy picks an upstream connection, so that the address mitmproxy
        compares for connection reuse is the address it connected to. (Rewriting only the connection's address in `server_connect` made every request open a new upstream connection that was never
        reused and never closed; mitmproxy allows 5 such connections per address, so the 6th request on a persistent client connection waited forever.) The client's Host header or :authority is NOT
        changed (the data fields are set directly, not through the setters that rewrite them): the server receives the request exactly as sent. The original destination stays in `st["orig"]`
        (recorded as the request's destination); the actual upstream is recorded separately (`server`, `routed_to`)."""
        o = st["orig"]
        for fh, fp, th, tp in self.routes:
            if o["host"] == fh and o["port"] == fp:
                flow.request.data.host, flow.request.data.port = th, tp
                self.client_route.setdefault(flow.client_conn.id, {})[(th.lower(), tp)] = o["host"]
                return

    def requestheaders(self, flow):
        try:
            self.flows_per_server[flow.server_conn.id] = self.flows_per_server.get(flow.server_conn.id, 0) + 1
        except Exception:                                            # noqa: BLE001  (a missing id must never affect capture)
            pass
        try:
            st = self._state(flow)
            self._route_request(flow, st)
            if self.full and not st["excluded"]:
                flow.request.stream = self._tee(st, flow, "request")
                return
            flow.request.stream = make_collector(st["req"], self.cfg["max_encoded_bytes"] if self.cfg["bodies"] and not st["excluded"] else 0)
        except Exception as e:                                       # noqa: BLE001
            self._err("requestheaders", e)

    def responseheaders(self, flow):
        try:
            st = self._state(flow)
            if self.full and not st["excluded"]:
                flow.response.stream = self._tee(st, flow, "response")
                return
            flow.response.stream = make_collector(st["res"], self.cfg["max_encoded_bytes"] if self.cfg["bodies"] and not st["excluded"] else 0)
        except Exception as e:                                       # noqa: BLE001
            self._err("responseheaders", e)

    def response(self, flow):
        try:
            self._finish(flow, self._state(flow))
        except Exception as e:                                       # noqa: BLE001
            self._err("response", e)

    def error(self, flow):
        try:
            self._finish(flow, self._state(flow), error=str(getattr(flow.error, "msg", "") or "error"))
        except Exception as e:                                       # noqa: BLE001
            self._err("error", e)

    def _finish(self, flow, st, error=None, incomplete=False):
        if st.get("done"):
            return
        st["done"] = True
        if self._dropped(getattr(flow.request, "pretty_host", "") or ""):
            self.live.pop(flow.id, None)
            return
        req, res = flow.request, getattr(flow, "response", None)
        host = getattr(req, "pretty_host", None) or req.host
        scheme = req.scheme
        fb = self._full_close(flow, st, error, incomplete) if self.full else None
        rh = redact_headers(list(req.headers.items(multi=True)) if hasattr(req.headers, "items") else [], self.red)
        rec = {"schema": FLOW_SCHEMA, "flow_id": st["fid"], "raw_id_hash": hashlib.sha256(flow.id.encode()).hexdigest()[:12], "run_id": self.cfg.get("run_id"), "session_id": self.cfg.get("session_id"),
               "capture_source": "mitmproxy", "t_seen": st["t_seen"], "excluded_by_policy": st["excluded"],
               "request": {"method": req.method, "scheme": st["orig"]["scheme"], "host": st["orig"]["host"], "port": st["orig"]["port"], "path": self.red.text(st["orig"]["path"].split("?", 1)[0] or "/"), "query_names": query_names(st["orig"]["path"]),
                           "http_version": req.http_version, "headers": rh, "t_start": req.timestamp_start, "t_end": req.timestamp_end,
                           "body": self._body("request", st, [(k, v) for k, v in req.headers.items(multi=True)], fb)},
               "client": {"address": (list(flow.client_conn.peername)[:2] if flow.client_conn.peername else None), "sni": getattr(flow.client_conn, "sni", None),
                          "tls_established": bool(flow.client_conn.tls_established), "alpn": (flow.client_conn.alpn or b"").decode("ascii", "ignore") or None,
                          "tls_version": getattr(flow.client_conn, "tls_version", None)},
               "server": {"address": (list(flow.server_conn.address)[:2] if flow.server_conn.address else None), "ip": (list(flow.server_conn.peername)[:1][0] if flow.server_conn.peername else None),
                          "tls_established": bool(flow.server_conn.tls_established)}}
        if res is not None:
            hl = [(k, v) for k, v in res.headers.items(multi=True)]
            rec["response"] = {"status": res.status_code, "reason": res.reason, "http_version": res.http_version, "headers": redact_headers(hl, self.red), "t_start": res.timestamp_start, "t_end": res.timestamp_end,
                               "body": self._body("response", st, hl, fb)}
            loc = next((v for k, v in hl if k.lower() == "location"), None)
            if loc and 300 <= res.status_code < 400:
                rec["response"]["redirect"] = {"location": redact_text(loc.split("?", 1)[0], self.red), "had_query": "?" in loc}
            rec["duration_ms"] = round((res.timestamp_end - req.timestamp_start) * 1000, 1) if res.timestamp_end and req.timestamp_start else None
        if error or incomplete:
            rec["error"] = {"message": self.red.text(str(error))[:200], "incomplete": incomplete}
        sa = flow.server_conn.address
        if (st["orig"]["host"], st["orig"]["port"], st["orig"]["scheme"]) != (host.lower(), req.port, scheme) or (sa and (str(sa[0]).lower(), sa[1]) != (st["orig"]["host"], st["orig"]["port"])):
            rec["routed_to"] = {"scheme": scheme, "host": (str(sa[0]).lower() if sa else host.lower()), "port": (sa[1] if sa else req.port), "note": "a routing option of the capture proxy sent this exchange elsewhere; the request fields above are what the client sent"}
        rec["decryption"] = ("excluded" if st["excluded"] else ("failed" if res is None else ("decrypted" if scheme == "https" else "plain_http")))
        if fb is not None:
            rec["full_ref"] = st["fid"]
            rec["exchange_state"] = fb["exchange_state"]
            rec["capture_incomplete"] = fb["capture_incomplete"]
            self._full_write(flow, st, rec, fb)
        if self.raw_dir:
            self._raw(st, flow, rec)                                   # first, so the redacted record can point at its raw counterpart
        self._append("flows.jsonl", rec)
        self.finished += 1
        self.live.pop(flow.id, None)

    # ---- full-exchange mode ------------------------------------------------------------------------------------------
    def _body(self, side, st, headers, fb):
        """The redacted record's body entry. Without full mode: the bounded summary. With it: derived from the complete protected file, and it says so."""
        if fb is None:
            return self.policy.summarize(side, st[side[:3]]["data"], st[side[:3]]["total"], headers, self.red, False, st["excluded"])
        info = fb[side]
        ctype = next((v for k, v in headers if k.lower() == "content-type"), None)
        rec = {"side": side, "encoded_bytes_total": info["bytes_seen"], "encoded_bytes_stored": 0, "content_type": ctype, "content_encoding": info.get("content_encoding"), "state": None, "reason": None,
               "full": {k: info.get(k) for k in ("state", "reason", "bytes_seen", "bytes_stored", "bytes_lost", "sha256", "file", "decoded", "length_check")}}
        rec["full"]["note"] = "the complete original body is in the protected evidence; this record is the redacted copy"
        if info["state"] == "complete" and info["bytes_stored"] <= self.cfg["full"]["redacted_text_max_bytes"]:
            try:
                data = open(os.path.join(self.full.root, info["file"]), "rb").read()
            except OSError as e:
                rec.update(state="unavailable", reason=f"protected body unreadable: {type(e).__name__}")
                return rec
            out = self.policy.summarize(side, data, len(data), headers, self.red, False, st["excluded"])
            out["full"] = rec["full"]
            return out
        if info["state"] == "empty":
            rec.update(state="empty")
        elif st["excluded"]:
            rec.update(state="omitted", reason="excluded_by_policy")
        elif info["state"] == "complete":
            rec.update(state="omitted", reason="redacted_copy_over_size_limit")
        else:
            rec.update(state=info["state"], reason="full body is " + info["state"] + (": " + str(info["reason"]) if info.get("reason") else ""))
        return rec

    def _full_side(self, flow, st, side, msg, headers, error, incomplete):
        w = st["w"].get(side)
        enc = next((v for k, v in headers if k.lower() == "content-encoding"), None)
        info = {"side": side, "state": None, "reason": None, "bytes_seen": 0, "bytes_stored": 0, "bytes_lost": 0, "sha256": None, "file": None, "content_encoding": enc, "decoded": None, "length_check": None}
        if msg is None:
            info.update(state="unavailable", reason="no_response_received")
            return info
        if w is None:
            info.update(state="omitted" if st["excluded"] else "unavailable", reason="excluded_by_policy" if st["excluded"] else "no_body_stream_observed")
            return info
        w.close()
        info.update(bytes_seen=w.seen, bytes_stored=w.stored, bytes_lost=w.lost, sha256=w.sha.hexdigest() if w.stored else None, file=(st["fid"] + "/" + w.name) if w.stored else None)
        finished = msg.timestamp_end is not None and (side == "request" or (not error and not incomplete))
        if w.stop_reason:
            info.update(state="partial" if w.stored else "unavailable", reason=w.stop_reason)
            self.full.mark(w.stop_reason)
        elif not finished:
            why = "exchange_still_open_at_shutdown" if incomplete else "exchange_ended_before_the_message_finished"
            info.update(state="partial" if w.stored else "unavailable", reason=why)
        elif w.seen == 0:
            info.update(state="empty")
        else:
            info.update(state="complete")
        cl = next((v for k, v in headers if k.lower() == "content-length"), None)
        if cl is not None and cl.strip().isdigit() and finished:
            info["length_check"] = {"declared": int(cl), "observed": w.seen, "match": int(cl) == w.seen}
        if self.cfg["full"]["decode"] and w.stored and info["state"] in ("complete", "partial"):
            d = decode_file(os.path.join(self.full.root, info["file"]), os.path.join(self.full.root, st["fid"], side + ".body.decoded"), enc, self.full, self.cfg["full"]["max_decoded_bytes"])
            if d["file"]:
                d["file"] = st["fid"] + "/" + d["file"]
            if info["state"] == "partial" and d["state"] == "decoded":
                d["state"] = "decoded_from_partial"
            if d["state"] == "decoded_incomplete":
                self.full.mark(d["reason"] or "decoded_incomplete")
            info["decoded"] = d
        return info

    def _full_close(self, flow, st, error, incomplete):
        req, res = flow.request, getattr(flow, "response", None)
        fb = {"request": self._full_side(flow, st, "request", req, [(k, v) for k, v in req.headers.items(multi=True)], error, incomplete),
              "response": self._full_side(flow, st, "response", res, [(k, v) for k, v in res.headers.items(multi=True)] if res is not None else [], error, incomplete)}
        if incomplete:
            self.open_at_shutdown.append(st["fid"])
        ours = any(fb[x]["state"] in ("partial", "unavailable") and fb[x]["reason"] in self.full.reasons for x in fb) or any(((fb[x].get("decoded") or {}).get("state") == "decoded_incomplete") for x in fb)
        if ours:
            state = "capture_incomplete"
        elif incomplete:
            state = "open_at_shutdown"
        elif res is None:
            state = "failed_without_response"
        elif any(fb[x]["state"] in ("partial", "unavailable") for x in fb):
            state = "partial_received"
        else:
            state = "complete"
        fb["exchange_state"], fb["capture_incomplete"] = state, state == "capture_incomplete"
        for x in ("request", "response"):
            if fb[x]["bytes_stored"] and (self.largest is None or fb[x]["bytes_stored"] > self.largest["bytes"]):
                self.largest = {"flow_id": st["fid"], "side": x, "bytes": fb[x]["bytes_stored"], "state": fb[x]["state"]}
        return fb

    def _full_write(self, flow, st, rec, fb):
        """The protected exchange record: full URL with query values, every header (repeats kept), unredacted. Owner-only, marked sensitive."""
        try:
            req, res = flow.request, getattr(flow, "response", None)
            o = st["orig"]
            default = {"https": 443, "http": 80}.get(o["scheme"])
            url = f"{o['scheme']}://{o['host']}{'' if o['port'] == default else ':' + str(o['port'])}{o['path']}"
            ex = {"SENSITIVE": "protected evidence: unredacted; may hold credentials, tokens, cookies, personal data and signed URLs", "schema": "me.full-exchange/1", "flow_id": st["fid"],
                  "provenance": {"capture_source": "mitmproxy", "representation": "message as exposed by mitmproxy after HTTP parsing; not wire bytes, HTTP framing or TLS records", "mitmproxy_flow_id": flow.id,
                                 "run_id": self.cfg.get("run_id"), "session_id": self.cfg.get("session_id"), "t_seen": st["t_seen"], "t_written": now()},
                  "exchange_state": fb["exchange_state"], "capture_incomplete": fb["capture_incomplete"],
                  "request": {"method": req.method, "url": url, "http_version": req.http_version, "headers": [[k, v] for k, v in req.headers.items(multi=True)], "t_start": req.timestamp_start, "t_end": req.timestamp_end, "body": fb["request"]},
                  "response": None if res is None else {"status": res.status_code, "reason": res.reason, "http_version": res.http_version, "headers": [[k, v] for k, v in res.headers.items(multi=True)], "t_start": res.timestamp_start, "t_end": res.timestamp_end, "body": fb["response"]},
                  "error": rec.get("error"), "routed_to": rec.get("routed_to"), "decryption": rec.get("decryption"),
                  "client": rec.get("client"), "server": rec.get("server")}
            path = os.path.join(self.full.exchange_dir(st["fid"]), "exchange.json")
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, "w") as fh:
                json.dump(ex, fh, indent=1, ensure_ascii=False)
            self.fidx[st["fid"]] = {"exchange_sha256": sha_file(path), "state": fb["exchange_state"],
                                    "bodies": {x: {k: fb[x].get(k) for k in ("state", "bytes_stored", "sha256", "file")} for x in ("request", "response")}}
            rec["full_exchange_sha256"] = self.fidx[st["fid"]]["exchange_sha256"]
        except Exception as e:                                       # noqa: BLE001
            self.full.mark("exchange_record_write_failed")
            rec["capture_incomplete"] = True
            self._err("full_write", e)

    def _full_finalize(self):
        """Manifest of every protected file's hash; the redacted summary carries the manifest hash, so the shareable side commits to the protected side."""
        counts = {}
        for v in self.fidx.values():
            for x in ("request", "response"):
                k = v["bodies"][x]["state"]
                counts[x + "_" + str(k)] = counts.get(x + "_" + str(k), 0) + 1
        man = {"schema": "me.full-manifest/1", "SENSITIVE": "lists protected evidence files", "run_id": self.cfg.get("run_id"), "session_id": self.cfg.get("session_id"), "written": now(), "exchanges": self.fidx}
        path = os.path.join(self.full.root, "manifest.json")
        with open(path, "w") as fh:
            json.dump(man, fh, indent=1)
        os.chmod(path, 0o600)
        return {"dir": self.full.root, "exchanges": len(self.fidx), "body_states": counts, "bytes_written": self.full.total, "largest_body": self.largest, "capture_incomplete": self.full.incomplete,
                "incomplete_reasons": self.full.reasons, "open_at_shutdown": self.open_at_shutdown, "manifest_sha256": sha_file(path),
                "limits": {k: self.cfg["full"][k] for k in ("min_free_bytes", "max_total_bytes", "max_body_bytes", "max_decoded_bytes", "decode", "redacted_text_max_bytes")},
                "websocket": "message payloads are counted, not stored, in full mode"}

    def _raw(self, st, flow, rec):
        """Raw retention (explicit policy only): unredacted headers and the kept body prefixes, owner-only file, marked sensitive. Never beside the redacted output unless the operator chose that directory."""
        try:
            cap = self.cfg["raw_max_bytes"]
            obj = {"SENSITIVE": "raw capture: may contain credentials and personal data", "flow_id": rec["flow_id"], "raw_id_hash": rec["raw_id_hash"],
                   "request_headers": [[k, v] for k, v in flow.request.headers.items(multi=True)], "request_path_with_query": flow.request.path,
                   "request_body_b64": base64.b64encode(st["req"]["data"][:cap]).decode(), "request_body_total": st["req"]["total"]}
            if getattr(flow, "response", None) is not None:
                obj.update(response_headers=[[k, v] for k, v in flow.response.headers.items(multi=True)], response_body_b64=base64.b64encode(st["res"]["data"][:cap]).decode(), response_body_total=st["res"]["total"])
            path = os.path.join(self.raw_dir, rec["flow_id"] + ".json")
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
            with os.fdopen(fd, "w") as fh:
                json.dump(obj, fh)
            rec["raw_ref"] = rec["flow_id"]
        except Exception as e:                                       # noqa: BLE001
            self._err("raw", e)

    # scope guards on the proxy host's own outbound connections (policy; off unless configured)
    def _dropped(self, host):
        return bool(host) and any(rx.search(host) for rx in self.drop)

    def server_connect(self, data):
        try:
            host = (data.server.address or [""])[0] or ""
            for fh, fp, th, tp in self.routes:                               # policy routing aid for a controlled endpoint: only the upstream connection moves; the client's request is recorded as sent
                if host.lower() == fh and data.server.address[1] == fp:
                    data.server.address = (th, tp)
                    host = th
                    break
            if self._dropped(host):
                data.server.error = "blocked: host is outside the capture scope (not contacted, not recorded)"
                return
            orig_name = self.client_route.get(getattr(data.client, "id", None), {}).get((host.lower(), (data.server.address or (None, None))[1]))
            if orig_name:                                            # upstream TLS keeps verifying the certificate against the name the client asked for (not against the routed address)
                data.server.sni = orig_name
            if self.allow is not None and not any(rx.search(host) for rx in self.allow):
                data.server.error = "blocked by the capture scope policy: upstream host not allowed"
                self.blocked += 1
                self._append("connections.jsonl", {"t": now(), "event": "upstream_blocked_by_policy", "server": (list(data.server.address)[:2] if data.server.address else None),
                                                   "client": (list(data.client.peername)[:2] if data.client.peername else None)})
        except Exception as e:                                       # noqa: BLE001
            self._err("server_connect", e)

    # TLS and connection metadata (no content)
    def tls_failed_client(self, data):
        try:
            if self._dropped(getattr(data.conn, "sni", None) or ""):
                return
            self.tls_failures += 1
            self._append("connections.jsonl", {"t": now(), "event": "tls_failed_client", "sni": getattr(data.conn, "sni", None), "client": (list(data.conn.peername)[:2] if data.conn.peername else None),
                                               "server": (list(data.context.server.address)[:2] if getattr(data.context.server, "address", None) else None),
                                               "error": self.red.text(str(getattr(data.conn, "error", "") or ""))[:200]})
        except Exception as e:                                       # noqa: BLE001
            self._err("tls_failed_client", e)

    def tls_failed_server(self, data):
        try:
            self._append("connections.jsonl", {"t": now(), "event": "tls_failed_server", "server": (list(data.conn.address)[:2] if data.conn.address else None), "error": self.red.text(str(getattr(data.conn, "error", "") or ""))[:200]})
        except Exception as e:                                       # noqa: BLE001
            self._err("tls_failed_server", e)

    def server_connected(self, data):
        try:
            if self._dropped((data.server.address or [""])[0] or "") or self._dropped(getattr(data.client, "sni", None) or ""):
                return
            self.conn_opened[data.server.id] = now()
            self._append("connections.jsonl", {"t": now(), "event": "server_connected", "server": (list(data.server.address)[:2] if data.server.address else None),
                                               "client": (list(data.client.peername)[:2] if data.client.peername else None), "sni": getattr(data.client, "sni", None)})
        except Exception as e:                                       # noqa: BLE001
            self._err("server_connected", e)

    def server_disconnected(self, data):
        """Close record of an upstream connection: how long it lasted and whether ANY HTTP message was seen on it. A connection with no message is a passthrough
        (or a failed) connection: its payload was not inspected. Byte counts are not exposed by mitmproxy for such connections and are not invented."""
        try:
            host = (data.server.address or [""])[0] or ""
            if self._dropped(host) or self._dropped(getattr(data.client, "sni", None) or ""):
                return
            t0 = self.conn_opened.pop(data.server.id, None)
            n = self.flows_per_server.pop(data.server.id, 0)
            self._append("connections.jsonl", {"t": now(), "event": "server_disconnected", "server": (list(data.server.address)[:2] if data.server.address else None),
                                               "client": (list(data.client.peername)[:2] if data.client.peername else None), "sni": getattr(data.client, "sni", None),
                                               "opened": t0, "duration_s": (round(now() - t0, 3) if t0 else None), "flows_seen": n,
                                               "error": self.red.text(str(getattr(data.server, "error", "") or ""))[:200] or None})
        except Exception as e:                                       # noqa: BLE001
            self._err("server_disconnected", e)

    def websocket_message(self, flow):
        try:
            st = self._state(flow)
            ws = st.setdefault("ws", {"messages": 0, "bytes": 0, "from_client": 0, "samples": []})
            m = flow.websocket.messages[-1]
            ws["messages"] += 1; ws["bytes"] += len(m.content); ws["from_client"] += 1 if m.from_client else 0
            if self.cfg["bodies"] and len(ws["samples"]) < self.cfg["websocket_samples"] and m.is_text:
                ws["samples"].append({"from_client": m.from_client, "text": redact_text(m.text[: self.cfg["max_decoded_bytes"]], self.red), "truncated": len(m.content) > self.cfg["max_decoded_bytes"]})
            if len(flow.websocket.messages) > 1:                      # do not keep message bodies in memory beyond the one just counted
                flow.websocket.messages[:-1] = []
        except Exception as e:                                       # noqa: BLE001
            self._err("websocket_message", e)

    def websocket_end(self, flow):
        try:
            st = self._state(flow)
            self._append("websocket.jsonl", {"t": now(), "flow_id": st["fid"], "host": flow.request.pretty_host, "path": self.red.text(flow.request.path.split("?", 1)[0]), **st.get("ws", {"messages": 0, "bytes": 0})})
        except Exception as e:                                       # noqa: BLE001
            self._err("websocket_end", e)


addons = [MeCapture()] if os.environ.get("ME_CAPTURE_CONFIG") else []
