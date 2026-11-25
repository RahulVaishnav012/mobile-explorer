import sys, json, os, re
MASKED = [v for k, v in os.environ.items() if k.startswith('ME_FIX_') and v]
_print = print
def print(*a, **k):
    t = ' '.join(str(x) for x in a)
    for v in MASKED:
        t = t.replace(v, '<secret>')
    _print(t, **k)

raw = sys.stdin.read()
try:
    d = json.loads(raw)
except Exception:
    print(raw[:800]); sys.exit()
dg = d.get("digest")
print({k: d.get(k) for k in ("ok", "verdict", "outcome", "effect", "from_state", "to_state", "new_state", "note", "refusal", "stopped", "reached", "error", "gesture", "result_class") if d.get(k) is not None})
if d.get("plan") is not None: print("plan:", d["plan"])
if d.get("executed"): print("executed:", [(x["step"], x["kind"], x["ok"]) for x in d["executed"]])
if dg:
    print("v", dg["version"], "state", dg["state_ref"], "new" if dg["new_state"] else "", "win", dg["window"]["kind"], "kbd", dg["keyboard"], "perm", dg["permission_dialog"], "dialog", dg["dialog"] and dg["dialog"]["supported"])
    for e in dg["elements"]: print("  ", e["id"], repr(e["label"]), e["class"], e["container"], e["verdict"], ("auth=" + str(e.get("scoped_auth"))) if e.get("scoped_auth") else "", "tried=" + str(e["tried"]) if e["tried"] else "")
    print("  texts", dg["texts"][:10]); print("  containers", [(c["id"], c["coverage"]["gestures"], c["coverage"]["stop"]) for c in dg["containers"]]); print("  frontier_here", dg["frontier_here"], "view", dg["evidence"]["view"])
