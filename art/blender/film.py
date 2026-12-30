"""Craft, sails and ground for the opening film, built with the yard's tools. One unit is a metre, noses point along +X.
blender -b --factory-startup -P art/blender/film.py -- [sheet.png|-] [only,names]"""
import pathlib, sys, numpy as np
src = (pathlib.Path(__file__).parent/"yard.py").read_text(); head, tail = src.split("D = {}\n", 1); exec(head.replace("c.resolution_u = 4 if size > .3 else 2", "c.resolution_u = 6 if size > .1 else 3").replace("lamp=(1, .93, .82)", "cargo=(.3,.3,.3), rubber=(.018,.018,.019), worked=(.10,.095,.088), cityrock=(.13,.125,.12), bottle=(.20,.085,.045), worn=(.20,.195,.19), strap=(.05,.05,.052), glove=(.34,.31,.26), rime=(.8,.84,.88), pane=(1,.72,.40), leaf=(.055,.13,.03), soil=(.06,.045,.03), sandpath=(.34,.29,.22), red_=(.35,.05,.03), hazard=(.40,.23,.035), cast0=(.25,.235,.215), cast1=(.19,.175,.158), cast2=(.29,.262,.225), cast3=(.16,.155,.15), cast4=(.235,.180,.115), cast5=(.215,.140,.112), cast6=(.135,.150,.158), cast7=(.33,.315,.285), cast8=(.142,.150,.124), nail=(.42,.27,.215), palm=(.45,.275,.205), rib=(.33,.325,.31), roofglass=(.02,.02,.02), leaf2=(.07,.08,.035), leaf3=(.035,.055,.03), grass=(.058,.055,.034), claimice=(.12,.2,.24), plaster=(.24,.215,.18), stair=(.24,.215,.18), slab=(.17,.165,.155), tankpaint=(.10,.135,.125), plate=(.13,.132,.135), plate2=(.105,.107,.11), dial=(.72,.71,.67), rimed=(.55,.58,.6), brass=(.34,.24,.10), enamel=(.5,.48,.44), gaugewater=(.2,.35,.36), gaugeglass=(.3,.32,.32), linen=(.52,.50,.46), wool1=(.12,.085,.06), wool2=(.06,.068,.078), wool3=(.30,.19,.07), wool4=(.09,.13,.16), wool5=(.20,.07,.05), cloth_a=(.27,.075,.05), cloth_b=(.10,.15,.19), cloth_c=(.36,.25,.11), cloth_d=(.13,.14,.115), paving=(.30,.285,.26), chalk=(.42,.40,.37), cloth=(.66, .62, .54), wood=(.28, .15, .06), bell=(.05, .05, .055), throat=(.8, .9, 1), trod=(.075, .073, .07), sputnik=(.86, .87, .88), sputrim=(.80, .81, .82), lmskin=(.34, .34, .32), lmblack=(.02, .02, .022), wire=(.2, .2, .2), filmloose=(.8,.8,.8), propblur=(.27, .15, .07), saillamp=(1, .93, .82), sailsteel=(.30, .29, .28), sailfoil=(.75, .60, .36), sailwhite=(.70, .68, .64), sailsolar=(.012, .016, .035), mirror=(.86, .87, .88), amber=(.62, .30, .08), print=(.15, .146, .14), blackfoil=(.05, .045, .04), suit=(.035, .033, .032), skin=(.42, .24, .16), hair=(.05, .03, .02), shirt=(.75, .73, .68), film=(.62, .60, .56), sand=(.42, .31, .20), moon=(.17, .165, .16), earth=(.1, .2, .4), lamp=(1, .93, .82)")); D = {}; PLAIN = {}
def model(f): D[f.__name__] = f; return f
def plain(f): PLAIN[f.__name__] = f; return f
class B(B):  # film keeps the map it had when the sail was whole, however it is torn or curled
    def done(s, name):
        s.bm.verts.index_update(); flat = {v.index: q for v, q in getattr(s, "flat", {}).items()}; k = s.m.index("film") if "film" in s.m else -1; o = super().done(name); me = o.data; uv = me.uv_layers[0].data
        for f in me.polygons:
            if f.material_index != k: continue
            q = [flat[v] for v in f.vertices]
            if sum(q[i][0]*q[(i+1) % len(q)][1]-q[(i+1) % len(q)][0]*q[i][1] for i in range(len(q))) < 0: f.flip()
        for f in me.polygons:
            if f.material_index == k:
                for l in f.loop_indices: uv[l].uv = flat[me.loops[l].vertex_index]
        me.update(); return o
def ball(b, c, r, mat, sq=(1, 1, 1), n=28, rot=None):
    g = bmesh.ops.create_uvsphere(b.bm, u_segments=n, v_segments=n//2, radius=r)["verts"]; bmesh.ops.transform(b.bm, matrix=Matrix.Translation(c) @ (rot or Matrix()) @ Matrix.Diagonal((*sq, 1)), verts=g); b.add(g, mat, True)
def limb(b, a, c, r, r2, mat): a, c = V(a), V(c); b.cyl(a, c, r, mat, r2=r2, n=12); ball(b, a, r, mat, n=12); ball(b, c, r2, mat, n=12)
def hull(b, pts, mats, seed=0, plate=.03):  # flat plates bolted over a frame, no two quite alike
    r = random.Random(seed); vs = [b.bm.verts.new(p) for p in pts]; bmesh.ops.convex_hull(b.bm, input=vs); [b.bm.verts.remove(v) for v in vs if v.is_valid and not v.link_faces]; vs = [v for v in vs if v.is_valid]; F = list({f for v in vs for f in v.link_faces}); bmesh.ops.dissolve_limit(b.bm, angle_limit=.03, verts=vs, edges=list({e for f in F for e in f.edges})); F = list({f for v in vs if v.is_valid for f in v.link_faces}); bmesh.ops.recalc_face_normals(b.bm, faces=F)
    for f in F: f.material_index = b.slot(r.choice(mats)); f.smooth = False
    if plate: bmesh.ops.inset_individual(b.bm, faces=[f for f in F if f.calc_area() > .08], thickness=plate, depth=plate*.5)
def crinkle(b, p, q, r, s, amp, mat, seed, size=.13):  # foil blanket over a frame: hard folds, never a smooth sheet
    p, q, r, s = map(V, (p, q, r, s)); nu, nv = max(2, int((q-p).length/size)), max(2, int((s-p).length/size)); n = (q-p).cross(s-p).normalized(); R_ = random.Random(seed); k = b.slot(mat); G = []
    for i in range(nu+1):
        G.append([])
        for j in range(nv+1): u, v = i/nu, j/nv; edge = min(1, 6*min(u, 1-u, v, 1-v)+.25); u2, v2 = u+(R_.random()-.5)*.6/nu*(0 < i < nu), v+(R_.random()-.5)*.6/nv*(0 < j < nv); x = p.lerp(q, u2).lerp(s.lerp(r, u2), v2); G[-1].append(b.bm.verts.new(x+n*amp*edge*(R_.random()**1.6*1.5-.4+.5*math.sin(u*9+seed)*math.sin(v*7+seed*2))))
    for i in range(nu):
        for j in range(nv):
            a, c, d, e = G[i][j], G[i+1][j], G[i+1][j+1], G[i][j+1]
            for t in (((a, c, d), (a, d, e)) if R_.random() < .5 else ((a, c, e), (c, d, e))): f = b.bm.faces.new(t); f.material_index = k; f.smooth = False
def wrap(b, a, c, r, mat, seed, n=9, size=.16):  # foil wound round a strut
    a, c = V(a), V(c); d = (c-a); q = d.to_track_quat("Z", "Y"); m = max(3, int(d.length/size)); R_ = random.Random(seed); k = b.slot(mat); G = [[b.bm.verts.new(a+d*(i/m)+q @ V((math.cos((j+.5*(i % 2))*math.tau/n), math.sin((j+.5*(i % 2))*math.tau/n), 0))*r*(.82+.36*R_.random())) for j in range(n)] for i in range(m+1)]
    for i in range(m):
        for j in range(n): J = (j+1) % n; w = (G[i][j], G[i][J], G[i+1][j]) if i % 2 == 0 else (G[i][j], G[i][J], G[i+1][J]); z = (G[i][J], G[i+1][J], G[i+1][j]) if i % 2 == 0 else (G[i][j], G[i+1][J], G[i+1][j]); [setattr(f, "material_index", k) or setattr(f, "smooth", False) for f in (b.bm.faces.new(w), b.bm.faces.new(z))]
@model
def Flyer(b):  # 1903: span 12.3 m, chord 2 m, elevator in front, twin pushers, rudder behind
    def wing(x0, x1, half, z, droop, ribs, deep):  # muslin sewn over spruce: it sags between the ribs and scallops at the back
        n = ribs*2; m = 12; rows = []; k = b.slot("cloth")
        for i in range(n+1):
            y = -half+2*half*i/n; zz = z-droop*(y/half)**2; rib = i % 2 == 0; tip = .20*max(0, abs(y)/half-.92)/.08; row = []
            for j in range(m*2):
                u = j/m if j <= m else (2*m-j)/m; up = j <= m; back = .035*(not rib)*max(0, 1-u*6); x = x0+back+(x1-x0-back)*u-tip*(x1-x0)*.35*max(0, .5-u)*2
                camber = deep*math.sin(math.pi*min(1, (1-u)**.62)); th = (.020 if rib else .011)*math.sin(math.pi*min(1, max(0, u)))**.5+.004; row.append(b.bm.verts.new((x, y, zz+camber+(th if up else -th))))
            rows.append(row)
        for a, c in zip(rows, rows[1:]):
            for q in range(2*m): f = b.bm.faces.new((a[q], a[(q+1) % (2*m)], c[(q+1) % (2*m)], c[q])); f.material_index = k; f.smooth = True
        for r in (rows[0], rows[-1]): f = b.bm.faces.new(r); f.material_index = k
    def bent(P, r, mat="wood", n=8, seg=7):  # steamed ash: one stick through these points
        P = [V(p) for p in P]; Q = [P[0]*2-P[1]]+P+[P[-1]*2-P[-2]]; pts = []
        for i in range(1, len(Q)-2):
            for k in range(seg): t = k/seg; p0, p1, p2, p3 = Q[i-1:i+3]; pts.append(.5*((2*p1)+(p2-p0)*t+(2*p0-5*p1+4*p2-p3)*t*t+(3*p1-p0-3*p2+p3)*t**3))
        pts.append(P[-1]); k = b.slot(mat); R_ = []
        for i, p in enumerate(pts): d = (pts[min(i+1, len(pts)-1)]-pts[max(i-1, 0)]).normalized(); q = d.to_track_quat("Z", "Y"); R_.append([b.bm.verts.new(p+q @ V((math.cos(j*math.tau/n)*r, math.sin(j*math.tau/n)*r, 0))) for j in range(n)])
        for a, c in zip(R_, R_[1:]):
            for j in range(n): f = b.bm.faces.new((a[j], a[(j+1) % n], c[(j+1) % n], c[j])); f.material_index = k; f.smooth = True
        for e in (R_[0][::-1], R_[-1]): b.bm.faces.new(e).material_index = k
    def strut(a, c, r=.017, w=2.1):  # spruce, rounded fore and aft, let into a steel socket at each end
        a, c = V(a), V(c); d = (c-a).normalized(); q = Matrix((V((1, 0, 0))-d*d.x, d.cross(V((1, 0, 0))), d)).transposed().to_4x4(); n = 10; k = b.slot("wood"); [q.col[i].normalize() for i in range(3)]; L = (c-a).length
        R_ = [[b.bm.verts.new(a+d*(L*u)+(q @ V((math.cos(j*math.tau/n)*r*w*g, math.sin(j*math.tau/n)*r*g, 0)))) for j in range(n)] for u, g in ((0, .72), (.10, .95), (.5, 1.08), (.9, .95), (1, .72))]
        for e, f_ in zip(R_, R_[1:]):
            for j in range(n): f = b.bm.faces.new((e[j], e[(j+1) % n], f_[(j+1) % n], f_[j])); f.material_index = k; f.smooth = True
        for p, s_ in ((a, 1), (c, -1)): b.cyl(p-d*s_*.012, p+d*s_*.035, .024, "steel", n=10)
    wire = lambda a, c, r=.0013: b.cyl(a, c, r, "wire", n=4, cap=False); dz = lambda y: -.25*(y/6.15)**2; cam = lambda x: .085*math.sin(math.pi*min(1, max(0, (1-(x+1)/2))**.62)); top = lambda x, y: 1.88+dz(y)+cam(x)-.012; low = lambda x, y: dz(y)+cam(x)+.014
    for z in (0, 1.88): wing(-1, 1, 6.15, z, .25, 32, .085)
    B_ = [-5.85, -4.35, -2.85, -1.42, 0, 1.42, 2.85, 4.35, 5.85]
    for x in (-.62, .93):
        for y in B_: strut((x, y, low(x, y)), (x, y, top(x, y)))
        for y, Y in zip(B_, B_[1:]): wire((x, y, low(x, y)), (x, Y, top(x, Y))); wire((x, Y, low(x, Y)), (x, y, top(x, y)))
    for y in B_: wire((-.62, y, low(-.62, y)), (.93, y, top(.93, y))); wire((.93, y, low(.93, y)), (-.62, y, top(-.62, y)))
    for x, r in ((.985, .018), (-.62, .014)):  # spars show through as a ridge along the cloth
        for z in (0, 1.88): bent([(x, y, z+dz(y)+(cam(x) if x < .9 else .0)) for y in (-6.0, -4, -2, 0, 2, 4, 6.0)], r, "cloth", 8, 4)
    # skids run forward and sweep up to carry the elevator; everything else hangs from them
    for z in (.42, 1.16): wing(2.95, 3.70, 1.85, z, 0, 9, .028)
    for y in (-.62, .62):
        bent([(-1.45, y, -.60), (-.6, y, -.63), (.8, y, -.63), (1.9, y, -.60), (2.75, y, -.30), (3.18, y, .20), (3.34, y, .43)], .024); strut((3.34, y, .44), (3.34, y, 1.17), .012); bent([(.93, y, top(.93, y)), (2.1, y, 1.56), (3.34, y, 1.17)], .014); bent([(.93, y, low(.93, y)), (2.2, y, -.10), (2.75, y, -.30)], .014)
        for x in (-.62, .15, .93): strut((x, y, -.61), (x, y, low(x, y)-.02), .015)
        wire((-.62, y, -.6), (.93, y, low(.93, y))); wire((.93, y, -.6), (-.62, y, low(-.62, y))); wire((.93, y, low(.93, y)), (3.34, y, 1.17)); wire((.93, y, top(.93, y)), (3.34, y, .44))
        for x in (3.05, 3.62): wire((x, y, .45), (x, -y, 1.17)); strut((x, y*2.6, .44), (x, y*2.6, 1.17), .010)
    for x in (-1.2, -.62, .93, 2.2): b.cyl((x, -.62, -.60 if x < 1 else -.52), (x, .62, -.60 if x < 1 else -.52), .013, "wood", n=8)
    for y in (-.25, .25):  # twin rudders: muslin over a thin frame, held off the wings by four outriggers
        k = b.slot("cloth"); G = [[[b.bm.verts.new((-3.58+.56*u, y+s_*(.004+.009*math.sin(math.pi*u)**.6*(1 if j % 3 == 0 else .55)), .02+1.86*j/12)) for u in (0, .15, .35, .6, .85, 1)] for j in range(13)] for s_ in (-1, 1)]
        for s_, g_ in zip((0, 1), G):
            for r0, r1 in zip(g_, g_[1:]):
                for i in range(5): f = b.bm.faces.new((r0[i], r0[i+1], r1[i+1], r1[i]) if s_ == 0 else (r0[i], r1[i], r1[i+1], r0[i+1])); f.material_index = k; f.smooth = True
        [b.cyl((x, y, .0), (x, y, 1.90), .011, "wood", n=8) for x in (-3.58, -3.02)]; [b.cyl((-3.59, y, z), (-3.01, y, z), .008, "wood", n=6) for z in (.02, .64, 1.26, 1.88)]
    for z in (.02, 1.88): b.cyl((-3.02, -.27, z), (-3.02, .27, z), .010, "wood", n=6)
    for y in (-.62, .62): bent([(-.95, y, low(-.95, y)), (-2.0, y*.75, .02), (-3.02, y*.42, .02)], .013); bent([(-.95, y, top(-.95, y)), (-2.0, y*.75, 1.90), (-3.02, y*.42, 1.88)], .013); wire((-.95, y, 1.88), (-3.02, y*.42, .02)); wire((-.95, y, .03), (-3.02, y*.42, 1.88))
    # screws turn on tubes braced between the wings, driven by chain in guide tubes
    for y in (-1.55, 1.55):
        b.cyl((-.62, y, .95), (-1.52, y, .95), .021, "steel", n=14); b.cyl((-1.46, y, .95), (-1.52, y, .95), .055, "steel", n=20); bent([(-.62, y-.30, low(-.62, y)), (-1.05, y, .95), (-.62, y+.30, low(-.62, y))], .011, "steel", 8, 5) if False else None
        for s_ in (-1, 1):
            for z_ in (low(-.62, y), top(-.62, y)): p0 = V((-.62, y+s_*.32, z_)); b.cyl(p0, (-1.16, y, .95), .0085, "grey", n=8); ball(b, p0, .020, "grey", n=10); b.box(p0+V((.02, 0, 0)), (.07, .05, .012), "grey", .002)
        b.cyl((-1.12, y, .95), (-1.20, y, .95), .034, "grey", n=16)
        b.cyl((-.98, y, .95), (-.995, y, .95), .145, "grey", n=48); b.cyl((-.976, y, .95), (-.999, y, .95), .040, "grey", n=20); [b.cyl((-.979, y+math.cos(a)*.092, .95+math.sin(a)*.092), (-.996, y+math.cos(a)*.092, .95+math.sin(a)*.092), .026, "dark", n=14) for a in [i*math.tau/6 for i in range(6)]]
        for o in (-1, 1): t = V((-.985, -.42, .23+o*.052)); e = V((-.985, y, .95+o*.143*(1 if y < 0 else -1))); b.cyl(t, e, .0050, "dark", n=8); b.cyl(t.lerp(e, .12), t.lerp(e, .84), .0085, "grey", n=10); [b.cyl(t.lerp(e, u_)-V((0, .012, 0)), t.lerp(e, u_)+V((0, .012, 0)), .0105, "grey", n=10) for u_ in (.12, .84)]
        b.cyl((-.9815, y, .95), (-.9935, y, .95), .1535, "dark", n=48)  # the chain where it lies on the wheel
        b.cyl((-1.52, y, .95), (-1.70, y, .95), .016, "steel", n=12); b.cyl((-1.615, y, .95), (-1.640, y, .95), .030, "steel", n=6)  # the shaft runs on through the screw's hub to a nut
    # the engine: four cylinders lying on their side in an aluminium crankcase, flywheel aft, a tall thin radiator on the strut
    ey = -.42; b.box((.12, ey, .20), (.62, .27, .22), "steel", .045); b.box((.12, ey-.02, .10), (.70, .32, .035), "wood", .008)
    for i in range(4):
        x = -.09+i*.14; b.cyl((x, ey-.12, .21), (x, ey-.40, .21), .056, "steel", n=22); [b.cyl((x, ey-.17-k*.055, .21), (x, ey-.178-k*.055, .21), .062, "dark", n=22) for k in range(4)]; b.cyl((x, ey-.40, .21), (x, ey-.45, .21), .034, "dark", n=16); b.cyl((x, ey-.425, .23), (x, ey-.425, .33), .013, "steel", n=10); b.cyl((x, ey-.425, .19), (x, ey-.425, .07), .017, "dark", n=10); ball(b, (x, ey-.425, .335), .016, "yellow", n=10)
    b.cyl((-.16, ey-.425, .335), (.40, ey-.425, .335), .008, "steel", n=8); b.cyl((-.26, ey, .23), (-.31, ey, .23), .20, "steel", n=40); b.cyl((-.255, ey, .23), (-.262, ey, .23), .165, "dark", n=40); b.cyl((-.20, ey, .23), (-.985, ey, .23), .016, "steel", n=12); b.cyl((-.95, ey, .23), (-1.0, ey, .23), .052, "steel", n=20); [b.box((-.985, ey+math.cos(i*math.tau/8)*.056, .23+math.sin(i*math.tau/8)*.056), (.008, .014, .010), "steel", 0, Matrix.Rotation(i*math.tau/8+math.pi/2, 3, "X").to_quaternion()) for i in range(8)]
    b.cyl((.16, ey+.02, .31), (.16, ey+.02, .37), .045, "steel", n=16); b.box((.30, ey+.05, .37), (.22, .16, .09), "steel", .02); bent([(.40, ey, .31), (.62, ey+.05, .40), (.87, ey+.10, .50)], .013, "steel"); bent([(.40, ey-.10, .16), (.64, ey, .12), (.87, ey+.10, .16)], .013, "steel")
    b.box((.885, ey+.10, .90), (.030, .13, 1.52), "steel", .010); [b.box((.885, ey+.10, .20+i*.072), (.038, .138, .010), "dark", 0) for i in range(20)]; b.cyl((.80, .92, 1.52), (.80, .92, 1.76), .055, "steel", n=20); bent([(.80, .92, 1.52), (.60, .3, 1.2), (.2, ey, .42)], .006, "steel")  # petrol can high on a strut
    # the cradle his hips move, and the lever for the elevator
    b.box((-.30, .38, .105), (.34, .50, .03), "wood", .008); [b.box((-.30, .38+t*.235, .16), (.30, .022, .13), "wood", .006) for t in (-1, 1)]; wire((-.45, .60, .12), (-.62, 2.85, low(-.62, 2.85))); wire((-.45, .16, .12), (-.62, -2.85, low(-.62, -2.85))); b.cyl((.90, .53, .06), (.80, .53, .30), .010, "wood", n=8); b.cyl((.55, .20, .10), (.95, .20, .10), .010, "wood", n=8); b.cyl((.84, .22, .165), (.84, .60, .165), .011, "wood", n=8)
    Z = np.load(ROOT/"assets/src/pilot.npz"); vs = [b.bm.verts.new(p) for p in Z["v"].tolist()]; ks = [b.slot(str(n)) for n in Z["names"]]
    for f, m in zip(Z["f"].tolist(), Z["m"].tolist()):
        try: q = b.bm.faces.new([vs[i] for i in f]); q.material_index = ks[m]; q.smooth = True
        except ValueError: pass
@plain
def Prop():  # one of the Flyer's screws, 2.6 m of spruce, turning about X some 340 times a minute. Film of that shows no blade, only two fans, dense at the hub and thin at the tips: red in the vertex colour is the share of the time the blade is there
    b = Cargo(); b.cyl((-.062, 0, 0), (.062, 0, 0), .078, mat="wood", n=20); [b.cyl((s*.062, 0, 0), (s*.070, 0, 0), .060, (.6, .6, .6), mat="steel", n=20) for s in (-1, 1)]
    for i in range(6): a = i*math.tau/6; b.cyl((.070, math.cos(a)*.043, math.sin(a)*.043), (.076, math.cos(a)*.043, math.sin(a)*.043), .006, (.6, .6, .6), mat="steel", n=6)
    nr, na = 14, 96  # the eye and a film camera both see a thin disc, the blade's share of each turn, and the two blades smeared over a sixth of a turn
    def at(i, j):
        u = i/nr; r = .078+1.222*u; ch = (.05+.17*math.sin(min(1, u*1.25)*math.pi*.62))*(1-.25*max(0, u-.85)/.15); a = j*math.tau/na; d = min(abs((a-k_+math.pi) % math.tau-math.pi) for k_ in (math.pi/2, 3*math.pi/2)); disc = min(.30, 2*ch/(math.tau*r))*.75; blade = min(.55, ch/(r*.62))*math.exp(-(d/.30)**2)
        return V((0, math.cos(a)*r, math.sin(a)*r)), min(.42, disc+blade*.6)*(1 if i < nr else 0)*min(1, .10+u*5)
    for i in range(nr):
        for j in range(na): q = [at(i, j), at(i+1, j), at(i+1, j+1), at(i, j+1)]; b.face([p for p, _ in q], mat="propblur"); b.col[-4:] = [(o, o, o, 0) for _, o in q]
    return b.done("SM_Prop")
@model
def Rail(b):  # the launching rail and the bench that held the wing up, as they were left: every piece stands on the sand where the sand is (dune() is the beach itself) and has settled a little into it
    r = random.Random(17); g = lambda x, y: float(dune(np.float64(x), np.float64(y)))
    for i in range(4): b.box((-13.6+i*4.6, 0, .13), (4.58, .10, .10), "wood", .006); b.box((-13.6+i*4.6, 0, .185), (4.58, .05, .012), "steel", 0)
    for i in range(22): x, y = -15.6+i*.86, r.uniform(-.03, .03); lo = min(g(x, y-.3), g(x, y), g(x, y+.3))-.03; b.box((x, y, (.09+lo)/2), (.13, .62, .09-lo), "wood", .008, Matrix.Rotation(r.uniform(-.06, .06), 3, "Z").to_quaternion())
    z = min(g(-2.2, -5.0+t*.40) for t in (-1, 1))-.025; b.box((-2.2, -5.0, z+.46), (.42, 1.05, .05), "wood", .006); [b.box((-2.2, -5.0+t*.40, z+.19), (.38, .045, .52), "wood", .005) for t in (-1, 1)]; b.box((-2.2, -5.0, z+.22), (.03, .8, .12), "wood", .004)
    b.cyl((.6, -7.1, g(.6, -7.1)+.012), (2.0, -6.6, g(2.0, -6.6)+.014), .02, "wood", n=8); b.box((2.15, -6.55, g(2.15, -6.55)+.002), (.30, .22, .012), "steel", .003, Matrix.Rotation(.34, 3, "Z").to_quaternion())
    z = min(g(.4+dx, -7.9+dy) for dx in (-.2, .2) for dy in (-.15, .15))-.02; b.box((.4, -7.9, z+.15), (.44, .30, .30), "wood", .008, Matrix.Rotation(.5, 3, "Z").to_quaternion())
    print("LOG rail ground", round(g(-2.2, -5.0), 3), round(g(.4, -7.9), 3), round(g(0, 0), 3))
@model
def Sputnik(b):  # PS-1, 58 cm: two polished half shells bolted through a flange with 36 bolts and a seal between; four whips, two of 2.4 m and two of 2.9 m, hinged to the front half and sprung back 35 degrees from the axis
    k = b.slot("sputnik"); n, m = 192, 96; rows = []
    for i in range(m+1): t = math.pi*i/m; rows.append([b.bm.verts.new((.29*math.cos(t), .29*math.sin(t)*math.cos(j*math.tau/n), .29*math.sin(t)*math.sin(j*math.tau/n))) for j in range(n)] if 0 < i < m else [b.bm.verts.new((.29*math.cos(t), 0, 0))])
    for a, c in zip(rows, rows[1:]):
        for j in range(n): J = (j+1) % n; f = b.bm.faces.new((a[0], c[j], c[J]) if len(a) == 1 else (a[j], c[0], a[J]) if len(c) == 1 else (a[j], c[j], c[J], a[J])); f.material_index = k; f.smooth = True
    for s in (-1, 1): b.cyl((s*.0009, 0, 0), (s*.0062, 0, 0), .2990, "sputrim", n=128); b.cyl((s*.0062, 0, 0), (s*.0105, 0, 0), .2915, "sputrim", r2=.2885, n=128, cap=False)  # the two flanges, each with the fillet that runs it into its shell
    b.cyl((-.0009, 0, 0), (.0009, 0, 0), .2975, "dark", n=128, cap=False)  # the seal
    for i in range(36):
        a = i*math.tau/36; o = V((0, math.cos(a), math.sin(a)))*.2950; b.cyl(V((.0062, 0, 0))+o, V((.0070, 0, 0))+o, .0040, "sputrim", n=14); b.cyl(V((.0070, 0, 0))+o, V((.0104, 0, 0))+o, .0032, "sputrim", n=6); b.cyl(V((-.0062, 0, 0))+o, V((-.0100, 0, 0))+o, .0034, "sputrim", n=6); b.cyl(V((-.0100, 0, 0))+o, V((-.0128, 0, 0))+o, .0024, "sputrim", n=8)
    for i in range(4):
        a = math.pi/4+i*math.pi/2; o = V((0, math.cos(a), math.sin(a))); t = V((0, -math.sin(a), math.cos(a))); L = 2.9 if i % 2 else 2.4; nn = (V((.22, 0, 0))+o*.19).normalized(); p = nn*.29; d = (V((-.819, 0, 0))+o*.574).normalized(); e = (d-nn*d.dot(nn)).normalized(); Q = Matrix((e, t, nn)).transposed().to_quaternion()
        b.cyl(p-nn*.006, p+nn*.006, .040, "sputrim", n=40); b.cyl(p+nn*.006, p+nn*.010, .031, "sputrim", n=40)  # the pad riveted to the shell
        for q in range(8): c = p+nn*.006+(e*math.cos(q*math.tau/8+.39)+t*math.sin(q*math.tau/8+.39))*.0355; b.cyl(c, c+nn*.0022, .0030, "sputrim", n=8)
        h = p+nn*.034-e*.004  # the hinge: two cheeks, a pin, and the knuckle of the socket between them
        for s in (-1, 1): b.box(p+nn*.022-e*.004+t*s*.0185, (.040, .0045, .040), "sputrim", .0012, Q); b.cyl(h+t*s*.0208, h+t*s*.0245, .0062, "sputrim", n=6)
        b.cyl(h-t*.0245, h+t*.0245, .0036, "sputrim", n=10); b.cyl(h-t*.0160, h+t*.0160, .0150, "sputrim", n=28); b.cyl(h, h+d*.050, .0150, "sputrim", n=28); b.cyl(h+d*.050, h+d*.058, .0185, "sputrim", n=28); b.cyl(h+d*.058, h+d*.175, .0150, "sputrim", r2=.0098, n=28); b.cyl(h+d*.175, h+d*.190, .0112, "sputrim", n=20)
        b.cyl(p+nn*.010-e*.024, p+nn*.024-e*.017, .0042, "sputrim", n=8)  # the stop it sprang back against
        r0 = .0070
        for u0, u1, r1 in ((.19, .34*L, .0060), (.34*L, .68*L, .0046), (.68*L, L, .0030)): b.cyl(h+d*u0, h+d*u1, r0, "sputrim", r2=r1, n=14); b.cyl(h+d*(u1-.012), h+d*(u1+.010), r1+.0014, "sputrim", n=12) if u1 < L else ball(b, h+d*L, .0042, "sputrim", n=10); r0 = r1-.0006
    nn = V((-.90, .30, .31)).normalized(); p = nn*.29; b.cyl(p-nn*.004, p+nn*.005, .021, "sputrim", n=28); b.cyl(p+nn*.005, p+nn*.012, .0125, "sputrim", n=6); b.cyl(p+nn*.012, p+nn*.014, .0060, "sputrim", n=12)  # the filling valve for the nitrogen, capped
def skin(b, pts, mats, seed=0, amp=.0025, size=.22):  # thin sheet riveted to a frame: flat panels, each its own finish, none of them quite flat
    r = random.Random(seed); n0 = len(b.bm.verts); vs = [b.bm.verts.new(p) for p in pts]; bmesh.ops.convex_hull(b.bm, input=vs); [b.bm.verts.remove(v) for v in vs if v.is_valid and not v.link_faces]; vs = [v for v in vs if v.is_valid]; F = list({f for v in vs for f in v.link_faces})
    bmesh.ops.dissolve_limit(b.bm, angle_limit=.03, verts=vs, edges=list({e for f in F for e in f.edges})); F = list({f for v in vs if v.is_valid for f in v.link_faces}); bmesh.ops.recalc_face_normals(b.bm, faces=F)
    for f in F: f.material_index = b.slot(r.choice(mats))
    F = bmesh.ops.triangulate(b.bm, faces=F)["faces"]; E = list({e for f in F for e in f.edges}); cuts = max(1, min(6, int(max(e.calc_length() for e in E)/size))); bmesh.ops.subdivide_edges(b.bm, edges=E, cuts=cuts, use_grid_fill=True)
    b.bm.verts.ensure_lookup_table(); W = [b.bm.verts[i] for i in range(n0, len(b.bm.verts))]; b.bm.normal_update(); move = []
    for v in W:
        if not v.link_faces: continue
        n0 = v.link_faces[0].normal
        if all(f.normal.dot(n0) > .9995 for f in v.link_faces): p = v.co*2.1+V((seed*1.7, seed*.9, 0)); move.append((v, n0*amp*(noise.noise(p)*1.5+noise.noise(p*3.1)*.6+(r.random()-.5)*.35)))
    for v, d in move: v.co += d
    for v in W:
        for f in v.link_faces: f.smooth = False
    b.bm.verts.index_update()
def blanket(b, pts, mats, seed, amp=.034, size=.075, lift=.014):  # one face of the descent stage: one or two big blankets, cut on a slant where they meet, taped along every edge and pinned down at studs
    p, q, r_, s = map(V, pts); R_ = random.Random(seed); n = (q-p).cross(s-p).normalized(); at = lambda u, v: p.lerp(q, u).lerp(s.lerp(r_, u), v); two = R_.random() < .6; u0, u1 = R_.uniform(.30, .70), R_.uniform(.30, .70)
    if R_.random() < .5: quads = [((0, 0), (u0, 0), (u1, 1), (0, 1)), ((u0, 0), (1, 0), (1, 1), (u1, 1))] if two else [((0, 0), (1, 0), (1, 1), (0, 1))]
    else: quads = [((0, 0), (1, 0), (1, u0), (0, u1)), ((0, u1), (1, u0), (1, 1), (0, 1))] if two else [((0, 0), (1, 0), (1, 1), (0, 1))]
    for i, Q_ in enumerate(quads):
        o = n*lift*(i+R_.random()); c4 = [at(*uv)+o for uv in Q_]; crinkle(b, *c4, amp, mats[i % len(mats)], seed*7+i, size)
        for a_, c_ in zip(c4, c4[1:]+c4[:1]):  # tape
            m_ = (a_+c_)/2+n*.012; L_ = (c_-a_).length; x_ = (c_-a_).normalized(); b.box(m_, (L_, .05, .004), "amber", 0, Matrix((x_, n.cross(x_), n)).transposed().to_quaternion())
    for i in range(1, 4):
        for j in range(1, 3): b.cyl(at(i/4, j/3)+n*.004, at(i/4, j/3)+n*.034, .014, "steel", n=8)
@model
def Lander(b):  # Apollo's lunar module, 7 m tall and 9.4 m across the feet: an octagon of gold, amber and black blankets on four legs, and on it a cabin of thin grey and black sheet with two triangular windows canted down over a square hatch
    def oct_(r, z): return [(math.cos(i*math.pi/4+math.pi/8)*r, math.sin(i*math.pi/4+math.pi/8)*r, z) for i in range(8)]
    lo, hi = oct_(2.24, 1.55), oct_(2.28, 3.16)
    for i in range(8):  # faces 0, 2, 4, 6 stand behind the legs
        j = (i+1) % 8; blanket(b, (lo[i], lo[j], hi[j], hi[i]), (("amber", "foil"), ("blackfoil", "blackfoil"), ("foil", "amber"), ("amber", "blackfoil"), ("blackfoil", "foil"), ("blackfoil", "blackfoil"), ("foil", "foil"), ("amber", "amber"))[i], i+1)
    hull(b, [(x*.985, y*.985, z) for x, y, _ in oct_(2.2, 0) for z in (1.57, 3.12)], ["dark"], 0, 0); crinkle(b, lo[0], lo[2], lo[4], lo[6], .03, "blackfoil", 60, .2)
    for i in range(8): j = (i+1) % 8; crinkle(b, (0, 0, 3.20), V(hi[i])+V((0, 0, .03)), V(hi[j])+V((0, 0, .03)), (0, 0, 3.20), .02, ("foil", "blackfoil", "amber", "foil")[i % 4], 40+i, .22)
    hull(b, [(x, y, z) for x, y, _ in oct_(2.33, 0) for z in (3.14, 3.19)], ["grey", "dark"], 5, 0)
    b.cyl((0, 0, 1.7), (0, 0, .62), .34, "dark", r2=.74, n=40, cap=False); b.cyl((0, 0, .64), (0, 0, .60), .75, "steel", n=40, cap=False); b.cyl((0, 0, 1.36), (0, 0, 1.40), .46, "dark", n=24)
    for i in range(4):
        a = i*math.pi/2; c, s = math.cos(a), math.sin(a); o = lambda r, z, t=0: V((c*r-s*t, s*r+c*t, z)); top, knee, foot = o(2.96, 2.98), o(3.56, 1.60), o(4.22, .22)
        for t in (-1, 1):  # the outrigger: four tubes from the corners of the face to the head of the leg
            b.cyl(o(2.07, 3.10, t*.84), top, .032, "bare", n=10); b.cyl(o(2.07, 1.62, t*.84), top, .032, "bare", n=10); wrap(b, o(2.08, 1.72, t*.86), knee+o(0, 0, t*.05)-o(0, 0), .058, "blackfoil" if i % 2 else "foil", 90+i*2+t, 7); b.cyl(o(2.07, 3.10, t*.84), o(2.60, 2.30, t*.40), .018, "bare", n=8); b.cyl(o(2.60, 2.30, t*.40), knee, .022, "bare", n=8)
        b.cyl(o(2.07, 3.10, -.84), o(2.07, 3.10, .84), .026, "bare", n=8); ball(b, top, .075, "steel", n=14)
        wrap(b, top, knee.lerp(foot, .12), .112, "foil", 70+i); b.cyl(knee.lerp(foot, .10), knee.lerp(foot, .16), .125, "steel", n=20); wrap(b, knee.lerp(foot, .14), foot+V((0, 0, .08)), .078, "amber", 80+i); ball(b, foot+V((0, 0, .05)), .10, "steel", n=14)
        k = b.slot("foil"); R_ = random.Random(300+i); P = [[b.bm.verts.new(o(4.22, 0)+V((math.cos(q*math.tau/22)*rr*(1+R_.uniform(-.03, .03)), math.sin(q*math.tau/22)*rr*(1+R_.uniform(-.03, .03)), zz+R_.uniform(-.008, .012)))) for q in range(22)] for rr, zz in ((.05, .10), (.24, .085), (.40, .10), (.47, .17), (.455, .10), (.40, .02), (.05, .015))]  # the pad: a dish under a wrinkled blanket
        for A_, B_ in zip(P, P[1:]):
            for q in range(22):
                for tri in ((A_[q], A_[(q+1) % 22], B_[q]), (A_[(q+1) % 22], B_[(q+1) % 22], B_[q])): f = b.bm.faces.new(tri); f.material_index = k; f.smooth = False
        if i: b.cyl(o(4.62, .05), o(5.05, .26), .008, "steel", n=6); b.cyl(o(5.05, .26), o(5.62, .95), .008, "steel", n=6)  # the feeler under each pad but the ladder's, bent aside as she settled
        a2 = a+math.pi/4; c2, s2 = math.cos(a2), math.sin(a2); d = V((c2, s2, 0)); t2 = V((-s2, c2, 0)); m = d*2.52+V((0, 0, 3.86))  # under each thruster quad a bent sheet turns the plume away from the blankets
        for q, (u_, w_) in enumerate(((-.20, .30), (0, .12), (.22, .02))): b.box(m+d*u_+V((0, 0, w_-.16)), (.30, .62, .012), "bare", 0, Matrix((d*math.cos(.85-q*.42)+V((0, 0, -math.sin(.85-q*.42))), t2, (d*math.sin(.85-q*.42)+V((0, 0, math.cos(.85-q*.42)))))).transposed().to_quaternion())
        for t in (-1, 1): b.cyl(d*2.12+t2*t*.26+V((0, 0, 3.17)), m+t2*t*.26+V((0, 0, -.06)), .016, "bare", n=8); b.cyl(d*1.80+t2*t*.26+V((0, 0, 3.19)), m+t2*t*.26+d*.18+V((0, 0, -.14)), .012, "bare", n=8)
    top_, foot_ = V((2.66, 0, 3.20)), V((4.30, 0, .14)); run = foot_-top_; out_ = V((-run.z, 0, run.x)).normalized(); out_ = out_ if out_.x > 0 else -out_
    for k in (-.215, .215): b.cyl(top_+V((0, k, 0)), foot_+V((0, k, 0)), .019, "bare", n=12); b.cyl(foot_+V((0, k, 0)), foot_+V((.015, k, -.050)), .030, "steel", n=12)
    for i in range(13): p = top_+run*((i+.6)/13); b.cyl(p+V((0, -.215, 0)), p+V((0, .215, 0)), .0135, "bare", n=10); b.box(p+out_*.012, (.045, .36, .006), "steel", .001)
    for u in (.12, .40, .66, .88): p = top_+run*u; [b.cyl(p+V((0, k, 0)), p-out_*.17+V((0, k*.25, -.02)), .011, "steel", n=8) for k in (-.215, .215)]  # standoffs back to the strut
    R_ = random.Random(69); ca_, sa_ = math.cos(math.radians(196)), math.sin(math.radians(196))  # boot prints: she stands at (27, 3.3) on the Moon() ground, turned 196 degrees and sunk 9 cm, so each print can lie on the dust itself
    def put(wx, wy, ang, wide=.30):  # trodden dust is darker than dust nobody has touched: a dark patch, and in it the sole
        lx, ly = (wx-27)*ca_-(wy-3.3)*sa_, (wx-27)*sa_+(wy-3.3)*ca_; z = float(moonf(np.array([wx]), np.array([wy]))[0])+.09; Qp = Matrix.Rotation(ang+math.radians(196), 3, "Z").to_quaternion()
        b.cyl((lx, ly, z-.03), (lx, ly, z+.010), wide*R_.uniform(.8, 1.2), "trod", n=9); b.box((lx, ly, z+.006), (.33, .13, .016), "lmblack", .004, Qp)
    for i in range(20): u_ = i/19; wx, wy = 22.6-10.2*u_, 4.9+1.3*math.sin(u_*3.0)+.8*u_; d_ = math.atan2(1.3*3.0*math.cos(u_*3.0)+.8, -10.2); put(wx-math.sin(d_)*(-1)**i*.15+R_.uniform(-.05, .05), wy+math.cos(d_)*(-1)**i*.15+R_.uniform(-.05, .05), d_+R_.uniform(-.2, .2))
    for i in range(16): put(22.6+R_.uniform(-.8, .5), 4.6+R_.uniform(-1.1, 1.1), R_.uniform(0, 6.3), .38)
    b.box((2.36, 0, 3.27), (1.16, .86, .035), "grey", .008); [b.box((1.84+q*.13, 0, 3.292), (.05, .80, .012), "steel", 0) for q in range(9)]  # the porch, ribbed for a boot
    for t in (-1, 1): b.cyl((1.80, t*.43, 3.30), (1.80, t*.43, 3.66), .014, "bare", n=8); b.cyl((1.80, t*.43, 3.66), (2.86, t*.43, 3.66), .014, "bare", n=8); b.cyl((2.86, t*.43, 3.66), (2.92, t*.43, 3.28), .014, "bare", n=8)
    # the cabin: a drum lying fore and aft, a chin under it with the hatch, and above the chin two flat faces that lean out over it
    z0 = 4.65; ring = lambda x, n=16, r=1.17: [(x, math.sin(i*math.tau/n+math.tau/32)*r, z0+math.cos(i*math.tau/n+math.tau/32)*r) for i in range(n)]
    W_ = lambda y: [V((1.47, y*.17, 5.20)), V((1.47, y*1.00, 5.16)), V((1.47, y*.30, 4.52))]
    skin(b, ring(.20)+ring(1.10), ["lmskin", "lmskin", "lmblack", "lmskin", "steel"], 21); skin(b, ring(1.09)+ring(1.30), ["lmskin", "lmblack", "lmskin", "steel"], 24); skin(b, [(x, y*yy, z) for x in (1.29, 1.46) for y in (-1, 1) for yy, z in ((1.14, 4.46), (1.14, 5.24), (.66, 5.52), (.58, 4.26))], ["lmskin", "lmskin", "lmblack"], 22, .007)
    for y in (-1, 1): skin(b, [(x, y*yy, z) for x in (.72, 1.40) for yy, z in ((1.10, 4.40), (1.10, 5.10), (1.34, 4.52), (1.34, 4.98))], ["lmblack", "lmskin"], 26+y, .007)  # the bulge of the cabin wall behind each window
    skin(b, [(1.66, y*.47, z) for y in (-1, 1) for z in (3.47, 4.42)]+[(1.56, y*.58, z) for y in (-1, 1) for z in (3.38, 4.50)]+[(.80, y*.66, z) for y in (-1, 1) for z in (3.34, 4.52)], ["lmskin", "lmblack", "lmskin"], 23, .006)
    for y in (-1, 1):  # windows: an inner and an outer pane in a deep frame, the long edge on top
        T_ = W_(y); nn = (T_[1]-T_[0]).cross(T_[2]-T_[0]).normalized(); nn = nn if nn.x > 0 else -nn; c = (T_[0]+T_[1]+T_[2])/3
        for g_, off, mat in ((1.24, .003, "lmblack"), (.90, .006, "dark"), (.74, .012, "glass")):
            vs = [b.bm.verts.new(c+(t-c)*g_+nn*off) for t in T_]; f = b.bm.faces.new(vs if (vs[1].co-vs[0].co).cross(vs[2].co-vs[0].co).dot(nn) > 0 else vs[::-1]); f.material_index = b.slot(mat)
        for q in range(3): p0, p1 = c+(T_[q]-c)*.98+nn*.030, c+(T_[(q+1) % 3]-c)*.98+nn*.030; b.cyl(p0, p1, .032, "lmskin", n=6); p0, p1 = c+(T_[q]-c)*.86+nn*.010, c+(T_[(q+1) % 3]-c)*.86+nn*.010; b.cyl(p0, p1, .022, "lmblack", n=6)
        b.cyl((1.67, y*.50, 3.62), (1.76, y*.50, 3.62), .012, "bare", n=6); b.cyl((1.67, y*.50, 4.30), (1.76, y*.50, 4.30), .012, "bare", n=6); b.cyl((1.76, y*.50, 3.62), (1.76, y*.50, 4.30), .012, "bare", n=8)  # a rail each side of the hatch
    b.box((1.665, 0, 3.93), (.03, 1.04, 1.04), "lmblack", .012); b.box((1.682, 0, 3.93), (.02, .80, .80), "grey", .02); b.box((1.695, -.28, 3.93), (.02, .05, .20), "steel", .006); [b.cyl((1.69, .40, 3.93+q*.30), (1.70, .40, 3.99+q*.30), .014, "steel", n=8) for q in (-1, 1)]; b.cyl((1.70, 0, 4.26), (1.705, 0, 4.26), .05, "glass", n=14)
    b.box((1.50, 0, 4.66), (.10, .16, .10), "dark", .02); b.cyl((1.54, 0, 4.66), (1.57, 0, 4.66), .040, "glass", n=12)  # the tracking light between the windows
    skin(b, [(x, y, z) for x in (-1.45, .22) for y, z in ((-1.40, 3.62), (-1.40, 5.02), (-.80, 5.62), (.80, 5.62), (1.40, 5.02), (1.40, 3.62), (.9, 3.36), (-.9, 3.36))], ["lmblack", "lmskin", "lmblack", "steel"], 3); skin(b, [(x, y, z) for x, k in ((-2.30, .86), (-1.50, 1)) for y, z in ((-1.32*k, 3.66), (-1.32*k, 5.20*k), (1.32*k, 5.20*k), (1.32*k, 3.66))], ["lmblack", "steel", "lmskin"], 11)
    for side, c0, h in ((-1, V((-.42, -1.58, 4.16)), (.74, .50, .66)), (1, V((-.50, 1.80, 4.12)), (.80, .66, .72))):  # the tanks under their covers; the fuel on the port side hangs further out
        skin(b, [c0+V((sx*h[0]*kx, sy*h[1]*ky, sz*h[2]*kz)) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1) for kx, ky, kz in ((1, .50, .50), (.50, 1, .50), (.50, .50, 1), (.82, .82, .82))], ["lmblack", "lmskin", "lmblack", "steel", "lmskin"], 5+side, .007, .24)
        crinkle(b, (-1.2, side*1.25, 3.26), (.9, side*1.25, 3.26), (.8, side*(1.75 if side < 0 else 2.0), 3.44), (-1.1, side*(1.75 if side < 0 else 2.0), 3.44), .05, "amber", 5+side)
    for x, y in ((1.62, 1.70), (1.62, -1.70), (-1.62, 1.70), (-1.62, -1.70)):  # four thrusters to a quad, on a boom out from the corner
        q = V((x, y, 4.84)); r0 = V((x*.52, y*.62, 4.60)); b.cyl(r0, q, .045, "bare", n=10); b.cyl(V((x*.52, y*.62, 5.12)), q, .028, "bare", n=8); b.cyl(V((x*.40, y*.70, 4.30)), q, .028, "bare", n=8); b.box(q, (.20, .20, .24), "lmskin", .02, Matrix.Rotation(math.pi/4, 3, "Z").to_quaternion())
        for d in ((1 if x > 0 else -1, 0, 0), (0, 1 if y > 0 else -1, 0), (0, 0, 1), (0, 0, -1)): d = V(d); b.cyl(q+d*.09, q+d*.17, .034, "steel", n=14); b.cyl(q+d*.16, q+d*.36, .030, "dark", r2=.088, n=20, cap=False); b.cyl(q+d*.20, q+d*.22, .052, "dark", n=14)
    b.cyl((-.1, 0, 5.58), (-.1, 0, 5.84), .44, "lmskin", n=32); b.cyl((-.1, 0, 5.84), (-.1, 0, 5.88), .40, "dark", n=32); [b.cyl((-.1+math.cos(q*math.tau/12)*.42, math.sin(q*math.tau/12)*.42, 5.84), (-.1+math.cos(q*math.tau/12)*.42, math.sin(q*math.tau/12)*.42, 5.86), .02, "steel", n=6) for q in range(12)]  # the tunnel she docked by
    skin(b, [(x, y, z) for x in (.42, 1.02) for y in (-.33, .33) for z in (5.50, 5.84-.2*(x > .5))], ["lmblack", "lmskin"], 9, .004); b.cyl((1.0, 0, 5.66), (1.12, 0, 5.98), .035, "steel", n=8); b.box((1.12, 0, 6.0), (.16, .22, .14), "lmskin", .02)
    dish(b, V((1.20, 0, 6.04)), V((.92, .1, .35)), .31, "white"); b.cyl((.50, -1.0, 5.35), (.52, -1.46, 6.0), .030, "bare", n=8); b.box((.52, -1.47, 6.03), (.12, .12, .12), "lmskin", .015); dish(b, V((.55, -1.50, 6.13)), V((-.25, .35, .9)), .33, "white")
    for p0, p1 in (((-1.3, -.9, 5.3), (-1.42, -1.12, 6.36)), ((-.9, 1.0, 5.3), (-.84, 1.22, 6.30))): p0, p1 = V(p0), V(p1); b.cyl(p0, p0.lerp(p1, .25), .020, "bare", n=8); b.cyl(p0.lerp(p1, .25), p1, .008, "steel", n=6); b.cyl(p0.lerp(p1, .55), p0.lerp(p1, .58), .05, "steel", n=10)  # the two aerials for talking to the ship overhead
    d = V((math.cos(math.pi/4), math.sin(math.pi/4), 0)); t2 = V((-d.y, d.x, 0)); Qm = Matrix((d*math.cos(.9)+V((0, 0, -math.sin(.9))), t2, d*math.sin(.9)+V((0, 0, math.cos(.9))))).transposed().to_quaternion()  # the stowage pallet swung down from the quadrant left of the ladder
    c_ = d*2.50+V((0, 0, 1.92)); b.box(c_, (.86, .96, .12), "grey", .015, Qm); crinkle(b, *[c_+Qm @ V((sx*.44, sy*.49, .07)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))], .018, "foil", 77, .09); crinkle(b, *[c_+Qm @ V((sx*.44, sy*.49, -.07)) for sx, sy in ((-1, 1), (1, 1), (1, -1), (-1, -1))], .018, "blackfoil", 78, .09); [b.cyl(d*2.10+t2*t*.45+V((0, 0, 2.6)), c_+Qm @ V((.40, t*.45, 0)), .010, "steel", n=6) for t in (-1, 1)]
