#!/usr/bin/env bash
# Makes a new project with the steps of New project in the editor: tools/new_project.sh NAME [FOLDER] [--level FILE] [--package NAME] [--json]
# NAME is what the player sees. FOLDER must not exist yet, and without it the project goes beside this engine, under the name of its package.
# --level starts with a copy of a level.json or *.level.json of another project, with its kinds, prefabs, models, other files and their licence files.
# --package names the package. Without it the name comes from NAME.
# The steps go to stderr. The answer goes to stdout: the folder and the commands that build and start the game, or one JSON object with --json.
# The exit code is 0 when the project is there, 1 when a step failed, 2 for wrong use, 3 for a taken name, 4 when the folder is there already,
# and 128 and the number of the signal after ctrl-C (130), SIGTERM (143) or a closed terminal (129). Only 0 leaves a project behind.
# It builds the program first. It needs Git and Blood 0.0.26 ($BLOOD, blood on the PATH, or ~/.blood/bin/blood).
set -euo pipefail
engine=$(cd "$(dirname "$0")/.." && pwd)
export BLOOD=${BLOOD:-$(command -v blood || echo "$HOME/.blood/bin/blood")}
program=$engine/apps/new_project/out/new_project
mkdir -p "$(dirname "$program")"
if ! (cd "$engine" && "$BLOOD" build new_project.main -o "$program") >&2; then
	echo "new_project.sh: error: the program does not build" >&2
	exit 1
fi
exec "$program" --engine "$engine" "$@"
