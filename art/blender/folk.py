"""The people of the crater city who stand near enough to be looked at: Epic's mannequin posed, thinned and dressed in cloth that is simulated over the pose. Writes assets/src/folk.npz, which film.py puts in the street.
blender -b --factory-startup -P art/blender/folk.py -- [preview prefix|-] [only,names]"""
import bpy, bmesh, sys, pathlib, math, numpy as np
from mathutils import Vector as V, Matrix, Quaternion
from mathutils.kdtree import KDTree
from mathutils import noise
ROOT = pathlib.Path(__file__).resolve().parents[2]; A_ = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []; ONLY = A_[1].split(",") if len(A_) > 1 else None
MATS = ["coat", "trouser", "skin", "shoe", "hair", "scarf", "shirt", "nail", "thread"]
# every pose is given as directions for the bones. They face -Y and stand on z = 0; +X is their left
POSES = dict(
    stair=dict(spine=((0, -.03, 1), (.02, -.05, 1), (.02, .02, 1)), neck=(0, -.10, 1), head=(.03, .16, .98), l=dict(arm=(.55, -.55, -.62), fore=(.10, -.93, .26), hand=(.02, -.98, -.04), palm=1, curl=.12), r=dict(arm=(-.30, -.10, -1), fore=(-.42, -.62, -.42), hand=(-.18, -.88, -.30), palm=0, curl=.30), legs=dict(l=((.03, -.80, -.72), (.0, .12, -1)), r=((-.05, .06, -1), (-.02, .10, -1))), coat="long", hair="bun"),
    pegs=dict(spine=((.02, -.02, 1), (.04, -.04, 1), (.03, .0, 1)), neck=(.0, -.08, 1), head=(.03, .10, .98), l=dict(arm=(.30, -.72, .42), fore=(-.10, -.38, .92), hand=(-.06, -.40, .90), palm=0, curl=.30), r=dict(arm=(-.16, .06, -1), fore=(-.06, -.34, -.94), hand=(.02, -.30, -.95), palm=0, curl=.30), legs=dict(l=((.05, -.10, -1), (0, .08, -1)), r=((-.05, .08, -1), (0, .14, -1))), coat="skirt", hair="bun"))
OUT = {}
def obj(me, n): o = bpy.data.objects.new(n, me); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.objects.active = o; [q.select_set(q == o) for q in bpy.data.objects]; return o
def apply(o, kind, **k):
    m = o.modifiers.new("m", kind); [setattr(m, a, b) for a, b in k.items()]; bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier=m.name)
def islands(b):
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
def lathe(rows, n, loop=64):  # rows: functions of the angle giving points
    b = bmesh.new(); R = [[b.verts.new(r(j*math.tau/loop)) for j in range(loop)] for r in rows]; [b.faces.new((a[j], a[(j+1) % loop], c[(j+1) % loop], c[j])) for a, c in zip(R, R[1:]) for j in range(loop)]; m = bpy.data.meshes.new(n); b.to_mesh(m); b.free(); return obj(m, n)
ss = lambda x, a, b: (lambda t: t*t*(3-2*t))(max(0, min(1, (x-a)/(b-a)))); nz_ = lambda p, f, k=0.: noise.noise(V(p)*f+V((k, k*1.7, -k)))
def armline(J): S, E, W = J["upperarm_l"], J["lowerarm_l"], J["hand_l"]; return S, E, W, (E-S).normalized(), (W-E).normalized()
def sleeve(o, J):  # the left sleeve is the one the lens stands beside: heavy cloth folds away from the crook of the elbow, and sags over the band it is gathered into
    apply(o, "SUBSURF", levels=2); S, E, W, u, f = armline(J); i = ((S-E).normalized()+f).normalized(); k = u.cross(f).normalized(); t = k.cross(i); t = t if t.dot(f) > 0 else -t; C = E+i*.040; e1 = f.cross(V((0, 0, 1))).normalized(); e2 = f.cross(e1); lf = (W-E).length
    b = bmesh.new(); b.from_mesh(o.data); b.normal_update(); mv = []
    for v in b.verts:
        p = v.co; x = (W-p).dot(f); r = p-W+f*x; on = ss((p-S).dot(u), .02, .12) if (p-E).dot(f) < 0 else 1.
        if on <= 0 or (p-E).length > .45 or r.length > .16 and x < lf*.8: continue
        a, c = (p-C).dot(-i), (p-C).dot(t); q = math.hypot(a, c); side = 1 if (p-E).dot(k) > 0 else -1; n = nz_(p, 14, side*3.); ph = math.atan2(c, max(a, .004))*5.2+n*1.7+side*.8+q*9; w = .5+.5*math.sin(ph+.7*math.sin(ph)); d = (w**1.5-.42)*.0165*ss(q, .008, .045)*math.exp(-(q/.105)**2)*(.75+.7*nz_(p, 9, 5))
        along = (p-E).dot(f if (p-E).dot(f) > 0 else u); th = math.atan2(r.dot(e2), r.dot(e1)); ph = along*62+th*1.5+3.2*nz_(p, 8, 2); w = .5+.5*math.sin(ph); d += (w**2-.38)*.0052*ss(abs(along), .05, .12)*ss(nz_(p, 7, 9), -.25, .25)*on; d += nz_(p, 30, 4)*.0014
        if x < .20 and r.length < .11:
            th = math.atan2(r.dot(e2), r.dot(e1)); g = ss(x, .050, .060); d *= ss(x, .060, .11); d += g*(.0125*math.exp(-((x-.080)/.022)**2)*(1+.45*math.sin(th+.6)+.5*nz_(p, 22, 1))); ph = (x-.05)/.023*math.tau*.8+1.6*math.sin(th+1)+2.4*nz_(p, 16, 6); d += g*((.5+.5*math.sin(ph))**1.4-.4)*.0072*math.exp(-max(0, x-.075)/.060); d += g*math.sin(th*17+3*nz_(p, 20, 8))*.0026*math.exp(-(x-.055)/.016)*ss(x, .052, .058); mv.append((v, r.normalized()*d if r.length > .001 else v.normal*d))
        else: mv.append((v, v.normal*d))
    for v, d in mv: v.co += d
    b.to_mesh(o.data); b.free()
