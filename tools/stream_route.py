#!/usr/bin/env python3
"""Drive the six window-harness streaming routes, or judge their saved evidence."""

import argparse
import contextlib
import json
import os
from pathlib import Path
import select
import shutil
import socket
import subprocess
import sys
from time import monotonic, sleep
import traceback

ROOT = Path(__file__).resolve().parents[1]
SESSIONS = Path.home() / "Library/Caches/hemoglobine/sessions"  # harness/session.blood
MIDDLE = ROOT / "samples/hills/cells/middle.json"
HELD = MIDDLE.with_name("middle.json.held")
LEVELS = ("hills-levels", "hills-levels-one-worker", "hills-failure")
OUTDOOR = ("forest", "mountains")
SCENARIOS = (*LEVELS, "hills-displays", *OUTDOOR)
FAULTS = ("budget", "stale", "ground", "collision", "hitch")
# docs/mac-engine/checklist.md, fixed scenes, route and hitch limit
FLAGS = {
    "forest": "--dense --materials --waves --fog --particles --props",
    "mountains": "--trees --materials --waves --fog --props",
}
WARMUP = 10
TRIPS = 3
SLOW_US = 33_300
FRAME_US = 16_700  # plan 09, whole-run summary
MAX_SECONDS = 30 * 60  # plan 09, L1 duration cap
PROBE_SECONDS = 4  # twice the 3 m approach at 1.5 m/s, hills/levels.blood
APPROACH = 3.0  # hills/levels.blood
START_WAIT = 120  # no source
QUIT_WAIT = 30  # no source
TERM_WAIT = 10  # no source
SAMPLE_PERIOD = 0.25  # no source
PROFILE_PERIOD = 0.5  # no source
STABLE = 1.0  # no source
SETTLE_WAIT = 120  # no source
LEG_CAP = 120  # no source
SWITCH_WAIT = 5  # no source
FAIL_WAIT = 30  # no source
RUN_TIME = 1  # no source
FLY_TIME = 0.25  # no source
SPAWN_TOLERANCE = 0.001  # no source
MEMORY = "docs/mac-engine/memory.md"
GUIDE = "docs/guide/streaming.md"
CHECKLIST = "docs/mac-engine/checklist.md"
HISTORY = "docs/harness.md"
# Columns in docs/mac-engine/memory.md, Admission and Steady route ceilings.
# Heaps and distances come from docs/guide/streaming.md, outdoor inventories,
# and samples/hills/cells.blood. All byte limits exclude Metal padding.
HILLS = dict(slots=3, decode=8_388_608, geometry=8_388_608, mips=8_388_608,
             slot_bytes=25_165_824, retiring=33_554_432, copy=262_144,
             combined=58_720_256, load=16, keep=20)
COMMON = dict(slots=10, decode=4_194_304, geometry=8_388_608, mips=4_194_304,
              slot_bytes=83_886_080, retiring=150_994_944, copy=524_288)
BUDGETS = {
    "forest": dict(COMMON, heap=2_179_072, terrain_copy=2_490_260, staging=3_096_576,
                   trees=59_168, route_copy=3_073_716, live=94_512_928,
                   route_retiring=155_975_464, combined=250_488_392, load=60, keep=70),
    "mountains": dict(COMMON, heap=3_932_160, terrain_copy=5_379_028, staging=4_849_664,
                      trees=3_932_160, route_copy=9_835_476, live=100_139_008,
                      route_retiring=161_753_000, combined=261_892_008, load=384, keep=448),
}


def emit(file, **fields):
    print(json.dumps(fields, separators=(",", ":")), file=file, flush=True)


def records(path):
    with path.open() as stream:
        for line in stream:
            yield json.loads(line)


def start_program(scenario, bin_folder):
    name = scenario if scenario in OUTDOOR else "hills"
    env = os.environ.copy()
    # docs/mac-engine/changes.md and capture.md, window capture settings.
    for key in ("BLOOD_THREADS", "HEMOGLOBINE_GPU_OCCLUSION", "HEMOGLOBINE_PICTURE",
                "HEMOGLOBINE_STREAM_CELLS", "HEMOGLOBINE_STARTER"):
        env.pop(key, None)
    env.update(HEMOGLOBINE_GRAPHICS="metal", HEMOGLOBINE_HARNESS="window",
               HEMOGLOBINE_QUALITY="high", HEMOGLOBINE_FULL_DISPLAY="1")
    if name == "hills":
        env["HEMOGLOBINE_STREAM_CELLS"] = "worlds" if scenario in LEVELS else "1"
    if scenario == "hills-levels-one-worker":
        env["BLOOD_THREADS"] = "1"
    return subprocess.Popen([bin_folder.resolve() / name, *FLAGS.get(name, "").split()],
                            cwd=ROOT / "samples" / name, env=env,
                            stdout=sys.stdout, stderr=subprocess.STDOUT)


