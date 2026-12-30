#!/usr/bin/env bash
# Makes TO/<name>.body, a model with its colours or materials and its levels of detail, from FROM/<name>.forma, FROM/<name>.glb or FROM/<name>.gltf: every file there, or the names given.
#   tools/models.sh [--max-texture-size PIXELS] FROM TO [name ...]
# The texture limit discards the largest mip levels of the glTF textures before compression.
# All named parts of a text make its model. A name that starts with _ is a help and makes nothing by itself.
# An error or a warning of Forma stops the work.
# A .glb or a .gltf comes from Blender or from a model pack. Its textures go into TO/textures, compressed as .dds. docs/guide/picture.md says what the engine reads of it.
# FROM/<name>.import.json keeps the scale, up axis, texture limit and detail of an editor import.
# A glTF skin also produces TO/<name>.character with its rig and clips. tools/gltf_steps.py adds the keys of bones that switch without a blend and names these bones.
# FROM/<name>.subdivision.json makes a smooth surface from a .forma, .glb or .gltf. docs/model_format.md names its keys.
# It needs uv, for a .forma also Forma ($FORMA, or forma on the PATH), and for textures basisu (brew install basis_universal). A model is made again only when its file, a file that a .gltf names, Forma, tools/levels.py or what that imports changed.
set -euo pipefail
fail() { echo "models.sh: error: $1" >&2; exit 1; }
limit=0
if [ "${1:-}" = --max-texture-size ]; then
    [[ ${2:-} =~ ^[1-9][0-9]*$ ]] || fail "expected a positive number of pixels"
    limit=$2
    shift 2
fi
[ $# -ge 2 ] || fail "[--max-texture-size PIXELS] FROM TO [name ...]"
from=$1 to=$2; shift 2
here=$(cd "$(dirname "$0")" && pwd)
forma=${FORMA:-forma}
levels=$(cat "$here/levels.py" "$here/gltf_model.py" "$here/gltf_character.py" "$here/model_import.py" "$here/tangents.py" "$here/textures.py" "$here/subdivision.py"; grep "DETAIL_PIXELS:" "$here/../modules/rendering/model_renderer/shader_data.blood")
forma_tool=
names=("$@")
[ ${#names[@]} -gt 0 ] || names=($(cd "$from" && find . -maxdepth 1 \( -name '*.forma' -o -name '*.glb' -o -name '*.gltf' \) | sed 's/^\.\///; s/\.[a-z]*$//' | LC_ALL=C sort))
mkdir -p "$to"
work=$(mktemp -d "${TMPDIR:-/tmp}/models.XXXXXX")
trap 'rm -rf "${work:?}"' EXIT
is_made() { [ -f "$to/$1.body" ] && [ "$(head -c 68 "$to/$1.body" | tail -c 64)" = "$2" ]; }
for n in "${names[@]}"; do
	sources=()
	for ending in forma glb gltf; do [ ! -f "$from/$n.$ending" ] || sources+=("$n.$ending"); done
	[ ${#sources[@]} -gt 0 ] || fail "$from has no $n.forma, no $n.glb and no $n.gltf"
	[ ${#sources[@]} -eq 1 ] || fail "$from has both ${sources[0]} and ${sources[1]}"
	if [ "${sources[0]}" != "$n.forma" ]; then
		file="$from/${sources[0]}"
		input=$(uv run -q --script "$here/levels.py" --hash "$file")
		# Only a file with step keys depends on their tool. Every other model keeps its hash and its bytes.
		steps=
		[[ $input != *" skin" ]] || steps=$(uv run -q --script "$here/gltf_steps.py" "$file")
		hash=$( (echo "$levels"; echo "$limit"; echo "$input"; [ -z "$steps" ] || cat "$here/gltf_steps.py") | shasum -a 256 | cut -c1-64)
		if ! is_made "$n" "$hash" || [[ $input == *" skin" && ! -f "$to/$n.character" ]]; then
			uv run -q --script "$here/levels.py" "$file" "$to/$n.body" "$hash" gltf "$limit"
			# Without its step keys the character is not finished, so the next run must make it again.
			[ -z "$steps" ] || uv run -q --script "$here/gltf_steps.py" "$file" "$to/$n.character" || { rm -f "$to/$n.body"; fail "could not keep the step keys of $n"; }
		fi
		continue
	fi
	if [ -z "$forma_tool" ]; then
		command -v "$forma" >/dev/null || fail "Forma is not there. Give its path in FORMA"
		forma_tool=$( ("$forma" --version; echo "$levels") | shasum -a 256)
	fi
	sidecar="$from/$n.subdivision.json"
	hash=$( (
		echo "$forma_tool"
		shasum -a 256 < "$from/$n.forma"
		if [ -f "$sidecar" ]; then shasum -a 256 < "$sidecar"; fi
	) | shasum -a 256 | cut -c1-64)
	is_made "$n" "$hash" && continue
	"$forma" eval --no-strict --scene --out "$work/$n.glb" "$from/$n.forma" > "$work/$n.said" 2>&1 && ! grep -q '^WARN' "$work/$n.said" || {
		grep -E '^(ERR|WARN)' "$work/$n.said" | tr '|' '\n' >&2
		fail "could not make $n: each line above must go, because a warning (WARN) of Forma also stops the work"
	}
	if [ -f "$sidecar" ]; then cp "$sidecar" "$work/$n.subdivision.json"; fi
	uv run -q --script "$here/levels.py" "$work/$n.glb" "$to/$n.body" "$hash"
done
