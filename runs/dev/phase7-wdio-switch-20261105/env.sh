set -a; . "/home/kali/Desktop/Mobile Exploration/runs/dev/phase2-20261021-033553/env.sh"; set +a
export ME_TARGET_PACKAGE=com.wdiodemoapp ME_TARGET_ACTIVITY=.MainActivity ME_DEVICE_SERIAL=emulator-5554
export ME_RUNS_DIR="/home/kali/Desktop/Mobile Exploration/runs/dev/phase7-wdio-switch-20261105/live/runs"
ame() { python3 -B "/home/kali/Desktop/Mobile Exploration/mobile-explorer/scripts/me.py" "$@"; }
