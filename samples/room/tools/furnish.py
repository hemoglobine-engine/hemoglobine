#!/usr/bin/env python3
"""Build the room's finishes with the engine glTF importer. Source sizes and axes follow house.forma."""
import argparse
import json
import math
import shutil
import struct
import subprocess
import tempfile
from pathlib import Path

ROOM = Path(__file__).resolve().parents[1]
IMPORT = ROOM.parents[1] / "tools/models.sh"
PARQUET = "herringbone_parquet"
VASE = "brass_vase_01"


class Mesh:
    """One part with glTF triangles and optional texture coordinates, in metres."""

    def __init__(self, name, materials):
        self.name = name
        self.materials = materials
        self.data = bytearray()
        self.views = []
        self.accessors = []
        self.primitives = []

    def attribute(self, values):
        n = len(values[0])
        start = len(self.data)
        for row in values:
            self.data.extend(struct.pack(f"<{n}f", *row))
        self.views.append(dict(buffer=0, byteOffset=start, byteLength=len(self.data) - start))
        self.accessors.append(dict(bufferView=len(self.views) - 1, componentType=5126, count=len(values),
                                   type=f"VEC{n}", min=list(map(min, zip(*values))), max=list(map(max, zip(*values)))))
        return len(self.views) - 1

    def triangles(self, material, points, uv=None):
        attributes = {"POSITION": self.attribute(points)}
        if uv:
            attributes["TEXCOORD_0"] = self.attribute(uv)
        self.primitives.append(dict(attributes=attributes, material=material))

    def save(self, folder, images=(), extensions=()):
        binary = self.name + ".bin"
        scene = dict(asset={"version": "2.0"}, scene=0, scenes=[dict(nodes=[0])], nodes=[dict(mesh=0, name=self.name)],
                     meshes=[dict(primitives=self.primitives)], materials=self.materials, accessors=self.accessors,
                     bufferViews=self.views, buffers=[dict(byteLength=len(self.data), uri=binary)])
        if images:
            scene.update(images=[dict(uri=p.name) for p in images], textures=[dict(source=i) for i in range(len(images))])
            for path in images:
                shutil.copyfile(path, folder / path.name)
        if extensions:
            scene["extensionsUsed"] = extensions
        (folder / binary).write_bytes(self.data)
        (folder / (self.name + ".gltf")).write_text(json.dumps(scene))


def quad(a, b, c, d):
    return [a, b, c, a, c, d]


def finishes(folder, sources):
    # A thin veneer inside the skirting, above the base planks and below the rug.
    images = [sources / "materials" / PARQUET / f"{PARQUET}_{kind}_2k.jpg" for kind in ("diff", "arm", "nor_gl")]
    oak = dict(name="Parquet", pbrMetallicRoughness=dict(baseColorTexture=dict(index=0), metallicRoughnessTexture=dict(index=1),
               metallicFactor=0), normalTexture=dict(index=2), occlusionTexture=dict(index=1))
    floor = Mesh("parquet", [oak])
    x, z, y = 2.982, 2.282, 0.002
    floor.triangles(0, quad((-x, y, z), (x, y, z), (x, y, -z), (-x, y, -z)),
                    quad((0, z), (x, z), (x, 0), (0, 0)))
    floor.save(folder, images)

    # One sheet per opening, inside the rails. A sheet has two faces and casts no opaque shadow.
    glass = dict(name="Window", doubleSided=True, extensions={"KHR_materials_transmission": {"transmissionFactor": 1}},
                 pbrMetallicRoughness=dict(baseColorFactor=[0.96, 0.99, 1, 1], metallicFactor=0, roughnessFactor=0.035))
    panes = Mesh("windows", [glass])
    panes.triangles(0, quad((0.51, 0.96, 2.41), (2.09, 0.96, 2.41), (2.09, 2.04, 2.41), (0.51, 2.04, 2.41))
                    + quad((3.11, 0.96, 0.34), (3.11, 0.96, -0.94), (3.11, 2.04, -0.94), (3.11, 2.04, 0.34)))
    panes.save(folder, extensions=["KHR_materials_transmission"])


