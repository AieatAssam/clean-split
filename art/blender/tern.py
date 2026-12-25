"""Model the Tern, 37 m long-range sounder from the same yard as the Wren, the Heron and the Auk, nose towards -X. She goes far, stands off, knocks a rock
once and listens to it with one big mirror. Slender: cab, crew quarters, four tanks in line, engines. Every part has a job, noted where it is made.
blender -b --factory-startup -P art/blender/tern.py -- [samples] [out] [view, or several with commas, or none]
TERN_OUT=folder puts the .blend and the pictures there instead of assets/models and art/renders."""
import pathlib
_d = next(p for p in (pathlib.Path(__file__).resolve().parent, pathlib.Path.cwd()/"art/blender") if (p/"auk.py").exists()); AUK = (_d/"auk.py").read_text(); HER = (_d/"heron.py").read_text()
exec(AUK[:AUK.index("GROUND = -6.2" if "GROUND = -6.2" in AUK else "GROUND = -6.5")].replace('BOAT = "auk"', 'BOAT = "tern"').replace("AUK_OUT", "TERN_OUT").replace("auk.png", "tern.png"))  # the yard's shared builders
RED = ORANGE = mat("paint_slate", (.33, .040, .028), .55, tex="paint", wear=.9, dirt=.45, bump=.0006); BLACK.name = "paint_dark"  # black cap, white body, red bill and feet, like the bird. Red marks what moves or bites
GROUND = -5.3
# ---------------------------------------------------------------- cab: two crew, a black cap over the glass
C0 = V((-15, 0, .5)); SEC = [ring(-17.7, .95, -.30, .62, .26, .24), ring(-16.0, 1.62, -.78, 1.72, .50, .72), ring(-13.7, 1.72, -.85, 1.95, .52, .72), ring(-12.35, 1.50, -.78, 1.62, .55, .60)]
bm = bmesh.new(); R = [[bm.verts.new((p.x, p.y*.97, C0.z+(p.z-C0.z)*.97)) for p in s] for s in SEC]
for j, (a, b) in enumerate(zip(R, R[1:])):
    for i in range(8):
        if (j == 0 and i in (0, 1, 2, 3, 4)) or (j == 1 and i in (0, 4)): continue
        bm.faces.new((a[i], a[(i+1) % 8], b[(i+1) % 8], b[i]))
bm.faces.new(R[0]); bm.faces.new(R[-1]); add("pressure_shell", bm, LINER, 0)
cabin(-14.7, -.575, (-.62, .62), 1.95, (-15.72, .17), roof=1.76); box("cabin_floor", (-14.5, 0, -.60), (3.4, 2.3, .05), GREY, 0); box("aft_bulkhead", (-12.9, 0, .45), (.1, 2.3, 1.8), LINER, .02); box("cabin_lamp", (-14.6, 0, 1.76), (.6, .14, .05), LAMP, .005)
aft(-12.95, -.44, 1.34, 2.2)
for y in (-1.22, 1.22): stow(-13.45, y, -.57, 3)
k = 0
for s, (a, b) in enumerate(zip(SEC, SEC[1:])):
    for i in range(8):
        q = facing([V(p) for p in (b[i], b[(i+1) % 8], a[(i+1) % 8], a[i])], C0)
        if s == 0 and i in (0, 1, 2, 3, 4): window(q, k); k += 1; continue
        if s == 1 and i in (0, 4): window(lerpq(q, 0, 1, .46, 1), k); k += 1; q = lerpq(q, 0, 1, 0, .46)
        nu, nv = max(1, round((q[1]-q[0]).length/1.35)), max(1, round((q[3]-q[0]).length/1.25))
        for u in range(nu):
            for v in range(nv): shell(f"hull_{s}{i}{u}{v}", lerpq(q, u/nu, (u+1)/nu, v/nv, (v+1)/nv), BLACK if i in (1, 2, 3) else GREY if (s, i, u) == (2, 6, 0) else WHITE, C0, pitch=.36)
