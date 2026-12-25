#!/usr/bin/env bash
# Builds the sample and starts it. It needs Blood 0.0.22 ($BLOOD, or blood on the PATH).
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p out
(cd ../.. && "${BLOOD:-blood}" build level_editor_sample.main -o samples/level_editor/out/level_editor_sample)
exec ./out/level_editor_sample "$@"
