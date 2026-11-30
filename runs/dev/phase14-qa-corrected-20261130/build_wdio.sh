#!/bin/bash
# wdiodemoapp: existing authorized evidence only (three exploration runs + the historical permission inventories and operation records); read-only on inputs; no WTCrew input.
cd "$(dirname "$0")/../../.." || exit 1
F=runs/dev/phase14-qa-corrected-20261130
args=(--input run=runs/dev/phase5-6-20261028-batch/02-live/runs/me-20261028T081844-230fd9ec --input run=runs/dev/phase4-20261022-053517/02-live/runs/me-20261022T062504-f3473a95 --input run=runs/dev/phase4b-agent-led-20261023-063900/runs/me-20261023T065013-106a705d)
while IFS= read -r l; do [ -n "$l" ] && args+=(--input "$l"); done < $F/inputs-wdio-permissions.txt
python3 -B mobile-explorer/scripts/me.py model build --root "$PWD" "${args[@]}" --out $F/30-wdio-model --label wdio </dev/null > $F/build-30.json 2> $F/build-30.err || exit 1
ev=(); while IFS= read -r l; do [ -n "$l" ] && ev+=(--permission-event "$l"); done < $F/permission-events-wdio.txt
python3 -B mobile-explorer/scripts/me.py surface build --model $F/30-wdio-model --root "$PWD" --out $F/31-wdio-surface --rules setup/policies/surface-rules.generic.json "${ev[@]}" --label wdio </dev/null > $F/build-31.json 2> $F/build-31.err || exit 1
python3 -B mobile-explorer/scripts/me.py qa build --model $F/30-wdio-model --root "$PWD" --out $F/32-wdio-plan --rules setup/policies/qa-rules.generic.json --surface $F/31-wdio-surface --label wdio </dev/null > $F/build-32.json 2> $F/build-32.err
