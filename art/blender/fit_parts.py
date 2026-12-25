# ==== what the player buys for the boat ==== (run inside keeps.py by fit.py). Drawn as they sit on a boat: nose to -X, up +Z, the outside of a side towards -Y. The middle of the mounting face is at 0
exec(pathlib.Path(__file__).with_name("keeps_ship.py").read_text()); D.clear()
def crinkled(s, c, r, m, h, e, big, mid, f):  # foil pressed on by hand: flat facets with sharp folds between them
    v = s.add("ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE"); s.put(v.inputs["Vector"], s.co); v.inputs["Scale"].default_value = 14; w = s.add("ShaderNodeTexVoronoi"); s.put(w.inputs["Vector"], s.co); w.inputs["Scale"].default_value = 37
    return c, s.f("ADD", r, s.f("MULTIPLY", s.f("SUBTRACT", mid, .5), .18)), m, s.f("ADD", s.f("MULTIPLY", s.f("MINIMUM", v.outputs[0], .25), 5.5), s.f("ADD", s.f("MULTIPLY", w.outputs[0], 1.6), s.f("MULTIPLY", mid, 2.2)))
finish("foil", (.86, .55, .16), .20, 1, chip=0, scratch=0, grime=.16, wob=.08, relief=.0045, extra=crinkled)
def cast_(s, c, r, m, h, e, big, mid, f): v = s.add("ShaderNodeTexVoronoi"); s.put(v.inputs["Vector"], s.co); v.inputs["Scale"].default_value = 60; p = s.step(v.outputs[0], .10, .28); return s.mix(s.f("MULTIPLY", s.step(e, .1, .6), .5), s.mix(p, tuple(v_*.45 for v_ in (.115, .108, .100)), c), (.24, .23, .215)), r, m, s.f("ADD", h, s.f("ADD", s.f("MULTIPLY", p, 1.3), s.f("MULTIPLY", s.noise(160, 3, .7), .5)))
finish("block", (.115, .108, .100), .90, chip=0, scratch=0, grime=.30, wob=.22, relief=.004, extra=cast_)
def rimed(s, c, r, m, h, e, big, mid, f): k = s.step(s.f("ADD", s.noise(12, 5, .7, off=7), s.f("MULTIPLY", big, .4)), .52, .74); return s.mix(k, c, (.82, .85, .87)), s.num(k, r, .82), s.num(k, m, 0), s.f("ADD", h, s.f("MULTIPLY", k, s.f("MULTIPLY", s.noise(120, 4, .8), 3)))
finish("frost", (.55, .55, .54), .36, 1, chip=0, scratch=.3, grime=.1, relief=.0012, extra=rimed); finish("blue", (.045, .13, .27), .48, chip=.34)
def grit(s, c, r, m, h, e, big, mid, f): v = s.add("ShaderNodeTexVoronoi"); s.put(v.inputs["Vector"], s.co); v.inputs["Scale"].default_value = 75; k = s.step(v.outputs[0], .52, .20); return s.mix(k, (.16, .145, .12), (.42, .43, .43)), s.num(k, .55, .10), .9, s.f("ADD", h, s.f("MULTIPLY", k, 2.4))
finish("grit", (.3, .3, .3), .4, 1, chip=0, scratch=0, grime=.1, relief=.004, extra=grit); finish("cord", (.50, .47, .40), .85, chip=0, scratch=0, grime=.55, wob=.2); finish("bronze", (.36, .235, .115), .36, 1, chip=0, scratch=.5, grime=.4, wob=.14)
finish("white2", (.66, .65, .62), .55, chip=.16); finish("red", (.36, .040, .022), .5, chip=.32); finish("dial", (.70, .69, .64), .45, chip=0, scratch=0, grime=.12, wob=.04); finish("glassy", (.012, .016, .024), .06, chip=0, scratch=0, grime=.03, wob=.05)
sgn = (-1, 1); frame = lambda x, y, z: Matrix((V(x), V(y), V(z))).transposed()
def pad(k, w, h, t=.014, c=(0, 0, 0), n=-Y, mat="steel", nb=2):  # a plate lying against the hull, with its bolts. n: away from the hull
    n = V(n); u = X if abs(n.x) < .9 else Y; q = n.cross(u); k.box(V(c)+n*t/2, (w, h, t), mat, .003, frame(u, q, n))
    for i in range(nb):
        for s in sgn: k.bolt(V(c)+n*t+u*(w/2-.03)*((2*i/(nb-1)-1) if nb > 1 else 0)+q*s*(h/2-.028), n, .012, "bright")
def tube(k, a, b, r, mat="grey", n=12): k.cyl(a, b, r, mat, n=n)
def plug(k, p, d, r=.020): k.lathe([(r*.9, 0), (r*1.15, .004), (r*1.15, .026), (r*.9, .030), (r*.8, .055), (r*.45, .062)], "steel", 12, p, d)
def casing(k, c, d, mat="white2", lid=True, fins=0):  # an electronics box: a body, a lid on four screws, a label plate, cooling ribs on the back
    c = V(c); k.box(c, d, mat, .010)
    if lid: k.box(c+V((0, 0, d[2]/2+.006)), (d[0]-.03, d[1]-.03, .012), mat, .004); [k.bolt(c+V((i*(d[0]/2-.035), j*(d[1]/2-.035), d[2]/2+.012)), Z, .007, "bright") for i in sgn for j in sgn]
    k.box(c+V((0, -d[1]/2-.002, d[2]*.12)), (d[0]*.42, .005, d[2]*.34), "dark", .001); [k.box(c+V((-d[0]*.5+(i+.5)*d[0]/fins, d[1]/2+.012, 0)), (.006, .026, d[2]*.8), "dark", .001) for i in range(fins)]
