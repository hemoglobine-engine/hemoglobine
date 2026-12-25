#!/usr/bin/env -S uv run -q --script
# /// script
# requires-python = ">=3.11"
# ///
"""Checks the modules against the tables in docs/modules.md, and the examples in the docs against the code: tools/modules.py

It refuses a module without a row, a use that the row does not name, a name in the row that the code does not use,
and a use of a module that stands lower. The three tables count as one, in the order of the file.
It also refuses an example with `module.name` when the module has no such public name.
"""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
ROW = re.compile(r"^\| `(\w+)` \|[^|]*\|([^|]*)\|$", re.M)
PUBLIC = re.compile(r"^\s*(?:@\w+(?:\([^)]*\))?\s*)*pub (?:linear |shareable |extern )*(?:fn|struct|enum|const|trait|service|error|type) (\w+)", re.M)
EXAMPLE = re.compile(r"```blood\n(.*?)```|`([^`\n]+)`", re.S)
FILE_ENDINGS = {"blood", "metal", "json", "md", "py", "sh", "cfg"}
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
for path in [ROOT / "README.md", *sorted((ROOT / "docs").rglob("*.md"))]:
    for block, span in EXAMPLE.findall(path.read_text()):
        for module, word in USE.findall(QUIET.sub("", block or span)):
            if module in public and word not in public[module] and word not in FILE_ENDINGS:
                wrong.append(f"{path.relative_to(ROOT)}: an example uses {module}.{word}, which does not exist")
if wrong:
    sys.exit("\n".join(sorted(wrong)))
print(f"ok: {len(table)} modules")
