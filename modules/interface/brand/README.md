# Hemoglobine logo, splash screen and loading screen

`brand` draws the HEMOGLOBINE wordmark into a `game_ui.Canvas`. The letters are a grid of 256 × 61 cells in `lettering.blood`. They need no image and no font.

| You want to show | Take |
|---|---|
| The wordmark once, when the program starts | `SplashScreen` |
| The wordmark with the progress, while something loads | `LoadingScreen` |
| The wordmark in a place of your own | `Logo` |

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
- `modules/app/rules_game/rules_game.blood` shows how a rules project starts the splash screen.

## The loading screen

`LoadingScreen` shows the wordmark over a meter, a word and the percentage. These two use the font of the interface.

```blood
let loading = brand.LoadingScreen.new()
// In each frame, after next_frame
loading.update(context.dt, loader.is_done())
// After everything else has drawn into the canvas
loading.draw(mut app.canvas, loader.progress())
```

- `progress` goes from 0 to 1. The meter comes in over 1.62 s and never gets ahead of the loader.
- The exit takes 0.65 s. It starts when the loader is done and at least 1.86 s have passed.
- `finished()` is true after the fade. Let the player move then.
- `reset()` starts it again, for the next level.
- It takes no input, so nothing skips it.
- `samples/country_roads` shows the whole use.

## The logo alone

```blood
let logo = brand.Logo.new()
let area = app.canvas.area()
logo.draw(mut app.canvas, area.expand(-area.w * 0.08))
```

- `draw_animated(mut canvas, area, elapsed, exit_time)` moves it. `elapsed` is the time since the entrance began, and `exit_time` the time since the exit began. Without `exit_time` the glint repeats.
- Both calls put the letters in the middle of the area and keep their proportions. Only the moving streaks go past the area.
- The worn spots are transparent, so the logo also works over a scene.
- `docs/brand/` holds the logo and the letter H as SVG files.

## The website

`hemoglobine.html` is the page of the website. It embeds the Blood wordmark renderer. The homepage loads each game into its own full-height section using the engine’s web player. `web/public/` holds its icons and its preview picture.

```html
<iframe src="/hemoglobine.html" title="Hemoglobine"
        style="display:block;width:100%;aspect-ratio:4/1;border:0"></iframe>
```

- In an iframe the background is transparent. Opened alone, the page is dark and fills the window. `?dark` and `?transparent` set the background.
- `?loop` repeats the entrance and the exit. Without it the logo comes in once, and the glint repeats.
- The canvas follows the pixel density of the screen, up to 3840 × 2160. With reduced motion the logo stands still.
- `node modules/interface/brand/web/build.mjs` makes the page again from `web/page.html`, `web/flow.js`, `web/render.blood` and `lettering.blood`. `web/flow.js` holds the shader behind the headline of the engine section. `web/headline.mjs` sets that headline in the letters of the wordmark. `web/letters.txt` holds the six letters that the wordmark lacks: a, d, r, s, t and w. It needs Node 18, Blood 0.0.26 and wasm-ld. `BLOOD` and `BLOOD_WASM_LD` name the programs when they are not on the PATH.

### Stage the website

Run these commands from the engine root. Pass the compiled Snake program from the current site branch or a local export.

```sh
samples/vespers/build.sh
git show origin/site:snake/game.wasm > samples/vespers/out/snake.wasm
node modules/interface/brand/web/build.mjs samples/vespers/out/snake.wasm
python3 -m http.server --directory out/site
```

Publish the contents of `out/site` to the `site` branch. Serve `.wasm` files as `application/wasm`. The links `/#snake` and `/#vespers` stay on the homepage. The redirects preserve old game bookmarks.
