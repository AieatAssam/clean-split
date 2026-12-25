"""What the player's one-time answers leave behind: things kept in the yard and parts added to the ship. Each is modelled with real thickness and fixings, then its colour, wear and edges are baked to one atlas.
blender -b --factory-startup -P art/blender/keeps.py -- [look|bake] [only,names|all] [picture folder]
look: pictures only. bake: writes assets/game/keeps/SM_Kp*.fbx and T_Kp*_{color,orm,normal}.png (orm: occlusion, roughness, metal)."""
import bpy, bmesh, sys, pathlib, math, random, os, time, numpy as np
from mathutils import Vector as V, Matrix, Quaternion, noise
ROOT = pathlib.Path(__file__).resolve().parents[2]; A = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []; WHAT = A[0] if A else "look"; ONLY = A[1].split(",") if len(A) > 1 and A[1] != "all" else None; PIC = pathlib.Path(A[2]) if len(A) > 2 else None
OUT = pathlib.Path(os.environ.get("KEEP_OUT", ROOT/"assets/game/keeps")); OUT.mkdir(parents=True, exist_ok=True); T0 = time.time(); say = lambda *m: print("LOG", round(time.time()-T0, 1), *m, flush=True)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = "CYCLES"; tau = math.tau; X, Y, Z = V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1))
cp = bpy.context.preferences.addons["cycles"].preferences; cp.compute_device_type = "METAL"; cp.get_devices()
for d in cp.devices: d.use = d.type == "METAL"
sc.cycles.device = "GPU"; FONT = {k: bpy.data.fonts.load(str(ROOT/f"Game/Content/Fonts/Barlow-{k}.ttf")) for k in ("Medium", "Regular")}
# ---- finishes. Everything is worked out from the place on the object, in metres, so no two parts wear alike
MAT = {}
class N_:  # a short way to write shader trees
    def __init__(s, name): s.m = bpy.data.materials.new(name); s.t = s.m.node_tree; s.b = next(n for n in s.t.nodes if n.type == "BSDF_PRINCIPLED"); s.co = s.add("ShaderNodeTexCoord").outputs["Object"]
    def add(s, k, **kw):
        n = s.t.nodes.new(k)
        for a, v in kw.items(): setattr(n, a, v)
        return n
    def put(s, sock, v):
        if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, sock)
        elif v is not None: sock.default_value = (*v, 1) if isinstance(v, tuple) and len(v) == 3 and sock.type == "RGBA" else v
    def f(s, op, a, b=None, c=None):
        n = s.add("ShaderNodeMath", operation=op); [s.put(n.inputs[i], v) for i, v in enumerate((a, b, c)) if v is not None]; return n.outputs[0]
    def noise(s, scale, det=4, rough=.55, stretch=None, off=0):
        c = s.co
        if stretch or off: q = s.add("ShaderNodeMapping"); q.inputs["Scale"].default_value = stretch or (1, 1, 1); q.inputs["Location"].default_value = (off, off*.7, off*1.3); s.put(q.inputs["Vector"], c); c = q.outputs[0]
        n = s.add("ShaderNodeTexNoise"); s.put(n.inputs["Vector"], c); n.inputs["Scale"].default_value = scale; n.inputs["Detail"].default_value = det; n.inputs["Roughness"].default_value = rough; return n.outputs[0]
    def step(s, v, a, b): n = s.add("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP"); s.put(n.inputs[0], v); n.inputs[1].default_value = a; n.inputs[2].default_value = b; return n.outputs[0]
    def mix(s, f, a, b): n = s.add("ShaderNodeMix", data_type="RGBA"); s.put(n.inputs[0], f); s.put(n.inputs[6], a); s.put(n.inputs[7], b); return n.outputs[2]
    def num(s, f, a, b): n = s.add("ShaderNodeMix", data_type="FLOAT"); s.put(n.inputs[0], f); s.put(n.inputs[2], a); s.put(n.inputs[3], b); return n.outputs[0]
    def edge(s, r=.006):  # where a hand, a strap or a rock would rub: outside corners only
        bv = s.add("ShaderNodeBevel", samples=6); bv.inputs[0].default_value = r; g = s.add("ShaderNodeNewGeometry"); d = s.add("ShaderNodeVectorMath", operation="DOT_PRODUCT"); s.put(d.inputs[0], bv.outputs[0]); s.put(d.inputs[1], g.outputs["Normal"])
        ao = s.add("ShaderNodeAmbientOcclusion", samples=6, only_local=True); ao.inputs["Distance"].default_value = r*3; return s.f("MULTIPLY", s.step(s.f("SUBTRACT", 1, d.outputs["Value"]), .01, .16), s.step(ao.outputs["AO"], .75, .97)), bv.outputs[0]
    def picture(s, im, w, h, x=0, z=0):  # an image laid on the front, which looks along -Y
        q = s.add("ShaderNodeSeparateXYZ"); s.put(q.inputs[0], s.co); c = s.add("ShaderNodeCombineXYZ"); s.put(c.inputs[0], s.f("MULTIPLY_ADD", q.outputs[0], 1/w, .5-x/w)); s.put(c.inputs[1], s.f("MULTIPLY_ADD", q.outputs[2], 1/h, .5-z/h)); t = s.add("ShaderNodeTexImage"); t.image = im; t.extension = "CLIP"; t.interpolation = "Cubic"; s.put(t.inputs[0], c.outputs[0]); return t.outputs[0]
def finish(name, col, rough=.55, metal=0., under=(.33, .32, .31), um=.95, ur=.34, chip=.35, grime=.5, scratch=.3, wob=.12, relief=.0006, er=.006, coat2=None, pic=None, pcol=(.75, .73, .68), pdeep=0., extra=None, spec=None):
    """paint over metal (or the bare thing itself when chip is 0). chip: how much has come off. pic: (image, w, h, x, z) painted on, or cut in when pdeep is above 0"""
    s = N_(name); big, mid, fine = s.noise(1.7, 3), s.noise(9, 5), s.noise(70, 3, .6); e, bn = s.edge(er); ao = s.add("ShaderNodeAmbientOcclusion", samples=8); ao.inputs["Distance"].default_value = .12
    c = s.mix(s.step(mid, .3, .7), tuple(v*(1-wob) for v in col), tuple(min(1, v*(1+wob*.6)) for v in col)); c = s.mix(s.f("MULTIPLY", s.step(big, .35, .7), .5), c, tuple(v*(1-wob*1.4) for v in col)); r = s.f("ADD", rough-.10, s.f("MULTIPLY", s.f("ADD", mid, big), .10)); m = metal; h = s.f("MULTIPLY", fine, .10)
    if coat2: c = s.mix(s.step(s.f("ADD", s.noise(3.1, 5, .6, off=4), s.f("MULTIPLY", s.noise(26, 4, .7), .25)), *coat2[1]), c, coat2[0]); r = s.num(.5, r, coat2[2] if len(coat2) > 2 else rough)
    if pic:
        p = s.step(s.picture(*pic), .35, .65)
        if pdeep: c = s.mix(p, c, pcol); r = s.num(p, r, .38); m = s.num(p, m, .9); h = s.f("SUBTRACT", h, s.f("MULTIPLY", p, pdeep))
        else: w = s.f("MULTIPLY", p, s.step(s.f("ADD", s.noise(14, 6, .7, off=9), s.f("MULTIPLY", big, .3)), .44, .52)); c = s.mix(w, c, s.mix(s.step(mid, .3, .7), pcol, tuple(v*.86 for v in pcol))); h = s.f("ADD", h, s.f("MULTIPLY", w, .25))
    if extra: c, r, m, h = extra(s, c, r, m, h, e, big, mid, fine)
    if chip > 0:
        k = s.step(s.f("ADD", s.f("MULTIPLY", e, .42), s.f("ADD", s.f("MULTIPLY", s.noise(23, 6, .72, off=2), .62), s.f("MULTIPLY", big, .22))), 1.0-chip*.62, 1.03-chip*.62); sk = s.f("MULTIPLY", s.step(s.noise(34, 2, .4, (1, 1, .035), 6), .70, .74), s.step(big, .5-.25*scratch, .62)); sk = s.f("MULTIPLY", sk, scratch); k = s.f("MAXIMUM", k, sk)
        c = s.mix(k, c, s.mix(s.step(mid, .4, .6), under, tuple(v*.72 for v in under))); r = s.num(k, r, ur); m = s.num(k, m, um); h = s.f("SUBTRACT", h, s.f("MULTIPLY", k, .55))
    elif scratch: k = s.f("MULTIPLY", s.f("MAXIMUM", s.step(s.noise(40, 2, .4, (1, .03, 1), 6), .66, .74), s.step(s.noise(34, 2, .4, (.04, 1, 1), 3), .67, .75)), scratch); r = s.f("ADD", r, s.f("MULTIPLY", k, .16)); c = s.mix(s.f("MULTIPLY", k, .30), c, tuple(min(1, v*1.45+.02) for v in col)); r = s.num(s.f("MULTIPLY", e, .7), r, max(.16, rough-.16)); c = s.mix(s.f("MULTIPLY", e, .35), c, tuple(min(.8, v*1.5+.03) for v in col))
    d = s.f("MULTIPLY", s.f("ADD", s.f("MULTIPLY", s.step(s.f("SUBTRACT", 1, ao.outputs["AO"]), .15, .75), .85), s.f("MULTIPLY", s.step(s.f("ADD", big, s.f("MULTIPLY", mid, .4)), .72, .95), .30)), grime); c = s.mix(d, c, (.092, .083, .072)); r = s.num(d, r, .86); m = s.num(d, m, .15) if metal or chip else m
    bp = s.add("ShaderNodeBump"); bp.inputs["Strength"].default_value = 1; bp.inputs["Distance"].default_value = relief; s.put(bp.inputs["Height"], h); s.put(bp.inputs["Normal"], bn)
    s.put(s.b.inputs["Base Color"], c); s.put(s.b.inputs["Roughness"], s.f("MINIMUM", s.f("MAXIMUM", r, .06), .96)); s.put(s.b.inputs["Metallic"], m); s.put(s.b.inputs["Normal"], bp.outputs[0]); s.m["bake"] = 1; MAT[name] = s.m; return s.m
def plain(name, col, emit=0, rough=.05, trans=0):  # keeps its own slot in the game
    s = N_(name); s.put(s.b.inputs["Base Color"], col); s.b.inputs["Roughness"].default_value = rough
    if emit: s.put(s.b.inputs["Emission Color"], col); s.b.inputs["Emission Strength"].default_value = emit
    if trans: s.b.inputs["Transmission Weight"].default_value = trans; s.b.inputs["IOR"].default_value = 1.08
    MAT[name] = s.m
