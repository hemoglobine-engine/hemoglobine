#!/usr/bin/env bash
# Build and check the engine shaders without a GPU, a window or a game.
# tools/pack_shaders.sh [NEW_OUTPUT_DIRECTORY]
set -euo pipefail
cd "$(dirname "$0")/.."
blood=${BLOOD:-$(command -v blood || echo "$HOME/.blood/bin/blood")}
mkdir -p out
if [ "$#" -eq 0 ]; then
    output=$(mktemp -d out/shaders.XXXXXXXX)
elif [ "$#" -eq 1 ]; then
    output=$1
    mkdir "$output"
else
    echo "Usage: tools/pack_shaders.sh [NEW_OUTPUT_DIRECTORY]" >&2
    exit 2
fi
"$blood" build shader_pack.main --release -o "$output/shader_pack"
"$output/shader_pack" shaders "$output"
# A new renderer may use a library outside the default AppConfig.
for name in $(find modules -name '*.blood' -exec sed -n 's/.*\.library("\([a-zA-Z0-9_]*\)").*/\1/p' {} + | sort -u); do
    if [ ! -s "$output/libraries/$name.metal" ]; then
        echo "Missing shader library $name. Add its name and header to tools/shader_pack." >&2
        exit 1
    fi
done
# Compile the same joined libraries that the platform sees, including struct size checks.
find "$output/libraries" -name '*.metal' -print0 | xargs -0 -n 1 -P 4 sh -c 'xcrun metal -Wno-unused-function -Wno-unused-const-variable -c "$1" -o "$1.air"' metal
find "$output/compiled_shaders" "$output/vulkan" -name '*.spv' -print0 | xargs -0 -n 1 -P 4 spirv-val --target-env vulkan1.3 --scalar-block-layout
shopt -s nullglob
libraries=("$output"/libraries/*.metal)
metal=("$output"/compiled_shaders/*.metal)
spirv=("$output"/compiled_shaders/*.spv)
rewritten=("$output"/vulkan/*.spv)
# Two Metal-only framebuffer reads have separate blend entries for Vulkan.
if [ "${#rewritten[@]}" -eq 0 ] || [ "$(( ${#rewritten[@]} + 2 ))" -ne "${#spirv[@]}" ] || [ "${#libraries[@]}" -eq 0 ] || [ "${#spirv[@]}" -eq 0 ] || [ "${#metal[@]}" -ne "${#spirv[@]}" ]; then
    echo "Incomplete shader pack in $output" >&2
    exit 1
fi
python3 -I tools/check_shader_slots.py "$output"
echo "Compiled ${#libraries[@]} Metal libraries and validated ${#spirv[@]} Slang entry points for both targets plus ${#rewritten[@]} rewritten Vulkan modules in $output"
