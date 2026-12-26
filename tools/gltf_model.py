"""Reads a glTF 2.0 file for levels.py: the corners of its triangles, its materials and its pictures. docs/guide/picture.md says what it takes over.

https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html and the README of each extension say what the parts of the file mean.
A .gltf names its other files. Only files in its own folder count, because a model can come from anywhere.
"""
import base64
import hashlib
import json
import re
import struct
import sys
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import unquote

import numpy as np

import tangents

NUMBERS = {5120: "i1", 5121: "u1", 5122: "<i2", 5123: "<u2", 5125: "<u4", 5126: "<f4"}
WIDTHS = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
GLOW, GLASS, REFRACTION, GLOSS, MOVED = "KHR_materials_emissive_strength", "KHR_materials_transmission", "KHR_materials_ior", "KHR_materials_specular", "KHR_texture_transform"
EXTENSIONS = {GLOW, GLASS, REFRACTION, GLOSS, MOVED}
ALPHA_MODES = {"OPAQUE": 0, "MASK": 1, "BLEND": 2}
WRAPS = {10497: 0, 33648: 1, 33071: 2}
NEAREST = 9728
MOST_PARTS, MOST_SETS = 128, 2


def stop(model, message):
    sys.exit(f"levels.py: error: {model}: {message}")


@dataclass
class Map:
    """A picture of a material. `places` turns the texture coordinates of the set into those of the picture, in two rows of three."""
    picture: int
    set: int
    wraps: tuple
    places: np.ndarray


@dataclass
class Material:
    name: str
    base_color: list
    metallic: float
    roughness: float
    normal_scale: float
    occlusion_strength: float
    emission: list
    alpha_mode: int
    alpha_cutoff: float
    is_double_sided: bool
    transmission: float
    ior: float
    specular: float
    specular_color: list
    # Base colour, metal and roughness, normal, occlusion, emission, transmission.
    maps: list
    # For each set of texture coordinates the number of its TEXCOORD and what moves it.
    sets: list


@dataclass
class Model:
    """The first arrays have a row for each corner of a triangle. `materials` and `json_materials` belong together, and `material` counts in them."""
    places: np.ndarray
    normals: np.ndarray
    tangents: np.ndarray
    coordinates: np.ndarray
    material: np.ndarray
    part: np.ndarray
    names: list
    materials: list
    json_materials: list
    pictures: dict
    left_out: set = field(default_factory=set)


