"""Makes kemar.head from the compact set of Gardner and Martin (kemar_compact.zip, unpacked).

    python3 -I make_kemar.py FOLDER_WITH_elev0 ../kemar.head

Each response becomes a delay and a filter of minimum phase (Kistler and Wightman 1992), so that a program can blend directions.
The filters have the diffuse field of the head as their 0 dB. So a sound keeps its colour on headphones, and its loudness beside a sound that is only panned.
"""
import cmath
import math
import pathlib
import struct
import sys

SOURCE_RATE = 44100
RATE = 48000
SOURCE_TAPS = 128
# 1.5 ms at 48 kHz are enough that nobody hears the missing end (Hoffmann and Moeller, Journal of the AES 56, 2008).
TAPS = 72
# How many directions each circle has (hrtfdoc.txt of the set). Only the half to the right is in the files, because the set is symmetrical.
CIRCLES = [(-40, 56), (-30, 60), (-20, 72), (-10, 72), (0, 72), (10, 72), (20, 72), (30, 60), (40, 56), (50, 45), (60, 36), (70, 24), (80, 12), (90, 1)]
SIZE = 2048
# The onset is read between the samples, so it is made with four times the rate.
FINER = 4
# The onset under 3 kHz at -30 dB agrees best with what people hear as a difference in time
# (Andreopoulou and Katz, Identification of perceptually relevant methods of inter-aural time difference estimation, JASA 142, 2017).
ONSET_BAND = 3000.0
ONSET_LEVEL = 10 ** (-30 / 20)
# The measured band ends at 22.05 kHz with the filter of the recorder. From the end of hearing on the last value stays.
HIGHEST_FREQUENCY = 20000.0
# 128 samples say nothing about lower frequencies.
LOWEST_FREQUENCY = SOURCE_RATE / SOURCE_TAPS


def fft(values):
    count = len(values)
    if count == 1:
        return list(values)
    even, odd = fft(values[0::2]), fft(values[1::2])
    turned = [cmath.exp(-2j * math.pi * k / count) * odd[k] for k in range(count // 2)]
    return [even[k] + turned[k] for k in range(count // 2)] + [even[k] - turned[k] for k in range(count // 2)]


def inverse_fft(values):
    return [value.conjugate() / len(values) for value in fft([value.conjugate() for value in values])]


def read(path):
    data = path.read_bytes()
    start = data.index(b"data") + 8
    assert struct.unpack_from("<HHI", data, 20) == (1, 2, SOURCE_RATE) and len(data) - start == 4 * SOURCE_TAPS, path
    samples = struct.unpack_from(f"<{2 * SOURCE_TAPS}h", data, start)
    return [value / 32768 for value in samples[0::2]], [value / 32768 for value in samples[1::2]]


def magnitudes(samples):
    """The response at the frequencies of a transform at 48 kHz. Its place in the time does not matter here."""
    out = []
    for k in range(SIZE // 2 + 1):
        frequency = min(max(k * RATE / SIZE, LOWEST_FREQUENCY), HIGHEST_FREQUENCY)
        step = cmath.exp(-2j * math.pi * frequency / SOURCE_RATE)
        total = 0j
        for value in reversed(samples):
            total = total * step + value
        out.append(max(abs(total), 1e-6))
    return out


def minimum_phase(half):
    """The spectrum of minimum phase with these magnitudes, by the folded cepstrum (Oppenheim and Schafer)."""
    size = 2 * (len(half) - 1)
    cepstrum = inverse_fft([math.log(value) + 0j for value in half + half[-2:0:-1]])
    folded = [cepstrum[0]] + [2 * value for value in cepstrum[1:size // 2]] + [cepstrum[size // 2]] + [0j] * (size // 2 - 1)
    return [cmath.exp(value) for value in fft(folded)]


def low_pass(frequency):
    """A Butterworth filter of the fourth order."""
    s = 1j * frequency / ONSET_BAND
    return 1 / ((s * s + 2 * math.sin(math.pi / 8) * s + 1) * (s * s + 2 * math.sin(3 * math.pi / 8) * s + 1))


def onset_of(half):
    """The seconds until a response reaches a small part of its peak."""
    finer = SIZE * FINER
    heard = [value * low_pass(k * SOURCE_RATE / SIZE) for k, value in enumerate(half[:SIZE // 2])]
    wave = [abs(value.real) for value in inverse_fft([2 * value for value in heard] + [0j] * (finer - SIZE // 2))]
    # The end of the circle belongs to the time before the response.
    wave = wave[-SIZE:] + wave[:SIZE]
    level = max(wave) * ONSET_LEVEL
    at = next(i for i, value in enumerate(wave) if value >= level)
    return (at - SIZE - (wave[at] - level) / (wave[at] - wave[at - 1])) / (SOURCE_RATE * FINER)


def delay_of(samples):
    """The seconds by which the response begins later than its own version of minimum phase."""
    half = fft([complex(value) for value in samples] + [0j] * (SIZE - SOURCE_TAPS))[:SIZE // 2 + 1]
    return onset_of(half) - onset_of(minimum_phase([max(abs(value), 1e-6) for value in half]))


def main(folder, target):
    responses = {}
    for elevation, count in CIRCLES:
        for index in range(count // 2 + 1):
            azimuth = int(index * 360 / count + 0.5)
            pair = read(folder / f"elev{elevation}" / f"H{elevation}e{azimuth:03}a.wav")
            responses[elevation, index] = [(magnitudes(samples), delay_of(samples)) for samples in pair]

    # The mean power of one ear over all directions, by the area of the sphere that each one stands for.
    diffuse = [0.0] * (SIZE // 2 + 1)
    area = 0.0
    for elevation, count in CIRCLES:
        low, high = math.radians(max(elevation - 5, -90)), math.radians(min(elevation + 5, 90))
        share = (math.sin(high) - math.sin(low)) / count
        for index in range(count):
            ear = 0 if index <= count // 2 else 1
            half = responses[elevation, index if ear == 0 else count - index][ear][0]
            area += share
            for k, value in enumerate(half):
                diffuse[k] += share * value * value
    diffuse = [math.sqrt(value / area) for value in diffuse]

    first = min(delay for pair in responses.values() for _, delay in pair)
    filters = {}
    for key, pair in responses.items():
        filters[key] = []
        for half, delay in pair:
            even = [value / mean for value, mean in zip(half, diffuse)]
            # A head throws no shadow on the lowest tones, so they go to 1 (Brown and Duda 1998 set the same value).
            for k in range(len(even)):
                frequency = k * RATE / SIZE
                if frequency < LOWEST_FREQUENCY:
                    even[k] = even[k] ** (frequency / LOWEST_FREQUENCY)
            weights = [value.real for value in inverse_fft(minimum_phase(even))[:TAPS]]
            filters[key].append((weights, (delay - first) * RATE))

    scale = max(abs(weight) for pair in filters.values() for weights, _ in pair for weight in weights) / 32767
    out = bytearray(b"HEAD0001" + struct.pack("<IIf", TAPS, len(CIRCLES), scale))
    for elevation, count in CIRCLES:
        out += struct.pack("<fI", elevation, count)
    for elevation, count in CIRCLES:
        for index in range(count // 2 + 1):
            left, right = filters[elevation, index]
            out += struct.pack("<ff", left[1], right[1])
            for weights, _ in (left, right):
                out += struct.pack(f"<{TAPS}h", *(round(weight / scale) for weight in weights))
    target.write_bytes(out)
    return filters


if __name__ == "__main__":
    main(pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]))