shell("nose", [SEC[0][j] for j in (0, 1, 4, 5)][::-1], WHITE, C0); shell("nose", [SEC[0][j] for j in (1, 2, 3, 4)], WHITE, C0); shell("nose", [SEC[0][j] for j in (0, 5, 6, 7)], WHITE, C0)
# the bill: a refuelling probe. On the long legs she drinks from depots without putting anybody outside
pa = V((-17.72, 0, .16)); lathe("probe_base", [(0, .30), (.07, .30), (.12, .22), (.45, .17), (.47, .13), (.47, 0)], STEEL, 40, V((-1, 0, 0)), pa); lathe("probe", [(.42, .125), (1.25, .095), (1.30, .115), (1.42, .115), (1.46, .07), (1.72, .035), (1.75, 0)], RED, 36, V((-1, 0, 0)), pa); bolts([pa+V((-.075, .25*math.cos(t), .25*math.sin(t))) for t in np.linspace(0, 6.283, 10, endpoint=False)], -X_, .02)
for y in (-.62, .62): lamp((-16.95, y, -.72), (-1, 0, -.22), .34); box("lamp_bracket", (-16.80, y, -.58), (.16, .12, .22), STEEL, .01)
for y in (-.8, .8): rail((-15.7, y, 1.74), (-13.9, y, 1.92), Z_)
for s in (-1, 1): rail((-13.55, s*1.72, .3), (-12.6, s*1.56, .3), (.15, s, 0))
mark("cabin")
# ---------------------------------------------------------------- crew quarters: months at a time, so bunks, galley and a storm shelter behind a water jacket
RH = 1.62; HZ = .40; HC = V((0, 0, HZ)); lathe("quarters", [(-12.35, 1.2), (-12.35, 1.50), (-12.2, RH), (-6.6, RH), (-6.35, 1.45), (-6.1, 1.0), (-6.1, 0)], WHITE, 96, at=HC); lathe("neck_ring", [(-12.42, 1.45), (-12.42, 1.78), (-12.26, 1.78), (-12.26, 1.45)], ALU, 80, at=HC)
for x in (-11.0, -9.4, -7.8, -6.75): lathe("frame_ring", [(x-.05, RH-.01), (x-.05, RH+.035), (x+.05, RH+.035), (x+.05, RH-.01)], ALU, 80, at=HC); bolts([HC+V((x, (RH+.037)*math.cos(t), (RH+.037)*math.sin(t))) for t in np.linspace(0, 6.283, 24, endpoint=False)], X_, .018)
lathe("water_jacket", [(-9.32, RH), (-9.32, RH+.13), (-9.26, RH+.16), (-7.94, RH+.16), (-7.88, RH+.13), (-7.88, RH)], GREY, 80, at=HC); [lathe("jacket_band", [(x-.04, RH+.15), (x-.04, RH+.18), (x+.04, RH+.18), (x+.04, RH+.15)], ALU, 80, at=HC) for x in (-9.0, -8.6, -8.2)]
for x in (-11.65, -10.2, -7.32):  # ports: a bunk, the galley table, the washroom
    for s in (-1, 1): t = .30; n = V((0, s*math.cos(t), math.sin(t))); p = HC+V((x, 0, 0))+n*(RH-.02); lathe("port_frame", [(-.03, .34), (.05, .34), (.07, .31), (.07, .24), (.035, .22), (.02, .22)], GREY, 40, n, p); lathe("port_glass", [(.028, .225), (.034, .12), (.036, 0)], LENS, 32, n, p); bolts([p+n*.072+Matrix.Rotation(a, 3, n)@(X_*.275) for a in np.linspace(0, 6.283, 10, endpoint=False)], n, .015)
for s in (-1, 1): rail((-11.9, s*1.25, 1.60), (-7.0, s*1.25, 1.60), (0, s*.62, .78)) if False else [rail((x0, s*1.02, HZ+1.245), (x1, s*1.02, HZ+1.245), (0, s*.63, .78)) for x0, x1 in ((-10.9, -9.5), (-7.75, -6.85))]
at = V((-10.2, 0, HZ+RH-.02)); lathe("hatch", [(0, 0), (.09, .32), (.11, .44), (.10, .52), (.03, .56), (0, .62), (-.10, .62)], WHITE, 64, Z_, at)
for x in (-11.0, -9.9): box("locker", (x, 0, HZ-RH-.20), (.95, 1.5, .52), GREY, .03); [box("locker_strap", (x+d, 0, HZ-RH-.20), (.07, 1.53, .55), ALU, .008) for d in (-.25, .25)]  # spares and food she does not need warm
name("TERN", -10.2, .02, .46, INK, .36)
# the knocker: a coil gun that throws one steel slug. It rings the rock, the ear listens
for x in (-8.9, -7.2): box("knock_bracket", (x, 0, HZ-RH-.18), (.22, .42, .50), STEEL, .02)
lathe("knocker", [(-1.9, .0), (-1.9, .13), (-1.85, .16), (-.5, .16), (-.45, .24), (1.55, .24), (1.6, .20), (1.6, 0)], WHITE, 32, at=V((-8.0, 0, HZ-RH-.60))); [lathe("knock_coil", [(x-.06, .23), (x-.06, .30), (x+.06, .30), (x+.06, .23)], CABLE, 32, at=V((-8.0, 0, HZ-RH-.60))) for x in (-.2, .1, .4, .7, 1.0, 1.3)]; lathe("knock_muzzle", [(-1.92, .10), (-1.92, .19), (-1.72, .19), (-1.72, .155)], RED, 32, at=V((-8.0, 0, HZ-RH-.60))); hose("knock_feed", [(-6.42, 0, HZ-RH-.58), (-6.15, 0, HZ-RH-.55), (-5.7, .05, -1.35), (-5.3, .05, -.92)], .05, CABLE)
# ---------------------------------------------------------------- spine: four long tubes round four tanks. The tanks are braced in, so they stiffen the frame instead of hanging off it
S, ZC = 1.5, .40; TR = 1.75; XN = [-6.0, -2.7, 1.1, 4.9, 8.7, 12.5]; cor = [(-S, ZC-S), (-S, ZC+S), (S, ZC+S), (S, ZC-S)]; TX = [(a+b)/2 for a, b in zip(XN[1:], XN[2:])]
for y, z in cor: rod("longeron", (-6.15, y, z), (12.75, y, z), .10, WHITE)
for x in XN:
    for a, b in zip(cor, cor[1:]+cor[:1]): rod("batten", (x, *a), (x, *b), .065, WHITE, seg=14)
    rod("cross", (x, *cor[0]), (x, *cor[2]), .045, WHITE, seg=12) if x > -6 else None
    for y, z in cor: box("node", (x, y, z), (.32, .28, .28), ALU, .03); bolts([V((x+d, y+math.copysign(.141, y), z+e)) for d in (-.10, .10) for e in (-.09, .09)], V((0, math.copysign(1, y), 0)), .02)
