"""Model the Auk, 46 m rock splitter from the same yard as the Wren and the Heron, nose towards -X. She stands on a monolith with four clamp
legs and drives five hydraulic wedges into a row of drilled holes ahead of her feet. Every part has a job, noted where it is made.
blender -b --factory-startup -P art/blender/auk.py -- [samples] [out] [view, or several with commas, or none]
AUK_OUT=folder puts the .blend and the pictures there instead of assets/models and art/renders."""
import pathlib, sys, os
HERE = pathlib.Path(__file__).resolve().parent; BL = next(p for p in (HERE, pathlib.Path.cwd()/"art/blender") if (p/"wren.py").exists()); AUK_OUT = os.environ.get("AUK_OUT")
SRC = (BL/"wren.py").read_text(); HEAD = SRC[:SRC.index("# ---------------------------------------------------------------- crew cabin")]
def swap(s, *pairs):
    for a, b in pairs: assert a in s, a; s = s.replace(a, b)
    return s
# the dust on the paint is laid by position: the Wren's nose and belly are not the Auk's
HEAD = swap(HEAD, ("pathlib.Path(__file__).resolve().parents[2]", "BL.parents[1]"), ('"wren.png"', '"auk.png"'), ("-3.5, -9.5), rng_(sp.outputs[2], .9, -1.6, .12, 1)", "-11., -20.), rng_(sp.outputs[2], -.8, -5.2, .10, 1)"), ("r=.011", "r=.017"), ("segments=8, radius1=1", "segments=6, radius1=1"), ("bevel_resolution = 3", "bevel_resolution = 2; c.resolution_u = 6")); exec(HEAD)
exec(SRC[SRC.index("def window(q, k):"):SRC.index("k = 0\nfor s, (a, b) in enumerate")]); exec(SRC[SRC.index("def rail(a, b, n):"):SRC.index("rail((-5.5")]); exec(SRC[SRC.index("def joint(p, ax"):SRC.index("def arm(y, el, wr, head):")])
MODELS, PICS = (pathlib.Path(AUK_OUT),)*2 if AUK_OUT else (ROOT/"assets/models", ROOT/"art/renders")
rng = np.random.default_rng(46); BLACK = mat("paint_dark", (.050, .053, .058), .55, tex="paint", wear=.9, dirt=.45, bump=.0006)  # black back, white front, like the bird. Orange marks what moves
X_, Y_, Z_ = V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1)); _p = panel
def shell(name, q, m, about, **k):  # panel() works out which way is outside from the Wren's middle: move the piece there, build it, move it back
    d = V((-6.4, 0, 0))-V(about); had = set(sc.objects); _p(name, [V(p)+d for p in q], m, **k)
    for o in sc.objects:
        if o not in had: o.matrix_world = Matrix.Translation(-d)@o.matrix_world
