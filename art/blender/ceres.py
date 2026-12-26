"""Ceres as NASA's Dawn measured it. Relief: Dawn framing camera height model, 60 points a degree (NASA/JPL-Caltech/UCLA/MPS/DLR/IDA, USGS). Tint: PIA20354. Salts in Occator: PIA21906.
The raw files stay out of the repository; fetch them into assets/src/ceres, see art/manifest.csv.
python3 art/blender/ceres.py            writes the maps to assets/game/play
blender -b --factory-startup -P art/blender/ceres.py   writes SM_Ceres.fbx beside them"""
import numpy as np, os, struct, zlib, subprocess, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]; SRC = ROOT/"assets/src/ceres"; OUT = ROOT/"assets/game/play"; KM = 470.0
def spot(lat, lon): a, o = np.radians(lat), np.radians(lon); return np.array([np.cos(a)*np.cos(o), np.cos(a)*np.sin(o), np.sin(a)])
OCCATOR, URVARA = spot(19.8, 239.3), spot(-45.7, 249.2)
def turned():  # how the globe stands in the game: the crater city lies in Urvara, on the night side as seen from the yard, and Occator is on the day side in plain view. Blender's axes: the game's y is minus this y
    n = lambda v: np.array(v, float)/np.linalg.norm(v); frame = lambda a, b: (lambda z: (lambda y: np.stack([np.cross(y, z), y, z], 1))(n(np.cross(z, b))))(n(a)); return frame((-.74, -.62, .02), n((.22, -.73, .65))) @ frame(URVARA, OCCATOR).T
def dtm():  # the raw height model, 21600 x 10800 metres
    f = SRC/"Ceres_Dawn_FC_HAMO_DTM_DLR_Global_60ppd_Oct2016.tif"; b = f.read_bytes()[:90000]; off = struct.unpack("<I", b[4:8])[0]; n = struct.unpack("<H", b[off:off+2])[0]; tag = {struct.unpack("<H", b[off+2+12*i:off+4+12*i])[0]: struct.unpack("<I", b[off+10+12*i:off+14+12*i])[0] for i in range(n)}
    return np.memmap(f, "<i2", "r", struct.unpack("<I", b[tag[273]:tag[273]+4])[0], (10800, 21600))
def heights(w, h):  # metres over the 470 km ball, averaged down
    a = dtm(); rows = np.empty((h, 21600), np.float32); y = np.linspace(0, 10800, h+1); x = np.linspace(0, 21600, w+1)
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
    # that product is colour-stretched to show differences. To the eye Ceres is a neutral, very dark grey (albedo .09), its broad tones faint: keep only a trace of the hue
    blue = d[..., 2]-d[..., 0]; base = np.array([1.015, 1., .975]); fresh = np.clip(blue-.08, 0, .4)
    wide = box((lum*g4).astype(np.float32), 22)/np.maximum(box(g4.repeat(4000, 1).astype(np.float32), 22), .05); tone = np.clip(wide/np.median(wide[500:1500])-1, -.3, .3).astype(np.float32); X = ((np.arange(w)+.5)/w*4000-.5)[None, :]+np.zeros((h, 1)); tone = bil(tone, X, Y)*good[:, :1]
    lap = (box(H, 10)-H)/1000.; small = np.clip(-lap*.06, -.05, .06)  # fresh crests a touch brighter, hollows a touch darker: softened rims
    P3 = np.stack([np.cos(la)[:, None]*np.cos(lo), np.cos(la)[:, None]*np.sin(lo), np.repeat(np.sin(la)[:, None], w, 1)], -1).astype(np.float32); floor = ss(P3 @ spot(19.8, 239.3).astype(np.float32), np.cos(np.radians(8.5)), np.cos(np.radians(5.5)))[..., None]  # Occator: a grey floor
    a = .0465*(1+fresh*.20*(1-floor[..., 0])+tone*.55+small)[..., None]*(base+d*.14*(1-floor))
    P = np.stack([np.cos(la)[:, None]*np.cos(lo), np.cos(la)[:, None]*np.sin(lo), np.repeat(np.sin(la)[:, None], w, 1)], -1).astype(np.float32); C = spot(20, 239); E = np.array([-np.sin(np.radians(239)), np.cos(np.radians(239)), 0]); N = np.cross(C, E); o = picture("PIA21906.jpg", 13000, 13000, 1)[..., 0].astype(np.float32)
    o = o.reshape(3250, 4, 3250, 4).mean((1, 3)); near = P @ C > np.cos(np.radians(6)); x, y = P @ E, P @ N; v = bil(o, 1625*(1+x)-.5, 1625*(1-y)-.5); salt = np.where(near, np.clip((v-128)/127, 0, 1)**1.1, 0)
    l2 = lum/np.maximum(box(lum, 60), 1e-3); s2 = bil(l2.astype(np.float32), X, Y); young = sum(ss(P @ spot(a_, o_), np.cos(np.radians(r_)), np.cos(np.radians(r_*.6))) for a_, o_, r_ in ((5.7, 10.8, 2.6), (42.2, 359.6, 1.7), (-39.4, 173.4, 2.0), (-10.4, 316., 1.5), (.7, 310.6, 1.2)))  # Haulani, Oxo, Kupalo, Ahuna Mons, Xevioso: the other places with bright ground
    far = ss(s2, 1.35, 2.6)*np.minimum(young, 1); print("salt", (salt > .5).sum(), "elsewhere", (far > .5).sum()); s = np.clip(salt+far*.38, 0, 1)[..., None]
    a = a*(1-s)+s*np.array([.36, .355, .34]); print("mean linear", a.mean((0, 1))); q = np.clip(a, 0, 1); png("ceres_color.png", np.where(q <= .0031308, q*12.92, 1.055*q**(1/2.4)-.055)*255+np.random.default_rng(3).random((h, w, 1))-.5)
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
def vnoise(N, cells, rng):  # smooth random field over the cap, about 0 to 1
    g = rng.random((cells+2, cells+2)).astype(np.float32); x = np.linspace(0, cells, N, dtype=np.float32); i = np.minimum(x.astype(int), cells); f = x-i; f = f*f*(3-2*f); r = g[:, i]*(1-f)+g[:, i+1]*f; return r[i]*(1-f[:, None])+r[i+1]*f[:, None]
