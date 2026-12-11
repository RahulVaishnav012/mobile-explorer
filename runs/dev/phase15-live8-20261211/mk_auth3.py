#!/usr/bin/env python3
"""One run authorization bound to spec hashes. Usage: mk_auth2.py ROOT APP SPECDIR LABEL OUT INSTRUCTION EFFECTS_JSON BINDINGS_JSON CASE_ORDER_CSV"""
import sys, os, json
root, app, specdir, label, outp, instr, eff, bind, order = sys.argv[1:10]; tokens = json.loads(sys.argv[10]) if len(sys.argv) > 10 else []; policy = json.loads(sys.argv[11]) if len(sys.argv) > 11 and sys.argv[11] else None
sys.path.insert(0, os.path.join(root, "mobile-explorer", "scripts"))
import me_testgen as G
PKG = {"nia": "com.google.samples.apps.nowinandroid.demo.debug", "wdio": "com.wdiodemoapp", "authlab": "me.fixture.authlab", "holdlab": "me.fixture.holdlab", "scrolllab": "me.fixture.scrolllab"}
APK = {"nia": "5a3ac7e9f65050e747ca84d9fcb5455731ec948a5891ad8724bdaba2e7803004", "wdio": "fe1d605ce099c73d93f33e5cbcb0df0bea437ce57aaaaf156b3b0fa1ca54931d", "authlab": "6f354650cf185de9c6dfd606c86832d62a29cb53e91def2b30b3d8f2f93fc996", "holdlab": "2c51521606dd27b623ab48ea75f6a6273f8c423c4ed7d4170ce52cbe5b05b57f", "scrolllab": "da29a7c1671090500a14f9b4da866c07a81a1b27bd454e4ad1fc1751ad09f82b"}
_, specs = G.load_specs(specdir)
ids = order.split(",")
rows = sorted([s for s in specs if not s.get("negative_control") and s["plan"]["case_id"] in ids], key=lambda s: ids.index(s["plan"]["case_id"]))
assert [r["plan"]["case_id"] for r in rows] == ids, "the spec set does not contain exactly the ordered cases"
effects = {"persistent_state_change": False, "cleanup": False, "permission_operations": False, "network_changes": False, "swipe_gestures": False, "long_press_gestures": False}; effects.update(json.loads(eff))
a = {"schema": "me.qa-run-authorization/1", "run_label": label, "authorized_by": "owner", "owner_instruction": instr, "device": {"serial": "emulator-5556", "avd_name": "ME_Android14_API34"}, "package": PKG[app], "build": {"apk_sha256": APK[app]}, "expires_at_epoch": None,
     "cases": [{"case_id": r["plan"]["case_id"], "spec_sha256": r["spec_sha256"]} for r in rows], "permitted_effects": effects, "data_bindings": json.loads(bind), "acknowledged_dependencies": [], "retry": {"infrastructure_retry": 0, "safe_reentry": []}, "strict_dependents": False, "attested_preconditions": [], "operation_tokens": tokens}
if policy:
    a["permission_policy"] = policy
with open(outp, "w") as fh: json.dump(a, fh, indent=1)
os.chmod(outp, 0o600)
print(label, [(c["case_id"], c["spec_sha256"][:12]) for c in a["cases"]], "effects on:", [k for k, v in effects.items() if v])
