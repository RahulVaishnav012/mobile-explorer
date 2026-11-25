#!/usr/bin/env python3
"""Compare what the live workflows observed (the screen captured right after each workflow's last action) with the transitions defined from the fixture SOURCE before the run
(runs/dev/phase8-fixture-20261113/expected-states.json). Prints one line per transition; a mismatch is a finding, not something to adjust."""
import json, os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "mobile-explorer", "scripts"))
import me_workflow as W
V = os.path.join(ROOT, "runs", "dev", "phase8-validation-20261113", "live")
ex = {t["id"]: t for t in json.load(open(os.path.join(ROOT, "runs", "dev", "phase8-fixture-20261113", "expected-states.json")))["transitions"]}
MAP = {"gate": "gated-navigation", "login_ok": "login-success", "login_fail": "login-failure", "loss_of_access": "logout-loss-of-access", "expiry": "session-expiry",
       "register_ok": "registration", "reset_ok": "password-reset", "booking_flow": "booking"}
bad = 0
for tid, wname in MAP.items():
    rec = json.load(open(os.path.join(V, "workflows", wname, "workflow.json")))
    run = os.path.join(V, "runs", rec["source"]["run"])
    cap = W.capture_info(run, (W.transition_for(run, rec["source"]["actions"][-1]) or {}).get("to_capture"))
    texts = cap["texts"]
    vis = [t for t in ex[tid].get("postcondition_visible", []) if t not in texts]
    absn = [t for t in ex[tid].get("postcondition_absent", []) if t in texts]
    ok = not vis and not absn
    bad += not ok
    print(f"{'MATCH   ' if ok else 'MISMATCH'} {tid:15s} <- {wname:24s} capture {cap['capture']}" + ("" if ok else f" missing={vis} unexpected={absn}"))
sys.exit(1 if bad else 0)
