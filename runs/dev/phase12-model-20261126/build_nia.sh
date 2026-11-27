#!/bin/bash
# Build the Phase 12 model from the selected existing Now in Android evidence (read-only on inputs; new output dir).
cd "$(dirname "$0")/../../.." || exit 1
OUT="$1"; [ -n "$OUT" ] || { echo "usage: build_nia.sh NEWDIR" >&2; exit 2; }
args=(); while IFS= read -r l; do [ -n "$l" ] && args+=(--input "$l"); done < runs/dev/phase12-model-20261126/inputs-nia.txt
python3 -B mobile-explorer/scripts/me.py model build --root "$PWD" "${args[@]}" --out "$OUT" --label nia-phase12 </dev/null
