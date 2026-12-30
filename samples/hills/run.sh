#!/usr/bin/env bash
# Builds the sample and starts it. It needs Blood 0.0.26 ($BLOOD, or blood on the PATH).
# ./run.sh --jump lets the space bar jump. With --script it also reports how the figure stays inside of the limit.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p out
(cd ../.. && "${BLOOD:-blood}" build hills.main -o samples/hills/out/hills)
exec ./out/hills "$@"