def dish(b, c, d, r, mat):
    d = d.normalized(); q = d.to_track_quat("Z", "Y"); k = b.slot(mat); R_ = []
    for sgn in (0, .012):
        for i in range(6): u = i/5; R_.append([b.bm.verts.new(c+q @ V((math.cos(a)*r*max(u, .02), math.sin(a)*r*max(u, .02), .45*r*u*u-sgn))) for a in [j*math.tau/28 for j in range(28)]])
    for base_ in (0, 6):
        for i in range(5):
            for j in range(28): f = b.bm.faces.new((R_[base_+i][j], R_[base_+i+1][j], R_[base_+i+1][(j+1) % 28], R_[base_+i][(j+1) % 28])); f.material_index = k; f.smooth = True
    for i in (0, 5):  # the two shells closed at the hole and the rim: open, the recalculation below turns both the same way and one face of the dish is not there
        for j in range(28): b.bm.faces.new((R_[i][j], R_[i+6][j], R_[i+6][(j+1) % 28], R_[i][(j+1) % 28])).material_index = k
    b.cyl(c, c+d*r*.62, .010, "steel", n=6); ball(b, c+d*r*.62, .035, "dark", n=12)
def hexa(r, i): a = i*math.pi/3+math.pi/6; return V((math.cos(a)*r, math.sin(a)*r, 0))
def inhex(x, y, r): return all(x*math.cos(i*math.pi/3+math.pi/3)+y*math.sin(i*math.pi/3+math.pi/3) < r*math.cos(math.pi/6) for i in range(6))
def belly(x, y):  # sunlight and tension pull each gore into a shallow cup
    a = (math.atan2(y, x)-math.pi/6) % (math.pi/3)/(math.pi/3); rim = max(.01, 49*math.cos(math.pi/6)/math.cos((a-.5)*math.pi/3)); t = min(1, math.hypot(x, y)/rim); return -1.5*math.sin(math.pi*t)*math.sin(math.pi*a)-.35*math.sin(math.pi*a)*t**4
def hub(b, pre=""): b.cyl((0, 0, .4), (0, 0, -7), .55, pre+"steel", r2=.35, n=12); b.cyl((0, 0, -2.4), (0, 0, -3.6), 1.3, pre+"foil", n=8); b.box((0, 0, -4.6), (1.5, 1.5, 1.2), pre+"white", .1); b.box((0, 0, .7), (.35, .35, .35), pre+"lamp", 0); [b.box((s*2.4, 0, -4.6), (2.8, 1.5, .06), pre+"solar", 0) for s in (-1, 1)]  # pre: the whole sail has its own finishes, which draw in to nothing when the sail is a few dots wide
@model
def Sail(b):  # one hundred metres across, thinner than paper, with a hub that steers it
    k = b.slot("film"); n = 9; b.flat = {}
    for i in range(6):
        p, q = hexa(48.6, i), hexa(48.6, i+1); g = {}
        for u in range(n+1):
            for v in range(u+1):
                x = p.lerp(q, v/u)*(u/n) if u else V((0, 0, 0)); g[u, v] = w = b.bm.verts.new((x.x, x.y, belly(x.x, x.y))); b.flat[w] = (x.x, x.y)
        for u in range(n):
            for v in range(u+1):
                f = b.bm.faces.new((g[u, v], g[u+1, v], g[u+1, v+1])); f.material_index = k; f.smooth = True
                if v < u: f = b.bm.faces.new((g[u, v], g[u+1, v+1], g[u, v+1])); f.material_index = k; f.smooth = True
        b.cyl((0, 0, -.25), hexa(49.2, i)+V((0, 0, -.25)), .16, "sailsteel", n=5); b.cyl((0, 0, -6.5), hexa(49, i)+V((0, 0, -.3)), .035, "sailsteel", n=3); c = hexa(49.2, i); b.cyl(c-V((0, 0, .5)), c+V((0, 0, .15)), .32, "sailsteel", n=6)
    hub(b, "sail")
# the same sail after a hit: six pieces whose ragged edges fit back together exactly
TEAR = None
def tear():
    global TEAR
    if TEAR: return TEAR
    from mathutils.geometry import delaunay_2d_cdt
    r = random.Random(2171); P_ = [V((0, 0))]
    for i in range(6): a, c = hexa(48.6, i), hexa(48.6, i+1); P_ += [a.lerp(c, t/26).to_2d() for t in range(26)]
    while len(P_) < 3600:
        x, y = r.uniform(-49, 49), r.uniform(-49, 49)
        if inhex(x, y, 47.6): P_.append(V((x, y)))
    vs, _, fs, *_r = delaunay_2d_cdt(P_, [], [], 0, 1e-4); S = [(-22, 14, 1.25), (20, 24, 1.1), (30, -14, 1.0), (-4, -30, 1.05), (-34, -16, .85), (3, 1, .8)]
    def cell(x, y): wx, wy = x+4.5*math.sin(y*.31+1)+2.2*math.sin(y*.93+x*.4), y+4.5*math.sin(x*.27+2)+2.2*math.sin(x*1.07-y*.3); return min(range(6), key=lambda i: math.hypot(wx-S[i][0], wy-S[i][1])/S[i][2])
    TEAR = vs, [(f, cell(*(sum((vs[i] for i in f), V((0, 0)))/3))) for f in fs], cell; return TEAR
@model
def SailLoose(b):  # the sail that lost its steering: a flat, finely divided sheet. The engine's finish folds it over itself and lets it billow (Y_filmloose), which a fixed shape cannot do
    b.flat = {}; m = b.slot("filmloose"); n = 34
    for k in range(6):
        e0, e1 = hexa(48.6, k), hexa(48.6, k+1); G = {}
        for i in range(n+1):
            for j in range(i+1): p = (e0.lerp(e1, j/i) if i else e0)*(i/n); G[i, j] = v = b.bm.verts.new((p.x, p.y, 0)); b.flat[v] = (p.x, p.y)
        for i in range(n):
            for j in range(i+1):
                q = b.bm.faces.new((G[i, j], G[i+1, j], G[i+1, j+1])); q.material_index = m; q.smooth = True
                if j < i: q = b.bm.faces.new((G[i, j], G[i+1, j+1], G[i, j+1])); q.material_index = m; q.smooth = True
        for i in range(n):  # the boom goes with the film: a thin strip of the same sheet
            p, q = e0*(i/n), e0*((i+1)/n); t = (e1-e0).normalized()*.16; vs = [b.bm.verts.new(x) for x in (p-t+V((0, 0, -.2)), q-t+V((0, 0, -.2)), q+t+V((0, 0, -.2)), p+t+V((0, 0, -.2)))]; q_ = b.bm.faces.new(vs); q_.material_index = m
            for v in vs: b.flat[v] = (v.co.x, v.co.y)
    hub(b, "sail")
def zig(x): return abs(x % 2-1)*2-1
def sheet(b, at, nu, nv):  # a piece of sail film as a grid: at(i/nu, j/nv) gives where the point was on the whole sail (x, y) and where it is now
    m = b.slot("film"); G = [[None]*(nv+1) for _ in range(nu+1)]
    for i in range(nu+1):
        for j in range(nv+1): fl, p = at(i/nu, j/nv); G[i][j] = v = b.bm.verts.new(p); b.flat[v] = (fl[0], fl[1])
    for i in range(nu):
        for j in range(nv): q = b.bm.faces.new((G[i][j], G[i+1][j], G[i+1][j+1], G[i][j+1])); q.material_index = m; q.smooth = True
def ribbon(b, fl0, fl1, w, seed, hold=.08, roll=False):  # a strip torn along a rip-stop line and still held at one end: it bends away in a long slack arc with a kink or two and half a twist. Only now and then does the free end roll up
    r = random.Random(seed); fl0, fl1 = V((*fl0, 0)), V((*fl1, 0)); L = (fl1-fl0).length; t = (fl1-fl0).normalized(); n = V((0, 0, 1)); bn = n.cross(t); N = max(16, int(L*1.2)); sg = r.choice((-1, 1)); tw = r.uniform(.2, 1.6)*r.choice((-1, 1)); R0 = r.uniform(35, 140); kinks = sorted(r.uniform(.15, .9) for _ in range(r.randint(1, 3))); ka = [r.uniform(-.9, .9) for _ in kinks]; ro = r.uniform(.86, .93); P = [fl0.copy()+V((0, 0, belly(fl0.x, fl0.y)))]; T = [t.copy()]; Nn = [n.copy()]
    for i in range(N):
        u = (i+.5)/N; ang = 0 if u < hold else L/N/R0*sg
        if roll and u > ro: ang = L/N/r.uniform(1.6, 2.4)*sg
        for kk, a_ in zip(kinks, ka):
            if abs(u-kk) < .5/N: ang += a_  # a crease across the strip
        q = Matrix.Rotation(ang, 3, bn.normalized()); T.append((q @ T[-1]).normalized()); Nn.append((q @ Nn[-1]).normalized()); P.append(P[-1]+T[-1]*(L/N))
    def at(u, v): i = min(N, int(round(u*N))); a = tw*max(0, u-hold)**1.3; c = (v-.5)*w; d = bn*math.cos(a)+Nn[i]*math.sin(a); fl = fl0+t*L*u+bn*c; return fl, P[i]+d*c+Nn[i]*zig(u*L*.35+seed)*.10
    sheet(b, at, N, 2)
def gore(b, k, u0, u1, r, fold=0., roll=0., k1=None):  # a creased sheet of one gore (or two still joined at their boom: k1), from u0 to u1 of the way out. fold: it has folded about a line across it by that angle. roll: its outer edge has curled over, radius in metres
    e0, e1 = hexa(48.6, k), hexa(48.6, k+1 if k1 is None else k1+1); span = 1 if k1 is None else 2; em = hexa(48.6, k+1); ax = r.uniform(0, math.pi); fd = V((math.cos(ax), math.sin(ax))); amp = r.uniform(.5, 1.3); fa = r.uniform(0, math.pi); fn = V((math.cos(fa), math.sin(fa), 0)); fo = (e0+e1)*r.uniform(.15, .3); sg = r.choice((-1, 1)); ur = u1-(u1-u0)*r.uniform(.12, .22)
    def P(u, v):
        if span == 1: return e0*u*(1-v)+e1*u*v
        return (e0*u*(1-2*v)+em*u*2*v) if v < .5 else (em*u*(2-2*v)+e1*u*(2*v-1))
    def at(u_, v):
        u = u0+(u1-u0)*u_; p = P(u, v); z = belly(p.x, p.y)+zig(p.to_2d().dot(fd)*.085+k)*amp*min(1, u_*3)+zig(p.to_2d().dot(V((-fd.y, fd.x)))*.05+2.3*k)*amp*.6*min(1, u_*3)+1.1*math.sin(p.x*.09+k)*math.sin(p.y*.07+2*k)*u_; q = V((p.x, p.y, z))
        if roll and u > ur: s_ = (u-ur)*48.6; pr = P(ur, v); od = P(1, v).normalized(); q = V((pr.x, pr.y, z))+od*roll*math.sin(s_/roll)+V((0, 0, sg*roll*(1-math.cos(s_/roll))))
        d = (q-fo).dot(fn)
        if fold and d > 0: base = q-fn*d; q = base+fn*d*math.cos(fold)+V((0, 0, sg*d*math.sin(fold)))+V((0, 0, sg*min(d, 1.2)))  # folded flat over itself, a hand's width of bend at the crease
        return p, q
    sheet(b, at, int(40*(u1-u0))+6, 26*span)
def torn(b, k):  # one part of a sail that has come apart. The film tears straight, along the seams at the booms and along the rip-stop lines, so no two parts are alike: two gores still joined and folded like a book, strips hanging from a sprung boom, a half sheet, the hub with what stayed on it
    r = random.Random(k+5); b.flat = {}; e0, e1 = hexa(48.6, k), hexa(48.6, k+1); P = lambda u, v: e0*u*(1-v)+e1*u*v
    def strips(us, rolled=()):
        for j, (ua, ub) in enumerate(us): um = (ua+ub)/2; va, vb = (0, r.uniform(.7, 1)) if (j+k) % 2 == 0 else (1, r.uniform(0, .3)); ribbon(b, P(um, va).to_2d(), P(um, vb).to_2d(), (ub-ua)*48.6, k*11+j, roll=j in rolled)
    def boom(sprung=2.5):
        sg = 1 if k % 2 else -1; pts = [V((*(e0*u).to_2d(), belly(*(e0*u).to_2d())-.25-sprung*sg*u*u)) for u in (0.04, .3, .55, .8, 1.0)]
        for p, q in zip(pts, pts[1:]): b.cyl(p, q, .16, "steel", n=6)
        c0 = pts[-1]; c1 = V((*(e0*.12).to_2d(), -6.0))
        for i in range(10): p, q = [c0.lerp(c1, (i+d_)/10)+V((0, 0, -2.5*math.sin(math.pi*(i+d_)/10))) for d_ in (0, 1)]; b.cyl(p, q, .03, "steel", n=4)
    if k == 0: gore(b, 0, .08, .97, r, fold=r.uniform(1.9, 2.5), k1=1); boom(.6)  # two gores, sail-sized
    elif k == 1: boom(3.5); ribbon(b, (e0*.5).to_2d(), (e0*.5+(e1-e0).normalized()*30).to_2d(), 2.2, 17, .02); ribbon(b, (e0*.86).to_2d(), (e0*.86+(e1-e0).normalized()*41).to_2d(), 1.3, 19, .02)
    elif k == 2: gore(b, 2, .08, .93, r, roll=5.5); boom(1.2)
    elif k == 3: gore(b, 3, .10, .52, r, fold=.9); strips(((.56, .61), (.66, .68), (.80, .86), (.93, .96)), rolled=(2,)); boom(2.0)
    elif k == 4: boom(4.5); strips(((.30, .34), (.62, .65), (.90, .95)))
    else: gore(b, 5, .06, .70, r, fold=2.7); strips(((.78, .82),)); hub(b)
for _k in range(6): exec(f"@model\ndef Tear{_k}(b): torn(b, {_k})")
@model
def Flake(b):  # confetti: the bits too small to track
    b.flat = {}
    def at(u, v): x = (u-.5)*5.2; c = (v-.5)*.9*(1-.3*abs(u-.5)); a_ = 2.6*u+.4; return (x+20, c+9), V((x, c*math.cos(a_), c*math.sin(a_)+.5*math.sin(u*3.1)))
    sheet(b, at, 14, 2)