def whip(k, p, L, r=.011): p = V(p); k.lathe([(.040, 0), (.040, .012), (.026, .018), (.026, .05), (.018, .06), (.018, .10)], "dark", 14, p, Z); k.lathe([(r, .09), (r*.62, L*.6), (r*.4, L), (r*1.1, L+.002), (r*1.1, L+.016), (0, L+.02)], "steel", 7, p, Z)
def coil(k, a, d, R_, r, turns, pitch, mat, n=14, m=6):  # a pipe wound round an axis
    d = V(d).normalized(); u = d.orthogonal().normalized(); w = d.cross(u); a = V(a); k.sweep([a+d*(pitch*i/n)+(u*math.cos(i/n*tau)+w*math.sin(i/n*tau))*R_ for i in range(int(turns*n)+1)], lambda i: [(math.cos(q/m*tau)*r, math.sin(q/m*tau)*r) for q in range(m)], mat)
SIDE = dict(views=((-.7, -1, .45), (.5, -1, .2)))
@model(1024, **SIDE)
def FtSaw(k):  # a toothed disc on a two-part arm, folded beside the basket
    pad(k, .30, .26, .018); k.lathe([(.085, .018), (.085, .06), (.070, .075), (.070, .13)], "dark", 24, (0, 0, 0), -Y); a, b, c = V((0, -.17, 0)), V((-.20, -.24, -.46)), V((-.46, -.30, -.80))
    for p, r, h in ((a, .085, .11), (b, .072, .10), (c, .070, .09)): k.lathe([(r*.6, -h-.004), (r*.92, -h), (r, -h*.88), (r, h*.88), (r*.92, h), (r*.6, h+.004)], "dark", 24, p, Y); [k.bolt(p+Y*s*(h+.003), Y*s, r*.30, "bright") for s in sgn]
    for p, q, w in ((a, b, .10), (b, c, .085)):
        d = (q-p).normalized(); u = d.cross(Y).normalized(); y_ = u.cross(d); F_ = frame(d, y_, u); k.box((p+q)/2, ((q-p).length-.10, .085, w), "white", .012, F_); k.box((p+q)/2+d*.02, (.07, .090, w+.006), "orange", .004, F_)
        e = u*(-.085 if p is a else -.075); k.cyl(p+d*.08+e, p+d*.26+e, .024, "steel", n=12); k.cyl(p+d*.24+e, q-d*.06+e, .014, "bright", n=10); k.box(p+d*.075+e*.75, (.03, .05, .06), "steel", .004, F_)
    k.pipe([(.05, -.09, .05), (-.03, -.10, -.08), a.lerp(b, .5)+V((.10, .06, .0)), b+V((.10, .07, .06)), b.lerp(c, .5)+V((.09, .05, .02)), c+V((.02, .08, .09))], .012, "rubber", 7, .06)
    R_ = .43; y = c.y-.16; n = 40; out = []
    for i in range(n): t = i/n*tau; out += [(c.x+math.cos(t+f*tau/n)*R_*q, c.z+math.sin(t+f*tau/n)*R_*q) for f, q in ((0, .915), (.10, .985), (.16, 1.0), (.42, 1.0), (.62, .935), (.84, .905))]
    k.plate(out, .010, "bright", Matrix.Translation((0, y, 0)), .002); [k.box((c.x+math.cos((i+.29)/n*tau)*R_*.972, y+.005, c.z+math.sin((i+.29)/n*tau)*R_*.972), (.026, .017, .030), "grit", .002, Matrix.Rotation(-(i+.29)/n*tau, 3, "Y")) for i in range(n)]
    k.lathe([(.17, -.004), (.17, .004), (.12, .010), (.085, .012), (.085, .035), (.03, .040)], "steel", 28, (c.x, y, c.z), -Y); [k.bolt((c.x+math.cos(i/6*tau)*.135, y-.008, c.z+math.sin(i/6*tau)*.135), -Y, .012, "bright") for i in range(6)]; k.lathe([(.10, 0), (.10, .012), (.085, .02), (.085, .10)], "dark", 24, (c.x, y+.02, c.z), Y)
    A0, A1 = -.25, 3.35; rim = lambda r, yy: [V((c.x+math.cos(A0+(A1-A0)*i/26)*r, yy, c.z+math.sin(A0+(A1-A0)*i/26)*r)) for i in range(27)]  # the guard over the upper half
    P_ = [rim(.475, y+.050), rim(.475, y-.045), rim(.33, y-.052)]
    for (g, h) in ((P_[0], P_[1]), (P_[1], P_[2])): k.sheet(lambda u, v, g=g, h=h: g[min(26, round(u*26))].lerp(h[min(26, round(u*26))], v), 26, 1, "orange", .005)
    for i in (3, 13, 23): p = P_[0][i]; k.pipe([p, V((c.x, y+.055, c.z)).lerp(p, .8)+V((0, .02, 0)), V((c.x, y+.075, c.z)).lerp(p, .24)], .012, "steel", 8, .03)
def cords(k, W, R0, c, seed=3):  # a net rolled up round c: cords crossing over a dark core, the folds uneven
    q = random.Random(seed); ph = [q.uniform(0, tau) for _ in range(6)]; rr = lambda y, a: R0*(1+.07*math.sin(y*9+ph[0])+.05*math.sin(y*21+a*2+ph[1])+.05*math.sin(a*3+y*5+ph[2]))
    k.lathe([(rr(y, 0)*.90, y) for y in [-W/2+W*i/40 for i in range(41)]], "black", 20, c, Y); N = 11
    for s in sgn:
        for j in range(N):
            pts = []
            for i in range(57): y = -W/2+W*i/56; a = j/N*tau+s*y*4.2+.10*math.sin(y*13+j); pts.append(c+V((math.cos(a)*rr(y, a), y, math.sin(a)*rr(y, a))))
            k.sweep(pts, lambda i: [(.0085, 0), (0, .0085), (-.0085, 0), (0, -.0085)], "cord")
