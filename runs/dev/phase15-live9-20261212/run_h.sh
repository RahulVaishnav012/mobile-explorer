#!/bin/bash
cd "$(dirname "$0")/../../.." || exit 1
L=runs/dev/phase15-live9-20261212
export ME_ACK_TIMEOUT=21600
POL=$(python3 -c "import json,time;p=json.load(open('runs/dev/phase15-live7-20261210/permission-policy-h.json'));p['expires_at_epoch']=time.time()+14400;p['run_label']='h-attempt';p.pop('note',None);print(json.dumps(p))")
INS="Owner instruction (eleventh step, item 4): ONE fresh H attempt on wdiodemoapp with the accepted baseline (CAMERA denied, USER_SET, denied_by_user, app-op ignore): approved navigation, one camera-switch trigger tap, fresh inspection and screenshot, the agent views the image, guarded allow-while-using only if uniquely offered and unchanged, through the supported approval, one revoke after a verified grant, final checks; one Back only if a prompt remains pending; no Only this time, no data reset or flag clearing, no further prompt trigger"
W=Q1-f7579282d45dcf9c,Q1-e3546457c7ea80b4,Q1-de0b7369568d6952
$L/full_run4.sh wdio h-attempt runs/dev/phase15-live9-20261212/specs-perm-h $W '{"permission_operations": true, "persistent_state_change": true, "cleanup": true}' '{}' h-attempt "$INS" '["permission-prompt:emulator-5556:com.wdiodemoapp:android.permission.CAMERA:allow-while-using", "permission-set:com.wdiodemoapp:android.permission.CAMERA:revoke"]' "" "$POL" </dev/null > $L/out-h-attempt.txt 2>&1
echo done > $L/h.done
