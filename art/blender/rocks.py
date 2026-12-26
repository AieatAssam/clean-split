"""The asteroids themselves, one shape per class. Modelled in metres, 24 m across, so a 60 cm stone is 60 cm.
Each comes out as one closed solid of about 60,000 triangles (Stone.cpp cuts it), a 2K object-space normal map, a 2K mask (R loose dust in hollows, G tone of each boulder, B bare edges or ice), and SM_<name>_spots: one tiny triangle per loose stone.
blender -b --factory-startup -P art/blender/rocks.py -- name [name ...]"""
import bpy, bmesh, sys, math, pathlib, time, numpy as np
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree
ROOT = pathlib.Path(__file__).resolve().parents[2]; OUT = ROOT/"assets/game"; T0 = time.time(); N = 2048
def log(*a): print("ROCK", *a, round(time.time()-T0, 1), flush=True)
# ---- sums
def noise(p, seed):  # smooth value noise in 3D, about -1 to 1
    i = np.floor(p).astype(np.int64); f = p-i; f = f*f*f*(f*(f*6-15)+10); r = 0
    for c in range(8):
        o = np.array([c & 1, c >> 1 & 1, c >> 2 & 1]); q = i+o; h = (q[:, 0]*73856093 ^ q[:, 1]*19349663 ^ q[:, 2]*83492791 ^ seed*2654435761) & 0xffffffff; h = (h ^ h >> 15)*2246822519 & 0xffffffff; h = (h ^ h >> 13)*3266489917 & 0xffffffff; h ^= h >> 16
        r = r+(h/2147483648.-1)*np.prod(np.where(o, f, 1-f), 1)
    return r
def fbm(p, seed, n=4, gain=.5): return sum(noise(p*2.03**k+k*17.3, seed+k)*gain**k for k in range(n))
def cells(p, seed, jit=.9):  # nearest and second nearest centre, and which one
    i = np.floor(p).astype(np.int64); a = np.full(len(p), 9.); b = a.copy(); w = np.zeros(len(p), np.int64); off = None
    for x in (-1, 0, 1):
        for y in (-1, 0, 1):
            for z in (-1, 0, 1):
                q = i+np.array([x, y, z]); h = (q[:, 0]*73856093 ^ q[:, 1]*19349663 ^ q[:, 2]*83492791 ^ seed*2654435761) & 0xffffffff; h = (h ^ h >> 15)*2246822519 & 0xffffffff; h2 = (h ^ h >> 13)*3266489917 & 0xffffffff; h3 = (h2 ^ h2 >> 11)*668265263 & 0xffffffff
                o = q+.5+(np.stack([h, h2, h3], 1)/4294967296.-.5)*jit; d = np.linalg.norm(p-o, axis=1); m = d < a; b = np.where(m, a, np.minimum(b, d)); w = np.where(m, h3, w); a = np.where(m, d, a)
    return a, b, w/4294967296.
def ss(a, b, x): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)
def planes(u, n, d, soft=0):  # radius of a body with these flat faces, seen along u
    c = (u@n.T)/d; return 1/np.maximum(c.max(1), 1e-3) if not soft else np.power(np.sum(np.power(np.maximum(c, 0), soft), 1), -1/soft)
def ball(s): bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=s, radius=1); o = bpy.context.object; v = np.empty(len(o.data.vertices)*3, np.float64); o.data.vertices.foreach_get("co", v); return o, v.reshape(-1, 3)
def setv(o, v): o.data.vertices.foreach_set("co", np.asarray(v, np.float32).ravel()); o.data.update()
def getv(o): v = np.empty(len(o.data.vertices)*3, np.float32); o.data.vertices.foreach_get("co", v); return v.reshape(-1, 3).astype(np.float64)
def getn(o): v = np.empty(len(o.data.vertices)*3, np.float32); o.data.vertices.foreach_get("normal", v); return v.reshape(-1, 3).astype(np.float64)
def only(o): bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o
def run(o, m): only(o); bpy.ops.object.modifier_apply(modifier=m.name)
def rand_dirs(rng, n): d = rng.normal(size=(n, 3)); return d/np.linalg.norm(d, axis=1, keepdims=True)
# ---- boulders: broken stone, faces and worn corners
def protos(rng, k=14, sub=4, soft=22, chip=1.):  # soft: higher is sharper. chip: how deep flakes have come off
    r = []
    for i in range(k):
        o, u = ball(sub); n = rand_dirs(rng, rng.integers(9, 17)); d = rng.uniform(.62, 1., len(n)); R = planes(u, n, d, soft); p = u*np.minimum(R, 1.35)[:, None]; ax = np.array([1, rng.uniform(.68, .95), rng.uniform(.5, .8)]); p = p*ax
        nn = noise(p*1.7, i*7)*.05+fbm(p*4.1, i*7+3, 3)*.035; spall = cells(p*2.2, i+40)[2]; p = p*(1+nn+(spall-.5)*.05*chip)[:, None]; p /= np.linalg.norm(p, axis=1).max(); setv(o, p); o.name = f"proto{i}"; r.append((o, p, np.array([q.vertices[:] for q in o.data.polygons]))); o.hide_render = True
    return r
