"""Models every yard machine from working parts: vessels, ducts, frames, drives. One grid cell is 6 m. Occlusion goes into vertex colour.
blender -b --factory-startup -P art/blender/yard.py -- [sheet.png] [only,names]"""
import bpy, bmesh, sys, pathlib, math, random, json
from mathutils import Vector as V, Matrix, noise
ROOT = pathlib.Path(__file__).resolve().parents[2]; A = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []; ONLY = A[1].split(",") if len(A) > 1 else None
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; C = 6.0; R = random.Random(4)
COL = dict(white=(.70, .68, .64), orange=(.42, .115, .035), grey=(.19, .195, .20), deck=(.062, .064, .066), steel=(.30, .29, .28), bare=(.74, .735, .72), dark=(.03, .03, .032), foil=(.75, .60, .36), radiator=(.05, .051, .055), solar=(.012, .016, .035), lamp=(1, .93, .82), block=(.17, .155, .14), rubble=(.13, .125, .12), hot=(1, .32, .08), glass=(.02, .02, .025), red=(1, .06, .03), yellow=(.62, .36, .03), room=(.9, .62, .34), chute=(.30, .29, .28))
MAT = {}
for n, c in COL.items():
    m = bpy.data.materials.new("Y_"+n); b = next(q for q in m.node_tree.nodes if q.type == "BSDF_PRINCIPLED"); b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Roughness"].default_value = .3 if n in ("solar", "glass", "foil") else .55; b.inputs["Metallic"].default_value = {"steel": .7, "foil": 1, "bare": 1}.get(n, 0); MAT[n] = m
    if n in ("lamp", "hot", "red"): b.inputs["Emission Color"].default_value = (*c, 1); b.inputs["Emission Strength"].default_value = 6
class B:
    def __init__(s): s.bm = bmesh.new(); s.bm.faces.layers.float.new("worn"); s.m = []
    def slot(s, n):
        if n not in s.m: s.m.append(n)
        return s.m.index(n)
    def add(s, geo, mat, smooth=False):
        k = s.slot(mat)
        for f in {f for v in geo for f in v.link_faces}: f.material_index = k; f.smooth = smooth
    def box(s, c, d, mat="white", bev=.06, rot=None):
        g = bmesh.ops.create_cube(s.bm, size=1)["verts"]; M = Matrix.Translation(c) @ (rot.to_matrix().to_4x4() if rot else Matrix()) @ Matrix.Diagonal((*d, 1)); bmesh.ops.transform(s.bm, matrix=M, verts=g); s.add(g, mat)
        if bev and min(d) > bev*2.2:
            e = list({e for v in g for e in v.link_edges}); k = s.slot(mat); r = bmesh.ops.bevel(s.bm, geom=e, offset=bev, segments=2, affect="EDGES", profile=.7)
            for f in r["faces"]: f.material_index = k
    def cyl(s, a, b, r, mat="white", r2=None, n=28, cap=True):
        a, b = V(a), V(b); d = b-a; g = bmesh.ops.create_cone(s.bm, cap_ends=cap, segments=n, radius1=r, radius2=r if r2 is None else r2, depth=d.length)["verts"]; bmesh.ops.transform(s.bm, matrix=Matrix.Translation((a+b)/2) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4(), verts=g); s.add(g, mat, True)
        for f in {f for v in g for f in v.link_faces}: f.smooth = len(f.verts) == 4
    def ball(s, c, r, mat="white", sq=(1, 1, 1)):
        g = bmesh.ops.create_uvsphere(s.bm, u_segments=28, v_segments=14, radius=r)["verts"]; bmesh.ops.transform(s.bm, matrix=Matrix.Translation(c) @ Matrix.Diagonal((*sq, 1)), verts=g); s.add(g, mat, True)
    def pipe(s, pts, r=.12, mat="steel", flange=True):
        for a, b in zip(pts, pts[1:]): s.cyl(a, b, r, mat, n=14)
        for p in pts[1:-1]: s.ball(p, r*1.12, mat)
        if flange:
            for p, q in ((pts[0], pts[1]), (pts[-1], pts[-2])): d = (V(q)-V(p)).normalized(); s.cyl(V(p)-d*.02, V(p)+d*.10, r*1.7, "steel", n=14)
    def tank(s, a, b, r, mat="white", ribs=3):  # pressure vessel: dished ends, weld bands, saddle rings
        a, b = V(a), V(b); d = (b-a).normalized(); s.cyl(a, b, r, mat, n=40, cap=False); q = d.to_track_quat("Z", "Y").to_matrix().to_4x4()
        for p in (a, b):
            g = bmesh.ops.create_uvsphere(s.bm, u_segments=40, v_segments=16, radius=r)["verts"]; bmesh.ops.transform(s.bm, matrix=Matrix.Translation(p) @ q @ Matrix.Diagonal((1, 1, .42, 1)), verts=g); s.add(g, mat, True)
        for i in range(ribs): p = a.lerp(b, (i+.5)/ribs); s.cyl(p-d*.07, p+d*.07, r*1.025, "steel", n=40)
    def frame(s, x, y, z0, z1, t=.16, mat="grey", brace=True):  # four posts with cross bracing
        c = [(-x, -y), (x, -y), (x, y), (-x, y)]
        for i, p in enumerate(c):
            q = c[(i+1) % 4]; s.box((p[0], p[1], (z0+z1)/2), (t, t, z1-z0), mat, .02); s.box((p[0], p[1], z0+.04), (t*2.6, t*2.6, .08), "steel", .01)
            for z in (z1,): s.box(((p[0]+q[0])/2, (p[1]+q[1])/2, z), (abs(p[0]-q[0])+t, abs(p[1]-q[1])+t, t), mat, .02)
            if brace: s.cyl((*p, z0+.2), (*q, z1-.2), .045, "steel", n=8); s.cyl((*q, z0+.2), (*p, z1-.2), .045, "steel", n=8)
    def rail(s, pts, z, h=1.1):
        for a, b in zip(pts, pts[1:]):
            a, b = V((*a, z)), V((*b, z)); n = max(1, round((b-a).length/1.5))
            for k in (h, h*.52): s.cyl(a+V((0, 0, k)), b+V((0, 0, k)), .028, "yellow", n=8)
            for i in range(n+1): p = a.lerp(b, i/n); s.cyl(p, p+V((0, 0, h)), .026, "yellow", n=8)
    def ladder(s, x, y, z0, z1, ax=0):
        o = V((.25, 0, 0)) if ax == 0 else V((0, .25, 0))
        for k in (-1, 1): s.cyl(V((x, y, z0))+o*k, V((x, y, z1))+o*k, .03, "yellow", n=8)
        for i in range(int((z1-z0)/.32)): p = V((x, y, z0+.2+i*.32)); s.cyl(p-o, p+o, .02, "steel", n=6)
    def lamp(s, p, d=(0, 0, -1)): p, d = V(p), V(d); s.cyl(p, p-d*.22, .17, "dark", r2=.10, n=16); s.cyl(p, p+d*.02, .13, "lamp", n=16)
    def panels(s, c, d, face, nx, ny, mat="grey"):  # bolted access panels on one face of a box; face: 'x+','x-','y+','y-','z+'
        k = "xyz".index(face[0]); sg = 1 if face[1] == "+" else -1; u, v = [i for i in range(3) if i != k]
        for i in range(nx):
            for j in range(ny):
                if R.random() < .16: continue
                p = V(c); p[k] += sg*(d[k]/2+.015); p[u] += d[u]*((i+.5)/nx-.5)*.9; p[v] += d[v]*((j+.5)/ny-.5)*.88; z = [0, 0, 0]; z[k] = .05; z[u] = d[u]/nx*.76; z[v] = d[v]/ny*.72; s.box(p, z, mat if R.random() < .75 else "steel", .012)
    def text(s, t, p, size, x, y, mat="dark"):  # paint through a stencil: p is the middle, x the way it reads, y up
        c = bpy.data.curves.new("t", "FONT"); c.body = t; c.size = size; c.align_x = "CENTER"; c.align_y = "CENTER"; c.resolution_u = 4 if size > .3 else 2; o = bpy.data.objects.new("t", c); sc.collection.objects.link(o); g = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); p, x, y = V(p), V(x).normalized(), V(y).normalized(); n = x.cross(y)
        v = [s.bm.verts.new(p+x*q.co.x+y*q.co.y+n*.004) for q in g.vertices]; k = s.slot(mat)
        for f in g.polygons:
            try: s.bm.faces.new([v[i] for i in f.vertices]).material_index = k
            except ValueError: pass
        bpy.data.objects.remove(o); bpy.data.curves.remove(c)
    def worn(s, fs, k=1.0):  # these faces lose their paint
        q = s.bm.faces.layers.float.get("worn")
        for f in fs: f[q] = k
    def done(s, name):
        me = bpy.data.meshes.new(name); bmesh.ops.recalc_face_normals(s.bm, faces=s.bm.faces); uv = s.bm.loops.layers.uv.new("UVMap")
        for f in s.bm.faces:  # box projection, one unit per metre
            n = f.normal; k = max(range(3), key=lambda i: abs(n[i])); a, b = [(1, 2), (0, 2), (0, 1)][k]
            for l in f.loops: l[uv].uv = (l.vert.co[a], l.vert.co[b])
        s.bm.to_mesh(me); s.bm.free(); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
        for m in s.m: me.materials.append(MAT[m])
        me.color_attributes.new("AO", "BYTE_COLOR", "CORNER"); return o
def base(b, w, h, mat="grey"):  # skid that bolts to the deck
    x, y = w*C/2-.35, h*C/2-.35
    for k in (-1, 1): b.box((0, k*(y-.2), .18), (2*x, .32, .36), mat, .03); b.box((k*(x-.2), 0, .18), (.32, 2*y, .36), mat, .03)
    b.box((0, 0, .30), (2*x-.3, 2*y-.3, .08), "dark", .01)
    for i in (-1, 1):
        for j in (-1, 1): b.cyl((i*(x-.2), j*(y-.2), .3), (i*(x-.2), j*(y-.2), .5), .13, "steel", n=6)
    return x, y
def port(b, x, y, dx, dy):  # duct stub towards the belt, its end open and dark
    b.cyl((x-dx*.9, y-dy*.9, 1.5), (x+dx*.10, y+dy*.10, 1.5), .62, "steel", n=24); b.cyl((x+dx*.06, y+dy*.06, 1.5), (x+dx*.2, y+dy*.2, 1.5), .78, "orange", n=24); b.cyl((x+dx*.1, y+dy*.1, 1.5), (x+dx*.205, y+dy*.205, 1.5), .60, "steel", n=24); b.cyl((x+dx*.1, y+dy*.1, 1.5), (x+dx*.21, y+dy*.21, 1.5), .54, "dark", n=24)
    for i in range(10): a = i/10*math.tau; u_, w = math.cos(a)*.69, math.sin(a)*.69; b.cyl((x+dx*.19-dy*u_, y+dy*.19+dx*u_, 1.5+w), (x+dx*.24-dy*u_, y+dy*.24+dx*u_, 1.5+w), .035, "bare", n=6)
def scuff(me):  # where edges stand out they lose their paint. After the occlusion is baked: green falls below red there, and the finishes in tools/build_yard.py read the difference
    bm = bmesh.new(); bm.from_mesh(me); w = bm.faces.layers.float.get("worn"); k = []
    for f in bm.faces:
        L = [e.calc_length() for e in f.edges]; m = max(L); d = f.calc_area()/max(m, 1e-6); a = [e.calc_face_angle_signed(0) if len(e.link_faces) == 2 else 0 for e in f.edges]; e_ = f[w] if w else 0
        if not f.smooth and d < .11: e_ = max(e_, float(all(.25 < q < 1.2 for q, l in zip(a, L) if l > m*.6) if m > d*3 else m < .16 and all(.2 < q < 1.2 for q in a)))
        k.append(e_)
    bm.free(); c = me.color_attributes["AO"].data
    for f, e_ in zip(me.polygons, k):
        for i in f.loop_indices: r = c[i].color[0]; c[i].color = (r, r*(1-e_), r, 1)
