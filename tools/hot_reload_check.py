#!/usr/bin/env python3
"""Apply planted faults to a Starter game a person started, write results
into a folder and restore every file. The only program started here is git.

Since 7144ee93 the editor uses templates/new_game. Keep the generated Blood
workspace outside out/ (Blood scans the whole checkout). The editor opens
.blood/plan-21/starter, whose tables, assets and program point into the
runtime project below out/hot-reload-21. Its shaders point to this checkout.
"""
import argparse
import itertools
import json
import os
from pathlib import Path
import shutil
import signal
import socket
import subprocess
import sys
import time
import traceback
from contextlib import contextmanager

POLL_SECONDS = 0.5  # file_watch/file_watcher.blood CHECK_INTERVAL
RAPID_GAP_SECONDS = 0.1  # no source
SETTLE_SECONDS = 3.0  # no source
WAIT_SECONDS = 120.0  # no source
STOP_WAIT_SECONDS = 120.0  # no source
STOP_PERIOD_SECONDS = 2.0  # no source
COMMAND_TIMEOUT_SECONDS = 30.0  # no source
BODY_HEADER_BYTES = 72  # docs/model_format.md, 4 + 64 + 4
DDS_HEADER_BYTES = 148  # model_renderer/dds.blood DDS_HEADER_BYTES
COORDINATE_TOLERANCE = 0.001  # Plan 21 S4, former Starter level positions
END_LINE = "The program ended normally"  # game_log/log.blood END_LINE

# Plan 21 S4 staging and capture paths, adapted to workbench/new_game.blood.
ROOT = Path(os.path.realpath(__file__)).parent.parent
BASE = ROOT / "out/hot-reload-21"
ORIGINALS = BASE / "originals"
CREATED = BASE / "created.txt"
PROJECT = BASE / "starter"
WORKSPACE = ROOT / ".blood/plan-21/starter"
TEMPLATE = ROOT / "templates/new_game"
CACHE = Path.home() / "Library/Caches/hemoglobine"  # harness/session.blood
KINDS, NUMBERS, LEVEL = (PROJECT / name for name in ("kinds.json", "numbers.json", "level.json"))
MATERIAL = WORKSPACE / "materials/hot_reload.material"
MODEL = PROJECT / "assets/hot_reload/barrel_03_2k.body"
TEXTURES = [MODEL.parent / "textures" / name for name in (
    "barrel_03_diff_2k_e6cd11f1.dds", "barrel_03_arm_2k_4ef47b21.dds", "barrel_03_nor_gl_2k_49665414.dds")]
SKY, METAL, AIR, INCLUDE = (ROOT / "shaders" / name for name in (
    "skylight.slang", "camera.metal", "atmosphere.slang", "hot_reload_probe.slang"))
CLIP = ROOT / "assets/animation/clips/hot_reload_probe.json"  # R27–29, explicit opt-in only
NOTICE = "This file changed on disk. Save your draft as a copy or choose Reset to read the new version."  # MaterialPanel.refresh_source
NEW = (MODEL, *TEXTURES, MATERIAL, INCLUDE, CLIP)  # S4, never overwrite an existing probe
EXISTING = (KINDS, NUMBERS, LEVEL, SKY, METAL, AIR)  # S4, only these can have backups
REQUESTS = itertools.count(1)  # docs/harness.md, a distinct id per command


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True)


def status():
    return git("status", "--porcelain", "--", "shaders", "samples/starter",
               "assets/animation", PROJECT.relative_to(ROOT), WORKSPACE.relative_to(ROOT))


def atomic(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + ".hr21tmp")
    stream = temp.open("xb")
    try:
        with stream:
            stream.write(data)
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def created():
    entries = [ROOT / name for name in CREATED.read_text().splitlines()] if CREATED.exists() else []
    if any(path not in NEW for path in entries):
        raise ValueError("Unexpected path in created.txt")
    return entries


def write(path, data):
    if path in NEW:
        if path not in created():
            if path.exists() or path.is_symlink():
                raise FileExistsError(path)
            BASE.mkdir(parents=True, exist_ok=True)
            with CREATED.open("a") as stream:
                print(path.relative_to(ROOT), file=stream)
    elif path in EXISTING:
        backup = ORIGINALS / path.relative_to(ROOT)
        if not backup.exists():
            atomic(backup, path.read_bytes())
    else:
        raise ValueError(path)
    atomic(path, data)


