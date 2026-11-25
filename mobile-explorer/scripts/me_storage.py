"""Phase 10: storage intelligence for ONE authorized application. Standard library only.

What it records (STRUCTURE, not application values): which storage areas exist and are readable, the entries in them (type, size, mode, owner, modification time, class), SQLite schemas (tables, columns, indexes, row counts), SharedPreferences and
Preferences-DataStore structure (key names and value TYPES), keyed content digests for change detection, and exactly which parts could not be read and why. Two states are kept apart on purpose:
* capability (existing vocabulary: available_authorized, available_awaiting_authorization, unavailable, unverified): can this access method work on this device for this app?
* evidence completeness (complete, partial, none): how much of what exists was actually collected?

Safety rules: collection is read-only (no write, delete, move, permission, data or process change on the device); application values are never stored (preference and DataStore values and database rows are read only in memory on the execution host
to derive a type, a count or a keyed digest); digests are HMAC-SHA256 under a per-series key that stays on the execution host in an owner-only directory, so they allow before/after comparison but not confirming a guess; database copies are made on the
execution host in an owner-only temporary directory, checked for a consistent copy (the files are compared before and after the copy; an unstable copy is retried and then reported as such) and removed. Paths, file names, preference keys and schema names
CAN be sensitive: the snapshot is labelled, and nothing here claims metadata-only output is safe to share. Package names and paths of any application stay outside this code (they arrive as arguments).
Access methods: `run-as` (debuggable applications, no root) and root through the su form that the shared bounded probe verified (`su -c` or `su 0`); anything else is reported as unavailable, never guessed."""
import base64, hashlib, json, os, re, shlex, time
from me_config import PACKAGE_RE, SERIAL_RE

SCHEMA_SNAPSHOT = "me.storage-snapshot/1"
SCHEMA_DIFF = "me.storage-diff/1"
SCHEMA_PERSISTENCE = "me.storage-persistence/1"
CAPABILITY_STATES = ("available_authorized", "available_awaiting_authorization", "unavailable", "unverified")      # the existing vocabulary; nothing is added
COMPLETENESS = ("complete", "partial", "none")
SERIES_RE = re.compile(r"^[a-z0-9_-]{1,40}$")
LABEL_RE = re.compile(r"^[A-Za-z0-9._-]{1,60}$")
AREAS = ("internal", "device_protected", "external_app", "external_media", "external_obb")
VOLATILE_CLASSES = ("cache", "code_cache", "webview_cache")
SQLITE_MAGIC_HEX = "53514c69746520666f726d6174203300"
SENSITIVE_HINT = re.compile(r"(?i)(token|secret|passw|pwd|credential|cookie|session|auth|oauth|bearer|api[_-]?key|private|keystore|cert|account|login|e[_-]?mail|phone|ssn|card|iban|pin\b|otp|jwt)")
PRIVACY = ("Structural evidence: no application values (no preference or DataStore values, no database rows are retained). Database schemas are read from protected temporary COPIES of the database files on the execution host "
           "(owner-only directory, removed afterwards; mode and removal are recorded per database); during that step rows and values exist in those copies and in memory only to derive counts, types and keyed digests. "
           "Paths, file names, preference keys, table and column names can themselves be sensitive; review before sharing outside the owner's team. Digests are keyed (HMAC under a series key kept on the execution host).")
LIMITATIONS = (
    "Only what the chosen access method can read is listed; an unreadable area is reported as such, never as empty.",
    "Shared storage means this application's own directories under Android/data, Android/media and Android/obb; files other applications or MediaStore own are not enumerated per application.",
    "Row counts and sizes are observations at one moment; an application that writes while it is read can make a snapshot differ from the next one (consistency is recorded per database).",
    "A key, table or column name that is not identifier-like (spaces, very long, unusual characters) is replaced by a stable keyed id ({name:...}): such names can carry data.",
    "Encrypted stores (SQLCipher, EncryptedSharedPreferences, other encrypted files) are recognised only by their shape; their content is never decrypted.",
    "Preferences DataStore is parsed for key names and value types only; other protobuf files are classified, not parsed.",
    "A diff between two snapshots is not a proof of which action changed what; link it to the workflow or state that was exercised.")

