# Outpost supplies

The [wooden crate](https://polyhaven.com/a/wooden_crate_01) and [barrel](https://polyhaven.com/a/barrel_03) come from Poly Haven under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). The local Poly Haven archive includes its licence in `LICENSE.txt`. The 2K glTF names are preserved. Both models use their original geometry and ten mip levels of colour, packed ambient occlusion, roughness and metallic data, and OpenGL normals. The largest level is 512 × 512.

From the repository root, with the local Poly Haven archive and the tools listed in `tools/models.sh`, run

```sh
for item in wooden_crate_01 barrel_03
do
    tools/models.sh --max-texture-size 512 "$HOME/.local/share/hemoglobine/sources/polyhaven/models/$item" samples/outpost/assets/models "${item}_2k"
done
```

The offline model reader accepts `samples/outpost/assets/models wooden_crate_01_2k barrel_03_2k`.
