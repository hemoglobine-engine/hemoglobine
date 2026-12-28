# Effects and display treatment

Study [08](../reference/notes/08.md) · [11](../reference/notes/11.md) · [17](../reference/notes/17.md) · [18](../reference/notes/18.md) · [19](../reference/notes/19.md) · [22](../reference/notes/22.md) · [23](../reference/notes/23.md)

## FX-1 Split the visible scales

Capture a full-resolution world with surface sampling intact. Toggle only the world render scale, then only the final colour treatment. In study 08 large blocks on the wall stand beside fine detail elsewhere. A uniform pixelation pass cannot produce that difference alone.

**Check** Pan sideways. Identify marks fixed to the surface, effects fixed to the display and any jumping boundaries.

**If it fails** If UI and near wall break into equal squares, composite UI after upscaling. If surfaces crawl while the HUD holds, investigate mips and specular aliasing first.

## FX-2 Test a restrained dither

Use a high-precision gradient as a control. Try fewer colour levels at native resolution, first without dither and then with some. In this engine these are `Film.color_levels` and `Film.ordered_dither`. For another renderer see [finish.glsl](../tools/finish.glsl). A small ordered pattern, a fine noise texture and no pattern are separate experiments. The algorithm of the reference pictures is unknown.

**Check** Inspect sky, midtone wall and dark doorway at rest and in motion. Reject visible crossing stripes, patterned shadows or dominant grid structure.

**If it fails** Raise the number of levels or reduce the amplitude. If the problem is already present in the control, inspect the source texture and output precision.

## FX-3 Separate a burst into parts

Place a brief core at the contact, add a coloured envelope and sparse directional fragments. Use the hit normal or motion vector for the main axis. Fade fragments separately. Design an original footprint instead of borrowing a spell symbol.

**Check** Freeze on peak intensity. Identify the origin, direction and target even with bloom off. Check the frame immediately after.

**If it fails** If the whole wall flashes, reduce illuminated area and cap overlap. If motion is muddy, shorten the envelope before shrinking the core.

## FX-4 Keep traversal readable

The views of studies 18, 22 and 23 share a bright horizontal spread below a recognisable destination. Keep the centre open. Invent a cue such as two short pressure ripples coming off the floor. Tie its start and end to the actual movement state.

**Check** Test each hand in a bright exterior and a dark opening. Freeze the worst overlap. The next surface must still be identifiable.

**If it fails** Shift the cue to the sides, lower its opacity over the sightline and remove any full-screen flash that erases the route. Judge duration from a moving capture.

## FX-5 Budget transparent layers

Separate opaque silhouettes, masked details and translucent light. Keep emitters tightly bounded. Profile the busiest view at the actual target size. Invisible transparent pixels may still cost work.

**Check** Compare GPU time and an overdraw view with effects active and inactive. Record the upper tail and worst frame during the same route.

**If it fails** Reduce covered area first. Replace stacks of full-screen quads with local geometry or a single composite. Recheck depth ordering around the weapon.
