"""Model the Heron, 30 m two-armed hauler from the same yard as the Wren, nose towards -X. Every part has a job, noted where it is made.
blender -b --factory-startup -P art/blender/heron.py -- [samples] [out] [view]"""
import pathlib, sys
BOAT = "heron"; SRC = (pathlib.Path(__file__).resolve().parent/"wren.py").read_text(); exec(SRC[:SRC.index("# ---------------------------------------------------------------- crew cabin")].replace('"wren.png"', '"heron.png"')); win = SRC[SRC.index("def window(q, k):"):SRC.index("k = 0\nfor s, (a, b) in enumerate")]; exec(win); exec(SRC[SRC.index("def rail(a, b, n):"):SRC.index("rail((-5.5")])
rng = np.random.default_rng(23); SLATE = mat("paint_slate", (.055, .085, .115), .5, tex="paint", wear=.9, dirt=.5, bump=.0006); BLOCK = mat("paint_dark", (.06, .062, .066), .6, tex="paint", wear=.7, dirt=.4)
_p = panel
def shell(name, q, m, about, **k):  # panel() works out which way is outside from the Wren's middle: move the piece there, build it, move it back
    d = V((-6.4, 0, 0))-V(about); had = set(sc.objects); _p(name, [V(p)+d for p in q], m, **k)
    for o in sc.objects:
        if o not in had: o.matrix_world = Matrix.Translation(-d)@o.matrix_world
# ---------------------------------------------------------------- bridge: two crew side by side, high and forward, looking down both arms
C0 = V((-11.0, 0, 2.2))
def ring(x, w, lo, hi, cl, ct): return [V((x, y, z)) for y, z in ((-w, lo+cl), (-w, hi-ct), (-w+ct*1.05, hi), (w-ct*1.05, hi), (w, hi-ct), (w, lo+cl), (w-cl, lo), (-w+cl, lo))]
SEC = [ring(-13.7, 1.25, 1.05, 1.95, .30, .28), ring(-12.3, 2.15, .75, 3.35, .55, .85), ring(-9.8, 2.25, .75, 3.6, .55, .80), ring(-7.7, 1.55, 1.0, 3.1, .45, .55)]
bm = bmesh.new(); R = [[bm.verts.new((p.x, p.y*.97, C0.z+(p.z-C0.z)*.97)) for p in s] for s in SEC]
for j, (a, b) in enumerate(zip(R, R[1:])):
    for i in range(8):
        if (j == 0 and i in (0, 1, 2, 3, 4)) or (j == 1 and i in (1, 3)): continue
        bm.faces.new((a[i], a[(i+1) % 8], b[(i+1) % 8], b[i]))
bm.faces.new(R[0]); bm.faces.new(R[-1]); add("pressure_shell", bm, LINER, 0)
cabin(-10.95, 1.025, (-.85, .85), 2.9, (-11.97, 1.78), roof=3.42); box("cabin_floor", (-10.6, 0, 1.0), (4.2, 3.2, .05), GREY, 0); box("cabin_lamp", (-10.6, 0, 3.42), (.6, .14, .03), LAMP, .005); box("aft_bulkhead", (-8.6, 0, 2.1), (.1, 3.0, 1.9), LINER, .02)
aft(-8.65, 1.17, 3.03, 2.9)
for y in (-1.62, 1.62): stow(-9.3, y, 1.03, 3)
k = 0
for s, (a, b) in enumerate(zip(SEC, SEC[1:])):
    for i in range(8):
        q = [V(p) for p in (b[i], b[(i+1) % 8], a[(i+1) % 8], a[i])]; c = sum(q, V())/4; n = (q[1]-q[0]).cross(q[3]-q[0])
        if n.dot(c-V((c.x+.3, 0, C0.z))) < 0: q = [q[1], q[0], q[3], q[2]]
        if s == 0 and i in (0, 1, 2, 3, 4): window(q, k); k += 1; continue
        if s == 1 and i in (1, 3):  # brow windows, half length, with a hard sun visor behind them
            window(lerpq(q, 0, 1, .52, 1), k); k += 1; q = lerpq(q, 0, 1, 0, .52)
        nu, nv = max(1, round((q[1]-q[0]).length/1.35)), max(1, round((q[3]-q[0]).length/1.15))
        for u in range(nu):
            for v in range(nv): shell(f"hull_{s}{i}{u}{v}", lerpq(q, u/nu, (u+1)/nu, v/nv, (v+1)/nv), SLATE if (i in (0, 4, 5, 7) and s < 2) or (i == 2 and s == 1) else GREY if (s, i, u) == (2, 6, 0) else WHITE, C0)
