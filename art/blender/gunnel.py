"""Gunnel Niemi in her suit: one skinned figure, 172 cm, about 7.5 heads. Original work, drawn as distance fields over a skeleton of joints; nothing is taken from a stock body.
Centimetres. +x is the way she faces, +y her left, +z up, the origin between her soles. Arms hang 42 degrees below level when she is at rest.
blender -b --factory-startup -P art/blender/gunnel.py -- [shape] [paint] [look=NAME] [export] [size=2048] [draft]
shape: build the meshes and the weights, kept in assets/game/gunnel/work.npz    paint: draw the maps    look: a preview sheet of poses    export: SK_Gunnel.fbx and SM_PilotSeated.fbx"""
import bpy, bmesh, math, sys, pathlib, time, json
import numpy as np
from mathutils import Vector as V, Matrix, Quaternion
from mathutils.bvhtree import BVHTree
ROOT = pathlib.Path(__file__).resolve().parents[2]; OUT = pathlib.Path(next((a[4:] for a in sys.argv if a.startswith("out=")), str(ROOT/"assets/game/gunnel"))); OUT.mkdir(parents=True, exist_ok=True)
A = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []; OPT = dict(a.split("=", 1) for a in A if "=" in a); DO = set(a for a in A if "=" not in a); DRAFT = "draft" in DO; T0 = time.time()
def log(*a): print("LOG %5.0f s" % (time.time()-T0), *a, flush=True)
F = np.float32; ar = lambda *p: np.array(p, F); unit = lambda v: v/np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
def ss(a, b, x): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)
def mix(a, b, t): return a+(b-a)*t
def smin(a, b, k): h = np.maximum(k-np.abs(a-b), 0)/k; return np.minimum(a, b)-h*h*k*.25
def tab(x, t): return np.interp(x, [r[0] for r in t], [r[1] for r in t]).astype(F)
def bump(x, c, w): return np.exp(-((x-c)/w)**2)
# ---------------------------------------------------------------- noise
_r = np.random.RandomState(7); _p = np.concatenate([_r.permutation(256)]*3).astype(np.int32); _g = unit(_r.normal(size=(256, 3))).astype(F)
def noise(p):  # gradient noise, -1..1
    i = np.floor(p).astype(np.int32); f = (p-i).astype(F); i &= 255; w = f*f*f*(f*(f*6-15)+10); r = 0
    for k in range(8):
        o = ((k >> 0) & 1, (k >> 1) & 1, (k >> 2) & 1); h = _p[_p[_p[(i[:, 0]+o[0]) & 255]+((i[:, 1]+o[1]) & 255)]+((i[:, 2]+o[2]) & 255)]; g = _g[h]
        d = g[:, 0]*(f[:, 0]-o[0])+g[:, 1]*(f[:, 1]-o[1])+g[:, 2]*(f[:, 2]-o[2]); r = r+d*(w[:, 0] if o[0] else 1-w[:, 0])*(w[:, 1] if o[1] else 1-w[:, 1])*(w[:, 2] if o[2] else 1-w[:, 2])
    return r*1.55
def n3(a, b, c): return noise(np.stack(np.broadcast_arrays(a, b, c), 1).astype(F))
# ---------------------------------------------------------------- the skeleton, her left side; the right is its mirror
def along(a, d, l): return ar(*(np.array(a)+np.array(d)/np.linalg.norm(d)*l))
J = dict(pelvis=ar(-.5, 0, 97), spine1=ar(0, 0, 105), spine2=ar(.3, 0, 114), chest=ar(0, 0, 124), neck=ar(-1, 0, 146), head=ar(.3, 0, 152), clav=ar(.5, 2.5, 143), sho=ar(-.8, 18.3, 140.6), hip=ar(-.5, 9, 92), knee=ar(1.4, 10, 50.2), ank=ar(-2, 10.8, 10.8), toe=ar(11.3, 11.9, 3.6))
UP_, FO_ = ar(-.04, .743, -.669), ar(.20, .715, -.67); J["elb"] = along(J["sho"], UP_, 28.8); J["wri"] = along(J["elb"], FO_, 25.0)
HA = unit(ar(.13, .70, -.70)); HT = unit(ar(1, 0, 0)-HA*HA[0]); HN = np.cross(HA, HT).astype(F); HN = HN if HN[1] < 0 else -HN  # hand: along the fingers, towards the thumb, out of the palm
def hp(a, t, n): return (J["wri"]+HA*a+HT*t+HN*n).astype(F)
FING = dict(index=((8.9, 3.70, .05), (4.3, 2.6, 2.1), 2.5, 1.13), middle=((9.25, 1.24, -.12), (4.7, 2.9, 2.2), .6, 1.15), ring=((8.85, -1.24, 0), (4.4, 2.8, 2.2), -1.6, 1.11), little=((8.1, -3.62, .30), (3.5, 2.2, 2.0), -4, 1.02))
FJ = {}
for n_, (b_, l_, sp, r_) in FING.items():  # slightly bent, slightly spread
    q = [ar(*b_)]; an = math.radians(10)
    for L_ in l_: d = ar(math.cos(an)*math.cos(math.radians(sp)), math.sin(math.radians(sp)), math.sin(an)); q.append(q[-1]+d*L_); an += math.radians(11)
    FJ[n_] = [hp(*p) for p in q]
FJ["thumb"] = [hp(*p) for p in ((2.0, 2.3, .9), (5.4, 4.5, 2.1), (8.3, 5.7, 2.9), (10.9, 6.3, 3.4))]; FR = {**{k: v[3] for k, v in FING.items()}, "thumb": 1.30}
BONES = [("pelvis", None, "pelvis"), ("spine1", "pelvis", "spine1"), ("spine2", "spine1", "spine2"), ("chest", "spine2", "chest"), ("neck", "chest", "neck"), ("head", "neck", "head")]
for s_ in "lr":
    e = "_"+s_; BONES += [("clav"+e, "chest", "clav"), ("sho"+e, "clav"+e, "sho"), ("uarm"+e, "clav"+e, "sho"), ("uarmtw"+e, "uarm"+e, "um"), ("elbow"+e, "uarm"+e, "elb"), ("farm"+e, "uarm"+e, "elb"), ("farm1"+e, "farm"+e, "f1"), ("farm2"+e, "farm"+e, "f2"), ("hand"+e, "farm"+e, "wri")]
    for n_ in FJ: BONES += [(f"{n_}{i+1}{e}", f"{n_}{i}{e}" if i else "hand"+e, (n_, i)) for i in range(3)]
    BONES += [("butt"+e, "pelvis", "hip"), ("thigh"+e, "pelvis", "hip"), ("knee"+e, "thigh"+e, "knee"), ("shin"+e, "thigh"+e, "knee"), ("foot"+e, "shin"+e, "ank"), ("toe"+e, "foot"+e, "toe")]
J["um"] = mix(J["sho"], J["elb"], .6); J["f1"] = mix(J["elb"], J["wri"], .45); J["f2"] = mix(J["elb"], J["wri"], .85)
BI = {b[0]: i for i, b in enumerate(BONES)}
def rest(name):
    b = BONES[BI[name]][2]; p = FJ[b[0]][b[1]] if isinstance(b, tuple) else J[b]; return p*ar(1, -1, 1) if name.endswith("_r") else p
REST = np.array([rest(b[0]) for b in BONES], F)
# ---------------------------------------------------------------- limbs: a point's place along a chain, round it, and its distance from the axis
def chain(P, pts, front):  # s: cm along the chain, a: angle round it, 0 at the front, + towards her outside; r: from the axis
    best = None; at = 0
    for i, (p, q) in enumerate(zip(pts, pts[1:])):
        d = q-p; L = np.linalg.norm(d); d = d/L; v = P-p; t = v@d; lo = -1e9 if i == 0 else 0; hi = 1e9 if i == len(pts)-2 else L; tc = np.clip(t, lo, hi); c = v-tc[:, None]*d; r = np.sqrt((c*c).sum(1)); ok = r if best is None else np.where(r < best[0], r, best[0])
        f = unit(front-d*(front@d)); o = np.cross(d, f); o = o if o[1] > 0 or abs(o[1]) < .3 and o[2] > 0 else -o; a = np.arctan2(c@o, c@f)
        if best is None: best = [r, tc+at, a]
        else: w = r < best[0]; best = [ok, np.where(w, tc+at, best[1]), np.where(w, a, best[2])]
        at += L
    return best[1], best[2], best[0]
FX = ar(1, 0, 0); ARMP = [J["sho"], J["elb"], J["wri"]]; LEGP = [J["hip"], J["knee"], J["ank"]]; LA = 28.8; LL = float(np.linalg.norm(J["knee"]-J["hip"])); LT = LL+float(np.linalg.norm(J["ank"]-J["knee"]))
ARMR = [(-4, 5.8), (0, 6.5), (4, 6.6), (8, 6.05), (14, 5.35), (20, 5.0), (26, 4.6), (28.8, 4.55), (32, 4.75), (36, 4.65), (42, 4.05), (48, 3.45), (54, 3.2)]
LEGR = [(-4, 9.4), (0, 10.0), (5, 10.4), (12, 10.1), (20, 9.2), (30, 7.9), (37, 6.95), (42, 6.6), (47, 6.25), (54, 6.1), (62, 5.5), (70, 4.45), (77, 4.1), (84, 4.2)]
TORS = [(78, 13, 8.4, -.6), (84, 15.6, 10.0, -.8), (89, 16.9, 11.0, -1.0), (94, 16.5, 10.8, -.7), (100, 14.6, 9.7, -.1), (105, 12.6, 9.0, .3), (109.5, 12.0, 8.9, .4), (115, 12.8, 9.5, .5), (121, 14.3, 10.5, .5), (127, 15.4, 11.0, .3), (132, 15.8, 10.8, -.1), (137, 15.2, 9.9, -.6), (141, 13.1, 8.7, -1.0), (144, 10.2, 8.2, -1.0), (147, 9.4, 8.4, -.4), (152, 9.2, 8.4, 0), (158, 9.2, 8.4, 0)]
_z = [t[0] for t in TORS]
def torso(P):
    z = P[:, 2]; rx = np.interp(z, _z, [t[2] for t in TORS]).astype(F); ry = np.interp(z, _z, [t[1] for t in TORS]).astype(F); ox = np.interp(z, _z, [t[3] for t in TORS]).astype(F); e = 2.0+.55*bump(z, 130, 14)+.25*bump(z, 95, 10); x, y = P[:, 0]-ox, P[:, 1]
    q = (np.abs(x)/rx)**e+(np.abs(y)/ry)**e; k = np.maximum(q, 1e-6)**(1/e); gx = np.abs(x)**(e-1)/rx**e; gy = np.abs(y)**(e-1)/ry**e; g = np.sqrt(gx*gx+gy*gy)*np.maximum(q, 1e-6)**(1/e-1); d = (k-1)/np.maximum(g, 1e-4); d = np.where(k < .5, -np.minimum(rx, ry)*(1-k), d); d = np.clip(d, -12, 60)
    d = np.maximum(np.maximum(d, z-149), 80-z); return d.astype(F), np.arctan2(y, x)
def blob(P, c, r): q = (P-ar(*c))/ar(*r); k0 = np.sqrt((q*q).sum(1)); q2 = (P-ar(*c))/(ar(*r)**2); k1 = np.sqrt((q2*q2).sum(1)); return k0*(k0-1)/np.maximum(k1, 1e-5)
def body0(P, parts=False):  # the body in its suit without a single fold
    M = P*ar(1, 1, 1); M = np.stack((P[:, 0], np.abs(P[:, 1]), P[:, 2]), 1); dt, ph = torso(M); dt = smin(dt, blob(M, (5.2, 6.6, 127.5), (6.0, 5.6, 6.2)), 3.2); dt = smin(dt, blob(M, (-5.6, 7.6, 88.5), (7.2, 7.8, 8.4)), 4); dt = smin(dt, blob(M, (-5.8, 8.6, 132), (5.4, 6.6, 9)), 4)
    s, a, r = chain(M, ARMP, FX); c = np.cos(a); fl = tab(s, ARMR)+.45*bump(s, 13, 7)*c-.05*c+.35*bump(s, 15, 8)*-c+.35*bump(s, 34, 5)*np.sin(a)**2; da = r-fl; da = np.maximum(da, s-(LA+24.6))
    bl = np.sqrt(((M-J["sho"])**2).sum(1)); da = np.where(s < 0, bl-6.6, da)  # the sleeve starts as a ball about the joint, so however the arm turns the outline stays
    dt = smin(dt, blob(M, tuple(J["sho"]+ar(-.2, -3.2, -.4)), (5.8, 5.9, 5.8)), 4)  # the trunk's own shoulder, inside that ball
    u, b, q = chain(M, LEGP, FX); c = np.cos(b); lg = tab(u, LEGR)+.75*bump(u, 17, 12)*c+.35*bump(u, 24, 10)*-c+1.15*bump(u, 54.5, 8)*-c-.35*bump(u, 58, 12)*c+.35*bump(u, 41, 3.5)*c; dl = q-lg; dl = np.maximum(dl, u-(LT-1.5))
    # crotch: legs meet the hips in a soft join, and each other in a tight one
    d = smin(dt, dl, 4.2); trap = blob(M, (-2.6, 10.0, 141.3), (4.2, 8.6, 3.2)); d = np.maximum(smin(d, trap, 4), P[:, 2]-149)
    return (d, dt, da, dl, s, a, u, b, M, ph) if parts else d
# ---------------------------------------------------------------- folds that change the outline. All of it in cm, + is out
def ridge(x): return 1-2*np.abs(x)
def pleats(x, n): t = np.abs(np.sin(math.pi*x*n)); return t**.62-.62
def wrap(x): return (x+math.pi) % (2*math.pi)-math.pi
def rolls(s, a, L, wob, k=1.):  # soft rolls of cloth across a limb, each one put where it belongs: (place along, middle round it, half width, height, how far round, slant)
    h = np.zeros(len(s), F)
    for s0, a0, w, am, ex, sl in L: d = wrap(a-a0); q = (s-s0-sl*np.sin(d)-.8*wob)/w; h += am*k*ss(ex, ex*.25, np.abs(d))*(np.exp(-q*q)-.60*np.exp(-((q-1.75)/.85)**2)-.38*np.exp(-((q+1.7)/.95)**2))
    return h
PI = math.pi
ARMF = [(LA-3.3, .0, 1.15, .50, 1.75, .5), (LA+3.0, .1, 1.1, .46, 1.7, -.5), (LA-7.6, .3, 1.3, .30, 1.5, 1.1), (18.0, 1.9, 1.4, .20, 1.3, -.9), (LA+8.0, -.3, 1.2, .24, 1.5, -.9), (LA+12.0, 2.2, 1.2, .18, 1.5, .8), (LA+15.8, .2, .95, .30, 2.6, .35)]
LEGF = [(LL-3.9, PI, 1.6, .62, 1.7, .5), (LL+3.4, PI, 1.5, .58, 1.7, -.4), (LL-9.6, 2.8, 1.7, .36, 1.4, 1.5), (3.0, -.25, 1.5, .95, 1.35, -2.2), (6.4, -.1, 1.4, .80, 1.25, -2.4), (9.6, .1, 1.3, .55, 1.2, -2.4), (2.6, PI, 1.4, .70, 1.0, 1.4), (6.2, 2.9, 1.4, .85, 1.0, 1.6), (9.8, 2.7, 1.3, .75, 1.0, 1.6), (25, -1.9, 1.8, .22, 1.0, -1.4), (LL+13.6, PI, 1.4, .26, 1.7, .8), (LL+18.6, .4, 1.15, .38, 2.9, -.4)]
TORF = [(96.5, .3, 1.7, .34, 1.1, .8), (90.5, PI, 1.9, .30, 1.0, .0), (117.5, .9, 1.4, .26, .9, 1.4), (117, -.8, 1.4, .24, .9, -1.2), (121, 2.4, 1.5, .28, .8, 1.5), (121, -2.4, 1.5, .28, .8, -1.5), (130.5, 1.15, 1.4, .36, .7, 2.2), (130.5, -1.15, 1.4, .36, .7, -2.2), (126.5, 1.3, 1.3, .24, .6, 2.0), (126.5, -1.3, 1.3, .24, .6, -2.0)]
HEM = 13.2
def shorts(M, dt, dl, u, b): return mix(12*np.ones(len(M), F), HEM+.8*np.cos(b)-u, ss(1.0, -1.5, dl-dt))  # cm above the hem of the outer hip layer
SCYE = unit(ar(.22, .86, -.46))  # which way the bearing at the shoulder faces
def big(P, q, sl=0.):
    d, dt, da, dl, s, a, u, b, M, ph = q; arm = np.full(len(P), sl, F); z = P[:, 2]; leg = ss(1.4, -1.2, dl-dt)*ss(95, 90, z)*(1-arm); leg = np.maximum(leg, z < 80); tor = (1-arm)*(1-leg); side = np.where(P[:, 1] > 0, 0., 31.7).astype(F); wob = n3(P[:, 0]*.11+side, P[:, 1]*.11, z*.11); vary = 1+.55*n3(P[:, 0]*.05+side+4, P[:, 1]*.05, z*.05); h = np.zeros(len(P), F)
    ex = .5-.5*np.cos(a); e0 = s-LA; win = ss(-7.0, -5.6, e0)*ss(6.6, 5.2, e0); h += arm*win*pleats((e0+.55*np.cos(a)*np.abs(e0)*.25)/2.05, 1)*.46*ss(.36, .66, ex)
    win = ss(2.2, 3.0, s)*ss(11.4, 10.6, s); h += arm*win*(pleats((s-2.6)/2.1, 1)*.46+.10)  # the shoulder's own folds, all the way round
    win = ss(14.2, 14.9, u)*ss(21.4, 20.7, u); h += leg*win*(pleats((u-14.6)/2.05, 1)*.40+.10)  # and the hip's, under the hem
    pk = np.minimum(np.minimum(u-23.0, 33.2-u), 5.0-np.abs(wrap(b-PI*.42))*tab(u, LEGR)); h += leg*(.75*ss(0, .55, pk)+.22*ss(0, .25, np.minimum(pk+.25, 26.2-u))*(u < 26.4))  # a pocket on each thigh, with a flap
    kx = .5+.5*np.cos(b); k0 = u-LL; win = ss(-7.8, -6.2, k0)*ss(7.4, 5.8, k0); h += leg*win*ss(.40, .70, kx)*pleats(k0/2.5, 1)*.52
    sd = np.abs(np.sin(ph)); win = ss(106.0, 107.6, z)*ss(116.0, 114.4, z); h += tor*win*ss(.25, .60, sd)*pleats((z-106)/2.45, 1)*.18
    j = np.where(P[:, 1] > 0, 1, 0); h += arm*np.where(j, rolls(s, a, ARMF, wob), rolls(s+.9, a+.22, ARMF, wob))*vary*.75; h += leg*np.where(j, rolls(u, b, LEGF, wob), rolls(u-1.0, b+.2, LEGF, wob))*vary*ss(0, 3, u)*np.where(u < 12, .85, .75); h += tor*rolls(z, ph, TORF, wob)*vary*.6*ss(130, 122, z)
    h += .13*n3(P[:, 0]*.13+side+7, P[:, 1]*.13, z*.13)*ss(147, 142, z); hem = shorts(M, dt, dl, u, b); h += .34*ss(-.05, .28, hem)*ss(103.6, 103.0, z)*(1-arm)*(1+.25*bump(hem, .7, .5)); return h-1.0*ss(30.6, 29.0, z)
