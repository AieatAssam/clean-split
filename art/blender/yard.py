"""Models every yard machine from working parts: vessels, ducts, frames, drives. One grid cell is 6 m. Occlusion goes into vertex colour.
blender -b --factory-startup -P art/blender/yard.py -- [sheet.png] [only,names]"""
import bpy, bmesh, sys, pathlib, math, random, json
from mathutils import Vector as V, Matrix
ROOT = pathlib.Path(__file__).resolve().parents[2]; A = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []; ONLY = A[1].split(",") if len(A) > 1 else None
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; C = 6.0; R = random.Random(4)
COL = dict(white=(.70, .68, .64), orange=(.42, .115, .035), grey=(.19, .195, .20), deck=(.062, .064, .066), steel=(.30, .29, .28), bare=(.74, .735, .72), dark=(.03, .03, .032), foil=(.75, .60, .36), radiator=(.05, .051, .055), solar=(.012, .016, .035), lamp=(1, .93, .82), block=(.17, .155, .14), hot=(1, .32, .08), glass=(.02, .02, .025), red=(1, .06, .03), yellow=(.62, .36, .03), room=(.9, .62, .34))
MAT = {}
for n, c in COL.items():
    m = bpy.data.materials.new("Y_"+n); b = next(q for q in m.node_tree.nodes if q.type == "BSDF_PRINCIPLED"); b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Roughness"].default_value = .3 if n in ("solar", "glass", "foil") else .55; b.inputs["Metallic"].default_value = {"steel": .7, "foil": 1, "bare": 1}.get(n, 0); MAT[n] = m
    if n in ("lamp", "hot", "red"): b.inputs["Emission Color"].default_value = (*c, 1); b.inputs["Emission Strength"].default_value = 6
class B:
    def __init__(s): s.bm = bmesh.new(); s.m = []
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
def port(b, x, y, dx, dy):  # duct stub towards the belt
    b.cyl((x-dx*.9, y-dy*.9, 1.5), (x+dx*.2, y+dy*.2, 1.5), .62, "steel", n=24); b.cyl((x+dx*.06, y+dy*.06, 1.5), (x+dx*.2, y+dy*.2, 1.5), .78, "orange", n=24)
D = {}
def model(f): D[f.__name__] = f; return f
@model
def Conveyor(b):
    b.box((0, 0, 1.5), (2.3, 2.3, 1.9), "white", .12); b.panels((0, 0, 1.5), (2.3, 2.3, 1.9), "z+", 1, 1); b.frame(.95, .95, 0, .75, .16, brace=False); b.cyl((0, 0, 2.45), (0, 0, 2.75), .42, "steel"); b.cyl((0, 0, 2.75), (0, 0, 2.95), .30, "orange"); b.box((.85, -.85, 2.6), (.3, .4, .35), "dark", .03)
@model
def ConveyorArm(b):  # reaches from the hub to the cell edge along +X
    b.box((2.05, 0, 1.5), (2.0, 1.5, 1.3), "white", .08)
    for x in (1.25, 2.1, 2.92): b.box((x, 0, 1.5), (.14, 1.7, 1.5), "steel", .02)
    for k in (-1, 1): b.cyl((1.1, k*.55, 2.24), (3.0, k*.55, 2.24), .06, "steel", n=10); b.box((2.0, k*.78, 1.5), (1.2, .05, .5), "glass", 0)
    b.box((2.4, 0, .42), (.2, 1.2, .84), "grey", .03)
@model
def Hopper(b):
    x, y = base(b, 2, 2); b.frame(4.3, 4.3, .3, 4.4, .3)
    g = bmesh.ops.create_cone(b.bm, cap_ends=False, segments=4, radius1=1.5, radius2=7.0, depth=4.6)["verts"]; bmesh.ops.transform(b.bm, matrix=Matrix.Translation((0, 0, 4.6)) @ Matrix.Rotation(math.pi/4, 4, "Z"), verts=g); fs = list({f for v in g for f in v.link_faces}); b.add(g, "steel"); r = bmesh.ops.solidify(b.bm, geom=fs, thickness=.16)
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
@model
def Retort(b):
    x, y = base(b, 2, 2); b.tank((-1.6, -2.6, 3.6), (-1.6, 2.6, 3.6), 2.2, "foil", 4)
    for k in (-2, 2): b.box((-1.6, k, 1.2), (3.2, .3, 1.8), "grey", .04)
    b.cyl((3.0, -2.6, .4), (3.0, -2.6, 6.6), .95, "white"); b.cyl((3.0, -2.6, 6.6), (3.0, -2.6, 7.4), .95, "steel", r2=.3); b.pipe([(-1.6, -2.0, 5.7), (-1.6, -2.0, 7.0), (3.0, -2.0, 7.0), (3.0, -2.0, 6.0)], .2, "steel"); b.pipe([(3.0, 2.6, 1.0), (3.0, 2.6, 3.4), (.4, 2.6, 3.4)], .22, "orange"); b.box((3.2, 2.4, 1.0), (2.2, 2.4, 1.4), "white", .08); b.panels((3.2, 2.4, 1), (2.2, 2.4, 1.4), "z+", 2, 2); b.lamp((3, -3.9, 5.4), (0, .2, -.95)); port(b, 0, -y, 0, -1)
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
    for i in range(24): a = i/24*math.tau; b.cyl((math.cos(a)*14.6, math.sin(a)*14.6, 0), (math.cos(a)*14.6, math.sin(a)*14.6, .18), .16, "lamp" if i % 2 else "steel", n=12)
    for i in range(3): a = i/3*math.tau; c, s = math.cos(a), math.sin(a); b.box((c*7, s*7, .05), (5, .5, .04), "yellow", 0, Matrix.Rotation(a, 3, "Z").to_quaternion())
    for k in (-1, 1): b.pipe([(k*13, 6, -.5), (k*13, 6, 2.2), (k*11, 6, 2.6)], .28, "white")