for a, b in zip(cor, cor[1:]+cor[:1]): rod("diagonal", (-6.0, *a), (-2.7, *b), .055, WHITE, seg=14)
for y, z in cor: strut((-6.0, y, z), (-6.62, y*.90, ZC+(z-ZC)*.90), .08, WHITE, None, None); box("quarter_foot", (-6.72, y*.86, ZC+(z-ZC)*.86), (.42, .46, .46), STEEL, .03)
# service bay between the quarters and the tanks: reactor control, batteries, sounding computer, each on its own rails
for x, y, sz, m in ((-5.2, -.35, (1.0, 1.7, 1.1), WHITE), (-3.7, .30, (1.1, 1.6, 1.3), GREY)):
    f = ZC-S+.08; c = V((x, y, f+.06+sz[2]/2)); [beam("bay_rail", (x+d, -S, f), (x+d, S, f), .10, .14, ALU, .01) for d in (-.32, .32)]; box("equipment", c, sz, m, .03); [box("lash", (x+d, y, c.z), (.07, sz[1]+.03, sz[2]+.03), ALU, .008) for d in (-.32, .32)]; [box("cooling_fin", (x-.2+i*.1, y, c.z+sz[2]/2+.06), (.03, sz[1]*.8, .14), ALU, .004) for i in range(5)]
for s in (-1, 1):  # service lines run outside the tubes, clear of the tanks
    for i in range(3): y = s*(1.62+.13*i-.14); z = ZC-S-.20; hose("line", [(-5.6, s*1.1, ZC-S+.12), (-5.2, y, z+.05), (-4.4, y, z), (0, y, z), (6, y, z), (11.6, y, z), (12.4, s*1.2, z+.15), (12.95, s*1.0, z+.5)], (.05, .05, .03)[i], (ALU, ALU, CABLE)[i])
    for x in XN[1:]+TX: box("line_clip", (x, s*1.61, ZC-S-.17), (.09, .46, .20), STEEL, .01)
    for x0, x1 in ((-5.8, -2.9), (-2.4, 1.0), (1.3, 4.8), (5.1, 8.5), (8.9, 12.2)): rail((x0, s*(S+.07), ZC+S+.05), (x1, s*(S+.07), ZC+S+.05), (0, s, .7))
def foil(c, seed):
    """Crumpled insulation. The mesh keeps the Heron's 1.22 m radius and the object is scaled, because the game export wraps every foil in a 1.235 m sphere."""
    k = TR/1.22; bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=7, radius=1); d = np.array([v.co for v in bm.verts], np.float32); p = d*TR
    w = p+nz.fbm(p, 2, 3, .5, seed)[:, None]*.12; d1, d2, i = nz.cells(w, 2.9, seed); h = (np.abs(nz.fbm(w, 2.5, 4, .55, seed+3)))*-.032+(i-.5)*.017*np.clip((d2-d1)*3, 0, 1)-.013*np.exp(-((d2-d1)/.05)**2); h = h*(1-np.exp(-(d[:, 0]/.03)**2)*.8); p = (p+d*h[:, None])/k
    for v, q in zip(bm.verts, p): v.co = q
    o = add("tank_mli", bm, FOIL, 0, True); o.location = c; o.scale = (k,)*3
for i, x in enumerate(TX):
    c = V((x, 0, ZC)); foil(c, 31+i); lathe("tank_strap", [(-.09, TR-.03), (-.09, TR+.05), (.09, TR+.05), (.09, TR-.03)], ALU, 96, X_, c)
    for y, z in cor:  # each tank hangs from its hoop on eight short tubes to the frame
        n = V((0, y, z-ZC)).normalized(); b = c+n*(TR+.03); lathe("tank_boss", [(-.02, .20), (.07, .20), (.12, .13), (.22, .12), (.22, 0)], STEEL, 28, n, b)
        for xn in (XN[i+1], XN[i+2]): e = V((xn, y, z)); q = (e-b-n*.13).normalized(); rod("tank_strut", b+n*.13, e, .055, WHITE, seg=14); rod("strut_sleeve", b+n*.13, b+n*.13+q*.28, .075, STEEL, seg=14)
    hose("feed", [c+V((0, .15, -TR+.02)), c+V((0, .35, -TR-.16)), c+V((0, .9, -TR-.05)), (x, 1.36, ZC-S-.20)], .05, ALU); lathe("sump", [(-.12, 0), (-.12, .17), (.08, .24)], ALU, 28, Z_, c+V((0, .10, -TR)))
# ---------------------------------------------------------------- hold: one small basket. She is not bought for this
BX0, BX1, BY, BT, BB = 1.1, 6.8, 1.75, -2.05, -3.75; FR = np.linspace(BX0, BX1, 4)
for j, x in enumerate(FR):
    beam("basket_floor", (x, -BY-.05, BB), (x, BY+.05, BB), .16, .18, WHITE, .015)
    for s in (-1, 1): beam("basket_post", (x, s*BY, BB), (x, s*BY, BT), .14, .14, RED if j in (0, 3) else WHITE, .015); xn = min(XN+TX, key=lambda q: abs(q-x)); strut((x, s*BY, BT), (xn if xn in XN else x, s*S, ZC-S), .055, WHITE); box("hanger_clip", (xn if xn in XN else x, s*S, ZC-S), (.26, .26, .26), STEEL, .015)
for s in (-1, 1):
    for z, r in ((BT, .065), ((BB+BT)/2, .04), (BB+.12, .055)): rod("basket_rail", (BX0-.1, s*BY, z), (BX1+.1, s*BY, z), r, ALU)
    for a, b in zip(FR, FR[1:]): grid("basket_side", [(a, s*BY, BB+.1), (b, s*BY, BB+.1), (b, s*BY, BT), (a, s*BY, BT)], .30, .024, STEEL)
    rod("basket_brace", (FR[1], s*BY, BT), (XN[3], s*S, ZC-S), .04, WHITE)
