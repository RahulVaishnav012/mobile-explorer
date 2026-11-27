#!/bin/bash
# Combined plan inputs: the NIA model inputs (unchanged, Phase 12 not modified) + the historical permission inventories of the Phase 13 permission model; surface built with the existing --permission-event pathway.
cd "$(dirname "$0")/../../.." || exit 1
F=runs/dev/phase14-qa-followup-20261127; P=runs/dev/phase13-surface-20261127
# the exact inputs of the existing NIA model (read from its model.json), so the NIA part is the same evidence
python3 -c "import json;[print(i['input'].replace(':','=',1)) for i in json.load(open('runs/dev/phase12-model-20261126/08-model-v4/model.json'))['inputs']]" > $F/inputs-model08.txt
args=(); while IFS= read -r l; do [ -n "$l" ] && args+=(--input "$l"); done < $F/inputs-model08.txt
while IFS= read -r l; do [ -n "$l" ] && args+=(--input "$l"); done < $P/inputs-permissions.txt
python3 -B mobile-explorer/scripts/me.py model build --root "$PWD" "${args[@]}" --out $F/20-combined-model --label combined-nia-permissions </dev/null > $F/build-20.json 2> $F/build-20.err || exit 1
ev=(); while IFS= read -r l; do [ -n "$l" ] && ev+=(--permission-event "$l"); done < $P/permission-events.txt
python3 -B mobile-explorer/scripts/me.py surface build --model $F/20-combined-model --root "$PWD" --out $F/21-combined-surface --rules setup/policies/surface-rules.generic.json "${ev[@]}" --label combined </dev/null > $F/build-21.json 2> $F/build-21.err || exit 1
python3 -B mobile-explorer/scripts/me.py qa build --model $F/20-combined-model --root "$PWD" --out $F/22-combined-qa --rules setup/policies/qa-rules.generic.json --surface $F/21-combined-surface --cleanup-note runs/dev/phase8-validation-20261113/live/workflows/nia-workflow-relationships.json --label combined </dev/null > $F/build-22.json 2> $F/build-22.err
