#!/usr/bin/env python3
"""Phase 1 host-dependent validation of the mobile-explorer skill. REQUIRES the execution host and an unlocked ssh key.

Env: ME_SSH_ALIAS, ME_ANDROID_SDK_ROOT (required); ME_JAVA_HOME, ME_ENGINES_DIR, ME_DEVICE_SERIAL (optional);
ME_TARGET_PACKAGE (an already-installed, AUTHORIZED app); ME_TEST_OUT (fresh evidence directory).

SAFETY (reviewed 2026-10-19):
* Every live exploration passes live_safety.LIVE_TEST_DENY (test-only deny filter): the app's menu (the only route to its
  Settings screen), Settings, Contact, Dark Mode, CLEAR FLAGS and the 'fav' icon can never be tapped by these tests. This
  narrows what the tests touch; it is NOT validation of unrestricted application coverage.
* The skill itself only taps, presses BACK and re-activates the app. No install, uninstall, data clearing, force-stop,
  settings change or emulator control. The host is probed read-only; a preflight stops everything if anything about
  ownership or state is unclear.
* Interruption is synchronized on real exploration evidence, not on a timer. Every test that starts a process cleans up
  TEST-OWNED resources by run id (never by process name) on all paths, and afterwards compares specific state.
Exit code 2 = blocked (host unreachable / preflight failed); nothing live was run.
"""
import sys
sys.dont_write_bytecode = True
import json, os, re, signal, subprocess, tempfile, time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "mobile-explorer", "scripts"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import live_safety as LS                                                                   # noqa: E402
import me_runner                                                                           # noqa: E402

ME = os.path.join(ROOT, "mobile-explorer", "scripts", "me.py")
RUNNER = os.path.join(ROOT, "mobile-explorer", "scripts", "me_runner.py")
HOST, SDK = os.environ["ME_SSH_ALIAS"], os.environ["ME_ANDROID_SDK_ROOT"]
PKG = os.environ.get("ME_TARGET_PACKAGE")
OUT = os.environ.get("ME_TEST_OUT") or tempfile.mkdtemp(prefix="me-phase1-online-")
RUNS = os.path.join(OUT, "test-runs"); os.makedirs(RUNS, exist_ok=True)
EXPLORE_WATCHDOG_S = 1500            # TEST HARNESS bound for the uncapped run (an operator interruption, NOT a product cap)
RESULTS, STATE = [], {}
FILTER = ["--deny-pattern", LS.LIVE_TEST_DENY]
FORBIDDEN = re.compile(LS.LIVE_TEST_DENY, re.I)


def ssh(cmd, timeout=60, stdin=None):
    p = subprocess.run(["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=8", HOST, cmd], input=stdin, capture_output=True, text=True, timeout=timeout)
    return p.returncode, p.stdout.strip()


def kv_script(script, *args, timeout=90):
    q = " ".join("'" + a + "'" for a in args)
    p = subprocess.run(["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=8", HOST, f"bash -s -- {q}"], input=script, capture_output=True, text=True, timeout=timeout)
    return dict(l.split("=", 1) for l in p.stdout.splitlines() if "=" in l)


