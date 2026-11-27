A=$HOME/Android/Sdk/platform-tools/adb; S=emulator-5556
$A -s $S shell 'for p in $(pm list packages | sed s/package://); do n=$(pm path $p | wc -l); [ "$n" -gt 1 ] && echo "$n $p"; done' </dev/null | sort -rn | head -20
