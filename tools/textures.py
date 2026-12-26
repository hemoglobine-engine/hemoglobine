"""Makes the textures of a model for levels.py: .dds files with all mip levels, in blocks that the graphics card reads as they are.

basisu (https://github.com/BinomialLLC/basis_universal) packs the blocks. It gets each level alone, because the levels that it makes itself keep none of these things:
- Light. A colour is averaged as light and not as a number of the screen. Where a picture has transparent points, each point counts as much as it covers, as in the NVIDIA Texture Tools (`AlphaMode_Transparency`). So the colour behind the transparent points does not shine through.
- Leaves and fences. On each level the same share of a mask stays above its cutoff (Castano, "Computing Alpha Mipmaps", 2010).
- Bumps. The average of many normals has the length 1 again. The less they agreed, the shorter it was, and the rougher is this level of the surface (Toksvig, "Mipmapping Normal Maps", 2005).

The formats are those that Microsoft names for each content ("Texture Block Compression in Direct3D 11"): BC7 for colours and for occlusion, roughness and metal in one picture, BC5 for x and y of a normal, BC4 for one number alone.
"""
import functools
import hashlib
import io
import os
import shutil
import struct
import subprocess
import tempfile
from dataclasses import replace
from pathlib import Path

import numpy as np
from PIL import Image

import gltf_model

# What basisu calls the format, whether its colours are sRGB, the number of the format (Microsoft, "DXGI_FORMAT"), and the bytes of a block.
COLOUR, NUMBERS, NORMAL, ONE_NUMBER = ("BC7", "-srgb", 99, 16), ("BC7", "-linear", 98, 16), ("BC5", "-linear", 83, 16), ("BC4", "-linear", 80, 8)
MASK = gltf_model.ALPHA_MODES["MASK"]
LIGHT = np.arange(256, dtype="f4") / 255
LIGHT = np.where(LIGHT <= 0.04045, LIGHT / 12.92, ((LIGHT + 0.055) / 1.055) ** 2.4).astype("f4")


# A material often takes the same picture for two textures.
@functools.lru_cache(maxsize=4)
def pixels(data):
    """Four numbers from 0 to 255 for each point."""
    picture = Image.open(io.BytesIO(data))
    # Pillow cuts 16 bits of grey at 255.
    if picture.mode.startswith("I"):
        picture = Image.fromarray((np.asarray(picture) / 257).round().astype("u1"))
    return np.asarray(picture.convert("RGBA"))