STATE_SCRIPT = LS.PREFLIGHT + r'''
echo "qemu_start=$(ps -o lstart= -p $(pgrep -f '[q]emu-system.*-avd' | head -1) 2>/dev/null | tr -s ' ')"
echo "packages_n=$($A shell pm list packages </dev/null | wc -l)"
echo "packages_sha=$($A shell pm list packages </dev/null | tr -d '\r' | sort | sha256sum | cut -c1-16)"
echo "target_pkg_info=$($A shell dumpsys package "$PKG" </dev/null | tr -d '\r' | grep -E 'versionCode|lastUpdateTime|firstInstallTime' | tr -s ' ' | tr '\n' ';')"
# App shared-preference check: STATUS first, hashes only (sha256sum prints hash + file name, never contents).
PD="/data/data/$PKG/shared_prefs"
PR=$($A shell "su 0 sh -c 'if [ ! -d /data/data/$PKG ]; then echo __NOAPPDIR__; elif [ ! -d $PD ]; then echo __NOPREFSDIR__; else echo __OK__; sha256sum $PD/* 2>&1; fi'" </dev/null 2>&1 | tr -d '\r'); PRC=$?
if echo "$PR" | grep -qiE '^error: |no devices|device offline|device .* not found|closed'; then PS=transport_error
elif echo "$PR" | head -3 | grep -qiE 'su: not found|su: inaccessible|inaccessible or not found|su: uid .* not allowed|not allowed to su'; then PS=su_unavailable
elif echo "$PR" | head -3 | grep -qi 'permission denied'; then PS=access_denied
elif echo "$PR" | grep -q '^__NOAPPDIR__'; then PS=no_app_dir
elif echo "$PR" | grep -q '^__NOPREFSDIR__'; then PS=no_prefs_dir
elif echo "$PR" | grep -q '^__OK__'; then
  if echo "$PR" | grep -qi 'permission denied'; then PS=access_denied
  elif echo "$PR" | grep -qE '^[0-9a-f]{64}  '; then PS=ok_hashes
  else PS=ok_no_files; fi
else PS=unknown_output; fi
echo "prefs_status=$PS"
echo "prefs_detail=$(echo "$PR" | head -2 | grep -vE '^[0-9a-f]{64}  ' | tr '\n' ' ' | cut -c1-80)"
echo "prefs=$(echo "$PR" | grep -E '^[0-9a-f]{64}  ' | awk '{n=split($2,a,"/"); print substr($1,1,12)":"a[n]}' | tr '\n' ',')"
for k in "secure ui_night_mode" "secure accessibility_enabled" "secure enabled_accessibility_services" "secure default_input_method" "global airplane_mode_on" "global http_proxy" "global window_animation_scale" "global transition_animation_scale" "global animator_duration_scale" "global stay_on_while_plugged_in" "system screen_off_timeout"; do
  echo "set:${k// /.}=$($A shell settings get ${k%% *} ${k#* } </dev/null | tr -d '\r')"
done
echo "engines=$(ls ~/me-engines | wc -l)"
echo "backup_sha=$(sha256sum ~/me-engines/backup/*.tar 2>/dev/null | cut -c1-16)"
echo "maestro_cfg=$(test -d ~/.maestro && echo yes)"
echo "helper_pkgs=$($A shell pm list packages </dev/null | grep -c io.appium)"
'''


def state():
    return kv_script(STATE_SCRIPT, SDK, PKG)


def compare(before, after, ignore=("foreground",)):
    """Specific before/after comparison; returns the list of differences. WebView-internal prefs are reported, not compared."""
    diffs = []
    for k in sorted(set(before) | set(after)):
        if k in ignore:
            continue
        b, a = before.get(k), after.get(k)
        if k in ("prefs_status", "prefs_detail"):
            continue                                            # judged by prefs_verdict(), not as a difference
        if k == "prefs":
            if ("prefs_status" in before or "prefs_status" in after) and not (before.get("prefs_status") == "ok_hashes" == after.get("prefs_status")):
                continue                                        # not comparable: see prefs_verdict()
            pb = dict(x.split(":", 1)[::-1] for x in (b or "").split(",") if ":" in x)
            pa = dict(x.split(":", 1)[::-1] for x in (a or "").split(",") if ":" in x)
            for name in sorted(set(pb) | set(pa)):
                if re.match(r"WebView", name):
                    continue
                if pb.get(name) != pa.get(name):
                    diffs.append(f"pref {name}: {pb.get(name)} -> {pa.get(name)}")
        elif b != a:
            diffs.append(f"{k}: {b!r} -> {a!r}")
    return diffs


VERIFIED_STATUSES = ("ok_hashes", "ok_no_files", "no_prefs_dir")


def prefs_verdict(before, after):
    """Honest verdict on the app's shared preferences (hashes of file names only; contents are never read into the record).

    unverified          - either probe failed/was inaccessible. Two empty or failed probes prove nothing.
    verified_unchanged  - both probes inspected the storage and found identical files and hashes.
    verified_changed    - both inspected; lists `created`, `modified`, `removed` (WebView-internal files are not compared).
                          Operating the app may legitimately create or rewrite its OWN preference files (created/modified are
                          disclosed, not failures). `destructive_indicator` is true only when a file that existed before is gone:
                          that is where a data-clearing control would show, and the suite fails on it.
    """
    sb, sa = before.get("prefs_status"), after.get("prefs_status")
    if sb not in VERIFIED_STATUSES or sa not in VERIFIED_STATUSES:
        return dict(verdict="unverified", before=sb, after=sa, detail=(before.get("prefs_detail") or after.get("prefs_detail") or ""))
    def files(kv):
        return dict(x.split(":", 1)[::-1] for x in (kv.get("prefs") or "").split(",") if ":" in x)
    pb, pa = files(before), files(after)
    internal = sorted(n for n in set(pb) | set(pa) if n.startswith("WebView"))
    names = [n for n in sorted(set(pb) | set(pa)) if not n.startswith("WebView")]
    created = [n for n in names if n not in pb]; removed = [n for n in names if n not in pa]
    modified = [n for n in names if n in pb and n in pa and pb[n] != pa[n]]
    verdict = "verified_changed" if (created or removed or modified) else "verified_unchanged"
    return dict(verdict=verdict, before=sb, after=sa, files_compared=len(names), created=created, modified=modified, removed=removed,
                destructive_indicator=bool(removed), webview_internal_not_compared=internal)