def turn(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def across(n):
    """Some tangent for each normal (Duff and others, "Building an Orthonormal Basis, Revisited", JCGT 2017)."""
    sign = np.copysign(1.0, n[:, 2])
    a = -1 / (sign + n[:, 2])
    return np.column_stack([1 + sign * n[:, 0] ** 2 * a, sign * n[:, 0] * n[:, 1] * a, -sign * n[:, 0]])


def has_transparency(data):
    return data[:4] == b"\x89PNG" and (data[25] in (4, 6) or b"tRNS" in data[:4096])


class File:
    """The text of a glTF file, its numbers and its pictures. Equal pictures count once."""

    def __init__(self, path, model):
        self.path, self.model, self.inside, self.buffers, self.pictures, self.left_out = Path(path), model, None, {}, {}, set()
        data = self.path.read_bytes()
        if data[:4] == b"glTF":
            if struct.unpack_from("<I", data, 4)[0] != 2:
                stop(model, "the file is no glTF Binary of version 2")
            n = struct.unpack_from("<I", data, 12)[0]
            self.j, self.inside = json.loads(data[20 : 20 + n]), data[28 + n :]
        else:
            try:
                self.j = json.loads(data)
            except ValueError:
                stop(model, "the file is neither glTF Binary (.glb) nor glTF (.gltf)")
        if not str(self.j.get("asset", {}).get("version", "")).startswith("2."):
            stop(model, "the file is no glTF of version 2")
        if unknown := set(self.j.get("extensionsRequired", [])) - EXTENSIONS:
            stop(model, f"the file needs {', '.join(sorted(unknown))}. Export it without compression")

    def other_files(self):
        uris = [x["uri"] for x in [*self.j.get("buffers", []), *self.j.get("images", [])] if "uri" in x]
        return [self.beside(uri) for uri in dict.fromkeys(uris) if not uri.startswith("data:")]

    def beside(self, uri):
        folder = self.path.parent.resolve()
        file = (folder / unquote(uri)).resolve()
        if not file.is_relative_to(folder):
            stop(self.model, f"the file names {uri}, which is not in its own folder")
        if not file.is_file():
            stop(self.model, f"the file names {uri}, and it is not there")
        return file

    def named(self, uri):
        return base64.b64decode(uri.split(",", 1)[1]) if uri.startswith("data:") else self.beside(uri).read_bytes()

    def buffer(self, k):
        if k not in self.buffers:
            uri = self.j["buffers"][k].get("uri")
            if uri is None and self.inside is None:
                stop(self.model, "a buffer has no data")
            self.buffers[k] = self.inside if uri is None else self.named(uri)
        return self.buffers[k]

    def array(self, k):
        a = self.j["accessors"][k]
        if "bufferView" not in a or "sparse" in a:
            stop(self.model, "the file has a sparse or empty accessor")
        v = self.j["bufferViews"][a["bufferView"]]
        wide, kind, start = WIDTHS[a["type"]], np.dtype(NUMBERS[a["componentType"]]), v.get("byteOffset", 0) + a.get("byteOffset", 0)
        out = np.ndarray((a["count"], wide), kind, self.buffer(v["buffer"]), start, (v.get("byteStride") or wide * kind.itemsize, kind.itemsize))
        return out / np.iinfo(kind).max if a.get("normalized") else out

    def vertex_attribute(self, attributes, name, count):
        """glTF 2.0 mesh attributes have one value per position. UVs can also use normalized unsigned integers."""
        index = attributes.get(name)
        if index is None:
            stop(self.model, f"a mesh has no {name}")
        if type(index) is not int or not 0 <= index < len(self.j["accessors"]):
            stop(self.model, f"invalid accessor for {name}")
        accessor = self.j["accessors"][index]
        if not isinstance(accessor, dict):
            stop(self.model, f"invalid accessor for {name}")
        texcoord = name.startswith("TEXCOORD_")
        shape = "VEC2" if texcoord else "VEC4" if name == "TANGENT" else "VEC3"
        kind, normalized = accessor.get("componentType"), accessor.get("normalized", False)
        if not ((kind == 5126 and not normalized) or (texcoord and kind in (5121, 5123) and normalized)):
            stop(self.model, f"invalid component type for {name}")
        if accessor.get("type") != shape or accessor.get("count") != count:
            stop(self.model, f"expected one {shape} per position for {name}")
        view = accessor.get("bufferView")
        if type(view) is not int or not 0 <= view < len(self.j["bufferViews"]):
            stop(self.model, f"invalid buffer view for {name}")
        try:
            data = self.j["bufferViews"][view]
            size = WIDTHS[shape] * np.dtype(NUMBERS[kind]).itemsize
            offset, stride = accessor.get("byteOffset", 0), data.get("byteStride", size)
            if offset < 0 or stride < size or offset + (count - 1) * stride + size > data["byteLength"]:
                stop(self.model, f"{name} exceeds its buffer view")
            values = self.array(index)
        except (AttributeError, IndexError, KeyError, TypeError, ValueError, OverflowError):
            stop(self.model, f"cannot read {name}")
        if not np.isfinite(values).all():
            stop(self.model, f"{name} contains a non-finite value")
        if name == "TANGENT" and not (np.abs(values[:, 3]) == 1).all():
            stop(self.model, "the fourth component of TANGENT must be 1 or -1")
        return values

    def picture(self, texture):
        """The number of the picture in `pictures`, whose keys are the names of the new files."""
        source = texture.get("source")
        if source is None:
            stop(self.model, "a texture is neither PNG nor JPEG")
        image = self.j["images"][source]
        uri = image.get("uri", "data:")
        if "bufferView" in image:
            view = self.j["bufferViews"][image["bufferView"]]
            start = view.get("byteOffset", 0)
            data = bytes(self.buffer(view["buffer"])[start : start + view["byteLength"]])
        else:
            data = self.named(uri)
        name = image.get("name") or "texture" if uri.startswith("data:") else unquote(uri)
        kind = ".png" if data[:4] == b"\x89PNG" else ".jpg" if data[:2] == b"\xff\xd8" else stop(self.model, f"the texture {name} is neither PNG nor JPEG")
        file = re.sub(r"[^A-Za-z0-9_-]+", "_", Path(name).stem) + "_" + hashlib.sha256(data).hexdigest()[:8] + kind
        self.pictures.setdefault(file, data)
        return list(self.pictures).index(file)

    def map(self, info, sets):
        texture, moved = self.j["textures"][info["index"]], info.get("extensions", {}).get(MOVED, {})
        sampler = self.j["samplers"][texture["sampler"]] if "sampler" in texture else {}
        if NEAREST in (sampler.get("magFilter"), sampler.get("minFilter")):
            self.left_out.add("the filter NEAREST of a texture")
        number, (x, y), (wide, high) = moved.get("texCoord", info.get("texCoord", 0)), moved.get("offset", (0, 0)), moved.get("scale", (1, 1))
        c, s = np.cos(moved.get("rotation", 0)), np.sin(moved.get("rotation", 0))
        # The matrix in the README of the extension has the other sign for the sine, and it does not fit the example there. This one does, and glTF-Sample-Renderer and Blender have it.
        own = np.array([[c * wide, s * high, x], [-s * wide, c * high, y]], float)
        own[own == 0] = 0
        numbers = [other for other, _ in sets]
        if number not in numbers:
            if len(sets) == MOST_SETS:
                stop(self.model, f"a material uses more than {MOST_SETS} sets of texture coordinates")
            sets.append((number, own))
            numbers.append(number)
        at = numbers.index(number)
        return Map(self.picture(texture), at, (WRAPS[sampler.get("wrapS", 10497)], WRAPS[sampler.get("wrapT", 10497)]), self.between(sets[at][1], own))

    def between(self, first, own):
        """What still moves the coordinates for `own`, when the model holds those that `first` has moved."""
        if np.array_equal(first, own):
            return np.eye(2, 3)
        if abs(np.linalg.det(first[:, :2])) < 1e-12:
            stop(self.model, "a material scales a texture to nothing")
        return (np.vstack([own, [0, 0, 1]]) @ np.linalg.inv(np.vstack([first, [0, 0, 1]])))[:2]

    def material(self, m):
        pbr, more = m.get("pbrMetallicRoughness", {}), m.get("extensions", {})
        glass, gloss, normal, occlusion = more.get(GLASS, {}), more.get(GLOSS, {}), m.get("normalTexture"), m.get("occlusionTexture")
        emission = [x * more.get(GLOW, {}).get("emissiveStrength", 1.0) for x in m.get("emissiveFactor", (0, 0, 0))]
        transmission, strength = glass.get("transmissionFactor", 0.0), (occlusion or {}).get("strength", 1.0)
        # A factor of 0 switches a map off.
        infos = [
            pbr.get("baseColorTexture"), pbr.get("metallicRoughnessTexture"), normal, occlusion if strength > 0 else None,
            m.get("emissiveTexture") if max(emission) > 0 else None, glass.get("transmissionTexture") if transmission > 0 else None,
        ]
        sets = []
        maps = [self.map(info, sets) if info else None for info in infos]
        # Each material draw binds at most two address mode pairs.
        if len({layer.wraps for layer in maps if layer}) > 2:
            stop(self.model, "a material uses more than two sampler wrap combinations")
        if "specularTexture" in gloss or "specularColorTexture" in gloss:
            self.left_out.add("specular textures")
        self.left_out |= set(more) - EXTENSIONS
        made = Material(
            m.get("name", ""), pbr.get("baseColorFactor", [1, 1, 1, 1]), pbr.get("metallicFactor", 1), pbr.get("roughnessFactor", 1), (normal or {}).get("scale", 1), strength, emission,
            ALPHA_MODES[m.get("alphaMode", "OPAQUE")], m.get("alphaCutoff", 0.5), m.get("doubleSided", False), transmission, more.get(REFRACTION, {}).get("ior", 1.5),
            gloss.get("specularFactor", 1), gloss.get("specularColorFactor", [1, 1, 1]), maps, sets,
        )
        if made.alpha_mode and maps[0] and made.base_color[3] == 1 and transmission == 0 and not has_transparency(list(self.pictures.values())[maps[0].picture]):
            print(f"levels.py: warning: {self.model}: the material {made.name} needs a transparent picture, and its base colour texture has no transparency", file=sys.stderr)
        return made


def flat_normals(places):
    t = places.reshape(-1, 3, 3)
    return np.repeat(tangents.unit(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])), 3, axis=0)


