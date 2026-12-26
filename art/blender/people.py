"""The yard crew and what they work with. The suit is cut at its bearings, so each piece is one rigid shell and the game bends it: hips, chest, head, upper arm, forearm, glove, thigh, shin, boot.
Every piece starts at its own joint and hangs along -Z, the front is +X, left and right share a mesh. One material for all: the second UV says which finish a face has.
blender -b --factory-startup -P art/blender/people.py -- [sheet.png|-] [only,names]   A sheet is a look at them, posed, and exports nothing."""
import pathlib
src = (pathlib.Path(__file__).parent/"yard.py").read_text(); exec(src.split("D = {}\n", 1)[0]); D = {}
PAL = ["white", "grey", "orange", "dark", "foil", "lamp", "steel", "yellow", "deck", "bare", "glass", "red", "block", "radiator", "solar", "hot"]  # the same order as M_kit in tools/build_play.py
def model(f): D[f.__name__] = f; return f
from mathutils import noise as mnoise
import itertools
_nth = itertools.count(1); W_ = random.Random(77)
def wob(p, s): return math.sin(p[0]*31*s+p[2]*23*s+1.3)*.5+math.sin(p[1]*37*s-p[2]*41*s+p[0]*13*s)*.35+math.sin(p[2]*67*s+p[1]*19*s+4)*.25
PRESS = []  # where something hard lies on the cloth, it lies flat: (from z, to z, half angle about +X, how far to die out in m)
def loft(b, rings, mat, n=28, fold=0, cap=(True, True), axis=None, sq=2.0):  # rings of (z, half x, half y, x offset, y offset): a soft shell drawn over them. fold: how much the cloth creases
    M = axis or Matrix(); vs = []; k = b.slot(mat)
    if fold:  # cloth: enough rings to carry creases, that run round the limb on a slant, fork, and die out, deepest where it bends
        rings = [(*r, 0, 0, 0)[:5] for r in rings]; n = max(n, 40); fine = [rings[0]]; seed_ = next(_nth)*3.7; z_, zz = rings[0][0], rings[-1][0]; L_ = abs(zz-z_)
        for p, q in zip(rings, rings[1:]): m_ = max(1, round(abs(q[0]-p[0])/.0125)); fine += [tuple(a+(c-a)*(j/m_) for a, c in zip(p, q)) for j in range(1, m_+1)]
        rings = fine
        def crease(p, a):
            s_ = abs(p.z-z_); q1 = mnoise.noise(V((p.x*4.2+seed_, p.y*4.2, p.z*5))); q2 = mnoise.noise(V((p.x*9, p.y*9+seed_, p.z*11))); ph = s_/.054+.75*math.sin(a+seed_)+.42*math.sin(2*a-seed_)+1.1*q1; w_ = max(0, min(1, .5+1.4*mnoise.noise(V((p.x*4, p.y*4-seed_, p.z*4))))); w_ = w_*w_*(3-2*w_); end = max(0, min(1, s_/.020, (L_-s_)/.020)); end = end*end*(3-2*end)
            for z0, z1, h_, d_ in PRESS: u = max(0, min(1, max(z0-p.z, p.z-z1, (abs((a+math.pi) % math.tau-math.pi)-h_)*.09)/d_)); end *= u*u*(3-2*u)
            return fold*end*(2.0*w_*((.5+.5*math.cos(math.tau*ph))**2.2-.30)+1.0*q2+.5*math.sin(3*a+seed_+s_*9))
    for r in rings:
        z, rx, ry, ox, oy = (*r, 0, 0, 0)[:5]; row = []
        for i in range(n):
            a = i/n*math.tau; c, s = math.cos(a), math.sin(a); e = 2/sq; p = V((ox+math.copysign(abs(c)**e, c)*rx, oy+math.copysign(abs(s)**e, s)*ry, z))
            if fold: p += V((c, s, 0))*crease(p, a)
            row.append(b.bm.verts.new(M @ p))
        vs.append(row)
    def face(q): f = b.bm.faces.new(q); f.material_index = k; f.smooth = True; return f
    for p, q in zip(vs, vs[1:]):
        for i in range(n): face((p[i], p[(i+1) % n], q[(i+1) % n], q[i]))
    if cap[0]: face(vs[0][::-1]).smooth = False
    if cap[1]: face(vs[-1]).smooth = False
