#!/usr/bin/env python3
"""Trim the local Slang developer cache while the compiler and games are closed.

    python3 tools/shader_cache.py
    python3 tools/shader_cache.py --keep out/shaders/compiled_shaders
    python3 tools/shader_cache.py --keep out/shaders/compiled_shaders --apply

Use a current successful tools/pack_shaders.sh output. Repeat --keep for other
projects. Only the keys in those packs are known to be current. Without a pack
the preview gives an upper bound. The tool never writes to the packs.

Keep at least 30 days of output even over the 256 MiB target. Trim older files
least recently used first. Access times alone can be unreliable on some disks.
"""

import argparse
from contextlib import contextmanager
import os
from pathlib import Path
import re
import stat
import sys
import time


MIB = 1024 * 1024
DAY_NS = 86400 * 10**9
DIGEST = r"[0-9a-f]{64}"
OUTPUT = re.compile(rf"({DIGEST})-[0-9]{{4}}\.[0-9]+\.[0-9]+-{DIGEST}\.(metal|spv)")
PACKED = re.compile(rf"({DIGEST})-{DIGEST}\.(metal|spv)")


def cache_folder():
    # Same locations as SlangCompiler.open_cache. Never accept a cleanup path.
    if sys.platform == "darwin":
        root = Path(os.environ.get("HOME", "")) / "Library/Caches"
    elif sys.platform == "win32":
        root = Path(os.environ.get("LOCALAPPDATA", ""))
    else:
        raise ValueError("Only macOS and Windows have a developer cache")
    folder = root / "hemoglobine/shaders"
    parts = [part.casefold() for part in folder.parts]
    if not folder.is_absolute() or ".." in parts or "compiled_shaders" in parts or any(p.endswith(".app") for p in parts):
        raise ValueError(f"Unsafe developer cache location {folder}")
    return folder


def linked(info):
    attributes = getattr(info, "st_file_attributes", 0)
    return stat.S_ISLNK(info.st_mode) or bool(attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT)


def check_folder(folder):
    for part in (*reversed(folder.parents), folder):
        info = part.lstat()
        if linked(info) or not stat.S_ISDIR(info.st_mode):
            raise ValueError(f"Expected a directory without links at {part}")
    return info


def current_keys(pack):
    if pack.name != "compiled_shaders":
        raise ValueError(f"Expected a compiled_shaders directory at {pack}")
    check_folder(pack.absolute())
    keys = {"metal": set(), "spv": set()}
    for path in pack.iterdir():
        if path.suffix not in (".metal", ".spv"):
            continue
        match = PACKED.fullmatch(path.name)
        info = path.lstat()
        if not match or linked(info) or not stat.S_ISREG(info.st_mode) or not info.st_size:
            raise ValueError(f"Invalid packed shader {path}")
        keys[match[2]].add(match[1])
    if not keys["metal"] or len(keys["metal"]) != len(keys["spv"]):
        raise ValueError(f"Missing or mismatched Metal and SPIR-V entries in {pack}")
    return keys["metal"] | keys["spv"]


def last_use(info):
    return max(info.st_mtime_ns, info.st_ctime_ns, info.st_atime_ns)


@contextmanager
def checked_path(path, root):
    # Pin the cache directory across the metadata check and removal on macOS.
    if sys.platform == "darwin":
        fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            if not os.path.samestat(os.fstat(fd), root):
                raise ValueError("Developer cache changed during cleanup")
            yield path.name, fd
        finally:
            os.close(fd)
    else:
        # Windows lacks dir_fd. Check every path component again before removal.
        if not os.path.samestat(check_folder(path.parent), root):
            raise ValueError("Developer cache changed during cleanup")
        yield path, None


def trim(folder, root, keep, limit, days, apply):
    cutoff = time.time_ns() - days * DAY_NS
    files = size = other = current = 0
    old = []
    for path in folder.iterdir():
        match = OUTPUT.fullmatch(path.name)
        info = path.lstat()
        if not match or linked(info) or not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            other += 1
            continue
        files += 1
        size += info.st_size
        if match[1] in keep:
            current += 1
        elif last_use(info) < cutoff:
            old.append((last_use(info), path, info))

    print(f"{folder}\n{files} generated files, {size / MIB:.2f} MiB, {current} protected by pack, {other} ignored")
    print(f"Keep {days} days or more, target {limit // MIB} MiB")
    count = freed = 0
    for _, path, info in sorted(old):
        if size - freed <= limit:
            break
        if apply:
            with checked_path(path, root) as (name, fd):
                now = os.lstat(name, dir_fd=fd)
                if linked(now) or info != now or last_use(now) >= cutoff:
                    print(f"Skipped changed file {path.name}")
                    continue
                os.unlink(name, dir_fd=fd)
            print(f"Removed {path.name}")
        else:
            print(f"Would remove {path.name}")
        count += 1
        freed += info.st_size
    action = "Removed" if apply else "Would remove"
    print(f"{action} {count} files, {freed / MIB:.2f} MiB. Remaining {(size - freed) / MIB:.2f} MiB.")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
                                     allow_abbrev=False)
    parser.add_argument("--keep", type=Path, action="append", default=[], help="protect keys in a current compiled_shaders pack")
    parser.add_argument("--max-mib", type=int, default=256, help="soft size target in MiB (default 256)")
    parser.add_argument("--keep-days", type=int, default=30, help="minimum age in days (default and minimum 30)")
    parser.add_argument("--apply", action="store_true", help="remove the listed files, requires --keep")
    args = parser.parse_args()
    if args.keep_days < 30 or args.max_mib < 1:
        parser.error("Keep at least 30 days and 1 MiB")
    if args.apply and not args.keep:
        parser.error("--apply requires --keep with a current shader pack")
    if not args.keep:
        print("Preview upper bound. Use --keep with a current shader pack for an exact preview.")
    try:
        folder = cache_folder()
        keep = set().union(*(current_keys(pack) for pack in args.keep))
        try:
            root = check_folder(folder)
        except FileNotFoundError:
            print(f"No developer cache at {folder}")
            return
        trim(folder, root, keep, args.max_mib * MIB, args.keep_days, args.apply)
    except (OSError, ValueError) as problem:
        parser.error(str(problem))


if __name__ == "__main__":
    main()
