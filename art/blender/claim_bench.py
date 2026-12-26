# Read by claim.py: the welding bench the ice stands on, what lies on it, the light and the lens.
SC = bpy.context.scene; TOP = (.74, 1.72, .025)  # the plate: how deep, how wide, how thick
def box(name, c, s, mat, bev=.002, rot=None):
    me = bpy.data.meshes.new(name); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); [setattr(v, "co", V((v.co.x*s[0], v.co.y*s[1], v.co.z*s[2]))) for v in bm.verts]; bev and bmesh.ops.bevel(bm, geom=bm.edges, offset=bev, segments=2, affect="EDGES", profile=.6); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); o.location = c; rot and setattr(o, "rotation_euler", rot); me.materials.append(mat); SC.collection.objects.link(o); return o
def steel():
    m = M("steel"); p = m.pos(); big, mid = m.noise(3.2, 5., .62), m.noise(24., 5., .65); sc = m.noise(1., 3., .7, m.pos((420, 9, 1), (0, 0, .5))); s2 = m.noise(1., 3., .7, m.pos((7, 380, 1), (0, 0, .22))); scr = m.math("ADD", m.ramp(sc, .62, .74), m.ramp(s2, .64, .75)); scr = m.math("MULTIPLY", scr, m.math("ABSOLUTE", m.n("ShaderNodeSeparateXYZ", {0: m.n("ShaderNodeNewGeometry").outputs["Normal"]}).outputs[2]))  # scratches lie on the top only: on the edge they would stand upright
    c = m.col(m.ramp(m.math("ADD", m.math("MULTIPLY", big, .6), m.math("MULTIPLY", mid, .4)), .36, .66), (.30, .295, .285, 1), (.155, .148, .140, 1)); c = m.col(m.ramp(m.noise(8., 6., .7, None, .6), .56, .70, 0., .7), c, (.085, .072, .060, 1)); c = m.col(m.math("MULTIPLY", scr, .55, clamp=True), c, (.60, .59, .56, 1))
    ro = m.math("ADD", m.math("MULTIPLY", mid, .30), m.math("ADD", .24, m.math("MULTIPLY", big, .14))); return m, c, ro, m.bump(m.math("ADD", scr, m.math("MULTIPLY", mid, 1.4)), .00006, .8)
def benchtop():
    m, c, ro, n = steel(); p = m.pos(); s = m.n("ShaderNodeSeparateXYZ", {0: p}); im = bpy.data.images.get("caustic"); fr = bpy.data.images.get("rime")
    uv = m.n("ShaderNodeCombineXYZ", {0: m.math("DIVIDE", m.math("ADD", s.outputs[0], CA_/2), CA_), 1: m.math("DIVIDE", m.math("ADD", s.outputs[1], CA_/2), CA_)}).outputs[0]
    f = 0.
    if fr:
        d = m.n("ShaderNodeTexImage", {0: uv}, image=fr, extension="CLIP").outputs[0]; g1, g2 = m.noise(420., 3., .7), m.noise(60., 5., .65); f = m.ramp(m.math("ADD", d, m.math("ADD", m.math("MULTIPLY", m.math("SUBTRACT", g1, .5), .75), m.math("MULTIPLY", m.math("SUBTRACT", g2, .5), .65))), .42, .80, 0., .92)
    if im:
        k = m.n("ShaderNodeTexImage", {0: uv}, image=im, extension="EXTEND").outputs[0]; k = m.n("ShaderNodeVectorMath", {0: k, 1: (.88, .88, .88), 2: (.12, .12, .12)}, operation="MULTIPLY_ADD").outputs[0]  # where the Sun does not come the yard still does
        c = m.n("ShaderNodeVectorMath", {0: c, 1: k}, operation="MULTIPLY").outputs[0]; w = m.n("ShaderNodeVectorMath", {0: (.80, .84, .88), 1: k}, operation="MULTIPLY").outputs[0]
    else: w = (.80, .84, .88, 1)
    a = m.n("ShaderNodeBsdfPrincipled", {"Base Color": c, "Metallic": .88, "Roughness": ro, "Normal": n}).outputs[0]; b = m.n("ShaderNodeBsdfDiffuse", {0: w, "Normal": m.bump(m.noise(700., 2.), .0008, 1.)}).outputs[0]; return m.shine(m.mix(f, a, b) if fr else a)
