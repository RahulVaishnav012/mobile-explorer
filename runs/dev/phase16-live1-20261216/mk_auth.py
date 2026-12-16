#!/usr/bin/env python3
"""Run authorization for the HoldLab case. Usage: mk_auth.py OUT LABEL INSTRUCTION_FILE HOURS [EXTRA_JSON]"""
import sys, os, json, time
sys.path.insert(0, "mobile-explorer/scripts")
import me_testgen as G
out, label, instr_f, hours = sys.argv[1:5]; extra = json.loads(sys.argv[5]) if len(sys.argv) > 5 else {}
_, specs = G.load_specs("runs/dev/phase16-live1-20261216/specs-holdlab")
s = [x for x in specs if not x.get("negative_control")][0]
a = {"schema": "me.qa-run-authorization/1", "run_label": label, "authorized_by": "owner", "owner_instruction": open(instr_f).read().strip(),
     "device": {"serial": "emulator-5556", "avd_name": "ME_Android14_API34"}, "package": "me.fixture.holdlab", "build": {"apk_sha256": "2c51521606dd27b623ab48ea75f6a6273f8c423c4ed7d4170ce52cbe5b05b57f"},
     "expires_at_epoch": int(time.time() + float(hours) * 3600), "cases": [{"case_id": s["plan"]["case_id"], "spec_sha256": s["spec_sha256"]}],
     "permitted_effects": {"persistent_state_change": False, "cleanup": False, "permission_operations": False, "network_changes": False, "swipe_gestures": False, "long_press_gestures": True},
     "data_bindings": {}, "acknowledged_dependencies": [], "retry": {"infrastructure_retry": 0, "safe_reentry": []}, "strict_dependents": False, "attested_preconditions": [], "operation_tokens": []}
a.update(extra)
with open(out, "w") as fh: json.dump(a, fh, indent=1)
os.chmod(out, 0o600); print(label, a["cases"], "expires", a["expires_at_epoch"])
