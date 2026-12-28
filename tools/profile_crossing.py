#!/usr/bin/env python3
"""Compare one worker with the adaptive pool on one Forest crossing.

Only capture launches Forest. Plan lists the possible starts. Report can be
repeated on the saved JSON alone, including after adding the visual answer.
"""
import argparse
import json
import math
import os
from pathlib import Path
import select
import socket
import statistics
import subprocess
import sys
import time
from contextlib import contextmanager

ARGUMENTS = "--dense --materials --waves --fog --particles --props".split()  # checklist.md T1, Forest
SET_ENVIRONMENT = {  # docs/mac-engine/capture.md, baseline
    "HEMOGLOBINE_GRAPHICS": "metal", "HEMOGLOBINE_HARNESS": "window",
    "HEMOGLOBINE_QUALITY": "high", "HEMOGLOBINE_FULL_DISPLAY": "1",
}
ONE_WORKER = {"BLOOD_THREADS": "1"}  # docs/mac-engine/capture.md, baseline
WORKING_FOLDER = Path(__file__).resolve().parents[1] / "samples/forest"  # docs/mac-engine/changes.md
SESSION_FOLDER = Path.home() / "Library/Caches/hemoglobine/sessions"  # modules/app/harness/session.blood
WARM_UP_SECONDS = 10  # docs/mac-engine/checklist.md, baseline
PAIR_COUNT = 4  # docs/mac-engine/checklist.md, worker comparison
PROFILE_SECONDS = 1.0  # docs/mac-engine/capture.md, history interval
PROFILE_STAGGER_SECONDS = 0.5  # no source
SAMPLE_SECONDS = 0.5  # no source
QUIET_SAMPLES = 3  # no source
SETTLE_LIMIT_SECONDS = 30  # no source
SESSION_LIMIT_SECONDS = 300  # no source
ANSWER_LIMIT_SECONDS = 10  # no source
QUIT_LIMIT_SECONDS = 20  # no source
WALK_LIMIT_SECONDS = 75  # (120 m in forest/land.blood - one 7.5 m band) / 1.5 m/s in character_body.blood
GUARD_SECONDS = 2 * SAMPLE_SECONDS  # plan 08 S7, two sample intervals
DETAIL_METRES = 40.0  # samples/forest/main.blood and application/outdoor_cells.blood
OUTER_BAND_METRES = 55.0  # docs/mac-engine/changes.md, detail bands
RATIO_LIMIT = 0.80  # docs/mac-engine/checklist.md, 20% saving
POLL_SECONDS = 0.1  # plan 08 S7, session polling
TERMINATE_SECONDS = 5  # plan 08 S7, shutdown
RECEIVE_BYTES = 1 << 16  # tools/reflection_refresh.py, Game.ask
LINE_BYTES = 16_000_000  # modules/app/harness/server.blood, MAX_LINE_BYTES
DIRECTIONS = (("W", "S"), ("S", "W"), ("A", "D"), ("D", "A"))  # plan 08 S7, route search
MODES = ("one", "adaptive")  # tools/profile_workers.py, alternating pairs
RUN_COUNT = PAIR_COUNT * len(MODES)
PROFILE = {"seconds": PROFILE_SECONDS, "history": True}  # docs/harness.md
VALUES = {"names": ["prop_stream", "prop_stream_cells", "prop_stream_bindings",
                    "prop_stream_retiring"]}  # application/level_stream.blood
STAGES = (  # plan 08 S7, frame history rows
    "Simulation", "Shadows", "Instance update and row copies", "Views elapsed",
    "Cull CPU sum", "Sort CPU sum", "Merge elapsed", "List and bone uploads",
    "Render", "Light", "Overlay", "Recording elapsed", "Frame submit",
    "Queue wait and pass readback", "Next drawable",
)
LOAD_NOTE = "measured under load"  # L1 machine record
ERRORS = (OSError, ValueError, RuntimeError, KeyError, TypeError)


def read(path):
    return json.loads(path.read_text())


def save(path, value):
    temporary = path.with_suffix(".tmp")
    with temporary.open("w") as output:
        json.dump(value, output, separators=(",", ":"), allow_nan=False)
        output.write("\n")
    temporary.replace(path)


