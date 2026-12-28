#!/usr/bin/env python3
"""Measures how Room refreshes its room reflections: tools/reflection_refresh.py OUT

Only a person starts it. It opens Room twice in a full-screen window, first with --reflection-burst and then with
--reflection-spread. In each it switches the lamp, the clock, the door, a table and the light of the harness, and
writes what Room measured into the folder OUT. At the end it asks two questions about what the person saw.
It needs samples/room/out/room. docs/guide/picture.md, section Reflections, says what the numbers mean.
On macOS with cjpeg, REFLECTION_PICTURES=1 repeats the spread changes for pictures after scoring.
OUT --material runs the separate probe-only table colour and motion check.
OUT --cost compares local probes and local screen tracing at the original ray count.
"""
import json
import os
import re
import socket
import statistics
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ROOM = ROOT / "samples" / "room"
STALL_NS = 33_300_000  # docs/mac-engine/checklist.md:34, 99% of frames within 33.3 ms
FRAME_NS = 16_700_000  # docs/mac-engine/checklist.md:34, 95% of frames within 16.7 ms
WARM_UP_SECONDS = 10.0  # docs/mac-engine/checklist.md:33, a 10-second warm-up
WAIT_SECONDS = 20.0  # no source: how long a row waits for a refresh
START_SECONDS = 180  # no source: how long Room gets to open its socket
MOVE_METERS = 0.5  # no source: any offset other than zero changes the instance row
NIGHT_HOUR = 22.5  # samples/room/main.blood, HOUR_PRESETS[3]
NAMES = [
    "reflection_faces", "reflection_refreshes", "reflection_last_ns", "reflection_failed", "reflection_profile",
    "reflection_steps", "reflection_step_max_ns", "reflection_interval_max_ns", "reflection_restarts",
    "reflection_capturing", "reflection_spread", "frame_interval_ns", "reflection_quality", "lamp_on", "door_open",
    "reflection_budget_percent", "reflection_budget_frames", "reflection_game_cpu_ns", "reflection_game_gpu_ns",
    "reflection_gpu_ns", "reflection_trace_steps", "reflection_pixels",
]
ROWS = ["lamp_off", "lamp_on", "hour_noon", "hour_morning", "door_1", "door_2", "object_move", "object_free", "rendering_hour", "rendering_reset"]


class Game:
    def __init__(self, pid):
        info = Path.home() / "Library/Caches/hemoglobine/sessions" / f"{pid}.json"
        self.link = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.link.connect(json.loads(info.read_text())["socket"])
        self.buffer = b""
        self.number = 0

    def ask(self, command, arguments=None, timeout=180.0):
        self.number += 1
        line = json.dumps({"id": self.number, "command": command, "arguments": arguments or {}}) + "\n"
        self.link.settimeout(timeout)
        self.link.sendall(line.encode())
        while True:
            while b"\n" not in self.buffer:
                chunk = self.link.recv(1 << 16)
                if not chunk:
                    raise SystemExit("FAIL Room closed the connection")
                self.buffer += chunk
            raw, self.buffer = self.buffer.split(b"\n", 1)
            answer = json.loads(raw)
            if answer.get("id") != self.number:
                continue
            if "error" in answer:
                raise SystemExit(f"FAIL {command}: {answer['error']}")
            return answer["result"]


def measurements(row):
    # Preserve numeric fields for readers of the session files.
    if os.environ.get("REFLECTION_UNDER_LOAD"):
        row["timings"] = "measured under load"
    return row


def values(game):
    return game.ask("values", {"names": NAMES})


def advance(game, seconds):
    return game.ask("run", {"seconds": seconds, "fast": False, "hold": False})


def face_cost(profile):
    faces = (profile or {}).get("faces") or []
    costs = [face["encode_ns"] + (face.get("gpu_ns") or 0) for face in faces]
    return max(costs) if costs else None