def sleeve(b, z0, z1, r0, r1, mat="white", n=9, puff=.008, fold=.0068):  # cloth between two bearings, full in the middle
    R_ = []
    for i in range(n+1): t = i/n; r = r0+(r1-r0)*t+puff*math.sin(t*math.pi); R_.append((z0+(z1-z0)*t, r, r))
    loft(b, R_, mat, 20, fold, (False, False))
def pleat(b, z0, z1, r, mat="white", n=4, d=.010):  # the gathers at an elbow or a knee
    R_ = []
    for i in range(n*4+1): t = i/(n*4); q = r+d*(math.cos(t*n*math.tau)*.5-.5); R_.append((z0+(z1-z0)*t, q, q))
    loft(b, R_, mat, 20, .0036, (False, False))
def knob(b, c, r, mat): loft(b, [(-r*.9, r*.45, r*.45), (-r*.45, r*.9, r*.9), (r*.45, r*.9, r*.9), (r*.9, r*.45, r*.45)], mat, 8, axis=Matrix.Translation(c))
def pad(b, z0, z1, r0, r1, w):  # a moulded knee pad: follows the leg, thick in the middle, its edge rolled under
    k = b.slot("grey"); n, m = 16, 12; vs = []
    for i in range(n+1):
        row = []
        for j in range(m+1): u, v = i/n*2-1, j/m*2-1; q = 1-.10*v**6; e = max(0, 1-max(abs(u), abs(v))**6); R = r0+(r1-r0)*(j/m)-.012+.030*e**.5+.004*(1-v*v)*(1-u*u); a = u*w*q; z = z0+(z1-z0)*(.5+.5*v*(1-.05*u**6)); row.append(b.bm.verts.new((R*math.cos(a), R*math.sin(a), z)))
        vs.append(row)
    for p, q in zip(vs, vs[1:]):
        for j in range(m): f = b.bm.faces.new((p[j], p[j+1], q[j+1], q[j])); f.material_index = k; f.smooth = True
def ring(b, z, h, r, mat="grey", ry=1): loft(b, [(z-h/2, r*.965, r*.965*ry), (z-h*.38, r, r*ry), (z+h*.38, r, r*ry), (z+h/2, r*.965, r*.965*ry)], mat, 24)
def curve(b, pts, r, mat, n=8, steps=4):  # a hose: smooth through its points
    P = [V(p) for p in pts]; Q = []
    for i in range(len(P)-1):
        a, c, d, e = P[max(0, i-1)], P[i], P[i+1], P[min(len(P)-1, i+2)]
        for j in range(steps): t = j/steps; Q.append(.5*((2*c)+(d-a)*t+(2*a-5*c+4*d-e)*t*t+(3*c-a-3*d+e)*t*t*t))
    Q.append(P[-1])
    for a, c in zip(Q, Q[1:]): b.cyl(a, c, r, mat, n=n, cap=False)
@model
def CrewHips(b):  # origin: the middle of the pelvis
    loft(b, [(-.155, .070, .085), (-.135, .105, .125), (-.09, .135, .165), (-.03, .150, .188), (.04, .150, .186), (.10, .146, .176), (.125, .140, .168)], "white", 36, .0075, (True, False), sq=2.2)
    ring(b, .118, .034, .158, "grey", 1.14); ring(b, .088, .02, .160, "orange", 1.16)
    for k in (-1, 1): b.box((.02, k*.178, .085), (.05, .018, .045), "steel", .006); b.cyl((.02, k*.187, .075), (.02, k*.197, .075), .017, "steel", n=14)  # where the tether clips on
    b.box((.02, -.205, .0), (.10, .055, .13), "dark", .015); b.cyl((.03, -.215, .03), (.03, -.215, .13), .012, "steel", n=10); b.cyl((-.01, -.215, .03), (-.01, -.215, .11), .010, "orange", n=10)  # tool pouch
