# Terrain maps

Poly Haven released these four materials under [CC0 1.0](https://polyhaven.com/license).

- [Forest Ground 04](https://polyhaven.com/a/forest_ground_04)
- [Leafy Grass](https://polyhaven.com/a/leafy_grass)
- [Cliff Side](https://polyhaven.com/a/cliff_side)
- [Gravel Road](https://polyhaven.com/a/gravel_road)

The engine reads two BC7 maps per material. The sRGB map contains the diffuse color and displacement in alpha. The linear map holds the OpenGL normal and roughness in alpha. The roughness comes from green in the ARM texture. The largest level is 512 × 512.

Rebuild from the 2K JPEG sets with basisu on the path.

    uv run --with numpy --with pillow python -I tools/ground_materials.py "$HOME/.local/share/hemoglobine/sources/polyhaven/materials"
