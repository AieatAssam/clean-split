"""Ceres as NASA's Dawn measured it. Relief: Dawn framing camera height model, 60 points a degree (NASA/JPL-Caltech/UCLA/MPS/DLR/IDA, USGS). Tint: PIA20354. Salts in Occator: PIA21906.
The raw files stay out of the repository; fetch them into assets/src/ceres, see art/manifest.csv.
python3 art/blender/ceres.py            writes the maps to assets/game/play
blender -b --factory-startup -P art/blender/ceres.py   writes SM_Ceres.fbx beside them"""
import numpy as np, struct, zlib, subprocess, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]; SRC = ROOT/"assets/src/ceres"; OUT = ROOT/"assets/game/play"; KM = 470.0
def spot(lat, lon): a, o = np.radians(lat), np.radians(lon); return np.array([np.cos(a)*np.cos(o), np.cos(a)*np.sin(o), np.sin(a)])
OCCATOR, URVARA = spot(19.8, 239.3), spot(-45.7, 249.2)
def turned():  # how the globe stands in the game: the crater city lies in Urvara, on the night side as seen from the yard, and Occator is on the day side in plain view. Blender's axes: the game's y is minus this y
    n = lambda v: np.array(v, float)/np.linalg.norm(v); frame = lambda a, b: (lambda z: (lambda y: np.stack([np.cross(y, z), y, z], 1))(n(np.cross(z, b))))(n(a)); return frame((-.74, -.62, .02), n((.22, -.73, .65))) @ frame(URVARA, OCCATOR).T
def heights(w, h):  # metres over the 470 km ball, averaged down
    f = SRC/"Ceres_Dawn_FC_HAMO_DTM_DLR_Global_60ppd_Oct2016.tif"; b = f.read_bytes()[:90000]; off = struct.unpack("<I", b[4:8])[0]; n = struct.unpack("<H", b[off:off+2])[0]; tag = {struct.unpack("<H", b[off+2+12*i:off+4+12*i])[0]: struct.unpack("<I", b[off+10+12*i:off+14+12*i])[0] for i in range(n)}
    a = np.memmap(f, "<i2", "r", struct.unpack("<I", b[tag[273]:tag[273]+4])[0], (10800, 21600)); rows = np.empty((h, 21600), np.float32); y = np.linspace(0, 10800, h+1); x = np.linspace(0, 21600, w+1)
    for i in range(h): rows[i] = np.asarray(a[int(y[i]):max(int(y[i])+1, int(np.ceil(y[i+1])))]).astype(np.float32).mean(0)
    c = np.concatenate([np.zeros((h, 1)), np.cumsum(rows.astype(np.float64), 1)], 1); g = np.arange(21601); at = lambda q: c[:, np.floor(q).astype(int)]*(1-q % 1)+c[:, np.minimum(np.floor(q).astype(int)+1, 21600)]*(q % 1); return ((at(x[1:])-at(x[:-1]))/(21600/w)).astype(np.float32)
def png(f, a):
    a = np.clip(a+.5, 0, 255).astype(np.uint8); h, w = a.shape[:2]; c = 1 if a.ndim == 2 else a.shape[2]; raw = np.concatenate([np.zeros((h, 1), np.uint8), a.reshape(h, -1)], 1).tobytes(); k = lambda t, d: struct.pack(">I", len(d))+t+d+struct.pack(">I", zlib.crc32(t+d))
    (OUT/f).write_bytes(b"\x89PNG\r\n\x1a\n"+k(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, {1: 0, 3: 2, 4: 6}[c], 0, 0, 0))+k(b"IDAT", zlib.compress(raw, 5))+k(b"IEND", b"")); print(f, w, h, flush=True)
def picture(f, w, h, c): return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", str(SRC/f), "-f", "rawvideo", "-pix_fmt", {1: "gray", 3: "rgb24"}[c], "-"], capture_output=True, check=True).stdout, np.uint8).reshape(h, w, c)
def box(a, r):  # a running mean, twice, round the globe and up to the poles
    for _ in range(2):
        for ax in (0, 1):
            p = np.concatenate([a.take(range(-r-1, 0), ax), a, a.take(range(r), ax)], 1) if ax else np.concatenate([a[:r+1][::-1], a, a[-r:][::-1]], 0); c = np.cumsum(p.astype(np.float64), ax); n = a.shape[ax]; a = ((c.take(range(2*r+1, 2*r+1+n), ax)-c.take(range(n), ax))/(2*r+1)).astype(np.float32)
    return a
def bil(a, x, y):  # a map read between its points: x wraps, y does not
    h, w = a.shape[:2]; x0 = np.floor(x).astype(int); y0 = np.clip(np.floor(y).astype(int), 0, h-2); fx = (x-x0).astype(np.float32); fy = np.clip(y-y0, 0, 1).astype(np.float32); x0 %= w; x1 = (x0+1) % w
    if a.ndim == 3: fx, fy = fx[..., None], fy[..., None]
    return (a[y0, x0]*(1-fx)+a[y0, x1]*fx)*(1-fy)+(a[y0+1, x0]*(1-fx)+a[y0+1, x1]*fx)*fy
