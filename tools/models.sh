#!/usr/bin/env bash
# Makes TO/<name>.body, a model with its colours and its levels of detail, from FROM/<name>.forma or FROM/<name>.glb: every file there, or the names given.
#   tools/models.sh FROM TO [name ...]
# All named parts of a text make its model. A name that starts with _ is a help and makes nothing by itself.
# An error or a warning of Forma stops the work.
# A .glb comes from Blender or from a model pack. Its textures go into TO/textures. docs/guide/picture.md says what the engine reads of it.
# It needs uv, and for a .forma also Forma ($FORMA, or forma on the PATH). A model is made again only when its file, Forma or tools/levels.py changed.
set -euo pipefail
fail() { echo "models.sh: error: $1" >&2; exit 1; }
[ $# -ge 2 ] || fail "FROM TO [name ...]"
from=$1 to=$2; shift 2
here=$(cd "$(dirname "$0")" && pwd)
forma=${FORMA:-forma}
levels=$(cat "$here/levels.py"; grep "DETAIL_PIXELS:" "$here/../modules/rendering/model_renderer/shader_data.blood")
forma_tool=
names=("$@")
[ ${#names[@]} -gt 0 ] || names=($(cd "$from" && find . -maxdepth 1 \( -name '*.forma' -o -name '*.glb' \) | sed 's/^\.\///; s/\.[a-z]*$//' | LC_ALL=C sort))
mkdir -p "$to"
work=$(mktemp -d "${TMPDIR:-/tmp}/models.XXXXXX")
trap 'rm -rf "${work:?}"' EXIT
is_made() { [ -f "$to/$1.body" ] && [ "$(head -c 68 "$to/$1.body" | tail -c 64)" = "$2" ]; }
for n in "${names[@]}"; do
	if [ -f "$from/$n.glb" ]; then
		[ ! -f "$from/$n.forma" ] || fail "$from has both $n.glb and $n.forma"
		hash=$( (echo "$levels"; cat "$from/$n.glb") | shasum -a 256 | cut -c1-64)
		is_made "$n" "$hash" || uv run -q --script "$here/levels.py" "$from/$n.glb" "$to/$n.body" "$hash" warn
		continue
	fi
	[ -f "$from/$n.forma" ] || fail "$from has no $n.forma and no $n.glb"
	if [ -z "$forma_tool" ]; then
		command -v "$forma" >/dev/null || fail "Forma is not there. Give its path in FORMA"
		forma_tool=$( ("$forma" --version; echo "$levels") | shasum -a 256)
	fi
	hash=$( (echo "$forma_tool"; cat "$from/$n.forma") | shasum -a 256 | cut -c1-64)
	is_made "$n" "$hash" && continue
	"$forma" eval --no-strict --scene --out "$work/$n.glb" "$from/$n.forma" > "$work/$n.said" 2>&1 && ! grep -q '^WARN' "$work/$n.said" || {
		grep -E '^(ERR|WARN)' "$work/$n.said" | tr '|' '\n' >&2
		fail "could not make $n: each line above must go, because a warning (WARN) of Forma also stops the work"
	}
	uv run -q --script "$here/levels.py" "$work/$n.glb" "$to/$n.body" "$hash"
done
