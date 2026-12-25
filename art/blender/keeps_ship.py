# ==== the parts that go on the ship ==== (run inside keeps.py). Drawn as they sit on a boat: nose to -X, up +Z
def heat(s, c, r, m, h, e, big, mid, f):  # niobium that has run hot: straw, then blue, then grey towards the lip
    q = s.add("ShaderNodeSeparateXYZ"); s.put(q.inputs[0], s.co); x = s.f("ADD", q.outputs[0], s.f("MULTIPLY", s.f("SUBTRACT", mid, .5), .16)); c = s.mix(s.f("MULTIPLY", s.step(x, .05, .30), .55), c, (.33, .235, .13)); c = s.mix(s.f("MULTIPLY", s.step(x, .30, .52), .60), c, (.135, .125, .21)); c = s.mix(s.f("MULTIPLY", s.step(x, .55, .80), .75), c, (.20, .20, .205)); lines = s.f("MULTIPLY", s.f("SINE", s.f("MULTIPLY", q.outputs[0], 260)), .25); return c, s.num(s.step(x, .3, .9), r, .52), m, s.f("ADD", h, lines)
finish("niobium", (.21, .195, .185), .34, 1, chip=0, scratch=.35, grime=.35, wob=.16, extra=heat)
def quilted(s, c, r, m, h, e, big, mid, f): return c, r, m, s.f("ADD", h, s.f("MULTIPLY", s.f("ADD", s.noise(38, 5, .7), s.noise(85, 3, .7, off=3)), 1.3))
finish("quilt", (.56, .56, .555), .36, .75, chip=0, scratch=0, grime=.35, wob=.14, relief=.0035, extra=quilted); finish("radiatorp", (.040, .042, .047), .42, chip=.10, under=(.35, .35, .34), grime=.3)
def rubbed(s, c, r, m, h, e, big, mid, f): return s.mix(s.f("MULTIPLY", s.step(e, .1, .5), .7), c, (.60, .59, .57)), s.num(s.step(e, .1, .5), r, .24), m, h
finish("pad", (.23, .23, .228), .55, .85, chip=0, scratch=.7, grime=.6, extra=rubbed)
def torus(k, R_, r, mat, a=(0, 0, 0), ax=(1, 0, 0), n=40, m=8): k.lathe([(R_+r*math.cos(i/m*tau), r*math.sin(i/m*tau)) for i in range(m+1)], mat, n, a, ax, caps=False)
def skirt(k, prof, t, n=64): k.lathe([(r, x) for x, r in prof], "niobium", n, (0, 0, 0), X, caps=False); k.lathe([(r-t, x) for x, r in prof][::-1], "niobium", n, (0, 0, 0), X, caps=False); k.lathe([(prof[0][1], prof[0][0]), (prof[0][1]-t, prof[0][0])], "niobium", n, (0, 0, 0), X, caps=False); k.lathe([(prof[-1][1]-t, prof[-1][0]), (prof[-1][1], prof[-1][0])], "niobium", n, (0, 0, 0), X, caps=False)
def joint_(k, x, R_, n=20):  # the ring that clamps one bell on to the end of another
    k.lathe([(R_+.004, x-.045), (R_+.050, x-.040), (R_+.055, x-.034), (R_+.055, x-.012), (R_+.050, x-.006), (R_+.050, x+.006), (R_+.055, x+.012), (R_+.055, x+.034), (R_+.050, x+.040), (R_+.004, x+.045)], "steel", 64, (0, 0, 0), X, caps=False)
    for i in range(n): a = i/n*tau; d = V((0, math.cos(a), math.sin(a))); k.box(V((x, 0, 0))+d*(R_+.045), (.07, .030, .022), "steel", .003, Matrix((X, d.cross(X), d)).transposed()); k.bolt(V((x+.030, 0, 0))+d*(R_+.033), X, .010, "bright", True)
