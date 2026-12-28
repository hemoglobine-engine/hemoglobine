#!/usr/bin/env python3
"""Compare Mac exports, check standalone apps and verify delivery archives. No launches."""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import plistlib
import re
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
INFO = "Contents/Info.plist"
RESOURCES = "Contents/Resources/"
SHADERS = "Contents/Resources/compiled_shaders/"
MANIFEST = "Contents/Resources/resource_manifest.json"
SEAL = "Contents/_CodeSignature/CodeResources"
# Mach-O and universal binary headers from workbench/mac_deployment.blood.
MAGIC = (bytes.fromhex("cffaedfe"), bytes.fromhex("cafebabe"), bytes.fromhex("cafebabf"))


def open_app(path):
    try:
        if path.suffix == ".app" and path.is_dir() and not path.is_symlink():
            with (path / INFO).open("rb") as source:
                info = plistlib.load(source)
            name = info["CFBundleExecutable"]
            if name and Path(name).name == name:
                program = Path("Contents/MacOS") / name
                if (path / program).is_file():
                    return info, program.as_posix()
    except (OSError, ValueError, TypeError, KeyError, plistlib.InvalidFileException):
        pass
    print(f"FAIL app: {path} is no app")
    raise SystemExit(2)  # Plan 22, S2: invalid app input.


def walk(app):
    files, folders, other = [], [], []
    pending = [app]
    while pending:
        folder = pending.pop()
        with os.scandir(folder) as entries:
            for entry in entries:
                item = Path(entry.path)
                name = item.relative_to(app).as_posix()
                if entry.is_dir(follow_symlinks=False):
                    folders.append(name)
                    pending.append(item)
                elif entry.is_file(follow_symlinks=False):
                    files.append(name)
                else:
                    other.append(name)
    return sorted(files), sorted(folders), sorted(other)


def digest(file):
    with file.open("rb") as source:
        sha = hashlib.sha256()
        for block in iter(lambda: source.read(shutil.COPY_BUFSIZE), b""):
            sha.update(block)
        return sha.hexdigest()


def key_name(name):
    # compiled_folder.blood appends a SHA-256 content hash (64 hex digits).
    return re.sub(r"^(.*)-[0-9a-f]{64}(\.[A-Za-z0-9]+)$", r"\1\2", name)


def run(words):
    return subprocess.run(words, capture_output=True, text=True)


class Checks:
    def __init__(self):
        self.failed = False

    def check(self, rule, reason, paths):
        errors = sorted(set(map(str, paths)))
        if errors:
            self.failed = True
            print(f"FAIL {rule}: {reason}")
            for path in errors:
                print(f"  {path}")
        else:
            print(f"PASS {rule}")

    def finish(self, title):
        print("FAIL" if self.failed else "PASS", title)
        return int(self.failed)


def signature(checks, *apps):
    checks.check("signature", "strict verification failed",
                 [app for app in apps if run(["codesign", "--verify", "--deep", "--strict", app]).returncode])


def linkage(program):
    archs = run(["lipo", "-archs", program])
    commands = run(["otool", "-arch", "arm64", "-l", program])
    libraries = run(["otool", "-arch", "arm64", "-L", program])
    match = re.search(r"^\s*minos\s+([0-9.]+)$", commands.stdout, re.MULTILINE)
    # otool -L prints the file name on the first line (tools/inspect_bundles.py for minos).
    lines = [line.strip() for line in libraries.stdout.splitlines()[1:]]
    return (archs.stdout.strip() if not archs.returncode else "",
            match[1] if match and not commands.returncode else "",
            lines if not libraries.returncode and not commands.returncode and libraries.stdout else None,
            "LC_RPATH" in commands.stdout)


def executable_errors(a, b, mode):
    if mode == "linkage":
        left, right = linkage(a)[:3], linkage(b)[:3]  # S2 compares archs, minos and dependencies.
        if left != right or not left[0] or not left[1] or left[2] is None:
            return [a, b]
    else:
        with tempfile.TemporaryDirectory() as folder:
            copies = []
            for name, source in (("a", a), ("b", b)):
                copy = Path(folder) / name
                shutil.copyfile(source, copy)
                if run(["codesign", "--remove-signature", copy]).returncode:
                    return [source]
                copies.append(digest(copy))
            if len(set(copies)) != 1:
                return [a, b]
    return []


