#!/usr/bin/env bash
# Bakes TO/<name>.bdc, a rig with all of its clips, from FROM/<name>.bd: every rig there, or the names given.
#   tools/rigs.sh FROM TO [name ...]
# It needs BoneDry ($BONEDRY, or bonedry on the PATH). An error or a warning of its checks stops the bake.
set -euo pipefail
[ $# -ge 2 ] || { echo "rigs.sh: error: FROM TO [name ...]" >&2; exit 1; }
from=$1 to=$2; shift 2
bonedry=${BONEDRY:-bonedry}
command -v "$bonedry" >/dev/null || { echo "rigs.sh: error: BoneDry is not there. Give its path in BONEDRY" >&2; exit 1; }
names=("$@")
[ ${#names[@]} -gt 0 ] || names=($(cd "$from" && ls *.bd | sed 's/\.bd$//'))
mkdir -p "$to"
to=$(cd "$to" && pwd)
for n in "${names[@]}"; do
	[ "$to/$n.bdc" -nt "$from/$n.bd" ] && continue
	"$bonedry" eval --lint-all --strict --deny-warnings --out "$to/$n.bdc" "$from/$n.bd" >/dev/null
	echo "baked $n"
done