shell("nose", [SEC[0][j] for j in (0, 1, 4, 5)][::-1], SLATE, C0); shell("bridge_back", [SEC[3][j] for j in (0, 1, 4, 5)], WHITE, C0)
for y in (-1.0, 1.0): rail((-12.0, y, 3.42), (-9.9, y, 3.62), (0, 0, 1)); rail((-11.8, y*2.17, 1.5), (-9.9, y*2.24, 1.5), (0, y, 0))
hatch = V((-10.4, 0, 3.60)); lathe("hatch", [(0, 0), (.09, .32), (.11, .44), (.10, .52), (.03, .56), (0, .62), (-.03, .62)], WHITE, axis=V((0, 0, 1)), at=hatch); bolts([hatch+V((.58*math.cos(t), .58*math.sin(t), .02)) for t in np.linspace(0, 6.28, 22, endpoint=False)], V((0, 0, 1)), .016)
for y in (-.7, 0, .7): box("lamp_body", (-13.2, y, .82), (.34, .42, .24), GREY, .02, (0, -.3, 0)); box("lamp_face", (-13.38, y, .77), (.02, .33, .16), LAMP, .004, (0, -.3, 0))
name("HERON", -11.05, 2.18, .50, CHALK)
mark("cabin")
# ---------------------------------------------------------------- neck: tapering truss that hangs the bridge off the spine, airlock tunnel inside
W, H = 1.45, 1.15; cor = [(-W, -H), (-W, H), (W, H), (W, -H)]; X = np.linspace(-7.6, 7.6, 9)
lathe("tunnel", [(-8.1, .0), (-8.1, .62), (-7.8, .66), (-6.3, .66), (-6.2, .72), (-6.05, .72), (-6.0, .60), (-6.0, 0)], WHITE, 64, at=V((0, 0, 1.15))); lathe("neck_ring", [(-.08, 1.05), (-.08, 1.42), (.08, 1.42), (.08, 1.05)], ALU, 80, at=V((-7.62, 0, 1.6)))
for y in (-1, 1): beam("neck", (-7.6, y*W, H), (-9.6, y*1.75, .95), .2, .26, WHITE, .02); beam("neck", (-7.6, y*W, -H), (-9.7, y*1.35, .92), .2, .24, WHITE, .02); rod("neck_brace", (-7.6, y*W, -H), (-8.9, y*1.7, .95), .05, WHITE)
# ---------------------------------------------------------------- spine: box truss from the arms to the engines
for y, z in cor: rod("longeron", (X[0], y, z), (X[-1], y, z), .085, WHITE)
for j, x in enumerate(X):
    for a, b in zip(cor, cor[1:]+cor[:1]):
        rod("batten", (x, *a), (x, *b), .055, WHITE)
        if j < 8: p, q = (a, b) if j % 2 else (b, a); rod("diagonal", (x, *p), (X[j+1], *q), .045, WHITE)
    for y, z in cor: box("node", (x, y, z), (.26, .23, .23), ALU, .025); bolts([V((x+d, y+math.copysign(.117, y), z+e)) for d in (-.08, .08) for e in (-.07, .07)], V((0, math.copysign(1, y), 0)), .017)
for j, x in enumerate(X[:-1]):  # equipment bays: reactor controls, batteries, water, spares
    for y in (-.72, .72):
        if j in (3, 6) and y > 0: continue
        s = (rng.uniform(1.0, 1.5), rng.uniform(.8, 1.15), rng.uniform(.7, 1.3)); z = rng.uniform(-.35, .35); mm = (WHITE, GREY, BLOCK)[rng.integers(3)]; wrap((x+.95, y, z), s, seed=int(x*7+y*3), pitch=.30) if mm is WHITE else box("avionics", (x+.95, y, z), s, mm, .025); mm is WHITE or [box("cooling_fin", (x+.95-s[0]*.38+i*s[0]*.076, y, z+s[2]/2+.03), (.014, s[1]*.8, .07), ALU, .002) for i in range(11)]; mm is WHITE or bolts([V((x+.95+sx*s[0]*.45, y+math.copysign(s[1]/2+.002, y), z+sz*s[2]*.42)) for sx in (-1, 0, 1) for sz in (-1, 1)], V((0, math.copysign(1, y), 0)), .018)