SV = dict(views=((-.6, -1, .5), (.8, -.8, .35)))
@model(1024, **SV)
def BellMid(k):  # sizes for an engine whose mouth is 1 m in radius
    skirt(k, [(-.02+.55*i/14, 1.012+.115*(i/14)**.85) for i in range(15)], .012); joint_(k, 0, 1.0); torus(k, 1.128, .014, "steel", (.53, 0, 0), n=64); torus(k, 1.075, .010, "steel", (.27, 0, 0), n=64)
@model(1024, **SV)
def BellLong(k): skirt(k, [(-.02+1.15*i/22, 1.012+.20*(i/22)**.8) for i in range(23)], .012); joint_(k, 0, 1.0); [torus(k, 1.012+.20*(x/1.15)**.8+.006, .011, "steel", (x, 0, 0), n=64) for x in (.36, .74)]; torus(k, 1.214, .016, "steel", (1.13, 0, 0), n=64)
@model(1024, **SV)
def BellThick(k):
    skirt(k, [(-.30+.52*i/12, .985+.13*((i/12)**1.2)) for i in range(13)], .05); k.lathe([(1.075, .02), (1.16, .03), (1.19, .05), (1.19, .10), (1.165, .125), (1.13, .13)], "niobium", 64, (0, 0, 0), X, caps=False); k.lathe([(1.10, .17), (1.17, .175), (1.20, .195), (1.20, .235), (1.17, .26), (1.05, .26), (1.03, .24), (1.03, .16)], "niobium", 64, (0, 0, 0), X, caps=False); joint_(k, -.28, .985, 24)
    for i in range(24): a = i/24*tau; d = V((0, math.cos(a), math.sin(a))); k.box(V((-.10, 0, 0))+d*1.065, (.26, .012, .07), "steel", .003, Matrix((X, d.cross(X), d)).transposed())
def lamp_(k, c, r=.115, d=-X, up=Z):  # one lamp: a finned can, a rim held by three clips, a lit face set back
    c, d = V(c), V(d).normalized(); L = r*1.55; k.lathe([(r*.70, -L), (r*.86, -L+.012), (r*.98, -L*.35), (r*1.0, 0), (r*1.09, .004), (r*1.09, .030), (r*1.0, .036), (r*.90, .036), (r*.86, .0)], "white", 28, c, d, caps=False); k.lathe([(0, 0), (r*.70, 0)], "dark", 28, c-d*L, d, caps=False); k.lathe([(0, .010), (r*.87, .010)], "lamp", 28, c, d, caps=False); [k.lathe([(r*.80, -L*q), (r*1.10, -L*q), (r*1.10, -L*q+.006), (r*.80, -L*q+.006)], "dark", 24, c, d, caps=False) for q in (.95, .82, .69, .56)]
@model(512, views=((-1, -.75, .4), (.9, -.8, .5)))
def LampPod(k):
    k.box((.02, 0, .007), (.20, .34, .014), "steel", .003); [k.bolt((.02+i*.075, j*.135, .014), Z, .011, "bright") for i in (-1, 1) for j in (-1, 1)]
    for s in (-1, 1): k.plate([(-.05, 0), (.09, 0), (.07, .19), (.045, .215), (-.005, .215), (-.03, .19)], .010, "steel", Matrix.Translation((0, s*.095+.005, .014))); k.bolt((.02, s*.108, .195), (0, s, 0), .014, "bright", True)
    k.box((.02, 0, .205), (.13, .165, .09), "white", .010)
    for s in (-1, 1): lamp_(k, (-.095, s*.135, .235)); k.box((.0, s*.095, .235), (.07, .10, .05), "white", .006); k.pipe([(.075, s*.135, .235), (.135, s*.13, .215), (.12, s*.06, .06), (.10, s*.03, .02)], .010, "rubber", 6, .05)
    k.pipe([(-.10, -.27, .235), (-.17, -.26, .235), (-.17, -.26, .36), (-.17, .26, .36), (-.17, .26, .235), (-.10, .27, .235)], .009, "steel", 8, .04)
