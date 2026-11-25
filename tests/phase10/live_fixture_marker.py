#!/usr/bin/env python3
"""Live helper (not part of the offline suites) for a data-clear and restore validation on a DISPOSABLE fixture app: creates, verifies and removes ONE synthetic marker file and ONE small SQLite database inside the fixture's own data directory.

    python3 live_fixture_marker.py --alias HOST --sdk SDK --serial SER --package PKG --state FILE.json create
    python3 live_fixture_marker.py ... verify  [--expect present|absent]
    python3 live_fixture_marker.py ... remove

create  : refuses unless root is verified (shared bounded probe), the package is installed, its app process is NOT running, the data directory exists, and neither target name exists. Builds the files on the host in an owner-only temporary directory
          (synthetic values only), records the expected sha256, schema, row count and integrity check, uploads them as a tar through `adb shell <root form> tar -xf -` with the app's uid and gid and mode 0600 (nothing else is in the tar), then reads back
          length, sha256, owner, mode and SELinux label from the device; if the label differs from the data directory's, `restorecon` runs on those two files only and the result is recorded. Writes the expectations to --state (a NEW file).
verify  : compares the device with the recorded expectations (hashes, owner, mode, label, uid of the package, that /data/data and /data/user/0 are the same directory) and downloads the database through `adb shell` to check its integrity, schema and row count.
remove  : removes exactly the two recorded files and their SQLite sidecars (-journal, -wal, -shm) with `rm -f`; never removes anything else, never clears data.
All names carry the unique id from the state file and are validated against a strict pattern before use. Exit code 0 only if everything asked for was true."""
import argparse, hashlib, io, json, os, re, secrets, shlex, sqlite3, subprocess, sys, tarfile, tempfile, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "mobile-explorer", "scripts"))
import me_netproxy as NP

ap = argparse.ArgumentParser()
ap.add_argument("--alias", required=True); ap.add_argument("--sdk", required=True); ap.add_argument("--serial", required=True); ap.add_argument("--package", required=True); ap.add_argument("--state", required=True)
ap.add_argument("mode", choices=("create", "verify", "remove", "rerecord", "relabel")); ap.add_argument("--out", help="rerecord: a NEW state file"); ap.add_argument("--expect", choices=("present", "absent"), default="present")
a = ap.parse_args()
if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*(\.[A-Za-z][A-Za-z0-9_]*)+", a.package) or not re.fullmatch(r"[A-Za-z0-9._:-]{1,64}", a.serial):
    sys.exit("invalid package or serial")
ADB = f"{a.sdk}/platform-tools/adb"
DATA = f"/data/data/{a.package}"
OUTR = {"checks": []}


def check(name, ok, detail=""):
    OUTR["checks"].append({"name": name, "ok": bool(ok), "detail": detail}); print(("PASS " if ok else "FAIL ") + name + (" | " + str(detail) if detail else ""), flush=True); return bool(ok)


def ssh(remote, stdin=None, timeout=120):
    r = subprocess.run(["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=15", a.alias, remote], input=stdin, capture_output=True, timeout=timeout)
    return r.returncode, r.stdout, r.stderr


class Host:
    def exec(self, command, timeout_s):
        rc, out, err = ssh(command, timeout=timeout_s + 10)
        return {"exit_code": rc, "stdout": out.decode("utf-8", "replace")}


dev = NP.DeviceShell(Host(), ADB, a.serial)
rs = NP.root_status(dev)
if not check("root verified by the bounded probe", rs["state"] == "ok", rs["detail"]):
    sys.exit(1)
adbshell = lambda cmd: f"{ADB} -s {a.serial} shell {shlex.quote(cmd)}"
ROOT = lambda cmd: NP.root_argv(dev, cmd)
rootsh = lambda line, stdin=None: ssh(f"{ADB} -s {a.serial} shell {shlex.quote(NP.root_script_command(dev))}", stdin=(line + "\n").encode())   # one command line to a stdin-fed root sh
sha = lambda b: hashlib.sha256(b).hexdigest()