for k in range(9): y = -1.0+.25*k; hose("line", [(-7.6, y, -1.0), (-4, y, -.98+.04*(k % 2)), (0, y+.05*(k % 3), -1.0), (4, y, -.98), (7.6, y*.9, -.9)], .05 if k < 3 else .024, ALU if k < 3 else CABLE)
for y in (-1, 1): rail((-6.6, y*(W+.08), H), (-3.0, y*(W+.08), H), (0, y, .4)); [box("walk_plate", (-6.2+i*1.02, y*(W-.32), H+.09), (.94, .42, .03), GREY, .006) for i in range(8)]
# ---------------------------------------------------------------- propellant: six foil spheres in two rows, slung clear of the hold
TR = 1.22; TANKS = [V((x, y*(W+TR+.22), .55)) for x in (.6, 3.35, 6.1) for y in (-1, 1)]
exec(SRC[SRC.index("def tank(c, r, seed):"):SRC.index("tank(V((2.0, -2.02, .05))")].replace("subdivisions=8", "subdivisions=7").replace("(c.x+.6, c.y*.8, -1.25), (c.x+1.2, s*.7, -.9), (c.x+2, s*.4, -.6)", "(c.x+.5, c.y*.86, -1.05), (c.x+.7, s*1.5, -1.0), (c.x+1.0, s*1.0, -.95)").replace("s*H", "s*W"))
for i, c in enumerate(TANKS): tank(c, TR, 3+i)
for y in (-1, 1): rod("tank_rail", (-.4, y*(W+TR+.2), .55-TR-.12), (7.1, y*(W+TR+.2), .55-TR-.12), .05, ALU)
# ---------------------------------------------------------------- wings: radiators folded up and back, the shape she is named for
def wing(s):
    M = Matrix.Translation((2.2, s*1.1, H+.35))@Euler((-s*.80, 0, 0)).to_matrix().to_4x4()@Matrix.Rotation(-.30, 4, "Y"); L, Hh = 3.05, 5.2
    P = lambda x, z, y=0: M@V((x, y, z))
    for a in range(2):  # two leaves with a hinge line between
        x0, x1 = -L+a*(L+.05), a*(L+.05)-.05; z0, z1 = .5, .5+Hh*(1-.16*(1-a)); cx, cz = (x0+x1)/2, (z0+z1)/2; o = box("rad_core", (0, 0, 0), (x1-x0, .04, z1-z0), RAD, .004); o.matrix_world = M@Matrix.Translation((cx, 0, cz)); n = 4  # a flat panel with its coolant lines let in nearly flush: rows of deep fins drew as a flickering grid at any distance
        for j in range(n): o = box("rad_fin", (0, 0, 0), (.07, .052, z1-z0-.12), RAD, .004); o.matrix_world = M@Matrix.Translation((x0+(x1-x0)*(j+.5)/n, 0, cz))
        for p, q in (((x0, z0), (x1, z0)), ((x0, z1), (x1, z1)), ((x0, z0), (x0, z1)), ((x1, z0), (x1, z1)), ((x0, cz), (x1, cz))): rod("rad_frame", P(*p), P(*q), .045, ALU)
        beam("wing_tip", P(x0, z1+.06), P(x1, z1+.06), .10, .16, SLATE, .02); [rod("rad_hinge", P(x, .5)-(M.to_3x3()@V((.2, 0, 0))), P(x, .5)+(M.to_3x3()@V((.2, 0, 0))), .085, STEEL) for x in (x0+.6, x1-.6)]
    for x in (-2.4, -.6, .6, 2.4): rod("rad_leg", P(x, .5), V((2.2+x, s*W, H)), .055, WHITE)
    for x0, cz in ((-L/2, 2.684), (L/2, 3.1)):  # one stay to the middle of each leaf, pinned to its cross frame
        e = P(x0, cz, -s*.13); f = V((2.2+x0*.7, -s*.15, H)); b = box("rad_clevis", (0, 0, 0), (.30, .16, .22), STEEL, .02); b.matrix_world = M@Matrix.Translation((x0, -s*.10, cz)); rod("rad_stay", e, f, .05, WHITE); box("rad_foot", f, (.30, .26, .16), STEEL, .02)
    for x in (-2.7, 2.7): hose("coolant", [P(x, .55, .06), P(x, .2, .2), V((2.2+x, s*1.2, H+.15)), V((2.2+x, s*.8, .8))], .032, CABLE)
