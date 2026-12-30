#!/usr/bin/env bash
# Visits every state of the rule for holding the game clock, and compares each action with the clock of the engine: tools/check_clock.sh [--limit STATES] [--planted-fault]
# The rule: a held clock plays only the steps that somebody asks for. The actions are pause, resume, hold, let go, step and frame.
# --limit stops after so many states. Such a visit never counts as proven. --planted-fault checks a copy of the rule with a fault, to show the actions that lead to it.
# The exit code is 0 when all is proven, 1 when the rule is broken, 2 when it cannot check, and 3 when the limit stopped the visit.
# It builds the program first. It needs Blood 0.0.26 ($BLOOD, blood on the PATH, or ~/.blood/bin/blood), and the internet once, for the package verify.
set -euo pipefail
engine=$(cd "$(dirname "$0")/.." && pwd)
blood=${BLOOD:-$(command -v blood || echo "$HOME/.blood/bin/blood")}
program=$engine/apps/check_clock/out/check_clock
mkdir -p "$(dirname "$program")"
if ! (cd "$engine" && "$blood" build check_clock.main -o "$program") >&2; then
	echo "check_clock.sh: error: the program does not build" >&2
	exit 2
fi
exec "$program" "$@"
