"""The man on the 1903 Flyer: Epic's mannequin posed prone, a wool suit simulated over it as cloth, a head shaped over the blank one. Writes assets/src/pilot.npz, which film.py bolts to the Flyer.
blender -b --factory-startup -P art/blender/pilot.py -- [preview.png]"""
import bpy, bmesh, sys, pathlib, math, numpy as np
from mathutils import Vector as V, Matrix, Quaternion
from mathutils.kdtree import KDTree
from mathutils import noise
ROOT = pathlib.Path(__file__).resolve().parents[2]; bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=str(ROOT/"assets/src/mannequin.fbx")); sc = bpy.context.scene; vl = bpy.context.view_layer
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); body = next(o for o in bpy.data.objects if o.type == "MESH"); SEAT = V((-.30, .38, .195))
rest = {b.name: arm.matrix_world @ b.head_local for b in arm.data.bones}; restm = {b.name: arm.matrix_world @ b.matrix_local for b in arm.data.bones}
# stand him on his face: head towards +X, chest down
lay = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))); hip = lay @ rest["pelvis"]; W = Matrix.Translation(SEAT-hip) @ lay; root = arm
while root.parent: root = root.parent
root.matrix_world = W @ root.matrix_world; vl.update()
def turn(name, rv, to, roll=None):  # swing a bone so the direction that was rv at rest now points along `to`
    pb = arm.pose.bones[name]; M = arm.matrix_world @ pb.matrix; now = (M.to_3x3().normalized() @ (restm[name].to_3x3().normalized().inverted() @ V(rv))).normalized(); q = now.rotation_difference(V(to).normalized()); h = M.translation.copy(); N = Matrix.Translation(h) @ q.to_matrix().to_4x4() @ Matrix.Translation(-h) @ M; pb.matrix = arm.matrix_world.inverted() @ N; vl.update()
def aim(name, child, to): turn(name, rest[child]-rest[name], to)
aim("spine_01", "spine_02", (1, 0, .10)); aim("spine_02", "spine_03", (1, 0, .30)); aim("spine_03", "neck_01", (1, 0, .36)); aim("neck_01", "head", (.80, .02, .62)); turn("head", (0, 0, 1), (.36, .03, .93))
for s, t in (("l", 1), ("r", -1)):
    aim("clavicle_"+s, "upperarm_"+s, (.42, t*.92, -.18)); aim("upperarm_"+s, "lowerarm_"+s, (.74, t*.40, -.50)); aim("lowerarm_"+s, "hand_"+s, (.90, -t*.36, .36)); turn("hand_"+s, rest["middle_01_"+s]-rest["hand_"+s], (.96, -t*.12, .02))
    for f in ("index", "middle", "ring", "pinky"): aim(f"{f}_01_{s}", f"{f}_02_{s}", (.62, -t*.05, -.70)); aim(f"{f}_02_{s}", f"{f}_03_{s}", (-.45, 0, -.90)); turn(f"{f}_03_{s}", rest[f"{f}_03_{s}"]-rest[f"{f}_02_{s}"], (-.95, 0, .1))
    aim("thigh_"+s, "calf_"+s, (-1, t*.075, -.075 if t > 0 else -.05)); aim("calf_"+s, "foot_"+s, (-1, t*.01, .09 if t > 0 else .05)); aim("foot_"+s, "ball_"+s, (-.90, t*.10, -.40)); 
J = {b.name: (arm.matrix_world @ b.matrix).translation.copy() for b in arm.pose.bones}
dg = bpy.context.evaluated_depsgraph_get(); ev = body.evaluated_get(dg); me = bpy.data.meshes.new_from_object(ev); me.transform(body.matrix_world); names = [g.name for g in body.vertex_groups]
lab = [names[max(v.groups, key=lambda g: g.weight).group] if v.groups else "pelvis" for v in body.data.vertices]; kd = KDTree(len(me.vertices)); [kd.insert(v.co, i) for i, v in enumerate(me.vertices)]; kd.balance()
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
def obj(me, n): o = bpy.data.objects.new(n, me); sc.collection.objects.link(o); vl.objects.active = o; [q.select_set(q == o) for q in bpy.data.objects]; return o
def apply(o, kind, **k):
    m = o.modifiers.new("m", kind); [setattr(m, a, b) for a, b in k.items()]; vl.objects.active = o; bpy.ops.object.modifier_apply(modifier=m.name)