D = {}
def model(f): D[f.__name__] = f; return f
@model
def Conveyor(b):  # the drive head where belts meet: a cast case on legs, a blanked port on each side that an arm bolts over, the gearmotor on the lid
    b.frame(.95, .95, 0, .62, .16, brace=False); b.box((0, 0, 1.41), (2.24, 2.24, 1.70), "white", .035); b.box((0, 0, 2.275), (2.16, 2.16, .05), "dark", 0); b.box((0, 0, 2.355), (2.36, 2.36, .11), "grey", .025); b.box((0, 0, .58), (2.30, 2.30, .10), "grey", .02)
    for x in (-1.10, 1.10):
        for y in (-1.10, 1.10): b.box((x, y, 1.41), (.13, .13, 1.62), "grey", .015); [b.cyl((x, y+(.066 if y > 0 else -.066), z), (x, y+(.09 if y > 0 else -.09), z), .024, "bare", n=6) for z in (.78, 1.41, 2.04)]
    for i in range(5):
        for q in (((i-2)*.52, 1.09), ((i-2)*.52, -1.09), (1.09, (i-2)*.52), (-1.09, (i-2)*.52)): b.cyl((*q, 2.41), (*q, 2.45), .034, "bare", n=6)
    for k in range(4):
        q = Matrix.Rotation(k*math.pi/2, 3, "Z"); r = q.to_quaternion(); at = lambda x, y, z: q @ V((x, y, z)); n, u_ = q @ V((1, 0, 0)), q @ V((0, 1, 0))
        b.box(at(1.13, 0, 1.63), (.05, 1.72, 1.06), "steel", .012, r); b.box(at(1.165, 0, 1.63), (.03, 1.48, .84), "grey", .010, r); [b.box(at(1.185, 0, z), (.025, 1.30, .07), "grey", .010, r) for z in (1.40, 1.63, 1.86)]
        for i in range(6): [b.cyl(at(1.15, -.72+i*.288, z), at(1.18, -.72+i*.288, z), .026, "bare", n=6) for z in (1.155, 2.105)]
        for z in (1.45, 1.80): [b.cyl(at(1.15, y, z), at(1.18, y, z), .026, "bare", n=6) for y in (-.80, .80)]
        if k % 2 == 0: b.text("MAX 8 t/h", at(1.122, -.34, .86), .20, u_, (0, 0, 1)); b.box(at(1.13, .62, .86), (.03, .52, .30), "grey", .008, r); [b.box(at(1.15, .62, .77+.06*j), (.02, .44, .022), "dark", 0, r) for j in range(4)]
        else: b.text("400 V", at(1.122, .50, .88), .19, u_, (0, 0, 1)); b.box(at(1.128, -.42, .87), (.018, .66, .26), "yellow", .004, r); b.text("KEEP HANDS CLEAR", at(1.138, -.42, .87), .062, u_, (0, 0, 1))
    b.box((-.38, 0, 2.60), (.74, .66, .38), "grey", .03); b.cyl((-.38, 0, 2.78), (-.38, 0, 2.84), .22, "steel", n=20); [b.cyl((-.38+.16*math.cos(a), .16*math.sin(a), 2.84), (-.38+.16*math.cos(a), .16*math.sin(a), 2.865), .024, "bare", n=6) for a in [i*math.tau/6 for i in range(6)]]
    for x in (-.70, -.06): [b.box((x, y, 2.43), (.12, .12, .05), "steel", .01) for y in (-.38, .38)]
    b.cyl((-.02, 0, 2.62), (.10, 0, 2.62), .26, "steel", n=24); b.cyl((.10, 0, 2.62), (.72, 0, 2.62), .185, "orange", n=24); [b.cyl((.15+i*.062, 0, 2.62), (.168+i*.062, 0, 2.62), .235, "orange", n=20) for i in range(9)]; b.cyl((.72, 0, 2.62), (.86, 0, 2.62), .235, "dark", n=24)  # the motor, with its fins and the fan's cowl
    b.box((.42, 0, 2.875), (.28, .22, .11), "grey", .015); b.pipe([(.42, .11, 2.87), (.42, .62, 2.87), (.42, .84, 2.80), (.42, .84, 2.43)], .028, "dark", False); b.box((.42, .86, 2.45), (.16, .16, .07), "steel", .01); b.box((.42, 0, 2.43), (.5, .42, .05), "steel", .01)
    b.box((.80, -.80, 2.54), (.34, .42, .26), "grey", .02); b.box((.80, -.80, 2.68), (.30, .38, .02), "dark", .004); b.cyl((.72, -.72, 2.69), (.72, -.72, 2.72), .03, "red", n=10); b.cyl((.86, -.88, 2.69), (.86, -.88, 2.72), .035, "yellow", n=10); b.pipe([(.62, -.80, 2.52), (.30, -.80, 2.45), (.30, -.42, 2.45), (.40, -.24, 2.45)], .022, "dark", False)
    for x in (-.98, .98):  # where the crane takes hold
        y = -.98 if x < 0 else .98; b.cyl((x, y-.07, 2.40), (x, y-.07, 2.56), .022, "yellow", n=8); b.cyl((x, y+.07, 2.40), (x, y+.07, 2.56), .022, "yellow", n=8); b.cyl((x, y-.09, 2.56), (x, y+.09, 2.56), .022, "yellow", n=8)
@model
def ConveyorArm(b):  # reaches from the hub to the cell edge along +X: an open trough with a drag chain, and bars over it that keep the ore from drifting off. The lumps ride on it in the game
    b.box((2.05, 0, 1.18), (2.0, 1.5, .12), "steel", .02); b.box((2.05, 0, 1.27), (2.0, 1.16, .05), "dark", 0)
    for s in (-1, 1):
        b.box((2.05, s*.68, 1.50), (2.0, .10, .62), "white", .02); b.box((2.05, s*.72, 1.83), (2.0, .20, .07), "steel", .01); b.box((2.05, s*.735, 1.44), (1.7, .03, .06), "grey", 0)
        for x in (1.35, 1.75, 2.15, 2.55): b.cyl((x, s*.73, 1.58), (x, s*.76, 1.58), .035, "bare", n=6)
    for x in (1.12, 2.05, 2.96): b.box((x, 0, 1.30), (.12, 1.66, .34), "steel", .02); [b.box((x, s*.80, 1.55), (.12, .08, .66), "steel", .01) for s in (-1, 1)]
    for x in (1.35, 2.05, 2.75): b.pipe([(x, -.72, 1.84), (x, -.62, 2.12), (x, .62, 2.12), (x, .72, 1.84)], .022, "steel", flange=False)
    for y in (-.42, 0, .42): b.cyl((1.1, y, 2.145), (3.0, y, 2.145), .016, "steel", n=6)
    for i in range(5): b.box((1.25+i*.4, 0, 1.325), (.06, 1.14, .07), "steel", 0)
    b.box((2.4, 0, .56), (.2, 1.2, 1.12), "grey", .03); b.box((2.4, 0, .04), (.5, 1.5, .08), "grey", .01)
@model
def Hopper(b):
    x, y = base(b, 2, 2); b.frame(4.3, 4.3, .3, 4.4, .3)
    g = bmesh.ops.create_cone(b.bm, cap_ends=False, segments=4, radius1=1.5, radius2=7.0, depth=4.6)["verts"]; bmesh.ops.transform(b.bm, matrix=Matrix.Translation((0, 0, 4.6)) @ Matrix.Rotation(math.pi/4, 4, "Z"), verts=g); fs = list({f for v in g for f in v.link_faces}); b.add(g, "steel"); r = bmesh.ops.solidify(b.bm, geom=fs, thickness=.16); k = b.slot("chute")
    for f in set(fs) | {q for q in r["geom"] if isinstance(q, bmesh.types.BMFace)}:  # the inside is its own finish (Y_chute in tools/build_yard.py): steel that ore has slid down for years
        f.normal_update(); c = f.calc_center_median()
        if f.normal.z > .2 and f.normal.x*c.x+f.normal.y*c.y < 0: f.material_index = k
    for a in range(4):
        q = Matrix.Rotation(a*math.pi/2, 3, "Z"); p = q @ V((0, 4.95, 6.95)); b.box(p, (10.2, .4, .5) if a % 2 == 0 else (.4, 10.2, .5), "orange", .05)
        for i in (-3, -1, 1, 3): lo, hi = q @ V((i*.42, 1.35, 2.7)), q @ V((i*1.18, 4.75, 6.6)); b.cyl(lo, hi, .10, "grey", n=8)
        b.lamp(q @ V((3.6, 5.1, 7.5)), q @ V((-.4, -.6, -.6)).normalized()); b.cyl(q @ V((3.6, 5.1, 7.0)), q @ V((3.6, 5.1, 7.6)), .06, "grey", n=8)
    b.cyl((0, 0, .5), (0, 0, 2.4), 1.15, "white"); b.cyl((0, 0, 2.0), (0, 0, 2.3), 1.35, "steel"); b.ladder(5.1, 0, .3, 7, 1); port(b, x, 0, 1, 0)
@model
def Silo(b):
    x, y = base(b, 2, 2)
    for i, j in ((-1, -1), (1, -1), (-1, 1), (1, 1)): b.tank((i*2.55, j*2.55, 2.6), (i*2.55, j*2.55, 9.2), 2.05, "white" if i*j > 0 else "grey", 4); b.cyl((i*2.55, j*2.55, .4), (i*2.55, j*2.55, 2), .55, "steel", r2=1.4); b.pipe([(i*2.55, j*2.55, 10), (i*2.55, j*2.55, 10.8), (0, j*2.55, 10.8)], .16, "steel")
    b.pipe([(0, -2.55, 10.8), (0, 2.55, 10.8)], .2, "orange"); b.ladder(0, -4.9, .3, 10.4); b.box((0, 0, 10.3), (1.4, 4.2, .1), "dark", .01); b.rail([(-.7, -2.1), (-.7, 2.1)], 10.3); b.rail([(.7, -2.1), (.7, 2.1)], 10.3); b.lamp((0, -4.6, 10.6), (0, -.3, -.95)); port(b, x, 0, 1, 0)
@model
def Solar(b):
    b.cyl((0, 0, 0), (0, 0, 3.0), .34, "grey"); b.cyl((0, 0, 0), (0, 0, .25), .9, "steel"); b.box((0, 0, 3.2), (1.0, .9, .8), "white", .06); rot = Matrix.Rotation(math.radians(24), 3, "X").to_quaternion(); b.cyl((-8.2, 0, 3.6), (8.2, 0, 3.6), .15, "steel", n=14)
    for i in range(-3, 3):
        cx = (i+.5)*2.75; b.box((cx, 0, 3.72), (2.62, 5.0, .07), "steel", .01, rot)
        for u in range(3):
            for v in range(6): p = rot @ V((-.84+u*.84, -2.05+v*.82, .055)); b.box((cx+p.x, p.y, 3.72+p.z), (.79, .77, .03), "solar", 0, rot)
        p = rot @ V((0, 0, -.12)); b.box((cx, p.y, 3.72+p.z), (.12, 4.8, .16), "grey", .02, rot)
@model
def Radiator(b):
    b.box((0, 0, .5), (3.4, 10.6, .5), "grey", .05)
    for k in (-1, 0, 1):
        for y in range(7): b.box((k*1.35, -4.2+y*1.4, 4.1), (.07, 1.3, 6.4), "radiator", .01)
        b.pipe([(k*1.35, -5.1, .8), (k*1.35, -5.1, 7.45), (k*1.35, 5.1, 7.45), (k*1.35, 5.1, .8)], .12, "white")
    b.cyl((-1.6, -4.9, 1.05), (1.6, -4.9, 1.05), .3, "steel"); b.box((0, 4.9, 1.2), (1.5, .8, .9), "orange", .06)
