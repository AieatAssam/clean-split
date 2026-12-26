"""Rosa's bench with the piece from fourteen on it. The ice is real geometry: sawn faces, broken faces with their ripples, air-filled cracks, strings of bubbles, a cloudy heart, rock dust in one corner.
It is lit by the game's own Sun and by a picture of the yard taken in the engine from where it stands, and path traced from the one place the lens stands in the claim scene (docs/08-story.md, 6).
blender -b --factory-startup -P art/blender/claim.py -- build|look|bake|export [key=value ...]   One unit is a metre; +X away from the lens, +Y to its left, Z up, 0 the bench top under the ice."""
import bpy, bmesh, sys, math, random, pathlib, time, numpy as np
from mathutils import Vector as V, Matrix, noise
ROOT = pathlib.Path(__file__).resolve().parents[2]; OUT = ROOT/"assets/game/claim"; OUT.mkdir(parents=True, exist_ok=True)
ARG = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else ["build"]; DO = ARG[0]; KW = dict(a.split("=", 1) for a in ARG[1:]); BLEND = KW.get("blend", str(OUT/"claim.blend"))
YAW = float(KW.get("yaw", 290)); EYE = V((-1.95, 0, .46)); AIM = V((0, 0, .18)); SUN = 9.5; RAIL = .04  # which way the lens looks in the yard; where it stands; how far it drifts to each side
az = math.atan2(.24, .52)-math.radians(YAW); S_ = V((math.hypot(.52, .24)*math.cos(az), -math.hypot(.52, .24)*math.sin(az), .82)).normalized()  # to the Sun, y turned over from the engine's
rng = np.random.default_rng(14); R_ = random.Random(14)
# ---------------------------------------------------------------- noise on numpy points
LAT = np.random.default_rng(5).random((64, 64, 64), np.float32)
def vn(p):  # value noise, 0 to 1
    i = np.floor(p).astype(np.int32); f = (p-i).astype(np.float32); f = f*f*(3-2*f); i &= 63; j = (i+1) & 63; x0, y0, z0, x1, y1, z1 = i[..., 0], i[..., 1], i[..., 2], j[..., 0], j[..., 1], j[..., 2]; fx, fy, fz = f[..., 0], f[..., 1], f[..., 2]
    a = LAT[x0, y0, z0]*(1-fx)+LAT[x1, y0, z0]*fx; b = LAT[x0, y1, z0]*(1-fx)+LAT[x1, y1, z0]*fx; c = LAT[x0, y0, z1]*(1-fx)+LAT[x1, y0, z1]*fx; d = LAT[x0, y1, z1]*(1-fx)+LAT[x1, y1, z1]*fx; return (a*(1-fy)+b*fy)*(1-fz)+(c*(1-fy)+d*fy)*fz
def fbm(p, o=3):
    s = np.zeros(p.shape[:-1], np.float32); a = .5; t = 0
    for _ in range(o): s += a*vn(p); t += a; a *= .5; p = p*2.03+7.1
    return s/t
