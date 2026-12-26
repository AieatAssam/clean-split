"""The crater city on Ceres, as film shot 13 sees it: a mined-out pit under a tied-down pressure roof.
blender -b --factory-startup -P art/blender/city.py -- [only=City,CityRoof] [view=picture.png] [nobake] [noexport] [cam=x,y,z,tx,ty,tz,fov] [pool=x,y,z,r]
Metres, z up. The engine sees x, -y, z. Writes assets/game/film/SM_City*.fbx. Vertex colour: red is occlusion, green is 1 less rime, blue is lamp light (root of it).

What it is built on:
- gravity is .28 m/s2, so the air (one atmosphere, ten tonnes on every square metre) would lift the roof off. Nothing holds it up; a tendon every 34 m holds it down, into the rock.
- the pit was cut by miners with saws, in benches, like any open pit: vertical faces 8 to 15 m, treads of every width. The first homes are rooms cut into the faces, behind pressure doors.
- with a roof on, nothing needs walls against weather or strength against weight: light decks hang on the tendons, tens of metres up, and walkways run between them as thin as wire.
- a twelve-metre bench is a jump, up or down. Stairs are for loads and for the old streets inside the rock. People who move are off the ground.
- plants grow thin and very tall. The garden in the middle has the shape the mirror's light will have when it is trimmed: the round beam lands as an oval, twice as long as wide, long side under the Sun.
- rock is dark clay with ice in it; the white is salt from the same ground, used as limewash. Steel is plentiful, it comes in from the belt. Water is never left open."""
import bpy, sys, pathlib, math, random, numpy as np
from mathutils import Vector as V, Matrix, Quaternion
ROOT = pathlib.Path(__file__).resolve().parents[2]; A = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []; OPT = dict(a.split("=", 1) if "=" in a else (a, "1") for a in A)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
COL = dict(rock=(.105, .100, .094), cut=(.135, .138, .142), salt=(.50, .49, .46), steel=(.17, .165, .16), oxide=(.26, .085, .05), ochre=(.36, .25, .075), teal=(.085, .14, .14), cream=(.40, .37, .31), sheet=(.36, .345, .31), soil=(.045, .036, .027), moss=(.042, .062, .028),
           leafa=(.050, .062, .028), leafb=(.074, .082, .046), leafc=(.034, .046, .030), leafd=(.092, .098, .068), leafin=(.020, .026, .016), cropa=(.046, .060, .028), cropb=(.070, .076, .040), cropc=(.085, .080, .045), bark=(.16, .13, .10), paving=(.16, .152, .142), gravel=(.38, .365, .33), clay=(.085, .078, .070), dark=(.008, .008, .008), pane=(1, .62, .30), dim=(1, .58, .26), cool=(.75, .87, 1), rib=(.15, .148, .145), glass=(.012, .014, .017),
           patch=(.20, .19, .175), ice=(.42, .47, .52), p0=(.20, .075, .045), p1=(.075, .11, .15), p2=(.30, .21, .08), p3=(.11, .12, .095), p4=(.33, .31, .27), p5=(.05, .05, .055), skina=(.33, .20, .13), skinb=(.16, .09, .055), hair=(.03, .022, .016), hazard=(.42, .26, .03))
MAT = {}
def mat(n):
    if n in MAT: return MAT[n]
    m = bpy.data.materials.new("Y_ct_"+n); m.use_nodes = True; nt = m.node_tree; b = next(q for q in nt.nodes if q.type == "BSDF_PRINCIPLED"); c = COL[n]; b.inputs["Roughness"].default_value = .85
    if n in ("pane", "cool", "dim"): b.inputs["Base Color"].default_value = (0, 0, 0, 1); b.inputs["Emission Color"].default_value = (*c, 1); b.inputs["Emission Strength"].default_value = .22 if n == "dim" else 2.2
    else:
        a = nt.nodes.new("ShaderNodeVertexColor"); a.layer_name = "AO"; s = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(a.outputs["Color"], s.inputs[0]); mx = nt.nodes.new("ShaderNodeMixRGB"); mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1; mx.inputs[1].default_value = (*c, 1); r = nt.nodes.new("ShaderNodeMapRange"); r.inputs[3].default_value = .35; nt.links.new(s.outputs[0], r.inputs[0]); nt.links.new(r.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], b.inputs["Base Color"])
        p = nt.nodes.new("ShaderNodeMath"); p.operation = "POWER"; p.inputs[1].default_value = 2; nt.links.new(s.outputs[2], p.inputs[0]); k = nt.nodes.new("ShaderNodeMath"); k.operation = "MULTIPLY"; k.inputs[1].default_value = float(OPT.get("lampk", 1.6)); nt.links.new(p.outputs[0], k.inputs[0]); e = nt.nodes.new("ShaderNodeMixRGB"); e.blend_type = "MULTIPLY"; e.inputs[0].default_value = 1; e.inputs[1].default_value = (*c, 1); e.inputs[2].default_value = (1, .66, .36, 1); nt.links.new(e.outputs[0], b.inputs["Emission Color"]); nt.links.new(k.outputs[0], b.inputs["Emission Strength"])
    MAT[n] = m; return m

CAM = [float(q) for q in OPT.get("cam", "-30,-150,72,2,150,34,58").split(",")]; CAZ = math.atan2(CAM[4]-CAM[1], CAM[3]-CAM[0])
def off(x, y): d = math.atan2(y-CAM[1], x-CAM[0])-CAZ; return abs((d+math.pi) % math.tau-math.pi)  # how far off the lens's line a place is, as an angle
EYE = V(CAM[:3])
def seen(x, y, more=9.): return off(x, y) < math.radians(CAM[6]/2+more)
def aside(x, y): return (x-CAM[0])*math.sin(CAZ)-(y-CAM[1])*math.cos(CAZ)  # metres to the right of the lens's line
# ---- the lie of the land
FLOOR = 230.; W_ = [20, 14, 38, 12, 18, 30, 13, 17]; H_ = [9, 13, 8, 15, 10, 9, 12, 8]; NB = len(W_); E_ = [FLOOR+sum(W_[:k]) for k in range(NB)]; Z_ = [float(sum(H_[:k])) for k in range(NB+1)]; RIM = 400.; ROOFR = 408.
TH0, TH1, NT = math.radians(-20), math.radians(200), 4096; TH = np.linspace(TH0, TH1, NT)
def roofz(x, y): return 86.+46.*(1-(x*x+y*y)/410.**2)
def at(r, a, z=0.): return V((math.cos(a)*r, math.sin(a)*r, z))
def _edges():
    R = random.Random(41); e = np.zeros((NB, NT))
    for k in range(NB):
        amp = min(W_[k-1] if k else 14, W_[k])*.22; a = TH0-.2; xs, ys = [], []
        while a < TH1+.3: xs.append(a); ys.append(R.uniform(-amp, amp)); a += math.radians(R.uniform(6, 17))
        e[k] = E_[k]+np.interp(TH, xs, ys)
        for _ in range(R.randrange(5, 9)):  # bays sawn back into the face, and noses left standing
            c = R.uniform(TH0, TH1); hw = R.uniform(7, 22)/E_[k]; d = R.uniform(4, max(5, W_[k]-7))*(1 if R.random() < .7 else -.6); d = min(d, W_[k]-6); d = max(d, -(W_[k-1]-6 if k else 10)); e[k] += d*(np.abs(TH-c) < hw)
    for k in range(1, NB): e[k] = np.maximum(e[k], e[k-1]+4.5)
    e[NB-1] = np.minimum(e[NB-1], RIM-6)
    for k in range(NB-2, -1, -1): e[k] = np.minimum(e[k], e[k+1]-4.5)
    mg = (TH > MERGE[0]) & (TH < MERGE[1]); e[3][mg] = e[3][mg].mean(); e[4][mg] = e[3][mg]+.8  # here two benches were taken as one: a cliff of 25 m, and the great chamber in it
    return e
MERGE = (math.radians(84), math.radians(97)); SLIP = (math.radians(110), math.radians(123)); NEWQ = (math.radians(58), math.radians(76))  # as the lens sees the wall: a cliff with the great chamber, an old slip nobody cleared, a quarter still being cut
EDGE = _edges()
def slipw(th): return float(np.clip(1-abs((th-(SLIP[0]+SLIP[1])/2)/((SLIP[1]-SLIP[0])/2))**4, 0, 1))
def slipz(r, th): e2, e6 = edge(2, th)-6, edge(6, th)-3; return Z_[2]+(Z_[6]-Z_[2])*min(1, max(0, (r-e2)/(e6-e2)))**1.15
def inslip(k, th): return 2 <= k <= 5 and SLIP[0]-.01 < th < SLIP[1]+.01
def newq(k, th): return k >= 4 and NEWQ[0] < th < NEWQ[1]
def edge(k, th): return float(np.interp(th, TH, EDGE[k]))
def level(x, y):  # which bench a place is on: 0 the floor
    th = math.atan2(y, x); th = th if th > -math.pi/2 else th+math.tau; r = math.hypot(x, y); return sum(1 for k in range(NB) if edge(k, th) <= r)
def groundz(x, y):
    th = math.atan2(y, x); r = math.hypot(x, y); w = slipw(th) if SLIP[0] < th < SLIP[1] and edge(2, th)-6 < r < edge(6, th)-3 else 0; z = Z_[level(x, y)]; return z+(slipz(r, th)-z)*w
SUN = V((.612, -.612, .5)).normalized(); GARDEN = V((0, 142, 0)); GA, GB = 72., 36.; GU = V((1, -1, 0)).normalized(); GV = V((1, 1, 0)).normalized()  # the garden: long under the Sun
def gard(x, y): p = V((x, y, 0))-GARDEN; return math.hypot(p.dot(GU)/GA, p.dot(GV)/GB)
W1, W2 = math.radians(37), math.radians(135); N1 = V((-math.sin(W1), math.cos(W1), 0)); N2 = V((-math.sin(W2), math.cos(W2), 0)); D1 = V((math.cos(W1), math.sin(W1), 0)); D2 = V((math.cos(W2), math.sin(W2), 0)); PITCH = 17.
def node(a, b):  # where rib a of the one family crosses rib b of the other
    det = N1.x*N2.y-N1.y*N2.x; return V(((a*PITCH*N2.y-b*PITCH*N1.y)/det, (N1.x*b*PITCH-N2.x*a*PITCH)/det, 0))
