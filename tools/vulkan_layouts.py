"""Compares what platform/vulkan declares by hand with the headers of Vulkan: python3 tools/vulkan_layouts.py [FOLDER WITH HEADERS ...]

It reads structs.blood, constants.blood and the lists of features in device.blood, writes each name, value, size and place as a
static_assert of C++, and lets clang check them. Nothing is built and nothing runs. Without a folder it takes the headers of Homebrew:
those of Khronos (vulkan-headers), and those that MoltenVK brings along, because only they still have VK_KHR_portability_subset.
Call it after each change of those files. A name that no folder knows is an error too.
"""
import re
import subprocess
import sys
from pathlib import Path

VULKAN = Path(__file__).resolve().parent.parent / "modules/foundation/platform/vulkan"
HOMEBREW = [Path("/opt/homebrew/include"), Path("/opt/homebrew/opt/molten-vk/libexec/include")]
SCALARS = {"u32": 4, "i32": 4, "f32": 4, "u64": 8}
# The lists in device.blood, the struct that each one counts in, and what stands before the name there.
FEATURES = {
    "NEEDED_FEATURES_12": ("VkPhysicalDeviceVulkan12Features", ""),
    "NEEDED_FEATURES_13": ("VkPhysicalDeviceVulkan13Features", ""),
    "WANTED_FEATURES_CORE": ("VkPhysicalDeviceFeatures2", "features."),
    "WANTED_FEATURES_12": ("VkPhysicalDeviceVulkan12Features", ""),
    "WANTED_FEATURES_13": ("VkPhysicalDeviceVulkan13Features", ""),
    "WANTED_FEATURES_PORTABILITY": ("VkPhysicalDevicePortabilitySubsetFeaturesKHR", ""),
}
# vulkan_win32.h needs these names of windows.h, and only their sizes matter.
START = """#define VK_ENABLE_BETA_EXTENSIONS
#include <stddef.h>
typedef void* HINSTANCE; typedef void* HWND; typedef void* HANDLE; typedef void* HMONITOR;
typedef const wchar_t* LPCWSTR; typedef unsigned int DWORD; struct SECURITY_ATTRIBUTES;
#include <vulkan/vulkan_core.h>
#include <vulkan/vulkan_beta.h>
#include <vulkan/vulkan_metal.h>
#include <vulkan/vulkan_win32.h>
"""


def without_comments(name):
    return re.sub(r"//.*", "", (VULKAN / name).read_text())


def structs():
    found = {}
    for name, body in re.findall(r"struct (\w+) \{ (.*) \}\n", without_comments("structs.blood")):
        found[name] = [(field, kind) for field, kind in re.findall(r"(\w+): (\w+) = (?:\w+ \{\}|[^,]+)", body)]
    return found


# The rules of C, which `@repr(C)` follows: a field begins at a multiple of its alignment, and a struct ends at one.
def layout(kind, known):
    if kind in SCALARS:
        return SCALARS[kind], SCALARS[kind], []
    at, most, places = 0, 1, []
    for field, inner in known[kind]:
        size, alignment, _ = layout(inner, known)
        at = (at + alignment - 1) // alignment * alignment
        places.append((field, at, size))
        at, most = at + size, max(most, alignment)
    return (at + most - 1) // most * most, most, places


def snake(name):
    return re.sub(r"(?<=[a-z0-9])([A-Z])", r"_\1", name).lower()


def fields_in(headers, struct):
    body = re.search(r"typedef struct %s \{(.*?)\} %s;" % (struct, struct), headers, re.S)[1]
    return re.findall(r"(\w+)(?:\[\w+\])?;", body)


# Pairs of a claim in C++ and the words for a person.
def claims(headers):
    known, found = structs(), []
    sizes = dict(re.findall(r"size_of<(Vk\w+)>\(\) == (\d+)", without_comments("structs.blood")))
    for struct in known:
        if not re.search(r"typedef struct %s \{" % struct, headers):
            continue
        size, _, places = layout(struct, known)
        real = fields_in(headers, struct)
        if [snake(field) for field in real] != [field for field, _, _ in places]:
            sys.exit(f"{struct} has other fields in the headers: {', '.join(real)}")
        found += [(f"sizeof({struct}) == {size}", struct), (f"sizeof({struct}) == {sizes.get(struct, 0)}", f"{struct} in check_layouts")]
        for (field, at, bytes_), name in zip(places, real):
            found.append((f"offsetof({struct}, {name}) == {at} && sizeof((({struct}*)0)->{name}) == {bytes_}", f"{struct}.{field}"))
    constants = (VULKAN / "constants.blood").read_text()
    for name, value in re.findall(r"^const (VK_\w+): \w+ = ([-\w.]+)$", constants, re.M):
        found.append((f"{name} == {value}{'ull' if value.startswith('0x') and len(value) > 10 else ''}", name))
    for name, value, claim in re.findall(r"^const (\w+): u64 = (\d+) // (.+)$", constants, re.M):
        found.append((f"{claim} == {value}", name))
    device = without_comments("device.blood")
    for name, (struct, prefix) in FEATURES.items():
        rows = re.search(r"const %s: [^=]*= \[(.*?)\]\n" % name, device, re.S)[1]
        for at, feature in re.findall(r'at: (\d+), name: "(\w+)"', rows):
            found.append((f"offsetof({struct}, {prefix}{feature}) == {at}", f"{name}, {feature}"))
    return found


def main():
    folders = [Path(name) for name in sys.argv[1:]] or HOMEBREW
    checked, seen = set(), set()
    for folder in folders:
        headers = "".join(path.read_text() for path in sorted((folder / "vulkan").glob("vulkan_*.h")))
        words = set(re.findall(r"\bV[Kk]\w+", headers))
        lines = []
        for claim, subject in claims(headers):
            seen.add(subject)
            if set(re.findall(r"\bV[Kk]\w+", claim)) <= words:
                checked.add(subject)
                lines.append(f'static_assert({claim}, "{subject}");\n')
        code = START + "".join(lines)
        result = subprocess.run(["clang++", "-std=c++17", "-fsyntax-only", f"-I{folder}", "-x", "c++", "-"], input=code, capture_output=True, text=True)
        if result.returncode:
            sys.exit(f"{folder}:\n{result.stderr}")
        print(f"{folder}: {len(lines)} places and values are right")
    unknown = sorted(seen - checked)
    # A struct that no folder has does not even reach `seen`. One without `Vk` stands for an array of the headers.
    unknown += [struct for struct in structs() if struct.startswith("Vk") and struct not in seen]
    if unknown:
        sys.exit(f"No header has these: {', '.join(unknown)}")


if __name__ == "__main__":
    main()
