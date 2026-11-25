#!/bin/bash
# usage: me.sh RUNS_SUBDIR args...   (runs me.py with the host settings, stdin closed)
cd "/home/kali/Desktop/Mobile Exploration"
export ME_SSH_ALIAS=mobile-explorer-host ME_ANDROID_SDK_ROOT=/home/kali/Android/Sdk
sub=$1; shift
exec python3 -B mobile-explorer/scripts/me.py --runs-dir "runs/dev/phase10-storage-20261124/07-c1-fixture/$sub" "$@" </dev/null
