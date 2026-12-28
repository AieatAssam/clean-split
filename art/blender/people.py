"""What the yard crew work with: the tools, the loader, the lighter, the goods and the loose ore. The people themselves are made in crew.py.
One material for all: the second UV says which finish a face has.
blender -b --factory-startup -P art/blender/people.py -- [sheet.png|-] [only,names]   A sheet is a look at them in a row, and exports nothing."""
import pathlib
src = (pathlib.Path(__file__).parent/"yard.py").read_text(); exec(src.split("D = {}\n", 1)[0]); D = {}
PAL = ["white", "grey", "orange", "dark", "foil", "lamp", "steel", "yellow", "deck", "bare", "glass", "red", "block", "radiator", "solar", "hot"]  # the same order as M_kit in tools/build_play.py
def model(f): D[f.__name__] = f; return f
W_ = random.Random(77)
def wob(p, s): return math.sin(p[0]*31*s+p[2]*23*s+1.3)*.5+math.sin(p[1]*37*s-p[2]*41*s+p[0]*13*s)*.35+math.sin(p[2]*67*s+p[1]*19*s+4)*.25
def loft(b, rings, mat, n=28, cap=(True, True), axis=None, sq=2.0):  # rings of (z, half x, half y, x offset, y offset): a soft shell drawn over them.
    M = axis or Matrix(); vs = []; k = b.slot(mat)
    for r in rings:
        z, rx, ry, ox, oy = (*r, 0, 0, 0)[:5]; row = []
        for i in range(n):
            a = i/n*math.tau; c, s = math.cos(a), math.sin(a); e = 2/sq; p = V((ox+math.copysign(abs(c)**e, c)*rx, oy+math.copysign(abs(s)**e, s)*ry, z))
            row.append(b.bm.verts.new(M @ p))
        vs.append(row)
    def face(q): f = b.bm.faces.new(q); f.material_index = k; f.smooth = True; return f
    for p, q in zip(vs, vs[1:]):
        for i in range(n): face((p[i], p[(i+1) % n], q[(i+1) % n], q[i]))
    if cap[0]: face(vs[0][::-1]).smooth = False
    if cap[1]: face(vs[-1]).smooth = False
def curve(b, pts, r, mat, n=8, steps=4):  # a hose: smooth through its points
    P = [V(p) for p in pts]; Q = []
    for i in range(len(P)-1):
        a, c, d, e = P[max(0, i-1)], P[i], P[i+1], P[min(len(P)-1, i+2)]
        for j in range(steps): t = j/steps; Q.append(.5*((2*c)+(d-a)*t+(2*a-5*c+4*d-e)*t*t+(3*c-a-3*d+e)*t*t*t))
    Q.append(P[-1])
    for a, c in zip(Q, Q[1:]): b.cyl(a, c, r, mat, n=n, cap=False)
@model
def CrewBar(b):  # a long steel bar for keeping ore moving. Runs along +Y from the lower hand
    b.cyl((0, -.35, 0), (0, 3.4, 0), .017, "steel", n=12); b.cyl((0, -.12, 0), (0, .12, 0), .021, "orange", n=12); b.cyl((0, .55, 0), (0, .8, 0), .021, "orange", n=12); b.box((0, 3.44, -.03), (.26, .03, .14), "steel", .008); b.cyl((0, -.37, 0), (0, -.33, 0), .024, "dark", n=12)
@model
def WorkLamp(b):  # a work light on a magnet foot for whoever is working in shadow: chest high, two hooded heads tipped down, its battery on the stem and a lead to the deck. Shines along +X. It stood 2.7 m tall on a yellow pole and read as a street lamp
    q = Matrix.Rotation(math.radians(28), 3, "Y").to_quaternion(); b.cyl((0, 0, 0), (0, 0, .05), .26, "dark", n=24); b.cyl((0, 0, .05), (0, 0, 1.42), .03, "steel", n=12); b.box((-.02, 0, .42), (.18, .30, .34), "grey", .03); b.box((-.02, 0, .62), (.10, .22, .04), "dark", .01); b.cyl((0, -.40, 1.42), (0, .40, 1.42), .024, "steel", n=10)
    for k in (-1, 0, 1): a = k*2.1; b.cyl((0, 0, .30), (.34*math.cos(a), .34*math.sin(a), .03), .014, "steel", n=6)
    for k in (-1, 1):
        b.box((.05, k*.27, 1.44), (.13, .32, .22), "dark", .02, q); b.box((.108, k*.27, 1.41), (.012, .27, .16), "lamp", 0, q); b.box((.10, k*.27, 1.565), (.26, .36, .012), "dark", 0, q)
        for j in range(-2, 3): b.box((-.03, k*.27+j*.05, 1.47), (.05, .012, .20), "dark", 0, q)
    pts = [V(p_) for p_ in ((-.11, .08, .40), (-.20, .10, .22), (-.24, .16, .03), (-.5, .3, .02), (-.9, .26, .02))]; [b.cyl(p0, p1, .014, "orange", n=6, cap=False) for p0, p1 in zip(pts, pts[1:])]
