"""Measures the speech channel in the files that `tunes --record` writes: python3 samples/tunes/measure.py [FOLDER]

It prints each number with its limit and PASS or FAIL. The status is 1 when one of them fails. A cue is the frame of the file at which the
game made the call, so the times from a call hold the block and the limiter of the mixer too. The limits are those of the speech channel in
`docs/guide/saves_and_sound.md`. No source for the lengths and the levels at which the script looks.
"""
import math
import struct
import sys
import wave
from pathlib import Path

RATE = 48000
BLOCK = 128
STEP = 800  # STEP_FRAMES in speech.blood
LATENCY = 208  # mixer.LATENCY_FRAMES
FULL = 32767.0

failures = 0


def report(name, value, limit, is_right):
    global failures
    failures += not is_right
    print(f"{'PASS' if is_right else 'FAIL'}  {name}: {value} (limit: {limit})")


def ms(frames):
    return f"{1000 * frames / RATE:.1f} ms"


def read(path):
    with wave.open(str(path)) as file:
        assert (file.getframerate(), file.getnchannels(), file.getsampwidth()) == (RATE, 2, 2), path
        data = file.readframes(file.getnframes())
    return struct.unpack(f"<{len(data) // 2}h", data)[::2]


def read_cues(path):
    cues = {}
    for line in path.read_text().splitlines():
        name, frame, value = line.split()
        cues.setdefault(name, []).append((int(frame), float(value)))
    return cues


def is_same(sound, at, line, first, count):
    """If the sound from `at` on is the line from `first` on."""
    return all(sound[at + i] == line[first + i] for i in range(count))


