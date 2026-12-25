#!/usr/bin/env bash
# Makes the models of the sample in assets/models. A prop of ../../assets/props with no text in models/ gets a model from its shapes.
# It needs what tools/models.sh needs.
set -euo pipefail
cd "$(dirname "$0")"
work=$(mktemp -d "${TMPDIR:-/tmp}/props.XXXXXX")
trap 'rm -rf "${work:?}"' EXIT
../../tools/models.sh models assets/models
python3 props.py ../../assets/props models "$work"
if ls "$work"/*.forma >/dev/null 2>&1; then ../../tools/models.sh "$work" assets/models; fi
