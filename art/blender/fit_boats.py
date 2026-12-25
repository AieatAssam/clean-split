# Where every bought part goes on every boat (run inside keeps.py by fit.py). Metres in the boats' own Blender drawing: nose to -X, up +Z, the side the dock camera sees is -Y, the claw works on +Y
import json, re; from mathutils.bvhtree import BVHTree
R_D = (ROOT/"Game/Source/Overburden/Rules/Data.h").read_text(); ENUM = [w for w in re.findall(r"\w+", re.sub(r"//.*", "", re.search(r"enum class U : uint8_t \{(.*?)Count", R_D, re.S).group(1)))]; G_ = ROOT/"assets/game"; BOATS = ("Wren", "Heron", "Auk", "Tern", "Pelican")
OUTL, OUTR, UP, FRONT, DOWN = (-.35, -.90, .28), (-.30, .90, .30), (-.45, -.70, .55), (-.75, -.60, .30), (-.5, -.8, -.45)
# (unlock, part, place, turn, size, clear side, what it hangs from). A letter in the place is looked for on the hull: T from above, B from below, L from -Y, R from +Y. Turn: degrees about x, y, z, or ("along", from, to, roll) for a clamp round an arm
LEG = (-.42, -.87, .25)  # along the row of the Auk's legs, just ahead of it: the side the Sun reaches
FL, FR = (0, 0, 0), (0, 0, 180)  # flat on the -Y side, on the +Y side
def arm(up, fo, head, s, dz, vane, gauge):  # what sits on the cutter arm. vane, gauge: how far along, size
    o = (head[0], head[1], head[2]+dz); return [("HeatVanes", "FtVanes", ("arm", up, fo, vane[0]), ("along", up, fo, 0), vane[1], OUTL, "arm_cutter_upper"), ("StrainGauge", "FtGauge", ("arm", fo, head, gauge[0]), ("along", fo, head, 0), gauge[1], OUTL, "arm_cutter_fore")]+[(u, p, o, (0, 0, 0), s, w, "arm_cutter_head") for u, p, w in (("LongLens", "FtLens", FRONT), ("PairedBeam", "FtPair", DOWN), ("ColdBeam", "FtCold", (-.5, .8, .35)), ("ReliefCut", "FtRelief", DOWN), ("DiamondHead", "FtDiamond", FRONT))]
