# Saves and sound

## Saves

A game derives `std.Json` for a struct with its state, and names its slots in `AppConfig.saves`:

```blood
let saves = application.SaveConfig { folder_name: "My Game", slot_names: ["slot_1", "slot_2"] }
let save_files = saves.files()
let save_worker = application.new_scoped_save_worker(save_files)
scope {
    let save_task = fork { save_worker.run(save_files) }
    play(mut app, save_worker)
    app.finish_saves(save_worker)
    save_worker.stop()
    let _ = std.tasks.Task.join(move save_task)
}
save.Worker.release(move save_worker)
```

- The game starts the worker, because a task in Blood cannot outlive the `scope` that starts it.
- Call `app.update_saves(save_worker)` once in each frame. A background worker reads and writes the files when available. With a single worker or an inline fork, the calling thread processes the next request and can wait for disk I/O.
- To know the slots before the first menu, call `update_saves` and then `finish_saves` once.
- `app.save(slot, title, state)` saves the state as it is at that moment. `app.load(slot)` asks for a saved state.
- `app.finish_saves(save_worker)` waits until the last save is on the disk. Call it before stopping the worker, then join it before `app.stop`.
- `app.take_save_events()` tells what is done: `Saved`, `Loaded` with the state, or `SaveFailed` and `LoadFailed` with the reason. Read the state with `state.decode<GameState>()`. The log also gets each error.
- A number of the state must be below 100 million, because a larger one is mostly a fault of the game. Save a full u64, such as a seed or a time in milliseconds, as `save.JsonU64`. `rand.Pcg` and `rand.GameRandom` save themselves.
- `app.saves.slot_list` is the list of slots for `menus.Screen`. `app.saves.has_unsaved_progress()` tells whether steps ran since the last save.
- `save.SlotFiles.add_autosave_slots(count)` and `save.Manager.new(slot_count, autosave_count)` add slots for autosaves after the slots of the player. `Manager.is_autosave_due(interval_seconds)` tells when to save, and `slot_list.next_autosave_slot()` gives an empty slot or the oldest readable one. It returns None when all automatic slots are unreadable.

- `SaveConfig.autosave` adds slots after the slots of the player. Call `app.autosave(title, state)` once in each frame. It saves when `interval_seconds` of play are over since the last save, first into an empty slot and then over the oldest readable one. It is off without that field.
- `samples/room` shows it with the save states of the journal, the map, the stats, the dialogue, the music, the radio and the camera.
- `app.save` makes the text of the state in the frame. A game with a state of many megabytes uses `save.Manager` with its own type, as `samples/save_and_replay` does. Then the worker makes the text.

### Loading saves after an update

Open **Load** to see why a slot cannot load, even if no slot can be used. **Continue** selects the newest readable save. The game scans the files before opening its menu and reads the chosen file again on load. Neither operation writes the file. The worker upgrades a temporary copy in memory. A later save writes the current format atomically. Automatic saves skip unreadable slots and check again before replacing a file. The manual save page still asks for confirmation before replacing an occupied slot.

Each new slot stores a 64-bit FNV-1a checksum in `header.fingerprint` as decimal text. It covers the exact JSON value of `state`, including internal whitespace. A mismatch shows **Damaged (content changed)** before any upgrade. Older saves without this field still load.

Before overwriting `slot_1.json`, the worker atomically copies the existing bytes to `slot_1.json.bak`. A failed copy aborts the save. A manual save keeps the existing backup when the primary fails validation, so a recovered slot still has its fallback after the next write. If the primary file is missing or unreadable, the reader checks the backup with the same checksum, upgrades and validation. **Load** marks a recovered slot **Backup** and **Continue** uses its original save time. Automatic saves leave these slots alone. After a `Loaded` event, call `app.saves.slot_list.slots[slot].from_backup()` to show a notice. The recovered header’s `recovery_reason` explains why the primary could not load. A failed backup never replaces the primary reason on the menu.

A slot stores its format in `header.version`. An absent version means zero. Application games start at version one. The engine removes the former `json` wrapper from the version-zero payload. A rules game then has a round with `seconds` and `state`, where `state` is the game's own value. The worker checks the whole round against the current rules type before marking it readable.