class Heap:  # boulders laid on a body, big ones first, each batch resting on what is already there
    def __init__(s, body): s.V = [getv(body)]; s.F = [np.array([q.vertices[:] for q in body.data.polygons])]; s.C = [np.full(len(s.V[0]), .35)]; s.n = len(s.V[0])
    def tree(s): return BVHTree.FromPolygons(np.concatenate(s.V).tolist(), np.concatenate(s.F).tolist())
    def lay(s, rng, pr, sizes, sink, where=None, low=1.2):
        t = s.tree(); put = 0; tries = 0; seats = []
        for D in sizes:
            for _ in range(40):
                tries += 1; d = rand_dirs(rng, 1)[0]
                if where is not None and rng.random() > where(d): continue
                h, nr, _, _ = t.ray_cast(Vector(d*40), Vector(-d))
                if h is None: continue
                R = D/2; h = np.array(h); nr = np.array(nr)
                if any(((h-q)**2).sum() < ((R+r)*.62)**2 for q, r in seats[-400:]): continue  # not two in one place
                if low:  # rest where the ground around stands higher
                    a = np.cross(d, [0, 0, 1] if abs(d[2]) < .9 else [1, 0, 0]); a /= np.linalg.norm(a); b = np.cross(d, a); hs = []
                    for k in range(5):
                        x = d*np.linalg.norm(h)+(a*math.cos(k*1.257)+b*math.sin(k*1.257))*max(R*1.6, .5); x /= np.linalg.norm(x); g = t.ray_cast(Vector(x*40), Vector(-x))[0]; hs.append(g.length if g else 0)
                    if np.mean(hs)-np.linalg.norm(h) < rng.normal(-.10, .35)*low*R: continue
                o, p, f = pr[rng.integers(len(pr))]; up = nr*.5+d*.7; q = Vector(d).to_track_quat("Z", "Y") if False else Vector(up).to_track_quat("Z", "Y")@Quaternion((0, 0, 1), rng.random()*6.28)@Quaternion(rand_dirs(rng, 1)[0], rng.normal(0, .5)); M = np.array(q.to_matrix())
                v = p@M.T*R; lowz = (v@d).min(); v = v+h-d*(lowz*(1-sink) if False else (R*(sink*2-1)*.55+R*.12*0)); s.V.append(v); s.F.append(f+s.n); s.n += len(v); s.C.append(np.full(len(v), np.clip(rng.normal(.5, .16), .1, .95))); seats.append((h, R)); put += 1; break
        log("laid", put, "of", len(sizes), "from", round(float(max(sizes)), 2), "to", round(float(min(sizes)), 2))
    def fuse(s, vox):
        V, F = np.concatenate(s.V), np.concatenate(s.F); C = np.concatenate(s.C); me = bpy.data.meshes.new("heap"); me.from_pydata(V.tolist(), [], F.tolist()); o = bpy.data.objects.new("heap", me); bpy.context.collection.objects.link(o); only(o)
        m = o.modifiers.new("v", "REMESH"); m.mode = "VOXEL"; m.voxel_size = vox; m.adaptivity = 0; run(o, m); biggest(o); t = BVHTree.FromPolygons(V.tolist(), F.tolist()); v = getv(o); tone = np.empty(len(v))
        for i, p in enumerate(v): k = t.find_nearest(Vector(p))[2]; tone[i] = C[F[k][0]]
        log("fused", len(v)); return o, tone
def edges(o): e = np.empty(len(o.data.edges)*2, np.int32); o.data.edges.foreach_get("vertices", e); return e.reshape(-1, 2)
def smooth(x, e, n, k):
    x = x.copy(); deg = np.bincount(e.ravel(), minlength=n).astype(float)
    for _ in range(k): x = x*.4+.6*np.stack([(np.bincount(e[:, 0], x[e[:, 1], c], n)+np.bincount(e[:, 1], x[e[:, 0], c], n))/deg for c in range(x.shape[1])], 1)
    return x
