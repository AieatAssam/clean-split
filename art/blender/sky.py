"""Star map, from numbers (numpy only). python3 art/blender/sky.py"""
import numpy as np, zlib, struct, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent)); sys.dont_write_bytecode = True; import nz
OUT = pathlib.Path(__file__).resolve().parents[2]/"assets/game/play"; rng = np.random.default_rng(11)
def png(f, a):
    a = np.clip(a, 0, 255).astype(np.uint8); h, w = a.shape[:2]; c = 1 if a.ndim == 2 else a.shape[2]; raw = np.concatenate([np.zeros((h, 1), np.uint8), a.reshape(h, -1)], 1).tobytes(); k = lambda t, d: struct.pack(">I", len(d))+t+d+struct.pack(">I", zlib.crc32(t+d))
    (OUT/f).write_bytes(b"\x89PNG\r\n\x1a\n"+k(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, {1: 0, 3: 2}[c], 0, 0, 0))+k(b"IDAT", zlib.compress(raw, 6))+k(b"IEND", b""))
def sphere(w, h): la = (0.5-(np.arange(h)+.5)/h)*np.pi; lo = ((np.arange(w)+.5)/w)*2*np.pi; lo, la = np.meshgrid(lo, la); return np.stack([np.cos(la)*np.cos(lo), np.cos(la)*np.sin(lo), np.sin(la)], -1).reshape(-1, 3).astype(np.float32)
def stars(w=8192, h=4096):
    pole = np.array([.45, -.3, .84]); pole /= np.linalg.norm(pole); lw, lh = w//8, h//8; p = sphere(lw, lh); b = p @ pole; dust = nz.fbm(p, 3, 6, seed=4)
    band = np.exp(-(b/.16)**2)*(.6+.5*nz.fbm(p, 2.2, 5, seed=9)); lane = np.exp(-((b-.02*dust)/.045)**2)*np.clip(.6+dust, 0, 1); g = np.clip(band*(1-.75*lane), 0, None).reshape(lh, lw)
    im = np.repeat(np.repeat(g, 8, 0), 8, 1)[..., None]*np.array([9.5, 9.0, 8.4])*.8; im += rng.random(im.shape)-.5  # dither, or 8 bits will band
    n = 26000; d = rng.normal(size=(n*3, 3)); d /= np.linalg.norm(d, axis=1)[:, None]; keep = rng.random(n*3) < .22+.78*np.exp(-((d @ pole)/.2)**2); d = d[keep][:n]; m = (rng.random(len(d))+1e-4)**(-1/1.25); f = np.clip(m*7, 0, 900); t = rng.random(len(d))
    col = np.where(t[:, None] < .55, [1, .97, .92], np.where(t[:, None] < .85, [.90, .95, 1], [1, .86, .70])); la = np.arcsin(d[:, 2]); x = (np.arctan2(d[:, 1], d[:, 0]) % (2*np.pi))/(2*np.pi)*w; y = (.5-la/np.pi)*h; st = 1/np.maximum(np.cos(la), .08)
    for i in range(len(d)):
        r = 2 if f[i] > 60 else 1; rx = int(min(24, np.ceil(r*st[i]))); X = np.arange(int(x[i])-rx, int(x[i])+rx+1); Y = np.arange(max(0, int(y[i])-r), min(h, int(y[i])+r+1)); g = np.exp(-(((X+.5-x[i])/st[i])**2+((Y+.5-y[i])**2)[:, None])/(.55 if r == 1 else .8)); im[Y[:, None], X % w] += (g*f[i])[..., None]*col[i]
    png("stars.png", im)
def galaxy(w=4096, h=2048):  # the Milky Way by itself, full range, so eight bits have room; the material turns it down
    pole = np.array([.45, -.3, .84]); pole /= np.linalg.norm(pole); core = np.cross(pole, [.2, .9, .3]); core /= np.linalg.norm(core); p = sphere(w, h); b = p @ pole; along = p @ core; bulge = np.exp(-(np.clip(1-along, 0, 2)/.16)**1.2)
    warp = nz.fbm(p, 2.6, 5, seed=31)*.09; fine = nz.fbm(p, 9, 6, seed=33); big = nz.fbm(p, 3.2, 5, seed=35); b2 = b+warp*.5
    glow = np.exp(-np.abs(b2/(.10+.13*bulge))**1.35)*(.30+.24*np.clip(along, -.4, 1)+.75*bulge)*(.80+.55*big); clouds = np.clip(.5+fine*1.5, 0, 1.6)
    rift = np.exp(-((b2-.012-.05*big)/(.030+.035*bulge))**2)*np.clip(.35+1.7*nz.fbm(p, 5, 6, seed=37)+.55*bulge, 0, 1); veins = np.clip(nz.fbm(p, 16, 5, seed=39)*2.2, 0, 1)*np.exp(-(b2/.14)**2)
    g = np.clip(glow*(.72+.28*clouds)*(1-.90*rift)*(1-.55*veins), 0, 1.1); warm = np.clip(bulge*1.1+rift*.5, 0, 1)[:, None]; col = np.array([.80, .90, 1.])*(1-warm)+np.array([1., .84, .66])*warm
    knots = np.clip(nz.fbm(p, 26, 3, seed=41)-.34, 0, 1)*4*np.exp(-(b2/.05)**2)*(1-bulge); im = g[:, None]*col+knots[:, None]*np.array([.10, .035, .042]); im = np.clip(im, 0, 1)**(1/2.2)*255; png("galaxy.png", (im+rng.random(im.shape)-.5).reshape(h, w, 3))
import threading
if len(sys.argv) > 1: {"stars": stars, "galaxy": galaxy}[sys.argv[1]]()