def record(name, fn):
    t = time.monotonic(); d = {"test": name}
    try:
        info = fn(); d.update(passed=True, **(info or {}))
    except AssertionError as e:
        d.update(passed=False, failure=f"assertion: {e}")
    except Exception as e:
        d.update(passed=False, failure=f"{type(e).__name__}: {e}")
    d["seconds"] = round(time.monotonic() - t, 1)
    RESULTS.append(d); print(("PASS " if d["passed"] else "FAIL ") + name, d.get("failure", ""), flush=True)
    json.dump(RESULTS, open(os.path.join(OUT, "results.json"), "w"), indent=1)


def me_cmd(args):
    return [sys.executable, "-B", ME, "--runs-dir", RUNS] + args


def parse_body(text):
    try:
        return json.loads(text.strip().splitlines()[-1])
    except Exception:
        return None


def me(args, timeout=300):
    p = subprocess.run(me_cmd(args), capture_output=True, text=True, timeout=timeout, cwd=ROOT)
    return p.returncode, parse_body(p.stdout), p.stderr


def me_watched(args, watchdog_s):
    """Run `me.py` to its end; if the harness watchdog expires, send SIGTERM (clean interruption) and report it."""
    p = subprocess.Popen(me_cmd(args), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, cwd=ROOT)
    fired = False
    try:
        so, se = p.communicate(timeout=watchdog_s)
    except subprocess.TimeoutExpired:
        fired = True
        p.send_signal(signal.SIGTERM)
        try:
            so, se = p.communicate(timeout=180)
        except subprocess.TimeoutExpired:
            p.kill(); so, se = p.communicate()
    return p.returncode, parse_body(so), se, fired


def need_clean():
    s = kv_script(LS.PREFLIGHT, SDK, PKG)
    assert not s.get("locks"), f"a device lock exists (ownership unproven): {s.get('locks')}; refusing to continue"
    return s


def fresh_app_start():
    """Test hygiene: a capped/interrupted earlier run can leave the app on a sub-screen, and the explorer starts from whatever is
    showing. Press BACK (non-destructive key events, authorized app only) until the target app has left the foreground, so the
    next exploration starts from the app's own entry screen. Never clears data or force-stops."""
    adb = f"{SDK}/platform-tools/adb -s {STATE['serial']}"
    for _ in range(8):
        rc, out = ssh(f"{adb} shell dumpsys activity activities </dev/null | grep -m1 mResumedActivity", 30)
        if f" {PKG}/" not in out and f"{PKG}/" not in out:
            return
        ssh(f"{adb} shell input keyevent 4 </dev/null", 20); time.sleep(1)
    raise AssertionError("could not return the app to a fresh start with BACK key events; refusing to continue")


def labels_of(actions, tapped=True):
    out = []
    for a in actions:
        if (a["seq"] is not None) == tapped:
            e = a["element"] or {}
            out.append(" ".join(str(e.get(k) or "") for k in ("text", "desc", "label")).strip())
    return out


def load_run(d):
    m = json.load(open(f"{d}/manifest.json")); tr = json.load(open(f"{d}/traversal.json")) if os.path.exists(f"{d}/traversal.json") else None
    acts = [json.loads(l) for l in open(f"{d}/actions/actions.jsonl")] if os.path.exists(f"{d}/actions/actions.jsonl") else []
    return m, tr, acts


def check_no_forbidden_tap(acts):
    tapped = labels_of(acts, True)
    bad = [t for t in tapped if FORBIDDEN.search(t)]
    assert not bad, f"a forbidden control was tapped: {bad}"
    return tapped