def engines(b, x, n, r):
    for i in range(n): a = i*math.tau/n+.4; y, z = (math.cos(a)*r, math.sin(a)*r) if n > 1 else (0, 0); b.cyl((x, y, z), (x-1.6, y, z), .5, "steel", r2=.7); b.cyl((x-1.5, y, z), (x-4.4, y, z), .55, "bell", r2=1.55, n=24, cap=False); b.cyl((x-1.7, y, z), (x-1.8, y, z), .5, "throat", n=16)
def crate(b, c, n, m, r):  # a freight box: corner posts, corrugated sides, doors, a number plate, straps. n is the way it faces outwards
    x, y, z = c; L, W = 8.6, 5.6; b.box(c, (L-.3, W-.3, W-.3), m, .04)
    for sx in (-1, 1):
        for sy in (-1, 1): b.box((x+sx*(L/2-.12), y+sy*(W/2-.12), z), (.26, .26, W), "steel", .02)
        for s in (-1, 1): b.box((x+sx*(L/2-.12), y, z+s*(W/2-.12)), (.24, W, .24), "steel", .02)
    for sy in (-1, 1):
        for sz in (-1, 1): b.box((x, y+sy*(W/2-.12), z+sz*(W/2-.12)), (L, .22, .22), "steel", .02)
    for i in range(15):
        q = x-L/2+.6+i*(L-1.2)/14
        for s in (-1, 1): b.box((q, y+s*(W/2-.13), z), (.26, .12, W-.6), m, .02); b.box((q, y, z+s*(W/2-.13)), (.26, W-.6, .12), m, .02)
    u, v = (0, n[2]) if n[2] else (n[1], 0); o = W/2+.02
    b.box((x+2.9, y+u*o, z+v*o), (1.5, .05 if u else .9, .9 if u else .05), "white" if m != "white" else "orange", .01); b.box((x-2.6, y+u*o, z+v*o), (.7, .10 if u else 1.6, 1.6 if u else .10), "dark", .02)
    if r.random() < .5: [b.box((x+k, y, z), (.16, W+.10, W+.10), "yellow" if r.random() < .4 else "dark", .02) for k in (-1.6, 1.6)]
def hauler(b, cargo=True):
    r = random.Random(4)
    for y, z in ((-2, -2), (2, -2), (2, 2), (-2, 2)): b.cyl((-34, y, z), (32, y, z), .22, "white", n=10)
    for i in range(17):
        x = -34+i*4.125
        for (y, z), (Y, Z) in zip(((-2, -2), (2, -2), (2, 2), (-2, 2)), ((2, -2), (2, 2), (-2, 2), (-2, -2))):
            b.cyl((x, y, z), (x, Y, Z), .12, "white", n=6)
            if i < 16: b.cyl((x, y, z), (x+4.125, Y, Z), .08, "steel", n=6)
    kinds = ("bare", "white", "grey", "orange", "bare", "white", "radiator", "bare")
    for i in range(5 if cargo else 0):
        for j, (y, z) in enumerate(((-5.4, 0), (5.4, 0), (0, 5.4), (0, -5.4))):
            if (i, j) in ((3, 2), (1, 0), (4, 3)): b.box((-22+i*10, y*.55, z*.55), (7.6, 2.2 if y == 0 else .3, .3 if y == 0 else 2.2), "steel", .03); continue  # some berths are empty
            crate(b, (-22+i*10, y, z), (0, (y > 0)-(y < 0), (z > 0)-(z < 0)), kinds[(i*5+j*3) % 8], r)
    for s in (-1, 1): b.tank((-38, s*5.0, 0), (-30, s*5.0, 0), 2.7, "bare", 3); b.tank((-38, 0, s*5.0), (-30, 0, s*5.0), 2.1, "foil", 2)
    b.box((-41.2, 0, 0), (.6, 8.4, 8.4), "grey", .12); b.box((-43.6, 0, 0), (.4, 8.4, 8.4), "steel", .08)  # thrust frame between two plates
    for y in (-3.6, 0, 3.6):
        for z in (-3.6, 0, 3.6): b.cyl((-41.2, y, z), (-43.6, y*.9, z*.9), .16, "steel", n=8)
    for i in range(4): a = i*math.tau/4+math.tau/8; y, z = math.cos(a)*3.1, math.sin(a)*3.1; b.cyl((-43.6, y, z), (-45, y, z), .62, "steel", r2=.46, n=20); b.cyl((-45, y, z), (-48.6, y, z), .46, "bell", r2=1.45, n=36, cap=False); b.cyl((-45.05, y, z), (-45.15, y, z), .42, "throat", n=16); [b.cyl((-45-k*.85, y, z), (-45.12-k*.85, y, z), .74+k*.24, "steel", n=30, cap=False) for k in range(1, 4)]; b.pipe([(-43.4, y*1.2, z*1.2), (-44.4, y*1.28, z*1.28), (-45.4, y*1.16, z*1.16)], .09, "steel")
    b.pipe([(-41, 2.6, 2.6), (-20, 2.4, 2.4), (30, 2.4, 2.4)], .16, "foil"); b.pipe([(-41, -2.6, 2.6), (-20, -2.4, 2.4), (30, -2.4, 2.4)], .12, "orange")
    b.cyl((32, 0, 0), (34, 0, 0), 3, "steel", n=36); b.cyl((34, 0, 0), (43, 0, 0), 4.1, "white", n=48); b.cyl((43, 0, 0), (46.5, 0, 0), 4.1, "bare", r2=2.2, n=48); b.cyl((34.7, 0, 0), (36.5, 0, 0), 4.13, "bare", n=48); b.cyl((38, 0, 0), (39, 0, 0), 4.16, "orange", n=48); b.box((45.2, 0, 1.7), (1.6, 4.4, .9), "glass", .05); [b.cyl((x, 0, 0), (x+.14, 0, 0), 4.17, "steel", n=48) for x in (34.6, 36.6, 40.8, 42.8)]
    for i in range(14): a = i*math.tau/14; b.box((36, math.cos(a)*4.1, math.sin(a)*4.1), (.5, .35, .35), "lamp", 0)
    for i in range(6): a = i*math.tau/6+.3; b.box((41.6, math.cos(a)*4.2, math.sin(a)*4.2), (1.2, .5, .5), "grey", .04)
    dish(b, V((40, 0, 5.6)), V((.4, .2, 1) if cargo else (-.6, .3, .75)), 1.7, "white"); b.cyl((40, 0, 4), (40, 0, 5.6), .12, "steel", n=8)  # on the voyage it looks back, so the Sun is on its face
    for s in (-1, 1):
        b.lamp((46, s*2.6, -1.6), (1, 0, 0)); b.cyl((29, s*2, 0), (29, s*23, 0), .16, "steel", n=8)
        for k in range(3): [b.box((25.95+q*1.02, s*(6.6+k*6.2+(j-1)*1.93), .03), (.98, 1.88, .06), "solar", 0) for q in range(7) for j in range(3)]; b.box((29, s*(6.6+k*6.2), -.03), (7.2, 5.9, .05), "bare", 0)
@model
def Hauler(b): hauler(b)  # bulk freighter, 92 m: a keel of open truss with freight boxes clamped to all four sides
# ---- the voyage: the same freighter with two top bays taken out, the Wren in a cradle on her spine, and every bay four freight containers of ISO 30 ft size (9125 x 2438 x 2591 mm).
# Corrugations 278 mm apart and 36 mm deep, corner castings 178 x 162 x 118 mm, four locking bars to a door end. Paint is in the vertex colour (alpha: how hard the part gets knocked),
# wear and codes come from the maps art/blender/cargo_maps.py makes. Film.cpp stands the Wren at (15, 0, 7.3) here, turned half way round, with both arms swung aft under her cabin.
CL, CW, CH, CG = 9.125, 2.438, 2.591, .08  # a container, and the gap between two lashed together
PAINTS = ((.165, .050, .033), (.042, .072, .118), (.082, .110, .090), (.40, .39, .355), (.072, .078, .086), (.265, .172, .058), (.265, .102, .042))
WREN = V((15, 0, 7.45))
class Cargo:
    def __init__(s): s.v = []; s.f = []; s.m = []; s.fm = []; s.col = []; s.u0 = []; s.u1 = []; s.u2 = []
    def slot(s, n):
        if n not in s.m: s.m.append(n)
        return s.m.index(n)
    def face(s, pts, col=(1, 1, 1), wear=0., mat="cargo", uv0=None, uv1=None, idx=0):  # pts run anticlockwise seen from outside
        pts = [V(p) for p in pts]; n = len(s.v); s.v += pts; s.f.append(list(range(n, n+len(pts)))); s.fm.append(s.slot(mat)); N = (pts[1]-pts[0]).cross(pts[2]-pts[0]); k = max(range(3), key=lambda i: abs(N[i])); a, b = [(1, 2), (0, 2), (0, 1)][k]
        for i, p in enumerate(pts): s.col.append((*col, wear)); s.u0.append(uv0[i] if uv0 else (p[a]/8, p[b]/2.6)); s.u1.append(uv1[i] if uv1 else (-1, -1)); s.u2.append((idx, 0))
    def box(s, c, d, col=(1, 1, 1), wear=.5, mat="cargo", rot=None):
        c, h = V(c), V(d)/2; R_ = rot or Matrix.Identity(3); P = [c+R_ @ V((h.x*(1 if i & 1 else -1), h.y*(1 if i & 2 else -1), h.z*(1 if i & 4 else -1))) for i in range(8)]
        for q in ((0, 4, 6, 2), (1, 3, 7, 5), (0, 1, 5, 4), (2, 6, 7, 3), (0, 2, 3, 1), (4, 5, 7, 6)): s.face([P[i] for i in q], col, wear, mat)
    def cyl(s, a, b, r, col=(1, 1, 1), wear=.6, mat="cargo", n=8, cap=True):
        a, b = V(a), V(b); q = (b-a).to_track_quat("Z", "Y"); ring = [q @ V((math.cos(i*math.tau/n)*r, math.sin(i*math.tau/n)*r, 0)) for i in range(n)]
        for i in range(n): j = (i+1) % n; s.face([a+ring[i], a+ring[j], b+ring[j], b+ring[i]], col, wear, mat)
        if cap: s.face([a+p for p in reversed(ring)], col, wear, mat); s.face([b+p for p in ring], col, wear, mat)
    def tube(s, pts, r, col=(1, 1, 1), wear=.3, mat="rubber", n=10):  # a hose: one skin through the points
        pts = [V(p) for p in pts]; rings = []
        for i, p in enumerate(pts):
            d = (pts[min(i+1, len(pts)-1)]-pts[max(i-1, 0)]).normalized(); q = d.to_track_quat("Z", "Y"); rings.append([p+q @ V((math.cos(k*math.tau/n)*r, math.sin(k*math.tau/n)*r, 0)) for k in range(n)])
        for A_, B_ in zip(rings, rings[1:]):
            for k in range(n): j = (k+1) % n; s.face([A_[k], A_[j], B_[j], B_[k]], col, wear, mat)
    def strap(s, a, b, w, col, side=(1, 0, 0), t=.014, mat="rubber"):  # webbing: a flat band from a to b, its width along side
        a, b = V(a), V(b); d = (b-a).normalized(); x = V(side).normalized(); x = (x-d*x.dot(d)).normalized(); y = d.cross(x); s.box((a+b)/2, (w, t, (b-a).length), col, .25, mat, Matrix((x, y, d)).transposed())
    def done(s, name):
        me = bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in s.v], [], s.f); me.update()
        for m in s.m: me.materials.append(MAT[m])
        me.polygons.foreach_set("material_index", s.fm)
        for n_, d in (("UVMap", s.u0), ("UV1", s.u1), ("UV2", s.u2)): me.uv_layers.new(name=n_).data.foreach_set("uv", [c for q in d for c in q])
        a = me.color_attributes.new("AO", "FLOAT_COLOR", "CORNER"); a.data.foreach_set("color", [c for q in s.col for c in q]); me.update()
        o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); return o
def corrugated(b, o, along, up, out, L, H, col, idx, r, label=None, depth=.036, pitch=.278):  # a pressed steel wall: o its lower corner, the ribs run along up
    o, along, up, out = V(o), V(along), V(up), V(out); n = int(L/pitch); lead = (L-n*pitch)/2; prof = [(0., 0.)]; shift = r.random()
    for i in range(n): x = lead+i*pitch; prof += [(x, 0.), (x+.070, 0.), (x+.138, 1.), (x+.210, 1.)]
    prof += [(L, 0.)]
    for (x0, d0), (x1, d1) in zip(prof, prof[1:]):
        if x1-x0 < 1e-4: continue
        p = [o+along*x0-out*depth*d0, o+along*x1-out*depth*d1]; q = [p[0], p[1], p[1]+up*H, p[0]+up*H]; uv0 = [((x0 if k in (0, 3) else x1)/8+shift, 0 if k < 2 else H/CH) for k in range(4)]
        uv1 = [(((x0 if k in (0, 3) else x1)-label[0])/label[2], ((0 if k < 2 else H)-label[1])/label[3]) for k in range(4)] if label else None
        shade = .90 if d0+d1 == 2 else 1.; b.face(q, tuple(c*shade for c in col), .55 if d0+d1 == 0 else .0, "cargo", uv0, uv1, idx)
def container(b, c, col, idx, door, r):  # c: the middle. door: which end has the doors
    c = V(c); hx, hy, hz = CL/2, CW/2, CH/2; steel = tuple(v*.8 for v in col); bare = (.22, .21, .20); dark = (.012, .012, .013)
    for sx in (-1, 1):
        for sy in (-1, 1):
            b.box(c+V((sx*(hx-.075), sy*(hy-.062), 0)), (.15, .124, CH-.236), steel, .9)  # corner post
            for sz in (-1, 1):
                k = c+V((sx*(hx-.089), sy*(hy-.081), sz*(hz-.059))); b.box(k, (.178, .162, .118), (.075, .072, .068), 1.)  # casting, with its holes
                b.box(k+V((sx*.0895, 0, 0)), (.003, .082, .052), dark, 0); b.box(k+V((0, sy*.0815, 0)), (.104, .003, .058), dark, 0); b.box(k+V((0, 0, sz*.0595)), (.110, .064, .003), dark, 0)
    for sy in (-1, 1):
        b.box(c+V((0, sy*(hy-.035), hz-.045)), (CL-.356, .07, .07), steel, .85); b.box(c+V((0, sy*(hy-.030), -hz+.085)), (CL-.356, .06, .17), steel, .9)
        along = (-sy, 0, 0); o = c+V((sy*(hx-.15), sy*(hy-.016), -hz+.17))  # the reading direction as seen from outside is -sy along the box
        corrugated(b, o, along, (0, 0, 1), (0, sy, 0), CL-.30, CH-.25, col, idx, r)
        a_, out, x0, z0 = V(along), V((0, sy, 0)), CL-.30-3.55, CH-.25-1.75  # the marking panel: a flat plate over the ribs, so the lettering is whole from any side
        q = [o+a_*(x0+u*3.2)+V((0, 0, z0+v*1.6))+out*.012 for u, v in ((0, .14), (1, .14), (1, .99), (0, .99))]; b.face(q, col, .1, "cargo", [((x0+u*3.2)/8, v*.6) for u, v in ((0, .14), (1, .14), (1, .99), (0, .99))], [(0, .14), (1, .14), (1, .99), (0, .99)], idx)
        b.box(o+a_*(x0+1.6)+V((0, 0, z0+.565*1.6))+out*.0, (3.2, .02, .85*1.6), col, .5)
    for sx in (-1, 1):
        b.box(c+V((sx*(hx-.05), 0, hz-.07)), (.09, CW-.30, .12), steel, .85); b.box(c+V((sx*(hx-.05), 0, -hz+.085)), (.09, CW-.30, .17), steel, .9)
        o = c+V((sx*(hx-.03), -sx*(hy-.124), -hz+.17)); along = V((0, sx, 0)); w, h = CW-.248, CH-.30
        if sx != door: corrugated(b, o, along, (0, 0, 1), (sx, 0, 0), w, h, col, idx, r); continue
        for leaf in (0, 1):
            y0 = leaf*w/2+.012; y1 = y0+w/2-.024; q = [o+along*y0, o+along*y1, o+along*y1+V((0, 0, h)), o+along*y0+V((0, 0, h))]; uv0 = [(y0/8+idx*.13, 0), (y1/8+idx*.13, 0), (y1/8+idx*.13, h/CH), (y0/8+idx*.13, h/CH)]
            uv1 = [((t-(y0+.04))/1.06, (z-(h-.78))/.53) for t, z in ((y0, 0), (y1, 0), (y1, h), (y0, h))] if leaf else None
            b.face(q, col, .15, "cargo", uv0, uv1, idx)
            for z in (.24, .90, h-.92):  # pressed stiffeners
                b.box(o+along*((y0+y1)/2)+V((sx*.012, 0, z)), (.024, y1-y0-.06, .10), col, .5)
        b.box(o+along*(w/2)+V((sx*.004, 0, h/2)), (.008, .026, h), dark, 0)  # the seal between the leaves
        for leaf in (0, 1):
            for k, t in enumerate((.17, .40) if leaf == 0 else (.60, .83)):
                p = o+along*(w*t)+V((sx*.075, 0, 0)); b.cyl(p+V((0, 0, -.11)), p+V((0, 0, h+.09)), .021, bare, .8, n=6)
                for z in (-.09, h+.07): b.box(p+V((-sx*.012, 0, z)), (.07, .085, .075), steel, 1.)
                for z in (.45, h*.55, h-.30): b.box(p+V((-sx*.040, 0, z)), (.075, .07, .045), steel, 1.)
                d = 1 if k == 0 else -1; b.box(p+V((sx*.030, 0, 1.02+.07*k))+along*(d*.17), (.022, .36, .034), bare, .9); b.box(p+V((sx*.015, 0, 1.02+.07*k))+along*(d*.34), (.045, .05, .085), steel, 1.)
        for y in (-.028, w+.028):
            for z in (.14, .62, 1.20, 1.78, h-.12): b.cyl(o+along*y+V((sx*.028, 0, z-.075)), o+along*y+V((sx*.028, 0, z+.075)), .022, steel, 1., n=6)
        p = o+along*(w*.27)+V((sx*.020, 0, .62)); b.box(p, (.006, .24, .16), (.42, .41, .39), .5); [b.box(p+V((sx*.004, 0, .045-.03*i)), (.002, .18-.03*(i % 2), .008), dark, 0) for i in range(4)]  # the approval plate
    corrugated(b, c+V((-hx+.10, -hy+.07, hz-.028)), (1, 0, 0), (0, 1, 0), (0, 0, 1), CL-.20, CW-.14, col, idx, r, depth=.016, pitch=.56)  # roof
    b.box(c+V((0, 0, -hz+.05)), (CL-.30, CW-.12, .04), dark, 0); [b.box(c+V((x, 0, -hz+.035)), (.10, CW-.14, .07), steel, .6) for x in np.arange(-hx+.6, hx-.5, 1.1)]
def cargo_bays(b, seed=11, skip=((3, 2), (2, 2), (1, 0), (4, 3), (4, 2))):  # as on the other freighter, less the two top bays where she rides and the one her engine bell points at; the convoys carry other loads with other gaps
    r = random.Random(seed); idx = 0; last = None
    for i in range(5):
        for j, (y, z) in enumerate(((-5.4, 0), (5.4, 0), (0, 5.4), (0, -5.4))):
            x = -22+i*10
            if (i, j) in skip: continue
            main = r.choice(PAINTS)
            for dy in (-1, 1):
                for dz in (-1, 1):
                    col = main if r.random() < .55 else r.choice(PAINTS); fade = .85+.3*r.random(); col = tuple(v*fade for v in col)
                    container(b, (x+r.uniform(-.025, .025), y+dy*(CW+CG)/2, z+dz*(CH+CG)/2), col, idx, -1 if r.random() < .62 else 1, r); idx += 1
            n = V((0, (y > 0)-(y < 0), (z > 0)-(z < 0))); s = V((0, abs(n.z), abs(n.y))); inner = 5.4-((CW if n.y else CH)+CG/2)  # bearers: from the keel chords out to the block
            for bx in (x-3.3, x+3.3):
                for k in (-1.85, 1.85):
                    lo, hi = n*2.12+s*k*1.05, n*(inner-.06)+s*k; b.cyl(V((bx, 0, 0))+lo, V((bx, 0, 0))+hi, .10, (.16, .16, .165), .5, n=8); b.box(V((bx, 0, 0))+hi+n*.02, (.26, .26 if n.y == 0 else .08, .08 if n.y == 0 else .26), (.20, .19, .18), 1.)
                b.box(V((bx, 0, 0))+n*(inner-.09), (.22, 4.3 if n.y == 0 else .10, .10 if n.y == 0 else 4.3), (.16, .16, .165), .6)
            for bx in (x-2.2, x+2.6):  # lashing band over the block of four
                bw, bh = (CW*2+CG)/2+.012, (CH*2+CG)/2+.012; band = (.045, .043, .04); cz = V((bx, y, z))
                for s_ in (-1, 1): b.box(cz+V((0, 0, s_*bh)), (.09, 2*bw, .012), band, .2, "rubber"); b.box(cz+V((0, s_*bw, 0)), (.09, .012, 2*bh), band, .2, "rubber")
                p = cz+V((0, .7, bh+.03)) if n.y == 0 else cz+V((0, n.y*(bw+.03), .7)); b.box(p, (.14, .30, .06) if n.y == 0 else (.14, .06, .30), (.20, .19, .18), 1.)
    print("LOG containers", idx)
def cradle(b):  # sea fastening: a grillage twist-locked to the keel, two saddles under the lower longerons, lashings, arm rests, fenders, lamps and the umbilical
    yel = (.34, .225, .05); steel = (.20, .19, .18); dk = (.022, .022, .024); red = (.30, .05, .025); web = (.30, .13, .02); rub = (.016, .016, .017)
    frames = [-34+i*4.125 for i in range(10, 15)]; x0, x1 = frames[0]-.45, frames[-1]+.45; bz, bt = 2.62, 3.02
    def ibeam(a, c, h=.40, w=.24, col=yel):  # a to c at the middle of its depth
        a, c = V(a), V(c); d = c-a; X = d.normalized(); Y = V((0, 0, 1)).cross(X).normalized(); Z = X.cross(Y); M = Matrix((X, Y, Z)).transposed(); m = (a+c)/2
        b.box(m, (d.length, .03, h-.06), col, .45, rot=M); [b.box(m+Z*s*(h/2-.018), (d.length, w, .036), col, .75, rot=M) for s in (-1, 1)]
        for i in range(int(d.length/1.1)+1): p = a+X*(.12+i*1.1); [b.box(p+Y*s*(w*.24), (.02, w*.42, h-.072), col, .5, rot=M) for s in (-1, 1)]
    for s in (-1, 1):
        ibeam((x0, s*1.95, (bz+bt)/2), (x1, s*1.95, (bz+bt)/2))
        for x in frames:  # twist-lock shoes: a clamp on the chord, a stub, two castings and the handle
            b.box((x, s*2.0, 2.255), (.42, .50, .09), steel, 1.)
            [b.box((x+k*.19, s*2.0, 2.12), (.05, .52, .26), steel, 1.) for k in (-1, 1)]
            b.box((x, s*1.975, 2.39), (.30, .30, .18), dk, 1.); b.box((x, s*1.96, 2.55), (.34, .32, .14), steel, 1.); b.cyl((x, s*2.11, 2.46), (x+.02, s*2.34, 2.46), .022, yel, .9); b.box((x+.02, s*2.36, 2.46), (.05, .07, .05), red, .9)
            for k in (-1, 1):
                for q in (-1, 1): b.cyl((x+k*.15, s*2.0+q*.19, 2.29), (x+k*.15, s*2.0+q*.19, 2.34), .025, (.35, .34, .32), 1., n=6)
    for x in frames+[11.1, 18.45]: ibeam((x, -1.83, (bz+bt)/2), (x, 1.83, (bz+bt)/2), .34, .20)
    for a, c in zip(frames, frames[1:]):
        p, q = V((a, -1.85, 2.80)), V((c, 1.85, 2.80))
        if int(a*8) % 2: p.y, q.y = 1.85, -1.85
        b.cyl(p, q, .045, steel, .5)
    chord = WREN.z-.860; pad = WREN.z-.922  # her lower longerons: centres and undersides
    for sx, far in ((18.45, 1), (11.1, -1)):
        head = pad-.075
        for s in (-1, 1):
            b.box((sx, s*1.62, (bt+head)/2), (.20, .18, head-bt+.02), yel, .6); b.box((sx, s*1.62, bt+.03), (.44, .36, .06), steel, 1.)
            [b.cyl((sx+k*.17, s*1.62+q*.13, bt+.06), (sx+k*.17, s*1.62+q*.13, bt+.11), .026, (.35, .34, .32), 1., n=6) for k in (-1, 1) for q in (-1, 1)]
            for k in (-1, 1): ibeam((sx+k*1.15, s*1.95, bt+.02), (sx+k*.10, s*1.68, bt+1.75), .14, .10)
        b.cyl((sx, -1.55, bt+.12), (sx, 1.55, head-.35), .055, yel, .4); b.cyl((sx, 1.55, bt+.12), (sx, -1.55, head-.35), .055, yel, .4)
        b.box((sx, 0, head-.16), (.30, 3.46, .26), yel, .7); b.box((sx, 0, head-.015), (.34, 3.46, .03), steel, .9)
        for s in (-1, 1):
            y = s*.860
            b.box((sx, y, head+.015), (.34, .34, .03), steel, 1.); b.box((sx, y, pad-.0225), (.30, .24, .045), rub, .1, "rubber")  # the pad she sits on
            for k in (-1, 1):
                b.box((sx, y+k*.105, pad+.035), (.26, .045, .15), steel, .9); b.box((sx, y+k*.078, chord-.01), (.24, .012, .085), rub, .1, "rubber")  # cheeks
            ring = [V((sx, y+math.cos(a)*.090, chord+math.sin(a)*.090)) for a in np.linspace(0, math.pi, 11)]  # the clamp over the tube, hinged one side, pinned the other
            for p, q in zip(ring, ring[1:]): m = (p+q)/2; d = (q-p).normalized(); b.box(m, (.11, (q-p).length+.008, .026), red, .9, rot=Matrix((V((1, 0, 0)), d, V((1, 0, 0)).cross(d))).transposed())
            b.cyl((sx-.08, y+s*.11, chord-.015), (sx+.08, y+s*.11, chord-.015), .028, (.35, .34, .32), 1.); b.cyl((sx-.08, y-s*.11, chord-.015), (sx+.08, y-s*.11, chord-.015), .022, yel, .9)
            top = V((sx, s*.99, WREN.z+.87)); end = V((sx+(1.9*far if far < 0 else 0), s*2.16, bt+.05))  # lashing: webbing from the upper longeron to a deck eye, a ratchet a metre up
            b.strap(top, end, .11, web); b.strap(V((sx, s*.86, WREN.z+.985)), top, .11, web); b.strap(V((sx, s*.74, WREN.z+.87)), V((sx, s*.86, WREN.z+.985)), .11, web)
            d = (top-end).normalized(); m = end+d*1.05; X = V((1, 0, 0)); X = (X-d*X.dot(d)).normalized(); M = Matrix((X, d.cross(X), d)).transposed()
            [b.box(m+X*k*.075, (.016, .065, .30), steel, 1., rot=M) for k in (-1, 1)]; b.cyl(m-X*.09, m+X*.09, .032, (.35, .34, .32), 1.); b.strap(m+d*.02, m+d.cross(X)*(-s)*.02+d*.30, .10, red, X, .03, "cargo"); b.strap(end+d*.02, end+d*.22, .16, web, t=.03)
            ring = [end+V((0, 0, -.02))+V((math.cos(a)*.09, 0, math.sin(a)*.09)) for a in np.linspace(0, math.pi, 7)]; b.tube(ring, .018, steel, 1., "cargo", 6); b.box((end.x, end.y, bt+.012), (.24, .16, .025), steel, 1.)
    dz = WREN.z-7.3
    for y, zz, half, over in ((.645, 4.397+dz, .128, .385), (-.52, 4.084+dz, .11, .47)):  # arm rests: each forearm lies in a padded fork and is strapped down
        x = 20.60; s = 1 if y > 0 else -1; b.box((x, y, (bt+zz-.145)/2), (.12, .12, zz-.145-bt), yel, .6); b.box((x, y, bt+.02), (.34, .34, .04), steel, 1.); b.cyl((x, y, bt+.55), (x, s*1.85, bt+.05), .035, yel, .4)
        b.box((x, y, zz-.11), (.20, 2*half+.05, .07), steel, .9); b.box((x, y, zz-.0375), (.18, .19, .075), rub, .1, "rubber")
        for k in (-1, 1): b.box((x, y+k*(half+.017), zz+.03), (.16, .022, .26), steel, .9); b.box((x, y+k*half, zz+.04), (.14, .012, .16), rub, .1, "rubber"); b.strap((x, y+k*half, zz+.15), (x, y+k*half, zz+over), .08, web)
        b.strap((x, y-half-.007, zz+over), (x, y+half+.007, zz+over), .08, web)
    for s, w in ((-1, 1.638), (1, 1.826)):  # fender posts either side of her cabin, each as far out as her side there: hand rails one side, plain plating the other
        x = 20.0; py = w+.25; b.box((x, s*py, (bt+7.9+dz)/2), (.16, .16, 7.9+dz-bt), yel, .6); b.box((x, s*py, bt+.03), (.40, .30, .06), steel, 1.); b.cyl((x+1.3, s*1.95, bt), (x+.07, s*py, 5.6), .06, yel, .4); b.cyl((x-1.3, s*1.95, bt), (x-.07, s*py, 5.6), .06, yel, .4)
        b.cyl((x, s*w, 6.25+dz), (x, s*w, 7.85+dz), .11, rub, .2, "rubber", 14); [b.cyl((x, s*w, k+dz), (x, s*w, k+dz+.05), .106, (.35, .34, .32), .8, n=14) for k in (6.27, 7.78)]
        for k in (6.29+dz, 7.80+dz): b.box((x, s*(w+py)/2, k), (.09, py-w, .05), steel, .9)
        for i in range(5): b.box((x, s*py, bt+.5+i*.32), (.17, .17, .12), dk, .5)
    for x, sx in ((frames[0]-.25, 1), (frames[-1]+.25, -1)):  # work lamps at the four corners, looking in
        for s in (-1, 1):
            top = V((x, s*2.05, 5.5)); b.cyl((x, s*2.05, bt), top, .06, steel, .5); b.box((x, s*2.05, bt+.04), (.26, .26, .08), steel, 1.)
            d = (WREN+V((0, 0, -1.2))-top).normalized(); q = d.to_track_quat("Z", "Y"); p = top+d*.10+V((0, 0, .08))
            b.cyl(p-d*.16, p+d*.07, .15, dk, .7, n=12); b.cyl(p+d*.07, p+d*.085, .12, (1, 1, 1), 0, "lamp", 12)
            for k in range(12): a = k*math.tau/12; a2 = (k+1)*math.tau/12; b.cyl(p+d*.12+q @ V((math.cos(a)*.16, math.sin(a)*.16, 0)), p+d*.12+q @ V((math.cos(a2)*.16, math.sin(a2)*.16, 0)), .012, yel, .8, n=5, cap=False)
    pc = V((20.9, 1.35, 5.724+dz)); b.box(pc+V((0, 0, -.06)), (.42, .30, .12), steel, 1.); b.box(pc+V((0, 0, -.135)), (.30, .22, .035), dk, .5)  # the umbilical: a plate under her cabin, power, water and data from a post
    post = V((22.5, 1.95, 4.35)); b.box((22.5, 1.95, (bt+4.3)/2), (.14, .14, 4.3-bt), yel, .6); b.box(post, (.34, .30, .42), (.30, .29, .27), .6); b.box(post+V((0, .152, .05)), (.24, .006, .16), dk, 0); b.box(post+V((0, .157, -.10)), (.05, .012, .05), red, .5)
    for dx, rr, low, col in ((-.11, .055, 4.05, rub), (.02, .032, 3.75, (.30, .13, .02)), (.12, .024, 4.3, (.04, .05, .07))):
        a = post+V((-.17, dx*.6, -.08+dx*.4)); e = pc+V((dx, 0, -.17)); ctrl1 = a+V((-.75, -.1, low-a.z)); ctrl2 = e+V((0, .1, low-e.z-.1))
        b.tube([a.lerp(ctrl1, t).lerp(ctrl1.lerp(ctrl2, t), t).lerp(ctrl1.lerp(ctrl2, t).lerp(ctrl2.lerp(e, t), t), t) for t in np.linspace(0, 1, 28)], rr, col, .2)
        for p, d in ((a, V((1, 0, 0))), (e, V((0, 0, 1)))): b.cyl(p-d*.02, p+d*.10, rr*1.55, (.35, .34, .32), 1., n=10)
