"""Bake glTF 2.0 §3.7 skins and §3.11 animations for character_mesh.Imported.

BCH1 contains a BDC2 rig, mesh data and position deltas. Keep a skin
palette separate from node order. A vertex indexes a particular inverse bind,
not a node. Several skins may share joints without sharing their bind space.
"""
import json
import math
import struct

import numpy as np

from gltf_model import stop, NUMBERS, WIDTHS


# WORK-5, TIME-5, RIG-8 and character_renderer.metal's byte indices.
FPS = 60
SLOTS = 256
# Tolerance of a baked rigid transform (RIG-4, metres at unit scale).
EPS = .0001


def check(value, message):
    if not value:
        raise ValueError(message)


def array(f, index, shape, types=(5126,), count=None):
    a = f.entry("accessors", index, "character")
    kind, n = a["componentType"], a["count"]
    check(kind in types and a["type"] == shape and n > 0 and (count is None or n == count),
          f"wrong type or length for character accessor {index}")
    width = WIDTHS[shape]
    size = width * np.dtype(NUMBERS[kind]).itemsize
    # A sparse accessor can have a much larger logical size than its buffer.
    check(n * size < 2**32, "character accessor exceeds the GLB size limit")

    def block(info, code, cols, length):
        view = f.entry("bufferViews", info["bufferView"], "character")
        buffer = f.entry("buffers", view["buffer"], "character")
        check(0 <= view.get("byteOffset", 0) <= buffer["byteLength"] - view["byteLength"],
              "character view outside buffer")
        dt = np.dtype(NUMBERS[code])
        at = info.get("byteOffset", 0)
        row = cols * dt.itemsize
        stride = view.get("byteStride", row)
        check(at >= 0 and stride >= row and at + (length-1)*stride + row <= view["byteLength"],
              "character data outside buffer view")
        return np.ndarray((length, cols), dt, f.buffer(view["buffer"]),
                          view.get("byteOffset", 0)+at, (stride, dt.itemsize))

    data = block(a, kind, width, n) if "bufferView" in a else np.zeros((n, width), NUMBERS[kind])
    if "sparse" in a:
        sparse = a["sparse"]
        ix, length = sparse["indices"], sparse["count"]
        check(0 < length <= n and ix["componentType"] in (5121, 5123, 5125), "invalid sparse accessor")
        rows = block(ix, ix["componentType"], 1, length)[:, 0]
        check(rows[-1] < n and (rows[1:] > rows[:-1]).all(), "invalid sparse indices")
        data = data.copy()
        data[rows] = block(sparse["values"], kind, width, length)
    if a.get("normalized"):
        check(kind in (5120, 5121, 5122, 5123), "invalid normalized character data")
        data = np.maximum(data / np.iinfo(data.dtype).max, -1)
    check(np.isfinite(data).all(), "non-finite character data")
    return data


def unit(x):
    norm = np.linalg.norm(x, axis=-1, keepdims=True)
    check(np.all(norm >= 1e-9), "zero rotation")  # TIME-1
    return x / norm


def quat(m):
    # Largest component from the rotation matrix, then the other three.
    x, y, z = np.diag(m)
    a, b, c = m[2, 1]-m[1, 2], m[0, 2]-m[2, 0], m[1, 0]-m[0, 1]
    d, e, g = m[0, 1]+m[1, 0], m[0, 2]+m[2, 0], m[1, 2]+m[2, 1]
    q = np.array([[1+x-y-z, d, e, a], [d, 1-x+y-z, g, b],
                  [e, g, 1-x-y+z, c], [a, b, c, 1+x+y+z]])
    return unit(q[np.argmax(q.diagonal())])


def rest(node):
    if "matrix" in node:
        m = np.asarray(node["matrix"], float).reshape(4, 4).T
        r = m[:3, :3]
        s = np.linalg.norm(r, axis=0)
        check(np.all(s > 0) and np.allclose(r.T @ r, np.diag(s*s), atol=EPS)
              and np.linalg.det(r) > 0, "apply shear and reflection to the rig before export")
        return m[:3, 3], quat(r / s), s
    return (np.asarray(node.get("translation", [0]*3), float),
            unit(np.asarray(node.get("rotation", [0, 0, 0, 1]), float)),
            np.asarray(node.get("scale", [1]*3), float))


