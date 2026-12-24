"""The five Works, as far as they can be seen from Yard 3: one mesh for each thing a stage adds. Metres, one material, the finish picked by the second UV as in people.py.
blender -b --factory-startup -P art/blender/works.py -- [sheet.png|-] [only,names]   A sheet is a look at them and exports nothing.
Budget: 12,000 triangles for the largest, 18,000 for the pit's collar, which the camera goes up to, lighter copies are made on import. They are seen from 300 to 700 m, where a pixel is 15 to 30 cm: nothing thinner than that unless it can be lost without a flicker."""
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
        if i % 2 == 0: b.cyl((c*13, s*13, 1.7), (c*13, s*13, 3.5), .12, "yellow", n=8); b.box((c*12.86, s*12.86, 3.55), (.40, 1.1, .5), "dark", .03, q); b.box((c*12.63, s*12.63, 3.55), (.06, 1.0, .40), "lamp", 0, q)
    b.cyl((0, 0, -7.2), (0, 0, -7), 10.7, "dark", n=48); shell(b, [(-7, 10.75), (.6, 10.75)], "dark", t=.3, n=48); [shell(b, [(z, 10.5), (z+.3, 10.5)], "steel", t=.25, n=48) for z in (-5, -2.6)]
    for k in (-1, 1): b.box((k*7, 0, 1.0), (1.0, 22, 1.1), "grey", .06); b.box((k*7, 0, 1.75), (2.6, 3.4, .5), "steel", .04); b.cyl((k*7, 0, 1.9), (k*7, 0, 3.2), .75, "orange", n=28); b.cyl((k*7, 0, 3.2), (k*7, 0, 3.6), .5, "steel", n=24)  # one grip for each strand
    b.box((16.4, 0, 1.2), (4.2, 6, 2.6), "white", .12); b.box((14.27, 1.2, 1.3), (.06, 1.5, .7), "lamp", 0); b.panels((16.4, 0, 1.2), (4.2, 6, 2.6), "y-", 3, 1); b.cyl((17.4, -2, 2.5), (17.4, -2, 5), .05, "steel", n=6)  # the winch hut
    for i in range(n):  # what holds each segment down, and the joint to the next one
        a = i/n*math.tau; c, s_ = math.cos(a), math.sin(a); q = Matrix.Rotation(a, 3, "Z").to_quaternion(); b.box((c*12.35, s_*12.35, 1.73), (1.5, .8, .07), "steel", 0, q)
        for k in (-1, 1): x, y = 12.35*c-k*.62*s_, 12.35*s_+k*.62*c; b.cyl((x+c*1.05, y+s_*1.05, 1.7), (x+c*1.05, y+s_*1.05, 2.02), .13, "bare", n=6)
        b.box((c*13.74, s_*13.74, .35), (.10, 1.9, .9), "grey", .02, q); b.cyl((c*13.5, s_*13.5, -.6), (c*15.0, s_*15.0, -.9), .13, "steel", n=6); b.cyl((c*15.0, s_*15.0, -1.3), (c*15.0, s_*15.0, -.35), .20, "bare", n=6)
    hose = lambda pts, r, m: [b.cyl(p, q, r, m, n=6, cap=False) for p, q in zip(pts, pts[1:])]
    for k, m in ((-1, "dark"), (0, "orange"), (1, "dark")):  # power and signal, from the hut to both grips
        hose([(14.4, k*.42-1.6, .5), (13.95, k*.42-1.6, 1.9), (11.2, k*.42-1.6, 1.95), (9.6, k*.42-1.5, 1.45), (8.4, k*.3-.6, 2.05)], .10, m)
    hose([(8.0, -1.4, 1.75), (6.0, -9.6, 1.9), (0, -11.9, 1.95), (-6.0, -9.6, 1.9), (-8.0, -1.4, 1.75)], .11, "dark")
    b.cyl((17.0, 4.6, 1.0), (17.0, 6.0, 1.0), 1.0, "dark", n=24); [b.cyl((17.0, y, 1.0), (17.0, y+.12, 1.0), 1.5, "orange", n=28) for y in (4.5, 6.0)]; [b.box((17.0+k*.9, 5.3, -.3), (.25, 2.2, .5), "steel", .03) for k in (-1, 1)]; [b.cyl((17.0, 4.6+i*.2, 1.0), (17.0, 4.68+i*.2, 1.0), 1.04, "grey", n=24, cap=False) for i in range(1, 7)]; b.panels((16.4, 0, 1.2), (4.2, 6, 2.6), "x+", 4, 2); b.panels((16.4, 0, 1.2), (4.2, 6, 2.6), "z+", 2, 3); b.box((17.2, 3.03, 1.0), (1.1, .08, 2.0), "orange", .02); b.box((15.6, 3.04, 1.7), (1.1, .06, .55), "lamp", 0); b.box((17.2, 3.35, -.15), (1.4, .7, .2), "steel", .02); b.box((15.7, 1.9, 2.75), (1.2, .9, .5), "grey", .05); b.cyl((15.7, 1.9, 3.0), (15.7, 1.9, 3.06), .32, "dark", n=16); [b.box((16.4+i*2.12, j*3.02, 1.2), (.16, .16, 2.66), "steel", .02) for i in (-1, 1) for j in (-1, 1)]  # the drum the pilot line came on
    b.cyl((0, 0, 1.55), (0, 0, 1.75), .9, "steel", n=20); [b.box((x, 0, 1.45), (6.2, .5, .4), "grey", .04) for x in (-3.6, 3.6)]; b.cyl((0, 0, 1.75), (0, 0, 2.5), .26, "orange", n=16)  # the first cord goes up from the middle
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
def WkHut(b):  # the cold room: frost on the outside, a lit slot, coats within
    b.box((0, 0, 2.4), (9, 6, 4.8), "white", .3); b.box((0, 0, 5.1), (9.5, 6.5, .5), "white", .16); b.box((0, -3.03, 2.9), (3.6, .05, .5), "lamp", 0); b.box((3.2, -3.05, 1.6), (1.3, .08, 2.8), "orange", .03)
    for i in range(3): b.cyl((-6.4-i*2.3, -2, 1.6), (-6.4-i*2.3, 2.2, 1.6), 1.0, "white", n=20); b.cyl((-6.4-i*2.3, 1.2, 2.5), (-6.4-i*2.3, 1.2, 3.4), .18, "white", n=8)
    b.pipe([(4.4, 0, 3.6), (8, 0, 3.6), (13, 0, 1.6), (17, 0, 1.6)], .34, "white", False)
    b.cyl((-11.2, 1.2, 3.4), (-4.4, 1.2, 3.4), .2, "white", n=8)
    for i in range(46): x, y = R.uniform(-4.4, 4.4), R.choice((-3.05, 3.05)); h = R.uniform(.15, .8); b.cyl((x, y, 5.0), (x, y, 5.0-h), R.uniform(.05, .10), "bare" if i % 4 == 0 else "white", r2=.01, n=6)  # icicles that grew towards the cold pipe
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
out = "OUT"+KEEP.split("\nOUT", 1)[1]; exec(out.split("\nif LOOK:", 1)[0])
if LOOK:  # every model at the same size on one sheet
    n = len(O_); w = math.ceil(math.sqrt(n*1.5)); d = V((.45, -1, .55)).normalized(); q = (-d).to_track_quat("-Z", "Y"); X, Y_ = q @ V((1, 0, 0)), q @ V((0, 1, 0)); hs = math.ceil(n/w)
    for i, o in enumerate(O_.values()):
        bb = [V(k) for k in o.bound_box]; c = sum(bb, V())/8; k = .94/max(max(abs((v-c) @ X) for v in bb)*2, max(abs((v-c) @ Y_) for v in bb)*2); o.hide_render = False; o.scale = (k, k, k); o.location = X*(i % w-(w-1)/2)-Y_*(i//w-(hs-1)/2)-c*k
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = "ORTHO"; cam.data.ortho_scale = max(w, hs); cam.location = d*30; cam.rotation_euler = q.to_euler()
    s = bpy.data.objects.new("s", bpy.data.lights.new("s", "SUN")); s.data.energy = 4.5; s.data.angle = .01; s.rotation_euler = (.7, .35, .5); sc.collection.objects.link(s); sc.world.color = (.03, .03, .033); sc.view_settings.view_transform = "AgX"; sc.render.resolution_x = 320*w; sc.render.resolution_y = 320*hs; sc.cycles.samples = 24; sc.render.filepath = A[0]; bpy.ops.render.render(write_still=True)