def body(P): q = body0(P, True); return q[0]-big(P, q)
def sleeve(P): q = body0(P, True); return np.maximum(q[2]-big(P, q, 1.), -(q[4]+9.))
# ---------------------------------------------------------------- glove and boot, each a skin of its own
def hloc(M): v = M-J["wri"]; return v@HA, v@HT, v@HN
GP = [(-8.2, 4.35, 4.05), (-6.5, 4.15, 3.85), (-3.0, 3.65, 3.35), (-.8, 3.35, 2.95), (.8, 3.35, 2.6), (3, 4.2, 2.3), (6, 4.95, 2.05), (8.6, 5.05, 1.70), (9.6, 4.85, 1.45)]
def fchain(M, n): return chain(M, FJ[n], HN)
def hand0(M, parts=False):
    x, t, n = hloc(M); w = np.interp(x, [g[0] for g in GP], [g[1] for g in GP]).astype(F); h = np.interp(x, [g[0] for g in GP], [g[2] for g in GP]).astype(F); e = 2.2+.5*ss(1, 6, x); nn = n-.12*ss(2, 8, x); q = (np.abs(t)/w)**e+(np.abs(nn)/h)**e; k = np.maximum(q, 1e-6)**(1/e); d = (k-1)*np.minimum(w, h)*np.where(k > 1, 1.0, 1); d = np.maximum(np.maximum(d, x-9.3), -8.2-x)
    d = smin(d, blob(M, tuple(hp(3.6, 2.5, 1.15)), (2.9, 2.2, 2.2)), 1.2); d = smin(d, blob(M, tuple(hp(4.2, -2.9, .9)), (3.0, 1.9, 2.0)), 1.2); fs = {}
    for f in FJ: s, a, r = fchain(M, f); L = sum(float(np.linalg.norm(q-p)) for p, q in zip(FJ[f], FJ[f][1:])); l1_ = float(np.linalg.norm(FJ[f][1]-FJ[f][0])); R = FR[f]*(1.0-.03*np.clip(s/L, 0, 1))+.05*ss(L-2.7, L-2.4, s); cap_ = L+.15-FR[f]*.93; over = np.maximum(s-cap_, 0); df = np.sqrt(np.maximum(r, 0)**2+over**2)-R; df = np.where(s < -1.5, 9, df); fs[f] = (df, s, a, L); d = smin(d, df, 1.6 if f == "thumb" else .20)
    return (d, x, t, n, fs) if parts else d
def hbig(M, q):
    d, x, t, n, fs = q; h = np.zeros(len(M), F)
    for f, (df, s, a, L) in fs.items():
        w = (df < .35)*1.; l1 = float(np.linalg.norm(FJ[f][1]-FJ[f][0])); l2 = l1+float(np.linalg.norm(FJ[f][2]-FJ[f][1])); bk = ss(.1, .6, -np.cos(a))
        for l in (l1, l2): h += w*bk*ss(1.25, .95, np.abs(s-l))*pleats((s-l)/.80+.5, 1)*.07; h -= w*bump(s, l, .16)*ss(.1, .6, np.cos(a))*.10
    bk = ss(.0, 1.2, -n); h += bk*ss(3.0, 3.6, x)*ss(8.4, 7.6, x)*.16*ss(3.9, 3.3, np.abs(t)); h += ss(-5.7, -5.2, x)*ss(-1.3, -1.8, x)*(pleats((x+5.6)/1.35, 1)*.26+.05); h += .10*ss(-1.05, -.85, x)*ss(.95, .75, x); return h
def hand(P): M = np.stack((P[:, 0], np.abs(P[:, 1]), P[:, 2]), 1); q = hand0(M, True); return q[0]-hbig(M, q)
FD = unit((J["toe"]-J["ank"])*ar(1, 1, 0)); FS = ar(-FD[1], FD[0], 0)
def floc(M): v = M-J["ank"]*ar(1, 1, 0); return v@FD, v@FS, M[:, 2]
def boot0(M, parts=False):
    x, y, z = floc(M); d = blob(M, tuple(J["ank"]*ar(1, 1, 0)+FD*-3.0+ar(0, 0, 5.4)), (4.6, 4.0, 5.0))
    top = np.interp(x, [-6, 0, 5, 9, 13, 17, 20], [9, 10.5, 9.4, 7.8, 6.6, 5.8, 5.0]).astype(F); w = np.interp(x, [-7, -3, 2, 7, 12, 16, 19.5], [3.0, 3.7, 3.8, 4.4, 5.0, 4.6, 3.4]).astype(F); cz = (top+1.2)/2; hz = (top-1.2)/2; yy = y+.35*ss(6, 18, x); q = (np.abs(yy)/w)**2.5+(np.abs(z-cz)/hz)**2.3; k = np.maximum(q, 1e-6)**(1/2.4); f = (k-1)*np.minimum(w, hz); f = smin(np.maximum(np.maximum(f, x-17.2), -5.8-x), blob(M, tuple(J["ank"]*ar(1, 1, 0)+FD*15.2+ar(0, 0, 3.7)+FS*-.3), (5.2, 4.5, 2.75)), 1.5); d = smin(d, f, 2.5)
    u, b, r = chain(M, [J["knee"], J["ank"]], FX); sh = r-(np.interp(u, [18, 22, 28, 34, 40, 46], [5.95, 5.6, 5.2, 4.95, 4.75, 4.6]).astype(F)-.5*bump(u, 27, 8)*np.cos(b)+.4*bump(u, 24, 7)*-np.cos(b)); sh = np.maximum(sh, np.maximum(u-41, 20.5-u)); d = smin(d, sh, 3.0); d = np.maximum(d, 1.4-z); return (d, x, y, z, u, b) if parts else d
def bbig(M, q):
    d, x, y, z, u, b = q; h = pleats((u-29.5)/1.9, 1)*.30*ss(29.4, 30.4, u)*ss(38.9, 37.9, u)*ss(-.1, .5, np.cos(b))*(z > 9.4); h -= .30*bump(u, 34, 2.2)*ss(.2, .7, -np.cos(b))*np.abs(np.cos(math.pi*u/2.2))**4; g = n3(x*.22, y*.22, z*.3); h += .06*g*ss(4.2, 6, z); h += .22*ss(4.3, 4.0, z)+.18*ss(20.2, 20.6, u)*ss(23.4, 23.0, u); return h
def boot(P): M = np.stack((P[:, 0], np.abs(P[:, 1]), P[:, 2]), 1); q = boot0(M, True); return q[0]-bbig(M, q)
# ---------------------------------------------------------------- from a field to a mesh
def batched(f, P, n=400000): return np.concatenate([f(P[i:i+n]) for i in range(0, len(P), n)])
def grad(f, P, e=.06): I = np.eye(3, dtype=F)*e; c = [ar(1, 1, 1), ar(1, -1, -1), ar(-1, 1, -1), ar(-1, -1, 1)]; return unit(sum(k*batched(f, P+k*e)[:, None] for k in c))
def solid(f, lo, hi, vox, tris, keep=None):
    import openvdb
    lo, hi = ar(*lo), ar(*hi); n = np.ceil((hi-lo)/vox).astype(int); g = [lo[i]+np.arange(n[i], dtype=F)*vox for i in range(3)]; X = np.stack(np.meshgrid(*g, indexing="ij"), -1).reshape(-1, 3).astype(F); D = np.full(len(X), 9., F)
    c = max(4, int(round(1.8/vox))); idx = np.arange(len(X)).reshape(n); cs = idx[::c, ::c, ::c].ravel(); dc = batched(f, X[cs]); big_ = np.repeat(np.repeat(np.repeat(dc.reshape(idx[::c, ::c, ::c].shape), c, 0), c, 1), c, 2)[:n[0], :n[1], :n[2]].ravel(); near = np.abs(big_) < c*vox*2.6+1.2; D = np.where(big_ > 0, 9., -9.).astype(F); i = np.nonzero(near)[0]; D[i] = batched(f, X[i])
    G_ = openvdb.FloatGrid(9.); G_.copyFromArray(np.clip(D, -9, 9).reshape(n)); v, q = G_.convertToQuads(isovalue=0); v = v.astype(F)*vox+lo; me = bpy.data.meshes.new("s"); me.from_pydata(v.tolist(), [], q.tolist()); me.update(); o = bpy.data.objects.new("s", me); bpy.context.scene.collection.objects.link(o); raw = len(q)*2
    m = o.modifiers.new("d", "DECIMATE"); m.ratio = min(1, tris/raw); m2 = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o); bm = bmesh.new(); bm.from_mesh(m2); bmesh.ops.triangulate(bm, faces=bm.faces); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.01)
    seen_ = set(); isl = []  # specks go
    for v0 in bm.verts:
        if v0 in seen_: continue
        st = [v0]; seen_.add(v0); I_ = []
        while st:
            a = st.pop(); I_.append(a)
            for e in a.link_edges: b = e.other_vert(a); (b not in seen_) and (seen_.add(b), st.append(b))
        isl.append(I_)
    m_ = max(len(i) for i in isl); bmesh.ops.delete(bm, geom=[v for i in isl if len(i) < m_*.2 for v in i], context="VERTS"); bm.verts.index_update(); v = np.array([x.co for x in bm.verts], F); t = np.array([[x.index for x in f_.verts] for f_ in bm.faces]); bm.free()
    for _ in range(3): d = batched(f, v); nn = grad(f, v); v = v-nn*np.clip(d, -.2, .2)[:, None]
    fn = np.cross(v[t[:, 1]]-v[t[:, 0]], v[t[:, 2]]-v[t[:, 0]]); nn = grad(f, v)
    if (fn*nn[t[:, 0]]).sum(1).mean() < 0: t = t[:, ::-1]
    return v, t
def trim(v, t, keep):  # drop faces that nobody can see: inside a cuff, a boot, the helmet
    k = keep(v); t = t[k[t].any(1)]; u = np.unique(t); m = np.full(len(v), -1); m[u] = np.arange(len(u)); return v[u], m[t]
def mirror(v, t): return v*ar(1, -1, 1), t[:, ::-1]
# ---------------------------------------------------------------- hard parts and webbing
WHITE, GREY, RUBBER, ORANGE, WEB, ALU, SHELL, PLATE, SOLE, STEEL, GLASS, INK, VISOR = range(13)
class Kit:
    def __init__(s): s.v = []; s.f = []; s.mid = []; s.aux = []; s.w = []; s.n = 0; s.g = []; s.group = 0
    def add(s, v, faces, mid, bone, aux=None):  # bone: a name, or None for whatever the cloth under it does
        v = np.asarray(v, F).reshape(-1, 3); s.v.append(v); s.f += [[i+s.n for i in f] for f in faces]; s.mid += [mid]*len(faces) if np.isscalar(mid) else list(mid); s.aux.append(np.zeros((len(v), 2), F) if aux is None else np.asarray(aux, F)); s.w += [bone]*len(v); s.n += len(v); s.g += [s.group]*len(faces)
    def both(s, v, faces, mid, bone, aux=None): s.add(v, faces, mid, bone+"_l" if bone else None, aux); s.add(np.asarray(v)*ar(1, -1, 1), [f[::-1] for f in faces], mid, bone+"_r" if bone else None, aux)
def frame(x, z): x = unit(ar(*x)); y = unit(np.cross(ar(*z), x)); return np.stack((x, y, np.cross(x, y)), 1)  # columns: x, y, z
def lathe(prof, n=48, at=(0, 0, 0), R=None, close=False):  # (height, radius) round z, from the bottom out, up and in
    v = []; m = len(prof); th = np.arange(n)/n*2*math.pi
    for z, r in prof: v += [(r*math.cos(t), r*math.sin(t), z) for t in th]
    v = np.array(v, F); f = [[i*n+j, i*n+(j+1) % n, (i+1)*n+(j+1) % n, (i+1)*n+j] for i in range(m-1) for j in range(n)]; f += [list(range(n))[::-1], [(m-1)*n+j for j in range(n)]] if not close else [[(m-1)*n+j, (m-1)*n+(j+1) % n, (j+1) % n, j] for j in range(n)]; return (v@(np.eye(3, dtype=F) if R is None else R).T+ar(*at)), f
def rbox(c, s, r, seg=3, R=None, taper=None, cut=None):  # a block with rounded edges
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts: v.co = V([v.co[i]*s[i] for i in range(3)])
    if r > 0: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=r, segments=seg, profile=.5, affect="EDGES")
    for ax, st in (cut or ()):  # enough rows to bend
        for q in np.arange(-s[ax]/2+st, s[ax]/2-st*.4, st): bmesh.ops.bisect_plane(bm, geom=bm.verts[:]+bm.edges[:]+bm.faces[:], plane_co=V([q if i == ax else 0 for i in range(3)]), plane_no=V([1. if i == ax else 0 for i in range(3)]))
    v = np.array([q.co for q in bm.verts], F); bm.verts.index_update(); f = [[q.index for q in p.verts] for p in bm.faces]; bm.free(); v = taper(v) if taper else v; return v@(np.eye(3, dtype=F) if R is None else R).T+ar(*c), f
def spline(pts, step=1.):
    P = [ar(*p) for p in pts]; P = [2*P[0]-P[1]]+P+[2*P[-1]-P[-2]]; Q = []
    for a, b, c, d in zip(P, P[1:], P[2:], P[3:]): n = max(2, int(np.linalg.norm(c-b)/step)); t = np.arange(n)[:, None]/n; Q.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    return np.concatenate(Q+[P[-2][None]]).astype(F)
def tube(pts, r, n=14, rib=0, step=.8):  # a hose; rib: how deep its hoops are
    Q = spline(pts, step); T_ = unit(np.gradient(Q, axis=0)); u = unit(np.cross(T_[0], ar(.3, .2, 1))); v = []; aux = []; L = np.concatenate(([0], np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))))
    for i, (q, t) in enumerate(zip(Q, T_)): u = unit(u-t*(u@t)); w = np.cross(t, u); v += [q+(u*math.cos(k/n*2*math.pi)+w*math.sin(k/n*2*math.pi))*r for k in range(n)]; aux += [(L[i], k/n) for k in range(n)]
    f = [[i*n+j, i*n+(j+1) % n, (i+1)*n+(j+1) % n, (i+1)*n+j] for i in range(len(Q)-1) for j in range(n)]; return np.array(v), f+[list(range(n))[::-1], [(len(Q)-1)*n+j for j in range(n)]], np.array(aux)