@model(1024, views=((-.5, -.8, 1),))
def Hatch(k):  # flat on XY, outside +Z
    W, H, t = 1.6, 1.2, .06
    for s in (-1, 1): k.box((0, s*(H/2-t/2), .03), (W, t, .075), "white", .006); k.box((s*(W/2-t/2), 0, .03), (t, H-2*t, .075), "white", .006)
    k.box((0, 0, .030), (W-2*t-.012, H-2*t-.012, .035), "orange", .008); [k.box((0, s*.24, .056), (W-.34, .030, .020), "orange", .006) for s in (-1, 0, 1)]
    for s in (-1, 1): k.box((0, s*(H/2-t-.032), .0515), (W-.24, .022, .008), "yellow", .001); k.box((s*(W/2-t-.032), 0, .0515), (.022, H-.24, .008), "yellow", .001)
    for s in (-1, 1):
        x = s*.48; k.cyl((x-.085, H/2-.045, .088), (x+.085, H/2-.045, .088), .021, "steel", n=14); k.box((x, H/2-.15, .066), (.10, .19, .012), "steel", .003); k.box((x, H/2-.018, .074), (.15, .03, .014), "steel", .003); [k.bolt((x+i*.026, H/2-.12-j*.07, .072), Z, .010, "bright") for i in (-1, 1) for j in (0, 1)]
        k.box((s*.42, -H/2+.075, .078), (.075, .13, .030), "steel", .005); k.cyl((s*.42, -H/2+.09, .09), (s*.42, -H/2+.09, .118), .018, "steel", n=12); k.box((s*.42+.045, -H/2+.09, .118), (.13, .026, .016), "bright", .004)
    k.pipe([(-.16, -.36, .045), (-.16, -.36, .115), (.16, -.36, .115), (.16, -.36, .045)], .012, "steel", 10, .03); [k.box((s*.16, -.36, .056), (.05, .05, .010), "steel", .002) for s in (-1, 1)]; [k.bolt((x, s*(H/2-t/2), .067), Z, .010) for x in (-.7, -.23, .23, .7) for s in (-1, 1)]; [k.bolt((s*(W/2-t/2), y, .067), Z, .010) for y in (-.33, 0, .33) for s in (-1, 1)]
@model(512, views=((-.6, -1, .5),))
def WideFoot(k):  # the ground at z 0, the boat's own foot inside. About .9 m across on a foot of .40
    k.lathe([(.0, 0), (.42, 0), (.55, .012), (.585, .035), (.59, .055), (.575, .070), (.50, .085), (.44, .098), (.435, .150), (.425, .156), (.412, .156), (.412, .10), (0, .10)], "pad", 40, caps=False)
    for i in range(8): a = i/8*tau; k.box((math.cos(a)*.50, math.sin(a)*.50, .100), (.12, .014, .060), "pad", .004, Matrix.Rotation(a, 3, "Z")); k.bolt((math.cos(a+tau/16)*.435, math.sin(a+tau/16)*.435, .128), (math.cos(a+tau/16), math.sin(a+tau/16), 0), .012, "bright")
    for i in range(4): a = i/4*tau+.39; k.box((math.cos(a)*.40, math.sin(a)*.40, .163), (.10, .045, .014), "steel", .003, Matrix.Rotation(a, 3, "Z")); k.bolt((math.cos(a)*.418, math.sin(a)*.418, .170), Z, .012, "bright", True)
