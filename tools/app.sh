#!/usr/bin/env bash
# Makes a macOS app from a built program and its files.
#   tools/app.sh --profile [--program out/my_game] [--compiled-shaders DIR]
# --profile uses the saved Mac settings. Without --program it links the game with --release, as the Build panel of the editor does.
#   tools/app.sh --app "out/My Game.app" --program out/my_game --id local.my_game [--icon PICTURE.png] [--version 0.1] [--category CATEGORY] [--compiled-shaders DIR] [--with-engine] [FILE ...]
# Start it in the folder of the game. Each FILE is a file or a folder with a path inside that folder. The app holds it under the same
# path, and application.App reads it there. If a FILE holds a Slang shader, the program compiles the shaders into the app, so another Mac needs no slangc.
# With --compiled-shaders, give the compiled_shaders directory matching this build.
# With --with-engine, a fresh Metal pack is linked offline unless a complete
# engine pack from tools/pack_shaders.sh is supplied.
# The profile checks current engine source keys and payloads before signing.
# Custom file lists without --with-engine check only for both file types.
# Packaging then copies both shader targets without starting the supplied program.
# --with-engine adds the shaders and the starter fonts of the engine, as Export in the editor does.
# With --with-engine, omit FILE to use the editor's list of project files.
# CATEGORY is a type of Apple, for example public.app-category.puzzle-games.
# The script leaves an existing app in place. Choose another name to build again.
set -euo pipefail
fail() { echo "app.sh: error: $1" >&2; exit 1; }
app='' program='' id='' icon='' version=0.1 compiled='' with_engine='' category=public.app-category.games
files=()
profile=no
overrides=no
while [ $# -gt 0 ]; do
	case $1 in
		--profile) profile=yes; shift ;;
		--with-engine) with_engine=yes; overrides=yes; shift ;;
		--app|--program|--id|--icon|--version|--category|--compiled-shaders)
			case $1 in --program|--compiled-shaders) ;; *) overrides=yes ;; esac
			[ $# -ge 2 ] || fail "$1 needs a value"
			case $1 in
				--app) app=$2 ;;
				--program) program=$2 ;;
				--id) id=$2 ;;
				--icon) icon=$2 ;;
				--version) version=$2 ;;
				--category) category=$2 ;;
				--compiled-shaders) [ -n "$2" ] || fail 'give a shader directory'; compiled=$2 ;;
			esac
			shift 2 ;;
		--*) fail "unknown option $1" ;;
		*) files+=("$1"); shift ;;
	esac
done
if [ "$profile" = yes ]; then
	[ "$overrides" = no ] && [ ${#files[@]} -eq 0 ] || fail '--profile accepts only --program and --compiled-shaders'
else
	[ -n "$app" ] && [ -n "$program" ] && [ -n "$id" ] || fail 'give --app, --program and --id'
	[ ${#files[@]} -gt 0 ] || [ -n "$with_engine" ] || fail 'give a FILE or use --with-engine for the project files'
fi
engine=$(cd "$(dirname "$0")/.." && pwd -P)
project=$(pwd -P)
blood=${BLOOD:-$(command -v blood || echo "$HOME/.blood/bin/blood")}
# Build in the engine workspace, then pass the original project directory to workbench.
packer=$(mktemp -d "${TMPDIR:-/tmp}/hemoglobine-app.XXXXXXXX")
trap 'rm -rf "$packer"' EXIT
(cd "$engine" && "$blood" build mac_app.main -o "$packer/mac_app")
if [ "$profile" = yes ] && [ -z "$program" ]; then
	# The Build panel links the current source with --release (modules/app/workbench/pack_app.blood, AppPlan.steps). Link the same program here.
	manifest=$project/package.blood
	[ -f "$manifest" ] || fail "there is no $manifest"
	package=$(grep -o 'name:[^"]*"[^"]*"' "$manifest" | head -n 1 | sed 's/^[^"]*"\(.*\)"$/\1/' || true)
	entry=$(grep -o 'entry:[^"]*"[^"]*"' "$manifest" | head -n 1 | sed 's/^[^"]*"\(.*\)"$/\1/' || true)
	[ -n "$entry" ] || fail "cannot find the entry in $manifest"
	case $package in ''|.*|*/*|*\\*) fail "the package in $manifest needs a valid program name" ;; esac
	workspace=$project
	while [ ! -f "$workspace/workspace.blood" ]; do
		[ "$workspace" != / ] || fail "there is no workspace.blood in $project or above it"
		workspace=$(dirname "$workspace")
	done
	mkdir "$packer/program"
	echo "app.sh: linking $entry with --release" >&2
	(cd "$workspace" && "$blood" build "$entry" --release -o "$packer/program/$package")
	program=$packer/program/$package
fi
if [ "$profile" = yes ]; then
	"$packer/mac_app" "$engine" "$project" --profile "$program" "$compiled"
else
	"$packer/mac_app" "$engine" "$project" "$app" "$program" "$id" "$icon" "$version" "$category" "$compiled" "$with_engine" ${files[@]+"${files[@]}"}
fi
