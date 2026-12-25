"""Game-ready ship: moving parts split at their joints, painted parts baked to atlases, foil baked from the crumpled mesh.
blender -b --factory-startup -P art/blender/wren_game.py -- [atlas size] [Wren|Heron|Auk|...] [foil] [quick]   (foil: bake only the tanks again. quick: keep the tanks' maps and skip the picture)"""
import bpy, bmesh, sys, pathlib, time, math, json, os, numpy as np
from mathutils import Vector as V, Matrix
ROOT = pathlib.Path(__file__).resolve().parents[2]; ARG = sys.argv[sys.argv.index("--")+1:]; N = int(ARG[0]); SHIP = ARG[1] if len(ARG) > 1 else "Wren"; ship = SHIP.lower(); T = time.time(); OUT = pathlib.Path(os.environ.get("SHIP_OUT", ROOT/"assets/game")); say = lambda *m: print("LOG", round(time.time()-T, 1), *m, flush=True)
bpy.ops.wm.open_mainfile(filepath=str(ROOT/f"assets/models/{ship}.blend")); sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
cp = bpy.context.preferences.addons["cycles"].preferences; cp.compute_device_type = "METAL"; cp.get_devices()
for d in cp.devices: d.use = d.type == "METAL"
QUICK = "quick" in ARG; PAINT = {m.name for m in bpy.data.materials if m.get("bake") and not m.name.startswith("mli_")} | {"paint_white", "paint_orange", "paint_grey", "eva_yellow", "cabin_liner", "paint_slate", "paint_dark"}
def select(*o):
    for x in sc.objects: x.select_set(x in o)
    bpy.context.view_layer.objects.active = o[-1]
