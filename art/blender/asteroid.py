"""Build a split asteroid with real fracture geometry and render it under one sun.
blender -b --factory-startup -P art/blender/asteroid.py -- [level] [samples] [out]"""
import bpy, bmesh, numpy as np, sys, pathlib, math, time
from mathutils import Vector, Matrix
ROOT = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT/"art/blender")); sys.dont_write_bytecode = True
import nz
A = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
LV, SP, OUT = int(A[0]) if A else 8, int(A[1]) if len(A) > 1 else 64, A[2] if len(A) > 2 else "asteroid.png"
T = time.time(); say = lambda *m: print("LOG", round(time.time()-T, 1), *m, flush=True)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; rng = np.random.default_rng(11)
def obj(name, me, mats):
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    for m in mats: me.materials.append(m)
    return o
def ico(level):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=level, radius=1); me = bpy.data.meshes.new("ico"); bm.to_mesh(me); bm.free()
    v = np.empty(len(me.vertices)*3, np.float32); me.vertices.foreach_get("co", v); return me, v.reshape(-1, 3)
def put(me, v): me.vertices.foreach_set("co", v.astype(np.float32).ravel()); me.update()
def shape(d, planes, off, scale, seed, sharp=26, rough=1.0):
    """Boulder: soft intersection of half spaces, then broken detail at falling scales. Units are metres."""
    c = np.maximum(d@planes.T, 1e-3)/off; r = 1/((c**sharp).sum(1)**(1/sharp)); p = d*r[:, None]*scale; s = scale.mean() if hasattr(scale, "mean") else scale
    h = nz.fbm(p, .55/s, 4, .5, seed)*.07*s
    d1, d2, i = nz.cells(p+nz.fbm(p, 1.5/s, 2, .5, seed+9)[:, None]*.12*s, 2.6/s, seed); h += (i-.5)*.13*s*np.clip((d2-d1)*9, 0, 1)
    d1, d2, i = nz.cells(p, 7/s, seed+5); h += (i-.5)*.040*s*np.clip((d2-d1)*8, 0, 1)
    d1, d2, i = nz.cells(p, 19/s, seed+6); h += (i-.5)*.013*s*np.clip((d2-d1)*7, 0, 1)
    h += nz.fbm(p, 3/s, 7, .52, seed+3, True)*.012*s*rough
    return p, h, s
def rnd_planes(n, k, lo, hi):
    v = rng.standard_normal((n, 3)); v /= np.linalg.norm(v, axis=1, keepdims=True); ax = np.concatenate([np.eye(3), -np.eye(3)])+rng.normal(0, .25, (6, 3)); ax /= np.linalg.norm(ax, axis=1, keepdims=True)
    return np.concatenate([v, ax]), np.concatenate([rng.uniform(lo, hi, n), rng.uniform((lo+hi)/2, hi, 6)])
# ---- materials
def img(n, s, cs): 
    i = bpy.data.images.load(str(ROOT/f"assets/tex/{n}_{s}.png"), check_existing=True); i.colorspace_settings.name = cs; return i
