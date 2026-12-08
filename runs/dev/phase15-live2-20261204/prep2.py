#!/usr/bin/env python3
"""Approval records, cleanup record and spec sets for the second live step. No case is approved except as the owner stated. Usage: prep2.py ROOT"""
import sys, os, json, hashlib
root = sys.argv[1]; os.chdir(root)
sys.path.insert(0, "mobile-explorer/scripts"); import me_testgen as G
L2 = "runs/dev/phase15-live2-20261204"
BY = "owner (instruction message of the Phase 15 second live step)"
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
os.makedirs(L2 + "/approvals", exist_ok=True)
def write(name, recs, extra=None):
    d = {"schema": G.APPROVAL_SCHEMA, "records": recs}; d.update(extra or {})
    json.dump(d, open(f"{L2}/approvals/{name}.json", "w"), indent=1)
def rec(cid, h, **kw):
    r = {"case_id": cid, "case_sha256": h, "mode": "verdict", "approved_by": BY, "approved_at": "2026-12-04"}; r.update(kw); return r
# W: corrected suite
write("wdio2", [rec("Q1-ad3b52fea9f021a1", "498bd92a42e4bcdcfa905e532314a7735f6fd94a89410147f479e287fbfd688f"), rec("Q1-37df9e7121d247df", "908930b071c8d4df3d4cbafbcd37acce4e097409c598bad0f58c659d6d768dae"), rec("Q1-e70c417ca75d434a", "e8d217f61c866ee846ff89d8ebb91b75f5f567f3da5ffd71e5a920c9efd30a79")])
# C: AuthLab registration with the approved runtime precondition and cleanup record
A = "runs/dev/phase14-qa-live-20261201/rec/me-20261201T002226-1e292a0d/actions/actions.jsonl"
write("authlab-c", [rec("Q3-a5bdb816a148696e", "03666240b6565d2cf8edcb30455742935e2f254d518e8383ec5e7da9a87c4855", cleanup_approved_by=BY,
     runtime_preconditions=[{"id": "R-no-account", "type": "storage_file_has_no_keys", "file": "shared_prefs/authlab.xml", "verifies_declared": ["D1"], "text": "no account exists: the AuthLab preferences file holds no keys in a complete storage snapshot taken before the case"}])])
sh = sha(A)
steps = [{"action": "back", "control": {"label": "BACK"}, "source": {"path": A, "sha256": sh, "action_id": "A0005"}},
         {"action": "tap", "control": {"class": "android.widget.Button", "label": "Settings", "element_key": "18e10371e09f4b6a"}, "source": {"path": A, "sha256": sh, "action_id": "A0006"}},
         {"action": "tap", "control": {"class": "android.widget.Button", "label": "Forget test account", "element_key": "18e10371e09f4b6a"}, "source": {"path": A, "sha256": sh, "action_id": "A0007"}}]
json.dump({"schema": G.CLEANUP_SCHEMA, "records": [{"case_id": "Q3-a5bdb816a148696e", "case_sha256": "03666240b6565d2cf8edcb30455742935e2f254d518e8383ec5e7da9a87c4855", "approved_by": BY, "basis": "documented cleanup of the recorded run me-20261201T002226-1e292a0d (actions A0005, A0006, A0007)", "steps": steps,
          "verify": {"texts_present": ["Test account forgotten"], "storage": {"created_state_removed": True, "baseline_state_preserved": True, "declared_residue": ["shared_prefs", "shared_prefs/authlab.xml"]}}}]}, open(L2 + "/approvals/authlab-c-cleanup.json", "w"), indent=1)
