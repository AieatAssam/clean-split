"""Ceres as NASA's Dawn measured it. Relief: Dawn framing camera height model, 60 points a degree (NASA/JPL-Caltech/UCLA/MPS/DLR/IDA, USGS). Tint: PIA20354. Small craters, bright ground and the salts in Occator: PIA21906.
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
def finer(w, h):  # what ground() adds to the height model, in metres, on a map of the whole globe; nothing where the mosaic does not reach
    f = box(ground()[2], 1); W = len(f); B = mosaic().astype(np.float32); lo, la = grid(w, h); out = np.zeros((h, w), np.float32)
    for a0 in range(0, h, 256): c = np.cos(la[a0:a0+256])[:, None]; V = np.stack([c*np.cos(lo), c*np.sin(lo), np.repeat(np.sin(la[a0:a0+256])[:, None], w, 1)], -1).astype(np.float32) @ B; out[a0:a0+256] = bil(f, W/2*(1+V[..., 0])-.5, np.clip(W/2*(1-V[..., 1])-.5, 0, W-1.001))*ss(V[..., 2], .22, .42)*1000*BOLD
    return out
def relief(w=8192, h=4096):
    H = heights(w, h)+finer(w, h); lo, la = grid(w, h); R = KM*1000; e = (np.roll(H, -1, 1)-np.roll(H, 1, 1))/(4*np.pi/w*R*np.maximum(np.cos(la), .02))[:, None]; s = np.gradient(H, axis=0)/(np.pi/h*R)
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
    P3 = np.stack([np.cos(la)[:, None]*np.cos(lo), np.cos(la)[:, None]*np.sin(lo), np.repeat(np.sin(la)[:, None], w, 1)], -1).astype(np.float32); floor = ss(P3 @ spot(19.8, 239.3).astype(np.float32), np.cos(np.radians(8.5)), np.cos(np.radians(5.5)))[..., None]  # Occator: a grey floor
    a = .0465*(1+fresh*.20*(1-floor[..., 0])+tone*.55)[..., None]*(base+d*.14*(1-floor))
    P = np.stack([np.cos(la)[:, None]*np.cos(lo), np.cos(la)[:, None]*np.sin(lo), np.repeat(np.sin(la)[:, None], w, 1)], -1).astype(np.float32); C = spot(20, 239); E = np.array([-np.sin(np.radians(239)), np.cos(np.radians(239)), 0]); N = np.cross(C, E); o = picture("PIA21906.jpg", 13000, 13000, 1)[..., 0].astype(np.float32)
    o = o.reshape(3250, 4, 3250, 4).mean((1, 3)); near = P @ C > np.cos(np.radians(6)); x, y = (P @ mosaic().astype(np.float32)).transpose(2, 0, 1)[:2]; v = bil(o, 1625*(1+x)-.5, 1625*(1-y)-.5); salt = np.where(near, np.clip((v-128)/127, 0, 1)**1.1, 0)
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
ROLL = np.array([[.999857, -.005715, .015904], [.005712, .999984, .0002], [-.015905, -.000109, .999874]])  # PIA21906 is not centred quite where the nominal 20 N, 239 E puts it: fitted against the height model, to under a pixel of 145 m
def mosaic(): Cm = spot(20, 239); E = np.array([-np.sin(np.radians(239)), np.cos(np.radians(239)), 0]); return np.stack([E, np.cross(Cm, E), Cm], 1) @ ROLL  # the mosaic's right, up and towards the eye, on Ceres
KEPT = []; BOLD = 1.7  # the small craters stand 1.7 times as deep as measured. Dawn's published pictures are stretched in contrast at least that much, and they are what Ceres looks like to anyone who has seen it; the large forms keep their true height
def ground(W=6500):
    """Ground finer than the height model, measured and not invented. PIA21906 is Dawn's low-orbit mosaic of the whole face round Occator, 72 m a pixel, seen from straight above its middle. Its shading holds every small crater the
    height model smooths away. Tile by tile the Sun of the mosaic is found by fitting its light and dark to the model's own slopes; then the shading is turned back into height along that Sun (photoclinometry). The model keeps the waves longer than 4 km,
    the shading gives the shorter ones, and what is left over after the slopes are explained is brightness of the ground itself. Returns the mosaic, the model's heights and what the shading adds to them, in km, the brightness (0 is the mean) and the fine shading itself, all W square in the mosaic's own frame."""
    if KEPT: return KEPT[0]
    I = picture("PIA21906.jpg", 13000, 13000, 1)[..., 0].reshape(W, 2, W, 2).astype(np.uint16).sum((1, 3)).astype(np.float32)/4; Cm = spot(20, 239); E = np.array([-np.sin(np.radians(239)), np.cos(np.radians(239)), 0]); B = np.stack([E, np.cross(Cm, E), Cm], 1) @ ROLL; A = dtm(); H = np.zeros((W, W), np.float32); ax = (np.arange(W)+.5)/(W/2)-1
    for a0 in range(0, W, 250):
        px, py = np.meshgrid(ax, -ax[a0:a0+250]); r2 = px*px+py*py; P = np.stack([px, py, np.sqrt(np.maximum(1-r2, 0))], -1) @ B.T; x = (np.arctan2(P[..., 1], P[..., 0]) % (2*np.pi))*(21600/(2*np.pi))-.5; y = np.clip((.5-np.arcsin(np.clip(P[..., 2], -1, 1))/np.pi)*10800-.5, 0, 10798.999); x0 = np.floor(x).astype(int); y0 = y.astype(int); fx = x-x0; fy = y-y0; x0 %= 21600; x1 = (x0+1) % 21600
        H[a0:a0+250] = np.where(r2 < 1, ((A[y0, x0]*(1-fx)+A[y0, x1]*fx)*(1-fy)+(A[y0+1, x0]*(1-fx)+A[y0+1, x1]*fx)*fy)/1000, 0)
    X, Y = np.meshgrid(ax, -ax); far = X*X+Y*Y; del X, Y; G = I/np.maximum(box(I, 24), 4)-1; Hb = box(H, 3); Hb -= box(Hb, 24); gy, gx = np.gradient(Hb); gy = -gy; Gs = box(G, 3); ok = (far < .985**2) & (I < 150) & (I > 8); n = W//250-1; fit = np.zeros((n, n, 2), np.float32); wt = np.zeros((n, n), np.float32)
    for j in range(n):  # the Sun of each tile: brightness = fit . slope of the model, both at the scales the model holds
        for i in range(n):
            s = np.s_[j*250:j*250+500, i*250:i*250+500]; m = ok[s]
            if m.sum() < 125000: continue
            a = np.stack([gx[s][m], gy[s][m]], 1); v = np.linalg.lstsq(a.T @ a, a.T @ Gs[s][m], rcond=None)[0]
            if np.corrcoef(a @ v, Gs[s][m])[0, 1] > .6: fit[j, i] = v; wt[j, i] = 1
    del Hb, Gs, ok
    for _ in range(40):  # tiles without a fit take their neighbours'
        pv = np.pad(fit*wt[..., None], ((1, 1), (1, 1), (0, 0))); pw = np.pad(wt, 1); sv = pv[:-2, 1:-1]+pv[2:, 1:-1]+pv[1:-1, :-2]+pv[1:-1, 2:]; sw = pw[:-2, 1:-1]+pw[2:, 1:-1]+pw[1:-1, :-2]+pw[1:-1, 2:]; e = (wt == 0) & (sw > 0); fit[e] = sv[e]/sw[e][:, None]; wt[e] = 1e-3
    print("mosaic Sun fitted in", int((wt == 1).sum()), "tiles of", n*n, flush=True); gi = np.clip((np.arange(W)-250)/250, 0, n-1.001); i0 = gi.astype(int); f = (gi-i0).astype(np.float32); wide = lambda v: (lambda r: r[i0]*(1-f[:, None])+r[i0+1]*f[:, None])(v[:, i0]*(1-f)+v[:, i0+1]*f)
    salt = box((I > 150).astype(np.float32), 4) > .02; disc = far < .992**2; G[salt] = 0; G *= disc; gy, gx = np.gradient(box(H, 2)); alb = np.clip(box((G-wide(fit[..., 0])*gx+wide(fit[..., 1])*gy)*disc, 8), -.2, .6); del gx, gy; G = (G-alb)*disc; G[salt] = 0; lit = G-box(G, 6)  # the mosaic's own light and shade on everything under 3.5 km
    T = 512; ky = np.fft.fftfreq(T)*2*np.pi; kx = np.fft.rfftfreq(T)*2*np.pi; KX, KY = np.meshgrid(kx, ky); k2 = np.sin(KX)**2+np.sin(KY)**2; short = 1-np.exp(-(np.hypot(KX, KY)/(2*np.pi/30))**2); win = np.outer(np.hanning(T+1)[:T], np.hanning(T+1)[:T]).astype(np.float32); out = np.zeros((W+T, W+T), np.float32); G = np.pad(G, ((256, T), (256, T))); Hp = np.pad(H, ((256, T), (256, T)), mode="edge")
    for j in range(0, W+1, 256):
        for i in range(0, W+1, 256):
            g = G[j:j+T, i:i+T]
            if not g.any(): continue
            a = fit[int(np.clip((j-250)/250+.5, 0, n-1)), int(np.clip((i-250)/250+.5, 0, n-1))]; L = 1j*(a[0]*np.sin(KX)-a[1]*np.sin(KY)); hd = Hp[j:j+T, i:i+T]
            out[j:j+T, i:i+T] += np.fft.irfft2((np.fft.rfft2(g)*np.conj(L)/(np.abs(L)**2+(a @ a)*(.03*k2+(2*np.pi/60)**2)+1e-9)*np.exp(-((a[1]*KX+a[0]*KY)**2/(a @ a))/(2*np.pi/4)**2)-np.fft.rfft2(hd-hd.mean()))*short, s=(T, T)).astype(np.float32)*win
    KEPT.append((I, H, out[256:256+W, 256:256+W]*disc, alb.astype(np.float32), lit)); return KEPT[0]
def cap(N=4096, T=.47):
    """Finer ground for the one face the yard sees. Ceres stands still before the camera there, so this map is projected as seen from the yard (9e6 off, 3.8e6 in radius): its texels are even on screen and nothing stretches towards the limb.
    All of it is measured: the height model for the large forms, and Dawn's low-orbit mosaic (ground()) for everything smaller, down to craters of 300 m, and for the brightness of the ground. Nothing is stamped on. The yard looks down on Kirnis and the Samhain and Uhola chains,
    with Occator high in the view. Past the mosaic's edge, on the night side, the height model stands alone. R, G: slopes as in ceres_normal. B: brightness, .5 is unchanged. A: Occator's salts, 255 is none."""
    A = dtm(); unit = lambda v: v/np.linalg.norm(v); Dg = unit(np.array([.15, -.96, -.24])); ex = unit(np.cross([0, 0, 1.], Dg)); ey = np.cross(Dg, ex); k = 9/3.8; C = Dg*k; M = turned(); flip = np.array([1, -1, 1.]); f32 = lambda v: np.array(v, np.float32)
    u = (np.arange(N, dtype=np.float32)+.5)/N*2-1; d = f32(Dg)+f32(T)*(u[None, :, None]*f32(ex)+u[:, None, None]*f32(ey)); d /= np.linalg.norm(d, axis=-1, keepdims=True); bb = d @ f32(C); disc = bb*bb-np.float32(k*k-1); on = disc > 0; q = d*(bb-np.sqrt(np.maximum(disc, 0)))[..., None]-f32(C); del d, bb, disc
    q /= np.linalg.norm(q, axis=-1, keepdims=True); P = (q*f32(flip)) @ f32(M); del q; Q = P*np.float32(KM)
    lon = np.arctan2(P[..., 1], P[..., 0]); x = (lon % np.float32(2*np.pi))*np.float32(21600/(2*np.pi))-.5; y = np.clip((.5-np.arcsin(np.clip(P[..., 2], -1, 1))/np.float32(np.pi))*10800-.5, 0, 10798.999); H = np.zeros((N, N), np.float32)
    for a0 in range(0, N, 256):
        xx, yy = x[a0:a0+256].astype(np.float64), y[a0:a0+256].astype(np.float64); x0 = np.floor(xx).astype(int); y0 = yy.astype(int); fx = xx-x0; fy = yy-y0; x0 %= 21600; x1 = (x0+1) % 21600; H[a0:a0+256] = ((A[y0, x0]*(1-fx)+A[y0, x1]*fx)*(1-fy)+(A[y0+1, x0]*(1-fx)+A[y0+1, x1]*fx)*fy)/1000
    del x, y; H = box(H, 3); I, Hm, fine, alb, lit = ground(); del fine; W = len(I); Cm = spot(20, 239); E = np.array([-np.sin(np.radians(239)), np.cos(np.radians(239)), 0]); B = f32(np.stack([E, np.cross(Cm, E), Cm], 1) @ ROLL); V = P @ B  # each point of the cap in the mosaic's frame
    at = lambda m: bil(m, W/2*(1+V[..., 0])-.5, np.clip(W/2*(1-V[..., 1])-.5, 0, W-1.001)); seen = ss(V[..., 2], .22, .42); H = H*(1-seen)+at(Hm)*seen; del Hm
    # Small craters, under 3.5 km, are not raised here but shown as Dawn photographed them, light and shade and all. The yard's Sun stands almost square to the mosaic's, and heights taken from shading are blind in just that direction: raised, they came out as a weave of streaks.
    # So on this face the large forms are lit by the yard's Sun and the small craters by Dawn's, which came from the east. The film's Ceres, lit from elsewhere, has them raised (finer)
    tint = 1+(np.float32(.9)*at(alb)+np.float32(.8)*at(lit))*seen; del alb, lit
    # Occator's salts, from the same mosaic: the bright heart and the fainter group east of it, soft and patchy at the edges
    occ = OCCATOR; away = np.degrees(np.arccos(np.clip(P @ f32(occ), -1, 1))); o = I.reshape(3250, 2, 3250, 2).mean((1, 3)); del I; rng = np.random.default_rng(7)
    bright = np.clip((o-122)/110, 0, 1).astype(np.float32); iy, ix = np.mgrid[0:3250, 0:3250]; px, py = (ix+.5)/1625-1, 1-(iy+.5)/1625; cx, cy = (occ @ B)[:2]; far = np.hypot(px-cx, py-cy)*KM  # km from the middle of the crater, as the mosaic sees it
    w = np.where(far < 22, bright, 0)**2; w[far > 10] = 0; hx, hy = (w*px).sum()/w.sum(), (w*py).sum()/w.sum(); heart = np.hypot(px-hx, py-hy)*KM; soft = .65*box(bright, 2)+.55*box(bright, 9); gain = np.where(far < 30, (.42+.58*(1-ss(heart, 6, 12)))*(1-ss(far, 24, 30)), 0); salt = np.clip(soft*gain+.55*np.exp(-(heart/2.6)**2)+.10*np.exp(-(heart/8)**2), 0, 1).astype(np.float32); del iy, ix, px, py, w, soft, gain, heart, far, bright
    sa = bil(salt, 1625*(1+V[..., 0])-.5, np.clip(1625*(1-V[..., 1])-.5, 0, 3248.999))*(away < 8); sa *= .72+.56*vnoise(N, 700, rng); sa = np.clip(sa, 0, 1); del V
    hp3 = B.astype(np.float64) @ np.array([hx, hy, np.sqrt(max(1-hx*hx-hy*hy, 0))]); r = np.linalg.norm(Q-f32(hp3*KM), axis=-1); H += -.30*np.clip(1-((r/5.5)**2)**2, 0, 1)+.45*np.clip(1-(r/2.4)**2, 0, 1)**1.5  # the pit under the heart, and the dome that stands in it: the salts blind the shading there
    print("salt heart", np.degrees(np.arcsin(hp3[2])), np.degrees(np.arctan2(hp3[1], hp3[0])) % 360, flush=True); del r, P
    lon_ = lon; del lon
    out = np.zeros((N, N, 4), np.float32)
    Pu = np.gradient(Q, axis=1); Pv = np.gradient(Q, axis=0); hu = np.gradient(H, axis=1); hv = np.gradient(H, axis=0); a = (Pu*Pu).sum(-1); b_ = (Pu*Pv).sum(-1); dd = (Pv*Pv).sum(-1); det = np.maximum(a*dd-b_*b_, 1e-12)
    G = Pu*((dd*hu-b_*hv)/det)[..., None]+Pv*((a*hv-b_*hu)/det)[..., None]; del Pu, Pv, hu, hv, a, b_, dd, det, H
    east = np.stack([-np.sin(lon_), np.cos(lon_), 0*lon_], -1); Pn = Q/np.float32(KM); north = np.cross(Pn, east); ge = -(G*east).sum(-1); gn = -(G*north).sum(-1); del G, east, north, Pn, Q
    m = np.maximum(np.sqrt(ge*ge+gn*gn), 1e-6); k_ = np.where(m > .4, .4+.22*np.tanh((m-.4)/.22), m)/m; ge *= k_; gn *= k_; del m, k_  # ground does not stand steeper than its own rubble lies: crater on crater wall would else add up to black pits
    l = np.sqrt(ge*ge+gn*gn+1); out[..., 0] = np.where(on, ge/l, 0)*127.5+127.5; out[..., 1] = np.where(on, gn/l, 0)*127.5+127.5; out[..., 2] = np.where(on, np.clip(.5+(tint-1)/.8, 0, 1), .5)*255; out[..., 3] = 255-240*sa; png(os.environ.get("CAPOUT", "ceres_cap.png"), out)
def ellipsoid(w, h): la = grid(w, h)[1]; return ((1/np.sqrt((np.cos(la)/482.1)**2+(np.sin(la)/445.9)**2)-KM)*1000).astype(np.float32)[:, None]
def smooth(w, h): E = ellipsoid(w, h); return E+.35*box(heights(w, h)-E, 2)
def mesh(w=896, h=448):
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
