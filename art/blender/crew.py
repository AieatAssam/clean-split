"""The other people in the game: one skinned crew member in three levels of detail, cut from the suit in gunnel.py (its shapes, folds and maps), without what is only Gunnel's: her name, her knife, the panel on her wrist.
Two parts sit on bones of their own, so the game can put them away: "shade", the gold visor over a clear pane, and "packb", two spare bottles on the pack. The mask pictures say where the bands and the stripe go; the game gives them their colours.
blender -b --factory-startup -P art/blender/crew.py -- [masks] [mesh] [suit] [look=PREFIX]   Needs assets/game/gunnel/work.npz and the gunnel_*.png beside it."""
import pathlib, sys, numpy as np
_g = pathlib.Path(__file__).with_name("gunnel.py"); _s = _g.read_text(); _a = list(sys.argv); _o = [a for a in _a[_a.index("--")+1:]] if "--" in _a else []; sys.argv = ["x", "--"]
exec(compile(_s[:_s.index("def export(D)")].replace("pathlib.Path(__file__)", "pathlib.Path(%r)" % str(_g)), str(_g), "exec")); sys.argv = _a; DO = set(x for x in _o if "=" not in x); OPT = dict(x.split("=", 1) for x in _o if "=" in x)
from mathutils.bvhtree import BVHTree
NB0 = len(BONES); BONES += [("shade", "head", "shade"), ("packb", "chest", "packb")]; J["shade"] = ar(2.2, 0, 161); J["packb"] = ar(-20, 0, 124); BI = {b[0]: i for i, b in enumerate(BONES)}; REST = np.array([rest(b[0]) for b in BONES], F); MATS = ("M_Crew", "M_CrewHard", "M_CrewGlass")
def pieces(t, n):  # which loose piece each face belongs to
    p = np.arange(n)
    def f(i):
        while p[i] != i: p[i] = p[p[i]]; i = p[i]
        return i
    for a, b, c in t: ra, rb, rc = f(a), f(b), f(c); p[rb] = ra; p[rc] = ra
    return np.array([f(a) for a in t[:, 0]])