def biggest(o):  # keep the outside only
    e = edges(o); n = len(o.data.vertices); lab = np.arange(n)
    while True:
        a = lab.copy(); m = np.minimum(lab[e[:, 0]], lab[e[:, 1]]); np.minimum.at(a, e[:, 0], m); np.minimum.at(a, e[:, 1], m); a = a[a]; a = a[a]
        if (a == lab).all(): break
        lab = a
    k, c = np.unique(lab, return_counts=True)
    if len(k) == 1: return
    keep = k[c.argmax()]; bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[bm.verts[i] for i in np.nonzero(lab != keep)[0]], context="VERTS"); bm.to_mesh(o.data); bm.free(); log("dropped", len(k)-1, "loose shells")
def even(o, tone, vox):  # evens out stretched triangles, keeping each point's tone
    v = getv(o); t = BVHTree.FromPolygons(v.tolist(), [tuple(p.vertices) for p in o.data.polygons]); F = np.array([p.vertices[:3] for p in o.data.polygons]); m = o.modifiers.new("v", "REMESH"); m.mode = "VOXEL"; m.voxel_size = vox; run(o, m); biggest(o); w = getv(o); w = smooth(w, edges(o), len(w), 2)*.6+w*.4; setv(o, w); return o, np.array([tone[F[t.find_nearest(Vector(p))[2]][0]] for p in w]), None
# ---- the shapes. Each returns the detailed mesh, a tone per point and what goes in the third mask
def rubble(seed, axes, lobes, big, grow=1.):
    rng = np.random.default_rng(seed); o, u = ball(7); r = np.zeros(len(u))
    if lobes:  # two heaps leaning on each other
        p = u.copy(); L = [(np.array([-4.6, 0, .6]), 7.2), (np.array([5.2, .8, -.8]), 5.6)]; b = [(u@c, (c@c)-R*R) for c, R in L]; rr = [q+np.sqrt(np.maximum(q*q-c, 0))*(q*q > c) for q, c in b]; r = np.power(np.power(np.maximum(rr[0], .1), 7)+np.power(np.maximum(rr[1], .1), 7), 1/7)
        r = np.maximum(r, 3.6)
    else: r = 1/np.sqrt(((u/np.array(axes))**2).sum(1))
    p = u*r[:, None]; r = r+noise(p*.14, seed)*2.3+fbm(p*.36, seed+5, 3)*.95; setv(o, u*r[:, None]); H = Heap(o); pr = protos(rng)
    size = lambda a, b, n: np.sort(a*(b/a)**(rng.random(n)**2.2))[::-1]*grow
    H.lay(rng, pr, size(3.2, 7.5, big), .62, None, 0); H.lay(rng, pr, size(1.7, 3.2, 70), .54, None, .8); H.lay(rng, pr, size(.9, 1.7, 230), .47); H.lay(rng, pr, size(.5, .9, 620), .42); H.lay(rng, pr, size(.32, .5, 900), .38)
    o, tone = H.fuse(.058); v, n = getv(o), getn(o); v += n*(noise(v*2.3, seed+9)*.022+noise(v*6.1, seed+11)*.012)[:, None]; setv(o, v); return o, tone, None
def spinner():  # spun up until it bulged at the waist: loose stuff has crept to the belt and the poles are swept bare
    rng = np.random.default_rng(70); o, u = ball(7); lat = np.abs(u[:, 2]); eq = np.hypot(u[:, 0], u[:, 1]); r = 1/np.power(np.power(eq/11.6, 1.35)+np.power(lat/9.4, 1.35), 1/1.35); az = np.arctan2(u[:, 1], u[:, 0]); r += np.exp(-(lat/.10)**2)*(.55+.25*np.sin(az*5+1)+.2*np.sin(az*9)); p = u*r[:, None]; r = r+noise(p*.17, 71)*.75+fbm(p*.5, 72, 3)*.30; setv(o, u*r[:, None]); H = Heap(o); pr = protos(rng)
    size = lambda a, b, n: np.sort(a*(b/a)**(rng.random(n)**2.2))[::-1]; belt = lambda d: .12+.88*math.exp(-(abs(d[2])/.34)**2)
    H.lay(rng, pr, size(2.2, 4.2, 8), .60, None, 0); H.lay(rng, pr, size(1.2, 2.2, 45), .5, belt); H.lay(rng, pr, size(.6, 1.2, 420), .42, belt); H.lay(rng, pr, size(.34, .6, 1800), .36, belt)
    o, tone = H.fuse(.058); v, n = getv(o), getn(o); v += n*(noise(v*2.3, 73)*.020)[:, None]; setv(o, v); return o, tone, None