@model
def Catwalk(b):  # where the hopper hand stands: a shelf hung on the rim, in the hopper's own frame, on its -Y side
    b.box((0, -5.75, 6.15), (6.4, 1.15, .07), "deck", .01)
    for x in (-3.1, -1.05, 1.05, 3.1): b.box((x, -5.75, 6.06), (.10, 1.15, .16), "grey", .01)
    for x in (-3.0, 0, 3.0): b.cyl((x, -6.25, 6.0), (x*.9, -4.6, 4.5), .05, "grey", n=10)
    b.rail([(-3.2, -5.2), (-3.2, -6.3), (3.2, -6.3), (3.2, -5.2)], 6.18, 1.05)
@model
def HomeMast(b):  # the lamp everybody steers for: 28 m, with the amber light on top
    b.box((0, 0, .15), (2.2, 2.2, .3), "grey", .04); h = 27; n = 18; P_ = lambda a, r, z: (math.cos(a*math.tau/3)*r, math.sin(a*math.tau/3)*r, z)
    for a in range(3): b.cyl(P_(a, .62, .3), P_(a, .26, h), .055, "white", n=10)
    for i in range(n):
        z0, z1 = .3+(h-.3)*i/n, .3+(h-.3)*(i+1)/n; r0, r1 = .62-.36*i/n, .62-.36*(i+1)/n
        for a in range(3): b.cyl(P_(a, r0, z0), P_(a+1, r1, z1), .026, "steel", n=6); b.cyl(P_(a, r1, z1), P_(a+1, r1, z1), .026, "steel", n=6)
    b.cyl((0, 0, h), (0, 0, h+.25), .55, "grey", n=24); b.cyl((0, 0, h+.25), (0, 0, h+1.15), .42, "hot", n=24); b.cyl((0, 0, h+1.15), (0, 0, h+1.35), .55, "grey", r2=.2, n=24); b.ladder(.75, 0, .4, 5, 1)
    for a in range(6): c, s = math.cos(a*math.tau/6)*.5, math.sin(a*math.tau/6)*.5; b.cyl((c, s, h+.2), (c, s, h+1.2), .022, "steel", n=8)
@model
def ArmBase(b):  # the loader, beside the pad
    b.cyl((0, 0, 0), (0, 0, .35), 1.45, "grey", n=40); b.cyl((0, 0, .35), (0, 0, 2.6), .95, "white", r2=.80, n=36); b.cyl((0, 0, 2.6), (0, 0, 2.9), 1.05, "steel", n=40)
    for i in range(10): a = i/10*math.tau; b.cyl((math.cos(a)*1.25, math.sin(a)*1.25, .35), (math.cos(a)*1.25, math.sin(a)*1.25, .47), .08, "steel", n=6)
@model
def ArmTurret(b):  # turns on the base; the boom hinges at (0, 0, 1.2) in here
    b.cyl((0, 0, 0), (0, 0, .45), .95, "yellow", n=40); b.cyl((0, -.85, 1.2), (0, .85, 1.2), .30, "steel", n=28); b.box((-.95, 0, .75), (.8, 1.1, .8), "grey", .08); b.cyl((-.95, 0, 1.15), (-.95, 0, 1.6), .10, "dark", n=14); b.ball((-.95, 0, 1.66), .11, "lamp"); b.lamp((.62, .5, .55), (.8, 0, -.6))
    for k in (-1, 1): b.box((0, k*.62, .95), (1.1, .22, 1.3), "yellow", .06)
