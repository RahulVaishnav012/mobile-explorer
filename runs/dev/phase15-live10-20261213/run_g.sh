#!/bin/bash
# CONDITIONAL Group G run (inspect -> grant CAMERA -> inspect -> revoke -> verify). NOT to be started unless: H answer delivered and verified, H cleanup done, CAMERA denied, no prompt pending.
cd "$(dirname "$0")/../../.." || exit 1
L=runs/dev/phase15-live10-20261213
POL=$(python3 -c "import json,time;print(json.dumps({'schema':'me.permission-policy/1','package':'com.wdiodemoapp','serial':'emulator-5556','build_apk_sha256':'fe1d605ce099c73d93f33e5cbcb0df0bea437ce57aaaaf156b3b0fa1ca54931d','run_label':'g-run','expires_at_epoch':time.time()+14400,'agent_acknowledgement':False,'rules':[{'permission':'android.permission.CAMERA','choices':[],'set_actions':['grant','revoke'],'budget':{'prompts':0,'sets':2}}],'cleanup_scope':['permission_set revoke android.permission.CAMERA']}))")
INS="Owner instruction (twelfth step, item 3): ONE Group G run on wdiodemoapp, only after H delivered and verified the answer: inspect CAMERA, grant CAMERA, inspect, revoke CAMERA, verify; grant state, flags and app-op measured separately; no camera functionality and no full restoration claimed; no reset, no flag clearing, no replacement attempt"
W=Q1-f7579282d45dcf9c,Q1-e3546457c7ea80b4,Q1-de0b7369568d6952
$L/full_run4.sh wdio g-run $L/specs-perm-g $W '{"permission_operations": true, "persistent_state_change": true, "cleanup": true}' '{}' g-conditional "$INS" '["permission-set:com.wdiodemoapp:android.permission.CAMERA:grant", "permission-set:com.wdiodemoapp:android.permission.CAMERA:revoke"]' "" "$POL" </dev/null > $L/out-g-run.txt 2>&1
echo done > $L/g.done
