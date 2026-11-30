#!/bin/bash
# Rebuilds every model, surface, plan and review of this run into NEW directories (the build commands refuse an existing output directory; the ones of THIS run are removed first by this script only).
cd "$(dirname "$0")/../../.." || exit 1
G=runs/dev/phase14-qa-gapfix-20261130; P=runs/dev/phase13-surface-20261127; W=runs/dev/phase8-validation-20261113/live
z(){ python3 -B mobile-explorer/scripts/me.py qa "$@" </dev/null; }
mb(){ out=$1; shift; args=(); for f in "$@"; do while IFS= read -r l; do [ -n "$l" ] && args+=(--input "$l"); done < "$f"; done; python3 -B mobile-explorer/scripts/me.py model build --root "$PWD" "${args[@]}" --out "$out" --label gapfix </dev/null > "$out.build.json" 2>/dev/null; }
sb(){ out=$1; model=$2; shift 2; python3 -B mobile-explorer/scripts/me.py surface build --model "$model" --root "$PWD" --out "$out" --rules setup/policies/surface-rules.generic.json "$@" --label gapfix </dev/null > "$out.build.json" 2>/dev/null; }
for d in 10-authlab-model 11-nia-model 12-wdio-model 13-combined-model 20-authlab-surface 21-nia-surface 22-wdio-surface 23-combined-surface 30-authlab-baseline 31-authlab-plan 32-nia-plan 33-wdio-plan 34-combined-plan 41-authlab-review 42-nia-review 43-wdio-review; do rm -rf "$G/$d" "$G/$d.build.json"; done
mb $G/10-authlab-model $G/inputs-authlab-expanded.txt || exit 1
python3 -c "import json;[print(i['input'].replace(':','=',1)) for i in json.load(open('runs/dev/phase12-model-20261126/08-model-v4/model.json'))['inputs']]" > $G/inputs-model08.txt
mb $G/11-nia-model $G/inputs-model08.txt || exit 1
{ echo "run=runs/dev/phase5-6-20261028-batch/02-live/runs/me-20261028T081844-230fd9ec"; echo "run=runs/dev/phase4-20261022-053517/02-live/runs/me-20261022T062504-f3473a95"; echo "run=runs/dev/phase4b-agent-led-20261023-063900/runs/me-20261023T065013-106a705d"; } > $G/inputs-wdio-runs.txt
mb $G/12-wdio-model $G/inputs-wdio-runs.txt $G/inputs-wdio-permissions.txt || exit 1
mb $G/13-combined-model $G/inputs-model08.txt $P/inputs-permissions.txt || exit 1
sb $G/20-authlab-surface $G/10-authlab-model || exit 1
sb $G/21-nia-surface $G/11-nia-model || exit 1
ev=(); while IFS= read -r l; do [ -n "$l" ] && ev+=(--permission-event "$l"); done < $G/permission-events-wdio.txt
sb $G/22-wdio-surface $G/12-wdio-model "${ev[@]}" || exit 1
ev=(); while IFS= read -r l; do [ -n "$l" ] && ev+=(--permission-event "$l"); done < $P/permission-events.txt
sb $G/23-combined-surface $G/13-combined-model "${ev[@]}" || exit 1
z build --model $G/10-authlab-model --root . --out $G/30-authlab-baseline --rules setup/policies/qa-rules.generic.json --surface $G/20-authlab-surface --label gapfix-baseline >/dev/null || exit 1
python3 -B $G/derive_authlab_inputs.py $G/30-authlab-baseline . $G </dev/null >/dev/null || exit 1
z build --model $G/10-authlab-model --root . --out $G/31-authlab-plan --rules setup/policies/qa-rules.generic.json --surface $G/20-authlab-surface --expectations $G/authlab-expectations.json --links $G/authlab-links.json --spec-only $G/authlab-spec-only.json --control-effects $G/authlab-control-effects.json --label gapfix-authlab > $G/31-authlab-plan.build.json || exit 1
z build --model $G/11-nia-model --root . --out $G/32-nia-plan --rules setup/policies/qa-rules.generic.json --surface $G/21-nia-surface --cleanup-note $W/workflows/nia-workflow-relationships.json --label gapfix-nia > $G/32-nia-plan.build.json || exit 1
z build --model $G/12-wdio-model --root . --out $G/33-wdio-plan --rules setup/policies/qa-rules.generic.json --surface $G/22-wdio-surface --label gapfix-wdio > $G/33-wdio-plan.build.json || exit 1
z build --model $G/13-combined-model --root . --out $G/34-combined-plan --rules setup/policies/qa-rules.generic.json --surface $G/23-combined-surface --cleanup-note $W/workflows/nia-workflow-relationships.json --label gapfix-combined > $G/34-combined-plan.build.json || exit 1
echo built
