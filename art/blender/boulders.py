"""Light copies of the two scanned rocks, for the hundreds that only fill the distance. blender -b -P art/blender/boulders.py"""
import bpy, pathlib
A = pathlib.Path(__file__).resolve().parents[2]/"assets/game"
for src, dst in (("rock_big", "boulder_a"), ("rock_small", "boulder_b")):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=str(A/(src+".fbx"))); o = next(x for x in bpy.data.objects if x.type == "MESH"); bpy.context.view_layer.objects.active = o; o.select_set(True)
    m = o.modifiers.new("d", "DECIMATE"); m.ratio = .05; bpy.ops.object.modifier_apply(modifier="d"); bpy.ops.object.transform_apply(location=False, rotation=True, scale=True); bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.mesh.remove_doubles(threshold=.0005); bpy.ops.mesh.dissolve_degenerate(threshold=.0005); bpy.ops.mesh.quads_convert_to_tris(); bpy.ops.object.mode_set(mode="OBJECT"); o.data.validate(clean_customdata=True);
    o.data.materials.clear(); o.data.materials.append(bpy.data.materials.new("rock")); bpy.ops.object.shade_smooth(); o.name = o.data.name = dst
    bpy.ops.export_scene.fbx(filepath=str(A/(dst+".fbx")), use_selection=True, mesh_smooth_type="FACE", add_leaf_bones=False); print("BOULDER", dst, len(o.data.polygons), tuple(round(v, 2) for v in o.dimensions))
