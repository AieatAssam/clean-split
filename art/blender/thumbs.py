"""Pictures of every machine and every good for the menus, from the same models as the yard. Clear background.
blender -b --factory-startup -P art/blender/thumbs.py -- [only,names]"""
import sys, pathlib; ARG = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []; sys.argv = [a for a in sys.argv if a != "--"][:1]
src = (pathlib.Path(__file__).parent/"yard.py").read_text().split('OUT = ROOT/"assets/game/yard"')[0]; exec(src.replace("pathlib.Path(__file__)", "pathlib.Path(r'%s')" % __file__))
from mathutils import noise
only = ARG[0].split(",") if ARG else None; OUT = ROOT/"assets/ui"; OUT.mkdir(parents=True, exist_ok=True)
sc.render.engine = "CYCLES"; sc.cycles.samples = 96; sc.cycles.use_denoising = True; sc.render.film_transparent = True; sc.render.resolution_x = sc.render.resolution_y = 256; sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
try: p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "METAL"; p.get_devices(); [setattr(d, "use", True) for d in p.devices]; sc.cycles.device = "GPU"
except Exception as e: print("LOG cpu", e)
w = sc.world = bpy.data.worlds.new("w"); w.use_nodes = True; bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND"); bg.inputs[0].default_value = (.55, .58, .62, 1); bg.inputs[1].default_value = .55
def light(rot, e, ang=.06, c=(1, .96, .9)): l = bpy.data.objects.new("s", bpy.data.lights.new("s", "SUN")); l.data.energy = e; l.data.angle = ang; l.data.color = c; l.rotation_euler = rot; sc.collection.objects.link(l)
light((.85, .1, .75), 5.5); light((1.25, 0, -1.9), 1.3, .5, (.75, .85, 1))
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 85
def shoot(name, objs, dirn=(-.62, -1, .62), fill=.90):
    pts = [o.matrix_world @ v.co for o in objs for v in o.data.vertices]; d = V(dirn).normalized(); q = d.to_track_quat("Z", "Y"); R3 = q.to_matrix(); loc = [R3.transposed() @ p for p in pts]
    lo = V((min(p.x for p in loc), min(p.y for p in loc), min(p.z for p in loc))); hi = V((max(p.x for p in loc), max(p.y for p in loc), max(p.z for p in loc))); c = R3 @ ((lo+hi)/2); size = max(hi.x-lo.x, hi.y-lo.y); dist = size/fill/(36/85)+(hi.z-lo.z)/2
    cam.location = c+d*dist; cam.rotation_euler = q.to_euler(); cam.data.clip_end = dist*4; sc.render.filepath = str(OUT/f"{name}.png"); bpy.ops.render.render(write_still=True)
    for o in objs: bpy.data.objects.remove(o)
for n, f in D.items():
    if n in ("ConveyorArm", "Deck", "Pad", "Hab", "Wreck", "Suit", "Rig") and not (only and n in only) or (only and "M_"+n not in only and n not in only): continue
    b = B(); f(b); n == "Suit" and [setattr(sc.render, k, 900) for k in ("resolution_x", "resolution_y")]; shoot("M_"+n, [b.done(n)], (1, -.8, .35) if n == "Suit" else (-.62, -1, .62))
