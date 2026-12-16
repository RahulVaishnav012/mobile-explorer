#!/usr/bin/env python3
"""Stage allowance from the owner's instruction (maximums, not requirements). show | consume KEY. No automatic replacement."""
import sys, json, os
p = "runs/dev/phase16-live1-20261216/allowance.json"
d = json.load(open(p))
if sys.argv[1] == "show": print(d); sys.exit(0)
k = sys.argv[2]
if d.get(k, 0) <= 0:
    print(f"ALLOWANCE EXHAUSTED for {k}: nothing without a new owner instruction"); sys.exit(9)
d[k] -= 1; json.dump(d, open(p, "w"), indent=1); os.chmod(p, 0o600); print(f"allowance {k}: {d[k]} left")
