"""Phase 11 scanner: reads an APK (or a base plus split set) in ONE directory with existing tools and returns structured, masked observations. Standard library only; it imports nothing from the project, so the same
file runs locally and, sent as a script, on the execution host next to the APK. It never writes into the APK directory and never runs the application.

Tools (installed ones only, no downloads): aapt2 (package badge, manifest tree, resource table, `res/xml` trees), apksigner (signer, when present), baksmali (`list strings`, `list classes`: the DEX string table and the defined
classes), dexdump (`-s`, an INDEPENDENT cross-check of baksmali's string table, when present), strings (printable runs of native libraries). Python's zipfile reads the archive. apktool is not used: aapt2 already decodes the
manifest, the resource table and binary XML. No custom DEX parser exists; a DEX that baksmali cannot read is reported as unreadable with its reason, never skipped silently.

What it records: identity and hashes, zip inventory by class, manifest and resource text, DEX string references, defined class groups, native strings, text assets, version files. Observations carry a source reference
({apk, entry, kind, locator, digest}) that `resolve` can look up again. Values are masked: URLs keep scheme, host, port, a sanitized path and query NAMES (never query values, user information or fragments); configuration keys
keep their NAME and the SHAPE of the value (never the value); no observation carries a secret in its locator. Strings are classified as exact URLs, inferred endpoint patterns or heuristic candidates; nothing is called an API."""
import base64, concurrent.futures, glob, hashlib, json, os, re, shutil, struct, subprocess, sys, tempfile, zipfile, zlib
from urllib.parse import urlsplit, parse_qsl

SCHEMA = "me.static-scan/1"
DEFAULT_LIMITS = {"max_inflate_bytes": 20_000_000, "max_inflate_ratio": 200, "max_gzip_compressed_bytes": 20_000_000, "max_findings_per_kind": 400, "max_asset_bytes": 20_000_000, "max_native_bytes": 60_000_000, "max_res_xml": 20, "max_res_xml_bytes": 200_000, "max_zip_entries": 20000, "max_groups": 5000,
                  "dex_workers": 4, "tool_timeout": 600}
NETWORK_SCHEMES = ("http", "https", "ws", "wss", "ftp", "sftp", "rtsp", "rtmp", "mqtt", "mqtts")
WELL_KNOWN_NAMESPACE_HOSTS = ("schemas.android.com", "www.w3.org", "www.apache.org", "xmlpull.org", "ns.adobe.com", "schemas.microsoft.com", "www.opengis.net", "java.sun.com", "xml.org", "apache.org", "www.w3schools.com",
                              "developer.android.com", "developers.google.com", "source.android.com", "issuetracker.google.com", "creativecommons.org", "www.gnu.org", "opensource.org")
