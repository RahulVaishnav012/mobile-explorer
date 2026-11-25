#!/bin/bash
cd "/home/kali/Desktop/Mobile Exploration"
export ME_ANDROID_SDK_ROOT=/home/kali/Android/Sdk
D=runs/dev/phase11-static-20261124
for pair in "13-real-final2/injured:10-real-apks/00-inputs/injured" "13-real-final2/noor:10-real-apks/00-inputs/noor" "14-fixtures-final/netlab:00-inputs/netlab" "14-fixtures-final/statelab:00-inputs/statelab" "14-fixtures-final/authlab:00-inputs/authlab" "14-fixtures-final/nia:00-inputs/nia"; do
  r=${pair%%:*}; a=${pair##*:}; n=$(basename $r)
  python3 -B mobile-explorer/scripts/me.py static refs-check --help </dev/null >/dev/null 2>&1
  python3 -B mobile-explorer/scripts/me.py static refs-check --inventory $D/$r/inventory.json --apk-dir $D/$a --all </dev/null > $D/$(dirname $r)/$n.refs-all.json 2>$D/$(dirname $r)/$n.refs-all.err
  echo "$n rc=$?"; python3 -c "
import json;d=json.load(open('$D/$(dirname $r)/$n.refs-all.json'));d=d.get('result',d)
print({k:d.get(k) for k in ('total_references','checked','resolved','unresolved','not_checked')})"
done
