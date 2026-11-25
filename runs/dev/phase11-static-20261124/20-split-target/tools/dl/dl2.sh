#!/bin/bash
cd "$(dirname "$0")"
for i in 1 2 3 4 5 6; do curl -sS -L -C - --retry 3 -o bundletool-all-1.18.3.jar "https://github.com/google/bundletool/releases/download/1.18.3/bundletool-all-1.18.3.jar" </dev/null && break; done
for i in 1 2 3 4 5 6; do curl -sS -L -C - --retry 3 -o cmdline-tools.zip "https://dl.google.com/android/repository/commandlinetools-linux-16111833_latest.zip" </dev/null && break; done
echo done > dl2.status
