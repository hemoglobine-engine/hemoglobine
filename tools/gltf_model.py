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
from dataclasses import dataclass, field, replace
from pathlib import Path
from urllib.parse import unquote

import numpy as np

import tangents

NUMBERS = {5120: "i1", 5121: "u1", 5122: "<i2", 5123: "<u2", 5125: "<u4", 5126: "<f4"}
WIDTHS = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
GLOW, GLASS, REFRACTION, GLOSS, MOVED = "KHR_materials_emissive_strength", "KHR_materials_transmission", "KHR_materials_ior", "KHR_materials_specular", "KHR_texture_transform"
VOLUME, LEAF = "KHR_materials_volume", "KHR_materials_diffuse_transmission"
EXTENSIONS = {GLOW, GLASS, REFRACTION, GLOSS, MOVED, VOLUME, LEAF}
ALPHA_MODES = {"OPAQUE": 0, "MASK": 1, "BLEND": 2}
WRAPS = {10497: 0, 33648: 1, 33071: 2}
# glTF 2.0 sampler.magFilter and sampler.minFilter. The material renderer
# uses linear filtering and interpolates between mip levels.
FILTERS = {9728: "NEAREST", 9729: "LINEAR", 9984: "NEAREST_MIPMAP_NEAREST", 9985: "LINEAR_MIPMAP_NEAREST", 9986: "NEAREST_MIPMAP_LINEAR", 9987: "LINEAR_MIPMAP_LINEAR"}
MAP_NAMES = ("baseColorTexture", "metallicRoughnessTexture", "normalTexture", "occlusionTexture", "emissiveTexture", "transmissionTexture",
             "specularTexture", "specularColorTexture", "thicknessTexture")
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
    # In MAP_NAMES order. The first six are the original BOD3 material.
    maps: list
    # For each set of texture coordinates the number of its TEXCOORD and what moves it.
    sets: list
    thickness: float = 0.0
    attenuation_distance: float = 0.0
    attenuation_color: list = field(default_factory=lambda: [1, 1, 1])
    # The share of the light that a thin leaf lets through and scatters.
    diffuse_transmission: float = 0.0
    # Some triangle of it has a colour at each corner, in `Model.colours`.
    has_colours: bool = False


@dataclass
class Model:
    """The first arrays have a row for each corner of a triangle. `materials` and `json_materials` belong together, and `material` counts in them."""
    places: np.ndarray
    normals: np.ndarray
    tangents: np.ndarray
    coordinates: np.ndarray
    material: np.ndarray
    part: np.ndarray
    # Linear, from COLOR_0, and 1 where the file has none.
    colours: np.ndarray
    names: list
    materials: list
    json_materials: list
    pictures: dict
    left_out: set = field(default_factory=set)
    # The sharpness of the edge from each corner to the next one, from _CREASE, and -1 where the file has none.
    creases: np.ndarray = None


