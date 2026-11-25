D(){ /sdk/platform-tools/adb -s emulator-5554 shell "$1" </dev/null 2>&1 | tr -d '\r'; }

for P in '/data/app/x/base.apk'; do echo "device_sha=$(D "sha256sum $P" | cut -d' ' -f1)  $(basename "$P")"; done
