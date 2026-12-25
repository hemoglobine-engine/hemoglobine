# Hemoglobine logo and splash screen

`brand` draws the HEMOGLOBINE wordmark into a `ui.Canvas`. The letters are a grid of 256 × 61 cells in `lettering.blood`. They need no image and no font.

## The splash screen

A game shows `SplashScreen` once, when the program starts. It has no text and no progress bar.

```blood
let splash = brand.SplashScreen.new()
// In each frame, after next_frame
splash.take_input(mut app.input)
splash.update(context.dt)
// After the menu and the game have drawn into the canvas
splash.draw(mut app.canvas)
```

| Time | What the player sees |
|---|---|
| 0 to 0.9 s | The letters come in on black |
| 0.6 to 1.86 s | The glint goes over them |
| 1.86 to 2.33 s | The letters go out |
| 2.33 to 2.6 s | The black fades to what is behind it |

- All times are in seconds of `dt`. The frame rate does not change them.
- `take_input` skips the splash on a key, a mouse button or a gamepad button. It then clears the presses, so they do not reach the menu behind the splash. `skip` does the same without an input.
- A skip starts the exit of 0.74 s at once. It has no effect in the first 0.4 s.
- `finished()` is true after the fade. Start the music of the menu then.
- `end()` ends the splash with no exit, for a run that a script plays.
- `update(dt, true)` holds the black after the letters are gone. `is_logo_gone()` tells when that point is reached. A game that still loads can wait there, or let the black fade to its loading screen.
- `samples/starter` shows the shortest use. `samples/country_roads` loads behind the splash.

## The logo alone

```blood
let logo = brand.Logo.new()
let area = app.canvas.area()
logo.draw(mut app.canvas, area.expand(-area.w * 0.08))
```

- `draw_animated(mut canvas, area, elapsed, exit_time)` moves it. `elapsed` is the time since the entrance began, and `exit_time` the time since the exit began. Without `exit_time` the glint repeats.
- Both calls put the letters in the middle of the area and keep their proportions. Only the moving streaks go past the area.
- The worn spots are transparent, so the logo also works over a scene.
- `hemoglobine.html` shows the logo in a browser. `?loop` repeats the entrance and the exit, and `?splash` repeats the splash screen. `?transparent` and `?dark` set the background.
- `docs/brand/` holds the logo and the letter H as SVG files.