def facts(path):
    rc, out, _ = rootsh(f"stat -c '%F|%s|%u|%g|%a|%C' {shlex.quote(path)} 2>/dev/null")
    line = out.decode().strip()
    if "|" not in line:
        return None
    t, size, uid, gid, mode, ctx = (line.split("|") + [""])[:6]
    return {"type": t, "size": int(size), "uid": int(uid), "gid": int(gid), "mode": mode, "ctx": ctx.strip()}


def devsha(path):
    rc, out, _ = rootsh(f"sha256sum {shlex.quote(path)} 2>/dev/null")
    return out.decode().split()[0] if out.strip() else None


def app_facts():
    rc, out, _ = ssh(adbshell(f"pidof {a.package}; echo rc=$?"))
    running = not out.decode().strip().endswith("rc=1")
    rc, o2, _ = rootsh(f"stat -c '%u' {DATA}"); uid = int(o2.decode().strip() or -1)
    rc, o3, _ = rootsh(f"stat -c '%i' {DATA}; stat -c '%i' /data/user/0/{a.package}"); inodes = o3.decode().split()
    rc, o4, _ = ssh(adbshell("am get-current-user"))
    return {"running": running, "uid": uid, "data_dir_inode": inodes[:1], "same_dir_as_user0_path": len(inodes) == 2 and inodes[0] == inodes[1], "current_user": o4.decode().strip()}


def db_report(raw):
    d = tempfile.mkdtemp(prefix="me-c1-db-"); os.chmod(d, 0o700)
    try:
        p = os.path.join(d, "x.db"); open(p, "wb").write(raw)
        con = sqlite3.connect(p); con.execute("PRAGMA query_only=ON")
        tables = {t: [(c[1], c[2], bool(c[3]), bool(c[5])) for c in con.execute(f'PRAGMA table_info("{t}")')] for (t,) in con.execute("select name from sqlite_master where type='table' order by name")}
        rows = {t: con.execute(f'select count(*) from "{t}"').fetchone()[0] for t in tables}
        rep = {"integrity_check": con.execute("PRAGMA integrity_check").fetchone()[0], "tables": tables, "row_counts": rows, "user_version": con.execute("PRAGMA user_version").fetchone()[0]}
        con.close(); return rep
    finally:
        for f in os.listdir(d):
            os.remove(os.path.join(d, f))
        os.rmdir(d)


