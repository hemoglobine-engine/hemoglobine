#!/usr/bin/env python3
"""Proves the animation editor by its own actions, without a window: tools/animation_editor_check.py --project PROJECT --rows IDS --out out/plan-28/RUN

It starts the editor of this work tree (or --editor PROGRAM), makes clips with the names plan28_* through the socket of the editor,
measures what comes out, and prints one line for each row of the acceptance matrix of plan 28:

  PASS A2 independent: 54 joints ... (wanted: ...)
  FAIL C2 [3/12] ...
  MOUSE, PICTURE: the row needs a hand on the pointer or an eye. The line says what to do, and it never counts as passed.

A row that cannot be judged is a FAIL with its reason. The exit code is 1 with any FAIL and 2 for a wrong call.
--rows takes IDs, ranges and letters: A1-A8,C2,U or all. Rows that are slow have parts, and the parts and the groups run in up to
three editors at the same time. --part 2/12 runs one part alone. --list shows the rows with who judges them.

  --project hello            the sample of the engine, with a copy of its rig and an empty library that goes away again
  --project dwar --root DIR  a work tree of DWAR with its own drawn body. --capsules TABLE gives the shapes of that body
  --baseline FOLDER          pictures of every page, the answers to every old action and the verdicts of the clips
  --compare OLD NEW          compares two such folders
"""
import argparse
import itertools
import json
from pathlib import Path
import re
import signal
import subprocess
import sys
import threading
import time

from animation_editor import agent, axes, collision, coverage, dwar, engine, history, limits, pictures, pointer, regression  # noqa: F401, each file adds its rows
from animation_editor.bench import ROWS, Bench, run_row
from animation_editor.session import HOSTS, ROOT, Broken, Editor, Refused, Stage

AT_ONCE = 3  # plan 28, contract: never more than three at the same time


class Stopped(Exception):
    pass


def stop(number, _):
    raise Stopped(f"signal {number}")


def order(name):
    return "ALCPUDRMX".index(name[0]), int(name[1:])


def every_row():
    return sorted({*ROWS, *pointer.MOUSE, *pointer.PICTURE}, key=order)


def chosen_rows(text):
    known, out = every_row(), []
    for word in text.replace(" ", ",").split(","):
        if not word:
            continue
        span = re.fullmatch(r"([A-Z])(\d+)-(?:[A-Z])?(\d+)", word.upper())
        if word == "all":
            found = known
        elif span:
            found = [name for name in known if name[0] == span[1] and int(span[2]) <= int(name[1:]) <= int(span[3])]
        elif len(word) == 1:
            found = [name for name in known if name[0] == word.upper()]
        else:
            found = [word.upper()] if word.upper() in known else []
        if not found:
            sys.exit(f"animation_editor_check.py: error: there is no row {word}. --list shows them")
        out += [name for name in found if name not in out]
    return sorted(out, key=order)


def line_of(result):
    part = f" [{result['part'][0]}/{result['part'][1]}]" if result["part"][1] > 1 else ""
    wanted = f" (wanted: {result['wanted']})" if result["wanted"] else ""
    return f"{result['verdict']} {result['row']}{part} {result['judged']}, {result['seconds']:.0f} s: {result['got']}{wanted}"


def run_group(options, rows):
    """All rows of one group in one editor. Whatever happens, the fixtures go."""
    group, part = ROWS[rows[0]]["group"], tuple(map(int, options.part.split("/")))
    out = Path(options.out)
    out.mkdir(parents=True, exist_ok=True)
    editor = Editor(options.editor, options.root, out, engine=options.shaders, project="" if options.project == "dwar" else options.host, name=f"editor-{group}-{part[0]}")
    bench, results = Bench(editor, options, group, part), []
    if options.first_pairs and group == "drags":
        rig = bench.rig
        def few(body="humanoid"):
            own = rig(body)
            own.collide = own.collide[:options.first_pairs]
            return own
        bench.rig = few

    def told(result):
        results.append(result)
        (out / f"result-{group}-{part[0]}.json").write_text(json.dumps(results, indent=1))
        print(line_of(result), flush=True)

    reason = ""
    try:
        bench.open()
        if group not in ("dwar_after", "clips", "compiler", "app"):
            editor.start()
            editor.open_animation("humanoid", seconds=options.ready)
            editor.warm("humanoid")
        for name in rows:
            if editor.child is not None and editor.child.poll() is not None:
                editor.quit()
                editor.start()
                editor.open_animation()
            run_row(bench, name, told)
    except (Broken, Refused, OSError) as problem:
        reason = f"cannot be judged: {problem}"
    except (Stopped, KeyboardInterrupt) as problem:
        reason = f"stopped before its end {problem}".strip()
    finally:
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
        signal.signal(signal.SIGINT, signal.SIG_IGN)
        for name in rows[len(results):] if reason else []:
            told(dict(row=name, verdict="FAIL", got=reason, wanted="", judged=ROWS[name]["judged"], part=list(part), group=group, seconds=0.0, notes=[]))
        bench.close()
    return results


