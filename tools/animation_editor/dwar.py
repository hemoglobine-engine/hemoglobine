"""Rows D: the real body of DWAR, in a work tree of its own. The game is never started."""
import subprocess

from .bench import EDITOR, Wrong, near, row
from .session import FIXTURE, Broken

PIN = "874a2a4f"  # plan 28 row D1, tools/engine.version of DWAR
MAIN = "/Users/alex/projects/dwar"
# What S7 of the plan changes in DWAR.
OWN = {"tools/character_preview/main.blood", "character/sculpt/person_skeleton.blood", "assets/skeletons/humanoid.json"}


def git(folder, *words):
    return subprocess.run(["git", "-C", str(folder), *words], capture_output=True, text=True, check=True).stdout


def needs_dwar(bench):
    if not bench.is_dwar:
        raise Broken("this row belongs to DWAR: --project dwar --root /Users/alex/projects/dwar-wt/plan-28")


@row("D1", "dwar", EDITOR)
def johns_body(bench):
    needs_dwar(bench)
    state = bench.editor.warm("humanoid")
    version = (bench.root / "tools/engine.version").read_text().strip()
    if not version.startswith(PIN) or not state["body"] or state["problem"] or state["creature"] != "humanoid":
        raise Wrong(f"pin {version[:8]}, body '{state['body']}', problem '{state['problem']}'")
    program = bench.root / "out/character_preview"
    if not program.exists():
        raise Wrong("the preview program of the project was not built")
    return f"pin {version[:8]}, the project's own program draws '{state['body']}', {len(state['joints'])} joints", f"preview_ready, John, the wire format of {PIN}"


@row("D3", "dwar", EDITOR)
def the_users_clip(bench):
    needs_dwar(bench)
    original = f"{MAIN}/assets/animation/clips/new_animation.json"
    text = open(original).read()
    name = bench.add("d3")
    before = bench.settle()["undo_steps"]
    bench.path(name).write_text(text.replace('"name": "new_animation"', f'"name": "{name}"', 1))
    bench.editor.wait(lambda s: s["undo_steps"] > before, "reading of the copy", 20.0)
    bench.settle()
    bench.key(name, 2)
    state = bench.select(name, "upperarm_l", "turn", "local")
    if state["error"]:
        raise Wrong(f"the copy does not open: {state['error']}")
    own = next(axis for axis in state["joint"]["axes"] if axis["axis"] == "twist")
    pushed = bench.turn(name, "twist=5")
    if not near(own["value"], 85, 0.1) or not near(own["max"], 85, 0.1) or pushed["blocked_by"] != "limit":
        raise Wrong(f"twist {own['value']:.1f} of {own['max']:.1f}, 5 more: blocked by '{pushed['blocked_by']}'")
    if open(original).read() != text:
        raise Wrong("the original has other bytes")
    return f"twist {own['value']:.1f}, the ring ends at {own['max']:.1f}, '{pushed['blocked_reason']}', the original keeps its {len(text)} bytes", "opens, the ring shows the limit, the original is untouched"


@row("D4", "dwar_after", EDITOR)
def nothing_left(bench):
    """Runs without an editor of its own, so it sees what the other groups left."""
    needs_dwar(bench)
    left = [str(path.relative_to(bench.root)) for path in (bench.root / "assets").rglob(FIXTURE + "*")]
    main = [line for line in git(MAIN, "status", "--porcelain", "-uall").splitlines() if FIXTURE in line or line[3:] in OWN]
    changed = [line[3:] for line in git(bench.root, "status", "--porcelain", "-uall").splitlines()]
    other = [path for path in changed if path not in OWN and not path.startswith("out/")]
    if left or main or other:
        raise Wrong(f"fixtures left {left}, main {main}, other changes in the work tree {other[:8]}")
    return f"main has nothing of this plan, the work tree has {len(changed)} changed files, all of S7", "main untouched, no fixture left"