def pairs():
    for pair in range(1, PAIR_COUNT + 1):
        for mode in MODES if pair % 2 else reversed(MODES):
            yield pair, mode


def environment(mode):
    removed = sorted(key for key in os.environ if key == "BLOOD_THREADS" or key.startswith("HEMOGLOBINE_"))
    added = SET_ENVIRONMENT.copy()
    if mode == "one":
        added.update(ONE_WORKER)
    return added, removed


def completed(path):
    return path.exists() and read(path).get("invalid") == []


def plan_command(args):
    def show(name, mode):
        added, removed = environment(mode)
        settings = " ".join(f"{key}={value}" for key, value in added.items())
        print(f"{name} cwd={WORKING_FOLDER} unset={removed} {settings} {args.program} {' '.join(ARGUMENTS)}")

    if not (args.folder / "route.json").exists():
        print("Calibration until a route is found. Return trials require a candidate.")
        for key, opposite in DIRECTIONS:
            show(f"calibration-{key}", "adaptive")
            show(f"calibration-{key}-{opposite} if needed", "adaptive")
    print("Crossings in order. An invalid run repeats once with the same settings.")
    for pair, mode in pairs():
        name = f"{pair}-{mode}"
        if not completed(args.folder / "runs" / f"{name}.json"):
            show(name, mode)
    return 0


def connect(path):
    link = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    try:
        link.settimeout(ANSWER_LIMIT_SECONDS)
        link.connect(path)
        # LocalConnection.flush retries short writes once per game loop.
        # Leave room for a complete history when the OS permits it.
        size = LINE_BYTES
        while size > link.getsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF):
            try:
                link.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, size)
                break
            except OSError:
                size //= 2
        return link
    except BaseException:
        link.close()
        raise


