#!/bin/bash
# NIA plan with the historical permission evidence: a NEW model (NIA inputs + permission inventories), a surface report built with --permission-event, then the plan.
cd "$(dirname "$0")/../../.." || exit 1
R=runs/dev/phase14-qa-resolved-20261130; P=runs/dev/phase13-surface-20261127
args=(); while IFS= read -r l; do [ -n "$l" ] && args+=(--input "$l"); done < $R/inputs-model08.txt
while IFS= read -r l; do [ -n "$l" ] && args+=(--input "$l"); done < $P/inputs-permissions.txt
python3 -B mobile-explorer/scripts/me.py model build --root "$PWD" "${args[@]}" --out $R/60-combined-model --label combined </dev/null > $R/build-60.json || exit 1
ev=(); while IFS= read -r l; do [ -n "$l" ] && ev+=(--permission-event "$l"); done < $P/permission-events.txt
python3 -B mobile-explorer/scripts/me.py surface build --model $R/60-combined-model --root "$PWD" --out $R/61-combined-surface --rules setup/policies/surface-rules.generic.json "${ev[@]}" --label combined </dev/null > $R/build-61.json || exit 1
python3 -B mobile-explorer/scripts/me.py qa build --model $R/60-combined-model --root "$PWD" --out $R/62-combined-plan --rules setup/policies/qa-rules.generic.json --surface $R/61-combined-surface --cleanup-note runs/dev/phase8-validation-20261113/live/workflows/nia-workflow-relationships.json --label combined </dev/null > $R/build-62.json
