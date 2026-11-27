#!/bin/bash
# Phase 12 follow-up build: Now in Android evidence plus the separate controlled fixture (me.fixture.netlab); read-only on inputs; new output dir.
cd "$(dirname "$0")/../../.." || exit 1
OUT="$1"; [ -n "$OUT" ] || { echo "usage: build_v4.sh NEWDIR" >&2; exit 2; }
args=(); while IFS= read -r l; do [ -n "$l" ] && args+=(--input "$l"); done < runs/dev/phase12-model-20261126/inputs-v3.txt
python3 -B mobile-explorer/scripts/me.py model build --root "$PWD" "${args[@]}" --out "$OUT" --label phase12-v4 </dev/null
