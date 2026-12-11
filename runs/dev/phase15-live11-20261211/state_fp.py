#!/usr/bin/env python3
"""Value-free fingerprint of the device/app state around one run from the run's own read-only records. Usage: state_fp.py ROOT APP RUNLABEL pre|post  -> writes r-RUNLABEL/state-<kind>.json and prints a summary. Also checks identity against the expected build."""
import sys, os, json, hashlib
root, app, lab, kind = sys.argv[1:5]
sys.path.insert(0, os.path.join(root, "mobile-explorer", "scripts"))
import me_testrun as T
R = os.path.join(root, "runs/dev/phase15-live11-20261211", "r-" + lab)
APK = {"nia": "5a3ac7e9f65050e747ca84d9fcb5455731ec948a5891ad8724bdaba2e7803004", "wdio": "fe1d605ce099c73d93f33e5cbcb0df0bea437ce57aaaaf156b3b0fa1ca54931d", "authlab": "6f354650cf185de9c6dfd606c86832d62a29cb53e91def2b30b3d8f2f93fc996", "holdlab": "2c51521606dd27b623ab48ea75f6a6273f8c423c4ed7d4170ce52cbe5b05b57f", "scrolllab": "da29a7c1671090500a14f9b4da866c07a81a1b27bd454e4ad1fc1751ad09f82b"}
VER = {"nia": ("0.1.2", 8), "wdio": ("2.2.0", 21), "authlab": ("1.0", 1), "holdlab": ("1.0", 1), "scrolllab": ("1.0", 1)}
L = lambda n: json.load(open(os.path.join(R, n)))
suffix = "-" + kind
st = L("status" + suffix + ".json")
fp = {"kind": kind, "app": app, "run_label": lab}
if kind == "pre":
    ap = L("apk-pre.json")["result"]; ins = ap["installed_state"]; f0 = ap["apk_set"]["files"][0]
    fp["apk_sha256"] = f0["sha256"]
    fp["identity"] = {"avd": open(os.path.join(R, "avd.txt")).read().split()[0], "serial": "emulator-5556", "sdk": ins.get("sdk"), "version_name": ins.get("version_name"), "version_code": ins.get("version_code"), "signatures": ins.get("signatures"), "last_update": ins.get("last_update"), "uid": ins.get("uid")}
    fp["identity_ok"] = (fp["identity"]["avd"] == "ME_Android14_API34" and f0["sha256"] == APK[app] and (fp["identity"]["version_name"], fp["identity"]["version_code"]) == VER[app] and ins.get("installed") is True and fp["identity"]["sdk"] == 34)
    fp["process"] = {"stopped_flag": ins.get("stopped"), "pids": ins.get("pids"), "foreground": ins.get("foreground")}
else:
    ins = (st.get("pre_state") or {})
    fp["process"] = {"installed": ins.get("installed"), "version_code": ins.get("version_code"), "pids": ins.get("pids"), "foreground": ins.get("foreground"), "last_update": ins.get("last_update")}
pm = L("permissions" + suffix + ".json"); pf = os.path.join(pm["run_dir"], pm["result"]["artifact_file"]); pd = json.load(open(pf))
rows = sorted((x["name"], x["state"], tuple(x["flags"]), (x.get("appop") or {}).get("mode")) for x in pd["permissions"])
fp["permissions"] = {"count": len(rows), "granted": [r[0].split(".")[-1] for r in rows if r[1] == "granted"], "digest": hashlib.sha256(json.dumps(rows).encode()).hexdigest()}
sn = L("snap-" + suffix[1:] + ".json"); sd = json.load(open(os.path.join(sn["run_dir"], sn["result"]["artifact_file"])))
s = T.summarize_storage(sd)
fp["storage"] = {"completeness": s["completeness"], "counts": s["counts"], "key_identity_digest": hashlib.sha256(json.dumps(sorted(map(str, s["keys"]))).encode()).hexdigest(), "entry_identity_digest": hashlib.sha256(json.dumps(sorted(map(str, s["entries"]))).encode()).hexdigest()}
json.dump(fp, open(os.path.join(R, "state-%s.json" % kind), "w"), indent=1); os.chmod(os.path.join(R, "state-%s.json" % kind), 0o600)
print(json.dumps({k: fp[k] for k in fp if k not in ("run_label",)}, default=str)[:900])