TIES = [(a, b, node(a, b)) for a in range(-24, 25, 2) for b in range(-24, 25, 2) if node(a, b).length < 396 and node(a, b).y > -120 and seen(*node(a, b).xy, 14)]
import time; T0 = time.time()
def leafcard(path, n=512, seed=5):  # one spray of small leaves on a card: a metre of it holds some hundreds, four or five centimetres each
    import zlib, struct; r = np.random.RandomState(seed); img = np.zeros((n, n, 4), np.float32); img[..., :3] = (.5, .56, .40); yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    def seg(x0, y0, x1, y1, w, col):
        d = np.array((x1-x0, y1-y0)); L = float(np.hypot(*d))+1e-6; t = np.clip(((xx-x0)*d[0]+(yy-y0)*d[1])/L/L, 0, 1); m = np.hypot(xx-x0-t*d[0], yy-y0-t*d[1]) < w; img[m, :3] = col; img[m, 3] = 1
    tw = []
    for i in range(7): a = r.uniform(0, 6.3); l0 = r.uniform(.25, .47)*n; tw.append((a, l0)); seg(n/2, n/2, n/2+math.cos(a)*l0, n/2+math.sin(a)*l0, 1.6, (.30, .26, .20))
    for i in range(520):
        a, l0 = tw[r.randint(len(tw))]; t = r.uniform(.1, 1.05)**.7; cx = n/2+math.cos(a)*l0*t+r.normal(0, 26); cy = n/2+math.sin(a)*l0*t+r.normal(0, 26); L = r.uniform(11, 19); W = L*r.uniform(.36, .5); an = r.uniform(0, 6.3); c, s_ = math.cos(an), math.sin(an)
        x0, x1, y0, y1 = int(max(0, cx-L-2)), int(min(n, cx+L+2)), int(max(0, cy-L-2)), int(min(n, cy+L+2))
        if x1 <= x0 or y1 <= y0 or min(cx, cy) < L+3 or max(cx, cy) > n-L-3: continue
        u_ = (xx[y0:y1, x0:x1]-cx)*c+(yy[y0:y1, x0:x1]-cy)*s_; v_ = -(xx[y0:y1, x0:x1]-cx)*s_+(yy[y0:y1, x0:x1]-cy)*c; wd = W*np.clip(1-(u_/L)**2, 0, 1)**.75*(1-.25*u_/L); m = (np.abs(v_) < wd) & (np.abs(u_) < L)
        tone = (.55+.75*i/520)*r.uniform(.8, 1.2); col = np.array((.50*r.uniform(.85, 1.2), .56, .40*r.uniform(.7, 1.2)))*tone; sh = 1-.28*np.clip(np.abs(v_)/(wd+1e-3), 0, 1)+.25*(np.abs(v_) < .8)
        w = img[y0:y1, x0:x1]; w[m, :3] = (col[None, :]*sh[m][:, None]); w[m, 3] = 1
    raw = b"".join(b"\0"+(np.clip(img[y], 0, 1)*255).astype(np.uint8).tobytes() for y in range(n)); ch = lambda t, d: struct.pack(">I", len(d))+t+d+struct.pack(">I", zlib.crc32(t+d) & 0xffffffff)
    open(path, "wb").write(b"\x89PNG\r\n\x1a\n"+ch(b"IHDR", struct.pack(">IIBBBBB", n, n, 8, 6, 0, 0, 0))+ch(b"IDAT", zlib.compress(raw, 9))+ch(b"IEND", b"")); print("LOG leafcard cover %.2f" % float(img[..., 3].mean()), flush=True)
def tick(n): print("LOG t %-12s %.0f s" % (n, time.time()-T0), flush=True)

class Many:  # thousands of plain boxes, rods and lumps written straight into lists
    def __init__(s, far=True): s.v = []; s.f = []; s.k = []; s.sm = []; s.m = []; s.far = far
    def slot(s, n):
        if n not in s.m: s.m.append(n)
        return s.m.index(n)
    def put(s, v, f, m, smooth=False): o = len(s.v); k = s.slot(m); s.v += v; s.f += [[i+o for i in q] for q in f]; s.k += [k]*len(f); s.sm += smooth if isinstance(smooth, list) else [smooth]*len(f)
    def quad(s, a, b, c, d, m): s.put([V(a), V(b), V(c), V(d)], [[0, 1, 2, 3]], m)
    def box(s, c, d, m, rot=None):
        c = V(c); v = [c+((rot @ p) if rot else p) for x in (-.5, .5) for y in (-.5, .5) for z in (-.5, .5) for p in [V((x*d[0], y*d[1], z*d[2]))]]; s.put(v, [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]], m)
    def cyl(s, a, b, r, m, r2=None, n=8, cap=True):
        a, b = V(a), V(b); q = (b-a).to_track_quat("Z", "Y"); r2 = r if r2 is None else r2
        if r < .2 and s.far: w = ((a+b)/2-EYE).length*.00038; r, r2 = max(r, w), max(r2, w*.8)  # nothing in the picture is thinner than a pixel: a wire that is would crawl
        v = [p+(q @ V((math.cos(j*math.tau/n)*w, math.sin(j*math.tau/n)*w, 0))) for p, w in ((a, r), (b, r2)) for j in range(n)]; s.put(v, [[j, (j+1) % n, n+(j+1) % n, n+j] for j in range(n)]+([list(range(n))[::-1], list(range(n, 2*n))] if cap else []), m, [n > 5]*n+([False]*2 if cap else []))
    def prism(s, c, z0, z1, r, n, ph, m, sq=(1, 1)):  # an upright slab with n sides
        c = V(c); v = [V((c.x+math.cos(ph+j*math.tau/n)*r*sq[0], c.y+math.sin(ph+j*math.tau/n)*r*sq[1], z)) for z in (z0, z1) for j in range(n)]; s.put(v, [[j, (j+1) % n, n+(j+1) % n, n+j] for j in range(n)]+[list(range(n))[::-1], list(range(n, 2*n))], m)
    def ball(s, c, r, m, sq=(1, 1, 1), n=8, low=-2., rot=None):
        c = V(c); k = max(3, n//2); v = []
        for i in range(k+1):
            t = low+(math.pi/2-low)*i/k if low > -1.5 else -math.pi/2+math.pi*i/k
            for j in range(n): a = j*math.tau/n; p = V((math.cos(a)*math.cos(t)*r*sq[0], math.sin(a)*math.cos(t)*r*sq[1], math.sin(t)*r*sq[2])); v.append(c+((rot @ p) if rot else p))
        s.put(v, [[i*n+j, i*n+(j+1) % n, (i+1)*n+(j+1) % n, (i+1)*n+j] for i in range(k) for j in range(n)], m, True)
    def done(s, name):
        me = bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in s.v], [], s.f); me.polygons.foreach_set("material_index", s.k); me.polygons.foreach_set("use_smooth", s.sm); [me.materials.append(mat(m)) for m in s.m]; uv = me.uv_layers.new(name="UVMap").data; lf = {i for i, m in enumerate(s.m) if m[:4] == "leaf" and m != "leafin"}; C4 = ((0, 0), (1, 0), (1, 1), (0, 1))
        for q in me.polygons:  # a leaf card carries the whole picture of a spray
            if q.material_index in lf and q.loop_total == 4: [setattr(uv[q.loop_start+i], "uv", C4[i]) for i in range(4)]
        o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); return o
LAMPS = []  # (place, strength)
def lamp(b, p, i=1., kind="pane", size=.35): p = V(p); size = max(size, (p-EYE).length*.0019); b.box(p, (size, size, size*.5), kind); LAMPS.append((p-V((0, 0, .4)), i))
def tuft(b, c, r, n, R, s=.5, mats=("leafa", "leafb", "leafc")):  # sprays of leaves, turned every way: mostly gaps
    c = V(c)
    for _ in range(n):
        p = c+V((R.gauss(0, .45)*r[0], R.gauss(0, .45)*r[1], R.gauss(0, .45)*r[2])); q = Quaternion((R.gauss(0, 1), R.gauss(0, 1), R.gauss(0, 1), R.gauss(0, 1))).normalized(); x, y = q @ V((s*R.uniform(.6, 1.3), 0, 0)), q @ V((0, s*R.uniform(.4, .9), 0)); b.quad(p-x-y, p+x-y, p+x+y, p-x+y, R.choice(mats))
SUITS = ("p0", "p1", "p2", "p3", "p4", "p5", "p3", "p1")
def person(b, p, R, pose=None, yaw=None, su=None):  # grown in a thirtieth of a g: long and thin. One-piece work clothes, a cap or bare head
    p = V(p); pose = pose or R.choice(("stand", "stand", "stand", "lope", "lope", "talk")); h = R.uniform(1.72, 2.05) if R.random() < .88 else R.uniform(1.1, 1.4); g = h/1.8; a = R.random()*math.tau if yaw is None else yaw; x = V((math.cos(a), math.sin(a), 0)); y = V((-x.y, x.x, 0)); Z = V((0, 0, 1)); su = su or R.choice(SUITS); sk = R.choice(("skina", "skina", "skinb"))
    st = dict(stand=R.uniform(.05, .2), rail=R.uniform(.15, .3), talk=R.uniform(.1, .25), lope=R.uniform(.7, 1.1), leap=R.uniform(.9, 1.3))[pose]; lean = dict(stand=.0, rail=.0, talk=.02, lope=.12, leap=.22)[pose]*h
    if pose == "lope": p = p+Z*R.uniform(.1, .7)
    hip = p+Z*h*.51; neck = hip+Z*h*.31+x*lean
    if pose == "rail": neck = hip+Z*h*.29+x*h*.10
    for k in (-1, 1):
        knee = hip+y*.085*g*k+x*st*k*.20*g-Z*h*.245+(x*.10*g if pose in ("lope", "leap") and k < 0 else V()); foot = p+y*.10*g*k+x*st*k*.42*g+(Z*h*.16-x*.18*g if pose in ("lope", "leap") and k < 0 else V())
        b.cyl(hip+y*.08*g*k, knee, .085*g, su, r2=.065*g, n=5, cap=False); b.cyl(knee, foot+Z*.06, .062*g, su, r2=.05*g, n=5, cap=False); b.box(foot+Z*.04+x*.05, (.24*g, .10*g, .08), "p5", x.to_track_quat("X", "Z"))
        sh = neck+y*.185*g*k-Z*.05; out = R.uniform(.02, .10)+(.35 if pose == "leap" else .25*R.random() if pose == "talk" and k > 0 else 0); el = sh-Z*h*.155*(1-out)+y*k*h*.155*out-x*st*k*.10; hd = el-Z*h*.13*(1-out*1.5)+x*(.06+.10*R.random())+y*k*.08*out
        if pose == "rail": hd = p+x*.47+y*k*R.uniform(.12, .3)+Z*1.12; el = sh.lerp(hd, .5)-Z*.10+y*k*.10  # both forearms on the rail
        b.cyl(sh, el, .052*g, su, r2=.045*g, n=5, cap=False); b.cyl(el, hd, .043*g, su, r2=.036*g, n=5, cap=False); b.ball(hd, .045*g, sk, n=5)
    b.cyl(hip-Z*.05, neck-Z*.02, .135*g, su, r2=.175*g, n=7); b.ball(neck-Z*.03, .175*g, su, (1, 1, .45), n=7, low=0.); hc = neck+Z*h*.095+x*.02; b.ball(hc, .105*g, sk, (1, .9, 1.18), n=7); R.random() < .7 and b.ball(hc+Z*.035-x*.015, .112*g, R.choice(("hair", "hair", "p4", "p2", "p5")), (1, .92, 1.0), n=7, low=.15)

