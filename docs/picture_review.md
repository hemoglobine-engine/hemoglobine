# Picture review

An agent that opens a picture often misses a clear fault and goes on. So `tools/picture_review/picture_review.py` locks its tools until it has reviewed the picture. The hooks in `.claude/settings.json` start the script. It needs macOS and Python 3.

## What the agent does

1. It opens a picture with `Read`. The lock closes and prints the questions once. `status` prints them again.
2. It says what it works on: `work animation reload of the rifle`. The first word is a file in `tools/picture_review/questions/`.
3. It opens each part. A large picture is cut into squares, and a film into groups of moments. No part is made smaller.
4. It gives a `verdict`: the worst thing in each part, an answer to each question, and the flaws. The tools are free again.

A flaw stays open until a new verdict on a picture with the same file name does not name it. The agent must name each open flaw in its report. It can send a picture only after a review, and the caption must name its flaws.

Each agent has its own state in `out/picture-review/`. All verdicts go into `log.md` there.

## Films

A film shows moments in columns and views in rows. The program that writes `NAME.png` also writes `NAME.json` beside it:

```json
{"size": [3240, 1380], "columns": 9, "rows": 3, "box": [90, 40, 180, 400], "faults": ["Sway: hips 19 degrees at 1.6 s, limit 6"]}
```

- `size` is the size of the picture in pixels. A smaller copy is refused.
- `box` is optional: x, y, width and height in pixels of one cell, the same for all cells. Each cell is cut to it, so the hands are larger. It must hold the person and each prop in all moments, because nothing outside of it is shown.
- `faults` is optional. A verdict on a film with faults must name a flaw.

Without this file, a picture of 3240 x 1380 or 3240 x 1840 pixels counts as a film with 9 columns and cells of 360 x 460 pixels.

## In a game

The hooks of the game call a small script of its own, also with the name `picture_review.py`. That script passes these options on, and then its own arguments:

| Option | Meaning |
|---|---|
| `--questions FOLDER` | Questions of the game. A question with a new name is added, one with a known name is replaced, and so is `look_past`. A new file is a new kind of work |
| `--state FOLDER` | Where the state, the parts and the log go |
| `--command FILE` | The script of the game, which the lock prints in its commands |