@model(512, views=((-.6, -1, .5),))
def LegSpring(k):  # round a leg that runs up +Z through 0, .11 in radius
    n = 14*7; R_ = .155; k.sweep([V((math.cos(i/14*tau)*R_, math.sin(i/14*tau)*R_, .035+.63*(i/n if 14 < i < n-14 else (.5*(i/14)**2+.5*i/14)/7 if i <= 14 else 1-(.5*((n-i)/14)**2+.5*(n-i)/14)/7))) for i in range(n+1)], lambda i: [(math.cos(q/8*tau)*.017, math.sin(q/8*tau)*.017) for q in range(8)], "bright")
    for z0, z1 in ((0, .035), (.665, .70)): k.lathe([(.112, z0), (.185, z0), (.190, z0+.005), (.190, z1-.005), (.185, z1), (.112, z1)], "steel", 28, caps=False)
    for z0, z1 in ((-.055, 0), (.70, .755)): k.lathe([(.112, z0), (.140, z0), (.145, z0+.005), (.145, z1), (.112, z1)], "orange", 28, caps=False); [k.bolt((math.cos(a)*.143, math.sin(a)*.143, (z0+z1)/2), (math.cos(a), math.sin(a), 0), .009, "bright") for a in (0, tau/4, tau/2, tau*.75)]
@model(512, views=((-.5, -1, .35),))
def FootStub(k):  # the Wren has no legs: a short one, from z .30 at the net's rim down to the pad
    k.cyl((0, 0, .06), (0, 0, .46), .055, "steel", n=20); k.lathe([(.10, .10), (.13, .10), (.14, .12), (.14, .15), (.055, .19)], "steel", 24, caps=False); k.box((0, 0, .46), (.20, .16, .018), "steel", .003); [k.bolt((i*.07, j*.05, .469), Z, .010, "bright", True) for i in (-1, 1) for j in (-1, 1)]; [k.plate([(0, 0), (.07, 0), (0, -.12)], .008, "steel", Matrix.Rotation(a, 4, "Z") @ Matrix.Translation((.052, -.004, .452))) for a in (0, tau/4, tau/2, tau*.75)]
@model(512, views=((-.6, -1, .4),))
def RadFin(k):  # root along X at z 0, the panel standing up +Z
    W, H = 2.2, .90; z0 = .17
    k.box((0, 0, z0+H/2), (W-.05, .022, H-.05), "radiatorp", .003); [k.box((-W/2+.10+i*.10, 0, z0+H/2), (.012, .040, H-.09), "radiatorp", .002) for i in range(21)]
    for s in (-1, 1): k.box((0, 0, z0+H/2+s*(H/2-.0175)), (W, .050, .035), "white", .005); k.box((s*(W/2-.0175), 0, z0+H/2), (.035, .050, H-.07), "white", .005)
    for y in (-.032, .032): k.pipe([(-W/2+.16, y, .02), (-W/2+.16, y, .115), (W/2-.16, y, .115), (W/2-.16, y, .02)], .016, "bright", 10, .06)
    for x in (-.70, 0, .70): k.box((x, 0, .10), (.05, .115, .17), "steel", .005); k.box((x, 0, .008), (.14, .20, .016), "steel", .003); [k.bolt((x+i*.05, j*.075, .016), Z, .010, "bright") for i in (-1, 1) for j in (-1, 1)]
    k.lathe([(.024, 0), (.024, .03), (.030, .034), (.030, .055), (.020, .06)], "steel", 6, (-W/2+.16, -.032, .06), Z, smooth=False); k.lathe([(.024, 0), (.024, .03), (.030, .034), (.030, .055), (.020, .06)], "steel", 6, (W/2-.16, .032, .06), Z, smooth=False)
