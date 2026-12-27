# 16. Using things: doors, wheels, levers, buttons

Code: `code/use.py`. Examples: `demo_hands.py pull | push | wheel | wheel2`. Read chapter 15 first.

### USE-1 The eyes are first
DO: Eyes jump to the thing, then the head turns, then the hand goes. The eyes leave the thing EARLY and go to the next place.
VALUE, before (+) and after (-) the event:

| Event | Eyes arrive before | Eyes leave after |
|---|---|---|
| hand grasps the thing | 0.42 s | 0.11 s after the thing begins to move |
| thing arrives at its place | 0.85 s | 0.03 s after the hand lets go |

[H15], averages. Where on the thing: near the line between the places of thumb and index [H11]. At a steering wheel the eyes are on the ROAD, never on the hands (USE-9).
DO: Known things need no look: a gear stick, the own pocket, a light switch in the own flat. Say in the plan which case it is.
CHECK: GATE-39. Eyes on the thing at least 0.2 s before the grasp.
IF BROKEN YOU SEE: a blind person, or a robot that stares at its hand.

### USE-2 Order in one frame: thing, hand, arm, body
DO:
```
1. the thing: angle of the door, of the wheel, travel of the button, from time or from physics
2. the hand: its frame on the thing (grip_on, Door.hand, Wheel.hand)
3. the body: a place from which the arm reaches (USE-5). The feet follow with steps (FEET-10)
4. the arm: arm(...) gives elbow and wrist angles
5. the fingers: from the saved grip. Solve them again only when the hand pivots or the thing changes
```
NEVER: move the hand by its own curve and the door by another one. They separate.
CHECK: GATE-37, GATE-32 (when the arm is stretched, `error` of `arm` is above 0).
IF BROKEN YOU SEE: a hand that opens the air beside the handle.

### USE-3 The wrist decides how to hold
A round bar can be held in many ways: the hand can roll round the bar, pivot on it by some degrees, and the elbow can swing. People use that so that the wrist stays far from its limits.
DO: Compute the three angles with `wrist_angles`, then minimise
```
strain = (flexion / 70)^4 + (sideways / 20 to the thumb, 30 to the little finger)^4 + (forearm twist / 80 palm down, 88 palm up)^4        limits: table of RIG-5
```
over elbow swing (at most 75 degrees each way), pivot (at most 30) and roll. `arm` does it in each frame, the elbow goes to the new place with a spring. `best_hold` finds ONE hold for a whole movement: the hold whose WORST moment is best. strain <= 1: inside the limits.
Rules that come out of it for the example body, computed:
- palm down with a hanging elbow is already at the limit of the forearm (90 of 80 degrees). The elbow must go out to the side
- a front handle that stands upright: strain 0.2. The same handle lying along the weapon, held palm up from below: 2.3, forearm 101 degrees
- before you turn something by a large angle, take it with the hand TURNED THE OTHER WAY, so that the end is comfortable
CHECK: GATE-38. FAIL outside the limits of the joint, WARN when the forearm twists farther than normal.
IF BROKEN YOU SEE: a hand that is screwed on backwards, a wrist like a wrung towel.
NO SOURCE for the power 4 and for the largest swing. The limits have one [S1] [S3].

### USE-4 Reach first, touch, then move
DO: The thing does not move before the hand has closed. After the end of the grasp wait 0 to 0.1 s, then move with a smooth start (`min_jerk`).
The cap of a button goes in only while the finger tip is on it (USE-10).
CHECK: speed of the thing is 0 in the frame of the first touch.
IF BROKEN YOU SEE: a door that opens for a ghost.

### USE-5 Where the body stands
DO: `stand(door, ...)`: the shoulder of the working hand is 0.80 to 0.90 of the arm length away from the wrist at the thing. The chest looks at the thing. The fingers point at most 40 degrees away from the line shoulder to wrist, seen from above. The trunk keeps 5 cm from the leaf.
When the thing travels more than the arm can follow: the pelvis travels too, `way_through` gives the place for each angle of the door. Feet: steps of chapter 05. To the side and backwards are normal at doors [H13].
CHECK: GATE-42, GATE-38, FEET-1.
IF BROKEN YOU SEE: a person who is pushed through by the door, or who opens it with a stick arm.
NO SOURCE for 0.80 to 0.90 and for 40 degrees. The wrist gate decides.

