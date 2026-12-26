"""The two maps the freight containers on the voyage wear (art/blender/film.py, material Y_cargo in tools/build_film.py).
cargo_wear.png: red where paint is knocked off, green where rust has run, blue the fading of the coat; one tile is 8 m by one container's height, top row at the top rail.
cargo_stencil.png: 64 identity markings, 8 by 8, each 2:1, typeset in Barlow with ISO 6346 check digits.
blender -b --factory-startup -P art/blender/cargo_maps.py"""
import bpy, pathlib, random, numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[2]; OUT = ROOT/"assets/game/film"
def save(a, name):  # a: rows top down, three channels, 0 to 1
    h, w = a.shape[:2]; im = bpy.data.images.new(name, w, h, alpha=False); im.colorspace_settings.name = "Non-Color"; px = np.ones((h, w, 4), np.float32); px[..., :3] = a[::-1]; im.pixels.foreach_set(px.ravel()); im.filepath_raw = str(OUT/(name+".png")); im.file_format = "PNG"; im.save()
W, H = 2048, 512; R = np.random.default_rng(6)
def noise(cx, cy):  # tiles both ways
    g = R.random((cy, cx)); x = np.arange(W)*cx/W; y = np.arange(H)*cy/H; x0, y0 = x.astype(int), y.astype(int); fx, fy = x-x0, y-y0; fx, fy = fx*fx*(3-2*fx), fy*fy*(3-2*fy)
    q = lambda i, j: g[np.ix_(j % cy, i % cx)]
    return (q(x0, y0)*(1-fx)+q(x0+1, y0)*fx)*(1-fy)[:, None]+(q(x0, y0+1)*(1-fx)+q(x0+1, y0+1)*fx)*fy[:, None]
fine, mid = noise(512, 128), noise(96, 24)
chip = np.zeros((H, W)); rust = np.zeros((H, W)); Y, X = np.mgrid[0:H, 0:W]
def blob(x, y, rx, ry, v, into):
    x0, x1, y0, y1 = int(x-rx*2), int(x+rx*2)+2, int(y-ry*2), int(y+ry*2)+2; xs = np.arange(x0, x1) % W; ys = np.arange(y0, y1) % H
    d = np.hypot((np.arange(x0, x1)-x)/rx, ((np.arange(y0, y1)-y)/ry)[:, None]); k = np.clip((1.35-d-1.1*(fine[np.ix_(ys, xs)]-.5))*2.5, 0, 1)*v; into[np.ix_(ys, xs)] = np.maximum(into[np.ix_(ys, xs)], k)
for i in range(520):  # knocks: small, more of them low down where boxes are stood and dragged
    y = H*(1-R.random()**1.8*1.0) if R.random() < .6 else H*R.random(); blob(R.random()*W, y, 1+R.random()**4*11, 1+R.random()**4*6, .55+.45*R.random(), chip)
for i in range(260):  # scrapes
    x, y, a, n = R.random()*W, R.random()*H, R.normal(0, .25)+(1.4 if R.random() < .15 else 0), int(8+R.random()**2*90); v = .45+.55*R.random()
    for k in range(n): q = int(y+np.sin(a)*k+R.normal(0, .25)) % H, int(x+np.cos(a)*k) % W; chip[q] = max(chip[q], v*np.sin(np.pi*(k+1)/(n+1))**.5); chip[(q[0]+1) % H, q[1]] = max(chip[(q[0]+1) % H, q[1]], .5*v*np.sin(np.pi*(k+1)/(n+1)))
