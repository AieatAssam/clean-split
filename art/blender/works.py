"""The five Works, as far as they can be seen from Yard 3: one mesh for each thing a stage adds. Metres, one material, the finish picked by the second UV as in people.py.
blender -b --factory-startup -P art/blender/works.py -- [sheet.png|-] [only,names]   A sheet is a look at them and exports nothing.
Budget: 105,000 triangles for the slip, 80,000 for the cold plant, 60,000 for the relay, 50,000 for the frost, 30,000 or less for the rest. A finished stage is shown from 20 to 90 m, so real joints and rails are worth their price there; lighter copies are made on import for everywhere else."""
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
TONE = dict(lag=("white", .9, .42), pale=("white", .5, .60), dish=("white", .5, .40), dish2=("white", .5, .34), dish3=("white", .5, .46), pane=("lamp", .5, 1), ice=("orange", .5, 1))  # two more finishes out of the white: cloth lagging and duller paint. Which row, cloth or paint, and how far the baked shade is taken down
for n_ in TONE: MAT[n_] = MAT["white"].copy(); MAT[n_].name = "Y_"+n_
def tone(me, names):
    c = me.color_attributes["AO"].data
    for p in me.polygons:
        if (k := TONE.get(names[p.material_index])):
            for l in p.loop_indices: r, g, z, _ = c[l].color; c[l].color = (r*k[2], g*k[2], z*k[2], 1)
def panes(me, names, q):  # where on its window each corner lies: across in the row, up in the height. The dish is told from other white by its height
    for p in me.polygons:
        k = names[p.material_index]; n = p.normal
        if k.startswith("dish"): c = p.center; h = math.sin(int(math.atan2(c.y, c.x) % math.tau/math.tau*24)*12.99+(0 if math.hypot(c.x, c.y) < 18.9 else 1 if math.hypot(c.x, c.y) < 30.2 else 2)*78.23)*43758.5; [setattr(q.data[l], "uv", ((.1+.8*(h-math.floor(h)))/16, .65)) for l in p.loop_indices]
        if k != "pane": continue
        s = V((0, 0, 1)).cross(n); s = s.normalized() if s.length > .1 else V((1, 0, 0)); u_ = n.cross(s); c = [me.vertices[me.loops[l].vertex_index].co for l in p.loop_indices]; a, z = [x.dot(s) for x in c], [x.dot(u_) for x in c]; w, h = max(1e-4, max(a)-min(a)), max(1e-4, max(z)-min(z))
        for l, x, y in zip(p.loop_indices, a, z): q.data[l].uv = ((5.1+.8*(x-min(a))/w)/16, .62+.34*(y-min(z))/h)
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
# ---- parts the big works share
def rope_(b, pts, r, m, n=6): [b.cyl(p, q, r, m, n=n, cap=False) for p, q in zip(pts, pts[1:])]
def sag(p, q, d, n=8): p, q = V(p), V(q); return [p.lerp(q, i/n)-V((0, 0, d*4*(i/n)*(1-i/n))) for i in range(n+1)]
def hrail(b, pts, h=1.1, gap=2.0, m="yellow"):  # a hand rail with a knee rail and a kick plate, thin
    for p, q in zip(pts, pts[1:]):
        p, q = V(p), V(q); n = max(1, round((q-p).length/gap)); up = V((0, 0, 1))
        for z, r in ((h, .032), (h*.52, .024)): b.cyl(p+up*z, q+up*z, r, m, n=5, cap=False)
        for i in range(n+1): c = p.lerp(q, i/n); b.cyl(c, c+up*h, .028, m, n=5, cap=False)
def lad(b, p, q, out, w=.5, cage=False):  # a ladder from p to q, `out` the way its climber stands
    p, q, out = V(p), V(q), V(out).normalized(); d = (q-p).normalized(); s = d.cross(out).normalized()*w/2; [b.cyl(p+s*k, q+s*k, .035, "yellow", n=5) for k in (-1, 1)]; n = int((q-p).length/.32); [b.cyl(p+d*(.2+i*.32)-s, p+d*(.2+i*.32)+s, .020, "steel", n=4, cap=False) for i in range(n)]
    if cage:
        for i in range(int((q-p).length/1.6)): c = p+d*(2.4+i*1.6); (c-p).length < (q-p).length and rope_(b, [c+s*math.cos(a)*1.4+out*math.sin(a)*.75 for a in [k/6*math.pi for k in range(7)]], .022, "yellow", 4)
        for a in (.7, 1.57, 2.44): o = s*math.cos(a)*1.4+out*math.sin(a)*.75; b.cyl(p+d*2.4+o, q+o, .018, "yellow", n=4, cap=False)
def head(b, p, aim, w=1.2, n=3):  # a bank of work lamps: hooded cases with a small deep-set lens each, so that the light has edges
    p, d = V(p), V(aim).normalized(); q = d.to_track_quat("X", "Z"); s = q @ V((0, 1, 0)); u_ = q @ V((0, 0, 1)); b.box(p-d*.18, (.10, w, .10), "steel", 0, q)
    for i in range(n): c = p+s*((i+.5)/n-.5)*w; b.box(c, (.30, w/n*.86, .34), "dark", .02, q); b.box(c+d*.155, (.02, w/n*.60, .16), "lamp", 0, q); b.box(c+d*.25+u_*.16, (.22, w/n*.86, .02), "dark", 0, q)
def mastlamp(b, x, y, z, h, aim, two=False):  # a three-legged lattice post, a switch box, a ladder, one bank of lamps or two
    c = [V((x+math.cos(a)*.34, y+math.sin(a)*.34, 0)) for a in (.5, 2.594, 4.689)]
    for p in c: b.cyl(p+V((0, 0, z)), p+V((0, 0, z+h)), .05, "yellow", n=6)
    m = int(h/.9); [b.cyl(c[(i+k) % 3]+V((0, 0, z+i*h/m)), c[(i+k+1) % 3]+V((0, 0, z+(i+1)*h/m)), .026, "yellow", n=4, cap=False) for i in range(m) for k in (0, 1, 2)]
    b.box((x, y, z+.05), (1.0, 1.0, .10), "steel", .01); b.box((x+.42, y, z+1.3), (.2, .4, .6), "grey", .02); b.cyl((x+.42, y, z+1.0), (x+.42, y, z+.1), .03, "dark", n=5); d = V((aim[0]-x, aim[1]-y, 0)).normalized(); head(b, (x, y, z+h+.25), d+V((0, 0, -.75)), 1.5, 3); two and head(b, (x, y, z+h-.7), -d+V((0, 0, -.9)), 1.0, 2)
def plate_(b, c, d, n=None):  # a floor panel: grating on a frame, a little uneven in tone
    b.box(c, d, "deck" if R.random() > .14 else "grey", .02)
def window(b, c, w, h, n_, lit="lamp", bars=2):  # a deep frame, lit glass set back in it, a sill and a hood. n_: the way out, along x or y
    c, n_ = V(c), V(n_).normalized(); q = n_.to_track_quat("X", "Z"); s = q @ V((0, 1, 0)); u_ = V((0, 0, 1)); b.box(c-n_*.03, (.05, w, h), "pane" if lit == "lamp" else lit, 0, q)
    for k in (-1, 1): b.box(c+s*k*(w/2+.05)+n_*.06, (.24, .10, h+.2), "grey", .01, q); b.box(c+u_*k*(h/2+.05)+n_*.06, (.24, w+.2, .10), "grey", .01, q)
    for i in range(bars): b.box(c+s*((i+1)/(bars+1)-.5)*w+n_*.02, (.08, .05, h), "dark", 0, q)
    b.box(c+u_*(h/2+.16)+n_*.24, (.50, w+.3, .04), "dark", 0, q)
def bottles(b, x, y, z, n, m="white"):  # gas in a rack
    b.box((x, y, z+.06), (n*.32+.16, .5, .12), "steel", .01); [b.cyl((x+(i-(n-1)/2)*.32, y, z+.12), (x+(i-(n-1)/2)*.32, y, z+1.45), .13, m if i % 3 else "orange", n=12) or b.cyl((x+(i-(n-1)/2)*.32, y, z+1.45), (x+(i-(n-1)/2)*.32, y, z+1.66), .13, "steel", r2=.04, n=10) for i in range(n)]
    for h in (.55, 1.2): b.box((x, y+.17, z+h), (n*.32+.12, .03, .05), "steel", 0)
def boxes(b, x, y, z, seed, m=("orange", "grey", "pale", "steel")):  # a pile of cases: each on skids, a lid with its clasps, irons on the corners, a grip at each end, two straps, and a card on the side that says what is in it
    N = random.Random(seed)
    for i in range(N.randint(2, 4)):
        for j in range(N.randint(1, 3)):
            w = N.uniform(.8, 1.2); c = V((x+i*1.3+N.uniform(-.06, .06), y+N.uniform(-.06, .06), z+.36+j*.72)); q = Matrix.Rotation(N.uniform(-.06, .06), 3, "Z").to_quaternion(); mm = m[N.randrange(len(m))]; at = lambda *o: c+(q @ V(o))
            b.box(at(0, 0, .03), (w, .9, .56), mm, .02, q); b.box(at(0, 0, .31), (w+.03, .93, .07), mm, .015, q); [b.box(at(k*w*.30, 0, -.30), (.10, .86, .08), "dark", .01, q) for k in (-1, 1)]; [b.box(at(k*w*.32, 0, .03), (.05, .935, .64), "dark", 0, q) for k in (-1, 1)]
            for e in (-1, 1):
                [b.box(at(k*(w/2-.035), e*.445, h), (.09, .03, .09), "steel", 0, q) for k in (-1, 1) for h in (-.21, .23)]; [b.box(at(k*w*.13, e*.458, .27), (.07, .02, .10), "bare", 0, q) for k in (-1, 1)]
                b.box(at(w*.02, e*.453, .02), (.30, .008, .20), "white", 0, q); [b.box(at(w*.02-.03+.02*(l % 2), e*.459, .08-l*.04), (.20-.04*(l % 2), .004, .014), "dark", 0, q) for l in range(4)]
                b.pipe([at(e*(w/2+.005), -.13, .12), at(e*(w/2+.06), -.10, .05), at(e*(w/2+.06), .10, .05), at(e*(w/2+.005), .13, .12)], .014, "dark", False)
def drum_(b, x, y, z, m="orange"): b.cyl((x, y, z), (x, y, z+.9), .30, m, n=16); [b.cyl((x, y, z+h), (x, y, z+h+.04), .315, "steel", n=16) for h in (.02, .30, .60, .85)]
def reel(b, c, r, w, m="dark", ax=(1, 0, 0)):  # cable on a drum, on two trestles
    c, a = V(c), V(ax).normalized(); s = a.cross(V((0, 0, 1))); [b.cyl(c+a*k*w/2-a*.03, c+a*k*w/2+a*.03, r, "orange", n=24) for k in (-1, 1)]; [b.cyl(c-a*w/2+a*w*(i/8), c-a*w/2+a*w*((i+1)/8), r*.74, m, n=20, cap=False) for i in range(8)]; [b.cyl(c-a*w/2+a*w*((i+.5)/8)-a*.012, c-a*w/2+a*w*((i+.5)/8)+a*.012, r*.765, m, n=20, cap=False) for i in range(8)]
    for k in (-1, 1): e = c+a*k*(w/2+.16); [b.cyl(e, e-V((0, 0, r*1.18))+s*j*r*.7, .05, "steel", n=6) for j in (-1, 1)]; b.cyl(e-a*.08, e+a*.08, .10, "bare", n=10)
def bogie(b, x, y, z, along=1):  # four wheels on a rail
    for i in (-1, 1): b.cyl((x+i*.8, y-.16, z+.36), (x+i*.8, y+.16, z+.36), .36, "steel", n=18); b.cyl((x+i*.8, y-.24, z+.36), (x+i*.8, y+.24, z+.36), .11, "bare", n=10)
    for k in (-1, 1): b.box((x, y+k*.30, z+.52), (2.4, .12, .44), "orange", .03)
def cradle_(b, x, half, h, lift=0.):  # carries a hull: a bridge on four bogies, two raked arms with a hinge and a jack, a line of rubber blocks
    for s in (-1, 1): bogie(b, x, s*half, .55); b.box((x, s*half, 1.62), (1.5, 1.0, .5), "steel", .03)
    b.box((x, 0, 1.75), (1.0, half*2+1.4, .9), "grey", .05); [b.box((x, s*half*k/3, 1.75), (1.12, .08, .92), "steel", 0) for k in range(4) for s in (-1, 1)]; b.box((x+.52, 0, 1.75), (.02, half*2, .10), "yellow", 0)
    for s in (-1, 1):
        p, q = V((x, s*2.0, 2.3)), V((x, s*(half+1.1), 2.3+h)); d = (q-p).normalized(); r = d.to_track_quat("X", "Z"); b.box((p+q)/2, ((q-p).length, .6, .5), "yellow", .04, r); b.cyl(p-V((.45, 0, 0)), p+V((.45, 0, 0)), .22, "steel", n=14); m_ = p.lerp(q, .72); b.cyl((x, s*(half+.5), 2.1), V((x, s*(half+.5), 2.1)).lerp(m_, .58), .17, "grey", n=14); b.cyl(V((x, s*(half+.5), 2.1)).lerp(m_, .5), m_, .10, "bare", n=12)
        nn = V((0, -d.z*s, d.y*s)); nn = nn if nn.z > 0 else -nn; [b.box(p.lerp(q, .16+i*.17)+nn*.36, (.55, .84, .26), "dark", .04, r) for i in range(5)]
    b.box((x-.9, half-1.2, 2.6), (.7, .9, .8), "orange", .04); rope_(b, [(x-.9, half-1.0, 2.4), (x-1.0, half-.2, 2.0), (x-.3, half+.4, 2.2)], .035, "dark"); b.text(f"{int((x+80)//3):02d}", (x+.53, 0, 1.98), .34, (0, 1, 0), (0, 0, 1), "white")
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
def WkBlock3(b):  # a footing for the mirror's rim, on its line and ready to go down: 60 t of cast waste in a steel cage, a saddle on top for the ring, a floor round it to work from, gas thrusters on arms to hold it still
    for y in (-2.9, -1.0, 1.0, 2.9): b.box((0, y, -.05), (9.4, .10, .62), "steel", 0); [b.box((0, y, -.05+k*.33), (9.4, .42, .06), "steel", .01) for k in (-1, 1)]
    for x in (-4.5, -1.5, 1.5, 4.5): b.box((x, 0, -.45), (.40, 7.4, .22), "grey", .02)
    N = random.Random(5); [plate_(b, (-4.0+i*1.6, j*2.95, .34), (1.56, 1.42, .06)) for i in range(6) for j in (-1, 1)]; [plate_(b, (k*4.0, j*1.45, .34), (1.4, 1.40, .06)) for k in (-1, 1) for j in (-.5, .5)]
    b.box((0, 0, 1.0), (6.2, 4.4, 1.3), "block", .12); b.box((0, 0, 2.95), (5.2, 3.6, 2.6), "block", .16)
    for z in (1.66, 2.55, 3.45): b.box((0, 0, z), (5.23, 3.63, .03), "dark", 0)  # the joints between pours
    for k in (-1, 1):
        for i in range(5):
            for z in (2.1, 3.0, 3.9): b.cyl((-1.9+i*.95, k*1.79, z), (-1.9+i*.95, k*1.815, z), .05, "dark", n=8)  # where the forms were tied through
        for j in (-1, 1): x, y = k*2.6, j*1.8; b.box((x-k*.16, y+j*.03, 2.95), (.40, .05, 2.66), "steel", .01); b.box((x+k*.03, y-j*.16, 2.95), (.05, .40, 2.66), "steel", .01); [b.cyl((x-k*.16, y+j*.05, z), (x-k*.16, y+j*.11, z), .055, "grey", n=6) for z in (1.9, 2.5, 3.1, 3.7, 4.1)]
        b.box((0, k*1.86, 3.85), (5.3, .07, .20), "steel", .01); b.box((0, k*1.86, 2.05), (5.3, .07, .20), "steel", .01)
    b.box((0, 0, 4.32), (4.4, 3.0, .16), "steel", .02); [b.cyl((i*2.0, j*1.3, 4.36), (i*2.0, j*1.3, 4.58), .09, "grey", n=6) for i in (-1, -.33, .33, 1) for j in (-1, 1)]
    for x in (-1.2, 1.2):  # the saddle: two cradles bored for the tube of the ring, their upper halves swung open
        b.box((x, 0, 4.62), (.5, 2.3, .46), "orange", .03); [b.box((x, k*.98, 5.05), (.5, .34, .50), "orange", .03) or b.cyl((x, k*.98, 5.3), (x, k*.98, 5.52), .10, "steel", n=6) or b.box((x, k*.62, 4.95), (.44, .10, .34), "dark", .02) for k in (-1, 1)]
        h = [V((x, 1.0+math.sin(a)*.9, 5.35+.95-math.cos(a)*.85)) for a in [i/7*2.2-.2 for i in range(8)]]; [b.box((p+q)/2, (.5, (q-p).length+.03, .16), "orange", .01, (q-p).to_track_quat("Y", "Z")) for p, q in zip(h, h[1:])]
    b.box((0, 0, 5.05), (.6, .6, 1.3), "steel", .03); b.cyl((-.42, 0, 5.62), (.42, 0, 5.62), .13, "yellow", n=14); s = [V((math.sin(a)*.34, 0, 5.72+.34-math.cos(a)*.34)) for a in [i/12*math.tau for i in range(13)]]; rope_(b, s, .07, "yellow", 8)
    for k in (-1, 1):
        for j in (-1, 1):  # gas thrusters on arms, a bottle for each
            p, q = V((k*4.4, j*3.4, .1)), V((k*6.6, j*4.6, .5)); b.cyl(p, q, .10, "steel", n=8); b.cyl(p+V((0, 0, 1.0)), q, .06, "steel", n=6); b.box(q, (.62, .62, .62), "pale", .05); [b.cyl(q+V(d)*.30, q+V(d)*.62, .07, "dark", r2=.17, n=12) for d in ((k, 0, 0), (0, j, 0), (0, 0, 1), (0, 0, -1))]; b.cyl((k*4.25, j*2.6, .4), (k*4.25, j*2.6, 1.7), .24, "white", n=16); b.cyl((k*4.25, j*2.6, 1.7), (k*4.25, j*2.6, 1.95), .24, "steel", r2=.07, n=14); b.pipe([V((k*4.25, j*2.6, 1.95)), V((k*4.5, j*2.9, 2.0)), V((k*4.7, j*3.3, 1.2)), q], .035, "dark", False)
        hrail(b, [(-4.8, k*3.6, .37), (4.8, k*3.6, .37)], gap=1.6); hrail(b, [(k*4.75, -3.6, .37), (k*4.75, 3.6, .37)], gap=1.8)
    lad(b, (2.25, -1.98, .4), (2.25, -1.98, 4.4), (0, -1, 0), .45, False); mastlamp(b, -4.3, -3.1, .37, 3.6, (0, 0)); mastlamp(b, 4.3, 3.1, .37, 3.6, (0, 0)); boxes(b, -2.9, -3.0, .37, 11); reel(b, (3.3, 2.75, 1.0), .5, .7, "bare"); bottles(b, .2, 3.0, .37, 4, "pale")
    b.box((.4, -1.83, 3.0), (1.7, .02, 1.25), "white", 0); b.text("3", (.4, -1.85, 3.0), 1.15, (1, 0, 0), (0, 0, 1), "dark"); b.box((-1.5, -1.83, 2.55), (1.1, .02, .5), "white", 0); b.text("60 T", (-1.5, -1.85, 2.55), .30, (1, 0, 0), (0, 0, 1), "dark"); b.text("3", (-.6, 1.85, 3.0), 1.15, (-1, 0, 0), (0, 0, 1), "white")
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
def leaf_(r0, r1, half):  # the corners of one leaf, in the plane of the mirror
    pts = []
    for r, k in ((r0, -1), (r0, 1), (r1, 1), (r1, -1)): a = half*k*(.94 if r == r1 else .97); pts.append(V((math.cos(a)*r-r0, math.sin(a)*r, 0)))
    return pts
def sheet_(b, pts, z, t, top_, low_):  # closed, or the two sides cannot tell which way is out
    n = len(pts); top, low = [b.bm.verts.new(p+V((0, 0, z))) for p in pts], [b.bm.verts.new(p+V((0, 0, z-t))) for p in pts]; b.bm.faces.new(top).material_index = b.slot(top_); b.bm.faces.new(low[::-1]).material_index = b.slot(low_)
    for i in range(n): b.bm.faces.new((top[i], low[i], low[(i+1) % n], top[(i+1) % n])).material_index = b.slot(low_)
def petal(b, r0, r1, half):  # what carries one mirror leaf: edge tubes, the seams between its sheets, a dark back with ribs. The mirror itself is WkLeafA or WkLeafB
    pts = leaf_(r0, r1, half); sheet_(b, pts, 0, .02, "dark", "dark")
    for i in range(4): b.cyl(pts[i]-V((0, 0, .03)), pts[(i+1) % 4]-V((0, 0, .03)), .06, "steel", n=6)
    for i in range(1, 6): t = i/6; b.box(((pts[0].lerp(pts[1], t)+pts[3].lerp(pts[2], t))/2+V((0, 0, .03))), ((r1-r0)*.98, .024, .012), "grey", 0, (pts[3].lerp(pts[2], t)-pts[0].lerp(pts[1], t)).to_track_quat("X", "Z")); b.cyl(pts[0].lerp(pts[1], t)-V((0, 0, .06)), pts[3].lerp(pts[2], t)-V((0, 0, .06)), .03, "grey", n=5)
    for i in range(1, 4): t = i/4; p, q = pts[0].lerp(pts[3], t), pts[1].lerp(pts[2], t); b.box((p+q)/2+V((0, 0, .03)), (.024, (q-p).length, .012), "grey", 0)
    b.cyl((0, 0, -.12), (r1-r0, 0, -.12), .05, "steel", n=6); b.cyl((-.5, 0, -.08), (0, 0, -.08), .07, "grey", n=8)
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
        b.cyl((c*15.0, s_*15.0, -1.3), (c*15.0, s_*15.0, -.50), .13, "steel", n=8)  # anchors driven in flush. They stood 20 cm proud and read as dark discs lying about; with a tie rod up to the wall they read as loose sticks
    hose = lambda pts, r, m: [b.cyl(p, q, r, m, n=6, cap=False) for p, q in zip(pts, pts[1:])]
    for k, m in ((-1, "dark"), (0, "orange"), (1, "dark")):  # power and signal, from the hut to both grips
        hose([(14.4, k*.42-1.6, .5), (13.95, k*.42-1.6, 1.9), (11.2, k*.42-1.6, 1.95), (9.6, k*.42-1.5, 1.45), (8.4, k*.3-.6, 2.05)], .10, m)
    hose([(8.0, -1.4, 1.75), (6.0, -9.6, 1.9), (0, -11.9, 1.95), (-6.0, -9.6, 1.9), (-8.0, -1.4, 1.75)], .11, "dark")
    b.cyl((0, 0, 1.55), (0, 0, 1.75), .9, "steel", n=20); [b.box((x, 0, 1.45), (6.2, .5, .4), "grey", .04) for x in (-3.6, 3.6)]; b.cyl((0, 0, 1.75), (0, 0, 2.5), .26, "orange", n=16)  # the first cord goes up from the middle