def joints(p, rng_seed, dirs, step, wob):  # which block a point belongs to, and how far it is from the nearest joint
    w = p+np.stack([noise(p*.55, rng_seed+k)*wob+noise(p*2.3, rng_seed+k+5)*wob*.18 for k in range(3)], 1); idh = np.zeros(len(p), np.int64); near = np.full(len(p), 9.)
    for k, (d, s) in enumerate(zip(dirs, step)):
        t = w@d/s; c = np.floor(t).astype(np.int64)
        if k: t = t+((c*0+idh) % 97)*.137; c = np.floor(t).astype(np.int64)  # courses do not line up, like laid stone
        idh = idh*31+c+1009; near = np.minimum(near, np.minimum(t-c, 1-(t-c))*s)
    h = (idh*2654435761) & 0xffffffff; h = (h ^ h >> 15)*2246822519 & 0xffffffff; return (h ^ h >> 13)/4294967296. % 1, near
def monolith():  # one sound piece of something bigger: flat faces, ledges where slabs have gone, long joints, hardly a loose stone
    rng = np.random.default_rng(90); o, u = ball(9); n = np.array([[1, .12, .1], [-.95, .2, -.25], [.1, 1, .16], [-.2, -1, .12], [.08, -.1, 1], [-.1, .12, -1], [.72, .6, .42], [-.6, -.5, .66], [.5, -.72, -.55], [-.55, .62, -.6], [.2, .75, -.7]]); n /= np.linalg.norm(n, axis=1, keepdims=True); d = np.array([12.2, 11.2, 8.4, 8.0, 7.0, 7.4, 11.2, 10.4, 10.6, 10.8, 9.6]); r = planes(u, n, d, 60); sq = np.clip(((u@n.T)/d).max(1)*d[((u@n.T)/d).argmax(1)], 0, 1)**2.2
    D = np.array([[.20, -.16, 1], [1, .42, -.22], [-.52, 1, .30]]); D /= np.linalg.norm(D, axis=1, keepdims=True); p = u*r[:, None]; tone = np.full(len(u), .5); dep = np.zeros(len(u)); near = np.full(len(u), 9.)
    patch = ss(-.25, .35, noise(p*.21, 99))
    for k, (step, amp, wob) in enumerate((((4.4, 9.5, 7.5), 1.5, 1.1), ((1.5, 4.6, 3.6), .50, .9), ((.62, 2.1, 1.6), .13, .6))): h, e = joints(p, 91+k*13, D, step, wob); h2 = (h*7.31) % 1; a = amp*(patch if k == 1 else ss(.1, .6, noise(p*.45, 98)) if k == 2 else 1); dep += np.where(h > .5, (h-.5)/.5, 0)*a+noise(p*.5+h[:, None]*40, 89)*a*.16; tone += (h2-.5)*(.24, .12, .05)[k]; near = np.minimum(near, e*(1, 1.7, 9)[k])
    q = p+np.stack([noise(p*.55, 85+k)*.7+noise(p*1.9, 81+k)*.16 for k in range(3)], 1); k = noise(q*.24, 78)*2.6+noise(q*.62, 79)*1.0; lv = np.floor(k); fr = k-lv; r += (lv+ss(.95, 1., fr))*.30*sq-(1-ss(.0, .05, fr))*.10*sq; tone += (((lv*.37) % 1)-.5)*.42; cr = cells(q/3.4, 75); r -= (1-ss(.01, .05, cr[1]-cr[0]))*ss(-.1, .3, noise(p*.3, 74))*.30*sq
    c = cells(q/2.3, 77); r -= np.where(c[2] > .80, (1-np.minimum(c[0]/.34, 1)**2)*.34*(.4+c[2]*.6), 0)*sq; c = cells(q/.9, 76); r -= np.where(c[2] > .84, (1-np.minimum(c[0]/.32, 1)**2)*.12, 0)*sq
    r = r-dep*sq; p = u*r[:, None]; gap = np.clip(noise(p*.45, 95)*2.2-.25, 0, 1); r -= (1-ss(.02, .15, near))*.50*gap+fbm(p*.7, 96, 5)*.085+np.maximum(fbm(p*2.6, 97, 3), 0)*.05; setv(o, u*r[:, None]); return even(o, tone, .055)