# ====================================================================================================================
def o_preflight():
    kv = kv_script(LS.PREFLIGHT, SDK, PKG)
    ready = [x for x in kv.get("devices_ready", "").split(",") if x]
    serial = os.environ.get("ME_DEVICE_SERIAL") or (ready[0] if len(ready) == 1 else None)
    assert serial, f"cannot select a device unambiguously (ready: {ready}); set ME_DEVICE_SERIAL"
    ev = LS.evaluate_preflight(kv, serial, PKG)
    json.dump({"kv": kv, "serial": serial, "evaluation": ev}, open(os.path.join(OUT, "preflight.json"), "w"), indent=1)
    assert ev["ok"], f"live work blocked: {ev['blockers']}"
    STATE["serial"] = serial; STATE["before"] = state()
    json.dump(STATE["before"], open(os.path.join(OUT, "state-before.json"), "w"), indent=1)
    return dict(serial=serial, foreground=kv.get("foreground"))


def o_doctor():
    rc, b, _ = me(["doctor"], 180)
    assert rc == 0 and b["ok"], (rc, b)
    assert all(c["status"] == "pass" for c in b["checks"]), b["checks"]
    return dict(checks={c["name"]: c["detail"][:60] for c in b["checks"]})


def o_devices_select():
    rc, b, _ = me(["devices"], 180)
    assert rc == 0 and b["ok"], (rc, b)
    ready = [d for d in b["devices"] if d["state"] == "device"]
    assert ready, "no ready device"
    for d in ready:
        for k in ("ro.build.version.release", "ro.build.version.sdk", "ro.product.cpu.abi", "ro.product.model"):
            assert d["props"].get(k), f"{d['serial']}: property {k} not discovered"
    rc, b, _ = me(["select"], 180)
    if len(ready) == 1:
        assert rc == 0 and b["device"]["serial"] == ready[0]["serial"], (rc, b)
    else:
        assert rc == 64 and b["error"]["code"] == "device_selection_ambiguous", (rc, b)
    rc, b, _ = me(["select", "--serial", STATE["serial"]], 180)
    assert rc == 0 and b["device"]["serial"] == STATE["serial"] and b["device"]["props"], (rc, b)
    rc, b, _ = me(["select", "--serial", "no-such-serial-zz"], 180)
    assert rc == 69 and b["error"]["code"] == "device_not_found", (rc, b)
    assert not need_clean().get("locks"), "select/devices must not leave a lock"
    return dict(ready=[{"serial": d["serial"], **d["props"]} for d in ready])


def o_explore_default_uncapped():
    need_clean(); fresh_app_start()
    rc, b, err, fired = me_watched(["explore", "--package", PKG, "--authorized", "--serial", STATE["serial"]] + FILTER, EXPLORE_WATCHDOG_S)
    assert b and b.get("run_dir"), (rc, b, err[-400:])
    d = b["run_dir"]; m, tr, acts = load_run(d)
    STATE["live_default_run"] = d
    assert not fired, f"the harness watchdog ({EXPLORE_WATCHDOG_S}s) interrupted the run; this is a harness bound, not a product cap"
    assert rc == 0 and m["status"] == "completed" and tr["termination"]["reason"] == "completed", (rc, m["status"], tr and tr["termination"])
    assert m["budget"] == {"max_depth": None, "max_actions": None, "max_states": None, "max_seconds": None}, m["budget"]
    assert m["device"]["serial"] == STATE["serial"] and m["device"]["props"].get("ro.build.version.sdk"), m["device"]
    assert len(tr["visit_order"]) >= 5 and tr["strategy"] == "dfs" and any(e["event"] == "descend" and e["depth"] >= 1 for e in tr["trace"]), tr["visit_order"]
    tapped = check_no_forbidden_tap(acts)
    skipped = {a["element"]["label"] or a["element"]["desc"]: a["outcome"] for a in acts if a["seq"] is None}
    for must in ("More options", "fav"):
        assert skipped.get(must) == "skipped_destructive", f"fresh main-screen element {must!r} was not excluded by the test filter: {skipped}"
    from PIL import Image
    for sid in tr["visit_order"]:
        Image.open(f"{d}/screenshots/{sid}.png").load()
        assert os.path.getsize(f"{d}/hierarchy/{sid}.xml") > 200
    assert os.path.exists(f"{d}/logs/events.jsonl") and os.path.exists(f"{d}/device/device.json")
    return dict(exit=rc, status=m["status"], termination=tr["termination"], states=len(tr["visit_order"]), taps=len(tapped), tapped=tapped[:40],
                skipped_by_filter=sorted(k for k, v in skipped.items() if FORBIDDEN.search(k or "")), max_depth_seen=tr["max_depth_seen"],
                note="an exhausted eligible graph under the test filter; NOT complete application coverage (no scrolling, input, menu, settings)", run_dir=os.path.relpath(d, ROOT))