@model(1024, views=((-1, -.75, .5), (.6, -1, .3)))
def FtNet(k):  # 0 is on the roof midway between the two feet; the roll is carried out ahead
    W = 2.0; c = V((-1.05, 0, .52)); cords(k, W, .135, c)
    for y in (-.62, 0, .62): k.lathe([(.150, -.024), (.160, -.024), (.160, .024), (.150, .024)], "strap", 26, c+Y*y, Y, caps=False); k.box(c+V((0, y, .165)), (.06, .058, .018), "steel", .003)
    for s in sgn:
        pad(k, .24, .17, .016, (0, s*.90, 0), Z); [k.plate([(-.07, 0), (.07, 0), (.03, .14), (-.03, .14)], .010, "steel", Matrix.Translation((0, s*.90+o-.005, .014))) for o in (-.045, .045)]; k.cyl((0, s*.90-.065, .10), (0, s*.90+.065, .10), .016, "bright", n=12)
        p, q = V((0, s*.90, .10)), c+V((.10, s*(W/2+.07), -.04)); d = (q-p).normalized(); k.cyl(p+d*.02, p.lerp(q, .56), .034, "white", n=16); k.cyl(p.lerp(q, .52), q, .024, "bright", n=14); k.lathe([(.034, 0), (.043, .004), (.043, .05), (.034, .054)], "orange", 16, p.lerp(q, .52), d, caps=False)
        g = V((-.30, s*.90, 0)); pad(k, .15, .13, .012, tuple(g), Z); k.cyl(g+Z*.03, p.lerp(q, .50)-Z*.03, .017, "steel", n=10); k.box(g+Z*.03, (.05, .03, .05), "steel", .004); k.box(p.lerp(q, .50)-Z*.03, (.06, .03, .05), "steel", .004)
        e = c+V((0, s*(W/2+.045), 0)); k.lathe([(.05, 0), (.17, .004), (.175, .012), (.175, .020), (.05, .026)], "steel", 28, e-Y*.013, Y); k.box(e+V((.05, s*.03, -.02)), (.16, .03, .07), "steel", .005); k.bolt(e+Y*s*.016, Y*s, .022, "bright", True)
        k.lathe([(0, -.045), (.030, -.036), (.045, 0), (.030, .036), (0, .045)], "steel", 12, c+V((-.14, s*W*.44, -.13)), Z); k.pipe([c+V((-.14, s*W*.44, -.09)), c+V((-.11, s*W*.42, -.02))], .006, "rope", 6, 0)
    k.cyl(c+V((.17, -.62, -.10)), c+V((.17, .62, -.10)), .016, "steel", n=10); [k.pipe([c+V((.17, s*.62, -.10)), c+V((.12, s*.80, -.06)), c+V((.10, s*1.04, -.04))], .014, "steel", 8, .03) for s in sgn]
def collar(k, hy, hz, x=0, w=.07, mat="steel"):  # a square clamp round an arm that runs along X
    t = .020; [k.box((x, s*(hy+t/2), 0), (w, t, hz*2+t*2+.05), mat, .004) for s in sgn]; [k.box((x, 0, s*(hz+t/2)), (w, hy*2, t), mat, .004) for s in sgn]; [(k.box((x, sy*(hy+.035), sz*(hz+.012)), (w, .05, .018), mat, .003), k.bolt((x, sy*(hy+.040), sz*(hz+.021)), Z*sz, .012, "bright", True)) for sy in sgn for sz in sgn]
@model(512, **SIDE)
def FtGauge(k):  # on the forearm, which is about .24 by .30: two clamps with a sensing bar between them, and a dial
    collar(k, .125, .155, -.17); collar(k, .125, .155, .17); y = -.165; k.box((0, y, -.05), (.40, .026, .05), "bright", .004); [k.box((x, y-.016, -.05), (.05, .010, .036), "bronze", .001) for x in (-.07, 0, .07)]; k.pipe([(-.07, y-.020, -.05), (-.02, y-.05, -.08), (.05, y-.04, -.10), (.09, y-.04, .0)], .006, "ystrap", 6, .03)
    c = V((.02, y-.02, .085)); k.box(c+Y*.015, (.16, .05, .12), "dark", .008); k.lathe([(.105, 0), (.112, .006), (.112, .050), (.105, .058), (.094, .058), (.092, .044)], "steel", 32, c, -Y, caps=False); k.lathe([(0, .042), (.094, .042)], "dial", 32, c, -Y, caps=False); f = c-Y*.0435
    for i in range(13): a = math.radians(220-i*260/12); k.box(f+V((math.cos(a)*.078, 0, math.sin(a)*.078)), (.020 if i % 3 == 0 else .011, .002, .0045), "red" if i > 9 else "black", 0, Matrix.Rotation(-a, 3, "Y"))
    a = math.radians(70); k.box(f+V((math.cos(a)*.030, -.004, math.sin(a)*.030)), (.092, .003, .006), "red", 0, Matrix.Rotation(-a, 3, "Y")); k.lathe([(.011, 0), (.011, .008), (.0, .009)], "black", 12, f, -Y); plug(k, c+V((.085, 0, .0)), X); k.pipe([c+V((.14, 0, 0)), c+V((.24, .01, .01)), (.30, -.10, .16), (.42, -.06, .165)], .010, "rubber", 7, .05)
@model(1024, views=((-1, -.8, -.25), (.6, -1, .3)))
def FtFour(k):  # four drums that strike together, on a cross. Mounted by its back at x 0, facing -X
    pad(k, .24, .24, .016, (0, 0, 0), -X); k.lathe([(.075, 0), (.075, .12), (.09, .13), (.09, .20)], "dark", 24, (0, 0, 0), -X); c = V((-.18, 0, 0))
    for sy in sgn:
        for sz in sgn:
            p = c+V((0, sy*.30, sz*.30)); d = (p-c).normalized(); k.box((c+p)/2, ((p-c).length, .05, .05), "white", .006, frame(d, X.cross(d), X)); k.lathe([(.135, 0), (.145, .008), (.145, .10), (.150, .104), (.150, .118), (.132, .124)], "white", 28, p+X*.03, -X); k.lathe([(.132, .118), (.120, .108), (.090, .116), (.070, .106), (.045, .116), (.040, .135), (0, .140)], "bronze", 28, p+X*.03, -X, caps=False); k.lathe([(.146, .04), (.152, .042), (.152, .066), (.146, .068)], "orange", 28, p+X*.03, -X, caps=False)
            [k.bolt(p+V((-.088, math.cos(i/6*tau)*.141, math.sin(i/6*tau)*.141)), -X, .006, "bright") for i in range(6)]; k.lathe([(.06, 0), (.06, .06), (.045, .07)], "dark", 18, p+X*.03, X); k.pipe([p+V((.08, 0, 0)), p*.7+c*.3+V((.10, 0, .02)), c+V((.09, sy*.06, sz*.05))], .009, "rubber", 6, .05)
