#!/usr/bin/env python3
"""Phase 2 live validation driver (test tool; NOT part of the skill). Runs the authorized lifecycle sequence on the designated test app
through the permanent `me.py` commands and checks real state after every step. It stops at the first unexpected result.

Stage A is non-destructive. Stage B clears data and uninstalls/reinstalls (reset and clean reinstall now also need --acknowledge-recovery-limits; this driver passes it): it refuses to start unless stage A recorded a verified
backup and a verified reinstallable APK set, and every destructive command is given that backup.

Usage (host reachable, ssh-agent key loaded, env from env.sh):
    python3 -B tests/phase2/live_sequence.py <evidence-dir> A      # non-destructive
    python3 -B tests/phase2/live_sequence.py <evidence-dir> B      # destructive, only after A
"""
import sys
sys.dont_write_bytecode = True
import hashlib, json, os, re, shlex, signal, subprocess, time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ME = os.path.join(ROOT, "mobile-explorer", "scripts", "me.py")
RUNNER = os.path.join(ROOT, "mobile-explorer", "scripts", "me_runner.py")
sys.path.insert(0, os.path.join(ROOT, "mobile-explorer", "scripts"))
sys.path.insert(0, os.path.join(ROOT, "tests", "phase1"))
import me_runner, live_safety as LS                                                         # noqa: E402

PKG = os.environ.get("ME_TARGET_PACKAGE", "b3nac.injuredandroid")
SER, HOST, SDK = os.environ["ME_DEVICE_SERIAL"], os.environ["ME_SSH_ALIAS"], os.environ["ME_ANDROID_SDK_ROOT"]
EV, STAGE = os.path.abspath(sys.argv[1]), sys.argv[2]
LIVE = os.path.join(EV, "04-live"); RUNS = os.path.join(EV, "lifecycle-runs"); STATE = os.path.join(LIVE, "state.json")
os.makedirs(LIVE, exist_ok=True)
OLD_BACKUP = "/home/kali/me-engines/backup/injuredandroid-data-before-clear.tar"
LOG, N = [], [0]


def host_ip():
    out = subprocess.run(["ssh", "-G", HOST], capture_output=True, text=True).stdout
    return next((l.split()[1] for l in out.splitlines() if l.startswith("hostname ")), HOST)


def wait_link(max_wait=420, clean_bursts=2):
    """Wait for a healthy Wi-Fi link (this test host's link alternates between 0% and 80% loss). Does not change anything; it only
    delays a command until the link has answered cleanly, and gives up (fail-closed) after max_wait seconds."""
    ip, t0, good = host_ip(), time.time(), 0
    while time.time() - t0 < max_wait:
        r = subprocess.run(["ping", "-c", "8", "-i", "0.25", "-W", "2", ip], capture_output=True, text=True)
        good = good + 1 if " 0% packet loss" in r.stdout else 0
        if good >= clean_bursts:
            return round(time.time() - t0, 1)
        time.sleep(3)
    raise SystemExit(f"host link not healthy for {max_wait}s; stopping before the next command")


def ssh(cmd, timeout=60):
    p = subprocess.run(["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=10", HOST, cmd], capture_output=True, text=True, timeout=timeout)
    return p.returncode, p.stdout.strip()


def state():
    return json.load(open(STATE)) if os.path.exists(STATE) else {}


def save(**kw):
    s = state(); s.update(kw); json.dump(s, open(STATE, "w"), indent=1)


IDEMPOTENT_STEPS = {"force_stop", "am_start", "backup_tar"}      # repeating these cannot change the device twice in a harmful way


