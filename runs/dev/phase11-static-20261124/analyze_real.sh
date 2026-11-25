#!/bin/bash
# usage: analyze_real.sh OUTDIR NAME...  (offline static analysis of 00-inputs/NAME with the installed tools)
cd "/home/kali/Desktop/Mobile Exploration"
export ME_ANDROID_SDK_ROOT=/home/kali/Android/Sdk
D=runs/dev/phase11-static-20261124; out=$1; shift
for n in "$@"; do
  python3 -B mobile-explorer/scripts/me.py static analyze --apk-dir $D/${IN:-00-inputs}/$n --label $n --signatures setup/policies/static-library-signatures.generic.json --out $D/$out/$n </dev/null > $D/$out/$n.out.json 2> $D/$out/$n.err
  echo "$n rc=$?"
done