def cage(k, L, W, H, shelves, post="orange", tube_="grey", gap=.16):  # open racks hung on a side: back at y -gap, the front towards -Y. Middle of the back's upper edge at 0
    y0, y1 = -gap, -gap-W; r = .024; mid = [0] if L > 1.6 else []
    for y in (y0, y1): [k.box((x, y, -H/2), (.05, .05, H), post if abs(x) > L/2-.01 else tube_, .006) for x in [-L/2, L/2]+mid]
    for z in shelves:
        for y in (y0, y1): tube(k, (-L/2, y, z), (L/2, y, z), r, tube_)
        [tube(k, (x, y0, z), (x, y1, z), r, tube_) for x in (-L/2, L/2)]
    for z in [q for q in shelves if q < -.05]: k.box((0, (y0+y1)/2, z-.004), (L-.05, W-.05, .006), "dark", 0); n = round(L/.11); [k.box((-L/2+.05+i*(L-.1)/n, (y0+y1)/2, z+.006), (.012, W-.05, .022), "steel", 0) for i in range(n+1)]
    for x in (-L/2, L/2): k.pipe([(x, y0, -H+.05), (x, y1, -.05)], .012, "steel", 7, 0)
    n = 2 if L > 1.6 else 1
    for i in range(n): xa = -L/2+i*L/n; xb = xa+L/n; k.pipe([(xa+.03, y0, -H+.05), (xb-.03, y0, -.05)], .012, "steel", 7, 0); k.pipe([(xa+.03, y0, -.05), (xb-.03, y0, -H+.05)], .012, "steel", 7, 0)
    for x in (-L*.36, L*.36): k.box((x, y0/2, -.03), (.07, -y0+.02, .06), "steel", .005); pad(k, .16, .16, .014, (x, 0, -.03)); k.pipe([(x, y0, -.32), (x, -.01, -.06)], .018, "steel", 8, 0)  # hung from the hull by two arms
def straps(k, L, W, H, xs, gap=.16, mat="ystrap"):
    for x in xs:
        y1 = -gap-W-.034; k.band([(x, y1, -H-.03), (x, y1, .03)], .05, .004, mat, -Y); k.band([(x, -gap+.02, .034), (x, y1, .034)], .05, .004, mat, Z); k.box((x, y1-.010, -H*.42), (.075, .022, .12), "steel", .004); k.box((x, y1-.022, -H*.42+.02), (.05, .014, .05), "bright", .003); k.box((x+.004, y1-.006, -H*.42-.17), (.044, .004, .20), mat, 0)
        [k.box((x, y1, z), (.07, .02, .035), "steel", .003) for z in (-H-.02, .02)]
@model(1024, **SIDE)
def FtRack(k): cage(k, 2.0, .62, .92, (0, -.90)); straps(k, 2.0, .62, .92, (-.66, -.20, .28, .72))
@model(1024, **SIDE)
def FtDeep(k):  # taller, two floors, a roof against grit, a rail to run a load along
    L, W, H = 2.6, .86, 1.60; cage(k, L, W, H, (0, -.80, -1.58), "blue", "white"); straps(k, L, W, H, (-1.0, -.42, .30, .95), mat="strap"); y1 = -.16-W
    k.sheet(lambda u, v: (-L/2-.03+u*(L+.06), -.13-v*(W+.06), .045+.010*(1 if round(u*52) % 2 else 0)), 52, 1, "grey", .004); k.box((0, y1-.036, -1.52), (L-.12, .012, .09), "yellow", .003); k.pipe([(-L/2, y1-.03, -.36), (-L/2, y1-.12, -.36), (L/2, y1-.12, -.36), (L/2, y1-.03, -.36)], .016, "yellow", 8, .06)
@model(1024, **SIDE)
def FtTank(k):  # stands on a strut: mount at z 0, tank above it. Four latches let it go
    R_, L, z = .50, .80, .98; e = R_*.86; k.lathe([(math.sin(a)*R_, -L/2-math.cos(a)*e) for a in [math.pi/2*i/9 for i in range(10)]]+[(R_*(1+.004*math.sin(i*2.1)), -L/2+L*i/8) for i in range(1, 8)]+[(math.cos(a)*R_, L/2+math.sin(a)*e) for a in [math.pi/2*i/9 for i in range(10)]], "foil", 48, (0, 0, z), X)
    for x in (-.32, .32): k.lathe([(R_+.004, x-.030), (R_+.013, x-.030), (R_+.013, x+.030), (R_+.004, x+.030)], "steel", 48, (0, 0, z), X, caps=False); k.box((x, 0, z+R_+.02), (.075, .13, .03), "steel", .005); [k.bolt((x, s*.035, z+R_+.035), Z, .013, "bright", True) for s in sgn]
    for s in sgn: k.lathe([(.12, 0), (.12, .018), (.07, .03), (.07, .07), (.045, .08)], "steel", 24, (s*(L/2+e-.012), 0, z), X*s)
    k.box((0, 0, .40), (.86, .17, .055), "white", .010); k.box((0, 0, .022), (.60, .34, .024), "steel", .005); [k.bolt((x, y, .034), Z, .015, "bright", True) for x in (-.25, 0, .25) for y in (-.13, .13)]
    for s in sgn: k.box((s*.17, 0, .21), (.075, .11, .38), "white", .010, Matrix.Rotation(s*.28, 3, "Y")); k.box((s*.32, 0, .46), (.10, .24, .08), "red", .010); [k.pipe([(s*.32, t*.09, .47), (s*.32, t*.26, .54), (s*.32, t*.40, z-.30)], .020, "steel", 8, .06) for t in sgn]; [k.box((s*.32, t*.135, .47), (.07, .03, .06), "yellow", .004) for t in sgn]
    q = L/2+e; k.pipe([(q+.06, 0, z), (q+.17, 0, z), (q+.17, 0, .30), (.36, 0, .12), (.22, 0, .03)], .028, "bright", 10, .10); k.lathe([(.045, 0), (.06, .005), (.06, .055), (.045, .06)], "steel", 6, (q+.17, 0, .55), Z, smooth=False); k.lathe([(.05, 0), (.05, .014), (.012, .018), (.012, .05), (0, .05)], "red", 16, (q+.21, 0, .58), X)