def safe_to_retry(body):
    """A failed command may be re-run automatically only if the link dropped before it changed anything beyond idempotent steps.
    A destructive or non-idempotent step that started (or whose record is missing while an operation was in progress) is never retried."""
    if body.get("status") not in ("runner_error", "runner_unavailable", "failed"):
        return False
    of = body.get("operation_file")
    if not of or not os.path.exists(of):
        return body.get("status") in ("runner_error", "runner_unavailable")        # failed before the operation started (for example at the lock)
    try:
        steps = json.load(open(of)).get("steps", [])
    except ValueError:
        return False
    return all(st["step"] in IDEMPOTENT_STEPS for st in steps if st.get("mutating") and st.get("status") != "skipped") and (body.get("error") or {}).get("code") in ("runner_unavailable", None)


def me(op, *args, expect_exit=0, expect_status=None, timeout=900, label=None, check_clean=True, max_attempts=4):
    N[0] += 1
    name = f"{N[0]:02d}-{label or op}"
    argv = [sys.executable, "-B", ME, "--runs-dir", RUNS, op, "--package", PKG] + list(args)
    attempts = []
    for attempt in range(1, max_attempts + 1):
        waited = wait_link()
        t0 = time.time()
        p = subprocess.run(argv, capture_output=True, text=True, timeout=timeout)
        suffix = "" if attempt == 1 else f".attempt{attempt}"
        open(os.path.join(LIVE, name + suffix + ".stdout.json"), "w").write(p.stdout); open(os.path.join(LIVE, name + suffix + ".stderr.txt"), "w").write(p.stderr)
        try:
            body = json.loads(p.stdout.strip().splitlines()[-1])
        except (ValueError, IndexError):
            body = {"unparseable": p.stdout[-300:]}
        attempts.append({"attempt": attempt, "exit": p.returncode, "status": body.get("status"), "run_dir": body.get("run_dir"), "link_wait_s": waited, "seconds": round(time.time() - t0, 1)})
        if p.returncode == 69 and attempt < max_attempts and safe_to_retry(body):
            print(f"{name}: attempt {attempt} hit a link failure before any harmful step; retrying", flush=True)
            time.sleep(10)
            continue
        break
    entry = {"step": name, "command": " ".join(shlex.quote(a) for a in argv[3:]), "exit": p.returncode, "status": body.get("status"), "attempts": attempts,
             "checks_total": (body.get("checks") or {}).get("total"), "checks_failed": (body.get("checks") or {}).get("failed"), "run_dir": body.get("run_dir")}
    LOG.append(entry); json.dump(LOG, open(os.path.join(LIVE, f"steps-stage{STAGE}.json"), "w"), indent=1)
    print(f"{name}: exit={p.returncode} status={body.get('status')} checks={entry['checks_total']} failed={entry['checks_failed']} attempts={len(attempts)}", flush=True)
    if p.returncode != expect_exit or (expect_status and body.get("status") != expect_status) or (check_clean and expect_exit == 0 and entry["checks_failed"]):
        raise SystemExit(f"UNEXPECTED at {name}: expected exit {expect_exit}/{expect_status}, got {p.returncode}/{body.get('status')} failed={entry['checks_failed']} error={body.get('error')}")
    return body


def op_state(body, key="post_state"):
    return body.get(key) or {}


def preflight(allow_foreground_package=True):
    last = None
    for attempt in range(1, 7):
        wait_link()
        p = subprocess.run([sys.executable, "-B", os.path.join(ROOT, "runs/phase1-2026-10-19/validation-064613-fe341e/diagnostics/preflight.py")], capture_output=True, text=True, env=os.environ)
        try:
            d = json.loads(p.stdout)
        except ValueError:
            d = {"ok": False, "blockers": ["preflight produced no result"], "kv": {}}
        open(os.path.join(LIVE, f"preflight-{STAGE}-{int(time.time())}.json"), "w").write(p.stdout)
        if d["ok"]:
            return d
        last = d
        if d.get("kv", {}).get("devices_ready") is not None and d["kv"].get("devices_ready") != "" or any("lock" in b or "run-owned" in b or "foreign" in b for b in d["blockers"]):
            break                                    # a real blocker, not a failed probe: do not retry it away
        time.sleep(10)
    raise SystemExit(f"preflight blocked: {last['blockers']}")


