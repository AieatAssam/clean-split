"""The cabins after a bake: every canopy pane turned to face outward and given its slight bow and, once art/blender/gunnel.py has made the new seated figure, the old pilot who was baked into the cab taken out (Glass.cpp puts the new one in the seat).
1) blender -b --factory-startup -P tools/build_cabs.py        rewrites assets/game/SM_*_cabin.fbx; safe to run again
2) Unreal: -run=pythonscript -script=tools/build_cabs.py      brings the five cabins and the canopy glass in, without the whole of build_play.py"""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); FIGURE = f"{ROOT}/assets/game/gunnel/SM_PilotSeated.fbx"; BOATS = ("Wren", "Heron", "Tern", "Auk", "Pelican"); FBX = lambda s: f"{ROOT}/assets/game/SM_{s}_cabin.fbx"
try: import bpy
except ImportError: bpy = None
if bpy:
    import bmesh, math
    from mathutils import Vector as V
    from mathutils.bvhtree import BVHTree
    N = 10  # cuts along each side of a pane
    PILOT = {"suit", "helmet", "visor", "helmet_lip", "visor_pivot", "neck_seal", "neck_dam", "wrist_ring", "glove", "webbing", "buckle", "suit_panel", "suit_hose", "comm_lead", "arm_band_cloth", "stick", "stick_boot"}  # what pilot() in art/blender/cab.py builds; the new figure brings its own sticks
    def old_pilot(s):  # his surface, out of the boat's model file: only what stands within arm's reach of the suit
        bpy.ops.wm.open_mainfile(filepath=f"{ROOT}/assets/models/{s.lower()}.blend"); dg = bpy.context.evaluated_depsgraph_get(); O = [o for o in bpy.context.scene.objects if o.type in {"MESH", "CURVE"}]
        suit = next((o for o in O if o.name.split(".")[0] == "suit"), None)
        if not suit: return None  # baked without him already
        c = [suit.matrix_world@V(q) for q in suit.bound_box]; lo = [min(p[i] for p in c)-.25 for i in range(3)]; hi = [max(p[i] for p in c)+.25 for i in range(3)]; co, tri = [], []
        for o in O:
            if o.name.split(".")[0] not in PILOT: continue
            p = o.matrix_world@(sum((V(q) for q in o.bound_box), V())/8)
            if not all(lo[i] <= p[i] <= hi[i] for i in range(3)): continue
            m = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); n = len(co); co += [o.matrix_world@v.co for v in m.vertices]; m.calc_loop_triangles(); tri += [[n+i for i in t.vertices] for t in m.loop_triangles]
        return BVHTree.FromPolygons(co, tri)
    # the cable loom under the dash went through the pilot's boot in these two: moved inboard in the mesh itself, so that their baked maps still fit. As cabin() in cab.py now lays it
    LOOM = {"Heron": (-10.95, 1.025, .85, 2.9, -11.97, 1.78), "Tern": (-14.7, -.575, .62, 1.95, -15.72, .17)}  # hips x, floor, seat y, dash width, dash x, dash top
    def old_loom(s):
        if s not in LOOM: return None
        x, floor, seat, wide, dx, dz = LOOM[s]; bpy.ops.wm.open_mainfile(filepath=f"{ROOT}/assets/models/{s.lower()}.blend"); dg = bpy.context.evaluated_depsgraph_get(); co, tri = [], []
        for o in bpy.context.scene.objects:
            if o.name.split(".")[0] != "dash_loom": continue
            m = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); n = len(co); co += [o.matrix_world@v.co for v in m.vertices]; m.calc_loop_triangles(); tri += [[n+i for i in t.vertices] for t in m.loop_triangles]
        if not co or max(abs(v.y) for v in co) < seat-.2: return None  # that model already has it inboard
        path = [V(p) for p in ((dx+.06, wide*.22, dz-.38), (dx+.10, wide*.24, dz-.55), (dx+.05, wide*.33, floor+.12), (dx+.35, wide*.40, floor+.05), (x+.6, wide*.42, floor+.05))]
        return BVHTree.FromPolygons(co, tri), path, seat-.30
    def move_loom(me, loom):
        tree, path, to = loom; n = 0
        for v in me.vertices:
            hit = tree.find_nearest(v.co)
            if hit[0] is None or hit[3] > .004: continue
            side = 1 if v.co.y > 0 else -1; q = V((v.co.x, abs(v.co.y), v.co.z)); best = None
            for a, b in zip(path, path[1:]):
                d = b-a; t = max(0, min(1, (q-a).dot(d)/d.length_squared)); c = a+d*t
                if best is None or (q-c).length < (q-best).length: best = c
            v.co.y = side*(to+max(-.018, min(.018, q.y-best.y))); n += 1
        return n
    for s in BOATS:
        loom = old_loom(s); gone = old_pilot(s) if os.path.exists(FIGURE) else None; bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=FBX(s))
        o = next(x for x in bpy.context.scene.objects if x.type == "MESH"); bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); me = o.data
        wm = [i for i, m in enumerate(me.materials) if m.name.split(".")[0] == "window"]; old = [p for p in me.polygons if p.material_index in wm]
        lo = V([min(v.co[i] for v in me.vertices) for i in range(3)]); hi = V([max(v.co[i] for v in me.vertices) for i in range(3)])
        bowed = len(old) > 40; dead = []
        if gone:
            near = [gone.find_nearest(v.co)[3] < .004 for v in me.vertices]; dead = [p.index for p in me.polygons if p.material_index not in wm and all(near[i] for i in p.vertices) and gone.find_nearest(p.center)[3] < .004]
        if dead:
            bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[bm.faces[i] for i in dead], context="FACES"); bm.to_mesh(me); bm.free(); old = [p for p in me.polygons if p.material_index in wm]
        print("CABS", s, "old pilot:", len(dead), "faces out")
        if bowed: old = []
        moved = move_loom(me, loom) if loom else 0
        if moved: print("CABS", s, "loom:", moved, "points moved inboard")
        if not old and not dead and not moved: continue
        mid = V(((lo.x+hi.x)/2, 0, (lo.z+hi.z)/2)); quads = []
        for p in old:
            q = [me.vertices[i].co.copy() for i in p.vertices]; uv = [tuple(me.uv_layers["uv"].data[l].uv) for l in p.loop_indices]; assert len(q) == 4, (s, "pane is not a quad")
            q = [q[uv.index(min(uv, key=lambda t: (t[0]-a)**2+(t[1]-b)**2))] for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))]
            n = (q[2]-q[0]).cross(q[3]-q[1]).normalized(); c = sum(q, V())/4
            if n.dot(c-mid) < 0: n = -n
            quads.append((q, n))
        if old:
            bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[bm.faces[p.index] for p in old], context="FACES"); bm.to_mesh(me); bm.free()
        g = bmesh.new(); u1 = g.loops.layers.uv.new("uv"); u2 = g.loops.layers.uv.new("kit")
        for q, n in quads:
            area = (q[2]-q[0]).cross(q[3]-q[1]).length/2; sag = .042*min(1.0, math.sqrt(area))
            P = [[g.verts.new(q[0].lerp(q[1], i/N).lerp(q[3].lerp(q[2], i/N), j/N)+n*sag*(1-(2*i/N-1)**2)*(1-(2*j/N-1)**2)) for j in range(N+1)] for i in range(N+1)]
            turn = (q[1]-q[0]).cross(q[3]-q[0]).dot(n) < 0; Su = 50*((q[1]-q[0]).length+(q[2]-q[3]).length); Sv = 50*((q[3]-q[0]).length+(q[2]-q[1]).length)  # cm
            for i in range(N):
                for j in range(N):
                    c = [(i, j), (i+1, j), (i+1, j+1), (i, j+1)]; c = c[::-1] if turn else c; f = g.faces.new([P[a][b] for a, b in c]); f.smooth = True
                    for l, (a, b) in zip(f.loops, c): l[u1].uv = (a/N, b/N); l[u2].uv = (Su, 1-Sv)  # the pane's size for the glass shader (Unreal turns v over)
        if quads:
            gm = bpy.data.meshes.new("panes"); g.to_mesh(gm); gm.materials.append(me.materials[wm[0]]); gm.polygons.foreach_set("material_index", [0]*len(gm.polygons))
            go = bpy.data.objects.new("panes", gm); bpy.context.scene.collection.objects.link(go); go.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.join()
        g.free()
        print("CABS", s, len(quads), "panes,", len(o.data.polygons), "faces,", [m.name for m in o.data.materials], [l.name for l in o.data.uv_layers], "bounds", [round(x, 3) for x in lo], [round(x, 3) for x in hi])
        bpy.ops.export_scene.fbx(filepath=FBX(s)+".n.fbx", use_selection=True, mesh_smooth_type="FACE", add_leaf_bones=False); os.replace(FBX(s)+".n.fbx", FBX(s))