def parts():  # -> name: (v, t, uv, corner normals, weights, slot)
    nb = int(D["nb"]); v, t, uv, n, W = full(D); W = np.pad(W, ((0, 0), (0, 2))); pt = np.concatenate((D["part"], D["part"][D["part"] > 0])); R = {}
    def cut(v, t, uv, cn, W, s): i, q = np.unique(t, return_inverse=True); return v[i], q.reshape(-1, 3), uv, cn, W[i], s
    for k, m in (("cloth", 0), ("hand", 1), ("boot", 2)): g = pt == m; R[k] = cut(v, t[g], uv[g], n[t[g]], W, 0)
    hv, ht, mid, HW = D["hv"], D["ht"], D["mid"], np.pad(D["HW"], ((0, 0), (0, 2))); q = pieces(ht, len(hv)); own = lambda b: HW[ht, BI[b]].min(1) > .99; gone = buckles(D) | (mid == INK) | own("butt_r") | own("farm1_l"); g = ~gone & (mid != VISOR); he = own("head"); R["hard"] = cut(hv, ht[g & ~he], D["huv"][g & ~he], D["hn"][g & ~he], HW, 1); R["helmet"] = cut(hv, ht[g & he], D["huv"][g & he], D["hn"][g & he], HW, 1)
    g = mid == VISOR; vv, vt, _, vn, vw, _ = cut(hv, ht[g], D["huv"][g], D["hn"][g], HW, 2); vw = np.zeros_like(vw); vw[:, BI["shade"]] = 1; pw = np.zeros_like(vw); pw[:, BI["head"]] = 1; C = ar(1, 0, 162); pv = C+(vv-C)*ar(.955, .95, .95); P = pv[vt]; R["glass"] = (np.concatenate((vv, pv)), np.concatenate((vt, vt+len(vv))), np.concatenate((np.full((len(vt), 3, 2), -1, F), np.stack((P[..., 1]/26+.5, (P[..., 2]-149)/26), 2))), np.concatenate((vn, vn)), np.concatenate((vw, pw)), 2)
    K = Kit()  # two bottles of oxygen in a frame, behind the pack
    for y in (-7.6, 7.6):
        vq, f = lathe([(-20, .6), (-19.6, 2.6), (-18.2, 4.6), (-16, 5.5), (12, 5.5), (14.4, 4.6), (16, 2.6), (16.6, 1.5), (19, 1.5), (19.2, .3)], 20, (-28.0, y, 124)); K.add(vq, f, SHELL, "packb"); vq, f = lathe([(4, 5.55), (4, 5.75), (8, 5.75), (8, 5.55)], 20, (-28.0, y, 124), None, True); K.add(vq, f, ORANGE, "packb")
        for z in (111, 133): vq, f = lathe([(-.8, 5.5), (-.8, 6.0), (.8, 6.0), (.8, 5.5)], 20, (-28.0, y, z), None, True); K.add(vq, f, PLATE, "packb")
    for z in (111, 133): vq, f = rbox((-24, 0, z), (3.4, 18, 1.8), .3, 1); K.add(vq, f, PLATE, "packb")
    vq, f = rbox((-26.5, 0, 143.6), (5, 19, 2.6), .6, 2); K.add(vq, f, PLATE, "packb"); q = tube([(-26, 0, 144.8), (-24, 2, 147.6), (-19, 4, 147.4), (-15.5, 5, 144)], .7, 8, step=1.6); K.add(q[0], q[1], RUBBER, "packb")
    me = bpy.data.meshes.new("k"); vv = np.concatenate(K.v); me.from_pydata(vv.tolist(), [], K.f); at = me.attributes.new("mid", "INT", "FACE"); at.data.foreach_set("value", K.mid); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bmesh.ops.triangulate(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); me.shade_smooth(); me.set_sharp_from_angle(angle=.66); kt = np.array([p.vertices for p in me.polygons]); km = np.array([a.value for a in me.attributes["mid"].data]); cn = np.zeros(len(me.loops)*3, F); me.corner_normals.foreach_get("vector", cn)
    spot = {}  # one clean spot of each finish in her pictures
    for m in (SHELL, ORANGE, PLATE, RUBBER): i = np.nonzero(mid == m)[0]; a = np.abs(np.cross(D["huv"][i][:, 1]-D["huv"][i][:, 0], D["huv"][i][:, 2]-D["huv"][i][:, 0])); spot[m] = D["huv"][i[a.argmax()]].mean(0)
    kw = np.zeros((len(vv), len(BONES)), F); kw[:, BI["packb"]] = 1; R["bottles"] = (vv.astype(F), kt, np.stack([np.tile(spot[m], (3, 1)) for m in km]).astype(F), cn.reshape(-1, 3, 3), kw, 1); R = {k: reshaped(p) for k, p in R.items()}; return under(R)
