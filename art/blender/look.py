"""Gate 0 look frame: the Wren holding station off the split rock, one sun.
blender -b --factory-startup -P art/blender/look.py -- [samples] [out]"""
import bpy, sys, pathlib, math, time
from mathutils import Vector as V, Matrix, Euler
ROOT = pathlib.Path(__file__).resolve().parents[2]; A = sys.argv[sys.argv.index("--")+1:]; T = time.time()
bpy.ops.wm.open_mainfile(filepath=str(ROOT/"assets/models/asteroid.blend")); sc = bpy.context.scene
with bpy.data.libraries.load(str(ROOT/"assets/models/wren.blend"), link=False) as (a, b): b.objects = a.objects
root = bpy.data.objects.new("wren_root", None); sc.collection.objects.link(root)
for o in b.objects:
    if o and o.type in {"MESH", "CURVE"}: sc.collection.objects.link(o); o.parent = root
root.matrix_world = Matrix.LocRotScale(V((15.5, 10, 7.6)), Euler((.05, -.16, .42)), None)
sun = bpy.data.objects["sun"]; cam = sc.camera; cam.location = (24, -41, 5.5); cam.data.lens = 52; cam.rotation_euler = (V((8.2, 2, 2.0))-cam.location).to_track_quat("-Z", "Y").to_euler()
sun.data.energy = 13
for g in ("rock_outer", "rock_inner"): pass
sc.cycles.samples = int(A[0]); sc.cycles.max_bounces = 5; sc.render.filepath = str(ROOT/"art/renders"/A[1]); sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
cp = bpy.context.preferences.addons["cycles"].preferences; cp.compute_device_type = "METAL"; cp.get_devices()
for d in cp.devices: d.use = d.type == "METAL"
bpy.ops.render.render(write_still=True); print("LOG rendered", round(time.time()-T, 1))
