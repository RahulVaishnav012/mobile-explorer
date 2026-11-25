set -a; . "/home/kali/Desktop/Mobile Exploration/runs/dev/phase2-20261021-033553/env.sh"; set +a
unset ME_DEVICE_SERIAL
export ME_TARGET_PACKAGE=com.google.samples.apps.nowinandroid.demo.debug ME_TARGET_ACTIVITY=com.google.samples.apps.nowinandroid.MainActivity
export ME_RUNS_DIR="/home/kali/Desktop/Mobile Exploration/runs/dev/phase7-notif-20261106/live/runs"
ame() { python3 -B "/home/kali/Desktop/Mobile Exploration/mobile-explorer/scripts/me.py" "$@"; }
