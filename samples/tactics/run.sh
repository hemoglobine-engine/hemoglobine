#!/usr/bin/env bash
# Builds the sample and starts it. It needs Blood 0.0.22 ($BLOOD, or blood on the PATH).
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p out
(cd ../.. && "${BLOOD:-blood}" build tactics.main -o samples/tactics/out/tactics)
exec ./out/tactics "$@"
