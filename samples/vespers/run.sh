#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p out
export PATH="$PATH:$HOME/.blood/bin"
(cd ../.. && "${BLOOD:-blood}" build vespers.main -o samples/vespers/out/vespers)
exec ./out/vespers "$@"