GENERIC_TLDS = {"test", "invalid", "local", "internal", "lan", "home", "example", "com", "org", "net", "io", "dev", "app", "edu", "gov", "co", "me", "ai", "cloud", "tech", "info", "biz", "xyz", "online", "site", "store", "tv", "us", "uk", "de", "fr", "jp", "cn", "ru", "in", "br", "eu"}
NOT_HOST_FIRST_LABELS = {"android", "androidx", "java", "javax", "kotlin", "kotlinx", "dalvik", "org", "com", "net", "io", "dev", "app", "edu", "gov", "co", "sun", "libcore", "junit", "jdk", "sdk", "google", "okhttp3", "retrofit2"}
KEY_NAME_RE = re.compile(r"(?i)(api[_-]?key|app[_-]?id|client[_-]?id|client[_-]?secret|sender[_-]?id|project[_-]?id|secret|token|password|passwd|credential|auth|bucket|database[_-]?url|web[_-]?client|oauth|private|dsn|endpoint|base[_-]?url|server[_-]?url)")
SHAPES = (("google_api_key_shape", re.compile(r"^AIza[0-9A-Za-z_\-]{35}$")), ("uuid_shape", re.compile(r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$")),
          ("hex_shape", re.compile(r"^[0-9a-fA-F]{16,}$")), ("jwt_shape", re.compile(r"^eyJ[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]{4,}$")), ("url_shape", re.compile(r"^[a-zA-Z][a-zA-Z0-9+.\-]*://")),
          ("colon_id_shape", re.compile(r"^[0-9]+:[0-9A-Za-z_\-:]+$")), ("base64_like_shape", re.compile(r"^[A-Za-z0-9+/_\-]{24,}={0,2}$")), ("numeric_shape", re.compile(r"^\d{5,}$")),
          ("short_word", re.compile(r"^[A-Za-z]{1,12}$")), ("text_with_spaces", re.compile(r"\s")))
URL_IN_TEXT = re.compile(r"[a-zA-Z][a-zA-Z0-9+.\-]{1,12}://[^\s\"'<>\\]{2,300}")
HOST_RE = re.compile(r"^[a-z0-9]([a-z0-9\-]{0,61}[a-z0-9])?(\.[a-z0-9]([a-z0-9\-]{0,61}[a-z0-9])?){1,4}$")
IPV4_RE = re.compile(r"^(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})$")
PATTERN_RE = re.compile(r"^/?[A-Za-z0-9_\-./]*/[A-Za-z0-9_\-./]*\{[A-Za-z0-9_]+\}[A-Za-z0-9_\-./{}]*$|^/?[A-Za-z0-9_\-.]+/\{[A-Za-z0-9_]+\}[A-Za-z0-9_\-./{}]*$")
SOURCE_FILE_EXT = re.compile(r"\.(cpp|hpp|cc|cxx|h|c|rs|py|java|kt|dart|go|swift|m|mm|so|a|o|s|asm|cmake|gradle|lua)(\b|$)", re.I)
MEDIA_EXT = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".ttf", ".otf", ".woff", ".woff2", ".mp3", ".mp4", ".ogg", ".wav", ".ico", ".bmp", ".svg", ".m4a", ".webm", ".mov")
VERSIONED_PATH_RE = re.compile(r"^/?(api/)?v[0-9]{1,2}/[A-Za-z0-9_\-./{}]{2,}$")
PATH_STRING_RE = re.compile(r"^/[A-Za-z0-9_\-./{}]{2,120}(\?[A-Za-z0-9_\-.=&%{}]{0,200})?$")
OS_PATH_ROOTS = {"buildbot", "home", "usr", "opt", "build", "external", "src", "Users", "third_party", "out", "Library", "private", "builds", "work", "workspace", "runner", "system", "system_ext", "proc", "data", "sdcard", "dev", "etc", "storage", "vendor", "apex", "mnt", "cache", "sys", "tmp", "lib", "lib64", "bin", "sbin", "usr", "var", "product", "odm", "oem", "root", "res", "assets", "android_asset", "android_res", "META-INF", "emulated", "acct", "config", "debug_ramdisk", "metadata", "linkerconfig", "efs"}
WORDLIKE_SEGMENT = re.compile(r"^(?:[A-Za-z][A-Za-z_\-]{1,}[0-9]{0,3}(?:\.[A-Za-z0-9]{1,5})?|[0-9]{1,8}|v[0-9]{1,2}|\{[A-Za-z0-9_]+\})$")
HEXISH = re.compile(r"^[0-9a-fA-F\-]{12,}$")


# ---- small helpers ------------------------------------------------------------------------------------------------
def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def digest16(s):
    return hashlib.sha256(s.encode("utf-8", "surrogatepass")).hexdigest()[:16]


def sanitize_segment(seg):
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
    return seg


def sanitize_path(path):
    return "/".join(sanitize_segment(s) for s in (path or "").split("/"))[:240]


def unescape_baksmali(line):
    """`baksmali list strings` prints each string as one line in double quotes with Java-style escapes."""
    s = line.rstrip("\n")
    if len(s) >= 2 and s[0] == '"' and s[-1] == '"':
        s = s[1:-1]
    out, i, n = [], 0, len(s)
    while i < n:
        c = s[i]
        if c != "\\" or i + 1 >= n:
            out.append(c); i += 1; continue
        d = s[i + 1]
        if d == "u" and i + 5 < n + 0 and re.match(r"[0-9a-fA-F]{4}", s[i + 2:i + 6]):
            out.append(chr(int(s[i + 2:i + 6], 16))); i += 6
        else:
            out.append({"n": "\n", "t": "\t", "r": "\r", "b": "\b", "f": "\f", '"': '"', "'": "'", "\\": "\\"}.get(d, d)); i += 2
    text = "".join(out)
    try:
        return text.encode("utf-16", "surrogatepass").decode("utf-16")      # joins surrogate pairs written as two \u escapes
    except UnicodeError:
        return text


def shape_of(value):
    for name, rx in SHAPES:
        if rx.search(value):
            return name
    return "other_text"


LONG_RUN = 4000            # characters; longer printable runs are scanned for URLs only
LONG_RUN_MAX_URLS = 5000
LONG_RUN_URL = re.compile(r"(?:https?|wss?)://[^\s\"'<>\\]{2,300}")      # anchored on the scheme: in a packed blob a neighbouring string can sit directly before it


def classify_string(s):
    """-> list of findings for one string (masked; no raw value is returned). kinds: url (exact_string or embedded_in_text), endpoint_pattern (inferred_pattern), ip_literal and host_candidate (heuristic_candidate)."""
    out = []
    if not s:
        return out
    if len(s) > LONG_RUN:
        # a long printable run (a packed string table such as Hermes' string storage, minified JavaScript on one line): the whole run is not a
        # string, so only the URLs inside it are taken, each with the digest of the run (the reference is the run). Paths and patterns need
        # the string boundaries and are not inferred from a long run.
        for m in list(LONG_RUN_URL.finditer(s))[:LONG_RUN_MAX_URLS]:
            for f in classify_string(m.group(0)):
                if f["kind"] == "url":
                    f["evidence"] = "embedded_in_text"; f["digest"] = digest16(s); out.append(f)
        return out
    found_url = False
    for m in URL_IN_TEXT.finditer(s):
        raw = m.group(0).rstrip(".,;)]}'\"")
        sch = raw.split("://", 1)[0].lower()
        if sch not in NETWORK_SCHEMES:
            # a packed string table can put letters of the previous string directly before the scheme ("...ghttp://host"): take the network scheme at the end
            for ns in ("https", "http", "wss", "ws"):
                if sch.endswith(ns):
                    raw = ns + raw[len(sch):]; break
        try:
            u = urlsplit(raw)
        except ValueError:
            continue
        if u.scheme.lower() not in NETWORK_SCHEMES or not u.hostname:
            continue
        found_url = True
        host = u.hostname.lower()
        if not re.fullmatch(r"[a-z0-9.\-]+|[0-9a-f:.]+", host):                     # a format string or template ("https://%s/..."): not a host, an inferred pattern
            out.append({"kind": "endpoint_pattern", "evidence": "inferred_pattern", "pattern": f"{u.scheme.lower()}://{{host}}{sanitize_path(u.path)}", "digest": digest16(s)})
            continue
        try:
            port = u.port
        except ValueError:
            port = None
        out.append({"kind": "url", "evidence": "exact_string" if raw == s else "embedded_in_text", "scheme": u.scheme.lower(), "host": host, "port": port, "path": sanitize_path(u.path),
                    "query_names": sorted({k[:40] for k, _ in parse_qsl(u.query, keep_blank_values=True)})[:10], "userinfo_present": bool(u.username or u.password), "fragment_dropped": bool(u.fragment),
                    "well_known_namespace": host in WELL_KNOWN_NAMESPACE_HOSTS, "digest": digest16(s)})
    if found_url:
        return out
    if PATTERN_RE.match(s) or VERSIONED_PATH_RE.match(s):
        out.append({"kind": "endpoint_pattern", "evidence": "inferred_pattern", "pattern": sanitize_path(s), "digest": digest16(s)})
        return out
    segs = s.split("?")[0].strip("/").split("/")
    if (PATH_STRING_RE.match(s) and segs[0] not in OS_PATH_ROOTS and len(segs) >= 2 and len(segs) <= 8 and "{" not in s and ".." not in segs and "//" not in s.split("?")[0]
            and not SOURCE_FILE_EXT.search(s.split("?")[0]) and max(len(x) for x in segs) <= 60 and all(WORDLIKE_SEGMENT.match(x) for x in segs)):
        base, _, q = s.partition("?")
        out.append({"kind": "path_string", "evidence": "exact_string", "path": sanitize_path(base), "query_names": sorted({k[:40] for k, _ in parse_qsl(q, keep_blank_values=True)})[:10], "note": "a path-like string: the host and the role are not known", "digest": digest16(s)})
        return out
    m = IPV4_RE.match(s)
    if m and all(int(g) <= 255 for g in m.groups()):
        a, b = int(m.group(1)), int(m.group(2))
        cls = "loopback" if a == 127 else "private" if (a == 10 or (a == 172 and 16 <= b <= 31) or (a == 192 and b == 168)) else "link_local" if (a == 169 and b == 254) else "other"
        out.append({"kind": "ip_literal", "evidence": "heuristic_candidate", "ip_class": cls, "address": s, "note": "four dotted numbers: may be a version string", "digest": digest16(s)})
        return out
    if "." in s and len(s) <= 80 and HOST_RE.match(s):
        labels = s.split(".")
        if labels[-1] in GENERIC_TLDS and labels[0] not in NOT_HOST_FIRST_LABELS and not (len(labels) >= 3 and labels[0] in GENERIC_TLDS):
            out.append({"kind": "host_candidate", "evidence": "heuristic_candidate", "host": s, "digest": digest16(s)})
    return out


def run(cmd, timeout=600, stdin=None):
    try:
        r = subprocess.run(cmd, input=stdin, capture_output=True, timeout=timeout)
        return r.returncode, r.stdout, r.stderr.decode("utf-8", "replace")
    except subprocess.TimeoutExpired:
        return 124, b"", "timeout"
    except OSError as e:
        return 127, b"", type(e).__name__


def find_tool(name, sdk=None):
    p = shutil.which(name)
    if p:
        return p
    for root in filter(None, [sdk, os.environ.get("ANDROID_SDK_ROOT"), os.environ.get("ANDROID_HOME")]):
        c = sorted(glob.glob(os.path.join(root, "build-tools", "*", name)))
        if c:
            return c[-1]
    return None


def first_line(text, n=100):
    return (text.strip().splitlines() or [""])[0][:n]


# ---- zip inventory ------------------------------------------------------------------------------------------------
def entry_class(name):
    if name == "AndroidManifest.xml":
        return "manifest"
    if re.fullmatch(r"classes\d*\.dex", name):
        return "dex"
    if name == "resources.arsc":
        return "resource_table"
    if name.startswith("res/"):
        return "resource_xml" if name.endswith(".xml") else "resource_file"
    if name.startswith("assets/"):
        return "asset"
    if re.match(r"lib/[^/]+/.+\.so$", name):
        return "native_lib"
    if name.startswith("META-INF/"):
        return "meta_inf"
    return "other"


def manifest_index(text):
    """Elements of an `aapt2 dump xmltree` manifest text with their line number, tag and name attribute: the locators of manifest observations."""
    idx, cur = [], None
    for ln, line in enumerate(text.splitlines(), 1):
        s = line.strip()
        m = re.match(r"^E: (\S+) \(line=(\d+)\)", s)
        if m:
            cur = {"line": int(m.group(2)), "tag": m.group(1), "name": None}; idx.append(cur); continue
        if cur is not None and cur["name"] is None and s.startswith("A: ") and re.search(r":name\(0x[0-9a-f]+\)=\"", s):
            mm = re.search(r"=\"((?:[^\"\\]|\\.)*)\"", s)
            if mm:
                cur["name"] = mm.group(1)
    return idx


CONFIG_RE = re.compile(r"^[A-Za-z0-9_+\-]{1,40}$")


QUOTED = re.compile(r'"((?:[^"\\]|\\.)*)"')


def extra_resource_values(text):
    """String literals inside array, plurals and style resources from `aapt2 dump resources` (text output; nothing is decoded beyond what aapt2 prints):
    yields (locator, raw). Locators: `array/NAME[i]`, `plurals/NAME:quantity`, `style/NAME:0xATTR`, each with `@config` when not the default. References
    (@string/x), numbers and booleans are not strings and are skipped."""
    cur, cfg, kind, idx = None, "", None, 0
    for line in text.splitlines():
        m = re.match(r"^\s+resource 0x[0-9a-f]+ ([a-z]+)/(\S+)", line)
        if m:
            cur, kind = (m.group(1), m.group(2)), None; continue
        m = re.match(r"^\s+\((.*?)\) \((array|plurals|style)\)", line)
        if m and cur and (m.group(1) == "" or CONFIG_RE.match(m.group(1))):
            cfg, kind, idx = m.group(1), m.group(2), 0; continue
        if not kind or not cur or cur[0] != kind:
            continue
        sfx = "" if cfg == "" else "@" + cfg
        if kind == "array":
            ml = re.match(r"^\s+\[(.*)\]\s*$", line)
            if ml:
                for part in re.findall(r'"(?:[^"\\]|\\.)*"|[^,\s][^,]*', ml.group(1)):
                    if part.startswith('"'):
                        raw = part[1:-1]; yield f"array/{cur[1]}[{idx}]{sfx}", (unescape_baksmali('"' + raw + '"') if "\\" in raw else raw)
                    idx += 1
        else:
            ml = re.match(r'^\s+(\w+|0x[0-9a-f]+)="((?:[^"\\]|\\.)*)"\s*$', line)
            if ml:
                raw = ml.group(2); yield f"{kind}/{cur[1]}:{ml.group(1)}{sfx}", (unescape_baksmali('"' + raw + '"') if "\\" in raw else raw)


def parse_resources(text, limit_findings):
    """Resource-table facts from `aapt2 dump resources`: counts by type; string values in EVERY configuration (default `()` and alternates such as `de`, `night`, `v24`) classified by NAME and SHAPE (the value is never returned); the true file path of every xml and raw resource
    (resource paths may be shortened, so a directory name is not evidence); and which value types are counted but not decoded."""
    counts, values, files, ids, cur = {}, {}, {"xml": [], "raw": []}, {}, None
    for line in text.splitlines():
        m = re.match(r"^\s+type (\S+) id=\S+ entryCount=(\d+)", line)
        if m:
            counts[m.group(1)] = counts.get(m.group(1), 0) + int(m.group(2)); continue
        m = re.match(r"^\s+resource (0x[0-9a-f]+) ([a-z]+)/(\S+)", line)
        if m:
            cur = (m.group(2), m.group(3))
            if cur[0] in ("xml", "raw"):
                ids[m.group(1)] = f"{cur[0]}/{cur[1]}"
            continue
        m = re.match(r"^\s+\((.*?)\) \(file\) (\S+) type=(\S+)", line)
        if m and cur and cur[0] in ("xml", "raw") and (m.group(1) == "" or CONFIG_RE.match(m.group(1))) and len(files[cur[0]]) < 800:
            files[cur[0]].append({"name": cur[1], "config": m.group(1) or "default", "path": m.group(2), "filetype": m.group(3)}); continue
        m = re.match(r'^\s+\((.*?)\) "(.*)"$', line)
        if m and cur and cur[0] == "string" and (m.group(1) == "" or CONFIG_RE.match(m.group(1))):
            values.setdefault(cur[1], {})[m.group(1) or "default"] = unescape_baksmali('"' + m.group(2) + '"') if "\\" in m.group(2) else m.group(2)
    by_config, keyed, findings = {}, [], []
    for name, byc in values.items():
        dflt = byc.get("default")
        for cfg, raw in byc.items():
            by_config[cfg] = by_config.get(cfg, 0) + 1
            if cfg != "default" and dflt is not None and raw == dflt:
                continue                                                              # the same text as the default: nothing new
            ref = {"kind": "resource", "locator": f"string/{name}" + ("" if cfg == "default" else "@" + cfg), "digest": digest16(raw)}
            if KEY_NAME_RE.search(name):
                keyed.append({"kind": "config_key", "evidence": "exact_declared", "name": name, "config": cfg, "value_shape": shape_of(raw), "value_length": len(raw), "ref": ref})
            for f in classify_string(raw):
                if f["kind"] == "url":
                    f["ref"] = ref; f["config"] = cfg; findings.append(f)
    extra = 0
    for loc, raw in extra_resource_values(text):                                  # array items, plural items and style string items: scanned for URLs, never output
        extra += 1
        for f in classify_string(raw):
            if f["kind"] == "url":
                f["ref"] = {"kind": "resource", "locator": loc, "digest": digest16(raw)}; f["config"] = loc.split("@", 1)[1] if "@" in loc else "default"; findings.append(f)
    not_decoded = {t: n for t, n in counts.items() if t not in ("string", "xml", "raw", "array", "plurals", "style")}
    return {"counts_by_type": counts, "string_values_total": sum(by_config.values()), "string_values_default_config": by_config.get("default", 0), "configs_with_string_values": len(by_config),
            "string_values_by_config_top": sorted(by_config.items(), key=lambda kv: -kv[1])[:8], "config_values_scanned": "all configurations", "extra_string_items_scanned": extra,
            "config_keys": keyed[:limit_findings], "urls": findings[:limit_findings], "files": files, "ids_xml_raw": ids,
            "value_types_counted_not_decoded": not_decoded}


# ---- DEX ----------------------------------------------------------------------------------------------------------
def dex_header_ok(path):
    try:
        with open(path, "rb") as f:
            h = f.read(8)
    except OSError:
        return False, "unreadable"
    if h[:4] != b"dex\n" or not re.match(rb"\d{3}\x00", h[4:8]):
        return False, "not a DEX header (magic bytes absent)"
    return True, h[4:7].decode()


def scan_dex(apk_path, entry, tmpdir, tools, limits, cross_check):
    res = {"entry": entry, "status": "ok", "reason": None, "strings_total": 0, "classes_total": 0, "findings": [], "truncated": {}, "package_groups": [], "other_uri_strings": 0, "cross_check": None}
    with zipfile.ZipFile(apk_path) as z:
        info = z.getinfo(entry); res["bytes"] = info.file_size
        p = os.path.join(tmpdir, os.path.basename(apk_path) + "." + entry)
        with open(p, "wb") as out:
            out.write(z.read(entry))
    os.chmod(p, 0o600)
    ok, ver = dex_header_ok(p)
    if not ok:
        res.update(status="malformed", reason=ver); return res
    res["dex_version"] = ver
    if not tools.get("baksmali"):
        res.update(status="tool_missing", reason="baksmali is not installed"); return res
    per_kind, counts = {}, {}
    errp = p + ".err"
    bk = subprocess.Popen([tools["baksmali"], "list", "strings", p], stdout=subprocess.PIPE, stderr=open(errp, "wb"))
    texts = [] if cross_check and tools.get("dexdump") else None
    idx = 0
    for raw in bk.stdout:
        line = raw.decode("utf-8", "replace")
        s = unescape_baksmali(line)
        if texts is not None:
            texts.append(s)
        for f in classify_string(s):
            k = f["kind"]
            counts[k] = counts.get(k, 0) + 1
            if per_kind.get(k, 0) >= limits["max_findings_per_kind"]:
                res["truncated"][k] = True; continue
            per_kind[k] = per_kind.get(k, 0) + 1
            f["ref"] = {"kind": "dex_string", "entry": entry, "locator": f"string_ids[{idx}]", "digest": f["digest"]}
            res["findings"].append(f)
        if "://" in s and not URL_IN_TEXT.search(s):
            res["other_uri_strings"] += 1
        idx += 1
    bk.wait()
    err = open(errp, "rb").read(4000).decode("utf-8", "replace")
    res["strings_total"] = idx; res["finding_counts"] = counts
    if bk.returncode != 0 or idx == 0:
        res.update(status="unreadable", reason="baksmali could not read the DEX (" + first_line(err, 80).replace(p, "<dex>") + ")"); res["findings"] = []; return res
    rc, out, err = run([tools["baksmali"], "list", "classes", p], limits["tool_timeout"])
    groups = {}
    if rc == 0:
        for cl in out.decode("utf-8", "replace").splitlines():
            m = re.match(r"^L([^;]+);$", cl.strip())
            if m:
                res["classes_total"] += 1
                parts = m.group(1).split("/")[:-1][:4]
                key = "/".join(parts)
                groups[key] = groups.get(key, 0) + 1
    res["package_groups"] = sorted(groups.items(), key=lambda kv: -kv[1])[:limits["max_groups"]]
    res["package_groups_truncated"] = len(groups) > limits["max_groups"]
    if texts is not None:
        res["cross_check"] = cross_check_dexdump(tools["dexdump"], p, texts, limits)
    return res


def cross_check_dexdump(dexdump, path, texts, limits):
    """An independent tool's view of the same string table: counts must agree, and every string dexdump prints as printable must equal baksmali's string at that index."""
    rc, out, err = run([dexdump, "-s", path], limits["tool_timeout"])
    if rc != 0:
        return {"tool": "dexdump", "status": "failed", "reason": first_line(err, 80)}
    total, compared, mismatches, count = None, 0, 0, 0
    for line in out.decode("utf-8", "replace").splitlines():
        m = re.match(r"^Displaying (\d+) strings", line)
        if m:
            total = int(m.group(1)); continue
        m = re.match(r"^  string\[(\d+)\] - '(.*)'$", line)
        if not m:
            continue
        count += 1
        i, val = int(m.group(1)), m.group(2)
        if val == "skipped (not printable)":
            continue
        compared += 1
        if i >= len(texts) or texts[i] != val:
            mismatches += 1
    return {"tool": "dexdump", "status": "ok", "strings_reported": total, "strings_baksmali": len(texts), "count_equal": total == len(texts) == count, "printable_compared": compared, "mismatches": mismatches}


# ---- native, assets, version files ----------------------------------------------------------------------------------------
def strings_findings(data, tools, limits, ref_kind, entry, pre=""):
    """Printable runs (`strings`) of a binary blob, classified; URLs, exact path strings and inferred patterns that survive the strict rules. -> (runs scanned, findings)"""
    rc, out, err = run([tools["strings"], "-a", "-n", "8", "-t", "x"], limits["tool_timeout"], data)
    per_kind, scanned, found, seen, dup, trunc = {}, 0, [], set(), 0, set()
    for line in out.decode("utf-8", "replace").splitlines():
        m = re.match(r"^\s*([0-9a-f]+) (.*)$", line)
        if not m:
            continue
        scanned += 1
        for f in classify_string(m.group(2)):
            if f["kind"] not in ("url", "endpoint_pattern", "path_string"):
                continue
            if (f["kind"], f["digest"], f.get("host"), f.get("path")) in seen:
                dup += 1; continue                                                   # the same observation again: counted, not recorded (so repeats cannot use up the cap)
            if per_kind.get(f["kind"], 0) >= limits["max_findings_per_kind"]:
                trunc.add(f["kind"]); continue
            seen.add((f["kind"], f["digest"], f.get("host"), f.get("path")))
            per_kind[f["kind"]] = per_kind.get(f["kind"], 0) + 1
            f["ref"] = {"kind": ref_kind, "entry": entry, "locator": pre + "offset:0x" + m.group(1), "digest": f["digest"]}
            found.append(f)
    return scanned, found, {"repeated_observations_not_recorded": dup, "truncated_kinds": sorted(trunc)}


def scan_native(z, entry, tools, limits):
    info = z.getinfo(entry)
    res = {"entry": entry, "bytes": info.file_size, "status": "ok", "reason": None, "findings": [], "strings_scanned": 0}
    if info.file_size > limits["max_native_bytes"]:
        res.update(status="skipped", reason="larger than the native-library limit"); return res
    data = z.read(entry)
    if data[:4] != b"\x7fELF":
        res.update(status="not_elf", reason="no ELF magic"); return res
    if not tools.get("strings"):
        res.update(status="tool_missing", reason="strings is not installed"); return res
    res["strings_scanned"], res["findings"], res["stats"] = strings_findings(data, tools, limits, "native_string", entry)
    return res


GZIP_MAGIC = b"\x1f\x8b"
NESTED_MAGIC = ((b"\x1f\x8b", "gzip"), (b"PK\x03\x04", "zip"), (b"BZh", "bzip2"), (b"\xfd7zXZ\x00", "xz"), (b"7z\xbc\xaf\x27\x1c", "7z"))


def inflate_bounded(data, limits):
    """Inflate ONE gzip member held in memory, bounded: compressed size, inflated size and expansion ratio are limited; invalid, truncated and
    over-limit data are reported, never raised. Nothing is executed and nothing nested is unpacked. -> (bytes or None, provenance dict).
    status: ok (trailing zero padding is noted) | trailing_data (more bytes after the first member: not read, so the inspection is partial) | truncated (the partial output is returned) | invalid | compressed_too_large | expansion_limit | ratio_limit."""
    info = {"method": "gzip", "compressed_bytes": len(data), "limits": {"max_inflate_bytes": limits["max_inflate_bytes"], "max_inflate_ratio": limits["max_inflate_ratio"]}}
    if len(data) > limits["max_gzip_compressed_bytes"]:
        info["status"] = "compressed_too_large"; return None, info
    d = zlib.decompressobj(16 + zlib.MAX_WBITS); out = bytearray(); pos, cap = 0, limits["max_inflate_bytes"]
    try:
        while pos < len(data) and not d.eof:
            chunk = data[pos:pos + 65536]; pos += len(chunk)
            while chunk:
                out += d.decompress(chunk, cap + 1 - len(out))
                consumed = pos - len(d.unconsumed_tail)
                if len(out) > cap:
                    info["status"] = "expansion_limit"; info["inflated_bytes_at_stop"] = len(out); return None, info
                if len(out) > (1 << 20) and len(out) > limits["max_inflate_ratio"] * max(consumed, 1):
                    info["status"] = "ratio_limit"; info["inflated_bytes_at_stop"] = len(out); return None, info
                chunk = d.unconsumed_tail
    except zlib.error:
        info["status"] = "invalid"; return None, info
    info["inflated_bytes"] = len(out)
    if not d.eof:
        info["status"] = "truncated"
    else:
        info["status"] = "ok"
        rest = d.unused_data
        if rest:
            info["trailing_bytes_not_read"] = len(rest)
            if not rest.strip(b"\x00"):
                info["trailing_kind"] = "zero_padding"                       # harmless padding: reported, the content was fully inspected
            else:
                # more data after the first member: a second gzip member or other bytes. NOT read, NOT unpacked, so the asset was inspected only in part.
                info["trailing_kind"] = "additional_gzip_member" if rest[:2] == GZIP_MAGIC else "other_data"
                info["status"] = "trailing_data"
    info["inflated_sha256"] = hashlib.sha256(bytes(out)).hexdigest()
    return bytes(out), info


def scan_asset(z, entry, tools, limits, role="asset"):
    info = z.getinfo(entry)
    res = {"entry": entry, "bytes": info.file_size, "text": False, "status": "ok", "findings": [], "role": role}
    if info.file_size > limits["max_native_bytes"]:
        res["status"] = "skipped_large"; return res
    data = z.read(entry)
    pre = ""                                                                  # locator prefix: "gz:" when the observation is in the INFLATED content of this entry
    if data[:2] == GZIP_MAGIC:
        inflated, prov = inflate_bounded(data, limits); res["inflated"] = prov; res["bytes_compressed"] = len(data)
        if inflated is None or prov["status"] not in ("ok", "truncated", "trailing_data"):
            res["status"] = "gzip_" + prov["status"]; return res
        data, pre = inflated, "gz:"
        if prov["status"] == "truncated":
            res["status"] = "gzip_truncated_partial_scan"
        elif prov["status"] == "trailing_data":
            res["status"] = "gzip_first_member_only"
        for magic, kind in NESTED_MAGIC:
            if data.startswith(magic):
                prov["nested_archive"] = kind; res["status"] = "gzip_nested_archive_not_unpacked"; return res
    text = None
    if b"\x00" not in data[:4096]:
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            text = None
    if text is None:
        if entry.lower().endswith(MEDIA_EXT):
            res["status"] = "media_not_scanned"; return res
        if not tools.get("strings"):
            res["status"] = "tool_missing"; return res
        res["status"] = res["status"] if res["status"] in ("gzip_truncated_partial_scan", "gzip_first_member_only") else "binary_strings_scanned"
        res["strings_scanned"], res["findings"], res["stats"] = strings_findings(data, tools, limits, "binary_string", entry, pre)
        res["magic"] = data[:8].hex()
        return res
    if len(data) > limits["max_asset_bytes"]:
        res["status"] = "skipped_large_text"; return res
    res["text"] = True
    per_kind, seen, dup, trunc = {}, set(), 0, set()
    for ln, line in enumerate(text.splitlines(), 1):
        for f in classify_string(line.strip()) if len(line) < 400 else [x for x in classify_string(line) if x["kind"] == "url"]:      # long lines: URLs only (see classify_string)
            if f["kind"] not in ("url", "endpoint_pattern", "path_string"):
                continue
            key = (f["kind"], f["digest"], f.get("host"), f.get("path"))
            if key in seen:
                dup += 1; continue
            if per_kind.get(f["kind"], 0) >= limits["max_findings_per_kind"]:
                trunc.add(f["kind"]); continue
            seen.add(key); per_kind[f["kind"]] = per_kind.get(f["kind"], 0) + 1
            f["ref"] = {"kind": "asset_text", "entry": entry, "locator": f"{pre}line:{ln}", "digest": f["digest"]}
            res["findings"].append(f)
    res["stats"] = {"repeated_observations_not_recorded": dup, "truncated_kinds": sorted(trunc)}
    return res


# ---- bundle and framework formats (detection by file names and magic bytes; the extraction that is supported is stated per format) -------------------------
BUNDLE_SUPPORT = {
    "flutter": "JSON, JS, CSS and text files under flutter_assets are scanned for URLs; libapp.so (the Dart AOT snapshot) and libflutter.so are string-scanned only (printable ASCII runs, URLs and strict path or pattern shapes): Dart code, symbols, compressed (NOTICES.Z) and two-byte strings are not decoded; a debug build's kernel_blob.bin is not parsed.",
    "react_native_hermes": "the bundle is identified by its magic bytes and its header is read (bytecode version, counts); its content is string-scanned only (printable runs); Hermes bytecode is NOT decoded, disassembled or decompiled; the string storage is one packed blob without string boundaries, so a URL, host or path taken from it can run into the neighbouring string and a string is never extracted as a unit, so strings stored in a form the printable scan does not see (for example UTF-16) and all code are not extracted.",
    "react_native_javascript": "the JavaScript bundle is scanned as text for URLs and path shapes within the size limit; it is not parsed or deobfuscated.",
    "cordova_web": "web assets are scanned as text for URLs within the size limit; scripts are not executed or parsed.",
    "unity": "native libraries and data files are string-scanned only; managed code in global-metadata.dat is not parsed.",
    "xamarin_maui": "managed assemblies (.dll) are string-scanned only if they are assets; assembly metadata is not parsed.",
}


HERMES_MAGIC = bytes.fromhex("c61fbc03c103191f")


def parse_hermes_header(data):
    """Identify Hermes bytecode from the file header ONLY (magic, bytecode version, file length and the table counts). Functions, instructions
    and the string table are NOT decoded. The field layout (magic u64, version u32, source hash 20 bytes, then u32 values: file length, global
    code index, function count, string kind count, identifier count, string count, overflow string count, string storage size) is the one
    this code was checked against; a file length that disagrees with the entry size marks the numbers as unreliable."""
    import struct
    if data[:8] != HERMES_MAGIC:
        return {"status": "not_hermes_magic"}
    if len(data) < 32 + 8 * 4:
        return {"status": "truncated_header", "bytes": len(data)}
    version = struct.unpack_from("<I", data, 8)[0]
    fl, gci, fc, skc, ic, sc, osc, sss = struct.unpack_from("<8I", data, 32)
    ok = fl == len(data)
    out = {"status": "ok" if ok else "file_length_mismatch", "bytecode_version": version, "file_length_declared": fl, "entry_size": len(data),
           "function_count": fc, "identifier_count": ic, "string_count": sc, "overflow_string_count": osc, "string_storage_bytes": sss,
           "decoded": "header only: no function, instruction or string-table decoding"}
    if not ok:
        out["note"] = "declared length differs from the entry size: the counts may be wrong (different layout, truncated or modified file)"
    return out


def detect_bundles(z, entries):
    names = [e["n"] for e in entries]
    out = []

    def has(rx):
        return [n for n in names if re.search(rx, n)]
    fl = has(r"^lib/[^/]+/libflutter\.so$") + has(r"^assets/flutter_assets/") + has(r"^lib/[^/]+/libapp\.so$") + has(r"(^|/)(kernel_blob\.bin|vm_snapshot_data|isolate_snapshot_data)$")
    if fl:
        out.append({"format": "flutter", "evidence_entries": sorted(set(fl))[:40], "engine_files": sorted(set(has(r"^lib/[^/]+/libflutter\.so$"))), "app_code_files": sorted(set(has(r"^lib/[^/]+/libapp\.so$") + has(r"(kernel_blob\.bin|isolate_snapshot_data|vm_snapshot_data)$"))),
                    "assets_dir": "assets/flutter_assets/" if has(r"^assets/flutter_assets/") else None, "build_mode_hint": "debug (kernel_blob.bin present)" if has(r"kernel_blob\.bin$") else ("release or profile (AOT libapp.so)" if has(r"libapp\.so$") else "unknown")})
    rn = has(r"(^|/)index\.android\.bundle$") + has(r"^lib/[^/]+/(libhermes[^/]*|libreactnative[^/]*|libjsc)\.so$")
    for b in has(r"(^|/)index\.android\.bundle$"):
        data = z.read(b); magic = data[:8]
        hdr = parse_hermes_header(data) if magic == HERMES_MAGIC else None
        out.append({"format": "react_native_hermes" if magic == HERMES_MAGIC else "react_native_javascript", "evidence_entries": [b], "magic_bytes": magic.hex(), **({"hermes_header": hdr} if hdr else {}), "engine_files": sorted(set(has(r"^lib/[^/]+/libhermes[^/]*\.so$")))[:6]})
    if rn and not has(r"index\.android\.bundle$"):
        out.append({"format": "react_native_javascript", "evidence_entries": sorted(set(rn))[:10], "note": "engine libraries without a bundle file found"})
    if has(r"^assets/www/") or has(r"^assets/public/index\.html$"):
        out.append({"format": "cordova_web", "evidence_entries": sorted(set(has(r"^assets/www/") + has(r"^assets/public/")))[:10]})
    if has(r"^lib/[^/]+/libunity\.so$") or has(r"^assets/bin/Data/"):
        out.append({"format": "unity", "evidence_entries": sorted(set(has(r"^lib/[^/]+/libunity\.so$") + has(r"^assets/bin/Data/")))[:10]})
    if has(r"^assemblies/") or has(r"^lib/[^/]+/(libmonodroid|libxamarin-app)\.so$"):
        out.append({"format": "xamarin_maui", "evidence_entries": sorted(set(has(r"^assemblies/") + has(r"^lib/[^/]+/(libmonodroid|libxamarin-app)\.so$")))[:10]})
    for b in out:
        b["supported_extraction"] = BUNDLE_SUPPORT.get(b["format"])
        b["detection_basis"] = "file names" + (" and magic bytes" if b["format"].startswith("react_native") else "")
    return out


# ---- one APK ------------------------------------------------------------------------------------------------------
def scan_apk(path, tools, limits, tmpdir, cross_check, sdk):
    name = os.path.basename(path)
    out = {"name": name, "bytes": os.path.getsize(path), "sha256": sha256_file(path), "problems": []}
    try:
        z = zipfile.ZipFile(path)
        bad = z.testzip()
    except Exception as e:
        out.update(zip_ok=False, package=None); out["problems"].append(f"{name}: not a readable zip ({type(e).__name__})"); return out
    out["zip_ok"] = bad is None
    if bad is not None:
        out["problems"].append(f"{name}: a zip entry failed its integrity test")
    infos = z.infolist()
    entries = [{"n": i.filename, "size": i.file_size, "csize": i.compress_size, "crc": f"{i.CRC:08x}", "cls": entry_class(i.filename)} for i in infos[:limits["max_zip_entries"]]]
    by_class = {}
    for e in entries:
        c = by_class.setdefault(e["cls"], {"count": 0, "size": 0}); c["count"] += 1; c["size"] += e["size"]
    out["zip"] = {"entries_total": len(infos), "entries_listed": len(entries), "by_class": by_class, "entries": entries}
    # identity (aapt2 badging)
    rc, bout, berr = run([tools["aapt2"], "dump", "badging", path]) if tools.get("aapt2") else (127, b"", "aapt2 missing")
    btxt = bout.decode("utf-8", "replace")
    m = re.search(r"^package: name='([^']+)'([^\n]*)", btxt, re.M)                        # versionCode and versionName are optional in a manifest: parse the fields separately
    if not m:
        out["problems"].append(f"{name}: aapt2 could not read the package badge"); out["package"] = None
    else:
        vc, vn = re.search(r"versionCode='(\d+)'", m.group(2)), re.search(r"versionName='([^']*)'", m.group(2))
        out.update(package=m.group(1), version_code=int(vc.group(1)) if vc else None, version_name=vn.group(1) if vn else None)
        sp = re.search(r"split='([^']+)'", btxt); out["split"] = sp.group(1) if sp else None
        la = re.search(r"launchable-activity: name='([^']+)'", btxt); out["launchable_activity"] = la.group(1) if la else None
        for k, rx in (("min_sdk", r"sdkVersion:'(\d+)'"), ("target_sdk", r"targetSdkVersion:'(\d+)'")):
            mm = re.search(rx, btxt); out[k] = int(mm.group(1)) if mm else None
    if tools.get("apksigner"):
        rc, sout, serr = run([tools["apksigner"], "verify", "-v", "--print-certs", path])
        stxt = sout.decode("utf-8", "replace")
        sh = re.findall(r"certificate SHA-256 digest: ([0-9a-f]+)", stxt)
        out["signer"] = {"state": "verified" if rc == 0 else "verification_failed", "sha256": sh, "schemes_verified": [m for m, v in re.findall(r"Verified using (v[0-9.]+) scheme[^:\n]*: (true|false)", stxt) if v == "true"],
                         "signer_count": (lambda m: int(m.group(1)) if m else None)(re.search(r"Number of signers: (\d+)", stxt))}
    else:
        out["signer"] = {"state": "unavailable", "sha256": [], "reason": "apksigner is not installed here"}
    # manifest and resources
    if "AndroidManifest.xml" in z.namelist() and tools.get("aapt2"):
        rc, mout, merr = run([tools["aapt2"], "dump", "xmltree", "--file", "AndroidManifest.xml", path])
        out["manifest_text"] = mout.decode("utf-8", "replace") if rc == 0 else None
        if rc != 0:
            out["problems"].append(f"{name}: aapt2 could not read AndroidManifest.xml")
    if "resources.arsc" in z.namelist() and tools.get("aapt2"):
        rc, rout, rerr = run([tools["aapt2"], "dump", "resources", path], limits["tool_timeout"])
        if rc == 0:
            out["resources"] = parse_resources(rout.decode("utf-8", "replace"), limits["max_findings_per_kind"])
        else:
            out["resources"] = None; out["problems"].append(f"{name}: aapt2 could not dump the resource table")
    xml_cfg, xml_inventory = {}, []
    sizes = {e["n"]: e["size"] for e in entries}
    table_xml = ((out.get("resources") or {}).get("files") or {}).get("xml", [])
    cands = [(x["path"], x["name"], x["config"]) for x in table_xml if x["path"] in sizes]                 # the resource table gives the TRUE path (paths may be shortened)
    cands += [(e["n"], None, None) for e in entries if e["cls"] == "resource_xml" and e["n"].startswith("res/xml") and e["n"] not in {c[0] for c in cands}]
    for pth, rname, rcfg in cands[:limits["max_res_xml"]]:
        if not tools.get("aapt2") or sizes.get(pth, 0) > limits["max_res_xml_bytes"]:
            xml_inventory.append({"path": pth, "name": rname, "config": rcfg, "decoded": False, "reason": "too large or aapt2 missing"}); continue
        rc, xout, _ = run([tools["aapt2"], "dump", "xmltree", "--file", pth, path])
        t = xout.decode("utf-8", "replace") if rc == 0 else ""
        root = (re.search(r"E: (\S+)", t) or [None, None])[1]
        xml_inventory.append({"path": pth, "name": rname, "config": rcfg, "decoded": rc == 0, "root_element": root})
        if "network-security-config" in t or "domain-config" in t:
            xml_cfg[pth] = {"text": t[:limits["max_res_xml_bytes"]], "name": rname, "config": rcfg}
    out["config_xml"] = xml_cfg
    out["xml_resources"] = xml_inventory
    out["xml_resources_not_decoded_over_limit"] = max(0, len(cands) - limits["max_res_xml"])
    # version files and build metadata (small text entries)
    vf = []
    for e in entries:
        meta = e["cls"] == "meta_inf" and (e["n"].endswith(".version") or e["n"].endswith("app-metadata.properties") or e["n"].endswith("kotlin-tooling-metadata.json"))
        root = e["cls"] == "other" and "/" not in e["n"] and (e["n"].endswith(".properties") or e["n"].endswith(".version") or e["n"] == "kotlin-tooling-metadata.json")     # library build metadata at the archive root (for example firebase-auth.properties)
        if (meta or root) and e["size"] <= 4096:
            vf.append({"entry": e["n"], "text": z.read(e["n"]).decode("utf-8", "replace").strip()[:200], "location": "meta_inf" if meta else "archive_root"})
    out["version_files"] = vf
    out["kotlin_modules"] = sorted(e["n"][len("META-INF/"):-len(".kotlin_module")] for e in entries if e["n"].startswith("META-INF/") and e["n"].endswith(".kotlin_module"))[:500]
    out["native_libs"] = [{"entry": e["n"], "abi": e["n"].split("/")[1], "file": e["n"].rsplit("/", 1)[1], "size": e["size"]} for e in entries if e["cls"] == "native_lib"]
    # DEX (parallel), native, assets
    dex_entries = [e["n"] for e in entries if e["cls"] == "dex"]
    dex_results = []
    if dex_entries:
        with concurrent.futures.ThreadPoolExecutor(max_workers=limits["dex_workers"]) as ex:
            futs = [ex.submit(scan_dex, path, d, tmpdir, tools, limits, cross_check) for d in dex_entries]
            for d, fu in zip(dex_entries, futs):
                try:
                    dex_results.append(fu.result())
                except Exception as e:
                    dex_results.append({"entry": d, "status": "failed", "reason": type(e).__name__, "findings": [], "strings_total": 0, "classes_total": 0, "package_groups": [], "truncated": {}})
    out["dex"] = dex_results
    out["native"] = [scan_native(z, e["n"], tools, limits) for e in entries if e["cls"] == "native_lib"]
    out["assets"] = [scan_asset(z, e["n"], tools, limits, "asset") for e in entries if e["cls"] == "asset"]
    raw = [x["path"] for x in ((out.get("resources") or {}).get("files") or {}).get("raw", []) if x["path"] in sizes] or [e["n"] for e in entries if e["n"].startswith("res/raw/")]
    out["assets"] += [scan_asset(z, pth, tools, limits, "raw_resource") for pth in raw[:200]]
    for a in out["assets"] + out["native"]:
        if (a.get("stats") or {}).get("truncated_kinds"):
            out["problems"].append(f"{name}: {a['entry']}: more distinct observations than the limit ({', '.join(a['stats']['truncated_kinds'])}); the rest were not recorded")
    for a in out["assets"]:
        st = a.get("inflated", {}).get("status")
        if st and st != "ok":
            out["problems"].append(f"{name}: {a['entry']}: gzip content not fully inspected ({st})")
    out["bundles"] = detect_bundles(z, entries)
    return out


def scan_dir(apk_dir, sdk=None, limits=None, cross_check=True):
    limits = dict(DEFAULT_LIMITS, **(limits or {}))
    res = {"schema": SCHEMA, "problems": [], "files": [], "tools": {}}
    files = sorted(glob.glob(os.path.join(apk_dir, "*.apk")))
    if not files:
        res["problems"].append("no .apk files in the directory"); return res
    tools = {n: find_tool(n, sdk) for n in ("aapt2", "apksigner", "baksmali", "dexdump", "strings")}
    vers = {}
    for n, args in (("aapt2", ["version"]), ("baksmali", ["--version"]), ("apksigner", ["--version"])):
        if tools.get(n):
            rc, o, e = run([tools[n]] + args, 60)
            vers[n] = first_line((o + e.encode()).decode("utf-8", "replace"), 60)
    res["tools"] = {n: bool(p) for n, p in tools.items()}; res["tool_versions"] = vers
    if not tools.get("aapt2"):
        res["problems"].append("aapt2 is required and was not found"); return res
    old = os.umask(0o077)
    tmpdir = tempfile.mkdtemp(prefix="me-static-")
    try:
        for f in files:
            r = scan_apk(f, tools, limits, tmpdir, cross_check, sdk)
            res["problems"] += r.pop("problems", [])
            res["files"].append(r)
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True); os.umask(old)
        res["temp_removed"] = not os.path.exists(tmpdir)
    pk = {f.get("package") for f in res["files"] if f.get("package")}
    if len(pk) > 1:
        res["problems"].append("files belong to different packages")
    bases = [f for f in res["files"] if f.get("package") and not f.get("split")]
    if len(bases) != 1:
        res["problems"].append(f"expected exactly one base APK, found {len(bases)}")
    sg = {tuple(f.get("signer", {}).get("sha256") or []) for f in res["files"] if f.get("signer", {}).get("state") == "verified"}
    if len(sg) > 1:
        res["problems"].append("files are signed by different certificates")
    return res


