#!/bin/bash
# wait until 3 consecutive probes show 0% loss and avg rtt < 300 ms, max wait $1 seconds
end=$(( $(date +%s) + $1 )); ok=0
while [ $(date +%s) -lt $end ]; do
  o=$(ping -c 8 -i 0.3 -W 2 192.168.4.136 2>&1 | grep -E "packet loss|rtt" | tr '\n' ' ')
  loss=$(echo "$o" | grep -oE "[0-9]+% packet loss" | grep -oE "^[0-9]+"); avg=$(echo "$o" | sed -n 's/.*= [0-9.]*\/\([0-9.]*\)\/.*/\1/p')
  echo "$(date +%T) loss=${loss}% avg=${avg}"
  if [ "${loss:-100}" = "0" ] && [ -n "$avg" ] && [ "${avg%.*}" -lt 300 ]; then ok=$((ok+1)); else ok=0; fi
  [ $ok -ge 3 ] && { echo HEALTHY; exit 0; }
  sleep 10
done; echo TIMEOUT; exit 1
