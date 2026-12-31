#!/usr/bin/env python3
"""Locks the work of an agent until it has reviewed each picture that it opened.

Hooks: `seen` (PostToolUse), `gate` (PreToolUse), `stop` (Stop, SubagentStop). They read the event from the standard input.
Commands of the agent:
  work KIND WHAT...     say what is being worked on, KIND is a file in a folder of questions
  verdict <<'JSON'      the review of the picture that waits
  status                the picture that waits and the open flaws
An agent has its own state: its commands start with `--as ID`, as the lock prints them.
A game puts these options in front of the order:
  --questions FOLDER    its own questions, which add to the general ones or replace them
  --state FOLDER        where the state, the parts and the log go
  --command FILE        the script that the agent has to call
"""
import contextlib, fcntl, hashlib, json, os, re, struct, subprocess, sys, time
from pathlib import Path

ME = Path(__file__).resolve()
PICTURE = re.compile(r"\.(png|jpe?g|webp|gif|heic|tiff?|bmp)$", re.I)
ALLOWED = re.compile(r"\s*python3 \S*picture_review\.py( --as [\w-]+)? (status|work [\w ,.'-]+|verdict <<'JSON'\n(?:(?!JSON\n).*\n)*JSON)\s*")
STILL_FREE = {"ToolSearch", "TaskStop", "TaskOutput", "ReadNotifications"}
FILM = (3240, 1380)
FILM_GRIDS = {FILM: (9, 3), (3240, 1840): (9, 4)}
FILM_ENLARGED = 1.45
FILM_ENLARGED_BOX = 2.0
LARGEST_PART = 2010
GAP = 2
LARGEST_WHOLE = 1600
LARGEST_SQUARE = 1500
LEAST_WORDS = 8

question_folders = [ME.parent / "questions"]
state_folder = ME.parents[2] / "out/picture-review"
entry = ME
agent = "main"


def refuse(why):
    print(f"refused: {why}")
    sys.exit(1)


def load():
    try:
        state = json.loads((state_folder / f"{agent}.json").read_text())
    except FileNotFoundError:
        state = {"work": None, "waiting": [], "reviewed": {}, "flaws": [], "said": []}
    if state["work"] and state["work"]["kind"] not in kinds():
        state["work"] = None
    return state


def save(state):
    # Another hook may read the state at this moment, so it must never see half a file.
    unfinished = state_folder / f"{agent}.unfinished"
    unfinished.write_text(json.dumps(state, indent=1))
    os.replace(unfinished, state_folder / f"{agent}.json")


@contextlib.contextmanager
def alone():
    """Hooks of parallel tool calls run at the same time. Whoever changes the state waits here."""
    state_folder.mkdir(parents=True, exist_ok=True)
    with open(state_folder / f"{agent}.lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield


def kinds():
    return sorted({path.stem for folder in question_folders for path in folder.glob("*.json")})


def questions_of(kind):
    """The general questions of a kind, then those of the game, which replace the ones with the same name."""
    merged = {"look_past": "nothing", "questions": {}}
    for folder in question_folders:
        path = folder / f"{kind}.json"
        if path.exists():
            try:
                given = json.loads(path.read_text())
            except ValueError as error:
                sys.exit(f"{path}: {error}")
            merged["look_past"] = given.get("look_past", merged["look_past"])
            merged["questions"].update(given.get("questions", {}))
    return merged


def command():
    return f"python3 {entry}" + ("" if agent == "main" else f" --as {agent}")


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:16]


def size(path):
    out = subprocess.run(["sips", "-g", "pixelWidth", "-g", "pixelHeight", str(path)], capture_output=True, text=True).stdout
    found = [int(n) for n in re.findall(r"pixel(?:Width|Height): (\d+)", out)]
    return tuple(found) if len(found) == 2 else (0, 0)


def film_notes(path):
    """What a film writes beside its picture: `size`, `columns`, `rows`, `faults`, and `box`, the place of the person in each cell."""
    try:
        notes = json.loads(Path(path).with_suffix(".json").read_text())
    except (OSError, ValueError):
        return {}
    return notes if isinstance(notes, dict) else {}