def ring(R0, r, at, X, n=40, m=10, sq=1., bar=None):  # a steel ring, or a D when bar is where its flat side lies
    v = []
    for i in range(n):
        t = i/n*2*math.pi; p = np.array([math.cos(t)*R0, math.sin(t)*R0*sq, 0]); 
        if bar is not None: p[1] = max(p[1], bar)
        for k in range(m): a = k/m*2*math.pi; d = np.array([math.cos(t), math.sin(t), 0]); v.append(p+d*math.cos(a)*r+np.array([0, 0, math.sin(a)*r]))
    f = [[i*m+k, ((i+1) % n)*m+k, ((i+1) % n)*m+(k+1) % m, i*m+(k+1) % m] for i in range(n) for k in range(m)]; return np.array(v, F)@X.T+ar(*at), f
def build_kit(bv, bt):
    K = Kit(); bvh = BVHTree.FromPolygons([V(p) for p in bv], [tuple(int(i) for i in t) for t in bt]); hit = lambda p: bvh.find_nearest(V(p))
    def web(pts, w, lift=.10, th=.26, mid=WEB, stretch=True, closed=False, up=None):  # flat webbing pulled over the cloth. It lies on the high folds
        Q = spline(pts, .8); no = []
        for _ in range(3):
            for i, q in enumerate(Q): p, nn, *_ = hit(q); Q[i] = np.array(p, F)+np.array(nn, F)*.1
        no = np.array([hit(q)[1] for q in Q], F)
        for _ in range(16): Q2 = Q.copy(); Q2[1:-1] = Q[:-2]*.25+Q[1:-1]*.5+Q[2:]*.25; no[1:-1] = no[:-2]*.25+no[1:-1]*.5+no[2:]*.25; no = unit(no); d = ((Q-Q2)*no).sum(1); Q = Q2+no*np.maximum(d, 0)[:, None]*.9
        T_ = unit(np.gradient(Q, axis=0)); no = unit(no-T_*(no*T_).sum(1)[:, None]); S_ = np.cross(T_, no); L = np.concatenate(([0], np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1)))); CS = ((-1, -.2), (-1, .6), (-.94, 1), (-.5, 1.12), (0, 1.15), (.5, 1.12), (.94, 1), (1, .6), (1, -.2)); m = len(CS); v = []; aux = []; E_ = np.array([[float((np.array(hit(q+s_*k*w/2)[0], F)-q)@n_) for k in (-1, 0, 1)] for q, n_, s_ in zip(Q, no, S_)]); E_ = np.clip(E_, -1.0, .55)
        for _ in range(8): E_[1:-1] = E_[:-2]*.25+E_[1:-1]*.5+E_[2:]*.25
        for q, n_, s_, l, e_ in zip(Q, no, S_, L, E_):  # the edges bend down with the cloth, as far as webbing will
            for a, b in CS: g = np.interp(a, (-1, 0, 1), e_); v.append(q+s_*a*w/2+n_*(g*.75+lift+b*th)); aux.append((l, a))
        f = [[i*m+k, i*m+k+1, (i+1)*m+k+1, (i+1)*m+k] for i in range(len(Q)-1) for k in range(m-1)]; f += [[k for k in range(m)][::-1], [(len(Q)-1)*m+k for k in range(m)]]; f = [q[::-1] for q in f] if False else f; v = np.array(v, F); a_, b_, c_ = v[f[4][0]], v[f[4][1]], v[f[4][2]]; f = f if np.cross(b_-a_, c_-b_)@no[0] > 0 else [q[::-1] for q in f]; return v, f, np.array(aux)
    def buckle(at, along_, w=5.4, l=3.4, bone=None, t=.42):  # a flat steel slider: two slots and a bar
        p, n_, *_ = hit(at); n_ = np.array(n_, F); X = frame(along_, n_); c = np.array(p, F)+n_*.62
        for s in (-1, 0, 1): v, f = rbox(c+X[:, 0]*s*(l/2-.35), (.62, w, t), .14, 2, X); K.add(v, f, STEEL, bone)
        for s in (-1, 1): v, f = rbox(c+X[:, 1]*s*(w/2-.3), (l, .6, t), .14, 2, X); K.add(v, f, STEEL, bone)
    side = lambda q: (q[0]*ar(1, -1, 1), [x[::-1] for x in q[1]], q[2])
    W = web([(-12.5, 9.6, 140), (-8, 12.4, 144), (-1.5, 13.6, 146), (5, 12.9, 142.5), (9.4, 11.2, 135), (11.6, 9.6, 128), (12, 8.0, 122.5), (11.5, 6.6, 118)], 3.9, .34)
    for q in (W, side(W)): K.add(q[0], q[1], WEB, None, q[2])
    W = web([(-9, 13, 121), (-3, 15.4, 121.5), (4, 14.6, 121.2), (9, 11, 120.3), (11.6, 6.6, 119.2)], 3.2)
    for q in (W, side(W)): K.add(q[0], q[1], WEB, None, q[2])
    v, f = lathe([(-1.5, 12.2), (-1.5, 13.0), (-1.25, 13.3), (-.25, 13.3), (-.12, 13.12), (.12, 13.12), (.25, 13.3), (1.25, 13.3), (1.5, 13.0), (1.5, 12.2)], 72, (0, 0, 0), None, True); an = np.arctan2(v[:, 1], v[:, 0]); A_ = np.linspace(-math.pi, math.pi, 181).astype(F); RR = np.linspace(6, 22, 161).astype(F); Q_ = np.stack((np.cos(A_)[:, None]*RR, np.sin(A_)[:, None]*RR, np.full((181, 161), 104.4, F)), -1).reshape(-1, 3).astype(F); rb = RR[np.argmax(body0(Q_).reshape(181, 161) > 0, 1)]; rb = np.interp(an, A_, np.convolve(np.pad(rb, 6, "wrap"), np.ones(13)/13, "valid")); rl = np.hypot(v[:, 0], v[:, 1]); v = np.stack((np.cos(an)*(rb+rl-12.15), np.sin(an)*(rb+rl-12.15), v[:, 2]+104.4), 1).astype(F); K.add(v, f, ALU, "spine1"); zz = lambda t: 100.2-1.0*math.cos(t); W = web([(13.6*math.cos(t), 16.8*math.sin(t), zz(t)) for t in np.linspace(0, 2*math.pi, 25)], 4.8, .12, .34); K.add(W[0], W[1], WEB, None, W[2])
    W = web([(11.8, 0, 100.4), (11.6, 0, 104.4), (11.4, 0, 110), (12, 0, 116)], 4.0); K.add(W[0], W[1], WEB, None, W[2])
    for y in (1, -1): buckle((10.0, 10.8*y, 133.0), (.4, -.25*y, -1), 5.0, 3.2); buckle((3.5, 15*y, 100.2), (-1, .4*y, 0), 6.0, 3.6)
    p, n_, *_ = hit((12, 0, 100)); p = np.array(p, F); X = frame((0, 1, 0), (0, 0, 1)); v, f = rbox(p+ar(.75, 0, 0), (1.3, 6.2, 5.6), .35, 3); K.add(v, f, STEEL, "pelvis"); v, f = ring(2.5, .42, p+ar(2.35, 0, -2.6), np.stack((ar(0, 1, 0), unit(ar(.55, 0, -.84)), np.cross(ar(0, 1, 0), unit(ar(.55, 0, -.84)))), 1).astype(F), bar=-1.7); K.add(v, f, STEEL, "pelvis"); v, f = rbox(p+ar(1.75, 0, -1.1), (.9, 3.2, 1.0), .25, 2); K.add(v, f, STEEL, "pelvis")
    K.group = 1  # what stays behind when she sits in the cab
    # the pack: a flat shell that follows her back, a radiator on it, rails at the sides
    def tp(v): z = v[:, 2]/24; v[:, 1] *= 1-.13*ss(.2, 1, z)-.10*ss(-.3, -1, z); v[:, 0] += .9*(z**2)*(v[:, 0] < 0)+.026*v[:, 1]**2; return v
    C = ar(-16.2, 0, 124.5); v, f = rbox(C, (9.2, 30, 48), 2.3, 4, taper=tp, cut=((1, 3.7), (2, 6))); K.add(v, f, SHELL, "chest"); v, f = rbox(C+ar(-4.75, 0, 3.4), (.9, 22, 31), .40, 2, cut=((1, 3.7), (2, 6)), taper=lambda v: v+np.stack((.026*v[:, 1]**2+.35*(v[:, 2]/24)**2, 0*v[:, 1], 0*v[:, 1]), 1)); K.add(v, f, PLATE, "chest")
    for i in range(9): v, f = rbox(C+ar(-5.15, 0, -8.6+i*2.95), (.6, 19.5, .7), .2, 1, cut=((1, 3.9),), taper=lambda v: v+np.stack((.026*v[:, 1]**2, 0*v[:, 1], 0*v[:, 1]), 1)); K.add(v, f, PLATE, "chest")
    v, f = rbox(C+ar(-4.55, 0, -17.6), (1.0, 15.5, 6.4), .4, 2, cut=((1, 3.1),), taper=lambda v: v+np.stack((.026*v[:, 1]**2, 0*v[:, 1], 0*v[:, 1]), 1)); K.add(v, f, SHELL, "chest"); v, f = rbox(C+ar(-5.15, 0, -14.9), (.25, 13, .8), .1, 1, cut=((1, 3.2),), taper=lambda v: v+np.stack((.026*v[:, 1]**2, 0*v[:, 1], 0*v[:, 1]), 1)); K.add(v, f, ORANGE, "chest")
    for y in (-1, 1):
        q = tube([(-16.6, y*15.2, 104.5), (-17.2, y*15.6, 112), (-17.4, y*15.3, 126), (-16.6, y*14.2, 139), (-15.2, y*13, 144.6)], .62, 12); K.add(q[0], q[1], ALU, "chest", q[2])
        for z in (110, 124, 137): v, f = rbox((-16.9, y*(15.0-.5*(z > 130)), z), (2.2, 1.3, 1.5), .3, 2); K.add(v, f, PLATE, "chest")
        q = tube([(-13.5, y*8, 146.5), (-15.5, y*6.5, 149.2), (-16, 0, 150.1)] if y > 0 else [(-16, 0, 150.1), (-15.5, -6.5, 149.2), (-13.5, -8, 146.5)], .55, 10); K.add(q[0], q[1], RUBBER, "chest", q[2])
        h = [(-13.5, y*12.8, 108.5), (-10, y*16.2, 108.8), (-3, y*18.0, 110.5), (5, y*16.6, 112.4), (11, y*11.6, 114.2), (13.2, y*6.9, 115.4)]; h = [tuple(np.array(p_)) for p_ in h]; q = tube(h, 1.0, 14, step=1.4); K.add(q[0], q[1], RUBBER, "spine2", q[2]+ar(1000, 0))
        d = unit(ar(*h[-1])-ar(*h[-2])); v, f = lathe([(-2.4, 1.02), (-2.3, 1.32), (-.5, 1.32), (-.4, 1.5), (.7, 1.5), (.8, 1.2)], 24, h[-1], frame(np.cross(d, ar(0, 0, 1)), d)); K.add(v, f, ALU, "spine2")
    K.group = 0
    # the box on her chest: a gauge, two valves, the feeds
    CX = ar(13.0, 0, 117.6); v, f = rbox(CX, (3.4, 12.4, 8.0), .9, 4, frame((1, 0, .10), (0, 0, 1)), lambda v: v-np.stack((.030*v[:, 1]**2, 0*v[:, 1], 0*v[:, 1]), 1)); K.add(v, f, SHELL, "spine2"); v, f = rbox(CX+ar(1.55, 0, .3), (.5, 10.4, 6.2), .2, 2, frame((1, 0, .10), (0, 0, 1)), lambda v: v-np.stack((.030*v[:, 1]**2, 0*v[:, 1], 0*v[:, 1]), 1)); K.add(v, f, PLATE, "spine2")
    Q_ = frame((0, 1, 0), (1, 0, .1)); v, f = lathe([(0, 1.75), (.55, 1.75), (.62, 1.62), (.45, 1.5), (.42, 0.01)], 36, CX+ar(1.7, 2.7, .7), Q_); K.add(v, f, STEEL, "spine2"); v, f = lathe([(.44, 1.46), (.5, 1.40), (.52, .01)], 30, CX+ar(1.7, 2.7, .7), Q_); K.add(v, f, GLASS, "spine2")
    for y, z, r, m in ((-1.6, 1.7, .85, ORANGE), (-4.0, 1.7, .72, PLATE), (-2.8, -1.4, 1.0, ALU)): v, f = lathe([(0, r), (.9, r), (1.0, r*.86), (1.0, 0.01)], 20, CX+ar(1.7-.03*y*y, y, z), Q_); v = v+(v-(CX+ar(1.7, y, z)))*0; K.add(v, f, m, "spine2")
    # neck: a soft gaiter, a ring, a clamp. The helmet turns with her head
    tl = frame((1, 0, -.12), (0, 0, 1)); v, f = lathe([(-6.6, 11.6), (-6.0, 11.0), (-5.6, 10.6), (-5.0, 11.1), (-4.4, 10.7), (-3.8, 11.2), (-3.2, 10.8), (-2.6, 11.3), (-2.0, 11.0), (-1.4, 11.2)], 64, (.4, 0, 149.0), tl, True); f = f[:-64]; K.add(v, f, RUBBER, "gaiter")
    v, f = lathe([(-1.7, 11.0), (-1.7, 12.0), (-1.4, 12.25), (-.2, 12.25), (.0, 12.05), (.25, 12.05), (.4, 12.3), (1.2, 12.3), (1.5, 12.0), (1.5, 11.0)], 72, (.4, 0, 149.0), tl, True); K.add(v, f, ALU, "neck")
    for t in (.75, -.75, 2.4, -2.4): v, f = rbox(ar(.4, 0, 149.0)+tl@ar(12.4*math.cos(t), 12.4*math.sin(t), -.3), (.9, 2.6, 1.7), .2, 2, tl@np.array(Matrix.Rotation(t, 3, "Z"), F)); K.add(v, f, STEEL, "neck")
    # the helmet: rings round the line of sight. A visor, its seal, a raised frame, the shell
    C = ar(1.0, 0, 162.0); ax = unit(ar(1, 0, -.05)); uy = ar(0, 1, 0); uz = np.cross(ax, uy); n = 96; th = np.arange(n)/n*2*math.pi; ct, st = np.cos(th), np.sin(th); ph_b = (np.abs(ct/math.radians(81))**2.7+np.abs(st/np.where(st > 0, math.radians(47), math.radians(43)))**2.7)**(-1/2.7)
    def surf(ph, k=1., inset=0.):
        d = ax*np.cos(ph)[:, None]+(uy*ct[:, None]+uz*st[:, None])*np.sin(ph)[:, None]; rad = ar(1, 1, 1)*np.stack((np.where(d[:, 0] > 0, 13.9, 14.1), np.full(n, 12.3), np.where(d[:, 2] > 0, 13.6, 13.2)), 1); e = 2.28; R = (np.abs(d/rad)**e).sum(1)**(-1/e); q = C+d*(R*k-inset)[:, None]; lo = 150.0-.12*(q[:, 0]-.4); q[:, 2] = np.where(q[:, 2] < lo, lo+(q[:, 2]-lo)*.05, q[:, 2]); return q
    def rings(R_, mid, cap0=False, cap1=False): v = np.concatenate(R_); f = [[i*n+j, (i+1)*n+j, (i+1)*n+(j+1) % n, i*n+(j+1) % n] for i in range(len(R_)-1) for j in range(n)]; K.add(v, f+([[(len(R_)-1)*n+j for j in range(n)][::-1]] if cap1 else [])+([list(range(n))] if cap0 else []), mid, "head")
    rings([surf(ph_b*k, 1, .55) for k in (.004, .08, .16, .24, .32, .40, .48, .56, .64, .72, .80, .88, .95, 1.03)], VISOR, True); g = math.radians(1)
    rings([surf(ph_b+g*a, 1, b) for a, b in ((-1.6, .75), (-1.6, .30), (-1.1, .16), (.4, .16), (.8, .5))], RUBBER)
    rings([surf(ph_b+g*a, 1, b) for a, b in ((.4, .7), (.5, .0), (.8, -.32), (1.4, -.48), (4.2, -.50), (5.4, -.40), (6.6, -.10), (7.2, .03), (7.6, .03))], SHELL)
    end = math.pi-.02; rings([surf(np.minimum(ph_b+g*7.3+(end-ph_b-g*7.3)*t, end)) for t in np.linspace(0, 1, 26)], SHELL, False, True)
    for y in (-1, 1):
        o = ar(2.2, y*12.1, 161.0); X = frame((0, y, 0), (0, 0, 1)); X = np.stack((X[:, 1], X[:, 2], X[:, 0]), 1); v, f = lathe([(-1, 2.3), (.45, 2.3), (.65, 2.1), (.65, 1.15), (.95, 1.05), (.95, .01)], 36, o, X); K.add(v, f, PLATE, "head")
        d = unit(ar(1, 0, -.05)); o = ar(4.4, y*10.0, 170.3); X = frame(d, (0, -y*.62, .78)); v, f = rbox(o, (6.4, 2.7, 2.0), .85, 4, X); K.add(v, f, SHELL, "head"); v, f = lathe([(0, .74), (.14, .74), (.18, .62), (.05, .52), (.05, .01)], 24, o+d*3.18, frame(np.cross(ar(0, 1, 0), d), d)); K.add(v, f, GLASS, "head")
    # arms and boots
    fa = unit(FO_); a0 = np.cross(fa, ar(1, 0, 0)); v, f = lathe([(-1.5, 3.9), (-1.5, 4.35), (-1.2, 4.62), (-.2, 4.62), (-.05, 4.45), (.15, 4.45), (.3, 4.7), (1.2, 4.7), (1.5, 4.4), (1.5, 3.8)], 48, J["wri"]-fa*7.6, frame(a0, fa), True); K.both(v, f, ALU, "farm2")
    v, f = lathe([(-1.0, 5.6), (-1.0, 7.35), (-.75, 7.62), (-.12, 7.62), (.0, 7.46), (.14, 7.46), (.26, 7.66), (.85, 7.66), (1.1, 7.4), (1.1, 5.6)], 64, J["sho"]+SCYE*1.2, frame(ar(1, 0, .1), SCYE), True); K.both(v, f, ALU, "sho")
    v, f = lathe([(1.0, 5.6), (1.0, 7.25), (1.5, 7.45), (2.0, 7.2), (2.0, 5.6)], 64, J["sho"]+SCYE*1.2, frame(ar(1, 0, .1), SCYE), True); K.both(v, f, RUBBER, "sho")
    lx = unit(J["knee"]-J["hip"]); lf = unit(FX-lx*lx[0]); lo = np.cross(lx, lf); lo = lo if lo[1] > 0 else -lo; W = web([tuple(J["hip"]+lx*(13.2-2.6*math.cos(t-.9))+lf*math.cos(t)*13+lo*math.sin(t)*13) for t in np.linspace(0, 2*math.pi, 25)], 3.6, .12, .30)
    for q in (W, side(W)): K.add(q[0], q[1], WEB, None, q[2])
    for y in (1, -1): buckle(tuple((J["hip"]+lx*12.2+lf*9.5+lo*4)*ar(1, y, 1)), tuple(lo*ar(1, y, 1)), 4.6, 3.2)
    out = unit(np.cross(fa, ar(1, 0, 0))); out = out if out[2] > 0 else -out; out = unit(out+ar(-.25, 0, 0)); X = frame(fa, out); o = mix(J["elb"], J["wri"], .42)+out*4.9; v, f = rbox(o, (6.8, 4.6, 1.3), .4, 3, X); K.add(v, f, PLATE, "farm1_l"); v, f = rbox(o+out*.62, (5.6, 3.5, .2), .08, 1, X); K.add(v, f, GLASS, "farm1_l")
    xs = np.concatenate((np.linspace(-7.1, -5, 5), np.linspace(-4, 17, 15), np.linspace(18, 20.1, 6))); ws = np.interp(xs, [-7.1, -6.5, -5, -3, 2, 7, 12, 16, 18.5, 19.6, 20.1], [.2, 2.2, 3.4, 4.0, 3.9, 4.5, 5.25, 5.0, 3.6, 2.0, .2]); O_ = [(x, w-.35*ss(6, 18, x)) for x, w in zip(xs, ws)]+[(x, -w-.35*ss(6, 18, x)) for x, w in zip(xs[::-1], ws[::-1])]; m = len(O_)
    def sole(z, k, rise=0): return np.array([J["ank"]*ar(1, 1, 0)+FD*(6.4+(x-6.4)*k)+FS*(y*k)+ar(0, 0, z+rise*ss(13, 20, x)) for x, y in O_])
    R_ = [sole(*q) for q in ((.55, .93, .7), (.75, .97, .7), (1.7, 1.0, .75), (2.05, 1.0, .8), (2.15, .985, .8), (2.75, .985, .85), (3.0, .95, .8))]; v = np.concatenate(R_); f = [[i*m+j, i*m+(j+1) % m, (i+1)*m+(j+1) % m, (i+1)*m+j] for i in range(len(R_)-1) for j in range(m)]+[[j for j in range(m)][::-1], [(len(R_)-1)*m+j for j in range(m)]]; vol = np.cross(v[f[2][1]]-v[f[2][0]], v[f[2][2]]-v[f[2][1]])@(v[f[2][0]]-v.mean(0)); f = f if vol > 0 else [q[::-1] for q in f]; wt = ["toe" if (p-J["ank"])@FD > 14 else "foot" for p in v]
    n0 = K.n; K.both(v, f, SOLE, "sole")
    for x in np.arange(-5.4, 19, 2.15):  # what bites the ground: two rows of lugs and a bar at the instep
        w = float(np.interp(x, xs, ws)); 
        for y in ((-.52, .52) if not 1 < x < 5 else ()): v, f = rbox(J["ank"]*ar(1, 1, 0)+FD*x+FS*(y*w*.93-.35*ss(6, 18, x))+ar(0, 0, .42+.75*ss(13, 20, x)), (1.35, w*.80, .75), .14, 1, frame(FD+FS*.35*np.sign(y)*(1 if x > 3 else -1), (0, 0, 1))); K.both(v, f, SOLE, "sole")
    v, f = rbox(ar(1.6, -18.9, 91.5), (3.8, 1.5, 15.5), .5, 3, frame((1, -.02, .10), (0, 0, 1))); K.add(v, f, RUBBER, "butt_r"); v, f = rbox(ar(2.1, -18.9, 98.0), (4.4, 2.0, 1.6), .35, 2, frame((1, -.02, .10), (0, 0, 1))); K.add(v, f, STEEL, "butt_r"); K.sheath = ar(2.4, -19.0, 98.8)
    return K