@model
def CrewChest(b):  # origin: the waist bearing
    loft(b, [(0, .138, .166), (.03, .146, .178), (.09, .152, .192), (.17, .160, .212, .004), (.25, .164, .226, .004), (.32, .156, .222, .002), (.375, .140, .196), (.415, .122, .156), (.44, .112, .128)], "white", 44, .0070, (True, True), sq=2.35)
    ring(b, .455, .04, .138, "grey"); ring(b, .432, .02, .146, "steel")
    for k in (-1, 1): b.cyl((0, k*.185, .335), (0, k*.236, .322), .092, "grey", n=30)  # shoulder bearings
    b.box((.176, 0, .19), (.085, .205, .145), "grey", .018); b.box((.222, .052, .222), (.008, .062, .036), "lamp", 0); b.cyl((.215, -.045, .225), (.234, -.045, .225), .019, "orange", n=18); b.cyl((.215, -.045, .165), (.231, -.045, .165), .012, "steel", n=12)  # the box on the chest that runs the suit
    for i in range(3): b.box((.221, .078-i*.028, .165), (.012, .016, .03), "dark", .003)
    b.box((-.235, 0, .225), (.165, .36, .56), "white", .055); b.box((-.235, 0, .515), (.115, .27, .05), "grey", .02); b.box((-.321, 0, .30), (.010, .25, .24), "grey", .004); b.box((-.321, 0, .075), (.012, .25, .055), "orange", .004)
    for i in range(6): b.box((-.327, 0, .215+i*.032), (.006, .20, .008), "dark", 0)
    for k in (-1, 1):
        loft(b, [(.0, .046, .046), (.02, .052, .052), (.36, .052, .052), (.385, .04, .04), (.40, .018, .018)], "steel", 20, 0, axis=Matrix.Translation((-.245, k*.205, .02))); curve(b, [(-.18, k*.12, .47), (-.06, k*.205, .435), (.07, k*.175, .36), (.165, k*.085, .262)], .0145, "grey"); b.box((-.02, k*.172, .395), (.13, .035, .012), "grey", .004)
    b.cyl((-.27, .10, .54), (-.27, .10, .70), .004, "dark", n=6); b.ball((-.27, .10, .70), .009, "red")
@model
def CrewHead(b):  # origin: the neck ring. A clear bubble with a sun shade over it, and a hard hood round that
    C_ = V((.012, 0, .150)); b.ball(C_, .150, "foil", (1.0, .97, 1.02)); n = 40; S_ = []; k = b.slot("white"); kr = b.slot("grey")
    for j in range(15):  # rings round the X axis, from the lip of the hood to the back of the head
        row = []
        for i in range(n):
            a = i/n*math.tau; y, z = math.cos(a), math.sin(a); lip = math.radians(60+7*y*y-6*z); t = max(0, (j-2)/12); ph = lip+(math.pi*.985-lip)*t; r = [.149, .168, .176][min(j, 2)]
            d = V((math.cos(ph), math.sin(ph)*y*.97, math.sin(ph)*z*1.03)); row.append(b.bm.verts.new(C_+d*r))
        S_.append(row)
    for j, (p, q) in enumerate(zip(S_, S_[1:])):
        for i in range(n): f = b.bm.faces.new((p[i], p[(i+1) % n], q[(i+1) % n], q[i])); f.material_index = kr if j < 2 else k; f.smooth = True
    f = b.bm.faces.new(S_[-1]); f.material_index = k; f.smooth = True
    ring(b, .008, .03, .134, "steel"); b.box((-.02, 0, .330), (.13, .055, .022), "grey", .009); b.box((.045, 0, .338), (.03, .035, .03), "dark", .008)
    for s in (-1, 1): b.cyl((.03, s*.158, .235), (.115, s*.158, .235), .027, "dark", n=18); b.cyl((.115, s*.158, .235), (.119, s*.158, .235), .022, "lamp", n=18); b.box((.03, s*.150, .205), (.05, .02, .05), "grey", .005)
