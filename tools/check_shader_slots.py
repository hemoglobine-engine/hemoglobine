"""Compare slots, Vulkan rewrites and graphics interfaces in a completed shader pack.

Run python3 tools/check_shader_slots.py out/PACK. The checks cover the engine's
Slang pipeline declarations. Encoder state and game-specific pipelines are outside scope.
"""
from collections import Counter, defaultdict
from pathlib import Path
import re
import subprocess
import sys


MODULES = Path(__file__).resolve().parents[1] / "modules"
SETS = {"buffer": 0, "texture": 1, "sampler": 2, "color": 3}
STAGES = {"Vertex": "vertex", "Fragment": "fragment", "GLCompute": "kernel"}
METAL_READS = {"decal_fs", "ui_fs"}
RAW_SETS = {"Uniform": 0, "StorageBuffer": 0, "Texture": 1, "StorageTexture": 1,
            "Sampler": 2, "SubpassData": 3}
MSL_KINDS = {"constant*": "Uniform", "device*": "StorageBuffer", "access::sample>": "Texture",
             "access::write>": "StorageTexture", "access::read_write>": "StorageTexture",
             "sampler": "Sampler"}


def signature(stage, name, slots):
    if len(slots) != len({(group, slot) for group, slot, _ in slots}):
        sys.exit(f"{name} aliases descriptors {slots}")
    return stage, name, tuple(sorted(slots))


def check_ray_kernel(functions):
    # Metal alone supports the engine's hardware query bindings. Slang
    # eliminates the two software BVH buffers when emitting this kernel.
    expected = {(0, i, "StorageBuffer") for i in (3, 5, 8, 20)}
    expected.update((0, i, "Uniform") for i in (6, 30))
    expected.update((1, i, "StorageTexture") for i in (0, 1))
    expected.add((0, 7, "AccelerationStructure"))
    if functions != [signature("kernel", "trace_probes", expected)]:
        sys.exit(f"Unexpected Metal hardware probe interface {functions}")


def metal(folder):
    # Count separate functions with the same name across different libraries.
    entries, libraries = Counter(), defaultdict(set)
    entry = re.compile(r'^\[\[host_name\("(\w+)"\)\]\]\s+\[\[(vertex|fragment|kernel)\]\](.*)', re.M)
    ray = []
    for path in (folder / "libraries").glob("*.metal"):
        for name, stage, line in entry.findall(path.read_text()):
            slots = []
            for match in re.finditer(r'\[\[(buffer|texture|sampler|color)\((\d+)\)\]\]', line):
                group, slot = match.groups()
                # Slang emits the pointer address space or texture access
                # immediately before the parameter name and slot attribute.
                qualifier = line[:match.start()].split()[-2]
                kind = "SubpassData" if group == "color" else MSL_KINDS.get(qualifier)
                if path.stem == "probe_grid_metal" and qualifier == "metal::raytracing::acceleration_structure<metal::raytracing::instancing>":
                    kind = "AccelerationStructure"
                if not kind:
                    sys.exit(f"{name}: unknown Metal {group} qualifier {qualifier}")
                slots.append((SETS[group], int(slot), kind))
            if path.stem == "probe_grid_metal":
                ray.append(signature(stage, name, slots))
                continue
            entries[signature(stage, name, slots)] += 1
            libraries[stage, name].add(path.stem)
    check_ray_kernel(ray)
    return entries, libraries


def descriptor_kind(name, storage, value):
    # Mirror SpirvModule.read_input. The raw set alone cannot distinguish a
    # sampled image from a storage image, or a uniform from a storage buffer.
    if storage in ("Uniform", "StorageBuffer") and value[0] == "Struct":
        return storage
    if storage == "UniformConstant":
        if value[0] == "Sampler":
            return "Sampler"
        if value[0] == "Image":
            if value[2] == "SubpassData":
                return "SubpassData"
            return "StorageTexture" if value[6] == "2" else "Texture"
    sys.exit(f"{name}: unsupported {storage} descriptor {value}")


