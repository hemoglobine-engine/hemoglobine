# Forest props

Pass `--props` to scatter trunks and rocks away from standing trees. Both have simple collision boxes.

Poly Haven supplies [Dead Tree Trunk](https://polyhaven.com/a/dead_tree_trunk) and [Boulder 01](https://polyhaven.com/a/boulder_01) under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/).

The trunk has 7,999 triangles at the finest retained level, down from 101,802. The boulder has 4,997, down from 66,122. The reduction keeps texture seams and averages split normals on the boulder. Each model has base color, ambient occlusion/roughness/metallic and normal maps. The DDS files retain ten mip levels beginning at 512 × 512 pixels.

Rebuild from the engine root with `uv run --script tools/outdoor_props.py --sample forest`. The optional positional argument is the Poly Haven source directory containing `LICENSE.txt` and `models/`. The script works on temporary copies and calls `tools/models.sh` to import the reduced meshes and textures.
