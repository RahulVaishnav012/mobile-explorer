#!/usr/bin/env python3
"""Live check (not part of the offline suites): the binary upload and download route that lifecycle backup and restore use through the verified root form, exercised on a uniquely named scratch directory.

    python3 live_scratch_roundtrip.py --alias HOST_ALIAS --sdk /path/to/Sdk --serial SERIAL --out NEW_DIR

What it does: probes root with the shared bounded probe; creates ONE new directory `/data/local/tmp/me-scratch-<8 hex>-<epoch>` (refuses if it exists; never writes anywhere else, never into application data); uploads three scratch files (one with
carriage returns, NULs and an odd length; one empty) as a tar through `adb shell <root form> tar -xf -` (the restore route); compares exact lengths and sha256 on the device, and after a tar and a plain download (the backup route); records the known
pty corruption of `adb exec-out su -c` as a negative control; removes exactly the files and directories it created and verifies they are gone. Exit code 0 only if every comparison matched and the cleanup was verified. Values are random bytes."""
import argparse, hashlib, io, json, os, re, secrets, shlex, subprocess, sys, tarfile, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "mobile-explorer", "scripts"))
import me_netproxy as NP

ap = argparse.ArgumentParser()
ap.add_argument("--alias", required=True); ap.add_argument("--sdk", required=True); ap.add_argument("--serial", required=True); ap.add_argument("--out", required=True)
a = ap.parse_args()
if os.path.exists(a.out):
    sys.exit("--out must be a new directory")
os.makedirs(a.out)
ADB = f"{a.sdk}/platform-tools/adb"
RES = {"checks": [], "created": [], "removed": [], "started": time.strftime("%Y-%m-%dT%H:%M:%S%z")}


def check(name, ok, detail=""):
    RES["checks"].append({"name": name, "ok": bool(ok), "detail": detail}); print(("PASS " if ok else "FAIL ") + name + (" | " + str(detail) if detail else ""), flush=True)
    return ok


def ssh(remote, stdin=None, timeout=120):
    r = subprocess.run(["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=15", a.alias, remote], input=stdin, capture_output=True, timeout=timeout)
    return r.returncode, r.stdout, r.stderr


class Host:
    def exec(self, command, timeout_s):
        rc, out, err = ssh(command, timeout=timeout_s + 10)
        return {"exit_code": rc, "stdout": out.decode("utf-8", "replace")}


dev = NP.DeviceShell(Host(), ADB, a.serial)
rs = NP.root_status(dev)
RES["root"] = {k: rs[k] for k in ("state", "form", "detail")}
if not check("root verified by the bounded probe", rs["state"] == "ok", rs["detail"]):
    json.dump(RES, open(a.out + "/result.json", "w"), indent=1); sys.exit(1)