def stout(v, W, leg=.21, arm=.17, trunk=.05):  # a working suit is thicker than hers: more round the limbs, a little round the trunk, all that sits on them carried along. Boots, gloves and helmet keep their size
    v = v.astype(F); d = np.zeros_like(v)
    for s in "lr":
        for line, own, k in ((("thigh", "shin", "foot"), ("thigh", "knee", "shin"), leg), (("uarm", "farm", "hand"), ("uarm", "uarmtw", "elbow", "farm", "farm1", "farm2"), arm)):
            w = W[:, [BI[f"{b}_{s}"] for b in own if f"{b}_{s}" in BI]].sum(1); best = np.full(len(v), 1e9, F); r = np.zeros_like(v); q = np.zeros(len(v), F)
            for i in range(2):
                A, B = REST[BI[f"{line[i]}_{s}"]], REST[BI[f"{line[i+1]}_{s}"]]; t = np.clip((v-A)@(B-A)/((B-A)@(B-A)), 0, 1); e = v-(A+t[:, None]*(B-A)); m = np.linalg.norm(e, axis=1); g = m < best; best[g] = m[g]; r[g] = e[g]; q[g] = i+t[g]
            r[:, 2] *= .3; f = k*w*ss(2.0, 1.72, q)*(ss(0, .25, q) if k == arm else 1); inner = (np.sign(v[:, 1]) != np.sign(r[:, 1])) & (k == leg); d[:, 0] += r[:, 0]*f; d[:, 1] += r[:, 1]*f*np.where(inner, .55, 1); d[:, 2] += r[:, 2]*f
    w = W[:, [BI[b] for b in ("pelvis", "spine1", "spine2", "chest")]].sum(1)*ss(138, 124, v[:, 2]); d[:, :2] += v[:, :2]*(trunk*w)[:, None]; return (v+d+torso(v, W)).astype(F)
def reshaped(p): v, t, uv, cn, W, s = p; w = stout(v, W); return w, t, uv, turned(v, w, t, cn), W, s
def under(R):  # what lies on the cloth presses it in, or the cloth comes through once there are fewer triangles
    h = R["hard"]; tree = BVHTree.FromPolygons([V(x) for x in h[0]], [tuple(int(k) for k in x) for x in h[1]]); v, t, uv, cn, W, s = R["cloth"]; n = np.zeros_like(v); [np.add.at(n, t[:, k], cn[:, k]) for k in range(3)]; n = unit(n); d = np.zeros(len(v), F)
    for i in range(len(v)):
        if tree.ray_cast(V(v[i]-n[i]*.7), V(n[i]), 2.4)[0]: d[i] = 1
    for _ in range(3): a = np.zeros(len(v)); c = np.zeros(len(v)); [(np.add.at(a, t[:, k], d[t[:, k-1]]+d[t[:, k-2]]), np.add.at(c, t[:, k], 2)) for k in range(3)]; d = np.minimum(d, 1)*.5+.5*(a/np.maximum(c, 1))
    log("pressed in", round(float(d.mean()), 3)); R["cloth"] = ((v-n*(d*.85)[:, None]).astype(F), t, uv, cn, W, s); return R