@plain
def VoyageCargo(): b = Cargo(); cargo_bays(b); cradle(b); return b.done("SM_VoyageCargo")
@plain
def HaulCargo(): b = Cargo(); cargo_bays(b, 5, ((1, 0),)); return b.done("SM_HaulCargo")
@plain
def HaulCargo2(): b = Cargo(); cargo_bays(b, 23, ((0, 3), (2, 1), (4, 2), (3, 0))); return b.done("SM_HaulCargo2")
@model
def VoyageHull(b): hauler(b, False)
@model
def Prospector(b):  # one family, one arm, everything they own strapped on. Twenty-five metres from the bell to the claw: a pressure cabin with a ring of windows in its nose, a frame behind it that carries the tanks, the stores and the engine. Nose along +X; the bell ends at -10.4, where the film puts the flame
    X, Y, Z = V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1)); R = random.Random(7)
    def rod(a, c, r=.045, mat="steel", n=8): b.cyl(a, c, r, mat, n=n, cap=False)
    def plate(c, ex, ey, size, mat, bev=0.): ex, ey = V(ex).normalized(), V(ey).normalized(); ez = ex.cross(ey).normalized(); ey = ez.cross(ex); b.box(c, size, mat, bev, Matrix((ex, ey, ez)).transposed().to_quaternion())
    def strapped(c, d, mat, n=2):  # a box lashed down: webbing over it, a ratchet on each strap
        c = V(c); b.box(c, d, mat, .05)
        for i in range(n): x = c.x-d[0]/2+d[0]*(i+.5)/n; b.box((x, c.y, c.z), (.07, d[1]+.03, d[2]+.03), "strap", .0); b.box((x, c.y+d[1]/2+.03, c.z+d[2]*.2), (.10, .05, .14), "steel", .01)
    # ---- the cabin: a drum of welded plate, stiffened outside, painted white once
    b.cyl((3, 0, 0), (9, 0, 0), 2.1, "white", n=48)
    for x in (3.04, 4.55, 6.05, 7.55, 8.96): b.cyl((x-.04, 0, 0), (x+.04, 0, 0), 2.135, "worn", n=48, cap=False)  # ring frames
    b.cyl((6.42, 0, 0), (7.18, 0, 0), 2.112, "orange", n=48, cap=False)  # the family's band
    for i in range(12): a = i*math.tau/12+.26; rod((3.08, math.cos(a)*2.125, math.sin(a)*2.125), (8.92, math.cos(a)*2.125, math.sin(a)*2.125), .022, "worn", 6)  # stringers
    for s in (-1, 1):
        for x in (4.0, 5.3, 8.2):  # ports: a thick pane in a bolted ring
            if s < 0 and x == 5.3: continue
            b.cyl((x, s*2.06, .45), (x, s*2.13, .45), .34, "steel", n=20); b.cyl((x, s*2.125, .45), (x, s*2.14, .45), .26, "glass", n=20); [b.cyl((x+math.cos(k*math.tau/10)*.30, s*2.12, .45+math.sin(k*math.tau/10)*.30), (x+math.cos(k*math.tau/10)*.30, s*2.15, .45+math.sin(k*math.tau/10)*.30), .018, "bare", n=6) for k in range(10)]
        rod((3.4, s*1.52, 1.52), (8.6, s*1.52, 1.52), .022, "bare"); [rod((x, s*1.52, 1.52), (x, s*1.47, 1.47), .018, "bare", 6) for x in (3.4, 4.7, 6.0, 7.3, 8.6)]  # a rail to go hand over hand along
        b.lamp((9.6, s*1.7, -1.0), (1, 0, 0))
    b.box((5.3, -2.10, .1), (1.05, .10, 1.55), "grey", .04); b.box((5.3, -2.16, .1), (.85, .03, 1.35), "white", .03); b.cyl((5.3, -2.17, .55), (5.3, -2.20, .55), .15, "glass", n=14); rod((4.92, -2.22, -.25), (4.92, -2.22, .35), .02, "bare", 6); [rod((4.92, -2.17, z), (4.92, -2.22, z), .016, "bare", 6) for z in (-.25, .35)]; [b.box((5.84, -2.15, z), (.10, .08, .16), "steel", .01) for z in (-.45, .65)]; b.box((5.3, -2.13, 1.0), (.5, .04, .12), "hazard", 0)  # the lock: a door, its port, a bar to pull on, two hinges
    # ---- the nose: a cone of plate with five panes round the top, where they sit to fly her, and a docking ring on the end
    b.cyl((9, 0, 0), (10.9, 0, 0), 2.1, "white", r2=1.12, n=48); b.cyl((8.98, 0, 0), (9.06, 0, 0), 2.13, "worn", n=48, cap=False); b.cyl((10.9, 0, 0), (11.0, 0, 0), .86, "steel", n=28); b.cyl((11.0, 0, 0), (11.02, 0, 0), .62, "dark", n=24); [b.box((10.97, math.cos(k*math.tau/3)*.74, math.sin(k*math.tau/3)*.74), (.10, .16, .16), "bare", .02) for k in range(3)]
    sl = math.atan2(2.1-1.12, 1.9)
    for k in range(5):
        a = math.pi/2+(k-2)*.50; rad = V((0, math.cos(a), math.sin(a))); tan_ = V((0, -math.sin(a), math.cos(a))); gen = (X*math.cos(sl)-rad*math.sin(sl)).normalized(); c = V((9.95, 0, 0))+rad*(1.61+.035); plate(c, gen, tan_, (1.38, .70, .05), "steel", .02); plate(c+gen.cross(tan_)*-.012, gen, tan_, (1.22, .56, .05), "glass", .0)
    rod((10.2, 0, 1.52), (10.9, 0, 2.5), .018, "bare", 6); rod((10.1, .5, 1.5), (10.7, .9, 2.9), .014, "bare", 6)  # whips
    # ---- the frame: four longerons and their bracing, with the machinery inside it and the stores outside
    h = 1.22; xs = [3.0-i*1.5 for i in range(7)]
    for sy in (-1, 1):
        for sz in (-1, 1): rod((3.0, sy*h, sz*h), (-6.0, sy*h, sz*h), .07, "worn", 10)
    for i, x in enumerate(xs):
        for sy in (-1, 1): rod((x, sy*h, -h), (x, sy*h, h), .05, "worn"); rod((x, -h, sy*h), (x, h, sy*h), .05, "worn")
        if i < 6:
            f = 1 if i % 2 else -1; [rod((x, sy*h, f*h), (x-1.5, sy*h, -f*h), .032, "steel", 6) for sy in (-1, 1)]; [rod((x, f*h, sz*h), (x-1.5, -f*h, sz*h), .032, "steel", 6) for sz in (-1, 1)]
    for sy in (-1, 1): [rod((3.0, sy*h, sz*h), (3.0, sy*1.75, sz*1.1), .06, "steel") for sz in (-1, 1)]  # the frame's feet on the cabin's end
    b.box((-.2, 0, 0), (5.6, 1.7, 1.7), "grey", .06); [b.panels((-.2, 0, 0), (5.6, 1.7, 1.7), f_, 4, 1) for f_ in ("z+", "y+", "y-")]; b.cyl((-3.0, 0, 0), (-6.0, 0, 0), .95, "worn", n=24); [b.cyl((x, 0, 0), (x-.06, 0, 0), 1.0, "steel", n=24, cap=False) for x in (-3.3, -4.6, -5.9)]  # the plant and the thrust tube
    b.ball((-4.3, .0, 1.02), .62, "white"); b.ball((-4.3, .0, -1.02), .62, "white"); [rod((-4.3, s*.5, z*.62), (-4.3, s*h, z*h), .03, "steel", 6) for s in (-1, 1) for z in (-1, 1)]; b.pipe([(-3.6, .3, .9), (-3.2, .7, .5), (-3.2, .9, -.2), (-4.4, .96, -.3)], .035, "bare", False); b.pipe([(-1.2, -.86, .6), (-2.6, -.9, .7), (-3.4, -.8, .2), (-5.2, -.96, .1)], .03, "bare", False)
    for s in (-1, 1):  # the tanks, in their blankets, hung on the frame by straps and struts
        b.tank((-4.6, s*2.55, 0), (.4, s*2.55, 0), 1.18, "foil", 2)
        for x in (-3.6, -.6): [b.cyl((x-.05, s*2.55, 0), (x+.05, s*2.55, 0), 1.2, "steel", n=28, cap=False)]; rod((x, s*h, h), (x, s*2.2, 1.13), .04); rod((x, s*h, -h), (x, s*2.2, -1.13), .04); rod((x, s*h, h), (x-1.0, s*1.75, .96), .028, "steel", 6)
        b.pipe([(.4, s*2.55, .0), (.9, s*2.3, .0), (1.2, s*1.4, .3), (1.2, s*.86, .3)], .04, "bare", False)
        for x, z in ((-5.75, 1), (-5.75, -1)):  # a cluster of four small jets at each corner aft
            c = V((x, s*(h+.14), z*(h+.14))); b.box(c, (.34, .26, .26), "bare", .03); [b.cyl(c+V(d)*.13, c+V(d)*.36, .045, "steel", r2=.10, n=10) for d in ((1, 0, 0), (-1, 0, 0), (0, s, 0), (0, 0, z))]
    # the stores: what a family carries, lashed where there was room
    strapped((2.0, 1.75, -.55), (1.7, .95, 1.1), "orange"); strapped((1.9, 1.72, .62), (1.3, .85, .9), "tankpaint", 1); strapped((2.1, -1.74, -.50), (1.5, .9, 1.2), "hazard"); strapped((.3, 0, -1.72), (2.2, 1.5, .9), "orange", 3); strapped((-1.9, .2, -1.66), (1.4, 1.2, .75), "worn"); strapped((1.9, -1.70, .75), (1.1, .8, .7), "grey", 1)
    for i in range(4): x = -2.75+i*.44; b.cyl((x, -.55, -1.35), (x, -.55, -2.35), .19, "yellow" if i != 2 else "red_", n=14); b.cyl((x, -.55, -2.35), (x, -.55, -2.43), .07, "steel", n=8)  # drums
    b.box((-2.1, -.55, -1.9), (1.9, .46, .06), "strap", 0); b.box((-2.1, -.55, -1.55), (1.9, .46, .06), "strap", 0)
    b.ball((.2, .2, 1.75), .78, "grey", (1.5, 1.1, .55)); [b.box((.2+k*.7, .2, 1.76), (.06, 1.76, .92), "strap", 0) for k in (-1, 0, 1)]; [rod((-1.2, sy*.5, 1.62), (1.6, sy*.5, 1.62), .02, "strap", 6) for sy in (-1, 1)]  # a net of soft bags on the roof
    for k in range(3): rod((-2.9, .6+k*.16, 1.30), (-.9, .6+k*.16, 1.30), .028, "bare", 6)  # spare pipe
    # ---- what loses her heat: two panels of tube and fin under the frame, hinged out
    for s in (-1, 1):
        ex = X; ey = (Y*s*.82-Z*.57).normalized(); o = V((-1.6, s*h, -h)); c = o+ey*1.25; plate(c, ex, ey, (3.6, 2.3, .03), "radiator"); [plate(c+ex*(-1.7+k*.2), ex, ey, (.035, 2.3, .06), "bare") for k in range(18)]; [plate(c+ey*t, ex, ey, (3.66, .07, .08), "worn") for t in (-1.15, 1.15)]; [rod(o+ex*t, o+ex*t+ey*.12, .05, "steel") for t in (-1.2, 1.2)]; b.pipe([o+ex*1.7+ey*.1, o+ex*2.0-Z*.05, V((.6, s*.86, -.5))], .03, "bare", False)
    # ---- power: a mast and two wings of cells
    rod((-1.0, 0, h), (-1.0, 0, 3.55), .07, "worn", 10); rod((-1.0, -2.9, 3.55), (-1.0, 2.9, 3.55), .05, "steel"); b.box((-1.0, 0, 3.55), (.3, .3, .3), "steel", .04)
    for s in (-1, 1): c = V((-1.0, s*1.75, 3.62)); b.box(c, (4.3, 2.3, .035), "solar", 0); [b.box(c+V((t*2.15, 0, 0)), (.05, 2.34, .07), "bare", 0) for t in (-1, 1)]; [b.box(c+V((0, t*1.15, 0)), (4.34, .05, .07), "bare", 0) for t in (-1, 1)]; [b.box(c+V((t, 0, .02)), (.02, 2.3, .012), "bare", 0) for t in (-1.08, 0, 1.08)]
    dish(b, V((2.1, 0, 2.62)), V((.5, .25, 1)), .62, "white"); rod((2.1, 0, 1.2), (2.1, 0, 2.5), .04); b.box((2.1, 0, 2.5), (.2, .2, .16), "steel", .03)
    rod((5.4, -.5, 2.08), (5.4, -.5, 2.42), .03); rod((5.4, .5, 2.08), (5.4, .5, 2.42), .03); rod((5.4, -.7, 2.42), (5.4, .7, 2.42), .035); [b.lamp((5.5, y_, 2.42), (1, 0, -.25)) for y_ in (-.5, .5)]  # work lamps on a bar
    # ---- the arm: shoulder under the chin, two booms, a wrist, a claw that has cut a lot of rock
    sh = V((8.3, -1.25, -1.62)); el = V((10.9, -2.3, -3.0)); wr = V((13.6, -2.0, -2.62)); b.cyl(sh+Z*.25, sh-Z*.12, .34, "steel", n=20); b.cyl(sh-Y*.3-Z*.12, sh+Y*.3-Z*.12, .24, "worn", n=16); b.cyl(sh-Z*.12, el, .15, "white", r2=.13, n=14); d = (el-sh).normalized(); [b.cyl(sh.lerp(el, t)-d*.05, sh.lerp(el, t)+d*.05, .165, "steel", n=14, cap=False) for t in (.12, .5, .88)]
    b.cyl(el-Y*.26, el+Y*.26, .22, "worn", n=16); b.cyl(el, wr, .12, "white", r2=.10, n=14); b.cyl(wr-Y*.2, wr+Y*.2, .17, "worn", n=14); b.cyl(wr, wr+X*.45, .15, "steel", n=14); b.pipe([sh+V((.2, -.25, -.2)), sh.lerp(el, .3)+V((0, -.2, -.12)), sh.lerp(el, .8)+V((0, -.2, -.12)), el+V((.1, -.3, .1)), el.lerp(wr, .5)+V((0, -.16, -.1)), wr+V((-.1, -.2, 0))], .028, "dark", False)
    for k in range(3): a = k*math.tau/3+.5; r_ = V((0, math.cos(a), math.sin(a))); p0 = wr+X*.45+r_*.12; p1 = p0+X*.42+r_*.30; p2 = p1+X*.42-r_*.16; b.cyl(p0, p1, .055, "yellow", n=8); b.cyl(p1, p2, .05, "yellow", r2=.03, n=8); b.ball(p1, .07, "steel")
    b.box(wr+X*.2+Z*.2, (.26, .18, .12), "hazard", .02)
    engines(b, -6, 1, 0)
@model
def Buoy(b):  # one light on the road out
    b.cyl((0, 0, -3.2), (0, 0, 3.4), .32, "white", n=16); b.box((0, 0, 0), (1.5, 1.5, 1.3), "grey", .08); b.panels((0, 0, 0), (1.5, 1.5, 1.3), "z+", 2, 2); [b.box((s*3.1, 0, 0), (4.2, 1.7, .06), "solar", 0) or b.cyl((s*.7, 0, 0), (s*1.2, 0, 0), .06, "steel", n=8) for s in (-1, 1)]; b.cyl((0, 0, 3.4), (0, 0, 3.7), .5, "steel", n=20); ball(b, (0, 0, 4.05), .42, "lamp", n=20); b.cyl((0, 0, 3.7), (0, 0, 4.6), .03, "steel", n=6); dish(b, V((0, .9, -2.4)), V((.2, 1, -.2)), .8, "white"); b.cyl((0, .2, -2.4), (0, .9, -2.4), .06, "steel", n=8); b.box((0, 0, -3.5), (.9, .9, .6), "orange", .06)
@model
def Relay(b):  # the station that lets the far field hear Ceres
    for x, y in ((-2, -2), (2, -2), (2, 2), (-2, 2)): b.cyl((x, y, -22), (x, y, 22), .16, "white", n=8)
    for i in range(12):
        z = -22+i*4
        for (x, y), (X_, Y_) in zip(((-2, -2), (2, -2), (2, 2), (-2, 2)), ((2, -2), (2, 2), (-2, 2), (-2, -2))):
            b.cyl((x, y, z), (X_, Y_, z), .09, "white", n=6)
            if i < 11: b.cyl((x, y, z), (X_, Y_, z+4), .06, "steel", n=6)
    b.tank((0, 0, -30), (0, 0, -24), 4.2, "white", 3); b.box((0, 0, -21), (6, 6, 2.4), "grey", .2); [b.box((math.cos(a)*4.25, math.sin(a)*4.25, -27), (.3, .3, .5), "lamp", 0) for a in [i*math.tau/12 for i in range(12)]]
    for z, d, r in ((10, V((1, .25, .2)), 7.5), (-4, V((-.7, .7, .1)), 5.2), (22, V((.1, -.4, 1)), 6)): d.normalize(); b.cyl((0, 0, z), V((0, 0, z))+d*4.2, .4, "steel", n=12); dish(b, V((0, 0, z))+d*4.2, d, r, "white")
    for s in (-1, 1): b.box((0, s*11, -14), (4.6, 16, .1), "solar", 0); b.box((s*7.5, 0, -14), (9, 3.6, .1), "radiator", 0); b.lamp((s*2.2, 0, 21), (s, 0, 0))
@model
def Berth(b):  # open cradle where big hulls are mended and sails are stretched
    for x in range(-48, 49, 16):
        for s in (-1, 1): b.cyl((x, s*12, -11), (x, s*12, 11), .3, "grey", n=10); b.cyl((x, s*12, -11), (x, s*5, -13), .2, "grey", n=8)
        b.cyl((x, -5, -13), (x, 5, -13), .3, "grey", n=10); x % 32 == 0 and [b.lamp((x, s*11.6, 11), (0, -s, -.5)) for s in (-1, 1)]
    for s in (-1, 1):
        for z in (-11, 0, 11): b.cyl((-48, s*12, z), (48, s*12, z), .22, "grey", n=8)
        for x in range(-48, 48, 16): b.cyl((x, s*12, -11), (x+16, s*12, 0), .1, "steel", n=6); b.cyl((x+16, s*12, 0), (x, s*12, 11), .1, "steel", n=6)
        b.box((20*s, s*13.6, 4), (9, 2.6, 3), "white", .15); b.panels((20*s, s*13.6, 4), (9, 2.6, 3), "z+", 4, 1); b.box((-30*s, s*13.2, -6), (6, 2, 2.4), "orange", .12)
        # Walkable side galleries, triangular cross sections with paired diagonals.
        y = s*13.5
        b.box((0,y,-1.4),(96,3,.38),"dark",.06)
        for z in (-1.2,.1,10.8):
            b.cyl((-48,s*14.8,z),(48,s*14.8,z),.14,"steel",n=12)
        for i in range(24):
            x = -48 + i*4
            b.box((x+2,y,-1.16),(3.94,2.75,.1),"grey",.025)
            b.cyl((x,s*14.8,-1.2),(x,s*14.8,.1),.075,"yellow",n=10)
            for z in (-11,11):
                b.cyl((x,s*12,z),(x+2,s*14.8,10.8 if z>0 else -1.2),.14,"steel",n=10)
                b.cyl((x+2,s*14.8,10.8 if z>0 else -1.2),(x+4,s*12,z),.14,"steel",n=10)
            if not i%2: b.box((x+2,s*12,-.7),(1.2,.35,.23),"lamp",.035)
        for x,z,length in ((20*s,4,9),(-30*s,-6,6)):
            for edge in (-1,1):
                a=x+edge*(length/2-.35)
                b.box((a,y,z),( .32,3,3.24),"steel",.04)
                b.cyl((a,y,z),(a,y,-1.4),.24,"grey",n=16)
                b.cyl((a,s*12,z),(a,s*12,0),.21,"steel",n=12)
            for j in range(6):
                b.box((x-1.5+j*.6,s*15,z),(.49,.13,1.3),"dark",.035)
            b.cyl((x,s*12,z),(x,s*10.9,z),1.2,"steel",n=40)
            b.cyl((x,s*10.9,z),(x,s*10.8,z),.92,"dark",n=40)
            for j in range(12):
                a=math.tau*j/12
                b.box((x+1.07*math.cos(a),s*10.84,z+1.07*math.sin(a)),(.13,.19,.13),"yellow",.01)
    b.pipe([(-40, 12.6, -9), (0, 12.6, -9), (34, 12.6, -4)], .28, "steel")
@model
def Outyard(b):  # somebody else's yard, seen from a long way off
    b.box((0, 0, 0), (110, 64, 1.2), "grey", .1); b.panels((0, 0, 0), (110, 64, 1.2), "z+", 11, 6)
    for x in range(-50, 51, 20): b.cyl((x, -30, -1), (x, 30, -7), .35, "steel", n=6); b.cyl((x, 30, -1), (x, -30, -7), .35, "steel", n=6)
    b.cyl((-55, 0, -7), (55, 0, -7), .5, "steel", n=8); b.cyl((-72, 0, 0), (-72, 0, 1), 15, "dark", n=40); [b.box((-72+math.cos(a)*14.6, math.sin(a)*14.6, 1.1), (.9, .9, .4), "lamp", 0) for a in [i*math.tau/12 for i in range(12)]]
    for i in range(3): b.tank((-30+i*13, 21, 6), (-20+i*13, 21, 6), 4.6, "white" if i % 2 else "foil", 2)
    for x, y, w, d, h, m in ((20, 14, 15, 12, 9, "white"), (38, 16, 12, 15, 13, "grey"), (24, -10, 20, 9, 7, "orange"), (-8, -8, 12, 12, 10, "grey"), (44, -14, 10, 14, 6, "white"), (-36, -14, 9, 9, 14, "white")): b.box((x, y, h/2), (w, d, h), m, .3); b.panels((x, y, h/2), (w, d, h), "z+", 4, 3); b.box((x, y-d/2-.05, h*.6), (w*.7, .1, .7), "lamp", 0); b.cyl((x, y, h), (x, y, h+4), .2, "steel", n=6)
    b.pipe([(-8, -2, 3), (-8, 8, 3), (12, 8, 3), (12, 14, 3)], .6, "steel"); b.pipe([(30, -10, 3), (38, -10, 3), (38, 8, 3)], .6, "steel")
    for s_ in (-1, 1): b.cyl((8, s_*32, 0), (8, s_*46, 4), .5, "steel", n=8); b.box((8, s_*62, 4), (44, 30, .3), "solar", 0); b.cyl((8, s_*47, 4), (8, s_*77, 4), .35, "steel", n=6)
    for x, y in ((-52, -29), (52, -29), (52, 29), (-52, 29)): b.cyl((x, y, 0), (x, y, 13), .3, "steel", n=8); b.box((x, y, 13.3), (2.2, 2.2, .7), "lamp", 0)
    b.cyl((-20, -26, 0), (-20, -26, 30), .5, "white", n=8); b.cyl((-32, -26, 27), (8, -26, 27), .45, "orange", n=6); b.cyl((-20, -26, 30), (6, -26, 27), .08, "steel", n=5)
@model
def Mast(b):  # floodlight at the rim of the deck
    b.cyl((0, 0, -1.2), (0, 0, .5), .34, "grey", n=20); b.cyl((0, 0, .5), (0, 0, 9.4), .13, "steel", r2=.09, n=14); b.box((0, 0, 9.5), (.35, 2.6, .22), "grey", .04); b.box((.3, 0, 1.3), (.34, .5, .8), "orange", .04)
    for y in (-.95, -.32, .32, .95): b.box((.28, y, 9.35), (.42, .5, .36), "white", .05); b.box((.51, y, 9.30), (.05, .42, .28), "lamp", 0)
    for z in range(1, 9): b.cyl((-.14, -.18, z*1.0), (-.14, .18, z*1.0), .022, "steel", n=6)
    b.pipe([(.16, .1, .6), (.16, .1, 5), (.13, .1, 9.2)], .025, "dark")
@model
def Rail6(b):  # ten metres of edge rail with a painted kerb and a cable tray
    b.box((0, 0, .08), (9.9, .22, .16), "yellow", .02)
    for x in (-4.6, -2.3, 0, 2.3, 4.6): b.cyl((x, 0, 0), (x, 0, 1.15), .035, "steel", n=8)
    for z in (.6, 1.12): b.cyl((-4.75, 0, z), (4.75, 0, z), .03, "steel", n=8)
    b.box((0, .42, .10), (9.9, .30, .08), "grey", .01); [b.pipe([(-4.9, .32+i*.07, .17), (0, .33+i*.07+.02*(i % 2), .17), (4.9, .32+i*.07, .17)], .026, "dark" if i % 3 else "orange") for i in range(4)]; b.box((3.4, .45, .38), (.7, .5, .55), "white", .04); b.box((-2.2, -.13, .55), (.5, .05, .34), "orange", .01)
@model
def Cradle(b):  # what holds the ship: four posts that close on the basket latches, and the arm that feeds her. Origin on the pad, ship's nose along X
    for x in (-2.6, 2.7):
        for s in (-1, 1):
            b.box((x, s*2.35, .09), (1.1, .9, .18), "steel", .02); [b.cyl((x+i*.42, s*2.35+j*.32, .18), (x+i*.42, s*2.35+j*.32, .25), .05, "dark", n=8) for i in (-1, 1) for j in (-1, 1)]; b.cyl((x, s*2.35, .18), (x, s*1.72, 2.30), .13, "white", r2=.10, n=16); b.cyl((x, s*2.18, .75), (x, s*1.90, 1.70), .17, "steel", n=16); b.cyl((x+(.95 if x < 0 else -.95), s*2.35, .15), (x, s*1.82, 1.95), .055, "steel", n=10)
            b.box((x, s*1.62, 2.44), (.50, .44, .34), "orange", .05); [b.box((x+k*.20, s*1.32, 2.48), (.09, .34, .26), "steel", .02) for k in (-1, 1)]; b.cyl((x-.27, s*1.24, 2.50), (x+.27, s*1.24, 2.50), .035, "steel", n=10); b.box((x, s*1.62, 2.64), (.12, .12, .07), "lamp", 0); b.pipe([(x+.12, s*2.42, .25), (x+.13, s*2.0, 1.3), (x+.12, s*1.74, 2.25)], .03, "dark")
    b.box((3.9, -4.1, .12), (1.3, 1.3, .24), "steel", .03); b.cyl((3.9, -4.1, .2), (3.9, -4.1, 4.3), .20, "white", r2=.16, n=18); b.box((3.9, -4.1, 1.2), (.62, .5, .9), "orange", .04); b.box((3.9, -2.75, 4.35), (.26, 2.9, .30), "white", .03); b.box((3.9, -1.42, 4.30), (.44, .34, .46), "steel", .03)
    for i, m in enumerate(("dark", "orange", "steel")): b.pipe([(3.72+i*.18, -3.9, .5), (3.70+i*.19, -3.82, 3.9), (3.74+i*.17, -3.1, 4.05-i*.06), (3.76+i*.15, -2.2, 3.78-i*.08), (3.78+i*.12, -1.40, 4.12)], .045, m)
@model
def Link(b):  # truss and gangway between the pad and the deck, in the pad's own frame
    for y in (-5.2, 5.2):
        for z in (-.55, -2.3): b.cyl((9.5, y, z), (18.2, y, z), .15, "grey", n=12)
        for i in range(4): x = 9.7+i*2.1; b.cyl((x, y, -2.3), (x+2.1, y, -.55), .08, "grey", n=8); b.cyl((x, y, -.55), (x, y, -2.3), .08, "grey", n=8)
    for i in range(5): x = 9.7+i*2.1; b.cyl((x, -5.2, -2.3), (x, 5.2, -2.3), .09, "grey", n=8); i < 4 and b.cyl((x, -5.2, -2.3), (x+2.1, 5.2, -2.3), .06, "grey", n=8)
    b.box((15.5, 0, .02), (2.4, 5.0, .10), "steel", .02); [b.box((15.5, s*2.45, .10), (2.4, .12, .10), "yellow", .01) for s in (-1, 1)]
    for y, m, r in ((-3.4, "dark", .10), (-3.75, "orange", .07), (-4.05, "steel", .09), (3.6, "foil", .16)): b.pipe([(12.5, y, -.4), (15.4, y, -.75), (18, y, -.4)], r, m)
@model
def Stores(b):  # what collects beside any airlock
    r = random.Random(3)
    for i, (x, y, z, m) in enumerate(((-3.2, 0, 0, "white"), (-.6, .3, 0, "orange"), (2.1, -.2, 0, "grey"), (-2.6, .2, 1.32, "grey"), (4.6, .4, 0, "white"))): b.box((x, y, z+.65), (2.4, 1.6, 1.26), m, .05); b.panels((x, y, z+.65), (2.4, 1.6, 1.26), "z+", 2, 1); [b.box((x+s*.8, y-.82, z+.65), (.12, .05, 1.1), "steel", .01) for s in (-1, 1)]
    for i in range(6): x, y = -3.6+i*.62+r.uniform(-.05, .05), -2.2+r.uniform(-.12, .12); b.cyl((x, y, .02), (x, y, 1.25), .24, ("white", "foil", "orange")[i % 3], n=20); b.cyl((x, y, 1.25), (x, y, 1.40), .08, "steel", n=10)
    b.pipe([(1.0, -2.4, .06), (1.9, -1.8, .06), (2.6, -2.5, .06), (1.8, -3.0, .06), (1.1, -2.3, .06), (.2, -2.0, .06)], .05, "dark"); b.box((3.9, -2.3, .5), (1.5, 1.0, .9), "grey", .05); b.box((3.9, -2.83, .6), (1.0, .04, .4), "dark", 0); b.cyl((4.4, -2.1, .95), (4.4, -2.1, 2.3), .03, "steel", n=6)
def ground(name, size, n, fn, mat, core=None, p=7):  # fine cells in the middle where the camera is, coarse ones at the horizon
    u = np.linspace(-1, 1, n); a = size/2 if core is None else core; g = a*u+(size/2-a)*np.sign(u)*np.abs(u)**p; X, Y = np.meshgrid(g, g, indexing="ij"); Z = fn(X, Y); v = np.stack([X, Y, Z], -1).reshape(-1, 3); i = np.arange(n*n).reshape(n, n); f = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)
    me = bpy.data.meshes.new(name); me.vertices.add(len(v)); me.vertices.foreach_set("co", v.astype(np.float32).ravel()); me.loops.add(f.size); me.loops.foreach_set("vertex_index", f.ravel()); me.polygons.add(len(f)); me.polygons.foreach_set("loop_start", np.arange(0, f.size, 4)); me.update(calc_edges=True); me.polygons.foreach_set("use_smooth", np.ones(len(f), bool))
    uv = me.uv_layers.new(name="UVMap"); uv.data.foreach_set("uv", v[f.ravel()][:, :2].astype(np.float32).ravel()); me.materials.append(MAT[mat]); me.validate(); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); return o
def vnoise(x, y, seed):
    r = np.random.default_rng(seed); G = r.random((256, 256)); i, j = np.floor(x).astype(int), np.floor(y).astype(int); u, v = x-i, y-j; u, v = u*u*(3-2*u), v*v*(3-2*v); g = lambda a, b: G[a % 256, b % 256]; return (g(i, j)*(1-u)+g(i+1, j)*u)*(1-v)+(g(i, j+1)*(1-u)+g(i+1, j+1)*u)*v
def fbm(x, y, s, o=6): return sum((vnoise(x*2**k+17*k, y*2**k+9*k, s+k)-.5)*.5**k for k in range(o))
def dune(x, y):
        r = np.hypot(x, y); flat = fbm(x/26, y/19, 3, 4)*.34+fbm(x/3.1, y/2.6, 5, 4)*.035; hill = 27*np.exp(-(((x-640)/170)**2+((y-480)/190)**2)**1.15)*(1+fbm(x/60, y/60, 8)*.5); low = np.maximum(0, fbm(x/110, y/170, 9)+.10)*15*np.clip((r-230)/240, 0, 1); near = .012*np.exp(-(y/1.1)**2)*fbm(x*3, y*3, 12, 3)*4*(np.abs(x) < 18)
        return flat*np.clip((np.abs(y)-.2)/2.5, .15, 1)+hill+low+near
