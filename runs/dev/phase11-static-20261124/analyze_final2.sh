#!/bin/bash
cd "/home/kali/Desktop/Mobile Exploration"
export ME_ANDROID_SDK_ROOT=/home/kali/Android/Sdk
D=runs/dev/phase11-static-20261124
for n in "$@"; do
  python3 -B mobile-explorer/scripts/me.py static analyze --apk-dir $D/00-inputs/$n --label $n --signatures setup/policies/static-library-signatures.generic.json --out $D/06-analysis-final/$n </dev/null > $D/06-analysis-final/$n.out.json 2> $D/06-analysis-final/$n.err
  echo "$n done rc=$?" >> $D/06-analysis-final/progress.log
done
