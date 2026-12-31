"""Rows A11 and R5 to R9: the old actions against the baseline, the clips of the engine, the compiler, the packed app and the clock."""
import json
import os
import re
from pathlib import Path
import statistics
import subprocess
import sys
import time

from . import regression
from .bench import EDITOR, INDEPENDENT, Wrong, brief, row
from .replay import Replay
from .session import ROOT, SHARED_MOTION, Broken, copy, remove_tree

BLOOD = os.environ.get("BLOOD", str(Path.home() / ".blood/bin/blood"))
COMPILE_SECONDS = 1500  # no source, a full check on a busy Mac
# What plan 28 changes on purpose in the answers of the old actions. Such a difference is printed and is no fault.
# What the plan changes in the answers to the old actions, each with the row or the decision that asks for it.
MEANT = (
    ("views", "new views, rows A9 and A10 and the contract of `animation_view`"), ("values", "sliders with the ranges of the rig, row L1"), ("shows_controls", "handles on every body, row A12"),
    ("Only the human body has handles", "handles on every body, row A12"), ("Expected -", "sliders with the ranges of the rig, row L1"), ("The available views are", "new views, rows A9 and A10"),
    ("does not go to the game:", "a clip with a fault stays out of the game, row L8 and Design 2"), ("These overlays need the human pose editor", "overlays on every body, row A12"), ("Choose a joint-key clip first", "`animation_joint` on a human, contract"),
)


def baseline(bench, script):
    folder = Path(bench.options.baseline_from)
    file = folder / "states" / f"{script}.json"
    if not file.exists():
        raise Broken(f"no baseline at {file}. Make it with --baseline {folder} and the editor of the old revision")
    return json.loads(file.read_text())


def judged(before, after):
    """The differences of two records of a script: the wrong ones, the steps that are solved now and were open before, and the meant ones by their reason."""
    # A clip that a gate refuses stays unpublished in the states that follow, and nothing else of them changes by it.
    wrong, meant, solved_now = [], {}, set()
    held_back = next((i + 1 for i, row_ in enumerate(after) if "does not go to the game:" in row_.get("refusal", "")), len(after) + 1)
    for line in regression.difference(before, after):
        step = int(line.split()[1])
        reason = next((why for sign, why in MEANT if f"state {sign} " in line or sign in line and "refusal" in line), "")
        if not reason and step >= held_back and any(f"state {key} " in line for key in ("can_publish", "waits_for_game", "can_show_game")):
            reason = "follows from the refused publish, row L8"
        old, new = before[step - 1], after[step - 1]
        verdicts = [own.get("status") or own.get("state", {}).get("status") for own in (old, new)]
        if not reason and verdicts == ["Not solved", "Solved"] and old.get("sources") == new.get("sources") and any(word in line for word in ("status", "issues", "can_publish", "waits_for_game", "faults")):
            # Only with the same source, and only from open to solved. The clip itself is measured below.
            reason, solved_now = "the solver holds now what it lost before, row C3", solved_now | {step}
        if not reason and "state can_publish was True, is False" in line and new["state"].get("faults"):
            reason = "a clip with a fault cannot go to the game, row L8 and Design 2"
        if not reason and "clip_corrections/" in line and corrections(old) == corrections(new):
            reason = "a correction names the hash of its sources, and the skeleton file has the new pairs of row C1"
        if not reason and any(f"state {key} " in line for key in ("correction", "can_apply_correction")) and unedited(new) and corrections(old) == corrections(new):
            reason = "a correction without edits says `waiting` until its file is written and `current` after it, and the two records were read at different moments"
        if not reason and ": state issues " in line and verdicts == ["Not solved", "Not solved"] and old["sources"] == new["sources"] and holds_of(new) <= holds_of(old):
            reason = "the same clip stays open with no new hold, its numbers come from the true distance of row C2"
        if reason:
            meant.setdefault(reason, []).append(line)
        else:
            wrong.append(line)
    return wrong, solved_now, meant


