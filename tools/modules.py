#!/usr/bin/env -S uv run -q --script
# /// script
# requires-python = ">=3.11"
# ///
"""Checks the modules against the tables in docs/modules.md, and the examples in the docs against the code: tools/modules.py

It refuses a module without a row, a use that the row does not name, a name in the row that the code does not use,
and a use of a module that stands lower. The three tables count as one, in the order of the file.
It also refuses an example with `module.name` when the module has no such public name, and a module that does not lie
in the group folder that the table of the folders names, and a built clip that does not fit to its record. It names the clips that are open, older than their sources or not built. It refuses a correction of a measured clip that is stale or that the built clip does not hold.
"""
import pathlib
import re
import sys

import built_clips
import compendium_corrections

ROOT = pathlib.Path(__file__).resolve().parent.parent
ROW = re.compile(r"^\| `(\w+)` \|[^|]*\|([^|]*)\|$", re.M)
PUBLIC = re.compile(r"^\s*(?:@\w+(?:\([^)]*\))?\s*)*pub (?:linear |shareable |extern )*(?:fn|struct|enum|const|trait|service|error|type|bundle) (\w+)", re.M)
EXAMPLE = re.compile(r"```blood\n(.*?)```|`([^`\n]+)`", re.S)
FILE_ENDINGS = {"blood", "metal", "slang", "json", "md", "py", "sh", "cfg"}
USE = re.compile(r"(?<![\w.$])([a-z]\w*)\.(\w+)")
QUIET = re.compile(r"//[^\n]*")
GROUP = re.compile(r"^\| `modules/(\w+)/` \|([^|]*)\|$", re.M)

page = (ROOT / "docs/modules.md").read_text()
table = {name: set(re.findall(r"`(\w+)`", uses)) for name, uses in ROW.findall(page)}
order = {name: at for at, name in enumerate(table)}
folders = {(group, name) for group, names in GROUP.findall(page) for name in re.findall(r"`(\w+)`", names)}
texts = {}
for path in sorted(ROOT.glob("modules/*/*/**/*.blood")):
    texts.setdefault(path.relative_to(ROOT).parts[2], []).append((path, QUIET.sub("", path.read_text())))
public = {name: {word for _, text in files for word in PUBLIC.findall(text)} for name, files in texts.items()}

wrong = built_clips.faults() + compendium_corrections.faults()
found = {(path.relative_to(ROOT).parts[1], name) for name, files in texts.items() for path, _ in files}
for group, name in found - folders:
    wrong.append(f"modules/{group}/{name}: the table of the folders in docs/modules.md does not name it there")
for group, name in folders - found:
    wrong.append(f"modules/{group}/{name}: the table of the folders in docs/modules.md names it, but it is not there")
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
        # Inline examples in the supplied book refer to its own Python objects.
        if span and path.is_relative_to(ROOT / "docs/animation-compendium"):
            continue
        for module, word in USE.findall(QUIET.sub("", block or span)):
            if module in public and word not in public[module] and word not in FILE_ENDINGS:
                wrong.append(f"{path.relative_to(ROOT)}: an example uses {module}.{word}, which does not exist")
if wrong:
    sys.exit("\n".join(sorted(wrong)))
print(f"ok: {len(table)} modules")
if unknown := built_clips.without_records():
    print(f"not checked, because no built clip has a record of its sources: {', '.join(unknown)}")
for what, names in [("miss a hold", built_clips.clips_with("open")), ("are older than their sources", built_clips.clips_with("earlier")), ("are not built", built_clips.not_built())]:
    if names:
        print(f"{len(names)} clips {what}: {', '.join(names)}")