def roof(net, ns, dock, ds, tag, home, s): return [("CatchNet", "FtNet", (*net, "T"), FL, ns, FRONT, "cabin"), ("DockComputer", "FtDock", (*dock, "T"), FL, ds, FRONT, "cabin"), ("TagGun", "FtTag", (*tag, "T"), FL, s, UP, "cabin"), ("HomeRun", "FtHome", (*home, "T"), FL, s, UP, "cabin")]
def cellar(x, y, z, s, h="body"): return [("StormCellar", "FtCellar", (x, -y, z), FL, s, OUTL, h), ("StormCellar", "FtCellar", (x, y, z), (180, 0, 0), s, OUTL, h)]
def hull(*r): return [(u, p, a, t, s, w, "body") for u, p, a, t, s, w in r]
FITS = {
 "Wren": arm((-7.2, -.75, -1.84), (-8.2, -.85, -2.75), (-9.7, -.9, -2.85), .94, -.06, (.52, .95), (.42, .95))+roof((-7.35, 0), 1.0, (-7.12, 0), .8, (-5.25, -.80), (-5.25, .82), 1.0)+cellar(-4.98, 1.86, 0, .9, "cabin")+hull(
  ("TrimSaw", "FtSaw", (-3.36, -.94, -.86), FL, 1.0, OUTL), ("HoldRacks", "FtRack", (0, -1.28, -1.72), FL, 1.0, OUTL), ("DeepRacks", "FtDeep", (1.25, 1.28, -1.72), FR, .75, OUTR), ("DropTank", "FtTank", (2.4, 0, .93), FL, 1.0, UP), ("SpinMatch", "FtGyro", (-.10, 0, .93), FL, 1.0, UP),
  ("DeepEar", "FtEar", (5.15, 0, "T"), FL, .9, UP), ("FourPoint", "FtFour", (.20, -.93, 0), (0, 0, 90), .9, OUTL), ("ColdRunning", "FtCool", (5.0, 1.205, 0), FR, 1.0, OUTR)),
 "Heron": arm((-8.2, -2.65, -.9), (-10.9, -3.35, -3.6), (-15.2, -2.0, -3.1), 1.4, -.04, (.50, 1.7), (.22, 1.75))+roof((-12.0, 0), 1.3, (-11.75, 0), 1.1, (-9.35, -1.0), (-9.55, 1.0), 1.2)+cellar(-9.0, 2.28, 2.15, 1.15, "cabin")+hull(
  ("TrimSaw", "FtSaw", (-6.35, -1.56, -1.12), FL, 1.4, OUTL), ("HoldRacks", "FtRack", (0, -2.42, -2.55), FL, 1.5, OUTL), ("DeepRacks", "FtDeep", (1.6, 2.42, -2.45), FR, 1.15, OUTR), ("DropTank", "FtTank", (6.95, 0, 1.25), FL, 1.45, UP), ("SpinMatch", "FtGyro", (-2.75, 0, 1.25), FL, 1.3, UP),
  ("DeepEar", "FtEar", (8.75, -1.45, "T"), FL, 1.25, UP), ("FourPoint", "FtFour", (-6.4, 1.55, 0), (0, 0, -90), 1.3, OUTR), ("ColdRunning", "FtCool", (9.0, -2.58, 0), FL, 1.2, OUTL)),
 "Auk": [("CatchNet", "FtNet", (-18.7, 0, "T"), FL, 1.5, FRONT, "cabin"), ("DockComputer", "FtDock", (-18.35, 0, "T"), FL, 1.2, FRONT, "cabin"), ("TagGun", "FtTag", (-14.85, -1.30, "T"), FL, 1.15, UP, "cabin"), ("HomeRun", "FtHome", (-15.2, 1.35, "T"), FL, 1.3, UP, "cabin"),
  ("StrainGauge", "FtGauge", (-19.95, -5.61, -.1), (0, 90, 0), 1.2, (-.35, -.93, .1), "auk_1"), ("HeatVanes", "FtVanes", (-19.95, -1.2, 1.05), (0, 0, -90), 1.25, FRONT, "auk_1"),
  ("LongLens", "FtLens", (-20.87, -4.8, -.45), (-8, -90, 0), 1.10, FRONT, "auk_2"), ("ColdBeam", "FtCold", (-20.87, 2.4, -.45), (100, -90, 0), 1.10, LEG, "auk_5"), ("PairedBeam", "FtPair", (-20.87, -2.4, -.45), (170, -90, 0), 1.10, LEG, "auk_3"), ("ReliefCut", "FtRelief", (-20.87, 0, -.45), (212, -90, 0), 1.10, LEG, "auk_4")]
  +[("DiamondHead", "FtTooth", (-20.87, -4.8+2.4*i, -2.48), FL, 1.32, (-.10, -.96, .22), f"auk_{i+2}") for i in range(5)]+cellar(-11.85, 1.36, 4.55, .92)+hull(
  ("TrimSaw", "FtSaw", (-1.0, -6.0, -.55), FL, 1.9, OUTL), ("HoldRacks", "FtRack", (6.08, -3.72, -1.75), (0, 0, 90), 1.5, (.55, -.80, .10)), ("DeepRacks", "FtDeep", (6.08, 3.72, -1.75), (0, 0, 90), 1.25, (.60, .75, .10)), ("DropTank", "FtTank", (9.2, 0, 2.67), FL, 1.8, UP), ("SpinMatch", "FtGyro", (-5.0, 0, "T"), FL, 1.5, UP),
  ("DeepEar", "FtEar", (18.1, 0, "T"), FL, 1.5, UP), ("FourPoint", "FtFour", (5.78, -2.13, .95), (0, 0, 90), 1.35, OUTL), ("ColdRunning", "FtCool", (17.05, -3.31, .9), FL, 1.4, OUTL)),
 "Tern": arm((-11.35, -2.42, -1.05), (-13.55, -2.7, -3.1), (-17.55, -2.33, -3.07), 1.4, -.04, (.50, 1.25), (.30, 1.35))+roof((-15.6, 0), 1.1, (-15.3, 0), .95, (-13.5, -.72), (-13.5, .72), 1.0)+cellar(-6.85, 1.70, .4, 1.0)+hull(
  ("TrimSaw", "FtSaw", (.35, -1.62, -1.12), FL, 1.3, OUTL), ("HoldRacks", "FtRack", (3.95, -1.84, -2.1), FL, 1.45, OUTL), ("DeepRacks", "FtDeep", (5.25, 1.84, -2.1), FR, 1.1, OUTR), ("DropTank", "FtTank", (5.95, 0, 2.02), FL, 1.35, UP), ("SpinMatch", "FtGyro", (-7.15, 0, 2.02), FL, 1.0, UP),
  ("DeepEar", "FtEar", (13.75, 0, "T"), FL, 1.2, UP), ("FourPoint", "FtFour", (-4.5, -1.6, .4), (0, 0, 90), 1.2, OUTL), ("ColdRunning", "FtCool", (13.75, -1.97, .05), FL, 1.0, OUTL)),
 "Pelican": arm((-11.45, -2.2, -1), (-13.05, -2.42, -2.95), (-16.25, -2.05, -3.05), 1.4, -.04, (.52, 1.15), (.30, 1.25))+roof((-12.9, 0), 1.1, (-12.6, 0), .95, (-10.65, -.75), (-10.65, .75), 1.0)+cellar(-6.72, 1.48, 4.12, .82)+hull(
  ("TrimSaw", "FtSaw", (-1.3, -2.88, -1.75), FL, 1.4, OUTL), ("HoldRacks", "FtRack", (3.2, -2.88, -1.78), FL, 1.5, OUTL), ("DeepRacks", "FtDeep", (4.2, 2.88, -1.78), FR, 1.25, OUTR), ("DropTank", "FtTank", (1.25, 0, 1.6), FL, 1.15, UP), ("SpinMatch", "FtGyro", (-1.15, 0, 1.6), FL, 1.1, UP),
  ("DeepEar", "FtEar", (14.75, 0, "T"), FL, 1.3, UP), ("FourPoint", "FtFour", (-8.35, "L", -2.2), (0, 0, 90), 1.2, OUTL), ("ColdRunning", "FtCool", (14.9, -2.27, .2), FL, 1.15, OUTL))}
