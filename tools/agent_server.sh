#!/usr/bin/env bash
# Runs the MCP server of the engine, through which agents build, start, check and change games: tools/agent_server.sh [WORKSPACE]
# WORKSPACE is the folder with workspace.blood, and the current folder without it. An agent starts this script through .mcp.json.
# It builds the server first. While the code of the engine does not compile, the last server that did is good enough.
# It needs Blood 0.0.26 ($BLOOD, blood on the PATH, or ~/.blood/bin/blood).
set -euo pipefail
root=$(cd "${1:-.}" && pwd)
engine=$(cd "$(dirname "$0")/.." && pwd)
export BLOOD=${BLOOD:-$(command -v blood || echo "$HOME/.blood/bin/blood")}
program=$engine/apps/agent_server/out/agent_server
if [ "$engine" = "$root/out/engine" ]; then program=$root/out/agent_server; fi
mkdir -p "$(dirname "$program")"
cd "$engine"
if ! "$BLOOD" build agent_server.main -o "$program" >&2; then
	[ "$engine" != "$root/out/engine" ] && [ -x "$program" ] || { echo "agent_server.sh: error: the server does not build" >&2; exit 1; }
	echo "agent_server.sh: the engine does not compile, so the last server runs" >&2
fi
exec "$program" --root "$root"