def replace(path, data, old, new):
    n = data.count(old)
    if n != 1:
        raise ValueError(f"{path}: {old!r} occurs {n} times")
    return data.replace(old, new)


def stage():
    if CREATED.exists():
        if not all(p.is_file() and p in created() for p in (MODEL, *TEXTURES, MATERIAL)):
            raise ValueError("Incomplete stage. Run restore first.")
        return
    dirty = status()
    if dirty or ORIGINALS.exists():
        raise ValueError(dirty or "An earlier capture still needs restore")
    # The template has no coins. Stage just the old Coin kind and layout
    # for object 8, leaving the new game's code, numbers and rules intact.
    kinds = KINDS.read_bytes()
    if LEVEL.read_bytes() != (TEMPLATE / LEVEL.name).read_bytes():
        raise ValueError("Expected the unmodified template level")
    old = '7144ee93^:samples/starter/'
    coin, = [line for line in git("show", old + KINDS.name).splitlines() if '"Coin":' in line]
    crate = b'"Crate": {"shape": "Box", "size": [1, 1, 1], "color": "#9a7348"}'
    staged = replace(KINDS, kinds, crate, coin.strip().encode() + b'\n    ' + crate +
                     b',\n    "HotReloadBarrel": {"model": "assets/hot_reload/barrel_03_2k.body"}')
    for path in (MODEL, *TEXTURES):
        source = ROOT / "samples/outpost/assets/models" / path.relative_to(MODEL.parent)
        write(path, source.read_bytes())
    write(MATERIAL, b"{}\n")
    write(KINDS, staged)
    write(LEVEL, git("show", old + LEVEL.name).encode())


def restore():
    # Validate the journal before using it, retain it on a failed restore.
    paths = created()
    for backup in ORIGINALS.rglob("*"):
        if not backup.is_file():
            continue
        path = ROOT / backup.relative_to(ORIGINALS)
        if path not in EXISTING:
            raise ValueError(f"Unexpected backup {path}")
        data = backup.read_bytes()
        atomic(path, data)
        if path.read_bytes() != data:
            raise OSError(f"Restore mismatch at {path}")
    for path in paths:
        path.unlink(missing_ok=True)
    for folder in (TEXTURES[0].parent, MODEL.parent, PROJECT / "assets", MATERIAL.parent):
        if folder.is_dir() and not any(folder.iterdir()):
            folder.rmdir()
    if ORIGINALS.exists():
        shutil.rmtree(ORIGINALS)
    CREATED.unlink(missing_ok=True)
    return status()


def alive(pid):
    try:
        os.kill(pid, 0)  # macOS kill(2), existence only
        return True
    except OSError:
        return False


def sessions(folder):
    for path in (CACHE / folder).glob("*.json"):
        try:
            session = json.loads(path.read_text())
        except FileNotFoundError:
            continue
        if alive(session["process"]):
            yield session


def locate():
    games = list(sessions("sessions"))
    if len(games) != 1 or Path(games[0]["working_folder"]).resolve() != WORKSPACE:
        found = [f"{g['process']} {g['working_folder']}" for g in games]
        raise ValueError("Expected only the staged Starter game, found\n" + "\n".join(found))
    editors = [s for s in sessions("editors") if not s["is_offscreen"] and Path(s["title"]).resolve() == WORKSPACE]
    if len(editors) != 1:
        raise ValueError(f"Expected one windowed editor for {WORKSPACE}, found {len(editors)}")
    for path in (LEVEL, KINDS, NUMBERS, PROJECT / "assets"):
        if not (WORKSPACE / path.name).samefile(path):
            raise ValueError(f"The editor must use {path}")
    if not (WORKSPACE / "engine/shaders").samefile(ROOT / "shaders"):
        raise ValueError("Game does not watch this checkout")
    return games[0], editors[0]


class Refused(Exception):
    pass


def request(session, command, **arguments):
    ticket = next(REQUESTS)
    message = dict(id=ticket, command=command, arguments=arguments)
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
        client.settimeout(COMMAND_TIMEOUT_SECONDS)
        client.connect(session["socket"])
        client.sendall((json.dumps(message) + "\n").encode())
        with client.makefile("rb") as stream:
            for line in stream:
                reply = json.loads(line)
                if "event" in reply or reply.get("id") != ticket:
                    continue
                if "error" in reply:
                    raise Refused(reply["error"])
                return reply["result"]
    raise ConnectionError(f"{session['process']} closed the socket during {command}")


class Mismatch(Exception):
    pass


class Skip(Exception):
    pass


