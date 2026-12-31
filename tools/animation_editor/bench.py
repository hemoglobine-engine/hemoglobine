"""What every row works with: one editor, a rig in Python, clips that belong to this run and nothing else, and one line per row."""
import contextlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import time
import traceback

from . import plant, shapes
from .replay import Replay
from .rig import Clip, Skeleton
from .session import ROOT, Broken, FIXTURE, Refused, Stage, is_drawn

HUMAN = "humanoid"
SLOW = 30.0  # seconds on the clock from which a wait is told, as the coordinator asked
CHANGES = ("add", "joint", "value", "targets", "move", "turn", "undo", "redo", "key")
INDEPENDENT, GATE, MIXED, EDITOR = "independent", "engine gate", "independent and engine gate", "state and files"
ROWS = {}


def row(name, group, judged, parts=1):
    """`judged` says who found the answer: Python alone, the gate of the engine alone, both, or the state and the files that the editor gives."""
    def keep(function):
        ROWS[name] = dict(name=name, group=group, judged=judged, parts=parts, run=function)
        return function
    return keep


class Wrong(Exception):
    """The row was measured and is not as the plan wants it."""


class Bench:
    def __init__(self, editor, options, group, part=(1, 1)):
        self.editor, self.options, self.group, self.part = editor, options, group, part
        self.root, self.out = Path(options.root), Path(options.out)
        self.is_dwar = options.project == "dwar"
        self.assets = self.root / "assets" if self.is_dwar else self.root / "samples" / options.host / "assets"
        self.stage = None if self.is_dwar else Stage(self.root, options.host)
        self.cache = ROOT / "out/plan-28/cache"
        self.names, self.made = [], []
        self.notes, self.last_change = [], ""
        self._rigs = {}

    # Files

    def open(self):
        if self.stage:
            self.stage.take()
        for folder in ("clips", "built"):
            path = self.assets / "animation" / folder
            if not path.exists():
                path.mkdir(parents=True)
                self.made.append(path)

    def close(self):
        """Takes every fixture away, also after an error: first the editor ends, so that nothing writes a file again."""
        self.editor.quit()
        for path in self.fixtures():
            path.unlink(missing_ok=True)
        for path in reversed(self.made):
            with contextlib.suppress(OSError):
                path.rmdir()
        if self.stage:
            self.stage.leave()

    def fixtures(self):
        prefix = f"{FIXTURE}{self.group}_{self.part[0]}_"
        folders = [self.assets / "clip_corrections"]
        if (self.assets / "animation").is_dir():
            folders += [self.assets / "animation" / name for name in ("clips", "built", "compendium", "lessons")]
            folders += [path / name for path in (self.assets / "animation").iterdir() if path.is_dir() and not path.is_symlink() for name in ("clips", "built", "lessons")]
        return [path for folder in folders if folder.is_dir() for path in folder.glob(prefix + "*")]

    def rig(self, body=HUMAN):
        if body not in self._rigs:
            rig = Skeleton(self.assets / "skeletons" / f"{body}.json")
            if body == HUMAN:
                table = self.options.capsules or (None if self.is_dwar else shapes.table_of(rig.path, self.cache, self.options.studio or ROOT / "samples/studio/out/studio"))
                shapes.load(rig, table)
            self._rigs[body] = rig
        return self._rigs[body]

    def has_shapes(self):
        return bool(self.rig().capsules)

    def path(self, name, body=HUMAN):
        folder = "animation" if body == HUMAN else f"animation/{body}"
        return self.assets / folder / "clips" / f"{name}.json"

    def built(self, name, body=HUMAN):
        folder = "animation" if body == HUMAN else f"animation/{body}"
        return self.assets / folder / "built" / f"{name}.clip"

    # Clips

    def settle(self, work=60.0, stands=2):
        """The state when nothing works on the clip, nothing waits to be written, and two reads agree.

        On a busy Mac the editor gets a tenth of a core, so the clock says little. It fails after `work` seconds of its own work."""
        used, before, same, looked = self.editor.cpu_seconds(), None, 0, time.monotonic()
        begin = looked
        while True:
            state = self.editor.animation()
            gait = state.get("gait") or {}
            busy = state.get("status") in ("Checking", "Reading") or state.get("kind") in ("reading", "") or bool(gait.get("is_solving")) or bool(state.get("unsaved")) or not is_drawn(state)
            keys = ["clip", "status", "undo_steps", "redo_steps", "faults", "issues", "error"] + ([] if state.get("is_playing") else ["seconds", "chosen_keyframe", "joint"])
            now = json.dumps([state.get(key) for key in keys])
            same = same + 1 if not busy and now == before else 0
            if same >= stands - 1 and not busy:
                if time.monotonic() - begin > SLOW:
                    self.note(self.slow_solve(state, time.monotonic() - begin, used))
                return state
            if time.monotonic() > looked + 2.0:
                looked = time.monotonic()
                if self.editor.cpu_seconds() - used > work:
                    self.note(self.slow_solve(state, time.monotonic() - begin, used))
                    raise Broken(f"the editor did not settle in {work:.0f} s of work: status {state.get('status')}, unsaved {state.get('unsaved')}, error {state.get('error')}")
            before = now
            time.sleep(0.06)

    def slow_solve(self, state, seconds, used):
        """What a long wait was for. Seconds of work far below those of the clock say that the Mac was busy, and near them that the solver was slow."""
        pulled = f", {state['selected']} went {[round(x, 3) for x in state['applied']]}, blocked by '{state['blocked_by']}'" if state.get("applied") else ""
        return f"SLOW: {state.get('clip')} with {state.get('keyframes')} keys, {state.get('duration')} s, needed {seconds:.0f} s on the clock and {self.editor.cpu_seconds() - used:.1f} s of work under load {os.getloadavg()[0]:.0f}, now {state.get('status')}. Last change: {self.last_change or 'the file'}{pulled}"

    def add(self, tag, key=2, body=HUMAN, extend=0):
        name = f"{FIXTURE}{self.group}_{self.part[0]}_{tag}"
        if self.editor.animation().get("creature") != body:
            self.editor.open_animation(body)
        self.editor.do("animation_add", name)
        self.names.append(name)
        self.settle()
        for _ in range(extend):
            self.editor.do("animation_key", name, str(key))
            self.editor.do("animation_key", name, "extend")
        if key:
            self.key(name, key)
        return name

    def key(self, name, number):
        self.editor.do("animation_key", name, str(number))
        return self.settle()

    def bytes(self, name, body=HUMAN):
        self.settle()
        return self.path(name, body).read_bytes()

    def source(self, name, body=HUMAN):
        return json.loads(self.bytes(name, body))

    def rewrite(self, name, change):
        """Another program changes the file: the driver, for fields that no action writes. The editor reads it again by itself."""
        self.settle()
        before = self.editor.animation()["undo_steps"]
        data = json.loads(self.path(name).read_text())
        old = json.dumps(data)
        change(data)
        if json.dumps(data) == old:
            return  # an action before has changed nothing, and the editor makes no step of a file with the same source
        part = self.path(name).with_suffix(".part")
        part.write_text(json.dumps(data) + "\n")
        part.replace(self.path(name))
        self.editor.wait(lambda s: s["undo_steps"] > before, f"reading of {name}.json after another program changed it", 20.0)

    def do(self, action, name="", text=""):
        if action.removeprefix("animation_") in CHANGES:
            self.last_change = f"{action} {text}".strip()
        return self.editor.do(action, name, text)

    def select(self, name, joint, handle="", space=""):
        self.do("animation_select", name, joint)
        if handle:
            self.do("animation_handle", name, handle)
        if space:
            self.do("animation_space", name, space)
        return self.settle()

    def turn(self, name, text):
        """The state after the turn has settled, with what the reply itself said about the amount and the block."""
        reply = self.do("animation_turn", name, text)
        return dict(self.settle(), applied=reply["applied"], blocked_by=reply["blocked_by"], blocked_reason=reply["blocked_reason"])

    def move(self, name, text):
        reply = self.do("animation_move", name, text)
        return dict(self.settle(), applied=reply["applied"], blocked_by=reply["blocked_by"], blocked_reason=reply["blocked_reason"])

    def undo(self, name, steps=1):
        for _ in range(steps):
            self.do("animation_undo", name)
        return self.settle()

    def solved(self, name, body=HUMAN):
        """The clip as the game gets it, from the file that the editor writes for it."""
        if self.editor.animation()["clip"] != name:
            self.do("animation", name)
        state = self.settle()
        path = self.built(name, body)
        # The file of an earlier version stays in the folder, so only a clip that is solved as it stands now has a file that counts.
        if state["kind"] != "joints" and state["status"] not in ("Solved", "Approved") or state["faults"]:
            raise Broken(f"no solved clip of {name}: status {state['status']}, {(state['issues'] or [f['text'] for f in state['faults']] or [state['error']])[:3]}")
        if state["waits_for_game"] or not path.exists():
            if not state["can_publish"]:
                raise Broken(f"{name} is {state['status']} and cannot be given to the game: {state['message'] or state['problem'] or 'without a word'}")
            self.do("animation_publish", name)
            state = self.settle()
        if state["waits_for_game"] or not path.exists():
            raise Broken(f"{name} has no file for the game after animation_publish: {state['message']}")
        return Clip(path)

    def replay(self, name, body=HUMAN):
        return Replay(self.rig(body), self.solved(name, body))

    def judge(self, clip, tag, folder=None):
        """Writes a clip file that no source stands behind, lets the editor read it, and gives what its gates say."""
        name = f"{FIXTURE}{self.group}_{self.part[0]}_{tag}"
        plant.write(clip, folder or self.assets / "animation/built", name)
        self.editor.wait(lambda s: name in s["clip_names"], f"clip {name} in the list", 20.0)
        self.do("animation", name)
        self.settle()
        self.do("animation_check", name)
        state = self.settle()
        return state

    def export(self, name, kind="motion"):
        file = (self.out / f"{name}.{kind}.json").resolve()
        file.unlink(missing_ok=True)
        self.do("animation_export", name, f"{kind}={file}")
        end = time.monotonic() + 30.0
        while not file.exists():
            if time.monotonic() > end:
                raise Broken(f"animation_export wrote no {file}")
            time.sleep(0.1)
        return file

    def note(self, text):
        self.notes.append(text)

    def mine(self, things):
        """The share of a list that this part of the row takes."""
        things = list(things)
        return things[self.part[0] - 1::self.part[1]]


