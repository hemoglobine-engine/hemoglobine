#!/usr/bin/env python3
"""Edits, saves and reopens a level in a game without a window and compares the saved files with what play uses. Only a person starts it."""

import argparse
import json
import os
from pathlib import Path
import signal
import socket
import struct
import subprocess
import time


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    for mode in ("edit", "play", "window"):
        sub = modes.add_parser(mode)
        sub.add_argument("sample", choices=("starter", "level_editor") if mode == "edit" else ("starter",))
        sub.add_argument("--out", type=Path, required=True)
        if mode == "edit":
            sub.add_argument("--inspect", type=Path)
        if mode == "play":
            sub.add_argument("--fixture", action="store_true")
            sub.add_argument("--checker", type=Path)
            sub.add_argument("--name")
    args = parser.parse_args()
    args.name = getattr(args, "name", None) or f"{args.mode}-{args.sample}"
    if Path(args.name).name != args.name or args.name in (".", ".."):
        parser.error("--name must be a file name")
    return args


WAIT_SECONDS = 120  # tools/checkpoint.sh:45
WATCH_SECONDS = 0.5  # rules_game/linked_files.blood:19
SETTLE_SECONDS = 2.0  # Four WATCH_SECONDS periods, no source for the factor four.
POLL_SECONDS = 0.1  # no source
SAME_PLACE = 0.0005  # Metres, goals/goals.blood:6
LEVEL_LIMIT = 4096  # game_editor/panels/level.blood:57
MAX_RUN_SECONDS = 30  # Plan 19 S5, below rules_game.blood's 120 s autosave interval.
# Plan 19 S5 sets exit codes, fixture coordinates, step counts, row counts and indices.
# Harness points are [x,z] or [x,y,z] in metres, indexed from zero (docs/harness.md).
SAMPLES = {  # samples/{starter,level_editor}/run.sh:6
    "starter": (Path("samples/starter"), Path("samples/starter/out/starter")),
    "level_editor": (Path("samples/level_editor"), Path("samples/level_editor/out/level_editor_sample")),
}
PLACES = {  # A, B, C, D and H, plan 19 S5 edit fixtures.
    "starter": ([9, 9], [-9, 9], [9, -9], [9, 6], [-9, 0, -3]),
    "level_editor": ([20, 20], [22, 20], [20, 24], [20, 17], [30, 0, 20]),
}
PAIR, STACK = "roundtrip_pair", "roundtrip_stack"
PREFABS = [f"prefabs/{name}.prefab" for name in (PAIR, STACK)]
TERRAIN, TIMELINE = "terrain.json", "assets/timeline.json"
EDITOR = Path("apps/game_editor/out/editor")
LAYER = "Roundtrip"


class Setup(Exception):
    """An unmet prerequisite or a missing harness answer."""


class EarlyExit(Setup):
    def __init__(self, game):
        self.log = game.log.read_text(errors="replace").splitlines()
        # Plan 19 S5 start_game requires the last 20 lines after SETUP.
        super().__init__("\n".join([f"process {game.pid} ended before its session, see {game.log}", *self.log[-20:]]))


def f32(x):
    return struct.unpack("<f", struct.pack("<f", x))[0]  # One IEEE 754 binary32 value.


def same(a, b):
    if type(a) in (int, float) and type(b) in (int, float):
        return f32(a) == f32(b)
    if type(a) != type(b):
        return False
    if isinstance(a, list):
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(same(a[k], b[k]) for k in a)
    return a == b


def near(a, b):
    return a is not None and len(a) == len(b) and all(abs(x - y) <= SAME_PLACE for x, y in zip(a, b))


def read(path):
    return json.loads(path.read_bytes())


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False) + "\n")


def status(folder):
    return subprocess.check_output(["git", "status", "--porcelain", "--", folder], text=True).strip()


class Backup:
    def __init__(self, folder):
        self.folder = folder
        if changes := status(folder):
            raise Setup(f"{folder} is not clean: {changes!r}")
        self.level = folder / "level.json"
        self.fixtures = [folder / name for name in (*PREFABS, TERRAIN, TIMELINE)]
        for path in [*self.fixtures, *folder.glob("level.json.replaced-*")]:
            if path.exists() or path.is_symlink():
                raise Setup(f"{path} already exists")
        self.contents = self.level.read_bytes()
        self.new_dirs = []
        for name in ("prefabs", "assets"):
            directory = folder / name
            if directory.is_symlink():
                raise Setup(f"refusing to write through {directory}")
            if not directory.exists():
                self.new_dirs.append(directory)

    def restore(self, report):
        problems = []
        try:
            self.level.write_bytes(self.contents)
        except OSError as error:
            problems.append(str(error))
        for path in [*self.fixtures, *self.folder.glob("level.json.replaced-*")]:
            try:
                path.unlink(missing_ok=True)
            except OSError as error:
                problems.append(str(error))
        for directory in self.new_dirs:
            try:
                if directory.is_dir() and not any(directory.iterdir()):
                    directory.rmdir()
            except OSError as error:
                problems.append(str(error))
        report.compare("RESTORE", [status(self.folder), problems], ["", []], "git status and cleanup errors")


