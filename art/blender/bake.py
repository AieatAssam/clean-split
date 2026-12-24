"""Bake the split rock to game-ready meshes: 60k triangles each, unique UVs, 4K maps, FBX.
blender -b --factory-startup -P art/blender/bake.py -- [size]"""
import bpy, sys, pathlib, time
ROOT = pathlib.Path(__file__).resolve().parents[2]; N = int(sys.argv[sys.argv.index("--")+1]); T = time.time(); OUT = ROOT/"assets/game"; OUT.mkdir(exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(ROOT/"assets/models/asteroid.blend")); sc = bpy.context.scene
cp = bpy.context.preferences.addons["cycles"].preferences; cp.compute_device_type = "METAL"; cp.get_devices()
for d in cp.devices: d.use = d.type == "METAL"
for o in [o for o in sc.objects if o.type == "MESH" and o.name.split(".")[0] not in ("big", "small")]: bpy.data.objects.remove(o)
sc.cycles.samples = 4; sc.render.bake.use_selected_to_active = True; sc.render.bake.cage_extrusion = .12; sc.render.bake.max_ray_distance = .3; sc.render.bake.margin = 12
def select(*o):
    for x in sc.objects: x.select_set(x in o)
    bpy.context.view_layer.objects.active = o[-1]
for name in ("big", "small"):
    hi = bpy.data.objects[name]; hi.matrix_world.identity() if False else None; lo = hi.copy(); lo.data = hi.data.copy(); lo.name = f"rock_{name}"; sc.collection.objects.link(lo); select(lo)
    m = lo.modifiers.new("d", "DECIMATE"); m.ratio = 60000/sum(len(p.vertices)-2 for p in lo.data.polygons); bpy.ops.object.modifier_apply(modifier="d")
    lo.data.materials.clear(); mt = bpy.data.materials.new(lo.name); lo.data.materials.append(mt); lo.data.polygons.foreach_set("material_index", [0]*len(lo.data.polygons)); nt = mt.node_tree; pb = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=.002); bpy.ops.object.mode_set(mode="OBJECT"); lo.data.shade_smooth()
    print("LOG", name, "tris", sum(len(p.vertices)-2 for p in lo.data.polygons), round(time.time()-T, 1), flush=True); select(hi, lo)
    def bake(kind, pass_, cs):
        im = bpy.data.images.new(f"{lo.name}_{kind}", N, N); im.colorspace_settings.name = cs; tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = im; nt.nodes.active = tn
        if pass_ == "EMIT": # route any shader input to emission so metal and colour bake exactly
            undo = []
            for ms in hi.data.materials:
                t = ms.node_tree; b = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED"); o = next(n for n in t.nodes if n.type == "OUTPUT_MATERIAL"); e = t.nodes.new("ShaderNodeEmission"); i = b.inputs[{"color": "Base Color", "rough": "Roughness", "metal": "Metallic"}[kind]]
                if i.is_linked: t.links.new(i.links[0].from_socket, e.inputs[0])
                else: v = i.default_value; e.inputs[0].default_value = tuple(v) if hasattr(v, "__len__") else (v, v, v, 1)
                t.links.new(e.outputs[0], o.inputs[0]); undo.append((t, b, o, e))
        bpy.ops.object.bake(type=pass_)
        if pass_ == "EMIT":
            for t, b, o, e in undo: t.links.new(b.outputs[0], o.inputs[0]); t.nodes.remove(e)
        im.filepath_raw = str(OUT/f"{im.name}.png"); im.file_format = "PNG"; im.save(); print("LOG", im.name, round(time.time()-T, 1), flush=True); return tn
    c, r, me, n = bake("color", "EMIT", "sRGB"), bake("rough", "EMIT", "Non-Color"), bake("metal", "EMIT", "Non-Color"), bake("normal", "NORMAL", "Non-Color")
    nm = nt.nodes.new("ShaderNodeNormalMap"); L = nt.links.new; L(c.outputs[0], pb.inputs["Base Color"]); L(r.outputs[0], pb.inputs["Roughness"]); L(me.outputs[0], pb.inputs["Metallic"]); L(n.outputs[0], nm.inputs["Color"]); L(nm.outputs[0], pb.inputs["Normal"])
    select(lo); bpy.ops.export_scene.fbx(filepath=str(OUT/f"{lo.name}.fbx"), use_selection=True, mesh_smooth_type="FACE", add_leaf_bones=False); hi.hide_render = True
sc.cycles.samples = 64; sc.render.filepath = str(ROOT/"art/renders/rock_game.png"); bpy.ops.render.render(write_still=True); print("LOG rendered", round(time.time()-T, 1))