def pump(b, x, y):  # a pump on its skid: motor, coupling under a guard, volute with its outlet up at (x, y, 1.75) and its inlet towards +y, a valve and a gauge
    for k in (-1, 1): b.box((x+k*.48, y-.95, .47), (.16, 3.1, .22), "grey", .02); [b.cyl((x+k*.48, y-.95+j*1.35, .56), (x+k*.48, y-.95+j*1.35, .64), .06, "bare", n=6) for j in (-1, 1)]
    for j in (-1.4, -.45, .5, 1.4): b.box((x, y-.95+j, .47), (.82, .14, .18), "grey", .02)
    b.box((x, y-1.55, .62), (1.0, 1.7, .08), "steel", .01); z = 1.12
    b.cyl((x, y-2.05, z), (x, y-1.05, z), .36, "white", n=32)  # the motor, finned, with its fan cowl and terminal box
    for i in range(26):
        a = i/26*math.tau
        if abs(math.sin(a)+1) > .25: b.box((x+math.cos(a)*.385, y-1.55, z+math.sin(a)*.385), (.10, .92, .022), "white", 0, Matrix.Rotation(-a, 3, "Y").to_quaternion())
    b.cyl((x, y-2.40, z), (x, y-2.05, z), .40, "grey", n=32); b.cyl((x, y-2.41, z), (x, y-2.40, z), .33, "dark", n=28); [b.cyl((x+math.cos(a)*.34, y-2.42, z+math.sin(a)*.34), (x-math.cos(a)*.34, y-2.42, z-math.sin(a)*.34), .012, "steel", n=5) for a in [i*math.pi/6 for i in range(6)]]; b.cyl((x, y-1.05, z), (x, y-.98, z), .42, "white", n=32)
    b.box((x+.44, y-1.55, z+.12), (.20, .42, .32), "grey", .03); b.pipe([(x+.50, y-1.55, z-.04), (x+.50, y-1.55, .72), (x+.50, y-.2, .72), (x+.50, y-.2, .40)], .03, "dark", False); [b.box((x+k*.27, y-1.55+j*.32, .74), (.16, .16, .20), "steel", .01) for k in (-1, 1) for j in (-1, 1)]
    b.cyl((x, y-1.0, z), (x, y-.3, z), .07, "bare", n=14); b.cyl((x, y-.92, z), (x, y-.50, z), .20, "yellow", n=20); b.box((x, y-.71, .82), (.38, .36, .36), "yellow", .02); b.box((x, y-.40, .84), (.30, .18, .44), "steel", .02); b.cyl((x, y-.52, z), (x, y-.24, z), .19, "grey", n=20)
    b.cyl((x, y-.24, z), (x, y-.17, z), .47, "grey", n=36); b.cyl((x, y-.17, z), (x, y+.17, z), .42, "grey", n=36); b.cyl((x, y+.17, z), (x, y+.23, z), .47, "grey", n=36); [b.cyl((x+math.cos(a)*.435, y-.27, z+math.sin(a)*.435), (x+math.cos(a)*.435, y+.26, z+math.sin(a)*.435), .026, "bare", n=6) for a in [(i+.5)/12*math.tau for i in range(12)]]; b.box((x, y, .72), (.60, .30, .24), "grey", .03)
    b.cyl((x, y, z+.3), (x, y, z+.52), .19, "grey", n=20)
    for w in (z+.52, z+.585): b.cyl((x, y, w), (x, y, w+.055), .31, "steel", n=26)
    for i in range(8): a = (i+.5)/8*math.tau; b.cyl((x+math.cos(a)*.255, y+math.sin(a)*.255, z+.48), (x+math.cos(a)*.255, y+math.sin(a)*.255, z+.68), .025, "bare", n=6)
    b.cyl((x, y+.23, z), (x, y+.42, z), .20, "grey", n=20); [b.cyl((x, y+w, z), (x, y+w+.05, z), .30, "steel", n=26) for w in (.42, .48)]; b.pipe([(x, y+.5, z), (x, y+.98, z), (x, y+.98, .2)], .16, "steel", False); b.cyl((x, y+.98, .30), (x, y+.98, .38), .28, "steel", n=22)
    w = z+1.25; b.cyl((x, y, w-.24), (x, y, w+.24), .25, "grey", n=22); [b.cyl((x, y, w+e*.24-.03), (x, y, w+e*.24+.03), .32, "steel", n=24) for e in (-1, 1)]; b.cyl((x+.2, y, w), (x+.60, y, w), .09, "grey", n=14); b.cyl((x+.6, y, w), (x+.78, y, w), .028, "bare", n=8)
    r = [V((x+.74, y+math.cos(i/18*math.tau)*.25, w+math.sin(i/18*math.tau)*.25)) for i in range(18)]; [b.cyl(r[i], r[(i+1) % 18], .024, "steel", n=6, cap=False) for i in range(18)]; [b.cyl(r[i], (x+.74, y, w), .018, "steel", n=6) for i in (0, 6, 12)]
    b.cyl((x+.17, y-.0, z+.40), (x+.36, y, z+.40), .018, "bare", n=6); b.cyl((x+.36, y, z+.40), (x+.36, y, z+.50), .018, "bare", n=6); b.cyl((x+.34, y, z+.60), (x+.40, y, z+.60), .10, "bare", n=20); b.cyl((x+.40, y, z+.60), (x+.404, y, z+.60), .085, "white", n=20); b.box((x+.408, y+.02, z+.62), (.004, .012, .09), "dark", 0, Matrix.Rotation(-.6, 3, "X").to_quaternion())
    b.text("P2", (x+.545, y-1.55, z+.13), .20, (0, 1, 0), (0, 0, 1), "white")
@model
def Retort(b):
    x, y = base(b, 2, 2); b.tank((-1.6, -2.6, 3.6), (-1.6, 2.6, 3.6), 2.2, "foil", 4)
    for k in (-2, 2): b.box((-1.6, k, 1.2), (3.2, .3, 1.8), "grey", .04)
    b.cyl((3.0, -2.6, .4), (3.0, -2.6, 6.6), .95, "white"); b.cyl((3.0, -2.6, 6.6), (3.0, -2.6, 7.4), .95, "steel", r2=.3); b.pipe([(-1.6, -2.0, 5.7), (-1.6, -2.0, 7.0), (3.0, -2.0, 7.0), (3.0, -2.0, 6.0)], .2, "steel"); b.pipe([(3.0, 3.0, 1.75), (3.0, 3.0, 3.4), (.4, 3.0, 3.4), (.4, 2.2, 3.4)], .18, "orange"); pump(b, 3.0, 3.0); b.lamp((3, -3.9, 5.4), (0, .2, -.95)); port(b, 0, -y, 0, -1)
@model
def Electrolyser(b):
    x, y = base(b, 2, 2); b.box((-2.6, 0, 1.9), (3.6, 9.2, 2.9), "white", .1); b.panels((-2.6, 0, 1.9), (3.6, 9.2, 2.9), "x-", 6, 2); b.panels((-2.6, 0, 1.9), (3.6, 9.2, 2.9), "z+", 2, 6, "steel")
    for i in range(12): b.box((.2, -4.1+i*.74, 2.0), (1.5, .52, 2.6), "dark" if i % 3 else "steel", .03)
    for k in (-1, 1): b.tank((3.3, k*2.5, 2.2), (3.3, k*2.5, 5.6), 1.35, "orange" if k > 0 else "white", 3); b.pipe([(3.3, k*2.5, 6.1), (3.3, k*2.5, 7.0), (.2, k*2.5, 7.0), (.2, k*2.5, 3.3)], .14); b.cyl((3.3, k*2.5, .35), (3.3, k*2.5, 1.6), .9, "grey")
    b.cyl((-3.4, 0, 3.4), (-3.4, 0, 5.2), .5, "steel"); b.lamp((-1, -4.8, 4.2), (0, -.3, -.9)); port(b, -2.6, -y, 0, -1)
@model
def Smelter(b):
    x, y = base(b, 3, 2); b.cyl((-3.4, 0, .4), (-3.4, 0, 1.4), 3.6, "grey"); b.cyl((-3.4, 0, 1.4), (-3.4, 0, 6.2), 3.2, "steel", n=48); b.cyl((-3.4, 0, 6.2), (-3.4, 0, 7.8), 3.2, "dark", r2=1.7, n=48)
    for z in (1.7, 3.2, 4.7, 6.1): b.cyl((-3.4, 0, z), (-3.4, 0, z+.22), 3.38, "grey", n=48)
    for i in range(16): a = i/16*math.tau; b.box((-3.4+math.cos(a)*3.32, math.sin(a)*3.32, 3.9), (.16, .16, 4.4), "grey", .02, Matrix.Rotation(a, 3, "Z").to_quaternion())
    b.cyl((-3.4, 0, 7.75), (-3.4, 0, 7.8), 1.42, "hot"); b.cyl((-3.4, 0, 7.6), (-3.4, 0, 8.35), 1.78, "steel", cap=False); b.cyl((-3.4, 0, 8.34), (-3.4, 0, 8.42), 1.80, "dark", r2=1.62, cap=False)
    for i in range(3): a = i/3*math.tau+.5; b.cyl((-3.4+math.cos(a)*.75, math.sin(a)*.75, 7.7), (-3.4+math.cos(a)*.75, math.sin(a)*.75, 11.2), .20, "dark", n=16); b.cyl((-3.4+math.cos(a)*.75, math.sin(a)*.75, 11.0), (-3.4+math.cos(a)*.75, math.sin(a)*.75, 11.5), .30, "steel", n=16); b.pipe([(-3.4+math.cos(a)*.75, math.sin(a)*.75, 11.5), (-1.6, 1.2+i*.35, 11.6), (1.0, 3.6+i*.35, 6.5), (3.6+i*.6, 4.2, 3.2)], .09, "dark", False)
    for z in (2.4, 3.9, 5.4): b.pipe([(-3.4+3.5*math.cos(t), 3.5*math.sin(t), z) for t in [k*math.tau/28 for k in range(4, 26)]], .10, "bare", False)
    for k in (-1, 1): b.box((-6.3, k*1.1, 4.2), (.10, .10, 7.6), "steel", .02)
    for i in range(13): b.box((-6.3, 0, .9+i*.58), (.08, 2.2, .06), "steel", 0)
    b.box((1.0, 0, 1.6), (2.4, 1.6, .5), "steel", .05); b.box((1.1, 0, 1.88), (2.1, .55, .06), "hot", 0)
    for i in range(5): b.box((3.4+i*1.05, 0, 1.1), (.8, 3.0, 1.0), "dark", .05); b.box((3.4+i*1.05, 0, 1.62), (.42, 2.4, .05), "hot" if i < 2 else "steel", 0)
    b.box((5.6, 4.2, 1.8), (5.0, 2.6, 2.7), "white", .1)
    for i in range(7): b.box((3.5+i*.7, 4.2, 3.22), (.34, 2.2, .14), "dark", .02)
    for i in range(3): b.box((4.1+i*1.5, 2.86, 2.0), (1.1, .06, 1.7), "grey", .02); b.box((4.5+i*1.5, 2.80, 2.0), (.06, .08, .4), "steel", .01)
    for i in range(9): b.box((1.9+i*.68, -4.4, 2.80), (.08, 1.5, .12), "steel", .01)
    b.pipe([(1.9, -4.4, 2.2), (.9, -4.4, 2.2), (.4, -3.0, 2.2), (-.9, -2.2, 2.2)], .22, "steel"); b.cyl((3.2, -4.4, 2.75), (3.2, -4.4, 3.5), .34, "steel", n=20); b.cyl((6.0, -4.4, 2.75), (6.0, -4.4, 3.2), .5, "dark", n=24)
    b.panels((5.6, 4.2, 1.8), (5, 2.6, 2.7), "y+", 4, 2); b.box((4.6, -4.4, 1.6), (6.0, 1.6, 2.3), "orange", .08); b.pipe([(-.4, 4.2, 5), (2.2, 4.2, 5), (3.4, 4.2, 3)], .32); b.frame(1.6, 1.6, .3, 9.4, .22); b.box((.9, 0, 9.7), (6.4, .34, .44), "yellow", .04); b.box((.9, 0, 9.42), (6.4, .7, .08), "yellow", .02); b.box((2.6, 0, 9.9), (1.0, 1.1, .5), "dark", .05); b.cyl((2.6, 0, 6.2), (2.6, 0, 9.7), .035, "steel", n=8); b.cyl((2.6, 0, 5.2), (2.6, 0, 6.2), .55, "dark", r2=.72, n=24); b.lamp((2, -3, 7.6), (.3, .2, -.9)); b.lamp((2, 3, 7.6), (.3, -.2, -.9)); port(b, -3, -y, 0, -1)