plain("lamp", (1, .93, .82), 6); plain("glass", (.93, .97, .96), 0, .03, 1); plain("room", (.9, .62, .34), 1.2)
finish("white", (.70, .68, .64), .52, chip=.36); finish("grey", (.19, .195, .20), .55, chip=.30); finish("dark", (.035, .035, .037), .5, chip=.22, under=(.22, .22, .22)); finish("orange", (.46, .125, .035), .5, chip=.36); finish("yellow", (.60, .34, .03), .48, chip=.40)
finish("steel", (.40, .39, .375), .38, 1, chip=0, scratch=.6, grime=.45, wob=.18); finish("bright", (.62, .61, .59), .24, 1, chip=0, scratch=.5, grime=.30, wob=.10); finish("black", (.045, .043, .041), .72, chip=0, scratch=.2, grime=.35); finish("rubber", (.022, .022, .023), .82, chip=0, scratch=0, grime=.5)
finish("strap", (.42, .11, .03), .85, chip=0, scratch=0, grime=.6, extra=lambda s, c, r, m, h, e, b, d, f: (c, r, m, s.f("ADD", h, s.f("MULTIPLY", s.f("SINE", s.f("MULTIPLY", s.noise(1, 0), 900)), .1)))); finish("ystrap", (.55, .33, .04), .85, chip=0, scratch=0, grime=.6)
# ---- geometry
class K:
    def __init__(s): s.bm = bmesh.new(); s.m = []
    def slot(s, n):
        if n not in s.m: s.m.append(n)
        return s.m.index(n)
    def faces(s, fs, mat, smooth=True):
        k = s.slot(mat)
        for f in fs: f.material_index = k; f.smooth = smooth
    def box(s, c, d, mat="white", bev=.004, rot=None, seg=2):
        v = bmesh.ops.create_cube(s.bm, size=1)["verts"]; M = Matrix.Translation(c) @ (rot.to_4x4() if rot else Matrix()) @ Matrix.Diagonal((*d, 1)); bmesh.ops.transform(s.bm, matrix=M, verts=v); k = s.slot(mat); fs = {f for q in v for f in q.link_faces}
        for f in fs: f.material_index = k; f.smooth = False
        if bev and min(d) > bev*2.2:
            r = bmesh.ops.bevel(s.bm, geom=list({e for q in v for e in q.link_edges}), offset=bev, segments=seg, affect="EDGES", profile=.5)
            for f in r["faces"]: f.material_index = k; f.smooth = True
    def lathe(s, prof, mat="steel", n=24, a=(0, 0, 0), ax=(0, 0, 1), arc=tau, smooth=True, caps=True, mats=None):  # prof: (r, z) along ax from a. Repeated points make a hard edge
        a, q = V(a), V(ax).to_track_quat("Z", "Y"); rings = []; m = n if arc >= tau-1e-6 else n+1; full = arc >= tau-1e-6
        for r, z in prof: rings.append([s.bm.verts.new(a+q @ V((math.cos(i/n*arc)*r, math.sin(i/n*arc)*r, z))) for i in range(m)] if r > 1e-6 else [s.bm.verts.new(a+q @ V((0, 0, z)))])
        fs = []
        for j, (p, t) in enumerate(zip(rings, rings[1:])):
            if (V(prof[j])-V(prof[j+1])).length < 1e-7: continue
            L = []
            for i in range(n):
                i2 = (i+1) % len(p) if full else i+1; t2 = (i+1) % len(t) if full else i+1
                if len(p) == 1 and len(t) == 1: continue
                L.append(s.bm.faces.new((p[0], t[t2], t[i])) if len(p) == 1 else s.bm.faces.new((p[i], p[i2], t[0])) if len(t) == 1 else s.bm.faces.new((p[i], p[i2], t[t2], t[i])))
            s.faces(L, mats[j] if mats else mat, smooth); fs += L
        if caps and full:
            for r, rev in ((rings[0], True), (rings[-1], False)):
                if len(r) > 2: f = s.bm.faces.new(r[::-1] if rev else r); s.faces([f], mat, False)
        return fs
    def cyl(s, a, b, r, mat="steel", r2=None, n=16, ch=None):  # ends have a real chamfer
        a, b = V(a), V(b); L = (b-a).length; r2 = r if r2 is None else r2; ch = min(r, r2, L)*.12 if ch is None else ch
        p = [(r, 0), (r2, L)] if ch <= 0 else [(r-ch, 0), (r, ch), (r2, L-ch), (r2-ch, L)]; return s.lathe(p, mat, n, a, b-a)
    def pipe(s, pts, r, mat="steel", n=10, bend=None, close=False, caps=True):  # one bent tube, with a true radius at each corner
        P = [V(p) for p in pts]; bend = r*3 if bend is None else bend; path = []
        for i, p in enumerate(P):
            if not close and i in (0, len(P)-1) or bend <= 0: path.append(p); continue
            u, w = (P[i-1]-p), (P[(i+1) % len(P)]-p); lu, lw = u.length, w.length; u.normalize(); w.normalize(); an = u.angle(w, math.pi)
            if an > 3.05: path.append(p); continue
            t = min(bend/math.tan(an/2), lu*.48, lw*.48); k = max(2, int((math.pi-an)/.35)+1); a, c = p+u*t, p+w*t
            for j in range(k+1): q = j/k; path.append(a*(1-q)**2+p*2*q*(1-q)+c*q*q)
        s.sweep(path, lambda i: [(math.cos(k/n*tau)*r, math.sin(k/n*tau)*r) for k in range(n)], mat, close=close, caps=caps)
    def sweep(s, path, shape, mat, close=False, caps=True, up=None, smooth=True):
        N = len(path); d = [(path[(i+1) % N]-path[i-1 if i or close else 0]).normalized() if close or 0 < i < N-1 else ((path[1]-path[0]) if i == 0 else (path[-1]-path[-2])).normalized() for i in range(N)]
        x = (V(up)-d[0]*V(up).dot(d[0])).normalized() if up else d[0].orthogonal().normalized(); R = []
        for i in range(N):
            if i: x = d[i-1].rotation_difference(d[i]) @ x
            if up: x = (V(up)-d[i]*V(up).dot(d[i])); x = x.normalized() if x.length > 1e-4 else d[i].orthogonal().normalized()
            y = d[i].cross(x); R.append([s.bm.verts.new(path[i]+x*a+y*b) for a, b in shape(i)])
        m = len(R[0]); fs = [s.bm.faces.new((R[i][k], R[i][(k+1) % m], R[(i+1) % N][(k+1) % m], R[(i+1) % N][k])) for i in range(N if close else N-1) for k in range(m)]; s.faces(fs, mat, smooth)
        if caps and not close: s.faces([s.bm.faces.new(R[0][::-1]), s.bm.faces.new(R[-1])], mat, False)
    def band(s, path, w, t, mat, up, close=False): s.sweep([V(p) for p in path], lambda i: [(-t/2, -w/2), (t/2, -w/2), (t/2, w/2), (-t/2, w/2)], mat, close, up=up, smooth=False)  # a strap: w across, t thick, up is its outward side
    def sheet(s, fn, nu, nv, mat, t=.004, edge=None):  # a curved sheet with two sides and a rim. fn(u, v) in 0..1
        P = [[V(fn(i/nu, j/nv)) for j in range(nv+1)] for i in range(nu+1)]; n = [[None]*(nv+1) for _ in range(nu+1)]
        for i in range(nu+1):
            for j in range(nv+1): a = P[min(i+1, nu)][j]-P[max(i-1, 0)][j]; b = P[i][min(j+1, nv)]-P[i][max(j-1, 0)]; q = a.cross(b); n[i][j] = q.normalized() if q.length > 1e-9 else Z
        F, G = [[[s.bm.verts.new(P[i][j]+n[i][j]*k*t/2) for j in range(nv+1)] for i in range(nu+1)] for k in (1, -1)]; fs = []
        for i in range(nu):
            for j in range(nv): fs += [s.bm.faces.new((F[i][j], F[i+1][j], F[i+1][j+1], F[i][j+1])), s.bm.faces.new((G[i][j], G[i][j+1], G[i+1][j+1], G[i+1][j]))]
        s.faces(fs, mat); rim = []
        for i in range(nu): rim += [s.bm.faces.new((F[i][0], G[i][0], G[i+1][0], F[i+1][0])), s.bm.faces.new((F[i][nv], F[i+1][nv], G[i+1][nv], G[i][nv]))]
        for j in range(nv): rim += [s.bm.faces.new((F[0][j], F[0][j+1], G[0][j+1], G[0][j])), s.bm.faces.new((F[nu][j], G[nu][j], G[nu][j+1], F[nu][j+1]))]
        s.faces(rim, edge or mat, False)
    def plate(s, out, t, mat, M=None, ch=.002, back=None):  # a flat plate cut to an outline (x, z), front towards -Y, with a small chamfer round it
        M = M or Matrix(); out = list(out); out = out[::-1] if sum(a[0]*b[1]-a[1]*b[0] for a, b in zip(out, out[1:]+out[:1])) < 0 else out; O = [V((x, 0, z)) for x, z in out]; n = len(O); ins = []
        for i in range(n):
            a, b = (O[i]-O[i-1]).normalized(), (O[(i+1) % n]-O[i]).normalized(); q = V((-(a.z+b.z), 0, a.x+b.x)); q = q.normalized() if q.length > 1e-6 else V((-a.z, 0, a.x)); ins.append(O[i]+q*ch/max(.35, abs(q.dot(V((-a.z, 0, a.x))))))
        N = lambda p, y: s.bm.verts.new(M @ V((p.x, y, p.z))); r = [[N(p, 0) for p in ins], [N(p, ch) for p in O], [N(p, t-ch) for p in O], [N(p, t) for p in ins]]
        s.faces([s.bm.faces.new(r[0])], mat, False); s.faces([s.bm.faces.new(r[3][::-1])], back or mat, False); s.faces([s.bm.faces.new((r[j][i], r[j+1][i], r[j+1][(i+1) % n], r[j][(i+1) % n])) for j in range(3) for i in range(n)], back or mat, False)
    def bolt(s, p, d, r=.012, mat="steel", nut=False):  # washer, hexagon head with its corners turned off, and the end of the thread if it is a nut
        p, d = V(p), V(d).normalized(); s.lathe([(r*1.25, 0), (r*1.3, r*.06), (r*1.3, r*.18), (r*1.2, r*.24)], mat, 14, p, d); s.lathe([(r*.98, r*.2), (r, r*.3), (r, r*.75), (r*.86, r*.92)], mat, 6, p, d, smooth=False)
        if nut: s.lathe([(r*.5, r*.8), (r*.5, r*1.5), (r*.4, r*1.6)], mat, 8, p, d)
    def foot(s, x, y, w=.16, h=.12, t=.012, mat="steel", z=0):  # a plate bolted to the deck
        s.box((x, y, z+t/2), (w, h, t), mat, .003); [s.bolt((x+i*w*.32, y, z+t), Z, .013, "steel", True) for i in (-1, 1)]
    def clamp(s, x, y, a=0, z=0):  # a deck clamp: base, jaw and a wing screw
        R = Matrix.Rotation(a, 3, "Z"); q = lambda *c: V((x, y, z))+R @ V(c); s.box(q(0, 0, .010), (.17, .10, .020), "steel", .003, R); s.box(q(-.055, 0, .06), (.035, .08, .10), "orange", .006, R); s.box(q(.0, 0, .105), (.15, .07, .026), "orange", .006, R); s.cyl(q(.03, 0, .02), q(.03, 0, .165), .010, "bright", n=10); s.box(q(.03, 0, .165), (.075, .012, .020), "steel", .003, R); [s.bolt(q(k*.06, .034*(1 if k > 0 else -1), .020), Z, .010) for k in (-1, 1)]
    def done(s, name):
        bmesh.ops.recalc_face_normals(s.bm, faces=s.bm.faces); me = bpy.data.meshes.new(name); s.bm.to_mesh(me); s.bm.free(); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); [me.materials.append(MAT[m]) for m in s.m]; return o
def tris(o): return sum(len(p.vertices)-2 for p in o.data.polygons)
# ---- lettering: typeset in Barlow, or drawn stroke by stroke where a person did it by hand
def picture(name, w, h, px, build):  # white on black, straight on. build(scene collection) adds curves in metres, middle at 0
    s2 = bpy.data.scenes.new("pic"); m = bpy.data.materials.new("w"); b = m.node_tree; e = b.nodes.new("ShaderNodeEmission"); b.links.new(e.outputs[0], next(n for n in b.nodes if n.type == "OUTPUT_MATERIAL").inputs[0]); build(s2.collection, m)
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); cam.data.type = "ORTHO"; cam.data.ortho_scale = max(w, h); cam.location = (0, 0, 2); s2.collection.objects.link(cam); s2.camera = cam; s2.world = bpy.data.worlds.new("k"); s2.render.engine = "CYCLES"; s2.cycles.samples = 16; s2.cycles.use_denoising = False; s2.render.resolution_x = px; s2.render.resolution_y = round(px*h/w); s2.view_settings.view_transform = "Raw"; s2.render.image_settings.file_format = "PNG"
    f = str(pathlib.Path(bpy.app.tempdir)/f"{name}.png"); s2.render.filepath = f; bpy.ops.render.render(write_still=True, scene="pic"); im = bpy.data.images.load(f); im.colorspace_settings.name = "Non-Color"; im.name = name; im.pack(); bpy.data.scenes.remove(s2); return im
def words(col, m, text, size, x=0, y=0, font="Medium", al="CENTER", rot=0, sp=1.04):
    c = bpy.data.curves.new("t", "FONT"); c.body = text; c.font = FONT[font]; c.size = size; c.align_x = al; c.align_y = "CENTER"; c.space_character = sp; c.space_line = 1.02; o = bpy.data.objects.new("t", c); o.location = (x, y, 0); o.rotation_euler.z = rot; c.materials.append(m); col.objects.link(o)
