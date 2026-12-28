# Terrain maps

Poly Haven released these four materials under [CC0 1.0](https://polyhaven.com/license).

- [Forest Ground 04](https://polyhaven.com/a/forest_ground_04)
- [Leafy Grass](https://polyhaven.com/a/leafy_grass)
- [Cliff Side](https://polyhaven.com/a/cliff_side)
- [Gravel Road](https://polyhaven.com/a/gravel_road)

The engine reads two BC7 maps per material. The sRGB map contains the diffuse color and displacement in alpha. The linear map holds the OpenGL normal and roughness in alpha. The roughness comes from green in the ARM texture. The largest level is 512 × 512.

Rebuild from the 2K JPEG sets with basisu on the path.

    uv run --with numpy --with pillow python -I tools/ground_materials.py "$HOME/.local/share/hemoglobine/sources/polyhaven/materials"

## Tree materials

The canopy uses these [CC0](https://polyhaven.com/license) maps from Poly Haven. The engine generates the tree geometry and the projection atlas.

| Source | 1K JPEG inputs | Output |
|---|---|---|
| [Bark Willow](https://polyhaven.com/a/bark_willow) | `bark_willow_diff_1k.jpg`, `bark_willow_nor_gl_1k.jpg` | `canopy_bark.dds`, `canopy_normal.dds` |
| [Jacaranda Tree](https://polyhaven.com/a/jacaranda_tree) | `jacaranda_tree_leaves_diff_1k.jpg`, `jacaranda_tree_leaves_alpha_1k.jpg` | `canopy_leaves.dds` |
| [Fir Tree 01](https://polyhaven.com/a/fir_tree_01) | `fir_tree_01_twig_diff_1k.jpg`, `fir_tree_01_twig_alpha_1k.jpg` | `canopy_needles.dds` |

Place all six maps in one folder and make `basisu` available on the path. Run from the repository root with the folder as the last argument.

    uv run --with numpy --with pillow python -I -B tools/tree_materials.py path/to/maps

The three color maps use sRGB BC7. The linear bark normal uses BC5. The compiler preserves leaf coverage at the shader's 0.5 cutoff when reducing the masks. If the leaf layouts change, adjust the UV rectangles in `pigment` in [canopy.slang](../../shaders/canopy.slang).
