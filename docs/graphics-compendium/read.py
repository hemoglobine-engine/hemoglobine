"""Print the entry page and the core files and, optionally, rules, chapters and studies."""
import argparse
import csv
import os
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent
CORE = ("START-HERE.md", "core/direction.md", "core/review.md")
RULE = re.compile(r"(?m)^## (([A-Z]+)-\d+) ")


def page(name):
    """Return the text of a file, with its links as seen from this folder."""
    folder = Path(name).parent.as_posix()

    def from_root(link):
        target = link[1]
        if folder == "." or re.match(r"[a-z]+:|#", target):
            return link[0]
        return f"]({os.path.normpath(f'{folder}/{target}').replace(os.sep, '/')})"

    return re.sub(r"\]\(([^)\s]+)\)", from_root, (ROOT / name).read_text(encoding="utf-8"))


def rules():
    """Return each rule as ID: (file, text), in the order of the guide."""
    found = {}
    for path in [ROOT / "core/direction.md", *sorted((ROOT / "chapters").glob("*.md"))]:
        name = path.relative_to(ROOT).as_posix()
        for block in re.split(r"(?m)(?=^## )", page(name)):
            if match := RULE.match(block):
                if match[1] in found:
                    raise ValueError(f"{match[1]} stands in {found[match[1]][0]} and in {name}")
                found[match[1]] = name, block.strip()
    return found


def rows(name, study):
    with (ROOT / "data" / name).open(encoding="utf-8", newline="") as file:
        return [row for row in csv.DictReader(file) if int(row["id"]) == study]


def lookup(item, all_rules):
    """Return the file and the text of a rule, a chapter or a study."""
    key = item.upper()
    if key in all_rules:
        return all_rules[key]
    if match := re.fullmatch(r"STUDY-(\d{1,2})", key):
        number = int(match[1])
        name = f"reference/notes/{number:02d}.md"
        if (ROOT / name).is_file():
            tones, = rows("measurements.csv", number)
            lines = [f"{k}: {tones[k]}" for k in ("p10", "p50", "p90", "spread", "dark_pct", "bright_pct")]
            colours = [f"{row['label']} {row['rgb']}" for row in rows("swatches.csv", number)]
            return name, f"{page(name).strip()}\n\nTones: {', '.join(lines)}\nDisplay colours: {', '.join(colours)}"
    for name in dict.fromkeys(name for rule, (name, _) in all_rules.items() if rule.startswith(key + "-")):
        return name, page(name).strip()
    raise ValueError(f"Unknown rule {item!r}. --list prints all rules, and STUDY-01 to STUDY-23 are the studies.")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--lookup", action="store_true", help="Only the requested texts, when the core is already loaded")
    cli.add_argument("--list", action="store_true", help="Only the IDs and titles of all rules")
    cli.add_argument("ids", nargs="*", help="Rule, chapter or study, e.g. SURF-2 LIGHT STUDY-08")
    args = cli.parse_args()
    if args.lookup and not args.ids:
        cli.error("--lookup needs a rule, a chapter or a study")
    all_rules = rules()
    if args.list:
        print("\n".join(text.splitlines()[0][3:] for _, text in all_rules.values()))
        return
    try:
        selected = [(item.upper(), *lookup(item, all_rules)) for item in dict.fromkeys(args.ids)]
    except ValueError as error:
        cli.error(str(error))
    if not args.lookup:
        for name in CORE:
            print(page(name))
    for item, name, text in selected:
        print(f"[{item}]({name})\n\n{text}\n")


if __name__ == "__main__":
    main()
