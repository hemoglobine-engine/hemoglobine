#!/usr/bin/env python3
"""slangc for an editor on a busy machine. The editor stops a shader compiler after ten seconds and does not ask again.
This one goes on without the editor and keeps what it wrote, so the next editor gets it at once. The editor finds it through SLANGC."""
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import time

HOME = Path.home()
REAL = os.environ.get("PLAN28_SLANGC") or str(HOME / ".local/slang/bin/slangc")
KEPT = Path(__file__).resolve().parents[2] / "out/plan-28/slangc"


def main():
    arguments = sys.argv[1:]
    if arguments == ["-v"]:
        os.execv(REAL, [REAL, *arguments])
    source = sys.stdin.buffer.read()
    key = hashlib.sha256("\0".join([REAL, *arguments]).encode() + b"\0" + source).hexdigest()
    KEPT.mkdir(parents=True, exist_ok=True)
    files = {name: KEPT / f"{key}.{name}" for name in ("in", "out", "err", "code", "pid")}
    if not files["code"].exists():
        try:
            running = files["pid"].exists() and os.kill(int(files["pid"].read_text() or 0), 0) is None
        except (OSError, ValueError):
            running = False
        if not running:
            files["in"].write_bytes(source)
            script = '"$0" "$@" < "$IN" > "$OUT.part" 2> "$ERR"; code=$?; mv "$OUT.part" "$OUT"; echo $code > "$CODE.part"; mv "$CODE.part" "$CODE"; rm -f "$IN" "$PID"'
            names = {name.upper(): str(path) for name, path in files.items()}
            child = subprocess.Popen(["/bin/sh", "-c", script, REAL, *arguments], env=dict(os.environ, **names), start_new_session=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            files["pid"].write_text(str(child.pid))
        while not files["code"].exists():
            time.sleep(0.05)
    sys.stdout.buffer.write(files["out"].read_bytes())
    sys.stderr.buffer.write(files["err"].read_bytes())
    sys.exit(int(files["code"].read_text()))


if __name__ == "__main__":
    main()
