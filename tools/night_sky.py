#!/usr/bin/env -S uv run -q --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "pillow"]
# ///
"""Makes the stars and the moon of the night sky: uv run --with numpy --with pillow python -I tools/night_sky.py SOURCES

SOURCES is a folder with two files that anybody can download:
- bsc5.dat.gz, the Yale Bright Star Catalogue, 5th revised edition (Hoffleit and Warren 1991), http://tdc-www.harvard.edu/catalogs/bsc5.html
- lroc_color_poles_2k.tif from the CGI Moon Kit, NASA's Scientific Visualization Studio, https://svs.gsfc.nasa.gov/4720

It writes assets/sky/stars.bin and assets/sky/moon.png. `NightSky` in modules/rendering/flat_renderer/night_sky.blood reads both.

stars.bin has 8 bytes for each star, the brightest one first, with the lowest byte of a number first:
- 2 bytes: right ascension of J2000, where 65536 is the whole circle
- 2 bytes: declination of J2000 with a sign, where 32767 is the pole in the north
- 1 byte: visual magnitude, as 0.04 times the byte minus 1.6
- 3 bytes: red, green and blue in linear light, where the largest is 255

moon.png is the side of the moon that the earth sees, from far away, with its north up. The mean of the disc is 0.25 in linear light.
"""
import gzip
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image

OUTPUT = Path(__file__).resolve().parent.parent / "assets" / "sky"
# The disc is 0.52 degrees wide. With a field of view of 10 degrees that is 112 of 2160 pixels.
MOON_SIZE = 256
MOON_SAMPLES = 4
MOON_MEAN = 0.25


def star_temperature(color_index):
    """Kelvin from B-V: Ballesteros 2012, "New insights into black bodies", equation 14."""
    return 4600 * (1 / (0.92 * color_index + 1.7) + 1 / (0.92 * color_index + 0.62))


def black_body_color(kelvin):
    """Linear sRGB with 1 for the largest channel: the cubic splines of Kang and others 2002, "Design of advanced color temperature control system for HDTV applications"."""
    t = min(max(kelvin, 1667.0), 25000.0)
    if t <= 4000:
        x = -0.2661239e9 / t**3 - 0.2343589e6 / t**2 + 0.8776956e3 / t + 0.179910
    else:
        x = -3.0258469e9 / t**3 + 2.1070379e6 / t**2 + 0.2226347e3 / t + 0.240390
    if t <= 2222:
        y = -1.1063814 * x**3 - 1.34811020 * x**2 + 2.18555832 * x - 0.20219683
    elif t <= 4000:
        y = -0.9549476 * x**3 - 1.37418593 * x**2 + 2.09137015 * x - 0.16748867
    else:
        y = 3.0817580 * x**3 - 5.87338670 * x**2 + 3.75112997 * x - 0.37001483
    xyz = np.array([x / y, 1.0, (1 - x - y) / y])
    to_rgb = np.array([[3.2406, -1.5372, -0.4986], [-0.9689, 1.8758, 0.0415], [0.0557, -0.2040, 1.0570]])
    rgb = np.maximum(to_rgb @ xyz, 0)
    return rgb / rgb.max()


def number(text):
    return float(text) if text.strip() else None


def make_stars(path):
    stars = []
    without_color = 0
    for row in gzip.open(path, "rt", encoding="latin-1"):
        magnitude = number(row[102:107])
        # 14 entries are novae and other things that the catalogue has removed. They have no place.
        if not row[75:77].strip() or magnitude is None:
            continue
        right_ascension = 15 * (float(row[75:77]) + float(row[77:79]) / 60 + float(row[79:83]) / 3600)
        declination = float(row[84:86]) + float(row[86:88]) / 60 + float(row[88:90]) / 3600
        if row[83] == "-":
            declination = -declination
        color_index = number(row[109:114])
        if color_index is None:
            without_color += 1
            color_index = 0.65  # Like the sun.
        stars.append((magnitude, right_ascension, declination, black_body_color(star_temperature(color_index))))
    stars.sort(key=lambda star: star[:3])
    with open(OUTPUT / "stars.bin", "wb") as out:
        for magnitude, right_ascension, declination, color in stars:
            step = min(max(round((magnitude + 1.6) / 0.04), 0), 255)
            out.write(struct.pack("<HhB3B", round(right_ascension / 360 * 65536) % 65536, round(declination / 90 * 32767), step, *(round(255 * channel) for channel in color)))
    print(f"{len(stars)} stars, {without_color} of them without a colour index")


def to_linear(value):
    return np.where(value <= 0.04045, value / 12.92, ((value + 0.055) / 1.055) ** 2.4)


def to_srgb(value):
    return np.where(value <= 0.0031308, value * 12.92, 1.055 * np.maximum(value, 0) ** (1 / 2.4) - 0.055)


def make_moon(path):
    # The map has longitude 0, the middle of the near side, in its own middle.
    source = to_linear(np.asarray(Image.open(path).convert("RGB"), float) / 255)
    height, width, _ = source.shape
    side = MOON_SIZE * MOON_SAMPLES
    across = (np.arange(side) + 0.5) / side * 2 - 1
    x, y = np.meshgrid(across, -across)
    distance = np.hypot(x, y)
    # What lies outside takes the colour of the edge, so that the smaller copies of the picture stay clean.
    shrink = np.minimum(1, 0.999 / np.maximum(distance, 1e-9))
    x, y = x * shrink, y * shrink
    longitude, latitude = np.arctan2(x, np.sqrt(np.maximum(1 - x * x - y * y, 0))), np.arcsin(y)
    column = np.clip(((longitude / (2 * np.pi) + 0.5) * width).astype(int), 0, width - 1)
    row = np.clip(((0.5 - latitude / np.pi) * height).astype(int), 0, height - 1)
    disc = source[row, column]
    inside = distance <= 1
    disc *= MOON_MEAN / (disc[inside] @ np.array([0.2126, 0.7152, 0.0722])).mean()
    small = disc.reshape(MOON_SIZE, MOON_SAMPLES, MOON_SIZE, MOON_SAMPLES, 3).mean(axis=(1, 3))
    print(f"moon: the brightest channel is {small.max():.2f}, and {(small > 1).any(axis=2).mean():.4f} of the pixels are cut at 1")
    Image.fromarray((np.clip(to_srgb(np.minimum(small, 1)), 0, 1) * 255 + 0.5).astype(np.uint8)).save(OUTPUT / "moon.png", optimize=True)


def main():
    sources = Path(sys.argv[1])
    OUTPUT.mkdir(parents=True, exist_ok=True)
    make_stars(sources / "bsc5.dat.gz")
    make_moon(sources / "lroc_color_poles_2k.tif")


main()