# ------------------------------------------------ goods
def stuff(name, a, c, rough=.6, metal=0, scale=3, sharp=.12, bump=.35, spec=None, trans=0, glow=None, mid=.5):  # two minerals grown through each other, and a broken surface
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; b = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED"); N = t.nodes.new; Lk = t.links.new; tc = N("ShaderNodeTexCoord"); n1 = N("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = scale; n1.inputs["Detail"].default_value = 9; n1.inputs["Roughness"].default_value = .62; Lk(tc.outputs["Object"], n1.inputs["Vector"])
    r = N("ShaderNodeValToRGB"); e = r.color_ramp.elements; e[0].position = mid-sharp; e[1].position = mid+sharp; e[0].color = (*a, 1); e[1].color = (*c, 1); Lk(n1.outputs[0], r.inputs[0]); n2 = N("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = scale*5; n2.inputs["Detail"].default_value = 8; Lk(tc.outputs["Object"], n2.inputs["Vector"]); bp = N("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = .05; Lk(n2.outputs[0], bp.inputs["Height"]); Lk(bp.outputs[0], b.inputs["Normal"]); Lk(r.outputs[0], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal; b.inputs["Transmission Weight"].default_value = trans
    if spec:  # bright metal only where the second mineral is
        mm = N("ShaderNodeMapRange"); mm.inputs["From Min"].default_value = mid-sharp; mm.inputs["From Max"].default_value = mid+sharp; mm.inputs["To Min"].default_value = metal; mm.inputs["To Max"].default_value = spec; Lk(n1.outputs[0], mm.inputs["Value"]); Lk(mm.outputs[0], b.inputs["Metallic"]); rr = N("ShaderNodeMapRange"); rr.inputs["From Min"].default_value = mid-sharp; rr.inputs["From Max"].default_value = mid+sharp; rr.inputs["To Min"].default_value = rough; rr.inputs["To Max"].default_value = .28; Lk(n1.outputs[0], rr.inputs["Value"]); Lk(rr.outputs[0], b.inputs["Roughness"])
    if glow: b.inputs["Emission Color"].default_value = (*glow, 1); b.inputs["Emission Strength"].default_value = 1
    return m
def plain(name, c, rough=.35, metal=0, trans=0, ior=1.45): m = stuff(name, c, tuple(min(1, x*1.12) for x in c), rough, metal, 2, .3, .04, None, trans); next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["IOR"].default_value = ior; return m
def stone(c, r, seed, mat, cuts=9):  # a ball cut by random planes, then roughened: the shape broken rock has
    q = random.Random(seed); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=5, radius=1); pl = [(V((q.gauss(0, 1), q.gauss(0, 1), q.gauss(0, 1))).normalized(), q.uniform(.55, .9)) for _ in range(cuts)]
    for v in bm.verts:
        for n, d in pl:
            k = v.co.dot(n)-d
            if k > 0: v.co -= n*k
        v.co *= 1+.10*noise.noise(v.co*1.7+V((seed, 0, 0)))+.035*noise.noise(v.co*6+V((0, seed, 0)))
        v.co = V((v.co.x*q_s[0], v.co.y*q_s[1], v.co.z*q_s[2]))*r+V(c)
    me = bpy.data.meshes.new("st"); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new("st", me); me.materials.append(mat); [setattr(f, "use_smooth", False) for f in me.polygons]; sc.collection.objects.link(o); return o
q_s = (1.1, .95, .85)
PILE = [((0, 0, .62), .95, 1), ((1.25, .15, .35), .62, 2), ((-1.15, .35, .38), .66, 3), ((.45, -1.05, .22), .46, 4), ((-.6, -.95, .18), .38, 5), ((1.2, -.8, .10), .28, 6)]
def pile(mat, k=0, a=0, b=6): return [stone(c, r, s+k*17, mat) for c, r, s in PILE[a:b]]
def kit(f):
    b = B(); f(b); return [b.done("k")]
def crystal(c, r, h, tilt, mat, n=6):
    bm = bmesh.new(); a = bmesh.ops.create_cone(bm, cap_ends=True, segments=n, radius1=r, radius2=r*.92, depth=h)["verts"]; top = bmesh.ops.create_cone(bm, cap_ends=True, segments=n, radius1=r*.92, radius2=.02, depth=r*1.1)["verts"]; bmesh.ops.translate(bm, vec=(0, 0, h/2+r*.55), verts=top); me = bpy.data.meshes.new("x"); bm.to_mesh(me); bm.free(); me.materials.append(mat); o = bpy.data.objects.new("x", me); o.location = c; o.rotation_euler = tilt; sc.collection.objects.link(o); bpy.context.view_layer.update(); return o
def ingots(mat):
    r = []
    for x, y, z in ((-1.1, 0, 0), (0, 0, 0), (1.1, 0, 0), (-.55, 0, .62), (.55, 0, .62), (0, 0, 1.24)):
        bm = bmesh.new(); g = bmesh.ops.create_cube(bm, size=1)["verts"]
        for v in g: k = .82 if v.co.z > 0 else 1; v.co = V((v.co.x*.98*k, v.co.y*2.5*(k*.5+.5), v.co.z*.56))
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=.05, segments=3, affect="EDGES", profile=.7); me = bpy.data.meshes.new("i"); bm.to_mesh(me); bm.free(); me.materials.append(mat); o = bpy.data.objects.new("i", me); o.location = (x, y+R.uniform(-.05, .05), z); sc.collection.objects.link(o); r.append(o)
    bpy.context.view_layer.update(); return r