else:
    import unreal as u
    src = open(ROOT+"/tools/build_play.py").read()
    exec(src[:src.index('for n in ("paint", "foil", "regolith"):')])  # the helpers, the shared reflections
    T = lambda n: load("/Game/Textures/"+n); SHIP = {}
    exec(src[src.index("# ---- canopies (glass)"):src.index("# ---- end canopies")])
    u.load_module("StaticMeshEditor"); SME = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
    exec(src[src.index("def boat_lods(a):"):src.index('for path in EAL.list_assets("/Game/Meshes", False):')])
    __o = u.FbxImportUI(); __o.import_materials = __o.import_textures = __o.import_animations = False; __o.import_mesh = True; __o.import_as_skeletal = False; __d = __o.static_mesh_import_data; __d.combine_meshes = True; __d.generate_lightmap_u_vs = False; __d.auto_generate_collision = False; __d.normal_import_method = u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
    for s in BOATS:
        imp(FBX(s), "/Game/Meshes", __o); a = load(f"/Game/Meshes/SM_{s}_cabin"); hits = 0; low = s.lower()
        for i, q in enumerate(a.static_materials):
            k = str(q.material_slot_name).split(".")[0]
            p = SHIP["M_window"] if k == "window" else load("/Game/Play/W_plain") if k.startswith("plain") else load("/Game/Materials/M_lamp") if k == "lamp" else load("/Game/Play/W_cabin" if s == "Wren" else f"/Game/Play/W_{low}_cabin")
            if p: a.set_material(i, p); hits += 1
        boat_lods(a); EAL.save_loaded_asset(a)
        u.log(f"PLAY cabs {s} {hits} of {len(a.static_materials)} materials, box {a.get_bounding_box().min} {a.get_bounding_box().max}")
    # the clear and the gold pane the Keeps put on her, if they have been built
    for n, t in (("M_KpClear", ((.96, 1.0, 1.04), .09, .04, .94)), ("M_KpGold", ((1.35, .98, .48), .55, .10, .55))):
        if EAL.does_asset_exist("/Game/Yard/Keeps/"+n): pane(n, "/Game/Yard/Keeps", *t)
    u.log("PLAY cabs saved")