@model
def CrewArm(b):  # shoulder to elbow, 30 cm
    b.ball((0, 0, 0), .094, "white"); sleeve(b, .02, -.19, .093, .074); ring(b, -.095, .034, .0995, "orange"); ring(b, -.200, .028, .084, "grey"); pleat(b, -.212, -.30, .073, n=4); b.ball((0, 0, -.30), .070, "white")
@model
def CrewFore(b):  # elbow to wrist, 27 cm
    pleat(b, .0, -.055, .072, n=3); sleeve(b, -.05, -.20, .072, .057, n=7); b.box((.058, 0, -.13), (.016, .062, .10), "grey", .005); b.box((.067, .0, -.13), (.004, .046, .07), "glass", 0); ring(b, -.212, .026, .068, "steel"); ring(b, -.238, .022, .064, "orange"); sleeve(b, -.245, -.275, .056, .048, "dark", 3, .002)
@model
def CrewHand(b):  # a glove closed round a bar that runs along Y, 9 cm below the wrist
    bm = bmesh.new()
    def cap(a, c, r0, r1):
        a, c = V(a), V(c); g = bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=r0, radius2=r1, depth=(c-a).length)["verts"]; bmesh.ops.transform(bm, matrix=Matrix.Translation((a+c)/2)@(c-a).to_track_quat("Z", "Y").to_matrix().to_4x4(), verts=g)
        for p, r in ((a, r0), (c, r1)): bmesh.ops.translate(bm, vec=p, verts=bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=r)["verts"])
    for y in (-.022, 0, .022): cap((0, y*.75, .004), (.004, y, -.050), .031, .029); cap((.004, y, -.050), (.010, y*1.15, -.088), .028, .021)
    for i in range(4):
        y = (i-1.5)*.0245; l = (.94, 1.03, 1.0, .88)[i]; P_ = [(.016, y, -.084), (.017, y*1.03, -.084-.036*l), (-.012, y*1.02, -.084-.054*l), (-.040, y*.98, -.084-.030*l)]; r = (.0146, .0150, .0146, .0134)[i]
        cap(P_[0], P_[1], r*1.04, r); cap(P_[1], P_[2], r, r*.97); cap(P_[2], P_[3], r*.97, r*.88); cap(V(P_[0]).lerp(V(P_[1]), .46), V(P_[0]).lerp(V(P_[1]), .54), r*1.13, r*1.13)  # a gather of cloth over the finger bone
    cap((-.006, .034, -.030), (-.026, .052, -.066), .021, .0175); cap((-.026, .052, -.066), (-.045, .036, -.098), .0170, .0145)
    me = bpy.data.meshes.new("g"); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new("g", me); bpy.context.scene.collection.objects.link(o); z = o.modifiers.new("r", "REMESH"); z.mode = "VOXEL"; z.voxel_size = .0034; z = o.modifiers.new("s", "SMOOTH"); z.iterations = 5; z = o.modifiers.new("d", "DECIMATE"); z.ratio = .30
    m2 = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o); vs = [b.bm.verts.new(v.co+v.normal*.0011*mnoise.noise(v.co*95)) for v in m2.vertices]; kd, kw = b.slot("dark"), b.slot("white")
    for p in m2.polygons: f = b.bm.faces.new([vs[i] for i in p.vertices]); c = p.center; f.material_index = kd if c.z < -.094 and c.x < .004 or c.x < -.020 and c.z < -.02 or p.normal.x < -.55 and c.z < -.012 else kw; f.smooth = True  # rubber where it grips, cloth over the back
    ring(b, -.006, .016, .0435, "grey"); b.box((.0325, 0, -.046), (.006, .046, .014), "grey", .002)  # the strap that keeps the palm from ballooning