class Harness:
    """A single reader matches delayed play and overlapping histories by id."""

    def __init__(self, path, started):
        self.path = path
        self.link = connect(path)
        self.started = started
        self.serial = 0
        self.pending = {}
        self.buffers = {self.link: bytearray()}
        self.histories = {}

    def close(self):
        for link in self.buffers:
            link.close()

    def send(self, command, arguments, duration=0):
        self.serial += 1
        line = json.dumps(dict(id=self.serial, command=command, arguments=arguments))
        self.pending[self.serial] = command, time.monotonic() + duration + ANSWER_LIMIT_SECONDS
        link = self.link
        if command == "profile":
            # Server.receive flushes each client independently. A partly sent
            # history must not block play, values or another history.
            link = next((s for s in self.buffers if s != self.link and s not in self.histories.values()), None)
            if link is None:
                link = connect(self.path)
                self.buffers[link] = bytearray()
            self.histories[self.serial] = link
        link.sendall((line + "\n").encode())
        return self.serial

    def receive(self, until=None):
        """Return one reply, or None when it is time to send another request."""
        while True:
            ticket = min(self.pending, key=lambda i: self.pending[i][1])
            command, deadline = self.pending[ticket]
            now = time.monotonic()
            if now >= deadline:
                partial = len(self.buffers[self.histories.get(ticket, self.link)])
                raise RuntimeError(f"{command} {ticket} timed out with {partial} bytes of a reply")
            buffer = next((data for data in self.buffers.values() if b"\n" in data), None)
            if buffer is None:
                stop = deadline if until is None else min(deadline, until)
                ready = select.select(list(self.buffers), [], [], max(0, stop - now))[0]
                if not ready:
                    if until is not None and until < deadline:
                        return None
                    continue
                for link in ready:
                    chunk = link.recv(RECEIVE_BYTES)
                    if not chunk:
                        raise RuntimeError(f"socket closed during {command}")
                    self.buffers[link].extend(chunk)
                continue
            end = buffer.index(b"\n")
            message = json.loads(buffer[:end])
            del buffer[:end + 1]
            self.histories.pop(message.get("id"), None)
            if "event" in message:
                continue
            if message["id"] not in self.pending:  # abandoned on shutdown
                continue
            command, _ = self.pending.pop(message["id"])
            if message.get("error") is not None:
                raise RuntimeError(f"{command}: {message['error']}")
            return command, message.get("result")

    def ask(self, command, arguments, duration=0):
        ticket = self.send(command, arguments, duration)
        while ticket in self.pending:
            _, result = self.receive()
        return result

    def sample(self):
        values = self.ask("values", VALUES)
        return {"t": time.monotonic() - self.started, "values": values}

    def walk(self, key, seconds, profile=False, pictures=None):
        print(f"  walk {key} {seconds}s", flush=True)
        if profile:
            self.send("profile", PROFILE)
        start = time.monotonic()
        self.send("play", {"script": f"keys {key} {seconds}"}, seconds)
        samples, frames = [], {}
        photos = []
        # L1 action 5. Sample the walk at departure, midway and on approach.
        # Use the existing guard at either end. The profiler marks these
        # intervals had_look so they never enter the worker comparison.
        shots = [GUARD_SECONDS, seconds / 2, seconds - GUARD_SECONDS] if pictures else []
        smallest = None
        walking = True
        next_sample = start + SAMPLE_SECONDS
        next_profile = start + PROFILE_STAGGER_SECONDS
        while self.pending:
            due = min(next_sample, next_profile) if profile else next_sample
            reply = self.receive(due if walking else None)
            if reply is None:
                now = time.monotonic()
                if profile and now >= next_profile:
                    self.send("profile", PROFILE)
                    next_profile += PROFILE_STAGGER_SECONDS
                if now >= next_sample:
                    self.send("values", VALUES)
                    next_sample += SAMPLE_SECONDS
                if shots and now - start >= shots[0]:
                    self.send("look", {"with_interface": True})
                    shots.pop(0)
                continue
            command, result = reply
            if command == "play":
                walking = False
            elif command == "look":
                try:
                    photos.append(read_surface(result))
                finally:
                    self.send("release", {"surface": result["surface"]})
            elif command == "values":
                origin = self.started if profile else start
                samples.append({"t": time.monotonic() - origin, "values": result})
            elif command == "profile":
                if (result.get("dropped") or 0) > 0:
                    raise RuntimeError(f"{key} dropped {result['dropped']} frames")
                batch = result.get("frames") or []
                if not batch:
                    raise RuntimeError(f"{key} empty history")
                first = min(frame["number"] for frame in batch)
                if smallest is not None and first < smallest:
                    raise RuntimeError(f"{key} frame numbers went backwards {smallest} to {first}")
                smallest = first
                # Later replies can complete pending GPU measurements.
                frames.update((frame["number"], frame) for frame in batch)
        numbers = sorted(frames)
        if profile and (not numbers or len(numbers) != numbers[-1] - numbers[0] + 1):
            raise RuntimeError(f"{key} missing frames or gap in frame numbers")
        for index, photo in enumerate(photos):
            write_picture(pictures[0], f"{pictures[1]}-{key}-{index}", photo)
        return {"samples": samples, "frames": [frames[n] for n in numbers]}

    def stand(self):
        start = time.monotonic()
        samples, quiet = [], 0
        while quiet < QUIET_SAMPLES:
            due = (len(samples) + 1) * SAMPLE_SECONDS
            if due > SETTLE_LIMIT_SECONDS or time.monotonic() - start >= SETTLE_LIMIT_SECONDS:
                break
            time.sleep(max(0, start + due - time.monotonic()))
            samples.append(self.sample())
            quiet = quiet + 1 if settled(samples[-1]) else 0
        print(f"  stand settled={quiet == QUIET_SAMPLES}", flush=True)
        return {"settled": quiet == QUIET_SAMPLES, "seconds": time.monotonic() - start, "samples": samples}


def display_ok(render):
    return (render.get("fullscreen") is True
            and all(render.get("scene_" + axis) is not None
                    and render["scene_" + axis] == render.get("drawable_" + axis) for axis in "wh"))


def width_ok(mode, width):
    return width == 1 if mode == "one" else (width or 0) >= 2


def stop_program(process):
    try:
        return process.wait(QUIT_LIMIT_SECONDS)
    except subprocess.TimeoutExpired:
        process.terminate()
        try:
            return process.wait(TERMINATE_SECONDS)
        except subprocess.TimeoutExpired:
            process.kill()
            return process.wait()


