"""Model the Wren, 18 m tug, nose towards -X. Every part has a job, noted where it is made.
blender -b --factory-startup -P art/blender/wren.py -- [samples] [out] [view]"""
import os, bpy, bmesh, numpy as np, sys, pathlib, math, time
from mathutils import Vector as V, Matrix, Euler
ROOT = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT/"art/blender")); sys.dont_write_bytecode = True
import nz
A = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
SP, OUT, VIEW = int(A[0]) if A else 32, A[1] if len(A) > 1 else "wren.png", A[2] if len(A) > 2 else "hero"
T = time.time(); say = lambda *m: print("LOG", round(time.time()-T, 1), *m, flush=True)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; rng = np.random.default_rng(5)
# ---------------------------------------------------------------- materials
def img(n, s, cs):
    i = bpy.data.images.load(str(ROOT/f"assets/tex/{n}_{s}.png"), check_existing=True); i.colorspace_settings.name = cs; return i
BOAT = globals().get("BOAT", "wren")  # the other boats set this before they read this file
AGE = dict(wren=1., heron=.42, auk=.38, tern=.26, pelican=.24)[BOAT]  # Gunnel worked the Wren for thirty years; the others are sold after a refit
DUST = dict(wren=(-3.5, -9.5, .9, -1.6), heron=(-7., -15., 0, -3.6), auk=(-11., -20., -.8, -5.2), tern=(-10., -17.5, .2, -3.2), pelican=(-7., -14., .6, -5.))[BOAT]  # where rock dust settles: from x to x, from z down to z
def mat(name, col, rough, metal=0, tex=None, scale=.6, wear=0, bump=0, dirt=.0, spec=.5, kind="paint"):
    """kind paint: lacquer on aluminium. metal: machined steel that rock has rubbed. cloth: woven. nozzle: heat-stained alloy. Everything marked bake goes into the boat's own maps."""
    m = bpy.data.materials.new(name); t = m.node_tree; b = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED"); N = t.nodes.new; L = t.links.new
    def plug(v, s): L(v, s) if isinstance(v, bpy.types.NodeSocket) else setattr(s, "default_value", (v, v, v, 1) if s.type == "RGBA" and isinstance(v, (int, float)) else v)
    def mix(f, a, c, mode="MIX"):
        x = N("ShaderNodeMix"); x.data_type = "RGBA"; x.blend_type = mode; i = [q for q in x.inputs if q.enabled]
        for q, v in zip(i, (f, a, c)): plug(v, q)
        return next(q for q in x.outputs if q.enabled)
    def rng_(s, lo, hi, a=0, c=1):
        r = N("ShaderNodeMapRange"); L(s, r.inputs[0]); [setattr(r.inputs[k+1], "default_value", v) for k, v in enumerate((lo, hi, a, c))]; return r.outputs[0]
    def op(kind_, a, k=0.): x = N("ShaderNodeMath"); x.operation = kind_; plug(a, x.inputs[0]); plug(k, x.inputs[1]); return x.outputs[0]
    mul = lambda a, k: op("MULTIPLY", a, k); more = lambda a, k: op("MAXIMUM", a, k)
    geo = N("ShaderNodeNewGeometry")
    def noise(s, d=6, stretch=None, rot=(0, 0, 0), detail=.5):
        x = N("ShaderNodeTexNoise"); x.inputs["Scale"].default_value = s; x.inputs["Detail"].default_value = d; x.inputs["Roughness"].default_value = detail; v = geo.outputs["Position"]
        if stretch: mp = N("ShaderNodeMapping"); mp.inputs["Scale"].default_value = stretch; mp.inputs["Rotation"].default_value = rot; L(v, mp.inputs[0]); v = mp.outputs[0]
        L(v, x.inputs["Vector"]); return x.outputs[0]
    def tx(k, cs):
        q = N("ShaderNodeTexImage"); q.projection = "BOX"; q.projection_blend = .25; q.image = img(tex, k, cs); mp = N("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (scale,)*3
        L(geo.outputs["Position"], mp.inputs[0]); L(mp.outputs[0], q.inputs[0]); return q.outputs[0]
    c = (*col, 1); r = rough; me = metal; at = N("ShaderNodeAttribute"); at.attribute_name = "tone"; sp = N("ShaderNodeSeparateColor"); L(at.outputs["Color"], sp.inputs[0]); own, heat = sp.outputs[0], sp.outputs[1]  # own: a number for each part. heat: how far along the bell
    if tex: c = mix(.75, c, mix(1., tx("color", "sRGB"), c, "MULTIPLY")); r = tx("rough", "Non-Color")
    if wear:
        bv = N("ShaderNodeBevel"); bv.samples = 4; bv.inputs[0].default_value = .011+.012*AGE; dt = N("ShaderNodeVectorMath"); dt.operation = "DOT_PRODUCT"; L(bv.outputs[0], dt.inputs[0]); L(geo.outputs["Normal"], dt.inputs[1]); edge = rng_(dt.outputs["Value"], .995, .86)  # 1 where a hand or a rock would touch first
        ao = N("ShaderNodeAmbientOcclusion"); ao.samples = 5; ao.inputs["Distance"].default_value = .16; nook = rng_(ao.outputs["AO"], .96, .42)  # 1 where a cloth never reaches
        pos = N("ShaderNodeSeparateXYZ"); L(geo.outputs["Position"], pos.inputs[0]); nor = N("ShaderNodeSeparateXYZ"); L(geo.outputs["Normal"], nor.inputs[0]); work = mul(rng_(pos.outputs[0], DUST[0], DUST[1]), rng_(pos.outputs[2], DUST[2], DUST[3], .18, 1))  # 1 where she faces the rock
        fine, mid = noise(46, 5, detail=.7), noise(6.5, 8, detail=.62)
    if kind == "paint" and wear:
        c = mix(rng_(own, 0, 1, 0, .16+.14*AGE), c, (.56, .53, .47, 1), "MULTIPLY"); c = mix(rng_(own, .90, .93, 0, .35), c, (1.18, 1.18, 1.18, 1), "MULTIPLY")  # panels are painted and replaced years apart; one in ten is the newest
        even = .3 if BOAT == "heron" else 1; c = mix(mul(rng_(mid, .30, .72), (.10+.24*AGE)*even), c, (.60, .55, .48, 1), "MULTIPLY"); c = mix(mul(rng_(noise(1.7, 9, (1, 2.6, 1), detail=.68), .52, .60), .22*AGE*even), c, (.47, .43, .37, 1), "MULTIPLY")  # handling, years of it: low contrast, no blots
        g = mul(nook, rng_(mid, .25, .60, .45, 1)); c = mix(mul(g, .45+.35*AGE if BOAT != "heron" else .86), c, (.085, .078, .070, 1))
        if BOAT == "heron": ao2 = N("ShaderNodeAmbientOcclusion"); ao2.samples = 5; ao2.inputs["Distance"].default_value = .7; soot = mul(rng_(ao2.outputs["AO"], .92, .55), rng_(noise(1.3, 5, (.18, 1.6, 1.6), detail=.6), .36, .66)); c = mix(mul(soot, .5), c, (.075, .069, .062, 1))  # the Heron alone, for now: her grime lay in even blots. It sits in the seams, and round whatever stands out of her (vents, thruster blocks) it trails off along her length
        hand = rng_(noise(2.3, 7, (1, 1.6, 1), detail=.66), .40, .62, -1, 1); wipe_ = rng_(noise(3.4, 4, (.7, .7, 7), (.25, .1, .6)), .42, .60, -.5, .5); r = op("ADD", op("ADD", mul(r, .9), mul(hand, .10+.07*AGE)), op("ADD", mul(wipe_, .07+.05*AGE), mul(rng_(own, 0, 1, -1, 1), .06))); r = more(mix(mul(g, .85), r, (.90,)*3+(1,)), .16)  # gloves and cloths polish it, grime dulls it, and no two panels were sprayed the same day  # grime in seams and round fasteners
        dust = mul(mul(work, rng_(fine, .34, .62, .25, 1)), rng_(mid, .28, .66, .35, 1)); face = rng_(op("ADD", nor.outputs[0], mul(nor.outputs[2], .8)), .5, -.9, .25, 1); dust = mul(mul(dust, face), .25+.70*AGE); c = mix(dust, c, (.155, .145, .132, 1))
        scr = more(rng_(noise(4.2, 3, (1, 26, 26), (.5, .35, .6)), .690, .715), rng_(noise(5.1, 3, (24, 1.2, 24), (.3, .7, .2)), .705, .728)); hit = mul(scr, rng_(noise(.8, 2), .56-.12*AGE, .66-.12*AGE)); c = mix(mul(hit, .25+.55*AGE), c, (.36, .35, .33, 1))  # scrapes from tethers and tools, in a few places
        rub = mul(edge, rng_(noise(17, 6, detail=.7), .60-.16*AGE*wear, .68-.12*AGE*wear)); pit = mul(mul(rng_(noise(27, 4, detail=.6), .70-.05*AGE, .715-.05*AGE), work), rng_(noise(2.2, 3), .50, .58)); bare = more(rub, mul(pit, .3+.7*AGE)); c = mix(bare, c, (.43, .42, .405, 1)); me = mul(bare, .85); r = mix(bare, mix(mul(dust, .9), r, (.85,)*3+(1,)), (.38, .38, .38, 1))
    elif kind == "metal":
        rub = more(mul(edge, rng_(noise(14, 6), .40, .60)), mul(rng_(noise(5, 3, (1, 22, 22), (.2, .5, .1)), .60, .66), rng_(mid, .42, .56))); g = mul(nook, .8); c = mix(mul(rng_(mid, .35, .65), .55), c, (.50, .46, .42, 1), "MULTIPLY"); c = mix(mul(mul(rng_(fine, .38, .62), rng_(mid, .40, .62)), .55), c, (.10, .092, .082, 1)); c = mix(g, c, (.055, .050, .045, 1)); c = mix(rub, c, (.62, .60, .575, 1)); dull = mul(g, 1.); me = op("SUBTRACT", metal, mul(dull, .7)); r = mix(rub, mix(g, (rough+.16,)*3+(1,), (.85,)*3+(1,)), (.27,)*3+(1,))
    elif kind == "nozzle":  # niobium with a silicide coat: grey, straw and blue where the heat was, sooted inside and at the lip
        rp = N("ShaderNodeValToRGB"); e = rp.color_ramp.elements; e[0].position = 0; e[0].color = (.15, .135, .125, 1); e[1].position = 1; e[1].color = (.19, .175, .165, 1)
        for q_, k_ in ((.16, (.30, .20, .115, 1)), (.27, (.215, .125, .10, 1)), (.36, (.105, .105, .145, 1)), (.47, (.15, .165, .185, 1)), (.62, (.21, .20, .19, 1)), (.93, (.125, .115, .108, 1))): z = e.new(q_); z.color = k_
        L(op("ADD", heat, rng_(noise(3.1, 5), 0, 1, -.045, .045)), rp.inputs[0]); c = rp.outputs[0]; ao2 = N("ShaderNodeAmbientOcclusion"); ao2.samples = 5; ao2.inputs["Distance"].default_value = 1.1; ins = rng_(ao2.outputs["AO"], .62, .30); c = mix(mul(ins, rng_(noise(5, 5, (.25, 3, 3)), .30, .70, .66, .86)), c, (.035, .033, .032, 1)); c = mix(mul(rng_(noise(9, 6, (.12, 3, 3)), .45, .75), .16), c, (.09, .083, .078, 1)); me = 0.; r = mix(ins, mix(rng_(noise(8, 5), .35, .65), (.57,)*3+(1,), (.62,)*3+(1,)), (.80,)*3+(1,))  # the silicide coat is a dull grey glaze, not bare metal: in the Sun and in shadow it reads as the same part
    elif kind == "cloth":
        wv = N("ShaderNodeTexWave"); wv.inputs["Scale"].default_value = 95; L(geo.outputs["Position"], wv.inputs["Vector"]); ao.inputs["Distance"].default_value = .05; c = mix(mul(rng_(mid, .3, .7), .10+.22*AGE), c, (.62, .57, .50, 1), "MULTIPLY"); c = mix(mul(wv.outputs[1], .10), c, (.72, .70, .67, 1), "MULTIPLY"); c = mix(mul(nook, .40+.25*AGE), c, (.13, .118, .10, 1)); c = mix(mul(mul(work, rng_(fine, .35, .62, .2, 1)), .25+.35*AGE), c, (.17, .158, .142, 1)); r = mix(rng_(fine, .3, .7), (rough-.06,)*3+(1,), (min(1, rough+.08),)*3+(1,))
    plug(c, b.inputs["Base Color"]); plug(me, b.inputs["Metallic"])
    if isinstance(r, bpy.types.NodeSocket): L(r, b.inputs["Roughness"])
    else: L(rng_(noise(3, 8), .3, .7, max(.02, rough-.08), rough+.08), b.inputs["Roughness"])
    b.inputs["Specular IOR Level"].default_value = spec
    if bump: q = N("ShaderNodeBump"); q.inputs["Distance"].default_value = bump; L(tx("height", "Non-Color"), q.inputs["Height"]); L(q.outputs[0], b.inputs["Normal"])
    if tex or kind != "paint" or wear: m["bake"] = 1
    return m
WHITE = mat("paint_white", (.74, .725, .69), .5, tex="paint", wear=.9, dirt=.45, bump=.0006); ORANGE = mat("paint_orange", (.43, .115, .035), .55, tex="paint", wear=.9, dirt=.5, bump=.0006)
GREY = mat("paint_grey", (.20, .205, .21), .55, tex="paint", wear=.8, dirt=.4); ALU = mat("aluminium", (.50, .50, .50), .55, .55); STEEL = mat("steel", (.30, .29, .28), .45, .7); DARK = mat("black_anodised", (.025, .025, .027), .45, 0)
NOZ = mat("nozzle_heat", (.20, .185, .175), .58, 0, wear=.5, kind="nozzle"); WORN = mat("steel_worn", (.33, .32, .305), .40, .95, wear=1, kind="metal"); FOIL = mat("mli_foil", (1, .98, .95), .3, 1, tex="foil", scale=.75, bump=.012); RAD = mat("radiator", (.045, .046, .05), .6, 0); YEL = mat("eva_yellow", (.72, .42, .03), .5, tex="paint", wear=.6); CABLE = mat("cable_sleeve", (.07, .066, .06), .7)
BLANKET = mat("cloth_blanket", (.64, .62, .565), .84, wear=.5, kind="cloth"); TAPE = mat("cloth_tape", (.40, .385, .35), .78, wear=.5, kind="cloth"); STRAP = mat("cloth_strap", (.105, .115, .10), .80, wear=.5, kind="cloth"); PADDING = mat("cloth_pad", (.045, .047, .050), .86, wear=.5, kind="cloth"); SUIT = mat("cloth_suit", (.60, .585, .545), .82, wear=.5, kind="cloth"); BOOT = mat("cloth_boot", (.075, .076, .078), .72, wear=.5, kind="cloth")
HELMET = mat("paint_helmet", (.70, .69, .66), .34, wear=.4); VISOR = mat("visor_gold", (.34, .215, .075), .10, 1, wear=.0); VISOR["bake"] = 1; INK = mat("paint_ink", (.028, .028, .030), .55); INK["bake"] = 1; CHALK = mat("paint_chalk", (.62, .61, .58), .55); CHALK["bake"] = 1
GLASS = bpy.data.materials.new("window"); gt = GLASS.node_tree; go = next(n for n in gt.nodes if n.type == "OUTPUT_MATERIAL"); gx = gt.nodes.new("ShaderNodeMixShader"); gx.inputs[0].default_value = .10
ga = gt.nodes.new("ShaderNodeBsdfTransparent"); ga.inputs[0].default_value = (.62, .60, .55, 1); gb = gt.nodes.new("ShaderNodeBsdfGlossy"); gb.inputs["Roughness"].default_value = .03; gt.links.new(ga.outputs[0], gx.inputs[1]); gt.links.new(gb.outputs[0], gx.inputs[2]); gt.links.new(gx.outputs[0], go.inputs[0])
LENS = mat("lens", (.01, .012, .02), .03, 0, spec=1)
LINER = mat("cabin_liner", (.36, .355, .335), .78, wear=.3); LINER["bake"] = 1; LAMP = bpy.data.materials.new("lamp"); lb = next(n for n in LAMP.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); lb.inputs["Emission Color"].default_value = (1, .95, .88, 1); lb.inputs["Emission Strength"].default_value = 9
# ---------------------------------------------------------------- builders
_tones = np.random.default_rng(77)
def tone(me, heat=None):  # a number of its own for every part, and for a bell how far along it a point is
    a = me.color_attributes.get("tone") or me.color_attributes.new("tone", "FLOAT_COLOR", "POINT"); k = float(_tones.random()); n = len(me.vertices); d = np.zeros((n, 4), np.float32); d[:, 0] = k; d[:, 3] = 1
    if heat is not None: d[:, 1] = heat
    a.data.foreach_set("color", d.ravel())
def add(name, bm, m, bevel=.012, smooth=False, seg=2):
    me = bpy.data.meshes.new(name); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); tone(me); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    for x in (m if isinstance(m, (list, tuple)) else [m]): me.materials.append(x)
    if bevel: b = o.modifiers.new("bev", "BEVEL"); b.width = bevel; b.segments = seg; b.limit_method = "ANGLE"; b.angle_limit = math.radians(32); b.harden_normals = True
    me.shade_smooth() if smooth or bevel else None
    return o