def value_of(state, axis):
    joint = state.get("joint") or {}
    for own in joint.get("axes", []):
        if own["axis"] == axis:
            return own["value"]
    raise Wrong(f"state.joint of {joint.get('name')} has no axis {axis}")


def fault_named(faults, kind, names, time_at=None, slack=0.02):
    """The first fault of exactly this kind that names everything wanted. Its sentence does not count: a limit of `hand_l.twist` speaks of a twist too."""
    for own in faults:
        said = " ".join(str(own.get(key, "")) for key in ("what", "with", "unit"))
        if own["kind"] == kind and all(name in said for name in names) and (time_at is None or own["from"] - slack <= time_at <= own["to"] + slack):
            return own
    return None


def brief(faults, count=4):
    return "; ".join(f"{f['kind']} {f['what']}{' with ' + f['with'] if f.get('with') else ''} {f['value']:.4g}/{f['limit']:.4g} at {f['time']:.3f} s" for f in faults[:count]) or "none"


def python(command, folder, log, seconds=60.0):
    done = subprocess.run([sys.executable, *map(str, command)], cwd=folder, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=seconds)
    Path(log).write_text(done.stdout)
    return done.returncode, done.stdout


def near(a, b, slack):
    # The state holds numbers of 32 bits: 27.9 comes as 27.8999996, and that lies 0.1 from 28 as the row allows.
    return abs(a - b) <= slack + 1e-4