if a.mode == "create":
    if os.path.exists(a.state):
        sys.exit("--state must be a new file")
    af = app_facts()
    check("the fixture app process is not running", not af["running"], af)
    check("data directory exists, user 0, same directory as /data/user/0", af["uid"] > 10000 and af["same_dir_as_user0_path"] and af["current_user"] == "0", af)
    if not all(c["ok"] for c in OUTR["checks"]):
        sys.exit(1)
    uid = af["uid"]; uid_s = secrets.token_hex(4)
    txt_name, db_name = f"me-c1-{uid_s}.txt", f"me-c1-{uid_s}.db"
    for n in (txt_name, db_name, db_name + "-journal", db_name + "-wal", db_name + "-shm"):
        rc, out, _ = rootsh(f"[ -e {DATA}/{n} ] && echo EXISTS || echo FREE")
        if not check(f"target name is unused: {n}", b"FREE" in out):
            sys.exit(1)
    dirfacts = facts(DATA)
    if not check("the data directory's SELinux label could be read (non-empty)", bool(dirfacts and dirfacts["ctx"].startswith("u:object_r:")), dirfacts):
        sys.exit(1)
    txt = (f"ME C1 synthetic marker {uid_s}\n" + "".join(f"line {i}: synthetic value {secrets.token_hex(6)}\n" for i in range(5)) + "carriage\r\nreturn\x00nul\x1aend").encode()
    tmp = tempfile.mkdtemp(prefix="me-c1-build-"); os.chmod(tmp, 0o700)
    try:
        p = os.path.join(tmp, db_name); con = sqlite3.connect(p); con.execute("PRAGMA journal_mode=DELETE")
        con.execute("create table marker_rows(id integer primary key, tag text not null, n integer)"); con.execute("create index idx_marker_tag on marker_rows(tag)")
        con.executemany("insert into marker_rows(tag, n) values(?,?)", [(f"synthetic-{uid_s}-{i}", i * 7) for i in range(5)]); con.commit(); con.close()
        dbraw = open(p, "rb").read()
        exp_db = db_report(dbraw)
        check("host-built database is valid (integrity_check ok, 1 table, 5 rows)", exp_db["integrity_check"] == "ok" and exp_db["row_counts"] == {"marker_rows": 5}, exp_db["row_counts"])
        bio = io.BytesIO()
        with tarfile.open(fileobj=bio, mode="w") as tf:
            for n, b in ((txt_name, txt), (db_name, dbraw)):
                ti = tarfile.TarInfo(n); ti.size = len(b); ti.mode = 0o600; ti.uid = ti.gid = uid; ti.uname = ti.gname = ""; tf.addfile(ti, io.BytesIO(b))
        rc, out, err = ssh(adbshell(ROOT(f"tar -xf - -C {DATA}")), stdin=bio.getvalue())
        check("upload through the restore route (adb shell, root form, tar -xf -) exit 0", rc == 0, err.decode()[:100])
    finally:
        for f in os.listdir(tmp):
            os.remove(os.path.join(tmp, f))
        os.rmdir(tmp)
    exp = {"unique_id": uid_s, "package": a.package, "created": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "uid": uid, "data_dir": DATA, "data_dir_facts": dirfacts,
           "files": {txt_name: {"sha256": sha(txt), "size": len(txt)}, db_name: {"sha256": sha(dbraw), "size": len(dbraw)}}, "database": {"name": db_name, "expected": exp_db}, "marker": txt_name,
           "synthetic_only": True, "label_fix": []}
    for n in (txt_name, db_name):
        f = facts(f"{DATA}/{n}")
        if f and f["ctx"] != dirfacts["ctx"]:
            rc, _, _ = rootsh(f"restorecon {DATA}/{n}"); exp["label_fix"].append({"file": n, "was": f["ctx"], "restorecon_rc": rc}); f = facts(f"{DATA}/{n}")
        exp["files"][n].update(device=f, device_sha256=devsha(f"{DATA}/{n}"))
        e = exp["files"][n]
        check(f"{n}: device sha256 and length equal the host values", e["device_sha256"] == e["sha256"] and f and f["size"] == e["size"])
        check(f"{n}: owner {uid}:{uid}, mode 600, label equals the data directory's", f and f["uid"] == uid and f["gid"] == uid and f["mode"] == "600" and f["ctx"] == dirfacts["ctx"], f)
    open(a.state, "w").write(json.dumps(exp, indent=1))
    ok = all(c["ok"] for c in OUTR["checks"]); print("created" if ok else "created with failures"); sys.exit(0 if ok else 1)

exp = json.load(open(a.state))
uid_s = exp["unique_id"]
assert re.fullmatch(r"[0-9a-f]{8}", uid_s) and exp["package"] == a.package
txt_name, db_name = f"me-c1-{uid_s}.txt", f"me-c1-{uid_s}.db"
names = [txt_name, db_name]
sidecars = [db_name + s for s in ("-journal", "-wal", "-shm")]
if a.mode == "relabel":
    dirf = facts(DATA)
    if not check("data directory label readable", bool(dirf and dirf["ctx"].startswith("u:object_r:")), dirf):
        sys.exit(1)
    for n in names:
        before = facts(f"{DATA}/{n}")
        rootsh(f"restorecon {DATA}/{n}")
        now = facts(f"{DATA}/{n}"); how = "restorecon"
        if now["ctx"] != dirf["ctx"]:
            rootsh(f"chcon {dirf['ctx']} {DATA}/{n}"); now = facts(f"{DATA}/{n}"); how = "chcon to the directory's label"
        check(f"{n}: label was '{before['ctx']}', now equals the directory's ({how})", now["ctx"] == dirf["ctx"], now)
    print(json.dumps({"mode": a.mode, "all_ok": all(c["ok"] for c in OUTR["checks"])})); sys.exit(0 if all(c["ok"] for c in OUTR["checks"]) else 1)