def replayed(bench, scripts):
    if bench.is_dwar:
        raise Broken("the baseline is made with the sample hello, so this row runs there")
    bad, count, meant = [], 0, {}
    for script in scripts:
        before = baseline(bench, script)
        name = f"plan28_{script}"
        bench.names += [name, "idle", "crouch_idle", "walk_f"]
        after = regression.record(bench.editor, bench.assets, script)
        (bench.out / f"{script}.json").write_text(json.dumps(after, indent=1))
        count += len(before)
        wrong, solved_now, own_meant = judged(before, after)
        bad += [f"{script} {line}" for line in wrong]
        for reason, lines in own_meant.items():
            meant[reason] = meant.get(reason, 0) + len(lines)
            for line in lines:
                bench.note(f"meant, {reason}: {script} {line}"[:300])
        if solved_now:
            bad += still_open(bench, name, after[max(solved_now) - 1], script)
        # The next script has a library without the clips of this one, and with the tables as they came.
        for path in list(bench.assets.glob("animation/*/*")) + list(bench.assets.glob("animation/*/*/*")) + list(bench.assets.glob("clip_corrections/*")):
            if path.is_file() and path.name.split(".")[0] in bench.names:
                path.unlink()
                own = path.relative_to(bench.assets)
                if str(own).removeprefix("animation/") in SHARED_MOTION:
                    copy(bench.stage.engine / own, path)
        bench.editor.quit()
        bench.editor.start()
    told = "; ".join(f"{often} x {reason}" for reason, often in sorted(meant.items(), key=lambda own: -own[1]))
    if bad:
        raise Wrong(f"{len(bad)} differences in {count} steps. " + " | ".join(own[:260] for own in bad[:6]) + f". Meant: {told}")
    return f"{count} steps of {', '.join(scripts)} give the state and the bytes of the baseline, {sum(meant.values())} meant differences: {told or 'none'}", "equal"


def holds_of(step):
    """What the solver of an open clip has lost, without the numbers."""
    return {re.sub(r"[-\d.]+ (mm|cm|s)", "#", text.split(":")[0]) for text in step["state"]["issues"]}


def unedited(step):
    """Whether every correction file holds just the edits that the built clip has."""
    return all(own["edits"] == own["built_edits"] for own in corrections(step).values())


def corrections(step):
    """The files of corrections after a step without the hash of their sources, which a change of the skeleton file changes too."""
    found = {}
    for file, text in step["sources"].items():
        if file.startswith("clip_corrections/"):
            found[file] = {key: value for key, value in json.loads(text).items() if key != "sources_sha256"}
    return found


def still_open(bench, name, step, script):
    """A clip that the old solver left open and the new one calls solved must be clean by the replay of the driver, or the new word is worth nothing."""
    text = next(text for file, text in step["sources"].items() if file.endswith(f"{name}.json"))
    before = bench.editor.animation()["undo_steps"]
    bench.do("animation", name)
    if bench.path(name).read_text() != text:
        bench.path(name).write_text(text)
        bench.editor.wait(lambda s: s["undo_steps"] != before, "reading of the source of that step", 20.0)
    try:
        replay = Replay(bench.rig(), bench.solved(name))
    except Broken as problem:
        return [f"{script}: the clip that is solved now cannot be measured: {problem}"]
    found = replay.crossings(bench.rig().collide) + replay.limits()
    bench.note(f"{script}: the clip that the old solver left open has {len(found)} faults at {len(replay.times)} poses")
    return [f"{script}: called solved, and {brief(found)}"] if found else []


@row("A11", "camera", INDEPENDENT, parts=4)
def pulls_without_a_grip(bench):
    """The row asks for the bytes of the source and for nothing else. What the solver says about the clip is told, and row R5 judges the states."""
    bad, count, same = [], 0, 0
    for script in bench.mine(regression.DRAGS):
        before, name = baseline(bench, script), f"plan28_{script}"
        bench.names.append(name)
        after = regression.record(bench.editor, bench.assets, script)
        (bench.out / f"{script}.json").write_text(json.dumps(after, indent=1))
        for number, (old, new) in enumerate(zip(before, after), 1):
            count += 1
            if old["sources"] == new["sources"]:
                same += 1
            else:
                bad.append(f"{script} {number} {json.loads(old['text'])['moves'][0]}: {pull_difference(old, new, name)}")
            if old["status"] != new["status"] or old["issues"] != new["issues"]:
                bench.note(f"{script} {number}: {old['status']} with {len(old['issues'])} issues, now {new['status']} with {len(new['issues'])}")
    if bad:
        raise Wrong(f"{same} of {count} pulls give the old bytes. " + " | ".join(bad))
    return f"{count} pulls give the bytes of the baseline", "the source bytes of 80438a32"


def pull_difference(old, new, name):
    """The numbers of the pulled key that differ, the largest difference of an angle first."""
    keys = [json.loads(next(text for file, text in own["sources"].items() if file.endswith(f"{name}.json")))["keys"][1] for own in (old, new)]
    a, b = ({**{key: value for key, value in (own.get("body") or {}).items()}, **{f"{hand['hand']} {angle['dof']}": angle["degrees"] for hand in own.get("hands", []) for angle in hand.get("angles", [])}} for own in keys)
    other = sorted(((abs((a.get(key) or 0) - (b.get(key) or 0)), f"{key} {a.get(key)} is {b.get(key)}") for key in {**a, **b} if a.get(key) != b.get(key)), reverse=True)
    return ", ".join(text for _, text in other[:3]) or "only the text differs"