def trigger(game, row, before, state):
    """Changes the scene. False means that the change did not happen."""
    if row in ("lamp_off", "lamp_on"):
        game.ask("play", {"script": "key F"})
        return values(game).get("lamp_on") != before.get("lamp_on")
    if row == "hour_noon":
        game.ask("play", {"script": "key 2"})
        return True
    if row == "hour_morning":
        game.ask("play", {"script": "key 1"})
        return True
    if row in ("door_1", "door_2"):
        game.ask("play", {"script": "key E"})
        return values(game).get("door_open") != before.get("door_open")
    if row == "object_move":
        found = game.ask("find", {"name": "table", "limit": 1}).get("objects") or []
        if not found or not found[0].get("position"):
            return False
        state["object"] = found[0]["name"]
        x, y, z = found[0]["position"]
        game.ask("set_object", {"object": state["object"], "position": [x + MOVE_METERS, y, z]})
        return True
    if row == "object_free":
        if "object" not in state:
            return False
        game.ask("set_object", {"object": state["object"], "free": True})
        return True
    if row == "rendering_hour":
        game.ask("set_rendering", {"hour": NIGHT_HOUR})
        return True
    game.ask("set_rendering", {})
    return True


def scenario(game, label, spread, out):
    idle = []
    for _ in range(20):
        advance(game, 0.1)
        idle.append(values(game).get("frame_interval_ns") or 0)
    rows, state = [], {}
    for row in ROWS:
        before = values(game)
        count = before["reflection_refreshes"]
        exercised = trigger(game, row, before, state)
        record = {"row": row, "exercised": exercised}
        if exercised:
            wait = wait_refresh(game, count)
            advance(game, 0.5)
            after = values(game)
            profile = after.get("reflection_profile")
            record.update({
                "reached": after["reflection_refreshes"] > count, "game_seconds": wait.get("game_seconds"),
                "failed": bool(after.get("reflection_failed")), "faces": after.get("reflection_faces") or 0,
                "last_ns": after.get("reflection_last_ns") or 0, "steps": after.get("reflection_steps"),
                "step_max_ns": after.get("reflection_step_max_ns"), "interval_max_ns": after.get("reflection_interval_max_ns"),
                "restarts": after.get("reflection_restarts"), "face_cost_max_ns": face_cost(profile),
                "filter_gpu_ns": (profile or {}).get("filter_gpu_ns"),
                **{key: after[key] for key in NAMES if key.startswith(("reflection_budget", "reflection_game", "reflection_gpu", "reflection_trace", "reflection_pixels"))},
            })
            interval = record["interval_max_ns"]
            record["stale"] = record["reached"] and not record["failed"]
            record["stall"] = record["reached"] and interval is not None and interval <= STALL_NS
            record["spread"] = (not spread) or record["steps"] == record["faces"] + 1
        rows.append(measurements(record))
    result = {"label": label, "spread": spread, "idle_interval_median_ns": statistics.median(idle), "idle_interval_max_ns": max(idle), "rows": rows}
    (out / f"{label}.json").write_text(json.dumps(measurements(result), indent=1))
    return result


def drop(game, out):
    """Three quick lamp switches. A refresh must still arrive, and no capture stays open."""
    advance(game, 3.0)
    before = values(game)
    game.ask("play", {"script": "key F; wait 0.05; key F; wait 0.05; key F"})  # no source: 0.05 s is three frames at 60 FPS
    advance(game, 5.0)
    first = values(game)
    after = first
    # Preserve the original sample. A paced refresh may still be running.
    # In that case use only the remainder of the same D2 window as the ten rows.
    if first["reflection_capturing"] and not first["reflection_failed"]:
        game.ask("run", {"seconds": WAIT_SECONDS - 5.0, "until": [{"value": "reflection_capturing", "equals": False}],
                         "fast": False, "hold": False}, timeout=WAIT_SECONDS * 4 + 60)
        after = values(game)
    game.ask("play", {"script": "key F"})
    advance(game, 3.0)
    result = {
        "first_sample_refreshes": first["reflection_refreshes"], "first_sample_capturing": first["reflection_capturing"],
        "refreshes_before": before["reflection_refreshes"], "refreshes_after": after["reflection_refreshes"], "restarts": after.get("reflection_restarts"),
        "failed": bool(after.get("reflection_failed")), "capturing": bool(after.get("reflection_capturing")),
        "passed": after["reflection_refreshes"] > before["reflection_refreshes"] and not after.get("reflection_failed") and not after.get("reflection_capturing"),
    }
    (out / "drop.json").write_text(json.dumps(result, indent=1))
    return result