# ---- the execution-host helper (runs ON the execution host; talks to the device through adb; read-only on the device) -----------------------------------
HOST_HELPER = r'''
import base64, hashlib, hmac, io, json, os, re, secrets, shlex, shutil, sqlite3, subprocess, sys, tarfile, tempfile, time, xml.etree.ElementTree as ET
A = json.loads(base64.b64decode(os.environ["ME_STORAGE_ARGS"]))
PKG, SER, ADB = A["package"], A["serial"], A["adb"]
assert re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*(\.[A-Za-z][A-Za-z0-9_]*)+", PKG) and re.fullmatch(r"[A-Za-z0-9._:-]{1,64}", SER) and re.fullmatch(r"[a-z0-9_-]{1,40}", A["series"])
os.umask(0o077)
HOME = os.path.expanduser("~")
KD = os.path.join(HOME, ".me-protected", "storage-series")
os.makedirs(KD, mode=0o700, exist_ok=True); os.chmod(os.path.dirname(KD), 0o700); os.chmod(KD, 0o700)
KP = os.path.join(KD, A["series"] + ".key"); created = not os.path.exists(KP)
if created:
    fd = os.open(KP, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600); os.write(fd, secrets.token_bytes(32)); os.close(fd)
KEY = open(KP, "rb").read()
mac = lambda s: hmac.new(KEY, s if isinstance(s, bytes) else s.encode(), hashlib.sha256).hexdigest()[:24]
LIM = A["limits"]; gaps = []; out = {"areas": [], "entries": [], "databases": [], "preferences": [], "datastores": [], "gaps": gaps}
DIRS = {"internal": f"/data/data/{PKG}", "device_protected": f"/data/user_de/0/{PKG}", "external_app": f"/sdcard/Android/data/{PKG}", "external_media": f"/sdcard/Android/media/{PKG}", "external_obb": f"/sdcard/Android/obb/{PKG}"}

def invoker(kind):
    return {"run-as": f"run-as {PKG} sh", "su -c": "su -c sh", "su 0": "su 0 sh", "shell": "sh"}[kind]
def wrap(kind, cmd):
    return {"run-as": f"run-as {PKG} {cmd}", "su -c": "su -c " + shlex.quote(cmd), "su 0": f"su 0 {cmd}", "shell": cmd}[kind]
def script(kind, text, timeout=120):
    try:
        r = subprocess.run([ADB, "-s", SER, "shell", invoker(kind)], input=text.encode(), capture_output=True, timeout=timeout)
        return r.returncode, r.stdout.decode("utf-8", "replace").replace("\r", ""), r.stderr.decode("utf-8", "replace")[:200]
    except subprocess.TimeoutExpired:
        return 124, "", "timeout"
def binary(kind, cmd, timeout=180, maxb=None):
    try:
        mode = "shell" if kind == "su -c" else "exec-out"        # measured on an Android 14 emulator with Magisk: `exec-out su -c ...` goes through a pty and adds carriage returns (a 2,777,088-byte file came back as 2,789,208 bytes); `adb shell su -c ...`, `run-as` and `su 0` are byte-exact
        r = subprocess.run([ADB, "-s", SER, mode, wrap(kind, cmd)], capture_output=True, timeout=timeout)
        return r.returncode, r.stdout
    except subprocess.TimeoutExpired:
        return 124, b""
q = shlex.quote
# a key or schema name that is not identifier-like can carry data (observed: a preferences file whose KEY is a long string with device details): it is replaced by a stable keyed id, never stored
kn = lambda n: n if (isinstance(n, str) and re.fullmatch(r"[A-Za-z0-9_.:@+=\[\]/-]{1,80}", n)) else "{name:" + mac("name:" + str(n))[:12] + "}"
qi = lambda n: '"' + n.replace('"', '""') + '"'

def classify_db_paths(rel):
    return [rel] + [rel + s for s in ("-wal", "-journal")]

try:
    for area in A["areas"]:
        kind, d = A["areas"][area], DIRS[area]
        st = {"area": area, "access": kind, "state": "ok", "entries": 0, "reason": None}
        if kind is None:
            st.update(state="not_collected", reason="no usable access method for this area"); out["areas"].append(st); gaps.append({"area": area, "gap": "no_access"}); continue
        rc, txt, err = script(kind, f"if cd {q(d)} 2>/dev/null; then echo X\\|ok; find . -exec stat -c 'E|%F|%s|%a|%u|%g|%Y|%n' {{}} + </dev/null 2>/dev/null; elif [ -e {q(d)} ]; then echo X\\|denied; else echo X\\|absent; fi; echo X\\|end")
        lines = txt.split("\n")
        flag = next((l.split("|")[1] for l in lines if l.startswith("X|") and l[2:] != "end"), None)
        if rc == 124 or "X|end" not in lines:
            st.update(state="error", reason="listing did not finish" + (" (timeout)" if rc == 124 else "")); out["areas"].append(st); gaps.append({"area": area, "gap": "listing_incomplete"}); continue
        if flag in ("absent", "denied"):
            st.update(state=flag, reason={"absent": "the directory does not exist", "denied": "the directory exists but this access method cannot enter it"}[flag]); out["areas"].append(st)
            if flag == "denied": gaps.append({"area": area, "gap": "permission_denied"})
            continue
        ents, bad = [], 0
        for l in lines:
            if l.startswith("E|"):
                p = l.split("|", 7)
                if len(p) == 8 and p[7].startswith("./") or (len(p) == 8 and p[7] == "."):
                    ents.append({"area": area, "type": p[1], "size": int(p[2]) if p[2].isdigit() else None, "mode": p[3], "uid": p[4], "gid": p[5], "mtime": int(p[6]) if p[6].isdigit() else None, "path": p[7][2:] or "."})
                else: bad += 1
            elif l.strip() and not l.startswith("X|"): bad += 1
        if bad: gaps.append({"area": area, "gap": "unparsed_lines", "count": bad})
        if len(ents) > LIM["max_entries"]:
            gaps.append({"area": area, "gap": "entry_limit", "limit": LIM["max_entries"], "seen": len(ents)}); ents = ents[:LIM["max_entries"]]
        st["entries"] = len(ents); out["areas"].append(st)
        byp = {e["path"]: e for e in ents}
        # keyed content digests (the plain digest is computed on the device, never stored)
        rc, txt, err = script(kind, f"cd {q(d)} 2>/dev/null && find . -type f -size -{LIM['max_hash_kb']}k -exec sha256sum {{}} + </dev/null 2>/dev/null")
        for l in txt.split("\n"):
            m = re.match(r"^([0-9a-f]{64})  \./(.+)$", l)
            if m and m.group(2) in byp: byp[m.group(2)]["mac"] = mac(m.group(1))
        # file magic: the first 16 bytes decide whether a file is a SQLite database
        rc, txt, err = script(kind, f"cd {q(d)} 2>/dev/null && find . -type f -size +99c -size -{LIM['max_db_kb']}k | while IFS= read -r f; do printf 'M|%s|%s\\n' \"$(head -c 16 \"$f\" | od -An -tx1 | tr -d ' \\n')\" \"$f\"; done")
        for l in txt.split("\n"):
            p = l.split("|", 2)
            if len(p) == 3 and p[0] == "M" and p[2].startswith("./") and p[2][2:] in byp: byp[p[2][2:]]["magic"] = p[1][:32]
        out["entries"].extend(ents)
        # SQLite databases: consistent copy on the host, schema only
        for e in ents:
            if e["type"] != "regular file" or e.get("magic") != "53514c69746520666f726d6174203300" or not A["db_schema"]: continue
            rec = {"area": area, "path": e["path"], "state": "ok", "reason": None}
            members = [m for m in classify_db_paths(e["path"]) if m in byp]
            tmp = tempfile.mkdtemp(prefix="me-storage-", dir=os.path.join(HOME, ".me-protected")); os.chmod(tmp, 0o700)
            rec["temp_copy"] = {"dir_mode": oct(os.stat(tmp).st_mode & 0o777)}
            try:
                stable, attempts, cdata = False, 0, None
                while attempts < 3 and not stable:
                    attempts += 1
                    stat_cmd = "cd %s && stat -c '%%n|%%s|%%Y' %s 2>/dev/null" % (q(d), " ".join(q(m) for m in members))
                    _, b1, _ = script(kind, stat_cmd)
                    rcb, data = binary(kind, f"tar -cf - -C {q(d)} " + " ".join(q(m) for m in members))
                    _, b2, _ = script(kind, stat_cmd)
                    stable = (b1 == b2 and rcb == 0 and len(data) > 0); cdata = data
                    if not stable and attempts < 3: time.sleep(0.7)
                rec["consistency"] = {"attempts": attempts, "stable": stable, "files": [os.path.basename(m).rsplit("-", 1)[-1] if m != e["path"] else "main" for m in members]}
                if not cdata:
                    rec.update(state="copy_failed", reason="the database could not be copied"); gaps.append({"area": area, "gap": "db_copy_failed", "path": e["path"]}); out["databases"].append(rec); continue
                with tarfile.open(fileobj=io.BytesIO(cdata)) as tf:
                    for ti in tf.getmembers():
                        if ti.isreg() and ti.name in members:
                            dst = os.path.join(tmp, "db" + (ti.name[len(e["path"]):]))
                            with open(dst, "wb") as fh: fh.write(tf.extractfile(ti).read())
                if not stable: gaps.append({"area": area, "gap": "db_unstable_copy", "path": e["path"]}); rec["reason"] = "the database changed while it was copied; the schema is provisional"
                con = sqlite3.connect(os.path.join(tmp, "db")); con.execute("PRAGMA query_only=ON")
                tables = []
                for typ, name in con.execute("select type,name from sqlite_master where type in ('table','view') and name not like 'sqlite_%' order by name").fetchall():
                    cols = [{"name": kn(c[1]), "type": c[2], "notnull": bool(c[3]), "pk": bool(c[5]), "has_default": c[4] is not None} for c in con.execute(f"PRAGMA table_info({qi(name)})")]
                    idx = [{"name": kn(i[1]), "unique": bool(i[2])} for i in con.execute(f"PRAGMA index_list({qi(name)})")] if typ == "table" else []
                    cnt = con.execute(f"select count(*) from {qi(name)}").fetchone()[0] if typ == "table" else None
                    tables.append({"name": kn(name), "kind": typ, "columns": cols, "indexes": idx, "row_count": cnt})
                rec["schema"] = {"integrity_check": str(con.execute("PRAGMA integrity_check").fetchone()[0])[:40], "user_version": con.execute("PRAGMA user_version").fetchone()[0], "page_size": con.execute("PRAGMA page_size").fetchone()[0], "journal_mode_on_copy": con.execute("PRAGMA journal_mode").fetchone()[0], "tables": tables}
                con.close()
            except Exception as ex:
                rec.update(state="unreadable", reason=type(ex).__name__ + ": " + str(ex)[:80]); gaps.append({"area": area, "gap": "db_unreadable", "path": e["path"]})
            finally:
                try: rec["temp_copy"]["file_modes"] = sorted({oct(os.stat(os.path.join(tmp, f)).st_mode & 0o777) for f in os.listdir(tmp)})
                except OSError: pass
                shutil.rmtree(tmp, ignore_errors=True)
                rec["temp_copy_removed"] = not os.path.exists(tmp); rec["temp_copy"]["removed"] = rec["temp_copy_removed"]
                if not rec["temp_copy_removed"]: gaps.append({"area": area, "gap": "temp_copy_not_removed", "path": e["path"]})
            out["databases"].append(rec)
        # preferences (key names and types) and DataStore (key names and types)
        def fetch(path):
            rc, data = binary(kind, f"cat {q(d + '/' + path)}", timeout=60)
            return data if rc == 0 else None
        for e in ents:
            if e["type"] != "regular file" or (e.get("size") or 0) > LIM["max_parse_bytes"]: continue
            p = e["path"]
            if re.fullmatch(r"shared_prefs/[^/]+\.xml", p):
                rec = {"area": area, "path": p, "format": "shared_preferences_xml", "state": "ok", "keys": []}
                data = fetch(p)
                if data is None: rec["state"] = "unreadable"; gaps.append({"area": area, "gap": "prefs_unreadable", "path": p})
                elif b"<!DOCTYPE" in data or b"<!ENTITY" in data: rec["state"] = "refused"; rec["reason"] = "document type declarations are not parsed"
                else:
                    try:
                        for el in ET.fromstring(data):
                            nm = el.get("name")
                            if el.tag == "set": rec["keys"].append({"name": kn(nm), "type": "string_set", "size": len(list(el)), "mac": mac("set:" + "\x00".join(sorted((c.text or "") for c in el)))})
                            elif el.tag in ("string",): rec["keys"].append({"name": kn(nm), "type": "string", "mac": mac("string:" + (el.text or ""))})
                            elif el.tag in ("int", "long", "float", "boolean"): rec["keys"].append({"name": kn(nm), "type": el.tag, "mac": mac(el.tag + ":" + str(el.get("value")))})
                    except ET.ParseError: rec["state"] = "unparsed"; rec["reason"] = "not well-formed XML"
                out["preferences"].append(rec)
            elif re.fullmatch(r"(.+/)?datastore/[^/]+\.preferences_pb", p):
                rec = {"area": area, "path": p, "format": "preferences_datastore_protobuf", "state": "ok", "keys": []}
                data = fetch(p)
                def varint(b, i):
                    r = s = 0
                    while True:
                        c = b[i]; i += 1; r |= (c & 0x7F) << s; s += 7
                        if not c & 0x80: return r, i
                def fields(b):
                    i = 0
                    while i < len(b):
                        t, i = varint(b, i); fn, wt = t >> 3, t & 7
                        if wt == 0: v, i = varint(b, i)
                        elif wt == 2: ln, i = varint(b, i); v = b[i:i + ln]; i += ln
                        elif wt == 1: v = b[i:i + 8]; i += 8
                        elif wt == 5: v = b[i:i + 4]; i += 4
                        else: raise ValueError("wire type")
                        yield fn, wt, v
                if data is None: rec["state"] = "unreadable"; gaps.append({"area": area, "gap": "datastore_unreadable", "path": p})
                else:
                    try:
                        names = {1: "boolean", 2: "float", 3: "int", 4: "long", 5: "string", 6: "string_set", 7: "double", 8: "bytes"}
                        for fn, wt, v in fields(data):
                            if fn == 1 and wt == 2:
                                key = None; typ = "unknown"; raw = b""
                                for f2, w2, v2 in fields(v):
                                    if f2 == 1: key = v2.decode("utf-8", "replace")
                                    elif f2 == 2:
                                        for f3, w3, v3 in fields(v2): typ = names.get(f3, "unknown"); raw = v3 if isinstance(v3, bytes) else str(v3).encode()
                                rec["keys"].append({"name": kn(key), "type": typ, "mac": mac(typ + ":" + raw.hex())})
                    except Exception: rec["state"] = "unparsed"; rec["reason"] = "not a Preferences DataStore message"
                out["datastores"].append(rec)
finally:
    out["series"] = {"name": A["series"], "key_created": created}
body = json.dumps(out, sort_keys=True)
print("RESULT_SHA=" + hashlib.sha256(body.encode()).hexdigest())
print(body)
'''