def alive(pid):
    # POSIX signal 0 probes a process without sending a signal (S5 STOP).
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    return True


class Report:
    def __init__(self, args, stream):
        self.args, self.stream = args, stream
        self.games = []
        self.pids = []
        self.count = self.skipped = self.failed = 0  # Empty row counts.
        self.serial = 0  # Unique request numbers in this report.

    def path(self, label, suffix="json"):
        return self.args.out / f"{self.args.name}-{label}.{suffix}"

    def line(self, text):
        print(text, file=self.stream, flush=True)
        print(text, flush=True)

    def row(self, key, passed, facts):
        self.count += 1  # One comparison per row.
        self.failed += int(not passed)
        self.line(f"{'PASS' if passed else 'FAIL'} {key} {facts}")

    def compare(self, key, measured, expected, what):
        self.row(key, same(measured, expected), f"{what} measured={measured!r} expected={expected!r}")

    def skip(self, keys, reason):
        for key in keys.split():
            self.count += 1  # One skip per named row.
            self.skipped += 1
            self.line(f"SKIP {key} {reason}")

    def spawn(self, command, **options):
        if not Path(command[0]).is_file():
            raise Setup(f"missing program {command[0]}")
        temp = self.path("starting", "log")
        with temp.open("wb") as output:
            proc = subprocess.Popen(command, stdout=output, stderr=subprocess.STDOUT, **options)
        self.pids.append(proc.pid)
        try:
            temp.replace(self.path(proc.pid, "log"))
        except OSError:
            proc.kill()
            proc.wait()
            raise
        return proc

    def tool(self, program, target):
        proc = self.spawn([program, target])
        try:
            code = proc.wait(timeout=WAIT_SECONDS)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()
        return code, self.path(proc.pid, "log").read_text(errors="replace")

    def start_game(self, folder, program):
        env = dict(os.environ, HEMOGLOBINE_HARNESS="offscreen")
        for key in ("HEMOGLOBINE_STARTER", "HEMOGLOBINE_PICTURE", "HEMOGLOBINE_FULL_DISPLAY"):
            env.pop(key, None)
        proc = self.spawn([program.resolve()], cwd=folder, env=env)
        return Game(self, proc.pid, proc).connect()

    def finish(self, backup):
        for game in reversed(self.games):
            if not game.closed:
                stop_game(game)
        if backup:
            backup.restore(self)
        self.compare("STOP", [pid for pid in self.pids if alive(pid)], [], f"still running among {self.pids}")


class Game:
    def __init__(self, report, pid, proc=None, editor=False):
        self.report, self.pid, self.proc = report, pid, proc
        self.log = report.path(pid, "log")
        self.session = Path.home() / "Library/Caches/hemoglobine" / ("editors" if editor else "sessions") / f"{pid}.json"
        self.sock = self.reader = None
        self.closed = False
        report.games.append(self)
        if proc is None:
            report.pids.append(pid)

    def running(self):
        return self.proc.poll() is None if self.proc else alive(self.pid)

    def connect(self):
        deadline = time.monotonic() + WAIT_SECONDS
        while not self.session.is_file():
            if not self.running():
                if self.proc:
                    raise EarlyExit(self)
                raise Setup(f"editor game {self.pid} ended before its session")
            if time.monotonic() >= deadline:
                raise Setup(f"timeout waiting for {self.session}, see {self.log}")
            time.sleep(POLL_SECONDS)
        info = read(self.session)
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.sock.settimeout(WAIT_SECONDS)
        self.sock.connect(info["socket"])
        self.reader = self.sock.makefile("rb")
        return self

    def wait(self, seconds):
        deadline = time.monotonic() + seconds
        while self.running() and time.monotonic() < deadline:
            time.sleep(POLL_SECONDS)
        return not self.running()


def ask(game, command, arguments, label=None, timeout=WAIT_SECONDS):
    report = game.report
    report.serial += 1  # One id per line, harness/messages.blood:40-44.
    number = report.serial
    packet = {"id": number, "command": command, "arguments": arguments}
    deadline = time.monotonic() + timeout
    try:
        game.sock.settimeout(timeout)
        game.sock.sendall((json.dumps(packet) + "\n").encode())
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError
            game.sock.settimeout(remaining)
            line = game.reader.readline()
            if not line:
                raise Setup(f"connection closed during {command}, see {game.log}")
            reply = json.loads(line)
            if "event" in reply or reply.get("id") != number:
                continue
            if "error" in reply:
                result = "error", reply["error"]
            else:
                result = "ok", reply["result"]
            if label or command.startswith("level") or command in ("play_world", "find", "values", "quit"):
                path = report.path(label or f"{number}-{command}")
                write(path, result[1] if result[0] == "ok" else reply)
            return result
    except OSError as error:
        raise Setup(f"{command} for {game.pid}: {error or 'no answer'}, see {game.log}") from error