def cap(N=4096, T=.47):
    """Finer ground for the one face the yard sees. Ceres stands still before the camera there, so this map is projected as seen from the yard (9e6 off, 3.8e6 in radius): its texels are even on screen and nothing stretches towards the limb.
    The large forms (craters with their flat floors, slumped walls and peaks, chains and grooves) are the height model at its 60 points a degree, walls a little sharpened. Stamped on it are craters that are not real Ceres features: a steep size law from under 1 km,
    most of them worn, a few fresh with a bright blanket, gathered in clusters and chains, scarce on smooth plains and inside Occator, and some thousands of 3.5 to 24 km with simpler profiles, because the model keeps those sizes soft. R, G: slopes as in ceres_normal. B: brightness, .5 is unchanged. A: Occator's salts, 255 is none."""
    A = dtm(); unit = lambda v: v/np.linalg.norm(v); Dg = unit(np.array([.15, -.96, -.24])); ex = unit(np.cross([0, 0, 1.], Dg)); ey = np.cross(Dg, ex); k = 9/3.8; C = Dg*k; M = turned(); flip = np.array([1, -1, 1.]); f32 = lambda v: np.array(v, np.float32)
    u = (np.arange(N, dtype=np.float32)+.5)/N*2-1; d = f32(Dg)+f32(T)*(u[None, :, None]*f32(ex)+u[:, None, None]*f32(ey)); d /= np.linalg.norm(d, axis=-1, keepdims=True); bb = d @ f32(C); disc = bb*bb-np.float32(k*k-1); on = disc > 0; q = d*(bb-np.sqrt(np.maximum(disc, 0)))[..., None]-f32(C); del d, bb, disc
    q /= np.linalg.norm(q, axis=-1, keepdims=True); P = (q*f32(flip)) @ f32(M); del q; Q = P*np.float32(KM); texel = 2*T*(k-1)/N*KM
    lon = np.arctan2(P[..., 1], P[..., 0]); x = (lon % np.float32(2*np.pi))*np.float32(21600/(2*np.pi))-.5; y = np.clip((.5-np.arcsin(np.clip(P[..., 2], -1, 1))/np.float32(np.pi))*10800-.5, 0, 10798.999); H = np.zeros((N, N), np.float32)
    for a0 in range(0, N, 256):
        xx, yy = x[a0:a0+256].astype(np.float64), y[a0:a0+256].astype(np.float64); x0 = np.floor(xx).astype(int); y0 = yy.astype(int); fx = xx-x0; fy = yy-y0; x0 %= 21600; x1 = (x0+1) % 21600; H[a0:a0+256] = ((A[y0, x0]*(1-fx)+A[y0, x1]*fx)*(1-fy)+(A[y0+1, x0]*(1-fx)+A[y0+1, x1]*fx)*fy)/1000
    del x, y; H = box(H, 3); H += np.float32(.75)*(H-box(H, 24))  # km; walls and rims a little crisper than the model's own smoothing leaves them
    rough = box(np.abs(H-box(H, 16)), 40); rough /= np.percentile(rough[on], 60); rng = np.random.default_rng(7); tint = np.ones((N, N), np.float32); S = np.zeros((N, N), np.float32); view = (Dg*flip) @ M
    occ = OCCATOR; away = np.degrees(np.arccos(np.clip(P @ f32(occ), -1, 1))); dens = np.clip(rough-.35, .05, 1.8)**1.4*(.12+1.6*ss(vnoise(N, 9, rng), .35, .75))*(.35+1.3*vnoise(N, 37, rng)); dens *= (.06+.94*ss(away, 5.6, 7.5))*(.45+.55*ss(away, 7.5, 12)); dens = (dens/np.percentile(dens[on], 97)).astype(np.float32); del rough
    # the Dawn mosaic about Occator: real ejecta and old bright and dark ground, without its broad light
    o = picture("PIA21906.jpg", 13000, 13000, 1)[..., 0].astype(np.float32).reshape(3250, 4, 3250, 4).mean((1, 3)); Cm = spot(20, 239); E = np.array([-np.sin(np.radians(239)), np.cos(np.radians(239)), 0]); Nn = np.cross(Cm, E)
    at = lambda m, p: bil(m, 1625*(1+p @ f32(E))-.5, 1625*(1-p @ f32(Nn))-.5); face = ss(P @ f32(Cm), .45, .7)
    hp = np.clip(o/np.maximum(box(o, 36), 8)-1, -.22, .3).astype(np.float32); tint += np.float32(.5)*at(hp, P)*face*ss(away, 4.5, 7)
    # Occator's salts, from the same mosaic: the bright heart and the fainter group east of it, soft and patchy at the edges
    bright = np.clip((o-122)/110, 0, 1).astype(np.float32); iy, ix = np.mgrid[0:3250, 0:3250]; px, py = (ix+.5)/1625-1, 1-(iy+.5)/1625; cx, cy = occ @ E, occ @ Nn; far = np.hypot(px-cx, py-cy)*KM  # km from the middle of the crater, as the mosaic sees it
    w = np.where(far < 22, bright, 0)**2; w[far > 10] = 0; hx, hy = (w*px).sum()/w.sum(), (w*py).sum()/w.sum(); heart = np.hypot(px-hx, py-hy)*KM; soft = .65*box(bright, 2)+.55*box(bright, 9); gain = np.where(far < 30, (.42+.58*(1-ss(heart, 6, 12)))*(1-ss(far, 24, 30)), 0); salt = np.clip(soft*gain+.55*np.exp(-(heart/2.6)**2)+.10*np.exp(-(heart/8)**2), 0, 1).astype(np.float32); del iy, ix, px, py, w, soft, gain, heart, far, bright
    sa = at(salt, P)*(away < 8); sa *= .72+.56*vnoise(N, 700, rng); sa = np.clip(sa, 0, 1)
    hp3 = hx*E+hy*Nn+np.sqrt(max(1-hx*hx-hy*hy, 0))*Cm; r = np.linalg.norm(Q-f32(hp3*KM), axis=-1); H += -.30*np.clip(1-((r/5.5)**2)**2, 0, 1)+.45*np.clip(1-(r/2.4)**2, 0, 1)**1.5  # the pit under the heart, and the dome that stands in it
    print("salt heart", np.degrees(np.arcsin(hp3[2])), np.degrees(np.arctan2(hp3[1], hp3[0])) % 360, flush=True); del r
    def place(pm):  # a point of the map to its pixel
        g = (M @ pm)*flip; wv = C+g; z = wv @ Dg; return (wv @ ex)/z/T, (wv @ ey)/z/T
    def pick(n):  # places for craters, thick where the ground is old and rough
        c = rng.normal(size=(n*16, 3)); c /= np.linalg.norm(c, axis=1, keepdims=True); c = c[c @ -view > .40]; g = (c @ M.T)*flip; wv = C+g; z = wv @ Dg; uu, vv = (wv @ ex)/z/T, (wv @ ey)/z/T; inside = (np.abs(uu) < 1) & (np.abs(vv) < 1); c, uu, vv = c[inside], uu[inside], vv[inside]; keep = rng.random(len(c)) < dens[((vv+1)/2*N).astype(int), ((uu+1)/2*N).astype(int)]; return c[keep][:n]
    sizes = lambda n, lo_, hi, a: lo_*(1-rng.random(n)*(1-(lo_/hi)**a))**(-1/a)  # N(>D) goes as D**-a
    pts = list(pick(150000)); Ds = list(sizes(len(pts), .85, 9., 2.3))
    soft = []
    for p in pick(70):  # clusters, as ejecta falls, shallow as most secondaries are
        for _ in range(rng.integers(12, 70)): pts.append(unit(p+rng.normal(size=3)*rng.uniform(4, 9)/KM)); Ds.append(sizes(1, .8, 2.6, 2.4)[0]); soft.append(len(pts)-1)
    link = []
    for j, p in enumerate(pick(48)):  # chains of secondaries, half of them flung out from Occator
        way = unit(np.cross(p, np.cross(occ, p))) if j % 2 else unit(np.cross(p, rng.normal(size=3))); side = np.cross(p, way); step = rng.uniform(1.8, 3.4); bend = rng.uniform(-.1, .1); s = 0.
        for i in range(rng.integers(7, 18)): Dk = step*rng.uniform(.4, 1.5); s += Dk*rng.uniform(.45, 1.15); pts.append(unit(p+way*s/KM+side*(bend*s*s/30+rng.normal()*.6)/KM)); Ds.append(Dk); link.append(len(pts)-1)
    age = list(rng.random(len(pts))); age = [min(q, .9) if D_ > 3 else q for q, D_ in zip(age, Ds)]
    for i in link: age[i] = .45+.33*rng.random()
    for i in soft: age[i] = .68*rng.random()
    for j, p in enumerate(pick(110)): pts.append(p); Ds.append(rng.uniform(5., 10.) if j < 12 else sizes(1, 1.4, 5., 1.8)[0]); age.append(1.)  # the young ones: sharp, with a bright blanket
    for p in pick(2600): pts.append(p); Ds.append(sizes(1, 3.5, 24., 1.8)[0]); age.append(.5+.47*rng.random())  # middle sizes, invented: the model keeps the real ones soft
    pts = np.array(pts); Ds = np.array(Ds); age = np.array(age); order = np.argsort(age); print("craters", len(pts), flush=True)  # oldest first; a newer one wears away what lay there
    for i in order:
        p = pts[i]; cu, cv = place(p); rad = Ds[i]/2; half = int(min((5. if age[i] >= 1 else 2.3)*rad/texel*1.25, 190))+3; j0, i0 = int((cu+1)/2*N), int((cv+1)/2*N); a0, a1, b0, b1 = max(i0-half, 0), min(i0+half+1, N), max(j0-half, 0), min(j0+half+1, N)
        if a0 >= a1 or b0 >= b1: continue
        V = Q[a0:a1, b0:b1]-f32(p*KM); e1 = unit(np.cross(p, (.3, .5, .8))); e2 = np.cross(p, e1); r = np.sqrt((V*V).sum(-1))/np.float32(rad); th = np.arctan2(V @ f32(e2), V @ f32(e1)); p2, p3 = rng.uniform(0, 6.3, 2); r = r*(1+rng.uniform(0, .13)*np.cos(2*th+p2).astype(np.float32)+rng.uniform(0, .07)*np.cos(3*th+p3).astype(np.float32))
        fresh = age[i] > .97; mid = age[i] > (.58 if Ds[i] > 1.4 else .7) and not fresh; dep = Ds[i]*(rng.uniform(.17, .23) if fresh else rng.uniform(.1, .17) if mid else .075+.085*rng.random()**2); wid = rng.uniform(.18, .26) if fresh else rng.uniform(.24, .4) if mid else rng.uniform(.26, .42); lip = dep*(.24 if fresh else .2)
        flat = rng.uniform(.3, .72) if Ds[i] > 1.8 else rng.uniform(0, .25); bowl = np.clip((1-r*r)/(1-flat*flat), 0, 1); 
        if not fresh: bowl = bowl*bowl*(3-2*bowl)
        ins = np.clip((1.25-r)/.5, 0, 1); S[a0:a1, b0:b1] *= 1-(.85 if fresh else .45)*ins
        rimw = lip*np.exp(-((r-1.03)/wid)**2)*(1+rng.uniform(-.45, .45)*np.cos(th+p2+p3).astype(np.float32)); S[a0:a1, b0:b1] += rimw-dep*bowl
        if fresh: ray = .55+.45*np.cos(int(rng.integers(3, 7))*th+p3).astype(np.float32)*np.cos(2*th+p2).astype(np.float32); tint[a0:a1, b0:b1] *= 1+rng.uniform(.18, .48)*(1.7 if Ds[i] > 5 else 1)*np.exp(-(r/(1.25+(1.7 if Ds[i] > 5 else .9)*ray))**2)*(.55+.45*ray)
        elif mid and rng.random() < .3: tint[a0:a1, b0:b1] *= 1+rng.uniform(.03, .08)*np.exp(-((r-1)/.3)**2)
    H += S; del S, dens, P
    tint *= .965+.07*vnoise(N, 1500, rng)*vnoise(N, 260, rng)*2  # the grain of broken ground
    lon_ = lon; del lon
    out = np.zeros((N, N, 4), np.float32)
    Pu = np.gradient(Q, axis=1); Pv = np.gradient(Q, axis=0); hu = np.gradient(H, axis=1); hv = np.gradient(H, axis=0); a = (Pu*Pu).sum(-1); b_ = (Pu*Pv).sum(-1); dd = (Pv*Pv).sum(-1); det = np.maximum(a*dd-b_*b_, 1e-12)
    G = Pu*((dd*hu-b_*hv)/det)[..., None]+Pv*((a*hv-b_*hu)/det)[..., None]; del Pu, Pv, hu, hv, a, b_, dd, det, H
    east = np.stack([-np.sin(lon_), np.cos(lon_), 0*lon_], -1); Pn = Q/np.float32(KM); north = np.cross(Pn, east); ge = -(G*east).sum(-1); gn = -(G*north).sum(-1); del G, east, north, Pn, Q
    m = np.maximum(np.sqrt(ge*ge+gn*gn), 1e-6); k_ = np.where(m > .4, .4+.22*np.tanh((m-.4)/.22), m)/m; ge *= k_; gn *= k_; del m, k_  # ground does not stand steeper than its own rubble lies: crater on crater wall would else add up to black pits
    l = np.sqrt(ge*ge+gn*gn+1); out[..., 0] = np.where(on, ge/l, 0)*127.5+127.5; out[..., 1] = np.where(on, gn/l, 0)*127.5+127.5; out[..., 2] = np.where(on, np.clip(.5+(tint-1)/.8, 0, 1), .5)*255; out[..., 3] = 255-240*sa; png(os.environ.get("CAPOUT", "ceres_cap.png"), out)
