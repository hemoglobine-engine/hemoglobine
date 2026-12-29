"""Run in background Blender, or in a Python environment with Blender's bpy."""
import sys

import bpy


source, output = sys.argv[-2:]
if source.lower().endswith(".fbx"):
    # Blender 4.5+ ships ufbx in the native operator. Keep it out of the game.
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if bpy.app.version < (4, 5, 0):
        raise RuntimeError("FBX import needs Blender 4.5 or newer")
    if "FINISHED" not in bpy.ops.wm.fbx_import(filepath=source, use_anim=True, anim_offset=0):
        raise RuntimeError(f"Blender could not import {source}")
else:
    bpy.ops.wm.open_mainfile(filepath=source, use_scripts=False, load_ui=False)
animated = any(obj.type == "ARMATURE" for obj in bpy.context.scene.objects)
result = bpy.ops.export_scene.gltf(filepath=output, export_format="GLB", export_animations=animated)
if "FINISHED" not in result:
    raise RuntimeError(f"Blender could not export {source}")
