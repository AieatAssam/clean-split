"""What is behind the glass, and the finishing touches every boat shares: a suited pilot strapped into a real seat, a dash, stitched blankets, stencils.
Read by wren.py after its builders; Heron, Auk, Tern and Pelican get it through her. Nothing here runs by itself."""
from mathutils import noise as mnoise
from mathutils.bvhtree import BVHTree
X_, Y_, Z_ = V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1))
# ---------------------------------------------------------------- lettering, set in the game's own typeface
_font = None
def label(text, at, n, up, size, m=None, align="CENTER", lift=.004):
    """Stencil on a flat face: at is the middle of the line, n points away from the hull, up is where the top of the letters is. Drawn as real shapes, so it stays sharp."""
    global _font
    if _font is None: _font = bpy.data.fonts.load(str(ROOT/"Game/Content/Fonts/Barlow-Medium.ttf"))
    c = bpy.data.curves.new("t", "FONT"); c.body = text; c.font = _font; c.size = size; c.align_x = align; c.align_y = "CENTER"; c.resolution_u = 2; c.space_character = 1.06; c.space_line = .92
    t = bpy.data.objects.new("t", c); sc.collection.objects.link(t); bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(t.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(t); me.materials.clear(); me.materials.append(m or INK)
    n, up = V(n).normalized(), V(up); x = up.cross(n).normalized(); y = n.cross(x); M = Matrix((x, y, n)).transposed().to_4x4(); M.translation = V(at)+n*lift; o = bpy.data.objects.new("label", me); sc.collection.objects.link(o); o.matrix_world = M; return o
def onto(text, at, d, up, size, m=None, lift=.008):
    """Stencil on whatever is met first from `at` in the direction d."""
    bpy.context.view_layer.update(); dg_ = bpy.context.evaluated_depsgraph_get(); d = V(d).normalized(); t = d.cross(V(up)).normalized(); H = [(((p-V(at)).dot(d)), p, n) for ok, p, n, *_ in (sc.ray_cast(dg_, V(at)+t*e, d) for e in (0, .13, -.13)) if ok]; _, p, n = min(H, key=lambda h: h[0]); p = V(at)+d*((p-V(at)).dot(n)/d.dot(n))  # three looks, as the middle one may go down a seam
    n = n if n.dot(V(d)) < 0 else -n; up = V(up); return label(text, p, n, up-n*up.dot(n), size, m, "CENTER", lift)
def name(text, x, z, size, m, sub=.30, reach=9):
    """The boat's name on both sides, and under it where she is from."""
    for s in (-1, 1): onto(text, (x, s*reach, z), (0, -s, 0), Z_, size, m, .012); onto("CERES  YARD 3", (x, s*reach, z-size*.5-sub*.42), (0, -s, 0), Z_, size*.24, m, .010)
def on_quad(q, u, v): return q[0].lerp(q[1], u).lerp(q[3].lerp(q[2], u), v)
# ---------------------------------------------------------------- soft goods
def _soft(name, P, m):  # a grid of points as one smooth sheet
    bm = bmesh.new(); g = [[bm.verts.new(p) for p in r] for r in P]
    for a, b in zip(g, g[1:]):
        for j in range(len(a)-1): bm.faces.new((a[j], b[j], b[j+1], a[j+1]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(m); me.shade_smooth(); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); tone(me); return o
def quilt(a, b, p, puff, seed):  # height over the sheet: a thin stack of foil and cloth, held flat by its thread. Some cells lie slack, some tight, and creases run from tie to tie
    ca, cb = math.floor(a), math.floor(b); h = mnoise.noise(V((ca*3.7+.31, cb*5.3+.17, seed*1.9+.4))); s = lambda t: min(1, 3.4*abs(math.sin(math.pi*t))); f = s(a)*s(b); f = f*(2-f)*.55+.45*f
    k = 1-abs(mnoise.noise(V((p.x*3.1+p.y*4.0, p.y*2.3-p.z*3.6+seed, p.z*2.9+p.x*2.2)))*2.2); return puff*(f*(.52+1.15*h)+.42*max(0, k)**5*f+.75*mnoise.noise(p*2.1+V((seed, 0, 0))))
def blanket(q, m=None, pitch=.17, puff=.010, res=None, binding=True, seed=0, lift=.004):
    """Stitched insulation blanket over a flat four-cornered face: quilted, bound with tape, tied down at the corners. q winds so that its cross product points outward."""
    q = [V(p) for p in q]; n = (q[1]-q[0]).cross(q[3]-q[0]).normalized(); L0, L1 = (q[1]-q[0]).length, (q[3]-q[0]).length; nu, nv = max(1, round(L0/pitch)), max(1, round(L1/pitch)); r = res or 4; m = m or BLANKET
    P = []
    for i in range(nu*r+1):
        u = i/(nu*r); row = []
        for j in range(nv*r+1): v = j/(nv*r); p = on_quad(q, u, v); row.append(p+n*(lift+(0 if i in (0, nu*r) or j in (0, nv*r) else quilt(u*nu, v*nv, p, puff, seed))))
        P.append(row)
    _soft("blanket", P, m)
    if binding:
        for a, b in zip(q, q[1:]+q[:1]): d = (b-a).normalized(); beam("binding", a+n*(lift+.004), b+n*(lift+.004), .034, .012, TAPE, .004, n.cross(d) if False else n)
        bolts([on_quad(q, u, v)+n*(lift+.012) for u in ([0+.02/L0, 1-.02/L0]+[k/nu for k in range(1, nu)]) for v in (.02/L1, 1-.02/L1)], n, .011)
    return n
def wrap(c, s, m=None, pitch=.30, puff=.013, seed=0, skip=(), strap=True):
    """Equipment box in a sewn cover: rounded where the cloth goes over the edge, quilted, held by two webbing straps."""
    c, s = V(c), V(s); pitch *= .66; res = 3 if max(s) > 1.4 else 4
    for ax in range(3):
        for sg in (-1, 1):
            if (ax, sg) in skip: continue
            n = V((0, 0, 0)); n[ax] = sg; a, b = (ax+1) % 3, (ax+2) % 3; h = s/2; na, nb = max(1, round(s[a]/pitch)), max(1, round(s[b]/pitch)); r = res; P = []
            for i in range(na*r+1):
                row = []
                for j in range(nb*r+1):
                    u, v = i/(na*r), j/(nb*r); p = V((0, 0, 0)); p[ax] = sg*h[ax]; p[a] = (u*2-1)*h[a]; p[b] = (v*2-1)*h[b]; e = min(.06, min(s)*.13); q = V([max(-h[k]+e, min(h[k]-e, p[k])) for k in range(3)]); d = (p-q); d = d.normalized() if d.length > 1e-6 else n; ed = min(u, 1-u)*s[a] < 1e-4 or min(v, 1-v)*s[b] < 1e-4
                    row.append(c+q+d*(e+(.35*puff if ed else quilt(u*na, v*nb, p, puff, seed+ax*3+sg)*(1-.9*sum(math.exp(-((p.x-d_*s.x)/.05)**2) for d_ in (-.28, .28) if strap))))) 
                P.append(row if sg > 0 else row)
            if sg < 0: P = P[::-1]
            _soft("blanket", P, m or BLANKET)
    if strap:
        for d in (-.28, .28): x = c.x+d*s.x; y0, z0 = s.y/2+puff*.45, s.z/2+puff*.45; pts = [(x, c.y-y0, c.z-z0*.9), (x, c.y-y0, c.z+z0*.9), (x, c.y-y0*.9, c.z+z0), (x, c.y+y0*.9, c.z+z0), (x, c.y+y0, c.z+z0*.9), (x, c.y+y0, c.z-z0*.9), (x, c.y+y0*.9, c.z-z0), (x, c.y-y0*.9, c.z-z0)]; ribbon([V(p) for p in pts+pts[:1]], [V((0, V(p).y-c.y, V(p).z-c.z)).normalized() for p in pts+pts[:1]], .048, STRAP, taut=False); box("buckle", (x, c.y+math.copysign(y0+.006, -1), c.z+.1), (.062, .016, .075), ALU, .004)
    for sx in (-1, 1):  # tied down at its lower corners: a sewn tab, an eyelet, a cord to the frame
        for sy in (-1, 1): p = c+V((sx*(s.x/2-.07), sy*(s.y/2+puff*.6), -s.z/2+.07)); box("tie_tab", p, (.055, .008, .095), STRAP, .002); lathe("eyelet", [(0, .014), (.004, .014), (.005, .007), (0, .006)], ALU, 12, V((0, sy, 0)), p+V((0, sy*.004, -.024))); c2 = p+V((sx*.012, -sy*.01, -.10)); rod("tie_cord", p+V((0, sy*.006, -.024)), c2, .0045, STRAP, seg=5)
def ribbon(pts, ns, w, m, t=.004, taut=True):  # taut: pulled straight over the hollows. Not for a strap that turns round corners
    """Flat webbing through points, lying on the surface whose normals are ns."""
    q = np.array([tuple(p) for p in pts]); k = np.array([tuple(n) for n in ns]); q0 = q.copy(); av = lambda a: np.vstack((a[:1], a[:-2]*.25+a[1:-1]*.5+a[2:]*.25, a[-1:]))
    for _ in range(24 if taut else 0): k = av(k); k /= np.linalg.norm(k, axis=1, keepdims=True)+1e-9
    for _ in range(12 if taut else 0): q = av(q); q += k*np.maximum(((q0-q)*k).sum(1), 0)[:, None]*.8  # webbing under load: straight over the hollows, resting on the high points
    q = av(av(q))+k*.002 if taut else q; pts = [V(p) for p in q]; ns = [V(n) for n in k]
    bm = bmesh.new(); prev = None; CS = ((-1, -.5*t), (-1, .6*t), (-.93, t), (.93, t), (1, .6*t), (1, -.5*t))
    for i, (p, n) in enumerate(zip(pts, ns)):
        d = (pts[min(i+1, len(pts)-1)]-pts[max(i-1, 0)]).normalized(); n = (n-d*n.dot(d)).normalized(); x = d.cross(n); cur = [bm.verts.new(p+x*w/2*i_+n*j_) for i_, j_ in CS]
        if prev: [bm.faces.new((prev[k_], cur[k_], cur[(k_+1) % 6], prev[(k_+1) % 6])) for k_ in range(6)]
        prev = cur
    o = add("webbing", bm, m, 0, True); o.data.set_sharp_from_angle(angle=math.radians(40)); return o
# ---------------------------------------------------------------- the pilot: one suit, drawn over limbs, creased where it bends
_pilot = None
def _suit():
    """Seated, hips at the origin, facing -X. Limbs are swept as tapered capsules, fused into one skin, then creased at every joint."""
    J = lambda s: dict(hip=V((-.03, s*.095, .03)), knee=V((-.47, s*.165, .115)), ank=V((-.575, s*.165, -.30)), toe=V((-.79, s*.185, -.375)), sho=V((.015, s*.205, .475)), elb=V((-.135, s*.285, .235)), wri=V((-.385, s*.235, .20)))
    seg = []  # a, b, radius a, radius b, how much it creases, part
    for s in (-1, 1): j = J(s); seg += [(j["hip"], j["knee"], .108, .083, 1, "cloth"), (j["knee"], j["ank"]+V((0, 0, .06)), .084, .068, 1, "cloth"), (j["ank"]+V((0, 0, .10)), j["ank"], .073, .066, .3, "boot"), (j["ank"]+V((.03, 0, -.045)), j["toe"], .062, .048, .25, "boot"), (j["sho"], j["elb"], .083, .066, 1, "cloth"), (j["elb"], j["wri"]+(j["elb"]-j["wri"]).normalized()*.05, .068, .050, 1, "cloth")]
    seg += [(V((.0, 0, .04)), V((.005, 0, .22)), .150, .142, .55, "cloth"), (V((.005, 0, .22)), V((.0, 0, .43)), .145, .150, .5, "cloth"), (V((.02, -.13, .42)), V((.02, .13, .42)), .118, .118, .3, "cloth"), (V((.03, -.10, .02)), V((.03, .10, .02)), .118, .118, .4, "cloth"), (V((.0, 0, .48)), V((-.01, 0, .56)), .105, .10, .2, "cloth")]
    bm = bmesh.new()
    for a, b, r0, r1, _, _ in seg:
        g = bmesh.ops.create_cone(bm, cap_ends=True, segments=28, radius1=r0, radius2=r1, depth=(b-a).length)["verts"]; bmesh.ops.transform(bm, matrix=Matrix.Translation((a+b)/2)@(b-a).to_track_quat("Z", "Y").to_matrix().to_4x4(), verts=g)
        for p, r in ((a, r0), (b, r1)): g = bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=16, radius=r)["verts"]; bmesh.ops.translate(bm, vec=p, verts=g)
    me = bpy.data.meshes.new("suit"); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new("suit", me); sc.collection.objects.link(o); vl = bpy.context.view_layer
    def ap(kind, **k):
        m = o.modifiers.new("m", kind); [setattr(m, a, b) for a, b in k.items()]; me2 = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = me2
    ap("REMESH", mode="VOXEL", voxel_size=.0095); ap("SMOOTH", factor=.5, iterations=9); me = o.data; co = [v.co.copy() for v in me.vertices]; no = [v.normal.copy() for v in me.vertices]; part = []
    for v, p, n in zip(me.vertices, co, no):
        best = None
        for k, (a, b, r0, r1, cr, pt) in enumerate(seg):
            d = b-a; L = d.length; t = max(0, min(1, (p-a).dot(d)/L/L)); c = a+d*t; e = (p-c).length-(r0+(r1-r0)*t)
            if best is None or e < best[0]: best = (e, k, t, L, c, d/L)
        e, k, t, L, c, d = best; cr = seg[k][4]; part.append(seg[k][5]); u = d.orthogonal().normalized(); w = d.cross(u); r = p-c; an = math.atan2(r.dot(w), r.dot(u)); s = t*L; q = mnoise.noise(p*7+V((k*3., 0, 0))); q2 = mnoise.noise(p*17+V((0, k*5., 0)))
        near = math.exp(-(s/.085)**2)+math.exp(-((L-s)/.085)**2); ph = s/.052+1.1*math.sin(an+k)+1.7*q; f = 1-abs(math.sin(math.pi*ph)); amp = cr*(.0045+.0095*min(1, near)); long = .0035*cr*math.sin(an*3+2.5*q+s*9); v.co = p+n*(amp*(f**1.6-.42)*(1+.8*q)+long+.0022*cr*q2)
    me.update(); mats = [SUIT, BOOT]; me.materials.clear(); [me.materials.append(m) for m in mats]; pf = [1 if sum(part[i] == "boot" for i in p.vertices) > 1 else 0 for p in me.polygons]; me.polygons.foreach_set("material_index", pf); ap("DECIMATE", ratio=.17); o.data.shade_smooth(); tone(o.data); return o, J
def pilot(at, k=1.):
    """Put the pilot in a seat: at is the point between the hips."""
    had = set(sc.objects); o, J = _suit(); bvh = BVHTree.FromObject(o, bpy.context.evaluated_depsgraph_get())
    H = V((-.035, 0, .735))  # helmet: hard shell, dark gold sun visor pulled down, a lip where it meets the shell
    def dome(r, a0, a1, m, sx=1., name="helmet", seg=44, tilt=.12, sq=(1, .94, 1.04)):  # a cap of a ball round the -X axis
        ax = V((-math.cos(tilt), 0, -math.sin(tilt))); u = V((0, 1, 0)); w = ax.cross(u); bm = bmesh.new(); R = []
        for i in range(17): p = a0+(a1-a0)*i/16; R.append([bm.verts.new(H+V([c*s for c, s in zip((ax*math.cos(p)+(u*math.cos(t)*1.04+w*math.sin(t)*.90 if name == "visor" else u*math.cos(t)+w*math.sin(t))*math.sin(p))*r, sq)])) for t in np.linspace(0, 2*math.pi, seg, endpoint=False)])
        for a, b in zip(R, R[1:]): [bm.faces.new((a[j], a[(j+1) % seg], b[(j+1) % seg], b[j])) for j in range(seg)]
        return add(name, bm, m, 0, True)
    dome(.170, .98, math.pi-.02, HELMET); dome(.163, .01, 1.12, VISOR, name="visor"); dome(.174, .97, 1.05, BOOT, name="helmet_lip")
    for s in (-1, 1): c = H+V((.0, s*.158, -.01)); lathe("visor_pivot", [(-.012, .042), (.012, .042), (.018, .032), (.018, 0)], GREY, 28, V((0, s, 0)), c)
    lathe("neck_seal", [(-.030, .128), (-.030, .142), (.022, .142), (.028, .134), (.028, .12)], ALU, 48, V((-.10, 0, 1)).normalized(), V((-.015, 0, .583))); lathe("neck_dam", [(-.045, .13), (-.03, .150), (-.012, .150), (.0, .14)], BOOT, 40, V((-.10, 0, 1)).normalized(), V((-.012, 0, .560)))
    for s in (-1, 1):  # gloves round the two hand controllers
        j = J(s); w = j["wri"]; f = (w-j["elb"]).normalized(); lathe("wrist_ring", [(-.022, .046), (-.022, .058), (.012, .058), (.018, .052), (.018, .044)], ALU, 32, f, w-f*.045); palm = w+f*.045+V((0, 0, .012)); grip = palm+f*.052+V((0, 0, .01))
        bm = bmesh.new()
        def cap(a, b, r0, r1): g = bmesh.ops.create_cone(bm, cap_ends=True, segments=14, radius1=r0, radius2=r1, depth=(b-a).length)["verts"]; bmesh.ops.transform(bm, matrix=Matrix.Translation((a+b)/2)@(b-a).to_track_quat("Z", "Y").to_matrix().to_4x4(), verts=g); [bmesh.ops.translate(bm, vec=p, verts=bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=8, radius=r)["verts"]) for p, r in ((a, r0), (b, r1))]
        cap(w-f*.04, palm, .040, .043); cap(palm+V((0, 0, .02)), palm+V((0, 0, -.02)), .037, .034); side = f.cross(V((0, 0, 1))).normalized()*-s
        for i in range(4): z = .036-.024*i; b0 = palm+f*.028+V((0, 0, z))+side*.022; b1 = b0+f*.044+side*.006; b2 = b1+f*.012-side*.040; b3 = b2-f*.030-side*.014; cap(b0, b1, .0148, .0140); cap(b1, b2, .0140, .0135); cap(b2, b3, .0135, .012)
        cap(palm+V((0, 0, .03))-side*.02, grip+V((0, 0, .052))-side*.028, .017, .0145)
        me = bpy.data.meshes.new("glove"); bm.to_mesh(me); bm.free(); g = bpy.data.objects.new("glove", me); sc.collection.objects.link(g); [setattr(g.modifiers.new("r", "REMESH"), "voxel_size", .0062)]; g.modifiers["r"].mode = "VOXEL"; z = g.modifiers.new("s", "SMOOTH"); z.iterations = 4; z = g.modifiers.new("d", "DECIMATE"); z.ratio = .22; m2 = bpy.data.meshes.new_from_object(g.evaluated_get(bpy.context.evaluated_depsgraph_get())); g.modifiers.clear(); g.data = m2; m2.materials.clear(); m2.materials.append(BOOT); m2.shade_smooth(); tone(m2)
        rod("stick", grip+V((0, 0, -.16)), grip+V((0, 0, .062)), .014, DARK, .019, 16); rod("stick_boot", grip+V((0, 0, -.20)), grip+V((0, 0, -.12)), .045, BOOT, .02, 20)
    lay = lambda pts, lift=.004: [(lambda h: (h[0]+h[1]*lift, h[1]))(bvh.find_nearest(V(p))) for p in pts]
    def dense(pts, n=9): return [V(a).lerp(V(b), i/n) for a, b in zip(pts, pts[1:]) for i in range(n)]+[V(pts[-1])]
    buckle = V((-.19, 0, .17))
    for s in (-1, 1):  # five straps to one buckle
        for pts in ([(.13, s*.10, .60), (.0, s*.115, .62), (-.12, s*.10, .50), (-.19, s*.06, .34), (-.20, s*.012, .19)], [(.10, s*.20, .06), (.0, s*.19, .12), (-.12, s*.12, .15), (-.19, s*.015, .165)]): h = lay(dense(pts)); ribbon([p for p, _ in h], [n for _, n in h], .046, STRAP)
    h = lay(dense([(-.19, 0, .16), (-.17, 0, .08), (-.10, 0, -.03)])); ribbon([p for p, _ in h], [n for _, n in h], .040, STRAP); b, n = lay([buckle], .008)[0]; lathe("buckle", [(0, .036), (.012, .036), (.018, .028), (.018, 0)], ALU, 24, n, b)
    b, n = lay([(-.22, .075, .37)], .004)[0]; o2 = box("suit_panel", b+n*.012, (.028, .085, .10), GREY, .008); o2.rotation_euler = n.to_track_quat("X", "Z").to_euler(); hose("suit_hose", [b+n*.02+V((0, 0, -.05)), b+n*.07+V((0, .03, -.12)), V((-.16, .24, .10)), V((-.02, .27, .02)), V((.16, .26, -.02))], .013, CABLE); hose("comm_lead", [V((-.10, -.12, .60)), V((-.17, -.15, .52)), V((-.10, -.24, .36)), V((.05, -.24, .22)), V((.15, -.22, .15))], .006, CABLE)
    for s in (-1, 1):  # colour bands, so you can tell who is who in a suit
        j = J(s); d = (j["elb"]-j["sho"]).normalized(); c = j["sho"].lerp(j["elb"], .46); u = d.orthogonal().normalized(); w = d.cross(u); N_ = 56; R_ = np.full((5, N_), .055)
        for a in range(5):
            for b in range(N_): t = 2*math.pi*b/N_; o = c+d*(a-2)*.009; h = bvh.ray_cast(o, u*math.cos(t)+w*math.sin(t), .13); R_[a, b] = h[3] if h[0] is not None else np.nan
        R_ = np.where(np.isnan(R_), np.nanmedian(R_), R_); m_ = np.median(R_); R_ = np.clip(R_, m_*.85, m_*1.18).max(0)
        for _ in range(14): R_ = np.maximum(R_*.6+(np.roll(R_, 1)+np.roll(R_, -1)+np.roll(R_, 2)+np.roll(R_, -2))*.1, R_-.0012)
        bm = bmesh.new(); L_ = [[bm.verts.new(c+d*z+(u*math.cos(2*math.pi*b/N_)+w*math.sin(2*math.pi*b/N_))*(R_[b]+q)) for b in range(N_)] for z, q in ((-.0195, -.004), (-.019, .0025), (-.016, .0045), (0, .0052), (.016, .0045), (.019, .0025), (.0195, -.004))]  # sewn-on band: rolled at both edges, lying on the high points of the sleeve
        for a, b_ in zip(L_, L_[1:]): [bm.faces.new((a[k], a[(k+1) % N_], b_[(k+1) % N_], b_[k])) for k in range(N_)]
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); add("arm_band_cloth", bm, ORANGE, 0, True)
    for q in sc.objects:
        if q not in had: q.matrix_world = Matrix.Translation(at)@Matrix.Scale(k, 4)@q.matrix_world