def plain(name, c, ro, me=0., bump_=0.): m = M(name); n = m.noise(45., 5., .65); return m.shine(m.n("ShaderNodeBsdfPrincipled", {"Base Color": m.col(m.ramp(n, .3, .7), (*[q*.75 for q in c], 1), (*[min(1, q*1.2) for q in c], 1)), "Metallic": me, "Roughness": m.math("ADD", ro-.1, m.math("MULTIPLY", n, .2)), "Normal": m.bump(n, .0004, .5)}).outputs[0])
CA_ = 1.2  # the square of bench, in metres, that the light through the ice was worked out for
def table():
    a = steel()[0]; m, c, ro, n = steel(); st = m.shine(m.n("ShaderNodeBsdfPrincipled", {"Base Color": c, "Metallic": .85, "Roughness": ro, "Normal": n}).outputs[0]); pa = plain("paint", (.085, .092, .096), .55); X = .10
    t = box("BenchTop", (X, 0, -TOP[2]/2), TOP, benchtop(), .0022); h = bmesh.new()
    for i in range(-3, 4):
        for j in range(-8, 9): bmesh.ops.create_cone(h, cap_ends=True, segments=28, radius1=.008, radius2=.008, depth=.08, matrix=Matrix.Translation((X+i*.1+.05-.05, j*.1+.05, -.01)))
    me = bpy.data.meshes.new("Holes"); h.to_mesh(me); h.free(); ho = bpy.data.objects.new("Holes", me); SC.collection.objects.link(ho); mo = t.modifiers.new("b", "BOOLEAN"); mo.object = ho; mo.solver = "EXACT"; bpy.context.view_layer.objects.active = t; t.select_set(True); bpy.ops.object.modifier_apply(modifier="b"); bpy.data.objects.remove(ho); [setattr(f, "use_smooth", False) for f in t.data.polygons]
    for sx in (-1, 1): box("Apron", (X+sx*(TOP[0]/2-.02), 0, -.025-.045), (.012, TOP[1]-.06, .09), pa, .003)
    for sy in (-1, 1): box("Apron", (X, sy*(TOP[1]/2-.03), -.07), (TOP[0]-.05, .012, .09), pa, .003)
    for sx in (-1, 1):
        for sy in (-1, 1): box("Leg", (X+sx*(TOP[0]/2-.055), sy*(TOP[1]/2-.07), -.49), (.06, .06, .80), pa, .005)
    box("Shelf", (X, 0, -.68), (TOP[0]-.10, TOP[1]-.12, .02), pa, .003)
# ---------------------------------------------------------------- what lies on it
def footprint(o, n=512):  # where the ice touches the plate, and how far every other spot is from that, in metres
    me = o.data; p = np.empty(len(me.vertices)*3, np.float32); me.vertices.foreach_get("co", p); p = p.reshape(-1, 3); p = p[p[:, 2] < .0022][:, :2]; g = np.zeros((n, n), bool); i = ((p/CA_+.5)*n).astype(int); g[i[:, 0], i[:, 1]] = True; D = np.where(g, 0, 9.).astype(np.float32); st = CA_/n
    for k in range(200):  # a plain spreading front is near enough
        E = D.copy()
        for a, b, w in ((1, 0, 1), (-1, 0, 1), (0, 1, 1), (0, -1, 1), (1, 1, 1.414), (1, -1, 1.414), (-1, 1, 1.414), (-1, -1, 1.414)): E = np.minimum(E, np.roll(D, (a, b), (0, 1))+w*st)
        if np.abs(E-D).max() < 1e-6: break
        D = E
    return D
