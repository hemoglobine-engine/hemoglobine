# Foliage, water and weather

Study [01](../reference/notes/01.md) · [03](../reference/notes/03.md) · [04](../reference/notes/04.md) · [11](../reference/notes/11.md)

## NATURE-1 Cut a window in the canopy

Lay out major forks first. Add irregular crown masses with gaps, then cards or meshes at the outer edge. Protect an opening for the distant sky or architecture. Place small plants by moisture, shade or disturbance.

**Check** Check the opening from the centre and either side of the path. Inspect occupancy while switching LODs.

**If it fails** If the canopy pulses, match silhouette area and alpha coverage across LODs. Reduce isolated transparent overlap before adding detail.

## NATURE-2 Break the shoreline into bands

Use the coast’s curvature to orient wide foam streaks. Vary thickness and introduce dry gaps. Reserve short, high-contrast flecks for obstacles. Carry the wet mark above the present water level.

**Check** With the water frozen, distinguish sea, wet sand and dry ground. Look down the beach for repeated identical scallops.

**If it fails** Tie the mask to distance from the bank and stretch the noise parallel to it. Offset the long disturbance separately from short foam.

## NATURE-3 Give water direction

On a fall, align the long UV axis with gravity. In the pool, align it with the channel. Let foam collect at the impact before thinning downstream. Start with a coloured surface and moving highlights. Add refraction only after the shore reads. For the refraction, the foam and the mirror of flat water in this engine see [Refractive lakes](../../guide/world.md#refractive-lakes).

**Check** Turn off motion and reflections. Identify the direction of falling water and the floor boundary. Then pan past the contact edge.

**If it fails** If depth appears inverted, restore a dark contact edge around the base. Fade screen-space distortion near foreground discontinuities.

## NATURE-4 Tie sky and distance together

Group clouds into broad shapes and reserve a gap behind the landmark. Use a related horizon hue in distant haze. Let a canopy or ridge mask part of the sky rather than outlining every leaf against it.

**Check** Turn slowly under the canopy and walk out. Check the horizon for a visible seam and check the sky ramp for harsh bands.

**If it fails** Match the horizon value across the join. Inspect the working colour space and precision before adding noise to conceal a gradient.
