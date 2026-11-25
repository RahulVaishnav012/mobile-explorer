#!/bin/bash
D="$(cat /tmp/p4c.txt)"; . "$D/env.sh"; S="$ME_ANDROID_SDK_ROOT/platform-tools/adb -s $ME_DEVICE_SERIAL"
for i in $(seq 1 15); do
  echo "=== $(date -Is) poll $i" >> "$D/03-maestro-idle-experiment/poll.txt"
  ssh -o BatchMode=yes -o ConnectTimeout=15 mobile-explorer-host "$S shell 'date; ps -A -o PID,PPID,S,STIME,NAME' </dev/null | awk 'NR==1 || \$3==\"Z\" || /maestro|adbd/'; $S logcat -d -v time </dev/null | grep -E 'livelock.*(Z|kill)' | tail -2" >> "$D/03-maestro-idle-experiment/poll.txt" 2>&1
  sleep 55
done
echo finished >> "$D/03-maestro-idle-experiment/poll.txt"; touch "$D/03-maestro-idle-experiment/poll.done"