# ---- the ground: the floor as a square net fine enough to hold a lamp's pool, the benches as a net that follows their edges
def CityGround():
    R = random.Random(8); vs, fs, ms = [], [], []; names = ["clay", "soil", "moss", "gravel", "paving", "rock", "cut"]; [mat(n) for n in names]
    du, dv = 8.5/6, 34/20; nu, nv = int(2*(FLOOR+40)/du), int(2*(FLOOR+40)/dv); U1, U2 = np.meshgrid((np.arange(nu+1)-nu//2)*du, (np.arange(nv+1)-nv//2)*dv, indexing="ij"); det = N1.x*N2.y-N1.y*N2.x; X, Y = (U1*N2.y-U2*N1.y)/det, (N1.x*U2-N2.x*U1)/det  # the net runs with the roof's ribs, as the beds do
    Z = (_fbm(X/40, Y/40, 3)*.5+_fbm(X/6, Y/6, 9)*.06)*np.clip((np.hypot(X, Y)-30)/60, 0, 1); cx, cy = (X[:-1, :-1]+X[1:, 1:])/2, (Y[:-1, :-1]+Y[1:, 1:])/2; cr = np.hypot(cx, cy); ct = np.arctan2(cy, cx); ct = np.where(ct < -math.pi/2, ct+math.tau, ct); keep = (cr < np.interp(ct, TH, EDGE[0])+2.5) & (ct > TH0) & (ct < TH1)
    gu = ((cx-GARDEN.x)*GU.x+(cy-GARDEN.y)*GU.y)/GA; gv = ((cx-GARDEN.x)*GV.x+(cy-GARDEN.y)*GV.y)/GB; g = np.hypot(gu, gv); u1 = (U1[:-1, :-1]+U1[1:, 1:])/2; u2 = (U2[:-1, :-1]+U2[1:, 1:])/2
    m = np.zeros(cx.shape, int); bed = (np.mod(u1, 8.5) > 2*du) & (np.mod(u2, 34) > 2*dv) & (g > 1.4) & (cr < np.interp(ct, TH, EDGE[0])-14) & (cr > 20); m[bed] = 1; m[(g < 1)] = 2
    i = np.arange((nu+1)*(nv+1)).reshape(nu+1, nv+1); f = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1)[keep]; vs.append(np.stack([X, Y, Z], -1).reshape(-1, 3)); fs.append(f); ms.append(m[keep]); off = (nu+1)*(nv+1)
    # benches: every row follows the edge of its bench, so a face stays a face however the edge wanders
    nt = 1100; th = np.linspace(TH0, TH1, nt); rows = []
    for k in range(NB):
        e = np.interp(th, TH, EDGE[k]); en = np.interp(th, TH, EDGE[k+1]) if k+1 < NB else np.full(nt, RIM); rough = lambda s: _fbm(th*e/7, np.full(nt, s*1.0), 20+k*3+s, 3)*.5
        rows += [(e-.05, np.full(nt, Z_[k]), 6, k), (e+.10+rough(1), np.full(nt, Z_[k]+H_[k]*.34), 6, k), (e+.02+rough(2), np.full(nt, Z_[k]+H_[k]*.67), 6, k), (e+.12, np.full(nt, Z_[k+1]), 6, k), (e+.5, np.full(nt, Z_[k+1]+.02), 5, k)]
        rows += [(e+(en-e)*t, np.full(nt, Z_[k+1])+_fbm(th*e/9, np.full(nt, t*7), 50+k, 3)*.10, 5, k) for t in (.2, .4, .6, .8, .97)]
    rows += [(np.full(nt, RIM), np.full(nt, Z_[NB]), 6, 9), (np.full(nt, RIM+2.5), np.full(nt, Z_[NB]+1.6), 6, 9), (np.full(nt, ROOFR+.5), np.full(nt, roofz(ROOFR, 0)+.5), 6, 9)]
    sw = np.clip(1-np.abs((th-(SLIP[0]+SLIP[1])/2)/((SLIP[1]-SLIP[0])/2))**4, 0, 1); e2 = np.interp(th, TH, EDGE[2])-6; e6 = np.interp(th, TH, EDGE[6])-3; rows2 = []
    for r, z, m_, k in rows:  # the slip: benches gone under a fan of fallen rock
        if 2 <= k <= 5 or (k == 1 and False): t = np.clip((r-e2)/(e6-e2), 0, 1); zs = Z_[2]+(Z_[6]-Z_[2])*t**1.15+(_fbm(th*r/5, r/5, 77, 4)*1.6)*np.sin(t*math.pi)**.5; w = sw*((r > e2) & (r < e6)); z = z+(zs-z)*w
        rows2.append((r, z, m_, k))
    rows = rows2
    G = np.stack([np.stack([r*np.cos(th), r*np.sin(th), z], -1) for r, z, _, _k in rows]); nr = len(rows); i = off+np.arange(nr*nt).reshape(nr, nt); f = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4); vs.append(G.reshape(-1, 3)); fs.append(f); mm = np.repeat(np.array([q[2] for q in rows[1:]])[:, None], nt-1, 1); kk = np.array([q[3] for q in rows[1:]]); thc = (th[:-1]+th[1:])/2; mm[np.ix_((kk >= 2) & (kk <= 5), sw[:-1] > .25)] = 5; mm[np.ix_((kk >= 4) & (kk < 9), (thc > NEWQ[0]) & (thc < NEWQ[1]))] = 6; ms.append(mm.ravel())
    v = np.concatenate(vs); f = np.concatenate(fs); k = np.concatenate(ms); me = bpy.data.meshes.new("CityGround"); me.vertices.add(len(v)); me.vertices.foreach_set("co", v.astype(np.float32).ravel()); me.loops.add(f.size); me.loops.foreach_set("vertex_index", f.ravel()); me.polygons.add(len(f)); me.polygons.foreach_set("loop_start", np.arange(0, f.size, 4)); me.polygons.foreach_set("loop_total", np.full(len(f), 4)); me.update(calc_edges=True); me.polygons.foreach_set("material_index", k); [me.materials.append(mat(q)) for q in names]; me.uv_layers.new(name="UVMap"); me.validate(); o = bpy.data.objects.new("CityGround", me); sc.collection.objects.link(o); return o
def _vn(x, y, s): xi, yi = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64); fx, fy = x-xi, y-yi; fx, fy = fx*fx*(3-2*fx), fy*fy*(3-2*fy); h = lambda a, b: ((np.sin(a*127.1+b*311.7+s*74.7)*43758.5453) % 1.); return (h(xi, yi)*(1-fx)+h(xi+1, yi)*fx)*(1-fy)+(h(xi, yi+1)*(1-fx)+h(xi+1, yi+1)*fx)*fy
def _fbm(x, y, s, o=4): return sum((_vn(x*2**k+17*k, y*2**k+9*k, s+k)-.5)*.5**k for k in range(o))

# ---- the roof and what holds it down
def roof(b):
    P = lambda p, d=0.: V((p.x, p.y, roofz(p.x, p.y)+d)); R = random.Random(5)
    for D, N in ((D1, N1), (D2, N2)):
        for i in range(-24, 25):
            c = i*PITCH; heavy = i % 2 == 0
            if abs(c) >= ROOFR-2: continue
            L = math.sqrt(ROOFR**2-c*c); m = max(2, int(2*L/24)); pts = [N*c+D*(-L+2*L*j/m) for j in range(m+1)]
            for p, q in zip(pts, pts[1:]):
                if max(p.y, q.y) < -150 or not (seen(p.x, p.y, 16) or seen(q.x, q.y, 16)): continue
                a, z = P(p), P(q); rot = (z-a).to_track_quat("X", "Z"); mid = (a+z)/2; l = (z-a).length+.05
                if heavy: b.box(mid-V((0, 0, 1.45)), (l, .42, 2.5), "rib", rot); b.box(mid-V((0, 0, .22)), (l, 1.15, .24), "rib", rot); b.box(mid-V((0, 0, 2.72)), (l, 1.15, .22), "rib", rot)
                else: b.box(mid-V((0, 0, .75)), (l, .38, 1.1), "rib", rot)
    for a in range(-24, 24):  # the panes: glass that has been up for sixty years, and plate where glass was lost
        for c in range(-24, 24):
            q = [node(a+i, c+j) for i, j in ((0, 0), (1, 0), (1, 1), (0, 1))]
            if max(p.length for p in q) > ROOFR or max(p.y for p in q) < -150 or not seen(q[0].x, q[0].y, 16): continue
            h = R.random(); b.quad(*[P(p, .05) for p in q], "patch" if h < .07 else "glass")
    for i in range(96):  # the ring the roof is tied to
        a0, a1 = TH0+(TH1-TH0)*i/96, TH0+(TH1-TH0)*(i+1)/96; p, q = at(ROOFR, a0), at(ROOFR, a1); m = (p+q)/2; b.box(V((m.x, m.y, roofz(m.x, m.y)-1.2)), ((q-p).length+.1, 3.0, 3.4), "rib", (q-p).to_track_quat("X", "Z"))
def tendon(b, p, R, full=True, r=.19):  # one tie: an anchor let into the rock, a bundle of rods, a spread foot under the roof node
    z0 = groundz(p.x, p.y); z1 = roofz(p.x, p.y)-2.9; g = V((p.x, p.y, z0)); t = V((p.x, p.y, z1)); b.cyl(g+V((0, 0, .1)), t-V((0, 0, 5)), r, "rib", n=6, cap=False); b.cyl(t-V((0, 0, 5)), t, r+.03, "rib", r2=1.4, n=6, cap=False)
    if full: b.prism(g, z0, z0+1.1, 2.6, 8, R.random(), "rock"); b.prism(g, z0+1.1, z0+1.5, 1.5, 8, R.random(), "steel"); b.cyl(g+V((0, 0, 1.5)), g+V((0, 0, 4.2)), .55, "hazard" if R.random() < .12 else "steel", r2=.30, n=8, cap=False)
    return z0, z1
