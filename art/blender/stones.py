"""Export the loose stones as light meshes plus instance transforms, in Unreal units and axes."""
import bpy, json, pathlib, sys
from mathutils import Matrix
ROOT = pathlib.Path(__file__).resolve().parents[2]; OUT = ROOT/"assets/game"
bpy.ops.wm.open_mainfile(filepath=str(ROOT/"assets/models/asteroid.blend")); sc = bpy.context.scene; bpy.context.view_layer.update()
def ue(m):
    l, q, s = m.decompose(); return [round(v, 4) for v in (l.x*100, -l.y*100, l.z*100, -q.x, q.y, -q.z, q.w, s.x)]
inst = {}
for o in sc.objects:
    if o.name.startswith("stone"): inst.setdefault(o.data.name, []).append(ue(o.matrix_world))
data, out = {n: bpy.data.meshes[n] for n in inst}, {}
for k, (n, me) in enumerate(sorted(data.items())):
    worn = max(p.material_index for p in me.polygons) == 0; r = max(me.vertices, key=lambda v: v.co.length).co.length
    for kind, tris, pick in (("Stone", 900, lambda t: t[7]*r >= .3), ("Pebble", 120, lambda t: t[7]*r < .3)):  # metres
        ts = [t for t in inst[n] if pick(t)]
        if not ts: continue
        o = bpy.data.objects.new(f"SM_{kind}_{k:02d}", me.copy()); sc.collection.objects.link(o)
        for x in sc.objects: x.select_set(x is o)
        bpy.context.view_layer.objects.active = o; m = o.modifiers.new("d", "DECIMATE"); m.ratio = tris/len(me.polygons); bpy.ops.object.modifier_apply(modifier="d")
        if worn: o.data.materials.pop(index=1)
        bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=.01); bpy.ops.object.mode_set(mode="OBJECT"); o.data.shade_smooth()
        bpy.ops.export_scene.fbx(filepath=str(OUT/f"{o.name}.fbx"), use_selection=True, mesh_smooth_type="FACE", add_leaf_bones=False); out[o.name] = ts; print("LOG", o.name, len(ts))
pieces = {f"rock_{n}": ue(bpy.data.objects[n].matrix_world) for n in ("big", "small")}
(OUT/"stones.json").write_text(json.dumps({"stones": out, "pieces": pieces})); print("LOG", len(out), "shapes", sum(map(len, out.values())), "instances", pieces)
