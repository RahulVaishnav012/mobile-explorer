#!/usr/bin/env python3
"""READ-ONLY preview of what real plan cases would compile to (no approval record is created, nothing is compiled or written except stdout JSON). Usage: preview_cases.py ROOT OUT_JSON"""
import sys, os, json
sys.path.insert(0, os.path.join(sys.argv[1], "mobile-explorer", "scripts"))
import me_testgen as G
root, outp = sys.argv[1:3]
PLANS = {"nia": "runs/dev/phase14-qa-final2-20261201/12-nia-nav-plan", "wdio": "runs/dev/phase14-qa-final2-20261201/22-wdio-nav-plan", "authlab": "runs/dev/phase14-qa-matrix2-20261201/13-authlab-plan"}
out = {}
for app, pd in PLANS.items():
    hdr, cases, ev = G.load_plan(os.path.join(root, pd)); rules = G.DEFAULT_RULES; rows = []
    for c in cases:
        if c["kind"] not in rules["supported_kinds"]:
            continue
        vc = [v for v in (c.get("outcome_semantics") or {}).get("visible_change") or [] if isinstance(v, dict)]
        rec = any(v.get("link_basis") == "recorded_capture_ids" for v in vc)
        if c["kind"] in ("navigation_transition", "state_changing_operation") and not rec:
            continue
        reasons = []
        steps = G.extract_steps(c, reasons, rules)
        asserts, notes = G.extract_assertions(c, root, ev, rules, len(steps))
        rows.append({"case_id": c["id"], "case_sha256": G.case_sha256(c), "kind": c["kind"], "status": c["status"], "runs": c["scope"]["runs"], "title": c["title"][:100], "steps": [(s["action"], s["control"].get("label") or s["control"].get("field"), s["control"].get("element_key"), s["binding"]["basis"], s["effects"]["persistent_change"]) for s in steps],
                     "start": [(p["type"], p.get("family") or p.get("texts")) for p in G._start_conditions(c, steps) if p["type"] in ("screen_family", "screen_texts")], "assertions": [(a["kind"], a["authority"], a["expected"]) for a in asserts], "refusals": reasons, "notes": notes,
                     "cleanup_class": (c.get("cleanup") or {}).get("class"), "blockers": [b.get("text", "")[:80] for b in c.get("execution_blockers") or []], "expectation_sources": c.get("expectation_sources"), "review_authority": (c.get("review") or {}).get("authority"),
                     "data_references": sorted({s.get("data_ref") for s in steps if s.get("data_ref")}), "state_change": (c.get("state_change") or {}).get("classification"),
                     "visible_change": [(v.get("link_basis"), v.get("status"), v.get("before_capture"), v.get("after_capture")) for v in vc][:2]})
    out[app] = rows
json.dump(out, open(outp, "w"), indent=1)
for app, rows in out.items():
    print("==", app, len(rows))
    for r in rows: print(" ", r["case_id"], r["case_sha256"][:12], r["kind"], "|", r["title"][:70], "| steps", r["steps"], "| start", r["start"], "| asserts", [(a[0], a[1]) for a in r["assertions"]], "| refusals", len(r["refusals"]), "| cleanup", r["cleanup_class"], "| blockers", len(r["blockers"]))