SIDE = ("sheet", "cream", "sheet", "steel", "sheet", "teal", "cream", "steel", "sheet", "cream", "oxide")
def deck(b, c, z, rad, R, people=True):  # a floor hung on a tendon: somebody's rooms, a rail, a lamp, washing, a plant that has been let go
    n = R.choice((6, 6, 8, 5)); ph = R.random()*math.tau; b.prism(c, z-.22, z, rad, n, ph, "steel"); P = lambda j, f=1., dz=0.: V((c.x+math.cos(ph+j*math.tau/n)*rad*f, c.y+math.sin(ph+j*math.tau/n)*rad*f, z+dz))
    for j in range(n):
        if R.random() < .7: b.cyl(P(j), V((c.x, c.y, z+R.uniform(4.2, 5.2))), .035, "steel", n=3, cap=False)  # stays up to the tendon
        k = R.random()
        if k < .45: a, e = P(j, .98), P(j+1, .98); m = (a+e)/2; b.box(m+V((0, 0, .5)), ((e-a).length, .06, R.choice((.9, 1.0, 1.1))), R.choice(SIDE), (e-a).to_track_quat("X", "Z"))
        elif k < .9: a, e = P(j, .98, 1.0), P(j+1, .98, 1.0); b.cyl(a, e, .03, "steel", n=3, cap=False); b.cyl(P(j, .98), a, .03, "steel", n=3, cap=False)
    for _ in range(R.choice((1, 1, 2))):
        a = R.random()*math.tau; d = rad*R.uniform(.38, .5); w, l, h = R.uniform(2.2, rad*.62), R.uniform(2.0, rad*.5), R.uniform(2.2, 2.7); q = Quaternion((0, 0, 1), a); o = V((c.x+math.cos(a)*d, c.y+math.sin(a)*d, z)); b.box(o+V((0, 0, h/2)), (l, w, h), R.choice(SIDE), q); b.box(o+V((0, 0, h+.04)), (l+.5, w+.5, .08), R.choice(("steel", "sheet")), q)
        for s in (-1, 1):
            if R.random() < .75: lit = R.random() < .5; b.box(o+(q @ V((l/2+.02, s*w*.22, h*.55))), (.06, w*.26, R.uniform(.8, 1.4)), "pane" if lit else "dark", q); lit and LAMPS.append((o+(q @ V((l/2+1.2, s*w*.22, 1.2))), .35))
    R.random() < .75 and lamp(b, V((c.x+R.uniform(-1, 1), c.y+R.uniform(-1, 1), z+R.uniform(3.0, 3.8))), R.uniform(.5, 1.0), size=.3)
    if R.random() < .35: j = R.randrange(n); tuft(b, P(j, .95, -.6), (1.2, 1.2, 1.6), 26, R, .4)
    if R.random() < .3: a, e = P(0, .9, 1.9), P(n//2, .9, 1.9); b.cyl(a, e, .012, "steel", n=3, cap=False); [b.quad(a.lerp(e, t), a.lerp(e, t+.07), a.lerp(e, t+.07)-V((0, 0, w)), a.lerp(e, t)-V((0, 0, w)), R.choice(("sheet", "p1", "p0", "cream", "p3"))) for t in (.1, .22, .34, .5, .62, .78) for w in [R.uniform(.6, 1.3)] if R.random() < .7]
    if people:
        for _ in range(R.choice((0, 0, 1, 1, 2))): a = R.random()*math.tau; person(b, V((c.x+math.cos(a)*rad*.8, c.y+math.sin(a)*rad*.8, z)), R, "stand")
def walkway(b, a, e, R, people=True):  # two wires, a strip to put your feet on, and a hand line. It hardly sags
    a, e = V(a), V(e); L = (e-a).length; n = max(4, int(L/5)); sag = L*.018; P = lambda t, dz=0.: a.lerp(e, t)+V((0, 0, dz-sag*4*t*(1-t))); side = (e-a).cross(V((0, 0, 1))).normalized()*.45
    for i in range(n):
        p, q = P(i/n), P((i+1)/n); b.box((p+q)/2, ((q-p).length+.02, .9, .05), "steel", (q-p).to_track_quat("X", "Z"))
        for s in (-1, 1): b.cyl(P(i/n, 1.05)+side*s, P((i+1)/n, 1.05)+side*s, .022, "steel", n=3, cap=False); i % 2 == 0 and b.cyl(p+side*s, P(i/n, 1.05)+side*s, .016, "steel", n=3, cap=False)
    if people:
        for _ in range(int(L/22*R.random()+.6)): t = R.uniform(.1, .9); person(b, P(t, .03), R, R.choice(("stand", "lope")), math.atan2((e-a).y, (e-a).x)+(0 if R.random() < .5 else math.pi))
    if L > 30: m = P(.5, -.3); lamp(b, m, .5, size=.22)
def crown(b, o, r, R, mats):  # a head of leaf: a few soft lumps run together, the rim hanging, loose sprays to break the outline
    for _ in range(R.choice((3, 4, 4, 5))):
        q = o+V((R.gauss(0, .38)*r, R.gauss(0, .38)*r, R.gauss(0, .14)*r)); k = r*R.uniform(.5, .8); sz = R.uniform(.42, .62); b.ball(q, k*.82, "leafin", (1, 1, sz), n=8, low=-.5)  # the lump is only the dark inside of it; what one sees is leaf
        for _ in range(14): a = R.random()*6.3; t = math.asin(R.uniform(-.35, 1)); tuft(b, q+V((math.cos(a)*math.cos(t)*k, math.sin(a)*math.cos(t)*k, math.sin(t)*k*sz)), (k*.12, k*.12, k*.08), 1, R, R.uniform(.9, 1.45), mats)
    for _ in range(9): a = R.random()*6.3; d = r*R.uniform(.75, 1.1); tuft(b, o+V((math.cos(a)*d, math.sin(a)*d, -r*R.uniform(.22, .5))), (r*.22, r*.22, r*.45), 7, R, .75, mats)  # in a thirtieth of a g a spray still hangs, slowly
    for _ in range(7): a = R.random()*6.3; d = r*R.uniform(0, .9); tuft(b, o+V((math.cos(a)*d, math.sin(a)*d, r*R.uniform(.25, .5))), (r*.3, r*.3, r*.16), 6, R, .7, mats)
def spire(b, c, h, R, mats=("leafa", "leafb", "leafc")):  # a tree that has never carried its own weight: a whip of a trunk that forks high and wide, every limb ending in a head of leaf bigger than the trunk should bear
    c = V(c); pts = [c]; d = V((R.gauss(0, .03), R.gauss(0, .03), 1)); n = 5
    for i in range(n): d = (d+V((R.gauss(0, .07), R.gauss(0, .07), 0))).normalized(); pts.append(pts[-1]+d*h/n)
    for i in range(n): b.cyl(pts[i], pts[i+1], .34-.05*i, "bark", r2=.34-.05*(i+1), n=6, cap=False)
    R.random() < .5 and crown(b, pts[-1]+V((0, 0, .5)), (1.5+h*.04)*R.uniform(.8, 1.2), R, mats)
    for i in range(2, n+1):
        for _ in range(R.choice((0, 1, 1, 2)) if i < n else 2):
            a = R.random()*6.3; L = h*R.uniform(.10, .22)*(1.25-.12*i); o = pts[i]-(pts[i]-pts[i-1])*R.random()*.6; m = o+V((math.cos(a)*L*.55, math.sin(a)*L*.55, L*.5)); e = m+V((math.cos(a+R.gauss(0, .4))*L*.5, math.sin(a+R.gauss(0, .4))*L*.5, L*R.uniform(.05, .35)))
            b.cyl(o, m, .13, "bark", r2=.09, n=5, cap=False); b.cyl(m, e, .09, "bark", r2=.04, n=4, cap=False); crown(b, e+V((0, 0, .4)), (1.6+h*.05)*R.uniform(.75, 1.25), R, mats)
            if R.random() < .4: e2 = m+V((math.cos(a+1.3)*L*.4, math.sin(a+1.3)*L*.4, L*.2)); b.cyl(m, e2, .07, "bark", r2=.03, n=4, cap=False); crown(b, e2, (1.2+h*.035)*R.uniform(.8, 1.2), R, mats)
    for j in range(2): a = R.random()*6.3; b.cyl(pts[2], c+V((math.cos(a)*h*.12, math.sin(a)*h*.12, 0)), .012, "steel", n=3, cap=False)
def vine(b, c, z0, z1, R):  # something has climbed the tendon
    z = z0+1
    while z < z1: r = R.uniform(.7, 1.5); tuft(b, V((c.x, c.y, z)), (r, r, 1.6), 12, R, .42); z += R.uniform(1.2, 3.2)
def hull(b, c, yaw, L, r, R, m=None):  # one of the first homes: a pressure hull brought down in one piece, lived in ever since. c on the ground under its middle
    c = V(c); q = Quaternion((0, 0, 1), yaw); x = q @ V((1, 0, 0)); y = q @ V((0, 1, 0)); o = c+V((0, 0, r+.5)); m = m or R.choice(("cream", "sheet", "sheet", "steel", "teal")); b.cyl(o-x*L/2, o+x*L/2, r, m, n=14, cap=False)
    for s in (-1, 1): b.ball(o+x*s*L/2, r, m, (.45, 1, 1), n=14, low=0., rot=q @ Quaternion((0, 1, 0), s*math.pi/2)); b.box(c+x*s*L*.3+V((0, 0, .4)), (.5, r*1.7, .8), "rock", q)
    for i in range(int(L/3)+1): t = -L/2+i*L/max(1, int(L/3)); b.cyl(o+x*(t-.08), o+x*(t+.08), r*1.03, "steel", n=14, cap=False)
    for i in range(int(L/2.4)):
        t = -L/2+1.2+i*2.4
        for s in (-1, 1):
            if R.random() < .6: lit = R.random() < .45; b.box(o+x*t+y*s*r*.985+V((0, 0, .25)), (.7, .08, .7), "pane" if lit else "dark", q); lit and LAMPS.append((o+x*t+y*s*(r+1.3)-V((0, 0, r*.4)), .4))
    b.cyl(o+x*(L/2+r*.40), o+x*(L/2+r*.52), .95, "steel", n=10); return o
def opening(b, o, u, nrm, w, h, lit, R, frame="steel"):  # a hole sawn in a face: o the middle of its sill, u along the face, nrm out of the rock
    Z = V((0, 0, 1)); q = Matrix((u, -nrm, Z)).transposed().to_quaternion(); c = o+Z*h/2+nrm*.06; b.box(c, (w, .10, h), "pane" if lit else "dark", q)
    if frame: b.box(o+Z*(h+.09)+nrm*.14, (w+.36, .30, .18), frame, q); [b.box(c+u*s*(w/2+.09)+nrm*.08, (.18, .30, h), frame, q) for s in (-1, 1)]
    if lit: LAMPS.append((o+nrm*1.6+Z*h*.4, .30+.25*w))
def hall(b, o, u, nrm, q, w, h, R):  # a works or a meeting hall: a glazed front built out from the face, two floors, and behind the glass what people put in windows
    Z = V((0, 0, 1)); D = 1.5; ns = 2 if h > 7 else 1; nb = max(3, int(w/3.2)); bw = w/nb
    for s in (-1, 1): b.box(o+u*s*(w/2+.35)+Z*h/2+nrm*D/2, (.7, D+.3, h+.3), "cut", q)
    b.box(o+Z*(h+.4)+nrm*D/2, (w+1.6, D+.5, .8), "cut", q); [b.box(o+Z*(j*h/ns)+nrm*D/2, (w, D, .3), "cut", q) for j in range(ns)]
    for i in range(nb+1): b.box(o+u*(-w/2+i*bw)+Z*h/2+nrm*D, (.2, .16, h), "steel", q)
    for j in range(ns):
        z0 = j*h/ns+.3; hh = h/ns-.5; b.box(o+Z*(z0+hh*.62)+nrm*D, (w, .12, .12), "steel", q)
        for i in range(nb):
            c = o+u*(-w/2+(i+.5)*bw)+Z*z0; k = R.random()
            if k < .30: f = R.uniform(.35, 1.); m = R.choice(("sheet", "cream", "teal", "sheet", "p3")); b.box(c+Z*(hh-hh*f/2)+nrm*(D-.25), (bw*R.uniform(.5, .98), .05, hh*f), m, q)  # a curtain, drawn part of the way
            elif k < .50: tuft(b, c+Z*R.uniform(.6, 1.6)+nrm*.9, (bw*.3, .3, 1.2), 12, R, .4)
            elif k < .72: b.box(c+Z*(hh-.4)+nrm*.7, (R.uniform(.5, 1.4), .3, .22), "pane", q); LAMPS.append((c+Z*1.5+nrm*(D+2.5), 1.2))
            elif k < .80: b.box(c+Z*hh*.4+nrm*.5, (bw*.7, .6, hh*.8), R.choice(("steel", "cut", "sheet")), q)  # shelves, a machine, a stack
def faces(b, R, people=True):  # what sixty years of people have sawn into the bench faces: rooms in rows where the rock was good, galleries with the pillars left standing, round ways into the hill; and nothing at all where it was not
    Z = V((0, 0, 1)); flat = lambda k, th, w: all(abs(edge(k, th+(i/6-.5)*w/E_[k])-edge(k, th)) < .5 for i in range(7)); S2 = random.Random(19); RES = {k: [] for k in range(NB)}
    def front(k, th):  a = at(edge(k, th), th); u = V((-math.sin(th), math.cos(th), 0)); nrm = -V((math.cos(th), math.sin(th), 0)); return a+nrm*.22+Z*Z_[k], u, nrm, Matrix((u, -nrm, Z)).transposed().to_quaternion()
    for k, n, kind_ in ((3, 5, "hall"), (1, 4, "hall"), (5, 5, "mouth"), (2, 3, "mouth"), (6, 4, "mouth"), (4, 3, "hall")):  # the big things first: a works or a meeting hall behind a wall of small panes; the mouth of a chamber they are still cutting
        for _ in range(n*5):
            th = S2.uniform(TH0+.1, TH1-.1); w = S2.uniform(16, 26) if kind_ == "hall" else S2.uniform(9, 15); h = min(H_[k]-1.6, S2.uniform(9, 12) if kind_ == "hall" else S2.uniform(6, 9))
            if not seen(*at(E_[k], th).xy) or inslip(k, th) or newq(k, th) or (k in (3, 4) and MERGE[0]-.05 < th < MERGE[1]+.05) or not flat(k, th, w+4) or any(abs(th-t) < (w+w2)/2/E_[k]+.02 for t, w2 in RES[k]) or sum(1 for q in RES[k] if q[1] > 0) >= n: continue
            RES[k].append((th, w)); o, u, nrm, q = front(k, th); b.box(o+Z*h/2+nrm*.02, (w, .12, h), "dim" if kind_ == "hall" else "dark", q); kind_ == "mouth" and ([b.box(o+u*s*(w/2+.3)+Z*h/2+nrm*.1, (.6, .5, h), "steel", q) for s in (-1, 1)], b.box(o+Z*(h+.35)+nrm*.2, (w+1.4, .8, .7), "steel", q))
            if kind_ == "hall": hall(b, o, u, nrm, q, w, h, S2)
            else: lamp(b, o+Z*(h-.8)+nrm*.6+u*w*.2, 2.2, "cool" if S2.random() < .5 else "pane", .5); b.box(o+u*w*.15+Z*1.3+nrm*3.5, (4.2, 2.4, 2.4), S2.choice(("hazard", "steel", "sheet")), q); [b.box(o-u*(w*.2+i*1.6)+Z*(.75+j*1.5)+nrm*(2.5+S2.random()), (1.5, 1.5, 1.46), "cut", q) for i in range(3) for j in range(S2.randrange(1, 4))]
    th = (MERGE[0]+MERGE[1])/2; o, u, nrm, q = front(3, th); w, h = 42., 21.5; b.box(o+Z*h/2+nrm*.02, (w, .12, h), "dark", q); [RES[k].append((th, w+8)) for k in (3, 4)]  # the great chamber: the cliff opened forty metres wide, ribbed in steel, lit a long way in
    for i in range(7): x = -w/2+i*w/6; b.box(o+u*x+Z*h/2+nrm*.5, (.5, 1.0, h), "steel", q)
    b.box(o+Z*(h+.4)+nrm*.5, (w+1.2, 1.1, .9), "steel", q); b.box(o+Z*h*.55+nrm*.6, (w, .5, .5), "steel", q)
    for i in range(26): x = S2.uniform(-w/2+1, w/2-1); z = S2.uniform(1, h*.5)*S2.random(); sz = S2.uniform(.25, .7); b.box(o+u*x+Z*(z+1)+nrm*.1, (sz, .1, sz*.6), "cool" if S2.random() < .3 else "pane", q)
    [LAMPS.append((o+u*x+nrm*3+Z*4, 2.5)) for x in (-12, 0, 12)]; b.box(o+u*6+Z*2+nrm*5, (7, 3, 3.2), "hazard", q); [person(b, o+u*S2.uniform(-18, 18)+nrm*S2.uniform(2, 9)-Z*.0, S2) for _ in range(14)]
    for k in range(4, NB):  # the new quarter: fresh faces, saw frames, flood lamps, sawn blocks waiting to go down
        for i in range(4):
            th = S2.uniform(NEWQ[0]+.02, NEWQ[1]-.02); e = edge(k, th); z = Z_[k]; c = at(e-S2.uniform(3, 7), th, z); u = V((-math.sin(th), math.cos(th), 0)); q = u.to_track_quat("X", "Z")
            if k > 4 and edge(k, th)-edge(k-1, th) < 9: continue
            [b.box(c+u*s*4+Z*3.5, (.3, .3, 7), "steel", q) for s in (-1, 1)]; b.box(c+Z*7, (8.6, .4, .5), "hazard" if i % 2 else "steel", q); b.box(c+Z*3.2+at(2.6, th), (6.5, .12, 5.6), "steel", q); lamp(b, c+Z*7.6+u*2, 3.0, "cool", .5)
            [b.box(c+u*(6+ii*1.6)+Z*(.75+j*1.5)-at(1.5, th), (1.5, 1.5, 1.46), "cut", q) for ii in range(S2.randrange(1, 5)) for j in range(S2.randrange(1, 4))]
    for i in range(260):  # the slip, as it fell
        th = S2.uniform(SLIP[0], SLIP[1]); r = S2.uniform(edge(1, th)+2, edge(6, th)); z = groundz(*at(r, th).xy); sz = S2.uniform(.4, 2.6)*S2.random()+.3; slipw(th) > .3 and b.ball(at(r, th, z+sz*.2), sz, "rock", (1, S2.uniform(.6, 1), S2.uniform(.5, .8)), n=6, rot=Quaternion((S2.random(), S2.random(), S2.random()), S2.random()*3))
    for th, n in ((math.radians(104), 3), (math.radians(73), 2), (math.radians(135), 2), (math.radians(52), 2)):  # the mains: water and air come down the benches in steps to the plant at the foot
        u = V((-math.sin(th), math.cos(th), 0))
        for j in range(n):
            o = u*(j*2.3); m = S2.choice(("steel", "teal", "cream", "steel")); pts = [at(edge(0, th)-16, th, .9)]
            for k in range(NB): e = edge(k, th); pts += [at(e-1.0-j*.0, th, Z_[k]+.9), at(e-1.0, th, Z_[k+1]+.9)]
            pts.append(at(RIM-.5, th, Z_[NB]+.9)); [b.cyl(p+o, q_+o, .62, m, n=8) for p, q_ in zip(pts, pts[1:])]; [RES[k].append((th, -8.)) for k in range(NB)]
        c = at(edge(0, th)-22, th); [b.cyl(c+u*(i*5.5-3), c+u*(i*5.5-3)+Z*S2.uniform(5, 9), 2.3, S2.choice(("teal", "cream", "steel")), n=14) for i in range(3)]; lamp(b, c+Z*10+u*2, 2., "cool", .5)
    for th in (math.radians(121), math.radians(64)):  # the old haul way: rails straight up over the benches on trestles, a car on it
        u = V((-math.sin(th), math.cos(th), 0)); a = at(edge(0, th)-16, th, .6); e = at(RIM-2, th, Z_[NB]+.8); L = (e-a).length; q = (e-a).to_track_quat("X", "Z"); b.box((a+e)/2, (L, 3.4, .16), "steel", q); [b.box((a+e)/2+u*s*1.2+Z*.2, (L, .22, .28), "steel", q) for s in (-1, 1)]; [RES[k].append((th, -9.)) for k in range(NB)]
        for i in range(1, int(L/11)):
            p = a.lerp(e, i/int(L/11)); g = groundz(p.x, p.y)
            if p.z-g > 1.5: [b.cyl(V((p.x, p.y, g))+u*s*1.7, p+u*s*1.2, .12, "steel", n=4, cap=False) for s in (-1, 1)]; b.cyl(V((p.x, p.y, g))+u*1.7, p-u*1.2, .06, "steel", n=3, cap=False)
        p = a.lerp(e, S2.uniform(.25, .6)); b.box(p+Z*1.5, (5.2, 2.7, 2.2), "hazard", q); lamp(b, p+Z*3, 1.2, "pane", .4)
    for k in range(NB):
        th = TH0+.01; H = H_[k]; z0 = Z_[k]; ns = max(1, int((H-1.2)/3.1)); live = 0; kind = 0
        while th < TH1-.02:
            e = edge(k, th); mod = R.uniform(3.0, 4.6); d = mod/e; e1 = edge(k, th+d)
            if not seen(*at(e, th).xy) or inslip(k, th) or newq(k, th) or any(abs(th+d/2-t) < (abs(w2)/2+mod)/e for t, w2 in RES[k]): th += d; live = 0; continue
            if abs(e1-e) > .8 or abs(edge(k, th+d/2)-e) > .5 or abs(edge(k, th-d*.3)-e) > .8 or abs(edge(k, th+d*1.3)-e1) > .8: th += d*.5; live = 0; continue
            a, c = at(e, th), at(e1, th+d); u = (c-a).normalized(); nrm = V((u.y, -u.x, 0)); nrm = nrm if nrm.dot(a) < 0 else -nrm; o = a+nrm*.22+Z*z0
            if live <= 0: kind = R.choice((1, 1, 1, 2, 2, 3)) if R.random() < .42+.25*math.sin(th*5+k*2.1) else 0; live = R.randrange(3, 12) if kind else R.randrange(3, 16); wash = R.random() < .5; lvl = sorted(R.sample(range(ns), R.randrange(1, ns+1)))
            live -= 1
            if kind and wash: b.box(o+u*mod/2+Z*1.05-nrm*.14, (mod+.05, .08, 2.1), "salt", Matrix((u, -nrm, Z)).transposed().to_quaternion())
            if kind == 1:  # rooms
                for s in lvl:
                    zz = s*3.1+.25; r = R.random()
                    if r < .30: opening(b, o+u*mod/2+Z*zz, u, nrm, R.uniform(1.0, 1.3), 2.2, R.random() < .25, R); s and b.box(o+u*mod/2+Z*(zz-.08)+nrm*.55, (1.9, 1.3, .08), "steel", Matrix((u, -nrm, Z)).transposed().to_quaternion())
                    elif r < .70: opening(b, o+u*mod/2+Z*(zz+.9), u, nrm, R.uniform(.9, 1.8), R.uniform(.9, 1.4), R.random() < .30, R, R.choice(("steel", "salt", None)))
            elif kind == 2:  # a gallery: the face cut right back behind a row of pillars
                for s in lvl[:2]: zz = s*3.1+.2; q = Matrix((u, -nrm, Z)).transposed().to_quaternion(); b.box(o+u*mod/2+Z*(zz+1.25)+nrm*.02, (mod+.05, .10, 2.5), "dark", q); R.random() < .22 and b.box(o+u*mod/2+Z*(zz+1.5)+nrm*.04, (R.uniform(.8, 1.6), .12, R.uniform(.8, 1.6)), "pane", q); b.box(o+u*.3+Z*(zz+1.25)+nrm*.12, (.6, .34, 2.5), "cut", q); R.random() < .5 and b.box(o+u*mod/2+Z*(zz+.5)+nrm*.2, (mod, .06, 1.0), R.choice(("cut", "steel", "sheet", "cut")), q); R.random() < .25 and LAMPS.append((o+u*mod/2+nrm*2+Z*(zz+1.5), .8))
            elif kind == 3 and live % 6 == 0 and H > 7:  # a way into the hill, with its door swung back
                q = Matrix((u, Z, nrm)).transposed().to_quaternion(); c = o+u*mod/2+Z*3.1; b.cyl(c-nrm*.1, c+nrm*.12, 2.2, "dark", n=16); b.cyl(c+nrm*.05, c+nrm*.35, 2.5, "steel", n=16, cap=False); b.cyl(c+nrm*.05, c+nrm*.35, 2.2, "steel", n=16, cap=False); b.cyl(c+u*3.9+nrm*.3, c+u*3.9+nrm*.55, 2.3, R.choice(("steel", "steel", "hazard")), n=16); lamp(b, c+Z*3.3+nrm*.5, 1.4, "cool" if R.random() < .3 else "pane", .45)
            th += d
        # the edge of the bench above: a kerb of sawn blocks with gaps to jump from, lamps on poles, people
        th = TH0+.02
        while th < TH1-.03:
            e = edge(k, th); d = R.uniform(9, 16)/e; e1 = edge(k, th+d); z1 = Z_[k+1]
            if abs(e1-e) < 1.5 and seen(*at(e, th).xy) and not inslip(k, th) and not inslip(k+1, th):
                a, c = at(e+.9, th, z1), at(e1+.9, th+d, z1); u = (c-a).normalized(); q = u.to_track_quat("X", "Z")
                if R.random() < .7: b.box((a+c)/2+Z*.3, ((c-a).length*R.uniform(.5, .95), .5, .6), "cut", q)
                if R.random() < .32: p = a.lerp(c, R.random())+V((-a.x, -a.y, 0)).normalized()*-.8; b.cyl(p, p+Z*5.2, .07, "steel", n=4, cap=False); lamp(b, p+Z*5.2, 1.0)
                if people and R.random() < .5: [person(b, a.lerp(c, R.random())+at(R.uniform(1, min(6, W_[k]*.3)), th), R) for _ in range(R.randrange(1, 4))]
            th += d
        for _ in range(int(3+R.random()*3)):  # lifts for loads: two rails up the face and a cage
            th = R.uniform(TH0+.05, TH1-.05); e = edge(k, th)
            if abs(edge(k, th+2/e)-e) > .3 or abs(edge(k, th-2/e)-e) > .3 or not seen(*at(e, th).xy) or inslip(k, th) or newq(k, th): continue
            a = at(e-.35, th, z0); u = V((-math.sin(th), math.cos(th), 0)); q = u.to_track_quat("X", "Z"); [b.box(a+u*s*1.2+Z*(H/2+1.6), (.16, .2, H+3.2), "steel", q) for s in (-1, 1)]; b.box(a+Z*(H+3.2), (2.9, .3, .3), "steel", q); zc = R.uniform(1.4, H); b.box(a-at(1.1, th)+Z*zc, (2.1, 1.9, 2.5), R.choice(("hazard", "sheet", "steel")), q); lamp(b, a-at(1.1, th)+Z*(H+2.6), .8, "cool" if R.random() < .4 else "pane", .3)
def rubble(b, R):  # what the saw left and what has come down since: nobody carries waste further than they must
    for k in range(NB):
        th = TH0+.02
        while th < TH1-.02:
            e1 = edge(k+1, th) if k+1 < NB else RIM; w = e1-edge(k, th); z = Z_[k+1]
            if w > 5 and seen(*at(e1, th).xy) and R.random() < (.75 if newq(k+1, th) or inslip(k, th) else .34):
                for _ in range(R.randrange(3, 14)): r = abs(R.gauss(0, .5))+.18; c = at(e1-R.uniform(.3, min(w*.4, 4.5)), th+R.gauss(0, 2.2)/e1, z+r*.3); b.ball(c, r, "rock" if R.random() < .7 else "cut", (R.uniform(.7, 1.4), R.uniform(.7, 1.4), R.uniform(.5, .9)), n=5, rot=Quaternion((R.gauss(0, 1), R.gauss(0, 1), R.gauss(0, 1), R.gauss(0, 1))).normalized())
            th += R.uniform(5, 16)/e1
def bench_life(b, R, people=True):  # what stands on the treads: on the wide ones, tall gardens and the first hulls; ice sawn out and stacked under sheets; tanks
    for k in (2, 5, 0, 3, 6):
        th = TH0+.03
        while th < TH1-.05:
            e0, e1 = edge(k, th), (edge(k+1, th) if k+1 < NB else RIM); w = e1-e0; z = Z_[k+1]; r = R.random(); m = e0+w*.55
            if w < 9 or not seen(*at(m, th).xy) or inslip(k, th) or inslip(k+1, th) or newq(k+1, th): th += 6/e0; continue
            if r < .22 and w > 16: [spire(b, at(m+R.uniform(-w*.25, w*.25), th+R.uniform(0, 14)/e0, z), R.uniform(14, 30), R) for _ in range(R.randrange(2, 5))]; b.box(at(m, th+7/e0, z+.25), (16, min(w*.5, 9), .5), "soil", Quaternion((0, 0, 1), th+math.pi/2))
            elif r < .45 and w > 12: L = R.uniform(9, 17); o = hull(b, at(m, th+L/2/e0, z), th+math.pi/2+R.gauss(0, .12), L, R.uniform(2.0, 2.9), R); R.random() < .3 and hull(b, o+V((0, 0, 2.4)), th+math.pi/2+R.uniform(.5, 1.2), L*.7, 2.0, R)
            elif r < .60:  # ice, sawn in blocks and kept under foil
                q = Quaternion((0, 0, 1), th+R.uniform(0, 1.5)); c = at(m, th+4/e0, z)
                for i in range(R.randrange(2, 5)):
                    for j in range(R.randrange(1, 4)):
                        for l in range(R.randrange(1, 4)): b.box(c+(q @ V((i*1.55, j*1.55, .75+l*1.5))), (1.5, 1.5, 1.46), "ice" if R.random() < .75 else "sheet", q)
            elif r < .70: q = Quaternion((0, 0, 1), th+math.pi/2); c = at(m, th+5/e0, z); [b.cyl(c+(q @ V((i*3.4, 0, 0))), c+(q @ V((i*3.4, 0, R.uniform(4, 7)))), 1.5, R.choice(("teal", "salt", "steel")), n=12) for i in range(R.randrange(1, 4))]
            elif r < .85 and people: [person(b, at(m+R.uniform(-w*.3, w*.3), th+R.uniform(0, 8)/e0, z), R) for _ in range(R.randrange(1, 5))]
            th += R.uniform(18, 34)/e0
def floor_life(b, R, people=True):
    Z = V((0, 0, 1)); towers = {}; F0 = V((math.cos(CAZ), math.sin(CAZ), 0)); S0 = V((math.sin(CAZ), -math.cos(CAZ), 0)); want = V((CAM[0], CAM[1], 0))+F0*78+S0*30; NEAR1 = min(TIES, key=lambda q: (q[2]-want).length)[:2]
    for a, c, p in TIES:  # the tendons, and what hangs on them
        lv = level(p.x, p.y); g = gard(p.x, p.y); rr = random.Random(a*97+c*13+5); dc = (p-V((CAM[0], CAM[1], 0))).length; one = (a, c) == NEAR1
        if (dc < 165 and not one) or (dc >= 165 and lv == 0 and rr.random() < (.52 if dc < 300 else .28) and g > 1.1): continue  # the lens stands where the nearest are out of its way, all but one; and the grid was never finished evenly
        z0, z1 = tendon(b, p, rr, lv < NB, .07 if one else .11 if dc < 260 else .19)
        if lv == 0 and g > 1.3 and p.length > 30 and p.length < edge(0, math.atan2(p.y, p.x) if p.y > -40 or p.x > 0 else math.atan2(p.y, p.x)+math.tau)-14 and (abs(aside(p.x, p.y)) > 52 or (p-GARDEN).dot(V((math.cos(CAZ), math.sin(CAZ), 0))) > 30) and rr.random() < .30+.5*float(_fbm(np.array(p.x/90), np.array(p.y/90), 4, 2) > .02):
            top = rr.uniform(14, 78); z = rr.uniform(6, 22); zs = []
            top = max(top, z+1)
            while z < top: deck(b, p, z, rr.uniform(3.6, 6.4)*(1.1-.3*z/80), rr, people); zs.append(z); z += rr.choice((3.6, 3.6, 4.2, 4.2, 4.2, 9, 14, 20))
            towers[(a, c)] = zs; b.cyl(p+V((1.1, .6, 0)), p+V((1.1, .6, zs[-1]+3)), .03, "steel", n=3, cap=False); b.box(p+V((1.1, .6, rr.uniform(2, zs[-1]))), (1.3, 1.3, 2.3), rr.choice(("hazard", "sheet")))
        elif lv == 0 and rr.random() < .10 or g < 1.05: vine(b, p, z0+1.5, z0+rr.uniform(18, 60), rr)
        if lv == 0 and rr.random() < .8: lamp(b, p+V((.5, 0, z0+rr.uniform(7, 11))), 1.6, size=.5)
        elif lv and rr.random() < .5: lamp(b, p+V((.5, 0, z0+rr.uniform(5, 8))), 1.2, size=.45)
    for (a, c), zs in towers.items():  # walkways from tower to tower, and out to the benches
        for da, dc in ((2, 0), (0, 2), (2, 2), (2, -2)):
            o = towers.get((a+da, c+dc))
            if o and R.random() < .6: z = R.choice(zs); zo = min(o, key=lambda q: abs(q-z)); abs(zo-z) < 5 and walkway(b, node(a, c)+Z*z, node(a+da, c+dc)+Z*zo, R, people)
        p = node(a, c); th = math.atan2(p.y, p.x)
        if p.length > 150 and R.random() < .5 and TH0 < th < TH1:
            k = R.choice((0, 1)); e = at(edge(k, th)+1.5, th, Z_[k+1]); z = min(zs, key=lambda q: abs(q-Z_[k+1]-2)); (e-p).length < 95 and walkway(b, p+Z*z, e, R, people)
    GP = lambda t, s, z=.06: GARDEN+GU*GA*s*math.cos(t)+GV*GB*s*math.sin(t)+Z*z
    def strip(pts, w, m, z=.06):  # a path: laid in short lengths, so that a lamp's pool shows on it
        for p, q in zip(pts, pts[1:]):
            d = (q-p); n = max(1, int(d.length/3)); sd = V((-d.y, d.x, 0)).normalized()*w/2
            for i in range(n): a, e = p.lerp(q, i/n), p.lerp(q, (i+1)/n); b.quad(a-sd+Z*z, e-sd+Z*z, e+sd+Z*z, a+sd+Z*z, m)
    for s0, s1, m in ((.985, 1.07, "paving"), (1.07, 1.16, "paving"), (1.16, 1.25, "paving"), (.93, .985, "gravel"), (.53, .57, "gravel")):
        for i in range(160): t0, t1 = i*math.tau/160, (i+1)*math.tau/160; b.quad(GP(t0, s0), GP(t1, s0), GP(t1, s1), GP(t0, s1), m)
    strip([GARDEN-GU*GA*.93, GARDEN+GU*GA*.93], 5., "gravel", .07); [strip([GARDEN+GU*GA*u-GV*GB*math.sqrt(.93**2-u*u), GARDEN+GU*GA*u+GV*GB*math.sqrt(.93**2-u*u)], 3.6, "gravel", .07) for u in (-.5, 0, .5)]
    for a in (20, 55, 92, 128, 163):
        a = math.radians(a); pts = [at(d, a) for d in np.arange(18, edge(0, a)-10, 6.) if gard(*at(d, a).xy) > 1.24]; segs = [[pts[0]]] if pts else []
        for p in pts[1:]: segs[-1].append(p) if (p-segs[-1][-1]).length < 7 else segs.append([p])
        [strip(sg, 6.4, "paving", .05) for sg in segs if len(sg) > 1]
    for i in range(500):
        th = TH0+(TH1-TH0)*i/500; e = edge(0, th); e1 = edge(0, th+(TH1-TH0)/500)
        if abs(e1-e) < 1.2 and seen(*at(e, th).xy): strip([at(e-9, th), at(e1-9, th+(TH1-TH0)/500)], 7., "paving", .05)
    lo = V((CAM[0], CAM[1], 0))+F0*45-S0*17+Z*61.0; ql = Quaternion((0, 0, 1), CAZ)  # a lookout hung in front of the lens: people have stopped at its rail to see the light come
    b.box(lo+F0*.5, (2.2, 9., .12), "steel", ql); b.box(lo-Z*.3, (.25, 9., .45), "rib", ql)
    for i in range(7):
        y = -4.5+i*1.5; q = lo+F0*1.55-S0*y; b.cyl(q, q+Z*1.1, .028, "steel", n=4, cap=False)
        if i < 6: [b.cyl(q+Z*zz, q-S0*1.5+Z*zz, .022, "steel", n=4, cap=False) for zz in (.55, 1.1)]
    for sx, sy in ((-.5, -4.4), (1.5, -4.4), (-.5, 4.4), (1.5, 4.4)): q = lo+F0*sx-S0*sy; b.cyl(q, V((q.x, q.y, roofz(q.x, q.y)-3)), .02, "steel", n=3, cap=False)
    lamp(b, lo-F0*.4+S0*3.6+Z*2.4, .5, "dim", .16); b.cyl(lo-F0*.4+S0*3.6, lo-F0*.4+S0*3.6+Z*2.4, .025, "steel", n=4, cap=False)
    for y, ps, dy, fx in ((-3.1, "rail", .0, 1.08), (-1.7, "talk", .9, .7), (-1.0, "rail", -.15, 1.08), (1.6, "stand", -.5, .2), (3.4, "rail", .1, 1.08)): person(b, lo+F0*fx-S0*y+Z*.08, random.Random(int(y*10)+77), ps, CAZ-.3+dy)
    # the garden: tall trees in the middle of it, beds, the low wall round it that people sit on
    for i in range(120): t0, t1 = i*math.tau/120, (i+1)*math.tau/120; p, q = [GARDEN+GU*GA*1.005*math.cos(t)+GV*GB*1.005*math.sin(t) for t in (t0, t1)]; i % 15 and b.box((p+q)/2+Z*.28, ((q-p).length+.05, .55, .56), "cut", (q-p).to_track_quat("X", "Z"))
    for i in range(40):
        u, v = R.uniform(-.86, .86), R.uniform(-.86, .86)
        if math.hypot(u, v) > .9 or abs(v) < .09 or abs(u) < .05 or abs(abs(u)-.5) < .045 or abs(math.hypot(u, v)-.55) < .06: continue
        spire(b, GARDEN+GU*GA*u+GV*GB*v, R.uniform(16, 50)*(1.1-.5*math.hypot(u, v)), R, R.choice((("leafa", "leafb", "leafc"), ("leafa", "leafb"), ("leafb", "leafd", "leafa"), ("leafc", "leafa"))))
    for i in range(420):
        u, v = R.uniform(-.95, .95), R.uniform(-.95, .95)
        if math.hypot(u, v) > .92 or abs(v) < .07 or abs(u) < .045 or abs(abs(u)-.5) < .04 or abs(math.hypot(u, v)-.55) < .05: continue
        p = GARDEN+GU*GA*u+GV*GB*v; s = R.uniform(.8, 2.6); tuft(b, p+Z*s*.5, (s, s, s*.7), int(8+s*7), R, .45, R.choice((("leafa", "leafb"), ("leafc", "leafa"), ("leafb", "leafd"), ("leafa", "leafb", "salt"))))
    for i in range(26): t = i*math.tau/26+.1; p = GARDEN+GU*GA*.97*math.cos(t)+GV*GB*.97*math.sin(t); b.cyl(p, p+Z*3.2, .05, "steel", n=4, cap=False); lamp(b, p+Z*3.2, .7, size=.28)
    if people:
        for i in range(150):
            t = R.random()*math.tau; s = R.choice((R.uniform(.94, .99), R.uniform(1.03, 1.2), R.uniform(1.03, 1.2))) if R.random() < .7 else None; p = GARDEN+GU*GA*s*math.cos(t)+GV*GB*s*math.sin(t) if s else GARDEN+GU*GA*R.uniform(-.9, .9)+GV*GB*R.uniform(-.04, .04); tg = GARDEN+GU*R.uniform(-30, 30)-p; person(b, p+Z*.04, R, R.choice(("stand", "talk", "talk")) if s and s > 1 and R.random() < .8 else None, math.atan2(tg.y, tg.x)+R.gauss(0, .25) if s and s > 1 and R.random() < .8 else None)
    # the fields: beds laid between the tendons, most of them in leaf, some under sheet, some dug over
    for a in range(-26, 26):
        for c in range(-7, 8):
            rr = random.Random(a*31+c*7); u0 = a*8.5+2*8.5/6+2.833; v0 = c*34+3.4+15.3; det = N1.x*N2.y-N1.y*N2.x; p = V(((u0*N2.y-v0*N1.y)/det, (N1.x*v0-N2.x*u0)/det, 0)); k = rr.random()
            if p.length > 196 or gard(p.x, p.y) < 1.45 or p.y < -120 or p.length < 22 or not seen(p.x, p.y, 12): continue
            if any(abs(p.x*math.sin(t)-p.y*math.cos(t)) < 8 and p.x*math.cos(t)+p.y*math.sin(t) > 0 for t in map(math.radians, (20, 55, 92, 128, 163))): continue
            q = D1.to_track_quat("X", "Z"); L = 30.2; near = (p-V((CAM[0], CAM[1], 0))).length < 230
            b.box(p+Z*.13, (L+.5, 6.3, .26), "cut", q); b.box(p+Z*.16, (L, 5.8, .26), "soil", q)  # every bed has a sawn kerb and its own made soil
            if k < .58 or (near and k > .90):  # crops in rows; of the beds lying bare, half of those nearest are sown, the rows of one bed all one age
                h = rr.uniform(.25, 1.1); m = rr.choice(("cropa", "cropb", "cropa", "cropc")); nr = rr.choice((4, 5, 6)); gap = rr.random() < .3
                for j in range(nr):
                    yy = (j+.5)/nr*5.2-2.6; t0 = -L/2+.6
                    while t0 < L/2-.6:
                        t1 = min(L/2-.6, t0+rr.uniform(4, 11)); 
                        if not (gap and rr.random() < .18): hh = h*rr.uniform(.75, 1.15); b.cyl(p+D1*t0+(q @ V((0, yy, .26+hh*.45))), p+D1*t1+(q @ V((0, yy, .26+hh*.45))), hh*.55+.12, m, n=6)
                        t0 = t1+rr.uniform(.0, .5)
                    near and [tuft(b, p+D1*rr.uniform(-L/2+1, L/2-1)+(q @ V((0, yy, .3+h*.9))), (.9, .35, .2), 2, rr, .55, ("leafa", "leafb")) for _ in range(2)]
            elif k < .70: [b.cyl(p+D1*(-L/2+i*L/8), p+D1*(-L/2+(i+1)*L/8), 2.5, "sheet", n=10, cap=False) for i in range(8) if rr.random() < .9]
            elif k < .80: [(b.cyl(p+D1*t+(q @ V((0, s*2.2, 0))), p+D1*t+(q @ V((0, s*2.2, 6.5))), .04, "steel", n=3, cap=False), tuft(b, p+D1*t+(q @ V((0, s*2.2, 3.4))), (.5, .5, 3.6), 14, rr, .4)) for t in np.arange(-L/2+1, L/2, 2.4) for s in (-1, 1)]
    # along the foot of the wall: hulls, the tram, loads
    th = TH0+.05
    while th < TH1-.08:
        e = edge(0, th); r = R.random()
        if not seen(*at(e, th).xy): pass
        elif r < .5 and gard(*at(e-22, th).xy) > 1.5: L = R.uniform(10, 18); o = hull(b, at(e-R.uniform(17, 24), th+L/2/e), th+math.pi/2+R.gauss(0, .2), L, R.uniform(2.1, 3.0), R); R.random() < .35 and hull(b, o+V((0, 0, 2.6)), th+math.pi/2+R.uniform(.4, 1.1), L*.7, 2.1, R)
        elif r < .65 and people: [person(b, at(e-R.uniform(5, 13), th+R.uniform(0, 12)/e), R) for _ in range(R.randrange(2, 6))]
        th += R.uniform(16, 30)/e
    for i in range(700):
        th = TH0+(TH1-TH0)*i/700; e = edge(0, th); e1 = edge(0, th+(TH1-TH0)/700)
        if abs(e1-e) < 1.2: p, q = at(e-9, th, .12), at(e1-9, th+(TH1-TH0)/700, .12); [b.box((p+q)/2+at(s*.72, th), ((q-p).length+.02, .08, .10), "steel", (q-p).to_track_quat("X", "Z")) for s in (-1, 1)]
    for i in range(7): th = R.uniform(TH0+.1, TH1-.1); e = edge(0, th); q = Quaternion((0, 0, 1), th+math.pi/2); c = at(e-9, th, 1.5); [b.box(c+(q @ V((j*6.4, 0, 0))), (6, 2.3, 2.2), R.choice(("ochre", "oxide", "sheet", "teal")), q) for j in range(R.randrange(1, 4))]
    if people:
        for a in (20, 55, 92, 128, 163):
            for i in range(26): d = R.uniform(20, 215); p = at(d, math.radians(a))+at(R.uniform(-2.6, 2.6), math.radians(a)+math.pi/2); gard(p.x, p.y) > 1.2 and person(b, p+Z*.03, R, R.choice(("stand", "lope", "lope", "talk")), math.radians(a)+(0 if R.random() < .5 else math.pi))
def City(): b = Many(); R = random.Random(12); faces(b, R); tick("faces"); bench_life(b, random.Random(3)); rubble(b, random.Random(8)); tick("benches"); floor_life(b, random.Random(77)); tick("floor"); print("LOG city faces", len(b.f), "lamps", len(LAMPS)); return b.done("City")
def CityFar(): b = Many(); b.box((0, 500, -50), (1, 1, 1), "rock"); return b.done("CityFar")  # nothing is kept apart any more; the film still asks for the name
def CityRoof(): b = Many(); roof(b); return b.done("CityRoof")
def folk_(i):  # somebody in the middle of a leap that takes twenty seconds: one leg reaching, one trailing, arms out for balance, an open coat left behind
    b = Many(False); R = random.Random(40+i); su = ("p4", "p1", "p0")[i]; co = ("p3", "p2", "p5")[i]; g = R.uniform(1.0, 1.1); X, Y, Z = V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1)); hip = Z*.98*g; neck = hip+Z*.50*g+X*.30*g
    for k, kn, ft in ((1, hip+X*.42*g-Z*.10*g, hip+X*.50*g-Z*.52*g), (-1, hip-X*.20*g-Z*.40*g, hip-X*.60*g-Z*.56*g)):  # one knee up and forward, the other leg left behind
        b.cyl(hip+Y*.08*g*k, kn+Y*.09*g*k, .085*g, su, r2=.065*g, n=6, cap=False); b.cyl(kn+Y*.09*g*k, ft+Y*.10*g*k, .062*g, su, r2=.05*g, n=6, cap=False); b.box(ft+Y*.10*g*k+X*.06*k, (.26*g, .10*g, .09), "p5", Quaternion((0, 1, 0), .25 if k > 0 else .9))
        sh = neck+Y*.19*g*k-Z*.05; el = sh+Y*k*.24*g-Z*.10*g-X*.16*g*k; hd = el+Y*k*.16*g+Z*.04*g*k-X*.20*g*k; b.cyl(sh, el, .052*g, co, r2=.045*g, n=6, cap=False); b.cyl(el, hd, .043*g, co, r2=.036*g, n=6, cap=False); b.ball(hd, .045*g, "skina", n=6)
    b.cyl(hip-Z*.05, neck-Z*.02, .135*g, su, r2=.175*g, n=8); b.ball(neck-Z*.03, .175*g, co, (1, 1, .45), n=8, low=0.); hc = neck+Z*.16*g+X*.07; b.ball(hc, .105*g, "skina" if i else "skinb", (1, .9, 1.18), n=8); b.ball(hc+Z*.035-X*.015, .112*g, "hair", (1, .92, 1.0), n=8, low=.15)
    for k in (-1, 1):  # the coat: two tails streaming back from the shoulders
        r0 = [neck+Y*.17*g*k*(1-t)+Y*.02*k-X*(.10+.95*t)*g-Z*(.05+.55*t-.30*t*t)*g for t in (0, .33, .66, 1)]; r1 = [q+Y*k*(.16+.10*t)*g-Z*.10*g for q, t in zip(r0, (0, .33, .66, 1))]
        for a in range(3): b.quad(r0[a], r0[a+1], r1[a+1], r1[a], co)
    return b.done("CityFolk%d" % i)

