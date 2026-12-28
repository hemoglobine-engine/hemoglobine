#!/usr/bin/env python3
"""Count distinct presented frames of Room, Forest and Mountains on a Mac display. Only a person starts session and run."""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import math
import os
import select
import shutil
import signal
import socket
import statistics
import subprocess
import sys
import time
import traceback
import xml.etree.ElementTree as ET
from pathlib import Path

REQUIRED_FRAMES = 3600  # docs/mac-engine/checklist.md:33
WINDOW_SECONDS = 60  # docs/mac-engine/checklist.md:33
WARMUP_SECONDS = 10  # docs/mac-engine/checklist.md:33
FRAME_BUDGET_US = 16667  # 1 s / 60, docs/mac-engine/checklist.md:33
SLOW_FRAME_US = 33300  # docs/mac-engine/checklist.md:34
AIM_P95_MS = 16.7  # docs/mac-engine/checklist.md:34
AIM_P99_MS = 33.3  # docs/mac-engine/checklist.md:34
PROFILE_SECONDS = 1  # docs/harness.md:140
QUALITY_HIGH_INDEX = 3  # samples/room/menu.blood:7
MIN_REFRESH_HZ = 60  # docs/mac-engine/checklist.md:33
TRACE_LEAD_SECONDS = 30  # no source: time for xctrace to start; at least WARMUP_SECONDS
TRACE_LIMIT_SECONDS = 100  # no source: TRACE_LEAD_SECONDS + WINDOW_SECONDS + 10
ROUTE_SECONDS = 120  # no source: longer than TRACE_LIMIT_SECONDS - TRACE_LEAD_SECONDS
START_TIMEOUT_SECONDS = 180  # no source: wait for the session file
FULL_DISPLAY_TRIES = 60  # no source: wait for the full-screen transition
ANSWER_TIMEOUT_SECONDS = 20  # no source: wait for one harness answer
MAX_INVALID_ATTEMPTS = 3  # no source: bound on repeated invalid attempts
TEMPLATE = "Metal System Trace"  # docs/mac-engine/capture.md:46
SCHEMA = "displayed-surfaces-interval"  # Instruments GPU package, schemas.xml
ROOT = Path(__file__).resolve().parents[1]  # tools/profile_workers.py:12
SESSIONS = Path.home() / "Library/Caches/hemoglobine/sessions"  # modules/app/harness/session.blood:12
ROOM_SETTINGS = Path.home() / "Library/Application Support/Hemoglobine Room/settings.json"  # samples/room/main.blood:40, samples/room/main.blood:93
PASSES = ["diagnostic", "acceptance"]  # this plan

SET_ENV = {  # docs/mac-engine/capture.md:13-16
    "HEMOGLOBINE_GRAPHICS": "metal",
    "HEMOGLOBINE_HARNESS": "window",
    "HEMOGLOBINE_QUALITY": "high",
    "HEMOGLOBINE_FULL_DISPLAY": "1",
}
REMOVED_ENV = [  # docs/mac-engine/capture.md:27, docs/mac-engine/capture.md:36, modules/app/application/outdoor_cells.blood:160, modules/app/application/harness_link.blood:89
    "BLOOD_THREADS", "HEMOGLOBINE_GPU_OCCLUSION", "HEMOGLOBINE_PICTURE",
    "ROOM", "HEMOGLOBINE_STREAM_CELLS", "HEMOGLOBINE_STARTER",
]
ROOM_PERIOD = "keys W 5; keys S 5; keys W 5; keys S 5; key F"  # no source: 20 s, walks and toggles the lamp
FOREST_PERIOD = "keys W 15 run; keys S 15 run"  # no source: 30 s, about 59 m out at 4.0 m/s and back
MOUNTAINS_PERIOD = "keys W 5; keys S 5"  # no source: 10 s, about 810 m out at 162 m/s and back
SCENES = {
    "room": {
        "entry": "room.main", "folder": "samples/room",
        "flags": ["--bounce", "--reflections"],  # docs/mac-engine/checklist.md:43
        "route": "; ".join([ROOM_PERIOD] * 6),  # ROUTE_SECONDS / 20 s
        "values": ["reflection_faces", "reflection_refreshes", "reflection_last_ns", "reflection_failed"],
    },
    "forest": {
        "entry": "forest.main", "folder": "samples/forest",
        "flags": ["--dense", "--materials", "--waves", "--fog", "--particles", "--props"],  # docs/mac-engine/checklist.md:44
        "route": "; ".join([FOREST_PERIOD] * 4),  # ROUTE_SECONDS / 30 s
        "values": ["prop_stream", "prop_stream_peaks", "route_stream", "terrain_stream", "canopy_stream"],
    },
    "mountains": {
        "entry": "mountains.main", "folder": "samples/mountains",
        "flags": ["--trees", "--materials", "--waves", "--fog", "--props"],  # docs/mac-engine/checklist.md:45
        "route": "; ".join([MOUNTAINS_PERIOD] * 12),  # ROUTE_SECONDS / 10 s
        "values": ["prop_stream", "prop_stream_peaks", "route_stream", "terrain_stream", "canopy_stream"],
    },
}


def error(message: str) -> None:
    print(f"frame_rate_capture.py: error: {message}", file=sys.stderr)
    raise SystemExit(2)


def output(*words: str) -> str:
    return subprocess.check_output(words, cwd=ROOT, text=True)


def read(path: Path):
    return json.loads(path.read_text())


def write(path: Path, value) -> None:
    path.write_text(json.dumps(value, indent=2) + "\n")


def blood() -> str:
    return os.getenv("BLOOD") or shutil.which("blood") or str(Path.home() / ".blood/bin/blood")


def head() -> str:
    return output("git", "rev-parse", "HEAD").strip()


def evidence() -> Path:
    root = ROOT / "out/frame-rate"
    latest = root / "latest.txt"
    if not latest.exists():
        error("no build yet; Codex runs the build subcommand first")
    return root / latest.read_text().strip()


def build_revision() -> str:
    return (evidence() / "build.txt").read_text().splitlines()[0].split()[1]


def engine_paths() -> str:
    return output("git", "status", "--porcelain", "--untracked-files=no", "--",
                  "modules", "shaders", "samples", "assets")