def run_all(options, rows):
    """Each group and each part of a slow row in a process and an editor of its own."""
    jobs = []
    keyed = sorted((name for name in rows if name in ROWS), key=lambda name: (ROWS[name]["group"], order(name)))
    for group, names in itertools.groupby(keyed, key=lambda name: ROWS[name]["group"]):
        names = list(names)
        parts = ROWS[names[0]]["parts"]
        if options.first_pairs and names == ["C2"]:
            parts = 1
        jobs += [(group, names, f"{part}/{parts}") for part in range(1, parts + 1)]
    # The rows that look at what the others leave behind run last.
    last = [job for job in jobs if job[0] == "dwar_after"]
    waiting, running, results, lock = [job for job in jobs if job not in last], [], [], threading.Lock()
    base = [sys.executable, __file__]
    for name in ("project", "root", "editor", "shaders", "out", "capsules", "studio", "baseline_from", "old_skeleton", "old_capsules", "turn", "start", "app", "ready"):
        value = getattr(options, name)
        if value not in (None, ""):
            base += [f"--{name.replace('_', '-')}", str(value)]
    if options.first_pairs:
        base += ["--first-pairs", str(options.first_pairs)]
    if options.without_legs:
        base += ["--without-legs"]

    def work(host):
        while True:
            with lock:
                if not waiting:
                    return
                group, names, part = waiting.pop(0)
            child = subprocess.Popen([*base, "--host", host, "--group", group, "--rows", ",".join(names), "--part", part], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, start_new_session=True)
            with lock:
                running.append(child)
            seen = []
            for text in child.stdout:
                if text.startswith(("PASS ", "FAIL ", "PICTURE ")):
                    seen.append(text)
                with lock:
                    print(text, end="", flush=True)
            child.wait()
            with lock:
                running.remove(child)
                results.extend(seen)
                for name in names[len(seen):]:
                    own = f"FAIL {name} [{part}] the group {group} ended with code {child.returncode} before this row"
                    results.append(own)
                    print(own, flush=True)

    def workers(count):
        first = HOSTS.index(options.host)  # a second run beside this one begins with another sample
        threads = [threading.Thread(target=work, args=(HOSTS[(first + i) % len(HOSTS)],), daemon=True) for i in range(count)]
        for own in threads:
            own.start()
        for own in threads:
            while own.is_alive():
                own.join(0.2)

    try:
        workers(min(options.jobs, AT_ONCE))
        waiting += last
        workers(1)
    except (Stopped, KeyboardInterrupt):
        waiting.clear()
        for child in list(running):
            child.terminate()
        for child in list(running):
            child.wait()
        raise
    return results