@model
def GlassFurnace(b):
    x, y = base(b, 2, 2); b.box((-1.6, 0, 2.5), (5.0, 6.4, 3.8), "block", .12)
    for i in range(6): b.box((-1.6, -2.7+i*1.08, 2.5), (5.3, .2, 4.1), "steel", .02)
    b.box((.95, 0, 2.2), (.12, 2.0, .8), "hot", 0); b.box((3.3, 0, 1.4), (2.6, 3.4, .3), "steel", .04)
    for i in range(7): b.cyl((2.2+i*.38, -1.6, 1.7), (2.2+i*.38, 1.6, 1.7), .14, "steel", n=12)
    b.box((3.3, 0, 1.9), (2.0, 2.4, .06), "glass", 0); b.cyl((-1.6, 1.6, 4.4), (-1.6, 1.6, 8.2), .7, "steel"); b.cyl((-1.6, -1.6, 4.4), (-1.6, -1.6, 7.2), .7, "steel"); b.pipe([(-1.6, -1.6, 7.2), (-1.6, 1.6, 7.2)], .34, "orange"); b.box((3, 4.2, 1.5), (3.6, 2, 2), "white", .08); port(b, -1, -y, 0, -1)
@model
def SinterPress(b):
    x, y = base(b, 2, 2)
    for i in (-1, 1):
        for j in (-1, 1): b.cyl((i*2.2, j*2.2, .4), (i*2.2, j*2.2, 7.6), .38, "steel"); b.cyl((i*2.2, j*2.2, 7.6), (i*2.2, j*2.2, 8.0), .62, "orange", n=6)
    b.box((0, 0, 6.8), (6.0, 6.0, 1.3), "orange", .14); b.box((0, 0, 1.2), (6.0, 6.0, 1.5), "grey", .14); b.cyl((0, 0, 4.2), (0, 0, 7.4), 1.25, "steel"); b.box((0, 0, 3.9), (4.0, 4.0, .7), "steel", .06); b.box((0, 0, 2.6), (3.0, 3.0, 1.2), "block", .03)
    for i in range(3):
        for j in range(3): b.box((4.4, -3.6+i*1.6, .85+j*.95), (1.2, 1.4, .85), "block", .03)
    b.pipe([(0, 0, 7.9), (0, 0, 8.7), (0, 4.4, 8.7), (0, 4.4, 1)], .2); b.box((-1, 4.6, 1.2), (4, 1.2, 1.7), "white", .06); port(b, -x, 0, -1, 0)
@model
def PolymerReactor(b):
    x, y = base(b, 2, 3)
    for i, (px, py, r, h) in enumerate(((-2.4, -4.6, 1.9, 8.2), (-2.4, 0, 1.5, 11.6), (-2.4, 4.4, 1.7, 9.4))): b.tank((px, py, 2.4), (px, py, h), r, "white" if i != 1 else "foil", 5); b.cyl((px, py, .35), (px, py, 1.9), r*.9, "grey")
    b.pipe([(-2.4, -4.6, 8.9), (-2.4, -4.6, 12.8), (-2.4, 0, 12.8), (-2.4, 0, 12)], .2); b.pipe([(-2.4, 0, 6), (1.2, 0, 6), (1.2, 4.4, 6), (-1, 4.4, 6)], .18, "orange"); b.pipe([(2.6, -6.5, 1.4), (2.6, 6.5, 1.4)], .26); b.pipe([(3.3, -6.5, 1.4), (3.3, 6.5, 1.4)], .18, "white")
    b.frame(1.2, 1.2, .3, 5.6, .16); b.box((2.8, 0, 2.2), (2.6, 5.0, .12), "dark", .01); b.rail([(4.1, -2.5), (4.1, 2.5), (1.5, 2.5)], 2.2); b.box((3, -4, 2.6), (2.4, 2.2, 1.6), "white", .08); b.lamp((0, 0, 9.6), (.4, 0, -.9)); port(b, 0, -y, 0, -1)
@model
def Separator(b):
    x, y = base(b, 3, 3)
    for i in range(3):
        for j in range(3): px, py = -5.4+i*3.4, -5.2+j*3.6; b.cyl((px, py, .4), (px, py, 1.3), 1.35, "grey"); b.cyl((px, py, 1.3), (px, py, 6.4), 1.2, "white" if (i+j) % 2 else "steel"); b.cyl((px, py, 6.4), (px, py, 7.1), 1.2, "steel", r2=.35); b.pipe([(px, py, 7.0), (px, py, 7.9)], .13)
    for j in range(3): b.pipe([(-5.4, -5.2+j*3.6, 7.9), (4.6, -5.2+j*3.6, 7.9)], .17, "orange")
    b.pipe([(4.6, -5.2, 7.9), (4.6, 6, 7.9), (4.6, 6, 3)], .26); b.box((5.7, 2.4, 2.4), (4.0, 9.0, 3.8), "white", .12); b.panels((5.7, 2.4, 2.4), (4, 9, 3.8), "x+", 6, 2); b.box((7.73, 5.4, 2.6), (.08, 1.4, 1.0), "lamp", 0); b.lamp((0, -7, 6), (0, .3, -.9)); port(b, 0, -y, 0, -1)
@model
def Fabricator(b):
    x, y = base(b, 3, 2); b.box((0, 1.2, 3.2), (15.6, 7.6, 5.6), "white", .16); b.panels((0, 1.2, 3.2), (15.6, 7.6, 5.6), "y+", 9, 3); b.panels((0, 1.2, 3.2), (15.6, 7.6, 5.6), "z+", 8, 4); b.box((0, -2.65, 2.6), (12.2, .1, 2.8), "glass", 0)
    for i in range(7): b.box((-6.1+i*2.03, -2.72, 2.6), (.16, .14, 3.0), "steel", .02)
    b.box((0, -2.9, 4.5), (13, .7, .35), "orange", .05)
    for i in range(-2, 3): b.lamp((i*2.6, -3.0, 4.3), (0, -.2, -.98))
    b.cyl((-5, 2.5, 6), (-5, 2.5, 7.6), .8, "steel"); b.cyl((-3, 2.5, 6), (-3, 2.5, 7.2), .6, "steel"); b.box((3.8, 2, 6.7), (5, 3.4, 1.2), "grey", .08); b.panels((3.8, 2, 6.7), (5, 3.4, 1.2), "z+", 3, 2, "dark"); b.box((0, -4.2, .9), (11, 1.6, 1), "steel", .05); port(b, -7, -y, 0, -1)
@model
def Assembly(b):  # open gantry: the thing being built is visible
    x, y = base(b, 3, 3)
    for i in (-1, 0, 1):
        for k in (-1, 1): b.box((i*7.4, k*7.4, 4.8), (.5, .6, 9.2), "grey", .05)
        b.box((i*7.4, 0, 9.5), (.6, 15.4, .7), "grey", .06)
    for k in (-1, 1): b.box((0, k*7.4, 9.5), (15.4, .6, .7), "orange", .06)
    b.box((1.5, 0, 9.0), (1.4, 14.6, .8), "yellow", .08); b.box((1.5, 1.6, 8.4), (1.8, 1.8, .9), "white", .08); b.cyl((1.5, 1.6, 4.6), (1.5, 1.6, 8), .2, "steel"); b.box((1.5, 1.6, 4.4), (1.0, .8, .5), "dark", .05)
    b.box((0, 0, .9), (8, 6, 1.0), "steel", .08); b.cyl((-2.6, 0, 2.6), (2.6, 0, 2.6), 1.15, "foil"); b.cyl((2.6, 0, 2.6), (3.7, 0, 2.6), 1.15, "grey", r2=.7)
    for k in (-1, 1): b.box((k*5.6, k*4.6, 1.8), (2.6, 4, 2.9), "white", .1); b.panels((k*5.6, k*4.6, 1.8), (2.6, 4, 2.9), "x+" if k > 0 else "x-", 3, 2); b.cyl((k*4.6, -k*3.2, .5), (k*4.6, -k*3.2, 2.2), .55, "orange"); b.pipe([(k*4.6, -k*3.2, 2.2), (k*4.2, -k*2.6, 4.2), (k*2.2, -k*1.2, 3.6)], .24, "white", False)
    for i in (-1, 1):
        for k in (-1, 1): b.lamp((i*4, k*7.0, 9.0), (0, -k*.5, -.85))
    port(b, -x, -4, -1, 0)
@model
def Hangar(b):
    x, y = base(b, 3, 3); b.box((0, 7.3, 3.4), (16.4, .8, 6.2), "white", .1)
    for i in range(5): b.box((-7.6+i*3.8, .4, 3.4), (.5, 13.6, 6.2), "white", .08)
    b.box((0, .4, 6.8), (16.6, 14.6, .6), "white", .1); b.panels((0, .4, 6.8), (16.6, 14.6, .6), "z+", 8, 6); b.box((0, -6.8, 6.3), (16.6, .5, .9), "orange", .06)
    for i in range(4):
        cx = -5.7+i*3.8; b.lamp((cx, -5.6, 6.3), (0, .2, -.97))
        if i != 2: b.box((cx, -2.4, 1.6), (1.6, 2.4, 1.0), "white", .2); b.cyl((cx-1.1, -3.6, 1.6), (cx-1.1, -1.4, 1.6), .28, "steel"); b.cyl((cx+1.1, -3.6, 1.6), (cx+1.1, -1.4, 1.6), .28, "steel"); b.ball((cx, -3.8, 1.7), .3, "glass"); b.box((cx, -2.4, .7), (1.8, 1.4, .5), "grey", .05)
    b.box((0, -8, .5), (14, 1.0, .1), "yellow", 0)
@model
def MassDriver(b):
    for i in range(16): p = -14+i*1.87; b.cyl((p, 0, 2.2+p*.03), (p+.6, 0, 2.2+p*.03), 1.25, "orange" if i % 4 == 0 else "steel", n=32, cap=True); b.box((p+.3, 0, .8), (.4, 1.6, 1.6), "grey", .04); b.box((p+.3, 1.5, 2.2), (.7, .5, .9), "dark", .04)
    b.cyl((-14.4, 0, 1.75), (15, 0, 2.65), .82, "white", n=32); b.box((-13.6, 0, 1.8), (2.4, 3.6, 3.2), "white", .1)
    for k in (-1, 1): b.cyl((-14, k*1.7, .8), (14, k*1.7, .8), .14, "steel", n=10)
@model
def AutoCutter(b):
    x, y = base(b, 2, 2); b.cyl((0, 0, .4), (0, 0, 2.0), 2.4, "grey"); b.cyl((0, 0, 2.0), (0, 0, 2.6), 2.0, "orange"); b.box((0, 0, 4.0), (2.2, 2.6, 2.8), "white", .14)
    for k in (-1, 1): b.box((2.0, k*1.0, 6.2), (5.2, .4, .8), "white", .08, Matrix.Rotation(-.5, 3, "Y").to_quaternion()); b.cyl((.4, k*1.45, 3.6), (3.2, k*1.45, 6.6), .16, "steel")
    b.cyl((4.4, -1.4, 7.4), (4.4, 1.4, 7.4), .6, "steel"); b.cyl((4.4, 0, 7.4), (6.0, 0, 4.4), .55, "white"); b.cyl((6.0, 0, 4.4), (6.5, 0, 3.4), .42, "dark", r2=.25); b.box((-3.4, 0, 1.6), (2, 6, 2.4), "white", .08); b.panels((-3.4, 0, 1.6), (2, 6, 2.4), "x-", 4, 2); port(b, 0, -y, 0, -1)
@model
def Reactor(b):
    x, y = base(b, 3, 3); b.cyl((0, 0, .4), (0, 0, 2.2), 6.2, "block", n=64); b.cyl((0, 0, 2.2), (0, 0, 7.0), 4.4, "white", n=64); b.ball((0, 0, 7.0), 4.4, "white", (1, 1, .55)); b.cyl((0, 0, 9.2), (0, 0, 10.4), 1.5, "steel")
    for i in range(12): a = i/12*math.tau; b.box((math.cos(a)*4.6, math.sin(a)*4.6, 4.6), (.35, .5, 4.8), "grey", .04, Matrix.Rotation(a, 3, "Z").to_quaternion())
    for i in range(4): a = (i+.5)/4*math.tau; c, s = math.cos(a), math.sin(a); b.pipe([(c*4.2, s*4.2, 6), (c*7.2, s*7.2, 6), (c*7.2, s*7.2, 1)], .42, "steel"); b.box((c*7.4, s*7.4, 1.2), (1.8, 1.8, 1.6), "orange", .1)
    for i in range(3): b.cyl((math.cos(i*2.1)*.8, math.sin(i*2.1)*.8, 10.4), (math.cos(i*2.1)*.8, math.sin(i*2.1)*.8, 12.2), .2, "steel")