def lettering(K, bvh_):  # her name on the chest strap's patch and on the pack, set in the game's own typeface
    font = bpy.data.fonts.load(str(ROOT/"Game/Content/Fonts/Barlow-Medium.ttf"))
    def text(s, size): c = bpy.data.curves.new("t", "FONT"); c.body = s; c.font = font; c.size = size; c.align_x = "CENTER"; c.align_y = "CENTER"; c.resolution_u = 3; c.space_character = 1.12; o = bpy.data.objects.new("t", c); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o); return np.array([v.co for v in me.vertices], F), [list(p.vertices) for p in me.polygons]
    v, f = text("NIEMI", 3.3); w = np.stack((np.full(len(v), -21.32)+.026*v[:, 0]**2, -v[:, 0], 106.1+v[:, 1]), 1); K.group = 1; K.add(w, f, INK, "chest"); K.group = 0
    return K
# ---------------------------------------------------------------- which bone moves what
def hats(s, kn):  # kn: (place, bone) along a limb; between two of them the pull is shared
    W = np.zeros((len(s), len(BONES)), F); x = [k[0] for k in kn]; i = np.clip(np.searchsorted(x, s)-1, 0, len(kn)-2); a = np.array(x, F)[i]; b = np.array(x, F)[i+1]; t = np.clip((s-a)/(b-a), 0, 1); t = t*t*(3-2*t); ids = np.array([BI[k[1]] for k in kn]); r = np.arange(len(s)); np.add.at(W, (r, ids[i]), 1-t); np.add.at(W, (r, ids[i+1]), t); return W
def weigh_sleeve(P):  # nothing here hangs on her chest
    q = body0(P, True); s = q[4]; W = np.zeros((len(P), len(BONES)), F)
    for e, g in (("_l", P[:, 1] >= 0), ("_r", P[:, 1] < 0)): W += g[:, None]*hats(s, [(-30, "sho"+e), (2.2, "sho"+e), (10.8, "uarm"+e), (15, "uarm"+e), (22, "uarmtw"+e), (25.0, "uarmtw"+e), (28.8, "elbow"+e), (32.6, "farm"+e), (35, "farm"+e), (42, "farm1"+e), (49, "farm2"+e), (56, "farm2"+e)])
    return W
def weigh_body(P):
    d, dt, da, dl, s, a, u, b, M, ph = body0(P, True); z = P[:, 2]; T_ = hats(z, [(95, "pelvis"), (103, "pelvis"), (109.5, "spine1"), (117, "spine2"), (126, "chest"), (146, "chest"), (152, "neck"), (160, "head")]); R = np.zeros_like(T_)
    for e, g in (("_l", P[:, 1] >= 0), ("_r", P[:, 1] < 0)):
        g_ = g[:, None].astype(F); c = np.maximum(ss(5, 13, M[:, 1])*ss(127, 139, z)*.85, ss(10.5, 6.8, np.sqrt(((M-J["sho"])**2).sum(1)))); t = T_*(1-c)[:, None]; t[:, BI["clav"+e]] += c
        leg = hats(u, [(-6, "pelvis"), (1.5, "butt"+e), (9, "thigh"+e), (36.5, "thigh"+e), (41.8, "knee"+e), (47, "shin"+e), (74, "shin"+e), (81, "foot"+e)]); wl = (ss(3.6, -3.6, dl-dt)*ss(97, 91, z))[:, None]; wl = np.maximum(wl, ss(84, 79, z)[:, None])
        R += g_*(t*(1-wl)+leg*wl)
    return R/R.sum(1, keepdims=True)
def weigh_hand(P, e):  # left hand's own place
    M = P*ar(1, 1 if e == "_l" else -1, 1); d, x, t, n, fs = hand0(M, True); W = hats(x, [(-9, "farm2"+e), (-4.0, "farm2"+e), (1.0, "hand"+e), (30, "hand"+e)]); D = np.stack([np.where(s < -1.2, 9, df) for f, (df, s, a, L) in fs.items()], 1); ft = np.exp(-np.maximum(D, 0)*5); names = list(fs)
    best = D.argmin(1)
    for i, f in enumerate(names):
        df, s, a, L = fs[f]; l1 = float(np.linalg.norm(FJ[f][1]-FJ[f][0])); l2 = l1+float(np.linalg.norm(FJ[f][2]-FJ[f][1])); k = .75; H = hats(s, [(-.9 if f != "thumb" else -1.0, "hand"+e), (1.0 if f != "thumb" else 2.0, f+"1"+e), (l1-k, f+"1"+e), (l1+k, f+"2"+e), (l2-k, f+"2"+e), (l2+k, f+"3"+e), (l2+9, f+"3"+e)]); g = ((best == i)*ss(.7, .2, df))[:, None]; W = W*(1-g)+H*g
    return W/W.sum(1, keepdims=True)
def weigh_boot(P, e): M = P*ar(1, 1 if e == "_l" else -1, 1); d, x, y, z, u, b = boot0(M, True); W = hats(-z, [(-24, "shin"+e), (-16, "shin"+e), (-9.5, "foot"+e), (5, "foot"+e)]); t = (ss(11.2, 15.2, x)*ss(9, 7, z))[:, None]; q = np.zeros_like(W); q[:, BI["toe"+e]] = 1; return W*(1-t)+q*t
def smooth_w(W, t, n=4):
    e = np.unique(np.sort(np.concatenate((t[:, :2], t[:, 1:], t[:, ::2])), 1), axis=0); c = np.bincount(e.ravel(), minlength=len(W))[:, None].astype(F)
    for _ in range(n): S_ = np.zeros_like(W); np.add.at(S_, e[:, 0], W[e[:, 1]]); np.add.at(S_, e[:, 1], W[e[:, 0]]); W = W*.5+S_/np.maximum(c, 1)*.5
    return W
def four(W):  # at most four bones a point
    i = np.argsort(W, 1)[:, :-4]; W = W.copy(); np.put_along_axis(W, i, 0, 1); W[W < .01] = 0; return W/W.sum(1, keepdims=True)
# ---------------------------------------------------------------- posing: the same sums as Pose() in Story.cpp. Every bone gets a turn R and the place its joint goes to
def rx(t, k): return np.array(Matrix.Rotation(math.radians(t), 3, k), F)
def half(A_, B_, t=.5): return np.array(Matrix(A_.tolist()).to_quaternion().slerp(Matrix(B_.tolist()).to_quaternion(), t).to_matrix(), F)
def base(z, x): z = unit(z); x = unit(x-z*(x@z)); return np.stack((x, np.cross(z, x), z), 1)
def twist(d, t): return np.array(Matrix.Rotation(t, 3, V(d.tolist())), F)
def roll_of(R, d): q = Matrix(R.tolist()).to_quaternion(); t = 2*math.atan2(q.x*d[0]+q.y*d[1]+q.z*d[2], q.w); return (t+math.pi) % (2*math.pi)-math.pi  # how far R turns about d
CURL = dict(open=[(8, 10, 6)]*4+[(6, 4, 4)], relax=[(24, 30, 20), (28, 34, 22), (32, 38, 24), (36, 40, 26), (8, 10, 12)], rope=[(36, 93, 25), (60, 96, 28), (68, 89, 38), (67, 72, 38), (32, 38, 40)], stick=[(48, 74, 40), (52, 78, 42), (55, 80, 42), (58, 76, 40), (14, 22, 26)])
GRIPAT = ar(8.1, 0, 2.75)  # where a line lies in the closed hand: along the fingers, towards the thumb, out of the palm
def reach(p, e, sg, T, C, r, ha, ht, hn):  # the shoulder goes with the hand: up when it is overhead, forward when it is out in front
    H = p["hand"+e]; go = H["grip"]-H["R"]@(ha*GRIPAT[0]+ht*GRIPAT[1]+hn*GRIPAT[2])-(T[BI["chest"]]+C@(r("uarm"+e)-r("chest"))); L = float(np.linalg.norm(go)); far = ease(.70, 1.12, L/53.8); d = C.T@go/L; return 23*far*ease(-.1, .9, d[2])+7*ease(0, 1, d[2]), 17*far*min(1., max(-.5, float(d[0])))
def solve(p):
    n = len(BONES); R = np.tile(np.eye(3, dtype=F), (n, 1, 1)); T = np.zeros((n, 3), F); r = lambda b: REST[BI[b]]
    def put(b, R_, at): R[BI[b]] = R_; T[BI[b]] = at
    def hang(b, par): return T[BI[par]]+R[BI[par]]@(r(b)-r(par))
    P0 = p.get("rot", np.eye(3, dtype=F)); put("pelvis", P0, p.get("at", r("pelvis"))); be = p.get("bend", (0, 0, 0))
    for b, par, k in (("spine1", "pelvis", .30), ("spine2", "spine1", .36), ("chest", "spine2", .34)): put(b, R[BI[par]]@rx(be[2]*k, "Z")@rx(be[1]*k, "X")@rx(be[0]*k, "Y"), hang(b, par))
    he = p.get("head", (0, 0, 0)); put("neck", R[BI["chest"]]@rx(he[1]*.4, "Z")@rx(he[0]*.4, "Y")@rx(he[2]*.4, "X"), hang("neck", "chest")); put("head", R[BI["chest"]]@rx(he[1], "Z")@rx(he[0], "Y")@rx(he[2], "X"), hang("head", "neck")); C = R[BI["chest"]]
    for e, sg in (("_l", 1), ("_r", -1)):
        m = ar(1, sg, 1); S0, E0, W0 = r("sho"+e), r("elbow"+e), r("hand"+e); ha, ht, hn = HA*m, HT*m, HN*m; up, pr = p.get("clav"+e, (0, 0)) if not p.get("auto") else reach(p, e, sg, T, C, r, ha, ht, hn); put("clav"+e, C@rx(-pr*sg*-1, "Z")@rx(up*sg, "X"), hang("clav"+e, "chest")); sh = hang("sho"+e, "clav"+e); H = p.get("hand"+e)
        if H is None: H = dict(R=None)
        Lu, Lf = np.linalg.norm(E0-S0), np.linalg.norm(W0-E0); Rh = H.get("R")
        if "grip" in H: wr = H["grip"]-Rh@(ha*GRIPAT[0]+ht*GRIPAT[1]+hn*GRIPAT[2])
        else: wr = H.get("wrist", T[BI["chest"]]+C@(W0-r("chest")))
        v = wr-sh; L = float(np.linalg.norm(v)); L_ = min(max(L, 16.), Lu+Lf-.15); d = v/L; x = (Lu*Lu-Lf*Lf+L_*L_)/(2*L_); pole = C@ar(*H["pole"])*1. if "pole" in H else C@ar(-.6, sg*.7, -.6); pole = unit(pole-d*(pole@d)); el = sh+d*x+pole*math.sqrt(max(0, Lu*Lu-x*x)); wr = sh+d*L_
        u0, f0 = unit(E0-S0), unit(W0-E0); u, f = unit(el-sh), unit(wr-el); h0 = unit(np.cross(u0, f0)); h = unit(np.cross(u, f)) if L_ < Lu+Lf-.3 else unit(np.cross(-pole, d))*1.; h = unit(np.cross(d, -pole)) if h@np.cross(d, -pole) == 0 else h; h = h if h@np.cross(d, -pole)*(1) > 0 else -h
        Ru = base(u, h)@base(u0, h0).T; Rf = base(f, h)@base(f0, h0).T; Rh = Rf if Rh is None else Rh; Rc = R[BI["clav"+e]]; tw = roll_of(Rc.T@Ru, u0); tw = max(-2.6, min(2.6, tw))
        put("uarm"+e, Ru@twist(u0, -tw*.55), sh); put("uarmtw"+e, Ru, sh+u*Lu*.6); put("sho"+e, half(Rc, Ru@twist(u0, -tw*.8)), sh); put("elbow"+e, half(Ru, Rf), el); put("farm"+e, Rf, el); ro = roll_of(Rf.T@Rh, f0); put("farm1"+e, Rf@twist(f0, ro*.45), el+f*Lf*.45); put("farm2"+e, Rf@twist(f0, ro*.88), el+f*Lf*.85); put("hand"+e, Rh, wr)
        cu = CURL[p.get("curl"+e, "relax")] if isinstance(p.get("curl"+e, "relax"), str) else p["curl"+e]
        for i, fn in enumerate(FJ):
            Q = Rh; ax = unit(np.cross(HA, HN))*m*sg
            if fn == "thumb": q = unit(FJ["thumb"][1]-FJ["thumb"][0]); ax = unit(np.cross(q, unit(-HT*.75+HN*.55)))*m*sg
            for k in range(3): b = f"{fn}{k+1}{e}"; Q = Q@twist(ax, math.radians(cu[i][k])); put(b, Q, hang(b, f"{fn}{k}{e}" if k else "hand"+e))
        S0, E0, W0 = r("thigh"+e), r("knee"+e), r("foot"+e); hj = hang("thigh"+e, "pelvis"); Fo = p.get("foot"+e, dict(at=T[BI["pelvis"]]+P0@(W0-r("pelvis")))); an = Fo["at"]; Lu, Lf = np.linalg.norm(E0-S0), np.linalg.norm(W0-E0); v = an-hj; L = float(np.linalg.norm(v)); L_ = min(max(L, 20.), Lu+Lf-.1); d = v/L; x = (Lu*Lu-Lf*Lf+L_*L_)/(2*L_); pole = P0@ar(*Fo.get("pole", (1, sg*.12, 0))); pole = unit(pole-d*(pole@d)); kn = hj+d*x+pole*math.sqrt(max(0, Lu*Lu-x*x)); an = hj+d*L_
        u0, f0, u, f = unit(E0-S0), unit(W0-E0), unit(kn-hj), unit(an-kn); h0 = ar(0, 1, 0); h = unit(np.cross(d, pole)); h = h if h@(P0@ar(0, 1, 0)) > 0 else -h; Ru = base(u, h)@base(u0, h0).T; Rf = base(f, h)@base(f0, h0).T; put("thigh"+e, Ru, hj); put("butt"+e, half(P0, Ru), hj); put("knee"+e, half(Ru, Rf), kn); put("shin"+e, Rf, kn); Rt = Fo.get("R", Rf@rx(Fo.get("tip", 0), "Y")); put("foot"+e, Rt, an); put("toe"+e, Rt@rx(-Fo.get("toe", 0), "Y"), hang("toe"+e, "foot"+e))
    return R, T