def metal():  # iron: smooth hollows like thumb prints in clay, a torn end, no loose stones to speak of
    o, u = ball(9); q = u*np.array([1, 1, 1]); r = 1/np.sqrt(((u/np.array([12.4, 8.2, 7.2]))**2).sum(1)); p = u*r[:, None]; r += noise(p*.15, 110)*2.4+noise(p*.31, 111)*1.0
    for c, R in (((13.5, 5.5, 3), 6.2), ((-4, 12, 2.5), 6.6), ((-10, -7, 6), 5.4), ((3.5, -10.5, -4), 5.2), ((2, 1.5, 12), 5.8), ((-3, 1, -12), 5.6)):  # great bites. Past the edge of a bite the wall goes on in a straight line: a sudden end left a saw edge, and stripes in the baked normals
        c = np.array(c)+np.array([.3, .2, .1]); b = u@c; k = c@c-R*R; dd = b*b-k; e = 6.; hit = np.where(b > 0, b-np.where(dd > e, np.sqrt(np.maximum(dd, e)), e**.5+(dd-e)/(2*e**.5)), 99); a = 2.2; r = -np.log(np.exp(-a*r)+np.exp(-a*np.minimum(hit, 60)))/a
    p = u*r[:, None]; w = p+np.stack([noise(p*.5, 113+k)*.5 for k in range(3)], 1); f = 0
    for s, dp in ((2.7, .74), (1.15, .13)): a, b, _ = cells(w/s+s*5, 120+int(s*10)); f = f+(1-np.minimum(a/.72, 1)**2)*dp*np.clip(noise(p*.23+s*9, 130)*.9+.75, 0, 1.2)
    pits = cells(p/.8, 140); f += np.where(pits[2] > .80, (1-ss(0, .30, pits[0]))*.16, 0); r = r-f+fbm(p*2.6, 141, 3)*.014; tone = .5+noise(p*.6, 142)*.22+noise(p*2.7, 143)*.10; setv(o, u*r[:, None]); return even(o, tone, .055)
def ice():  # an angular lump of clean ice under a thin dark crust: whole slabs of the crust have come off, the edges are chipped, and what is left is cracking
    rng = np.random.default_rng(151); o, u = ball(9); k = np.arange(22)+.5; q = np.arccos(1-2*k/22); f = np.pi*(1+5**.5)*k; n = np.stack([np.cos(f)*np.sin(q), np.sin(f)*np.sin(q), np.cos(q)], 1)+rng.normal(size=(22, 3))*.13; n /= np.linalg.norm(n, axis=1, keepdims=True); r = planes(u, n, rng.uniform(8.0, 9.9, 22)*(1+.18*np.abs(n[:, 0])), 30); p = u*r[:, None]; r += noise(p*.16, 150)*1.5+noise(p*.36, 151)*.55; p = u*r[:, None]
    w = p+np.stack([noise(p*.35, 154+k)*1.1+noise(p*1.1, 158+k)*.34+noise(p*3.3, 172+k)*.09 for k in range(3)], 1)
    a, b, i = cells(w/4.6, 160); e = (b-a)*4.6; a2, b2, i2 = cells(w/1.25, 161); e2 = (b2-a2)*1.25; a3, b3, i3 = cells(w/.42, 162)
    gone = i > .72; chip = (~gone) & (((e < 1.0) & (i2 > .55)) | ((e < 1.9) & (i2 > .86)) | ((e < .30) & (i3 > .6))); off = gone | chip
    thick = .75+noise(p*.4, 163)*.30; dep = np.where(gone, thick, np.where(chip, thick*(.45+.5*i2), 0))  # how much has come off here
    crack = (1-ss(.02, .16, e2))*ss(-.1, .5, noise(p*.3, 164))*(~off); big = (1-ss(.03, .30, e))*(~off); scal = (1-np.minimum(cells(w/1.1+9, 165)[0]/.75, 1)**2)*.16+(1-np.minimum(cells(w/.38+5, 166)[0]/.75, 1)**2)*.045
    r = r-dep-np.where(off, scal, crack*.22+big*.40+fbm(p*1.6, 167, 4)*.05)+np.where(off, 0, (i2-.5)*.10+noise(p*.7+i2[:, None]*30, 168)*.08); bare = np.where(off, .82+noise(p*.8, 169)*.38, 0)
    setv(o, u*r[:, None]); o, t, _ = even(o, (.5+(i-.5)*.3+(i2-.5)*.2)+1j*bare, .055); return o, t.real, np.clip(t.imag, 0, 1)