def frame(a, b, up=V((0, 0, 1))):
    z = (b-a).normalized(); x = up.cross(z); x = x.normalized() if x.length > 1e-3 else V((1, 0, 0)); return Matrix((x, z.cross(x), z)).transposed().to_4x4()
def box(name, c, s, m, bevel=.015, rot=None):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=s, verts=bm.verts); o = add(name, bm, m, bevel); o.location = c
    if rot: o.rotation_euler = rot
    return o
def rod(name, a, b, r, m, r2=None, seg=20, bevel=0, up=V((0, 0, 1))):
    a, b = V(a), V(b); bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=(b-a).length); o = add(name, bm, m, bevel or min(.012, r*.2)); o.matrix_world = Matrix.Translation((a+b)/2)@frame(a, b, up); return o
def beam(name, a, b, w, h, m, bevel=.012, up=V((0, 0, 1))):
    a, b = V(a), V(b); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=(w, h, (b-a).length), verts=bm.verts); o = add(name, bm, m, bevel); o.matrix_world = Matrix.Translation((a+b)/2)@frame(a, b, up); return o
def lathe(name, prof, m, seg=96, axis=V((1, 0, 0)), at=V(), smooth=True):
    """prof: list of (x along axis, radius)."""
    bm = bmesh.new(); R = [[bm.verts.new((x, r*math.cos(t), r*math.sin(t))) for t in np.linspace(0, 2*math.pi, seg, endpoint=False)] for x, r in prof]
    for p, q in zip(R, R[1:]):
        for i in range(seg): bm.faces.new((p[i], p[(i+1) % seg], q[(i+1) % seg], q[i]))
    o = add(name, bm, m, 0, smooth); o.data.set_sharp_from_angle(angle=math.radians(38))
    if name in ("bell", "bell_hoop"): x0, x1 = _heat if name == "bell_hoop" else (min(p[0] for p in prof), max(p[0] for p in prof)); tone(o.data, [(v.co.x-x0)/(x1-x0) for v in o.data.vertices]); globals()["_heat"] = (x0, x1)
    elif m is NOZ: tone(o.data, .12 if name == "chamber" else .55)
    o.matrix_world = Matrix.Translation(at)@V((1, 0, 0)).rotation_difference(axis).to_matrix().to_4x4(); return o