def skin(v, W, R, T): i = np.argsort(-W, 1)[:, :4]; w = np.take_along_axis(W, i, 1); o = 0
def skin(v, W, R, T, N_=None):
    i = np.argsort(-W, 1)[:, :4]; w = np.take_along_axis(W, i, 1); o = np.zeros_like(v); nn = np.zeros_like(v)
    for k in range(4): b = i[:, k]; o += w[:, k:k+1]*(np.einsum("nij,nj->ni", R[b], v-REST[b])+T[b]); nn += w[:, k:k+1]*np.einsum("nij,nj->ni", R[b], N_) if N_ is not None else 0
    return (o, unit(nn)) if N_ is not None else o
def rope_hand(e, bar, palm):  # her hand round a line that runs along `bar` (towards the thumb), its palm facing `palm`
    m = ar(1, 1 if e == "_l" else -1, 1); t, n = HT*m, HN*m; return (base(unit(bar), palm)@base(t, n).T).astype(F)
def ease(a, b, x): x = min(1., max(0., (x-a)/(b-a))); return x*x*(3-2*x)
LEAD, STR, LAP, LINE, SWAY, PALM, SLANT = 29., 42., .22, 41., 4.5, 42., 18.  # Climb() in Story.cpp has the same seven: how far above her shoulders she takes hold, how far each pull carries her, how long both hands hold, how far off the line runs, how far a loaded hand draws it in, how far the palm faces her, how much the line slants through the fist
POLE = (-.45, .62, -.70)
def slant(e, p, d): s = 1 if e == "_l" else -1; p, d = math.radians(p), math.radians(d); f = ar(math.cos(p), -s*math.sin(p), 0); return rope_hand(e, ar(0, 0, 1)*math.cos(d)-f*math.sin(d), ar(-math.sin(p), -s*math.cos(p), 0))
def climb(q):  # hand over hand, q: in pulls. The same sums as Climb() in Story.cpp, with the line up the z axis
    cy = 2*math.pi*(q-.42); at = STR*(q-.085*math.sin(cy)); sn = math.sin
    p = dict(rot=rx(3+3.2*sn(cy-.9), "Y"), bend=(-2+2*sn(cy-.4), 3*sn(PI*q), -7*sn(PI*q)), head=(-14, 0, 0), foot_l=dict(at=ar(-24+5*sn(cy-1.9), 10.5, 22+3.5*sn(cy-1.5)), tip=30+8*sn(cy-2.7)), foot_r=dict(at=ar(-14+6*sn(cy-3.2), -11.5, 14+3.5*sn(cy-2.9)), tip=25+9*sn(cy-4.0)), auto=True)
    for k, e in enumerate(("_l", "_r")):
        n = math.floor(q); n -= (n & 1) != k; on = q-n; s = -1 if k else 1; t = min(1., max(0., (on-1-LAP)/(1-LAP))); go = .5*t*t*(3-2*t)+.5*t*t*t*(t*(t*6-15)+10); off = sn(PI*t)**1.2; g = STR*(n+2*go); load = ease(0, .35, on)*(1-ease(.98, 1+LAP, on)); fist = 1-.92*ease(0, .16, t)*(1-ease(.84, 1, t))
        z = 141+LEAD+g-at; grip = ar(LINE-SWAY*load+1.0*off, s*7.0*off, z); hi = ease(125, 165, z); p["hand"+e] = dict(R=slant(e, PALM, SLANT+7*off), grip=grip, pole=(POLE[0], s*(POLE[1]-.12*hi), POLE[2]-.15*hi), loose=.25*off); p["curl"+e] = [[u+(v-u)*fist for u, v in zip(a, b)] for a, b in zip(CURL["open"], CURL["rope"])]
    return p
def poses():
    I = np.eye(3, dtype=F); out = {"rest": {}}
    out["climb"] = dict(bend=(10, 0, 8), head=(-34, 0, 0), clav_l=(22, 6), clav_r=(0, 8), hand_l=dict(R=rope_hand("_l", ar(0, 0, 1), ar(.30, -1, 0)), grip=ar(38, 3, 176), pole=(-.1, .8, -.5)), hand_r=dict(R=rope_hand("_r", ar(0, 0, 1), ar(.30, 1, 0)), grip=ar(38, 3, 128), pole=(-.3, -.8, -.6)), curl_l="rope", curl_r="rope", foot_l=dict(at=ar(-24, 11, 22), tip=32), foot_r=dict(at=ar(-34, -11, 32), tip=36))
    for i in range(8): out["c%d" % i] = climb(2+i/4)
    out["over"] = dict(clav_l=(34, 0), hand_l=dict(R=rope_hand("_l", ar(0, 0, 1), ar(.2, -1, 0)), grip=ar(14, 22, 202), pole=(.2, 1, -.1)), curl_l="open", hand_r=dict(wrist=ar(26, -12, 108), R=None), curl_r="rope")
    s = {}; X = np.array([[-1, 0, 0], [0, -1, 0], [0, 0, 1]], F)
    for e, sg in (("_l", 1), ("_r", -1)): s["hand"+e] = dict(R=rope_hand(e, ar(.10, 0, 1), ar(.25, -sg, 0)), grip=ar(47.5, 23*sg, 111.5), pole=(-.35, sg*.75, -.8)); s["curl"+e] = "stick"; s["foot"+e] = dict(at=ar(57.0, 16.5*sg, 59.5), tip=0, R=rx(-14, "Y")@rx(sg*5, "Z"), pole=(.5, sg*.10, .8)); s["clav"+e] = (0, 6)
    out["seat"] = dict(at=ar(-.5, 0, 97.5), rot=rx(-10, "Y"), bend=(14, 0, 0), head=(-4, 0, 0), **s); return out
# ---------------------------------------------------------------- the maps are worked out texel by texel, in the place each texel has on her at rest
def draw(uv, tris, size):  # which triangle, and where in it
    I_ = np.full((size, size), -1, np.int32); B_ = np.zeros((size, size, 3), F); p = uv*size-.5
    for k, t in enumerate(tris):
        a, b, c = p[t[0]], p[t[1]], p[t[2]]; x0, y0 = np.maximum(np.floor(np.minimum(np.minimum(a, b), c)).astype(int), 0); x1, y1 = np.minimum(np.ceil(np.maximum(np.maximum(a, b), c)).astype(int), size-1)
        if x1 < x0 or y1 < y0: continue
        X, Y = np.meshgrid(np.arange(x0, x1+1), np.arange(y0, y1+1)); D = (b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1])
        if abs(D) < 1e-9: continue
        w1 = ((X-a[0])*(c[1]-a[1])-(c[0]-a[0])*(Y-a[1]))/D; w2 = ((b[0]-a[0])*(Y-a[1])-(X-a[0])*(b[1]-a[1]))/D; w0 = 1-w1-w2; e = -.02; g = (w0 >= e) & (w1 >= e) & (w2 >= e)
        if g.any(): I_[Y[g], X[g]] = k; B_[Y[g], X[g]] = np.stack((w0[g], w1[g], w2[g]), 1)
    return I_, B_
def spread(img, mask, n=12):  # the colours run on past the edge of each island
    img = img.copy(); m = mask.copy()
    for _ in range(n):
        s = np.zeros_like(img); c = np.zeros(m.shape, F)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)): mm = np.roll(m, (dy, dx), (0, 1)); s += np.roll(img, (dy, dx), (0, 1))*mm[..., None]; c += mm
        g = (~m) & (c > 0); img[g] = s[g]/c[g][:, None]; m |= g
    return img
def save(name, a, linear=False):
    h, w = a.shape[:2]; im = bpy.data.images.new(name, w, h, alpha=False); im.colorspace_settings.name = "Non-Color"; px = np.ones((h, w, 4), F); px[..., :a.shape[2]] = np.clip(a, 0, 1); im.pixels.foreach_set(px.ravel()); im.filepath_raw = str(OUT/(name+".png")); im.file_format = "PNG"; im.save(); return im
def srgb(c): c = np.clip(c, 0, 1); return np.where(c < .0031308, c*12.92, 1.055*c**(1/2.4)-.055)
def seam(d, w=1.): return -.055*np.exp(-(d/(.075*w))**2)+.030*np.exp(-((np.abs(d)-.19*w)/(.11*w))**2)
def stitch(d, l, off=.42, pitch=.34): t = np.exp(-((np.abs(d)-off)/.05)**2)*ss(.0, .12, np.abs((l/pitch) % 1-.5)-.12); return -.016*np.exp(-((np.abs(d)-off)/.10)**2)+.030*t, t
def edge(s, up=.07): return up*ss(-.02, .10, s)
def paint_sleeve(P): return paint_body(P, True)
def paint_body(P, sl=False):  # -> fine height, finish, how much thread shows
    d, dt, da, dl, s, a, u, b, M, ph = body0(P, True); z, y = P[:, 2], P[:, 1]; N_ = len(P); code = np.full(N_, WHITE, np.int8); h = np.zeros(N_, F); th = np.zeros(N_, F); arm = np.full(N_, sl); leg = ~arm & (dl < dt) & (z < 95) | (z < 80); tor = ~arm & ~leg; r_a = tab(s, ARMR); r_l = tab(u, LEGR); w_ = wrap; hem = shorts(M, dt, dl, u, b)
    def panel(on, sd, c, up=.07):  # sd: cm inside the panel's edge
        nonlocal h, code, th
        near = on & (np.abs(sd) < 3); h = h+np.where(on, edge(sd, up)+seam(sd, .8), 0); code[on & (sd > 0)] = c; k, t = stitch(sd-.0, L_, .40); g = on & (sd > 0) & (sd < .8); h = h+np.where(g, k, 0); th = np.maximum(th, np.where(g, t, 0))
    def line(on, d_):
        nonlocal h, th
        k, t = stitch(d_, L_); h = h+np.where(on, seam(d_)+k, 0); th = np.maximum(th, np.where(on, t, 0))
    round_ = lambda dx, dy, r: r-np.sqrt(np.maximum(r-dx, 0)**2+np.maximum(r-dy, 0)**2)-np.maximum(-np.minimum(dx, dy), 0)*0+np.minimum(np.minimum(dx, dy)-r, 0)*0
    round_all = lambda on, x0, x1, c: panel(on, np.minimum(u-x0, x1-u) if c == 1 else np.minimum(s-x0, x1-s), GREY)
    # sleeves
    e0 = s-LA; L_ = np.where(arm, s, np.where(leg, u, z)); L_ = L_+.0; half_w = (np.abs(w_(a-math.pi)))*r_a
    aw = a*r_a; Lr = aw; keep = L_; L_ = Lr; round_all(arm, LA-7.6, LA+7.2, 0); L_ = keep
    L_ = aw; round_all(arm, -30, 11.8, 0); L_ = keep; panel(arm & (s < LA-8.2) & (s > 13.2), 1.7-np.abs(w_(a+math.pi/2))*r_a, GREY, .03); line(arm & (np.abs(e0) > 7.4) & (s > 12.6), w_(a-math.pi*.42)*r_a); L_ = Lr; line(arm, s-(LA+8.6)); L_ = keep
    if True: on = arm & (y > 0); L_ = Lr; panel(on, 1.05-np.abs(s-15.8), ORANGE, .05); L_ = keep
    # trousers
    k0 = u-LL; bw = b*r_l; L_ = bw; round_all(leg, LL-8.4, LL+8.0, 1); L_ = keep; L_ = bw; round_all(leg, 12.6, 21.9, 1); L_ = keep; line(leg & (np.abs(k0) > 8.4) & (u > 22.6), w_(b-math.pi*.80)*r_l); L_ = bw; line(leg & (np.abs(hem) < 2), hem-1.5); L_ = keep; line(leg & (k0 > 8), w_(b+math.pi*.5)*r_l); L_ = bw; line(leg, k0-10.4); L_ = keep
    q = np.minimum(np.minimum(u-23.0, 33.2-u), 5.0-np.abs(w_(b-math.pi*.42))*r_l); L_ = np.where(np.abs(np.abs(u-28.1)-5.1) < 1, bw, u); panel(leg, q-.35, WHITE, 0); L_ = keep  # the pockets
    # the trunk
    sd = (np.abs(np.abs(ph)-math.pi/2))*13.2; L_ = z; panel(tor, round_(np.minimum(z-104, 129.5-z), 3.4+.05*np.maximum(z-108, 0)-sd, 2.0), GREY, .04); fr = np.cos(ph) > 0; yo = z-(136.2-.10*(np.abs(y)-9)**2*(np.abs(y) > 9)-1.6*ss(3, 9, np.abs(y))); wa_ = ss(1.6, -1.6, da-dt); yk = mix(z-133.0+.12*np.abs(y), yo, ss(-.4, .4, np.cos(ph))); L_ = y; line(tor, yk); L_ = z; line(tor & fr & (yo < 0) & (z > 103), np.abs(y)-(6.2+.10*np.abs(z-112))); line(tor & ~fr & (z < 133), y); line(tor & (z < 100.6), y); L_ = z; line((tor | leg) & (z < 100.6) & (hem > .8), np.where(np.cos(ph) > 0, M[:, 1]-(9.4+.10*(100-z)), M[:, 1]-(8.2+.05*(100-z))))
    dz = (y-8.6)-(z-135)*.50; on = tor & fr & (z > 104) & (z < 135.6); L_ = z; f_ = ss(1.0, .8, np.abs(dz)); h += np.where(on, .12*f_-.05*bump(np.abs(dz), 1.0, .08)+.02*f_*np.sin(z*2*math.pi/.35)*(np.abs(dz+.62) < .12), 0); k, t = stitch(dz, z, .72); h += np.where(on, k, 0); th = np.maximum(th, np.where(on, t, 0))  # the flap over the zip
    return h, code, th
