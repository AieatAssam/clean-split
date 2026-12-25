"""The five Works, as far as they can be seen from Yard 3: one mesh for each thing a stage adds. Metres, one material, the finish picked by the second UV as in people.py.
blender -b --factory-startup -P art/blender/works.py -- [sheet.png|-] [only,names]   A sheet is a look at them and exports nothing.
Budget: 12,000 triangles for the largest, 20,000 for the pit's collar and its winch, 80,000 for the cold plant and 50,000 for its frost, which the camera goes up to, lighter copies are made on import. They are seen from 300 to 700 m, where a pixel is 15 to 30 cm: nothing thinner than that unless it can be lost without a flicker."""
import pathlib, random
from mathutils import noise
KEEP = (pathlib.Path(__file__).parent/"people.py").read_text(); exec(KEEP.split("@model\n", 1)[0]); D = {}
def cyl(s, a, b, r, mat="white", r2=None, n=28, cap=True):  # the same cylinder as in yard.py, made directly: these meshes have thousands of struts, and the operator walks the whole mesh for each
    a, b = V(a), V(b); q = (b-a).to_track_quat("Z", "Y"); r2 = r if r2 is None else r2; k = s.slot(mat); N = s.bm.verts.new; c = [(math.cos(i/n*math.tau), math.sin(i/n*math.tau)) for i in range(n)]
    p, t = [N(a+q @ V((x*r, y*r, 0))) for x, y in c], [N(b+q @ V((x*r2, y*r2, 0))) for x, y in c]
    for i in range(n): f = s.bm.faces.new((p[i], p[(i+1) % n], t[(i+1) % n], t[i])); f.material_index = k; f.smooth = True
    if cap: s.bm.faces.new(p[::-1]).material_index = k; s.bm.faces.new(t).material_index = k
old_box = B.box
def box(s, c, d, mat="white", bev=.06, rot=None):
    if bev and min(d) > bev*2.2: return old_box(s, c, d, mat, bev, rot)
    M = Matrix.Translation(c) @ (rot.to_matrix().to_4x4() if rot else Matrix()) @ Matrix.Diagonal((*d, 1)); v = [s.bm.verts.new(M @ V((x, y, z))) for x in (-.5, .5) for y in (-.5, .5) for z in (-.5, .5)]; k = s.slot(mat)
    for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)): s.bm.faces.new([v[i] for i in f]).material_index = k
B.cyl = cyl; B.box = box
TONE = dict(lag=("white", .9, .42), pale=("white", .5, .60))  # two more finishes out of the white: cloth lagging and duller paint. Which row, cloth or paint, and how far the baked shade is taken down
for n_ in TONE: MAT[n_] = MAT["white"].copy(); MAT[n_].name = "Y_"+n_
def tone(me, names):
    c = me.color_attributes["AO"].data
    for p in me.polygons:
        if (k := TONE.get(names[p.material_index])):
            for l in p.loop_indices: r, g, z, _ = c[l].color; c[l].color = (r*k[2], g*k[2], z*k[2], 1)