# ---------------------------------------------------------------- the block as a distance field
TURN = math.radians(-28); T3 = np.array(((math.cos(TURN), -math.sin(TURN), 0), (math.sin(TURN), math.cos(TURN), 0), (0, 0, 1)))
def un(v): v = np.array(v, float); return v/np.linalg.norm(v)
# the way out, how far from (0, 0, .15), what made it: 0 the saw, front; 1 the saw, top; 2 broken; 3 what it stands on
PL = [(un((-1, .03, .035)), .135, 0), (un((.02, .015, 1)), .150, 1), (un((-.10, 1, .16)), .200, 2), (un((.06, -1, .10)), .195, 2), (un((1, .12, .10)), .150, 2), (un((0, 0, -1)), .150, 3), (un((-.72, .80, -.62)), .188, 2), (un((.35, -.9, .75)), .205, 2)]
PL = [(T3 @ m, h, k) for m, h, k in PL]; MID = np.array((0, 0, .15))
# bites broken out of it: where the blow landed, which way it went in, how wide the bowl, how deep
def bowls():
    B = []
    def add(at, inn, rad, deep, rip): at = T3 @ np.array(at, float); inn = T3 @ un(inn); B.append((at-inn*(rad-deep), rad, at, rip))
    add((-.02, .205, .27), (-.05, -1, -.35), .26, .035, 1.); add((.06, .20, .12), (-.2, -1, .15), .20, .030, .8); add((-.06, .20, .05), (.2, -1, .25), .13, .022, .7)
    add((-.05, -.20, .25), (.1, 1, -.4), .30, .038, 1.); add((.05, -.20, .16), (-.15, 1, -.1), .17, .030, .9); add((-.07, -.205, .08), (.35, 1, .1), .15, .026, .8); add((.02, -.20, .03), (0, 1, .35), .11, .018, .6)
    add((.15, .06, .22), (-1, -.1, -.3), .24, .032, .8); add((.15, -.08, .12), (-1, .15, .1), .20, .030, .8); add((.15, .10, .06), (-1, -.2, .2), .14, .022, .6)
    add((-.135, .175, .285), (.62, -.62, -.66), .085, .020, .5)  # the corner a clamp took off
    return B
def field(vox):
    lo, hi = np.array((-.21, -.26, -.012)), np.array((.22, .26, .325)); n = np.ceil((hi-lo)/vox).astype(int); ax = [np.arange(n[i])*vox+lo[i] for i in range(3)]; P = np.stack(np.meshgrid(*ax, indexing="ij"), -1).astype(np.float32); q = P-MID.astype(np.float32); w3 = (fbm(P*9+3, 2)-.5)*.010; w4 = (fbm(P*33+9, 3)-.5)*.0036
    D = np.full(P.shape[:3], -9, np.float32)
    for m, h, k in PL: s = q @ m.astype(np.float32)-h; D = np.maximum(D, s+(w3+w4 if k == 2 else 0))
    for c, r, at, rip in bowls():
        d = np.linalg.norm(P-c.astype(np.float32), axis=-1); e = np.linalg.norm(P-at.astype(np.float32), axis=-1); ph = 2*np.pi*(e/.017)**.85; amp = rip*.0011*np.clip((e-.02)/.05, 0, 1)*(.25+.9*vn(P*14+c.astype(np.float32)*50)); an = vn(np.stack((np.arctan2(P[..., 1]-at[1], P[..., 2]-at[2])*9, np.arctan2(P[..., 0]-at[0], P[..., 2]-at[2])*9, e*6), -1)+20); D = np.maximum(D, (r+amp*np.sin(ph+3*vn(P*11))+(an-.5)*.0035*np.clip((e-.05)/.12, 0, 1)+w4*.35)-d)
    # chips along every edge: bigger where two broken faces meet, small and close where the saw came out
    E = []
    for a in range(len(PL)):
        for b in range(a+1, len(PL)):
            if 3 in (PL[a][2], PL[b][2]) and R_.random() < .35: continue
            na, nb = PL[a][0], PL[b][0]; t = np.cross(na, nb); l = np.linalg.norm(t)
            if l < .2: continue
            t /= l; A = np.array((na, nb, t)); p0 = np.linalg.solve(A, (PL[a][1], PL[b][1], 0)); sawn = (PL[a][2] < 2)+(PL[b][2] < 2)
            for u in np.arange(-.3, .3, .007 if sawn else .02):
                p = p0+t*(u+R_.uniform(-.006, .006)); 
                if max(p @ m-h for m, h, k in PL) > .003: continue
                if R_.random() > (.85 if sawn else .6): continue
                g = un(-(na*R_.uniform(.35, 1)+nb*R_.uniform(.35, 1))+t*R_.uniform(-.5, .5)); dp = (.0010+.0050*R_.random()**3.2)*(1 if sawn else 1.5); r = dp*R_.uniform(3, 9)+.004; E.append((p+MID-g*(r-dp), r))
    for c, r in E:
        i0 = np.maximum(((c-r-lo)/vox).astype(int), 0); i1 = np.minimum(((c+r-lo)/vox).astype(int)+2, n)
        if (i1 <= i0).any(): continue
        s = tuple(slice(a, b) for a, b in zip(i0, i1)); q3 = P[s]; D[s] = np.maximum(D[s], r*(1+.10*(vn(q3*160)-.5))-np.linalg.norm(q3-c.astype(np.float32), axis=-1))
    D = np.maximum(D, -P[..., 2]+.0004); return D, lo, vox