def reflect(path):
    text = subprocess.check_output(["spirv-dis", "--raw-id", str(path)], text=True)
    (model, name), = re.findall(r'OpEntryPoint (\w+) %\d+ "(\w+)"', text)
    stage = STAGES[model]
    types = {key: value.split() for key, value in re.findall(r'(%\d+) = OpType(.*)', text)}
    sets = dict(re.findall(r'OpDecorate (%\d+) DescriptorSet (\d+)', text))
    bindings = dict(re.findall(r'OpDecorate (%\d+) Binding (\d+)', text))
    locations = dict(re.findall(r'OpDecorate (%\d+) Location (\d+)', text))
    if re.search(r'OpDecorate %\d+ Component |OpMemberDecorate %\d+ \d+ Location ', text):
        sys.exit(f"{name}: unsupported packed or block interface")

    descriptors, varyings = {}, {}
    for key, pointer, storage in re.findall(r'(%\d+) = OpVariable (%\d+) (\w+)', text):
        if storage in ("Uniform", "StorageBuffer", "UniformConstant"):
            if key not in sets or key not in bindings:
                sys.exit(f"{name}: missing descriptor decorations for {key}")
            kind = descriptor_kind(name, storage, types[types[pointer][2]])
            descriptors[key] = (int(sets[key]), int(bindings[key]), kind)
        if key in locations and (stage, storage) in (("vertex", "Output"), ("fragment", "Input")):
            # Resolve module-local type IDs before comparing stage interfaces.
            value = types[types[pointer][2]]
            components = 1
            if value[0] == "Vector":
                components, value = int(value[2]), types[value[1]]
            location = int(locations[key])
            if location in varyings or value[0] not in ("Float", "Int") or value[1] != "32":
                sys.exit(f"{name}: unsupported interface at location {location}")
            varyings[location] = (*value, components)
    if not sets.keys() == bindings.keys() == descriptors.keys():
        sys.exit(f"{name}: inconsistent descriptor decorations")
    return (stage, name), descriptors, varyings


def check_rewrite(path, entry, descriptors, varyings):
    # read_spirv keeps variable IDs and assigns dense bindings in OpVariable
    # order. create_pipeline_layout places the fragment layout second.
    stage, name = entry
    target = 1 if stage == "fragment" else 0
    if not path.is_file():
        sys.exit(f"{name}: missing Vulkan rewrite {path}")
    after, rewritten, interface = reflect(path)
    if after != entry or interface != varyings or descriptors.keys() != rewritten.keys():
        sys.exit(f"{name}: Vulkan rewrite changed the entry point, varyings or descriptors")
    for index, (key, (_, _, kind)) in enumerate(descriptors.items()):
        expected = (target, index, kind)
        if rewritten[key] != expected:
            sys.exit(f"{name}: Vulkan {key} is {rewritten[key]}, expected {expected}")
    return {(group, binding) for group, binding, _ in rewritten.values()}


def vulkan(folder):
    # Slang's inline samplers in Metal become immutable Vulkan samplers.
    source = MODULES / "rendering/shader_library/shaders.blood"
    fixed = {int(n) for n in re.findall(r"platform\.FixedSampler \{ slot: (\d+),", source.read_text())}
    signatures, interfaces, rewrites = Counter(), {}, set()
    for path in (folder / "compiled_shaders").glob("*.spv"):
        entry, descriptors, varyings = reflect(path)
        stage, name = entry
        slots = list(descriptors.values())
        for group, _, kind in slots:
            if group != RAW_SETS[kind]:
                sys.exit(f"{name}: {kind} in raw set {group}, expected {RAW_SETS[kind]}")
            if kind == "SubpassData" and name not in METAL_READS:
                sys.exit(f"{name} needs an input attachment that Vulkan cannot bind")
        signature(stage, name, slots)  # Includes fixed samplers before Metal normalization.
        if name not in METAL_READS:
            rewritten = folder / "vulkan" / (path.name.split("-")[0] + ".spv")
            bindings = check_rewrite(rewritten, entry, descriptors, varyings)
            rewrites.add(rewritten)
            # full_vs and solid_vs are compiled into several libraries. Never
            # choose one by filename if their interfaces start to differ.
            interface = (varyings, bindings, tuple(slots))
            if interfaces.setdefault(entry, interface) != interface:
                sys.exit(f"{name}: ambiguous interfaces across libraries")
        # Volume.output_slot binds one write-only texture per fog kernel.
        if name in ("fog_light_cs", "fog_integrate_cs"):
            if (1, 54, "StorageTexture") not in slots:
                sys.exit(f"{name} must write texture 54 on Vulkan")
            slots.remove((1, 54, "StorageTexture"))
            slots.append((1, 0, "StorageTexture"))
        slots = [(k, n, kind) for k, n, kind in slots if k != 2 or n not in fixed]
        signatures[signature(stage, name, slots)] += 1
    if rewrites != set((folder / "vulkan").glob("*.spv")):
        sys.exit("Unmatched modules in Vulkan rewrite directory")
    return signatures, interfaces, len(rewrites)