def require(game, command, arguments=None, **kwargs):
    result, value = ask(game, command, arguments or {}, **kwargs)
    if result == "error":
        raise Setup(f"{command}: {value}")
    return value


def stop_game(game, discard=False):
    accepted = False
    if game.closed:
        return accepted
    try:
        if game.reader and game.running():
            answer, _ = ask(game, "quit", {"discard_changes": True} if discard else {})
            accepted = answer == "ok"
            if not accepted and not discard:
                ask(game, "quit", {"discard_changes": True})
    except (Setup, OSError):
        # A lost connection must not strand this process or block file restoration.
        accepted = False
    finally:
        if game.reader:
            game.reader.close()
        if game.sock:
            game.sock.close()
        # 10 s for quit and 5 s for termination, no source (S5 stop_game).
        if not game.wait(10):
            try:
                if game.proc:
                    game.proc.terminate()
                else:
                    os.kill(game.pid, signal.SIGTERM)
                if not game.wait(5):
                    if game.proc:
                        game.proc.kill()
                        game.proc.wait()
                    else:
                        os.kill(game.pid, signal.SIGKILL)
                        game.wait(5)
            except ProcessLookupError:
                pass
        game.closed = True
    return accepted


def rows(game):
    answer = require(game, "level", {"limit": LEVEL_LIMIT})
    items = answer["items"] or []
    if answer["total"] > len(items):
        raise Setup(f"incomplete level: {len(items)} of {answer['total']} items")
    ordered = sorted(items, key=lambda item: item["id"])
    return answer, [{k: v for k, v in item.items() if k != "is_selected"} for item in ordered]


def by_id(items):
    return {item["id"]: item for item in items}


def kind(item):
    # RowList.add and list_items put the kind in name for an unnamed object.
    return item.get("kind", item["name"]) if item["section"] == "object" else None


def undo_redo(game, command, arguments):
    _, before = rows(game)
    change = require(game, command, arguments)
    _, after = rows(game)
    undo = require(game, "level_undo")
    restored = same(rows(game)[1], before)
    redo = require(game, "level_redo")
    repeated = same(rows(game)[1], after)
    return change, undo, redo, restored, repeated


def add(game, place):
    return require(game, "level_add", {"item": "Crate", "at": place})["ids"]


def structure(game, action, name, **more):
    return require(game, "level_structure", dict(action=action, name=name, **more))


def selected(level):
    return sorted(row["id"] for row in level["items"] if row["is_selected"])


def custom_selection(report, game, ids):
    # S5 E14, move one wall half a metre and try deleting the required start point.
    require(game, "level_select", {"ids": ids})
    _, items = rows(game)
    wall = next(row["id"] for row in items if kind(row) == "Wall")
    require(game, "level_change", {"ids": [wall], "move_by": [0, 0, 0.5]})
    after_wall = selected(rows(game)[0])
    require(game, "level_undo")
    require(game, "level_select", {"ids": ids})
    point = next(row["id"] for row in items if row["name"] == "PlayerStart")
    result, text = ask(game, "level_delete", {"ids": [point]})
    level, items = rows(game)
    report.compare("E14", [after_wall, result, selected(level), point in by_id(items)],
                   [sorted(ids), "error", sorted(ids), True], f"wall, delete ({text}), selection, PlayerStart")
    if level["has_unsaved_changes"]:
        raise Setup("unsaved changes after E14")