for a, b in zip(FR, FR[1:]): grid("basket_net", [(a, -BY, BB+.1), (b, -BY, BB+.1), (b, BY, BB+.1), (a, BY, BB+.1)], .30, .024, STEEL)
for x in (BX0, BX1): grid("basket_end", [(x, -BY, BB+.1), (x, BY, BB+.1), (x, BY, BT-(.6 if x == BX0 else 0)), (x, -BY, BT-(.6 if x == BX0 else 0))], .30, .024, STEEL); z = BT-(.6 if x == BX0 else 0); rod("end_rail", (x, -BY, z), (x, BY, z), .055, ALU)
# ---------------------------------------------------------------- wings: long narrow radiators with a wrist in them. A big reactor load for a small hull, so they reach out where the ship does not warm them
def leaf(q, m0, side, tip=False):
    """Radiator leaf on any flat four-cornered outline: q goes root front, root back, tip back, tip front. side: +1 when the cross product points up."""
    q = [V(p) for p in q]; n = (q[1]-q[0]).cross(q[3]-q[0]).normalized()*side; bm = bmesh.new(); A_ = [bm.verts.new(p+n*.03) for p in q]; B_ = [bm.verts.new(p-n*.03) for p in q]; bm.faces.new(A_); bm.faces.new(B_[::-1]); [bm.faces.new((A_[i], B_[i], B_[(i+1) % 4], A_[(i+1) % 4])) for i in range(4)]; add("rad_core", bm, RAD, .004)
    for i in range(5): u = (i+.5)/5; girder("rad_fin", q[0].lerp(q[1], u), q[3].lerp(q[2], u), (.20, .11), (.16, .11), RAD, (q[1]-q[0]), .008)
    for a, b in ((0, 3), (1, 2)): girder("rad_edge", q[a], q[b], (.09, .17), (.09, .15), ALU, q[1]-q[0], .015)
    for a, b in ((0, 1), (3, 2)): d = (q[b]-q[a]).normalized(); rod("rad_header", q[a]-d*.07, q[b]+d*.07, .085, ALU, seg=20)
    f = lambda v: (q[0].lerp(q[3], v), q[1].lerp(q[2], v)); a, b = f(.5); girder("rad_spar", a, b, (.14, .18), (.14, .18), ALU, q[3]-q[0], .015)
    for v in np.linspace(0, 1, 9)[1:-1]:  # the leaf is made of eight sheets: a joint strip over each gap, screwed down, and a tube that crosses under it
        if abs(v-.5) < .03: continue
        a, b = f(float(v)); d = (b-a).normalized(); [girder("rad_joint", a+n*e*.061, b+n*e*.061, (.075, .012), (.075, .012), ALU, q[3]-q[0], .003) for e in (-1, 1)]; k = max(4, round((b-a).length/.34)); bolts([a.lerp(b, (i+.5)/k)+n*.068 for i in range(k)], n, .011); bolts([a.lerp(b, (i+.5)/k)-n*.068 for i in range(k)], -n, .011)
    for u, v in ((.20, .19), (.80, .81)): a, b = f(v); p = a.lerp(b, u); up = (q[1]-q[0]).normalized(); [label("HOT SURFACE", p+n*e*.031, n*e, up, .052, WHITE, "CENTER", .003) for e in (-1, 1)]
    a, b = f(.69); p = a.lerp(b, .4); g = (q[1]-q[0]).normalized(); y_ = n.cross(g); R_ = tuple(Matrix((g, y_, n)).transposed().to_euler()); box("rad_patch", p+n*.036, (.27, .44, .010), ALU, .003, R_); bolts([p+n*.042+g*i*.11+y_*j*.19 for i in (-1, 1) for j in (-1, 0, 1)], n, .010)  # a stone went through here once
    if tip: d = (q[3]-q[0]).normalized(); girder("wing_tip", q[3]+d*.14-(q[2]-q[3])*.03, q[2]+d*.14+(q[2]-q[3])*.03, (.26, .20), (.26, .20), BLACK, d, .03)
for s in (-1, 1):
    r0, r1 = V((-1.9, s*1.95, 2.35)), V((.9, s*1.95, 2.35)); w0, w1 = V((-.7, s*4.75, 4.45)), V((1.75, s*4.75, 4.45)); t0, t1 = V((3.0, s*10.0, 5.0)), V((4.25, s*10.0, 5.0)); leaf([r0, r1, w1, w0], RAD, s); o = V((0, s*.24, .03)); leaf([w0+o, w1+o, t1, t0], RAD, s, True)
    for x in (-1.45, .45): p = V((x, s*1.95, 2.35)); rod("rad_hinge", p-X_*.2, p+X_*.2, .13, STEEL, seg=24); strut(p, (x, s*S, ZC+S), .07, WHITE)
    for f in (.2, .8): p = w0.lerp(w1, f)+o*.5; rod("rad_wrist", p-X_*.22, p+X_*.22, .16, STEEL, seg=24)
    e = w0.lerp(w1, .5); box("rad_clevis", e+V((0, s*.0, -.16)), (.30, .30, .22), STEEL, .02); strut(e-Z_*.2, (1.1, s*S, ZC-S), .07, WHITE); q = (w0+o).lerp(t0, .5).lerp((w1+o).lerp(t1, .5), .5); box("rad_clevis", q-Z_*.17, (.26, .26, .18), STEEL, .02); strut(q-Z_*.2, e-Z_*.24, .045, WHITE) if False else strut(q-Z_*.2, (1.1, s*S, ZC+S), .055, WHITE)
    for f in (.12, .88): p = w0.lerp(w1, f); hose("coolant", [p+V((0, -s*.12, .02)), p+V((0, s*.02, .30)), p+o+V((0, s*.12, .05))], .04, CABLE); p = r0.lerp(r1, f); hose("coolant", [p, p+V((0, -s*.25, .15)), p+V((0, -s*.5, -.1)), V((p.x, s*(S-.05), ZC+S+.05))], .04, CABLE)
