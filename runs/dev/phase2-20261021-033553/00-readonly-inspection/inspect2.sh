A=/home/kali/Android/Sdk/platform-tools/adb; S=emulator-5554; P=b3nac.injuredandroid
d(){ $A -s $S shell "$1" </dev/null 2>&1 | tr -d '\r'; }
echo "## stat format (type|size|mode|uid|gid|context|name)"; d "su 0 sh -c 'cd /data/data/$P && find . -exec stat -c \"%F|%s|%a|%u|%g|%C|%n\" {} +'"
echo "## file hashes (hash + name only)"; d "su 0 sh -c 'cd /data/data/$P && find . -type f -exec sha256sum {} +'" | awk '{print substr($1,1,16)"  "$2}'
echo "## chcon / ls -Z / tar version"; for t in chcon; do printf "$t: "; d "which $t || echo MISSING"; done; d "su 0 ls -dZ /data/data/$P"; d "tar --version 2>&1 | head -1; tar 2>&1 | head -3"
echo "## symlink /data/data -> ?"; d "ls -ld /data/data"
echo "## test: tar stream of data dir to stdout is binary-safe via adb exec-out (size + gz-free header only)"; $A -s $S exec-out "su 0 tar -cf - -C /data/data $P" </dev/null 2>/dev/null | head -c 600 | xxd | head -2
echo "## adb version / shell v2"; $A version | head -2; $A -s $S shell 'echo ok' </dev/null
