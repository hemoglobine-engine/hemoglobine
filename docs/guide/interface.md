# Input and interface

## Accessibility

Press **F8** or hold the left shoulder and press **Menu** in a game using the application loop. Rules games also have **Accessibility** in the main and pause menus. Use the arrows or the directional pad, press Enter or A to cycle, or click a choice. Escape, B and Back close the page.

The game saves changes to `accessibility.json` in the game’s player data folder. The engine uses the configured save folder name if present. Otherwise it uses the window title, replacing slashes, backslashes and colons with underscores and appending “ Script” for script runs. A missing file uses defaults. Volume, key bindings and progress have their own files.

| Option | How it works |
|---|---|
| Text size | Choose 100%, 125% or 150%. The canvas scales drawing and hit testing together. The menu limits enlargement to fit the pause rows. |
| Subtitle background | None, Dim (default) or Solid. The same plate goes behind sound captions. |
| Speaker names | On by default. Named speech and dialogue history follow this switch. Anonymous speech has no prefix. |
| Sound captions | Off by default. Each labeled sound event appears in brackets, including when playback is muted or unavailable. |
| Color-blind marks | Turn on extra warning signs for critical gauges, slot errors and game notices. |
| Camera shake | Full by default. Half reduces the amplitude and Off removes the impulse. |
| Held actions | Hold follows the physical control. Toggle keeps the action active until the next press. |

Call `app.open_accessibility()` from a custom menu. Use `app.accessibility()` for the current preferences. While this page is open, the application suspends fixed steps and routes navigation input to the page. Games updating outside fixed steps can check `app.is_paused()`.

- Pass a speaker and words to `hud.Screen.show_speech`, or use `show_subtitle` for anonymous text. A rules game sets `speaker` and `words` on `game_rules.Shown`. Pass a blank speaker when the identity should stay unknown. For a custom layout, measure a wrapped line with `canvas.subtitle(speaker, words, width)` and use its height to reserve space before drawing.
- Set `caption` on `game_audio.SoundEffect` before adding it to the audio setup. The prototype effects already carry labels. The application's play, positional, moving and world cue calls report requested events independently of voice allocation. Call `app.show_caption(text)` for other sources such as streams. The most recent three distinct descriptions stay up for 4.5 seconds each. Repeated events refresh that time.
- Use `app.shake_camera(degrees)` for an impulse on the player view. If you apply your own `camera.Shake`, use the preference `shake_scale` as its `player_scale`. Custom camera transforms, raw input and graphics drawn outside the canvas need their own integration.
- Use `actions.is_held` for sustained gameplay actions after updating from the application input. Pausing and updating or leaving an action’s contexts clears the latch. Axes, individual presses, physical releases and menu actions copied with `Actions.select` stay independent. Rules get `input.holding_act` for sustained use and `input.acts` for the press.

## Input

- `app.input` holds the raw keys, mouse and gamepad of the frame. A small program can read them there: `app.input.pressed.contains(.Space)`.
- A game makes an enum of its actions and an enum of its contexts, and binds them in a `controls.ActionMap`.
- Call `app.update_actions(mut actions, map, contexts)` once in each frame, before the steps. The last context in the list lies on top: it takes its bindings away from the ones below. Two actions may have the same key when they have no context in common.
- `is_pressed`, `is_held`, `is_released`, `value`, `axis` and `direction` answer for the keyboard and the gamepad alike.
- A frame can have no step, one step or several steps. So read a press for the rules with `actions.is_pressed_in_step(.Jump)`, and call `actions.begin_step()` at the start of each step. A press waits until a step takes it, and only one step gets it.
- Read a press for a screen or the camera with `is_pressed`, once in the frame. The frame and the step both see the same press.
- A press does not wait while the game is paused. `consume` takes a press away from the frame and from the steps.
- A game without `App` calls `Actions.update` with `keeps_for_steps: true` when its steps read presses.
- `ActionMap.key_label(action, app.input.last_device)` gives the name of the key for a hint on the screen. `last_device` is the keyboard or the gamepad, whichever the player used last.
- The screens of the engine take `controls.Actions<controls.MenuAction>`. Give the game one action `Menu(controls.MenuAction)`, bind it with `controls.default_menu_bindings`, and read it with `Actions.select`. `samples/room/commands.blood` shows this.
- `menus.BindingsPage` is a ready page where the player changes the keys. A game with its own look gives rectangles to `menus.BindingEditor` and draws them itself. When the new key belongs to another action, the two actions swap their keys.
- `ActionMap.save` writes only the bindings that the player changed, and `ActionMap.load` reads them at the start. `ActionMap.reset` gives the default ones back.
- `app.rumble(strength, seconds)` shakes the gamepad, when the player used it last. The strongest rumble is felt, and a weak one does not end it. A game without `App` calls `Window.rumble`.
- `app.input.gamepad` is the gamepad in use. `app.input.gamepads` has all of them, each with an `id`. For a second player, `Actions.update_from_gamepad` reads one gamepad, and `app.rumble` takes its `gamepad_id`.
- A stick has a round dead zone, so a slow walk keeps its direction.
- `controls.StickPointer` lets a stick move the pointer. It writes the place and the click into the input like a mouse, so the code for the mouse serves both. Call it after `update_actions`:

```blood
let is_pointer_shown = game.stick_pointer.update(mut app.input, controls.StickPointerFrame {
    direction: actions.direction(.PointLeft, .PointRight, .PointUp, .PointDown), is_over_target: game.hovered_enemy.is_some()
    is_button_pressed: actions.is_pressed(.Click), is_button_held: actions.is_held(.Click), width: window_width, height: window_height, scale: window_scale, seconds: app.frame_time.seconds
})
```

- The pointer starts in the middle of the window and stays inside. It moves slower over a target. `edge_push` tells how far the stick pushes it against an edge, for example to turn the camera. It hides when the player uses the mouse, and `StickPointer.hide` hides it for a screen without a pointer.
- `width` and `height` are the size of the window in pixels, like `input.mouse_x`. `StickPointerConfig.speed` is in points for each second, and `scale` is the number of pixels in a point.
- `controls.HoldButton` gives one button two uses. `update` answers `Tapped`, or `HoldStarted` and later `HoldEnded`.
- `actions.press` and `actions.hold` press and hold an action from code, for example for a button on the screen.
- `input.wheel_notches()` counts the wheel in notches for a zoom, with a mouse and with a trackpad. `input.scroll_points()` gives points for a list.

## Buttons, lists and windows

`widgets` draws a control and answers for it in one call. A game keeps one `widgets.Widgets` in its state:

```blood
let screen = game_ui.ScreenContext.new(app.input, menu_actions, app.canvas.scale, now)
game.widgets.begin(mut app.canvas, screen)
if game.widgets.is_pointer_free_for_world() { game.handle_world_clicks(app.input) }

if game.widgets.begin_window(mut app.canvas, BUILD_WINDOW, mut game.build_window, "Build") is .Some(content) {
    let column = game_ui.Flow.column(content.area)
    let rect = column.next_across(28.0)
    if game.widgets.button(mut app.canvas, HOUSE_BUTTON, rect, "House", can_build) { game.start_building(.House) }
    game.widgets.show_tooltip(mut app.canvas, HOUSE_BUTTON, rect) { game_ui.Card { title: "House", stat_rows: [game_ui.StatRow { name: "Price", value: "40 wood" }] } }
    let _ = game.widgets.number_field(mut app.canvas, WORKERS_FIELD, column.next_across(28.0), mut game.worker_limit, 0, 20)
    game.widgets.end_window(mut app.canvas, mut game.build_window, content, column.used_height())
}
game.widgets.end(mut app.canvas)
```