def edit(report, folder, program):
    sample = report.args.sample
    first, second, third, fourth, instance = PLACES[sample]
    level_file = folder / "level.json"
    next_id = read(level_file)["next_id"]
    game = report.start_game(folder, program)
    _, r0 = rows(game)
    # S5 E01-E04. Each command addresses a single history step.
    added = [add(game, at) for at in (first, second, third)]
    unique = {i for ids in added for i in ids}
    report.row("E01", all(len(group) == 1 for group in added) and len(unique) == 3 and min(unique) >= next_id,
               f"ids={added} expected three distinct single ids >= {next_id}, initial rows={len(r0)}")
    a, b, c = [ids[0] for ids in added]
    ids = [c, a, b]
    change, undo, redo, restored, repeated = undo_redo(game, "level_change", {"ids": ids, "move_by": [1, 0, 0]})
    report.compare("E02", [change["ids"], undo["ids"], redo["ids"], undo["steps"], redo["steps"]],
                   [ids, ids, ids, 1, 1], "change/undo/redo ids and step counts")
    report.compare("E03", [restored, repeated], [True, True], "undo/redo rows equal")
    require(game, "level_undo")
    l0, before = rows(game)
    result, text = ask(game, "level_change", {"ids": ids, "move_by": [2, 0, 0], "values": {"no_such_property": 1}})
    l1, after = rows(game)
    redo = require(game, "level_redo")
    fields = ("revision", "can_undo", "can_redo")
    report.compare("E04", [result, "no property" in str(text), [l1[k] for k in fields], same(before, after), redo["steps"], redo["ids"]],
                   ["error", True, [l0[k] for k in fields], True, 1, ids],
                   f"refusal={text!r}, 'no property', revision and flags, rows equal, redo")

    structure(game, "add_layer", LAYER)
    _, undo, _, restored, repeated = undo_redo(game, "level_structure", {"action": "assign", "name": LAYER, "ids": [b, c]})
    level, items = rows(game)
    r1 = by_id(items)
    loaded = any(layer["name"] == LAYER and layer["is_loaded"] for layer in level["layers"])
    report.compare("E05", [[r1[i].get("layer") for i in (b, c)], loaded, undo["ids"], restored, repeated],
                   [[LAYER, LAYER], True, [b, c], True, True], "layers, loaded, undo ids, undo/redo rows equal")
    structure(game, "edit_layer", LAYER, loaded=False)
    r2 = by_id(rows(game)[1])
    saved_objects = by_id(json.loads(require(game, "level_text")["text"])["objects"])
    d, = add(game, fourth)
    structure(game, "edit_layer", LAYER, loaded=True)
    r3 = by_id(rows(game)[1])
    report.compare("E06", [[i for i in (b, c) if i in r2], [saved_objects.get(i, {}).get("layer") for i in (b, c)],
                            d > max(a, b, c), all(same(r1[i], r3.get(i)) for i in (b, c))],
                   [[], [LAYER, LAYER], True, True], f"visible, saved layers, {d} > {max(a,b,c)}, reloaded rows equal")

    r4 = by_id(rows(game)[1])
    change, undo, _, restored, repeated = undo_redo(game, "level_structure", {"action": "make", "name": PAIR, "ids": [a, d]})
    g, = change["ids"]
    level, items = rows(game)
    r5 = by_id(items)
    group = r5.get(g, {})
    report.compare("E07", [group.get("section"), group.get("prefab"), positions(r5, [a, d]), PAIR in level["prefabs"],
                            undo["ids"], restored, repeated],
                   ["group", PAIR, positions(r4, [a, d]), True, [a, d], True, True],
                   "group, prefab, positions, listed, undo ids, undo/redo rows equal")
    h, = structure(game, "place", PAIR, at=instance)["ids"]
    r6 = by_id(rows(game)[1])
    children = [i for i in r6 if i not in r5 and i != h]
    # Plan 19 E08 and E09 move just one child one metre along +z.
    result, text = ask(game, "level_change", {"ids": children[:1], "move_by": [0, 0, 1]})
    report.compare("E08", [[kind(r6[i]) for i in children], sorted(r5.keys() - r6.keys()), result],
                   [["Crate", "Crate"], [], "ok"], f"children={children}, kinds, missing ids, change={text!r}")
    r7 = by_id(rows(game)[1])
    s, = structure(game, "make", STACK, ids=[g, c])["ids"]
    r8 = by_id(rows(game)[1])
    result, text = ask(game, "level_change", {"ids": [a], "move_by": [0, 0, 1]})
    report.compare("E09", [r8.get(s, {}).get("prefab"), positions(r8, [a, d, c]), result],
                   [STACK, positions(r7, [a, d, c]), "ok"], f"prefab, positions, change={text!r}")

    _, r9 = rows(game)
    result, text = ask(game, "level_save", {})
    time.sleep(SETTLE_SECONDS)
    l2, saved = rows(game)
    files = [folder / name for name in PREFABS]
    groups = []
    problem = ""
    has_stack = False
    try:
        groups.extend(read(level_file).get("groups", []))
        has_stack = any(group.get("prefab") == STACK for group in groups)
        for path in files:
            groups.extend(read(path).get("groups", []))
    except (ValueError, OSError) as error:
        problem = str(error)
    overrides = any(isinstance(g.get("changes"), list) and g["changes"] for g in groups)
    report.compare("E10", [result, l2["has_unsaved_changes"], l2["can_undo"], same(r9, saved), all(p.is_file() for p in files),
                            problem, has_stack, overrides],
                   ["ok", False, True, True, True, "", True, True],
                   f"save={text!r}, unsaved, can undo, rows equal, both files, parse error, stack, overrides")
    undo = require(game, "level_undo")
    redo = require(game, "level_redo")
    level, items = rows(game)
    report.compare("E11", [undo["steps"], redo["steps"], level["has_unsaved_changes"], same(items, r9)],
                   [1, 1, False, True], "steps, unsaved, rows equal")
    if report.args.inspect:
        code, output = report.tool(report.args.inspect, level_file)
        report.compare("E12", [code, "stable in" in output], [0, True], f"exit and stability, output={output.strip()!r}")
    else:
        report.skip("E12", "no inspector")
    if sample == "level_editor":
        w1 = require(game, "play_world", label="w1")
        if w1["is_editing"]:
            raise Setup("Level Editor is editing")
        check_solids(report, game, w1)
        custom_selection(report, game, ids)
    accepted = stop_game(game)
    game = report.start_game(folder, program)
    _, r10 = rows(game)
    report.compare("E13", [accepted, same(r10, r9)], [True, True], f"quit accepted, reopened rows equal ({len(r10)} vs {len(r9)})")
    if sample == "level_editor":
        w2 = require(game, "play_world", label="w2")
        report.compare("C3", [same(w2["solids"], w1["solids"]), w2["start"]], [True, w1["start"]],
                       f"solids equal ({len(w2['solids'])} vs {len(w1['solids'])}), start")
    stop_game(game)