me.materials.clear(); fine = obj(me.copy(), "fine"); skin = obj(me, "body")
for o, q in ((fine, .006), (skin, .0155)): apply(o, "REMESH", mode="VOXEL", voxel_size=q, use_smooth_shade=True); apply(o, "SMOOTH", factor=.5, iterations=3)
def part(q):
    n = lab[kd.find(q)[1]]
    if n.startswith(("hand", "thumb", "index", "middle", "ring", "pinky")): return "hand"
    if n.startswith(("foot", "ball")): return "foot"
    if n.startswith(("thigh", "calf", "pelvis")): return "leg"
    if n.startswith(("head", "neck")): return "head"
    return "torso"
PP = {o.name: [part(v.co) for v in o.data.vertices] for o in (fine, skin)}
for o in (fine, skin):  # a slighter man than the mannequin
    b = bmesh.new(); b.from_mesh(o.data); b.normal_update(); b.verts.ensure_lookup_table(); thin = dict(torso=.017, leg=.013, head=.004, hand=.0015, foot=.004); mv = [(v, v.normal*-thin[PP[o.name][v.index]]) for v in b.verts]; [setattr(v, "co", v.co+d) for v, d in mv]; b.to_mesh(o.data); b.free(); apply(o, "SMOOTH", factor=.5, iterations=3 if o is skin else 2)
print("LOG body", len(skin.data.vertices), len(fine.data.vertices), flush=True)
def cut(keep, name, src=None):  # the chosen faces of the smoothed body as an object of their own
    src = src or fine; P = PP[src.name]; b = bmesh.new(); b.from_mesh(src.data); b.verts.ensure_lookup_table(); bmesh.ops.delete(b, geom=[v for v in b.verts if not keep(v, P[v.index])], context="VERTS"); m = bpy.data.meshes.new(name); b.to_mesh(m); b.free(); return obj(m, name)
def along(a, b, p): d = J[b]-J[a]; return (p-J[a]).dot(d)/d.length_squared
def garment(name, keep, puff, grow, pin, frames, extra=()):
    o = cut(keep, name, skin); b = bmesh.new(); b.from_mesh(o.data); b.normal_update(); [setattr(v, "co", v.co+v.normal*puff(v.co)) for v in list(b.verts)]
    big = max(bmesh_islands(b), key=len); bmesh.ops.delete(b, geom=[v for v in b.verts if v not in big], context="VERTS"); b.to_mesh(o.data); b.free(); apply(o, "SMOOTH", factor=.5, iterations=6)
    g = o.vertex_groups.new(name="pin"); [g.add([v.index], pin(v.co), "REPLACE") for v in o.data.vertices if pin(v.co) > 0]
    c = o.modifiers.new("cloth", "CLOTH"); s = c.settings; s.quality = 5; s.mass = .35; s.tension_stiffness = s.compression_stiffness = 18; s.shear_stiffness = 6; s.bending_stiffness = .9; s.tension_damping = s.compression_damping = 8; s.air_damping = 3; s.shrink_min = -grow; s.vertex_group_mass = "pin"; s.pin_stiffness = 1; q = c.collision_settings; q.distance_min = .004; q.use_self_collision = False; q.self_distance_min = .004; q.collision_quality = 2; c.point_cache.frame_end = frames
    sc.frame_start = 1; sc.frame_end = frames; [sc.frame_set(f) for f in range(1, frames+1)]; dg = bpy.context.evaluated_depsgraph_get(); m = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); bpy.data.objects.remove(o); o = obj(m, name); print("LOG cloth", name, len(m.vertices), flush=True); return o
