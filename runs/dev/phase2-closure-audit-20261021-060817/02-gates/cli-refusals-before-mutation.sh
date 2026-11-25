#!/bin/bash
cd "/home/kali/Desktop/Mobile Exploration"
R=$(mktemp -d); export ME_SSH_ALIAS=no-such-host-closure-audit ME_ANDROID_SDK_ROOT=/opt/sdk; unset ME_DEVICE_SERIAL
B=/home/kali/.me-runs/me-20261021T000000-aaaaaaaa/lifecycle/backup/x/backup.json; K=/home/kali/.me-runs/me-20261021T000000-aaaaaaaa/lifecycle/apk; PKG=b3nac.injuredandroid
me(){ python3 -B mobile-explorer/scripts/me.py --runs-dir "$R" "$@" 2>/dev/null; }
run(){ label="$1"; shift; out=$(me "$@"); rc=$?; code=$(printf '%s' "$out" | tail -1 | python3 -c "import sys,json;d=json.loads(sys.stdin.read());print((d.get('error') or {}).get('code') or d.get('status'))" 2>/dev/null); echo "  [$label] exit=$rc code=$code run-dirs-created=$(ls "$R" | wc -l)"; }
echo "Real CLI with a host alias that cannot resolve ($ME_SSH_ALIAS). A refusal that reached the host would exit 69; a refusal before mutation exits 64 and creates no run directory."
echo "-- missing acknowledgment"
run "reset, no ack" reset --package $PKG --backup $B --authorize reset:$PKG
run "clean reinstall, no ack" reinstall --package $PKG --mode clean --apk-set $K --backup $B --authorize reinstall:$PKG
echo "-- mismatched acknowledgment"
run "reset, ack for the other operation" reset --package $PKG --backup $B --authorize reset:$PKG --acknowledge-recovery-limits reinstall-clean:$PKG
run "reset, ack for another package" reset --package $PKG --backup $B --authorize reset:$PKG --acknowledge-recovery-limits reset:other.app
run "reset, free-text ack" reset --package $PKG --backup $B --authorize reset:$PKG --acknowledge-recovery-limits yes
run "clean reinstall, ack for reset" reinstall --package $PKG --mode clean --apk-set $K --backup $B --authorize reinstall:$PKG --acknowledge-recovery-limits reset:$PKG
echo "-- existing gates still refuse first, even with a matching acknowledgment"
run "protected package" reset --package com.android.settings --backup $B --authorize reset:com.android.settings --acknowledge-recovery-limits reset:com.android.settings
run "authorization for another package" reset --package $PKG --backup $B --authorize reset:other.app --acknowledge-recovery-limits reset:$PKG
run "no authorization at all" reset --package $PKG --backup $B --acknowledge-recovery-limits reset:$PKG
echo "-- dry run needs no acknowledgment (reaches the host layer, then fails 69 because the host does not exist)"
run "reset --dry-run, no ack" reset --package $PKG --backup $B --authorize reset:$PKG --dry-run
echo "-- control: a correct acknowledgment passes the gate and reaches the host layer (69 = unreachable host)"
run "reset, correct ack" reset --package $PKG --backup $B --authorize reset:$PKG --acknowledge-recovery-limits reset:$PKG
echo "-- refusal text (disclosure and the exact flag):"
me reset --package $PKG --backup $B --authorize reset:$PKG | tail -1 | python3 -c "import sys,json;d=json.loads(sys.stdin.read());print('  '+d['error']['message'][:430]);print('  expected_flag:',d['error']['expected_flag'])"
