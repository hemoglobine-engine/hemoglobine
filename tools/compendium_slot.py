"""WORK-5. Check masked Playback against the two independently sampled sources."""
from argparse import ArgumentParser
import json
import math
from pathlib import Path
import struct

from compendium import clip_info, ANIMATION


def compare(base_path, extra_path):
    original, combined = [json.loads(p.read_bytes()) for p in (base_path, extra_path)]
    clean, test = [json.loads(Path(str(p)+".geometry").read_bytes()) for p in (base_path, extra_path)]
    slot = combined["slot"]
    source = Path(combined["secondary"])
    info = clip_info(source)
    raw = source.read_bytes()
    width, count = info["width"], info["count"]
    start = (int.from_bytes(raw[4:8], "little")+11)//4*4
    angles = struct.unpack_from(f"<{count*width}f", raw, start)
    if (not slot or not info["loops"] or info["skeleton"] != original["creature"]
            or not combined["limits"] or width != len(test["names"])
            or any(original[key] != combined[key] for key in
                   ("creature", "clip", "travel", "fps", "active", "contacts", "spans", "bones", "sites"))
            or clean["names"] != test["names"]):
        raise ValueError("Mask, rig, limits, contact or travel mismatch")
    folder = ANIMATION / info["skeleton"]
    masks = json.loads((folder/"masks.json").read_bytes())["masks"]
    roots = next(m["bones"] for m in masks if m["name"] == slot)
    if any(set(r) != {"bone"} for r in roots):
        raise ValueError("Expected whole subtrees")
    chosen = {b["bone"] for b in roots}
    # As in armature, expand the mirrored bones before walking subtrees.
    bones = json.loads((ANIMATION.parent/"skeletons"/(info["skeleton"]+".json")).read_bytes())["bones"]
    def mirror(name):
        return name[:-2]+"_r" if name and name.endswith("_l") else name
    defined = {b["name"] for b in bones}
    bones += [{"name":mirror(b["name"]), "parent":mirror(b.get("parent"))} for b in bones
              if mirror(b["name"]) not in defined and mirror(b["name"]) in original["bones"]]
    while True:
        more = {b["name"] for b in bones if b.get("parent") in chosen}-chosen
        if not more:
            break
        chosen.update(more)
    if not chosen.issubset(set(original["bones"])):
        raise ValueError("Missing masked bones")
    length = 3*combined["spans"]
    if not all(len(t["rest_and_samples"]) == length+1 for t in [clean, test]):
        raise ValueError("Missing poses")
    # The engine rounds absolute time once to float before taking
    # the remainder. Reproduce that clock for long rolls of a fast beat.
    def f32(x):
        return struct.unpack("<f",struct.pack("<f",x))[0]
    step = f32(info["step"])
    duration = f32((count-1)*step)
    worst = [0., 0.]
    for i, (f, g) in enumerate(zip(clean["rest_and_samples"][1:], test["rest_and_samples"][1:])):
        clock = f32(combined["start"] + i/combined["fps"])
        phase = f32(f32(clock%duration)/step)
        a = min(count-2,int(phase))
        w = phase-a
        for j, name in enumerate(test["names"]):
            masked = name.split(".")[0] in chosen
            goal = f["turns"][j]
            if masked:
                k = a*width+j
                goal = angles[k]*(1-w)+angles[k+width]*w
            err = abs(goal-g["turns"][j])
            if not math.isfinite(err):
                raise ValueError("Non-finite joint")
            worst[masked] = max(worst[masked], err)
    near = combined["proximity"]
    gap = min(p["gap"] for p in near)
    valid = len(near) == length and gap >= 0 and max(worst) <= 1.e-4
    if slot == "wings" and combined["clip"] == "bathe":
        floor = min((min(c[1]-c[3],c[5]-c[7]),i,b) for i,r in enumerate(test["rest_and_samples"][1:])
                    for b,c in zip(test["attached"],r["capsules"]) if b in chosen)
        tips = [combined["sites"].index("wing_tip_"+side) for side in "lr"]
        low = min(f["sites"][j][1] for f in combined["frames"] for j in tips)
        print("FEET-4 wing floor",floor,"tip",low)
        valid &= min(floor[0],low)>=0
    print("PASS" if valid else "FAIL", extra_path.name, length, "poses, maximum difference",
          *["%.8f" % v for v in worst], "gap %.5f mm" % (1000*gap))
    return valid


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("overlay", type=Path, nargs="+")
    args = parser.parse_args()
    raise SystemExit(not all([compare(args.base, extra) for extra in args.overlay]))