@plain
def Dunes():  # Kill Devil Hills: a hard flat beach, one big hill, a low line of others in the haze. Round the rail and down the length of the flight the sand is as five men and a machine left it that morning: trodden, with the run of one man beside the wing
    X0, X1, Y0, Y1 = -23., 51., -10.5, 14.5
    def inside(x, y, a, b): d = np.minimum.reduce([x-X0, X1-x, y-Y0, Y1-y]); e = np.clip((d-a)/(b-a), 0, 1); return e*e*(3-2*e)
    o = ground("Dunes", 2400, 760, lambda x, y: dune(x, y)-.12*inside(x, y, 2.6, 3.2), "sand", 42)
    xs = np.arange(X0, X1+.001, .045); ys = np.concatenate([np.arange(Y0, -7.5, .10), np.arange(-7.5, 8., .04), np.arange(8., Y1+.001, .10)]); x, y = np.meshgrid(xs, ys, indexing="ij"); z = np.zeros_like(x); r = np.random.default_rng(1903); steps = []
    def walk(x0, y0, x1, y1, stride=.68, wide=.11, wob=.25, deep=1.):  # one man from here to there
        L = math.hypot(x1-x0, y1-y0); a = math.atan2(y1-y0, x1-x0); n = max(2, int(L/stride)); ph = r.random()*6
        for i in range(n): s = (i+.5)/n*L+r.normal()*.04; side = 1 if i % 2 else -1; lat = side*wide+wob*math.sin(s*.45+ph)+r.normal()*.02; steps.append((x0+s*math.cos(a)-lat*math.sin(a), y0+s*math.sin(a)+lat*math.cos(a), a+side*.12+r.normal()*.10, deep*(.75+.5*r.random())))
    for k in range(3): walk(-16.4+r.normal()*.3, -.75-k*.28, 3.4+r.normal()*.4, -.70-k*.30+r.normal()*.1, .66+.05*k)  # laying the rail and walking the machine down to it, on the near side
    for k in range(3): walk(-16.2+r.normal()*.3, .78+k*.30, 3.0+r.normal()*.4, .80+k*.27+r.normal()*.1, .64+.05*k)  # and on the far side
    walk(-13.8, -6.35, 31., -6.9, 1.42, .07, .10, 1.5)  # the brother who ran at the wing tip
    for a_, b_ in (((-2.2, -5.6), (-14.5, -1.6)), ((-2.0, -4.4), (-.5, -1.0)), ((.4, -8.3), (-2.4, -5.5)), ((.9, -7.6), (2.6, -1.2)), ((-17.5, -8.8), (-15.2, -1.2)), ((-18.2, 3.5), (-15.6, .9)), ((2.2, -6.5), (11.5, -8.9)), ((4., -1.3), (12., -3.6)), ((12., -3.6), (30., -5.2)), ((30.8, -7.3), (44., -4.)), ((6., 4.6), (-3., 1.3)), ((-9., -6.2), (-8.2, -1.2)), ((-17., 6.5), (-14.8, 1.0)), ((-6., 1.2), (9., 5.5)), ((9., 5.5), (27., 4.2)), ((3.2, .9), (14., 2.2)), ((14., 2.2), (33., .6)), ((33., .6), (46., 3.))): walk(*a_, *b_)
    for cx, cy, n, sp in ((-15.4, -.2, 90, 1.5), (-2.2, -5.0, 60, 1.1), (.5, -7.8, 36, .9), (-8., -.9, 40, 2.6), (2.9, -.4, 46, 1.3)):  # where they stood about: the start of the rail, the bench, the box, the end of the rail
        for _ in range(n): steps.append((cx+r.normal()*sp*1.3, cy+r.normal()*sp*.8, r.random()*6.3, .6+.6*r.random()))
    for cx, cy, a, deep in steps:
        i0, i1 = np.searchsorted(xs, (cx-.30, cx+.30)); j0, j1 = np.searchsorted(ys, (cy-.30, cy+.30))
        if i1-i0 < 2 or j1-j0 < 2: continue
        X, Y = x[i0:i1, j0:j1], y[i0:i1, j0:j1]; u, v = (X-cx)*math.cos(a)+(Y-cy)*math.sin(a), -(X-cx)*math.sin(a)+(Y-cy)*math.cos(a); w = .050+.010*np.tanh(u*14); d = np.sqrt((u/.142)**2+(v/w)**2)*(1+fbm(X*9, Y*9, 40, 2)*.25)
        bowl = np.clip(1-d*d, 0, 1); pit = -(.021+.012*np.clip(u/.14, -1, 1))*deep*bowl**.8; rim = (.009*np.exp(-((d-1.28)/.30)**2)+.011*np.exp(-((u+.20)/.07)**2-(v/.07)**2))*deep; z[i0:i1, j0:j1] = np.minimum(z[i0:i1, j0:j1], pit)+rim*(d > 1)*np.clip(1+z[i0:i1, j0:j1]/.01, 0, 1)  # dry sand takes no tread: a slumped hollow deeper at the toe, and what the boot pushed out of it lying round the edge and behind
    soft = fbm(x/.9, y/.7, 51, 4)*.012+fbm(x*3.1, y*3.1, 52, 3)*.006; e0, e1 = inside(x, y, 0., 2.5), inside(x, y, 3.0, 3.6); Z = dune(x, y)+.02*e0-.03*(1-e0)+(z+soft)*e1; n0, n1 = x.shape; v = np.stack([x, y, Z], -1).reshape(-1, 3); i = np.arange(n0*n1).reshape(n0, n1); f = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)
    me = bpy.data.meshes.new("Churn"); me.vertices.add(len(v)); me.vertices.foreach_set("co", v.astype(np.float32).ravel()); me.loops.add(f.size); me.loops.foreach_set("vertex_index", f.ravel()); me.polygons.add(len(f)); me.polygons.foreach_set("loop_start", np.arange(0, f.size, 4)); me.update(calc_edges=True); me.polygons.foreach_set("use_smooth", np.ones(len(f), bool)); uv = me.uv_layers.new(name="UVMap"); uv.data.foreach_set("uv", v[f.ravel()][:, :2].astype(np.float32).ravel()); me.materials.append(MAT["sand"]); me.validate(); q = bpy.data.objects.new("Churn", me); sc.collection.objects.link(q)
    [w_.select_set(False) for w_ in bpy.data.objects]; o.select_set(True); q.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.join(); print("LOG churn", len(steps), x.shape); return o
def craters(x, y, n, size, lo, hi, seed, hole):
    r = np.random.default_rng(seed); z = np.zeros_like(x)
    for _ in range(n):
        R = lo*(hi/lo)**(r.random()**3); cx, cy = (r.random(2)-.5)*size
        if np.hypot(cx, cy) < hole+R*1.6: continue
        d = np.hypot(x-cx, y-cy)/R; m = d < 2; q = d[m]; z[m] += R*.20*np.where(q < 1, q*q*1.25-1, .25*np.exp(-((q-1)/.3)**2))
    return z
def moonf(x, y):  # the ground itself lies six centimetres low under the strip that Prints() lays from the first print to the ladder, so that it does not fill the prints in it
        th = math.atan2(4.6, 22.5); s = x*math.cos(th)+y*math.sin(th); t = -x*math.sin(th)+y*math.cos(th); m = np.clip(np.minimum.reduce([s-2.6, 21.4-s, t+.77, 1.25-t])/.2, 0, 1); return moonf0(x, y)-.06*m*m*(3-2*m)
def moonf0(x, y):
        r = np.hypot(x, y); q = np.hypot(x-27, y-3.3); quiet = np.clip((q-5)/9, 0, 1)*np.clip((r-3)/8, 0, 1); z = craters(x, y, 1500, 420, .5, 24, 4, 5); z *= np.clip((q-5)/5, .10, 1); return z+fbm(x/24, y/24, 6)*1.1*quiet+fbm(x/3.2, y/3.2, 41, 4)*.10*np.clip(quiet+.25, 0, 1)+np.maximum(0, fbm(x/170, y/170, 14, 4)+.05)*85*np.clip((r-190)/230, 0, 1)**1.4-.05*np.exp(-(r/2.6)**8)
@plain
def Moon(): return ground("Moon", 1300, 1000, moonf, "moon", 36)
@plain
def Prints():  # six metres of dust with one walk across it, the nearest print pressed clean; and the walk out from the ladder and back, on a strip of the same dust laid over the ground for twenty metres, so that the lens going up from the print to the lander always has boots in it
    TH = math.atan2(4.6, 22.5); ct, st = math.cos(TH), math.sin(TH); steps = []; r = np.random.default_rng(8)
    for i in range(9):
        cx, cy = -2.6+i*.68+r.normal()*.03, (.15 if i % 2 else -.15)+r.normal()*.015; a = (.10 if i % 2 else -.10)+r.normal()*.05; cx, cy = (0., .0) if i == 4 else (cx, cy); a = 0. if i == 4 else a; h = -.85; cx, cy = cx*math.cos(h)-cy*math.sin(h), cx*math.sin(h)+cy*math.cos(h); a += h; steps.append((cx, cy, a, i, 1.))  # the walk runs with the light, so the tread shows
    r = np.random.default_rng(21)
    for line, (s, s1, off) in enumerate(((.72, 21.25, 0.), (1.55, 21.1, .46))):  # out and back: two lines a boot's length apart, never in step, wandering as a man does who is carrying something
        k = 0
        while s < s1:
            side = 1 if (k+line) % 2 else -1; lat = off+.10*math.sin(s*.55+line*2)+side*(.135+.03*r.normal()); a = TH+side*.10+.09*r.normal()+.06*math.cos(s*.55+line*2); steps.append((s*ct-lat*st, s*st+lat*ct, a, 9+k+60*line, .72+.34*r.random())); s += (.54 if line == 0 else .60)+.075*r.normal(); k += 1
    for s, lat in ((4.3, -.34), (9.2, .78), (9.6, .92), (14.4, -.30), (14.7, -.12), (18.3, .70)): steps.append((s*ct-lat*st, s*st+lat*ct, TH+1.1*r.normal(), 200+len(steps), .8))  # where he stopped and turned
    def press(x, y, z):  # each boot pressed into what is there. Only the dust round a print is worked, or eighty prints would take an hour
        z = z.copy()
        for cx, cy, a, i, deep in steps:
            u, v = (x-cx)*math.cos(a)+(y-cy)*math.sin(a), -(x-cx)*math.sin(a)+(y-cy)*math.cos(a); m = (np.abs(u) < .27) & (np.abs(v) < .17)
            if not m.any(): continue
            X, Y, u, v = x[m], y[m], u[m], v[m]; w = .063-.006*np.cos(u*19); d = (np.abs(u/.170)**3+np.abs(v/w)**3)**(1/3); jag = 1+fbm(X*30, Y*30, 50+i, 3)*.010; d = d*jag; inside = np.clip((1.05-d)/.13, 0, 1); inside = inside*inside*(3-2*inside)
            bar = np.clip((np.abs(((u+.17)/.034+fbm(X*45, Y*45, 80+i, 2)*.10) % 1-.5)-.17+fbm(X*120, Y*120, 90, 2)*.05)/.20, 0, 1)*np.clip((.84-np.abs(v)/w)/.14, 0, 1); bar = bar*bar*(3-2*bar)*(.82+.25*fbm(X*70, Y*70, 95, 2)); floor = (-.0155+.0075*(1-bar))*deep+fbm(X*55, Y*55, 60, 2)*.0022+fbm(X*160, Y*160, 61, 2)*.0009; lip = .0055*deep*np.exp(-((d-1.13)/.09)**2)*(1+fbm(X*22, Y*22, 70+i, 3)*.5); z[m] = z[m]*(1-inside)+inside*floor+lip*(1-inside)  # treads crumble at their edges; the floor of the print is the same powder as the rest
        return z
    def swell(x, y): return fbm(x*1.6, y*1.6, 31)*.035
    def fine(x, y): return fbm(x*9, y*9, 33, 4)*.007
    def patch(x, y, rel):
        e = np.clip((3-np.maximum(np.abs(x), np.abs(y)))/.6, 0, 1); e = e*e*(3-2*e); return (swell(x, y)+rel)*e-.06*(1-e)+.004
    o = ground("Prints", 6, 1200, lambda x, y: patch(x, y, press(x, y, fine(x, y))), "print", .9, 5)
    S = [2.3]
    while S[-1] < 21.7: S.append(S[-1]+.006+.013*min(1, max(0, (S[-1]-2.3)/8)))
    S = np.array(S); Tt = np.linspace(-1.02, 1.5, 281); s, t = np.meshgrid(S, Tt, indexing="ij"); x, y = s*ct-t*st, s*st+t*ct; edge = np.clip(np.minimum.reduce([(t+1.02)/.28, (1.5-t)/.28, (s-2.3)/.25, (21.7-s)/.5]), 0, 1); edge = edge*edge*(3-2*edge)
    z = np.maximum(moonf0(x, y), patch(x, y, 0*x))+(press(x, y, fine(x, y))+.005)*edge-.035*(1-edge); n0, n1 = s.shape; v = np.stack([x, y, z], -1).reshape(-1, 3); i = np.arange(n0*n1).reshape(n0, n1); f = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)
    me = bpy.data.meshes.new("Trail"); me.vertices.add(len(v)); me.vertices.foreach_set("co", v.astype(np.float32).ravel()); me.loops.add(f.size); me.loops.foreach_set("vertex_index", f.ravel()); me.polygons.add(len(f)); me.polygons.foreach_set("loop_start", np.arange(0, f.size, 4)); me.update(calc_edges=True); me.polygons.foreach_set("use_smooth", np.ones(len(f), bool)); uv = me.uv_layers.new(name="UVMap"); uv.data.foreach_set("uv", v[f.ravel()][:, :2].astype(np.float32).ravel()); me.materials.append(MAT["moon"]); me.validate(); q = bpy.data.objects.new("Trail", me); sc.collection.objects.link(q)
    [w.select_set(False) for w in bpy.data.objects]; o.select_set(True); q.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.join(); print("LOG prints", len(steps), "strip", s.shape); return o
@model
def SixRig(b):  # what was left in number six: the riser to the cap, rungs beside it, a rack of bottles with one gone, the hose it hung on, a glove. Origin on the floor under the way in
    R_ = random.Random(6)
    def curve(P, r, mat, n=10, seg=9):  # a hose or a strap edge through these points
        P = [V(p) for p in P]; Q = [P[0]*2-P[1]]+P+[P[-1]*2-P[-2]]; pts = []
        for i in range(1, len(Q)-2):
            for k in range(seg): t = k/seg; p0, p1, p2, p3 = Q[i-1:i+3]; pts.append(.5*((2*p1)+(p2-p0)*t+(2*p0-5*p1+4*p2-p3)*t*t+(3*p1-p0-3*p2+p3)*t**3))
        pts.append(P[-1]); k = b.slot(mat); L = []; up = V((0, 0, 1))
        for i, p in enumerate(pts):
            d = (pts[min(i+1, len(pts)-1)]-pts[max(i-1, 0)]).normalized(); s = d.cross(up); s = s.normalized() if s.length > .05 else V((1, 0, 0)); u2 = s.cross(d).normalized(); up = u2; L.append([b.bm.verts.new(p+(s*math.cos(j*math.tau/n)+u2*math.sin(j*math.tau/n))*r) for j in range(n)])
        for a, c in zip(L, L[1:]):
            for j in range(n): f = b.bm.faces.new((a[j], a[(j+1) % n], c[(j+1) % n], c[j])); f.material_index = k; f.smooth = True
        for e in (L[0][::-1], L[-1]): b.bm.faces.new(e).material_index = k
        return pts
    def ribbon(P, w, side, mat="strap"):  # webbing, 45 mm wide
        k = b.slot(mat); side = V(side).normalized(); L = [(b.bm.verts.new(V(p)-side*w/2), b.bm.verts.new(V(p)+side*w/2)) for p in P]; M_ = [(b.bm.verts.new(V(p)-side*w/2+o), b.bm.verts.new(V(p)+side*w/2+o)) for p in P for o in [V((0, .004, .001))]]
        for a, c in list(zip(L, L[1:]))+[(q[::-1], w_[::-1]) for q, w_ in zip(M_, M_[1:])]: f = b.bm.faces.new((a[0], a[1], c[1], c[0])); f.material_index = k; f.smooth = True
    px, py = -.95, 1.0  # the riser
    b.cyl((px, py, .55), (px, py, 10.55), .105, "worn", n=28)
    for z in (1.55, 3.55, 5.55, 7.55, 9.55):
        for o in (-.028, .028): b.cyl((px, py, z+o-.024), (px, py, z+o+.024), .19, "worn", n=28)
        for i in range(8): a = (i+.5)*math.tau/8; c = V((px+math.cos(a)*.155, py+math.sin(a)*.155, z)); b.cyl(c-V((0, 0, .075)), c+V((0, 0, .075)), .014, "worn", n=6)
    for z in (6.6, 8.6): b.box((px, py+.33, z), (.09, .62, .09), "worn", .01); b.cyl((px, py, z-.05), (px, py, z+.05), .135, "worn", n=24)
    b.cyl((px, py, 10.5), (px, py, 10.62), .95, "worn", n=48); b.cyl((px, py, 10.40), (px, py, 10.5), .82, "strap", n=48)
    for i in range(12): a = i*math.tau/12; c = V((px+math.cos(a)*.885, py+math.sin(a)*.885, 10.5)); b.cyl(c-V((0, 0, .06)), c+V((0, 0, .02)), .026, "worn", n=6)
    # the foot: a valve with a wheel, and the header that fed the rack
    b.ball((px, py, .55), .17, "worn", (1, 1, .9)); b.cyl((px, py, .0), (px, py, .5), .06, "worn", n=16); b.box((px, py, .03), (.5, .5, .05), "worn", .01)
    b.cyl((px, py, .55), (px, py-.36, .55), .035, "worn", n=12); w = V((px, py-.36, .55))
    for i in range(24): a, c = i*math.tau/24, (i+1)*math.tau/24; b.cyl(w+V((math.cos(a)*.17, 0, math.sin(a)*.17)), w+V((math.cos(c)*.17, 0, math.sin(c)*.17)), .014, "hazard", n=8)
    for i in range(3): a = i*math.tau/3+.4; b.cyl(w, w+V((math.cos(a)*.17, 0, math.sin(a)*.17)), .010, "hazard", n=6)
    x0, y1 = -.30, 1.95; b.pipe([(px, py, .55), (px+.35, py, .55), (px+.35, y1+.02, .55), (px+.35, y1+.02, 1.86), (x0+2.45, y1+.02, 1.86)], .038, "worn")
    # the rack: five bays, four bottles
    for x in (x0-.10, x0+2.30):
        for y in (y1-.262, y1+.16): b.box((x, y, .82), (.05, .05, 1.64), "worn", .006)
        for z in (.10, .62, 1.24, 1.62): b.box((x, y1-.05, z), (.045, .42, .045), "worn", .005)
    for z in (.62, 1.24): b.box((x0+1.10, y1+.16, z), (2.40, .045, .06), "worn", .006)
    b.box((x0+1.10, y1-.05, .10), (2.40, .46, .05), "worn", .006); b.box((x0+1.10, y1-.262, .19), (2.44, .035, .15), "worn", .006); b.box((x0+1.10, y1+.16, 1.62), (2.40, .045, .045), "worn", .006)
    for i in range(5):
        x = x0+.14+.48*i; gone = i == 2; lean = 0 if i != 3 else .035
        for z in (.62, 1.24):  # half a ring behind each bottle
            for j in range(10): a, c = math.pi*j/10, math.pi*(j+1)/10; b.cyl((x+math.cos(a)*.195, y1-.06+math.sin(a)*.195, z), (x+math.cos(c)*.195, y1-.06+math.sin(c)*.195, z), .014, "worn", n=6)
        b.cyl((x, y1+.02, 1.86), (x, y1+.02, 1.70), .022, "worn", n=10); b.box((x, y1+.02, 1.70), (.05, .07, .06), "worn", .008)
        if not gone:
            o = V((lean, 0, 0)); b.cyl((x, y1-.06, .16), V((x, y1-.06, 1.30))+o, .165, "bottle", n=40, cap=False); ball(b, V((x, y1-.06, .16)), .165, "bottle", (1, 1, .28), n=36); ball(b, V((x, y1-.06, 1.30))+o, .165, "bottle", (1, 1, .80), n=36)
            b.cyl(V((x, y1-.06, 1.40))+o, V((x, y1-.06, 1.50))+o, .042, "worn", n=16); b.cyl(V((x, y1-.06, 1.50))+o, V((x, y1-.06, 1.545))+o, .055, "worn", n=6); b.cyl(V((x-.09, y1-.06, 1.525))+o, V((x+.05, y1-.06, 1.525))+o, .016, "worn", n=8); b.cyl(V((x-.10, y1-.06, 1.525))+o, V((x-.085, y1-.06, 1.525))+o, .04, "hazard", n=14)
            b.cyl(V((x, y1-.06, 1.06))+o*.8, V((x, y1-.06, 1.13))+o*.8, .1662, "chalk", n=40, cap=False); curve([(x, y1+.02, 1.68), (x+.03, y1-.02, 1.63), (x+.10, y1-.05, 1.56), V((x+.05, y1-.06, 1.525))+o], .012, "strap", 8, 6)
            for z in (.60, 1.22): ribbon([(x+math.cos(a)*.176+lean*z/1.3, y1-.06-math.sin(a)*.176, z+.01*math.sin(a*2+i)) for a in [math.pi*(k/18*1.12-.06) for k in range(19)]], .045, (0, 0, 1)); b.box((x+.05+lean*z/1.3, y1-.06-.184, z), (.05, .012, .055), "strap", .004)
        else:
            for z, s in ((.60, 1), (1.22, -1)):  # undone and never done up again: with nothing to pull it down a strap stays the way it was let go
                ribbon([(x-.19, y1-.05, z), (x-.215, y1-.17, z+.01), (x-.17, y1-.32, z+.05*s), (x-.05, y1-.43, z+.10*s), (x+.10, y1-.46, z+.08*s), (x+.20, y1-.40, z+.13*s)], .045, (0, .1, 1)); ribbon([(x+.19, y1-.05, z), (x+.21, y1-.16, z-.02), (x+.24, y1-.26, z+.03*s)], .045, (0, .1, 1)); b.box((x+.24, y1-.27, z+.03*s), (.06, .02, .062), "worn", .004)
            P = curve([(x, y1+.02, 1.68), (x+.01, y1-.10, 1.60), (x-.02, y1-.42, 1.55), (x-.16, y1-.78, 1.72), (x-.02, y1-1.08, 1.98), (x+.26, y1-1.10, 1.94), (x+.36, y1-.86, 1.66), (x+.22, y1-.74, 1.38)], .017, "strap", 10, 10); d = (P[-1]-P[-2]).normalized(); b.cyl(P[-1]-d*.02, P[-1]+d*.05, .027, "worn", n=6); b.cyl(P[-1]+d*.05, P[-1]+d*.10, .021, "worn", n=14)
            for j in range(40): a = R_.random()*math.tau; q = P[-1]+d*(-.05+.13*R_.random())+V((math.cos(a), math.sin(a), R_.random()-.5))*.020; ball(b, q, .008+.011*R_.random(), "rime", n=8)
    # rime grown on the valve and along the foot of the riser, where it leaked
    k = b.slot("rime"); L = []; nz = lambda x, y, z: noise.fractal(V((x, y, z)), .8, 2.1, 5)
    for i in range(64):  # a crust, thick at the leak and thin and broken higher up
        z = .20+i*.022; row = []
        for j in range(48): a = j*math.tau/48; c, d = math.cos(a), math.sin(a); body = .105+.075*max(0, 1-((z-.55)/.20)**2); q = nz(c*2.2, d*2.2, z*4.5); f_ = nz(c*7, d*7, z*16+9); row.append(b.bm.verts.new((px+c*(body+max(-.02, (.085*(1-(i/63)**.8)-.018)+q*.05+f_*.034)), py+d*(body+max(-.02, (.085*(1-(i/63)**.8)-.018)+q*.05+f_*.034)), z+f_*.03)))
        L.append(row)
    for a, c in zip(L, L[1:]):
        for j in range(48): f = b.bm.faces.new((a[j], a[(j+1) % 48], c[(j+1) % 48], c[j])); f.material_index = k; f.smooth = True
    # rungs up the wall of the way in, the size of a boot
    for i in range(16):
        z = 1.0+i*.42; x = px-.62; y = py+.30+(.0 if z > 5.7 else 0); c = V((x, y, z)); b.cyl(c-V((.19, 0, 0)), c+V((.19, 0, 0)), .016, "hazard", n=10)
        for s in (-1, 1): b.cyl(c+V((s*.19, 0, 0)), c+V((s*.19, .10, 0)), .016, "hazard", n=8)
    for s in (-1, 1): b.box((px-.62+s*.19, py+.41, 4.15), (.05, .03, 6.9), "worn", .005)
    # one glove, pushed over the end of the rack by somebody who meant to come back for it
    g = V((x0+2.30, y1-.215, 1.66)); q = Matrix.Rotation(.35, 4, "Y") @ Matrix.Rotation(-.25, 4, "X")
    def gp(p): return g+(q @ V(p))
    b.cyl(gp((0, 0, 0)), gp((0, 0, .13)), .062, "glove", r2=.052, n=20); b.cyl(gp((0, 0, -.012)), gp((0, 0, .018)), .070, "worn", n=20); ball(b, gp((0, 0, .175)), .056, "glove", (1.0, .55, 1.15), rot=q.to_4x4(), n=18)
    for j, (dx, L_, bend) in enumerate(((-.040, .068, .55), (-.014, .080, .75), (.013, .076, .95), (.038, .060, 1.15))): a = gp((dx, 0, .215)); c = gp((dx*1.15, -.018*bend, .215+L_*.55)); e = gp((dx*1.2, -.060*bend, .215+L_*.55+.030)); limb(b, a, c, .0150, .0140, "glove"); limb(b, c, e, .0140, .0125, "glove")
    limb(b, gp((-.046, -.01, .150)), gp((-.082, -.035, .195)), .018, .015, "glove"); limb(b, gp((-.082, -.035, .195)), gp((-.088, -.055, .235)), .015, .013, "glove")
@plain
def SixRoom():  # the chamber they cut, seen only from inside: a straight way in, a room, and a drift running off into the dark. Flutes from the cutting head, and half-barrels left by the drill
    bm = bmesh.new()
    def solid(prof, M=None, n=48):
        g = [[bm.verts.new((M or Matrix()) @ V((math.cos(j*math.tau/n)*r, math.sin(j*math.tau/n)*r, z))) for j in range(n)] for r, z in prof]
        for a, c in zip(g, g[1:]): [bm.faces.new((a[j], a[(j+1) % n], c[(j+1) % n], c[j])) for j in range(n)]
        bm.faces.new(g[0][::-1]); bm.faces.new(g[-1])
    solid([(2.9, -.02), (3.35, .30), (3.5, 1.3), (3.45, 3.2), (3.1, 4.4), (2.4, 5.3), (1.5, 5.9)]); solid([(1.62, 5.0), (1.56, 8), (1.66, 12)]); a = math.radians(163); solid([(1.0, 0), (1.06, 8), (.9, 16)], Matrix.Translation((math.cos(a)*2.4, math.sin(a)*2.4, 1.12)) @ (V((math.cos(a), math.sin(a), -.05)).to_track_quat("Z", "Y").to_matrix().to_4x4()))
    me = bpy.data.meshes.new("SixRoom"); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new("SixRoom", me); sc.collection.objects.link(o); bpy.context.view_layer.objects.active = o
    for kind, kw in (("REMESH", dict(mode="VOXEL", voxel_size=.036)),): m = o.modifiers.new("m", kind); [setattr(m, k, v) for k, v in kw.items()]; bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.ops.object.modifier_apply(modifier="m")
    me = o.data; N = len(me.vertices); p = np.empty(N*3, np.float32); me.vertices.foreach_get("co", p); p = p.reshape(-1, 3).astype(np.float64); n = np.empty(N*3, np.float32); me.vertex_normals.foreach_get("vector", n); n = n.reshape(-1, 3).astype(np.float64)
    def n3(q, s): return (vnoise(q[:, 0]+q[:, 2]*.73+31, q[:, 1]-q[:, 2]*.61+57, s)+vnoise(q[:, 1]+q[:, 0]*.57+71, q[:, 2]-q[:, 0]*.39+13, s+1)+vnoise(q[:, 2]+q[:, 1]*.33+11, q[:, 0]+q[:, 1]*.21+91, s+2))/3-.5
    def f3(q, s, o_=4): return sum(n3(q*2**k, s+7*k)*.55**k for k in range(o_))
    rr = np.random.default_rng(3); pts = p[rr.choice(N, 150, replace=False)]; tilt = rr.normal(0, .42, 150); deep = rr.uniform(.35, 1, 150); wob = p+np.stack([f3(p*1.3, 5+i, 3) for i in range(3)], -1)*.9; best = np.full(N, 1e9); who = np.zeros(N, int); nxt = np.full(N, 1e9)
    for i, c in enumerate(pts): d = np.linalg.norm(wob-c, axis=1); m = d < best; nxt = np.where(m, best, np.minimum(nxt, d)); best = np.where(m, d, best); who = np.where(m, i, who)
    flat = np.abs(n[:, 2]) > .75; az = np.arctan2(p[:, 1], p[:, 0]); rad = np.hypot(p[:, 0], p[:, 1]); u = np.where(flat, p[:, 0], az*np.clip(rad, 1.3, 3.5)); w = np.where(flat, p[:, 1], p[:, 2]); t = tilt[who]; x = u*np.cos(t)+w*np.sin(t)+f3(p*.9, 21, 2)*.10; W_ = .19
    fr = (x/W_) % 1; flute = 1-(2*fr-1)**2; edge = np.clip((nxt-best)/.12, 0, 1); worn = np.clip(.62+f3(p*1.7, 61, 3)*2.0, 0, 1); cut = .085*deep[who]*flute*edge*worn
    barrel = np.zeros(N)
    for k, a_ in enumerate(np.radians(np.arange(-160, 200, 13.5))):  # the row of holes that marked out the room
        a_ += rr.normal()*.012; lo, hi = .35+rr.random()*.5, 4.3-rr.random()*.8; q = (az-a_+np.pi) % (2*np.pi)-np.pi; s_ = np.abs(q*rad+(p[:, 2]-2)*rr.normal()*.02); on = (np.abs(n[:, 2]) < .5)*(rad > 2.6)*(rad < 4.2)*np.clip((p[:, 2]-lo)/.05, 0, 1)*np.clip((hi-p[:, 2])/.08, 0, 1); barrel = np.maximum(barrel, on*np.sqrt(np.clip(1-(s_/.085)**2, 0, 1))*.12)
    cut = np.where(barrel > .012, barrel+.015, cut); lump = f3(p*.8, 41, 3)*.26*np.where(barrel > .012, .25, 1); grit = f3(p*7, 81, 3)*.020; p2 = p+n*(cut+lump+grit)[:, None]
    me.vertices.foreach_set("co", p2.astype(np.float32).ravel()); me.update()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().z > 11.0], context="FACES"); bmesh.ops.reverse_faces(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    m = o.modifiers.new("d", "DECIMATE"); m.ratio = .30; bpy.ops.object.modifier_apply(modifier="d"); me = o.data; me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool)); me.materials.clear(); me.materials.append(MAT["worked"])
    N = len(me.vertices); p = np.empty(N*3, np.float32); me.vertices.foreach_get("co", p); p = p.reshape(-1, 3).astype(np.float64); d1 = np.linalg.norm((p-np.array((-.95, 1.0, .25)))*np.array((1, 1, .8)), axis=1); d2 = np.linalg.norm((p-np.array((-.95, 3.3, .9)))*np.array((.8, 1, .55)), axis=1); ice = np.clip(1.05-np.minimum(d1/1.05, d2/1.0)+f3(p*2.4, 90, 4)*1.5+f3(p*9, 95, 3)*.9, 0, 1); ice = ice*ice*(3-2*ice); deepness = np.clip(1-(np.hypot(p[:, 0], p[:, 1])-4.2)/6, .0, 1)
    c = me.color_attributes.new("AO", "BYTE_COLOR", "CORNER"); li = np.empty(len(me.loops), int); me.loops.foreach_get("vertex_index", li); col = np.stack([deepness, 1-ice, deepness, np.ones(N)], -1)[li]; c.data.foreach_set("color", col.astype(np.float32).ravel()); me.uv_layers.new(name="UVMap"); me.validate(); return o
# ---- (the crater city of shot 13 is now made by art/blender/city.py; what follows is kept for the pieces the lane still uses, and no longer writes SM_City*) the old crater city, near enough to walk in: a floor, seven terraces cut into the crater's wall, a park, and one great roof of ribs and glass over all of it, so that there is air
TERR = 7; FLOOR = 230.; STEP = 25.; RISE = 9.; EYES = (V((-150, -250, 150)), V((-70, -150, 140)))
def roofz(x, y): return 86.+46.*(1-(x*x+y*y)/410.**2)
def at(r, a, z=0): return V((math.cos(a)*r, math.sin(a)*r, z))
def CityGround():
    e = []
    for i in range(TERR+1): r = FLOOR+STEP*i; e += [r-.02, r+.35] if i < TERR else [r]
    rs = np.unique(np.concatenate([np.linspace(0, FLOOR-2, 30), np.array(e), np.concatenate([np.linspace(FLOOR+STEP*i+1, FLOOR+STEP*(i+1)-1, 4) for i in range(TERR)]), FLOOR+TERR*STEP+np.linspace(0, 1, 34)**1.35*520])); th = np.linspace(math.radians(-5), math.radians(185), 640); R_, A_ = np.meshgrid(rs, th, indexing="ij"); X, Y = R_*np.cos(A_), R_*np.sin(A_)
    k = np.clip(np.floor((R_-FLOOR-.1)/STEP)+1, 0, TERR); Z = k*RISE; out_ = np.clip((R_-FLOOR-TERR*STEP)/300, 0, 2); low = .55+.45*np.clip(np.cos(A_-math.radians(62)), 0, 1); crag = np.abs(fbm(X/70, Y/70, 5, 7)); Z = Z+out_**.8*92*low*(1+fbm(X/120, Y/120, 9)*.9)-crag*46*np.clip(out_*3, 0, 1)+fbm(X/9, Y/9, 15, 5)*3.0*np.clip(out_*8, 0, 1)+fbm(X/14, Y/14, 25, 5)*.12*(R_ > 40)*(k == 0)
    v = np.stack([X, Y, Z], -1).reshape(-1, 3); n, m = R_.shape; i = np.arange(n*m).reshape(n, m); f = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4); me = bpy.data.meshes.new("CityGround"); me.vertices.add(len(v)); me.vertices.foreach_set("co", v.astype(np.float32).ravel()); me.loops.add(f.size); me.loops.foreach_set("vertex_index", f.ravel()); me.polygons.add(len(f)); me.polygons.foreach_set("loop_start", np.arange(0, f.size, 4)); me.update(calc_edges=True); rc = np.repeat((rs[:-1]+rs[1:])/2 > FLOOR+TERR*STEP, m-1); me.polygons.foreach_set("use_smooth", rc)
    me.uv_layers.new(name="UVMap"); me.materials.append(MAT["cityrock"]); me.validate(); o = bpy.data.objects.new("CityGround", me); sc.collection.objects.link(o); return o