def bmesh_islands(b):
    seen, out = set(), []
    for v in b.verts:
        if v in seen: continue
        st, isl = [v], set()
        while st:
            x = st.pop()
            if x in isl: continue
            isl.add(x); st += [e.other_vert(x) for e in x.link_edges if e.other_vert(x) not in isl]
        seen |= isl; out.append(isl)
    return out
skin.modifiers.new("c", "COLLISION"); skin.collision.thickness_outer = .004; skin.collision.cloth_friction = 12
bpy.ops.mesh.primitive_plane_add(size=6, location=(0, .38, .075)); floor = bpy.context.object; floor.modifiers.new("c", "COLLISION"); floor.collision.thickness_outer = .004
hem = V(J["pelvis"])
def trouser(v, p): return p == "leg" and v.co.x < J["pelvis"].x+.10 or p == "torso" and v.co.x < J["pelvis"].x+.12 or p == "foot" and min((v.co-J["foot_"+s]).length for s in "lr") < .075
def jacket(v, p): return (p == "torso" and v.co.x > J["pelvis"].x-.10) or (p == "leg" and v.co.x > J["pelvis"].x-.10) or (p == "head" and (v.co-J["neck_01"]).dot((J["head"]-J["neck_01"]).normalized()) < .035 and v.co.x < J["head"].x+.02)
tr = garment("trousers", trouser, lambda c: .009+.030*max(0, min(1, (J["pelvis"].x-.30-c.x)/.35)), .030, lambda c: 1. if c.x > J["pelvis"].x+.07 else 0., 34)
apply(tr, "COLLISION") if False else None
ja = garment("jacket", jacket, lambda c: .013+.010*max(0, min(1, (J["spine_02"].x-c.x)/.2)), .030, lambda c: 1. if (c-J["neck_01"]).length < .085 or min((c-J["hand_"+s]).length for s in "lr") < .048 else 0., 34)
for o, th in ((tr, .004), (ja, .006)): apply(o, "SMOOTH", factor=.4, iterations=1); apply(o, "SOLIDIFY", thickness=th, offset=-1); apply(o, "SUBSURF", levels=1)
# hands and neck stay skin. Shoes: the feet with a sole, a heel and a stiffer shape
hands = cut(lambda v, p: p == "hand" or (p == "torso" and min((v.co-J["hand_"+s]).length for s in "lr") < .09), "skin"); shoes = []
for s in "lr":
    f, ba = J["foot_"+s], J["ball_"+s]; d = (ba-f).normalized(); down = (d.cross(V((0, 1, 0)))).normalized(); down = down if down.x < 0 else -down
    o = cut(lambda v, p: (p == "foot" or p == "leg") and (v.co-f).dot((f-J["calf_"+s]).normalized()) > -.045 and (v.co-f).length < .26 and (v.co.y-.38)*(1 if s == "l" else -1) > 0, "dark"); b = bmesh.new(); b.from_mesh(o.data); b.normal_update(); [setattr(v, "co", v.co+v.normal*.008) for v in list(b.verts)]; b.to_mesh(o.data); b.free(); apply(o, "SMOOTH", factor=.5, iterations=5); shoes.append(o)
    c = np.array([v.co for v in o.data.vertices]); a = c @ np.array(d); h = c @ np.array(down); lo = np.percentile(h, 99.6); m = bmesh.new(); ring = []
    side = d.cross(down).normalized(); w = c @ np.array(side); mid = (w.max()+w.min())/2
    for i in range(29):  # sole outline follows the shoe
        u = i/28; q = a.min()+(a.max()+.008-a.min())*u; near = np.abs(a-q) < .016; hw = (np.ptp(w[near])/2 if near.any() else .02)+.004; hw *= min(1, math.sqrt(max(0, 1-max(0, (u-.86)/.14)**2))+.15); cc = (w[near].max()+w[near].min())/2 if near.any() else mid; ring.append((q, cc, hw))
    for z0, z1, u0, u1 in ((lo-.006, lo+.006, 0, 1), (lo+.006, lo+.026, 0, .27)):
        rs = [r for i, r in enumerate(ring) if u0 <= i/28 <= u1]; pts = [(q, cc+hw) for q, cc, hw in rs]+[(q, cc-hw) for q, cc, hw in rs[::-1]]; lo_ = [m.verts.new(d*q+side*y+down*z0) for q, y in pts]; hi_ = [m.verts.new(d*q+side*y+down*z1) for q, y in pts]; n = len(pts); m.faces.new(hi_); m.faces.new(lo_[::-1]); [m.faces.new((lo_[i], lo_[(i+1) % n], hi_[(i+1) % n], hi_[i])) for i in range(n)]
    bmesh.ops.recalc_face_normals(m, faces=m.faces); q = bpy.data.meshes.new("dark"); m.to_mesh(q); m.free(); shoes.append(obj(q, "dark"))
