#!/bin/bash
# Run an Android command-line tool (sdkmanager, avdmanager, android ...) so that every user-level write stays under this task.
# Added after the 2026-11-24 06:56 probe wrote ~/.android/bin and ~/.android/cli because ANDROID_USER_HOME was not set.
# Usage: tools/task-sdk.sh <command> [args]
set -u
T="$(cd "$(dirname "$0")/.." && pwd)"
. "$T/env.sh"
SANDBOX="$T/tools/home-sandbox"; mkdir -p "$SANDBOX/config" "$SANDBOX/cache"
case "${ANDROID_USER_HOME:-}" in "$T"/*) ;; *) echo "refusing: ANDROID_USER_HOME is not inside the task directory" >&2; exit 78;; esac
export HOME="$SANDBOX" XDG_CONFIG_HOME="$SANDBOX/config" XDG_CACHE_HOME="$SANDBOX/cache"
exec "$@" </dev/null
