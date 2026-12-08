#!/usr/bin/env python3
"""Source-derived plan, contract, approvals and specs for the two ScrollLab cases. Everything is derived from the fixture SOURCE (runs/dev/phase15-scrolllab-20261205/source and its model test); no recorded run exists for this fixture. Usage: make_scrolllab.py ROOT"""
import sys, os, json, hashlib
root = sys.argv[1]; os.chdir(root)
sys.path.insert(0, "mobile-explorer/scripts"); import me_testgen as G
L3 = "runs/dev/phase15-live3-20261206"; SL = L3 + "/scrolllab"; os.makedirs(SL + "/plan", exist_ok=True)
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
APK = "da29a7c1671090500a14f9b4da866c07a81a1b27bd454e4ad1fc1751ad09f82b"
rows = [{"id": "SV-open", "source": "ScrollModel.java / MainActivity.java: opening the ScrollView demonstration shows its title and the top of the list", "expect_texts": ["ScrollView list", "Row 001"], "expect_absent": ["Row 020", "Choose a list"]},
        {"id": "LV-open", "source": "ScrollModel.java / MainActivity.java: opening the ListView demonstration shows its title and the top of the list", "expect_texts": ["ListView list", "Row 001"], "expect_absent": ["Row 020", "Choose a list"]}]
json.dump({"schema": "me.fixture-contract/1", "fixture": "me.fixture.scrolllab 1.0 (1)", "derived_from": "runs/dev/phase15-scrolllab-20261205/source (ScrollModel.java, MainActivity.java); model test 10 of 10", "rows": rows}, open(SL + "/contract.json", "w"), indent=1)
json.dump({"id": "SRC-SCROLLLAB", "note": "identities DECLARED by the fixture source (content descriptions set in MainActivity.java); not observed on a device", "elements": [
    {"class": "android.widget.ScrollView", "text": "", "desc": "scrollview-list", "resource_id": "", "bounds": [0, 0, 1, 1]}, {"class": "android.widget.ListView", "text": "", "desc": "listview-list", "resource_id": "", "bounds": [0, 0, 1, 1]}], "containers": []}, open(SL + "/source-identities.json", "w"), indent=1)
csha = sha(SL + "/contract.json")
def case(cid, button, idx, title):
    return {"id": cid, "kind": "specification_only_proposal", "status": "ready_for_review", "rule": "source-derived", "title": title, "category": None,
            "scope": {"package": "me.fixture.scrolllab", "device": "emulator-5556", "runs": [], "build_links": ["apk sha256 " + APK], "build_identity": [{"direct_apk_hash_records": [{"apk_sha256_prefix": APK[:12]}]}]},
            "steps_detail": [{"n": 1, "control_identity": {"class": "android.widget.Button", "label": button}, "role": "action", "intent": f"tap '{button}' on the ScrollLab menu"}],
            "starting_condition": {"screen_observed_in": {"texts_found": ["ScrollLab", "Choose a list", "ScrollView list", "ListView list"], "basis": "the menu screen declared by MainActivity.java (not an observed capture)"}},
            "expected_results": [{"source": "specification_supplied", "provenance": {"files": [{"path": SL + "/contract.json", "locator": f"json:/rows/{idx}", "sha256": csha}]}}],
            "cleanup": {"class": "no_cleanup_required", "text": "the fixture stores nothing; Back returns to the menu"}, "state_change": {"classification": "not_state_changing"}, "preconditions": [], "dependencies": [], "qualifications": ["derived from the fixture source, not from a recorded run: a controlled fixture, not a real application"],
            "execution_blockers": [], "evidence": [], "expectation_sources": ["specification_supplied"], "review": {"authority": "specification"}}