def degrees_between(a, b):
    """The angle between two turns, in degrees."""
    d = abs(sum(x * y for x, y in zip(a, b)))
    return math.degrees(2.0 * math.acos(min(d, 1.0)))


def run_row(bench, name, told):
    """Runs one row. A row that breaks is a FAIL with its reason, and never a skip."""
    own, start = ROWS[name], time.monotonic()
    bench.notes = []
    try:
        got, wanted = own["run"](bench)
        # A row that ends in a look at a picture never passes by itself.
        verdict = "PICTURE" if own["judged"] == "PICTURE" else "PASS"
    except Wrong as problem:
        verdict, got, wanted = "FAIL", str(problem), ""
    except (Broken, Refused) as problem:
        verdict, got, wanted = "FAIL", f"cannot be judged: {problem}", ""
    except (KeyError, IndexError, TypeError, ValueError, OSError, subprocess.SubprocessError) as problem:
        place = traceback.extract_tb(problem.__traceback__)[-1]
        verdict, got, wanted = "FAIL", f"cannot be judged: {type(problem).__name__} {problem} at {Path(place.filename).name}:{place.lineno}", ""
        (bench.out / f"{bench.group}_{bench.part[0]}_{name}.trace.txt").write_text(traceback.format_exc())
    result = dict(row=name, verdict=verdict, got=got, wanted=wanted, judged=own["judged"], part=list(bench.part), group=bench.group, seconds=round(time.monotonic() - start, 1), notes=bench.notes)
    told(result)
    with contextlib.suppress(Broken, Refused):
        (bench.out / f"{bench.group}_{bench.part[0]}_{name}.state.json").write_text(json.dumps(bench.editor.animation(), indent=1))
    return result