@model
def Net(b):
    for y in (-5.4, 0, 5.4): b.box((0, y, 5), (.35, .35, 10), "grey", .04); b.box((0, y, .12), (1.8, 1.0, .24), "steel", .03); b.cyl((0, y, 8), (1.9, y, .3), .06, "steel", n=8)
    for i in range(37): y = -5.4+i*.3; b.cyl((-.2, y, .8), (-.2, y, 9.8), .018, "steel", n=5)
    for i in range(31): z = .8+i*.3; b.cyl((-.2, -5.4, z), (-.2, 5.4, z), .018, "steel", n=5)
    for z in (.7, 5.2, 9.9): b.cyl((-.2, -5.5, z), (-.2, 5.5, z), .09, "orange", n=10)
@model
def Wall(b):  # spaced plates: the first breaks the grain up, the second catches the spray
    for k, t, m in ((-1.0, .07, "steel"), (0, .10, "white"), (1.1, .5, "block")):
        for i in range(6): b.box((-7.4+i*2.95, k, 3.4), (2.82, t, 5.8), m, .02)
    for i in range(7): b.box((-8.8+i*2.95, .1, 3.3), (.18, 2.6, 6.4), "grey", .03)
    b.box((0, .1, .2), (17.6, 3, .4), "grey", .04)
@model
def Fence(b):
    b.box((0, 0, .3), (2.2, 2.2, .6), "grey", .06); b.cyl((0, 0, .6), (0, 0, 7.4), .16, "white")
    for i in range(6): b.cyl((0, 0, 1.6+i), (0, 0, 1.75+i), .42, "dark")
    for a in range(4): c, s = math.cos(a*math.pi/2), math.sin(a*math.pi/2); [b.cyl((0, 0, z), (c*2.7, s*2.7, z), .03, "steel", n=6) for z in (2.2, 3.7, 5.2, 6.7)]
    b.cyl((0, 0, 7.4), (0, 0, 7.6), .3, "red")
@model
def Vault(b):
    x, y = base(b, 2, 2)
    for i in range(5): b.box((0, 0, 1.0+i*1.05), (9.6-i*.9, 9.6-i*.9, 1.0), "block", .08)
    b.box((0, -4.6, 1.8), (3.0, 1.6, 2.9), "steel", .1); b.box((0, -5.44, 1.8), (2.2, .1, 2.2), "orange", .05); b.box((0, -5.1, 3.5), (1.2, .1, .16), "lamp", 0); b.cyl((0, 0, 5.6), (0, 0, 8.4), .12, "steel"); port(b, x, 0, 1, 0)
@model
def Watch(b):
    b.box((0, 0, .25), (3, 3, .5), "grey", .06); b.frame(.8, .8, .4, 9.6, .14); b.box((0, 0, 9.9), (2.6, 2.6, .3), "dark", .03); b.rail([(-1.25, -1.25), (1.25, -1.25), (1.25, 1.25), (-1.25, 1.25), (-1.25, -1.25)], 10.0, 1); b.cyl((0, 0, 10), (0, 0, 11.2), .25, "white"); b.ladder(0, -.95, .4, 10)
    g = bmesh.ops.create_cone(b.bm, cap_ends=False, segments=32, radius1=.2, radius2=1.5, depth=.6)["verts"]; bmesh.ops.transform(b.bm, matrix=Matrix.Translation((0, -.2, 11.8)) @ Matrix.Rotation(1.0, 4, "X"), verts=g); fs = list({f for v in g for f in v.link_faces}); b.add(g, "white", True); bmesh.ops.solidify(b.bm, geom=fs, thickness=.05); b.cyl((0, -.2, 11.8), (0, -1.2, 12.4), .05, "steel", n=8); b.cyl((1, 1, 10), (1, 1, 11.6), .06, "steel", n=8); b.ball((1, 1, 11.65), .12, "red")
@model
def Decoy(b):
    b.box((0, 0, 1.6), (4.2, 3.4, 2.6), "orange", .1)
    for i in (-1, 1): [b.box((i*2.0, j*1.6, 1.6), (.3, .3, 2.9), "steel", .03) for j in (-1, 1)]
    b.panels((0, 0, 1.6), (4.2, 3.4, 2.6), "y-", 2, 1, "white"); b.cyl((1.4, 1, 2.9), (1.4, 1, 4.2), .04, "steel", n=6); b.ball((1.4, 1, 4.25), .1, "red")
@model
def Deck(b):  # one cell of the platform: grating on a truss
    for i in (-1, 1):
        for j in (-1, 1):
            b.box((i*1.44, j*1.44, -.06), (2.80, 2.80, .12), "deck", .025)
            for u in (-1, 1):
                for v in (-1, 1): b.cyl((i*1.44+u*1.25, j*1.44+v*1.25, -.01), (i*1.44+u*1.25, j*1.44+v*1.25, .015), .055, "steel", n=8)
    for k in (-1, 1): b.box((k*2.92, 0, -.25), (.16, 6, .42), "grey", .02); b.box((0, k*2.92, -.25), (6, .16, .42), "grey", .02)
    for i in (-1, 1):
        for j in (-1, 1): b.cyl((i*2.9, j*2.9, -.4), (0, 0, -3), .08, "grey", n=8)
    b.ball((0, 0, -3), .2, "steel"); b.cyl((-3, 0, -3), (3, 0, -3), .1, "grey", n=8); b.cyl((0, -3, -3), (0, 3, -3), .1, "grey", n=8)
@model
def Pad(b):  # where the ship lands: 30 m across
    b.cyl((0, 0, -.8), (0, 0, 0), 15, "grey", n=64); b.cyl((0, 0, 0), (0, 0, .03), 14.4, "deck", n=64)
    for i in range(24):  # rim lights: a steel puck bolted down, a guard over it, one small lens to each side
        a = i/24*math.tau; c = V((math.cos(a)*14.6, math.sin(a)*14.6, .03)); d = V((-math.sin(a), math.cos(a), 0)); b.cyl(c, c+V((0, 0, .05)), .24, "steel", n=20); b.cyl(c+V((0, 0, .05)), c+V((0, 0, .15)), .15, "grey", n=16); b.cyl(c+V((0, 0, .15)), c+V((0, 0, .18)), .15, "steel", r2=.09, n=16)
        if i % 2: [b.cyl(c+d*k*.12+V((0, 0, .10)), c+d*k*.156+V((0, 0, .10)), .034, "lamp", n=10) for k in (-1, 1)]
        for k in (-1, 1): q = V((math.cos(a), math.sin(a), 0)); b.pipe([c+q*k*.10-d*.22, c+q*k*.10-d*.22+V((0, 0, .22)), c+q*k*.10+d*.22+V((0, 0, .22)), c+q*k*.10+d*.22], .014, "yellow", False)
    P_ = random.Random(31); k = b.slot("yellow")
    for i in range(3):  # three marks to set down by. Paint, not planks: it lies on the coating, and boots and feet have taken it off in flakes, most of all at the ends
        M = Matrix.Rotation(i/3*math.tau, 4, "Z") @ Matrix.Translation((7, 0, .034)); nx, ny = 125, 12; g = [[b.bm.verts.new(M @ V(((x/nx-.5)*5+(P_.uniform(-.016, .016) if 0 < x < nx else P_.uniform(-.006, .006)), (y/ny-.5)*.5+(P_.uniform(-.016, .016) if 0 < y < ny else P_.uniform(-.004, .004)), 0))) for y in range(ny+1)] for x in range(nx+1)]
        for x in range(nx):
            for y in range(ny):
                e = max(abs((x+.5)/nx-.5)*2, .55*abs((y+.5)/ny-.5)*2); w = noise.noise(V((x*.12+i*9, y*.3, 3.1)))*.5+noise.noise(V((x*.42, y*.62+i*7, 8.2)))*.3+noise.noise(V((x*1.1, y*1.3, i*5.5)))*.2
                if w+e*.42 < .50: b.bm.faces.new((g[x][y], g[x+1][y], g[x+1][y+1], g[x][y+1])).material_index = k
    for k in (-1, 1): b.pipe([(k*13, 6, -.5), (k*13, 6, 2.2), (k*11, 6, 2.6)], .28, "white")
@model
def Hab(b):  # the lived-in end: warm windows against all that grey
    b.tank((-11, 0, 5), (11, 0, 5), 4.6, "white", 7)
    for k in (-1, 1):
        for i in range(11): px = -10+i*2; [b.box((px, k*4.52, 6.3+j*.39), (1.15, .62, .12), "steel", .03) for j in (-1, 1)]; [b.box((px+j*.512, k*4.52, 6.3), (.125, .62, .68), "steel", .03) for j in (-1, 1)]; b.box((px, k*4.60, 6.3), (.92, .04, .68), ("room", R.random())[0], 0); [b.cyl((px+j*.51, k*4.82, 6.3+l*.385), (px+j*.51, k*4.85, 6.3+l*.385), .028, "bare", n=6) for j in (-1, 1) for l in (-1, 1)]  # a deep frame with the glass set back in it. Which rooms are lit is up to the material
        for i in range(4): b.box((-9+i*6, k*3.2, 1.2), (.6, .6, 2.6), "grey", .05)
    b.cyl((3, 0, 9), (3, 0, 12), 2.6, "white"); b.ball((3, 0, 12), 2.5, "glass", (1, 1, .7)); b.cyl((3, 0, 11.8), (3, 0, 12.1), 2.75, "orange")
    for i in range(12): a = i/12*math.tau; b.box((3+math.cos(a)*2.45, math.sin(a)*2.45, 12.8), (.1, .1, 1.5), "steel", .01, Matrix.Rotation(a, 3, "Z").to_quaternion())
    b.pipe([(-8, 0, 9.4), (-8, 0, 14.5)], .14); b.cyl((-8, 0, 14.5), (-8, 0, 14.8), .16, "red"); b.cyl((-14.6, 0, 4.2), (-12, 0, 4.2), 1.5, "steel"); b.box((-14.9, 0, 4.2), (.3, 2.4, 2.4), "orange", .1); b.rail([(-10, -1), (-1, -1)], 9.5); b.rail([(-10, 1), (-1, 1)], 9.5)
@model
def PadBase(b):  # what stays put of the cradle that holds the Wren: four shoes and the foot of the feed mast. Origin on the pad, ship's nose along X
    for x in (-2.6, 2.7):
        for s in (-1, 1): b.box((x, s*2.35, .09), (1.1, .9, .18), "steel", .02); [b.cyl((x+i*.42, s*2.35+j*.32, .18), (x+i*.42, s*2.35+j*.32, .25), .05, "dark", n=8) for i in (-1, 1) for j in (-1, 1)]; [b.box((x+k*.24, s*2.35, .26), (.07, .34, .26), "steel", .01) for k in (-1, 1)]; b.cyl((x-.34, s*2.35, .27), (x+.34, s*2.35, .27), .06, "bare", n=12)
    b.box((3.9, -4.1, .12), (1.3, 1.3, .24), "steel", .03); b.cyl((3.9, -4.1, .24), (3.9, -4.1, .34), .34, "bare", n=24)
    for i, m in enumerate(("dark", "orange", "steel")): b.pipe([(3.72+i*.18, -3.75, .5), (3.72+i*.18, -3.6, .10), (3.9+i*.18, -3.1, .06), (5.6+i*.16, -3.0-i*.12, .06)], .045, m, flange=False)
