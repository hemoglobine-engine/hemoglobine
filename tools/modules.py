#!/usr/bin/env -S uv run -q --script
# /// script
# requires-python = ">=3.11"
# ///
"""Checks the modules against the tables in docs/modules.md: tools/modules.py

It refuses a module without a row, a use that the row does not name, a name in the row that the code does not use,
and a use of a module that stands lower. The three tables count as one, in the order of the file.
"""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
ROW = re.compile(r"^\| `(\w+)` \|[^|]*\|([^|]*)\|$", re.M)
PUBLIC = re.compile(r"^\s*(?:@derive\([^)]*\)\s*)?pub (?:fn|struct|enum|const|trait|effect|error|type) (\w+)", re.M)
USE = re.compile(r"(?<![\w.$])([a-z]\w*)\.(\w+)")
QUIET = re.compile(r"//[^\n]*")

table = {name: set(re.findall(r"`(\w+)`", uses)) for name, uses in ROW.findall((ROOT / "docs/modules.md").read_text())}
order = {name: at for at, name in enumerate(table)}
texts = {}
for path in sorted(ROOT.glob("*/*.blood")):
    texts.setdefault(path.parent.name, []).append((path, QUIET.sub("", path.read_text())))
public = {name: {word for _, text in files for word in PUBLIC.findall(text)} for name, files in texts.items()}

wrong = []
for name in texts.keys() - table.keys():
    wrong.append(f"{name}: it has no row in docs/modules.md")
for name in table.keys() - texts.keys():
    wrong.append(f"{name}: it has a row in docs/modules.md, but no code")
for name in table.keys() & texts.keys():
    uses = {}
    for path, text in texts[name]:
        for line, words in enumerate(text.splitlines(), 1):
            for other, word in USE.findall(words):
                if other != name and word in public.get(other, ()):
                    uses.setdefault(other, f"{path.relative_to(ROOT)}:{line}")
    for other, where in uses.items():
        if other not in table[name]:
            wrong.append(f"{where}: {name} uses {other}, but its row does not name it")
        elif order[other] > order[name]:
            wrong.append(f"{where}: {name} uses {other}, which stands lower in the table")
    for other in table[name] - uses.keys():
        wrong.append(f"{name}: its row names {other}, but the code does not use it")
if wrong:
    sys.exit("\n".join(sorted(wrong)))
print(f"ok: {len(table)} modules")