def turn(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def across(n):
    """Some tangent for each normal (Duff and others, "Building an Orthonormal Basis, Revisited", JCGT 2017)."""
    sign = np.copysign(1.0, n[:, 2])
    a = -1 / (sign + n[:, 2])
    return np.column_stack([1 + sign * n[:, 0] ** 2 * a, sign * n[:, 0] * n[:, 1] * a, -sign * n[:, 0]])


def has_transparency(data):
    return data[:4] == b"\x89PNG" and len(data) > 25 and (data[25] in (4, 6) or b"tRNS" in data[:4096])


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
        self.required = set(self.j.get("extensionsRequired", []))
        if unknown := self.required - EXTENSIONS:
            stop(model, f"unsupported required extension(s) {', '.join(sorted(unknown))}. Export without those extensions or bake their effects into the supported maps")

    def entry(self, table, index, label):
        """glTF references are zero-based. Python would accept a negative index as a different asset."""
        rows = self.j.get(table, [])
        if type(index) is not int or not isinstance(rows, list) or not 0 <= index < len(rows) or not isinstance(rows[index], dict):
            stop(self.model, f"{label} has an invalid reference to {table}[{index}]")
        return rows[index]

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

    def vertex_attribute(self, attributes, name, count=None, part="mesh"):
        """glTF 2.0 mesh attributes have one value per position. Indices have one unsigned value per corner."""
        index = attributes.get(name)
        label = f"{part} {name}"
        if index is None:
            stop(self.model, f"{part} has no {name}")
        accessor = self.entry("accessors", index, label)
        if "sparse" in accessor or "bufferView" not in accessor:
            stop(self.model, f"{label} needs a dense accessor. Export a complete buffer view")
        texcoord, colour = name.startswith("TEXCOORD_"), name.startswith("COLOR_")
        kind, normalized = accessor.get("componentType"), accessor.get("normalized", False)
        # glTF 2.0 FLOAT (5126), SCALAR.
        if name == "_CREASE":
            shape = "SCALAR"
            if kind != 5126 or normalized:
                stop(self.model, f"{label} must use floats")
        elif name == "indices":
            shape = "SCALAR"
            if kind not in (5121, 5123, 5125) or normalized:
                stop(self.model, f"{label} must use unsigned integers without normalization")
        else:
            shape = "VEC2" if texcoord else "VEC4" if name == "TANGENT" or colour and accessor.get("type") == "VEC4" else "VEC3"
            if not ((kind == 5126 and not normalized) or ((texcoord or colour) and kind in (5121, 5123) and normalized)):
                stop(self.model, f"invalid component type for {label}")
        rows = accessor.get("count")
        if type(rows) is not int or rows < 1 or accessor.get("type") != shape:
            stop(self.model, f"{label} needs a nonempty {shape} accessor")
        if count is not None and rows != count:
            stop(self.model, f"{label} has {rows} values for {count} positions")
        data = self.entry("bufferViews", accessor["bufferView"], label)
        self.entry("buffers", data.get("buffer"), label)
        try:
            size = WIDTHS[shape] * np.dtype(NUMBERS[kind]).itemsize
            offset, stride = accessor.get("byteOffset", 0), data.get("byteStride", size)
            start, length = data.get("byteOffset", 0), data["byteLength"]
            if start < 0 or start + length > len(self.buffer(data["buffer"])):
                stop(self.model, f"{label} buffer view exceeds its buffer")
            if offset < 0 or stride < size or offset + (rows - 1) * stride + size > length:
                stop(self.model, f"{label} exceeds its buffer view")
            values = self.array(index)
        except (AttributeError, IndexError, KeyError, TypeError, ValueError, OverflowError):
            stop(self.model, f"cannot read {label}")
        if not np.isfinite(values).all():
            stop(self.model, f"{label} contains a non-finite value")
        if name == "TANGENT" and not (np.abs(values[:, 3]) == 1).all():
            stop(self.model, f"the fourth component of {label} must be 1 or -1")
        return values

    def picture(self, texture, label):
        """The number of the picture in `pictures`, whose keys are the names of the new files."""
        source = texture.get("source")
        if source is None:
            stop(self.model, f"{label} needs a PNG or JPEG source")
        image = self.entry("images", source, label)
        uri = image.get("uri")
        if ("bufferView" in image) == ("uri" in image):
            stop(self.model, f"{label} needs exactly one image URI or buffer view")
        if "bufferView" in image:
            view = self.entry("bufferViews", image["bufferView"], label)
            self.entry("buffers", view.get("buffer"), label)
            buffer = self.buffer(view["buffer"])
            start, length = view.get("byteOffset", 0), view.get("byteLength")
            if type(start) is not int or type(length) is not int or start < 0 or length < 1 or start + length > len(buffer):
                stop(self.model, f"{label} image exceeds its buffer")
            data = bytes(buffer[start : start + length])
        else:
            if not isinstance(uri, str) or not uri:
                stop(self.model, f"{label} needs an image URI")
            try:
                data = self.named(uri)
            except (IndexError, ValueError):
                stop(self.model, f"{label} has an invalid image URI")
        name = image.get("name") or "texture" if uri is None or uri.startswith("data:") else unquote(uri)
        kind = ".png" if data[:4] == b"\x89PNG" else ".jpg" if data[:2] == b"\xff\xd8" else stop(self.model, f"the texture {name} is neither PNG nor JPEG")
        file = re.sub(r"[^A-Za-z0-9_-]+", "_", Path(name).stem) + "_" + hashlib.sha256(data).hexdigest()[:8] + kind
        self.pictures.setdefault(file, data)
        return list(self.pictures).index(file)

    def sampler(self, texture, label):
        sampler = self.entry("samplers", texture["sampler"], label) if "sampler" in texture else {}
        for key, actual in (("magFilter", 9729), ("minFilter", 9987)):
            choice = sampler.get(key, actual)
            if type(choice) is not int or choice not in FILTERS or (key == "magFilter" and choice not in (9728, 9729)):
                stop(self.model, f"{label} has invalid {key} {choice}")
            if choice != actual:
                self.left_out.add(f"{label} {key} {FILTERS[choice]} (uses {FILTERS[actual]})")
        wraps = []
        for key in ("wrapS", "wrapT"):
            mode = sampler.get(key, 10497)
            if type(mode) is not int or mode not in WRAPS:
                stop(self.model, f"{label} has invalid {key} {mode}. Choose repeat, mirrored repeat or clamp to edge")
            wraps.append(WRAPS[mode])
        return tuple(wraps)

    def map(self, info, sets, label):
        if not isinstance(info, dict):
            stop(self.model, f"{label} needs a texture index")
        texture = self.entry("textures", info.get("index"), label)
        wraps = self.sampler(texture, label)
        extensions = info.get("extensions", {})
        if not isinstance(extensions, dict) or not isinstance(extensions.get(MOVED, {}), dict):
            stop(self.model, f"{label} needs a {MOVED} object")
        moved = extensions.get(MOVED, {})
        number = moved.get("texCoord", info.get("texCoord", 0))
        if type(number) is not int or number < 0:
            stop(self.model, f"{label} needs a nonnegative integer texCoord")
        try:
            x, y = moved.get("offset", (0, 0))
            wide, high = moved.get("scale", (1, 1))
            rotation = moved.get("rotation", 0)
            values = (x, y, wide, high, rotation)
            if not all(type(v) in (int, float) for v in values) or not np.isfinite(values).all():
                stop(self.model, f"{label} needs finite {MOVED} values")
        except (TypeError, ValueError, OverflowError):
            stop(self.model, f"{label} needs two offset and scale values and one rotation angle in {MOVED}")
        c, s = np.cos(rotation), np.sin(rotation)
        # The matrix in the README of the extension has the other sign for the sine, and it does not fit the example there. This one does, and glTF-Sample-Renderer and Blender have it.
        own = np.array([[c * wide, s * high, x], [-s * wide, c * high, y]], float)
        own[own == 0] = 0
        numbers = [other for other, _ in sets]
        if number not in numbers:
            if len(sets) == MOST_SETS:
                stop(self.model, f"{label} requests TEXCOORD_{number} after sets {numbers}. Bake the maps onto at most {MOST_SETS} UV sets")
            sets.append((number, own))
            numbers.append(number)
        at = numbers.index(number)
        transform = self.between(sets[at][1], own, label)
        if not np.isfinite(transform).all() or np.abs(transform).max() > np.finfo("<f4").max:
            stop(self.model, f"{label} transform is out of range")
        return Map(self.picture(texture, label), at, wraps, transform)

    def between(self, first, own, label):
        """What still moves the coordinates for `own`, when the model holds those that `first` has moved."""
        if np.array_equal(first, own):
            return np.eye(2, 3)
        if abs(np.linalg.det(first[:, :2])) < 1e-12:
            stop(self.model, f"{label} cannot reuse a UV set scaled to zero. Bake the transforms or give it a separate set")
        return (np.vstack([own, [0, 0, 1]]) @ np.linalg.inv(np.vstack([first, [0, 0, 1]])))[:2]

    def material(self, m, label):
        pbr, more = m.get("pbrMetallicRoughness", {}), m.get("extensions", {})
        if not isinstance(pbr, dict) or not isinstance(more, dict) or any(not isinstance(more.get(key, {}), dict) for key in EXTENSIONS):
            stop(self.model, f"{label} needs material extension objects")
        glass, gloss, normal, occlusion = more.get(GLASS, {}), more.get(GLOSS, {}), m.get("normalTexture"), m.get("occlusionTexture")
        if occlusion is not None and not isinstance(occlusion, dict):
            stop(self.model, f"{label} occlusionTexture needs a texture index")
        volume = more.get(VOLUME, {})

        def factor(value, name, maximum=float(np.finfo("<f4").max)):
            if type(value) not in (float, int) or not 0 <= value <= maximum:
                stop(self.model, f"{label} {name} needs a finite number between 0 and {maximum:g}")
            return value

        def color(extension, name):
            values = extension.get(name, [1, 1, 1])
            if not isinstance(values, list) or len(values) != 3:
                stop(self.model, f"{label} {name} needs three linear colour channels")
            return [factor(v, name, 1) for v in values]

        specular = factor(gloss.get("specularFactor", 1), "specularFactor", 1)
        ior = factor(more.get(REFRACTION, {}).get("ior", 1.5), "ior")
        if 0 < ior < 1:
            stop(self.model, f"{label} ior must be zero or at least one")
        thickness = factor(volume.get("thicknessFactor", 0), "thicknessFactor")
        # Missing attenuationDistance means infinite travel in glTF. BOD3 stores
        # zero for that case so every value on disk and in the shader is finite.
        distance = factor(volume.get("attenuationDistance", 0), "attenuationDistance")
        if "attenuationDistance" in volume and np.float32(distance) == 0:
            stop(self.model, f"{label} attenuationDistance needs a positive distance or omit it for no absorption")
        emission = [x * more.get(GLOW, {}).get("emissiveStrength", 1.0) for x in m.get("emissiveFactor", (0, 0, 0))]
        transmission = factor(glass.get("transmissionFactor", 0), "transmissionFactor", 1)
        strength = (occlusion or {}).get("strength", 1.0)
        # A factor of 0 switches a map off.
        infos = [
            pbr.get("baseColorTexture"), pbr.get("metallicRoughnessTexture"), normal, occlusion if strength > 0 else None,
            m.get("emissiveTexture") if max(emission) > 0 else None, glass.get("transmissionTexture") if transmission > 0 else None,
            gloss.get("specularTexture"), gloss.get("specularColorTexture"), volume.get("thicknessTexture"),
        ]
        sets = []
        maps = [self.map(info, sets, f"{label} {name}") if info is not None else None for info, name in zip(infos, MAP_NAMES)]
        # Each material draw binds at most two address mode pairs.
        if len({layer.wraps for layer in maps if layer}) > 2:
            details = ", ".join(f"{name} {layer.wraps}" for name, layer in zip(MAP_NAMES, maps) if layer)
            stop(self.model, f"{label} needs at most two wrapS/wrapT combinations. Found {details} (0 repeat, 1 mirror, 2 clamp)")
        self.left_out.update(f"{label} {key}" for key in set(more) - EXTENSIONS)
        alpha = m.get("alphaMode", "OPAQUE")
        if not isinstance(alpha, str) or alpha not in ALPHA_MODES:
            stop(self.model, f"{label} alphaMode must be OPAQUE, MASK or BLEND")
        made = Material(
            m.get("name", ""), pbr.get("baseColorFactor", [1, 1, 1, 1]), pbr.get("metallicFactor", 1), pbr.get("roughnessFactor", 1), (normal or {}).get("scale", 1), strength, emission,
            ALPHA_MODES[alpha], m.get("alphaCutoff", 0.5), m.get("doubleSided", False), transmission, ior,
            specular, color(gloss, "specularColorFactor"), maps, sets, thickness, distance, color(volume, "attenuationColor"),
            factor(more.get(LEAF, {}).get("diffuseTransmissionFactor", 0), "diffuseTransmissionFactor", 1),
        )
        if made.alpha_mode and maps[0] and made.base_color[3] == 1 and transmission == 0 and not has_transparency(list(self.pictures.values())[maps[0].picture]):
            print(f"levels.py: warning: {self.model}: the material {made.name} needs a transparent picture, and its base colour texture has no transparency", file=sys.stderr)
        return made


def flat_normals(places):
    t = places.reshape(-1, 3, 3)
    return np.repeat(tangents.unit(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])), 3, axis=0)