def old_backup_hash():
    rc, out = ssh(f"sha256sum {OLD_BACKUP} | cut -d' ' -f1; ls -l {OLD_BACKUP} | awk '{{print $5}}'")
    return out.split()


def fetch_backup(dir_remote, tag):
    dest = os.path.join(EV, "backups", tag); os.makedirs(dest, exist_ok=True)
    subprocess.run(["scp", "-q", "-o", "BatchMode=yes", "-r", f"{HOST}:{dir_remote}/.", dest], check=True, timeout=120)
    local_sha = hashlib.sha256(open(os.path.join(dest, f"{PKG}.tar"), "rb").read()).hexdigest()
    return dest, local_sha


def host_path(p):
    return p


def stage_a():
    preflight()
    s = state()
    save(old_backup_before=old_backup_hash())
    apk_set = s["apk_set_dir"]
    st0 = me("status", label="status-initial")
    pre = op_state(st0, "pre_state")
    assert pre["installed"] and pre["version_code"] == 17, pre
    save(initial_state=pre)
    # dry run changes nothing
    me("install", "--apk-set", apk_set, "--mode", "replace", "--authorize", f"install:{PKG}", "--dry-run", expect_status="dry_run", label="install-dryrun")
    after_dry = op_state(me("status", label="status-after-dryrun"), "pre_state")
    assert after_dry["first_install"] == pre["first_install"] and after_dry["version_code"] == pre["version_code"], "dry run changed the app"
    # install replace of the SAME apk set: proves it is reinstallable, keeps data
    inst = me("install", "--apk-set", apk_set, "--mode", "replace", "--authorize", f"install:{PKG}", label="install-replace")
    ip = op_state(inst)
    assert ip["installed"] and ip["version_code"] == 17 and ip["uid"] == pre["uid"], ip
    # launch / stop / restart x3
    for i in range(1, 4):
        a = me("launch", "--authorize", f"launch:{PKG}", label=f"launch-{i}")
        assert op_state(a)["foreground"].startswith(PKG + "/") and op_state(a)["pids"]
        b = me("stop", "--authorize", f"stop:{PKG}", label=f"stop-{i}")
        assert op_state(b)["pids"] == [] and not (op_state(b)["foreground"] or "").startswith(PKG)
        c = me("restart", "--authorize", f"restart:{PKG}", label=f"restart-{i}")
        assert op_state(c)["pids"] and op_state(c)["foreground"].startswith(PKG + "/")
        me("stop", "--authorize", f"stop:{PKG}", label=f"stop-after-restart-{i}")
    # fresh backup of the data, verify, fetch a second copy to the dev VM
    bk = me("backup", "--authorize", f"backup:{PKG}", label="backup")
    r = bk["result"]; manifest, bdir = r["manifest"], r["dir"]
    ver = me("backup", "--verify", manifest, label="backup-verify")
    dest, local_sha = fetch_backup(bdir, "backup-1")
    assert local_sha == r["tar_sha256"], "the dev-VM copy of the backup differs from the host copy"
    save(backup_manifest=manifest, backup_dir=bdir, backup_sha256=r["tar_sha256"], backup_inventory_digest=r["inventory_digest"], backup_local=dest, apk_set_dir=apk_set,
         stage_a_done=True)
    # refusals on the live host (nothing may change)
    st_before = op_state(me("status", label="status-before-refusals"), "pre_state")
    me("stop", "--authorize", f"explore:{PKG}", expect_exit=64, label="refuse-wrong-authorization", check_clean=False)
    me("stop", "--authorize", "stop:com.example.other", expect_exit=64, label="refuse-token-for-other-package", check_clean=False)
    r1 = subprocess.run([sys.executable, "-B", ME, "--runs-dir", RUNS, "stop", "--package", "com.android.settings", "--authorize", "stop:com.android.settings"], capture_output=True, text=True)
    open(os.path.join(LIVE, "refuse-protected-package.stdout.json"), "w").write(r1.stdout); assert r1.returncode == 64 and "protected_package" in r1.stdout, r1.stdout
    me_ = subprocess.run([sys.executable, "-B", ME, "--runs-dir", RUNS, "stop", "--package", "com.example.notinstalled", "--authorize", "stop:com.example.notinstalled"], capture_output=True, text=True)
    open(os.path.join(LIVE, "refuse-not-installed.stdout.json"), "w").write(me_.stdout); assert me_.returncode == 64 and "not_installed" in me_.stdout, me_.stdout
    wrong = subprocess.run([sys.executable, "-B", ME, "--runs-dir", RUNS, "install", "--package", "com.example.notinstalled", "--authorize", "install:com.example.notinstalled", "--apk-set", apk_set, "--mode", "fresh"],
                           capture_output=True, text=True)
    open(os.path.join(LIVE, "refuse-wrong-package-apk.stdout.json"), "w").write(wrong.stdout); assert wrong.returncode == 64 and "package_mismatch" in wrong.stdout, wrong.stdout
    # corrupt APK set (a truncated copy made by this test in its own run-owned host dir): refused before any install
    rid = me_runner.new_run_id()
    rc, _ = ssh(f"D=$HOME/.me-runs/{rid}/lifecycle/apk-corrupt; mkdir -p $D && head -c 100000 {apk_set}/base.apk > $D/base.apk && echo $D")
    corrupt = f"/home/kali/.me-runs/{rid}/lifecycle/apk-corrupt"
    bad = subprocess.run([sys.executable, "-B", ME, "--runs-dir", RUNS, "install", "--package", PKG, "--authorize", f"install:{PKG}", "--apk-set", corrupt, "--mode", "replace"], capture_output=True, text=True)
    open(os.path.join(LIVE, "refuse-corrupt-apk.stdout.json"), "w").write(bad.stdout); assert bad.returncode == 64 and "apk_set_invalid" in bad.stdout, bad.stdout
    # busy device: a runner-held lock must make `stop` refuse (exit 75) without touching the holder or the app
    marker = f"6{int(time.time()) % 90 + 10}.{int(time.time() * 1000) % 900000 + 100000}"
    holder = subprocess.Popen([sys.executable, "-B", RUNNER, "run", "--timeout", "120", "--lock-serial", SER, "--engine", "appium", "--", f"sleep {marker}"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    holder_id = None
    try:
        for _ in range(60):
            rc, meta = ssh(f'cat "$HOME/.me-locks/{SER}/meta" 2>/dev/null')
            if meta.split()[:1] and LS.RUN_ID_RE.match(meta.split()[0]):
                holder_id = meta.split()[0]; break
            time.sleep(1)
        assert holder_id, "the lock holder never took the lock"
        me("stop", "--authorize", f"stop:{PKG}", expect_exit=75, expect_status="device_busy", label="refuse-busy-device", check_clean=False)
        rc, meta2 = ssh(f'cat "$HOME/.me-locks/{SER}/meta"')
        assert meta2.split()[0] == holder_id, "the holder's lock changed"
        rc, alive = ssh(f"pgrep -fc '^sleep {marker.replace('.', '[.]')}$' || true"); assert alive.strip() == "1", "holder command disturbed"
    finally:
        if holder.poll() is None:
            holder.send_signal(signal.SIGTERM)
            try: holder.communicate(timeout=60)
            except subprocess.TimeoutExpired: holder.kill(); holder.communicate()
        if holder_id:
            rc, meta = ssh(f'cat "$HOME/.me-locks/{SER}/meta" 2>/dev/null')
            if meta.split()[:1] == [holder_id]:
                LS.emergency_cleanup(HOST, holder_id, SER, me_runner._quick)
    st_after = op_state(me("status", label="status-after-refusals"), "pre_state")
    for k in ("installed", "version_code", "uid", "first_install", "last_update", "data_dir_present", "keystore_entries_for_uid"):
        assert st_before[k] == st_after[k], f"refusals changed {k}: {st_before[k]} -> {st_after[k]}"
    assert st_after["pids"] == [] , "the app should still be stopped"
    save(old_backup_after_A=old_backup_hash())
    assert state()["old_backup_after_A"] == state()["old_backup_before"], "the OLD backup changed"
    print("STAGE A COMPLETE")


def stage_b():
    s = state()
    assert s.get("stage_a_done") and s.get("backup_manifest") and s.get("apk_set_dir"), "stage A (verified backup and reinstallable APK set) is required first"
    preflight()
    manifest, apk_set = s["backup_manifest"], s["apk_set_dir"]
    me("backup", "--verify", manifest, label="backup-reverify-before-destructive")
    pre = op_state(me("status", label="status-before-destructive"), "pre_state")
    save(pre_destructive_state=pre)
    # 1) reset (clear data) then restore, twice
    for i in (1, 2):
        rs = me("reset", "--backup", manifest, "--authorize", f"reset:{PKG}", "--acknowledge-recovery-limits", f"reset:{PKG}", label=f"reset-{i}")
        save(**{f"reset_{i}_result": rs["result"]})
        re_ = me("restore", "--backup", manifest, "--authorize", f"restore:{PKG}", label=f"restore-{i}")
        assert re_["result"]["differences"] == [], re_["result"]["differences"]
    # independent proof of restoration: a new archive of the restored data has the same inventory digest as the original backup
    chk = me("backup", "--authorize", f"backup:{PKG}", label="backup-after-restore-1")
    assert chk["result"]["inventory_digest"] == s["backup_inventory_digest"], "restored data differs from the original backup (inventory digest)"
    fetch_backup(chk["result"]["dir"], "backup-2-after-restore-1")
    # 2) clean reinstall (uninstall + install), then restore again
    ri = me("reinstall", "--mode", "clean", "--apk-set", apk_set, "--backup", manifest, "--authorize", f"reinstall:{PKG}", "--acknowledge-recovery-limits", f"reinstall-clean:{PKG}", label="reinstall-clean")
    save(reinstall_result=ri["result"])
    assert ri["result"]["mode_performed"] == "clean" and ri["result"]["data_preserved"] is False
    rr = me("restore", "--backup", manifest, "--authorize", f"restore:{PKG}", label="restore-after-reinstall")
    assert rr["result"]["differences"] == [], rr["result"]["differences"]
    final = me("backup", "--authorize", f"backup:{PKG}", label="backup-final-after-restore")
    same = final["result"]["inventory_digest"] == s["backup_inventory_digest"]
    fetch_backup(final["result"]["dir"], "backup-3-final")
    save(final_inventory_digest=final["result"]["inventory_digest"], final_matches_original=same)
    assert same, "final restored data differs from the original backup"
    # 3) replace-mode reinstall keeps data
    rp = me("reinstall", "--mode", "replace", "--apk-set", apk_set, "--authorize", f"reinstall:{PKG}", label="reinstall-replace")
    # 4) the app launches with the restored data; then stop
    la = me("launch", "--authorize", f"launch:{PKG}", label="launch-final")
    me("stop", "--authorize", f"stop:{PKG}", label="stop-final")
    fin = op_state(me("status", label="status-final"), "pre_state")
    save(final_state=fin, old_backup_after_B=old_backup_hash(), stage_b_done=True)
    assert state()["old_backup_after_B"] == state()["old_backup_before"], "the OLD backup changed"
    print("STAGE B COMPLETE")


if __name__ == "__main__":
    {"A": stage_a, "B": stage_b}[STAGE]()
