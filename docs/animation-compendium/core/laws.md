# Animation rules

**Obey the rules as they are written. If a rule of this book and your own idea differ, the rule wins. If your user and this book differ, your user wins.**

## The ten laws

1. A foot that touches the ground does not move. (FEET-1)
2. In the air only gravity moves the body. (JUMP-1)
3. Bones never change their length. (RIG-3)
4. The pelvis is placed BEFORE the legs are solved, never after. (FEET-2)
5. Speed = stride length / stride time. One of the three is computed, never chosen. (FEET-15)
6. Nothing jumps from one frame to the next: no place, no rotation, no speed. (TIME-4)
7. All smoothing uses the exact formulas with `dt`. (TIME-2, TIME-3)
8. Left means the character's own left. The axes are proved with numbers before the first motion. (AXES-1 to AXES-5)
9. Every number has a source: a table of this book, your rig, your user, or a computation. A number without one is marked `# no source` in the code and named in the report. Never tune by trying. (WORK-10)
10. It is finished when the gate passes on positions from the RUNNING program. Not when it looks good to you. (CHECK-1)

## Units and scale

Units everywhere, unless a line says otherwise: metres, seconds, degrees, kilograms, axes x = left, y = up, z = forward. In the code for legs and trunk angles are radians, in `hand.py`, `use.py` and `view.py` they are degrees. Chapter 17 alone uses camera axes: x = RIGHT.
`H` = body height. `L` = length of the straight leg: thigh + shank + height of the ankle above the sole. `v_hat = v / sqrt(9.81 * L)`.
