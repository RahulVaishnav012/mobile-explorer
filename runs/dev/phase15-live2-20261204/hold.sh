#!/bin/bash
# O1 steps. Usage: o1.sh launch | start | look | act RUN ACTION ELEMENT VERSION SEEN "reason" | agentstop RUN | stop | post
cd "$(dirname "$0")/../../.." || exit 1
R=runs/dev/phase15-live2-20261204/hold-rec; . runs/dev/phase15-live2-20261204/env-live.sh; export ME_DEVICE_SERIAL=emulator-5556
P=me.fixture.holdlab
me(){ python3 -B mobile-explorer/scripts/me.py --runs-dir $R/s "$@" </dev/null; }
mkdir -p $R/s
case $1 in
  launch) me launch --package $P --serial emulator-5556 --authorize launch:$P > $R/launch.json 2>$R/launch.err; python3 -c "import json;d=json.load(open('$R/launch.json'));print({k:d.get(k) for k in ('ok','status','launch_outcome','exit_code','error')})";;
  start) me agent start --package $P --serial emulator-5556 --authorized > $R/agent-start.json 2>$R/agent-start.err; cat $R/agent-start.json | head -c 700;;
  look) N=$(ls $R/look-*.json 2>/dev/null | wc -l); N=$((N+1)); me agent look --run "$2" > $R/look-$N.json 2>$R/look-$N.err
    python3 - $R/look-$N.json <<'PY'
import json,sys
d=json.load(open(sys.argv[1])); g=d.get("digest") or {}
print("look-file",sys.argv[1]); print("version",g.get("version"),"state",g.get("state_ref"),"dialog",g.get("dialog"),"perm",g.get("permission_dialog"),"window",(g.get("window") or {}).get("kind"))
print("texts",g.get("texts"))
print([(e["id"],e["label"],e.get("class","")[-12:],e["verdict"][:20]) for e in g.get("elements",[])])
print("view",(g.get("evidence") or {}).get("view"))
PY
    ;;
  act) N=$(ls $R/act-*.json 2>/dev/null | wc -l); N=$((N+1)); args=(--run "$2" --action "$3" --version "$5" --seen "$6" --reason "$7"); [ -n "$4" ] && [ "$4" != "-" ] && args+=(--element "$4")
    me agent act "${args[@]}" > $R/act-$N.json 2>$R/act-$N.err
    python3 - $R/act-$N.json <<'PY'
import json,sys
d=json.load(open(sys.argv[1]))
print("act-file",sys.argv[1]); print(json.dumps({k:d.get(k) for k in ("ok","verdict","outcome","action","exit_code","error") if d.get(k) is not None})[:600])
g=d.get("digest") or {}
print("version",g.get("version"),"state",g.get("state_ref"),"dialog",g.get("dialog"),"perm",g.get("permission_dialog"),"window",(g.get("window") or {}).get("kind"))
print("texts",g.get("texts"))
print([(e["id"],e["label"],e.get("class","")[-12:],e["verdict"][:20]) for e in g.get("elements",[])])
print("view",(g.get("evidence") or {}).get("view"))
PY
    ;;
  agentstop) me agent end --run "$2" > $R/agent-stop.json 2>$R/agent-stop.err; head -c 600 $R/agent-stop.json;;
  stop) me stop --package $P --serial emulator-5556 --authorize stop:$P > $R/stop.json 2>$R/stop.err; python3 -c "import json;d=json.load(open('$R/stop.json'));print({k:d.get(k) for k in ('ok','status','exit_code','error')}, json.dumps(d.get('result'))[:300])";;
  post) me status --package $P --serial emulator-5556 > $R/post-status.json 2>$R/post-status.err; me permissions --package $P --serial emulator-5556 > $R/post-permissions.json 2>$R/post-permissions.err; me platform --package $P --serial emulator-5556 > $R/post-platform.json 2>$R/post-platform.err; echo done;;
esac