def session_address(process):
    path = SESSIONS / f"{process.pid}.json"
    until = monotonic() + START_WAIT
    while monotonic() < until:
        if process.poll() is not None:
            raise RuntimeError(f"process exited with {process.returncode} before connection")
        try:
            info = json.loads(path.read_text())
            if info["process"] == process.pid and info["socket"] == str(path.with_suffix(".sock")):
                return info["socket"]
        except (FileNotFoundError, json.JSONDecodeError):
            pass
        sleep(SAMPLE_PERIOD)
    raise TimeoutError(path)


def field(value, path):
    """An absent or null required field is unobserved, including nested fields."""
    for key in path.split("."):
        value = value[key]
        if value is None:
            raise KeyError(path)
    return value


def ready(values):
    return {field(c, "slot") for c in field(values, "prop_stream_cells") if field(c, "ready")}


def busy(values, outdoor):
    """First non-quiet clause of Q1, shared by SETTLE and the file judge."""
    props = field(values, "prop_stream")
    for key in ("loading", "refining", "reservations.requests", "staging_bytes",
                "uploaded_bytes", "retiring_bytes", "retiring_padding_bytes", "failed",
                "draining", "waiting_for_gpu"):
        if field(props, key) != 0:
            return f"{key}={field(props, key)}"
    if field(values, "prop_stream_retiring") != []:
        return "retirement list"
    for cell in field(values, "prop_stream_cells"):
        if field(cell, "ready") != field(cell, "selected"):
            return "ready differs from selected"
        if field(cell, "failed") or field(cell, "awaiting") or cell.get("pending_mip") is not None:
            return "failed, awaiting or pending mip"
        if field(cell, "mip_demand.mismatched_maps") != 0:
            return "mip mismatch"
    if outdoor:
        for key in ("terrain_stream.uploaded_bytes", "terrain_stream.retiring_bytes",
                    "canopy_stream.uploaded_bytes"):
            if field(values, key) != 0:
                return f"{key}={field(values, key)}"
    return None


def signature(values):
    cells = field(values, "prop_stream_cells")
    return (ready(values), {field(c, "slot"): field(c, "ticket") for c in cells},
            sum(field(c, "mip_swaps") for c in cells))