# ---------------------------------------------------------------- engines: two, so one can bring her home. Long bells waste nothing on a long leg
E0, rE = 12.9, 1.95; C = V((0, 0, ZC)); K = 1.12
lathe("aft_drum", [(E0, 0), (E0, rE-.25), (E0+.1, rE), (E0+.62, rE), (E0+.63, rE-.02), (E0+.65, rE), (E0+1.25, rE), (E0+1.26, rE-.02), (E0+1.28, rE), (E0+1.65, rE), (E0+1.8, rE-.16), (E0+1.8, 0)], WHITE, 112, at=C); lathe("aft_band", [(E0+.65, rE), (E0+.65, rE+.01), (E0+1.25, rE+.01), (E0+1.25, rE)], BLACK, 112, at=C)
for x in (.2, .52, 1.36, 1.56): bolts([C+V((E0+x, (rE+.005)*math.cos(t), (rE+.005)*math.sin(t))) for t in np.linspace(0, 6.283, 30, endpoint=False)], X_, .019)
for y, z in cor: strut((XN[-1], y, z), (E0+.06, y*.80, ZC+(z-ZC)*.80), .11, WHITE, None, -X_, .42)
for y in (-.98, .98):
    at = V((E0+1.8, y, ZC)); rr = lambda *p: [((x-6.6)*K if x < 7.75 else 1.15*K+(x-7.74)*1.72*K, r*K) for x, r in p]; g = lambda t: .16+.72*math.sin(t*math.pi/2)**.80*(1-.10*t)
    lathe("thrust_cone", rr((6.6, .66), (6.66, .66), (6.85, .46), (7.02, .40), (7.02, .28)), STEEL, 56, at=at); lathe("chamber", rr((7.0, 0), (7.0, .26), (7.08, .30), (7.4, .30), (7.54, .24), (7.66, .165), (7.74, .16)), NOZ, 48, at=at)
    bell = lambda e: [(7.74+1.2*t+1e-6, g(t)+e) for t in np.linspace(0, 1, 20)]; bx = lambda x: 1.15*K+(x-7.74)*1.72*K; bp = [(bx(x), r*K) for x, r in bell(0)+bell(-.022)[::-1]]; lathe("bell", bp, NOZ, 80, at=at)
    for t in (.10, .28, .48, .70, .985): x = bx(7.74+1.2*t); lathe("bell_hoop", [(x-.025, g(t)*K-.01), (x-.025, g(t)*K+.03), (x+.025, g(t)*K+.03), (x+.025, g(t)*K-.01)], NOZ, 72, at=at)
    for t in np.linspace(.4, 6.683, 4, endpoint=False): c, s = math.cos(t)*K, math.sin(t)*K; rod("gimbal_actuator", at+V((.05, .58*c, .58*s)), at+V((.6, .47*c, .47*s)), .055, STEEL, seg=14); rod("actuator_rod", at+V((.55, .48*c, .48*s)), at+V((.90, .29*c, .29*s)), .032, ALU, seg=12); a_ = t+.75; c, s = math.cos(a_)*K, math.sin(a_)*K; hose("prop_line", [at+V((.02, .56*c, .56*s)), at+V((.35, .68*c, .68*s)), at+V((.65, .5*c, .5*s)), at+V((.88, .27*c, .27*s))], .042, ALU)
# the forked tail: attitude jets on two long arms. A small push out there turns her as fast as the Wren
for s in (-1, 1):
    a, b = V((E0+.95, s*1.62, ZC+.98)), V((17.0, s*4.9, 2.9)); d = (b-a).normalized(); n = V((0, a.y, a.z-ZC)).normalized(); box("tail_root", a, (.55, .42, .42), STEEL, .03); girder("tail_boom", a, b, (.30, .34), (.15, .17), WHITE, d.cross(Z_), .02); girder("tail_band", a.lerp(b, .80), a.lerp(b, .90), (.197, .222), (.178, .202), RED, d.cross(Z_), .012)
    m = a.lerp(b, .46); box("boom_clip", m, (.34, .28, .28), STEEL, .02); strut(m, (E0+1.45, s*1.90, ZC-.35), .05, WHITE, None, V((0, s, -.2)), .26); hose("jet_line", [a.lerp(b, .05)+Z_*.17, a.lerp(b, .3)+Z_*.20, a.lerp(b, .6)+Z_*.17, a.lerp(b, .97)+Z_*.10], .032, CABLE); [box("line_clip", a.lerp(b, t)+Z_*.13, (.12, .14, .14), STEEL, .01) for t in (.22, .62, .82)]
    rcs(b-d*.10, V((.25, s*.9, .35))); box("tail_end", b-d*.05, (.28, .24, .24), GREY, .02)