def ellipsoid(w, h): la = grid(w, h)[1]; return ((1/np.sqrt((np.cos(la)/482.1)**2+(np.sin(la)/445.9)**2)-KM)*1000).astype(np.float32)[:, None]
def smooth(w, h): E = ellipsoid(w, h); return E+.35*box(heights(w, h)-E, 2)
def mesh(w=640, h=320):
    import bpy, bmesh; bpy.ops.wm.read_factory_settings(use_empty=True); H = smooth(w*2, h*2); T = turned(); la = (.5-np.arange(h+1)/h)*np.pi; lo = np.arange(w+1)/w*2*np.pi; LO, LA = np.meshgrid(lo, la); P = np.stack([np.cos(LA)*np.cos(LO), np.cos(LA)*np.sin(LO), np.sin(LA)], -1); r = 1+bil(H, LO/(2*np.pi)*w*2-.5, (.5-LA/np.pi)*h*2-.5)/1000/KM; r[0], r[-1] = r[0].mean(), r[-1].mean(); D = P @ T.T; v = (D*r[..., None]).reshape(-1, 3); print("radius", r.min(), r.max())
    i = np.arange(h*w).reshape(h, w); y, x = np.divmod(i.ravel(), w); q = w+1; f = np.stack([y*q+x, (y+1)*q+x, (y+1)*q+x+1, y*q+x+1], 1); me = bpy.data.meshes.new("SM_Ceres"); me.from_pydata(v.tolist(), [], f.tolist()); uv = me.uv_layers.new(name="UVMap"); li = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", li); U = np.stack([LO/(2*np.pi), .5+LA/np.pi], -1).reshape(-1, 2); uv.data.foreach_set("uv", U[li].astype(np.float32).ravel()); me.shade_smooth(); me.normals_split_custom_set(D.reshape(-1, 3)[li].tolist())
    o = bpy.data.objects.new("SM_Ceres", me); bpy.context.scene.collection.objects.link(o); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.export_scene.fbx(filepath=str(OUT/"SM_Ceres.fbx"), use_selection=True, object_types={"MESH"}, mesh_smooth_type="FACE", use_tspace=True, add_leaf_bones=False, apply_scale_options="FBX_SCALE_NONE")
if __name__ == "__main__":
    if "bpy" in sys.modules or "--" in sys.argv: mesh()
    else:
        what = sys.argv[1:] or ["relief", "colour", "horizon", "lights", "cap"]; H = relief() if "relief" in what else None
        if "colour" in what: colour(H if H is not None else heights(8192, 4096))
        if "horizon" in what: horizon()
        if "lights" in what: lights()
        if "cap" in what: cap()