@model
def Hab(b):  # the lived-in end: warm windows against all that grey
    b.tank((-11, 0, 5), (11, 0, 5), 4.6, "white", 7)
    for k in (-1, 1):
        for i in range(11): px = -10+i*2; q = (px, k*4.42, 6.3); b.box(q, (1.15, .5, .9), "steel", .06); b.box((px, k*4.70, 6.3), (.9, .06, .66), ("room", R.random())[0], 0)  # which rooms are lit is up to the material
        for i in range(4): b.box((-9+i*6, k*3.2, 1.2), (.6, .6, 2.6), "grey", .05)
    b.cyl((3, 0, 9), (3, 0, 12), 2.6, "white"); b.ball((3, 0, 12), 2.5, "glass", (1, 1, .7)); b.cyl((3, 0, 11.8), (3, 0, 12.1), 2.75, "orange")
    for i in range(12): a = i/12*math.tau; b.box((3+math.cos(a)*2.45, math.sin(a)*2.45, 12.8), (.1, .1, 1.5), "steel", .01, Matrix.Rotation(a, 3, "Z").to_quaternion())
    b.pipe([(-8, 0, 9.4), (-8, 0, 14.5)], .14); b.cyl((-8, 0, 14.5), (-8, 0, 14.8), .16, "red"); b.cyl((-14.6, 0, 4.2), (-12, 0, 4.2), 1.5, "steel"); b.box((-14.9, 0, 4.2), (.3, 2.4, 2.4), "orange", .1); b.rail([(-10, -1), (-1, -1)], 9.5); b.rail([(-10, 1), (-1, 1)], 9.5)