def start(mode, out, extra=()):
    env = os.environ.copy()
    for name in ("ROOM", "BLOOD_THREADS", "HEMOGLOBINE_GPU_OCCLUSION", "HEMOGLOBINE_PICTURE"):
        env.pop(name, None)
    # docs/mac-engine/capture.md:13-16, and its Room row at line 23.
    env.update({"HEMOGLOBINE_GRAPHICS": "metal", "HEMOGLOBINE_QUALITY": "high", "HEMOGLOBINE_FULL_DISPLAY": "1", "HEMOGLOBINE_HARNESS": "window"})
    log = open(out / f"room-{mode}.log", "w")
    process = subprocess.Popen([str((ROOM / "out" / "room").resolve()), "--bounce", "--reflections", f"--reflection-{mode}", *extra], cwd=ROOM, env=env, stdout=log, stderr=subprocess.STDOUT)
    info = Path.home() / "Library/Caches/hemoglobine/sessions" / f"{process.pid}.json"
    for _ in range(START_SECONDS):
        if info.exists():
            break
        if process.poll() is not None:
            raise SystemExit(f"FAIL Room ended at its start. Read {out / f'room-{mode}.log'}")
        time.sleep(1)
    else:
        process.kill()
        raise SystemExit("FAIL Room opened no harness socket")
    return process


def stop(process, game):
    try:
        game.ask("quit", {"discard_changes": True}, timeout=10.0)
    except (SystemExit, OSError):
        pass
    try:
        process.wait(timeout=20)
    except subprocess.TimeoutExpired:
        process.kill()


def picture(game, out, name, **options):
    """Read Room's own BGRA surface (docs/harness.md) and release the lease before encoding."""
    import ctypes as c

    framework = "/System/Library/Frameworks"
    io = c.CDLL(f"{framework}/IOSurface.framework/IOSurface")
    cf = c.CDLL(f"{framework}/CoreFoundation.framework/CoreFoundation")
    io.IOSurfaceLookup.restype = io.IOSurfaceGetBaseAddress.restype = c.c_void_p
    io.IOSurfaceGetBytesPerRow.restype = c.c_size_t
    answer = game.ask("look", options)
    number = answer["surface"]
    try:
        surface = c.c_void_p(io.IOSurfaceLookup(c.c_uint32(number)))
        if not surface:
            raise SystemExit("Room's look surface is missing")
        try:
            read_only = 1  # kIOSurfaceLockReadOnly
            if io.IOSurfaceLock(surface, read_only, None):
                raise SystemExit("Could not read Room's look surface")
            try:
                address = io.IOSurfaceGetBaseAddress(surface)
                stride = io.IOSurfaceGetBytesPerRow(surface)
                x, y, w, h = answer["crop"]
                if not address or stride < 4 * (x + w) or y + h > answer["height"]:
                    raise SystemExit("Invalid look crop")
                bgra = b"".join(c.string_at(address + row * stride + 4 * x, 4 * w) for row in range(y, y + h))
            finally:
                io.IOSurfaceUnlock(surface, read_only, None)
        finally:
            cf.CFRelease(surface)
    finally:
        game.ask("release", {"surface": number})
    rgb = bytearray(3 * w * h)
    rgb[0::3], rgb[1::3], rgb[2::3] = bgra[2::4], bgra[1::4], bgra[0::4]
    ppm = f"P6\n{w} {h}\n255\n".encode() + rgb
    subprocess.run(["cjpeg", "-outfile", str(out / f"{name}.jpg")], input=ppm, check=True)
    (out / f"{name}.json").write_text(json.dumps(answer, indent=1))
    return w, h, rgb


