#!/bin/bash
# Builds the current plans (new directories in THIS run; the plan directories of this run are replaced). Existing evidence only; read-only on all inputs.
cd "$(dirname "$0")/../../.." || exit 1
X=runs/dev/phase14-qa-expanded-20261130; P=runs/dev/phase13-surface-20261127; W=runs/dev/phase8-validation-20261113/live
z(){ python3 -B mobile-explorer/scripts/me.py qa "$@" </dev/null; }
rm -rf $X/20-authlab-baseline $X/21-authlab-expanded-plan $X/22-nia-plan $X/30-wdio-model $X/31-wdio-surface $X/32-wdio-plan $X/40-combined-model $X/41-combined-surface $X/42-combined-plan $X/51-authlab-review $X/52-nia-review $X/53-wdio-review
z build --model $X/10-authlab-expanded-model --root . --out $X/20-authlab-baseline --rules setup/policies/qa-rules.generic.json --surface $X/11-authlab-expanded-surface --label expanded-baseline >/dev/null || exit 1
python3 -B $X/derive_authlab_inputs.py $X/20-authlab-baseline . $X </dev/null >/dev/null || exit 1
z build --model $X/10-authlab-expanded-model --root . --out $X/21-authlab-expanded-plan --rules setup/policies/qa-rules.generic.json --surface $X/11-authlab-expanded-surface --expectations $X/authlab-expectations.json --links $X/authlab-links.json --label expanded-authlab > $X/build-21.json || exit 1
z build --model runs/dev/phase12-model-20261126/08-model-v4 --root . --out $X/22-nia-plan --rules setup/policies/qa-rules.generic.json --surface $P/18-nia-surface --cleanup-note $W/workflows/nia-workflow-relationships.json --label expanded-nia > $X/build-22.json || exit 1
args=(--input run=runs/dev/phase5-6-20261028-batch/02-live/runs/me-20261028T081844-230fd9ec --input run=runs/dev/phase4-20261022-053517/02-live/runs/me-20261022T062504-f3473a95 --input run=runs/dev/phase4b-agent-led-20261023-063900/runs/me-20261023T065013-106a705d)
while IFS= read -r l; do [ -n "$l" ] && args+=(--input "$l"); done < $X/inputs-wdio-permissions.txt
python3 -B mobile-explorer/scripts/me.py model build --root "$PWD" "${args[@]}" --out $X/30-wdio-model --label wdio </dev/null > $X/build-30.json 2>/dev/null || exit 1
ev=(); while IFS= read -r l; do [ -n "$l" ] && ev+=(--permission-event "$l"); done < $X/permission-events-wdio.txt
python3 -B mobile-explorer/scripts/me.py surface build --model $X/30-wdio-model --root "$PWD" --out $X/31-wdio-surface --rules setup/policies/surface-rules.generic.json "${ev[@]}" --label wdio </dev/null > $X/build-31.json 2>/dev/null || exit 1
z build --model $X/30-wdio-model --root . --out $X/32-wdio-plan --rules setup/policies/qa-rules.generic.json --surface $X/31-wdio-surface --label expanded-wdio > $X/build-32.json || exit 1
args=(); while IFS= read -r l; do [ -n "$l" ] && args+=(--input "$l"); done < $X/inputs-model08.txt
while IFS= read -r l; do [ -n "$l" ] && args+=(--input "$l"); done < $P/inputs-permissions.txt
python3 -B mobile-explorer/scripts/me.py model build --root "$PWD" "${args[@]}" --out $X/40-combined-model --label combined </dev/null > $X/build-40.json 2>/dev/null || exit 1
ev=(); while IFS= read -r l; do [ -n "$l" ] && ev+=(--permission-event "$l"); done < $P/permission-events.txt
python3 -B mobile-explorer/scripts/me.py surface build --model $X/40-combined-model --root "$PWD" --out $X/41-combined-surface --rules setup/policies/surface-rules.generic.json "${ev[@]}" --label combined </dev/null > $X/build-41.json 2>/dev/null || exit 1
z build --model $X/40-combined-model --root . --out $X/42-combined-plan --rules setup/policies/qa-rules.generic.json --surface $X/41-combined-surface --cleanup-note $W/workflows/nia-workflow-relationships.json --label expanded-combined > $X/build-42.json || exit 1
echo built