def boom(b, L, w0, w1, mat):  # a tapering box truss along +X
    n = int(L/1.15); J = ((-1, -1), (1, -1), (1, 1), (-1, 1))
    for y, z in J: b.cyl((.35, y*w0, z*w0), (L-.35, y*w1, z*w1), .062, mat, n=10)
    for i in range(n):
        x0, x1 = .35+(L-.7)*i/n, .35+(L-.7)*(i+1)/n; r0, r1 = w0+(w1-w0)*i/n, w0+(w1-w0)*(i+1)/n
        for j in range(4): (y, z), (y2, z2) = J[j], J[(j+1) % 4]; b.cyl((x0, y*r0, z*r0) if i % 2 else (x0, y2*r0, z2*r0), (x1, y2*r1, z2*r1) if i % 2 else (x1, y*r1, z*r1), .030, mat, n=6); b.cyl((x1, y*r1, z*r1), (x1, y2*r1, z2*r1), .030, mat, n=6)
    b.cyl((0, -w0*1.25, 0), (0, w0*1.25, 0), .34, "steel", n=28); b.cyl((L, -w1*1.35, 0), (L, w1*1.35, 0), .27, "steel", n=24); b.box((.42, 0, 0), (.5, w0*2, w0*2), mat, .05); b.box((L-.38, 0, 0), (.45, w1*2, w1*2), mat, .05); curve(b, [(.1, w0*1.1, .3), (L*.3, w0*1.0, w0*1.1), (L*.7, w1*1.2, w1*1.25), (L-.1, w1*1.2, .2)], .035, "dark")
@model
def ArmBoom(b): boom(b, 12.0, .42, .34, "yellow"); b.cyl((1.0, 0, -.5), (3.6, 0, -.30), .11, "bare", n=16); b.cyl((.6, 0, -.55), (2.0, 0, -.44), .16, "grey", n=16)
@model
def ArmFore(b): boom(b, 11.0, .34, .24, "yellow"); b.box((.9, .52, .0), (1.0, .28, .5), "grey", .05); b.lamp((9.9, 0, -.42), (.25, 0, -.97))
@model
def ArmGrab(b):  # a closed bucket, hangs below the wrist along -Z
    b.cyl((0, 0, .1), (0, 0, -.55), .24, "steel", n=24); b.box((0, 0, -.62), (.9, .5, .28), "orange", .05); loft(b, [(-.80, .60, .72), (-1.3, .66, .78), (-1.75, .50, .74), (-2.02, .16, .68), (-2.06, .06, .66)], "grey", 36, (True, True), sq=3.6)
    for k in (-1, 1): b.cyl((k*.35, 0, -.65), (k*.72, 0, -1.45), .055, "bare", n=12); b.box((0, k*.78, -1.05), (1.3, .05, .12), "orange", .01); b.box((k*.05, 0, -1.72), (.03, 1.58, .62), "dark", 0)
