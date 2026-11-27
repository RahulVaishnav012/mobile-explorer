#!/bin/bash
cd "/home/kali/Desktop/Mobile Exploration"
export ME_ANDROID_SDK_ROOT=/home/kali/Android/Sdk
W=runs/dev/phase11-static-20261124/20-split-target
for n in "$@"; do
  python3 -B mobile-explorer/scripts/me.py static refs-check --inventory $W/analysis5/$n/inventory.json --apk-dir $W/out/$n --all </dev/null > $W/analysis5/$n.refs-all.json 2>$W/analysis5/$n.refs-all.err
  python3 -c "
import json;d=json.load(open('$W/analysis5/$n.refs-all.json'));d=d.get('result',d)
print('$n',{k:d.get(k) for k in ('total_references','checked','resolved','unresolved','not_checked')}, d.get('checked_by_kind'))"
done
