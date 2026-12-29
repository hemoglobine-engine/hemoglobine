#!/usr/bin/env bash
# Builds the sample and starts it. It needs Blood 0.0.26 ($BLOOD, or blood on the PATH).
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p out
(cd ../.. && "${BLOOD:-blood}" build outpost.main -o samples/outpost/out/outpost)
exec ./out/outpost "$@"