class Route:
    """Serve replies while pressing keys, waiting for marks or sampling a paused camera."""

    def __init__(self, scenario, address, folder, stack):
        self.scenario = scenario
        self.address = address
        self.stack = stack
        self.events, self.samples, self.frames = (
            stack.enter_context((folder / f"{name}.jsonl").open("w"))
            for name in ("events", "samples", "frames"))
        self.buffers = {}
        self.pending = {}
        self.histories = {}
        self.seen = set()
        self.latest = None
        self.max_ticket = 0
        self.crossed = False
        self.initial = set()
        self.epoch = -1  # first non-overlapping request begins epoch zero
        self.serial = 0
        self.socket = self.connect()
        self.start = self.next_values = self.next_profile = monotonic()
        self.phase("warmup")

    def connect(self):
        link = self.stack.enter_context(socket.socket(socket.AF_UNIX, socket.SOCK_STREAM))
        link.connect(self.address)
        self.buffers[link] = bytearray()
        return link

    def event(self, event, **details):
        emit(self.events, t=monotonic() - self.start, event=event, **details)

    def phase(self, name):
        self.phase_name = name
        self.event("phase", phase=name, scenario=self.scenario)

    def send(self, command, **arguments):
        self.serial += 1
        link = self.socket
        if command == "profile":
            if not self.histories:
                self.epoch += 1
            # As in profile_crossing.py, keep slow history transfers off the input socket.
            link = next((s for s in self.buffers
                         if s != self.socket and s not in self.histories.values()), None)
            if link is None:
                link = self.connect()
            self.histories[self.serial] = link
        message = dict(id=self.serial, command=command, arguments=arguments)
        self.pending[self.serial] = command, monotonic(), self.phase_name, self.epoch
        link.sendall((json.dumps(message) + "\n").encode())
        self.event("sent", **message)
        return self.serial

    def flush_sample(self):
        # Hold only the newest line so it can receive a mark before being appended.
        if self.latest is not None:
            emit(self.samples, **self.latest)
            self.latest = None

    def receive(self, reply):
        if "event" in reply:
            return
        index = reply["id"]
        command, sent, phase, epoch = self.pending.pop(index)
        self.histories.pop(index, None)
        if "error" in reply:
            self.event("reply", id=index, command=command, error=reply["error"])
            raise RuntimeError(f"{command}: {reply['error']}")
        result = reply["result"]
        header = dict(id=index, command=command)
        if command == "profile":
            header.update(dropped=result["dropped"], epoch=epoch)
            for frame in result["frames"]:
                pair = epoch, frame["number"]
                if pair not in self.seen:
                    self.seen.add(pair)
                    emit(self.frames, epoch=epoch, after_warmup=sent >= self.start + WARMUP,
                         record=frame)
        elif command == "values":
            self.flush_sample()
            self.latest = dict(t=monotonic() - self.start, phase=phase, mark=None,
                               timeout=False, values=result)
            if self.initial:
                current = ready(result)
                if self.initial - current and current - self.initial:
                    self.crossed = True
            for cell in result.get("prop_stream_cells") or []:
                self.max_ticket = max(self.max_ticket, cell.get("ticket") or 0)
        self.event("reply", **header)

    def pump(self, until):
        """Process one reply or reach a sampling deadline. Never block on a partial line."""
        now = monotonic()
        if now >= self.start + MAX_SECONDS:
            raise TimeoutError(self.phase_name)
        for name, sent, _, _ in self.pending.values():
            if now - sent > START_WAIT:
                raise TimeoutError(name)
        if now >= self.next_values:
            self.send("values")
            self.next_values += SAMPLE_PERIOD
        if now >= self.next_profile:
            self.send("profile", seconds=1, history=True)  # docs/harness.md
            self.next_profile += PROFILE_PERIOD
        for buf in self.buffers.values():
            end = buf.find(b"\n")
            if end >= 0:
                line = bytes(buf[:end])
                del buf[:end + 1]
                self.receive(json.loads(line))
                return
        delay = min(self.next_values, self.next_profile, until) - monotonic()
        for link in select.select(list(self.buffers), [], [], max(0, delay))[0]:
            data = link.recv(link.getsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF))
            if not data:
                raise ConnectionError("harness disconnected")
            self.buffers[link].extend(data)

    def press(self, script):
        request = self.send("play", script=script)
        while request in self.pending:
            self.pump(self.start + MAX_SECONDS)

    def wait_for(self, predicate, seconds, fresh=False):
        until = monotonic() + seconds
        previous = self.latest if fresh else None
        while monotonic() < until:
            if self.latest is not None and self.latest is not previous:
                previous = self.latest
                if predicate(previous["values"]):
                    return True
            self.pump(until)
        return False

    def mark(self, name, timeout=False, **details):
        if not self.latest or self.latest["mark"]:
            raise TimeoutError(f"missing snapshot for {name}")
        self.latest.update(mark=name, timeout=timeout, **details)
        self.event("mark", mark=name, timeout=timeout, sample=self.latest["t"])

    def settle(self, name):
        first = None

        def stable(values):
            nonlocal first
            try:
                if busy(values, self.scenario in OUTDOOR):
                    first = None
                    return False
                state = signature(values)
            except (KeyError, TypeError):
                first = None
                return False
            if first is None or first[1] != state:
                first = self.latest["t"], state
            return self.latest["t"] - first[0] >= STABLE

        self.mark(name, timeout=not self.wait_for(stable, SETTLE_WAIT, fresh=True))

    def arm(self):
        self.press("key L")
        armed = self.wait_for(lambda v: v.get("hills_switch_armed") is True, SWITCH_WAIT, fresh=True)
        self.event("armed", armed=armed)

    def probe(self, number):
        spawn = self.latest["values"]["hills_level"]["spawn_z"]
        self.phase(f"probe {number}")
        self.press(f"keys W {PROBE_SECONDS}")
        if not self.wait_for(lambda v: True, START_WAIT, fresh=True):
            raise TimeoutError("probe")
        self.mark(f"P{number}", spawn_z=spawn)

    def levels(self):
        self.settle("L0")
        if self.scenario == "hills-failure":
            self.phase("missing middle")
            self.press("key 2")
            failed = self.wait_for(lambda v: v["prop_stream"]["failed"] == 1, FAIL_WAIT, fresh=True)
            self.mark("F1", timeout=not failed)
            self.probe(0)
            HELD.rename(MIDDLE)
            self.phase("retry")
            self.press("key R")
            self.settle("L1")
            self.probe(1)
            return
        self.probe(0)
        # docs/mac-engine/memory.md, Switching playable levels.
        interrupt = self.scenario == "hills-levels"
        for i, key in enumerate(("2" if interrupt else "3", "2", "1"), 1):
            self.phase(f"switch {i}")
            if i == 1 and interrupt:
                self.arm()
            self.press(f"key {key}")
            self.settle(f"L{i}")
            self.probe(i)

    def travel(self):
        if self.scenario == "hills-displays":
            self.phase("displays")
            self.press("key 1")
            self.settle("D0")
            self.wait_for(lambda v: v.get("hills_switch_armed") is False
                          and v.get("hills_switch_available") is True, SWITCH_WAIT)
            self.arm()
            self.press("key 2")
            self.settle("D1")
            self.press("key 0")
        self.phase("travel")
        self.settle("R0")
        hold = str(FLY_TIME) if self.scenario == "mountains" else f"{RUN_TIME} run"

        def out(reversal=False):
            self.initial = ready(self.latest["values"])
            self.crossed = False
            largest = self.max_ticket
            for n in range(1, LEG_CAP + 1):
                self.press(f"keys W {hold}")
                if (self.max_ticket > largest if reversal else self.crossed):
                    return n
            self.event("leg_cap", phase=self.phase_name)
            return LEG_CAP

        def back(n):
            for _ in range(n):
                self.press(f"keys S {hold}")

        for i in range(1, TRIPS + 1):
            self.phase(f"out {i}")
            count = out()
            self.phase(f"back {i}")
            back(count)
            self.settle(f"A{i}")
        self.phase("reversal")
        back(out(reversal=True))
        self.settle("REV")

    def drive(self):
        self.send("speed", factor=1)  # docs/mac-engine/capture.md
        while monotonic() < self.start + WARMUP:
            self.pump(self.start + WARMUP)
        self.phase("initial")
        if self.scenario in LEVELS:
            self.levels()
        else:
            self.travel()
        self.phase("end")
        self.settle("END")