def manifest(app):
    try:
        rows = json.loads((app / MANIFEST).read_text())
        if isinstance(rows, list) and all(
            isinstance(row, dict) and isinstance(row.get("path"), str)
            and type(row.get("size")) is int and isinstance(row.get("sha256"), str)
            for row in rows
        ):
            return [(row["path"], row["size"], row["sha256"]) for row in rows]
    except (OSError, ValueError):
        pass
    return None


def changed(a, b, paths):
    return [name for name in paths if digest(a / name) != digest(b / name)]


def difference(left, right):
    return (left - right) | (right - left)


def compare(args):
    a, b = args.a, args.b
    _, exe_a = open_app(a)
    _, exe_b = open_app(b)
    fa, da, oa = walk(a)
    fb, db, ob = walk(b)
    checks = Checks()
    checks.check("structure", "unexpected entries", [a / p for p in oa] + [b / p for p in ob])
    checks.check("directories", "folder lists differ", set(da) ^ set(db))
    keys = args.shaders == "keys"

    def filenames(files):
        return Counter(str(Path(p).with_name(key_name(Path(p).name)))
                       if keys and p.startswith(SHADERS) else p for p in files)

    checks.check("files", "file lists differ", difference(filenames(fa), filenames(fb)))
    common = set(fa) & set(fb)
    checks.check("info", "property lists differ", changed(a, b, [INFO]))
    resources = {p for p in common if p.startswith(RESOURCES)}
    if keys:
        resources = {p for p in resources if not p.startswith(SHADERS) and p != MANIFEST}
    errors = changed(a, b, resources)
    if keys:
        rows_a, rows_b = manifest(a), manifest(b)
        if rows_a is None or rows_b is None:
            errors.append(MANIFEST)
        else:
            def inventory(rows):
                return Counter(row for row in rows if not row[0].startswith("compiled_shaders/"))

            errors.extend(RESOURCES + name for name, _, _ in difference(inventory(rows_a), inventory(rows_b)))
    checks.check("resources", "contents or inventory differ", errors)
    checks.check("executable", f"{args.executable} comparison failed",
                 executable_errors(a / exe_a, b / exe_b, args.executable))
    other = {p for p in common if not p.startswith(RESOURCES)} - {INFO, exe_a, exe_b, SEAL}
    checks.check("other", "contents differ", changed(a, b, other))
    signature(checks, a, b)
    print("NOTE CodeResources", "identical" if SEAL in common and not changed(a, b, [SEAL]) else "differ")
    print("NOTE signed executables", "identical" if digest(a / exe_a) == digest(b / exe_b) else "differ")
    return checks.finish(f"compare (executable={args.executable}, shaders={args.shaders})")


def version(value):
    # Same three-component comparison as tools/inspect_bundles.py.
    return (tuple(map(int, value.split("."))) + (0, 0))[:3]


def is_code(path):
    with path.open("rb") as source:
        return source.read(len(MAGIC[0])) in MAGIC


def manifest_errors(app, files):
    rows = manifest(app) if MANIFEST in files else None
    if rows is None:
        return [MANIFEST]
    expected = [p[len(RESOURCES):] for p in files if p.startswith(RESOURCES) and p != MANIFEST]
    actual = [name for name, _, _ in rows]
    errors = [RESOURCES + p for p in difference(Counter(expected), Counter(actual))]
    if actual != sorted(actual):
        errors.append(MANIFEST)
    known = set(expected)
    for name, size, sha in rows:
        if name in known:
            file = app / RESOURCES / name
            if file.stat().st_size != size or digest(file) != sha.lower():
                errors.append(RESOURCES + name)
    return errors


