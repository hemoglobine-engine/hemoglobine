# Recorded sounds

Each source folder identifies its OpenGameArt page and [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) in `SOURCE.txt`.

| Sample | Source | Original file | Rate | Edit |
|---|---|---|---|---|
| `wind.wav` | [wind](https://opengameart.org/content/wind) | `wind.zip / wind/Wind.ogg` | 16000 Hz | 6 s from 0.2 s, 0.5 s overlap |

The conversion mixes down to mono, attenuates frequencies below 40 Hz with a high-pass filter and sets the peak to 80% before writing 16-bit PCM. Overlaps use an equal-power crossfade.

To rebuild from `~/.local/share/hemoglobine/sources/sounds`, use `python3 -I tools/recorded_sounds.py` from the engine root with FFmpeg on the path.
