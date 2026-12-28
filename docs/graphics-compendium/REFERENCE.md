# Reference

## How to read a rule

Each rule has an ID, a proposal, a **Check** and a line **If it fails**. IDs: `ART` in [core/direction.md](core/direction.md), `SPACE` chapter 01, `SURF` 02, `LIGHT` 03, `NATURE` 04, `FIG` 05, `FX` 06, `UI` 07, `CHECK` 08. `STUDY-01` to `STUDY-23` are the written studies.

| Word | Meaning |
|---|---|
| Documented | The developer, the publisher or the licence says it |
| Reported | Somebody else says it |
| Observed | It is visible in a published picture |
| Measured | It was computed from the pixels of a published picture |
| Proposed | It is an idea of this guide. Test it in your own scene |

## In this engine

The rules hold for any renderer. This table says where Hemoglobine has the matching setting.

| Rule | Setting | Page |
|---|---|---|
| LIGHT-1, LIGHT-4 | `app.renderer.auto_exposure` follows the brightness of the picture. For a fixed exposure set its `is_enabled` to false and use `RenderSettings.exposure` | [Exposure](../guide/picture.md#exposure) |
| LIGHT-2 | Lamps. `RenderSettings.lamp_glow`, `bloom` and `halo_strength` add light around them. Set these to 0 or `.None` for the check | [Lamps](../guide/picture.md#lamps), [lens and film](../guide/picture.md#the-lens-and-the-film) |
| LIGHT-3 | `RenderSettings.mist_density` is σ per metre along the ray, and `mist_color` its light. A sky with air adds a haze of its own | [Fog](../guide/picture.md#volumetric-fog) |
| LIGHT-5 | `RenderSettings.film`: temperature, contrast, gain, lift, gamma, saturation, a tone curve and a colour table | [Lens and film](../guide/picture.md#the-lens-and-the-film) |
| SURF-4 | Textures and materials of models use linear magnification, mip levels and up to eight anisotropic samples. The renderer has no setting for nearest magnification | [Renderer integration](tools/README.md#renderer-integration) |
| NATURE-2, NATURE-3 | `water_view.LakeStyle`: refraction, foam and the mirror of flat water | [Refractive lakes](../guide/world.md#refractive-lakes) |
| FX-1 | `View.render_scale` changes the size of the scene. The interface keeps the pixels of the window | [Pixels](../guide/picture.md#pixels) |
| FX-2 | `Film.color_levels` and `Film.ordered_dither` | [Lens and film](../guide/picture.md#the-lens-and-the-film) |
| CHECK-1 to CHECK-4 | A script plays the game without a window, and `shot NAME` writes a PNG | [A run without a window](../guide/start.md#a-run-without-a-window) |
| CHECK-5, FX-5 | `app.show_profiler` and the `profile` command give the times on the CPU and the GPU. There is no view of overdraw | [Tools for development](../guide/start.md#tools-for-development), [measuring a Mac window](../harness.md#measuring-a-mac-window) |

`samples/flooded_ruin` uses a fixed exposure, mist with its own light, lamp glow, 32 colour levels and ordered dither.

## About the game that served as a reference

Nothing here is a target for this engine or for a game made with it.

### Documented

- [The licence](https://store.steampowered.com//eula/1799840_eula_0) names Unreal Engine. It gives no version.
- In [an interview](https://blog.playstation.com/2026/12/02/how-the-design-of-queens-domain-created-a-vast-secret-filled-world/) Eric Berger of the studio says that he aimed at polygon counts like those of PlayStation 2 games, and that he prefers places built one by one to modular parts. The interview gives no number of triangles.
- The same interview explains that a flight with the sword opens connections between areas, and that skeletons near a wall point to a hidden room.
- [The store page](https://store.steampowered.com/app/1799840/Queens_Domain/) describes flight between platforms with the sword and more than 50 melee weapons.

### Reported

- [PCGamingWiki](https://www.pcgamingwiki.com/wiki/Queen%27s_Domain) is the source for Unreal Engine 4.27.2.0 and Direct3D 11 on Windows. This is a second-hand report.
- [Impulse Gamer](https://www.impulsegamer.com/queens-domain-pc-review/) says that the player can turn the retro look off.
- [A reply on Steam](https://steamcommunity.com/app/1799840/discussions/0/694247195298288567/) quotes a developer: full resolution makes the dither much weaker. This was about the time of the demo. It does not say which shader the released game has.

### Observed and measured

The 23 pictures were web copies of 1000 × 563 pixels. Some show a preview and others the released game. Their settings differ, and some had marks of the publication or parts of the interface. Scaling, compression and grading affect all measurements. Both tables were recomputed from the pictures and matched before the pictures were left out. The files in this folder alone cannot repeat that.

- Coordinates start at the top left, and the first pixel has the index 0. Each swatch is the median of R, of G and of B in a window of 9 × 9 pixels around a point that was picked by hand. Such a window can mix two surfaces.
- The tones use x in [50, 950) and y in [84, 479). That leaves out most of the interface at the edges and holds 355,500 pixels. Some weapons, interface and effects remain.
- The brightness of a pixel is Y′ = 0.2126 R′ + 0.7152 G′ + 0.0722 B′ on the encoded 8-bit channels. P10, P50 and P90 are percentiles, rounded to integers. `spread` is P90 minus P10. `dark_pct` is the share below 8 and `bright_pct` the share of at least 247. These two limits are choices for diagnosis.
- The values are colours of a display. They do not give the exposure, the light, the base colour of a material, the size of a texture or a colour table. Another JPEG decoder can differ by one code.

Files: [tones](data/measurements.csv), [swatches with their positions](data/swatches.csv), [studies and links](SOURCES.md#studies).

### Not known

Mesh budgets, UV density, shadows, normals, antialiasing, mip levels, colour depth, frame resolution, field of view, exposure curve, fog and the order of the effects are not known. A still picture says nothing about timing, about the feel of the controls or about which details move. All build recipes, numbers to try and acceptance tests here are proposals.