@model
def Barge(b):  # the lighter that takes sold ore away: an open box 7 by 3.4 m, lashed to the apron. Long side along Y
    b.box((0, 0, -.1), (3.4, 7.0, .2), "grey", .03); b.box((0, -3.75, .9), (2.2, .5, 1.5), "white", .08); b.box((0, 3.62, .5), (1.6, .3, .8), "grey", .05)
    for k in (-1, 1): b.box((k*1.7, 0, .75), (.10, 7.0, 1.7), "orange", .02); b.box((0, k*3.5, .75), (3.4, .10, 1.7), "orange", .02); [b.box((k*1.78, -3.0+i*1.0, .75), (.08, .12, 1.7), "grey", .01) for i in range(7)]; b.box((k*1.7, 0, 1.63), (.18, 7.1, .10), "steel", .02)
    for k in (-1, 1):
        for j in (-1, 1): c = V((k*1.42, j*3.2, -.36)); b.box(c, (.34, .34, .30), "grey", .03); b.cyl(c+V((0, j*.17, 0)), c+V((0, j*.36, 0)), .06, "steel", r2=.12, n=12); b.cyl(c+V((k*.17, 0, 0)), c+V((k*.36, 0, 0)), .06, "steel", r2=.12, n=12); b.cyl(c+V((0, 0, -.15)), c+V((0, 0, -.32)), .06, "steel", r2=.12, n=12)  # gas jets to bring her in, small ones: three to a corner
    # her berth: the deck's edge is 6.9 m from her middle on the -Y side. Two arms with a latch each hold her off it, a grating between them to walk aboard, a line from each quarter to a cleat
    for k in (-1, 1):
        b.box((k*1.05, -5.45, -.30), (.22, 3.1, .30), "grey", .03); b.box((k*1.05, -6.86, -.30), (.50, .10, .56), "steel", .01); [b.cyl((k*1.05+i*.16, -6.80, -.30+j*.18), (k*1.05+i*.16, -6.74, -.30+j*.18), .035, "dark", n=8) for i in (-1, 1) for j in (-1, 1)]
        b.box((k*1.05, -3.95, -.26), (.40, .34, .40), "steel", .03); b.cyl((k*1.05-.26, -3.95, -.26), (k*1.05+.26, -3.95, -.26), .07, "bare", n=12); b.box((k*1.05, -3.95, -.02), (.16, .16, .10), "yellow", .02)
        b.rail([(k*.72, -6.75), (k*.72, -4.15)], -.10); b.box((k*2.3, -6.72, .09), (.34, .30, .18), "steel", .03); b.cyl((k*2.3-.22, -6.72, .22), (k*2.3+.22, -6.72, .22), .05, "steel", n=10)
        pts = [V((k*1.68, -3.42, 1.56)).lerp(V((k*2.3, -6.72, .24)), i/6)+V((0, 0, .10*math.sin(i/6*math.pi)*(1 if k > 0 else -.6))) for i in range(7)]
        for p0, p1 in zip(pts, pts[1:]): b.cyl(p0, p1, .022, "dark", n=6, cap=False)
    b.box((0, -5.45, -.115), (1.36, 2.7, .05), "deck", 0); [b.box((0, -6.6+i*.52, -.16), (1.9, .08, .06), "steel", 0) for i in range(6)]
    # seen close and from the far side she was a plain box in space. The berth's arms run on under her as a fork, with a clamp on each rim; the far end has ribs, a tow plate with its ring and two buffers; posts at the corners with eyes to lift her by; her number
    for k in (-1, 1):
        b.box((k*2.02, -1.6, -.30), (.20, 10.4, .26), "grey", .03); b.box((k*1.5, -6.74, -.30), (1.2, .22, .26), "grey", .03); [b.box((k*1.5, y, -.34), (1.1, .14, .14), "steel", .02) for y in (-2.6, .6, 3.3)]
        for y in (-1.9, 2.4): b.box((k*2.02, y, .70), (.12, .22, 1.9), "steel", .02); b.box((k*1.86, y, 1.72), (.44, .26, .12), "yellow", .02); b.cyl((k*1.86, y, 1.78), (k*1.86, y, 1.90), .05, "bare", n=8)
        for j in (-1, 1): b.box((k*1.7, j*3.5, .78), (.16, .16, 1.86), "steel", .02); b.cyl((k*1.7, j*3.5-.07, 1.80), (k*1.7, j*3.5+.07, 1.80), .09, "steel", n=12); b.cyl((k*1.7, j*3.5-.08, 1.80), (k*1.7, j*3.5+.08, 1.80), .045, "dark", n=10)
        b.box((k*.95, 3.58, .75), (.08, .10, 1.7), "grey", .01); b.cyl((k*.62, 3.77, .36), (k*.62, 3.95, .36), .13, "dark", n=14); b.cyl((k*.62, 3.62, .36), (k*.62, 3.77, .36), .07, "steel", n=10)
        b.text("L 07", (k*1.752, 1.5, 1.05), .30, (0, k, 0), (0, 0, 1), "white"); b.text("40 t", (k*1.752, 1.5, .55), .16, (0, k, 0), (0, 0, 1), "white")
    b.box((0, 3.80, .84), (.62, .06, .40), "steel", .01); b.cyl((0, 3.83, .84), (0, 3.90, .84), .13, "bare", n=16); b.cyl((0, 3.83, .84), (0, 3.905, .84), .08, "dark", n=14); [b.cyl((x, 3.83, z), (x, 3.86, z), .03, "dark", n=6) for x in (-.24, .24) for z in (.70, .98)]
    b.text("L 07", (0, 3.56, 1.25), .3, (-1, 0, 0), (0, 0, 1), "white")