finish("struck", (.36, .355, .34), .36, 1, chip=0, scratch=1.0, grime=.55, wob=.24, relief=.0010)
def bow(name, w, h, hole=0, bend=.05):  # the front of it is -X. x 0 is the skin it is bolted to
    def f(k):
        c = .07; n = 24; fx = lambda y: -.050+bend*(2*y/w)**2*0-.0; R_ = random.Random(len(name)); D_ = [(R_.uniform(-.42, .42)*w, R_.uniform(-.40, .40)*h, R_.uniform(.05, .13), R_.uniform(.004, .011)) for _ in range(9)]  # it has met rocks
        dent = lambda y, z: sum(d*math.exp(-((y-a)**2+(z-b)**2)/(q*q)) for a, b, q, d in D_)+.020*max(0, (abs(2*y/w)-.86)/.14)**2
        cols = [-w/2+w*i/40 for i in range(41)]; rows = [-h/2+h*i/20 for i in range(21)]; inside = lambda y, z: (not hole or math.hypot(y, z) > hole) and abs(y)-(w/2-c)+abs(z)-(h/2-c) < c+1e-6
        G = {}
        for i, y in enumerate(cols):
            for j, z in enumerate(rows):
                yy, zz = y, z
                if hole and 1e-6 < math.hypot(y, z) < hole*1.18 and math.hypot(y, z) > hole*.72: q = hole/math.hypot(y, z); yy, zz = y*q, z*q
                over = abs(yy)-(w/2-c)+abs(zz)-(h/2-c)-c
                if abs(yy) > w/2-c and abs(zz) > h/2-c and over > 0: yy -= math.copysign(over/2, yy); zz -= math.copysign(over/2, zz)
                G[i, j] = (yy, zz)
        F = {}; B = {}
        V_ = lambda D__, q, x: D__.setdefault(q, k.bm.verts.new((x, *G[q])))
        fs = []; E_ = {}
        for i in range(40):
            for j in range(20):
                q = [(i, j), (i+1, j), (i+1, j+1), (i, j+1)]; m = [sum(G[p][a] for p in q)/4 for a in (0, 1)]
                if hole and math.hypot(*m) < hole: continue
                if len({(round(G[p][0], 5), round(G[p][1], 5)) for p in q}) < 4: q = [p for a, p in enumerate(q) if (round(G[p][0], 5), round(G[p][1], 5)) not in {(round(G[z_][0], 5), round(G[z_][1], 5)) for z_ in q[:a]}]
                if len(q) < 3: continue
                fs.append(k.bm.faces.new([V_(F, p, -.058+dent(*G[p])) for p in q])); fs.append(k.bm.faces.new([V_(B, p, -.040+dent(*G[p])) for p in q][::-1]))
                for a, b in zip(q, q[1:]+q[:1]): E_[(b, a)] = 0 if (a, b) in E_ and not E_.pop((a, b)) else 1
        k.faces(fs, "struck"); rim = [k.bm.faces.new((F[b], F[a], B[a], B[b])) for (a, b), v in E_.items() if v]; k.faces(rim, "struck", False)
        nx = max(4, round(w/.28)); nz = max(2, round(h/.28)); P_ = [(-w/2+.06+(w-.12)*i/nx, s*(h/2-.05)) for i in range(1, nx) for s in (-1, 1)]+[(s*(w/2-.05), -h/2+.09+(h-.18)*j/nz) for j in range(nz+1) for s in (-1, 1)]
        for y, z in P_: k.bolt((-.058+dent(y, z), y, z), -X, .014, "bright")
        for s in (-1, 1): k.box((-.020, s*(w/2-.22), 0), (.040, .06, h-.10), "steel", .003); k.box((-.020, 0, s*(h/2-.05)), (.040, w-.6, .05), "steel", .003)
    f.__name__ = "BowPlate"+name; model(512, views=((-1, -.55, .3),))(f)