@model
def PadShoe(b):  # the pad is 30 m across and the Auk stands 32 m wide over her forward feet: two round plates on arms off the rim take them. Origin on the pad, ship's nose along X
    for s in (-1, 1):
        c = V((16.07, s*10.24, 0)); r = c.normalized(); t = V((-r.y, r.x, 0)); q = Matrix.Rotation(math.atan2(r.y, r.x), 3, "Z").to_quaternion(); root = r*14.75
        b.cyl(c+V((0, 0, -.42)), c+V((0, 0, 0)), 3.0, "grey", n=48); b.cyl(c, c+V((0, 0, .03)), 2.85, "deck", n=48); b.cyl(c+V((0, 0, -.62)), c+V((0, 0, -.42)), 1.5, "steel", n=24)
        for k in (-1, 1):  # two box beams from the rim, deeper at the root, with a bolted foot on the pad's edge
            a0, a1 = root+t*k*.95+V((0, 0, -.44)), c+t*k*.95-r*1.2+V((0, 0, -.55)); m = (a0+a1)/2; L = (a1-a0).length; b.box(m, (L, .34, .46), "grey", .02, q); b.box(a0+r*.9+V((0, 0, -.22)), (1.9, .30, .30), "grey", .02, q); b.box(root+t*k*.95+r*.06+V((0, 0, -.42)), (.10, .62, .70), "steel", .01, q)
            for j in range(4): h = root+t*(k*.95+(-.22 if j % 2 else .22))+r*.12+V((0, 0, -.22-.40*(j//2))); b.cyl(h, h+r*.05, .045, "dark", n=8)
            b.cyl(c+t*k*.95-r*1.2+V((0, 0, -.42)), c+t*k*.95-r*1.2+V((0, 0, -.36)), .12, "dark", n=10)
        for j in range(4): x = .35+j/3*(c.length-3.05-15.1); p0 = r*(15.1+x); b.box(p0+V((0, 0, -.50)), (.12, 2.2, .14), "steel", .01, q)  # ties between the beams, and a grating to walk out on
        m = r*(15.0+(c.length-2.85-15.0)/2); b.box(m+V((0, 0, -.02)), (c.length-2.85-15.0+.3, 1.1, .05), "deck", 0, q); e0, e1 = r*14.9, c-r*2.8
        for k in (-1, 1): b.rail([tuple((e0+t*k*.6)[:2]), tuple((e1+t*k*.6)[:2])], 0)
        for k in (-1, 1):  # and what you see from outside: a beam to each flank of the plate, splayed along the rim, its top level with the deck
            a0, a1 = root+t*k*3.5+V((0, 0, -.30)), c+t*k*2.95-r*.2+V((0, 0, -.30)); d_ = a1-a0; qq = Matrix.Rotation(math.atan2(d_.y, d_.x), 3, "Z").to_quaternion(); b.box((a0+a1)/2, (d_.length+.3, .40, .56), "grey", .03, qq); b.box((a0+a1)/2+V((0, 0, .285)), (d_.length+.3, .52, .03), "steel", 0, qq); b.box((a0+a1)/2+V((0, 0, -.285)), (d_.length+.3, .52, .03), "steel", 0, qq)
            b.box(c+t*k*2.98+V((0, 0, -.25)), (1.5, .36, .46), "steel", .03, q); [b.cyl(c+t*k*3.17+r*e*.5+V((0, 0, -.25+f*.12)), c+t*k*3.21+r*e*.5+V((0, 0, -.25+f*.12)), .05, "dark", n=8) for e in (-1, 1) for f in (-1, 1)]
            g = (a0-V((0, 0, a0.z))).normalized(); b.box(g*15.04+V((0, 0, -.36)), (.10, 1.1, .74), "steel", .01, Matrix.Rotation(math.atan2(g.y, g.x), 3, "Z").to_quaternion()); [b.cyl(g*15.08+V((-g.y, g.x, 0))*e*.4+V((0, 0, -.36+f*.25)), g*15.13+V((-g.y, g.x, 0))*e*.4+V((0, 0, -.36+f*.25)), .05, "dark", n=8) for e in (-1, 1) for f in (-1, 1)]
            for u_ in (.3, .7): p0 = a0.lerp(a1, u_); p1 = r*(15.2+u_*.8)+t*k*.95+V((0, 0, -.44)); b.cyl(p0, p1, .07, "steel", n=8)
        for j in range(12): a = j/12*math.tau; h = c+V((math.cos(a)*2.72, math.sin(a)*2.72, .03)); b.cyl(h, h+V((0, 0, .04)), .07, "steel", n=8)
@model
def PadLatch(b):  # one post with its hook, seen from its hinge: it stands on the +Y side, leans in to the ship and falls back about X when it lets go
    p = V((0, 2.35, .27)); q = lambda *c: tuple(V(c)-p)
    b.cyl(q(0, 2.35, .20), q(0, 1.72, 2.30), .13, "white", r2=.10, n=16); b.cyl(q(0, 2.18, .75), q(0, 1.90, 1.70), .17, "steel", n=16); b.cyl(q(.95, 2.35, .27), q(0, 1.82, 1.95), .055, "steel", n=10); b.box(q(0, 2.33, .30), (.40, .26, .30), "steel", .03)
    b.box(q(0, 1.62, 2.44), (.50, .44, .34), "orange", .05); [b.box(q(k*.20, 1.32, 2.48), (.09, .34, .26), "steel", .02) for k in (-1, 1)]; b.cyl(q(-.27, 1.24, 2.50), q(.27, 1.24, 2.50), .035, "steel", n=10); b.box(q(0, 1.62, 2.64), (.12, .12, .07), "lamp", 0); b.pipe([q(.12, 2.42, .30), q(.13, 2.0, 1.3), q(.12, 1.74, 2.25)], .03, "dark")
    for z in (.62, .82): y = 2.35-(z-.2)*.3; b.cyl(q(0, y+.012, z), q(0, y-.024, z+.08), .134, "yellow", n=16)
@model
def PadFeed(b):  # the mast that fills her tanks, from its bearing up. The arm points along +Y, over the ship, and swings aside
    b.cyl((0, 0, 0), (0, 0, 3.96), .20, "white", r2=.16, n=18); b.box((0, 0, .86), (.62, .5, .9), "orange", .04); b.box((0, 1.35, 4.01), (.26, 2.9, .30), "white", .03); b.box((0, 2.68, 3.96), (.44, .34, .46), "steel", .03); b.cyl((0, 0, 3.7), (0, 0, 4.24), .24, "steel", n=18)
    for i, m in enumerate(("dark", "orange", "steel")): b.pipe([(-.18+i*.18, .22, .16), (-.20+i*.19, .28, 3.56), (-.16+i*.17, 1.0, 3.71-i*.06), (-.14+i*.15, 1.9, 3.44-i*.08), (-.12+i*.12, 2.70, 3.78)], .045, m)
def shoes(b, w, h, z=.05):  # clamps that lock a load to the deck: nothing stays where you put it out here
    for i in (-1, 1):
        for j in (-1, 1): b.box((i*w/2, j*h/2, z), (.34, .24, z*2), "steel", .015); b.cyl((i*w/2, j*h/2, z*2), (i*w/2, j*h/2, z*2+.09), .055, "orange", n=8)
@model
def DkBags(b):  # sacks of sinter feed, strapped down on a pallet
    b.box((0, 0, .14), (3.0, 2.2, .10), "steel", .01); [b.box((0, y, .06), (3.0, .16, .10), "steel", 0) for y in (-.9, 0, .9)]; shoes(b, 3.3, 1.9)
    for i, (x, y, z, m) in enumerate(((-.74, -.52, .66, "white"), (.74, -.52, .66, "white"), (-.74, .54, .66, "white"), (.74, .54, .66, "white"), (-.70, 0, 1.56, "white"))):
        w = .92+.03*(i % 3); g = bmesh.ops.create_uvsphere(b.bm, u_segments=20, v_segments=12, radius=1)["verts"]; r = random.Random(i)
        for v in g: c = v.co; f = lambda t, k: math.copysign(abs(t)**k, t); v.co = V((f(c.x, .42)*.66, f(c.y, .42)*.48, f(c.z, .55)*.46+.02*math.sin(c.x*9+i)*abs(c.y)))*w
        bmesh.ops.transform(b.bm, matrix=Matrix.Translation((x, y, z)) @ Matrix.Rotation(r.uniform(-.05, .05), 4, "Z"), verts=g); b.add(g, m, True); b.cyl((x, y, z+.40), (x, y, z+.50), .10, m, r2=.14, n=10); b.box((x, y-.45*w, z+.05), (.34, .012, .22), "yellow", 0)
    b.pipe([(-.74, -1.12, .16), (-.74, -1.03, .95), (-.72, -.46, 1.62), (-.72, -.30, 2.01), (-.72, .30, 2.01), (-.72, .48, 1.62), (-.74, 1.05, .95), (-.74, 1.12, .16)], .022, "orange", flange=False); b.pipe([(.74, -1.12, .16), (.74, -1.02, .92), (.74, -.70, 1.13), (.74, .72, 1.14), (.74, 1.04, .92), (.74, 1.12, .16)], .022, "orange", flange=False)
@model
def DkBin(b):  # a skip of offcuts waiting for the smelter
    for s in (-1, 1): b.box((0, s*.95, .80), (2.9, .06, 1.2), "orange", .01); b.box((s*1.45, 0, .80), (.06, 1.9, 1.2), "orange", .01); [b.box((x, s*1.0, .78), (.08, .06, 1.2), "steel", 0) for x in (-1.1, -.37, .37, 1.1)]; b.box((0, s*.97, 1.42), (3.02, .12, .09), "steel", .01); b.box((s*1.47, 0, 1.42), (.12, 2.0, .09), "steel", .01); b.cyl((s*1.5, -.5, 1.05), (s*1.72, -.5, 1.05), .05, "steel", n=8); b.cyl((s*1.5, .5, 1.05), (s*1.72, .5, 1.05), .05, "steel", n=8)
    b.box((0, 0, .18), (2.9, 1.9, .06), "steel", 0); shoes(b, 2.7, 1.6, .07); r = random.Random(8)
    for i in range(26): a = Matrix.Rotation(r.uniform(-.5, .5), 3, "X") @ Matrix.Rotation(r.uniform(-.5, .5), 3, "Y") @ Matrix.Rotation(r.random()*3, 3, "Z"); c = (r.uniform(-1.05, 1.05), r.uniform(-.6, .6), 1.0+r.uniform(-.15, .32)); b.box(c, (r.uniform(.4, 1.1), r.uniform(.08, .5), r.choice((.02, .02, .10))), r.choice(("bare", "steel", "steel", "dark", "white")), 0, a.to_quaternion())
    for y in (-.5, 0, .5): b.cyl((-1.45, y, 1.49), (1.45, y, 1.49), .014, "yellow", n=5)
    for x in (-.9, -.3, .3, .9): b.cyl((x, -.95, 1.50), (x, .95, 1.50), .014, "yellow", n=5)
@model
def DkPipes(b):  # stock for the next job: pipe and beam in a rack, lashed
    for x in (-1.7, 0, 1.7): b.box((x, 0, .16), (.14, 1.9, .14), "steel", .01); [b.box((x, y, .75), (.12, .10, 1.25), "steel", .01) for y in (-.9, .12, .9)]; b.box((x, 0, .05), (.4, 2.1, .06), "grey", 0)
    for j in range(4):
        for i in range(4-j % 2): y = -.74+i*.24+(j % 2)*.12; o = .12*math.sin(i*5+j*3); m = "bare" if (i+j) % 3 else "white"; b.cyl((-2.5+o, y, .345+j*.205), (2.5+o, y, .345+j*.205), .115, m, n=14, cap=False); [b.cyl((e*2.44+o, y, .345+j*.205), (e*2.50+o, y, .345+j*.205), .118, "dark", n=14) for e in (-1, 1)]
    for j in range(3):
        for i in range(2): y = .34+i*.34; z = .24+j*.30; o = .10*math.sin(i*3+j*7); [b.box((o, y, z+k*.12), (4.6, .24, .03), "steel", 0) for k in (0, 1, 2) if k != 1]; b.box((o, y, z+.12), (4.6, .03, .22), "steel", 0)
    for x in (-1.0, 1.0): b.box((x, 0, 1.24), (.07, 1.9, .02), "orange", 0); [b.box((x, y, .70), (.07, .02, 1.1), "orange", 0) for y in (-.95, .95)]
@model
def DkReel(b):  # line and power for whoever works outside, on a reel
    for s in (-1, 1): b.box((0, s*.52, .55), (.12, .08, 1.0), "steel", .01, Matrix.Rotation(s*0, 3, "X").to_quaternion()); b.box((0, s*.52, .06), (1.3, .20, .10), "steel", .01); b.cyl((0, s*.40, 1.0), (0, s*.44, 1.0), .72, "white", n=32); b.cyl((0, s*.44, 1.0), (0, s*.47, 1.0), .16, "steel", n=16); [b.cyl((math.cos(a)*.50, s*.39, 1+math.sin(a)*.50), (math.cos(a)*.50, s*.455, 1+math.sin(a)*.50), .10, "dark", n=12) for a in [i*math.tau/5 for i in range(5)]]
    for i in range(11): y = -.36+i*.072; b.cyl((0, y-.033, 1.0), (0, y, 1.0), .52, "orange", r2=.555, n=28, cap=False); b.cyl((0, y, 1.0), (0, y+.033, 1.0), .555, "orange", r2=.52, n=28, cap=False)
    pts = [(.50, .1, .80), (.72, .1, .35), (1.0, .14, .07)]+[(1.75+.55*math.cos(a)*(1-.02*i), .2+.55*math.sin(a)*(1-.02*i), .05+.022*(i//12)) for i in range(38) for a in [math.pi+i/12*math.tau]]
    [b.cyl(p, q, .034, "orange", n=6, cap=False) for p, q in zip(pts, pts[1:])]; b.box((1.75, .2, .10), (.09, 1.3, .03), "dark", 0); b.box((0, 0, .07), (.5, 1.0, .06), "steel", 0); b.cyl((0, .52, 1.0), (0, .70, 1.0), .03, "steel", n=8); b.box((0, .72, .88), (.04, .03, .30), "steel", 0); b.cyl((0, .72, .74), (0, .88, .74), .03, "dark", n=8)
@model
def DkPost(b):  # sockets for power, air and data, and a lamp to work by
    b.box((0, 0, .05), (.9, .9, .10), "steel", .02); b.box((0, 0, .75), (.46, .40, 1.3), "white", .04); b.box((.25, 0, .85), (.05, .32, .8), "grey", .01); [b.cyl((.26, y, z), (.34, y, z), .06, m, n=12) for y, z, m in ((-.08, 1.1, "orange"), (.08, 1.1, "dark"), (-.08, .88, "dark"), (.08, .88, "steel"))]; b.box((0, 0, 1.43), (.54, .48, .06), "steel", .01); b.cyl((0, 0, 1.45), (0, 0, 3.1), .05, "yellow", n=10); b.box((.12, 0, 3.12), (.42, .30, .10), "dark", .02); b.box((.14, 0, 3.06), (.32, .22, .03), "lamp", 0)
    b.pipe([(.34, -.08, 1.1), (.62, -.10, .95), (.70, -.2, .30), (1.1, -.5, .05), (2.0, -.55, .05), (2.7, -.2, .05)], .035, "orange", flange=False); b.pipe([(.34, .08, .88), (.55, .12, .70), (.62, .3, .12), (.9, .9, .05), (1.0, 2.0, .05)], .028, "dark", flange=False); b.box((-.24, 0, 1.0), (.03, .28, .36), "yellow", 0)
@model
def DkHatch(b):  # the way down to the truss under the deck, with a rail to hold
    b.box((0, 0, .04), (2.0, 2.0, .08), "steel", .01); b.box((0, 0, .11), (1.5, 1.5, .08), "white", .03); b.cyl((0, 0, .15), (0, 0, .22), .10, "steel", n=12); [b.cyl((.24*math.cos(a), .24*math.sin(a), .22), (.24*math.cos(a+.524), .24*math.sin(a+.524), .22), .022, "yellow", n=6) for a in [i*math.tau/12 for i in range(12)]]; [b.cyl((0, 0, .22), (.24*math.cos(a), .24*math.sin(a), .22), .018, "yellow", n=6) for a in (0, 2.09, 4.19)]
    for y in (-.5, .5): b.box((-.78, y, .13), (.22, .16, .12), "steel", .02)
    for k in (-1, 1): b.pipe([(.92, k*.85, .06), (.92, k*.85, 1.05), (.2, k*.85, 1.05), (.2, k*.85, .06)], .028, "yellow", flange=False)
    for i in range(10): b.box((-.9+i*.2, -1.06, .012), (.10, .12, .012), "yellow", 0); b.box((-.9+i*.2, 1.06, .012), (.10, .12, .012), "yellow", 0)
@model
def DkRail(b):  # nobody walks far without something to hold
    [b.cyl((x, 0, .02), (x, 0, 1.04), .028, "yellow", n=8) for x in (-2.7, -.9, .9, 2.7)]; [b.box((x, 0, .02), (.20, .20, .03), "steel", 0) for x in (-2.7, -.9, .9, 2.7)]; [b.cyl((-2.7, 0, z), (2.7, 0, z), .024, "yellow", n=8) for z in (.55, 1.04)]; b.box((.4, .0, .80), (.62, .02, .34), "white", 0); b.box((.4, -.012, .80), (.5, .012, .10), "dark", 0)
@model
def Rig(b):  # an outpost: legs that hold on, a drill, and somewhere to put the ore
    ring = lambda r, z, n, h, w, m="bare", x=0, y=0: [b.cyl((x+math.cos(i/n*math.tau)*r, y+math.sin(i/n*math.tau)*r, z), (x+math.cos(i/n*math.tau)*r, y+math.sin(i/n*math.tau)*r, z+h), w, m, n=6) for i in range(n)]
    for i in range(3):
        a = i/3*math.tau; c, s = math.cos(a), math.sin(a); q = Matrix.Rotation(a, 3, "Z").to_quaternion(); L = lambda r, t, z: (c*r-s*t, s*r+c*t, z)
        b.cyl(L(1.7, 0, 3.0), L(4.5, 0, 3.5), .24, "white"); b.cyl(L(4.5, 0, 3.5), L(5.05, 0, .40), .27, "white"); b.cyl(L(5.02, 0, .58), L(5.06, 0, .34), .33, "steel"); b.cyl(L(1.8, 0, 1.9), L(4.3, 0, 3.2), .10, "steel"); b.cyl(L(4.5, -.42, 3.5), L(4.5, .42, 3.5), .32, "steel"); b.cyl(L(4.5, -.5, 3.5), L(4.5, .5, 3.5), .13, "bare", n=6)  # leg, strut, knee
        b.pipe([L(1.95, .5, 3.9), L(3.2, .4, 4.2), L(4.55, .36, 3.9), L(4.95, .33, .9)], .05, "dark"); b.box(L(1.95, 0, 3.0), (.34, 1.0, 1.0), "steel", .04, q)
    b.cyl((0, 0, 1.6), (0, 0, 5), 1.75, "white"); [b.cyl((0, 0, z), (0, 0, z+.12), 1.95, "steel") for z in (1.6, 3.24, 4.9)]; ring(1.86, 1.72, 18, .07, .055); ring(1.86, 5.02, 18, .07, .055); ring(1.86, 3.36, 18, .06, .055)  # three bolted flanges
    b.cyl((0, 0, 5.02), (0, 0, 5.35), 1.55, "grey", r2=1.15); b.cyl((0, 0, 5.35), (0, 0, 5.75), .62, "dark"); b.cyl((0, 0, 5.75), (0, 0, 5.83), .72, "steel"); ring(.62, 5.83, 8, .05, .05); b.box((.95, .75, 5.45), (.7, .5, .5), "white", .06); b.box((-.4, -1.05, 5.4), (.8, .4, .35), "orange", .05)  # the drill motor and its box
    for i in range(6): a = (i+.5)/6*math.tau; b.box((math.cos(a)*1.765, math.sin(a)*1.765, 4.1), (.05, 1.2, 1.2), "white" if i != 2 else "orange", .02, Matrix.Rotation(a, 3, "Z").to_quaternion())  # covers over the works, one of them replaced
    [b.box((-1.86, 0, 2.0+.42*k), (.06, .56, .05), "yellow", 0) for k in range(7)]; [b.box((-1.88, k*.28, 3.3), (.06, .05, 3.0), "yellow", 0) for k in (-1, 1)]
    b.cyl((0, 0, -1.6), (0, 0, 1.6), .42, "steel", r2=.5); [b.cyl((0, 0, z), (0, 0, z+.10), .62, "dark") for z in (-1.0, -.35, .3, .95)]; b.cyl((0, 0, -2.4), (0, 0, -1.6), .12, "steel", r2=.55); b.cyl((0, 0, -.5), (0, 0, -.2), 1.25, "dark", r2=.7)
    b.tank((-3.4, 2, 5), (-3.4, 2, 7.5), 1.2, "grey", 2); b.pipe([(0, 0, 5.8), (0, 0, 6.6), (-3.4, 2, 6.6)], .16); [b.cyl((-3.4+math.cos(a)*1.0, 2+math.sin(a)*1.0, 4.9), (-1.5+math.cos(a)*.2, .9+math.sin(a)*.4, 3.4), .07, "steel", n=6) for a in (.3, 2.4, 4.5)]; b.box((-3.4, 2, 4.72), (1.1, 1.1, .3), "steel", .04)
    b.box((2.6, 0, 6.2), (.1, 5, 2.2), "solar", 0); [b.box((2.6, k*2.52, 6.2), (.14, .06, 2.26), "steel", 0) for k in (-1, 0, 1)]; [b.box((2.6, 0, 6.2+k*1.12), (.14, 5.1, .06), "steel", 0) for k in (-1, 1)]; [b.cyl((1.0, 0, 5.2), (2.54, k*1.6, 6.2), .06, "steel", n=8) for k in (-1, 1)]; b.cyl((1.0, 0, 5.2), (2.54, 0, 5.4), .07, "steel", n=8)
    b.cyl((0, 0, 6.6), (0, 0, 8.6), .05, "steel", n=6); b.ball((0, 0, 8.6), .14, "red"); b.lamp((1.4, -1.4, 4.8), (.4, -.4, -.8))
@model
def RigShin(b):  # slides in the leg above it until its foot is down. From the ankle up
    b.cyl((0, 0, 0), (0, 0, 3.55), .19, "bare"); [b.cyl((0, 0, z), (0, 0, z+.05), .20, "dark", n=20) for z in (.75, 1.25, 1.75, 2.25)]; b.cyl((0, 0, -.1), (0, 0, .28), .27, "steel")
@model
def RigFoot(b):  # a plate bolted to the rock. The stones round it are RigStoneA and B, which the game lays one by one. The ankle is the origin, the rock's highest point under the plate is at -.62. +X is away from the rig
    N = random.Random(11); X, Y = .95, .80
    b.ball((0, 0, 0), .27, "steel"); b.cyl((0, -.36, 0), (0, .36, 0), .115, "bare", n=16)
    for w in (-1, 1):  # the ankle: a pin through two cheeks welded to the plate
        q = [(-.40, -.50), (.40, -.50), (.17, .10), (.09, .17), (-.09, .17), (-.17, .10)]; g = [[b.bm.verts.new((x, w*(.285+t), z)) for x, z in q] for t in (0, .05)]
        for f in [g[0], g[1]]+[[g[0][i], g[0][(i+1) % 6], g[1][(i+1) % 6], g[1][i]] for i in range(6)]: b.bm.faces.new(f)
        b.add(g[0]+g[1], "steel"); b.cyl((0, w*.335, 0), (0, w*.40, 0), .15, "steel", n=6); b.box((0, w*.55, -.44), (.05, .42, .13), "steel", .01)
        b.box((.62*w, 0, -.44), (.50, .05, .13), "steel", .01)
    def out(a, k=1.0, e=5): c, s_ = math.cos(a), math.sin(a); r = (abs(c)**e+abs(s_)**e)**(-1/e); return V((.0+X*k*c*r, Y*k*s_*r, 0))  # the plate's outline: square with round corners
    n = 40; ring = lambda k, z: [b.bm.verts.new(out(i/n*math.tau, k)+V((0, 0, z))) for i in range(n)]
    for lo, hi, k, m in ((-.64, -.535, 1.0, "steel"), (-.535, -.505, .985, "steel")):
        u_, v_ = ring(k, lo), ring(k, hi); b.bm.faces.new(u_); b.bm.faces.new(v_); [b.bm.faces.new((u_[i], u_[(i+1) % n], v_[(i+1) % n], v_[i])) for i in range(n)]; b.add(u_+v_, m)
    for x in (-.72, 0, .72):  # rock bolts: a square washer, a nut, the end of the thread, and the rod down into the rock
        for w in (-1, 1):
            if x == 0: p = V((0, w*.68, 0)); continue
            p = V((x, w*.57, 0)); q = Matrix.Rotation(N.uniform(-.25, .25), 3, "Z").to_quaternion(); b.box((p.x, p.y, -.49), (.27, .27, .035), "bare", .008, q); b.cyl(p+V((0, 0, -.475)), p+V((0, 0, -.385)), .088, "steel", n=6); b.cyl(p+V((0, 0, -.385)), p+V((0, 0, -.28)), .048, "bare", n=10); b.cyl(p+V((0, 0, -1.3)), p+V((0, 0, -.62)), .06, "steel", n=8)
    b.box((.62, .30, -.503), (.30, .11, .006), "orange", 0); b.box((-.60, -.20, -.503), (.20, .15, .006), "white", 0)  # which leg, and the load plate
@model
def RigStoneA(b): stone(b, 5)
@model
def RigStoneB(b): stone(b, 31)
def stone(b, seed):  # one broken stone, a metre across: the game sets a few hundred of them round each foot, every one on the rock under it
    N = random.Random(seed); g = bmesh.ops.create_icosphere(b.bm, subdivisions=3, radius=.62)["verts"]; cut = [(V((N.gauss(0, 1), N.gauss(0, 1), N.gauss(0, 1))).normalized(), N.uniform(.27, .47)) for _ in range(13)]
    for v in g:
        for n, d in cut: v.co -= n*max(0, v.co.dot(n)-d)
        v.co *= 1+.07*noise.noise(v.co*4+V((seed, 0, 0))); v.co.z *= .78
    b.add(g, "rubble")
    bmesh.ops.dissolve_limit(b.bm, angle_limit=.09, verts=b.bm.verts[:], edges=b.bm.edges[:]); bmesh.ops.triangulate(b.bm, faces=b.bm.faces[:])
@model
def Drone(b):
    b.box((0, 0, 0), (1.6, 1.1, .8), "white", .16); b.panels((0, 0, 0), (1.6, 1.1, .8), "z+", 2, 1); b.ball((-.85, 0, .05), .26, "glass")
    for i in (-1, 1): b.cyl((-.7, i*.8, 0), (.7, i*.8, 0), .2, "foil"); b.cyl((.7, i*.8, 0), (1.0, i*.8, 0), .1, "steel", r2=.2); b.pipe([(-.7, i*.5, -.4), (-1.3, i*.45, -.6), (-1.6, i*.2, -.4)], .05, "steel", False)
    b.cyl((.2, 0, .4), (.2, 0, .8), .02, "steel", n=6); b.ball((.2, 0, .8), .05, "red")
@model
def Wreck(b):  # somebody's survey ship, broken in two
    b.tank((-5, 0, 0), (1, 0, 0), 2.2, "grey", 4); q = Matrix.Rotation(.5, 3, "Z").to_quaternion(); b.box((6.4, 2.2, .8), (5, 3, 2.6), "white", .15, q); b.panels((-8.4, 0, 0), (2.4, 2.8, 2.6), "z+", 2, 2); b.box((-8.4, 0, 0), (2.4, 2.8, 2.6), "white", .2); b.box((-9.62, 0, .5), (.06, 1.8, .8), "glass", 0)
    for i in range(9): a = R.random()*math.tau; b.cyl((1.4, math.cos(a)*1.9, math.sin(a)*1.9), (3.4+R.random()*2, math.cos(a)*(1.9+R.random()), math.sin(a)*(1.9+R.random())), .07, "steel", n=6)
    b.box((-3, 5.5, 0), (3, 6, .08), "solar", 0, Matrix.Rotation(.3, 3, "X").to_quaternion()); b.cyl((-3, 2, 0), (-3, 3, 0), .15, "steel"); b.cyl((8.8, 3.6, .8), (10.4, 4.4, .8), .6, "dark", r2=1.2)
@model
def Seal(b):  # the cap Water and Power bolt over a drilled hole. Outward is +Z, the rock starts at 0
    b.cyl((0, 0, -1.2), (0, 0, .22), 2.15, "grey", n=48); b.cyl((0, 0, .22), (0, 0, .42), 1.9, "steel", n=48); b.cyl((0, 0, .42), (0, 0, .62), 1.35, "white", n=48); b.cyl((0, 0, .62), (0, 0, .78), .72, "dark", n=36)
    for i in range(16): a = i/16*math.tau; p = V((math.cos(a)*1.63, math.sin(a)*1.63, .42)); b.cyl(p, p+V((0, 0, .07)), .13, "bare", n=6); b.cyl(p+V((0, 0, .07)), p+V((0, 0, .17)), .055, "steel", n=10)
    for i in range(6): a = i/6*math.tau+.2; c, s = math.cos(a), math.sin(a); q = Matrix.Rotation(a, 3, "Z").to_quaternion(); b.box((c*2.5, s*2.5, .12), (1.5, .42, .16), "steel", .03, q); b.cyl((c*3.05, s*3.05, -.9), (c*3.05, s*3.05, .55), .10, "bare", n=12); b.cyl((c*3.05, s*3.05, .2), (c*3.05, s*3.05, .32), .22, "steel", n=6)
    b.pipe([(.35, 0, .72), (.35, 0, 1.25), (1.25, .55, 1.25), (1.25, .55, .5)], .11, "steel"); b.cyl((-.42, .1, .7), (-.42, .1, 1.32), .13, "steel", n=16)
    for i in range(3): a = i*math.tau/3; b.cyl((-.42, .1, 1.3), (-.42+math.cos(a)*.40, .1+math.sin(a)*.40, 1.3), .035, "orange", n=8)
    for i in range(20): a, c = i/20*math.tau, (i+1)/20*math.tau; b.cyl((-.42+math.cos(a)*.42, .1+math.sin(a)*.42, 1.3), (-.42+math.cos(c)*.42, .1+math.sin(c)*.42, 1.3), .045, "orange", n=8)
    b.box((0, -1.02, .635), (.95, .34, .03), "orange", .01); b.box((-.1, .92, .635), (.6, .22, .03), "dark", .01)
@model
def Suit(b):  # Gunnel in a working hard suit, floating, looking along +X. Metres, chest at the origin
    def limb(p, r, mat="white", ring="grey"):  # shells that taper, with a bearing at each joint
        for i, (a, c) in enumerate(zip(p, p[1:])):
            a, c = V(a), V(c); d = (c-a).normalized(); L = (c-a).length; b.ball(a, r[i]*1.02, mat); b.cyl(a+d*.03, c-d*.05, r[i], mat, r2=r[i+1]*1.02, n=24, cap=False); b.cyl(c-d*.075, c-d*.03, r[i+1]*1.10, ring, n=24); b.cyl(a+d*L*.42, a+d*L*.50, (r[i]+r[i+1])*.5*1.03, "orange" if i == 0 else mat, n=24)
        b.ball(p[-1], r[-1], mat)
    b.ball((0, 0, .02), .235, "white", (.86, 1.0, 1.18)); b.cyl((.01, 0, -.30), (0, 0, -.10), .165, "white", r2=.205, n=32); b.cyl((.01, 0, -.33), (.01, 0, -.295), .185, "grey", n=32); b.ball((.0, 0, -.40), .19, "white", (.9, 1.05, .75))
    b.box((.185, 0, .03), (.10, .22, .17), "grey", .02); b.box((.24, .055, .055), (.012, .05, .05), "lamp", 0); b.cyl((.235, -.05, .055), (.25, -.05, .055), .022, "orange", n=16); b.cyl((.235, -.05, -.005), (.25, -.05, -.005), .015, "steel", n=12)
    b.cyl((.0, 0, .235), (.01, 0, .285), .165, "grey", n=36); b.ball((.02, 0, .40), .175, "white", (1.0, .95, 1.05)); b.ball((.052, 0, .405), .160, "foil", (1.0, .93, .92)); b.box((.0, 0, .575), (.17, .09, .035), "white", .012)
    for k in (-1, 1): b.cyl((.03, k*.165, .50), (.14, k*.165, .50), .034, "dark", n=16); b.cyl((.14, k*.165, .50), (.146, k*.165, .50), .029, "lamp", n=16)
    b.box((-.245, 0, .03), (.20, .40, .62), "white", .05); b.box((-.352, 0, .10), (.012, .26, .30), "grey", .004); b.box((-.352, 0, -.16), (.012, .30, .07), "orange", .004); b.box((-.25, 0, .355), (.13, .30, .05), "dark", .015)
    for k in (-1, 1): b.cyl((-.25, k*.225, -.22), (-.25, k*.225, .22), .058, "steel", n=20); b.pipe([(-.18, k*.14, .30), (-.05, k*.215, .27), (.13, k*.12, .10)], .016, "grey", False)
    b.cyl((.17, 0, -.31), (.25, 0, -.33), .03, "steel", n=16)
    limb([(.0, .235, .13), (.18, .36, -.05), (.44, .25, .04)], [.092, .078, .062]); limb([(.0, -.235, .13), (.10, -.42, -.09), (.36, -.44, -.16)], [.092, .078, .062])
    for c, d in (((.50, .235, .06), (.16, -.03, .03)), ((.43, -.445, -.17), (.16, 0, -.03))):
        c = V(c); d = V(d); b.ball(c, .058, "dark", (1.1, .9, .75))
        for j in range(4): o = V((0, (j-1.5)*.026, 0)); b.cyl(c+o, c+o+d*.45+V((0, 0, -.01)), .0145, "dark", n=10); b.cyl(c+o+d*.45+V((0, 0, -.01)), c+o+d*.62+V((0, 0, -.045)), .0135, "dark", n=10)
    limb([(.02, .11, -.46), (.24, .15, -.80), (-.02, .16, -1.16)], [.118, .096, .078]); limb([(-.01, -.11, -.46), (.06, -.14, -.88), (-.26, -.14, -1.17)], [.118, .096, .078])
    for c, a in (((-.02, .16, -1.25), .45), ((-.32, -.14, -1.23), .9)): q = Matrix.Rotation(a, 3, "Y").to_quaternion(); f = q @ V((.05, 0, -.03)); b.box((c[0]+f.x, c[1], c[2]+f.z), (.29, .125, .10), "white", .035, q); g = q @ V((.05, 0, -.09)); b.box((c[0]+g.x, c[1], c[2]+g.z), (.30, .13, .03), "dark", .01, q)
OUT = ROOT/"assets/game/yard"; OUT.mkdir(parents=True, exist_ok=True); objs = []
sc.render.engine = "CYCLES"; sc.cycles.samples = 24; sc.world = bpy.data.worlds.new("w"); sc.render.bake.target = "VERTEX_COLORS"
try: p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "METAL"; p.get_devices(); [setattr(d, "use", True) for d in p.devices]; sc.cycles.device = "GPU"
except Exception as e: print("LOG cpu", e)
info = {}
for n, f in D.items():
    if ONLY and n not in ONLY: continue
    b = B(); f(b); o = b.done("SM_"+n); [q.select_set(False) for q in bpy.data.objects]; o.select_set(True); bpy.context.view_layer.objects.active = o
    for q in objs: q.hide_render = True
    bpy.ops.object.bake(type="AO", target="VERTEX_COLORS"); scuff(o.data); bpy.ops.export_scene.fbx(filepath=str(OUT/f"SM_{n}.fbx"), use_selection=True, mesh_smooth_type="FACE", colors_type="LINEAR", axis_forward="-Z", axis_up="Y", bake_anim=False, path_mode="STRIP"); info[n] = len(o.data.polygons); objs.append(o)
print("LOG", info)
if A and A[0] != "-":
    for q in objs: q.hide_render = False
    W = 6; x = y = 0; rowh = 0
    for i, o in enumerate(objs):
        if i % W == 0 and i: y -= 34; 
        o.location = ((i % W)*34, y, 0); o.rotation_euler.z = .5
    rows = (len(objs)+W-1)//W; cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = "ORTHO"; cam.data.ortho_scale = W*34+4; t = V(((W-1)*17, -(rows-1)*17, 4)); d = V((0, -1, 1.1)).normalized(); cam.location = t+d*400; cam.data.clip_end = 2000; cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    s = bpy.data.objects.new("s", bpy.data.lights.new("s", "SUN")); s.data.energy = 4; s.rotation_euler = (.75, .3, .4); sc.collection.objects.link(s); sc.world.color = (.05, .055, .06); sc.view_settings.view_transform = "AgX"; sc.render.resolution_x = 2000; sc.render.resolution_y = 1400; sc.cycles.samples = 40; sc.render.filepath = A[0]; bpy.ops.render.render(write_still=True)