def picture(name, a): n = a.shape[0]; im = bpy.data.images.get(name) or bpy.data.images.new(name, n, n, float_buffer=True); im.colorspace_settings.name = "Non-Color"; c = np.ones((n, n, 4), np.float32); c[..., 0] = c[..., 1] = c[..., 2] = a.T; im.pixels.foreach_set(c.ravel()); im.pack(); return im  # a[x, y]
def sunlight(o, n=512, m=None):  # what the Sun does under and beside the ice: rays bent through its real faces and counted where they land. 1 is open sunlight
    from mathutils.bvhtree import BVHTree
    m = m or int(KW.get("rays", 1000)); bm = bmesh.new(); bm.from_mesh(o.data); T = BVHTree.FromBMesh(bm); bm.free(); acc = np.zeros((n, n), np.float64); d0 = -S_; H = .34; off = -d0*(H/-d0.z); st = CA_/m; t0 = time.time(); base = st*st/(CA_/n)**2; col = [.98, .99, 1]
    def bend(d, nn, eta): c = -d.dot(nn); k = 1-eta*eta*(1-c*c); return None if k < 0 else (d*eta+nn*(eta*c-math.sqrt(k))).normalized()
    B = [(V(v), w) for v, w in (((0, 0, .115), 1.),)]
    for i in range(m):
        for j in range(m):
            x, y = -CA_/2+(i+R_.random())*st, -CA_/2+(j+R_.random())*st; p = V((x, y, 0))+off; d = d0; w = 1.; hit = T.ray_cast(p, d)
            if hit[0] is None: acc[int((x/CA_+.5)*n), int((y/CA_+.5)*n)] += base; continue
            inside = False
            for b in range(9):
                loc, nn, _, dist = hit
                if loc is None: break
                if inside: q = (p+d*(dist*.5)); q = V((q.x/.085, q.y/.11, (q.z-.115)/.08)); w *= math.exp(-min(dist, .2)*(1.5+9*max(0, 1-q.length)))
                if (d.dot(nn) < 0) == inside: nn = -nn if d.dot(nn) > 0 else nn
                nn = nn if d.dot(nn) < 0 else -nn; e = bend(d, nn, 1.31 if inside else 1/1.31)
                if e is None: d = d.reflect(nn)
                else: d = e; inside = not inside; w *= .97
                p = loc+d*3e-5; hit = T.ray_cast(p, d)
            if d.z >= -.02: continue
            q = p+d*(p.z/-d.z) if p.z > 0 else p; a, b = int((q.x/CA_+.5)*n), int((q.y/CA_+.5)*n)
            if 0 <= a < n and 0 <= b < n: acc[a, b] += base*w
    for _ in range(int(KW.get("soft", 2))): acc = (acc*2+np.roll(acc, 1, 0)+np.roll(acc, -1, 0))/4; acc = (acc*2+np.roll(acc, 1, 1)+np.roll(acc, -1, 1))/4
    np.save(str(OUT/"sunlight.npy"), acc); print("LOG sunlight", m, round(time.time()-t0, 1), "s", acc.min(), acc.max()); return np.clip(acc, 0, 3.2)
def swarf(D):  # what the saw left: grains, heaped against the foot of the sawn face and thrown out thinner to both sides, and a few chips that rang off
    n = D.shape[0]; b = bmesh.new(); bmesh.ops.create_icosphere(b, subdivisions=1, radius=1); sv = np.array([v.co[:] for v in b.verts]); sf = np.array([[v.index for v in f.verts] for f in b.faces]); b.free(); A, F = [], []; c = 0; want = int(KW.get("grains", 26000)); tries = 0; g = lambda x, y: D[int((x/CA_+.5)*n), int((y/CA_+.5)*n)]
    while c < want and tries < 200:
        tries += 1; m = 60000; x, y = rng.uniform(-.262, .34, m), rng.uniform(-.45, .45, m); d = D[((x/CA_+.5)*n).astype(int), ((y/CA_+.5)*n).astype(int)]; patch = vn(np.stack((x*9, y*9, np.full(m, 3.)), -1)); fine = vn(np.stack((x*45, y*45, np.full(m, 8.)), -1)); front = np.where(x < -.12, 1.6, .75); k = front*np.exp(-d/(.006+.040*patch**2))*1.3+.055*np.exp(-d/.10)*np.maximum(0, fine-.3)*2; ok = (d > .0005) & (rng.random(m) < k); x, y, d, patch, front = (q[ok][:want-c] for q in (x, y, d, patch, front)); m = len(x)
        r = .00035+.0011*rng.random(m)**3; heap = np.where(d < .03, .009*np.exp(-d/.008)*(front-.4)*(.3+patch), 0); z = r*.5+rng.random(m)*np.maximum(0, heap); q = sv[None]*r[:, None, None]*(.65+.7*rng.random((m, len(sv), 1)))*np.stack((np.ones(m), rng.uniform(.7, 1.4, m), np.full(m, .8)), -1)[:, None]+np.stack((x, y, z), -1)[:, None]; A.append(q.reshape(-1, 3)); F.append((sf[None]+(np.arange(m)+c)[:, None, None]*len(sv)).reshape(-1, 3)); c += m
    print("LOG grains", c); mesh("Swarf", np.concatenate(A), np.concatenate(F), snow(), False); ch = chip()
    for i in range(46):
        while True:
            x, y = rng.uniform(-.27, .30), rng.uniform(-.48, .48); d = g(x, y)
            if .006 < d < .22 and rng.random() < math.exp(-d/.07): break
        s = .0022+.0105*rng.random()**2.6; b = bmesh.new(); [b.verts.new(V((R_.gauss(0, 1), R_.gauss(0, .8), R_.gauss(0, .55)))*s*.8) for _ in range(16)]; h = bmesh.ops.convex_hull(b, input=b.verts); bmesh.ops.delete(b, geom=list({q for q in h["geom_interior"]+h["geom_unused"] if isinstance(q, bmesh.types.BMVert)}), context="VERTS"); lo = min(v.co.z for v in b.verts); me = bpy.data.meshes.new("Chip"); b.to_mesh(me); b.free(); me.materials.append(ch); o = bpy.data.objects.new("Chip", me); o.location = (x, y, -lo+.0002); SC.collection.objects.link(o)
