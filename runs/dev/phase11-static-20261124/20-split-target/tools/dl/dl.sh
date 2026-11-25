#!/bin/bash
cd "$(dirname "$0")"
for i in 1 2 3 4 5 6; do curl -sS -L -C - --retry 3 -o jdk11.tar.gz "https://github.com/adoptium/temurin11-binaries/releases/download/jdk-11.0.33.1%2B1/OpenJDK11U-jdk_x64_linux_hotspot_11.0.33.1_1.tar.gz" </dev/null && break; done
sha256sum jdk11.tar.gz > jdk11.sha256.local; echo done >> dl.status