def sample(f, sampler, path, times, ticks):
    # glTF Appendix C. Clamp outside this channel, even when another is longer.
    mode = sampler.get("interpolation", "LINEAR")
    width = "VEC4" if path == "rotation" else "VEC3"
    cubic = mode == "CUBICSPLINE"
    types = (5120, 5121, 5122, 5123, 5126) if path == "rotation" else (5126,)
    values = array(f, sampler["output"], width, types, len(times)*(3 if cubic else 1))
    check(values.dtype.kind == "f", "integer rotations must be normalized")
    values = values.astype(float)
    t = ticks.clip(times[0], times[-1])
    left = np.searchsorted(times, t, side="right")-1
    if mode == "STEP" or len(times) == 1:
        result = values[left*3+1 if cubic else left]
    else:
        left = np.minimum(left, len(times)-2)
        dt = (times[left+1]-times[left])[:, None]
        u = (t-times[left])[:, None]/dt
        if cubic:
            i = left*3+1
            result = ((1+2*u)*(1-u)**2*values[i] + u*(1-u)**2*dt*values[i+1]
                      + (3-2*u)*u*u*values[i+3] + (u-1)*u*u*dt*values[i+2])
        elif mode == "LINEAR":
            a, b = values[left], values[left+1]
            if path == "rotation":
                a, b = unit(a), unit(b)
                dot = np.sum(a*b, axis=1, keepdims=True)
                b = np.where(dot < 0, -b, b)
                angle = np.arccos(np.abs(dot).clip(0, 1))
                # sinc avoids division by zero as the angle tends to zero.
                def weight(x):
                    return x*np.sinc(x*angle/np.pi)/np.sinc(angle/np.pi)
                result = weight(1-u)*a + weight(u)*b
            else:
                result = (1-u)*a + u*b
        else:
            raise ValueError(f"unknown interpolation {mode}")
    return unit(result) if path == "rotation" else result


def bake(f, order, parents, scale, root):
    nodes = f.j["nodes"]
    slots = {k: i for i, k in enumerate(order)}
    bones, clips, tracks, scales = [], [], [], {}
    for k in order:
        p, q, s = rest(nodes[k])
        check(s.shape == (3,) and min(s) > 0 and np.allclose(s/s[0], 1, atol=EPS),
              f"apply nonuniform joint scale before export ({nodes[k].get('name', k)})")
        parent = parents[k]
        scales[k] = scales.get(parent, scale) * np.mean(s)
        bones.append(dict(parent=slots.get(parent, -1), name=nodes[k].get("name") or f"Node {k}",
                          rest_pos=(p*scales.get(parent, scale)).tolist(), rest_rot=q.tolist()))
    # A synthetic parent performs the glTF -> engine change of basis exactly once.
    bones.insert(0, dict(parent=-1, name="<scene>", rest_pos=[0]*3, rest_rot=quat(root).tolist()))
    for bone in bones[1:]:
        bone["parent"] += 1
    for number, action in enumerate(f.j.get("animations", [])):
        channels = {}
        for channel in action["channels"]:
            target = channel["target"]
            k, path = target.get("node"), target["path"]
            if k not in slots or path == "weights":
                continue
            check(path in ("translation", "rotation", "scale") and (k, path) not in channels,
                  "invalid or duplicate bone channel")
            index = channel["sampler"]
            check(0 <= index < len(action["samplers"]), "invalid animation sampler")
            sampler = action["samplers"][index]
            times = array(f, sampler["input"], "SCALAR")[:, 0].astype(float)
            check(times[0] >= 0 and np.all(np.diff(times) > 0), "invalid animation times")
            channels[k, path] = sampler, times
        if not channels:
            continue
        duration = max(t[-1] for _, t in channels.values())
        frames = math.ceil(duration*FPS)+1
        # BDC2 key offsets are u32. Bound expanded input before allocating it.
        check(frames * len(bones) * 7 < 2**32, "animation too long for BDC2")
        ticks = np.linspace(0, duration, frames)
        moving = []
        tracks.append(bones[0]["rest_pos"] + bones[0]["rest_rot"])
        for i, k in enumerate(order, 1):
            base = np.array(bones[i]["rest_pos"] + bones[i]["rest_rot"])
            keys = np.tile(base, (frames, 1))
            for path in ("translation", "rotation", "scale"):
                if (k, path) not in channels:
                    continue
                result = sample(f, channels[k, path][0], path, channels[k, path][1], ticks)
                if path == "translation":
                    keys[:, :3] = result * scales.get(parents[k], scale)
                elif path == "rotation":
                    keys[:, 3:] = result
                else:
                    check(np.allclose(result, rest(nodes[k])[2], atol=EPS), "animated bone scale is unsupported")
            # TIME-5, keep signs continuous across sampled keys.
            q = keys[:, 3:]
            q[1:] *= np.cumprod(np.where(np.sum(q[1:]*q[:-1], axis=1) < 0, -1, 1))[:, None]
            if np.array_equal(keys, np.broadcast_to(keys[0], keys.shape)):
                tracks.append(keys[0].copy())
            else:
                tracks.append(keys.ravel())
                moving.append(i)
        name = action.get("name") or f"Clip {number+1}"
        while any(c["name"] == name for c in clips):
            name += f" {number+1}"
        clips.append(dict(name=name, duration=duration, loop=False, frames=frames, moving=moving))
    header = json.dumps(dict(version=2, bones=bones, clips=clips), allow_nan=False).encode()
    keys = np.concatenate(tracks).astype("<f4") if tracks else np.empty(0)
    check(np.isfinite(keys).all(), "non-finite animation")
    rig = struct.pack("<4sI", b"BDC2", len(header)) + header + bytes(-len(header) % 4) + keys.tobytes()
    return rig, scales, slots