def seat(at, floor):
    """Tube frame, moulded shell, three pads and a headrest. at: between the hips of whoever sits there."""
    at = V(at); P = lambda x, y, z: at+V((x, y, z)); back = V((.21, 0, .98)).normalized()
    for s in (-1, 1): hose("seat_tube", [P(-.42, s*.23, -.115), P(-.10, s*.235, -.125), P(.13, s*.235, -.12), P(.20, s*.235, .02), P(.25, s*.225, .40), P(.30, s*.20, .74), P(.31, s*.12, .82), P(.31, 0, .83)], .017, ALU); [rod("seat_leg", P(x, s*.235, -.12), V((at.x+x*1.25, at.y+s*.20, floor)), .016, ALU, seg=12) for x in (-.34, .12)]
    def pad_(c, sz, rot, seed):  # upholstery: a soft block with two seams across it
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=11, use_grid_fill=True); e = Matrix.Rotation(rot, 3, "Y")
        for v in bm.verts:
            p = v.co*2; q = V([math.copysign(abs(c_)**1, c_) for c_ in p]); r = max(abs(q.x), abs(q.y), abs(q.z)); l = (abs(q.x)**7+abs(q.y)**7+abs(q.z)**7)**(1/7); q = q*(r/l); seam = 1-.16*math.exp(-((abs(q.z if sz[2] > sz[0] else q.x)-.36)/.035)**2); w = V((q.x*sz[0]/2, q.y*sz[1]/2, q.z*sz[2]/2)); t = 0 if sz[0] < sz[2] else 2; w[t] *= seam*(1+.05*mnoise.noise(w*9+V((seed, 0, 0)))); v.co = e@w
        o = add("seat_pad", bm, PADDING, 0, True); o.location = c
    pad_(P(-.13, 0, -.130), (.58, .43, .095), .06, 1); pad_(P(.215, 0, .30), (.095, .43, .66), .11, 2); pad_(P(.215, 0, .745), (.085, .27, .20), .11, 3); o = box("seat_shell", P(.268, 0, .33), (.018, .45, .82), GREY, .006, (0, .11, 0))
    for s in (-1, 1): box("bolster", P(.17, s*.235, .27), (.16, .035, .40), GREY, .014, (0, .11, 0)); box("arm_box", P(-.32, s*.27, -.03), (.34, .085, .075), GREY, .018)
