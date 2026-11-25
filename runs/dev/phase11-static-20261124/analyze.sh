#!/bin/bash
# usage: analyze.sh NAME   -> 03-analysis/NAME/ (offline static analysis of 00-inputs/NAME with the installed tools; cross-check with dexdump when present)
cd "/home/kali/Desktop/Mobile Exploration"
export ME_ANDROID_SDK_ROOT=/home/kali/Android/Sdk
D=runs/dev/phase11-static-20261124
python3 -B mobile-explorer/scripts/me.py static analyze --apk-dir $D/00-inputs/$1 --label $1 --signatures setup/policies/static-library-signatures.generic.json --out $D/03-analysis/$1 </dev/null > $D/03-analysis/$1.out.json 2> $D/03-analysis/$1.err
echo "$1 done rc=$?" >> $D/03-analysis/progress.log
