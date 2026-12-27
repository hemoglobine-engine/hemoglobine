"""Report installed production clips against recorded offline playback evidence (WORK-9)."""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
import math
from pathlib import Path
import re
import sys
import tempfile

import built_clips as clips
from compendium import BODY, DENSE_STEPS, chord_report, clip_info, coverage, skin_report
from compendium_rebuild import source_digest
from compendium_inventory import EXAMPLES, TRANSFERS, check_game, sources


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def table(path, fields):
    with path.open(newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file, delimiter="\t")
        header = reader.fieldnames or []
        require(len(set(header)) == len(header) and set(fields.split()) <= set(header),
                f"{path} needs unique columns including {fields}")
        for row in reader:
            require(None not in row and None not in row.values(), f"{path} malformed row {reader.line_num}")
            yield row


def index(rows, key="motion"):
    result = {}
    for row in rows:
        name = row[key]
        require(name and name not in result, f"Missing or duplicate {key} {name!r}")
        result[name] = row
    return result


def exact(label, rows, expected):
    missing, extra = expected - rows.keys(), rows.keys() - expected
    require(not missing and not extra, f"{label} missing {sorted(missing)}, unexpected {sorted(extra)}")


def production():
    outputs = {}
    for rig in clips.creatures():
        entries = {}
        for source, names in sources(rig).items():
            for name in names:
                require(name not in entries, f"Duplicate output {rig}/{name}")
                entries[name] = source
        extra = clips.compendium_names(rig) - entries.keys()
        if rig == clips.HUMAN:
            require(not TRANSFERS.intersection(entries), "Original and Dwar outputs overlap")
            for name in (extra - EXAMPLES) | TRANSFERS:
                entries[name] = name
        exact(f"{rig} recipes", entries, clips.compendium_names(rig) - EXAMPLES)
        built = clips.folder_of(rig) / "built"
        for suffix in (".clip", ".sources"):
            exact(f"{rig} {suffix}", entries, {p.stem for p in built.glob("*" + suffix)})
        outputs.update({(rig, name): source for name, source in entries.items()})
    return outputs


def rebuilds(directory, legacy):
    # The comparison table can be complete even if the build process failed.
    # Only successfully finished rebuilds write provenance.json.
    stamp = directory / "provenance.json"
    if not legacy or stamp.exists():
        compiler = json.loads(stamp.read_bytes())
        require(isinstance(compiler, dict) and compiler.get("source_sha256") == source_digest()
                and re.fullmatch("[a-f0-9]{64}", compiler.get("studio_sha256", "")),
                "Missing or stale compiler provenance")
    else:
        print("Archived comparison. Compiler provenance was not recorded.")
    pairs = {}
    for row in table(directory / "comparison.tsv", "rig clip result"):
        key = (row["rig"], row["clip"])
        require(key not in pairs and row["result"] == "identical", f"Invalid comparison for {key}")
        pairs[key] = directory / key[0]
    return pairs


def installation(root):
    pin = (root / "tools/engine.version").read_text().strip()
    installed = root / "out/engine"
    require(re.fullmatch("[a-f0-9]{40}", pin) and (installed / ".commit").read_text().strip() == pin,
            "Dwar's installed engine does not match tools/engine.version")
    requests = defaultdict(list)
    with tempfile.TemporaryDirectory() as work:
        mapping = Path(work) / "requests.tsv"
        require(check_game(root, mapping), "Invalid Dwar motion table or stand-ins")
        for row in table(mapping, "request clip"):
            requests[row["clip"]].append(row["request"])
    return installed, pin, requests


def artifacts(rig, name, rebuilt, installed):
    folder = clips.folder_of(rig)
    recipe = folder / "compendium" / (name + ".json")
    clip = folder / "built" / (name + ".clip")
    source = clip.with_suffix(".sources")
    info = clip_info(clip)
    require((info["skeleton"], info["name"]) == (rig, name), f"Wrong clip header in {clip}")
    require(recipe.is_file(), f"Missing recipe {recipe}")
    record = clips.record(rig, name, clip.read_bytes(), "solved")
    require(source.read_bytes() == record.encode(), f"Open or stale source record {source}")
    for path in (clip, source):
        data = path.read_bytes()
        require((rebuilt / path.name).read_bytes() == data, f"Rebuild differs for {path}")
        require((installed / path.relative_to(clips.ROOT)).read_bytes() == data, f"Dwar differs for {path}")
    inputs, sha, _ = record.split()
    return recipe.relative_to(clips.ROOT).as_posix(), inputs, sha, info


