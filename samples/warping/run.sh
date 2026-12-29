#!/usr/bin/env bash
# Builds the sample and prints what each warping technique changes. ./run.sh --help tells the names.
# It needs Blood 0.0.26 ($BLOOD, or blood on the PATH).
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p out
(cd ../.. && "${BLOOD:-blood}" build warping_sample.main -o samples/warping/out/warping)
exec ./out/warping "$@"
