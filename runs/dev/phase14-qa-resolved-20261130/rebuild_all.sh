#!/bin/bash
# Rebuilds the three current plans, their agent reviews and the independent verification (new directories only; the plan directories of THIS run are replaced, nothing outside it is touched).
cd "$(dirname "$0")/../../.." || exit 1
R=runs/dev/phase14-qa-resolved-20261130; P=runs/dev/phase13-surface-20261127
z(){ python3 -B mobile-explorer/scripts/me.py qa "$@" </dev/null; }
rm -rf runs/dev/phase14-qa-resolved-20261130/11-authlab-baseline runs/dev/phase14-qa-resolved-20261130/12-authlab-plan runs/dev/phase14-qa-resolved-20261130/20-nia-plan runs/dev/phase14-qa-resolved-20261130/30-wdio-model runs/dev/phase14-qa-resolved-20261130/31-wdio-surface runs/dev/phase14-qa-resolved-20261130/32-wdio-plan runs/dev/phase14-qa-resolved-20261130/51-authlab-review runs/dev/phase14-qa-resolved-20261130/52-nia-review runs/dev/phase14-qa-resolved-20261130/53-wdio-review
z build --model $P/03-fixtures-model --root . --out $R/11-authlab-baseline --rules setup/policies/qa-rules.generic.json --surface $P/19-fixtures-surface --label resolved-baseline >/dev/null || exit 1
python3 -B $R/derive_authlab_inputs.py $R/11-authlab-baseline . $R </dev/null >/dev/null || exit 1
z build --model $P/03-fixtures-model --root . --out $R/12-authlab-plan --rules setup/policies/qa-rules.generic.json --surface $P/19-fixtures-surface --expectations $R/authlab-expectations.json --links $R/authlab-links.json --label resolved-authlab > $R/build-12.json || exit 1
z build --model runs/dev/phase12-model-20261126/08-model-v4 --root . --out $R/20-nia-plan --rules setup/policies/qa-rules.generic.json --surface $P/18-nia-surface --cleanup-note runs/dev/phase8-validation-20261113/live/workflows/nia-workflow-relationships.json --label resolved-nia > $R/build-20.json || exit 1
$R/build_wdio.sh </dev/null || exit 1
python3 -B $R/author_reviews.py . </dev/null >/dev/null || exit 1
z review --qa $R/12-authlab-plan --review-file $R/41-authlab-review-input.json --out $R/51-authlab-review >/dev/null || exit 1
z review --qa $R/20-nia-plan --review-file $R/42-nia-review-input.json --out $R/52-nia-review >/dev/null || exit 1
z review --qa $R/32-wdio-plan --review-file $R/43-wdio-review-input.json --out $R/53-wdio-review >/dev/null || exit 1
python3 -B $R/verify_resolved.py . $R/verify_resolved.out.json </dev/null > $R/verify_resolved.out.txt 2>&1
tail -2 $R/verify_resolved.out.txt