def hollow():  # a pile of broken stone round a handful of deep rooms: flat-sided holes where blocks have dropped in, narrower at the mouth than behind it, a good metre of rock between any two, and the rest of those blocks lying about the mouths
    rng = np.random.default_rng(170); o, u = ball(7); r = 1/np.sqrt(((u/np.array([10.6, 9.2, 8.5]))**2).sum(1)); p = u*r[:, None]; r += noise(p*.15, 171)*2.0+fbm(p*.40, 172, 3)*.8; setv(o, u*r[:, None]); H = Heap(o); pr = protos(rng, soft=48, chip=1.7); size = lambda a, b, n: np.sort(a*(b/a)**(rng.random(n)**2.2))[::-1]
    H.lay(rng, pr, size(3.0, 6.2, 17), .56, None, 0); H.lay(rng, pr, size(1.6, 3.0, 72), .52, None, .8); H.lay(rng, pr, size(.9, 1.6, 230), .46); H.lay(rng, pr, size(.5, .9, 420), .42); o, tone = H.fuse(.055)
    v = getv(o); F0 = [tuple(p.vertices) for p in o.data.polygons]; T0 = BVHTree.FromPolygons(v.tolist(), F0); seats = []; tools = []; mouth = []
    for R in np.r_[[3.1, 2.8, 2.6, 2.4, 2.2, 2.0, 1.8, 1.6], np.sort(rng.uniform(.8, 1.3, 7))[::-1]]:
        far = v[rng.integers(len(v), size=400)]; far = far[np.argsort([-min([np.linalg.norm(c-q)-x for q, x in seats] or [0]) for c in far])] if R > 1.5 else far  # the great ones keep apart, so every side shows some
        for c in far:
            d = c/np.linalg.norm(c); m0 = c; c = c-d*R*(rng.uniform(.40, .56) if R > 1.5 else rng.uniform(.45, .7)); gap = 1.15 if R > 1.5 else .6
            if any(np.linalg.norm(c-q) < R+x+min(gap, .5+x) for q, x in seats): continue
            seats.append((c, R)); mouth.append((m0/np.linalg.norm(m0), R/np.linalg.norm(m0))); t, w = ball(6); w = w/np.linalg.norm(w, axis=1, keepdims=True); k = 13; rr = planes(w, rand_dirs(rng, k), rng.uniform(.70, 1.05, k), 60); rr = R*np.minimum(rr, 1.25); q = w*rr[:, None]; ce = cells(q/(R*.45)+len(seats)*3, 180); q = q*(1+(ce[2]-.5)*.12+noise(q*1.3+len(seats)*7, 181)*.05+noise(q*5+len(seats), 182)*.012)[:, None]; setv(t, c+q); tools.append(t); break
    only(tools[0]); [t.select_set(True) for t in tools]; bpy.ops.object.join(); cut = bpy.context.object
    m = o.modifiers.new("b", "BOOLEAN"); m.operation = "DIFFERENCE"; m.solver = "EXACT"; m.object = cut; run(o, m); bpy.data.objects.remove(cut); biggest(o); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.triangulate(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); w = getv(o); near = [T0.find_nearest(Vector(p)) for p in w]; ins = np.array([ss(.02, .25, np.float64(q[3])) for q in near]); tone = np.array([tone[F0[q[2]][0]] for q in near])
    G = Heap(o); G.C = [tone*(1-ins)+.36*ins]; rim = lambda d: max([math.exp(-((math.acos(min(1, max(-1, float(d@a))))/b-.95)/.28)**2) for a, b in mouth])  # what fell out lies round the mouths, thickest at the edge
    G.lay(rng, pr, size(2.0, 4.0, 11), .54, None, 0); G.lay(rng, pr, size(.9, 2.0, 80), .46, None, .6); G.lay(rng, pr, size(.7, 1.9, 60), .40, rim, 0); G.lay(rng, pr, size(.34, .8, 330), .36, rim, 0); G.lay(rng, pr, size(.5, .9, 260), .40); G.lay(rng, pr, size(.30, .5, 1100), .36)
    o, tone = G.fuse(.058); v, n = getv(o), getn(o); v += n*(noise(v*2.3, 183)*.022+noise(v*6.1, 184)*.012)[:, None]; setv(o, v); log("holes", len(seats)); return o, np.minimum(tone, .83), None  # no stone in the near-white class: one beside the cap drew the eye off it