STROKE = {"A": [(0, 0, .42, 1, .8, 0), (.15, .38, .68, .38)], "B": [(0, 0, 0, 1, .5, .95, .55, .7, .05, .54, .6, .45, .62, .12, 0, 0)], "C": [(.66, .85, .35, 1, .05, .7, .03, .3, .3, 0, .68, .14)], "D": [(0, 0, .02, 1, .5, .85, .68, .5, .5, .12, 0, 0)], "E": [(.6, 1, 0, .97, 0, 0, .62, .03), (0, .52, .5, .54)], "G": [(.66, .85, .35, 1, .05, .7, .03, .3, .3, 0, .68, .14, .68, .46, .42, .46)], "H": [(0, 0, 0, 1), (.62, 0, .62, 1), (0, .5, .62, .52)], "I": [(0, 0, .02, 1)], "J": [(.5, 1, .5, .2, .3, 0, .05, .15)], "K": [(0, 0, 0, 1), (.6, 1, .02, .45, .64, 0)], "L": [(0, 1, 0, 0, .55, .02)], "M": [(0, 0, .05, 1, .4, .3, .76, 1, .82, 0)], "N": [(0, 0, .02, 1, .6, 0, .64, 1)], "O": [(.35, 1, .05, .72, .03, .3, .32, 0, .64, .28, .66, .7, .35, 1)], "P": [(0, 0, 0, 1, .5, .95, .58, .7, .4, .5, .02, .48)], "R": [(0, 0, 0, 1, .5, .95, .56, .7, .05, .5, .62, 0)], "S": [(.6, .86, .3, 1, .05, .78, .3, .52, .6, .26, .32, 0, .02, .14)], "T": [(0, 1, .7, .98), (.35, 1, .34, 0)], "U": [(0, 1, .02, .25, .3, 0, .6, .22, .62, 1)], "V": [(0, 1, .36, 0, .7, 1)], "W": [(0, 1, .22, 0, .45, .7, .7, 0, .92, 1)], "Y": [(0, 1, .34, .5, .68, 1), (.34, .5, .33, 0)], "Z": [(0, 1, .6, 1, 0, 0, .64, .02)], "0": [(.3, 1, .04, .5, .3, 0, .56, .5, .3, 1)], "1": [(.05, .8, .25, 1, .25, 0)], "2": [(.03, .8, .3, 1, .56, .75, .02, 0, .6, .02)], "3": [(.04, .9, .5, .98, .24, .58, .58, .3, .3, 0, .02, .1)], "4": [(.42, 0, .42, 1, 0, .3, .6, .3)], "5": [(.55, 1, .08, 1, .05, .58, .5, .5, .5, .08, .02, .03)], "6": [(.5, 1, .08, .45, .2, 0, .52, .2, .4, .5, .1, .4)], "7": [(0, 1, .56, .98, .2, 0)], "8": [(.3, .52, .06, .78, .3, 1, .54, .78, .3, .52, .02, .22, .3, 0, .58, .22, .3, .52)], "9": [(.52, .6, .2, .5, .06, .8, .32, 1, .54, .7, .4, 0)], "a": [(.45, .5, .2, .55, .04, .25, .2, 0, .44, .2, .46, .52, .48, 0)], "r": [(.02, .52, .04, 0), (.04, .3, .2, .5, .38, .48)], "d": [(.44, .4, .18, .52, .03, .22, .2, 0, .44, .16), (.45, 1, .47, 0)], "-": [(0, .45, .35, .47)], ".": [(.05, 0, .07, .04)]}
def hand(col, m, text, size, x, y, w, seed=1, jit=.03, rot=0, passes=1):  # x, y: left foot of the first letter. w: width of the stroke
    q = random.Random(seed)
    for ch in text:
        if ch == " ": x += size*.42; continue
        wide = max(p[i] for p in STROKE[ch] for i in range(0, len(p), 2))
        for st in STROKE[ch]:
            for k in range(passes):
                pts = [(st[i], st[i+1]) for i in range(0, len(st), 2)]; c = bpy.data.curves.new("h", "CURVE"); c.dimensions = "3D"; c.bevel_depth = w/2; c.bevel_resolution = 2; c.resolution_u = 6; sp = c.splines.new("NURBS" if len(pts) > 3 else "POLY"); P = []
                for a, b in zip(pts, pts[1:]): P += [a] + ([((a[0]*2+b[0])/3, (a[1]*2+b[1])/3), ((a[0]+b[0]*2)/3, (a[1]+b[1]*2)/3)] if len(pts) > 3 else [])
                P.append(pts[-1]); sp.points.add(len(P)-1); sp.order_u = 3; sp.use_endpoint_u = True; ox, oy = q.gauss(0, w*.35*(k > 0)), q.gauss(0, w*.35*(k > 0)); cs, sn = math.cos(rot), math.sin(rot)
                for i, (a, b) in enumerate(P): a, b = x+a*size+q.gauss(0, jit*size)+ox, b*size+q.gauss(0, jit*size)+oy; sp.points[i].co = (a, y+b+a*sn, 0, 1); sp.points[i].radius = q.uniform(.72, 1.15)*(1 if 0 < i < len(P)-1 else .7)
                o = bpy.data.objects.new("h", c); c.materials.append(m); col.objects.link(o)
        x += (wide+.24)*size*q.uniform(.94, 1.08)
    return x
def line(col, m, pts, w, seed=0, jit=0):
    q = random.Random(seed); c = bpy.data.curves.new("l", "CURVE"); c.dimensions = "3D"; c.bevel_depth = w/2; sp = c.splines.new("POLY"); sp.points.add(len(pts)-1)
    for i, (a, b) in enumerate(pts): sp.points[i].co = (a+q.gauss(0, jit), b+q.gauss(0, jit), 0, 1); sp.points[i].radius = q.uniform(.7, 1.2)
    o = bpy.data.objects.new("l", c); c.materials.append(m); col.objects.link(o)
D = {}  # name: (builder, atlas size, two-sided)
def model(size=1024, **kw):
    def g(f): D[f.__name__] = (f, size, kw); return f
    return g
# ==== the yard ====
finish("soil", (.040, .027, .018), .95, chip=0, scratch=0, grime=.2, wob=.35, relief=.004); finish("cane", (.42, .30, .14), .8, chip=0, scratch=0, wob=.2)
def leafy(s, c, r, m, h, e, b, d, f): return s.mix(s.step(s.noise(11, 2), .35, .65), c, tuple(v*1.0 for v in (.13, .20, .035))), r, m, h
finish("leaf", (.045, .105, .018), .52, chip=0, scratch=0, grime=.25, wob=.3, extra=leafy); finish("lettuce", (.17, .30, .050), .5, chip=0, scratch=0, grime=.2, wob=.3); finish("lemonleaf", (.028, .075, .014), .34, chip=0, scratch=0, grime=.2, wob=.3); finish("bark", (.11, .075, .045), .9, chip=0, scratch=0, wob=.3)
finish("chilli", (.46, .018, .008), .22, chip=0, scratch=0, grime=.1, wob=.2); finish("tomato", (.50, .040, .012), .20, chip=0, scratch=0, grime=.1, wob=.25); finish("marigold", (.70, .20, .008), .7, chip=0, scratch=0, grime=.1, wob=.3); finish("lemon", (.66, .47, .035), .38, chip=0, scratch=0, grime=.1, wob=.12, relief=.0012)
def leaf(k, p, d, up, L, w, mat, droop=.4, fold=.25, n=3):  # a blade folded along its midrib, hanging over at the tip
    p, d, up = V(p), V(d).normalized(), V(up); s = d.cross(up); s = s.normalized() if s.length > .05 else d.orthogonal().normalized(); up = s.cross(d); N = k.bm.verts.new; R = []; prof = (.10, .95, .80, .02) if n == 3 else (.1, .75, 1, .62, .02)
    for i in range(n+1): t = i/n; c = p+d*L*t-up*droop*L*t*t; q = w/2*prof[i]; R.append((N(c+s*q+up*fold*q), N(c), N(c-s*q+up*fold*q)))
    k.faces([k.bm.faces.new((a[j], b[j], b[j+1], a[j+1])) for a, b in zip(R, R[1:]) for j in (0, 1)], mat)
def around(r, el): a = r.random()*tau; return V((math.cos(a)*math.cos(el), math.sin(a)*math.cos(el), math.sin(el)))
def box_(k):  # the lit box: white square tube, glass on four sides and in the lid, a steel tray, a lamp bar under the lid
    w, d, h0, h1, t = 2.4, .9, .28, 1.60, .040
    for x in (-1, 1):
        for y in (-1, 1): k.box((x*(w-t)/2, y*(d-t)/2, (h1+.012)/2), (t, t, h1-.012), "white"); k.foot(x*(w-t)/2, y*(d-t)/2, .15, .11)
    for z in (h0, .66, h1-t/2):
        for s in (-1, 1): k.box((0, s*(d-t)/2, z), (w-2*t, t, t), "white"); k.box((s*(w-t)/2, 0, z), (t, d-2*t, t), "white")
    k.box((0, 0, .47), (w-2*t, d-2*t+.012, .34), "steel", .006); k.box((0, 0, .642), (w-2*t-.03, d-2*t-.02, .012), "soil", 0)
    for s in (-1, 1): k.box((0, s*(d-t)/2, 1.12), (t*.8, t*.8, .88), "white"); [k.box((x*.575, s*(d/2-.010), 1.12), (1.11, .006, .88), "glass", 0) for x in (-1, 1)]; k.box((s*(w/2-.010), 0, 1.12), (.006, d-2*t, .88), "glass", 0); [k.bolt((x, s*d/2, z), (0, s, 0), .008) for x in (-1.18, -.6, 0, .6, 1.18) for z in (.66, 1.58)]
    k.box((0, 0, h1-.004), (w-2*t, d-2*t, .006), "glass", 0); k.box((0, 0, h1-.075), (2.0, .16, .05), "dark", .008); k.box((0, 0, h1-.104), (1.92, .10, .010), "lamp", 0); [k.pipe([(x, -.06, h1-.05), (x, -.06, h1-.012), (x, .06, h1-.012), (x, .06, h1-.05)], .006, "steel", 6, .01) for x in (-.8, .8)]
    for i in range(14): k.box((-.98+i*.15, 0, h1-.045), (.006, .15, .02), "dark", 0)
    k.pipe([(1.21, .30, .50), (1.30, .30, .50), (1.30, .30, .09), (1.30, .62, .035), (1.05, .95, .035)], .016, "rubber", 8, .06); k.lathe([(.03, 0), (.03, .02), (.02, .022), (.02, .05)], "steel", 6, (1.2, .30, .50), X); k.box((1.215, -.12, .47), (.05, .20, .16), "grey", .006); k.cyl((1.24, -.16, .50), (1.252, -.16, .50), .014, "orange", n=12); k.cyl((1.24, -.08, .50), (1.252, -.08, .50), .014, "steel", n=12)
def cress(k, r, x0, x1, y0, y1, n, mat="lettuce", h=.05, L=.03):
    for _ in range(n): p = V((r.uniform(x0, x1), r.uniform(y0, y1), .645)); u = Z+around(r, .3)*.4; q = p+u*h*r.uniform(.6, 1.2); leaf(k, q, around(r, .25), Z, L*r.uniform(.7, 1.3), L*.8, mat, .2, .3)
def lettuce(k, r, x, y, R):
    for i in range(20): a = i*2.4; e = .35+i*.055; d = V((math.cos(a)*math.cos(e), math.sin(a)*math.cos(e), math.sin(e))); leaf(k, (x+d.x*.02, y+d.y*.02, .65), d, Z, R*(1.1-.025*i), R*.85, "lettuce", -.15+.35*(i < 9), .35, 4)
@model(1024, two=True)
def PlanterBeans(k):
    box_(k); r = random.Random(3)
    for i in range(9):  # beans up their canes, tied in at the top
        x = -1.02+i*.255; k.cyl((x, .16, .60), (x+.02*math.sin(i*2), .15, 1.46), .006, "cane", n=6, ch=0); pts = [(x+.022*math.cos(t*.9), .16+.022*math.sin(t*.9), .65+t*.030) for t in range(int(26-4*math.sin(i*1.9)**2))]; k.pipe(pts, .0035, "leaf", 4, 0)
        for j, p in enumerate(pts[1:]):
            d = around(r, r.uniform(-.1, .5)); st = V(p)+d*.05
            if j % 2 == 0: leaf(k, V(p), d, Z, .055, .004, "leaf", 0, 0)
            for q in (-.9, 0, .9): e = Matrix.Rotation(q, 3, "Z") @ d; leaf(k, st, e, Z, r.uniform(.055, .095), .062, "leaf", .5, .2)
        for j in range(4): p = V(pts[min(len(pts)-1, 5+j*4)])+around(r, 0)*.03; k.pipe([p, p-Z*.05+around(r, 0)*.01, p-Z*r.uniform(.10, .15)], .0055, "lettuce", 5, .02)
    k.cyl((-1.1, .15, 1.44), (1.1, .15, 1.44), .006, "cane", n=6, ch=0)
    cress(k, r, -1.1, -.05, -.36, -.02, 620); [lettuce(k, r, .13+i*.235, -.21+.05*(i % 2), .13) for i in range(5)]
@model(1024, two=True)
def PlanterChillies(k):
    box_(k); r = random.Random(5)
    for i in range(8):
        x = -.98+i*.28; tom = i % 2; H = .62 if tom else .46; y = .06*math.sin(i*2.3); k.cyl((x, y, .60), (x, y, .66+H), .005, "cane", n=6, ch=0); k.pipe([(x+.01, y, .64), (x-.01, y+.01, .85), (x+.012, y, .64+H*.95)], .006, "leaf", 6, .05)
        for j in range(26 if tom else 30):
            z = .70+H*.92*(j/28); d = around(r, r.uniform(0, .6)); a = V((x, y, z)); L = (.17 if tom else .12)*(1.15-.6*j/28); k.pipe([a, a+d*L], .0025, "leaf", 4, 0)
            for q in ((-.8, .45), (.8, .45), (-.7, .75), (.7, .75), (0, 1)) if tom else ((-.7, .6), (.7, .7), (0, 1)): e = Matrix.Rotation(q[0], 3, "Z") @ d; leaf(k, a+d*L*q[1], e, Z, .085 if tom else .08, .042 if tom else .036, "leaf", .5, .25)
        for j in range(7 if tom else 9):
            d = around(r, 0); z = .74+r.random()*H*.62
            if tom: c = V((x, y, z))+d*.075; R_ = r.uniform(.022, .034); k.lathe([(0, -R_*.92), (R_*.55, -R_*.8), (R_*.95, -R_*.3), (R_, .1*R_), (R_*.8, R_*.62), (R_*.3, R_*.82), (0, R_*.72)], "tomato" if j < 5 else "lettuce", 14, c); [leaf(k, c+Z*R_*.75, around(r, .1), Z, .018, .007, "leaf", .3, 0) for _ in range(5)]
            else: a = V((x, y, z))+d*r.uniform(.05, .10); k.pipe([a+Z*.02, a], .002, "leaf", 4, 0); tip = a-Z*r.uniform(.07, .10)+d*.02; path = [a, a.lerp(tip, .33)+d*.006, a.lerp(tip, .7)+d*.004, tip]; k.sweep(path, lambda i: [(math.cos(q/7*tau)*(.009, .0085, .005, .0008)[i], math.sin(q/7*tau)*(.009, .0085, .005, .0008)[i]) for q in range(7)], "chilli")