def vessel(c, band): return lambda b: (b.tank((0, 0, -1.2), (0, 0, 1.2), 1.15, c, 0), b.cyl((0, 0, -.35), (0, 0, .35), 1.17, band, n=40), b.cyl((0, 0, 1.6), (0, 0, 2.0), .28, "steel"), b.cyl((-.3, 0, 1.95), (.3, 0, 1.95), .08, "dark"), b.frame(1.2, 1.2, -2.0, 1.9, .14, "grey", False))
def frame_(b):
    for k in (-1, 1): b.box((k*1.5, 0, 0), (.24, 2.6, .5), "grey", .03); b.box((0, k*1.2, 0), (3.2, .24, .5), "grey", .03); b.box((k*.5, 0, 0), (.16, 2.3, .34), "steel", .02)
    for i in (-1, 1):
        for j in (-1, 1): b.cyl((i*1.5, j*1.2, .2), (i*1.5, j*1.2, .36), .17, "steel", n=6)
def board(b):
    b.box((0, 0, 0), (3.2, 2.2, .1), "dark", .01); b.box((.2, .1, .14), (.95, .95, .18), "steel", .03); q = random.Random(3)
    for i in range(26): x, y = q.uniform(-1.4, 1.4), q.uniform(-.95, .95); (abs(x-.2) > .7 or abs(y-.1) > .7) and b.box((x, y, .1), (q.choice((.12, .3)), q.choice((.1, .2)), .12), q.choice(("steel", "grey", "bare", "orange")), .01)
    for i in range(14): b.box((-1.3+i*.2, -1.05, .02), (.11, .16, .11), "foil", 0)
def motor(b):
    b.cyl((-1.3, 0, 0), (1.1, 0, 0), 1.0, "steel", n=48); [b.cyl((-1.1+i*.2, 0, 0), (-1.02+i*.2, 0, 0), 1.1, "grey", n=48) for i in range(10)]; b.cyl((1.1, 0, 0), (1.35, 0, 0), .85, "orange", n=40); b.cyl((1.35, 0, 0), (2.1, 0, 0), .2, "bare"); b.box((-.2, 0, 1.15), (.9, .7, .4), "white", .05); b.box((0, 0, -1.1), (1.9, 1.7, .2), "grey", .03)
