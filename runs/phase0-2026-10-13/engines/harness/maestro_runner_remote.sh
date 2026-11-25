#!/usr/bin/env bash
# Runs on the HOST. Engine-neutral scenarios as Maestro flows; device/app discovered from args.
SER="$1"; PKG="$2"; ACT="$3"; export JAVA_HOME=/usr/lib/jvm/java-21-openjdk-amd64 MAESTRO_CLI_NO_ANALYTICS=1 MAESTRO_CLI_ANALYSIS_NOTIFICATION_DISABLED=true ANDROID_HOME=/home/kali/Android/Sdk
M=~/me-engines/maestro/maestro/bin/maestro; ADB=$ANDROID_HOME/platform-tools/adb; BASE=~/me-engines/flows; RES=~/me-engines/maestro-results; rm -rf $RES; mkdir -p $RES
for rep in 1 2 3; do
  D=$RES/rep$rep; mkdir -p $D; cd $D; cp $BASE/*.yaml .
  for f in S1 S2 S3 S4 S5 S6 S7 S8a-terminate S8b-relaunch; do
    $ADB -s $SER shell am start -n $PKG/$ACT </dev/null >/dev/null 2>&1; sleep 1   # neutral harness reset (not part of the engine under test)
    s=$(date +%s%N); timeout 180 $M --udid $SER test $f.yaml > $D/$f.log 2>&1; rc=$?; e=$(date +%s%N)
    extra=""
    if [ "$f" = "S8a-terminate" ]; then sleep 1; pid=$($ADB -s $SER shell pidof $PKG </dev/null | tr -d '\r'); if [ -z "$pid" ]; then extra="process_absent=yes"; else extra="process_absent=NO(pid=$pid)"; rc=9; fi; fi
    printf '{"rep":%s,"flow":"%s","rc":%s,"ms":%s,"note":"%s"}\n' $rep $f $rc $(( (e-s)/1000000 )) "$extra"
  done
done
