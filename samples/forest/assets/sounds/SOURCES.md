# Recorded sounds

Each source folder identifies its OpenGameArt page and [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) in `SOURCE.txt`.

| Sample | Source | Original file | Rate | Edit |
|---|---|---|---|---|
| `trees.wav` | [forest-ambience](https://opengameart.org/content/forest-ambience) | `Forest_Ambience.mp3` | 22050 Hz | 13 s from 6 s, 1 s overlap |
| `rain.wav` | [rain-loopable](https://opengameart.org/content/rain-loopable) | `Rain OGG.zip / 1.ogg` | 22050 Hz | 10 s from 3 s, 1 s overlap |
| `shore.wav` | [beach-ocean-waves](https://opengameart.org/content/beach-ocean-waves) | `wave_01_cc0-18363__jasinski__alkaibeach.flac` | 22050 Hz | 4 s from 0 s, 0.5 s overlap |

The conversion mixes down to mono, attenuates frequencies below 40 Hz with a high-pass filter and sets the peak to 80% before writing 16-bit PCM. Overlaps use an equal-power crossfade.

To rebuild from `~/.local/share/hemoglobine/sources/sounds`, use `python3 -I tools/recorded_sounds.py` from the engine root with FFmpeg on the path.
