#!/usr/bin/env python3
"""Report the Slang cache and preview legacy cleanup while the compiler and games are closed.

    python3 tools/shader_cache.py
    python3 tools/shader_cache.py --keep out/shaders/compiled_shaders
    python3 tools/shader_cache.py --keep out/shaders/compiled_shaders --apply

Use a current successful tools/pack_shaders.sh output. Repeat --keep for other
projects. Only the keys in those packs are known to be current. Without a pack
the preview gives an upper bound. The packs and the automatic managed-v1 cache
are always read-only here. Only --apply removes legacy shader outputs.

Keep at least 30 days of output even over the 256 MiB target. Trim older files
least recently used first. Access times alone can be unreliable on some disks.
"""

import argparse
from contextlib import contextmanager
import json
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
VERSION = re.compile(rf"version-[0-9]+--?[0-9]+-{DIGEST}")
MANAGED = re.compile(rf"hg1-{DIGEST}-{DIGEST}-{DIGEST}-[0-9a-f]{{32}}\.(metal|spv|version)(\.part)?")
MANAGED_FOLDER = "managed-v1"


def cache_folder():
    # Same locations as DeveloperCache.open. Never accept a cleanup path.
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


def metal_only_count(pack, metal_count):
    # Older packs have one Metal job per SPIR-V job and no inventory.
    inventory = pack.parent / "inventory.json"
    try:
        info = inventory.lstat()
    except FileNotFoundError:
        return 0
    if linked(info) or not stat.S_ISREG(info.st_mode):
        raise ValueError(f"Invalid inventory {inventory}")
    records = json.loads(inventory.read_text(encoding="utf-8"))
    if not isinstance(records, list):
        raise ValueError(f"Expected a list of libraries in {inventory}")
    total = metal_only = 0
    for record in records:
        if not isinstance(record, dict) or not isinstance(record.get("library"), str):
            raise ValueError(f"Invalid library in {inventory}")
        if not record["library"].endswith(".slang"):
            continue
        entries = record.get("entries")
        if not isinstance(entries, list) or not all(isinstance(entry, str) and entry for entry in entries):
            raise ValueError(f"Invalid Slang entries in {inventory}")
        total += len(entries)
        if record["library"] == "probe_grid_metal.slang":
            if metal_only or entries != ["trace_probes"]:
                raise ValueError(f"Invalid Metal probe kernel in {inventory}")
            metal_only = 1
    if total != metal_count:
        raise ValueError(f"Metal entries in {pack} do not match {inventory}")
    return metal_only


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
        if match[1] in keys[match[2]]:
            raise ValueError(f"Duplicate packed shader key at {path}")
        keys[match[2]].add(match[1])
    metal_only = metal_only_count(pack, len(keys["metal"]))
    if not keys["spv"] or len(keys["metal"]) != len(keys["spv"]) + metal_only:
        raise ValueError(f"Missing or mismatched Metal and SPIR-V entries in {pack}")
    return keys["metal"] | keys["spv"]


def last_use(info):
    return max(info.st_mtime_ns, info.st_ctime_ns, info.st_atime_ns)


def footprint(count, size):
    return f"{count:,} files, {size:,} bytes ({size / MIB:.2f} MiB)"


def report_managed(folder):
    """Report logical bytes by filename. Ownership and payload checks belong to the engine."""
    path = folder / MANAGED_FOLDER
    try:
        root = path.lstat()
    except FileNotFoundError:
        print(f"No {MANAGED_FOLDER} cache")
        return
    if linked(root) or not stat.S_ISDIR(root.st_mode):
        print(f"Skipped {path} because it is a link or not a directory")
        return
    files = size = pending = pending_size = other = other_size = skipped = 0
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        if not os.path.samestat(root, os.fstat(fd)):
            raise ValueError("Managed cache changed during inspection")
        for name in os.listdir(fd):
            info = os.lstat(name, dir_fd=fd)
            if linked(info) or not stat.S_ISREG(info.st_mode):
                skipped += 1
                continue
            match = MANAGED.fullmatch(name)
            guard = name == ".budget.lock" and info.st_size == 0
            if info.st_nlink != 1 or not (match or guard):
                other += 1
                other_size += info.st_size
                continue
            files += 1
            size += info.st_size
            if match and match[2]:
                pending += 1
                pending_size += info.st_size
    finally:
        os.close(fd)
    print(f"{MANAGED_FOLDER} inventory by name (read-only, includes lock and pending files)")
    print(f"  {footprint(files, size)} of 4,096 files and 256 MiB")
    print(f"  Pending writes included above, {footprint(pending, pending_size)}")
    print(f"  Other regular files, {footprint(other, other_size)}. Skipped {skipped} links or non-files.")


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
    files = size = current = versions = version_size = other = other_size = skipped = 0
    old = []
    for path in folder.iterdir():
        match = OUTPUT.fullmatch(path.name)
        info = path.lstat()
        if linked(info) or not stat.S_ISREG(info.st_mode):
            if not (sys.platform == "darwin" and path.name == MANAGED_FOLDER):
                skipped += 1
            continue
        if info.st_nlink == 1 and VERSION.fullmatch(path.name):
            versions += 1
            version_size += info.st_size
            continue
        if not match or info.st_nlink != 1:
            other += 1
            other_size += info.st_size
            continue
        files += 1
        size += info.st_size
        if match[1] in keep:
            current += 1
        elif last_use(info) < cutoff:
            old.append((last_use(info), path, info))

    print(f"Legacy flat shader outputs, {footprint(files, size)}, {current} protected by pack")
    print(f"  Compiler version records retained, {footprint(versions, version_size)}")
    print(f"  Other regular files retained, {footprint(other, other_size)}. Skipped {skipped} links or non-files.")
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
    parser.add_argument("--apply", action="store_true", help="remove the listed legacy shader outputs, requires --keep")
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
        print(folder)
        if sys.platform == "darwin":
            report_managed(folder)
        trim(folder, root, keep, args.max_mib * MIB, args.keep_days, args.apply)
    except (OSError, ValueError) as problem:
        parser.error(str(problem))


if __name__ == "__main__":
    main()
