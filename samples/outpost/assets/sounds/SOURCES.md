# Recorded sounds

Each source folder identifies its OpenGameArt page and [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) in `SOURCE.txt`.

| Sample | Source | Original file | Rate | Edit |
|---|---|---|---|---|
| `wood.wav` | [75-cc0-breaking-falling-hit-sfx](https://opengameart.org/content/75-cc0-breaking-falling-hit-sfx) | `sfx_breaking_and_falling.zip / bfh1_wood_hit_01.ogg` | 16000 Hz | Full effect, 2 ms edge fades |
| `stone.wav` | [75-cc0-breaking-falling-hit-sfx](https://opengameart.org/content/75-cc0-breaking-falling-hit-sfx) | `sfx_breaking_and_falling.zip / bfh1_rock_hit_01.ogg` | 16000 Hz | Full effect, 2 ms edge fades |
| `break.wav` | [75-cc0-breaking-falling-hit-sfx](https://opengameart.org/content/75-cc0-breaking-falling-hit-sfx) | `sfx_breaking_and_falling.zip / bfh1_wood_breaking_01.ogg` | 16000 Hz | Full effect, 2 ms edge fades |
| `rubble.wav` | [75-cc0-breaking-falling-hit-sfx](https://opengameart.org/content/75-cc0-breaking-falling-hit-sfx) | `sfx_breaking_and_falling.zip / bfh1_rock_breaking_01.ogg` | 16000 Hz | Full effect, 2 ms edge fades |

The conversion mixes down to mono, attenuates frequencies below 40 Hz with a high-pass filter and sets the peak to 80% before writing 16-bit PCM. Overlaps use an equal-power crossfade.

To rebuild from `~/.local/share/hemoglobine/sources/sounds`, use `python3 -I tools/recorded_sounds.py` from the engine root with FFmpeg on the path.