def weights(f, attr, count, joints):
    indices, shares = [], []
    for n in range(len(attr)):
        if f"JOINTS_{n}" not in attr and f"WEIGHTS_{n}" not in attr:
            break
        js, ws = attr[f"JOINTS_{n}"], attr[f"WEIGHTS_{n}"]
        bones = array(f, js, "VEC4", (5121, 5123), count)
        w = array(f, ws, "VEC4", (5121, 5123, 5126), count)
        check(bones.dtype.kind == "u" and bones.max() < len(joints) and w.dtype.kind == "f"
              and w.min() >= 0 and w.max() <= 1, "invalid joint or weight")
        indices.append(joints[bones])
        shares.append(w)
    check(len(indices), "skin needs JOINTS_0 and WEIGHTS_0")
    all_weights = np.column_stack(shares)
    strongest = np.argsort(-all_weights, kind="stable")[:, :4]
    w = np.take_along_axis(all_weights, strongest, axis=1)
    check(np.all(w.sum(axis=1) > 0), "vertex has no skin influence")
    return np.take_along_axis(np.column_stack(indices), strongest, axis=1), w/w.sum(axis=1, keepdims=True)


def material_values(m):
    """glTF 2.0, 3.9: the name and the four values that an override by name can set. The colours are linear, and the glow holds its strength."""
    pbr = m.get("pbrMetallicRoughness", {})
    strength = m.get("extensions", {}).get("KHR_materials_emissive_strength", {}).get("emissiveStrength", 1)
    made = dict(name=m.get("name", ""), parts=0, base_color=list(pbr.get("baseColorFactor", [1]*4)[:3]),
                emission=[x*strength for x in m.get("emissiveFactor", [0]*3)],
                metallic=pbr.get("metallicFactor", 1), roughness=pbr.get("roughnessFactor", 1))
    check(len(made["base_color"]) == 3 and len(made["emission"]) == 3 and all(math.isfinite(x) and x >= 0 for x in made["emission"])
          and all(0 <= x <= 1 for x in (*made["base_color"], made["metallic"], made["roughness"])), f"invalid values of material {made['name']}")
    return made