def truss(b, p, q, w, bays, mat="grey", t=.10, up=(0, 0, 1)):  # a square lattice beam: four chords, a frame at each joint, one diagonal a bay
    p, q = V(p), V(q); d = (q-p).normalized(); s = d.cross(V(up)); s = (s if s.length > .1 else d.cross(V((1, 0, 0)))).normalized(); u_ = s.cross(d); c = [(s*i+u_*j)*w/2 for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for k in c: b.cyl(p+k, q+k, t, mat, n=6)
    for i in range(bays+1):
        m = p.lerp(q, i/bays)
        for k in range(4):
            b.cyl(m+c[k], m+c[(k+1) % 4], t*.6, mat, n=5, cap=False)
            if i < bays: n_ = p.lerp(q, (i+1)/bays); j = (k+i) % 2; b.cyl(m+c[(k+j) % 4], n_+c[(k+1-j) % 4], t*.5, "steel", n=5, cap=False)
def shell(b, rings, mat, inner=None, t=.12, n=36):  # an open horn, nozzle or dish: (x, y, z, r) along z, with a wall that has two sides
    N = b.bm.verts.new; prof = [(z, r) for z, r in rings]+[(z, r-t) for z, r in rings[::-1]]; k0, k1 = b.slot(mat), b.slot(inner or mat); R_ = [[N((math.cos(i/n*math.tau)*r, math.sin(i/n*math.tau)*r, z)) for i in range(n)] for z, r in prof]; m = len(rings)
    fs = []
    for j in range(len(prof)):
        p, q = R_[j], R_[(j+1) % len(prof)]
        for i in range(n): f = b.bm.faces.new((p[i], p[(i+1) % n], q[(i+1) % n], q[i])); f.material_index = k1 if j >= m-1 else k0; f.smooth = j != m-1 and j != len(prof)-1; fs.append(f)
    return [v for r in R_ for v in r]
def move(b, vs, M): bmesh.ops.transform(b.bm, matrix=M, verts=vs)
def flood(b, x, y, z, h, aim=(0, 0)):  # a work lamp on a pole
    b.cyl((x, y, z), (x, y, z+h), .11, "yellow", n=8); b.box((x, y, z+.06), (.7, .7, .12), "steel", .02); d = V((aim[0]-x, aim[1]-y, -h*.6)).normalized()
    b.box((x, y, z+h), (1.6, .5, .7), "dark", .05); b.box(V((x, y, z+h))+V((0, d.y, d.z)).normalized()*.22, (1.4, .36, .36), "lamp", .02)
def girder(b, p, q, h, w, n, mat="grey"):  # a plate girder: web, two flanges, stiffeners. Solid, so that it holds still from far off
    p, q = V(p), V(q); c = (p+q)/2; L = abs(q.x-p.x)
    b.box(c, (L, .16, h), mat, 0); [b.box((c.x, c.y, c.z+k*h/2), (L, w, .18), mat, .02) for k in (-1, 1)]
    for i in range(n+1): b.box((p.x+(q.x-p.x)*i/n, c.y, c.z), (.14, w*.8, h), "steel", 0)
def raft(b, x, y, z=0, t=1.6):  # a floor to work on where there is no ground: plates on a lattice, with thruster pods at the corners
    nx, ny = max(1, round(x/6)), max(1, round(y/6)); cx, cy = x/nx, y/ny
    for i in range(nx):
        for j in range(ny): b.box(((i+.5)*cx-x/2, (j+.5)*cy-y/2, z-.06), (cx-.08, cy-.08, .12), "deck" if R.random() > .16 else "grey", .02)
    for k in (-1, 1): girder(b, (-x/2, k*(y/2-.6), z-.12-t/2), (x/2, k*(y/2-.6), z-.12-t/2), t*.8, .6, nx); b.box((0, k*(y/2+.04), z-.10), (x, .14, .34), "yellow", .02)
    for i in range(nx+1): b.cyl((i*cx-x/2, -y/2+.6, z-.5), (i*cx-x/2, y/2-.6, z-.5), .10, "steel", n=6)
    for i in (-1, 1):
        for j in (-1, 1): b.box((i*(x/2-.9), j*(y/2-.9), z-1.6), (1.3, 1.3, 1.3), "white", .12); b.cyl((i*(x/2-.9), j*(y/2-.9), z-2.2), (i*(x/2-.9), j*(y/2-.9), z-2.75), .22, "steel", r2=.42, n=14)
def footing(b, mark):  # cast ore block: a stepped foot, a pin at each corner to go into the rim, a steel seat on top for the ring
    b.box((0, 0, .55), (6.4, 5.2, 1.1), "block", .10); b.box((0, 0, 2.6), (5.0, 3.9, 3.1), "block", .16); b.box((0, 0, 4.28), (3.6, 2.7, .30), "steel", .04)
    for i in (-1, 1):
        for j in (-1, 1): b.cyl((i*2.75, j*2.15, -.3), (i*2.75, j*2.15, 1.42), .16, "steel", n=12); b.cyl((i*2.75, j*2.15, 1.1), (i*2.75, j*2.15, 1.26), .30, "steel", n=6); b.cyl((i*1.4, j*.95, 4.4), (i*1.4, j*.95, 4.78), .11, "steel", n=10)
    for k in (-1, 1): b.pipe([(k*1.5, 0, 4.4), (k*1.5, 0, 4.95), (k*.7, 0, 4.95), (k*.7, 0, 4.4)], .07, "yellow", False)  # where the crane takes hold
    for z in (1.75, 3.4): b.box((0, 0, z), (5.03, 3.93, .035), "dark", 0)  # the joints between pours
    if mark:  # the yard's number, sprayed through a plate
        for z in (1.72, 2.62, 3.52): b.box((0, -1.96, z), (1.25, .02, .24), "white", 0)
        for z in (2.17, 3.07): b.box((.505, -1.96, z), (.24, .02, .60), "white", 0)
@model
def WkBlock(b): footing(b, False)
@model
def WkBlock3(b): footing(b, True)
@model
def WkRing(b):  # the frame the petals hang on: 20 m to the middle here, a hundred times that where it hangs
    n = 72
    for i in range(n): a, c = i/n*math.tau, (i+1)/n*math.tau; b.cyl((math.cos(a)*20, math.sin(a)*20, 0), (math.cos(c)*20, math.sin(c)*20, 0), .16, "grey", n=8, cap=False)
    for i in range(12): a = (i+.5)/12*math.tau; b.box((math.cos(a)*20, math.sin(a)*20, .1), (.62, .62, .5), "grey", .05, Matrix.Rotation(a, 3, "Z").to_quaternion())  # the motors that turn each petal
def petal(b, r0, r1, half):  # one mirror leaf, on edge ribs
    pts = []
    for r, k in ((r0, -1), (r0, 1), (r1, 1), (r1, -1)): a = half*k*(.94 if r == r1 else .97); pts.append(V((math.cos(a)*r-r0, math.sin(a)*r, 0)))
    top, low = [b.bm.verts.new(p) for p in pts], [b.bm.verts.new(p-V((0, 0, .02))) for p in pts]; b.bm.faces.new(top).material_index = b.slot("orange"); b.bm.faces.new(low[::-1]).material_index = b.slot("grey")
    for i in range(4): b.bm.faces.new((top[i], low[i], low[(i+1) % 4], top[(i+1) % 4])).material_index = b.slot("grey")  # closed, or the two sides cannot tell which way is out
    for i in range(4): b.cyl(pts[i]-V((0, 0, .03)), pts[(i+1) % 4]-V((0, 0, .03)), .07, "steel", n=6)
    for i in range(1, 6): t = i/6; b.box(((pts[0].lerp(pts[1], t)+pts[3].lerp(pts[2], t))/2+V((0, 0, .012))), ((r1-r0)*.98, .05, .012), "steel", 0, (pts[3].lerp(pts[2], t)-pts[0].lerp(pts[1], t)).to_track_quat("X", "Z"))  # the seams between sheets of film
    for i in range(1, 4): t = i/4; p, q = pts[0].lerp(pts[3], t), pts[1].lerp(pts[2], t); b.box((p+q)/2+V((0, 0, .012)), (.05, (q-p).length, .012), "steel", 0)
    b.cyl((0, 0, -.05), (r1-r0, 0, -.05), .04, "steel", n=6); b.cyl((-.5, 0, -.05), (0, 0, -.05), .06, "grey", n=8)
@model
def WkPetalA(b): petal(b, 20.7, 25.2, math.tau/24)
@model
def WkPetalB(b): petal(b, 25.7, 31.0, math.tau/48)
@model
def WkCollar(b):  # the mouth of the pit: cast segments, a steel lip, a ring of lamps
    n = 24
    for i in range(n):
        a = i/n*math.tau; q = Matrix.Rotation(a, 3, "Z").to_quaternion(); c, s = math.cos(a), math.sin(a); b.box((c*12, s*12, .5), (3.4, 3.02, 2.4), "block", .10, q); b.box((c*10.5, s*10.5, 1.2), (.5, 2.76, 1.4), "steel", .03, q)
        if i % 2 == 0: b.cyl((c*13, s*13, 1.7), (c*13, s*13, 3.5), .12, "yellow", n=8); b.box((c*12.86, s*12.86, 3.55), (.40, 1.1, .5), "dark", .03, q); b.box((c*12.63, s*12.63, 3.55), (.06, .9, .30), "lamp", 0, q); b.box((c*12.52, s*12.52, 3.80), (.5, 1.14, .05), "dark", 0, q); [b.box((c*12.86-k*.60*s, s*12.86+k*.60*c, 3.45), (.10, .05, .55), "steel", 0, q) for k in (-1, 1)]; b.cyl((c*13.1, s*13.1, 1.7), (c*13.1, s*13.1, 3.3), .03, "dark", n=5); b.box((c*13.1, s*13.1, 2.2), (.18, .26, .4), "grey", .02, q)
    b.cyl((0, 0, -7.2), (0, 0, -7), 10.7, "dark", n=48); shell(b, [(-7, 10.75), (.6, 10.75)], "dark", t=.3, n=48); [shell(b, [(z, 10.5), (z+.3, 10.5)], "steel", t=.25, n=48) for z in (-5, -2.6)]
    for k in (-1, 1): b.box((k*7, 0, 1.0), (1.0, 22, 1.1), "grey", .06); b.box((k*7, 0, 1.75), (2.6, 3.4, .5), "steel", .04); b.cyl((k*7, 0, 1.9), (k*7, 0, 3.2), .75, "orange", n=28); b.cyl((k*7, 0, 3.2), (k*7, 0, 3.6), .5, "steel", n=24)  # one grip for each strand
    for i in range(n):  # what holds each segment down, and the joint to the next one
        a = i/n*math.tau; c, s_ = math.cos(a), math.sin(a); q = Matrix.Rotation(a, 3, "Z").to_quaternion(); b.box((c*12.35, s_*12.35, 1.73), (1.5, .8, .07), "steel", 0, q)
        for k in (-1, 1): x, y = 12.35*c-k*.62*s_, 12.35*s_+k*.62*c; b.cyl((x+c*1.05, y+s_*1.05, 1.7), (x+c*1.05, y+s_*1.05, 2.02), .13, "bare", n=6)
        [b.box((c*13.72-k*1.44*s_, s_*13.72+k*1.44*c, .5), (.07, .10, 2.2), "dark", 0, q) for k in (-1, 1)]; b.box((c*13.72, s_*13.72, -.52), (.10, 2.8, .16), "dark", 0, q); b.box((c*13.72, s_*13.72, 1.30), (.05, 2.7, .05), "dark", 0, q)
        if i % 3 == 0: b.box((c*13.74, s_*13.74, .40), (.10, 1.3, 1.1), "grey", .02, q); [b.cyl((c*13.78-e*.55*s_, s_*13.78+e*.55*c, .40+f*.44), (c*13.84-e*.55*s_, s_*13.84+e*.55*c, .40+f*.44), .05, "bare", n=6) for e in (-1, 1) for f in (-1, 1)]; b.cyl((c*13.86-.36*s_, s_*13.86+.36*c, .22), (c*13.86-.36*s_, s_*13.86+.36*c, .58), .04, "yellow", n=6)
        elif i % 3 == 1: [b.box((c*13.76-e*.5*s_, s_*13.76+e*.5*c, .35), (.16, .10, 1.3), "steel", 0, q) for e in (-1, 1)]; [b.cyl((c*13.86-.5*s_, s_*13.86+.5*c, z), (c*13.86+.5*s_, s_*13.86-.5*c, z), .035, "yellow", n=5) for z in (-.15, .15, .45, .75)]
        if i % 3 == 2: b.text(f"{i//3+1:02d}", (c*13.715, s_*13.715, .52), 1.05, (-s_, c, 0), (0, 0, 1), "white"); b.text("PIT 1 RIM", (c*13.715, s_*13.715, 1.10), .17, (-s_, c, 0), (0, 0, 1), "white")
        a2 = (i+1)/n*math.tau; [b.cyl((c*13.92, s_*13.92, z), (math.cos(a2)*13.92, math.sin(a2)*13.92, z), r, m_, n=6, cap=False) for z, r, m_ in ((-.22, .075, "steel"), (-.40, .05, "dark"))]
        if a > .5 and a < math.tau-.5: b.cyl((c*13.25, s_*13.25, 1.7), (c*13.25, s_*13.25, 2.85), .035, "yellow", n=5); i < n-3 and [b.cyl((c*13.25, s_*13.25, z), (math.cos(a2)*13.25, math.sin(a2)*13.25, z), .028, "yellow", n=5, cap=False) for z in (2.3, 2.83)]
        b.cyl((c*13.5, s_*13.5, -.6), (c*15.0, s_*15.0, -.9), .13, "steel", n=6); b.cyl((c*15.0, s_*15.0, -1.3), (c*15.0, s_*15.0, -.35), .20, "bare", n=6)
    hose = lambda pts, r, m: [b.cyl(p, q, r, m, n=6, cap=False) for p, q in zip(pts, pts[1:])]
    for k, m in ((-1, "dark"), (0, "orange"), (1, "dark")):  # power and signal, from the hut to both grips
        hose([(14.4, k*.42-1.6, .5), (13.95, k*.42-1.6, 1.9), (11.2, k*.42-1.6, 1.95), (9.6, k*.42-1.5, 1.45), (8.4, k*.3-.6, 2.05)], .10, m)
    hose([(8.0, -1.4, 1.75), (6.0, -9.6, 1.9), (0, -11.9, 1.95), (-6.0, -9.6, 1.9), (-8.0, -1.4, 1.75)], .11, "dark")
    b.cyl((0, 0, 1.55), (0, 0, 1.75), .9, "steel", n=20); [b.box((x, 0, 1.45), (6.2, .5, .4), "grey", .04) for x in (-3.6, 3.6)]; b.cyl((0, 0, 1.75), (0, 0, 2.5), .26, "orange", n=16)  # the first cord goes up from the middle
@model
def WkWinch(b):  # the hut the pit is run from, and the drum the pilot line came on. In the pit's own frame, so it stands where the collar leaves room for it
    c, d = (16.4, 0, 1.2), (4.2, 6, 2.6); b.box(c, d, "white", .05); b.box((16.4, 0, -.12), (4.5, 6.3, .34), "steel", .03); b.box((16.4, 0, 2.56), (4.36, 6.16, .12), "grey", .02)
    for y in (-1.98, -.99, 0, .99, 1.98): b.box((18.51, y, 1.25), (.05, .07, 2.4), "grey", 0); b.box((14.29, y, 1.25), (.05, .07, 2.4), "grey", 0)
    for y in (-3, 3): b.box((16.4, y*1.004, 1.25), (.07, .05, 2.4), "grey", 0); b.box((16.4, y*1.004, .62), (4.1, .04, .06), "grey", 0)
    for x in (14.3, 18.5):
        for y in (-3, 3): b.box((x, y, 1.25), (.18, .18, 2.6), "steel", .02); b.cyl((x, y, -.9), (x, y, -.1), .13, "steel", n=10); b.box((x, y, -.62), (.7, .7, .10), "steel", .02)
    b.box((18.55, -2.1, 1.05), (.08, 1.0, 2.0), "grey", .02); b.box((18.60, -2.1, 1.05), (.06, .84, 1.82), "orange", .02); b.box((18.64, -2.1, 1.55), (.04, .34, .34), "glass", 0); b.cyl((18.70, -1.82, .82), (18.70, -1.82, 1.22), .025, "bare", n=6); b.box((18.66, -2.1, 2.24), (.35, 1.1, .05), "dark", 0); b.box((18.62, -2.1, 2.17), (.08, .5, .06), "lamp", 0)  # the door, on the side people come from
    [b.box((18.95, -2.1, -.02-.22*k), (.42+.02*k, 1.0, .05), "steel", 0) if not k else b.box((19.25, -2.1, -.26), (.34, 1.0, .05), "steel", 0) for k in (0, 1)]; [b.cyl((18.9, -2.1+k*.58, -.1), (18.9, -2.1+k*.58, 1.05), .025, "yellow", n=6) for k in (-1, 1)]; [b.cyl((18.55, -2.1+k*.58, 1.05), (19.3, -2.1+k*.58, .92), .025, "yellow", n=6) for k in (-1, 1)]
    b.box((18.56, .3, 1.55), (.08, 1.7, .8), "dark", .02); b.box((18.60, .3, 1.55), (.03, 1.54, .64), "glass", 0); [b.box((18.62, .3+k*.27, 1.55), (.04, .05, .66), "steel", 0) for k in (-1, 1)]; b.box((18.70, .3, 1.99), (.34, 1.76, .04), "dark", 0)  # the winchman's window
    b.box((18.62, 2.15, 1.25), (.24, .9, 1.3), "grey", .03); [b.box((18.75, 2.15, .85+.16*k), (.02, .72, .07), "dark", 0) for k in range(6)]; b.box((18.62, 2.15, .32), (.20, .5, .34), "steel", .02); [b.cyl((18.66, 1.98+k*.17, .18), (18.8+.05*k, 1.9+k*.22, -.62), .035, m, n=6) for k, m in ((0, "dark"), (1, "orange"), (2, "dark"))]  # switchgear, with its cables going down into the ground
    for k in (-1, 1): b.cyl((14.5, k*2.86, 2.62), (14.5, k*2.86, 3.45), .03, "yellow", n=6); b.cyl((18.3, k*2.86, 2.62), (18.3, k*2.86, 3.45), .03, "yellow", n=6); [b.cyl((14.5, k*2.86, z), (18.3, k*2.86, z), .025, "yellow", n=6) for z in (3.03, 3.43)]
    [b.cyl((18.3, -2.86, z), (18.3, 2.86, z), .025, "yellow", n=6) for z in (3.03, 3.43)]
    for k in range(9): b.cyl((18.62, 2.84, .15+.3*k), (18.62, 3.24, .15+.3*k), .02, "yellow", n=5)
    for y in (2.84, 3.24): b.cyl((18.62, y, -.3), (18.62, y, 3.43), .025, "yellow", n=6)
    b.box((15.6, 1.4, 2.86), (1.5, 1.2, .5), "grey", .04); b.cyl((15.6, 1.4, 3.1), (15.6, 1.4, 3.18), .42, "dark", n=18); [b.box((15.6, 1.4, 3.2), (.80, .04, .03), "steel", 0, Matrix.Rotation(k*math.pi/3, 3, "Z").to_quaternion()) for k in range(3)]; b.pipe([(16.3, 1.4, 2.85), (17.1, 1.4, 2.85), (17.1, .2, 2.85), (17.6, .2, 2.85), (17.6, .2, 2.6)], .06, "steel")
    b.cyl((17.6, -2.4, 2.6), (17.6, -2.4, 5.2), .045, "steel", n=8); b.cyl((17.6, -2.4, 5.2), (17.6, -2.4, 6.4), .018, "steel", n=6); b.box((17.6, -2.4, 4.7), (.5, .05, .32), "white", .01); b.cyl((17.6, -2.4, 5.18), (17.6, -2.4, 5.30), .07, "red", n=10); [b.cyl((17.6, -2.4, 4.4), (17.6+x, -2.4+y, 2.62), .012, "steel", n=4) for x, y in ((-1, .7), (.6, .9), (-.2, -.45))]
    b.box((15.1, -1.5, 2.85), (1.0, 1.7, .42), "foil", .06); [b.box((15.1, -1.5+k*.55, 2.86), (1.04, .05, .44), "dark", 0) for k in (-1, 1)]
    # the drum: two flanges with spokes, a hub on a bearing, rope laid turn by turn, a brake, and the last turns led away to the pit
    x, z = 17.0, 1.15; n = 56; f0, f1 = 4.35, 6.35
    for y, o in ((f0, -1), (f1, 1)):
        prof = [(1.62, -.05), (1.62, .05), (1.40, .05), (1.40, .02), (.62, .02), (.62, .07), (.26, .07)]; N = b.bm.verts.new; k = b.slot("orange"); k2 = b.slot("steel")
        rows = [[N((x+math.cos(i/n*math.tau)*r, y+o*h, z+math.sin(i/n*math.tau)*r)) for i in range(n)] for r, h in prof+[(.26, -.05)]]
        for a, (p, q) in enumerate(zip(rows, rows[1:]+rows[:1])):
            for i in range(n): v = (p[i], p[(i+1) % n], q[(i+1) % n], q[i]); fc = b.bm.faces.new(v if o > 0 else v[::-1]); fc.material_index = k2 if a in (0, 5) else k; fc.smooth = a in (0,); a == 1 and b.worn([fc], .85)
        for i in range(8): a = i/8*math.tau; q = Matrix.Rotation(-a, 3, "Y").to_quaternion(); b.box((x+math.cos(a)*1.0, y+o*.05, z+math.sin(a)*1.0), (.80, .07, .10), "orange", 0, q)
        for i in range(12): a = (i+.5)/12*math.tau; b.cyl((x+math.cos(a)*1.51, y+o*.05, z+math.sin(a)*1.51), (x+math.cos(a)*1.51, y+o*.09, z+math.sin(a)*1.51), .035, "bare", n=6)
        b.cyl((x, y+o*.0, z), (x, y+o*.36, z), .17, "bare", n=18); b.cyl((x, y+o*.10, z), (x, y+o*.18, z), .30, "steel", n=20); b.box((x, y+o*.42, z-.05), (.62, .24, .5), "grey", .04); [b.box((x+e*.34, y+o*.42, z-.82), (.13, .16, 1.35), "grey", .02, Matrix.Rotation(-e*.24, 3, "Y").to_quaternion()) for e in (-1, 1)]; b.box((x, y+o*.42, -.52), (1.7, .36, .14), "steel", .02)
    m_ = 26; pit = (f1-f0-.12)/m_
    for i in range(m_): y = f0+.06+(i+.5)*pit; r = 1.18 if i < 17 else 1.105; [b.cyl((x, y-pit*.5, z), (x, y, z), r-.036, "white" if i % 13 else "orange", r2=r, n=44, cap=False), b.cyl((x, y, z), (x, y+pit*.5, z), r, "white" if i % 13 else "orange", r2=r-.036, n=44, cap=False)]
    y = f0+.06+16.5*pit; e = V((14.2, 2.6, 1.98)); b.cyl((x-.35, y, z+1.13), e, .036, "white", n=6); b.box((14.2, 2.6, 1.72), (.5, .3, .4), "grey", .02); b.cyl((14.2, 2.44, 1.90), (14.2, 2.76, 1.90), .14, "bare", n=14); b.cyl(e, (9.4, .5, 1.9), .036, "white", n=6)
    b.box((x, 5.35, -.60), (2.6, 2.9, .16), "steel", .02); b.box((x+1.15, f0-.50, .30), (.62, .36, .74), "grey", .03); b.box((x+1.15, f0-.30, .30), (.70, .05, .82), "steel", .01); b.cyl((x+1.15, f0-.68, .42), (x+1.15, f0-1.28, .42), .20, "orange", n=22); [b.cyl((x+1.15, f0-.74-.075*i, .42), (x+1.15, f0-.762-.075*i, .42), .25, "orange", n=20) for i in range(7)]; b.cyl((x+1.15, f0-1.26, .42), (x+1.15, f0-1.40, .42), .25, "dark", n=22); b.box((x+1.42, f0-.96, .52), (.16, .26, .20), "grey", .02); b.box((x+1.15, f0-.98, .10), (.34, .5, .12), "steel", .01); [b.cyl((x+1.15+i*.27, f0-.27, .30+j*.33), (x+1.15+i*.27, f0-.245, .30+j*.33), .03, "bare", n=6) for i in (-1, 1) for j in (-1, 1)]; b.box((x+1.15, f0-.70, -.28), (.72, 1.3, .30), "grey", .03); b.cyl((x+1.15, f0-.28, .45), (x+1.15, f0+.02, .45), .16, "steel", n=14); b.pipe([(x+1.50, f0-.96, .52), (x+1.62, f0-.96, .40), (x+1.62, f0-1.0, -.55)], .035, "dark"); b.box((x-1.55, f1-.2, .1), (.5, .5, .9), "grey", .03); b.cyl((x-1.55, f1-.2, .55), (x-1.75, f1-.2, 1.25), .028, "yellow", n=6); b.ball((x-1.76, f1-.2, 1.28), .06, "red")
    for y in (-1.98, -.99, 0, .99, 1.98):  # what the wall sheets are fixed with
        for z_ in (.18, .72, 1.28, 1.84, 2.36): [b.cyl((s_*1.0+16.4+e*.02, y, z_), (s_*1.0+16.4+e*.045, y, z_), .032, "bare", n=6) for s_, e in ((2.115, 1), (-2.115, -1))]
    for y in (-3.02, 3.02):
        for i in range(8): b.cyl((14.62+i*.51, y, .62), (14.62+i*.51, y*1.012, .62), .032, "bare", n=6)
        for x_ in (15.42, 17.42): b.box((x_, y*.998, 1.25), (.05, .05, 2.4), "grey", 0)
    for i in range(9): [b.cyl((14.5+i*.475, e*2.98, 2.60), (14.5+i*.475, e*2.98, 2.645), .030, "bare", n=6) for e in (-1, 1)]
    b.box((16.4, 0, 2.34), (4.30, 6.10, .10), "orange", .01)  # the painted band under the roof, and what the hut is called
    b.text("W1", (18.502, .50, .60), .46, (0, 1, 0), (0, 0, 1)); b.text("TETHER WINCH", (18.556, .35, 2.34), .085, (0, 1, 0), (0, 0, 1), "white"); b.text("W1", (16.4, -3.03, 1.45), 1.05, (1, 0, 0), (0, 0, 1)); b.text("400 V", (18.741, 2.15, 1.80), .12, (0, 1, 0), (0, 0, 1))
    for y, o in ((f0, -1), (f1, 1)):
        b.text("SWL 12 t", (x, y+o*.056, z+1.505), .13, (-o, 0, 0), (0, 0, 1), "white"); [b.box((x+math.cos(q_)*.86, y+o*.03, z+math.sin(q_)*.86), (.30, .035, .06), "steel", 0, Matrix.Rotation(-q_-math.pi/2, 3, "Y").to_quaternion()) for q_ in [(i+.5)/8*math.tau for i in range(8)]]
        for e in (-1, 1): b.cyl((x+e*.62, y+o*.42, -.47), (x+e*.62, y+o*.42, -.36), .06, "bare", n=6); b.cyl((x+e*.20, y+o*.54, z+.10), (x+e*.20, y+o*.57, z+.10), .035, "bare", n=6)
        b.cyl((x, y+o*.53, z), (x, y+o*.565, z), .13, "steel", n=18)
    b.box((x, 5.35, -.50), (2.2, .5, .05), "deck", 0)
@model
def WkBeacon(b):  # one light on the road out: a small ship that never goes anywhere. A tank and thrusters to stay put, two wings, a radar corner for hulls that come in blind, the lamp in a cage
    b.tank((0, 0, -1.0), (0, 0, 1.0), .78, "foil", 2); [b.cyl((0, 0, z), (0, 0, z+.10), .84, "steel", n=28) for z in (-1.02, .92)]
    for i in range(8): a = (i+.5)/8*math.tau; c, s = math.cos(a), math.sin(a); b.box((c*.98, s*.98, 0), (.16, .56, 1.5), "white" if i % 2 else "grey", .02, Matrix.Rotation(a, 3, "Z").to_quaternion()); [b.cyl((c*.8, s*.8, z), (c*1.0, s*1.0, z), .04, "steel", n=6) for z in (-.6, .6)]
    truss(b, (0, 0, 1.35), (0, 0, 5.0), .62, 5, "white", .035); b.box((0, 0, 1.32), (.9, .9, .10), "steel", .01); b.box((0, 0, 5.05), (.86, .86, .10), "steel", .01)
    b.cyl((0, 0, 5.1), (0, 0, 5.34), .30, "dark", n=20); b.cyl((0, 0, 5.36), (0, 0, 5.86), .20, "lamp", n=20); [b.cyl((0, 0, 5.34+.09*k), (0, 0, 5.37+.09*k), .235, "bare", n=20) for k in range(7)]; b.cyl((0, 0, 5.90), (0, 0, 6.02), .34, "dark", r2=.16, n=20); [b.cyl((math.cos(a)*.32, math.sin(a)*.32, 5.1), (math.cos(a)*.32, math.sin(a)*.32, 5.92), .02, "yellow", n=5) for a in [i*math.tau/6 for i in range(6)]]; b.cyl((0, 0, 6.0), (0, 0, 7.5), .014, "steel", n=5)
    for s in (-1, 1):
        b.cyl((s*.9, 0, 0), (s*1.7, 0, 0), .06, "steel", n=10); b.cyl((s*1.25, 0, 0), (s*1.45, 0, 0), .13, "bare", n=14); b.box((s*1.7, 0, 0), (.08, 1.9, .10), "steel", .01)
        for j in range(3): x = s*(2.55+j*1.62); b.box((x, 0, 0), (1.54, 1.86, .035), "solar", 0); b.box((x, 0, -.035), (1.58, 1.90, .03), "white", 0); [b.box((x-s*.77+s*k*.385, 0, .02), (.018, 1.86, .012), "bare", 0) for k in range(5)]; [b.box((x, y, .02), (1.54, .018, .012), "bare", 0) for y in (-.62, 0, .62)]; j and b.box((x-s*.81, 0, 0), (.06, .5, .09), "steel", 0)
    b.cyl((0, .8, -.9), (0, 1.35, -1.25), .05, "steel", n=8); o = V((0, 1.5, -1.35)); d = V((.25, 1, -.12)).normalized(); q = d.to_track_quat("Z", "Y"); N = b.bm.verts.new
    for k_, off in (("white", 0), ("grey", -.03)):
        rows = [[N(o+q @ V((math.cos(i/28*math.tau)*r, math.sin(i/28*math.tau)*r, .42*r*r+off))) for i in range(28)] for r in (.05, .3, .55, .8)]; kk = b.slot(k_)
        for p, w in zip(rows, rows[1:]):
            for i in range(28): v = (p[i], p[(i+1) % 28], w[(i+1) % 28], w[i]); fc = b.bm.faces.new(v if k_ == "white" else v[::-1]); fc.material_index = kk; fc.smooth = True
    [b.cyl(o+q @ V((math.cos(a)*.62, math.sin(a)*.62, .16)), o+q @ V((0, 0, .62)), .014, "steel", n=5) for a in (0, 2.09, 4.19)]; b.cyl(o+q @ V((0, 0, .56)), o+q @ V((0, 0, .70)), .06, "dark", n=10)
    truss(b, (0, 0, -1.35), (0, 0, -3.1), .5, 3, "white", .03); c = V((0, 0, -3.45)); [b.box(c, w, "bare", 0) for w in ((.95, .95, .02), (.95, .02, .95), (.02, .95, .95))]  # the corner
    for i in range(4): a = (i+.5)/4*math.tau; w = V((math.cos(a), math.sin(a), 0)); p = w*1.12+V((0, 0, -.95)); b.cyl(w*.8+V((0, 0, -.95)), p, .035, "steel", n=6); b.box(p, (.2, .2, .22), "grey", .02); t = V((-w.y, w.x, 0)); [b.cyl(p+e*.10, p+e*.26, .03, "dark", r2=.07, n=10, cap=False) for e in (t, -t, w)]
    b.box((.0, -.99, .25), (.7, .03, .4), "white", 0); [b.box((-.24+.16*k, -1.01, .25), (.09, .02, .26), "dark", 0) for k in range(4)]; b.pipe([(.3, .3, 1.35), (.36, .36, 2.4), (.3, .3, 3.6), (.33, .3, 5.0)], .02, "dark")
@model
def WkGround(b):  # the ground the pit is sunk in: 58 m of cratered regolith, falling away at the edge so that no cut shows. Y_block is laid over it in the game
    R2 = random.Random(5); N = b.bm.verts.new; k = b.slot("block"); C_ = []
    while len(C_) < 150:
        r = min(9., .7+1.0*(1/max(.02, R2.random()))**.62); a, d = R2.random()*math.tau, 15+44*R2.random()**.6; x, y = math.cos(a)*d, math.sin(a)*d
        if d-r*1.5 > 17.2: C_.append((x, y, r, R2.uniform(.34, .50)))
    C_.sort(key=lambda c: -c[2])
    def h(x, y):
        d = math.hypot(x, y); z = -.55+.9*math.exp(-((d-22)/5)**2)*(.55+.45*math.sin(math.atan2(y, x)*5+1))-14*max(0, (d-26)/32)**2.4; open_ = min(1, max(0, (d-17.5)/6))
        z += open_*(1.5*noise.noise(V((x*.05, y*.05, 3)))+.55*noise.noise(V((x*.16, y*.16, 9)))+.20*noise.noise(V((x*.5, y*.5, 1))))+.05*noise.noise(V((x*1.3, y*1.3, 4)))
        hx, hy = max(0, abs(x-16.6)-2.2), max(0, abs(y-1.6)-5.0); f = math.hypot(hx, hy); z += (.50*math.exp(-((d-13.9)/.75)**2)+(.34*math.exp(-(f/.55)**2) if f > .02 else 0))*(.55+.75*noise.noise(V((x*.55, y*.55, 21))))
        for cx, cy, r, dp in C_:
            t = math.hypot(x-cx, y-cy)/r
            if t < 2.2: z = z+r*dp*(max(t*t, .22)-1 if t < 1 else 0)+r*.12*math.exp(-((t-1.04)/.22)**2)
        return z
    n = 112; rs = [11.3+.9*i for i in range(9)]; r = rs[-1]
    while r < 58: r *= 1.052; rs.append(min(r, 58))
    rows = [[N((math.cos(i/n*math.tau)*11.3, math.sin(i/n*math.tau)*11.3, -7.4)) for i in range(n)]]+[[N((math.cos((i+.5*(j % 2))/n*math.tau)*r, math.sin((i+.5*(j % 2))/n*math.tau)*r, h(math.cos((i+.5*(j % 2))/n*math.tau)*r, math.sin((i+.5*(j % 2))/n*math.tau)*r))) for i in range(n)] for j, r in enumerate(rs)]
    for u_ in range(1, 9): a = u_/9*math.pi/2; e = 58*math.cos(a); rows.append([N((math.cos(i/n*math.tau)*e*(1+.10*noise.noise(V((math.cos(i/n*math.tau)*2, math.sin(i/n*math.tau)*2, a*2)))), math.sin(i/n*math.tau)*e*(1+.10*noise.noise(V((math.cos(i/n*math.tau)*2, math.sin(i/n*math.tau)*2, a*2+5)))), -15-24*math.sin(a)+3*noise.noise(V((math.cos(i/n*math.tau)*e*.06, math.sin(i/n*math.tau)*e*.06, a*3))))) for i in range(n)])
    for p, q in zip(rows, rows[1:]):
        for i in range(n): f = b.bm.faces.new((p[i], q[i], q[(i+1) % n], p[(i+1) % n])); f.material_index = k; f.smooth = True
    f = b.bm.faces.new(rows[-1][::-1]); f.material_index = k; f = b.bm.faces.new(rows[0]); f.material_index = k
    for i in range(60):  # what was thrown out of the pit
        a, d = R2.random()*math.tau, 18+30*R2.random()**1.4; x, y = math.cos(a)*d, math.sin(a)*d; s_ = .18+.8*R2.random()**4
        vs = bmesh.ops.create_icosphere(b.bm, subdivisions=1, radius=s_)["verts"]; M = Matrix.Translation((x, y, h(x, y)+s_*.25)) @ Matrix.Rotation(R2.random()*6, 4, "X") @ Matrix.Diagonal((1, R2.uniform(.6, .9), R2.uniform(.5, .8), 1))
        for v in vs: v.co = v.co*(1+.28*noise.noise(v.co*2.1/s_+V((i, 0, 0)))); v.co = M @ v.co
        for f in {f for v in vs for f in v.link_faces}: f.material_index = k
@model
def WkCounter(b):  # what holds the top end of the line out: a drum of rock waste, a lamp that never moves
    b.cyl((0, 0, 0), (0, 0, 5), 3.2, "block", n=32); b.cyl((0, 0, .2), (0, 0, .6), 3.3, "steel", n=32); b.cyl((0, 0, 4.4), (0, 0, 4.8), 3.3, "steel", n=32); b.box((0, 0, -.4), (16.8, 1.2, .9), "grey", .06)
    for k in (-1, 1): b.cyl((k*7, 0, -1.5), (k*7, 0, -.4), .5, "orange", n=20)
    b.cyl((0, 0, 5), (0, 0, 8.6), .16, "steel", n=10); b.cyl((0, 0, 8.6), (0, 0, 8.9), .9, "dark", n=20); b.cyl((0, 0, 8.9), (0, 0, 10.1), .62, "lamp", n=20); b.cyl((0, 0, 10.1), (0, 0, 10.35), .8, "dark", r2=.3, n=20)
@model
def WkClimber(b):  # rides a strand on four driven rollers, ore bin below, a driver's lamp top and bottom
    b.box((0, 0, 0), (1.5, 2.6, 3.4), "white", .16); b.box((0, -1.32, .5), (1.0, .05, .9), "glass", .02); b.box((0, 0, -3.1), (2.2, 2.2, 2.2), "orange", .14)
    for z in (-1.5, 1.5):
        for k in (-1, 1): b.cyl((k*.62+(.9 if k > 0 else -.9), -.7, z), (k*.62+(.9 if k > 0 else -.9), .7, z), .42, "steel", n=20); b.box((k*1.52, 0, z), (.3, 1.7, .35), "grey", .04)
    for z in (1.95, -4.4): b.box((0, 0, z), (1.0, .7, .24), "lamp", .02)
@model
def WkBerth(b):  # where the ring barges tie up: a long raft, bollards, a control hut
    raft(b, 48, 12)
    for i in range(5): x = -20+i*10; b.cyl((x, 5, 0), (x, 5, .9), .28, "yellow", n=14); b.cyl((x, 5, .9), (x, 5, 1.1), .45, "yellow", n=14)
    [b.cyl((-23.6, -5.7, z), (23.6, -5.7, z), .07, "yellow", n=6) for z in (.6, 1.15)]; [b.cyl((-23.6+i*3.93, -5.7, 0), (-23.6+i*3.93, -5.7, 1.15), .07, "yellow", n=6) for i in range(13)]; b.box((-19, -3, 1.5), (5, 3.4, 3), "white", .14); b.box((-19, -1.27, 1.9), (3.4, .06, .9), "lamp", 0); b.panels((-19, -3, 1.5), (5, 3.4, 3), "x+", 2, 2); b.cyl((-20.6, -3.6, 3), (-20.6, -3.6, 6.4), .06, "steel", n=6)
    for x in (-10, 8, 21): flood(b, x, -4.6, 0, 5, (x, 6))
@model
def WkLoadArm(b):  # stands on the berth and reaches over the barge
    b.cyl((0, 0, 0), (0, 0, .5), 1.7, "steel", n=28); b.cyl((0, 0, .5), (0, 0, 8.5), .95, "grey", n=28); b.cyl((0, 0, 8.5), (0, 0, 9.7), 1.35, "orange", n=28); truss(b, (0, -4.5, 10.4), (0, 17, 10.4), 1.6, 6, "yellow", .19); b.box((0, -5, 10.4), (2.4, 2.4, 2.4), "block", .1)
    b.box((1.5, 1.4, 9.4), (1.6, 1.8, 2), "white", .1); b.box((1.5, 2.33, 9.7), (1.2, .05, .9), "lamp", 0); b.box((0, 14.5, 9.45), (1.7, 1.5, .5), "steel", .05); b.cyl((0, 14.5, 9.2), (0, 14.5, 5.2), .09, "steel", n=6); b.box((0, 16.9, 9.5), (1.2, .5, .2), "lamp", .02)
@model
def WkCrate(b):  # onions
    b.box((0, 0, 0), (1.7, 1.2, 1.2), "orange", .04)
    for k in (-1, 0, 1): b.box((k*.7, 0, 0), (.10, 1.26, 1.26), "steel", .01)
    b.pipe([(-.6, 0, .6), (0, 0, 1.3), (.6, 0, .6)], .025, "steel", False)
@model
def WkBarge(b):  # an ice barge, 46 m: engine and tanks aft, an open cage for the ice, a small cabin ahead of it. +X is forward
    truss(b, (-15, 0, 0), (19, 0, 0), 1.7, 8, "white", .21)
    for k in (-1, 1):
        for z in (-1, 1): b.cyl((-7, k*4.6, z*3.4), (15, k*4.6, z*3.4), .22, "grey", n=10)
        b.tank((-15.5, k*2.9, 0), (-9.5, k*2.9, 0), 1.9, "white", 3)
    for i in range(7):
        x = -7+i*22/6
        for z in (-1, 1): b.cyl((x, -4.6, z*3.4), (x, 4.6, z*3.4), .19, "grey", n=8)
        for k in (-1, 1): b.cyl((x, k*4.6, -3.4), (x, k*4.6, 3.4), .19, "grey", n=8)
        b.cyl((x, -4.6, -3.4), (x, 0, 0), .14, "steel", n=6); b.cyl((x, 4.6, 3.4), (x, 0, 0), .14, "steel", n=6)
    b.cyl((-20.5, 0, 0), (-17.4, 0, 0), 2.3, "orange", n=32); b.cyl((-17.4, 0, 0), (-15, 0, 0), 2.3, "grey", r2=1.0, n=32); move(b, shell(b, [(-20.4, .6), (-22, 1.25), (-24, 1.9)], "steel", "dark", n=28), Matrix.Rotation(math.pi/2, 4, "Y") @ Matrix.Diagonal((1, 1, 1, 1)))
    b.cyl((18.4, 0, 0), (23, 0, 0), 2.0, "white", n=32); b.cyl((23, 0, 0), (24.2, 0, 0), 2.0, "grey", r2=1.1, n=32); b.cyl((20.4, 0, 0), (20.9, 0, 0), 2.06, "orange", n=32); b.box((23.0, 0, 2.05), (1.0, 1.6, .7), "dark", .06)
    for k in (-1, 1): b.box((-12.5, k*7.4, 0), (4.6, 5, .10), "radiator", 0); b.cyl((-12.5, k*3, 0), (-12.5, k*9.6, 0), .10, "steel", n=8)
@model
def WkCabin(b):  # people aboard: lit ports round the cabin
    for i in range(10): a = i/10*math.tau; b.box((21.9, math.cos(a)*2.0, math.sin(a)*2.0), (.62, .16, .62) if abs(math.cos(a)) > .7 else (.62, .62, .16), "lamp", .02)
@model
def WkPilot(b):  # nobody aboard: a mast of aerials and two folded hands
    b.cyl((21.4, 0, 2), (21.4, 0, 5.2), .12, "steel", n=10); b.ball((21.4, 0, 5.6), .62, "white"); b.box((21.4, 0, 3.6), (.2, 2.6, .5), "solar", 0); b.cyl((23.8, 0, 1.6), (23.8, 0, 2.6), .06, "steel", n=6); b.ball((23.8, 0, 2.7), .14, "red")
    for k in (-1, 1): b.pipe([(18.8, k*1.9, -.4), (18.2, k*3.4, -.8), (21, k*3.6, -1.4), (21.6, k*3.2, -1.5)], .15, "orange", False)
@model
def WkCube(b):  # ice cut square, a sling round it. The orange takes the colour of what it stands for
    b.box((0, 0, 0), (2.9, 2.9, 2.9), "orange", .07)
    for k in (-.8, .8): b.box((k, 0, 0), (.12, 2.96, 2.96), "yellow", 0)
@model
def WkSlip(b):  # the cradle: a flat of cast block, two rails, chocks for a hull, 150 m
    for i in range(25): b.box((-72+i*6, 0, -.9), (5.8, 24, 1.8), "block" if i % 4 else "grey", 0)
    for k in (-1, 1):
        girder(b, (-75, k*10.5, -2.8), (75, k*10.5, -2.8), 2.2, 1.0, 25); b.box((0, k*15.2, .25), (150, .34, .5), "steel", .04); b.box((0, k*15.2, -.35), (150, 1.7, .7), "grey", .05); b.box((0, k*11.8, .03), (150, .22, .04), "yellow", 0)
        for i in range(13): b.cyl((-72+i*12, k*11.5, -1.6), (-72+i*12, k*15, -.7), .24, "grey", n=6)
        for i in range(6): flood(b, -62+i*25, k*17.6, -.7, 8, (-62+i*25, 0)); b.box((-62+i*25, k*17, -.75), (2, 3.4, .2), "grey", .03)
    for i in range(13): b.box((-66+i*11, 0, .8), (1.3, 7.4, 1.6), "block", 0); [b.box((-66+i*11, k*4.6, 1.5), (1.1, 1.0, 3.0), "orange", 0) for k in (-1, 1)]
    for i in range(4): x = -52+i*30; b.cyl((x, 21, -.7), (x, 16, -.7), .3, "grey", n=10); b.cyl((x, 21, -1), (x, 21, 1.4), .34, "yellow", n=14)  # posts the boats tie to
    b.cyl((-40, 21.0, 1.2), (-34, 21.0, 1.2), .02, "steel", n=5); [b.box((-39+i*1.1, 21, .62), (.62+.2*(i % 2), .03, 1.1), ("white", "orange", "grey", "white", "yellow")[i], 0) for i in range(5)]; b.cyl((-34, 21, -.7), (-34, 21, 1.4), .06, "steel", n=6)  # washing
def leg(b, p, q, w0, w1):  # a box leg, wider at the top
    p, q = V(p), V(q); k = b.slot("yellow"); r = [[b.bm.verts.new(c+V((i*w/2, j*w/2*1.2, 0))) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for c, w in ((p, w0), (q, w1))]
    for i in range(4): b.bm.faces.new((r[0][i], r[0][(i+1) % 4], r[1][(i+1) % 4], r[1][i])).material_index = k
@model
def WkGantry(b):  # walks the slip on its rails: 34 m high, a cab, a hook with nothing on it. +X along the slip
    for k in (-1, 1):
        for i in (-1, 1): leg(b, (i*4.5, k*15.2, 1.4), (i*1.7, k*15.2, 32.2), .9, 1.5); b.box((i*4.5, k*15.2, 1.0), (3, 1.2, 1.1), "orange", .08); [b.cyl((i*4.5+j, k*14.9, .62), (i*4.5+j, k*15.5, .62), .42, "steel", n=18) for j in (-.8, .8)]
        b.box((0, k*15.2, 9), (7.6, .7, .9), "yellow", .05); b.box((0, k*15.2, 21), (5.2, .7, .8), "yellow", .05)
    for i in (-1, 1): b.box((i*1.7, 0, 33), (1.1, 38, 2.2), "yellow", .08); [b.box((i*1.7, -18+j*4, 33), (1.2, .16, 2.3), "grey", 0) for j in range(10)]; b.cyl((i*2.3, -19, 35), (i*2.3, 19, 35), .06, "yellow", n=5); [b.cyl((i*2.3, -19+j*3.8, 34), (i*2.3, -19+j*3.8, 35), .06, "yellow", n=5) for j in range(11)]
    for k in (-1, 1): b.box((0, k*17.9, 33), (3.4, 1.4, 1.9), "yellow", .06)
    b.box((0, 4, 34.4), (4.4, 4, 1.4), "white", .12); b.box((0, -11.5, 30.6), (2.6, 2.6, 2.6), "white", .12); b.box((0, -10.17, 30.7), (2.2, .06, 1.4), "lamp", 0); b.cyl((0, 4, 33.6), (0, 4, 13), .12, "steel", n=6); b.box((0, 4, 12.6), (1.1, .7, 1.3), "orange", .08); b.pipe([(0, 4, 12), (.5, 4, 11.3), (0, 4, 10.7), (-.5, 4, 11.1)], .13, "steel", False)
    for k in (-14, -6, 8, 14): b.box((1.7, k, 31.8), (.9, .9, .18), "lamp", .02)
def shed(b, x, y, h, door):  # an open-ended workshop with its lights on, on two arms from the side of the slip
    for k in (-1, 1): b.box((k*x*.32, -y/2-2.5, -.6), (1.0, 9, .9), "grey", .04)
    b.box((0, 0, -.15), (x, y, .3), "deck", .04); b.box((0, y/2-.12, h/2), (x, .24, h), "white", .04); b.box((-x/2+.12, 0, h/2), (.24, y, h), "white", .04); b.box((x/2-.12, 0, h/2), (.24, y, h), "white", .04); b.box((0, 0, h+.1), (x+.6, y+.6, .24), "grey", .04)
    w = (x-door)/2
    for k in (-1, 1): b.box((k*(x-w)/2, -y/2+.12, h/2), (w, .24, h), "white", .04)
    b.box((0, -y/2+.12, h-.5), (door, .24, 1), "orange", .04); b.box((0, -y/2-.14, h-.75), (door*.7, .3, .26), "lamp", .02); n = max(2, int(x/5))
    for i in range(n): b.box((-x/2+(i+.5)*x/n, 0, h-.18), (1.6, y*.6, .08), "lamp", 0)
    for i in range(int(x/3)): b.box((-x/2+(i+.5)*3, y/2+.06, h/2), (.16, .16, h), "grey", .02)
@model
def WkPlates(b):  # the plate shop: rollers down the middle, sheet coming off straight, a rack outside
    shed(b, 30, 16, 9, 24)
    for i in range(9): b.cyl((-10+i*2.5, -5, 1.4), (-10+i*2.5, 3, 1.4), .34, "steel", n=12)
    for k in (-1, 1): b.box((0, k*4-1, 1.2), (22, .4, 1.4), "orange", .05)
    for z in (2.6, 3.9): b.cyl((-3, -5, z), (-3, 3, z), .62, "bare", n=24)
    b.box((4.5, -1, 1.80), (13, 6.4, .10), "bare", 0); b.box((-3, -5.6, 2.6), (2.2, 1.3, 4.6), "grey", .08); b.box((-3, 3.6, 2.6), (2.2, 1.3, 4.6), "grey", .08)
    for i in range(7): b.box((-4+i*.05, -11.4, .28+i*.26), (12, 5, .12), "bare" if i % 3 else "steel", 0)
    for k in (-1, 1): b.box((-4+k*4, -11.4, .1), (.4, 5.4, .2), "yellow", .02)
@model
def WkTools(b):  # the tool room: one door, a list on it, shelves behind
    shed(b, 12, 9, 5, 2.6); b.box((2.5, -4.62, 2.2), (2.4, .10, 3.6), "orange", .04); b.box((2.5, -4.69, 2.7), (.9, .02, 1.3), "white", 0); [b.box((2.5, -4.71, 3.15-i*.13), (.66 if i % 3 else .4, .01, .035), "dark", 0) for i in range(8)]
    for z in (1, 2.1, 3.2): b.box((0, 3.6, z), (10, .8, .08), "steel", .01); [b.box((-4.5+i*.75, 3.5, z+.28), (.3+.3*R.random(), .4, .25+.25*R.random()), ("orange", "grey", "steel", "yellow")[i % 4], .02) for i in range(13)]
    b.box((-7.4, 0, 1.2), (2.4, 4, 2.4), "grey", .1); b.cyl((-7.4, 0, 2.4), (-7.4, 0, 3.6), .5, "steel", n=18)
@model
def WkKeel(b):  # the first keel: a box beam 118 m long, the ribs going up from the stern
    b.box((0, 0, 2.6), (118, 1.5, 2.0), "steel", .06); b.box((0, 0, 3.7), (118, 3.0, .22), "grey", .03); b.box((0, 0, 1.55), (118, 2.6, .22), "grey", .03)
    for i in range(20): x = -56+i*6; b.box((x, 0, 2.6), (.24, 2.4, 2.0), "grey", .02)
    for i in range(12):
        x = -56+i*6; h = 1 if i < 8 else (12-i)/5; pts = [(x, math.sin(a)*8.4, 11.2-math.cos(a)*7.4) for a in [k/14*2.35*h for k in range(15)]]
        for k in (-1, 1): [b.cyl((p[0], p[1]*k, p[2]), (q[0], q[1]*k, q[2]), .26, "orange" if i > 6 else "steel", n=6, cap=False) for p, q in zip(pts, pts[1:])]
    for k in (-1, 1): b.cyl((-56, k*8.4, 11.2), (-14, k*8.4, 11.2), .22, "steel", n=8); b.cyl((-56, k*6.1, 5.9), (4, k*6.1, 5.9), .2, "steel", n=8)
    for i in range(5): b.box((-50+i*11, 0, 3.86), (.16, 7, .02), "white", 0)  # chalk: the hold, bigger than the drawing
@model
def WkMast(b):  # the antenna's mast on its turning base, 62 m
    b.cyl((0, 0, -2), (0, 0, 1.2), 6, "block", n=36); b.cyl((0, 0, 1.2), (0, 0, 2.6), 4.4, "steel", n=36); truss(b, (0, 0, 2.6), (0, 0, 62), 2.9, 13, "white", .26); b.box((0, 1.75, 31), (.7, .12, 58), "yellow", 0)
    for a in (0, 2.094, 4.189): b.cyl((math.cos(a)*1.6, math.sin(a)*1.6, 44), (math.cos(a)*5.4, math.sin(a)*5.4, 1), .10, "steel", n=6)
    b.box((0, 0, 62.4), (4, 4, .8), "grey", .08); b.cyl((0, 0, 62.8), (0, 0, 65), .16, "steel", n=8); b.cyl((0, 0, 65), (0, 0, 65.7), .4, "white", n=12)
@model
def WkHorn(b):  # hangs under the top of the mast, and points at its own feet
    b.cyl((2.9, 0, 61.6), (2.9, 0, 58.4), 1.5, "white", n=32); move(b, shell(b, [(58.4, 1.2), (55.4, 2.1), (52.6, 3.0)], "bare", "steel"), Matrix.Translation((2.9, 0, 0))); move(b, shell(b, [(52.9, 3.2), (52.4, 3.2)], "steel", t=.3), Matrix.Translation((2.9, 0, 0))); b.cyl((2.9, 0, 61.6), (2.9, 0, 62.2), 1.0, "orange", n=24)
    for k in (-1, 1): b.pipe([(2.9, k*1.5, 60.4), (1.2, k*1.9, 60.8), (1.2, k*1.2, 50), (1.2, k*1.2, 4)], .24, "steel", False)
@model
def WkHut(b):  # the cold plant: a room of framed panels on legs, three nitrogen tanks beside it, the lagged pipe to the horn. The slot is lit from inside. The frost is WkRime
    P = {"y+": (V((-1, 0, 0)), V((0, 1, 0)), 3.0, 4.5), "y-": (V((1, 0, 0)), V((0, -1, 0)), 3.0, 4.5), "x+": (V((0, 1, 0)), V((1, 0, 0)), 4.5, 3.0), "x-": (V((0, -1, 0)), V((-1, 0, 0)), 4.5, 3.0)}  # each wall: along it, out of it, how far out it is, half its length
    def at(f, u, z, o=0): a, n, d, _ = P[f]; return a*u+n*(d+o)+V((0, 0, z))
    def bx(f, u, z, o, du, dz, dn, m, bev=0): b.box(at(f, u, z, o), (du, dn, dz) if f[0] == "y" else (dn, du, dz), m, bev)
    def rod(f, u0, z0, u1, z1, o0, o1, r, m, n=6): b.cyl(at(f, u0, z0, o0), at(f, u1, z1, o1), r, m, n=n)
    def bolt(f, u, z, o=.05, r=.034): rod(f, u, z, u, z, o, o+.028, r, "bare")
    b.box((0, 0, 2.4), (8.86, 5.86, 4.7), "dark", 0); ROW = ((.86, 1.38), (2.40, 1.50), (3.92, 1.34))
    gone = {"y+": {(4, 0), (4, 1), (2, 1), (1, 2), (3, 2)}, "y-": {(2, 1), (3, 1), (5, 0), (5, 1), (0, 2)}, "x+": {(1, 2)}, "x-": {(1, 1)}}
    for f, (a, n, d, h) in P.items():
        k = round(h*2/1.5)
        for i in range(k+1): u_ = -h+i*1.5; bx(f, u_, 2.4, .035, .11, 4.72, .13, "steel", .015); [bolt(f, u_, z, .10, .030) for z in (.30, 1.62, 3.20, 4.52)]
        for z in (.10, 1.60, 3.20, 4.68): bx(f, 0, z, .02, h*2+.1, .10, .11, "steel", .01)
        for i in range(k):
            for j, (z, t) in enumerate(ROW):
                if (i, j) in gone[f]: continue
                u_ = -h+.75+i*1.5; bx(f, u_, z, -.01, 1.36, t, .08, "white"); bx(f, u_, z, .035, 1.02, t-.36, .03, "white", .010)  # a pressed panel, its middle proud
                for x in (-.60, .60): [bolt(f, u_+x, z+w*(t/2-.10), .03, .030) for w in (-1, 0, 1)]
                [bolt(f, u_, z+w*(t/2-.10), .03, .030) for w in (-1, 1)]
    def louvre(f, u_, z, w, h): bx(f, u_, z, .02, w, h, .08, "grey", .02); bx(f, u_, z, .065, w-.16, h-.16, .02, "dark"); [b.box(at(f, u_, z-h/2+.17+i*.13, .10), (w-.18, .11, .02) if f[0] == "y" else (.11, w-.18, .02), "grey", 0, Matrix.Rotation((.6 if f == "y-" else -.6), 3, "X").to_quaternion() if f[0] == "y" else Matrix.Rotation((.6 if f == "x+" else -.6), 3, "Y").to_quaternion()) for i in range(int((h-.24)/.13))]; [bolt(f, u_+i*(w/2-.05), z+j*(h/2-.05), .06, .026) for i in (-1, 1) for j in (-1, 1)]
    def dial(f, u_, z, r, a=.6, o=.09): rod(f, u_, z, u_, z, o, o+.07, r*1.12, "bare", 22); rod(f, u_, z, u_, z, o+.07, o+.074, r*.96, "white", 22); q = V((math.sin(a), math.cos(a))); rod(f, u_-q.x*r*.2, z-q.y*r*.2, u_+q.x*r*.8, z+q.y*r*.8, o+.082, o+.082, r*.06, "dark", 4); [rod(f, u_+math.sin(t)*r*.72, z+math.cos(t)*r*.72, u_+math.sin(t)*r*.9, z+math.cos(t)*r*.9, o+.078, o+.078, r*.035, "dark", 4) for t in [-2.2+i*.55 for i in range(9)]]
    def door(f, u_, name):  # a leaf in its frame, two hinges, a lever, a small window, a lamp over it and a landing with a rail
        bx(f, u_, 1.62, .03, 1.38, 3.06, .12, "dark"); [bx(f, u_+k*.66, 1.62, .08, .12, 3.06, .16, "steel", .015) for k in (-1, 1)]; bx(f, u_, 3.10, .08, 1.44, .12, .16, "steel", .015); bx(f, u_, 1.45, .10, 1.14, 2.62, .08, "orange", .03); bx(f, u_, .84, .15, .82, .92, .02, "orange", .008); bx(f, u_, 2.20, .15, .44, .50, .03, "steel", .01); bx(f, u_, 2.20, .17, .32, .38, .02, "glass"); bx(f, u_, 2.94, .10, .9, .16, .10, "dark", .01)
        [bx(f, u_-.56, z, .16, .10, .30, .07, "bare", .01) for z in (.6, 2.3)]; rod(f, u_+.40, 1.18, u_+.40, 1.18, .12, .22, .05, "steel", 10); rod(f, u_+.42, 1.18, u_+.16, 1.24, .22, .22, .024, "yellow", 8); bx(f, u_, 3.36, .30, 1.3, .05, .58, "grey", .01); bx(f, u_, 3.29, .30, .62, .06, .16, "lamp")
        bx(f, u_, .02, .74, 1.6, .06, 1.32, "deck", .01); [bx(f, u_+k*.80, -.05, .74, .08, .18, 1.34, "steel", .01) for k in (-1, 1)]; bx(f, u_, -.05, 1.40, 1.68, .18, .08, "yellow", .01); [rod(f, u_+k*.80, -.1, u_+k*.80, -1.1, 1.36, .02, .045, "steel", 8) for k in (-1, 1)]
        for k in (-1, 1): [rod(f, u_+k*.80, 0, u_+k*.80, 1.1, o, o, .026, "yellow", 8) for o in (.22, 1.36)]; [rod(f, u_+k*.80, z, u_+k*.80, z, .22, 1.36, .024, "yellow", 8) for z in (.55, 1.1)]
        b.text(name, at(f, u_, .84, .163), .30, P[f][0], (0, 0, 1), "white")
    door("y-", 3.75, "1"); door("y+", 2.25, "2")
    # the lit slot, two windows with bars
    for u_ in (-.75, .75): bx("y-", u_, 2.40, .02, 1.38, 1.50, .08, "grey", .02); bx("y-", u_, 2.75, .07, 1.20, .56, .03, "lamp"); [bx("y-", u_, 2.75+k*.32, .10, 1.32, .08, .12, "steel", .01) for k in (-1, 1)]; [bx("y-", u_+k*.62, 2.75, .10, .08, .70, .12, "steel", .01) for k in (-1, 1)]; [bx("y-", u_+k*.2, 2.75, .11, .035, .60, .04, "steel") for k in (-1, 1)]; bx("y-", u_, 3.13, .24, 1.36, .04, .40, "dark"); [bolt("y-", u_+k*.5, 1.95, .06) for k in (-1, 0, 1)]
    louvre("y-", -3.75, 3.92, 1.30, 1.28); louvre("y+", -2.25, 3.92, 1.30, 1.28); louvre("y+", .75, 3.92, 1.30, 1.28); louvre("x+", -.75, 3.92, 1.30, 1.28)
    # the gauge board on the back, with the lines that feed it
    bx("y+", -.75, 2.40, .05, 1.34, 1.46, .12, "grey", .03); bx("y+", -.75, 3.18, .22, 1.40, .04, .34, "dark"); [dial("y+", -.75+x, 2.76, .17, a, .11) for x, a in ((-.42, -.9), (0, .3), (.42, 1.2))]; [dial("y+", -.75+x, 2.34, .10, a, .11) for x, a in ((-.44, .5), (-.16, -.4))]
    [rod("y+", -.60+i*.16, 2.34, -.60+i*.16, 2.34, .11, .15, .034, m, 12) for i, m in enumerate(("orange", "grey", "red", "grey"))]; bx("y+", -.75, 2.02, .12, 1.1, .16, .02, "white"); b.text("TANK  1  2  3", at("y+", -.75, 2.02, .132), .10, (-1, 0, 0), (0, 0, 1))
    for i in range(5): u_ = -1.17+i*.21; b.pipe([at("y+", u_, 1.72, .12), at("y+", u_, 1.28-.09*i, .12), at("y+", 3.0, 1.28-.09*i, .12)] if i else [at("y+", u_, 1.72, .12), at("y+", u_, .02, .12)], .020, "bare", False)
    [bx("y+", u_, 1.08, .10, .06, .52, .10, "steel", .005) for u_ in (.05, 1.35)]
    bx("y+", -3.75, 2.52, .10, .92, .52, .03, "white", .008); b.text("COLD PLANT", at("y+", -3.75, 2.62, .118), .14, (-1, 0, 0), (0, 0, 1)); b.text("NITROGEN  -196 C", at("y+", -3.75, 2.42, .118), .085, (-1, 0, 0), (0, 0, 1)); [bolt("y+", -3.75+i*.41, 2.52+j*.21, .11, .018) for i in (-1, 1) for j in (-1, 1)]; b.text("CP1", at("y+", -3.75, .86, .052), .52, (-1, 0, 0), (0, 0, 1)); b.text("CP1", at("y-", -2.25, .86, .052), .52, (1, 0, 0), (0, 0, 1))
    # switchgear and the cable tray under the roof, which goes on to the tanks
    bx("y+", 3.75, 2.30, .20, 1.0, 1.7, .36, "grey", .03); [bx("y+", 3.75+k*.25, 2.42, .385, .46, 1.30, .02, "grey", .008) for k in (-1, 1)]; [rod("y+", 3.75+k*.06, 2.2, 3.75+k*.06, 2.5, .41, .41, .016, "bare") for k in (-1, 1)]; [bx("y+", 3.75, 1.56+i*.05, .385, .8, .02, .015, "dark") for i in range(3)]; b.text("400 V", at("y+", 3.52, 2.86, .40), .11, (-1, 0, 0), (0, 0, 1)); [rod("y+", 3.45+i*.15, 3.15, 3.45+i*.15, 4.40, .20, .22, .032, m) for i, m in enumerate(("dark", "orange", "dark", "dark"))]
    for z, o in ((4.42, .22),): bx("y+", .0, z, o, 9.0, .025, .34, "steel"); [bx("y+", 0, z+.05, o+k*.17, 9.0, .11, .02, "steel") for k in (-1, 1)]; [b.cyl(at("y+", -4.4, z+.05, o-.12+i*.06), at("y+", 4.4, z+.05, o-.12+i*.06), .026, m, n=6) for i, m in enumerate(("dark", "orange", "dark", "dark", "bare"))]; [bx("y+", -4.5+i*1.5, z-.05, .16, .05, .06, .34, "grey") for i in range(7)]
    for i, m in enumerate(("dark", "orange", "dark")): b.pipe([(-4.35, 3.12+i*.07, 4.47), (-5.0, 3.12+i*.07, 4.47), (-5.0, 3.12+i*.07, .52), (-11.4, 3.02+i*.07, .52)], .028, m, False)
    b.box((-8.2, 3.09, .46), (6.6, .30, .025), "steel", 0); [b.box((-5.5-i*1.35, 3.0, .40), (.06, .40, .08), "grey", 0) for i in range(5)]
    # the roof: a kerb, ribbed sheet, a cooler with two fans, a wrapped receiver, a hatch, a rail
    b.box((0, 0, 4.90), (9.3, 6.3, .22), "grey", .04); [b.box((0, y*3.13, 5.04), (9.36, .12, .16), "steel", .02) for y in (-1, 1)]; [b.box((x*4.63, 0, 5.04), (.12, 6.3, .16), "steel", .02) for x in (-1, 1)]
    for i in range(6): b.box((-3.75+i*1.5, 0, 5.02), (1.44, 6.0, .05), "white", .012); [b.box((-3.75+i*1.5+k*.36, 0, 5.055), (.10, 5.9, .04), "white", .01) for k in (-1, 0, 1)]
    for i in range(7): [b.cyl((-4.4+i*1.46, y, 5.12), (-4.4+i*1.46, y, 5.15), .034, "bare", n=6) for y in (-3.13, 3.13)]
    b.box((2.3, .9, 5.52), (3.0, 1.7, .74), "grey", .05); [b.box((2.3, .9, 5.12), (3.1, w, .10), "steel", .01) for w in (.2, 1.5)]
    for x in (1.55, 3.05): b.cyl((x, .9, 5.88), (x, .9, 6.02), .60, "steel", n=30); b.cyl((x, .9, 6.0), (x, .9, 6.03), .54, "dark", n=30); b.cyl((x, .9, 6.02), (x, .9, 6.07), .13, "grey", n=14); [b.box((x, .9, 6.05), (1.06, .10, .015), "grey", 0, Matrix.Rotation(k*math.pi/3, 3, "Z").to_quaternion() @ Matrix.Rotation(.35, 3, "X").to_quaternion()) for k in range(3)]; [b.cyl((x+math.cos(t)*.56, .9+math.sin(t)*.56, 6.08), (x-math.cos(t)*.56, .9-math.sin(t)*.56, 6.08), .012, "steel", n=4) for t in (0, .785, 1.571, 2.356)]
    [b.box((.78, .30+i*.12, 5.52), (.03, .03, .56), "dark", 0) for i in range(11)]; [b.box((1.1+i*.17, 1.76, 5.52), (.05, .03, .54), "dark", 0) for i in range(15)]
    b.cyl((-3.0, -1.2, 5.55), (-1.0, -1.2, 5.55), .40, "lag", n=28); [b.ball((x, -1.2, 5.55), .40, "lag", (.45, 1, 1)) for x in (-3.0, -1.0)]; [b.cyl((x, -1.2, 5.55), (x+.06, -1.2, 5.55), .412, "steel", n=28) for x in (-2.8, -2.0, -1.2)]; [b.box((x, -1.2, 5.20), (.14, .6, .32), "steel", .01) for x in (-2.7, -1.3)]; b.pipe([(-.9, -1.2, 5.55), (.3, -1.2, 5.55), (.3, .6, 5.55), (.9, .6, 5.55)], .055, "bare")
    b.box((-3.2, 1.5, 5.16), (1.1, 1.1, .16), "steel", .02); b.box((-3.2, 1.5, 5.27), (.96, .96, .08), "orange", .02); b.cyl((-3.45, 1.15, 5.36), (-2.95, 1.15, 5.36), .025, "yellow", n=6)
    for p, q in (((-4.5, -3.0), (4.5, -3.0)), ((4.5, -3.0), (4.5, 3.0)), ((4.5, 3.0), (-4.5, 3.0)), ((-4.5, 3.0), (-4.5, 1.8)), ((-4.5, .9), (-4.5, -3.0))): p, q = V((*p, 5.1)), V((*q, 5.1)); k = max(1, round((q-p).length/1.5)); [b.cyl(p+V((0, 0, z)), q+V((0, 0, z)), .024, "yellow", n=6) for z in (.5, .98)]; [b.cyl(p.lerp(q, i/k), p.lerp(q, i/k)+V((0, 0, .98)), .028, "yellow", n=6) for i in range(k+1)]
    [b.cyl((-4.86, y, -.6), (-4.86, y, 6.08), .028, "yellow", n=6) for y in (1.1, 1.6)]; [b.cyl((-4.86, 1.1, -.4+i*.32), (-4.86, 1.6, -.4+i*.32), .020, "yellow", n=5) for i in range(18)]
    # what it stands on: beams, and legs that go down into the rock
    for y in (-2.6, 2.6): b.box((0, y, -.10), (9.3, .26, .36), "steel", .02); [b.box((x, y*1.0, -.10), (.10, .34, .30), "grey", .01) for x in (-3.6, -1.2, 1.2, 3.6)]
    for x in (-4.1, 0, 4.1): b.box((x, 0, -.16), (.22, 5.3, .26), "steel", .02); [(b.cyl((x, y, -5.2), (x, y, -.25), .15, "steel", n=14), b.cyl((x, y, -.42), (x, y, -.28), .30, "steel", n=14)) for y in (-2.6, 2.6)]; b.cyl((x, -2.6, -.5), (x, 2.6, -3.2), .05, "steel", n=6); b.cyl((x, 2.6, -.5), (x, -2.6, -3.2), .05, "steel", n=6)
    for y in (-1.4, 1.4): b.box((-8.7, y, -.02), (7.0, .24, .32), "steel", .02); [b.cyl((x, y, -5.2), (x, y, -.15), .13, "steel", n=12) for x in (-11.7, -8.7, -5.7)]
    # the tanks: quilted lagging under straps, painted ends with their weld, a number, a valve and a relief on each
    def wheel(p, n_, r): p, n_ = V(p), V(n_).normalized(); q = n_.to_track_quat("Z", "Y"); w = [p+q @ V((math.cos(i/14*math.tau)*r, math.sin(i/14*math.tau)*r, 0)) for i in range(14)]; [b.cyl(w[i], w[(i+1) % 14], r*.11, "orange", n=6, cap=False) for i in range(14)]; [b.cyl(w[i], p, r*.08, "orange", n=5) for i in (0, 5, 9)]; b.cyl(p-n_*r*1.6, p+n_*r*.15, r*.13, "bare", n=8)
    def flange(p, d, r): p, d = V(p), V(d).normalized(); q = d.to_track_quat("Z", "Y"); [b.cyl(p+d*(k*.045-.020), p+d*(k*.045+.020), r, "steel", n=22) for k in (-1, 1)]; [b.cyl(p+q @ V((math.cos(t)*r*.84, math.sin(t)*r*.84, -.09)), p+q @ V((math.cos(t)*r*.84, math.sin(t)*r*.84, .09)), r*.075, "bare", n=6) for t in [i/8*math.tau for i in range(8)]]
    def valve(p, d, up, r): p, d, up = V(p), V(d).normalized(), V(up).normalized(); b.cyl(p-d*r*1.5, p, r*1.0, "grey", r2=r*1.45, n=18); b.cyl(p, p+d*r*1.5, r*1.45, "grey", r2=r, n=18); b.cyl(p, p+up*r*2.5, r*.72, "grey", n=16); b.cyl(p+up*r*2.3, p+up*r*2.6, r*1.05, "steel", n=16); wheel(p+up*r*4.0, up, r*1.5); [flange(p+d*k*r*1.75, d, r*1.55) for k in (-1, 1)]
    for i in range(3):
        c = -6.4-i*2.3; b.cyl((c, -1.92, 1.6), (c, 2.04, 1.6), 1.0, "lag", n=44, cap=False)
        for e, y in ((-1, -1.92), (1, 2.04)): b.ball((c, y, 1.6), .985, "pale", (1, .42, 1)); [b.cyl((c, y+e*h_, 1.6), (c, y+e*(h_+w), 1.6), r_, "bare", n=44, cap=False) for h_, w, r_ in ((-.02, .035, 1.006),)]; r_ = .60; h_ = .42*math.sqrt(.985**2-r_**2); w = [V((c+math.cos(t)*r_, y+e*h_, 1.6+math.sin(t)*r_)) for t in [j/36*math.tau for j in range(36)]]; [b.cyl(w[j], w[(j+1) % 36], .014, "bare", n=5, cap=False) for j in range(36)]  # where the crown is welded to the knuckle
        for y in (-1.45, -.62, .20, 1.02, 1.72): b.cyl((c, y-.035, 1.6), (c, y+.035, 1.6), 1.018, "steel", n=44, cap=False); b.box((c+.93, y, 2.05), (.07, .13, .16), "bare", .01, Matrix.Rotation(-.45, 3, "Y").to_quaternion())
        for t in (.5, 2.64): b.box((c+math.cos(t)*1.004, .06, 1.6+math.sin(t)*1.004), (.02, 3.9, .07), "lag", 0, Matrix.Rotation(-t, 3, "Y").to_quaternion())
        for y in (-1.4, 1.4): b.box((c, y, .42), (1.75, .24, .62), "steel", .03); [b.box((c+k*.72, y, .82), (.30, .24, .62), "steel", .02, Matrix.Rotation(-k*.55, 3, "Y").to_quaternion()) for k in (-1, 1)]; [b.cyl((c+k*.78, y, .12), (c+k*.78, y, .24), .06, "bare", n=6) for k in (-1, 1)]
        b.text(str(i+1), (c, 2.452, 1.76), .56, (-1, 0, 0), (0, 0, 1)); b.text("N2  4 t", (c, 2.440, 1.35), .13, (-1, 0, 0), (0, 0, 1)); b.text(str(i+1), (c, -2.342, 1.66), .56, (1, 0, 0), (0, 0, 1))
        b.cyl((c, 1.2, 2.5), (c, 1.2, 3.4), .13, "lag", n=16); valve((c, 1.2, 2.98), (0, 0, 1), (0, 1, 0), .13); b.cyl((c, .55, 2.55), (c, .55, 2.80), .06, "steel", n=10); b.cyl((c, .55, 2.80), (c, .55, 3.02), .085, "bare", n=12); b.cyl((c, .55, 3.02), (c-.22, .55, 3.10), .045, "bare", n=8)  # a relief, pointing away from people
        b.pipe([(c+.42, 2.30, .92), (c+.42, 2.72, .80), (c+.42, 2.72, .30)], .045, "bare", False); valve((c+.42, 2.72, .55), (0, 0, 1), (0, 1, 0), .055)
    b.cyl((-11.4, 1.2, 3.4), (-4.4, 1.2, 3.4), .17, "lag", n=20); b.ball((-11.4, 1.2, 3.4), .17, "lag"); [b.cyl((x, 1.2, 3.4), (x+.05, 1.2, 3.4), .180, "steel", n=20) for x in (-10.6, -9.4, -8.2, -7.2, -5.9, -5.2)]; flange((-4.72, 1.2, 3.4), (1, 0, 0), .27); b.cyl((-4.62, 1.2, 3.4), (-4.48, 1.2, 3.4), .34, "steel", n=22)
    b.cyl((-11.4, 2.72, .30), (-5.4, 2.72, .30), .06, "bare", n=10)
    # the pipe to the horn: lagged, strapped, a valve by the wall, a flange at each bend, two stands
    pp = [V((4.4, 0, 3.6)), V((8, 0, 3.6)), V((13, 0, 1.6)), V((17, 0, 1.6))]
    for p, q in zip(pp, pp[1:]): b.cyl(p, q, .30, "lag", n=24); d = (q-p).normalized(); L = (q-p).length; [b.cyl(p+d*(.8+i*.95), p+d*(.86+i*.95), .312, "steel", n=24, cap=False) for i in range(int((L-.8)/.95))]; [flange(p+d*w, d, .44) for w in (.55, L-.55) if not (p is pp[0] and w == .55)]
    for p in pp[1:3]: b.ball(p, .33, "lag")
    b.cyl((4.5, 0, 3.6), (4.62, 0, 3.6), .56, "steel", n=28); [b.cyl((4.6, math.cos(t)*.47, 3.6+math.sin(t)*.47), (4.67, math.cos(t)*.47, 3.6+math.sin(t)*.47), .035, "bare", n=6) for t in [i/10*math.tau for i in range(10)]]; valve((5.75, 0, 3.6), (1, 0, 0), (0, 0, 1), .30)
    for x, z in ((8.0, 3.2), (13.0, 1.2)): b.cyl((x, 0, -5.2), (x, 0, z-.12), .12, "steel", n=12); b.box((x, 0, z-.06), (.6, .8, .12), "steel", .02); [b.cyl((x, k*.34, z-.05), (x, k*.34, z+.42), .025, "bare", n=6) for k in (-1, 1)]
    [b.cyl((x, 0, z-.4), (x, k*1.4, -4.6), .06, "steel", n=8) for x, z in ((8.0, 3.2), (13.0, 1.2)) for k in (-1, 1)]
RIME = []
@model
def WkRime(b):  # frost on the cold plant, and only where the cold gets out: valves, bends, the underside of the tanks. It grows there in needles, longest at the coldest spot. Nothing hangs: there is no weight here and no water, only vapour
    N = random.Random(23); k = b.slot("white"); fr = lambda p, f: noise.noise(V(p)*f)
    def needle(p, d, L, r):  # one crystal: a flat three-sided splinter
        p, d = V(p), V(d).normalized(); q = d.to_track_quat("Z", "Y"); t = N.random()*2; v = [b.bm.verts.new(p-d*.02+q @ V((math.cos(t+i*math.tau/3)*r*(.4 if i else 1), math.sin(t+i*math.tau/3)*r*(.4 if i else 1), 0))) for i in range(3)]; w = b.bm.verts.new(p+d*L); RIME.extend((.86, .86, .86, 1))
        for i in range(3): b.bm.faces.new((v[i], v[(i+1) % 3], w)).material_index = k
    def tuft(p, n, L): p, n = V(p), V(n).normalized(); [needle(p+V((N.gauss(0, .02), N.gauss(0, .02), N.gauss(0, .02))), n+V((N.uniform(-1, 1), N.uniform(-1, 1), N.uniform(-1, 1)))*.85, L*N.uniform(.25, 1.0)**1.5, .006+L*.07) for _ in range(N.randint(5, 9))]
    def skin(P, nu, nv, thick):  # a crust over a round thing: P gives the place and the way out. It ends where it is thin
        VS = []
        for i in range(nu+1):
            for j in range(nv+1): p, n = P(i/nu, j/nv); t = thick(p)+.45*fr(p, 3.1)+.35*fr(p, 8.); VS.append((b.bm.verts.new(p+n*(.006+.060*max(0, t)*(1+1.3*fr(p, 14.)+.8*fr(p, 29.)))), t)); RIME.append(min(1, max(0, .5+t*1.6)))
        for i in range(nu):
            for j in range(nv):
                q = [VS[a*(nv+1)+c] for a, c in ((i, j), (i+1, j), (i+1, j+1), (i, j+1))]
                if max(t for _, t in q) > -.25: f = b.bm.faces.new([v for v, _ in q]); f.material_index = k; f.smooth = True
    def round_(a, c, r, cold, reach, n, L, nu=18, nv=26):  # along a pipe from a to c, thickest at `cold`
        a, c, cold = V(a), V(c), V(cold); q = (c-a).to_track_quat("Z", "Y"); l = (c-a).length; P = lambda u_, v: (a+q @ V((math.cos(math.tau*v)*r, math.sin(math.tau*v)*r, l*u_)), q @ V((math.cos(math.tau*v), math.sin(math.tau*v), 0))); skin(P, nu, nv, lambda p: .62-(p-cold).length/reach)
        for _ in range(n):
            u_ = N.random(); p, o = P(u_, N.random()); g = 1-(p-cold).length/reach+.4*fr(p, 2.6)
            if g > .12: tuft(p, o, L*(.25+.75*min(1, g)))
    for i in range(3):
        c = -6.4-i*2.3; round_((c, 1.2, 2.62), (c, 1.2, 3.34), .20, (c, 1.2, 2.92), .52, 90, .13); round_((c, 1.2, 2.98), (c, 1.55, 2.98), .115, (c, 1.2, 2.98), .42, 26, .10, 10, 18); round_((c-.45, 1.2, 3.4), (c+.45, 1.2, 3.4), .18, (c, 1.2, 3.4), .42, 34, .10, 20, 26)
        def under(u_, v, c=c): t = -math.pi/2+(v-.5)*2.5; n = V((math.cos(t), 0, math.sin(t))); return V((c, -1.9+3.92*u_, 1.6))+n*1.004, n
        low = lambda p, c=c: 1.15*max(0, 1.05-(p.z-.6)/.62)-.62+.5*fr((p.x*.6, p.y*.55, c), 1); skin(under, 40, 26, low)
        for _ in range(420):
            p, n = under(N.random(), .5+N.gauss(0, .17)); g = low(p)+.3*fr(p, 2.6)
            if g > .10: tuft(p, n, .04+.12*min(1, g))
        round_((c+.42, 2.72, .36), (c+.42, 2.72, .80), .075, (c+.42, 2.72, .60), .34, 30, .08, 12, 14)
    round_((5.05, 0, 3.6), (6.45, 0, 3.6), .43, (5.75, 0, 3.6), .80, 170, .20, 26, 32); round_((5.75, 0, 3.7), (5.75, 0, 4.45), .25, (5.75, 0, 3.8), .62, 60, .15, 18, 26)
    for p, a, c in (((8, 0, 3.6), (7.0, 0, 3.6), (8.93, 0, 3.23)), ((13, 0, 1.6), (12.07, 0, 1.97), (14.0, 0, 1.6))): round_(a, p, .345, p, .85, 95, .17, 18, 26); round_(p, c, .345, p, .85, 95, .17, 18, 26)
    round_((4.63, 0, 3.6), (5.0, 0, 3.6), .33, (4.63, 0, 3.6), .5, 40, .12, 10, 30); round_((-5.0, 1.2, 3.4), (-4.52, 1.2, 3.4), .22, (-4.55, 1.2, 3.4), .5, 40, .11, 14, 24)
@model
def WkDish(b):  # 84 m of glass with a platinum skin, on ribs: the mast stands through the middle of it
    f = 52.; N, Q = 48, 9; k0, k1, k2 = b.slot("white"), b.slot("steel"), b.slot("grey"); S_ = []
    for d in (0, -.22):  # the skin and its back
        rows = [[b.bm.verts.new((math.cos(i/N*math.tau)*r, math.sin(i/N*math.tau)*r, 6+r*r/(4*f)+d)) for i in range(N)] for r in [5+37*j/Q for j in range(Q+1)]]; S_.append(rows)
        for p, q in zip(rows, rows[1:]):
            for i in range(N): fc = b.bm.faces.new((p[i], p[(i+1) % N], q[(i+1) % N], q[i])); fc.material_index = k2 if d else k0; fc.smooth = True
    for r in (0, Q):  # closed at both rims, so that the two sides face outwards
        for i in range(N): b.bm.faces.new((S_[0][r][i], S_[0][r][(i+1) % N], S_[1][r][(i+1) % N], S_[1][r][i])).material_index = k2
    for i in range(24):  # the seams between panels
        a = i/24*math.tau; pts = [V((math.cos(a)*r, math.sin(a)*r, 6.02+r*r/(4*f))) for r in (5, 14, 23, 32, 41.9)]; [b.box((p+q)/2, ((q-p).length, .10, .04), "grey", 0, (q-p).to_track_quat("X", "Z")) for p, q in zip(pts, pts[1:])]
    for r in (18, 27, 35): [b.box(V((math.cos(a)*r, math.sin(a)*r, 6.02+r*r/(4*f))), (.10, r*math.tau/48, .04), "grey", 0, Matrix.Rotation(a, 3, "Z").to_quaternion()) for a in [(i+.5)/48*math.tau for i in range(48)]]
    for i in range(24):
        a = i/24*math.tau; c, s = math.cos(a), math.sin(a)
        for j in range(6): r, q = 5+37*j/6, 5+37*(j+1)/6; dz = 3.2*(1-j/6)+.6; d2 = 3.2*(1-(j+1)/6)+.6; b.cyl((c*r, s*r, 6+r*r/(4*f)-dz), (c*q, s*q, 6+q*q/(4*f)-d2), .16, "grey", n=6); b.cyl((c*q, s*q, 6+q*q/(4*f)-.1), (c*q, s*q, 6+q*q/(4*f)-d2), .10, "grey", n=5)
    for r in (17.3, 29.7, 42): dz = 6+r*r/(4*f)-.6; [b.cyl((math.cos(i/48*math.tau)*r, math.sin(i/48*math.tau)*r, dz), (math.cos((i+1)/48*math.tau)*r, math.sin((i+1)/48*math.tau)*r, dz), .17, "grey", n=6, cap=False) for i in range(48)]
    b.cyl((0, 0, 2.6), (0, 0, 6.4), 4.0, "grey", r2=5.4, n=32)
@model
def WkStack(b):  # goods waiting to be built in: beams, a crate, a coil, on one pallet
    b.box((0, 0, .15), (6, 4, .3), "grey", .03)
    for j in range(3):
        for i in range(4): b.box((-.9, -1.4+i*.62, .5+j*.42), (4, .5, .34), "steel" if (i+j) % 3 else "orange", .02)
    b.box((2.1, .9, 1.0), (1.4, 1.5, 1.4), "white", .06); b.cyl((2.1, -1.1, .9), (2.1, -.2, .9), .6, "dark", n=20)
    for k in (-2, .2): b.box((k, -.47, 1.53), (.12, 2.44, .05), "yellow", 0); [b.box((k, -.47+j*1.22, .92), (.12, .05, 1.26), "yellow", 0) for j in (-1, 1)]
out = "OUT"+KEEP.split("\nOUT", 1)[1].replace('bpy.ops.object.bake(type="AO", target="VERTEX_COLORS");', 'bpy.ops.object.bake(type="AO", target="VERTEX_COLORS"); scuff(me); tone(me, names);').replace('PAL.index(names[p.material_index])+.5)/16, .9 if', 'PAL.index(TONE.get(names[p.material_index], names[p.material_index:][:1])[0])+.5)/16, .9 if names[p.material_index] == "lag" or').replace("me.materials.append(kit)", "me.materials.append(frost if n == \"WkRime\" else kit); [setattr(c, \"color\", (c.color[0], RIME[me.loops[i].vertex_index], 0, 1)) for i, c in enumerate(me.color_attributes[\"AO\"].data) if n == \"WkRime\"]"); frost = bpy.data.materials.new("Y_frost"); exec(out.split("\nif LOOK:", 1)[0])
if LOOK:  # every model at the same size on one sheet
    n = len(O_); w = math.ceil(math.sqrt(n*1.5)); d = V((.45, -1, .55)).normalized(); q = (-d).to_track_quat("-Z", "Y"); X, Y_ = q @ V((1, 0, 0)), q @ V((0, 1, 0)); hs = math.ceil(n/w)
    for i, o in enumerate(O_.values()):
        bb = [V(k) for k in o.bound_box]; c = sum(bb, V())/8; k = .94/max(max(abs((v-c) @ X) for v in bb)*2, max(abs((v-c) @ Y_) for v in bb)*2); o.hide_render = False; o.scale = (k, k, k); o.location = X*(i % w-(w-1)/2)-Y_*(i//w-(hs-1)/2)-c*k
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = "ORTHO"; cam.data.ortho_scale = max(w, hs); cam.location = d*30; cam.rotation_euler = q.to_euler()
    s = bpy.data.objects.new("s", bpy.data.lights.new("s", "SUN")); s.data.energy = 4.5; s.data.angle = .01; s.rotation_euler = (.7, .35, .5); sc.collection.objects.link(s); sc.world.color = (.03, .03, .033); sc.view_settings.view_transform = "AgX"; sc.render.resolution_x = 320*w; sc.render.resolution_y = 320*hs; sc.cycles.samples = 24; sc.render.filepath = A[0]; bpy.ops.render.render(write_still=True)