@model
def CrewThigh(b):  # hip to knee, 43 cm
    b.ball((0, 0, 0), .112, "white", (1.02, .95, 1)); sleeve(b, .02, -.30, .114, .090, n=11, puff=.012, fold=.0058); ring(b, -.12, .036, .1265, "orange"); ring(b, -.31, .03, .099, "grey"); pleat(b, -.325, -.43, .089, n=4, d=.009); b.ball((0, 0, -.43), .085, "white")
@model
def CrewShin(b):  # knee to ankle, 42 cm
    pleat(b, 0, -.06, .087, n=2, d=.009); PRESS[:] = [(-.150, .0, .95, .022), (-.058, -.036, 9, .012), (-.124, -.102, 9, .012)]; sleeve(b, -.055, -.33, .087, .073, n=9, puff=.012, fold=.0068); PRESS.clear(); ring(b, -.047, .022, .0935, "dark"); ring(b, -.113, .022, .1005, "dark"); pad(b, -.012, -.146, .098, .104, .92); ring(b, -.345, .03, .082, "grey"); pleat(b, -.36, -.42, .070, n=2)
@model
def CrewBoot(b):  # ankle to sole, 11 cm, with the magnet plate that holds it down
    loft(b, [(.02, .070, .070, -.01), (-.02, .074, .070, -.008), (-.055, .085, .066, .002)], "white", 24, .003, (False, False)); loft(b, [(-.105, .012, .040, .062), (-.095, .035, .054, .055), (-.05, .044, .058, .050), (.02, .046, .055, .048), (.09, .036, .058, .060), (.15, .028, .054, .068), (.178, .018, .040, .076), (.186, .008, .024, .080)], "white", 24, .002, axis=Matrix.Rotation(math.pi/2, 4, "Y"), sq=2.6)
    b.box((.038, 0, -.098), (.29, .112, .024), "dark", .010); b.box((.10, 0, -.112), (.11, .08, .008), "steel", .002); b.box((-.06, 0, -.112), (.07, .08, .008), "steel", .002); b.box((.055, 0, -.028), (.035, .125, .02), "grey", .006)
# ---- tools and fixtures
@model
def CrewBar(b):  # a long steel bar for keeping ore moving. Runs along +Y from the lower hand
    b.cyl((0, -.35, 0), (0, 3.4, 0), .017, "steel", n=12); b.cyl((0, -.12, 0), (0, .12, 0), .021, "orange", n=12); b.cyl((0, .55, 0), (0, .8, 0), .021, "orange", n=12); b.box((0, 3.44, -.03), (.26, .03, .14), "steel", .008); b.cyl((0, -.37, 0), (0, -.33, 0), .024, "dark", n=12)