def hose(name, pts, r, m):
    c = bpy.data.curves.new(name, "CURVE"); c.dimensions = "3D"; c.bevel_depth = r; c.bevel_resolution = 3; s = c.splines.new("NURBS"); s.points.add(len(pts)-1); s.use_endpoint_u = True; s.order_u = 4
    for p, q in zip(s.points, pts): p.co = (*q, 1)
    c.materials.append(m); o = bpy.data.objects.new(name, c); sc.collection.objects.link(o); return o
def mark(g, pivot=(0, 0, 0)):
    """Tag everything built since the last mark, so the game export knows which parts move together."""
    for o in sc.objects:
        if "grp" not in o: o["grp"] = g; o["pivot"] = tuple(pivot)
bolt_me = None
def bolts(pts, n, r=.011):
    """Flush fasteners along panel edges."""
    global bolt_me
    if bolt_me is None: bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=1, radius2=.8, depth=.5); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.z < -.9], context="FACES_ONLY"); bolt_me = bpy.data.meshes.new("bolt"); bm.to_mesh(bolt_me); bm.free(); bolt_me.materials.append(ALU)
    for p in pts: o = bpy.data.objects.new("bolt", bolt_me); sc.collection.objects.link(o); o.matrix_world = Matrix.Translation(p)@V((0, 0, 1)).rotation_difference(n).to_matrix().to_4x4()@Matrix.Scale(r, 4)