def averaged(a, count):
    """The averages of `count` equal stretches along the first axis."""
    size = len(a)
    if size % count == 0:
        return a.reshape(count, size // count, *a.shape[1:]).mean(1)
    ends = np.arange(count + 1) * size / count
    whole = np.minimum(ends.astype(int), size - 1)
    total = np.concatenate([np.zeros((1, *a.shape[1:])), np.cumsum(a, axis=0, dtype="f8")])
    return (np.diff(total[whole] + (ends - whole)[:, None, None] * a[whole], axis=0) * count / size).astype("f4")


def resized(a, height, width):
    return averaged(averaged(a, height).swapaxes(0, 1), width).swapaxes(0, 1)


def levels_of(a):
    levels = [a]
    while max(levels[-1].shape[:2]) > 1:
        height, width = levels[-1].shape[:2]
        levels.append(resized(levels[-1], max(height // 2, 1), max(width // 2, 1)))
    return levels


def colour(picture, cutoff):
    """Without a cutoff the picture is opaque. Where nothing depends on the cutoff it is 0."""
    own = pixels(picture)
    covers = np.ones((*own.shape[:2], 1), "f4") if cutoff is None else own[..., 3:].astype("f4") / 255
    # Between points that are all transparent each one counts the same.
    weight = np.maximum(covers, 1e-5)
    levels = levels_of(np.concatenate([LIGHT[own[..., :3]] * weight, weight], axis=2))
    share = (covers >= cutoff).mean() if cutoff else 0
    out = []
    for k, level in enumerate(levels):
        light, opacity = level[..., :3] / level[..., 3:], level[..., 3:]
        shown = np.where(light <= 0.0031308, light * 12.92, 1.055 * np.maximum(light, 1e-9) ** (1 / 2.4) - 0.055)
        if k > 0 and share > 0:
            opacity = np.minimum(opacity * cutoff / edge_of(opacity, share), 1)
        out.append(shown if cutoff is None else np.concatenate([shown, opacity], axis=2))
    return out


def edge_of(opacity, share):
    """The cutoff with which this share of the level stays. Castano searches for it in steps, and the sorted points give it at once."""
    order = np.sort(opacity.reshape(-1))[::-1]
    count = max(round(share * len(order)), 1)
    return max((order[count - 1] + order[min(count, len(order) - 1)]) / 2, 1 / 255)


def normals_in(picture, scale=1.0):
    n = pixels(picture)[..., :3].astype("f4") / 127.5 - 1
    n[..., :2] *= scale
    return n / np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-6)


def normal(picture):
    out = []
    for level in levels_of(normals_in(picture)):
        length = np.linalg.norm(level, axis=2, keepdims=True)
        out.append(np.where(length > 1e-6, level[..., :2] / np.maximum(length, 1e-6), 0) / 2 + 0.5)
    return out


def surface(occlusion, metal_roughness, roughness, normals, scale):
    """Occlusion in red, roughness in green and metal in blue, 1 where no picture says anything. With `normals` the roughness has the factor in it."""
    given = [pixels(x) for x in (occlusion, metal_roughness) if x is not None] or [pixels(normals)]
    height, width = (max(x.shape[k] for x in given) for k in (0, 1))
    first = np.ones((height, width, 3), "f4")
    if occlusion is not None:
        first[..., :1] = resized(pixels(occlusion)[..., :1].astype("f4") / 255, height, width)
    if metal_roughness is not None:
        first[..., 1:] = resized(pixels(metal_roughness)[..., 1:3].astype("f4") / 255, height, width)
    # The width of the highlight, alpha, is the square of the roughness (glTF 2.0, "Appendix B"). Its square is what adds up: it is twice the variance of the slopes (Olano and Baker, "LEAN Mapping", 2010).
    first[..., 1] = (first[..., 1] * roughness) ** 4
    levels = levels_of(first)
    if normals is not None:
        mean = normals_in(normals, scale)
        for level in levels:
            mean = resized(mean, *level.shape[:2])
            length = np.clip(np.linalg.norm(mean, axis=2), 1e-6, 1)
            level[..., 1] = rougher(level[..., 1], length)
    for level in levels:
        level[..., 1] **= 0.25
    return levels


def rougher(squared_alpha, length):
    """Toksvig turns the power s of a highlight into s * length / (length + s * (1 - length)), so 1 / s grows by (1 - length) / length.
    With s = 2 / alpha^2 - 2 (Walter and others, "Microfacet Models for Refraction through Rough Surfaces", 2007) this follows."""
    more = 2 * (1 - length) / length * (1 - squared_alpha)
    return (squared_alpha + more) / (1 + more)


def channel(picture, index):
    """Extract before filtering. A BC4 texture always returns its single value in red."""
    return levels_of(pixels(picture)[..., index : index + 1].astype("f4") / 255)


def red(picture):
    return channel(picture, 0)


def lie_equally(a, b):
    return a.set == b.set and a.wraps == b.wraps and np.array_equal(a.places, b.places)


class Folder:
    """The textures that the materials of a model share. The name of a file has a hash of all that made it, so a file that is there already is right, also when another model made it."""

    def __init__(self, path, pictures, model, max_size):
        self.max_size = max_size
        self.path, self.pictures, self.model, self.files = path, list(pictures.items()), model, []
        self.basisu = shutil.which("basisu")
        if self.basisu is None:
            gltf_model.stop(model, "basisu is not there, and it compresses the textures. Install it with `brew install basis_universal`")
        # Only the first line, because the others tell about this computer.
        version = subprocess.run([self.basisu, "-version"], capture_output=True, text=True, check=True).stdout.split("\n")[0]
        self.made_by = hashlib.sha256(version.encode() + Path(__file__).read_bytes()).hexdigest()
        self.path.mkdir(parents=True, exist_ok=True)

    def add(self, map, form, make, *arguments):
        """The same map with the texture that `make` gives. An argument that is a map stands for its picture."""
        sources = [self.pictures[x.picture] if isinstance(x, gltf_model.Map) else x for x in arguments]
        key = [hashlib.sha256(x[1]).hexdigest() if isinstance(x, tuple) else x for x in sources]
        name = next(x[0] for x in sources if isinstance(x, tuple)).rsplit("_", 1)[0]
        file = f"{name}_{hashlib.sha256(repr((self.made_by, self.max_size, form, make.__name__, key)).encode()).hexdigest()[:8]}.dds"
        if file not in self.files:
            self.files.append(file)
            if not (self.path / file).is_file():
                try:
                    levels = make(*[x[1] if isinstance(x, tuple) else x for x in sources])
                except (OSError, Image.DecompressionBombError) as error:
                    gltf_model.stop(self.model, f"cannot read the texture {name}: {error}")
                # Choose from the finished mip chain so normals, roughness and mask coverage keep their filtering.
                if self.max_size:
                    levels = [level for level in levels if max(level.shape[:2]) <= self.max_size]
                self.write(file, form, levels)
        return replace(map, picture=self.files.index(file))

    def write(self, file, form, levels):
        height, width = levels[0].shape[:2]
        blocks = b"".join(self.packed(level, form) for level in levels)
        # Microsoft, "DDS_HEADER" and "DDS_HEADER_DXT10": a flat texture with mip levels.
        head = struct.pack("<4s7I44x", b"DDS ", 124, 0xA1007, height, width, (width + 3) // 4 * ((height + 3) // 4) * form[3], 0, len(levels))
        head += struct.pack("<2I4s20x", 32, 4, b"DX10") + struct.pack("<I16x", 0x401008) + struct.pack("<5I", form[2], 3, 0, 1, 0)
        # A run that somebody stops leaves no half file under the name.
        part = self.path / f"{file}.{os.getpid()}.part"
        part.write_bytes(head + blocks)
        part.replace(self.path / file)

    def packed(self, level, form):
        name, space, _, block_bytes = form
        height, width, channels = level.shape
        points = np.zeros((height, width, max(channels, 3)), "u1")
        points[..., :channels] = np.round(level * 255)
        with tempfile.TemporaryDirectory() as work:
            source, out = Path(work) / "level.png", Path(work) / "level.dds"
            Image.fromarray(points).save(source, compress_level=1)
            # Of its two packers for BC7 the help of basisu calls this one the better and slower one. It has its default level.
            packer = ["-dds_bc7e_scalar"] if name == "BC7" else []
            run = subprocess.run([self.basisu, "-quiet", "-dds", "-dds_format", name, space, *packer, "-file", source, "-output_file", out], capture_output=True, text=True)
            blocks = out.read_bytes()[148:] if out.is_file() else b""
        if run.returncode != 0 or len(blocks) != (width + 3) // 4 * ((height + 3) // 4) * block_bytes:
            gltf_model.stop(self.model, f"basisu could not compress a texture: {(run.stderr or run.stdout).strip()[-500:]}")
        return blocks


def compress(m, path, model, max_size=0):
    """Writes the textures of all materials and points the maps at them. It returns the names of the files."""
    if not m.pictures:
        return []
    folder = Folder(path, m.pictures, model, max_size)
    for material in m.materials:
        base, metal_roughness, bumps, occlusion, emission, transmission, specular, specular_color, thickness = material.maps
        if base:
            cutoff = None
            if material.alpha_mode:
                # The factor multiplies the opacity of the picture before the cutoff counts.
                cutoff = material.alpha_cutoff / max(material.base_color[3], 1e-6) if material.alpha_mode == MASK else 0
            base = folder.add(base, COLOUR, colour, base, cutoff)
        if emission:
            emission = folder.add(emission, COLOUR, colour, emission, None)
        # Without a picture the roughness still changes from level to level, but it cannot pass 1.
        place = metal_roughness or (bumps if material.roughness < 1 else None)
        if place:
            own = occlusion if occlusion and lie_equally(occlusion, place) else None
            spread = bumps if bumps and lie_equally(bumps, place) else None
            if bumps and not spread:
                m.left_out.add("the lost bumps in the roughness of a material whose maps lie differently")
            made = folder.add(place, NUMBERS, surface, own, metal_roughness, material.roughness if spread else 1.0, spread, material.normal_scale if spread else 1.0)
            metal_roughness = made
            if own:
                occlusion = made
            if spread:
                material.roughness = 1.0
        if occlusion and occlusion is not metal_roughness:
            occlusion = folder.add(occlusion, ONE_NUMBER, red, occlusion)
        if bumps:
            bumps = folder.add(bumps, NORMAL, normal, bumps)
        if transmission:
            transmission = folder.add(transmission, ONE_NUMBER, red, transmission)
        # KHR_materials_specular uses alpha for strength and sRGB for colour.
        # They can share a source image but strength must not weight RGB mips.
        if specular:
            specular = folder.add(specular, ONE_NUMBER, channel, specular, 3)
        if specular_color:
            specular_color = folder.add(specular_color, COLOUR, colour, specular_color, None)
        if thickness:
            thickness = folder.add(thickness, ONE_NUMBER, channel, thickness, 1)
        material.maps = [base, metal_roughness, bumps, occlusion, emission, transmission, specular, specular_color, thickness]
    return folder.files
