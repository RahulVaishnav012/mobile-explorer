#!/usr/bin/env python3
"""Before device contact: build each run authorization into a preview directory and check it against the owner's message (app, device, build, cases and spec hashes, effects, attempt allowance). Prints a table; exit 1 on any mismatch."""
import json, os, subprocess, sys
L2 = "runs/dev/phase15-live2-20261204"; os.makedirs(L2 + "/auth-preview", exist_ok=True)
INST = {"C": "Owner instruction (third live step, item 2, Group C): ONE rerun of the approved AuthLab registration case Q3-a5bdb816a148696e rev 03666240..4855 with the corrected account-reference typing path; launch, Sign up, ME_FIX_EMAIL and ME_FIX_PW via private references, Register once, measure state, approved Back/Settings/Forget test account cleanup, verify predicates, stop; no reset, reinstall, existing-account deletion or retry",
        "D": "Owner instruction (third live step, item 3, Group D): ONE run with corrected specs N1 54ed2853..09ac and N2 ae35b32b..82d789: one downward scroll and one scroll-until-UI sequence of at most six gestures on the interests:topics container; UI inferred; honest stop outcome",
        "E": "Owner instruction (third live step, item 4, Group E): ONE run of corrected spec 029bd780..ec41: approved Swipe navigation plus one left swipe 0.6 on the card containing FULLY OPEN SOURCE; no additional gestures",
        "F": "Owner instruction (third live step, item 5, Group F): ONE run on the installed HoldLab build: launch, approved base tap Q1-ea54e4b9752b70ab rev 5c6dde4e..17dd1, long-press Hold me 800 ms, assertions, system Back, dismissal assertions, stop; never select Option A or B; no uninstall or replacement"}
RUNS = {"C": ("authlab", "specs-authlab-c", "Q3-a5bdb816a148696e", {"persistent_state_change": True, "cleanup": True}, {"account:reg-email": "env:ME_FIX_EMAIL", "account:reg-password": "env:ME_FIX_PW"}, "c-corrected", "me.fixture.authlab", "6f354650cf185de9c6dfd606c86832d62a29cb53e91def2b30b3d8f2f93fc996", {"Q3-a5bdb816a148696e": "e72acbf7d64d16a8a9bd336fa206b82c2d58d1e53bf109f26cad006af6f2c58c"}),
        "D": ("nia", "specs-nia-d2", "Q1-1733ca355ac07578,Q1-a2aa2f2197d25ebc", {}, {}, "d-corrected", "com.google.samples.apps.nowinandroid.demo.debug", "5a3ac7e9f65050e747ca84d9fcb5455731ec948a5891ad8724bdaba2e7803004", {"Q1-1733ca355ac07578": "54ed285311fbde069ad19d9147eb00fe946a94c6f17060d47689b4afc4d809ac", "Q1-a2aa2f2197d25ebc": "ae35b32bd37e188365243f7334eb1dd927ecc3b211156468fcc6484cef82d789"}),
        "E": ("wdio", "specs-wdio-e2", "Q1-f7579282d45dcf9c", {"swipe_gestures": True, "persistent_state_change": True}, {}, "e-corrected", "com.wdiodemoapp", "fe1d605ce099c73d93f33e5cbcb0df0bea437ce57aaaaf156b3b0fa1ca54931d", {"Q1-f7579282d45dcf9c": "029bd78061a739ad415eac79bc1c6781d483b32946431cdea93668a3b8d5ec41"}),
        "F": ("holdlab", "specs-holdlab-f", "Q1-ea54e4b9752b70ab", {"long_press_gestures": True}, {}, "f-holdlab", "me.fixture.holdlab", "2c51521606dd27b623ab48ea75f6a6273f8c423c4ed7d4170ce52cbe5b05b57f", {"Q1-ea54e4b9752b70ab": "6357e9812fd34aa79cddddf2df80c8144a3a96330e8eb878304edcd40d108959"})}
allow = json.load(open(L2 + "/allowance.json")); bad = 0
for g, (app, spec, cases, eff, bind, key, pkg, apk, hashes) in RUNS.items():
    out = f"{L2}/auth-preview/{g}.json"
    subprocess.run(["python3", "-B", L2 + "/mk_auth2.py", os.getcwd(), app, f"{L2}/{spec}", "preview-" + g, out, INST[g], json.dumps(eff), json.dumps(bind), cases], check=True, capture_output=True, stdin=subprocess.DEVNULL)
    a = json.load(open(out))
    chk = {"device": a["device"] == {"serial": "emulator-5556", "avd_name": "ME_Android14_API34"}, "package": a["package"] == pkg, "build": a["build"]["apk_sha256"] == apk, "cases+hashes+order": [(c["case_id"], c["spec_sha256"]) for c in a["cases"]] == [(i, hashes[i]) for i in cases.split(",")],
           "effects": {k for k, v in a["permitted_effects"].items() if v} == set(eff), "bindings": a["data_bindings"] == bind, "no token/operation": a["operation_tokens"] == [], "no retry": a["retry"]["infrastructure_retry"] == 0 and not a["retry"]["safe_reentry"],
           "owner_instruction quoted": g and INST[g][:40] in a["owner_instruction"], "allowance left == 1": allow.get(key) == 1}
    ok = all(chk.values()); bad += 0 if ok else 1
    print(g, "ALIGNED" if ok else "MISMATCH", {k: v for k, v in chk.items() if not v})
print("H, G, I allowances:", allow["h"], allow["g"], allow["i"], "| NIA replacement:", allow["nia-replacement-runs"])
sys.exit(1 if bad else 0)