def standalone(args):
    app = args.app
    info, exe = open_app(app)
    files, folders, other = walk(app)
    checks = Checks()
    checks.check("structure", "unexpected entries", other)
    signature(checks, app)
    details = run(["codesign", "-dv", app])
    for line in (details.stdout + details.stderr).splitlines():
        if line.startswith(("Identifier=", "Signature=", "TeamIdentifier=")):
            print("NOTE", line)
    archs, minimum, libraries, rpath = linkage(app / exe)
    checks.check("architecture", "no arm64 slice", [] if "arm64" in archs.split() else [exe])
    bad = [exe] if rpath or libraries is None else []
    for line in libraries or []:
        path = line.split(" (compatibility version")[0]
        if not path.startswith(("/System/Library/", "/usr/lib/")) or ".." in Path(path).parts:
            bad.append(path)
    checks.check("libraries", "non-system library, LC_RPATH or unreadable load commands", bad)
    declared = info.get("LSMinimumSystemVersion", "")
    try:
        enough = version(declared) >= version(minimum)
    except (ValueError, AttributeError):
        enough = False
    checks.check("minimum", "missing or insufficient deployment target", [] if enough else [INFO, exe])
    print(f"NOTE LSMinimumSystemVersion={declared} minos={minimum}")
    code = {p for p in files if is_code(app / p)}
    checks.check("code", "expected only the main Mach-O executable", code ^ {exe})
    checks.check("manifest", "resource inventory, size or digest mismatch", manifest_errors(app, files))
    quality = RESOURCES + "quality.txt"
    errors = []
    # BuildProfile.problem and tools/inspect_bundles.py define the profile layout.
    if quality not in files or (app / quality).read_bytes().strip() not in (b"low", b"medium", b"high", b"highest"):
        errors.append(quality)
    if RESOURCES + "shaders" not in folders:
        errors.append(RESOURCES + "shaders")
    for suffix in (".metallib", ".metal", ".spv"):
        if not any(p.startswith(SHADERS) and p.endswith(suffix) for p in files):
            errors.append(SHADERS + "*" + suffix)
    checks.check("profile", "invalid quality or missing shaders", errors)
    return checks.finish(f"standalone {app}")


def archive(args):
    expected = args.expect
    open_app(expected)
    checks = Checks()
    with tempfile.TemporaryDirectory(prefix="hemoglobine-delivery.") as folder:
        result = run(["ditto", "-x", "-k", args.archive, folder])
        apps = sorted(Path(folder).glob("*.app"))
        ok = not result.returncode and len(apps) == 1 and apps[0].is_dir() and not apps[0].is_symlink()
        checks.check("extract", "expected one extracted app", [] if ok else [args.archive, *apps])
        if ok:
            app = apps[0]
            fa, da, oa = walk(app)
            fb, db, ob = walk(expected)
            errors = (set(da) ^ set(db)) | (set(fa) ^ set(fb)) | set(oa) | set(ob)
            errors.update(changed(app, expected, set(fa) & set(fb)))
            checks.check("identical", "archive differs from expected app", errors)
            signature(checks, app)
    return checks.finish(f"archive {args.archive}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(required=True)
    pair = commands.add_parser("compare", help="compare two signed exports")
    pair.add_argument("a", type=Path, metavar="A")
    pair.add_argument("b", type=Path, metavar="B")
    pair.add_argument("--executable", choices=("exact", "linkage"), default="exact")
    pair.add_argument("--shaders", choices=("exact", "keys"), default="exact")
    pair.set_defaults(action=compare)
    single = commands.add_parser("standalone", help="check dependencies and profile contents")
    single.add_argument("app", type=Path, metavar="APP")
    single.set_defaults(action=standalone)
    zipped = commands.add_parser("archive", help="check an extracted ZIP against the original app")
    zipped.add_argument("archive", type=Path, metavar="ARCHIVE")
    zipped.add_argument("--expect", type=Path, required=True, metavar="APP")
    zipped.set_defaults(action=archive)
    args = parser.parse_args()
    return args.action(args)


if __name__ == "__main__":
    raise SystemExit(main())