@row("R5", "old", INDEPENDENT, parts=4)
def old_actions(bench):
    return replayed(bench, bench.mine(regression.SCRIPTS))


def run(command, log, cwd=ROOT, seconds=COMPILE_SECONDS, **environment):
    done = subprocess.run(list(map(str, command)), cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=seconds, env=dict(os.environ, BLOOD=BLOOD, **environment))
    Path(log).write_text(done.stdout)
    return done.returncode, done.stdout


def turnstile(options, *command):
    return [options.turn, *command] if options.turn else list(command)


def modules_verdict(root, log):
    code, text = run([Path(root) / "tools/modules.py"], log, cwd=root)
    return [f"exit {code}", *text.strip().splitlines()]


def studio_of(options, root):
    """The program that --studio names, or a new build of the work tree. The turnstile holds only the compiler, so nobody waits for the clips."""
    if options.studio:
        return Path(options.studio).resolve()
    program = Path(root) / "samples/studio/out/studio"
    program.parent.mkdir(exist_ok=True)
    code, text = run(turnstile(options, BLOOD, "build", "studio.main", "-o", program), f"{program}.log", cwd=root)
    if code:
        raise Broken("the studio does not build: " + text.strip()[-300:])
    return program


def studio_check(options, root, log):
    """The verdict of every built clip of the engine."""
    code, text = run([studio_of(options, root), "check"], log, cwd=Path(root) / "samples/studio")
    return [f"exit {code}", *text.strip().splitlines()]


@row("R6", "clips", INDEPENDENT, parts=2)
def clips_of_the_engine(bench):
    if bench.part[0] == 1:
        old = Path(bench.options.baseline_from) / "verdicts.json"
        if not old.exists():
            raise Broken(f"no baseline at {old}")
        before = json.loads(old.read_text())
        after = {"modules": modules_verdict(ROOT, bench.out / "modules.txt"), "studio": studio_check(bench.options, ROOT, bench.out / "studio.txt")}
        (bench.out / "verdicts.json").write_text(json.dumps(after, indent=1))
        bad = [f"{key}: {line}" for key in before for line in sorted(set(after[key]) ^ set(before[key]))]
        if bad:
            raise Wrong(f"{len(bad)} lines differ. " + " | ".join(bad[:8]))
        return f"{len(before['studio'])} lines of the studio and {len(before['modules'])} of tools/modules.py", "equal to the baseline"
    fresh = bench.out.resolve() / "rebuild"
    if fresh.exists():
        remove_tree(fresh)
    (fresh / "samples/studio").mkdir(parents=True)
    (fresh / "assets/animation/built").mkdir(parents=True)
    for source, target in ((ROOT / "assets", fresh / "assets"), (ROOT / "assets/animation", fresh / "assets/animation")):
        for path in source.iterdir():
            if path.name not in ("animation", "built"):
                (target / path.name).symlink_to(path)
    code, text = run([studio_of(bench.options, ROOT), "build"], bench.out / "rebuild.txt", cwd=ROOT / "samples/studio", STUDIO=str(fresh / "samples/studio"))
    made = sorted((fresh / "assets/animation/built").glob("*.clip"))
    other = [path.stem for path in made if path.read_bytes() != (ROOT / "assets/animation/built" / path.name).read_bytes()]
    missing = sorted({path.stem for path in (ROOT / "assets/animation/built").glob("*.clip")} - {path.stem for path in made})
    remove_tree(fresh)
    if other or not made:
        raise Wrong(f"{len(other)} of {len(made)} rebuilt clips have other bytes: {', '.join(other[:20])}. Exit {code}: {text.strip()[-200:]}")
    bench.note(f"not rebuilt by `studio build`: {len(missing)} clips that other programs make")
    return f"{len(made)} rebuilt clips have the bytes of the installed ones", "byte for byte"