for s in (-1, 1): n = V((0, s*math.cos(-.72), math.sin(-.72))); rcs(HC+X_*-7.32+n*(RH-.01), n); n = V((0, s*math.cos(.95), math.sin(.95))); rcs(HC+X_*-11.3+n*(RH-.01), n)
# ---------------------------------------------------------------- legs: long, thin, four. They fold a ram length when she sits down
for x, fx in ((-2.7, -4.6), (8.7, 10.4)):
    for s in (-1, 1): a, foot = V((x, s*S, ZC-S)), V((fx, s*4.3, GROUND)); top = foot+Z_*.36; strut(a, top, .085, WHITE); rod("leg_ram", a, a.lerp(top, .48), .125, GREY, seg=24); rod("leg_gland", a.lerp(top, .455), a.lerp(top, .495), .15, STEEL, seg=24); xb = x+(3.8 if fx > 0 else 3.8)*(-1 if fx > 0 else 1); strut((xb, s*S, ZC-S), a.lerp(top, .475), .05, WHITE); lathe("leg_foot", [(0, 0), (0, .46), (.05, .54), (.11, .52), (.17, .28), (.26, .17), (.38, .15), (.38, 0)], WORN, 40, Z_, foot); lathe("foot_band", [(.05, .541), (.05, .55), (.10, .535), (.10, .51), (.05, .52)], RED, 40, Z_, foot)
# ---------------------------------------------------------------- comms: she is a long way out, so a dish of her own at the stern and whips beside it, where they cannot shade the ear
m0 = V((8.7, 0, ZC+S)); m1 = m0+Z_*1.7; box("mast_foot", m0+Z_*.04, (.34, .34, .22), STEEL, .02); rod("mast", m0, m1, .06, WHITE); [strut(m0+Z_*1.05, (8.7, y, ZC+S), .035, WHITE) for y in (-1.3, 1.3)]; dn = V((-.55, .30, .80)).normalized(); box("dish_gimbal", m1, (.24, .24, .28), GREY, .02); lathe("dish", [(0, .04), (.05, .24), (.14, .48), (.27, .70), (.28, .70), (.155, .47), (.06, .23), (.02, 0)], WHITE, 64, dn, m1+dn*.11); u = dn.orthogonal().normalized(); [rod("feed_leg", m1+dn*.28+Matrix.Rotation(t, 3, dn)@u*.54, m1+dn*.72+Matrix.Rotation(t, 3, dn)@u*.05, .014, ALU, seg=8) for t in (0, 2.09, 4.19)]; rod("feed_horn", m1+dn*.66, m1+dn*.80, .07, GREY)
for i in range(2): p = V((12.5, -.45+.9*i, ZC+S)); box("whip_foot", p+Z_*.05, (.18, .16, .16), STEEL, .01); rod("whip", p, p+V((.35, 0, 2.0+.5*i)), .018, STEEL, seg=8)
box("star_tracker", (-11.75, 0, HZ+RH+.08), (.36, .26, .26), WHITE, .02); rod("tracker_baffle", (-11.75, 0, HZ+RH+.18), (-11.62, 0, HZ+RH+.55), .085, DARK, .11)
# the ear's mast: leans forward from the frame so the mirror can nod without touching it
PV = V((-5.35, 0, 6.15)); MB = V((-3.35, 0, ZC+S))
box("mast_table", (-4.35, 0, ZC+S+.10), (3.5, .50, .24), WHITE, .03); [beam("table_beam", (x, -S, ZC+S+.03), (x, S, ZC+S+.03), .22, .24, WHITE, .02) for x in (-5.95, -4.3, -2.75)]; girder("ear_mast", MB+Z_*.1, PV-(PV-MB).normalized()*.58, (.52, .62), (.20, .22), WHITE, Y_, .04); box("mast_shoe", MB+V((.02, 0, .30)), (.95, .78, .36), STEEL, .03); bolts([MB+V((.02+a, b, .485)) for a in (-.40, .40) for b in (-.32, .32)], Z_, .035)
dm = (PV-MB).normalized(); mm = MB.lerp(PV, .50); box("mast_clip", mm, (.52, .50, .40), STEEL, .02)
for s in (-1, 1): strut(mm, (-2.7, s*S, ZC+S), .075, WHITE); strut(mm, (-4.3, s*S, ZC+S), .06, WHITE)
bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=20, radius=.62); o = add("ear_ball", bm, STEEL, 0, True); o.location = PV; lathe("ball_collar", [(-.86, .15), (-.86, .22), (-.72, .23), (-.60, .19), (-.58, .14)], GREY, 40, dm, PV)
hose("mast_cable", [MB+V((-.30, .30, .4)), MB.lerp(PV, .3)+V((-.12, .33, 0)), MB.lerp(PV, .6)+V((-.10, .32, 0)), PV-dm*1.15+V((0, .20, 0)), PV-dm*.90+V((0, .13, 0))], .035, CABLE); [box("cable_clip", MB.lerp(PV, t)+V((0, .29, 0)), (.16, .14, .10), STEEL, .01) for t in (.3, .5)]
mark("body")
# ---------------------------------------------------------------- the ear: a light mirror 6.4 m across. Four beams from its rim light four spots on the rock. After the knock, the mirror sees how each spot trembles
VX, FO, RD = PV.x-.98, 2.7, 3.2; dep = lambda r: r*r/4/FO; pt = lambda r, t, b=0: V((VX-dep(r)+b, r*math.cos(t), PV.z+r*math.sin(t)))
MIR = ALU; rs = np.linspace(.42, RD, 7)
for j in range(12):  # twelve petals, each trimmed on its own screws
    t0, t1 = (j+.018)*math.pi/6, (j+.982)*math.pi/6; ts = np.linspace(t0, t1, 5); bm = bmesh.new(); G = [[[bm.verts.new(pt(r, t+(0 if 1 else 0), b)) for t in ts] for r in rs] for b in (0, .035)]
    for g, fl in ((G[0], 0), (G[1], 1)):
        for a in range(6):
            for b in range(4): f = (g[a][b], g[a][b+1], g[a+1][b+1], g[a+1][b]); bm.faces.new(f if fl else f[::-1])
    edge = [(a, 0) for a in range(7)]+[(6, b) for b in range(1, 5)]+[(a, 4) for a in range(5, -1, -1)]+[(0, b) for b in range(3, 0, -1)]
    for e, h in zip(edge, edge[1:]+edge[:1]): bm.faces.new((G[0][e[0]][e[1]], G[0][h[0]][h[1]], G[1][h[0]][h[1]], G[1][e[0]][e[1]]))
    o = add("ear_petal", bm, MIR, 0, True); o.data.set_sharp_from_angle(angle=math.radians(35))
    t = j*math.pi/6; tn = V((0, -math.sin(t), math.cos(t))); rr_ = np.linspace(.50, RD+.02, 6); bm = bmesh.new(); prev = None  # a rib behind every seam
    for r in rr_:
        h = .50*(1-r/RD)+.13; cur = [bm.verts.new(pt(r, t, b)+tn*w) for b, w in ((.03, -.04), (.03, .04), (.03+h, .04), (.03+h, -.04))]
        if prev: [bm.faces.new((prev[i], prev[(i+1) % 4], cur[(i+1) % 4], cur[i])) for i in range(4)]
        else: bm.faces.new(cur)
        prev = cur
    bm.faces.new(prev[::-1]); add("ear_rib", bm, WHITE, .008)