def baked_thickness(model, label, matrix, thickness):
    """KHR_materials_volume gives thickness in mesh space and attenuationDistance in world space.
    Bake the same accumulated node scale into thickness as into the vertex positions.
    """
    if not np.isfinite(matrix).all():
        stop(model, f"{label} needs a finite node transform for thicknessFactor")
    # Principal stretches include parent scale and shear, ignoring rotation and reflection.
    try:
        scales = np.linalg.svd(matrix, compute_uv=False)
    except np.linalg.LinAlgError:
        stop(model, f"{label} cannot determine node scale for thicknessFactor. Apply transforms before export")
    if not np.isfinite(scales).all() or scales[-1] <= 0:
        stop(model, f"{label} needs finite nonzero node scale for thicknessFactor")
    # Allow for roundoff in exported rotation matrices.
    if scales[0] - scales[-1] > scales[0] * 1e-6:
        stop(model, f"{label} has nonuniform node scale or shear ({scales[-1]:g} to {scales[0]:g}). "
                    "One thicknessFactor cannot represent it. Apply transforms and rebake thickness before export")
    scaled = thickness * float(scales.mean())
    if not 0 < scaled <= float(np.finfo("<f4").max) or np.float32(scaled) == 0:
        stop(model, f"{label} thicknessFactor is out of range after applying node scale")
    return float(np.float32(scaled))