@model
def Console(b):  # where the loader is driven from: two sticks and a screen. The driver stands on its -X side
    b.box((0, 0, .06), (.7, .9, .12), "grey", .03); b.cyl((.1, 0, .1), (.1, 0, .95), .09, "white", n=18); b.box((.06, 0, 1.02), (.30, .78, .16), "white", .03); b.box((.16, 0, 1.24), (.05, .52, .34), "dark", .012); b.box((.133, 0, 1.25), (.006, .46, .28), "glass", 0)
    for i in range(3): b.box((.128, -.12+i*.12, 1.20+.03*(i % 2)), (.004, .07, .012), "lamp", 0)
    for k in (-1, 1): b.cyl((-.05, k*.26, 1.08), (-.07, k*.26, 1.24), .014, "steel", n=10); b.cyl((-.07, k*.26-.055, 1.24), (-.07, k*.26+.055, 1.24), .017, "dark", n=10)
@model
def Valve(b):  # the hand wheel on the propellant riser, and its gauge. The wheel faces -X, 1.25 m up. The hose hangs through the place where the other hand holds it, (-.42, -.36, 1.04), then runs along the deck to a coupling and a pipe that goes in under the ship
    b.cyl((0, 0, 0), (0, 0, 1.0), .07, "steel", n=14); b.box((.02, 0, 1.25), (.30, .30, .46), "white", .04); b.cyl((-.12, 0, 1.25), (-.34, 0, 1.25), .035, "steel", n=12); b.cyl((-.135, 0, 1.62), (-.19, 0, 1.62), .10, "dark", n=24); b.cyl((-.19, 0, 1.62), (-.193, 0, 1.62), .085, "lamp", n=24); b.box((.02, 0, 1.56), (.2, .1, .2), "grey", .02)
    # Gauge scale, pointer, stem coupling and the bolts holding the foot down.
    for i in range(13):
        a = math.radians(-120 + i*20)
        def point(r):
            return (-.195, r*math.sin(a), 1.62+r*math.cos(a))
        b.cyl(point(.058 if i%3 == 0 else .068), point(.078), .003, "red" if i>9 else "dark", n=8)
    b.cyl((-.202, 0, 1.62), (-.202, .041, 1.664), .004, "red", n=10)
    b.cyl((-.21, 0, 1.62), (-.19, 0, 1.62), .012, "dark", n=16)
    for z in (.14, .89):
        b.cyl((0, 0, z), (0, 0, z+.055), .087, "bare", n=32)
    for i in range(6):
        x, y = .132*math.cos(i*math.tau/6), .132*math.sin(i*math.tau/6)
        b.cyl((x,y,.03), (x,y,.052), .018, "bare", n=6)
    b.cyl((0, 0, 0), (0, 0, .03), .17, "steel", n=40); b.cyl((0, -.13, 1.14), (0, -.21, 1.14), .040, "steel", n=14); b.cyl((0, -.17, 1.14), (0, -.19, 1.14), .052, "bare", n=6)
    curve(b, [(0, -.20, 1.14), (-.07, -.29, 1.17), (-.24, -.28, 1.20), (-.36, -.305, 1.13), (-.42, -.36, 1.04), (-.48, -.415, .95), (-.52, -.56, .62), (-.38, -.84, .22), (-.02, -1.12, .06), (.50, -1.34, .045), (1.02, -1.45, .09)], .027, "dark", n=12, steps=6)
    b.cyl((.98, -1.45, .09), (1.12, -1.45, .09), .042, "steel", n=16); b.cyl((1.12, -1.45, .09), (1.17, -1.45, .09), .062, "bare", n=6); b.box((1.26, -1.45, .075), (.20, .20, .15), "grey", .02); b.cyl((1.26, -1.45, .15), (1.26, -1.45, .20), .02, "steel", n=10); b.box((1.26, -1.40, .205), (.03, .16, .014), "orange", .004)
    b.cyl((1.36, -1.45, .09), (4.4, -1.45, .09), .036, "bare", n=14); [b.box((x, -1.45, .055), (.05, .15, .11), "steel", .008) for x in (1.8, 2.8, 3.8)]; b.box((4.5, -1.45, .06), (.3, .3, .12), "grey", .02)
