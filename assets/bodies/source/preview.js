import bpy from 'bpy';
const D = bpy.data, C = bpy.context;
export async function show(name, { pos, idx }, bulk) {
  for (const o of Array.from(D.objects)) D.objects.remove(o);
  const mesh = D.meshes.new(name), ob = D.objects.new(name, mesh);
  C.scene.collection.objects.link(ob);
  await bulk.mesh_upload({ object: name, positions: new Float32Array(pos.map(v => v * 0.001)), face_vertices: new Int32Array(idx), face_sizes: new Int32Array(idx.length / 4).fill(4) });
  ob.select_set(true); C.view_layer.objects.active = ob; bpy.ops.object.shade_smooth();
  const s = C.scene.display.shading; s.light = 'STUDIO'; s.show_cavity = true; s.cavity_type = 'BOTH';
  return ob;
}