@model(1024, **SIDE)
def FtVanes(k):  # black fins across two hot pipes, clamped to an arm of about .30 by .30 that runs along X. Fins towards -Y
    collar(k, .15, .15, -.20); collar(k, .15, .15, .20); y = -.30
    for x in (-.20, .20): k.box((x, -.205, 0), (.05, .08, .16), "steel", .005)
    for i in range(12): x = -.30+i*.60/11; k.plate([(-.15, -.19), (.15, -.19), (.17, -.15), (.17, .15), (.15, .19), (-.15, .19), (-.17, .15), (-.17, -.15)], .007, "radiatorp", Matrix.Translation((x, y-.07, 0)) @ Matrix.Rotation(math.pi/2, 4, "Z") @ Matrix.Translation((0, -.0035, 0)), .001)
    for z in (-.10, .10): [k.cyl((-.35, y-.07+o, z), (.35, y-.07+o, z), .017, "bright", n=10) for o in (-.07, .07)]; k.pipe([(-.34, y-.14, z), (-.39, y-.14, z), (-.39, y, z), (-.34, y, z)], .017, "bright", 8, .04); k.pipe([(.34, y, z), (.43, y, z), (.45, -.17, z), (.60, -.16, z*.8)], .017, "bright", 8, .05)
    [k.box((s*.315, y-.07, 0), (.010, .36, .40), "white", .003) for s in sgn]
# ---- the cutter head. Its axis is X through 0, its body .30 in radius, and the beam leaves it at x -1.05. Each tool has its own place round it: lens outside (-Y), second beam below, cold beam inside (+Y), wedge below and outside, ring in front
def band_(k, x, w=.05, r=.300, mat="steel"): k.lathe([(r, x-w/2), (r+.012, x-w/2), (r+.012, x+w/2), (r, x+w/2)], mat, 40, (0, 0, 0), X, caps=False)
def optic(k, c, r, L, mat="white"):  # a barrel that looks along -X from c (its front)
    c = V(c); k.lathe([(r*.86, L), (r*.98, L-.012), (r, L-.03), (r, .10), (r*1.10, .085), (r*1.10, .02), (r*1.06, 0), (r*.92, 0), (r*.88, .05)][::-1], mat, 32, c, X, caps=False); k.lathe([(0, L), (r*.86, L)], "dark", 32, c, X, caps=False); k.lathe([(0, .030), (r*.5, .036), (r*.89, .055)], "glassy", 32, c, X, caps=False); [k.bolt(c+V((-.001, math.cos(i/6*tau)*r, math.sin(i/6*tau)*r)), -X, .006, "bright") for i in range(6)]
@model(512, **SIDE)
def FtLens(k):
    band_(k, -.42); band_(k, -.06); c = V((-.92, -.50, 0)); optic(k, c, .135, 1.02); [k.lathe([(.136, x), (.150, x+.004), (.150, x+.030), (.136, x+.034)], m, 32, c, X, caps=False) for x, m in ((.24, "black"), (.30, "black"), (.36, "black"), (.62, "orange"))]
    for x in (-.42, -.06): k.box((x, -.345, 0), (.055, .09, .11), "steel", .006); [k.bolt((x, -.33, s*.055), Z*s, .010, "bright") for s in sgn]
    k.pipe([(.10, -.50, 0), (.18, -.50, 0), (.19, -.36, .05), (.14, -.27, .06)], .014, "rubber", 8, .06)
@model(512, views=((-.8, -1, -.3), (.5, -1, -.2)))
def FtPair(k):
    band_(k, -.50); band_(k, -.14); c = V((-.96, 0, -.52)); optic(k, c, .15, .78); [k.lathe([(.15, x), (.185, x), (.185, x+.007), (.15, x+.007)], "dark", 28, c, X, caps=False) for x in [.34+i*.032 for i in range(9)]]; k.lathe([(.152, .16), (.160, .162), (.160, .20), (.152, .202)], "red", 28, c, X, caps=False)
    for x in (-.50, -.14): k.box((x, 0, -.345), (.06, .13, .09), "steel", .006); [k.bolt((x, s*.066, -.34), Y*s, .010, "bright") for s in sgn]
    [k.pipe([(-.18, s*.07, -.52), (-.08, s*.08, -.52), (.0, s*.09, -.40), (.06, s*.09, -.28)], .013, "rubber", 8, .07) for s in sgn]
@model(512, views=((-.8, 1, .3), (.4, 1, .4)))
def FtCold(k):  # a vacuum flask, rimed where the pipe leaves it, and a ring of jets round the beam
    band_(k, -.34); band_(k, -.02); c = V((.12, .43, 0)); k.lathe([(0, 0), (.06, .006), (.095, .03), (.11, .07), (.11, .50), (.095, .54), (.05, .565), (.05, .60)], "white2", 28, c, -X); k.lathe([(.111, .12), (.115, .122), (.115, .19), (.111, .192)], "blue", 28, c, -X, caps=False); k.lathe([(.05, .58), (.062, .585), (.062, .63), (.035, .64), (.035, .69), (0, .69)], "frost", 20, c, -X)
    for x in (-.34, -.02): k.lathe([(.111, -.022), (.122, -.022), (.122, .022), (.111, .022)], "steel", 28, (x, .43, 0), X, caps=False); k.box((x, .318, 0), (.05, .05, .09), "steel", .005)
    k.lathe([(.05, 0), (.05, .012), (.010, .014), (.010, .05)], "blue", 16, c+V((-.61, .04, 0)), Y); k.pipe([c+V((-.66, 0, 0)), c+V((-.74, 0, 0)), (-.70, .37, .05), (-.76, .345, .06)], .016, "frost", 8, .04); torus(k, .345, .019, "frost", (-.78, 0, 0), X, 44, 8); [k.cyl((-.785, math.cos(a)*.345, math.sin(a)*.345), (-.855, math.cos(a)*.318, math.sin(a)*.318), .012, "bright", .007, 8) for a in [i/8*tau for i in range(8)]]
