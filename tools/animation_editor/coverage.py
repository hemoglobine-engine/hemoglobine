"""Rows P: the exports, the checkers of the book, and the planted faults that every gate must see."""
import hashlib
import json

from . import pictures, plant
from .bench import GATE, INDEPENDENT, Wrong, brief, fault_named, near, python, row
from .collision import is_crossing_of, plant_pair
from .rig import length, sub
from .session import ROOT, Broken

BOOK = ROOT / "docs/animation-compendium"
JOHN_LEG, FILE_LEG = 0.900, 0.926  # metres, plan 28 row P6


def moving(bench, tag):
    """An action of 1.5 s in which the trunk, both arms and the head move and both feet stand."""
    name = bench.add(tag, extend=1)
    for text in ("spine.flex=18", "spine.twist=10", "upperarm_r.flex=45", "lowerarm_r.flex=60", "upperarm_l.side=20", "lowerarm_l.flex=25"):
        bench.do("animation_joint", name, text)
        bench.settle()
    return name


def rows_of(text):
    return [line.split(maxsplit=2) for line in text.splitlines() if line.startswith(("PASS", "WARN", "FAIL"))]


@row("P1", "coverage", INDEPENDENT)
def checkers_of_the_book(bench):
    name, told, bad = moving(bench, "p1"), [], []
    duration = bench.settle()["duration"]
    for kind, script in (("motion", "check.py"), ("hands", "check_hands.py")):
        file = bench.export(name, kind)
        data = json.loads(file.read_text())
        frames, fps = len(data["frames"]), data["fps"]
        if fps < 60:
            bad.append(f"{kind} has {fps} frames a second")
        if kind == "motion":
            if not all(data.get("radii", {}).get(key, 0) > 0 for key in ("trunk", "forearm", "shank")):
                bad.append("radii are missing, so GATE-14 is not tested")
            if data["kind"] not in ("walk", "run") and frames / fps < duration + 1.0 - 2 / fps:
                bad.append(f"{frames / fps:.2f} s for a clip of {duration:.2f} s, and not 0.5 s more on each side")
        code, text = python([f"code/{script}", file], BOOK, bench.out / f"{name}.{kind}.log")
        rows = rows_of(text)
        if code or not rows or any(verdict == "FAIL" for verdict, *_ in rows):
            bad.append(f"{script} gives exit {code}: " + " | ".join(" ".join(own) for own in rows if own[0] == "FAIL")[:400] + ("" if rows else text[-200:]))
        for own in rows:
            if own[0] == "WARN":
                bench.note(f"{script} {' '.join(own)}")
        told.append(f"{script} exit {code}, {len(rows)} gates, {sum(own[0] == 'WARN' for own in rows)} WARN, {frames} frames at {fps:g}")
    if bad:
        raise Wrong(" | ".join(bad))
    return "; ".join(told), "exit 0, no FAIL, 60 frames a second, 0.5 s on each side, radii there"


@row("P2", "coverage", INDEPENDENT)
def faults_of_the_book(bench):
    # A lost frame shows only in a leg that swings, so CHECK-5 needs a walk. Its name is fixed: the editor knows a gait by it.
    if "walk_f" not in bench.editor.animation()["clip_names"]:
        if bench.is_dwar:
            raise Broken("this library has no walk_f, and the driver makes no gait in a project of the user")
        bench.names.append("walk_f")
        bench.do("animation_add", "walk_f", "gait")
    else:
        bench.do("animation", "walk_f")
    bench.settle()
    file = bench.export("walk_f")
    code, text = python([ROOT / "tools/compendium_faults.py", "--motion", file], ROOT, bench.out / "p2.log")
    lines = [line for line in text.splitlines() if line.startswith(("CAUGHT", "MISSED"))]
    if code or len(lines) != 4 or any(line.startswith("MISSED") for line in lines):
        raise Wrong(f"exit {code}: " + " | ".join(lines or text.splitlines()[-3:]))
    return " | ".join(lines), "swapped sides, 3 cm lower, an ankle moved by 10 % of the way and a lost frame each FAIL"


@row("P3", "faults", GATE, parts=3)
def every_gate_sees_its_fault(bench):
    rig = bench.rig()
    clean = bench.solved(moving(bench, "p3"))
    cases = {case: (lambda clip, own=own: own(rig, clip)) for case, own in plant.PLANTS.items()}
    if rig.capsules:
        for pair in plant.pair_classes(rig):
            cases["cross_" + "_".join(pair)] = lambda clip, pair=pair: plant_pair(bench, clip, pair)
    else:
        raise Broken("no capsules for this body, so no crossing can be planted. Give the table of the preview program with --capsules")
    limits = {"crossing": 0.01 * rig.height}
    bad, told, absent = [], [], []
    own_cases = bench.mine(cases.items())
    for number, (case, fault) in enumerate(own_cases):
        copy = plant.copy_of(clean)
        kind, names, at, value = fault(copy)
        if kind == "crossing" and value <= limits[kind]:
            absent.append(case)
            bench.note(f"{case}: not planted. The deepest legal pose that the search finds is {value * 1000:.1f} mm, and a clip without a source may have {limits[kind] * 1000:.1f} (GATE-14)")
            continue
        state = bench.judge(copy, f"p3x{number}")
        when = at if kind in ("limit", "flip", "crossing", "knee") else None
        own = [f for f in state["faults"] if when is None or f["from"] - 0.02 <= when <= f["to"] + 0.02]
        hits = [f for f in own if is_crossing_of(f, names)] if kind == "crossing" else [f for f in own if fault_named([f], kind, names)]
        if hits:
            told.append(f"{case} {hits[0]['value']:.3g} {hits[0]['unit']}")
        else:
            bad.append(f"{case}: wanted {kind} {' '.join(names)}, the gate says {brief(state['faults'])}")
    if bad:
        raise Wrong(f"{len(bad)} of {len(own_cases)} are missed. " + " | ".join(bad))
    return f"{len(told)} of {len(own_cases)} in this part, {len(cases)} in all, {len(absent)} pairs that no legal pose crosses{' (' + ', '.join(absent) + ')' if absent else ''}: " + ", ".join(told), "each fault is a FAIL that names it"


