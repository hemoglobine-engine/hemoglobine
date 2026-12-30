#!/usr/bin/env bash
# Builds the sample and starts it. It needs Blood 0.0.26 ($BLOOD, or blood on the PATH).
# ./run.sh --yard adds 576 powered rollers and 12 crates across four conveyors.
# ./run.sh --record FILE keeps the input of a run, and ./run.sh --play FILE plays it again.
# ./run.sh --help lists controls and script options.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p out
(cd ../.. && "${BLOOD:-blood}" build crates.main -o samples/crates/out/crates)
exec ./out/crates "$@"