# the head: brow, nose, jaw, ears and moustache pressed onto the blank one, then a flat cap
hd = J["head"]; fx = V((.93, .03, -.36)).normalized(); up = V((.36, .03, .93)).normalized(); sd = up.cross(fx).normalized(); at = lambda f, s, u: hd+fx*f+sd*s+up*u
head = cut(lambda v, p: p == "head" or (p == "torso" and (v.co-J["neck_01"]).length < .095), "head"); b = bmesh.new(); b.from_mesh(head.data); bmesh.ops.holes_fill(b, edges=[e for e in b.edges if e.is_boundary], sides=0); bmesh.ops.triangulate(b, faces=[f for f in b.faces if len(f.verts) > 4]); b.to_mesh(head.data); b.free(); hc = np.array([v.co for v in head.data.vertices]); print("LOG hands", J["hand_l"], J["middle_01_l"], J["middle_03_l"]); print("LOG head", [(round((hc-np.array(hd)) @ np.array(k) @ np.ones(1) if False else float(((hc-np.array(hd)) @ np.array(k)).min()), 3), round(float(((hc-np.array(hd)) @ np.array(k)).max()), 3)) for k in (fx, sd, up)])
F = float(((hc-np.array(hd)) @ np.array(fx)).max()); H = float(((hc-np.array(hd)) @ np.array(up)).max()); S_ = float(((hc-np.array(hd)) @ np.array(sd)).max())
def blob(c, r, sq=(1, 1, 1)):
    M = Matrix((fx, sd, up)).transposed().to_4x4(); bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=14, radius=1); o = bpy.context.object; o.data.transform(Matrix.Translation(c) @ M @ Matrix.Diagonal((r*sq[0], r*sq[1], r*sq[2], 1))); return o
L_ = [head, blob(at(F-.012, 0, .062), .017, (1.25, .62, 1.55)), blob(at(F+.004, 0, .046), .0125, (1.1, 1.0, .85)), blob(at(F-.018, 0, .098), .040, (.55, 1.25, .28)), blob(at(F-.030, 0, -.012), .030, (.95, .95, .75)), blob(at(F-.010, 0, .020), .020, (.6, 1.15, .45))]+[blob(at(-.012, t*(S_+.002), .058), .030, (.55, .22, 1.0)) for t in (-1, 1)]+[blob(at(F-.030, t*.034, .062), .024, (.7, .8, .7)) for t in (-1, 1)]+[blob(at(F-.040, t*.030, .012), .034, (.8, .6, .9)) for t in (-1, 1)]
[q.select_set(False) for q in bpy.data.objects]; [q.select_set(True) for q in L_]; vl.objects.active = head; bpy.ops.object.join(); apply(head, "REMESH", mode="VOXEL", voxel_size=.0038, use_smooth_shade=True)
b = bmesh.new(); b.from_mesh(head.data)
for v in b.verts:  # eye sockets
    for t in (-1, 1):
        g = math.exp(-((v.co-at(F-.012, t*.031, .076)).length/.013)**2); v.co -= fx*.009*g
