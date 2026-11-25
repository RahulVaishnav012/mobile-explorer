#!/bin/bash
# usage: me.sh RUNS_SUBDIR args...  (me.py with host settings, stdin closed; zsh-safe)
cd "/home/kali/Desktop/Mobile Exploration"
export ME_SSH_ALIAS=mobile-explorer-host ME_ANDROID_SDK_ROOT=/home/kali/Android/Sdk
sub=$1; shift
exec python3 -B mobile-explorer/scripts/me.py --runs-dir "runs/dev/phase11-static-20261124/$sub" "$@" </dev/null