# D: NIA N1 and N2 with ONE scroll and ONE scroll-until("UI", inferred) after N2
NC4 = "runs/dev/phase14-qa-nav-20261201/nia/me-20261201T012928-e600c2e6/captures/C0004.json"
cont = {"class": "android.view.View", "resource_id": "interests:topics", "element_key": "74d0d155b4"}
obs4 = {"path": NC4, "sha256": sha(NC4)}
write("nia-d", [rec("Q1-1733ca355ac07578", "ccd464744a95997384dda1458035c354e7420080e45f7c62adb4ff8837f47ca7"),
     rec("Q1-a2aa2f2197d25ebc", "47e8a98efe2a0556eda591334307c30d4fab3fad210c6eff942bad52688ab68e", extra_steps=[
        {"position": "after", "action": "scroll", "purpose": "one scroll of the Interests topic container (observation only)", "params": {"direction": "down", "percent": 0.5}, "control": cont, "observed_in": obs4},
        {"position": "after", "action": "scroll", "purpose": "scroll until the inferred exploratory target UI (at most six gestures)", "params": {"direction": "down", "percent": 0.5, "until": {"text": "UI", "max_attempts": 6, "stop_on": ["target_found", "no_motion", "repeated_viewport", "boundary"], "target_authority": "inferred"}}, "control": cont, "observed_in": obs4}])])
# E: wdio Swipe tap (O1 plan) with one left swipe on the uniquely bound card
C3 = "runs/dev/phase15-o1-20261203/s/me-20261202T010404-f42161d4/captures/C0003.json"
write("wdio-e", [rec("Q1-f7579282d45dcf9c", "99985f5bac8985d7161303f12c18480f5601d0c97b5cc58d2f1e412bec958784", extra_steps=[
     {"position": "after", "action": "swipe", "purpose": "one left swipe (0.6) on the card containing FULLY OPEN SOURCE; response observation only", "params": {"direction": "left", "percent": 0.6},
      "control": {"class": "android.view.ViewGroup", "label": "card", "element_key": "6605b57d46", "contains_text": "FULLY OPEN SOURCE"}, "observed_in": {"path": C3, "sha256": sha(C3)}}])])
BM = "runs/dev/phase15-assert-20261202/baseline-captures.json"
PLANS = {"wdio2": ("runs/dev/phase15-live-20261203/amend-w2/plan", BM), "authlab-c": ("runs/dev/phase14-qa-matrix2-20261201/13-authlab-plan", BM), "nia-d": ("runs/dev/phase15-amend-20261203/nia/plan", BM), "wdio-e": ("runs/dev/phase15-o1-20261203/m/12-plan", "runs/dev/phase15-o1-20261203/m/baseline-captures.json")}
out = {}
for name, (plan, bm) in PLANS.items():
    cmd = f"python3 -B mobile-explorer/scripts/me.py qa generate --qa {plan} --root \"{root}\" --approvals {L2}/approvals/{name}.json --baseline-captures {bm} " + (f"--cleanup-records {L2}/approvals/authlab-c-cleanup.json " if name == "authlab-c" else "") + f"--out {L2}/specs-{name} </dev/null > {L2}/gen-{name}.json 2>{L2}/gen-{name}.err"
    os.system(cmd)
    chk = os.popen(f"python3 -B mobile-explorer/scripts/me.py qa spec-check --specs {L2}/specs-{name} --qa {plan} </dev/null 2>/dev/null").read()
    _, sp = G.load_specs(f"{L2}/specs-{name}")
    ref = [json.loads(l) for l in open(f"{L2}/specs-{name}/refused.jsonl") if l.strip()]
    print("==", name, "compiled", len(sp), "refused", [r["reasons"][:1] for r in ref], "check ok:", json.loads(chk).get("ok") if chk else None)
    out[name] = []
    for s in sp:
        print("  ", s["plan"]["case_id"], "spec", s["spec_sha256"], "| steps", [(x["n"], x.get("phase"), x["action"], (x["control"] or {}).get("label")) for x in s["steps"]], "| needs", {k: v for k, v in s["authorization_needs"].items() if v and k not in ("data_references",)}, "| data", s["authorization_needs"]["data_references"], "| baseline", s["baseline_check"].get("checked"), len(s["baseline_check"].get("contradictions", [])))
        print("     pre", [(p["id"], p["type"]) for p in s["preconditions"]], "| cleanup exec", s["cleanup"]["executable"], len(s["cleanup"]["steps"]))
        out[name].append({"case": s["plan"]["case_id"], "spec_sha256": s["spec_sha256"]})
json.dump(out, open(L2 + "/spec-package2.json", "w"), indent=1)
