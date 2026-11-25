#!/bin/bash
cd "/home/kali/Desktop/Mobile Exploration"
D=runs/dev/phase10-storage-20261124/03-persistence-A; POL=setup/policies/storage-change-classes.generic.json
sn(){ ls $D/me-*/storage/snapshot-$1.json | head -1; }
declare -A S=( [A0]=A0-baseline-stopped [A1]=A1-running-after-launch [A2]=A2-after-force-stop [A3]=A3-running-after-restart [A2b]=A2b-after-force-stop-repeat )
for pair in "A0:A1:1-launch" "A1:A2:2-first-force-stop" "A2:A3:3-restart" "A3:A2b:4-second-force-stop" "A0:A2b:5-net-baseline-to-final"; do
  IFS=: read x y name <<< "$pair"
  echo "== $name"; python3 -B mobile-explorer/scripts/me.py storage diff --before $(sn ${S[$x]}) --after $(sn ${S[$y]}) --policy $POL --out $D/analysis/diff-$name </dev/null | python3 -c "import sys,json;d=json.loads(sys.stdin.read().splitlines()[-1]);print(d['counts'],d['counts_by_category'])"
done
