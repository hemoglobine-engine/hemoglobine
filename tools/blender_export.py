"""Run in background Blender, or in a Python environment with Blender's bpy."""
import sys

import bpy


source, output = sys.argv[-2:]
bpy.ops.wm.open_mainfile(filepath=source, use_scripts=False, load_ui=False)
result = bpy.ops.export_scene.gltf(filepath=output, export_format="GLB", export_animations=False)
if "FINISHED" not in result:
    raise RuntimeError(f"Blender could not export {source}")