@model
def WorkLamp(b):  # a stand on a magnet foot, two heads, for whoever is working in shadow. Shines along +X
    b.cyl((0, 0, 0), (0, 0, .05), .30, "dark", n=24); b.cyl((0, 0, .05), (0, 0, 2.7), .035, "yellow", n=12); b.box((0, 0, .5), (.16, .26, .34), "grey", .03); b.cyl((0, -.42, 2.62), (0, .42, 2.62), .028, "steel", n=10)
    for k in (-1, 1):
        b.box((.03, k*.30, 2.66), (.12, .34, .24), "dark", .025); b.box((.093, k*.30, 2.66), (.012, .28, .18), "lamp", 0)
        for j in range(-2, 3): b.box((-.045, k*.30+j*.05, 2.66), (.05, .012, .22), "dark", 0)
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
    b.cyl((0, 0, .1), (0, 0, -.55), .24, "steel", n=24); b.box((0, 0, -.62), (.9, .5, .28), "orange", .05); loft(b, [(-.80, .60, .72), (-1.3, .66, .78), (-1.75, .50, .74), (-2.02, .16, .68), (-2.06, .06, .66)], "grey", 36, 0, (True, True), sq=3.6)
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
@model
def Console(b):  # where the loader is driven from: two sticks and a screen. The driver stands on its -X side
    b.box((0, 0, .06), (.7, .9, .12), "grey", .03); b.cyl((.1, 0, .1), (.1, 0, .95), .09, "white", n=18); b.box((.06, 0, 1.02), (.30, .78, .16), "white", .03); b.box((.16, 0, 1.24), (.05, .52, .34), "dark", .012); b.box((.133, 0, 1.25), (.006, .46, .28), "glass", 0)
    for i in range(3): b.box((.128, -.12+i*.12, 1.20+.03*(i % 2)), (.004, .07, .012), "lamp", 0)
    for k in (-1, 1): b.cyl((-.05, k*.26, 1.08), (-.07, k*.26, 1.24), .014, "steel", n=10); b.cyl((-.07, k*.26-.055, 1.24), (-.07, k*.26+.055, 1.24), .017, "dark", n=10)
@model
def Valve(b):  # the hand wheel on the propellant riser, and its gauge. The wheel faces -X, 1.25 m up. The hose hangs through the place where the other hand holds it, (-.42, -.36, 1.04), then runs along the deck to a coupling and a pipe that goes in under the ship
    b.cyl((0, 0, 0), (0, 0, 1.0), .07, "steel", n=14); b.box((.02, 0, 1.25), (.30, .30, .46), "white", .04); b.cyl((-.12, 0, 1.25), (-.34, 0, 1.25), .035, "steel", n=12); b.cyl((-.135, 0, 1.62), (-.19, 0, 1.62), .10, "dark", n=24); b.cyl((-.19, 0, 1.62), (-.193, 0, 1.62), .085, "lamp", n=24); b.box((.02, 0, 1.56), (.2, .1, .2), "grey", .02)
    b.cyl((0, 0, 0), (0, 0, .03), .17, "steel", n=24); b.cyl((0, -.13, 1.14), (0, -.21, 1.14), .040, "steel", n=14); b.cyl((0, -.17, 1.14), (0, -.19, 1.14), .052, "bare", n=6)
    curve(b, [(0, -.20, 1.14), (-.07, -.29, 1.17), (-.24, -.28, 1.20), (-.36, -.305, 1.13), (-.42, -.36, 1.04), (-.48, -.415, .95), (-.52, -.56, .62), (-.38, -.84, .22), (-.02, -1.12, .06), (.50, -1.34, .045), (1.02, -1.45, .09)], .027, "dark", n=12, steps=6)
    b.cyl((.98, -1.45, .09), (1.12, -1.45, .09), .042, "steel", n=16); b.cyl((1.12, -1.45, .09), (1.17, -1.45, .09), .062, "bare", n=6); b.box((1.26, -1.45, .075), (.20, .20, .15), "grey", .02); b.cyl((1.26, -1.45, .15), (1.26, -1.45, .20), .02, "steel", n=10); b.box((1.26, -1.40, .205), (.03, .16, .014), "orange", .004)
    b.cyl((1.36, -1.45, .09), (4.4, -1.45, .09), .036, "bare", n=14); [b.box((x, -1.45, .055), (.05, .15, .11), "steel", .008) for x in (1.8, 2.8, 3.8)]; b.box((4.5, -1.45, .06), (.3, .3, .12), "grey", .02)