form = rs["form"]
ROOT = lambda cmd: NP.root_argv(dev, cmd)                                 # the exact command shapes the lifecycle code uses
adbshell = lambda devcmd: f"{ADB} -s {a.serial} shell {shlex.quote(devcmd)}"
adbexecout = lambda devcmd: f"{ADB} -s {a.serial} exec-out {shlex.quote(devcmd)}"
D = f"/data/local/tmp/me-scratch-{secrets.token_hex(4)}-{int(time.time())}"
assert re.fullmatch(r"/data/local/tmp/me-scratch-[0-9a-f]{8}-\d+", D)
UP = D + "/up"
files = {"big.bin": secrets.token_bytes(1_048_583), "crlf.bin": b"\n" * 300 + b"\r\n" * 300 + b"\x00\x1a\xff\r" * 50 + b"end\r", "empty.bin": b""}
sha = lambda b: hashlib.sha256(b).hexdigest()
try:
    # 1. the directory must not exist; create it as the shell user, plain mkdir (no -p)
    rc, out, _ = ssh(adbshell(f"[ -e {D} ] && echo EXISTS || echo FREE"))
    if not check("scratch directory name is unused", b"FREE" in out, D):
        raise SystemExit(1)
    rc, out, err = ssh(adbshell(f"mkdir {D}")); RES["created"].append(D)
    check("scratch directory created", rc == 0, err.decode()[:80])
    rc, out, err = ssh(adbshell(ROOT(f"mkdir {UP}"))); RES["created"].append(UP)
    check("isolated sub-directory created (as root, the identity restore uses)", rc == 0, err.decode()[:80])
    # 2. restore route: tar upload through `adb shell <root form> tar -xf -`
    bio = io.BytesIO()
    with tarfile.open(fileobj=bio, mode="w") as tf:
        for n, b in files.items():
            ti = tarfile.TarInfo(n); ti.size = len(b); ti.mode = 0o600; tf.addfile(ti, io.BytesIO(b))
    tar_bytes = bio.getvalue()
    rc, out, err = ssh(adbshell(ROOT(f"tar -xf - -C {UP}")), stdin=tar_bytes); RES["created"] += [f"{UP}/{n}" for n in files]
    check("tar upload (restore route) exit code 0", rc == 0, err.decode()[:100])
    for n, b in files.items():
        rc, out, _ = ssh(adbshell(ROOT(f"sha256sum {UP}/{n}")))
        rc2, sz, _ = ssh(adbshell(ROOT(f"stat -c %s {UP}/{n}")))
        dsha, dsz = out.decode().split()[0] if out.strip() else None, int(sz.decode().strip() or -1)
        check(f"upload {n}: device length {dsz} == local {len(b)} and sha256 equal", dsz == len(b) and dsha == sha(b), f"local {sha(b)[:12]} device {str(dsha)[:12]}")
    # 3. backup route: tar download through `adb shell <root form> tar -cf -`
    names = " ".join(files)
    rc, tarout, err = ssh(adbshell(ROOT(f"tar -cf - -C {UP} {names}")))
    rc2, cnt, _ = ssh(adbshell(ROOT(f"sh -c 'tar -cf - -C {UP} {names} | wc -c'")))
    check("tar download stream length equals the device-side stream length", len(tarout) == int(cnt.decode().strip() or -1), f"host {len(tarout)} device {cnt.decode().strip()}")
    try:
        with tarfile.open(fileobj=io.BytesIO(tarout)) as tf:
            got = {m.name: tf.extractfile(m).read() for m in tf.getmembers() if m.isreg()}
        check("tar download members equal the originals (length and sha256)", got == files, {n: (len(v), sha(v)[:8]) for n, v in got.items()})
    except tarfile.TarError as e:
        check("tar download is readable", False, str(e)[:80])
    # 4. plain download through adb shell
    for n, b in files.items():
        rc, out, _ = ssh(adbshell(ROOT(f"cat {UP}/{n}")))
        check(f"plain download {n}: length and sha256 equal", out == b, f"{len(out)} vs {len(b)}")
    # 5. negative control: the known pty corruption of exec-out with su -c (documented, not a failure of the route)
    rc, out, _ = ssh(adbexecout(ROOT(f"cat {UP}/crlf.bin")))
    RES["negative_control_exec_out_su_c"] = {"form": form, "length": len(out), "expected": len(files["crlf.bin"]), "equal": out == files["crlf.bin"]}
    print("INFO exec-out negative control (form %s): %d bytes vs %d, equal=%s" % (form, len(out), len(files["crlf.bin"]), out == files["crlf.bin"]), flush=True)
finally:
    # cleanup: exactly what was created, nothing else
    for n in files:
        p = f"{UP}/{n}"
        if p in RES["created"]:
            rc, _, _ = ssh(adbshell(ROOT(f"rm -f {p}"))); RES["removed"].append(p)
    for p in (UP, D):
        if p in RES["created"] and re.fullmatch(r"/data/local/tmp/me-scratch-[0-9a-f]{8}-\d+(/up)?", p):
            rc, _, _ = ssh(adbshell(ROOT(f"rmdir {p}"))); RES["removed"].append(p)
    rc, out, _ = ssh(adbshell(f"[ -e {D} ] && echo STILL || echo GONE; ls /data/local/tmp | grep -c '^me-scratch-' "))
    check("everything created was removed (directory gone, no me-scratch-* left)", b"GONE" in out and out.decode().split()[-1] == "0", out.decode().replace("\n", " ")[:80])
    RES["finished"] = time.strftime("%Y-%m-%dT%H:%M:%S%z"); RES["scratch_dir"] = D
    RES["all_ok"] = all(c["ok"] for c in RES["checks"])
    json.dump(RES, open(a.out + "/result.json", "w"), indent=1)
    print(f"{sum(c['ok'] for c in RES['checks'])} of {len(RES['checks'])} checks passed")
sys.exit(0 if RES["all_ok"] else 1)