def lod(D, lo, vox, name):
    import openvdb as vdb
    g = vdb.FloatGrid(1.); g.copyFromArray(np.clip(D/vox, -4, 4).astype(np.float32)); pts, tri, quad = g.convertToPolygons(isovalue=0., adaptivity=0.); pts = pts*vox+lo; me = bpy.data.meshes.new(name); F = [tuple(q[::-1]) for q in quad]+[tuple(q[::-1]) for q in tri]; me.from_pydata(pts.tolist(), [], F); me.validate(); me.polygons.foreach_set("use_smooth", [True]*len(me.polygons)); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    v = V(me.vertices[0].co); bm = bmesh.new(); bm.from_mesh(me); vol = bm.calc_volume(signed=True); bmesh.ops.reverse_faces(bm, faces=bm.faces) if vol < 0 else None; bm.to_mesh(me); bm.free(); print("LOG", name, len(me.vertices), "volume", round(abs(vol)*1000, 2), "l"); return o
def kinds(o):  # r: the front the saw left, g: its top, b: broken
    me = o.data; n = len(me.vertices); p = np.empty(n*3, np.float32); me.vertices.foreach_get("co", p); p = p.reshape(-1, 3)-MID; c = np.zeros((n, 4), np.float32); c[:, 3] = 1; d = np.stack([p @ m-h for m, h, k in PL], 1); near = d.max(1); k = np.array([q[2] for q in PL])[d.argmax(1)]; flat = near > -.00045; c[:, 0] = flat & (k == 0); c[:, 1] = flat & (k == 1); c[:, 2] = ~(flat & (k < 2)); a = me.color_attributes.new("Kind", "FLOAT_COLOR", "POINT"); a.data.foreach_set("color", c.ravel())
