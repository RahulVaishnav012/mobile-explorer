# Live helper for Phase 3 (test-only). Usage: stage <name> <me.py args...>. Gates on host link health; one command per stage; logs stdout/stderr.
set -a; . "/home/kali/Desktop/Mobile Exploration/runs/dev/phase2-20261021-033553/env.sh"; set +a
ROOT="/home/kali/Desktop/Mobile Exploration"; L="/home/kali/Desktop/Mobile Exploration/runs/dev/phase3-followup-20261021-084512/03-live"; export ME_RUNS_DIR="$L/runs"
HOST_IP=$(ssh -G mobile-explorer-host | awk '/^hostname /{print $2}')
link_ok() { for i in 1 2 3 4 5 6 7 8 9 10 11 12; do l=$(ping -c3 -W2 "$HOST_IP" 2>/dev/null | grep -o '[0-9]*% packet loss' | cut -d% -f1); [ "$l" = "0" ] && return 0; sleep 10; done; return 1; }
stage() { n="$1"; shift; link_ok || { echo "link unhealthy; stage $n not run" | tee "$L/stages/$n.skipped"; return 9; }
  echo "$(date -Is) stage $n: me.py $*" >> "$L/stages/stage-log.txt"
  python3 -B "$ROOT/mobile-explorer/scripts/me.py" "$@" > "$L/stages/$n.json" 2> "$L/stages/$n.err"; rc=$?
  echo "$(date -Is) stage $n rc=$rc" >> "$L/stages/stage-log.txt"; echo "rc=$rc"; return $rc; }