When a field changes name, append a step to `rules_game.GameConfig` in `save_upgrades`. To read an old field called `coins` as `gold`, use `.Rename { path: ["state"], old: "coins", new: "gold" }`. Each path element names an object field, starting at the round. An empty path targets the round itself. The path and old field must exist and the new field must be absent. `.Unwrap("key")` takes the named value as the entire next state. One step advances one version. Keep released steps in their original order. A file at the current version skips all steps.

For a custom application, set the `format` field in `application.SaveConfig` to a `save.Format` with your own `steps`. Those paths start at the value given to `app.save`. To check that type during a scan, pass the same optional validator to `worker.run`, `app.update_saves` and `app.finish_saves`. It takes the upgraded JSON and returns a short refusal or None. Construct the function in each task. A direct typed worker uses the format in `save.SlotFiles` without the application step and decodes its own type.

Custom menus that match `save.Slot` should now match `.Corrupt(reason)` and `.Incompatible(reason)`. Use `slot.reason()` for the message alone. When storing `save.EncodedState` outside application slots, account for its new JSON representation. It encodes the payload directly.

The reader refuses newer versions, missing or conflicting fields, invalid JSON, unsafe numbers and states that fail decoding. No step guesses the meaning of a field or converts units or array elements. Open **Values** in the drawer of the editor to inspect the running rules game's decisions under **Saves**.

## Sound