if a.mode == "rerecord":
    if not a.out or os.path.exists(a.out):
        sys.exit("--out must be a new file")
    new = json.loads(json.dumps(exp)); new["rerecorded"] = {"at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "reason": "the first state file recorded an empty SELinux label (parser defect); owner, mode, hashes and sizes are re-read and the files' sha256 must still equal the host values"}
    dirf = facts(DATA); new["data_dir_facts"] = dirf
    check("data directory label readable", bool(dirf and dirf["ctx"].startswith("u:object_r:")), dirf)
    for n in names:
        f = facts(f"{DATA}/{n}"); d = devsha(f"{DATA}/{n}")
        check(f"{n}: sha256 still equals the host value and the label equals the directory's", f is not None and d == exp["files"][n]["sha256"] and f["ctx"] == dirf["ctx"] and f["ctx"] != "", f)
        new["files"][n]["device"] = f; new["files"][n]["device_sha256"] = d
    if all(c["ok"] for c in OUTR["checks"]):
        open(a.out, "w").write(json.dumps(new, indent=1))
    print(json.dumps({"mode": a.mode, "all_ok": all(c["ok"] for c in OUTR["checks"])})); sys.exit(0 if all(c["ok"] for c in OUTR["checks"]) else 1)
if a.mode == "verify":
    af = app_facts()
    check("same package and user: uid unchanged, user 0, /data/data and /data/user/0 are one directory", af["uid"] == exp["uid"] and af["current_user"] == "0" and af["same_dir_as_user0_path"], af)
    for n in names:
        f = facts(f"{DATA}/{n}")
        if a.expect == "absent":
            check(f"{n}: absent", f is None)
            continue
        e = exp["files"][n]
        check(f"{n}: present with the recorded length and sha256", f is not None and f["size"] == e["size"] and devsha(f"{DATA}/{n}") == e["sha256"], f)
        check(f"{n}: owner, group, mode and SELinux label as recorded", f is not None and (f["uid"], f["gid"], f["mode"], f["ctx"]) == (e["device"]["uid"], e["device"]["gid"], e["device"]["mode"], e["device"]["ctx"]), {"now": f, "recorded": e["device"]})
    if a.expect == "present":
        rc, raw, _ = ssh(adbshell(ROOT(f"cat {DATA}/{db_name}")))
        rep = db_report(raw)
        check("database after transfer: integrity_check ok, same tables and row counts as recorded", rep["integrity_check"] == "ok" and rep["row_counts"] == exp["database"]["expected"]["row_counts"] and
              {t: [list(c) for c in cols] for t, cols in rep["tables"].items()} == {t: [list(c) for c in cols] for t, cols in exp["database"]["expected"]["tables"].items()}, rep["row_counts"])
elif a.mode == "remove":
    for n in names + sidecars:
        assert re.fullmatch(r"me-c1-[0-9a-f]{8}\.(txt|db(-journal|-wal|-shm)?)", n)
        rc, _, _ = rootsh(f"rm -f {DATA}/{n}")
    for n in names + sidecars:
        check(f"{n}: gone", facts(f"{DATA}/{n}") is None)
OUTR["all_ok"] = all(c["ok"] for c in OUTR["checks"])
print(json.dumps({"mode": a.mode, "expect": a.expect, "all_ok": OUTR["all_ok"]}))
sys.exit(0 if OUTR["all_ok"] else 1)
