# The model file

A `.body` file holds one model with its levels of detail. `tools/levels.py` writes it, and `modules/rendering/models` reads it. All numbers are little endian. A text is its length in bytes as `i32` and then its UTF-8.

| Bytes | What |
|---|---|
| 4 | `BOD2` or `BOD3` |
| 64 | A hash of the source and the tool. `tools/models.sh` makes the model again when it changes |
| 4 | Size of the body as `i32` |
| rest | The body, packed with zlib |

Version 2 holds colours, and textures of the base colour. `tools/levels.py` writes it for a model of Forma without subdivision. A subdivided Forma model uses version 3 with the same colours and parts, followed by `SUBD`. Version 3 holds materials. It writes that for a `.glb` or a `.gltf`. An engine from before version 3 refuses the new file, and this one reads both. A model of version 2 looks as it did.

Worn edges and grime in joints need nothing in this file. The renderer finds the edges in the picture, and an instance says if it takes them, see `docs/guide/picture.md`.

## The body

Both versions begin with the same parts. V is the number of vertices, L that of the levels of detail, S that of the lines and W that of the panes.

| What | Type | Meaning |
|---|---|---|
| Box | 6 `f32` | The smallest and the largest corner, in metres |
| V, L, S, W | 4 `i32` | S and W are 0 in what `tools/levels.py` writes |
| Starts | L `f32` | A level counts from the distance on where 12 pixels are as long as this, in metres. The first one is 0 |
| Index counts | L `i32` | |
| Places | V `u16` for x, then for y, then for z | From 0 to 65535 across the box |
| Normals | V `i8` for x, then for y, then for z | Times 127 |
| Reserved | 19 bytes for each vertex | For models that change their shape between two levels. 0 in what `tools/levels.py` writes |
| Parts | V `u8` | The number of the part. A pose moves each part on its own |
| Indices | `u16`, or `i32` from 65536 vertices on | The triangles of each level, one level after the other. Front faces turn clockwise |
| Lines, panes | S times 9 and W times 10 `f32` | |
| Groups | `i32`, and as many rows | 0 in what `tools/levels.py` writes |

Then come sections. Each begins with four letters, and each can be missing. They have this order:

| Section | Version | What |
|---|---|---|
| `CAST` | 2 | A count as `i32`, then the indices of a simple shape for shadows |
| `TINT` | 2, 3 | V as `i32`, then 4 bytes for each vertex: red, green and blue as on a screen, and up to 127 the shine or from 128 on the glow |
| `PART` | 2, 3 | A count as `i32`, then the name of each part as a text |
| `TEXC` | 2 | A count as `i32`, the texture files as texts, for each level the number of indices without a texture and with each texture as `i32`, then two `f32` for each vertex |
| `MATS` | 3 | The materials, see below |
| `TANG` | 3 | V as `i32`, then two words for each vertex, see below |
| `SETS` | 3 | 1 or 2 as `i32`, then for each set of texture coordinates two `f32` for each vertex. A model with no maps can still store the first set for later material assignments |
| `SPEC` | 3 | Optional specular map records, in the same order as `MATS` |
| `VOLM` | 3 | Optional glass thickness and attenuation records, in the same order as `MATS` |
| `LEAF` | 3 | Optional: a count as `i32`, then for each material, in the same order as `MATS`, an `i32` and an `f32`. The first is 1 when the vertices have colours of their own. The second is the share of the sunlight that a thin leaf lets through, from 0 to 1. With a thickness above zero in VOLM the same number is the share of the light that comes through the body, see docs/guide/picture.md. |
| `SUBD` | 3 | Optional and last: the coarse mesh of a subdivided model, see below |

In version 3 `TINT` holds what a renderer without materials needs. It comes from the factors of the material, as in version 2. For a material with colours at its vertices (`COLOR_0` in glTF) it holds the base colour times the colour of the vertex, and the material renderer reads the colour of the vertex from there.

## Subdivision surfaces

Place `NAME.subdivision.json` beside `NAME.forma`, `NAME.glb` or `NAME.gltf`. Forma uses the angle rule. All keys are optional.

| Key | Meaning | Default and source |
|---|---|---|
| `levels` | Whole number 0 to 4. 0 turns the feature off | 0. The limit 4 has no source |
| `crease_angle` | Faces that turn more than this many degrees get a crease. It also stops two triangles from joining into a quad | 35, `SHARP` in `tools/levels.py` |
| `crease` | Sharpness of creases found by angle, 0 to 10 | 10, `SHARPNESS_INFINITE` of OpenSubdiv |