DEFAULT_LIMITS = {"max_entries": 5000, "max_hash_kb": 20000, "max_db_kb": 200000, "max_parse_bytes": 2000000}
CLASS_RULES = (("sqlite_sidecar", re.compile(r"(^|/)databases/.+-(wal|shm|journal)$|\.(db|sqlite|sqlite3)-(wal|shm|journal)$")),
               ("shared_preferences", re.compile(r"(^|/)shared_prefs/[^/]+\.xml$")), ("datastore", re.compile(r"(^|/)datastore/")),
               ("code_cache", re.compile(r"^code_cache(/|$)")), ("webview_cache", re.compile(r"(^|/)(app_webview|WebView)/.*[Cc]ache")), ("cache", re.compile(r"(^|/)cache(/|$)")),
               ("no_backup", re.compile(r"^no_backup(/|$)")), ("webview", re.compile(r"^app_webview(/|$)")), ("databases_dir", re.compile(r"^databases(/|$)")), ("files", re.compile(r"^files(/|$)")))


def classify(entry):
    """Generic structural class from type, path and file magic. No application specifics."""
    p = entry.get("path") or ""
    if entry.get("type") == "directory":
        return "directory"
    if entry.get("type") == "symbolic link":
        return "symlink"
    if entry.get("magic") == SQLITE_MAGIC_HEX:
        return "sqlite_db"
    for name, rx in CLASS_RULES:
        if rx.search(p):
            return {"databases_dir": "database_dir_file"}.get(name, name)
    return "file" if entry.get("type") in ("regular file", "regular empty file") else "other"


def sensitivity_hint(name):
    return bool(name and SENSITIVE_HINT.search(name))


# ---- building a snapshot from the helper's output -------------------------------------------------------------------------------------------------------
def parse_helper_output(text):
    """Verify the transferred JSON against the digest the helper printed; a mismatch or truncation is reported, never repaired."""
    lines = [l for l in text.splitlines() if l.strip()]
    sha = next((l.split("=", 1)[1] for l in lines if l.startswith("RESULT_SHA=")), None)
    body = next((l for l in reversed(lines) if l.startswith("{")), None)
    if not sha or not body:
        return None, "helper output incomplete (no result line)"
    if hashlib.sha256(body.encode()).hexdigest() != sha:
        return None, "helper output corrupted in transfer (digest mismatch)"
    return json.loads(body), None


def evidence_completeness(raw, problems=()):
    gaps = list(raw.get("gaps") or []) + [{"gap": p} for p in problems]
    areas = raw.get("areas") or []
    collected = [a for a in areas if a.get("state") in ("ok", "absent")]
    if not collected:
        state = "none"
    else:
        state = "partial" if gaps or any(a.get("state") not in ("ok", "absent") for a in areas) else "complete"
    return {"state": state, "gaps": gaps, "areas_collected": [a["area"] for a in collected], "areas_not_collected": [a["area"] for a in areas if a not in collected]}