def samples(data, info, label):
    # Studio repeats each loop three times and subdivides whole key intervals.
    count, fps = len(data["frames"]), data["fps"]
    intervals = info["count"] - 1
    spans = count // 3 if info["loops"] else count - 1
    require(math.isfinite(fps) and fps >= 60 and intervals > 0 and spans > 0 and spans % intervals == 0
            and (not info["loops"] or count == 3 * spans)
            and math.isclose(spans / fps, intervals * info["step"], rel_tol=1e-6),
            f"Incorrect recording duration, subdivision or frame rate for {label}")
    return count


def animal(row, info, sha):
    name = row["motion"]
    require(sha == row["clip_sha256"] == digest((clips.ROOT / row["archive_clip"]).read_bytes()),
            f"Stale animal clip for {name}")
    raw = (clips.ROOT / row["archive"]).read_bytes()
    require(digest(raw) == row["trace_sha256"], f"Changed animal trace for {name}")
    data = json.loads(raw)
    count = samples(data, info, name)
    require(f"{data['creature']}/{data['clip']}" == name and data["loop"] == info["loops"]
            and data["limits"] is True and row["limits"] == "True"
            and info["count"] == int(row["stored_keys"]) and count == int(row["frames"])
            and data["fps"] == float(row["fps"])
            and data["spans"] == (count // 3 if info["loops"] else count - 1)
            and all(frame["joints"] for frame in data["frames"]), f"Inconsistent animal trace for {name}")
    return count


def gates(path):
    result = defaultdict(list)
    for row in table(path, "motion result gate measurement"):
        result[row["motion"]].append((row["result"], row["gate"], row["measurement"]))
    return result


def human_inputs(args, names):
    if args.rates:
        folder = args.rates.parent
        if args.pass_name != "native":
            require(re.fullmatch(r"[a-zA-Z0-9_-]+", args.pass_name), "Invalid pass name")
            folder /= args.pass_name
        fields = "motion pass actual_fps body_samples hands_samples clip_sha256 body_sha256 hands_sha256 gates_sha256"
        rates = list(table(args.rates, fields))
        rows = index(row for row in rates if row["pass"] == args.pass_name)
        if args.pass_name == "dense":
            native = index(row for row in rates if row["pass"] == "native")
            exact("native playback", native, names)
            for name, row in rows.items():
                base = native[name]
                info = clip_info(clips.folder_of(clips.HUMAN) / "built" / (name + ".clip"))
                endpoint = 0 if info["loops"] else 1
                spans = int(base["body_samples"]) - endpoint
                require(base["clip_sha256"] == row["clip_sha256"]
                        and base["hands_samples"] == base["body_samples"]
                        and int(row["body_samples"]) - endpoint == DENSE_STEPS * spans
                        and math.isclose(float(row["actual_fps"]), DENSE_STEPS * float(base["actual_fps"]),
                                         rel_tol=1e-6), f"Incorrect dense subdivision for {name}")
        print(f"Human playback and gate flags cover the {args.pass_name} pass only.")
        reports = gates(folder / "gates.tsv")
        sha = digest((folder / "gates.tsv").read_bytes())
        require(all(r["gates_sha256"] == sha for r in rows.values()), "Stale batch gate report")
        folders = dict.fromkeys(names, folder)
    else:
        rows = index(table(args.motions, "motion clip_sha256 body_samples hands_samples raw_failures advisories source"))
        reports = gates(args.gates)
        batches = {p.name: p for p in args.batch}
        require(len(batches) == len(args.batch), "Ambiguous batch directory names")
        exact("batch directories", batches, {r["source"] for r in rows.values()})
        originals = {name: gates(path / "gates.tsv") for name, path in batches.items()}
        for name, row in rows.items():
            require(originals[row["source"]].get(name) == reports.get(name), f"{name} differs from batch gates")
        folders = {name: batches[row["source"]] for name, row in rows.items()}
    exact("human playback", rows, names)
    exact("human gates", reports, names)
    return rows, reports, folders


def playback(name, folder, row, info, sha):
    require(sha == row["clip_sha256"], f"Stale human clip for {name}")
    for kind in ("body", "hands"):
        raw = (folder / f"{name}.{kind}.json").read_bytes()
        if kind + "_sha256" in row:
            require(digest(raw) == row[kind + "_sha256"], f"Changed {kind} trace for {name}")
        data = json.loads(raw)
        count = samples(data, info, name)
        require(count == int(row[kind + "_samples"]), f"Incorrect {kind} count for {name}")
        if kind == "body":
            require(data["loop"] == info["loops"] and all(BODY <= f.keys() for f in data["frames"]),
                    f"Incomplete body trace for {name}")
            body = count, data["fps"]
        else:
            require(body == (count, data["fps"]), f"Mismatched body and hands for {name}")
            if "actual_fps" in row:
                require(data["fps"] == float(row["actual_fps"]), f"Stale rate for {name}")
            coverage(data, True)
            return count, data


def validate_gates(name, report, row, holds):
    required = Counter("GATE-01 GATE-02 GATE-03 GATE-04 GATE-05 GATE-05 GATE-07 GATE-08 GATE-09 "
                       "GATE-10 GATE-11 GATE-14 GATE-31 GATE-32 GATE-33 GATE-33 GATE-34 GATE-35 "
                       "GATE-38 GATE-38 GATE-41 HAND-5 HAND-5".split())
    required["GATE-36"] = required["GATE-37"] = holds
    for result, gate, measurement in report:
        require(result in {"PASS", "FAIL", "WARN", "MEASURE"} and gate and measurement,
                f"Incomplete gate record for {name} {gate}")
        if result != "MEASURE":
            required[gate] -= 1
    require(not +required, f"Missing gates for {name} {+required}")
    flags = []
    for result, field in (("FAIL", "raw_failures"), ("WARN", "advisories")):
        values = ",".join(gate for status, gate, _ in report if status == result)
        require(field not in row or row[field] == values, f"Stale {field} for {name}")
        flags.append(values)
    return flags


def surface(name, row, archived, info, sha, hands):
    data = hands
    if row is not None:
        path = clips.ROOT / row["path"]
        require(row["sha256"] == sha, f"Stale skin clip for {name}")
        raw = path.read_bytes()
        trace = row.get("trace_sha256")
        if archived and archived["clip_sha256"] == sha:
            require(archived["trace_sha256"] == digest(raw), f"Changed archived mesh evidence for {name}")
        if trace is not None:
            require(trace == digest(raw), f"Changed skin trace for {name}")
        elif not archived or archived["clip_sha256"] != sha:
            require(digest((path.parent / (name + ".clip")).read_bytes()) == sha,
                    f"No matching clip or trace digest for {name}")
        data = json.loads(raw)
        coverage(data, True)
    count = samples(data, info, name)
    require("skin_crossings" in data and "skin_chords" in data, f"{name} needs --skin evidence")
    # These helpers check every frame, including the worst capsule measurement.
    list(skin_report(data))
    list(chord_report(data))
    mesh = data["skin_crossings"]
    stats = dict(samples=count, holds=len(data["holds"]), distinct_frames=mesh["distinct_frames"],
                 disjoint_peak=max(f["disjoint_digit_weights"] for f in mesh["frames"]),
                 continuous_web=0, separated=0, unresolved=0)
    bracketed = 0
    for group in data["skin_chords"]:
        for ray in group:
            if ray["continuous_web"]:
                stats["continuous_web"] += 1
            elif ray["separated"]:
                stats["separated"] += 1
            else:
                stats["unresolved"] += 1
                if all(ray[k].get("bracketed") is True and ray[k]["inside"] == 0 for k in ("rest", "posed")):
                    bracketed += 1
    if row is not None:
        require(all(int(row[k]) == value for k, value in stats.items()), f"Inconsistent skin counts for {name}")
    require(stats["holds"] == len(hands["holds"]), f"Hold counts differ for {name}")
    require(not stats["distinct_frames"] and not stats["disjoint_peak"] and not stats["separated"]
            and data["mesh_overlaps"]["prop"]["failed"] is False, f"Surface check failed for {name}")
    return stats, bracketed


def report(args):
    expected = production()
    comparison = rebuilds(args.rebuild, legacy=bool(args.motions))
    exact("rebuilt pairs", comparison, set(expected))
    installed, pin, requests = installation(args.dwar)
    names = {name for rig, name in expected if rig == clips.HUMAN}
    require(requests.keys() <= names, "Dwar maps to an unverified clip")
    rows, reports, folders = human_inputs(args, names)
    surfaces, hashes = {}, {}
    if args.surfaces:
        fields = "motion sha256 samples holds distinct_frames disjoint_peak continuous_web separated unresolved path"
        surfaces = index(table(args.surfaces, fields))
        exact("skin", surfaces, names)
    if args.surface_hashes:
        hashes = index(table(args.surface_hashes, "motion clip_sha256 trace_sha256"))
    animals = index(table(args.animals, "motion clip_sha256 archive_clip archive frames fps stored_keys limits trace_sha256"))
    exact("animal", animals, {f"{r}/{n}" for r, n in expected if r != clips.HUMAN})
    totals, failures, warnings = Counter(), Counter(), Counter()
    results = []
    for (rig, name), source in expected.items():
        recipe, inputs, sha, info = artifacts(rig, name, comparison[rig, name], installed)
        scope = "Original"
        requested = ""
        if rig == clips.HUMAN:
            if name in TRANSFERS:
                scope = "Dwar"
            requested = ",".join(requests.get(name, []))
            count, hands = playback(name, folders[name], rows[name], info, sha)
            stats, bracketed = surface(name, surfaces.get(name), hashes.get(name), info, sha, hands)
            del hands
            flags = validate_gates(name, reports[name], rows[name], stats["holds"])
            failures.update(flags[0].split(",") if flags[0] else [])
            warnings.update(flags[1].split(",") if flags[1] else [])
            totals.update(stats)
            totals["bracketed_unresolved"] += bracketed
            details = [stats["samples"], stats["holds"], stats["distinct_frames"], stats["unresolved"], *flags]
        else:
            count = animal(animals[f"{rig}/{name}"], info, sha)
            details = [""] * 6
        results.append([rig, source, name, scope, requested, "solved", "identical", count,
                        *details, recipe, sha, inputs, pin,
                        (args.pass_name if args.rates else "archived") if rig == clips.HUMAN else ""])
    require(results, "No production clips")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("x", newline="", encoding="utf-8") as file:
        writer = csv.writer(file, delimiter="\t", lineterminator="\n")
        writer.writerow("rig source clip scope human_requests build rebuilt_and_installed played_samples "
                        "hand_mesh_samples hold_intervals distinct_finger_crossings unresolved_web_lines "
                        "raw_flags warnings recipe clip_sha256 inputs_sha256 engine human_pass".split())
        writer.writerows(sorted(results, key=lambda r: (r[0] != clips.HUMAN, r[0], r[2])))
    print(f"Installed {pin} matches {len(results)} rebuilt clip and source pairs")
    for rig in clips.creatures():
        group = [r for r in results if r[0] == rig]
        print(rig, len(group), "clips,", sum(r[7] for r in group), "played samples")
    print("Hand mesh", dict(totals))
    print("Human failures", dict(sorted(failures.items())), "warnings", dict(sorted(warnings.items())))
    print("Animal evidence covers playback, sampling and reported limits only.")
    print("This report audits recorded checks. It does not rerun the book or establish visual acceptance.")
    print(args.out)
    return int(bool(failures))


def main():
    parser = argparse.ArgumentParser(description=__doc__, epilog=(
        "Use --rates with a production batch, or --motions, --gates and one --batch per archived source. "
        "An external --surfaces TSV needs trace_sha256, a matching --surface-hashes entry or a sibling "
        "clip by the same name. Relative trace paths in TSVs resolve from the engine root. Legacy TSVs "
        "bind traces by clip hashes, batch names, gate rows and sample counts. Where trace hashes were "
        "not recorded the original exporter identity cannot be independently proved. "
        "Exit 0 for complete evidence without raw failures, 1 for a report retaining failures, "
        "2 for invalid or missing evidence."))
    human = parser.add_mutually_exclusive_group(required=True)
    human.add_argument("--motions", type=Path, help="Legacy per-clip human motions.tsv")
    human.add_argument("--rates", type=Path, help="Production rates.tsv with clip, body, hands and gate hashes")
    parser.add_argument("--pass", dest="pass_name", default="dense", help="Selected rates.tsv pass (default dense)")
    parser.add_argument("--batch", type=Path, action="append", default=[], help="Legacy batch directory, repeat for each source")
    parser.add_argument("--gates", type=Path, help="Combined legacy gates.tsv")
    parser.add_argument("--surfaces", type=Path, help="Mesh surfaces.tsv. Omit for a batch recorded with --skin")
    parser.add_argument("--surface-hashes", type=Path, help="Additional motion, clip_sha256 and trace_sha256 TSV")
    parser.add_argument("--animals", type=Path, required=True, help="Animal archive TSV with clip and trace hashes")
    parser.add_argument("--rebuild", type=Path, required=True, help="Complete compendium_rebuild.py output directory")
    parser.add_argument("--dwar", type=Path, required=True, help="Dwar checkout with out/engine unpacked")
    parser.add_argument("--out", type=Path, required=True, help="New coverage TSV path, never overwritten")
    args = parser.parse_args()
    if args.motions and not (args.gates and args.batch):
        parser.error("--motions requires --gates and --batch")
    if args.rates and (args.gates or args.batch):
        parser.error("--rates uses gate and trace files from its own batch")
    if args.surface_hashes and not args.surfaces:
        parser.error("--surface-hashes requires --surfaces")
    if args.out.exists():
        parser.error("Choose a new --out path")
    try:
        return report(args)
    except (OSError, ValueError, KeyError, IndexError, TypeError, ArithmeticError, csv.Error) as exc:
        print(f"Incomplete coverage evidence: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