def o_explicit_cap():
    need_clean(); fresh_app_start()
    rc, b, err = me(["explore", "--package", PKG, "--authorized", "--serial", STATE["serial"], "--max-actions", "3"] + FILTER, 600)
    assert b and b.get("run_dir"), (rc, b, err[-300:])
    m, tr, acts = load_run(b["run_dir"])
    assert rc == 3 and m["status"] == "partial" and tr["termination"]["reason"] == "budget_actions", (rc, tr["termination"])
    assert m["budget"]["max_actions"] == 3 and m["budget"]["max_depth"] is None, m["budget"]
    assert sum(1 for a in acts if a["seq"]) == 3
    check_no_forbidden_tap(acts)
    return dict(exit=rc, termination=tr["termination"]["reason"], taps=3)


def o_not_installed():
    need_clean()
    rc, b, _ = me(["explore", "--package", "com.example.notinstalledzz", "--authorized", "--serial", STATE["serial"]] + FILTER, 300)
    assert rc == 64 and b["error"]["code"] == "package_not_installed", (rc, b)
    m = json.load(open(f"{b['run_dir']}/manifest.json")); assert m["status"] == "failed" and m["errors"], m
    s = kv_script(LS.PREFLIGHT, SDK, PKG)
    for k in ("locks", "forwards", "appium_procs", "ui2_server_procs", "owned", "listeners"):
        assert s.get(k) in ("", "0"), f"left behind after refusal: {k}={s.get(k)!r}"
    return dict(exit=rc, run_status=m["status"], cleaned=True)


def o_busy():
    need_clean()
    marker = f"6{int(time.time()) % 90 + 10}.{int(time.time() * 1000) % 900000 + 100000}"
    holder = subprocess.Popen([sys.executable, "-B", RUNNER, "run", "--timeout", "120", "--lock-serial", STATE["serial"], "--engine", "appium", "--", f"sleep {marker}"],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, cwd=ROOT)
    holder_id = None
    try:
        for _ in range(60):
            rc, meta = ssh(f'cat "$HOME/.me-locks/{STATE["serial"]}/meta" 2>/dev/null')
            if meta.split()[:1] and LS.RUN_ID_RE.match(meta.split()[0]):
                holder_id = meta.split()[0]; break
            time.sleep(1)
        assert holder_id, "the holder never took the lock"
        rc, b, _ = me(["explore", "--package", PKG, "--authorized", "--serial", STATE["serial"]] + FILTER, 180)
        assert rc == 75 and b["error"]["code"] == "device_busy", (rc, b)
        m = json.load(open(f"{b['run_dir']}/manifest.json")); assert m["status"] == "failed"
        rc, meta2 = ssh(f'cat "$HOME/.me-locks/{STATE["serial"]}/meta"')
        assert meta2.split()[0] == holder_id, f"the holder's lock changed: {meta} -> {meta2}"
        rc, alive = ssh(f"pgrep -fc '^sleep {marker.replace('.', '[.]')}$' || true")
        assert alive.strip() == "1", f"the holder's command was disturbed (count {alive})"
    finally:
        if holder.poll() is None:
            holder.send_signal(signal.SIGTERM)
            try:
                holder.communicate(timeout=60)
            except subprocess.TimeoutExpired:
                holder.kill(); holder.communicate()
        if holder_id:                                                # ownership by run id, only if something is left
            rc, meta = ssh(f'cat "$HOME/.me-locks/{STATE["serial"]}/meta" 2>/dev/null')
            if meta.split()[:1] == [holder_id]:
                LS.emergency_cleanup(HOST, holder_id, STATE["serial"], me_runner._quick)
    s = kv_script(LS.PREFLIGHT, SDK, PKG); assert not s.get("locks") and s.get("owned") == "0", s
    return dict(refused_exit=75, holder_lock_untouched=True, holder_command_alive_during_refusal=True, released_after=True)