for q in (("Wren", 1.9, .56), ("Heron", 2.3, .62), ("Auk", 3.4, 1.7), ("Tern", 1.8, .92, .36), ("Pelican", 1.9, 1.04, .40)): bow(*q)
@model(512, views=((-.5, -1, .35, -.0, 0, 0, .8), (-.4, -1, .3, 1.0, 0, 0, .35)))
def Rod(k):  # 2.4 m, out past the nose
    k.cyl((.0, 0, .0), (-2.34, 0, 0), .030, "bright", .024, 18); k.lathe([(0, 0), (.030, .006), (.050, .030), (.054, .055), (.046, .085), (.026, .105)], "bright", 20, (-2.44, 0, 0), X); k.lathe([(.031, 0), (.043, .004), (.045, .010), (.045, .13), (.043, .136), (.030, .14)], "orange", 20, (-1.96, 0, 0), X)
    k.box((-.012, 0, 0), (.024, .24, .24), "steel", .004); [k.bolt((-.024, i*.085, j*.085), -X, .013, "bright", True) for i in (-1, 1) for j in (-1, 1)]; k.lathe([(.034, 0), (.066, 0), (.066, .16), (.060, .17), (.034, .17)], "steel", 20, (-.024, 0, 0), -X, caps=False); [k.plate([(0, 0), (.13, 0), (0, .055)], .010, "steel", Matrix.Rotation(a, 4, "X") @ Matrix(((-1, 0, 0, -.024), (0, 1, 0, -.005), (0, 0, 1, .060), (0, 0, 0, 1)))) for a in (0, tau/4, tau/2, tau*.75)]
    k.box((-.24, 0, 0), (.055, .12, .085), "steel", .006); [k.bolt((-.24, s*.045, .0425), Z, .010, "bright") for s in (-1, 1)]; k.pipe([(-.25, .04, .045), (-.12, .09, .08), (-.03, .10, .02)], .008, "rubber", 6, .04)
@model(1024, views=((-.6, -1, -.25),))
def BellyTank(k):  # hangs from z 0
    z = -.66; R_ = .45; p = [(0, -1.30)]+[(R_*math.sin(a), -1.0-.30*math.cos(a)) for a in [i/8*tau/4 for i in range(1, 9)]]; p += [(r, -x) for r, x in p[::-1]]; k.lathe(p, "white", 40, (0, 0, z), X, caps=False); [k.lathe([(R_, x-.012), (R_+.004, x-.006), (R_+.004, x+.006), (R_, x+.012)], "white", 40, (0, 0, z), X, caps=False) for x in (-1.0, 0, 1.0)]
    for x in (-.62, .62):
        k.lathe([(R_, x-.032), (R_+.007, x-.032), (R_+.007, x+.032), (R_, x+.032)], "bright", 40, (0, 0, z), X, caps=False)
        for s in (-1, 1): k.pipe([(x, s*(R_+.02), z+.05), (x, s*.40, -.02)], .017, "steel", 8); k.box((x, s*(R_+.018), z+.03), (.075, .03, .10), "steel", .004); k.bolt((x, s*(R_+.033), z+.0), (0, s, 0), .011, "bright", True); k.box((x, s*.40, -.010), (.14, .10, .020), "steel", .003); k.pipe([(x-.30*(1 if x > 0 else -1), s*.40, -.02), (x, s*(R_+.02), z+.09)], .012, "steel", 8)
        k.pipe([(x, 0, z+R_+.004), (x, 0, -.012)], .02, "steel", 8); k.box((x, 0, -.010), (.12, .12, .020), "steel", .003)
    k.lathe([(.075, 0), (.075, .025), (.05, .03), (.05, .06)], "steel", 20, (-.10, 0, z+R_-.01), Z); k.pipe([(-.10, 0, z+R_+.03), (-.10, 0, -.10), (-.34, 0, -.075), (-.34, 0, 0)], .026, "bright", 10, .07); k.lathe([(.05, 0), (.05, .06), (.034, .07)], "steel", 6, (-.10, 0, z+R_+.05), Z, smooth=False); k.lathe([(.06, 0), (.06, .02), (.03, .026), (.03, .07), (.0, .075)], "steel", 16, (1.285, 0, z), X)
