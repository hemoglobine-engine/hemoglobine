#!/usr/bin/env python3
"""Compares the last states of two scripted runs bit by bit: tools/compare_states.py FIRST SECOND

A run writes its state with `--script TEXT --state FILE`. The answer is `equal` (status 0) if every number has the same bits in both files,
and `different` (status 1) at the first one that has not. There is no tolerance, and zero is not negative zero. A file that is no complete state,
and two states of different games, end with a message and status 2.
"""
import re
import sys
from itertools import zip_longest
from pathlib import Path

FORMAT = "hemoglobine state 1 "  # modules/app/replay/state_file.blood
NUMBER = re.compile(r"\w+ [0-9a-f]{16}")
PART = re.compile(r"\[\w+ \d+\]")


def read_state(path):
    """The name of the game, and the lines of its parts and numbers."""
    header, *lines = Path(path).read_text(encoding="utf-8").split("\n")
    if not header.startswith(FORMAT):
        raise ValueError("is not a state of this version")
    if len(lines) < 2 or lines.pop() != "":
        raise ValueError("is cut")
    end = lines.pop()
    numbers = sum(1 for line in lines if NUMBER.fullmatch(line))
    if end != f"end {numbers}":
        raise ValueError("is cut or damaged")
    if any(not NUMBER.fullmatch(line) and not PART.fullmatch(line) for line in lines):
        raise ValueError("is damaged")
    return header.removeprefix(FORMAT), lines


def main():
    if len(sys.argv) != 3:
        print(__doc__, file=sys.stderr)
        return 2
    states = []
    for path in sys.argv[1:]:
        try:
            states.append(read_state(path))
        except (OSError, ValueError) as problem:
            print(f"{path}: {problem}", file=sys.stderr)
            return 2
    (first_game, first), (second_game, second) = states
    if first_game != second_game:
        print(f"The states belong to two games: {first_game} and {second_game}", file=sys.stderr)
        return 2
    is_equal = all(a == b for a, b in zip_longest(first, second))
    print("equal" if is_equal else "different")
    return 0 if is_equal else 1


if __name__ == "__main__":
    sys.exit(main())