def thin(name, p, want, small=0., reach=1.):  # fewer triangles, with the light of the full shape: normals are read off it
    v, t, uv, cn, W, s = p
    if small:  # what is too small to see goes first
        q = pieces(t, len(v)); keep = np.zeros(len(t), bool)
        for c in np.unique(q): g = q == c; w = v[t[g]].reshape(-1, 3); keep[g] = np.linalg.norm(w.max(0)-w.min(0)) > small
        t, uv, cn = t[keep], uv[keep], cn[keep]
    if not len(t): return None
    i, q = np.unique(t, return_inverse=True); v0, t0 = v[i], q.reshape(-1, 3); W0 = W[i]; o = mesh_of(name, v0, t0, uv)
    for b in np.nonzero(W0.max(0) > 0)[0]:
        g = o.vertex_groups.new(name=BONES[b][0]); w = W0[:, b]
        for x in np.unique(w[w > 0].round(3)): g.add(np.nonzero(w.round(3) == x)[0].tolist(), float(x), "REPLACE")
    if want < len(t0): bpy.context.view_layer.objects.active = o; m = o.modifiers.new("d", "DECIMATE"); m.ratio = want/len(t0); m.use_collapse_triangulate = True; me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()), preserve_all_data_layers=True, depsgraph=bpy.context.evaluated_depsgraph_get()); o.modifiers.clear(); o.data = me
    me = o.data; bvh = BVHTree.FromPolygons([V(x) for x in v0], [tuple(int(k) for k in x) for x in t0]); N_ = np.zeros((len(me.loops), 3), F)
    for f in me.polygons:
        c = f.center
        for l in f.loop_indices:  # the nearest place that looks the same way: next to a lip or a fold the nearest one of all may be round the corner
            a = me.vertices[me.loops[l].vertex_index].co.lerp(c, .22); h, _, k, _ = min(bvh.find_nearest_range(a, reach) or [bvh.find_nearest(a)], key=lambda q: q[3]+reach*1.6*(1-q[1].dot(f.normal))); A_, B_, C_ = v0[t0[k]]; e1, e2, r = B_-A_, C_-A_, np.array(h, F)-A_; d1, d2, d3, d4, d5 = e1@e1, e1@e2, e2@e2, r@e1, r@e2; z = max(d1*d3-d2*d2, 1e-12); b = (d3*d4-d2*d5)/z; g = (d1*d5-d2*d4)/z; N_[l] = cn[k][0]*(1-b-g)+cn[k][1]*b+cn[k][2]*g; N_[l] = N_[l] if N_[l]@np.array(f.normal, F) > -.1 else np.array(f.normal, F)
    at = {}; far = np.zeros_like(N_)  # neighbours that look the same way share their light at the corner they share, or every triangle along a lip shows
    for f in me.polygons: [at.setdefault(me.loops[l].vertex_index, []).append((l, np.array(f.normal, F), f.area)) for l in f.loop_indices]
    for q in at.values():
        for l, n0, _ in q: far[l] = sum(N_[m]*w for m, n1, w in q if n0@n1 > .72)
    N_ = unit(far)
    me.shade_smooth(); me.normals_split_custom_set(unit(N_).tolist()); [me.materials.append(bpy.data.materials.get(m) or bpy.data.materials.new(m)) for m in MATS]; me.polygons.foreach_set("material_index", [s]*len(me.polygons)); return o
LEVELS = [dict(cloth=(11300, 0), hand=(3300, 0), boot=(1300, 0), hard=(7000, 0), helmet=(1200, 0), glass=(400, 0), bottles=(500, 0)), dict(cloth=(2450, 0), hand=(860, 0), boot=(400, 0), hard=(1450, 5.), helmet=(440, 4.), glass=(170, 0), bottles=(230, 6.)), dict(cloth=(480, 0), hand=(90, 0), boot=(70, 0), hard=(250, 14.), helmet=(120, 12.), glass=(52, 0), bottles=(60, 15.))]
def arma():
    ad = bpy.data.armatures.new("Armature"); a = bpy.data.objects.new("Armature", ad); sc.collection.objects.link(a); bpy.context.view_layer.objects.active = a; bpy.ops.object.mode_set(mode="EDIT")
    for i, b in enumerate(BONES): e = ad.edit_bones.new(b[0]); e.head = V(REST[i]); e.tail = V(REST[i])+V((0, 0, 3)); e.roll = 0
    for b in BONES:
        if b[1]: ad.edit_bones[b[0]].parent = ad.edit_bones[b[1]]
    bpy.ops.object.mode_set(mode="OBJECT"); return a
def build(level, P): q = [thin(k, P[k], *w, reach=(.9, 1.5, 3., .1)[level]) for k, w in LEVELS[level].items() if k in P]; q = [o for o in q if o]; [x.select_set(False) for x in sc.objects]; [o.select_set(True) for o in q]; bpy.context.view_layer.objects.active = q[0]; bpy.ops.object.join(); o = q[0]; o.name = o.data.name = "SK_Crew"; o.data.update(); return o
def one(o):  # one material for all of it, so one draw: which pictures a face uses is told by the whole part of its u. 0 cloth, 1 hard parts, 2 the pane, 4 the gold
    me = o.data; u_ = np.zeros(len(me.loops)*2, F); me.uv_layers[0].uv.foreach_get("vector", u_); u_ = u_.reshape(-1, 3, 2); mi = np.zeros(len(me.polygons), np.int32); me.polygons.foreach_get("material_index", mi); lo = u_.min(1)[:, 0]; u_[..., 0] = np.clip(u_[..., 0], .0005, .9995)+np.where((mi == 2) & (lo < -.5), 4, mi)[:, None]; me.uv_layers[0].uv.foreach_set("vector", u_.ravel()); me.polygons.foreach_set("material_index", [0]*len(me.polygons)); me.materials.clear(); me.materials.append(bpy.data.materials.get("M_Crew") or bpy.data.materials.new("M_Crew"))
