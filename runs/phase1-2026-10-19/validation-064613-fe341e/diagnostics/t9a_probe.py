"""T9a race diagnostic (TEST-ONLY, outside the skill). Safe to import: nothing runs unless invoked as a script.

Reproduces the T9a sequence (exclusive device session -> Appium daemon -> engine failure -> session exit) while a host-side
sampler records, WITHOUT dumping any environment other than the exact ME_RUN_ID match: for every process carrying this run's
marker its pid, ppid, state, start time, comm, cmdline, socket-fd count, plus the device-lock owner, every ~20 ms.
It never opens a second automation session and never touches the device beyond the T9a sequence itself.
"""
import json, os, subprocess, sys, time

SAMPLER = r'''
import os, sys, time, json
rid, ser, dur, out = sys.argv[1], sys.argv[2], float(sys.argv[3]), sys.argv[4]
key = ("ME_RUN_ID=" + rid).encode()
me = os.getpid(); hz = os.sysconf("SC_CLK_TCK")
boot = [float(l.split()[1]) for l in open("/proc/stat") if l.startswith("btime")][0]
home = os.path.expanduser("~")
last = None; end = time.time() + dur
f = open(out, "w")
while time.time() < end:
    t = time.time(); procs = []
    for p in os.listdir("/proc"):
        if not p.isdigit() or int(p) == me: continue
        try:
            env = open("/proc/%s/environ" % p, "rb").read()
            if not any(v == key for v in env.split(b"\0")): continue
            st = open("/proc/%s/stat" % p).read(); rp = st.rindex(")"); rest = st[rp + 2:].split()
            comm = st[st.index("(") + 1:rp]
            try: cmd = open("/proc/%s/cmdline" % p, "rb").read().replace(b"\0", b" ").decode("utf8", "replace")[:160]
            except OSError: cmd = ""
            try: socks = sum(1 for fd in os.listdir("/proc/%s/fd" % p) if os.readlink("/proc/%s/fd/%s" % (p, fd)).startswith("socket:"))
            except OSError: socks = None
            procs.append(dict(pid=int(p), ppid=int(rest[1]), state=rest[0], start=round(boot + int(rest[19]) / hz, 2), comm=comm, cmd=cmd, sockets=socks))
        except (OSError, ValueError): continue
    try: owner = open("%s/.me-locks/%s/meta" % (home, ser)).read().split()[0]
    except (OSError, IndexError): owner = None
    sig = (tuple(sorted((x["pid"], x["state"]) for x in procs)), owner)
    if sig != last:
        f.write(json.dumps(dict(t=round(t, 3), lock_owner=owner, procs=procs)) + "\n"); f.flush(); last = sig
    time.sleep(0.02)
f.write(json.dumps(dict(t=round(time.time(), 3), end=True)) + "\n"); f.close()
'''


def _ssh(host, cmd, stdin=None, timeout=60):
    return subprocess.run(["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=10", host, cmd], input=stdin, capture_output=True, text=True, timeout=timeout)


def host_clock_offset(host):
    """host_epoch - local_epoch, with its uncertainty (half the ssh round trip)."""
    t0 = time.time(); r = _ssh(host, "date +%s.%N"); t1 = time.time()
    return float(r.stdout.strip()) - (t0 + t1) / 2, (t1 - t0) / 2


def one_iteration(host, serial, package, activity, outdir, idx):
    import me_runner
    from engine_appium import AppiumAdapter
    s = me_runner.RunScope(host=host)
    rid = s.run_id; remote_out = f"/tmp/me_diag_{rid}.jsonl"
    off, unc = host_clock_offset(host)
    sampler = subprocess.Popen(["ssh", "-o", "BatchMode=yes", host, f"python3 - {rid} {serial} 14 {remote_out}"], stdin=subprocess.PIPE, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    sampler.stdin.write(SAMPLER); sampler.stdin.close()
    time.sleep(2.5)
    marks, err = {}, None
    marks["session_enter"] = time.time()
    with s.session(serial, "appium"):
        a = AppiumAdapter(s, serial); a.start_server()
        marks["server_ready"] = time.time()
        try: a.create_session(package, activity, caps_extra={"appium:automationName": "NoSuchDriver"})
        except me_runner.RunnerError as e: err = str(e)[:120]
        marks["body_done"] = time.time()
    marks["session_exited"] = time.time()
    # what the T9a assertion does, right after the session exits
    script = ('c=0; for e in /proc/[0-9]*/environ; do grep -qazx "ME_RUN_ID=%s" "$e" 2>/dev/null && c=$((c+1)); done; echo $c' % rid)
    r = _ssh(host, script); marks["owned_probe_done"] = time.time(); owned_at_probe = r.stdout.strip()
    sampler.wait(timeout=60)
    cat = _ssh(host, f"cat {remote_out}; rm -f {remote_out}")           # exact file this probe created
    samples = [json.loads(l) for l in cat.stdout.splitlines() if l.strip()]
    rec = dict(idx=idx, run_id=rid, engine_error_ok=bool(err and "nosuchdriver" in err.lower()), host_minus_local_s=round(off, 3), clock_uncertainty_s=round(unc, 3),
               marks_local={k: round(v, 3) for k, v in marks.items()}, owned_at_assertion_probe=owned_at_probe,
               runner_events=[{k: v for k, v in e.items() if k in ("kind", "out", "rc", "name", "pid", "status", "result")} if isinstance(e, dict) else e for e in s.events if (e.get("kind") if isinstance(e, dict) else e[0]) in ("reap", "lock_release", "cleanup_hook", "daemon_started", "forward_removed", "tunnel_closed")],
               samples=samples)
    json.dump(rec, open(os.path.join(outdir, f"iteration-{idx:02d}.json"), "w"), indent=1)
    return rec


def summarize(rec):
    """Processes seen AFTER the session exited (host clock), with their identity."""
    exit_host = rec["marks_local"]["session_exited"] + rec["host_minus_local_s"]
    late = {}
    for smp in rec["samples"]:
        if smp.get("end") or smp["t"] < exit_host - rec["clock_uncertainty_s"]: continue
        for p in smp["procs"]: late.setdefault(p["pid"], dict(p, first_seen_after_exit_s=round(smp["t"] - exit_host, 2), last_seen_after_exit_s=0))["last_seen_after_exit_s"] = round(smp["t"] - exit_host, 2)
    return list(late.values())


if __name__ == "__main__":
    host, serial, package, activity, outdir, n = os.environ["ME_SSH_ALIAS"], os.environ["ME_DEVICE_SERIAL"], os.environ["ME_TARGET_PACKAGE"], os.environ["ME_TARGET_ACTIVITY"], sys.argv[1], int(sys.argv[2])
    os.makedirs(outdir, exist_ok=True)
    out = []
    for i in range(n):
        rec = one_iteration(host, serial, package, activity, outdir, i)
        late = summarize(rec)
        print(json.dumps(dict(idx=i, run_id=rec["run_id"], ok=rec["engine_error_ok"], owned_at_assertion_probe=rec["owned_at_assertion_probe"], late_procs=late)), flush=True)