wing(-1); wing(1)
# ---------------------------------------------------------------- engine block: two nozzles, so one can fail
beam("thrust_beam", (7.9, -2.3, 0), (7.9, 2.3, 0), .7, 1.2, WHITE, .04, V((1, 0, 0))); [beam("thrust_web", (7.6, y*W, z*H), (8.1, y*1.5, z*.5), .16, .16, WHITE, .02) for y in (-1, 1) for z in (-1, 1)]
for y in (-1.45, 1.45):
    at = V((3.2, y, 0)); r = 1.12; lathe("aft_drum", [(4.7, .8), (4.7, r-.05), (4.78, r), (5.3, r), (5.31, r-.015), (5.33, r), (5.85, r), (5.86, r-.015), (5.88, r), (6.5, r), (6.6, r-.09), (6.6, .5)], WHITE, at=at); lathe("aft_band", [(5.33, r), (5.33, r+.006), (5.85, r+.006), (5.85, r)], SLATE, at=at)
    for x in (4.88, 5.22, 5.42, 5.76, 5.98, 6.4): bolts([at+V((x, (r+.003)*math.cos(t), (r+.003)*math.sin(t))) for t in np.linspace(0, 6.283, 36, endpoint=False)], V((1, 0, 0)), .013)
    lathe("thrust_cone", [(6.6, .8), (6.85, .46), (7.02, .40), (7.02, .28)], STEEL, at=at); lathe("chamber", [(7.0, 0), (7.0, .26), (7.08, .30), (7.4, .30), (7.54, .24), (7.66, .165), (7.74, .16)], NOZ, at=at)
    bell = lambda e: [(7.74+1.9*t, .16+.86*math.sin(t*math.pi/2)**.86*(1-.12*t)+e) for t in np.linspace(0, 1, 40)]; lathe("bell", bell(0)+bell(-.022)[::-1], NOZ, 160, at=at)
    for t in (.12, .34, .62, .985): x, q = 7.74+1.9*t, .16+.86*math.sin(t*math.pi/2)**.86*(1-.12*t); lathe("bell_hoop", [(x-.02, q-.01), (x-.02, q+.026), (x+.02, q+.026), (x+.02, q-.01)], NOZ, 128, at=at)
    for t in np.linspace(.4, 6.683, 4, endpoint=False): c, s = math.cos(t), math.sin(t); rod("gimbal_actuator", at+V((6.6, .86*c, .86*s)), at+V((7.15, .5*c, .5*s)), .05, STEEL); rod("actuator_rod", at+V((7.1, .53*c, .53*s)), at+V((7.5, .30*c, .30*s)), .027, ALU); hose("prop_line", [at+V((6.6, .6*math.cos(t+.7), .6*math.sin(t+.7))), at+V((6.9, .72*math.cos(t+.7), .72*math.sin(t+.7))), at+V((7.2, .5*math.cos(t+.8), .5*math.sin(t+.8))), at+V((7.4, .28*math.cos(t+.9), .28*math.sin(t+.9)))], .038, ALU)
    for x in (5.6,):
        for t in np.radians((60, 120, 240, 300)):
            c, s = math.cos(t)*math.copysign(1, y), math.sin(t); n = V((0, c, s)); w = V((0, -s, c)); p = at+V((x+.5, 0, 0))+n*(r+.14); rod("rcs_pod", p-n*.16, p+n*.10, .14, GREY)
            for d in (V((1, 0, 0)), V((-1, 0, 0)), w, -w): lathe("rcs_bell", [(0, .03), (.05, .032), (.12, .055), (.20, .078), (.20, .072), (.06, .025)], NOZ, 28, d, p+n*.06+d*.10)
# ---------------------------------------------------------------- hold: five open hoops and a net under the spine. Slabs go in whole, so there is no lid
HZ = -3.15; HR = 2.05; hoop = lambda x, k=1: [V((x, HR*1.12*k*math.cos(t), HZ+HR*k*math.sin(t))) for t in np.radians((38, 0, -45, -90, -135, -180, -218))]; hx = np.linspace(-5.6, 5.6, 6); HP = [hoop(x, .86 if j in (0, 5) else 1) for j, x in enumerate(hx)]
for j, p in enumerate(HP):
    for a, b in zip(p, p[1:]): beam("hoop", a, b, .13, .17, ALU, .015, V((1, 0, 0)))
    [rod("hoop_pin", a-V((.12, 0, 0)), a+V((.12, 0, 0)), .10, STEEL) for a in p[1:-1]]; y0 = p[0]; [beam("hanger", (p[e].x, p[e].y, p[e].z), (p[e].x, math.copysign(W, p[e].y), -H), .11, .13, WHITE, .015, V((1, 0, 0))) for e in (0, -1)]
