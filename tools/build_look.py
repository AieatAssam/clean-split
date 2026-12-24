"""Runs inside Unreal: imports assets/game and builds /Game/Maps/Look. Safe to run again."""
import unreal as u, json, math, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); SRC = ROOT+"/assets/game"; TEX = ROOT+"/assets/tex"
AT, EAL, MEL = u.AssetToolsHelpers.get_asset_tools(), u.EditorAssetLibrary, u.MaterialEditingLibrary
def imp(f, dst, opt=None):
    t = u.AssetImportTask(); t.filename, t.destination_path, t.automated, t.replace_existing, t.save = f, dst, True, True, False
    if opt: t.options = opt
    AT.import_asset_tasks([t]); return t.get_editor_property("imported_object_paths")
def tex(f, kind):
    n = os.path.basename(f)[:-4]; imp(f, "/Game/Textures"); a = EAL.load_asset(f"/Game/Textures/{n}")
    a.set_editor_property("never_stream", True)  # hero assets: the streamer leaves them blurred in -game
    if kind == "color": a.set_editor_property("srgb", True)
    elif kind == "normal": a.set_editor_property("compression_settings", u.TextureCompressionSettings.TC_NORMALMAP); a.set_editor_property("srgb", False); a.set_editor_property("flip_green_channel", True)
    else: a.set_editor_property("compression_settings", u.TextureCompressionSettings.TC_MASKS); a.set_editor_property("srgb", False)
    return a
def material(name, maps=None, col=None, rough=.5, metal=0., emit=None, tint=None, glass=False):
    p = f"/Game/Materials/{name}"
    if EAL.does_asset_exist(p): EAL.delete_asset(p)
    m = AT.create_asset(name, "/Game/Materials", u.Material, u.MaterialFactoryNew()); P = u.MaterialProperty; E = MEL.create_material_expression
    pr = {"color": P.MP_BASE_COLOR, "rough": P.MP_ROUGHNESS, "metal": P.MP_METALLIC, "normal": P.MP_NORMAL}
    if maps:
        for i, (k, t) in enumerate(maps.items()):
            x = E(m, u.MaterialExpressionTextureSample, -600, i*260); x.set_editor_property("texture", t); x.set_editor_property("sampler_type", {"color": u.MaterialSamplerType.SAMPLERTYPE_COLOR, "normal": u.MaterialSamplerType.SAMPLERTYPE_NORMAL}.get(k, u.MaterialSamplerType.SAMPLERTYPE_MASKS))
            if k == "color" and tint: c = E(m, u.MaterialExpressionConstant3Vector, -600, -200); c.set_editor_property("constant", u.LinearColor(*tint, 1)); q = E(m, u.MaterialExpressionMultiply, -300, 0); MEL.connect_material_expressions(x, "RGB", q, "A"); MEL.connect_material_expressions(c, "", q, "B"); MEL.connect_material_property(q, "", pr[k])
            else: MEL.connect_material_property(x, "RGB" if k in ("color", "normal") else "R", pr[k])
    def const(v, prop): c = E(m, u.MaterialExpressionConstant, -300, 500); c.set_editor_property("r", v); MEL.connect_material_property(c, "", prop)
    if col: c = E(m, u.MaterialExpressionConstant3Vector, -300, 0); c.set_editor_property("constant", u.LinearColor(*col, 1)); MEL.connect_material_property(c, "", P.MP_BASE_COLOR)
    if not maps or "rough" not in maps: const(rough, P.MP_ROUGHNESS)
    if not maps or "metal" not in maps: const(metal, P.MP_METALLIC)
    if emit: c = E(m, u.MaterialExpressionConstant3Vector, -300, 700); c.set_editor_property("constant", u.LinearColor(*emit, 1)); MEL.connect_material_property(c, "", P.MP_EMISSIVE_COLOR)
    if glass: m.set_editor_property("blend_mode", u.BlendMode.BLEND_TRANSLUCENT); m.set_editor_property("translucency_lighting_mode", u.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING); const(.25, P.MP_OPACITY)
    if name.startswith("M_stone"): m.set_editor_property("used_with_instanced_static_meshes", True)  # without it -game silently draws the default grey
    MEL.recompile_material(m); return m