@model(1024, two=True)
def PlanterFlowers(k):
    box_(k); r = random.Random(8); H = []
    for i in range(420):
        x, y = r.uniform(-1.08, 1.08), r.uniform(-.34, .34); z = .66+r.uniform(0, .30); d = around(r, r.uniform(-.1, .7)); a = V((x, y, z)); [leaf(k, a+d*q*.07, Matrix.Rotation(s, 3, "Z") @ d, Z, .042, .012, "leaf", .3, .1, 3) for q, s in ((.3, 1), (.3, -1), (.7, .8), (.7, -.8), (1, 0))] if i % 2 else leaf(k, a, d, Z, .08, .03, "leaf", .4, .2)
    for i in range(400):
        p = V((r.uniform(-1.08, 1.08), r.uniform(-.35, .35), r.uniform(.94, 1.08)))
        if all((p-q).xy.length > .092 for q in H): H.append(p)
    for p in H:
        up = (Z+around(r, 0)*.25).normalized(); q = up.to_track_quat("Z", "Y"); k.pipe([(p.x*.99, p.y*.97, .66), p-up*.02], .003, "leaf", 4, 0); R_ = r.uniform(.036, .050); k.lathe([(.004, -.026), (.012, -.018), (.013, -.002)], "leaf", 8, p, up)
        for ring, (rad, el, n) in enumerate(((1, .10, 11), (.82, .42, 10), (.60, .80, 8), (.36, 1.15, 5))):
            for j in range(n): a = (j+.5*(ring % 2))/n*tau+ring; d = q @ V((math.cos(a)*math.cos(el), math.sin(a)*math.cos(el), math.sin(el))); leaf(k, p+up*.003*ring, d, up, R_*rad, R_*.62, "marigold", .35, -.35, 3)
@model(1024, two=True)
def PlanterLemon(k):
    box_(k); r = random.Random(12); k.lathe([(.0, .0), (.15, 0), (.185, .02), (.21, .20), (.215, .205), (.215, .23), (.20, .235), (.185, .21), (.0, .21)], "terra", 28, (0, 0, .648)); k.lathe([(.18, 0), (0, .012)], "soil", 20, (0, 0, .855), caps=False)
    tr = [(0, 0, .85), (.012, .004, .98), (-.006, .0, 1.08), (.004, 0, 1.14)]; k.sweep([V(p) for p in tr], lambda i: [(math.cos(q/8*tau)*(.014, .011, .010, .008)[i], math.sin(q/8*tau)*(.014, .011, .010, .008)[i]) for q in range(8)], "bark"); tips = []
    for i in range(11): a = i*2.4; e = .15+.09*i; b = V((0, 0, 1.03+.011*i)); d = V((math.cos(a)*math.cos(e), math.sin(a)*math.cos(e), math.sin(e))); c = b+d*r.uniform(.15, .22); k.pipe([b, b.lerp(c, .5)+Z*.02, c], .004, "bark", 5, .02); tips += [b.lerp(c, t)+Z*.01 for t in (.35, .55, .75, .95, 1)]
    for p in tips:
        for _ in range(6): leaf(k, p, around(r, r.uniform(-.2, .9)), Z, r.uniform(.05, .075), .031, "lemonleaf", .35, .22, 4)
    for p in (V((.15, -.10, 1.05)), V((-.13, -.12, 1.10)), V((.02, .16, 1.04))): k.pipe([p+Z*.06, p+Z*.035], .002, "bark", 4, 0); k.lathe([(0, -.044), (.006, -.040), (.018, -.028), (.027, -.008), (.027, .008), (.018, .026), (.007, .034), (0, .035)], "lemon", 14, p)
finish("terra", (.33, .13, .065), .85, chip=0, scratch=.2, grime=.5, wob=.15)
def board_(k, face, W=2.2, H=1.2, z=1.42, out=None):  # a plate on two square posts, held by clamps, with an angle iron behind
    for x in (-.78, .78):
        k.box((x, .055, 1.0), (.07, .07, 2.0), "steel", .005); k.box((x, .055, 2.004), (.074, .074, .010), "steel", .002); k.box((x, .055, .007), (.24, .24, .014), "steel", .003); [k.bolt((x+i*.085, .055+j*.085, .014), Z, .014, "steel", True) for i in (-1, 1) for j in (-1, 1)]
        for s in (-1, 1): k.plate([(-.0, 0), (.08, 0), (.0, .10)], .008, "steel", Matrix.Translation((x+s*.035, .051, .014)) @ Matrix.Diagonal((s, 1, 1, 1)))
    for q in (-.36, .36): k.box((0, .012, z+q), (W*.94, .006, .05), "steel", .001); k.box((0, .026, z+q+.022), (W*.94, .030, .006), "steel", .001); [k.pipe([(x-.05, .02, z+q-.02), (x-.05, .098, z+q-.02), (x+.05, .098, z+q-.02), (x+.05, .02, z+q-.02)], .006, "bright", 6, .02) for x in (-.78, .78)]
    k.plate([(a, b) for a, b in (out or [(-W/2+.04, z-H/2), (W/2-.04, z-H/2), (W/2, z-H/2+.04), (W/2, z+H/2-.04), (W/2-.04, z+H/2), (-W/2+.04, z+H/2), (-W/2, z+H/2-.04), (-W/2, z-H/2+.04)])], .009, face, None, .002, "steel")
    for x in (-W/2+.09, -.78, 0, .78, W/2-.09):
        for q in (-.50, .50) if x not in (-.78, .78) else (-.36, .36):
            if not out or not (abs(x) > .85 or x == 0): k.bolt((x, 0, z+q), -Y, .012, "steel")
def face_(name, build, px=2048, W=2.2, H=1.2, z=1.42, **kw): im = picture(name, W, H, px, build); finish("f_"+name, kw.pop("col", (.028, .030, .032)), kw.pop("rough", .5), chip=kw.pop("chip", .34), under=(.36, .35, .34), pic=(im, W, H, 0, z), **kw)
@model(2048)
def Board3(k): face_("b3", lambda c, m: (words(c, m, "3", 1.36, 0, -.02),)); board_(k, "f_b3")
@model(2048)
def BoardName(k):
    def go(c, m): hand(c, m, "YARD", .36, -.94, .06, .066, 4, .022, .045, 2); hand(c, m, "3", .70, .50, -.30, .080, 9, .018, .03, 2); line(c, m, [(-.88, -.20), (-.3, -.17), (.36, -.13)], .055, 3, .01)
    face_("bname", go, pcol=(.70, .66, .56)); board_(k, "f_bname")
@model(2048)
def BoardOther(k): face_("bother", lambda c, m: (words(c, m, "The other", .30, 0, .30, "Regular"), words(c, m, "Yard 3", .60, 0, -.13)), col=(.030, .062, .050), pcol=(.72, .66, .46)); board_(k, "f_bother")
NAMES = ["ROSA", "NILS", "HEMBROM", "LUIS", "KIRAN", "MARIT"]
@model(2048)
def BoardNames(k):  # a hull plate from a ship that did not come home: white paint, one corner torn, the names scratched with a nail
    def go(c, m):
        for i, (t, d, x) in enumerate((("I. AALTO", "3-11", -.62), ("P. SORENG", "3-11", -.66), ("E. CONDORI", "9-11", -.60), ("T. LAINE", "14-11", -.64), ("O. MURMU", "20-11", -.61), ("", "2-12", -.6))):
            if t: hand(c, m, t, .105, x, .36-i*.165, .010, 20+i, .035, .015*math.sin(i*2), 2)
            hand(c, m, d, .095, .38+.03*math.sin(i*3), .36-i*.165, .009, 40+i, .035, 0, 2)
    face_("bnames", go, col=(.70, .68, .64), pcol=(.30, .29, .28), pdeep=1.2, chip=.46); board_(k, "f_bnames", 2.0, 1.1, 1.42, [(-.98, .90), (.52, .87), (.66, .93), (.72, .90), (.98, 1.13), (1.0, 1.93), (.95, 1.97), (-.70, 1.97), (-.98, 1.80)])
@model(2048)
def BoardChart(k):  # a road between rocks, scratched on bare plate by somebody with time
    def go(c, m):
        r = random.Random(6); P = [(-.86, -.36), (-.55, -.08), (-.28, -.20), (.02, .12), (.36, .02), (.60, .30), (.88, .24)]
        for i, (x, y) in enumerate(P): R_ = (.05, .09, .06, .11, .05, .075, .045)[i]; q = [(x+math.cos(a/14*tau)*R_*r.uniform(.82, 1.12), y+math.sin(a/14*tau)*R_*r.uniform(.82, 1.12)) for a in range(14)]; [line(c, m, q+q[:1], .006, i*7+j, .003) for j in range(2)]; hand(c, m, str(i+1), .055, x+R_+.02, y-R_-.05, .006, i, .04)
        for a, b in zip(P, P[1:]): n = 9; [line(c, m, [(a[0]+(b[0]-a[0])*(j+.25)/n, a[1]+(b[1]-a[1])*(j+.25)/n), (a[0]+(b[0]-a[0])*(j+.7)/n, a[1]+(b[1]-a[1])*(j+.7)/n)], .006, j, .002) for j in range(1, n-1)]
        for i in range(26): x, y = r.uniform(-1, 1), r.uniform(-.5, .5); line(c, m, [(x-.008, y), (x+.008, y+.003)], .008)
        hand(c, m, "BAD ICE", .06, -.42, -.40, .006, 5, .04, .05); hand(c, m, "GO ROUND", .06, -.12, .30, .006, 6, .04, -.04); line(c, m, [(.12, .28), (.06, .24)], .005); line(c, m, [(-.36, -.33), (-.30, -.27)], .005); line(c, m, [(-.86, .42), (-.36, .42)], .006); [line(c, m, [(x, .40), (x, .44)], .006) for x in (-.86, -.61, -.36)]; hand(c, m, "1 DAY", .055, -.72, .46, .006, 7, .04)
        line(c, m, [(.90, -.44), (.90, -.22), (.87, -.27)], .006); line(c, m, [(.90, -.22), (.93, -.27)], .006); hand(c, m, "SUN", .05, .83, -.52, .006, 8, .04)
    im = picture("bchart", 2.2, 1.2, 2048, go); finish("f_bchart", (.23, .225, .22), .46, .9, chip=0, scratch=.9, grime=.6, wob=.22, pic=(im, 2.2, 1.2, 0, 1.42), pcol=(.74, .73, .71), pdeep=1.0); board_(k, "f_bchart")
