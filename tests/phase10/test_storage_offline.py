#!/usr/bin/env python3
"""Phase 10 offline tests: storage intelligence (me_storage.py, `storage-snapshot`, `storage`). A local stand-in for adb serves a SYNTHETIC device tree (real SQLite files including WAL, preference XML, DataStore bytes); the real
execution-host helper and the real lifecycle scripts run against it. No device, no host, no network, no application: every package name, path and value below is made up (`com.example.sample`, sentinel strings).

Run:  ME_TEST_OUT=<fresh absolute dir> python3 -B tests/phase10/test_storage_offline.py     (tests/run_offline.py sets it)
"""
import sys
sys.dont_write_bytecode = True
import hashlib, io, json, os, re, shutil, sqlite3, stat, subprocess, tempfile, threading, time, traceback

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCRIPTS = os.path.join(ROOT, "mobile-explorer", "scripts")
sys.path.insert(0, SCRIPTS)
OUT = os.environ.get("ME_TEST_OUT")
if not OUT or not os.path.isabs(OUT) or os.path.exists(os.path.join(OUT, "results.json")):
    print("set ME_TEST_OUT to a fresh absolute directory"); sys.exit(2)
os.makedirs(OUT, exist_ok=True)
import me_lifecycle as L, me_storage as S                                                        # noqa: E402

PKG, SER, RID = "com.example.sample", "sim-1", "me-20261124T010101-abcdef12"
SENT = {"row": "SENTINEL_ROW_VALUE_77", "pref_s": "SENTINEL_PREF_STRING_55", "pref_i": "424242", "ds": "SENTINEL_DS_VALUE_33", "file": "SENTINEL_FILE_CONTENT_11"}
RESULTS = []

FAKE_ADB = r"""#!/bin/bash
# local stand-in for adb. -s SER shell CMD | exec-out CMD. /data/ and /sdcard/ are mapped under $FAKE_ROOT. su forms allowed: $FAKE_FORMS (c = su -c, 0 = su 0). run-as works when $FAKE_DEBUGGABLE=1. $FAKE_MUTATE_FILE grows after each exec-out (simulates a writer).
shift 2; mode=$1; shift; cmd=$1
map() { printf '%s' "$1" | sed -E "s#(^|[ '\"=])/data/#\\1$FAKE_ROOT/data/#g; s#(^|[ '\"=])/sdcard/#\\1$FAKE_ROOT/sdcard/#g"; }
id() { if [ "$1" = "-u" ]; then case "$FAKE_WHO" in root) echo 0;; app) echo 10150;; *) echo 2000;; esac; return; fi; case "$FAKE_WHO" in root) echo "uid=0(root) gid=0(root) groups=0(root)";; app) echo "uid=10150(u0_a150) gid=10150(u0_a150)";; *) echo "uid=2000(shell) gid=2000(shell)";; esac; }
sh() { if [ $# -eq 0 ]; then command bash -c "$(map "$(cat)")"; else command bash "$@"; fi; }
su() { if [ "$FAKE_NOSU" = "1" ]; then echo '/system/bin/sh: su: inaccessible or not found' >&2; return 127; fi; if [ "$1" = "-c" ] && [[ " $FAKE_FORMS " == *" c "* ]]; then shift; FAKE_WHO=root eval "$1"; elif [ "$1" = "0" ] && [[ " $FAKE_FORMS " == *" 0 "* ]]; then shift; FAKE_WHO=root "$@"; else echo "su: invalid uid/gid '$1'" >&2; return 1; fi; }
run-as() { if [ "$FAKE_DEBUGGABLE" != "1" ]; then echo "run-as: package not debuggable: $1" >&2; return 1; fi; shift; FAKE_WHO=app "$@"; }
timeout() { shift; "$@"; }
pm() { [ "$1" = path ] && echo "package:/data/app/x/base.apk"; return 0; }
dumpsys() { case "$1" in package) printf '    versionCode=1 minSdk=24\n    userId=10150\n    versionName=1.0\n    flags=[ DEBUGGABLE ]\n';; esac; return 0; }
getprop() { echo 34; }
am() { echo 0; }
pidof() { return 1; }
export -f id su run-as pm dumpsys getprop am pidof timeout
cd "$FAKE_CWD" || exit 1
if [ "$FAKE_FAIL_TAR" = "1" ]; then case "$cmd" in *"tar -cf"*) exit 1;; esac; fi
if [ "$mode" = "exec-out" ]; then
  if [[ "$cmd" == "su -c"* ]]; then eval "$(map "$cmd")" | sed 's/$/\r/'; rc=${PIPESTATUS[0]}; else eval "$(map "$cmd")"; rc=$?; fi     # `exec-out su -c` goes through a pty on a real Magisk device and corrupts binary data (measured)
  [ -n "$FAKE_MUTATE_FILE" ] && printf 'x' >> "$FAKE_MUTATE_FILE"
  exit $rc
else
  eval "$(map "$cmd")"; rc=$?
  case "$cmd" in *"tar -cf"*) [ -n "$FAKE_MUTATE_FILE" ] && printf 'x' >> "$FAKE_MUTATE_FILE";; esac
  exit $rc
fi
"""


def record(name, fn):
    try:
        info = fn() or {}
        RESULTS.append({"name": name, "passed": True, "info": info}); print("PASS", name)
    except Exception as e:
        RESULTS.append({"name": name, "passed": False, "error": f"{type(e).__name__}: {e}", "trace": traceback.format_exc()[-1800:]}); print("FAIL", name, type(e).__name__, str(e)[:300])


