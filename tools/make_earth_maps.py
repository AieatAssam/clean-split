"""Turns NASA's Blue Marble into the two maps the Earth uses.  python3 tools/make_earth_maps.py
earth_land.png  RGB: the ground, with the painted sea floor taken out.  A: 255 land, 0 water, and the shallows fading between 0 and 110
earth_sky.png   grey: cloud. Shapes from NASA, edges broken up with noise where the cloud is thin"""
import pathlib, subprocess, struct, zlib, numpy as np
R = pathlib.Path(__file__).resolve().parents[1]; SRC = R/"assets/source/nasa"; OUT = R/"assets/game/film"; W, H = 8192, 4096
def load(p, w, h, fmt, n): return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-vf", f"scale={w}:{h}:flags=lanczos+accurate_rnd,format={fmt}", "-frames:v", "1", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout, np.uint8).reshape(h, w, n).astype(np.float32)/255
def png(name, a):
    a = np.clip(a*255+.5, 0, 255).astype(np.uint8); h, w, c = a.shape; raw = np.concatenate([np.zeros((h, 1), np.uint8), a.reshape(h, -1)], 1).tobytes(); k = lambda t, d: struct.pack(">I", len(d))+t+d+struct.pack(">I", zlib.crc32(t+d))
    (OUT/f"{name}.png").write_bytes(b"\x89PNG\r\n\x1a\n"+k(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, {1: 0, 3: 2, 4: 6}[c], 0, 0, 0))+k(b"IDAT", zlib.compress(raw, 4))+k(b"IEND", b"")); print(name, a.shape)
def blur(a, s):  # wraps east to west; the poles repeat their edge
    n = int(s*3)+1; g = np.exp(-(np.arange(-n, n+1)/s)**2/2); g /= g.sum(); p = np.pad(a, ((n, n), (0, 0)), "edge"); f = np.fft.rfft(np.pad(p, ((0, 0), (n, n)), "wrap"), axis=1); L = p.shape[1]+2*n; f *= np.exp(-2*(np.pi*np.fft.rfftfreq(L)*s)**2); p = np.fft.irfft(f, L, axis=1)[:, n:-n].astype(np.float32)
    f = np.fft.rfft(p, axis=0); f *= np.exp(-2*(np.pi*np.fft.rfftfreq(p.shape[0])*s)**2)[:, None]; return np.fft.irfft(f, p.shape[0], axis=0)[n:-n].astype(np.float32)
step = lambda a, b, x: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a), 0, 1))
c = load(SRC/"world.topo.bathy.200404.3x21600x10800.jpg", W, H, "rgb24", 3); r, g, b = c[..., 0], c[..., 1], c[..., 2]; lum = c @ np.array([.3, .59, .11], np.float32)
blue = step(1.25, 1.75, (b+.02)/(np.maximum(r, g*.86)+.02)); black = step(.075, .045, lum)*step(.9, 1.15, (b+.012)/(g+.012)); water = np.maximum(blue, black); water[int(H*.93):] = 0
shelf = step(.22, .55, b)*water; land = 1-water
# under the water, carry the nearest ground colour outwards so no blue bleeds into the coast
k = land[..., None]; num, den = c*k, land.copy()
for s in (2, 6, 20): w = np.maximum(blur(land*(den > .5), s), 1e-4); near = np.stack([blur(num[..., i], s) for i in range(3)], -1)/np.maximum(blur(land, s), 1e-3)[..., None]; hole = np.clip(1-den, 0, 1)[..., None]*(blur(land, s) > .02)[..., None]; c = c*(1-hole)+np.clip(near, 0, 1)*hole; den = np.maximum(den, (blur(land, s) > .02)*1.)
png("earth_land", np.concatenate([c, np.where(land > .5, .5+land*.5, shelf*.43)[..., None]], -1))
n = blur(load(SRC/"cloud_combined_2048.tif", W, H, "gray", 1)[..., 0], 1.8)
def noise(lo, hi, slope, seed):  # cloud-like noise with wavelengths from lo to hi pixels
    f = np.hypot(np.fft.rfftfreq(W), np.fft.fftfreq(H)[:, None]); a = np.fft.rfft2(np.random.default_rng(seed).standard_normal((H, W), dtype=np.float32))
    a = np.fft.irfft2(a*np.where(f > 0, np.maximum(f, 1e-6)**-slope, 0)*np.exp(-(f*lo*.5)**2)*(1-np.exp(-(f*hi)**4)), (H, W)).astype(np.float32); return a/a.std()
room = np.clip(n*4, 0, 1)*np.clip(1.15-n, 0, 1); sky = n+noise(2.5, 34, 1.5, 3)*.11*room*(1+.35*noise(40, 200, 1.5, 4))  # nothing in clear air, little in thick decks
lat = 90-(np.arange(H)+.5)/H*180; ice = (c.min(-1) > .72)*land; keep = 1-.8*blur(ice.astype(np.float32), 10)*np.maximum(step(-58, -66, lat), step(58, 64, lat)*.8)[:, None]; sky *= keep*(1-step(78, 86, lat))[:, None]
e = 48; ramp = np.linspace(0, .5, e)[::-1]; L, Q = sky[:, :e].copy(), sky[:, -e:].copy(); sky[:, :e] = L*(1-ramp[::-1][::-1])+Q[:, ::-1]*ramp; sky[:, -e:] = Q*(1-ramp[::-1])+L[:, ::-1]*ramp[::-1]  # the date line
png("earth_sky", sky[..., None])