def positions(items, ids):
    return [items.get(i, {}).get("position") for i in ids]


def check_model(game, label, center, size=None):
    # S5 C1/C4 request the first match, testing every axis against goals.SAME_PLACE.
    found = require(game, "find", {"name": label, "limit": 1})["objects"]
    actual = found[0] if found else {}
    if not near(actual.get("center"), center) or (size is not None and not near(actual.get("size"), size)):
        return f"{label}: center={actual.get('center')} expected={center}, size={actual.get('size')} expected={size}"


def check_solids(report, game, world):
    problems = []
    for solid in world["solids"]:
        # C4, collision.Collider: centre is midway between faces, size twice the half size.
        x, z = solid["center"]
        bottom, top = solid["bottom"], solid["top"]
        size = None
        if solid["axis"] == [1, 0] and solid["radius"] == 0:
            w, d = solid["half_size"]
            size = [2 * w, top - bottom, 2 * d]
        if issue := check_model(game, solid["label"], [x, (bottom + top) / 2, z], size):
            problems.append(issue)
    report.compare("C4", problems, [], f"{len(world['solids'])} solid differences above {SAME_PLACE} m")


def center_of(position, size):
    # C1, world_files.blood: the position is at the foot, half a height below centre.
    x, y, z = position
    return [x, y + size[1] / 2, z]


def check_things(report, game, world, objects):
    problems = []
    labels = []
    for thing in world["things"]:
        if thing["is_solid"] and thing["id"] in objects:
            label = f"{thing['kind']} {thing['id']}"
            labels.append(label)
            size = thing["size"]
            if issue := check_model(game, label, center_of(thing["position"], size), size if thing["turn"] == 0 else None):
                problems.append(issue)
    report.compare("C1", problems, [], f"{labels} model differences above {SAME_PLACE} m")


def terrain_fixture():
    # Plan 19 S5 play step 2, row-major samples and byte weights from landscape/terrain_file.blood.
    heights = [0.0] * 81
    heights[40] = heights[70] = 1.5
    return dict(cols=9, rows=9, spacing=3.0, west=-12.0, north=-12.0, heights=heights,
                layers=["leafy_grass", "forest_ground_04", "cliff_side", "gravel_road"],
                weights=[255, 0, 0, 0] * 81)


def timeline_fixture(target):
    # Plan 19 S5 play step 9, cutscenes/timeline.blood.
    return {"duration": 4.0, "keys": [
        {"track": "Event", "time": 0.5, "event": "roundtrip_cue"},
        {"track": "Movement", "time": 1.0, "target": target, "x": -9.0, "y": 0.0, "z": 9.0},
        {"track": "Movement", "time": 2.0, "target": target, "x": -9.0, "y": 0.0, "z": 6.0},
    ]}


def grid_points(terrain, fixture):
    # T2 excludes the final row and column. T3 samples the four fixture centres
    # or the midpoint of every tenth cell (plan 19 S5 play without --fixture).
    cols, rows = terrain["cols"], terrain["rows"]
    spacing, west, north = terrain["spacing"], terrain["west"], terrain["north"]
    vertices, heights, centres = [], [], []
    for row in range(rows - 1):
        for col in range(cols - 1):
            x, z = west + col * spacing, north + row * spacing
            vertices.append([x, z])
            heights.append(terrain["heights"][row * cols + col])
            if len(vertices) % 10 == 0:
                centres.append([x + spacing / 2, z + spacing / 2])
    if fixture:
        centres = [[7.5, 7.5], [10.5, 10.5], [1.5, 1.5], [-1.5, 1.5]]
    return vertices + centres, heights


