# test-only helper (not part of the skill)
set -a; . "/home/kali/Desktop/Mobile Exploration/runs/dev/phase2-20261021-033553/env.sh"; set +a
export ME_RUNS_DIR="/home/kali/Desktop/Mobile Exploration/runs/dev/phase4b-continuation-20261027-084147/runs"
ROOT="/home/kali/Desktop/Mobile Exploration"
ame() { python3 -B "$ROOT/mobile-explorer/scripts/me.py" "$@"; }