@model(512, **SIDE)
def FtRelief(k):  # a short ram with a blunt wedge
    band_(k, -.40, r=.312); band_(k, -.10, r=.312); u = V((0, -.72, -.69)).normalized(); c = u*.43; k.lathe([(.05, .10), (.070, .09), (.074, .07), (.074, -.50), (.082, -.505), (.082, -.55), (.05, -.56)], "white", 22, c, X); k.cyl(c-X*.54, c-X*.68, .036, "bright", n=16); k.lathe([(.075, -.20), (.079, -.198), (.079, -.15), (.075, -.148)], "yellow", 22, c, X, caps=False)
    w = X.cross(u); F_ = frame(X, u, w); k.box(c-X*.71, (.08, .11, .11), "steel", .008, F_); vs = [k.bm.verts.new(c-X*.75+u*a*.050+w*b*.052) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]+[k.bm.verts.new(c-X*.93+w*b*.052) for b in sgn]; k.faces([k.bm.faces.new([vs[i] for i in q]) for q in ((0, 1, 4), (3, 5, 2), (0, 4, 5, 3), (1, 2, 5, 4), (3, 2, 1, 0))], "bright", False)
    [k.box(u*.345+X*x, (.05, .06, .10), "steel", .005, F_) for x in (-.40, -.10)]; k.pipe([c+X*.08+u*.05, c+X*.18+u*.05, c+X*.22-u*.10, V((.18, 0, 0))+u*.24], .012, "rubber", 7, .06)
@model(512, views=((-1, -.7, .3), (.6, -1, .3)))
def FtDiamond(k):  # a crown round the front, set with grit. Inside it the beam's way is open
    band_(k, -.58, .10, .302); [k.box((-.72, math.cos(a)*.315, math.sin(a)*.315), (.26, .06, .014), "steel", .004, frame(X, (0, math.sin(a), -math.cos(a)), (0, math.cos(a), math.sin(a)))) for a in [i/6*tau+.26 for i in range(6)]]
    k.lathe([(.27, -.84), (.262, -.85), (.262, -.905), (.27, -.915), (.335, -.915), (.345, -.905), (.345, -.85), (.335, -.84), (.27, -.84)], "steel", 48, (0, 0, 0), X, caps=False)
    for i in range(14): a = i/14*tau; d = V((0, math.cos(a), math.sin(a))); k.box(V((-.945, 0, 0))+d*.304, (.075, .088, .070), "grit", .010, frame(X, d.cross(X), d))
    [k.bolt(V((-.58, 0, 0))+V((0, math.cos(a), math.sin(a)))*.314, (0, math.cos(a), math.sin(a)), .011, "bright") for a in [i/6*tau+.78 for i in range(6)]]
@model(512, views=((-.7, -1, .5),))
def FtTooth(k):  # the Auk's: a sleeve of the same grit for the point of a wedge. Radius .30, axis Z, 0 at its middle
    k.lathe([(.33, .035), (.35, .04), (.35, .115), (.33, .12)], "steel", 36, caps=False); [k.box(V((math.cos(a)*.325, math.sin(a)*.325, -.06)), (.07, .12, .16), "grit", .012, Matrix.Rotation(a, 3, "Z")) for a in [i/10*tau for i in range(10)]]; [k.bolt((math.cos(a)*.35, math.sin(a)*.35, .078), (math.cos(a), math.sin(a), 0), .012, "bright") for a in [i/6*tau for i in range(6)]]
@model(512, views=((-.7, -1, .5), (.8, -1, .3)))
def FtGyro(k):  # a heavy wheel in two rings, on a frame with four rubber feet
    [(k.lathe([(.05, 0), (.05, .015), (.035, .02), (.035, .055), (.05, .06), (.05, .075)], "rubber", 16, (i*.26, j*.20, 0), Z)) for i in sgn for j in sgn]; k.box((0, 0, .09), (.66, .52, .03), "white", .006); c = V((0, 0, .46))
    for s in sgn: k.plate([(-.13, 0), (.13, 0), (.06, .36), (.045, .41), (-.045, .41), (-.06, .36)], .022, "white", Matrix.Translation((0, s*.325-.011, .10))); k.lathe([(.06, 0), (.06, .06), (.045, .07)], "dark", 20, c+Y*s*.335, Y*s)
    sq = lambda R_, w, t, ax, m: k.lathe([(R_, -w/2), (R_+t, -w/2), (R_+t, w/2), (R_, w/2), (R_, -w/2)], m, 44, c, ax, caps=False, smooth=False); sq(.275, .045, .022, Z, "bright"); t = V((.50, 0, .866)); sq(.235, .040, .020, t, "orange"); [k.cyl(c+Y*s*.29, c+Y*s*.33, .02, "bright", n=12) for s in sgn]; u = V((.866, 0, -.5)); [k.cyl(c+u*s*.25, c+u*s*.28, .02, "bright", n=12) for s in sgn]
    k.lathe([(.03, -.12), (.05, -.10), (.05, -.05), (.12, -.035), (.165, -.055), (.205, -.055), (.21, -.045), (.21, .045), (.205, .055), (.165, .055), (.12, .035), (.05, .05), (.05, .10), (.03, .12)], "bronze", 44, c, t); casing(k, (.30, -.12, .19), (.16, .20, .16), "dark", True); k.pipe([(.36, -.02, .16), (.40, .12, .13), (.30, .26, .03)], .010, "rubber", 6, .06)