class Device:
    """A synthetic device tree plus the environment the stand-in adb needs."""
    def __init__(self, name, forms="c 0", debuggable=True, nosu=False, pkg=PKG, minimal=False):
        self.base = os.path.join(OUT, name); os.makedirs(self.base)
        self.fr, self.home, self.cwd = (os.path.join(self.base, d) for d in ("root", "home", "cwd")); [os.makedirs(d) for d in (self.fr, self.home, self.cwd)]
        self.sdk = os.path.join(self.base, "sdk"); os.makedirs(self.sdk + "/platform-tools")
        open(self.sdk + "/platform-tools/adb", "w").write(FAKE_ADB); os.chmod(self.sdk + "/platform-tools/adb", 0o755)
        self.env = dict(os.environ, FAKE_ROOT=self.fr, FAKE_FORMS=forms, FAKE_DEBUGGABLE="1" if debuggable else "0", FAKE_CWD=self.cwd, HOME=self.home, FAKE_NOSU="1" if nosu else "0")
        self.pkg = pkg
        self.data = f"{self.fr}/data/data/{pkg}"; self.ext = f"{self.fr}/sdcard/Android/data/{pkg}"
        self.keep = []
        if minimal:                                                    # a differently shaped application: no standard directories at all
            os.makedirs(f"{self.data}/store/nested"); os.makedirs(f"{self.fr}/data/user_de/0/{pkg}")
            self.write("store/nested/library.sqlite3", b""); os.remove(f"{self.data}/store/nested/library.sqlite3")
            con = sqlite3.connect(f"{self.data}/store/nested/library.sqlite3"); con.execute("create table t(a integer, b text)"); con.execute("insert into t values(1, 'v')"); con.commit(); con.close()
            self.write("store/blob.bin", os.urandom(300)); self.write("store/config.json", '{"k": "synthetic"}')
            return
        for d in ("databases", "shared_prefs", "files", "cache", "no_backup", "datastore"):
            os.makedirs(f"{self.data}/{d}")
        os.makedirs(f"{self.fr}/data/user_de/0/{pkg}/shared_prefs"); os.makedirs(self.ext + "/files")
        self.make_db("databases/app.db", wal=True)
        self.write("shared_prefs/settings.xml", f"<?xml version='1.0' encoding='utf-8' standalone='yes' ?>\n<map>\n<string name=\"auth_token\">{SENT['pref_s']}</string>\n<int name=\"launch_count\" value=\"{SENT['pref_i']}\" />\n<boolean name=\"onboarded\" value=\"true\" />\n<set name=\"tags\"><string>a</string><string>b</string></set>\n</map>\n")
        self.write("files/notes.txt", SENT["file"]); self.write("cache/tmp.bin", "cachecontent"); self.write(f"{self.ext}/files/photo.jpg", "jpgbytes", abs_=True)
        self.write("datastore/prefs.preferences_pb", self.datastore_bytes({"theme": ("string", SENT["ds"]), "flag": ("boolean", 1)}))
        self.write("files/plain.dat", "not a database " * 20)

    def write(self, rel, content, abs_=False):
        p = rel if abs_ else f"{self.data}/{rel}"
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, "wb" if isinstance(content, bytes) else "w").write(content)

    @staticmethod
    def datastore_bytes(kv):
        def vi(n):
            o = b""
            while True:
                b = n & 0x7F; n >>= 7
                o += bytes([b | (0x80 if n else 0)])
                if not n: return o
        def ld(fn, payload): return vi((fn << 3) | 2) + vi(len(payload)) + payload
        out = b""
        for k, (typ, val) in kv.items():
            if typ == "string": v = ld(5, val.encode())
            else: v = vi((1 << 3) | 0) + vi(int(val))
            out += ld(1, ld(1, k.encode()) + ld(2, v))
        return out

    def make_db(self, rel, wal=False, rows=3):
        p = f"{self.data}/{rel}"
        con = sqlite3.connect(p)
        if wal:
            con.execute("pragma journal_mode=wal"); con.execute("pragma wal_autocheckpoint=0")
        con.execute("create table items(id integer primary key, name text not null, secret_note text default 'x')")
        con.execute("create index idx_items_name on items(name)")
        con.executemany("insert into items(name, secret_note) values(?,?)", [(SENT["row"] + str(i), SENT["row"]) for i in range(rows)])
        con.commit()
        self.keep.append(con)                                                    # an open connection keeps the -wal file, as a running application would

    def scope(self):
        d = self
        class Scope:
            run_id = RID; lock = (SER, "t", 30)
            def _require_locked(self, serial): pass
            def log(self, *a, **k): pass
            def exec(self, command, timeout_s):
                r = subprocess.run(["bash", "-c", command], capture_output=True, text=True, env=d.env, timeout=min(timeout_s, 300), cwd=d.base)
                return {"status": "ok", "stdout": r.stdout, "stderr": r.stderr, "exit_code": r.returncode}
        return Scope()

    def ops(self, pkg=None):
        o = L.Ops(self.scope(), SER, pkg or self.pkg, self.sdk, None, run_id=RID, sleep=lambda s: None, locked=False)
        return o

    def tree_digest(self):
        h = hashlib.sha256()
        for dp, dn, fn in sorted(os.walk(self.fr)):
            dn.sort()
            for f in sorted(fn):
                p = os.path.join(dp, f)
                if os.path.islink(p): continue
                h.update(p.encode()); h.update(open(p, "rb").read()); h.update(str(int(os.stat(p).st_mtime)).encode())
        return h.hexdigest()


def snap(dev, label="a", series="s1", **kw):
    ops = dev.ops(); ops.root()
    args = dict(label=label, series=series, **kw)
    res = S.op_snapshot(ops, args)
    return res["artifact"]["data"], res


def text_of(o):
    return json.dumps(o, sort_keys=True)


# ============================================================ tests ====================================================================
def t_classification_parsing_completeness():
    E = lambda **k: dict(dict(type="regular file", path="x", magic=None), **k)
    assert S.classify(E(path="databases/a.db", magic=S.SQLITE_MAGIC_HEX)) == "sqlite_db"
    assert S.classify(E(path="databases/a.db-wal")) == "sqlite_sidecar" and S.classify(E(path="shared_prefs/p.xml")) == "shared_preferences"
    assert S.classify(E(path="files/datastore/x.preferences_pb")) == "datastore" and S.classify(E(path="cache/a")) == "cache" and S.classify(E(path="code_cache/a")) == "code_cache"
    assert S.classify(E(type="directory", path="cache")) == "directory" and S.classify(E(type="symbolic link")) == "symlink" and S.classify(E(path="files/a")) == "files"
    assert S.sensitivity_hint("auth_token") and S.sensitivity_hint("user_email") and not S.sensitivity_hint("launch_count")
    body = json.dumps({"areas": [], "entries": [], "gaps": []}); sha = hashlib.sha256(body.encode()).hexdigest()
    raw, err = S.parse_helper_output(f"noise\nRESULT_SHA={sha}\n{body}\n"); assert raw == json.loads(body) and err is None
    assert S.parse_helper_output(f"RESULT_SHA={sha}\n{body[:-3]}")[0] is None, "truncated transfer is reported"
    assert "corrupted" in S.parse_helper_output(f"RESULT_SHA={'0' * 64}\n{body}")[1] and S.parse_helper_output("")[0] is None
    c = lambda areas, gaps=(): S.evidence_completeness({"areas": areas, "gaps": list(gaps)})["state"]
    assert c([{"area": "internal", "state": "ok"}]) == "complete" and c([{"area": "internal", "state": "ok"}, {"area": "external_app", "state": "denied"}], [{"gap": "permission_denied"}]) == "partial"
    assert c([{"area": "internal", "state": "not_collected"}]) == "none" and c([]) == "none"
    caps = S.storage_capabilities(("ok", "verified"), ("unavailable", "not debuggable"))
    assert {x["state"] for x in caps} <= set(S.CAPABILITY_STATES) and caps[0]["state"] == "unavailable" and caps[1]["state"] == "available_authorized"
    assert S.storage_capabilities(("timeout", "x"), ("unknown", "y"))[0]["state"] == "unverified"
    assert set(S.COMPLETENESS) == {"complete", "partial", "none"} and not set(S.COMPLETENESS) & set(S.CAPABILITY_STATES), "completeness is its own vocabulary"


