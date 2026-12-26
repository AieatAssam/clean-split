"""Bakes the opening film's own surface maps with numpy: a folded, tensioned sail, wind-rippled sand, lunar dust.  python3 tools/make_film_maps.py"""
import pathlib, struct, zlib, numpy as np
OUT = pathlib.Path(__file__).resolve().parents[1]/"assets/game/film"; rng = np.random.default_rng(2061)
def png(name, a):
    a = np.clip(a*255+.5, 0, 255).astype(np.uint8); h, w, c = a.shape; raw = np.concatenate([np.zeros((h, 1), np.uint8), a.reshape(h, -1)], 1).tobytes(); k = lambda t, d: struct.pack(">I", len(d))+t+d+struct.pack(">I", zlib.crc32(t+d))
    (OUT/f"{name}.png").write_bytes(b"\x89PNG\r\n\x1a\n"+k(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))+k(b"IDAT", zlib.compress(raw, 6))+k(b"IEND", b"")); print(name, a.shape)
def normal(sx, sy): n = np.stack([-sx, -sy, np.ones_like(sx)], -1); return n/np.linalg.norm(n, axis=-1, keepdims=True)*.5+.5
def band(n, lo, hi, tilt=1.):  # noise that tiles, with features between lo and hi cycles across the map
    f = np.hypot(*np.meshgrid(np.fft.fftfreq(n, 1/n), np.fft.rfftfreq(n, 1/n), indexing="ij")); w = np.where(f > 0, 1/np.maximum(f, 1)**tilt, 0)*np.exp(-(lo/np.maximum(f, .01))**4)*np.exp(-(f/hi)**2); x = np.fft.irfft2(np.fft.rfft2(rng.normal(size=(n, n)))*w, (n, n)); return x/x.std()
def slopes(h, metres): n = len(h); d = metres/n; return (np.roll(h, -1, 1)-np.roll(h, 1, 1))/(2*d), (np.roll(h, -1, 0)-np.roll(h, 1, 0))/(2*d)
# ---- the sail: 104 m across the map. Each folded panel leans its own way, tension pulls creases out of the corners
n = 4096; W = 104.; g = (np.arange(n)+.5)/n*W-W/2; X, Y = np.meshgrid(g, g); P = 5.2; warp = band(n, 1, 6)*.05
i, j = np.floor((X+W/2+warp)/P).astype(int), np.floor((Y+W/2+warp)/P).astype(int); tx, ty = rng.normal(0, .004, (24, 24)), rng.normal(0, .004, (24, 24)); sx, sy = (tx[j, i]+.007*np.cos(np.pi*((X+W/2+warp) % P)/P)).astype(np.float32), (ty[j, i]+.007*np.cos(np.pi*((Y+W/2+warp) % P)/P)).astype(np.float32)  # each panel between two folds pillows a little; none lies as a flat tile of its own tone
u, v = (X+W/2+warp) % P, (Y+W/2+warp) % P; eu, ev = np.minimum(u, P-u), np.minimum(v, P-v); sx += np.where(u < P/2, 1, -1)*np.exp(-eu/.10)*.10; sy += np.where(v < P/2, 1, -1)*np.exp(-ev/.10)*.10
wr = np.zeros((n, n), np.float32)
for k in range(7):  # six corners and the hub
    a = k*np.pi/3+np.pi/6; cx, cy = (np.cos(a)*49, np.sin(a)*49) if k < 6 else (0, 0); dx, dy = X-cx, Y-cy; r = np.hypot(dx, dy)+.4; th = np.arctan2(dy, dx); s = np.zeros_like(r)
    for m in range(9): f = rng.integers(14, 90); s += np.sin(th*f+rng.random()*6.3+.35*np.sin(r/rng.uniform(4, 11)+rng.random()*6))*rng.uniform(.4, 1)
    s = np.sign(s)*np.abs(s/3)**1.5; e = np.exp(-r/(17 if k < 6 else 7))*(.20 if k < 6 else .16)*np.clip(r/1.5, 0, 1); s = np.clip(s, -2, 2)*e; sx += -dy/r*s; sy += dx/r*s; wr += np.abs(s)*4
cr = band(n, 18, 260, 1.7); cr = np.abs(cr); cx, cy = slopes(cr, W); amt = .5+.5*np.clip(band(n, 2, 9)*.5+.4, 0, 1); q = np.percentile(np.hypot(cx, cy), 90); sx += np.clip(cx/q, -2, 2)*.030*amt; sy += np.clip(cy/q, -2, 2)*.030*amt
png("sail_normal", normal(sx, sy)); tape = np.clip(1-np.minimum(eu, ev)/.045, 0, 1); png("sail_mask", np.stack([tape, np.clip(wr+amt*.35, 0, 1), np.clip(.5+band(n, 6, 90, 1.)*.16, 0, 1)], -1))
# ---- sand: 6 m tile. Uneven ripples that fork and fade, scuffs, grit
n = 2048; W = 6.; g = (np.arange(n)+.5)/n; X, Y = np.meshgrid(g, g); ph = band(n, 1, 7, 1.6)*1.5; rip = (X*42+Y*6+ph)%1; saw = np.where(rip < .68, rip/.68, (1-rip)/.32); fade = np.clip(band(n, 1, 5, 1.2)*.45+.55, 0, 1); h = saw*.0085*fade+band(n, 3, 30, 1.6)*.006+band(n, 60, 700, .9)*.0011
png("sand_normal", normal(*[np.clip(s, -1.2, 1.2) for s in slopes(h, W)])); png("sand_mask", np.stack([np.clip(.5+band(n, 2, 40, 1.)*.16+(saw-.5)*.16*fade, 0, 1), np.clip(.5+band(n, 200, 900, .2)*.2, 0, 1), fade], -1))
# ---- lunar dust: 4 m tile. Clods, pinholes, tiny craters, no ripples because there is no wind
W = 4.; h = band(n, 3, 40, 1.5)*.008+np.maximum(0, band(n, 25, 160, 1.1))*.0045+band(n, 90, 800, .7)*.0014
for _ in range(420):
    R = .012*(9)**(rng.random()**2.4); c = rng.random(2)*W; m = int(R*2.4/W*n)+1; a, b = (c/W*n).astype(int); yy, xx = np.mgrid[-m:m+1, -m:m+1]; d = np.hypot(yy, xx)*W/n/R; h[np.ix_((a+np.arange(-m, m+1)) % n, (b+np.arange(-m, m+1)) % n)] += R*.17*np.where(d < 1, d*d*1.3-1, .3*np.exp(-((d-1)/.35)**2))*rng.uniform(.3, 1)