for i in range(115):  # water stood on the rails and at every fixing, and ran
    x = R.random()*W; y0 = R.random()*14 if R.random() < .62 else R.random()*H*.75; n = int(18+R.random()**2.4*(H*.66)); w = 1.0+R.random()**2*4.5; v = .25+.65*R.random()**1.3; ph = R.random()*9
    blob(x, y0+2, w*1.5+1, 3, v, rust); blob(x, y0+2, w*.7, 1.5, v, chip)
    t = np.linspace(0, 1, n); cx = x+np.cumsum(R.normal(0, .16, n))*.6; ys = (y0+np.arange(n)).astype(int); ok = ys < H
    for yy, c, tt in zip(ys[ok], cx[ok], t[ok]):
        half = w*(1-.55*tt); xs = np.arange(int(c-half-1), int(c+half+2)); k = np.clip((half+.6-np.abs(xs-c))/1.2, 0, 1)*v*(1-tt)**.8*(.65+.7*fine[yy, xs % W]); rust[yy, xs % W] = np.maximum(rust[yy, xs % W], np.clip(k, 0, 1))
streak = np.repeat(noise(150, 1)[:1], H, 0)*.6+np.repeat(noise(47, 1)[:1], H, 0)*.4; t = Y/H
tone = .5+(streak-.5)*.55*(.4+.6*(1-t))+(mid-.5)*.12-np.clip((t-.82)/.18, 0, 1)*(.14+.25*noise(128, 32))*.7
save(np.stack([chip, rust, np.clip(tone, 0, 1)], -1), "cargo_wear")
# ---- the markings
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; font = bpy.data.fonts.load(str(ROOT/"Game/Content/Fonts/Barlow-Medium.ttf"))
white = bpy.data.materials.new("w"); white.diffuse_color = (1, 1, 1, 1)
def text(s, x, y, size, align="LEFT"):
    c = bpy.data.curves.new("t", "FONT"); c.body = s; c.font = font; c.size = size; c.align_x = align; o = bpy.data.objects.new("t", c); o.location = (x, y, 0); c.materials.append(white); sc.collection.objects.link(o)
def box(x, y, w, h, t=.014):
    for cx, cy, dx, dy in ((x, y+h/2, w, t), (x, y-h/2, w, t), (x-w/2, y, t, h), (x+w/2, y, t, h)):
        me = bpy.data.meshes.new("b"); me.from_pydata([(cx+i*dx/2, cy+j*dy/2, 0) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [], [(0, 1, 2, 3)]); me.materials.append(white); sc.collection.objects.link(bpy.data.objects.new("b", me))
def check(code):  # ISO 6346
    v = {}; n = 10
    for ch in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
        if n % 11 == 0: n += 1
        v[ch] = n; n += 1
    return sum((v[c] if c.isalpha() else int(c))*2**i for i, c in enumerate(code)) % 11 % 10
r = random.Random(3)
for k in range(64):
    x, y = (k % 8)*2, 8-(k//8)-1; own = r.choice(("KRNU", "ANFU", "JHKU", "CRSU", "KRNU", "OCCU")); num = f"{r.randrange(1000000):06d}"
    text(f"{own} {num[:3]} {num[3:]}", x+.05, y+.68, .285); text(str(check(own+num)), x+1.83, y+.68, .285, "CENTER"); box(x+1.83, y+.782, .21, .29)
    text("32G1", x+.05, y+.43, .20); text(f"MAX GROSS  30 480 KG\nTARE  {r.choice((2850, 2890, 2940, 3010, 3080))//1000} {r.choice((850, 890, 940))} KG\nCU. CAP.  50.9 M3", x+.62, y+.45, .128)
cam = bpy.data.cameras.new("c"); cam.type = "ORTHO"; cam.ortho_scale = 16; co = bpy.data.objects.new("c", cam); co.location = (8, 4, 10); sc.collection.objects.link(co); sc.camera = co
sc.render.engine = "BLENDER_WORKBENCH"; sc.display.shading.light = "FLAT"; sc.display.shading.color_type = "MATERIAL"; sc.world = bpy.data.worlds.new("w"); sc.world.color = (0, 0, 0); sc.view_settings.view_transform = "Standard"; sc.display.render_aa = "16"
sc.render.resolution_x, sc.render.resolution_y = 4096, 2048; sc.render.image_settings.color_mode = "RGB"; sc.render.filepath = str(OUT/"cargo_stencil.png"); bpy.ops.render.render(write_still=True)
