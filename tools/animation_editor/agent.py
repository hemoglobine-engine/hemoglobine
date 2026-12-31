"""Rows M: what an agent can do without a mouse."""
import json
import math
import random
import re
import threading
import time

from . import plant
from .bench import EDITOR, MIXED, Wrong, brief, python, row
from .collision import both_depths, is_crossing_of, pair_depth
from .coverage import BOOK, rows_of
from .replay import Replay
from .rig import turned_frame
from .session import ROOT, Broken, Refused

NEW = ("animation_select", "animation_handle", "animation_space", "animation_move", "animation_turn", "animation_camera", "animation_check", "animation_export", "animation_sheet")
VIEWS = ("front", "side", "side_right", "back", "quarter", "eye", "top", "hand_l", "hand_r")
FIELDS = {"selected": str, "handle": str, "space": str, "joint": (dict, type(None)), "joints": list, "applied": list, "blocked_by": str, "blocked_reason": str, "faults": list, "limb_ranges": list, "unsaved": bool, "camera": dict, "sheet": dict}
WRONG = {"animation_select": "nothing_like_it", "animation_handle": "pull", "animation_space": "moon", "animation_move": "w=1", "animation_turn": "flex=much", "animation_camera": "heading=north", "animation_export": "motion=relative.json", "animation_sheet": "below=/tmp/x.png"}


@row("M1", "agent", EDITOR)
def every_new_action(bench):
    name = bench.add("m1")
    listed = [own for command in bench.editor.ask("commands") if command["name"] == "do" for own in command["parameters"][0]["choices"]]
    page, source = (ROOT / "docs/harness.md").read_text(), (ROOT / "modules/app/workbench/editor_actions.blood").read_text()
    bad = [f"{action} is not in {place}" for action in NEW for place, text in (("the command list", listed), ("docs/harness.md", page), ("EDITOR_ACTIONS", source)) if action not in text]
    bench.select(name, "hand_l", "move", "world")
    works = [("animation_select", "hand_l"), ("animation_handle", "turn"), ("animation_space", "local"), ("animation_turn", "flex=5"), ("animation_handle", "move"), ("animation_move", "x=-0.03"), ("animation_move", "xy=-0.02,0.02"), ("animation_move", "xyz=0.01,0,-0.02"),
             ("animation_camera", "heading=90 pitch=10 distance=2 target=hand_l"), ("animation_camera", "target=body"), ("animation_check", ""), ("animation_joint", "hand_l.flex"), ("animation_joint", "hand_l.flex=12")]
    for action, text in works:
        try:
            bench.do(action, name, text)
            bench.settle()
        except Refused as problem:
            bad.append(f"{action} {text}: {problem}")
    for view in VIEWS:
        try:
            state = bench.do("animation_view", view)
            if state["camera"]["view"] != view:
                bad.append(f"view {view} is {state['camera']['view']}")
        except Refused as problem:
            bad.append(f"animation_view {view}: {problem}")
    bench.do("animation_view", "quarter")
    told = []
    for action, text in WRONG.items():
        said = bench.editor.refusal(action, name, text)
        told.append(f"{action}: {said}")
        # One sentence that a person can act on: it starts like one, has no second line and says more than "no".
        if not said or "\n" in said or len(said.split()) < 3 or len(said) > 240 or not re.match(r"[A-Z]", said):
            bad.append(f"{action} {text}: '{said}'")
    for own in told:
        bench.note(own)
    if bad:
        raise Wrong(" | ".join(bad))
    return f"{len(NEW)} new actions listed three times, {len(works)} calls work, {len(VIEWS)} views, {len(WRONG)} refusals in one sentence", "each listed and documented, a refusal says what to do"