png("dust_normal", normal(*[np.clip(s, -1.4, 1.4) for s in slopes(h, W)])); png("dust_mask", np.stack([np.clip(.5+band(n, 2, 60, 1.)*.14, 0, 1), np.clip(.5+band(n, 100, 900, .3)*.2, 0, 1), np.clip(.5+h/.03, 0, 1)], -1))
def city():  # the crater city from orbit. Red: light. Green: how late that district is connected, so the map fills in as the player supplies it
    n = 2048; r = np.random.default_rng(5); L = np.zeros((n, n)); Y, X = np.mgrid[0:n, 0:n]; x, y = (X/n-.5)*2, (Y/n-.5)*2; rad = np.hypot(x, y); order = np.clip(rad*1.5+(tile_noise(n, 10, 3)-.5)*.35, 0, 1) if "tile_noise" in globals() else np.clip(rad*1.5, 0, 1)
    def dot(a, b, v):
        i, j = int((b*.5+.5)*n), int((a*.5+.5)*n)
        if 1 < i < n-2 and 1 < j < n-2: L[i, j] += v; L[i+1, j] += v*.35; L[i-1, j] += v*.35; L[i, j+1] += v*.35; L[i, j-1] += v*.35
    def road(p, q, m, v):
        bend = r.normal(0, .06, 2)
        for t in np.linspace(0, 1, m): w = t*(1-t)*4; dot(p[0]+(q[0]-p[0])*t+bend[0]*w+r.normal(0, .0012), p[1]+(q[1]-p[1])*t+bend[1]*w+r.normal(0, .0012), v*r.uniform(.2, 1))
    for k in range(300):  # districts: each a small patch of streets laid out its own way, crowded in the middle and thinning out along the crater floor
        d = .008+.17*r.random()**.8*(1+.5*(k % 5 == 0)); a = r.choice([.4, 1.5, 2.3, 3.6, 4.4, 5.5])+r.normal(0, .42) if d > .05 else r.uniform(0, 6.283); cx, cy = np.cos(a)*d, np.sin(a)*d; th = r.uniform(0, 1.571); w, h = r.uniform(.004, .013, 2); st = r.uniform(.0021, .0034); lit = r.uniform(.12, .75)*np.exp(-(d/.13)**2)
        for u in np.arange(-w, w, st):
            for v in np.arange(-h, h, st*.6):
                if r.random() < .55: dot(cx+u*np.cos(th)-v*np.sin(th)+r.normal(0, .0003), cy+u*np.sin(th)+v*np.cos(th)+r.normal(0, .0003), lit*r.uniform(.1, .9))
    for _ in range(1500): d = abs(r.normal(0, .10)); a = r.uniform(0, 6.283); dot(np.cos(a)*d, np.sin(a)*d, r.uniform(.05, .4))
    towns = [(np.cos(a)*d, np.sin(a)*d) for a, d in zip(r.uniform(0, 6.283, 17), r.uniform(.28, .86, 17))]
    for k, t in enumerate(towns):
        near = min([(0, 0)]+towns[:k], key=lambda q: np.hypot(q[0]-t[0], q[1]-t[1])); road(near, t, int(np.hypot(near[0]-t[0], near[1]-t[1])*420), .5); s = r.uniform(.008, .026)
        for _ in range(int(s*16000)): dot(t[0]+r.normal(0, s), t[1]+r.normal(0, s), r.uniform(.1, .8))
    f = np.fft.rfft2(L); fy, fx = np.fft.fftfreq(n)[:, None], np.fft.rfftfreq(n)[None]; blur = lambda s: np.fft.irfft2(f*np.exp(-2*(np.pi*s)**2*(fx*fx+fy*fy)), s=(n, n)); g = np.clip(L*.8+blur(1.4)*2.2+blur(9)*1.7, 0, None)*np.clip((.97-rad)/.08, 0, 1); return np.stack([np.clip(g/(1+g*.35), 0, 1), order, np.zeros_like(g)], -1)
import subprocess as _s
_a = (city()*255).astype(np.uint8); _s.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "2048x2048", "-i", "-", str(__import__("pathlib").Path(__file__).resolve().parent.parent/"assets/game/play/city_lights.png")], input=_a.tobytes(), check=True)