def source_changes() -> str:
    changes = engine_paths()
    if (ROOT / "out/frame-rate/latest.txt").exists():
        changes += output("git", "diff", "--name-only", build_revision(), "HEAD", "--",
                          "modules", "shaders", "samples", "assets")
    return changes


def live_sessions() -> list[int]:
    live = []
    for path in SESSIONS.glob("*.json"):
        try:
            pid = int(read(path)["process"])
            if pid > 0:
                os.kill(pid, 0)
                live.append(pid)
        except (OSError, ValueError, KeyError, TypeError):
            continue
    return sorted(live)


def frontmost_pid() -> int | None:
    front = output("/usr/bin/lsappinfo", "front").strip()
    info = output("/usr/bin/lsappinfo", "info", "-only", "pid", front)
    # lsappinfo prints either "pid" or a bare pid at the start of a field.
    # Match (?:^|\s)(?:"pid"|pid)\s*=\s*([0-9]+) without an extra import.
    fields = " " + " ".join(info.replace('"pid"', "pid").split())
    for part in fields.split(" pid")[1:]:
        tail = part.lstrip()
        if tail.startswith("="):
            value = tail[1:].lstrip()
            digits = value[:len(value) - len(value.lstrip("0123456789"))]
            if digits:
                return int(digits)
    return None


def percentile(values: list[float], p: float) -> float:
    return sorted(values)[max(math.ceil(p / 100 * len(values)) - 1, 0)]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def confirm_person(what: str) -> None:
    if not sys.stdin.isatty():
        error("only Alex starts this, in a terminal (docs/roadmap.md:9)")
    print(what)
    print("Type start and press Return.")
    if sys.stdin.readline().strip() != "start":
        raise SystemExit(2)


class HarnessError(Exception):
    pass


class Harness:
    def __init__(self, pid: int, timeout: float) -> None:
        path = SESSIONS / f"{pid}.json"
        deadline = time.monotonic() + timeout
        while True:
            try:
                address = read(path)["socket"]
                break
            except (FileNotFoundError, json.JSONDecodeError):
                if time.monotonic() >= deadline:
                    raise HarnessError(f"timeout waiting for {path}")
                time.sleep(0.2)  # Plan 07 §2.4, session polling interval
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        try:
            self.sock.connect(address)
        except OSError:
            self.sock.close()
            raise
        self.next_id = 0
        self.buffer = bytearray()
        self.answers = {}

    def send(self, command: str, arguments: dict) -> int:
        self.next_id += 1
        line = json.dumps({"id": self.next_id, "command": command, "arguments": arguments})
        self.sock.sendall((line + "\n").encode())
        return self.next_id

    def receive(self, timeout: float) -> bool:
        if not select.select([self.sock], [], [], timeout)[0]:
            return False
        chunk = self.sock.recv(self.sock.getsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF))
        if not chunk:
            raise HarnessError("harness closed the connection")
        self.buffer.extend(chunk)
        while b"\n" in self.buffer:
            line, _, self.buffer = self.buffer.partition(b"\n")
            reply = json.loads(line)
            if "event" not in reply:
                self.answers[reply["id"]] = reply
        return True

    def answered(self, request: int) -> bool:
        while self.receive(0):
            pass
        return request in self.answers

    def wait(self, request: int, timeout: float) -> object:
        deadline = time.monotonic() + timeout
        while request not in self.answers:
            left = deadline - time.monotonic()
            if left <= 0 or not self.receive(left):
                raise HarnessError(f"timeout waiting for request {request}")
        reply = self.answers.pop(request)
        if "error" in reply:
            raise HarnessError(reply["error"])
        return reply["result"]

    def ask(self, command: str, arguments: dict, timeout: float = ANSWER_TIMEOUT_SECONDS) -> object:
        return self.wait(self.send(command, arguments), timeout)

    def close(self) -> None:
        self.sock.close()


def pixels(render: dict, prefix: str) -> str:
    return f"{render[prefix + '_w']}x{render[prefix + '_h']}"


def frame_problems(frame: dict) -> list[str]:
    problems = []
    if frame.get("had_look"):
        problems.append("inspection camera")
    if frame.get("window") is None:
        problems.append("no window record")
    render = frame.get("render")
    if render is None:
        return problems + ["no render sample"]
    if render["fullscreen"] is not True:
        problems.append("not full screen")
    scene, drawable, display = (pixels(render, p) for p in ("scene", "drawable", "display"))
    if scene != drawable:
        problems.append(f"scene {scene} differs from drawable {drawable}")
    if render["drawable_w"] != render["display_w"] or render["drawable_h"] > render["display_h"]:
        problems.append(f"drawable {drawable} does not fit display {display}")
    if render["rate_reduction"] != 0:
        problems.append(f"frame limiter {render['rate_reduction']}")
    if render["pool_width"] < 2:  # Plan 07 V6, adaptive scheduling
        problems.append(f"pool width {render['pool_width']}")
    if render["refresh_hz"] < MIN_REFRESH_HZ:
        problems.append(f"refresh {render['refresh_hz']} Hz")
    return problems


def lane(row: dict) -> str:
    value = row["lane"]
    return value if isinstance(value, str) else next(iter(value))


def row_us(frame: dict, wanted_lane: str, name: str) -> int:
    return sum(r["us"] for r in frame["rows"] if lane(r) == wanted_lane and r["name"] == name)


def start_game(scene: str, folder: Path) -> subprocess.Popen:
    env = os.environ.copy()
    for key in REMOVED_ENV:
        env.pop(key, None)
    env.update(SET_ENV)
    argv = [str(evidence() / "bin" / scene)] + SCENES[scene]["flags"]
    cwd = ROOT / SCENES[scene]["folder"]
    write(folder / "environment.json",
          {"set": SET_ENV, "removed": REMOVED_ENV, "argv": argv, "cwd": str(cwd)})
    with (folder / "game.log").open("w") as log:
        return subprocess.Popen(argv, cwd=cwd, env=env, stdout=log, stderr=subprocess.STDOUT)


def profile(h: Harness) -> dict:
    return h.ask("profile", {"seconds": PROFILE_SECONDS, "history": True})


def wait_full_display(h: Harness, folder: Path) -> bool:
    for _ in range(FULL_DISPLAY_TRIES):
        reply = profile(h)
        if reply["frames"] and not any(map(frame_problems, reply["frames"])):
            write(folder / "profile-before.json", reply)
            return True
    write(folder / "profile-before.json", reply)
    return False