def snow(): m = M("snow"); return m.shine(m.mix(.35, m.n("ShaderNodeBsdfDiffuse", {0: (.86, .90, .93, 1)}).outputs[0], m.n("ShaderNodeBsdfTranslucent", {0: (.84, .90, .95, 1)}).outputs[0]))
def worn(name, c, ro):  # paint that hands and steel have been at
    m = M(name); a, b, d = m.noise(38., 6., .7), m.noise(150., 4., .65), m.noise(9., 5., .7); chip_ = m.ramp(m.math("ADD", m.math("MULTIPLY", a, .6), m.math("MULTIPLY", b, .4)), .56, .60); g = m.col(m.ramp(d, .40, .68, 0., .62), (*c, 1), (*[q*.32+.02 for q in c], 1)); return m.shine(m.n("ShaderNodeBsdfPrincipled", {"Base Color": m.col(chip_, g, (.20, .19, .18, 1)), "Metallic": m.math("MULTIPLY", chip_, .85), "Roughness": m.math("ADD", ro, m.math("MULTIPLY", b, .3)), "Normal": m.bump(m.math("SUBTRACT", b, chip_), .0004, .6)}).outputs[0])
def chip(): m = M("chip"); return m.shine(through(m, m.mix(m.ramp(m.noise(300., 3., .7), .46, .70, .04, .6), m.n("ShaderNodeBsdfGlass", {"IOR": 1.31, "Roughness": .02, "Color": (.97, .99, 1, 1)}).outputs[0], m.n("ShaderNodeBsdfDiffuse", {0: (.86, .90, .93, 1)}).outputs[0]), (.8, .82, .84)))
def lathe(name, prof, at, mat, n=48, axis=None):
    v = [(r*math.cos(i*math.tau/n), r*math.sin(i*math.tau/n), z) for r, z in prof for i in range(n)]; f = [(a*n+i, a*n+(i+1) % n, (a+1)*n+(i+1) % n, (a+1)*n+i) for a in range(len(prof)-1) for i in range(n)]+[tuple(range((len(prof)-1)*n, len(prof)*n))]; o = mesh(name, v, f, mat, False); o.location = at; axis and setattr(o, "rotation_euler", V(axis).to_track_quat("Z", "Y").to_euler()); return o
def stops():  # four pins of the bench, dropped into its holes round the foot of the ice: at Ceres nothing stays where it is put by its weight alone
    st = bpy.data.materials["pin"] if "pin" in bpy.data.materials else plain("pin", (.42, .41, .39), .30, 1.)
    for x, y in PINS: lathe("Pin", ((.0078, -.02), (.0078, 0), (.0135, .0002), (.0140, .001), (.0140, .024), (.0130, .0255), (.0102, .0265), (.0098, .040), (.0088, .041)), (x, y, 0), st)
PINS = [(.20, .15), (.20, -.05), (.0, .25), (.10, -.25)]
def saw():  # a long rip saw for ice, one man, big teeth
    st = plain("blade", (.50, .49, .47), .26, 1.); L, n = .62, 24; P = [(0, .055), (0, -.045)]; [P.extend(((u*L, -.045+.020*u), ((u+.5/n)*L-.002, -.045+.020*u-.012), ((u+1/n)*L-.004, -.045+.020*(u+1/n)))) for u in (i/n for i in range(n))]; P += [(L, -.02), (L*.985, .005)]; k = len(P); v = [(x, y, z) for z in (0, .0014) for x, y in P]; f = [tuple(range(k))[::-1], tuple(range(k, 2*k))]+[(i, (i+1) % k, k+(i+1) % k, k+i) for i in range(k)]; o = mesh("Saw", v, f, st, False); ha = worn("grip", (.42, .125, .030), .45)
    h = [(-.005, .060), (-.055, .070), (-.115, .052), (-.135, .010), (-.120, -.040), (-.070, -.062), (-.010, -.052)]; c = bpy.data.curves.new("Grip", "CURVE"); c.dimensions = "3D"; c.bevel_depth = .0125; c.bevel_resolution = 5; c.use_fill_caps = True; s = c.splines.new("BEZIER"); s.bezier_points.add(len(h)-1)
    for q, (x, y) in zip(s.bezier_points, h): q.co = (x, y, .0007); q.handle_left_type = q.handle_right_type = "AUTO"
    c.materials.append(ha); g = bpy.data.objects.new("Grip", c); g.scale = (1, 1, .9); SC.collection.objects.link(g); b = box("Tang", (.018, .005, .0007), (.055, .10, .013), ha, .004); e = bpy.data.objects.new("SawAt", None); SC.collection.objects.link(e); [setattr(q, "parent", e) for q in (o, g, b)]; e.location = (-.10, -.47, .0118); e.rotation_euler = (0, math.radians(.3), math.radians(-34)); return e