@model(512, views=((-.6, -1, .5),))
def BellyRack(k):
    L, W, H = 3.0, 1.0, .40; t = -.16
    for s in (-1, 1): k.pipe([(-L/2, s*W/2, t), (-L/2, s*W/2, t-H), (L/2, s*W/2, t-H), (L/2, s*W/2, t)], .026, "grey", 12, .09); k.pipe([(-L/2, s*W/2, t), (L/2, s*W/2, t)], .026, "grey", 12); [k.pipe([(x, s*W/2, t), (x, s*W/2, t-H)], .019, "grey", 10) for x in (-.75, 0, .75)]
    for x in (-L/2, -.75, .0, .75, L/2): k.pipe([(x, -W/2, t-H), (x, W/2, t-H)], .019, "grey", 10)
    for x in (-1.1, 1.1): k.pipe([(x, -W/2, t), (x, W/2, t)], .024, "grey", 10); [(k.pipe([(x, s*.36, t), (x, s*.36, -.01)], .022, "steel", 10), k.box((x, s*.36, -.008), (.13, .13, .016), "steel", .003), [k.bolt((x+i*.045, s*.36, -.016), -Z, .009, "bright") for i in (-1, 1)]) for s in (-1, 1)]
    for i, y in enumerate((-.29, 0, .29)):
        x = (-.04, .05, .0)[i]; z = t-H+.022; [k.box((x, y, z+q), (3.25, .15, .012), "beam", .002) for q in (.006, .196)]; k.box((x, y, z+.10), (3.25, .010, .18), "beam", .001)
    for x in (-.95, .95):
        k.sweep([V((x, -W/2-.03, t-H+.05)), V((x, -.40, t-H+.232)), V((x, 0, t-H+.236)), V((x, .40, t-H+.232)), V((x, W/2+.03, t-H+.05))], lambda i: [(-.026, -.0018), (.026, -.0018), (.026, .0018), (-.026, .0018)], "ystrap", up=X, smooth=False); k.box((x, -.30, t-H+.242), (.07, .11, .022), "steel", .004)
finish("beam", (.30, .275, .25), .6, .8, chip=0, scratch=.6, grime=.6, wob=.25)
def tufted(k, fn, nu, nv, su, sv, wrap, deep=.035):  # cloth pulled down along the seams. fn(u, v, lift) gives the place
    P_ = [[None]*(nv+1) for _ in range(nu)]
    for i in range(nu):
        for j in range(nv+1): a, b = abs(math.sin(math.pi*i/su)), abs(math.sin(math.pi*j/sv)); P_[i][j] = k.bm.verts.new(fn(i/nu, j/nv, deep*(a*b)**.38))
    k.faces([k.bm.faces.new((P_[i][j], P_[(i+1) % nu][j], P_[(i+1) % nu][j+1], P_[i][j+1])) for i in range(nu if wrap else nu-1) for j in range(nv)], "quilt"); return P_
@model(1024, views=((-.6, -1, .35),))
def QuiltBall(k):  # over a round tank 1 m in radius. Open at the two ends, where the struts and pipes go in
    a0 = .42; S_ = 24; at = lambda u, v, h: V((-math.cos(a0+v*(math.pi-2*a0)), math.sin(a0+v*(math.pi-2*a0))*math.cos(u*tau), math.sin(a0+v*(math.pi-2*a0))*math.sin(u*tau)))*(1.012+h); tufted(k, at, S_*6, 48, 6, 6, True)
    for v in (0, 1): torus(k, math.sin(a0)*1.02, .014, "quilt", (-math.cos(a0)*1.02*(1 if v == 0 else -1), 0, 0), X, 48)
    for v in (.25, .75): b = a0+v*(math.pi-2*a0); r, x = math.sin(b)*1.058, -math.cos(b)*1.058; k.lathe([(r, x-.018), (r+.004, x-.018), (r+.004, x+.018), (r, x+.018)], "strap", 72, (0, 0, 0), X, caps=False)
    lace(k, lambda t, s: at(-.10+s*.006, t, .046), 16)
def lace(k, at, n):  # two rows of eyelets and one cord between them
    pts = []
    for i in range(n+1): t = .03+.94*i/n; L, R_ = at(t, -1), at(t, 1); nr = (L+R_).normalized(); [k.lathe([(.006, 0), (.013, 0), (.013, .005), (.006, .006)], "bright", 10, p, nr, caps=False) for p in (L, R_)]; pts += [L+nr*.008, R_+nr*.008] if i % 2 == 0 else [R_+nr*.008, L+nr*.008]
    k.pipe(pts, .0055, "rope", 6, .01)