FITS["Heron"].append(("PairedBeam", "FtPair", (-15.2, 2.0, -3.14), (0, 0, 0), 1.4, DOWN, "arm_grip_head"))  # her second beam leaves the grip arm
CATCH = {"Wren": ((-5.8, 2.7, -2.9), (-1.7, 1.85, -1.25), (-1.4, .6, -1.9)), "Heron": ((-7.5, 6.5, -3.8), (-3.0, 3.1, -1.7), (-2.6, 1.2, -2.4)), "Auk": ((1.9, 6.6, -3.0), (1.9, 6.2, .4), (1.9, 4.2, -.8)), "Tern": ((-8.0, 6.0, -3.3), (.9, 3.2, -1.5), (1.6, 1.0, -2.15)), "Pelican": ((-9.3, 6.4, -3.5), (-2.3, 4.2, -1.1), (-1.9, 1.8, -1.9))}
INL = ROOT/"Game/Source/Overburden/Fit.inl"; J = ROOT/"art/blender/fit_boats.json"; KEEP = json.loads(J.read_text()) if J.exists() else {}; PART = {}; LOOK = os.environ.get("ONLYPARTS", "").split(",") if os.environ.get("ONLYPARTS") else None
def tree(obs):
    vs, fs = [], []
    for o, m in obs: n = len(vs); vs += [m @ v.co for v in o.data.vertices]; fs += [[i+n for i in p.vertices] for p in o.data.polygons]
    return BVHTree.FromPolygons(vs, fs), vs