class Many_:  # thousands of plain boxes, rods and lumps, written straight into lists: Blender's own operators walk the whole mesh for every one
    def __init__(s): s.v = []; s.f = []; s.k = []; s.sm = []; s.m = []
    def slot(s, n):
        if n not in s.m: s.m.append(n)
        return s.m.index(n)
    def put(s, v, f, mat, smooth=False): o = len(s.v); k = s.slot(mat); s.v += v; s.f += [[i+o for i in q] for q in f]; s.k += [k]*len(f); s.sm += smooth if isinstance(smooth, list) else [smooth]*len(f)
    def quad(s, a, b, c, d, mat): s.put([a, b, c, d], [[0, 1, 2, 3]], mat)
    def box(s, c, d, mat="white", bev=0, rot=None):
        c = V(c); v = [c+((rot @ p) if rot else p) for x in (-.5, .5) for y in (-.5, .5) for z in (-.5, .5) for p in [V((x*d[0], y*d[1], z*d[2]))]]; s.put(v, [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]], mat)
    def cyl(s, a, b, r, mat="white", r2=None, n=12, cap=True):
        a, b = V(a), V(b); q = (b-a).to_track_quat("Z", "Y"); r2 = r if r2 is None else r2; v = [p+(q @ V((math.cos(j*math.tau/n)*w, math.sin(j*math.tau/n)*w, 0))) for p, w in ((a, r), (b, r2)) for j in range(n)]; s.put(v, [[j, (j+1) % n, n+(j+1) % n, n+j] for j in range(n)]+([list(range(n))[::-1], list(range(n, 2*n))] if cap else []), mat, [True]*n+([False]*2 if cap else []))
    def round(s, c, r, mat, sq=(1, 1, 1), n=12, low=0., wob=None):  # a ball, or the top of one
        c = V(c); m = max(3, n//2); v = []; t0 = low
        for i in range(m+1):
            t = t0+(math.pi/2-t0)*i/m if t0 > -1 else -math.pi/2+math.pi*i/m
            for j in range(n): a = j*math.tau/n; w = wob() if wob else 1; v.append(c+V((math.cos(a)*math.cos(t)*r*sq[0], math.sin(a)*math.cos(t)*r*sq[1], math.sin(t)*r*sq[2]))*w)
        s.put(v, [[i*n+j, i*n+(j+1) % n, (i+1)*n+(j+1) % n, (i+1)*n+j] for i in range(m) for j in range(n)], mat, wob is None)
    def done(s, name):
        me = bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in s.v], [], s.f); me.polygons.foreach_set("material_index", s.k); me.polygons.foreach_set("use_smooth", s.sm); [me.materials.append(MAT[m]) for m in s.m]; me.uv_layers.new(name="UVMap"); uv = me.uv_layers[0].data
        for f in me.polygons:
            n = f.normal; k = max(range(3), key=lambda i: abs(n[i])); a, b = [(1, 2), (0, 2), (0, 1)][k]
            for l, i in zip(f.loop_indices, f.vertices): p = me.vertices[i].co; uv[l].uv = (p[a], p[b])
        o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); c = me.color_attributes.new("AO", "BYTE_COLOR", "CORNER"); me.color_attributes.active_color = c; return o
def baked(b, name):
    o = b.done(name); [setattr(q, "hide_render", q != o) for q in bpy.data.objects]; bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o; sc.render.engine = "CYCLES"; sc.cycles.samples = 16; sc.world = sc.world or bpy.data.worlds.new("w"); sc.world.light_settings.distance = 6; sc.render.bake.target = "VERTEX_COLORS"
    try: p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "METAL"; p.get_devices(); [setattr(d, "use", True) for d in p.devices]; sc.cycles.device = "GPU"
    except Exception as e: print("LOG cpu", e)
    bpy.ops.object.bake(type="AO", target="VERTEX_COLORS"); return o
def City(): b = Many_(); city(b); print("LOG near", len(NEAR), sorted(NEAR)[:14], "faces", len(b.f)); return baked(b, "City")
def CityFar(): b = Many_(); city(b, True); return baked(b, "CityFar")
def CityRoof(): b = Many_(); roof(b); return baked(b, "CityRoof")
def roof(b):  # ribs laid slantwise both ways over a shallow vault. Each is a deep box with flanges; lighter ones between; glass above
    R_ = random.Random(5); P = lambda x, y, d=0.: V((x, y, roofz(x, y)+d)); turn_ = math.radians(37)
    for w in (turn_, turn_+math.radians(98)):
        e, n = V((math.cos(w), math.sin(w), 0)), V((-math.sin(w), math.cos(w), 0))
        for i in range(-24, 25):
            c = i*17.; heavy = i % 2 == 0
            if abs(c) >= 406: continue
            L = math.sqrt(408**2-c*c); m = max(2, int(2*L/12)); pts = [n*c+e*(-L+2*L*j/m) for j in range(m+1)]
            for p, q in zip(pts, pts[1:]):
                if min(p.y, q.y) < -300 or max(p.x, q.x) > 390 and False: continue
                a, z = P(p.x, p.y), P(q.x, q.y); rot = (z-a).to_track_quat("X", "Z"); mid = (a+z)/2; l = (z-a).length+.05
                if heavy: b.box(mid-V((0, 0, 1.45)), (l, .42, 2.5), "rib", 0, rot); b.box(mid-V((0, 0, .22)), (l, 1.15, .24), "rib", 0, rot); b.box(mid-V((0, 0, 2.72)), (l, 1.15, .22), "rib", 0, rot)
                else: b.box(mid-V((0, 0, .75)), (l, .38, 1.1), "rib", 0, rot)
                if (mid-V((-90, -110, 120))).length < 190:  # glazing bars, only where the lens is near enough to tell
                    for k in (4.25, 8.5, 12.75):
                        a2, z2 = P(*(p+n*k).xy), P(*(q+n*k).xy); 
                        if V((a2.x, a2.y, 0)).length < 404: b.box((a2+z2)/2-V((0, 0, .10)), (l, .09, .20), "rib", 0, rot)
                    if heavy:
                        X, Y, Z = rot @ V((1, 0, 0)), rot @ V((0, 1, 0)), rot @ V((0, 0, 1)); b.box(mid-V((0, 0, .02)), (.62, 1.5, .12), "worn", 0, rot)
                        if (mid-V((-62, -25, 122))).length > 85: continue
                        for j_ in range(-3, 4): b.box(mid+X*j_*l/7-V((0, 0, 1.45)), (.07, 1.0, 2.44), "rib", 0, rot)  # stiffeners, welded in
                        for sx in (-.2, .2):
                            for y_ in (-.62, -.42, .42, .62): c_ = mid+X*sx+Y*y_+Z*.04; b.cyl(c_, c_+Z*.07, .045, "worn", n=6)
                        for sy in (-1, 1):
                            for j_ in range(-7, 8): c_ = mid+X*j_*l/15+Y*sy*.5-V((0, 0, .10)); b.cyl(c_, c_+Z*.045, .03, "worn", n=5)
                        b.cyl(mid-X*l/2+Y*.34-V((0, 0, .03)), mid+X*l/2+Y*.34-V((0, 0, .03)), .055, "strap", n=6, cap=False); b.cyl(mid-X*l/2-Y*.33-V((0, 0, .055)), mid+X*l/2-Y*.33-V((0, 0, .055)), .035, "worn", n=6, cap=False)
    g = 8.5
    for i in range(-48, 49):
        for j in range(-36, 49):
            e, n = V((math.cos(turn_), math.sin(turn_), 0)), V((-math.sin(turn_+math.radians(8)), math.cos(turn_+math.radians(8)), 0)); o = e*(i*g)+n*(j*g); Q = [o, o+e*g, o+e*g+n*g, o+n*g]
            if max(math.hypot(q.x, q.y) for q in Q) > 407 or o.y < -300: continue
            t = [R_.gauss(0, .012) for _ in range(4)]; b.quad(*[P(q.x, q.y, .06+t[k]) for k, q in enumerate(Q)], "roofglass")
    for i in range(150):  # the ring it stands on
        a, c = i*math.tau/150, (i+1)*math.tau/150; m = (a+c)/2
        if math.sin(m) < -.4: continue
        q = Matrix.Rotation(m-math.pi/2, 3, "Z").to_quaternion(); b.box(at(410, m, 74), (17.4, 5, 24), "cast3", 0, q); b.box(at(409, m, 86.4), (17.4, 8, 1.6), "rib", 0, q)
        if i % 3 == 0: b.box(at(405.5, m, 72), (2.2, 5, 27), "cast3", 0, q)
CLOTH = ("cloth_a", "cloth_b", "cloth_c", "cloth_d")
def person(b, p, R_):  # small in the picture, but standing like somebody: weight on one leg, arms, a head turned
    mat = R_.choice(CLOTH+("strap", "chalk")); leg = R_.choice(("strap", "dark", "cloth_d")); h = 1.62+.22*R_.random() if R_.random() < .85 else 1.1; p = V(p); a = R_.random()*math.tau; x = V((math.cos(a), math.sin(a), 0)); y = V((-x.y, x.x, 0)); st = .08+.16*R_.random(); hip = p+V((0, 0, h*.48)); neck = p+V((0, 0, h*.82))+x*.03; g = h/1.72
    for k in (-1, 1): b.cyl(p+y*.10*k+x*st*k*.7, hip+y*.09*k, .070*g, leg, r2=.095*g, n=6); sh = neck+y*.20*g*k-V((0, 0, .06)); el = p+V((0, 0, h*.62))+y*.29*g*k+x*(.05-.10*R_.random()); b.cyl(sh, el, .06*g, mat, r2=.05*g, n=6); b.cyl(el, el+V((0, 0, -.18))+x*(.05+.20*R_.random()), .05*g, mat, r2=.04*g, n=6)
    b.cyl(hip-V((0, 0, .04)), neck, .15*g, mat, r2=.20*g, n=8); b.round(neck, .19*g, mat, (1, 1, .5), n=8, low=-2); b.round(p+V((0, 0, h*.93))+x*.03, .115, R_.choice(("wood", "sandpath", "strap", "soil")), (1, .9, 1.15), n=7, low=-2)
def near_(c, n):  # can the lens tell? True for a wall that faces one of the places it looks from
    return any((e-c).dot(n) > 0 for e in EYES)
STY = [None]  # how the house now being built is kept: its own dice, the colour of its shutters, of its painted foot, and of the stone under the render
def patch(b, P, u, z, ru, rz, V_, mat, d=-.014):  # where the render has come away
    n = 9; k = [V_.uniform(.55, 1.15) for _ in range(n)]; b.put([P(u+math.cos(i*math.tau/n)*ru*k[i], z+math.sin(i*math.tau/n)*rz*k[i], d) for i in range(n)], [list(range(n))], mat)
def wall(b, o, U, w, h, nz, R_, mat, lit=.2, plain=False, door=True, batter=.02, bay=2.7):  # one cast wall: thick, leaning in a little, every opening set deep in it. o: foot of the wall at its left end; U: along it
    U = U.normalized(); N = V((U.y, -U.x, 0)); Z = V((0, 0, 1)); nx = max(1, round(w/bay)); jit = lambda: (R_.random()-.5)*.10
    P = lambda u, z, d=0.: o+U*(u+batter*z*(1-2*u/w))+Z*z-N*(d+batter*z)
    if plain or not near_(o+U*w/2, N): b.quad(P(0, 0), P(w, 0), P(w, h), P(0, h), mat); return N, P
    xs = [i*w/nx+(jit() if 0 < i < nx else 0) for i in range(nx+1)]; zs = [i*h/nz+(jit()*.6 if 0 < i < nz else 0) for i in range(nz+1)]; dn = R_.randrange(nx) if door else -1
    for i in range(nx):
        for j in range(nz):
            x0, x1, z0, z1 = xs[i], xs[i+1], zs[j], zs[j+1]; a, c, d, e = P(x0, z0), P(x1, z0), P(x1, z1), P(x0, z1); isd = j == 0 and i == dn; k = R_.random()
            if not isd and k < .24: b.quad(a, c, d, e, mat); continue
            W = x1-x0; H = z1-z0; ow = 1.15 if isd else R_.choice((.75, .75, .95, 1.5)); oh = 2.15 if isd else R_.choice((1.1, 1.25, 1.25)); u0 = x0+(W-ow)/2+jit()*2; v0 = z0+(.0 if isd else H*.36); u1, v1 = u0+ow, min(v0+oh, z1-.25); D = .55
            f = [P(u0, v0), P(u1, v0), P(u1, v1), P(u0, v1)]; g = [P(u0+.06, v0+.03, D), P(u1-.06, v0+.03, D), P(u1-.06, v1-.05, D), P(u0+.06, v1-.05, D)]
            b.put([a, c, d, e]+f+g, [[0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7], [4, 5, 9, 8], [5, 6, 10, 9], [6, 7, 11, 10], [7, 4, 8, 11]], mat)
            q = R_.random(); b.quad(*g, "soil" if isd and q > .3 else "pane" if q < lit else "glass" if q < .72 else R_.choice(CLOTH)); 
            if STY[0] and not isd:
                V_, sh, _, raw = STY[0]
                if sh and V_.random() < .72: [b.box((f[0]+f[1])/2+U*e*(ow*.5+ow*.23)+Z*(v1-v0)/2+N*.05, (ow*.44, .06, v1-v0+.06), sh, 0, U.to_track_quat("X", "Z")) for e in (-1, 1)]
                if V_.random() < .5: patch(b, P, (u0+u1)/2+V_.uniform(-.4, .4), v0-.42, V_.uniform(.05, .20), .34, V_, "cast3", -.010)  # what runs off a sill
            if STY[0] and STY[0][2] and j == 0 and not isd: b.quad(P(x0, 0, -.012), P(x1, 0, -.012), P(x1, .92, -.012), P(x0, .92, -.012), STY[0][2])
            if not isd and R_.random() < .5: b.box((f[0]+f[1])/2+N*.08-Z*.05, (ow+.35, .34, .11), mat, 0, U.to_track_quat("X", "Z"))
    return N, P
def awning(b, P, u0, u1, z, out, R_, mat=None):
    mat = mat or R_.choice(CLOTH); n = max(3, int((u1-u0)/.8)); top = [P(u0+(u1-u0)*i/n, z, -.03) for i in range(n+1)]; low = [P(u0+(u1-u0)*i/n, z-.75-.10*math.sin(math.pi*((i*3) % n)/n), -out) for i in range(n+1)]
    for i in range(n): b.quad(top[i], top[i+1], low[i+1], low[i], mat); b.quad(low[i], low[i+1], low[i+1]-V((0, 0, .22)), low[i]-V((0, 0, .22)), mat)
    for i in (0, n): b.cyl(low[i], P(u0+(u1-u0)*i/n, z-1.1, 0), .03, "worn", n=5, cap=False)
def washing(b, a, c, R_):
    a, c = V(a), V(c); L = (c-a).length; dip = lambda t: a.lerp(c, t)-V((0, 0, .035*L*4*t*(1-t))); [b.cyl(dip(i/8), dip((i+1)/8), .012, "strap", n=4, cap=False) for i in range(8)]; t = .08
    while t < .9:
        w = R_.uniform(.35, .9)/L; h = R_.uniform(.5, 1.2)
        if R_.random() < .8: p, q = dip(t), dip(min(.95, t+w)); k = V((R_.random()-.5, R_.random()-.5, 0))*.12; b.quad(p, q, q-V((0, 0, h))+k, p-V((0, 0, h*R_.uniform(.9, 1.05)))+k, R_.choice(("chalk", "chalk")+CLOTH))
        t += w+R_.uniform(.02, .08)
def stair(b, p, d, up, w, n_, mat):  # solid steps with a side wall
    d = d.normalized(); q = d.to_track_quat("X", "Z"); s = V((-d.y, d.x, 0))
    for i in range(n_): h = up*(i+1)/n_; b.box(V(p)+d*(i+.5)*.30+V((0, 0, h/2)), (.31, w, h), mat, 0, q)
    b.cyl(V(p)+s*(-w/2+.05)+V((0, 0, .95)), V(p)+s*(-w/2+.05)+d*n_*.30+V((0, 0, up+.95)), .03, "worn", n=5)
def house(b, c, w, d, h, yaw, R_, mat, lit=.2, plain=False, nested=False):  # cast in Ceres rock: battered walls half a metre thick, a rough parapet, and on it, against it and hung from it whatever people put there
    c = V(c); V_ = random.Random(int(c.x*97)*7919+int(c.y*89)+int(c.z*13)); away = c-LENS[0]; near = not plain and 0 < away.length < NEARD and away.normalized().dot(LENS[1]) > .945 and h > 3
    if not nested: mat = V_.choice(TINT) if V_.random() < .52 else mat; STY[0] = None if plain else (V_, V_.choice(("wood", "cloth_b", "cloth_d", "worn", "cloth_a", None)), V_.choice((None, None, "cast3", "cast5", "cast6")), "cast3"); near and NEAR.append((round(away.length), tuple(round(x) for x in c)))
    q = Matrix.Rotation(yaw, 3, "Z"); X, Y = q @ V((1, 0, 0)), q @ V((0, 1, 0)); nz = max(1, round(h/3.0)); C_ = [c-X*w/2-Y*d/2, c+X*w/2-Y*d/2, c+X*w/2+Y*d/2, c-X*w/2+Y*d/2]; F_ = []
    for i, (U, L) in enumerate(((X, w), (Y, d), (-X, w), (-Y, d))): F_.append((U, L)+wall(b, C_[i], U, L, h, nz, R_, mat, lit, plain, door=i % 2 == 0))
    t = .02*h; T = [p+(c-p).normalized()*t*1.41+V((0, 0, h)) for p in C_]; b.quad(*[p+V((0, 0, -.35)) for p in T], mat if plain else V_.choice(("cast1", "cast0", "cast3", "cast1"))); m = 6
    for i in range(4):  # the parapet, cast in short lengths and chipped since
        a, e = T[i], T[(i+1) % 4]; u = (e-a).normalized(); n = V((u.y, -u.x, 0)); hs = [.55+.16*(R_.random()-.5)-(.22 if R_.random() < .08 else 0) for _ in range(m+1)]
        if plain: hs = [.5]*(m+1)
        for j in range(m if not plain else 1):
            k = m if not plain else 1; p0, p1 = a.lerp(e, j/k), a.lerp(e, (j+1)/k); z0, z1 = V((0, 0, hs[j])), V((0, 0, hs[j+1] if not plain else hs[0])); i0, i1 = p0-n*.40, p1-n*.40; b.quad(p0, p1, p1+z1, p0+z0, mat); b.quad(p0+z0, p1+z1, i1+z1, i0+z0, mat); b.quad(i1-V((0, 0, .35)), i0-V((0, 0, .35)), i0+z0, i1+z1, mat)
    if plain: return
    lived(b, c, w, d, h, X, Y, q, mat, F_, V_, near); STY[0] = None
    top = c+V((0, 0, h-.35)); rp = lambda: top+X*(R_.random()-.5)*w*.72+Y*(R_.random()-.5)*d*.66; k = R_.random()
    if k < .5 and h < 8: w2, d2 = w*R_.uniform(.35, .55), d*.55; o = X*(w-w2)*.5*R_.choice((-.8, .8))+Y*d*.12; house(b, top+o, w2, d2, 2.9, yaw, R_, mat, lit, True, True) if R_.random() < .3 else [wall(b, top+o+(X*sx*w2/2+Y*sy*d2/2), U, L, 2.9, 1, R_, mat, lit, door=False) for sx, sy, U, L in ((-1, -1, X, w2), (1, -1, Y, d2), (1, 1, -X, w2), (-1, 1, -Y, d2))] and b.box(top+o+V((0, 0, 2.95)), (w2+.3, d2+.3, .22), mat, 0, q.to_quaternion())
    for i in range(R_.randrange(2, 6)):
        p = rp(); k = R_.random()
        if k < .3: b.cyl(p+V((0, 0, .35)), p+V((0, 0, 1.75)), .55, "worn", n=12); [b.box(p+V((s_*.35, 0, .17)), (.08, .9, .35), "worn") for s_ in (-1, 1)]
        elif k < .5: b.box(p+V((0, 0, .45)), (1.1, .8, .9), "worn", 0, q.to_quaternion())
        elif k < .75: b.cyl(p, p+V((0, 0, R_.uniform(.8, 1.6))), .11, "worn", n=7)
        else: b.box(p+V((0, 0, .25)), (1.8, .7, .5), mat, 0, q.to_quaternion()); leaves(b, p+V((0, 0, .6)), (.9, .35, .35), 60, R_, .13)
    U, L, N, P = F_[0]
    if near_(c, N):
        for i in range(R_.randrange(1, 3)): u = R_.uniform(.06, .94)*L; b.cyl(P(u, 0, -.12), P(u, h+.3, -.12), .07, "worn", n=6); [b.box(P(u, z, -.07), (.22, .22, .08), "worn") for z in (1.2, h*.6)]
        if R_.random() < .55: u = R_.uniform(.05, .6)*L; awning(b, P, u, min(L-.2, u+R_.uniform(2.2, 4.2)), 2.75, 1.5, R_)
        if R_.random() < .45 and h > 5: washing(b, P(L*.1, h*.62, -.9), P(L*.8, h*.66, -.9), R_); [b.cyl(P(L*s_, h*.62, 0), P(L*s_, h*.62, -1.0), .025, "worn", n=5) for s_ in (.1, .8)]
        if R_.random() < .30: stair(b, c-X*w*.45-Y*(d/2+.65), X, min(h, 3.1), 1.1, 14, mat)
NEARD = 178.; TINT = ("cast4", "cast5", "cast6", "cast7", "cast8", "cast7", "cast4"); LENS = (V((-165, -95, 43)), V((162, 250, -34)).normalized()); NEAR = []
def lived(b, c, w, d, h, X, Y, q, mat, F_, V_, near):  # what thirty years of people do to a cast box
    Q = q.to_quaternion(); Z = V((0, 0, 1)); nz = max(1, round(h/3.0)); top = c+Z*(h-.35); raw = "cast3" if mat != "cast3" else "cast1"; spot = lambda e=.34: top+X*V_.uniform(-e, e)*w+Y*V_.uniform(-e, e)*d
    for i in (0, 3, 1):
        U, L, N, P = F_[i]
        if not near_(c, N): continue
        for f in range(1, nz+1):
            for _ in range(2 if near else 1):
                if V_.random() < .6: patch(b, P, V_.uniform(.12, .88)*L, f*h/nz-V_.uniform(.0, .25), V_.uniform(.3, 1.3), V_.uniform(.15, .42), V_, raw)
        if V_.random() < .5: patch(b, P, V_.uniform(.1, .9)*L, .1, V_.uniform(.6, 1.9), V_.uniform(.3, .75), V_, "cast3", -.02)  # damp
        for f in range(1, nz):  # balconies
            if V_.random() < (.62 if i == 0 else .28) and L > 5: 
                l = V_.uniform(2.2, min(5., L*.6)); s0 = V_.uniform(.06, .94)*(L-l); z = f*h/nz+.12; b.box(P(s0+l/2, z-.08, -.58), (l, 1.2, .17), mat, 0, U.to_track_quat("X", "Z")); m = max(4, int(l/.28))
                if V_.random() < .4: b.box(P(s0+l/2, z+.42, -1.12), (l, .10, .86), mat, 0, U.to_track_quat("X", "Z"))
                else: [b.cyl(P(s0+a, z+.92, -1.12), P(s0+e, z+.92, -1.12), .028, "worn", n=4) for a, e in ((0, l),)]; [b.cyl(P(s0+l*j/m, z, -1.12), P(s0+l*j/m, z+.92, -1.12), .014, "worn", n=3, cap=False) for j in range(m+1)]
                if V_.random() < .55: a = V_.uniform(.05, .5)*l; e = a+V_.uniform(.7, 1.5); b.quad(P(s0+a, z+.96, -1.16), P(s0+min(e, l), z+.96, -1.16), P(s0+min(e, l), z+.96-V_.uniform(.5, .9), -1.18), P(s0+a, z+.05+V_.uniform(0, .3), -1.18), V_.choice(CLOTH+("chalk",)))
                if V_.random() < .4: leaves(b, P(s0+V_.uniform(.2, .8)*l, z+1.0, -1.0), (.5, .3, .3), 26, V_, .15)
        if i and V_.random() < .35: a = V_.uniform(.05, .5)*L; awning(b, P, a, min(L-.2, a+V_.uniform(2, 3.6)), 2.75, 1.4, V_)
    if V_.random() < .20 and h < 8: b.cyl(top+Y*d*.02-X*w*.40, top+Y*d*.02+X*w*V_.uniform(-.05, .40), d*.33, V_.choice((mat, "cast7")), n=18)  # a vault
    for _ in range(V_.choice((0, 1, 1, 2))):  # water on the roof
        p = spot(); g = V_.uniform(.5, .82); m = V_.choice(("rimed", "tankpaint", "worn", "cloth_b", "cast7")); t = V_.uniform(.5, 1.1); [b.cyl(p+X*e*g*.6+Y*k*g*.6, p+X*e*g*.6+Y*k*g*.6+Z*(t+.4), .05, "worn", n=4, cap=False) for e in (-1, 1) for k in (-1, 1)]; b.cyl(p+Z*(t+.35), p+Z*(t+.35+g*2.1), g, m, n=14); b.cyl(p+Z*(t+.35+g*2.1), p+Z*(t+.5+g*2.1), g, m, r2=g*.3, n=14)
    if V_.random() < .42:  # shade to sit under
        p = spot(.2); a, e = V_.uniform(1.5, 2.4), V_.uniform(1.2, 2.); H = V_.uniform(1.9, 2.4)+.35; G = lambda i, j: p+X*a*(i-1)+Y*e*(j-1)+Z*(H-(.22 if i == 1 and j == 1 else .10 if i == 1 or j == 1 else 0)); m = V_.choice(CLOTH+("chalk", "chalk", "wood")); [b.cyl(p+X*a*i+Y*e*j, p+X*a*i+Y*e*j+Z*H, .035, "wood", n=4, cap=False) for i in (-1, 1) for j in (-1, 1)]; [b.quad(G(i, j), G(i+1, j), G(i+1, j+1), G(i, j+1), m) for i in (0, 1) for j in (0, 1)]
    if V_.random() < .45:
        k = V_.choice((-.28, .28)); p0, p1 = top+X*-w*.40+Y*d*k, top+X*w*.40+Y*d*k; [b.cyl(p, p+Z*2.35, .035, "worn", n=4, cap=False) for p in (p0, p1)]; washing(b, p0+Z*2.3, p1+Z*2.3, V_)
    for _ in range(3): p = spot(.40); n = 9; kk = [V_.uniform(.6, 1.2) for _ in range(n)]; g = V_.uniform(.5, 1.7); b.put([p+Z*.02+X*math.cos(j*math.tau/n)*g*kk[j]+Y*math.sin(j*math.tau/n)*g*kk[j]*.7 for j in range(n)], [list(range(n))], V_.choice(("cast3", "cast0", "cast2", "soil")))  # tar, puddles that dried, repairs
    if V_.random() < .35: p = spot(.4); b.cyl(p, p+Z*3.4, .03, "worn", n=4, cap=False); [b.box(p+Z*(2.5+.35*j), (1.1-.2*j, .03, .03), "worn", 0, Q) for j in range(3)]
    if near:  # near enough to see that no edge is straight any more: the corners are knocked, the parapet is broken and patched
        for i in range(4):
            U, L, N, P = F_[i]; z = V_.uniform(0, .3)
            while z < h+.3:
                l = V_.uniform(.18, .75)
                if V_.random() < .72:
                    for e, g in ((0, V_.uniform(.05, .34)), (L, -V_.uniform(.05, .34))): k = V_.uniform(.3, 1.1); b.put([P(e, z, -.016), P(e+g, z+.06, -.016), P(e+g*k, z+l*.5, -.016), P(e+g*V_.uniform(.2, .8), z+l*.9, -.016), P(e, z+l, -.016)], [[0, 1, 2, 3, 4] if e == 0 else [4, 3, 2, 1, 0]], raw)
                z += l
            for _ in range(int(L*1.1)): a = V_.uniform(.02, .96)*L; b.box(P(a, h+V_.uniform(.50, .60), .2), (V_.uniform(.12, .7), .44, V_.uniform(.05, .16)), V_.choice((raw, mat, mat)), 0, U.to_track_quat("X", "Z"))
            if near_(c, N): [patch(b, P, V_.uniform(.05, .95)*L, V_.choice((h-.1, h*.5, .4)), V_.uniform(.1, .5), V_.uniform(.08, .3), V_, V_.choice((raw, "cast1", mat))) for _ in range(5)]
def leaves(b, c, r, n, R_, s=.16, mats=("leaf", "leaf", "leaf2", "leaf3")):  # single leaves and sprays, turned every way: a crown is mostly gaps
    c = V(c); by = {m: ([], []) for m in set(mats)}
    for i in range(n):
        d = V((R_.gauss(0, 1), R_.gauss(0, 1), R_.gauss(0, 1))).normalized()*(R_.random()**.42); p = c+V((d.x*r[0], d.y*r[1], d.z*r[2])); a = V((R_.gauss(0, 1), R_.gauss(0, 1), R_.gauss(0, .5))).normalized(); q = a.cross(V((R_.gauss(0, .5), R_.gauss(0, .5), 1))).normalized(); g = s*R_.uniform(.6, 1.5); v, f = by[R_.choice(mats)]; k = len(v); v += [p-a*g, p+q*g*.55-V((0, 0, g*.2)), p+a*g-V((0, 0, g*.45)), p-q*g*.55-V((0, 0, g*.2))]; f.append([k, k+1, k+2, k+3])
    for m, (v, f) in by.items():
        if f: b.put(v, f, m)
def tree(b, c, R_):
    c = V(c); H = R_.uniform(4.5, 8.5); kind = R_.random(); lean = V((R_.gauss(0, .06), R_.gauss(0, .06), 0)); m = c+lean*H*.4+V((0, 0, H*.42)); b.cyl(c, m, .17, "wood", r2=.11, n=7); mats = R_.choice((("leaf", "leaf2", "leaf3"), ("leaf", "leaf", "leaf3"), ("leaf2", "leaf2", "leaf"), ("leaf3", "leaf", "leaf3")))
    if kind < .25: leaves(b, m+V((0, 0, H*.32)), (H*.14, H*.14, H*.42), 420, R_, .28, mats); b.cyl(m, m+V((0, 0, H*.4)), .1, "wood", r2=.03, n=5); return
    for i in range(R_.randrange(5, 9)):
        a = R_.random()*math.tau; e = m+V((math.cos(a)*H*R_.uniform(.12, .30), math.sin(a)*H*R_.uniform(.12, .30), H*R_.uniform(.08, .44))); b.cyl(m-V((0, 0, R_.random()*.5)), e, .07, "wood", r2=.03, n=5, cap=False); s = H*R_.uniform(.15, .22); leaves(b, e, (s, s, s*.72), 125, R_, .30, mats)
def dome(b, c, r, R_, lit=.35):  # a printed hall: a drum with deep openings, a shell cast in lifts, ribs, a lantern
    c = V(c); n = 26
    for i in range(n): a = i*math.tau/n; p, q = c+V((math.cos(a)*r, math.sin(a)*r, 0)), c+V((math.cos(a+math.tau/n)*r, math.sin(a+math.tau/n)*r, 0)); wall(b, p, q-p, (q-p).length, r*.27, 1, R_, "cast2", lit, door=i % 5 == 0, batter=0)
    m = 11; v = []
    for j in range(m+1):
        for s_ in ((0,) if j in (0, m) else (0, 1)): t = j*math.pi/2/m*.94; g = r*(1.03-.012*s_); v += [c+V((math.cos(i*math.tau/64)*g*math.cos(t), math.sin(i*math.tau/64)*g*math.cos(t), r*.27+r*.60*math.sin(t))) for i in range(64)]
    k = len(v)//64; b.put(v, [[j*64+i, j*64+(i+1) % 64, (j+1)*64+(i+1) % 64, (j+1)*64+i] for j in range(k-1) for i in range(64)], "cast2")
    for i in range(13): a = i*math.tau/13; P = [c+V((math.cos(a)*r*1.035*math.cos(t), math.sin(a)*r*1.035*math.cos(t), r*.27+r*.615*math.sin(t))) for t in [k_*math.pi/2/9 for k_ in range(9)]]; [b.box((p+q)/2, ((q-p).length+.1, .45, .35), "cast3", 0, (q-p).to_track_quat("X", "Z")) for p, q in zip(P, P[1:])]
    b.cyl(c+V((0, 0, r*.84)), c+V((0, 0, r*1.0)), r*.13, "worn", n=16); b.cyl(c+V((0, 0, r*.89)), c+V((0, 0, r*.95)), r*.134, "pane", n=16)