def stop_game(h: Harness | None, game: subprocess.Popen) -> str:
    if h is not None:
        try:
            h.send("quit", {})
        except OSError:
            pass
        try:
            h.close()
        except OSError:
            pass
    try:
        game.wait(15)  # Plan 07 §2.6, graceful exit
        return "quit"
    except subprocess.TimeoutExpired:
        game.terminate()
    try:
        game.wait(10)  # Plan 07 §2.6, termination grace
        return "terminated"
    except subprocess.TimeoutExpired:
        game.kill()
        game.wait()
        return "killed"


def stop_trace(trace: subprocess.Popen) -> None:
    if trace.poll() is None:
        trace.send_signal(signal.SIGINT)
        try:
            trace.wait(60)  # Plan 07 §2.6, allow Instruments to save the recording
        except subprocess.TimeoutExpired:
            trace.kill()
            trace.wait()


def begin_pass(scene: str, name: str, n: int) -> Path:
    if source_changes():
        error("sources changed since the build; Codex rebuilds first")
    root = evidence()
    check_line = f"{sha256(root / 'bin' / scene)}  bin/{scene}"
    if check_line not in (root / "build.txt").read_text().splitlines()[2:]:
        error(f"bin/{scene} differs from build.txt")
    live = live_sessions()
    if live:
        error(f"another game is running: {live}")
    folder = root / scene / f"{name}-{n}"
    folder.mkdir(parents=True)
    (folder / "machine.txt").write_text(
        output("sysctl", "-n", "machdep.cpu.brand_string") + output("sysctl", "-n", "hw.ncpu")
        + output("sw_vers") + output("system_profiler", "SPDisplaysDataType"))
    processes = output("ps", "-Ao", "pcpu,pid,comm", "-r").splitlines(keepends=True)
    (folder / "load.txt").write_text(output("uptime") + "".join(processes[:15]))  # Plan 07 §2.7
    return folder


def values(h: Harness, scene: str) -> dict:
    return h.ask("values", {"names": SCENES[scene]["values"]})


def snapshot(h: Harness, scene: str, folder: Path, when: str) -> None:
    write(folder / f"values-{when}.json", values(h, scene))
    write(folder / f"describe-{when}.json", h.ask("describe", {}))


def play(h: Harness, scene: str, attempt: dict) -> tuple[int, int]:
    attempt["t_play"] = time.time()
    run_id = h.send("run", {"seconds": WINDOW_SECONDS, "fast": False, "hold": False})
    play_id = h.send("play", {"script": SCENES[scene]["route"]})
    return run_id, play_id


def end_route(h: Harness, pid: int, folder: Path, attempt: dict, run_id: int, play_id: int) -> None:
    if h.answered(play_id):
        attempt["problems"].append("route ended inside the window")
    if frontmost_pid() != pid:
        what = "route" if attempt["pass"] == "diagnostic" else "window"
        attempt["problems"].append(f"not frontmost after the {what}")
    write(folder / "run-answer.json", h.wait(run_id, ANSWER_TIMEOUT_SECONDS))


def diagnostic_route(h: Harness, pid: int, folder: Path, attempt: dict) -> None:
    scene = attempt["scene"]
    time.sleep(WARMUP_SECONDS)
    if frontmost_pid() != pid:
        attempt["problems"].append("not frontmost before the route")
    snapshot(h, scene, folder, "before")
    run_id, play_id = play(h, scene, attempt)
    positions = []
    k = 0
    while time.time() < attempt["t_play"] + WINDOW_SECONDS:
        write(folder / f"profile-{k:03}.json", profile(h))
        write(folder / f"values-{k:03}.json", values(h, scene))
        positions.append({"k": k, "seconds": time.time() - attempt["t_play"],
                          "eye": h.ask("describe", {})["eye"]})
        k += 1
    attempt["replies"] = k
    write(folder / "positions.json", positions)
    end_route(h, pid, folder, attempt, run_id, play_id)
    snapshot(h, scene, folder, "after")


def acceptance_route(h: Harness, pid: int, folder: Path, attempt: dict) -> None:
    scene, problems = attempt["scene"], attempt["problems"]
    if frontmost_pid() != pid:
        problems.append("not frontmost before the trace")
    snapshot(h, scene, folder, "before")
    with (folder / "xctrace.log").open("w") as log:
        trace = subprocess.Popen(
            ["xcrun", "xctrace", "record", "--template", TEMPLATE, "--all-processes",
             "--time-limit", f"{TRACE_LIMIT_SECONDS}s", "--output", str(folder / "capture.trace"),
             "--no-prompt"], stdout=log, stderr=subprocess.STDOUT)
        try:
            time.sleep(TRACE_LEAD_SECONDS)
            if trace.poll() is not None:
                problems.append("xctrace ended early, see xctrace.log")
                return
            run_id, play_id = play(h, scene, attempt)
            until = attempt["t_play"] + WINDOW_SECONDS + 0.5  # Plan 07 §2.9, guard after window
            while time.time() < until:
                time.sleep(max(until - time.time(), 0))
            end_route(h, pid, folder, attempt, run_id, play_id)
            try:
                try:
                    trace.wait(120)  # Plan 07 §2.9, save timeout
                except subprocess.TimeoutExpired:
                    # Under concurrent builds Instruments can still be writing after the
                    # recording has stopped. Never extend a live recording or its window.
                    message = "Reached specified time limit, ending recording"
                    if not attempt["measured_under_load"] or message not in (
                            folder / "xctrace.log").read_text(errors="replace"):
                        raise
                    trace.wait(START_TIMEOUT_SECONDS)  # no source: extra save grace under load
            except subprocess.TimeoutExpired:
                stop_trace(trace)
                problems.append("xctrace did not stop")
            if trace.returncode:
                problems.append(f"xctrace exit code {trace.returncode}")
            write(folder / "profile-after.json", profile(h))
            snapshot(h, scene, folder, "after")
        finally:
            stop_trace(trace)


