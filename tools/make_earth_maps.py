"""Turns NASA's Blue Marble into the maps the Earth uses.  python3 tools/make_earth_maps.py [land] [sky] [lights] [puff]   (no word: all four)
earth_land.png    RGB: the ground, with the painted sea floor taken out.  A: 255 land, 0 water, and the shallows fading between 0 and 110
earth_sky.png     grey: how thick the cloud is, square root stored. NASA's weather gives the shapes down to 20 km; below that the cloud is broken up the way
                  cloud breaks: more where it is thin, drawn out along the bands of the weather itself, in cells over open sea, and nothing at all in clear air
earth_puff.png    grey: a tile of cloud grain, four times finer than the weather map, for when the camera is close. It repeats every 22.5 degrees and only ever roughens cloud that is already there
earth_lights.png  grey: lights at night, square root stored. Towns from a list of real places, written from memory; the material gives each lamp its colour"""
import pathlib, subprocess, struct, zlib, sys, os, numpy as np
R = pathlib.Path(__file__).resolve().parents[1]; SRC = R/"assets/source/nasa"; OUT = pathlib.Path(os.environ.get("EARTH_OUT", R/"assets/game/film")); W, H = 8192, 4096; DO = sys.argv[1:] or ["land", "sky", "lights", "puff"]
def load(p, w, h, fmt, n): return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-vf", f"scale={w}:{h}:flags=lanczos+accurate_rnd,format={fmt}", "-frames:v", "1", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout, np.uint8).reshape(h, w, n).astype(np.float32)/255
def png(name, a):
    a = np.clip(a*255+.5, 0, 255).astype(np.uint8); h, w, c = a.shape; raw = np.concatenate([np.zeros((h, 1), np.uint8), a.reshape(h, -1)], 1).tobytes(); k = lambda t, d: struct.pack(">I", len(d))+t+d+struct.pack(">I", zlib.crc32(t+d))
    (OUT/f"{name}.png").write_bytes(b"\x89PNG\r\n\x1a\n"+k(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, {1: 0, 3: 2, 4: 6}[c], 0, 0, 0))+k(b"IDAT", zlib.compress(raw, 4))+k(b"IEND", b"")); print(name, a.shape)
def blur(a, s, sx=None):  # gaussian, wraps east-west, edge-repeat north-south; sx: per-row sigma in x (for the sphere)
    H, W = a.shape; n = int(s*3)+1; p = np.pad(a, ((n, n), (0, 0)), "edge"); f = np.fft.rfft(p, axis=1); fx = np.fft.rfftfreq(W).astype(np.float32)
    sr = np.full(p.shape[0], s, np.float32) if sx is None else np.pad(sx.astype(np.float32), (n, n), "edge")
    f *= np.exp(-2*(np.pi*fx[None, :]*sr[:, None])**2); p = np.fft.irfft(f, W, axis=1).astype(np.float32); del f
    f = np.fft.rfft(p, axis=0); f *= np.exp(-2*(np.pi*np.fft.rfftfreq(p.shape[0])*s)**2).astype(np.float32)[:, None]; return np.fft.irfft(f, p.shape[0], axis=0)[n:-n].astype(np.float32)
step = lambda a, b, x: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a), 0, 1))
def white(shape, seed): return np.random.default_rng(seed).standard_normal(shape, dtype=np.float32)
def band(shape, lo, hi, seed, st=None):  # noise between two wavelengths (pixels), unit variance per row; st: east-west stretch per row
    a = white(shape, seed); sx = None if st is None else st*lo/4; sx2 = None if st is None else st*hi/4
    a = blur(a, lo/4, sx)-blur(a, hi/4, sx2); return a/np.maximum(a.std(axis=1, keepdims=True), 1e-6)
def rank(z): return 1/(1+np.exp(-1.702*z))  # about the normal distribution's share below z
def flow(B, st, s1=3., s2=22., zonal=.25): # which way the weather is drawn out: along the cloud's own bands, east-west where it has none
    g = blur(B, s1, None if st is None else st*s1); gx = (np.roll(g, -1, 1)-np.roll(g, 1, 1))*(1 if st is None else st[:, None]); gy = np.gradient(g, axis=0)*2
    S = lambda a: blur(a, s2, None if st is None else st*s2); jxx, jxy, jyy = S(gx*gx), S(gx*gy), S(gy*gy); del gx, gy
    a2, b2 = jxx-jyy, 2*jxy; coh = np.sqrt(a2*a2+b2*b2)/(jxx+jyy+1e-7); c2 = -a2/(jxx+jyy+1e-7)+zonal*(1-coh); s2_ = -b2/(jxx+jyy+1e-7)  # doubled angle of the streak direction (across the gradient)
    th = .5*np.arctan2(s2_, c2); return np.cos(th).astype(np.float32), np.sin(th).astype(np.float32), coh.astype(np.float32)