def maps(prefix, kinds, folder=SRC): return {k: tex(f"{folder}/{prefix}_{k}.png", k) for k in kinds}
ALL = ("color", "rough", "metal", "normal"); M = {n: material("M_"+n, maps(n, ALL)) for n in ("rock_big", "rock_small")}
for n, k in (("cabin", ALL[:3]), ("body", ALL[:3]), ("tank0", ALL), ("tank1", ALL)): M["M_wren_"+n] = material("M_wren_"+n, maps("wren_"+n, k))
for n, c, r, me in (("aluminium", (.5, .5, .5), .55, .55), ("steel", (.3, .29, .28), .45, .7), ("black_anodised", (.025, .025, .027), .45, 0), ("nozzle_niobium", (.2, .185, .175), .36, 1), ("radiator", (.045, .046, .05), .6, 0), ("cable_sleeve", (.07, .066, .06), .7, 0), ("lens", (.01, .012, .02), .05, 0)): M[n] = material("M_"+n, col=c, rough=r, metal=me)
M["window"] = material("M_window", col=(.01, .01, .01), rough=.04, glass=True); M["lamp"] = material("M_lamp", col=(1, 1, 1), emit=(9, 8.5, 7.9))
M["rock_outer"] = material("M_stone_outer", maps("basalt", ("color", "rough", "normal"), TEX), tint=(.42, .42, .42)); M["rock_inner"] = material("M_stone_inner", maps("iron", ALL, TEX), tint=(.42, .42, .42))
opt = u.FbxImportUI(); opt.import_materials = opt.import_textures = opt.import_animations = False; opt.import_mesh = True; opt.import_as_skeletal = False; sd = opt.static_mesh_import_data; sd.combine_meshes = True; sd.generate_lightmap_u_vs = False; sd.auto_generate_collision = False; sd.normal_import_method = u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
SM = {}
for f in sorted(os.listdir(SRC)):
    if not f.endswith(".fbx"): continue
    n = f[:-4]; imp(f"{SRC}/{f}", "/Game/Meshes", opt); a = EAL.load_asset(f"/Game/Meshes/{n}"); SM[n] = a
    for i, s in enumerate(a.static_materials):
        k = str(s.material_slot_name).split(".")[0]; hit = M.get(k) or M.get(n)
        if hit: a.set_material(i, hit)
        else: u.log_error(f"LOOK no material for {n} slot {k}")
b = SM["SM_Wren_cabin"].get_bounding_box(); u.log(f"LOOK cabin bounds {b.min} {b.max}")
# ---- level
u.EditorLoadingAndSavingUtils.new_blank_map(False); A = u.get_editor_subsystem(u.EditorActorSubsystem); W = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
def spawn(cls, loc=(0, 0, 0), q=None, label=None):
    a = A.spawn_actor_from_class(cls, u.Vector(*loc), u.Rotator()); a.set_actor_label(label or cls.__name__)
    if q: a.set_actor_rotation(u.Quat(*q).rotator(), False)
    return a
def mesh(sm, loc, q, label, movable=False):
    a = spawn(u.StaticMeshActor, loc, q, label); c = a.static_mesh_component; c.set_static_mesh(sm)
    if movable: c.set_mobility(u.ComponentMobility.MOVABLE)
    if "Wren" in label: c.set_editor_property("cast_inset_shadow", True)
    return a
