"""Turn a Codex colour picture into tileable, light-free PBR maps.
blender -b --factory-startup -P art/blender/maps.py -- name source metal_mode"""
import bpy, numpy as np, sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
def load(p, n=1024):
    im = bpy.data.images.load(str(p)); im.colorspace_settings.name = "Non-Color"; im.scale(n, n)
    a = np.empty(n*n*4, np.float32); im.pixels.foreach_get(a); return a.reshape(n, n, 4)[..., :3]
def save(a, p):
    n = a.shape[0]; b = np.ones((n, n, 4), np.float32); b[..., :3] = a if a.ndim == 3 else a[..., None]
    im = bpy.data.images.new(p.stem, n, n); im.colorspace_settings.name = "Non-Color"; im.pixels.foreach_set(np.clip(b, 0, 1).ravel())
    im.filepath_raw = str(p); im.file_format = "PNG"; im.save()
def blur(a, s):
    n = a.shape[0]; f = np.fft.fftfreq(n); g = np.exp(-2*(np.pi*s)**2*(f[:, None]**2+f[None]**2))
    return np.real(np.fft.ifft2(np.fft.fft2(a, axes=(0, 1))*(g[..., None] if a.ndim == 3 else g), axes=(0, 1))).astype(np.float32)
def tile(a, rng):
    """Cover the wrap seam with content from half a tile away, along a detail-following edge."""
    n = a.shape[0]; b = np.roll(a, (n//2, n//2), (0, 1)); r = np.arange(n); e = np.minimum(r, n-1-r)/n
    wob = blur(rng.standard_normal((n, n)).astype(np.float32), 14); wob /= wob.std()
    d = np.minimum(e[None], e[:, None])+wob*.012+(a.mean(2)-blur(a, 6).mean(2))*.15
    m = np.clip((d-.075)/.02, 0, 1); m[(np.minimum(e[None], e[:, None]) < .02)] = 0
    c = np.minimum(np.abs(r-n//2)/n, 1)  # the donor's own seam sits mid-tile; mask is 1 there except at the borders
    fix = np.roll(a, (n//4, n//4), (0, 1)); k = np.clip((.05+wob*.01-np.minimum(c[None], c[:, None]))/.02, 0, 1)*(m < 1)
    b = b*(1-k[..., None])+fix*k[..., None]
    return a*m[..., None]+b*(1-m[..., None])
name, src, mode = sys.argv[sys.argv.index("--")+1:]
rng = np.random.default_rng(7); a = load(ROOT/src); a = a/np.maximum(blur(a, 90), .02)*a.mean((0, 1)); a = np.clip(a, 0, 1); a = tile(a, rng)
l = a.mean(2); l0 = l/l.mean()
h = blur(l0, 1.2)*.35+blur(l0, 4)*.4+blur(l0, 14)*.25; cav = np.clip(1-(blur(l0, 10)-l0)*1.2, .6, 1.1); h = (h-h.min())/(h.max()-h.min())
gx = np.roll(h, -1, 1)-np.roll(h, 1, 1); gy = np.roll(h, -1, 0)-np.roll(h, 1, 0); k = {"rock": 9, "iron": 9, "paint": 1.5, "foil": 14}[mode]
nr = np.stack([-gx*k, -gy*k, np.ones_like(h)], 2); nr /= np.linalg.norm(nr, axis=2, keepdims=True)
sat = a.max(2)-a.min(2); v = blur(rng.standard_normal(h.shape).astype(np.float32), 5); v /= v.std()
metal = np.zeros_like(h)
if mode == "rock": rough = .88+.03*v-.05*(l0 > 1.35)
elif mode == "iron":
    metal = blur(((sat < .10) & (l0 > .72)).astype(np.float32), 1); rough = np.where(metal > .5, .38+.10*(1-l0), .8)+.03*v
elif mode == "foil": metal[:] = 1; rough = .27+.03*v
else: rough = .5+.05*v+.2*(l0 < .85)
a = a/np.maximum(cav, .6)[..., None]*.98 if mode == "rock" else a
out = ROOT/"assets/tex"
for s, x in (("color", a), ("height", h), ("normal", nr*.5+.5), ("rough", rough), ("metal", metal)): save(x, out/f"{name}_{s}.png")
print("OK", name, "mean", a.mean((0, 1)).round(3), "metal", metal.mean().round(2))