# ---- light that is baked in: occlusion by Cycles, lamp light by sum
def bake(o, lamps):
    me = o.data; c = me.color_attributes.new("AO", "BYTE_COLOR", "CORNER"); me.color_attributes.active_color = c; n = len(me.loops); col = np.ones((n, 4), np.float32)
    if "nobake" not in OPT:
        [setattr(q, "hide_render", q != o) for q in bpy.data.objects]; bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o; sc.render.engine = "CYCLES"; sc.cycles.samples = 12; sc.world = sc.world or bpy.data.worlds.new("w"); sc.world.light_settings.distance = 6; sc.render.bake.target = "VERTEX_COLORS"
        try: p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "METAL"; p.get_devices(); [setattr(d, "use", True) for d in p.devices]; sc.cycles.device = "GPU"
        except Exception as e: print("LOG cpu", e)
        bpy.ops.object.bake(type="AO", target="VERTEX_COLORS"); c = me.color_attributes["AO"]; c.data.foreach_get("color", col.ravel()); print("LOG ao", o.name, float(col[:, 0].mean()), float(col[:, 0].min())); [setattr(q, "hide_render", False) for q in bpy.data.objects]
    vi = np.zeros(n, np.int32); me.loops.foreach_get("vertex_index", vi); co = np.zeros(len(me.vertices)*3, np.float32); me.vertices.foreach_get("co", co); P = co.reshape(-1, 3)[vi]; nf = len(me.polygons); fn = np.zeros(nf*3, np.float32); me.polygons.foreach_get("normal", fn); lt = np.zeros(nf, np.int32); me.polygons.foreach_get("loop_total", lt); Nn = np.repeat(fn.reshape(-1, 3), lt, 0)
    Lp = np.array([tuple(p) for p, _ in lamps], np.float32).reshape(-1, 3); Li = np.array([i for _, i in lamps], np.float32); E = np.zeros(n, np.float32)
    cell = np.floor(P[:, :2]/40).astype(np.int64); key = cell[:, 0]*100000+cell[:, 1]; order = np.argsort(key, kind="stable"); ks, st = np.unique(key[order], return_index=True); st = list(st)+[n]
    for j in range(len(ks)):
        if not len(Lp): break
        idx = order[st[j]:st[j+1]]; cx, cy = (cell[idx[0]]+.5)*40; near = np.hypot(Lp[:, 0]-cx, Lp[:, 1]-cy) < 60+29; lp, li = Lp[near], Li[near]
        for s in range(0, len(idx), 20000):
            ii = idx[s:s+20000]; d = lp[None, :, :]-P[ii, None, :]; r2 = (d*d).sum(-1); cs = (d*Nn[ii, None, :]).sum(-1)/np.sqrt(r2+1e-6); E[ii] = ((r2 < 3600)*li[None, :]*(np.clip(cs, 0, 1)*.8+.2)/(r2+2.5)).sum(-1)
    if o.name[:8] == "CityFolk": E[:] = .02  # they cross lit ground
    col[:, 2] = np.sqrt(np.clip(E*float(OPT.get("lampe", 9.)), 0, 1)); col[:, 1] = 1; col[:, 0] = np.maximum(col[:, 0], .7) if o.name == "CityRoof" else col[:, 0]; c = me.color_attributes["AO"]; c.data.foreach_set("color", col.ravel()); me.update()