def palmframe(J): H = J["hand_l"]; ax = J["middle_01_l"]-H; L = ax.length; ax = ax/L; ac = J["index_01_l"]-J["pinky_01_l"]; ac -= ax*ac.dot(ax); wd = ac.length/2; ac.normalize(); pal = ac.cross(ax); pal = pal if pal.z > 0 else -pal; return H, L, ax, ac, wd, pal
DIG = ("thumb", "index", "middle", "ring", "pinky")
def palm(o, J):  # the hand held out: the lines of a palm, the creases at the joints, and no trace of the figure's facets
    H, L, ax, ac, wd, pal = palmframe(J); g = o.vertex_groups.new(name="palm"); [g.add([v.index], max(.0, ss((v.co-H).dot(pal), -.012, .002)*ss(L*1.02-(v.co-H).dot(ax), 0, .02)), "REPLACE") for v in o.data.vertices if (v.co-H).length < .2]
    low = np.array([v.co for v in o.data.vertices]); apply(o, "SMOOTH", factor=.5, iterations=26, vertex_group="palm"); apply(o, "SUBSURF", levels=2)
    LN = [((.97, .62), (.80, .42), (.60, .22), (.38, .10), (.16, .12), (.02, .20)), ((.95, .60), (.82, .25), (.66, -.20), (.50, -.62)), ((1.06, .22), (.92, -.05), (.84, -.45), (.84, -.92)), ((-.02, .75), (-.05, 0), (-.02, -.7)), ((-.10, .7), (-.13, 0), (-.09, -.7)), ((.62, .05), (.40, -.12), (.2, -.10))]; seg = []
    for q, l in enumerate(LN):
        P = [V((a, c)) for a, c in l]; cr = [(P[0] if j == 0 else P[j-1], P[j], P[j+1], P[min(j+2, len(P)-1)]) for j in range(len(P)-1)]; pts = [.5*((2*B)+(C-A)*t+(2*A-5*B+4*C-D)*t*t+(3*B-A-3*C+D)*t**3) for A, B, C, D in cr for t in np.linspace(0, 1, 9)[:-1]]+[P[-1]]; seg += [(a.x*L, a.y*wd, 1. if q < 3 else .6) for a in pts for _ in (0,)]
    S_ = np.array(seg); dense = []
    for a, c in zip(seg, seg[1:]):
        if math.hypot(a[0]-c[0], a[1]-c[1]) < .02: dense += [(a[0]+(c[0]-a[0])*t, a[1]+(c[1]-a[1])*t, a[2]) for t in np.linspace(0, 1, 8)]
    S_ = np.array(dense); b = bmesh.new(); b.from_mesh(o.data); b.normal_update(); mv = []
    for v in b.verts:
        p = v.co-H
        if p.length > .26 or p.dot(ax) < -.06: continue
        up = v.normal.dot(pal); d = nz_(v.co, 260, 1)*.00008+nz_(v.co, 45, 3)*.00022
        if up > .1 and p.dot(ax) < L*1.12: w = np.hypot(S_[:, 0]-p.dot(ax)+.0016*nz_(v.co, 70, 2), S_[:, 1]-p.dot(ac)); j = int(w.argmin()); q = float(w[j]); d -= S_[j, 2]*ss(up, .1, .5)*(.0008*math.exp(-(q/.0009)**2)+.0008*math.exp(-(q/.0046)**2))
        for f in DIG:
            for m in (2, 3):
                c = J[f"{f}_0{m}_l"]; r = v.co-c
                if r.length < .024: a = (c-J[f"{f}_0{m-1}_l"]).normalized(); x = r.dot(a)+.0008*nz_(v.co, 120, m); d -= (.00042 if up > 0 else .00026)*ss(nz_(v.co, 55, m), -.35, .1)*(math.exp(-(x/.0008)**2)+.45*math.exp(-((x-.0033)/.0007)**2))+.00022*math.exp(-(x/.005)**2)
        mv.append((v, v.normal*d))
    for v, d in mv: v.co += d
    for f in DIG:  # fingertips are round, and have flesh on them
        c = J[f+"_03_l"]; a = (c-J[f+"_02_l"]).normalized(); R = .0098 if f == "thumb" else .0066 if f == "pinky" else .0076; q = [v for v in b.verts if (v.co-c).length < .05 and ((v.co-c)-a*(v.co-c).dot(a)).length < .013 and (v.co-c).dot(a) > 0]
        if not q: continue
        tip = max((v.co-c).dot(a) for v in q); far = [v for v in q if (v.co-c).dot(a) > tip-R*.9]; m = sum((v.co for v in far), V())/len(far); m = c+a*(tip-R*1.05)+((m-c)-a*(m-c).dot(a))
        for v in q:
            e = v.co-m; x = e.dot(a); y = e-a*x
            if x > -R*1.2: g = R*math.sqrt(max(0, 1-(max(0, x)/(R*1.05))**2)); w = ss(x, -R*1.2, -R*.2); v.co = v.co.lerp(m+a*x+(y.normalized()*g if y.length > 1e-5 else V()), .85*w)
    bmesh.ops.smooth_vert(b, verts=[v for v in b.verts if min((v.co-J[f+"_03_l"]).length for f in DIG) < .035], factor=.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    b.to_mesh(o.data); b.free()
def trim(coat, hands, J):  # what a tailor adds: a rib-knit band, the seam down the arm with its stitches, and the nails nobody did for him
    from mathutils.bvhtree import BVHTree
    out = []; S, E, W, u, f = armline(J); q = f.to_track_quat("Z", "Y"); rib = lambda a: .00085*(abs(math.cos(a*31))**.6-.5)
    row = [(-.050, .0360), (-.0555, .0378), (-.0575, .0398), (-.0550, .0412), (-.050, .0416), (-.044, .0411), (-.034, .0402), (-.024, .0396), (-.014, .0393), (-.004, .0392), (.004, .0391), (.010, .0385), (.0125, .0368), (.010, .0350), (.0, .0335)]
    o = lathe([lambda a, z=z, g=g: W+f*(z+.0012*math.sin(a*2+1)+.0008*math.sin(a*5))+q @ V((math.cos(a)*(g+rib(a)*(-.056 < z < .012)+.0012*math.sin(a*3+z*60)), math.sin(a)*(g+rib(a)*(-.056 < z < .012)+.0009*math.sin(a*2+z*90)), 0)) for z, g in row], "cuff", 372); out.append((o, "coat", 1))
    bt = BVHTree.FromPolygons([v.co for v in coat.data.vertices], [p.vertices[:] for p in coat.data.polygons]); dr = V((.62, .62, .10)); pts = []
    for A, B, n in ((E.lerp(W, .04), W-f*.058, 46),):
        for j in range(n+(B != E)): c = A.lerp(B, j/n); a = (B-A).normalized(); d = (dr-a*dr.dot(a)).normalized(); h = bt.ray_cast(c, d, .2); h[0] and pts.append((h[0], h[1] if h[1].dot(d) > 0 else -h[1]))
    pts = [(sum((pts[k][0] for k in range(max(0, j-1), min(len(pts), j+2))), V())/len(range(max(0, j-1), min(len(pts), j+2))), pts[j][1]) for j in range(len(pts))]; b = bmesh.new(); th = bmesh.new(); prev = None; run = 0.
    for j, (p, n) in enumerate(pts):
        a = (pts[min(j+1, len(pts)-1)][0]-pts[max(j-1, 0)][0]).normalized(); s = n.cross(a).normalized(); R = [b.verts.new(p+s*x+n*z) for x, z in ((-.0062, -.0008), (-.0050, .0013), (-.0010, .0017), (0, .0004), (.0010, .0017), (.0050, .0013), (.0062, -.0008))]
        if prev: [b.faces.new((prev[0][i], prev[0][i+1], R[i+1], R[i])) for i in range(6)]
        if prev:
            q0, n0, s0 = prev[1:]; l = (p-q0).length; m = max(1, int(l/.0042))
            for i in range(m):
                for x in (-.0034, .0034): c = q0.lerp(p, (i+.5)/m)+s*x+n*.0017; bmesh.ops.create_cube(th, size=1, matrix=Matrix.Translation(c) @ Matrix((a, s, n)).transposed().to_4x4() @ Matrix.Diagonal((.0026, .0006, .0006, 1)))
        prev = (R, p, n, s)
    for bb, n, mt in ((b, "seam", "coat"), (th, "stitch", "thread")): bmesh.ops.recalc_face_normals(bb, faces=bb.faces) if n == "stitch" else None; m = bpy.data.meshes.new(n); bb.to_mesh(m); bb.free(); out.append((obj(m, n), mt, 1))
    H, L, ax, ac, wd, pal = palmframe(J); bt = BVHTree.FromPolygons([v.co for v in hands.data.vertices], [p.vertices[:] for p in hands.data.polygons]); co = np.array([v.co for v in hands.data.vertices])
    for fg in DIG:
        c = J[fg+"_03_l"]; a = (c-J[fg+"_02_l"]).normalized(); n = ac*.80+pal*.40 if fg == "thumb" else -pal; n = (n-a*n.dot(a)).normalized(); s = n.cross(a); rl = co-np.array(c); al = rl @ np.array(a); of = np.linalg.norm(rl-np.outer(al, np.array(a)), axis=1); tip = float(al[of < .014].max()); wn, ln = (.0072, .0135) if fg == "thumb" else (.0054, .0110) if fg != "pinky" else (.0044, .0090); b = bmesh.new(); G = {}
        for i in range(13):
            for j in range(13):
                x, y = (i/12*2-1), j/12; e = wn*(1-.10*(1-y))*x; z = tip-.0012-ln+ln*y+(-.0022*(x*x) if y < .5 else .0004*(1-x*x)*(y-.5)*2); h = bt.ray_cast(c+a*min(z, tip-.0018)+s*e+n*.03, -n, .05)
                if h[0]: edge = max(abs(x), 1-y); G[i, j] = b.verts.new(h[0]+a*max(0, z-tip+.0018)+n*(.00055-.0010*ss(edge, .82, 1.)))
        [b.faces.new([G[k] for k in ((i, j), (i+1, j), (i+1, j+1), (i, j+1))]) for i in range(12) for j in range(12) if all(k in G for k in ((i, j), (i+1, j), (i+1, j+1), (i, j+1)))]; m = bpy.data.meshes.new("nail"); b.to_mesh(m); b.free(); out.append((obj(m, "nail"), "nail", 1))
    return out
def folk(name, P):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=str(ROOT/"assets/src/mannequin.fbx")); sc = bpy.context.scene; vl = bpy.context.view_layer
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); body = next(o for o in bpy.data.objects if o.type == "MESH"); rest = {b.name: arm.matrix_world @ b.head_local for b in arm.data.bones}; restm = {b.name: arm.matrix_world @ b.matrix_local for b in arm.data.bones}
    def spin(n, q): pb = arm.pose.bones[n]; M = arm.matrix_world @ pb.matrix; h = M.translation.copy(); pb.matrix = arm.matrix_world.inverted() @ (Matrix.Translation(h) @ q.to_matrix().to_4x4() @ Matrix.Translation(-h) @ M); vl.update()
    def now(n, rv): M = arm.matrix_world @ arm.pose.bones[n].matrix; return (M.to_3x3().normalized() @ (restm[n].to_3x3().normalized().inverted() @ V(rv))).normalized()
    def turn(n, rv, to): spin(n, now(n, rv).rotation_difference(V(to).normalized()))
    def aim(n, child, to): turn(n, rest[child]-rest[n], to)
    aim("spine_01", "spine_02", P["spine"][0]); aim("spine_02", "spine_03", P["spine"][1]); aim("spine_03", "neck_01", P["spine"][2]); aim("neck_01", "head", P["neck"]); turn("head", (0, 0, 1), P["head"])
    for s, t in (("l", 1), ("r", -1)):
        q = P[s]; aim("upperarm_"+s, "lowerarm_"+s, q["arm"]); aim("lowerarm_"+s, "hand_"+s, q["fore"]); hv = rest["middle_01_"+s]-rest["hand_"+s]; turn("hand_"+s, hv, q["hand"])
        ax = V(q["hand"]).normalized(); across = rest["index_01_"+s]-rest["pinky_01_"+s]; pn = hv.cross(across).normalized()*t; cur = now("hand_"+s, pn); want = V((0, 0, 1 if q["palm"] else -1)); want = (want-ax*want.dot(ax)).normalized(); cur = (cur-ax*cur.dot(ax)).normalized(); ang = math.atan2(ax.dot(cur.cross(want)), cur.dot(want)); spin("hand_"+s, Quaternion(ax, ang)); pal = now("hand_"+s, pn)  # rolled about its own length until the palm looks up or down
        for i, f in enumerate(("index", "middle", "ring", "pinky")):
            sp = now("hand_"+s, across.normalized()); c = q["curl"]*(1+.10*i); d0 = (ax+sp*(.10-.075*i)).normalized()
            for j, k in enumerate((.55, 1.25, 1.75)): a = c*k*1.15; d = d0*math.cos(a)+pal*math.sin(a); n = f"{f}_0{j+1}_{s}"; turn(n, rest[f"{f}_0{j+2}_{s}"]-rest[n] if j < 2 else rest[n]-rest[f"{f}_02_{s}"], d)
        th = now("hand_"+s, across.normalized()); c = q["curl"]
        for j, w in enumerate(((.62, .70, .15+.5*c), (.88, .40, .25+.55*c), (.95, .12, .25+.7*c))): n = f"thumb_0{j+1}_{s}"; turn(n, rest[f"thumb_0{j+2}_{s}"]-rest[n] if j < 2 else rest[n]-rest[f"thumb_02_{s}"], ax*w[0]+th*w[1]+pal*w[2])
        a, c = P["legs"][s]; aim("thigh_"+s, "calf_"+s, a); aim("calf_"+s, "foot_"+s, c); turn("foot_"+s, rest["ball_"+s]-rest["foot_"+s], (t*.10, -.80, -.52))
    J = {b.name: (arm.matrix_world @ b.matrix).translation.copy() for b in arm.pose.bones}; ev = body.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = bpy.data.meshes.new_from_object(ev); me.transform(body.matrix_world); names = [g.name for g in body.vertex_groups]; lab = [names[max(v.groups, key=lambda g: g.weight).group] if v.groups else "pelvis" for v in body.data.vertices]
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    me.materials.clear(); low = min(v.co.z for v in me.vertices); me.transform(Matrix.Translation((0, 0, -low))); J = {k: v-V((0, 0, low)) for k, v in J.items()}; kd = KDTree(len(me.vertices)); [kd.insert(v.co, i) for i, v in enumerate(me.vertices)]; kd.balance()
    raw = obj(me.copy(), "raw"); fine = obj(me.copy(), "fine"); skin = obj(me, "body")
    for o, q in ((raw, .0032), (fine, .006), (skin, .0155)): apply(o, "REMESH", mode="VOXEL", voxel_size=q, use_smooth_shade=True); apply(o, "SMOOTH", factor=.5, iterations=2 if o is raw else 3)
    def part(q):
        n = lab[kd.find(q)[1]]; return "hand" if n.startswith(("hand", "thumb", "index", "middle", "ring", "pinky")) else "foot" if n.startswith(("foot", "ball")) else "leg" if n.startswith(("thigh", "calf", "pelvis")) else "head" if n.startswith(("head", "neck")) else "arm" if "arm" in n else "torso"
    PP = {o.name: [part(v.co) for v in o.data.vertices] for o in (raw, fine, skin)}; thin = dict(torso=.020, arm=.013, leg=.014, head=.004, hand=.0012, foot=.004)
    for o in (raw, fine, skin): b = bmesh.new(); b.from_mesh(o.data); b.normal_update(); b.verts.ensure_lookup_table(); mv = [(v, v.normal*-thin[PP[o.name][v.index]]) for v in b.verts]; [setattr(v, "co", v.co+d) for v, d in mv]; b.to_mesh(o.data); b.free(); apply(o, "SMOOTH", factor=.5, iterations=2)
    def cut(keep, n, src=None):
        src = src or fine; Q = PP[src.name]; b = bmesh.new(); b.from_mesh(src.data); b.verts.ensure_lookup_table(); bmesh.ops.delete(b, geom=[v for v in b.verts if not keep(v, Q[v.index])], context="VERTS"); m = bpy.data.meshes.new(n); b.to_mesh(m); b.free(); return obj(m, n)
    F = 40
    def cloth(o, grow, pin, stiff=.9, mass=.3):
        g = o.vertex_groups.new(name="pin"); [g.add([v.index], pin(v.co), "REPLACE") for v in o.data.vertices if pin(v.co) > 0]; c = o.modifiers.new("cloth", "CLOTH"); s = c.settings; s.quality = 6; s.mass = mass; s.tension_stiffness = s.compression_stiffness = 20; s.shear_stiffness = 6; s.bending_stiffness = stiff; s.tension_damping = s.compression_damping = 8; s.air_damping = 3; s.shrink_min = -grow; s.vertex_group_mass = "pin"; s.pin_stiffness = 1; q = c.collision_settings; q.distance_min = .004; q.use_self_collision = False; q.collision_quality = 3; c.point_cache.frame_end = F; sc.frame_start = 1; sc.frame_end = F; n = o.name; [sc.frame_set(f) for f in range(1, F+1)]; m = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o); o = obj(m, n); print("LOG cloth", n, len(m.vertices), flush=True); return o
    def garment(n, keep, puff, grow, pin, **k):
        o = cut(keep, n, skin); b = bmesh.new(); b.from_mesh(o.data); b.normal_update(); [setattr(v, "co", v.co+v.normal*puff(v.co)) for v in list(b.verts)]; big = max(islands(b), key=len); bmesh.ops.delete(b, geom=[v for v in b.verts if v not in big], context="VERTS"); b.to_mesh(o.data); b.free(); apply(o, "SMOOTH", factor=.5, iterations=6)
        if n == "coat":  # no muscles through a coat: the trunk of it is smoothed hard, the sleeves are not
            g = o.vertex_groups.new(name="trunk"); far = lambda c: min((c-J["lowerarm_"+s]).length for s in "lr"); [g.add([v.index], 1., "REPLACE") for v in o.data.vertices if far(v.co) > .20 and min((v.co-J["hand_"+s]).length for s in "lr") > .3]; apply(o, "SMOOTH", factor=.6, iterations=40, vertex_group="trunk")
        return cloth(o, grow, pin, **k)
    skin.modifiers.new("c", "COLLISION"); skin.collision.thickness_outer = .005; skin.collision.cloth_friction = 14
    pel = J["pelvis"]; nk = J["neck_01"]; ND = (J["head"]-nk).normalized(); neckpin = lambda c: 1. if (c-nk).length < .10 else 0.; wrist = lambda c: 1. if min((c-J["hand_"+s]).length for s in "lr") < .085 else 0.; parts = []; kind = P["coat"]
    if kind != "skirt": parts.append((garment("trousers", lambda v, p: p == "leg" or (p == "torso" and v.co.z < pel.z+.10) or (p == "foot" and min((v.co-J["foot_"+s]).length for s in "lr") < .07), lambda c: .010+.022*max(0, min(1, (pel.z-.35-c.z)/.35)), .03, lambda c: 1. if c.z > pel.z+.03 else 0.), "trouser", .004))
    parts.append((garment("coat", lambda v, p: p == "arm" or p == "torso" or (p == "leg" and v.co.z > pel.z-.12) or (p == "head" and (v.co-nk).dot(ND) < .030) or (p == "hand" and min((v.co-J["hand_"+s]).length for s in "lr") < .035), lambda c: (.018 if min((c-J['lowerarm_'+s]).length for s in 'lr') < .22 else .042), .035, lambda c: max(neckpin(c), wrist(c))), "coat", .006))
    if kind in ("long", "skirt"):  # the skirt of it: a wide tube hung from the waist, let fall over the legs
        w = J['spine_01']; zt, zb = pel.z+.09, (.34 if kind == "long" else .30); co = np.array([v.co for v in parts[-1][0].data.vertices]); co = co[(np.abs(co[:, 2]-zt) < .03) & (np.hypot(co[:, 0]-w.x, co[:, 1]-w.y) < .23)]; cx, cy = [(co[:, i].max()+co[:, i].min())/2 for i in (0, 1)]; an = np.arctan2(co[:, 1]-cy, co[:, 0]-cx); rr = np.hypot(co[:, 0]-cx, co[:, 1]-cy); tab = [float(np.max(rr[np.abs((an-x+math.pi) % math.tau-math.pi) < .25])) for x in np.linspace(0, math.tau, 48, endpoint=False)]; tab = [sum(tab[(i+j) % 48] for j in range(-3, 4))/7 for i in range(48)]; ra = lambda a: tab[int(a/math.tau*48) % 48]*(1-(a/math.tau*48) % 1)+tab[(int(a/math.tau*48)+1) % 48]*((a/math.tau*48) % 1)
        ring = lambda a, z, e: V((cx+math.cos(a)*(ra(a)+e), cy+math.sin(a)*(ra(a)+e), z)); fl = lambda a, u: -.012+(.21 if kind == "long" else .18)*u**1.7+min(1, u*1.6)*(.018*math.sin(a*8+1)+.010*math.sin(a*13))
        rows = [lambda a, u=i/36: ring(a, zt+(zb-zt)*u, fl(a, u))+V((0, -.05*u, 0)) for i in range(37)]; sk = cloth(lathe(rows, "skirt", 96), 0., lambda c: 1. if c.z > zt-.02 else 0., stiff=1.2 if kind == "long" else .4, mass=.35); kv = np.array([v.co for v in sk.data.vertices]); ka = np.arctan2(kv[:, 1]-cy, kv[:, 0]-cx); kr = np.hypot(kv[:, 0]-cx, kv[:, 1]-cy)
        for v in parts[-1][0].data.vertices:  # the jacket hangs outside the skirt
            c = v.co
            if c.z > zt+.05 or min((c-J["hand_"+s]).length for s in "lr") < .28: continue
            a = math.atan2(c.y-cy, c.x-cx); r = math.hypot(c.x-cx, c.y-cy); q = (np.abs((ka-a+math.pi) % math.tau-math.pi) < .10) & (np.abs(kv[:, 2]-c.z) < .035); w_ = max(r, (float(kr[q].max()) if q.any() else 0)+.016)
            if w_ > r and r < .30: v.co = V((cx+(c.x-cx)*w_/r, cy+(c.y-cy)*w_/r, c.z))
        apply(parts[-1][0], "SMOOTH", factor=.4, iterations=2); parts.append((sk, "coat" if kind == "long" else "trouser", .006))
    objs = []; c0 = parts[0 if kind == "skirt" else 1][0]; b = bmesh.new(); b.from_mesh(c0.data); hem = pel.z-.055 if kind in ("long", "skirt") else -9  # the coat stops under the belt, and inside the cuffs
    bmesh.ops.delete(b, geom=[v for v in b.verts if (v.co.z < hem and min((v.co-J["hand_"+s]).length for s in "lr") > .30) or any((v.co-J["hand_"+s]).dot((J["hand_"+s]-J["lowerarm_"+s]).normalized()) > -.020 and (v.co-J["hand_"+s]).length < .14 for s in "lr")], context="VERTS"); b.to_mesh(c0.data); b.free()
    for s in "lr":  # and is gathered into them
        h, d = J["hand_"+s], (J["hand_"+s]-J["lowerarm_"+s]).normalized()
        for v in c0.data.vertices:
            x = (v.co-h).dot(d); r = v.co-h-d*x; m = .034+max(0, -.050-x)*.62 if name != "stair" or s == "r" else .034 if x > -.052 else .0405+max(0, -.052-x)*1.05
            if -.16 < x < .05 and .001 < r.length < .14 and r.length > m: v.co = h+d*x+r*(m/r.length)
    if name == "stair": sleeve(c0, J)
    for o, mt, th in parts:
        if name == "stair" and o is c0: objs.append((o, mt, .55)); continue
        apply(o, "SMOOTH", factor=.4, iterations=1); apply(o, "SOLIDIFY", thickness=th, offset=-1); apply(o, "SUBSURF", levels=1); objs.append((o, mt, .7))
    hands = cut(lambda v, p: p == "hand" or (p == "arm" and min((v.co-J["hand_"+s]).length for s in "lr") < .10), "hands", raw)
    for k in range(3):  # the mannequin's facets and the pits at its joints are worked out of the skin, and what the smoothing takes off the fingers is put back
        apply(hands, "SMOOTH", factor=.5, iterations=5); b = bmesh.new(); b.from_mesh(hands.data); b.normal_update(); mv = [(v, v.normal*.00055) for v in b.verts]; [setattr(v, "co", v.co+d) for v, d in mv]; b.to_mesh(hands.data); b.free()
    if name == "stair": palm(hands, J)
    else: apply(hands, "SUBSURF", levels=1)
    b = bmesh.new(); b.from_mesh(hands.data); b.normal_update()
    for s in "lr":  # the creases at the joints
        for f in ("index", "middle", "ring", "pinky"):
            c = J[f"{f}_03_{s}"]; d = (c-J[f"{f}_02_{s}"]).normalized()
            for v in b.verts:
                r = v.co-c
                if r.length < .03: x = r.dot(d); v.co -= v.normal*.0006*(math.exp(-(x/.0022)**2)+.6*math.exp(-((x-.0045)/.0018)**2))
    b.to_mesh(hands.data); b.free(); objs.append((hands, "skin", .22 if name == "stair" else .55))
    if name == "stair": objs += trim(c0, hands, J)
    for s in "lr":  # soft boots, with a sole that follows the foot
        fo, ba, ca, ot = J["foot_"+s], J["ball_"+s], J["calf_"+s], J["foot_"+("r" if s == "l" else "l")]; o = cut(lambda v, p: p in ("foot", "leg") and (v.co-fo).length < (v.co-ot).length and (v.co-fo).dot((fo-ca).normalized()) > -.13 and (v.co-fo).length < .30, "shoe"); b = bmesh.new(); b.from_mesh(o.data); b.normal_update(); [setattr(v, "co", v.co+v.normal*.009) for v in list(b.verts)]; b.to_mesh(o.data); b.free(); apply(o, "SMOOTH", factor=.5, iterations=6); objs.append((o, "shoe", .3))
        d = ba-fo; d.z = 0; d.normalize(); c = np.array([v.co for v in o.data.vertices]); lo = float(c[:, 2].min()); near = c[c[:, 2] < lo+.05]; sd = V((-d.y, d.x, 0)); al = near @ np.array(d); ac = near @ np.array(sd); m = bmesh.new(); pts = []
        for sg in (1, -1):
            for u in np.linspace(0, 1, 15)[::sg]: q = al.min()+np.ptp(al)*u; w = ac[np.abs(al-q) < .015]; w = w if len(w) else ac; mid = (w.max()+w.min())/2; e = mid+sg*(np.ptp(w)/2)*1.06*math.sqrt(max(.05, 1-abs(2*u-1)**6)); pts.append(d*float(q)+sd*float(e))
        A, C = [m.verts.new((p.x, p.y, lo-.012)) for p in pts], [m.verts.new((p.x, p.y, lo+.016)) for p in pts]; n = len(pts); m.faces.new(A[::-1]); m.faces.new(C); [m.faces.new((A[i], A[(i+1) % n], C[(i+1) % n], C[i])) for i in range(n)]; bmesh.ops.recalc_face_normals(m, faces=m.faces); q = bpy.data.meshes.new("sole"); m.to_mesh(q); m.free(); objs.append((obj(q, "sole"), "shoe", 1))
    hd = J["head"]; up = V(P["head"]).normalized(); fx = V((0, -1, 0)); fx = (fx-up*fx.dot(up)).normalized(); sd = up.cross(fx).normalized(); at = lambda f, s, u: hd+fx*f+sd*s+up*u; head = cut(lambda v, p: p == "head" or (p == "torso" and (v.co-nk).length < .10), "head"); hc = np.array([v.co for v in head.data.vertices])-np.array(hd); FX, SX = float((hc @ np.array(fx)).max()), float((hc @ np.array(sd)).max())
    def blob(c, r, sq=(1, 1, 1), seg=24): bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg*2//3, radius=1); o = bpy.context.object; o.data.transform(Matrix.Translation(c) @ Matrix((fx, sd, up)).transposed().to_4x4() @ Matrix.Diagonal((r*sq[0], r*sq[1], r*sq[2], 1))); return o
    fc = [head, blob(at(FX-.012, 0, .062), .016, (1.2, .62, 1.5)), blob(at(FX+.003, 0, .046), .012, (1.1, 1, .85)), blob(at(FX-.018, 0, .098), .040, (.5, 1.25, .28)), blob(at(FX-.030, 0, -.012), .029, (.9, .9, .75))]+[blob(at(-.012, t*(SX+.002), .058), .030, (.55, .22, 1.)) for t in (-1, 1)]; [q.select_set(q in fc) for q in bpy.data.objects]; vl.objects.active = head; bpy.ops.object.join(); apply(head, "REMESH", mode="VOXEL", voxel_size=.004, use_smooth_shade=True); apply(head, "SMOOTH", factor=.5, iterations=4); objs.append((head, "skin", .4))
    def strands(lst):  # hair: combed grooves, all running back to one place
        [q.select_set(q in lst) for q in bpy.data.objects]; vl.objects.active = lst[0]; len(lst) > 1 and bpy.ops.object.join(); o = lst[0]; apply(o, "REMESH", mode="VOXEL", voxel_size=.0028, use_smooth_shade=True); b = bmesh.new(); b.from_mesh(o.data); b.normal_update(); knot = at(-.115, 0, .075)
        for v in b.verts: r = v.co-knot; ph = math.atan2(r.dot(sd), r.dot(up)); v.co += v.normal*(.0011*math.sin(ph*64+6*noise.noise(v.co*16))+.0015*noise.noise(V((ph*18, r.length*9, 0)))+.0012*noise.noise(V((ph*70, r.length*5, 3))))
        b.to_mesh(o.data); b.free(); o.name = "hair"; objs.append((o, "hair", .5))
    def half(h, *planes):
        b = bmesh.new(); b.from_mesh(h.data); [bmesh.ops.bisect_plane(b, geom=b.verts[:]+b.edges[:]+b.faces[:], plane_co=c, plane_no=n, clear_outer=True) for c, n in planes]; bmesh.ops.holes_fill(b, edges=[e for e in b.edges if e.is_boundary], sides=0); b.to_mesh(h.data); b.free(); return h
    if P["hair"] == "bun": strands([half(blob(at(-.020, 0, .078), 1, (.100, SX+.010, .094), 48), (at(.038, 0, .07), (fx-up*.45).normalized()), (at(-.05, 0, .002), -up)), blob(at(-.128, 0, .070), .037, (.80, 1.06, 1.)), blob(at(-.105, 0, .045), .030)])
    else:
        strands([half(blob(at(-.016, 0, .074), 1, (.094, SX+.006, .083), 48), (at(.02, 0, .07), (fx-up*.2).normalized()))])
        o = lathe([lambda a, u=u, r=r: at(math.cos(a)*(FX*.5+.052)*r-.012, math.sin(a)*(SX+.013)*r, u+.004*noise.noise(V((math.cos(a)*3, math.sin(a)*3, u*30)))) for u, r in ((.070, 1.02), (.074, 1.06), (.094, 1.05), (.096, 1.02), (.120, 1.02), (.146, .93), (.164, .74), (.175, .44), (.179, .02))], "cap", 56); apply(o, "SOLIDIFY", thickness=.004); apply(o, "SUBSURF", levels=1); objs.append((o, "scarf", .6))
    q = ND.to_track_quat("Z", "Y"); big = P["hair"] == "bun"; prof = [(.012+.007*i, .074+.018*math.sin(i*math.pi/7)**2) for i in range(15)] if big else [(0, .075), (.022, .072), (.055, .070), (.060, .074), (.030, .086), (-.004, .098)]  # a scarf wound twice, or a turned-up collar
    o = lathe([lambda a, i=i, z=z, g=g: nk+ND*(z-.030*max(0, math.sin(a-.3))*(i < 8 and big))+q @ V((math.cos(a)*g*1.05, math.sin(a)*g*1.18, 0))+V((0, 0, .006*noise.noise(V((math.cos(a)*4, math.sin(a)*4, i*.8))))) for i, (z, g) in enumerate(prof)], "scarf"); apply(o, "SOLIDIFY", thickness=.006); apply(o, "SUBSURF", levels=1); objs.append((o, "scarf" if big else "coat", .6))
    for s in ("r" if name == "stair" else "lr"):
        h, d = J["hand_"+s], (J["hand_"+s]-J["lowerarm_"+s]).normalized(); q = d.to_track_quat("Z", "Y"); o = lathe([lambda a, z=z, g=g, h=h, d=d, q=q: h+d*(z+.002*noise.noise(V((math.cos(a)*2, math.sin(a)*2, z*60))))+q @ V((math.cos(a)*g, math.sin(a)*g, 0)) for z, g in ((-.055, .036), (-.050, .041), (-.012, .0415), (.010, .0405), (.012, .037), (.0, .033), (-.03, .032))], "cuff", 36); apply(o, "SUBSURF", levels=1); objs.append((o, "coat", 1))
    for o in (raw, fine, skin): bpy.data.objects.remove(o)
    VS, FS, MS, n0 = [], [], [], 0
    for o, mt, r in objs:
        r < 1 and apply(o, "DECIMATE", ratio=r); apply(o, "TRIANGULATE"); me = o.data; VS.append(np.array([v.co for v in me.vertices])); FS.append(np.array([p.vertices[:] for p in me.polygons])+n0); MS.append(np.full(len(me.polygons), MATS.index(mt))); n0 += len(me.vertices); 0
    OUT.update({name+"_v": np.concatenate(VS).astype("f4"), name+"_f": np.concatenate(FS).astype("i4"), name+"_m": np.concatenate(MS).astype("i1")}); print("LOG at", name, {k: [round(x, 3) for x in J[k]] for k in ("hand_l", "hand_r", "middle_01_l", "middle_01_r", "head", "foot_l", "foot_r")})
    if not A_ or A_[0] == "-": return
    COL = dict(coat=(.16, .10, .07), trouser=(.07, .075, .085), skin=(.40, .23, .15), shoe=(.03, .025, .02), hair=(.045, .03, .022), scarf=(.32, .21, .08), shirt=(.6, .58, .53), nail=(.5, .33, .27), thread=(.2, .22, .25))
    for o, mt, r in objs: m = bpy.data.materials.get(mt) or bpy.data.materials.new(mt); m.use_nodes = True; q = next(x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED"); q.inputs["Base Color"].default_value = (*COL[mt], 1); q.inputs["Roughness"].default_value = .8; o.data.materials.clear(); o.data.materials.append(m); o.data.polygons.foreach_set("use_smooth", [True]*len(o.data.polygons))
    bpy.ops.mesh.primitive_plane_add(size=6); s = bpy.data.objects.new("s", bpy.data.lights.new("s", "SUN")); s.data.energy = 4; s.data.angle = .02; s.rotation_euler = (.9, .2, .6); sc.collection.objects.link(s); sc.world = bpy.data.worlds.new("w"); sc.world.color = (.10, .10, .11); cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam; sc.render.engine = "CYCLES"; sc.cycles.samples = 24; sc.cycles.use_denoising = True; sc.render.resolution_x, sc.render.resolution_y = 700, 800; sc.view_settings.view_transform = "AgX"; p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "METAL"; p.get_devices(); [setattr(d, "use", True) for d in p.devices]; sc.cycles.device = "GPU"; H = J["hand_l"]
    for i, (c, l, f) in enumerate((((1.6, 2.6, 1.7), (0, -.05, .85), 50), ((1.2, -1.9, 1.5), (0, -.2, 1.0), 50), (tuple(H+V((.45, .30, .32))), tuple(H+V((0, -.07, 0))), 50))): cam.location = c; cam.rotation_euler = (V(l)-V(c)).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = f; cam.data.clip_start = .02; sc.render.filepath = f"{A_[0]}{name}_{i}.png"; bpy.ops.render.render(write_still=True)
def linen(name, w, h, pegs, seed, shape=None, bend=.25):  # something wet hung on a line at z 0, along Y, and left to stop moving
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; b = bmesh.new(); st = .024; nu, nv = int(w/st), int(h/st); X = lambda u: (u-.5)*w; G = {}
    for i in range(nu+1):
        for j in range(nv+1):
            y, z = X(i/nu), -h*j/nv
            if shape is None or shape(y, z): G[i, j] = b.verts.new((.004*noise.noise(V((y*5, z*5, seed)))+(.05+.12*(j/nv))*noise.noise(V((y*3.2, seed, 0))), y*.87+.016*math.sin(y*19+seed)*(j/nv), z+.008))
    for i in range(nu):
        for j in range(nv):
            q = [G.get(k) for k in ((i, j), (i+1, j), (i+1, j+1), (i, j+1))]; all(q) and b.faces.new(q)
    m = bpy.data.meshes.new(name); b.to_mesh(m); b.free(); o = obj(m, name); g = o.vertex_groups.new(name="pin"); [g.add([v.index], 1, "REPLACE") for v in o.data.vertices if v.co.z > -.03 and min(abs(v.co.y-p*.87) for p in pegs) < .018]
    c = o.modifiers.new("cloth", "CLOTH"); s = c.settings; s.quality = 7; s.mass = .25; s.tension_stiffness = s.compression_stiffness = 18; s.shear_stiffness = 5; s.bending_stiffness = bend; s.air_damping = 1.5; s.vertex_group_mass = "pin"; s.pin_stiffness = 1; c.collision_settings.use_self_collision = True; c.collision_settings.self_distance_min = .006; c.point_cache.frame_end = 70; sc.frame_end = 70; bpy.ops.object.effector_add(type="WIND"); f = bpy.context.object; f.rotation_euler = (0, -math.pi/2, .3); f.field.strength = 14; f.field.noise = 3; f.field.seed = seed
    [sc.frame_set(k) for k in range(1, 71)]; m = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o); o = obj(m, name); apply(o, "SUBSURF", levels=1); apply(o, "TRIANGULATE"); OUT.update({name+"_v": np.array([v.co for v in o.data.vertices]).astype("f4"), name+"_f": np.array([p.vertices[:] for p in o.data.polygons]).astype("i4")}); print("LOG linen", name, len(o.data.polygons), [round(x, 2) for x in o.dimensions], flush=True)
def shirt(y, z):  # hung by its hem, sleeves down
    a = abs(y); return (a < .29 and z > -.72 and not (a < .10 and z < -.72+.05)) or (z < -.50 and z > -.72 and a < .46) or (a > .30 and a < .47 and z < -.5 and z > -1.02 and a-.30 > -(z+.5)*.06)
if not ONLY or "linen" in ONLY: linen("sheet", 2.0, 1.35, (-.95, -.48, 0, .48, .95), 3, bend=.03); linen("towel", .62, .95, (-.28, 0, .28), 8, bend=.6); linen("shirt", .96, 1.04, (-.26, .26), 5, shirt, .3)
f_ = ROOT/"assets/src/folk.npz"
if f_.exists() and ONLY: OUT.update({k: v for k, v in np.load(f_).items()})
for n, P in POSES.items():
    if not ONLY or n in ONLY: folk(n, P)
np.savez_compressed(f_, names=np.array(MATS), **{k: v for k, v in OUT.items() if k != "names"})
