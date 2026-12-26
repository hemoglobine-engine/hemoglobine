# Mountain props

Pass `--props` to add downhill-facing outcrops and boulders aligned to the terrain. The flag combines with `--trees`, `--materials` and `--fog`.

Poly Haven supplies [Rock Face 01](https://polyhaven.com/a/rock_face_01) and [Namaqualand Boulder 02](https://polyhaven.com/a/namaqualand_boulder_02) under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/).

The rock face has 5,999 triangles at the finest retained level, down from 20,174. The boulder has 5,000, down from 97,964. Each model has base color, ambient occlusion/roughness/metallic and normal maps. The DDS files retain ten mip levels beginning at 512 × 512 pixels.

Rebuild from the engine root with `uv run --script tools/outdoor_props.py --sample mountains`. The optional positional argument is the Poly Haven source directory containing `LICENSE.txt` and `models/`. The script works on temporary copies and calls `tools/models.sh` to import the reduced meshes and textures.