- Each control and each window has a number that is unique on the screen. Keep the numbers as constants.
- A control with a value changes it and answers true when it changed. `text_field` answers with an event: `Changed`, `Confirmed` or `Cancelled`. After `Cancelled` the text is the old one again.
- Call `begin` before the world reads the mouse. `is_pointer_free_for_world` is false over a panel, over a control and while a drag that began there goes on. A drag that began in the world stays with the world. The answer comes from the panels of the frame before.
- While `is_typing` is true, a key writes text. Call `app.update_actions` with an empty list of contexts for the actions of the game.
- The arrows and the stick move the focus. `Confirm` presses, and `Cancel` closes a drop-down or the top window. `NextPage` and `PreviousPage` go to the next window. When `is_cancel_used` is true, do not open the pause menu with the same press.
- `panel` draws a background that belongs to the interface, for example a bar at the top. A control on no panel also keeps its clicks from the world.
- `Style.panel_frost` turns panels and windows into frosted glass, from 0 to 1. The colour of the panel fades by this share, and a blurred copy of the world shows in its place. Bright lamps in the copy are dimmed, so light text stays readable. `Window.frost` and the last argument of `panel` set it for one panel alone.
- `menus.Style.background_frost` does the same for the background of a menu, and `ListScreen.frost` and `EndScreen.frost` for their panels. A panel that a game draws itself takes `Canvas.draw_frosted_rect`. Borders, texts and pictures keep their full strength.
- The copy shows only the world, and no panel that lies below. The engine blurs once in a frame for all frosted panels, and not at all without one. The page Profiler of the editor lists it as `interface blur`.
- A window is as high as the number that `end_window` gets. The player drags it by its title, and a click brings it to the front. The order of the calls does not matter.
- `begin_list` gives the visible rows and their rectangles, and `end_list` ends the clip. `picked` is the row of a click or of `Confirm`, and `List.selected` is the chosen row.
- `begin_table` takes a function that compares two items in a column. It sorts again while values change, and equal items keep the order of their numbers. `Table.item(row)` gives the item in a row, and `Table.selected` is an item, not a row.
- `graph` shows the values of the last point in its legend, or of the point under the pointer. It takes one text for each point, or an empty list. `draw_sparkline` is a small graph for a cell.
- `CardChoice.open` shows cards over everything, and `choose_card` answers with the index of the chosen one. For `input_delay` seconds it takes no click, because the player may still hold the fire button.
- `ActionWheel` puts many actions on one button. Call `open` when the button is held, `point` with the direction of a stick in each frame, and `close` when the button is let go. `close` answers with the index of the chosen item, and `cancel` chooses nothing. The first item is at the top, and the others follow clockwise. `draw` has the colours of the theme. A game with its own look draws the items itself, with `WheelLayout.item_center` and `highlights`.
- The function of a tooltip runs in each frame while the tooltip is open, so its numbers are never old. `game_ui.Popover.hover` does the same for a thing in the world.
- The colours come from `AppConfig.ui_theme`. `Widgets.style` holds the sizes, and `Theme.card_style` holds the sizes of a card.
- `samples/widget_gallery` shows all of it.

## Size and layout of the interface

- A canvas is measured in units. At 1280 by 800 points one unit is one point, and on a larger window all grows with it. Set `app.canvas.grows_with_window` to false, and a larger window gives more room instead.
- `app.canvas.user_scale` is the size that the player picks. 1.25 makes all a quarter larger. This setting stops at 900 by 600 units. The accessibility multiplier applies afterwards, so use the actual canvas dimensions for layout.
- `game_ui.Flow.row` and `game_ui.Flow.column` place things by their size. `next(width, height)` gives the next rectangle, and goes on in the next line when the line is full. `next_from_end` places from the other end of the line, and `next_across` fills the row or the column across. `used_width` and `used_height` tell the size of all.
- `Widgets.button_width` gives the width for a label.
- `Canvas.begin_layer` draws over all lower layers, whatever the order of the calls. `begin_clip` cuts what is outside of a rectangle. End both with `restore`.

## A page of levels, best scores and counters

`menus.ListPage` shows rows that the player can pick. A row with `is_enabled: false` is dim and gives no event, and shows its `disabled_reason` in place of the detail.

```blood
@derive(std.Json) struct Progress { finished_levels: u64 = 0, scores: save.ScoreTable = save.ScoreTable {} }

let progress = save.DataFile.open(platform.data_folder("My Game"), "progress.json", Progress {})
let level_page = menus.ListPage.new<u64>(menus.ListTexts { title: "Levels" })
let rows = [menus.ListRow { id: i, name: "Level ${i + 1}", is_enabled: i <= progress.value.finished_levels } for i in 0..LEVEL_COUNT]
level_page.open(move rows, now)

level_page.update(app.canvas, app.canvas.area(), frame_seconds)
match level_page.handle_input(context) {
    .Picked(level) => start_level(level)
    .Back | .Nothing => ()
}
level_page.draw(mut app.canvas, now)
```