def storage_capabilities(root_state, run_as_state, ext_ok=True, authorized_read_only=True):
    """Capability of each access method, in the existing four states. Read-only inspection needs no per-operation token; the owner's standing authorization for read-only inspection is what makes it `available_authorized`."""
    def one(name, ok, reason_ok, reason_no, unverified=False):
        s = ("available_authorized" if authorized_read_only else "available_awaiting_authorization") if ok else ("unverified" if unverified else "unavailable")
        return {"capability": name, "state": s, "reason": reason_ok if ok else reason_no}
    return [one("storage_inspection_run_as", run_as_state[0] == "ok", "the application is debuggable and run-as works", f"run-as: {run_as_state[1]}", run_as_state[0] in ("timeout", "unknown")),
            one("storage_inspection_root", root_state[0] == "ok", f"root verified ({root_state[1]})", f"root {root_state[0]}: {root_state[1]}", root_state[0] in ("timeout", "unknown")),
            one("storage_inspection_shared_app_dirs", ext_ok, "the application's own shared-storage directories are listed with the shell identity", "shell access to shared storage was not available")]


def build_snapshot(raw, meta, problems=()):
    entries = []
    for e in raw.get("entries") or []:
        e = dict(e); e["class"] = classify(e)
        if sensitivity_hint(e["path"].rsplit("/", 1)[-1]):
            e["name_hint"] = "sensitive_name_pattern"
        entries.append(e)
    dbs = raw.get("databases") or []
    for d in dbs:
        for t in (d.get("schema") or {}).get("tables", []):
            hints = sorted({c["name"] for c in t["columns"] if sensitivity_hint(c["name"])})
            if hints or sensitivity_hint(t["name"]):
                t["sensitive_name_hints"] = hints or [t["name"]]
        if d.get("schema"):
            d["schema_digest"] = hashlib.sha256(json.dumps([(t["name"], t["kind"], [(c["name"], c["type"], c["pk"], c["notnull"]) for c in t["columns"]], sorted(i["name"] for i in t["indexes"])) for t in d["schema"]["tables"]]).encode()).hexdigest()
    prefs = (raw.get("preferences") or []) + (raw.get("datastores") or [])
    for p in prefs:
        enc = any("androidx_security_crypto" in (k.get("name") or "") for k in p.get("keys", []))
        if enc:
            p["encrypted_store_suspected"] = True
        for k in p.get("keys", []):
            if sensitivity_hint(k.get("name")):
                k["name_hint"] = "sensitive_name_pattern"
    comp = evidence_completeness(raw, problems)
    inspected = [a["area"] for a in raw.get("areas") or [] if a.get("state") in ("ok", "absent")]
    coverage = {"storage_areas_inspected": inspected, "areas_a_lifecycle_backup_includes": ["internal"], "areas_a_lifecycle_backup_does_not_include": [a for a in AREAS if a != "internal"] + ["(Keystore keys, runtime grants, system-side state)"],
                "note": "This snapshot inspects storage; it proves neither that a backup exists, nor that files were restored, nor that the application recovered. `restore` reports file restoration; application-state recovery is unverified unless a functional check is made."}
    snap = {"schema": SCHEMA_SNAPSHOT, "label": meta["label"], "series": (raw.get("series") or {}).get("name"), "package": meta["package"], "serial": meta["serial"], "created": meta["created"],
            "references": meta.get("references") or [], "access": meta["access"], "capabilities": meta["capabilities"], "areas": raw.get("areas") or [], "entries": entries,
            "databases": dbs, "preferences": prefs, "evidence_completeness": comp, "backup_coverage": coverage, "app_state": meta.get("app_state"), "privacy": PRIVACY, "limitations": list(LIMITATIONS),
            "counts": {"entries": len(entries), "databases": len(dbs), "preference_files": len(prefs), "preference_keys": sum(len(p.get("keys", [])) for p in prefs),
                       "by_class": _count(entries, "class"), "by_area": _count(entries, "area")}}
    return snap


def _count(rows, key):
    out = {}
    for r in rows:
        out[r.get(key)] = out.get(r.get(key), 0) + 1
    return dict(sorted(out.items(), key=lambda kv: str(kv[0])))


def op_snapshot(ops, args):
    """Read-only storage snapshot through a lifecycle Ops. Returns {summary, artifact}. Never changes the device, the application or its data."""
    label = args.get("label") or "snapshot"
    series = args.get("series") or "default"
    if not LABEL_RE.match(label) or not SERIES_RE.match(series):
        from me_lifecycle import LifecycleError
        raise LifecycleError("usage_error", "--label and --series must match [A-Za-z0-9._-] (series: lowercase letters, digits, _ and -)", 64)
    if not PACKAGE_RE.match(ops.package) or not SERIAL_RE.match(ops.serial):
        from me_lifecycle import LifecycleError
        raise LifecycleError("usage_error", "invalid package or serial", 64)
    want = args.get("access") or "auto"
    rs = getattr(ops, "_rs", None) or ops.root()
    root_ok = rs.get("state") == "ok"
    root_state = (rs.get("state"), rs.get("detail"))
    r = ops._exec("storage_run_as_probe", ops._fill("D(){ @ADB@ -s @SER@ shell \"$1\" </dev/null 2>&1 | tr -d '\\r'; }\nD \"timeout 15 run-as @PKG@ id; echo rc=$?\"\n"), 40)
    out = r.get("stdout") or ""
    if re.search(r"\buid=\d+", out):
        run_as = ("ok", "run-as works")
    elif re.search(r"not debuggable|is not an app|unknown package|Package '.*' (is unknown|not found)", out):
        run_as = ("unavailable", "the application is not debuggable (or run-as does not know it)")
    elif "rc=124" in out:
        run_as = ("timeout", "run-as gave no answer within 15 s")
    else:
        run_as = ("unavailable" if "run-as" in out else "unknown", (out.strip().splitlines() or ["no output"])[0][:80])
    kind = None
    if want in ("auto", "run-as") and run_as[0] == "ok":
        kind = "run-as"
    elif want in ("auto", "root") and root_ok:
        kind = rs["form"]
    app_dirs = {"internal": kind, "device_protected": kind, "external_app": "shell", "external_media": "shell", "external_obb": "shell"}
    problems = []
    if kind is None:
        problems.append(f"no access method for the application's private storage (requested {want}; run-as {run_as[0]}, root {root_state[0]})")
    hargs = {"package": ops.package, "serial": ops.serial, "adb": ops.adb, "series": series, "areas": app_dirs, "limits": dict(DEFAULT_LIMITS, **(args.get("limits") or {})), "db_schema": args.get("db_schema", True)}
    b64 = base64.b64encode(json.dumps(hargs).encode()).decode()
    script = f"export ME_STORAGE_ARGS={shlex.quote(b64)}\npython3 - <<'ME_STORAGE_PY'\n{HOST_HELPER}\nME_STORAGE_PY\n"
    res = ops._exec("storage_collect", script, 900)
    raw, err = parse_helper_output(res.get("stdout") or "")
    if raw is None:
        raw = {"areas": [], "entries": [], "databases": [], "preferences": [], "datastores": [], "gaps": [], "series": {"name": series}}
        problems.append(err + (": " + (res.get("stderr") or "")[-120:] if res.get("stderr") else ""))
    meta = {"label": label, "package": ops.package, "serial": ops.serial, "created": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "references": args.get("references") or [],
            "access": {"requested": want, "internal_and_device_protected": kind or "none", "shared_dirs": "shell", "run_as": {"state": run_as[0], "detail": run_as[1]}, "root": {"state": root_state[0], "detail": root_state[1]}},
            "capabilities": storage_capabilities(root_state, run_as, all(a.get("state") in ("ok", "absent") for a in raw.get("areas", []) if a["area"].startswith("external"))), "app_state": {"running_when_read": bool(((args.get("pre") or {}).get("pids"))), "note": "an application that is running can write while it is read; consistency is recorded per database"}}
    snap = build_snapshot(raw, meta, problems)
    snap["series_key_created"] = (raw.get("series") or {}).get("key_created")
    problems_found = validate_snapshot(snap)
    if problems_found:
        snap["validation_problems"] = problems_found
    return {"summary": {"label": label, "series": series, "access_used": kind or "none", "evidence_completeness": snap["evidence_completeness"]["state"], "gaps": len(snap["evidence_completeness"]["gaps"]), **snap["counts"],
                        "capabilities": snap["capabilities"], "privacy": PRIVACY}, "artifact": {"path": f"storage/snapshot-{label}.json", "data": snap}}