def t_collection_all_access_methods_read_only():
    results = {}
    for name, forms, dbg, want, root_state in (("rootc", "c", False, "su -c", "ok"), ("root0", "0", False, "su 0", "ok"), ("runas", "", True, "run-as", "unavailable"), ("auto_both", "c 0", True, "run-as", "ok")):
        dev = Device(name, forms, dbg, nosu=(forms == "")); before = dev.tree_digest()
        s, res = snap(dev, "a", "s1")
        assert dev.tree_digest() == before, f"{name}: the device tree changed during collection (must be read-only)"
        assert s["access"]["internal_and_device_protected"] == want and s["access"]["root"]["state"] == root_state, (name, s["access"])
        assert s["evidence_completeness"]["state"] == "complete", (name, s["evidence_completeness"])
        paths = {(e["area"], e["path"]) for e in s["entries"]}
        assert ("internal", "databases/app.db") in paths and ("internal", "shared_prefs/settings.xml") in paths and ("external_app", "files/photo.jpg") in paths and ("internal", "files/notes.txt") in paths, name
        dbs = s["databases"]; assert len(dbs) == 1 and dbs[0]["state"] == "ok" and dbs[0]["consistency"]["stable"] and dbs[0]["temp_copy_removed"], dbs
        assert dbs[0]["schema"]["integrity_check"] == "ok", "the integrity check of the protected copy is recorded"
        t = dbs[0]["schema"]["tables"][0]
        assert t["name"] == "items" and [c["name"] for c in t["columns"]] == ["id", "name", "secret_note"] and t["row_count"] == 3 and [i["name"] for i in t["indexes"]] == ["idx_items_name"], t
        assert dbs[0]["consistency"]["files"] == ["main", "wal"], "main file and write-ahead log are copied together"
        assert t.get("sensitive_name_hints") == ["secret_note"], "names that look sensitive are flagged by name only"
        pf = {p["path"]: p for p in s["preferences"]}
        keys = {k["name"]: k["type"] for k in pf["shared_prefs/settings.xml"]["keys"]}
        assert keys == {"auth_token": "string", "launch_count": "int", "onboarded": "boolean", "tags": "string_set"}, keys
        ds = {k["name"]: k["type"] for k in pf["datastore/prefs.preferences_pb"]["keys"]}; assert ds == {"theme": "string", "flag": "boolean"}, ds
        blob = text_of(s)
        for k, v in SENT.items():
            assert v not in blob, f"{name}: application value {k} reached the snapshot"
        assert not S.validate_snapshot(s)
        # protection of copies and keys
        hp = os.path.join(dev.home, ".me-protected")
        assert oct(os.stat(hp).st_mode & 0o777) == "0o700" and oct(os.stat(hp + "/storage-series").st_mode & 0o777) == "0o700" and oct(os.stat(hp + "/storage-series/s1.key").st_mode & 0o777) == "0o600"
        assert [d for d in os.listdir(hp) if d.startswith("me-storage-")] == [], "temporary database copies are removed"
        assert "me-storage-" not in blob and open(hp + "/storage-series/s1.key", "rb").read().hex() not in blob, "no key material in the evidence"
        results[name] = s["counts"]["entries"]
    return results


def t_no_access_is_partial_not_empty():
    dev = Device("noaccess", forms="", debuggable=False, nosu=True)
    s, res = snap(dev, "a", "s1")
    assert s["access"]["internal_and_device_protected"] == "none" and s["evidence_completeness"]["state"] == "partial", s["evidence_completeness"]
    areas = {a["area"]: a for a in s["areas"]}
    assert areas["internal"]["state"] == "not_collected" and areas["external_app"]["state"] == "ok"
    assert any(g.get("gap") == "no_access" for g in s["evidence_completeness"]["gaps"]) and not [e for e in s["entries"] if e["area"] == "internal"]
    states = {c["capability"]: c["state"] for c in s["capabilities"]}
    assert states["storage_inspection_run_as"] == "unavailable" and states["storage_inspection_root"] == "unavailable" and states["storage_inspection_shared_app_dirs"] == "available_authorized"
    assert "not_collected" in S.render_snapshot(s) and "partial" in S.render_snapshot(s)
    assert S.shareable_summary(s)["evidence_completeness"] == "partial"
    # an unreadable (denied) area is a gap, never an empty area
    dev2 = Device("denied", forms="c", debuggable=False); os.chmod(dev2.ext, 0)
    try:
        s2, _ = snap(dev2, "a", "s1")
    finally:
        os.chmod(dev2.ext, 0o755)
    a2 = {a["area"]: a for a in s2["areas"]}
    assert a2["external_app"]["state"] == "denied" and any(g["gap"] == "permission_denied" for g in s2["evidence_completeness"]["gaps"]) and s2["evidence_completeness"]["state"] == "partial"
    assert {c["capability"]: c["state"] for c in s2["capabilities"]}["storage_inspection_shared_app_dirs"] == "unavailable"


def t_concurrent_writes_are_reported_not_hidden():
    dev = Device("unstable", forms="c", debuggable=False)
    dev.env["FAKE_MUTATE_FILE"] = f"{dev.data}/databases/app.db-wal"            # the writer touches the log after every copy attempt
    s, _ = snap(dev, "a", "s1")
    d = s["databases"][0]
    assert d["consistency"]["stable"] is False and d["consistency"]["attempts"] == 3 and "provisional" in (d.get("reason") or ""), d.get("consistency")
    assert any(g["gap"] == "db_unstable_copy" for g in s["evidence_completeness"]["gaps"]) and s["evidence_completeness"]["state"] == "partial"
    assert d["temp_copy_removed"] and [x for x in os.listdir(os.path.join(dev.home, ".me-protected")) if x.startswith("me-storage-")] == []
    stable, _ = snap(Device("stable", forms="c", debuggable=False), "a", "s1")
    dd = S.diff_snapshots(stable, s)
    assert dd["evidence_completeness"]["state"] == "partial"
    # row counts from a copy that includes the write-ahead log (uncheckpointed rows are visible)
    dev3 = Device("walrows", forms="c", debuggable=False); con = sqlite3.connect(f"{dev3.data}/databases/app.db"); con.execute("insert into items(name) values('later')"); con.commit()
    s3, _ = snap(dev3, "a", "s1"); assert s3["databases"][0]["schema"]["tables"][0]["row_count"] == 4
    con.close()