def stop(process, route, folder):
    how = "quit"
    try:
        if route:
            try:
                route.send("quit")
            except OSError:
                pass
        try:
            process.wait(timeout=QUIT_WAIT)
        except subprocess.TimeoutExpired:
            how = "SIGTERM"
            process.terminate()
            try:
                process.wait(timeout=TERM_WAIT)
            except subprocess.TimeoutExpired:
                how = "SIGKILL"
                process.kill()
                process.wait()
    finally:
        (folder / "stopped.txt").write_text(f"{process.pid} {how}\n")
        if route:
            route.flush_sample()


def run_scenario(scenario, bin_folder, session_folder):
    folder = session_folder / scenario
    folder.mkdir(parents=True)
    missing = scenario == "hills-failure"
    try:
        if missing:
            if HELD.exists():
                raise FileExistsError(HELD)
            MIDDLE.rename(HELD)
        try:
            with contextlib.ExitStack() as stack:
                route = None
                with (folder / "program.log").open("w") as log, contextlib.redirect_stdout(log):
                    process = start_program(scenario, bin_folder)
                try:
                    (folder / "pid.txt").write_text(f"{process.pid}\n")
                    route = Route(scenario, session_address(process), folder, stack)
                    route.drive()
                finally:
                    stop(process, route, folder)
        finally:
            if missing and HELD.exists():
                HELD.rename(MIDDLE)
        return judge(folder)
    except Exception:
        (folder / "tool.log").write_text(traceback.format_exc())
        return 2


def payload(data, outdoor):
    total = field(data, "combined_bytes") - field(data, "padding_bytes")
    return total if outdoor else total - field(data, "retiring_padding_bytes")


def totals_key(outdoor):
    return "route_stream" if outdoor else "prop_stream"


class Verdict:
    def __init__(self):
        self.lines = []
        self.failures = 0
        self.summary = {"measurement": "measured under load"}

    def add(self, rule, measured, limit, source, passed, warn=False):
        status = "WARN" if warn else "PASS" if passed else "FAIL"
        self.failures += status == "FAIL"
        self.lines.append(f"{status}\t{rule}\t{measured}\t{limit}\t{source}")

    @contextlib.contextmanager
    def check(self, rule, limit, source):
        def record(measured, passed, warn=False):
            self.add(rule, measured, limit, source, passed, warn)
        try:
            yield record
        except (KeyError, IndexError, TypeError):
            record("unobserved", False)

    def maximum(self, rule, numbers, limit, source):
        with self.check(rule, f"<= {limit}", source) as record:
            value = max(numbers, default=None)
            self.summary[rule] = value
            record(value, value <= limit)

    def save(self, folder):
        result = f"RESULT FAIL {self.failures}" if self.failures else "RESULT PASS"
        self.summary["result"] = result
        text = "\n".join([*self.lines, result]) + "\n"
        (folder / "summary.json").write_text(json.dumps(self.summary, indent=2) + "\n")
        (folder / "verdict.txt").write_text(text)
        print(text, end="")
        return int(bool(self.failures))


