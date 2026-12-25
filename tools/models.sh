#!/usr/bin/env bash
# Makes TO/<name>.body, a model with its colours and its levels of detail, from FROM/<name>.forma: every text there, or the names given.
#   tools/models.sh FROM TO [name ...]
# All named parts of a text make its model. A name that starts with _ is a help and makes nothing by itself.
# An error or a warning of Forma stops the work.
# It needs uv and Forma ($FORMA, or forma on the PATH). A model is made again only when its text, Forma or tools/levels.py changed.
set -euo pipefail
[ $# -ge 2 ] || { echo "models.sh: error: FROM TO [name ...]" >&2; exit 1; }
from=$1 to=$2; shift 2
here=$(cd "$(dirname "$0")" && pwd)
forma=${FORMA:-forma}
command -v "$forma" >/dev/null || { echo "models.sh: error: Forma is not there. Give its path in FORMA" >&2; exit 1; }
tool=$( ("$forma" --version; cat "$here/levels.py"; grep "DETAIL_PIXELS:" "$here/../model_renderer/shader_data.blood") | shasum -a 256)
names=("$@")
[ ${#names[@]} -gt 0 ] || names=($(cd "$from" && ls *.forma | sed 's/\.forma$//'))
mkdir -p "$to"
work=$(mktemp -d "${TMPDIR:-/tmp}/models.XXXXXX")
trap 'rm -rf "${work:?}"' EXIT
for n in "${names[@]}"; do
	hash=$( (echo "$tool"; cat "$from/$n.forma") | shasum -a 256 | cut -c1-64)
	[ -f "$to/$n.body" ] && [ "$(head -c 68 "$to/$n.body" | tail -c 64)" = "$hash" ] && continue
	"$forma" eval --no-strict --scene --out "$work/$n.glb" "$from/$n.forma" > "$work/$n.said" 2>&1 && ! grep -q '^WARN' "$work/$n.said" || {
		grep -E '^(ERR|WARN)' "$work/$n.said" | tr '|' '\n' >&2
		echo "models.sh: error: could not make $n" >&2
		exit 1
	}
	uv run -q --script "$here/levels.py" "$work/$n.glb" "$to/$n.body" "$hash"
done
