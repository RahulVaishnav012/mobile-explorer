#!/usr/bin/env python3
"""Write one run authorization bound to spec hashes, exact cases, order and device. Usage: mk_auth.py ROOT APP SPECDIR NEGATIVE(0|1) RUN_LABEL OUT"""
import sys, os, json
root, app, specdir, neg, label, outp = sys.argv[1:7]
sys.path.insert(0, os.path.join(root, "mobile-explorer", "scripts"))
import me_testgen as G
PKG = {"nia": "com.google.samples.apps.nowinandroid.demo.debug", "wdio": "com.wdiodemoapp", "authlab": "me.fixture.authlab"}
APK = {"nia": "5a3ac7e9f65050e747ca84d9fcb5455731ec948a5891ad8724bdaba2e7803004", "wdio": "fe1d605ce099c73d93f33e5cbcb0df0bea437ce57aaaaf156b3b0fa1ca54931d", "authlab": "6f354650cf185de9c6dfd606c86832d62a29cb53e91def2b30b3d8f2f93fc996"}
ORDER = {"nia": ["Q1-1733ca355ac07578", "Q1-a2aa2f2197d25ebc", "Q1-4a9e26dc650b8fd9"], "wdio": ["Q1-ad3b52fea9f021a1", "Q1-37df9e7121d247df", "Q1-e70c417ca75d434a"], "authlab": ["Q1-e44d627e091599fe"]}
_, specs = G.load_specs(specdir)
want_neg = neg == "1"
sel = [s for s in specs if bool(s.get("negative_control")) == want_neg]
order = ORDER[app]
rows = sorted(sel, key=lambda s: order.index(s["plan"]["case_id"]))
a = {"schema": "me.qa-run-authorization/1", "run_label": label, "authorized_by": "owner (Phase 15 live-step authorization message: navigation only, regression-consistency; no typing, submission, toggles, account changes, permission answers, network changes, reset, reinstall or other gestures)" + (" [NEGATIVE CONTROL: deliberately faulty twin, expected result fail]" if want_neg else ""),
     "device": {"serial": "emulator-5556", "avd_name": "ME_Android14_API34"}, "package": PKG[app], "build": {"apk_sha256": APK[app]}, "expires_at_epoch": None,
     "cases": [{"case_id": s["plan"]["case_id"], "spec_sha256": s["spec_sha256"]} for s in rows],
     "permitted_effects": {"persistent_state_change": False, "cleanup": False, "permission_operations": False, "network_changes": False, "swipe_gestures": False, "long_press_gestures": False},
     "data_bindings": {}, "acknowledged_dependencies": [], "retry": {"infrastructure_retry": 0, "safe_reentry": []}, "strict_dependents": False, "attested_preconditions": [], "operation_tokens": []}
with open(outp, "w") as fh: json.dump(a, fh, indent=1)
os.chmod(outp, 0o600)
print(label, [(c["case_id"], c["spec_sha256"][:12]) for c in a["cases"]])
