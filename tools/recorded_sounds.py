"""Prepare reduced CC0 effects and seamless loops for the four sample scenes."""

from array import array
from math import cos, pi, sin
from pathlib import Path
import subprocess
import sys
import wave
from zipfile import ZipFile


ENGINE = Path(__file__).resolve().parents[1]
SOURCES = Path.home() / ".local/share/hemoglobine/sources/sounds"
BREAK = "75-cc0-breaking-falling-hit-sfx"
WAVE = "wave_01_cc0-18363__jasinski__alkaibeach.flac"

# Scene, name, source directory, original file, sample rate, start,
# seconds to retain before crossfading (zero takes all), overlap in seconds.
SOUNDS = [
    ("room", "door-open", "100-cc0-sfx", "door_open.ogg", 16000, 0, 0, 0),
    ("room", "door-close", "100-cc0-sfx", "door_close_01.ogg", 16000, 0, 0, 0),
    ("outpost", "wood", BREAK, "bfh1_wood_hit_01.ogg", 16000, 0, 0, 0),
    ("outpost", "stone", BREAK, "bfh1_rock_hit_01.ogg", 16000, 0, 0, 0),
    ("outpost", "break", BREAK, "bfh1_wood_breaking_01.ogg", 16000, 0, 0, 0),
    ("outpost", "rubble", BREAK, "bfh1_rock_breaking_01.ogg", 16000, 0, 0, 0),
    ("forest", "trees", "forest-ambience", "Forest_Ambience.mp3", 22050, 6, 13, 1),
    ("forest", "rain", "rain-loopable", "1.ogg", 22050, 3, 10, 1),
    ("forest", "shore", "beach-ocean-waves", WAVE, 22050, 0, 4, 0.5),
    ("mountains", "wind", "wind", "wind/Wind.ogg", 16000, 0.2, 6, 0.5),
]


def source(folder, name):
    expected = f"https://opengameart.org/content/{folder}"
    directory = SOURCES / folder
    note = (directory / "SOURCE.txt").read_text().splitlines()
    if note != [expected, "CC0 1.0"]:
        raise ValueError(f"Check the licence in {directory}/SOURCE.txt")
    if (directory / name).is_file():
        return (directory / name).read_bytes(), name, expected
    archive, = directory.glob("*.zip")
    with ZipFile(archive) as files:
        return files.read(name), f"{archive.name} / {name}", expected


def convert(data, rate, start, duration, overlap):
    args = ["ffmpeg", "-v", "error", "-i", "pipe:0", "-ac", "1", "-ar", str(rate),
            "-af", "highpass=f=40", "-f", "f32le", "pipe:1"]
    raw = subprocess.run(args, input=data, stdout=subprocess.PIPE, check=True).stdout
    samples = array("f", raw)
    if sys.byteorder == "big":
        samples.byteswap()
    first = round(rate * start)
    count = round(rate * duration) if duration else len(samples) - first
    if count <= 0 or first + count > len(samples):
        raise ValueError("Recording is shorter than the selected excerpt")
    samples = samples[first:first + count]
    if overlap:
        n = round(rate * overlap)
        # Start at the first sample of the tail. Its immediate predecessor
        # will be the last sample after trimming the overlapping tail.
        for i in range(n):
            a = i * pi / (2 * (n - 1))
            samples[i] = cos(a) * samples[-n + i] + sin(a) * samples[i]
        del samples[-n:]
    else:
        n = min(len(samples) // 2, rate // 500)
        for i in range(n):
            samples[i] *= i / n
            samples[-1 - i] *= i / n
    gain = 0.8 * 32767 / max(abs(x) for x in samples)
    pcm = array("h", (round(x * gain) for x in samples))
    if sys.byteorder == "big":
        pcm.byteswap()
    return pcm.tobytes()


def main():
    notes = {}
    for scene, name, folder, member, rate, start, duration, overlap in SOUNDS:
        data, original, url = source(folder, member)
        pcm = convert(data, rate, start, duration, overlap)
        output = ENGINE / "samples" / scene / "assets/sounds"
        output.mkdir(parents=True, exist_ok=True)
        with wave.open(str(output / f"{name}.wav"), "wb") as audio:
            audio.setparams((1, 2, rate, 0, "NONE", ""))
            audio.writeframes(pcm)
        edit = f"{duration} s from {start} s, {overlap} s overlap" if overlap else "Full effect, 2 ms edge fades"
        notes.setdefault(output, []).append(f"| `{name}.wav` | [{folder}]({url}) | `{original}` | {rate} Hz | {edit} |")
    for output, rows in notes.items():
        lines = [
            "# Recorded sounds", "",
            "Each source folder identifies its OpenGameArt page and [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) in `SOURCE.txt`.", "",
            "| Sample | Source | Original file | Rate | Edit |",
            "|---|---|---|---|---|", *rows, "",
            "The conversion mixes down to mono, attenuates frequencies below 40 Hz with a high-pass filter and sets the peak to 80% before writing 16-bit PCM. Overlaps use an equal-power crossfade.", "",
            "To rebuild from `~/.local/share/hemoglobine/sources/sounds`, use `python3 -I tools/recorded_sounds.py` from the engine root with FFmpeg on the path.", "",
        ]
        (output / "SOURCES.md").write_text("\n".join(lines))


def inspect():
    """Read only the checked-in PCM files. No source archive or audio device needed."""
    for scene, name, _, _, rate, *_ in SOUNDS:
        path = ENGINE / "samples" / scene / "assets/sounds" / (name + ".wav")
        with wave.open(str(path), "rb") as clip:
            if (clip.getnchannels(), clip.getsampwidth(), clip.getframerate()) != (1, 2, rate):
                raise ValueError(f"Unexpected format in {path}")
            frames = clip.getnframes()
            raw = clip.readframes(frames)
            if frames == 0 or len(raw) != 2 * frames:
                raise ValueError(f"Empty or truncated recording in {path}")
        pcm = array("h", raw)
        if sys.byteorder != "little":
            pcm.byteswap()
        peak = max(map(abs, pcm))
        if peak == 0 or peak >= 32767:
            raise ValueError(f"Silent or clipped data in {path}")
        if f"`{path.name}`" not in (path.parent / "SOURCES.md").read_text():
            raise ValueError(f"Missing source note for {path}")
        print(f"{scene}/{path.name}  {frames} frames  {rate} Hz  peak {peak}")
    print(f"Read {len(SOUNDS)} recordings")


if __name__ == "__main__":
    if sys.argv[1:] == ["--inspect"]:
        inspect()
    elif sys.argv[1:]:
        raise SystemExit("Usage: recorded_sounds.py [--inspect]")
    else:
        main()