def o_interrupt():
    need_clean(); fresh_app_start()
    known = set(os.listdir(RUNS)); run_dir = None; run_id = None
    p = subprocess.Popen(me_cmd(["explore", "--package", PKG, "--authorized", "--serial", STATE["serial"]] + FILTER), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, cwd=ROOT)
    try:
        deadline = time.monotonic() + 300
        while time.monotonic() < deadline and p.poll() is None:      # deterministic: wait for REAL exploration evidence
            new = LS.new_runs(RUNS, known)
            if new:
                run_id = new[0]; run_dir = os.path.join(RUNS, run_id)
                if LS.evidence_ready(run_dir, min_taps=2):
                    break
            time.sleep(0.5)
        assert run_dir and LS.evidence_ready(run_dir, 2), "exploration evidence (2 attempted taps) never appeared"
        assert p.poll() is None, "the run ended before it could be interrupted (the graph was exhausted first); nothing proven"
        p.send_signal(signal.SIGTERM)
        so, se = p.communicate(timeout=180)
        b = parse_body(so)
        assert p.returncode == 130 and b and b["status"] == "interrupted", (p.returncode, b, se[-300:])
        m, tr, acts = load_run(run_dir)
        assert m["status"] == "interrupted" and m["finished_at"] and tr and tr["termination"]["reason"] == "interrupted", (m["status"], tr and tr["termination"])
        assert len(tr["visit_order"]) >= 1 and len(acts) >= 2
        check_no_forbidden_tap(acts)
        attempts = [a for a in acts if a.get("seq") is not None]; skips = [a for a in acts if a.get("seq") is None]
        c = m["counts"]
        assert c and b["counts"] == c == tr["counts"], ("counts disagree", b["counts"], c, tr["counts"])
        assert c["actions_attempted"] == len(attempts) and c["actions_skipped"] == len(skips) and c["states"] == len(tr["visit_order"]), (c, len(attempts), len(skips), len(tr["visit_order"]))
        assert sum(c["outcomes"].values()) == len(acts) and [a["seq"] for a in attempts] == list(range(1, len(attempts) + 1)), (c["outcomes"], len(acts))
        flights = [a for a in acts if str(a.get("outcome")).startswith("interrupted_")]
        assert len(flights) == c["actions_in_flight_at_interruption"] <= 1, (flights, c)
        if flights:
            assert flights[0] is acts[-1] or flights[0] == attempts[-1] and flights[0]["to"] is None, flights
    finally:
        if p.poll() is None:
            p.kill(); p.communicate()
        s = kv_script(LS.PREFLIGHT, SDK, PKG)
        if run_id and (s.get("locks") or s.get("owned") not in ("0",)):
            LS.emergency_cleanup(HOST, run_id, STATE["serial"], me_runner._quick)
    time.sleep(3)
    s = kv_script(LS.PREFLIGHT, SDK, PKG)
    for k in ("locks", "forwards", "ui2_server_procs", "appium_procs", "owned", "listeners"):
        assert s.get(k) in ("", "0"), f"left behind after interruption: {k}={s.get(k)!r}"
    return dict(exit=p.returncode, partial_states=len(tr["visit_order"]), partial_actions=len(acts), counts=c, in_flight_records=[(f["id"], f["outcome"]) for f in flights],
                run_dir=run_dir, synchronized_on="states/S0001.json + screenshot + >=2 ATTEMPTED taps in actions.jsonl", cleaned_up=True)