def make_baseline(options):
    """Everything that a later editor is compared with. The same call with the new editor gives the other side."""
    out = Path(options.baseline).resolve()
    for name in ("pictures", "states"):
        (out / name).mkdir(parents=True, exist_ok=True)
    told = lambda *words: print(*words, flush=True)
    wanted = set((options.only or "pictures,states,verdicts").split(","))
    if "pictures" in wanted:
        # The sample as it is, so the Animation tab shows the library of the engine and the list of files is its own.
        if Stage(options.root).users.is_dir():
            print("the sample holds a staged library, so its pictures would show that one. Wait for the other run or take it away", file=sys.stderr)
            return 1
        for path in (out / "pictures").glob("*.png"):
            path.unlink()
        with Editor(options.editor, options.root, out, engine=options.shaders, project="hello", name="pictures") as editor:
            refused = pictures.pages(editor, out / "pictures", told)
        # An editor of its own: a page or a sheet that is still open would lie over the body.
        with Editor(options.editor, options.root, out, engine=options.shaders, project="hello", name="pictures-animation") as editor:
            pictures.stage(editor, out / "pictures", told)
        (out / "pictures/refused.json").write_text(json.dumps(refused, indent=1))
    if "states" in wanted:
        scripts = [*regression.SCRIPTS, *regression.DRAGS]
        scripts = [name for name in scripts if not options.scripts or name in options.scripts.split(",")]
        lock = threading.Lock()

        def work():
            while True:
                with lock:
                    if not scripts:
                        return
                    script = scripts.pop(0)
                begin = time.monotonic()
                try:
                    with Editor(options.editor, options.root, out, engine=options.shaders, project="hello", name=f"states-{script}") as editor:
                        rows = regression.record(editor, stage.assets, script)
                    (out / "states" / f"{script}.json").write_text(json.dumps(rows, indent=1))
                    told(f"{script}: {len(rows)} steps in {time.monotonic() - begin:.0f} s")
                except (Broken, Refused) as problem:
                    failed.append(script)
                    told(f"{script}: FAILED, {problem}")

        failed, stage = [], Stage(options.root)
        stage.take()
        try:
            threads = [threading.Thread(target=work) for _ in range(min(options.jobs, AT_ONCE))]
            for own in threads:
                own.start()
            for own in threads:
                own.join()
        finally:
            stage.leave()
        if failed:
            return 1
    if "verdicts" in wanted:
        verdicts = {"modules": engine.modules_verdict(options.modules_root or options.root, out / "modules.txt"), "studio": engine.studio_check(options, options.root, out / "studio.txt")}
        (out / "verdicts.json").write_text(json.dumps(verdicts, indent=1))
        told(f"verdicts: {len(verdicts['modules'])} lines of modules.py, {len(verdicts['studio'])} of the studio")
    return 0