def gloves():  # a pair of the crew's own, off the suit they belong to
    R = str(ROOT/"assets/game/gunnel")+"/"; had = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=R+"SK_Gunnel.fbx"); new = [o for o in bpy.data.objects if o not in had]; o = next(q for q in new if q.type == "MESH"); arm = next(q for q in new if q.type == "ARMATURE"); mw = o.matrix_world.copy(); aw = arm.matrix_world.copy(); T = []
    for i, m in enumerate(o.data.materials): q = M("glove%d" % i); im = q.n("ShaderNodeTexImage", image=bpy.data.images.load(R+("gunnel_color.png" if i == 0 else "gunnel_hard_color.png"))); q.shine(q.n("ShaderNodeBsdfPrincipled", {"Base Color": q.col(q.ramp(q.math("ADD", q.math("MULTIPLY", q.noise(30., 5., .7), .6), q.math("MULTIPLY", q.noise(160., 3., .7), .4)), .42, .62, .08, .72), im.outputs[0], (.060, .054, .048, 1)), "Roughness": .82 if i == 0 else .5, "Normal": q.bump(q.noise(900., 2.), .0003, .5)}).outputs[0]); T.append(q.m)
    for side, at, turn, lift in (("l", (.06, .50, .0), 214, 0), ("r", (.19, .40, .0), 262, 0)):
        J = {k: aw @ arm.data.bones[k+"_"+side].head_local for k in ("hand", "middle1", "index1", "little1", "farm2")}; f = (J["middle1"]-J["hand"]).normalized(); w = J["index1"]-J["little1"]; w = (w-f*w.dot(f)).normalized(); up = f.cross(w) if side == "r" else w.cross(f); up = up if side == "r" else up; me = o.data.copy(); b = bmesh.new(); b.from_mesh(me); b.transform(mw)
        cut = J["hand"]-f*.062; keep = [v for v in b.verts if (v.co-cut).dot(f) > 0 and (v.co-J["hand"]).length < .30 and abs((v.co-J["hand"]).dot(w)) < .13 and abs((v.co-J["hand"]).dot(up)) < .11]; ks = set(keep); bmesh.ops.delete(b, geom=[v for v in b.verts if v not in ks], context="VERTS"); Q = Matrix((f, w if side == "r" else w, f.cross(w))).to_4x4(); b.transform(Q @ Matrix.Translation(-J["hand"])); zs = [v.co.z for v in b.verts]; nm = "Glove_"+side
        # palm down: the thumb side of either hand is +w, so the palm of one is up and of the other down
        if side == GL_: b.transform(Matrix.Rotation(math.pi, 4, "X"))
        lo = sorted(v.co.z for v in b.verts)[len(b.verts)//200]; b.transform(Matrix.Translation((0, 0, -lo)))
        for v in b.verts: v.co.z = max(v.co.z, .0004)
        b.to_mesh(me); b.free(); me.materials.clear(); [me.materials.append(t) for t in T]; g = bpy.data.objects.new(nm, me); g.location = at; g.rotation_euler = (0, 0, math.radians(turn)); SC.collection.objects.link(g); print("LOG", nm, len(me.vertices), tuple(round(q, 3) for q in g.dimensions))
    [bpy.data.objects.remove(q) for q in new]
GL_ = "l"
def surround(src):  # six pictures from the engine, one all round for Cycles
    F = []
    for k in range(6): im = bpy.data.images.load(f"{src}/env{k}.hdr"); im.colorspace_settings.name = "Non-Color"; w, h = im.size; a = np.empty(w*h*4, np.float32); im.pixels.foreach_get(a); F.append(a.reshape(h, w, 4)[::-1, :, :3]); bpy.data.images.remove(im)
    AX = [((1, 0, 0), (0, 1, 0), (0, 0, 1)), ((-1, 0, 0), (0, -1, 0), (0, 0, 1)), ((0, 1, 0), (-1, 0, 0), (0, 0, 1)), ((0, -1, 0), (1, 0, 0), (0, 0, 1)), ((0, 0, 1), (0, 1, 0), (-1, 0, 0)), ((0, 0, -1), (0, 1, 0), (1, 0, 0))]; W, H = 3072, 1536; e = (np.arange(H)+.5)/H*math.pi-math.pi/2; lo = (np.arange(W)+.5)/W*2*math.pi-math.pi; L, E = np.meshgrid(lo, e); x, y, z = np.cos(E)*np.cos(L), np.cos(E)*np.sin(L), np.sin(E); a = math.radians(YAW); d = np.stack((x*math.cos(a)-y*math.sin(a), x*math.sin(a)+y*math.cos(a), z), -1); out = np.ones((H, W, 4), np.float32); best = np.stack([d @ np.array(f) for f, r, u in AX], -1).argmax(-1)
    for k, (f, r, u) in enumerate(AX): m = best == k; q = d[m]; den = q @ np.array(f); s = q @ np.array(r)/den; t = q @ np.array(u)/den; n = F[k].shape[0]; i = np.clip(((.5-t*.5)*n).astype(int), 0, n-1); j = np.clip(((.5+s*.5)*n).astype(int), 0, n-1); out[m, :3] = F[k][i, j]
    lum = out[..., :3].max(-1); near = np.median(np.stack([np.roll(lum, (dy, dx), (0, 1)) for dy in (-2, 0, 2) for dx in (-3, 0, 3)]), 0); hot = (lum > near*1.35+.05) & (lum < 40) & (lum > .3); out[hot, :3] *= (near/np.maximum(lum, 1e-4))[hot][:, None]  # single bright points on the plates, where the engine had no smoothing
    print("LOG surround", out[..., :3].max(), np.median(out[..., :3])); im = bpy.data.images.new("env", W, H, float_buffer=True); im.colorspace_settings.name = "Linear Rec.709"; im.pixels.foreach_set(np.clip(out, 0, 60).ravel()); im.pack(); return im
def world(path=None):
    w = bpy.data.worlds.new("yard"); SC.world = w; w.use_nodes = True; t = w.node_tree; t.nodes.clear(); o = t.nodes.new("ShaderNodeOutputWorld"); b = t.nodes.new("ShaderNodeBackground"); t.links.new(b.outputs[0], o.inputs[0])
    if path: e = t.nodes.new("ShaderNodeTexEnvironment"); e.image = surround(path); t.links.new(e.outputs[0], b.inputs[0]); return
    W, H = 1024, 512; el = (np.arange(H)+.5)/H*math.pi-math.pi/2; lo = (np.arange(W)+.5)/W*2*math.pi-math.pi; L, E = np.meshgrid(lo, el); d = np.stack((np.cos(E)*np.cos(L), -np.cos(E)*np.sin(L), np.sin(E)), -1); c = np.zeros((H, W, 4), np.float32); c[..., 3] = 1; f = d[..., 2] < -.003; g = d/np.maximum(-d[..., 2:], .003)*.9; seam = (np.abs((g[..., 0]/2.1) % 1-.5) > .49) | (np.abs((g[..., 1]/2.1) % 1-.5) > .49); c[f, :3] = .55; c[f & seam, :3] = .06; ce = np.array((.93, .12, .20)); ce /= np.linalg.norm(ce); m = ((d @ ce) > math.cos(.42)) & ~f; c[m, :3] = .30
    im = bpy.data.images.new("env", W, H, float_buffer=True); im.pixels.foreach_set(c.ravel()); im.pack(); e = t.nodes.new("ShaderNodeTexEnvironment"); e.image = im; t.links.new(e.outputs[0], b.inputs[0])
def light():
    s = bpy.data.lights.new("Sun", "SUN"); s.energy = SUN; s.angle = math.radians(.6); s.color = (1, .97, .93); o = bpy.data.objects.new("Sun", s); o.rotation_euler = S_.to_track_quat("Z", "Y").to_euler(); SC.collection.objects.link(o)
def lens(off=0., fov=38., aim=AIM, shift=(0, 0)):
    c = bpy.data.objects.get("Lens") or bpy.data.objects.new("Lens", bpy.data.cameras.new("Lens")); c.name not in SC.collection.objects and SC.collection.objects.link(c); c.data.angle = math.radians(fov); c.data.clip_start = .05; c.location = EYE+V((0, off, 0)); c.rotation_euler = (aim-EYE).to_track_quat("-Z", "Y").to_euler(); c.data.shift_x, c.data.shift_y = shift; SC.camera = c; return c
def shoot(path, w, h, spp, fmt="PNG"):
    r = SC.render; r.engine = "CYCLES"; p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "METAL"; p.get_devices(); [setattr(d, "use", d.type == "METAL") for d in p.devices]; c = SC.cycles; c.device = "GPU"; c.samples = spp; c.use_adaptive_sampling = True; c.adaptive_threshold = .01; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.max_bounces = 40; c.transmission_bounces = 40; c.transparent_max_bounces = 64; c.volume_bounces = 6; c.glossy_bounces = 20; c.diffuse_bounces = 5; c.sample_clamp_indirect = 12; c.caustics_refractive = c.caustics_reflective = True; c.blur_glossy = .15; r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100; r.film_transparent = False; r.image_settings.file_format = fmt; SC.view_settings.view_transform = "Filmic" if fmt == "PNG" else "Raw"; SC.view_settings.look = "None"
    if fmt == "OPEN_EXR": r.image_settings.color_depth = "16"
    r.filepath = str(path); t = time.time(); bpy.ops.render.render(write_still=True); print("LOG", path, round(time.time()-t, 1), "s")
# ---------------------------------------------------------------- pictures for the engine
TILES, CELL = (4, 3), (1024, 704); FRAMES = TILES[0]*TILES[1]; FOOT = V((0, -.006, .146)); ICE_TAN = .152; BENCH_TAN, BENCH_PX = .554, (4096, 2048); BENCH_AIM = EYE+V((math.cos(math.radians(12)), 0, -math.sin(math.radians(12)))); MOST = 8.  # what counts as white: brighter than this is cut
def rail(k): return RAIL*(2*k/(FRAMES-1)-1)
def read(path): im = bpy.data.images.load(str(path)); w, h = im.size; a = np.empty(w*h*4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im); return a.reshape(h, w, 4)[::-1, :, :3].copy()  # top row first
def write(path, a): import subprocess; b = (np.clip(a/MOST, 0, 1)**(1/2.2)*255+.5).astype(np.uint8); subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{b.shape[1]}x{b.shape[0]}", "-i", "-", str(path)], input=b.tobytes(), check=True)
def spread(a, m, n=10):  # the ice's own colours carried a little past its outline, so that no edge of the game's coarser mesh picks up what stands behind
    a, m = a.copy(), m.copy()
    for _ in range(n):
        S, N = np.zeros_like(a), np.zeros(m.shape, np.float32)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)): r = np.roll(m, (dy, dx), (0, 1)); S += np.roll(a, (dy, dx), (0, 1))*r[..., None]; N += r
        new = ~m & (N > 0); a[new] = S[new]/N[new][..., None]; m |= new
    a[~m] = np.median(a[m], 0); return a
