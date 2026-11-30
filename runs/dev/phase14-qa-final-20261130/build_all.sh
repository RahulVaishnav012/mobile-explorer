#!/bin/bash
# Builds every model, surface and plan of this run into NEW directories (an existing directory is refused by the tools; nothing is deleted here). Existing evidence only; read-only on inputs.
cd "$(dirname "$0")/../../.." || exit 1
N=runs/dev/phase14-qa-final-20261130; P=runs/dev/phase13-surface-20261127; W=runs/dev/phase8-validation-20261113/live
z(){ python3 -B mobile-explorer/scripts/me.py qa "$@" </dev/null; }
mb(){ out=$1; shift; python3 -B mobile-explorer/scripts/me.py model build --root "$PWD" "$@" --out $out </dev/null > $out.json 2> $out.err; }
args=(); while IFS= read -r l; do args+=(--input "$l"); done < $N/inputs-authlab-expanded.txt
mb $N/10-authlab-model "${args[@]}" --label authlab || exit 1
python3 -B mobile-explorer/scripts/me.py surface build --model $N/10-authlab-model --root "$PWD" --out $N/11-authlab-surface --rules setup/policies/surface-rules.generic.json --label authlab </dev/null > $N/11-authlab-surface.json 2>/dev/null || exit 1
z build --model $N/10-authlab-model --root . --out $N/12-authlab-baseline --rules setup/policies/qa-rules.generic.json --surface $N/11-authlab-surface --label baseline >/dev/null || exit 1
python3 -B $N/derive_authlab_inputs.py $N/12-authlab-baseline . $N </dev/null >/dev/null || exit 1
z build --model $N/10-authlab-model --root . --out $N/13-authlab-plan --rules setup/policies/qa-rules.generic.json --surface $N/11-authlab-surface --expectations $N/authlab-expectations.json --links $N/authlab-links.json --spec-only $N/authlab-spec-only.json --label final-authlab > $N/13-authlab-plan.json || exit 1
args=(); while IFS= read -r l; do [ -n "$l" ] && args+=(--input "$l"); done < $N/inputs-model08.txt
mb $N/20-nia-model "${args[@]}" --label nia || exit 1
z build --model $N/20-nia-model --root . --out $N/21-nia-plan --rules setup/policies/qa-rules.generic.json --surface $P/18-nia-surface --cleanup-note $W/workflows/nia-workflow-relationships.json --label final-nia > $N/21-nia-plan.json || exit 1
args=(--input run=runs/dev/phase5-6-20261028-batch/02-live/runs/me-20261028T081844-230fd9ec --input run=runs/dev/phase4-20261022-053517/02-live/runs/me-20261022T062504-f3473a95 --input run=runs/dev/phase4b-agent-led-20261023-063900/runs/me-20261023T065013-106a705d)
while IFS= read -r l; do [ -n "$l" ] && args+=(--input "$l"); done < $N/inputs-wdio-permissions.txt
mb $N/30-wdio-model "${args[@]}" --label wdio || exit 1
ev=(); while IFS= read -r l; do [ -n "$l" ] && ev+=(--permission-event "$l"); done < $N/permission-events-wdio.txt
python3 -B mobile-explorer/scripts/me.py surface build --model $N/30-wdio-model --root "$PWD" --out $N/31-wdio-surface --rules setup/policies/surface-rules.generic.json "${ev[@]}" --label wdio </dev/null > $N/31-wdio-surface.json 2>/dev/null || exit 1
z build --model $N/30-wdio-model --root . --out $N/32-wdio-plan --rules setup/policies/qa-rules.generic.json --surface $N/31-wdio-surface --label final-wdio > $N/32-wdio-plan.json || exit 1
echo built