def budgets(report, snapshots, limits, outdoor):
    def bound(rule, group, keys, limit, source, peaks=True):
        groups = (group, group + "_peaks") if peaks else (group,)
        numbers = (field(v, g + "." + key) for v in snapshots for g in groups for key in keys.split())
        report.maximum(rule, numbers, limit, source)

    # docs/mac-engine/memory.md, Admission (one request per stream).
    bound("B1", "prop_stream", "reservations.requests", 1, MEMORY + ":9", False)
    bound("B2", "prop_stream_peaks", "cell_decode_bytes", limits["decode"], MEMORY + ":10", False)
    bound("B3", "prop_stream_peaks", "cell_geometry_bytes", limits["geometry"], MEMORY + ":11", False)
    bound("B4", "prop_stream", "retained_mip_bytes", limits["slots"] * limits["mips"], MEMORY + ":12-13")
    bound("B5", "prop_stream", "reservations.gpu_slot_bytes reserved_bytes", limits["slot_bytes"], MEMORY + ":13")
    bound("B6", "prop_stream", "retiring_bytes", limits["retiring"], MEMORY + ":15")
    bound("B7", "prop_stream", "uploaded_bytes", limits["copy"], MEMORY + ":16")
    bound("B8", "prop_stream_peaks", "staging_bytes", limits["slots"] * limits["geometry"],
          MEMORY + ":11-13", False)
    if outdoor:
        bound("B10", "terrain_stream", "allocated_bytes", limits["heap"], GUIDE + ":29-30")
        bound("B11", "terrain_stream", "uploaded_bytes", limits["terrain_copy"], MEMORY + ":27")
        bound("B12", "terrain_stream", "staging_bytes", limits["staging"], MEMORY + ":28")
        bound("B13", "canopy_stream", "allocated_bytes uploaded_bytes", limits["trees"], MEMORY + ":29")
    group = totals_key(outdoor)
    combined = "B14" if outdoor else "B9"
    report.maximum(combined, (payload(v[group], outdoor) for v in snapshots),
                   limits["combined"], MEMORY + ":33,42")
    if outdoor:
        bound("B15", group, "uploaded_bytes", limits["route_copy"], MEMORY + ":30")
        bound("B16", group, "live_bytes", limits["live"], MEMORY + ":31")
        bound("B17", group, "retiring_bytes", limits["route_retiring"], MEMORY + ":32")
    with report.check("B18", limits["combined"], GUIDE + ":45") as record:
        peaks = [v[group + "_peaks"] for v in snapshots]
        lower = max(payload(p, outdoor) for p in peaks)
        upper = max(field(p, "combined_bytes") for p in peaks)
        ok = lower <= limits["combined"]
        record(f"{lower}..{upper}", ok, ok and upper > limits["combined"])
        report.summary.update(peak_lower=lower, peak_upper=upper)
    report.summary.update(combined_bytes=report.summary.get(combined),
                          combined_ceiling=limits["combined"],
                          uploaded_bytes=report.summary.get("B15" if outdoor else "B7"),
                          uploaded_ceiling=limits.get("route_copy", limits["copy"]))


def bindings_and_tiles(report, snapshots):
    with report.check("T1", "= 0", GUIDE + ":107") as record:
        worst = max((field(b, key) for v in snapshots for b in field(v, "prop_stream_bindings")
                     for key in ("missing", "foreign")), default=None)
        if worst is None:
            raise KeyError("bindings")
        record(worst, worst == 0)
    with report.check("T2", "binding difference = 0", MEMORY + ":76") as record:
        worst = None
        for v in snapshots:
            active = ready(v)
            for binding in field(v, "prop_stream_bindings"):
                key = "detail" if field(binding, "slot") in active else "base"
                difference = abs(field(binding, key) - field(binding, "links"))
                worst = max(worst or 0, difference)
        if worst is None:
            raise KeyError("links")
        record(worst, worst == 0)
    with report.check("G1", "= 0", "modules/rendering/tile_streaming/sparse_texture.blood") as record:
        dropped = max(field(v, f"{key}.dropped") for v in snapshots
                      for key in ("terrain_stream", "terrain_stream_peaks"))
        report.summary["dropped_tiles"] = dropped
        record(dropped, dropped == 0)
    with report.check("G2", "0 < used <= capacity, canopy capacity > 0", MEMORY + ":39") as record:
        used = [field(v, "terrain_stream.used") for v in snapshots]
        capacity = [field(v, "terrain_stream.capacity") for v in snapshots]
        canopy = min(field(v, "canopy_stream.capacity") for v in snapshots)
        room = min(c - u for c, u in zip(capacity, used))
        record(f"min used {min(used)}, min spare {room}, min canopy {canopy}",
               min(used) > 0 and room >= 0 and canopy > 0)
    with report.check("M1", ">= 1 changed list", CHECKLIST + ":68") as record:
        first = {}
        changed = set()
        for v in snapshots:
            for cell in field(v, "prop_stream_cells"):
                if field(cell, "ready"):
                    pair = field(cell, "slot"), field(cell, "ticket")
                    mips = field(cell, "published_mips")
                    if first.setdefault(pair, mips) != mips:
                        changed.add(pair)
        if not first:
            raise KeyError("published_mips")
        record(len(changed), bool(changed))