### USE-6 Door with a lever
**Table 16-1** Times and sizes

| What | Value | From |
|---|---|---|
| look at the handle | at least 0.42 s before the touch | [H15] |
| handle height | 0.86 to 1.22 m | [H17] |
| clear width | at least 0.81 m | [H17] |
| lever goes down | 0.5 ± 0.2 s, angle from the model | time of a knob [H16] |
| door opens by hand | 1.5 s for 60 degrees | way of the hand 0.8 m with the times of carrying [U14] |
| door closes by a closer | at least 5 s from 90 to 12 degrees | [H17] |
| spring hinge | at least 1.5 s from 70 to 0 | [H17] |
| force | at most 22 N inside, so the body leans a little, not much | [H17] |

DO, in this order:
```
eyes to the handle -> steps to stand(door, 0) -> reach -> close the hand -> lever down -> leaf starts to move while the lever is still down
-> lever back up between 5 and 25 degrees -> body walks with the leaf -> open the hand -> hand leaves -> walk through
```
Which hand: compute `best_hold` for both and take the smaller strain. Example body, hinges on the LEFT: pull: right hand 0.55, left hand 1.56. Push: right 1.01, left 1.08. So: the hand on the side of the LATCH. NO SOURCE that people do it like that: a trade site says the other hand.
Pull: the body steps back and to the side, out of the way of the leaf. Push: the body follows the leaf, the hand stays.
Go through when the gap is wide enough: `2 * width * sin(angle/2) >= shoulder width + 0.08`. Width 0.86 m, shoulders 0.45 m: 36 degrees.
After pulling, the person must go round the edge of the leaf: the hand lets go or changes to the edge BEFORE the body passes it.
In the two examples the wrist reaches 22 degrees to the thumb side: 2 over the average limit, inside the 5 that the gate allows.
CHECK: `demo_hands.py pull` and `push` pass. Fingers never in the leaf (GATE-34 with the leaf as a thing).
IF BROKEN YOU SEE: latch that opens without a turn, person who walks through the leaf, arm that comes out of the back.
NO SOURCE for the time in which people open a door.

### USE-7 Knob, push plate, sliding door, heavy door
DO:
- Knob: 50 mm wide, turns about 60 degrees, about 0.5 Nm [H14]. Hold it like a ball (`power_grip` with a `Sphere`), palm toward the leaf. The FOREARM turns it, not the wrist: 0.5 s one way, 1.8 s there and back both ways [H16]. The wrist goes toward the little finger in every hold [H14].
- Push without a lever: flat hand, fingers slightly open, wrist bent back at most 70 degrees, whole palm touches in the same frame. The push comes from the legs: the pelvis is in front of the rear foot (UPPER-16).
- A player who carries something may push the door with the thing or with the body [H23] [H29].
- Heavy: lean first, then the door moves. Lean = the centre of mass goes in the direction of the force until the moment is there. Some people lean back when they pull [H13].
CHECK: turn of the knob = turn of the forearm within 5 degrees.
IF BROKEN YOU SEE: a knob that turns inside a still hand.

