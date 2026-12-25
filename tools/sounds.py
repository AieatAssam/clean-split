"""Synthesises every sound (numpy only). In vacuum you hear what the hull carries, so all of it is dull, close and mechanical."""
import numpy as np, wave, pathlib
OUT = pathlib.Path(__file__).resolve().parents[1]/"assets/game/sound"; SR = 44100; R = np.random.default_rng(3); t = lambda s: np.arange(int(s*SR))/SR
def filt(x, lo, hi, loop=False):
    n = len(x) if loop else len(x)*2; f = np.fft.rfftfreq(n, 1/SR); return np.fft.irfft(np.fft.rfft(x, n)/(1+(f/hi)**6)**.5*(f/lo)**2/(1+(f/lo)**4)**.5, n)[:len(x)]
def save(n, x, peak=.8):
    x = x/np.abs(x).max()*peak; w = wave.open(str(OUT/f"S_{n}.wav"), "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x*32767).astype("<i2").tobytes()); w.close()
def noise(s): return R.normal(size=int(s*SR))
def modes(s, fs, ds, amps=None): T = t(s); return sum((a)*np.sin(2*np.pi*f*T+R.random()*6)*np.exp(-T/d) for f, d, a in zip(fs, ds, amps or [1]*len(fs)))
L = 4.0; T = t(L); cyc = lambda f: np.sin(2*np.pi*round(f*L)/L*T)  # whole cycles, so loops do not click
save("Thrust", filt(noise(L), 28, 150, True)+.25*filt(noise(L), 200, 520, True)+.004*cyc(47), .7)
save("Beam", .5*cyc(98)+.3*cyc(196.5)+.16*cyc(293)+.10*cyc(1180)*(1+.5*cyc(7))+.35*filt(noise(L), 300, 1400, True)/2, .5)
save("Hab", .5*cyc(50)+.25*cyc(100)+.12*cyc(149)+.8*filt(noise(L), 60, 300, True), .35)
save("Works", sum(np.roll(np.pad(modes(.4, (71, 143, 388), (.09, .06, .02)), (0, len(T)-int(.4*SR))), int(k*SR*.5)) for k in range(8))*.5+.5*filt(noise(L), 60, 380, True), .5)
save("Ping", modes(1.6, (1240, 1246, 2480), (.35, .30, .10), (1, .6, .15))*np.minimum(1, t(1.6)/.004)+.05*filt(noise(1.6), 500, 2000)*np.exp(-t(1.6)/.02), .4)
save("Echo", modes(1.8, (620, 623, 311), (.5, .42, .3), (1, .7, .4))*np.minimum(1, t(1.8)/.05), .25)
x = filt(noise(3), 25, 260)*np.exp(-t(3)/.35)+1.2*modes(3, (38, 57, 91), (.5, .35, .2)); k = np.zeros(len(x))
for i in range(60): a = int((R.random()**1.8*2.2+.02)*SR); g = filt(noise(.06), 300, 1800)*np.exp(-t(.06)/.012); k[a:a+len(g)] += g[:len(k)-a]*R.random()*np.exp(-a/SR/.9)
save("Split", x+1.6*k, .9); save("Burst", 1.6*filt(noise(3), 25, 700)*np.exp(-t(3)/.22)+1.5*modes(3, (31, 46, 77), (.7, .5, .3))+2.2*k, .98)
save("Clank", modes(1.2, (173, 311, 502, 890, 1430), (.22, .16, .12, .07, .03), (1, .8, .6, .35, .2))+.5*filt(noise(1.2), 80, 900)*np.exp(-t(1.2)/.02), .6)
save("Knock", modes(.8, (88, 140, 262), (.12, .08, .04))+.5*filt(noise(.8), 60, 500)*np.exp(-t(.8)/.03), .7)
save("Tick", modes(.08, (900, 1900), (.010, .005), (1, .4)), .18); save("Place", modes(.7, (110, 220, 470, 760), (.14, .10, .06, .03))+filt(noise(.7), 100, 900)*np.exp(-t(.7)/.025), .5)
save("Good", np.concatenate([modes(.16, (392, 784), (.10, .05), (1, .25)), modes(.9, (587, 1174), (.28, .10), (1, .2))]), .3); save("Warn", np.concatenate([modes(.2, (330, 660), (.10, .05), (1, .4)), modes(.2, (262, 524), (.10, .05), (1, .4)), modes(.6, (330, 660), (.12, .05), (1, .4))]), .35)
# ---- the split. Added last, with their own dice, so that nothing above changes
R = np.random.default_rng(41); env = lambda s, a, d: np.minimum(1, t(s)/a)*np.exp(-np.maximum(0, t(s)-a)/d)
def grit(s, n, span, lo, hi, fade=.8):  # n small stones ticking against each other over span seconds
    k = np.zeros(int(s*SR))
    for i in range(n): a = int(R.random()**1.6*span*SR); g = filt(noise(.04), lo, hi)*np.exp(-t(.04)/(.003+.008*R.random())); g = g[:len(k)-a]; k[a:a+len(g)] += g*R.random()**2*np.exp(-a/SR/fade)
    return k
save("Part", modes(.5, (1420, 2130, 640, 210), (.012, .008, .03, .05), (1, .5, .7, .5))+.7*filt(noise(.5), 700, 4200)*np.exp(-t(.5)/.004)+.5*modes(.5, (74, 118), (.10, .06)), .55)  # one dry crack, then nothing
o = 4.0; g = filt(noise(o), 24, 130)*env(o, .16, .55)*(1+.5*np.sin(2*np.pi*6.5*t(o)+np.sin(2*np.pi*2.1*t(o))*2)); rub = filt(noise(o), 140, 520)*env(o, .10, .30)*(filt(noise(o), 8, 26)*30)**2
save("Open", 2.4*g/np.abs(g).max()+1.5*modes(o, (29, 41.5, 58, 83), (1.0, .8, .5, .3), (1, .9, .6, .3))*np.minimum(1, t(o)/.012)+.85*rub/np.abs(rub).max()+.55*modes(o, (97, 139, 188), (.42, .30, .18), (1, .7, .5))*np.minimum(1, t(o)/.02)+.55*grit(o, 46, 2.0, 400, 2200), .95)  # tonnes of rock leaving its bed, felt more than heard
save("Ring", modes(4.5, (146.5, 219.8, 294.1, 441.0, 588.6), (1.5, 1.2, .9, .5, .3), (1, .5, .45, .18, .08))*np.minimum(1, t(4.5)/.030), .42)  # the hull answers a perfect one
save("Hit", modes(.6, (212, 389, 655, 1130, 1970), (.09, .07, .045, .025, .012), (1, .8, .7, .45, .3))+.8*filt(noise(.6), 300, 3200)*np.exp(-t(.6)/.005), .6)  # a stone on hull plate
save("Stow", 1.3*modes(2.2, (47, 71, 128, 203), (.32, .24, .15, .09), (1, .8, .5, .3))+.7*filt(noise(2.2), 40, 420)*np.exp(-t(2.2)/.05)+.30*np.roll(modes(2.2, (173, 311, 502), (.16, .12, .07), (1, .7, .4))*(t(2.2) < 1.7), int(.19*SR))+.16*filt(noise(2.2), 90, 340)*env(2.2, .35, .35)*(1+np.sin(2*np.pi*11*t(2.2))), .8)  # rock on cradle, jaw on rock, the frame settling
save("Vein", modes(3.4, (523.2, 526.0, 784.6, 1047.5), (.95, .85, .5, .3), (1, .8, .28, .12))*np.minimum(1, t(3.4)/.12), .22)  # the sounder's faint answer from a vein still in there
save("Grit", modes(.16, (1650, 2700, 860), (.006, .004, .014), (1, .6, .8))+.9*filt(noise(.16), 900, 5000)*np.exp(-t(.16)/.0035)+.5*grit(.16, 5, .09, 900, 4500, .05), .4)
print("LOG", len(list(OUT.glob("*.wav"))), "sounds")