def cancellations(report, snapshots, levels):
    cancelled = set()
    stale = set()
    bad_levels = set()
    with report.check("T3", "no cancelled pair ready later", GUIDE + ":121") as record:
        for v in snapshots:
            new = set()
            for cell in field(v, "prop_stream_cells"):
                pair = field(cell, "slot"), field(cell, "ticket")
                if field(cell, "ready") and pair in cancelled:
                    stale.add(pair)
                if field(cell, "draining"):
                    new.add(pair)
            selection = v.get("prop_stream_selection") or {}
            if selection.get("cancelled_ticket"):
                new.add((field(selection, "cancelled_slot"), selection["cancelled_ticket"]))
            cancelled.update(new)
            if levels:
                ticket = (v.get("hills_level") or {}).get("ticket")
                if any(t == ticket for _, t in cancelled):
                    bad_levels.add(ticket)
        record(sorted(stale), not stale)
    if levels:
        with report.check("T4", "no cancelled level ticket", MEMORY + ":72") as record:
            for v in snapshots:
                field(v, "hills_level.ticket")
            record(sorted(bad_levels), not bad_levels)


def settlement(report, marks, outdoor, expected):
    with report.check("Q1", "quiet without timeout", MEMORY + ":51-52") as record:
        problems = []
        for name in expected:
            sample = marks[name]
            problem = "timeout" if field(sample, "timeout") else busy(sample["values"], outdoor)
            if problem:
                problems.append(f"{name} {problem}")
        record(", ".join(problems) or "quiet", not problems)
    with report.check("Q2", "no blocked demand", MEMORY + ":52") as record:
        blocked = [name for name in expected for cell in field(marks[name], "values.prop_stream_cells")
                   if field(cell, "mip_demand.budget_blocked")]
        record(len(blocked), not blocked, bool(blocked))


def returns(report, marks, limits, displays):
    first = limits["load"]
    last = limits["keep"]
    with report.check("T5", f"{first} < distance <= {last}", MEMORY + ":53") as record:
        sets = []
        for key in ("A1", "A2", "A3"):
            cells = field(marks[key], "values.prop_stream_cells")
            sets.append({field(c, "slot"): c for c in cells if field(c, "ready")})
        distances = [field(sets[0].get(slot) or other[slot], "distance")
                     for other in sets[1:] for slot in sets[0].keys() ^ other.keys()]
        record(f"{min(distances)}..{max(distances)}" if distances else "equal",
               all(first < d <= last for d in distances))
    if displays:
        with report.check("T6", "0 to 2, cancel 1, serial +2, disarmed", MEMORY + ":57") as record:
            a, b = (field(marks[name], "values.prop_stream_selection") for name in ("D0", "D1"))
            switch = [field(a, "requested_slot"), field(a, "queued"), field(a, "active_slots"),
                      field(b, "serial") - field(a, "serial"), field(b, "requested_slot"),
                      field(b, "cancelled_slot"), field(b, "cancelled_ticket") != 0,
                      field(b, "queued"), field(b, "active_slots"),
                      field(marks["D1"], "values.hills_switch_armed")]
            record(switch, switch == [0, False, [0], 2, 2, 1, True, False, [2], False])
    with report.check("R2", "> 0", MEMORY + ":39") as record:
        count = len(ready(marks["R0"]["values"]))
        record(count, count > 0)


def advance(sample):
    return field(sample, "spawn_z") - field(sample, "values.hills_player")[2]


def levels_and_collision(report, snapshots, marks, sequence, scenario):
    # Slot order, serials and required solid counts from memory.md, Switching playable levels.
    with report.check("K1", "empty before publication, then 2,3,4", MEMORY + ":65-70") as record:
        observed = set()
        startup = set()
        for v in snapshots:
            level = field(v, "hills_level")
            count = field(v, "hills_solids")
            if level.get("slot") is None and level.get("ticket") == 0:
                # samples/hills/main.blood builds an empty world before ActiveLevel.install.
                startup.add(count)
                continue
            observed.add((field(level, "slot"), count))
        if not observed:
            raise KeyError("slot")
        record(f"startup {sorted(startup)}, slots {sorted(observed)}",
               startup <= {0} and observed <= {(0, 2), (1, 3), (2, 4)})
    with report.check("K2", f"0 < advance <= {APPROACH} m", "samples/hills/levels.blood") as record:
        steps = [advance(marks["P" + name[1:]]) for name in sequence]
        record(f"{min(steps)}..{max(steps)}", min(steps) > 0 and max(steps) <= APPROACH)
    with report.check("K3", "one serial per ticket and conversely", MEMORY + ":72") as record:
        pairs = {(field(v, "hills_level.ticket"), field(v, "hills_level.serial")) for v in snapshots}
        record(sorted(pairs), len(pairs) == len({t for t, _ in pairs}) == len({s for _, s in pairs}))
    if scenario == "hills-failure":
        with report.check("K6", "near through failure, middle after retry, both stop", MEMORY + ":72") as record:
            failed, retried = marks["F1"], marks["L1"]
            result = [field(failed, "timeout"), field(failed, "values.hills_level.slot"),
                      field(failed, "values.hills_solids"), field(failed, "values.prop_stream.failed"),
                      field(retried, "values.hills_level.slot"), field(retried, "values.hills_solids"),
                      field(retried, "values.prop_stream.failed")]
            probes = [advance(marks[key]) for key in ("P0", "P1")]
            record(result + probes, result == [False, 0, 2, 1, 1, 3, 0]
                   and all(0 < d <= APPROACH for d in probes))
    else:
        one_worker = scenario == "hills-levels-one-worker"
        delta = 1 if one_worker else 2  # hills/cells.blood, switch_display
        with report.check("K4", f"0,2,1,0 serial +1, fresh return, selection +{delta}",
                          "samples/hills/cells.blood" if one_worker else MEMORY + ":65-72") as record:
            levels = [field(marks[name], "values.hills_level") for name in sequence]
            slots = [field(level, "slot") for level in levels]
            serials = [field(level, "serial") for level in levels]
            fresh = field(levels[-1], "ticket") != field(levels[0], "ticket")
            path = "values.prop_stream_selection.serial"
            change = field(marks["L1"], path) - field(marks["L0"], path)
            record([slots, serials, fresh, change], slots == [0, 2, 1, 0] and fresh and change == delta
                   and serials == [serials[0] + i for i in range(len(sequence))])
    with report.check("G3", f"<= {SPAWN_TOLERANCE} m", MEMORY + ":72") as record:
        error = max(abs(field(marks[name], "values.hills_player")[i]
                        - field(marks[name], "values.hills_level." + key))
                    for name in sequence for i, key in enumerate(("spawn_x", "floor_y", "spawn_z")))
        record(error, error <= SPAWN_TOLERANCE)