def girder(name, a, b, s0, s1, m, ax, bevel=.03):
    """Box girder that tapers from s0 to s1 (width along ax, depth)."""
    a, b, ax = V(a), V(b), V(ax).normalized(); d = (b-a).normalized(); n = d.cross(ax).normalized(); bm = bmesh.new()
    R = [[bm.verts.new(p+ax*(w/2*i)+n*(h/2*j)) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for p, (w, h) in ((a, s0), (b, s1))]
    for i in range(4): bm.faces.new((R[0][i], R[0][(i+1) % 4], R[1][(i+1) % 4], R[1][i]))
    bm.faces.new(R[0]); bm.faces.new(R[1]); return add(name, bm, m, bevel)
def pad(at, n, s=.34, m=None, t=.07):
    """Bolted foot plate: where a strut meets a flat face."""
    at, n = V(at), V(n).normalized(); u = n.orthogonal().normalized() if abs(n.z) > .9 else n.cross(Z_).normalized(); w = n.cross(u); beam("foot_plate", at-n*.02, at+n*t, s, s, m or STEEL, .012, w); bolts([at+n*(t+.004)+u*i*s*.36+w*j*s*.36 for i in (-1, 1) for j in (-1, 1)], n, .022)
def strut(a, b, r, m=None, na=None, nb=None, s=None):
    """Tube with a sleeve at each end; na, nb: normals of the faces it stands on, which get a bolted plate. Without one it ends in a truss node."""
    a, b = V(a), V(b); d = (b-a).normalized(); L = (b-a).length; rod("strut", a, b, r, m or WHITE); k = min(.42, L*.16)
    for p, q, n in ((a, d, na), (b, -d, nb)):
        rod("strut_sleeve", p+q*.02, p+q*k, r*1.32, STEEL, seg=16)
        if n is not None: pad(p, n, s or max(.28, r*5))
def ram(a, b, r, f=.6, ax=None, m=None):
    """Hydraulic cylinder: barrel, gland, polished rod and a pin through each eye."""
    a, b = V(a), V(b); d = (b-a).normalized(); c = a.lerp(b, f); rod("ram_barrel", a, c, r, m or GREY, seg=18); rod("ram_gland", c-d*r*.9, c+d*r*.25, r*1.16, STEEL, seg=18); rod("ram_rod", c, b, r*.55, ALU, seg=12); [rod("ram_foot", p, p+d*s*r*1.3, r*1.12, STEEL) for p, s in ((a, 1),)]
    if ax is not None: ax = V(ax).normalized(); [rod("ram_pin", p-ax*r*1.7, p+ax*r*1.7, r*.62, STEEL, seg=12) for p in (a, b)]
def grid(name, q, pitch, r, m, skip=False):
    """Welded bar panel. Heavy bars, wide apart: it holds rocks, and it does not shimmer."""
    q = [V(p) for p in q]; bm = bmesh.new(); n = (q[1]-q[0]).cross(q[3]-q[0]).normalized()
    def bar(a, b, off):
        z = (b-a).normalized(); x = z.cross(n); R = [[bm.verts.new(p+x*i*r+n*(j*r*.7+off)) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for p in (a, b)]
        for i in range(4): bm.faces.new((R[0][i], R[0][(i+1) % 4], R[1][(i+1) % 4], R[1][i]))
        bm.faces.new(R[0]); bm.faces.new(R[1])
    nu, nv = max(1, round((q[1]-q[0]).length/pitch)), max(1, round((q[3]-q[0]).length/pitch))
    for i in range(1, nu): bar(q[0].lerp(q[1], i/nu), q[3].lerp(q[2], i/nu), r*.6)
    for i in range(1, nv): bar(q[0].lerp(q[3], i/nv), q[1].lerp(q[2], i/nv), -r*.6)
    return add(name, bm, m, 0)
def lamp(p, d, w=.42):
    """Work lamp in a hood on a bracket."""
    p, d = V(p), V(d).normalized(); up = X_ if abs(d.z) > .9 else Z_; beam("lamp_body", p-d*.30, p, w, w*.62, GREY, .02, up); beam("lamp_face", p-d*.01, p+d*.012, w*.82, w*.46, LAMP, .004, up)
def ring(x, w, lo, hi, cl, ct, rake=0, mid=0): return [V((x-rake*(z-mid), y, z)) for y, z in ((-w, lo+cl), (-w, hi-ct), (-w+ct, hi), (w-ct, hi), (w, hi-ct), (w, lo+cl), (w-cl, lo), (-w+cl, lo))]
def facing(q, about):  # wind a quad so its normal points away from a line through the middle
    c = sum(q, V())/4; n = (q[1]-q[0]).cross(q[3]-q[0]); return q if n.dot(c-V((c.x+.3, about[1], about[2]))) > 0 else [q[1], q[0], q[3], q[2]]
def rcs(p, n):
    """Attitude jets: four small bells on one pod, standing on a bracket."""
    p, n = V(p), V(n).normalized(); w = n.cross(X_).normalized(); pad(p, n, .42, GREY, .05); rod("rcs_pod", p, p+n*.36, .16, GREY, seg=28)
    for d in (X_, -X_, w, -w): lathe("rcs_bell", [(0, .03), (.05, .032), (.12, .06), (.24, .095), (.24, .087), (.06, .025)], NOZ, 24, d, p+n*.25+d*.12)
GROUND = -6.5  # the rock, or the yard floor: the soles of all six feet
# ---------------------------------------------------------------- cab: a crew of four, leaning out over the wedges. The glass rakes forward at the top so they can look straight down
C0 = V((-17, 0, 5.2)); SEC = [ring(-20.25, 2.05, 3.65, 6.75, .62, .60, .30, 5.2), ring(-18.5, 2.7, 3.5, 7.15, .62, .72, .12, 5.2), ring(-15.2, 2.8, 3.5, 7.25, .62, .75), ring(-12.7, 2.0, 3.75, 6.6, .55, .65)]
bm = bmesh.new(); R = [[bm.verts.new((p.x+(.03 if j == 0 else 0), p.y*.97, C0.z+(p.z-C0.z)*.97)) for p in s] for j, s in enumerate(SEC)]
for j, (a, b) in enumerate(zip(R, R[1:])):
    for i in range(8):
        if (j == 0 and i in (0, 4, 6)) or (j == 1 and i in (0, 4)): continue
        bm.faces.new((a[i], a[(i+1) % 8], b[(i+1) % 8], b[i]))
bm.faces.new(R[-1]); bm.faces.new([R[0][i] for i in (1, 2, 3, 4)]); add("pressure_shell", bm, LINER, 0)
for x, ys in ((-18.7, (-1.0, 1.0)), (-16.2, (-1.25, 1.25))):
    for y in ys: box("seat_back", (x, y, 4.75), (.17, .58, 1.15), CABLE, .05, (0, .14, 0)); box("seat_pan", (x-.35, y, 4.25), (.66, .56, .15), CABLE, .05); box("headrest", (x+.10, y, 5.40), (.12, .32, .30), CABLE, .05); rod("seat_post", (x-.3, y, 3.76), (x-.3, y, 4.2), .07, STEEL)
for y in (-1.0, 1.0): box("console", (-19.75, y*1.35, 4.35), (.42, .95, .45), GREY, .04, (0, -.5, 0)); box("display", (-19.60, y*1.35, 4.55), (.03, .62, .32), DARK, .01, (0, -.5, 0)); box("console_leg", (-19.7, y*1.35, 4.02), (.2, .5, .5), GREY, .02)
box("cabin_floor", (-15.9, 0, 3.77), (5.0, 3.9, .05), GREY, 0); box("cabin_lamp", (-17.6, 0, 7.03), (.7, .16, .04), LAMP, .005); box("aft_bulkhead", (-14.2, 0, 5.0), (.1, 4.1, 2.4), LINER, .02); [box("aft_console", (-17.2, y*1.8, 4.23), (.9, .5, .9), GREY, .03) for y in (-1, 1)]
for y in (-1.9, 1.9): box("locker", (-14.9, y, 4.9), (1.1, .6, 2.0), WHITE, .03); [box("locker_strap", (-14.9, y-math.copysign(.31, y), z), (1.0, .015, .05), YEL, .004) for z in (4.4, 5.4)]
k = 0; F0 = SEC[0]; face = [F0[0], F0[5], F0[4], F0[1]]
for u0, u1 in ((0, .30), (.30, .70), (.70, 1)): q = lerpq(face, u0, u1, 0, 1); n = (q[1]-q[0]).cross(q[3]-q[0]); window(q if n.x < 0 else [q[1], q[0], q[3], q[2]], k); k += 1
shell("brow", [F0[j] for j in (1, 2, 3, 4)], BLACK, C0); shell("chin", [F0[j] for j in (0, 5, 6, 7)], WHITE, C0)
for s, (a, b) in enumerate(zip(SEC, SEC[1:])):
    for i in range(8):
        q = facing([V(p) for p in (b[i], b[(i+1) % 8], a[(i+1) % 8], a[i])], C0)
        if s == 0 and i in (0, 4, 6): window(q, k); k += 1; continue  # side lights and the chin window over the wedges
        if s == 1 and i in (0, 4): window(lerpq(q, 0, 1, .50, 1), k); k += 1; q = lerpq(q, 0, 1, 0, .50)
        nu, nv = max(1, round((q[1]-q[0]).length/1.45)), max(1, round((q[3]-q[0]).length/1.3))
        for u in range(nu):
            for v in range(nv): shell(f"hull_{s}{i}{u}{v}", lerpq(q, u/nu, (u+1)/nu, v/nv, (v+1)/nv), BLACK if i in (1, 2, 3) or (s == 1 and i in (0, 4)) else GREY if (s, i, u) == (2, 6, 0) else WHITE, C0, pitch=.36)
shell("cab_back", [SEC[3][j] for j in (0, 1, 4, 5)], WHITE, C0); shell("cab_back", [SEC[3][j] for j in (1, 2, 3, 4)], BLACK, C0); shell("cab_back", [SEC[3][j] for j in (0, 5, 6, 7)], WHITE, C0)
visor = [(-20.62, -1.5, 6.80), (-20.62, 1.5, 6.80)]; beam("visor", (-20.98, -1.62, 6.86), (-20.98, 1.62, 6.86), .75, .05, BLACK, .012, V((-.14, 0, 1))); [beam("visor_arm", (-20.75, y, 6.80), (-20.45, y, 6.55), .05, .14, ALU, .01, Y_) for y in (-1.3, 0, 1.3)]  # keeps low sun off the glass
for y in (-1.15, 0, 1.15): lamp((-20.95, y, 6.70), (-.62, 0, -.78), .40)
for y in (-1.2, 1.2): rail((-18.2, y, 7.18), (-15.6, y, 7.26), Z_); rail((-17.0, y*2.33, 4.5), (-15.3, y*2.34, 4.5), (0, y, 0))
hatch = V((-14.2, 0, 7.02)); hn = V((.255, 0, 1)).normalized(); lathe("hatch", [(0, 0), (.09, .32), (.11, .44), (.10, .52), (.03, .56), (0, .62), (-.05, .62)], WHITE, axis=hn, at=hatch); hu = hn.cross(Y_); bolts([hatch+hn*.02+(Y_*math.cos(t)+hu*math.sin(t))*.58 for t in np.linspace(0, 6.28, 20, endpoint=False)], hn)
mark("cabin", (-15.0, 0, 3.0))
# ---------------------------------------------------------------- chest: the box frame that takes the clamps' grip and the wedges' push. Hydraulic power lives in its side bays
B0 = V((-10.5, 0, .2)); CH = [ring(-17.0, 3.3, -1.6, 2.45, 1.0, .7), ring(-15.7, 4.6, -2.6, 3.0, 1.25, .9), ring(-12.7, 4.6, -2.6, 3.0, 1.25, .9), ring(-8.7, 4.6, -2.6, 3.0, 1.25, .9), ring(-5.6, 4.6, -2.6, 3.0, 1.25, .9), ring(-4.2, 3.0, -1.6, 2.65, 1.0, .7)]
bm = bmesh.new(); R = [[bm.verts.new((B0.x+(p.x-B0.x)*.997, p.y*.985, B0.z+(p.z-B0.z)*.985)) for p in s] for s in CH]
for j, (a, b) in enumerate(zip(R, R[1:])):
    for i in range(8):
        if not (j == 2 and i in (0, 4)): bm.faces.new((a[i], a[(i+1) % 8], b[(i+1) % 8], b[i]))
bm.faces.new(R[0]); bm.faces.new(R[-1]); add("chest_frame", bm, BLACK, 0)
for s, (a, b) in enumerate(zip(CH, CH[1:])):
    for i in range(8):
        if s == 2 and i in (0, 4): continue
        q = facing([V(p) for p in (b[i], b[(i+1) % 8], a[(i+1) % 8], a[i])], B0); nu, nv = max(1, round((q[1]-q[0]).length/1.7)), max(1, round((q[3]-q[0]).length/1.6))
        for u in range(nu):
            for v in range(nv): shell(f"chest_{s}{i}{u}{v}", lerpq(q, u/nu, (u+1)/nu, v/nv, (v+1)/nv), BLACK if i in (1, 2, 3) else GREY if (s, i) in ((1, 5), (3, 7)) and v == 0 else WHITE, B0, pitch=.62, inset=.016, th=.03)
for e, c in ((0, WHITE), (5, WHITE)): [shell("chest_end", [CH[e][j] for j in js], c, B0, pitch=.42) for js in ((0, 1, 4, 5), (1, 2, 3, 4), (0, 5, 6, 7))]
for s in (-1, 1):  # bays: one nitrogen accumulator per wedge on each side. They store the punch
    x0, x1, z0, z1 = -12.7, -8.7, -1.35, 2.1; box("bay_back", ((x0+x1)/2, s*3.45, (z0+z1)/2), (x1-x0, .05, z1-z0), GREY, .005)
    for z in (z0, z1): box("bay_deck", ((x0+x1)/2, s*4.01, z), (x1-x0+.06, 1.20, .10), WHITE, .012)
    for x in (x0, x1): box("bay_side", (x, s*4.01, (z0+z1)/2), (.10, 1.20, z1-z0), WHITE, .012)
    for i in range(5):
        x = x0+.52+i*.74; y = s*4.03; zb = z0+.42; lathe("accumulator", [(0, 0), (0, .14), (.06, .24), (.16, .285), (1.92, .285), (2.06, .24), (2.16, .12), (2.20, .07), (2.32, .07), (2.32, 0)], BLACK, 32, Z_, V((x, y, zb))); rod("acc_boot", (x, y, z0+.04), (x, y, zb+.10), .20, STEEL, seg=24); rod("acc_valve", (x, y, zb+2.28), (x, y, zb+2.48), .11, ALU, seg=16); hose("acc_line", [(x, y, zb+2.44), (x, y, zb+2.68), (x, s*3.75, zb+2.70), (x, s*3.46, zb+2.60)], .035, ALU)
        lathe("acc_band", [(-.05, .28), (-.05, .30), (.05, .30), (.05, .28)], ORANGE if i == 0 else ALU, 32, Z_, V((x, y, .7))); box("acc_clamp", (x, s*3.60, .7), (.16, .30, .12), STEEL, .01)
    for z in (-.30, 1.35): beam("bay_rail", (x0, s*4.52, z), (x1, s*4.52, z), .06, .10, YEL if z > 1 else ALU, .01)  # keeps a boot or a rock off the valves
mast = {}
for s in (-1, 1):  # masts the wedge beam rides on, bolted to the front of the chest and braced under it
    for dy in (-.17, .17): box("mast_flange", (-17.92, s*2.4+dy, -.95), (.44, .07, 6.7), STEEL, .01)
    box("mast_web", (-17.86, s*2.4, -.95), (.10, .30, 6.7), GREY, .008)
    for z in (1.9, .75, -.35): beam("mast_bracket", (-17.75, s*2.4, z), (-16.8, s*2.4, z), .52, .30, GREY, .03); pad((-17.03, s*2.4+.0, z), -X_, .62, STEEL, .06)
    strut((-17.70, s*2.4, -3.9), (-14.2, s*2.4, -2.63), .13, WHITE, None, -Z_, .5); box("mast_shoe", (-17.72, s*2.4, -3.95), (.40, .52, .5), STEEL, .03)
    box("ram_bracket", (-17.35, s*1.35, 2.15), (.75, .5, .4), GREY, .03); rod("lift_barrel", (-17.72, s*1.35, 2.42), (-17.72, s*1.35, -.55), .17, GREY, seg=32); rod("lift_gland", (-17.72, s*1.35, -.42), (-17.72, s*1.35, -.62), .205, STEEL, seg=32); box("ram_stay", (-17.35, s*1.35, .1), (.75, .42, .22), GREY, .02)
    rod("feed_sleeve", (-17.62, s*.75, 1.95), (-17.62, s*.75, -.75), .07, ALU); [box("feed_clip", (-17.3, s*.75, z), (.70, .22, .12), STEEL, .01) for z in (1.7, -.1)]
box("valve_block", (-17.3, 0, 1.75), (.62, 1.5, .55), ALU, .03); [rod("valve", (-17.55, y, 1.75), (-17.80, y, 1.75), .075, STEEL, seg=16) for y in (-.56, -.28, 0, .28, .56)]; [hose("valve_line", [(-17.35, y, 2.0), (-17.35, y, 2.2), (-17.2, y, 2.3), (-16.95, y, 2.28)], .035, CABLE) for y in (-.45, -.15, .15, .45)]
# deck: airlock behind the cab, oil reservoir and its cooler
lathe("airlock", [(-13.0, 0), (-13.0, .80), (-12.45, .80), (-12.4, 1.08), (-12.2, 1.12), (-10.0, 1.12), (-9.9, 1.0), (-9.72, .95), (-9.72, 0)], WHITE, 72, at=V((0, 0, 4.55))); [lathe("airlock_band", [(x-.07, 1.11), (x-.07, 1.15), (x+.07, 1.15), (x+.07, 1.11)], ALU, 72, at=V((0, 0, 4.55))) for x in (-11.9, -10.3)]; lathe("airlock_door", [(0, .72), (.07, .70), (.10, .55), (.10, .1), (.16, .09), (.16, 0)], GREY, 48, at=V((-9.73, 0, 4.55)))
for x in (-11.9, -10.3): box("cradle", (x, 0, 3.36), (.26, 1.7, .72), GREY, .03); [strut((x, s*.95, 3.02), (x, s*.96, 4.0), .06, WHITE, Z_) for s in (-1, 1)]
box("oil_reservoir", (-7.2, -1.35, 3.62), (2.2, 1.7, 1.15), WHITE, .06); [box("tank_band", (x, -1.35, 3.62), (.10, 1.74, 1.19), ALU, .015) for x in (-7.9, -6.5)]; rod("filler", (-7.2, -1.35, 4.15), (-7.2, -1.35, 4.34), .16, STEEL, seg=24)
box("oil_cooler", (-7.2, 1.35, 3.50), (2.1, 1.6, .92), GREY, .04); [box("cooler_fin", (-8.0+i*.2, 1.35, 4.0), (.05, 1.4, .14), ALU, .004) for i in range(9)]; [hose("oil_line", [(-6.12, -.9+.0*i, 3.4+.3*i), (-5.8, -.6, 3.4+.3*i), (-5.8, .6, 3.4+.3*i), (-6.14, .95, 3.35+.25*i)], .055, CABLE) for i in (0, 1)]
for s in (-1, 1): rail((-12.4, s*3.4, 3.01), (-9.2, s*3.4, 3.01), Z_); rail((-8.8, s*3.4, 3.01), (-6.2, s*3.4, 3.01), Z_)
for s in (-1, 1): rcs((-16.35, s*3.97, 1.0), (-.707, s*.707, 0)); rcs((-4.9, s*3.82, .9), (.75, s*.66, 0))
# cab mounts: the splitting shock goes through these dampers, not through the crew
for x, z in ((-15.4, 3.47), (-13.2, 3.66)):
    for y in (-1.65, 1.65): pad((x, y, 3.02), Z_, .5, STEEL); rod("damper", (x, y, 3.05), (x, y, z+.12), .15, STEEL, seg=24); [lathe("damper_ring", [(-.035, .14), (-.035, .21), (.035, .21), (.035, .14)], CABLE, 28, Z_, V((x, y, 3.16+i*.11))) for i in range(3 if z < 3.6 else 4)]
for y in (-1.5, 1.5): strut((-16.75, y, 2.52), (-17.72, y, 3.52), .11, WHITE, None, -Z_, .4); box("strut_shoe", (-16.7, y, 2.50), (.5, .5, .34), STEEL, .03)
# ---------------------------------------------------------------- spine: box truss from the chest to the engines
W, H, ZC = 2.0, 1.6, .9; X = np.linspace(-4.05, 15.85, 11); cor = [(-W, ZC-H), (-W, ZC+H), (W, ZC+H), (W, ZC-H)]
for y, z in cor: rod("longeron", (X[0]-.2, y, z), (X[-1], y, z), .13, WHITE)
for j, x in enumerate(X):
    for a, b in zip(cor, cor[1:]+cor[:1]):
        rod("batten", (x, *a), (x, *b), .08, WHITE, seg=14)
        if j < 10: p, q = (a, b) if j % 2 else (b, a); rod("diagonal", (x, *p), (X[j+1], *q), .07, WHITE, seg=14)
    for y, z in cor: box("node", (x, y, z), (.40, .36, .36), ALU, .035); bolts([V((x+d, y+math.copysign(.181, y), z+e)) for d in (-.12, .12) for e in (-.11, .11)], V((0, math.copysign(1, y), 0)), .025)
for j, (y, z, s, m) in enumerate(((-.6, 0, (1.3, 1.9, 1.3), WHITE), (.5, .1, (1.4, 1.7, 1.6), GREY), (-.4, .05, (1.2, 1.7, 1.2), WHITE), (.55, 0, (1.4, 1.9, 1.3), BLACK), (-.5, .1, (1.3, 1.4, 1.3), WHITE))):  # reactor control, batteries, water, spares, each on its own pair of rails
    x = (X[j]+X[j+1])/2; f = ZC-H+.10; c = V((x, y, f+.07+s[2]/2)); [beam("bay_rail", (x+d, -W, f), (x+d, W, f), .12, .16, ALU, .01) for d in (-.42, .42)]; box("equipment", c, s, m, .03); [box("lash", (x+d, y, c.z), (.08, s[1]+.03, s[2]+.03), ALU, .008) for d in (-.42, .42)]; [box("cooling_fin", (x-.28+i*.14, y, c.z+s[2]/2+.06), (.045, s[1]*.8, .14), ALU, .004) for i in range(5)]; bolts([V((x+a*s[0]*.44, y+b*(s[1]/2+.002), c.z+e*s[2]*.4)) for a in (-1, 1) for b in (-1, 1) for e in (-1, 1)], Y_, .022)
for i in range(6): y = -.9+.36*i; z = ZC-H-.02; hose("line", [(-4.7, y, z+.1), (0, y, z), (5, y, z), (10, y, z), (16.56, y, z+.2)], .07 if i in (0, 5) else .045, ALU if i in (0, 5) else CABLE)
for x in X[1:-1]: box("line_clip", (x, 0, ZC-H), (.10, 2.1, .16), STEEL, .01)
for y in (-1.5, 1.5): [box("walk_plate", (X[j]+.995, y, ZC+H+.15), (1.95, .55, .04), GREY, .006) for j in range(6, 10)]; [box("walk_bearer", (x, y, ZC+H+.105), (.12, .55, .10), ALU, .006) for x in X[6:]]; rail((7.6, math.copysign(W, y), ZC+H+.13), (15.0, math.copysign(W, y), ZC+H+.13), (0, y, 3))
# ---------------------------------------------------------------- ore cages: bunks and stakes, as on a log forwarder. Open on top, so a split slab goes straight in
CX = X[1:6]; ZF, YO, ZT = -5.0, 5.8, -.35
for j, x in enumerate(CX):
    beam("bunk", (x, -YO-.15, ZF), (x, YO+.15, ZF), .42, .30, WHITE, .025); [beam("bunk_wear", (x, s*2.25, ZF+.225), (x, s*(YO-.15), ZF+.225), .05, .22, STEEL, .008) for s in (-1, 1)]
    for s in (-1, 1):
        beam("hanger", (x, s*W, ZF+.1), (x, s*W, ZC-H), .24, .28, WHITE, .02); girder("stake", (x, s*YO, ZF+.1), (x, s*(YO+.10), ZT), (.24, .34), (.20, .20), ORANGE if j in (0, 4) else WHITE, X_); box("stake_pocket", (x, s*YO, ZF+.10), (.36, .46, .62), STEEL, .03); bolts([V((x+a, s*(YO+.235), ZF+.1+b)) for a in (-.11, .11) for b in (-.2, .2)], V((0, s, 0)), .028)
    y = 1 if j % 2 else -1; rod("sway_brace", (x, -y*W, ZC-H), (x, y*W, ZF+.12), .06, WHITE)
for j, (a, b) in enumerate(zip(CX, CX[1:])):
    for s in (-1, 1): rod("hanger_brace", (a if j % 2 else b, s*W, ZC-H), (b if j % 2 else a, s*W, ZF+.12), .055, WHITE)
for s in (-1, 1):
    x0, x1 = CX[0]-.0, CX[-1]+.0; e = .0
    for y, z, r in ((YO+.10, ZT, .085), (YO+.05, (ZF+ZT)/2+.1, .055), (W, ZF+.18, .07), (YO, ZF+.18, .07), (W, -2.8, .055)): rod("cage_rail", (x0-.16, s*y, z), (x1+.16, s*y, z), r, ALU)
    for a, b in zip(CX, CX[1:]): A_, B_ = a+.12, b-.12; grid("cage_floor", [(A_, s*W, ZF+.14), (B_, s*W, ZF+.14), (B_, s*YO, ZF+.14), (A_, s*YO, ZF+.14)], .46, .035, STEEL); grid("cage_side", [(a, s*YO, ZF+.14), (b, s*YO, ZF+.14), (b, s*(YO+.1), ZT), (a, s*(YO+.1), ZT)], .46, .035, STEEL)
    for x in (x0, x1): grid("cage_end", [(x, s*W, ZF+.14), (x, s*YO, ZF+.14), (x, s*(YO+.08), ZT-.2), (x, s*W, ZT-.2)], .46, .035, STEEL); rod("end_rail", (x, s*W, ZT-.2), (x, s*(YO+.08), ZT-.2), .07, ALU)
# ---------------------------------------------------------------- wings: two short radiators over the cages. An auk's wings are too small for her, and so are these
def wing(s):
    M = Matrix.Translation((0, s*2.3, ZC+H+.75))@Euler((-s*math.radians(58), 0, 0)).to_matrix().to_4x4(); P = lambda x, z, y=0: M@V((x+SW*z, y*s, z)); SW = .38  # +y: the underside. The leaves sweep back
    def slab(nm, cx, cz, sx, sz, t, m, b=.006, y=0): o = box(nm, (0, 0, 0), (sx, t, sz), m, b); o.data.transform(M@Matrix(((1, 0, SW, 0), (0, 1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)))@Matrix.Translation((cx, s*y, cz))); return o
    for x0, x1, L in ((-3.7, -.2, 5.9), (.1, 3.4, 5.0)):
        cx = (x0+x1)/2; w = x1-x0; slab("rad_core", cx, L/2, w, L, .05, RAD); [slab("rad_fin", x0+w*(i+.5)/7, L/2, .20, L-.3, .12, RAD, .008) for i in range(7)]
        for z in (0, L): rod("rad_header", P(x0-.06, z), P(x1+.06, z), .11, ALU, seg=24)
        for x in (x0, x1): slab("rad_frame", x, L/2, .10, L, .18, ALU, .015)
        slab("rad_spar", cx, L*.56, w, .16, .20, ALU, .015); slab("wing_tip", cx, L+.20, w+.12, .26, .20, BLACK, .03)
        for x in (x0+.55, x1-.55): rod("rad_hinge", P(x-.24, 0), P(x+.24, 0), .17, STEEL, seg=28); strut(P(x, 0), (x, s*W, ZC+H), .08, WHITE)
        xn = min(X, key=lambda q: abs(q-cx-SW*L*.3)); strut(P(cx, L*.56, .16), (xn, s*W, ZC-H), .085, WHITE); slab("rad_clevis", cx, L*.56, .36, .30, .16, STEEL, .02, .16)
        for x in (x0+.25, x1-.25): hose("coolant", [P(x, .0, .05), P(x, -.15, .3), V((x, s*1.95, ZC+H+.35)), V((x, s*1.85, ZC+H+.02))], .045, CABLE)
wing(-1); wing(1)
# ---------------------------------------------------------------- engine block: one fat drum, four bells, so she still steers with one out
E0 = 16.5; rE = 3.3; C = V((0, 0, ZC)); K = 1.55
lathe("aft_drum", [(E0, .3), (E0, rE-.35), (E0+.12, rE), (E0+1.05, rE), (E0+1.06, rE-.025), (E0+1.09, rE), (E0+2.15, rE), (E0+2.16, rE-.025), (E0+2.19, rE), (E0+3.2, rE), (E0+3.4, rE-.22), (E0+3.4, 0)], WHITE, 128, at=C); lathe("aft_band", [(E0+1.09, rE), (E0+1.09, rE+.01), (E0+2.15, rE+.01), (E0+2.15, rE)], BLACK, 128, at=C)
for x in (.22, .95, 2.3, 3.1): bolts([C+V((E0+x, (rE+.006)*math.cos(t), (rE+.006)*math.sin(t))) for t in np.linspace(0, 6.283, 40, endpoint=False)], X_, .024)
for y, z in cor: strut((X[-1], y, z), (E0+.06, y*1.05, ZC+(z-ZC)*1.05), .16, WHITE, None, -X_, .62)
beam("thrust_beam", (X[-1], -W, ZC), (X[-1], W, ZC), .34, .5, WHITE, .03); beam("thrust_beam", (X[-1], 0, ZC-H), (X[-1], 0, ZC+H), .34, .5, WHITE, .03, Y_); rod("thrust_post", (X[-1], 0, ZC), (E0+.1, 0, ZC), .42, STEEL, seg=40)
for y in (-1.5, 1.5):
    for z in (-1.5, 1.5):
        at = V((E0+3.4, y, ZC+z)); f = lambda x: (x-6.6)*K; rr = lambda *p: [(f(x), r*K) for x, r in p]; lathe("thrust_cone", rr((6.6, .74), (6.66, .74), (6.85, .46), (7.02, .40), (7.02, .28)), STEEL, 64, at=at); lathe("chamber", rr((7.0, 0), (7.0, .26), (7.08, .30), (7.4, .30), (7.54, .24), (7.66, .165), (7.74, .16)), NOZ, 48, at=at)
        g = lambda t: .16+.86*math.sin(t*math.pi/2)**.86*(1-.12*t); bell = lambda e: [(7.74+1.9*t, g(t)+e) for t in np.linspace(0, 1, 16)]; lathe("bell", rr(*bell(0), *bell(-.022)[::-1]), NOZ, 64, at=at)
        for t in (.12, .34, .62, .985): x = 7.74+1.9*t; lathe("bell_hoop", rr((x-.02, g(t)-.01), (x-.02, g(t)+.026), (x+.02, g(t)+.026), (x+.02, g(t)-.01)), NOZ, 72, at=at)
        for t in np.linspace(.4, 6.683, 4, endpoint=False): c, s = math.cos(t)*K, math.sin(t)*K; rod("gimbal_actuator", at+V((.05, .62*c, .62*s)), at+V((.78, .47*c, .47*s)), .07, STEEL, seg=14); rod("actuator_rod", at+V((.72, .48*c, .48*s)), at+V((1.05, .29*c, .29*s)), .04, ALU, seg=12); a_ = t+.75; c, s = math.cos(a_)*K, math.sin(a_)*K; hose("prop_line", [at+V((.02, .60*c, .60*s)), at+V((.45, .72*c, .72*s)), at+V((.85, .5*c, .5*s)), at+V((1.05, .27*c, .27*s))], .05, ALU)
for t in np.radians((38, 142, 218, 322)): n = V((0, math.cos(t), math.sin(t))); rcs(C+X_*(E0+2.7)+n*(rE-.01), n)
# stern props: two plain legs that hold the light end up when she is parked. They carry no grip
for s in (-1, 1):
    a, foot = V((X[-2], s*W, ZC-H)), V((16.2, s*5.2, GROUND)); top = foot+Z_*.42; strut(a, top, .15, WHITE); rod("prop_ram", a, a.lerp(top, .5), .20, GREY, seg=28); rod("prop_gland", a.lerp(top, .47), a.lerp(top, .51), .235, STEEL, seg=28); strut((X[-1], s*W, ZC-H), a.lerp(top, .49), .08, WHITE); lathe("prop_foot", [(0, 0), (0, .66), (.06, .76), (.14, .74), (.22, .4), (.32, .24), (.46, .22), (.46, 0)], ALU, 48, Z_, foot)
# ---------------------------------------------------------------- comms and navigation, on the deck where the cab does not shade them
m0 = V((-9.0, 2.0, 3.02)); m1 = m0+V((0, 0, 3.6)); pad(m0, Z_, .5); rod("mast", m0, m1, .08, WHITE); [strut(m0+V(d), m0+V((0, 0, 1.5)), .04, WHITE, Z_, None, .22) for d in ((.8, 0, 0), (-.5, -.55, 0))]; dn = V((-.45, -.35, .85)).normalized(); box("dish_gimbal", m1, (.30, .30, .34), GREY, .03); lathe("dish", [(0, .05), (.07, .32), (.20, .66), (.38, .95), (.39, .95), (.22, .645), (.085, .31), (.025, 0)], WHITE, 72, dn, m1+dn*.14); u = dn.orthogonal().normalized(); [rod("feed_leg", m1+dn*.42+Matrix.Rotation(t, 3, dn)@u*.72, m1+dn*.95+Matrix.Rotation(t, 3, dn)@u*.06, .018, ALU) for t in (0, 2.09, 4.19)]; rod("feed_horn", m1+dn*.88, m1+dn*1.06, .09, GREY)
for i in range(2): p = V((-9.3, -2.0+.5*i, 3.02)); pad(p, Z_, .18); rod("whip", p, p+V((.2, -.1, 2.6+.7*i)), .022, STEEL)
box("star_tracker", (-9.0, -.9, 3.16), (.5, .34, .30), WHITE, .02); rod("tracker_baffle", (-9.0, -.9, 3.28), (-8.85, -.9, 3.72), .11, DARK, .14)
mark("body")
# ---------------------------------------------------------------- propellant: four foil spheres beside the spine, between the cages and the engines
TR = 2.15; TANKS = [V((x, y*(W+TR+.36), ZC)) for x in (8.55, 13.2) for y in (-1, 1)]
def tank(c, seed):
    """Crumpled insulation under straps. The mesh keeps the Heron's 1.22 m radius and the object is scaled, because the game export wraps every foil in a 1.235 m sphere."""
    k = TR/1.22; bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=7, radius=1); d = np.array([v.co for v in bm.verts], np.float32); p = d*TR
    w = p+nz.fbm(p, 2, 3, .5, seed)[:, None]*.12; d1, d2, i = nz.cells(w, 2.8, seed); h = (np.abs(nz.fbm(w, 2.4, 4, .55, seed+3)))*-.034+(i-.5)*.018*np.clip((d2-d1)*3, 0, 1)-.014*np.exp(-((d2-d1)/.05)**2)
    for ax in (0, 2): h = h*(1-np.exp(-(d[:, ax]/.03)**2)*.8)
    p = (p+d*h[:, None])/k
    for v, q in zip(bm.verts, p): v.co = q
    o = add("tank_mli", bm, FOIL, 0, True); o.location = c; o.scale = (k,)*3; s = math.copysign(1, c.y)
    for ax in (X_, Z_): lathe("tank_strap", [(-.065, TR-.03), (-.065, TR+.05), (.065, TR+.05), (.065, TR-.03)], ALU, 96, ax, c)
    for e in (-1, 1):  # two V-struts, each from a boss on the hoop to two truss nodes
        n = V((0, -s*math.cos(.62), e*math.sin(.62))); b = c+n*(TR+.01); lathe("tank_boss", [(-.02, .26), (.06, .26), (.12, .17), (.17, .15), (.17, 0)], STEEL, 32, n, b)
        for xn in sorted((q for q in X if abs(q-c.x) > .4), key=lambda q: abs(q-c.x))[:2]: rod("tank_strut", b+n*.10, (xn, s*W, ZC+e*H), .085, WHITE); q = (V((xn, s*W, ZC+e*H))-b-n*.10).normalized(); rod("strut_sleeve", b+n*.10, b+n*.10+q*.3, .10, STEEL)
    lathe("sump", [(-.16, 0), (-.16, .22), (.10, .30)], ALU, 32, Z_, c-Z_*TR); xm = next((p+q)/2 for p, q in zip(X, X[1:]) if p <= c.x <= q); hose("feed", [c-Z_*(TR+.10), c-Z_*(TR+.45), V((c.x, s*3.0, ZC-H-1.25)), V((xm, s*1.3, ZC-H-.45)), V((xm, s*.90, ZC-H-.02))], .075, ALU)
for i, c in enumerate(TANKS): tank(c, 3+i)
mark("tanks", (10.9, 0, ZC))
# ---------------------------------------------------------------- clamp legs: hip and knee turn on geared drums, the shin is a press that drives the foot into the rock, the talons hook under
LK = 1.25  # legs are drawn at the Heron's part sizes, then built a quarter heavier
def leg(i, x, s, lean):
    d = V((lean, s, 0)).normalized(); ax = d.cross(Z_).normalized(); hip = V((x, s*5.92, .5)); knee = hip+d*2.75+Z_*1.55; foot = V((knee.x, knee.y, .5+(GROUND-.5)/LK))+d*1.0; ank = foot+Z_*.92; sd = 1 if ax.x*lean > 0 else -1; out = ax*sd
    # hip bracket: spreads the pull over the chest's side frame
    box("hip_plate", (x, s*4.95, .50), (2.1, .16, 2.35), STEEL, .03); bolts([V((x+a, s*5.035, .50+b)) for a in (-.92, -.46, 0, .46, .92) for b in (-1.04, 1.04)], V((0, s, 0)), .05); bolts([V((x+a, s*5.035, .50+b)) for a in (-.92, .92) for b in (-.52, 0, .52)], V((0, s, 0)), .05)
    for e in (-1, 1): p = hip+ax*e*.62; girder("hip_cheek", V((p.x, s*4.97, .50)), p+d*.30, (.18, 1.9), (.18, 1.05), GREY, ax)
    joint(hip, ax, .56, 1.62); mark(f"clamp_{i}_base", hip)
    # thigh
    u = (knee-hip).normalized(); n = ax.cross(u); n = n if n.z > 0 else -n; L = (knee-hip).length; P = lambda t, a=0, b=0: hip+u*t+n*a+ax*b
    girder("thigh", P(.10), P(L-.58), (.92, 1.15), (.82, .97), WHITE, ax, .04); [girder("thigh_cap", P(.75, e*(.545), 0), P(L-.62, e*.495, 0), (1.04, .07), (.94, .07), GREY, ax, .012) for e in (-1, 1)]
    girder("thigh_band", P(L-1.52), P(L-1.17), (.915, 1.095), (.90, 1.075), ORANGE, ax, .02)
    for e in (-1, 1): girder("thigh_cover", P(.70, 0, e*.44), P(1.50, 0, e*.42), (.10, .62), (.10, .56), BLACK, ax, .012); bolts([P(t, a, e*.496) for t in (.82, 1.38) for a in (-.23, .23)], ax*e, .028)
    for e in (-1, 1): girder("fork_block", P(L-1.02, 0, e*.47), P(L-.60, 0, e*.47), (.16, .80), (.16, .80), STEEL, ax, .012); girder("fork_cheek", P(L-1.08, 0, e*.61), P(L, 0, e*.61), (.13, .74), (.13, .98), GREY, ax, .02); rod("fork_eye", P(L, 0, e*.545), P(L, 0, e*.675), .54, GREY, seg=40); rod("fork_pin", P(L, 0, e*.60), P(L, 0, e*.73), .26, STEEL, seg=28); bolts([P(L, 0, e*.677)+Matrix.Rotation(t, 3, ax)@(n*.41) for t in np.linspace(0, 6.283, 10, endpoint=False)]+[P(L-.95+q, a, e*.677) for q in (0, .22) for a in (-.24, .24)], ax*e, .03)
    for j, b in enumerate((-.24, 0, .24)): hose("leg_line", [P(.15, .56, b), P(.55, .72, b), P(1.1, .64, b), P(1.9, .62, b), P(L-.6, .62, b), P(L-.05, .50, b)], .05, CABLE if j else ALU)
    [beam("line_strap", P(t, .62, -.36), P(t, .62, .36), .09, .15, ALU, .012, n) for t in (.85, 1.65, 2.35)]
    mark(f"clamp_{i}_upper", hip)
    # shin: outer sleeve of the press
    v = (ank-knee).normalized(); m = ax.cross(v); m = m if m.dot(d) > 0 else -m; LS = (ank-knee).length; Q = lambda t, a=0, b=0: knee+v*t+m*a+ax*b; S = LS*.60
    joint(knee, ax, .50, 1.0); girder("shin", Q(.10), Q(S), (.78, .98), (.70, .78), WHITE, ax, .04); [girder("shin_cap", Q(.7, e*.47), Q(S-.35, e*.41), (.90, .07), (.82, .07), GREY, ax, .012) for e in (-1, 1)]
    girder("shin_collar", Q(S-.32), Q(S+.10), (.92, .98), (.92, .98), BLACK, ax, .03); girder("shin_gland", Q(S+.10), Q(S+.20), (.70, .74), (.62, .66), STEEL, ax, .02); bolts([Q(S-.11+c, a, e*.463) for c in (-.12, .12) for a in (-.36, 0, .36) for e in (-1, 1)], ax, .03)
    girder("shin_band", Q(S-1.25), Q(S-.85), (.775, .915), (.765, .89), ORANGE, ax, .02)
    for e in (-1, 1): girder("shin_cover", Q(.85, 0, e*.38), Q(2.0, 0, e*.365), (.09, .52), (.09, .48), BLACK, ax, .012); bolts([Q(t, a, e*.43) for t in (.95, 1.9) for a in (-.19, .19)], ax*e, .028)
    for j, b in enumerate((-.18, .18)): hose("leg_line", [Q(.05, .46, b), Q(.5, .66, b), Q(1.2, .56, b), Q(S-1.0, .52, b), Q(S-.45, .54, b), Q(S-.2, .44, b)], .05, CABLE)
    for j, b in enumerate((-.18, .18)): box("line_port", Q(S-.2, .47, b), (.18, .18, .18), STEEL, .02)
    [beam("line_strap", Q(t, .53, -.30), Q(t, .53, .30), .09, .15, ALU, .012, m) for t in (.95, 1.9)]
    lm = Q(S-.75, -.62); beam("lamp_bracket", Q(S-.75, -.40), lm, .12, .10, STEEL, .01); lamp(lm+(foot-lm).normalized()*.16, foot-lm, .34); mark(f"clamp_{i}_fore", knee)  # each foot has its own lamp: the crew must see the bite
    # foot: piston, ball, sole with studs, four talons
    rod("shin_piston", Q(S-.9), ank, .25, ALU, seg=36); [rod("shin_guide", Q(S-.6, 0, e*.30), ank+ax*e*.30+Z_*.10, .055, STEEL) for e in (-1, 1)]
    lathe("foot", [(.22, 0), (.22, .92), (.30, 1.02), (.46, 1.02), (.54, .92), (.62, .56), (.80, .46), (1.02, .44), (1.02, 0)], GREY, 64, Z_, foot); lathe("ankle", [(-.12, .52), (.10, .52), (.16, .44), (.16, 0)], STEEL, 48, Z_, ank); lathe("foot_band", [(.31, 1.021), (.31, 1.035), (.45, 1.035), (.45, 1.021)], ORANGE, 64, Z_, foot)
    for t in np.linspace(0, 2*math.pi, 10, endpoint=False): c = foot+V((.68*math.cos(t), .68*math.sin(t), 0)); rod("stud", c+Z_*.24, c-Z_*.06, .10, STEEL, .02, 12)
    for t in range(4):
        r = Matrix.Rotation(math.pi/4+t*math.pi/2, 3, "Z")@d; tn = Z_.cross(r); G = lambda a, z: foot+r*a+Z_*z; a0, a1, a2, a3 = G(.90, .50), G(1.62, .74), G(1.98, .34), G(1.86, -.16)
        [beam("talon_lug", G(.72, .50)+tn*e*.15, G(1.04, .50)+tn*e*.15, .07, .30, GREY, .012) for e in (-1, 1)]; rod("talon_pin", a0-tn*.24, a0+tn*.24, .075, STEEL); girder("talon", a0, a1, (.20, .26), (.20, .28), WHITE, tn, .02); girder("talon", a1-(a1-a0)*.08, a2, (.19, .28), (.17, .24), STEEL, tn, .02); girder("talon_tip", a2+Z_*.05, a3, (.16, .23), (.05, .04), STEEL, tn, .008); ram(G(.50, .98), G(1.42, .86), .075, .55, tn); beam("ram_lug", G(1.40, .66), G(1.42, .88), .10, .16, STEEL, .01, tn)
    mark(f"clamp_{i}_head", ank); S_ = Matrix.Translation(hip)@Matrix.Scale(LK, 4)@Matrix.Translation(-hip); bpy.context.view_layer.update()
    for o in sc.objects:
        if o["grp"].startswith(f"clamp_{i}_"): o.matrix_world = S_@o.matrix_world; o["pivot"] = tuple(S_@V(o["pivot"]))
leg(0, -14.25, -1, -.42); leg(1, -14.25, 1, -.42); leg(2, -7.1, -1, .42); leg(3, -7.1, 1, .42)
# ---------------------------------------------------------------- wedge beam: rides down the masts until the holes are under the wedges, then holds the line
BX, BZ, HW = -19.75, -1.75, 5.75; WY = [-4.8, -2.4, 0, 2.4, 4.8]; girder("wedge_beam", (BX, -HW, BZ), (BX, HW, BZ), (.95, 1.0), (.95, 1.0), WHITE, X_, .04)
for s in (-1, 1): box("beam_end", (BX, s*(HW+.05), BZ), (1.03, .16, 1.08), ORANGE, .02); bolts([V((BX+a, s*(HW+.135), BZ+b)) for a in (-.4, 0, .4) for b in (-.42, .42)], V((0, s, 0)), .035)
beam("header", (BX-.2, -HW, 1.05), (BX-.2, HW, 1.05), .34, .34, WHITE, .03)
for y in (-5.6, -3.6, -1.2, 1.2, 3.6, 5.6): beam("header_post", (BX-.2, y, BZ+.45), (BX-.2, y, 1.0), .26, .24, WHITE, .02, X_); box("post_foot", (BX-.2, y, BZ+.54), (.46, .46, .10), STEEL, .012)
for a, b in ((-5.6, -3.6), (3.6, 5.6)): s = 1 if a > 0 else -1; lo, hi = (a, b) if s > 0 else (b, a); rod("header_brace", (BX-.2, hi, BZ+.6), (BX-.2, lo, .95), .07, WHITE)
for s in (-1, 1):  # carriages: rollers either side of each mast
    y = s*2.4; girder("carriage_arm", (BX+.40, y, BZ+.05), (-18.55, y, BZ+.05), (.62, .86), (.62, 1.5), WHITE, Y_, .03)
    for e in (-1, 1): box("carriage_cheek", (-18.12, y+e*.36, BZ+.05), (1.05, .12, 1.7), GREY, .02); [rod("roller", (-18.24, y+e*.18, BZ+.05+z), (-18.24, y+e*.46, BZ+.05+z), .13, STEEL, seg=24) for z in (-.65, .65)]
    beam("lift_bar", (-18.35, s*2.1, BZ-.45), (-18.35, s*1.15, BZ-.45), .28, .30, GREY, .02); box("lift_eye", (-17.98, s*1.35, BZ-.45), (.85, .30, .28), GREY, .02); rod("lift_rod", (-17.72, s*1.35, BZ-.5), (-17.72, s*1.35, .4), .10, ALU, seg=24); rod("lift_nut", (-17.72, s*1.35, BZ-.66), (-17.72, s*1.35, BZ-.26), .15, STEEL, seg=6)
    rod("feed_tube", (-17.62, s*.75, BZ-.40), (-17.62, s*.75, .3), .045, STEEL); hose("beam_feed", [(-17.62, s*.75, BZ-.36), (-17.62, s*.75, BZ-.75), (-18.4, s*.85, BZ-.7), (-19.0, s*.95, BZ-.2), (BX+.46, s*.95, BZ-.1)], .06, CABLE); box("feed_port", (BX+.50, s*.95, BZ-.1), (.10, .28, .28), STEEL, .015)
beam("lift_tie", (-18.35, -1.2, BZ-.45), (-18.35, 1.2, BZ-.45), .22, .24, GREY, .02)
for y in WY:  # ways, and the fixed tube that feeds oil to each wedge through a sleeve that slides along it
    for e in (-1, 1): box("way", (BX-.62, y+e*.50, -1.2), (.16, .20, 4.9), STEEL, .012); [box("way_block", (BX-.50, y+e*.50, z), (.30, .20, h), GREY, .015) for z, h in ((1.05, .5), (BZ, .95))]; girder("way_gusset", (BX-.42, y+e*.50, BZ-.45), (BX-.50, y+e*.50, -3.5), (.10, .60), (.10, .10), GREY, Y_, .012)
    box("tube_clamp", (BX-.44, y+.78, 1.10), (.36, .17, .22), STEEL, .015); rod("wedge_feed", (BX-.62, y+.78, 1.24), (BX-.62, y+.78, -2.45), .04, ALU, seg=14)
for y in (-3.6, 3.6): beam("lamp_bracket", (BX-.2, y, 1.15), (BX-.32, y, 1.48), .10, .12, STEEL, .01); lamp((BX-.40, y, 1.45), (-.35, 0, -.94), .40)
for y in (-3.6, -1.2, 1.2, 3.6): box("beam_cover", (BX-.485, y, BZ), (.05, .85, .62), BLACK, .012); bolts([V((BX-.512, y+a, BZ+b)) for a in (-.36, 0, .36) for b in (-.25, .25)], -X_, .026)
mark("beam", (BX, 0, BZ))
# ---------------------------------------------------------------- wedges: plug and feathers. The cylinder drives the plug down between two half-round feathers and the rock opens along the row
def wedge(i, y):
    at = V((BX-1.12, y, 0)); z = lambda h: at+Z_*h; rod("wedge_barrel", z(-2.35), z(1.45), .33, WHITE, seg=40); lathe("wedge_cap", [(1.40, .33), (1.40, .42), (1.62, .42), (1.70, .34), (1.70, 0)], STEEL, 40, Z_, at); lathe("wedge_gland", [(-2.62, .20), (-2.62, .36), (-2.55, .43), (-2.28, .43), (-2.28, .32)], STEEL, 40, Z_, at); lathe("wedge_band", [(-.35, .331), (-.35, .345), (.15, .345), (.15, .331)], ORANGE, 40, Z_, at)
    bolts([z(1.705)+V((.27*math.cos(t), .27*math.sin(t), 0)) for t in np.linspace(0, 6.283, 8, endpoint=False)], Z_, .035)
    for h in (.72, -1.05): box("wedge_shoe", (BX-.88, y, h), (.42, 1.34, .55), GREY, .03); [box("shoe_keep", (BX-.645, y+e*.655, h), (.23, .06, .50), STEEL, .012) for e in (-1, 1)]; bolts([V((BX-1.092, y+e*.52, h+q)) for e in (-1, 1) for q in (-.17, .17)], -X_, .035)
    rod("feed_sleeve", (BX-.62, y+.78, -.10), (BX-.62, y+.78, -2.70), .065, GREY, seg=18); rod("feed_gland", (BX-.62, y+.78, .02), (BX-.62, y+.78, -.16), .09, STEEL, seg=18); box("sleeve_arm", (BX-.76, y+.74, -1.05), (.30, .24, .34), STEEL, .015); box("sleeve_port", (BX-.76, y+.76, -.78), (.16, .16, .24), STEEL, .01); hose("wedge_line", [(BX-.80, y+.76, -.70), (BX-.80, y+.77, -.2), (BX-.98, y+.76, .75), (BX-1.10, y+.62, 1.45), (BX-1.12, y+.36, 1.52)], .05, CABLE)
    rod("plug_rod", z(-2.3), z(-3.35), .15, ALU, seg=28); lathe("feather_head", [(-3.50, 0), (-3.50, .30), (-3.42, .34), (-3.20, .34), (-3.14, .24), (-3.14, 0)], STEEL, 40, Z_, at)
    for e in (-1, 1):  # feathers: half rounds with the flat side in
        bm = bmesh.new(); R = []
        for h, r, g in ((-3.45, .235, .05), (-4.75, .235, .10), (-4.95, .17, .11)): R.append([bm.verts.new((at.x+e*(g+max(0., r*math.cos(t)-g)), y+r*math.sin(t)*(1 if r*math.cos(t) > g else 1), h)) for t in np.linspace(-1.35, 1.35, 9)])
        for p, q in zip(R, R[1:]): [bm.faces.new((p[j], p[(j+1) % 9], q[(j+1) % 9], q[j])) for j in range(9)]
        bm.faces.new(R[0]); bm.faces.new(R[-1]); add("feather", bm, STEEL, .008)
    girder("plug", z(-3.4), z(-5.25), (.38, .22), (.30, .05), ALU, Y_, .008); mark(f"wedge_{i}", (at.x, y, BZ))
for i, y in enumerate(WY): wedge(i, y)
bpy.context.view_layer.update(); say("parts", len(sc.objects))
def census():
    """Triangles as the game export counts them: modifiers applied, each foil replaced by its 96 by 48 sphere."""
    dg = bpy.context.evaluated_depsgraph_get(); n = {}; lo, hi = V((1e9,)*3), V((-1e9,)*3); cache = {}
    for o in sc.objects:
        if o.type not in {"MESH", "CURVE"}: continue
        for c in o.bound_box: p = o.matrix_world@V(c); lo = V(map(min, lo, p)); hi = V(map(max, hi, p))
        if o.name.startswith("tank_mli"): t = 9024
        elif o.type == "MESH" and not o.modifiers and o.data.name in cache: t = cache[o.data.name]
        else: me = o.evaluated_get(dg).to_mesh(); t = sum(len(p.vertices)-2 for p in me.polygons); o.evaluated_get(dg).to_mesh_clear(); cache[o.data.name] = t
        g = o["grp"]; e = n.setdefault(g, [0, tuple(round(x, 2) for x in o["pivot"])]); e[0] += t
    return n, lo, hi
if os.environ.get("AUK_POSE"):  # test only, never saved: move the joints and look for gaps
    import json  # {"first part, whose pivot is used+other parts": [axis, degrees, shift]}
    for g, (ax, ang, dv) in json.loads(os.environ["AUK_POSE"]).items():
        pv = V(next(o["pivot"] for o in sc.objects if o["grp"] == g.split("+")[0]))
        for o in sc.objects:
            if o["grp"] in g.split("+"): o.matrix_world = Matrix.Translation(pv+V(dv))@Matrix.Rotation(math.radians(ang), 4, V(ax))@Matrix.Translation(-pv)@o.matrix_world
n, lo, hi = census(); say("bounds", [round(x, 2) for x in lo], [round(x, 2) for x in hi], "length", round(hi.x-lo.x, 2)); say("triangles", sum(v[0] for v in n.values())); [say("  ", g, *v) for g, v in sorted(n.items())]
# ---------------------------------------------------------------- render: one sun, black sky
VIEWS = {"hero": ((-50, -41, 7.5), (-1.6, 0, -.3), 48, (.66, .66, -.36)), "aft": ((46, -37, 15), (2.6, 0, -.4), 46, (-.45, .75, -.48)), "nose": ((-44, -14, -1.2), (-18.2, -.3, -.15), 44, (.55, .70, -.46)), "clamp": ((-29.5, -25, -2.2), (-14.6, -8.2, -2.9), 46, (.50, .80, -.16)), "chase": ((44, -14, 17), (-6, -1, 0), 40, (-.2, .8, -.5))}
w = bpy.data.worlds.new("w"); sc.world = w; next(n for n in w.node_tree.nodes if n.type == "BACKGROUND").inputs[1].default_value = 0
sl = bpy.data.lights.new("sun", "SUN"); sl.energy = 5; sl.angle = math.radians(.24); so = bpy.data.objects.new("sun", sl); sc.collection.objects.link(so); cd = bpy.data.cameras.new("c"); cam = bpy.data.objects.new("c", cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_end = 400
sc.render.engine = "CYCLES"; cp = bpy.context.preferences.addons["cycles"].preferences; cp.compute_device_type = "METAL"; cp.get_devices()
for dv in cp.devices: dv.use = dv.type == "METAL"
sc.cycles.device = "GPU"; sc.cycles.samples = SP; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 6; sc.render.resolution_x, sc.render.resolution_y = 1600, 900; sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
def aim(v): loc, tgt, cd.lens, sun = VIEWS[v]; so.rotation_euler = V(sun).to_track_quat("-Z", "Y").to_euler(); cam.location = loc; cam.rotation_euler = (V(tgt)-V(loc)).to_track_quat("-Z", "Y").to_euler()
many = [] if VIEW == "none" else VIEW.split(",")
for v in many: aim(v); sc.render.filepath = str(PICS/(OUT if len(many) == 1 else f"auk_{v}.png")); bpy.ops.render.render(write_still=True); say("rendered", v)
if not os.environ.get("AUK_POSE"):  # saved last, with sun, camera and Cycles set: the game export bakes and renders with what it finds in the file
    aim("hero"); bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=str(MODELS/"auk.blend"), compress=True); say("saved")
