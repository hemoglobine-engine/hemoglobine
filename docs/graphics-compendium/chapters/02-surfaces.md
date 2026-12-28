# Geometry, texels and material response

Study [02](../reference/notes/02.md) · [07](../reference/notes/07.md) · [08](../reference/notes/08.md) · [13](../reference/notes/13.md) · [15](../reference/notes/15.md) · [17](../reference/notes/17.md)

## SURF-1 Decide what deserves geometry

Model an edge if it changes silhouette, casts a useful shadow or reveals another surface during a sidestep. Use a painted border for a shallow seam. For a projected circular radius r and n sides, the maximum radial error is r × (1 − cos(π/n)) pixels. At r = 60 px, 12 sides give about 2.04 px and 16 sides give 1.15 px. Choose how much faceting to show.

**Check** Strafe past a round rim like the one in study 07. The opening should reveal a changing background while the front ring remains visibly segmented.

**If it fails** Add actual return faces behind a flat edge. If a curve looks machined, reduce sides selectively on the outer contour, preserving contact surfaces.

## SURF-2 Calibrate world texels separately

For a texture W pixels wide that repeats k times across L metres, density D = Wk/L texels per metre. For a front-facing patch at depth z and horizontal FOV θ, output pixels per texel ≈ viewport width / (2zD tan(θ/2)). Trial example at 1920 px, 90°, z = 3 m and D = 128 gives 2.5 pixels per texel. At 0.6 m that becomes 12.5. Raise the equipment density if the tool needs finer seams. For a separate weapon projection use its own θ and depth.

**Check** Measure a known plank on two adjacent meshes. Repeat with the weapon raised. Compare the screen footprint to the estimate on the front-facing portion.

**If it fails** Fix UV transforms or camera data before changing the post pass. The formula omits foreshortening, mips and any additional scaling.

## SURF-3 Control the repeat

Build a tile for joints, a trim for endings and a low-frequency mask for wear. Keep the mortar width consistent. Change the large mask across several bays. Hide UV resets behind a corner or a physical joint. Preserve wood grain and drainage direction.

**Check** Move along a long wall at grazing incidence. Search for repeated light stains, checkerboard tone changes and broken horizontal courses.

**If it fails** Move distinctive stains out of the tile. For a visible grid with every other tile dark, inspect mirrored tangents, vertex colours and lighting seams with a constant material.

## SURF-4 Keep magnification and minification independent

Try nearest magnification with a mip chain and filtered minification. At grazing angles compare anisotropic footprints. Average colour in linear light when building mips and preserve alpha coverage for masked leaves. [Renderer integration](../tools/README.md#renderer-integration) says what the engine samples.

**Check** In a view like that of study 08, nearby marks should rotate with the wall. Far shelves should converge to bands in a pan.

**If it fails** If the far field crawls, restore mips before softening the full screen. If the near field is mushy, check the selected mip and magnification filter separately.

## SURF-5 Separate materials by response

Choose one broad shape for a highlight on each material. Use broken broad responses for porous stone, a narrow turning edge for metal and subdued broad lobes on fabric. Let a wet patch darken diffuse colour and reflect a local source. Keep deep cavities out of the direct highlight.

**Check** Orbit one light in a neutral test scene with textures muted. Identify metal, cloth and stone from the changing highlight.

**If it fails** When all surfaces resemble wax, reduce the shared specular treatment and check normal smoothing at bevels. A bright stripe that never moves may be painted into albedo.
