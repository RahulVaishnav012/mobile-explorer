#!/bin/bash
# usage: build_d.sh <label>   (builds src-derived into out-<label>/app-debug.aab, then the all-devices .apks)
cd "$(dirname "$0")"; L=$1; . ../20-split-target/env.sh
(cd src-derived && ./gradlew --offline --no-daemon --console=plain :app:bundleDebug </dev/null) > build-$L.log 2>&1; echo "rc=$?" > build-$L.status
mkdir -p out-$L; cp "$(find src-derived -name app-debug.aab | head -1)" out-$L/app-debug.aab
java -jar ../20-split-target/tools/dl/bundletool-all-1.18.3.jar build-apks --bundle=out-$L/app-debug.aab --output=out-$L/app-all-devices.apks --ks=../20-split-target/keys/task-test.keystore --ks-pass=pass:taskpass1 --ks-key-alias=tasktest --key-pass=pass:taskpass1 </dev/null > bundletool-$L.log 2>&1; echo "bt=$?" >> build-$L.status