@model
def CrewFit(b):  # a coupling in the deck for whoever kneels at it: a flange, a clamp ring with two ears to hold, a short pipe. The front is +X, away from the hands
    b.cyl((0, 0, 0), (0, 0, .025), .15, "steel", n=28); [b.cyl((math.cos(i/6*math.tau)*.125, math.sin(i/6*math.tau)*.125, .02), (math.cos(i/6*math.tau)*.125, math.sin(i/6*math.tau)*.125, .04), .013, "bare", n=6) for i in range(6)]
    b.cyl((0, 0, .02), (0, 0, .15), .062, "grey", n=24); b.cyl((0, 0, .15), (0, 0, .19), .078, "steel", n=24); b.cyl((0, -.20, .165), (0, .20, .165), .017, "orange", n=12); b.cyl((0, 0, .11), (.42, 0, .11), .034, "bare", n=16); b.cyl((.42, 0, .11), (.42, 0, 0), .034, "bare", n=16); b.cyl((.20, 0, .11), (.24, 0, .11), .048, "steel", n=6)
@model
def CrewPost(b):  # a control post, 1.1 m: a box of switches on a stand with a grab bar at -X, for whoever runs a winch or a hoist
    b.box((0, 0, .015), (.34, .34, .03), "steel", .006); b.cyl((0, 0, .03), (0, 0, .86), .032, "grey", n=16); b.box((.02, 0, .98), (.16, .34, .26), "grey", .02); b.box((-.063, 0, 1.0), (.008, .28, .16), "dark", .002)
    for k in range(3): b.cyl((-.066, -.09+k*.09, 1.03), (-.086, -.09+k*.09, 1.03), .016, ("orange", "steel", "steel")[k], n=14)
    b.box((-.07, 0, .955), (.012, .18, .03), "lamp", .002)
    for k in (-1, 1): b.cyl((-.05, k*.15, 1.08), (-.14, k*.15, 1.08), .010, "steel", n=10)
    b.cyl((-.14, -.17, 1.08), (-.14, .17, 1.08), .016, "steel", n=12); curve(b, [(.09, 0, .92), (.17, .02, .80), (.13, .05, .40), (.18, .10, .06), (.42, .16, .02), (.70, .12, .02)], .013, "dark", n=8, steps=5)
@model
def Wheel(b):  # the wheel itself, turning about X
    for i in range(28): a, c = i/28*math.tau, (i+1)/28*math.tau; b.cyl((0, math.cos(a)*.24, math.sin(a)*.24), (0, math.cos(c)*.24, math.sin(c)*.24), .020, "orange", n=8)
    for i in range(3): a = i/3*math.tau; b.cyl((0, 0, 0), (0, math.cos(a)*.24, math.sin(a)*.24), .014, "steel", n=8)
    b.cyl((-.03, 0, 0), (.03, 0, 0), .05, "steel", n=16)
@model
def Cart(b):  # tools on magnet skids, with a handle at -X and a lamp to look at the hull with
    for k in (-1, 1): b.box((0, k*.34, .05), (1.15, .09, .10), "dark", .02); b.cyl((-.55, k*.30, .3), (-.78, k*.30, 1.08), .020, "steel", n=10)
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
        for y in (-.36, .36): loft(b, [(.14, .10, .10), (.20, .26, .26), (.30, .33, .33), (1.10, .33, .33), (1.20, .26, .26), (1.26, .10, .10)], "orange", 26, 0, axis=Matrix.Translation((x, y, 0))); b.cyl((x, y, 1.26), (x, y, 1.36), .05, "steel", n=12)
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
CLOTH = {"Crew"+x for x in ("Hips", "Chest", "Arm", "Fore", "Hand", "Thigh", "Shin", "Boot")}  # their white is cloth; on the hood and on everything else it is paint
LOOK = bool(A) and A[0] != "-"; O_ = {}; kit = bpy.data.materials.new("Y_kit")
for n, f in D.items():
    if ONLY and n not in ONLY: continue
    b = B(); f(b); names = list(b.m); o = b.done("SM_"+n); me = o.data; O_[n] = o; print("LOG", n, sum(len(p.vertices)-2 for p in me.polygons), "triangles"); o.hide_render = True
    if LOOK: continue
    q = me.uv_layers.new(name="Kit"); me.uv_layers[0].active = True
    for p in me.polygons:
        for l in p.loop_indices: q.data[l].uv = ((PAL.index(names[p.material_index])+.5)/16, .9 if n in CLOTH and names[p.material_index] == "white" else .5)
    o.hide_render = False; [x.select_set(False) for x in bpy.data.objects]; o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.bake(type="AO", target="VERTEX_COLORS"); o.hide_render = True
    for p in me.polygons: p.material_index = 0
    me.materials.clear(); me.materials.append(kit); bpy.ops.export_scene.fbx(filepath=str(OUT/f"SM_{n}.fbx"), use_selection=True, mesh_smooth_type="FACE", colors_type="LINEAR", axis_forward="-Z", axis_up="Y", bake_anim=False, path_mode="STRIP")
