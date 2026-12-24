"""Synthesises the opening film's music and sound from scratch with numpy, cut to the shot lengths in Film.cpp. Nothing sampled.  python3 tools/make_score.py"""
import pathlib, re, wave, numpy as np
R = pathlib.Path(__file__).resolve().parents[1]; SR = 48000; rng = np.random.default_rng(1903)
L = [float(x) for x in re.findall(r'^\t\{([\d.]+), TEXT', (R/"Game/Source/Overburden/Film.cpp").read_text(), re.M)][:10]; S = np.concatenate([[0], np.cumsum(L)]); N = int((S[-1]+5)*SR)
dry = np.zeros((N, 2)); wet = np.zeros((N, 2))
def lowpass(x, fc, order=2): f = np.fft.rfftfreq(len(x), 1/SR); return np.fft.irfft(np.fft.rfft(x, axis=0)*(1/(1+(f/fc)**(2*order)))[(slice(None),)+(None,)*(x.ndim-1)], len(x), axis=0)
def highpass(x, fc): return x-lowpass(x, fc)
def env(n, a, r): t = np.arange(n)/SR; d = n/SR; return np.clip(t/a, 0, 1)**1.5*np.clip((d-t)/r, 0, 1)**1.5
def put(x, at, g=1., pan=0., send=.5):
    x = np.stack([x*np.cos((pan+1)*np.pi/4), x*np.sin((pan+1)*np.pi/4)], -1) if x.ndim == 1 else x; i = int(at*SR); n = min(len(x), N-i); dry[i:i+n] += x[:n]*g*(1-send*.5); wet[i:i+n] += x[:n]*g*send
hz = lambda m: 440*2**((m-69)/12)
def strings(m, d, a=1.5, r=2., bright=900, voices=7):  # detuned bowed players, each with their own slow vibrato
    n = int(d*SR); t = np.arange(n)/SR; o = np.zeros((n, 2))
    for v in range(voices):
        f = hz(m)*2**(rng.normal()*.055/12); ph = f*t+rng.random()+.0022*f/5*np.sin(2*np.pi*(4.8+rng.random())*t+rng.random()*6)*np.clip(t/1.5, 0, 1)/np.pi; s = np.zeros(n); k = 1
        while k*f < 7000 and k < 26: s += np.sin(2*np.pi*k*ph)/k/(1+(k*f/bright)**2); k += 1
        p = v/(voices-1)*1.4-.7; o += s[:, None]*np.array([np.cos((p+1)*np.pi/4), np.sin((p+1)*np.pi/4)])
    return o/voices*env(n, a, r)[:, None]
def key(m, d=5.):  # felt-hammered string
    n = int(d*SR); t = np.arange(n)/SR; f = hz(m); x = sum(np.sin(2*np.pi*f*k*np.sqrt(1+.0004*k*k)*t)*np.exp(-t*(.55+.35*k)*(f/260)**.5)/k**1.5 for k in range(1, 11)); return x*np.clip(t/.006, 0, 1)*np.clip((d-t)/.5, 0, 1)
def drum(f=46, d=3.): n = int(d*SR); t = np.arange(n)/SR; return np.sin(2*np.pi*(f*t+f*.9*(1-np.exp(-t*22))/22))*np.exp(-t*2.6)+lowpass(rng.normal(size=n), 260)*np.exp(-t*16)*1.5
def noise(d, lo, hi): return highpass(lowpass(rng.normal(size=int(d*SR)), hi), lo)
def chord(ms, at, d, g, **k):
    for m in ms: put(strings(m, d, **k), at, g, send=.7)
# 1903: wind, a rough little engine, one instrument
n = int((L[0]+.6)*SR); t = np.arange(n)/SR; w = noise(L[0]+.6, 120, 900)*(.6+.4*np.sin(t*.9)*np.sin(t*.37+1)); put(w/np.abs(w).max()*env(n, 1.6, .7), 0, .20, send=.1)
near = 1/(1+((t-6.9)/1.5)**2); fire = np.zeros(n); c = 0.
while c < n/SR-.05: i = int(c*SR); q = int(.05*SR); fire[i:i+q] += (rng.normal(size=q)*np.exp(-np.arange(q)/SR*90))*(.8+.4*rng.random()); c += 1/34*(1+rng.normal()*.05)
fire = lowpass(fire, 700)+.5*lowpass(fire, 180); put(fire/np.abs(fire).max()*(.10+.9*near)*env(n, .8, .5), 0, .42, send=.12)
for at, m in ((2.6, 62), (4.2, 69), (5.4, 67), (7.4, 65)): put(key(m), at, .16, -.1, .8)
chord((50, 57), 4.5, 7, .05, a=3)
# 1957: the signal, 0.3 s on and 0.3 s off
for i in range(12):
    at = S[1]+.7+i*.6; q = int(.3*SR); b = np.sin(2*np.pi*1420*np.arange(q)/SR)*np.clip(np.arange(q)/200, 0, 1)*np.clip((q-np.arange(q))/300, 0, 1); put(b, at, .05*(1-abs(i-5)/9), .25, .55)