def paint_hand(P):
    M = np.stack((P[:, 0], np.abs(P[:, 1]), P[:, 2]), 1); d, x, t, n, fs = hand0(M, True); N_ = len(P); code = np.full(N_, GREY, np.int8); h = np.zeros(N_, F); th = np.zeros(N_, F); pal = n > .35; pm = ss(.2, .5, n-.1)
    p_ = np.minimum(np.minimum(x-.8, 9.6-x), 3.9-np.abs(t)); on = pal & (p_ > 0) & (n > .7); code[on] = RUBBER; h += np.where(pal, .06*ss(-.02, .1, p_), 0); rub = on.copy()
    for f, (df, s, a, L) in fs.items():
        g = df < .3; o = g & (np.cos(a) > .30) & (s > .6 if f != "thumb" else s > 2.2); code[o] = RUBBER; rub |= o; h += np.where(g & (s > .4), .05*ss(.26, .34, np.cos(a))+seam((np.abs(a)-1.27)*FR[f], .6), 0); l1 = float(np.linalg.norm(FJ[f][1]-FJ[f][0])); l2 = l1+float(np.linalg.norm(FJ[f][2]-FJ[f][1])); h -= np.where(o, .05*bump(s, l1, .10)+.05*bump(s, l2, .10), 0)
        tip = g & (s > L-2.45); code[tip] = RUBBER; rub |= tip
    h += np.where(rub, .022*np.maximum(np.sin(x*2*math.pi/.38)*np.sin(t*2*math.pi/.38), 0)**.6, 0); st = 1.05-np.abs(x-.1); code[st > 0] = WEB; h += .10*ss(0, .15, st)+np.where(st > 0, .014*np.sin((x+t)*2*math.pi/.16), 0)
    bk = (n < 0) & (x > 3) & (x < 8.4) & (np.abs(t) < 3.9); bp = np.minimum(np.minimum(x-3.2, 8.2-x), 3.6-np.abs(t)); g_ = (n < 0) & (bp > 0); code[g_] = RUBBER; h += np.where(g_, .07*ss(0, .12, bp)-.05*(bump(x, 4.9, .07)+bump(x, 6.6, .07)), 0);  return h, code, th
def paint_boot(P):
    M = np.stack((P[:, 0], np.abs(P[:, 1]), P[:, 2]), 1); d, x, y, z, u, b = boot0(M, True); N_ = len(P); code = np.full(N_, GREY, np.int8); h = np.zeros(N_, F); th = np.zeros(N_, F); code[z < 4.15] = RUBBER; sh = z > 9.8; rb = 5*b; q = 1.6-np.abs(np.abs(b)-math.pi)*5; on = sh & (np.cos(b) < 0); code[on & (q > 0)] = WEB
    k, t = stitch(z-4.15, x, .35); h += seam(z-4.15)+k*(z > 4.2); th = np.maximum(th, t*(z > 4.2)); k, t = stitch(u-23.6, rb, .35); h += np.where(sh, seam(u-23.6)+k, 0); th = np.maximum(th, np.where(sh, t, 0)); c = sh & (u < 23.6); code[c] = WHITE; t_ = np.minimum(x-13.4+.10*y*y, 6.2-z+9); toe = (x-12.6-.09*y*y); code[(toe > 0) & (z < 9)] = RUBBER; k, t = stitch(toe, y, .4); h += np.where(z < 9, seam(toe)+k*(toe < 0), 0); th = np.maximum(th, np.where((z < 9) & (toe < 0), t, 0)); s1 = 1.5-np.abs((x-4.2)*.62+(z-9.0)*.78); s2 = 1.6-np.abs(u-28.4); m_ = np.where(sh & (u < 36), s2, np.where((z > 4.2) & (z < 11.5), s1, -9)); code[m_ > 0] = WEB; h += .13*ss(0, .14, m_)+np.where(m_ > 0, .012*np.sin(m_*2*math.pi/.17), 0); return h, code, th
COL = {WHITE: (.60, .570, .515, .86, 0), GREY: (.128, .121, .106, .82, 0), RUBBER: (.026, .026, .027, .50, 0), ORANGE: (.50, .125, .030, .78, 0), WEB: (.052, .054, .056, .74, 0), ALU: (.40, .39, .375, .36, 1), SHELL: (.62, .61, .585, .34, 0), PLATE: (.085, .087, .090, .46, 0), SOLE: (.040, .039, .038, .72, 0), STEEL: (.44, .425, .405, .28, 1), GLASS: (.012, .013, .015, .08, 0), INK: (.05, .05, .052, .5, 0), VISOR: (.10, .06, .02, .06, 1)}
def colour(P, N, code, th, h, ao, conv, hard, side, five=None):  # what years of rock and gloves did to it. All linear
    K_ = np.array([COL[i] for i in range(len(COL))], F); C = K_[code] if five is None else sum(K_[c] for c in five)/len(five); c, r, m = C[:, :3].copy(), C[:, 3].copy(), C[:, 4].copy(); g1 = noise(P*.055+side[:, None]*9+3)*.5+.5; g2 = noise(P*.23+side[:, None]*5)*.5+.5; g3 = noise(P*.95+side[:, None])*.5+.5; g4 = noise(P*3.7)*.5+.5; z = P[:, 2]; ay = np.abs(P[:, 1]); cloth = np.isin(code, (WHITE, GREY, ORANGE, WEB)); cav = ss(.0, -.10, h); up = ss(.03, .14, h)
    c *= (1+.10*(g2-.5)+.10*(g4-.5))[:, None]; M = np.stack((P[:, 0], ay, z), 1); pal = np.where(~hard, ss(90, 74, np.linalg.norm(M-hp(9, 0, 1.5), axis=1)*8), 0)  # hands
    k_ = np.linalg.norm((M-(J["knee"]+ar(5, 0, -1)))*ar(1, 1, .62), axis=1); kn = ss(10.5, 3, k_); el_ = ss(8.5, 2, np.linalg.norm(M-(J["elb"]+ar(-4, 1, 0)), axis=1)); ft = ss(34, 3, z); wh = np.where(ay > 44, ss(12, 0, np.linalg.norm(M-hp(9, 0, 1), axis=1)-4), 0); se = .35*ss(14, 3, np.linalg.norm(M-ar(-9, 7, 87), axis=1)); ch = .30*ss(16, 4, np.linalg.norm(M-ar(9, 4, 126), axis=1))
    ft = np.where(z < 12, ss(13, 1, z)*.9, .30*ss(36, 12, z)); use = np.clip(.75*kn+.55*el_+ft+.42*wh+se+ch+.08, 0, 1); d = np.clip(use*(.62+.50*g1)*(.80+.30*g2)+.05*g2, 0, 1); d = np.clip(d+cav*.45*(.3+use)+.5*(1-ao)*(.35+.65*use), 0, 1); d = np.where(hard, np.clip(.10+.55*(1-ao)+.10*(g1-.5), 0, 1), d); dust = ar(.165, .150, .130)
    c = c*(1-d[:, None]*.62)+dust*(d*.62)[:, None]*(.8+.4*g3)[:, None]; r = np.where(m > .5, r+.22*d, r+(.93-r)*d*.75)
    sc = ss(.60, .70, noise(np.stack((P[:, 0]*1.7+P[:, 2]*.4, P[:, 1]*.35, P[:, 2]*1.9-P[:, 0]*.3), 1))*.5+.5)*(.12+.55*use); c *= (1-.22*sc*np.where(code == WHITE, 1, 0))[:, None]; c += (.022*sc*np.isin(code, (GREY, WEB)))[:, None]  # rubs: dark on white, pale on grey
    c = np.where((cloth & (code == GREY))[:, None], c*(1+.22*up*(.4+g3))[:, None], c); c *= (1-.28*cav)[:, None]; c = c*(1-th[:, None]*.35)+np.where((code == WHITE)[:, None], ar(.36, .35, .33), ar(.30, .295, .28))*th[:, None]*.35
    chip = ss(.60, .78, conv*(.55+.75*g3)+.20*(g4-.5))*ss(.25, .5, conv)*np.isin(code, (SHELL, PLATE, ORANGE))*hard; chip *= np.where(code == PLATE, .5, 1); c = c*(1-chip[:, None])+np.where((code == PLATE)[:, None], ar(.33, .325, .315), ar(.24, .235, .225))*chip[:, None]; r = r*(1-chip)+.42*chip; m = np.maximum(m, chip*.55*(code == PLATE)); st = np.isin(code, (SHELL, VISOR, GLASS)); r = r+st*(.10*(g2-.5)+.10*ss(.62, .72, g3)); return c, np.clip(r, .05, .97), m
def assemble():
    off = lambda v: np.linalg.norm(np.stack((v[:, 0], np.abs(v[:, 1]), v[:, 2]), 1)-J["wri"], axis=1)
    B = solid(body, (-22, -27, 8), (20, 27, 158), OPTV, 36000 if not DRAFT else 17000); B = trim(*B, lambda v: ~((v[:, 2] > 146.6) & (np.hypot(v[:, 0], v[:, 1]) < 10.6) | ((v[:, 2] < 26.5) & (np.abs(v[:, 1]) < 20)))); A_ = solid(sleeve, (-10, -64, 84), (12, 64, 150), OPTV*.85, 38000 if not DRAFT else 13000); A_ = trim(*A_, lambda v: off(v) > 6.4); log("trunk", len(B[1]), "sleeves", len(A_[1])); H = solid(hand, (-7, 43, 84), (21, 73, 118), .17, 15000); O = solid(boot, (-11, 3, 0), (22, 20, 34), .30, 7000); O = trim(*O, lambda v: ~((v[:, 2] < 1.95))); log("hand", len(H[1]), "boot", len(O[1]))
    trunk = B; nt = len(B[1]); N_body = np.concatenate((grad(body, B[0]), grad(sleeve, A_[0]))); N_hand = grad(hand, H[0]); N_boot = grad(boot, O[0]); WB = four(smooth_w(weigh_body(B[0]), B[1], 12)); W = [np.concatenate((WB, four(smooth_w(weigh_sleeve(A_[0]), A_[1], 3)))), four(smooth_w(weigh_hand(H[0], "_l"), H[1], 5)), four(smooth_w(weigh_boot(O[0], "_l"), O[1], 2))]; B = (np.concatenate((B[0], A_[0])), np.concatenate((B[1], A_[1]+len(B[0]))))
    v = np.concatenate((B[0], H[0], O[0])); no = np.concatenate((N_body, N_hand, N_boot)); t = np.concatenate((B[1], H[1]+len(B[0]), O[1]+len(B[0])+len(H[0]))); part = np.repeat([0, 1, 2], [len(B[1]), len(H[1]), len(O[1])]); me = bpy.data.meshes.new("suit"); me.from_pydata(v.tolist(), [], t.tolist()); c = v[t].mean(1); M = np.stack((c[:, 0], np.abs(c[:, 1]), c[:, 2]), 1); reg = np.zeros(len(t), int); cut = np.zeros(len(t), F)
    sl = np.arange(len(t)); sl = (sl >= nt) & (part == 0)
    i = part == 0; q = body0(c[i], True); d, dt, da, dl, s, a, u, b, _, ph = q; w_ = lambda x: (x+math.pi) % (2*math.pi)-math.pi; arm = sl[i]; leg = ~arm & (dl < 3) & (c[i][:, 2] < 88.5+.30*(np.abs(c[i][:, 1])-9)); sd = (c[i][:, 1] < 0)*1; reg[i] = np.where(arm, 10+sd, np.where(leg, 12+sd, np.where(np.cos(ph) > 0, 1, 2))); cut[i] = np.where(arm, w_(a+math.pi/2), np.where(leg, w_(b+math.pi*.56), 0))
    i = part == 1; d, x, tt, n, fs = hand0(c[i], True); D = np.stack([f[0] for f in fs.values()], 1); A_ = np.stack([f[2] for f in fs.values()], 1); S_ = np.stack([f[1] for f in fs.values()], 1); k = D.argmin(1); r_ = np.arange(len(k)); isf = (D[r_, k] < .25) & (S_[r_, k] > .9); fr = np.where(isf, np.cos(A_[r_, k]) > 0, n > .15); reg[i] = np.where(isf & (k == 4) & (S_[r_, k] > 1.8), 22, 20)+fr*1
    i = part == 2; d, x, y, z, u, b = boot0(c[i], True); reg[i] = np.where((z > 9.5) | (x < 2.5), 30, np.where(y > 0, 31, 32)); cut[i] = np.where(np.cos(b) < 0, w_(b-math.pi), 0)
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    for e in bm.edges:
        if len(e.link_faces) == 2: a, b = (f.index for f in e.link_faces); e.seam = bool(reg[a] != reg[b] or cut[a]*cut[b] < 0 and abs(cut[a]-cut[b]) < 1.6)
    bm.to_mesh(me); bm.free(); o = bpy.data.objects.new("suit", me); sc.collection.objects.link(o); unwrap(o, False); uv = np.zeros(len(t)*6, F); me.uv_layers[0].uv.foreach_get("vector", uv); log("suit unwrapped")
    K = lettering(build_kit(*trunk), None); hv = np.concatenate(K.v); aux = np.concatenate(K.aux); from mathutils.kdtree import KDTree
    kd = KDTree(len(trunk[0])); [kd.insert(V(p), i) for i, p in enumerate(trunk[0])]; kd.balance(); HW = np.zeros((len(hv), len(BONES)), F)
    for i, w in enumerate(K.w):
        if w is None:
            for p, j, r in kd.find_n(V(hv[i]), 5): HW[i] += W[0][j]/(r+.3)
        elif w == "gaiter": z = hv[i][2]; t_ = float(ss(142.5, 147.2, z)); HW[i, BI["chest"]] = 1-t_; HW[i, BI["neck"]] = t_
        elif w.startswith("sole"): e = w[4:]; x = float((hv[i]*ar(1, 1 if e == "_l" else -1, 1)-J["ank"]*ar(1, 1, 0))@FD); t_ = float(ss(11.4, 15, x)); HW[i, BI["toe"+e]] = t_; HW[i, BI["foot"+e]] = 1-t_
        else: HW[i, BI[w]] = 1
    HW = four(HW/HW.sum(1, keepdims=True)); mh = bpy.data.meshes.new("hard"); mh.from_pydata(hv.tolist(), [], K.f); at = mh.attributes.new("mid", "INT", "FACE"); at.data.foreach_set("value", np.array(K.mid)+100*np.array(K.g)); mh.shade_smooth(); mh.set_sharp_from_angle(angle=math.radians(38)); bm = bmesh.new(); bm.from_mesh(mh); bmesh.ops.triangulate(bm, faces=bm.faces, ngon_method="EAR_CLIP"); bm.to_mesh(mh); bm.free(); oh = bpy.data.objects.new("hard", mh); sc.collection.objects.link(oh); unwrap(oh, True); huv = np.zeros(len(mh.loops)*2, F); mh.uv_layers[0].uv.foreach_get("vector", huv); mid = np.zeros(len(mh.polygons), np.int32); mh.attributes["mid"].data.foreach_get("value", mid); ht = np.zeros(len(mh.loops), np.int32); mh.loops.foreach_get("vertex_index", ht); cn = np.zeros(len(mh.loops)*3, F); mh.corner_normals.foreach_get("vector", cn)
    e = np.array([x.vertices for x in mh.edges]); vn = np.zeros(len(hv)*3, F); mh.vertices.foreach_get("normal", vn); vn = vn.reshape(-1, 3); q = hv[e[:, 0]]-hv[e[:, 1]]; L = np.linalg.norm(q, axis=1)+1e-6; cv = np.zeros(len(hv), F); cc = np.zeros(len(hv), F); np.add.at(cv, e[:, 0], (q*vn[e[:, 0]]).sum(1)/L); np.add.at(cv, e[:, 1], -(q*vn[e[:, 1]]).sum(1)/L); np.add.at(cc, e.ravel(), 1); cv = np.clip(cv/np.maximum(cc, 1)*3.2, 0, 1)
    np.savez(OUT/"work.npz", v=v, n=no, t=t, uv=uv.reshape(-1, 3, 2), part=part, sl=sl, W=np.concatenate(W), nb=len(B[0]), hv=hv, ht=ht.reshape(-1, 3), huv=huv.reshape(-1, 3, 2), hn=cn.reshape(-1, 3, 3), mid=mid % 100, grp=mid//100, aux=aux, HW=HW, conv=cv, sheath=K.sheath); log("suit", len(t), "hard", len(mid), "triangles; both gloves and boots:", len(t)+(part > 0).sum()+len(mid))
def unwrap(o, smart):
    for x in sc.objects: x.select_set(False)
    o.select_set(True); bpy.context.view_layer.objects.active = o
    if not o.data.uv_layers: o.data.uv_layers.new(name="UVMap")
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
    if smart: bpy.ops.uv.smart_project(angle_limit=math.radians(62), island_margin=.0, correct_aspect=False)
    else: bpy.ops.uv.unwrap(method="ANGLE_BASED", margin=0)
    bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(rotate=True, rotate_method="CARDINAL" if smart else "AXIS_ALIGNED", margin_method="FRACTION", margin=.0022, shape_method="CONCAVE" if not smart else "AABB"); bpy.ops.object.mode_set(mode="OBJECT")
def mesh_of(name, v, t, uv, vn=None, cn=None):
    me = bpy.data.meshes.new(name); me.from_pydata(v.tolist(), [], t.tolist()); l = me.uv_layers.new(name="UVMap"); l.uv.foreach_set("vector", uv.ravel()); me.shade_smooth(); (me.normals_split_custom_set_from_vertices(vn.tolist()) if vn is not None else me.normals_split_custom_set(cn.reshape(-1, 3).tolist())) if vn is not None or cn is not None else None; o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); return o
