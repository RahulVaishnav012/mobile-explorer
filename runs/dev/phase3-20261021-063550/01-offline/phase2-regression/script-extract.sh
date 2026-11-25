
/sdk/platform-tools/adb -s emulator-5554 shell "su 0 tar -xf - -C /data/data" < "/h/t.tar"; echo "extract_rc=$?"