def sample(D, lo, vox, p): i = np.clip(((np.asarray(p)-lo)/vox).round().astype(int), 0, np.array(D.shape)-1); return D[tuple(i.T)]
# ---------------------------------------------------------------- what is inside
def mesh(name, v, f, mat, smooth=True): me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, q)) for q in v], [], [tuple(map(int, q)) for q in f]); me.update(); me.polygons.foreach_set("use_smooth", [smooth]*len(me.polygons)); me.materials.append(mat); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o
CR = [((-.030, .075, .165), (.55, .62, .30), .062, 3.6), ((.040, -.060, .165), (.35, -.80, .42), .080, -2.8), ((-.055, -.105, .105), (.30, .90, -.22), .052, 5.), ((.060, .085, .085), (.10, .85, .45), .058, 3.6), ((.015, -.110, .215), (.62, .70, .20), .046, 7.)]  # middle, which way it lies, how far it ran, how it curves
def cracks(D, lo, vox, mat):
    Vv, F = [], []
    for j, (c, n, R, k) in enumerate(CR):
        c = T3 @ np.array(c); n = T3 @ un(n); a = un(np.cross(n, (.31, .2, .93))); b = np.cross(n, a); nr, nt = 90, 300; th = np.arange(nt)/nt*2*np.pi; ring = np.stack((np.cos(th), np.sin(th)), 1); edge = R*(.60+.62*vn(np.c_[ring*1.3+j*9, np.full(nt, j*3.1)])+.13*(vn(np.c_[ring*7, np.full(nt, j*5.)])-.5)+.05*(vn(np.c_[ring*26, np.full(nt, j*2.)])-.5)); r = np.linspace(0, 1, nr)[:, None]*edge[None]; X, Y = r*np.cos(th), r*np.sin(th); hack = vn(np.stack((np.broadcast_to(np.cos(th)*13, r.shape)+X*60, np.broadcast_to(np.sin(th)*13, r.shape)+Y*60, r*45+j), -1))
        Z = k*.5*r*r*1.6+.0055*(vn(np.stack((X*22, Y*22, np.full(r.shape, j*7.)), -1))-.5)+(hack-.5)*.0016*np.clip(r/edge*2-1, 0, 1)*vn(np.stack((X*40, Y*40, np.full(r.shape, j+.5)), -1))+.00022*np.sin(2*np.pi*(r/.012)**.8+5*vn(np.stack((X*30, Y*30, np.full(r.shape, j*4.)), -1)))*np.clip(r/.03, 0, 1)*vn(np.stack((X*25, Y*25, np.full(r.shape, j*2.+9)), -1)); C = c+X[..., None]*a+Y[..., None]*b+Z[..., None]*n
        for _ in range(60):  # it stops short of the skin
            bad = sample(D, lo, vox, C.reshape(-1, 3)).reshape(r.shape) > -.0035; bad = bad.any(0)
            if not bad.any(): break
            C = np.where(bad[None, :, None], c+(C-c)*.95, C)
        t = .00022*(1-np.linspace(0, 1, nr)**6)[:, None, None]*n+1e-6*n; off = len(Vv) and sum(len(q) for q in Vv); Vv += [(C+t).reshape(-1, 3), (C-t).reshape(-1, 3)]; g = np.arange(nr*nt).reshape(nr, nt)+off; h = g+nr*nt; q = lambda m: np.stack((m[:-1], m[1:], np.roll(m, -1, 1)[1:], np.roll(m, -1, 1)[:-1]), -1).reshape(-1, 4)
        F += [q(g), q(h)[:, ::-1], np.stack((g[-1], h[-1], np.roll(h[-1], -1), np.roll(g[-1], -1)), -1)]
    return mesh("Cracks", np.concatenate(Vv), np.concatenate(F), mat)
def sphere(n=10, m=7):
    v = [(0, 0, 1)]+[(math.sin(i*math.pi/m)*math.cos(j*math.tau/n), math.sin(i*math.pi/m)*math.sin(j*math.tau/n), math.cos(i*math.pi/m)) for i in range(1, m) for j in range(n)]+[(0, 0, -1)]; f = [(0, 1+j, 1+(j+1) % n) for j in range(n)]; [f.extend(((1+i*n+j, 1+(i+1)*n+j, 1+(i+1)*n+(j+1) % n), (1+i*n+j, 1+(i+1)*n+(j+1) % n, 1+i*n+(j+1) % n))) for i in range(m-2) for j in range(n)]; L = len(v)-1; f += [(L, 1+(m-2)*n+(j+1) % n, 1+(m-2)*n+j) for j in range(n)]; return np.array(v), np.array(f)
def many(name, C, mat, uv=(10, 7), rough=0.):  # C: middle, half sizes, the long way
    sv, sf = sphere(*uv); A, F = [], []
    for i, (c, s, ax) in enumerate(C):
        ax = un(ax); a = un(np.cross(ax, (.3, .9, .2))); b = np.cross(ax, a); w = sv*(1+rough*(rng.random((len(sv), 1))-.5)); A.append(np.array(c)+w[:, :1]*a*s[0]+w[:, 1:2]*b*s[0]+w[:, 2:]*ax*s[1]); F.append(sf+i*len(sv))
    return mesh(name, np.concatenate(A), np.concatenate(F), mat, rough == 0)