b.to_mesh(head.data); b.free(); apply(head, "SMOOTH", factor=.5, iterations=4); head.name = "skin2"
stache = [blob(at(F+.001, t*.016, .030), .017, (.42, 1.15, .36)) for t in (-1, 1)]; hair = blob(at(-.014, 0, .078), 1, (.094, S_+.006, .085)); [setattr(q, "name", "hair") for q in stache+[hair]]
b = bmesh.new(); b.from_mesh(hair.data); bmesh.ops.delete(b, geom=[v for v in b.verts if (v.co-hd).dot(fx) > .035 or (v.co-hd).dot(up) < .035], context="VERTS"); b.to_mesh(hair.data); b.free()
cap = bmesh.new(); k = 48; rows = []
for u, r, ff in ((.098, 1.0, 0), (.112, 1.03, 0), (.130, 1.10, .006), (.148, 1.13, .010), (.164, 1.06, .010), (.176, .82, .004), (.182, .45, 0), (.183, .12, 0)):
    rows.append([cap.verts.new(at(math.cos(a)*(F*.55+.036)*r+F*.18+ff+.004*noise.noise(V((math.cos(a)*3, math.sin(a)*3, u*40))), math.sin(a)*(S_+.012)*r, u-.030*max(0, math.cos(a))**1.5*(r > 1.05)+.005*noise.noise(V((math.cos(a)*2.2, math.sin(a)*2.2, u*25+4))))) for a in [j*math.tau/k for j in range(k)]])
for a, c in zip(rows, rows[1:]): [cap.faces.new((a[j], a[(j+1) % k], c[(j+1) % k], c[j])) for j in range(k)]
cap.faces.new(rows[-1]); cap.faces.new(rows[0][::-1]); m = bpy.data.meshes.new("cap"); cap.to_mesh(m); cap.free(); capo = obj(m, "suit"); apply(capo, "SUBSURF", levels=1)
pk = bmesh.new(); A = []
for j in range(17):  # the peak
    a = -.86+1.72*j/16; e = (F*.55+.036)*1.0; A.append([pk.verts.new(at(math.cos(a)*(e+x)+F*.18, math.sin(a)*(S_+.004+x*.35), .096-.50*x-.010*(1-math.cos(a)))) for x in (-.010, .018, .034, .046*math.cos(a*.9)+.004)])
for p, q in zip(A, A[1:]): [pk.faces.new((p[i], q[i], q[i+1], p[i+1])) for i in range(3)]
m = bpy.data.meshes.new("peak"); pk.to_mesh(m); pk.free(); peak = obj(m, "suit"); apply(peak, "SOLIDIFY", thickness=.004); apply(peak, "SUBSURF", levels=1)
# stiff white collar and cuffs
nk = J["neck_01"]; nd = (J["head"]-nk).normalized(); r_ = [((V(c)-nk)-nd*(V(c)-nk).dot(nd)).length for c in hc if abs((V(c)-nk).dot(nd)-.055) < .008]; r_ = float(np.mean(r_))*1.02 if r_ else .06; bands = []
def band(c, d, r, h, n=40, sq=1.):
    b = bmesh.new(); q = d.to_track_quat("Z", "Y"); R = [[b.verts.new(c+d*z+q @ V((math.cos(a)*r*g, math.sin(a)*r*g*sq, 0))) for a in [j*math.tau/n for j in range(n)]] for z, g in ((-h/2, 1.0), (h/2, .985))]; [b.faces.new((R[0][j], R[0][(j+1) % n], R[1][(j+1) % n], R[1][j])) for j in range(n)]; m = bpy.data.meshes.new("shirt"); b.to_mesh(m); b.free(); o = obj(m, "shirt"); apply(o, "SOLIDIFY", thickness=.003, offset=1); return o