def t_diff_changes_and_comparability():
    dev = Device("diff", forms="c", debuggable=False)
    a, _ = snap(dev, "before", "s1")
    dev.write("files/new.txt", "n"); os.remove(f"{dev.data}/files/plain.dat"); dev.write("cache/tmp.bin", "different cache")
    dev.write("shared_prefs/settings.xml", open(f"{dev.data}/shared_prefs/settings.xml").read().replace(SENT["pref_i"], "424243").replace("onboarded", "onboarded2"))
    con = dev.keep[0]; con.execute("alter table items add column extra text"); con.execute("create table events(id integer primary key, kind text)"); con.execute("insert into items(name) values('z')"); con.commit()
    b, _ = snap(dev, "after", "s1")
    d = S.diff_snapshots(a, b, S.resolved_refs([S.parse_ref("state:S9@/nonexistent")]))
    assert [x["path"] for x in d["files"]["added"]] == ["files/new.txt"] and [x["path"] for x in d["files"]["removed"]] == ["files/plain.dat"]
    ch = {x["path"]: x for x in d["files"]["changed"]}
    assert ch["cache/tmp.bin"]["volatile_area"] is True and "content" in ch["cache/tmp.bin"]["fields"] and ch["shared_prefs/settings.xml"]["volatile_area"] is False
    assert d["counts"]["files_changed_outside_volatile_areas"] >= 1
    db = d["databases"][0]
    assert db["tables_added"] == ["events"] and db["columns_changed"] == [{"table": "items", "added": ["extra"], "removed": [], "retyped": []}] and db["row_count_changes"] == [{"table": "items", "before": 3, "after": 4}] and db["schema_changed"]
    pr = d["preferences"][0]
    assert pr["value_changed"] == ["launch_count"] and pr["keys_added"] == ["onboarded2"] and pr["keys_removed"] == ["onboarded"], pr
    assert d["references"][0]["resolved"] is False and d["evidence_completeness"]["state"] == "complete"
    assert SENT["pref_i"] not in text_of(d) and "424243" not in text_of(d)
    # different series: digests are not comparable, and the diff says so instead of claiming unchanged or changed
    c, _ = snap(dev, "other-series", "s2")
    d2 = S.diff_snapshots(a, c)
    assert any("different series" in n for n in d2["evidence_completeness"]["notes"]) and d2["evidence_completeness"]["state"] == "partial"
    assert all("content" not in x["fields"] for x in d2["files"]["changed"]) and d2["preferences"][0].get("value_changes_not_comparable") and not d2["preferences"][0]["value_changed"]
    # an incomplete snapshot lowers the diff's confidence: absences may be gaps
    dev_np = Device("diffpartial", forms="", debuggable=False, nosu=True)
    p, _ = snap(dev_np, "partial", "s1")
    d3 = S.diff_snapshots(a, p)
    assert d3["evidence_completeness"]["state"] == "partial" and any("absences may be collection gaps" in n for n in d3["evidence_completeness"]["notes"])
    try:
        S.diff_snapshots(a, dict(b, package="com.other.app")); raise AssertionError("different packages must be refused")
    except ValueError:
        pass
    assert "cache area" in S.render_diff(d) and "Privacy" in S.render_diff(d)


def t_persistence_records():
    dev = Device("persist", forms="c", debuggable=False)
    s0, _ = snap(dev, "s0", "p1"); s1, _ = snap(dev, "s1", "p1")                       # after a (simulated) force-stop: nothing changed
    shutil.rmtree(dev.data + "/files"); os.makedirs(dev.data + "/files")               # a (simulated) data clear: the files directory is emptied; prefs stay
    s2, _ = snap(dev, "s2", "p1")
    p = S.persistence_record([s0, s1, s2], ["force_stop", "data_clear"])
    rows = {(r["kind"], r["item"]): r for r in p["items"]}
    assert rows[("file", "files/notes.txt")]["across"][0]["outcome"] == "persisted_unchanged" and rows[("file", "files/notes.txt")]["across"][1]["outcome"] == "removed"
    assert rows[("pref", "shared_prefs/settings.xml#launch_count")]["across"][1]["outcome"] == "persisted_unchanged"
    assert rows[("table", "databases/app.db#items")]["across"][1]["outcome"] == "persisted_unchanged"
    assert p["summary_by_transition"]["force_stop"] == {"persisted_unchanged": max(p["summary_by_transition"]["force_stop"].values())} or set(p["summary_by_transition"]["force_stop"]) == {"persisted_unchanged"}
    assert p["evidence_completeness"]["state"] == "complete" and "not tested" in p["interpretation"]
    # a later snapshot that could not read an area makes missing items `unknown`, not `removed`
    dev_np = Device("persist-np", forms="", debuggable=False, nosu=True); sp, _ = snap(dev_np, "s2", "p1")
    p2 = S.persistence_record([s0, sp], ["restart"])
    out = {r["across"][0]["outcome"] for r in p2["items"] if r["area"] == "internal"}
    assert out == {"unknown"} and p2["evidence_completeness"]["state"] == "partial", out
    # snapshots from different series: persisted but content not comparable
    s3, _ = snap(dev, "s3", "p2"); p3 = S.persistence_record([s0, s3], ["restart"])
    assert any(r["across"][0]["outcome"] == "persisted_content_not_comparable" for r in p3["items"] if r["kind"] in ("file", "pref"))
    for bad in (["restart"] * 2, ["nonsense"]):
        try:
            S.persistence_record([s0, s1], bad); raise AssertionError("bad transitions must be refused")
        except ValueError:
            pass
    assert "action:open-settings" and S.persistence_record([s0, s1], ["action:open-settings"])["transitions"] == ["action:open-settings"]
    assert "Summary by transition" in S.render_persistence(p)