# ---- validation (structure and the no-values rule) -------------------------------------------------------------------------------------------------
ENTRY_KEYS = {"area", "type", "size", "mode", "uid", "gid", "mtime", "path", "mac", "magic", "class", "name_hint"}
PREF_KEY_KEYS = {"name", "type", "mac", "size", "name_hint"}


def validate_snapshot(s):
    """Structure, vocabularies, and the rule that no application value is present (unknown keys in entries or preference keys are refused). -> list of problems."""
    p = []
    if not isinstance(s, dict) or s.get("schema") != SCHEMA_SNAPSHOT:
        return ["not a storage snapshot"]
    for c in s.get("capabilities") or []:
        if c.get("state") not in CAPABILITY_STATES:
            p.append(f"capability state {c.get('state')!r} is not in the existing vocabulary")
    if (s.get("evidence_completeness") or {}).get("state") not in COMPLETENESS:
        p.append("evidence completeness state is not one of complete, partial, none")
    for e in s.get("entries") or []:
        extra = set(e) - ENTRY_KEYS
        if extra:
            p.append(f"entry has unexpected fields {sorted(extra)} (values are never stored)")
            break
    for f in s.get("preferences") or []:
        for k in f.get("keys") or []:
            extra = set(k) - PREF_KEY_KEYS
            if extra:
                p.append(f"preference key has unexpected fields {sorted(extra)} (values are never stored)")
                break
    if not s.get("privacy"):
        p.append("the privacy label is missing")
    return p


# ---- change categories and attribution -------------------------------------------------------------------------------------------------------------
CATEGORIES = ("volatile_cache", "background_telemetry", "database_sidecar", "directory_metadata", "timestamp_only", "app_state_candidate")


def load_policy(path):
    """An external, generic change-class policy: {"background_patterns": [regex, ...]} naming storage of background or telemetry components. The reusable code holds none; an absent policy classifies only by structure."""
    pol = json.load(open(path, encoding="utf-8"))
    pats = pol.get("background_patterns") or []
    if not isinstance(pats, list) or len(pats) > 200 or not all(isinstance(x, str) and len(x) <= 200 for x in pats):
        raise ValueError("background_patterns must be a list of at most 200 short regular expressions")
    for x in pats:
        re.compile(x)
    return {"background_patterns": pats, "source": os.path.basename(path)}


def categorize(path, klass=None, fields=None, policy=None):
    """volatile_cache > directory_metadata (changed directories) > background_telemetry > database_sidecar > timestamp_only > app_state_candidate. A candidate is only a candidate: nothing here says an action caused it."""
    klass = klass or classify({"path": path, "type": "regular file", "magic": None})
    if klass == "directory" and fields is not None:
        return "directory_metadata"                      # a directory's own size and mtime change whenever a child is added, removed or touched
    if klass in VOLATILE_CLASSES:
        return "volatile_cache"
    if any(re.search(x, path, re.I) for x in (policy or {}).get("background_patterns", [])):
        return "background_telemetry"
    if klass == "sqlite_sidecar":
        return "database_sidecar"
    if fields is not None and set(fields) <= {"mtime"}:
        return "timestamp_only"
    return "app_state_candidate"


def diff_units(d, policy=None):
    """The independent changed units of a diff: {unit: category}. mtime-only changes are their own unit kind (they do not show a content change)."""
    u = {}
    for k in ("added", "removed"):
        for f in d["files"][k]:
            u[("file", f["area"], f["path"], k)] = categorize(f["path"], f["class"], None, policy)
    for f in d["files"]["changed"]:
        content = [x for x in f["fields"] if x != "mtime"]
        if content:
            u[("file", f["area"], f["path"], "content_or_metadata")] = categorize(f["path"], f["class"], content, policy)
        if "mtime" in f["fields"]:
            u[("file", f["area"], f["path"], "mtime")] = "timestamp_only" if categorize(f["path"], f["class"], ["mtime"], policy) == "timestamp_only" else categorize(f["path"], f["class"], ["mtime"], policy)
    for x in d["databases"]:
        c = categorize(x["path"], "sqlite_db", None, policy)
        if x.get("change") in ("added", "removed", "not_comparable"):
            u[("db", x["path"], x["change"])] = c; continue
        for t in x.get("tables_added", []) + x.get("tables_removed", []):
            u[("db", x["path"], "table:" + t)] = c
        for t in x.get("columns_changed", []):
            u[("db", x["path"], "columns:" + t["table"])] = c
        for t in x.get("row_count_changes", []):
            u[("db", x["path"], "rows:" + t["table"])] = c
        for t in x.get("indexes_changed", []):
            u[("db", x["path"], "indexes:" + t)] = c
    for x in d["preferences"]:
        c = categorize(x["path"], "shared_preferences", None, policy)
        if x.get("change") in ("added", "removed"):
            u[("pref", x["path"], x["change"])] = c; continue
        for k in x.get("keys_added", []) + x.get("keys_removed", []) + x.get("type_changed", []) + x.get("value_changed", []):
            u[("pref", x["path"], k)] = c
    return u