@row("R7", "compiler", INDEPENDENT)
def compiler(bench):
    changed = subprocess.run(["git", "diff", "--name-only", "--diff-filter=AM", bench.options.start], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
    blood = [path for path in changed if path.endswith(".blood")]
    steps = [("check", turnstile(bench.options, BLOOD, "check", ".")), ("editor", turnstile(bench.options, BLOOD, "check", "game_editor.main")), ("modules", [ROOT / "tools/modules.py"]), ("whitespace", ["git", "diff", "--check", bench.options.start])]
    if blood:
        steps.insert(2, ("lint", [BLOOD, "lint", *blood]))
    told, bad = [], []
    for name, command in steps:
        code, text = run(command, bench.out / f"r7-{name}.txt")
        told.append(f"{name} {code}")
        if code:
            bad.append(f"{name} gives {code}: {text.strip()[-300:]}")
    if bad:
        raise Wrong(" | ".join(bad))
    return ", ".join(told) + f", {len(blood)} changed .blood files", "all 0"


@row("R8", "app", EDITOR)
def the_packed_app(bench):
    """The app takes the engine and the shader compiler out of itself, whatever the driver sets (apps/game_editor/bundle.blood)."""
    app = bench.options.app
    if not app:
        raise Broken("give the program inside of the app with --app 'out/Hemoglobine Editor.app/Contents/MacOS/…'")
    command = [sys.executable, ROOT / "tools/animation_editor_check.py", "--project", bench.options.project, "--root", bench.root, "--editor", app, "--rows", "A1,A6,L3,C2", "--first-pairs", "4", "--jobs", str(max(bench.options.jobs, 1)), "--out", bench.out / "app"]
    if bench.options.studio:
        command += ["--studio", bench.options.studio]
    if bench.options.capsules:
        command += ["--capsules", bench.options.capsules]
    code, text = run(command, bench.out / "app.txt")
    lines = [line for line in text.splitlines() if line.startswith(("PASS", "FAIL"))]
    if code or not lines:
        raise Wrong(" | ".join(line for line in lines if line.startswith("FAIL"))[:600] or text.strip()[-300:])
    return f"{len(lines)} rows pass on {app}", "A1, A6, L3 and four pairs of C2 pass"


KEYS = (2, 8, 20)
# One free pull and one into its end for every kind of handle: the hand and the leg into the body, the hips and the spine to where they stop.
CLOCKED = {"hand": ("hand_l", "move", "animation_move", "z=-0.03", "x=0.4"), "foot": ("foot_l", "move", "animation_move", "y=0.03", "x=0.4"),
           "hips": ("pelvis", "move", "animation_move", "y=-0.03", "y=-0.8"), "spine": ("spine", "turn", "animation_turn", "flex=5", "flex=90")}


@row("R9", "clock", EDITOR, parts=3)
def time_of_a_step(bench):
    """The time of one pull at the last key of a clip with 2, 8 and 20 keys, half a second apart. The clock says what a person waits on this Mac now, and the
    seconds of work say what the editor costs, whatever else runs."""
    told = []
    for count in bench.mine(KEYS):
        name = bench.add(f"r9k{count}")
        # The weight is on the right foot, so that the left one can be lifted.
        bench.rewrite(name, lambda data: data.update(keys=[{"time": k * 0.5, "body": {"weight": 1}} for k in range(count)]))
        bench.settle()
        for kind, (joint, handle, action, free, far) in CLOCKED.items():
            for label, text in (("free", free), ("blocked", far)):
                wall, work, ends = [], [], set()
                for _ in range(3):
                    bench.key(name, count)
                    bench.select(name, joint, handle, "world" if handle == "move" else "local")
                    steps, used, begin = bench.settle()["undo_steps"], bench.editor.cpu_seconds(), time.perf_counter()
                    reply = bench.do(action, name, text)
                    wall.append((time.perf_counter() - begin) * 1000)
                    work.append((bench.editor.cpu_seconds() - used) * 1000)
                    ends.add(reply["blocked_by"] or "free")
                    # Undone at once: what the solver makes of a body at the end of its range is no part of the pull, and it can take long.
                    while bench.editor.animation()["undo_steps"] > steps:
                        bench.do("animation_undo", name)
                bench.note(f"{count} keys, {kind} {text}: {statistics.median(wall):.0f} ms on the clock (most {max(wall):.0f}), {statistics.median(work):.0f} ms of work, {'/'.join(sorted(ends))}")
                told.append((label, statistics.median(wall), statistics.median(work), f"{kind} at {count} keys"))
    parts = []
    for label in ("free", "blocked"):
        own = [row for row in told if row[0] == label]
        slow = max(own, key=lambda row: row[2])
        parts.append(f"{label}: work {statistics.median(row[2] for row in own):.0f} ms in the middle, at most {slow[2]:.0f} ({slow[3]}), clock at most {max(row[1] for row in own):.0f} ms")
    return f"measured under load {os.getloadavg()[0]:.0f}, {'; '.join(parts)}", "decides nothing"