def read(path, model, is_plain=False, missing_normals=flat_normals, scale=1, up_axis="Y"):
    """With `is_plain` the materials stay as the file has them, and nothing reads their pictures or makes tangents."""
    file = File(path, model)
    j, originals, variants = file.j, {}, {}
    made, json_materials = [], []
    columns = {name: [] for name in ("places", "normals", "tangents", "coordinates", "material", "part", "colours", "creases")}

    # A shared material in the editor can use UVs even if the original material had no images.
    # A single file can reuse a material on primitives with different vertex attributes.
    optional_sets = {}
    missing_uv = False

    def surface(p, m, at, part, node_index):
        nonlocal missing_uv
        attributes, k = p.get("attributes"), p.get("material", -1)
        piece = f"part {names[part]}"
        if not isinstance(attributes, dict) or "POSITION" not in attributes:
            stop(model, f"{piece} needs a POSITION attribute. Export the mesh as uncompressed triangles")
        if p.get("mode", 4) != 4:
            stop(model, "a mesh has lines, points or triangle strips. Export it as triangles")
        source = file.entry("materials", k, piece) if "material" in p else {}
        label = f"material {k}" if k >= 0 else "default material"
        if source.get("name"):
            label += f" ({source['name']})"
        if k not in originals:
            originals[k] = None if is_plain else file.material(source, label)
        original = originals[k]
        thickness = 0.0
        if original and original.thickness:
            thickness = baked_thickness(model, f"{piece} node {node_index} {label}", m, original.thickness)
        # Share a draw whenever the same source material has the same stored thickness.
        variant = k, thickness
        if variant not in variants:
            variants[variant] = len(made)
            made.append(replace(original, thickness=thickness) if thickness else original)
            json_materials.append(source)
        index = variants[variant]
        material = made[index]
        own = file.array(attributes["POSITION"]) if is_plain else file.vertex_attribute(attributes, "POSITION", part=piece)
        if "indices" in p:
            indices = file.array(p["indices"]) if is_plain else file.vertex_attribute(p, "indices", part=piece)
            corners = indices[:, 0].astype("<i8")
        else:
            corners = np.arange(len(own))
        if not is_plain and (len(corners) == 0 or len(corners) % 3 or corners.min() < 0 or corners.max() >= len(own)):
            stop(model, f"{piece} needs complete triangles with valid position indices")
        is_mirrored = np.linalg.det(m) < 0
        if is_mirrored:
            corners = corners.reshape(-1, 3)[:, ::-1].reshape(-1)
        place = own[corners].astype(float) @ m.T + at
        has_normals = "NORMAL" in attributes
        if has_normals:
            normals = file.array(attributes["NORMAL"]) if is_plain else file.vertex_attribute(attributes, "NORMAL", len(own), piece)
            normal = normals[corners].astype(float) @ np.linalg.inv(m)
        else:
            normal = missing_normals(place)
        normal = normal / np.maximum(np.linalg.norm(normal, axis=1), 1e-20)[:, None]
        for name, column in (("places", place), ("normals", normal), ("material", np.full(len(corners), index)), ("part", np.full(len(corners), part, "<u4"))):
            columns[name].append(column)
        colours = np.ones((len(corners), 3))
        if "COLOR_0" in attributes:
            if is_plain:
                file.left_out.add("vertex colours")
            else:
                given = file.vertex_attribute(attributes, "COLOR_0", len(own), piece).astype(float)
                if given.shape[1] > 3 and (given[:, 3] < 1).any():
                    file.left_out.add("the opacity of vertex colours")
                colours = given[corners, :3].clip(0, 1)
                material.has_colours = True
        columns["colours"].append(colours)
        # OpenSubdiv sharpness range and glTF triangle winding.
        creases = np.full(len(corners), -1.0)
        if "_CREASE" in attributes and not is_plain:
            creases = file.vertex_attribute(attributes, "_CREASE", len(own), piece)[corners, 0].astype(float).clip(0, 10)
            if is_mirrored:
                # The corners c, b, a have the edges cb, ba and ac, which the corners b, a and c name.
                creases = creases.reshape(-1, 3)[:, [1, 2, 0]].reshape(-1)
        columns["creases"].append(creases)
        if is_plain:
            return
        sources = material.sets
        if not sources:
            if "TEXCOORD_0" in attributes:
                sources = optional_sets.setdefault(index, [(0, np.eye(2, 3))])
            else:
                missing_uv = True
        sets = []
        for number, moved in sources:
            name = f"TEXCOORD_{number}"
            if name not in attributes:
                used_by = ", ".join(key for key, layer in zip(MAP_NAMES, material.maps) if layer and sources[layer.set][0] == number)
                stop(model, f"{piece} lacks {name} for {label} {used_by}. Export that UV set or change the map's texCoord")
            raw = file.vertex_attribute(attributes, name, len(own), piece).astype(float)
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
            given = file.vertex_attribute(attributes, "TANGENT", len(own), piece)[corners].astype(float)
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
            surface(p, m, at, part, k)
        for child in node.get("children", []):
            walk(child, m, at, part)

    tops = j["scenes"][j.get("scene", 0)]["nodes"]
    names = [j["nodes"][k].get("name", f"part {k}") for k in tops]
    if len(names) > MOST_PARTS:
        stop(model, f"{len(names)} parts, and {MOST_PARTS} is the most. Join some of them")
    # A right-handed quarter turn about X takes Z up to glTF's Y up.
    # Include it in the root transform so normals, tangents and thickness agree.
    root = np.eye(3) if up_axis == "Y" else np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]])
    for part, k in enumerate(tops):
        walk(k, root * scale, np.zeros(3), part)
    if not made:
        stop(model, "the file has no triangles")
    # Only advertise an optional SETS chunk when every primitive has UVs.
    # Existing textured materials still require their own coordinates.
    if not missing_uv:
        for k, sets in optional_sets.items():
            made[k].sets = sets
    elif any(material.sets for material in made):
        file.left_out.add("UVs on untextured primitives without TEXCOORD_0 (a shared replacement map samples a single point there)")
    elif optional_sets:
        file.left_out.add("incomplete optional texture coordinates")
    whole = {name: np.concatenate(rows) if rows else None for name, rows in columns.items()}
    return Model(**whole, names=names, materials=made, json_materials=json_materials, pictures=file.pictures, left_out=file.left_out)