def lic(N, dx, dy, L, st=None, rows=512):  # smear N along the flow, L steps each way
    H, W = N.shape; out = np.empty_like(N); Nf = N.ravel(); dxf, dyf = dx.ravel(), dy.ravel()
    for r0 in range(0, H, rows):
        r1 = min(H, r0+rows); y0, x0 = np.mgrid[r0:r1, 0:W].astype(np.float32); acc = N[r0:r1].copy(); wsum = 1.
        for sgn in (1, -1):
            x, y = x0.copy(), y0.copy(); px, py = sgn*dx[r0:r1], sgn*dy[r0:r1]
            for k in range(1, L+1):
                sc = 1 if st is None else st[np.clip(np.rint(y).astype(np.int32), 0, H-1)]
                x += px*sc; y += py; i = np.clip(np.rint(y).astype(np.int32), 0, H-1)*W+np.rint(x).astype(np.int32) % W
                w = .5+.5*np.cos(np.pi*k/(L+1)); acc += Nf[i]*w
                if sgn > 0: wsum += 2*w
                qx, qy = dxf[i], dyf[i]; f = np.sign(qx*px+qy*py); f[f == 0] = 1; px, py = qx*f, qy*f
        out[r0:r1] = acc/wsum
    return out
def cells(shape, size, seed, st=None, rows=512):  # distance to the nearest and second nearest of scattered points, in units of the spacing
    H, W = shape; rng = np.random.default_rng(seed); gy = H//size+2; gx = W//size; P = rng.random((gy, gx, 2), dtype=np.float32); f1 = np.empty(shape, np.float32); f2 = np.empty(shape, np.float32)
    for r0 in range(0, H, rows):
        r1 = min(H, r0+rows); y, x = np.mgrid[r0:r1, 0:W].astype(np.float32); y /= size; x /= (W/gx); cy, cx = np.floor(y).astype(np.int32), np.floor(x).astype(np.int32); a = np.full(y.shape, 9., np.float32); b = a.copy()
        for oy in (-1, 0, 1):
            for ox in (-1, 0, 1):
                jy = np.clip(cy+oy, 0, gy-1); jx = (cx+ox) % gx; d = np.hypot(cx+ox+P[jy, jx, 0]-x, cy+oy+P[jy, jx, 1]-y); b = np.minimum(b, np.maximum(a, d)); a = np.minimum(a, d)
        f1[r0:r1], f2[r0:r1] = a, b
    return f1, f2
if "puff" in DO:
    n = 2048; fq = np.hypot(np.fft.fftfreq(n)[:, None], np.fft.rfftfreq(n)[None, :]); g = lambda s: np.exp(-2*(np.pi*fq*s)**2)
    def tile(lo, hi, seed): a = np.fft.irfft2(np.fft.rfft2(white((n, n), seed))*(g(lo/4)-g(hi/4)), (n, n)).astype(np.float32); return a/a.std()
    bil = lambda a: np.abs(a)*1.25-1  # billows: round tops with sharp creases between
    z = bil(tile(40, 160, 41))*.9+bil(tile(14, 50, 42))*.6+bil(tile(5, 18, 43))*.3+tile(40, 200, 45)*.5; png("earth_puff", np.clip((z-z.mean())/z.std()*.24+.5, 0, 1)[..., None])
if DO == ["puff"]: sys.exit()
lat = 90-(np.arange(H)+.5)/H*180; st = (1/np.maximum(np.cos(np.radians(lat)), .07)).astype(np.float32)  # st: how far a step east is stretched on the map
if "land" in DO:
    c = load(SRC/"world.topo.bathy.200404.3x21600x10800.jpg", W, H, "rgb24", 3); r, g, b = c[..., 0], c[..., 1], c[..., 2]; lum = c @ np.array([.3, .59, .11], np.float32)
    blue = step(1.25, 1.75, (b+.02)/(np.maximum(r, g*.86)+.02)); black = step(.075, .045, lum)*step(.9, 1.15, (b+.012)/(g+.012)); water = np.maximum(blue, black); water[int(H*.93):] = 0
    shelf = step(.22, .55, b)*water; land = 1-water
    # under the water, carry the nearest ground colour outwards so no blue bleeds into the coast
    k = land[..., None]; num, den = c*k, land.copy()
    for s in (2, 6, 20): w = np.maximum(blur(land*(den > .5), s), 1e-4); near = np.stack([blur(num[..., i], s) for i in range(3)], -1)/np.maximum(blur(land, s), 1e-3)[..., None]; hole = np.clip(1-den, 0, 1)[..., None]*(blur(land, s) > .02)[..., None]; c = c*(1-hole)+np.clip(near, 0, 1)*hole; den = np.maximum(den, (blur(land, s) > .02)*1.)
    png("earth_land", np.concatenate([c, np.where(land > .5, .5+land*.5, shelf*.43)[..., None]], -1)); del num, den, near, hole, k, r, g, b, lum, blue, black, water, shelf
