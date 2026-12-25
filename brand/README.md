# Hemoglobine logo

The `brand` module draws directly into a Hemoglobine UI canvas. The lettering is a 256 × 61 grid in `lettering.blood`. No image, SVG, or lettering font is required. The progress labels use the game's UI font.

## Draw just the logo

Create the logo once before the frame loop.

```blood
let logo = brand.Logo.new()
```

Each frame, choose a rectangle in canvas units and draw before presenting the scene. This example leaves an 8% margin on each side.

```blood
let area = app.canvas.area()
let bounds = area.expand(-area.w * 0.08)
logo.draw(mut app.canvas, bounds)
```

For the entrance and repeating glint, replace the last line with the following call. Pass seconds since the animation began as an `f32`. The optional fourth argument is seconds since the exit began. Keep it at zero until the exit starts.

```blood
logo.draw_animated(mut app.canvas, bounds, elapsed)
```

Both calls center the letters and preserve the aspect ratio. Only the moving streaks reach beyond the bounds. The canvas shows through the worn spots.

## Draw the full loading screen

Create `let loading = brand.LoadingScreen.new()` before the loop. Call `loading.reset()` to reuse it for a new level. Each frame, pass the time step in seconds, the loader's completion flag and its progress from 0 to 1.

```blood
loading.update(context.dt, loader.is_done())
loading.draw(mut app.canvas, loader.progress())
```

Draw this overlay last. The meter eases in over 1.62 seconds and never gets ahead of the loader. The exit begins when the game is ready and at least 1.86 seconds have passed. It lasts 0.65 seconds. Use `loading.finished()` to enable gameplay after the fade. The Country Roads sample shows the full integration.