@model
def WkWinch(b):  # the hut the pit is run from, and the drum the pilot line came on. In the pit's own frame, so it stands where the collar leaves room for it
    c, d = (16.4, 0, 1.2), (4.2, 6, 2.6); b.box(c, d, "white", .05); b.box((16.4, 0, -.12), (4.5, 6.3, .34), "steel", .03); b.box((16.4, 0, -.66), (4.74, 6.54, .76), "block", .05); b.box((16.4, 0, 2.56), (4.36, 6.16, .12), "grey", .02)
    for y in (-1.98, -.99, 0, .99, 1.98): b.box((18.51, y, 1.25), (.05, .07, 2.4), "grey", 0); b.box((14.29, y, 1.25), (.05, .07, 2.4), "grey", 0)
    for y in (-3, 3): b.box((16.4, y*1.004, 1.25), (.07, .05, 2.4), "grey", 0); b.box((16.4, y*1.004, .62), (4.1, .04, .06), "grey", 0)
    for x in (14.3, 18.5):
        for y in (-3, 3): b.box((x, y, 1.25), (.18, .18, 2.6), "steel", .02); b.cyl((x, y, -.9), (x, y, -.1), .13, "steel", n=10); b.box((x, y, -.62), (.7, .7, .10), "steel", .02)
    b.box((18.55, -2.1, 1.05), (.08, 1.0, 2.0), "grey", .02); b.box((18.60, -2.1, 1.05), (.06, .84, 1.82), "orange", .02); b.box((18.64, -2.1, 1.55), (.04, .34, .34), "glass", 0); b.cyl((18.70, -1.82, .82), (18.70, -1.82, 1.22), .025, "bare", n=6); b.box((18.66, -2.1, 2.24), (.35, 1.1, .05), "dark", 0); b.box((18.62, -2.1, 2.17), (.08, .5, .06), "lamp", 0)  # the door, on the side people come from
    b.box((18.95, -2.1, -.02), (.42, 1.0, .05), "steel", 0); b.box((19.30, -2.1, -.18), (.32, 1.0, .05), "steel", 0); b.box((19.12, -2.1, -.42), (.96, 1.3, .12), "block", .02)  # a landing and one step down to the trodden ground at -.34, on two cheeks that stand on a cast pad. The skid itself stands on a cast plinth, and the soil lies against that
    for k in (-1, 1):
        y = -2.1+k*.52; b.box((19.10, y, -.23), (.76, .04, .42), "steel", 0)
        y = -2.1+k*.56; A, B_, W_ = V((18.80, y, .98)), V((19.42, y, .66)), V((18.565, y, .98)); b.cyl((A.x, y, -.02), A, .022, "yellow", n=8); b.cyl((B_.x, y, -.40), B_, .022, "yellow", n=8); b.cyl(W_, A, .022, "yellow", n=8); b.cyl(A, B_, .022, "yellow", n=8); b.cyl((A.x, y, .50), (B_.x, y, .18), .018, "yellow", n=8)
        b.box((18.565, y, .98), (.03, .11, .11), "steel", .01)  # a hand rail each side from the wall down to the ground, with a knee rail under it
    for x, z in ((19.15, -.11), (19.45, -.27)): b.box((x, -2.1, z), (.03, 1.0, .13), "steel", 0)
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
    b.text("W1", (18.502, .50, .60), .46, (0, 1, 0), (0, 0, 1)); b.text("TETHER WINCH", (18.556, .35, 2.34), .085, (0, 1, 0), (0, 0, 1), "white"); b.text("400 V", (18.741, 2.15, 1.80), .12, (0, 1, 0), (0, 0, 1))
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
        for j in range(3): x = s*(2.55+j*1.62); b.box((x, 0, 0), (1.54, 1.86, .035), "solar", 0); b.box((x, 0, -.035), (1.58, 1.90, .03), "white", 0); [b.box((x-s*.77+s*k*.385, 0, .02), (.028, 1.86, .012), "grey", 0) for k in range(5)]; [b.box((x, y, .02), (1.54, .028, .012), "grey", 0) for y in (-.62, 0, .62)]; j and b.box((x-s*.81, 0, 0), (.06, .5, .09), "steel", 0)
    b.cyl((0, .8, -.9), (0, 1.35, -1.25), .05, "steel", n=8); o = V((0, 1.5, -1.35)); d = V((.25, 1, -.12)).normalized(); q = d.to_track_quat("Z", "Y"); N = b.bm.verts.new
    for k_, off in (("white", 0), ("grey", -.03)):
        rows = [[N(o+q @ V((math.cos(i/28*math.tau)*r, math.sin(i/28*math.tau)*r, .42*r*r+off))) for i in range(28)] for r in (.05, .3, .55, .8)]; kk = b.slot(k_)
        for p, w in zip(rows, rows[1:]):
            for i in range(28): v = (p[i], p[(i+1) % 28], w[(i+1) % 28], w[i]); fc = b.bm.faces.new(v if k_ == "white" else v[::-1]); fc.material_index = kk; fc.smooth = True
    [b.cyl(o+q @ V((math.cos(a)*.62, math.sin(a)*.62, .16)), o+q @ V((0, 0, .62)), .014, "steel", n=5) for a in (0, 2.09, 4.19)]; b.cyl(o+q @ V((0, 0, .56)), o+q @ V((0, 0, .70)), .06, "dark", n=10)
    truss(b, (0, 0, -1.35), (0, 0, -3.1), .5, 3, "white", .03); c = V((0, 0, -3.45)); [b.box(c, w, "bare", 0) for w in ((.95, .95, .02), (.95, .02, .95), (.02, .95, .95))]  # the corner
    for i in range(4): a = (i+.5)/4*math.tau; w = V((math.cos(a), math.sin(a), 0)); p = w*1.12+V((0, 0, -.95)); b.cyl(w*.8+V((0, 0, -.95)), p, .035, "steel", n=6); b.box(p, (.2, .2, .22), "grey", .02); t = V((-w.y, w.x, 0)); [b.cyl(p+e*.10, p+e*.26, .03, "dark", r2=.07, n=10, cap=False) for e in (t, -t, w)]
    b.box((.0, -.99, .25), (.7, .03, .4), "white", 0); [b.box((-.24+.16*k, -1.01, .25), (.09, .02, .26), "dark", 0) for k in range(4)]; b.pipe([(.3, .3, 1.35), (.36, .36, 2.4), (.3, .3, 3.6), (.33, .3, 5.0)], .02, "dark")
GROUND_C = (9, -6, -40); GROUND_A = (72, 58, 39.5)  # the body under the pit: its middle and half-axes in metres
@model
def WkGround(b):  # the small body a pit is sunk in: 140 m of rubble held together by very little, lumpy all round, with one skin of grit, craters and loose stones from the worksite on top to the far side. Y_ground is laid over it in the game
    R2 = random.Random(5); N = b.bm.verts.new; k = b.slot("block"); C_ = []; nz = lambda x, y, f, s: noise.noise(V((x*f, y*f, s)))
    while len(C_) < 170:
        r = min(8., .6+.9*(1/max(.02, R2.random()))**.60); a, d = R2.random()*math.tau, 15+44*R2.random()**.6; x, y = math.cos(a)*d, math.sin(a)*d
        if d-r*1.5 > 17.2: C_.append((x, y, r, R2.uniform(.30, .50)))
    C_.sort(key=lambda c: -c[2])
    def h(x, y):  # the worked ground round the pit, as far as the crew has trodden it
        d = math.hypot(x, y); z = -.55+.9*math.exp(-((d-22)/5)**2)*(.55+.45*math.sin(math.atan2(y, x)*5+1))-14*max(0, (d-26)/32)**2.4; open_ = min(1, max(0, (d-17.5)/6))
        z += open_*(1.5*nz(x, y, .05, 3)+.55*nz(x, y, .16, 9)+.20*nz(x, y, .5, 1))+.05*nz(x, y, 1.3, 4)
        w = V((x+2.2*nz(x, y, .13, 40), y+2.2*nz(x, y, .13, 50), 0)); led = (w.x*.62+w.y*.34)*.30+1.4*nz(x, y, .07, 60); fr = led-math.floor(led); gate = max(0, min(1, nz(x, y, .055, 70)*3+.35))*open_; z += gate*(.95*(min(1, fr*1.35)**3)-.45)+open_*.30*abs(nz(x, y, .34, 80))+open_*.12*nz(x, y, .95, 90)
        hx, hy = max(0, abs(x-16.6)-2.2), max(0, abs(y-1.6)-5.0); f = math.hypot(hx, hy); z += (.50*math.exp(-((d-13.9)/.75)**2)+(.34*math.exp(-(f/.55)**2) if f > .02 else 0))*(.55+.75*nz(x, y, .55, 21))
        for cx, cy, r, dp in C_:
            if abs(x-cx) > r*2.2 or abs(y-cy) > r*2.2: continue
            t = math.hypot(x-cx, y-cy)/r
            if t < 2.2: z = z+r*dp*(max(t*t, .22)-1 if t < 1 else 0)+r*.13*math.exp(-((t-1.03)/.18)**2)*(1+.6*nz(x, y, 1.1, 5))
        w = trod(x, y); return z+(-.34+.025*nz(x, y, 1.3, 4)-z)*w
    def trod(x, y):  # where the crew walks every shift: the ground before the hut's door (its lower step is at -.29) and the way from there along the wall to the drum's brake. Trodden level, nothing banked against it. Y_ground in tools/build_yard.py darkens the same strip
        fa = math.hypot(max(0, abs(x-20.0)-1.25), max(0, abs(y+2.1)-1.0)); fp = math.hypot(max(0, abs(x-19.95)-.40), max(0, abs(y-2.9)-5.0)); return math.exp(-(min(fa, fp)/1.5)**2)  # 1.5 m: the ground's own squares are that size, and a narrower edge came out as single steep triangles
    # the body itself: GROUND_C and GROUND_A are its middle and half-axes, and Y_ground in tools/build_yard.py needs the same numbers to know which way is out
    O = V((0, 0, -33)); CB = V(GROUND_C); AX = V(GROUND_A); sm = lambda a, b_, x: (lambda t: t*t*(3-2*t))(min(1, max(0, (x-a)/(b_-a))))
    BITE = [(V(d_).normalized(), w_, dp) for d_, w_, dp in (((.9, .5, -.25), .62, 9.), ((-.55, .75, -.5), .50, 7.5), ((.1, -.95, -.3), .55, 8.), ((-.8, -.3, -.85), .7, 7.), ((.45, .2, -1), .5, 6.))]  # where it was struck long ago: flats and hollows that give it an outline of its own
    def far(d):  # how far the smooth body reaches from O that way
        q = V(((O.x-CB.x)/AX.x, (O.y-CB.y)/AX.y, (O.z-CB.z)/AX.z)); e = V((d.x/AX.x, d.y/AX.y, d.z/AX.z)); a_, b_, c_ = e.dot(e), q.dot(e), q.dot(q)-1; t = (-b_+math.sqrt(b_*b_-a_*c_))/a_
        low = sm(.90, .45, d.z); t *= 1+low*(.14*noise.noise(d*1.25+V((3, 1, 7)))+.07*noise.noise(d*2.7+V((11, 5, 2))))
        for u_, w_, dp in BITE: t -= dp*sm(w_, w_*.25, math.acos(max(-1, min(1, d.dot(u_)))))*low
        return t
    def out_(p): return V(((p.x-CB.x)/AX.x**2, (p.y-CB.y)/AX.y**2, (p.z-CB.z)/AX.z**2)).normalized()
    C3 = []
    while len(C3) < 230:  # craters on the rest of it, as many to the square metre as on top
        d = V((R2.gauss(0, 1), R2.gauss(0, 1), R2.gauss(0, 1))).normalized(); r = R2.uniform(12, 21) if len(C3) < 9 else min(11., .7+1.0*(1/max(.02, R2.random()))**.60); p = O+d*far(d)
        if math.hypot(p.x, p.y) > 40+r or p.z < -20: C3.append((p, r, R2.uniform(.20, .30) if r > 11 else R2.uniform(.28, .48)))
    C3.sort(key=lambda c: -c[1])
    def skin(p):  # how far the ground stands off the smooth body at p: the same grit, ledges and craters as on top
        e = 2.4*(1-abs(noise.noise(p*.032+V((5, 0, 0)))))**3+1.5*noise.noise(p*.05+V((0, 0, 3)))+.55*noise.noise(p*.16+V((0, 0, 9)))+.20*noise.noise(p*.5+V((0, 0, 1)))+.30*abs(noise.noise(p*.34+V((0, 0, 80))))+.12*noise.noise(p*.95+V((0, 0, 90)))
        gate = max(0, min(1, noise.noise(p*.05+V((70, 0, 0)))*3-.15)); w_ = p+V((noise.noise(p*.2), noise.noise(p*.2+V((9, 0, 0))), noise.noise(p*.2+V((0, 9, 0)))))*1.6
        if gate > 0:
            for f_, m_ in ((.10, 1.7), (.27, .7)): d_, c_2 = noise.voronoi(w_*f_); e += gate*(m_*(noise.cell(c_2[0]*7.3)-.5+.55*(c_2[0]-w_*f_).normalized().dot(noise.cell_vector(c_2[0]*3.1).normalized())*d_[0])-m_*.34*max(0, 1-(d_[1]-d_[0])/.10))  # here and there harder rock comes through in blocks
        for c, r, dp in C3:
            if abs(p.x-c.x) > r*2.2 or abs(p.y-c.y) > r*2.2 or abs(p.z-c.z) > r*2.2: continue
            t = (p-c).length/r
            if t < 2.2: e += r*dp*(max(t*t, .22)-1 if t < 1 else 0)+min(r, 9)*.13*math.exp(-((t-1.03)/.18)**2)*(1+.6*noise.noise(p*1.1))
        return e
    def body(th, ph): d = V((math.sin(ph)*math.cos(th), math.sin(ph)*math.sin(th), math.cos(ph))); p = O+d*far(d); return p+out_(p)*skin(p)
    def tilt(x, y):  # the angle from straight up at which the smooth body lies under (x, y)
        d = math.hypot(x, y); lo, hi = 0., 1.4
        for _ in range(22):
            m = (lo+hi)/2; lo, hi = (m, hi) if far(V((math.sin(m)*x/d, math.sin(m)*y/d, math.cos(m))))*math.sin(m) < d else (lo, m)
        return (lo+hi)/2
    EDGE = 44.
    def top(x, y):  # the worked ground runs out into the body between 24 and 44 m from the pit
        d = math.hypot(x, y); s = sm(24, EDGE, d); p = V((x, y, h(x, y)))
        return p if s <= 0 else p.lerp(body(math.atan2(y, x), tilt(x, y)), s)
    n = 184; rs = [11.3+.6*i for i in range(14)]; r = rs[-1]
    while r < EDGE: r *= 1.033; rs.append(min(r, EDGE))
    c_ = lambda i, j: (math.cos((i+.5*(j % 2))/n*math.tau), math.sin((i+.5*(j % 2))/n*math.tau))
    rows = [[N((math.cos(i/n*math.tau)*11.3, math.sin(i/n*math.tau)*11.3, -7.4)) for i in range(n)]]+[[N(top(c_(i, j)[0]*r, c_(i, j)[1]*r)) for i in range(n)] for j, r in enumerate(rs)]
    M = 46; j0 = len(rs)
    for u_ in range(1, M):  # down the sides and under
        row = []
        for i in range(n): th = (i+.5*((j0+u_-1) % 2))/n*math.tau; e0 = tilt(EDGE*math.cos(th), EDGE*math.sin(th)); row.append(N(body(th, e0+(math.pi-e0)*(u_/M)**.92)))
        rows.append(row)
    for j, (p, q) in enumerate(zip(rows, rows[1:])):
        for i in range(n): f = b.bm.faces.new((p[i], q[i], q[(i+1) % n], p[(i+1) % n])); f.material_index = k; f.smooth = True
    f = b.bm.faces.new(rows[-1][::-1]); f.material_index = k; f.smooth = True; f = b.bm.faces.new(rows[0]); f.material_index = k
    def stone(at, up, s_, i):
        vs = bmesh.ops.create_icosphere(b.bm, subdivisions=2 if s_ > .7 else 1, radius=s_)["verts"]; h_ = TREE[0].ray_cast(at+up*6, -up, 14)[0]; at = h_ if h_ else at; M_ = Matrix.Translation(at+up*(s_*.22-.05)) @ Matrix.Rotation(R2.random()*6, 4, "X") @ Matrix.Rotation(R2.random()*6, 4, "Z") @ Matrix.Diagonal((1, R2.uniform(.6, .9), R2.uniform(.5, .8), 1)); cut_ = [(V((R2.gauss(0, 1), R2.gauss(0, 1), R2.gauss(0, 1))).normalized(), R2.uniform(.55, .85)*s_) for _ in range(7)]
        for v in vs:
            for d_, m_ in cut_: g = v.co.dot(d_)-m_; v.co -= d_*max(0, g)
            v.co = v.co*(1+.16*noise.noise(v.co*2.1/s_+V((i, 0, 0)))); v.co = M_ @ v.co
        for f in {f for v in vs for f in v.link_faces}: f.material_index = k
    from mathutils.bvhtree import BVHTree; TREE = [BVHTree.FromBMesh(b.bm)]  # each stone is set on the ground as it was built: between its corners the ground is not where the sum says, and stones hovered
    for i in range(120):  # what was thrown out of the pit, and what lay there before
        a, d = R2.random()*math.tau, 18+24*R2.random()**.9; x, y = math.cos(a)*d, math.sin(a)*d; s_ = .16+(1.9 if d > 27 else .8)*R2.random()**5; trod(x, y) < .05 and stone(top(x, y), V((0, 0, 1)), s_, i)
    i = 0
    while i < 300:  # and the same loose stones everywhere else
        d = V((R2.gauss(0, 1), R2.gauss(0, 1), R2.gauss(0, 1))).normalized(); p = O+d*far(d)
        if math.hypot(p.x, p.y) < 42 and p.z > -20: continue
        o = out_(p); stone(p+o*skin(p), o, .2+3.2*R2.random()**4, 200+i); i += 1
@model
def WkCounter(b):  # what holds the top end of the line out: a cage of cast waste round a winch room, a cross-beam that the strands hang from
    b.cyl((0, 0, .2), (0, 0, 4.8), 2.7, "dark", n=32); n = 12
    for i in range(n):
        a = (i+.5)/n*math.tau; o = V((math.cos(a), math.sin(a), 0)); q = o.to_track_quat("X", "Z")
        for j in range(2): b.box(o*3.0+V((0, 0, 1.35+j*2.35)), (.75, 1.45, 2.2), "block", .06, q); [b.cyl(o*3.36+V((0, 0, 1.35+j*2.35+z)), o*3.46+V((0, 0, 1.35+j*2.35+z)), .10, "bare", n=8) for z in (-.7, .7)]
        a2 = i/n*math.tau; p = V((math.cos(a2)*3.32, math.sin(a2)*3.32, 0)); b.box(p+V((0, 0, 2.5)), (.24, .24, 5.2), "steel", 0, V((math.cos(a2), math.sin(a2), 0)).to_track_quat("X", "Z"))
    for z in (0, 2.5, 5.0): rope_(b, [V((math.cos(i/36*math.tau)*3.45, math.sin(i/36*math.tau)*3.45, z)) for i in range(37)], .13, "grey", 6)
    b.cyl((0, 0, 5.0), (0, 0, 5.2), 3.3, "deck", n=36); hrail(b, [V((math.cos(i/12*math.tau)*3.2, math.sin(i/12*math.tau)*3.2, 5.2)) for i in range(13)], gap=1.8); b.box((-.6, .4, 6.1), (2.4, 2.0, 1.8), "pale", .06); window(b, (.62, .4, 6.3), 1.2, .7, (1, 0, 0), "lamp", 2); window(b, (-.6, -.62, 6.3), 1.2, .7, (0, -1, 0), "lamp", 2); b.box((-.6, .4, 7.06), (2.7, 2.3, .10), "grey", .02); b.cyl((1.7, -1.2, 5.2), (1.7, -1.2, 9.3), .06, "steel", n=6); b.cyl((1.7, -1.2, 9.3), (1.7, -1.2, 9.6), .16, "lamp", n=12); reel(b, (1.2, 1.9, 5.95), .62, .9, "bare")
    for y in (-.75, .75): girder(b, (-9, y, -1.0), (9, y, -1.0), 1.5, .5, 12, "grey")
    for i in range(10): x = -8.1+i*1.8; b.box((x, 0, -.4), (.12, 1.4, .12), "steel", 0); i < 9 and b.cyl((x, -.7, -.35), (x+1.8, .7, -.35), .045, "steel", n=5)
    [b.cyl((i*2.2, j*2.2, .1), (i*1.6, j*.75, -.4), .16, "steel", n=8) for i in (-1, 1) for j in (-1, 1)]; b.box((0, 1.35, -.22), (17.6, .75, .05), "deck", 0); hrail(b, [(-8.8, 1.7, -.2), (8.8, 1.7, -.2)])
    for k in (-1, 1): b.cyl((k*7, -.6, -1.0), (k*7, .6, -1.0), .95, "orange", n=32); b.cyl((k*7, -.66, -1.0), (k*7, .66, -1.0), .22, "bare", n=14); b.box((k*7, 0, -1.9), (.9, .8, .7), "steel", .04); [b.cyl((k*7+j*.3, 0, -2.2), (k*7, 0, -2.9), .05, "bare", n=6) for j in (-1, 1)]; head(b, (k*8.7, 0, -1.9), (-k*.35, 0, -1), 1.0, 2); head(b, (k*3.0, 0, -1.9), (k*.35, 0, -1), 1.0, 2)
@model
def WkClimber(b):  # rides a strand on four driven rollers: a driver's cab with windows on three sides, motors with their cooling fins, an ore skip hung below
    N = random.Random(6); b.box((0, 0, 0), (1.3, .25, 5.4), "grey", .03)  # the frame the strand runs behind
    for z in (-1.9, 1.9):
        for k in (-1, 1):
            x = k*.52; b.cyl((x, -.42, z), (x, .42, z), .36, "dark", n=28); b.cyl((x, -.46, z), (x, .46, z), .24, "bare", n=20); b.box((x+k*.66, 0, z), (.7, .8, .8), "orange", .05); [b.box((x+k*(.42+i*.13), 0, z), (.05, .92, .92), "steel", 0) for i in range(5)]; b.cyl((x+k*.4, 0, z-.4), (x+k*.3, -.4, z-1.2), .05, "dark", n=6); b.cyl((x, .5, z), (0, .5, z), .06, "steel", n=6)
        b.box((0, .55, z), (2.6, .12, .30), "steel", .02); b.box((0, -.55, z), (2.6, .12, .30), "steel", .02)
    b.box((0, -1.35, .55), (2.1, 1.5, 2.3), "pale", .10); b.box((0, -2.11, .85), (1.75, .05, 1.15), "pane", 0); [b.box((x, -2.15, .85), (.07, .07, 1.25), "grey", 0) for x in (-.9, -.3, .3, .9)]; b.box((0, -2.14, .22), (1.95, .08, .08), "grey", 0); b.box((0, -2.16, 1.47), (2.0, .20, .06), "dark", 0); [b.box((k*1.06, -1.5, .9), (.04, .85, .8), "pane", 0) or b.box((k*1.08, -1.5, .9), (.05, .05, .9), "grey", 0) for k in (-1, 1)]
    b.box((0, -2.12, -.22), (1.6, .03, .42), "white", 0); b.text("C-1", (0, -2.14, -.22), .34, (1, 0, 0), (0, 0, 1), "dark"); b.box((0, -1.4, 1.76), (2.2, 1.6, .10), "grey", .02); b.box((.4, -1.3, 1.98), (.8, .8, .35), "white", .03); b.box((0, -1.4, -.68), (2.3, 1.8, .06), "deck", 0); hrail(b, [(1.12, -.55, -.65), (1.12, -2.28, -.65), (-1.12, -2.28, -.65), (-1.12, -.55, -.65)], gap=1.0)
    b.box((0, 1.0, .4), (1.7, .9, 2.4), "grey", .05); [b.box((0, 1.47, -.5+i*.3), (1.5, .05, .12), "dark", 0) for i in range(7)]; [b.cyl((k*.5, 1.1, 1.6), (k*.5, 1.1, 2.3), .12, "white", n=12) for k in (-1, 1)]
    [b.cyl((i*.6, j*.15, -2.6), (i*1.1, j*1.1, -3.5), .035, "bare", n=5) for i in (-1, 1) for j in (-1, 1)]
    for z, w in ((-3.55, 2.5), (-5.6, 2.2)): [b.box((0, k*w/2, z), (w+.12, .12, .16), "steel", 0) or b.box((k*w/2, 0, z), (.12, w, .16), "steel", 0) for k in (-1, 1)]
    for k in (-1, 1): b.box((0, k*1.14, -4.58), (2.3, .07, 2.0), "orange", 0); b.box((k*1.14, 0, -4.58), (.07, 2.3, 2.0), "orange", 0); [b.box((x, k*1.20, -4.58), (.09, .10, 2.0), "orange", 0) or b.box((k*1.20, x, -4.58), (.10, .09, 2.0), "orange", 0) for x in (-.6, 0, .6)]
    b.box((0, 0, -5.5), (2.2, 2.2, .1), "steel", 0); [b.ball((N.uniform(-.75, .75), N.uniform(-.75, .75), -3.75+N.uniform(-.1, .18)), N.uniform(.22, .42), "block") for _ in range(16)]
    head(b, (0, -.9, 2.05), (0, -.2, 1), .8, 2); head(b, (0, -.9, -5.75), (0, 0, -1), .8, 2)
def bollard(b, x, y):  # a twin-headed mooring post with a turn of rope on it
    b.box((x, y, .05), (1.5, .7, .10), "steel", .01); [b.cyl((x+k*.42, y, .1), (x+k*.42, y, .85), .17, "yellow", n=14) or b.cyl((x+k*.42, y, .85), (x+k*.42, y, .95), .25, "yellow", n=14) for k in (-1, 1)]; [b.cyl((x-.42, y, .34+i*.09), (x-.42, y, .42+i*.09), .23, "pale", n=14) for i in range(4)]
