#!/usr/bin/env bash
# Opens the editor of the engine: tools/editor.sh [WORKSPACE] [--open GAME] [--headless] [--order TEXT]... [--model NAME] | --build | --app
# WORKSPACE is the folder with workspace.blood, and the current folder without it. --open starts with that game.
# --headless draws into memory, for agents. --build only builds the program.
# --order starts an agent with this order, as the page Agents does, and each further --order follows its answer. --model names its model.
# --glb-picture FILE.glb --picture-out FILE.png writes a picture of a GLB file and ends. --clip, --clip-time, --picture-size, --picture-heading and --picture-tint choose what it shows.
# --app bundles the workspace and compilers in "out/Hemoglobine Editor.app".
# It needs Blood 0.0.26 ($BLOOD, blood on the PATH, or ~/.blood/bin/blood).
set -euo pipefail
engine=$(cd "$(dirname "$0")/.." && pwd)
root=$PWD
only_build=false
makes_app=false
options=()
while [ $# -gt 0 ]; do
	case $1 in
	--build) only_build=true ;;
	--app) makes_app=true ;;
	--open) options+=(--open "${2:?--open needs the name of a game}"); shift ;;
	--headless) options+=(--headless) ;;
	--order) options+=(--order "${2:?--order needs the words for the agent}"); shift ;;
	--model) options+=(--model "${2:?--model needs a name}"); shift ;;
	--glb-picture | --picture-out | --clip | --clip-time | --picture-size | --picture-heading | --picture-tint) options+=("$1" "${2:?$1 needs a value}"); shift ;;
	-*) echo "editor.sh: error: there is no option $1" >&2; exit 1 ;;
	*) root=$(cd "$1" && pwd) ;;
	esac
	shift
done
export BLOOD=${BLOOD:-$(command -v blood || echo "$HOME/.blood/bin/blood")}
program=$engine/apps/game_editor/out/editor
entry=game_editor.main
cd "$engine"
if ! $makes_app && [ -f "$root/tools/editor/package.blood" ]; then
    entry=project_editor.main
    program=$root/out/project_editor
    cd "$root"
fi
mkdir -p "$(dirname "$program")"
if ! "$BLOOD" build "$entry" -o "$program" >&2; then
	if $only_build || $makes_app || [ ! -x "$program" ]; then
		echo "editor.sh: error: the editor does not build" >&2
		exit 1
	fi
	echo "editor.sh: the engine does not compile, so the last editor opens" >&2
fi
if $only_build; then exit 0; fi
if $makes_app; then exec "$program" --root "$engine" --make-app; fi
export HEMOGLOBINE_EDITOR_ENGINE="$engine"
cd "$root"
exec "$program" --root "$root" ${options[@]+"${options[@]}"}
