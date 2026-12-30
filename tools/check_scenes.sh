#!/usr/bin/env bash
# Checks level files by plain computation, without a game, a window or a graphics card: tools/check_scenes.sh [FOLDER or FILE]... [--json] [--all] [--repair [--dry-run]]
# A folder means all levels below it, and a changed level, kinds.json, rules.json, .prefab or .body file means the levels that it has a part in. Without either it is the current folder.
# --json prints the whole report, and --all also what passed.
# --repair mends the simple faults: it changes a level once, checks again and names each fault that is left. With --dry-run it lists each change and saves nothing.
# A running game that edits the level makes the changes itself, so nothing that it has not saved is lost. With --json both print the list as data.
# The exit code is 0 without a fault, 1 with one, and 2 when it could not check, so a build can refuse. After --repair it counts what is left, and 2 also means that a level could not be repaired. The dry run ends with the code of the real one.
# --hook [FOLDER] reads the JSON of a hook of Claude Code on stdin, and refuses with 2 and the faults on stderr. Anything else ends with 0.
# After an edit (PostToolUse) it refuses while a level of that file has faults. At each end (Stop, SubagentStop, and PreToolUse of SubagentHandback) it refuses
# until the faults are mended, or named in the last message.
# It builds the program once, and again when the code of the checks has changed. It needs Blood 0.0.26 ($BLOOD, blood on the PATH, or ~/.blood/bin/blood).
set -euo pipefail

is_hook=
for argument in "$@"; do [ "$argument" = --hook ] && is_hook=1; done
if [ -n "$is_hook" ]; then
	input=$(</dev/stdin)
	# Most edits have nothing to do with levels, and they should not wait for a build.
	case $input in *.json* | *.prefab* | *.body* | *Stop* | *SubagentHandback*) ;; *) exit 0 ;; esac
fi

give_up() {
	echo "check_scenes.sh: $1" >&2
	[ -n "$is_hook" ] && exit 0
	exit 2
}

here=${0%/*}
engine=$(cd "$here/.." && pwd)
folder=$engine/apps/check_scenes/out
program=$folder/check_scenes
tried=$folder/last_try
lock=$folder/lock
modules=$engine/modules
sources=("$engine/apps/check_scenes" "$modules/scenes/scene_checks" "$modules/scenes/levels" "$modules/scenes/level_commands" "$modules/scenes/level_editor" "$modules/app/harness" "$modules/foundation/saved_files" "$modules/scenes/object_relations" "$modules/scenes/static_world" "$modules/foundation/data_tables" "$modules/rendering/models" "$modules/app/game_rules" "$modules/characters/character_mesh" "$modules/characters/skeleton" "$modules/characters/body_measure" "$modules/characters/armature")

# It runs after each edit of an agent, so it starts no other program.
needs_build() {
	[ -e "$tried" ] || return 0
	local source file
	for source in "${sources[@]}"; do for file in "$source"/*.blood; do [ "$file" -nt "$tried" ] && return 0; done; done
	return 1
}

build() {
	local blood=${BLOOD:-$(command -v blood || echo "$HOME/.blood/bin/blood")}
	command -v "$blood" >/dev/null || return 1
	# The mark is older than the build, so an edit during the build counts as a new one.
	touch "$tried.new"
	(cd "$engine" && "$blood" build check_scenes.main -o "$program.new" --release) >"$folder/build.log" 2>&1 && mv "$program.new" "$program" && is_built=1 || is_built=
	# Code that does not compile is not built again before it changes.
	mv "$tried.new" "$tried"
	[ -n "$is_built" ]
}

if needs_build; then
	mkdir -p "$folder"
	# A build that was killed leaves its lock behind.
	[ -z "$(find "$lock" -maxdepth 0 -mmin +5 2>/dev/null)" ] || rmdir "$lock" 2>/dev/null || true
	# One call builds. The others take the last program, or wait for the first one.
	if mkdir "$lock" 2>/dev/null; then
		trap 'rmdir "$lock" 2>/dev/null || true' EXIT
		build || [ ! -x "$program" ] || echo "check_scenes.sh: the checks do not build, so the last program runs. See $folder/build.log" >&2
		rmdir "$lock" && trap - EXIT
	else
		for _ in $(seq 600); do [ -x "$program" ] || [ ! -d "$lock" ] && break; sleep 0.1; done
	fi
fi
[ -x "$program" ] || give_up "there is no program to check with. It needs Blood 0.0.26, and $folder/build.log says why a build failed"

if [ -z "$is_hook" ]; then exec "$program" "$@"; fi
code=0
printf '%s' "$input" | "$program" "$@" || code=$?
# Only 0 and 2 are answers to a hook.
[ "$code" = 0 ] || [ "$code" = 2 ] || give_up "the program ended with $code"
exit "$code"