def find(sound, line, start, span=RATE // 2):
    """The frame of the sound where the line begins, at most `span` frames after `start`. A later part finds it, so a fault at its begin still counts."""
    for at in range(start, start + span):
        if is_same(sound, at + 4000, line, 4000, 4000):
            return at
    sys.exit(f"FAIL  the line does not begin after frame {start}")


def first_change(sound, line, begin, frame):
    """The first frame from `frame` on that is not the frame of the line."""
    while frame - begin < len(line) and sound[frame] == line[frame - begin]:
        frame += 1
    return frame


def fit_fade(sound, line, begin, first, last):
    """The frame where the gain of the line is 0, from the straight line that fits its gain best."""
    a = b = c = d = e = 0.0
    for frame in range(first, last):
        weight = float(line[frame - begin]) ** 2
        x = frame - first
        product = float(sound[frame]) * line[frame - begin]
        a, b, c, d, e = a + weight, b + weight * x, c + weight * x * x, d + product, e + product * x
    slope = (a * e - b * d) / (a * c - b * b)
    return first - (d - slope * b) / a / slope


def ratios(sound, alone, begin, count):
    """The gain of each block against the sound without speech. A block that is too quiet has none."""
    result = []
    for k in range(count):
        first = begin + k * BLOCK
        power = sum(x * x for x in alone[first:first + BLOCK])
        product = sum(x * y for x, y in zip(sound[first:first + BLOCK], alone[first:first + BLOCK]))
        result.append(product / power if power > 100 * 100 * BLOCK else None)
    return result


def time_to(gains, goal):
    """How many frames until the gain has reached the goal, to half a percent, and stays there. A quiet block proves nothing, so it counts as late."""
    late = [k for k, gain in enumerate(gains) if gain is not None and abs(gain - goal) > 0.005]
    reached = late[-1] + 1 if late else 0
    while reached < len(gains) and gains[reached] is None:
        reached += 1
    return (reached + 1) * BLOCK


def main():
    folder = Path(sys.argv[1] if len(sys.argv) > 1 else "samples/tunes/out/speech")
    lines = [read(folder / f"line_{i}.wav") for i in range(1, 5)]
    sound, cues = read(folder / "speech.wav"), read_cues(folder / "speech.txt")
    at = {name: values[0][0] for name, values in cues.items()}

    first = find(sound, lines[0], at["first"], span=at["second"] - at["first"])
    wrong = sum(sound[first + i] != sample for i, sample in enumerate(lines[0]))
    report("line 1 in pieces, samples that differ from the whole line", wrong, "0", wrong == 0)
    # The last piece comes one step before the three quiet seconds.
    handed = at["second"] - 3 * RATE - STEP - at["first"]
    report("line 1 begins before its last piece comes", f"{ms(first - at['first'])} against {ms(handed)}", "earlier", first - at["first"] < handed)

    taken = cues["second"][0][1]
    report("speech that waits after 5 s were given", f"{taken / RATE:.3f} s", "4 s", taken == 4 * RATE)
    left = [value for _, value in cues["left"]]
    report("speech left, read at once and after 1 s", f"{left[0]:.3f} s and {left[1]:.3f} s", "4 s and 3 s", left == [4.0, 3.0])

    second = find(sound, lines[1], at["second"])
    fade = first_change(sound, lines[1], second, second)
    silent = fade
    while any(sound[silent:silent + 1000]):
        silent += 1
    speaking = silent
    while speaking < len(sound) and sound[speaking] == 0:
        speaking += 1
    whole = speaking + RATE // 10
    begin = next((whole - i for i in range(len(lines[1]) - 4000) if is_same(sound, whole, lines[1], i, 4000)), None) if whole + 4000 < len(sound) else None
    if begin is None:
        sys.exit("FAIL  the line does not go on after the pause")
    stop = fit_fade(sound, lines[1], second, fade + 64, silent - 64)
    resume = fit_fade(sound, lines[1], begin, speaking + 64, speaking + 900)
    report("pause, from the call to silence", ms(stop - at["pause"]), "30 ms", stop - at["pause"] <= 0.03 * RATE)
    report("pause, the fade alone", ms(stop - fade), "30 ms", stop - fade <= 0.03 * RATE)
    lost = round(resume - begin) - round(stop - second)
    report("samples lost (+) or repeated (-) in the pause", lost, "0", lost == 0)

    cut = first_change(sound, lines[1], begin, whole)
    third = find(sound, lines[2], at["cut"])
    if third < cut + 3 * BLOCK:
        sys.exit(f"FAIL  the next line begins {ms(cut - third)} before the old one begins to fade")
    end = fit_fade(sound, lines[1], begin, cut + 64, third - 64)
    report("cut, from the call to silence", ms(end - at["cut"]), "50 ms", end - at["cut"] <= 0.05 * RATE)
    report("cut, the fade alone", ms(end - cut), "50 ms", end - cut <= 0.05 * RATE)
    report("next line, frames after the end of the old one", third - round(end), "0 or more", third >= round(end))
    wrong = sum(sound[third + i] != sample for i, sample in enumerate(lines[2]))
    report("next line, samples that hold something of the old one", wrong, "0", wrong == 0)

    length = len(lines[0])
    takes = [sound]
    for name, percent in (("music", 42), ("ambience", 55)):
        heard, alone = read(folder / f"{name}.wav"), read(folder / f"{name}_alone.wav")
        takes.append(heard)
        before = sum(x != y for x, y in zip(heard[:first], alone[:first]))
        report(f"{name} before the line, samples that differ from {name} alone", before, "0", before == 0)
        under = ratios(heard, alone, first, length // BLOCK)
        held = [gain for gain in under[RATE // 5 // BLOCK:] if gain is not None]
        level = 100 * sum(held) / len(held)
        report(f"{name} under the line", f"{level:.2f} %", f"{percent} %, to half a percent", round(level) == percent)
        fall = time_to(under, percent / 100)
        report(f"{name} falls", ms(fall), "200 ms", fall <= 0.2 * RATE)
        after = ratios(heard, alone, first + length, (at["second"] - first - length) // BLOCK)
        rise = time_to(after, 1.0)
        report(f"{name} comes back", ms(rise), "700 ms", rise <= 0.7 * RATE)

    mix = read(folder / "all.wav")
    apart = max(abs(x - sum(parts)) for x, *parts in zip(mix, *takes))
    report("speech, music and ambience at once, greatest difference from the sum of the three files", apart, "2 steps, from the rounding of four files", len(mix) == len(sound) and apart <= 2)

    greatest = 0.0
    for frame, value in cues["loudness"]:
        # The game reads the last 512 frames that the mixer has made. The file has them later, because the limiter looks ahead.
        last = -(-frame // BLOCK) * BLOCK + LATENCY
        if last >= 512 + LATENCY and last <= at["fourth"]:
            power = sum(x * x for x in sound[last - 512:last]) / 512
            greatest = max(greatest, abs(math.sqrt(power) / FULL - value))
    top = max(value for _, value in cues["loudness"])
    report(f"loudness that the game reads (up to {top:.3f}), greatest difference from the file", f"{greatest:.6f}", "one step of the file, 0.000031", greatest <= 1 / FULL)

    # It begins with the next block of the mixer.
    fourth = -(-at["fourth"] // BLOCK) * BLOCK + LATENCY
    power = sum(x * x for x in lines[3])
    level = 100 * sum(x * y for x, y in zip(sound[fourth:], lines[3])) / power
    report("line 4 with the volume of the channel at 50 %", f"{level:.2f} %", "50 %, to half a percent", round(level) == 50)
    return 1 if failures else 0


sys.exit(main())
