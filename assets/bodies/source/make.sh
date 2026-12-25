#!/usr/bin/env bash
# Makes ../human.mesh or ../dog.mesh from the scripts beside it: ./make.sh WORK [dog], a folder for the regions. It needs Baku ($BAKU, or ba on the PATH).
set -euo pipefail
[ $# -ge 1 ] || { echo "make.sh: error: WORK [dog]" >&2; exit 1; }
here=$(cd "$(dirname "$0")" && pwd)
case "${2:-human}" in
	human) script=make.js mesh=human.mesh rig=humanoid.json session=body ;;
	dog) script=dog.js mesh=dog.mesh rig=dog.json session=dog ;;
	*) echo "make.sh: error: the body is human or dog" >&2; exit 1 ;;
esac
mkdir -p "$1"
work=$(cd "$1" && pwd)
cp "$here/../../skeletons/$rig" "$work/$rig"
"${BAKU:-ba}" --session "$session" script "$here/$script" --root "$work" --module_paths "$here" --timeout_ms 1800000
"${BAKU:-ba}" --session "$session" session.shutdown
cp "$work/$mesh" "$here/../$mesh"