def bubbles(D, lo, vox, mat):
    C = []
    for i in range(70):  # strings, let go one after another as it froze from the outside in, so they lean towards the heart
        p = np.array((rng.uniform(-.09, .10), rng.uniform(-.13, .13), rng.uniform(.012, .09))); d = un(np.array((-p[0]*.8, -p[1]*.5, .20))+rng.normal(0, .02, 3)); size = .0006+.0015*rng.random()**2; L = rng.uniform(.03, .13); s = 0
        while s < L:
            q = p+d*s+rng.normal(0, .0006, 3); long_ = 1+2.2*rng.random()**3; r = size*(.5+.8*rng.random()); C.append((q, (r, r*long_), d)); s += size*rng.uniform(3, 9)*long_
    for _ in range(1600): C.append((np.array((rng.normal(0, .06), rng.normal(0, .08), .13+rng.normal(0, .06))), (r := .00022+.0006*rng.random()**4, r), (0, 0, 1)))
    for i in range(13):  # a few long strings of large ones, near enough to the front to be counted
        p = T3 @ np.array((rng.uniform(-.115, -.06), -.125+.018*i+rng.normal(0, .007), rng.uniform(.09, .17))); d = un(np.array((.10, rng.normal(0, .10), 1.))); size = rng.uniform(.0014, .0026); L = rng.uniform(.07, .14); s = 0
        while s < L: r = size*(.45+.75*rng.random()); long_ = 1+1.6*rng.random()**2; C.append((p+d*s+rng.normal(0, .0007, 3), (r, r*long_), d)); s += size*rng.uniform(3, 7)*long_
    d = sample(D, lo, vox, [c[0] for c in C]); C = [c for c, q in zip(C, d) if q < -.004-c[1][1]]; print("LOG bubbles", len(C)); return many("Bubbles", C, mat)
CORNER = T3 @ np.array((-.095, -.105, .050))
def dust(D, lo, vox, mat):  # rock from the wall of the hole, frozen into the low corner in thin layers
    C = []
    for _ in range(2600):
        p = CORNER+np.array((rng.normal(0, .035), rng.normal(0, .032), rng.normal(0, .017))); p[2] += .10*p[0]; k = vn(np.array([[p[0]*30, p[1]*30, p[2]*190]]))[0]
        if k < .46: continue
        r = .00022+.0021*rng.random()**7; C.append((p, (r, r*rng.uniform(.7, 1.5)), rng.normal(0, 1, 3)))
    d = sample(D, lo, vox, [c[0] for c in C]); C = [c for c, q in zip(C, d) if q < -.0015-c[1][1]]; print("LOG dust", len(C)); return many("Dust", C, mat, (6, 4), .7)
