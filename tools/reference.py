#!/usr/bin/env -S uv run -q --script
# /// script
# requires-python = ">=3.11"
# ///
"""Prints the public API of modules from the source.

tools/reference.py MODULE...
tools/reference.py --find WORD...

It shows public constants, enums, structs with their public fields and defaults, traits and functions, and where the
samples use the module. `--find WORD` searches public names, including qualified names like flat_renderer.Renderer.set_quality.
"""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
ROW = re.compile(r"^\| `(\w+)` \|([^|]*)\|([^|]*)\|$", re.M)
START = re.compile(r"^(?:@[\w.]+(?:\([^)]*\))? )*pub (fn|struct|enum|const|trait|effect|error|type|linear struct) ([\w.]+)")
KINDS = [("const", "Constants"), ("enum", "Enums"), ("struct", "Structs"), ("trait", "Traits"), ("fn", "Functions"), ("other", "Other")]
SAMPLE_LINES = 6


def balanced(lines, start):
    depth, end = 0, start
    while end < len(lines):
        text = re.sub(r'"(?:\\.|[^"\\])*"', '""', lines[end].split("//")[0])
        depth += sum(text.count(c) for c in "({[") - sum(text.count(c) for c in ")}]")
        if depth <= 0:
            return end
        end += 1
    return end - 1


def signature(text):
    """A function without its body: the first brace outside of brackets that does not belong to needs or fails opens it."""
    depth, at = 0, 0
    while at < len(text):
        char = text[at]
        if char in "([":
            depth += 1
        elif char in ")]":
            depth -= 1
        elif char == "=" and depth == 0 and text[at - 1] == " " and text[at + 1] == " ":
            return text[:at].rstrip()
        elif char == "{" and depth == 0:
            if not re.search(r"(needs|fails|from) $", text[:at]):
                return text[:at].rstrip()
            at = text.index("}", at)
        at += 1
    return text.rstrip()


def public_fields(text):
    if "\n" not in text:
        head, _, body = text.partition("{")
        fields = [part.strip() for part in re.split(r",\s*(?=(?:pub |priv )?\w+:)", body.rsplit("}", 1)[0])]
        shown = ", ".join(f.removeprefix("pub ") for f in fields if f.startswith("pub "))
        return f"{head.rstrip()} {{ {shown} }}" if shown else head.rstrip()
    head, *body, tail = text.split("\n")
    kept, notes, position = [], [], 0
    while position < len(body):
        line = body[position]
        end = balanced(body, position)
        if line.strip().startswith("//"):
            notes.append(line)
        else:
            if line.strip().startswith("pub "):
                kept += notes + body[position : end + 1]
            notes = []
        position = max(end, position) + 1
    return "\n".join([head, *(re.sub(r"^(\s+)pub ", r"\1", line) for line in kept), tail])


def entries(module):
    for path in sorted(ROOT.glob(f"modules/*/{module}/**/*.blood")):
        if path.name.endswith(("_test.blood", "_tests.blood")):
            continue
        lines, notes, position = path.read_text().split("\n"), [], 0
        while position < len(lines):
            line = lines[position]
            if line.startswith("//") or line.startswith("@"):
                if not START.match(line):
                    notes.append(line)
                    position += 1
                    continue
            found, end = START.match(line), balanced(lines, position)
            if found:
                kind, name = found[1].replace("linear ", ""), found[2]
                text = "\n".join(lines[position : end + 1])
                if kind == "fn":
                    text = signature(text)
                if kind == "struct":
                    text = public_fields(text)
                documents = [note for note in notes if note.startswith("//")]
                yield kind, name, "\n".join([*documents, text]), f"{path.relative_to(ROOT)}:{position + 1}"
            notes = []
            position = end + 1


def uses_in_samples(module):
    use = re.compile(rf"(?<![\w.$]){module}\.\w")
    for path in sorted((ROOT / "samples").glob("*/[!.]*.blood")):
        for number, line in enumerate(path.read_text().split("\n"), 1):
            if use.search(line):
                yield f"{path.relative_to(ROOT)}:{number}: {line.strip()[:150]}"


def page(module, rows):
    print(f"# {module}\n\n{rows.get(module, ('', ''))[0].strip()}\n")
    uses = rows[module][1].strip()
    if uses:
        print(f"Uses {uses}\n")
    found = list(entries(module))
    for kind, title in KINDS:
        own = [text for entry, _, text, _ in found if entry == kind or kind == "other" and entry not in dict(KINDS)]
        if own:
            print(f"## {title}\n\n```blood\n" + ("\n\n" if kind in ("struct", "enum", "trait") else "\n").join(own) + "\n```\n")
    examples = list(uses_in_samples(module))
    if examples:
        print("## In the samples\n")
        for line in examples[:SAMPLE_LINES]:
            print(f"- `{line.replace('`', '')}`")
        if len(examples) > SAMPLE_LINES:
            print(f"- {len(examples) - SAMPLE_LINES} more lines")
        print()


def main(arguments):
    rows = {name: (job, uses) for name, job, uses in ROW.findall((ROOT / "docs/modules.md").read_text())}
    if not arguments or arguments == ["--help"]:
        print(__doc__ + "\nModules: " + ", ".join(sorted(rows)))
        return
    if arguments[0] == "--find":
        if len(arguments) < 2:
            sys.exit("--find needs a name or part of a name")
        patterns = [word.casefold() for word in arguments[1:]]
        for module in sorted(rows):
            for kind, name, _, place in entries(module):
                qualified = f"{module}.{name}"
                if any(word in qualified.casefold() for word in patterns):
                    print(f"{qualified} ({kind}) {place}")
        return
    unknown = [name for name in arguments if name not in rows]
    if unknown:
        sys.exit(f"no module {', '.join(unknown)}. Try --find WORD")
    for module in arguments:
        page(module, rows)


main(sys.argv[1:])
