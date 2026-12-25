"""Model the Pelican, 38 m ice ship from the same yard as the Wren, the Heron, the Auk and the Tern, nose towards -X. Two sets of hoops open round her bow like a pram hood and hold
pleated cloth over the cut. The vapour that would push another ship off goes in through the bow, is chilled, stilled and pumped into one big tank, and she burns it. Every part has a job, noted where it is made.
blender -b --factory-startup -P art/blender/pelican.py -- [samples] [out] [view, or several with commas, or none]     views ending in shut show the bag folded
PELICAN_OUT=folder puts the .blend and the pictures there instead of assets/models and art/renders. Saved with the hoops open; bag_folded is in the file, hidden."""
import pathlib
_d = next(p for p in (pathlib.Path(__file__).resolve().parent, pathlib.Path.cwd()/"art/blender") if (p/"auk.py").exists()); AUK = (_d/"auk.py").read_text(); HER = (_d/"heron.py").read_text()
exec(AUK[:AUK.index("GROUND = -6.2" if "GROUND = -6.2" in AUK else "GROUND = -6.5")].replace('BOAT = "auk"', 'BOAT = "pelican"').replace("AUK_OUT", "PELICAN_OUT").replace("auk.png", "pelican.png"))  # the yard's shared builders
OCHRE = ORANGE = mat("paint_orange", (.50, .235, .035), .55, tex="paint", wear=.9, dirt=.45, bump=.0006); CLOTH = mat("paint_slate", (.40, .295, .185), .82, tex="paint", wear=.12, dirt=.6, bump=.0015, kind="cloth"); BLACK.name = "paint_dark"  # ochre marks what moves; the cloth is coated aramid, straw coloured. Both keep names the game export bakes
GROUND = -7.4; tri = lambda t: 2*abs(t-math.floor(t+.5))
def solid(name, P, Q, m, smooth=True):
    """Closed sheet between two grids of points, P outside and Q inside."""
    bm = bmesh.new(); a = [[bm.verts.new(p) for p in r] for r in P]; b = [[bm.verts.new(p) for p in r] for r in Q]; I, J = len(P), len(P[0])
    for i in range(I-1):
        for j in range(J-1): bm.faces.new((a[i][j], a[i+1][j], a[i+1][j+1], a[i][j+1])); bm.faces.new((b[i][j], b[i][j+1], b[i+1][j+1], b[i+1][j]))
    e = [(i, 0) for i in range(I)]+[(I-1, j) for j in range(1, J)]+[(i, J-1) for i in range(I-2, -1, -1)]+[(0, j) for j in range(J-2, 0, -1)]
    for (i, j), (k, l) in zip(e, e[1:]+e[:1]): bm.faces.new((a[i][j], b[i][j], b[k][l], a[k][l]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); o = add(name, bm, m, 0, smooth); smooth and o.data.set_sharp_from_angle(angle=math.radians(50)); return o
def tube(name, pts, r, m, seg=12):
    """Bent tube through every point given."""
    pts = [V(p) for p in pts]; bm = bmesh.new(); prev = None; n = None
    for i, p in enumerate(pts):
        d = (pts[min(i+1, len(pts)-1)]-pts[max(i-1, 0)]).normalized(); n = d.orthogonal().normalized() if n is None else (n-d*n.dot(d)).normalized(); b = d.cross(n); c = [bm.verts.new(p+(n*math.cos(t)+b*math.sin(t))*r) for t in np.linspace(0, 2*math.pi, seg, endpoint=False)]
        if prev: [bm.faces.new((prev[k], c[k], c[(k+1) % seg], prev[(k+1) % seg])) for k in range(seg)]
        else: bm.faces.new(c)
        prev = c
    bm.faces.new(prev[::-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); o = add(name, bm, m, 0, True); o.data.set_sharp_from_angle(angle=math.radians(50)); return o
# ---------------------------------------------------------------- cab: high over the bow, so the crew look down past the bag at the cut. Glass in the chin too
C0 = V((-12, 0, 4.2)); SEC = [ring(-14.75, 1.02, 3.35, 4.45, .30, .28), ring(-13.45, 1.60, 2.95, 5.35, .55, .66), ring(-11.4, 1.70, 2.90, 5.50, .55, .68), ring(-9.95, 1.46, 3.0, 5.22, .55, .60)]
bm = bmesh.new(); R = [[bm.verts.new((p.x, p.y*.97, C0.z+(p.z-C0.z)*.97)) for p in s] for s in SEC]
for j, (a, b) in enumerate(zip(R, R[1:])):
    for i in range(8):
        if (j == 0 and i != 6) or (j == 1 and i in (0, 4)): continue
        bm.faces.new((a[i], a[(i+1) % 8], b[(i+1) % 8], b[i]))
bm.faces.new(R[0]); bm.faces.new(R[-1]); add("pressure_shell", bm, LINER, 0)
cabin(-12.1, 3.145, (-.62, .62), 1.85, (-13.12, 3.89), roof=5.30); box("cabin_floor", (-12.0, 0, 3.12), (3.2, 2.1, .05), GREY, 0); box("cabin_lamp", (-12.0, 0, 5.30), (.6, .14, .05), LAMP, .005); box("aft_bulkhead", (-10.4, 0, 4.2), (.1, 2.2, 1.9), LINER, .02)
aft(-10.45, 3.26, 5.14, 2.1)
for y in (-1.08, 1.08): stow(-11.0, y, 3.15, 3)
k = 0
for s, (a, b) in enumerate(zip(SEC, SEC[1:])):
    for i in range(8):
        q = facing([V(p) for p in (b[i], b[(i+1) % 8], a[(i+1) % 8], a[i])], C0)
        if s == 0 and i != 6: window(q, k); k += 1; continue
        if s == 1 and i in (0, 4): window(lerpq(q, 0, 1, .40, 1), k); k += 1; q = lerpq(q, 0, 1, 0, .40)
        nu, nv = max(1, round((q[1]-q[0]).length/1.35)), max(1, round((q[3]-q[0]).length/1.25))
        for u in range(nu):
            for v in range(nv): shell(f"hull_{s}{i}{u}{v}", lerpq(q, u/nu, (u+1)/nu, v/nv, (v+1)/nv), OCHRE if s == 2 and i in (1, 2, 3) else WHITE, C0, pitch=.36)
shell("nose", [SEC[0][j] for j in (0, 1, 4, 5)][::-1], WHITE, C0); shell("nose", [SEC[0][j] for j in (1, 2, 3, 4)], WHITE, C0); shell("nose", [SEC[0][j] for j in (0, 5, 6, 7)], WHITE, C0)
lathe("docking_ring", [(0, .34), (.10, .34), (.14, .30), (.14, .22), (.05, .21), (.05, 0)], STEEL, 48, V((-1, 0, 0)), V((-14.77, 0, 3.9))); bolts([V((-14.88, .28*math.cos(t), 3.9+.28*math.sin(t))) for t in np.linspace(0, 6.283, 12, endpoint=False)], -X_, .016)
for y in (-.55, .55): lamp((-14.55, y, 3.16), (-1, 0, -.42), .34); box("lamp_bracket", (-14.40, y, 3.28), (.16, .12, .16), STEEL, .01)
for y in (-.8, .8): rail((-13.0, y, 5.42), (-11.5, y, 5.50), Z_)
mark("cabin")
# ---------------------------------------------------------------- crew: bunks for two and a wash place, short, because the ice fields are close
HC = V((0, 0, 4.12)); RH = 1.42; lathe("quarters", [(-9.95, 1.0), (-9.95, 1.30), (-9.8, RH), (-7.05, RH), (-6.75, 1.25), (-6.5, .8), (-6.45, 0)], WHITE, 88, at=HC); lathe("neck_ring", [(-10.02, 1.2), (-10.02, 1.60), (-9.86, 1.60), (-9.86, 1.2)], ALU, 80, at=HC)
for x in (-9.0, -7.2): lathe("frame_ring", [(x-.05, RH-.01), (x-.05, RH+.035), (x+.05, RH+.035), (x+.05, RH-.01)], ALU, 72, at=HC); bolts([HC+V((x, (RH+.037)*math.cos(t), (RH+.037)*math.sin(t))) for t in np.linspace(0, 6.283, 24, endpoint=False)], X_, .018)
for s in (-1, 1): t = .2; n = V((0, s*math.cos(t), math.sin(t))); p = HC+X_*-8.1+n*(RH-.02); lathe("port_frame", [(-.03, .34), (.05, .34), (.07, .31), (.07, .24), (.035, .22), (.02, .22)], GREY, 40, n, p); lathe("port_glass", [(.028, .225), (.034, .12), (.036, 0)], LENS, 32, n, p); bolts([p+n*.072+Matrix.Rotation(a, 3, n)@(X_*.275) for a in np.linspace(0, 6.283, 10, endpoint=False)], n, .015); rail((-8.8, s*.80, HC.z+1.165), (-7.4, s*.80, HC.z+1.165), (0, s*.55, .83)); n = V((0, s*math.cos(.75), math.sin(.75))); rcs(HC+X_*-9.45+n*(RH-.01), n)
lathe("hatch", [(0, 0), (.09, .32), (.11, .44), (.10, .52), (.03, .56), (0, .60), (-.12, .60)], WHITE, 64, Z_, V((-8.1, 0, HC.z+RH-.02)))
name("PELICAN", -8.1, 3.82, .34, INK, .40)
for s in (-1, 1):  # the cylinder is skinned in plates; the ones at the working height come off
    A = lambda a, b: (a, b) if s > 0 else (math.pi-b, math.pi-a)
    for x0, x1, a, b, m in ((-9.72, -9.10, -.62, .08, WHITE), (-9.72, -9.10, .14, .80, WHITE), (-8.90, -8.34, .42, .86, WHITE), (-7.86, -7.30, .42, .86, WHITE), (-8.90, -7.30, -1.05, -.62, GREY)): saddle("quarters_plate", HC, x0, x1, RH, *A(a, b), .016, m)
    for x in (-9.41, -8.10): r_ = RH+.035; t = -.80 if x > -9 else -.27; c = V((0, s*math.cos(t), math.sin(t))); rod("plate_latch", HC+X_*(x-.06)+c*r_, HC+X_*(x+.06)+c*r_, .015, STEEL, seg=12)
# ---------------------------------------------------------------- spine: square frame with bays as long as what they carry, then a cage that widens round the tank
S, ZC = 1.3, .2; XN = [-7.6, -5.2, -2.4, .6, 3.6, 6.6]; cor = [(-S, ZC-S), (-S, ZC+S), (S, ZC+S), (S, ZC-S)]; W = 2.25; big = [(-W, ZC-W), (-W, ZC+W), (W, ZC+W), (W, ZC-W)]; XB = (7.9, 12.5)
for y, z in cor: rod("longeron", (-7.75, y, z), (6.7, y, z), .10, WHITE)
def nodes(x, cs):
    for a, b in zip(cs, cs[1:]+cs[:1]): rod("batten", (x, *a), (x, *b), .065, WHITE, seg=14)
    for y, z in cs: box("node", (x, y, z), (.32, .28, .28), ALU, .03); bolts([V((x+d, y+math.copysign(.141, y), z+e)) for d in (-.10, .10) for e in (-.09, .09)], V((0, math.copysign(1, y), 0)), .02)
for x in XN: nodes(x, cor)
for x in XB: nodes(x, big)
for i, (x0, x1) in enumerate(zip(XN, XN[1:])):
    for k_, (a, b) in enumerate(zip(cor, cor[1:]+cor[:1])): p, q = ((x0, *a), (x1, *b)) if i % 2 else ((x0, *b), (x1, *a)); rod("diagonal", p, q, .05, WHITE, seg=14)
for (a, b) in zip(cor, big): rod("splay", (XN[-1], *a), (XB[0], *b), .10, WHITE); rod("cage_tube", (XB[0], *b), (XB[1], *b), .11, OCHRE if b[1] > 0 else WHITE)
for a, b in zip(big, big[1:]+big[:1]):
    if a[1] != b[1]: rod("cage_brace", (XB[0], *a), ((XB[0]+XB[1])/2, (a[0]+b[0])/2*1.33, ZC), .05, WHITE, seg=14); rod("cage_brace", (XB[1], *b), ((XB[0]+XB[1])/2, (a[0]+b[0])/2*1.33, ZC), .05, WHITE, seg=14); rod("cage_brace", (XB[0], *b), ((XB[0]+XB[1])/2, (a[0]+b[0])/2*1.33, ZC), .05, WHITE, seg=14); rod("cage_brace", (XB[1], *a), ((XB[0]+XB[1])/2, (a[0]+b[0])/2*1.33, ZC), .05, WHITE, seg=14); box("brace_node", ((XB[0]+XB[1])/2, (a[0]+b[0])/2*1.33, ZC), (.34, .14, .34), ALU, .03)
for x in (-7.6, -5.2):  # cradle: the crew's cylinder stands on the front of the spine
    for s in (-1, 1): xx = max(-9.2, min(x, -7.3)); strut((x, s*S, ZC+S), (xx if x < -6 else -7.2, s*.95, HC.z-1.08), .08, WHITE); box("cradle_foot", (xx if x < -6 else -7.2, s*.95, HC.z-1.06), (.5, .34, .30), STEEL, .03)
for s in (-1, 1): strut((-7.6, s*S, ZC+S), (-9.70, s*.95, HC.z-1.24), .08, WHITE); box("cradle_foot", (-9.70, s*.95, HC.z-1.12), (.42, .34, .30), STEEL, .03)
# ---------------------------------------------------------------- bow: the chest the vapour is drawn into. A cold wall inside turns most of it back to frost
X0, ZP, RB = -10.5, -2.1, 4.2; HP = V((X0, 0, ZP)); BC = V((0, 0, ZP))
lathe("chest", [(-9.4, 0), (-9.4, 2.86), (-9.36, 2.9), (-9.0, 2.9), (-8.98, 2.88), (-8.96, 2.9), (-8.5, 2.9), (-7.95, 2.2), (-7.9, 0)], WHITE, 112, at=BC); lathe("chest_band", [(-8.92, 2.89), (-8.92, 2.93), (-8.6, 2.93), (-8.6, 2.89)], OCHRE, 96, at=BC); bolts([BC+V((-9.18, 2.905*math.cos(t), 2.905*math.sin(t))) for t in np.linspace(0, 6.283, 40, endpoint=False)], X_, .02)
lathe("apron", [(-9.4, 2.84), (-10.34, 4.04), (-10.30, 4.08), (-9.34, 2.88), (-9.4, 2.84)], GREY, 96, at=BC)  # closes the back of the bag
for t in np.linspace(0, 2*math.pi, 16, endpoint=False)+math.pi/16: e = V((0, math.cos(t), math.sin(t))); girder("apron_rib", BC+X_*-9.05+e*2.92, BC+X_*-10.22+e*4.10, (.08, .34), (.08, .14), WHITE, e.cross(X_), .01)
lathe("hoop_ring", [(-.05, RB+.26), (.24, RB+.26), (.24, RB-.20), (0, RB-.20), (0, RB-.14), (.18, RB-.14), (.18, RB+.20), (-.05, RB+.20), (-.05, RB+.26)], ALU, 128, at=HP)  # fixed. The hem of the bag runs in its channel
bolts([HP+V((.12, (RB+.262)*math.cos(t), (RB+.262)*math.sin(t))) for t in np.linspace(0, 6.283, 48, endpoint=False)], X_, .02)
for z in (-1.35, 1.35):  # intakes, with bars, so a stone cannot follow the vapour in
    at = V((-9.4, 0, ZP+z)); lathe("intake", [(0, .78), (.10, .78), (.14, .72), (.14, .62), (.02, .60), (.02, 0)], STEEL, 56, V((-1, 0, 0)), at); lathe("intake_dark", [(.025, .59), (.03, 0)], DARK, 40, V((-1, 0, 0)), at); [rod("intake_bar", at+V((-.10, y, -math.sqrt(.44-y*y))), at+V((-.10, y, math.sqrt(.44-y*y))), .022, ALU, seg=10) for y in (-.45, -.27, -.09, .09, .27, .45)]
for s in (-1, 1): label("INTAKE", V((-9.40, 0, ZP+s*2.28)), -X_, Z_, .16, INK); label("KEEP LINES CLEAR", V((-9.40, 0, ZP+s*2.28-.17)), -X_, Z_, .075, INK)
lathe("sniffer", [(0, .16), (.18, .16), (.22, .10), (.36, .08), (.38, 0)], OCHRE, 28, V((-1, 0, 0)), V((-9.4, 0, ZP)))  # tells the crew how thick the vapour is
for y, z in cor: r = V((0, y, z-ZP)); q = BC+X_*-8.25+r.normalized()*2.5; strut((-7.6, y, z), q, .09, WHITE); box("chest_lug", q, (.36, .30, .30), STEEL, .03)
for s in (-1, 1): strut((-5.2, s*S, ZC-S), BC+V((-8.2, s*1.5, -2.0)), .08, WHITE); box("chest_lug", BC+V((-8.2, s*1.5, -2.0)), (.36, .30, .30), STEEL, .03)
for s in (-1, 1): p = HP+V((.12, s*1.0, math.sqrt((RB+.26)**2-1))); box("ring_lug", p, (.24, .36, .20), STEEL, .02); strut(p, (-9.70, s*.95, HC.z-1.24), .06, WHITE)
for s in (-1, 1):  # hinge: one pin a side carries all six hoops, with a slewing motor outside the ring
    lathe("hinge_pin", [(-4.55, 0), (-4.55, .10), (-3.22, .10), (-3.22, .15), (-3.16, .15), (-3.16, 0)], STEEL, 28, V((0, -s, 0)), HP); box("hinge_bracket", HP+V((.20, s*(RB+.02), 0)), (.44, .16, 1.0), STEEL, .03); lathe("hinge_motor", [(4.34, .30), (4.40, .42), (4.78, .42), (4.84, .36), (4.84, .20), (4.98, .18), (4.98, 0)], GREY, 40, V((0, s, 0)), HP); bolts([HP+V((.35*math.cos(t), s*4.842, .35*math.sin(t))) for t in np.linspace(0, 6.283, 10, endpoint=False)], V((0, s, 0)), .02); box("motor_arm", HP+V((.42, s*4.50, 0)), (.55, .26, .34), STEEL, .03); hose("motor_line", [HP+V((.1, s*4.9, .1)), HP+V((.5, s*4.95, .4)), HP+V((1.0, s*4.0, .9)), HP+V((1.75, s*2.70, 1.0))], .035, CABLE)
# cheeks: plates that close the corners of the mouth, where the pleats run out at the hinge
for s in (-1, 1): solid("cheek", [[HP+V((-.07-rr*math.cos(t), s*4.33, rr*math.sin(t))) for rr in (.05, .5, .95)] for t in np.linspace(-math.pi/2, math.pi/2, 25)], [[HP+V((-.07-rr*math.cos(t), s*4.29, rr*math.sin(t))) for rr in (.05, .5, .95)] for t in np.linspace(-math.pi/2, math.pi/2, 25)], OCHRE, False); bolts([HP+V((-.07-.87*math.cos(t), s*4.332, .87*math.sin(t))) for t in np.linspace(-1.45, 1.45, 11)], V((0, s, 0)), .02); [box("cheek_stay", HP+V((.02, s*4.31, z)), (.30, .10, .16), STEEL, .01) for z in (-.86, .86)]
# vapour lines: from the chest up both sides of the spine to the still
for s in (-1, 1):
    hose("vapour_line", [BC+V((-8.05, s*1.35, 1.1)), BC+V((-7.2, s*1.62, 1.6)), (-6.4, s*1.64, .2), (-5.2, s*1.64, .75), (-4.4, s*1.55, 1.2), (-3.95, s*1.1, 1.85), (-3.85, s*.75, 2.15)], .17, ALU); [box("line_clamp", (x, s*1.52, z), (.10, .50, .42), STEEL, .015) for x, z in ((-6.35, .21), (-5.2, .75))]
# ---------------------------------------------------------------- the still: boils the frost clean and sends steam round the coil to the pumps
SX = -3.75; zt = ZC+S; box("still_base", (SX, 0, zt+.10), (1.9, 2.5, .20), STEEL, .03); [beam("still_beam", (SX+d, -S, zt), (SX+d, S, zt), .14, .20, ALU, .015) for d in (-.75, .75)]
lathe("still", [(.20, 0), (.20, .98), (.32, .98), (.34, .86), (2.35, .86), (2.62, .74), (2.80, .48), (2.86, .22), (3.25, .20), (3.27, .30), (3.36, .30), (3.38, 0)], WHITE, 72, Z_, V((SX, 0, zt)))
for z in (.98, 2.20): lathe("still_hoop", [(z-.035, .858), (z-.035, .885), (z+.035, .885), (z+.035, .858)], ALU, 64, Z_, V((SX, 0, zt)))
lathe("gauge", [(0, 0), (0, .11), (.05, .12), (.07, .10), (.06, .09), (.06, 0)], STEEL, 32, V((-.6, -.8, 0)), V((SX, 0, zt+2.52))+V((-.6, -.8, 0)).normalized()*.74)
tube("still_coil", [(SX+1.05*math.cos(t), 1.05*math.sin(t), zt+.62+t*.052) for t in np.linspace(0, 2*math.pi*5, 121)], .075, ALU, 10); [box("coil_post", (SX+1.05*math.cos(t), 1.05*math.sin(t), zt+1.32), (.12, .12, 2.1), STEEL, .01, (0, 0, t)) for t in (math.pi/4, 3*math.pi/4, 5*math.pi/4, 7*math.pi/4)]
tube("steam_pipe", [(SX, 0, zt+3.30), (SX+.12, 0, zt+3.62), (SX+.45, 0, zt+3.74), (SX+1.0, 0, zt+3.70), (SX+1.35, 0, zt+3.45), (SX+1.45, 0, zt+3.0), (SX+1.45, 0, zt+.55), (SX+1.6, 0, zt+.15), (SX+1.9, 0, zt-.35)], .13, ALU, 16); box("pipe_stay", (SX+1.18, 0, zt+1.75), (.60, .12, .10), STEEL, .01)
for i, (x, y) in enumerate(((-1.35, -.55), (-1.35, .55))): at = V((x, y, ZC-.35)); [beam("pump_rail", (x+d, -S, ZC-S+.05), (x+d, S, ZC-S+.05), .10, .14, ALU, .01) for d in (-.6, .6) if i == 0]; lathe("pump", [(-.95, 0), (-.95, .34), (-.85, .44), (.15, .44), (.20, .36), (.75, .36), (.85, .28), (.95, .28), (.95, 0)], GREY, 44, at=at); [lathe("pump_rib", [(d-.02, .43), (d-.02, .50), (d+.02, .50), (d+.02, .43)], GREY, 40, at=at) for d in np.linspace(-.7, 0, 7)]; [box("pump_foot", (x+d, y, ZC-.96), (.16, .56, .46), STEEL, .02) for d in (-.6, .6)]; hose("pump_line", [(-.45, y, ZC-.35), (.2, y, ZC-.3), (1.6, y*1.1, ZC-.55), (5.8, y*1.1, ZC-.55), (6.8, y*.8, ZC-.4), (7.55, y*.5, ZC-.2)], .09, ALU); hose("pump_in", [(SX+1.9, 0, zt-.35), (-1.6, y*.5, zt-.7), (-1.35, y, ZC+.05)], .10, ALU)
box("equipment", (-6.4, 0, ZC-.55), (1.3, 1.7, 1.2), GREY, .03); [beam("bay_rail", (-6.4+d, -S, ZC-S+.05), (-6.4+d, S, ZC-S+.05), .10, .20, ALU, .01) for d in (-.45, .45)]; [box("lash", (-6.4+d, 0, ZC-.55), (.07, 1.73, 1.23), ALU, .008) for d in (-.4, .4)]; [box("cooling_fin", (-6.7+i*.12, 0, ZC+.12), (.03, 1.3, .16), ALU, .004) for i in range(6)]
# ---------------------------------------------------------------- tanks: one big one for what she makes, two small ones for oxygen
def foil(c, r, seed):
    """Crumpled insulation. The mesh keeps the Heron's 1.22 m radius and the object is scaled, because the game export wraps every foil in a 1.235 m sphere."""
    k = r/1.22; bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=7, radius=1); d = np.array([v.co for v in bm.verts], np.float32); p = d*r
    w = p+nz.fbm(p, 2, 3, .5, seed)[:, None]*.12; d1, d2, i = nz.cells(w, 2.9, seed); h = (np.abs(nz.fbm(w, 2.5, 4, .55, seed+3)))*-.032+(i-.5)*.017*np.clip((d2-d1)*3, 0, 1)-.013*np.exp(-((d2-d1)/.05)**2); h = h*(1-np.exp(-(d[:, 0]/.03)**2)*.8); p = (p+d*h[:, None])/k
    for v, q in zip(bm.verts, p): v.co = q
    o = add("tank_mli", bm, FOIL, 0, True); o.location = c; o.scale = (k,)*3
TR = 2.72; c = V((10.2, 0, ZC)); foil(c, TR, 41); lathe("tank_strap", [(-.13, TR-.03), (-.13, TR+.075), (.13, TR+.075), (.13, TR-.03)], ALU, 128, X_, c)
for y, z in big:
    n = V((0, y, z-ZC)).normalized(); b = c+n*(TR+.05); lathe("tank_boss", [(-.02, .26), (.08, .26), (.13, .16), (.20, .15), (.20, 0)], STEEL, 28, n, b)
    for xn in XB: e = V((xn, y, z)); q = (e-b-n*.13).normalized(); rod("tank_strut", b+n*.10, e, .07, WHITE, seg=16); rod("strut_sleeve", b+n*.10, b+n*.10+q*.34, .095, STEEL, seg=16)
lathe("tank_neck", [(-.10, .62), (.06, .62), (.10, .50), (.22, .48), (.22, 0)], ALU, 40, -X_, c-X_*(TR-.02)); hose("feed", [c+V((TR-.03, 0, -.6)), c+V((TR+.3, 0, -.7)), (14.0, 0, ZC-.72)], .12, ALU)
for s in (-1, 1):
    r = 1.0; c2 = V((4.9, s*1.22, ZC+S+1.22)); foil(c2, r, 51+s); lathe("tank_strap", [(-.08, r-.03), (-.08, r+.04), (.08, r+.04), (.08, r-.03)], ALU, 72, X_, c2)
    for d in (-1, 1): beam("small_cradle", (4.9+d*.42, s*.25, ZC+S+.05), (4.9+d*.42, s*2.1, ZC+S+.05), .12, .14, STEEL, .015); [strut((4.9+d*.42, s*yy, ZC+S+.1), c2+V((d*.06, s*(yy-1.22)*1.02, -.72)), .045, WHITE, seg) if False else rod("cradle_leg", (4.9+d*.42, s*yy, ZC+S+.1), c2+V((d*.05, s*(yy-1.22)*1.12, -.70)), .05, WHITE, seg=14) for yy in (.45, 1.99)]
    hose("oxygen_line", [c2+V((.6, 0, -.80)), c2+V((1.1, -s*.1, -1.0)), (6.9, s*1.0, ZC+S-.25), (8.4, s*1.75, ZC+W-.3), (12.4, s*1.85, ZC+W-.28), (13.95, s*1.2, ZC+1.3)], .06, ALU)
# ---------------------------------------------------------------- hold: a deep lined trough. Ice that sees the sun is ice lost, so the sides are solid and the radiators roof it over
HX0, HX1, HY, HT, HM = -2.6, 6.9, 2.75, -1.75, -2.75
def uu(x, r, n=22): return [V((x, -r, HT))]+[V((x, -r*math.cos(t), HM-r*math.sin(t))) for t in np.linspace(0, math.pi, n)]+[V((x, r, HT))]
FRX = np.linspace(HX0, HX1, 6)
for i, (a, b) in enumerate(zip(FRX, FRX[1:])): solid("hold_skin", [uu(x, HY) for x in np.linspace(a+.03, b-.03, 3)], [uu(x, HY-.09) for x in np.linspace(a+.03, b-.03, 3)], BLACK if i == 4 else WHITE)
for i, x in enumerate(FRX): e = i in (0, 5); solid("hold_rib", [uu(x-.09, HY+(.17 if e else .12)), uu(x+.09, HY+(.17 if e else .12))], [uu(x-.09, HY-.10), uu(x+.09, HY-.10)], OCHRE if e else GREY)
for x in (HX0, HX1):
    q = uu(x, HY-.08); bm = bmesh.new(); a = [bm.verts.new(p-X_*.05) for p in q]; b = [bm.verts.new(p+X_*.05) for p in q]; bm.faces.new(a); bm.faces.new(b[::-1]); n = len(q); [bm.faces.new((a[i], a[(i+1) % n], b[(i+1) % n], b[i])) for i in range(n)]; bmesh.ops.recalc_face_normals(bm, faces=bm.faces); add("hold_end", bm, WHITE, .006); d = -.10 if x < 0 else .10
    for y in (-1.6, 0, 1.6): zb = HM-math.sqrt((HY-.1)**2-y*y); beam("end_rib", (x+d, y, zb+.05), (x+d, y, HT-.05), .10, .12, GREY, .012, Y_)
    rod("end_rail", (x, -HY, HT), (x, HY, HT), .08, ALU)
for s in (-1, 1):
    rod("hold_rail", (HX0-.1, s*HY, HT), (HX1+.1, s*HY, HT), .09, ALU)
    for x in (-2.4, .6, 3.6, 6.6): xh = min(FRX, key=lambda q: abs(q-x)); strut((x, s*S, ZC-S), (xh, s*HY, HT+.02), .08, WHITE); box("hold_lug", (xh, s*HY, HT), (.32, .26, .24), STEEL, .02)
    rod("hold_stay", (.6, s*S, ZC-S), (FRX[0], s*HY, HT), .045, WHITE); rod("hold_stay", (3.6, s*S, ZC-S), (FRX[5], s*HY, HT), .045, WHITE)
    for j, z in enumerate((-2.25, -2.75, -3.25)):  # brine pipes keep the lining cold
        y = s*(HY+.08 if z >= HM else math.sqrt((HY+.08)**2-(z-HM)**2)); rod("brine_pipe", (HX0+.12, y, z), (HX1-.12, y, z), .045, ALU, seg=12)
    hose("brine_feed", [(HX0+.14, s*(HY+.08), -2.25), (HX0-.30, s*(HY+.05), -2.15), (-3.35, s*2.3, -1.5), (-3.2, s*1.62, -.6), (-3.2, s*1.56, .9), (-3.25, s*1.35, 1.65), (SX+.42, s*.84, zt+.30)], .045, ALU)
# ---------------------------------------------------------------- radiators: a bowed roof that keeps the sun off the hold and gets rid of the still's heat
def leaf(q, m0, side, tip=False):
    """Radiator leaf on any flat four-cornered outline: q goes root front, root back, tip back, tip front. side: +1 when the cross product points up."""
    q = [V(p) for p in q]; n = (q[1]-q[0]).cross(q[3]-q[0]).normalized()*side; bm = bmesh.new(); A_ = [bm.verts.new(p+n*.03) for p in q]; B_ = [bm.verts.new(p-n*.03) for p in q]; bm.faces.new(A_); bm.faces.new(B_[::-1]); [bm.faces.new((A_[i], B_[i], B_[(i+1) % 4], A_[(i+1) % 4])) for i in range(4)]; add("rad_core", bm, RAD, .004)
    for i in range(5): u = (i+.5)/5; girder("rad_fin", q[0].lerp(q[1], u), q[3].lerp(q[2], u), (.20, .11), (.16, .11), RAD, (q[1]-q[0]), .008)
    for a, b in ((0, 3), (1, 2)): girder("rad_edge", q[a], q[b], (.09, .17), (.09, .15), ALU, q[1]-q[0], .015)
    for a, b in ((0, 1), (3, 2)): d = (q[b]-q[a]).normalized(); rod("rad_header", q[a]-d*.07, q[b]+d*.07, .085, ALU, seg=20)
    f = lambda v: (q[0].lerp(q[3], v), q[1].lerp(q[2], v)); a, b = f(.5); girder("rad_spar", a, b, (.14, .18), (.14, .18), ALU, q[3]-q[0], .015)
    if tip: d = (q[3]-q[0]).normalized(); girder("wing_tip", q[3]+d*.14-(q[2]-q[3])*.03, q[2]+d*.14+(q[2]-q[3])*.03, (.26, .20), (.26, .20), BLACK, d, .03)
for s in (-1, 1):
    r0, r1, w0, w1, t0, t1 = V((-1.7, s*.75, 4.55)), V((6.3, s*.75, 4.55)), V((-1.7, s*4.3, 4.45)), V((6.3, s*4.3, 4.45)), V((-.9, s*8.3, 3.15)), V((6.3, s*8.3, 3.15)); o = V((0, s*.24, -.03)); leaf([r0, r1, w1, w0], RAD, s); leaf([w0+o, w1+o, t1, t0], RAD, s, True)
    for x in (-1.3, 2.3, 5.9):
        p = V((x, s*4.3, 4.45))+o*.5; rod("rad_wrist", p-X_*.24, p+X_*.24, .15, STEEL, seg=24); xn = min((-2.4, .6, 3.6, 6.6), key=lambda q: abs(q-x+(.7 if x < 0 or x == 2.3 else -.7))); u = V((x, s*3.1, 4.48)); box("rad_clevis", u-Z_*.17, (.34, .28, .20), STEEL, .02); strut(u-Z_*.22, (xn, s*S, ZC+S), .07, WHITE); u2 = V((x, s*1.1, 4.54)); box("rad_clevis", u2-Z_*.17, (.34, .28, .20), STEEL, .02); strut(u2-Z_*.22, (xn, s*S, ZC+S), .06, WHITE)
        v = (w0+o).lerp(t0, .55); u3 = V((max(x, -.9), v.y, v.z)); box("rad_clevis", u3-Z_*.18, (.30, .26, .20), STEEL, .02); strut(u3-Z_*.22, u-Z_*.24, .045, WHITE)
    for x in (-1.2, 6.1): p = V((x, s*4.3, 4.45)); hose("coolant", [p+V((0, -s*.12, .02)), p+V((0, s*.08, .30)), p+o+V((0, s*.12, .02))], .04, CABLE); p = V((x, s*.75, 4.55)); hose("coolant", [p, p+V((0, -s*.25, -.1)), p+V((0, -s*.35, -.8)), V((x, s*.6, ZC+S+.6)), V((x, s*(S-.1), ZC+S+.05))], .045, CABLE)
# ---------------------------------------------------------------- engines: two short, wide steam engines on a cone. Low heat, big throats
E0, rE = 13.9, 2.25; C = V((0, 0, ZC)); K = 1.30; YE = 1.22
lathe("aft_drum", [(E0, 0), (E0, rE-.2), (E0+.08, rE), (E0+.75, rE), (E0+.76, rE-.02), (E0+.78, rE), (E0+.95, rE), (E0+1.55, rE-.35), (E0+1.6, rE-.5), (E0+1.6, 0)], WHITE, 112, at=C); lathe("aft_band", [(E0+.14, rE-.01), (E0+.14, rE+.02), (E0+.42, rE+.02), (E0+.42, rE-.01)], OCHRE, 112, at=C); bolts([C+V((E0+.6, (rE+.005)*math.cos(t), (rE+.005)*math.sin(t))) for t in np.linspace(0, 6.283, 32, endpoint=False)], X_, .02)
for i in range(10): a = i*2*math.pi/10; saddle("drum_plate", C, E0+.48, E0+.73, rE, a+.05, a+2*math.pi/10-.05, .014, GREY if i in (2, 7) else WHITE)
for y, z in big: q = V((E0+.05, y*.70, ZC+(z-ZC)*.70)); strut((XB[1], y, z), q, .12, WHITE, None, -X_, .42)
for y in (-YE, YE):
    at = V((E0+1.6, y, ZC)); rr = lambda *p: [((x-6.6)*K if x < 7.75 else 1.15*K+(x-7.74)*1.5*K, r*K) for x, r in p]; g = lambda t: .19+.66*math.sin(t*math.pi/2)**.72*(1-.06*t); bx = lambda x: 1.15*K+(x-7.74)*1.5*K
    lathe("thrust_cone", rr((6.6, .66), (6.66, .66), (6.85, .46), (7.02, .40), (7.02, .28)), STEEL, 56, at=at); lathe("chamber", rr((7.0, 0), (7.0, .30), (7.08, .35), (7.4, .35), (7.54, .28), (7.66, .195), (7.74, .19)), NOZ, 48, at=at)
    bell = lambda e: [(7.74+1.0*t+1e-6, g(t)+e) for t in np.linspace(0, 1, 18)]; lathe("bell", [(bx(x), r*K) for x, r in bell(0)+bell(-.022)[::-1]], NOZ, 80, at=at)
    for t in (.14, .40, .70, .98): x = bx(7.74+t); lathe("bell_hoop", [(x-.025, g(t)*K-.01), (x-.025, g(t)*K+.035), (x+.025, g(t)*K+.035), (x+.025, g(t)*K-.01)], NOZ, 72, at=at)
    for t in np.linspace(.4, 6.683, 4, endpoint=False): c_, s_ = math.cos(t)*K, math.sin(t)*K; rod("gimbal_actuator", at+V((.05, .58*c_, .58*s_)), at+V((.68, .49*c_, .49*s_)), .06, STEEL, seg=14); rod("actuator_rod", at+V((.62, .50*c_, .50*s_)), at+V((1.02, .34*c_, .34*s_)), .036, ALU, seg=12); a_ = t+.75; c_, s_ = math.cos(a_)*K, math.sin(a_)*K; hose("prop_line", [at+V((.02, .56*c_, .56*s_)), at+V((.40, .70*c_, .70*s_)), at+V((.72, .54*c_, .54*s_)), at+V((1.0, .32*c_, .32*s_))], .05, ALU)
for y, z in big: n = V((0, math.copysign(.8, y), math.copysign(.6, z-ZC))).normalized(); p = V((XB[1], y, z)); rcs(p+n*.16, n)
# ---------------------------------------------------------------- legs: four, wide apart, long enough to keep the ring off the pad
for x, fx, y0, z0, xb in ((-5.2, -6.6, S, ZC-S, -2.4), (7.9, 9.7, W, ZC-W, 12.5)):
    for s in (-1, 1):
        a, foot = V((x, s*y0, z0)), V((fx, s*4.7, GROUND)); top = foot+Z_*.40; strut(a, top, .095, WHITE); rod("leg_ram", a, a.lerp(top, .46), .14, GREY, seg=24); rod("leg_gland", a.lerp(top, .435), a.lerp(top, .475), .165, STEEL, seg=24); strut((xb, s*(S if xb < 0 else W), ZC-(S if xb < 0 else W)), a.lerp(top, .455), .055, WHITE); lathe("leg_foot", [(0, 0), (0, .52), (.05, .60), (.12, .58), (.18, .32), (.28, .19), (.42, .17), (.42, 0)], WORN, 40, Z_, foot); lathe("foot_band", [(.05, .602), (.05, .612), (.10, .60), (.10, .56), (.05, .58)], OCHRE, 40, Z_, foot)
# ---------------------------------------------------------------- comms on the cage, clear of the roof
m0 = V((12.5, 0, ZC+W)); m1 = m0+Z_*1.5; box("mast_foot", m0+Z_*.04, (.34, .34, .22), STEEL, .02); rod("mast", m0, m1, .06, WHITE); [strut(m0+Z_*.95, (12.5, y, ZC+W), .035, WHITE) for y in (-1.2, 1.2)]; dn = V((-.35, -.45, .80)).normalized(); box("dish_gimbal", m1, (.24, .24, .28), GREY, .02); lathe("dish", [(0, .04), (.05, .24), (.14, .48), (.27, .70), (.28, .70), (.155, .47), (.06, .23), (.02, 0)], WHITE, 64, dn, m1+dn*.11); u = dn.orthogonal().normalized(); [rod("feed_leg", m1+dn*.28+Matrix.Rotation(t, 3, dn)@u*.54, m1+dn*.72+Matrix.Rotation(t, 3, dn)@u*.05, .014, ALU, seg=8) for t in (0, 2.09, 4.19)]; rod("feed_horn", m1+dn*.66, m1+dn*.80, .07, GREY)
for i in range(2): p = V((-7.3, -.35+.7*i, HC.z+RH-.06)); box("whip_foot", p+Z_*.05, (.18, .16, .20), STEEL, .01); rod("whip", p, p+V((.35, 0, 1.6+.5*i)), .018, STEEL, seg=8)
mark("body")
# ---------------------------------------------------------------- hoops: three over, three under, all on one pin a side. Angle 0 looks straight ahead, 90 straight up. Folding brings every angle to within a quarter of its distance from 90
FOLD = .25; HOOPS = {k: (a, math.copysign(90-FOLD*(90-abs(a)), a), B) for k, a, B in (("u1", 34, 3.86), ("l1", -36, 3.76), ("u2", 53, 3.66), ("l2", -54, 3.56), ("u3", 72, 3.46), ("l3", -72, 3.36))}
def on(th, ph, B, r=0): t, p = math.radians(th), math.radians(ph); d = (RB-.05+r)*math.sin(p); return HP+V((-d*math.cos(t), (B+r)*math.cos(p), d*math.sin(t)))
def out(th, ph): t, p = math.radians(th), math.radians(ph); return V((-math.sin(p)*math.cos(t), math.cos(p), math.sin(p)*math.sin(t)))
for k_, (th, _, B) in HOOPS.items():
    lip = k_[1] == "1"; r = .10 if lip else .075; tube("hoop_tube", [on(th, p, B) for p in np.linspace(5.5, 174.5, 61)], r, OCHRE if lip else ALU, 14)
    for s in (-1, 1): at = V((X0, s*(B-.0), ZP)); lathe("hoop_eye", [(-.043, .10), (-.043, .21), (.043, .21), (.043, .10), (-.043, .10)], STEEL, 32, Y_, at); girder("hoop_root", on(th, 2.2 if s > 0 else 177.8, B), on(th, 11 if s > 0 else 169, B), (.08, .22), (.10, .17), STEEL, Y_, .01)
    for p in (40, 65, 90, 115, 140): a, b = on(th, p-1.2, B), on(th, p+1.2, B); rod("hoop_ferrule", a, b, r+.028, STEEL, seg=18)
    if lip:  # a soft roll that can lean on rock
        sg = 1 if th < 0 else -1; tube("lip_roll", [on(th+sg*2.6, p, B, .02) for p in np.linspace(12, 168, 53)], .085, CABLE, 12); [box("roll_strap", on(th+sg*1.3, p, B, .01), (.12, .12, .34), STEEL, .01) for p in ()]
    mark("hoop_"+k_, HP)
# ---------------------------------------------------------------- bag. bag_open and bag_folded take turns; neither is part of a hoop, so bag_open can swell from the hinge line
def cloth(name, shut):
    for sg, ks in ((1, ("u1", "u2", "u3")), (-1, ("l1", "l2", "l3"))):
        st = [(HOOPS[k][1 if shut else 0], HOOPS[k][2]) for k in ks]+[(sg*89.2, RB-.02)]; PH = np.linspace(7, 173, 97); P = []; Q = []; M_ = 16 if not shut else 18
        for g, ((t0, b0), (t1, b1)) in enumerate(zip(st, st[1:])):
            for t in np.linspace(0, 1, M_+1)[(1 if g else 0):]:
                row, inn = [], []; th = t0+(t1-t0)*t; B = b0+(b1-b0)*t
                for ph in PH:
                    w = math.sin(math.radians(ph)); c1 = math.cos(math.radians(ph)*7+g*1.7+sg); e = math.sin(math.pi*t)
                    if shut: h = .15+w**.6*(.33+.06*c1+.03*math.cos(ph*.9+g))*tri(3*t)**.8
                    else: h = .16+w**.7*(.24+.03*c1)*e**.8+.050*w*tri(3*t)*min(1, e*3)+.022*w*math.cos(math.radians(ph)*46+g*2)*(1-e)**2
                    if shut and g == 2 and t > .7: h = h*(1-(t-.7)/.3)+.10*(t-.7)/.3
                    if not shut and g == 2: h = min(h, .16+.30*w) if t < 1 else .10
                    row.append(on(th, ph, B, h)); inn.append(on(th, ph, B, h-.022))
                P.append(row); Q.append(inn)
        solid(name, P, Q, CLOTH)
        if shut:
            for p in (25, 47, 69, 90, 111, 133, 155): tube("bag_tie", [on(st[0][0]-sg*1.2+(sg*88.4-st[0][0])*t, p, 3.9, .13+.37*math.sin(math.radians(p))**.6*min(1, 5*t, 6*(1-t))) for t in np.linspace(0, 1, 13)], .026, CABLE, 8)
        else:
            for k in ks: th, _, B = HOOPS[k]; tube("bag_seam", [on(th, p, B, .17) for p in np.linspace(9, 171, 61)], .030, CABLE, 8)
    mark(name, HP)
cloth("bag_open", False); cloth("bag_folded", True)
# ---------------------------------------------------------------- arms: short and inside the bag, one cutter, one gripper, the same ten parts as her sisters
def arm(s, head):
    sh, el, wr = V((-11.45, s*2.2, -1.0)), V((-13.05, s*2.42, -2.95)), V((-16.25, s*2.05, -3.05)); ax = V((0, 1, 0)); foot = V((-9.42, s*1.95, -1.05)); beam("arm_plate", foot+X_*.03, foot-X_*.10, 1.0, 1.0, STEEL, .03); bolts([foot-X_*.105+V((0, a, b)) for a in (-.40, 0, .40) for b in (-.40, .40)], -X_, .032)
    girder("shoulder_post", foot, V((sh.x+.05, sh.y-s*.02, sh.z)), (.62, .78), (.44, .52), GREY, Y_, .03); joint(sh, ax, .30, .64); mark(f"arm_{head}_base", sh)
    d = (el-sh).normalized(); n = ax.cross(d); n = n if n.z > 0 else -n; L = (el-sh).length; P = lambda t, a=0, b=0: sh+d*t+n*a+ax*b; girder("upper_arm", P(.12), P(L-.42), (.36, .46), (.30, .38), WHITE, ax, .03); girder("arm_band", P(.62), P(1.0), (.36, .452), (.352, .44), OCHRE, ax, .02)
    for e in (-1, 1): girder("fork_cheek", P(L-.75, 0, e*.215), P(L, 0, e*.215), (.08, .34), (.08, .46), GREY, ax, .012); rod("fork_eye", P(L, 0, e*.175), P(L, 0, e*.255), .27, GREY, seg=32); rod("fork_pin", P(L, 0, e*.22), P(L, 0, e*.30), .13, STEEL, seg=20)
    ram(P(.42, .32), P(L-.55, .30), .055, .55, ax); [beam("ram_lug", P(t, .16), P(t, .33), .10, .14, STEEL, .01, ax) for t in (.42, L-.55)]; hose("arm_line", [P(.05, -.20, .1), P(.5, -.27, .1), P(1.2, -.25, .1), P(L-.5, -.24, .1), P(L-.12, -.2, .08)], .028, CABLE); [beam("line_strap", P(t, -.24, .02), P(t, -.24, .18), .06, .10, ALU, .008, d) for t in (.75, 1.45)]; mark(f"arm_{head}_upper", sh)
    joint(el, ax, .25, .33); d = (wr-el).normalized(); n = ax.cross(d); n = n if n.z > 0 else -n; L = (wr-el).length; Q = lambda t, a=0, b=0: el+d*t+n*a+ax*b; girder("forearm", Q(.10), Q(.61*L), (.28, .36), (.26, .32), WHITE, ax, .03); girder("forearm_sleeve", Q(.57*L), Q(.63*L), (.33, .39), (.33, .39), STEEL, ax, .02); girder("forearm_tip", Q(.60*L), Q(L-.36), (.20, .25), (.18, .22), BLACK, ax, .02)
    for e in (-1, 1): girder("wrist_cheek", Q(L-.60, 0, e*.135), Q(L, 0, e*.135), (.06, .22), (.06, .32), GREY, ax, .01); rod("wrist_eye", Q(L, 0, e*.105), Q(L, 0, e*.165), .19, GREY, seg=28)
    girder("fore_band", Q(1.05), Q(1.30), (.276, .352), (.273, .346), OCHRE, ax, .02); ram(Q(.55, .30), Q(L-.62, .22), .048, .55, ax); beam("ram_lug", Q(.55, .15), Q(.55, .31), .10, .12, STEEL, .01, ax); beam("ram_lug", Q(L-.62, .08), Q(L-.62, .23), .09, .10, STEEL, .01, ax)
    for j, b in enumerate((-.07, .07)): hose("arm_line", [Q(.05, -.18, b), Q(.5, -.23, b), Q(1.2, -.21, b), Q(.60*L, -.24, b), Q(.68*L, -.22, b), Q(.80*L, -.18, b), Q(L-.1, -.15, b)], .025+.006*j, CABLE)
    [beam("line_strap", Q(t, -.19-.02*(t < 1), -.15), Q(t, -.19-.02*(t < 1), .15), .06, .10, ALU, .008, d) for t in (.70, 1.55)]; beam("line_strap", Q(.79*L, -.175, -.12), Q(.79*L, -.175, .12), .06, .10, ALU, .008, d); mark(f"arm_{head}_fore", el)
    joint(wr, ax, .16, .20); a = HER.index("    a = V((-1, 0, -.06)).normalized(); p = wr+a*.2"); exec("\n".join(q[4:] for q in HER[a:HER.index('    mark(f"arm_{head}_head", wr)')].split("\n")), dict(globals(), wr=wr, head=head)); beam("head_neck", wr, wr+V((-.24, 0, -.014)), .19, .30, STEEL, .02); rod("head_flange", wr+V((-.17, 0, -.010)), wr+V((-.23, 0, -.014)), .24, STEEL, seg=32); mark(f"arm_{head}_head", wr)
arm(-1, "cutter"); arm(1, "grip")
def bag(shut):
    """Swing the hoops and show the bag that fits."""
    bpy.context.view_layer.update()
    for o in sc.objects:
        g = o.get("grp", "")
        if g.startswith("hoop_"): a = (HOOPS[g[5:]][1]-HOOPS[g[5:]][0]) if shut else 0; b = o.get("ang", 0); o.matrix_world = Matrix.Translation(HP)@Matrix.Rotation(math.radians(a-b), 4, "Y")@Matrix.Translation(-HP)@o.matrix_world; o["ang"] = a
        if g in ("bag_open", "bag_folded"): o.hide_render = (g == "bag_open") == shut
tail = AUK[AUK.index("bpy.context.view_layer.update(); say(\"parts\""):].replace("AUK_POSE", "PELICAN_POSE").replace("auk.blend", "pelican.blend").replace("auk_{v}", "pelican_{v}"); a = tail.index('{"hero"'); b = tail.index("\n", a)
tail = tail[:a]+"""{"hero": ((-37, -31, 5.5), (-.4, 0, -.9), 45, (.60, .74, -.15)), "shut": ((-37, -31, 5.5), (-.4, 0, -.9), 45, (.60, .74, -.15)), "aft": ((37, -29, 12), (1.6, 0, -.9), 45, (-.45, .75, -.42)), "nose": ((-29, -11, 1.2), (-12.2, -.3, -.6), 42, (.62, .66, -.30)), "nose_shut": ((-29, -11, 1.2), (-12.2, -.3, -.6), 42, (.62, .66, -.30)), "bag": ((-20.5, -10.5, -3.6), (-12.3, -1.2, -2.2), 42, (.60, .72, -.22)), "hold": ((-6, -20, -1.0), (2.4, 0, -1.6), 42, (.35, .85, -.36))}"""+tail[b:]
tail = tail.replace("for v in many: aim(v);", "for v in many: aim(v); bag('shut' in v);").replace('aim("hero"); bpy.context', 'aim("hero"); bag(False); bpy.context'); exec(tail)