# ---------------------------------------------------------------- finishes
class M:  # a small hand for shader graphs
    def __init__(s, name): s.m = bpy.data.materials.get(name) or bpy.data.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.t.nodes.clear(); s.o = s.n("ShaderNodeOutputMaterial")
    def n(s, k, _in=None, **kw):
        q = s.t.nodes.new(k); [setattr(q, a, b) for a, b in kw.items()]
        for a, b in (_in or {}).items(): s.set(q.inputs[a], b)
        return q
    def set(s, i, b):
        if hasattr(b, "bl_idname") and hasattr(b, "outputs"): b = b.outputs[0]
        if isinstance(b, bpy.types.NodeSocket): s.t.links.new(b, i)
        else: i.default_value = b
    def math(s, op, a, b=0., c=0., clamp=False): q = s.n("ShaderNodeMath", {0: a, 1: b, 2: c}, operation=op); q.use_clamp = clamp; return q.outputs[0]
    def ramp(s, x, a, b, lo=0., hi=1.): return s.n("ShaderNodeMapRange", {0: x, 1: a, 2: b, 3: lo, 4: hi}, interpolation_type="SMOOTHSTEP").outputs[0]
    def noise(s, scale, detail=3., rough=.55, at=None, dist=0.): q = s.n("ShaderNodeTexNoise", {"Scale": scale, "Detail": detail, "Roughness": rough, "Distortion": dist}); at and s.set(q.inputs["Vector"], at); return q.outputs[0]
    def pos(s, sc=(1, 1, 1), rot=(0, 0, 0), loc=(0, 0, 0)): return s.n("ShaderNodeMapping", {"Vector": s.n("ShaderNodeTexCoord").outputs["Object"], "Scale": sc, "Rotation": rot, "Location": loc}).outputs[0]
    def mix(s, f, a, b): return s.n("ShaderNodeMixShader", {0: f, 1: a, 2: b}).outputs[0]
    def bump(s, h, dist, st=1., n=None): q = s.n("ShaderNodeBump", {"Height": h, "Distance": dist, "Strength": st}); n and s.set(q.inputs["Normal"], n); return q.outputs[0]
    def col(s, f, a, b): q = s.n("ShaderNodeMix", data_type="RGBA"); s.set(q.inputs[0], f); s.set(q.inputs[6], a); s.set(q.inputs[7], b); return q.outputs[2]
    def shine(s, sh, vol=None): s.set(s.o.inputs[0], sh); vol and s.set(s.o.inputs[1], vol); return s.m
