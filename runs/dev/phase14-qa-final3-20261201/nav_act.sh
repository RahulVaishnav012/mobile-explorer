#!/bin/bash
# usage: nav_act.sh TAG RUN ACTION ELEMENT VERSION SEEN "reason"   (one agent action; response saved to act-TAG-N.json)
cd "$(dirname "$0")/../../.." || exit 1
R=runs/dev/phase14-qa-final3-20261201; . $R/env-nav.sh; export ME_DEVICE_SERIAL=emulator-5556
T=$1; RUN=$2
args=(--run $RUN --action "$3" --version "$5" --seen "$6" --reason "$7")
[ -n "$4" ] && [ "$4" != "-" ] && args+=(--element "$4")
N=$(ls $R/act-$T-*.json 2>/dev/null | wc -l); N=$((N+1))
python3 -B mobile-explorer/scripts/me.py --runs-dir $R/$T agent act "${args[@]}" </dev/null > $R/act-$T-$N.json 2>$R/act-$T-$N.err
python3 - "$R/act-$T-$N.json" <<'PY'
import json,sys
d=json.load(open(sys.argv[1]))
print(json.dumps({k:d.get(k) for k in ("ok","verdict","outcome","action","to_state","new_state","exit_code","error") if d.get(k) is not None})[:600])
g=d.get("digest") or {}
print("version",g.get("version"),"state",g.get("state_ref"),"dialog",g.get("dialog"),"perm",g.get("permission_dialog"),"window",(g.get("window") or {}).get("kind"))
print("texts",g.get("texts"))
print([(e["id"],e["label"],e["verdict"][:24]) for e in g.get("elements",[])])
print("view",(g.get("evidence") or {}).get("view"))
PY