def attribute_changes(control, action, reverse, net, policy=None):
    """Which storage changes of an action window may belong to the action, using (a) a control window with no action, (b) the reverse action and (c) the net change over both. Timing alone never attributes: the strongest label is `moderate`
    ('consistent with the action, not proven'); background classes and anything that also changed in the control window get `none`. Inputs are diffs (me.storage-diff/1)."""
    cu, au, ru, nu = (diff_units(x, policy) for x in (control, action, reverse, net))
    rows = []
    for unit, cat in sorted(au.items(), key=lambda kv: str(kv[0])):
        if cat in ("volatile_cache", "background_telemetry", "database_sidecar", "timestamp_only", "directory_metadata"):
            conf, why = "none", f"{cat}: a class that changes with background activity or on any run"
        elif unit in cu:
            conf, why = "none", "the same unit also changed in the control window with no action (background drift)"
        else:
            reversed_, returned = unit in ru, unit not in nu
            if reversed_ and returned:
                conf, why = "moderate", "not changed in the idle control window; changed by the action window; changed again by the reverse window; back at its pre-action value over both. Consistent with the action, not proven"
            elif reversed_ or returned:
                conf, why = "low", "not changed in the control window; " + ("changed again by the reverse window" if reversed_ else "back at its pre-action value over both windows") + " but not both; timing and a partial reversal only"
            else:
                conf, why = "low", "changed in the action window only; timing alone"
        rows.append({"unit": {"kind": unit[0], "area_or_path": unit[1] if unit[0] != "file" else unit[2], "target": unit[-1] if unit[0] != "file" else unit[3]}, "category": cat, "confidence": conf, "basis": why})
    by_conf = {}
    for r in rows:
        by_conf[r["confidence"]] = by_conf.get(r["confidence"], 0) + 1
    return {"schema": "me.storage-attribution/1", "windows": {"control": control["before"]["label"] + "->" + control["after"]["label"], "action": action["before"]["label"] + "->" + action["after"]["label"],
                                                              "reverse": reverse["before"]["label"] + "->" + reverse["after"]["label"], "net": net["before"]["label"] + "->" + net["after"]["label"]},
            "units": rows, "counts": {"action_window_units": len(rows), "by_confidence": by_conf, "control_window_units": len(cu), "reverse_window_units": len(ru), "net_units": len(nu)},
            "control_window_units_sample": [{"kind": k[0], "target": k[-1]} for k in sorted(cu, key=str)][:20],
            "interpretation": "No unit is attributed to the action by timing alone. `moderate` means: absent from an idle control window, changed by the action window, changed again by the reverse window and back at its pre-action value. Even `moderate` is consistent with the action, not proven. `low` is timing with at most a partial reversal; `none` is background or volatile. One control window is a sample of background drift, not a bound on it.",
            "privacy": PRIVACY}


def render_attribution(a):
    L = ["# Storage change attribution", "", f"**Privacy:** {a['privacy']}", "", a["interpretation"], "", "- Windows: " + "; ".join(f"{k}: {v}" for k, v in a["windows"].items()),
         f"- Units changed in the action window: {a['counts']['action_window_units']} (by confidence: {json.dumps(a['counts']['by_confidence'], sort_keys=True)}); control-window units {a['counts']['control_window_units']}; reverse-window units {a['counts']['reverse_window_units']}; net units {a['counts']['net_units']}", ""]
    for r in a["units"]:
        L.append(f"- [{r['confidence']}] {r['unit']['kind']} `{r['unit']['area_or_path']}` ({r['unit']['target']}), {r['category']}: {r['basis']}")
    return "\n".join(L) + "\n"


# ---- diff -----------------------------------------------------------------------------------------------------------------------------------------
def _by(rows, key):
    return {key(r): r for r in rows}


def diff_snapshots(a, b, references=None, policy=None):
    """Structural difference between two snapshots of one package. Digest comparisons are made only when both snapshots used the same series key; incomplete evidence lowers the confidence and is stated, never hidden."""
    for s in (a, b):
        pr = validate_snapshot(s)
        if pr:
            raise ValueError("invalid snapshot: " + "; ".join(pr))
    if a["package"] != b["package"]:
        raise ValueError("the snapshots belong to different packages")
    same_series = bool(a.get("series")) and a.get("series") == b.get("series")
    ea, eb = _by(a["entries"], lambda e: (e["area"], e["path"])), _by(b["entries"], lambda e: (e["area"], e["path"]))
    added, removed, changed = [], [], []
    for k in sorted(set(eb) - set(ea)):
        added.append({"area": k[0], "path": k[1], "class": eb[k]["class"], "size": eb[k]["size"], "category": categorize(k[1], eb[k]["class"], None, policy)})
    for k in sorted(set(ea) - set(eb)):
        removed.append({"area": k[0], "path": k[1], "class": ea[k]["class"], "size": ea[k]["size"], "category": categorize(k[1], ea[k]["class"], None, policy)})
    for k in sorted(set(ea) & set(eb)):
        x, y = ea[k], eb[k]
        what = [f for f in ("type", "size", "mode", "uid", "gid") if x.get(f) != y.get(f)]
        if x.get("mtime") != y.get("mtime"):
            what.append("mtime")
        if same_series and x.get("mac") and y.get("mac") and x["mac"] != y["mac"]:
            what.append("content")
        elif x.get("mac") and y.get("mac") and not same_series:
            what.append("content_not_comparable")
        if what:
            changed.append({"area": k[0], "path": k[1], "class": y["class"], "fields": what, "volatile_area": y["class"] in VOLATILE_CLASSES or x["class"] in VOLATILE_CLASSES,
                            "category": categorize(k[1], y["class"], what, policy)})
    da, db_ = _by(a["databases"], lambda d: (d["area"], d["path"])), _by(b["databases"], lambda d: (d["area"], d["path"]))
    dbd = []
    for k in sorted(set(da) | set(db_)):
        x, y = da.get(k), db_.get(k)
        if x is None or y is None:
            dbd.append({"path": k[1], "change": "added" if x is None else "removed"}); continue
        if not x.get("schema") or not y.get("schema"):
            dbd.append({"path": k[1], "change": "not_comparable", "reason": "a schema was not collected"}); continue
        tx, ty = _by(x["schema"]["tables"], lambda t: t["name"]), _by(y["schema"]["tables"], lambda t: t["name"])
        ch = {"path": k[1], "tables_added": sorted(set(ty) - set(tx)), "tables_removed": sorted(set(tx) - set(ty)), "columns_changed": [], "row_count_changes": [], "indexes_changed": []}
        for t in sorted(set(tx) & set(ty)):
            cx, cy = {c["name"]: c for c in tx[t]["columns"]}, {c["name"]: c for c in ty[t]["columns"]}
            if cx != cy:
                ch["columns_changed"].append({"table": t, "added": sorted(set(cy) - set(cx)), "removed": sorted(set(cx) - set(cy)), "retyped": sorted(c for c in set(cx) & set(cy) if cx[c] != cy[c])})
            if tx[t]["row_count"] != ty[t]["row_count"]:
                ch["row_count_changes"].append({"table": t, "before": tx[t]["row_count"], "after": ty[t]["row_count"]})
            if sorted(i["name"] for i in tx[t]["indexes"]) != sorted(i["name"] for i in ty[t]["indexes"]):
                ch["indexes_changed"].append(t)
        ch["schema_changed"] = x.get("schema_digest") != y.get("schema_digest")
        ch["provisional"] = (not x["consistency"]["stable"]) or (not y["consistency"]["stable"])
        if any(ch[f] for f in ("tables_added", "tables_removed", "columns_changed", "row_count_changes", "indexes_changed")):
            ch["category"] = categorize(k[1], "sqlite_db", None, policy)
            dbd.append(ch)
    pa, pb = _by(a["preferences"], lambda f: (f["area"], f["path"])), _by(b["preferences"], lambda f: (f["area"], f["path"]))
    prd = []
    for k in sorted(set(pa) | set(pb)):
        x, y = pa.get(k), pb.get(k)
        if x is None or y is None:
            prd.append({"path": k[1], "change": "added" if x is None else "removed"}); continue
        kx, ky = _by(x["keys"], lambda q: q["name"]), _by(y["keys"], lambda q: q["name"])
        ch = {"path": k[1], "keys_added": sorted(set(ky) - set(kx)), "keys_removed": sorted(set(kx) - set(ky)), "type_changed": sorted(n for n in set(kx) & set(ky) if kx[n]["type"] != ky[n]["type"]),
              "value_changed": sorted(n for n in set(kx) & set(ky) if same_series and kx[n]["type"] == ky[n]["type"] and kx[n].get("mac") != ky[n].get("mac"))}
        if not same_series:
            ch["value_changes_not_comparable"] = True
        if any(ch[f] for f in ("keys_added", "keys_removed", "type_changed", "value_changed")):
            ch["category"] = categorize(k[1], "shared_preferences", None, policy)
            prd.append(ch)
    notes = []
    for s, n in ((a, "before"), (b, "after")):
        if s["evidence_completeness"]["state"] != "complete":
            notes.append(f"the {n} snapshot has evidence completeness {s['evidence_completeness']['state']}: absences may be collection gaps, not removals")
    if not same_series:
        notes.append("the snapshots use different series: content and preference-value digests are not comparable")
    if a["access"]["internal_and_device_protected"] != b["access"]["internal_and_device_protected"]:
        notes.append("the snapshots used different access methods for private storage")
    stable_changes = [c for c in changed if not c["volatile_area"]]
    return {"schema": SCHEMA_DIFF, "package": a["package"], "before": {"label": a["label"], "series": a.get("series"), "completeness": a["evidence_completeness"]["state"]},
            "after": {"label": b["label"], "series": b.get("series"), "completeness": b["evidence_completeness"]["state"]}, "references": references or (a.get("references") or []) + (b.get("references") or []),
            "files": {"added": added, "removed": removed, "changed": changed}, "databases": dbd, "preferences": prd,
            "policy": (policy or {}).get("source"),
            "counts_by_category": _count([{"c": r["category"]} for r in added + removed + changed + dbd + prd if r.get("category")], "c"),
            "counts": {"files_added": len(added), "files_removed": len(removed), "files_changed": len(changed), "files_changed_outside_volatile_areas": len(stable_changes), "databases_changed": len(dbd), "preference_files_changed": len(prd)},
            "evidence_completeness": {"state": "complete" if not notes else "partial", "notes": notes},
            "interpretation": "A change between two snapshots shows what differs, not which action caused it; link the diff to the workflow, state or action that was exercised (references).", "privacy": PRIVACY}


