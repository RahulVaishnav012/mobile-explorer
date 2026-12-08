#!/bin/bash
cd "$(dirname "$0")/../../.." || exit 1
L=runs/dev/phase15-live3-20261206
export ME_ACK_TIMEOUT=21600
ins(){ python3 -c "import json;print(json.load(open('$L/auth-preview/$1.json'))['owner_instruction'])"; }
W=Q1-f7579282d45dcf9c,Q1-e3546457c7ea80b4,Q1-de0b7369568d6952
$L/full_run3.sh wdio h-prompt $L/specs-perm-h $W '{"permission_operations": true, "persistent_state_change": true, "cleanup": true}' '{}' h-prompt "$(ins H)" '["permission-prompt:emulator-5556:com.wdiodemoapp:android.permission.CAMERA:allow-while-using", "permission-set:com.wdiodemoapp:android.permission.CAMERA:revoke"]' </dev/null > $L/out-h-prompt.txt 2>&1
echo done > $L/run_h.done