def o_daemon_backstop():
    """Controlled lifetime mechanics (NOT a long-session test): the configured daemon lifetime reaches the live runner wrapper and ends
    Appium at that value, while the run still holds the device lock with a renewing lease; cleanup afterwards is complete.
    Starts the Appium server only: no UiAutomator2 session, no device interaction."""
    need_clean(); fresh_run = None
    from ui_appium import AppiumUI
    ser = STATE["serial"]; short = 20
    sc = me_runner.RunScope(host=HOST); rid = sc.run_id
    def owned_pids():
        rc, out = ssh("for e in /proc/[0-9]*/environ; do grep -qazx 'ME_RUN_ID=%s' $e 2>/dev/null && { p=${e#/proc/}; echo ${p%%/*}; }; done" % rid, 30)
        return [x for x in out.split() if x.isdigit()]
    def appium_alive():
        rc, out = ssh("curl -s -o /dev/null -w %{http_code} --max-time 3 http://127.0.0.1:4733/status; true", 20)
        return out.strip() == "200"
    result = {}
    try:
        with sc.session(ser, "appium"):
            u = AppiumUI(sc, ser, daemon_max_s=short)
            t0 = time.monotonic(); u.start_server()
            assert appium_alive(), "Appium did not start"
            ev = [e for e in sc.events if e["kind"] == "daemon_started"][-1]
            assert ev["max_s"] == short and ev["lease_bound"] is True, ev
            gone = None
            while time.monotonic() - t0 < short + 40:
                if not appium_alive():
                    gone = time.monotonic() - t0; break
                time.sleep(1)
            assert gone is not None, "the daemon outlived its configured lifetime"
            assert short - 3 <= gone <= short + 20, f"daemon ended at {gone:.1f}s, expected about {short}s"
            rc, meta = ssh("cat ~/.me-locks/%s/meta" % ser, 20)
            parts = meta.split()
            assert parts[0] == rid, ("the lock must still be held by this run", meta)
            rc, now = ssh("date +%s", 20)
            assert int(parts[2]) > int(now), ("the lease must still be live (renewed by the heartbeat)", meta, now)
            result = dict(configured_s=short, daemon_ended_after_s=round(gone, 1), lock_still_held=True, lease_remaining_s=int(parts[2]) - int(now), runner_event=ev)
    finally:
        if owned_pids():
            LS.emergency_cleanup(HOST, rid, ser, me_runner._quick)
    time.sleep(2)
    s2 = kv_script(LS.PREFLIGHT, SDK, PKG)
    for k in ("locks", "forwards", "ui2_server_procs", "appium_procs", "owned", "listeners"):
        assert s2.get(k) in ("", "0"), f"left behind after the lifetime test: {k}={s2.get(k)!r}"
    assert owned_pids() == [], "run-owned processes remain"
    return dict(result, cleaned_up=True, note="validates the lifetime mechanism at a short value; multi-hour operation is NOT demonstrated")


def o_final_state():
    after = state()
    json.dump(after, open(os.path.join(OUT, "state-after.json"), "w"), indent=1)
    diffs = compare(STATE["before"], after)
    assert not diffs, f"specific state changed: {diffs}"
    pv = prefs_verdict(STATE["before"], after)
    assert not pv.get("destructive_indicator"), f"a pre-existing app preference file was removed: {pv}"
    return dict(compared=sorted(k for k in after if k not in ("foreground", "prefs", "prefs_status", "prefs_detail")), differences=[], app_preferences=pv,
                note="MEASURED: package-list hash, listed settings values (incl. ui_night_mode), emulator start time, engines, backup hash, helper packages, protected resources. "
                     "App preferences: see app_preferences; 'unverified' = not inspectable, nothing claimed; created/modified files are app-side effects of operating the app, disclosed not failed; only removal of a pre-existing file fails. This is NOT a claim that all app data is unchanged.")


if __name__ == "__main__":
    rc, _ = ssh("echo ok", 20)
    if rc != 0:
        print("BLOCKED: the execution host is unreachable; no online test was run."); sys.exit(2)
    if not PKG:
        print("BLOCKED: set ME_TARGET_PACKAGE to an installed, authorized app."); sys.exit(2)
    record("O0 preflight: device ready, target installed, no locks/forwards/automation, no fixed-name collisions", o_preflight)
    if not RESULTS[-1]["passed"]:
        print("BLOCKED by preflight; dependent live tests were not run."); sys.exit(2)
    for name, fn in [("O1 doctor against the real host", o_doctor), ("O2/O3 devices, select (auto, explicit, missing)", o_devices_select),
                     ("O4 default (uncapped) exploration of the authorized app with the test-only filter", o_explore_default_uncapped),
                     ("O5 explicit operator cap still works", o_explicit_cap), ("O6 package not installed: refused, nothing left behind", o_not_installed),
                     ("O7 device busy: refused without touching the lock holder", o_busy),
                     ("O8 SIGTERM after real evidence exists: exit 130, partial results, full cleanup", o_interrupt),
                     ("O10 configured Appium daemon lifetime reaches the live wrapper; lock/lease unaffected (controlled)", o_daemon_backstop),
                     ("O9 specific before/after state comparison", o_final_state)]:
        record(name, fn)
    ok = sum(1 for r in RESULTS if r["passed"]); bad = len(RESULTS) - ok
    print(f"\nSUMMARY: {ok} passed, {bad} failed (evidence: {OUT})"); sys.exit(0 if bad == 0 else 1)