coll = []  # the coat's own collar, turned down over the shoulders
b = bmesh.new(); q = nd.to_track_quat("Z", "Y"); R_ = [[b.verts.new(nk+nd*(z+.004*noise.noise(V((j*.4, z*30, 0))))+q @ V((math.cos(j*math.tau/40)*g, math.sin(j*math.tau/40)*g, 0))) for j in range(40)] for z, g in ((.030, r_+.013), (.046, r_+.012), (.050, r_+.017), (.036, r_+.026), (.008, r_+.040))]
for a, c in zip(R_, R_[1:]): [b.faces.new((a[j], a[(j+1) % 40], c[(j+1) % 40], c[j])) for j in range(40)]
m = bpy.data.meshes.new("suit"); b.to_mesh(m); b.free(); o = obj(m, "suit"); apply(o, "SOLIDIFY", thickness=.004); apply(o, "SUBSURF", levels=1)
bands.append(band(nk+nd*.050, nd, r_+.004, .042)); [bands.append(band(J["hand_"+s]-(J["hand_"+s]-J["lowerarm_"+s]).normalized()*.018, (J["hand_"+s]-J["lowerarm_"+s]).normalized(), .032, .030)) for s in "lr"]
for o in (skin, fine, floor): bpy.data.objects.remove(o)
MATN = dict(trousers="suit", jacket="suit", head="skin", skin="skin", skin2="skin", dark="dark", suit="suit", hair="hair", shirt="shirt"); VS, FS, MS, n0 = [], [], [], 0; mats = ["suit", "skin", "dark", "hair", "shirt"]
budget = dict(jacket=.6, trousers=.6)
for o in [q for q in bpy.data.objects if q.type == "MESH"]:
    k = o.name.split(".")[0]; r = budget.get(k, 1); r < 1 and apply(o, "DECIMATE", ratio=r); apply(o, "TRIANGULATE"); me = o.data; VS.append(np.array([v.co for v in me.vertices])); FS.append(np.array([p.vertices[:] for p in me.polygons])+n0); MS.append(np.full(len(me.polygons), mats.index(MATN[k]))); n0 += len(me.vertices); print("LOG", o.name, len(me.polygons))
np.savez_compressed(ROOT/"assets/src/pilot.npz", v=np.concatenate(VS).astype("f4"), f=np.concatenate(FS).astype("i4"), m=np.concatenate(MS).astype("i1"), names=mats)
A_ = sys.argv[sys.argv.index("--")+1:]
if A_:
    COL = dict(suit=(.05, .05, .055), skin=(.45, .27, .18), dark=(.015, .013, .012), hair=(.05, .03, .02), shirt=(.75, .73, .68))
    for o in bpy.data.objects:
        if o.type != "MESH": continue
        n = MATN[o.name.split(".")[0]]; m = bpy.data.materials.get(n) or bpy.data.materials.new(n); m.use_nodes = True; q = next(x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED"); q.inputs["Base Color"].default_value = (*COL[n], 1); q.inputs["Roughness"].default_value = .8; o.data.materials.clear(); o.data.materials.append(m); o.data.polygons.foreach_set("use_smooth", [n != "x"]*len(o.data.polygons))
    bpy.ops.mesh.primitive_plane_add(size=4, location=(0, .38, .075)); s = bpy.data.objects.new("s", bpy.data.lights.new("s", "SUN")); s.data.energy = 4; s.data.angle = .05; s.rotation_euler = (.7, .3, .4); sc.collection.objects.link(s); sc.world = bpy.data.worlds.new("w"); sc.world.use_nodes = True; next(x for x in sc.world.node_tree.nodes if x.type == "BACKGROUND").inputs[0].default_value = (.4, .45, .5, 1)
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam; sc.render.engine = "CYCLES"; sc.cycles.samples = 24; sc.render.resolution_x, sc.render.resolution_y = 1100, 620; sc.view_settings.view_transform = "AgX"
    try: p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "METAL"; p.get_devices(); [setattr(d, "use", True) for d in p.devices]; sc.cycles.device = "GPU"
    except Exception as e: print(e)
    for i, (c, l, f) in enumerate((((-2.4, 2.2, 1.0), (-.25, .38, .2), 50), ((1.9, 1.6, .7), (.3, .38, .25), 70), ((.95, .95, .50), (.45, .38, .32), 60), ((.95, 1.5, .55), (.50, .52, .12), 75))): cam.location = c; cam.rotation_euler = (V(l)-V(c)).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = f; sc.render.filepath = f"{A_[0]}_{i}.png"; bpy.ops.render.render(write_still=True)