def history(report, events, frames):
    # Keep just the intervals and row identities. History sockets can finish out of order.
    work = set()
    intervals = {}
    invalid = looks = omitted = 0
    missing = set()
    for frame in frames:
        row = frame["record"]
        pair = frame["epoch"], row["number"]
        try:
            if any(field(span, "name") == "Cell stream" for span in field(row, "rows")):
                work.add(pair)
        except (KeyError, TypeError):
            missing.add("H2")
        if not frame["after_warmup"]:
            continue
        try:
            omitted += field(row, "omitted")
            looks += field(row, "had_look")
        except (KeyError, TypeError):
            missing.add("H1")
        try:
            intervals[pair] = field(row, "cpu_us")
        except (KeyError, TypeError):
            missing.add("H2")
        try:
            render = field(row, "render")
            if not field(render, "fullscreen") or any(
                    field(render, "scene_" + axis) != field(render, "drawable_" + axis) for axis in "wh"):
                invalid += 1
        except (KeyError, TypeError):
            missing.add("H3")
    profiles = [e for e in events if e["event"] == "reply" and e["command"] == "profile"]
    with report.check("H1", "dropped, omitted, looks = 0", HISTORY + ":144") as record:
        if not profiles or not intervals or "H1" in missing:
            raise KeyError("history")
        dropped = sum(field(e, "dropped") for e in profiles)
        report.summary["history_dropped"] = dropped
        record([dropped, omitted, looks], dropped == omitted == looks == 0)
    slow = {pair for pair, us in intervals.items() if us > SLOW_US}
    attributed = sum((epoch, n) in work or (epoch, n - 1) in work for epoch, n in slow)
    report.summary.update(counted_frames=len(intervals), over_16700=sum(t > FRAME_US for t in intervals.values()),
                          attributed_over_33300=attributed, unattributed_over_33300=len(slow) - attributed,
                          largest_cpu_us=max(intervals.values(), default=None))
    with report.check("H2", "0 attributed frames over 33300 us", CHECKLIST + ":34") as record:
        if not intervals or "H2" in missing:
            raise KeyError("frames")
        record(attributed, attributed == 0)
    with report.check("H3", "0 frames outside full display", HISTORY + ":142-146") as record:
        if not intervals or "H3" in missing:
            raise KeyError("render")
        record(invalid, invalid == 0)