SHAPE = dict(rubble_a=lambda: rubble(11, (10.2, 8.4, 7.4), False, 16), rubble_b=lambda: rubble(29, None, True, 8, .92), monolith=monolith, metal=metal, ice=ice, spinner=spinner, hollow=hollow)
LOOSE = dict(rubble_a=1500, rubble_b=1500, monolith=420, metal=60, ice=420, spinner=1300, hollow=600)
# ---- from the detailed mesh to what the game loads
def finish(name):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; hi, tone, third = SHAPE[name](); hi.name = "hi"; hi.data.polygons.foreach_set("material_index", [0]*len(hi.data.polygons)); only(hi); hi.data.shade_smooth(); v, nr = getv(hi), getn(hi); e = edges(hi); n = len(v); log(name, "detailed points", n, "size", (v.max(0)-v.min(0)).round(1))
    L = np.linalg.norm(v[e[:, 0]]-v[e[:, 1]], axis=1).mean(); up = v/np.linalg.norm(v, axis=1, keepdims=True); d1 = ((v-smooth(v, e, n, 40))*nr).sum(1)/L; d2 = ((v-smooth(v, e, n, 220))*nr).sum(1)/L; k1, k2 = d1/max(d1.std(), 1e-6), d2/max(d2.std(), 1e-6)
    flat = ss(.35, .85, (nr*up).sum(1)); dust = np.clip(ss(.1, 1.7, -k2)*flat*.9+ss(.4, 1.8, -k1)*.45*flat, 0, 1); edge = ss(.5, 2.2, k1); col = np.ones((n, 4), np.float32); col[:, 0] = dust; col[:, 1] = np.clip(tone, 0, 1); col[:, 2] = edge if third is None else third; at = hi.data.color_attributes.new("m", "FLOAT_COLOR", "POINT"); at.data.foreach_set("color", col.ravel())
    lo = hi.copy(); lo.data = hi.data.copy(); lo.name = "rock_"+name; sc.collection.objects.link(lo); only(lo); m = lo.modifiers.new("d", "DECIMATE"); m.ratio = 58000/sum(len(p.vertices)-2 for p in lo.data.polygons); run(lo, m)
    bm = bmesh.new(); bm.from_mesh(lo.data); bmesh.ops.triangulate(bm, faces=bm.faces); bmesh.ops.dissolve_degenerate(bm, dist=.004, edges=bm.edges); bmesh.ops.triangulate(bm, faces=bm.faces); 
    for k in range(24):
        bad = [x for x in bm.edges if not x.is_manifold]
        if not bad: break
        bmesh.ops.delete(bm, geom=list({g for x in bad for q in x.verts for f in q.link_faces for g in ([f] if k < 4 else [h for z in f.verts for h in z.link_faces])}), context="FACES"); bmesh.ops.delete(bm, geom=[q for q in bm.verts if not q.link_faces], context="VERTS"); bmesh.ops.holes_fill(bm, edges=[x for x in bm.edges if x.is_boundary], sides=0); bmesh.ops.triangulate(bm, faces=bm.faces)
    bad = [x for x in bm.edges if not x.is_manifold]; bmesh.ops.recalc_face_normals(bm, faces=bm.faces); vol = bm.calc_volume(); bm.to_mesh(lo.data); print("ROCK", name, "triangles", len(bm.faces), "open or doubled edges", len(bad), "volume", round(vol)); bm.free()
    for a in list(lo.data.color_attributes): lo.data.color_attributes.remove(a)
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.smart_project(angle_limit=1.25, island_margin=.0012); bpy.ops.object.mode_set(mode="OBJECT"); lo.data.shade_smooth()
    sc.render.engine = "CYCLES"; cp = bpy.context.preferences.addons["cycles"].preferences; cp.compute_device_type = "METAL"; cp.get_devices(); [setattr(d, "use", d.type == "METAL") for d in cp.devices]; sc.cycles.device = "GPU"; sc.cycles.samples = 4; b = sc.render.bake; b.use_selected_to_active = True; b.cage_extrusion = .30; b.max_ray_distance = .75; b.margin = 10
    mh = bpy.data.materials.new("h"); hi.data.materials.clear(); hi.data.materials.append(mh); t = mh.node_tree; ou = next((x for x in t.nodes if x.type == "OUTPUT_MATERIAL"), None) or t.nodes.new("ShaderNodeOutputMaterial"); em = t.nodes.new("ShaderNodeEmission"); ca = t.nodes.new("ShaderNodeVertexColor"); ca.layer_name = "m"; t.links.new(ca.outputs[0], em.inputs[0]); t.links.new(em.outputs[0], ou.inputs[0])
    ml = bpy.data.materials.new("rock"); lo.data.materials.clear(); lo.data.materials.append(ml); tl = ml.node_tree; hi.hide_render = lo.hide_render = False; hi.select_set(True); bpy.context.view_layer.objects.active = lo
    for kind in ("normal", "mask"):
        im = bpy.data.images.new(kind, N, N); im.colorspace_settings.name = "Non-Color"; tn = tl.nodes.new("ShaderNodeTexImage"); tn.image = im; tl.nodes.active = tn
        if kind == "normal": bpy.ops.object.bake(type="NORMAL", normal_space="OBJECT", normal_r="POS_X", normal_g="NEG_Y", normal_b="POS_Z")  # Unreal's axes
        else: bpy.ops.object.bake(type="EMIT")
        im.filepath_raw = str(OUT/f"rock_{name}_{kind}.png"); im.file_format = "PNG"; im.save()
    ex = dict(use_selection=True, mesh_smooth_type="FACE", add_leaf_bones=False); only(lo); bpy.ops.export_scene.fbx(filepath=str(OUT/f"rock_{name}.fbx"), **ex); log("baked")
    # where the loose stones lie: thickest in the hollows, half sunk. One triangle each: centre is the place, face is up, size and turn follow from its length
    rng = np.random.default_rng(len(name)*7+ord(name[-1])); t = BVHTree.FromObject(lo, bpy.context.evaluated_depsgraph_get()); w = (.03+dust**1.3)*flat; w /= w.sum(); V, F = [], []
    for i, D in zip(rng.choice(n, LOOSE[name], p=w), .16*(.85/.16)**(rng.random(LOOSE[name])**2.7)):
        h, nn, _, _ = t.find_nearest(Vector(v[i])); nn = np.array((nn+Vector(up[i])*.6).normalized()); a = np.cross(nn, rand_dirs(rng, 1)[0]); a /= np.linalg.norm(a); c = np.cross(nn, a); g = D*.5; k = len(V); h = np.array(h)+nn*D*.10; V += [h+a*g, h-a*g*.5+c*g*.866, h-a*g*.5-c*g*.866]; F.append((k, k+1, k+2))
    me = bpy.data.meshes.new("spots"); me.from_pydata([tuple(x) for x in V], [], F); s = bpy.data.objects.new(f"rock_{name}_spots", me); sc.collection.objects.link(s); me.materials.append(ml); only(s); bpy.ops.export_scene.fbx(filepath=str(OUT/f"rock_{name}_spots.fbx"), **ex); log("done", name)
    if "look" in sys.argv: look(name, lo, hi)
