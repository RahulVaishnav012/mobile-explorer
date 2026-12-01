#!/bin/bash
# Read-only preconditions (no token, nothing is changed). Output into pre/ and pre-*.json
cd "$(dirname "$0")/../../.." || exit 1
L=runs/dev/phase14-qa-live-20261201
export ME_SSH_ALIAS=mobile-explorer-host ME_ANDROID_SDK_ROOT=/home/kali/Android/Sdk ME_DEVICE_SERIAL=emulator-5556
me(){ python3 -B mobile-explorer/scripts/me.py --runs-dir $L/pre "$@" </dev/null; }
mkdir -p $L/pre
me status --package me.fixture.authlab --serial emulator-5556 > $L/pre-status.json 2>$L/pre-status.err
me apk-info --package me.fixture.authlab --serial emulator-5556 --from-installed > $L/pre-apk.json 2>$L/pre-apk.err
me storage-snapshot --package me.fixture.authlab --serial emulator-5556 --label pre --series live-20261201 > $L/pre-snap.json 2>$L/pre-snap.err
me platform --package me.fixture.authlab --serial emulator-5556 > $L/pre-platform.json 2>$L/pre-platform.err
