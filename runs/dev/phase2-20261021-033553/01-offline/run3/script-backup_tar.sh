
set -o pipefail
D="$HOME/.me-runs/me-20261021T010203-abcdef12/lifecycle/backup/T"; mkdir -p "$D" || exit 90
/sdk/platform-tools/adb -s emulator-5554 exec-out "su 0 tar -cf - -C /data/data b3nac.injuredandroid" > "$D/b3nac.injuredandroid.tar" 2> "$D/tar.stderr" </dev/null; echo "tar_rc=$?"
echo "dir=$D"; echo "tar_stderr_bytes=$(wc -c < "$D/tar.stderr")"