@row("P4", "pictures", "PICTURE")
def sheets(bench):
    name = moving(bench, "p4")
    files = []
    for side in ("front", "side_left", "side_right", "hand_l", "hand_r"):
        file = (bench.out / f"p4-{side}.png").resolve()
        file.unlink(missing_ok=True)
        bench.do("animation_sheet", name, f"{side}={file}")
        state = bench.editor.wait(lambda s: s["sheet"]["state"] in ("done", "failed"), f"sheet {side}", 60.0)
        if state["sheet"]["state"] == "failed" or not file.exists() or not file.with_suffix(".json").exists():
            raise Wrong(f"{side}: {state['sheet']['problem'] or 'no picture or no file.json beside it'}")
        count = json.loads(file.with_suffix(".json").read_text())
        files.append(f"{file} {count.get('columns', '?')}x{count.get('rows', '?')}")
    return "answer the six questions of WORK-7 on " + ", ".join(files), "yes and no answers for each sheet, and the questions of chapter 15 for the hands"


@row("A9", "crops", "PICTURE")
def looks_of_the_handles(bench):
    """The window in the four looks that an action can reach. The hovered grip, which is white, and a drag, which shows only its axis with the number, need the
    mouse of a person."""
    name, files = bench.add("a9"), []

    def shoot(look, wanted=None):
        bench.do("animation_time", name, "0.5")
        state = pictures.ready(bench.editor)
        if wanted and not wanted(state):
            raise Wrong(f"{look}: selected '{state['selected']}', blocked by '{state['blocked_by']}' {state['blocked_reason']}")
        file = (bench.out / f"a9-{look}.png").resolve()
        bench.editor.look(file)
        files.append(str(file))

    bench.do("animation_select", name, "")
    shoot("idle", lambda s: not s["selected"])
    bench.select(name, "hand_l", "move", "world")
    shoot("selected", lambda s: s["selected"] == "hand_l")
    bench.do("animation_move", name, "x=0.4")
    bench.settle()
    shoot("blocked", lambda s: s["blocked_by"] == "contact")
    bench.do("animation_undo", name)
    bench.select(name, "lowerarm_l", "turn", "local")
    bench.do("animation_turn", name, "flex=170")
    bench.settle()
    shoot("limit", lambda s: s["blocked_by"] in ("limit", "contact"))
    return "look at " + ", ".join(files) + ", and take the hovered grip and a drag on one axis with the mouse", "selected is amber, the hovered grip white, a drag shows its axis and number, the allowed arc is drawn, a block is red with both shapes named"


@row("P5", "coverage", INDEPENDENT)
def the_book_is_untouched(bench):
    bad, count = [], 0
    for line in (BOOK / "audit/SHA256SUMS").read_text().splitlines():
        wanted, file = line.split(maxsplit=1)
        count += 1
        path = BOOK / file.lstrip("*")
        if not path.exists() or hashlib.sha256(path.read_bytes()).hexdigest() != wanted:
            bad.append(file)
    if bad:
        raise Wrong(f"{len(bad)} of {count} files differ: {', '.join(bad[:6])}")
    return f"{count} files of the book have their sums", "all"


@row("P6", "coverage", INDEPENDENT)
def leg_of_the_body(bench):
    data = json.loads(bench.export(bench.add("p6")).read_text())
    rest, up = data["rest"], data["axes"]["up"]
    height = lambda name: sum(a * b for a, b in zip(rest[name], up))
    legs = [length(sub(rest[f"hip_{s}"], rest[f"knee_{s}"])) + length(sub(rest[f"knee_{s}"], rest[f"ankle_{s}"])) + height(f"ankle_{s}") - height(f"heel_{s}") for s in "lr"]
    wanted = JOHN_LEG if bench.is_dwar else FILE_LEG
    if any(not near(leg, wanted, 0.001) for leg in legs):  # the plan gives three digits
        raise Wrong(f"{legs[0]:.4f} and {legs[1]:.4f} m, wanted {wanted:.3f}")
    return f"{legs[0]:.4f} and {legs[1]:.4f} m", f"{wanted:.3f} m" + ("" if bench.is_dwar else " (the skeleton file. John has 0.900, row P6 on DWAR)")