class G:
    def __init__(s, name): s.m = bpy.data.materials.new(name); s.t = s.m.node_tree; s.b = next(n for n in s.t.nodes if n.type == "BSDF_PRINCIPLED")
    def n(s, k, **a):
        x = s.t.nodes.new(k)
        for q, v in a.items(): setattr(x, q, v)
        return x
    def l(s, a, b): s.t.links.new(a, b)
    def tri(s, n, k, cs, scale, loc=(0, 0, 0)):
        co = s.n("ShaderNodeNewGeometry") if False else s.n("ShaderNodeTexCoord"); mp = s.n("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (scale,)*3; mp.inputs["Location"].default_value = loc
        t = s.n("ShaderNodeTexImage", projection="BOX", projection_blend=.35); t.image = img(n, k, cs); s.l(co.outputs["Object"], mp.inputs[0]); s.l(mp.outputs[0], t.inputs[0]); return t.outputs[0]
    def noise(s, scale, lo, hi, detail=6):
        co = s.n("ShaderNodeTexCoord"); x = s.n("ShaderNodeTexNoise"); x.inputs["Scale"].default_value = scale; x.inputs["Detail"].default_value = detail; s.l(co.outputs["Object"], x.inputs["Vector"])
        r = s.n("ShaderNodeMapRange"); r.inputs[1].default_value = lo; r.inputs[2].default_value = hi; s.l(x.outputs[0], r.inputs[0]); return r.outputs[0]
    def mix(s, f, a, b, kind="RGBA", blend="MIX"):
        x = s.n("ShaderNodeMix", data_type=kind)
        if kind == "RGBA": x.blend_type = blend
        i = [q for q in x.inputs if q.enabled]; o = next(q for q in x.outputs if q.enabled)
        for q, v in zip(i, (f, a, b)):
            if isinstance(v, bpy.types.NodeSocket): s.l(v, q)
            else: q.default_value = v
        return o
    def bump(s, h, dist, prev=None):
        x = s.n("ShaderNodeBump"); x.inputs["Distance"].default_value = dist; s.l(h, x.inputs["Height"])
        if prev: s.l(prev, x.inputs["Normal"])
        return x.outputs[0]
def outer():
    g = G("rock_outer"); have = (ROOT/"assets/tex/basalt_color.png").exists(); R = "basalt" if have else "regolith"
    f = g.noise(.9, .42, .60); c = g.mix(f, g.tri(R, "color", "sRGB", .42), g.tri(R, "color", "sRGB", .19, (3.1, 1.7, .4)))
    dust = g.tri("regolith", "color", "sRGB", .55, (.3, .8, .1)); at = g.n("ShaderNodeAttribute", attribute_name="dust")
    c = g.mix(at.outputs["Fac"], c, dust); hs = g.n("ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value = .55; hs.inputs["Value"].default_value = .62; g.l(c, hs.inputs["Color"])
    c = g.mix(1.0, hs.outputs[0], g.mix(g.noise(.35, .3, .7), (.72, .72, .74, 1), (1.12, 1.08, 1.04, 1)), blend="MULTIPLY"); g.l(c, g.b.inputs["Base Color"])
    g.b.inputs["Roughness"].default_value = .95; g.b.inputs["Specular IOR Level"].default_value = .25
    h = g.mix(at.outputs["Fac"], g.tri(R, "height", "Non-Color", .42), g.tri("regolith", "height", "Non-Color", .55, (.3, .8, .1)))
    b = g.bump(h, .05); g.l(g.bump(g.tri(R, "height", "Non-Color", 1.7, (.2, .5, .9)), .010, b), g.b.inputs["Normal"]); return g.m
def inner():
    g = G("rock_inner"); f = g.noise(1.3, .46, .54); L = (2.3, .7, 1.9)
    pick = lambda k, cs: g.mix(f, g.tri("iron", k, cs, .62), g.tri("iron", k, cs, .38, L))
    ore = g.noise(.42, .47, .55, 9); c = pick("color", "sRGB"); hs = g.n("ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value = .7; hs.inputs["Value"].default_value = .62; g.l(c, hs.inputs["Color"])
    stone = g.n("ShaderNodeHueSaturation"); stone.inputs["Saturation"].default_value = .5; stone.inputs["Value"].default_value = .55; g.l(g.tri("regolith", "color", "sRGB", .5), stone.inputs["Color"])
    g.l(g.mix(ore, stone.outputs[0], hs.outputs[0]), g.b.inputs["Base Color"]); g.l(g.mix(ore, 0., pick("metal", "Non-Color"), "FLOAT"), g.b.inputs["Metallic"]); g.l(g.mix(ore, .92, pick("rough", "Non-Color"), "FLOAT"), g.b.inputs["Roughness"])
    b = g.bump(pick("height", "Non-Color"), .045); g.l(g.bump(g.tri("iron", "height", "Non-Color", 2.1, (.4, .1, .6)), .010, b), g.b.inputs["Normal"]); return g.m
MO, MI = outer(), inner()
# ---- body, 14 m long
me, d = ico(LV); n, off = rnd_planes(16, 3, .82, 1.12); SC = np.array([7.2, 5.0, 4.6])
p, h, s = shape(d, n, off, SC, 3); rad = p/np.linalg.norm(p, axis=1, keepdims=True)
for _ in range(16):  # craters, few large and many small
    c = rng.standard_normal(3); c /= np.linalg.norm(c); r = .32*(rng.pareto(1.5)+.35); r = min(r, 1.9); x = np.linalg.norm(p-p[np.argmax(rad@c)], axis=1)/r
    h += np.where(x < 1, (x*x-1)*.30*r, 0)+.07*r*np.exp(-((x-1.05)/.16)**2)
p = p+rad*h[:, None]; put(me, p); say("body", len(p))
nv = np.empty(len(p)*3, np.float32); me.vertices.foreach_get("normal", nv); nv = nv.reshape(-1, 3)
low = nz.fbm(p, .5, 3, .5, 40)-h/s*3; dust = np.clip(((nv*rad).sum(1)-.86)*7, 0, 1)*np.clip(low*2+.55, 0, 1)
at = me.attributes.new("dust", "FLOAT", "POINT"); at.data.foreach_set("value", dust.astype(np.float32)); me.shade_smooth(); body = obj("rock", me, [MO, MI])
# ---- fracture: one uneven surface with conchoidal scoops
N = 60*2**(LV-6); N = min(N, 900); u = np.linspace(-9, 9, N); X, Y = np.meshgrid(u, u, indexing="ij"); q = np.stack([X.ravel(), Y.ravel(), np.zeros(N*N)], 1)
z = nz.fbm(q, .13, 3, .5, 61)*1.5; w = q+np.stack([nz.fbm(q, .6, 3, .5, 70), nz.fbm(q, .6, 3, .5, 71), 0*z], 1)*.5
for f, a, sd in ((.32, .62, 5), (.85, .20, 6), (2.3, .06, 7)):
    d1, d2, i = nz.cells(w+np.array([0, 0, sd*3.3]), f, sd); z += (d1*d1-.35)*a+(i-.5)*a*.5
z += nz.fbm(q, 2.2, 6, .55, 80, True)*.03
g = np.stack([q[:, 0], q[:, 1], z], 1); M = np.array(Matrix.Rotation(math.radians(66), 3, "Y")@Matrix.Rotation(math.radians(17), 3, "X")); top = g.copy(); top[:, 2] = 14
V = np.concatenate([g, top])@M.T+np.array([2.1, 0, .2]); idx = np.arange(N*N).reshape(N, N); a, b, c, e = idx[:-1, :-1].ravel(), idx[1:, :-1].ravel(), idx[1:, 1:].ravel(), idx[:-1, 1:].ravel()
F = [np.stack([e, c, b, a], 1), np.stack([a, b, c, e], 1)+N*N]
for r, fl in ((idx[0], 0), (idx[-1], 1), (idx[:, 0], 1), (idx[:, -1], 0)):
    k = np.stack([r[:-1], r[1:], r[1:]+N*N, r[:-1]+N*N], 1); F.append(k[:, ::-1] if fl else k)
F = np.concatenate(F); cm = bpy.data.meshes.new("cut"); cm.from_pydata(V.tolist(), [], F.tolist()); cut = obj("cut", cm, [MO, MI]); cm.polygons.foreach_set("material_index", np.ones(len(F), np.int32)); cm.update()
bm = bmesh.new(); bm.from_mesh(cm); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(cm); bm.free(); say("cutter")
def boolean(op, name):
    o = body.copy(); o.name = name; sc.collection.objects.link(o); m = o.modifiers.new("b", "BOOLEAN"); m.operation = op; m.object = cut
    for sv in ("MANIFOLD", "EXACT"):
        try: m.solver = sv; break
        except TypeError: pass
    m.material_mode = "INDEX" if hasattr(m, "material_mode") else None
    dg = bpy.context.evaluated_depsgraph_get(); r = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data = r; mi = np.empty(len(r.polygons), np.int32); r.polygons.foreach_get("material_index", mi)
    sharp = r.attributes.new("tmp", "FLOAT", "FACE"); r.attributes.remove(sharp); say(name, len(r.vertices), "inner faces", int((mi == 1).sum()), [x.name for x in r.materials]); return o
big, small = boolean("DIFFERENCE", "big"), boolean("INTERSECT", "small")
for o in (body, cut): bpy.data.objects.remove(o)
nrm = Vector(M@np.array([0, 0, 1.])); small.location = nrm*5.0+Vector((.9, .8, -2.2)); small.rotation_euler = (.10, .20, -.25)
# ---- loose stones: sizes follow a power law, outside and fresh inside material
prot, worn = [], []
for k in range(14):
    m, dd = ico(5); a, b = rnd_planes(int(rng.integers(4, 9)), 3, .55, 1.1); pp, hh, ss = shape(dd, a, b, np.array([1, rng.uniform(.5, .95), rng.uniform(.35, .85)]), 100+k, 40); pp = pp+dd*hh[:, None]*.9; put(m, pp); m.shade_smooth()
    m.materials.append(MO); m.materials.append(MI); cn = rng.standard_normal(3); fc = np.empty(len(m.polygons)*3, np.float32); m.polygons.foreach_get("center", fc); m.polygons.foreach_set("material_index", ((fc.reshape(-1, 3)@cn) > rng.uniform(-.3, .8)).astype(np.int32)); m.update(); prot.append(m); q2 = m.copy(); q2.polygons.foreach_set('material_index', np.zeros(len(m.polygons), np.int32)); q2.update(); worn.append(q2)
def stone(pos, r, kind=None):
    o = bpy.data.objects.new("stone", (kind or prot)[rng.integers(14)]); sc.collection.objects.link(o); o.location = pos; o.scale = (r,)*3; o.rotation_euler = rng.uniform(0, 6.28, 3)
mid = V[:N*N]; near = mid[np.linalg.norm((mid-np.array([1.8, 0, .2]))/np.array([5.5, 4.4, 4.4]), axis=1) < 1]
for k in range(3500):
    r = min(.011*(1-rng.random())**(-1/1.75), .42); t = rng.random()**.8; b = near[rng.integers(len(near))]; stone(Vector(b)+nrm*(.15+2.1*t)+Vector(rng.normal(0, .12+.55*t, 3)), r)
# boulders lying on the big piece, thickest where dust collects
from mathutils import Euler
for o, cnt, side in ((big, 4200, -1), (small, 2200, 1)):
    bv = np.empty(len(o.data.vertices)*3, np.float32); o.data.vertices.foreach_get("co", bv); bv = bv.reshape(-1, 3); bd = np.empty(len(bv), np.float32); o.data.attributes["dust"].data.foreach_get("value", bd)
    on = side*((bv-np.array([2.1, 0, .2]))@M)[:, 2] > 1.5; wt = (bd+.06)*on; mw = Matrix.LocRotScale(o.location, o.rotation_euler, None)
    for i in rng.choice(len(bv), cnt, p=wt/wt.sum()):
        r = min(.022*(1-rng.random())**(-1/1.9), .55); stone(mw@(Vector(bv[i])*(1+.10*r/np.linalg.norm(bv[i]))), r, worn)
say("stones"); bpy.ops.outliner.orphans_purge(do_recursive=True)
# ---- one sun, black sky, camera
w = bpy.data.worlds.new("w"); sc.world = w; next(n for n in w.node_tree.nodes if n.type == "BACKGROUND").inputs[1].default_value = 0
sl = bpy.data.lights.new("sun", "SUN"); sl.energy = 17; sl.angle = math.radians(.53*.45); so = bpy.data.objects.new("sun", sl); sc.collection.objects.link(so); so.rotation_euler = Vector((-.52, .24, -.82)).to_track_quat("-Z", "Y").to_euler()
cd = bpy.data.cameras.new("c"); cd.lens = 48; cam = bpy.data.objects.new("c", cd); sc.collection.objects.link(cam); cam.location = (18, -30, 3.0); cam.rotation_euler = (Vector((3.4, 0, -.7))-cam.location).to_track_quat("-Z", "Y").to_euler(); sc.camera = cam
sc.render.engine = "CYCLES"; cp = bpy.context.preferences.addons["cycles"].preferences; cp.compute_device_type = "METAL"; cp.get_devices()
for dv in cp.devices: dv.use = dv.type == "METAL"
sc.cycles.device = "GPU"; sc.cycles.samples = SP; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 4; sc.render.resolution_x, sc.render.resolution_y = 1600, 900
try: sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
except TypeError as e: say(e)
sc.render.filepath = str(ROOT/"art/renders"/OUT); bpy.ops.render.render(write_still=True); say("rendered")
if LV >= 8: bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/"assets/models/asteroid.blend"), compress=True); say("saved")
