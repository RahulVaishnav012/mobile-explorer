#!/usr/bin/env python3
"""Backfill the single-use ledger with every earlier run authorization (retroactive accounting). Usage: backfill_ledger.py"""
import json, glob, hashlib, os
L = "runs/dev/phase15-live-20261203"; out = "runs/dev/phase15-live2-20261204/ledger.jsonl"
qd = json.load(open(L + "/qa-run-dirs.json"))
rows = []
for f in sorted(glob.glob(L + "/r-*/authorization.json")):
    lab = f.split("/r-")[1].split("/")[0]; raw = open(f, "rb").read(); a = json.loads(raw)
    r = {"authorization_sha256": hashlib.sha256(raw).hexdigest(), "run_label": lab, "run_id": os.path.basename(qd[lab]) if lab in qd else "(no qa run: defect attempt)", "owner_instruction": "retroactive entry: " + ("group A navigation suites, twice per app, per the owner message of the first live step" if not lab.startswith("nc-") else "group B negative control, one per app, per the same message"), "retroactive": True, "at": "2026-12-03"}
    if lab == "nia-run1r": r["deviation"] = "NO owner instruction covered this run: the owner authorized each suite twice; run 1 was infrastructure-incomplete and the assistant started a replacement run on its own judgment. Recorded as a deviation; not owner-authorized."
    if lab == "nia-attempt0-binding-defect": r["note"] = "blocked by a runner binding defect; counted as one of the two authorized NIA runs? NO: reported separately as a defect attempt"
    rows.append(r)
with open(out, "w") as fh:
    for r in rows: fh.write(json.dumps(r, sort_keys=True) + "\n")
os.chmod(out, 0o600); print(len(rows), "entries;", [r["run_label"] for r in rows if r.get("deviation")])