def through(m, sh, tint): return m.mix(m.n("ShaderNodeLightPath").outputs["Is Shadow Ray"], sh, m.n("ShaderNodeBsdfTransparent", {0: (*tint, 1)}).outputs[0])  # the Sun gets into it straight: a path tracer would otherwise look for it for ever
def ice():
    m = M("ice"); k = m.n("ShaderNodeVertexColor", layer_name="Kind"); sp = m.n("ShaderNodeSeparateColor", {0: k.outputs[0]}); front, top, brk = sp.outputs[0], sp.outputs[1], sp.outputs[2]; p = m.pos(); z = m.n("ShaderNodeSeparateXYZ", {0: p}).outputs[2]
    # the saw: shallow arcs of a wide blade, a few deeper where it was turned
    arc = m.n("ShaderNodeVectorMath", {0: p, 1: (.0, .95, .75)}, operation="DISTANCE").outputs[1]; ln = m.noise(1., 4., .75, m.n("ShaderNodeCombineXYZ", {0: m.math("MULTIPLY", arc, 420.), 1: m.math("MULTIPLY", z, 3.)}).outputs[0]); deep = m.ramp(m.noise(1., 0., .5, m.n("ShaderNodeCombineXYZ", {0: m.math("MULTIPLY", arc, 85.), 1: 4.}).outputs[0]), .60, .78)
    tl = m.noise(1., 4., .7, m.pos((55, 700, 1), (0, 0, .35))); saw = m.math("ADD", m.math("MULTIPLY", m.math("ADD", ln, deep), front), m.math("MULTIPLY", tl, top)); wave = m.noise(26., 2., .5)
    nrm = m.bump(saw, .00018, 1., m.bump(wave, .0016, .35)); 
    # frost: a grain of it on the top the saw left, more towards its edges; a rime above the cold steel; a little on the broken skin
    g1, g2, big = m.noise(900., 2., .6), m.noise(260., 3., .6), m.noise(14., 4., .6); up = m.math("MULTIPLY", top, m.ramp(m.math("ADD", m.math("MULTIPLY", g1, .55), m.math("ADD", m.math("MULTIPLY", g2, .45), m.math("MULTIPLY", m.math("SUBTRACT", big, .5), .75))), .47, .66)); foot = m.math("MULTIPLY", m.ramp(m.math("ADD", z, m.math("MULTIPLY", m.math("SUBTRACT", m.noise(60., 4., .7), .5), .024)), .009, .0005), m.ramp(big, .36, .62, .12, .8)); skin = m.math("MULTIPLY", brk, m.ramp(m.math("ADD", m.math("MULTIPLY", big, .65), m.math("MULTIPLY", g2, .35)), .56, .74, 0., .55)); fine = m.math("MULTIPLY", front, m.math("MULTIPLY", deep, m.ramp(g2, .45, .7, 0., .35)))
    f = m.math("MINIMUM", m.math("MAXIMUM", m.math("MAXIMUM", up, foot), m.math("MAXIMUM", skin, fine)), .94); fn = m.bump(g1, .0006, .8, nrm)
    clear = m.n("ShaderNodeBsdfGlass", {"IOR": 1.31, "Roughness": m.math("ADD", m.math("MULTIPLY", front, .025), m.math("MULTIPLY", top, .05)), "Color": (1, 1, 1, 1), "Normal": nrm}); white = m.mix(.45, m.n("ShaderNodeBsdfDiffuse", {0: (.90, .93, .95, 1), "Normal": fn}).outputs[0], m.n("ShaderNodeBsdfTranslucent", {0: (.86, .92, .95, 1), "Normal": fn}).outputs[0]); sh = m.mix(f, clear.outputs[0], white)
    # the heart: froze last, so the air it could not hold is in there, thick in the middle and in bands
    q = m.n("ShaderNodeSeparateXYZ", {0: m.pos((1/.082, 1/.105, 1/.075), (0, 0, 0), (0, 0, -.115/.075))}); r2 = m.math("SQRT", m.math("ADD", m.math("ADD", m.math("MULTIPLY", q.outputs[0], q.outputs[0]), m.math("MULTIPLY", q.outputs[1], q.outputs[1])), m.math("MULTIPLY", q.outputs[2], q.outputs[2]))); r2 = m.math("ADD", r2, m.math("MULTIPLY", m.math("SUBTRACT", m.noise(17., 4., .6, m.pos((1, 1, .55))), .5), 1.5)); wisp = m.ramp(m.noise(70., 4., .65, m.pos((1, 1, .30))), .34, .70, .25, 1.2); den = m.math("MULTIPLY", m.ramp(r2, 1.35, .10), wisp); D_ = float(KW.get("milk", 7))
    vol = m.n("ShaderNodeAddShader", {0: m.n("ShaderNodeVolumeScatter", {"Color": (.985, .992, 1, 1), "Density": m.math("MULTIPLY", den, D_), "Anisotropy": .55}), 1: m.n("ShaderNodeVolumeAbsorption", {"Color": (.30, .72, .93, 1), "Density": 1.1})})
    return m.shine(through(m, sh, (.955, .965, .97)), vol)
def air(name="air", frost=0.):  # an old crack has partly healed: a fine white feathering on it, which is what takes the sunlight
    m = M(name); g = m.n("ShaderNodeBsdfGlass", {"IOR": 1/1.31, "Roughness": 0., "Color": (1, 1, 1, 1)}).outputs[0]
    if frost: w = m.mix(.5, m.n("ShaderNodeBsdfDiffuse", {0: (.80, .86, .90, 1)}).outputs[0], m.n("ShaderNodeBsdfTranslucent", {0: (.80, .86, .90, 1)}).outputs[0]); g = m.mix(m.ramp(m.math("ADD", m.math("MULTIPLY", m.noise(38., 6., .7), .6), m.math("MULTIPLY", m.noise(240., 4., .7), .4)), .47, .69, .05, frost), g, w)
    return m.shine(through(m, g, (.93, .94, .95)))
def rock(): m = M("grit"); return m.shine(m.n("ShaderNodeBsdfPrincipled", {"Base Color": (.045, .038, .031, 1), "Roughness": .9}).outputs[0])
exec((pathlib.Path(__file__).parent/"claim_bench.py").read_text())  # the bench, what lies on it, the light and the lens
if __name__ == "__main__": main()