@model(1024, views=((-.6, -1, .35),))
def QuiltDrum(k):  # round the engine drum, 1 m in radius, from x 0 to .5
    S_ = 24; at = lambda u, v, h: V((v*.5, math.cos(u*tau)*(1.012+h), math.sin(u*tau)*(1.012+h))); tufted(k, at, S_*6, 12, 6, 6, True, .030); [torus(k, 1.016, .013, "quilt", (x, 0, 0), X, 72) for x in (0, .5)]; k.lathe([(1.046, .232), (1.051, .232), (1.051, .268), (1.046, .268)], "strap", 72, (0, 0, 0), X, caps=False)
def arm_(k, lamp):  # bolted under the hull at z 0, reaching forward and down
    a, b, c = V((0, 0, -.16)), V((-.62, 0, -.52)), V((-1.38, 0, -.38)); k.box((0, 0, -.010), (.26, .22, .020), "steel", .004); [k.bolt((i*.095, j*.075, -.020), -Z, .012, "bright") for i in (-1, 1) for j in (-1, 1)]; k.lathe([(.075, 0), (.075, .04), (.060, .05), (.060, .11)], "dark", 24, (0, 0, -.02), -Z)
    for p, r in ((a, .066), (b, .058), (c, .045)): k.lathe([(r*.55, -r*1.45), (r*.9, -r*1.4), (r, -r*1.25), (r, r*1.25), (r*.9, r*1.4), (r*.55, r*1.45)], "dark", 24, p, Y); [k.bolt(p+Y*s*r*1.45, Y*s, r*.28, "bright") for s in (-1, 1)]
    for p, q, r in ((a, b, .042), (b, c, .034)): d = (q-p).normalized(); k.cyl(p+d*.05, q-d*.045, r, "white", r*.92, 20); k.lathe([(r*1.0, 0), (r*1.22, .004), (r*1.22, .045), (r*1.0, .05)], "orange" if p is b else "dark", 20, p+d*.10, d, caps=False); k.lathe([(r*.95, 0), (r*1.2, .004), (r*1.2, .03), (r*.95, .034)], "steel", 20, q-d*.09, d, caps=False)
    k.pipe([(.03, .07, -.03), (0, .075, -.16), a.lerp(b, .5)+V((0, .062, .02)), b+V((0, .10, .03)), b.lerp(c, .5)+V((0, .052, .02)), c+V((.05, .04, 0))], .009, "rubber", 6, .08); d = V((-.97, 0, -.24)).normalized(); k.cyl(c+d*.03, c+d*.13, .030, "steel", n=18)
    if lamp: k.box(c+d*.15, (.05, .16, .05), "steel", .005); lamp_(k, c+d*.27, .075, d)
    else:
        e = c+d*.13; k.lathe([(.030, 0), (.048, .006), (.048, .04), (.030, .05)], "dark", 20, e, d); u = d.cross(Y)
        for s in (-1, 1): p = e+d*.045; k.sweep([p+u*s*.03, p+u*s*.085+d*.05, p+u*s*.085+d*.13, p+u*s*.022+d*.215], lambda i: [(-.022, -.009), (.022, -.009), (.022, .009), (-.022, .009)], "steel", up=Y, smooth=False); k.box(p+u*s*.026+d*.185, (.075, .05, .014), "rubber", .003, Matrix((d*-1, Y, u)).transposed() if False else V((0, 0, 1)).rotation_difference((-u*s+d*.55).normalized()).to_matrix()); k.bolt(p+u*s*.085+d*.05+Y*.022, Y, .010, "bright")
@model(512, views=((-.6, -1, .1),))
def ArmLamp(k): arm_(k, True)
@model(512, views=((-.6, -1, .1),))
def ArmGrip(k): arm_(k, False)