def city(real, far_=False):  # built twice from the same throw of the dice: what the light can reach, and the terraces above it, which need no shadows
    none = Many_(); b = real
    U_ = random.Random(77); R_ = random.Random(12); lamp = lambda p, h=5.0: (b.cyl(p, V(p)+V((0, 0, h)), .06, "worn", n=6), b.box(V(p)+V((0, 0, h)), (.7, .28, .10), "pane", 0))
    lo, hi = math.radians(28), math.radians(140); TONE = ("cast1", "cast0", "cast2", "cast0", "cast3", "cast1", "cast2"); OTHER = ("cast0", "cast2", "cast3", "cast1", "cast0", "cast3", "cast1")
    for k in range(TERR):  # each terrace: homes cut into its face, a street along its edge, houses standing on it. The stone came from the same cut, so each terrace keeps to its own
        b = real if (k > 3) == far_ else none; r0 = FLOOR+STEP*k; z0 = RISE*k; z1 = z0+RISE; a = lo; far = k > 3; tone = lambda: TONE[k] if R_.random() < .8 else OTHER[k]
        while a < hi:
            w = R_.uniform(8, 13); da = w/r0; m = a+da/2; q = Matrix.Rotation(m-math.pi/2, 3, "Z"); X, Y = q @ V((1, 0, 0)), q @ V((0, 1, 0)); Q = q.to_quaternion(); c = at(r0-.6, m, z0); mt = tone()
            if R_.random() < .85:
                N, P = wall(b, c-X*w/2, X, w, RISE, 3, R_, mt, .22, False, True, .012, 2.6 if not far else 3.4)
                for f in (1, 2):
                    if R_.random() < .75: s = R_.uniform(.0, .3)*w; l = R_.uniform(.45, .7)*w; b.box(P(s+l/2, f*3.0-.05, -.55), (l, 1.2, .20), mt, 0, Q); b.box(P(s+l/2, f*3.0+.95, -1.1), (l, .04, .05), "worn", 0, Q); [b.cyl(P(s+l*i/6, f*3.0, -1.1), P(s+l*i/6, f*3.0+.95, -1.1), .02, "worn", n=4, cap=False) for i in range(7)] if not far else 0; R_.random() < .35 and not far and washing(b, P(s+.2, f*3.0+1.95, -1.0), P(s+l-.2, f*3.0+1.9, -1.0), R_)
                if not far and R_.random() < .5: u = R_.uniform(0, .5)*w; awning(b, P, u, u+R_.uniform(2.4, 4), 2.8, 1.7, R_)
                if not far and R_.random() < .6: u = R_.random()*w; b.cyl(P(u, 0, -.12), P(u, RISE, -.12), .08, "worn", n=6)
            else: stair(b, c-X*w*.36-Y*1.1, X, RISE, 2.2, 24, mt); b.box(c+V((0, 0, RISE/2)), (w, .8, RISE), mt, 0, Q)
            for j in range(3): b.box(at(r0+.2, m, z1+.45)+X*(j-1)*w/3, (w/3+.02, .5, .9+.14*(R_.random()-.5)), mt, 0, Q)
            b.box(at(r0+3.4, m, z1+.05), (w+.1, 5.4, .10), "paving", 0, Q); b.box(at(r0+6.3, m, z1+.10), (w+.1, .5, .20), mt, 0, Q); a += da
        a = lo+.02
        while a < hi-.03:
            w, d, h = R_.uniform(7, 14), R_.uniform(7, 10), R_.choice((3.2, 5.9, 5.9, 8.6)); r = r0+13.0+R_.uniform(-1.5, 1.5); m = a+w/2/r
            if R_.random() < .90: house(b, at(r, m, z1), w, d, h, m-math.pi/2+R_.gauss(0, .05), R_, tone(), .20) if not far else (house(b, at(r, m, z1), w, d, h, m-math.pi/2, R_, tone(), .20, True), [b.box(at(r-d/2-.02+.02*2, m, z1+zz)+(Matrix.Rotation(m-math.pi/2, 3, "Z") @ V((x, -.05, 0))), (1.0, .10, 1.2), "pane" if R_.random() < .22 else "glass", 0, Matrix.Rotation(m-math.pi/2, 3, "Z").to_quaternion()) for zz in ([1.7, 4.6, 7.4][:max(1, round(h/3))]) for x in np.arange(-w/2+1.6, w/2-1, 2.6) if R_.random() < .8])
            elif not far: tree(b, at(r-3, m, z1), R_)
            a += (w+R_.uniform(1.5, 6))/r
        for i in range(40 if not far else 26): m = lo+(hi-lo)*(i+.5)/(40 if not far else 26); lamp(at(r0+1.4, m, z1))
        if not far:
            for i in range(24): person(b, at(r0+R_.uniform(1.6, 5.4), R_.uniform(lo, hi), z1+.1), R_)
    b = none if far_ else real
    for a in (48, 76, 104, 132):  # streets from the park to the terraces
        a = math.radians(a); q = Matrix.Rotation(a, 3, "Z").to_quaternion(); b.box(at(196, a, .10), (68, 7, .16), "paving", 0, q); [b.box(at(196, a, .14)+(q @ V((0, s*3.8, 0))), (68, .5, .24), "cast0", 0, q) for s in (-1, 1)]; [lamp(at(166+i*12, a, .1)+(q @ V((0, 4.4, 0)))) for i in range(6)]
    for i in range(120): a, c = lo+(hi-lo)*i/120, lo+(hi-lo)*(i+1)/120; m = (a+c)/2; q = Matrix.Rotation(m-math.pi/2, 3, "Z").to_quaternion(); b.box(at(222, m, .12), (222*(c-a)+.3, 8, .20), "paving", 0, q); [b.box(at(222+s*.72, m, .27), (222*(c-a)+.1, .09, .10), "worn", 0, q) for s in (-1, 1)]
    for i in range(3): m = math.radians(84)-i*.057; q = Matrix.Rotation(m-math.pi/2, 3, "Z").to_quaternion(); c = at(222, m, 1.9); b.box(c, (12, 2.7, 2.6), "chalk", .35, q); b.box(c+V((0, 0, 1.4)), (11.4, 2.2, .3), "worn", 0, q); [b.box(c+(q @ V((x, -1.36, .35))), (1.5, .06, 1.0), "pane", 0, q) for x in (-4.6, -2.8, -1, .8, 2.6, 4.4)]; b.box(c+V((0, 0, -1.05)), (12.05, 2.75, .35), "cloth_a", .05, q)
    dome(b, (-92, 166, 0), 19, R_); dome(b, (104, 164, 0), 16, R_); dome(b, (56, 200, 0), 9, R_)
    keep = lambda x, y: (abs(x) < 58 and 90 < y < 166) or any(math.hypot(x-u, y-v) < g for u, v, g in ((-92, 166, 23), (104, 164, 20), (56, 200, 12))) or any(abs(x*math.sin(t)-y*math.cos(t)) < 5 and math.hypot(x, y) > 164 for t in map(math.radians, (48, 76, 104, 132)))
    for r in (204, 183, 160, 138, 116, 95, 74):  # the old town on the floor: rows with lanes between, broken by yards with a tree in them
        a = math.radians(8)
        while a < math.radians(172):
            w, d, h = R_.uniform(9, 16), R_.uniform(8, 11), R_.choice((3.2, 5.9, 5.9, 8.6)); m = a+w/2/r; p = at(r+R_.uniform(-1.8, 1.8), m)
            if not any(keep(*(p+at(w*.45, m+math.pi/2*q_)).xy) for q_ in (-1, 0, 1)): house(b, p, w, d, h, m-math.pi/2+R_.gauss(0, .07), R_, R_.choice(("cast0", "cast1", "cast2", "cast0")), .22) if R_.random() < .84 else [tree(b, p+V((R_.uniform(-4, 4), R_.uniform(-3, 3), 0)), R_) for _ in range(2)]
            if R_.random() < .5: q_ = at(r-9.5, m); keep(*q_.xy) or person(b, q_, R_)
            a += (w+R_.uniform(1.2, 5))/r
        for i in range(110):  # its lane, and what people grow and wall in behind
            m = math.radians(8+164*(i+.5)/110); q_ = at(r-9.6, m); k = Matrix.Rotation(m-math.pi/2, 3, "Z").to_quaternion(); L = r*math.radians(164)/110
            if keep(*q_.xy) or (abs(q_.x) < 74 and q_.y < 172): continue
            b.box(q_+V((0, 0, .06)), (L+.1, 3.4, .12), "paving", 0, k)
            if R_.random() < .30: o = at(r+6.6, m); b.box(o+V((0, 0, .5)), (L, .35, 1.0), "cast1", 0, k)
            if R_.random() < .22: o = at(r+4.4+R_.random(), m, .15); b.box(o, (min(L*.8, 5), 2.2, .5), "soil", 0, k); [leaves(b, o+(k @ V((0, y_, .4))), (min(L*.35, 2.2), .22, .22), 36, R_, .21, ("leaf3", "leaf2", "leaf")) for y_ in (-.7, 0, .7)]
        if r > 160: [keep(*at(r-10, math.radians(20+i*6.5)).xy) or lamp(at(r-10, math.radians(20+i*6.5))) for i in range(22)]
    for x, y in ((-50, 172), (-24, 176), (10, 176), (34, 173)): tree(b, (x, y, 0), R_)
    # the park: lawns and beds behind low walls, a round pool, paths, benches, big trees; and in front of it the square, with a market
    gx, gy = 0, 142; b.box((gx, gy, .06), (96, 38, .20), "sandpath", 0); pool = V((gx+4, gy, 0)); b.cyl(pool, pool+V((0, 0, .62)), 6.4, "cast2", n=48); b.cyl(pool+V((0, 0, .5)), pool+V((0, 0, .635)), 5.7, "glass", n=48); b.cyl(pool, pool+V((0, 0, 1.6)), .5, "cast2", r2=.3, n=12); b.cyl(pool+V((0, 0, 1.5)), pool+V((0, 0, 1.75)), 1.5, "cast2", n=20)
    for x0, x1, s in [(-46, -26, -1), (-23, -5, -1), (13, 29, -1), (32, 46, -1), (-46, -30, 1), (-27, -5, 1), (13, 34, 1), (37, 46, 1)]:
        cx, wx, cy = (x0+x1)/2, x1-x0, gy+s*10.6; b.box((gx+cx, cy, .35), (wx, 13.6, .6), "cast2", 0); b.box((gx+cx, cy, .62), (wx-.8, 12.8, .16), "grass", 0)
        for i in range(int(wx*11)): px, py = (R_.random()-.5)*(wx-1.2), (R_.random()-.5)*12.2; leaves(b, (gx+cx+px, cy+py, .72), (.8, .8, .06), 6, R_, .13, ("leaf3", "leaf2", "leaf"))
        for i in range(int(wx/2.2)): px = (R_.random()-.5)*(wx-2); leaves(b, (gx+cx+px, cy-s*(4.9+R_.random()), 1.0), (1.0, .6, .40), 70, R_, .20, R_.choice((("leaf", "leaf3"), ("leaf2", "leaf"), ("leaf", "leaf", "leaf2", "cloth_a"), ("leaf3", "leaf2", "chalk"))))
        for i in range(int(wx*1.5)): b.round((gx+cx+(U_.random()-.5)*(wx-3.4), cy+(U_.random()-.5)*10.4, .702), U_.uniform(.5, 1.9), U_.choice(("soil", "sandpath", "soil", "leaf2")), (1, U_.uniform(.4, .9), .012), 10, 0., lambda: U_.uniform(.72, 1.18))  # bare where people sit and cut across; thin where the lamps do not reach
        b.box((gx+cx+U_.uniform(-2, 2), cy, .705), (.7, 12.6, .02), "soil", 0, Matrix.Rotation(U_.uniform(-.5, .5), 3, "Z").to_quaternion())
        for i in range(max(2, int(wx/5.2))): tree(b, (gx+x0+(i+.5)*wx/max(2, int(wx/5.2))+R_.gauss(0, .8), cy+R_.uniform(-4, 4), .6), R_)
    for i in range(12): x = -44+i*8; s = 1 if i % 2 else -1; b.box((gx+x, gy+s*2.4, .62), (1.8, .5, .07), "wood", 0); [b.box((gx+x+e*.7, gy+s*2.4, .36), (.10, .42, .46), "cast1", 0) for e in (-1, 1)]
    for i in range(70): u = gx+R_.uniform(-44, 44); abs(u-pool.x) < 8 or person(b, (u, gy+R_.uniform(-2.6, 2.6), .16), R_)
    b.box((gx, gy-33, .08), (112, 27, .16), "paving", 0); [b.box((gx+x, gy-33, .165), (.10, 27, .02), "cast1", 0) for x in range(-54, 55, 6)]; [b.box((gx, gy-33+y, .165), (112, .10, .02), "cast1", 0) for y in (-12, -6, 0, 6, 12)]
    stain = lambda x, y, z, r: b.round((x, y, z), r, U_.choice(("cast3", "cast1", "cast1", "soil", "sandpath")), (1, U_.uniform(.25, .8), .004), 9, 0., lambda: U_.uniform(.7, 1.25))  # what use leaves on a street: damp, spilt grit, the tracks people take
    for i in range(170): stain(gx+U_.uniform(-54, 54), gy-33+U_.uniform(-13, 13), .166, U_.uniform(.4, 2.6))
    for i in range(520):
        r, m = U_.choice((213, 194, 174, 151, 129, 107, 86, 222, 219)), math.radians(U_.uniform(10, 170)); q_ = at(r+U_.uniform(-2, 1.4), m); keep(*q_.xy) or stain(q_.x, q_.y, .125 if r < 215 else .225, U_.uniform(.3, 1.8))
    for i in range(110):  # handcarts, crates, drums and bundles left where somebody will want them
        r, m = U_.choice((213, 194, 174, 151, 129, 107)), math.radians(U_.uniform(12, 168)); q_ = at(r+U_.uniform(-2.2, 1.8), m, .12); k = Matrix.Rotation(U_.uniform(0, 3), 3, "Z").to_quaternion(); h = U_.uniform(.35, .9)
        if keep(*q_.xy): continue
        [b.box(q_+V((U_.uniform(-.8, .8), U_.uniform(-.5, .5), h*(j+.5))), (U_.uniform(.5, 1.1), U_.uniform(.4, .8), h), U_.choice(("wood", "worn", "cast3", "cloth_b", "cloth_d")), 0, k) for j in range(U_.choice((1, 1, 2)))]
    for i in range(9):  # stalls
        x = gx-46+i*9.5+R_.uniform(-1, 1); y = gy-25+R_.uniform(-.8, .8)-(5 if i % 3 == 1 else 0); m = R_.choice(CLOTH); [b.cyl((x+sx*1.7, y+sy*1.2, .1), (x+sx*1.7, y+sy*1.2, 2.5+.3*sy), .04, "wood", n=5) for sx in (-1, 1) for sy in (-1, 1)]; n = 6
        for j in range(n): u0, u1 = -2+4*j/n, -2+4*(j+1)/n; g = lambda u, yy: V((x+u, y+yy, 2.55+.25*yy/1.2-.10*math.cos(u*math.pi*.9)*(abs(yy) < .1))); b.quad(g(u0, -1.5), g(u1, -1.5), g(u1, 1.5), g(u0, 1.5), m if j % 2 else "chalk"); b.quad(g(u0, -1.5), g(u1, -1.5), g(u1, -1.5)-V((0, 0, .28)), g(u0, -1.5)-V((0, 0, .28)), m if j % 2 else "chalk")
        b.box((x, y, .55), (3.2, 1.0, .85), "wood", 0); leaves(b, (x, y, 1.05), (1.3, .35, .10), 60, R_, .12, ("leaf", "cloth_a", "hazard", "leaf2", "cloth_b")); [person(b, (x+R_.uniform(-2.4, 2.4), y-1.4-R_.random()*1.4, .16), R_) for _ in range(R_.randrange(2, 5))]
    for i in range(70): person(b, (gx+R_.gauss(0, 27), gy-31+R_.gauss(0, 5), .17), R_)
    for x in range(-48, 49, 16): lamp((gx+x, gy-45, .1)); lamp((gx+x, gy-20.6, .1))
    for i in range(5): x = -40+i*20; b.box((gx+x, gy-40, .45), (4.4, 1.5, .8), "cast2", 0); tree(b, (gx+x, gy-40, .7), R_)
# ---- the claim, what it does, and the street the light comes down into
def lay(b, v, f, mats, M=None):  # a mesh made elsewhere: points, triangles, a finish for each
    vs = [b.bm.verts.new((M @ V(p)) if M else V(p)) for p in v]
    for q, m in zip(f, mats):
        try: g = b.bm.faces.new([vs[i] for i in q]); g.material_index = b.slot(m); g.smooth = True
        except ValueError: pass
def folk(b, name, M, dress):
    z = np.load(ROOT/"assets/src/folk.npz"); n = [str(q) for q in z["names"]]; lay(b, z[name+"_v"].tolist(), z[name+"_f"].tolist(), [dress[n[i]] for i in z[name+"_m"]], M)
def dented(b, P, n, m, mat, amp, seed):  # a pressed panel: P(u, v) gives the place, and years of loading have knocked it about
    k = b.slot(mat); G = [[b.bm.verts.new(V(P(i/n, j/m))) for j in range(m+1)] for i in range(n+1)]; F_ = []
    for i in range(n):
        for j in range(m): f = b.bm.faces.new((G[i][j], G[i+1][j], G[i+1][j+1], G[i][j+1])); f.material_index = k; f.smooth = True; F_.append(f)
    b.bm.normal_update()
    for i in range(1, n):
        for j in range(1, m): v = G[i][j]; q = noise.noise(v.co*3.1+V((seed, 0, 0)))*.6+noise.noise(v.co*7.7+V((0, seed, 0)))*.4; v.co += v.normal*amp*q*min(1, 5*min(i/n, 1-i/n, j/m, 1-j/m))
    return F_
def bolts(b, c, ax, r, n, s, mat="worn", h=.02):  # a ring of them
    c, ax = V(c), V(ax).normalized(); q = ax.to_track_quat("Z", "Y"); [b.cyl(c+q @ V((math.cos(i*math.tau/n)*r, math.sin(i*math.tau/n)*r, 0)), c+q @ V((math.cos(i*math.tau/n)*r, math.sin(i*math.tau/n)*r, h)), s, mat, n=6) for i in range(n)]
def flange(b, c, ax, r, mat="worn", t=.03, n=12): c, ax = V(c), V(ax).normalized(); b.cyl(c-ax*t*1.05, c-ax*.002, r, mat, n=40); b.cyl(c+ax*.002, c+ax*t*1.05, r, mat, n=40); bolts(b, c+ax*t, ax, r*.82, n, r*.075, mat, .022); bolts(b, c-ax*t, -ax, r*.82, n, r*.075, mat, .022)
def ringof(b, c, ax, r, s, mat, n=36): q = V(ax).to_track_quat("Z", "Y"); c = V(c); P = [c+q @ V((math.cos(i*math.tau/n)*r, math.sin(i*math.tau/n)*r, 0)) for i in range(n)]; [b.cyl(P[i], P[(i+1) % n], s, mat, n=10, cap=False) for i in range(n)]
GAUGE = (-.02, -1.32); LOW, HIGH = .82, 1.98  # the glass on the city's tank, seen from -Y
@model
def HoldTank(b):  # a tank in the city's water room. It has stood empty long enough for people to write on it. Origin on the floor under the middle of the tank
    r = 1.18; b.cyl((0, 0, .10), (0, 0, 3.6), r, "tankpaint", n=96, cap=False); b.cyl((0, 0, -.02), (0, 0, .12), r+.10, "plaster", n=64)
    for z in (.16, 1.02, 1.95, 2.88): b.cyl((0, 0, z-.012), (0, 0, z+.012), r+.004, "tankpaint", n=96); [ringof(b, (0, 0, z+e), (0, 0, 1), r+.003, .006, "tankpaint", 96) for e in (-.016, .016)]
    [b.cyl((math.cos(a)*(r+.002), math.sin(a)*(r+.002), z0), (math.cos(a)*(r+.002), math.sin(a)*(r+.002), z1), .006, "tankpaint", n=8) for a, z0, z1 in ((-1.95, .16, 1.02), (-1.12, 1.02, 1.95), (-2.1, 1.95, 2.88), (-1.0, .16, 1.02))]
    gx, gy = GAUGE; b.box((gx, gy+.052, (LOW+HIGH)/2), (.30, .012, HIGH-LOW+.10), "enamel", .004)  # the plate behind the glass, with its marks
    for i in range(21): z = LOW+.05+(HIGH-LOW-.10)*i/20; w = .050 if i % 10 == 0 else .036 if i % 2 == 0 else .022; b.box((gx+.138-w/2, gy+.045, z), (w, .003, .0045 if i % 10 else .007), "strap", 0)
    [b.text(t, (gx+.106, gy+.0445, LOW+.05+(HIGH-LOW-.10)*k+.024), .036, (1, 0, 0), (0, 0, 1), "strap") for t, k in (("25", .25), ("50", .5), ("75", .75))]
    for z in (LOW-.045, HIGH+.045):  # the cocks at each end of the glass, and the pipes back to the tank
        b.cyl((gx, gy, z-.035), (gx, gy, z+.035), .046, "brass", n=6); b.cyl((gx, gy, z-.058), (gx, gy, z+.058), .034, "brass", n=24); b.cyl((gx, gy, z), (gx, -r+.02, z), .021, "brass", n=20); b.cyl((gx, -r-.012, z), (gx, -r+.01, z), .060, "brass", n=24); bolts(b, (gx, -r-.012, z), (0, -1, 0), .044, 4, .007, "worn", .008); b.cyl((gx, gy, z), (gx-.10, gy, z), .017, "brass", n=16); b.cyl((gx-.10, gy-.006, z), (gx-.10, gy-.006, z+(.075 if z < 1.4 else .075)), .008, "worn", n=10); b.ball((gx-.10, gy-.006, z+.085), .015, "red_")
    b.cyl((gx, gy, LOW-.045), (gx, gy, LOW-.19), .013, "brass", n=16); b.cyl((gx, gy, LOW-.19), (gx, gy, LOW-.21), .020, "brass", n=6)
    for s in (-1, 1): b.cyl((gx+s*.058, gy-.018, LOW-.01), (gx+s*.058, gy-.018, HIGH+.01), .0055, "worn", n=10)  # rods that keep elbows off the glass
    def onto(t, ang, z, size, mat, slant=0):  # stencilled round the curve, letter by letter
        w = size*.70
        for i, ch in enumerate(t): a = ang+(i-(len(t)-1)/2)*w/r; x = V((-math.sin(a), math.cos(a), slant)).normalized(); b.text(ch, V((math.cos(a), math.sin(a), 0))*(r+.001)+V((0, 0, z+slant*(i*w))), size, x, V((0, 0, 1)), mat) if ch != " " else 0
    onto("CITY MAINS", -math.pi/2+.62, 1.56, .135, "chalk"); onto("1", -math.pi/2+.62, 1.33, .20, "chalk")
    ix = -.86; p = V((ix, -1.02, 0))  # the main that fills it: comes up from the floor cold enough to grow frost, and goes in at the shoulder
    b.pipe([(ix, -1.38, -.02), (ix, -1.38, 2.42), (ix*.80, -.80, 2.42)], .085, "rimed", False); [flange(b, (ix, -1.38, z), (0, 0, 1), .155, "worn", .022, 10) for z in (.52, 2.06)]; b.cyl((ix, -1.38, .86), (ix, -1.38, 1.20), .118, "worn", n=32); [b.cyl((ix, -1.38, z-.012), (ix, -1.38, z+.012), .135, "worn", n=32) for z in (.86, 1.20)]; b.cyl((ix, -1.38, 1.03), (ix, -1.60, 1.03), .042, "worn", n=20); ringof(b, (ix, -1.60, 1.03), (0, 1, 0), .125, .012, "hazard", 40); [b.cyl((ix, -1.60, 1.03), (ix+math.cos(a)*.125, -1.60, 1.03+math.sin(a)*.125), .009, "hazard", n=8) for a in (.4, 2.5, 4.6)]; b.cyl((ix, -1.62, 1.03), (ix, -1.585, 1.03), .024, "worn", n=6)
    b.box((ix, -1.24, 1.62), (.20, .16, .022), "worn", .004); b.cyl((ix, -1.38, 1.605), (ix, -1.38, 1.635), .100, "worn", n=32)
    # the room: cast walls that have sweated for sixty years, a conduit, the next tank along
    b.box((0, 1.9, 2.0), (12, .3, 4.4), "plaster", 0); b.box((-3.6, 0, 2.0), (.3, 8, 4.4), "plaster", 0); b.box((0, -1.4, -.08), (12, 8, .12), "plaster", 0); b.cyl((3.1, .3, .10), (3.1, .3, 3.6), r, "tankpaint", n=72, cap=False); [ringof(b, (3.1, .3, z), (0, 0, 1), r+.004, .010, "tankpaint", 72) for z in (.16, 1.02, 1.95, 2.88)]
    for x, rr in ((-2.45, .07), (-2.22, .035), (-2.10, .022)): b.cyl((x, 1.62, -.02), (x, 1.62, 4), rr, "worn", n=20); [b.box((x, 1.70, z), (rr*2.8, .14, .03), "worn", .004) for z in (.8, 2.3)]
    # what somebody chalked up each time it was dipped and found dry
    for i in range(5): z = 1.12-.0*i; a = -math.pi/2+.30+i*.026; q = V((math.cos(a), math.sin(a), 0))*(r+.002); b.cyl(q+V((0, 0, 1.05)), q+V((.004*(i % 3-1), 0, 1.13)), .0018, "chalk", n=5)
@model
def HoldWater(b):  # one metre of water, standing in the glass
    b.cyl((0, 0, 0), (0, 0, .996), .0215, "gaugewater", n=40); b.cyl((0, 0, .990), (0, 0, 1), .0222, "enamel", n=40)
@model
def HoldGlass(b): b.cyl((0, 0, LOW-.02), (0, 0, HIGH+.02), .0265, "gaugeglass", n=48, cap=False)
from mathutils import Euler
from mathutils import Euler
from mathutils import Euler
from mathutils import Euler
from mathutils import Euler
from mathutils import Euler
from mathutils import Euler
from mathutils import Euler
from mathutils import Euler
from mathutils import Euler
from mathutils import Euler
VA = V((0, 0, .80)); VG = V((.0, -.66, 0)); VGZ = .56  # the pipe's middle at the valve; the gauge stands on the pipe this far along it, its dial this far above the pipe's middle
def oval(b, c0, c1, rx, ry, mat, n=48, rx2=None, ry2=None, cap=True):  # an oval drum standing on Z, or a taper from one oval to another
    c0, c1 = V(c0), V(c1); k = b.slot(mat); R0 = [b.bm.verts.new(c0+V((math.cos(i*math.tau/n)*rx, math.sin(i*math.tau/n)*ry, 0))) for i in range(n)]; R1 = [b.bm.verts.new(c1+V((math.cos(i*math.tau/n)*(rx if rx2 is None else rx2), math.sin(i*math.tau/n)*(ry if ry2 is None else ry2), 0))) for i in range(n)]
    for i in range(n): f = b.bm.faces.new((R0[i], R0[(i+1) % n], R1[(i+1) % n], R1[i])); f.material_index = k; f.smooth = True
    if cap:
        for q in (R0[::-1], R1): f = b.bm.faces.new(q); f.material_index = k
def hose_(b, P, r, mat, n=10, seg=8):  # one skin through these points, bending smoothly
    P = [V(p) for p in P]; Q = [P[0]]+P+[P[-1]]; S_ = []
    for i in range(1, len(Q)-2):
        for j in range(seg): t = j/seg; S_.append(.5*((2*Q[i])+(-Q[i-1]+Q[i+1])*t+(2*Q[i-1]-5*Q[i]+4*Q[i+1]-Q[i+2])*t*t+(-Q[i-1]+3*Q[i]-3*Q[i+1]+Q[i+2])*t**3))
    S_.append(P[-1]); k = b.slot(mat); rings = []; up = V((0, 0, 1))
    for i, p in enumerate(S_):
        d = (S_[min(i+1, len(S_)-1)]-S_[max(i-1, 0)]).normalized(); x = d.cross(up if abs(d.z) < .95 else V((1, 0, 0))).normalized(); y = d.cross(x); rings.append([b.bm.verts.new(p+(x*math.cos(a*math.tau/n)+y*math.sin(a*math.tau/n))*r) for a in range(n)])
    for a, c in zip(rings, rings[1:]):
        for i in range(n): f = b.bm.faces.new((a[i], a[(i+1) % n], c[(i+1) % n], c[i])); f.material_index = k; f.smooth = True
def bar_(b, p0, p1, w, t, mat, side=(1, 0, 0), bev=.004):  # a flat bar from p0 to p1: w across (along side), t thick
    p0, p1 = V(p0), V(p1); d = p1-p0; z = d.normalized(); x = (V(side)-z*V(side).dot(z)).normalized(); y = z.cross(x); M = Matrix((x, y, z)).transposed().to_4x4(); M.translation = (p0+p1)/2; g = bmesh.ops.create_cube(b.bm, size=1)["verts"]; bmesh.ops.transform(b.bm, matrix=M @ Matrix.Diagonal((w, t, d.length, 1)), verts=g); b.add(g, mat)
    if bev and min(w, t) > bev*2.2:
        k = b.slot(mat)
        for f in bmesh.ops.bevel(b.bm, geom=list({e for v in g for e in v.link_edges}), offset=bev, segments=1, affect="EDGES")["faces"]: f.material_index = k
def letter(b, t, p, size, x, y, mat="strap"):  # paint a millimetre thick. The yard's stencil is a flat sheet four millimetres off the surface: close to, that shows as a second, shadowed line, and a flat sheet has no outside, so tidying the normals can turn it to face the wall, where the engine does not draw it
    c = bpy.data.curves.new("t", "FONT"); c.body = t; c.size = size; c.align_x = "CENTER"; c.align_y = "CENTER"; c.resolution_u = 3; c.extrude = .0005; o = bpy.data.objects.new("t", c); sc.collection.objects.link(o); g = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); p, x, y = V(p), V(x).normalized(), V(y).normalized(); n = x.cross(y)
    v = [b.bm.verts.new(p+x*q.co.x+y*q.co.y+n*(q.co.z+.0007)) for q in g.vertices]; k = b.slot(mat)
    for f in g.polygons:
        try: b.bm.faces.new([v[i] for i in f.vertices]).material_index = k
        except ValueError: pass
    bmesh.ops.remove_doubles(b.bm, verts=v, dist=.00002); bpy.data.objects.remove(o); bpy.data.curves.remove(c)  # welded into closed letters, which have an outside
def stud(b, p, ax, r, L, mat="bare"):  # a stud with a nut and a washer on it; p is where it comes out of the face, ax the way it points
    p, ax = V(p), V(ax).normalized(); b.cyl(p, p+ax*r*.5, r*2.0, mat, n=14); b.cyl(p+ax*r*.5, p+ax*r*2.2, r*1.72, mat, n=6); b.cyl(p+ax*r*2.2, p+ax*L, r, mat, n=10)
def joint(b, c, ax, r, n, sr, t=.028, mat="tankpaint", mat2="worn"):  # two flanges bolted face to face with a gasket's width between them; studs stand out of both sides
    c, ax = V(c), V(ax).normalized(); q = ax.to_track_quat("Z", "Y"); b.cyl(c-ax*t, c-ax*.0015, r, mat, n=56); b.cyl(c+ax*.0015, c+ax*t, r, mat2, n=56); b.cyl(c-ax*.0015, c+ax*.0015, r*.93, "strap", n=40)
    for i in range(n): a = (i+.5)*math.tau/n; o = q @ V((math.cos(a)*r*.86, math.sin(a)*r*.86, 0)); stud(b, c+o+ax*t, ax, sr, sr*3.4); stud(b, c+o-ax*t, -ax, sr, sr*(3.0+(i*7 % 5)*.35))
def lagged(b, y0, y1, zc, seed, x=0., r=.222, ax=1):  # the main under its jacket: sheet rolled round the lagging in lengths of about a metre, each lapped over the next, riveted along its seam and held by two bands
    R_ = random.Random(seed); n = max(1, round(abs(y1-y0)/1.02)); s_ = 1 if y1 > y0 else -1
    def P(u, v, a0, a1, rr): a = a0+(a1-a0)*v; q = V((math.cos(a)*rr, 0, math.sin(a)*rr)); y = u; return V((x+q.x, y, zc+q.z)) if ax == 1 else V((y, x+q.x, zc+q.z))
    for i in range(n):
        a, c = y0+(y1-y0)*i/n, y0+(y1-y0)*(i+1)/n+s_*.03*(i < n-1); rr = r+.0035*(i % 2)+R_.uniform(0, .002); sm = R_.uniform(-2.2, -1.5)  # the seam lies low on the side away from the weather, never twice at the same place
        dented(b, lambda u, v: P(a+(c-a)*u, v, sm, sm+math.tau, rr), 10, 40, "steel", .006, seed*7+i)
        for k in range(9): yy = a+(c-a)*(k+.5)/9; p = P(yy, 0, sm+.03, sm+.03, rr+.001); nn = (p-(V((x, yy, zc)) if ax == 1 else V((yy, x, zc)))).normalized(); b.cyl(p-nn*.002, p+nn*.0035, .006, "bare", n=8)
        for t in (.16, .84): yy = a+(c-a)*t; pa, pb = (V((x, yy-.012, zc)), V((x, yy+.012, zc))) if ax == 1 else (V((yy-.012, x, zc)), V((yy+.012, x, zc))); b.cyl(pa, pb, rr+.0045, "bare", n=48, cap=False); p = P(yy, 0, 1.0, 1.0, rr+.006); b.box(p, (.03, .034, .012) if ax == 1 else (.034, .03, .012), "bare", .002, Euler((0, -1.0+math.pi/2, 0)) if ax == 1 else Euler((1.0-math.pi/2, 0, 0)))
