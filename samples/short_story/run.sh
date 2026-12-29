#!/usr/bin/env bash
# Builds the sample and starts it. It needs Blood 0.0.26 ($BLOOD, or blood on the PATH).
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p out
(cd ../.. && "${BLOOD:-blood}" build short_story.main -o samples/short_story/out/short_story)
exec ./out/short_story "$@"