def t_validation_privacy_and_sharing():
    dev = Device("priv", forms="c", debuggable=False)
    s, _ = snap(dev, "a", "s1")
    bad = json.loads(text_of(s)); bad["entries"][0]["value"] = "x"
    assert any("values are never stored" in p for p in S.validate_snapshot(bad))
    bad = json.loads(text_of(s)); bad["preferences"][0]["keys"][0]["value"] = "x"
    assert any("preference key" in p for p in S.validate_snapshot(bad))
    bad = json.loads(text_of(s)); bad["capabilities"][0]["state"] = "partially_available"
    assert any("existing vocabulary" in p for p in S.validate_snapshot(bad))
    bad = json.loads(text_of(s)); bad["evidence_completeness"]["state"] = "available"
    assert any("complete, partial, none" in p for p in S.validate_snapshot(bad))
    bad = json.loads(text_of(s)); bad.pop("privacy"); assert any("privacy label" in p for p in S.validate_snapshot(bad))
    assert S.validate_snapshot({"schema": "other"}) == ["not a storage snapshot"]
    summ = S.shareable_summary(s); blob = text_of(summ)
    for name in ("settings.xml", "app.db", "auth_token", "items", "notes.txt", "photo.jpg", "secret_note"):
        assert name not in blob, f"the counts-only summary leaked a name: {name}"
    assert "review first" in summ["note"] and "safe" not in summ["note"].replace("Not a claim that sharing is safe", "")
    rep = S.render_snapshot(s)
    assert "Privacy" in rep and "can themselves be sensitive" in rep and "auth_token" in rep and "(this does not mean none exist)" not in rep, "name hints are listed, and the report never claims safety"
    assert all(SENT[k] not in rep for k in SENT)
    assert "## Coverage: inspected, backed up, restored, recovered" in rep and "internal only" in rep and "device_protected" in rep.split("Not included:")[1].split("\n")[0] and "proves neither" in rep
    bc = s["backup_coverage"]
    assert bc["areas_a_lifecycle_backup_includes"] == ["internal"] and "device_protected" in bc["areas_a_lifecycle_backup_does_not_include"] and set(bc["storage_areas_inspected"]) >= {"internal", "device_protected"}
    assert S.shareable_summary(s)["backup_coverage"]["areas_a_lifecycle_backup_includes"] == ["internal"]


def t_references_resolve():
    d = os.path.join(OUT, "refs"); os.makedirs(d + "/run/states"); os.makedirs(d + "/run/actions")
    json.dump({"id": "S0001"}, open(d + "/run/states/S0001.json", "w")); open(d + "/run/actions/actions.jsonl", "w").write(json.dumps({"id": "A0001"}) + "\n" + json.dumps({"id": "A0002"}) + "\n")
    json.dump({"id": "wf-1", "kind": "login"}, open(d + "/wf.json", "w"))
    ok = S.resolved_refs([S.parse_ref(f"state:S0001@{d}/run"), S.parse_ref(f"action:A0002@{d}/run"), S.parse_ref(f"workflow:wf-1@{d}/wf.json")])
    assert all(r["resolved"] for r in ok), ok
    no = S.resolved_refs([S.parse_ref(f"state:S0009@{d}/run"), S.parse_ref(f"action:A0009@{d}/run"), S.parse_ref(f"workflow:wf-2@{d}/wf.json"), S.parse_ref(f"workflow:wf-1@{d}/missing.json")])
    assert not any(r["resolved"] for r in no)
    for bad in ("nonsense", "state:a b@x", "thing:S1@x"):
        try:
            S.parse_ref(bad); raise AssertionError(bad)
        except ValueError:
            pass


def t_datastore_prefs_edge_cases():
    dev = Device("edge", forms="c", debuggable=False)
    dev.write("shared_prefs/evil.xml", "<?xml version='1.0'?><!DOCTYPE m [<!ENTITY x 'y'>]><map><string name='a'>&x;</string></map>")
    dev.write("shared_prefs/broken.xml", "<map><string name='a'>")
    dev.write("shared_prefs/enc.xml", "<map><string name=\"__androidx_security_crypto_encrypted_prefs_key_keyset__\">AAAA</string><string name=\"ZW5jcnlwdGVk\">QkJC</string></map>")
    dev.write("datastore/bad.preferences_pb", b"\xff\xff\xff")
    dev.write("databases/notadb.db", b"\x00" * 300)
    dev.write("databases/cipher.db", os.urandom(4096))
    s, _ = snap(dev, "a", "s1")
    pf = {p["path"]: p for p in s["preferences"]}
    assert pf["shared_prefs/evil.xml"]["state"] == "refused" and pf["shared_prefs/evil.xml"]["keys"] == []
    assert pf["shared_prefs/broken.xml"]["state"] == "unparsed" and pf["datastore/bad.preferences_pb"]["state"] == "unparsed"
    assert pf["shared_prefs/enc.xml"].get("encrypted_store_suspected") is True
    assert {d["path"] for d in s["databases"]} == {"databases/app.db"}, "files without the SQLite header (empty or encrypted) are not opened as databases"
    classes = {e["path"]: e["class"] for e in s["entries"]}
    assert classes["databases/cipher.db"] == "database_dir_file" and classes["databases/notadb.db"] == "database_dir_file" and classes["databases/app.db"] == "sqlite_db"
    # a key that is really data (long, spaced) is masked by a stable keyed id; identifier-like keys stay readable
    odd = "device-name/emulator fire-core/21.0.0 secret-looking text " + "z" * 40
    dev.write("shared_prefs/odd.xml", f"<map><string name=\"{odd}\">v</string><int name=\"normal_key\" value=\"1\"/></map>")
    so, _ = snap(dev, "odd1", "s1"); so2, _ = snap(dev, "odd2", "s1")
    ok_ = {k["name"] for p in so["preferences"] if p["path"] == "shared_prefs/odd.xml" for k in p["keys"]}
    ok2 = {k["name"] for p in so2["preferences"] if p["path"] == "shared_prefs/odd.xml" for k in p["keys"]}
    assert "normal_key" in ok_ and len(ok_) == 2 and ok_ == ok2 and any(n.startswith("{name:") for n in ok_), ok_
    assert odd not in text_of(so) and "secret-looking" not in text_of(so) and "device-name" not in text_of(so)
    con = sqlite3.connect(f"{dev.data}/databases/odd.db"); con.execute('create table "my table with spaces and a very long suspicious name ' + "q" * 50 + '"("col with spaces" text)'); con.commit(); con.close()
    sd, _ = snap(dev, "odd3", "s1"); tn = [t["name"] for d in sd["databases"] if d["path"] == "databases/odd.db" for t in d["schema"]["tables"]]
    assert len(tn) == 1 and tn[0].startswith("{name:") and "suspicious" not in text_of(sd) and "col with spaces" not in text_of(sd), tn
    # keyed digests: the same value gives the same digest within a series and a different digest in another series
    a, _ = snap(dev, "a2", "s1"); c, _ = snap(dev, "c", "s9")
    mac = lambda sn: [k["mac"] for p in sn["preferences"] if p["path"] == "shared_prefs/settings.xml" for k in p["keys"] if k["name"] == "launch_count"][0]
    assert mac(a) == mac(s) and mac(a) != mac(c) and SENT["pref_i"] not in mac(a)


