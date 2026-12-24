"""Close-up moon dust, half a metre across: clods and grains piled on each other, for the boot print. Writes grain_normal and grain_mask."""
import re, pathlib, numpy as np
_s = (pathlib.Path(__file__).parent/"make_film_maps.py").read_text(); exec(_s[:_s.index("# ----")])
n = 2048; W = .5; rng = np.random.default_rng(12); h = band(n, 3, 24, 1.5)*.0028+band(n, 20, 200, 1.2)*.0011
for lo, hi, k, amp in ((.0040, .0100, 380, .42), (.0016, .0040, 5200, .55), (.0007, .0016, 26000, .60)):  # big clods first, finer dust over them
    for _ in range(k):
        R = lo*(hi/lo)**(rng.random()**2); m = int(R/W*n*1.5)+2; a, b = rng.integers(0, n, 2); y, x = np.mgrid[-m:m+1, -m:m+1]*(W/n/R); th = rng.random()*3.14; e = rng.uniform(.62, 1); u, v = x*np.cos(th)+y*np.sin(th), (y*np.cos(th)-x*np.sin(th))/e
        q = np.abs(u)**2.5+np.abs(v)**2.5; ix = np.ix_((a+np.arange(-m, m+1)) % n, (b+np.arange(-m, m+1)) % n); base = h[ix]; z = base[m, m]+R*amp*(np.sqrt(np.clip(1-q, 0, 1))-.35)+rng.uniform(-.1, .1)*R*u; h[ix] = np.where((q < 1) & (z > base), z, base)
h += band(n, 300, 1000, .4)*.00006
png("grain_normal", normal(*[np.clip(s, -1.3, 1.3) for s in slopes(h, W)])); f = np.fft.rfft2(h); fy, fx = np.fft.fftfreq(n)[:, None], np.fft.rfftfreq(n)[None]; low = np.fft.irfft2(f*np.exp(-2*(np.pi*9)**2*(fx*fx+fy*fy)), s=(n, n)); png("grain_mask", np.stack([np.clip(.55+(h-low)/.0032, 0, 1), np.clip(.5+band(n, 200, 900, .2)*.2, 0, 1), np.zeros_like(h)], -1))