@model
def WkBerth(b):  # where the ring barges tie up: 48 m of open steel, a cargo deck, fenders on the water side, a control cabin on legs with people in it
    nx = 8; b.box((0, 0, -1.0), (46, .3, 1.4), "grey", 0)
    for i in range(16):
        for j in range(4):
            if (i, j) in ((3, 0), (12, 0), (13, 0)): b.box((i*3-22.5, j*3-4.5, -.10), (2.9, 2.9, .04), "dark", 0); [b.box((i*3-22.5, j*3-5.8+k*.33, -.05), (2.9, .05, .10), "steel", 0) for k in range(9)]; continue  # grating
            plate_(b, (i*3-22.5, j*3-4.5, -.06), (2.93, 2.93, .12))
    for k in (-1, 1): girder(b, (-24, k*5.4, -1.0), (24, k*5.4, -1.0), 1.7, .7, 16)
    for i in range(9): x = -24+i*6; b.box((x, 0, -.55), (.35, 11, .7), "grey", 0); i < 8 and (b.cyl((x, -5.2, -1.4), (x+6, 5.2, -1.4), .08, "steel", n=6), b.cyl((x, 5.2, -1.4), (x+6, -5.2, -1.4), .08, "steel", n=6))
    b.box((0, 6.06, -.12), (48, .18, .36), "yellow", .02)
    for i in range(7): x = -21+i*7; b.box((x, 6.35, -1.1), (1.5, .5, 1.9), "dark", .10); b.box((x, 6.1, -1.1), (1.7, .16, 2.1), "steel", .02); [b.cyl((x+k*.6, 6.2, -.1), (x+k*.6, 6.4, -.35), .03, "bare", n=5) for k in (-1, 1)]
    for x in (-19, -9.5, 0, 9.5, 19): bollard(b, x, 5.3)
    hrail(b, [(-23.8, -5.8, 0), (23.8, -5.8, 0)]); hrail(b, [(-23.8, -5.8, 0), (-23.8, 4.6, 0)]); hrail(b, [(23.8, -5.8, 0), (23.8, 4.6, 0)])
    rope_(b, [(-23, -5.35, .12), (23, -5.35, .12)], .07, "orange"); rope_(b, [(-23, -5.15, .12), (23, -5.15, .12)], .05, "dark"); [b.box((-22+i*4, -5.25, .12), (.12, .6, .20), "steel", 0) for i in range(12)]
    # the cabin
    c = V((-19, -3.2, 3.6)); [b.box((c.x+i*2.2, c.y+j*1.4, 1.05), (.22, .22, 2.1), "grey", .02) for i in (-1, 1) for j in (-1, 1)]; [b.cyl((c.x+i*2.2, c.y+1.4, .1), (c.x-i*2.2, c.y+1.4, 2.1), .05, "steel", n=5) for i in (-1, 1)]
    b.box(c, (5.2, 3.4, 2.7), "pale", .08); [b.box(c+V((i*2.62, j*1.72, 0)), (.16, .16, 2.75), "grey", .02) for i in (-1, 1) for j in (-1, 1)]; [b.box(c+V((0, 0, z)), (5.3, 3.5, .10), "grey", .01) for z in (-1.3, -.42, 1.3)]; b.box(c+V((0, 0, 1.46)), (5.8, 4.1, .14), "grey", .03)
    for i in range(3): window(b, c+V((-1.65+i*1.65, 1.72, .42)), 1.35, 1.3, (0, 1, 0), "lamp", 1)
    window(b, c+V((2.62, .3, .42)), 1.7, 1.3, (1, 0, 0), "lamp", 1); b.box(c+V((-2.63, .5, -.2)), (.08, .95, 2.1), "orange", .02); b.box((c.x-3.4, c.y+.3, 2.2), (1.6, 1.8, .06), "deck", 0); hrail(b, [(c.x-2.7, c.y-.6, 2.2), (c.x-4.2, c.y-.6, 2.2)], gap=.8); b.text("BERTH 2", c+V((0, 1.80, -.88)), .55, (-1, 0, 0), (0, 0, 1), "dark")
    for i in range(8): b.box((c.x-3.4+.0, c.y+1.35+i*.28, 2.05-i*.26), (1.1, .28, .05), "steel", 0)
    [b.cyl((c.x-3.4+k*.55, c.y+1.2, 2.1), (c.x-3.4+k*.55, c.y+3.6, 0), .04, "yellow", n=5) or b.cyl((c.x-3.4+k*.55, c.y+1.2, 3.2), (c.x-3.4+k*.55, c.y+3.6, 1.1), .03, "yellow", n=5) for k in (-1, 1)]
    b.box(c+V((1.2, -.4, 1.85)), (1.6, 1.1, .7), "white", .04); b.cyl(c+V((1.2, -.4, 2.2)), c+V((1.2, -.4, 2.26)), .42, "dark", n=18); b.cyl(c+V((-1.8, -.9, 1.5)), c+V((-1.8, -.9, 4.6)), .04, "steel", n=5); b.cyl(c+V((-1.8, -.9, 4.6)), c+V((-1.8, -.9, 4.75)), .10, "lamp", n=8); [b.cyl(c+V((-1.8, -1.4, z)), c+V((-1.8, -.4, z)), .025, "steel", n=4) for z in (3.4, 3.9)]
    for x in (-11, 8, 22): mastlamp(b, x, -4.7, 0, 6.2, (x-1, 6), x == 8)
    boxes(b, 13.0, -3.8, 0, 31); boxes(b, 17.6, -4.0, 0, 7); bottles(b, -13.6, -4.6, 0, 5); reel(b, (-8.2, -4.1, .92), .75, .7, "dark", (0, 1, 0)); [drum_(b, -5.6+i*.66, -4.6, 0, "white" if i % 2 else "orange") for i in range(4)]
    for i in (-1, 1):
        for j in (-1, 1): p = V((i*22.6, j*4.2, -2.7)); b.box(p, (1.7, 1.5, 1.4), "lag", .10); b.box(p+V((0, 0, .8)), (1.9, 1.7, .2), "steel", .02); [b.cyl(p+V((a*.45, 0, -.7)), p+V((a*.45, 0, -1.15)), .14, "steel", r2=.28, n=12) for a in (-1, 1)]; b.cyl(p+V((i*.85, 0, 0)), p+V((i*1.3, 0, 0)), .14, "steel", r2=.28, n=12)
    [b.box((-6+i*3.0, 3.6, .003), (1.5, .14, .008), "yellow", 0) for i in range(9)]; b.text("LOADING", (12.6, 2.2, .006), 1.3, (-1, 0, 0), (0, -1, 0), "yellow")
@model
def WkLoadArm(b):  # a pedestal crane on the berth: a slewing ring, a machinery house, a cab, a lattice jib with its stays, the hook over the barge
    b.cyl((0, 0, 0), (0, 0, .18), 2.0, "steel", n=32); [b.cyl((math.cos(i/16*math.tau)*1.75, math.sin(i/16*math.tau)*1.75, .18), (math.cos(i/16*math.tau)*1.75, math.sin(i/16*math.tau)*1.75, .34), .08, "bare", n=8) for i in range(16)]; b.cyl((0, 0, .18), (0, 0, 7.6), 1.05, "pale", n=32); [b.cyl((0, 0, z), (0, 0, z+.14), 1.14, "steel", n=32) for z in (.6, 3.9, 7.3)]
    [b.box((math.cos(a)*1.3, math.sin(a)*1.3, .75), (.65, .07, 1.1), "steel", 0, Matrix.Rotation(a, 3, "Z").to_quaternion()) for a in [i/8*math.tau for i in range(8)]]; lad(b, (0, -1.32, .2), (0, -1.32, 7.5), (0, -1, 0), .5, True); b.box((1.1, 0, 1.5), (.35, .9, 1.4), "grey", .03); b.box((1.29, 0, 1.6), (.03, .7, 1.0), "orange", 0)
    b.cyl((0, 0, 7.6), (0, 0, 8.0), 1.55, "bare", n=36); b.cyl((0, 0, 8.0), (0, 0, 8.3), 1.75, "grey", n=36); b.box((0, -2.2, 9.5), (2.9, 5.2, 2.3), "yellow", .10); [b.box((k*1.47, -3.0, 9.6), (.05, 2.2, 1.3), "dark", 0) for k in (-1, 1)]; [b.box((k*1.50, -3.0, 9.1+i*.2), (.06, 2.2, .05), "grey", 0) for k in (-1, 1) for i in range(6)]; b.box((0, -5.3, 9.6), (3.1, 1.2, 2.0), "block", .10); b.box((0, -2.2, 8.36), (3.6, 6.0, .10), "deck", 0); hrail(b, [(-1.75, -4.4, 8.4), (-1.75, .6, 8.4)]); hrail(b, [(1.75, -4.4, 8.4), (1.75, -.4, 8.4)])
    b.box((1.7, 1.4, 9.5), (1.5, 1.9, 2.2), "pale", .08); b.box((1.7, 2.37, 9.75), (1.3, .05, 1.4), "pane", 0); [b.box((1.7+k*.42, 2.41, 9.75), (.06, .06, 1.5), "grey", 0) for k in (-1.6, 0, 1.6)]; b.box((2.47, 1.6, 9.85), (.05, 1.3, 1.1), "pane", 0); b.box((2.5, 1.6, 9.85), (.06, .06, 1.2), "grey", 0); b.box((1.7, 1.5, 10.68), (1.8, 2.3, .10), "grey", .02)
    truss(b, (-.5, .6, 9.6), (-.5, 17.0, 12.6), 1.25, 11, "yellow", .09); [b.cyl((-.5+k*.7, -1.6, 10.6), (-.5, -2.0, 15.2), .13, "yellow", n=8) for k in (-1, 1)]; [b.cyl((-.5+k*.7, -4.2, 10.6), (-.5, -2.0, 15.2), .10, "yellow", n=8) for k in (-1, 1)]; b.cyl((-1.0, -2.0, 15.2), (0, -2.0, 15.2), .28, "steel", n=16)
    [b.cyl((-.5+k*.3, -2.0, 15.3), (-.5+k*.3, 16.4, 13.1), .03, "bare", n=5) for k in (-1, 1)]; [b.cyl((-.5+k*.3, -2.0, 15.3), (-.5+k*.3, 9, 11.9), .03, "bare", n=5) for k in (-1, 1)]; b.cyl((-.8, 17.1, 12.5), (-.2, 17.1, 12.5), .40, "steel", n=20); b.box((-.5, 17.0, 13.3), (.7, .5, .12), "dark", 0); b.cyl((-.5, 17.0, 13.3), (-.5, 17.0, 13.7), .05, "lamp", n=8)
    [b.cyl((-.5+k*.10, 17.45, 12.4), (-.5+k*.10, 17.45, 6.4), .018, "bare", n=4) for k in (-1, 1)]; b.box((-.5, 17.45, 6.1), (.5, .3, .7), "yellow", .04); b.cyl((-.5, 17.45, 5.75), (-.5, 17.45, 5.5), .07, "steel", n=8); rope_(b, [(-.5, 17.45, 5.5), (-.3, 17.45, 5.32), (-.3, 17.45, 5.1), (-.5, 17.45, 4.95), (-.7, 17.45, 5.05)], .06, "steel", 7)
    [head(b, (-.5, y, z), (0, .1, -1), 1.0, 2) for y, z in ((6.5, 10.0), (13.0, 11.2))]; b.text("8 T", (.18, 7.6, 10.9), .8, (0, 1, 0), (0, 0, 1), "dark") if False else None
@model
def WkCrate(b):  # onions
    b.box((0, 0, 0), (1.7, 1.2, 1.2), "orange", .04)
    for k in (-1, 0, 1): b.box((k*.7, 0, 0), (.10, 1.26, 1.26), "steel", .01)
    b.pipe([(-.6, 0, .6), (0, 0, 1.3), (.6, 0, .6)], .025, "steel", False)
@model
def WkBarge(b):  # an ice barge, 46 m: engine and tanks aft, an open cage for the ice, a cabin ahead of it. +X is forward
    truss(b, (-15, 0, 0), (19, 0, 0), 1.7, 14, "pale", .13); q90 = Matrix.Rotation(math.pi/2, 4, "Y")
    for k in (-1, 1):
        for z in (-1, 1): b.box((4, k*4.6, z*3.4), (22.4, .34, .34), "grey", .03)
        b.tank((-15.5, k*2.9, 0), (-9.5, k*2.9, 0), 1.9, "foil", 3); [b.cyl((x-.07, k*2.9, 0), (x+.07, k*2.9, 0), 1.96, "steel", n=28) for x in (-14.2, -12.5, -10.8)]; [b.cyl((x, k*2.9, 0), (x, 0, 0), .10, "steel", n=6) for x in (-14.2, -10.8)]; b.cyl((-15.6, k*2.9, 0), (-17.0, k*1.4, 0), .16, "lag", n=10); b.cyl((-15.7, k*2.9, 0), (-15.45, k*2.9, 0), .4, "bare", n=16)
    for i in range(9):
        x = -7+i*2.75
        for z in (-1, 1): b.box((x, 0, z*3.4), (.20, 9.2, .24), "grey", 0)
        for k in (-1, 1): b.box((x, k*4.6, 0), (.20, .24, 6.8), "grey", 0); i < 8 and b.cyl((x, k*4.6, -3.2 if i % 2 else 3.2), (x+2.75, k*4.6, 3.2 if i % 2 else -3.2), .07, "steel", n=6); b.cyl((x, k*4.4, k*3.2), (x, k*.8, k*.7), .09, "steel", n=6); b.cyl((x, k*4.4, -k*3.2), (x, k*.8, -k*.7), .09, "steel", n=6); i % 2 == 0 and b.box((x, k*4.74, 3.0), (.30, .10, .5), "orange", .02)
    for k in (-1, 1): [b.box((4, k*3.0+j*.25, 3.56), (22, .20, .04), "deck", 0) for j in (-1, 0, 1)]; hrail(b, [(-7, k*3.5, 3.56), (15, k*3.5, 3.56)]); [b.box((x, k*4.6, -3.7), (.9, .5, .3), "steel", .03) for x in (-4, 4, 12)]
    b.cyl((-20.5, 0, 0), (-17.4, 0, 0), 2.3, "orange", n=36); [b.cyl((x-.06, 0, 0), (x+.06, 0, 0), 2.38, "steel", n=36) for x in (-20.4, -19, -17.5)]; b.cyl((-17.4, 0, 0), (-15, 0, 0), 2.3, "grey", r2=1.0, n=36); [b.box((-18.9, math.cos(a)*2.36, math.sin(a)*2.36), (1.3, .55, .10), "steel", .02, Matrix.Rotation(a-math.pi/2, 3, "X").to_quaternion()) for a in [i/8*math.tau for i in range(8)]]
    move(b, shell(b, [(-20.4, .6), (-21.2, .95), (-22, 1.25), (-23, 1.6), (-24, 1.9)], "steel", "dark", n=32), q90); [rope_(b, [(x, math.cos(i/24*math.tau)*r, math.sin(i/24*math.tau)*r) for i in range(25)], .05, "bare", 5) for x, r in ((-21.2, .99), (-22, 1.29), (-23, 1.64), (-23.9, 1.90))]; [b.cyl((-20.5, math.cos(a)*1.7, math.sin(a)*1.7), (-22, math.cos(a)*1.32, math.sin(a)*1.32), .07, "bare", n=6) for a in (.5, 2.6, 4.7)]
    b.cyl((18.4, 0, 0), (23, 0, 0), 2.0, "pale", n=40); b.cyl((23, 0, 0), (24.2, 0, 0), 2.0, "grey", r2=1.1, n=40); b.cyl((24.2, 0, 0), (24.5, 0, 0), 1.0, "orange", n=28); b.cyl((24.5, 0, 0), (24.56, 0, 0), .72, "dark", n=24); [b.cyl((x-.05, 0, 0), (x+.05, 0, 0), 2.06, "steel", n=40) for x in (18.5, 19.7, 21.0, 22.95)]; b.cyl((20.0, 0, 0), (20.4, 0, 0), 2.035, "orange", n=40); b.cyl((17.6, 0, 0), (18.4, 0, 0), 1.3, "steel", r2=1.9, n=28)
    [b.cyl((x, k*1.55, -1.5), (x+1.2, k*1.55, -1.5), .30, "white", n=14) for x in (18.8, 20.4) for k in (-1, 1)]; b.box((20.6, 0, 2.18), (2.2, 1.0, .35), "grey", .04); b.box((22.4, 0, 2.2), (.9, 1.7, .5), "dark", .05); [b.box((22.87, k*.5, 2.2), (.04, .5, .26), "lamp", 0) for k in (-1, 1)]
    for k in (-1, 1): radwing(b, (-12.5, k*4.9, 0), (0, k, .001), (0, 0, 1), 5.4, 2.3, 5); b.cyl((-12.5, k*2, 0), (-12.5, k*5.1, 0), .14, "steel", n=8); [b.cyl((17.0, k*1.0, z*.9), (17.0, k*1.7, z*1.6), .12, "steel", r2=.24, n=10) for z in (-1, 1)]; b.box((17.0, k*.95, 0), (.7, .3, 1.9), "grey", .03)
    b.cyl((21.4, 0, 2.3), (21.4, 0, 4.4), .05, "steel", n=6); b.cyl((21.4, 0, 4.4), (21.4, 0, 4.6), .12, "lamp", n=10)
    for k in (-1, 1): b.text("RB-2", (4, k*4.80, 2.45), 1.05, (-k, 0, 0), (0, 0, 1), "white") if False else b.box((3.9, k*4.80, 2.35), (4.6, .05, 1.4), "pale", .01) or b.text("RB-2", (3.9, k*4.84, 2.35), 1.0, (-k, 0, 0), (0, 0, 1), "dark")
@model
def WkCabin(b):  # people aboard: a band of windows, a hatch, a rail, suits' air plugged in beside the door
    for i in range(14):
        a = (i+.5)/14*math.tau; o = V((0, math.cos(a), math.sin(a))); q = Matrix((V((1, 0, 0)), V((0, -math.sin(a), math.cos(a))), o)).transposed().to_quaternion()
        if 1 < a < 2.1: continue
        b.box(V((21.95, 0, 0))+o*2.02, (.86, .62, .10), "steel", .02, q); b.box(V((21.95, 0, 0))+o*2.06, (.66, .44, .06), "pane" if i % 4 else "glass", 0, q); b.box(V((21.95, 0, 0))+o*2.10, (.03, .44, .05), "dark", 0, q)
    b.box((19.1, 1.99, 0), (.95, .14, 1.7), "orange", .04); b.cyl((19.1, 2.06, .1), (19.1, 2.12, .1), .22, "steel", n=16); [b.cyl((19.1+k*.65, 2.3, -.8), (19.1+k*.65, 2.3, .9), .03, "yellow", n=5) for k in (-1, 1)]
@model
def WkPilot(b):  # nobody aboard: plates over the windows, a mast of aerials, two folded hands, eyes on brackets
    for i in range(14): a = (i+.5)/14*math.tau; o = V((0, math.cos(a), math.sin(a))); q = Matrix((V((1, 0, 0)), V((0, -math.sin(a), math.cos(a))), o)).transposed().to_quaternion(); b.box(V((21.95, 0, 0))+o*2.03, (.9, .70, .06), "steel", .01, q); [b.cyl(V((21.95+u, 0, 0))+o*2.05, V((21.95+u, 0, 0))+o*2.09, .04, "bare", n=6) for u in (-.36, .36)]
    truss(b, (21.4, 0, 2.3), (21.4, 0, 5.4), .5, 5, "pale", .04); bowl(b, aimed((21.4, 0, 6.0), (.75, 0, .66)), .12, .95, .62, 28, 4, 8); feed(b, aimed((21.4, 0, 6.0), (.75, 0, .66)), .95, .62, 3); b.cyl((21.4, 0, 5.4), (21.4, 0, 5.95), .12, "steel", n=10); [b.cyl((21.4, k*.2, 4.2), (21.4, k*1.4, 4.2), .02, "steel", n=4) or b.cyl((21.4, k*1.4, 3.7), (21.4, k*1.4, 4.7), .02, "white", n=4) for k in (-1, 1)]
    for k in (-1, 1):
        p = [V(v) for v in ((18.9, k*1.9, -.5), (18.2, k*3.3, -.9), (21.0, k*3.6, -1.4), (21.7, k*3.2, -1.5))]
        for i, (u, v) in enumerate(zip(p, p[1:])): b.cyl(u, v, .15-i*.03, "pale", n=12); b.ball(v, .23-i*.03, "orange"); b.cyl(u+(v-u)*.15+V((0, 0, .16)), u+(v-u)*.85+V((0, 0, .16)), .025, "dark", n=5)
        [b.cyl(p[3], p[3]+V((.55, j*.16, -.10)), .045, "steel", n=6) for j in (-1, 0, 1)]; b.box((23.3, k*1.5, 1.0), (.45, .3, .3), "dark", .03); b.cyl((23.5, k*1.5, 1.0), (23.62, k*1.5, 1.0), .11, "glass", n=16); b.cyl((23.2, k*1.5, 1.0), (22.9, k*1.6, 1.0), .05, "steel", n=5)
@model
def WkCube(b):  # ice cut square: flat sawn faces, chipped edges, two web slings with their ratchets, bearers under it. The ice (Y_bale) takes the colour of what it stands for
    N = random.Random(9); k0 = b.slot("ice"); n = 14; h = 1.45; chip = [(V([N.choice((-1, 1)) if i != j % 3 else N.uniform(-.9, .9) for i in range(3)]), N.uniform(.13, .30)) for j in range(16)]; vs = {}
    def vert(key):
        if key not in vs:
            p = V([i/n*2-1 for i in key]); e = sum(abs(c) > .99 for c in p); q = p.copy()
            if e > 1: q *= .985 if e == 2 else .965
            for c, r in chip: g = (p-c).length; q -= (p.normalized()*max(0, 1-g/r)*r*.46)
            vs[key] = b.bm.verts.new(q*h)
        return vs[key]
    for a in range(3):
        for s in (0, n):
            for u in range(n):
                for v in range(n):
                    def at(p, q): t = [0, 0, 0]; t[a] = s; t[(a+1) % 3] = p; t[(a+2) % 3] = q; return vert(tuple(t))
                    f = [at(u, v), at(u+1, v), at(u+1, v+1), at(u, v+1)]; b.bm.faces.new(f if s else f[::-1]).material_index = k0
    for x in (-.8, .8): [b.box((x, k*1.475, 0), (.11, .012, 2.95), "yellow", 0) for k in (-1, 1)]; [b.box((x, 0, k*1.475), (.11, 2.96, .012), "yellow", 0) for k in (-1, 1)]; b.box((x, 1.50, .3), (.16, .06, .26), "steel", .01)
    b.box((.0, 1.485, -.55), (.5, .012, .34), "white", 0); b.text("22 T", (0, 1.497, -.55), .16, (-1, 0, 0), (0, 0, 1), "dark")
@model
def WkSlip(b):  # the ways: 150 m of open steel. Two slide rails down the middle with cradles on them, a walkway each side, the gantry's own rails outboard on brackets, a winch house at the head
    N = random.Random(31); H = 4.4
    for k in (-1, 1):
        girder(b, (-75, k*10.4, -2.1), (75, k*10.4, -2.1), 2.4, .9, 50, "grey"); b.box((0, k*H, -.35), (150, .8, 1.5), "grey", .04); b.box((0, k*H, .47), (150, .16, .16), "bare", .02); b.box((0, k*H, .41), (150, .44, .04), "steel", 0)
        for i in range(75): b.box((-74+i*2, k*(H+.42), -.35), (.07, .06, 1.3), "steel", 0); b.box((-74+i*2, k*(H-.42), -.35), (.07, .06, 1.3), "steel", 0)
        girder(b, (-75, k*15.2, -.75), (75, k*15.2, -.75), 1.5, .8, 50, "grey"); b.box((0, k*15.2, .13), (150, .14, .16), "bare", .02)
        for i in range(26): x = -75+i*6; b.box((x, k*12.8, -.35), (.28, 4.2, .5), "steel", .02); b.cyl((x, k*10.7, -2.7), (x, k*14.9, -.7), .12, "steel", n=8); b.box((x, k*14.8, -.75), (.5, .06, .9), "steel", 0)
        for i in range(25):  # the walkway, panel by panel, on its bearers
            x = -72+i*6; [plate_(b, (x+j*1.5, k*8.1+N.uniform(-.01, .01), -.10), (2.94, 3.0, .10)) for j in (-1, 1)]; b.box((x, k*9.78, .02), (5.9, .10, .22), "yellow", 0)
        hrail(b, [(-74, k*9.85, -.05), (-31, k*9.85, -.05)]); hrail(b, [(-27, k*9.85, -.05), (24, k*9.85, -.05)]); hrail(b, [(28, k*9.85, -.05), (74, k*9.85, -.05)])
        for i in range(6): mastlamp(b, -62+i*25, k*17.4, -.7, 7.8, (-62+i*25, 0), i % 2 == 0); b.box((-62+i*25, k*16.6, -.72), (1.0, 2.2, .16), "steel", .01); b.cyl((-62+i*25, k*17.2, -.8), (-62+i*25, k*15.4, -1.4), .08, "steel", n=6)
        b.box((0, k*6.35, -.22), (149, .55, .05), "steel", 0); [b.box((0, k*6.35+j*.27, -.14), (149, .03, .16), "steel", 0) for j in (-1, 1)]; [rope_(b, [(-74+i*12.3, k*6.35+j*.10+N.uniform(-.03, .03), -.13) for i in range(13)], .045, m, 5) for j, m in ((-2, "dark"), (-1, "dark"), (0, "orange"), (1, "dark"), (2, "white"))]  # power, hydraulics and gas in one tray
    for i in range(26):  # what ties the two sides together
        x = -75+i*6; b.box((x, 0, -1.55), (.40, 20.6, .7), "grey", .03); b.box((x, 0, -2.9), (.24, 20.6, .30), "steel", 0); [b.cyl((x, j*10.2, -2.9), (x, 0, -1.8), .07, "steel", n=6) for j in (-1, 1)]
        if i < 25: s = 1 if i % 2 else -1; b.cyl((x, -10*s, -2.9), (x+6, 10*s, -2.9), .07, "steel", n=6); [plate_(b, (x+3, j*1.95, -.16), (5.8, 3.6, .08)) for j in (-1, 1) if i % 5 != 2 or j > 0]
    for x in range(-69, 70, 12): b.text(f"{(x+75)//6:d}", (x, 5.35, -.045), .9, (1, 0, 0), (0, 1, 0), "white")
    for s in (-1, 1):  # cast ore block at both ends, pinned
        b.box((s*77.2, 0, -1.9), (4.4, 25, 3.8), "block", .12); [b.box((s*77.2, y, -1.9), (4.46, .05, 3.84), "dark", 0) for y in (-6.2, 0, 6.2)]; [b.cyl((s*77.2+dx, y, -.2), (s*77.2+dx, y, .28), .20, "steel", n=12) for dx in (-1.4, 1.4) for y in (-10.4, -4.4, 4.4, 10.4)]; b.box((s*75.4, 0, .55), (.9, 11, 1.1), "yellow", .05); [b.box((s*74.92, y, .55), (.04, .7, .9), "dark", 0) for y in range(-5, 6, 2)]
        for j in (-1, 1): b.box((s*77.6, j*13.6, -1.4), (2.0, 2.0, 2.0), "pale", .10); [b.cyl((s*77.6+d.x*1.0, j*13.6+d.y*1.0, -1.4), (s*77.6+d.x*1.6, j*13.6+d.y*1.6, -1.4), .16, "steel", r2=.34, n=14) for d in (V((s, 0)), V((0, j)))]; b.cyl((s*77.6, j*13.6, -2.4), (s*77.6, j*13.6, -3.1), .16, "steel", r2=.36, n=14)
    for x, h in ((-59, 3.3), (-46, 3.0), (-31, 2.7), (-15, 2.6), (4, 2.6), (24, 2.8), (45, 3.1), (48.6, 3.1), (63, 3.5)): cradle_(b, x, H, h)
    # the winch that hauls the cradles: a house with a window over the drum
    b.box((-70, -8.0, 1.75), (6.4, 3.4, 3.4), "pale", .06); b.box((-70, -8.0, 3.55), (6.8, 3.8, .16), "grey", .03); [b.box((-72.8+i*1.4, -6.27, 1.7), (.07, .05, 3.2), "grey", 0) for i in range(5)]; window(b, (-69.6, -6.28, 2.25), 2.6, .9, (0, 1, 0)); window(b, (-66.78, -8.2, 2.25), 1.6, .8, (1, 0, 0), bars=1); b.box((-72.2, -6.24, 1.15), (.95, .10, 2.1), "orange", .02); b.box((-72.2, -6.12, 2.5), (1.2, .4, .05), "dark", 0); b.text("SLIP 1", (-68.6, -6.255, 3.1), .42, (-1, 0, 0), (0, 0, 1), "dark")
    lad(b, (-73.35, -7.4, 0), (-73.35, -7.4, 4.5), (-1, 0, 0)); hrail(b, [(-73.1, -6.3, 3.62), (-66.8, -6.3, 3.62), (-66.8, -9.7, 3.62), (-73.1, -9.7, 3.62)]); b.box((-68.4, -8.4, 4.0), (1.5, 1.3, .7), "grey", .04); b.cyl((-68.4, -8.4, 4.35), (-68.4, -8.4, 4.42), .45, "dark", n=18); b.cyl((-71.6, -9.2, 3.6), (-71.6, -9.2, 7.4), .035, "steel", n=6); b.box((-71.6, -9.2, 6.4), (.6, .04, .35), "orange", 0)
    reel(b, (-69, 0, 1.75), 1.55, 3.2, "steel", (0, 1, 0)); b.box((-69, 0, .02), (3.6, 5.4, .26), "steel", .03); b.box((-69, 2.6, 1.6), (1.2, .9, 1.3), "orange", .05); b.cyl((-69, 2.1, 1.75), (-69, 3.6, 1.75), .34, "grey", n=18); [b.cyl((-68.2, y, 2.5), (-59.6, y, 1.9), .035, "bare", n=5) for y in (-.7, .7)]; [b.cyl((-58.4, y, 1.9), (-46.6, y, 1.9), .035, "bare", n=5) for y in (-.7, .7)]
    # what lies about: gas, cable, cases, a tool wagon
    for x, k in ((-52, 1), (-20, -1), (12, 1), (40, -1), (66, 1)): bottles(b, x, k*7.4, -.05, 6); rope_(b, [(x+1.3, k*7.4, .25), (x+1.9, k*7.2, .03), (x+2.4, k*8.0, .03), (x+1.6, k*8.4, .03), (x+1.1, k*7.9, .05), (x+1.9, k*7.5, .06), (x+2.6, k*7.0, .03), (x+3.1, k*6.2, .0)], .04, "orange"); b.box((x-1.8, k*7.3, .55), (.8, .5, 1.1), "grey", .03); b.box((x-1.8, k*(7.3+.27), .8), (.5, .02, .3), "glass", 0)
    for x, k, s in ((-38, -1, 1), (-8, 1, 2), (19, 1, 3), (33, 1, 4), (54, -1, 5), (-63, 1, 6)): boxes(b, x, k*7.7, -.05, s)
    for x, y in ((-34, 7.2), (-33.3, 7.4), (28, -7.3), (28.6, -8.0), (29.3, -7.3), (58, 7.5)): drum_(b, x, y, -.05, "orange" if x < 0 else "pale")
    reel(b, (-25, 7.6, .98), .85, .9, "orange"); reel(b, (8, -7.6, .98), .85, .9); reel(b, (50, 7.6, .9), .78, .8, "steel")
    for i in range(4):  # posts the boats tie to, a rubber face on each, a line of tyres would be too much
        x = -52+i*30; truss(b, (x, 15.8, -.8), (x, 21.2, -.8), .9, 3, "grey", .07); b.cyl((x, 21, -1.2), (x, 21, 1.4), .30, "yellow", n=16); b.cyl((x, 21, 1.4), (x, 21, 1.58), .46, "yellow", n=16); b.box((x, 21.6, -.7), (1.1, .35, 1.5), "dark", .06); rope_(b, [(x+.31*math.cos(a), 21+.31*math.sin(a), .4+a*.02) for a in [j*.7 for j in range(28)]], .035, "white", 5)
    b.box((-22, 18.6, -.12), (1.4, 5.6, .10), "deck", .01); hrail(b, [(-22.7, 15.9, -.1), (-22.7, 21.3, -.1)], gap=1.3); hrail(b, [(-21.3, 15.9, -.1), (-21.3, 21.3, -.1)], gap=1.3)  # a brow to the first berth
    b.cyl((-40, 21.0, 1.9), (-34, 21.0, 1.9), .015, "steel", n=5); b.cyl((-40, 21, -.7), (-40, 21, 2.0), .05, "steel", n=6); b.cyl((-34, 21, -.7), (-34, 21, 2.0), .05, "steel", n=6); b.box((-37, 21, -.75), (7, .3, .2), "steel", 0); [b.box((-37, y, -.75), (.2, 5.4, .16), "steel", 0) for y in (18.3,)]
    for i, (m, w, h) in enumerate((("white", .7, 1.0), ("orange", .8, 1.2), ("grey", .6, .6), ("white", .9, 1.3), ("yellow", .5, .6), ("lag", .8, 1.1))):  # washing, pegged at the corners and stiff as board
        x = -39.5+i*1.0; r = [[b.bm.verts.new((x+(u/5-.5)*w, 21+.07*math.sin(u*1.7+v*1.1+i), 1.88-v/5*h+(.05 if v == 0 and 0 < u < 5 else 0)*-1)) for u in range(6)] for v in range(6)]; r2 = [[b.bm.verts.new(p.co+V((0, .03, 0))) for p in l] for l in r]; kk = b.slot(m)
        for g_, f in ((r, 1), (r2, -1)):
            for v in range(5):
                for u in range(5): q = (g_[v][u], g_[v][u+1], g_[v+1][u+1], g_[v+1][u]); fc = b.bm.faces.new(q[::f]); fc.material_index = kk; fc.smooth = True
        e = [r[0][u] for u in range(6)]+[r[v][5] for v in range(1, 6)]+[r[5][u] for u in range(4, -1, -1)]+[r[v][0] for v in range(4, 0, -1)]; e2 = [r2[0][u] for u in range(6)]+[r2[v][5] for v in range(1, 6)]+[r2[5][u] for u in range(4, -1, -1)]+[r2[v][0] for v in range(4, 0, -1)]
        for a in range(len(e)): b.bm.faces.new((e[a], e2[a], e2[(a+1) % len(e)], e[(a+1) % len(e)])).material_index = kk
    b.text("TROJAN YARD", (-8, 15.62, -.75), 1.05, (-1, 0, 0), (0, 0, 1), "white"); b.text("TROJAN YARD", (-8, -15.62, -.75), 1.05, (1, 0, 0), (0, 0, 1), "white")
