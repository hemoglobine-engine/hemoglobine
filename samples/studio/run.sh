#!/usr/bin/env bash
# Builds the studio and starts it with the given options. ./run.sh --help tells them.
# It needs Blood 0.0.22 ($BLOOD, or blood on the PATH).
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p out
(cd ../.. && "${BLOOD:-blood}" build studio.main -o samples/studio/out/studio)
exec ./out/studio "$@"