@model
def CrewFit(b):  # a coupling in the deck for whoever kneels at it: a flange, a clamp ring with two ears to hold, a short pipe. The front is +X, away from the hands
    b.cyl((0, 0, 0), (0, 0, .025), .15, "steel", n=28); [b.cyl((math.cos(i/6*math.tau)*.125, math.sin(i/6*math.tau)*.125, .02), (math.cos(i/6*math.tau)*.125, math.sin(i/6*math.tau)*.125, .04), .013, "bare", n=6) for i in range(6)]
    b.cyl((0, 0, .02), (0, 0, .30), .062, "grey", n=24); b.cyl((0, 0, .175), (0, 0, .20), .074, "steel", n=24); b.cyl((0, 0, .30), (0, 0, .345), .078, "steel", n=24); b.cyl((0, -.21, .322), (0, .21, .322), .017, "orange", n=12); b.cyl((0, 0, .11), (.42, 0, .11), .034, "bare", n=16); b.cyl((.42, 0, .11), (.42, 0, 0), .034, "bare", n=16); b.cyl((.20, 0, .11), (.24, 0, .11), .048, "steel", n=6)
@model
def CrewSwitch(b):  # what is on the front of a floodlight's switch box, in the mast's own frame: a door with an isolator lever, and a bar to hold on by
    b.box((.473, 0, 1.30), (.012, .42, .70), "grey", .004); b.box((.482, .08, 1.52), (.010, .16, .10), "dark", .002)
    for z in (1.36, 1.56): b.cyl((.47, -.15, z), (.535, -.15, z), .011, "steel", n=10); b.cyl((.47, -.15, z), (.484, -.15, z), .024, "steel", n=12)
    b.cyl((.535, -.15, 1.335), (.535, -.15, 1.585), .015, "steel", n=12); b.cyl((.47, .03, 1.28), (.515, .03, 1.28), .036, "steel", n=16); b.cyl((.50, .03, 1.28), (.545, .05, 1.28), .014, "bare", n=8); b.cyl((.545, .04, 1.28), (.545, .23, 1.28), .017, "orange", n=12)
    for y in (-.19, .19):
        for z in (.98, 1.62): b.cyl((.478, y, z), (.486, y, z), .012, "bare", n=6)
@model
def CrewPost(b):  # a control post, 1.1 m: a box of switches on a stand with a grab bar at -X, for whoever runs a winch or a hoist
    b.box((0, 0, .015), (.34, .34, .03), "steel", .006); b.cyl((0, 0, .03), (0, 0, .86), .032, "grey", n=16); b.box((.02, 0, .98), (.16, .34, .26), "grey", .02); b.box((-.063, 0, 1.0), (.008, .28, .16), "dark", .002)
    for k in range(3): b.cyl((-.066, -.09+k*.09, 1.03), (-.086, -.09+k*.09, 1.03), .016, ("orange", "steel", "steel")[k], n=14)
    b.box((-.07, 0, .955), (.012, .18, .03), "lamp", .002)
    for k in (-1, 1): b.cyl((-.05, k*.15, 1.08), (-.14, k*.15, 1.08), .010, "steel", n=10)
    b.cyl((-.14, -.17, 1.08), (-.14, .17, 1.08), .016, "steel", n=12); curve(b, [(.09, 0, .92), (.17, .02, .80), (.13, .05, .40), (.18, .10, .06), (.42, .16, .02), (.70, .12, .02)], .013, "dark", n=8, steps=5)
@model
def Wheel(b):  # the wheel itself, turning about X
    # A continuous tube avoids seams and cap shadows where the old cylinders met.
    rows = []
    for i in range(64):
        a = math.tau*i/64
        row = []
        for j in range(12):
            angle = math.tau*j/12
            r = .24 + .020*math.cos(angle)
            row.append(b.bm.verts.new((.020*math.sin(angle), r*math.cos(a), r*math.sin(a))))
        rows.append(row)
    orange = b.slot("orange")
    for i, row in enumerate(rows):
        nxt = rows[(i+1) % len(rows)]
        for j in range(12):
            k = (j+1) % 12
            f = b.bm.faces.new((row[j], nxt[j], nxt[k], row[k]))
            f.smooth = True
            f.material_index = orange
    for i in range(3):
        a = i/3*math.tau
        b.cyl((0, 0, 0), (0, math.cos(a)*.24, math.sin(a)*.24), .014, "steel", n=16)
    b.cyl((-.03, 0, 0), (.03, 0, 0), .05, "steel", n=32)
    b.cyl((-.035, 0, 0), (-.03, 0, 0), .036, "bare", n=32)
    b.cyl((-.052, 0, 0), (-.035, 0, 0), .024, "dark", n=6)
    b.box((-.020, 0, .239), (.006, .028, .031), "white", .002)