def leg(b, p, q, w0, w1):  # a box leg, wider at the top
    p, q = V(p), V(q); k = b.slot("yellow"); r = [[b.bm.verts.new(c+V((i*w/2, j*w/2*1.2, 0))) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for c, w in ((p, w0), (q, w1))]
    for i in range(4): b.bm.faces.new((r[0][i], r[0][(i+1) % 4], r[1][(i+1) % 4], r[1][i])).material_index = k
@model
def WkGantry(b):  # walks the slip on its rails: 34 m high. Two box girders, raked legs with ties, a cab hung under the beam, a trolley with a spreader. +X along the slip
    N = random.Random(5)
    for k in (-1, 1):
        for i in (-1, 1):
            leg(b, (i*4.5, k*15.2, 1.7), (i*1.7, k*15.2, 32.0), .9, 1.5); b.box((i*4.5, k*15.2, 1.45), (3.2, .9, .6), "orange", .06); [bogie(b, i*4.5+j*1.0, k*15.2, .21) for j in (0,)]; b.box((i*6.35, k*15.2, .95), (.5, .7, .5), "yellow", .04); b.box((i*6.64, k*15.2, .95), (.10, .5, .4), "dark", .02)
            for z in (6, 13, 20, 27): u = (z-1.7)/30.3; x = i*(4.5+(1.7-4.5)*u); w = .9+.6*u; b.box((x, k*15.2, z), (w+.06, w*1.2+.06, .14), "orange" if z == 6 else "grey", 0); [b.cyl((x+a*w*.4, k*(15.2+w*.62), z+c), (x+a*w*.4, k*(15.2+w*.66), z+c), .035, "bare", n=5) for a in (-1, 1) for c in (-.3, .3)]
        for z, w in ((9, 7.6), (21, 5.4)): b.box((0, k*15.2, z), (w, .7, .9), "yellow", .05)
        for za, zb in ((2.4, 9), (9, 21), (21, 31)): xa, xb = 4.5-2.8*(za-1.7)/30.3, 4.5-2.8*(zb-1.7)/30.3; b.cyl((-xa, k*15.2, za), (xb, k*15.2, zb), .14, "yellow", n=8); b.cyl((xa, k*15.2, za), (-xb, k*15.2, zb), .14, "yellow", n=8)
        xl = lambda z: 4.5-2.8*(z-1.7)/30.3+.85; lad(b, (xl(2), k*15.2, 2), (xl(31.5), k*15.2, 31.5), (1, 0, 0), .5, True)
        for z in (11, 21.6): b.box((xl(z)+.7, k*15.2, z), (1.5, 1.6, .06), "deck", 0); hrail(b, [(xl(z)+.1, k*14.4, z), (xl(z)+1.4, k*14.4, z), (xl(z)+1.4, k*16.0, z), (xl(z)+.1, k*16.0, z)], gap=1.3)
        for z in range(3, 6): [b.box((i*(4.5-2.8*(z-1.7)/30.3), k*15.2, z+.3), (1.02, 1.2, .28), "dark", 0) for i in (-1, 1)]
        b.box((-2.3, k*15.9, 4.4), (1.3, .7, 1.8), "grey", .04); b.box((-2.3, k*16.27, 4.4), (1.0, .03, 1.5), "orange", 0); rope_(b, [(-2.3, k*15.9, 3.5), (-3.4, k*15.8, 2.6), (-4.2, k*15.7, 1.8)], .05, "dark"); reel(b, (2.2, k*15.9, 3.9), .95, .7, "dark", (0, 1, 0)); b.box((2.2, k*15.9, 2.6), (1.6, .9, .10), "steel", 0); b.cyl((2.2, k*15.3, 2.6), (2.2, k*15.2, 1.2), .10, "steel", n=6)
    for i in (-1, 1):
        b.box((i*1.7, 0, 33), (1.1, 38, 2.2), "yellow", .08); [b.box((i*1.7, -18+j*2, 33), (1.2, .10, 2.3), "yellow" if j % 3 else "grey", 0) for j in range(19)]; b.box((i*1.7, 0, 34.14), (.14, 37, .12), "bare", 0); b.box((i*2.65, 0, 34.1), (.9, 37.6, .06), "deck", 0); hrail(b, [(i*3.08, -18.8, 34.1), (i*3.08, 18.8, 34.1)]); b.text("TROJAN YARD  40 T", (i*2.27, -2, 33.05), 1.3, (0, i, 0), (0, 0, 1), "dark")
    for k in (-1, 1): b.box((0, k*17.9, 33), (3.4, 1.4, 1.9), "yellow", .06); b.box((0, k*17.9, 34.3), (1.6, 1.0, .7), "grey", .04)
    rope_(b, [(-2.35, -18+j*2.0, 32.2-(.7 if j % 2 else 0)) for j in range(12)], .045, "dark"); [b.box((-2.35, -18+j*4.0, 32.3), (.16, .16, .16), "steel", 0) for j in range(6)]  # the cable that follows the trolley
    b.box((0, 4, 34.55), (4.0, 3.2, .5), "orange", .05); b.box((0, 3.4, 35.3), (2.4, 1.2, 1.1), "grey", .05); reel(b, (0, 5.0, 35.6), .62, 1.6, "steel"); [b.cyl((i*1.7, 4+j*1.2, 34.36), (i*1.7+.2, 4+j*1.2, 34.36), .20, "steel", n=14) for i in (-1, 1) for j in (-1, 1)]
    [b.cyl((i*.45, 4+j*.2, 34.3), (i*.25, 4+j*.2, 13.4), .022, "bare", n=4, cap=False) for i in (-1, 1) for j in (-1, 1)]; b.box((0, 4, 13), (1.2, .5, 1.0), "yellow", .06); [b.cyl((0, 4+j*.28, 13.1), (0, 4+j*.34, 13.1), .36, "steel", n=18) for j in (-1, 1)]; b.cyl((0, 4, 12.5), (0, 4, 12.1), .12, "steel", n=8); rope_(b, [(0, 4, 12.1), (.32, 4, 11.85), (.34, 4, 11.5), (0, 4, 11.25), (-.3, 4, 11.4)], .10, "steel", 8); [b.box((k*.2-.4, 4, 13.36), (.14, .52, .24), "dark", 0) for k in range(5)]
    b.box((0, -11.5, 30.5), (2.6, 2.8, 2.6), "pale", .10); b.box((0, -10.06, 30.7), (2.3, .05, 1.5), "pane", 0); [b.box((x, -10.02, 30.7), (.08, .08, 1.6), "grey", 0) for x in (-1.15, -.4, .4, 1.15)]; [b.box((x*1.31, -11.0, 30.7), (.04, 1.5, 1.3), "pane", 0) or b.box((x*1.33, -11.0, 30.7), (.06, .06, 1.3), "grey", 0) for x in (-1, 1)]; b.box((0, -9.8, 31.66), (2.6, .6, .05), "dark", 0); b.box((0, -10.5, 29.15), (2.2, .9, .10), "grey", .02); [b.cyl((x, -11.5, 31.8), (x, -11.5, 32.4), .10, "steel", n=6) for x in (-1, 1)]; b.box((0, -13.4, 29.3), (1.6, 1.0, .06), "deck", 0); hrail(b, [(-.8, -13.0, 29.3), (-.8, -13.9, 29.3), (.8, -13.9, 29.3), (.8, -13.0, 29.3)], gap=.9)
    for k in (-14.6, -7, 8, 14.6): head(b, (1.7, k, 31.6), (.1, 0, -1), 1.3, 3); head(b, (-1.7, k, 31.6), (-.1, 0, -1), 1.0, 2)
    b.cyl((0, -18, 35), (0, -18, 36.4), .05, "steel", n=5); b.cyl((0, -18, 36.4), (0, -18, 36.6), .12, "lamp", n=10)
def shop_(b, x, y, h, door, name=""):  # a steel workshop: portal frames, ribbed cladding outside, bare frames and lamps inside, a roller door part way up, on two arms from the side of the slip
    N = random.Random(int(x)); 
    for k in (-1, 1): girder(b, (k*x*.32-.5, -y/2-2.5, -.9), (k*x*.32+.5, -y/2-2.5, -.9), 1.0, 9, 1, "grey"); b.cyl((k*x*.32, -y/2-6.6, -1.6), (k*x*.32, -y/2+1, -.5), .14, "steel", n=8)
    nx = round(x/3); ny = round(y/3)
    for i in range(nx):
        for j in range(ny): plate_(b, ((i+.5)*x/nx-x/2, (j+.5)*y/ny-y/2, -.06), (x/nx-.05, y/ny-.05, .12))
    b.box((0, 0, -.35), (x+.2, y+.2, .40), "grey", .04); w = (x-door)/2; m = "pale"
    def clad(c, d, ax):  # a wall skin with ribs outside and girts inside
        b.box(c, d, m, 0); L = d[ax]; n = max(1, int(L/.55)); s = 1 if c[1-ax] > 0 else -1
        for i in range(n): p = V(c); p[ax] += ((i+.5)/n-.5)*L; p[1-ax] += s*.10; q = [.07, .07, d[2]]; b.box(p, q, m, 0)
        for z in (.28, .62): p = V(c); p.z = c[2]-d[2]/2+d[2]*z; p[1-ax] -= s*.10; q = [0, 0, .14]; q[ax] = L; q[1-ax] = .10; b.box(p, q, "steel", 0)
    clad((0, y/2-.08, h/2), (x, .10, h), 0); [clad((k*(x/2-.08), 0, h/2), (.10, y, h), 1) for k in (-1, 1)]; [clad((k*(x-w)/2, -y/2+.08, h/2), (w, .10, h), 0) for k in (-1, 1) if w > .3]; clad((0, -y/2+.08, h-.7), (door, .10, 1.4), 0)
    f = max(2, round(x/5))
    for i in range(f+1):  # portal frames
        X = -x/2+.25+i*(x-.5)/f; [b.box((X, k*(y/2-.35), h/2), (.22, .30, h), "grey", 0) for k in (-1, 1) if k > 0 or abs(X) > door/2-.1]; b.box((X, 0, h-.30), (.22, y-.4, .42), "grey", 0)
        if i < f: b.box((X+(x-.5)/f/2, 0, h-.62), (.24, y*.55, .10), "dark", 0); b.box((X+(x-.5)/f/2, 0, h-.69), (.14, y*.52, .05), "lamp", 0)
    b.box((0, 0, h+.10), (x+.7, y+.7, .16), "grey", .03); [b.box((-x/2+(i+.5)*x/round(x), 0, h+.21), (.08, y+.6, .07), "grey", 0) for i in range(round(x))]; hrail(b, [(-x/2, -y/2, h+.18), (x/2, -y/2, h+.18), (x/2, y/2, h+.18), (-x/2, y/2, h+.18), (-x/2, -y/2, h+.18)])
    for k in (-1, 1): b.box((k*x*.27, y*.12, h+.65), (1.7, 1.5, .9), "pale", .05); b.cyl((k*x*.27, y*.12, h+1.1), (k*x*.27, y*.12, h+1.18), .55, "dark", n=20); [b.box((k*x*.27, y*.12, h+1.2), (1.1, .05, .03), "steel", 0, Matrix.Rotation(t, 3, "Z").to_quaternion()) for t in (0, 1.05, 2.1)]; b.box((k*x*.27-1.4, y*.12, h+.5), (1.2, .5, .5), "foil", .03)
    b.box((0, -y/2+.02, h-1.3), (door+.3, .5, .62), "orange", .05); [b.box((k*(door/2+.05), -y/2-.02, (h-1.4)/2), (.20, .24, h-1.4), "yellow", 0) for k in (-1, 1)]; [b.box((0, -y/2+.05, h-1.72-i*.16), (door-.1, .05, .13), "steel", 0) for i in range(5)]; b.box((0, -y/2+.05, h-2.56), (door-.1, .09, .16), "yellow", 0)
    [head(b, (s*door*.32, -y/2-.5, h-.25), (0, -.5, -1), 1.4, 3) or b.cyl((s*door*.32, -y/2, h-.1), (s*door*.32, -y/2-.4, h-.2), .05, "steel", n=5) for s in ((-1, 1) if door > 6 else (0,))]; lad(b, (x/2+.22, y*.3, 0), (x/2+.22, y*.3, h+1.2), (1, 0, 0), .5, True)
    for i, (r, mm) in enumerate(((.09, "lag"), (.06, "orange"), (.06, "dark"))): X = -x/2-.25; Y = -y*.2+i*.28; b.cyl((X, Y, -.3), (X, Y, h-.8), r, mm, n=8); [b.box((X, Y, z), (.18, r*2+.10, .08), "steel", 0) for z in (1.2, h*.55, h-1.2)]
def shed(b, x, y, h, door):  # an open-ended workshop with its lights on, on two arms from the side of the slip
    for k in (-1, 1): b.box((k*x*.32, -y/2-2.5, -.6), (1.0, 9, .9), "grey", .04)
    b.box((0, 0, -.15), (x, y, .3), "deck", .04); b.box((0, y/2-.12, h/2), (x, .24, h), "white", .04); b.box((-x/2+.12, 0, h/2), (.24, y, h), "white", .04); b.box((x/2-.12, 0, h/2), (.24, y, h), "white", .04); b.box((0, 0, h+.1), (x+.6, y+.6, .24), "grey", .04)
    w = (x-door)/2
    for k in (-1, 1): b.box((k*(x-w)/2, -y/2+.12, h/2), (w, .24, h), "white", .04)
    b.box((0, -y/2+.12, h-.5), (door, .24, 1), "orange", .04); b.box((0, -y/2-.14, h-.75), (door*.7, .3, .26), "lamp", .02); n = max(2, int(x/5))
    for i in range(n): b.box((-x/2+(i+.5)*x/n, 0, h-.18), (1.6, y*.6, .08), "lamp", 0)
    for i in range(int(x/3)): b.box((-x/2+(i+.5)*3, y/2+.06, h/2), (.16, .16, h), "grey", .02)
@model
def WkPlates(b):  # the plate shop: a roller bed end to end, a mill stand in the middle with its motor, a sheet half through it, a crane beam with magnets, racks of sheet
    x, y, h = 30, 16, 9; shop_(b, x, y, h, 24); N = random.Random(8)
    for k in (-1, 1): b.box((0, k*3.6-1, .95), (25, .35, .8), "orange", .04); [b.box((-11.6+i*2.9, k*3.6-1, .3), (.5, .7, .6), "grey", .03) for i in range(9)]
    for i in range(20): X = -11.8+i*1.24; b.cyl((X, -4.4, 1.35), (X, 2.4, 1.35), .20, "steel", n=12); b.box((X, 2.95, 1.35), (.34, .5, .4), "grey", .03); i % 2 or b.cyl((X, 3.2, 1.35), (X, 3.75, 1.35), .16, "orange", n=10)
    for k in (-1, 1): Y = k*4.5-1; b.box((-2, Y, 2.9), (2.0, 1.1, 5.4), "grey", .08); b.box((-2, Y, 5.8), (2.4, 1.4, .5), "steel", .05); [b.cyl((-2+j*.6, Y, 6.05), (-2+j*.6, Y, 6.9), .20, "bare", n=14) for j in (-1, 1)]; b.box((-2, Y-k*.0, 3.0), (.7, 1.16, 3.0), "dark", 0); [b.cyl((-2+i*.86, Y-.58, 1+j*.8), (-2+i*.86, Y-.64, 1+j*.8), .07, "bare", n=6) for i in (-1, 1) for j in range(6)]
    b.box((-2, -1, 7.1), (1.6, 10.6, .8), "orange", .06)
    for z, r in ((1.02, .50), (2.12, .50), (3.35, .68)): b.cyl((-2, -4.9, z), (-2, 2.9, z), r, "bare", n=32)
    b.box((-2, 6.2, 1.5), (2.2, 2.0, 1.8), "orange", .08); [b.box((-2+.0, 6.2, .8+i*.25), (2.26, 1.6, .05), "dark", 0) for i in range(5)]; [b.cyl((-2, 3.4, z), (-2, 5.4, z), .16, "steel", n=12) for z in (1.02, 2.12)]
    b.box((5.4, -1, 1.60), (14.2, 6.0, .06), "steel", 0); b.box((-7.4, -1, 1.63), (9.4, 6.0, .12), "steel", 0); [b.box((-11.0+i*2.2, -1.6+i % 2*1.3, 1.70), (.9, .05, .01), "white", 0) for i in range(4)]
    for k in (-1, 1): b.box((0, k*6.6, 7.7), (28.6, .30, .5), "yellow", 0)
    b.box((6.5, 0, 7.95), (.7, 13.4, .7), "yellow", .04); b.box((6.5, -1, 7.4), (1.3, 1.4, .6), "orange", .04); [b.cyl((6.5+i*.3, -1+j*.3, 7.2), (6.5+i*1.6, -1+j*1.4, 4.6), .02, "bare", n=4) for i in (-1, 1) for j in (-1, 1)]; b.box((6.5, -1, 4.55), (4.0, .3, .25), "yellow", .02); [b.cyl((6.5+i*1.7, -1+j*1.4, 4.1), (6.5+i*1.7, -1+j*1.4, 4.5), .42, "dark", n=20) for i in (-1, 1) for j in (-1, 1)]; [b.box((6.5+i*1.7, -1, 4.55), (.25, 3.0, .2), "yellow", 0) for i in (-1, 1)]; b.box((6.5, -1, 4.05), (5.6, 4.2, .05), "bare", 0)
    b.box((11.2, 4.9, 1.0), (1.8, .8, 1.9), "grey", .05); b.box((11.2, 4.46, 1.35), (1.4, .05, .7), "glass", 0); [b.box((10.75+i*.3, 4.44, 1.42), (.18, .04, .05), "lamp", 0) for i in range(3)]; b.box((11.2, 4.3, .75), (1.7, .4, .06), "steel", 0, Matrix.Rotation(.4, 3, "X").to_quaternion())
    for i in range(6): zz = .24+i*.17; b.box((-4+N.uniform(-.12, .12), -11.3+N.uniform(-.1, .1), zz), (11+N.uniform(-.8, .6), 4.6, .07), "steel" if i % 3 else "bare", 0); [b.box((-4+k*3.6, -11.3, zz+.085), (.14, 4.7, .10), "yellow", 0) for k in (-1, 0, 1)] if i < 5 else None
    [b.box((-4+k*3.6, -11.3, .09), (.4, 5.0, .22), "grey", .02) for k in (-1, 0, 1)]; b.box((-4, -11.3, -.12), (13, 5.4, .2), "deck", .02); b.text("PLATE SHOP", (0, -8.09, 8.35), .95, (1, 0, 0), (0, 0, 1), "dark"); boxes(b, 8.5, -10.6, -.02, 7); b.box((9.5, -10.6, -.12), (6, 3.6, .2), "deck", .02); bottles(b, 13.2, -7.2, 0, 5)
    for i in range(5): b.box((-13.4, -4+i*2.0, 2.0), (.9, 1.8, .08), "steel", 0); boxes(b, -13.4, -4+i*2.0, 2.0, i+20) if i in (0, 3) else None
    [b.box((-13.4, -5+i*2.0, 1.4), (.9, .08, 2.8), "grey", 0) for i in range(6)]
@model
def WkTools(b):  # the tool room: a stable door with the list on it, benches, a lathe, shelves to the roof, everything on its own hook
    shop_(b, 12, 9, 5.2, 3.4); N = random.Random(17)
    b.box((3.0, -4.66, 1.62), (2.5, .10, 3.1), "orange", .03); [b.box((3.0, -4.73, z), (2.4, .05, .14), "steel", 0) for z in (.35, 2.9)]; b.box((3.0, -4.70, 4.9-1.55), (5.2, .10, .12), "steel", 0); [b.cyl((3.0+k*.9, -4.76, 3.35), (3.0+k*.9, -4.64, 3.35), .10, "bare", n=12) for k in (-1, 1)]; b.cyl((1.95, -4.78, 1.2), (1.95, -4.78, 1.8), .03, "bare", n=6)
    b.box((3.1, -4.735, 1.85), (.95, .03, 1.35), "grey", 0); b.box((3.1, -4.755, 1.85), (.85, .01, 1.25), "white", 0); b.text("OUT", (3.1, -4.765, 2.38), .14, (1, 0, 0), (0, 0, 1), "dark"); [b.box((2.84, -4.763, 2.22-i*.095), (.24 if i % 3 else .18, .004, .025), "dark", 0) or b.box((3.28, -4.763, 2.22-i*.095), (.34 if i % 2 else .22, .004, .025), "dark", 0) for i in range(11)]; b.cyl((3.6, -4.77, 2.4), (3.6, -4.77, 1.9), .012, "orange", n=5)
    b.text("TOOLS", (-3.85, -4.575, 3.75), .62, (1, 0, 0), (0, 0, 1), "dark"); window(b, (-4.0, -4.54, 2.1), 1.9, 1.1, (0, -1, 0), "lamp", 3)
    for z in (.5, 1.3, 2.1, 2.9, 3.7):  # the shelves: bins with a lip, cases with a grip, coils of cable, cans. Nothing the same size twice
        b.box((0, 3.75, z), (11, .8, .05), "steel", 0); b.box((0, 3.36, z-.04), (11, .03, .09), "grey", 0); X = -5.2
        while X < 5.1:
            w = N.uniform(.25, .7); hh = N.uniform(.2, .58); c = V((X+w/2, 3.65, z+.03)); kind = N.randrange(4); mm = N.choice(("orange", "grey", "steel", "yellow", "pale", "dark"))
            if kind == 0: b.box(c+V((0, 0, hh*.3)), (w*.92, .56, hh*.6), mm, .02); b.box(c+V((0, -.29, hh*.16)), (w*.92, .02, hh*.32), "steel", 0); b.box(c+V((0, -.305, hh*.2)), (w*.4, .006, .07), "white", 0); [b.cyl(c+V(((k-1)*w*.24, N.uniform(-.1, .1), hh*.6)), c+V(((k-1)*w*.24, N.uniform(-.1, .1), hh*.6+N.uniform(.03, .12))), .035, "bare", n=6) for k in range(3)]
            elif kind == 1: b.box(c+V((0, 0, hh/2)), (w*.92, N.uniform(.35, .6), hh), mm, .03); b.pipe([c+V((-w*.16, -.31, hh*.62)), c+V((-w*.16, -.36, hh*.66)), c+V((w*.16, -.36, hh*.66)), c+V((w*.16, -.31, hh*.62))], .012, "dark", False); [b.box(c+V((k*w*.3, -.31, hh*.82)), (.05, .02, .07), "bare", 0) for k in (-1, 1)]
            elif kind == 2:
                r = min(w*.46, .26)
                for l in range(max(2, int(hh/.07))): b.cyl(c+V((0, 0, l*.07)), c+V((0, 0, l*.07+.07)), r*(.97+.03*(l % 2)), "dark" if mm in ("steel", "pale", "grey") else mm, n=16, cap=l == max(2, int(hh/.07))-1)
            else:
                for k in range(max(1, int(w/.17))): r = N.uniform(.055, .075); h_ = N.uniform(.14, .3); e = c+V((-w*.42+.085+k*.17, N.uniform(-.12, .12), 0)); b.cyl(e, e+V((0, 0, h_)), r, N.choice(("bare", "white", "orange", "grey")), n=10); b.cyl(e+V((0, 0, h_)), e+V((0, 0, h_+.035)), r*.45, "dark", n=8)
            X += w+N.uniform(0, .12)
    [b.box((x_, 3.75, 2.1), (.08, .8, 4.2), "grey", 0) for x_ in (-5.5, -1.85, 1.85, 5.5)]
    # the bench: a vice on its corner, drawers under it, and the board behind where every tool hangs on its own outline
    b.box((-3.6, .4, .95), (3.6, 1.1, .10), "steel", .02); [b.box((-3.6+i*1.6, .4+j*.42, .45), (.10, .10, .9), "grey", 0) for i in (-1, 1) for j in (-1, 1)]; b.box((-4.55, .45, .52), (.9, .9, .72), "orange", .03); [b.box((-4.55, -.01, .25+i*.17), (.82, .02, .14), "grey", .005) or b.cyl((-4.75, -.04, .25+i*.17), (-4.35, -.04, .25+i*.17), .012, "bare", n=6) for i in range(4)]
    b.box((-2.25, .0, 1.06), (.34, .30, .12), "grey", .02); b.box((-2.25, -.06, 1.20), (.26, .07, .20), "grey", .015); b.box((-2.25, -.22, 1.20), (.26, .07, .20), "grey", .015); b.cyl((-2.25, -.40, 1.16), (-2.25, .06, 1.16), .028, "bare", n=8); b.cyl((-2.43, -.42, 1.16), (-2.07, -.42, 1.16), .012, "bare", n=6); [b.box((-2.25, y_, 1.295), (.26, .015, .03), "bare", 0) for y_ in (-.10, -.18)]
    b.box((-3.6, .98, 1.72), (3.5, .04, 1.3), "pale", .01); [b.box((-3.6+k*1.7, .98, 1.3), (.06, .06, .7), "grey", 0) for k in (-1, 1)]
    for i in range(9): X = -5.1+i*.21; L = .22+.045*i; b.box((X, .952, 2.22-L/2), (.085, .006, L+.06), "dark", 0); b.box((X, .94, 2.22-L/2), (.035, .012, L), "bare", 0); b.cyl((X, .945, 2.22), (X, .93, 2.22), .042, "bare", n=8); b.cyl((X, .945, 2.22-L), (X, .93, 2.22-L), .034, "bare", n=8)  # spanners by size
    for i, (L, m_) in enumerate(((.42, "orange"), (.36, "yellow"), (.5, "orange"))): X = -3.05+i*.3; b.box((X, .952, 1.95), (.16, .006, L+.14), "dark", 0); b.cyl((X, .93, 1.95-L/2), (X, .93, 1.95+L/2-.06), .02, m_, n=8); b.box((X, .93, 1.95+L/2), (.15, .06, .07), "steel", .01)  # hammers
    for i in range(6): X = -2.1+i*.13; b.cyl((X, .94, 2.3), (X, .94, 2.3-.09), .022, "orange" if i % 2 else "yellow", n=8); b.cyl((X, .94, 2.21), (X, .94, 2.21-.12-.02*i), .007, "bare", n=5)  # drivers in a rail
    b.box((-1.75, .93, 2.33), (.9, .05, .03), "steel", 0); b.box((-4.4, .93, 1.45), (1.4, .10, .04), "steel", 0); [b.cyl((-5.0+i*.2, .9, 1.47), (-5.0+i*.2, .9, 1.47+.15+.05*(i % 3)), .05, ("bare", "white", "orange")[i % 3], n=10) for i in range(7)]
    b.box((-2.9, .945, 1.5), (.5, .01, .36), "white", 0); [b.box((-2.9, .938, 1.62-l*.05), (.40-.08*(l % 3), .004, .016), "dark", 0) for l in range(6)]
    b.cyl((-3.3, .35, 1.0), (-3.3, .35, 1.03), .16, "dark", n=14); b.box((-3.9, .2, 1.03), (.46, .30, .06), "grey", .01); [b.box((-3.9+k*.1, .22, 1.07), (.04, .22, .025), "bare", 0) for k in (-2, -1, 0, 1, 2)]; b.pipe([(-3.3, .35, 1.02), (-3.0, .1, 1.01), (-2.7, .25, 1.01)], .012, "orange", False)
    # the lathe: a bed on two feet, the headstock with its chuck, a shaft between centres, the carriage with its wheels, the motor and its belt guard, a tray for the swarf
    lx, ly = 1.2, 1.2; [b.box((lx+k*1.2, ly, .42), (.55, .62, .84), "grey", .04) for k in (-1, 1)]; b.box((lx, ly, .72), (3.3, .8, .06), "steel", .01); b.box((lx, ly-.42, .76), (3.3, .04, .08), "steel", 0); b.box((lx+.15, ly, .96), (3.0, .42, .24), "grey", .03); [b.box((lx+.5, ly+k*.15, 1.095), (2.3, .06, .03), "bare", 0) for k in (-1, 1)]
    b.box((lx-1.2, ly, 1.42), (.72, .62, .68), "pale", .05); b.cyl((lx-.84, ly, 1.5), (lx-.72, ly, 1.5), .15, "steel", n=20); b.cyl((lx-.72, ly, 1.5), (lx-.56, ly, 1.5), .23, "bare", n=28); [b.box((lx-.545, ly+math.cos(a_)*.13, 1.5+math.sin(a_)*.13), (.05, .07, .11), "steel", 0, Matrix.Rotation(a_-math.pi/2, 3, "X").to_quaternion()) for a_ in (0, math.tau/3, 2*math.tau/3)]
    b.cyl((lx-.56, ly, 1.5), (lx+.85, ly, 1.5), .065, "bare", n=16); b.cyl((lx+.2, ly, 1.5), (lx+.85, ly, 1.5), .05, "bare", n=16); b.box((lx+1.2, ly, 1.36), (.36, .34, .56), "pale", .04); b.cyl((lx+.85, ly, 1.5), (lx+1.05, ly, 1.5), .045, "steel", r2=.01, n=10); b.cyl((lx+1.38, ly, 1.5), (lx+1.50, ly, 1.5), .035, "steel", n=8); b.cyl((lx+1.50, ly, 1.5), (lx+1.53, ly, 1.5), .12, "steel", n=18); b.cyl((lx+1.53, ly-.09, 1.5), (lx+1.60, ly-.09, 1.5), .014, "dark", n=6)
    b.box((lx+.25, ly, 1.14), (.46, .66, .08), "grey", .01); b.box((lx+.25, ly-.05, 1.21), (.26, .5, .07), "steel", .01); b.box((lx+.25, ly-.12, 1.30), (.13, .13, .12), "steel", .01); b.box((lx+.21, ly-.04, 1.33), (.03, .16, .03), "bare", 0); b.box((lx+.25, ly-.36, .98), (.44, .06, .34), "grey", .02)
    [b.cyl((lx+.25+k*.12, ly-.39, 1.0+.06*k), (lx+.25+k*.12, ly-.42, 1.0+.06*k), .085, "steel", n=16) or b.cyl((lx+.25+k*.12+.06, ly-.42, 1.0+.06*k), (lx+.25+k*.12+.06, ly-.47, 1.0+.06*k), .012, "dark", n=6) for k in (-1, 1)]; b.cyl((lx+.25, ly-.45, 1.26), (lx+.25, ly-.52, 1.26), .05, "steel", n=12); b.cyl((lx-.8, ly-.30, .90), (lx+1.6, ly-.30, .90), .018, "bare", n=8); b.cyl((lx-.8, ly-.30, .98), (lx+1.6, ly-.30, .98), .012, "bare", n=6)
    b.cyl((lx-1.5, ly+.1, .5), (lx-.95, ly+.1, .5), .19, "orange", n=20); [b.cyl((lx-1.45+i*.07, ly+.1, .5), (lx-1.43+i*.07, ly+.1, .5), .205, "orange", n=20) for i in range(6)]; b.box((lx-1.62, ly+.05, 1.0), (.10, .5, 1.3), "yellow", .03); b.box((lx-1.2, ly-.325, 1.5), (.30, .03, .22), "dark", .01); [b.cyl((lx-1.28+i*.08, ly-.34, 1.5), (lx-1.28+i*.08, ly-.36, 1.5), .022, ("red", "bare", "bare")[i], n=10) for i in range(3)]
    b.pipe([(lx-.9, ly+.28, 1.76), (lx-.9, ly+.28, 2.15), (lx-.5, ly+.1, 2.2), (lx-.3, ly, 2.05)], .016, "dark", False); b.cyl((lx-.3, ly, 2.08), (lx-.26, ly-.02, 1.96), .05, "steel", r2=.09, n=12); b.cyl((lx-.262, ly-.019, 1.966), (lx-.26, ly-.02, 1.96), .075, "lamp", n=12)
    [b.box((lx+N.uniform(-.9, 1.3), ly-.3+N.uniform(-.06, .06), .755), (N.uniform(.03, .08), N.uniform(.02, .05), .012), "bare", 0, Matrix.Rotation(N.uniform(0, 3), 3, "Z").to_quaternion()) for i in range(26)]  # swarf
    for i in range(9): X = -1.4+i*.36; b.box((X, 2.95, 2.55+.05*(i % 3)), (.06, .05, .5+.12*(i % 4)), "steel" if i % 2 else "orange", 0)
    b.box((0, -6.6, -.12), (11.5, 4.0, .2), "deck", .02); hrail(b, [(-5.7, -8.4, -.02), (-5.7, -4.7, -.02)]); hrail(b, [(5.7, -8.4, -.02), (5.7, -4.7, -.02)]); boxes(b, -5.0, -6.6, -.02, 11); drum_(b, 5.0, -5.5, -.02); drum_(b, 5.0, -6.2, -.02, "pale"); bottles(b, .0-2.4, -5.2, -.02, 3)
    reel(b, (-.9, -6.1, .58), .46, .5); b.pipe([(-.9, -6.1, .12), (-.4, -5.6, .0), (.3, -5.3, .0), (.6, -4.4, .0), (.9, -2.5, .0), (1.0, .7, .0)], .022, "dark", False)  # what is on the floor: the reel a lead was pulled from, and the lead going in to the lathe
    b.box((2.1, -6.5, .16), (.8, .42, .34), "orange", .02); b.box((2.1, -6.26, .52), (.8, .05, .40), "orange", .01, Matrix.Rotation(-.35, 3, "X").to_quaternion()); [b.box((2.1, -6.5, .34+k*.0), (.74, .36, .02), "grey", 0) for k in (0,)]; [b.box((1.85+i*.12, -6.5+.05*(i % 2), .365), (.035, .26-.03*(i % 3), .02), "bare", 0) for i in range(5)]; b.cyl((1.75, -6.73, .22), (2.45, -6.73, .22), .012, "bare", n=6)  # a chest somebody left open
    b.box((-7.6, 0, 1.3), (2.4, 4, 2.4), "pale", .08); b.cyl((-7.6, 0, 2.5), (-7.6, 0, 3.7), .5, "steel", n=18); b.box((-6.35, 0, 2.6), (1.0, .8, .6), "lag", .06); [b.box((-8.84, -1.4+i*.55, 1.3), (.06, .4, 1.7), "grey", 0) for i in range(6)]
def irib(b, pts, y, d_, m):  # one frame of a hull: a web and two flanges, bent round the points
    for p, q in zip(pts, pts[1:]):
        p, q = V(p), V(q); c = (p+q)/2; L = (q-p).length*1.03; t = (q-p).normalized(); n = t.cross(V((1, 0, 0))).normalized(); r = Matrix((V((1, 0, 0)), t, n)).transposed().to_quaternion(); b.box(c, (.07, L, d_), m, 0, r); [b.box(c+n*k*d_/2, (.34, L, .06), m, 0, r) for k in (-1, 1)]
@model
def WkKeel(b):  # the first keel: 118 m of box beam in the cradles, ribs going up from the stern, the first strakes on, staging along one side
    Z = .78; N = random.Random(3); b.box((0, 0, 2.6+Z), (118, 1.1, 1.9), "steel", .04); [b.box((0, 0, 2.6+Z+k*1.02), (118, 3.0, .14), "steel", .02) for k in (-1, 1)]
    for i in range(60): x = -58+i*2; [b.box((x, k*1.0, 2.6+Z), (.08, .9, 1.9), "steel", 0) for k in (-1, 1)]; i % 3 == 0 and b.box((x+1, 0, 3.7+Z), (.10, 2.9, .10), "bare", 0)
    for i in range(5): b.box((-46+i*24, 0, 2.6+Z), (.5, 1.2, 2.24), "orange", 0)  # where two lengths are joined, the primer still showing
    A = lambda x, h: [(x, math.sin(a)*8.4, 11.2+Z-math.cos(a)*7.4) for a in [k/14*2.35*h for k in range(15)]]
    for i in range(14):
        x = -56+i*4.5; h = 1 if i < 8 else (14-i)/7; pts = A(x, h); [irib(b, [(p[0], p[1]*k, p[2]) for p in pts], 0, .62, "steel" if i < 10 else "orange") for k in (-1, 1)]
        if i < 8 and i % 2 == 0: b.box((x, 0, 5.1+Z), (.10, 6.8, .5), "steel", 0); b.cyl((x, -6.9, 6.9+Z), (x, 6.9, 6.9+Z), .07, "yellow", n=6)
    for k in (-1, 1): [b.box((-39.5, k*math.sin(a)*8.45, 11.2+Z-math.cos(a)*7.45), (34, .12, .34), "steel", 0, Matrix.Rotation(k*a, 3, "X").to_quaternion()) for a in (.75, 1.2, 1.65, 2.05)]
    for i in range(6):  # strakes: rolled plate, each with its number in chalk
        for j in range(4 if i < 4 else 2):
            for k in (-1, 1):
                if (i == 5 or (i, j) in ((3, 3), (1, 3))) and k > 0: continue
                a0, a1 = .28+j*.30, .28+(j+1)*.30-.012; x0, x1 = -56+i*4.5, -56+(i+1)*4.5-.03; mm = "bare" if (i*3+j) % 4 == 0 else "steel" if (i+j) % 3 else "orange"; kk = b.slot(mm); P = lambda x, a, o: (x, k*math.sin(a)*(8.74+o), 11.2+Z-math.cos(a)*(7.74+o)); g_ = [[[b.bm.verts.new(P(x, a0+(a1-a0)*t/3, o)) for t in range(4)] for x in (x0, x1)] for o in (0, .05)]
                for t in range(3): [setattr(b.bm.faces.new((q[0][t], q[1][t], q[1][t+1], q[0][t+1])), "material_index", kk) for q in g_]
                for e in range(2): [setattr(b.bm.faces.new((g_[0][e][t], g_[0][e][t+1], g_[1][e][t+1], g_[1][e][t])), "material_index", kk) for t in range(3)]
                for t in (0, 3): b.bm.faces.new((g_[0][0][t], g_[0][1][t], g_[1][1][t], g_[1][0][t])).material_index = kk
    for lv, z in enumerate((3.2, 6.4, 9.6)):  # staging on the near side: tubes, boards, ladders
        X1 = -14-lv*9; n = int((X1+58)/3); b.box(((X1-58)/2, 10.0, z), (X1+58, 1.1, .06), "yellow", 0); hrail(b, [(-58, 10.5, z), (X1, 10.5, z)]); [b.cyl((-58+i*(X1+58)/n, y, 0 if not lv else z-3.2), (-58+i*(X1+58)/n, y, z+.1), .045, "steel", n=5) for i in range(n+1) for y in (9.5, 10.5)]; [b.cyl((-58+i*(X1+58)/n, 10.5, z-3.1), (-58+(i+1)*(X1+58)/n, 10.5, z), .03, "steel", n=4) for i in range(0, n, 2)]; lad(b, (X1-1.5-lv, 10.72, z-3.2), (X1-1.5-lv, 10.72, z+.9), (0, 1, 0), .45)
        N2 = random.Random(lv); [b.box((-56+N2.uniform(0, X1+54), 9.9, z+.25), (.7, .45, .42), N2.choice(("orange", "grey", "pale")), .03) for _ in range(4)]
    for i in range(3): x, k = -38+i*17, -1 if i == 1 else 1; b.box((x+1.6, k*8.4, .45), (.9, .6, .9), "orange", .04); b.box((x+1.6, k*8.1, .7), (.5, .03, .3), "glass", 0); rope_(b, [(x+1.4, k*8.4, .85), (x+.8, k*8.2, .3), (x+.4, k*8.6, .9), (x, k*8.8, 1.3)], .03, "dark"); bottles(b, x+2.8, k*8.2, 0, 3)
    for i in range(5): b.box((-50+i*11, 0, 3.86+Z), (.16, 2.7, .01), "white", 0)
    b.text("1", (56.8, 0, 3.86+Z), 1.6, (0, 1, 0), (-1, 0, 0), "white"); [head(b, (x, 9.4, 12.2), (0, -1, -.6), 1.2, 3) or b.cyl((x, 9.9, 9.6), (x, 9.6, 12.2), .05, "yellow", n=5) for x in (-52, -40)]
@model
def WkMast(b):  # the antenna's mast on its turning base, 62 m: a drive ring with its motors, a lift in the lattice, landings, guys to anchors in the rock, a hut at the foot
    b.cyl((0, 0, -6), (0, 0, .7), 6.4, "block", n=48); b.cyl((0, 0, .7), (0, 0, .95), 6.1, "steel", n=48); b.cyl((0, 0, .95), (0, 0, 2.2), 3.9, "grey", n=48); b.cyl((0, 0, 2.2), (0, 0, 2.6), 4.4, "steel", n=48)
    for i in range(36): a = i/36*math.tau; b.box((math.cos(a)*4.5, math.sin(a)*4.5, 2.4), (.16, .30, .34), "steel", 0, Matrix.Rotation(a, 3, "Z").to_quaternion()); i % 2 or b.cyl((math.cos(a)*5.75, math.sin(a)*5.75, .9), (math.cos(a)*5.75, math.sin(a)*5.75, 1.2), .11, "grey", n=6)
    for a in (.5, 2.6, 4.7): c = V((math.cos(a), math.sin(a), 0)); b.cyl(c*5.0+V((0, 0, .95)), c*5.0+V((0, 0, 2.7)), .38, "orange", n=18); b.box(c*5.0+V((0, 0, 3.0)), (.6, .6, .55), "grey", .04); b.pipe([c*5.0+V((0, 0, 3.0)), c*5.8+V((0, 0, 2.8)), c*6.0+V((0, 0, 1.0)), c*6.6+V((0, 0, .2))], .06, "dark", False)
    truss(b, (0, 0, 2.6), (0, 0, 62), 2.9, 26, "pale", .20); lad(b, (-1.62, 0, 2.6), (-1.62, 0, 61.6), (-1, 0, 0), .5, True)
    for y in (-.5, .5): b.box((.9, y, 32), (.08, .08, 59), "steel", 0)  # the lift's rails, and the lift
    b.box((.35, 0, 20.2), (1.1, 1.2, 2.2), "yellow", .04); window(b, (.35, -.62, 20.5), .7, .8, (0, -1, 0), "lamp", 1); b.cyl((.35, 0, 21.3), (.35, 0, 61.8), .03, "dark", n=5)
    for x, r, m in ((-.7, .09, "lag"), (-.35, .06, "dark"), (0, .06, "dark"), (.35, .09, "steel")): b.cyl((x, 1.66, 2.8), (x, 1.66, 61), r, m, n=8)
    [b.box((-.15, 1.62, 5+i*3.2), (1.5, .10, .12), "steel", 0) for i in range(18)]
    for z in (22.9, 43.4): b.box((0, 0, z), (4.6, 4.6, .10), "deck", .01); hrail(b, [(2.3, 2.3, z), (-2.3, 2.3, z), (-2.3, -2.3, z), (2.3, -2.3, z), (2.3, 2.3, z)], gap=1.6); [b.cyl((i*2.1, j*2.1, z), (i*1.45, j*1.45, z-1.8), .06, "steel", n=6) for i in (-1, 1) for j in (-1, 1)]; head(b, (2.4, 0, z+.5), (.6, 0, -1), 1.4, 3); head(b, (-2.4, 0, z+.5), (-.6, 0, -1), 1.4, 3); boxes(b, -1.6, 1.7, z+.05, int(z))
    for a in (0.35, 2.444, 4.539):
        c = V((math.cos(a), math.sin(a), 0)); p, q = c*1.7+V((0, 0, 43)), c*5.7+V((0, 0, 1.6)); rope_(b, [p, q], .055, "steel", 6); b.cyl(q, q+(p-q).normalized()*1.5, .13, "orange", n=10); b.box(c*5.75+V((0, 0, 1.2)), (.7, .4, .7), "steel", .03, Matrix.Rotation(a, 3, "Z").to_quaternion())
    n0 = len(b.bm.verts); b.box((0, 0, 1.55), (4.4, 2.6, 2.7), "pale", .06); [b.box((-1.9+i*.62, k*1.33, 1.55), (.06, .06, 2.6), "grey", 0) for i in range(7) for k in (-1, 1)]; window(b, (-1.0, 1.31, 1.8), 1.3, .9, (0, 1, 0), "lamp", 2); b.box((1.1, 1.33, 1.3), (1.0, .06, 2.1), "orange", .02); b.box((1.1, 1.37, 1.75), (.4, .04, .4), "glass", 0); head(b, (1.1, 1.55, 2.75), (0, .5, -1), .7, 2); b.box((0, 0, 2.96), (4.8, 3.0, .12), "grey", .02); b.box((-1.2, 0, 3.35), (1.3, 1.1, .7), "steel", .04); b.cyl((1.4, -.4, 3.0), (1.4, -.4, 6.2), .04, "steel", n=5); b.box((0, 1.9, .1), (4.4, 1.1, .1), "deck", .01); [b.cyl((x, y, .2), (x, y, -8), .16, "steel", n=10) for x in (-1.9, 1.9) for y in (-1.0, 1.0)]
    b.bm.verts.ensure_lookup_table(); move(b, b.bm.verts[n0:], Matrix.Rotation(.44, 4, "Z") @ Matrix.Translation((9.4, 0, .9)))
    for a, h in ((1.3, 7.), (3.6, 7.)): mastlamp(b, math.cos(a)*5.6, math.sin(a)*5.6, .9, h, (0, 0))
    b.box((0, 0, 62.4), (4, 4, .8), "grey", .08); hrail(b, [(2, 2, 62.8), (-2, 2, 62.8), (-2, -2, 62.8), (2, -2, 62.8), (2, 2, 62.8)], gap=1.3); b.cyl((0, 0, 62.8), (0, 0, 65), .16, "steel", n=8); b.cyl((0, 0, 65), (0, 0, 65.7), .4, "white", n=12)
@model
def WkHorn(b):  # hangs under the top of the mast and points at its own feet: a corrugated throat, a lagged receiver, waveguides down the mast, a landing beside it
    M = Matrix.Translation((2.9, 0, 0)); prof = []
    for i in range(13): z = 58.2-i*.45; r = 1.1+(i/12)**1.25*1.9; prof += [(z, r), (z-.22, r+.02), (z-.22, r+.13), (z-.32, r+.13)]
    move(b, shell(b, prof, "dish", "steel", n=40), M); move(b, shell(b, [(52.9, 3.28), (52.4, 3.28)], "steel", t=.35, n=40), M); b.cyl((2.9, 0, 61.6), (2.9, 0, 58.2), 1.35, "lag", n=36); [b.cyl((2.9, 0, z), (2.9, 0, z+.12), 1.46, "steel", n=36) for z in (58.2, 59.3, 60.4, 61.5)]; b.cyl((2.9, 0, 61.6), (2.9, 0, 62.2), 1.0, "orange", n=28)
    [b.cyl((2.9+math.cos(a)*1.42, math.sin(a)*1.42, 58.3), (2.9+math.cos(a)*3.1, math.sin(a)*3.1, 52.8), .06, "steel", n=6) for a in [(i+.5)/8*math.tau for i in range(8)]]
    for k in (-1, 1): b.pipe([(2.9, k*1.35, 60.0), (1.9, k*1.9, 60.8), (1.75, k*1.3, 58), (1.75, k*1.3, 4)], .13, "lag" if k > 0 else "steel", False); [b.box((1.65, k*1.3, 6+i*4), (.30, .40, .10), "steel", 0) for i in range(13)]; b.box((4.45, k*.6, 59.7), (.5, .7, 1.1), "grey", .04); b.cyl((4.5, k*.6, 59.1), (4.1, k*.9, 58.4), .04, "dark", n=5)
    b.box((2.9, -2.6, 58.1), (3.6, 1.9, .08), "deck", .01); hrail(b, [(1.1, -1.7, 58.14), (1.1, -3.5, 58.14), (4.7, -3.5, 58.14), (4.7, -1.7, 58.14)], gap=1.2); [b.cyl((x, -3.4, 58.0), (1.5, -1.45, 56.2), .06, "steel", n=6) for x in (1.3, 4.5)]; [b.cyl((1.4, k*1.4, z), (2.0, k*.9, z), .12, "grey", n=8) for k in (-1, 1) for z in (58.8, 61.0)]; head(b, (4.8, -2.6, 59.6), (-1, .6, -.3), .9, 2); b.box((1.6, -3.0, 58.6), (.6, .6, .9), "orange", .03)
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
                u_ = -h+.75+i*1.5; bx(f, u_, z, -.01, 1.36, t, .08, "pale"); bx(f, u_, z, .035, 1.02, t-.36, .03, "pale", .010)  # a pressed panel, its middle proud
                for x in (-.60, .60): [bolt(f, u_+x, z+w*(t/2-.10), .03, .030) for w in (-1, 0, 1)]
                [bolt(f, u_, z+w*(t/2-.10), .03, .030) for w in (-1, 1)]
    def louvre(f, u_, z, w, h): bx(f, u_, z, .02, w, h, .08, "grey", .02); bx(f, u_, z, .065, w-.16, h-.16, .02, "dark"); [b.box(at(f, u_, z-h/2+.17+i*.13, .10), (w-.18, .11, .02) if f[0] == "y" else (.11, w-.18, .02), "grey", 0, Matrix.Rotation((.6 if f == "y-" else -.6), 3, "X").to_quaternion() if f[0] == "y" else Matrix.Rotation((.6 if f == "x+" else -.6), 3, "Y").to_quaternion()) for i in range(int((h-.24)/.13))]; [bolt(f, u_+i*(w/2-.05), z+j*(h/2-.05), .06, .026) for i in (-1, 1) for j in (-1, 1)]
    def dial(f, u_, z, r, a=.6, o=.09): rod(f, u_, z, u_, z, o, o+.07, r*1.12, "bare", 22); rod(f, u_, z, u_, z, o+.07, o+.074, r*.96, "white", 22); q = V((math.sin(a), math.cos(a))); rod(f, u_-q.x*r*.2, z-q.y*r*.2, u_+q.x*r*.8, z+q.y*r*.8, o+.082, o+.082, r*.06, "dark", 4); [rod(f, u_+math.sin(t)*r*.72, z+math.cos(t)*r*.72, u_+math.sin(t)*r*.9, z+math.cos(t)*r*.9, o+.078, o+.078, r*.035, "dark", 4) for t in [-2.2+i*.55 for i in range(9)]]
    def door(f, u_, name):  # a leaf in its frame, two hinges, a lever, a small window, a lamp over it and a landing with a rail
        bx(f, u_, 1.62, .03, 1.38, 3.06, .12, "dark"); [bx(f, u_+k*.66, 1.62, .08, .12, 3.06, .16, "steel", .015) for k in (-1, 1)]; bx(f, u_, 3.10, .08, 1.44, .12, .16, "steel", .015); bx(f, u_, 1.45, .10, 1.14, 2.62, .08, "orange", .03); bx(f, u_, .84, .15, .82, .92, .02, "orange", .008); bx(f, u_, 2.20, .15, .44, .50, .03, "steel", .01); bx(f, u_, 2.20, .17, .32, .38, .02, "glass"); bx(f, u_, 2.94, .10, .9, .16, .10, "dark", .01)
        [bx(f, u_-.56, z, .16, .10, .30, .07, "bare", .01) for z in (.6, 2.3)]; rod(f, u_+.40, 1.18, u_+.40, 1.18, .12, .22, .05, "steel", 10); rod(f, u_+.42, 1.18, u_+.16, 1.24, .22, .22, .024, "yellow", 8); bx(f, u_, 3.36, .30, 1.3, .05, .58, "grey", .01); bx(f, u_, 3.29, .30, .62, .06, .16, "lamp")
        bx(f, u_, .02, .74, 1.6, .06, 1.32, "deck", .01); [bx(f, u_+k*.80, -.05, .74, .08, .18, 1.34, "steel", .01) for k in (-1, 1)]; bx(f, u_, -.05, 1.40, 1.68, .18, .08, "yellow", .01); [rod(f, u_+k*.80, -.1, u_+k*.80, -1.1, 1.36, .02, .045, "steel", 8) for k in (-1, 1)]
        for k in (-1, 1): [rod(f, u_+k*.80, 0, u_+k*.80, 1.1, o, o, .026, "yellow", 8) for o in (.22, 1.36)]; [rod(f, u_+k*.80, z, u_+k*.80, z, .22, 1.36, .024, "yellow", 8) for z in (.55, 1.1)]
        b.text(name, at(f, u_, .84, .163), .30, P[f][0], (0, 0, 1), "pale")
    door("y-", 3.75, "1"); door("y+", 2.25, "2")
    # the lit slot, two windows with bars
    for u_ in (-.75, .75): bx("y-", u_, 2.40, .02, 1.38, 1.50, .08, "grey", .02); bx("y-", u_, 2.75, .07, 1.20, .56, .03, "pane"); [bx("y-", u_, 2.75+k*.32, .10, 1.32, .08, .12, "steel", .01) for k in (-1, 1)]; [bx("y-", u_+k*.62, 2.75, .10, .08, .70, .12, "steel", .01) for k in (-1, 1)]; [bx("y-", u_+k*.2, 2.75, .11, .035, .60, .04, "steel") for k in (-1, 1)]; bx("y-", u_, 3.13, .24, 1.36, .04, .40, "dark"); [bolt("y-", u_+k*.5, 1.95, .06) for k in (-1, 0, 1)]
    louvre("y-", -3.75, 3.92, 1.30, 1.28); louvre("y+", -2.25, 3.92, 1.30, 1.28); louvre("y+", .75, 3.92, 1.30, 1.28); louvre("x+", -.75, 3.92, 1.30, 1.28)
    # the gauge board on the back, with the lines that feed it
    bx("y+", -.75, 2.40, .05, 1.34, 1.46, .12, "grey", .03); bx("y+", -.75, 3.18, .22, 1.40, .04, .34, "dark"); [dial("y+", -.75+x, 2.76, .17, a, .11) for x, a in ((-.42, -.9), (0, .3), (.42, 1.2))]; [dial("y+", -.75+x, 2.34, .10, a, .11) for x, a in ((-.44, .5), (-.16, -.4))]
    [rod("y+", -.60+i*.16, 2.34, -.60+i*.16, 2.34, .11, .15, .034, m, 12) for i, m in enumerate(("orange", "grey", "red", "grey"))]; bx("y+", -.75, 2.02, .12, 1.1, .16, .02, "pale"); b.text("TANK  1  2  3", at("y+", -.75, 2.02, .132), .10, (-1, 0, 0), (0, 0, 1))
    for i in range(5): u_ = -1.17+i*.21; b.pipe([at("y+", u_, 1.72, .12), at("y+", u_, 1.28-.09*i, .12), at("y+", 3.0, 1.28-.09*i, .12)] if i else [at("y+", u_, 1.72, .12), at("y+", u_, .02, .12)], .020, "bare", False)
    [bx("y+", u_, 1.08, .10, .06, .52, .10, "steel", .005) for u_ in (.05, 1.35)]
    bx("y+", -3.75, 2.52, .10, .92, .52, .03, "pale", .008); b.text("COLD PLANT", at("y+", -3.75, 2.62, .118), .14, (-1, 0, 0), (0, 0, 1)); b.text("NITROGEN  -196 C", at("y+", -3.75, 2.42, .118), .085, (-1, 0, 0), (0, 0, 1)); [bolt("y+", -3.75+i*.41, 2.52+j*.21, .11, .018) for i in (-1, 1) for j in (-1, 1)]; b.text("CP1", at("y+", -3.75, .86, .052), .52, (-1, 0, 0), (0, 0, 1)); b.text("CP1", at("y-", -2.25, .86, .052), .52, (1, 0, 0), (0, 0, 1))
    # switchgear and the cable tray under the roof, which goes on to the tanks
    bx("y+", 3.75, 2.30, .20, 1.0, 1.7, .36, "grey", .03); [bx("y+", 3.75+k*.25, 2.42, .385, .46, 1.30, .02, "grey", .008) for k in (-1, 1)]; [rod("y+", 3.75+k*.06, 2.2, 3.75+k*.06, 2.5, .41, .41, .016, "bare") for k in (-1, 1)]; [bx("y+", 3.75, 1.56+i*.05, .385, .8, .02, .015, "dark") for i in range(3)]; b.text("400 V", at("y+", 3.52, 2.86, .40), .11, (-1, 0, 0), (0, 0, 1)); [rod("y+", 3.45+i*.15, 3.15, 3.45+i*.15, 4.40, .20, .22, .032, m) for i, m in enumerate(("dark", "orange", "dark", "dark"))]
    for z, o in ((4.42, .22),): bx("y+", .0, z, o, 9.0, .025, .34, "steel"); [bx("y+", 0, z+.05, o+k*.17, 9.0, .11, .02, "steel") for k in (-1, 1)]; [b.cyl(at("y+", -4.4, z+.05, o-.12+i*.06), at("y+", 4.4, z+.05, o-.12+i*.06), .026, m, n=6) for i, m in enumerate(("dark", "orange", "dark", "dark", "bare"))]; [bx("y+", -4.5+i*1.5, z-.05, .16, .05, .06, .34, "grey") for i in range(7)]
    for i, m in enumerate(("dark", "orange", "dark")): b.pipe([(-4.35, 3.12+i*.07, 4.47), (-5.0, 3.12+i*.07, 4.47), (-5.0, 3.12+i*.07, .52), (-11.4, 3.02+i*.07, .52)], .028, m, False)
    b.box((-8.2, 3.09, .46), (6.6, .30, .025), "steel", 0); [b.box((-5.5-i*1.35, 3.0, .40), (.06, .40, .08), "grey", 0) for i in range(5)]
    # the roof: a kerb, ribbed sheet, a cooler with two fans, a wrapped receiver, a hatch, a rail
    b.box((0, 0, 4.90), (9.3, 6.3, .22), "grey", .04); [b.box((0, y*3.13, 5.04), (9.36, .12, .16), "steel", .02) for y in (-1, 1)]; [b.box((x*4.63, 0, 5.04), (.12, 6.3, .16), "steel", .02) for x in (-1, 1)]
    for i in range(6): b.box((-3.75+i*1.5, 0, 5.02), (1.44, 6.0, .05), "pale", .012); [b.box((-3.75+i*1.5+k*.36, 0, 5.055), (.10, 5.9, .04), "pale", .01) for k in (-1, 0, 1)]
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
        low = lambda p, c=c: 1.5*max(0, 1.18-(p.z-.6)/.72)-.62+.5*fr((p.x*.6, p.y*.55, c), 1); skin(under, 40, 26, low)
        for _ in range(760):
            p, n = under(N.random(), .5+N.gauss(0, .17)); g = low(p)+.3*fr(p, 2.6)
            if g > .10: tuft(p, n, .05+.15*min(1, g))
        round_((c+.42, 2.72, .36), (c+.42, 2.72, .80), .075, (c+.42, 2.72, .60), .34, 30, .08, 12, 14)
    round_((5.05, 0, 3.6), (6.45, 0, 3.6), .43, (5.75, 0, 3.6), .80, 170, .20, 26, 32); round_((5.75, 0, 3.7), (5.75, 0, 4.45), .25, (5.75, 0, 3.8), .62, 60, .15, 18, 26)
    for p, a, c in (((8, 0, 3.6), (7.0, 0, 3.6), (8.93, 0, 3.23)), ((13, 0, 1.6), (12.07, 0, 1.97), (14.0, 0, 1.6))): round_(a, p, .345, p, .85, 95, .17, 18, 26); round_(p, c, .345, p, .85, 95, .17, 18, 26)
    round_((4.63, 0, 3.6), (5.0, 0, 3.6), .33, (4.63, 0, 3.6), .5, 40, .12, 10, 30); round_((-5.0, 1.2, 3.4), (-4.52, 1.2, 3.4), .22, (-4.55, 1.2, 3.4), .5, 40, .11, 14, 24)
@model
def WkDish(b):  # 84 m across: panels on ribs, hoops and a ring of trusses behind, jacks at every joint. The mast stands through the middle of it
    f = 52.; bowl(b, Matrix.Translation((0, 0, 6)), 5, 42, f, 72, 9, 24, "dish"); n = 24; at = lambda a, r, d=0.: V((math.cos(a)*r, math.sin(a)*r, 6+r*r/(4*f)+d)); N = random.Random(3); T_ = {}; kd = b.slot("dish"); ks = (b.slot("dish"), b.slot("dish2"), b.slot("dish3"))
    for q in b.bm.faces:  # no two panels came from one batch
        if q.material_index == kd and q.normal.z > 0: c = q.calc_center_median(); r = math.hypot(c.x, c.y); key = (int((math.atan2(c.y, c.x) % math.tau)/math.tau*n), 0 if r < 18.9 else 1 if r < 30.2 else 2); q.material_index = T_.setdefault(key, N.choice((ks[0], ks[0], ks[1], ks[2])))
    rope_(b, [(math.cos(i/36*math.tau)*5.2, math.sin(i/36*math.tau)*5.2, 6.2) for i in range(37)], .30, "grey", 8); b.cyl((0, 0, 2.6), (0, 0, 4.6), 4.9, "grey", r2=5.6, n=36); [b.cyl((math.cos(a)*4.6, math.sin(a)*4.6, 3.4), (math.cos(a)*17, math.sin(a)*17, 5.4), .20, "steel", n=8) for a in [i/12*math.tau for i in range(12)]]
    for i in range(n):
        a0 = i/n*math.tau; a1 = (i+1)/n*math.tau; m = (a0+a1)/2; T = lambda a, r: V((math.cos(a), math.sin(a), r/(2*f))).to_track_quat("X", "Z")
        for r in (13, 22, 31, 39):  # four jacks to a panel, under a cap each
            for k in (-1, 1): a = m+k*(a1-a0)*.40; b.cyl(at(a, r, .02), at(a, r, .10), .16, "steel", n=8)
        b.box(at(m, 34.5, .06), (.9, .6, .04), "grey", 0, T(m, 34.5)); p = at(a0, 42.1); b.box(p, (.35, .9, .7), "orange" if i % 6 == 0 else "steel", .03, T(a0, 0)); i % 6 == 0 and b.cyl(p+V((0, 0, .3)), p+V((0, 0, 1.3)), .10, "lamp", n=8)
        i % 3 == 1 and [b.box(at(m, 25+j*1.1, .05), (.5, .10, .03), "orange", 0, T(m, 25)) for j in range(3)]
    for A in (0, math.tau*.625):  # two walks from the hub to the rim
        q_ = Matrix.Rotation(A, 3, "Z"); R_ = (5.6, 14, 22, 30, 38, 41.6); pts = [at(0, r, .34) for r in R_]; w = V((0, 1, 0)); F_ = lambda v: q_ @ V(v)
        for p, q in zip(pts, pts[1:]): b.box(F_((p+q)/2), ((q-p).length, 1.3, .08), "deck", 0, q_.to_quaternion() @ (q-p).to_track_quat("X", "Z"))
        [hrail(b, [F_((p.x, k*.62, p.z)) for p in pts], gap=2.0) for k in (-1, 1)]; [b.cyl(F_((x, k*.5, 6+x*x/(4*f)+.30)), F_((x, k*.5, 6+x*x/(4*f))), .05, "steel", n=6) for x in range(7, 42, 3) for k in (-1, 1)]
    c = at(0, 27, .4); q = V((1, 0, 27/(2*f))).to_track_quat("X", "Z"); b.box(c+V((0, 0, .5)), (2.6, 1.05, .5), "yellow", .05, q); b.box(c+V((.6, 0, 1.0)), (.9, .9, .55), "orange", .03, q); b.box(c+V((-.6, 0, .95)), (.8, .8, .45), "pale", .03, q); head(b, c+V((1.3, 0, 1.1)), (1, 0, .1), .8, 2)  # the panel fitters' cart
def bowl(b, M, r0, r, f, seg=48, rings=7, ribs=16, mat="white", back="grey", seams=True):  # a dish: a skin with two sides, ribs and hoops behind it, seams in front. M puts its foot at the origin, looking up +Z
    n0 = len(b.bm.verts); b.bm.verts.ensure_lookup_table(); k0, k2 = b.slot(mat), b.slot(back); S_ = []; P = lambda a, q, d=0.: (math.cos(a)*q, math.sin(a)*q, q*q/(4*f)+d); t = r*.008+.02
    for d in (0, -t):
        rows = [[b.bm.verts.new(P(i/seg*math.tau, r0+(r-r0)*j/rings, d)) for i in range(seg)] for j in range(rings+1)]; S_.append(rows)
        for p, q in zip(rows, rows[1:]):
            for i in range(seg): v = (p[i], p[(i+1) % seg], q[(i+1) % seg], q[i]); fc = b.bm.faces.new(v if not d else v[::-1]); fc.material_index = k2 if d else k0; fc.smooth = True
    for j in (0, rings):
        for i in range(seg): b.bm.faces.new((S_[0][j][i], S_[0][j][(i+1) % seg], S_[1][j][(i+1) % seg], S_[1][j][i])).material_index = k2
    w = r*.0035+.008; hub = r*.22
    if seams:
        for i in range(ribs):
            pts = [V(P(i/ribs*math.tau, r0+(r-r0)*j/5, w*.4)) for j in range(6)]; [b.box((p+q)/2, ((q-p).length, w*2, w), back, 0, (q-p).to_track_quat("X", "Z")) for p, q in zip(pts, pts[1:])]
        for q in (.45, .72): rope_(b, [V(P(i/seg*math.tau, r*q, w*.3)) for i in range(seg+1)], w*.8, back, 4)
    for i in range(ribs):  # a tapering truss behind each seam
        a = i/ribs*math.tau; J = 5; top = [V(P(a, r0+(r-r0)*j/J, -t)) for j in range(J+1)]; low = [V((math.cos(a)*(r0+(r-r0)*j/J), math.sin(a)*(r0+(r-r0)*j/J), top[j].z-r*.10*(1-j/J)-r*.012)) for j in range(J+1)]
        for j in range(J): b.cyl(low[j], low[j+1], w*1.5, back, n=5); b.cyl(low[j+1], top[j+1], w, back, n=4, cap=False); b.cyl(low[j], top[j+1], w*.8, "steel", n=4, cap=False)
    for q, dz in ((.4, .075), (.7, .042), (.985, .014)): rope_(b, [V(P(i/seg*math.tau, r*q, -t-r*dz)) for i in range(seg+1)], w*1.4, back, 5)
    b.bm.verts.ensure_lookup_table(); move(b, b.bm.verts[n0:], M)
def aimed(p, d, up=(0, 1, 0)): return Matrix.Translation(p) @ V(d).to_track_quat("Z", "Y").to_matrix().to_4x4()
def feed(b, M, r, f, legs=4):  # the horn at the focus on its legs, with a cable down one of them
    n0 = len(b.bm.verts); rim = r*.80; z0 = rim*rim/(4*f)
    for i in range(legs): a = (i+.5)/legs*math.tau; b.cyl((math.cos(a)*rim, math.sin(a)*rim, z0), (math.cos(a)*r*.05, math.sin(a)*r*.05, f*.96), r*.009, "white", n=6)
    b.cyl((0, 0, f*.90), (0, 0, f*1.06), r*.055, "pale", n=16); b.cyl((0, 0, f*.90), (0, 0, f*.80), r*.040, "bare", r2=r*.066, n=16); b.cyl((0, 0, f*1.06), (0, 0, f*1.09), r*.062, "steel", n=16); a = .5/legs*math.tau; b.cyl((math.cos(a)*rim*1.01, math.sin(a)*rim*1.01, z0-r*.012), (0, 0, f*.95), r*.004, "dark", n=4)
    b.bm.verts.ensure_lookup_table(); move(b, b.bm.verts[n0:], M)
def yoke(b, p, d, r):  # what turns and tips a dish: a turntable, a fork, two motors with their cables
    p, d = V(p), V(d).normalized(); q = d.to_track_quat("Z", "Y"); X = q @ V((1, 0, 0)); b.cyl(p, p+d*r*.10, r*.17, "steel", n=24); b.cyl(p+d*r*.10, p+d*r*.16, r*.14, "orange", n=24)
    for k in (-1, 1): b.box(p+X*k*r*.13+d*r*.27, (r*.05, r*.16, r*.26), "grey", .02, q); b.cyl(p+X*k*r*.10+d*r*.34, p+X*k*r*.22+d*r*.34, r*.05, "bare", n=14); b.box(p+X*k*r*.20+d*r*.25, (r*.07, r*.10, r*.13), "orange", .02, q)
    b.cyl(p-X*r*.10+d*r*.34, p+X*r*.10+d*r*.34, r*.06, "steel", n=14); b.cyl(p+d*r*.30, p+d*r*.46, r*.10, "grey", r2=r*.20, n=20)
def sunwing(b, root, along, face, L, w, bays=6):  # a folding array: a mast of three thin tubes, two blankets of cells in frames, tip bars, tensioned lines
    o, a, n = V(root), V(along).normalized(), V(face).normalized(); s = a.cross(n).normalized(); Q = Matrix((a, s, n)).transposed().to_quaternion(); c = [(s*math.cos(t)+n*math.sin(t))*.24 for t in (.5, 2.594, 4.689)]
    for k in c: b.cyl(o+k, o+a*L+k, .045, "steel", n=5)
    m = int(L/.8); [b.cyl(o+c[(i+k) % 3]+a*(i*L/m), o+c[(i+k+1) % 3]+a*((i+1)*L/m), .022, "steel", n=4, cap=False) for i in range(m) for k in range(3)]
    for t in (0, L): b.box(o+a*t, (.35, w*2+1.0, .30), "grey", .03, Q)
    for k in (-1, 1):
        for i in range(bays):
            L_ = (L-.8)/bays; m_ = o+a*(.4+(i+.5)*L_)+s*k*(w/2+.45)+n*(.05*(1 if i % 2 else -1)); b.box(m_, (L_-.10, w, .035), "solar", 0, Q); b.box(m_-n*.045, (L_-.06, w+.06, .03), "pale", 0, Q)
            for j in range(1, 4): b.box(m_+n*.021+s*(j/4-.5)*w, (L_-.12, .022, .008), "bare", 0, Q)
            for j in range(1, int(L_/.9)): b.box(m_+n*.021+a*(j/int(L_/.9)-.5)*L_, (.02, w-.04, .008), "bare", 0, Q)
            b.cyl(m_-a*L_/2-s*w/2, m_-a*L_/2+s*w/2, .05, "steel", n=6)
        [b.cyl(o+a*.2+s*k*(.45+e), o+a*(L-.2)+s*k*(.45+e), .012, "bare", n=4) for e in (-.04, w+.04)]
def radwing(b, root, along, face, L, w, n_=7):  # a radiator: a manifold with valves, tubes with fins, a line out and a line back
    o, a, n = V(root), V(along).normalized(), V(face).normalized(); s = a.cross(n).normalized(); Q = Matrix((a, s, n)).transposed().to_quaternion()
    for i in range(n_): t = ((i+.5)/n_-.5)*w; b.box(o+a*L/2+s*t, (L, w/n_-.05, .05), "radiator", 0, Q); b.cyl(o+s*t-n*.05, o+a*L+s*t-n*.05, .040, "steel", n=6)
    for t, r in ((0, .11), (L, .09)): b.cyl(o+a*t-s*w/2, o+a*t+s*w/2, r, "pale", n=10)
    for t in (.33, .66): b.box(o+a*L*t-n*.10, (.14, w+.1, .12), "grey", .01, Q)
def relay_foot(b, N):  # the relay's foot, which is there before anything else: the crew live in it while they build the rest
    # the crew's module: a drum in quilted white, bands, two rows of ports with somebody home, a lock with a lamp over it
    R_ = 3.3; up = V((0, 0, 1)); b.cyl((0, 0, -26), (0, 0, -17.6), R_, "lag", n=48, cap=False); b.cyl((0, 0, -17.6), (0, 0, -16.2), R_, "pale", r2=1.9, n=48); b.cyl((0, 0, -27.2), (0, 0, -26), 2.1, "pale", r2=R_, n=48); [b.cyl((0, 0, z-.09), (0, 0, z+.09), R_+.05, "steel", n=48) for z in (-26, -23.2, -20.4, -17.6)]; [b.box((math.cos(a)*(R_+.02), math.sin(a)*(R_+.02), -21.8), (.05, .05, 8.2), "grey", 0, Matrix.Rotation(a, 3, "Z").to_quaternion()) for a in [i/12*math.tau for i in range(12)]]
    for z, on in ((-21.8, .7), (-24.6, .45)):
        for i in range(12):
            a = (i+.5)/12*math.tau; n = V((math.cos(a), math.sin(a), 0)); p = n*R_+up*z; b.cyl(p-n*.05, p+n*.16, .46, "steel", n=20); b.cyl(p+n*.02, p+n*.165, .33, "pane" if N.random() < on else "glass", n=18); b.cyl(p+n*.14, p+n*.20, .40, "pale", r2=.36, n=20, cap=False)
    b.cyl((0, 0, -30.4), (0, 0, -27.2), 1.25, "pale", n=28); b.cyl((0, 0, -30.9), (0, 0, -30.4), 1.55, "steel", n=28); b.cyl((0, 0, -31.0), (0, 0, -30.9), 1.05, "dark", n=24); [b.box((math.cos(a)*1.45, math.sin(a)*1.45, -31.0), (.22, .22, .34), "bare", .02) for a in [i/6*math.tau for i in range(6)]]; [b.cyl((math.cos(a)*1.32, math.sin(a)*1.32, -29.6), (math.cos(a)*1.44, math.sin(a)*1.44, -29.6), .12, "lamp", n=12) for a in (.4, 2.5, 4.6)]; [b.cyl((math.cos(a)*1.28, math.sin(a)*1.28, -28.2), (math.cos(a)*1.28, math.sin(a)*1.28, -28.0), .03, "yellow", n=5) for a in (0, 1)]
    b.cyl((0, 0, -16.4), (0, 0, -14.8), 1.92, "grey", n=32); b.box((0, 0, -14.75), (4.3, 4.3, .30), "pale", .04)
    b.cyl((3.1, 0, -19.4), (5.0, 0, -19.4), 1.05, "lag", n=24); b.cyl((5.0, 0, -19.4), (5.35, 0, -19.4), 1.2, "orange", n=24); b.cyl((5.35, 0, -19.4), (5.40, 0, -19.4), .8, "steel", n=24); b.cyl((5.40, 0, -19.1), (5.42, 0, -19.1), .16, "glass", n=14); b.box((5.5, 0, -17.95), (.5, .7, .10), "dark", 0); b.box((5.5, 0, -18.04), (.3, .5, .08), "lamp", 0); b.box((6.3, 0, -20.7), (2.0, 2.2, .08), "deck", 0); hrail(b, [(5.4, -1.1, -20.66), (7.3, -1.1, -20.66), (7.3, 1.1, -20.66)], gap=.9); [b.cyl((4.4, k, -21.6), (6.6, k, -20.75), .05, "steel", n=6) for k in (-.9, .9)]
@model
def WkRelayFoot(b): relay_foot(b, random.Random(9))  # as it stands on the building site, the spine going up from its neck
@model
def WkRelay(b):  # the station that lets the far field hear Ceres. A lattice spine 46 m high: the crew's module and tanks at the foot, wings and radiators at the waist, one large dish on top and two small ones on arms
    N = random.Random(9); W, Z0, Z1 = 1.7, -15, 23; c = [V((i*W, j*W, 0)) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; m = 10; dz = (Z1-Z0)/m; up = V((0, 0, 1))
    for k in c: b.cyl(k+up*Z0, k+up*Z1, .15, "white", n=10)
    for i in range(m+1):
        z = Z0+i*dz
        for k in range(4):
            p, q = c[k]+up*z, c[(k+1) % 4]+up*z; b.cyl(p, q, .085, "white", n=8, cap=False); b.box(p, (.42, .42, .30), "pale", .03); b.cyl(p-V((p.x, p.y, 0)).normalized()*-.18, p+V((p.x, p.y, 0)).normalized()*.34, .05, "bare", n=6)
            if i < m: d = up*dz; (b.cyl(p, q+d, .055, "steel", n=6, cap=False) if (i+k) % 2 else b.cyl(q, p+d, .055, "steel", n=6, cap=False))
    lad(b, (0, -W-.18, Z0), (0, -W-.18, Z1-.4), (0, -1, 0), .5, True)
    for j, (r, m_) in enumerate(((.07, "dark"), (.05, "orange"), (.05, "dark"), (.09, "lag"))): x = 1.05-j*.24; b.cyl((x, W-.1, Z0), (x, W-.1, Z1-1), r, m_, n=7); [b.box((.7, W-.1, Z0+i*dz+.6), (1.1, .22, .10), "steel", 0) for i in range(m)]
    R_ = 3.3; relay_foot(b, N)
    for i in range(4):  # propellant in gold blankets, in a ring round the neck, piped together
        a = i/4*math.tau+math.pi/4; p = V((math.cos(a)*3.3, math.sin(a)*3.3, -13.6)); b.ball(p, 1.45, "foil"); b.cyl(p-up*.07, p+up*.07, 1.50, "steel", n=32); [b.cyl(p+V((math.cos(t)*1.45, math.sin(t)*1.45, 0)), V((math.cos(a)*1.6, math.sin(a)*1.6, -13.6+dz_)), .06, "steel", n=6) for t, dz_ in ((a+2.3, 1.3), (a-2.3, 1.3), (a+2.3, -1.3), (a-2.3, -1.3))]; b.cyl(p-up*1.4, p-up*1.8, .12, "bare", n=10); q = V((math.cos(a+math.pi/2)*3.3, math.sin(a+math.pi/2)*3.3, -13.6)); rope_(b, [p-up*1.8, p*.75+q*.05-up*(1.9+13.6*.2)+up*0, q-up*1.8] if False else [p-up*1.8, (p+q)/2-up*1.9, q-up*1.8], .05, "bare", 7)
        e = V((math.cos(a)*5.2, math.sin(a)*5.2, -16.6)); b.cyl((math.cos(a)*1.9, math.sin(a)*1.9, -16.0), e, .10, "steel", n=8); b.box(e, (.6, .6, .6), "pale", .05); [b.cyl(e+d*.3, e+d*.75, .08, "steel", r2=.20, n=12) for d in (V((math.cos(a), math.sin(a), 0)), up, -up, V((-math.sin(a), math.cos(a), 0)))]
    # the waist: a turning joint, two wings, two radiators, all bolted to it
    z = -4.; b.cyl((0, 0, z-.8), (0, 0, z+.8), 2.75, "pale", n=36); [b.cyl((0, 0, z+k*.8-.10), (0, 0, z+k*.8+.10), 2.95, "steel", n=36) for k in (-1, 1)]; [b.box((math.cos(a)*2.8, math.sin(a)*2.8, z), (.4, .9, 1.0), "orange" if i % 3 == 0 else "grey", .04, Matrix.Rotation(a, 3, "Z").to_quaternion()) for i, a in enumerate([j/9*math.tau+.35 for j in range(9)])]
    fn = V((.30, 0, .95)).normalized()
    for k in (-1, 1): b.cyl((0, k*2.7, z), (0, k*5.0, z), .48, "steel", n=20); b.cyl((0, k*3.6, z), (0, k*4.3, z), .70, "orange", n=20); [b.cyl((e*1.5, k*2.2, z-.6), (0, k*4.8, z), .08, "steel", n=6) for e in (-1, 1)]; sunwing(b, (0, k*5.2, z), (0, k, 0), fn, 19, 3.1, 7); rope_(b, [(.4, k*2.8, z+.5), (.7, k*3.8, z+.9), (.3, k*5.0, z+.3)], .05, "dark")
    for k in (-1, 1): b.cyl((k*2.7, 0, z-.2), (k*4.2, 0, z-.2), .30, "steel", n=14); rope_(b, [(k*1.7, .5, z-2.4), (k*3.4, .8, z-1.4), (k*4.2, .9, z-.2)], .07, "lag", 7); rope_(b, [(k*1.7, -.5, z-2.4), (k*3.4, -.8, z-1.4), (k*4.2, -.9, z-.2)], .07, "lag", 7); radwing(b, (k*4.2, 0, z-.2), (k, 0, 0), (0, .25, 1), 9.5, 3.6)
    # dishes
    d = V((.92, .20, .34)).normalized(); p = V((0, 0, Z1)); b.box(p+up*.3, (4.4, 4.4, .6), "grey", .05); b.cyl(p+up*.6, p+up*2.6, 1.0, "white", r2=.8, n=28); b.cyl(p+up*2.6, p+up*3.1, 1.25, "steel", n=28); b.cyl(p+up*3.1, p+up*3.5, 1.05, "orange", n=28)
    y_ = V((-d.y, d.x, 0)).normalized(); e = p+up*5.2; q = Matrix((V((d.x, d.y, 0)).normalized(), y_, up)).transposed().to_quaternion(); [b.box(e+y_*s*1.35-up*.5, (.9, .32, 3.0), "grey", .05, q) for s in (-1, 1)]; b.box(p+up*3.75, (1.3, 3.0, .5), "grey", .05, q); b.cyl(e-y_*1.8, e+y_*1.8, .30, "bare", n=18); [b.cyl(e+y_*s*1.52, e+y_*s*1.95, .62, "orange", n=22) for s in (-1, 1)]; b.cyl(e-d*1.6, e+d*1.5, .75, "pale", r2=1.5, n=28); b.box(e-d*2.1, (1.2, 1.8, 1.4), "block", .06, d.to_track_quat("X", "Z"))
    bowl(b, aimed(e+d*1.6, d), .9, 8.4, 5.6, 56, 8, 24); feed(b, aimed(e+d*1.6, d), 8.4, 5.6)
    for zz, d2, L, r in ((9.0, V((-.80, .55, .10)), 5.6, 3.0), (15.5, V((-.25, -.95, .20)), 5.0, 2.2)):
        d2.normalize(); f2 = V((d2.x, d2.y, 0)).normalized(); r0 = V((0, 0, zz)); tip = r0+f2*L; truss(b, r0+f2*1.6, tip, .8, 4, "white", .05); [b.cyl(r0+f2*1.7+up*k*2.2, tip-f2*.4+up*k*.3, .05, "steel", n=6) for k in (-1, 1)]; b.box(tip, (.9, .9, .9), "pale", .05); yoke(b, tip+d2*.45, d2, r); bowl(b, aimed(tip+d2*(.45+r*.42), d2), r*.12, r, r*.68, 40, 6, 14); feed(b, aimed(tip+d2*(.45+r*.42), d2), r, r*.68, 3)
    for i, (x, y, h) in enumerate(((2.0, 2.0, 5.2), (-2.0, 2.0, 3.6), (-2.0, -2.0, 7.0))): b.cyl((x, y, Z1+.6), (x, y, Z1+.6+h), .045, "white", r2=.015, n=6); b.cyl((x, y, Z1+.6), (x, y, Z1+1.2), .10, "steel", n=8); [b.cyl((x-.5, y, Z1+1.6+j*.5), (x+.5, y, Z1+1.6+j*.5), .014, "steel", n=4) for j in range(int(h/1.2))]
    b.box((0, 0, Z1-2.6), (5.2, 5.2, .10), "deck", 0); hrail(b, [(-2.6, -2.6, Z1-2.55), (2.6, -2.6, Z1-2.55), (2.6, 2.6, Z1-2.55), (-2.6, 2.6, Z1-2.55), (-2.6, -2.6, Z1-2.55)], gap=1.3); boxes(b, 1.0, 2.0, Z1-2.55, 3); [head(b, (s*2.6, 2.6, Z1-3.0), (s*.4, .3, -1), 1.0, 2) for s in (-1, 1)]; head(b, (2.0, -2.0, -14.4), (.3, -.1, -1), 1.0, 2); head(b, (-2.0, 2.0, -14.4), (-.3, .2, -1), 1.0, 2)
    b.box((0, W+.1, 3.0), (3.0, .14, 2.0), "pale", .02); b.text("RELAY 1", (0, W+.18, 3.35), .62, (-1, 0, 0), (0, 0, 1), "dark"); b.text("CERES", (0, W+.18, 2.55), .40, (-1, 0, 0), (0, 0, 1), "dark"); b.text("RELAY 1", (0, -R_-.06, -19.0), .8, (1, 0, 0), (0, 0, 1), "dark")
    for z in (0., 7., 13.): b.box((-.5, W-.5, z), (1.1, .8, 1.3), "foil" if z else "pale", .04); b.box((.75, .1, z+1.6), (.8, 1.2, 1.0), "grey", .03)
@model
def WkFrame(b):  # a cell of the deck before its plates are on: the same truss as SM_Deck, bearers with clips, now and then a plank
    for k in (-1, 1): b.box((k*2.92, 0, -.25), (.16, 6, .42), "grey", .02); b.box((0, k*2.92, -.25), (6, .16, .42), "grey", .02)
    for k in (-1, 0, 1): b.box((k*1.44, 0, -.22), (.10, 5.7, .20), "steel", 0)
    b.box((0, 0, -.24), (5.7, .12, .22), "steel", 0)
    for i in (-1, 1):
        for j in (-1, 1): b.cyl((i*2.9, j*2.9, -.4), (0, 0, -3), .08, "grey", n=8); b.box((i*2.72, j*2.72, -.08), (.34, .34, .05), "bare", 0); [b.box((i*1.44+u*.16, j*1.9, -.10), (.14, .10, .06), "orange", 0) for u in (-1, 1)]
    b.ball((0, 0, -3), .2, "steel"); b.cyl((-3, 0, -3), (3, 0, -3), .1, "grey", n=8); b.cyl((0, -3, -3), (0, 3, -3), .1, "grey", n=8); b.cyl((-2.8, -.35, -.36), (2.8, -.35, -.36), .05, "dark", n=6); b.cyl((-2.8, -.50, -.36), (2.8, -.50, -.36), .04, "orange", n=6)
    # Return each lower chord to the rim, including the exposed ends on single-cell platforms.
    for k in (-1, 1):
        for x, y in ((k*2.91, 0), (0, k*2.91)):
            b.cyl((x, y, -3), (x, y, -.3), .085, "grey", n=8)
            b.box((x, y, -3), (.28, .28, .32), "steel", 0)
@model
def WkLaying(b):  # a cell being plated today: two plates down, one on its edge in a clamp, a crate of clips, a line of planks
    WkFrame(b)
    for i, j in ((-1, -1), (-1, 1)): b.box((i*1.44, j*1.44, -.06), (2.80, 2.80, .12), "deck", .025); [b.cyl((i*1.44+u*1.25, j*1.44+v*1.25, -.01), (i*1.44+u*1.25, j*1.44+v*1.25, .015), .055, "steel", n=8) for u in (-1, 1) for v in (-1, 1)]
    q = Matrix.Rotation(-1.05, 3, "Y").to_quaternion(); b.box((.78, -1.44, 1.10), (2.80, 2.80, .12), "deck", .025, q); [b.box((.98, -1.44+k*.9, .62), (.10, .10, 1.5), "yellow", 0, Matrix.Rotation(.45, 3, "Y").to_quaternion()) for k in (-1, 1)]
    b.box((1.5, 1.5, -.05), (.32, 5.0 if False else 2.7, .06), "yellow", 0); b.box((1.9, 1.5, -.05), (.32, 2.7, .06), "yellow", 0); b.box((-1.9, 1.9, .28), (.9, .6, .5), "orange", .03); b.box((-1.9, 1.9, .54), (.94, .64, .04), "steel", 0); b.cyl((-1.0, 2.3, 0), (-1.0, 2.3, .75), .10, "white", n=12); rope_(b, [(-1.0, 2.2, .1), (-.6, 1.6, .02), (.0, 1.1, .02), (.9, .2, -.05)], .025, "orange", 5); mastlamp(b, -2.5, -2.5, 0, 3.2, (1, 0))
@model
def WkPlateSet(b):  # deck plates on their pallet, strapped, waiting to be laid
    b.box((0, 0, .10), (3.2, 3.2, .20), "steel", .02); [b.box((R.uniform(-.03, .03), R.uniform(-.03, .03), .27+i*.145), (2.8, 2.8, .12), "deck" if i % 4 else "grey", .02) for i in range(9)]
    for k in (-.8, .8): b.box((k, 0, .85), (.09, 2.88, 1.26), "orange", 0)
@model
def WkTrolley(b):  # a low wagon that runs up and down the lane, its driver standing at the back. +X is ahead
    b.box((0, 0, .52), (3.6, 1.9, .22), "yellow", .04); b.box((0, 0, .66), (3.3, 1.7, .05), "dark", 0); b.box((-1.95, 0, .62), (.5, 1.9, .42), "grey", .04)
    for x in (-1.2, 1.2):
        for k in (-1, 1): b.cyl((x, k*.72, .34), (x, k*1.0, .34), .34, "dark", n=20); b.cyl((x, k*.98, .34), (x, k*1.02, .34), .18, "steel", n=16); b.box((x, k*.86, .74), (.9, .34, .04), "grey", 0)
    b.box((-1.55, 0, 1.05), (.12, .7, .9), "grey", .03); b.box((-1.50, 0, 1.52), (.30, .8, .10), "dark", .02); hrail(b, [(-2.1, -.9, .8), (-2.1, .9, .8)], .85, .9); b.cyl((-2.1, .85, 1.6), (-2.1, .85, 2.5), .02, "steel", n=5); b.cyl((-2.1, .85, 2.5), (-2.1, .85, 2.62), .06, "lamp", n=10); [b.box((1.83, k*.7, .56), (.04, .22, .12), "lamp", 0) for k in (-1, 1)]
    N = random.Random(4)
    for x in (-.8, .25, 1.25):
        for y in (-.42, .42): h = N.choice((.6, .72, .5)); b.box((x+N.uniform(-.04, .04), y, .70+h/2), (.92, .78, h), N.choice(("pale", "orange", "grey", "steel")), .03)
    for x in (-.55, .85): b.box((x, 0, 1.44), (.06, 1.75, .03), "yellow", 0); [b.box((x, k*.88, 1.05), (.06, .03, .8), "yellow", 0) for k in (-1, 1)]
@model
def WkCraneBase(b):  # the yard's tower crane, up to its slewing ring: 27 m of lattice off the edge of the deck, on its own foot
    b.box((0, 0, -.9), (7.4, 7.4, 1.5), "deck", .10); b.box((0, 0, -.1), (4.6, 4.6, .20), "steel", .02); truss(b, (0, 5.6, -1.2), (0, 2.5, -1.2), 2.4, 2, "grey", .12); [b.cyl((i*2.9, j*2.9, -.2), (i*2.9, j*2.9, .35), .16, "bare", n=10) for i in (-1, 1) for j in (-1, 1)]
    c = [V((i*1.15, j*1.15, 0)) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; up = V((0, 0, 1)); n = 14; h = 26/n
    for p in c: b.box(p+up*13, (.22, .22, 26), "yellow", .02)
    for i in range(n+1):
        for k in range(4):
            p, q = c[k]+up*i*h, c[(k+1) % 4]+up*i*h; b.cyl(p, q, .06, "yellow", n=6, cap=False)
            if i < n: b.cyl(p if (i+k) % 2 else q, (q if (i+k) % 2 else p)+up*h, .05, "yellow", n=6, cap=False)
        if i % 5 == 4: b.box((0, 0, i*h), (2.2, 2.2, .06), "deck", 0); [b.box(p+up*i*h, (.34, .34, .5), "steel", .02) for p in c]
    lad(b, (.55, 0, .2), (.55, 0, 25.6), (-1, 0, 0), .45, True); b.cyl((-1.0, -.9, 0), (-1.0, -.9, 26), .05, "dark", n=6); b.cyl((0, 0, 26), (0, 0, 26.5), 1.7, "grey", n=32); b.cyl((0, 0, 26.5), (0, 0, 26.9), 1.55, "bare", n=36); b.box((2.0, 0, 1.4), (.9, 1.6, 2.0), "grey", .04); b.box((2.47, 0, 1.5), (.03, 1.3, 1.6), "orange", .01); b.text("3", (0, -1.29, 13.9), 1.5, (1, 0, 0), (0, 0, 1), "white") if False else None
@model
def WkCraneJib(b):  # what turns on it: a cab, a 44 m jib with a tie, a counter-jib with cast weights. The trolley and the hook are WkCraneHook. Origin on the slewing ring, jib along +X
    b.cyl((0, 0, 0), (0, 0, .5), 1.5, "orange", n=32); b.frame if False else None; up = V((0, 0, 1))
    for i in (-1, 1):
        for j in (-1, 1): b.cyl((i*1.0, j*1.0, .5), (0, j*.35, 8.2), .11, "yellow", n=8)
    for z in (2.6, 4.6, 6.4): k = 1.0*(1-(z-.5)/7.7)+.12; rope_(b, [(k, .8, z), (-k, .8, z), (-k, -.8, z), (k, -.8, z), (k, .8, z)], .06, "yellow", 5)
    b.box((0, 0, 8.3), (.7, 1.0, .5), "grey", .03); b.cyl((0, 0, 8.5), (0, 0, 10.0), .04, "steel", n=5); b.cyl((0, 0, 10.0), (0, 0, 10.16), .09, "lamp", n=10)
    L = 44; m = 22; d = L/m  # three-chord jib: two below for the trolley to run on, one above
    for k in (-1, 1): b.box((L/2+.8, k*.62, 1.6), (L, .14, .16), "yellow", 0)
    b.cyl((.9, 0, 2.9), (L+.4, 0, 2.7), .09, "yellow", n=8)
    for i in range(m+1):
        x = .8+i*d; b.cyl((x, -.62, 1.6), (x, .62, 1.6), .045, "yellow", n=5)
        if i < m: [b.cyl((x, k*.62, 1.6), (x+d/2, 0, 2.88), .045, "yellow", n=5, cap=False) or b.cyl((x+d/2, 0, 2.88), (x+d, k*.62, 1.6), .045, "yellow", n=5, cap=False) for k in (-1, 1)]; b.cyl((x, -.62*(1 if i % 2 else -1), 1.6), (x+d, .62*(1 if i % 2 else -1), 1.6), .03, "yellow", n=4, cap=False)
    for x in (18, 36): b.cyl((0, 0, 8.3), (x, 0, 2.85), .045, "bare", n=6)
    b.cyl((0, 0, 8.3), (-13, 0, 2.3), .05, "bare", n=6); [b.box((-7.4, k*.62, 1.6), (13.4, .16, .24), "yellow", 0) for k in (-1, 1)]; [b.cyl((-1-i*1.8, -.62, 1.6), (-1-i*1.8, .62, 1.6), .05, "yellow", n=5) for i in range(8)]; b.box((-6, 0, 1.76), (9, 1.0, .05), "deck", 0); hrail(b, [(-1.2, .7, 1.75), (-10.6, .7, 1.75)]); hrail(b, [(-1.2, -.7, 1.75), (-10.6, -.7, 1.75)])
    for i in range(4): b.box((-11.4-i*.62, 0, .9), (.56, 1.5, 2.4), "block", .05); b.box((-11.4-i*.62, 0, 2.16), (.4, 1.6, .10), "steel", 0)
    b.box((-8.6, 0, 2.35), (1.8, .9, 1.0), "grey", .05); b.cyl((-7.2, -.45, 2.3), (-7.2, .45, 2.3), .42, "steel", n=20)
    b.box((1.5, 1.5, .55), (1.7, 1.5, 2.0), "pale", .06); b.box((2.37, 1.5, .75), (.04, 1.2, 1.1), "pane", 0); [b.box((2.40, 1.5+k*.3, .75), (.05, .05, 1.15), "grey", 0) for k in (-2, 0, 2)]; b.box((1.6, 2.27, .75), (1.2, .04, 1.0), "pane", 0); b.box((1.6, 2.30, .75), (.05, .05, 1.0), "grey", 0); b.box((1.7, 1.5, 1.62), (2.1, 1.7, .10), "grey", .02)
    [head(b, (x, 0, 1.45), (.15, 0, -1), 1.0, 2) for x in (14, 30)]; b.box((L+.7, 0, 1.9), (.3, 1.5, .9), "orange", .03); b.cyl((L+.6, 0, 2.7), (L+.6, 0, 3.3), .06, "lamp", n=8); b.box((22, -.71, 2.0), (7.0, .03, .55), "white", 0); b.text("YARD 3", (22, -.735, 2.0), .50, (1, 0, 0), (0, 0, 1), "dark"); b.box((22, .71, 2.0), (7.0, .03, .55), "white", 0); b.text("YARD 3", (22, .735, 2.0), .50, (-1, 0, 0), (0, 0, 1), "dark")
@model
def WkCraneHook(b):  # the trolley under the jib, four falls of wire, a block, and a pallet of deck plates in slings
    b.box((0, 0, 0), (1.7, 1.5, .22), "orange", .03); [b.cyl((i*.6, k*.62, .16), (i*.6, k*.72, .16), .15, "steel", n=14) for i in (-1, 1) for k in (-1, 1)]; [b.cyl((i*.22, k*.12, -.1), (i*.12, k*.12, -8), .018, "bare", n=4, cap=False) for i in (-1, 1) for k in (-1, 1)]
    b.box((0, 0, -8.3), (.7, .34, .8), "yellow", .05); [b.cyl((0, k*.20, -8.2), (0, k*.24, -8.2), .27, "steel", n=16) for k in (-1, 1)]; b.cyl((0, 0, -8.7), (0, 0, -9.0), .08, "steel", n=8); rope_(b, [(0, 0, -9.0), (.18, 0, -9.18), (0, 0, -9.40), (-.17, 0, -9.24)], .06, "steel", 7)
    [b.cyl((0, 0, -9.35), (i*1.35, j*1.35, -11.2), .022, "bare", n=4) for i in (-1, 1) for j in (-1, 1)]; [b.box((0, 0, -11.25-i*.145), (2.8, 2.8, .12), "deck" if i % 3 else "grey", .02) for i in range(5)]; [b.box((k*.9, 0, -11.55), (.10, 2.9, .82), "orange", 0) for k in (-1, 1)]
@model
def WkFarm(b):  # the tank farm: three 9 m spheres on legs, stairs round one of them, a pipe bridge with valves back to the deck
    for i in range(3):
        c = V((i*11.5-11.5, 0, 6.6)); m = ("pale", "lag", "pale")[i]; b.ball(c, 4.5, m); [b.cyl(c+V((0, 0, z-.05)), c+V((0, 0, z+.05)), math.sqrt(4.5**2-z*z)+.05, "steel", n=44) for z in (0, 2.4, -2.4)]
        for k in range(8): a = k/8*math.tau; d = V((math.cos(a), math.sin(a), 0)); b.cyl(c+d*4.42, c+d*4.42-V((0, 0, 7.2)), .16, "grey", n=10); e = V((math.cos(a+math.tau/8), math.sin(a+math.tau/8), 0)); b.cyl(c+d*4.42-V((0, 0, 1.5)), c+e*4.42-V((0, 0, 6.8)), .05, "steel", n=5); b.cyl(c+e*4.42-V((0, 0, 1.5)), c+d*4.42-V((0, 0, 6.8)), .05, "steel", n=5)
        rope_(b, [c+V((math.cos(k/24*math.tau)*4.42, math.sin(k/24*math.tau)*4.42, -7.2)) for k in range(25)], .20, "grey", 8); b.cyl(c+V((0, 0, 4.4)), c+V((0, 0, 5.2)), .5, "steel", n=20); b.cyl(c+V((0, 0, 5.2)), c+V((0, 0, 5.3)), .7, "bare", n=20); hrail(b, [c+V((x, y, 4.35)) for x, y in ((1.3, 1.3), (-1.3, 1.3), (-1.3, -1.3), (1.3, -1.3), (1.3, 1.3))], gap=1.3); b.cyl(c-V((0, 0, 4.4)), c-V((0, 0, 6.0)), .28, "lag", n=16); b.cyl(c-V((0, 0, 5.2)), c-V((0, 0, 5.4)), .45, "orange", n=16); b.text(("WATER", "O2", "WATER")[i], c+V((0, 4.56, 0)), 1.0 if i != 1 else 1.5, (-1, 0, 0), (0, 0, 1), "dark")
        st = [c+V((math.cos(t)*4.95, math.sin(t)*4.95, -6.8+11.0*u)) for u, t in [(k/26, -1.2+k/26*3.6) for k in range(27)]] if i == 1 else []
        for p, q in zip(st, st[1:]): o = V(((p+q)/2-c).to_tuple()); o.z = 0; o.normalize(); r = math.sqrt(max(.2, 4.5**2-((p+q)/2-c).z**2)); s_ = V((c.x, c.y, (p+q).z/2))+o*(r+.55); b.box(s_, (.9, .62, .06), "steel", 0, o.to_track_quat("X", "Z")); b.cyl(s_+o*.45, s_+o*.45+V((0, 0, 1.05)), .025, "yellow", n=5); b.cyl(s_-o*.4, V((c.x, c.y, s_.z))+o*(r-.1), .03, "steel", n=5)
    [plate_(b, (i*3-16.5, j*2.6-3.9, -.86), (2.94, 2.54, .14)) for i in range(12) for j in range(4)]; [b.box((0, k*5.25, -1.05), (36.2, .16, .6), "steel", .02) for k in (-1, 1)]; hrail(b, [(-17.9, -5.1, -.8), (17.9, -5.1, -.8)]); [b.box((x, 0, -1.4), (.4, 10.4, .8), "steel", .02) for x in range(-17, 18, 5)]
    for j, (r, m) in enumerate(((.28, "lag"), (.20, "orange"), (.24, "lag"), (.12, "dark"))): y = 5.9+j*.6; b.cyl((-17, y, .8), (17, y, .8), r, m, n=14); [b.cyl((x, y, .8), (x, y, 0), .05, "steel", n=5) for x in range(-16, 17, 8)]; j < 3 and [b.cyl((j*11.5-11.5, 0, 1.0), (j*11.5-11.5, y, .8), .22, "lag", n=12)]; b.cyl((-4+j*2, y-.4, .8), (-4+j*2, y+.4, .8), r*1.7, "steel", n=16) if False else b.cyl((-4+j*2.2-.12, y, .8), (-4+j*2.2+.12, y, .8), r*1.8, "steel", n=16); b.cyl((-4+j*2.2, y, .8), (-4+j*2.2, y, 1.7), .06, "bare", n=6); b.cyl((-4+j*2.2, y, 1.68), (-4+j*2.2, y, 1.74), .32, "orange", n=16)
    [mastlamp(b, x, 5.0, -.75, 7, (x, 0)) for x in (-16.5, 6)]
@model
def WkTower(b):  # the control tower: a 38 m trunk with lit landings, a cab of canted glass with people in it, a turning radar (WkRadar) on the roof
    up = V((0, 0, 1)); b.box((0, 0, -1), (8, 8, 1.6), "deck", .1); b.box((0, 0, 18), (3.4, 3.4, 36), "pale", .06); [b.box((i*1.72, j*1.72, 18), (.34, .34, 36), "grey", .03) for i in (-1, 1) for j in (-1, 1)]; [b.box((0, 0, z), (3.52, 3.52, .16), "steel", 0) for z in range(3, 36, 3)]
    for i in range(11):
        for k in range(3): z = 4.5+i*3; d = V(((1, 0), (0, 1), (-1, 0))[k]).to_3d(); (i+k) % 2 or window(b, d*1.71+up*z, .7, 1.0, d, "lamp" if (i*3+k) % 5 else "glass", 1)
    lad(b, (-.6, -1.85, 0), (-.6, -1.85, 35.5), (0, -1, 0), .5, True); [b.cyl((x, 1.80, 0), (x, 1.80, 36), .07, m, n=6) for x, m in ((-.6, "dark"), (-.35, "orange"), (.9, "lag"))]
    rings = [(35.6, 1.9), (37.2, 3.9), (37.7, 4.1)]; n = 12
    def pr(z, r): return [V((math.cos((i+.5)/n*math.tau)*r, math.sin((i+.5)/n*math.tau)*r, z)) for i in range(n)]
    def band(z0, r0, z1, r1, m): p, q = pr(z0, r0), pr(z1, r1); [b.bm.faces.new([b.bm.verts.new(v) for v in (p[i], p[(i+1) % n], q[(i+1) % n], q[i])]) for i in range(0)]; k = b.slot(m); P, Q = [b.bm.verts.new(v) for v in p], [b.bm.verts.new(v) for v in q]; [setattr(b.bm.faces.new((P[i], P[(i+1) % n], Q[(i+1) % n], Q[i])), "material_index", k) for i in range(n)]; b.bm.faces.new(P[::-1]).material_index = k; b.bm.faces.new(Q).material_index = k
    band(35.0, 1.9, 37.2, 4.0, "pale"); band(37.2, 4.15, 37.5, 4.15, "grey"); band(37.5, 3.75, 40.0, 4.35, "glass"); band(40.0, 4.75, 40.4, 4.75, "grey"); band(40.4, 4.5, 40.9, 2.4, "pale")
    p, q = pr(37.5, 3.80), pr(40.0, 4.40); [b.cyl(p[i], q[i], .09, "pale", n=6) for i in range(n)]
    for i in range(n): m1, m2 = (p[i]+p[(i+1) % n])/2, (q[i]+q[(i+1) % n])/2; c = m1.lerp(m2, .72); t = (p[(i+1) % n]-p[i]).normalized(); o = V((c.x, c.y, 0)).normalized(); i % 4 != 1 and b.box(c+o*.02, (.03, 1.5, .28), "lamp", 0, o.to_track_quat("X", "Z")); b.box(m1+(m2-m1)*.04+o*.06, (.10, 1.9, .10), "grey", 0, o.to_track_quat("X", "Z"))
    hrail(b, [V((v.x, v.y, 40.4)) for v in pr(0, 4.6)+[pr(0, 4.6)[0]]], gap=1.2); b.cyl((0, 0, 40.9), (0, 0, 42.6), .45, "white", n=18); [b.cyl((x, y, 40.8), (x, y, 40.8+h), .03, "white", n=5) for x, y, h in ((2, 2, 5.5), (-2.2, 1.6, 4.2), (1.4, -2.6, 7))]; b.box((-2, -1.6, 41.2), (1.3, 1.0, .8), "grey", .04); [head(b, V((math.cos(a), math.sin(a), 0))*4.7+up*37.0, V((math.cos(a), math.sin(a), -.9)), 1.0, 2) for a in (.4, 2.0, 3.6, 5.2)]
    b.box((0, 3.6, -.3), (2.6, 4.4, .14), "deck", .01); b.box((0, 1.76, 1.1), (1.0, .10, 2.1), "orange", .02); b.box((0, 2.0, 2.4), (1.3, .5, .05), "dark", 0); b.box((0, 1.95, 2.33), (.7, .2, .06), "lamp", 0); b.text("3", (0, 1.735, 32.0), 2.4, (-1, 0, 0), (0, 0, 1), "dark"); b.text("3", (1.735, 0, 32.0), 2.4, (0, 1, 0), (0, 0, 1), "dark"); b.text("3", (-1.735, 0, 32.0), 2.4, (0, -1, 0), (0, 0, 1), "dark")
@model
def WkRadar(b):  # turns on the tower's roof
    b.cyl((0, 0, 0), (0, 0, .5), .5, "orange", n=18); b.box((0, 0, .7), (.5, .9, .5), "grey", .04); n = 10
    for i in range(n): a0, a1 = (i/n-.5)*1.1, ((i+1)/n-.5)*1.1; p, q = V((math.cos(a0)*3-2.4, math.sin(a0)*5.2, 1.25)), V((math.cos(a1)*3-2.4, math.sin(a1)*5.2, 1.25)); c = (p+q)/2; b.box(c, (.05, (q-p).length+.02, 1.5), "white", 0, (q-p).to_track_quat("Y", "Z")); b.cyl(p-V((0, 0, .7)), p+V((0, 0, .7)), .03, "steel", n=5)
    b.cyl((0, 0, .9), (1.8, 0, .7), .05, "steel", n=6); b.box((1.9, 0, .9), (.4, .9, .3), "pale", .03); [b.cyl((0, 0, .9), (.55, k*1.6, 1.25), .04, "steel", n=5) for k in (-1, 1)]
@model
def WkArray(b):  # power for the far end: two wings on a 24 m mast, laid over towards the Sun, with their drives, a radiator and a landing for whoever greases them
    b.box((0, 0, -1), (4.6, 4.6, 1.6), "deck", .1); truss(b, (0, 0, -.2), (0, 0, 21), 1.7, 12, "grey", .11); lad(b, (-1.05, 0, 0), (-1.05, 0, 20.6), (-1, 0, 0), .5, True); b.box((0, 0, 21.1), (3.6, 3.6, .10), "deck", 0); hrail(b, [(1.8, 1.8, 21.1), (-1.8, 1.8, 21.1), (-1.8, -1.8, 21.1), (1.8, -1.8, 21.1), (1.8, 1.8, 21.1)], gap=1.8)
    b.cyl((0, 0, 21), (0, 0, 24.6), .7, "pale", n=24); b.cyl((0, 0, 22.6), (0, 0, 23.0), .95, "orange", n=24); b.cyl((0, -2.6, 24), (0, 2.6, 24), .55, "steel", n=20)
    for k in (-1, 1): b.cyl((0, k*1.5, 24), (0, k*2.1, 24), .85, "orange", n=24); sunwing(b, (0, k*2.8, 24), (0, k, 0), (-.5, 0, .87), 26, 3.6, 9); rope_(b, [(.5, k*.6, 22), (.9, k*1.6, 23), (.4, k*2.8, 23.6)], .06, "dark"); b.cyl((0, k*2.6, 23.6), (0, k*.7, 21.4), .09, "steel", n=6)
    radwing(b, (1.0, 0, 12), (1, 0, .001), (0, 0, 1), 6, 2.6, 5); b.cyl((0, 0, 24.5), (0, 0, 26.6), .05, "steel", n=5); b.cyl((0, 0, 26.6), (0, 0, 26.8), .10, "lamp", n=8)
@model
def WkWheel(b):  # the living wheel: 56 m across, turning, so that people can sleep lying down. Axis along X, the hub does not turn with it (WkWheelHub)
    Rr = 26; n = 24; P = lambda a, r, x=0.: V((x, math.cos(a)*r, math.sin(a)*r)); N = random.Random(12)
    for i in range(n):
        a = (i+.5)/n*math.tau; c = P(a, Rr); o = P(a, 1); t = P(a+math.pi/2, 1); q = Matrix((V((1, 0, 0)), t, o)).transposed().to_quaternion(); L = 2*Rr*math.sin(math.pi/n)*.965; kind = i % 6
        b.box(c, (5.2, L-.25, 3.6), "lag" if kind != 3 else "pale", .28, q); b.box(c-o*1.95, (4.2, L-.7, .35), "grey", .03, q); b.box(c+o*1.92, (5.0, L-.5, .18), "dark" if kind == 0 else "grey", .02, q); [b.box(c+t*k*(L/2-.10), (5.34, .20, 3.74), "steel", .02, q) for k in (-1, 1)]
        for k in (-1, 1):
            for j in range(4):
                if kind == 3 and j in (1, 2): continue
                w = c+V((k*2.62, 0, 0))+t*((j-1.5)*1.5)+o*(-.1); b.box(w, (.10, 1.06, 1.0), "steel", .02, q); b.box(w+V((k*.05, 0, 0)), (.03, .84, .76), "pane" if N.random() < .55 else "glass", 0, q); b.box(w+V((k*.16, 0, 0))-o*.56, (.26, 1.1, .05), "dark", 0, q)
            kind == 3 and b.box(c+V((k*2.65, 0, 0)), (.10, 2.6, 2.4), "orange", .03, q)
            b.box(c+V((k*2.64, 0, 0))+o*1.35, (.04, L-.6, .14), "orange" if i % 2 else "pale", 0, q)
        if i % 2: b.box(c-o*2.5+V((1.2, 0, 0)), (1.2, 1.6, .8), "grey", .05, q)
    for i in range(6):
        a = i/6*math.tau+math.pi/n; q = Matrix((V((1, 0, 0)), P(a+math.pi/2, 1), P(a, 1))).transposed().to_quaternion(); b.cyl(P(a, 3.4), P(a, Rr-1.9), 1.05, "lag" if i % 2 else "pale", n=20); [b.cyl(P(a, r-.08), P(a, r+.08), 1.12, "steel", n=20) for r in (6, 10, 14, 18, 22)]; [b.cyl(P(a, 4, x), P(a+math.pi/6, Rr-2, x*1.7), .05, "bare", n=5) or b.cyl(P(a, 4, x), P(a-math.pi/6, Rr-2, x*1.7), .05, "bare", n=5) for x in (-1.3, 1.3)]; [b.box(P(a, r, k*1.05), (.06, .5, .5), "lamp" if (i+r) % 3 else "glass", 0, q) for r in (8, 16) for k in (-1, 1)]
    rope_(b, [P(j/36*math.tau, 14.5, 0) for j in range(37)], .10, "steel", 6); b.cyl((-2.2, 0, 0), (2.2, 0, 0), 3.5, "pale", n=40); [b.cyl((x-.12, 0, 0), (x+.12, 0, 0), 3.65, "steel", n=40) for x in (-2.2, 0, 2.2)]
@model
def WkWheelHub(b):  # what the wheel turns on: a post from the deck's edge, bearings, a docking neck towards the yard
    b.cyl((-7.5, 0, 0), (-2.3, 0, 0), 1.7, "lag", n=32); [b.cyl((x-.1, 0, 0), (x+.1, 0, 0), 1.85, "steel", n=32) for x in (-7.4, -5, -2.9)]; b.cyl((-8.3, 0, 0), (-7.5, 0, 0), 1.3, "orange", n=28); b.cyl((-8.36, 0, 0), (-8.3, 0, 0), .9, "dark", n=24); b.cyl((2.3, 0, 0), (4.8, 0, 0), 1.7, "pale", n=32); b.cyl((4.8, 0, 0), (7.4, 0, 0), .4, "steel", n=14)
    for x in (-4.6,): truss(b, (x, 0, -33), (x, 0, -1.6), 2.6, 12, "grey", .16); b.box((x, 0, -33.6), (6, 6, 1.4), "deck", .1); [b.cyl((x+i*.9, j*7.5, -33), (x+i*.4, j*1.0, -12), .13, "steel", n=8) for i in (-1, 1) for j in (-1, 1)]; b.box((x, 0, -33.4), (3.2, 17, .7), "grey", .05)
    lad(b, (-3.2, 0, -32.8), (-3.2, 0, -1.8), (1, 0, 0), .5, False); b.lamp((-6.4, 0, 1.75), (0, 0, 1)); [b.cyl((-7.0, k*1.75, -.4), (-7.0, k*1.80, -.4), .3, "lamp", n=16) for k in (-1, 1)]
@model
def WkLeafA(b): sheet_(b, leaf_(20.72, 25.16, math.tau/24), .015, .01, "dark", "dark")  # nothing but the mirror: Y_leafA works out what each sheet reflects
@model
def WkLeafB(b): sheet_(b, leaf_(25.72, 30.96, math.tau/48), .015, .01, "dark", "dark")
@model
def WkHex(b):  # one hexagon of the first mirror, 86 m across the flats: a rim, six spokes in front, a braced back and three legs that trim it
    R_ = 48.6; P = [V((math.cos(math.radians(30+60*i))*R_, math.sin(math.radians(30+60*i))*R_, 0)) for i in range(6)]; sheet_(b, [p*.985 for p in P], -.3, .4, "dark", "dark")
    for i in range(6):
        p, q = P[i], P[(i+1) % 6]; b.cyl(p, q, .55, "steel", n=6); b.cyl((0, 0, .25), p+V((0, 0, .25)), .20, "grey", n=5); b.cyl(p*.98-V((0, 0, .6)), (0, 0, -9), .45, "steel", n=6); m = (p+q)/2; b.cyl(m-V((0, 0, .5)), m*.45-V((0, 0, 5.6)), .32, "grey", n=5); b.cyl(p*.5-V((0, 0, 4.8)), q*.5-V((0, 0, 4.8)), .32, "grey", n=5); b.box(p, (2.2, 2.2, 1.6), "grey", .1)
    b.cyl((0, 0, -10.5), (0, 0, -8.2), 2.4, "grey", n=16); b.cyl((0, 0, 0), (0, 0, .5), 1.3, "steel", n=12)
@model
def WkHexFace(b): sheet_(b, [V((math.cos(math.radians(30+60*i))*48.0, math.sin(math.radians(30+60*i))*48.0, 0)) for i in range(6)], 0, .1, "dark", "dark")
def pallet_(b):  # what goods come on: a plate on three bearers, a ring at each corner to lash to, a tag
    b.box((0, 0, .24), (6, 4, .08), "grey", .02); [b.box((x, 0, .10), (.30, 3.8, .20), "steel", .02) for x in (-2.6, 0, 2.6)]; [b.pipe([(i*2.85, j*1.8-.12, .28), (i*2.85, j*1.8-.12, .40), (i*2.85, j*1.8+.12, .40), (i*2.85, j*1.8+.12, .28)], .02, "bare", False) for i in (-1, 1) for j in (-1, 1)]
    b.box((2.4, -2.005, .24), (.5, .01, .07), "white", 0); [b.box((2.3+.08*l, -2.012, .24), (.04, .004, .04), "dark", 0) for l in range(3)]
def strap_(b, x, y0, y1, z):  # a web strap over a load, with its ratchet
    b.box((x, (y0+y1)/2, z+.02), (.10, y1-y0+.04, .025), "yellow", 0); [b.box((x, y, (z+.28)/2), (.10, .025, z-.28+.04), "yellow", 0) for y in (y0-.02, y1+.02)]; b.box((x, y0-.045, .62), (.14, .05, .20), "steel", .01); b.cyl((x-.09, y0-.05, .62), (x+.09, y0-.05, .62), .03, "bare", n=8)
@model
def WkStack(b):  # goods waiting to be built in: beams on timber, a crate, a coil of cable, strapped down on one pallet
    pallet_(b); N = random.Random(4)
    for j in range(3):
        [b.box((x, -.47, .31+j*.44), (.12, 2.5, .06), "pale", 0) for x in (-2.4, -.9, .6)]
        for i in range(4): L = 4-N.uniform(0, .25); b.box((-.9+N.uniform(-.06, .06), -1.4+i*.62, .52+j*.44), (L, .5, .34), "steel" if (i+j) % 3 else "orange", .02); [b.box((-.9+e*(L/2+.01), -1.4+i*.62, .52+j*.44), (.02, .42, .26), "dark", 0) for e in (-1, 1)]
    for k in (-2, .2): strap_(b, k, -1.69, .75, 1.56)
    c = V((2.1, .95, .98)); b.box(c, (1.4, 1.5, 1.3), "pale", .03); b.box(c+V((0, 0, .68)), (1.46, 1.56, .08), "pale", .02); [b.box(c+V((i*.66, j*.72, 0)), (.10, .10, 1.34), "grey", 0) for i in (-1, 1) for j in (-1, 1)]; [b.box(c+V((0, j*.755, h)), (1.4, .03, .10), "grey", 0) for j in (-1, 1) for h in (-.45, .45)]; b.box(c+V((.705, 0, .1)), (.008, .5, .32), "white", 0); [b.box(c+V((.711, .12-.05*(l % 2), .2-l*.06)), (.004, .22+.1*(l % 2), .02), "dark", 0) for l in range(4)]; [b.box((2.1+k*.5, .95, .30), (.14, 1.5, .06), "pale", 0) for k in (-1, 1)]
    a = V((2.1, -.65, .98))
    for l in range(7): b.cyl(a+V((0, -.42+l*.12, 0)), a+V((0, -.30+l*.12, 0)), .60-.012*(l % 2), "dark", n=24, cap=l in (0, 6))
    b.cyl(a+V((0, -.44, 0)), a+V((0, .44, 0)), .30, "orange", n=16); [b.box(a+V((k*.52, 0, -.55)), (.22, .9, .30), "pale", 0, Matrix.Rotation(k*.5, 3, "Y").to_quaternion()) for k in (-1, 1)]; strap_(b, 2.1, -1.09, -.21, 1.59)
@model
def WkStack2(b):  # another load: pipe in two cradles, drums of something, a case of fittings
    pallet_(b); N = random.Random(8)
    for x in (-2.3, .4): b.box((x, -.6, .46), (.16, 2.3, .36), "pale", 0); [b.box((x, -.6+e*1.1, .95), (.16, .12, .9), "pale", 0) for e in (-1, 1)]
    for j in range(3):
        for i in range(4-j % 2): y = -1.36+i*.5+.25*(j % 2); z = .88+j*.43; L = 4.2-N.uniform(0, .3); b.cyl((-.95-L/2, y, z), (-.95+L/2, y, z), .235, "steel" if (i+j) % 4 else "white", n=14); [b.cyl((-.95+e*L/2, y, z), (-.95+e*(L/2+.03), y, z), .245, "orange", n=14) for e in (-1, 1)]
    for k in (-2.3, .4): strap_(b, k+.3, -1.66, .46, 2.0)
    for i in range(2):
        for j in range(2): drum_(b, 1.9+i*.68, .55+j*.68, .28, "orange" if (i+j) % 2 else "pale")
    b.box((2.24, .89, 1.21), (1.5, 1.5, .05), "steel", 0); strap_(b, 2.24, .16, 1.62, 1.24)
    c = V((2.2, -1.1, .62)); b.box(c, (1.3, 1.1, .64), "orange", .03); b.box(c+V((0, 0, .35)), (1.34, 1.14, .07), "orange", .02); [b.box(c+V((k*.4, 0, 0)), (.06, 1.13, .70), "dark", 0) for k in (-1, 1)]; b.box(c+V((0, -.555, 0)), (.4, .008, .24), "white", 0)
@model
def WkStack3(b):  # and another: sheet with battens between, a rack of gas, cases
    pallet_(b); N = random.Random(15)
    for j in range(9): b.box((-1.1+N.uniform(-.03, .03), -.5+N.uniform(-.03, .03), .34+j*.115), (3.4, 2.4, .05), "steel" if j % 4 else "bare", 0); [b.box((-1.1+x, -.5, .285+j*.115), (.10, 2.4, .05), "pale", 0) for x in (-1.4, 0, 1.4)]
    for k in (-2.2, 0): strap_(b, k, -1.72, .72, 1.34)
    [b.box((-1.1+i*1.66, -.5+j*1.16, .84), (.10, .10, 1.1), "orange", 0) for i in (-1, 1) for j in (-1, 1)]
    bottles(b, 1.9, 1.3, .28, 5); bottles(b, 1.9, .7, .28, 5, "pale"); boxes(b, 1.45, -1.1, .28, 21)
out = "OUT"+KEEP.split("\nOUT", 1)[1].replace('bpy.ops.object.bake(type="AO", target="VERTEX_COLORS");', 'bpy.ops.object.bake(type="AO", target="VERTEX_COLORS"); n != "WkCube" and scuff(me); tone(me, names); panes(me, names, q);').replace('PAL.index(names[p.material_index])+.5)/16, .9 if', 'PAL.index(TONE.get(names[p.material_index], names[p.material_index:][:1])[0])+.5)/16, .9 if names[p.material_index] == "lag" or').replace("me.materials.append(kit)", "me.materials.append(frost if n == \"WkRime\" else kit); [setattr(c, \"color\", (c.color[0], RIME[me.loops[i].vertex_index], 0, 1)) for i, c in enumerate(me.color_attributes[\"AO\"].data) if n == \"WkRime\"]").replace("for p in me.polygons: p.material_index = 0", "ICE = [int(names[p.material_index] == \"ice\") for p in me.polygons]").replace("bpy.ops.export_scene.fbx(", "\"ice\" in names and me.materials.append(bale); [setattr(p, \"material_index\", w) for p, w in zip(me.polygons, ICE)]; bpy.ops.export_scene.fbx("); bale = bpy.data.materials.new("Y_bale"); frost = bpy.data.materials.new("Y_frost"); exec(out.split("\nif LOOK:", 1)[0])
if LOOK:  # every model at the same size on one sheet
    n = len(O_); w = math.ceil(math.sqrt(n*1.5)); d = V((.45, -1, .55)).normalized(); q = (-d).to_track_quat("-Z", "Y"); X, Y_ = q @ V((1, 0, 0)), q @ V((0, 1, 0)); hs = math.ceil(n/w)
    for i, o in enumerate(O_.values()):
        bb = [V(k) for k in o.bound_box]; c = sum(bb, V())/8; k = .94/max(max(abs((v-c) @ X) for v in bb)*2, max(abs((v-c) @ Y_) for v in bb)*2); o.hide_render = False; o.scale = (k, k, k); o.location = X*(i % w-(w-1)/2)-Y_*(i//w-(hs-1)/2)-c*k
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = "ORTHO"; cam.data.ortho_scale = max(w, hs); cam.location = d*30; cam.rotation_euler = q.to_euler()
    s = bpy.data.objects.new("s", bpy.data.lights.new("s", "SUN")); s.data.energy = 4.5; s.data.angle = .01; s.rotation_euler = (.7, .35, .5); sc.collection.objects.link(s); sc.world.color = (.03, .03, .033); sc.view_settings.view_transform = "AgX"; sc.render.resolution_x = 320*w; sc.render.resolution_y = 320*hs; sc.cycles.samples = 24; sc.render.filepath = A[0]; bpy.ops.render.render(write_still=True)