else: c = load(OUT/"earth_land.png", W, H, "rgba", 4); land = (c[..., 3] > .5).astype(np.float32)
ice = ((c[..., :3].min(-1) > .72)*land).astype(np.float32); small = lambda a: a.reshape(H//2, 2, W//2, 2).mean((1, 3)); col = np.stack([small(c[..., i]) for i in range(3)], -1); del c  # all the sky and the lights need of the ground
if "sky" in DO:
    B = load(SRC/"cloud_combined_2048.tif", W, H, "gray", 1)[..., 0]; e = 24; r = np.linspace(.5, 0, e, dtype=np.float32)[None, :]; L, Q = B[:, :e].copy(), B[:, -e:][:, ::-1].copy(); B[:, :e] = L*(1-r)+Q*r; B[:, -e:] = (Q*(1-r)+L*r)[:, ::-1]  # the two ends of NASA's map do not quite meet at the date line
    dx, dy, coh = flow(B, st); norm = lambda a: a/np.maximum(a.std(axis=1, keepdims=True), 1e-6)
    f = lic(band((H, W), 10, 60, 2, st), dx, dy, 7, st); del dx, dy; f -= blur(f, 40, st*40); zf = norm(f); del f; reg = rank(band((H, W), 120, 500, 21, st)*1.3); reg2 = step(.45, .8, rank(band((H, W), 60, 260, 22, st)))  # a short drawing-out along the weather, and only in some regions: long smears make ribs no cloud has
    iso = norm(band((H, W), 7, 22, 4, st)*.28+band((H, W), 18, 70, 6, st)*.8+band((H, W), 60, 220, 7, st)*.8); pop = band((H, W), 4, 13, 3, st); pop = np.clip(pop-.3, 0, None)*1.8-.6  # billows with no direction at three sizes; and small separate heaps for warm land
    f1, f2 = cells((H, W), 9, 5); d = f2-f1; del f1, f2; wx, wy = band((H, W), 14, 60, 11)*5.5, band((H, W), 14, 60, 12)*5.5
    for r0 in range(0, H, 512): y, x = np.mgrid[r0:r0+512, 0:W]; d[r0:r0+512] = d[np.clip(np.rint(y+wy[r0:r0+512]).astype(np.int32), 0, H-1), np.rint(x+wx[r0:r0+512]).astype(np.int32) % W]  # near enough: the pads only need to lose their grid
    del wx, wy, x, y; big = rank(band((H, W), 150, 600, 9, st)); keep = 1-.8*blur(ice, 10)*np.maximum(step(-58, -66, lat), step(58, 64, lat)*.8)[:, None]; keep *= (1-step(84, 88, np.abs(lat)))[:, None]; sky = np.empty((H, W), np.float32)
    for r0 in range(0, H, 512):
        q = slice(r0, r0+512); b = np.clip((B[q]-.05)/.85, 0, 1); wf = step(.30, .7, coh[q])*.38*reg[q]; warm = step(40, 28, np.abs(lat[q]))[:, None]*land[q]*step(.75, .3, b)*.42; wc = step(.35, .75, big[q])*(1-land[q])*step(.75, .35, b)*.5*reg2[q]*(step(55, 45, np.abs(lat[q]))*step(14, 24, np.abs(lat[q])))[:, None]
        zc = (step(0, .7, d[q])-.5)*2.2; z = iso[q]*np.sqrt(1-wf*wf)+zf[q]*wf; z = z*np.sqrt(1-wc*wc)+zc*wc; z = z*np.sqrt(1-warm*warm)+pop[q]*warm  # pads of cloud with dark cracks between, where cold air crosses warm sea
        sig = .95*(1-step(.25, .8, b))+.06; t = b**.9*np.exp(sig*z-sig*sig*.5)*1.15; t = np.clip(t-.05, 0, None)/.95  # thin cloud breaks up, thick cloud holds together, clear air is clear
        veil = np.clip(blur(B[q], 6)-.06, 0, 1)**1.0*.7*np.clip(1+.3*iso[q], .3, 2); sky[q] = (1-np.exp(-t*.9)*(1-np.clip(veil, 0, .9)))*keep[q]  # the high thin sheet round every system
    png("earth_sky", np.sqrt(sky)[..., None]); del B, coh, zf, iso, d, big, keep, sky, reg, reg2, pop
# name-free list from memory: lat, lon, people in millions (rough). Enough that the night side follows real coasts, rivers and plains.
CITIES = [
 # East and South-East Asia
 (35.68,139.76,37),(34.69,135.50,19),(35.18,136.91,9),(33.59,130.40,5),(43.06,141.35,2.6),(38.27,140.87,2.2),(34.39,132.46,2),(37.57,126.98,25),(35.18,129.08,7),(35.87,128.60,3.5),(35.16,126.85,1.5),(39.02,125.75,3),
 (39.90,116.40,21),(39.13,117.20,13),(31.23,121.47,27),(32.06,118.80,9),(30.27,120.15,8),(31.30,120.60,7),(23.13,113.26,19),(22.54,114.06,17),(22.32,114.17,7.5),(23.02,113.75,8),(30.57,104.07,16),(29.56,106.55,15),(30.59,114.30,11),(34.27,108.95,9),(34.75,113.63,7),(36.67,117.00,6),(36.07,120.38,6),(38.04,114.51,5),(41.80,123.43,7),(45.75,126.65,5),(43.88,125.32,4),(38.91,121.60,5),(28.23,112.94,5),(26.07,119.30,4),(24.48,118.09,4),(25.04,102.72,5),(26.65,106.63,3.5),(22.82,108.32,4),(37.87,112.55,4),(28.68,115.86,4),(31.82,117.23,5),(36.06,103.83,3),(43.83,87.62,4),(25.03,121.56,7),(22.63,120.30,2.8),(24.15,120.67,2.8),
 (14.60,120.98,14),(10.32,123.89,3),(7.07,125.61,1.8),(21.03,105.85,8),(10.82,106.63,9.5),(16.07,108.22,1.2),(13.75,100.50,11),(18.79,98.98,1),(11.56,104.92,2.2),(16.87,96.20,5.5),(21.97,96.08,1.5),(3.14,101.69,8),(1.35,103.82,6),(5.41,100.33,2),(-6.21,106.85,33),(-6.91,107.61,8.5),(-7.25,112.75,9.5),(-6.99,110.42,3.5),(-7.80,110.36,3),(3.59,98.67,4.5),(-2.99,104.76,1.8),(-5.14,119.43,1.6),(-8.65,115.22,1.2),
 # South Asia
 (28.61,77.21,31),(19.08,72.88,21),(22.57,88.36,15),(12.97,77.59,13),(13.08,80.27,11),(17.39,78.49,10),(23.02,72.57,8),(18.52,73.86,7),(21.17,72.83,7),(26.91,75.79,4),(26.85,80.95,4),(26.45,80.33,3.2),(21.15,79.09,3),(22.72,75.86,3),(23.26,77.41,2.5),(25.60,85.14,2.5),(25.32,82.99,1.7),(30.73,76.78,1.2),(31.63,74.87,1.4),(11.02,76.96,3),(9.93,76.27,3),(8.52,76.94,1.7),(17.69,83.22,2.2),(20.30,85.82,1.2),(26.14,91.74,1.1),(15.36,75.12,1.1),(9.93,78.12,1.7),
 (23.81,90.41,22),(22.36,91.78,5.2),(22.82,89.55,1),(24.86,67.01,16),(31.55,74.34,13),(31.42,73.08,3.5),(33.69,73.04,4.5),(30.20,71.47,2),(34.01,71.58,2.2),(25.40,68.37,1.8),(27.72,85.32,1.5),(6.93,79.85,2.5),(34.53,69.17,4.5),
 # Middle East and Central Asia
 (35.69,51.39,9.5),(36.30,59.61,3.3),(32.65,51.67,2.2),(29.59,52.58,1.7),(38.08,46.29,1.7),(33.31,44.36,7.5),(30.51,47.78,1.4),(36.34,43.13,1.6),(24.71,46.68,7.5),(21.49,39.19,4.7),(21.39,39.86,2),(26.43,50.10,1.3),(25.20,55.27,3.5),(24.45,54.38,1.5),(25.29,51.53,2.4),(29.38,47.98,3.1),(26.23,50.59,.7),(23.59,58.41,1.6),(15.37,44.19,3),(31.95,35.93,2.2),(32.08,34.78,4.2),(31.77,35.21,1),(33.89,35.50,2.4),(33.51,36.29,2.5),(36.20,37.16,2),
 (41.01,28.98,15.5),(39.93,32.86,5.7),(38.42,27.14,3),(40.19,29.06,2),(37.00,35.32,1.8),(36.90,30.70,1.3),(37.07,37.38,1.8),(41.31,69.28,2.6),(43.24,76.89,2),(51.17,71.45,1.2),(40.41,49.87,2.4),(41.72,44.83,1.1),(40.18,44.51,1.1),(37.95,58.38,1),(38.56,68.78,1),(42.87,74.59,1.1),
 # Europe
 (51.51,-0.13,14),(48.86,2.35,11),(52.52,13.40,4.5),(40.42,-3.70,6.7),(41.39,2.17,5.6),(41.90,12.50,4.3),(45.46,9.19,5.5),(40.85,14.27,3.1),(45.07,7.69,1.8),(50.94,6.96,3.5),(51.45,7.01,5.5),(50.11,8.68,2.7),(48.14,11.58,2.6),(53.55,10.00,2.6),(48.78,9.18,2.7),(52.37,4.90,2.5),(51.92,4.48,2.4),(50.85,4.35,2.1),(53.48,-2.24,2.8),(52.49,-1.89,2.6),(53.80,-1.55,1.9),(55.86,-4.25,1.2),(55.95,-3.19,.6),(53.35,-6.26,1.3),(38.72,-9.14,2.9),(41.15,-8.61,1.7),(39.47,-0.38,1.6),(37.39,-5.98,1.3),(43.26,-2.93,1),(45.76,4.84,1.7),(43.30,5.37,1.6),(43.60,1.44,1),(50.63,3.06,1.2),(47.38,8.54,1.4),(48.21,16.37,2),(50.08,14.44,1.4),(47.50,19.04,1.8),(52.23,21.01,1.8),(50.26,19.02,2.2),(50.06,19.94,.8),(44.43,26.10,1.9),(42.70,23.32,1.3),(44.79,20.45,1.4),(45.81,15.98,.8),(37.98,23.73,3.2),(40.64,22.94,1),(55.68,12.57,1.4),(59.33,18.07,1.7),(59.91,10.75,1.1),(60.17,24.94,1.3),(57.71,11.97,.6),
 (55.75,37.62,13),(59.93,30.34,5.4),(50.45,30.52,3),(53.90,27.57,2),(49.99,36.23,1.4),(46.48,30.73,1),(48.46,35.05,1),(48.00,37.80,.9),(56.33,44.00,1.3),(55.79,49.12,1.3),(53.20,50.15,1.2),(56.84,60.61,1.5),(55.16,61.40,1.2),(54.99,73.37,1.2),(55.03,82.92,1.6),(56.01,92.87,1.1),(47.23,39.72,1.1),(48.71,44.51,1),(54.74,55.97,1.1),(58.01,56.25,1),(51.67,39.21,1),(45.04,38.98,.9),(43.12,131.89,.6),(48.48,135.08,.6),(52.29,104.30,.6),(56.95,24.11,.6),(54.69,25.28,.5),
 # Africa
 (30.04,31.24,21),(31.20,29.92,5.3),(30.79,31.00,2),(31.04,31.38,1.5),(27.18,31.19,1),(25.69,32.64,.6),(24.09,32.90,.5),(26.56,31.70,.6),(28.10,30.75,.8),(29.07,31.10,.7),(30.59,32.27,.8),(31.26,32.30,.7),
 (36.75,3.06,3.5),(35.70,-0.63,1.5),(36.37,6.61,1),(36.81,10.18,2.4),(34.74,10.76,.7),(32.89,13.19,1.2),(32.12,20.07,.8),(33.57,-7.59,3.8),(34.02,-6.84,1.9),(34.03,-5.00,1.2),(31.63,-8.00,1),(35.76,-5.83,1.1),(30.42,-9.60,.9),
 (6.52,3.38,15),(7.38,3.95,3.6),(12.00,8.52,4),(9.06,7.49,3.5),(4.82,7.03,3),(6.34,5.63,1.7),(10.52,7.44,1.1),(11.85,13.16,.8),(5.56,-0.20,4.5),(6.69,-1.62,3.3),(5.36,-4.01,5.3),(6.13,1.22,1.8),(6.37,2.43,1.5),(12.37,-1.52,2.8),(12.64,-8.00,2.7),(13.51,2.11,1.3),(14.72,-17.47,3.2),(9.51,-13.71,1.9),(6.30,-10.80,1.5),(8.48,-13.23,1.2),(4.05,9.70,3.7),(3.87,11.52,4),(0.39,9.45,.8),(12.11,15.04,1.4),
 (15.50,32.56,6),(9.02,38.75,5),(-1.29,36.82,4.7),(-4.04,39.67,1.3),(0.35,32.58,3.5),(-1.95,30.06,1.2),(-3.38,29.36,1),(-6.79,39.21,7),(2.05,45.32,2.4),(11.59,43.15,.6),(15.32,38.93,.9),
 (-4.44,15.27,15),(-4.27,15.28,2.4),(-11.66,27.48,2.5),(-6.14,23.59,2.6),(-8.84,13.23,8.5),(-12.58,13.41,.8),(-15.39,28.32,2.9),(-12.97,28.64,.8),(-17.83,31.05,1.5),(-20.15,28.58,.7),(-25.97,32.57,1.8),(-13.96,33.79,1.1),(-18.88,47.51,3.4),
 (-26.20,28.05,10),(-25.75,28.19,2.7),(-33.92,18.42,4.7),(-29.86,31.02,3.2),(-33.96,25.60,1.2),(-29.12,26.21,.6),(-22.56,17.08,.4),(-24.65,25.91,.3),
 # North America
 (40.71,-74.01,20),(34.05,-118.24,13),(41.88,-87.63,9.5),(29.76,-95.37,7),(32.78,-96.80,7.6),(38.91,-77.04,6.3),(39.95,-75.17,6.2),(25.76,-80.19,6.1),(33.75,-84.39,6),(42.36,-71.06,4.9),(33.45,-112.07,4.9),(37.77,-122.42,4.7),(37.34,-121.89,2),(42.33,-83.05,4.3),(47.61,-122.33,4),(44.98,-93.27,3.7),(32.72,-117.16,3.3),(27.95,-82.46,3.2),(39.74,-104.99,3),(38.63,-90.20,2.8),(39.29,-76.61,2.8),(35.23,-80.84,2.7),(28.54,-81.38,2.7),(29.42,-98.49,2.6),(45.52,-122.68,2.5),(38.58,-121.49,2.4),(40.44,-80.00,2.3),(30.27,-97.74,2.3),(36.17,-115.14,2.3),(39.10,-84.51,2.2),(39.10,-94.58,2.2),(39.96,-83.00,2.1),(39.77,-86.16,2.1),(41.50,-81.69,2),(36.16,-86.78,2),(36.85,-76.29,1.8),(41.82,-71.41,1.6),(30.33,-81.66,1.6),(43.04,-87.91,1.6),(35.78,-78.64,1.4),(35.47,-97.52,1.4),(35.15,-90.05,1.3),(38.25,-85.76,1.3),(37.54,-77.44,1.3),(29.95,-90.07,1.3),(40.76,-111.89,1.3),(42.89,-78.88,1.1),(33.52,-86.80,1.1),(35.08,-106.65,.9),(32.22,-110.97,1),(36.15,-95.99,1),(41.26,-95.94,1),(31.76,-106.49,2.7),(21.31,-157.86,1),(61.22,-149.90,.3),
 (43.65,-79.38,6.4),(45.50,-73.57,4.3),(49.28,-123.12,2.6),(51.05,-114.07,1.5),(53.55,-113.49,1.4),(45.42,-75.70,1.4),(49.90,-97.14,.8),(46.81,-71.21,.8),
 (19.43,-99.13,22),(20.67,-103.35,5.3),(25.69,-100.32,5.3),(19.04,-98.21,3.2),(19.29,-99.66,2.4),(32.51,-117.04,2.2),(21.12,-101.68,1.9),(20.59,-100.39,1.5),(22.15,-100.98,1.2),(20.97,-89.62,1.3),(25.54,-103.42,1.4),(28.63,-106.07,1),(19.18,-96.14,.9),(21.16,-86.85,.9),(24.81,-107.39,.9),(29.07,-110.96,.9),(16.75,-93.12,.8),(17.07,-96.72,.7),
 (14.63,-90.51,3),(13.69,-89.19,1.1),(14.08,-87.21,1.4),(12.11,-86.24,1.1),(9.93,-84.08,1.4),(8.98,-79.52,1.9),(23.11,-82.37,2.1),(18.47,-69.90,3.3),(18.54,-72.34,2.8),(18.47,-66.11,2),(18.00,-76.79,1.2),
 # South America
 (-23.55,-46.63,22),(-22.91,-43.17,13),(-19.92,-43.94,6),(-15.79,-47.88,4.7),(-30.03,-51.23,4.1),(-8.05,-34.90,4.1),(-3.73,-38.52,4),(-12.97,-38.50,3.9),(-25.43,-49.27,3.6),(-22.91,-47.06,3.3),(-16.69,-49.26,2.6),(-3.12,-60.02,2.3),(-1.46,-48.50,2.3),(-20.32,-40.34,2),(-23.96,-46.33,1.9),(-27.59,-48.55,1.2),(-5.79,-35.21,1.5),(-9.67,-35.74,1.3),(-2.53,-44.30,1.5),(-5.09,-42.80,1.2),(-7.12,-34.86,1.3),(-21.18,-47.81,1.3),(-23.30,-51.16,1),(-20.44,-54.65,.9),(-15.60,-56.10,.9),
 (-34.60,-58.38,15.5),(-31.42,-64.18,1.6),(-32.95,-60.65,1.5),(-32.89,-68.84,1.2),(-26.81,-65.22,1),(-34.90,-56.16,1.8),(-25.26,-57.58,2.4),(-33.45,-70.67,6.8),(-33.05,-71.62,1),(-36.83,-73.05,1),(-12.05,-77.04,11),(-16.41,-71.54,1.1),(-8.11,-79.03,1),(-16.50,-68.15,1.9),(-17.78,-63.18,1.8),(-17.39,-66.16,1.3),(-0.18,-78.47,2),(-2.19,-79.89,3),(4.71,-74.07,11),(6.24,-75.58,4),(3.45,-76.53,2.8),(10.96,-74.80,2.3),(10.39,-75.51,1.1),(7.12,-73.12,1.3),(10.49,-66.88,2.9),(10.64,-71.61,2.3),(10.16,-68.00,1.9),(10.07,-69.32,1.2),
 # Oceania
 (-33.87,151.21,5.3),(-37.81,144.96,5.1),(-27.47,153.03,2.6),(-31.95,115.86,2.1),(-34.93,138.60,1.4),(-28.00,153.43,.7),(-35.28,149.13,.45),(-32.93,151.78,.5),(-36.85,174.76,1.7),(-41.29,174.78,.4),(-43.53,172.64,.4),(-9.44,147.18,.4)]
# broad settled country: lat, lon, radius in degrees (north-south, east-west), weight
PLAINS = [(26.5,81,3,7,9),(24,89.5,2.5,2,6),(30.5,73,3.5,2.5,5),(11.5,77.5,3,2.5,3.5),(19,76,4,4,3),(22.5,72,2,2,2),(34,115.5,4.5,4,10),(31,120,2,2,5),(23,113.5,1.3,1.6,4),(30.3,105,2,2.5,3),(41,123,3,2.5,2),(36.5,127.6,1.6,1,3),(35.2,137.5,1.2,4,5),(24,120.7,1.6,.5,2.5),(-7.2,110,1,4.5,7),(15.5,120.8,1.5,.8,2),(21,105.9,1.2,1.2,2.5),(10.3,105.8,1,1.2,2),(14.5,100.6,2,1.2,2),(3.5,101.5,2.5,.8,1.2),
 (51,5.5,2.5,4,8),(52.5,-1.5,1.8,1.5,4),(45.3,10,.9,3.5,4),(50.5,19,1.5,3,2),(47,8,1.5,6,2),(41,-4,4,4,1),(41.5,14,3,2.5,1.5),(54,36,5,8,2.5),(49,32,2.5,7,2),(45,25,2,3,1),(40,30,2,5,1.5),(32.3,35.3,1.5,.6,2.5),(34,44.5,2.5,1.5,1.5),(33,52,3,4,1),(40.6,71.5,.9,2,1.6),(25.5,52.5,1.5,3.5,1.5),
 (30.8,31.1,.8,.9,7),(8.5,6,3.5,3.5,5),(11.8,8.3,1.5,2.5,2),(6,-1.5,1.5,3.5,2.5),(9.5,39,3.5,2,2),(0,33.5,2.5,3,2.5),(-2.5,30,1.5,1,1.5),(-26.3,28.3,1.2,1.5,3),(34.5,-6,1.5,2.5,1.5),(36.3,5,.7,5,1.8),(-13,29,1,2,.8),(-29,30.5,1.5,1,.8),
 (40.5,-76.5,3,5.5,9),(41.5,-84,2.5,6,5),(35,-81,3,4,3.5),(28,-81.7,2.2,.9,3),(31.5,-97,2.5,1.5,2.5),(34,-117.7,.7,1.3,4),(37.7,-121.7,1.2,.8,2),(46.5,-122.6,2,.5,1),(44,-79.5,1,2.5,2),(20,-100.5,1.6,4,5),(15,-90.5,1.3,2.5,1.2),(19,-71,.8,2.5,1),
 (-22.8,-46,2,4,6),(-28,-50.5,3,2,1.5),(-9,-36,3,1.5,1.5),(-34.3,-59,1.5,2,2),(-33.6,-70.9,1.5,.4,1.5),(5,-75,3,1.2,2),(10.3,-68,.6,3,1.5),(-11,-76.5,3,.6,.8),(-35,147,3,4,.6)]
# the Nile, upstream: the brightest thread on the night side of Africa
NILE = [(31.2,31.0),(30.05,31.24),(29.3,31.2),(28.1,30.75),(27.2,31.1),(26.2,32.0),(26.15,32.7),(25.7,32.65),(24.1,32.9)]
if "lights" in DO:
    rng = np.random.default_rng(7); h2, w2 = H//2, W//2; la2 = 90-(np.arange(h2)+.5)/h2*180; lo2 = (np.arange(w2)+.5)/w2*360-180
    lm = small(land); sand = step(.42, .6, col.min(-1))+step(.02, .07, col[..., 0]-col[..., 1])*step(.22, .38, col[..., 0]); live = lm*(1-np.clip(sand, 0, 1)*.93)*step(66, 58, np.abs(la2))[:, None]
    D = np.zeros((h2, w2), np.float32)
    def blob(la, lo, ry, rx, wgt):  # one settled patch
        y0, y1 = np.searchsorted(-la2, -(la+3*ry)), np.searchsorted(-la2, -(la-3*ry)); xs = np.arange(int((lo-3*rx+180)/360*w2), int((lo+3*rx+180)/360*w2)+1); D[y0:y1, xs % w2] += wgt*np.exp(-.5*(((la2[y0:y1, None]-la)/ry)**2+((((xs+.5)/w2*360-180)[None, :]-lo)/rx)**2))
    for la, lo, p in CITIES: s = .16+.10*np.sqrt(p); blob(la, lo, s, s/max(np.cos(np.radians(la)), .3), .5*p**.3)
    for la, lo, ry, rx, wgt in PLAINS: blob(la, lo, ry, rx/max(np.cos(np.radians(la)), .3)**.5, .3*wgt**.5)
    for (a0, o0), (a1, o1) in zip(NILE, NILE[1:]):
        for t in np.linspace(0, 1, 8): blob(a0+(a1-a0)*t, o0+(o1-o0)*t, .09, .10, .55)
    coast = blur(lm, 3); D *= live*(1+1.2*step(.25, .6, coast)*step(.95, .7, coast)); D += live*step(.0, .05, col[..., 1]-col[..., 0])*step(.10, .2, col[..., 1])*.02*step(60, 45, np.abs(la2))[:, None]; D *= np.exp(1.15*band((h2, w2), 4, 40, 22)+.9*band((h2, w2), 30, 200, 23))  # people gather: valleys, crossings, coasts, with dark country between  # a little everywhere that is farmed
    P = [[], [], []]  # points: row, column, brightness
    def add(y, x, v): P[0].append(y); P[1].append(x); P[2].append(v)
    # villages and towns: many, mostly faint, where the settled country is
    pdf = (D**1.15).astype(np.float64).ravel(); cdf = np.cumsum(pdf); n = 700000; i = np.searchsorted(cdf, rng.random(n)*cdf[-1]); y, x = (i//w2)*2+rng.random(n)*2, (i % w2)*2+rng.random(n)*2; v = .04*(1-rng.random(n))**-.75; add(y, x, np.minimum(v, 1.2))
    # cities: a few hundred to a few thousand lamps each, thick in the middle, along a handful of arms
    for la, lo, p in CITIES:
        n = int(260*p**.9)+40; r0 = (.035+.03*np.sqrt(p))*H/180; arms = rng.random(rng.integers(3, 7))*2*np.pi; a = np.where(rng.random(n) < .55, rng.choice(arms, n)+rng.normal(0, .16, n), rng.random(n)*2*np.pi); r = rng.exponential(r0, n)*np.where(rng.random(n) < .3, 2.2, 1)
        y, x = (90-la)/180*H+r*np.sin(a), (lo+180)/360*W+r*np.cos(a)/max(np.cos(np.radians(la)), .3); core = np.exp(-r/r0); add(y, x, .10*(1-rng.random(n))**-.7*(.5+1.5*core))
    # roads: from each city to its nearest few, lit thinly, with a village here and there
    C = np.array(CITIES); cl, co = np.radians(C[:, 0]), np.radians(C[:, 1]); X = np.stack([np.cos(cl)*np.cos(co), np.cos(cl)*np.sin(co), np.sin(cl)], -1); G = X @ X.T
    for i in range(len(C)):
        for j in np.argsort(-G[i])[1:4]:
            if j < i and i in np.argsort(-G[j])[1:4] or G[i, j] < np.cos(900/6371): continue
            m = int(np.arccos(min(G[i, j], 1))*H/np.pi*2.2)+2; t = np.linspace(0, 1, m); bend = np.cumsum(rng.normal(0, 1, m)); bend -= t*bend[-1]; bend = blur(bend[None, :].astype(np.float32), 3)[0]/np.sqrt(m)*.06  # wanders like a road, by about a twentieth of its length
            q = X[i]*(1-t[:, None])+X[j]*t[:, None]+np.cross(X[i], X[j])*bend[:, None]; q /= np.linalg.norm(q, axis=1, keepdims=True); y, x = (.5-np.arcsin(q[:, 2])/np.pi)*H, (np.arctan2(q[:, 1], q[:, 0])/(2*np.pi)+.5)*W
            lit = (blur(rng.standard_normal((1, m)).astype(np.float32), 12)[0]*4+.25-m/900 > 0)*(.4+rng.random(m)); add(y, x, .03*lit*min(1, (C[i, 2]*C[j, 2])**.25/2))
    y, x, v = (np.concatenate(k) for k in P); yi, xi = np.rint(y).astype(np.int64), np.rint(x).astype(np.int64) % W; ok = (yi >= 0) & (yi < H); yi, xi, v = yi[ok], xi[ok], v[ok]
    v = v*(land[yi, xi] > .5); I = np.zeros(H*W, np.float32); np.add.at(I, yi*W+xi, v); I = I.reshape(H, W); I = I*.6+blur(I, .7, st*.7)*.55+blur(I, 3, st*3)*.10  # the lens and the air spread each lamp a little
    png("earth_lights", np.sqrt(np.clip(I, 0, 1))[..., None])