def check_ground(report, world, terrain, points, heights):
    sample = world["terrain"] or {}
    fields = ("cols", "rows", "spacing", "west", "north")
    report.compare("T1", [[sample.get(k) for k in fields], same(sample.get("heights"), terrain["heights"])],
                   [[terrain[k] for k in fields], True], f"grid and {len(terrain['heights'])} heights equal")
    grounds = world["grounds"]
    vertices = grounds[:len(heights)]
    wrong = [(g["at"], g["rules"], g["picture"], h) for g, h in zip(vertices, heights)
             if not same([g["rules"], g["picture"]], [h, h])]
    report.compare("T2", [len(vertices), len(wrong), wrong[:1]], [len(heights), 0, []],
                   "vertices, errors, first [at,rules,picture,expected]")
    centres = grounds[len(heights):]
    wrong = [(g["at"], g["rules"], g["picture"]) for g in centres
             if g["picture"] is None or abs(g["rules"] - g["picture"]) > SAME_PLACE]
    report.compare("T3", [len(centres), len(wrong), wrong[:1]], [len(points) - len(heights), 0, []],
                   f"centres, errors above {SAME_PLACE} m, first [at,rules,picture]")


def check_scene(report, folder):
    if not report.args.checker:
        report.skip("T4b", "no checker")
        return
    code, output = report.tool(report.args.checker, folder)
    report.path("check_scenes", "txt").write_text(output)
    report.compare("T4b", code, 0, "level checker exit")


def bindings(world):
    return [{key: track[key] for key in ("id", "offset", "keys")} for track in world["movements"]]


def check_timeline(report, timeline, world):
    tracks, cues = {}, []
    for key in timeline["keys"]:
        if key["track"] == "Movement":
            # cutscenes.TimelineKey defaults missing coordinates to zero.
            tracks.setdefault(key["target"], []).append(
                dict(time=key["time"], position=[key.get(axis, 0.0) for axis in "xyz"]))
        elif key["track"] == "Event":
            cues.append(dict(time=key["time"], name=key["event"]))
    actual = {track["id"]: track["keys"] for track in world["movements"]}
    broken = [f"broken target {target}" for target in tracks if target not in actual]
    report.compare("L2", [len(world["movements"]), actual, world["cues"]], [len(tracks), tracks, cues],
                   "movements, keys and cues " + " ".join(broken))
    return tracks


def sample_track(keys, authored, seconds):
    # game_rules/movement.blood:19-30 holds the authored foot before the first
    # key, interpolates between neighbours and holds the last position after it.
    if seconds < keys[0]["time"]:
        return authored
    for left, right in zip(keys, keys[1:]):
        if seconds < right["time"]:
            fraction = (seconds - left["time"]) / (right["time"] - left["time"])
            return [x + fraction * (y - x) for x, y in zip(left["position"], right["position"])]
    return keys[-1]["position"]


def check_motion(report, row, game, world, tracks, objects):
    # M0, M1 and M2. Movement is sampled on the simulated clock, never wall time.
    actual = by_id(world["movements"])
    things = by_id(world["things"])
    seconds = world["seconds"]
    problems = []
    checked = []
    if row == "M0" and seconds != 0:
        problems.append(f"initial game clock {seconds} expected zero")
    if row == "M2" and report.args.fixture and seconds <= 2.0:  # Last fixture key, S5 play step 22.
        problems.append(f"game clock {seconds} expected past last key")
    for target, keys in tracks.items():
        if row == "M2" and not report.args.fixture and keys[-1]["time"] >= seconds:
            continue
        checked.append(target)
        if target not in actual or target not in objects or target not in things:
            problems.append(f"broken target {target}")
            continue
        movement = actual[target]
        authored = objects[target]["position"]
        if row == "M0":
            expected = authored
        elif row == "M1":
            expected = sample_track(keys, authored, seconds)
        else:
            expected = keys[-1]["position"]
        position = movement["position"]
        if not (near(position, expected) if row == "M1" else same(position, expected)):
            problems.append(f"{target} position={position} expected={expected}")
        collider = [f32(f32(x) + f32(delta)) for x, delta in zip(position, movement["offset"])]
        if not same(movement["collider"], collider):
            problems.append(f"{target} collider={movement['collider']} expected={collider}")
        if row != "M0":
            thing = things[target]
            center = center_of(collider, thing["size"])
            if issue := check_model(game, f"{thing['kind']} {target}", center):
                problems.append(issue)
    report.compare(row, problems, [], f"targets={checked} game clock={seconds} (measured under load), motion errors")


def advance(game, seconds):
    require(game, "run", {"seconds": seconds, "fast": True, "hold": True})