def look(name, lo, hi):
    sc = bpy.context.scene; hi.hide_render = True; m = lo.data.materials[0]; t = m.node_tree; b = next((x for x in t.nodes if x.type == "BSDF_PRINCIPLED"), None) or t.nodes.new("ShaderNodeBsdfPrincipled"); o = next((x for x in t.nodes if x.type == "OUTPUT_MATERIAL"), None) or t.nodes.new("ShaderNodeOutputMaterial"); t.links.new(b.outputs[0], o.inputs[0]); b.inputs["Base Color"].default_value = (.12, .12, .12, 1); b.inputs["Roughness"].default_value = 1
    for s in [x for x in sc.objects if x.type == "MESH"]: s.hide_render = True
    sc.world = bpy.data.worlds.new("w"); sc.world.color = (0, 0, 0); L = bpy.data.lights.new("s", "SUN"); L.energy = 14; L.angle = .004; q = bpy.data.objects.new("s", L); sc.collection.objects.link(q); q.rotation_euler = Vector((.8, -.35, .55)).to_track_quat("Z", "Y").to_euler(); c = bpy.data.cameras.new("c"); c.lens = 50; k = bpy.data.objects.new("c", c); sc.collection.objects.link(k); k.location = Vector((.25, -1, .35)).normalized()*48; k.rotation_euler = k.location.to_track_quat("Z", "Y").to_euler(); sc.camera = k; sc.render.resolution_x, sc.render.resolution_y = 960, 720; sc.cycles.samples = 24
    for w, h in ((hi, lo), (lo, hi)): w.hide_render = False; h.hide_render = True; w.data.materials[0] = m; sc.render.filepath = f"{sys.argv[sys.argv.index('look')+1]}/{name}_{'hi' if w is hi else 'lo'}.png"; bpy.ops.render.render(write_still=True)
A = sys.argv[sys.argv.index("--")+1:]
for a in (list(SHAPE) if A[:1] == ["all"] else [a for a in A if a in SHAPE]): finish(a)