if LOOK:
    def put(n, M): o = O_[n].copy(); o.matrix_world = M; o.hide_render = False; sc.collection.objects.link(o); return o
    def Ry(a): return Matrix.Rotation(a, 4, "Y")
    def Tr(*p): return Matrix.Translation(p)
    def person(M, lean, arms, legs, look=0):
        H = M @ Tr(0, 0, .98); put("CrewHips", H); C2 = H @ Tr(0, 0, .13) @ Ry(lean); put("CrewChest", C2); put("CrewHead", C2 @ Tr(0, 0, .47) @ Matrix.Rotation(look, 4, "Z"))
        for k, (a, e, out) in zip((-1, 1), arms): U = C2 @ Tr(0, k*.262, .325) @ Matrix.Rotation(k*out, 4, "X") @ Ry(-a); put("CrewArm", U); L_ = U @ Tr(0, 0, -.30) @ Ry(-e); put("CrewFore", L_); put("CrewHand", L_ @ Tr(0, 0, -.275))
        for k, (a, e) in zip((-1, 1), legs): U = H @ Tr(0, k*.105, -.05) @ Ry(-a); put("CrewThigh", U); L_ = U @ Tr(0, 0, -.43) @ Ry(e); put("CrewShin", L_); put("CrewBoot", L_ @ Tr(0, 0, -.42) @ Ry(a-e))
    if "CrewHips" in O_:
        person(Matrix.Rotation(-.9, 4, "Z"), .25, ((.9, .7, .15), (.6, 1.0, .1)), ((.35, .5), (-.1, .15)), .3); person(Tr(1.3, .3, 0) @ Matrix.Rotation(1.9, 4, "Z"), .05, ((.2, .3, .1), (1.3, .3, .1)), ((0, 0), (0.1, .1)))
    c = V((.6, 0, 1.0)); cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 70; d = V((.25, -1, .12)).normalized(); cam.location = c+d*6.2; cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    if "CrewHips" not in O_:
        x = 0
        for n, o in O_.items(): o.hide_render = False; w = max(o.dimensions.x, o.dimensions.y); x += w/2+.6; o.location = (x, 0, 0); x += w/2+.6
        cam.data.type = "ORTHO"; cam.data.ortho_scale = x+1; d = V((.3, -1, .45)).normalized(); cam.location = V((x/2, 0, 3))+d*90; cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler(); cam.data.clip_end = 400
    s = bpy.data.objects.new("s", bpy.data.lights.new("s", "SUN")); s.data.energy = 4.5; s.data.angle = .01; s.rotation_euler = (.7, .35, .5); sc.collection.objects.link(s); sc.world.color = (.012, .012, .014); sc.view_settings.view_transform = "AgX"; sc.render.resolution_x = 1500; sc.render.resolution_y = 1000; sc.cycles.samples = 40; sc.render.filepath = A[0]; bpy.ops.render.render(write_still=True)