Marks in the model: the vertex attribute `_CREASE`, a `SCALAR` of `FLOAT`. The value at a corner is the sharpness of the edge from this corner to the next corner of its quad or triangle. The larger value of the two faces counts. A model with this attribute uses it in place of the angle rule.

Section `SUBD`, after `LEAF`, little endian: scheme `i32` (1 = Catmull-Clark), levels `i32`, points P `i32`, faces F `i32`, corners C `i32`, creases K `i32`, then P times 3 `f32`, F `i32` with the corner counts, C `i32` point numbers, K rows of two `i32` point numbers and one `f32` sharpness.

An engine from before this section refuses a file that has it.

L1. Very near, the surface shows the facets of the chosen level. L2. Texture coordinates are linear, so a picture shifts slightly on strongly rounded faces. L3. The points lie on the refined mesh, not on the limit surface. L4. Polygons with more than 4 corners arrive as quads and triangles.

### Skinned bodies

Skinned bodies use `BDM1` files. Refinement keeps all detail levels, part names and joints. The build averages the weights by joint, keeps the four largest at every round and normalizes them. Position, normal and tone channels share the same interpolation. The body format has no texture coordinates. The build holds open borders fixed and uses one index for a vertex shared by several parts.

After the regular level data, a refined body has an `SDLT` tag. For each level it stores two `u32` counts for coarse points and interpolation terms. Coarse positions and geometric normals are arrays of three floats per point, followed by four joint bytes per point and four weight bytes per point. A sparse matrix follows, with one `u32` offset per refined point and a final offset equal to the term count, then one `u32` source index per term and one `f32` factor per term. Character creation applies these rows to the combined slider deltas, so storage is independent of the number of sliders.

## Imported characters