@contextmanager
def start_program(args, name, run):
    added, removed = environment(run["mode"])
    env = os.environ.copy()
    for key in removed:
        del env[key]
    env.update(added)
    run.update(program=str(args.program), arguments=ARGUMENTS, environment=added,
               removed_environment=removed, preflight=None, exit_status=None)
    log = args.folder / "logs" / f"{name}.log"
    with log.open("w") as output:
        started = time.monotonic()
        process = subprocess.Popen([str(args.program), *ARGUMENTS], cwd=WORKING_FOLDER,
                                   env=env, stdout=output, stderr=subprocess.STDOUT)
        game = None
        try:
            print(f"{name} pid={process.pid}", flush=True)
            info = SESSION_FOLDER / f"{process.pid}.json"
            while not info.exists():
                if process.poll() is not None:
                    raise RuntimeError(f"Forest exited during startup, see {log}")
                if time.monotonic() - started >= SESSION_LIMIT_SECONDS:
                    raise RuntimeError(f"session timed out, see {log}")
                time.sleep(POLL_SECONDS)
            game = Harness(read(info)["socket"], started)
            run["receive_bytes"] = game.link.getsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF)
            game.ask("introduce", {"name": "profile_crossing"})
            game.ask("speed", {"factor": 1})
            time.sleep(WARM_UP_SECONDS)
            history = game.ask("profile", PROFILE)
            frames = history.get("frames") or []
            render = frames[-1].get("render") if frames else None
            run["preflight"] = render
            if history.get("dropped"):
                raise RuntimeError(f"preflight dropped {history['dropped']} frames")
            if not render or not display_ok(render) or not width_ok(run["mode"], render.get("pool_width")):
                raise RuntimeError(f"invalid preflight: {render}")
            yield game
        finally:
            try:
                if game is not None and process.poll() is None:
                    game.pending.clear()
                    game.ask("quit", {})
            except ERRORS as error:
                run["invalid"].append(f"quit: {error}")
            finally:
                if game is not None:
                    game.close()
                run["exit_status"] = stop_program(process)
                if run["exit_status"]:
                    run["invalid"].append(f"exit status {run['exit_status']}")


def cells(sample):
    return sample["values"].get("prop_stream_cells") or []


def bindings(sample):
    return sample["values"].get("prop_stream_bindings") or []


def followed(items, slot):
    return next((item for item in items if item["slot"] == slot), None)


def settled(sample):
    values = sample["values"]
    stream = values.get("prop_stream") or {}
    counters = ("loading", "refining", "failed", "staging_bytes", "uploaded_bytes",
                "retiring_bytes", "retiring_padding_bytes")
    return (all(stream.get(key) == 0 for key in counters)
            and (stream.get("reservations") or {}).get("requests") == 0
            and stream.get("draining") is False and stream.get("waiting_for_gpu") is False
            and not values.get("prop_stream_retiring")
            and all(cell.get("ready") is True and cell.get("pending_mip") is None
                    and (cell.get("mip_demand") or {}).get("mismatched_maps") == 0
                    for cell in cells(sample) if cell.get("selected")))


def candidate(initial, samples):
    known = {cell["slot"] for cell in cells(initial)}
    first = {}
    reached = {}
    for sample in samples:
        for cell in cells(sample):
            slot, distance = cell["slot"], cell["distance"]
            if slot in known:
                continue
            if first.setdefault(slot, distance) > OUTER_BAND_METRES and distance < DETAIL_METRES:
                reached.setdefault(slot, sample["t"])
    return min(((t, slot) for slot, t in reached.items()), default=None)