def magnet(b): b.cyl((0, -.5, 0), (0, .5, 0), 1.5, "steel", n=56, cap=False); b.cyl((0, -.5, 0), (0, .5, 0), .85, "steel", n=48, cap=False); [b.box((math.cos(i/12*math.tau)*1.18, 0, math.sin(i/12*math.tau)*1.18), (.52, .95, .44), "orange" if i % 2 else "bare", .03, Matrix.Rotation(-i/12*math.tau, 3, "Y").to_quaternion()) for i in range(12)]
def cutter(b): b.cyl((0, 0, 0), (0, 0, .16), 1.7, "steel", n=72); b.cyl((0, 0, .16), (0, 0, .3), .55, "orange", n=32); b.cyl((0, 0, .3), (0, 0, .42), .22, "dark", n=24); [b.box((math.cos(a)*1.72, math.sin(a)*1.72, .08), (.26, .2, .22), "bare", .02, Matrix.Rotation(a, 3, "Z").to_quaternion()) for a in [i/24*math.tau for i in range(24)]]
def core(b): b.box((0, 0, 0), (1.9, 1.9, 1.9), "white", .14); [b.box((0, 0, z), (2.02, 2.02, .08), "dark", .01) for z in (-.5, 0, .5)]; b.box((0, -.98, .25), (.9, .08, .5), "glass", .01); b.box((-.2, -1.03, .28), (.3, .02, .05), "lamp", 0); [b.cyl((x, .6, .9), (x, .6, 1.25), .12, "foil") for x in (-.5, 0, .5)]
def charge(b): b.cyl((0, 0, -1.4), (0, 0, 1.1), .62, "orange", n=40); b.cyl((0, 0, 1.1), (0, 0, 1.7), .62, "steel", r2=.2, n=40); b.cyl((0, 0, -1.6), (0, 0, -1.4), .7, "dark", n=40); [b.cyl((0, 0, z), (0, 0, z+.1), .65, "dark", n=40) for z in (-.8, .4)]
def slug(b): b.tank((-1.1, 0, 0), (1.1, 0, 0), .62, "white", 0); b.cyl((-.35, 0, 0), (.35, 0, 0), .64, "solar", n=40); b.cyl((1.3, 0, 0), (1.75, 0, 0), .16, "steel"); b.cyl((1.75, 0, 0), (1.9, 0, 0), .24, "dark", n=6)
def kick(b): b.tank((0, 0, -.2), (0, 0, 1.3), .85, "white", 2); b.cyl((0, 0, -1.5), (0, 0, -.5), .8, "dark", r2=.25, n=48, cap=False); b.cyl((0, 0, .4), (0, 0, .7), .88, "orange", n=48); b.cyl((0, 0, -.6), (0, 0, -.4), .5, "steel")
def patch(b): b.box((0, 0, 0), (2.6, 1.8, .7), "orange", .1); b.box((0, 0, .02), (2.66, 1.86, .08), "dark", .01); b.box((0, -.93, .06), (.5, .08, .22), "steel", .02); b.box((-.6, .1, .42), (1.0, 1.0, .06), "bare", .01, Matrix.Rotation(.25, 3, "Z").to_quaternion()); b.cyl((.75, .2, .35), (.75, .2, .6), .3, "white", n=32)
def foam(b): [(b.cyl((x, y, -1), (x, y, .9), .42, "white", n=32), b.cyl((x, y, -.2), (x, y, .3), .43, "yellow", n=32), b.cyl((x, y, .9), (x, y, 1.05), .42, "grey", r2=.16, n=32), b.cyl((x, y, 1.05), (x, y, 1.3), .12, "dark", n=16)) for x, y in ((-.5, 0), (.5, 0), (0, -.8))]
def round_(b): b.cyl((0, 0, -1.2), (0, 0, .4), .4, "foil", n=36); b.cyl((0, 0, .4), (0, 0, 1.4), .39, "steel", r2=.06, n=36); b.cyl((0, 0, -1.3), (0, 0, -1.2), .45, "steel", n=36); b.cyl((0, 0, .1), (0, 0, .22), .41, "orange", n=36)
def panes():
    m = plain("glass", (.72, .86, .80), .03, 0, .92, 1.5); r = []
    for i in range(5): bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=(2.6, .12, 2.0), verts=bm.verts); bmesh.ops.bevel(bm, geom=bm.edges[:], offset=.02, segments=2, affect="EDGES"); me = bpy.data.meshes.new("p"); bm.to_mesh(me); bm.free(); me.materials.append(m); o = bpy.data.objects.new("p", me); o.location = (0, i*.3, 1); o.rotation_euler.x = -.14; sc.collection.objects.link(o); r.append(o)
    bpy.context.view_layer.update(); return r+kit(lambda b: (b.box((0, .7, -.08), (3.0, 1.9, .16), "grey", .03), b.box((-1.42, .7, .5), (.1, 1.7, 1.2), "grey", .02), b.box((1.42, .7, .5), (.1, 1.7, 1.2), "grey", .02)))
def pellets(c):
    m = plain("pel", c, .4); q = random.Random(8); r = []; me = None
    for i in range(420):
        a = q.random()*math.tau; d = 1.7*math.sqrt(q.random()); z = max(0, 1.25*(1-d/1.7))*q.uniform(.75, 1); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=q.uniform(.11, .15)); me = bpy.data.meshes.new("e"); bm.to_mesh(me); bm.free(); me.materials.append(m); [setattr(f, "use_smooth", True) for f in me.polygons]; o = bpy.data.objects.new("e", me); o.location = (math.cos(a)*d, math.sin(a)*d, z); sc.collection.objects.link(o); r.append(o)
    bpy.context.view_layer.update(); return r
