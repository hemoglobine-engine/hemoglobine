# 17. First person

Code: `code/view.py`. Example: `demo_hands.py gun`. Camera axes in this chapter: x = RIGHT, y = up, z = forward. Read chapters 15 and 16 first: a hand in first person is 40 cm from the eye, every mistake is large.

### VIEW-1 Choose one of two builds
| | Arms only | Whole body |
|---|---|---|
| what the player sees | arms and thing, drawn with their own fov | the real body of the character |
| camera | leads. Arms are its children | sits on the head, but smoothed |
| other players, mirror, shadow | need a SECOND, whole body | the same body |
| good for | shooting, fast turning | driving, climbing, doors, looking down at the feet |

DO: Say in the plan which one. Whole body: chapters 05 to 08 for the legs. Arms only: nothing of the legs is drawn, and the shadow comes from the second body. The first-person mesh throws no shadow into the world [H33].
Order in one frame: `input -> camera -> target of the weapon or thing -> both hands -> arms -> fingers -> draw`. Whole body: animate the body first, then read the camera from the head, then draw. Otherwise the picture is one frame late [H37].
CHECK: turn the view by 90 degrees in one frame: the arms are at their place in the SAME picture.
IF BROKEN YOU SEE: arms that tremble behind the camera.

### VIEW-2 The camera belongs to the player
DO: The input of the player turns the camera in the same frame, without smoothing, without an animation on top that the player did not start.
NEVER: turn the camera to the handle, to the hand, to a speaker. Bring the hand INTO the picture instead (VIEW-9).
Whole body: camera at the eyes. Take only the place of the head, not its rotation. Head turns relative to the trunk by at most 80 to 90 degrees (UPPER-4), one build stops at 91 [H37]. Beyond it the trunk and the feet follow (MOVE-4).
The up and down of the head goes to the camera only as far as the player allows it: a switch and a slider for camera bob, sway, shake, and a slider for the fov [H38].
VALUE: steps of the ground are smoothed over 0.2 s, crouching over 0.1 s, a hit turns the view for 0.1 s and lets it back in 0.4 s [H31].
Sickness follows the SPEED of a swinging picture, not its frequency alone [H39]: halve the size or halve the frequency, both help. Head movement of clips made for the third person makes people sick [H37].
CHECK: input 0, character stands: camera moves 0.0 mm and 0.0 degrees when all switches are off.
IF BROKEN YOU SEE: players who stop after ten minutes.

### VIEW-3 Looking around in first person
The camera IS the eyes. So eyes and head of the own body must follow the camera, and the others must see it:
DO: Own body for other players: UPPER-4 shares the look between eyes, head and chest. The feet turn when the look passes 50 to 90 degrees.
Arms: they follow the look with a delay (VIEW-7), up and down with the whole arm from the shoulder.
A look DOWN shows the own chest and feet in a whole body build. Arms only: nothing. A player who looks down sees no legs: decide with your user whether that is right.
Scripted looks (somebody calls, an explosion): sound and light on that side. Not the camera.
Free look while driving or climbing: head only, at most 90 degrees each side, returns when the player lets go, in 0.2 to 0.8 s (UPPER-5).
CHECK: film the own body from outside while the player looks around: GATE-05 and UPPER-4 hold there too.
IF BROKEN YOU SEE (from outside): a body that turns on the spot like a turntable.

### VIEW-4 Nothing covers the aim point
DO: Keep a cone round the middle of the picture free of hands, weapon and sleeves. Its size = size of your crosshair + 0.5 degree, 2 degrees when you know nothing (NO SOURCE).
Weapon low and to the side. Reload with the hand that does not pass in front of the view, and stretch the movement so that it reads [C39]. Smoke, muzzle flash: also outside the cone or shorter than 0.05 s.
Only when aiming through the sights the weapon goes to the middle (VIEW-8).
CHECK: GATE-43 in all frames: walk, turn, jump, reload, use.
IF BROKEN YOU SEE: a thumb on the enemy.