def find_route(args):
    for key, opposite in DIRECTIONS:
        name = f"calibration-{key}"
        path = args.folder / f"{name}.json"
        trial = {"mode": "adaptive", "invalid": []}
        data = {"outbound": trial}
        try:
            with start_program(args, name, trial) as game:
                trial["start_sample"] = game.sample()
                trial["samples"] = game.walk(key, WALK_LIMIT_SECONDS)["samples"]
            save(path, data)
            if trial["invalid"]:
                raise RuntimeError(str(trial["invalid"]))
            found = candidate(trial["start_sample"], trial["samples"])
            if found is None:
                continue
            t_in, slot = found
            seconds = math.ceil(t_in + GUARD_SECONDS)
            trial = {"mode": "adaptive", "invalid": []}
            data["return"] = trial
            with start_program(args, f"{name}-{opposite}", trial) as game:
                game.ask("play", {"script": f"keys {key} {seconds}"}, seconds)
                trial["w1"] = game.stand()
                trial["samples"] = game.walk(opposite, seconds + WALK_LIMIT_SECONDS)["samples"]
            if trial["invalid"]:
                raise RuntimeError(str(trial["invalid"]))
            t_out = next((s["t"] for s in trial["samples"] if followed(cells(s), slot) is None), None)
            if t_out is not None:
                route = dict(forward_key=key, forward_seconds=seconds, reverse_key=opposite,
                             reverse_seconds=math.ceil(t_out + GUARD_SECONDS), slot=slot, t_in=t_in, t_out=t_out)
                save(args.folder / "route.json", route)
                print("Route", route, flush=True)
                return route
        except ERRORS as error:
            trial["invalid"].append(str(error))
            raise
        finally:
            save(path, data)
    return None


def valid_frame(frame):
    render = frame.get("render")
    return (render is not None and frame.get("window") is not None and frame.get("had_look") is False
            and frame.get("omitted") == 0 and render.get("omitted") == 0
            and display_ok(render) and render.get("rate_reduction") == 0)


def picture(game, folder, name):
    """L1 visual evidence from Forest's own player camera, outside profile intervals."""
    answer = game.ask("look", {"with_interface": True})
    try:
        photo = read_surface(answer)
    finally:
        game.ask("release", {"surface": answer["surface"]})
    write_picture(folder, name, photo)


def read_surface(answer):
    import ctypes as c

    # Read the harness BGRA surface as in tools/reflection_refresh.py, picture().
    framework = "/System/Library/Frameworks"
    io = c.CDLL(f"{framework}/IOSurface.framework/IOSurface")
    cf = c.CDLL(f"{framework}/CoreFoundation.framework/CoreFoundation")
    io.IOSurfaceLookup.restype = io.IOSurfaceGetBaseAddress.restype = c.c_void_p
    io.IOSurfaceGetBytesPerRow.restype = c.c_size_t
    number = answer["surface"]
    surface = c.c_void_p(io.IOSurfaceLookup(c.c_uint32(number)))
    if not surface:
        raise RuntimeError("No player camera surface")
    try:
        read_only = 1  # kIOSurfaceLockReadOnly
        if io.IOSurfaceLock(surface, read_only, None):
            raise RuntimeError("Cannot lock player camera surface")
        try:
            base, stride = io.IOSurfaceGetBaseAddress(surface), io.IOSurfaceGetBytesPerRow(surface)
            w, h = answer["width"], answer["height"]
            if not base or stride < 4 * w:
                raise RuntimeError("Invalid BGRA surface")
            return w, h, b"".join(c.string_at(base + row * stride, 4 * w) for row in range(h))
        finally:
            io.IOSurfaceUnlock(surface, read_only, None)
    finally:
        cf.CFRelease(surface)


def write_picture(folder, name, photo):
    import struct
    import zlib
    w, h, bgra = photo

    # PNG specification, truecolour (type 2), 8 bits per channel, filter None.
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    rgb = bytearray(3 * w * h)
    rgb[0::3], rgb[1::3], rgb[2::3] = bgra[2::4], bgra[1::4], bgra[0::4]
    rows = b"".join(b"\0" + rgb[i:i + 3 * w] for i in range(0, len(rgb), 3 * w))
    header = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    folder.mkdir(exist_ok=True)
    (folder / f"{name}.png").write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
                                         + chunk(b"IDAT", zlib.compress(rows, zlib.Z_BEST_SPEED))
                                         + chunk(b"IEND", b""))