def screen(c, w, h, kind, tilt):
    """Display in a bezel. The figures on it are thin lit strokes, as on a real one seen from outside."""
    M = Matrix.Translation(c)@Matrix.Rotation(tilt, 4, "Y"); q = lambda y, z, dy, dz, m=LAMP, t=.002: setattr(box("readout", (0, 0, 0), (t, dy, dz), m, 0), "matrix_world", M@Matrix.Translation((.012, y, z)))
    o = box("bezel", (0, 0, 0), (.022, w, h), DARK, .006); o.matrix_world = M; e = .0028
    if kind == 0:  # attitude: horizon, ladder, a ring of ticks
        q(0, 0, w*.52, e); [q(0, z*h*.11, w*(.16 if z % 2 else .24), e) for z in (-3, -2, -1, 1, 2, 3)]; [q(math.cos(t)*h*.41, math.sin(t)*h*.41, .008, e) for t in np.linspace(0, 2*math.pi, 24, endpoint=False)]; [q(s*w*.42, 0, e, h*.62) for s in (-1, 1)]
    elif kind == 1:  # tank levels and a table
        for i in range(5): f = (.72, .64, .81, .38, .55)[i]; q(-w*.38+i*w*.095, -h*.30+f*h*.29, .010, f*h*.58)
        for i in range(7): [q(w*(.12+.12*k)+.004*((i*7+k*3) % 3), h*(.34-.105*i), w*(.05+.02*((i+k) % 3)), e*1.2) for k in range(3)]
    else:  # the arm's camera as a frame, and lines of text
        [q(0, s*h*.36, w*.80, e) for s in (-1, 1)]; [q(s*w*.40, 0, e, h*.72) for s in (-1, 1)]; q(0, 0, .03, e); q(0, 0, e, .03); [q(-w*.22+.01*(i % 2), h*(.27-.06*i), w*(.22+.05*(i % 3)), e) for i in range(3)]
