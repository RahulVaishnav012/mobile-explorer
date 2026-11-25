#!/bin/bash
# usage: marker.sh STATEFILE mode [options]  (the synthetic marker/database helper for the fixture)
cd "/home/kali/Desktop/Mobile Exploration"
st=$1; shift
exec python3 -B tests/phase10/live_fixture_marker.py --alias mobile-explorer-host --sdk /home/kali/Android/Sdk --serial emulator-5556 --package me.fixture.statelab --state "$st" "$@" </dev/null
