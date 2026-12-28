# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "pillow"]
# ///
"""Builds the ruin of the sample: writes TO/<name>.gltf for each piece, with the pictures of its stone and wood.

The ruin comes from one list of random numbers, so each run gives the same stones, leaves and roots. Here x goes right, y up and z into the picture. The files have z towards the eye, as the engine does.
A piece keeps the picture of its stone at its place in the ruin, so two pieces that touch go on in one pattern. Its origin is its foot, which `PLACES` tells: that is where level.json puts it.
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

TAU = 2 * np.pi
X, Y, Z = np.eye(3)
TILE = 512
# Metres for each repeat of the picture.
PERIODS = {"paving": 4.0, "trim": 2.75}
PERIOD = 5.33
STONES = ("stone", "paving", "trim", "rock")
PICTURES = (*STONES, "bark")
# No root grows into these.
HARD = (*STONES, "slate", "bronze", "iron")


def v(*numbers):
    return np.array(numbers, float)


def unit(a):
    return a / max(np.linalg.norm(a), 1e-7)


def ring(angle):
    return v(np.cos(angle), 0, np.sin(angle))


def mix(a, b, t):
    return a + (b - a) * t


def smooth(low, high, x):
    t = np.clip((x - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def scrambled(x):
    x = np.asarray(x, "u4")
    with np.errstate(over="ignore"):
        x = (x ^ x >> np.uint32(16)) * np.uint32(0x7FEB352D)
        x = (x ^ x >> np.uint32(15)) * np.uint32(0x846CA68B)
    return x ^ x >> np.uint32(16)


def crosses(ones, others):
    """If an edge of the triangles `ones` goes through one of `others` (Moeller and Trumbore, "Fast, Minimum Storage Ray/Triangle Intersection", 1997)."""
    a, b, c = others[:, 0], others[:, 1], others[:, 2]
    first, second = b - a, c - a
    for one in ones:
        for start, way in zip(one, np.roll(one, -1, axis=0) - one):
            side = np.cross(way, second)
            size = (first * side).sum(1)
            size[abs(size) < 1e-12] = np.inf
            u = ((start - a) * side).sum(1) / size
            turned = np.cross(start - a, first)
            w, along = turned @ way / size, (second * turned).sum(1) / size
            if np.any((u >= 0) & (w >= 0) & (u + w <= 1) & (along >= 0) & (along <= 1) & np.isfinite(size)):
                return True
    return False


class Random:
    def __init__(self, seed):
        self.state = seed

    def __call__(self, low=0.0, high=1.0):
        self.state = self.state + 0x9E3779B9 & 0xFFFFFFFF
        x = self.state
        x = (x ^ x >> 16) * 0x7FEB352D & 0xFFFFFFFF
        x = (x ^ x >> 15) * 0x846CA68B & 0xFFFFFFFF
        return low + (high - low) * ((x ^ x >> 16) >> 8) / 2**24


class Ruin:
    """The triangles of all pieces. A face turns to the side that `facing` points to, and one without it is a thin sheet that shows from both sides."""

    def __init__(self):
        self.random = Random(171717)
        self.triangles, self.origins, self.name = [], {}, ""
        self.rocks, self.trees = [], []

    def piece(self, name, at):
        self.name = name
        self.origins.setdefault(name, v(*at))

    def triangle(self, a, b, c, material, tint=1.0, facing=None):
        normal = np.cross(b - a, c - a)
        if normal @ normal < 1e-15:
            return
        if facing is not None and normal @ facing < 0:
            b, c = c, b
        self.triangles.append((self.name, material, tint, facing is None, a, b, c))

    def quad(self, a, b, c, d, material, tint=1.0, facing=None):
        self.triangle(a, b, c, material, tint, facing)
        self.triangle(a, c, d, material, tint, facing)

    def box(self, at, size, material="stone", tint=1.0, angle=0.0):
        at = v(*at)
        x, y, z = ring(angle) * size[0] / 2, Y * size[1] / 2, ring(angle + np.pi / 2) * size[2] / 2
        for side in (1, -1):
            a = at + x * side
            self.quad(a - y - z, a + y - z, a + y + z, a - y + z, material, tint, x * side)
            a = at + z * side
            self.quad(a - y - x, a + y - x, a + y + x, a - y + x, material, tint, z * side)
            a = at + y * side
            self.quad(a - z - x, a + z - x, a + z + x, a - z + x, material, tint, y * side)

    def rod(self, a, b, start, end, material="trim", sides=8, tint=1.0):
        along = unit(b - a)
        u = unit(np.cross(along, Z if abs(along[1]) > 0.95 else Y))
        w = np.cross(along, u)
        rim = [u * np.cos(TAU * i / sides) + w * np.sin(TAU * i / sides) for i in range(sides + 1)]
        for x, y in zip(rim, rim[1:]):
            # A wide flat cone faces along its axis more than to its side.
            slope = (x + y) * np.linalg.norm(b - a) + along * 2 * (start - end)
            self.quad(a + x * start, b + x * end, b + y * end, a + y * start, material, tint, slope)
            self.triangle(a, a + x * start, a + y * start, material, tint, -along)
            self.triangle(b, b + x * end, b + y * end, material, tint, along)

    def shaft(self, at, radius, height, material="trim", sides=10):
        at = v(*at)
        self.rod(at, at + Y * height, radius, radius * 0.91, material, sides)
        for k in (0, 0.08, 0.85, 0.96):
            self.rod(at + Y * height * k, at + Y * height * (k + 0.06), radius * 1.28, radius * 1.2, "trim", sides)

    def rock(self, at, radius, height):
        at, first, count, low, high = v(*at), len(self.triangles), 7, [], []
        turn = self.random()
        for i in range(count):
            wide = self.random(0.78, 1.15)
            out = ring(i * TAU / count + turn)
            low.append(at + out * radius * wide + Y * self.random(-0.2, 0.07) * height)
            high.append(at + out * radius * wide * self.random(0.44, 1.03) + Y * self.random(0.55, 1.02) * height + X * 0.13 * radius)
        top, bottom, middle = at + Y * height * 1.07, at - Y * 0.25 * height, at + Y * 0.4 * height
        for i in range(count):
            j = (i + 1) % count
            self.quad(low[i], high[i], high[j], low[j], "rock", 1.0, (low[i] + high[j]) / 2 - middle)
            self.triangle(high[i], top, high[j], "rock", 1.0, Y)
            self.triangle(low[i], bottom, low[j], "rock", 1.0, -Y)
        self.rocks.append((first, len(self.triangles), at, radius, height))

    def tuft(self, at, size, count=10):
        at = v(*at)
        for _ in range(count):
            out = ring(self.random(0, TAU))
            wide = np.cross(out, Y) * size * self.random(0.04, 0.13)
            foot = at + out * size * self.random(0, 0.38)
            middle = foot + (Y * 0.55 + out * self.random(0.1, 0.5)) * size
            tip = middle + (out * self.random(0.2, 0.55) + Y * self.random(-0.04, 0.55)) * size
            tint = self.random(0.58, 1.3)
            self.quad(foot - wide * 0.45, foot + wide * 0.45, middle + wide, middle - wide, "grass", tint * 0.58)
            self.triangle(middle + wide, middle - wide, tip, "grass", tint)

    def bunch(self, at, radius, count):
        for _ in range(count):
            out = ring(self.random(0, TAU))
            a = at + out * self.random(0.02, radius) + Y * self.random(-0.48, 0.48) * radius
            along = unit(out + Y * self.random(-0.75, 0.45)) * radius * self.random(0.24, 0.61)
            wide = np.cross(out, Y) * radius * self.random(0.08, 0.19)
            b = a + along * 0.59 + Y * 0.04 * radius
            self.quad(a, b + wide, a + along, b - wide, "leaf", self.random(0.48, 1.34))

    def tree(self, at, height, lean):
        at = v(*at)
        a = at + v(lean, 0.39, 0) * height
        b = a + v(-lean * 0.55, 0.32, 0.04) * height
        self.rod(at - Y * 0.35, a, height * 0.102, height * 0.064, "bark", 8)
        self.rod(a, b, height * 0.067, height * 0.044, "bark")
        self.trees.append((self.name, at, height))
        for i in range(12):
            fork = b if i % 3 else a
            out = ring(i * 2.4) * self.random(0.16, 0.4)
            elbow = fork + (out * 0.43 + Y * self.random(0.05, 0.25)) * height
            end = elbow + (out * 0.8 + Y * self.random(0.04, 0.24)) * height
            self.rod(fork, elbow, height * 0.038, height * 0.024, "bark", 6)
            self.rod(elbow, end, height * 0.026, height * 0.006, "bark", 5)
            for _ in range(4):
                twig = end + ring(self.random(0, TAU)) * height * 0.15 + Y * self.random(-0.045, 0.12) * height
                self.rod(elbow, twig, height * 0.013, height * 0.003, "bark", 4)
                self.bunch(twig, height * 0.157, 32)

    def ivy(self, at, length, count):
        at = v(*at)
        for _ in range(count):
            a = at + X * self.random(-0.9, 0.9) + Z * self.random(-0.12, 0.12)
            end, y = self.random(0.15, 1.15) * length, 0.0
            while y < end:
                b = a + v(self.random(-0.07, 0.07), -0.145, self.random(-0.025, 0.025))
                self.quad(a - X * 0.014, a + X * 0.014, b + X * 0.014, b - X * 0.014, "bark")
                along = v(self.random(-0.23, 0.23), -0.18, -0.07)
                wide = unit(np.cross(along, Z)) * self.random(0.04, 0.12)
                self.quad(a, a + along * 0.4 + wide, a + along, a + along * 0.5 - wide, "leaf", self.random(0.55, 1.7))
                a, y = b, y + 0.13

    def arch(self, at, radius, base, thick, depth):
        at, count = v(*at), 16
        middle, half = at + Y * base, Z * depth / 2
        for side in (-1, 1):
            foot = at + X * side * (radius + thick / 2)
            self.box(foot + Y * base / 2, (thick, base, depth))
            for height in (0.16, base - 0.18, base + 0.06):
                self.box(foot + Y * height, (thick + 0.28, 0.2, depth + 0.33), "trim")
        for i in range(count):
            m, b = (v(np.cos(np.pi * k / count), np.sin(np.pi * k / count), 0) for k in (i, i + 1))
            x, y, q, w = middle + m * radius, middle + b * radius, middle + m * (radius + thick), middle + b * (radius + thick)
            inward = middle - (x + y) / 2
            self.quad(x - half, x + half, y + half, y - half, "trim", 0.64, inward)
            for side in (1, -1):
                e, top = half * side, middle[1] + radius + thick
                self.quad(x + e, y + e, w + e, q + e, "trim", self.random(0.73, 1.17), e)
                self.quad(q + e, w + e, v(w[0], top, w[2] + e[2]), v(q[0], top, q[2] + e[2]), "stone", 1.0, e)
                for rim in (radius, radius + thick - 0.12):
                    z = e + Z * side * 0.12
                    aa, bb = middle + m * rim, middle + b * rim
                    cc, dd = aa + m * 0.12, bb + b * 0.12
                    self.quad(aa + z, bb + z, dd + z, cc + z, "trim", 1.24, e)
                    self.quad(aa + e, bb + e, bb + z, aa + z, "trim", 1.0, inward)
                    self.quad(cc + e, dd + e, dd + z, cc + z, "trim", 1.0, -inward)
        self.box(middle + Y * (radius + thick + 0.19), (2 * (radius + thick) + 0.12, 0.38, depth + 0.38), "trim")

    def tower(self, at, radius, height, has_roof):
        at, sides = v(*at), 16
        self.rod(at, at + Y * height, radius, radius * 0.96, "stone", sides)
        for share in (0.12, 0.49, 0.82, 0.97, 1.0):
            a = at + Y * share * height
            self.rod(a - Y * 0.24, a, radius * 0.98, radius * 1.085, "trim", sides)
            self.rod(a, a + Y * 0.22, radius * 1.085, radius * 1.085, "trim", sides)
        for i in range(sides):
            angle = (i + 0.5) * TAU / sides
            out = ring(angle)
            q = at + out * radius * 0.957 + Y * height * 0.682
            self.box(q, (0.14, height * 0.154, radius * 0.144), "opening", 0.27, angle)
            for side in (-1, 1):
                self.box(q + np.cross(out, Y) * side * 0.09 * radius, (0.16, height * 0.17, 0.09), "trim", 1, angle)
            if not has_roof and i % 2 == 0:
                tall = self.random(0.38, 1.65)
                self.box(at + out * radius * 0.91 + Y * (height + 0.21 + tall / 2), (0.52 * radius, tall, 0.39 * radius), "stone", 1, angle)
            if not has_roof and i % 3 == 0:
                self.ivy(at + out * radius * 1.07 + Y * (height + 0.3), height * 0.38, 5)
        if has_roof:
            self.rod(at + Y * (height + 0.18), at + Y * (height + 1.9 * radius), 1.17 * radius, 0.05, "slate", sides)
            self.rod(at + Y * (height + 1.86 * radius), at + Y * (height + 2.35 * radius), 0.09 * radius, 0.002, "bronze")

    def fire(self, at):
        """The brazier and its flame are two pieces, so that a fire can go out."""
        name, at = self.name, v(*at)
        self.piece("brazier" if "brazier" not in self.origins else "", at)
        self.shaft(at, 0.24, 1.05, "bronze", 8)
        bowl = at + Y * 1.06
        self.rod(bowl, bowl + Y * 0.22, 0.19, 0.45, "bronze", 8)
        self.rod(bowl + Y * 0.22, bowl + Y * 0.28, 0.45, 0.45, "iron")
        self.piece("flame" if "flame" not in self.origins else "", bowl + Y * 0.27)
        for i in range(8):
            a = bowl + ring(i * TAU / 8) * 0.16 + Y * 0.27
            height, lean, _ = self.random(0.22, 0.63), self.random(-0.11, 0.11), self.random(0.74, 1.56)
            b, c = a + Y * height * 0.46 + X * (lean - 0.037), a + Y * height * 0.8 + X * (lean + 0.019)
            self.rod(a, b, 0.124, 0.078, "flame_low", 5)
            self.rod(b, c, 0.078, 0.032, "flame_middle", 5)
            self.rod(c, c + Y * height * 0.29 + X * 0.084, 0.032, 0, "flame_tip", 4)
        self.piece(name, at)

    def pennant(self, at, width, length):
        self.rod(at - X * 0.65 * width, at + X * 0.65 * width, 0.04, 0.04, "bronze")

        def end(share):
            return at + v((share - 0.5) * width, -length * (1 - abs(share - 0.5) * 0.56), 0.12 * np.sin(share * 19) + 0.1)

        for i in range(12):
            t, q = i / 12, (i + 1) / 12
            self.quad(at + X * (t - 0.5) * width, at + X * (q - 0.5) * width, end(q), end(t), "banner", 1 + 0.15 * np.cos(i))

    def clear_rocks(self):
        """A rock that a trunk would stand in goes away."""
        gone = set()
        for number, (first, last, at, radius, height) in enumerate(self.rocks):
            for _, foot, tall in self.trees:
                away = np.hypot(at[0] - foot[0], at[2] - foot[2])
                if away < radius * 1.14 + tall * 0.11 and at[1] + height * 1.07 > foot[1] - 0.37 and at[1] - height * 0.25 < foot[1] + 0.55:
                    gone.add(number)
        removed = {i for number in gone for i in range(*self.rocks[number][:2])}
        self.rocks = [rock for number, rock in enumerate(self.rocks) if number not in gone]
        self.triangles = [x for i, x in enumerate(self.triangles) if i not in removed]

    def plant_trees(self):
        """Each trunk stands in a mound of soil, and its roots go round the rocks and past what is built."""
        stones = np.array([corners for _, material, _, _, *corners in self.triangles if material in HARD])
        for name, foot, height in self.trees:
            self.name = name
            # The tree on the gate stands 0.11 above the stone.
            reach, bottom, sides = height * 0.28, foot[1] - 0.12 if foot[1] > 3 else -1.19, 18

            def at(share, angle, lift=0.0):
                wide = reach * share * (1 + 0.12 * np.sin(angle * 3 + foot[0]) + 0.07 * np.cos(angle * 5 + foot[2]))
                return v(foot[0] + np.cos(angle) * wide, mix(foot[1] + 0.025, bottom, smooth(0.10, 1, share)) + lift, foot[2] + np.sin(angle) * wide)

            shares = (0.2, 0.38, 0.57, 0.75, 1.0)
            for i in range(sides):
                a, b = TAU * i / sides, TAU * (i + 1) / sides
                self.triangle(foot + Y * 0.025, at(0.2, a), at(0.2, b), "soil", 1, Y)
                for near, far in zip(shares, shares[1:]):
                    self.quad(at(near, a), at(far, a), at(far, b), at(near, b), "soil", 1, Y)
            for i in range(6):
                self.root(at, height, i, stones)

    def root(self, at, height, number, stones):
        for end in (0.72, 0.58, 0.45):
            for offset in (0, 0.24, -0.24, 0.43, -0.43):
                angle = TAU * number / 6 + 0.27 + offset
                if not all(self.is_free(at(mix(0.22, end, j / 12), angle, height * 0.047 * (1 - j / 12)), height * 0.03 * (1 - j / 13)) for j in range(13)):
                    continue
                a, b = at(0.22, angle, height * 0.067), at(mix(0.22, end, 0.38), angle, height * 0.027)
                c, d = at(mix(0.22, end, 0.70), angle, height * 0.011), at(end, angle, -height * 0.012)
                before = len(self.triangles)
                self.rod(a, b, height * 0.037, height * 0.024, "bark", 6)
                self.rod(b, c, height * 0.023, height * 0.012, "bark", 6)
                self.rod(c, d, height * 0.011, 0, "bark", 6)
                own = np.array([corners for _, _, _, _, *corners in self.triangles[before:]])
                close = stones[np.all((stones.min(1) <= own.max((0, 1))) & (stones.max(1) >= own.min((0, 1))), axis=1)]
                if not crosses(own, close) and not crosses(close, own):
                    return
                del self.triangles[before:]

    def is_free(self, point, radius):
        for _, _, at, wide, height in self.rocks:
            if at[1] - height * 0.25 <= point[1] + radius and point[1] - radius <= at[1] + height * 1.07 and np.hypot(at[0] - point[0], at[2] - point[2]) < wide * 1.2 + radius:
                return False
        return True


def build():
    ruin = Ruin()
    random, piece, box, rock = ruin.random, ruin.piece, ruin.box, ruin.rock
    piece("canal_bed", (0, -1.15, 17))
    box((0, -1.55, 17), (150, 0.8, 160), "paving")
    for side, name in ((-1, "cliff_left"), (1, "cliff_right")):
        piece(name, (side * 14, -1.15, 23))
        for _ in range(45):
            z = random(-12, 58)
            x = random(9, 18) + max(0, z - 22) * 0.3
            rock((side * x, -2, z), random(2.5, 6.2), random(5, 14))
    piece("far_cliffs", (0, -1.15, 80))
    for _ in range(54):
        rock((random(-80, 80), -3, random(59, 100)), random(6, 18), random(12, 36))
    piece("aqueduct", (0, -2, 44))
    for i in range(-6, 7):
        ruin.arch((i * 8.2, -2, 44), 3.43, 8, 0.67, 2.1)
    for name, at, radius, height in (("far_tower_middle", (-8, 3, 48), 3.4, 16), ("far_tower_left", (-13, 3, 49), 2.35, 11), ("far_tower_right", (19, 3, 52), 3.7, 22)):
        piece(name, at)
        ruin.tower(at, radius, height, True)
    for side, name in ((-1, "side_gate_left"), (1, "side_gate_right")):
        piece(name, (side * 7.2, -1.2, 13))
        ruin.arch((side * 7.2, -1.2, 13), 2.9, 4.85, 0.7, 2.15)
        box((side * 7.2, 8.21, 13), (7.2, 1.18, 2.1))
        box((side * 7.2, 8.86, 13), (7.22, 0.19, 2.38), "trim")
    piece("gate", (0, -1.2, 13))
    ruin.arch((0, -1.2, 13), 2.9, 4.85, 0.7, 2.15)
    for i in range(-2, 3):
        piece("gate_rubble", (0, 7.54, 13))
        for _ in range(10 if i == 1 else 4):
            x = i * 3 + random(-1, 1)
            rock((x, 7.54, random(12.3, 13.8)), random(0.45, 1.32), random(0.3, 1.1))
        piece("gate_ivy", (0, 7.7, 11.66))
        ruin.ivy((i * 3, 7.7, 11.66), random(0.75, 3.3), 12)
    piece("oak_gate", (-1.8, 7.74, 13))
    ruin.tree((-1.8, 7.74, 13), 3.9, -0.19)
    for side, hand in ((-1, "left"), (1, "right")):
        p = v(side * 3.62, -1.2, 11.89)
        piece(f"pillar_{hand}", p)
        box(p + Y * 4.52, (1.64, 9.04, 1.95))
        for y in (1.8, 2.0, 5.0, 8.64, 9.04):
            box(p + Y * y, (2.02, 0.19, 2.2), "trim")
        for x in (-0.58, 0.58):
            ruin.shaft(p + v(x, 2.2, -0.96), 0.18, 6.32, "trim")
        piece("banner" if side < 0 else "", p + v(0, 8.48, -1.14))
        ruin.pennant(p + v(0, 8.48, -1.14), 0.83, 2.77)
        piece(f"pillar_{hand}", p)
        box((side * 3.6, 0.02, 10.2), (2.12, 0.95, 2.72))
        ruin.fire((side * 3.59, 0.5, 9.68))
        for j in range(44):
            z, radius = random(2, 13), random(0.19, 1.28)
            q = v(side * random(4.9, 7.7), -0.65, z)
            piece(f"bank_rocks_{hand}", (side * 6.3, -0.65, 7.5))
            rock(q, radius, radius * random(0.7, 1.8) + 0.65)
            if j % 3 == 0:
                piece(f"bank_grass_{hand}", (side * 6.3, -0.1, 7.5))
                ruin.tuft(q + Y * (radius + 0.55), 0.6)
    for name, at, radius, height, has_roof in (("tower_broken", (6.6, -1.4, 15.9), 3.35, 15.9, False), ("tower_right", (8, -1.2, 22.5), 2.3, 18.2, True), ("tower_left", (-6.7, -1.1, 17), 2.22, 11, True)):
        piece(name, at)
        ruin.tower(at, radius, height, has_roof)
    for number, z in enumerate((17.0, 21.0, 25.0), 1):
        piece(f"vault_{number}", (0, -1, z))
        ruin.arch((0, -1, z), 2.7, 4, 0.73, 1.1)
        for side in (-1, 1):
            piece(f"vault_{number}", (0, -1, z))
            ruin.shaft((side * 2.6, 0.19, z - 0.54), 0.265, 3.1, "trim")
            box((side * 3.55, 3.9, z), (1.35, 9.4, 4.2))
            piece(f"vault_ivy_{number}", (0, 5.35, z - 0.72))
            ruin.ivy((side * 2.32, 5.35, z - 0.72), 2.17, 6)
    piece("vault_roof", (0, 6.95, 21))
    box((0, 7.7, 21), (8, 1.5, 12))
    for j in range(30):
        for side, name in ((-1, "walk_left"), (1, "walk_right")):
            piece(name, (side * 1.96, -0.825, 19.12))
            box((side * 1.96, -0.26, 11 + j * 0.56), (1.82, 1.13, 0.556), "paving", random(0.85, 1.14))
    for z in (15.65, 22.7):
        ruin.fire((-2.2, 0.31, z))
        ruin.fire((2.2, 0.31, z + 1))
    piece("pier", (-1.21, -0.65, 1.4))
    for j in range(17):
        z, height = -3.8 + j * 0.65, 0.91 - max(0, j - 8) * 0.087
        for k in range(-3, 4):
            if j >= 12 and abs(k) > 1 and random() < 0.54:
                continue
            box((k * 0.94 - 1.21, height - 0.52, z), (0.932, 1.04, 0.643), "paving", random(0.73, 1.12), random(-0.009, 0.009))
    piece("ramp", (-1.94, -0.6, 9.1))
    for i in range(8):
        box((-1.94, -0.29 + 0.047 * i, 7.3 + i * 0.51), (1.92, 0.59, 0.502), "paving")
    piece("shore_rocks", (-5.3, -0.2, 4.5))
    for _ in range(34):
        at = (random(-6.9, -3.68), -0.2, random(-1, 10))
        rock(at, random(0.5, 1.9), random(0.7, 2))
    for i, (at, height, lean) in enumerate((((-5.55, 0.86, 3.45), 7.9, 0.168), ((-6.42, 0.74, 8.1), 5.1, -0.08), ((6.64, 0.65, 5.88), 6.7, -0.26), ((4.64, 0.46, 2.4), 6.4, -0.21)), 1):
        piece(f"oak_{i}", at)
        ruin.tree(at, height, lean)
    for _ in range(144):
        z = random(0.4, 6.6)
        piece("grass_left", (-3.8, 0.55, 3.5))
        ruin.tuft((random(-4.5, -3.07), 0.55, z), random(0.26, 0.95), 8)
        piece("grass_right", (1.95, 0.56, 2.3))
        ruin.tuft((random(1.38, 2.52), 0.56, z * 0.65), random(0.19, 0.71), 7)
    piece("canal_rocks", (1.3, -0.42, 6.8))
    for _ in range(45):
        at = (random(-2.4, 5), -0.42, random(3.5, 10.1))
        rock(at, random(0.16, 0.5), random(0.26, 0.68))
    for j in range(24):
        at = v(random(-9, 13), -0.5, random(27, 41))
        piece("garden_rocks", (2, -0.5, 34))
        rock(at, random(1, 3), random(1.1, 3.2))
        if j % 4 == 0:
            foot = v(at[0], at[1] + 1.5, np.clip(at[2], 30.6, 40))
            piece(f"oak_{5 + j // 4}", foot)
            ruin.tree(foot, random(4.2, 8.4), random(-0.2, 0.14))
    for number, at in enumerate(((2.68, -0.65, 5.36), (-2.12, -0.64, 7.63), (-1.54, -0.6, 33.8))):
        at = v(*at)
        piece("crystal_post" if number == 0 else "", at)
        ruin.shaft(at, 0.41, 2.28)
        ruin.rod(at + Y * 2.27, at + Y * 2.58, 0.56, 0.31, "bronze", 8)
        piece("crystal" if number == 0 else "", at + Y * 2.62)
        ruin.rod(at + Y * 2.62, at + Y * 2.91, 0.03, 0.21, "crystal", 5)
        ruin.rod(at + Y * 2.91, at + Y * 3.53, 0.21, 0, "crystal", 5)
    ruin.clear_rocks()
    ruin.plant_trees()
    # What stands there twice or more is one piece at several places. Only its first one has a name.
    ruin.triangles = [x for x in ruin.triangles if x[0]]
    ruin.origins.pop("", None)
    return ruin


# The colours of the stone and the leaves. Each face has one, from soft spots that go through the whole ruin.


def lattice(x, y):
    x = (x * 374761393 + y * 668265263 + 7 * 2147483647) & 0xFFFFFFFF
    x = ((x ^ x >> 13) * 1274126177) & 0xFFFFFFFF
    x = ((x ^ x >> 15) * 1103515245) & 0xFFFFFFFF
    return ((x ^ x >> 16) & 65535) / 65535


def spots(x, y):
    x, y = np.asarray(x) + 1024, np.asarray(y) + 1024
    i, j = np.floor(x).astype("i8"), np.floor(y).astype("i8")
    a, b = smooth(0, 1, x - i), smooth(0, 1, y - j)
    return mix(mix(lattice(i, j), lattice(i + 1, j), a), mix(lattice(i, j + 1), lattice(i + 1, j + 1), a), b)


def colours(material, at, normal, tint):
    """Linear, one row for each face. `at` is the middle of the face as the engine sees it."""
    x, y, z = at.T
    along = x - z * 0.341
    spot = spots(along * 0.66, y * 0.77 + z * 0.412) * 0.68 + spots(x * 1.63, z * 1.17 + y) * 0.32

    def by(share, low, high):
        return mix(v(*low), v(*high), share[:, None]) * tint[:, None]

    if material in PICTURES:
        moss = spots(x * 2.8 - z * 1.21, y * 2.3 - z * 1.93) * 0.35 + spot * 0.73 + 0.11 * np.maximum(normal[:, 1], 0)
        amount = smooth(0.60, 0.83, moss - (0.095 if material == "paving" else 0)) * 0.91
        damp = (0.64 + 0.73 * spot) * (0.48 + 0.52 * smooth(0.04, 1, y))
        return by(amount, (1, 1, 1), (0.32, 0.56, 0.11)) * damp[:, None]
    if material in ("leaf", "grass"):
        green = spots(along * 3, y - z * 4) * 0.64 + spot * 0.36
        return by(green * green * 1.32, (0.019, 0.055, 0.014), (0.36, 0.43, 0.069)) * (1.26 if material == "grass" else 1)
    if material == "soil":
        grain = spots(x * 8.4 - z * 1.7, z * 7.2 + y * 3.4)
        return by(spot * 0.72 + grain * 0.28, (0.045, 0.029, 0.015), (0.19, 0.145, 0.065))
    if material in ("bronze", "iron"):
        return by(0.32 + spot, (0, 0, 0), (0.37, 0.19, 0.067))
    if material == "slate":
        return by(0.51 + 0.6 * spot, (0, 0, 0), (0.043, 0.12, 0.10))
    if material == "opening":
        return by(np.ones(len(x)), (0, 0, 0), (0.05, 0.045, 0.036))
    if material == "banner":
        from_middle = np.abs(np.abs(x) - 3.62)
        diamond = np.abs(from_middle * 1.25 + np.abs(y - 5.68) * 0.55 - 0.338)
        is_gold = (diamond < 0.035) | (from_middle > 0.363) | (from_middle < 0.019)
        return np.where(is_gold[:, None], v(0.96, 0.57, 0.13), v(0.52, 0.046, 0.016)) * (spot + 0.44)[:, None] * tint[:, None]
    return np.ones((len(x), 3))


# The pictures. Each one repeats without a seam only as far as its bricks do, as the ruin always had it.


def grid(x, y):
    with np.errstate(over="ignore"):
        return (scrambled(x.astype("i8").astype("u4") * np.uint32(0x7FEB352D) + y.astype("i8").astype("u4") * np.uint32(1082633) + np.uint32(4339)) >> np.uint32(8)) / 2**24


def noise(x, y):
    i, j = np.floor(x), np.floor(y)
    a, b = x - i, y - j
    a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b)
    return mix(mix(grid(i, j), grid(i + 1, j), a), mix(grid(i, j + 1), grid(i + 1, j + 1), a), b)


def clouds(x, y, octaves=5):
    total, share = 0, 0.52
    for _ in range(octaves):
        total = total + share * noise(x, y)
        x, y, share = 1.56 * x - 1.34 * y + 19, 1.34 * x + 1.56 * y + 1, share / 2
    return total


def picture(material):
    j, i = np.mgrid[:TILE, :TILE]
    x, y = i / TILE, j / TILE
    grain, wide, fine = grid(i, j), clouds(x * 16, y * 16), clouds(97 + x * 59, 111 + y * 59, 4)
    light = 0.27 + (wide - 0.5) * 0.38 + (fine - 0.5) * 0.39 + (grain - 0.5) * 0.15
    colour = np.broadcast_to(v(0.92, 0.86, 0.68), (TILE, TILE, 3))
    if material in ("stone", "paving"):
        rows, columns, scale = (8, 7, 1.0) if material == "paving" else (12, 6, 0.5)
        yy = rows * y + (fine - 0.5) * 0.125
        row = np.floor(yy)
        xx = columns * x + 0.5 * (row.astype(int) & 1) + (wide - 0.5) * 0.086
        own, a, b = grid(np.floor(xx), row), xx - np.floor(xx), yy - row
        light = light * (0.65 + own * 0.64)
        edge = np.minimum(np.minimum(a, 1 - a), np.minimum(b, 1 - b) * scale)
        light = light * (0.28 + 0.72 * smooth(0.006, 0.042, edge))
        light = np.where(np.minimum(a, (1 - b) * scale) < 0.055, light * 1.27, light)
        light = np.where(np.minimum(1 - a, b * scale) < 0.048, light * 0.59, light)
        colour = mix(v(0.62, 0.69, 0.61), v(1, 0.89, 0.68), own[..., None])
    elif material == "trim":
        a, b = 9 * x % 1, 9 * y % 1
        k = np.abs(np.abs(a - 0.5) + np.abs(b - 0.5) - 0.29)
        light, colour = light * (0.95 + 0.32 * smooth(0.04, 0, k) - 0.36 * smooth(0.05, 0, np.abs(k - 0.064))), v(1.04, 0.91, 0.68)
    elif material == "rock":
        q = clouds(7 * x, 19 * y)
        light, colour = light * (0.38 + 0.79 * q + 0.19 * np.cos(65 * q)), v(0.77, 0.79, 0.68)
    elif material == "bark":
        q = clouds(90 * x, 7 * y)
        light, colour = light * (0.1 + 0.75 * q + 0.16 * np.sin(q * 28)), v(0.68, 0.5, 0.31)
    return (colour * np.maximum(0.024, light)[..., None]).clip(0, 1)


def bumps(colour, strength):
    """A normal map from the light of the picture: what is dark lies deep. `strength` is the depth in pixels between black and white."""
    height = np.sqrt(colour.mean(2))
    height = sum(np.roll(height, (a, b), (0, 1)) * w for a, b, w in ((0, 0, 0.4), (1, 0, 0.15), (-1, 0, 0.15), (0, 1, 0.15), (0, -1, 0.15))) * strength
    # Green points up on the picture, and the rows go down.
    normal = np.dstack([np.roll(height, 1, 1) - np.roll(height, -1, 1), np.roll(height, -1, 0) - np.roll(height, 1, 0), np.full(height.shape, 2.0)])
    return normal / np.linalg.norm(normal, axis=2, keepdims=True) * 0.5 + 0.5


def save(path, colour):
    Image.fromarray(np.round(colour * 255).astype("u1")).save(path)


def on_screen(colour):
    return np.where(colour < 0.0031308, 12.92 * colour, 1.055 * np.maximum(colour, 1e-9) ** (1 / 2.4) - 0.055)


BUMPS = {"stone": 7.0, "paving": 7.0, "trim": 5.0, "rock": 6.0, "bark": 6.0}
# How rough, how metallic, and for thin things the share of the sun that comes through.
SURFACES = {"bronze": (0.5, 0.35, 0), "iron": (0.6, 0.35, 0), "leaf": (0.65, 0, 0.45), "grass": (0.65, 0, 0.45), "banner": (0.8, 0, 0.3)}
LIGHTS = {"flame_low": (1.0, 0.56, 0.085), "flame_middle": (1.0, 0.42, 0.045), "flame_tip": (0.72, 0.21, 0.02), "crystal": (0.02, 0.55, 1.0)}


def material_row(name, is_sheet, number_of_picture):
    roughness, metal, through = SURFACES.get(name, (0.85, 0, 0))
    row = {"name": name, "pbrMetallicRoughness": {"roughnessFactor": roughness, "metallicFactor": metal}}
    if name in LIGHTS:
        row["pbrMetallicRoughness"]["baseColorFactor"] = [0, 0, 0, 1]
        row["emissiveFactor"] = LIGHTS[name]
    if name in PICTURES:
        row["pbrMetallicRoughness"]["baseColorTexture"] = {"index": number_of_picture}
        row["normalTexture"] = {"index": number_of_picture + 1}
    if is_sheet:
        row["doubleSided"] = True
    if through:
        row["extensions"] = {"KHR_materials_diffuse_transmission": {"diffuseTransmissionFactor": through}}
    return row


def write(folder, name, origin, triangles):
    blob, views, accessors, primitives, materials, images = bytearray(), [], [], [], [], []

    def add(array, kind, bounds=False):
        data = np.ascontiguousarray(array, "<f4").tobytes()
        views.append({"buffer": 0, "byteOffset": len(blob), "byteLength": len(data)})
        blob.extend(data)
        accessors.append({"bufferView": len(views) - 1, "componentType": 5126, "count": len(array), "type": kind})
        if bounds:
            accessors[-1] |= {"min": array.min(0).tolist(), "max": array.max(0).tolist()}
        return len(accessors) - 1

    groups = {}
    for triangle in triangles:
        groups.setdefault((triangle[1], triangle[3]), []).append(triangle)
    for (material, is_sheet), rows in sorted(groups.items()):
        # The mirror in z turns each triangle round.
        corners = np.array([[a, c, b] for *_, a, b, c in rows]) * v(1, 1, -1)
        normal = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
        normal /= np.linalg.norm(normal, axis=1, keepdims=True)
        points = corners.reshape(-1, 3)
        attributes = {"POSITION": add((points - origin * v(1, 1, -1)).astype("<f4"), "VEC3", True), "NORMAL": add(normal.repeat(3, 0), "VEC3")}
        if material not in LIGHTS:
            tint = np.array([row[2] for row in rows], float)
            attributes["COLOR_0"] = add(colours(material, corners.mean(1), normal, tint).clip(0, 1).repeat(3, 0), "VEC3")
        if material in PICTURES:
            size, side = np.abs(normal).repeat(3, 0), PERIODS.get(material, PERIOD)
            is_flat = size[:, 1] > np.maximum(size[:, 0], size[:, 2])
            across = np.where(~is_flat & (size[:, 0] > size[:, 2]), -points[:, 2], points[:, 0])
            attributes["TEXCOORD_0"] = add(np.column_stack([across, np.where(is_flat, -points[:, 2], points[:, 1])]) / side, "VEC2")
            images += [{"uri": f"{material}_colour.png"}, {"uri": f"{material}_bumps.png"}]
        materials.append(material_row(material, is_sheet, len(images) - 2))
        primitives.append({"attributes": attributes, "material": len(materials) - 1})
    (folder / f"{name}.bin").write_bytes(blob)
    file = {
        "asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"name": name, "mesh": 0}], "meshes": [{"primitives": primitives}],
        "buffers": [{"uri": f"{name}.bin", "byteLength": len(blob)}], "bufferViews": views, "accessors": accessors, "materials": materials,
    }
    if images:
        file |= {"images": images, "textures": [{"source": i} for i in range(len(images))]}
    (folder / f"{name}.gltf").write_text(json.dumps(file))


def main(folder):
    folder = Path(folder)
    for material in PICTURES:
        colour = picture(material)
        save(folder / f"{material}_colour.png", on_screen(colour))
        save(folder / f"{material}_bumps.png", bumps(colour, BUMPS[material]))
    ruin, pieces = build(), {}
    for triangle in ruin.triangles:
        pieces.setdefault(triangle[0], []).append(triangle)
    for name, triangles in pieces.items():
        write(folder, name, ruin.origins[name], triangles)
    print(f"{len(pieces)} pieces, {len(ruin.triangles)} triangles")


if __name__ == "__main__":
    main(sys.argv[1])