chord((38, 50, 57, 62, 65), S[1], L[1]+1.5, .085, a=2.5); chord((69,), S[1]+4, 6, .045, a=2.5)
# 1969: almost nothing
for at, m in ((1.2, 58), (2.8, 65), (4.0, 69), (5.6, 67), (7.6, 62)): put(key(m, 6), S[2]+at, .085, .1, .9)
chord((46, 53, 58), S[2]+3, 9, .03, a=4)
# the Awning: the big theme, twice as long as it needs to be
D = S[3]; B = (L[3]+L[4])/6
for i, c in enumerate(((38, 45, 53, 57, 62), (34, 46, 53, 58, 65), (41, 48, 57, 60, 65), (36, 48, 55, 60, 67), (43, 50, 58, 62, 70), (45, 52, 57, 61, 69))): chord(c, D+i*B, B+1.4, .075+.012*i, a=.9, r=1.6, bright=800+220*i); put(drum(44), D+i*B, .16+.03*i, 0, .5)
for i, m in enumerate((69, 74, 72, 77, 76, 74, 79, 77, 82, 81, 81)): put(strings(m, B*.62, a=.35, r=.8, bright=2200, voices=5), D+B*.5*i, .06, send=.8)
# the failure: one note goes sour, then the low end comes loose
F = S[5]; chord((38, 45), F, 7, .07, a=1.2); F += 3.1; chord((69, 70), F+.8, 2.4, .05, a=1.2, r=.2)
for i in range(26): at = F+2.6+.95*(i*.75)**.72; put(drum(30+rng.random()*22, 2.6), at, .30*np.exp(-i*.03), rng.random()*1.2-.6, .75) if at < S[7]-1 else None
for i in range(60): at = F+2.7+rng.random()**.8*10; q = noise(.5, 900+rng.random()*2500, 7500)*np.exp(-np.arange(int(.5*SR))/SR*(9+rng.random()*20)); put(q/np.abs(q).max(), at, .035, rng.random()*1.6-.8, .8)
chord((26, 38, 39, 45), F+2.6, L[5]-4.7, .13, a=.3, r=3, bright=420); chord((62, 63, 68), F+5, L[5]-6.1, .035, a=4, r=2.5)
chord((38, 50, 53), S[6], L[6]+1, .06, a=2.5, r=3); [put(key(m, 6), S[6]+a, .13, 0, .95) for a, m in ((1.2, 69), (3.0, 65), (4.8, 62))]
# the hot Earth
chord((34, 41, 46, 53), S[7], L[7]+1, .085, a=3); chord((61,), S[7]+4, 6, .04, a=3)
# the rush: a pulse that gathers people
P = S[8]
for i in range(int((S[9]-P)/.375)): put(drum(58 if i % 4 else 44, 1.2), P+i*.375, (.05 if i % 4 else .13)*(1+1.3*i/28), .3*(-1)**i*(i % 4 > 0), .4)
for i, c in enumerate(((38, 50, 57, 62, 65), (34, 46, 58, 62, 65), (43, 50, 58, 62, 67), (45, 52, 57, 61, 64))): chord(c, P+i*L[8]/4, L[8]/4+1.2, .08+.014*i, a=.5, r=1.3, bright=900+350*i)
# Ceres: home key, open sky, then one held note under the title
C = S[9]; put(drum(38, 5), C+.1, .5, 0, .8); chord((26, 38, 45, 54, 57, 62), C, 9.5, .115, a=.5, r=4, bright=1700); [put(strings(m, d, a=.5, r=1.5, bright=2400), C+a, .065, send=.85) for a, d, m in ((.6, 3, 69), (2.8, 3, 74), (4.8, 5, 78))]
chord((31, 43, 50, 59, 62), C+7.5, 6, .08, a=2, r=3); chord((33, 45, 52, 57, 61), C+11.8, 5.6, .06, a=2, r=2); chord((26, 38, 50, 57, 62, 66), C+16.4, 11, .10, a=1.2, r=6); put(drum(38, 5), C+16.6, .34, 0, .8); [put(key(m, 7), C+a, .15, 0, .9) for a, m in ((16.7, 62), (17.7, 69), (18.7, 74), (20.7, 78))]
n = int(4.2*SR); t = np.arange(n)/SR; ir = rng.normal(size=(n, 2))*np.exp(-t*1.55)[:, None]*np.clip(t/.03, 0, 1)[:, None]; ir = highpass(lowpass(ir, 3800, 1), 120); ir /= np.sqrt((ir**2).sum(0)); M = N+n; rev = np.fft.irfft(np.fft.rfft(wet, M, axis=0)*np.fft.rfft(ir, M, axis=0), M, axis=0)[:N]
x = highpass(dry+rev*.55, 24); x = np.tanh(x/np.percentile(np.abs(x), 99.9)*.85); x *= .84/np.abs(x).max(); x[-SR*2:] *= np.linspace(1, 0, SR*2)[:, None]
def load(f): q = wave.open(str(f)); return np.frombuffer(q.readframes(q.getnframes()), "<i2").astype(float)/32768
vo = np.zeros(len(x)); duck = np.ones(len(x)); tt = np.arange(len(x))/SR  # the music steps back while Gunnel speaks; Film.cpp starts each line .9 s into its shot
for i in range(len(L)):
    v = load(R/f"assets/game/film/S_Vo{i:02d}.wav"); a = S[i]+.9; b = a+len(v)/SR; vo[int(a*SR):int(a*SR)+len(v)] += v; duck *= 1-.60*np.clip((tt-a+.45)/.45, 0, 1)*np.clip((b+.9-tt)/.9, 0, 1); assert b < S[i+1]-.3, f"line {i} runs past its shot"
x *= duck[:, None]
with wave.open(str(R/"assets/film_mix.wav"), "wb") as f: y = np.clip(x*.9+vo[:, None], -1, 1); f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR); f.writeframes((y*32767).astype("<i2").tobytes())  # for the video; the game mixes the two itself
with wave.open(str(R/"assets/game/film/S_Score.wav"), "wb") as f: f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR); f.writeframes((x*32767).astype("<i2").tobytes())
print("score", round(len(x)/SR, 1), "s; loudness per shot dB:", [round(20*np.log10(np.sqrt((x[int(a*SR):int(b*SR)]**2).mean())+1e-9), 1) for a, b in zip(S, S[1:])], "cuts", S.round(1).tolist())