def blocks(): return kit(lambda b: [b.box((x*1.3, y*.95, z*.72), (1.22, .88, .66), "block", .04) for z in range(2) for x in (-1, 0, 1) for y in (0, 1)]+[b.box((0, .45, 1.44), (1.22, .88, .66), "block", .04)])
def quasi():
    r = pile(stuff("host", (.05, .045, .04), (.12, .10, .08), .8), 9, 1, 4); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0); bmesh.ops.bevel(bm, geom=bm.edges[:], offset=.02, segments=2, affect="EDGES"); me = bpy.data.meshes.new("q"); bm.to_mesh(me); bm.free(); me.materials.append(plain("alcufe", (.86, .72, .52), .16, 1)); o = bpy.data.objects.new("q", me); o.location = (0, -.1, .8); o.rotation_euler = (.3, .2, .5); sc.collection.objects.link(o); bpy.context.view_layer.update(); return r+[o]
def lons(): m = plain("lons", (.92, .70, .30), .05, 0, .75, 2.4); q = random.Random(2); return pile(stuff("h2", (.03, .03, .03), (.09, .085, .08), .85), 4, 1, 5)+[crystal((q.uniform(-.7, .7), q.uniform(-.5, .5), .6), q.uniform(.18, .34), q.uniform(.8, 1.5), (q.uniform(-.6, .6), q.uniform(-.6, .6), q.random()*3), m) for _ in range(7)]
ICE = lambda: stuff("ice", (.62, .74, .84), (.90, .94, .97), .22, 0, 2.4, .25, .5, None, .35)
G = {0: lambda: pile(stuff("w", (.10, .095, .09), (.21, .20, .185), .9), 0), 1: lambda: pile(ICE(), 1), 2: lambda: pile(stuff("fe", (.22, .10, .05), (.46, .41, .36), .7, .2, 3, .1, .4, 1), 2), 3: lambda: pile(stuff("cl", (.018, .016, .015), (.060, .050, .042), .95, 0, 5), 3), 4: lambda: pile(stuff("si", (.42, .36, .27), (.66, .61, .50), .75, 0, 4), 4),
     5: lambda: pile(stuff("su", (.045, .045, .05), (.62, .46, .20), .75, 0, 5, .02, .4, 1, 0, None, .60), 5), 6: lambda: pile(stuff("am", (.74, .66, .42), (.93, .90, .74), .3, 0, 2.4, .25, .5, None, .3), 6), 7: lambda: pile(stuff("ch", (.012, .012, .016), (.10, .10, .125), .28, .75, 5), 7), 8: lambda: pile(stuff("pt", (.10, .095, .09), (.84, .84, .86), .8, 0, 5, .02, .4, 1, 0, None, .58), 8), 9: lambda: pile(stuff("re", (.30, .13, .10), (.70, .42, .30), .55, 0, 4), 9),
     10: lambda: pile(stuff("ps", (.022, .021, .022), (.42, .62, .80), .8, 0, 22, .012, .3, .5, 0, None, .69), 10), 11: lons, 12: quasi, 13: lambda: kit(vessel("white", "solar")), 14: lambda: kit(vessel("orange", "white")), 15: lambda: ingots(plain("st", (.46, .46, .47), .32, 1)), 16: panes, 17: lambda: pellets((.62, .58, .50)), 18: lambda: ingots(plain("cu", (.80, .36, .20), .28, 1)), 19: lambda: pellets((.70, .52, .36)), 20: lambda: ingots(plain("cr", (.70, .73, .78), .12, 1)), 21: lambda: ingots(plain("ptm", (.86, .84, .80), .18, 1)), 22: blocks,
     23: lambda: kit(frame_), 24: lambda: kit(board), 25: lambda: kit(motor), 26: lambda: kit(magnet), 27: lambda: kit(cutter), 28: lambda: kit(core), 29: lambda: kit(charge), 30: lambda: kit(slug), 31: lambda: kit(kick), 32: lambda: kit(patch), 33: lambda: kit(foam), 34: lambda: kit(round_), 35: lambda: kit(D["Drone"])}
for i, f in G.items():
    if only and f"Item_{i}" not in only: continue
    shoot(f"Item_{i}", f(), (-.45, -1, .62) if i != 27 else (-.3, -.8, 1.2), .92)
print("LOG thumbs done")