### VIEW-5 The arm never ends inside the picture
DO: The upper arm goes on behind the camera. When a pose shows its end: longer sleeve mesh, or bring shoulder and elbow down. In an arms-only build the shoulders may be somewhere else than in the real body: say so in the report. They still have fixed bone lengths (RIG-3).
CHECK: GATE-45, with the LARGEST fov that the player can choose, and looking fully up and down.
IF BROKEN YOU SEE: a cut sleeve, a view into the hollow arm.

### VIEW-6 Fov, near plane, walls
DO: Three problems, three tools:
1. The world fov is wide (90 and more), arms would look stretched at the edge. Draw the arms with their own, smaller fov. VALUE: 40 [H35], 45 to 60 [H36]: examples of programmers, not measurements.
2. The weapon goes into walls. Scale arms and weapon toward the camera: every point `p -> k * p`. The picture is the SAME, because `x/z` does not change. `shrink(points, near, room)` computes `k`: the farthest point must stay inside the collision body of the player.
3. The near plane cuts. The nearest point times `k` must be more than `near`. A long rifle can not satisfy both [H34]. Then pull the weapon back or turn it up at walls.
Formulas (`fov` = horizontal, `aspect` = width / height):
```
vertical fov  = 2 * atan(tan(fov/2) / aspect)
place on the picture: x / (z * tan(fov/2)),  y * aspect / (z * tan(fov/2))        both -1 to 1
arm point -> world point behind the same pixel:  x * tan(world/2) / tan(arms/2),  the same for y,  z stays        in_world()
```
DO: Everything that starts at the weapon and lives in the world (flash, shell, laser, thrown thing) starts at `in_world(point)`.
Everything in the world that the hand touches (door, wheel, button) is drawn with the WORLD fov: during the touch the arms use the world fov too. Blend the two in 0.2 to 0.3 s (NO SOURCE).
Unreal has both as settings: first person field of view and first person scale 0.001 to 1 [H33]. Shadows need the second body [H33].
CHECK: GATE-44. For the touch: project the finger tip and the button with the fov of each: at most 2 pixels apart.
IF BROKEN YOU SEE: a hand that presses beside the button, a barrel in the wall, a hole in the wrist.

### VIEW-7 The weapon moves, the hands are its children
DO: One target frame for the weapon in the camera = resting place + sum of these offsets. Then both hands from their saved grips (HAND-8), then `arm` for each side. Never move the two hands one by one.
**Table 17-1** Offsets of shipped games, in metres and degrees. 1 inch of the games = 0.0254 m

| Part | Function | Size | From |
|---|---|---|---|
| walking, to the side | `bob` | up to ± 0.023 m at 8.1 m/s, falls with the speed, once per STRIDE | [H30] |
| walking, up and forward | `bob` | up to ± 0.003 m, once per STEP | [H30] |
| walking, roll / pitch / yaw | `bob` | up to ± 0.6 / 0.4 / 0.3 degrees | [H30] |
| standing | `idle` | 0.4 degrees, once in 6.3 s | [H31] |
| view turns | `Lag` | 0.025 m behind for each radian per second, returns with rate 5 per second. A turn of 90 degrees in 0.5 s: 76 mm | [H30] |
| looking 45 degrees down | `Lag` | 40 mm back, 34 mm to the side, 23 mm down | [H30] |
| landing | `landing` | 0.15 s down, 0.30 s up, a quarter more than the camera | [H31] |
| shot | `kick` | top after 0.05 s | [H32] |

