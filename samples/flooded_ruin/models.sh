#!/usr/bin/env bash
# Makes the models of the ruin in assets/models from ruin_models.py, a few at a time.
# It needs what tools/models.sh needs for a glTF file.
set -euo pipefail
cd "$(dirname "$0")"
work=$(mktemp -d "${TMPDIR:-/tmp}/ruin.XXXXXX")
trap 'rm -rf "${work:?}"' EXIT
uv run -q --script ruin_models.py "$work"
# The first one makes the pictures that most others share.
../../tools/models.sh "$work" assets/models gate oak_1 far_cliffs
(cd "$work" && ls ./*.gltf) | sed 's/^\.\///; s/\.gltf$//' | xargs -P 4 -n 8 ../../tools/models.sh "$work" assets/models
