#!/bin/bash
cd "/home/kali/Desktop/Mobile Exploration"
export ME_ANDROID_SDK_ROOT=/home/kali/Android/Sdk
W=runs/dev/phase11-static-20261124/20-split-target
mkdir -p $W/analysis6/derived
for n in "$@"; do
  python3 -B mobile-explorer/scripts/me.py static analyze --apk-dir $W/out/derived/$n --label $n --signatures setup/policies/static-library-signatures.generic.json --out $W/analysis6/derived/$n </dev/null > $W/analysis6/derived/$n.out.json 2> $W/analysis6/derived/$n.err
  echo "$n rc=$?"
done
