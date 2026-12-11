#!/usr/bin/env python3
"""Read-only derivation of the navigation-suite run table from EXISTING evidence (no device contact). Writes only into this directory."""
import json, glob, os, hashlib, sys
sys.dont_write_bytecode = True
root = "runs/dev"
sys.path.insert(0, "mobile-explorer/scripts")
import me_testrun as T
RUNS = [  # app, label, dir, authorization basis (from the run's authorization file, the ledger and the Phase 15 record), eligibility
 ("NIA", "nia-attempt0-binding-defect", "phase15-live-20261203/r-nia-attempt0-binding-defect", "owner message of the first live step (backfilled ledger entry; same authorization file as nia-run1)", "no: blocked by runner binding defect D1 before any action; kept as a defect attempt"),
 ("NIA", "nia-run1", "phase15-live-20261203/r-nia-run1", "owner message of the first live step ('each navigation suite twice'); backfilled ledger entry", "no as a successful repetition: authorized but incomplete (infrastructure); kept as evidence"),
 ("NIA", "nia-run1r (replacement)", "phase15-live-20261203/r-nia-run1r", "NONE: assistant's own decision; ledger deviation entry; the file's 'authorized_by: owner' wording was misleading (DEC-148)", "EXCLUDED from authorized validation evidence (not relabelled, not backfilled)"),
 ("NIA", "nia-run2", "phase15-live-20261203/r-nia-run2", "owner message of the first live step; backfilled ledger entry", "yes: authorized, complete, 3 pass"),
 ("wdiodemoapp", "wdio-run1 (original W2)", "phase15-live-20261203/r-wdio-run1", "owner message of the first live step; backfilled ledger entry", "yes for outcome reproducibility (same W2 failure, a test defect); superseded as a success by the corrected pair"),
 ("wdiodemoapp", "wdio-run2 (original W2)", "phase15-live-20261203/r-wdio-run2", "owner message of the first live step; backfilled ledger entry", "yes for outcome reproducibility (identical to run 1)"),
 ("wdiodemoapp", "wdio2-run1 (corrected W2)", "phase15-live2-20261204/r-wdio2-run1", "owner instruction, second live step item 2: corrected suite twice, run 1 of 2 (quoted in the file and ledger)", "yes: authorized, complete, 3 pass"),
 ("wdiodemoapp", "wdio2-run2 (corrected W2)", "phase15-live2-20261204/r-wdio2-run2", "owner instruction, second live step item 2: run 2 of 2", "yes: authorized, complete, 3 pass"),
 ("AuthLab", "authlab-run1", "phase15-live-20261203/r-authlab-run1", "owner message of the first live step; backfilled ledger entry", "yes: authorized, complete, 1 pass"),
 ("AuthLab", "authlab-run2", "phase15-live-20261203/r-authlab-run2", "owner message of the first live step; backfilled ledger entry", "yes: authorized, complete, 1 pass"),
]
rows = []
for app, label, d, basis, elig in RUNS:
    R = os.path.join(root, d); L = lambda n: json.load(open(os.path.join(R, n)))
    qd = glob.glob(os.path.join(R, "exec", "me-*", "exec", "results.jsonl"))
    res = [json.loads(l) for l in open(qd[0])] if qd else []
    outc = [(r["case_id"][-6:], r["outcome"] + (":" + r["block_reason"] if r["block_reason"] else "")) for r in res if not r.get("negative_control")]
    try:
        ap = L("apk-pre.json")["result"]; ins = ap["installed_state"]; f0 = ap["apk_set"]["files"][0]
        pm = L("permissions-pre.json"); pd = json.load(open(os.path.join(pm["run_dir"], pm["result"]["artifact_file"])))
        prow = sorted((x["name"], x["state"], tuple(x["flags"]), (x.get("appop") or {}).get("mode")) for x in pd["permissions"])
        sn = L("snap-pre.json"); s = T.summarize_storage(json.load(open(os.path.join(sn["run_dir"], sn["result"]["artifact_file"]))))
        cap = (glob.glob(os.path.join(R, "exec", "me-*", "captures", "C0001.json")) or [None])[0]
        fp = json.load(open(cap))["fingerprints"] if cap else {}
        start = {"avd": open(os.path.join(R, "avd.txt")).read().split()[0], "apk": f0["sha256"][:12], "version": [ins.get("version_name"), ins.get("version_code")], "stopped": ins.get("stopped"), "pids": ins.get("pids"), "foreground": ins.get("foreground"),
                 "permissions_digest": hashlib.sha256(json.dumps(prow).encode()).hexdigest()[:12], "storage_counts": s["counts"], "storage_keys_digest": hashlib.sha256(json.dumps(sorted(map(str, s["keys"]))).encode()).hexdigest()[:12],
                 "storage_entries_digest": hashlib.sha256(json.dumps(sorted(map(str, s["entries"]))).encode()).hexdigest()[:12], "first_observation": {k: fp.get(k) for k in ("l1", "l2", "l3")} if fp else None}
    except (OSError, KeyError, ValueError) as e:
        start = {"unavailable": f"{e.__class__.__name__}: a pre-run record is missing in the preserved evidence"}
    rows.append({"app": app, "run": label, "run_id": os.path.basename(os.path.dirname(os.path.dirname(qd[0]))) if qd else None, "authorization_basis": basis, "case_outcomes": outc, "eligibility": elig, "start": start})
def same(a, b):
    if "unavailable" in a["start"] or "unavailable" in b["start"]:
        return {"unavailable": True}
    ka = ("avd", "apk", "version", "stopped", "pids", "foreground", "permissions_digest", "storage_counts", "storage_keys_digest", "storage_entries_digest", "first_observation")
    return {k: a["start"][k] == b["start"][k] for k in ka}
byrun = {r["run"]: r for r in rows}
pairs = {"NIA run1 vs run2": ("nia-run1", "nia-run2"), "NIA run1r vs run2 (run1r excluded)": ("nia-run1r (replacement)", "nia-run2"), "wdio original run1 vs run2": ("wdio-run1 (original W2)", "wdio-run2 (original W2)"),
         "wdio corrected run1 vs run2": ("wdio2-run1 (corrected W2)", "wdio2-run2 (corrected W2)"), "AuthLab run1 vs run2": ("authlab-run1", "authlab-run2")}
cmp = {k: same(byrun[a], byrun[b]) for k, (a, b) in pairs.items()}
json.dump({"rows": rows, "start_condition_equality": cmp, "note": "derived read-only from existing run records; no device contact; digests are structural and value-free"}, open(os.path.join("runs/dev/phase15-final-review-20261211", "navigation-runs.json"), "w"), indent=1, default=str)
for r in rows: print(r["app"], "|", r["run"], "|", r["run_id"], "|", r["case_outcomes"], "|", r["start"].get("unavailable") or (r["start"]["pids"], r["start"]["stopped"], r["start"]["permissions_digest"]))
for k, v in cmp.items(): print(k, {a: b for a, b in v.items() if not b} or "all equal")