@model
def Cart(b):  # tools on magnet skids, with a handle at -X and a lamp to look at the hull with
    for k in (-1, 1): b.box((0, k*.34, .05), (1.15, .09, .10), "dark", .02); b.cyl((-.55, k*.30, .3), (-.78, k*.30, 1.08), .020, "steel", n=10)
    for z in (.28, .45, .62):
        b.box((-.532, 0, z+.023), (.038, .24, .026), "steel", .006)
        b.box((-.517, .226, z), (.009, .085, .038), "white", .002)
    for side in (-1, 1):
        b.cyl((-.78, side*.11, 1.08), (-.78, side*.28, 1.08), .025, "grey", n=20)
        for x in (-.39,.39):
            b.box((x, side*.34, .117), (.14,.075,.06), "steel", .01)
    b.box((0, 0, .42), (1.0, .74, .58), "orange", .04); b.cyl((-.78, -.32, 1.08), (-.78, .32, 1.08), .020, "dark", n=12); b.box((0, 0, .73), (.9, .64, .04), "grey", .01); [b.box((-.505, 0, .28+i*.17), (.02, .60, .13), "grey", .01) for i in range(3)]
    b.cyl((.36, 0, .7), (.36, 0, 1.75), .025, "yellow", n=10); b.box((.40, 0, 1.82), (.12, .40, .22), "dark", .025); b.box((.463, 0, 1.82), (.012, .34, .16), "lamp", 0); b.cyl((.05, .2, .75), (.05, .2, 1.0), .09, "bare", n=18); b.cyl((-.2, -.15, .8), (.2, -.2, .8), .035, "steel", n=10); b.box((-.2, .1, .8), (.24, .18, .10), "yellow", .02)
def lump(b, seed):  # broken ore, 1 m across: a ball struck flat on fourteen sides
    q = random.Random(seed); g = bmesh.ops.create_icosphere(b.bm, subdivisions=3, radius=1)["verts"]; P = []
    for i in range(14): d = V((q.gauss(0, 1), q.gauss(0, 1), q.gauss(0, 1))).normalized(); P.append((d, q.uniform(.50, .86)))
    for v in g:
        for d, h in P:
            o = v.co.dot(d)-h
            if o > 0: v.co -= d*o
        v.co *= .62; v.co += v.co.normalized()*.016*wob(v.co*3, 1)
    b.add(g, "block", False)
@model
def OreLumpA(b): lump(b, 5)
@model
def OreLumpB(b): lump(b, 11)
@model
def GoodsIngot(b):  # bars on a skid, strapped, 1.5 m square: metal, glass, block
    for k in (-1, 0, 1): b.box((k*.55, 0, .07), (.16, 1.5, .14), "grey", .02)
    for z in range(3):
        for i in range(5): j, o = (i-2)*.285, W_.uniform(-.02, .02); b.box((j, o, .23+z*.2) if z % 2 == 0 else (o, j, .23+z*.2), (.25, 1.34, .16) if z % 2 == 0 else (1.34, .25, .16), "orange", .03)
    for y in (-.4, .4): b.box((0, y, .42), (1.47, .05, .64), "dark", .004)
@model
def GoodsDrum(b):  # four pressure bottles in a cage: water, propellant, nitrate
    for x in (-.36, .36):
        for y in (-.36, .36): loft(b, [(.14, .10, .10), (.20, .26, .26), (.30, .33, .33), (1.10, .33, .33), (1.20, .26, .26), (1.26, .10, .10)], "orange", 26, axis=Matrix.Translation((x, y, 0))); b.cyl((x, y, 1.26), (x, y, 1.36), .05, "steel", n=12)
    for z in (.08, .75, 1.34):
        for k in (-1, 1): b.box((k*.73, 0, z), (.06, 1.52, .07), "grey", .01); b.box((0, k*.73, z), (1.52, .06, .07), "grey", .01)
    for i in (-1, 1):
        for j in (-1, 1): b.box((i*.73, j*.73, .7), (.07, .07, 1.36), "grey", .01)
