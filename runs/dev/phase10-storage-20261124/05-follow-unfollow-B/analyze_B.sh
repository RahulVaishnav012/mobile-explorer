#!/bin/bash
cd "/home/kali/Desktop/Mobile Exploration"
D=runs/dev/phase10-storage-20261124/05-follow-unfollow-B; POL=setup/policies/storage-change-classes.generic.json; RUN=$D/me-20261124T013704-ab7d7d6f
sn(){ ls $D/me-*/storage/snapshot-$1.json | head -1; }
B0=$(sn B0-before-idle); B1=$(sn B1-before-following); B2=$(sn B2-after-follow-confirmed); B3=$(sn B3-after-unfollow-confirmed); B4=$(sn B4-final-after-force-stop)
mkdir -p $D/analysis
ME="python3 -B mobile-explorer/scripts/me.py storage"
$ME attribute --control-from $B0 --control-to $B1 --action-from $B1 --action-to $B2 --reverse-to $B3 --policy $POL --ref action:A0002@$RUN --ref action:A0003@$RUN --out $D/analysis/attribution </dev/null | cut -c1-400
for p in "B0:B1:control-idle" "B1:B2:follow-window" "B2:B3:unfollow-window" "B1:B3:net-before-to-after-unfollow" "B3:B4:final-force-stop"; do
  IFS=: read x y n <<< "$p"; eval "a=\$$x; b=\$$y"
  echo "== $n"; $ME diff --before $a --after $b --policy $POL --ref action:A0002@$RUN --ref action:A0003@$RUN --out $D/analysis/diff-$n </dev/null | python3 -c "import sys,json;d=json.loads(sys.stdin.read().splitlines()[-1]);print(d['counts'],d['counts_by_category'])"
done
