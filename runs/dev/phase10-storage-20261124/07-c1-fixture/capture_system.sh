#!/bin/bash
# usage: capture_system.sh LABEL   -> 07-c1-fixture/system-side/LABEL.txt (read-only dumpsys/stat probes of the fixture)
D=/home/kali/Desktop/Mobile\ Exploration/runs/dev/phase10-storage-20261124/07-c1-fixture; mkdir -p "$D/system-side"
scp -q "$D/system_side.sh" mobile-explorer-host:/tmp/me_ss.sh </dev/null; ssh -o BatchMode=yes mobile-explorer-host "bash /tmp/me_ss.sh; rm -f /tmp/me_ss.sh" </dev/null > "$D/system-side/$1.txt" 2>&1; echo "$(date +%T) system-side probe $1: $(grep -c . "$D/system-side/$1.txt") lines" | tee -a "$D/steps.log"
