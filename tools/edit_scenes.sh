#!/usr/bin/env bash
# Changes a level from the command line, without the editor: tools/edit_scenes.sh LEVEL.json [--dry-run] [--json] OPERATION [-- OPERATION]...
#   add ITEM X Y Z [NAME=VALUE]...   duplicate ID [DX DY DZ]   remove ID
#   move ID DX DY DZ                 move-to ID X Y Z          turn ID DEGREES
#   resize ID SIZE                   resize ID X Y Z           rename ID NAME
#   set ID NAME VALUE                clear ID NAME
# ID is a number, a name such as "Crate 12", or new for what the last add or duplicate has made.
# The operations run in their order. When one fails, the file stays as it was. --dry-run lists the same and saves nothing, and --json gives the answer as data.
# A running game that holds the level makes the change itself, so that its unsaved changes stay and undo takes the edit back.
# The exit code is 0 when it is done, 1 when it could not save or a game does not answer, 2 for wrong use, 3 when there is no such file, 4 when the level is broken, and 5 when the edit is refused.
# It builds the program first. It needs Blood 0.0.26 ($BLOOD, blood on the PATH, or ~/.blood/bin/blood).
set -euo pipefail
engine=$(cd "$(dirname "$0")/.." && pwd)
blood=${BLOOD:-$(command -v blood || echo "$HOME/.blood/bin/blood")}
program=$engine/apps/edit_scenes/out/edit_scenes
mkdir -p "$(dirname "$program")"
if ! (cd "$engine" && "$blood" build edit_scenes.main -o "$program") >&2; then
	echo "edit_scenes.sh: error: the program does not build" >&2
	exit 1
fi
exec "$program" "$@"