def film_layout(w, h, notes):
    """The size of the original film, its columns and its rows, or None for any other picture."""
    if all(key in notes for key in ("size", "columns", "rows")):
        return tuple(notes["size"]), notes["columns"], notes["rows"]
    if (w, h) in FILM_GRIDS:
        return (w, h), *FILM_GRIDS[w, h]
    if h > 0 and abs(w / h - FILM[0] / FILM[1]) < 0.02:
        return FILM, *FILM_GRIDS[FILM]
    return None


def split(count, most):
    """Equal ranges of `count` things with at most `most` in each."""
    ranges = -(-count // most)
    return [(count * n // ranges, count * (n + 1) // ranges) for n in range(ranges)]


class Bitmap:
    """The pixels of a picture as a BMP, which is the only format that needs no decoder here."""

    def __init__(self, path, work_file):
        subprocess.run(["sips", "-s", "format", "bmp", str(path), "--out", str(work_file)], capture_output=True)
        self.data = memoryview(work_file.read_bytes())
        self.start, = struct.unpack_from("<I", self.data, 10)
        self.w, height = struct.unpack_from("<ii", self.data, 18)
        self.h, self.is_top_down = abs(height), height < 0
        self.pixel = struct.unpack_from("<H", self.data, 28)[0] // 8
        self.stride = (self.w * self.pixel + 3) // 4 * 4

    def row(self, y, left, right):
        at = self.start + (y if self.is_top_down else self.h - 1 - y) * self.stride
        return self.data[at + left * self.pixel:at + right * self.pixel]

    def write(self, columns, rows, path):
        """Puts the given ranges of columns and rows side by side, with a black line between them."""
        black = b"\0\0\0\xff"[:self.pixel] if self.pixel == 4 else b"\0" * self.pixel
        w = sum(right - left for left, right in columns) + GAP * (len(columns) - 1)
        h = sum(bottom - top for top, bottom in rows) + GAP * (len(rows) - 1)
        padding = b"\0" * (-w * self.pixel % 4)
        lines = []
        for top, bottom in rows:
            if lines:
                lines += [black * w + padding] * GAP
            lines += [(black * GAP).join(self.row(y, left, right) for left, right in columns) + padding for y in range(top, bottom)]
        pixels = b"".join(lines)
        header = bytearray(self.data[:self.start])
        struct.pack_into("<I", header, 2, len(header) + len(pixels))
        struct.pack_into("<ii", header, 18, w, -h)
        struct.pack_into("<I", header, 34, len(pixels))
        path.write_bytes(header + pixels)
        return w, h


def film_parts(w, h, columns, rows, box):
    """A name, the ranges of columns and rows, and the wanted scale of each part. A part holds a few moments and views."""
    cell_w, cell_h = w // columns, h // rows
    left, top, right, bottom = 0, 0, cell_w, cell_h
    scale = FILM_ENLARGED
    if box:
        left, top = max(int(box[0]), 0), max(int(box[1]), 0)
        right, bottom = min(int(box[0] + box[2]), cell_w), min(int(box[1] + box[3]), cell_h)
        scale = FILM_ENLARGED_BOX
    moments = max(int(LARGEST_PART / ((right - left) * scale)), 1)
    views = max(int(LARGEST_PART / ((bottom - top) * scale)), 1)
    for first_row, last_row in split(rows, views):
        for first, last in split(columns, moments):
            name = f"moments_{first + 1}_to_{last}" + (f"_rows_{first_row + 1}_to_{last_row}" if views < rows else "")
            if box:
                yield name, [(n * cell_w + left, n * cell_w + right) for n in range(first, last)], [(n * cell_h + top, n * cell_h + bottom) for n in range(first_row, last_row)], scale
            else:
                yield name, [(first * cell_w, last * cell_w)], [(first_row * cell_h, last_row * cell_h)], scale


def square_parts(w, h):
    for row, (top, bottom) in enumerate(split(h, LARGEST_SQUARE), 1):
        for column, (left, right) in enumerate(split(w, LARGEST_SQUARE), 1):
            yield f"part_{row}_{column}", [(left, right)], [(top, bottom)], 1.0


def cut(path, key, notes):
    """The parts of a picture at full size: a few moments of a film in each, or squares of a large picture."""
    w, h = size(path)
    layout = film_layout(w, h, notes)
    if layout:
        original, columns, rows = layout
        if w < original[0] or h < original[1]:
            return [], f"This is a film of {w} x {h} pixels, made smaller from {original[0]} x {original[1]}. Open the original."
        boxes = film_parts(w, h, columns, rows, notes.get("box") if (w, h) == original else None)
    elif max(w, h) <= LARGEST_WHOLE:
        return [], ""
    else:
        boxes = square_parts(w, h)
    folder = state_folder / "parts" / key
    folder.mkdir(parents=True, exist_ok=True)
    work_file = folder / "cut.bmp"
    bitmap = Bitmap(path, work_file)
    parts = []
    for name, part_columns, part_rows, wanted_scale in boxes:
        part_w, part_h = bitmap.write(part_columns, part_rows, work_file)
        scale = max(min(wanted_scale, LARGEST_PART / max(part_w, part_h)), 1.0)
        part = folder / f"{name}.png"
        subprocess.run(["sips", "-s", "format", "png", "-z", str(int(part_h * scale)), str(int(part_w * scale)), str(work_file), "--out", str(part)], capture_output=True)
        parts.append(str(part))
    work_file.unlink()
    return parts, ""


def task(state):
    first = state["waiting"][0]
    lines = [f"PICTURE REVIEW. All other tools are locked until this picture has a verdict: {first['picture']}"]
    if first["problem"]:
        return "\n".join(lines + [first["problem"]])
    if not state["work"]:
        return "\n".join(lines + [f"First say what you work on: {command()} work KIND WHAT. KIND is one of: {', '.join(kinds())}."])
    asked = questions_of(state["work"]["kind"])
    lines.append(f"The work: {state['work']['kind']}, {state['work']['what']}. Look past: {asked['look_past']}.")
    unread = [p for p in first["parts"] if p not in first["read"]]
    if unread:
        lines.append("Open each of these parts at full size with Read:")
        lines += [f"  {p}" for p in unread]
    for fault in first["faults"]:
        lines.append(f"  Measured fault: {fault}")
    lines.append("Answer each question from the picture, not from memory and not from what the code should do:")
    lines += [f"  {name}: {ask}" for name, ask in asked["questions"].items()]
    names = [Path(p).stem for p in first["parts"]] or ["whole"]
    shape = {"worst": {n: "the worst thing in this part, always one" for n in names}, "answers": {n: {"ok": True, "seen": "what the picture shows, with the moments"} for n in asked["questions"]},
             "flaws": [{"name": "two to six words", "where": "moments or place", "next": "what mends it"}]}
    lines.append(f"Then: {command()} verdict <<'JSON' ... JSON, in this shape: {json.dumps(shape)}")
    lines.append("Each answer with ok false needs a flaw. The flaws are the next work, before anything else.")
    return "\n".join(lines)


def next_step(state):
    """The short text after each part. The questions come once, when the picture is opened, and again with `status`."""
    first = state["waiting"][0]
    unread = [p for p in first["parts"] if p not in first["read"]]
    if first["problem"]:
        return first["problem"]
    if not state["work"]:
        return f"First say what you work on: {command()} work KIND WHAT. KIND is one of: {', '.join(kinds())}."
    return "Still to open: " + ", ".join(unread) if unread else "All parts seen, give the verdict."


def locked(state):
    first = state["waiting"][0]
    return f"All other tools are locked until this picture has a verdict: {first['picture']}\n" + (first["problem"] or f"Show the questions and what is left to do: {command()} status")


def add(state, path, session=None):
    key = digest(path)
    state["waiting"] = [w for w in state["waiting"] if not w["problem"]]
    if key in state["reviewed"] or any(w["key"] == key for w in state["waiting"]):
        return
    notes = film_notes(path)
    try:
        parts, problem = cut(path, key, notes)
    except Exception as error:
        parts, problem = [], f"This picture could not be cut into parts: {type(error).__name__}: {error}. Look at the `.json` beside it, then open the picture again."
    state["waiting"].append({"key": key, "picture": path, "parts": parts, "read": [], "problem": problem, "faults": notes.get("faults", []), "since": time.strftime("%H:%M"), "session": session})


def pictures_of(event):
    given = event.get("tool_input") or {}
    if event.get("tool_name") == "Read":
        paths = [given.get("file_path", "")]
    elif event.get("tool_name") == "SendUserFile":
        paths = given.get("files") or []
    else:
        return []
    cwd = Path(event.get("cwd") or Path.cwd())
    return [str((cwd / p).resolve()) for p in paths if PICTURE.search(p) and (cwd / p).exists()]


def seen(event):
    pictures = pictures_of(event)
    if not pictures:
        return
    with alone():
        state = load()
        changed = False
        asked = state["waiting"][0]["key"] if state["waiting"] and not state["waiting"][0]["problem"] else None
        for path in pictures:
            holder = next((w for w in state["waiting"] if path in w["parts"]), None)
            if holder:
                if path not in holder["read"]:
                    holder["read"].append(path)
                changed = True
            elif state_folder not in Path(path).parents:
                add(state, path, event.get("session_id"))
                changed = True
        if not changed:
            return
        save(state)
    if state["waiting"]:
        text = next_step(state) if state["waiting"][0]["key"] == asked else task(state)
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": text}}))


def deny(why):
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": why}}))


def gate(event):
    state = load()
    tool = event.get("tool_name", "")
    given = event.get("tool_input") or {}
    pictures = pictures_of(event)
    if state["waiting"]:
        if tool == "Read" and pictures or tool in STILL_FREE:
            return
        if tool == "Bash" and ALLOWED.fullmatch(given.get("command", "")):
            return
        return deny(locked(state))
    if tool == "SendUserFile":
        caption = (given.get("caption") or "").lower()
        for path in pictures:
            review = state["reviewed"].get(digest(path))
            if review is None:
                return deny(f"Nobody has reviewed {path}. Open it with Read first.")
            silent = [f["name"] for f in review["flaws"] if f["name"].lower() not in caption]
            if silent:
                return deny(f"The caption must name the known flaws of {path}: {', '.join(silent)}.")
    # A report through this tool ends the run, and the stop hook gets no text to look at.
    if tool == "SubagentHandback":
        silent = silent_flaws(state, given.get("message") or "", event.get("session_id"))
        if silent:
            return deny(silent)


def silent_flaws(state, report, session=None):
    # All sessions of a project share this state. A session answers only for the flaws that it found,
    # and for those that carry no session. `status` still shows every open flaw.
    own = [f for f in state["flaws"] if not session or f.get("session") in (None, session)]
    silent = [f"{f['name']} ({f['subject']})" for f in own if f["name"].lower() not in report.lower()]
    return "Open flaws from the picture reviews. Mend them now, or name each one in the report with these words: " + "; ".join(silent) if silent else ""


def stop(event):
    state = load()
    if state["waiting"]:
        return print(json.dumps({"decision": "block", "reason": locked(state)}))
    report = event.get("last_assistant_message") or ""
    silent = silent_flaws(state, report, event.get("session_id"))
    if report and silent and not event.get("stop_hook_active"):
        print(json.dumps({"decision": "block", "reason": silent}))


def verdict():
    state = load()
    if not state["waiting"]:
        refuse("no picture waits")
    first = state["waiting"][0]
    if first["problem"]:
        refuse(first["problem"])
    if not state["work"]:
        refuse(f"say first what you work on: {command()} work KIND WHAT")
    unread = [p for p in first["parts"] if p not in first["read"]]
    if unread:
        refuse("open these parts first: " + ", ".join(unread))
    try:
        given = json.loads(sys.stdin.read())
    except ValueError as error:
        refuse(f"this is not JSON: {error}")
    questions = questions_of(state["work"]["kind"])["questions"]
    answers, flaws, worst = given.get("answers", {}), given.get("flaws", []), given.get("worst", {})
    texts = []
    for part in [Path(p).stem for p in first["parts"]] or ["whole"]:
        texts.append((f"worst.{part}", worst.get(part, "")))
    for name in questions:
        if name not in answers or not isinstance(answers[name].get("ok"), bool):
            refuse(f"no answer to `{name}`: {questions[name]}")
        texts.append((f"answers.{name}", answers[name].get("seen", "")))
    for name, text in texts:
        if len(text.split()) < LEAST_WORDS:
            refuse(f"`{name}` must say what the picture shows, in {LEAST_WORDS} words or more")
        if text in state["said"] or sum(text == other for _, other in texts) > 1:
            refuse(f"`{name}` repeats a sentence that was already used. Look at this picture")
    bad = [name for name in questions if not answers[name]["ok"]]
    if bad and not flaws:
        refuse(f"these answers are not ok and name no flaw: {', '.join(bad)}")
    if flaws and not bad:
        refuse("a flaw is named, but each answer is ok")
    if first["faults"] and not flaws:
        refuse(f"the film measured faults and the verdict names no flaw: {'; '.join(first['faults'])}")
    for flaw in flaws:
        if not all(flaw.get(k, "").strip() for k in ("name", "where", "next")) or not 2 <= len(flaw["name"].split()) <= 6:
            refuse("each flaw needs `name` (two to six words), `where` and `next`")
    subject = Path(first["picture"]).stem
    state["flaws"] = [f for f in state["flaws"] if f["subject"] != subject] + [{"subject": subject, "session": first.get("session"), **f} for f in flaws]
    state["reviewed"][first["key"]] = {"picture": first["picture"], "work": state["work"], "flaws": flaws, "at": time.strftime("%Y-%m-%d %H:%M")}
    state["said"] = (state["said"] + [t for _, t in texts])[-600:]
    state["waiting"].pop(0)
    save(state)
    with open(state_folder / "log.md", "a") as log:
        log.write(f"\n## {subject}, {time.strftime('%Y-%m-%d %H:%M')}, {len(flaws)} flaws\n\n{first['picture']}\n\n")
        log.writelines(f"- **{f['name']}** ({f['where']}): {f['next']}\n" for f in flaws)
        log.writelines(f"- {name}: {text}\n" for name, text in texts)
    print(f"{subject}: {len(flaws)} flaws. " + (task(state) if state["waiting"] else "The tools are free."))
    show_flaws(state)


def show_flaws(state):
    if state["flaws"]:
        print("Open flaws, the next work:")
        for flaw in state["flaws"]:
            print(f"  {flaw['subject']}: {flaw['name']} ({flaw['where']}). {flaw['next']}")


def work(kind, what):
    if kind not in kinds() or not what:
        refuse("give a kind and what you work on. Kinds: " + ", ".join(kinds()))
    state = load()
    state["work"] = {"kind": kind, "what": what}
    save(state)
    print(task(state) if state["waiting"] else f"the work is {kind}: {what}")


def status():
    state = load()
    print(task(state) if state["waiting"] else "no picture waits")
    show_flaws(state)


def main():
    global state_folder, entry, agent
    words = sys.argv[1:]
    while len(words) > 1 and words[0] in ("--questions", "--state", "--command", "--as"):
        option, value, words = words[0], words[1], words[2:]
        if option == "--questions":
            question_folders.append(Path(value))
        elif option == "--state":
            state_folder = Path(value)
        elif option == "--command":
            entry = Path(value)
        else:
            agent = re.sub(r"[^\w-]", "", value)
    state_folder = state_folder.resolve()
    order = words[0] if words else "status"
    if order in ("seen", "gate", "stop"):
        event = json.load(sys.stdin)
        agent = re.sub(r"[^\w-]", "", event.get("agent_id") or "main")
        {"seen": seen, "gate": gate, "stop": stop}[order](event)
    elif order == "work":
        with alone():
            work(words[1] if len(words) > 1 else "", " ".join(words[2:]))
    elif order == "verdict":
        with alone():
            verdict()
    elif order == "status":
        status()
    else:
        refuse(__doc__)


main()
