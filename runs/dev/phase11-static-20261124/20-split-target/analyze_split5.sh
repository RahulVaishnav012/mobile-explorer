#!/bin/bash
cd "/home/kali/Desktop/Mobile Exploration"
export ME_ANDROID_SDK_ROOT=/home/kali/Android/Sdk
W=runs/dev/phase11-static-20261124/20-split-target
for n in "$@"; do
  python3 -B mobile-explorer/scripts/me.py static analyze --apk-dir $W/out/$n --label $n --signatures setup/policies/static-library-signatures.generic.json --out $W/analysis5/$n </dev/null > $W/analysis5/$n.out.json 2> $W/analysis5/$n.err
  echo "$n rc=$?"
done