def compare(options):
    old, new = map(Path, options.compare)
    bad = 0
    if (old / "pictures").is_dir() and (new / "pictures").is_dir():
        done = subprocess.run([ROOT / "tools/compare_pictures.py", old / "pictures", new / "pictures"], capture_output=True, text=True)
        if done.returncode:
            print(f"FAIL pictures: {done.stderr.strip()[-300:]}")
            return 1
        lines = done.stdout.splitlines()
        other = [line for line in lines if "largest 0," not in line]
        places = subprocess.run([ROOT / "tools/animation_editor/picture_places.py", old / "pictures", new / "pictures"], capture_output=True, text=True).stdout.splitlines()
        where = {line.split(":")[0]: line.split(":", 1)[1].strip() for line in places}
        print(f"{len(lines) - len(other)} of {len(lines)} pictures are identical")
        for group, wanted in (("outside of the Animation tab", False), ("of the Animation tab", True)):
            own = [line for line in other if line.startswith("animation-") == wanted]
            print(f"{len(own)} pictures {group} differ")
            for line in own:
                name = line.split(":")[0]
                still = not line.startswith(pictures.NEVER_STILL)
                print(f"  {name}: {where.get(name, line)}" + ("" if still else " (never still, see NEVER_STILL in pictures.py)"))
                bad += still and not wanted
    for path in sorted((old / "states").glob("*.json")):
        if not (new / "states" / path.name).exists():
            print(f"FAIL {path.stem}: no file on the other side")
            bad += 1
            continue
        found = regression.difference(json.loads(path.read_text()), json.loads((new / "states" / path.name).read_text()))
        print(f"{'FAIL' if found else 'PASS'} {path.stem}: {len(found)} differences")
        for line in found[:20]:
            print("  " + line[:300])
        bad += bool(found)
    if (old / "verdicts.json").exists() and (new / "verdicts.json").exists():
        a, b = (json.loads((own / "verdicts.json").read_text()) for own in (old, new))
        for key in a:
            other = sorted(set(a[key]) ^ set(b[key]))
            print(f"{'FAIL' if other else 'PASS'} {key}: {len(other)} lines differ")
            bad += bool(other)
    return 1 if bad else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--project", default="hello", help="hello or dwar")
    parser.add_argument("--host", default="hello", choices=HOSTS, help="the sample that lends its folder for the library of --project hello")
    parser.add_argument("--rows", default="all")
    parser.add_argument("--out", default="out/plan-28/run")
    parser.add_argument("--root", default=str(ROOT), help="the workspace that the editor opens")
    parser.add_argument("--editor", default=str(ROOT / "apps/game_editor/out/editor"))
    parser.add_argument("--shaders", default=str(ROOT), help="the engine whose shaders the editor takes")
    parser.add_argument("--jobs", type=int, default=AT_ONCE)
    parser.add_argument("--part", default="1/1")
    parser.add_argument("--group", default="", help="one group in this process, as --rows starts it")
    parser.add_argument("--ready", type=float, default=180.0, help="seconds until the library is there. DWAR builds its preview program first")
    parser.add_argument("--capsules", default="", help="a file with the shapes of the body, see animation_editor/shapes.py. DWAR needs one, and for the engine the studio writes it")
    parser.add_argument("--studio", default="", help="the built studio, which measures the shapes and checks the clips. Without it samples/studio/out/studio measures, and rows R6 build it anew")
    parser.add_argument("--old-skeleton", default="", help="the skeleton file of the baseline, for row C1")
    parser.add_argument("--old-capsules", default="", help="the shapes of the baseline, for row C1")
    parser.add_argument("--baseline-from", default="/Users/alex/projects/hemoglobine-wt/plan-28/out/plan-28/base")
    parser.add_argument("--start", default="80438a32", help="the revision that rows R7 compare with")
    parser.add_argument("--turn", default="/Users/alex/projects/hemoglobine-wt/plan-28/out/plan-28/turn.sh", help="the turnstile for the compiler")
    parser.add_argument("--app", default="", help="the program inside of the packed app, for row R8")
    parser.add_argument("--first-pairs", type=int, default=0, help="only so many pairs of C2")
    parser.add_argument("--without-legs", action="store_true", help="C2 without the pairs that have a thigh, a shin or a foot")
    parser.add_argument("--baseline", default="")
    parser.add_argument("--only", default="", help="for --baseline: pictures, states, verdicts")
    parser.add_argument("--scripts", default="", help="for --baseline: some of the scripts")
    parser.add_argument("--modules-root", default="", help="for --baseline: the work tree whose tools/modules.py is asked")
    parser.add_argument("--compare", nargs=2, metavar=("OLD", "NEW"))
    parser.add_argument("--list", action="store_true")
    options = parser.parse_args()
    if options.turn and not Path(options.turn).exists():
        options.turn = ""
    options.root = str(Path(options.root).resolve())
    options.out = str(Path(options.out).resolve())
    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    if options.list:
        for name in every_row():
            own = ROWS.get(name)
            print(f"{name:4} " + (f"{own['judged']}, group {own['group']}, {own['parts']} part{'s' if own['parts'] > 1 else ''}" if own else f"{'MOUSE' if name in pointer.MOUSE else 'PICTURE'} {(pointer.MOUSE | pointer.PICTURE)[name]}"))
        return 0
    if options.compare:
        return compare(options)
    if options.baseline:
        return make_baseline(options)
    rows = chosen_rows(options.rows)
    if options.part != "1/1" and not options.group:
        parser.error("--part needs --group, since each group has parts of its own. --list shows both")
    if options.group:
        results = run_group(options, [name for name in rows if name in ROWS and ROWS[name]["group"] == options.group])
        return 1 if any(own["verdict"] == "FAIL" for own in results) else 0
    Path(options.out).mkdir(parents=True, exist_ok=True)
    for name in rows:
        if name not in ROWS:
            print(f"{'MOUSE' if name in pointer.MOUSE else 'PICTURE'} {name} {(pointer.MOUSE | pointer.PICTURE)[name]}", flush=True)
    results = run_all(options, rows)
    failed = [text for text in results if text.startswith("FAIL")]
    (Path(options.out) / "report.txt").write_text("\n".join(own.strip() for own in results) + "\n")
    print(f"{sum(own.startswith('PASS') for own in results)} PASS, {len(failed)} FAIL, {sum(name not in ROWS for name in rows) + sum(own.startswith('PICTURE') for own in results)} for a person. Log: {options.out}")
    return 1 if failed else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Stopped as problem:
        sys.exit(f"animation_editor_check.py: {problem}")