### USE-8 Steering: both hands, regrip
VALUE: the wheel stands 69 to 78 degrees to the floor, its centre 46 to 56 cm in front of the shoulders and below them [H19]. 38 cm across in cars, 45 in trucks [H21]. 12 to 20 degrees of wheel turn the road wheels by 1 degree, 2.8 to 3.5 turns from end to end, normal driving below 90 degrees per second in 99.5 % of the time [H27]. The last three were seen only in the text of a search.
DO: `wheel_hands(angle, style, radius)` gives for each hand: place on the rim as a clock angle (0 = top, 90 = 3 o'clock, seen by the driver), holds or travels, height over the rim.

**Table 16-2** Turn to the right, wheel 38 cm. To the left: mirror.

| Style | Left hand holds from, to | Right hand holds from, to | One cycle |
|---|---|---|---|
| small corrections, up to 30 degrees | both hold where they are | | |
| hand to hand | 7:30 up to 11:30 | 12:30 down to 4:30 | 239 degrees |
| hand over hand | 8:30 over the top to 1:00 | reaches across, 10:30 over the top down to 3:30 | 285 degrees. Measured: 274 to 288 [H19] |

Grips from [H18] (one driver). Hand to hand ends beside 12 because two hands need 16 degrees each.
DO: At every angle at least ONE hand holds. The holding hand rides with the rim: 0 mm of slip along the rim. The other hand travels back and arrives with the SPEED OF THE RIM, not with speed 0 (Hermite curve in the code).
Hand to hand: the free hand loosens its fingers by 12 mm and slides on the rim. Hand over hand: it opens, goes off the rim, passes OVER the other arm (forearms at least 88 mm apart [H18]), comes back.
The hand pivots on the rim while it rides, and the elbow swings (USE-3). Without that the wrist goes to 58 degrees sideways, with it to 21. Elbow bend in the two examples 57 to 90 degrees, measured 19 to 109 [H18].
The function has no memory: the same angle gives the same hands. So the wheel can turn back at any moment without a jump.
CHECK: `demo_hands.py wheel` and `wheel2`. GATE-37 for each hold, GATE-38, GATE-41.
IF BROKEN YOU SEE: hands glued to the wheel until the arms are knotted, hands that slip, a wheel that turns alone.

### USE-9 The driver behind the wheel
DO: Eyes on the road: on the inside edge of the bend, 1 to 2 s before it, 72 % of the time within 5 degrees of that point [H20] [H22]. The wheel follows the eyes by about 0.8 s [H20]. The head turns into the bend with the eyes (UPPER-4).
Seat: the pelvis is fixed to the seat, the trunk leans against the force of the bend. The wheel moves first, then the car, then the trunk.
One hand: palm flat on the top of the wheel, elbow bend 22 to 96 degrees [H18].
Gear, signal, radio: the near hand leaves only when the other one holds and the wheel is quiet. It comes back to the place that it left.
CHECK: the turn of the eyes starts at least 0.5 s before the turn of the wheel, when the driver sees the bend.
IF BROKEN YOU SEE: a driver who looks at the hands, a doll in a seat.

### USE-10 Button, switch, key, trigger
DO: `finger_to(hand, "index", point)` puts the pad of the finger on a point that is given in the frame of the hand. It returns an error: above 2 mm the finger can not get there, move the hand. Other fingers relaxed or lightly closed. For a wall button the whole arm brings the finger, the finger stays almost still.
`press(button, inward, depth, u)`: the tip goes on a line. It touches at 0.5, is deepest at 0.75. Travel of the cap = travel of the tip after the touch.
Trigger: index lies straight beside it until the shot, then only the middle and last joint close. The rest of the hand does not move.
Keyboard, piano: each finger goes to its own key, the hand moves so that every needed key is within 20 degrees sideways.
CHECK: tip to cap at most 2 mm from touch to release. The cap is never lower than the finger pushed it.
IF BROKEN YOU SEE: a finger through the button, a button that goes in before the touch.
NO SOURCE for the time of a press. Start with 0.3 s and say so.

### USE-11 The game and the hand want different things
DO: The rule of the game wins, the picture follows it without a lie:
- The answer comes at once: door unlocks, sound, light. The hand may be late (POSE-11).
- Bring the body to its place DURING the last steps, at most 0.1 m and 15 degrees for each step, never by sliding while a foot stands (FEET-1). NO SOURCE for the two numbers.
- The last centimetres: the hand goes to the real grip in 0.1 s with a smooth curve [H25].
- The player leaves: open the hand, leave by the way in, at once. Never finish the clip first.
- The player only wants "open". The game turns the handle, the player does not have to [H24].
CHECK: press the button for "use" and walk away after 0.1, 0.3, 0.6 and 1.0 s: no pop (GATE-41), no foot slides (GATE-05), door stays in a state that is allowed.
IF BROKEN YOU SEE: a player who is pulled to the door by magic.