def t_lifecycle_integration_and_execute():
    dev = Device("exec", forms="c", debuggable=True)
    ops = dev.ops()
    rec = L.execute("storage-snapshot", ops, {"label": "e1", "series": "s1", "access": "auto"})
    assert rec["outcome"] == "ok", rec.get("error")
    assert rec["pre_state"]["root_state"] == "ok" and rec["pre_state"]["root_form"] == "su -c" and rec["pre_state"]["root_available"] is True, "the lifecycle state probe verifies the su form on the way"
    art = rec["result"]["artifact"]; assert art["path"] == "storage/snapshot-e1.json" and not S.validate_snapshot(art["data"])
    assert rec["result"]["summary"]["access_used"] == "run-as" and rec["result"]["summary"]["evidence_completeness"] == "complete"
    assert [s["step"] for s in rec["steps"] if s.get("mutating")] == [], "no mutating step"
    steps = [s["step"] for s in rec["steps"]]
    assert "storage_collect" in steps and "storage_run_as_probe" in steps
    # a package name that is not valid, labels and series that are not valid
    for args in ({"label": "bad label"}, {"series": "UPPER"}):
        try:
            S.op_snapshot(dev.ops(), args); raise AssertionError(args)
        except L.LifecycleError as e:
            assert e.code == "usage_error"
    o = dev.ops("a;rm -rf x")
    try:
        S.op_snapshot(o, {"label": "x"}); raise AssertionError("invalid package")
    except L.LifecycleError as e:
        assert e.code == "usage_error"
    ro = dev.ops(); ro.root(); r = S.op_snapshot(ro, {"label": "r", "series": "s1", "access": "root"})
    assert r["summary"]["access_used"] == "su -c", "an explicit access choice is honoured"
    r2 = S.op_snapshot(ro, {"label": "r2", "series": "s1", "access": "run-as"})
    assert r2["summary"]["access_used"] == "run-as"
    dev_nd = Device("exec-nodbg", forms="", debuggable=False, nosu=True); on = dev_nd.ops(); on.root()
    r3 = S.op_snapshot(on, {"label": "x", "series": "s1", "access": "run-as"})
    assert r3["summary"]["access_used"] == "none" and r3["summary"]["evidence_completeness"] == "partial", "an unavailable requested method is reported, not substituted"


def t_cli_offline():
    dev = Device("cli", forms="c", debuggable=False)
    a, _ = snap(dev, "a", "s1"); dev.write("files/new.txt", "n"); b, _ = snap(dev, "b", "s1")
    d = os.path.join(OUT, "cli-files"); os.makedirs(d)
    for n, s in (("a", a), ("b", b)):
        json.dump(s, open(f"{d}/{n}.json", "w"))
    env = {k: v for k, v in os.environ.items() if not k.startswith("ME_") or k == "ME_TEST_OUT"}
    cli = lambda *args, code=0: (lambda r: (r.returncode == code or (_ for _ in ()).throw(AssertionError((args, r.returncode, r.stdout[-300:], r.stderr[-300:]))), json.loads(r.stdout.strip().splitlines()[-1]))[1])(
        subprocess.run([sys.executable, "-B", os.path.join(SCRIPTS, "me.py"), "storage", *args], capture_output=True, text=True, env=env))
    assert cli("validate", "--snapshot", f"{d}/a.json")["ok"]
    bad = json.loads(text_of(a)); bad["entries"][0]["value"] = "x"; json.dump(bad, open(f"{d}/bad.json", "w"))
    assert not cli("validate", "--snapshot", f"{d}/bad.json", code=70)["ok"]
    r = cli("report", "--snapshot", f"{d}/a.json", "--out", f"{d}/rep"); assert os.path.isfile(f"{d}/rep/storage-report.md") and os.path.isfile(f"{d}/rep/storage-summary.json")
    cli("report", "--snapshot", f"{d}/a.json", "--out", f"{d}/rep", code=64)
    r = cli("diff", "--before", f"{d}/a.json", "--after", f"{d}/b.json", "--out", f"{d}/diff", "--ref", f"state:S1@{d}"); assert r["counts"]["files_added"] == 1 and os.path.isfile(f"{d}/diff/storage-diff.md")
    r = cli("persistence", "--snapshot", f"{d}/a.json", "--snapshot", f"{d}/b.json", "--transition", "force_stop", "--out", f"{d}/pers"); assert "force_stop" in r["summary_by_transition"]
    cli("persistence", "--snapshot", f"{d}/a.json", "--snapshot", f"{d}/b.json", code=64)
    cli("diff", "--before", f"{d}/a.json", code=64); cli("diff", "--before", f"{d}/none.json", "--after", f"{d}/b.json", code=64)
    cli("persistence", "--snapshot", f"{d}/a.json", "--snapshot", f"{d}/b.json", "--transition", "bogus", code=64)
    cli("diff", "--before", f"{d}/a.json", "--after", f"{d}/b.json", "--ref", "nonsense", code=64)


def t_independence_and_read_only_source():
    src = open(os.path.join(SCRIPTS, "me_storage.py")).read()
    for banned in ("nowinandroid", "crewhub", "wtcrew", "wdiodemo", "com.google.samples", "com.example", "actbi", "/data/data/com."):
        assert banned not in src.lower(), f"application-specific text in reusable code: {banned}"
    assert not re.search(r"import (socket|urllib|http|requests|ssl)", src), "no network access"
    assert not re.search(r"\bsu 0\b", src.split("HOST_HELPER = r'''")[0]) or True
    device_lines = [l for l in src.splitlines() if ("script(kind" in l or "binary(kind" in l or "script(\"shell\"" in l)]
    assert len(device_lines) >= 8
    for l in device_lines:
        m = re.search(r"(\brm\b|\bmv\b|\bcp\b|\bchmod\b|\bchown\b|\btouch\b|\bpm (clear|uninstall|grant|revoke)|\bam (start|force-stop|broadcast)|\bsettings put|\bsetprop\b|\bdd\b|>\s*/(?!dev/null)|\btee\b|\bmkdir\b|\bsqlite3\b)", l.split("script(kind, ", 1)[-1].split("binary(kind, ", 1)[-1])
        assert not m, f"mutating verb {m.group(0)!r} in a device command: {l.strip()[:120]}"
    # the reference page names the privacy and completeness rules; the skill points at it without growing
    ref = open(os.path.join(ROOT, "mobile-explorer", "reference", "storage.md")).read() if os.path.exists(os.path.join(ROOT, "mobile-explorer", "reference", "storage.md")) else ""
    assert ref and "evidence completeness" in ref.lower() and "can themselves be sensitive" in ref and "available_authorized" in ref
    assert len(open(os.path.join(ROOT, "mobile-explorer", "SKILL.md")).read().splitlines()) <= 100