def panel(name, q, m, inset=.012, th=.02, pitch=.24, screws=True):
    """One removable hull panel: thin slab with a real gap to its neighbours."""
    q = [V(p) for p in q]; c = sum(q, V())/len(q); n = (q[1]-q[0]).cross(q[-1]-q[0]).normalized()
    if n.dot(c-V((-6.4, 0, 0))) < 0: q = q[::-1]; n = -n
    q = [p+(c-p).normalized()*inset for p in q]; bm = bmesh.new(); f = bm.faces.new([bm.verts.new(p+n*th) for p in q]); g = bmesh.ops.extrude_face_region(bm, geom=[f]); bmesh.ops.translate(bm, vec=-n*th, verts=[x for x in g["geom"] if isinstance(x, bmesh.types.BMVert)])
    add(name, bm, m, .006); 
    if screws:
        for a, b in zip(q, q[1:]+q[:1]):
            L = (b-a).length; k = int(L/pitch); i = [p+(c-p).normalized()*.045 for p in (a, b)]
            if k > 1: bolts([i[0].lerp(i[1], (j+.5)/k)+n*(th+.001) for j in range(k)], n)
    return c, n
def lerpq(q, u0, u1, v0, v1):
    f = lambda u, v: q[0].lerp(q[1], u).lerp(q[3].lerp(q[2], u), v); return [f(u0, v0), f(u1, v0), f(u1, v1), f(u0, v1)]
exec((ROOT/"art/blender/cab.py").read_text())
# ---------------------------------------------------------------- crew cabin: pressure shell under removable panels
def ring(x, w, lo, hi, c, ct): return [V((x, y, z)) for y, z in ((-w, lo+c), (-w, hi-ct), (-w+ct*.9, hi), (w-ct*.9, hi), (w, hi-ct), (w, lo+c), (w-c, lo), (-w+c, lo))]
S = [ring(-9.0, 1.05, -.95, -.05, .38, .30), ring(-7.55, 1.72, -1.55, 1.45, .62, .78), ring(-5.7, 1.80, -1.6, 1.62, .66, .74), ring(-4.0, 1.06, -1.06, 1.06, .34, .34)]
bm = bmesh.new(); R = [[bm.verts.new((p.x, p.y*.965, p.z*.965)) for p in s] for s in S]
for a, b in zip(R, R[1:]):
    for i in range(8):
        if (a is R[0] and i in (1, 2, 3)) or (a is R[1] and i in (1, 3)): continue  # openings behind the windows
        bm.faces.new((a[i], a[(i+1) % 8], b[(i+1) % 8], b[i]))
bm.faces.new(R[0]); bm.faces.new(R[-1]); add("pressure_shell", bm, LINER, 0)
# what you can see through the glass: seat, console, stowage, one work lamp
box("cabin_floor", (-6.3, 0, -.72), (2.9, 2.9, .04), GREY, 0); cabin(-6.55, -.70, (0,), 1.75, (-7.57, .04), roof=1.44)
box("aft_bulkhead", (-4.95, 0, .2), (.05, 2.6, 2.0), LINER, .02); lathe("aft_door", [(0, 0), (0, .40), (.03, .42), (.05, .38), (.05, .10), (.09, .09), (.09, 0)], GREY, 48, -X_, V((-4.98, 0, .25)))  # through to the tunnel
for y in (-1.22, 1.22):  # stowage: soft bags strapped into a tube rack each side of the seat
    [wrap((-5.55, y, z), (.92, .46, .44), seed=int(z*9+y), pitch=.23, puff=.018) for z in (-.42, .06, .54)]; [rod("rack", (x, y-math.copysign(.27, y), -.70), (x, y-math.copysign(.27, y), .84), .013, ALU, seg=10) for x in (-6.05, -5.05)]; [rod("rack", (-6.05, y-math.copysign(.27, y), z), (-5.05, y-math.copysign(.27, y), z), .011, ALU, seg=10) for z in (-.18, .30, .80)]
for y in (-.95, .95): wrap((-5.35, y, .98), (.50, .55, .40), seed=int(y*7), pitch=.27, strap=False)  # bedding and food, in nets under the roof
def window(q, k):
    """Three-part window: painted frame, bolted retainer, coated pane."""
    q = [V(p) for p in q]; c = sum(q, V())/4; n = (q[1]-q[0]).cross(q[3]-q[0]).normalized(); In = lambda d: [p+(c-p).normalized()*d for p in q]
    for nm, a, b, h0, m in (("frame", .012, .17, .05, WHITE), ("retainer", .17, .235, .035, GREY)):
        bm = bmesh.new(); vs = [[bm.verts.new(p+n*h) for p in In(d)] for d, h in ((a, 0), (a, h0), (b, h0), (b, -.03))]
        for x, y in zip(vs, vs[1:]):
            for i in range(4): bm.faces.new((x[i], x[(i+1) % 4], y[(i+1) % 4], y[i]))
        add(f"win_{nm}_{k}", bm, m, .007)
    e = In(.2); [bolts([e[i].lerp(e[(i+1) % 4], (j+.5)/9)+n*.036 for j in range(9)], n, .013) for i in range(4)]
    bm = bmesh.new(); bm.faces.new([bm.verts.new(p+n*.004) for p in In(.22)]); add(f"win_pane_{k}", bm, GLASS, 0)
