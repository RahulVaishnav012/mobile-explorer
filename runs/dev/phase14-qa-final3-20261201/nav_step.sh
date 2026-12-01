#!/bin/bash
# One lifecycle step. Usage: nav_step.sh TAG PACKAGE STEP   (STEP: snap-pre | launch | stop | snap-post | platform-post)
cd "$(dirname "$0")/../../.." || exit 1
R=runs/dev/phase14-qa-final3-20261201; . $R/env-nav.sh; export ME_DEVICE_SERIAL=emulator-5556
T=$1; P=$2; S=$3
me(){ python3 -B mobile-explorer/scripts/me.py --runs-dir $R/$T "$@" </dev/null; }
case $S in
  snap-pre) me storage-snapshot --package $P --serial emulator-5556 --label pre --series one-$T > $R/$T-snap-pre.json 2>$R/$T-snap-pre.err;;
  snap-post) me storage-snapshot --package $P --serial emulator-5556 --label post-stopped --series one-$T > $R/$T-snap-post.json 2>$R/$T-snap-post.err;;
  launch) me launch --package $P --serial emulator-5556 --authorize launch:$P > $R/$T-launch.json 2>$R/$T-launch.err;;
  stop) me stop --package $P --serial emulator-5556 --authorize stop:$P > $R/$T-stop.json 2>$R/$T-stop.err;;
  platform-post) me platform --package $P --serial emulator-5556 > $R/$T-platform-post.json 2>$R/$T-platform-post.err;;
esac
python3 - "$R/$T-$S.json" <<'PY'
import json,sys
try: d=json.load(open(sys.argv[1]))
except Exception as e: print("ERR",e); sys.exit()
print(json.dumps({k:d.get(k) for k in ("ok","command","status","launch_outcome","exit_code","error") if d.get(k) is not None})[:500]); print(json.dumps(d.get("result") or {})[:300])
PY
