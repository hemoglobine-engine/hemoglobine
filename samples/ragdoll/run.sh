#!/usr/bin/env bash
# Builds the sample and prints how a limp body falls and comes to rest. ./run.sh --help tells the names.
# It needs Blood 0.0.22 ($BLOOD, or blood on the PATH).
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p out
(cd ../.. && "${BLOOD:-blood}" build ragdoll_sample.main -o samples/ragdoll/out/ragdoll)
exec ./out/ragdoll "$@"
