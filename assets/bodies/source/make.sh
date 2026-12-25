#!/usr/bin/env bash
# Makes ../human.mesh from the scripts beside it: ./make.sh WORK, a folder for the regions. It needs Baku ($BAKU, or ba on the PATH).
set -euo pipefail
[ $# -eq 1 ] || { echo "make.sh: error: WORK" >&2; exit 1; }
here=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$1"
work=$(cd "$1" && pwd)
cp "$here/../../skeletons/humanoid.json" "$work/humanoid.json"
"${BAKU:-ba}" --session body script "$here/make.js" --root "$work" --module_paths "$here" --timeout_ms 1800000
"${BAKU:-ba}" --session body session.shutdown
cp "$work/human.mesh" "$here/../human.mesh"
