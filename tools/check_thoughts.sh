#!/usr/bin/env bash
# Checks files of thoughts with the parser of the engine, without a game and without the editor: tools/check_thoughts.sh [FOLDER or FILE]...
# A folder means each JSON file in it and in its folder assets that has a list "thoughts". Without a path it is the current folder.
# The exit code is 0 without an error, 1 with one, and 2 when it cannot check, so a build can refuse.
# It builds the program first. It needs Blood 0.0.26 ($BLOOD, blood on the PATH, or ~/.blood/bin/blood).
set -euo pipefail
engine=$(cd "$(dirname "$0")/.." && pwd)
blood=${BLOOD:-$(command -v blood || echo "$HOME/.blood/bin/blood")}
program=$engine/apps/check_thoughts/out/check_thoughts
mkdir -p "$(dirname "$program")"
if ! (cd "$engine" && "$blood" build check_thoughts.main -o "$program") >&2; then
	echo "check_thoughts.sh: error: the program does not build" >&2
	exit 2
fi
exec "$program" "$@"
