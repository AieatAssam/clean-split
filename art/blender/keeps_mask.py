"""Which part of each boat's paint is which, for the coats of paint the player buys. Reads the finished boat (assets/models) and the game mesh with its atlas, and writes assets/game/keeps/T_KpMask_BOAT_body.png and _cabin.png:
red: truss (ribs), green: legs, blue: half for white hull panels, full for the coloured bands. Changes no boat. Blender -b --factory-startup -P art/blender/keeps_mask.py [-- Wren,Tern]"""
import bpy, os, sys, re, time, pathlib, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT = pathlib.Path(__file__).resolve().parents[2]; WANT = sys.argv[sys.argv.index("--")+1].split(",") if "--" in sys.argv else ["Wren", "Heron", "Auk", "Tern", "Pelican"]; T0 = time.time()
RIBS = re.compile(r"^(batten|longeron|diagonal|frame|strut|cross|header_post)$"); LEGS = re.compile(r"^(leg|leg_brace|splay|foot_brace|leg_tube|basket_hanger|basket_brace|post|prop|prop_brace|cradle_leg)$"); PANEL = re.compile(r"^(hull|chest|chest_end|win_frame|aft_drum|drum|nose|cheek|brow|aft_band|fore_band|head_band|tail_band|chest_band|cab_back|chest_frame|neck|shroud|aft_ring|thrust_ring|hold_skin|visor)$")
LEG = dict(Heron=[(5.3, 3.7, -6.0, 3.4, 1.45, -1.15), (-5.3, 3.7, -6.0, -3.4, 1.45, -1.15)], Auk=[(16.2, 5.6, -6.5, 13.86, 2.0, -.7)], Tern=[(-4.75, 4.45, -5.3, -2.7, 1.5, -1.1), (10.55, 4.45, -5.3, 8.7, 1.5, -1.1)], Pelican=[(-6.8, 4.9, -7.4, -5.2, 1.3, -1.1), (9.9, 4.9, -7.4, 7.9, 2.25, -2.05)])  # foot to hip, the +Y one of each pair: what is painted and stands within 34 cm of one of these lines is leg
def on_leg(boat, p):
    for l in LEG.get(boat, []):
        a, b, q = Vector(l[:3]), Vector(l[3:]), Vector((p.x, abs(p.y), p.z)); d = b-a; t = (q-a).dot(d)/d.dot(d)
        if -.03 < t < .97 and (a+d*t-q).length < .34: return True
for boat in WANT:
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/f"assets/models/{boat.lower()}.blend")); dep = bpy.context.evaluated_depsgraph_get(); V, F, K, n = [], [], [], 0; seen = {}
    for o in bpy.data.objects:
        if o.type != "MESH" or o.hide_render: continue
        name = re.sub(r"[._]?\d+$", "", o.name); e = o.evaluated_get(dep); m = e.to_mesh(); M = o.matrix_world
        mats = [(s.material.name if s.material else "").split(".")[0] for s in o.material_slots] or [""]
        V += [M@v.co for v in m.vertices]
        for p in m.polygons:
            mat = mats[min(p.material_index, len(mats)-1)]; k = 0
            if mat == "paint_white": k = 1 if RIBS.match(name) else 2 if LEGS.match(name) else 3 if PANEL.match(name) else 0
            elif mat in ("paint_orange", "paint_slate", "paint_dark") and PANEL.match(name): k = 4
            if mat.startswith("paint_") and k != 3 and on_leg(boat, M@p.center): k = 2
            if k: seen[(name, mat, k)] = seen.get((name, mat, k), 0)+1
            F.append([n+i for i in p.vertices]); K.append(k)
        n += len(m.vertices); e.to_mesh_clear()
    print("LOG", boat, len(F), "faces;", sorted((k[2], k[0], c) for k, c in seen.items()), flush=True)
    tree = BVHTree.FromPolygons(V, F); bpy.ops.wm.read_factory_settings(use_empty=True); COL = {0: (0, 0, 0), 1: (1, 0, 0), 2: (0, 1, 0), 3: (0, 0, .5), 4: (0, 0, 1)}
    for part in ("body", "cabin"):
        bpy.ops.object.select_all(action="DESELECT"); bpy.ops.import_scene.fbx(filepath=str(pathlib.Path(os.environ.get("KEEPS_CABINS", ROOT/"assets/game").replace("BOAT", boat.lower()) if part == "cabin" and "KEEPS_CABINS" in os.environ else ROOT/"assets/game")/f"SM_{boat}_{part}.fbx")); obs = [o for o in bpy.context.selected_objects if o.type == "MESH"]; tot = [0]*5
        img = bpy.data.images.new(f"mask_{part}", 2048, 2048, alpha=False, float_buffer=False); img.colorspace_settings.name = "Non-Color"; img.generated_color = (0, 0, 0, 1); use = []
        for o in obs:
            me = o.data; M = o.matrix_world; slot = [m.name.split(".")[0] if m else "" for m in me.materials]; a = me.color_attributes.new("k", "FLOAT_COLOR", "CORNER"); buf = np.zeros((len(me.loops), 4), np.float32); buf[:, 3] = 1
            for p in me.polygons:
                if slot[p.material_index] != f"M_{boat.lower()}_{part}": continue
                hit = tree.find_nearest(M@p.center); k = K[hit[2]] if hit[0] is not None and hit[3] < .08 else 0; tot[k] += 1; buf[p.loop_start:p.loop_start+p.loop_total, :3] = COL[k]
            a.data.foreach_set("color", buf.ravel()); me.color_attributes.active_color = a
            for i, s in enumerate(slot):
                mt = bpy.data.materials.new("m"); mt.use_nodes = True; nt = mt.node_tree; nt.nodes.clear(); t = nt.nodes.new("ShaderNodeTexImage"); t.image = img if s == f"M_{boat.lower()}_{part}" else bpy.data.images.get("spare") or bpy.data.images.new("spare", 16, 16); nt.nodes.active = t
                c = nt.nodes.new("ShaderNodeVertexColor"); c.layer_name = "k"; em = nt.nodes.new("ShaderNodeEmission"); ou = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(c.outputs[0], em.inputs[0]); nt.links.new(em.outputs[0], ou.inputs[0]); me.materials[i] = mt
        sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.samples = 1; sc.render.bake.margin = 8; sc.view_settings.view_transform = "Standard"; bpy.ops.object.select_all(action="DESELECT"); [o.select_set(True) for o in obs]; bpy.context.view_layer.objects.active = obs[0]; bpy.ops.object.bake(type="EMIT", margin=8)
        img.filepath_raw = str(ROOT/f"assets/game/keeps/T_KpMask_{boat}_{part}.png"); img.file_format = "PNG"; img.save(); print(f"LOG {time.time()-T0:.0f}s {boat} {part}: faces none/ribs/legs/white/band {tot}", flush=True); [bpy.data.objects.remove(o) for o in obs]