def ship(o, path):
    one(o)
    a = arma(); [o.vertex_groups.get(b[0]) or o.vertex_groups.new(name=b[0]) for b in BONES]; o.parent = a; m = o.modifiers.new("a", "ARMATURE"); m.object = a; fbx(path, [a, o], object_types={"ARMATURE", "MESH"}, add_leaf_bones=False, use_armature_deform_only=False); o.modifiers.clear(); o.parent = None; bpy.data.objects.remove(a)
def masks(size=1024):  # red: the bands that carry the colour of the job. Green: the foreman's stripe
    for name, v, t, uv, hard in (("crew_mask", D["v"], D["t"], D["uv"], False), ("crew_hard_mask", D["hv"], D["ht"], D["huv"], True)):
        I_, B_ = draw(uv.reshape(-1, 2), np.arange(len(t)*3).reshape(-1, 3), size); m = I_ >= 0; ti = I_[m]; P = np.einsum("nk,nkj->nj", B_[m], v[t[ti]]).astype(F); r = np.zeros(len(P), F); g = r.copy(); on = lambda d: ss(-.05, .05, d)
        if hard: mid = D["mid"][ti]; r[mid == ORANGE] = 1; hel = (mid == SHELL) & (P[:, 2] > 151) & (np.abs(P[:, 1]) < 13.2); r = np.maximum(r, hel*on(1.1-np.abs(np.abs(P[:, 1])-6.6))*on(P[:, 2]-162)); g = hel*on(1.9-np.abs(P[:, 1]))*on(P[:, 2]-160)
        else:
            c = D["part"][ti] == 0; d, dt, da, dl, s, a, u, b, M, ph = batchq(P); arm = D["sl"][ti] & c; leg = c & ~arm & (dl < dt) & (P[:, 2] < 80); r = arm*on(2.5-np.abs(s-15.8))+leg*on(2.6-np.abs(u-20.5)); g = arm*on(1.0-np.abs(s-15.8))+leg*on(1.0-np.abs(u-20.5))
        z = np.zeros((size, size, 3), F); z[m] = np.stack((np.clip(r, 0, 1), np.clip(g, 0, 1), 0*r), 1); save(name, spread(z, m, 8)); log(name, "bands %.3f" % r.mean())
    n = 512; X, Y = np.meshgrid((np.arange(n)+.5)/n*26-13, (np.arange(n)+.5)/n*26+149); y, z = X.ravel(), Y.ravel(); Q = np.stack((y, z, y*0), 1).astype(F); rr = noise(Q*.9); fr = noise(Q*4); ay = np.abs(y); G = lambda d, w: np.exp(-(d/w)**2)  # a face in a cap, in the light that gets into a helmet. Red: light, green: skin, blue: cap
    w_ = np.interp(z, [150.6, 151.2, 152.6, 155, 158, 161.5, 165, 168.5], [.3, 1.9, 3.5, 4.9, 5.7, 6.0, 5.9, 5.2]); skin = on(w_-ay)*ss(166.6, 166.3, z-.03*ay**2*-1); l = .60-.030*np.maximum(ay-2.5, 0)**1.6-.10*ss(-4, 5, y)
    ex = ay-3.05; ey = z-161.4; l -= .20*G(np.hypot(ex/2.3, (ey-.35)/1.35), 1); lid = np.hypot(ex/1.35, ey/.52); l = np.where(lid < 1, .60, l); l = np.where((lid < 1) & (np.hypot(ex, ey-.05) < .55), .06, l); l -= .30*G(ey-.55-.0*ex, .16)*ss(1.6, 1.2, np.abs(ex)); l -= .30*G(z-163.35+.10*(ex-.3)**2, .30)*ss(2.0, 1.5, np.abs(ex))
    l += .10*G(ay, .55)*ss(157.6, 159, z)*ss(164, 162, z); l -= .13*G(ay-.95, .45)*ss(157.2, 158, z)*ss(161.8, 160, z); l -= .24*G(np.hypot((ay-.55)/.45, (z-157.25)/.25), 1); l -= .10*G(np.hypot(y/1.3, (z-156.7)/.45), 1); mo = z-155.1+.035*y*y; l -= .28*G(mo, .13)*ss(2.5, 1.9, ay); l -= .08*G(mo-.35, .4)*ss(2.4, 1.4, ay)+.06*G(mo+.45, .35)*ss(2.0, 1.2, ay); l -= .10*G(mo+1.25, .4)*ss(2.0, 1., ay); l -= .09*G(ay-2.9+.35*(z-157), .35)*ss(154.6, 156, z)*ss(158.6, 157.4, z); l *= ss(149.5, 153.5, z)*.45+.55; l *= 1+.05*rr+.03*fr
    cap = np.maximum(on(8.3-np.hypot(y, (z-161)*.92)), 0)*(1-skin); l = np.where(skin > .5, l, .42+.05*rr-.04*np.maximum(ay-5, 0)); l = np.where(np.abs(np.hypot(ay, (z-160)*.8)-7.0) < .18, l*.7, l); im = np.stack((np.clip(l, 0, 1), skin, np.clip(cap, 0, 1)), 1).reshape(n, n, 3); save("crew_face", im)