def cabin(x, floor, ys, wide, dash, eye=.0, crew=0, roof=None):
    """Fit out a cab. x: where the hips are, ys: the seats, wide: width of the dash, dash: its x and the height of its top edge. One pilot, in seat number crew."""
    dx, dz = dash; hip = floor+.46
    for y in ys: seat((x, y, hip), floor)
    if not (ROOT/"assets/game/gunnel/SM_PilotSeated.fbx").exists(): pilot(V((x-.005, ys[crew], hip+.015)))  # else the game seats its own figure (Glass.cpp), and the cab is baked empty
    box("dash_top", (dx+.07, 0, dz-.012), (.30, wide, .022), PADDING, .010, (0, .10, 0)); box("dash_face", (dx+.185, 0, dz-.17), (.022, wide*.98, .30), GREY, .008, (0, -.38, 0))  # a cloth-topped shelf that keeps the sun off the displays
    for z in (-.05, -.36): rod("dash_tube", (dx+.04, -wide*.47, dz+z), (dx+.04, wide*.47, dz+z), .016, ALU, seg=14)
    n = max(3, int(wide/.46)); w = wide*.94/n
    for i in range(n):  # each display is a box of its own: fins and a plug at the back, a lead down to the loom
        y = (i-(n-1)/2)*w; screen(V((dx+.206, y, dz-.150)), w*.86, .205, i % 3, -.38); box("display_box", (dx+.115, y, dz-.185), (.11, w*.74, .21), DARK, .008, (0, -.38, 0)); [box("display_fin", (dx+.048, y+w*.066*k, dz-.190), (.028, .005, .18), ALU, 0, (0, -.38, 0)) for k in range(-4, 3)]
        rod("plug", (dx+.075, y+w*.28, dz-.26), (dx+.015, y+w*.28, dz-.285), .015, ALU, seg=12); hose("lead", [(dx+.02, y+w*.28, dz-.28), (dx-.03, y+w*.27, dz-.33), (dx+.01, y+w*.10, dz-.39), (dx+.04, y-w*.25, dz-.385)], .0075, CABLE)
    hose("loom", [(dx+.03, -wide*.45, dz-.385), (dx+.045, -wide*.2, dz-.40), (dx+.035, wide*.1, dz-.392), (dx+.045, wide*.45, dz-.385)], .019, CABLE)
    for i in range(int(wide/.045)):  # guarded switches in a row, two lit
        y = -wide*.46+i*.045; box("switch", (dx+.274, y, dz-.282), (.028, .008, .008), ALU, 0)
        if i % 9 == 4: box("switch_lamp", (dx+.262, y+.020, dz-.284), (.004, .009, .009), LAMP, 0)
    for s in (-1, 1): beam("dash_leg", (dx+.02, s*wide*.36, floor), (dx+.02, s*wide*.36, dz-.36), .07, .10, GREY, .012, X_); at = lambda f: s*(min(wide*f, abs(ys[crew])-.30) if abs(ys[crew]) > .3 else wide*f); hose("dash_loom", [(dx+.06, at(.22), dz-.38), (dx+.10, at(.24), dz-.55), (dx+.05, at(.33), floor+.12), (dx+.35, at(.40), floor+.05), (x+.6, at(.42), floor+.05)], .018, CABLE)  # inboard of the pilot's boots
    if roof:  # breaker panel overhead, with a thin strip light over it
        box("overhead", (x-.18, 0, roof-.05), (.55, min(.9, wide*.6), .07), GREY, .015); [box("breaker", (x-.38+.055*i, -.30+.05*j, roof-.092), (.016, .020, .018), DARK, 0) for i in range(8) for j in range(13)]; box("strip_light", (x+.13, 0, roof-.087), (.022, .42, .008), LAMP, .002)
    for nm, at, rot, en, sx, sy, col in (("cab_light_roof", (x+.13, 0, (roof or dz+1.35)-.10), (0, 0, 0), 5.5, .03, .42, (1, .86, .68)), ("cab_light_dash", (dx+.24, 0, dz-.135), (0, -math.pi/2-.38, 0), 1.6, .20, wide*.9, (.80, .90, 1))):  # baked into the cab by wren_game.py
        l = bpy.data.lights.new(nm, "AREA"); l.shape = "RECTANGLE"; l.size, l.size_y, l.energy, l.color = sx, sy, en, col; o = bpy.data.objects.new(nm, l); sc.collection.objects.link(o); o.location = at; o.rotation_euler = rot
