"""Measures how Tunes decodes and plays one Ogg Vorbis file. Start it in the top folder of the engine:

    python3 samples/tunes/measure_ogg.py samples/tunes/out/tunes SONG.ogg [--refused FILE WORDS]...

It runs `--decode` and `--play` of the program without a device. The file needs 4 s or more. Each line has a number, its limit and PASS or FAIL.
`--refused` names one more file that must not play, with words of the reason."""
import array
import re
import shutil
import struct
import subprocess
import sys
import time
from pathlib import Path

OUT = Path("samples/tunes/out/ogg")
# `REGION` and `JUMP_TIME` of ogg.blood.
REGION_FIRST, REGION_FRAMES = 100_000, 50_001
JUMP_TIME, STEP = 2.5, 1 / 60
# Half a step of 16-bit sound.
HALF_STEP = 0.5 / 32768
failures = 0


def report(name, value, limit, passes, unit=""):
    global failures
    failures += not passes
    print(f"{'PASS' if passes else 'FAIL'}  {name}: {value}{unit} (limit: {limit}{unit})")


def run(*words):
    done = subprocess.run([str(word) for word in words], capture_output=True, text=True)
    return done.returncode, done.stderr.strip()


def pages(data):
    at = 0
    while at + 27 <= len(data):
        assert data[at:at + 4] == b"OggS", f"no page at byte {at}"
        count = data[at + 26]
        size = 27 + count + sum(data[at + 27:at + 27 + count])
        yield data[at:at + size]
        at += size


def read_wav(path):
    """The kind of the samples, the rate, the channels and the samples."""
    data = path.read_bytes()
    kind, channels, rate = struct.unpack_from("<HHI", data, 20)
    samples = array.array("f" if kind == 3 else "h")
    samples.frombytes(data[44:44 + struct.unpack_from("<I", data, 40)[0]])
    return kind, rate, channels, samples


def largest_difference(one, two):
    return 0 if one == two else max(abs(a - b) for a, b in zip(one, two))


def measure_decode(tunes, song):
    wavs = [OUT / "decoded.wav", OUT / "decoded_again.wav"]
    for wav in wavs:
        began = time.monotonic()
        code, words = run(tunes, "--decode", song, wav)
        if code:
            sys.exit(f"FAIL  {words}")
    print(f"      the second decode took {time.monotonic() - began:.2f} s with the start of the program")
    one, two = (wav.read_bytes() for wav in wavs)
    report("bytes that differ between two decodes", sum(a != b for a, b in zip(one, two)) + abs(len(one) - len(two)) if one != two else 0, 0, one == two)
    _, rate, channels, samples = read_wav(wavs[0])
    # The last page of a stream holds its number of frames (Vorbis I specification, A.2). The song is one stream.
    last_page = list(pages(song.read_bytes()))[-1]
    wanted, = struct.unpack_from("<q", last_page, 6)
    report("frames", len(samples) // channels, wanted, len(samples) == wanted * channels)
    if shutil.which("ffmpeg"):
        raw = OUT / "ffmpeg.f32"
        # `vorbis` is the decoder of ffmpeg itself, not libvorbis.
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-c:a", "vorbis", "-i", str(song), "-f", "f32le", str(raw)], check=True)
        other = array.array("f", raw.read_bytes())
        difference = max((abs(a - b) for a, b in zip(samples, other)), default=1.0)
        report("largest difference to the decoder of ffmpeg", f"{difference:.3g}", f"{HALF_STEP:.3g}", len(other) == len(samples) and difference <= HALF_STEP)
    else:
        print("      not measured, because there is no ffmpeg: the difference to another decoder")
    return wavs[0], rate, wanted


def measure_play(tunes, song, decoded, rate, frames):
    for source, folder in ((song, OUT / "as_ogg"), (decoded, OUT / "as_wav")):
        code, words = run(tunes, "--play", source, folder)
        if code:
            sys.exit(f"FAIL  {words}")
        if source == song:
            position = float(re.search(r"it is at ([\d.]+) s", words).group(1))
    # The WAV file takes the way of today, through the decoder of the system, with the same samples.
    for take in ("whole", "jump", "region"):
        one, two = (read_wav(OUT / folder / f"{take}.wav")[3] for folder in ("as_ogg", "as_wav"))
        report(f"{take}: largest difference between the Ogg file and its WAV file, in steps of 16 bits", largest_difference(one, two), 0, one == two and any(one))
    report("place 0.2 s after a jump to 2.5 s", round(position, 3), f"{JUMP_TIME} to {JUMP_TIME + 0.2 + STEP:.3f}", JUMP_TIME < position <= JUMP_TIME + 0.2 + STEP, " s")
    if rate != 48000:
        print(f"      not measured at {rate} Hz: the seam against the first turn, because a turn is no whole number of frames of the output")
        return
    # Each turn repeats the one before it to the sample, so there is neither a gap nor a lost frame at the seam.
    for take, begin, length in (("whole", 0, frames), ("region", REGION_FIRST, REGION_FRAMES)):
        sound = read_wav(OUT / "as_ogg" / f"{take}.wav")[3]
        first = next(i for i, sample in enumerate(sound) if sample) // 2 * 2 + 2 * begin
        one, two = sound[first:len(sound) - 2 * length], sound[first + 2 * length:]
        turns = (len(sound) - first) / (2 * length)
        report(f"{take}: largest difference of a turn to the turn before, over {turns:.2f} turns, in steps of 16 bits", largest_difference(one, two), 1, turns > 2 and any(one) and largest_difference(one, two) <= 1)


def measure_refusals(tunes, song, more):
    data = song.read_bytes()
    damaged = bytearray(data)
    damaged[len(data) // 2] ^= 0xFF
    made = {"cut_off.ogg": (data[:len(data) * 6 // 10], "cut off"), "empty.ogg": (b"", "empty"), "damaged.ogg": (bytes(damaged), "damaged"), "text.ogg": (b"no music\n" * 100, "no Ogg file")}
    made["partial_chain.ogg"] = (data + data[:12], "cut off")
    made["bad_tail.ogg"] = (data + b"bad trailing bytes" * 4, "damaged")
    for name, (content, words) in made.items():
        (OUT / name).write_bytes(content)
    for path, words in [(OUT / name, words) for name, (_, words) in made.items()] + more:
        for way in ("--decode", "--play"):
            code, answer = run(tunes, way, path, OUT / "refused")
            report(f"{way} {path.name} ends with the code", code, 1, code == 1 and str(path) in answer and words in answer)
        print(f"      {answer}")


def main():
    words = sys.argv[1:]
    more = []
    while "--refused" in words:
        at = words.index("--refused")
        more.append((Path(words[at + 1]), words[at + 2]))
        del words[at:at + 3]
    if len(words) != 2:
        sys.exit(__doc__)
    tunes, song = Path(words[0]).resolve(), Path(words[1])
    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir(parents=True)
    began = time.monotonic()
    decoded, rate, frames = measure_decode(tunes, song)
    measure_play(tunes, song, decoded, rate, frames)
    measure_refusals(tunes, song, more)
    print(f"{'FAIL' if failures else 'PASS'}: {failures} failures in {time.monotonic() - began:.0f} s")
    sys.exit(failures > 0)


main()
