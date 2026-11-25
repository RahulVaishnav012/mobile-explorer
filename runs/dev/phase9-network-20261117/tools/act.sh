#!/bin/bash
# usage: act.sh <run-dir> <outfile> <element> <version> <seen> "<reason>"   (agent-led: one action; the caller read the image and passes its code)
cd "/home/kali/Desktop/Mobile Exploration"
export ME_SSH_ALIAS=mobile-explorer-host ME_ANDROID_SDK_ROOT=/home/kali/Android/Sdk ME_DEVICE_SERIAL=emulator-5556 ME_RUNS_DIR="$PWD/runs/dev/phase9-network-20261117/gate-c2/${ME_PHASE_RUNS:-03-http}/runs"
timeout 100 python3 -B mobile-explorer/scripts/me.py agent act --action tap --element "$3" --version "$4" --seen "$5" --reason "$6" > "$2" 2>/dev/null
python3 -c "
import json,sys;d=json.load(open('$2'));print({k:d.get(k) for k in ('ok','verdict','outcome','refusal')}, 'next version', (d.get('digest') or {}).get('version'))"