- `AppConfig.audio_setup` lists the sounds. `game_audio.Setup` gives a handle for each group, sound, loop and playlist.
- `app.play_sound(cue)` plays a sound, and `app.play_sound_at(cue, position)` plays it at a place in the world.
- `app.set_sound_loop`, `app.set_engine_sounds` and `app.set_music` set what goes on. `app.set_volume` and `app.set_group_volume` take a volume from 0 to 1.
- `Cue.priority` protects a sound. When many sounds play, one of a higher priority keeps its loudness, and the others go down. It also keeps its voice.
- `Cue.min_interval` and `Cue.max_voices` limit one sound, for example the hits of a shotgun or the steps of a crowd. Without them a sound has no limit of its own.
- `game_audio.PrototypeSound` has made sounds for a first version: click, step, shot, hit, alarm, jump, bounce, pickup, success and fail. `game_audio.ToneSynth` makes others from a list of notes.
- `game_audio.WaveformSynth` describes a whole sound with a few numbers: one of five waveforms (sine, square, saw, triangle or noise), a start and an end pitch, a length, a volume, an attack time and a fade. A second wave can bend the tone. Noise, a low pass and overdrive are optional. Use it as `.Waveform(game_audio.WaveformSynth { waveform: .Square, start_frequency: 988.0, end_frequency: 1319.0 })` in a sound effect, a loop or a playlist. The same recipe and seed always give the same samples, and each sound starts and ends in silence. `samples/tunes` writes one sound of each form with `--waves FOLDER`.
- `game_audio.PrototypeLoop` has loops for an engine, a skid and rain. Give the engine to `Setup.add_engine_sound` with `PrototypeLoop.engine_sound()`, and the others to `Setup.add_loop` as `game_audio.LoopedSound { source: game_audio.PrototypeLoop.source(.Rain) }`.
- `game_audio.Gearbox` makes an engine sound like a car. Call `gearbox.step(speed, throttle, seconds)` in each step, and pass `gearbox.engine_state(vehicle, sound, position)` to `app.set_engine_sounds`.
- The player hears from the camera position and its right and up directions in `begin_scene`. `app.set_listener` sets another place, for example the head of the hero.
- A sound with a place keeps the loudness and the panning of its first moment. Give its group or the sound itself a space, and it follows its thing: `let world = setup.add_space(mixer.Space { falloff: .Inverse { reference: 2.0, greatest: 80.0 } })`, then `setup.add_group(0.0, .Some(world))`. A space holds the falloff, the cone, the size, the shift of the pitch by speed and the loss of high tones in the air.
- `game_audio.Player` has the calls for sounds that move: `play_moving`, `move_sound`, `stop_sound` and `place_loop`. Engine sounds follow their `EngineState`. A sound that nobody can hear costs nothing and comes back in time.
- `Player.set_listening(.Headphones)` gives each ear its own sound. Set `Setup.head_filters` to `assets/sound/kemar.head` of the engine for the full effect, and name its source in your credits (`assets/sound/kemar.txt`). An app needs its own copy of the file.
- Rooms: set `Setup.room_count` to 2, and give the level's rooms to `Player.set_zones(acoustics.Zones { zones, openings })`. An `acoustics.Zone` is a box with a `mixer.Room`, for example `mixer.Room.HALL` or `mixer.Room.of_walls(size, 0.02, 0.05)`. Each sound with a space fills the reverb of its own zone, and the ear hears a blend between two zones. An `acoustics.Opening` is a door: through it the sound of a closed room comes out. `Player.set_opening` opens and closes it.
- Walls: call `Player.trace_walls(world, walls)` once in each frame, with a world that answers `interfaces.WorldQueries` and with `acoustics.Walls`, the list of what each material of the world takes from a sound (`acoustics.Wall.BRICK`, `acoustics.Wall.GLASS`). What is behind a wall gets quieter and duller, and it comes from the nearest open door if that way is louder. Start short sounds with `Player.play_in_world`, so the walls count from their first moment.
- The app also offers the moving sound and wall calls above. Use `App.set_sound_zones` and `App.set_sound_opening` for rooms and doors, and `App.set_listening` for headphones.
- For a moving file, give `game_audio.StreamConfig` a space or a group with a space. Call `app.place_stream(stream, place)` before `app.play_stream(stream, path)` and as it moves. `app.set_stream` changes the gain, speed and low pass. A stereo file stays stereo unless it has a place in space.
- Pass `true` as the last argument of `app.play_stream(stream, path, position, true)` to loop a file. For an exact region use `app.prepare_stream` with a `game_audio.FileLoop` in frames of the original file. The first frame is included and the end frame is excluded. The file worker repeats short regions to fill its buffer without a gap.
- On a Mac the engine decodes `.ogg` files with Ogg Vorbis itself, in small pieces while they play. They have one or two channels and any rate, and they seek and loop like the other music files. It reads the whole file once when it opens. The refusal of a damaged, cut off or empty file, and of one with more channels, has its own reason. Streams that follow each other in one file must have the same rate and channels.
- The log names each music file that cannot open, with the reason. Without the app, `Player.take_file_problems` gives the same text.
- A game that ships the engine names the copyright of the decoder. The texts are in `modules/foundation/platform/vorbis/libogg/COPYING` and `modules/foundation/platform/vorbis/libvorbis/COPYING`.
- Without an audio setup these calls do nothing. So the rules can call them in a run without sound.
- `app.sound_cost()` gives the time that the last block of sound took, the longest time since the sound started, and the number of blocks that took longer to make than they play. It gives nothing without a sound output and before the first block. The view **Averages** of the page Profiler in the editor and the command `profile` show the same values.
- On macOS the output buffer starts at 25 ms. Two gaps within 10 seconds make it 10 ms longer, by two steps at most. After two minutes without a gap it becomes one step shorter, and the sound fades out and in again for that, 40 ms each. A device that cannot take a length keeps the nearest one. `app.sound_buffer()` gives the length that the device took and the number of gaps, and the log has a line for each change. On Windows it gives nothing, and the buffer has the size that the system offers.

Call `setup.duck_under(music_group, speech_group)` to lower a group under dialogue. Both groups must already exist. The optional `game_audio.Ducking` settings use a threshold in dB, a positive reduction in dB and attack, hold and release times in seconds.

### Speech that the game makes

`setup.add_speech(.Some(music_group), .Some(ambience_group))` adds one channel for raw speech, such as a made voice. It returns the group of the channel, and `app.set_group_volume` sets its volume. While a line sounds, music goes down to 42% and ambience to 55% of their volume. Both fall within 200 ms and come back within 700 ms, and a silent place in the line does not bring them up.