def build(f, settings):
    j = f.j
    parents, meshes = {}, []
    def visit(k, parent):
        node = f.entry("nodes", k, "scene")
        check(k not in parents, "cycle or repeated node")
        parents[k] = parent
        if "skin" in node and "mesh" in node:
            meshes.append(node)
        for child in node.get("children", []):
            visit(child, k)
    for top in f.entry("scenes", j.get("scene", 0), "character")["nodes"]:
        visit(top, None)
    check(meshes, "no skinned meshes in the selected scene")
    required = set()
    for node in meshes:
        for k in f.entry("skins", node["skin"], "mesh")["joints"]:
            while k is not None and k not in required:
                check(k in parents, "skin joint outside selected scene")
                required.add(k)
                k = parents[k]
    # glTF +X left/+Z front to engine -X left/-Z front (AXES-1..5).
    root = np.diag([-1, 1, -1])
    if settings["up_axis"] == "Z":
        root = root @ np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]])
    order = [k for k in parents if k in required]
    rig, scales, slots = bake(f, order, parents, settings["scale"], root)
    bindings, palettes, materials, places, shapes, vertices, triangles = [], {}, [], {}, [], [], []
    start = 0
    for node in meshes:
        skin_id = node["skin"]
        if skin_id not in palettes:
            skin = j["skins"][skin_id]
            joints = skin["joints"]
            check(joints and len(set(joints)) == len(joints) and len(bindings)+len(joints) <= SLOTS,
                  "skin requires unique joints and at most 256 palette entries")
            palettes[skin_id] = np.arange(len(bindings), len(bindings)+len(joints))
            inverse = (array(f, skin["inverseBindMatrices"], "MAT4").reshape(-1, 4, 4).transpose(0, 2, 1)
                       if "inverseBindMatrices" in skin else np.tile(np.eye(4), (len(joints), 1, 1)))
            check(len(inverse) >= len(joints) and np.allclose(inverse[:, 3], [0, 0, 0, 1]), "invalid inverse binds")
            for k, matrix in zip(joints, inverse):
                bindings.append(dict(joint=slots[k]+1, matrix=(matrix[:3].astype(float)*scales[k]).T.ravel().tolist()))
        mesh = f.entry("meshes", node["mesh"], "skin")
        names = mesh.get("extras", {}).get("targetNames", [])
        for prim in mesh["primitives"]:
            attr = prim["attributes"]
            pos = array(f, attr["POSITION"], "VEC3")
            n = len(pos)
            ix = (array(f, prim["indices"], "SCALAR", (5121, 5123, 5125)).ravel()
                  if "indices" in prim else np.arange(n))
            check(ix.dtype.kind in "iu" and len(ix)%3 == 0 and ix.max() < n and prim.get("mode", 4) == 4,
                  "skin needs triangle indices")
            if "NORMAL" in attr:
                normals = array(f, attr["NORMAL"], "VEC3", count=n)
            else:
                a, b, c = pos[ix].reshape(-1, 3, 3).transpose(1, 0, 2)
                normals = np.zeros_like(pos)
                np.add.at(normals, ix, np.repeat(np.cross(b-a, c-a), 3, axis=0))
                normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-9)
            bones, w = weights(f, attr, n, palettes[skin_id])
            k = prim.get("material")
            if k not in places:
                places[k] = len(materials)
                materials.append(material_values(f.entry("materials", k, "skin") if k is not None else {}))
                check(len(materials) <= SLOTS, "skin has more than 256 materials")
            materials[places[k]]["parts"] += 1
            vertices.append(np.column_stack((pos, normals, bones, w, np.full(n, places[k]))))
            triangles.append(ix.astype("<u4")+start)
            for i, target in enumerate(prim.get("targets", [])):
                if "POSITION" in target:
                    delta = array(f, target["POSITION"], "VEC3", count=n)
                    label = names[i] if i < len(names) else f"Shape {i+1}"
                    shapes.append(dict(name=label, first=start, count=n, delta=delta.astype("<f4").tobytes()))
            start += n
    # Rebase to the shader's four-metre cube. Fold the inverse into every
    # inverse bind, so even a centimetre-authored rig uses all position bits.
    data = np.vstack(vertices)
    p = data[:, :3]
    center = (p.max(axis=0)+p.min(axis=0))/2
    step = np.ptp(p, axis=0).max()/4
    check(step > 0, "empty character bounds")
    p[:] = (p-center)/step + [0, 1, 0]
    for bind in bindings:
        m = np.array(bind["matrix"]).reshape(4, 3)
        m[3] += (center-[0, step, 0]) @ m[:3]
        m[:3] *= step
        bind["matrix"] = m.ravel().tolist()
    indices = np.concatenate(triangles)
    deltas = b"".join(entry.pop("delta") for entry in shapes)
    # An engine from before the names of materials reads `colors`, one for each material.
    header = json.dumps(dict(rig_bytes=len(rig), bindings=bindings, colors=[m["base_color"] for m in materials], shapes=shapes,
                             vertices=start, indices=len(indices), unit=step, materials=materials), allow_nan=False).encode()
    # Use body_measure's existing SkinnedBody layout. Round the smaller
    # influences first, assigning the remaining bytes to the largest.
    weights8 = np.rint(data[:, 10:14]*255).astype("u1")
    weights8[:, 0] = 255-weights8[:, 1:].sum(axis=1)
    tint = np.zeros((start, 4), "u1")
    tint[:, 0] = data[:, 14]
    blocks = (p.astype("<f4"), data[:, 3:6].astype("<f4"), data[:, 6:10].astype("u1"),
              weights8, tint, indices)
    return struct.pack("<4sI", b"BCH1", len(header)) + header + rig + b"".join(b.tobytes() for b in blocks) + deltas


def convert(f, settings):
    if f.j.get("skins"):
        try:
            return build(f, settings)
        except (ValueError, TypeError, KeyError, IndexError, OverflowError, RecursionError) as error:
            stop(f.model, f"invalid character: {error}")