def judge(run_folder):
    scenario = run_folder.name
    events = list(records(run_folder / "events.jsonl"))
    if scenario not in SCENARIOS:  # a planted copy has a different folder name
        scenario = next(e["scenario"] for e in events if e["event"] == "phase")
    if scenario not in SCENARIOS:
        raise ValueError(scenario)
    outdoor = scenario in OUTDOOR
    limits = BUDGETS.get(scenario, HILLS)
    samples = list(records(run_folder / "samples.jsonl"))
    snapshots = [s["values"] for s in samples]
    marks = {s["mark"]: s for s in samples if s.get("mark")}
    log = (run_folder / "program.log").read_text(errors="replace")
    stopped = (run_folder / "stopped.txt").read_text().split()
    if not samples:
        raise ValueError("no snapshots")
    report = Verdict()
    report.summary.update(scenario=scenario, snapshots=len(samples), dropped_tiles=None)
    budgets(report, snapshots, limits, outdoor)
    if outdoor:
        bindings_and_tiles(report, snapshots)
    cancellations(report, snapshots, scenario in LEVELS)
    if scenario in LEVELS:
        sequence = ("L0", "L1") if scenario == "hills-failure" else ("L0", "L1", "L2", "L3")
        settlement(report, marks, outdoor, (*sequence, "END"))
        levels_and_collision(report, snapshots, marks, sequence, scenario)
    else:
        displays = scenario == "hills-displays"
        initial = ("D0", "D1") if displays else ()
        settlement(report, marks, outdoor, (*initial, "R0", "A1", "A2", "A3", "REV", "END"))
        returns(report, marks, limits, displays)
    if scenario == "forest":
        with report.check("K5", "constant > 0", "samples/forest/main.blood") as record:
            counts = {field(v, "forest_solids") for v in snapshots}
            record(sorted(counts), len(counts) == 1 and min(counts) > 0)
    caps = sum(e["event"] == "leg_cap" for e in events)
    report.add("R1", caps, "0 leg caps", "plan 09 S4", caps == 0)
    if scenario in ("hills-levels", "hills-displays"):
        with report.check("R3", "armed", MEMORY + ":57") as record:
            armed = [field(e, "armed") for e in events if e["event"] == "armed"]
            if not armed:
                raise KeyError("armed")
            record(armed, all(armed))
    if scenario == "hills-levels-one-worker":
        with report.check("R4", "0 available", "samples/hills/main.blood") as record:
            available = sum(field(v, "hills_switch_available") for v in snapshots)
            record(available, available == 0)
    fatal = sum(line.startswith(("Forest:", "Mountains:", "Hills:")) for line in log.splitlines())
    with report.check("R5", "0 fatal lines and quit", "samples/*/main.blood") as record:
        record(f"{fatal} {stopped[-1]}", fatal == 0 and stopped[-1] == "quit")
    history(report, events, records(run_folder / "frames.jsonl"))
    return report.save(run_folder)


def plant(kind, source, target):
    """Plan 09 S6. Copy all original data and rewrite only the first qualifying line."""
    outdoor = source.name in OUTDOOR
    limits = BUDGETS.get(source.name, HILLS)
    shutil.copytree(source, target, ignore=shutil.ignore_patterns("verdict.txt", "summary.json"))
    name = "frames.jsonl" if kind == "hitch" else "samples.jsonl"
    with (source / name).open() as original, (target / name).open("w") as copy:
        for line in original:
            item = json.loads(line)
            values = item.get("values", {})
            if kind == "budget":
                group = values[totals_key(outdoor)]
                group["combined_bytes"] += limits["combined"] - payload(group, outdoor) + 1
            elif kind == "stale" and values.get("prop_stream_bindings"):
                values["prop_stream_bindings"][0]["foreign"] = 1
            elif kind == "ground":
                values["terrain_stream"]["dropped"] = 1
            elif kind == "collision" and values.get("hills_solids") is not None:
                values["hills_solids"] = 1
            elif kind == "hitch" and item["after_warmup"]:
                item["record"]["cpu_us"] = 40_000  # plan 09 S4, hitch
                item["record"]["rows"].append(dict(lane="CPU", name="Cell stream", depth=0,
                                                   us=1, allocations=0))
            else:
                copy.write(line)
                continue
            emit(copy, **item)
            shutil.copyfileobj(original, copy)
            return 0
    raise ValueError(f"no observation for {kind}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("run", "run-all"):
        run = commands.add_parser(name)
        if name == "run":
            run.add_argument("scenario", choices=SCENARIOS)
        run.add_argument("--bin", type=Path, required=True)
        run.add_argument("--out", type=Path, required=True)
    commands.add_parser("judge").add_argument("folder", type=Path)
    fault = commands.add_parser("plant")
    fault.add_argument("kind", choices=FAULTS)
    fault.add_argument("source", type=Path)
    fault.add_argument("target", type=Path)
    args = parser.parse_args()
    if args.command == "judge":
        return judge(args.folder)
    if args.command == "plant":
        return plant(args.kind, args.source, args.target)
    if args.command == "run":
        return run_scenario(args.scenario, args.bin, args.out)
    args.out.mkdir(parents=True)
    failed = False
    with (args.out / "run-all.log").open("w") as log, open(os.devnull, "w") as quiet:
        for scenario in SCENARIOS:
            with contextlib.redirect_stdout(quiet):
                status = run_scenario(scenario, args.bin, args.out)
            failed |= status != 0
            verdict = args.out / scenario / "verdict.txt"
            result = "ERROR tool.log" if status == 2 else verdict.read_text().splitlines()[-1]
            print(scenario, result, flush=True)
            print(scenario, result, file=log, flush=True)
    return int(failed)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        traceback.print_exc()
        sys.exit(2)