D = json.load(open(SRC+"/stones.json"))
for n, t in D["pieces"].items(): mesh(SM[n], (0, 0, 0), None, n, True)  # the FBX already carries the piece's position
SDS = u.get_engine_subsystem(u.SubobjectDataSubsystem)
for n, ts in D["stones"].items():
    a = spawn(u.Actor, label=n); root = SDS.k2_gather_subobject_data_for_instance(a)[0]; h, why = SDS.add_new_subobject(u.AddNewSubobjectParams(parent_handle=root, new_class=u.HierarchicalInstancedStaticMeshComponent, blueprint_context=None)); c = a.get_component_by_class(u.HierarchicalInstancedStaticMeshComponent)
    if not c: u.log_error(f"LOOK no component {why}"); continue
    c.set_static_mesh(SM[n]); c.add_instances([u.Transform(u.Vector(*t[:3]), u.Quat(*t[3:7]).rotator(), u.Vector(t[7], t[7], t[7])) for t in ts], False, True)
def euler(x, y, z):
    c, s = [math.cos(v/2) for v in (x, y, z)], [math.sin(v/2) for v in (x, y, z)]; w = c[0]*c[1]*c[2]+s[0]*s[1]*s[2]; X = s[0]*c[1]*c[2]-c[0]*s[1]*s[2]; Y = c[0]*s[1]*c[2]+s[0]*c[1]*s[2]; Z = c[0]*c[1]*s[2]-s[0]*s[1]*c[2]; return (-X, Y, -Z, w)
root = mesh(SM["SM_Wren_body"], (1550, -1000, 760), euler(.05, -.16, .42), "Wren", True); P = json.load(open(SRC+"/wren_parts.json")); act = {"SM_Wren_body": root}
left = [n for n in P if n != "SM_Wren_body"]
while left:
    for n in list(left):
        if P[n]["parent"] not in act: continue
        pv, pp = P[n]["pivot_m"], P[P[n]["parent"]]["pivot_m"]; a = mesh(SM[n], (0, 0, 0), None, n, True); KR = u.AttachmentRule.KEEP_RELATIVE; a.attach_to_actor(act[P[n]["parent"]], "", KR, KR, KR, False)
        a.set_actor_relative_location(u.Vector((pv[0]-pp[0])*100, -(pv[1]-pp[1])*100, (pv[2]-pp[2])*100), False, False); a.set_actor_relative_rotation(u.Rotator(), False, False); act[n] = a; left.remove(n)
s = spawn(u.DirectionalLight, (0, 0, 3000), label="Sun"); s.set_actor_rotation(u.MathLibrary.make_rot_from_x(u.Vector(-.52, -.24, -.82)), False); L = s.light_component; L.set_mobility(u.ComponentMobility.MOVABLE)
for k, v in dict(intensity=9.5, light_source_angle=.24, dynamic_shadow_distance_movable_light=8000., dynamic_shadow_cascades=4, shadow_bias=.3, shadow_slope_bias=.5, cascade_distribution_exponent=1.6, atmosphere_sun_light=False).items(): L.set_editor_property(k, v)
c = spawn(u.CameraActor, (2400, 4100, 550), label="LookCamera"); c.set_actor_rotation(u.MathLibrary.find_look_at_rotation(u.Vector(2400, 4100, 550), u.Vector(820, -200, 200)), False); c.camera_component.set_editor_property("field_of_view", 38.2); c.set_editor_property("auto_activate_for_player", u.AutoReceiveInput.PLAYER0)
v = spawn(u.PostProcessVolume, label="Look"); v.set_editor_property("unbound", True); st = v.settings
for k, x in dict(auto_exposure_method=u.AutoExposureMethod.AEM_MANUAL, auto_exposure_apply_physical_camera_exposure=False, auto_exposure_bias=0., bloom_intensity=0., lens_flare_intensity=0., vignette_intensity=0., motion_blur_amount=0., film_grain_intensity=0., scene_fringe_intensity=0., lumen_final_gather_quality=2.).items(): st.set_editor_property("override_"+k, True); st.set_editor_property(k, x)
v.set_editor_property("settings", st)
EAL.save_directory("/Game", False, True); ok = u.EditorLoadingAndSavingUtils.save_map(W, "/Game/Maps/Look"); u.log(f"LOOK saved {ok} actors {len(A.get_all_level_actors())}")
