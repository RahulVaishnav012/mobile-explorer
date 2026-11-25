
set -o pipefail
D="$HOME/.me-runs/me-20261021T010203-abcdef12/lifecycle/apk"; mkdir -p "$D" || exit 90
for P in '/data/app/x/base.apk'; do /sdk/platform-tools/adb -s emulator-5554 pull "$P" "$D/" </dev/null >/dev/null 2>"$D/pull.stderr" || { echo "pull_failed=$P"; exit 91; }; done
echo "dir=$D"
for F in "$D"/*.apk; do echo "host_sha=$(sha256sum "$F" | cut -d' ' -f1)  $(basename "$F")"; done