@row("M2", "agent", EDITOR)
def the_state(bench):
    name = bench.add("m2")
    state = bench.select(name, "hand_l", "turn", "local")
    bad = [f"{field} is {type(state.get(field)).__name__}" for field, kind in FIELDS.items() if field not in state or not isinstance(state[field], kind)]
    joint = state.get("joint") or {}
    if set(joint) < {"name", "kind", "position", "axes", "refusal"} or len(joint.get("position", [])) != 3 or not all(set(own) >= {"axis", "value", "min", "max"} for own in joint.get("axes", [{}])):
        bad.append(f"joint is {json.dumps(joint)[:200]}")
    if set(state.get("camera") or {}) < {"view", "heading", "pitch", "distance", "target"}:
        bad.append(f"camera is {state.get('camera')}")
    if set(state.get("sheet") or {}) < {"file", "state", "problem"}:
        bad.append(f"sheet is {state.get('sheet')}")
    if bad:
        raise Wrong(" | ".join(bad))
    return f"{len(FIELDS)} fields with their types, joint {joint['name']} {joint['kind']} with {len(joint['axes'])} axes", "all fields of the contract"


@row("M3", "motion", MIXED)
def a_motion_from_nothing(bench):
    name = bench.add("m3")
    start = bench.bytes(name)
    begun = bench.settle()["undo_steps"]
    # Both feet stay where they stand. A foot in the air needs the weight on the other one first, and then the motion would be about balance. Both arms
    # move, because a limb that stands still in a body that moves is a fault (row C10).
    for joint, handle, action, text in (("hand_r", "move", "animation_move", "xyz=0.05,0.12,-0.15"), ("lowerarm_r", "turn", "animation_turn", "flex=15"), ("spine", "turn", "animation_turn", "twist=10"), ("upperarm_l", "turn", "animation_turn", "side=25")):
        bench.select(name, joint, handle, "world" if handle == "move" else "local")
        bench.do(action, name, text)
        bench.settle()
    bench.do("animation_key", name, "extend")
    bench.settle()
    bench.select(name, "hand_r", "move", "world")
    bench.move(name, "y=-0.1")
    bench.do("animation_check", name)
    state = bench.settle()
    if state["faults"] or state["status"] not in ("Solved", "Approved"):
        raise Wrong(f"{state['status']}, faults {[own['text'] for own in state['faults']][:4]}, issues {state['issues'][:3]}")
    file = (bench.out / f"{name}.front.png").resolve()
    file.unlink(missing_ok=True)
    bench.do("animation_sheet", name, f"front={file}")
    state = bench.editor.wait(lambda s: s["sheet"]["state"] in ("done", "failed"), "sheet", 90.0)
    if state["sheet"]["state"] == "failed":
        raise Wrong(f"sheet: {state['sheet']['problem']}")
    codes = []
    for kind, script in (("motion", "check.py"), ("hands", "check_hands.py")):
        code, text = python([f"code/{script}", bench.export(name, kind)], BOOK, bench.out / f"{name}.{kind}.log")
        codes.append(f"{script} {code}")
        if code:
            raise Wrong(f"{script}: " + " | ".join(" ".join(own) for own in rows_of(text) if own[0] == "FAIL")[:400])
    steps = bench.settle()["undo_steps"] - begun
    bench.undo(name, steps)
    if bench.bytes(name) != start:
        raise Wrong(f"{steps} undos do not give the start bytes")
    return f"{steps} edits by actions, {', '.join(codes)}, sheet {file}, {steps} undos to the start bytes. The file goes when the group ends", "works without a mouse, and nothing stays"


