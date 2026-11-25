#!/bin/bash
# runs ON the execution host: read-only survey of installed packages and their APK paths
A=~/Android/Sdk/platform-tools/adb; S=emulator-5556
$A -s $S shell 'echo "user-installed (-3):"; pm list packages -3 | sed s/package://; echo; echo "packages with more than one installed APK file (count package):"; for p in $(pm list packages | sed s/package://); do n=$(pm path $p | grep -c "^package:"); [ "$n" -gt 1 ] && echo "$n $p"; done; echo; echo "target packages:"; pm path b3nac.injuredandroid; pm path com.example.noor' </dev/null | tr -d '\r'
