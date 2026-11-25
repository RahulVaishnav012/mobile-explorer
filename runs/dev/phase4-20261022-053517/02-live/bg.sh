#!/bin/bash
# usage: bg.sh <stage-name> <me.py args...>   runs one gated stage in the background and writes <stage>.done
. "$(dirname "$0")/stage.sh"
n="$1"; shift
stage "$n" "$@" > "$L/stages/$n.rc" 2>&1
echo "done $(date -Is) $(cat "$L/stages/$n.rc")" > "$L/stages/$n.done"