def export_trace(folder: Path, problems: list[str]) -> None:
    trace = folder / "capture.trace"
    if not trace.exists():
        return
    query = f'/trace-toc/run[@number="1"]/data/table[@schema="{SCHEMA}"]'
    with (folder / "xctrace.log").open("a") as log:
        for args, file in [(["--toc"], "toc.xml"), (["--xpath", query], "surfaces.xml")]:
            result = subprocess.run(["xcrun", "xctrace", "export", "--input", trace, *args,
                                     "--output", folder / file], stdout=log, stderr=subprocess.STDOUT)
            if result.returncode and "xctrace export failed" not in problems:
                problems.append("xctrace export failed")


def capture(scene: str, folder: Path, n: int, name: str) -> None:
    attempt = {"scene": scene, "pass": name, "attempt": n, "build_revision": build_revision(),
               "head_revision": head(), "fault": False, "problems": [], "t_play": None,
               "measured_under_load": os.getenv("PLAN_07_UNDER_LOAD") == "1"}
    if name == "diagnostic":
        attempt["replies"] = 0
    h = None
    launched = time.time()
    game = start_game(scene, folder)
    try:
        h = Harness(game.pid, START_TIMEOUT_SECONDS)
        h.ask("describe", {})
        attempt["cold_launch_seconds"] = time.time() - launched
        h.ask("speed", {"factor": 1})
        if not wait_full_display(h, folder):
            attempt["problems"].append("never reached full display")
        elif name == "diagnostic":
            diagnostic_route(h, game.pid, folder, attempt)
        else:
            acceptance_route(h, game.pid, folder, attempt)
    finally:
        attempt["ended"] = stop_game(h, game)
    if name == "acceptance":
        export_trace(folder, attempt["problems"])
    write(folder / "attempt.json", attempt)


def capture_diagnostic(scene: str, folder: Path, n: int) -> None:
    capture(scene, folder, n, "diagnostic")


def capture_acceptance(scene: str, folder: Path, n: int) -> None:
    capture(scene, folder, n, "acceptance")


class TraceError(Exception):
    pass


def read_toc(path: Path) -> dict:
    root = ET.parse(path)
    summary = root.find('.//run[@number="1"]//summary')
    if summary is None:
        summary = root.find(".//summary")
    if summary is None:
        raise TraceError("no summary")
    start = summary.findtext("start-date")
    end = summary.findtext("end-date")
    if not start or not end:
        raise TraceError("missing trace date")
    try:
        start_epoch = datetime.datetime.fromisoformat(start).timestamp()
        end_epoch = datetime.datetime.fromisoformat(end).timestamp()
    except ValueError as exc:
        raise TraceError(str(exc)) from exc
    if root.find(f'.//table[@schema="{SCHEMA}"]') is None:
        raise TraceError(f"no table {SCHEMA}")
    return {"start_epoch": start_epoch, "end_epoch": end_epoch, "start_date": start,
            "end_reason": summary.findtext("end-reason")}


def read_rows(path: Path, schema: str) -> list[dict]:
    root = ET.parse(path)
    ids, rows = {}, []
    found = False
    for node in root.iter("node"):
        spec = node.find(f'schema[@name="{schema}"]')
        if spec is None:
            continue
        found = True
        columns = [col.findtext("mnemonic") for col in spec.findall("col")]
        for row in node.findall("row"):
            if len(row) != len(columns):
                raise TraceError(f"{len(row)} cells for {len(columns)} columns")
            values = {}
            for column, cell in zip(columns, row):
                if "ref" in cell.attrib:
                    value = ids[cell.attrib["ref"]]
                elif cell.tag == "sentinel":
                    value = None
                else:
                    value = "".join(cell.itertext()).strip() or cell.get("fmt")
                if "id" in cell.attrib:
                    ids[cell.attrib["id"]] = value
                values[column] = value
            rows.append(values)
    if not found:
        raise TraceError(f"no node for {schema}")
    return rows


