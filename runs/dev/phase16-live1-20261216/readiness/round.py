#!/usr/bin/env python3
"""One read-only readiness round (owner-authorized 2026-12-16). Usage: round.py N. No lock, no launch/stop/signal/tunnel/network/install/app interaction."""
import sys, subprocess, time, json, re, os, statistics
n = sys.argv[1]; out = f"runs/dev/phase16-live1-20261216/readiness/round{n}"; os.makedirs(out, mode=0o700)
HOST = "mobile-explorer-host"; ip = "192.168.4.136"
SSH = ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=10", "-o", "ServerAliveInterval=3", "-o", "ServerAliveCountMax=2", HOST]
def run(cmd, to):
    t = time.time()
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=to, stdin=subprocess.DEVNULL, env=dict(os.environ, ME_SSH_ALIAS=HOST, ME_ANDROID_SDK_ROOT="/home/kali/Android/Sdk", ME_DEVICE_SERIAL="emulator-5556"))
        return {"rc": r.returncode, "s": round(time.time() - t, 2), "out": r.stdout[-1500:], "err": r.stderr[-300:]}
    except subprocess.TimeoutExpired:
        return {"rc": None, "s": round(time.time() - t, 2), "timeout": True}
res = {"round": n, "started": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
p = run(["ping", "-c", "20", "-i", "0.5", "-W", "3", ip], 60); res["ping_raw"] = p
m = re.search(r"(\d+(?:\.\d+)?)% packet loss", p.get("out", "")); res["loss_pct"] = float(m.group(1)) if m else None
rt = sorted(float(x) for x in re.findall(r"time=([\d.]+) ms", p.get("out", "")))
res["rtt_ms"] = {"n": len(rt), "p50": rt[len(rt)//2] if rt else None, "p95": rt[min(len(rt)-1, int(len(rt)*0.95))] if rt else None, "max": rt[-1] if rt else None}
res["ssh_true"] = [run(SSH + ["true"], 10) for _ in range(5)]
res["adb_get_state"] = run(SSH + ["~/Android/Sdk/platform-tools/adb -s emulator-5556 get-state"], 30)
res["status"] = run(["python3", "-B", "mobile-explorer/scripts/me.py", "--runs-dir", "runs/dev/phase16-live1-20261216/runs", "status", "--package", "me.fixture.holdlab", "--serial", "emulator-5556"], 30)
ok_ssh = all(x["rc"] == 0 and x["s"] < 5 for x in res["ssh_true"])
ok_ping = res["loss_pct"] == 0.0 and res["rtt_ms"]["p95"] is not None and res["rtt_ms"]["p95"] < 300
ok_adb = res["adb_get_state"]["rc"] == 0 and "device" in res["adb_get_state"].get("out", "") and res["adb_get_state"]["s"] < 30
ok_st = res["status"]["rc"] == 0 and res["status"]["s"] < 30
res["checks"] = {"ping": ok_ping, "ssh": ok_ssh, "adb": ok_adb, "status": ok_st}
res["healthy"] = all(res["checks"].values()); res["finished"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
json.dump(res, open(out + "/result.json", "w"), indent=1); os.chmod(out + "/result.json", 0o600)
print(json.dumps({"round": n, "loss_pct": res["loss_pct"], "rtt": res["rtt_ms"], "ssh_s": [x["s"] for x in res["ssh_true"]], "ssh_rc": [x["rc"] for x in res["ssh_true"]], "adb": (res["adb_get_state"]["rc"], res["adb_get_state"]["s"]), "status": (res["status"]["rc"], res["status"]["s"]), "checks": res["checks"], "healthy": res["healthy"]}))
