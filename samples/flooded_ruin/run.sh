#!/usr/bin/env bash
# Builds the sample and starts it. It needs Blood 0.0.22 ($BLOOD, or blood on the PATH).
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p out
(cd ../.. && "${BLOOD:-blood}" build flooded_ruin.main -o samples/flooded_ruin/out/flooded_ruin)
exec ./out/flooded_ruin "$@"
