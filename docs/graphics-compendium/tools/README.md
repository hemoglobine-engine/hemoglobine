# Tools

Start them from the root of the repository.

## Read

```sh
python3 docs/graphics-compendium/read.py
python3 docs/graphics-compendium/read.py --list
python3 docs/graphics-compendium/read.py --lookup SURF-2 FX-1 STUDY-08
```

The first command prints the entry page and both core files. With rule IDs and without `--lookup` it adds the rules to them.

## Measure a capture

[measure.py](measure.py) reads a lossless, upright sRGB picture in RGB, or in RGBA without transparent pixels. It gives the tones that [REFERENCE.md](../REFERENCE.md#observed-and-measured) explains. It needs NumPy and Pillow, and `uv run` gets them:

```sh
uv run docs/graphics-compendium/tools/measure.py out/jump.png
uv run docs/graphics-compendium/tools/measure.py out/jump.png --compare 4
uv run docs/graphics-compendium/tools/measure.py out/jump.png --limits my-limits.json
```

`--compare` gives the difference from the recorded tones of a study, in display codes and in percentage points. Another composition can have the same numbers by accident. Export HDR through the display transform first. The tool converts no colour profile and aligns no pictures.

For a regression check copy [day-test.json](../examples/day-test.json) and fit the ranges to approved captures of the same camera. Both ends of a range count as inside. The names are `p10`, `p50`, `p90`, `spread`, `dark_pct` and `bright_pct`. The example ranges only bracket the tones of study 01.

`--study` tests the recorded tones of a study. It needs no picture and no package. Use it to see that limits can fail:

```sh
python3 docs/graphics-compendium/tools/measure.py --study 1 --limits docs/graphics-compendium/examples/day-test.json
python3 docs/graphics-compendium/tools/measure.py --study 12 --limits docs/graphics-compendium/examples/day-test.json
```

The first command passes. The second one must fail in the median, the spread and the dark share, because study 12 is an almost black room. Exit 0 means that the measurement ran and all limits passed. Exit 1 means that a limit failed. Exit 2 means that the input is wrong.

## Contrast of text

```sh
python3 docs/graphics-compendium/tools/contrast.py D5CBAF 354858
```

It prints the contrast of a text colour on an opaque background, here 5.854:1. It fails below 4.5, or below the number after `--floor`.

## Renderer integration

Hemoglobine has the display treatment of rule FX-2 and the haze of rule LIGHT-3 built in:

- `RenderSettings.mist_density` is σ. For half of the contrast at a distance d take 0.6931 / d, so 0.01733 for 40 metres.
- `Film.color_levels` and `Film.ordered_dither` work after the tone curve and the sRGB encoding, on the pixels of the finished picture. The interface comes later and keeps all its colours. At a lower `render_scale` the pattern stays at the size of a finished pixel. There is no setting to reduce the colours on the smaller grid of the scene.
- Models have no setting for nearest magnification. A drawing of your own can create a sampler with `platform.SamplerDescriptor` and set its `mag_filter`.

[finish.glsl](finish.glsl) has the same two steps for another renderer, as GLSL 3.30 functions. The engine does not load it. Its own shaders are in `shaders/*.slang`. For the order of the steps:

1. Use perspective-correct UVs and keep the derivatives. Compare nearest and linear magnification, then the mip levels in the distance. Look at a slow pan before you reduce the resolution.
2. Call `applyHaze` with linear scene colour and the length of the ray in metres. At `halfDistance` half of the contrast remains. Apply it once, and not to the HUD.
3. Tone-map, encode for the display once, and give the encoded colour to `finishWorld`. At a reduced resolution compare the result before and after the upscaling. Write down where the pixel coordinates start.
4. Draw the interface afterwards at the output size. Blend it consistently, and do not convert to sRGB twice.

The number of levels, the strength of the dither and the render scale are independent. Try the values of [trials.json](../data/trials.json) one at a time. Reject a grid that is easy to see and a gradient that shimmers.
