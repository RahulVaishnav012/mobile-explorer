#!/bin/bash
# One phase of one live run. Usage: live.sh APP RUNLABEL PHASE [SPECDIR NEG]   PHASE: avd | pre | launch | run | stop | post
cd "$(dirname "$0")/../../.." || exit 1
L=runs/dev/phase15-live10-20261213; . $L/env-live.sh
APP=$1; LAB=$2; PH=$3; R=$L/r-$LAB
declare -A PKG=([nia]=com.google.samples.apps.nowinandroid.demo.debug [wdio]=com.wdiodemoapp [authlab]=me.fixture.authlab [holdlab]=me.fixture.holdlab [scrolllab]=me.fixture.scrolllab)
P=${PKG[$APP]}
mkdir -p $R/pre $R/exec $R/post; chmod 700 $R
me(){ python3 -B mobile-explorer/scripts/me.py --runs-dir $1 "${@:2}" </dev/null; }
case $PH in
  avd) timeout 60 ssh -o BatchMode=yes -o ConnectTimeout=15 mobile-explorer-host '~/Android/Sdk/platform-tools/adb -s emulator-5556 emu avd name' </dev/null > $R/avd.txt 2>$R/avd.err; head -1 $R/avd.txt;;
  pre) me $R/pre status --package $P --serial emulator-5556 > $R/status-pre.json 2>$R/status-pre.err
       me $R/pre apk-info --package $P --serial emulator-5556 --from-installed > $R/apk-pre.json 2>$R/apk-pre.err
       me $R/pre platform --package $P --serial emulator-5556 > $R/platform-pre.json 2>$R/platform-pre.err
       me $R/pre permissions --package $P --serial emulator-5556 > $R/permissions-pre.json 2>$R/permissions-pre.err
       me $R/pre storage-snapshot --package $P --serial emulator-5556 --label pre --series live-$APP > $R/snap-pre.json 2>$R/snap-pre.err; echo pre-done;;
  launch) me $R/exec launch --package $P --serial emulator-5556 --authorize launch:$P > $R/launch.json 2>$R/launch.err; python3 -c "import json;d=json.load(open('$R/launch.json'));print({k:d.get(k) for k in ('ok','status','launch_outcome','exit_code','error')})";;
  run) SEL=suite; [ "$5" = "1" ] && SEL=negative-controls
       ( [ "$6" = "private" ] && { set +x; . ~/.me-private/authlab-env-20261113.sh >/dev/null 2>&1; }; me $R/exec qa run --specs $4 --authorization $R/authorization.json --authorization-ledger runs/dev/phase15-live2-20261204/ledger.jsonl --ack-timeout ${ME_ACK_TIMEOUT:-300} --engine appium --serial emulator-5556 --select $SEL > $R/qa-run.json 2>$R/qa-run.err; echo rc=$? ); python3 -c "
import json;d=json.load(open('$R/qa-run.json'));print({k:d.get(k) for k in ('ok','status','run_id','run_dir','exit_code')}); print(json.dumps(d.get('summary'))[:700])";;
  stop) me $R/exec stop --package $P --serial emulator-5556 --authorize stop:$P > $R/stop.json 2>$R/stop.err; python3 -c "import json;d=json.load(open('$R/stop.json'));print({k:d.get(k) for k in ('ok','status','exit_code','error')}, json.dumps(d.get('result'))[:260])";;
  post) me $R/post status --package $P --serial emulator-5556 > $R/status-post.json 2>$R/status-post.err
        me $R/post permissions --package $P --serial emulator-5556 > $R/permissions-post.json 2>$R/permissions-post.err
        me $R/post storage-snapshot --package $P --serial emulator-5556 --label post-stopped --series live-$APP > $R/snap-post.json 2>$R/snap-post.err; echo post-done;;
esac
