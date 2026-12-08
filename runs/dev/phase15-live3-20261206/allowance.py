#!/usr/bin/env python3
"""Run allowance from the owner's instruction. consume KEY -> exit 0 and decrement, or exit 9 when nothing is left (no automatic replacement runs). Usage: allowance.py show | consume KEY"""
import sys, json, os
p = "runs/dev/phase15-live3-20261206/allowance.json"
d = json.load(open(p))
if sys.argv[1] == "show": print(d); sys.exit(0)
k = sys.argv[2]
if d.get(k, 0) <= 0:
    print(f"ALLOWANCE EXHAUSTED for {k}: no run without a new owner instruction"); sys.exit(9)
d[k] -= 1; json.dump(d, open(p, "w"), indent=1); os.chmod(p, 0o600); print(f"allowance {k}: {d[k]} left")