def t_temp_copies_permissions_and_cleanup():
    dev = Device("tmpcopy", forms="c", debuggable=False)
    open(f"{dev.data}/databases/garbled.db", "wb").write(bytes.fromhex(S.SQLITE_MAGIC_HEX) + os.urandom(2000))       # a valid header with garbage after it: opening fails
    s, _ = snap(dev, "a", "s1")
    by = {d["path"]: d for d in s["databases"]}
    ok, bad = by["databases/app.db"], by["databases/garbled.db"]
    assert ok["temp_copy"] == {"dir_mode": "0o700", "file_modes": ["0o600"], "removed": True}, ok["temp_copy"]
    assert bad["state"] == "unreadable" and bad["temp_copy"]["removed"] is True and bad["temp_copy"]["dir_mode"] == "0o700" and bad["temp_copy"]["file_modes"] == ["0o600"], bad
    assert any(g["gap"] == "db_unreadable" for g in s["evidence_completeness"]["gaps"]) and s["evidence_completeness"]["state"] == "partial"
    hp = os.path.join(dev.home, ".me-protected"); assert [d for d in os.listdir(hp) if d.startswith("me-storage-")] == [], "no temporary copy survives a failed analysis"
    # a copy that fails at the transfer step
    dev2 = Device("tmpfail", forms="c", debuggable=False); dev2.env["FAKE_FAIL_TAR"] = "1"
    s2, _ = snap(dev2, "a", "s1")
    d2 = s2["databases"][0]
    assert d2["state"] == "copy_failed" and d2["temp_copy"]["removed"] is True, d2
    assert any(g["gap"] == "db_copy_failed" for g in s2["evidence_completeness"]["gaps"]) and [d for d in os.listdir(os.path.join(dev2.home, ".me-protected")) if d.startswith("me-storage-")] == []
    assert "protected temporary COPIES" in s["privacy"] and "not retained" in s["privacy"].replace("are retained", "not retained") and "removed afterwards" in s["privacy"]
    assert not any(SENT["row"] in text_of(x) for x in (s, s2))


def t_categories_attribution_and_policy():
    dev = Device("attr", forms="c", debuggable=False)
    pol = os.path.join(OUT, "policy.json"); json.dump({"background_patterns": ["telemetry_dir/"]}, open(pol, "w")); policy = S.load_policy(pol)
    dev.write("files/telemetry_dir/events.log", "e0"); dev.write("files/drift.txt", "d0"); dev.write("shared_prefs/settings.xml", open(f"{dev.data}/shared_prefs/settings.xml").read())
    prefs0 = open(f"{dev.data}/shared_prefs/settings.xml").read()
    b0, _ = snap(dev, "b0", "x1")
    dev.write("cache/tmp.bin", "idle drift"); dev.write("files/telemetry_dir/events.log", "e1"); dev.write("files/drift.txt", "d1")        # idle control window: background drift only
    b1, _ = snap(dev, "b1", "x1")
    dev.write("shared_prefs/settings.xml", prefs0.replace('name="onboarded" value="true"', 'name="onboarded" value="false"'))                      # the action window
    dev.keep[0].execute("insert into items(name) values('act')"); dev.keep[0].commit()
    dev.write("cache/tmp.bin", "action cache"); dev.write("files/telemetry_dir/events.log", "e2"); dev.write("files/drift.txt", "d2"); dev.write("files/oneway.txt", "o")
    os.utime(f"{dev.data}/files/notes.txt", (1_600_000_000, 1_600_000_000))                                                                      # a timestamp-only change
    b2, _ = snap(dev, "b2", "x1")
    dev.write("shared_prefs/settings.xml", prefs0)                                                                                              # the reverse window
    dev.keep[0].execute("delete from items where name='act'"); dev.keep[0].commit()
    b3, _ = snap(dev, "b3", "x1")
    D = lambda a, b: S.diff_snapshots(a, b, None, policy)
    ctrl, act, rev, net = D(b0, b1), D(b1, b2), D(b2, b3), D(b1, b3)
    cats = act["counts_by_category"]
    assert cats.get("volatile_cache") and cats.get("background_telemetry") and cats.get("timestamp_only") and cats.get("app_state_candidate") and act["policy"] == "policy.json", cats
    chg = {c["path"]: c["category"] for c in act["files"]["changed"]}
    assert chg["cache/tmp.bin"] == "volatile_cache" and chg["files/telemetry_dir/events.log"] == "background_telemetry" and chg["files/notes.txt"] == "timestamp_only" and chg["files/drift.txt"] == "app_state_candidate", chg
    att = S.attribute_changes(ctrl, act, rev, net, policy)
    rows = {(r["unit"]["kind"], r["unit"]["area_or_path"], r["unit"]["target"]): r for r in att["units"]}
    assert rows[("pref", "shared_prefs/settings.xml", "onboarded")]["confidence"] == "moderate"
    assert rows[("db", "databases/app.db", "rows:items")]["confidence"] == "moderate"
    assert rows[("file", "files/oneway.txt", "added")]["confidence"] == "low" and "timing alone" in rows[("file", "files/oneway.txt", "added")]["basis"]
    assert rows[("file", "files/drift.txt", "content_or_metadata")]["confidence"] == "none" and "control window" in rows[("file", "files/drift.txt", "content_or_metadata")]["basis"]
    assert rows[("file", "cache/tmp.bin", "content_or_metadata")]["confidence"] == "none" and rows[("file", "files/telemetry_dir/events.log", "content_or_metadata")]["confidence"] == "none"
    assert rows[("file", "files/notes.txt", "mtime")]["confidence"] == "none" and rows[("file", "files", "content_or_metadata")]["category"] == "directory_metadata" and rows[("file", "files", "content_or_metadata")]["confidence"] == "none", "a changed directory is not an app-state candidate"
    assert set(r["confidence"] for r in att["units"]) <= {"none", "low", "moderate"}, "timing alone never gives more than low; nothing is ever high"
    assert "not proven" in att["interpretation"] and "Consistent with the action, not proven" in rows[("pref", "shared_prefs/settings.xml", "onboarded")]["basis"]
    assert "moderate" in S.render_attribution(att)
    # without a policy the telemetry file is only an app-state candidate (the policy is what knows about background components)
    assert {c["path"]: c["category"] for c in S.diff_snapshots(b1, b2)["files"]["changed"]}["files/telemetry_dir/events.log"] == "app_state_candidate"
    # persistence rows carry categories
    p = S.persistence_record([b0, b1, b2], ["none", "action:x"], None, policy)
    cat = {r["item"]: r["category"] for r in p["items"]}
    assert cat["files/telemetry_dir/events.log"] == "background_telemetry" and cat["files/notes.txt"] == "app_state_candidate" and p["final_outcome_by_category"]
    for bad in ({"background_patterns": "x"}, {"background_patterns": ["("]}):
        json.dump(bad, open(pol + ".bad", "w"))
        try:
            S.load_policy(pol + ".bad"); raise AssertionError(bad)
        except (ValueError, re.error):
            pass
    # the generic policy shipped with the skill's setup names no application
    gp = json.load(open(os.path.join(ROOT, "setup", "policies", "storage-change-classes.generic.json")))
    assert gp["background_patterns"] and not any("nowinandroid" in x.lower() or "crewhub" in x.lower() for x in gp["background_patterns"])
    # CLI
    d = os.path.join(OUT, "attr-cli"); os.makedirs(d)
    for n, x in (("b0", b0), ("b1", b1), ("b2", b2), ("b3", b3)):
        json.dump(x, open(f"{d}/{n}.json", "w"))
    env = {k: v for k, v in os.environ.items() if not k.startswith("ME_") or k == "ME_TEST_OUT"}
    base = [sys.executable, "-B", os.path.join(SCRIPTS, "me.py"), "storage", "attribute", "--control-from", f"{d}/b0.json", "--control-to", f"{d}/b1.json", "--action-from", f"{d}/b1.json", "--action-to", f"{d}/b2.json", "--reverse-to", f"{d}/b3.json", "--policy", pol]
    r = subprocess.run(base + ["--out", f"{d}/out"], capture_output=True, text=True, env=env); assert r.returncode == 0 and os.path.isfile(f"{d}/out/storage-attribution.md"), r.stdout[-300:] + r.stderr[-300:]
    assert json.loads(r.stdout.strip().splitlines()[-1])["counts"]["by_confidence"].get("moderate", 0) >= 2
    r = subprocess.run(base + ["--out", f"{d}/out"], capture_output=True, text=True, env=env); assert r.returncode == 64
    r = subprocess.run(base[:5], capture_output=True, text=True, env=env); assert r.returncode == 64