for i in range(7): [rod("stringer", a[i], b[i], .05, ALU) for a, b in zip(HP, HP[1:])]
exec(SRC[SRC.index("def net(q):"):SRC.index("for i in range(8): net(")].replace("/.085", "/.17").replace("r = .011", "r = .018"))
for a, b in zip(HP, HP[1:]): [net([a[i], b[i], b[i+1], a[i+1]]) for i in range(6)]
net([HP[5][i] for i in (0, 2, 4, 6)]); [box("latch", HP[0][i]+V((-.05, 0, 0)), (.28, .24, .3), YEL, .02) for i in (0, 6)]
for x in (-3.4, 3.4):
    for s in (-1, 1): foot = V((x*1.5, s*3.5, -6.0)); rod("leg", (x, s*W, -H), foot+V((0, 0, .25)), .11, WHITE); rod("leg_brace", (x*.45, s*W, -H), foot.lerp(V((x, s*W, -H)), .42), .06, WHITE); rod("leg_ram", (x, s*W, -H), foot.lerp(V((x, s*W, -H)), .55), .15, GREY); rod("ankle", foot+V((0, 0, .1)), foot+V((0, 0, .34)), .12, STEEL); lathe("foot", [(0, 0), (0, .52), (.05, .60), (.12, .58), (.17, .3), (.24, .16), (.24, 0)], WORN, 48, V((0, 0, 1)), foot)
mark("body")
# ---------------------------------------------------------------- arms: a pair, held low and forward like a bird about to strike
exec(SRC[SRC.index("def joint(p, ax"):SRC.index("def arm(y, el, wr, head):")]); exec(SRC[SRC.index("def jaws("):SRC.index('if os.environ.get("JAWS"): mark("arm_grip_head"')])
def arm(s, head):
    sh, el, wr = V((-8.2, s*2.65, -.9)), V((-10.9, s*3.35, -3.6)), V((-15.2, s*2.0, -3.1)); ax = (0, 1, 0); box("yoke", (-7.75, s*2.0, -.8), (.9, 1.5, .55), GREY, .04); box("shoulder", sh+V((.25, 0, .15)), (.8, .6, .7), SLATE, .05); joint(sh, ax, .36, .74); mark(f"arm_{head}_base", sh)
    d = (el-sh).normalized(); beam("upper_arm", sh+d*.28, el-d*.24, .40, .46, WHITE, .045); beam("arm_band", sh+d*.9, sh+d*1.5, .407, .467, SLATE, .045); rod("upper_ram", sh+d*.45+V((-.36, 0, .22)), el-d*.7+V((-.30, 0, .2)), .075, GREY); rod("ram_rod", el-d*1.3+V((-.31, 0, .2)), el-d*.2+V((-.12, 0, .12)), .042, STEEL); mark(f"arm_{head}_upper", sh)
    joint(el, ax, .30, .62); e = (wr-el).normalized(); beam("forearm", el+e*.24, wr-e*1.7, .34, .40, WHITE, .04); beam("forearm_tip", wr-e*1.75, wr-e*.18, .25, .29, SLATE, .03); rod("forearm_ram", el+e*.5+V((0, 0, .32)), wr-e*1.9+V((0, 0, .27)), .06, GREY); rod("ram_rod", wr-e*2.0+V((0, 0, .27)), wr-e*.35+V((0, 0, .18)), .034, STEEL); joint(wr, ax, .21, .46)
    [box("clamp", el+e*t, (.09, .40, .46), ALU, .01, (0, -.12, 0)) for t in (.9, 2.0)]; hose("arm_harness", [el+V((.1, .42, .1)), el+e*1.2+V((0, .30, -.22)), el+e*2.6+V((0, .26, -.2)), wr+V((0, .26, .02))], .036, CABLE)
    up = V((0, 0, 1)); sd = V((0, 1, 0)); [hose("arm_cable", [el+e*.45+up*.24+sd*k, el+e*1.3+up*(.27+.02*j)+sd*k, el+e*2.4+up*(.25+.03*j)+sd*k, wr-e*1.0+up*.22+sd*k*.7, wr-e*.1+up*.24+sd*k*.6], .022+.006*(j == 1), CABLE) for j, k in enumerate((-.12, -.06, .11))]; [beam("cable_strap", el+e*t+up*.21-sd*.17, el+e*t+up*.21+sd*.17, .05, .05, ALU, .01) for t in (.7, 1.35, 1.9, 2.5)]
    beam("fore_band", el+e*1.45, el+e*1.75, .347, .407, ORANGE if head == "grip" else SLATE, .04); [bolts([el+e*t+up*.20+sd*y for y in (-.14, 0, .14)], up, .012) for t in (.45, 1.42, 1.78, 2.35)]; mark(f"arm_{head}_fore", el)
    a = V((-1, 0, -.06)).normalized(); p = wr+a*.2; lathe("cutter", [(0, .15), (.03, .29), (.24, .30), (.27, .37), (.78, .37), (.81, .42), (1.0, .42), (1.03, .37), (1.06, .31), (.92, .30)], STEEL, 96, a, p); lathe("cutter_lens", [(.92, .305), (.95, .22), (.97, .12), (.98, 0)], LENS, 64, a, p); [lathe("cutter_fin", [(x, .36), (x, .43), (x+.016, .43), (x+.016, .36)], ALU, 72, a, p) for x in np.linspace(.32, .73, 11)]; box("cutter_camera", p+V((-.45, 0, .52)), (.40, .24, .20), GREY, .03); box("camera_mount", p+V((-.42, 0, .40)), (.16, .14, .12), STEEL, .01); lathe("camera_hood", [(0, .085), (.12, .10), (.12, .085), (.02, .07)], ALU, 32, V((-1, 0, 0)), p+V((-.64, 0, .52))); lathe("camera_eye", [(0, .07), (.03, .05), (.045, 0)], LENS, 32, V((-1, 0, 0)), p+V((-.65, 0, .52))); lathe("head_band", [(.44, .374), (.44, .378), (.66, .378), (.66, .374)], ORANGE if head == "grip" else WHITE, 72, a, p)
    if head == "grip":  # the second arm catches as well: three fingers fold round the barrel
        if os.environ.get("JAWS"): mark("arm_grip_head", wr)
        for i_, t in enumerate((math.pi/2, math.pi*7/6, math.pi*11/6)):
            had_ = set(sc.objects); o1 = V((0, 1, 0)); o2 = a.cross(o1).normalized(); r = o1*math.cos(t)+o2*math.sin(t); b0, b1, b2 = p+a*.5+r*.42, p+a*1.15+r*.82, p+a*1.85+r*.45; tn = a.cross(r); beam("finger", b0, b1, .14, .17, WHITE, .02, tn); beam("fingertip", b1, b2, .12, .14, WORN, .02, tn); [rod("knuckle", b-tn*.11, b+tn*.11, .09, GREY) for b in (b0, b1)]
            for o in set(sc.objects)-had_: o["jaw"] = i_
        jaws(a*.7, .42, a.cross(V((0, 1, 0))).normalized(), wr)
    mark(f"arm_{head}_head", wr)