def outline(eye, w, h, tan):  # where a ray from the lens meets the ice first
    from mathutils.bvhtree import BVHTree
    b = bmesh.new(); b.from_mesh(bpy.data.objects["Ice"].data); T = BVHTree.FromBMesh(b); b.free(); f = (FOOT-EYE).normalized(); r = f.cross(V((0, 0, 1))).normalized(); u = r.cross(f); m = np.zeros((h, w), bool)
    for i in range(h):
        for j in range(w): m[i, j] = T.ray_cast(eye, f+r*(((j+.5)/w*2-1)*tan)+u*((1-(i+.5)/h*2)*tan*h/w))[0] is not None
    return m
def bake():
    spp = int(KW.get("spp", 512)); part = KW.get("part", "all"); tmp = pathlib.Path(KW["tmp"]); ice_ = bpy.data.objects["Ice"]; keep = ("Ice", "Cracks", "Bubbles", "Dust"); w, h = CELL
    if part in ("all", "bench"):
        for n in keep: bpy.data.objects[n].visible_camera = False
        c = lens(0, 2*math.degrees(math.atan(BENCH_TAN)), BENCH_AIM); shoot(tmp/"bench.exr", *BENCH_PX, max(64, spp//2), "OPEN_EXR"); write(OUT/"bench_light.png", read(tmp/"bench.exr"))
        for n in keep: bpy.data.objects[n].visible_camera = True
    if part in ("all", "ice"):
        a, z = int(KW.get("from", 0)), int(KW.get("to_", FRAMES))
        for k in range(a, z):
            c = lens(rail(k), 2*math.degrees(math.atan(ICE_TAN)), FOOT); c.location = EYE+V((0, rail(k), 0)); shoot(tmp/f"ice{k:02d}.exr", w, h, spp, "OPEN_EXR"); m = outline(c.location, w, h, ICE_TAN); np.save(tmp/f"ice{k:02d}.npy", m); print("LOG outline", k, m.sum(), "border", m[0].any(), m[-1].any(), m[:, 0].any(), m[:, -1].any())
        if all((tmp/f"ice{k:02d}.npy").exists() for k in range(FRAMES)):
            A = np.zeros((h*TILES[1], w*TILES[0], 3), np.float32)
            for k in range(FRAMES): x, y = k % TILES[0]*w, k//TILES[0]*h; A[y:y+h, x:x+w] = spread(read(tmp/f"ice{k:02d}.exr"), np.load(tmp/f"ice{k:02d}.npy"))
            write(OUT/"ice_light.png", A); print("LOG atlas", A.shape, np.percentile(A, (1, 50, 99, 99.9)))
def ship():
    def out(objs, name, thin=None):
        dg = bpy.context.evaluated_depsgraph_get(); made = []
        for o in objs:
            me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); me.transform(o.matrix_world); q = bpy.data.objects.new("x", me); SC.collection.objects.link(q); n = len(me.polygons); want = thin.get(o.name, None) if thin else None
            if want and n > want: d = q.modifiers.new("d", "DECIMATE"); d.ratio = want/n; dg2 = bpy.context.evaluated_depsgraph_get(); m2 = bpy.data.meshes.new_from_object(q.evaluated_get(dg2)); q.modifiers.clear(); q.data = m2
            bm = bmesh.new(); bm.from_mesh(q.data); bmesh.ops.triangulate(bm, faces=bm.faces[:]); bmesh.ops.dissolve_degenerate(bm, dist=2e-5, edges=bm.edges[:]); bmesh.ops.triangulate(bm, faces=bm.faces[:]); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_area() < 1e-10], context="FACES"); bm.to_mesh(q.data); bm.free()
            q.data.materials.clear(); q.data.materials.append(M(name).m); q.data.polygons.foreach_set("material_index", [0]*len(q.data.polygons)); [q.data.color_attributes.remove(a) for a in list(q.data.color_attributes)]; made.append(q)
        [o.select_set(False) for o in bpy.data.objects]; [o.select_set(True) for o in made]; bpy.context.view_layer.objects.active = made[0]; len(made) > 1 and bpy.ops.object.join(); o = bpy.context.view_layer.objects.active; o.name = name; [o.data.uv_layers.remove(u) for u in list(o.data.uv_layers)]; o.data.uv_layers.new(name="UVMap"); bpy.ops.export_scene.fbx(filepath=str(OUT/f"SM_{name}.fbx"), use_selection=True, mesh_smooth_type="FACE", axis_forward="-Z", axis_up="Y", bake_anim=False, path_mode="STRIP"); print("LOG", name, len(o.data.polygons), tuple(round(q, 3) for q in o.dimensions)); bpy.data.objects.remove(o)
    out([bpy.data.objects["Ice"]], "Ice", {"Ice": 26000}); X = .10; box("Plate", (X, 0, -TOP[2]/2), TOP, M("Bench").m, .0022)
    out([o for o in bpy.data.objects if o.type in ("MESH", "CURVE") and o.name.split(".")[0] in ("Plate", "Apron", "Leg", "Shelf", "Pin", "Saw", "Grip", "Tang", "Glove_l", "Glove_r")], "Bench", {"Glove_l": 6000, "Glove_r": 6000, "Grip": 1500})
    import json; f = (FOOT-EYE).normalized(); r = f.cross(V((0, 0, 1))).normalized(); g = (BENCH_AIM-EYE).normalized(); q = g.cross(V((0, 0, 1))).normalized(); json.dump(dict(eye=EYE[:], rail=RAIL, tiles=TILES, most=MOST, ice=dict(f=f[:], r=r[:], u=r.cross(f)[:], tx=ICE_TAN, ty=ICE_TAN*CELL[1]/CELL[0]), bench=dict(f=g[:], r=q[:], u=q.cross(g)[:], tx=BENCH_TAN, ty=BENCH_TAN*BENCH_PX[1]/BENCH_PX[0])), open(OUT/"claim.json", "w"), indent=1)