for r, w in ((1.35, .05), (2.3, .045)): b = .10; lathe("ear_ring", [(-dep(r)+.05, r-w), (-dep(r)+.05, r+w), (-dep(r)+.05+.12, r+w), (-dep(r)+.05+.12, r-w), (-dep(r)+.05, r-w)], WHITE, 72, at=V((VX, 0, PV.z)))
lathe("ear_rim", [(-dep(RD)-.06, RD), (-dep(RD)-.06, RD+.09), (-dep(RD)+.12, RD+.09), (-dep(RD)+.12, RD), (-dep(RD)-.06, RD)], BLACK, 96, at=V((VX, 0, PV.z)))
lathe("ear_hub", [(.02, 0), (.02, .56), (.10, .62), (.42, .62), (.46, .64), (.70, .68), (.78, .67), (.78, .60), (.62, .52), (.46, .36), (.37, 0)], GREY, 64, at=V((VX, 0, PV.z))); bolts([V((VX+.46, .585*math.cos(t), PV.z+.585*math.sin(t))) for t in np.linspace(0, 6.283, 12, endpoint=False)], X_, .02)
lathe("ear_receiver", [(.05, .30), (-.55, .30), (-.62, .26), (-.62, .21), (-.52, .20)], WHITE, 48, at=V((VX, 0, PV.z))); lathe("ear_eye", [(-.53, .205), (-.56, .12), (-.57, 0)], LENS, 40, at=V((VX, 0, PV.z))); lathe("ear_collar", [(-.02, .30), (-.10, .44), (-.02, .46), (.06, .46)], STEEL, 48, at=V((VX, 0, PV.z)))
FX = VX-2.35; lathe("ear_secondary", [(-.22, 0), (-.22, .20), (-.16, .27), (.06, .30), (.10, .27), (.04, 0)], WHITE, 40, at=V((FX, 0, PV.z)))
for j in range(4):
    t = math.pi/4+j*math.pi/2; tt = round(t/(math.pi/6)-.5)*math.pi/6 if False else t; a = pt(2.3, t, -.02); b = V((FX-.04, .24*math.cos(t), PV.z+.24*math.sin(t))); rod("ear_leg", a, b, .032, WHITE, seg=12); n = V((-1, -math.cos(t)*.42, -math.sin(t)*.42)).normalized(); beam("leg_shoe", a+n*-.05, a+n*.05, .20, .20, STEEL, .015, V((0, -math.sin(t), math.cos(t))))
    e = V((0, math.cos(t), math.sin(t))); c = V((VX-dep(RD), 0, PV.z))+e*(RD+.30); beam("beam_mount", c-e*.30, c-e*.05, .16, .22, STEEL, .015, X_); beam("beam_box", c+X_*.28, c-X_*.30, .34, .34, WHITE, .03, e); lathe("beam_tube", [(0, .13), (.30, .13), (.30, .10), (.08, .10)], RED, 32, -X_, c-X_*.28); lathe("beam_lens", [(.10, .102), (.13, .06), (.135, 0)], LENS, 28, -X_, c-X_*.28)
    t2 = t+math.pi/12; hose("ear_cable", [c+X_*.27, c+X_*.42-e*.2, pt(2.9, t, .22), pt(2.0, t, .30), pt(1.3, t, .36), V((VX+.25, .60*math.cos(t), PV.z+.60*math.sin(t)))], .026, CABLE); [box("cable_clip", pt(r, t, h), (.14, .10, .10), STEEL, .01) for r, h in ((2.3, .20), (1.35, .30))]