def run_crossing(args, route, pair, mode, name):
    run = dict(mode=mode, pair=pair, route=route, invalid=[])
    try:
        with start_program(args, name, run) as game:
            pictures = pair == PAIR_COUNT and sys.platform == "darwin"
            run["start_sample"] = game.sample()
            if pictures:
                picture(game, args.folder / "pictures", name + "-start")
            for direction, waypoint in (("forward", "w1"), ("reverse", "w2")):
                walk = game.walk(route[direction + "_key"], route[direction + "_seconds"], profile=True,
                                 pictures=(args.folder / "pictures", name) if pictures else None)
                run[direction] = walk
                for frame in walk["frames"]:
                    render = frame.get("render")
                    if render is not None and (not display_ok(render) or render.get("rate_reduction") != 0):
                        run["invalid"].append(f"{direction} frame {frame['number']} fullscreen, size or rate")
                        break
                run[waypoint] = game.stand()
                if pictures:
                    picture(game, args.folder / "pictures", name + "-" + waypoint)
    except ERRORS as error:
        run["invalid"].append(str(error))
    return run


def capture_command(args):
    for subfolder in ("runs", "logs"):
        (args.folder / subfolder).mkdir(parents=True, exist_ok=True)
    route_file = args.folder / "route.json"
    try:
        route = read(route_file) if route_file.exists() else find_route(args)
    except ERRORS as error:
        print(f"Calibration invalid: {error}", file=sys.stderr)
        return 3
    if route is None:
        print("No route found", file=sys.stderr)
        return 4
    for pair, mode in pairs():
        name = f"{pair}-{mode}"
        path = args.folder / "runs" / f"{name}.json"
        if completed(path):
            continue
        for attempt in ("", ".retry"):
            if path.exists():
                backup = path.with_suffix(".invalid.json")
                if backup.exists():
                    backup = path.with_suffix(f".{time.time_ns()}.invalid.json")
                path.rename(backup)
            log_name = name + attempt
            if (args.folder / "logs" / f"{log_name}.log").exists():
                log_name += f".{time.time_ns()}"
            run = run_crossing(args, route, pair, mode, log_name)
            save(path, run)
            if not run["invalid"]:
                break
            print(f"{name} invalid: {run['invalid']}", flush=True)
        else:
            return 3
    return report_command(args)


def metrics(frame):
    rows = {}
    active = 0
    for row in frame.get("rows") or []:
        if row["depth"] == 0:
            rows.setdefault(row["name"], row["us"])
        if row["name"].startswith("Recording on worker ") and row["us"] > 0:
            active += 1
    values = {stage: rows.get(stage, 0) for stage in STAGES}
    values["cpu_us"] = frame["cpu_us"]
    values["R"] = max(0, frame["cpu_us"] - values["Simulation"]
                      - values["Queue wait and pass readback"] - values["Next drawable"])
    if frame["window"].get("gpu_valid") is True:
        values["gpu_us"] = frame["gpu_us"]
    values["active recording workers"] = active
    values["distinct view threads"] = len({p["thread"] for p in frame["render"].get("view_parts") or []})
    return values


def bound(sample, slot, kind):
    binding = followed(bindings(sample), slot)
    return binding is not None and binding.get("links") is not None and binding.get(kind) == binding["links"]


def detail(run, slot):
    one, two = run["w1"]["samples"][-1], run["w2"]["samples"][-1]
    cell = followed(cells(one), slot) or {}
    demand = cell.get("mip_demand") or {}
    evicted = followed(cells(two), slot) is None
    passed = (run["w1"]["settled"] and run["w2"]["settled"] and bound(run["start_sample"], slot, "base")
              and cell.get("ready") and cell["distance"] < DETAIL_METRES
              and demand.get("requested_level") == 0 and demand.get("mismatched_maps") == 0
              and demand.get("budget_blocked") is False and cell.get("pending_mip") is None
              and bound(one, slot, "detail") and evicted and bound(two, slot, "base"))
    last, mismatch, bad = None, 0, None
    for part in ("start_sample", "forward", "w1", "reverse", "w2"):
        samples = [run[part]] if part == "start_sample" else run[part]["samples"]
        for sample in samples:
            seen = followed(cells(sample), slot)
            if seen is not None:
                last = seen.get("published_mips")
                if part in ("forward", "reverse") and ((seen.get("mip_demand") or {}).get("mismatched_maps") or 0) > 0:
                    mismatch += 1
            if bad is None:
                for binding in bindings(sample):
                    if binding.get("missing") != 0 or binding.get("foreign") != 0:
                        bad = dict(t=sample["t"], binding=binding)
                        break
    return dict(passed=bool(passed), mips=cell.get("published_mips"), distance=cell.get("distance"),
                evicted=evicted, last=last, mismatch=mismatch, bad=bad)


