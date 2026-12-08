#!/usr/bin/env python3
"""READ-ONLY: evaluate the assertions that real plan cases would compile to against their RECORDED captures (no device, no approval record, nothing compiled to disk). Also reports where substring matching would differ from exact matching. Usage: check_assertions.py ROOT OUT_JSON"""
import sys, os, json, glob
root, outp = sys.argv[1:3]
sys.path.insert(0, os.path.join(root, "mobile-explorer", "scripts"))
import me_testgen as G, me_testrun as T
PLANS = {"nia": "runs/dev/phase14-qa-final2-20261201/12-nia-nav-plan", "wdio": "runs/dev/phase14-qa-final2-20261201/22-wdio-nav-plan", "authlab": "runs/dev/phase14-qa-matrix2-20261201/13-authlab-plan"}
CASES = {"N1": "Q1-1733ca355ac07578", "N2": "Q1-a2aa2f2197d25ebc", "N3": "Q1-4a9e26dc650b8fd9", "W1": "Q1-ad3b52fea9f021a1", "W2": "Q1-37df9e7121d247df", "W3": "Q1-e70c417ca75d434a", "A1": "Q1-e44d627e091599fe", "A3": "Q3-a5bdb816a148696e"}
def find_run(rid):
    for base in glob.glob(os.path.join(root, "runs", "dev", "*")):
        for dp, dn, _ in os.walk(base):
            if os.path.basename(dp) == rid:
                return dp
            if dp.count(os.sep) - base.count(os.sep) > 5:
                dn[:] = []
    return None
out = {}
for app, pd in PLANS.items():
    hdr, cases, ev = G.load_plan(os.path.join(root, pd)); rules = G.DEFAULT_RULES
    for name, cid in CASES.items():
        c = next((x for x in cases if x["id"] == cid), None)
        if not c: continue
        steps = G.extract_steps(c, [], rules); asserts, notes = G.extract_assertions(c, root, ev, rules, len(steps))
        rid = c["scope"]["runs"][0]; rd = find_run(rid)
        vc = [v for v in (c.get("outcome_semantics") or {}).get("visible_change") or [] if isinstance(v, dict) and v.get("link_basis") == "recorded_capture_ids"]
        after = vc[0]["after_capture"] if vc else None
        if after is None and rd:                               # A3: the capture after the last recorded step of the sequence
            acts = [json.loads(l) for l in open(os.path.join(rd, "actions", "actions.jsonl"))]
            after = [a for a in acts if a["id"] == "A0004"][0]["after_capture_id"]
        cap = json.load(open(os.path.join(rd, "captures", after + ".json"))) if rd and after else None
        row = {"case": cid, "run": rid, "after_capture": after, "found_capture": bool(cap), "assertions": []}
        if cap:
            obs = T.observation_from_capture(cap); texts = obs["texts"]
            for a in asserts:
                r = T.evaluate([a], obs, None, 9)[0]
                ex = a["expected"].get("texts") or []
                sub = {t: sorted(x for x in texts if t in x and x != t) for t in ex}
                row["assertions"].append({"id": a["id"], "kind": a["kind"], "authority": a["authority"], "result_exact": r["result"], "expected": ex or a["expected"],
                                         "substring_would_differ": {t: v for t, v in sub.items() if v}})
        out[name] = row
json.dump(out, open(outp, "w"), indent=1)
for n, r in out.items():
    print(n, r["case"], r["after_capture"], "capture found" if r["found_capture"] else "NO CAPTURE")
    for a in r["assertions"]: print("   ", a["kind"], a["authority"], a["result_exact"], a["expected"] if a["kind"].startswith("texts") else "", "| substring differs:", a["substring_would_differ"] or "no")