@model(512, views=((-1, -.7, .5), (.8, -.8, .5)))
def FtDock(k):  # a computer, two landing lamps, a cup aerial and a whip
    pad(k, .56, .36, .012, (0, 0, 0), Z); casing(k, (.06, 0, .13), (.38, .30, .20), "white2", True, 7); k.box((-.18, 0, .10), (.03, .40, .03), "steel", .004); [lamp_(k, (-.27, s*.15, .12), .065) for s in sgn]; [k.box((-.20, s*.15, .12), (.03, .05, .09), "steel", .004) for s in sgn]
    whip(k, (.20, .10, .245), .85); p = V((.02, -.08, .245)); k.cyl(p, p+Z*.12, .014, "steel", n=10); k.lathe([(.0, .0), (.05, .008), (.085, .03), (.10, .065), (.096, .065), (.08, .034), (.045, .013), (0, .006)], "white2", 24, p+V((-.01, 0, .16)), V((-1, 0, .25)), caps=False); k.cyl(p+V((-.01, 0, .16)), p+V((-.085, 0, .18)), .006, "bronze", n=8); plug(k, (.25, -.06, .12), X); k.pipe([(.30, -.06, .12), (.36, -.06, .12), (.38, -.06, .015), (.60, -.02, .012)], .011, "rubber", 7, .05)
@model(512, views=((-1, -.8, .7), (.8, -1, .5), (-.45, -.70, .55)))
def FtTag(k):  # radio tags, flat round pucks pressed into foam in a tray, and a small two-finger arm folded over them with one in its grip
    [(k.lathe([(.034, 0), (.034, .010), (.024, .014), (.024, .040)], "rubber", 12, (i*.22, j*.15, 0), Z)) for i in sgn for j in sgn]; k.box((0, 0, .046), (.56, .42, .012), "steel", .003); [k.box((0, s*.208, .078), (.56, .008, .064), "white2", .002) for s in sgn]; [k.box((s*.278, 0, .078), (.008, .408, .064), "white2", .002) for s in sgn]; k.box((0, 0, .070), (.546, .406, .036), "rubber", .004)
    def tag(c, under=False):  # its aerial is a strip of spring steel, hinged at the rim and folded flat across the top
        c = V(c); k.lathe(([(0, 0), (.044, 0), (.050, .006)] if under else [(.050, .004)])+[(.050, .028), (.045, .034), (0, .034)], "orange", 18, c, Z, caps=False); k.lathe([(.0502, .012), (.0514, .013), (.0514, .022)], "white2", 18, c, Z, caps=False); k.box(c+V((.036, 0, .037)), (.014, .020, .007), "dark", 0); k.box(c+V((-.004, 0, .037)), (.072, .009, .003), "bright", 0)
    held = (-.065, 0); [tag((-.190+i*.125, (j-1)*.125, .076)) for i in range(4) for j in range(3) if (i, j) != (1, 1)]; k.lathe([(.052, 0), (.052, .001), (0, .001)], "dark", 24, (*held, .088), Z)
    tag((*held, .135), True); k.box((.305, 0, .075), (.05, .13, .070), "steel", .005); [k.plate([(-.030, 0), (.030, 0), (.022, .10), (.010, .116), (-.010, .116), (-.022, .10)], .010, "steel", Matrix.Translation((.305, s*.045-.005, .10)), 0) for s in sgn]
    sh, el, wr = V((.305, 0, .195)), V((.115, 0, .385)), V((-.065, 0, .290))  # shoulder, elbow, wrist
    for a, b, y, m in ((sh, el, .030, "white2"), (el, wr, .019, "white2")):
        d = (b-a).normalized(); F_ = frame(d, Y, d.cross(Y)); [k.box((a+b)/2+Y*s*y, ((b-a).length+.03, .008, .036), m, .003, F_) for s in sgn]; k.box((a+b)/2, (.030, y*2, .020), "dark", .002, F_)
    for p, w in ((sh, .060), (el, .042), (wr, .034)): k.cyl(p-Y*w, p+Y*w, .021, "dark", n=14); p is wr or [k.bolt(p+Y*s*w, Y*s, .010, "bright") for s in sgn]
    k.box(wr-Z*.042, (.040, .030, .070), "white2", .004); k.box(wr-Z*.084, (.046, .150, .022), "steel", .004); [k.box((held[0], s*.059, .158), (.034, .010, .088), "steel", .002) for s in sgn]; [k.box((held[0], s*.053, .152), (.030, .005, .030), "rubber", 0) for s in sgn]  # the fingers close on the rim
    k.pipe([sh+V((.02, .055, -.02)), sh+V((-.02, .062, .06)), el+V((.03, .055, .02)), el+V((-.05, .040, .01)), wr+V((.02, .030, .03))], .007, "rubber", 6, .05); plug(k, (.330, .035, .075), X, .015); k.pipe([(.37, .035, .075), (.42, .035, .075), (.44, .035, .012), (.52, .04, .012)], .010, "rubber", 6, .04)
@model(512, views=((-.8, -1, .5), (.9, -.8, .4)))
def FtHome(k):  # the box that knows the way: two star cameras in hoods, one long whip
    pad(k, .46, .34, .012, (0, 0, 0), Z); casing(k, (0, .02, .10), (.36, .26, .16), "white2", True, 7)
    for d, p in ((V((-.35, -.45, .82)), V((-.02, -.05, .20))), (V((.35, .30, .88)), V((.08, .09, .20)))): d.normalize(); k.lathe([(.045, 0), (.045, .06), (.050, .065), (.050, .09), (.040, .095), (.070, .21), (.066, .21), (.036, .10), (0, .10)], "dark", 20, p, d); k.lathe([(.051, .068), (.054, .070), (.054, .086), (.051, .088)], "yellow", 20, p, d, caps=False)
    whip(k, (-.14, .09, .19), 1.55); plug(k, (.18, -.03, .10), X); k.pipe([(.23, -.03, .10), (.29, -.03, .10), (.31, -.03, .015), (.55, .03, .012)], .011, "rubber", 7, .05)