@model
def Rig(b):  # an outpost: legs that hold on, a drill, and somewhere to put the ore
    ring = lambda r, z, n, h, w, m="bare", x=0, y=0: [b.cyl((x+math.cos(i/n*math.tau)*r, y+math.sin(i/n*math.tau)*r, z), (x+math.cos(i/n*math.tau)*r, y+math.sin(i/n*math.tau)*r, z+h), w, m, n=6) for i in range(n)]
    for i in range(3):
        a = i/3*math.tau; c, s = math.cos(a), math.sin(a); q = Matrix.Rotation(a, 3, "Z").to_quaternion(); L = lambda r, t, z: (c*r-s*t, s*r+c*t, z)
        b.cyl(L(1.7, 0, 3.0), L(4.5, 0, 3.5), .24, "white"); b.cyl(L(4.5, 0, 3.5), L(5.3, 0, -1.0), .20, "grey"); b.cyl(L(4.72, 0, 2.25), L(5.05, 0, .55), .27, "white"); b.cyl(L(1.8, 0, 1.9), L(4.3, 0, 3.2), .10, "steel"); b.cyl(L(4.5, -.42, 3.5), L(4.5, .42, 3.5), .32, "steel"); b.cyl(L(4.5, -.5, 3.5), L(4.5, .5, 3.5), .13, "bare", n=6)  # leg, strut, knee
        b.box(L(5.35, 0, -1.58), (1.9, 1.6, .16), "steel", .03, q); b.cyl(L(5.3, 0, -1.55), L(5.3, 0, -.98), .34, "steel", r2=.24); b.box(L(5.35, 0, -1.46), (1.2, .10, .30), "steel", 0, q)
        for u_ in (-1, 1):
            for w in (-1, 1): b.cyl(L(5.35+u_*.74, w*.58, -3.1), L(5.35+u_*.74, w*.58, -1.18), .065, "bare", n=8); b.cyl(L(5.35+u_*.74, w*.58, -1.50), L(5.35+u_*.74, w*.58, -1.39), .14, "steel", n=6)  # rock anchors
        b.pipe([L(1.95, .5, 3.9), L(3.2, .4, 4.2), L(4.55, .36, 3.9), L(5.0, .3, .2)], .05, "dark"); b.box(L(1.95, 0, 3.0), (.34, 1.0, 1.0), "steel", .04, q)
    b.cyl((0, 0, 1.6), (0, 0, 5), 1.75, "white"); [b.cyl((0, 0, z), (0, 0, z+.12), 1.95, "steel") for z in (1.6, 3.24, 4.9)]; ring(1.86, 1.72, 18, .07, .055); ring(1.86, 5.02, 18, .07, .055); ring(1.86, 3.36, 18, .06, .055)  # three bolted flanges
    b.cyl((0, 0, 5.02), (0, 0, 5.35), 1.55, "grey", r2=1.15); b.cyl((0, 0, 5.35), (0, 0, 5.75), .62, "dark"); b.cyl((0, 0, 5.75), (0, 0, 5.83), .72, "steel"); ring(.62, 5.83, 8, .05, .05); b.box((.95, .75, 5.45), (.7, .5, .5), "white", .06); b.box((-.4, -1.05, 5.4), (.8, .4, .35), "orange", .05)  # the drill motor and its box
    for i in range(6): a = (i+.5)/6*math.tau; b.box((math.cos(a)*1.765, math.sin(a)*1.765, 4.1), (.05, 1.2, 1.2), "white" if i != 2 else "orange", .02, Matrix.Rotation(a, 3, "Z").to_quaternion())  # covers over the works, one of them replaced
    [b.box((-1.86, 0, 2.0+.42*k), (.06, .56, .05), "yellow", 0) for k in range(7)]; [b.box((-1.88, k*.28, 3.3), (.06, .05, 3.0), "yellow", 0) for k in (-1, 1)]
    b.cyl((0, 0, -1.6), (0, 0, 1.6), .42, "steel", r2=.5); [b.cyl((0, 0, z), (0, 0, z+.10), .62, "dark") for z in (-1.0, -.35, .3, .95)]; b.cyl((0, 0, -2.4), (0, 0, -1.6), .12, "steel", r2=.55); b.cyl((0, 0, -.5), (0, 0, -.2), 1.25, "dark", r2=.7)
    b.tank((-3.4, 2, 5), (-3.4, 2, 7.5), 1.2, "grey", 2); b.pipe([(0, 0, 5.8), (0, 0, 6.6), (-3.4, 2, 6.6)], .16); [b.cyl((-3.4+math.cos(a)*1.0, 2+math.sin(a)*1.0, 4.9), (-1.5+math.cos(a)*.2, .9+math.sin(a)*.4, 3.4), .07, "steel", n=6) for a in (.3, 2.4, 4.5)]; b.box((-3.4, 2, 4.72), (1.1, 1.1, .3), "steel", .04)
    b.box((2.6, 0, 6.2), (.1, 5, 2.2), "solar", 0); [b.box((2.6, k*2.52, 6.2), (.14, .06, 2.26), "steel", 0) for k in (-1, 0, 1)]; [b.box((2.6, 0, 6.2+k*1.12), (.14, 5.1, .06), "steel", 0) for k in (-1, 1)]; [b.cyl((1.0, 0, 5.2), (2.54, k*1.6, 6.2), .06, "steel", n=8) for k in (-1, 1)]; b.cyl((1.0, 0, 5.2), (2.54, 0, 5.4), .07, "steel", n=8)
    b.cyl((0, 0, 6.6), (0, 0, 8.6), .05, "steel", n=6); b.ball((0, 0, 8.6), .14, "red"); b.lamp((1.4, -1.4, 4.8), (.4, -.4, -.8))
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
    bpy.ops.object.bake(type="AO", target="VERTEX_COLORS"); bpy.ops.export_scene.fbx(filepath=str(OUT/f"SM_{n}.fbx"), use_selection=True, mesh_smooth_type="FACE", colors_type="LINEAR", axis_forward="-Z", axis_up="Y", bake_anim=False, path_mode="STRIP"); info[n] = len(o.data.polygons); objs.append(o)
print("LOG", info)
if A and A[0] != "-":
    for q in objs: q.hide_render = False
    W = 6; x = y = 0; rowh = 0
    for i, o in enumerate(objs):
        if i % W == 0 and i: y -= 34; 
        o.location = ((i % W)*34, y, 0); o.rotation_euler.z = .5
    rows = (len(objs)+W-1)//W; cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = "ORTHO"; cam.data.ortho_scale = W*34+4; t = V(((W-1)*17, -(rows-1)*17, 4)); d = V((0, -1, 1.1)).normalized(); cam.location = t+d*400; cam.data.clip_end = 2000; cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    s = bpy.data.objects.new("s", bpy.data.lights.new("s", "SUN")); s.data.energy = 4; s.rotation_euler = (.75, .3, .4); sc.collection.objects.link(s); sc.world.color = (.05, .055, .06); sc.view_settings.view_transform = "AgX"; sc.render.resolution_x = 2000; sc.render.resolution_y = 1400; sc.cycles.samples = 40; sc.render.filepath = A[0]; bpy.ops.render.render(write_still=True)