k = 0
for s, (a, b) in enumerate(zip(S, S[1:])):
    for i in range(8):
        q = [b[i], b[(i+1) % 8], a[(i+1) % 8], a[i]]; q = [V(p) for p in q]; c = sum(q, V())/4; n = (q[1]-q[0]).cross(q[3]-q[0])
        if n.dot(c-V((c.x+.3, 0, 0))) < 0: q = [q[1], q[0], q[3], q[2]]
        if s == 0 and i in (1, 2, 3): window(q, k); k += 1; continue
        if s == 1 and i in (1, 3): window(lerpq(q, 0, 1, .42, 1), k); k += 1; q = lerpq(q, 0, 1, 0, .42); z_ = V((0, -math.copysign(.10, sum(p.y for p in q)), 0)); bm = bmesh.new(); bm.faces.new([bm.verts.new(p+z_) for p in lerpq(q, 0, 1, 0, 1.25)]); add("cabin_liner", bm, LINER, 0)
        nu, nv = max(1, round((q[1]-q[0]).length/1.3)), max(1, round((q[3]-q[0]).length/1.0))
        for u in range(nu):
            for v in range(nv):
                if s == 2 and i in (1, 3, 5, 6, 7): blanket([p for p in lerpq(q, u/nu, (u+1)/nu, v/nv, (v+1)/nv)], seed=s*31+i*7+u*3+v, lift=.012); continue  # behind the crew the hull is only insulated: nobody treads there
                m = ORANGE if (s == 0 and i in (0, 4)) or (s == 1 and i in (0, 4) and v == nv-1) or (s == 2 and i in (0, 2, 4) and v == nv-1) else GREY if (s, i, u, v) in ((1, 0, 0, 0), (2, 6, 0, 0)) else WHITE; panel(f"hull_{s}{i}{u}{v}", lerpq(q, u/nu, (u+1)/nu, v/nv, (v+1)/nv), m)
panel("nose", [S[0][j] for j in (0, 1, 4, 5)][::-1], WHITE)
def rail(a, b, n):
    """EVA handrail: how a crew member moves along the hull."""
    a, b, n = V(a), V(b), V(n).normalized(); rod("rail", a+n*.09, b+n*.09, .016, YEL); [rod("rail_post", p, p+n*.09, .018, ALU) for p in (a.lerp(b, .06), a.lerp(b, .94))]
rail((-5.5, -1.80, -.2), (-4.4, -1.36, -.15), (.35, -1, 0)); rail((-6.9, -.35, 1.60), (-5.2, -.35, 1.55), (0, 0, 1)); rail((-6.9, .35, 1.60), (-5.2, .35, 1.55), (0, 0, 1)); rail((-7.3, -1.78, -.75), (-6.0, -1.83, -.75), (0, -1, 0))
hatch = V((-6.05, 0, 1.63)); lathe("hatch", [(0, 0), (.09, .30), (.11, .40), (.10, .47), (.03, .50), (0, .56), (-.03, .56)], WHITE, axis=V((0, 0, 1)), at=hatch); bolts([hatch+V((.52*math.cos(t), .52*math.sin(t), .02)) for t in np.linspace(0, 6.28, 20, endpoint=False)], V((0, 0, 1)), .016)
for y in (-.55, .55): # work lamps
    p = V((-8.55, y, -1.12)); box("lamp_body", p, (.30, .24, .20), GREY, .02, (0, -.35, 0)); box("lamp_face", p+V((-.15, 0, -.05)), (.02, .18, .13), LAMP, .004, (0, -.35, 0))
def side(s, i, x, z, text, size, m=None, align="CENTER"):
    """Lettering on a cabin side: which section, which face, where along the hull and how high."""
    a, b = S[s], S[s+1]; o = a[i]; e1, e2 = (b[i]-o), (a[(i+1) % 8]-o); n = e1.cross(e2).normalized(); n = n if n.dot(o-V((o.x, 0, 0))) > 0 else -n; k = (x-o.x)/e1.x; p = o+e1*k; q = a[(i+1) % 8]+(b[(i+1) % 8]-a[(i+1) % 8])*k; at = p.lerp(q, (z-p.z)/(q.z-p.z)); label(text, at, n, Z_-n*n.z, size, m, align, .0235)
for i in (0, 4):
    x_ = -6.95 if S[1][i].y > 0 else -6.62; side(1, i, x_, -.10, "WREN", .46, CHALK); side(1, i, x_, -.47, "CERES  YARD 3", .105, CHALK); side(2, i, -5.05, -.62, "G. NIEMI", .10, INK)
label("ENTER HERE", hatch+V((.80, 0, .012)), Z_, X_, .075, INK, lift=.022); label("TETHER", V((-5.02, -1.60, -.42)), V((-.40, -1, 0)), Z_, .065, INK, lift=.03)
mark("cabin")
# ---------------------------------------------------------------- truss spine: carries thrust from engine to cabin
H = .86; X = np.linspace(-4.0, 4.4, 7); cor = [(-H, -H), (-H, H), (H, H), (H, -H)]
lathe("fwd_ring", [(-.06, .9), (-.06, 1.22), (.06, 1.22), (.06, .9)], ALU, 64, at=V((-3.93, 0, 0)))
for y, z in cor: rod("longeron", (X[0], y, z), (X[-1], y, z), .062, WHITE)
for j, x in enumerate(X):
    for a, b in zip(cor, cor[1:]+cor[:1]):
        rod("batten", (x, *a), (x, *b), .042, WHITE)
        if j < 6: p, q = (a, b) if j % 2 else (b, a); rod("diagonal", (x, *p), (X[j+1], *q), .034, WHITE)
    for y, z in cor: box("node", (x, y, z), (.19, .17, .17), ALU, .02); bolts([V((x+d, y*1.0+math.copysign(.086, y), z+e)) for d in (-.06, .06) for e in (-.05, .05)], V((0, math.copysign(1, y), 0)), .014)
for k, (x, y, z, s) in enumerate(((-3.2, -.35, -.42, (.9, .55, .5)), (-3.2, .4, -.4, (.8, .5, .55)), (-1.9, -.42, -.45, (.7, .45, .42)), (-1.75, .3, .35, (.95, .6, .4)), (.2, -.4, -.5, (.7, .45, .35)), (-3.1, -.2, .42, (.7, .8, .35)))): # avionics and batteries
    if k % 3: wrap((x, y, z), s, seed=k, pitch=.23); continue  # what must stay warm goes in a sewn cover
    box("avionics", (x, y, z), s, GREY, .02); [box("cooling_fin", (x-s[0]*.35+j*s[0]*.1, y, z+s[2]/2+.02), (.012, s[1]*.8, .05), ALU, .002) for j in range(8)]; bolts([V((x+sx*s[0]*.44, y+math.copysign(s[1]/2+.002, y), z+sz*s[2]*.4)) for sx in (-1, 1) for sz in (-1, 1)], V((0, math.copysign(1, y), 0)), .016)
