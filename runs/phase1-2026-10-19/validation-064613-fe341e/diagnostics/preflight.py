"""Read-only preflight (test-only): runs live_safety.PREFLIGHT on the host and applies evaluate_preflight. Exit 0 = clear to proceed."""
import json, os, subprocess, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", "tests", "phase1"))
import live_safety as LS
host, sdk, pkg, ser = os.environ["ME_SSH_ALIAS"], os.environ["ME_ANDROID_SDK_ROOT"], os.environ["ME_TARGET_PACKAGE"], os.environ["ME_DEVICE_SERIAL"]
p = subprocess.run(["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=10", host, "bash -s -- %s %s" % (sdk, pkg)], input=LS.PREFLIGHT, capture_output=True, text=True, timeout=90)
kv = dict(l.split("=", 1) for l in p.stdout.splitlines() if "=" in l)
r = LS.evaluate_preflight(kv, ser, pkg); print(json.dumps(dict(kv=kv, **r), indent=1)); sys.exit(0 if r["ok"] else 1)