def expect(wanted, got):
    if wanted != got:
        raise Mismatch(f"expected={wanted!r} got={got!r}")


def wait(read, accepts, wanted):
    end = time.monotonic() + WAIT_SECONDS
    while True:
        value = read()
        if accepts(value):
            return value
        if time.monotonic() >= end:
            raise Mismatch(f"expected={wanted} got={value!r}")
        time.sleep(POLL_SECONDS)


def scene(description):
    return description["objects"], sorted(description["models"])


def revision(description):
    return description["shaders"]["revision"]


def panels(state):
    return [r for r in state["drafts"] if r["panel"] != "level"]


def material(state):
    return next((r for r in panels(state) if r["panel"] == "material"), None)


class Capture:
    def __init__(self, out):
        self.out = out
        self.counts = dict(PASS=0, FAIL=0, SKIP=0)
        self.results = {}
        self.log = []
        self.undo = False
        self.number = 0
        self.game = None

    def save(self, name, data):
        atomic(self.out / (name + ".json"), (json.dumps(data, indent=2) + "\n").encode())

    def line(self, text):
        print(text, flush=True)
        with (self.out / "report.txt").open("a") as stream:
            print(text, file=stream)

    @contextmanager
    def row(self, number, label):
        if number != 31:
            self.number = number
        start = time.monotonic()
        result = "PASS"
        self.detail = ""
        try:
            yield
        except Skip as exc:
            result, label = "SKIP", str(exc)
        except Mismatch as exc:
            result = "FAIL"
            label += " " + str(exc)
        if result != "SKIP":
            label += f"{self.detail} wait={time.monotonic()-start:.3f}"
        self.results[number] = result
        self.counts[result] += 1
        self.line(f"{result} R{number:02d} {' '.join(label.splitlines())}")

    def needs(self, *rows):
        for number in rows:
            if self.results[number] != "PASS":
                raise Skip(f"requires R{number:02d}")

    def call(self, command, **args):
        return request(self.game, command, **args)

    def state(self):
        return request(self.editor, "state")

    def describe(self):
        d = self.call("describe")
        expect(self.pid, d["process"])
        expect(True, alive(self.pid))
        return d

    def values(self):
        values = self.call("values", names=["files_reloaded", "file_notice", "round_seconds"])
        return values["files_reloaded"], values["file_notice"]

    def level(self):
        row = self.call("level", limit=1)
        return row["total"], row["has_unsaved_changes"], row["can_undo"]

    def lines(self):
        lines = self.call("log", after=self.log[-1]["number"] if self.log else 0)
        self.log.extend(lines)
        self.save("log", self.log)
        return lines

    def start(self):
        self.game, self.editor = locate()
        self.pid = self.game["process"]
        if not (Path.home() / ".local/slang/bin/slangc").is_file() and not shutil.which("slangc"):
            raise ValueError("slangc is missing")
        if not self.describe()["shaders"]["is_watching"]:
            raise ValueError("Shaders are not watched")
        self.files, _ = self.values()
        self.first = wait(self.describe, lambda d: MODEL.stem in d["models"], MODEL.stem)
        self.save("describe-start", self.first)
        self.initial = self.level()
        if self.initial[1]:
            raise ValueError("Expected no prior level draft")
        self.lines()
        self.d0 = self.state()
        self.save("state-start", self.d0)
        if not self.d0["game"]["is_own"] or self.d0["game"]["process"] != self.pid:
            raise ValueError("Starter must be the editor's own game")
        self.tabs = [self.d0[key] for key in ("left", "right", "bottom")]

    def settle(self):
        last = since = None

        def stable(d):
            nonlocal last, since
            now = time.monotonic()
            if revision(d) != last or d["shaders"]["is_reloading"]:
                last, since = revision(d), now
            return not d["shaders"]["is_reloading"] and now - since >= SETTLE_SECONDS

        d = wait(self.describe, stable, "settled shaders")
        self.detail += f" R={revision(d)}"
        return d, self.lines()

    # Row numbers, fault bytes, counts, file names and checks follow plan 21 S4.
    def shaders(self):
        sky, air, metal = (p.read_bytes() for p in (SKY, AIR, METAL))
        self.sky = sky
        bad = b"hot_reload_fault\n"
        good = sky + b"// hot reload probe 1\n"
        rapid = sky + b"// hot reload probe 2\n"

        def fault(path, original, name):
            before = self.describe()
            write(path, original + bad)
            after, lines = self.settle()
            expect(revision(before), revision(after))
            expect(scene(before), scene(after))
            if path == SKY:
                expect(True, after["frames_per_second"] > 0)
            errors = [line for line in lines if line["level"] == "ERROR" and line["text"].startswith(name + ":")]
            expect(1, len(errors))
            self.detail += f" ERROR {name} #{errors[0]['number']}"

        def install(path, data, name):
            before = revision(self.describe())
            write(path, data)
            after, lines = self.settle()
            expect(before + 1, revision(after))
            expect(True, any(line["text"] == "Reloaded " + name for line in lines))

        def again(path, data, before):
            write(path, data)
            after, _ = self.settle()
            expect(revision(before), revision(after))

        with self.row(1, "Rejected Slang, scene intact"):
            fault(SKY, sky, SKY.name)
        with self.row(2, "Corrected Slang"):
            self.needs(1)
            install(SKY, good, SKY.name)
        with self.row(3, "Repeated Slang"):
            self.needs(2)
            again(SKY, good, self.describe())
        with self.row(4, "Rapid bad and good Slang, then identical bytes"):
            before = revision(self.describe())
            write(SKY, sky + bad)
            time.sleep(RAPID_GAP_SECONDS)
            write(SKY, rapid)
            after, _ = self.settle()
            again(SKY, rapid, after)
            expect(before + 1, revision(after))
        with self.row(5, "New include, then changed include"):
            probe = b"[ForceInline] float hot_reload_probe() { return 1.0; }\n"
            before = revision(self.describe())
            write(INCLUDE, probe)
            write(SKY, b'#include "hot_reload_probe.slang"\n' + sky)
            first, _ = self.settle()
            write(INCLUDE, probe + b"// hot reload probe 3\n")
            second, _ = self.settle()
            expect((before + 1, before + 2), (revision(first), revision(second)))
        with self.row(6, "Shared include in clouds and atmosphere tables, then identical bytes"):
            before = revision(self.describe())
            changed = air + b"// hot reload probe 4\n"
            write(AIR, changed)
            after, lines = self.settle()
            again(AIR, changed, after)
            if revision(after) < before + 2:
                raise Mismatch(f"expected=at least {before + 2} got={revision(after)}")
            texts = [line["text"] for line in lines]
            for name in ("clouds.slang", "atmosphere_tables.slang"):
                if "Reloaded " + name not in texts:
                    raise Mismatch(f"expected=Reloaded {name} got={texts!r}")
        with self.row(7, "Rejected Metal, scene intact"):
            fault(METAL, metal, "character_renderer.metal")
        with self.row(8, "Corrected Metal"):
            self.needs(7)
            install(METAL, metal + b"// hot reload probe 5\n", "character_renderer.metal")
        with self.row(9, "Restored shaders, then identical bytes"):
            for path, data in ((METAL, metal), (AIR, air), (SKY, sky)):
                write(path, data)
            if INCLUDE in created():
                INCLUDE.unlink(missing_ok=True)
            restored, _ = self.settle()
            again(SKY, sky, restored)
            expect("", git("status", "--porcelain", "--", "shaders"))
        self.after_shaders = self.state()

    def draft(self):
        lv = self.level()
        expect(self.deleted, lv)
        self.detail += f" LV={lv}"

    def broken(self, path, data):
        files, _ = self.values()
        before = scene(self.describe())
        write(path, data)
        count, note = wait(self.values, lambda v: path.name in v[1], path.name)
        expect(files, count)
        expect(before, scene(self.describe()))
        self.detail += f" F={count} NOTE={path.name} SC=unchanged"
        if self.undo:
            self.draft()

    def repaired(self, path, *versions):
        files, _ = self.values()
        for data in versions:
            write(path, data)
            files += 1
            wait(self.values, lambda v: v == (files, ""), (files, ""))
            self.describe()
            self.detail += f" F={files}"
            if self.undo:
                self.draft()

    def position(self, x):
        item = self.call("level_item", id=8)
        actual = float(next(p["value"] for p in item["properties"] if p["name"] == "Position X"))
        if not abs(x - actual) <= COORDINATE_TOLERANCE:
            raise Mismatch(f"expected={x} got={actual}")
        self.detail += f" X={actual}"

    def undo_delete(self):
        self.call("level_undo", steps=1)
        self.undo = False

    def data(self):
        # Object 8 and the decimal values come from the pre-7144ee93
        # Starter layout. The other edits are the literal S4 fault pairs.
        kinds, numbers, level = (p.read_bytes() for p in (KINDS, NUMBERS, LEVEL))
        model, texture = MODEL.read_bytes(), TEXTURES[0].read_bytes()
        size = b'"size": [1, 1, 1], "color": "#9a7348"'
        speed = b'"value": 5, "unit": "m/s"'
        invalid = replace(LEVEL, level, b'"next_id": 10,', b'"next_id": 10')
        with self.row(10, "Delete Coin 8 without saving"):
            self.deleted = (self.initial[0] - 1, True, True)
            self.call("level_delete", ids=[8])
            self.undo = True
            self.draft()
        with self.row(11, "Invalid kind"):
            self.needs(10)
            self.broken(KINDS, replace(KINDS, kinds, size, b'"size": [1, 1, 0], "color": "#9a7348"'))
        with self.row(12, "Corrected kind and restored color"):
            self.needs(11)
            self.repaired(KINDS, replace(KINDS, kinds, b'"color": "#9a7348"', b'"color": "#2f6f9f"'), kinds)
        with self.row(13, "Invalid number"):
            self.needs(12)
            self.broken(NUMBERS, replace(NUMBERS, numbers, speed, b'"value": "five", "unit": "m/s"'))
        with self.row(14, "Corrected number and restored speed"):
            self.needs(13)
            self.repaired(NUMBERS, replace(NUMBERS, numbers, speed, b'"value": 6, "unit": "m/s"'), numbers)
        with self.row(15, "Truncated model"):
            self.needs(14)
            self.broken(MODEL, model[:BODY_HEADER_BYTES])
        with self.row(16, "Restored model"):
            self.needs(15)
            self.repaired(MODEL, model)
        with self.row(17, "Truncated texture"):
            self.needs(16)
            self.broken(TEXTURES[0], texture[:DDS_HEADER_BYTES])
        with self.row(18, "Restored texture"):
            self.needs(17)
            self.repaired(TEXTURES[0], texture)
        with self.row(19, "Conflicting level edit"):
            self.needs(18)
            write(LEVEL, invalid)
            wait(self.values, lambda v: bool(v[1]), "nonempty notice")
            self.draft()
            self.describe()
        with self.row(20, "Restore level, undo delete"):
            self.needs(19)
            write(LEVEL, level)
            wait(self.values, lambda v: v[1] == "", "empty notice")
            self.draft()
            self.undo_delete()
            after = self.level()
            expect((self.initial[0], False), after[:2])
            self.detail += f" after={after}"
        with self.row(21, "Invalid level without a draft"):
            self.needs(20)
            self.broken(LEVEL, invalid)
            expect(self.initial[0], self.level()[0])
        with self.row(22, "Corrected level"):
            self.needs(21)
            self.repaired(LEVEL, replace(LEVEL, level, b"[-4.243, 0.5, 4.243]", b"[-4.0, 0.5, 4.0]"))
            self.position(-4.0)
        with self.row(23, "Restored level"):
            self.needs(22)
            self.repaired(LEVEL, level)
            self.position(-4.243)
        self.save("describe-end", self.describe())
        self.after_data = self.state()
        self.lines()

    def drafts(self):
        original = material(self.d0)
        with self.row(24, "Panel drafts after shaders and data"):
            if not original:
                raise Skip("no Material draft")
            for snapshot in (self.after_shaders, self.after_data):
                expect(panels(self.d0), panels(snapshot))
        with self.row(25, "Material notice and unchanged fields"):
            self.needs(24)
            if self.after_data["right"] != "material":
                raise Skip("Material is not in front")
            if original["file"] != str(MATERIAL.relative_to(WORKSPACE)):
                raise Skip("Open hot_reload.material")
            write(MATERIAL, b"{\n")
            wait(lambda: material(self.state()), lambda r: r == dict(original, notice=NOTICE), NOTICE)
        with self.row(26, "Material restored, notice cleared, fields unchanged"):
            self.needs(25)
            write(MATERIAL, b"{}\n")
            wait(lambda: material(self.state()), lambda r: r == dict(original, notice=""), "unchanged draft")

    def clips(self, allowed):
        if not allowed:
            for number in (27, 28, 29):
                with self.row(number, ""):
                    raise Skip("no word of the person for assets/animation")
            return

        def action(verb, name):
            request(self.editor, "do", action=verb, name=name)

        def selection():
            try:
                action("animation", CLIP.stem)
            except Refused:
                return False
            return True

        def animation():
            return self.state()["animation"] or {}

        previous = ""
        try:
            with self.row(27, "Open hands_up probe"):
                action("show", "animation")
                previous = wait(animation, lambda a: a.get("clips", 0) > 0, "clips")["clip"]
                write(CLIP, CLIP.with_name("hands_up.json").read_bytes())
                wait(selection, bool, "animation selected")
                a = animation()
                expect((CLIP.stem, 2), (a["clip"], a["keyframes"]))
            with self.row(28, "Keep the last working clip"):
                self.needs(27)
                write(CLIP, b"{\n")
                notice = CLIP.name + " has an error"
                a = wait(self.state, lambda s: notice in s["notice"], notice)["animation"]
                expect((2, ""), (a["keyframes"], a["error"]))
            with self.row(29, "Corrected point probe"):
                self.needs(28)
                write(CLIP, CLIP.with_name("point.json").read_bytes())
                wait(animation, lambda a: a.get("keyframes") == 4, "four keyframes")
        finally:
            if CLIP in created():
                CLIP.unlink(missing_ok=True)
            if previous:
                action("animation", previous)
            for tab in self.tabs:
                action("show", tab)

    def stop(self):
        with self.row(30, "Normal shutdown during shader edits"):
            print("STOP NOW: press Stop in the editor", flush=True)
            start = time.monotonic()
            try:
                for i in itertools.count(1):
                    if not alive(self.pid) or time.monotonic() - start >= STOP_WAIT_SECONDS:
                        break
                    write(SKY, self.sky + f"// stop probe {i}\n".encode())
                    time.sleep(STOP_PERIOD_SECONDS)
            finally:
                write(SKY, self.sky)
            if alive(self.pid):
                raise Skip("game still alive")
            path = Path.home() / "Library/Application Support/Starter" / (self.game["program"] + ".log")
            expect(True, path.is_file() and END_LINE in path.read_text(errors="replace"))

    def run(self, allowed):
        self.out.mkdir(parents=True, exist_ok=True)
        (self.out / "error.txt").unlink(missing_ok=True)
        atomic(self.out / "report.txt", git("rev-parse", "--short", "HEAD").encode())
        error = None
        try:
            try:
                stage()
                self.start()
                self.shaders()
                self.data()
                self.drafts()
                self.clips(allowed)
                self.save("state-end", self.state())
                self.lines()
                self.stop()
            finally:
                try:
                    if self.undo and alive(self.pid):
                        self.undo_delete()
                finally:
                    with self.row(31, "Restored all files"):
                        expect("", restore())
        except Exception:
            error = traceback.format_exc()
            if self.game and self.number < 30 and not alive(self.pid):
                error = f"Game ended before R30 during R{self.number:02d}\n" + error
            atomic(self.out / "error.txt", error.encode())
            print(error, file=sys.stderr)
        self.line("RESULT pass={PASS} fail={FAIL} skip={SKIP}".format(**self.counts))
        if error:
            return 2
        return 1 if self.counts["FAIL"] else 3 if self.counts["SKIP"] else 0


