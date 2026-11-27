#!/bin/bash
W=runs/dev/phase11-static-20261124/20-split-target
cd "/home/kali/Desktop/Mobile Exploration"
bash $W/analyze_split7.sh set-complete set-install set-all-splits > $W/analysis7/progress.log 2>&1
bash $W/refs_split7.sh set-complete set-install set-all-splits >> $W/analysis7/progress.log 2>&1
echo finished >> $W/analysis7/progress.log
