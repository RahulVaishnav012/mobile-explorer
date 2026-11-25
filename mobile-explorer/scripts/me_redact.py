"""Phase 8: redaction of credentials and sensitive tokens in evidence COPIES. Standard library (Pillow only for screenshot copies).

What it does: replaces (1) the exact secret values it is given (resolved at export time from environment references, never stored), (2) values of password
fields, (3) well-known token shapes (JWT, bearer and authorization headers, `token=`/`password=`/`api_key=` pairs, long hex and long base64url strings) and
(4) e-mail addresses, in text, hierarchy XML, JSON records and, as black rectangles, in a copy of a screenshot.
What it does NOT do: it never edits the original (sealed) evidence; it does not recognise every secret; screenshots are redacted only where the hierarchy
gives a rectangle (password fields, nodes that show a given secret): any other visible text stays. A report lists what was replaced and the limits."""
import html, io, json, re

TOKEN_PATTERNS = (
    ("masked_password", re.compile("[\u2022\u25cf\u00b7*]{4,}[^\\s\u2022\u25cf\u00b7*]?")),      # a masked field; Android keeps the LAST typed character visible in its accessibility text
    ("jwt", re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{4,}\b")),
    ("bearer", re.compile(r"(?i)\b(bearer|basic)\s+[A-Za-z0-9._~+/=-]{12,}")),
    ("auth_header", re.compile(r"(?i)\b(authorization|proxy-authorization|cookie|set-cookie|x-api-key)\s*[:=]\s*[^\s,;\"']{6,}")),
    ("secret_pair", re.compile(r"(?i)\b(access[_-]?token|refresh[_-]?token|id[_-]?token|token|api[_-]?key|secret|passw(?:or)?d|pwd|session(?:id)?|sid)=[^&\s\"'<>]{3,}")),
    ("long_hex", re.compile(r"\b[0-9a-fA-F]{32,}\b")),
    ("long_b64", re.compile(r"\b(?=[A-Za-z0-9_-]*[A-Za-z])(?=[A-Za-z0-9_-]*\d)[A-Za-z0-9_-]{40,}\b")),
)
HASH_KEY_RE = re.compile(r"(sha1|sha256|sha512|md5|hash|digest|fingerprint|integrity|checksum|family|dfs_identity|key)$", re.I)
EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
ATTR_RE = re.compile(r'(\b(?:text|content-desc|hint|tooltip-text|resource-id)=")([^"]*)(")')
NODE_RE = re.compile(r"<[\w.$]+\s[^>]*?>")
BOUNDS_RE = re.compile(r'bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"')


def _xml_safe(v):
    """A replacement token inside an XML attribute must not contain a raw angle bracket."""
    return re.sub(r"<(redacted:[a-z0-9_-]+)>", r"&lt;\1&gt;", v)


class Redactor:
    def __init__(self, secrets=(), emails=True, min_secret_len=3):
        # longest first, so that a secret that contains another one is replaced whole
        self.secrets = sorted({s for s in secrets if isinstance(s, str) and len(s) >= min_secret_len}, key=len, reverse=True)
        self.emails = emails
        self.counts = {}

    def _n(self, kind, n=1):
        self.counts[kind] = self.counts.get(kind, 0) + n

    def text(self, s, hash_field=False, skip=()):
        """`hash_field=True`: the value sits under a key that names a hash or identifier (sha256, fingerprint, integrity ...): long hex and long base64 strings there are evidence
        metadata, not secrets, so only the exact secrets and the other token shapes are applied."""
        if not isinstance(s, str) or not s:
            return s
        for sec in self.secrets:
            for form in {sec, html.escape(sec, quote=True)}:
                if form in s:
                    self._n("secret_value", s.count(form))
                    s = s.replace(form, "<redacted:secret>")
        for kind, rx in TOKEN_PATTERNS:
            if (hash_field and kind in ("long_hex", "long_b64")) or kind in skip:
                continue
            s, n = rx.subn(f"<redacted:{kind}>", s)
            if n:
                self._n(kind, n)
        if self.emails:
            s, n = EMAIL_RE.subn("<redacted:email>", s)
            if n:
                self._n("email", n)
        return s

    def xml(self, xml):
        """Hierarchy text: attribute values are redacted; the text of a password node is replaced whatever it shows. The result stays well-formed."""
        def node(m):
            n = m.group(0)
            if 'password="true"' in n:
                n, k = re.subn(r'(\btext=")[^"]*(")', r"\1&lt;redacted:password-field&gt;\2", n)
                if k:
                    self._n("password_field", k)
            return ATTR_RE.sub(lambda a: a.group(1) + _xml_safe(self.text(a.group(2))) + a.group(3), n)
        return NODE_RE.sub(node, xml)

    def obj(self, o, key=""):
        if isinstance(o, str):
            return self.text(o, hash_field=bool(HASH_KEY_RE.search(key or "")))
        if isinstance(o, list):
            return [self.obj(x, key) for x in o]
        if isinstance(o, dict):
            return {k: self.obj(v, k) for k, v in o.items()}
        return o

    def rects(self, xml):
        """Rectangles (left, top, right, bottom) of nodes that must be hidden in a screenshot copy: password fields and nodes that show a given secret or an e-mail."""
        out = []
        for m in NODE_RE.finditer(xml):
            n = m.group(0)
            b = BOUNDS_RE.search(n)
            if not b:
                continue
            shown = " ".join(html.unescape(a.group(2)) for a in ATTR_RE.finditer(n) if a.group(1).startswith(("text", "content-desc", "hint")))
            hide = 'password="true"' in n or any(sec in shown for sec in self.secrets) or (self.emails and EMAIL_RE.search(shown)) or any(rx.search(shown) for k, rx in TOKEN_PATTERNS if k in ("jwt", "bearer", "auth_header", "secret_pair"))
            if hide:
                out.append(tuple(int(x) for x in b.groups()))
        return out

    def png(self, data, rects):
        """A copy of the screenshot with the rectangles painted black (the hierarchy and the screenshot share the display's pixel coordinates). Raises without Pillow."""
        from PIL import Image, ImageDraw
        im = Image.open(io.BytesIO(data)).convert("RGB")
        d = ImageDraw.Draw(im)
        for l, t, r, b in rects:
            d.rectangle([l, t, r, b], fill=(0, 0, 0))
        buf = io.BytesIO()
        im.save(buf, "PNG")
        self._n("screenshot_rectangles", len(rects))
        return buf.getvalue()

    def report(self):
        return {"replacements": dict(self.counts), "secret_values_given": len(self.secrets),
                "limits": ["original (sealed) evidence is not modified; only copies are redacted",
                           "only the secrets given, password fields, the listed token shapes and e-mail addresses are recognised: other sensitive text is not detected",
                           "screenshots are redacted only inside rectangles taken from the hierarchy (password fields and nodes showing a given secret, an e-mail or a token); other visible text is untouched",
                           "an empty replacement count is not proof that no secret was present"]}


def contains_secret(text, secrets):
    """True when any of the given secret values appears in the text (also in its XML-escaped form)."""
    return any(s and (s in text or html.escape(s, quote=True) in text) for s in secrets)


def load_secrets(refs, environ):
    """Resolve `env:NAME` references into values. -> (values, missing names). The values are never written anywhere by this module."""
    vals, missing = [], []
    for r in refs:
        name = r.split(":", 1)[1] if r.startswith("env:") else r
        v = environ.get(name)
        (vals if v else missing).append(v if v else name)
    return vals, missing


_THREADTIME = re.compile(r"^(\d\d-\d\d \d\d:\d\d:\d\d\.\d+)\s+(\d+)\s+(\d+)\s+([VDIWEFA])\s+(.*?):\s(.*)$")


def redact_device_log(text, app_pids, redactor=None):
    """Shareable form of a `logcat -v threadtime` dump. An application may log request and response bodies, credentials and personal data, so the MESSAGE of every line written by the target's own processes
    (`app_pids`) is withheld (timestamp, process, thread, level and tag stay: they are the evidence); every other line keeps its text with the standard token-shape redaction. The original stays in protected
    evidence. -> (redacted text, number of lines whose message was withheld)"""
    red = redactor or Redactor(())
    pids = {str(int(p)) for p in (app_pids or [])}
    out, withheld = [], 0
    for line in text.splitlines():
        m = _THREADTIME.match(line)
        if m and m.group(2) in pids:
            msg = m.group(6)
            out.append(f"{m.group(1)} {m.group(2)} {m.group(3)} {m.group(4)} {m.group(5)}: <message withheld: {len(msg)} characters written by the target app; original in protected evidence>")
            withheld += 1
        else:
            out.append(red.text(line))
    return "\n".join(out) + ("\n" if text.endswith("\n") else ""), withheld