def full(D, hands=True):  # suit with both gloves and boots: v, t, uv, normals, weights
    nb = int(D["nb"]); v, t, uv, n, W, part = D["v"], D["t"], D["uv"], D["n"], D["W"], D["part"]; o = t[part > 0]-nb; m = ar(1, -1, 1); W2 = W[nb:].copy(); X = W2.copy()
    for b, i in BI.items():
        if b.endswith("_l"): X[:, BI[b[:-2]+"_r"]] = W2[:, i]; X[:, i] = 0
    return np.concatenate((v, v[nb:]*m)), np.concatenate((t, o[:, ::-1]+len(v))), np.concatenate((uv, uv[part > 0][:, ::-1])), np.concatenate((n, n[nb:]*m)), np.concatenate((W, X))
def cycles(n):
    sc.render.engine = "CYCLES"; sc.cycles.samples = n
    try: p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "METAL"; p.get_devices(); [setattr(x, "use", True) for x in p.devices]; sc.cycles.device = "GPU"
    except Exception as e: log("cpu", e)
def paint(D, size):
    fv, ft, fuv, fn, fw = full(D); rest_ = np.setdiff1d(np.arange(len(ft)), np.arange(len(D["t"]))); others = mesh_of("right", fv, ft[rest_], fuv[rest_]); sets = [("gunnel", mesh_of("suit", D["v"], D["t"], D["uv"], vn=D["n"]), False), ("gunnel_hard", mesh_of("hard", D["hv"], D["ht"], D["huv"], cn=D["hn"]), True)]; cycles(48 if DRAFT else 128); sc.world = bpy.data.worlds.new("w"); sc.world.light_settings.distance = 14.
    for name, o, hard in sets:
        me = o.data; t = D["ht"] if hard else D["t"]; uv = D["huv"] if hard else D["uv"]; v = D["hv"] if hard else D["v"]; I_, B_ = draw(uv.reshape(-1, 2), np.arange(len(t)*3).reshape(-1, 3), size); mask = I_ >= 0; log(name, "%.0f%% of the sheet used" % (mask.mean()*100)); ti = I_[mask]; w = B_[mask]; w = w/w.sum(1, keepdims=True); P = np.einsum("nk,nkj->nj", w, v[t[ti]]).astype(F)
        im = bpy.data.images.new(name+"_ao", size, size); m = bpy.data.materials.new(name); m.use_nodes = True; x = m.node_tree.nodes.new("ShaderNodeTexImage"); x.image = im; m.node_tree.nodes.active = x; me.materials.clear(); me.materials.append(m); [q.select_set(False) for q in sc.objects]; o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.bake(type="AO", margin=4, use_clear=True); px = np.zeros(size*size*4, F); im.pixels.foreach_get(px); ao = px.reshape(size, size, 4)[..., 0]; ao = ao[mask]; log("shade baked")
        me.calc_tangents(); L = len(me.loops); T_ = np.zeros(L*3, F); me.loops.foreach_get("tangent", T_); S_ = np.zeros(L, F); me.loops.foreach_get("bitangent_sign", S_); Nn = np.zeros(L*3, F); me.corner_normals.foreach_get("vector", Nn); T_ = np.einsum("nk,nkj->nj", w, T_.reshape(-1, 3, 3)[ti]); Nv = np.einsum("nk,nkj->nj", w, Nn.reshape(-1, 3, 3)[ti]); Bt = np.cross(Nv, T_)*S_.reshape(-1, 3)[ti][:, :1]
        if hard:
            code = D["mid"][ti].astype(np.int8); aux = np.einsum("nk,nkj->nj", w, D["aux"][t[ti]]).astype(F); conv = (w*D["conv"][t[ti]]).sum(1); th = np.zeros(len(P), F); N0 = unit(Nv)
            def fine(P, ax=aux):
                h = np.zeros(len(P), F); web = code == WEB; l, a = ax[:, 0], ax[:, 1]; h += np.where(web, .013*np.sin(l*2*math.pi/.42+np.abs(((a*5) % 2)-1)*2.6)+.014*np.abs(np.sin(a*math.pi*2.5))-.035*bump(np.abs(a), .80, .03), 0); sh = code == SHELL; hel = sh & (P[:, 2] > 150.6) & (np.abs(P[:, 1]) < 13.2); d_ = P-ar(1, 0, 162.0); h += np.where(hel, -.05*np.exp(-((d_[:, 0]+3.2-.18*d_[:, 2])/.07)**2)-.04*np.exp(-((np.abs(d_[:, 1])-4.6)/.06)**2)*(d_[:, 0] < -3.2), 0); pk = sh & (P[:, 0] < -11.6) & (P[:, 2] < 150) & (np.abs(P[:, 1]) < 15.6); h += np.where(pk, -.05*np.exp(-((P[:, 0]+15.4)/.07)**2), 0); ho = (code == RUBBER) & (l > 500); h += np.where(ho, .07*np.sin(l*2*math.pi/.95), 0); return h+.006*np.where(np.isin(code, (RUBBER, SOLE)), noise(P*6), 0)
            h = fine(P); e = .05; ref = np.where(np.abs(N0[:, 2:3]) < .8, ar(0, 0, 1), ar(1, 0, 0)); a1 = unit(np.cross(N0, ref)); a2 = np.cross(N0, a1); g = np.zeros((len(P), 3), F)
            if (code == WEB).any(): i = np.nonzero(code == WEB)[0]
            va, vb, vc = (v[t[ti][:, k]] for k in range(3)); qa, qb, qc = (D["aux"][t[ti][:, k]] for k in range(3)); e1, e2 = vb-va, vc-va; d11, d12, d22 = (e1*e1).sum(1), (e1*e2).sum(1), (e2*e2).sum(1); de = np.maximum(d11*d22-d12*d12, 1e-9)
            for ax_ in (a1, a2): p1, p2 = (ax_*e1).sum(1), (ax_*e2).sum(1); wb, wc = (d22*p1-d12*p2)/de, (d11*p2-d12*p1)/de; da_ = (qb-qa)*wb[:, None]+(qc-qa)*wc[:, None]; g += ax_*((fine(P+ax_*e, aux+da_*e)-h)/e)[:, None]
            N1 = unit(N0-g*1.0)
        else:
            pt = np.where(D["sl"][ti], 3, D["part"][ti]); N1 = np.zeros_like(P); h = np.zeros(len(P), F); th = np.zeros(len(P), F); code = np.zeros(len(P), np.int8); conv = np.zeros(len(P), F); five = [np.zeros(len(P), np.int8) for _ in range(5)]
            for k, f, pf in ((0, body, paint_body), (3, sleeve, paint_sleeve), (1, hand, paint_hand), (2, boot, paint_boot)):
                for c in np.array_split(np.nonzero(pt == k)[0], max(1, int((pt == k).sum()/3e5))):
                    p = P[c]; n0 = grad(f, p, .07); p = p-n0*np.clip(f(p), -.12, .12)[:, None]; ref = np.where(np.abs(n0[:, 2:3]) < .8, ar(0, 0, 1), ar(1, 0, 0)); a1 = unit(np.cross(n0, ref)); a2 = np.cross(n0, a1); e = .035; h0, cd, t0 = pf(p); q4 = [pf(p+x*e) for x in (a1, -a1, a2, -a2)]; g = a1*((q4[0][0]-q4[1][0])/(2*e))[:, None]+a2*((q4[2][0]-q4[3][0])/(2*e))[:, None]; [five[i_].__setitem__(c, q_[1]) for i_, q_ in enumerate(q4)]; five[4][c] = cd; N1[c] = unit(n0-np.clip(g, -2, 2)); h[c] = h0; th[c] = t0; code[c] = cd
        log("detail"); A_ = np.stack((T_, Bt, Nv), 2); q = np.linalg.solve(A_+np.eye(3, dtype=F)*1e-6, N1[..., None])[..., 0]; q = unit(q); q[:, 2] = np.maximum(q[:, 2], .05); q = unit(q); c, r, m = colour(P, N1, code, th, h, ao, conv, hard, np.sign(P[:, 1]).astype(F), None if hard else five)
        def sheet(a, fill): z = np.zeros((size, size, a.shape[1]), F); z[mask] = a; z = spread(z, mask, 10); z[~(np.abs(z).sum(2) > 0)] = fill; return z
        save(name+"_color", sheet(srgb(c), (.3, .3, .3))); save(name+"_normal", sheet(q*.5+.5, (.5, .5, 1))); save(name+"_rough", sheet(np.stack((ao*np.clip(1+h*2.2, .6, 1), r, m), 1), (1, .8, 0))); log(name, "maps drawn")
def shaded(name, tag):
    m = bpy.data.materials.new(tag); m.use_nodes = True; nt = m.node_tree; b = next(q for q in nt.nodes if q.type == "BSDF_PRINCIPLED"); ld = lambda k, cs: (lambda x, i: (setattr(x, "image", i), setattr(i.colorspace_settings, "name", cs), x)[2])(nt.nodes.new("ShaderNodeTexImage"), bpy.data.images.load(str(OUT/f"{name}_{k}.png")))
    if name is None: b.inputs["Base Color"].default_value = (.30, .17, .06, 1); b.inputs["Metallic"].default_value = 1; b.inputs["Roughness"].default_value = .07; return m
    if not (OUT/f"{name}_color.png").exists(): b.inputs["Base Color"].default_value = (.5, .5, .5, 1); return m
    x = ld("color", "sRGB"); nt.links.new(x.outputs[0], b.inputs["Base Color"]); x = ld("rough", "Non-Color"); s = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(x.outputs[0], s.inputs[0]); nt.links.new(s.outputs[1], b.inputs["Roughness"]); nt.links.new(s.outputs[2], b.inputs["Metallic"]); x = ld("normal", "Non-Color"); n = nt.nodes.new("ShaderNodeNormalMap"); nt.links.new(x.outputs[0], n.inputs["Color"]); nt.links.new(n.outputs[0], b.inputs["Normal"]); return m
def figure(D, pose, mats, name="fig"):  # her, posed, as one mesh of three materials
    R, T = solve(pose) if pose is not None else (np.tile(np.eye(3, dtype=F), (len(BONES), 1, 1)), REST.copy()); v, t, uv, n, W = full(D); v1, n1 = skin(v, W, R, T, n); hv = skin(D["hv"], D["HW"], R, T); hc = D["ht"].ravel(); i = np.argmax(D["HW"], 1); hn = np.einsum("nij,nj->ni", R[i[hc]], D["hn"].reshape(-1, 3)); V_ = np.concatenate((v1, hv)); T2 = np.concatenate((t, D["ht"]+len(v1))); cn = np.concatenate((n1[t].reshape(-1, 3), hn)); o = mesh_of(name, V_, T2, np.concatenate((uv, D["huv"])), cn=cn); [o.data.materials.append(m) for m in mats]; mi = np.concatenate((np.zeros(len(t), int), np.where(D["mid"] == VISOR, 2, 1))); o.data.polygons.foreach_set("material_index", mi); o.data.update(); return o
def shot(path, at, d, w, res=(900, 1100), ortho=True):
    c = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(c); sc.camera = c; c.data.clip_end = 5000; d = V(d).normalized()
    if ortho: c.data.type = "ORTHO"; c.data.ortho_scale = w; c.location = V(at)+d*500
    else: c.data.lens = 60; c.location = V(at)+d*w
    c.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler(); sc.render.resolution_x, sc.render.resolution_y = res; sc.render.filepath = str(path); bpy.ops.render.render(write_still=True)
def torso(v, W):  # the trunk as it is worn: in at the waist, round from side to side in front, the shoulders falling away from the neck ring. Boots, arms, helmet and what hangs on the hips stay
    w = W[:, [BI[b] for b in ("pelvis", "spine1", "spine2", "chest")]].sum(1); x, y, z = v.T; a = np.abs(y); d = np.zeros_like(v); front = ss(-13, -8, x); o = J["sho"]+SCYE*1.2; ring = (np.stack((x, a, z), 1)-o)@unit(SCYE); sh = np.clip(w+W[:, [BI["sho_l"], BI["sho_r"]]].sum(1), 0, 1)*front*(1-ss(-5.5, -1.3, ring))  # none at the sleeve rings: they are metal and stay round
    d[:, 1] = -y*w*.11*np.exp(-((z-107)/11)**2); d[:, 2] = -sh*7.0*ss(6, 15, a)*ss(126, 145, z); d[:, 0] = -w*front*3.4*ss(0, 7, x)*np.clip(a/17, 0, 1.2)**2*ss(98, 112, z); return d.astype(F)
def turned(v, v1, t, cn):  # corner normals, turned as far as the shape under them has turned
    same = np.unique(np.round(v, 3), axis=0, return_inverse=True)[1].ravel()
    def vn(v): n = np.cross(v[t[:, 1]]-v[t[:, 0]], v[t[:, 2]]-v[t[:, 0]]); o = np.zeros((same.max()+1, 3)); [np.add.at(o, same[t[:, k]], n) for k in range(3)]; return unit(o)[same]
    return unit(cn+(vn(v1)-vn(v))[t]).astype(F)
def buckles(D):  # the sliders on the thigh straps: too small to read as anything but loose forks, so they are left off
    lx = unit(J["knee"]-J["hip"]); lf = unit(FX-lx*lx[0]); lo = np.cross(lx, lf); lo = lo if lo[1] > 0 else -lo; c = D["hv"][D["ht"]].mean(1); return (D["mid"] == STEEL) & np.any([np.linalg.norm(c-(J["hip"]+lx*12.2+lf*10.5+lo*4)*ar(1, y, 1), axis=1) < 5.2 for y in (1, -1)], 0)
def ringcheck(D, h):  # how far any point of the sleeve rings has moved, cm
    c = np.stack((D["hv"][:, 0], np.abs(D["hv"][:, 1]), D["hv"][:, 2]), 1)-(J["sho"]+SCYE*1.2); s = c@unit(SCYE); r = np.linalg.norm(c-s[:, None]*unit(SCYE), axis=1); m = (np.abs(s) < 2.1) & (r > 5.5) & (r < 7.8) & (D["HW"][:, [BI["sho_l"], BI["sho_r"]]].sum(1) > .9); return int(m.sum()), float(np.linalg.norm(h-D["hv"], axis=1)[m].max())
