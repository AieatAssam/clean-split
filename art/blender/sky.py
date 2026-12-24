"""Star map and a dwarf planet, from numbers (numpy only). python3 art/blender/sky.py"""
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
def planet(w=4096, h=2048):
    p = sphere(w, h); H = nz.fbm(p, 1.6, 4, seed=2)*.030+nz.fbm(p, 60, 3, seed=5)*.0006; H = H.reshape(h, w); alb = np.ones((h, w), np.float32)*.5+nz.fbm(p, 3, 6, seed=8).reshape(h, w)*.16; P = p.reshape(h, w, 3)
    size = np.sort(np.minimum(.16, .0030*(rng.random(24000)+2e-4)**(-1/1.9)))[::-1]  # the big old ones first, so younger hits land on top of them
    for i in range(24000):
        r = size[i]; c = rng.normal(size=3); c /= np.linalg.norm(c); la = np.arcsin(c[2]); lo = np.arctan2(c[1], c[0]) % (2*np.pi); R = r*1.9; y0, y1 = int(max(0, (.5-(la+R)/np.pi)*h)), int(min(h, (.5-(la-R)/np.pi)*h+2)); half = int(min(w//2, R/max(.05, np.cos(min(1.5, abs(la)+R)))/(2*np.pi)*w+2)); X = np.arange(int(lo/(2*np.pi)*w)-half, int(lo/(2*np.pi)*w)+half) % w
        if y1 <= y0: continue
        q = P[y0:y1][:, X]; t1 = np.cross(c, [.3, .2, .93]); t1 /= np.linalg.norm(t1); t2 = np.cross(c, t1); th = np.arctan2((q-c) @ t2, (q-c) @ t1); ph = rng.random(4)*6.283; d = np.linalg.norm(q-c, axis=2)/r; d = d*(1+np.clip(d*2, 0, 1)**2*(.045*np.cos(2*th+ph[0])+.035*np.cos(3*th+ph[1])+.022*np.cos(7*th+ph[2])+.012*np.cos(13*th+ph[3]))); fresh = rng.random()**1.15; depth = r*.17*(.22+.78*fresh); u = np.clip(d, 0, 1); bowl = fresh*(1-u**2.6)+(1-fresh)*(1-u*u*(3-2*u)); bowl = np.minimum(bowl, .72+.28*min(1, .03/r)); s = depth*(-bowl+.30*np.exp(-((d-1)/(.16+.30*(1-fresh)))**2)); s += 0 if r <= .03 else depth*.26*sum(a*np.exp(-((((q-c) @ t1)/r-.09*np.cos(ph[j]+j))**2+(((q-c) @ t2)/r-.09*np.sin(ph[j]+j))**2)/w**2) for j, (a, w) in enumerate(((.9, .085), (.6, .06), (.45, .05)))); H[y0:y1][:, X] += s*(d < 1.9)
        k = H[y0:y1]; k[:, X] = q[..., 0]*0+k[:, X]
        g = np.where(d < 1.9, np.exp(-d*1.1)*.13*(fresh > .86), 0); a = alb[y0:y1]; a[:, X] = a[:, X]+g
    gx = (np.roll(H, -1, 1)-np.roll(H, 1, 1))/(4*np.pi/w)/np.maximum(np.cos((.5-(np.arange(h)+.5)/h)*np.pi), .06)[:, None]; gy = np.gradient(H, axis=0)/(np.pi/h); s = np.clip((np.degrees(np.arccos(np.abs(np.cos((np.arange(h)+.5)/h*np.pi))))-3)/6, 0, 1)[:, None]; s = s*s*(3-2*s); n = np.stack([-gx*s, -gy*s, np.ones_like(H)], -1); n /= np.linalg.norm(n, axis=2)[..., None]; png("planet_normal.png", n*127.5+127.5)
    cav = np.clip(.5+(H-nz.fbm(p, 1.6, 4, seed=2).reshape(h, w)*.030)*9, 0, 1); base = np.clip(alb*(.75+.4*cav), .12, 1); f = P @ np.array([.55, .78, .30]); f2 = np.clip((f-.9994)/.0005+nz.fbm(p, 110, 4, seed=3).reshape(h, w)*1.2, 0, 1)*(f > .9975)*.8; c = base[..., None]*np.array([124, 119, 113])+f2[..., None]*120; png("planet_color.png", c)
    L = np.zeros((h, w), np.float32); hub = [np.array(v)/np.linalg.norm(v) for v in ((.5, .8, .33), (.1, .95, .1), (.75, .6, -.2), (-.3, .9, .3), (.3, .8, -.5))]; f = nz.fbm(p, 60, 4, seed=21).reshape(h, w)
    for a in hub: d = np.linalg.norm(P-a, axis=2); L += np.exp(-(d/.022)**2)*np.clip(f*2+.7, 0, 1)*.7+np.exp(-(d/.07)**2)*(f > .5)*.45
    png("planet_lights.png", np.clip(L, 0, 1)*255)
import threading
if len(sys.argv) > 1: {"stars": stars, "planet": planet, "galaxy": galaxy}[sys.argv[1]]()