for y in (-.42, .42): lathe("helium_bottle", [(-.62, 0), (-.6, .1), (-.5, .21), (-.36, .26), (.36, .26), (.5, .21), (.6, .1), (.62, 0)], CABLE, at=V((-.55, y, .38))) # pressurises the tanks
for k in range(7): # propellant lines and harness, clipped to the longerons
    y, z = -.62+.2*k, -.70+(.05 if k % 2 else 0); r = .035 if k < 3 else .018; hose("line", [(-4, y, z), (-2.5, y, z), (-1, y+.04*(k % 3), z+.03), (1, y, z), (2.6, y, z), (4.5, y*.8, z*.7)], r, ALU if k < 3 else CABLE)
# ---------------------------------------------------------------- propellant tanks: crumpled insulation under straps
def tank(c, r, seed):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=8, radius=1); d = np.array([v.co for v in bm.verts], np.float32); p = d*r
    w = p+nz.fbm(p, 2, 3, .5, seed)[:, None]*.12; d1, d2, i = nz.cells(w, 3.2, seed); h = (np.abs(nz.fbm(w, 2.6, 4, .55, seed+3)))*-.030+(i-.5)*.016*np.clip((d2-d1)*3, 0, 1)-.012*np.exp(-((d2-d1)/.05)**2)
    for ax in range(3): h = h*(1-np.exp(-(d[:, ax]/.03)**2)*.8)
    p = p+d*h[:, None]
    for v, q in zip(bm.verts, p): v.co = q
    o = add("tank_mli", bm, FOIL, 0, True); o.location = c
    for ax in ((1, 0, 0), (0, 0, 1)): lathe("tank_strap", [(-.045, r-.02), (-.045, r+.016), (.045, r+.016), (.045, r-.02)], ALU, 128, V(ax), c)
    s = math.copysign(1, c.y)
    for dx in (-1, 1):
        for z in (-H, H): rod("tank_strut", (c.x+dx*1.4, s*H, z), (c.x+dx*.45, c.y-s*r*.62, c.z+z*.72), .040, WHITE)
    hose("feed", [(c.x+.2, c.y, c.z-r), (c.x+.3, c.y, c.z-r-.18), (c.x+.6, c.y*.8, -1.25), (c.x+1.2, s*.7, -.9), (c.x+2, s*.4, -.6)], .045, ALU); lathe("sump", [(-.12, .0), (-.12, .16), (.08, .2)], ALU, 32, V((0, 0, 1)), c+V((.2, 0, -r)))
tank(V((2.0, -2.02, .05)), 1.22, 3); tank(V((2.0, 2.02, .05)), 1.22, 8)
# ---------------------------------------------------------------- radiators: shed heat from the cutter and reactor
def radiator(x, y, lean):
    M = Matrix.Translation((x, y, H+.32))@Euler((lean, 0, 0)).to_matrix().to_4x4(); W, Hh = 2.5, 2.35
    def loc(o): o.matrix_world = M@o.matrix_world; return o
    loc(box("rad_core", (0, 0, .35+Hh/2), (W, .035, Hh), RAD, .004)).matrix_world = M@Matrix.Translation((0, 0, .35+Hh/2))
    for j in range(4):  # a flat panel with its coolant lines let in nearly flush: 46 thin fins drew as a flickering grid at any distance
        o = box("rad_fin", (0, 0, 0), (.06, .047, Hh-.1), RAD, .004); o.matrix_world = M@Matrix.Translation((-W/2+W*(j+.5)/4, 0, .35+Hh/2))
    for a, b in (((-W/2, .35), (W/2, .35)), ((-W/2, .35+Hh), (W/2, .35+Hh)), ((-W/2, .35), (-W/2, .35+Hh)), ((W/2, .35), (W/2, .35+Hh))): rod("rad_frame", M@V((a[0], 0, a[1])), M@V((b[0], 0, b[1])), .038, ALU)
    for dx in (-.8, .8): rod("rad_leg", M@V((dx, 0, .35)), V((x+dx, math.copysign(H, y), H)), .036, WHITE); rod("rad_hinge", M@V((dx-.14, 0, .35)), M@V((dx+.14, 0, .35)), .065, STEEL)
    hose("coolant", [M@V((-.8, .05, .35)), M@V((-.9, .12, .1)), (x-.9, y*.8, H+.1), (x-.9, y*.6, .7)], .022, CABLE)
radiator(-2.3, -.62, .22); radiator(-2.3, .62, -.22)
# ---------------------------------------------------------------- engine section
lathe("aft_drum", [(4.42, .95), (4.42, 1.16), (4.5, 1.2), (5.02, 1.2), (5.03, 1.185), (5.05, 1.2), (5.55, 1.2), (5.56, 1.185), (5.58, 1.2), (6.1, 1.2), (6.2, 1.12), (6.2, .5)], WHITE); lathe("aft_band", [(5.05, 1.2), (5.05, 1.206), (5.55, 1.206), (5.55, 1.2)], ORANGE)
for x in (4.62, 4.95, 5.12, 5.48, 5.66, 6.02): bolts([V((x, 1.203*math.cos(t), 1.203*math.sin(t))) for t in np.linspace(0, 6.283, 40, endpoint=False)], V((1, 0, 0)), .012)
lathe("thrust_cone", [(6.2, .8), (6.45, .46), (6.62, .40), (6.62, .28)], STEEL); [label("HOT AFTER BURN", V((5.80, y, -.18)), V((0, y, -.18)), Z_, .085, INK, lift=.03) for y in (-1.19, 1.19)]; lathe("chamber", [(6.6, .0), (6.6, .26), (6.68, .30), (7.0, .30), (7.14, .24), (7.26, .165), (7.34, .16)], NOZ)
bell = lambda e: [(7.34+1.66*t, .16+.80*math.sin(t*math.pi/2)**.86*(1-.12*t)+e) for t in np.linspace(0, 1, 40)]; lathe("bell", bell(0)+bell(-.022)[::-1], NOZ, 160)
for t in (.12, .34, .62, .985): x, r = 7.34+1.66*t, .16+.80*math.sin(t*math.pi/2)**.86*(1-.12*t); lathe("bell_hoop", [(x-.02, r-.01), (x-.02, r+.024), (x+.02, r+.024), (x+.02, r-.01)], NOZ, 128)
for t in np.linspace(.4, 6.683, 4, endpoint=False): # gimbal struts and pump plumbing
    c, s = math.cos(t), math.sin(t); rod("gimbal_actuator", (6.2, .86*c, .86*s), (6.75, .5*c, .5*s), .05, STEEL); rod("actuator_rod", (6.7, .53*c, .53*s), (7.08, .30*c, .30*s), .027, ALU); hose("prop_line", [(6.2, .6*math.cos(t+.7), .6*math.sin(t+.7)), (6.45, .72*math.cos(t+.7), .72*math.sin(t+.7)), (6.8, .5*math.cos(t+.8), .5*math.sin(t+.8)), (7.0, .28*math.cos(t+.9), .28*math.sin(t+.9))], .038, ALU)