def summarize(run, slot, filename):
    mode = run["mode"]
    series, issues = {}, []
    frames = excluded = busy = count = overlap = zero = broken = 0
    workers = True
    for part in ("forward", "reverse"):
        # The harness resets history between walks. Compare adjacent numbers
        # only within one uninterrupted history in one process.
        previous = {}
        for frame in run[part]["frames"]:
            if not valid_frame(frame):
                excluded += 1
                continue
            frames += 1
            values = metrics(frame)
            for name, value in values.items():
                series.setdefault(name, []).append(value)
            workers &= width_ok(mode, frame["render"].get("pool_width"))
            if mode == "one":
                workers &= values["active recording workers"] <= 1 and values["distinct view threads"] <= 1
            submit = frame.get("submit")
            if submit is None:
                continue
            count += 1
            busy += submit.get("gpu_busy_at_next_start") is True
            number = frame["number"]
            end = submit.get("recording_end_ns") or 0
            start = submit.get("submit_start_ns") or 0
            finish = submit.get("submit_end_ns") or 0
            late = end > start
            unordered = not (start <= finish <= (submit.get("next_start_ns") or 0)) or end < previous.get(number - 1, 0)
            previous[number] = finish
            overlap += late
            zero += end == 0
            broken += unordered
            if late or end == 0 or unordered:
                issues.append(dict(file=filename, segment=part, number=number, submit=submit,
                                   late=late, clock=unordered or end == 0))
    medians = {key: statistics.median(data) for key, data in series.items()}
    return dict(pair=run["pair"], mode=mode, frames=frames, excluded=excluded, cpu=series.get("cpu_us", []), medians=medians,
                workers=workers and frames > 0, busy=busy, count=count, overlap=overlap, zero=zero,
                broken=broken, issues=issues, texture=detail(run, slot), w1=run["w1"]["seconds"],
                w2=run["w2"]["seconds"], status=run["exit_status"], removed=len(run["removed_environment"]))


def number(value):
    return "n/a" if value is None else f"{value:.3f}"


def ratio(a, b):
    return b / a if a and b is not None else None


def mode_values(runs):
    stages = {}
    names = ("R", "cpu_us", "gpu_us", *STAGES, "active recording workers", "distinct view threads")
    for name in names:
        values = [run["medians"].get(name) for run in runs]
        stages[name] = statistics.median(values) if len(values) == PAIR_COUNT and None not in values else None
    cpu = sorted(v for run in runs for v in run["cpu"])
    # Nearest-rank 95th percentile over the mode's frames, plan 08 S7.
    stages["cpu_us p95"] = cpu[math.ceil(0.95 * len(cpu)) - 1] if cpu else None
    stages["cpu_us max"] = max(cpu, default=None)
    return stages


def table(title, headers, rows):
    def line(values):
        return "| " + " | ".join(map(str, values)) + " |"
    return ["", "## " + title, "", line(headers), line(["---"] * len(headers)), *(line(row) for row in rows)]


