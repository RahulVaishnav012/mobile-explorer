#!/bin/bash
cd "$(dirname "$0")/../../.." || exit 1
L=runs/dev/phase15-live6-20261209
NIA=com.google.samples.apps.nowinandroid.demo.debug
INS="Owner instruction (fifth step, item 5): ONE new Wi-Fi-only QA scenario on NIA after the session-conflict fix: original settings verified, recovery persisted before mutation, Wi-Fi disabled, configuration plus screenshot and hierarchy captured while offline, original Wi-Fi restored and verified; mobile data, airplane mode, proxy and host networking unchanged; no invented banner; no replacement run"
$L/full_run3.sh nia i-wifi2 runs/dev/phase15-live3-20261206/specs-nia-i Q1-1733ca355ac07578 '{"network_changes": true, "persistent_state_change": true}' '{}' wifi-visible-response-run "$INS" "[\"device-behavior:network:$NIA\"]" </dev/null > $L/out-i-wifi2.txt 2>&1
echo done > $L/i.done