@row("X1", "answers", EDITOR)
def every_action_is_answered(bench):
    """Not a row of the plan: actions that follow each other without a pause, during a pull, during a solve and after an undo. Each must be answered, by the
    state or by a refusal, and none may leave the editor unable to answer the next."""
    from .session import Editor
    name = bench.add("x1", extend=2)
    trace = (bench.out / "x1-actions.txt").open("w")  # the last line is the action that got no answer
    second = Editor(bench.editor.program, bench.editor.root, bench.out, name="second")
    second.connect(bench.editor.address)
    slowest, count, refused, waits = (0.0, ""), 0, {}, []

    times = {}

    def send(action, text=""):
        nonlocal slowest, count
        begin = time.monotonic()
        print(f"{count + 1} {action} {text}", file=trace, flush=True)
        try:
            bench.editor.do(action, name, text)
        except Refused as problem:
            refused[str(problem)] = refused.get(str(problem), 0) + 1
        count += 1
        times.setdefault(action, []).append(time.monotonic() - begin)
        slowest = max(slowest, (time.monotonic() - begin, f"{action} {text}"))

    def watch(done):
        while not done.is_set():
            begin = time.monotonic()
            second.state()
            waits.append(time.monotonic() - begin)
            time.sleep(0.05)

    done = threading.Event()
    other = threading.Thread(target=watch, args=(done,), daemon=True)
    other.start()
    # Hand, foot, hips, spine and look, blocked and free. Behind them comes at once another pull, an undo, a redo, another key, a check or an edit.
    pulls = [("hand_l", "animation_move", "x=0.4"), ("hand_l", "animation_move", "z=-0.05"), ("foot_l", "animation_move", "y=0.05"), ("foot_r", "animation_move", "x=0.4"), ("pelvis", "animation_move", "y=-0.05"), ("pelvis", "animation_move", "z=-0.3"),
             ("spine", "animation_turn", "flex=90"), ("spine", "animation_turn", "twist=10"), ("look", "animation_move", "x=0.05"), ("upperarm_l", "animation_turn", "side=-60")]
    behind = [("animation_undo", ""), None, ("animation_undo", ""), ("animation_check", ""), ("animation_key", "3"), ("animation_undo", ""), ("animation_redo", ""), ("animation_value", "bend=5"), ("animation_time", "0.2"), ("animation_key", "extend"), ("animation_undo", "")]
    try:
        for number, (joint, action, text) in enumerate(pulls * 3):
            send("animation_key", "2")
            send("animation_select", joint)
            send(action, text)  # the solve of the edit before still runs
            next_one = behind[number % len(behind)]
            if next_one:
                send(*next_one)
            else:
                send(action, text)
    finally:
        done.set()
        other.join(200)
    # What the solver makes of the pose that is left can take a minute of work. The row asks whether a person can go on in the meantime, and for no solved clip.
    begin = time.monotonic()
    for action, text in (("key", "2"), ("select", "lowerarm_r"), ("handle", "turn"), ("space", "local")):  # `Bench.select` would wait for the solve
        bench.do(f"animation_{action}", name, text)
    reply = bench.do("animation_turn", name, "flex=5")
    during = time.monotonic() - begin
    was = bench.editor.animation()["status"]
    try:
        end = f"settled after {time.monotonic() - begin:.0f} s more: {bench.settle(work=20.0)['status']}"
    except Broken:
        end = "the solve goes on after 20 s of work"
    waits.sort()
    second.connection.close()
    for text, often in refused.items():
        bench.note(f"{often} x '{text}'")
    for action, own in sorted(times.items()):
        bench.note(f"{action}: {len(own)} times, middle {sorted(own)[len(own) // 2] * 1000:.0f} ms, most {max(own) * 1000:.0f} ms")
    if other.is_alive():
        raise Wrong(f"after {count} actions the second reader still waits for a state")
    return f"{count} actions without a pause, all answered, {sum(refused.values())} refused, the slowest {slowest[0]:.1f} s ({slowest[1]}). `state` for a second reader: middle {waits[len(waits) // 2] * 1000:.0f} ms, most {waits[-1]:.1f} s, {len(waits)} reads. A pull right after them, while the clip was {was}, had its answer in {during:.1f} s ({reply['blocked_by'] or 'free'}). {end}", "every action gets an answer, also during a solve"


SETTLES = 30.0  # seconds. No source: 233a4fe9 needed 4 s of work for these steps, and a busy Mac gives a program a tenth of a core


