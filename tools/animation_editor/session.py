"""Starts an editor without a window, talks to it over its socket, and gives it a library of clips to work on."""
import contextlib
import fcntl
import itertools
import json
import os
from pathlib import Path
import shutil
import signal
import socket
import subprocess
import time

ROOT = Path(__file__).resolve().parents[2]
SESSIONS = Path.home() / "Library/Caches/hemoglobine/editors"  # harness/session.blood
FIXTURE = "plan28_"
START_SECONDS = 60.0  # no source, the Mac is shared with compilers
ANSWER_SECONDS = 180.0  # no source, a busy Mac has let an editor wait longer than a minute
POLL_SECONDS = 0.05  # no source
# What the staged library takes from the engine as it is. The editor writes only below `animation` and `clip_corrections`.
SHARED = ("bodies", "clothes", "gestures.json", "props", "skeletons")
SHARED_MOTION = ("arm_poses.json", "style.json", "humanoid.masks.json", "humanoid.states.json", "compendium.json", "compendium/human.json", "dog/style.json", "deer/style.json", "deer/compendium/walk_f.json")
# One clip for two people, for the actions that show the second one.
PAIR = ("carry", "carried")
STAGE_MARK = ".plan28_stage"


def is_drawn(state):
    """Whether the body on the stage has the pose of the chosen key and time. A pull and a turn begin from that pose, and on a busy machine the
    editor answers before it has it. A clip with an error or with goals that wait for a solve never gets there."""
    return bool(state.get("preview_ready") or state.get("error") or state.get("goals_changed") or state.get("problem") or not state.get("clip"))


class Refused(Exception):
    """The editor answered with a sentence and did nothing."""


class Broken(Exception):
    """The row cannot be judged: the editor ended, did not answer or never became ready."""


def alive(pid):
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