def batchq(P): q = [body0(P[i:i+300000], True) for i in range(0, len(P), 300000)]; return [np.concatenate([x[k] for x in q]) for k in range(len(q[0]))]
def posed(o, pose, shade=True, bottles=False):  # a level, posed, for a look
    R, T = solve(pose); R[BI["shade"]] = R[BI["head"]]; T[BI["shade"]] = T[BI["head"]]+R[BI["head"]]@(REST[BI["shade"]]-REST[BI["head"]]); R[BI["packb"]] = R[BI["chest"]]; T[BI["packb"]] = T[BI["chest"]]+R[BI["chest"]]@(REST[BI["packb"]]-REST[BI["chest"]]); R = R.copy()
    if not shade: R[BI["shade"]] *= 0
    if not bottles: R[BI["packb"]] *= 0
    q = o.copy(); q.data = o.data.copy(); sc.collection.objects.link(q); me = q.data; n = len(me.vertices); v = np.zeros(n*3, F); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3); W = np.zeros((n, len(BONES)), F); nm = [BI[g.name] for g in o.vertex_groups]
    for x in o.data.vertices:
        for g in x.groups: W[x.index, nm[g.group]] = g.weight
    W /= np.maximum(W.sum(1, keepdims=True), 1e-6); cn = np.zeros(len(me.loops)*3, F); me.corner_normals.foreach_get("vector", cn); li = np.zeros(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", li); out = np.einsum("nb,nbi->ni", W, np.einsum("bij,nbj->nbi", R, v[:, None]-REST[None])+T[None]); cn = np.einsum("nb,bij,nj->ni", W[li], R, cn.reshape(-1, 3)); me.vertices.foreach_set("co", out.astype(F).ravel()); me.update(); me.normals_split_custom_set(unit(cn).tolist()); return q
def paints(role=(.46, .125, .035), stripe=False, skin=(.42, .27, .19), tag="o"):
    M = [shaded("gunnel", "a"+tag), shaded("gunnel_hard", "b"+tag)]
    for m, k in zip(M, ("crew_mask", "crew_hard_mask")):
        nt = m.node_tree; b = next(q for q in nt.nodes if q.type == "BSDF_PRINCIPLED"); was = b.inputs["Base Color"].links[0].from_socket; x = nt.nodes.new("ShaderNodeTexImage"); x.image = bpy.data.images.load(str(OUT/(k+".png"))); x.image.colorspace_settings.name = "Non-Color"; s = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(x.outputs[0], s.inputs[0])
        for ch, c in ((0, role), (1, (.05, .05, .055) if stripe else role)): z = nt.nodes.new("ShaderNodeMix"); z.data_type = "RGBA"; nt.links.new(s.outputs[ch], z.inputs[0]); nt.links.new(was, z.inputs[6]); z.inputs[7].default_value = (*c, 1); was = z.outputs[2]
        nt.links.new(was, b.inputs["Base Color"])
    m = shaded(None, "c"+tag); nt = m.node_tree; b = next(q for q in nt.nodes if q.type == "BSDF_PRINCIPLED"); u_ = nt.nodes.new("ShaderNodeUVMap"); x = nt.nodes.new("ShaderNodeTexImage"); x.image = bpy.data.images.load(str(OUT/"crew_face.png")); x.image.colorspace_settings.name = "Non-Color"; nt.links.new(u_.outputs[0], x.inputs[0]); s = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(x.outputs[0], s.inputs[0]); q = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(u_.outputs[0], q.inputs[0]); g = nt.nodes.new("ShaderNodeMath"); g.operation = "GREATER_THAN"; nt.links.new(q.outputs[0], g.inputs[0]); g.inputs[1].default_value = -.5
    def mixc(f, a, b_): z = nt.nodes.new("ShaderNodeMix"); z.data_type = "RGBA"; nt.links.new(f, z.inputs[0]); [nt.links.new(w, z.inputs[i]) if hasattr(w, "links") else setattr(z.inputs[i], "default_value", (*w, 1)) for i, w in ((6, a), (7, b_))]; return z.outputs[2]
    face = mixc(s.outputs[1], mixc(s.outputs[2], (.004, .004, .005), (.05, .035, .025)), skin); z = nt.nodes.new("ShaderNodeMix"); z.data_type = "RGBA"; z.blend_type = "MULTIPLY"; z.inputs[0].default_value = 1; nt.links.new(face, z.inputs[6]); nt.links.new(s.outputs[0], z.inputs[7]); nt.links.new(mixc(g.outputs[0], (.30, .17, .06), z.outputs[2]), b.inputs["Base Color"]); i = nt.nodes.new("ShaderNodeMath"); i.operation = "SUBTRACT"; i.inputs[0].default_value = 1; nt.links.new(g.outputs[0], i.inputs[1]); nt.links.new(i.outputs[0], b.inputs["Metallic"]); return M+[m]
if "masks" in DO: masks()
P_ = None
if "mesh" in DO:
    P_ = parts(); [log(k, len(p[1])) for k, p in P_.items()]
    for i in range(3): o = build(i, P_); log("level", i, len(o.data.polygons)); ship(o, OUT/("SK_Crew.fbx" if not i else f"SK_Crew_LOD{i}.fbx")); [bpy.data.objects.remove(x) for x in (o,)]
if "suit" in DO:  # one hanging empty on the rail in the airlock, and drifting outside: arms down, chest at the origin, looking along +X
    P_ = P_ or parts(); L = build(0, {k: p for k, p in P_.items() if k != "bottles"}); p = dict(bend=(3, 0, 0), head=(4, 0, 0), hand_l=dict(wrist=ar(3, 31, 88)), hand_r=dict(wrist=ar(5, -31, 88)), foot_l=dict(at=ar(-3, 11, 11.5), tip=16), foot_r=dict(at=ar(-6, -11, 11.5), tip=18)); q = posed(L, p); q.data.transform(Matrix.Translation((0, 0, -130))); q.data.update(); q.vertex_groups.clear(); one(q); q.name = q.data.name = "SM_Suit"
    fbx(OUT/"SM_Suit.fbx", [q]); b = np.array([x.co for x in q.data.vertices]); log("SM_Suit", len(q.data.polygons), b.min(0).round(1), b.max(0).round(1)); [bpy.data.objects.remove(x) for x in (q, L)]
if "look" in OPT:
    P_ = P_ or parts(); cycles(48); sc.cycles.use_denoising = True; sc.world = bpy.data.worlds.new("w"); sc.world.use_nodes = True; next(n for n in sc.world.node_tree.nodes if n.type == "BACKGROUND").inputs[0].default_value = (.022, .026, .034, 1); s = bpy.data.objects.new("s", bpy.data.lights.new("s", "SUN")); s.data.energy = 4.2; s.data.angle = .009; s.rotation_euler = (.8, .55, .35); sc.collection.objects.link(s); sc.view_settings.view_transform = "Standard"
    PO = poses(); L = [build(i, P_) for i in range(3)]; [setattr(o, "hide_render", True) for o in L]; her = figure(worn(D), PO["c0"], [shaded("gunnel", "a"), shaded("gunnel_hard", "b"), shaded(None, "c")]); her.location = (0, 110, 0); row = [(0, "c0", True, False, dict(tag="o")), (0, "c2", False, True, dict(role=(.06, .15, .34), tag="t")), (0, "rest", False, False, dict(role=(.60, .58, .54), stripe=True, skin=(.17, .095, .06), tag="f")), (1, "c0", True, True, dict(tag="o")), (2, "c0", True, True, dict(tag="o"))]
    for i, (l, p, sh, bo, k) in enumerate(row): q = posed(L[l], PO[p] if p in PO else {}, sh, bo); q.hide_render = False; q.location = (0, -i*110, 0); [q.data.materials.__setitem__(j, m) for j, m in enumerate(paints(**k))]
    for i, (d, w, at, res) in enumerate((((1, -.35, .12), 660, (0, -165, 95), (2000, 760)), ((-1, -.35, .12), 660, (0, -165, 95), (2000, 760)), ((1, -.1, .05), 230, (0, -165, 150), (2000, 700)))): shot(OPT["look"]+f"_{i}.png", at, d, w, res)
if "near" in OPT:  # the boot cuffs, the thigh straps and the shoulders close to, on her full mesh and on each level
    P_ = P_ or parts(); cycles(40); sc.cycles.use_denoising = True; sc.world = bpy.data.worlds.new("w"); sc.world.use_nodes = True; next(n for n in sc.world.node_tree.nodes if n.type == "BACKGROUND").inputs[0].default_value = (.05, .055, .065, 1); s = bpy.data.objects.new("s", bpy.data.lights.new("s", "SUN")); s.data.energy = 4.2; s.data.angle = .009; s.rotation_euler = (.8, .75, .35); sc.collection.objects.link(s); sc.view_settings.view_transform = "Standard"
    LEVELS.append({k: (10**9, 0) for k in P_}); L = [build(i, P_) for i in (3, 0, 1)]
    for i, o in enumerate(L): o.location = (0, -i*90, 0); [o.data.materials.__setitem__(j, m) for j, m in enumerate(paints(tag="n%d" % i))]
    her = figure(worn(D), {}, [shaded("gunnel", "a"), shaded("gunnel_hard", "b"), shaded(None, "c")]); her.location = (0, 90, 0)
    if "cuff" in OPT: [shot(OPT["near"]+f"_c{i}.png", (0, y, 30), (1, -.12, .25), 44, (900, 700)) for i, y in enumerate((-12, -102))]; log("full cuffs", [int(sum(22 < v.co.z < 35 for v in o.data.vertices)) for o in L]); sys.exit()
    for i, z in enumerate((30, 80, 130)): shot(OPT["near"]+f"_{i}.png", (0, -45, z), (1, -.12, .10), 380, (2000, 420))
