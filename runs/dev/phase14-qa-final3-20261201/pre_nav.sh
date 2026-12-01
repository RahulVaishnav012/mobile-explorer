#!/bin/bash
# Read-only preconditions per app (no token, nothing is changed). Usage: pre_nav.sh TAG PACKAGE
cd "$(dirname "$0")/../../.." || exit 1
R=runs/dev/phase14-qa-final3-20261201; . $R/env-nav.sh; export ME_DEVICE_SERIAL=emulator-5556
me(){ python3 -B mobile-explorer/scripts/me.py --runs-dir $R/$1 "${@:2}" </dev/null; }
T=$1; P=$2; mkdir -p $R/$T
me $T status --package $P --serial emulator-5556 > $R/$T-status.json 2>$R/$T-status.err
me $T apk-info --package $P --serial emulator-5556 --from-installed > $R/$T-apk.json 2>$R/$T-apk.err
me $T platform --package $P --serial emulator-5556 > $R/$T-platform.json 2>$R/$T-platform.err
me $T permissions --package $P --serial emulator-5556 > $R/$T-permissions.json 2>$R/$T-permissions.err