@contextlib.contextmanager
def locked(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a+") as stream:
        fcntl.flock(stream, fcntl.LOCK_EX)
        yield


# Samples without a library. An editor solves every clip of its library again when a file changes, so editors that run at the same time get one each.
HOSTS = ("hello", "crates", "tunes")


class Stage:
    """The sample `hello` has no clips of its own, and the editor changes only a library that belongs to the project.
    So the sample gets copies of the rig, the props and the style of the engine and an empty folder for clips, all of it
    outside of git. Links would do, but the compiler refuses a package with a link in it. Groups that run at the same time
    share the copy, and the last one takes it away."""

    def __init__(self, root, project="hello"):
        self.root = Path(root)
        self.assets = self.root / "samples" / project / "assets"
        self.engine = self.root / "assets"
        self.users = self.assets / STAGE_MARK
        self.lock = self.root / "out/plan-28/stage.lock"

    def owners(self):
        found = []
        for path in self.users.glob("*") if self.users.is_dir() else []:
            if path.name.isdigit() and alive(int(path.name)):
                found.append(path)
            else:
                path.unlink(missing_ok=True)
        return found

    def take(self):
        with locked(self.lock):
            if self.users.is_dir() and not self.owners():
                self.clear()  # a run that was killed has left its library behind
            if not self.users.is_dir():
                foreign = [name for name in (*SHARED, "animation", "animation_pairs.json", "clip_corrections") if (self.assets / name).exists()]
                if foreign:
                    raise Broken(f"{self.assets} already holds {', '.join(foreign)}, which this program did not make")
                self.users.mkdir(parents=True)
                for name in SHARED:
                    copy(self.engine / name, self.assets / name)
                for folder in ("clips", "built", "compendium", "dog/clips", "dog/built", "deer/clips", "deer/built", "deer/compendium"):
                    (self.assets / "animation" / folder).mkdir(parents=True)
                shared = [*SHARED_MOTION, *(f"compendium/{name}.json" for name in PAIR), *(f"built/{name}{end}" for name in PAIR for end in (".clip", ".sources"))]
                for name in shared:
                    copy(self.engine / "animation" / name, self.assets / "animation" / name)
                pairs = json.loads((self.engine / "animation_pairs.json").read_text())["pairs"]
                (self.assets / "animation_pairs.json").write_text(json.dumps({"pairs": [row for row in pairs if row["clip"] == PAIR[0]]}))
            (self.users / str(os.getpid())).touch()

    def leave(self):
        with locked(self.lock):
            if not self.users.is_dir():
                return
            (self.users / str(os.getpid())).unlink(missing_ok=True)
            if not self.owners():
                self.clear()

    def clear(self):
        for name in (*SHARED, "animation", "animation_pairs.json", "clip_corrections"):
            path = self.assets / name
            if path.is_dir() and not path.is_symlink():
                remove_tree(path)
            else:
                path.unlink(missing_ok=True)
        shutil.rmtree(self.users)
        with contextlib.suppress(OSError):
            self.assets.rmdir()  # only a sample without a folder of assets is left with an empty one


def copy(source, target):
    """A clone where the disk can make one, so that it costs nothing."""
    subprocess.run(["cp", "-Rc", source, target], check=True)


def remove_tree(folder):
    """Links are taken away as links, so nothing that they point to is touched."""
    for path in folder.iterdir():
        if path.is_symlink() or not path.is_dir():
            path.unlink()
        else:
            remove_tree(path)
    folder.rmdir()


class Editor:
    requests = itertools.count(1)

    def __init__(self, program, root, out, engine=None, project="hello", name="editor"):
        self.program, self.root, self.out = Path(program), Path(root), Path(out)
        self.engine = Path(engine or ROOT)
        self.project, self.name = project, name
        self.child = None
        self.log = None
        self.connection = None
        self.stream = None
        self.steps = 0

    def start(self):
        self.out.mkdir(parents=True, exist_ok=True)
        if not self.program.is_file():
            raise Broken(f"there is no editor at {self.program}. Build it with tools/editor.sh --build")
        self.log = (self.out / f"{self.name}.log").open("ab")
        environment = dict(os.environ, HEMOGLOBINE_EDITOR_ENGINE=str(self.engine), HEMOGLOBINE_STARTER=str(os.getpid()))
        environment.setdefault("BLOOD", str(Path.home() / ".blood/bin/blood"))
        environment["SLANGC"] = str(Path(__file__).resolve().parent / "patient_slangc.py")
        command = [str(self.program), "--root", str(self.root), "--headless"]
        if self.project:
            command += ["--open", self.project]
        self.child = subprocess.Popen(command, cwd=self.root, env=environment, stdout=self.log, stderr=self.log, stdin=subprocess.DEVNULL, start_new_session=True)
        path = SESSIONS / f"{self.child.pid}.json"
        end = time.monotonic() + START_SECONDS
        while time.monotonic() < end:
            if self.child.poll() is not None:
                raise Broken(f"the editor ended with code {self.child.returncode}. See {self.log.name}")
            with contextlib.suppress(OSError, ValueError, KeyError):
                self.connect(json.loads(path.read_text())["socket"])
                return self
            time.sleep(POLL_SECONDS)
        raise Broken(f"the editor wrote no session file in {START_SECONDS:.0f} s")

    def connect(self, address):
        client = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        client.settimeout(ANSWER_SECONDS)
        try:
            client.connect(address)
        except OSError:
            client.close()
            raise
        self.address = address
        self.connection, self.stream = client, client.makefile("rb")

    def ask(self, command, **arguments):
        if self.connection is None:
            raise Broken("no editor runs")
        ticket = next(Editor.requests)
        line = json.dumps(dict(id=ticket, command=command, arguments=arguments))
        try:
            self.connection.sendall((line + "\n").encode())
            for answer in self.stream:
                reply = json.loads(answer)
                if "event" in reply or reply.get("id") != ticket:
                    continue
                if "error" in reply:
                    raise Refused(str(reply["error"]))
                return reply["result"]
        except (OSError, ValueError) as problem:
            raise Broken(f"the editor did not answer {command} {arguments}: {problem}") from problem
        raise Broken(f"the editor closed its socket during {command} {arguments}. See {self.log.name}")

    def state(self):
        return self.ask("state")

    def animation(self):
        return self.ask("state").get("animation") or {}

    def do(self, action, name="", text=""):
        """The state of the animation after one action. A refusal is an exception with its sentence."""
        self.steps += 1
        return self.ask("do", action=action, name=name, text=text).get("animation") or {}

    def refusal(self, action, name="", text=""):
        """The sentence of a refusal, or nothing when the editor did it."""
        try:
            self.do(action, name, text)
        except Refused as problem:
            return str(problem)
        return ""

    def wait(self, accepts, what, seconds=60.0):
        """The first state of the animation that `accepts` takes."""
        end = time.monotonic() + seconds
        while True:
            state = self.animation()
            if accepts(state):
                return state
            if time.monotonic() > end:
                shown = {key: state.get(key) for key in ("clip", "kind", "status", "error", "problem", "issues", "chosen_keyframe", "preview_ready")}
                raise Broken(f"no {what} in {seconds:.0f} s, the state is {shown}")
            time.sleep(POLL_SECONDS)

    def open_animation(self, body="", seconds=60.0):
        self.do("show", "animation")
        state = self.wait(lambda s: s.get("kind") not in ("", None, "reading"), "library of clips", seconds)
        if state["kind"] == "error":
            raise Broken(f"the library does not load: {state['problem']}")
        if body and state.get("creature") != body:
            self.do("animation", f"body/{body}")
            state = self.wait(lambda s: s.get("creature") == body and s.get("kind") not in ("", None, "reading"), f"body {body}", seconds)
        return state

    def warm(self, body="", tries=12):
        """Opens the Animation tab with a drawn body. A busy machine can make the compiler of the shaders late, and an editor
        asks only once for each shader, so a new one takes its place and finds what is compiled by then."""
        for _ in range(tries):
            self.open_animation(body)
            state = self.wait(lambda s: s.get("body") or "shader" in (s.get("problem") or ""), "picture of the body", 120.0)
            if "shader" not in (state.get("problem") or ""):
                return state
            self.quit()
            self.start()
        raise Broken(f"the shaders do not compile: {state['problem']}")

    def look(self, file, area=(), pixels=4000):
        self.ask("look", file=str(file), area=list(area), pixels=pixels)
        return Path(file)

    def cpu_seconds(self):
        """What the editor has worked so far, all its threads together. On a busy Mac this says more than the clock."""
        text = subprocess.run(["ps", "-o", "time=", "-p", str(self.child.pid)], capture_output=True, text=True).stdout.strip()
        total = 0.0
        for part in text.replace("-", ":").split(":"):
            total = total * 60 + float(part or 0)
        return total

    def quit(self):
        """Ends the editor by its own command, and else by the id of the process that this program started."""
        if self.child is None:
            return
        # With a file that could not be written the first `quit` answers with a refusal, on purpose. The second one ends the editor all the same.
        for _ in range(2):
            with contextlib.suppress(Exception):
                self.ask("quit")
        for stop in (None, signal.SIGTERM, signal.SIGKILL):
            if stop is not None and self.child.poll() is None:
                self.child.send_signal(stop)
            with contextlib.suppress(subprocess.TimeoutExpired):
                self.child.wait(timeout=15)  # no source
                break
        if self.connection:
            self.stream.close()
            self.connection.close()
            self.connection = None
        self.log.close()
        self.child = None

    def __enter__(self):
        return self.start()

    def __exit__(self, *_):
        self.quit()