def build():
    [bpy.data.objects.remove(o) for o in list(bpy.data.objects)]; vox = float(KW.get("vox", .0016)); D, lo, vox = field(vox); b = lod(D, lo, vox, "Ice"); kinds(b); b.data.materials.append(ice()); cracks(D, lo, vox, air("crack", .52)); bubbles(D, lo, vox, air()); dust(D, lo, vox, rock()); near = footprint(b); picture("rime", np.clip(1-near/.085, 0, 1)**1.5); picture("caustic", sunlight(b)); table(); swarf(near); stops(); saw(); gloves(); world(KW.get("env")); light(); lens(); bpy.ops.wm.save_as_mainfile(filepath=BLEND)
def main():
    if DO == "build": build()
    else: bpy.ops.wm.open_mainfile(filepath=BLEND); globals()["SC"] = bpy.context.scene
    for n in KW.get("hide", "").split(","): n and setattr(bpy.data.objects[n], "hide_render", True)
    if DO in ("build", "look"): lens(fov=float(KW.get("fov", 38)), aim=V((0, float(KW.get("ay", 0)), float(KW.get("az", .18))))); shoot(KW.get("to", "/tmp/claim.png"), int(KW.get("w", 1280)), int(KW.get("h", 720)), int(KW.get("spp", 64)))
    if DO == "bake": bake()
    if DO == "export": ship()