def start_round(game, seconds):
    # S5 play step 18 and tools/checkpoint.sh:42. This is simulated round time.
    require(game, "play", {"script": "key ENTER"})
    advance(game, seconds)
    values = require(game, "values")
    if values.get("round_seconds", 0) <= 1.0:
        require(game, "texts", label="texts")
        raise Setup("the round did not start")
    return values


def play_fixture(report, folder, program):
    terrain_path, timeline_path = folder / TERRAIN, folder / TIMELINE
    write(terrain_path, terrain_fixture())
    terrain = read(terrain_path)
    # S5 play steps 3, 8 and 20. Use a flat field only for a rejected terrain file.
    hill = 1.5
    try:
        game = report.start_game(folder, program)
    except EarlyExit as error:
        reason = next((line for line in error.log if "does not read" in line), None)
        if not reason:
            raise
        terrain_path.unlink()
        report.skip("T1 T2 T3 T5", reason)
        hill = 0.0
        game = report.start_game(folder, program)
    points, heights = grid_points(terrain, True)
    wa = require(game, "play_world", {"ground_at": points}, label="wa")
    if hill:
        check_ground(report, wa, terrain, points, heights)
    a, b, *_ = PLACES["starter"]
    k1, = add(game, a)
    k2, = add(game, b)
    _, items = rows(game)
    report.compare("T4a", positions(by_id(items), [k1, k2]), [[9, hill, 9], [-9, 0, 9]], "crate positions")
    timeline_path.parent.mkdir(exist_ok=True)
    write(timeline_path, timeline_fixture(k2))
    timeline = read(timeline_path)
    expected = len(timeline["keys"])
    deadline = time.monotonic() + WAIT_SECONDS
    while True:
        current = require(game, "play_world")
        if current["timeline_keys"] == expected or time.monotonic() >= deadline:
            break
        time.sleep(POLL_SECONDS)
    report.compare("L1", current["timeline_keys"], expected, "linked key count")
    level, items = rows(game)
    report.compare("U4", [level["can_undo"], sorted({k1, k2} - by_id(items).keys())], [True, []],
                   "undo available and missing crates")
    require(game, "level_save")
    time.sleep(SETTLE_SECONDS)
    w1 = require(game, "play_world", {"ground_at": points}, label="w1")
    check_scene(report, folder)
    stop_game(game)
    game = report.start_game(folder, program)
    w2 = require(game, "play_world", {"ground_at": points}, label="w2")
    fields = ("things", "terrain", "cues", "ground", "grounds")
    differences = [key for key in fields if not same(w1[key], w2[key])]
    if not same(bindings(w1), bindings(w2)):
        differences.append("movements")
    report.compare("C2", differences, [], "changed on reopen")
    objects = by_id(read(folder / "level.json")["objects"])
    tracks = check_timeline(report, timeline, w2)
    check_motion(report, "M0", game, w2, tracks, objects)
    check_things(report, game, w2, objects)
    # S5 play steps 18-22, two 1.5 s advances and the spawn at the grid origin.
    seconds = 1.5
    values = start_round(game, seconds)
    w3 = require(game, "play_world", {"ground_at": [[0, 0]]}, label="w3")
    check_motion(report, "M1", game, w3, tracks, objects)
    if hill:
        numbers = read(folder / "numbers.json")["numbers"]
        radius = next(n["value"] for n in numbers if n["name"] == "ball_radius")
        ground = w3["grounds"][0]["rules"]
        expected = [0, ground + radius, 0]
        player = values.get("player_position")
        report.row("T5", near(player, expected) and same(ground, hill),
                   f"player={player} ground={ground} expected={expected} ground={hill}")
    report.compare("L3", [values.get("timeline_events"), values.get("timeline_event")],
                   [1, "roundtrip_cue"], "event count and name")
    advance(game, seconds)
    w4 = require(game, "play_world", label="w4")
    check_motion(report, "M2", game, w4, tracks, objects)
    stop_game(game)


def play_saved(report, folder, program):
    game = report.start_game(folder, program)
    terrain_path, timeline_path = folder / TERRAIN, folder / TIMELINE
    points = []
    if terrain_path.is_file():
        report.path("terrain").write_bytes(terrain_path.read_bytes())
        terrain = read(report.path("terrain"))
        points, heights = grid_points(terrain, False)
    world = require(game, "play_world", {"ground_at": points}, label="w2")
    if terrain_path.is_file():
        check_ground(report, world, terrain, points, heights)
    else:
        report.skip("T1 T2 T3", "no terrain")
    objects = by_id(read(folder / "level.json")["objects"])
    check_things(report, game, world, objects)
    if timeline_path.is_file():
        timeline = read(timeline_path)
        tracks = check_timeline(report, timeline, world)
        check_motion(report, "M0", game, world, tracks, objects)
        # S5 person play step 4: two equal runs, at most half the run budget each.
        seconds = min(timeline["duration"], MAX_RUN_SECONDS) / 2
        start_round(game, seconds)
        w3 = require(game, "play_world", label="w3")
        check_motion(report, "M1", game, w3, tracks, objects)
        advance(game, seconds)
        w4 = require(game, "play_world", label="w4")
        check_motion(report, "M2", game, w4, tracks, objects)
    else:
        report.skip("L2 M0 M1 M2", "no timeline")
    check_scene(report, folder)
    stop_game(game)