# ---- resolving a source reference again (no value is returned) ------------------------------------------------------------
def resolve_refs(apk_dir, refs, sdk=None, limits=None):
    """For each ref {apk, kind, entry, locator, digest}: does the locator still point at an observation whose digest equals the recorded one? -> [{resolved, reason}] (reasons never contain observed content)."""
    limits = dict(DEFAULT_LIMITS, **(limits or {}))
    tools = {n: find_tool(n, sdk) for n in ("aapt2", "baksmali", "strings")}
    out, cache = [], {}
    old = os.umask(0o077); tmpdir = tempfile.mkdtemp(prefix="me-static-r-")
    try:
        for r in refs:
            path = os.path.join(apk_dir, os.path.basename(r.get("apk") or ""))
            try:
                if not os.path.isfile(path):
                    out.append({"resolved": False, "reason": "the APK file is not in the directory"}); continue
                k = r["kind"]
                if k == "zip_entry":
                    i = zipfile.ZipFile(path).getinfo(r["entry"]); out.append({"resolved": f"{i.CRC:08x}:{i.file_size}" == r["digest"], "reason": "zip entry checksum and size compared"}); continue
                if k == "dex_string":
                    key = ("dex", path, r["entry"])
                    if key not in cache:
                        with zipfile.ZipFile(path) as z:
                            p = os.path.join(tmpdir, "r.dex"); open(p, "wb").write(z.read(r["entry"]))
                        rc, o, e = run([tools["baksmali"], "list", "strings", p], limits["tool_timeout"])
                        cache[key] = [unescape_baksmali(x) for x in o.decode("utf-8", "replace").split("\n")] if rc == 0 else None
                    strs = cache[key]
                    i = int(re.fullmatch(r"string_ids\[(\d+)\]", r["locator"]).group(1))
                    out.append({"resolved": bool(strs) and i < len(strs) and digest16(strs[i]) == r["digest"], "reason": "DEX string table index looked up again and its digest compared"}); continue
                if k == "resource":
                    key = ("res", path)
                    if key not in cache:
                        rc, o, e = run([tools["aapt2"], "dump", "resources", path], limits["tool_timeout"])
                        vals, cur = {}, None
                        for line in o.decode("utf-8", "replace").splitlines():
                            m = re.match(r"^\s+resource 0x[0-9a-f]+ ([a-z]+/\S+)", line)
                            if m:
                                cur = m.group(1); continue
                            m = re.match(r'^\s+\((.*?)\) "(.*)"$', line)
                            if m and cur:
                                cfg = m.group(1)
                                vals.setdefault(cur if cfg == "" else f"{cur}@{cfg}", unescape_baksmali('"' + m.group(2) + '"') if "\\" in m.group(2) else m.group(2))
                        for loc, raw in extra_resource_values(o.decode("utf-8", "replace")):
                            vals.setdefault(loc, raw)
                        cache[key] = vals
                    v = cache[key].get(r["locator"])
                    out.append({"resolved": v is not None and digest16(v) == r["digest"], "reason": "resource table entry looked up again and its digest compared"}); continue
                if k == "manifest":
                    key = ("man", path)
                    if key not in cache:
                        rc, o, e = run([tools["aapt2"], "dump", "xmltree", "--file", "AndroidManifest.xml", path])
                        cache[key] = {} if rc == 0 else None
                        for x in (manifest_index(o.decode("utf-8", "replace")) if rc == 0 else []):
                            cache[key].setdefault((x["line"], x["tag"]), []).append(x["name"])     # several elements can share a line (aapt2 reports line 0 for build-injected ones): all are candidates
                    m = re.fullmatch(r"line:(\d+):([A-Za-z\-]+)", r["locator"])
                    names = (cache[key] or {}).get((int(m.group(1)), m.group(2)), []) if m else []
                    out.append({"resolved": m is not None and (cache[key] is not None) and any(digest16(nm or "") == r["digest"] for nm in names), "reason": "manifest element looked up again by line and tag; its name digest compared"}); continue
                if k in ("native_string", "binary_string"):
                    key = ("bin", path, r["entry"], r["locator"].startswith("gz:"))
                    if key not in cache:
                        with zipfile.ZipFile(path) as z:
                            data = z.read(r["entry"])
                        if r["locator"].startswith("gz:"):
                            data, _ = inflate_bounded(data, limits); data = data or b""
                        rc, o, e = run([tools["strings"], "-a", "-n", "8", "-t", "x"], limits["tool_timeout"], data)
                        cache[key] = {m.group(1): m.group(2) for m in (re.match(r"^\s*([0-9a-f]+) (.*)$", l) for l in o.decode("utf-8", "replace").splitlines()) if m}
                    want = r["locator"].split(":0x")[1] if ":0x" in r["locator"] else None
                    hit = cache[key].get(want)
                    out.append({"resolved": hit is not None and digest16(hit) == r["digest"], "reason": "string offset looked up again and its digest compared"}); continue
                if k == "asset_text":
                    with zipfile.ZipFile(path) as z:
                        raw_bytes = z.read(r["entry"])
                    if r["locator"].startswith("gz:"):
                        raw_bytes, _ = inflate_bounded(raw_bytes, limits); raw_bytes = raw_bytes or b""
                    text = raw_bytes.decode("utf-8", "replace")
                    ln = int(r["locator"].rsplit(":", 1)[1]); lines = text.splitlines()
                    out.append({"resolved": ln <= len(lines) and digest16(lines[ln - 1].strip() if len(lines[ln - 1]) < 400 else lines[ln - 1]) == r["digest"], "reason": "asset line looked up again and its digest compared"}); continue
                out.append({"resolved": False, "reason": "unknown reference kind"})
            except Exception as e:
                out.append({"resolved": False, "reason": "lookup failed (" + type(e).__name__ + ")"})
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True); os.umask(old)
    return out


def main(argv):
    a = json.loads(base64.b64decode(argv[1]))
    if a.get("mode") == "resolve":
        body = json.dumps({"results": resolve_refs(a["dir"], a["refs"], a.get("sdk"), a.get("limits"))})
    else:
        body = json.dumps(scan_dir(a["dir"], a.get("sdk"), a.get("limits"), a.get("cross_check", True)), sort_keys=True)
    print("RESULT_SHA=" + hashlib.sha256(body.encode()).hexdigest())
    print(body)


if __name__ == "__main__":
    main(sys.argv)