- `Picked` leaves the page open. Call `close` when the level starts.
- `DataFile` holds one struct outside the save slots. Change `value` and call `save()?`. Keep the struct small, because `save` writes the file in the frame.
- Without a file `value` is the default value. If the file does not read, `load_error` names the file and the field, and the next `save` keeps the old file as `progress.json.damaged`.
- A field that you add later needs `@std.Json(default: true)`. Without it an old file does not read.
- `scores.add(save.ScoreRow { name, value })` returns the place in the table, from 0, or `.None` if the score is too low. For a race pass `.LowestFirst`, both to `add` and to `find_place`.

`menus.ListScreen` is a panel over the game with the same rows, for a shop or a job board. It works by mouse, keys and gamepad, and scrolls:

```blood
let shop = menus.ListScreen.new<ItemKind>(menus.ListTexts { title: "Shop", empty: "Sold out" })
let rows = [menus.ListRow { id: item.kind, name: item.name.clone(), detail: item.text.clone(), value: "${item.price} coins", is_enabled: item.price <= money, disabled_reason: "Not enough money" } for item in items]
shop.open(move rows, now)

shop.balance = "$money coins"
match shop.update_and_draw(mut app.canvas, app.canvas.area().place(460.0, 400.0), context) {
    .Picked(kind) => buy(kind)
    .Back | .Nothing => ()
}
```

- Call `update_and_draw` once in each frame. It draws nothing after the screen has closed.
- `Picked` leaves the screen open. Set `rows` and `balance` again after a purchase. `open` starts at the first enabled row.
- `Back` closes the screen, and so does `Cancel`. While `is_open` is true, give the input to no other screen and not to the player.
- `samples/widget_gallery` has a shop.

The ready HUD takes plain values. Each part shows when its value is set:

```blood
let hud_state = hud.State {
    counters: [hud.CounterState { label: "MONEY", value: money, prefix: "$" }]
    tracker: .Some(hud.TrackerState { title: "Deliver the parcel", seconds_left: .Some(95.0), objectives: [hud.ObjectiveState { text: "Collect the boxes", progress: "2/5" }] })
    combo: .Some(hud.ComboState { text: "x4", fraction_left: 0.6 })
    boss: .Some(hud.BossState { name: "THE WARDEN", level: 60.0, max_value: 100.0, phase_fractions: [0.5] })
    dial: .Some(hud.DialState { value: speed * 3.6, max_value: 160.0, unit: "km/h", danger_from: .Some(120.0) })
}
```

- The combo meter and the boss bar fade out when the value is `.None`.
- `level` and `max_value` have one unit. `phase_fractions` are marks on the boss bar from 0 to 1.
- The dial has a tick and a number at each `tick_step`. The part from `danger_from` to the end is red, and so is the large number there. `DialState.draw` also draws it without `hud.Screen`.

The compass shows when `bearing` is set. A marker has its offset from the player in metres, an icon, a name and a colour:

```blood
bearing: .Some(camera_bearing), compass_labels: ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
compass_markers: [
    hud.CompassMarker { offset: garage.sub(position), icon: hud.CompassIcon.Square, name: "Garage" }
    hud.CompassMarker { offset: parcel.sub(position), icon: hud.CompassIcon.Diamond, name: "Parcel", color: .Some(PARCEL_COLOR) }
]
```

- The bearing is in degrees. North is -y of the offset, and 90 is +x.
- The line below the strip has the name and the distance of the marker in the middle.
- Without a colour a marker has the accent colour of the theme. `CompassIcon.Image(texture, uv)` draws a picture of the game, and the colour tints it.
- A game with its own look takes `CompassStrip` for the places on the strip, and `CompassMarker` with an icon type of its own. `CompassStrip.nearest_marker` finds the marker under the pointer.

## Many units and alerts