def interrupted(signum, frame):
    raise InterruptedError(signal.Signals(signum).name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("stage", help="Stage the temporary Starter assets")
    sub.add_parser("restore", help="Restore originals and remove the staged files")
    run = sub.add_parser("run", help="Capture live reloads and restore all files")
    run.add_argument("--out", type=Path, required=True)
    run.add_argument("--frozen-clip-probe", action="store_true",
                     help="Only with explicit permission to create the temporary clip")
    args = parser.parse_args()
    for sig in (signal.SIGINT, signal.SIGTERM):
        signal.signal(sig, interrupted)
    # Plan 21 S4 command exit codes and R31 standalone format.
    if args.command == "run":
        folder = args.out.resolve()
        if BASE not in folder.parents or ORIGINALS in (folder, *folder.parents) or PROJECT in (folder, *folder.parents):
            parser.error(f"Choose a capture directory under {BASE} outside originals and starter")
        return Capture(folder).run(args.frozen_clip_probe)
    if args.command == "stage":
        try:
            stage()
            return 0
        except Exception as exc:
            print(exc, file=sys.stderr)
            restore()
            return 2
    start = time.monotonic()
    try:
        expect("", restore())
    except Exception as exc:
        print(f"FAIL R31 restore expected=clean got={exc!r} wait={time.monotonic()-start:.3f}")
        return 1
    print(f"PASS R31 Restored all files wait={time.monotonic()-start:.3f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
