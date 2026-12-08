#!/usr/bin/env python3
"""Resolve the approved case ids and revision hashes from the recorded plans and compare with the revisions the owner approved. Read-only. Usage: prep1_verify.py ROOT OUT_JSON"""
import sys, os, json
root, outp = sys.argv[1:3]
sys.path.insert(0, os.path.join(root, "mobile-explorer", "scripts"))
import me_testgen as G
ORIG = {"nia": "runs/dev/phase14-qa-final2-20261201/12-nia-nav-plan", "wdio": "runs/dev/phase14-qa-final2-20261201/22-wdio-nav-plan", "authlab": "runs/dev/phase14-qa-matrix2-20261201/13-authlab-plan"}
AMEND = {"nia": "runs/dev/phase15-amend-20261203/nia/plan", "wdio": "runs/dev/phase15-amend-20261203/wdio/plan", "authlab": ORIG["authlab"]}
APPROVED = [  # (name, app, case id, hash the owner approved) ; unchanged ones are the revisions listed in PHASE15_SCOPE.md 7.1
 ("N1", "nia", "Q1-1733ca355ac07578", "ccd464744a95997384dda1458035c354e7420080e45f7c62adb4ff8837f47ca7"),
 ("N2", "nia", "Q1-a2aa2f2197d25ebc", "47e8a98efe2a0556eda591334307c30d4fab3fad210c6eff942bad52688ab68e"),
 ("N3", "nia", "Q1-4a9e26dc650b8fd9", "24c9e8ac179204b2b0bd189b64b895ce5971bad374c06652bcf7a558309c3009"),
 ("W1", "wdio", "Q1-ad3b52fea9f021a1", "498bd92a42e4bcdcfa905e532314a7735f6fd94a89410147f479e287fbfd688f"),
 ("W2", "wdio", "Q1-37df9e7121d247df", "423d097fd9d4eb927609230bbed399640fe82a02974a9817eb908a8617ad8b64"),
 ("W3", "wdio", "Q1-e70c417ca75d434a", "e8d217f61c866ee846ff89d8ebb91b75f5f567f3da5ffd71e5a920c9efd30a79"),
 ("A1", "authlab", "Q1-e44d627e091599fe", "90540fc4fdb83432a6db32f66c090362acfda99313875357b2dc13b57cf00c2e")]
OLD = {"N2": "a4d14c97aeb995d3ec6983a72e73e9db4ac8f2c00186b497cea324de0036d39f", "W3": "3369ff2452490b9bc9d3821a137b14475f5925f2c3effbc144891e399b20d4f5"}
out, ok = [], True
for name, app, cid, want in APPROVED:
    _, co, _ = G.load_plan(os.path.join(root, ORIG[app])); _, ca, _ = G.load_plan(os.path.join(root, AMEND[app]))
    h_orig = G.case_sha256(next(c for c in co if c["id"] == cid)); h_amend = G.case_sha256(next(c for c in ca if c["id"] == cid))
    src = "amended" if name in OLD else "recorded (unchanged)"
    got = h_amend
    row = {"name": name, "app": app, "case_id": cid, "approved_hash": want, "recorded_plan_hash": h_orig, "amended_plan_hash": h_amend, "source_used": src, "plan_dir": AMEND[app], "match": got == want and (name in OLD or h_orig == want)}
    if name in OLD: row["recorded_equals_old_revision"] = (h_orig == OLD[name])
    ok &= row["match"]; out.append(row)
json.dump({"all_match": ok, "cases": out}, open(outp, "w"), indent=1)
for r in out: print(r["name"], r["case_id"], r["approved_hash"], "MATCH" if r["match"] else "DIFFERS", r["source_used"], "" if r["match"] else (r["recorded_plan_hash"], r["amended_plan_hash"]))
print("ALL MATCH" if ok else "STOP: a revision differs")