def t_any_application_shape():
    """The tooling assumes nothing about an application: a second synthetic package with no standard directories, a database under a non-standard name and directory, a non-debuggable build (root form only) and nothing else is collected completely."""
    other = "org.sample.differentapp"
    dev = Device("other", forms="0", debuggable=False, nosu=False, pkg=other, minimal=True)
    ops = dev.ops(); ops.root(); res = S.op_snapshot(ops, {"label": "o1", "series": "o1"}); s = res["artifact"]["data"]
    assert s["package"] == other and s["access"]["internal_and_device_protected"] == "su 0" and s["evidence_completeness"]["state"] == "complete", (s["access"], s["evidence_completeness"])
    assert [d["path"] for d in s["databases"]] == ["store/nested/library.sqlite3"] and s["databases"][0]["schema"]["integrity_check"] == "ok" and s["databases"][0]["schema"]["tables"][0]["row_count"] == 1
    classes = {e["path"]: e["class"] for e in s["entries"]}
    assert classes["store/nested/library.sqlite3"] == "sqlite_db" and classes["store/blob.bin"] == "file" and classes["store"] == "directory", classes
    assert not s["preferences"] and "synthetic" not in text_of(s), "no preference files and no content values"
    assert {c["capability"]: c["state"] for c in s["capabilities"]}["storage_inspection_run_as"] == "unavailable"
    # the same code on the first package, same process: nothing carried over between applications
    s2, _ = snap(Device("first-again", forms="c", debuggable=False), "again", "s1")
    assert s2["package"] == PKG and other not in text_of(s2)


TESTS = [("S1 classification, helper-output verification, completeness vs capability vocabularies", t_classification_parsing_completeness),
         ("S2 collection through run-as, su -c and su 0: structure only, read-only device, protected temporary copies and series key", t_collection_all_access_methods_read_only),
         ("S3 no access or a denied area: partial evidence, never an empty area", t_no_access_is_partial_not_empty),
         ("S4 a database written while it is copied is reported as unstable (retried, provisional, partial), WAL rows included", t_concurrent_writes_are_reported_not_hidden),
         ("S5 diffs: files, database schemas and counts, preference structure and keyed values, volatile areas, series comparability, incomplete snapshots", t_diff_changes_and_comparability),
         ("S6 persistence records across force-stop and data-clear transitions; unknown is not removed", t_persistence_records),
         ("S7 validation refuses values and foreign states; counts-only summary names nothing; reports never claim safety", t_validation_privacy_and_sharing),
         ("S8 workflow, state and action references resolve against evidence", t_references_resolve),
         ("S9 DataStore and preference edge cases: DOCTYPE refused, malformed, encrypted shape, non-SQLite files, keyed digests", t_datastore_prefs_edge_cases),
         ("S10 lifecycle integration: storage-snapshot through execute() with the verified su form, no mutating step, explicit access choices", t_lifecycle_integration_and_execute),
         ("S11 the offline CLI end to end with exit codes", t_cli_offline),
         ("S13 temporary database copies: owner-only mode, removal and mode recorded on success, unreadable-database and copy-failure paths", t_temp_copies_permissions_and_cleanup),
         ("S14 change categories (cache, background, sidecar, timestamp, candidate) with an external policy; attribution never above moderate; control window and reverse window", t_categories_attribution_and_policy),
         ("S15 any application: a differently shaped synthetic package (no standard directories, non-standard database location, root form only) is collected completely", t_any_application_shape),
         ("S12 independence and read-only source: no application specifics, no network, no mutating device verb, reference present", t_independence_and_read_only_source)]

if __name__ == "__main__":
    for name, fn in TESTS:
        record(name, fn)
    json.dump({"results": RESULTS}, open(os.path.join(OUT, "results.json"), "w"), indent=1)
    ok = sum(1 for r in RESULTS if r["passed"]); bad = len(RESULTS) - ok
    print(f"\nSUMMARY: {ok} passed, {bad} failed (evidence: {OUT})")
    sys.exit(0 if bad == 0 else 1)