@model(2048)
def BoardList(k):
    L = "Gunnel Niemi|Rosa Quispe|Nils Huuva|Bhola Marandi|S. Hembrom|Luis Mamani|Ana Rojas|Elsa Rojas|Kiran Tudu|Marit Huuva|Jon Aikio|P. Condori|Ada Lindqvist|M. Soren".split("|")
    def go(c, m): words(c, m, "Worked here", .125, -.98, .46, al="LEFT"); line(c, m, [(-.98, .365), (.98, .365)], .008); [words(c, m, t, .098, -.98+.70*(i//6), .25-(i % 6)*.135, "Regular", "LEFT") for i, t in enumerate(L)]
    face_("blist", go, chip=.24); board_(k, "f_blist")
@model(1024)
def Clock(k):
    k.box((0, .06, 1.02), (.10, .10, 2.02), "steel", .006); k.box((0, .06, .008), (.30, .30, .016), "steel", .003); [k.bolt((i*.11, .06+j*.11, .016), Z, .015, "steel", True) for i in (-1, 1) for j in (-1, 1)]; [k.plate([(0, 0), (.09, 0), (0, .14)], .008, "steel", Matrix.Translation((s*.05, .056, .016)) @ Matrix.Diagonal((s, 1, 1, 1))) for s in (-1, 1)]
    z = 2.25; W, H = 1.6, .70; k.box((0, .105, z), (W, .012, H), "dark", .003)  # back, four sides, a face with four openings
    for s in (-1, 1): k.box((0, 0, z+s*(H/2-.008)), (W, .20, .016), "dark", .003); k.box((s*(W/2-.008), 0, z), (.016, .20, H), "dark", .003); k.box((0, -.088, z+s*(H/2-.045)), (W-.03, .012, .06), "dark", .002)
    for x in (-.765, -.375, 0, .375, .765): k.box((x, -.088, z), (.05 if abs(x) > .5 else .042 if x else .10, .012, .58), "dark", .002)
    k.box((0, .02, z), (W-.04, .006, H-.04), "black", 0)
    k.box((0, -.145, z+H/2+.012), (W*.98, .13, .008), "dark", .002, Matrix.Rotation(-.12, 3, "X"))
    k.pipe([(-.35, .06, z+H/2), (-.35, .06, z+H/2+.16), (-.35, -.30, z+H/2+.20)], .014, "steel", 8, .07); k.pipe([(.35, .06, z+H/2), (.35, .06, z+H/2+.16), (.35, -.30, z+H/2+.20)], .014, "steel", 8, .07); k.box((0, -.32, z+H/2+.20), (1.1, .075, .05), "dark", .008); k.box((0, -.325, z+H/2+.172), (1.04, .045, .008), "lamp", 0)
    for x in (-1, 1):
        for q in (-1, 1): k.bolt((x*.72, .111, z+q*.29), Y, .010)
    k.box((0, .15, z-.02), (.24, .08, .30), "grey", .006); k.pipe([(.05, .15, z-.17), (.05, .15, 1.6), (.055, .125, 1.5), (.055, .125, .10), (.12, .25, .02), (.5, .5, .02)], .011, "rubber", 6, .05); [k.box((.03, .118, q), (.08, .03, .012), "bright", 0) for q in (.5, 1.0, 1.4)]
    k.box((.0, .115, 1.98), (.18, .03, .20), "steel", .003)
@model(1024)
def Dish(k):
    k.box((0, 0, .008), (.42, .42, .016), "steel", .003); [k.bolt((i*.16, j*.16, .016), Z, .016, "steel", True) for i in (-1, 1) for j in (-1, 1)]; k.cyl((0, 0, .016), (0, 0, 1.42), .055, "white", n=20); k.cyl((0, 0, 1.36), (0, 0, 1.52), .072, "steel", n=20); [k.plate([(0, 0), (.12, 0), (0, .20)], .010, "steel", Matrix.Rotation(a, 4, "Z") @ Matrix.Translation((.054, -.005, .016))) for a in (0, tau/4, tau/2, tau*.75)]
    k.pipe([(.06, .03, .9), (.06, .03, .12), (.2, .2, .022), (.6, .3, .022)], .012, "rubber", 6, .06)
    c = V((0, .06, 1.62)); ax = V((0, -math.cos(.62), math.sin(.62))); q = ax.to_track_quat("Z", "X"); P = lambda x, y, z: c+q @ V((x, y, z)); f = lambda r: .115+r*r*.36
    for s in (-1, 1): k.box((s*.085, .02, 1.60), (.014, .16, .26), "steel", .004); k.bolt((s*.092, .03, 1.64), (s, 0, 0), .022, "steel")
    k.cyl(P(0, 0, -.05), P(0, 0, .125), .10, "steel", n=24); k.pipe([(0, .10, 1.40), (0, .24, 1.47), P(0, -.42 if False else .40, f(.4)-.02)], .014, "bright", 8, .03)
    k.lathe([(r, f(r)) for r in (.10, .22, .34, .46, .58, .70, .82, .92, 1.0)], "mesh", 48, c, ax, caps=False)
    for i in range(12): a = i/12*tau; k.sweep([P(math.cos(a)*r, math.sin(a)*r, f(r)-.020) for r in (.09, .3, .5, .7, .86, 1.0)], lambda i: [(-.004, -.013), (.004, -.013), (.004, .013), (-.004, .013)], "white", smooth=False, up=ax)
    for r in (.42, .72, 1.0): k.pipe([P(math.cos(i/36*tau)*r, math.sin(i/36*tau)*r, f(r)-.006) for i in range(36)], .009 if r < 1 else .013, "white", 6, 0, True)
    e = P(0, 0, .80)
    for i in range(3): a = i/3*tau+.52; k.pipe([P(math.cos(a)*.90, math.sin(a)*.90, f(.9)), P(math.cos(a)*.045, math.sin(a)*.045, .80)], .010, "steel", 8); k.box(P(math.cos(a)*.90, math.sin(a)*.90, f(.9)), (.04, .04, .03), "steel", .004)
    k.lathe([(.045, 0), (.062, .012), (.062, .05), (.05, .06), (.05, .20), (.035, .22)], "dark", 20, P(0, 0, .74), ax); k.lathe([(.0, 0), (.075, -.0), (.085, -.03), (.070, -.03), (.055, -.012)], "steel", 20, P(0, 0, .74), ax, caps=False)
    k.pipe([P(0, .05, .92), P(0, .12, .90), P(math.cos(.52+tau/3)*.5, math.sin(.52+tau/3)*.5+.03, .56)], .007, "rubber", 6, .05)
def flag_(k, mat):
    k.box((0, 0, .008), (.36, .36, .016), "steel", .003); [k.bolt((i*.13, j*.13, .016), Z, .015, "steel", True) for i in (-1, 1) for j in (-1, 1)]; k.lathe([(.055, 0), (.055, .30), (.046, .31), (.046, .34)], "steel", 20, (0, 0, .016)); [k.plate([(0, 0), (.10, 0), (0, .20)], .008, "steel", Matrix.Rotation(a, 4, "Z") @ Matrix.Translation((.052, -.004, .016))) for a in (0, tau/4, tau/2, tau*.75)]
    k.cyl((0, 0, .1), (0, 0, 4.0), .032, "bright", .024, 16); k.lathe([(.012, 0), (.026, .006), (.034, .035), (.026, .062), (0, .072)], "steel", 16, (0, 0, 4.0)); k.box((0, -.04, 1.15), (.02, .03, .16), "steel", .004); k.pipe([(0, -.035, 1.10), (.012, -.055, 1.2), (-.008, -.05, 1.6), (.01, -.036, 2.6), (0, -.034, 3.88)], .004, "rubber", 5, .1)
    top, w, h = 3.90, 1.5, 1.0; k.pipe([(0, 0, top+.012), (1.52, 0, top+.012), (1.53, 0, top-.02)], .006, "bright", 8, .01); k.pipe([(.03, 0, top+.012-.34), (.40, 0, top+.010)], .005, "bright", 6, 0); [k.box((0, 0, z), (.075, .075, .035), "steel", .004) for z in (top+.012, top-.33, top-1.0)]
    def fn(u, v):  # folded in a locker for years: the creases stay, and it bellies a little below the wire
        d = v**.8; y = d*(.050*math.sin(u*9.4+v*1.1)+.022*math.sin(u*21+2-v*2.3)+.012*math.sin(u*37+v*5)); cr = sum(.010*math.exp(-abs(u-c)*70) for c in (.25, .5, .75))+sum(.010*math.exp(-abs(v-c)*60) for c in (.34, .67)); return (.035+u*(w-.02*d*math.sin(v*3)), y+cr*(1 if v > .02 else .3), top-v*h+.012*math.sin(u*tau*2)*v)
    k.sheet(fn, 72, 40, mat, .0035)
    for i in range(9): x = .06+i*.176; k.pipe([(x+math.cos(a)*.0, math.cos(a)*.013, top+.002+math.sin(a)*.016) for a in [j/8*tau for j in range(8)]], .0022, "bright", 4, 0, True)
def cloth(s, c, r, m, h, e, big, mid, f): w = s.f("MULTIPLY", s.f("ADD", s.noise(900, 0, .5, (1, .05, .05)), s.noise(900, 0, .5, (.05, .05, 1))), .35); return c, r, m, s.f("ADD", h, w)
@model(1024)
def FlagOurs(k): im = picture("fours", 1.5, 1.0, 1024, lambda c, m: (words(c, m, "3", .78, 0, -.01),)); finish("f_fours", (.52, .135, .030), .9, chip=0, scratch=0, grime=.45, wob=.14, pic=(im, 1.5, 1.0, .785, 3.40), pcol=(.70, .67, .60), extra=cloth); flag_(k, "f_fours")
@model(1024)
def FlagTheirs(k):
    def go(c, m): words(c, m, "8", .62, -.32, -.01); [line(c, m, [(.18, y), (.62, y)], .10) for y in (-.18, .0, .18)]
    im = picture("ftheirs", 1.5, 1.0, 1024, go); finish("f_ftheirs", (.62, .37, .035), .9, chip=0, scratch=0, grime=.45, wob=.14, pic=(im, 1.5, 1.0, .785, 3.40), pcol=(.035, .035, .037), extra=cloth); flag_(k, "f_ftheirs")
@model(1024)
def Window(k):  # set in the wall of the hab, front towards -Y, middle at 0. Everything behind y .12 is inside the hull
    w, h = 2.0, 1.2; N = 40
    def ring(a, b, rr, y): return [V((max(-a/2+rr, min(a/2-rr, 0)) if False else 0, 0, 0))]
    def loop(W, H, R_, y):
        P = []
        for cx, cz, a0 in ((W/2-R_, H/2-R_, 0), (-W/2+R_, H/2-R_, tau/4), (-W/2+R_, -H/2+R_, tau/2), (W/2-R_, -H/2+R_, tau*.75)): P += [V((cx+math.cos(a0+i/6*tau/4)*R_, y, cz+math.sin(a0+i/6*tau/4)*R_)) for i in range(7)]
        return P
    L = [(w+.34, h+.34, .30, .16), (w+.34, h+.34, .30, .030), (w+.32, h+.32, .29, .020), (w+.20, h+.20, .23, .020), (w+.18, h+.18, .22, -.030), (w+.16, h+.16, .21, -.040), (w+.02, h+.02, .15, -.040), (w, h, .14, -.030), (w-.04, h-.04, .13, .050), (w-.10, h-.10, .11, .056)]; R_ = [[k.bm.verts.new(p) for p in loop(*q)] for q in L]; n = len(R_[0])
    for j in range(len(R_)-1): k.faces([k.bm.faces.new((R_[j][i], R_[j][(i+1) % n], R_[j+1][(i+1) % n], R_[j+1][i])) for i in range(n)], "white" if j < 3 else "steel", False)
    P = loop(w+.09, h+.09, .18, -.040); T = [0]; [T.append(T[-1]+(P[(i+1) % len(P)]-P[i]).length) for i in range(len(P))]
    for b in range(30):
        s = b/30*T[-1]; i = max(j for j in range(len(P)) if T[j] <= s+1e-9); k.bolt(P[i].lerp(P[(i+1) % len(P)], (s-T[i])/max(1e-6, T[i+1]-T[i])), -Y, .016, "bright")
    k.box((0, .056, 0), (w-.06, .012, h-.06), "glass", 0)
    # the room behind: a deep lit reveal, a sill with a mug on it, and a lamp
    for s in (-1, 1): k.box((s*(w/2-.03), .28, 0), (.02, .44, h), "liner", 0); k.box((0, .28, s*(h/2-.03)), (w, .44, .02), "liner", 0)
    k.box((0, .50, 0), (w, .02, h), "liner", 0); k.box((.35, .30, h/2-.055), (.7, .10, .03), "room", 0); k.box((0, .30, -h/2+.05), (w-.1, .38, .03), "wood", .006); k.lathe([(0, 0), (.036, 0), (.040, .01), (.040, .095), (.035, .095), (.035, .02), (0, .02)], "orange", 16, (-.52, .22, -h/2+.066)); k.pipe([(-.482, .22, -h/2+.09), (-.455, .22, -h/2+.10), (-.455, .22, -h/2+.135), (-.482, .22, -h/2+.145)], .005, "orange", 6, .012); [k.box((.42+.05*i, .30, -h/2+.17+.01*(i % 3)), (.036, .16, .20+.02*(i % 3)), ("orange", "grey", "wood", "dark")[i % 4], .003) for i in range(6)]
finish("liner", (.42, .39, .33), .8, chip=0, scratch=0, grime=.4); finish("wood", (.30, .165, .075), .62, chip=0, scratch=.5, grime=.4, wob=.25, extra=lambda s, c, r, m, h, e, b, d, f: (s.mix(s.step(s.noise(14, 5, .6, (.06, 1, 1)), .35, .65), c, (.17, .085, .036)), r, m, h))
def worn(s, c, r, m, h, e, big, mid, f):  # red paint over pine, gone where boots and snow were
    wood = s.mix(s.step(s.noise(16, 5, .6, (.05, 1, 1)), .35, .65), (.34, .20, .095), (.19, .10, .045)); q = s.add("ShaderNodeSeparateXYZ"); s.put(q.inputs[0], s.co); front = s.step(q.outputs[0], .10, .58); k = s.step(s.f("ADD", s.f("ADD", s.f("MULTIPLY", s.noise(15, 6, .7, (.22, 1, 1), 3), .62), s.f("MULTIPLY", e, .22)), s.f("MULTIPLY", front, .26)), .47, .52); return s.mix(k, c, wood), s.num(k, r, .82), m, s.f("SUBTRACT", h, s.f("MULTIPLY", k, .5))
finish("redwood", (.40, .030, .020), .48, chip=0, scratch=.4, grime=.5, extra=worn)
@model(1024)
def Sledge(k):
    W, L = .45, 1.1
    for i in range(4): y = -.165+i*.11; k.sheet(lambda u, v, y=y: (-.50+u*1.02, y-.048+v*.096, .225+.075*max(0, (u-.72)/.28)**2), 14, 2, "redwood", .018)
    for x in (-.36, .02, .34): k.box((x, 0, .198), (.055, W-.04, .026), "redwood", .003); [k.bolt((x, -.165+i*.11, .234), Z, .006, "steel") for i in range(4)]
    for s in (-1, 1):
        y = s*.19; pts = [V((-.54, y, .035)), V((-.45, y, .012)), V((.30, y, .012)), V((.44, y, .035)), V((.53, y, .105)), V((.57, y, .20)), V((.55, y, .27))]; P = []
        for a, b in zip(pts, pts[1:]): P += [a.lerp(b, t) for t in (0, .5)]
        P.append(pts[-1]); k.sweep(P, lambda i: [(-.004, -.013), (.004, -.013), (.004, .013), (-.004, .013)], "bright", up=Z, smooth=False)
        k.sweep([p+Z*.020 for p in P[1:-3]], lambda i: [(-.015, -.010), (.015, -.010), (.015, .010), (-.015, .010)], "redwood", up=Z, smooth=False)
        for x in (-.36, .02, .34): k.pipe([(x-.07, y, .034), (x-.045, y, .184), (x+.045, y, .184), (x+.07, y, .034)], .007, "bright", 6, .03)
    k.pipe([(.55, -.19, .27), (.555, 0, .272), (.55, .19, .27)], .009, "bright", 8, .02); k.pipe([(.55, -.12, .275), (.62, -.10, .20), (.70, -.02, .03), (.62, .10, .012), (.50, .16, .012), (.55, .20, .012), (.64, .13, .012), (.72, .05, .012), (.60, .12, .20), (.55, .12, .275)], .0055, "rope", 6, .05)
    st = [(-.10, -.36, .03), (-.10, -.26, .10), (-.10, -.222, .238), (-.10, 0, .245), (-.10, .222, .238), (-.10, .26, .10), (-.10, .36, .03)]; k.band(st, .040, .003, "strap", X) if False else k.sweep([V(p) for p in st], lambda i: [(-.020, -.0016), (.020, -.0016), (.020, .0016), (-.020, .0016)], "strap", up=X, smooth=False); k.clamp(-.10, -.40, -tau/4); k.clamp(-.10, .40, tau/4); k.box((-.10, -.10, .250), (.055, .05, .010), "steel", .002)
finish("rope", (.50, .43, .31), .9, chip=0, scratch=0, grime=.5, wob=.2)
@model(1024)
def Door(k):
    w, h = .90, 2.10
    k.box((0, 0, .010), (1.55, .80, .020), "steel", .004); [k.bolt((i*.68, j*.31, .020), Z, .016, "steel", True) for i in (-1, 0, 1) for j in (-1, 1) if i or True]
    for s in (-1, 1): k.box((s*(w/2+.045), 0, .02+h/2+.05), (.09, .15, h+.10), "grey", .005); k.pipe([(s*(w/2+.045), .30, .03), (s*(w/2+.045), .078, 1.15)], .018, "steel", 8); k.box((s*(w/2+.045), .30, .035), (.09, .09, .03), "steel", .004)
    k.box((0, 0, .02+h+.145), (w+.18, .15, .09), "grey", .005); k.box((0, 0, .045), (w, .15, .05), "steel", .004)
    M = Matrix.Translation((-w/2, -.03, .075)) @ Matrix.Rotation(-.42, 4, "Z"); g = K(); g.bm.free(); g.bm = bmesh.new(); g.m = k.m; W, H = w-.012, h-.03  # the leaf stands a little open, on its own three hinges
    cx, cz, R_ = W/2, 1.50, .15; n = 32  # a sheet with a round hole for the port
    for y, fl in ((-.022, False), (.022, True)):
        rim = [g.bm.verts.new((cx+math.cos(i/n*tau+tau/8)*R_, y, cz+math.sin(i/n*tau+tau/8)*R_)) for i in range(n)]; o = []
        for i in range(n): a = i/n*tau+tau/8; c, s = math.cos(a), math.sin(a); t = min((W-cx-.004)/abs(c) if abs(c) > 1e-6 else 9, ((H-cz-.004) if s > 0 else cz-.004)/abs(s) if abs(s) > 1e-6 else 9); o.append(g.bm.verts.new((cx+c*t, y, cz+s*t)))
        for i in range(n):
            j = (i+1) % n; p = (rim[i], rim[j], o[j], o[i]); g.faces([g.bm.faces.new(p[::-1] if fl else p)], "white", False); u, q = o[i].co, o[j].co
            if abs(u.x-q.x) > 1e-4 and abs(u.z-q.z) > 1e-4: cn = V((u.x if abs(abs(u.x-cx)-(W/2-.004)) < 1e-3 else q.x, y, u.z if abs(u.z-(H-.004)) < 1e-3 or abs(u.z-.004) < 1e-3 else q.z)); v = g.bm.verts.new(cn); g.faces([g.bm.faces.new((o[i], o[j], v) if not fl else (v, o[j], o[i]))], "white", False)
    for a, b in (((W/2, .006), (W, .012)), ((W/2, H-.006), (W, .012)), ((.006, H/2), (.012, H)), ((W-.006, H/2), (.012, H))): g.box((a[0], 0, a[1]), (b[0], .050, b[1]), "white", .003)
    for s in (-1, 1): g.lathe([(.150, 0), (.150, .030), (.158, .034), (.192, .034), (.198, .028), (.198, 0)], "steel", 36, (cx, s*.020, cz), (0, s, 0), caps=False); [g.bolt((cx+math.cos(i/10*tau)*.175, s*.054, cz+math.sin(i/10*tau)*.175), (0, s, 0), .009, "bright") for i in range(10)]
    g.lathe([(0, -.005), (.152, -.005), (.152, .005), (0, .005)], "glass", 32, (cx, 0, cz), Y, caps=False)
    for q in (.30, 1.05): g.sheet(lambda u, v, q=q: (.09+u*(W-.18), -.028-.006*(1-max(abs(2*u-1)**8, abs(2*v-1)**8)), q-.24+v*.5), 10, 10, "white", .004) if q < 1 else None
    g.lathe([(.034, 0), (.034, .012), (.020, .016), (.020, .055)], "steel", 16, (W-.09, -.024, 1.02), -Y); g.box((W-.155, -.080, 1.02), (.17, .022, .030), "bright", .007); g.lathe([(.034, 0), (.034, .012), (.020, .016), (.020, .055)], "steel", 16, (W-.09, .024, 1.02), Y); g.box((W-.155, .080, 1.02), (.17, .022, .030), "bright", .007); g.box((W, 0, 1.02), (.014, .040, .16), "steel", .002)
    for q in (.25, 1.0, 1.85): g.cyl((-.012, -.035, q-.055), (-.012, -.035, q+.055), .013, "steel", n=12); g.box((.05, -.027, q), (.10, .006, .09), "steel", .002); [g.bolt((.04+.035*i, -.030, q+.028*j), -Y, .006, "steel") for i in (0, 1) for j in (-1, 1)]
    bmesh.ops.transform(g.bm, matrix=M, verts=g.bm.verts); me = bpy.data.meshes.new("t"); g.bm.to_mesh(me); g.bm.free(); k.bm.from_mesh(me); [k.box((-w/2-.03, -.04, .075+q), (.05, .07, .10), "steel", .003) for q in (.25, 1.0, 1.85)]
@model(1024)
def Sign(k):
    k.box((0, .03, .008), (.30, .30, .016), "steel", .003); [k.bolt((i*.11, .03+j*.11, .016), Z, .015, "steel", True) for i in (-1, 1) for j in (-1, 1)]; k.cyl((0, .035, .016), (0, .035, 2.24), .030, "steel", n=18); k.lathe([(.033, 0), (.033, .02), (.0, .028)], "rubber", 14, (0, .035, 2.235)); [k.plate([(0, 0), (.07, 0), (0, .12)], .006, "steel", Matrix.Rotation(a, 4, "Z") @ Matrix.Translation((.029, -.003, .016)) if False else Matrix.Translation((0, .035, 0)) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Translation((.029, -.003, .016))) for a in (0, tau/4, tau/2, tau*.75)]
    def go(c, m): words(c, m, "7 km", .245, .27, -.005); line(c, m, [(-.66, .163), (.50, .163), (.655, 0), (.50, -.163), (-.66, -.163), (-.66, .163)], .013)
    def scraped(s, c, r, mt, h, e, big, mid, f):  # somebody took the name off with a blade
        q = s.add("ShaderNodeSeparateXYZ"); s.put(q.inputs[0], s.co); a = s.f("MULTIPLY", s.f("MULTIPLY", s.step(q.outputs[0], -.60, -.56), s.step(s.f("MULTIPLY", q.outputs[0], -1), .03, .08)), s.f("MULTIPLY", s.step(q.outputs[2], 1.87, 1.90), s.step(s.f("MULTIPLY", q.outputs[2], -1), -2.09, -2.06))); k = s.step(s.f("ADD", s.f("MULTIPLY", a, .55), s.f("MULTIPLY", s.noise(30, 5, .7, (.10, 1, 1), 2), .55)), .62, .70); return s.mix(k, c, (.44, .43, .41)), s.num(k, r, .34), s.num(k, mt, .95), s.f("SUBTRACT", h, k)
    im = picture("sgn", 1.4, .4, 1024, go); finish("f_sgn", (.012, .105, .050), .22, chip=.44, under=(.16, .075, .035), um=.2, ur=.8, grime=.5, pic=(im, 1.4, .4, 0, 1.98), extra=scraped)
    k.plate([(-.70, 1.78), (.52, 1.78), (.70, 1.98), (.52, 2.18), (-.70, 2.18)], .004, "f_sgn", Matrix.Translation((0, -.022, 0)), .001, "steel")
    for z in (1.86, 2.10): k.box((0, -.012, z), (.9, .012, .030), "steel", .002); k.pipe([(-.035, -.01, z), (-.035, .072, z), (.035, .072, z), (.035, -.01, z)], .005, "bright", 6, .025); [k.bolt((x, -.022, z), -Y, .007, "bright") for x in (-.40, -.035, .035, .40)]
finish("plastic", (.70, .67, .57), .42, chip=0, scratch=.8, grime=.55, wob=.08, relief=.0004)
@model(1024)
def Chair(k):  # the one-piece garden chair everybody has sat in
    M = "plastic"; sm = lambda a, b, t: (lambda q: q*q*(3-2*q))(max(0, min(1, (t-a)/(b-a))))
    seat = lambda u, v: V(((u-.5)*(.46-.04*v), -.24+v*.44, .425-.022*math.sin(math.pi*min(1, u))*math.sin(math.pi*min(1, v*1.1))-.035*v-.030*(1-min(1, v*7))**2*(1-min(1, v*7) > 0)))
    for i in range(7): a = .02+i*.139; k.sheet(lambda u, v, a=a: seat(a+u*.126, .05+v*.90), 4, 14, M, .0045)
    for v0, v1 in ((0, .10), (.90, 1.0)): k.sheet(lambda u, v, v0=v0, v1=v1: seat(u, v0+(v1-v0)*v), 24, 4, M, .0055)
    back = lambda u, v: V(((u-.5)*(.42+.09*math.sin(v*2.2)), .20+.115*v+.05*(2*u-1)**2*-1*(.4+.6*v)+.03, .39+v*(.46-.05*(2*u-1)**2)))
    for i in range(6): a = .11+i*.137; k.sheet(lambda u, v, a=a: back(a+u*.095, v*.90), 3, 14, M, .0045)
    k.sheet(lambda u, v: back(u, .86+v*.14), 26, 5, M, .0065); [k.sheet(lambda u, v, s=s: back(u*.10 if s < 0 else 1-u*.10, v), 3, 16, M, .0065) for s in (-1, 1)]
    k.pipe([back(i/20, 1.0) for i in range(21)], .0075, M, 8, 0)
    for s in (-1, 1):
        arm = [V((s*.262, .235, .665)), V((s*.285, .12, .668)), V((s*.292, -.04, .662)), V((s*.288, -.17, .652)), V((s*.275, -.245, .628))]; P = []
        for a, b in zip(arm, arm[1:]): P += [a.lerp(b, t/3) for t in range(3)]
        P.append(arm[-1]); k.sweep(P, lambda i: [(.027, -.006), (.030, .003), (.022, .008), (-.022, .008), (-.030, .003), (-.027, -.006), (-.022, -.002), (.022, -.002)], M, up=X)
        for top, bot, y in ((V((s*.275, -.245, .640)), V((s*.295, -.300, .012)), -1), (V((s*.225, .245, .66)), V((s*.275, .330, .012)), 1)):  # legs are open angles, wide at the top
            path = [top.lerp(bot, t/10)+V((s*.010*math.sin(t/10*3.1), 0, 0)) for t in range(11)]; w = lambda i: .040-.014*i/10; L = lambda i: [(0, 0), (w(i)*1.6, 0), (w(i)*1.6, .005), (.005, .005), (.005, w(i)*1.6), (0, w(i)*1.6)]; k.sweep(path, lambda i, y=y, s=s: [(a*-s, b*-y*1) for a, b in L(i)] if True else None, M, up=X, smooth=False); k.box(bot+V((-s*.018, -y*.016, .0)), (.05, .046, .010), M, .003)
        k.sheet(lambda u, v, s=s: V((s*(.225+.05*v), -.235+u*.44, .405+(.0 if u else 0)+v*(.02+.05*(1-math.sin(u*math.pi))))), 14, 3, M, .005)
        k.sheet(lambda u, v, s=s: V((s*(.245+.026*(1-v)), -.27+u*.055, .40+v*.24)), 3, 8, M, .005); k.sheet(lambda u, v, s=s: V((s*(.225+.010*v), .20+u*.05, .36+v*.31)), 3, 8, M, .005)
        k.clamp(s*.36, -.29, 0 if s > 0 else math.pi)
    st = [(-.262, .02, .665), (-.10, -.10, .56), (.08, -.11, .55), (.262, .02, .665)]; k.sweep([V(p) for p in st], lambda i: [(-.022, -.0016), (.022, -.0016), (.022, .0016), (-.022, .0016)], "black", up=(0, -.6, .8), smooth=False); k.box((-.01, -.125, .565), (.06, .012, .05), "steel", .003, Matrix.Rotation(-.9, 3, "X")); [k.sweep([V((s*.262, .02, .665)), V((s*.300, .02, .668)), V((s*.300, .02, .645)), V((s*.262, .02, .650))], lambda i: [(-.022, -.0016), (.022, -.0016), (.022, .0016), (-.022, .0016)], "black", up=Y, smooth=False) for s in (-1, 1)]
finish("zinc", (.58, .575, .56), .30, 1, chip=0, scratch=.3, grime=.35, wob=.12); finish("redplastic", (.48, .022, .014), .38, chip=0, scratch=.6, grime=.35)
@model(1024)
def Trolley(k):
    L0, L1, zb, zt = .72, .92, .48, .92  # basket: bottom and top length, floor and rim. The nose is towards +X
    P = lambda u, s, t: V((-.36+u*(L0+(L1-L0)*t)-.02*t, s*(.215+.055*t-(.03+.02*t)*u), zb+(zt-zb)*t+.05*u*(1-t)))
    rim = [P(0, -1, 1), P(1, -1, 1), P(1, 1, 1), P(0, 1, 1)]; k.pipe(rim, .0065, "zinc", 8, .05, True); k.pipe([P(0, -1, 0), P(1, -1, 0), P(1, 1, 0), P(0, 1, 0)], .005, "zinc", 6, .03, True); k.pipe([P(0, -1, .5), P(1, -1, .5), P(1, 1, .5), P(0, 1, .5)], .004, "zinc", 6, .04, True)
    for i in range(19): u = (i+.5)/19; k.pipe([P(u, -1, 1), P(u, -1, 0), P(u, 1, 0), P(u, 1, 1)], .0026, "zinc", 5, .012)
    for i in range(8): v = -1+(i+.5)/4; a, b = [P(1, -1, t).lerp(P(1, 1, t), (v+1)/2) for t in (1, 0)]; c, d = [P(0, -1, t).lerp(P(0, 1, t), (v+1)/2) for t in (0, 1)]; k.pipe([a, b, c, d], .0026, "zinc", 5, .012)
    for t in (.25, .75): k.pipe([P(0, -1, t), P(1, -1, t), P(1, 1, t), P(0, 1, t)], .0026, "zinc", 5, .03, True)
    for s in (-1, 1):
        k.pipe([(-.47, s*.235, 1.01), (-.40, s*.235, .90), (-.36, s*.222, .50), (-.30, s*.215, .20), (.10, s*.19, .165), (.42, s*.17, .165)], .012, "zinc", 10, .08); k.pipe([(.40, s*.172, .175), (.34, s*.19, .40), (.30, s*.20, .50)], .010, "zinc", 8, .05)
        for x, y in ((-.29, .215), (.40, .17)): k.cyl((x, s*y, .165), (x, s*y, .135), .014, "steel", n=12); k.pipe([(x-.028, s*y-.020, .062), (x-.010, s*y-.020, .135), (x-.010, s*y+.020, .135), (x-.028, s*y+.020, .062)], .004, "zinc", 6, .008); k.lathe([(.024, -.013), (.060, -.013), (.0625, -.009), (.0625, .009), (.060, .013), (.024, .013)], "rubber", 24, (x-.030, s*y, .0625), Y, caps=False); k.lathe([(0, -.015), (.026, -.015), (.026, .015), (0, .015)], "grey", 16, (x-.030, s*y, .0625), Y, caps=False); k.bolt((x-.030, s*y+.018, .0625), Y, .007); k.bolt((x-.030, s*y-.018, .0625), -Y, .007)
    for i in range(6): x = -.24+i*.12; k.pipe([(x, -.20, .172), (x, .20, .172)], .003, "zinc", 5)
    k.cyl((-.47, -.245, 1.01), (-.47, .245, 1.01), .015, "redplastic", n=16); [k.lathe([(.017, 0), (.022, .004), (.022, .034), (.017, .038)], "black", 14, (-.47, s*.245-.019, 1.01), Y) for s in (-1, 1)]; k.box((-.455, 0, 1.012), (.012, .16, .034), "redplastic", .004)
    q = random.Random(4)  # what is in it: a drill, wrenches, a coil of hose, a grease tin
    k.lathe([(.055, 0), (.060, .006), (.060, .15), (.052, .155), (.052, .165), (0, .165)], "yellow", 20, (.30, .06, .525)); k.cyl((-.10, -.06, .60), (.16, -.02, .62), .040, "orange", n=16); k.cyl((.16, -.02, .62), (.24, -.008, .626), .018, "steel", n=12); k.box((-.06, -.055, .55), (.05, .036, .13), "black", .010, Matrix.Rotation(.15, 3, "Y")); [k.pipe([(-.18+math.cos(a/9*tau)*.10, .10+math.sin(a/9*tau)*.08, .53+a*.0035) for a in range(28)], .010, "rubber", 6, 0)]
    for i in range(4): a = V((-.02+i*.05, .10, .545+.008*i)); b = a+V((.20, -.05+.03*i, .05)); k.pipe([a, b], .007, "bright", 6); k.lathe([(.010, -.005), (.020, -.005), (.020, .005), (.010, .005)], "bright", 10, b, Z, caps=False)
    for i in range(3): k.cyl((-.22+i*.05, -.14, .52), (-.24+i*.06, -.13+.02*i, .86+.05*i), .010, ("steel", "cane", "bright")[i], n=10); k.box((-.24+i*.06, -.13+.02*i, .87+.05*i), (.04, .10, .035), "steel" if i else "redplastic", .006)
    for i in range(9): u = i/8; k.pipe([P(u, -1, 1)+Z*.004, P(u, -.5, 1)+Z*(.022+.03*math.sin(u*5)**2), P(min(1, u+.1), 0, 1)+Z*(.03+.03*math.sin(u*4)**2), P(u, .5, 1)+Z*.022, P(u, 1, 1)+Z*.004], .0028, "strap", 4, .1)
    for i in range(6): s = -1+i*.4; k.pipe([P(0, s, 1)+Z*.006, P(.3, s, 1)+Z*(.025+.02*math.cos(s*2)), P(.7, s, 1)+Z*(.028+.02*math.cos(s*2)), P(1, s, 1)+Z*.006], .0028, "strap", 4, .1)
    k.clamp(-.06, -.30, -tau/4); k.clamp(-.06, .30, tau/4); [k.sweep([V((-.06, s*.29, .10)), V((-.06, s*.205, .175))], lambda i: [(-.016, -.0016), (.016, -.0016), (.016, .0016), (-.016, .0016)], "strap", up=X, smooth=False) for s in (-1, 1)]
def rust(s, c, r, m, h, e, big, mid, f):  # black iron, brown in the pits and hollows
    pit = s.step(s.f("ADD", s.f("MULTIPLY", s.noise(19, 8, .75, off=5), .75), s.f("MULTIPLY", big, .30)), .46, .60); col = s.mix(s.step(s.noise(45, 5, .7), .35, .65), (.105, .040, .016), (.20, .078, .026)); return s.mix(pit, c, col), s.num(pit, r, .93), m, s.f("ADD", s.f("SUBTRACT", h, s.f("MULTIPLY", s.step(s.noise(60, 4, .7), .55, .72), .9)), s.f("MULTIPLY", pit, .4))
finish("iron", (.050, .046, .043), .60, .55, chip=0, scratch=.25, grime=.3, wob=.2, relief=.0022, extra=rust); finish("shell", (.58, .55, .48), .8, chip=0, scratch=0, grime=.6, wob=.15)
@model(1024)
def Anchor(k):  # lying on two low chocks, arms flat, ring at +X. 2 m long, 1.3 m over the bills
    z = .17; rect = lambda a, b, c: [(-a+c, -b), (a-c, -b), (a, -b+c), (a, b-c), (a-c, b), (-a+c, b), (-a, b-c), (-a, -b+c)]
    k.sweep([V((-.80+i*.17, 0, z)) for i in range(11)], lambda i: rect(.052-.0016*i, .062-.0022*i, .014), "iron", up=Z)
    arc = [V((-.18-math.cos(a)*.72, math.sin(a)*.72, z)) for a in [(-1.16+2.32*i/24) for i in range(25)]]; arm = lambda i: rect(.050-.026*abs(i-12)/12, .068-.034*abs(i-12)/12, .012); k.sweep(arc, arm, "iron", up=Z); k.lathe([(0, 0), (.075, .01), (.09, .05), (.075, .10), (0, .12)], "iron", 12, (-.95, 0, z), X)
    for s in (-1, 1):  # palms, let in to the arms
        a = 1.16*.90*s; p = V((-.18-math.cos(a)*.665, math.sin(a)*.665, z)); t = V((math.sin(a), math.cos(a)*1, 0))*(1 if s > 0 else -1); t = V((math.sin(a)*s, math.cos(a)*s, 0)); n = V((math.cos(a), -math.sin(a), 0)); out = [(-.15, -.05), (-.13, -.13), (.05, -.12), (.17, 0), (.05, .12), (-.13, .13), (-.15, .05)]; M = Matrix.Translation(p) @ Matrix((t, n, Z)).transposed().to_4x4(); k.plate(out, .024, "iron", M, .006)
    k.lathe([(.034, 0), (.034, .16)], "iron", 14, (.80, 0, z-.08), Z); R_ = .115; k.pipe([(.80+R_*.86+math.cos(a/22*tau)*R_, math.sin(a/22*tau)*R_, z+.018*math.sin(a/22*tau)) for a in range(22)], .017, "iron", 10, 0, True)
    st = [V((.63, 0, z-.03)), V((.63, 0, z+.16)), V((.63, 0, z+.62)), V((.63, 0, z+.90))]; k.cyl((.63, 0, .02), (.63, 0, .86), .030, "iron", .024, 14); k.lathe([(0, 0), (.036, .012), (.046, .045), (.036, .078), (0, .09)], "iron", 14, (.63, 0, .84)); k.lathe([(.044, 0), (.048, .006), (.048, .02), (.040, .024)], "iron", 14, (.63, 0, z+.055)); k.box((.63, 0, z+.095), (.09, .012, .020), "iron", .003)
    r = random.Random(3); k.lathe([(.021, 0), (.018, .008), (.011, .014), (.008, .014), (.006, .009), (0, .009)], "shell", 9, (-.05, -.010, z+.061), (.1, -.1, 1)); [k.box((-.05+math.cos(i/9*tau)*.016, -.010+math.sin(i/9*tau)*.016, z+.068), (.003, .005, .010), "shell", 0, Matrix.Rotation(i/9*tau, 3, "Z")) for i in range(9)]
    for x in (-.45, .35): k.box((x, 0, .055), (.10, .34, .11), "wood", .008); k.sweep([V((x, -.15, .10)), V((x, -.085, z+.02)), V((x, -.045, z+.066)), V((x, .045, z+.066)), V((x, .085, z+.02)), V((x, .15, .10))], lambda i: [(-.030, -.004), (.030, -.004), (.030, .004), (-.030, .004)], "iron", up=X, smooth=False); [k.clamp(x, s*.23, s*tau/4) for s in (-1, 1)]
    for s in (-1, 1): p = arc[3 if s < 0 else 21]; k.box((p.x, p.y, .05), (.14, .14, .10), "wood", .008); k.clamp(p.x-.13, p.y, math.pi)
@model(512)
def SuitRail(k):  # where a spare suit hangs, by the airlock. The suit itself is SM_Suit
    for x in (-1, 1): k.pipe([(x*.95, 0, .02), (x*.95, 0, 2.46)], .024, "yellow", 12); k.foot(x*.95, 0, .22, .16); k.pipe([(x*.95, .32, .02), (x*.95, .0, .9)], .014, "yellow", 8); k.foot(x*.95, .32, .12, .09)
    k.pipe([(-1.0, 0, 2.46), (1.0, 0, 2.46)], .024, "yellow", 12); [k.lathe([(.030, 0), (.034, .006), (.034, .05), (.030, .056)], "steel", 12, (x-.028, 0, 2.46), X) for x in (-.95, .95)]
    for x in (-.46, .46): k.pipe([(x, 0, 2.49), (x, .034, 2.47), (x, .03, 2.41), (x, 0, 2.37), (x, 0, 2.31), (x, -.03, 2.28), (x, -.03, 2.25)], .007, "bright", 8, .02); k.box((x, .0, 2.325), (.05, .03, .03), "orange", .006)
    k.box((.95, -.04, 1.45), (.13, .004, .17), "paper", 0)
finish("paper", (.66, .62, .52), .95, chip=0, scratch=0, grime=.3)
@model(1024)
def Rack(k):  # the shelf for stones, 5.6 m long, two steps: open steel, each place with a low lip and a strap to hold the stone down
    for x in (-2.7, -.9, .9, 2.7):
        k.box((x, .42, .52), (.05, .05, 1.0), "steel", .004); k.box((x, -.38, .27), (.05, .05, .50), "steel", .004); k.box((x, .02, .505), (.05, .82, .05), "steel", .004); k.box((x, .28, 1.0), (.05, .56, .05), "steel", .004); k.box((x, .02, .035), (.05, .85, .05), "steel", .004); [k.foot(x, y, .20, .12) for y in (-.38, .42)]
    for z, y0 in ((.53, -.38), (1.03, .02)):
        for i in range(5): k.box((0, y0+.02+i*.11, z+.006), (5.6, .075, .012), "grey", .002)
        k.box((0, y0-.03, z+.022), (5.6, .010, .07), "yellow", .002); k.box((0, y0+.50, z+.022), (5.6, .010, .07), "grey", .002); [k.bolt((x, y0-.035, z+.012), -Y, .009) for x in (-2.7, -.9, .9, 2.7)]
@model(256)
def Flap(k):  # one figure of the clock. The game picks the figure; the picture is T_KpFigures
    k.sheet(lambda u, v: (-.150+u*.30, 0, -.26+v*.515), 1, 1, "white", .004)
# ==== pictures and baking ====
SHIPPART = pathlib.Path(__file__).with_name("keeps_ship.py")
if SHIPPART.exists(): exec(SHIPPART.read_text())
finish("mesh", (.60, .585, .555), .55, chip=.2)
def light():
    s = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); s.data.energy = 5; s.data.angle = .009; s.rotation_euler = V((.35, -.55, .76)).to_track_quat("Z", "Y").to_euler(); sc.collection.objects.link(s); f = bpy.data.objects.new("fill", bpy.data.lights.new("fill", "SUN")); f.data.energy = .22; f.rotation_euler = V((-.5, -.6, .2)).to_track_quat("Z", "Y").to_euler(); sc.collection.objects.link(f)
    w = bpy.data.worlds.new("w"); b = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND"); b.inputs[0].default_value = (.5, .5, .5, 1); b.inputs[1].default_value = .035; sc.world = w; sc.view_settings.view_transform = "AgX"
def shoot(o, out, views=((-.6, -1, .45),), px=900, zoom=1.0):
    P = [o.matrix_world @ V(c) for c in o.bound_box]; c = sum(P, V())/8; R_ = max((p-c).length for p in P); cam = sc.camera
    if not cam: cam = sc.camera = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); cam.data.lens = 60
    sc.render.resolution_x = sc.render.resolution_y = px; sc.cycles.samples = 40; sc.cycles.use_denoising = True
    for i, v in enumerate(views): d = V(v[:3]).normalized(); at = c+(V(v[3:6]) if len(v) > 5 else V()); z = v[6] if len(v) > 6 else 1; cam.location = at+d*R_*3.9*z*zoom; cam.data.clip_start = .01; cam.rotation_euler = (at-cam.location).to_track_quat("-Z", "Y").to_euler(); sc.render.filepath = f"{out}_{i}.png"; bpy.ops.render.render(write_still=True)
def bake(o, size):
    if not any(m.get("bake") for m in o.data.materials): return
    for x in sc.objects: x.select_set(x is o)
    bpy.context.view_layer.objects.active = o; me = o.data; [me.uv_layers.remove(l) for l in list(me.uv_layers)]; me.uv_layers.new(name="uv"); keep = [i for i, m in enumerate(me.materials) if not m.get("bake")]
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.smart_project(angle_limit=1.1, island_margin=2.2/size, area_weight=.3); bpy.ops.object.mode_set(mode="OBJECT")
    sc.render.bake.margin = max(3, size//256); sc.render.bake.use_selected_to_active = False; ims = {}
    for kind in ("color", "orm", "normal"):
        im = bpy.data.images.new(f"T_Kp{o['n']}_{kind}", size, size, alpha=False); im.colorspace_settings.name = "sRGB" if kind == "color" else "Non-Color"; undo = []; tmp = []
        for m in me.materials:
            t = m.node_tree; x = t.nodes.new("ShaderNodeTexImage"); x.image = im; t.nodes.active = x; tmp.append((t, x))
            if kind == "normal": continue
            b = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED"); q = next(n for n in t.nodes if n.type == "OUTPUT_MATERIAL"); e = t.nodes.new("ShaderNodeEmission"); src = lambda n: (b.inputs[n].links[0].from_socket if b.inputs[n].is_linked else None)
            def feed(sock, n): s_ = src(n); (t.links.new(s_, sock) if s_ else setattr(sock, "default_value", b.inputs[n].default_value))
            ex = [e]
            if kind == "color": feed(e.inputs[0], "Base Color")
            else: c = t.nodes.new("ShaderNodeCombineColor"); ao = t.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples = 16; ao.inputs["Distance"].default_value = .35; t.links.new(ao.outputs["AO"], c.inputs[0]); feed(c.inputs[1], "Roughness"); feed(c.inputs[2], "Metallic"); t.links.new(c.outputs[0], e.inputs[0]); ex += [c, ao]
            t.links.new(e.outputs[0], q.inputs[0]); undo.append((t, b, q, ex))
        sc.cycles.samples = 12 if kind != "normal" else 24; sc.cycles.use_denoising = False; bpy.ops.object.bake(type="NORMAL" if kind == "normal" else "EMIT")
        for t, b, q, ex in undo: t.links.new(b.outputs[0], q.inputs[0]); [t.nodes.remove(n) for n in ex]
        for t, x in tmp: t.nodes.remove(x)
        im.filepath_raw = str(OUT/f"{im.name}.png"); im.file_format = "PNG"; im.save(); ims[kind] = im
    m = bpy.data.materials.new("Kp_"+o["n"]); t = m.node_tree; b = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED"); g = [t.nodes.new("ShaderNodeTexImage") for _ in range(3)]
    for x, kd in zip(g, ims): x.image = ims[kd]
    sp = t.nodes.new("ShaderNodeSeparateColor"); nm = t.nodes.new("ShaderNodeNormalMap"); t.links.new(g[0].outputs[0], b.inputs["Base Color"]); t.links.new(g[1].outputs[0], sp.inputs[0]); t.links.new(sp.outputs[1], b.inputs["Roughness"]); t.links.new(sp.outputs[2], b.inputs["Metallic"]); t.links.new(g[2].outputs[0], nm.inputs["Color"]); t.links.new(nm.outputs[0], b.inputs["Normal"])
    idx = [p.material_index for p in me.polygons]; old = [q for q in me.materials]; me.materials.clear(); me.materials.append(m); mp = {}
    for i, q in enumerate(old):
        if q.get("bake"): mp[i] = 0
        else: me.materials.append(q); mp[i] = len(me.materials)-1
    me.polygons.foreach_set("material_index", [mp[i] for i in idx]); me.update()
light(); FAIL = []
if WHAT == "fit":  # every part on every boat: finds the places that depend on the hull, writes them down, takes pictures. Third word: 1 or 2, which answers to show
    import json; sys.path.insert(0, str(pathlib.Path(__file__).parent)); from keeps_fit import FIT; G_ = ROOT/"assets/game"; J = ROOT/"art/blender/keeps_fit.json"; done = json.loads(J.read_text()) if J.exists() else {}; PART = {}; SHOWN = int(os.environ.get("ANSWER", "1"))
    for b, rows in FIT.items():
        if ONLY and b not in ONLY: continue
        [bpy.data.objects.remove(o) for o in list(sc.objects) if o.type == "MESH" and not o.name.startswith("SM_Kp")]; info = json.loads((G_/f"{b.lower()}_parts.json").read_text()); hull = []
        for n, q in info.items():
            if not (G_/f"{n}.fbx").exists() or n.endswith(("bag_open", "bag_folded")) or "hoop" in n or "wedge" in n: continue
            old = set(sc.objects); bpy.ops.import_scene.fbx(filepath=str(G_/f"{n}.fbx"))
            for o in set(sc.objects)-old: o.location = V(q.get("pivot_m") or (0, 0, 0)); hull.append(o)
            for m in {m for o in set(sc.objects)-old for m in o.data.materials if m}:
                x = next(i for i in m.node_tree.nodes if i.type == "BSDF_PRINCIPLED"); k = m.name.split(".")[0].replace("M_", ""); k = k[5:] if k.startswith("wren_") and not (G_/f"{k}_color.png").exists() else k; f = next((c for c in (G_/f"{k}_color.png", G_/f"{b.lower()}_{k}_color.png") if c.exists()), None)
                if f: t = m.node_tree.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(str(f), check_existing=True); m.node_tree.links.new(t.outputs[0], x.inputs["Base Color"])
                else: x.inputs["Base Color"].default_value = dict(aluminium=(.6, .6, .58, 1), steel=(.42, .41, .39, 1), radiator=(.05, .05, .05, 1), window=(.02, .02, .03, 1)).get(k, (.06, .06, .06, 1))
        bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); out = []; [setattr(o, "hide_viewport", True) for o in sc.objects if o.name.startswith("SM_Kp")]; bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); tot = 0
        for row, way, part, at, turn, size in rows:
            if None in at:
                up = turn[0] != "down"; hit, p, n, _, ob, _ = sc.ray_cast(dg, V((at[0], at[1], -30 if up else 30)), Z if up else -Z); assert hit, (b, part, at); at = tuple(p); q = Matrix.Rotation(math.radians(turn[1]), 3, "Z")
                if up and part == "LampPod": q = Matrix.Rotation(math.pi, 3, "X") @ q
                if turn[0] == "skin": z = -n; x = (X-z*X.dot(z)).normalized(); q = Matrix((x, z.cross(x), z)).transposed() @ q
                say(b, part, "on", ob.name, [round(v, 2) for v in p], "facing", [round(v, 2) for v in n])
            elif turn[0] == "leg": q = V(turn[1:]).to_track_quat("Z", "Y").to_matrix()
            else: q = Matrix.Rotation(math.radians(turn[2]), 3, "Z") @ Matrix.Rotation(math.radians(turn[1]), 3, "Y") @ Matrix.Rotation(math.radians(turn[0]), 3, "X")
            w = q.to_quaternion(); out.append([row, way, part, [round(v, 4) for v in at], [round(v, 5) for v in (w.x, w.y, w.z, w.w)], round(size, 4)])
            if part not in PART: k = K(); D[part][0](k); PART[part] = k.done("SM_Kp"+part); PART[part].hide_render = True; PART[part].hide_viewport = True
            if way == SHOWN: o = bpy.data.objects.new("fit", PART[part].data); sc.collection.objects.link(o); o.matrix_world = Matrix.Translation(at) @ q.to_4x4() @ Matrix.Diagonal((size, size, size, 1)); tot += tris(o)
        done[b] = out; J.write_text(json.dumps(done).replace("], [", "],\n [")); say(b, len(out), "parts, triangles shown", tot)
        P = [o.matrix_world @ V(c) for o in hull for c in o.bound_box]; lo, hi = [V([f(p[i] for p in P) for i in range(3)]) for f in (min, max)]; c = (lo+hi)/2; L = hi.x-lo.x
        if not sc.camera: sc.camera = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(sc.camera); sc.camera.data.lens = 60; sc.camera.data.clip_end = 500
        sc.render.resolution_x, sc.render.resolution_y = 1600, 900; sc.cycles.samples = 24; sc.cycles.use_denoising = True; sc.world.node_tree.nodes["Background"].inputs[1].default_value = .10
        for i, (d, off, z) in enumerate((((-.75, -1, .32), (0, 0, 0), 1.55), ((-1, -.55, .15), (-L*.36, 0, 0), .72), ((.8, -1, -.35), (L*.05, 0, -1), 1.25), ((.55, -1, .7), (L*.18, 0, 0), .95))):
            if os.environ.get("VIEWS", "0123").find(str(i)) < 0: continue
            at = c+V(off); d = V(d).normalized(); sc.camera.location = at+d*L*z; sc.camera.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler(); sc.render.filepath = str(PIC/f"{b}_{SHOWN}_{i}.png"); bpy.ops.render.render(write_still=True)
    sys.exit()