rod("turbopump", (6.36, -.62, .28), (6.86, -.62, .28), .15, STEEL)
for t in np.radians((45, 135, 225, 315)): # attitude thrusters
    c, s = math.cos(t), math.sin(t); p = V((5.85, 1.34*c, 1.34*s)); n = V((0, c, s)); w = V((0, -s, c)); rod("rcs_pod", p-n*.14, p+n*.10, .13, GREY)
    for d in (V((1, 0, 0)), V((-1, 0, 0)), w, -w): q = p+n*.06+d*.10; lathe("rcs_bell", [(0, .03), (.05, .032), (.12, .055), (.20, .078), (.20, .072), (.06, .025)], NOZ, 28, d, q)
# ---------------------------------------------------------------- ore basket: holds loads that weigh nothing but still have momentum
top = [V((x, y, -1.75)) for x, y in ((-2.7, -1.2), (2.9, -1.2), (3.3, -.8), (3.3, .8), (2.9, 1.2), (-2.7, 1.2), (-3.1, .8), (-3.1, -.8))]; bot = [V((p.x*.74, p.y*.62, -3.05)) for p in top]
for r, rad in ((top, .055), (bot, .04)): [rod("basket_rim", a, b, rad, ALU) for a, b in zip(r, r[1:]+r[:1])]
for a, b in zip(top, bot): rod("basket_rib", a, b, .036, ALU)
for x in (-1, .9): [rod("basket_rib", (x, s*1.2, -1.75), (x*.74, s*.744, -3.05), .036, ALU) for s in (-1, 1)]; rod("basket_floor", (x*.74, -.744, -3.05), (x*.74, .744, -3.05), .03, ALU)
def net(q):
    q = [V(p) for p in q]; nu, nv = max(2, int((q[1]-q[0]).length/.085)), max(2, int((q[3]-q[0]).length/.085)); bm = bmesh.new(); f = lambda u, v: q[0].lerp(q[1], u).lerp(q[3].lerp(q[2], u), v); r = .011*.62; n = (q[1]-q[0]).cross(q[3]-q[0]).normalized()
    def cord(a, b):  # three-sided, open at the ends: they are buried in the knots
        d = (b-a).normalized(); x = d.cross(n); R = [[bm.verts.new(p+(x*math.cos(t)+n*math.sin(t))*r) for t in (math.pi/2, math.pi*7/6, math.pi*11/6)] for p in (a, b)]; [bm.faces.new((R[0][k], R[0][(k+1) % 3], R[1][(k+1) % 3], R[1][k])) for k in range(3)]
    P = lambda i, j: f(i/nu, j/nv)
    for k in range(-nv, nu):  # two sets of straight cords, corner to corner
        for sg in (0, 1): c = [(k+t, t) for t in range(nv+1) if 0 <= k+t <= nu]; c = [(nu-i, j) for i, j in c] if sg else c; len(c) > 1 and [cord(P(*a), P(*b)) for a, b in zip(c, c[1:])]
    o = add("net", bm, STEEL, 0)
for i in range(8): net([top[i], top[(i+1) % 8], bot[(i+1) % 8], bot[i]])
net([bot[0], bot[1], bot[4], bot[5]])
for x in (-2.6, 2.7):
    for s in (-1, 1): rod("basket_hanger", (x, s*H, -H), (x, s*1.15, -1.72), .045, WHITE); rod("basket_brace", (x+(1.1 if x < 0 else -1.1), s*H, -H), (x, s*1.15, -1.72), .032, WHITE); box("latch", (x, s*1.2, -1.72), (.22, .16, .24), YEL, .02)
mark("body")
# ---------------------------------------------------------------- arms
def joint(p, ax, r=.17, w=.36):
    ax = V(ax).normalized(); p = V(p); rod("joint", p-ax*w/2, p+ax*w/2, r, GREY, seg=40, bevel=.018); rod("joint_cap", p-ax*(w/2+.03), p+ax*(w/2+.03), r*.62, STEEL, seg=32); [bolts([p+ax*sd*(w/2+.002)+ (ax.orthogonal().normalized()*(r*.8)).copy()@Matrix.Identity(3) if False else p+ax*sd*(w/2+.002)+Matrix.Rotation(t, 3, ax)@(ax.orthogonal().normalized()*r*.8) for t in np.linspace(0, 6.28, 8, endpoint=False)], ax*sd, .013) for sd in (-1, 1)]
def arm(y, el, wr, head):
    sh = V((-7.2, y, -1.72)); el, wr = V(el), V(wr); ax = (0, 1, 0); box("shoulder", sh+V((0, 0, .12)), (.5, .42, .3), GREY, .03); joint(sh+V((0, 0, -.12)), ax, .2, .42); sh = sh+V((0, 0, -.12)); mark(f'arm_{head}_base', sh)
    d = (el-sh).normalized(); beam("upper_arm", sh+d*.16, el-d*.14, .24, .26, WHITE, .03); beam("arm_band", sh+d*.5, sh+d*.8, .246, .266, ORANGE, .03); mark(f"arm_{head}_upper", sh); joint(el, ax, .165, .36); e = (wr-el).normalized(); beam("forearm", el+e*.14, wr-e*.1, .19, .21, WHITE, .025); rod("forearm_ram", el+e*.25+V((0, 0, .17)), el.lerp(wr, .62)+V((0, 0, .16)), .036, GREY); rod("ram_piston", el.lerp(wr, .6)+V((0, 0, .16)), wr-e*.20+V((0, 0, .145)), .017, ALU); [box("ram_lug", p_, (.07, .075, .09), WORN, .008) for p_ in (el+e*.27+V((0, 0, .13)), wr-e*.20+V((0, 0, .115)))]; [box("hose_clip", el.lerp(wr, u)+V((0, y_, -.02)), (.045, .05, .06), DARK, .006) for u, y_ in ((.35, .115), (.75, .11))]; joint(wr, ax, .13, .28); mark(f"arm_{head}_fore", el)
    hose("arm_harness", [sh+V((.1, .2, .1)), sh.lerp(el, .5)+V((.05, .24, -.05)), el+V((.12, .26, 0)), el.lerp(wr, .5)+V((0, .2, -.12)), wr+V((0, .15, .02))], .026, CABLE); mark(f"arm_{head}_base", sh); return wr, e