@row("X2", "behind", EDITOR)
def an_edit_behind_a_blocked_pull(bench):
    """Not a row of the plan: a person pulls an arm to a stop and moves a slider at once. The clip must settle, and a second clip must not wait for it."""
    name, told = bench.add("x2"), []
    for joint, action, text in (("upperarm_l", "animation_turn", "side=-60"), ("hand_l", "animation_move", "x=0.4")):
        bench.key(name, 2)
        bench.do("animation_select", name, joint)
        reply = bench.do(action, name, text)
        if reply["blocked_by"] != "contact":
            raise Wrong(f"{action} {text} is blocked by '{reply['blocked_by']}', and a contact is needed here")
        used, begin = bench.editor.cpu_seconds(), time.monotonic()
        bench.do("animation_value", name, "bend=5" if joint == "upperarm_l" else "bend=6")
        # The second clip comes while the first one is solved.
        other = f"{name}_{'second' if joint == 'upperarm_l' else 'third'}"
        bench.names.append(other)
        bench.do("animation_add", other)
        late = {}
        for clip in (other, name):
            bench.do("animation", clip)
            while bench.editor.animation()["status"] == "Checking":
                if time.monotonic() - begin > 10 * SETTLES:
                    raise Wrong(f"{action} {text}, then an edit: {'the second clip' if clip == other else 'the clip'} is Checking after {10 * SETTLES:.0f} s and {bench.editor.cpu_seconds() - used:.0f} s of work")
                time.sleep(0.05)
            late[clip] = time.monotonic() - begin
        work = bench.editor.cpu_seconds() - used
        told.append(f"{action} {text}, then an edit: the second clip after {late[other]:.1f} s, the clip after {late[name]:.1f} s, {work:.1f} s of work")
        if work > SETTLES:
            raise Wrong("; ".join(told))
    return "; ".join(told), f"both clips settle, with less than {SETTLES:.0f} s of work"


def thumb_in_palm(rig, clip, pair):
    """The thumb turned inside of its ranges until it lies as deep in the closed fingers as it goes: first by chance, then by small steps from the best."""
    frame, dofs = list(clip.at(clip.duration)[0]), [d for own in ("thumb_01_l", "thumb_02_l") for d in rig.bones[rig.index[own]].dofs if d >= 0]
    choice, found = random.Random(1), (pair_depth(rig, frame, pair), frame)
    for _ in range(1000):
        own = list(frame)
        for d in dofs:
            low, high = rig.dofs[d][2:]
            own[d] = low + (high - low) * choice.random()
        found = max(found, (pair_depth(rig, own, pair), own))
    (best, frame), step = found, math.radians(4.0)
    while step > math.radians(0.1):
        tries = []
        for d in dofs:
            for by in (step, -step):
                own = turned_frame(rig, frame, (d,), by)
                tries.append((pair_depth(rig, own, pair), own))
        depth, own = max(tries)
        if depth > best:
            best, frame = depth, own
        else:
            step /= 2
    return frame, best


@row("X3", "closing", MIXED)
def a_hand_closes(bench):
    """Not a row of the plan: the arm pose `fists` of the project from a body at rest. The fingers pass the thumb on their way, and no solver holds these two
    apart, so the limit of the book counts (0.01 of the height, GATE-14). A thumb that lies deeper in the fingers is a fault."""
    name, rig = bench.add("x3"), bench.rig()
    bench.do("animation_key", name, "2")
    bench.do("animation_targets", name, '{"left":{"pose":"fists"},"right":{"pose":"fists"}}')
    clip = bench.solved(name)
    pair, limit = ("fingers_l", "thumb_l"), 0.01 * rig.height
    near, true = both_depths(rig, clip, pair)
    crossed = Replay(rig, clip).crossings(rig.collide)
    if crossed:
        raise Wrong(f"the solved clip crosses: {brief(crossed)}")
    copy = plant.copy_of(clip)
    _, _, at, depth = plant.crossing(rig, copy, pair, known=thumb_in_palm(rig, copy, pair))
    if depth <= limit:
        raise Wrong(f"the driver plants the thumb only {depth * 1000:.1f} mm deep, and the limit is {limit * 1000:.1f}")
    said = bench.judge(copy, "x3planted")["faults"]
    if not any(is_crossing_of(own, pair) for own in said):
        raise Wrong(f"a thumb {depth * 1000:.1f} mm deep in the fingers at {at:.2f} s is not seen: {brief(said)}")
    return f"solved, fingers and thumb at most {true:.1f} mm deep on the way; planted {depth * 1000:.1f} mm: {brief([own for own in said if is_crossing_of(own, pair)])}", f"solved below {limit * 1000:.1f} mm, and the planted thumb is a FAIL"