def poll_state(editor, matches, seconds):
    deadline = time.monotonic() + seconds
    state = {}
    while time.monotonic() < deadline:
        state = require(editor, "state", timeout=max(POLL_SECONDS, deadline - time.monotonic()))
        if matches(state):
            break
        time.sleep(POLL_SECONDS)
    return state


def window(report, folder):
    proc = report.spawn([EDITOR, "--root", Path.cwd(), "--headless"])
    editor = Game(report, proc.pid, proc, editor=True).connect()
    try:
        for action in (dict(action="open", name="starter"), dict(action="start"), dict(action="show", name="level")):
            require(editor, "do", action)
        state = poll_state(editor, lambda s: (s.get("game") or {}).get("state") == "running", WAIT_SECONDS)
        info = state.get("game") or {}
        if info.get("state") != "running":
            raise Setup(f"start timed out: {info}, {state.get('problems') or state.get('notice')}")
    except Setup as error:
        report.skip("W1 W2 W3", " ".join(str(error).splitlines()))
        stop_game(editor)
        return
    if not info["is_own"] or not info["process"]:
        raise Setup("editor does not own a running Starter process")
    game = Game(report, info["process"]).connect()
    if Path(read(game.session)["working_folder"]).resolve() != folder.resolve():
        raise Setup("editor started a different project")
    try:
        # S5 window steps 4-7 use the first three fixtures and the edit mode move.
        a, b, c = [add(game, place)[0] for place in PLACES["starter"][:3]]
        require(editor, "do", dict(action="select", name=f"Crate {a}"))
        wait = 10  # no source, window selection polls
        state = poll_state(editor, lambda s: s["level_items"] == [a], wait)
        report.compare("W1", state["level_items"], [a], "window selection")
        ids = [c, a, b]
        require(game, "level_change", {"ids": ids, "move_by": [1, 0, 0]})
        time.sleep(SETTLE_SECONDS)
        report.compare("W2", require(editor, "state")["level_items"], [a], "window after outside change")
        history = []
        for action in ("undo", "redo"):
            require(editor, "do", {"action": action})
            state = poll_state(editor, lambda s: s["level_items"] == ids and s["level_item"] == b, wait)
            history.append([state["level_items"], state["level_item"]])
        report.compare("W3", history, [[ids, b], [ids, b]], "selection and active item after undo and redo")
    finally:
        stop_game(game, discard=True)
        stop_game(editor)
        # workbench/games.blood Game.launch redirects the child to this file.
        log = game.session.parent.parent / "logs" / f"starter-{info['number']}-{editor.pid}.txt"
        if log.is_file():
            game.log.write_bytes(log.read_bytes())


def saves():
    folder = Path.home() / "Library/Application Support/Starter/saves"
    entries = []
    if folder.exists():
        for path in sorted(folder.iterdir()):
            stat = path.stat()
            entries.append((path.name, stat.st_size, stat.st_mtime_ns))
    return entries


def execute(report):
    args = report.args
    folder, program = SAMPLES[args.sample]
    if args.mode == "window" and not EDITOR.is_file():
        raise Setup(f"missing program {EDITOR}")
    fixture = args.mode == "play" and args.fixture
    backup = Backup(folder) if args.mode != "play" or fixture else None
    before = saves() if fixture else None
    try:
        if args.mode == "window":
            window(report, folder)
        elif args.mode == "edit":
            edit(report, folder, program)
        elif fixture:
            play_fixture(report, folder, program)
        else:
            play_saved(report, folder, program)
    finally:
        report.finish(backup)
        if fixture:
            after = saves()
            report.row("USER", before == after, f"save listing={after!r} expected={before!r}")


def main():
    args = arguments()
    args.out.mkdir(parents=True, exist_ok=True)
    with (args.out / f"{args.name}.txt").open("w") as stream:
        report = Report(args, stream)
        try:
            execute(report)
        except (Setup, OSError, subprocess.SubprocessError, ValueError, KeyError, IndexError, TypeError, StopIteration) as error:
            report.line(f"SETUP {error or type(error).__name__}")
            return 2
        if report.failed:
            report.line(f"FAIL {report.failed} of {report.count} rows")
            return 1
        report.line(f"PASS all {report.count} rows, {report.skipped} skipped")
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
