#!/usr/bin/env bash
# Builds the sample and starts it with the given options. ./run.sh --help tells them.
# It needs Blood 0.0.26 ($BLOOD, or blood on the PATH).
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p out
(cd ../.. && "${BLOOD:-blood}" build animation_sample.main -o samples/animation/out/animation)
exec ./out/animation "$@"