@model
def GoodsCase(b):  # a case of parts: circuits, motors, frames
    b.box((0, 0, .62), (1.44, 1.44, 1.12), "orange", .05); b.box((.735, .2, .75), (.015, .5, .32), "white", .004); b.box((0, 0, 1.19), (1.1, 1.1, .03), "grey", .01)
    for i in (-1, 1):
        b.box((i*.4, 0, .04), (.14, 1.4, .08), "dark", .01)
        for j in (-1, 1): b.box((i*.70, j*.70, .62), (.09, .09, 1.2), "steel", .012)
        for z in (.35, .62, .9): b.box((0, i*.725, z), (1.3, .02, .05), "grey", 0)
@model
def GoodsRack(b):  # where goods wait to be fetched: a tray 7.8 by 3.6 m
    b.box((0, 0, .06), (7.8, 3.6, .10), "deck", .02)
    for k in (-1, 1): b.box((0, k*1.78, .20), (7.8, .06, .20), "yellow", .01); b.box((k*3.88, 0, .20), (.06, 3.6, .20), "yellow", .01)
OUT = ROOT/"assets/game/yard"; sc.render.engine = "CYCLES"; sc.cycles.samples = 24; sc.world = bpy.data.worlds.new("w"); sc.render.bake.target = "VERTEX_COLORS"
try: p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "METAL"; p.get_devices(); [setattr(d, "use", True) for d in p.devices]; sc.cycles.device = "GPU"
except Exception as e: print("LOG cpu", e)
LOOK = bool(A) and A[0] != "-"; O_ = {}; kit = bpy.data.materials.new("Y_kit")
for n, f in D.items():
    if ONLY and n not in ONLY: continue
    b = B(); f(b); names = list(b.m); o = b.done("SM_"+n); me = o.data; O_[n] = o; print("LOG", n, sum(len(p.vertices)-2 for p in me.polygons), "triangles"); o.hide_render = True
    if LOOK: continue
    q = me.uv_layers.new(name="Kit"); me.uv_layers[0].active = True
    for p in me.polygons:
        for l in p.loop_indices: q.data[l].uv = ((PAL.index(names[p.material_index])+.5)/16, .5)
    o.hide_render = False; [x.select_set(False) for x in bpy.data.objects]; o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.bake(type="AO", target="VERTEX_COLORS"); o.hide_render = True
    for p in me.polygons: p.material_index = 0
    me.materials.clear(); me.materials.append(kit); bpy.ops.export_scene.fbx(filepath=str(OUT/f"SM_{n}.fbx"), use_selection=True, mesh_smooth_type="FACE", colors_type="LINEAR", axis_forward="-Z", axis_up="Y", bake_anim=False, path_mode="STRIP")
if LOOK:
    def put(n, M): o = O_[n].copy(); o.matrix_world = M; o.hide_render = False; sc.collection.objects.link(o); return o
    def Ry(a): return Matrix.Rotation(a, 4, "Y")
    def Tr(*p): return Matrix.Translation(p)
    c = V((.6, 0, 1.0)); cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 70; d = V((.25, -1, .12)).normalized(); cam.location = c+d*6.2; cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    if O_:
        x = 0
        for n, o in O_.items(): o.hide_render = False; w = max(o.dimensions.x, o.dimensions.y); x += w/2+.6; o.location = (x, 0, 0); x += w/2+.6
        cam.data.type = "ORTHO"; cam.data.ortho_scale = x+1; d = V((.3, -1, .45)).normalized(); cam.location = V((x/2, 0, 3))+d*90; cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler(); cam.data.clip_end = 400
    s = bpy.data.objects.new("s", bpy.data.lights.new("s", "SUN")); s.data.energy = 4.5; s.data.angle = .01; s.rotation_euler = (.7, .35, .5); sc.collection.objects.link(s); sc.world.color = (.012, .012, .014); sc.view_settings.view_transform = "AgX"; sc.render.resolution_x = 1500; sc.render.resolution_y = 1000; sc.cycles.samples = 40; sc.render.filepath = A[0]; bpy.ops.render.render(write_still=True)