mark("ear", PV)
# ---------------------------------------------------------------- arms: thin and long, one cutter, one gripper, the same ten parts as her sisters
def arm(s, head):
    sh, el, wr = V((-11.35, s*2.42, -1.05)), V((-13.55, s*2.70, -3.10)), V((-17.55, s*2.33, -3.07)); ax = V((0, 1, 0)); n0 = V((0, s*.80, -.60)); foot = HC+X_*sh.x+n0*RH; beam("arm_plate", foot-n0*.03, foot+n0*.10, 1.3, 1.0, STEEL, .03, X_); [bolts([foot+n0*.105+X_*a+n0.cross(X_)*b for a in (-.42, 0, .42) for b in (-.56, .56)], n0, .032)]
    girder("shoulder_post", foot+n0*.05, V((sh.x, sh.y-s*.02, sh.z+.06)), (.60, .78), (.44, .52), GREY, X_, .03); joint(sh, ax, .30, .64); mark(f"arm_{head}_base", sh)
    d = (el-sh).normalized(); n = ax.cross(d); n = n if n.z > 0 else -n; L = (el-sh).length; P = lambda t, a=0, b=0: sh+d*t+n*a+ax*b; girder("upper_arm", P(.12), P(L-.42), (.36, .46), (.30, .38), WHITE, ax, .03); girder("arm_band", P(.62), P(1.0), (.36, .452), (.352, .44), RED, ax, .02)
    for e in (-1, 1): girder("fork_cheek", P(L-.75, 0, e*.215), P(L, 0, e*.215), (.08, .34), (.08, .46), GREY, ax, .012); rod("fork_eye", P(L, 0, e*.175), P(L, 0, e*.255), .27, GREY, seg=32); rod("fork_pin", P(L, 0, e*.22), P(L, 0, e*.30), .13, STEEL, seg=20)
    ram(P(.42, .32), P(L-.55, .30), .055, .55, ax); [beam("ram_lug", P(t, .16), P(t, .33), .10, .14, STEEL, .01, ax) for t in (.42, L-.55)]; hose("arm_line", [P(.05, -.20, .1), P(.5, -.27, .1), P(1.3, -.25, .1), P(L-.5, -.24, .1), P(L-.12, -.2, .08)], .028, CABLE); [beam("line_strap", P(t, -.24, .02), P(t, -.24, .18), .06, .10, ALU, .008, d) for t in (.8, 1.7)]; mark(f"arm_{head}_upper", sh)
    joint(el, ax, .25, .33); d = (wr-el).normalized(); n = ax.cross(d); n = n if n.z > 0 else -n; L = (wr-el).length; Q = lambda t, a=0, b=0: el+d*t+n*a+ax*b; girder("forearm", Q(.10), Q(2.55), (.28, .36), (.26, .32), WHITE, ax, .03); girder("forearm_sleeve", Q(2.40), Q(2.65), (.33, .39), (.33, .39), STEEL, ax, .02); girder("forearm_tip", Q(2.5), Q(L-.36), (.20, .25), (.18, .22), BLACK, ax, .02)
    for e in (-1, 1): girder("wrist_cheek", Q(L-.60, 0, e*.135), Q(L, 0, e*.135), (.06, .22), (.06, .32), GREY, ax, .01); rod("wrist_eye", Q(L, 0, e*.105), Q(L, 0, e*.165), .19, GREY, seg=28)
    girder("fore_band", Q(1.45), Q(1.75), (.276, .352), (.273, .346), RED, ax, .02); ram(Q(.55, .30), Q(L-.62, .22), .048, .55, ax); beam("ram_lug", Q(.55, .15), Q(.55, .31), .10, .12, STEEL, .01, ax); beam("ram_lug", Q(L-.62, .08), Q(L-.62, .23), .09, .10, STEEL, .01, ax)
    for j, b in enumerate((-.07, .07)): hose("arm_line", [Q(.05, -.18, b), Q(.5, -.23, b), Q(1.5, -.21, b), Q(2.45, -.24, b), Q(2.8, -.22, b), Q(3.2, -.18, b), Q(L-.1, -.15, b)], .025+.006*j, CABLE)
    [beam("line_strap", Q(t, -.19-.02*(t < 1), -.15), Q(t, -.19-.02*(t < 1), .15), .06, .10, ALU, .008, d) for t in (.85, 1.95)]; beam("line_strap", Q(3.15, -.175, -.12), Q(3.15, -.175, .12), .06, .10, ALU, .008, d); mark(f"arm_{head}_fore", el)
    joint(wr, ax, .16, .20); a = HER.index("    a = V((-1, 0, -.06)).normalized(); p = wr+a*.2"); exec("\n".join(q[4:] for q in HER[a:HER.index('    mark(f"arm_{head}_head", wr)')].split("\n")), dict(globals(), wr=wr, head=head)); beam("head_neck", wr, wr+V((-.24, 0, -.014)), .19, .30, STEEL, .02); rod("head_flange", wr+V((-.17, 0, -.010)), wr+V((-.23, 0, -.014)), .24, STEEL, seg=32); mark(f"arm_{head}_head", wr)
arm(-1, "cutter"); arm(1, "grip")
tail = AUK[AUK.index("bpy.context.view_layer.update(); say(\"parts\""):].replace("AUK_POSE", "TERN_POSE").replace("auk.blend", "tern.blend").replace("auk_{v}", "tern_{v}"); a = tail.index('{"hero"'); b = tail.index("\n", a)
tail = tail[:a]+'{"hero": ((-39, -33, 8), (-2.6, 0, .6), 48, (.66, .62, -.40)), "aft": ((37, -30, 12), (1.2, 0, .4), 46, (-.45, .75, -.42)), "nose": ((-31, -13, 3.2), (-12.6, -.2, 1.0), 48, (.62, .66, -.36)), "arm": ((-22.5, -8.5, .2), (-15.6, -1.6, -2.3), 46, (.62, .72, -.30)), "ear": ((-16.5, -11.5, 7.6), (-5.9, -.2, 5.4), 36, (.80, .50, -.34)), "chase": ((36, -12, 13), (-6, -1, 0), 40, (-.2, .8, -.5))}'+tail[b:]; exec(tail)