arm(-1, "cutter"); arm(1, "grip")
# ---------------------------------------------------------------- comms and navigation
mast = V((-8.6, .9, 3.2)); rod("mast", mast, mast+V((.15, .1, 1.7)), .045, WHITE); lathe("dish", [(0, .03), (.05, .22), (.14, .45), (.27, .64), (.278, .64), (.155, .44), (.06, .21), (.018, 0)], WHITE, 80, V((-.5, -.4, .8)).normalized(), mast+V((.15, .1, 1.7))); [rod("whip", (-8.3, -1.0+.3*i, 3.1), (-8.0, -1.1+.3*i, 4.6+.5*i), .014, STEEL) for i in range(2)]
box("star_tracker", (-8.8, -.4, 3.45), (.4, .26, .24), WHITE, .02, (0, .3, 0)); rod("tracker_baffle", (-8.86, -.4, 3.55), (-9.0, -.4, 3.9), .085, DARK, .11)
mark("body"); say("parts", len(sc.objects))
tail = SRC[SRC.index("# ---------------------------------------------------------------- render: one sun"):].replace("wren.blend", "heron.blend")
a = tail.index('{"hero"'); b = tail.index("}[VIEW]"); tail = tail[:a]+'{"hero": ((-31, -27, 5.5), (-1.8, 0, -.6), 50, (.62, .55, -.56)), "aft": ((25, -21, 9), (.9, 0, -.2), 46, (-.45, .75, -.48)), "nose": ((-25, -11, .8), (-11, -.2, -.4), 60, (.55, .70, -.46)), "chase": ((28, -9, 11), (-6, -1, 0), 40, (-.2, .8, -.5))'+tail[b:]; exec(tail)
