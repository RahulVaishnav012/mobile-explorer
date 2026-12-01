#!/bin/bash
# usage: act.sh ACTION ELEMENT VERSION SEEN "reason"   (one agent action; output to act-N.json, secrets never printed)
cd "$(dirname "$0")/../../.." || exit 1
L=runs/dev/phase14-qa-live-20261201; RUN=$L/rec/me-20261201T002226-1e292a0d
. $L/env-live.sh
args=(--run $RUN --action "$1" --version "$3" --seen "$4" --reason "$5")
[ -n "$2" ] && [ "$2" != "-" ] && args+=(--element "$2")
N=$(ls $L/act-*.json 2>/dev/null | wc -l); N=$((N+1))
python3 -B mobile-explorer/scripts/me.py --runs-dir $L/rec agent act "${args[@]}" </dev/null > $L/act-$N.json 2>$L/act-$N.err
python3 - "$L/act-$N.json" <<'PY'
import json,sys
d=json.load(open(sys.argv[1])); r=d.get("result") or d
print(json.dumps({k:d.get(k) for k in ("ok","verdict","outcome","action","exit_code","error","note") if d.get(k) is not None})[:700])
dg=d.get("digest") or {}
print("version",dg.get("version"),"state",dg.get("state_ref"),"new",dg.get("new_state"),"texts",dg.get("texts"))
print([(e["id"],"(editable: label not shown)" if e.get("editable") else e["label"],e["verdict"][:28],e.get("scoped_auth")) for e in dg.get("elements",[])])
print("view",(dg.get("evidence") or {}).get("view"))
PY