def verdicts(runs, under_load):
    lines = []

    def check(ok, message):
        lines.append(("PASS " if ok else "FAIL ") + message)

    def total(key, group=runs):
        return sum(run[key] for run in group)

    def percent(group):
        return f"{100 * total('busy', group) / total('frames', group):.2f}%" if total("frames", group) else "n/a"

    one, adaptive = ([run for run in runs if run["mode"] == mode] for mode in MODES)
    a, b = mode_values(one), mode_values(adaptive)
    complete = len(runs) == RUN_COUNT
    check(complete, f"D4 valid runs {len(runs)} of {RUN_COUNT}")
    check(complete and all(run["workers"] for run in runs), "D5 worker modes")
    speed = ratio(a["R"], b["R"])
    lines.append(f"RATIO renderer_cpu_us one={number(a['R'])} adaptive={number(b['R'])} adaptive/one={number(speed)}")
    note = " (under load, not an acceptance)" if under_load else ""
    check(speed is not None and speed <= RATIO_LIMIT, f"D6 renderer CPU ratio <= {RATIO_LIMIT:.2f}{note}")
    check(total("count") > 0 and not (total("overlap") or total("zero") or total("broken")),
          f"D7 recording overlap {total('overlap')} of {total('count')} frames")
    lines.append(f"INFO D8 gpu busy at next start one={percent(one)} adaptive={percent(adaptive)}")
    textures = [r["texture"] for r in runs]
    settled_count = sum(item["passed"] for item in textures)
    check(settled_count == RUN_COUNT, f"D9 detail settled {settled_count} of {RUN_COUNT}")
    check(complete and all(t["mips"] is not None and t["mips"] == textures[0]["mips"] and t["evicted"]
                           for t in textures), "D10 detail parity")
    check(complete and all(t["bad"] is None for t in textures), "D11 bindings")
    lines.append(f"D7 missing recording ends Z={total('zero')} clock violations C={total('broken')}")
    lines += table("Stages", ("Stage (µs except counts)", "One", "Adaptive", "Adaptive/one"),
                   [(key, number(a[key]), number(b[key]), number(ratio(a[key], b[key]))) for key in a])
    lines += table("Runs", ("Pair", "Mode", "Frames", "Left out", "R µs", "CPU µs", "W1 s", "W2 s",
                            "W1 m", "Exit", "Unset"),
                   [(r["pair"], r["mode"], r["frames"], r["excluded"], number(r["medians"].get("R")),
                     number(r["medians"].get("cpu_us")), number(r["w1"]), number(r["w2"]),
                     number(r["texture"]["distance"]), r["status"], r["removed"]) for r in runs])
    lines += table("Texture detail", ("Pair", "Mode", "W1 mips", "Last mips before eviction", "Mismatched samples"),
                   [(r["pair"], r["mode"], r["texture"]["mips"], r["texture"]["last"],
                     r["texture"]["mismatch"]) for r in runs])
    for kind in ("late", "clock"):
        issues = [item for run in runs for item in run["issues"] if item[kind]]
        lines.extend(json.dumps(item) for item in issues[:5])  # S12 first five records
    for run in runs:
        if run["texture"]["bad"]:
            lines.append(f"{run['pair']}-{run['mode']}.json " + json.dumps(run["texture"]["bad"]))
            break
    return lines


def report_command(args):
    folder = args.folder
    files = [(pair, mode, folder / "runs" / f"{pair}-{mode}.json") for pair, mode in pairs()]
    if not any(path.exists() for _, _, path in files):
        print("No run file", file=sys.stderr)
        return 2
    route = read(folder / "route.json")
    header = []
    for name in ("base-revision.txt", "SHA256SUMS", "machine.txt", "look.txt", "route.json"):
        if (folder / name).exists():
            header.append((folder / name).read_text().rstrip("\n"))
    runs = []
    for pair, mode, path in files:
        if not path.exists():
            print(f"{path.name} missing", file=sys.stderr)
            continue
        run = read(path)
        if run.get("invalid") != [] or run.get("mode") != mode or run.get("pair") != pair or run.get("route") != route:
            print(f"{path.name} invalid or inconsistent with route and pair: {run.get('invalid')}", file=sys.stderr)
            continue
        runs.append(summarize(run, route["slot"], path.name))
        del run
    lines = verdicts(runs, any(LOAD_NOTE in item for item in header))
    print("\n".join(lines))
    (folder / "results.md").write_text("\n".join([*header, "", *lines]) + "\n")
    return int(any(line.startswith("FAIL ") for line in lines))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(required=True)
    for name, handler in (("plan", plan_command), ("capture", capture_command), ("report", report_command)):
        command = commands.add_parser(name)
        command.add_argument("folder", type=Path)
        if name != "report":
            command.add_argument("--program", type=lambda path: Path(path).resolve(), required=True)
        command.set_defaults(handler=handler)
    args = parser.parse_args()
    return args.handler(args)


if __name__ == "__main__":
    sys.exit(main())
