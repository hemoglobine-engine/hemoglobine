# Light, atmosphere and colour

Study [03](../reference/notes/03.md) · [04](../reference/notes/04.md) · [05](../reference/notes/05.md) · [06](../reference/notes/06.md) · [09](../reference/notes/09.md) · [10](../reference/notes/10.md) · [11](../reference/notes/11.md) · [12](../reference/notes/12.md)

## LIGHT-1 Choose a value range by scene

The coast of study 01 measures 55 / 121 / 193. The bridge of study 06 measures 34 / 46 / 72. Those are P10 / median / P90 display codes. Use the relationship between broad daylight and compressed interiors as a cue. Derive your own baseline from approved frames.

**Check** Lock the camera and compare a grey view, a lit view and the grade. A change in palette should leave the route legible.

**If it fails** If both scenes converge to one median, test fixed exposure. If they only differ after a LUT, revise the light rig first.

## LIGHT-2 Place a source and its receiver

For a warm local source, identify the floor, face or edge receiving it. In study 10 the warm light reaches the ground around two people. Choose a practical light, then set its reach before adding glow. Keep a patch of cool shade against it.

**Check** Turn off the emissive surface and bloom, leaving illumination on. Point to the source using the receiving surfaces alone.

**If it fails** If placement is ambiguous, move the source closer to a receiver or introduce a shadow break. If every surface is orange, reduce reach and check global colour balance.

## LIGHT-3 Derive simple distance haze

For homogeneous air, try transmission T = exp(−σd) and mix linear scene colour with air colour using weights T and 1−T. Choose T at an authored distance, then σ = −ln(T)/d. A starting choice T = 0.5 at 40 m gives σ ≈ 0.01733 per metre. This is a proposed model, and the engine’s own mist has the same form: `mist_density` is σ. Depth along the ray matters near wide screen edges.

**Check** View identical dark pillars at 0, 40 and 80 m in a constant test field. With the example settings their contrast relative to the air colour should scale as 1, 0.5 and 0.25 before tone mapping.

**If it fails** If the foreground lifts, check depth units and double application. If a bright halo follows the camera, separate distance haze from a lens effect.

## LIGHT-4 Protect a dark route

Study 12 has 78.42% of its sampled area below code 8. Treat this as a stress case. Keep a shaped opening or reflected streak on the route. Tune visibility with local light and preserve a brightness adjustment.

**Check** Cross in both directions after a bright view. Ask a viewer to locate the safe step on a dim and a bright display.

**If it fails** Lengthen the cue or lift local bounce. A global black lift can wash out the room and leave a featureless exit.

## LIGHT-5 Hold the grade to a purpose

Name a dominant family, a supporting family and a signal. In study 04 the plinth, the water and the crystal have different jobs. Grade a grey ramp alongside near stone, midtone wood and the brightest effect. Keep a neutral bypass.

**Check** Change the signal hue and check that shape and brightness still identify it. Compare a histogram before and after the grade.

**If it fails** If moss and water merge, separate the source materials or reflected sky. If all highlights share one solid colour, inspect clipping before changing hue.