cases = [case("SL-scrollview-demo", "ScrollView list", 0, "Open the ScrollView demonstration (source-derived)"), case("SL-listview-demo", "ListView list", 1, "Open the ListView demonstration (source-derived)")]
open(SL + "/plan/test-cases.jsonl", "w").write("".join(G.canon(c) + "\n" for c in cases))
open(SL + "/plan/evidence.jsonl", "w").write("")
json.dump({"schema": "me.qa/1", "label": "scrolllab-source-derived", "note": "AUTHORED from the fixture source for a controlled capability test; not produced by `qa build`; no recorded run"}, open(SL + "/plan/qa.json", "w"), indent=1)
BY = "owner (instruction message of the Phase 15 fourth live step: ScrollLab source-backed cases restricted to opening the demonstration, verifying top position and off-screen Row 020, one downward scroll, a bounded scroll-until Row 020 of at most six search gestures, stop and end)"
def rec(c, key, ctl):
    ident = {"path": SL + "/source-identities.json", "sha256": sha(SL + "/source-identities.json")}
    return {"case_id": c["id"], "case_sha256": G.case_sha256(c), "mode": "verdict", "approved_by": BY, "approved_at": "2026-12-06",
            "extra_steps": [{"position": "after", "action": "scroll", "purpose": "one downward scroll of the list container (half of its height); visible rows recorded before and after", "params": {"direction": "down", "percent": 0.5, "record_visible_texts": True}, "control": ctl, "source_declared_in": ident},
                            {"position": "after", "action": "scroll", "purpose": "scroll down until Row 020 (known by source to exist) with at most six search gestures; visible rows recorded", "params": {"direction": "down", "percent": 0.8, "record_visible_texts": True, "until": {"text": "Row 020", "max_attempts": 6, "stop_on": ["target_found", "no_motion", "repeated_viewport", "boundary"], "target_authority": "specification"}}, "control": ctl, "source_declared_in": ident}],
            "extra_assertions": [{"after_extra_step": 1, "kind": "texts_absent", "texts": ["Row 001"], "authority": "specification", "source": "ScrollModel/MainActivity: Row 001 is the first row at the top; rows are 160 dp tall, so a downward scroll of half the container height (several rows) moves it out of view: content movement, not gesture delivery"},
                                 {"after_extra_step": 2, "kind": "texts_present", "texts": ["Row 020"], "authority": "specification", "source": "ScrollModel.label(20) = 'Row 020' exists in the list; the sequence stops when it is visible"}]}
os.makedirs(L3 + "/approvals", exist_ok=True)
json.dump({"schema": G.APPROVAL_SCHEMA, "records": [rec(cases[0], "sv", {"class": "android.widget.ScrollView", "label": "scrollview-list"})]}, open(L3 + "/approvals/scrolllab-sv.json", "w"), indent=1)
json.dump({"schema": G.APPROVAL_SCHEMA, "records": [rec(cases[1], "lv", {"class": "android.widget.ListView", "label": "listview-list"})]}, open(L3 + "/approvals/scrolllab-lv.json", "w"), indent=1)
for n in ("sv", "lv"):
    os.system(f"python3 -B mobile-explorer/scripts/me.py qa generate --qa {SL}/plan --root \"{root}\" --approvals {L3}/approvals/scrolllab-{n}.json --out {L3}/specs-scrolllab-{n} </dev/null > {L3}/gen-scrolllab-{n}.json 2>{L3}/gen-scrolllab-{n}.err")
    chk = json.loads(os.popen(f"python3 -B mobile-explorer/scripts/me.py qa spec-check --specs {L3}/specs-scrolllab-{n} --qa {SL}/plan </dev/null 2>/dev/null").read() or "{}")
    _, sp = G.load_specs(f"{L3}/specs-scrolllab-{n}"); ref = open(f"{L3}/specs-scrolllab-{n}/refused.jsonl").read()
    print("==", n, "check", chk.get("ok"), chk.get("problems"), "refused:", ref[:300])
    for s in sp:
        print("  case", s["plan"]["case_id"], "rev", s["plan"]["case_sha256"], "\n  SPEC", s["spec_sha256"])
        print("  steps", [(x["n"], x.get("phase"), x["action"], {k: v for k, v in x["control"].items() if v}, x.get("params")) for x in s["steps"]])
        print("  pre", [(p["id"], p["type"], p.get("texts")) for p in s["preconditions"]])
        for a in s["assertions"]: print("   assert", a["id"][-4:], a["kind"], a["authority"], "after step", a["evaluate_after_step"], a["expected"]["texts"])
        print("  needs", {k: v for k, v in s["authorization_needs"].items() if v and k != "data_references"})