def seated_neck(D, v, h, hn):  # the soft gaiter where it goes into the chest. Its folds used to cut the cloth at every ridge, which showed as a saw's edge: now it is nearly smooth, and its lowest rows are a welt that follows the line where the two meet
    rub = np.unique(D["ht"][D["mid"] == RUBBER]); at = ar(.4, 0, 149.0); tl = frame((1, 0, -.12), (0, 0, 1)); q = (D["hv"][rub]-at)@tl; ra = np.hypot(q[:, 0], q[:, 1]); k = (q[:, 2] > -6.8) & (q[:, 2] < -1.2) & (ra > 10.4) & (ra < 11.8) & (D["HW"][rub][:, [BI["chest"], BI["neck"]]].sum(1) > .99); I = rub[k]; q = q[k]
    row = np.abs(q[:, 2:]-ar(-6.6, -6.0, -5.6, -5.0, -4.4, -3.8, -3.2, -2.6, -2.0, -1.4)[None]).argmin(1); th = np.arctan2(q[:, 1], q[:, 0]); from mathutils.bvhtree import BVHTree; tree = BVHTree.FromPolygons(v.tolist(), D["t"].tolist()); n = 96; R0 = 11.0; zs = np.arange(-1.6, -9.5, -.1); seam = np.zeros(n)
    for i in range(n):
        d = tl@ar(math.cos(i*2*math.pi/n), math.sin(i*2*math.pi/n), 0); seam[i] = zs[-1]
        for z in zs:
            hit = tree.ray_cast(V((at+tl@ar(0, 0, z)+d*30).tolist()), V((-d).tolist()), 30)
            if hit[0] is not None and 30-hit[3] >= R0: seam[i] = z; break
    def calm(a, m): f = np.fft.rfft(a, axis=0); f[m:] = 0; return np.fft.irfft(f, n, axis=0)
    seam = calm(seam, 9); w = (v-at)@tl; wr = np.hypot(w[:, 0], w[:, 1]); wa = np.arctan2(w[:, 1], w[:, 0]) % (2*math.pi); ws = np.interp(wa, np.arange(n+1)*2*math.pi/n, np.append(seam, seam[0])); top_ = R0-.45+2.2*np.maximum(0, ws-w[:, 2]); m = (w[:, 2] > ws-1.2) & (wr > top_) & (wr < 13.2) & (D["W"][:, [BI["sho_l"], BI["sho_r"]]].sum(1) < .3); w[m, :2] *= (top_[m]/wr[m])[:, None]; v = np.where(m[:, None], at+w@tl.T, v).astype(F); log("cloth tucked under the gaiter", int(m.sum())); tree = BVHTree.FromPolygons(v.tolist(), D["t"].tolist()); an = np.arange(n)*2*math.pi/n; S = at+np.stack((R0*np.cos(an), R0*np.sin(an), seam), 1)@tl.T; hit = [tree.find_nearest(V(x.tolist())) for x in S]; Nc = np.array([list(x[1]) for x in hit]); Nc = unit(calm(Nc, 9)); S = calm(np.array([list(x[0]) for x in hit]), 9)
    out_ = np.stack((np.cos(an), np.sin(an), 0*an), 1)@tl.T; Tn = unit(out_-Nc*(out_*Nc).sum(1, keepdims=True)-ar(0, 0, 1)*.02); down = np.cross(np.cross(Nc, ar(0, 0, -1)+out_*.6), Nc); Tn = unit(calm(unit(down), 9))  # along the cloth, away from the ring
    lay = lambda t, u_: np.array([list(tree.find_nearest(V(x.tolist()))[0]) for x in S+Tn*t])+Nc*u_; edge_ = [calm(lay(t, u_), 9) for t, u_ in ((1.05, -.35), (.62, .56), (-.05, .40))]; log("neck seam, cm under the ring", round(float(seam.max()), 1), round(float(seam.min()), 1), "points", len(I))
    at_ = lambda A_: np.stack([np.interp(th % (2*math.pi), np.arange(n+1)*2*math.pi/n, np.append(A_[:, c], A_[0, c])) for c in range(3)], 1); E_ = [at_(x) for x in edge_]; e2 = (E_[2]-at)@tl; se = e2[:, 2]; u = np.clip((row-2)/7, 0, 1); r2 = np.hypot(e2[:, 0], e2[:, 1]); z = se*(1-u)-1.4*u; r = r2*(1-u)**3+(R0-.02)*(1-(1-u)**3); tall = at+np.stack((r*np.cos(th), r*np.sin(th), z), 1)@tl.T
    h = h.copy(); h[I] = np.where((row == 0)[:, None], E_[0], np.where((row == 1)[:, None], E_[1], tall)); HW = D["HW"].copy(); foot = at+np.stack((R0*np.cos(th), R0*np.sin(th), se), 1)@tl.T; from mathutils.kdtree import KDTree; kd = KDTree(len(v)); [kd.insert(V(x.tolist()), j) for j, x in enumerate(v)]; kd.balance(); cw = np.stack([(lambda f: np.average(D["W"][[x[1] for x in f]], axis=0, weights=[1/(x[2]+.15) for x in f]))(kd.find_n(V(x.tolist()), 10)) for x in foot]); keep = [BI["chest"], BI["clav_l"], BI["clav_r"]]; cw = cw[:, keep]; cw /= np.maximum(cw.sum(1, keepdims=True), 1e-6); up = np.where(row < 3, 0, ss(0, 1, (row-5.5)/3.5)); HW[I] = 0; HW[I, BI["neck"]] = up; HW[np.ix_(I, keep)] = cw*(1-up)[:, None];  # its edge goes where the cloth under it goes, also when a shoulder comes up
    hn = hn.copy(); m = np.isin(D["ht"], I).all(1); T = D["ht"][m]; same = np.unique(np.round(h, 3), axis=0, return_inverse=True)[1].ravel(); N = np.zeros((same.max()+1, 3)); fn = np.cross(h[T[:, 1]]-h[T[:, 0]], h[T[:, 2]]-h[T[:, 0]]); [np.add.at(N, same[T[:, j]], fn) for j in range(3)]; hn[m] = unit(N+1e-12)[same[T]]; return v, h, hn, HW
def collar(v, W):  # the cloth on top of the shoulders goes with the chest, not with her head
    k = ss(10.8, 12.6, np.hypot(v[:, 0]-.4, v[:, 1]))*(v[:, 2] < 149.6)*(W[:, BI["head"]] < .01); W = W.copy(); W[:, BI["chest"]] += W[:, BI["neck"]]*k; W[:, BI["neck"]] *= 1-k; return W
def held(v, W):  # close to the neck ring the cloth is held by the ring: a raised shoulder does not lift it there. On the finished shape
    f = ss(17.5, 12.5, np.hypot(v[:, 0]-.4, v[:, 1]))*ss(132, 140, v[:, 2])*(W[:, BI["head"]] < .01); W = W.copy()
    for e in ("_l", "_r"): c = W[:, BI["clav"+e]]*f; W[:, BI["chest"]] += c; W[:, BI["clav"+e]] -= c
    return W
def eased(D, v, h):  # the top of the trunk ends in a hard edge where its volume was cut off level: round it, and lay the shoulder straps back on it as high as they were
    from mathutils.bvhtree import BVHTree; a = np.abs(v[:, 1]); own = D["W"][:, [BI["sho_l"], BI["sho_r"]]].sum(1) < .5; k = (ss(140, 143, v[:, 2])*(v[:, 2] < 149.4)*ss(11.2, 12.8, np.hypot(v[:, 0]-.4, a))*(1-ss(17.5, 19, a))*own)[:, None]*.6
    u, inv = np.unique(np.round(v, 3), axis=0, return_inverse=True); inv = inv.ravel(); T = inv[D["t"]]; e = np.unique(np.sort(np.concatenate((T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]])), 1), axis=0); q = np.zeros((len(u), 3)); q[inv] = v; K = np.zeros((len(u), 1)); K[inv] = k; deg = np.bincount(e.ravel(), minlength=len(u))[:, None]
    for _ in range(60): m = np.zeros_like(q); np.add.at(m, e[:, 0], q[e[:, 1]]); np.add.at(m, e[:, 1], q[e[:, 0]]); q += (m/np.maximum(deg, 1)-q)*K
    v = q[inv].astype(F); on = own[D["t"]].all(1); A_ = BVHTree.FromPolygons(D["v"].tolist(), D["t"][on].tolist()); B_ = BVHTree.FromPolygons(v.tolist(), D["t"][on].tolist()); h = h.copy(); w = np.unique(D["ht"][D["mid"] == WEB]); n = 0
    for i in w[h[w, 2] > 138]:
        p, m = A_.find_nearest(V(D["hv"][i].tolist()))[:2]; d0 = (V(D["hv"][i].tolist())-p).dot(m); p, m = B_.find_nearest(V(h[i].tolist()))[:2]; d = (V(h[i].tolist())-p).dot(m); b_ = float(ss(138, 141, h[i, 2])); x = np.array(p+m*(max(d0, .1)+.22*float(ss(141, 144.5, h[i, 2])))); n += 1; h[i] += (x-h[i])*b_
    log("shoulders eased, cm", round(float(np.linalg.norm(q[inv]-v, axis=1).max()), 2), "strap points", n); return v, h
def worn(D):  # what goes into the game: her maps are painted before this, on the plain shape
    soft = np.zeros(len(D["hv"]), bool); soft[np.unique(D["ht"][D["mid"] == WEB])] = True; D = {**D, "W": collar(D["v"], D["W"]), "HW": np.where(soft[:, None], collar(D["hv"], D["HW"]), D["HW"])}; v, h = D["v"]+torso(D["v"], D["W"]), D["hv"]+torso(D["hv"], D["HW"]); v, h = eased(D, v, h); D["W"] = held(v, D["W"]); D["HW"] = np.where(soft[:, None], held(h, D["HW"]), D["HW"]); n = np.zeros_like(D["n"]); k = D["t"].ravel(); n[k] = turned(D["v"], v, D["t"], D["n"][D["t"]]).reshape(-1, 3); n = np.where(np.abs(n).sum(1, keepdims=True) > 0, n, D["n"]).astype(F); g = ~buckles(D); log("sleeve rings: points, moved", ringcheck(D, h)); log("left off", int((~g).sum()))
    v, h, hn, HW = seated_neck(D, v, h, turned(D["hv"], h, D["ht"], D["hn"]))
    return {**D, "v": v, "n": n, "hv": h, "HW": HW, "hn": hn[g], "ht": D["ht"][g], "huv": D["huv"][g], "mid": D["mid"][g], "grp": D["grp"][g]}
def look(D, tag):
    cycles(32); sc.cycles.use_denoising = True; sc.world = bpy.data.worlds.new("w"); sc.world.use_nodes = True; next(n for n in sc.world.node_tree.nodes if n.type == "BACKGROUND").inputs[0].default_value = (.022, .026, .034, 1); s = bpy.data.objects.new("s", bpy.data.lights.new("s", "SUN")); s.data.energy = 4.2; s.data.angle = .009; s.rotation_euler = (.8, .55, .35); sc.collection.objects.link(s); f = bpy.data.objects.new("f", bpy.data.lights.new("f", "SUN")); f.data.energy = .30; f.data.color = (.6, .75, 1); f.data.angle = 1.5; f.rotation_euler = (1.4, -1.3, 0); sc.collection.objects.link(f); sc.view_settings.view_transform = "Standard"
    mats = [shaded("gunnel", "a"), shaded("gunnel_hard", "b"), shaded(None, "c")]; PO = poses(); S_ = pathlib.Path(OPT.get("to", str(OUT))); V_ = dict(rest=[((0, 0, 90), (1, .25, .05), 196), ((0, 0, 90), (-.9, .55, .15), 196)], climb=[((12, 0, 112), (.35, -1, .05), 200), ((26, 0, 140), (1, .7, .15), 110)], over=[((0, 0, 115), (1, .3, 0), 215)], seat=[((25, 0, 118), (.75, -.8, .25), 150)])
    if "close" in tag: V_ = dict(rest=[((8, 4, 150), (1, .35, .1), 62), ((6, 10, 48), (1, .5, .15), 62), ((-14, 0, 125), (-1, .45, .2), 70)], climb=[((36, 3, 150), (.55, .8, .1), 46), ((30, 2, 138), (-.2, -1, .2), 62)])
    if "hand" in tag: V_ = dict(c0=[((LINE-3, 0, 160), (.3, .9, .15), 34), ((LINE-3, 0, 160), (1, -.35, .1), 34), ((LINE-3, 0, 125), (.3, -1, .1), 40)], c2=[((LINE-3, 0, 168), (1, -.3, .1), 40)], climb=[((38, 3, 176), (.3, .9, .15), 34), ((38, 3, 176), (1, -.35, .1), 34), ((38, 3, 128), (-.2, -1, .25), 34)], over=[((14, 22, 198), (1, .4, .1), 40)])
    if "cyc" in tag: V_ = {"c%d" % i: [((14, 0, 128), (.62, -1, .10), 118), ((14, 0, 134), (1, .10, .05), 96)] for i in range(8)}
    ONLYV = OPT.get("pose"); k = 0
    for p, views in V_.items():
        if ONLYV and p not in ONLYV.split(","): continue
        o = figure(D, PO[p], mats); r_ = None
        if p[0] == "c": bm = bmesh.new(); bmesh.ops.create_cone(bm, segments=16, radius1=.7, radius2=.7, depth=260); me = bpy.data.meshes.new("r"); bm.to_mesh(me); bm.free(); r_ = bpy.data.objects.new("r", me); r_.location = (38, 3, 150) if p == "climb" else (LINE-1.5, 0, 150); sc.collection.objects.link(r_); r_.data.materials.append(mats[2])
        for at, d, w in views: shot(S_/f"{tag}_{k}.png", at, d, w, (800, 1000) if "close" not in tag and "cyc" not in tag else (900, 900)); k += 1
        bpy.data.objects.remove(o); r_ and bpy.data.objects.remove(r_)
    log("looked", k)
sc = bpy.context.scene; [bpy.data.objects.remove(o) for o in list(sc.objects)]; sc.unit_settings.scale_length = .01; OPTV = .45 if not DRAFT else .7
if "shape" in DO: assemble(); [bpy.data.objects.remove(o) for o in list(sc.objects)]
D = dict(np.load(OUT/"work.npz")) if (OUT/"work.npz").exists() else None
if "paint" in DO: paint(D, int(OPT.get("size", 1024 if DRAFT else 2048))); [bpy.data.objects.remove(o) for o in list(sc.objects)]
if "look" in OPT: look(worn(D), OPT["look"])

def decimated(o, ratio): m = o.modifiers.new("d", "DECIMATE"); m.ratio = ratio; m.use_collapse_triangulate = True; me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = me; return o
def fbx(path, objs, **k): [x.select_set(False) for x in sc.objects]; [x.select_set(True) for x in objs]; bpy.context.view_layer.objects.active = objs[-1]; bpy.ops.export_scene.fbx(filepath=str(path), use_selection=True, mesh_smooth_type="FACE", axis_forward="-Z", axis_up="Y", bake_anim=False, path_mode="STRIP", use_tspace=False, **k)
def export(D):  # the skinned mesh goes out exactly as its bones rest: pose None. An empty pose would bend the fingers
    mats = [bpy.data.materials.new(n) for n in ("M_Gunnel", "M_GunnelHard", "M_GunnelVisor")]; o = figure(D, None, mats, "SK_Gunnel"); W = np.concatenate((full(D)[4], D["HW"]))
    for i, b in enumerate(BONES):
        g = o.vertex_groups.new(name=b[0]); w = W[:, i]
        for j in np.nonzero(w)[0]: g.add([int(j)], float(w[j]), "REPLACE")
    ad = bpy.data.armatures.new("Armature"); a = bpy.data.objects.new("Armature", ad); sc.collection.objects.link(a); bpy.context.view_layer.objects.active = a; bpy.ops.object.mode_set(mode="EDIT")
    for i, b in enumerate(BONES): e = ad.edit_bones.new(b[0]); e.head = V(REST[i]); e.tail = V(REST[i])+V((0, 0, 3)); e.roll = 0
    for b in BONES:
        if b[1]: ad.edit_bones[b[0]].parent = ad.edit_bones[b[1]]
    bpy.ops.object.mode_set(mode="OBJECT"); o.parent = a; m = o.modifiers.new("a", "ARMATURE"); m.object = a; fbx(OUT/"SK_Gunnel.fbx", [a, o], object_types={"ARMATURE", "MESH"}, add_leaf_bones=False, use_armature_deform_only=False); json.dump(dict(sheath=D["sheath"].tolist(), grip=GRIPAT.tolist(), HA=HA.tolist(), HT=HT.tolist(), HN=HN.tolist(), curl=CURL), open(OUT/"gunnel.json", "w")); log("SK", len(o.data.polygons))
    [bpy.data.objects.remove(x) for x in (o, a)]; hd = D["HW"][:, BI["head"]][D["ht"]].min(1) > .99; p = poses()["seat"]; R, T = solve(p); at = (T[BI["thigh_l"]]+T[BI["thigh_r"]])/2-ar(0, 0, 3); pick = lambda g: {**D, **dict(ht=D["ht"][g], huv=D["huv"][g], hn=D["hn"][g], mid=D["mid"][g])}; o = figure(pick((D["grp"] == 0) & ~hd), p, mats, "SM_PilotSeated")
    X = Matrix.Rotation(math.pi, 4, "Z")@Matrix.Translation(-V(at)); bm = bmesh.new()  # the two sticks she flies with
    for e, sg in (("_l", 1), ("_r", -1)):
        q = p["hand"+e]; ax = unit(ar(.10, 0, 1)); c = q["grip"]; f = np.array(frame(np.cross(ax, ar(0, 1, 0)), ax)); v, fs = lathe([(-20, 3.6), (-19, 3.4), (-17.5, 2.4), (-16, 2.7), (-14.5, 1.9), (-13.4, 1.3), (-6, 1.15), (-5.4, 1.5), (3.6, 1.55), (5.2, 1.8), (6.6, 1.6), (7.0, .9)], 18, c, f); vs = [bm.verts.new(x) for x in v]; [bm.faces.new([vs[i] for i in t]) for t in fs]
    me = bpy.data.meshes.new("sticks"); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); me.shade_smooth(); me.set_sharp_from_angle(angle=.7); i = int(np.nonzero(D["mid"] == RUBBER)[0][0]); uv = me.uv_layers.new(name="UVMap"); uv.uv.foreach_set("vector", np.tile(D["huv"][i].mean(0), len(me.loops)).astype(F)); k = bpy.data.objects.new("sticks", me); sc.collection.objects.link(k); [me.materials.append(m) for m in mats]; me.polygons.foreach_set("material_index", [1]*len(me.polygons))
    decimated(o, .42); log("seated", len(o.data.polygons)); [x.select_set(False) for x in sc.objects]; o.select_set(True); k.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.join(); o.data.transform(X); o.data.update(); fbx(OUT/"SM_PilotSeated.fbx", [o]); b = np.array([v.co for v in o.data.vertices]); h_ = figure(pick(hd), p, mats, "SM_PilotSeatedHead"); bm = bmesh.new(); bm.from_mesh(h_.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index == 0], context="FACES"); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS"); bm.to_mesh(h_.data); bm.free(); nk = T[BI["head"]]; h_.data.transform(Matrix.Rotation(math.pi, 4, "Z")@Matrix.Translation(-V(nk))); h_.data.materials.pop(index=0); fbx(OUT/"SM_PilotSeatedHead.fbx", [h_]); log("head pivot", np.array(X@V(nk)).round(2)); log("seated box", b.min(0).round(1), b.max(0).round(1), "hands", [(np.array(X@V(p["hand"+e]["grip"]))).round(1).tolist() for e in ("_l", "_r")]); return o
if "export" in DO: export(worn(D))
