#!/bin/bash
# static-vs-runtime comparisons on existing runtime evidence only (no device, no app run). WTCrew evidence is not used.
cd "/home/kali/Desktop/Mobile Exploration"
D=runs/dev/phase11-static-20261124; ME="python3 -B mobile-explorer/scripts/me.py static"; R=runs/dev
P9=$R/phase9-network-20261117
echo "== NIA vs platform inventory + permissions + network + storage + exploration"
$ME compare --inventory $D/14-fixtures-final/nia/inventory.json --platform $R/phase9-20261117/me-runs/me-20261117T065557-9af4803b/device/platform.json \
   --permissions $R/phase7-nia-20261104/live/runs/me-20261104T071003-dd505ca2/device/permissions.json --network $P9/gate-j/runs/me-20261123T041507-1639c46c \
   --storage $(ls $R/phase10-storage-20261124/02-live-readonly/me-*/storage/snapshot-final-run-as.json | head -1) --exploration $P9/gate-j/runs/me-20261123T041507-1639c46c --background-policy setup/policies/network-background-hosts.generic.json --out $D/15-comparisons-final/nia </dev/null | cut -c1-900
echo "== netlab vs network record + exploration (identity from package name only)"
$ME compare --inventory $D/14-fixtures-final/netlab/inventory.json --network $P9/gate-h/runs/me-20261123T022618-af278573 --exploration $P9/gate-h/runs/me-20261123T022618-af278573 --background-policy setup/policies/network-background-hosts.generic.json --out $D/15-comparisons-final/netlab </dev/null | cut -c1-900
echo "== NIA static vs the netlab platform-less record: must not be comparable (package mismatch)"
$ME compare --inventory $D/14-fixtures-final/nia/inventory.json --network $P9/gate-h/runs/me-20261123T022618-af278573 --background-policy setup/policies/network-background-hosts.generic.json --out $D/15-comparisons-final/nia-vs-netlab-record </dev/null | cut -c1-500
