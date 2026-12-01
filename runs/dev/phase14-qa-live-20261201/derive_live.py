#!/usr/bin/env python3
"""Expectation and link records for the NEW live run (AuthLab registration then Forget test account). Usage: derive_live.py BASELINE_QA_DIR ROOT OUT_DIR"""
import sys, json, os, glob, hashlib
qa, root, out = sys.argv[1:4]
L = "runs/dev/phase14-qa-live-20261201/"
sha = lambda p: hashlib.sha256(open(os.path.join(root, p), "rb").read()).hexdigest()
cases = [json.loads(l) for l in open(os.path.join(qa, "test-cases.jsonl"))]
wf = [c for c in cases if c["kind"] == "workflow_replay"][0]
tmpl = [r for r in json.load(open(os.path.join(root, "runs/dev/phase14-qa-final-20261130/authlab-expectations.json")))["records"] if r["id"] == "AL-registration"][0]
rec = dict(tmpl); rec["id"] = "ALV-registration"; rec["case_id"] = wf["id"]
for k in ("cleanup", "cleanup_basis", "cleanup_reference", "cleanup_applies_when", "cleanup_effects", "execution_blockers", "authorization_extra"): rec.pop(k, None)
rec["starting_conditions"] = [{"text": "the application starts on the signed-out home screen; no account exists (verified before the run by a read-only storage snapshot: 0 preference keys)", "basis": "documented_contract", "reference": f"{L}pre/ snapshot-pre.json; runs/dev/phase8-fixture-20261113/expected-states.json transitions[7] and [8]"}]
rec["contract_rows"] = ["register_ok"]
rec["provenance"] = dict(rec["provenance"]); rec["provenance"]["mapping_basis"] = "the NEW live registration steps (Sign up, e-mail, password, Register) correspond to contract transition 'register_ok'; mapped by me"
json.dump({"schema": "me.qa-expectations/1", "records": [rec]}, open(out + "/live-expectations.json", "w"), indent=1)
run = [os.path.basename(os.path.dirname(os.path.dirname(p))) for p in glob.glob(os.path.join(root, L, "rec/me-*/actions/actions.jsonl"))][0]
wfd = json.load(open(os.path.join(root, L, "workflow-registration/workflow.json")))
pre = glob.glob(os.path.join(root, L, "pre/*/storage/snapshot-pre.json"))[0]; post = glob.glob(os.path.join(root, L, "post/*/storage/snapshot-post.json"))[0]
rel = lambda p: os.path.relpath(p, root)
link = {"id": "LV-cleanup", "workflow_id": wfd["id"], "package": "me.fixture.authlab", "run": run, "role": "cleanup", "actions": ["A0005", "A0006", "A0007"], "basis": "recorded_reason",
        "effect_note": "Back, Settings, Forget test account: the owner-authorized cleanup of the account created in this session; the reasons are the agent's own words in the run",
        "evidence": [{"path": f"{L}rec/{run}/actions/actions.jsonl", "sha256": sha(f"{L}rec/{run}/actions/actions.jsonl"), "locator": "file"}],
        "effect_checks": [{"path": f"{L}rec/{run}/captures/C0009.json", "text": "Test account forgotten"}],
        "measured_scope": {"account_level": "no account keys remain: the post-run snapshot lists 0 preference keys (as before the run) and the screen showed 'Test account forgotten'. The creation of the account in storage was not itself measured (no snapshot between registration and cleanup).",
                           "file_level_differences": ["a shared_prefs directory and the preference file authlab.xml (empty: 0 keys) exist after and did not before", "cache/oat_primary (directories) were added"],
                           "system_state_differences": ["cache/oat_primary/x86_64/base.art, a compiled-code cache entry, was created by the first launch", "the directory metadata of the data directory and of cache changed"],
                           "not_measured": ["the keys the registration created (no mid-run snapshot)", "device-wide state outside the application's data"],
                           "evidence": [rel(pre), rel(post), f"{L}diff-pre-post/storage-diff.json"]}}
json.dump({"schema": "me.qa-links/1", "records": [link]}, open(out + "/live-links.json", "w"), indent=1)
print(wf["id"], run, wfd["id"])