def garland(folder):
    """A metre of cable with four brass sockets. room.lights places a light inside each bulb."""
    cable, sockets, glass = [], [], []

    def hang(x):
        return -0.40 * x * (1 - x)

    def wire(x, angle):
        return x, hang(x) + 0.003 * math.cos(angle), 0.003 * math.sin(angle)

    def turn(x, height, radius, angle):
        return x + radius * math.cos(angle), height, radius * math.sin(angle)

    # Rings from the top to the bottom. At the poles only one triangle reaches the next ring.
    def lathe(points, x, y, rings):
        for (h, r), (k, s) in zip(rings, rings[1:]):
            for i in range(10):
                a, b = math.tau * i / 10, math.tau * (i + 1) / 10
                p, q = turn(x, y + h, r, a), turn(x, y + h, r, b)
                u, v = turn(x, y + k, s, a), turn(x, y + k, s, b)
                if r:
                    points.extend((p, q, v))
                if s:
                    points.extend((p, v, u))

    for i in range(16):
        x, u = i / 16, (i + 1) / 16
        for j in range(6):
            a, b = math.tau * j / 6, math.tau * (j + 1) / 6
            cable.extend(quad(wire(x, a), wire(x, b), wire(u, b), wire(u, a)))
    for i in range(4):
        x = (i + 0.5) / 4
        lathe(sockets, x, hang(x), [(0, 0), (0, 0.009), (-0.018, 0.011), (-0.022, 0.016), (-0.025, 0.016), (-0.025, 0)])
        lathe(glass, x, hang(x) - 0.045, [(0.022 * math.cos(math.pi * j / 6), 0 if j in (0, 6) else 0.022 * math.sin(math.pi * j / 6)) for j in range(7)])

    def finish(name, color, metallic, roughness, **options):
        return dict(name=name, pbrMetallicRoughness=dict(baseColorFactor=[*color, 1], metallicFactor=metallic, roughnessFactor=roughness), **options)

    strand = Mesh("garland", [finish("Braided cord", [0.024, 0.043, 0.035], 0, 0.8),
                              finish("Brass", [0.87, 0.56, 0.24], 1, 0.32),
                              finish("Opal", [1, 0.88, 0.68], 0, 0.25, emissiveFactor=[1, 0.53, 0.21])])
    for material, triangles in enumerate([cable, sockets, glass]):
        strand.triangles(material, triangles)
    strand.save(folder)


def candle(folder):
    """A taper of wax, closed at both ends. Light goes through its body: KHR_materials_diffuse_transmission and KHR_materials_volume."""
    # Duni stearin crown candle, article 134286, diameter 22 mm and height 200 mm.
    radius, height = 0.011, 0.2
    sides = 24  # no source for the mesh resolution
    # Rings from the top to the bottom, with the triangles of `lathe` in `garland`.
    rings = [(height, 0), (height, radius), (0, radius), (0, 0)]
    points = []
    for (h, r), (k, s) in zip(rings, rings[1:]):
        for i in range(sides):
            a, b = math.tau * i / sides, math.tau * (i + 1) / sides
            p, q = (r * math.cos(a), h, r * math.sin(a)), (r * math.cos(b), h, r * math.sin(b))
            u, v = (s * math.cos(a), k, s * math.sin(a)), (s * math.cos(b), k, s * math.sin(b))
            if r:
                points.extend((p, q, v))
            if s:
                points.extend((p, v, u))
    # W3C CSS Color 4, oldlace (#fdf5e6) converted to linear RGB with lin_sRGB.
    ivory = [0.982251, 0.913099, 0.791298, 1]
    # SideFX, Subsurface scattering, Wax: roughness 0.25, scale 0.02 m, RGB radii (1, 0.3, 0.2).
    # Approximate each scaled radius as the path that leaves 1/e of that channel.
    # KHR_materials_volume stores the remaining fraction over attenuationDistance.
    diameter = 2 * radius
    attenuation = [math.exp(-diameter / (0.02 * channel)) for channel in (1, 0.3, 0.2)]
    # Khronos KHR_materials_diffuse_transmission, candle example with factor 0.5.
    wax = dict(name="Wax", pbrMetallicRoughness=dict(baseColorFactor=ivory, metallicFactor=0, roughnessFactor=0.25),
               extensions={"KHR_materials_diffuse_transmission": {"diffuseTransmissionFactor": 0.5},
                           "KHR_materials_volume": {"thicknessFactor": diameter, "attenuationDistance": diameter, "attenuationColor": attenuation}})
    taper = Mesh("candle", [wax])
    taper.triangles(0, points)
    taper.save(folder, extensions=["KHR_materials_diffuse_transmission", "KHR_materials_volume"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sources", type=Path, nargs="?", default=Path.home() / ".local/share/hemoglobine/sources/polyhaven")
    parser.add_argument("--only", choices=["candle"], help="build this model alone, without the Poly Haven sources")
    arguments = parser.parse_args()
    sources = arguments.sources
    output = ROOM / "assets/models"
    with tempfile.TemporaryDirectory() as work:
        folder = Path(work)
        if arguments.only == "candle":
            candle(folder)
            subprocess.run([IMPORT, folder, output], check=True)
            return
        finishes(folder, sources)
        garland(folder)
        candle(folder)
        subprocess.run([IMPORT, "--max-texture-size", "1024", folder, output], check=True)
        subprocess.run([IMPORT, "--max-texture-size", "1024", sources / "models" / VASE, output, VASE + "_2k"], check=True)


if __name__ == "__main__":
    main()