def watch_changes(game, out):
    """Repeat the changes for pictures only. Looks never contribute to the scored rows."""
    out.mkdir(exist_ok=True)
    state = {}
    current = values(game)
    if current["reflection_capturing"]:
        wait_refresh(game, current["reflection_refreshes"])
    picture(game, out, "start", with_interface=True)
    for row in ROWS:
        start = values(game)
        if not trigger(game, row, start, state):
            continue
        for stage in ("early", "middle"):
            picture(game, out, f"{row}-{stage}", with_interface=True)
        wait_refresh(game, start["reflection_refreshes"])
        advance(game, 0.5)
        picture(game, out, f"{row}-end", with_interface=True)


def wait_refresh(game, count):
    return game.ask("run", {"seconds": WAIT_SECONDS, "until": [{"value": "reflection_refreshes", "above": count}],
                            "fast": False, "hold": False}, timeout=WAIT_SECONDS * 4 + 60)


def material(out):
    """Change just the table colour, restore it, then move the table every frame."""
    out.mkdir(exist_ok=True)
    revision = subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"], text=True).strip()
    (out / "revision.txt").write_text(revision + "\n")
    process = start("spread", out, ["--reflection-proof"])
    game = Game(process.pid)
    evidence = []
    names = [item for item in NAMES if item != "reflection_profile"] + [
        "reflection_frame", "reflection_models", "reflection_installed_models", "reflection_running_models",
        "reflection_deferred_frames", "trace_distance", "table_blue", "table_moving", "table_position",
    ]

    def record(stage):
        sample = game.ask("values", {"names": names})
        evidence.append(measurements(dict(stage=stage, **sample)))
        return sample

    def vase(stage):
        w, h, pixels = picture(game, out, stage, object="brass_vase_01_2k", **{"from": "Front"})
        sample = record(stage)
        # Rectangles inside the first Room front view of the vase, on a 537 x 537 preview.
        # No source for the sampling choices. Use the surface before JPEG compression.
        for label, (left, top, right, bottom) in {
            "neck": (282, 105, 287, 128), "bowl": (300, 282, 311, 300),
            "table": (450, 342, 480, 356), "wall": (40, 102, 90, 130),
        }.items():
            points = [3 * (y * w + x) for y in range(top * h // 537, bottom * h // 537)
                      for x in range(left * w // 537, right * w // 537)]
            evidence[-1][label] = [statistics.fmean(pixels[i + channel] for i in points) for channel in range(3)]
        return sample

    try:
        advance(game, WARM_UP_SECONDS)
        (out / "describe.json").write_text(json.dumps(game.ask("describe"), indent=1))
        original = vase("original")
        if original.get("trace_distance") != 0 or original["table_blue"] or original["reflection_failed"]:
            raise SystemExit("Room did not start in the original probe-only view")
        for stage in ("blue", "restored"):
            count = evidence[-1]["reflection_refreshes"]
            game.ask("play", {"script": "key B"})
            sample = record(stage + "-edit")
            deadline = time.monotonic() + START_SECONDS
            while sample["reflection_refreshes"] == count and not sample["reflection_failed"]:
                sample = record(stage + "-drawing")
                if time.monotonic() > deadline:
                    raise SystemExit("Room did not finish the material change")
            advance(game, 0.5)
            final = vase(stage)
            if (final["table_blue"] != (stage == "blue") or final["table_position"] != original["table_position"]
                    or final["reflection_failed"] or final["reflection_refreshes"] != count + 1
                    or final["reflection_installed_models"] != final["reflection_models"]
                    or final["reflection_steps"] != final["reflection_faces"] + 1):
                raise SystemExit(f"Unexpected {stage} counters")
        # Do the edits again for intermediate pictures. A look draws an extra frame.
        for stage in ("blue-pending", "restored-pending"):
            count = evidence[-1]["reflection_refreshes"]
            game.ask("play", {"script": "key B"})
            vase(stage)
            wait_refresh(game, count)
            advance(game, 0.5)
            final = record(stage + "-complete")
        count = final["reflection_refreshes"]
        deadline = time.monotonic() + START_SECONDS
        game.ask("play", {"script": "key L"})
        sample = record("moving")
        # Observe two complete snapshots so that the second can follow the first.
        while sample["reflection_refreshes"] < count + 2 and not sample["reflection_failed"]:
            sample = record("moving")
            if time.monotonic() > deadline:
                raise SystemExit("Room did not publish during motion")
        game.ask("play", {"script": "key L"})
        deadline = time.monotonic() + START_SECONDS
        end = record("settling")
        while end["reflection_capturing"] or end["reflection_installed_models"] != end["reflection_models"]:
            if time.monotonic() > deadline or end["reflection_failed"]:
                break
            end = record("settling")
        end = record("stopped")
        moving = [row for row in evidence if row["stage"] == "moving"]
        started = {row["reflection_running_models"] for row in moving}
        published = {row["reflection_installed_models"] for row in moving if row["reflection_refreshes"] > count}
        if len(published) < 2 or not published.issubset(started):
            raise SystemExit("The completed snapshots did not match the captured poses")
        if (sample["reflection_failed"] or not sample["table_moving"] or sample["reflection_installed_models"] >= sample["reflection_models"]
                or end["table_moving"] or end["reflection_failed"] or end["reflection_capturing"]
                or end["reflection_installed_models"] != end["reflection_models"] or end["reflection_restarts"] != original["reflection_restarts"]):
            raise SystemExit("Unexpected motion counters")
    finally:
        stop(process, game)
        (out / "counters.json").write_text(json.dumps(evidence, indent=1))


def cost(out):
    """Compare screen passes separately from the extra submissions for a room change."""
    out.mkdir(parents=True, exist_ok=True)
    # No source for the second budget or the length of the timing sample.
    # The normal screen trace in flat_renderer.Reflections uses 48 steps.
    for label, options in (("default", []), ("traced", ["--reflection-budget", "3", "--reflection-steps", "48"])):
        folder = out / label
        folder.mkdir(exist_ok=True)
        process = start("spread", folder, options)
        game = Game(process.pid)
        try:
            advance(game, WARM_UP_SECONDS)
            history = game.ask("profile", {"seconds": 3.0, "history": True})
            (folder / "profile.json").write_text(json.dumps(measurements(history)))
            picture(game, folder, "vase", object="brass_vase_01_2k", **{"from": "Front"})
            state = {}
            rows = []
            for row in ("object_move", "object_free"):
                before = values(game)
                if not trigger(game, row, before, state):
                    raise SystemExit(f"Could not exercise {row}")
                wait_refresh(game, before["reflection_refreshes"])
                after = values(game)
                rows.append(measurements(dict(row=row, **after)))
                if after["reflection_failed"] or after["reflection_refreshes"] <= before["reflection_refreshes"]:
                    raise SystemExit(f"Room did not publish {row}")
            (folder / "counters.json").write_text(json.dumps(rows, indent=1))
        finally:
            stop(process, game)


def session(mode, out):
    process = start(mode, out)
    game = Game(process.pid)
    results = []
    try:
        advance(game, WARM_UP_SECONDS)
        first = values(game)
        if first.get("reflection_quality") != "high":
            raise SystemExit(f"FAIL the quality is {first.get('reflection_quality')}. Open Room, press Escape, choose Settings, set Quality to High, quit, and start this tool again.")
        if first.get("reflection_failed") or not first.get("reflection_refreshes"):
            raise SystemExit("FAIL the first capture of Room did not succeed")
        if bool(first.get("reflection_spread")) != (mode == "spread"):
            raise SystemExit("FAIL Room does not run the asked way of refreshing")
        (out / f"describe-{mode}.json").write_text(json.dumps(game.ask("describe"), indent=1))
        results.append(scenario(game, mode, mode == "spread", out))
        if mode == "spread":
            results.append(scenario(game, "spread2", True, out))
            results.append(drop(game, out))
            if os.environ.get("REFLECTION_PICTURES"):
                watch_changes(game, out / "pictures")
    finally:
        stop(process, game)
    return results


def ask_person(question):
    while True:
        answer = input(f"{question} [y/n] ").strip().lower()
        if answer in ("y", "n"):
            return answer


def main():
    if len(sys.argv) == 3 and sys.argv[2] == "--cost":
        cost(Path(sys.argv[1]).resolve() / "cost")
        return 0
    if len(sys.argv) == 3 and sys.argv[2] == "--material":
        material(Path(sys.argv[1]).resolve() / "material")
        return 0
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    out = Path(sys.argv[1]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    if not (ROOM / "out" / "room").exists():
        raise SystemExit("FAIL samples/room/out/room is missing. Build it first.")
    revision = subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"], text=True).strip()
    dirty = len(subprocess.check_output(["git", "-C", str(ROOT), "status", "--porcelain", "--untracked-files=no"], text=True).splitlines())
    machine = subprocess.check_output(["sysctl", "-n", "machdep.cpu.brand_string"], text=True).strip()
    system = subprocess.check_output(["sw_vers", "-productVersion"], text=True).strip()
    print("Room opens twice in full screen. Watch the picture and touch nothing until the questions come.")
    burst = session("burst", out)[0]
    spread, spread2, dropped = session("spread", out)
    hitch = ask_person("While Room ran the second time, did the picture freeze or jump when the lamp, the clock, the door or the table changed?")
    flicker = ask_person("While Room ran the second time, did edges flicker or did the brightness pump when these things changed?")
    (out / "answers.txt").write_text(f"hitch {hitch}\nflicker {flicker}\n")

    def exercised(result):
        return [row for row in result["rows"] if row["exercised"]]

    spread_rows = exercised(spread) + exercised(spread2)
    all_rows = exercised(burst) + spread_rows
    burst_max = max((row["last_ns"] for row in exercised(burst) if row["reached"]), default=0)
    face_max = max((row["face_cost_max_ns"] or 0 for row in exercised(burst) if row["reached"]), default=0)
    lines = [
        f"REVISION {revision} dirty {dirty}",
        f"MACHINE {machine}, macOS {system}",
        f"G0 burst_max_ns {burst_max}: {'SPREAD' if burst_max > FRAME_NS else 'KEEP BURST'}",
        f"G1 face_cost_max_ns {face_max}: {'FACE FITS' if face_max <= FRAME_NS else 'FACE TOO SLOW'}",
        f"D1 no stall: {'PASS' if spread_rows and all(row['stall'] for row in spread_rows) else 'FAIL'}",
        f"D2 no stale cube: {'PASS' if all_rows and all(row['stale'] for row in all_rows) and dropped['passed'] else 'FAIL'}",
        f"D3 one face per gap: {'PASS' if spread_rows and all(row['spread'] for row in spread_rows) else 'FAIL'}",
        f"D8 nothing seen, hitch {hitch}, flicker {flicker}: {'PASS' if hitch == 'n' and flicker == 'n' else 'FAIL'}",
        f"DROP refreshes {dropped['refreshes_before']} to {dropped['refreshes_after']}, restarts {dropped['restarts']}: {'PASS' if dropped['passed'] else 'FAIL'}",
    ]
    for result in (burst, spread, spread2):
        lines.append(f"RUN {result['label']}: idle frame interval median {result['idle_interval_median_ns']} ns, largest {result['idle_interval_max_ns']} ns")
        for row in result["rows"]:
            if not row["exercised"]:
                lines.append(f"ROW {result['label']} {row['row']}: NOT EXERCISED")
                continue
            lines.append(
                f"ROW {result['label']} {row['row']}: stale {'PASS' if row['stale'] else 'FAIL'}, stall {'PASS' if row['stall'] else 'FAIL'}, "
                f"spread {'PASS' if row['spread'] else 'FAIL'}, last {row['last_ns']} ns, steps {row['steps']}, step max {row['step_max_ns']} ns, "
                f"interval max {row['interval_max_ns']} ns, wait {row['game_seconds']} s"
            )
    if os.environ.get("REFLECTION_UNDER_LOAD"):
        lines = [re.sub(r"(?:[\d.]+ (?:ns|s)\b|(?:burst_max_ns|face_cost_max_ns) \d+)", r"\g<0> (measured under load)", line)
                 for line in lines]
    (out / "result.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0 if all(" FAIL" not in line for line in lines[4:8]) else 1


if __name__ == "__main__":
    sys.exit(main())
