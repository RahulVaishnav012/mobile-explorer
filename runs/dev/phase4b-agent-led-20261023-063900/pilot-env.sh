# test-only helper for the Phase 4b pilots (not part of the skill)
set -a; . "/home/kali/Desktop/Mobile Exploration/runs/dev/phase2-20261021-033553/env.sh"; set +a
export ME_RUNS_DIR="/home/kali/Desktop/Mobile Exploration/runs/dev/phase4b-agent-led-20261023-063900/runs"
ROOT="/home/kali/Desktop/Mobile Exploration"
ame() { python3 -B "$ROOT/mobile-explorer/scripts/me.py" "$@"; }