`interaction.BoxSelection` selects targets with the mouse. A target is known by its `kind` and its `index`, so use the kind of the unit as `kind`.

```blood
let selection = interaction.BoxSelection.new<UnitKind>()

if selection.update(context, app.renderer.view, own_units) { show_orders(selection.selected) }
selection.draw(mut app.canvas)
```

- A click selects one target, and a box selects each target that it touches. Shift adds, and Command turns a target on or off. A double click selects all targets of that kind on the screen.
- The left button belongs to the selection. The list holds only what the game passes, so pass only the units of the player.
- When a unit dies, call `selection.remove(kind, index)`.

`hud.Alerts` is a list with the most important alert on top:

```blood
let alerts = hud.Alerts.new<AlertKey>()

alerts.set(.HungryPeople, .Warning, "People are hungry", hungry_count, now)
alerts.add(.Raid, .Critical, "Raid", now, place: .Some(raid_position))
alerts.update(20.0, 120.0, 260.0, now)
if alerts.handle_input(context) is .Some(key) { if alerts.find(key) is .Some(alert) { if alert.place is .Some(place) { look_at(place) } } }
alerts.draw(mut app.canvas, now)
```

- `set` gives the count of a state, and 0 takes the alert away. Call it in each step. `add` counts one more event of the same key.
- A `Notice` goes away after `notice_duration` seconds. A `Warning` and a `Critical` stay until `resolve`.
- `is_pointer_over` tells that a click belongs to the alerts.

`save.IdList` keeps things that point at each other, such as people and beds. `add` returns an id that is never used again. `get`, `update` and `remove` take the id, and `rows` has all of them in the order of their ids. The list saves itself.

## A minimap

```blood
let small_map = minimap.Minimap.new(minimap.MinimapView { area: game_ui.Rect { x: 24.0, y: 24.0, w: 180.0, h: 180.0 }, center: math.Vec2.ZERO })
let lake = minimap.MapArea.new(shore)

small_map.view.center = player_position                                    // In each frame
small_map.view.ahead = look_direction
small_map.draw_background(mut app.canvas, theme.surface)
small_map.draw_area(mut app.canvas, lake, water_color)
for edge in network.edges { small_map.draw_road(mut app.canvas, edge.line, edge.config.half_width, 2.0, theme.muted_text) }
route_line.clear()
route.append_rest(mut route_line)
small_map.draw_line(mut app.canvas, route_line, 4.0, theme.accent)
small_map.draw_dot(mut app.canvas, goal, 4.0, theme.accent, true)
small_map.draw_arrow(mut app.canvas, player_position, look_direction, 8.0, theme.text)
small_map.draw_frame(mut app.canvas, 2.0, theme.text)
small_map.draw_north(mut app.canvas, "N", 12.0, theme.text)
```

- `ahead` is the direction that points up on the map, with a length of 1. Leave it at its default for a map with north at the top.
- `shape` is `.Round` or `.Square`. `meters_across` is the zoom.
- Things are drawn in the order of the calls.
- The last argument of `draw_dot` keeps the dot at the edge when its place is outside the map.
- `view.to_world(position)` turns a click into a place in the world, and `view.contains(position)` says whether the click is on the map.

## Fonts and languages

- `AppConfig.font` is the main font. `AppConfig.fallback_fonts` lists the fonts that give the characters which the main font lacks. The first font with the character wins. Each font is a TrueType file with a `glyf` table.
- `game_ui` measures and breaks text with the same fonts. Chinese and Japanese text also breaks between two characters.
- `localization.load<Texts>(folder, code, "en")` reads `en.json` into a struct of your game. For another language it puts the texts of that file over the English ones. `Texts` derives `std.Json`.
- A plural is a table of forms, for example `{ "one": "{count} save", "other": "{count} saves" }`. Its field in the struct is a `localization.PluralText`. `Localization.count_text` picks the form.
- An unknown key, a wrong type or an unknown value in braces stops the load with the file and the key. `Localization.missing_keys` lists the keys that the translation lacks. The game shows the English text for them.
- `localization.find_language(folder, platform.preferred_languages(), "en")` picks the first language of the player that has a file.
