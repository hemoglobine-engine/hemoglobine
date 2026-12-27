"""Print the required pages and, optionally, verbatim rules from their chapters."""
import argparse
from functools import lru_cache
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent
CORE = ("START-HERE.md", "core/laws.md", "core/workflow.md")
FAMILIES = ("AXES", "WORK", "TIME", "RIG", "FEET", "WALK", "RUN", "MOVE",
            "JUMP", "UPPER", "POSE", "BEAST", "CHECK", "FIX", "HAND", "USE", "VIEW")


@lru_cache(maxsize=None)
def chapter(number):
    path, = (ROOT / "chapters").glob(f"{number:02d}-*.md")
    return path.relative_to(ROOT).as_posix(), path.read_text(encoding="utf-8")


def lookup(item):
    """Return a source path and a complete section, chapter or table row."""
    family, _, number = item.upper().partition("-")
    if family == "GATE":
        path, doc = chapter(13)
    elif family in FAMILIES:
        path, doc = chapter(FAMILIES.index(family) + 1)
    else:
        raise ValueError(f"Unknown rule family in {item!r}")
    if item.upper() == family:
        return path, doc
    if not re.fullmatch("[0-9]{1,2}", number):
        raise ValueError(f"Expected a rule ID such as HAND-8 or GATE-37, got {item!r}")
    n = int(number)
    key = f"{family}-{n}"
    if family in ("GATE", "AXES"):
        if family == "AXES":
            start, label = "| Id | Check |", key
        elif n < 31:
            start, label = "| Gate | For |", f"{n:02d}"
        else:
            start, label = "| Gate | Fails when |", key
        table = doc[doc.index(start):].split("\n\n", 1)[0].splitlines()
        # GATE-06 has separate walking and running/jumping rows.
        rows = [s for s in table[2:] if s.split("|")[1].strip().split()[0] == label]
        if rows:
            return path, "\n".join(table[:2] + rows) + "\n"
    else:
        for block in re.split(r"(?m)(?=^### [A-Z]+-\d+ )", doc):
            if block.startswith("### " + key + " "):
                return path, block
    raise ValueError(f"No rule {item!r} in {path}")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--lookup", action="store_true",
                     help="Only the requested sections, when the core is already loaded")
    cli.add_argument("ids", nargs="*", help="Rule, gate or chapter family, e.g. AXES-2 HAND-8 GATE-37 VIEW")
    args = cli.parse_args()
    if args.lookup and not args.ids:
        cli.error("--lookup requires a rule ID or chapter family")
    try:
        selected = [(item, *lookup(item)) for item in dict.fromkeys(args.ids)]
    except ValueError as exc:
        cli.error(str(exc))
    if not args.lookup:
        for name in CORE:
            page = (ROOT / name).read_text(encoding="utf-8")
            # The combined output is read from the root, one level above core/.
            if name.startswith("core/"):
                page = page.replace("](../", "](")
            print(page)
    for item, path, section in selected:
        print(f"\n[{item.upper()}]({path})\n\n{section}")


if __name__ == "__main__":
    main()