VIEWS = {}
for n, (f, size, kw) in D.items():
    if ONLY and n not in ONLY: continue
    try: k = K(); f(k); o = k.done("SM_Kp"+n)
    except Exception as ex:
        import traceback; traceback.print_exc(); FAIL.append(n); continue
    o["n"] = n; say(n, "triangles", tris(o), "size", [round(x, 2) for x in o.dimensions])
    if WHAT == "bake" and n != "Flap":
        bake(o, size); [x.select_set(x is o) for x in sc.objects]; bpy.ops.export_scene.fbx(filepath=str(OUT/f"SM_Kp{n}.fbx"), use_selection=True, mesh_smooth_type="FACE", add_leaf_bones=False, use_tspace=False); say("baked", n)
    elif WHAT == "bake":
        [x.select_set(x is o) for x in sc.objects]; bpy.context.view_layer.objects.active = o; uv = o.data.uv_layers.new(name="uv").data
        for p in o.data.polygons:
            for l in p.loop_indices: c = o.data.vertices[o.data.loops[l].vertex_index].co; uv[l].uv = ((c.x+.15)/.30, (c.z+.26)/.515)
        bpy.ops.export_scene.fbx(filepath=str(OUT/"SM_KpFlap.fbx"), use_selection=True, mesh_smooth_type="FACE", add_leaf_bones=False)
        im = picture("figs", 11*.30, .515, 2816, lambda c, m: ([words(c, m, str(i), .60, -1.5+i*.30, -.005) for i in range(10)], [line(c, m, [(1.44, y), (1.56, y)], .030) for y in (-.09, .09)])); im.filepath_raw = str(OUT/"T_KpFigures.png"); im.file_format = "PNG"; im.save()
    if PIC: PIC.mkdir(parents=True, exist_ok=True); shoot(o, PIC/n, kw.get("views", ((-.55, -1, .42),)))
    o.hide_render = True; o.hide_viewport = False
say("done, failed:", FAIL)