- `app.speak(samples)` takes the next piece, as mono samples at 48 kHz, and returns how many it took. Up to 4 seconds can wait. Give the rest again in a later frame. Pieces that come in time play as one line, and a piece that comes late leaves a gap.
- `app.speech_left()` gives the seconds that still wait.
- `app.cut_speech()` fades the line out within 50 ms and drops the rest of it. What you pass to `app.speak` after that call starts when the fade is over.
- `app.pause_speech()` fades the line out within 30 ms, and `app.resume_speech()` goes on with the next sample. The channel stays paused after a cut.
- `app.speech_loudness()` gives the loudness of the line from 0 to 1, for example to move a mouth. The volume of the group does not change it.

Spoken files still play as streams or sounds. Lower other groups under them with `duck_under`.

### An impulse response for a group

For early reflections or a short recorded room response, call `mixer.ImpulseResponse.new(samples)` with mono samples at 48 kHz. It accepts 1 to 24,000 finite samples in the range −1 to 1. Pass the result to `setup.add_convolution(group, move response, mix)`. A mix of 0 is dry and 1 is fully wet. The same response filters left and right separately. The mixer reserves its buffers at startup. Longer reverberation is still available through the room system.

### Timing a stream

`app.sound_frame()` gives the first sample the mixer can still change. There are 48,000 frames per second. Call `app.prepare_stream` for each layer, wait until all report `app.is_stream_ready`, then pass the same frame to each `app.start_stream_at`. An order can fail if the queue is full. Retry with the original frame to stay in sync. A late voice skips ahead by the missed time. `app.stop_stream_at` starts its fade on the requested frame.

`game_audio.BeatClock.new(meter, first_frame)` returns a clock for a valid `game_audio.Meter`. Its tempo counts the beat units per minute. Call `clock.next(frame, .Beat)` or `clock.next(frame, .Bar)` to find the first boundary at or after a frame. Allow time to send the orders before the mixer reaches it. `app.read_beats(mut clock, mut events)` appends each newly rendered beat, counting beats and bars from zero. On live output, `event.heard_time` estimates the time in seconds of `platform.system_uptime` when the beat reaches the device. This includes the limiter and output latency.

### Sections, layers and stingers

Call `setup.load_score(path, group)?` before giving the setup to the app. Use a group without a space so Doppler cannot change the tempo. Keep the returned `game_audio.Score` with that app. The loader checks the JSON and the audio file headers before taking streams. It needs two streams per layer of the largest section, plus one per stinger.

The JSON object has these fields.

| Field | Meaning |
|---|---|
| `meter` | Object with `tempo` in beats per minute, `beats_per_bar` and optional `beat_unit` (default 4). |
| `sections` | Nonempty list of objects with a unique `name`, a positive number of `bars` and a nonempty `layers` list. |
| `transitions` | Optional list of allowed moves. Each object names `from` and `to` sections and can set `boundary` (Beat or Bar, default Bar) and `fade_time` in seconds. To restrict where the change can happen, supply `exits`, an increasing list of zero-based beat numbers in the repeating source section. Each must fall on the specified boundary. |
| `stingers` | Optional list of one-shot sounds. Each object has a unique `name` and a `file`. Optional fields are `boundary` (default Beat) and `gain` (default 1). |

Each layer names a `file` relative to the JSON file and can set a `first_frame` and a `gain` from 0 to 1. Starting there the file must hold all the bars of its section. Optional `rise` and `fall` objects each have a `low` and a `high` between 0 and 1. The gain fades up over the first range and down over the second as the game value increases. Silent layers continue playing in time.

1. Call `app.request_section(mut score, name)`. The first request can name any section. Later requests return false if the transition is missing or another change is still in progress.
2. Each frame call `app.step_score(mut score, value, mut events)` with a game value from 0 to 1 and a reusable vector of beat events. It starts each change at the first allowed beat after the files are ready. A false result indicates missing audio or a failed stream.
3. Call `score.trigger_stinger(name)` to play a short sound on its next available beat or bar. Each stinger can hold one request while it plays.
4. Call `app.stop_score(mut score)` to end playback and release the files.