# ---- persistence ----------------------------------------------------------------------------------------------------------------------------------
TRANSITIONS = ("none", "force_stop", "restart", "action", "data_clear", "reinstall", "reboot")


def persistence_record(snapshots, transitions, references=None, policy=None):
    """snapshots: list of snapshot dicts in time order; transitions[i] describes what happened between snapshots i and i+1 (one of TRANSITIONS, optionally 'action:<label>'). For each item present in the first snapshot: did it persist across each transition?
    An item missing from a snapshot whose evidence is not complete is `unknown`, not `removed`."""
    if len(transitions) != len(snapshots) - 1:
        raise ValueError("one transition is needed between each pair of consecutive snapshots")
    for t in transitions:
        if t.split(":", 1)[0] not in TRANSITIONS:
            raise ValueError(f"unknown transition {t!r}")
    for s in snapshots:
        pr = validate_snapshot(s)
        if pr:
            raise ValueError("invalid snapshot: " + "; ".join(pr))
    base = snapshots[0]
    items = {("file", e["area"], e["path"]): e for e in base["entries"] if e["type"] == "regular file"}
    items.update({("pref", f["area"], f["path"] + "#" + k["name"]): k for f in base["preferences"] for k in f.get("keys", [])})
    items.update({("table", d["area"], d["path"] + "#" + t["name"]): t for d in base["databases"] for t in (d.get("schema") or {}).get("tables", [])})
    rows = []
    same_series = all(s.get("series") == base.get("series") for s in snapshots)

    def lookup(s, kind, area, path):
        if kind == "file":
            return next((e for e in s["entries"] if e["area"] == area and e["path"] == path), None)
        fpath, name = path.split("#", 1)
        if kind == "pref":
            f = next((f for f in s["preferences"] if f["area"] == area and f["path"] == fpath), None)
            return next((k for k in (f or {}).get("keys", []) if k["name"] == name), None) if f else None
        d = next((d for d in s["databases"] if d["area"] == area and d["path"] == fpath), None)
        return next((t for t in ((d or {}).get("schema") or {}).get("tables", []) if t["name"] == name), None) if d else None
    for (kind, area, path), first in sorted(items.items()):
        seq, prev = [], first
        for i, s in enumerate(snapshots[1:]):
            now = lookup(s, kind, area, path)
            complete = s["evidence_completeness"]["state"] == "complete" and next((a for a in s["areas"] if a["area"] == area), {}).get("state") == "ok"
            if now is None:
                outcome = "removed" if complete else "unknown"
            else:
                if kind == "file":
                    same = same_series and prev.get("mac") and now.get("mac") and prev["mac"] == now["mac"]
                    diff_known = same_series and prev.get("mac") and now.get("mac")
                elif kind == "pref":
                    same = same_series and prev.get("mac") == now.get("mac") and prev["type"] == now["type"]
                    diff_known = same_series
                else:
                    same = prev["row_count"] == now["row_count"] and [c["name"] for c in prev["columns"]] == [c["name"] for c in now["columns"]]
                    diff_known = True
                outcome = "persisted_unchanged" if same else ("persisted_changed" if diff_known else "persisted_content_not_comparable")
            seq.append({"after_transition": transitions[i], "to_snapshot": s["label"], "outcome": outcome})
            if now is not None:
                prev = now
        rows.append({"kind": kind, "area": area, "item": path, "category": categorize(path.split("#", 1)[0], None, None, policy), "across": seq})
    summary = {}
    for r in rows:
        for x in r["across"]:
            key = x["after_transition"].split(":", 1)[0]
            summary.setdefault(key, {})
            summary[key][x["outcome"]] = summary[key].get(x["outcome"], 0) + 1
    notes = [f"snapshot {s['label']} has evidence completeness {s['evidence_completeness']['state']}" for s in snapshots if s["evidence_completeness"]["state"] != "complete"]
    by_cat = {}
    for r in rows:
        last = r["across"][-1]["outcome"] if r["across"] else None
        by_cat.setdefault(r["category"], {})
        by_cat[r["category"]][last] = by_cat[r["category"]].get(last, 0) + 1
    return {"schema": SCHEMA_PERSISTENCE, "package": base["package"], "policy": (policy or {}).get("source"), "final_outcome_by_category": by_cat, "snapshots": [{"label": s["label"], "completeness": s["evidence_completeness"]["state"]} for s in snapshots], "transitions": transitions,
            "items": rows, "summary_by_transition": summary, "references": references or [], "evidence_completeness": {"state": "complete" if not notes else "partial", "notes": notes},
            "interpretation": "Persistence is what the snapshots show after the stated transitions; a transition that was not performed is not tested. `unknown` means the later snapshot could not show the item.", "privacy": PRIVACY}


# ---- references to workflows, states and actions ----------------------------------------------------------------------------------------------------
REF_RE = re.compile(r"^(workflow|state|action):([A-Za-z0-9._-]{1,64})@(.+)$")


def parse_ref(text):
    m = REF_RE.match(text or "")
    if not m:
        raise ValueError(f"reference {text!r} must look like kind:id@path (kind: workflow, state or action; path: a run directory, or a workflow record file)")
    return {"kind": m.group(1), "id": m.group(2), "source": m.group(3)}


