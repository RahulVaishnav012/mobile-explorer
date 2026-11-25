set -a; . "/home/kali/Desktop/Mobile Exploration/runs/dev/phase2-20261021-033553/env.sh"; set +a
unset ME_DEVICE_SERIAL
export ME_TARGET_PACKAGE=me.fixture.authlab ME_RUNS_DIR="/home/kali/Desktop/Mobile Exploration/runs/dev/phase8-validation-20261113/live/runs"
ame() { python3 -B "/home/kali/Desktop/Mobile Exploration/mobile-explorer/scripts/me.py" "$@"; }
