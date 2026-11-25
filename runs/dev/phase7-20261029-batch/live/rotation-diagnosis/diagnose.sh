#!/bin/bash
# read-only: nothing here changes a setting, an app or a file on the device
A=~/Android/Sdk/platform-tools/adb; S=emulator-5554; AAPT=$(ls ~/Android/Sdk/build-tools/36.1.0/aapt2); APK=~/.me-runs/me-20261103T044308-5dde2b90/lifecycle/apk/base.apk
sh() { $A -s $S shell "$1" </dev/null 2>&1 | tr -d '\r'; }
echo "@@wm_help"; sh "wm help" | grep -iE -A1 "rotation"
echo "@@settings"; for k in "system accelerometer_rotation" "system user_rotation" "system hide_rotation_lock_toggle_for_accessibility" "global fixed_to_user_rotation"; do echo "$k=$(sh "settings get $k")"; done
echo "@@policy"; sh "dumpsys window policy" | grep -iE "rotation|orientation|fixedToUser|UserRotationMode" | head -40
echo "@@displays"; sh "dumpsys window displays" | grep -iE "rotation|orientation|fixed|mUser|mAllowAll|ignoreOrientation|mDisplayRotation" | head -50
echo "@@display"; sh "dumpsys display" | grep -iE "mCurrentOrientation|rotation|orientation|mDefaultViewport|DisplayInfo" | head -12 | cut -c1-260
echo "@@activity_orientation"; sh "dumpsys activity activities" | grep -iE "orientation|reqOrient|mRequestedOrientation" | head -30
echo "@@manifest_orientation"; $AAPT dump xmltree --file AndroidManifest.xml $APK | grep -iE "screenOrientation|configChanges|resizeableActivity|E: activity|E: application|android:name\(.*MainActivity|supportsRtl|activity-alias" | head -30 | cut -c1-200
echo "@@getprop_rotation"; sh "getprop" | grep -iE "rotation|orient|accel|hwrotation|config.*rot|qemu.*(sens|rot)" | head -20
echo "@@sensors"; sh "dumpsys sensorservice" | grep -iE "accel|gravity|orientation|rotation vector" | head -8 | cut -c1-200
echo "@@foreground"; sh "dumpsys activity activities" | grep -E "mResumedActivity" | head -2
echo "@@end"