For a [glTF skin](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html#skins), `tools/models.sh` also builds a standalone `.character` file. Source FBX files pass through the same GLB in the editor. The character file starts with `BCH1`, a little-endian u32 JSON length and that many UTF-8 bytes. The header counts bytes, vertices and indices, lists the materials, and maps each palette slot to a rig node and a three-by-four inverse bind matrix in column order. The bind includes conversion from the packed position cube into the original mesh space and the joint's accumulated uniform scale. The skin node's transform does not act on a skinned point.

After the header come the following blocks in order.

- A complete BDC2 rig of `rig_bytes` bytes with parents before children, including non-joint ancestors. Its scene root changes glTF axes to the engine frame. Translation and rotation channels are baked from STEP, LINEAR and CUBICSPLINE samplers at 60 Hz or higher (WORK-5), including the end key. Playback interpolates between baked samples. A STEP channel whose value changes also keeps its original keys, see below.
- One level in the layout read by `body_measure.SkinnedBody.decode`. The first byte of each four-byte tint is the place of its material in `materials`. Each vertex uses at most four of 256 palette slots. Weights sum to 255. The shader shares its position and normal packing with the human body.
- For each named shape range, one little-endian float triple per vertex in the range. Deltas use mesh coordinates. Loading divides by the header's `unit` to give packed-space deltas. Multiple primitives can contribute ranges to the same shape.

### Materials

`materials` in the header has one row for each material that a part of the skin uses, for example `{"name": "steel", "parts": 1, "base_color": [0.06, 0.1, 0.18], "emission": [0, 0, 0], "metallic": 0, "roughness": 0.4}`. These are the name and the factors of the glTF material. The colours are linear light, and `emission` is `emissiveFactor` times the strength of `KHR_materials_emissive_strength`. `parts` counts the primitives with this material. The names need not differ, and a material without one has an empty name. `tools/gltf_character.py` takes over no pictures of a skin.

`colors` repeats the base colours for an engine from before `materials`. A file from before it has only `colors`. It still loads, its tint counts in `colors`, and it looks as it did, but nothing in it has a name to override.

`character_mesh.Imported.from_parts(name, header, rig, blocks)` makes the same character from a header, a rig and the blocks after it that were built in memory. `Imported.load` reads the three from a file and calls it.

`skin.dress()` gives the materials of one copy. `Dress.set_material(name, values)` sets the four values of every part whose material has exactly this name and gives back their number. `Dress.values()` goes into `CharacterInstance.materials`.

### Step keys

A clip of the BDC2 rig can have the field `steps`, a list of `{"joint": 5, "path": "rotation", "keys": 5}`. `path` is `position` or `rotation`, so both can switch on their own. The numbers follow the poses of all clips as little-endian `f32`, in the order of the clips and their lists: for each entry first its times in seconds, then three numbers for each position in metres or four for each unit quaternion. A value holds exactly until the time of the next key, and that time already has the next value. Playback takes it in place of the baked poses of this bone and never blends it.

`tools/gltf_steps.py` adds them after `tools/levels.py`, and `tools/models.sh` counts that tool in the hash of a `.body` only for a file with such keys. A file without them has no `steps`, and its bytes are those of an earlier version. This includes a STEP channel that keeps one value, as Blender writes for a bone that stands still. An engine from before the field ignores it and glides through the baked poses. This engine reads all earlier files.

In memory they are `skeleton.StepTrack`. `Rig.step_tracks(clip)` names the bones that switch, and a rig made in code takes them in `ClipDefinition.steps`.

A game that opens a GLB while it runs makes these blocks in memory and gives them to `character_mesh.Imported.from_parts`. See [a GLB in a running game](guide/picture.md#a-glb-in-a-running-game).

Load once with `character_mesh.Imported.load`. Use `skin.rig.clip_names()`, `skin.rig.get_clip(name)` and `skin.rig.duration(clip)`. On a renderer where `character_draws.available()` is true, upload with `renderer.character_draws.import_skin(renderer.gpu, skin)`. Each frame, `skin.rig.model_pose(clip, seconds)` gives joint transforms. Use `skin.matrices(frame, mut matrices)` and submit the handle and matrices as a `character_renderer.CharacterInstance`.

For a second body create a mapping once with `retarget.ImportedMap.new(skin.rig, body.skeleton, skin.bounds.min.y)`. Call `mapping.pose(skin.rig, frame, body.skeleton)` at the same time and use the body's usual matrices. The mapping transfers rotations relative to rest, aligns the limb axes, scales displacement by leg length and follows the feet with the target's own joints. It assumes an upright biped in a standing reference pose. It cannot reconstruct missing motion or correct sliding in the recording.

## Materials

`MATS` has a count as `i32` and the files of the pictures as texts, from the folder of the model on. Then it has a count as `i32` and the materials. Then it has for each level and each material the number of its indices as `i32`: the triangles of one material stand together in a level, in the order of the materials. The materials with one base colour texture are neighbours, and those without one come first.

A material is its name as a text, then these numbers. All colours are linear.

| Number | Type | Without a word in the glTF file |
|---|---|---|
| Base colour and opacity | 4 `f32` | 1, 1, 1, 1 |
| Metal | `f32` | 1 |
| Roughness | `f32` | 1 |
| Scale of the normal map: it multiplies x and y | `f32` | 1 |
| Strength of the occlusion map: the light of the surroundings times `1 + strength * (red - 1)` | `f32` | 1 |
| Emission: the emissive factor times its strength, so it can be larger than 1 | 3 `f32` | 0, 0, 0 |
| Cutoff: below this opacity a surface with mode 1 is not there | `f32` | 0.5 |
| Transmission: the share of the light that goes through the surface and not into it | `f32` | 0 |
| Index of refraction. 0 means that the surface reflects all light at each angle | `f32` | 1.5 |
| Strength of the reflection of what is no metal (`KHR_materials_specular`) | `f32` | 1 |
| Colour of this reflection | 3 `f32` | 1, 1, 1 |
| Mode of the opacity: 0 opaque, 1 cut out, 2 blended | `i32` | 0 |
| 1 if it shows from both sides. From behind, the normal turns round | `i32` | 0 |
| Six maps: base colour, metal and roughness, normal, occlusion, emission, transmission | 6 times 40 bytes | none |

A map multiplies the number of its name. It has these parts:

| Part | Type | Meaning |
|---|---|---|
| Picture | `i32` | Its place in the list of pictures, or -1 for no map |
| Set | `i32` | Which texture coordinates, 0 or 1 |
| Edges | 2 `i32` | For u and for v: 0 repeats, 1 repeats mirrored, 2 keeps the last pixel |
| Transform | 6 `f32` | Two rows that turn `(u, v, 1)` into the place on the picture |

- The base colour is in red, green and blue as sRGB, and the opacity in alpha. The emission is sRGB too. All other maps are linear.
- Roughness is in green, metal in blue, occlusion in red, and transmission in red. One picture can hold several of them.
- In a normal map green points up on the picture, which is the way of OpenGL and of glTF. A shader computes z, see below.
- v grows downwards, from the upper edge of the picture.
- `KHR_texture_transform` is already in the texture coordinates of the model, so most transforms change nothing. Only a map that moves in another way than the first map of its set has a transform. The base colour never has one, and it always takes set 0.

### Optical maps and glass

The six original maps and all original factors stay in `MATS`. Two trailing tables use the same picture list, map format, UVs and sampler limits. A table starts with an `i32` count equal to the number of materials. Each row includes the slots for missing maps with picture index −1. Files without either table keep the defaults below.

| Table | Row in file order | Defaults when absent |
|---|---|---|
| `SPEC` | Two 40-byte maps for specular strength and specular colour | Use the specular strength and colour factors from `MATS` |
| `VOLM` | Five `f32` values for thickness, attenuation distance and linear attenuation RGB, then a 40-byte thickness map | Zero thickness, no distance-based absorption, white attenuation colour, no map |

Thickness and attenuation distance use metres. In glTF a missing attenuation distance means infinite travel. The file and shared material use zero to represent that case. The importer extracts specular strength from source alpha and thickness from source green. Each becomes a linear BC4 red channel. Specular colour uses sRGB BC7, with RGB filtered separately from strength even when both share an image.

## Textures

The pictures of version 3 are `.dds` files with the header of DirectX 10 and all mip levels. The graphics card reads their blocks as they are, so the engine only copies them. `tools/textures.py` makes them, and `basisu` packs the blocks. A model of version 2 has PNG or JPEG files, and the engine makes their mip levels when it loads them.

| Content | Format | Each smaller mip level |
|---|---|---|
| Base colour with opacity, emission | BC7, sRGB | The average of the light. A transparent point counts as much as it covers |
| Occlusion, roughness and metal in one picture | BC7 | The average. The roughness is averaged as its fourth power, which is the square of alpha |
| Normal map | BC5, x in red and y in green | The average of the normals, with the length 1 again |
| Occlusion or transmission alone | BC4, in red | The average |

- A shader computes the third number of a normal: `n.xy = 2 * texel.rg - 1`, then `n.z = sqrt(saturate(1 - dot(n.xy, n.xy)))`. The scale of the normal map comes after that.
- A picture that is cut out keeps its coverage: on each level the same share of the points is above the cutoff as on the largest one (Castano, "Computing Alpha Mipmaps", 2010). The opacity in the material counts too.
- An opaque material has no opacity in its texture.
- The bumps that a smaller level of the normal map has lost make the same level of the surface rougher (Toksvig, "Mipmapping Normal Maps", 2005). The factor for the roughness and the scale of the normal map are then already in the texture, and the factor in the material is 1. A material with a normal map and no picture for the roughness gets one for this, unless its roughness is 1 everywhere.
- If the two maps lie differently on the model, one texel of the roughness has no single place on the normal map. The files then stay without the lost bumps, and the engine keeps them beside the normal map when it loads the model. It takes the normals of the largest level in the file, averages them for each smaller level and stores the roughness that this gives a mirror, in a BC4 texture that lies like the normal map. The shader joins it with the roughness of the material by the same rule. A flat normal map changes nothing, and where the normals cancel out the surface is fully rough. The same happens for a [shared material](guide/picture.md#from-gltf-to-a-packaged-material) with a normal map and one number for its roughness. It takes a normal map in BC5, and half the memory of that map. A streamed cell without room for this in its limits draws the model without it.
- Occlusion joins the picture of roughness and metal if both lie equally on the model. Then two maps of the material name one picture.
- The name of a file has a hash of everything that made it. So several models can share a file, and the tool makes no texture twice. It deletes no old ones.

## Normals and tangents

`TANG` holds 16 bits for each number, as `unpackSnorm2x16ToFloat` of Slang reads them. Both directions are octahedral (Cigolle and others, "A Survey of Efficient Representations for Independent Unit Vectors", JCGT 2014).

- Word 0 is the normal, finer than the one with 8 bits.
- Word 1 is the tangent. The lowest bit of its upper half, `word >> 16 & 1`, is 1 if the bitangent is `cross(normal, tangent)`, and 0 if it is the opposite.

The tangents come from the file. If it has none, `tools/tangents.py` makes them as MikkTSpace does, which is what glTF asks for. A fragment shader uses the normal and the tangent as they arrive from the vertices: it changes neither their lengths nor the angle between them. `x * tangent + y * bitangent + z * normal` alone gets the length 1. Programs that bake normal maps count on this (Mikkelsen, `mikktspace.h`). For a material without a normal map, the importer preserves a usable tangent or generates one for the first stored UV set. When UVs are missing it stores a fallback direction.

## Levels of detail

All vertices of a coarser level are vertices of the finest one. So the two sides of a seam keep their own normals, tangents and texture coordinates in each level. An edge between two materials or two parts belongs to both, and each side becomes simpler on its own, so a gap there is at most half a pixel wide on each side.
