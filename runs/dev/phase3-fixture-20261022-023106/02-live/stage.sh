# usage: . stage.sh ; stage <name> <me.py args>
F="/home/kali/Desktop/Mobile Exploration/runs/dev/phase3-followup-20261021-084512"; . "$F/03-live/lib.sh"
G="/home/kali/Desktop/Mobile Exploration/runs/dev/phase3-fixture-20261022-023106"; export ME_RUNS_DIR="$G/02-live/runs"; L="$G/02-live"; P=me.fixture.statelab
stage() { n="$1"; shift; link_ok || { echo "link unhealthy"; return 9; }; echo "$(date -Is) stage $n: me.py $*" >> "$L/stages/stage-log.txt"; python3 -B "$ROOT/mobile-explorer/scripts/me.py" "$@" > "$L/stages/$n.json" 2> "$L/stages/$n.err"; rc=$?; echo "$(date -Is) stage $n rc=$rc" >> "$L/stages/stage-log.txt"; echo "rc=$rc"; return $rc; }
