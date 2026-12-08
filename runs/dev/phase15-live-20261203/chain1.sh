#!/bin/bash
cd "$(dirname "$0")/../../.." || exit 1
L=runs/dev/phase15-live-20261203
for spec in "wdio wdio-run1 specs-wdio" "wdio wdio-run2 specs-wdio" "authlab authlab-run1 specs-authlab" "authlab authlab-run2 specs-authlab"; do
  set -- $spec; $L/full_run.sh $1 $2 $L/$3 0 </dev/null > $L/out-$2.txt 2>&1
done
echo CHAIN1-DONE > $L/chain1.done