def pipeline_pairs():
    # Follow the two backend choices (UI fragment and decal descriptor) and
    # expand each wrapper at its call sites. Reject unknown forms.
    choice = r'(?:"\w+"|platform\.PipelineDescriptor\s*\{[^{}]*\})'
    backend = re.compile(rf'if gpu\.takes_spirv\(\)\s*\{{\s*({choice})\s*\}}\s*else\s*\{{\s*{choice}\s*\}}')
    descriptor = re.compile(r'platform\.PipelineDescriptor\s*\{')
    fields = re.compile(r'\s*vertex_function:\s*([^,]+),\s*fragment_function:\s*([^,]+),')
    # (descriptor file, vertex expression, fragment expression). A quoted
    # vertex is fixed by the wrapper, otherwise both stages come from the call.
    wrappers = {
        "fullscreen_pipeline": ("rendering/flat_renderer/finishing.blood", '"full_vs"', '"$fragment_function"'),
        "overlay_pipeline": ("rendering/flat_renderer/cutout.blood", "vertex.clone()", "fragment.clone()"),
        "flow_pipeline": ("environment/water_view/flow_map.blood", "vertex_function.clone()", "fragment_function.clone()"),
        "look_pipeline": ("environment/water_view/look.blood", '"lake_vs"', "fragment_function.clone()"),
    }
    calls = re.compile(r'(?<!fn )\b(' + '|'.join(wrappers) + r')\s*\(')
    pairs, found, used = set(), set(), set()
    for path in MODULES.rglob("*.blood"):
        # Handwritten, native Metal only. There is no Slang character module.
        if path == MODULES / "rendering/character_renderer/renderer.blood":
            continue
        source = backend.sub(r'\1', re.sub(r'//.*', '', path.read_text()))
        for match in descriptor.finditer(source):
            functions = fields.match(source, match.end())
            if not functions:
                sys.exit(f"{path}: unrecognized PipelineDescriptor, update pipeline_pairs")
            vertex, fragment = (value.strip() for value in functions.groups())
            if re.fullmatch(r'"\w+"', vertex) and re.fullmatch(r'"\w*"', fragment):
                pairs.add((vertex[1:-1], fragment[1:-1]))
                continue
            signature = (path.relative_to(MODULES).as_posix(), vertex, fragment)
            for name, expected in wrappers.items():
                if signature == expected and name not in found:
                    found.add(name)
                    break
            else:
                sys.exit(f"{path}: unexpected shader pair {vertex}, {fragment}")
        for match in calls.finditer(source):
            name = match[1]
            used.add(name)
            vertex = wrappers[name][1]
            stages = r'"(\w+)"' if vertex.startswith('"') else r'"(\w+)"\s*,\s*"(\w+)"'
            call = re.match(r'\s*[\w.]+\s*,\s*\w+\s*,\s*' + stages + r'\s*[,)]', source[match.end():])
            if not call:
                sys.exit(f"{path}: unrecognized {name} invocation")
            pairs.add((vertex[1:-1], call[1]) if vertex.startswith('"') else call.groups())
    if used != found:
        sys.exit(f"Unmatched pipeline helpers: {sorted(used ^ found)}")
    return pairs


def check_pipelines(libraries, interfaces):
    pairs = pipeline_pairs()
    if not pairs:
        sys.exit(f"No engine pipeline declarations found in {MODULES}")
    depth_only = 0
    for vertex, fragment in sorted(pairs):
        first, second = ("vertex", vertex), ("fragment", fragment)
        if first not in interfaces or (fragment and second not in interfaces):
            sys.exit(f"{vertex}/{fragment}: missing Vulkan stage")
        if not fragment:
            depth_only += 1
            continue
        if not libraries[first] & libraries[second]:
            sys.exit(f"{vertex}/{fragment}: stages share no shader library")
        outputs, vertex_slots, _ = interfaces[first]
        inputs, fragment_slots, _ = interfaces[second]
        if vertex_slots & fragment_slots:
            sys.exit(f"{vertex}/{fragment}: colliding Vulkan descriptors")
        for location, expected in inputs.items():
            if outputs.get(location) != expected:
                sys.exit(f"{vertex}/{fragment}: location {location} provides {outputs.get(location)}, expected {expected}")
    return len(pairs) - depth_only, depth_only


def main():
    if len(sys.argv) != 2:
        sys.exit("Usage: python3 tools/check_shader_slots.py PACK_DIRECTORY")
    folder = Path(sys.argv[1])
    if not (folder / "vulkan").is_dir():
        sys.exit(f"Missing Vulkan rewrites in {folder}, use a completed tools/pack_shaders.sh pack")
    msl, libraries = metal(folder)
    spirv, interfaces, rewritten = vulkan(folder)
    if not (msl and spirv):
        sys.exit(f"Missing Metal libraries or SPIR-V in {folder}")
    if msl != spirv:
        for target, entries in [("Metal", msl - spirv), ("Vulkan", spirv - msl)]:
            for stage, name, slots in sorted(entries.elements()):
                print(f"{target} {stage} {name}: {slots}", file=sys.stderr)
        sys.exit("Unmatched shader slots")
    pairs, depth_only = check_pipelines(libraries, interfaces)
    print(f"Matched {sum(msl.values())} Metal and SPIR-V entry points, one Metal ray kernel, "
          f"{rewritten} Vulkan rewrites, {pairs} stage pairs and {depth_only} depth-only pipelines")


if __name__ == "__main__":
    main()