wr, e = arm(-.75, (-8.2, -.85, -2.75), (-9.7, -.9, -2.85), "cutter"); a = V((-1, 0, -.12)).normalized(); p = wr+a*.12 # cutter: focusing optics in a cooled barrel
lathe("cutter", [(0, .1), (.02, .19), (.16, .2), (.18, .25), (.52, .25), (.54, .28), (.66, .28), (.68, .25), (.70, .21), (.60, .20)], STEEL, 80, a, p); lathe("cutter_lens", [(.60, .205), (.625, .15), (.64, .08), (.645, 0)], LENS, 64, a, p); [lathe("cutter_fin", [(x, .24), (x, .285), (x+.012, .285), (x+.012, .24)], ALU, 64, a, p) for x in np.linspace(.22, .48, 9)]; box("cutter_camera", p+V((-.3, 0, .33)), (.26, .13, .12), GREY, .015)
mark("arm_cutter_head", wr); wr, e = arm(.75, (-8.1, .95, -2.7), (-9.2, 1.0, -3.25), "grip"); a = V((-1, 0, -.35)).normalized(); rod("palm", wr+a*.1, wr+a*.36, .15, GREY, .19, 40, .02)
def jaws(k, r0, up, wr):  # two jaws for the game to turn: one finger below, two above, hinged where they meet the head. Without JAWS=1 they stay on the head
    if not os.environ.get("JAWS"): return
    n_ = [o for o in sc.objects if "grp" not in o]; lo, hi = wr+k+up*r0, wr+k-up*r0*.5
    for o in n_: low_ = o.get("jaw") == 0; o["grp"] = "jaw_l" if low_ else "jaw_r"; o["pivot"] = tuple(lo if low_ else hi)
if os.environ.get("JAWS"): mark("arm_grip_head", wr)
for i_, t in enumerate((math.pi/2, math.pi*7/6, math.pi*11/6)): # three fingers self-centre on any shape
    had_ = set(sc.objects)
    o1 = V((0, 1, 0)); o2 = a.cross(o1).normalized(); r = o1*math.cos(t)+o2*math.sin(t); b0, b1, b2 = wr+a*.34+r*.15, wr+a*.62+r*.33, wr+a*.95+r*.16; tn = a.cross(r); beam("finger", b0, b1, .085, .10, WHITE, .015, tn); beam("fingertip", b1, b2, .075, .085, WORN, .015, tn); [box("pad_rib", b1.lerp(b2, u)-(r+a*.515).normalized()*.043, (.022, .078, .020), DARK, .003, tuple(Matrix(((b2-b1).normalized(), tn.normalized(), (b2-b1).normalized().cross(tn.normalized()))).transposed().to_euler())) for u in (.30, .42, .54, .66, .78, .90)]; rod("finger_ram", b0+a*.02+r.normalized()*.075, b0.lerp(b1, .55)+r.normalized()*.082, .021, GREY, seg=16); rod("finger_piston", b0.lerp(b1, .5)+r.normalized()*.080, b1+r.normalized()*.050, .011, ALU, seg=12); hose("finger_line", [b0+r.normalized()*.08, b0-a*.12+r.normalized()*.16, wr+r.normalized()*.14], .009, CABLE); rod("knuckle", b0-tn*.07, b0+tn*.07, .058, GREY); rod("knuckle", b1-tn*.065, b1+tn*.065, .052, GREY)
    for o in set(sc.objects)-had_: o["jaw"] = i_
jaws(a*.34, .15, a.cross(V((0, 1, 0))).normalized(), wr)
mark("arm_grip_head", wr)
# ---------------------------------------------------------------- comms and navigation
mast = V((-4.6, .55, 1.35)); rod("mast", mast, mast+V((.1, .1, 1.1)), .03, WHITE); lathe("dish", [(0, .02), (.03, .14), (.09, .28), (.17, .40), (.175, .40), (.10, .275), (.04, .13), (.012, 0)], WHITE, 64, V((-.5, -.4, .8)).normalized(), mast+V((.1, .1, 1.1)))
box("star_tracker", (-4.5, -.5, 1.36), (.34, .22, .2), WHITE, .02, (0, .3, 0)); rod("tracker_baffle", (-4.55, -.5, 1.45), (-4.66, -.5, 1.72), .07, DARK, .09)
mark("body"); say("parts", len(sc.objects))
# ---------------------------------------------------------------- render: one sun, black sky
w = bpy.data.worlds.new("w"); sc.world = w; next(n for n in w.node_tree.nodes if n.type == "BACKGROUND").inputs[1].default_value = 0
sl = bpy.data.lights.new("sun", "SUN"); sl.energy = 5; sl.angle = math.radians(.24); so = bpy.data.objects.new("sun", sl); sc.collection.objects.link(so)
loc, tgt, lens, sun = {"hero": ((-19, -18, 3.2), (-1.5, 0, -.75), 50, (.62, .55, -.56)), "aft": ((15, -13, 5.5), (.9, 0, -.4), 46, (-.45, .75, -.48)), "nose": ((-13.5, -6.2, .2), (-7.4, -.2, -.8), 60, (.55, .70, -.46))}[VIEW]
so.rotation_euler = V(sun).to_track_quat("-Z", "Y").to_euler(); cd = bpy.data.cameras.new("c"); cd.lens = lens; cam = bpy.data.objects.new("c", cd); sc.collection.objects.link(cam); cam.location = loc; cam.rotation_euler = (V(tgt)-V(loc)).to_track_quat("-Z", "Y").to_euler(); sc.camera = cam
sc.render.engine = "CYCLES"; cp = bpy.context.preferences.addons["cycles"].preferences; cp.compute_device_type = "METAL"; cp.get_devices()
for dv in cp.devices: dv.use = dv.type == "METAL"
sc.cycles.device = "GPU"; sc.cycles.samples = SP; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 6; sc.render.resolution_x, sc.render.resolution_y = 1600, 900
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
sc.render.filepath = str(ROOT/"art/renders"/OUT); bpy.ops.render.render(write_still=True); say("rendered")
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/"assets/models/wren.blend"), compress=True); say("saved")