def grid(w, h): return (np.arange(w)+.5)/w*2*np.pi, (.5-(np.arange(h)+.5)/h)*np.pi
ss = lambda x, a, b: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a), 0, 1))
def relief(w=8192, h=4096):
    H = heights(w, h); lo, la = grid(w, h); R = KM*1000; e = (np.roll(H, -1, 1)-np.roll(H, 1, 1))/(4*np.pi/w*R*np.maximum(np.cos(la), .02))[:, None]; s = np.gradient(H, axis=0)/(np.pi/h*R)
    n = np.stack([-e, s, np.ones_like(e)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True); png("ceres_normal.png", n*127.5+127.5); return H
def horizon(w=4096, h=2048):  # how high the ground stands towards eight points of the compass: 0 is 6 degrees under level, 255 is 50 over it
    H = heights(w, h)/1000; lo, la = grid(w, h); LA = la[:, None]; top = []; steps = np.concatenate([np.arange(1, 9), 8*1.24**np.arange(1, 17)])*np.pi/h
    for k in range(8):
        az = k*np.pi/4; best = np.full((h, w), -.105, np.float32)
        for d in steps:
            s2 = np.clip(np.sin(LA)*np.cos(d)+np.cos(LA)*np.sin(d)*np.cos(az), -1, 1); dl = np.arctan2(np.sin(az)*np.sin(d)*np.cos(LA), np.cos(d)-np.sin(LA)*s2); y = (.5-np.arcsin(s2)/np.pi)*h-.5; q = bil(H, np.arange(w)[None, :]+dl/(2*np.pi)*w, np.broadcast_to(y, (h, w)))
            r = KM+q; best = np.maximum(best, np.arctan2(r*np.cos(d)-(KM+H), r*np.sin(d)))
        top.append((best+.105)/(.873+.105)*255); print("horizon", k, flush=True)
    png("ceres_rise0.png", np.stack(top[:4], -1)); png("ceres_rise1.png", np.stack(top[4:], -1))
def colour(H, w=8192, h=4096):
    lo, la = grid(w, h); LA = np.degrees(la)[:, None]; c = (picture("PIA20354.jpg", 4000, 2000, 3)/255.).astype(np.float32)**2.2; good = (ss(LA, -56, -46)*(1-ss(LA, 52, 62))).astype(np.float32)
    lum = c @ np.array([.3, .59, .11], np.float32); g4 = ss(np.degrees((.5-(np.arange(2000)+.5)/2000)*np.pi)[:, None], -56, -46)*(1-ss(np.degrees((.5-(np.arange(2000)+.5)/2000)*np.pi)[:, None], 52, 62)); m = (box(c, 7)/np.maximum(box(lum, 7), 1e-3)[..., None])  # hue without the sunlight that is baked into the picture
    mean = (m*g4[..., None]).sum((0, 1))/(g4.sum()*4000); print("mean hue", mean); X = ((np.arange(w)+.5)/w*4000-.5)[None, :]+np.zeros((h, 1)); Y = ((np.arange(h)+.5)/h*2000-.5)[:, None]+np.zeros((1, w)); hue = bil(m.astype(np.float32), X, Y); d = (hue-mean)*good[..., None]
    blue = d[..., 2]-d[..., 0]; base = np.array([1.045, 1., .925])  # dark, a little brown
    fresh = np.clip(blue-.05, 0, .5); lap = (box(H, 10)-H)/1000.; small = np.clip(-lap*.16, -.14, .16)  # crests keep a little brighter, hollows a little darker
    a = .0465*(1+fresh*.55+np.clip(blue, -.2, .3)*.28+small)[..., None]*(base+d*.50)
    P = np.stack([np.cos(la)[:, None]*np.cos(lo), np.cos(la)[:, None]*np.sin(lo), np.repeat(np.sin(la)[:, None], w, 1)], -1).astype(np.float32); C = spot(20, 239); E = np.array([-np.sin(np.radians(239)), np.cos(np.radians(239)), 0]); N = np.cross(C, E); o = picture("PIA21906.jpg", 13000, 13000, 1)[..., 0].astype(np.float32)
    o = o.reshape(3250, 4, 3250, 4).mean((1, 3)); near = P @ C > np.cos(np.radians(6)); x, y = P @ E, P @ N; v = bil(o, 1625*(1+x)-.5, 1625*(1-y)-.5); salt = np.where(near, np.clip((v-112)/143, 0, 1)**1.25, 0)
    l2 = lum/np.maximum(box(lum, 60), 1e-3); s2 = bil(l2.astype(np.float32), X, Y); young = sum(ss(P @ spot(a_, o_), np.cos(np.radians(r_)), np.cos(np.radians(r_*.6))) for a_, o_, r_ in ((5.7, 10.8, 2.6), (42.2, 359.6, 1.7), (-39.4, 173.4, 2.0), (-10.4, 316., 1.5), (.7, 310.6, 1.2)))  # Haulani, Oxo, Kupalo, Ahuna Mons, Xevioso: the other places with bright ground
    far = ss(s2, 1.35, 2.6)*np.minimum(young, 1); print("salt", (salt > .5).sum(), "elsewhere", (far > .5).sum()); s = np.clip(salt+far*.38, 0, 1)[..., None]
    a = a*(1-s)+s*np.array([.33, .34, .335]); print("mean linear", a.mean((0, 1))); q = np.clip(a, 0, 1); png("ceres_color.png", np.where(q <= .0031308, q*12.92, 1.055*q**(1/2.4)-.055)*255+np.random.default_rng(3).random((h, w, 1))-.5)
def lights(w=4096, h=2048):  # who lives outside the city: small works on crater floors within a day's drive of it, and the lamps along the roads between them
    sys.path.insert(0, str(pathlib.Path(__file__).parent)); rng = np.random.default_rng(21); H = heights(w, h); low = box(H, 24)-H; lo, la = grid(w, h); P = np.stack([np.cos(la)[:, None]*np.cos(lo), np.cos(la)[:, None]*np.sin(lo), np.repeat(np.sin(la)[:, None], w, 1)], -1).reshape(-1, 3); L = np.zeros(w*h, np.float32); near = P @ URVARA; ok = np.flatnonzero((near > np.cos(.95)) & (near < np.cos(.20)) & (low.ravel() > 450)); hub = [URVARA]
    def lamp(p, v): p = p/np.linalg.norm(p); x = int((np.arctan2(p[1], p[0]) % (2*np.pi))/(2*np.pi)*w) % w; y = int((.5-np.arcsin(p[2])/np.pi)*h) % h; L[y*w+x] = max(L[y*w+x], v)
    while len(hub) < 34:
        c = P[ok[rng.integers(len(ok))]]
        if min(np.arccos(np.clip(c @ q, -1, 1)) for q in hub) > .075: hub.append(c)
    for i, c in enumerate(hub[1:], 1):
        big = rng.random()**2.5; [lamp(c+rng.normal(size=3)*(.0022+.007*big), .25+.75*rng.random()**2) for _ in range(int(10+130*big))]; to = min(hub[:i], key=lambda q: np.arccos(np.clip(c @ q, -1, 1))); d = np.arccos(np.clip(c @ to, -1, 1)); side = np.cross(c, to); a, b = rng.normal(size=2)*.05
        for t in np.arange(0, 1, .0032/d): lamp(c*(1-t)+to*t+side*(a*np.sin(t*np.pi)+b*np.sin(t*2*np.pi)), .10+.12*rng.random())
    png("ceres_lights.png", L.reshape(h, w)*255)
def mesh(w=640, h=320):
    import bpy, bmesh; bpy.ops.wm.read_factory_settings(use_empty=True); H = heights(w*2, h*2); T = turned(); la = (.5-np.arange(h+1)/h)*np.pi; lo = np.arange(w+1)/w*2*np.pi; LO, LA = np.meshgrid(lo, la); P = np.stack([np.cos(LA)*np.cos(LO), np.cos(LA)*np.sin(LO), np.sin(LA)], -1); r = 1+bil(H, LO/(2*np.pi)*w*2-.5, (.5-LA/np.pi)*h*2-.5)/1000/KM; r[0], r[-1] = r[0].mean(), r[-1].mean(); D = P @ T.T; v = (D*r[..., None]).reshape(-1, 3); print("radius", r.min(), r.max())
    i = np.arange(h*w).reshape(h, w); y, x = np.divmod(i.ravel(), w); q = w+1; f = np.stack([y*q+x, (y+1)*q+x, (y+1)*q+x+1, y*q+x+1], 1); me = bpy.data.meshes.new("SM_Ceres"); me.from_pydata(v.tolist(), [], f.tolist()); uv = me.uv_layers.new(name="UVMap"); li = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", li); U = np.stack([LO/(2*np.pi), .5+LA/np.pi], -1).reshape(-1, 2); uv.data.foreach_set("uv", U[li].astype(np.float32).ravel()); me.shade_smooth(); me.normals_split_custom_set(D.reshape(-1, 3)[li].tolist())
    o = bpy.data.objects.new("SM_Ceres", me); bpy.context.scene.collection.objects.link(o); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.export_scene.fbx(filepath=str(OUT/"SM_Ceres.fbx"), use_selection=True, object_types={"MESH"}, mesh_smooth_type="FACE", use_tspace=True, add_leaf_bones=False, apply_scale_options="FBX_SCALE_NONE")
if __name__ == "__main__":
    if "bpy" in sys.modules or "--" in sys.argv: mesh()
    else:
        what = sys.argv[1:] or ["relief", "colour", "horizon", "lights"]; H = relief() if "relief" in what else None
        if "colour" in what: colour(H if H is not None else heights(8192, 4096))
        if "horizon" in what: horizon()
        if "lights" in what: lights()
