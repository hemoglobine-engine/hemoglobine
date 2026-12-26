"""Compare Metal and Vulkan shader slots from a fresh tools/pack_shaders.sh directory.

Run python3 tools/check_shader_slots.py out/PACK before the platform's Vulkan
binding rewrite. This checks the stage and slot numbers exposed by both
compilers. It does not check resource types or the command encoder's state.
"""
from collections import Counter
from pathlib import Path
import re
import subprocess
import sys


SETS = {"buffer": 0, "texture": 1, "sampler": 2, "color": 3}
STAGES = {"Vertex": "vertex", "Fragment": "fragment", "GLCompute": "kernel"}


def signature(stage, name, slots):
    if len(slots) != len(set(slots)):
        sys.exit(f"{name} aliases descriptors {slots}")
    return stage, name, tuple(sorted(slots))


def metal(folder):
    # Count separate functions with the same name across different libraries.
    entry = re.compile(r'^\[\[host_name\("(\w+)"\)\]\]\s+\[\[(vertex|fragment|kernel)\]\](.*)', re.M)
    for path in (folder / "libraries").glob("*.metal"):
        for name, stage, line in entry.findall(path.read_text()):
            slots = re.findall(r'\[\[(buffer|texture|sampler|color)\((\d+)\)\]\]', line)
            yield signature(stage, name, [(SETS[kind], int(slot)) for kind, slot in slots])


def vulkan(folder):
    # Slang's inline samplers in Metal become immutable Vulkan samplers.
    source = Path(__file__).resolve().parents[1] / "modules/rendering/shader_library/shaders.blood"
    fixed = {int(n) for n in re.findall(r"platform\.FixedSampler \{ slot: (\d+),", source.read_text())}
    for path in (folder / "compiled_shaders").glob("*.spv"):
        text = subprocess.check_output(["spirv-dis", "--raw-id", str(path)], text=True)
        (stage, name), = re.findall(r'OpEntryPoint (\w+) %\d+ "(\w+)"', text)
        sets = dict(re.findall(r'OpDecorate %(\d+) DescriptorSet (\d+)', text))
        bindings = dict(re.findall(r'OpDecorate %(\d+) Binding (\d+)', text))
        if sets.keys() != bindings.keys():
            sys.exit(f"{name} has incomplete descriptor decorations")
        slots = [(int(sets[key]), int(value)) for key, value in bindings.items()]
        if any(kind == 3 for kind, _ in slots) and name not in ("decal_fs", "ui_fs"):
            sys.exit(f"{name} needs an input attachment that Vulkan cannot bind")
        # Volume.output_slot binds one write-only texture per fog kernel.
        if name in ("fog_light_cs", "fog_integrate_cs"):
            if (1, 54) not in slots:
                sys.exit(f"{name} must write texture 54 on Vulkan")
            slots.remove((1, 54))
            slots.append((1, 0))
        slots = [(k, n) for k, n in slots if k != 2 or n not in fixed]
        yield signature(STAGES[stage], name, slots)


def main():
    if len(sys.argv) != 2:
        sys.exit("Usage: python3 tools/check_shader_slots.py PACK_DIRECTORY")
    folder = Path(sys.argv[1])
    msl, spirv = Counter(metal(folder)), Counter(vulkan(folder))
    if not (msl and spirv):
        sys.exit(f"Missing Metal libraries or SPIR-V in {folder}")
    if msl != spirv:
        for target, entries in [("Metal", msl - spirv), ("Vulkan", spirv - msl)]:
            for stage, name, slots in sorted(entries.elements()):
                print(f"{target} {stage} {name}: {slots}", file=sys.stderr)
        sys.exit("Unmatched shader slots")
    print(f"Matched {sum(msl.values())} Metal and SPIR-V entry points")


if __name__ == "__main__":
    main()
