# Recorded sounds

Each source folder identifies its OpenGameArt page and [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) in `SOURCE.txt`.

| Sample | Source | Original file | Rate | Edit |
|---|---|---|---|---|
| `door-open.wav` | [100-cc0-sfx](https://opengameart.org/content/100-cc0-sfx) | `100-CC0-SFX_0.zip / door_open.ogg` | 16000 Hz | Full effect, 2 ms edge fades |
| `door-close.wav` | [100-cc0-sfx](https://opengameart.org/content/100-cc0-sfx) | `100-CC0-SFX_0.zip / door_close_01.ogg` | 16000 Hz | Full effect, 2 ms edge fades |

The conversion mixes down to mono, attenuates frequencies below 40 Hz with a high-pass filter and sets the peak to 80% before writing 16-bit PCM. Overlaps use an equal-power crossfade.

To rebuild from `~/.local/share/hemoglobine/sources/sounds`, use `python3 -I tools/recorded_sounds.py` from the engine root with FFmpeg on the path.
