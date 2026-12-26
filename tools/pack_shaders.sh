#!/usr/bin/env bash
# Build and check the engine shaders without a GPU, a window or a game.
# tools/pack_shaders.sh [NEW_OUTPUT_DIRECTORY]
# tools/pack_shaders.sh --verify COMPILED_SHADERS [INSTALLED_SOURCES]
# tools/pack_shaders.sh --install STAGED_RESOURCES
# tools/pack_shaders.sh --sources MERGED_SHADER_DIRECTORY NEW_OUTPUT_DIRECTORY
set -euo pipefail
cd "$(dirname "$0")/.."
# The editor can be started by Finder with only the system search path.
export PATH="$PATH:/opt/homebrew/bin:/usr/local/bin"
blood=${BLOOD:-$(command -v blood || echo "$HOME/.blood/bin/blood")}
mkdir -p out
if [ "${1:-}" = --install ]; then
    if [ "$#" -ne 2 ] || [ ! -d "$2/shaders" ] || [ -e "$2/compiled_shaders" ] || [ -L "$2/compiled_shaders" ]; then
        echo "Expected staged Resources with shaders and no preexisting compiled_shaders" >&2
        exit 2
    fi
    scratch=$(mktemp -d out/install-shaders.XXXXXXXX)
    trap 'rm -rf "$scratch"' EXIT
    tools/pack_shaders.sh --sources "$2/shaders" "$scratch/pack"
    "$scratch/pack/shader_pack" --verify "$2/shaders" "$scratch/pack/compiled_shaders"
    cp -R "$scratch/pack/compiled_shaders" "$2/compiled_shaders"
    exit
fi
if [ "${1:-}" = --verify ]; then
    if [ "$#" -lt 2 ] || [ "$#" -gt 3 ] || [ ! -d "$2" ] || [ ! -d "${3-shaders}" ]; then
        echo "Usage: tools/pack_shaders.sh --verify COMPILED_SHADERS [INSTALLED_SOURCES]" >&2
        exit 2
    fi
    # Rebuild from this checkout. A tool in the supplied pack can have
    # older Blood headers and must never be executed as part of inspection.
    scratch=$(mktemp -d out/verify-shaders.XXXXXXXX)
    trap 'rm -rf "$scratch"' EXIT
    "$blood" build shader_pack.main -o "$scratch/shader_pack"
    "$scratch/shader_pack" --verify shaders "$2"
    if [ "$#" -eq 3 ]; then
        "$scratch/shader_pack" --verify "$3" "$2"
    fi
    exit
fi
sources=shaders
if [ "${1:-}" = --sources ]; then
    if [ "$#" -ne 3 ] || [ ! -d "$2" ]; then
        echo "Usage: tools/pack_shaders.sh --sources MERGED_SHADER_DIRECTORY NEW_OUTPUT_DIRECTORY" >&2
        exit 2
    fi
    sources=$2
    shift 2
fi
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
"$output/shader_pack" "$sources" "$output"
# A new renderer may use a library outside the default AppConfig.
for name in $(find modules -name '*.blood' -exec sed -n 's/.*\.library("\([a-zA-Z0-9_]*\)").*/\1/p' {} + | sort -u); do
    if [ ! -s "$output/libraries/$name.metal" ]; then
        echo "Missing shader library $name. Add its name and header to tools/shader_pack." >&2
        exit 1
    fi
done
# Compile the same joined libraries that the platform sees, including struct size checks.
find "$output/libraries" -name '*.metal' -print0 | xargs -0 -n 1 -P 4 sh -c '
    xcrun metal -mmacosx-version-min=14.0 -Wno-unused-function -Wno-unused-const-variable -c "$1" -o "$1.air" &&
    xcrun metallib "$1.air" -o "$1.metallib"' metal
"$output/shader_pack" --linked "$sources" "$output"
"$output/shader_pack" --verify "$sources" "$output/compiled_shaders"
find "$output/compiled_shaders" "$output/vulkan" -name '*.spv' -print0 | xargs -0 -n 1 -P 4 spirv-val --target-env vulkan1.3 --scalar-block-layout
shopt -s nullglob
libraries=("$output"/libraries/*.metal)
metal=("$output"/compiled_shaders/*.metal)
spirv=("$output"/compiled_shaders/*.spv)
rewritten=("$output"/vulkan/*.spv)
# Two Metal-only framebuffer reads have separate blend entries for Vulkan.
if [ "${#rewritten[@]}" -eq 0 ] || [ "$(( ${#rewritten[@]} + 2 ))" -ne "${#spirv[@]}" ] || [ "${#libraries[@]}" -eq 0 ] || [ "${#spirv[@]}" -eq 0 ] || [ "${#metal[@]}" -ne "$(( ${#spirv[@]} + 1 ))" ] || [ ! -s "$output/libraries/probe_grid_metal.metal" ]; then
    echo "Incomplete shader pack in $output" >&2
    exit 1
fi
python3 -I tools/check_shader_slots.py "$output"
echo "Compiled ${#libraries[@]} Metal libraries and validated ${#spirv[@]} Slang entry points for both targets, one Metal ray kernel and ${#rewritten[@]} rewritten Vulkan modules in $output"