for b in BOATS:
    if ONLY and b not in ONLY: continue
    [bpy.data.objects.remove(o) for o in list(sc.objects) if o.type == "MESH" and not o.name.startswith("SM_Kp")]; info = json.loads((G_/f"{b.lower()}_parts.json").read_text()); hu = []; HOST = {}
    for n, q in info.items():
        f = G_/f"{n}.fbx"
        if not f.exists() or n.endswith(("bag_open", "bag_folded")) or "hoop" in n: continue
        old = set(sc.objects); bpy.ops.import_scene.fbx(filepath=str(f)); new = set(sc.objects)-old; g = n[len("SM_")+len(b)+1:]
        for o in new: o.location = V(q.get("pivot_m") or (0, 0, 0)); o["g"] = g; hu.append(o)
        HOST[g] = V(q.get("pivot_m") or (0, 0, 0))
        for m in {m for o in new for m in o.data.materials if m}:
            x = next(i for i in m.node_tree.nodes if i.type == "BSDF_PRINCIPLED"); k = m.name.split(".")[0].replace("M_", ""); k = k[5:] if k.startswith("wren_") and not (G_/f"{k}_color.png").exists() else k; f = next((c for c in (G_/f"{k}_color.png", G_/f"{b.lower()}_{k}_color.png") if c.exists()), None)
            if f: t = m.node_tree.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(str(f), check_existing=True); m.node_tree.links.new(t.outputs[0], x.inputs["Base Color"])
            else: x.inputs["Base Color"].default_value = dict(aluminium=(.6, .6, .58, 1), steel=(.42, .41, .39, 1), radiator=(.05, .05, .05, 1), window=(.02, .02, .03, 1)).get(k, (.06, .06, .06, 1))
    HOST.update({f"auk_{i}": HOST.get(n) for i, n in enumerate(("tanks", "beam", "wedge_0", "wedge_1", "wedge_2", "wedge_3", "wedge_4"))}); bpy.context.view_layer.update(); fixed = [(o, o.matrix_world.copy()) for o in hu if not o["g"].startswith(("arm_", "jaw", "clamp_"))]; skin, _ = tree(fixed); moving = [(o, o.matrix_world.copy()) for o in hu if o["g"].startswith("arm_cutter")]; out = []; put = []; tot = 0
    for u, part, at, turn, size, way, host in FITS[b]:
        lean = None
        if at[0] == "arm": at = V(at[1]).lerp(V(at[2]), at[3])
        elif any(isinstance(c, str) for c in at):
            i = next(i for i, c in enumerate(at) if isinstance(c, str)); far = {"T": 30, "B": -30, "L": -30, "R": 30}[at[i]]; p = [0 if j == i else at[j] for j in range(3)]; p[i] = far; d = [0, 0, 0]; d[i] = -math.copysign(1, far); hit = skin.ray_cast(V(p), V(d)); assert hit[0], (b, part, at); at = hit[0]; say(b, part, "lands at", [round(v, 2) for v in at], "facing", [round(v, 2) for v in hit[1]]); lean = Z.rotation_difference(hit[1]).to_matrix() if i == 2 and .8 < hit[1].z < .9999 else None  # stands square on a sloping roof
        if turn[0] == "along": x = (V(turn[1])-V(turn[2])).normalized(); z = x.cross(Y).normalized(); z = -z if z.z < 0 else z; q = frame(x, z.cross(x), z)
        else: q = Matrix.Rotation(math.radians(turn[2]), 3, "Z") @ Matrix.Rotation(math.radians(turn[1]), 3, "Y") @ Matrix.Rotation(math.radians(turn[0]), 3, "X")
        q = lean @ q if lean else q; w = q.to_quaternion(); at = V(at); out.append([ENUM.index(u), part, host, list(at-HOST[host]), [w.x, w.y, w.z, w.w], size, list(V(way).normalized())])
        if part not in PART: k = K(); D[part][0](k); PART[part] = k.done("SM_Kp"+part); PART[part].hide_render = PART[part].hide_viewport = True
        if LOOK and part[2:] not in LOOK: continue
        o = bpy.data.objects.new("fit", PART[part].data); sc.collection.objects.link(o); M = Matrix.Translation(at) @ q.to_4x4() @ Matrix.Diagonal((size, size, size, 1)); o.matrix_world = M; tot += tris(o); put.append((part, host, o, M, *tree([(o, M)])))
    KEEP[b] = out; J.write_text(json.dumps(KEEP).replace("]], [", "]],\n ["))
    A_ = CATCH[b]; bad = []
    for i, (p, h, o, M, t, vs) in enumerate(put):
        n = len({a for a, _ in t.overlap(skin)}); low = min(v.z for v in vs); lo = [round(min(v[a] for v in vs), 1) for a in range(3)]; hi = [round(max(v[a] for v in vs), 1) for a in range(3)]
        say(b, p, "box", lo, hi, "triangles in the hull", n, "of", len(o.data.polygons), "near", [q[0] for q in put[:i] if t.overlap(q[4])])
        dist = lambda c, d, v: (v-(c+(d-c)*max(0, min(1, (v-c).dot(d-c)/(d-c).length_squared)))).length; c0, c1, c2 = map(V, A_); m0 = min((v-c0).length for v in vs); m1 = min(dist(c1, c2, v) for v in vs)
        if not h.startswith("arm_") and (m0 < 2 or m1 < .4): say("  IN THE WAY OF THE CATCH", p, round(m0, 2), round(m1, 2))
    if moving:  # the cutter arm swings to port, up to 70 degrees from the shoulder
        piv = HOST["arm_cutter_upper"]; carried = [(o, M) for p, h, o, M, t, vs in put if h.startswith("arm_cutter")]; still = [(o, M) for p, h, o, M, t, vs in put if not h.startswith("arm_")]; st, _ = tree(still) if still else (None, 0); arms = [(o, m) for o, m in moving if o["g"] != "arm_cutter_base"]
        for a in range(0, 71, 10):
            S_ = Matrix.Translation(piv) @ Matrix.Rotation(math.radians(a), 4, "Z") @ Matrix.Translation(-piv); at_, _ = tree([(o, S_ @ m) for o, m in arms]); x = len(at_.overlap(st)) if st else 0; y = 0
            if carried: ct, _ = tree([(o, S_ @ m) for o, m in carried]); y = len(ct.overlap(skin)); x += len(ct.overlap(st)) if st else 0
            if x or y: say("  ARM at", a, "degrees: against bought parts", x, ", its own parts against the hull", y)
    say(b, len(out), "parts, triangles shown", tot)
    if os.environ.get("NOPIC"): continue
    P = [o.matrix_world @ V(c) for o in hu for c in o.bound_box]; lo, hi = [V([f(p[i] for p in P) for i in range(3)]) for f in (min, max)]; c = (lo+hi)/2; L = hi.x-lo.x
    if not sc.camera: sc.camera = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(sc.camera); sc.camera.data.lens = 60; sc.camera.data.clip_end = 500
    sc.render.resolution_x, sc.render.resolution_y = 1920, 1080; sc.cycles.samples = 24; sc.cycles.use_denoising = True; next(n for n in sc.world.node_tree.nodes if n.type == "BACKGROUND").inputs[1].default_value = .12; PIC.mkdir(parents=True, exist_ok=True)
    for i, (d, off, z) in enumerate((((-.62, -1, .30), (0, 0, 0), 1.35), ((-1, -.55, .22), (-L*.33, 0, 0), .72), ((.8, 1, .35), (0, 0, 0), 1.35), ((-.2, -1, .12), (L*.12, 0, 0), .72))):
        if str(i) not in os.environ.get("VIEWS", "0123"): continue
        at = c+V(off); d = V(d).normalized(); sc.camera.location = at+d*L*z; sc.camera.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler(); sc.render.filepath = str(PIC/f"{b}_{i}.png"); bpy.ops.render.render(write_still=True)
if all(b in KEEP for b in BOATS):
    f3 = lambda v: f"{v:.5g}" if abs(v) > 1e-6 else "0"; L_ = ["// Written by art/blender/fit.py: change it there. {boat, unlock, what it hangs from (a part of the boat, or auk_0, auk_1: tanks and beam, then the wedges), mesh, place in centimetres and turn in that part's own space, size, the clear side}", "static const FFitted OnBoats[] = {"]
    for i, b in enumerate(BOATS):
        for u, p, h, a, q, s, w in KEEP[b]: L_.append(f'\t{{{i}, {u}, TEXT("{h}"), TEXT("{p}"), '+", ".join(f3(v) for v in (a[0]*100, -a[1]*100, a[2]*100, -q[0], q[1], -q[2], q[3], s, w[0], -w[1], w[2]))+"},")
    n = INL.with_suffix(".n"); n.write_text("\n".join(L_+["};"])+"\n"); os.replace(n, INL); say("wrote", INL)