def plates(b, x0, x1, y0, y1, w, d, seed, mat=("plate", "plate", "plate2")):  # a steel floor laid in plates: none quite level with the next, a bolt at each corner, a gap you could lose a washer in
    R_ = random.Random(seed); nx, ny = round((x1-x0)/w), round((y1-y0)/d); w, d = (x1-x0)/nx, (y1-y0)/ny; b.box(((x0+x1)/2, (y0+y1)/2, -.06), (x1-x0, y1-y0, .04), "dark", 0)
    for i in range(nx):
        for j in range(ny):
            cx, cy = x0+(i+.5)*w, y0+(j+.5)*d; z = R_.uniform(-.0015, .0015); b.box((cx, cy, -.012+z), (w-.007, d-.007, .024), R_.choice(mat), .0025, Euler((R_.uniform(-.0012, .0012), R_.uniform(-.0012, .0012), 0)))
            for sx in (-1, 1):
                for sy in (-1, 1): b.cyl((cx+sx*(w/2-.045), cy+sy*(d/2-.045), z-.002), (cx+sx*(w/2-.045), cy+sy*(d/2-.045), z+.0025), .011, "bare", n=8)
def railing(b, pts, h=1.08, mat="hazard"):  # two rails on posts, a kick plate along the foot
    for a, c in zip(pts, pts[1:]):
        a, c = V(a), V(c); L = (c-a).length; n = max(1, round(L/1.5)); u = (c-a).normalized()
        for k in (h, h*.52): b.cyl(a+V((0, 0, k)), c+V((0, 0, k)), .0215, mat, n=12)
        for i in range(n+1): p = a.lerp(c, i/n); b.cyl(p, p+V((0, 0, h)), .0215, mat, n=12); b.box(p+V((0, 0, .006)), (.11, .11, .012), "worn", .002); [b.cyl(p+V((sx*.04, sy*.04, .012)), p+V((sx*.04, sy*.04, .022)), .007, "bare", n=6) for sx in (-1, 1) for sy in (-1, 1)]; ball(b, p+V((0, 0, h)), .026, mat, n=10); ball(b, p+V((0, 0, h*.52)), .026, mat, n=10)
        bar_(b, a+V((0, 0, .06)), c+V((0, 0, .06)), .10, .006, "worn", (0, 0, 1), 0)
def trussway(b, x0, x1, y, z, seed):  # the jetty the boats lie at: an open box girder with a walkway on it, the main along one side, a lamp at every fourth frame
    w, h, bay = 1.5, 1.4, 3.0; n = round(abs(x1-x0)/bay); sx = (x1-x0)/n
    for s in (-1, 1):
        for zz in (z, z-h): b.cyl((x0, y+s*w/2, zz), (x1, y+s*w/2, zz), .055, "worn", n=10)
        for i in range(n+1): x = x0+i*sx; b.cyl((x, y+s*w/2, z), (x, y+s*w/2, z-h), .034, "worn", n=8); i < n and b.cyl((x, y+s*w/2, z-h*(i % 2)), (x+sx, y+s*w/2, z-h*((i+1) % 2)), .028, "worn", n=8)
    for i in range(n+1): x = x0+i*sx; b.cyl((x, y-w/2, z-h), (x, y+w/2, z-h), .034, "worn", n=8); b.cyl((x, y-w/2, z), (x, y+w/2, z), .034, "worn", n=8); i < n and b.cyl((x, y-w/2, z-h), (x+sx, y+w/2, z-h), .022, "worn", n=6)
    b.box(((x0+x1)/2, y-.12, z+.07), (abs(x1-x0), .95, .03), "plate", 0); railing(b, [(x0, y-.58, z+.085), (x1, y-.58, z+.085)]); railing(b, [(x0, y+.34, z+.085), (x1, y+.34, z+.085)]); lagged(b, x0, x1, z+.34, seed, y+.58, .19, 0)
    for i in range(0, n+1, 4): x = x0+i*sx; b.cyl((x, y+.34, z+.08), (x, y+.34, z+3.0), .03, "worn", n=10); b.box((x, y+.20, z+3.02), (.16, .40, .09), "worn", .01); b.box((x, y+.10, z+2.972), (.11, .18, .012), "lamp", 0)
@model
def HoldValve(b):  # Water and Power's outfall: a wedge gate valve in the main, its stem rising through a geared motor, a gauge on the pipe beside it, and the main going off along the jetty to where the boats lie. Origin on the quay under the valve, the main runs along Y
    y = V((0, 1, 0)); z = V((0, 0, 1)); x = V((1, 0, 0)); c = VA
    # the bare pipe each side of the valve, and the joints
    for s in (-1, 1): b.cyl(c+y*s*.19, c+y*s*.56, .162, "tankpaint", n=56); joint(b, c+y*s*.19, y*s, .232, 12, .0115, .028, "tankpaint", "tankpaint"); b.cyl(c+y*s*.19+y*s*.028, c+y*s*.27, .19, "tankpaint", r2=.163, n=56)
    for s in (-1, 1): b.cyl(c+y*s*.56, c+y*s*.60, .225, "steel", r2=.165, n=48)  # the jacket ends in a rolled collar
    lagged(b, -.60, -8.6, c.z, 3); lagged(b, .60, 5.4, c.z, 5)
    # the body: a flat chest across the flow with a hub each side, all one casting; a boss low down for the drain
    ball(b, c, .215, "tankpaint", (.74, .62, 1.0), n=48); [b.cyl(c+y*s*.05, c+y*s*.19, .185, "tankpaint", r2=.172, n=56) for s in (-1, 1)]; oval(b, c+z*.05, c+z*.335, .150, .118, "tankpaint", 56, .205, .150); b.cyl(c-z*.20, c-z*.245, .034, "tankpaint", n=20); b.cyl(c-z*.245, c-z*.262, .026, "bare", n=6)
    for s in (-1, 1): bar_(b, c+x*s*.158+z*.02, c+x*s*.168+z*.30, .014, .06, "tankpaint", (0, 1, 0), .003)  # a rib up each face
    [letter(b, t, c+V((.1595, 0, zz)), sz, (0, 1, 0), (0, 0, 1), "chalk") for t, zz, sz in (("300", .20, .060), ("PN 16", .135, .030))]
    # body and bonnet meet in an oval joint: fourteen studs
    q = c+z*.335; oval(b, q, q+z*.030, .262, .205, "tankpaint", 64); oval(b, q+z*.030, q+z*.033, .246, .190, "strap", 48); oval(b, q+z*.033, q+z*.063, .262, .205, "tankpaint", 64)
    for i in range(14): a = (i+.5)*math.tau/14; p = q+V((math.cos(a)*.232, math.sin(a)*.178, 0)); stud(b, p+z*.063, z, .0105, .034+(i*5 % 4)*.004); stud(b, p, -z, .0105, .030)
    # the bonnet draws in to the stuffing box; the gland is pulled down on two swing bolts
    q = q+z*.063; oval(b, q, q+z*.20, .190, .135, "tankpaint", 56, .074, .074, cap=False); b.cyl(q+z*.20, q+z*.285, .074, "tankpaint", n=40); b.cyl(q+z*.285, q+z*.30, .082, "tankpaint", n=40); g = q+z*.335
    oval(b, g-z*.012, g+z*.012, .052, .115, "worn", 40); b.cyl(g-z*.035, g+z*.03, .041, "worn", n=32)
    for s in (-1, 1): b.cyl(q+V((0, s*.088, .255)), g+V((0, s*.088, .06)), .008, "bare", n=10); b.cyl(g+V((0, s*.088, .012)), g+V((0, s*.088, .028)), .0155, "bare", n=6); b.cyl(q+V((-.02, s*.088, .255)), q+V((.02, s*.088, .255)), .013, "bare", n=12); [b.box(q+V((sx*.016, s*.088, .250)), (.008, .034, .04), "tankpaint", .002) for sx in (-1, 1)]
    # the yoke: two arms cast with the bonnet, a rib down the back of each, and a round table on top for the motor
    top = q+z*.80
    for s in (-1, 1):
        a0, a1 = q+V((0, s*.150, .02)), top+V((0, s*.105, -.02)); bar_(b, a0, a1, .082, .026, "tankpaint", (1, 0, 0), .006); o = V((0, s*.019, 0)); bar_(b, a0+o+z*.02, a1+o-z*.04, .020, .034, "tankpaint", (1, 0, 0), .003); b.box(q+V((0, s*.150, .012)), (.11, .07, .03), "tankpaint", .008); [stud(b, q+V((sx*.036, s*.160, .027)), z, .008, .022) for sx in (-1, 1)]
    b.cyl(top-z*.03, top, .128, "tankpaint", n=48); [stud(b, top+V((math.cos(a)*.105, math.sin(a)*.105, -.03)), -z, .0075, .022) for a in [i*math.tau/8+.39 for i in range(8)]]
    # how far open: an enamelled scale up the near edge of one arm, and a brass tag wired to the other
    b.box(q+V((.0425, -.152, .472)), (.003, .046, .35), "enamel", .0008); [b.cyl(q+V((.030, -.152, zz)), q+V((.046, -.152, zz)), .0045, "bare", n=8) for zz in (.315, .630)]
    for i in range(11): zz = .337+.27*i/10; w = .020 if i % 5 == 0 else .011; b.box(q+V((.0442, -.131-w/2, zz)), (.0008, w, .003), "strap", 0)
    [letter(b, t, q+V((.0442, -.165, zz)), .016, (0, 1, 0), (0, 0, 1), "strap") for t, zz in (("S", .337), ("O", .607))]
    tg = q+V((.046, .118, .46)); b.box(tg, (.0015, .052, .034), "brass", .0006, Euler((.12, 0, 0))); letter(b, "W&P  V-31", tg+V((.0012, 0, 0)), .0085, (0, 1, .12), (0, -.12, 1), "strap"); hose_(b, [tg+V((0, 0, .017)), tg+V((-.01, -.004, .05)), tg+V((-.046, -.012, .062)), tg+V((-.062, -.01, .03))], .0012, "bare", 5, 4)
    # the motor: a gear case the stem passes through, the motor itself lying along the main, the switch case on the other side, a hand wheel in front
    m0 = top; b.cyl(m0, m0+z*.022, .118, "enamel", n=48); b.cyl(m0+z*.022, m0+z*.235, .142, "enamel", n=56); b.cyl(m0+z*.235, m0+z*.250, .150, "enamel", n=56); [stud(b, m0+V((math.cos(a)*.134, math.sin(a)*.134, .250)), z, .0055, .012) for a in [i*math.tau/10 for i in range(10)]]; b.cyl(m0+z*.250, m0+z*.30, .062, "enamel", r2=.052, n=36); b.cyl(m0+z*.30, m0+z*.325, .040, "brass", n=28)
    mc = m0+z*.125; b.cyl(mc+y*.12, mc+y*.19, .096, "enamel", n=40); b.cyl(mc+y*.19, mc+y*.205, .112, "enamel", n=40); [stud(b, mc+V((0, .205, 0))+V((math.cos(a)*.100, 0, math.sin(a)*.100)), y, .005, .011) for a in [i*math.tau/6+.5 for i in range(6)]]; b.cyl(mc+y*.205, mc+y*.50, .084, "enamel", n=40)
    for i in range(17): b.cyl(mc+y*(.222+i*.0155), mc+y*(.2275+i*.0155), .099, "enamel", n=40)  # cooling fins
    b.cyl(mc+y*.50, mc+y*.56, .094, "enamel", r2=.088, n=40); b.cyl(mc+y*.56, mc+y*.565, .070, "strap", n=30); b.box(mc+V((0, .33, .108)), (.11, .13, .055), "enamel", .008); [stud(b, mc+V((sx*.042, .33+sy*.052, .135)), z, .004, .008) for sx in (-1, 1) for sy in (-1, 1)]
    b.box(mc+V((.052, .36, .02)), (.004, .075, .045), "bare", .0008); letter(b, "3~  1.5 kW", mc+V((.0545, .36, .028)), .0085, (0, 1, 0), (0, 0, 1), "strap"); letter(b, "IP 68   No 40713", mc+V((.0545, .36, .012)), .0065, (0, 1, 0), (0, 0, 1), "strap")
    sc_ = mc-y*.12; b.cyl(sc_, sc_-y*.20, .108, "enamel", n=44); b.cyl(sc_-y*.20, sc_-y*.218, .120, "enamel", n=44); [stud(b, sc_+V((math.cos(a)*.108, -.218, math.sin(a)*.108)), -y, .005, .011) for a in [i*math.tau/8 for i in range(8)]]; b.cyl(sc_-y*.218, sc_-y*.232, .100, "enamel", r2=.085, n=44)
    for i, (dz, m_) in enumerate(((.045, "red_"), (-.045, "strap"))): p = sc_+V((.098, -.10, dz)); b.cyl(p, p+x*.022, .019, "worn", n=20); b.cyl(p+x*.022, p+x*.040, .014, m_, n=16); b.box(p+x*.040, (.008, .006, .030), m_, .001, Euler((.5-i, 0, 0)))  # the two switches: local or remote, open or shut
    for k, yy in enumerate((-.08, -.15)):  # two armoured cables leave by glands underneath and go down behind the arm to the trough
        p = sc_+V((-.03, yy, -.103)); b.cyl(p, p-z*.03, .014, "bare", n=6); b.cyl(p-z*.03, p-z*.048, .0105, "bare", n=12); hose_(b, [p-z*.048, p-z*.15, q+V((-.062-k*.020, -.150, .52)), q+V((-.062-k*.020, -.158, .28)), q+V((-.075-k*.02, -.20, .06)), V((-.16-k*.03, -.30, .50)), V((-.42-k*.04, -.42-k*.05, .12)), V((-.80, -.50-k*.07, .028)), V((-1.6, -.50-k*.07, .028))], .0085, "strap", 8, 7)
    for zz in (.30, .50): b.box(q+V((-.062, -.150+zz*.0577, zz)), (.05, .012, .014), "bare", .002)  # clips
    hw = mc+x*.142; b.cyl(hw, hw+x*.035, .050, "enamel", r2=.038, n=28); b.cyl(hw+x*.035, hw+x*.085, .017, "bare", n=16)
    # the gauge: a boss welded on the main, a cock, a pigtail, the gauge itself
    g0 = c+VG+z*.162; b.cyl(g0-z*.01, g0+z*.035, .024, "tankpaint", n=20); b.cyl(g0+z*.035, g0+z*.065, .0165, "brass", n=6); b.box(g0+z*.085, (.036, .036, .04), "brass", .005); b.cyl(g0+z*.085, g0+z*.085+x*.055, .009, "brass", n=10); b.box(g0+z*.085+x*.058, (.008, .062, .012), "red_", .003); b.cyl(g0+z*.105, g0+z*.125, .0145, "brass", n=6)
    pg = [g0+z*.125, g0+V((-.008, 0, .165))]+[g0+V((-.008+.016*i/16, -.036+.036*math.cos(i*math.tau/16), .200+.036*math.sin(i*math.tau/16))) for i in range(17)]+[g0+V((.008, 0, .240)), g0+V((0, 0, .275)), g0+z*.30]; hose_(b, pg, .0055, "brass", 8, 3)
    gc = c+VG+z*VGZ; b.cyl(g0+z*.30, g0+z*.325, .0125, "brass", n=6); b.cyl(g0+z*.325, gc-z*.079, .009, "brass", n=10); b.cyl(gc-x*.034, gc+x*.016, .081, "bare", n=64); b.cyl(gc+x*.016, gc+x*.0175, .0745, "dial", n=64); ringof(b, gc+x*.019, x, .0785, .0048, "bare", 64); b.cyl(gc-x*.034, gc-x*.040, .060, "bare", n=40)
    for i in range(41):  # nought to sixteen bar round three quarters of the dial
        a = math.radians(225-270*i/40); d = V((0, math.cos(a), math.sin(a))); w = .013 if i % 5 == 0 else .0075; b.box(gc+x*.0180+d*(.070-w/2), (.0008, w, .0018 if i % 5 else .0026), "strap", 0, Euler((a, 0, 0)))
    for i in range(5): a = math.radians(225-270*i/4); d = V((0, math.cos(a), math.sin(a))); letter(b, str(i*4), gc+x*.0173+d*.049, .0100, (0, 1, 0), (0, 0, 1), "strap")
    letter(b, "bar", gc+V((.0173, 0, -.030)), .0075, (0, 1, 0), (0, 0, 1), "strap")
    for i in range(7): a = math.radians(225-270*(11.2+i*.25)/16); d = V((0, math.cos(a), math.sin(a))); b.box(gc+x*.0180+d*.0665, (.0008, .0075, .0034), "red_", 0, Euler((a, 0, 0)))  # the working pressure, marked in red
    # what carries the main: a shoe welded under it at each stand, a strap over, a base plate bolted down
    for py in (-7.6, -4.6, -1.62, 1.62, 4.4):
        j = c.z-.225; b.box((0, py, j/2+.012), (.15, .20, j-.024), "worn", .006); b.box((0, py, .010), (.34, .36, .020), "worn", .003); [stud(b, (sx*.135, py+sy*.145, .020), z, .008, .030) for sx in (-1, 1) for sy in (-1, 1)]; b.box((0, py, j+.004), (.30, .16, .012), "worn", .002); [bar_(b, (sx*.075, py, .02), (sx*.02, py, j-.02), .012, .10, "worn", (1, 0, 0), .002) for sx in (-1, 1)]
        ringof(b, (0, py+.045, c.z), y, .232, .008, "bare", 40); [stud(b, (sx*.232, py+.045, j-.004), -z, .008, .028) for sx in (-1, 1)]
    # the quay: steel plates, a cable trough beside the main, rail and kick plate at the edge, and the name of the place
    plates(b, -4.2, 3.6, -9.0, 6.6, 1.3, 2.6, 4); b.box((-4.26, -1.2, -.04), (.12, 15.6, .16), "worn", .01); railing(b, [(-4.12, -9, 0), (-4.12, 2.9, 0)]); railing(b, [(-4.12, 5.0, 0), (-4.12, 6.6, 0)])
    b.box((-1.55, -1.2, .035), (.30, 15.6, .07), "worn", .006); [b.box((-1.55, yy, .074), (.31, 1.18, .006), "plate2" if k % 4 else "plate", .0015, Euler((0, 0, .004*(k % 3-1)))) for k, yy in enumerate([-8.4+i*1.2 for i in range(13)])]
    sp = V((-3.3, -1.80, 0)); [b.cyl(sp+V((0, s*.52, 0)), sp+V((0, s*.52, 1.62)), .024, "worn", n=12) for s in (-1, 1)]; b.box(sp+V((.03, 0, 1.36)), (.012, 1.36, .46), "enamel", .003); [b.cyl(sp+V((.036, sy*.64, 1.36+sz*.19)), sp+V((.041, sy*.64, 1.36+sz*.19)), .009, "bare", n=8) for sy in (-1, 1) for sz in (-1, 1)]
    letter(b, "OUTFALL 3", sp+V((.0362, 0, 1.43)), .135, (0, 1, 0), (0, 0, 1), "strap"); letter(b, "CERES WATER AND POWER", sp+V((.0362, 0, 1.24)), .060, (0, 1, 0), (0, 0, 1), "strap")
    # a lamp on a post to work by, and the box the cables end in
    lp = V((-1.0, 1.6, 0)); b.cyl(lp, lp+z*1.95, .030, "worn", n=14); b.box(lp+z*.008, (.16, .16, .016), "worn", .003); hose_(b, [lp+z*1.95, lp+V((.04, -.10, 2.10)), lp+V((.12, -.29, 2.06))], .030, "worn", 14, 6); b.cyl(lp+V((.12, -.29, 2.06)), lp+V((.16, -.38, 1.96)), .075, "worn", r2=.115, n=28); b.cyl(lp+V((.138, -.330, 2.014)), lp+V((.141, -.336, 2.008)), .040, "lamp", n=20); b.cyl(lp+V((.150, -.357, 1.985)), lp+V((.153, -.364, 1.978)), .098, "dark", n=28)  # the lit part is a small lamp deep in the hood behind a dark glass, so the head does not burn out to a white disc
    jb = V((-1.62, -.56, 0)); b.box(jb+z*.52, (.14, .26, .32), "enamel", .008); b.cyl(jb+V((-.03, 0, 0)), jb+V((-.03, 0, .40)), .020, "worn", n=10); b.box(jb+V((.071, 0, .52)), (.004, .21, .27), "enamel", .003); b.cyl(jb+V((.073, -.08, .52)), jb+V((.085, -.08, .52)), .012, "bare", n=10); [hose_(b, [V((-1.6, -.50-k*.07, .028)), jb+V((.03, -.02+k*.06, .12)), jb+V((.03, -.02+k*.06, .36))], .0105, "strap", 8, 5) for k in range(2)]
    # the main turns out along the jetty; the boats lie at the far end of it
    b.cyl(c+y*5.4, c+y*5.44, .225, "steel", r2=.165, n=48); hose_(b, [c+y*5.44, c+y*5.9, c+V((-.25, 6.25, .12)), c+V((-.8, 6.4, .42)), c+V((-1.6, 6.4, .62))], .162, "tankpaint", 40, 8); joint(b, c+V((-1.6, 6.4, .62)), (-1, 0, 0), .232, 12, .0115, .028, "tankpaint", "tankpaint")
    lagged(b, -1.66, -4.3, c.z+.62, 9, 6.4, .222, 0); trussway(b, -4.3, -64.3, 5.82, c.z+.28, 11)
@model
def HoldStem(b):  # what rises when it opens: the screw, and the pointer clamped to it. Origin at the middle of the pipe
    z0 = .62; b.cyl((0, 0, z0), (0, 0, z0+1.16), .0195, "steel", n=28); b.cyl((0, 0, z0+1.16), (0, 0, z0+1.172), .017, "steel", n=28, r2=.012)
    for i in range(128): zz = z0+.19+i*.0075; b.cyl((0, 0, zz), (0, 0, zz+.0032), .0228, "steel", r2=.0228, n=24); b.cyl((0, 0, zz+.0032), (0, 0, zz+.0050), .0228, "steel", r2=.0196, n=24, cap=False); b.cyl((0, 0, zz-.0018), (0, 0, zz), .0196, "steel", r2=.0228, n=24, cap=False)
    b.box((.0, 0, z0+.115), (.060, .060, .030), "worn", .004); b.cyl((-.036, -.03, z0+.115), (-.036, .03, z0+.115), .006, "bare", n=8); bar_(b, (.028, -.02, z0+.115), (.046, -.135, z0+.115), .004, .022, "hazard", (0, 0, 1), .0006); bar_(b, (.046, -.135, z0+.115), (.046, -.158, z0+.115), .004, .009, "hazard", (0, 0, 1), 0)
@model
def HoldWheel(b):  # the hand wheel on the motor's gear case: origin at its own hub, turns about X
    ringof(b, (0, 0, 0), (1, 0, 0), .150, .0125, "hazard", 56); b.cyl((-.02, 0, 0), (.022, 0, 0), .030, "hazard", n=28); b.cyl((.022, 0, 0), (.030, 0, 0), .018, "bare", n=6)
    for a in (0, math.tau/3, 2*math.tau/3): b.cyl((0, math.cos(a)*.026, math.sin(a)*.026), (-.004, math.cos(a)*.142, math.sin(a)*.142), .0095, "hazard", n=12)
    b.cyl((0, 0, .150), (.075, 0, .150), .0105, "strap", n=16); b.cyl((0, 0, .150), (.010, 0, .150), .015, "bare", n=12); ball(b, V((.075, 0, .150)), .0115, "strap", n=12)
@model
def HoldNeedle(b): b.box((0, 0, .022), (.0008, .0036, .074), "strap", 0); b.cyl((-.001, 0, 0), (.003, 0, 0), .0075, "bare", n=16); b.box((0, 0, -.012), (.0008, .0075, .018), "strap", 0)
@model
def Lane(b):  # the street where the light comes down. Built with the Sun along +X, thirty degrees up, and turned at the end. The washing is at y 0, the stair at y 14
    R_ = random.Random(21); q90 = Matrix.Rotation(-math.pi/2, 4, "Z"); up = V((0, 0, 1)); dress = lambda **k: {**dict(coat="wool1", trouser="wool2", skin="palm", shoe="strap", hair="hair", scarf="wool3", shirt="linen", nail="nail", thread="wool2"), **k}
    def face(p, d, L, H, bays, mat="plaster", lit=.3, w=.95, h=1.25, sill=1.0):  # a wall with deep openings. p: its left foot seen from the street; d: along it
        p, d = V(p), V(d).normalized(); n = d.cross(up); q = d.to_track_quat("X", "Z"); step = L/bays; B_ = lambda u, z, du, dz, t=.42, o=0, m=mat, bev=.018: b.box(p+d*u+up*z-n*(t/2-o), (du, t, dz), m, bev, q)
        for f in range(max(1, int(H//2.9))):
            z0 = f*2.9; B_(L/2, z0+sill/2, L, sill); B_(L/2, z0+(sill+h+2.9)/2, L, 2.9-sill-h)
            for i in range(bays+1): u0, u1 = max(0, i*step-(step-w)/2), min(L, i*step+(step-w)/2); B_((u0+u1)/2, z0+sill+h/2, u1-u0, h, bev=.012)
            for i in range(bays):
                u = (i+.5)*step; on = R_.random() < lit; B_(u, z0+sill+h/2, w, h, .03, -.34, "pane" if on else "strap", 0); [B_(u+e*(w/2-.02), z0+sill+h/2, .045, h, .06, -.26, "worn", .004) for e in (-1, 1)]; [B_(u, z0+sill+zz, w, .045, .06, -.26, "worn", .004) for zz in (.02, h-.02, h*.62)]; B_(u, z0+sill-.03, w+.20, .07, .20, .07, "plaster", .010)
                if R_.random() < .5: [B_(u+e*(w*.5+.24), z0+sill+h/2, .46, h+.04, .03, .035, R_.choice(("wood", "wool2", "worn")), .006) for e in (-1, 1)]
        B_(L/2, H+.10, L, .24, .50, .06, "plaster", .03)
    b.box((2, 7, -.06), (26, 46, .12), "slab", 0); g = random.Random(5)
    for i in range(-14, 24):  # setts, worn down the middle
        for j in range(-16, 30): x, y = i*.42+(j % 2)*.21-2, j*.66+7-6; -5 < x < 6 and b.box((x+g.uniform(-.008, .008), y, .012+g.uniform(-.008, .008)), (.405, .64, .05), "slab", .012)
    # the washing: a line from wall to wall, a sheet with somebody behind it, other people's things beside it
    zl = 1.975; face((7.0, -9, 0), (0, 1, 0), 16, 2.9, 5, lit=.85); face((9.5, -9, 0), (0, 1, 0), 18, 5.3, 6, lit=.35) if False else None; z = np.load(ROOT/"assets/src/folk.npz")
    for n, y, m in (("sheet", -.15, "linen"), ("towel", 1.36, "wool3"), ("shirt", 2.30, "linen"), ("towel", -1.95, "wool4"), ("shirt", -2.75, "wool5")): lay(b, z[n+"_v"].tolist(), z[n+"_f"].tolist(), [m]*len(z[n+"_f"]), Matrix.Translation((0, y, zl)))
    dip = lambda y: V((0, y, zl+.004+.010*((y+.2)/4.2)**2)); ys = [-5+i*.4 for i in range(26)]; [b.cyl(dip(p), dip(q), .0045, "strap", n=8, cap=False) for p, q in zip(ys, ys[1:])]
    for y in (-.98, -.57, -.15, .27, .68, 1.12, 1.36, 1.60, 2.07, 2.53, -2.19, -1.71, -2.98, -2.52): b.box(dip(y)+V((0, 0, -.012)), (.022, .010, .085), "wood", .003, Matrix.Rotation(R_.uniform(-.12, .12), 3, "X").to_quaternion()); 
    folk(b, "pegs", Matrix.Translation((.50, .02, -.045)) @ Matrix.Rotation(-.25, 4, "Z") @ q90, dress(coat="wool5", skin="skin"))
    sv, sf = z["sheet_v"], z["sheet_f"]; keep = np.all(sv[sf][:, :, 2] > -.20, 1); lay(b, (sv+[-.010, 0, .001]).tolist(), sf[keep].tolist(), ["linen"]*int(keep.sum()), Matrix.Translation((0, -.15, zl)))  # turned over the line at the top
    b.box((.95, .75, .24), (.52, .74, .40), "wood", .02); b.box((.95, .75, .43), (.46, .68, .06), "linen", .02)  # the basket
    # the stair: worn treads up to a landing, a rail polished by hands, a wall that has been leaned on
    was_ = set(b.bm.verts); o = V((0, 14, 0)); n_ = 9; q = Matrix.Rotation(.0, 4, "Z")
    for i in range(-5, n_):  # each tread is dished where people walk
        zt = .17*(i+1); xx = i*.30
        for j in range(8): yy = -.80+.23*j; w_ = 1-abs(yy+.0)/.95; b.box(o+V((xx+.15, yy, zt-.40-.010*max(0, w_))), (.322, .2305, .80), "stair", .010 if j in (0, 7) else .006)
    b.box(o+V((n_*.30+1.2, 0, .17*n_-.4)), (2.4, 1.9, .80), "stair", .02); wl = lambda x: .17*(x/.30+1)
    face(o+V((-2.9, -1.28, 0)), (1, 0, 0), 10, 5.8, 4, lit=.25, sill=1.75, w=.8, h=.95)
    ra, rb = o+V((-1.7, .98, wl(-1.7)+.90)), o+V((n_*.30, .98, wl(n_*.30)+.90)); b.cyl(ra, rb, .021, "bare", n=20); b.ball(ra, .021, "bare"); b.cyl(ra-V((0, 0, .45)), rb-V((0, 0, .45)), .010, "worn", n=10); [b.cyl(ra.lerp(rb, i/6)-V((0, 0, 1.0)), ra.lerp(rb, i/6), .014, "worn", n=12) for i in range(7)]
    face(o+V((9.6, 9, 0)), (0, -1, 0), 18, 2.9, 6, lit=.4)
    folk(b, "stair", Matrix.Translation(o+V((-.02, .28, .0))) @ Matrix.Rotation(.18, 4, "Z") @ Matrix.Rotation(math.pi/2, 4, "Z"), dress())
    bmesh.ops.rotate(b.bm, verts=[v for v in b.bm.verts if v not in was_], cent=o, matrix=Matrix.Rotation(-math.pi/3, 3, "Z"))  # so that the light comes over her left shoulder and lays her shadow on the wall
    bmesh.ops.rotate(b.bm, verts=b.bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(-math.pi/4, 3, "Z"))
@plain
def Globe():
    n, m = 512, 256; me = bpy.data.meshes.new("Globe"); lo = np.linspace(-np.pi, np.pi, n+1); la = np.linspace(np.pi/2, -np.pi/2, m+1); A, L = np.meshgrid(la, lo, indexing="ij"); v = np.stack([np.cos(A)*np.cos(L), np.cos(A)*np.sin(L), np.sin(A)], -1).reshape(-1, 3); uvs = np.stack([(L+np.pi)/(2*np.pi), (A+np.pi/2)/np.pi], -1).reshape(-1, 2); i = np.arange((m+1)*(n+1)).reshape(m+1, n+1); f = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)
    me.vertices.add(len(v)); me.vertices.foreach_set("co", v.astype(np.float32).ravel()); me.loops.add(f.size); me.loops.foreach_set("vertex_index", f.ravel()); me.polygons.add(len(f)); me.polygons.foreach_set("loop_start", np.arange(0, f.size, 4)); me.update(calc_edges=True); me.polygons.foreach_set("use_smooth", np.ones(len(f), bool)); uv = me.uv_layers.new(name="UVMap"); uv.data.foreach_set("uv", uvs[f.ravel()].astype(np.float32).ravel()); me.materials.append(MAT["earth"]); me.normals_split_custom_set_from_vertices(v.tolist()); o = bpy.data.objects.new("Globe", me); sc.collection.objects.link(o); return o
OUT = ROOT/"assets/game/film"
for n, f in PLAIN.items():
    if ONLY and n not in ONLY: continue
    o = f(); [q.select_set(False) for q in bpy.data.objects]; o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.export_scene.fbx(filepath=str(OUT/f"SM_{n}.fbx"), use_selection=True, mesh_smooth_type="FACE", colors_type="LINEAR", axis_forward="-Z", axis_up="Y", bake_anim=False, path_mode="STRIP"); print("LOG", n, len(o.data.polygons)); bpy.data.objects.remove(o)
exec("OUT = OUT; "+tail[tail.index("objs = []"):].replace("*34", "*110").replace("-= 34", "-= 110").replace("*17", "*55"))
