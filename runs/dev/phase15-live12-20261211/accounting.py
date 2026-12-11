#!/usr/bin/env python3
"""Three separate counters, all auditable in accounting.jsonl. RULES (fixed for this step; not to be changed silently):
 1. PREPARATION / PREFLIGHT checks (device, AVD, identity, build, spec hashes, authorization alignment, read-only state): logged, pass or fail; they consume NOTHING.
 2. LIVE EXECUTION ATTEMPTS: a run that enters its live execution lifecycle (the launch is about to start) consumes its allowance, whatever happens afterwards (blocked, infrastructure-failed, interrupted). A retry of an eligible read-only observation stays inside the same run.
 3. DELIVERED actions and gestures: counted from the run's own records, apart from attempts and from preflight.
Usage: accounting.py preflight LABEL pass|fail DETAIL | consume KEY LABEL | deliveries LABEL RESULTS_JSONL_DIR | show"""
import sys, json, os, time, glob
L = "runs/dev/phase15-live12-20261211"; A = L + "/allowance.json"; J = L + "/accounting.jsonl"
def log(**kw):
    with open(J, "a") as fh: fh.write(json.dumps(dict(kw, at=time.strftime("%Y-%m-%dT%H:%M:%S%z")), sort_keys=True) + "\n")
    os.chmod(J, 0o600)
c = sys.argv[1]
if c == "preflight":
    log(category="preflight", run=sys.argv[2], result=sys.argv[3], detail=" ".join(sys.argv[4:])[:300], consumed=False); print("preflight", sys.argv[2], sys.argv[3])
elif c == "consume":
    d = json.load(open(A)); k = sys.argv[2]
    if d.get(k, 0) <= 0: log(category="attempt", run=sys.argv[3], key=k, result="refused: allowance exhausted"); print("ALLOWANCE EXHAUSTED", k); sys.exit(9)
    d[k] -= 1; json.dump(d, open(A, "w"), indent=1); os.chmod(A, 0o600); log(category="attempt", run=sys.argv[3], key=k, result="consumed on entering the live execution lifecycle", remaining=d[k]); print("allowance", k, d[k], "left")
elif c == "deliveries":
    lab, root = sys.argv[2], sys.argv[3]
    fs = [f for f in glob.glob(root + "/exec/summary.json")]
    s = json.load(open(fs[0])) if fs else {}
    log(category="delivery", run=lab, **(s.get("delivery_counts") or {"actions_delivered": None, "gestures_delivered": None}), observation_retries=s.get("observation_retries"))
    print("deliveries", lab, s.get("delivery_counts"), "retries", len(s.get("observation_retries") or []))
elif c == "show":
    print(open(A).read()); print(open(J).read() if os.path.exists(J) else "")
