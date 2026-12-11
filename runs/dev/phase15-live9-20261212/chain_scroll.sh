#!/bin/bash
cd "$(dirname "$0")/../../.." || exit 1
L=runs/dev/phase15-live9-20261212
run(){ $L/full_run4.sh "$@" </dev/null > $L/out-$2.txt 2>&1; }
run scrolllab sv-run $L/specs-sv SL-scrollview-demo '{}' '{}' scrolllab-sv "Owner instruction (eleventh step, item 3): ONE new corrected QA run, ScrollLab ScrollView: element-origin scroll, single scroll then scroll-until Row 020 (source-backed, at most six search gestures); no area fallback, no replacement or repeated uncertain gesture; no resets, installs, typing, accounts or permissions" '[]'
run scrolllab lv-run $L/specs-lv SL-listview-demo '{}' '{}' scrolllab-lv "Owner instruction (eleventh step, item 3): ONE new corrected QA run, ScrollLab ListView, exercising the final assertion-timing code: element-origin scroll, single scroll then scroll-until Row 020 (source-backed, at most six search gestures); no area fallback, no replacement or repeated uncertain gesture; no resets, installs, typing, accounts or permissions" '[]'
echo done > $L/chain_scroll.done