tris = lambda o: sum(len(p.vertices)-2 for p in o.data.polygons)
ROWS = ["aluminium", "steel", "black_anodised", "cable_sleeve", "nozzle_niobium", "radiator", "lens"]; SMALL = {}  # the bare finishes share one material, "plain": a second UV picks the row, in the order of PLAIN in tools/build_play.py. Fittings under 15 cm get a twin, "plain_small", that casts no shadow
groups, tanks, src = {}, [], [o for o in sc.objects if o.type in {"MESH", "CURVE"}]
for o in src:
    if o.name.startswith("tank_mli"): tanks.append(o); continue
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); me.transform(o.matrix_world); mats = [m.name for m in me.materials if m]
    if o.matrix_world.determinant() < 0: me.flip_normals()
    if me.vertices and mats and all(n in ROWS for n in mats):
        co = np.empty(len(me.vertices)*3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
        if (co.max(0)-co.min(0)).max() < .15:
            for i, m in enumerate(me.materials):
                if m: SMALL.setdefault(m.name, None); w = bpy.data.materials.get(m.name+"~") or bpy.data.materials.new(m.name+"~"); me.materials[i] = w
    q = bpy.data.objects.new(o.name, me); sc.collection.objects.link(q); g = o["grp"]; pv = tuple(o["pivot"])
    a = "cabin" if g == "cabin" else "body"; kind = f"paint_{a}" if mats and mats[0] in PAINT else "plain"; groups.setdefault((g, kind), [pv, []])[1].append(q)
for o in src:
    if o not in tanks: bpy.data.objects.remove(o)
J = {}
for (g, kind), (pv, objs) in groups.items():
    select(*objs); bpy.ops.object.join(); o = bpy.context.view_layer.objects.active; o.name = f"{g}__{kind}"; J[g, kind] = o; o["pivot"] = pv
    for l in list(o.data.uv_layers): o.data.uv_layers.remove(l)
    uv = o.data.uv_layers.new(name="uv")
    if kind == "plain" and not {m.name for m in o.data.materials} <= {"window"}:  # bare metal wears one tiling finish: lay it on by position, a tile every two metres
        me = o.data; n = len(me.loops); vi = np.empty(n, np.int32); me.loops.foreach_get("vertex_index", vi); co = np.empty(len(me.vertices)*3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3); nn = np.empty(len(me.polygons)*3, np.float32); me.polygons.foreach_get("normal", nn); ax = np.abs(nn.reshape(-1, 3)).argmax(1); lt = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("loop_total", lt); ax = np.repeat(ax, lt); wm = [i for i, m in enumerate(me.materials) if m.name == "window"]; mi = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("material_index", mi); keep = np.repeat(np.isin(mi, wm), lt); was = np.empty(n*2, np.float32); uv.data.foreach_get("uv", was); p = co[vi]; q = np.where((ax == 0)[:, None], p[:, [1, 2]], np.where((ax == 1)[:, None], p[:, [0, 2]], p[:, [0, 1]]))*.5; q[keep] = was.reshape(-1, 2)[keep]; uv.data.foreach_set("uv", q.astype(np.float32).ravel())
    for m in o.data.materials: assert m, g
    if kind == "plain":
        me = o.data; names = [m.name for m in me.materials]; n = len(me.polygons); mi = np.empty(n, np.int32); me.polygons.foreach_get("material_index", mi); lt = np.empty(n, np.int32); me.polygons.foreach_get("loop_total", lt)
        k = me.uv_layers.new(name="kit"); row = np.array([ROWS.index(x.rstrip("~")) if x.rstrip("~") in ROWS else 0 for x in names]); q = np.full((int(lt.sum()), 2), .5, np.float32); q[:, 0] = np.repeat((row[mi]+.5)/8, lt); k.data.foreach_set("uv", q.ravel()); me.uv_layers[0].active = True
        new = []; to = []
        for x in names: y = x if x.rstrip("~") not in ROWS else "plain_small" if x.endswith("~") else "plain"; to.append(new.index(y) if y in new else len(new)); new += [] if y in new else [y]
        me.materials.clear(); [me.materials.append(bpy.data.materials.get(y) or bpy.data.materials.new(y)) for y in new]; me.polygons.foreach_set("material_index", np.array(to, np.int32)[mi]); me.update()
say("joined", {k[0]+"/"+k[1]: tris(o) for k, o in J.items()})
sc.cycles.samples = 5; sc.render.bake.margin = 6; sc.render.bake.use_selected_to_active = False
def new_mat(name, maps):
    m = bpy.data.materials.new(name); t = m.node_tree; b = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED")
    for k, im in maps.items():
        x = t.nodes.new("ShaderNodeTexImage"); x.image = im
        if k == "normal": q = t.nodes.new("ShaderNodeNormalMap"); t.links.new(x.outputs[0], q.inputs["Color"]); t.links.new(q.outputs[0], b.inputs["Normal"])
        elif k == "glow": t.links.new(x.outputs[0], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = 1
        else: t.links.new(x.outputs[0], b.inputs[{"color": "Base Color", "rough": "Roughness", "metal": "Metallic"}[k]])
    return m
def bake(objs, name, size, kinds, hi=None):
    maps = {}; mats = {m for o in objs for m in o.data.materials if m}
    for k in kinds:
        if QUICK and hi: im = bpy.data.images.load(str(OUT/f"{ship}_{name}_{k}.png")); im.colorspace_settings.name = "sRGB" if k == "color" else "Non-Color"; maps[k] = im; continue
        px = 64 if hi and k == "metal" else size//2 if k in ("metal", "glow") or k == "rough" and not hi else size  # where metal shows needs less detail than its colour does
        im = bpy.data.images.new(f"{ship}_{name}_{k}", px, px); im.colorspace_settings.name = "sRGB" if k in ("color", "glow") else "Non-Color"; undo, tmp = [], []
        for m in mats: t = m.node_tree; x = t.nodes.new("ShaderNodeTexImage"); x.image = im; t.nodes.active = x; tmp.append((t, x))
        if k not in ("normal", "glow"):
            for m in ({m for m in hi.data.materials} if hi else mats):
                t = m.node_tree; b = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED"); o = next(n for n in t.nodes if n.type == "OUTPUT_MATERIAL"); e = t.nodes.new("ShaderNodeEmission"); i = b.inputs[{"color": "Base Color", "rough": "Roughness", "metal": "Metallic"}[k]]
                if i.is_linked: t.links.new(i.links[0].from_socket, e.inputs[0])
                else: v = i.default_value; e.inputs[0].default_value = tuple(v) if hasattr(v, "__len__") else (v, v, v, 1)
                t.links.new(e.outputs[0], o.inputs[0]); undo.append((t, b, o, e))
        first = True
        if k == "glow":  # what the cabin's own lamps do to it, Sun off: kept as light, so it costs the game nothing
            for l in sc.objects:
                if l.type == "LIGHT": l.hide_render = not l.name.startswith("cab_light")
            sc.cycles.samples = 256; sc.cycles.caustics_reflective = sc.cycles.caustics_refractive = False; sc.cycles.sample_clamp_indirect = .5; bk = sc.render.bake; bk.use_pass_direct = bk.use_pass_indirect = bk.use_pass_color = True
        for o in objs: select(*([hi] if hi else []), o); bpy.ops.object.bake(type={"normal": "NORMAL", "glow": "DIFFUSE"}.get(k, "EMIT"), use_clear=first); first = False
        if k == "glow":
            sc.cycles.samples = 5
            for l in sc.objects:
                if l.type == "LIGHT": l.hide_render = l.name.startswith("cab_light")
        for t, b, o, e in undo: t.links.new(b.outputs[0], o.inputs[0]); t.nodes.remove(e)
        for t, x in tmp: t.nodes.remove(x)
        if k == "glow":  # a lone bright texel is noise and would read as a white speck on cloth: hold it to its neighbours
            q = np.empty(px*px*4, np.float32); im.pixels.foreach_get(q); q = q.reshape(px, px, 4)
            for _ in range(3): nb = np.sort(np.stack([np.roll(q[..., :3], (a, b), (0, 1)) for a in (-1, 0, 1) for b in (-1, 0, 1) if a or b]), 0); q[..., :3] = np.minimum(q[..., :3], (nb[3]+nb[4])*.5*1.15+.002)
            im.pixels.foreach_set(q.ravel()); im.update()
        im.filepath_raw = str(OUT/f"{im.name}.png"); im.file_format = "PNG"; im.save(); maps[k] = im; say("baked", im.name)
    return new_mat(f"M_{ship}_{name}", maps)
ONE = "cabin" in ARG  # only the cabin again: the rest stays as it was baked
for a in (() if "foil" in ARG else ("cabin",) if ONE else ("cabin", "body")):
    objs = [o for (g, k), o in J.items() if k == f"paint_{a}"]; select(*objs)
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=.0008); bpy.ops.object.mode_set(mode="OBJECT"); A3 = A2 = 0
    for o in objs:
        me = o.data; me.calc_loop_triangles(); n = len(me.loop_triangles); li = np.empty(n*3, np.int32); me.loop_triangles.foreach_get("loops", li); ar = np.empty(n, np.float32); me.loop_triangles.foreach_get("area", ar); uv = np.empty(len(me.loops)*2, np.float32); me.uv_layers.active.data.foreach_get("uv", uv); t = uv.reshape(-1, 2)[li].reshape(-1, 3, 2); d, e = t[:, 1]-t[:, 0], t[:, 2]-t[:, 0]; A3 += float(ar.sum()); A2 += float(np.abs(d[:, 0]*e[:, 1]-d[:, 1]*e[:, 0]).sum()/2)
    say("uv", a, "metres across the atlas", round(math.sqrt(A3/A2), 1))  # tools/build_play.py lays the fine paint relief by this
    m = bake(objs, a, N, ("color", "rough", "metal")+(("glow",) if a == "cabin" else ()))
    for o in objs: o.data.materials.clear(); o.data.materials.append(m); [o.data.color_attributes.remove(c) for c in list(o.data.color_attributes)]; o.data.polygons.foreach_set("material_index", [0]*len(o.data.polygons)); o.data.update()
sc.render.bake.use_selected_to_active = True; sc.render.bake.cage_extrusion = .06; sc.render.bake.max_ray_distance = .15; low = []
for i, h in enumerate(() if ONE else tanks):
    sc.render.bake.max_ray_distance = .15*max(1, max(h.scale))  # the inflation goes with the object's scale, the reach is in metres
    bm = bmesh.new(); bm.loops.layers.uv.new("uv"); bmesh.ops.create_uvsphere(bm, u_segments=96, v_segments=48, radius=1.215 if ship == "wren" else 1.235, calc_uvs=True); me = bpy.data.meshes.new(f"tank{i}"); bm.to_mesh(me); bm.free(); me.shade_smooth(); o = bpy.data.objects.new(f"body__tank{i}", me); sc.collection.objects.link(o); o.matrix_world = h.matrix_world.copy()
    t0 = bpy.data.materials.new("t"); me.materials.append(t0); m = bake([o], f"tank{i}", 2048, ("color", "rough", "metal", "normal"), h) if i < 2 else bpy.data.materials[f"M_{ship}_tank{i % 2}"]; me.materials.clear(); me.materials.append(m); low.append(o)  # two foils are baked; more tanks take turns with them
if "foil" in ARG: say("foil only"); sys.exit()
for h in tanks: h.hide_render = True
parts = {}
for g in ["cabin"] if ONE else sorted({g for g, _ in J}):
    objs = [o for (gg, k), o in J.items() if gg == g]+(low if g == "body" else []); pv = V(J[next(k for k in J if k[0] == g)]["pivot"])
    for o in objs: o.data.transform(Matrix.Translation(-pv)@o.matrix_world); o.matrix_world = Matrix.Identity(4); o.data.update()
    if len(objs) > 1: select(*objs); bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active if len(objs) > 1 else objs[0]; o.name = f"SM_{SHIP}_{g}"; select(o); bpy.ops.export_scene.fbx(filepath=str(OUT/f"{o.name}.fbx"), use_selection=True, mesh_smooth_type="FACE", add_leaf_bones=False)
    o.location = pv; parts[o.name] = {"pivot_m": [round(x, 4) for x in pv], "tris": tris(o), "materials": [m.name for m in o.data.materials]}
if ONE: was = json.loads((OUT/f"{ship}_parts.json").read_text()); was.update(parts); parts = was
par = {"upper": "base", "fore": "upper", "head": "fore"}
for n, p in parts.items(): k = n.split("_")[-1]; p["parent"] = n.replace(k, par[k]) if k in par else (f"SM_{SHIP}_arm_grip_head" if "_jaw_" in n else None if n.endswith("body") else f"SM_{SHIP}_body")
for n, p in parts.items(): p["parent"] = "SM_Auk_beam" if n.startswith("SM_Auk_wedge_") else p["parent"]  # the wedges ride on the beam
(OUT/f"{ship}_parts.json").write_text(json.dumps(parts, indent=1)); say("total tris", sum(p["tris"] for p in parts.values()), {n: p["tris"] for n, p in parts.items()})
if QUICK: sys.exit()
sc.cycles.samples = 48; sc.render.filepath = str(ROOT/f"art/renders/{ship}_game.png"); bpy.ops.render.render(write_still=True); say("rendered")