def stow(x, y, z0, n=3, w=.92, d=.46):
    """Soft bags strapped into a tube rack against the wall at y."""
    yi = y-math.copysign(d*.5+.04, y); top = z0+.03+.48*n
    [wrap((x, y, z0+.27+.48*i), (w, d, .44), seed=int(i*9+y), pitch=.30, puff=.013) for i in range(n)]; [rod("rack", (x+e*w*.54, yi, z0), (x+e*w*.54, yi, top), .013, ALU, seg=10) for e in (-1, 1)]; [rod("rack", (x-w*.54, yi, z0+.03+.48*(i+1)), (x+w*.54, yi, z0+.03+.48*(i+1)), .011, ALU, seg=10) for i in range(n)]
def aft(x, z0, z1, w):
    """The wall behind the seats, seen through every window: closeout panels, a round hatch with a wheel, a cable tray, a bottle, a rail to hold."""
    zc, h = (z0+z1)/2, z1-z0; F = V((-1, 0, 0)); n = max(2, round(w/.8))
    for i in range(n):
        for j in (0, 1): c = V((x-.010, -w/2+w*(i+.5)/n, z0+h*(j+.5)/2)); box("closeout", c, (.020, w/n-.022, h/2-.022), GREY if (i+j) % 3 == 0 else LINER, .004); bolts([c+V((-.012, a*(w/n/2-.05), b*(h/4-.05))) for a in (-1, 1) for b in (-1, 1)], F, .009)
    a = V((x-.02, 0, zc-.06)); R = min(.50, h*.36); lathe("cab_hatch", [(0, R+.07), (.05, R+.07), (.06, R+.02), (.04, R), (.075, R-.03), (.095, R*.6), (.10, 0)], GREY, 44, F, a); bolts([a+F*.052+V((0, math.cos(t), math.sin(t)))*(R+.045) for t in np.linspace(0, 6.283, 16, endpoint=False)], F, .010)
    W_ = [a+F*.17+V((0, math.cos(t), math.sin(t)))*.15 for t in np.linspace(0, 6.283, 13)]; hose("hatch_wheel", W_, .013, YEL); rod("wheel_shaft", a+F*.08, a+F*.18, .022, ALU, seg=12); [rod("wheel_spoke", a+F*.17, a+F*.17+V((0, math.cos(t), math.sin(t)))*.142, .008, ALU, seg=8) for t in (.5, 2.6, 4.7)]
    y = w*.33; box("tray", (x-.045, y, zc), (.05, .15, h*.94), ALU, .006); [hose("tray_lead", [(x-.08, y+o, z0+.05), (x-.085, y+o*1.1, zc-.2), (x-.08, y+o*.8, zc+.3), (x-.08, y+o, z1-.05)], .011, CABLE) for o in (-.05, -.022, .006, .034, .058)]; [box("tray_strap", (x-.082, y, z0+h*t), (.022, .16, .03), STRAP, .003) for t in (.16, .39, .62, .85)]
    y = -w*.34; rod("fire_bottle", (x-.11, y, z0+.22), (x-.11, y, z0+.60), .062, ORANGE, seg=20); rod("bottle_valve", (x-.11, y, z0+.60), (x-.11, y, z0+.69), .022, ALU, seg=12); [box("bottle_clip", (x-.075, y, z0+t), (.14, .135, .03), DARK, .004) for t in (.31, .52)]; rail((x-.02, y, zc+.10), (x-.02, y, z1-.12), F)

