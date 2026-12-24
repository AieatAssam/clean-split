"""Three tiling surfaces for the asteroids, made from sums only. No light is painted in: R, G and B are height, tone and a mask, the material makes the colour.
rubble: gravel from 45 cm down to grit, 3 m across. crag: a weathered boulder face, 2 m across. breccia: a fresh break, 1.2 m across. Run: python3 art/blender/rock_maps.py [name]"""
import re, sys, pathlib, numpy as np
R_ = pathlib.Path(__file__).resolve().parents[2]; _s = (R_/"tools/make_film_maps.py").read_text().replace("__file__", repr(str(R_/"tools/make_film_maps.py"))); exec(_s[:_s.index("# ----")])
OUT = R_/"assets/tex"; out = png
n = 2048
def low(h, s): f = np.fft.rfft2(h); fy, fx = np.fft.fftfreq(n)[:, None], np.fft.rfftfreq(n)[None]; return np.fft.irfft2(f*np.exp(-2*(np.pi*s)**2*(fx*fx+fy*fy)), s=(n, n))
def stones(h, tone, who, W, rng, lo, hi, k, amp, sink=.35, pw=2.2, flat=1., clear=0.):
    """angular stones: each is the lowest of a few tilted planes, so it has faces and edges and no two match"""
    wx, wy, wz = (band(n, 12, 500, 1.15)*.055 for _ in range(3))  # nothing broken is truly flat
    for _ in range(k):
        R = lo*(hi/lo)**(rng.random()**pw); m = int(R/W*n*1.35)+2; a, b = rng.integers(0, n, 2)
        if who[a, b] > R/lo*.02+.0 and rng.random() < clear: continue  # most small stones lie between the big ones, not on them
        y, x = np.mgrid[-m:m+1, -m:m+1]*(W/n/R); th = rng.random()*6.28; e = rng.uniform(.55, 1); u, v = x*np.cos(th)+y*np.sin(th), (y*np.cos(th)-x*np.sin(th))/e; ix = np.ix_((a+np.arange(-m, m+1)) % n, (b+np.arange(-m, m+1)) % n); rr = np.hypot(u, v); ro = min(1, .02/R); u = u+wx[ix]*ro; v = v+wy[ix]*ro
        z = np.full(u.shape, rng.uniform(.55, .95)); c = rng.integers(5, 8)
        for i in range(c+rng.integers(2, 5)):
            t = 6.28*(i+rng.uniform(-.35, .35))/c; s = rng.uniform(1.1, 3.2) if i < c else rng.uniform(.15, .6); d = rng.uniform(.74, 1.) if i < c else rng.uniform(.1, .5)*s; z = np.minimum(z, (d-(u*np.cos(t)+v*np.sin(t)))*s+(0 if i < c else .55))
        z = (z+wz[ix]*.7*ro)*amp*flat-np.clip(rr-1.02, 0, 9)*9; base = h[ix]; g = np.median(base[m-m//3:m+m//3+1, m-m//3:m+m//3+1]); z = g+R*(z-sink*amp); hit = z > base; h[ix] = np.where(hit, z, base); T = rng.normal(.5, .17); tone[ix] = np.where(hit, T, tone[ix]); who[ix] = np.where(hit, 1., who[ix])
def ridged(lo, hi, p): return 1-np.abs(band(n, lo, hi, p))/2
want = sys.argv[1:] or ["rubble", "crag", "breccia"]
if "rubble" in want:
    W = 3.; rng = np.random.default_rng(31); h = band(n, 1, 7, 1.6)*.030+band(n, 8, 90, 1.4)*.004; tone = np.full((n, n), .42); who = np.zeros((n, n))
    for lo, hi, k, amp in ((.11, .26, 26, .72), (.05, .11, 190, .8), (.022, .05, 1500, .85), (.010, .022, 9000, .9), (.006, .010, 16000, .9)): stones(h, tone, who, W, rng, lo, hi, k, amp*1.25, .16, clear=.93); print(hi, flush=True)
    h += band(n, 160, 900, .5)*.00022; tone += band(n, 30, 400, .8)*.05; out("rubble_normal", normal(*[np.clip(s, -1.8, 1.8) for s in slopes(h, W)])); q = h-low(h, 26); out("rubble_mask", np.stack([np.clip(.45+q/.11, 0, 1), np.clip(tone, 0, 1), np.clip(.5-(h-low(h, 7))/.018, 0, 1)], -1))
if "crag" in want:  # layered breaks: soft terraces cut by hairlines, pocked, with paler clasts set in a dark ground
    W = 2.; rng = np.random.default_rng(32); h = band(n, 1, 8, 1.7)*.022; tone = np.full((n, n), .45); who = h*0
    for lo, hi, k, amp in ((.16, .55, 90, .20), (.05, .16, 700, .17), (.018, .05, 3000, .15)): stones(h, tone, who, W, rng, lo, hi, k, amp, .30, 1.6)  # spalls: each blow took off a flat flake
    tone = .45+(tone-.45)*.35+band(n, 2, 40, 1.4)*.06; h += band(n, 30, 400, 1.3)*.0011+band(n, 200, 900, .5)*.00016; g = (np.arange(n)+.5)/n; X, Y = np.meshgrid(g, g); ck = h*0; wob = band(n, 2, 60, 1.6)*.022
    for i, (p, q, w) in enumerate(((1, 2, .0022), (2, -1, .0016), (1, -1, .0011), (3, 1, .0010))): d = np.abs((X*p+Y*q+rng.random()+wob*(1+i*.4)) % 1-.5)/np.hypot(p, q); fade = np.clip(band(n, 1, 6, 1.)*.9+.25, 0, 1); ck = np.maximum(ck, np.clip(1-d/(w*(.35+fade)), 0, 1)*(fade > .05))
    h -= ck*.010; pit = np.zeros((n, n)); g0 = h*0; who = h*0
    for lo, hi, k in ((.02, .06, 50), (.006, .02, 900)):
        for _ in range(k):
            R = lo*(hi/lo)**(rng.random()**2.4); m = int(R/W*n*1.3)+2; a, c = rng.integers(0, n, 2); y, x = np.mgrid[-m:m+1, -m:m+1]*(W/n/R); q = np.hypot(x, y*rng.uniform(1, 1.7)); ix = np.ix_((a+np.arange(-m, m+1)) % n, (c+np.arange(-m, m+1)) % n); pit[ix] = np.maximum(pit[ix], np.clip(1-q*q, 0, 1)*R*.40)
    h -= pit; flat = h.copy(); stones(g0, tone, who, W, rng, .010, .055, 520, .30, .1, 2.0); h += np.clip(g0, 0, .02)*.5
    out("crag_normal", normal(*[np.clip(s, -1.6, 1.6) for s in slopes(h, W)])); out("crag_mask", np.stack([np.clip(.5+(h-low(h, 40))/.05, 0, 1), np.clip(tone, 0, 1), np.clip(np.maximum(ck, pit/.012), 0, 1)], -1))
if "breccia" in want:  # R height, G tone of the grain, B metal: a dark ground packed with round grains and broken pieces of older rock
    W = 1.2; rng = np.random.default_rng(33); h = band(n, 2, 30, 1.6)*.010; tone = .30+band(n, 10, 300, 1)*.05; who = h*0; me = h*0
    stones(h, tone, who, W, rng, .03, .13, 26, .10, .02, 2); stones(h, tone, who, W, rng, .008, .03, 700, .16, .05, 2)
    for lo, hi, k, kind in ((.007, .021, 1500, 0), (.0035, .007, 9000, 0), (.003, .013, 1500, 1), (.0018, .003, 5000, 1)):
        for _ in range(k):
            R = lo*(hi/lo)**(rng.random()**2.4); m = int(R/W*n*1.5)+2; a, c = rng.integers(0, n, 2); y, x = np.mgrid[-m:m+1, -m:m+1]*(W/n/R); th = rng.random()*6.28; e = rng.uniform(.8, 1) if not kind else rng.uniform(.35, .9); u, v = x*np.cos(th)+y*np.sin(th), (y*np.cos(th)-x*np.sin(th))/e; q = np.hypot(u, v)
            if kind: q = q*(1+.30*np.sin(np.arctan2(v, u)*3+th*5)+.16*np.sin(np.arctan2(v, u)*7+th))
            ix = np.ix_((a+np.arange(-m, m+1)) % n, (c+np.arange(-m, m+1)) % n); i = q < 1
            if kind: me[ix] = np.maximum(me[ix], np.clip((1-q)*R/W*n, 0, 1)); h[ix] += np.where(i, R*.10*(1-q), 0)
            else:
                T = rng.normal(.58, .16); torn = rng.random() < .35; dome = np.sqrt(np.clip(1-q*q, 0, 1))*R*(.55 if not torn else -.40); h[ix] = np.where(i, h[ix]+dome, h[ix]); rim = np.clip(1-np.abs(q-.88)/.12, 0, 1); tone[ix] = np.where(i, T*(1-.55*rim), tone[ix]*(1-.35*np.clip(1-np.abs(q-1.08)/.15, 0, 1)))
    h += band(n, 40, 900, 1.)*.00042; out("breccia_normal", normal(*[np.clip(s, -1.5, 1.5) for s in slopes(h, W)])); out("breccia_mask", np.stack([np.clip(.5+(h-low(h, 30))/.022, 0, 1), np.clip(tone, 0, 1), np.clip(me, 0, 1)], -1))
