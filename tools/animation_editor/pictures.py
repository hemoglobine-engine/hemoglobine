"""Pictures of the window for the rows R1 and R2: every page and menu, and the Animation tab with a clip that stands still."""
import time

from .session import Broken, Refused

LEFT = ("files", "objects", "level", "dialogue", "timeline", "viewer")
RIGHT = ("object", "light", "weather", "water", "fog", "layer", "puddles", "terrain", "material", "particles", "assets", "accessibility", "commands")
DRAWER = ("log", "problems", "goals", "speed", "values", "saves", "status_effects", "memory")
# The page of the particles plays its sparks. The shell of the person draws its prompt with the time and the branch, so this picture differs between two runs of one program. It comes last,
# because the drawer stays open below the pages that follow, and the sheet for the export stands above it.
NEVER_STILL = ("drawer-terminal", "other-export", "right-particles")
MENUS = ("menu_project", "menu_run", "menu_undo", "menu_new", "menu_insert", "menu_object", "menu_snap", "menu_view")
OTHERS = ("history", "agents", "requests")
# Nothing that an agent can do closes this sheet, so it comes after everything else.
SHEETS = ("export",)
SETTLE_SECONDS = 0.6  # no source, the window draws ten times a second and a panel asks once a second
CLIPS = ("idle", "walk_f", "dig")


def shown(editor, name, text=""):
    try:
        editor.ask("do", action="show", name=name, text=text)
    except Refused as problem:
        return str(problem)
    time.sleep(SETTLE_SECONDS)
    return ""


def pages(editor, folder, told=print):
    """Rows R1: every page that `show` knows, one picture each."""
    refused = {}
    for group, names in (("left", LEFT), ("right", RIGHT), ("drawer", DRAWER), ("menu", MENUS), ("other", OTHERS)):
        for name in names:
            editor.ask("do", action="show", name="menu_close", text="")
            editor.ask("do", action="show", name="objects", text="")
            reason = shown(editor, name)
            if reason:
                refused[name] = reason
                continue
            editor.look(folder / f"{group}-{name}.png")
            told(f"{group}-{name}")
    editor.ask("do", action="show", name="menu_close", text="")
    shown(editor, "find", "animation")
    editor.look(folder / "other-find.png")
    editor.ask("do", action="show", name="menu_close", text="")
    editor.ask("do", action="start_screen", name="", text="")
    time.sleep(SETTLE_SECONDS)
    editor.look(folder / "other-start_screen.png")
    editor.ask("do", action="close_start_screen", name="", text="")
    editor.ask("do", action="show", name="objects", text="")
    refused["terminal"] = shown(editor, "terminal")
    editor.look(folder / "drawer-terminal.png")
    for name in SHEETS:
        refused[name] = shown(editor, name)
        editor.look(folder / f"other-{name}.png")
    return {name: reason for name, reason in refused.items() if reason}


def ready(editor, seconds=100.0):
    """Waits for a finished picture of the body. `Editor.warm` has seen to the shaders."""
    end = time.monotonic() + seconds
    while True:
        state = editor.animation()
        if state.get("preview_ready") and state.get("body") and not state.get("problem"):
            break
        if time.monotonic() > end:
            raise Broken(f"no picture of the body in {seconds:.0f} s: {state.get('problem') or state.get('status')}")
        time.sleep(0.3)
    # The edges are smooth after 16 frames of 16 ms (panels/animation/animation.blood SETTLING_FRAMES, BODY_FRAME).
    before = None
    for _ in range(40):
        time.sleep(0.4)
        state = editor.animation()
        now = {key: state.get(key) for key in ("clip", "seconds", "status", "view", "list_offset", "notice", "problem")}
        if now == before:
            return state
        before = now
    return state


def stage(editor, folder, told=print, clips=CLIPS, checked_seconds=300.0):
    """Row R2: the Animation tab in every view, with the handles hidden and shown, at a fixed time of a clip."""
    editor.warm()
    end = time.monotonic() + checked_seconds
    while editor.animation().get("to_check") and time.monotonic() < end:  # the marks of the list change until every clip is read
        time.sleep(0.5)
    for clip in clips:
        state = editor.do("animation", clip)
        if state["is_playing"]:
            editor.do("animation_play", clip)
        for hidden in (True, False):
            if editor.animation()["shows_controls"] == hidden:
                editor.do("animation_controls")
            for view in state["views"][:5]:
                editor.do("animation_view", view)
                editor.do("animation_time", clip, "0.25")  # no source, a time inside of each clip
                ready(editor)
                editor.look(folder / f"animation-{clip}-{view}-{'hidden' if hidden else 'handles'}.png")
                told(f"animation-{clip}-{view}")
