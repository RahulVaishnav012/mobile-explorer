#!/usr/bin/env python3
"""Dev tool (2026-11-23): repair the SHAREABLE side of the WTCrew manual-capture run after the strict leak check found personal data and a storage signature in `network/flows.jsonl` body text and a raw
device log in `logs/`. Originals go to the protected store first (checksum verified); only then are the shareable files replaced. Nothing in the protected store is touched. Usage: repair_shareable_run.py RUN_DIR"""
import hashlib, json, os, shlex, subprocess, sys, time
SK = "/home/kali/Desktop/Mobile Exploration/mobile-explorer/scripts"
sys.path.insert(0, SK)
os.environ.setdefault("ME_SSH_ALIAS", "mobile-explorer-host"); os.environ.setdefault("ME_ANDROID_SDK_ROOT", "/home/kali/Android/Sdk")
import me, me_mitm_addon as A, me_redact as R
run_dir = os.path.abspath(sys.argv[1]); run_id = os.path.basename(run_dir)
alias = os.environ["ME_SSH_ALIAS"]
pol = json.load(open("/home/kali/Desktop/Mobile Exploration/setup/policies/com.crewhubapp.network-manual-capture.json"))
pdir = pol["full_capture"]["dir"].rstrip("/")
red = R.Redactor(())
# 1. the original shareable flows go to the protected store, verified, before anything is replaced
fp = os.path.join(run_dir, "network", "flows.jsonl"); raw = open(fp, "rb").read(); sha = hashlib.sha256(raw).hexdigest()
d = f"{pdir}/{run_id}/shareable-originals-before-redaction"
cmd = f"umask 077 && mkdir -p {shlex.quote(d)} && chmod 700 {shlex.quote(d)} && cat > {shlex.quote(d + '/flows.jsonl')} && chmod 600 {shlex.quote(d + '/flows.jsonl')} && sha256sum {shlex.quote(d + '/flows.jsonl')}"
r = subprocess.run(["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=20", alias, cmd], input=raw, capture_output=True, timeout=120)
assert r.returncode == 0 and r.stdout.decode().split()[:1] == [sha], "protected copy of flows.jsonl not verified; nothing was changed"
print("original flows.jsonl stored in protected evidence, sha256 verified:", sha[:16])
# 2. re-redact body text with the widened rules
changed = 0; out = []
for line in raw.decode().splitlines():
    f = json.loads(line)
    for side in ("request", "response"):
        b = (f.get(side) or {}).get("body") or {}
        if b.get("text"):
            new = A.redact_text(b["text"], red)
            if new != b["text"]:
                changed += 1; b["text"] = new
    out.append(json.dumps(f, sort_keys=True))
open(fp, "w").write("\n".join(out) + "\n")
print("body texts changed by the widened redaction:", changed)
# 3. raw device logs to the protected store, shareable form in the run
net = json.load(open(os.path.join(run_dir, "network", "network.json")))
pids = (net.get("observation") or {}).get("app_pids", [])
prot = me._protect_device_logs(alias, run_dir, pdir, run_id, pids)
json.dump(prot, open(os.path.join(run_dir, "manual", "device-logs-protection.json"), "w"), indent=1)
print("device logs:", [{k: x.get(k) for k in ("file", "protected_copy_verified", "messages_withheld")} for x in prot["files"]])
# 4. note, then re-seal
open(os.path.join(run_dir, "manual", "POST_RUN_REDACTION_NOTE.md"), "w").write(f"""# Post-run repair of the shareable evidence ({time.strftime('%Y-%m-%d %H:%M:%S')} local clock)

After the run ended, a strict leak check (protected credential and personal-data values against every shareable file) found: (1) `logs/device-logcat.txt` held the app's own log output, including login data and a token; (2) `network/flows.jsonl` body text held personal-data fields and a storage signature that the redaction rules of that day did not cover.
Done: the original `flows.jsonl` (sha256 {sha}) and the raw device logs were copied to the protected store (`{pdir}/{run_id}/shareable-originals-before-redaction/` and `.../device-logs/`, owner-only, checksum verified) and then replaced here by their shareable forms (widened redaction rules; the messages of the target app's own log lines withheld). The run seal (`integrity.json`) was re-issued afterwards, so `verify-run` covers the repaired files; the pre-repair seal is not kept. Nothing in the protected store was changed. Tool: `gate-k/tools/repair_shareable_run.py`.
""")
from me_run import RunDir
run = RunDir(os.path.dirname(run_dir), run_id)
me._seal_run(run)
print("run re-sealed")