# ---------------------------------------------------------------- what breaks up a big plain face: doors that open, plates that have been replaced, and what is written on them
def hatchway(at, d, up, w, h, text=None, m=None, latches=2):
    """A service door laid on whatever flat face is met first from `at` in the direction d: seam, plate, hinges on one side, quarter-turn latches on the other, screws round the edge."""
    bpy.context.view_layer.update(); ok, p, n, *_ = sc.ray_cast(bpy.context.evaluated_depsgraph_get(), V(at), V(d).normalized())
    if not ok: say("no face for a door at", at); return
    n = V(n).normalized(); n = n if n.dot(V(d)) < 0 else -n; up = V(up); up = (up-n*up.dot(n)).normalized(); x = up.cross(n).normalized(); R_ = tuple(Matrix((x, up, n)).transposed().to_euler()); at = lambda a, b, c=0: p+x*a+up*b+n*c
    box("door_seam", at(0, 0, .004), (w+.035, h+.035, .012), DARK, .002, R_); box("door", at(0, 0, .016), (w, h, .024), m or WHITE, .008, R_)
    for b in (-.30, .30): rod("door_hinge", at(-w/2-.012, b*h-.07, .026), at(-w/2-.012, b*h+.07, .026), .018, STEEL, seg=14)
    for i in range(latches): b = ((i+.5)/latches-.5)*h; box("door_latch", at(w/2-.07, b, .033), (.075, .045, .012), STEEL, .004, R_); rod("latch_turn", at(w/2-.07, b, .036), at(w/2-.07, b, .050), .016, DARK, seg=12)
    e = .035; k = max(2, round(w/.22)); bolts([at((i/(k-1)-.5)*(w-2*e), sg*(h/2-e), .029) for i in range(k) for sg in (-1, 1)], n, .009)
    if text: label(text, at(-.02, 0, .029), n, up, min(.075, w*.10), INK, "CENTER", .003)
def saddle(name, at, x0, x1, r, a0, a1, th, m, screws=True):
    """A curved plate on a drum that lies along X: from angle a0 to a1, measured from +Y towards +Z."""
    k = max(4, round((a1-a0)*r/.09)); bm = bmesh.new(); L = []
    for i in range(k+1): t = a0+(a1-a0)*i/k; c = V((0, math.cos(t), math.sin(t))); L.append([bm.verts.new(V(at)+X_*x+c*q) for x, q in ((x0, r-.004), (x0, r+th), (x1, r+th), (x1, r-.004))])
    for a, b in zip(L, L[1:]): [bm.faces.new((a[j], a[j+1], b[j+1], b[j])) for j in range(3)]
    bm.faces.new(L[0][::-1]); bm.faces.new(L[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); o = add(name, bm, m, .004, True); o.data.set_sharp_from_angle(angle=math.radians(35))
    if screws:
        for t in np.linspace(a0+.03/r, a1-.03/r, max(2, round((a1-a0)*r/.28))): c = V((0, math.cos(t), math.sin(t))); bolts([V(at)+X_*x+c*(r+th+.001) for x in (x0+.03, x1-.03)], c, .009)
