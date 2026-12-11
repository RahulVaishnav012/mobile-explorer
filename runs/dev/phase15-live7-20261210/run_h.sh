#!/bin/bash
cd "$(dirname "$0")/../../.." || exit 1
L=runs/dev/phase15-live7-20261210
export ME_ACK_TIMEOUT=21600
POL=$(python3 -c "import json,time;p=json.load(open('$L/permission-policy-h.json'));p['expires_at_epoch']=time.time()+14400;p.pop('note',None);print(json.dumps(p))")
INS=$(python3 -c "import json;print(json.load(open('$L/auth-preview/h.json'))['owner_instruction'])")
W=Q1-f7579282d45dcf9c,Q1-e3546457c7ea80b4,Q1-de0b7369568d6952
$L/full_run3.sh wdio h-fresh runs/dev/phase15-live3-20261206/specs-perm-h $W '{"permission_operations": true, "persistent_state_change": true, "cleanup": true}' '{}' h-fresh "$INS" '["permission-prompt:emulator-5556:com.wdiodemoapp:android.permission.CAMERA:allow-while-using", "permission-set:com.wdiodemoapp:android.permission.CAMERA:revoke"]' "" "$POL" </dev/null > $L/out-h-fresh.txt 2>&1
echo done > $L/h.done
