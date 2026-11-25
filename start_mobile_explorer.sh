#!/usr/bin/env bash
# Load the mobile-explorer SSH key, wait for the host to be reachable, then open VS Code.
set -u

PROJECT_DIR="$HOME/Desktop/Mobile Exploration"
KEY="$HOME/.ssh/mobile_explorer_key"
HOST="mobile-explorer-host"
MAX_TRIES="${MAX_TRIES:-3}"
RETRY_DELAY="${RETRY_DELAY:-5}"

cd "$PROJECT_DIR" || { echo "Cannot cd to $PROJECT_DIR" >&2; exit 1; }

# Make sure an ssh-agent is available; start one if this shell has none.
if ! ssh-add -l >/dev/null 2>&1 && [ $? -eq 2 ]; then
    eval "$(ssh-agent -s)" >/dev/null
fi

# Add the key only if it is not already loaded (prompts for the passphrase).
fingerprint="$(ssh-keygen -lf "$KEY" 2>/dev/null | awk '{print $2}')"
if ssh-add -l 2>/dev/null | grep -qF "$fingerprint"; then
    echo "Key already loaded."
else
    ssh-add "$KEY" || { echo "ssh-add failed" >&2; exit 1; }
fi
ssh-add -l

# The host link is flaky: retry until the remote answers "ok".
# (The remote command exits 3 on purpose, so judge success by output, not exit status.)
for ((i = 1; i <= MAX_TRIES; i++)); do
    out="$(ssh -o BatchMode=yes -o ConnectTimeout=5 "$HOST" 'echo ok; exit 3' 2>&1)"
    if [ "$out" = "ok" ]; then
        echo "Host reachable (attempt $i)."
        break
    fi
    echo "Attempt $i/$MAX_TRIES: $out"
    if [ "$i" -eq "$MAX_TRIES" ]; then
        echo "Host not reachable; not starting VS Code." >&2
        exit 1
    fi
    sleep "$RETRY_DELAY"
done

# exec so VS Code inherits SSH_AUTH_SOCK from this script.
exec code .