def read(path, model, is_plain=False, missing_normals=flat_normals):
    """With `is_plain` the materials stay as the file has them, and nothing reads their pictures or makes tangents."""
    file = File(path, model)
    j, made, order = file.j, {}, []
    columns = {name: [] for name in ("places", "normals", "tangents", "coordinates", "material", "part")}

    # A shared material in the editor can use UVs even if the original material had no images.
    # A single file can reuse a material on primitives with different vertex attributes.
    optional_sets = {}
    missing_uv = False

    def surface(p, m, at, part):
        nonlocal missing_uv
        attributes, k = p["attributes"], p.get("material", -1)
        if p.get("mode", 4) != 4:
            stop(model, "a mesh has lines, points or triangle strips. Export it as triangles")
        if k not in made:
            order.append(k)
            made[k] = None if is_plain else file.material(j["materials"][k] if k >= 0 else {})
        material = made[k]
        own = file.array(attributes["POSITION"])
        corners = file.array(p["indices"])[:, 0].astype("<i8") if "indices" in p else np.arange(len(own))
        if not is_plain and (len(corners) == 0 or len(corners) % 3 or corners.min() < 0 or corners.max() >= len(own)):
            stop(model, "a mesh needs complete triangles with valid position indices")
        is_mirrored = np.linalg.det(m) < 0
        if is_mirrored:
            corners = corners.reshape(-1, 3)[:, ::-1].reshape(-1)
        place = own[corners].astype(float) @ m.T + at
        has_normals = "NORMAL" in attributes
        if has_normals:
            normals = file.array(attributes["NORMAL"]) if is_plain else file.vertex_attribute(attributes, "NORMAL", len(own))
            normal = normals[corners].astype(float) @ np.linalg.inv(m)
        else:
            normal = missing_normals(place)
        normal = normal / np.maximum(np.linalg.norm(normal, axis=1), 1e-20)[:, None]
        for name, column in (("places", place), ("normals", normal), ("material", np.full(len(corners), order.index(k))), ("part", np.full(len(corners), part, "<u4"))):
            columns[name].append(column)
        if "COLOR_0" in attributes:
            file.left_out.add("vertex colours")
        if is_plain:
            return
        sources = material.sets
        if not sources:
            if "TEXCOORD_0" in attributes:
                sources = optional_sets.setdefault(k, [(0, np.eye(2, 3))])
            else:
                missing_uv = True
        sets = []
        for number, moved in sources:
            name = f"TEXCOORD_{number}"
            raw = file.vertex_attribute(attributes, name, len(own)).astype(float)
            points = raw @ moved[:, :2].T + moved[:, 2]
            if not np.isfinite(points).all() or np.abs(points).max() > np.finfo("<f4").max:
                stop(model, f"{name} is out of range after its texture transform")
            sets.append(points)
        columns["coordinates"].append(np.column_stack([x[corners] for x in sets] + [np.zeros((len(corners), 2))] * (MOST_SETS - len(sets))))
        normal_map = material.maps[2]
        # Keep the original normal map's frame. For a future shared map, the
        # first stored UV set is the one the renderer samples. A rotated or
        # scaled first set can need a different frame from the supplied one.
        primary = bool(sources) and sources[0][0] == 0 and np.array_equal(sources[0][1][:, :2], np.eye(2))
        if has_normals and "TANGENT" in attributes and (normal_map or primary):
            given = file.vertex_attribute(attributes, "TANGENT", len(own))[corners].astype(float)
            # A mirror turns the bitangent over.
            found, sign = given[:, :3] @ m.T, np.where(given[:, 3] < 0, -1, 1) * (-1 if is_mirrored else 1)
        elif sets:
            points = sets[0]
            if normal_map:
                to_picture = normal_map.places
                points = sets[normal_map.set] @ to_picture[:, :2].T + to_picture[:, 2]
                if not np.isfinite(points).all():
                    stop(model, "invalid normal map texture coordinates")
            if has_normals:
                found, sign = tangents.generate(own, normals, points, corners)
            else:
                found, sign = tangents.generate(own[corners], flat_normals(own[corners].astype(float)), points[corners], np.arange(len(corners)))
            found = found @ m.T
        else:
            found, sign = across(normal), np.ones(len(corners))
        found = tangents.unit(found)
        # Where a triangle has no area on the texture its tangent means nothing, but it must not lie along the normal. The limit has no source.
        is_lost = np.linalg.norm(np.cross(normal, found), axis=1) < 1e-3
        found[is_lost] = across(normal[is_lost])
        columns["tangents"].append(np.column_stack([found, sign]))

    def walk(k, m, at, part):
        node = j["nodes"][k]
        if "matrix" in node:
            whole = np.array(node["matrix"], float).reshape(4, 4).T
            m, at = m @ whole[:3, :3], m @ whole[:3, 3] + at
        else:
            own = turn(node.get("rotation", (0, 0, 0, 1))) * np.array(node.get("scale", (1, 1, 1)))
            m, at = m @ own, m @ np.array(node.get("translation", (0, 0, 0)), float) + at
        if "skin" in node:
            file.left_out.add("the skeleton")
        for p in j["meshes"][node["mesh"]]["primitives"] if "mesh" in node else []:
            surface(p, m, at, part)
        for child in node.get("children", []):
            walk(child, m, at, part)

    tops = j["scenes"][j.get("scene", 0)]["nodes"]
    names = [j["nodes"][k].get("name", f"part {k}") for k in tops]
    if len(names) > MOST_PARTS:
        stop(model, f"{len(names)} parts, and {MOST_PARTS} is the most. Join some of them")
    for part, k in enumerate(tops):
        walk(k, np.eye(3), np.zeros(3), part)
    if not order:
        stop(model, "the file has no triangles")
    # Only advertise an optional SETS chunk when every primitive has UVs.
    # Existing textured materials still require their own coordinates.
    if not missing_uv:
        for k, sets in optional_sets.items():
            made[k].sets = sets
    elif optional_sets and not any(material.sets for material in made.values()):
        file.left_out.add("incomplete optional texture coordinates")
    whole = {name: np.concatenate(rows) if rows else None for name, rows in columns.items()}
    return Model(**whole, names=names, materials=[made[k] for k in order], json_materials=[j["materials"][k] if k >= 0 else {} for k in order], pictures=file.pictures, left_out=file.left_out)
