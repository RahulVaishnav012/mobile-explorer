#!/bin/bash
# O1 read-only preconditions (no token, nothing is changed). Usage: pre.sh
cd "$(dirname "$0")/../../.." || exit 1
R=runs/dev/phase15-o1-20261203; . $R/env-o1.sh; export ME_DEVICE_SERIAL=emulator-5556
P=com.wdiodemoapp
me(){ python3 -B mobile-explorer/scripts/me.py --runs-dir $R/pre "$@" </dev/null; }
mkdir -p $R/pre
me status --package $P --serial emulator-5556 > $R/status.json 2>$R/status.err
me apk-info --package $P --serial emulator-5556 --from-installed > $R/apk.json 2>$R/apk.err
me platform --package $P --serial emulator-5556 > $R/platform.json 2>$R/platform.err
me permissions --package $P --serial emulator-5556 > $R/permissions.json 2>$R/permissions.err
python3 - $R <<'PY'
import json,sys,os
R=sys.argv[1]
for n in ("status","apk","platform","permissions"):
    try: d=json.load(open(f"{R}/{n}.json"))
    except Exception as e: print(n,"ERR",e, open(f"{R}/{n}.err").read()[:200]); continue
    print(n,json.dumps({k:d.get(k) for k in ("ok","error","exit_code") if d.get(k) is not None})[:300])
PY