DO: The phase of `bob` comes from the walk that moves the feet and plays the step sounds: `stride_phase`. NEVER from a clock of its own: then the sound and the picture separate. When the player stops, the speed goes to 0 smoothly and the offset with it.
In the air: no bob. The phase waits.
The kick goes to the weapon at once, to the camera only as far as the design wants it. Later shots of a burst are smaller. Example of one engine: first shot 3.0, next ones 0.5 [H32]. Size of the kick: decision of the designer.
A weapon that is bare arms, a torch, a cup: the same offsets with half the size (NO SOURCE).
CHECK: speed 0, no input: only `idle` is left. Offsets at 30 and at 120 frames per second differ by less than 1 mm. GATE-37 for both hands.
IF BROKEN YOU SEE: a weapon glued to the glass, or a weapon that swims while the hands stay.

### VIEW-8 Aiming through the sights
DO: The target frame of the weapon goes from the resting place to the aiming place with a smooth curve (`min_jerk`, or a cubic [H32]), place and rotation in the same time.
Aiming place is COMPUTED: the line rear sight to front sight lies on the axis of the camera: `x = 0, y = 0` for both points.
In the aiming place multiply `bob`, `idle` and `Lag` with 0.1 to 0.2 (NO SOURCE), else nobody can hit.
Both eyes of the character are behind the sight in the body that others see: cheek on the stock.
CHECK: both sights within 0.05 degrees of the middle of the picture, over the whole hold. The shot flies along the camera axis.
NO SOURCE for the time from hip to aim. It is a value of the game, ask your user.
IF BROKEN YOU SEE: shots that land beside the sight.

### VIEW-9 Doors, wheels, buttons seen by the own eyes
DO: The same programs as chapter 16. Additional rules:
1. The hand enters the picture from BELOW or from the side of its own shoulder, never from the middle.
2. It is visible at least 0.2 s before the touch (NO SOURCE), else the player does not see what opened the door.
3. When the player does not look at the handle: the hand still goes there. The door opens anyway. No camera turn.
4. The weapon: goes down with the free hand taking over, or one hand holds it and the other opens. A two-handed weapon: the second hand leaves its grip, the weapon sinks by the weight. Or push the door with the weapon [H29].
5. Steering: hands and wheel are part of the car, not of the camera. Whole body build, world fov. The camera is on the head: it leans in the bend but the player can switch that off.
6. A game without shown hands is better than a game with hands that touch nothing. Never show a hand that ends in front of the thing.
CHECK: GATE-34, GATE-36, GATE-37, GATE-45 with the camera of the player at the largest and the smallest fov.
IF BROKEN YOU SEE: a flying glove.

### VIEW-10 Reload, change, inspect
DO: Write a list of parents over time. A magazine has four: weapon, hand, world or pocket, weapon. At each change the rule HAND-9: place and speed of the thing do not jump.
Order for a magazine: eyes may stay on the enemy, main hand turns the weapon by 10 to 30 degrees so that the slot is seen (NO SOURCE), second hand goes to the pocket (outside the picture), comes with the magazine, puts it in along the AXIS of the slot, pushes, goes back to its grip.
The game gives the bullets at the moment of the click, not at the end of the clip. Interrupting is allowed after the click (POSE-11).
Weapon change: the old one leaves the picture downward, the new one comes from there. The hands are never empty in the picture.
CHECK: parent list has no gap and no two parents at once. Direction of the magazine and of the slot differ by less than 2 degrees in the last 5 cm.
NO SOURCE for the times. They are values of the game.
IF BROKEN YOU SEE: a magazine that glides through the metal, a hand without a purpose.

### VIEW-11 Running, jumping, climbing with visible arms
DO: Empty hands stay out of the picture while walking. In a run they come up on the sides: UPPER-3 and RUN arms, seen from the eyes. Left and right alternate, half a stride apart.
Ledge, ladder, wall: the hand is a child of the WORLD from touch to release (HAND-8). The camera moves, the hand does not. Hands change one after the other, at least one holds.
Landing: `landing` for camera and weapon, the drop comes from the depth of JUMP-5.
CHECK: distance hand to rung 0 to 2 mm in the world while the camera rises.
IF BROKEN YOU SEE: hands that slide up the ladder with the body.
