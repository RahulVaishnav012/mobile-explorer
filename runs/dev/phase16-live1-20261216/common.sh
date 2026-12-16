cd "/home/kali/Desktop/Mobile Exploration" || exit 1
export ME_SSH_ALIAS=mobile-explorer-host ME_ANDROID_SDK_ROOT=/home/kali/Android/Sdk ME_DEVICE_SERIAL=emulator-5556
D=runs/dev/phase16-live1-20261216; RUNS=$D/runs; P=me.fixture.holdlab
me(){ python3 -B mobile-explorer/scripts/me.py --runs-dir $RUNS "$@" </dev/null; }
avd(){ timeout 60 ssh -o BatchMode=yes -o ConnectTimeout=15 mobile-explorer-host '~/Android/Sdk/platform-tools/adb -s emulator-5556 emu avd name' </dev/null 2>&1 | head -1; }
# read-only preflight into $D/$1/ (no lock, nothing changes on the device)
preflight(){ L=$1; mkdir -p -m 700 $D/$L; avd > $D/$L/avd.txt; cat $D/$L/avd.txt
  me status --package $P --serial emulator-5556 > $D/$L/status.json 2>$D/$L/status.err
  me apk-info --package $P --serial emulator-5556 --from-installed > $D/$L/apk.json 2>$D/$L/apk.err
  me platform --package $P --serial emulator-5556 > $D/$L/platform.json 2>$D/$L/platform.err
  python3 -B - $D/$L <<'PY'
import json,sys,re
d=sys.argv[1]
st=json.load(open(d+"/status.json")); ap=json.load(open(d+"/apk.json"))
ps=st.get("post_state") or {}
print("status ok:",st.get("ok"),"installed:",ps.get("installed"),"pids:",ps.get("pids"),"foreground:",ps.get("foreground"))
txt=json.dumps(ap)
print("apk hash seen:", "2c51521606dd27b623ab48ea75f6a6273f8c423c4ed7d4170ce52cbe5b05b57f" in txt)
PY
}

# read-only host snapshot (lock dir, adb forwards, run dirs); nothing is changed
hoststate(){ L=$1; mkdir -p -m 700 $D/$L; timeout 60 ssh -o BatchMode=yes -o ConnectTimeout=15 mobile-explorer-host 'echo "--locks"; ls -la ~/.me-locks 2>&1; for f in ~/.me-locks/emulator-5556/meta; do [ -f $f ] && cat $f; done; echo "--forwards"; ~/Android/Sdk/platform-tools/adb forward --list 2>&1; echo "--me-runs"; ls ~/.me-runs 2>&1 | tail -5; echo "--procs-with-ME_RUN_ID"; for e in /proc/[0-9]*/environ; do grep -qaz "^ME_RUN_ID=" $e 2>/dev/null && echo ${e%/environ}; done 2>/dev/null' </dev/null > $D/$L/hoststate.txt 2>&1; cat $D/$L/hoststate.txt; }