@model(1024, views=((-1, -.7, .4), (.8, -1, .3)))
def FtEar(k):  # nineteen wound horns on a six-sided plate, carried on a post from z 0. It looks along -Y and up
    pad(k, .24, .24, .016, (0, 0, 0), Z); k.lathe([(.055, .016), (.055, .05), (.040, .06), (.040, .46), (.060, .47), (.060, .54)], "white", 20); d = V((-.25, -1, .42)).normalized(); c = V((0, 0, .50))+d*.17+Z*.17; u = (X-d*X.dot(d)).normalized(); w = u.cross(-d); M = frame(u, -d, w).to_4x4(); R_ = .50
    k.pipe([(0, 0, .50), c-d*.05], .035, "dark", 12, 0); k.plate([(math.cos(i/6*tau)*R_, math.sin(i/6*tau)*R_) for i in range(6)], .022, "white", Matrix.Translation(c) @ M, .004)
    for i in range(3): a = i/3*tau/2+.52; q = u*math.cos(a)+w*math.sin(a); k.box(c-d*.040, (.80, .03, .035), "steel", .004, frame(q, d.cross(q), d))
    for i in range(-2, 3):
        for j in range(-2, 3):
            if abs(i+j) > 2: continue
            p = c+(u*(i+j*.5)+w*j*.866)*.178; k.lathe([(.066, 0), (.070, .004), (.074, .035), (.070, .035), (.062, .010), (0, .010)], "bronze", 18, p, d, caps=False); k.cyl(p, p+d*.17, .006, "steel", n=6); coil(k, p+d*.02, d, .030, .0045, 4, .034, "bronze", 10, 5)
    k.pipe([c-d*.05+u*.05, c-d*.14+u*.06, (.05, .05, .40), (.05, .03, .06)], .013, "rubber", 7, .08)
@model(1024, **SIDE)
def FtCellar(k):  # a wall of cast blocks in a steel frame, standing off the cabin's side. Bent to a radius of 1.9 about the ship's own axis, whose place is y 1.9
    R_ = 1.9; L = 1.28; at = lambda a, r, x: V((x, R_-math.cos(a)*r, math.sin(a)*r)); q = random.Random(8); A_ = .165; N = 6; F_ = lambda a: frame(X, (0, math.cos(a), -math.sin(a)), (0, math.sin(a), math.cos(a)))
    for j in range(N):
        a = (j-(N-1)/2)*A_; o = .5*(j % 2)
        for i in range(4):
            x0, x1 = max(-L/2, -L/2+(i-o)*L/3), min(L/2, -L/2+(i+1-o)*L/3)
            if x1-x0 > .05: k.box(at(a, R_+.17+q.uniform(-.006, .006), (x0+x1)/2), (x1-x0-.012, .16, A_*R_*1.02), "block", .012, F_(a) @ Matrix.Rotation(q.uniform(-.012, .012), 3, "X"))
    e = (N/2)*A_+.012
    for s in sgn: k.box(at(s*e, R_+.165, 0), (L+.10, .22, .016), "steel", .003, F_(s*e)); k.box(at(s*(e-.012), R_+.275, 0), (L+.10, .014, .06), "steel", .003, F_(s*e))
    for x in (-L/2-.03, L/2+.03): k.sweep([at(-e+2*e*i/12, R_+.17, x) for i in range(13)], lambda i: [(-.11, -.012), (.11, -.012), (.11, .012), (-.11, .012)], "steel", up=(0, -1, 0), smooth=False)
    for x in (-L*.27, L*.27): k.sweep([at(-e+2*e*i/12, R_+.262, x) for i in range(13)], lambda i: [(-.003, -.032), (.003, -.032), (.003, .032), (-.003, .032)], "strap", up=(0, -1, 0), smooth=False); k.box(at(.10, R_+.275, x), (.09, .03, .14), "steel", .005)
    for x in (-L*.38, L*.38):
        for a in (-.30, .30): out = V((0, -math.cos(a), math.sin(a))); k.cyl(at(a, R_-.02, x), at(a, R_+.10, x), .035, "steel", n=14); k.lathe([(.07, 0), (.07, .014), (.05, .02)], "steel", 18, at(a, R_-.02, x), out)
@model(512, **SIDE)
def FtCool(k):  # two ribbed bottles of coolant and the coil they feed, in a frame on the hull's side
    [pad(k, .14, .12, .012, (x, 0, z)) for x in (-.34, .34) for z in (.24, -.24)]
    for z in (.24, -.24): k.box((0, -.05, z), (.84, .045, .045), "white", .006); [k.box((x, -.025, z), (.06, .05, .06), "steel", .004) for x in (-.34, .34)]
    for x in (-.27, -.02):
        c = V((x, -.17, -.27)); k.lathe([(0, 0), (.07, .008), (.105, .04), (.115, .09), (.115, .44), (.10, .49), (.04, .52), (.04, .56)], "white2", 26, c, Z); [k.lathe([(.116, z), (.122, z+.004), (.122, z+.014), (.116, z+.018)], "white2", 26, c, Z, caps=False) for z in (.12, .16, .32, .36, .40)]; k.lathe([(.116, .21), (.119, .212), (.119, .27), (.116, .272)], "blue", 26, c, Z, caps=False)
        [k.lathe([(.117, z-.02), (.128, z-.02), (.128, z+.02), (.117, z+.02)], "steel", 26, (x, -.17, 0), Z, caps=False) for z in (-.215, .215)]; k.lathe([(.035, 0), (.045, .004), (.045, .03), (.02, .035)], "bright", 6, c+Z*.55, Z, smooth=False)
    k.pipe([(-.27, -.17, .30), (-.27, -.17, .37), (-.02, -.17, .37), (.27, -.17, .37), (.27, -.17, .26)], .013, "bright", 8, .05); k.cyl((.27, -.17, -.27), (.27, -.17, .27), .055, "dark", n=18); coil(k, (.27, -.17, -.24), Z, .085, .013, 8, .060, "bronze", 16, 7); k.pipe([(.27, -.17, -.26), (.27, -.17, -.33), (.42, -.15, -.33), (.46, -.02, -.33)], .013, "bright", 8, .05)
