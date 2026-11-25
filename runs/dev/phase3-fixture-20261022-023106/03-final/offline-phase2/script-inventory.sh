D(){ /sdk/platform-tools/adb -s emulator-5554 shell "$1" </dev/null 2>&1 | tr -d '\r'; }

D "su 0 sh -c 'cd /data/data/b3nac.injuredandroid 2>/dev/null && find . -exec stat -c \"S|%F|%s|%a|%u|%g|%n\" {} +'"
D "su 0 sh -c 'cd /data/data/b3nac.injuredandroid 2>/dev/null && find . -exec ls -dZ {} +'" | sed 's/^/Z|/; s/ /|/'
D "su 0 sh -c 'cd /data/data/b3nac.injuredandroid 2>/dev/null && find . -type f -exec sha256sum {} +'" | sed 's/^\([0-9a-f]*\)  /H|\1|/'