def resolve_ref(ref):
    """Does the referenced workflow, state or action exist in the named evidence? Read-only. -> {resolved: bool, detail}"""
    src = ref["source"]
    try:
        if ref["kind"] == "state":
            return {"resolved": os.path.isfile(os.path.join(src, "states", ref["id"] + ".json")), "detail": "states/<id>.json in the run"}
        if ref["kind"] == "action":
            fp = os.path.join(src, "actions", "actions.jsonl")
            ok = os.path.isfile(fp) and any(json.loads(l).get("id") == ref["id"] for l in open(fp) if l.strip())
            return {"resolved": ok, "detail": "actions/actions.jsonl in the run"}
        rec = json.load(open(src))
        return {"resolved": isinstance(rec, dict) and rec.get("id") == ref["id"], "detail": "workflow record file"}
    except (OSError, ValueError):
        return {"resolved": False, "detail": "the evidence could not be read"}


def resolved_refs(refs):
    return [dict(r, **resolve_ref(r)) for r in refs]


# ---- reports ----------------------------------------------------------------------------------------------------------------------------------------
def render_snapshot(s):
    c, comp = s["counts"], s["evidence_completeness"]
    L = [f"# Storage snapshot `{s['label']}` ({s['package']})", "", f"**Privacy:** {s['privacy']}", "", f"- Access: private storage via `{s['access']['internal_and_device_protected']}`; shared app dirs via shell; run-as {s['access']['run_as']['state']}; root {s['access']['root']['state']}.",
         f"- Evidence completeness: **{comp['state']}** ({len(comp['gaps'])} gap(s)); areas collected: {', '.join(comp['areas_collected']) or 'none'}; not collected: {', '.join(comp['areas_not_collected']) or 'none'}.",
         f"- Entries {c['entries']}; databases {c['databases']}; preference files {c['preference_files']} ({c['preference_keys']} keys).", "", "## Capability states (existing vocabulary)"]
    L += [f"- {x['capability']}: **{x['state']}**: {x['reason']}" for x in s["capabilities"]]
    L += ["", "## Areas"] + [f"- {a['area']}: {a['state']}" + (f" ({a['reason']})" if a.get("reason") else "") + f", {a.get('entries', 0)} entries" for a in s["areas"]]
    bc = s.get("backup_coverage") or {}
    L += ["", "## Coverage: inspected, backed up, restored, recovered", f"- Storage areas inspected in this snapshot: {', '.join(bc.get('storage_areas_inspected', [])) or 'none'}.",
          f"- Areas a lifecycle backup includes: {', '.join(bc.get('areas_a_lifecycle_backup_includes', []))} only. Not included: {', '.join(bc.get('areas_a_lifecycle_backup_does_not_include', []))}.", f"- {bc.get('note', '')}"]
    L += ["", "## Entries by class"] + [f"- {k}: {v}" for k, v in c["by_class"].items()]
    if comp["gaps"]:
        L += ["", "## Gaps"] + [f"- {json.dumps(g, sort_keys=True)}" for g in comp["gaps"][:40]]
    L += ["", "## Databases (schema only)"]
    for d in s["databases"]:
        t = (d.get("schema") or {}).get("tables", [])
        L.append(f"- `{d['path']}` ({d['area']}): {d['state']}; consistency {'stable' if d.get('consistency', {}).get('stable') else 'UNSTABLE'}; {len(t)} table(s)" + (f"; {d['reason']}" if d.get("reason") else ""))
    L += ["", "## Sensitive-name hints (names only)"]
    hints = [e["path"] for e in s["entries"] if e.get("name_hint")] + [f"{f['path']}#{k['name']}" for f in s["preferences"] for k in f.get("keys", []) if k.get("name_hint")]
    L += [f"- `{h}`" for h in hints[:40]] or ["- none by name pattern (this does not mean none exist)"]
    L += ["", "## Limitations"] + [f"- {x}" for x in s["limitations"]]
    return "\n".join(L) + "\n"


def shareable_summary(s):
    """Counts and states only: no paths, file names, keys or schema names. Still review before sharing."""
    c = s["counts"]
    return {"schema": "me.storage-summary/1", "label": s["label"], "evidence_completeness": s["evidence_completeness"]["state"], "gap_kinds": sorted({g.get("gap") for g in s["evidence_completeness"]["gaps"]}),
            "capabilities": [{"capability": x["capability"], "state": x["state"]} for x in s["capabilities"]], "counts": {k: c[k] for k in ("entries", "databases", "preference_files", "preference_keys")},
            "by_class": c["by_class"], "by_area": c["by_area"], "backup_coverage": {k: v for k, v in (s.get("backup_coverage") or {}).items() if k != "note"}, "database_tables": sum(len((d.get("schema") or {}).get("tables", [])) for d in s["databases"]),
            "note": "Counts only; names are omitted. Not a claim that sharing is safe: review first."}


def render_diff(d):
    c = d["counts"]
    L = [f"# Storage diff `{d['before']['label']}` -> `{d['after']['label']}` ({d['package']})", "", f"**Privacy:** {d['privacy']}", "", d["interpretation"], "",
         f"- Files: +{c['files_added']} -{c['files_removed']} changed {c['files_changed']} ({c['files_changed_outside_volatile_areas']} outside cache areas); databases changed {c['databases_changed']}; preference files changed {c['preference_files_changed']}.",
         f"- Evidence completeness: **{d['evidence_completeness']['state']}**" + "".join(f"; {n}" for n in d["evidence_completeness"]["notes"])]
    if d["references"]:
        L += ["", "## References"] + [f"- {r['kind']} `{r['id']}`" + (f" (resolved: {r.get('resolved')})" if "resolved" in r else "") for r in d["references"]]
    for title, rows in (("Added", d["files"]["added"]), ("Removed", d["files"]["removed"])):
        if rows:
            L += ["", f"## Files {title.lower()}"] + [f"- `{r['path']}` ({r['class']}, {r['size']} B)" for r in rows[:60]]
    if d["files"]["changed"]:
        L += ["", "## Files changed"] + [f"- `{r['path']}` {','.join(r['fields'])}" + (" (cache area)" if r["volatile_area"] else "") for r in d["files"]["changed"][:60]]
    if d["databases"]:
        L += ["", "## Databases"] + [f"- `{r['path']}`: {json.dumps({k: v for k, v in r.items() if k != 'path' and v}, sort_keys=True)}" for r in d["databases"]]
    if d["preferences"]:
        L += ["", "## Preferences"] + [f"- `{r['path']}`: {json.dumps({k: v for k, v in r.items() if k != 'path' and v}, sort_keys=True)}" for r in d["preferences"]]
    return "\n".join(L) + "\n"


def render_persistence(p):
    L = [f"# Storage persistence ({p['package']})", "", f"**Privacy:** {p['privacy']}", "", p["interpretation"], "", f"- Snapshots: {', '.join(x['label'] + ' (' + x['completeness'] + ')' for x in p['snapshots'])}", f"- Transitions: {', '.join(p['transitions'])}",
         f"- Evidence completeness: **{p['evidence_completeness']['state']}**" + "".join(f"; {n}" for n in p["evidence_completeness"]["notes"]), "", "## Summary by transition"]
    L += [f"- {t}: {json.dumps(v, sort_keys=True)}" for t, v in p["summary_by_transition"].items()]
    return "\n".join(L) + "\n"
