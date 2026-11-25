#!/bin/bash
cd "$(dirname "$0")"; . ./env.sh
exec java -jar tools/dl/bundletool-all-1.18.3.jar "$@" </dev/null