if "noexport" not in OPT: leafcard(str(ROOT/"assets/game/film/T_ct_leaves.png"))
MAKE = dict(CityGround=CityGround, City=City, CityFar=CityFar, CityRoof=CityRoof, CityFolk0=lambda: folk_(0), CityFolk1=lambda: folk_(1), CityFolk2=lambda: folk_(2)); ONLY = OPT["only"].split(",") if "only" in OPT else list(MAKE); OUT = ROOT/"assets/game/film"; objs = {n: MAKE[n]() for n in ("City", "CityGround", "CityRoof", "CityFar", "CityFolk0", "CityFolk1", "CityFolk2") if n in ONLY}
tick("made")
for n, o in objs.items():
    bake(o, LAMPS if n != "CityRoof" else []); tick("baked "+n); print("LOG", n, len(o.data.polygons), flush=True)
    if "noexport" not in OPT: [q.select_set(False) for q in bpy.data.objects]; o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.export_scene.fbx(filepath=str(OUT/f"SM_{n}.fbx"), use_selection=True, mesh_smooth_type="FACE", colors_type="LINEAR", axis_forward="-Z", axis_up="Y", bake_anim=False, path_mode="STRIP")
if "view" in OPT:  # a look through the film's lens, with the mirror's light where pool= puts it
    cv = [float(q) for q in OPT["look"].split(",")] if "look" in OPT else CAM; pv = [float(q) for q in OPT.get("pool", "0,142,0,60").split(",")]
    if "CityRoof" in objs: objs["CityRoof"].visible_shadow = False
    s = bpy.data.objects.new("s", bpy.data.lights.new("s", "SPOT")); far = 1200.; s.location = V(pv[:3])+SUN*far; s.rotation_euler = SUN.to_track_quat("Z", "Y").to_euler(); s.data.spot_size = 2*math.atan(pv[3]/far); s.data.spot_blend = .1; s.data.energy = float(OPT.get("sun", 4.5))*far*far*4*math.pi; s.data.shadow_soft_size = 0; sc.collection.objects.link(s)
    sc.world = bpy.data.worlds.new("w"); sc.world.use_nodes = True; sc.world.node_tree.nodes["Background"].inputs[0].default_value = (.012, .011, .010, 1)
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.sensor_fit = "HORIZONTAL"; cam.data.angle = math.radians(cv[6]); cam.data.clip_end = 3000; c = V(cv[:3]); cam.location = c; cam.rotation_euler = (V(cv[3:6])-c).to_track_quat("-Z", "Y").to_euler()
    sc.render.engine = "CYCLES"
    try: p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "METAL"; p.get_devices(); [setattr(d, "use", True) for d in p.devices]; sc.cycles.device = "GPU"
    except Exception as e: print("LOG cpu", e)
    sc.cycles.samples = int(OPT.get("spp", 48)); sc.cycles.use_denoising = True; sc.render.resolution_x, sc.render.resolution_y = 1920, 804; sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = float(OPT.get("ev", 0)); sc.render.filepath = OPT["view"]; bpy.ops.render.render(write_still=True)
