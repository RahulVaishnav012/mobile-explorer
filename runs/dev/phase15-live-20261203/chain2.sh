#!/bin/bash
cd "$(dirname "$0")/../../.." || exit 1
L=runs/dev/phase15-live-20261203
$L/full_run.sh nia nia-run1r $L/specs-nia 0 </dev/null > $L/out-nia-run1r.txt 2>&1
for spec in "nia nc-nia specs-nc-nia" "wdio nc-wdio specs-nc-wdio" "authlab nc-authlab specs-nc-authlab"; do
  set -- $spec; $L/full_run.sh $1 $2 $L/$3 1 </dev/null > $L/out-$2.txt 2>&1
done
echo done > $L/chain2.done
