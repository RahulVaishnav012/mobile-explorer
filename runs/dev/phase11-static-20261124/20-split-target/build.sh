#!/bin/bash
cd "$(dirname "$0")"; . ./env.sh; cd build-src
./gradlew --no-daemon --console=plain :app:bundleDebug </dev/null > ../build1.log 2>&1; echo "rc=$?" > ../build1.status