def count_window(rows: list[dict], offset_s: float) -> dict:
    first = round(offset_s * 1e9)  # seconds to ns
    last = first + WINDOW_SECONDS * 1_000_000_000
    selected = [row for row in rows if first <= int(row["start"]) < last]
    starts = sorted({int(row["start"]) for row in selected})
    intervals_ms = [(b - a) / 1e6 for a, b in zip(starts, starts[1:])]
    buckets = [0] * WINDOW_SECONDS
    for start in starts:
        buckets[(start - first) // 1_000_000_000] += 1
    direct = {}
    for row in selected:
        key = row["direct-to-display"]
        direct[key] = direct.get(key, 0) + 1
    return {
        "count": len(starts),
        "p95_ms": percentile(intervals_ms, 95) if intervals_ms else 0.0,
        "p99_ms": percentile(intervals_ms, 99) if intervals_ms else 0.0,
        "worst_ms": max(intervals_ms, default=0.0),
        "over_16_7": sum(ms > AIM_P95_MS for ms in intervals_ms),
        "over_33_3": sum(ms > AIM_P99_MS for ms in intervals_ms),
        "lowest_second": min(buckets),
        "display_names": sorted({row["display-name"] for row in selected}, key=str),
        "direct_values": direct,
        "resolutions": sorted({row["resolution"] for row in selected}, key=str),
    }


def feature_problems(folder: Path, scene: str) -> list[str]:
    before, after = (read(folder / f"values-{when}.json") for when in ("before", "after"))
    problems = [f"value {name} not published" for name in SCENES[scene]["values"]
                if name not in before or name not in after]
    if scene == "room":
        key = "reflection_refreshes"
        if key in after and key in before and after[key] <= before[key]:
            problems.append("no reflection refresh")
        if after.get("reflection_failed"):
            problems.append("reflection refresh failed")
    else:
        for key, field, problem in [("terrain_stream", "capacity", "no terrain tiles"),
                                    ("canopy_stream", "capacity", "no trees"),
                                    ("prop_stream_peaks", "uploaded_bytes", "no prop upload")]:
            if key in after and after[key][field] == 0:
                problems.append(problem)
        if scene == "forest" and "Forest dense placed" not in (folder / "game.log").read_text(errors="replace"):
            problems.append("dense stones not placed")
    return problems


def histories(folder: Path) -> list[Path]:
    return sorted(folder.glob("profile-[0-9]*.json"))


def inspect_attempt(folder: Path, attempt: dict, problems: list[str]) -> dict:
    diagnostic = attempt["pass"] == "diagnostic"
    files = histories(folder) if diagnostic else [folder / "profile-after.json"]
    total = 0
    for path in files:
        if not path.exists():
            problems.append(f"missing {path.name}")
            continue
        for frame in read(path)["frames"]:
            total += 1
            for problem in frame_problems(frame):
                if problem not in problems:
                    problems.append(problem)
    if not total:
        problems.append("no history frame")
    result = {"problems": problems}
    if diagnostic:
        result["frames"] = total
    else:
        surfaces = folder / "surfaces.xml"
        if not (folder / "toc.xml").exists() or not surfaces.exists():
            problems.append("no trace export")
        elif attempt["t_play"] is not None:
            toc = read_toc(folder / "toc.xml")
            rows = read_rows(surfaces, SCHEMA)
            offset_s = attempt["t_play"] - toc["start_epoch"]
            counted = count_window(rows, offset_s)
            if offset_s < 0:
                problems.append("trace started after the route")
            if offset_s + WINDOW_SECONDS > toc["end_epoch"] - toc["start_epoch"]:
                problems.append("trace ended inside the window")
            if len(counted["display_names"]) > 1:
                problems.append(f"{len(counted['display_names'])} displays in the trace")
            result.update(counted, offset_s=offset_s, trace_start_date=toc["start_date"],
                          trace_end_reason=toc["end_reason"], surfaces_sha256=sha256(surfaces))
    if all((folder / f"values-{when}.json").exists() for when in ("before", "after")):
        problems.extend(feature_problems(folder, attempt["scene"]))
    elif not problems:
        problems.append("missing feature values")
    result["status"] = "invalid" if problems else "valid"
    if not diagnostic:
        result["passed"] = not problems and result["count"] >= REQUIRED_FRAMES
    return result


def analyse(folder: Path) -> dict:
    attempt = read(folder / "attempt.json")
    if attempt["fault"]:
        result = {"status": "fault"}
    else:
        problems = list(attempt["problems"])
        voided = folder / "voided.txt"
        if voided.exists():
            problems.append("voided: " + voided.read_text().partition("\n")[0])
        try:
            result = inspect_attempt(folder, attempt, problems)
        except (TraceError, KeyError, ValueError, TypeError, json.JSONDecodeError, ET.ParseError) as exc:
            result = {"status": "unreadable", "error": str(exc), "problems": problems}
    write(folder / "analysis.json", result)
    return result


def check() -> int:
    failures = []

    def show(name, ok, detail):
        if not ok:
            failures.append(name)
        print(f"{'PASS' if ok else 'FAIL'}  {name}: {' '.join(detail.splitlines())}")

    def probe(*args):
        try:
            call = subprocess.run(args, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            return call.returncode == 0, call.stdout.strip()
        except OSError as exc:
            return False, str(exc)

    _, brand = probe("sysctl", "-n", "machdep.cpu.brand_string")
    _, cores = probe("sysctl", "-n", "hw.ncpu")
    show("machine", "Apple M5" in brand, f"{brand}, {cores} logical cores")
    show("xctrace", *probe("xcrun", "--find", "xctrace"))
    _, templates = probe("xcrun", "xctrace", "list", "templates")
    show("template", TEMPLATE in templates, TEMPLATE if TEMPLATE in templates else f"{TEMPLATE} missing")
    _, status = probe("/usr/sbin/DevToolsSecurity", "-status")
    show("developer tools", "enabled" in status, status)
    _, version = probe(blood(), "--version")
    show("blood", "0.0.22" in version, f"{blood()} {version}")  # workspace.blood
    changes = engine_paths()
    show("engine paths", not changes, changes or "clean")
    if ROOM_SETTINGS.exists():
        try:
            quality = read(ROOM_SETTINGS).get("quality")
            show("room quality", quality == QUALITY_HIGH_INDEX, f"saved quality {quality}")
        except (OSError, ValueError, AttributeError) as exc:
            show("room quality", False, str(exc))
    else:
        show("room quality", True, "no saved settings file")
    live = live_sessions()
    show("sessions", not live, str(live))
    try:
        pid = frontmost_pid()
        show("frontmost", pid is not None, f"pid {pid}")
    except (OSError, subprocess.CalledProcessError) as exc:
        show("frontmost", False, str(exc))
    return int(bool(failures))


def build() -> int:
    if engine_paths():
        error("engine paths changed")
    rev = head()
    root = ROOT / "out/frame-rate" / rev[:8]  # Plan 07, REV8
    (root / "bin").mkdir(exist_ok=True, parents=True)
    lines = [f"revision {rev}", "blood " + output(blood(), "--version").strip()]
    for scene, details in SCENES.items():
        path = root / "bin" / scene
        subprocess.run([blood(), "build", details["entry"], "--release", "-o", path],
                       cwd=ROOT, check=True)
        lines.append(f"{sha256(path)}  bin/{scene}")
    manifest = "\n".join(lines) + "\n"
    (root / "build.txt").write_text(manifest)
    (root.parent / "latest.txt").write_text(root.name + "\n")
    print(manifest, end="")
    return 0


def attempts(scene: str, name: str) -> list:
    numbered = sorted((int(path.name.split("-")[-1]), path)
                      for path in (evidence() / scene).glob(name + "-[0-9]*") if path.is_dir())
    return [(n, path, analyse(path)) for n, path in numbered]


def do_pass(scene: str, name: str) -> bool:
    previous = attempts(scene, name)
    for n, _, result in previous:
        if result["status"] == "valid":
            print(f"SKIPPED  {scene} {name}: attempt {n} is valid and decides at this revision")
            return True
    for n, _, result in previous:
        if result["status"] == "unreadable":
            print(f"HOLD  {scene} {name} attempt {n}: {result['error']}; hand the folder to Codex")
            return False
    if sum(result["status"] == "invalid" for _, _, result in previous) >= MAX_INVALID_ATTEMPTS:
        print(f"REFUSED  {scene} {name}: {MAX_INVALID_ATTEMPTS} invalid attempts")
        return False
    n = previous[-1][0] + 1 if previous else 1
    folder = begin_pass(scene, name, n)
    label = f"{scene} {name} attempt {n}"
    try:
        if name == "diagnostic":
            capture_diagnostic(scene, folder, n)
        else:
            capture_acceptance(scene, folder, n)
    except Exception as exc:
        write(folder / "attempt.json", {"scene": scene, "pass": name, "attempt": n,
                                       "fault": True, "traceback": traceback.format_exc(),
                                       "measured_under_load": os.getenv("PLAN_07_UNDER_LOAD") == "1"})
        print(f"FAULT  {label}: {exc}")
        return False
    result = analyse(folder)
    if result["status"] == "invalid":
        print(f"INVALID  {label}: {'; '.join(result['problems'])}")
        return False
    if result["status"] == "unreadable":
        print(f"HOLD  {label}: {result['error']}; hand the folder to Codex")
        return False
    if name == "diagnostic":
        replies = read(folder / "attempt.json")["replies"]
        print(f"VALID  {label}: {result['frames']} frames in {replies} one-second histories")
    else:
        print(f"VALID  {label}: {result['count']} distinct presented frames in {WINDOW_SECONDS} s")
    return True


def live(args) -> int:
    session = args.command == "session"
    if session:
        confirm_person("This starts Room, Forest and Mountains in full screen, one after the other, "
                       "for about 20 minutes. Do not touch keyboard or pointer.")
        if check():
            return 2
    else:
        confirm_person(f"This starts {args.scene} in full screen for the {args.name} pass.")
    if os.getenv("PLAN_07_UNDER_LOAD") == "1":
        print("All counts and times measured under load, not an acceptance.")
    awake = subprocess.Popen(["/usr/bin/caffeinate", "-d", "-w", str(os.getpid())])
    try:
        if not session:
            return int(not do_pass(args.scene, args.name))
        for scene in SCENES:
            for name in PASSES:
                if not do_pass(scene, name):
                    return 1
        count = len(SCENES) * len(PASSES)
        print(f"DONE  {count} of {count} passes are valid")
        return 0
    finally:
        awake.terminate()
        awake.wait()


def gpu_group(name: str) -> str:
    # Plan 07 §2.13, graph names in flat_renderer and environment_light/room_probes.
    if name in ("depth pyramid", "visible instances", "outdoor depth pyramid", "outdoor visibility"):
        return "OCCLUSION"
    if name in ("surface", "people", "scene", "indirect surfaces", "outdoor surfaces"):
        return "GEOMETRY"
    if name.startswith(("sun shadows ", "moving shadows ")) or name in (
            "lamp shadows", "moving lamp shadows", "sky shadows", "moving sky shadows",
            "sky depth copy", "near shadows", "cloud shadows"):
        return "SHADOWS"
    if name in ("lights", "light behind glass", "lighting", "diffuse bounce", "sky light",
                "fog lighting", "fog integration", "atmosphere"):
        return "LIGHTING"
    if name in ("reflection levels", "reflections", "mirror", "room probe filter",
                "surroundings", "surrounding sky"):
        return "REFLECTIONS"
    return "OTHER"


def classify(scene: str, count: int | None, stats: dict) -> tuple[str, str]:
    plans = Path("/Users/alex/Documents/projects/hemoglobine/plans")
    classes, owners = [], []

    def add(kind, number, *files):
        classes.append(f"{kind} ({number})")
        owner = " and ".join(str(plans / file) for file in files) or "no owner plan"
        owners.append(f"{kind} → {owner}")

    if scene != "room" and stats["stream_stalls"]:
        add("STREAM", stats["stream_stalls"], "09-world-streaming.md")
    if scene == "room" and stats["refresh_stalls"]:
        add("REFRESH", stats["refresh_stalls"], "03-reflections.md")
    kinds = stats["kinds"]
    if kinds["GPU"] + kinds["WAIT"]:
        trees = [] if scene == "room" else ["06-optimized-trees.md"]
        files = {"OCCLUSION": ["05-occlusion-culling.md"],
                 "GEOMETRY": trees + ["05-occlusion-culling.md"],
                 "SHADOWS": trees + ["04-lighting.md"],
                 "LIGHTING": ["04-lighting.md"],
                 "REFLECTIONS": ["03-reflections.md"]}
        add("GPU", kinds["GPU"] + kinds["WAIT"], *files.get(stats["top_gpu"], []))
    if kinds["CPU"]:
        rendering = stats["top_cpu"] in ("Shadows", "Render", "Light", "Overlay", "Frame submit")
        files = ["08-rendering-threads-158.md"] if rendering else []
        add("CPU", kinds["CPU"], *files)
    if not classes:
        if count is None:
            return "undetermined", "no presentation count"
        if count >= REQUIRED_FRAMES:
            return f"NONE ({count})", "none"
        return f"UNEXPLAINED ({count})", "no owner plan"
    return "<br>".join(classes), "<br>".join(owners)


def timings(values: list) -> tuple:
    if not values:
        return None, None
    return statistics.median(values), percentile(values, 95)  # Plan 07 §2.12


def row_timings(samples: list[dict]) -> dict:
    names = sorted({name for sample in samples for name in sample})
    return {name: timings([sample.get(name, 0) for sample in samples]) for name in names}


def diagnosis(scene: str, folder: Path, count: int | None) -> dict:
    intervals, gpu, cpu_rows, pass_rows = [], [], [], []
    sizes = {key: set() for key in ("scene_w", "scene_h", "drawable_w", "drawable_h")}
    pool, hz = set(), set()
    kinds = dict.fromkeys(("GPU", "CPU", "WAIT"), 0)
    slow = stream_stalls = refresh_stalls = skipped = dropped = 0
    spans = ("Shadows", "Render", "Light", "Overlay", "Frame submit", "Simulation",
             "Input", "Rules", "Screens")
    measured = {name: [] for name in (*spans, "Next drawable", "Queue wait and pass readback")}
    previous = read(folder / "values-before.json")
    per_history = []
    for path in histories(folder):
        history = read(path)
        per_history.append(len(history["frames"]))
        dropped += history["dropped"]
        current = read(folder / path.name.replace("profile-", "values-"))
        refresh = stream = False
        if scene == "room":
            refresh = current["reflection_refreshes"] != previous["reflection_refreshes"]
        else:
            props = current["prop_stream"]
            stream = (props["loading"] > 0 or props["refining"] > 0
                      or current["route_stream"]["uploaded_bytes"] > 0)
        previous = current
        for frame in history["frames"]:
            window = frame.get("window")
            if window is None or frame["omitted"] != 0:
                continue
            interval = frame["cpu_us"]
            intervals.append(interval)
            if window["gpu_valid"]:
                gpu.append(frame["gpu_us"])
            skipped += window["skipped_drawables"]
            render = frame["render"]
            for key in sizes:
                sizes[key].add(render[key])
            pool.add(render["pool_width"])
            hz.add(render["refresh_hz"])
            cpu, passes = {}, {}
            for row in frame["rows"]:
                name = row["name"]
                if lane(row) == "CPU" and row["depth"] == 0:
                    cpu[name] = cpu.get(name, 0) + row["us"]
                elif lane(row) == "Pass":
                    passes[name] = passes.get(name, 0) + row["us"]
            cpu_rows.append(cpu)
            if window["passes_valid"]:
                pass_rows.append(passes)
            for name in measured:
                measured[name].append(row_us(frame, "CPU", name))
            wait = measured["Next drawable"][-1] + measured["Queue wait and pass readback"][-1]
            work = max(interval - wait, 0)
            if interval > FRAME_BUDGET_US:
                if window["gpu_valid"] and frame["gpu_us"] > FRAME_BUDGET_US:
                    kinds["GPU"] += 1
                elif work > FRAME_BUDGET_US:
                    kinds["CPU"] += 1
                else:
                    kinds["WAIT"] += 1
            if interval > SLOW_FRAME_US:
                slow += 1
                stream_stalls += int(stream)
                refresh_stalls += int(refresh)
    medians = {k: statistics.median(v) if v else None for k, v in measured.items()}
    by_pass = row_timings(pass_rows)
    groups = dict.fromkeys(("OCCLUSION", "GEOMETRY", "SHADOWS", "LIGHTING", "REFLECTIONS", "OTHER"), 0)
    for name, (median, _) in by_pass.items():
        groups[gpu_group(name)] += median
    stats = {
        "frames": len(intervals), "per_history": per_history, "dropped": dropped,
        "interval_us": timings(intervals), "worst_us": max(intervals, default=None),
        "gpu_us": timings(gpu), "gpu_frames": len(gpu), "pass_frames": len(pass_rows),
        "cpu_median_us": medians, "kinds": kinds, "slow": slow, "skipped_drawables": skipped,
        "stream_stalls": stream_stalls, "refresh_stalls": refresh_stalls,
        "ranges_px": {k: [min(v), max(v)] for k, v in sizes.items() if v},
        "pool_width": sorted(pool), "refresh_hz": sorted(hz),
        "cpu_rows_us": row_timings(cpu_rows), "pass_rows_us": by_pass, "groups_us": groups,
        "top_gpu": max(groups, key=groups.get) if pass_rows else "unreported",
        "top_cpu": max(spans, key=medians.get) if intervals else "unreported",
    }
    stats["classes"], stats["owners"] = classify(scene, count, stats)
    return stats


def ms(us) -> str:
    return "unreported" if us is None else f"{us / 1000:.2f}"  # µs to ms


def table_row(*cells) -> str:
    return "| " + " | ".join(str(cell).replace("|", r"\|") for cell in cells) + " |"


def acceptance_row(scene: str, folder: Path, result: dict, loaded: bool) -> str:
    render = read(folder / "profile-after.json")["frames"][-1]["render"]
    attempt = read(folder / "attempt.json")
    if result["status"] != "valid":
        return table_row(
            scene.title(), " ".join(SCENES[scene]["flags"]), "unavailable", REQUIRED_FRAMES,
            "under load, not an acceptance", "—", "—", "—", "—", "—", "—",
            pixels(render, "drawable"), pixels(render, "scene"), pixels(render, "display"),
            render["refresh_hz"], render["pool_width"], "—", f"{attempt['cold_launch_seconds']:.2f}",
            attempt["attempt"], "—")
    verdict = "PASS" if result["passed"] else "FAIL"
    if loaded:
        verdict = "under load, not an acceptance"
    return table_row(
        scene.title(), " ".join(SCENES[scene]["flags"]), result["count"], REQUIRED_FRAMES, verdict,
        f"{result['p95_ms']:.2f}", f"{result['p99_ms']:.2f}", f"{result['worst_ms']:.2f}",
        result["over_16_7"], result["over_33_3"], result["lowest_second"],
        pixels(render, "drawable"), pixels(render, "scene"), pixels(render, "display"),
        render["refresh_hz"], render["pool_width"], json.dumps(result["direct_values"]),
        f"{attempt['cold_launch_seconds']:.2f}", attempt["attempt"], result["surfaces_sha256"])


def diagnosis_row(scene: str, stats: dict) -> str:
    cpu = stats["cpu_median_us"]
    return table_row(
        scene.title(), stats["frames"], *map(ms, stats["interval_us"]), ms(stats["worst_us"]),
        *map(ms, stats["gpu_us"]), ms(cpu["Next drawable"]), ms(cpu["Queue wait and pass readback"]),
        ms(cpu["Frame submit"]), " / ".join(map(str, stats["kinds"].values())), stats["slow"],
        stats["stream_stalls"] + stats["refresh_stalls"], stats["top_gpu"], stats["top_cpu"],
        stats["classes"], stats["owners"])


def report() -> int:
    root = evidence()
    selected = {}
    missing = False
    incomplete = []
    for scene in SCENES:
        for name in PASSES:
            records = attempts(scene, name)
            for _, folder, result in records:
                if result["status"] == "valid":
                    selected[scene, name] = folder, result
                    break
            else:
                statuses = ", ".join(f"{n} {a['status']}" for n, _, a in records)
                print(f"MISSING  {scene} {name}: {statuses or 'no attempts'}")
                missing = True
                # Plan 07 under load: keep the failed gate and the data separate.
                # Show the first completed route only if no valid attempt exists.
                for n, folder, result in records:
                    attempt = read(folder / "attempt.json")
                    if result["status"] != "invalid" or not attempt.get("measured_under_load"):
                        continue
                    if not (folder / "run-answer.json").exists():
                        continue
                    if name == "diagnostic" and not result.get("frames"):
                        continue
                    if name == "acceptance" and not (folder / "profile-after.json").exists():
                        continue
                    selected[scene, name] = folder, result
                    incomplete.append(f"- {scene.title()} {name} {n} was invalid. "
                                      + ", ".join(result["problems"]) + ".")
                    break
    if len(selected) != len(SCENES) * len(PASSES):
        return 2

    machine = (selected["room", "acceptance"][0] / "machine.txt").read_text().splitlines()
    mac = {key: val.strip() for key, _, val in (line.partition(":") for line in machine)}
    version = (root / "build.txt").read_text().splitlines()[1].partition(" ")[2]
    accepted, diagnosed, rows = [], [], []
    reached = 0
    notice = ""
    for scene in SCENES:
        folder, result = selected[scene, "acceptance"]
        diag, analysis = selected[scene, "diagnostic"]
        loaded = any(read(path / "attempt.json").get("measured_under_load") for path in (folder, diag))
        if loaded:
            notice = (" All frame counts and times were measured under load. "
                      "Repeat acceptance on an idle machine.")
        reached += int(result["passed"])
        accepted.append(acceptance_row(scene, folder, result, loaded))
        stats = diagnosis(scene, diag, result.get("count") if result["status"] == "valid" else None)
        write(diag / "analysis.json", dict(analysis, diagnosis=stats))
        diagnosed.append(diagnosis_row(scene, stats))
        rows.append(f"""### {scene.title()}

| Lane | Name | Median ms | p95 ms |
|---|---|---:|---:|""")
        for name, times in stats["cpu_rows_us"].items():
            rows.append(table_row("CPU", name, *map(ms, times)))
        top = sorted(stats["pass_rows_us"].items(), key=lambda item: -item[1][0])
        for name, times in top[:12]:  # Plan 07 §2.14, largest pass medians
            rows.append(table_row("Pass", name, *map(ms, times)))
        rows.append("")

    if missing:
        notice += ("\n\n**Incomplete session.** No invalid trace contributes a presentation count. "
                   "The diagnosis uses the first valid history set per scene, or the first completed "
                   "route if none was valid. Those histories are provisional. Stalls coincide with "
                   "activity in a sampled interval. The sample alone cannot establish a cause.\n\n"
                   + "\n".join(incomplete))
    numbers = [
        ("TRACE_LEAD_SECONDS", TRACE_LEAD_SECONDS, "time for xctrace to start, at least WARMUP_SECONDS"),
        ("TRACE_LIMIT_SECONDS", TRACE_LIMIT_SECONDS, "TRACE_LEAD_SECONDS + WINDOW_SECONDS + 10"),
        ("ROUTE_SECONDS", ROUTE_SECONDS, "longer than TRACE_LIMIT_SECONDS - TRACE_LEAD_SECONDS"),
        ("START_TIMEOUT_SECONDS", START_TIMEOUT_SECONDS, "wait for the session file and extra trace save time under load"),
        ("FULL_DISPLAY_TRIES", FULL_DISPLAY_TRIES, "wait for the full-screen transition"),
        ("ANSWER_TIMEOUT_SECONDS", ANSWER_TIMEOUT_SECONDS, "wait for one harness answer"),
        ("MAX_INVALID_ATTEMPTS", MAX_INVALID_ATTEMPTS, "bound on repeated invalid attempts"),
        ("ROOM_PERIOD", ROOM_PERIOD, "20 s, walks and toggles the lamp"),
        ("FOREST_PERIOD", FOREST_PERIOD, "30 s, about 59 m out at 4.0 m/s and back"),
        ("MOUNTAINS_PERIOD", MOUNTAINS_PERIOD, "10 s, about 810 m out at 162 m/s and back"),
    ]
    lines = [f"""# Frame rate on Apple M5 · {root.name}

Measured with `tools/frame_rate_capture.py` under the [measurement protocol](checklist.md#measurement-protocol). The evidence folder `out/frame-rate/{root.name}/` is untracked.{notice}

| Fact | Value |
|---|---|
| Machine | {machine[0]}, {machine[1]} logical cores |
| macOS | {mac['ProductVersion']} ({mac['BuildVersion']}) |
| Build revision | {build_revision()} |
| Blood | {version} |
| Settings | Metal, High, `HEMOGLOBINE_FULL_DISPLAY=1`, `BLOOD_THREADS` unset |
| Order per scene | diagnostic pass, then acceptance pass |

## Acceptance

| Scene | Options | Distinct presented frames in 60 s | Required | Result | p95 ms | p99 ms | Worst ms | Intervals over 16.7 ms | Intervals over 33.3 ms | Lowest count in one second | Drawable px | Scene px | Display px | Refresh Hz | Pool width | Direct to display | Cold launch s | Attempt | SHA-256 of surfaces.xml |
|---|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---|---|---|---:|---:|---|---:|---:|---|""", *accepted, """
## Diagnosis

| Scene | Frames | Interval p50 ms | Interval p95 ms | Interval worst ms | GPU p50 ms | GPU p95 ms | Next drawable p50 ms | Queue wait p50 ms | Frame submit p50 ms | Over budget GPU / CPU / WAIT | Over 33.3 ms | Stalls with stream or refresh | Top GPU group | Top CPU span | Class | Owner plan |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---|---|---|---|""", *diagnosed, """
## Rows
""", *rows, """## Numbers without a source

| Name | Value | Reason |
|---|---|---|"""]
    lines.extend(table_row(*record) for record in numbers)
    lines.append("""
## Not observed

- The count includes the cost of the running trace.
- Highest quality, packaged apps and Windows are not measured.""")
    document = "\n".join(lines) + "\n"
    (root / "results.md").write_text(document)
    print(document, end="")
    if missing:
        return 2
    success = reached == len(SCENES)
    print(f"{'PASS' if success else 'FAIL'}  {reached} of {len(SCENES)} scenes reached {REQUIRED_FRAMES} frames")
    return int(not success)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("check", help="inspect the machine, settings and toolchain")
    commands.add_parser("build", help="build and hash all three release programs")
    commands.add_parser("session", help="capture diagnostics and presentations for all scenes")
    run = commands.add_parser("run", help="capture one pass")
    run.add_argument("scene", choices=SCENES)
    run.add_argument("name", choices=PASSES)
    commands.add_parser("report", help="analyse the latest build's evidence")
    args = parser.parse_args()
    if args.command == "check":
        return check()
    if args.command == "build":
        return build()
    if args.command == "report":
        return report()
    return live(args)


if __name__ == "__main__":
    sys.exit(main())
