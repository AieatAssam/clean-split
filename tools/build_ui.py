"""Runs inside Unreal: imports menu pictures and the suit, and rebuilds the beam and Earth materials. Quick; run after build_play.py and build_film.py. Safe to run again."""
import os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); __p = open(ROOT+"/tools/build_play.py").read(); exec(__p.split('for n in ("paint"')[0].replace('__file__', repr(ROOT+"/tools/build_play.py")))
for f in sorted(os.listdir(ROOT+"/assets/ui")):
    if not f.endswith(".png"): continue
    t = u.AssetImportTask(); t.filename = f"{ROOT}/assets/ui/{f}"; t.destination_path = "/Game/Ui"; t.destination_name = "T_"+f[:-4]; t.automated = t.replace_existing = t.save = True; AT.import_asset_tasks([t]); a = load("/Game/Ui/T_"+f[:-4]); a.set_editor_property("compression_settings", u.TextureCompressionSettings.TC_EDITOR_ICON); a.set_editor_property("lod_group", u.TextureGroup.TEXTUREGROUP_UI); a.set_editor_property("srgb", True); a.set_editor_property("mip_gen_settings", u.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE); EAL.save_loaded_asset(a)
opt = u.FbxImportUI(); opt.import_materials = opt.import_textures = opt.import_animations = False; opt.import_mesh = True; opt.import_as_skeletal = False; sd = opt.static_mesh_import_data; sd.combine_meshes = True; sd.generate_lightmap_u_vs = False; sd.auto_generate_collision = False; sd.normal_import_method = u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS; sd.vertex_color_import_option = u.VertexColorImportOption.REPLACE
imp(ROOT+"/assets/game/yard/SM_Suit.fbx", "/Game/Yard", opt); a = load("/Game/Yard/SM_Suit")
for i, s in enumerate(a.static_materials): a.set_material(i, load("/Game/Play/Y_"+str(s.material_slot_name).split(".")[0].replace("Y_", "")))
EAL.save_loaded_asset(a)
for n in ("Seal", "Smelter"):  # the cap on Gunnel's marked rocks, and the smelter with its plumbing
    imp(f"{ROOT}/assets/game/yard/SM_{n}.fbx", "/Game/Yard", opt); a = load("/Game/Yard/SM_"+n)
    for i, s in enumerate(a.static_materials): a.set_material(i, load("/Game/Play/Y_"+str(s.material_slot_name).split(".")[0].replace("Y_", "")))
    a.get_editor_property("body_setup").set_editor_property("collision_trace_flag", u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE); EAL.save_loaded_asset(a)
import re  # voices, one file per line
for f in sorted(os.listdir(ROOT+"/assets/game/sound")):
    if re.match(r"S_([GRL]\d+|Vo1[12])\.wav$", f): imp(f"{ROOT}/assets/game/sound/{f}", "/Game/Sound"); EAL.save_loaded_asset(load("/Game/Sound/"+f[:-4]))
def redo(name):  # same asset, new graph, so everything that points at it keeps working
    m = load("/Game/Play/"+name); MEL.delete_all_material_expressions(m); return m
# melt: a skin of slag that cracks and glows through, never a flat bright disc
m = redo("Y_hot"); out(k3(m, (.02, .018, .016)), P.MP_BASE_COLOR); out(hl(m, "float a=B*.62+C*.38+.05*sin(T*.35+W.x*.02+B*9); float c=smoothstep(.40,.60,a), d=1-smoothstep(0,.07,abs(a-.44)); return lerp(float3(2.3,.62,.10),float3(.30,.035,.004),c)+float3(3.4,1.5,.42)*d*.8;", "FLOAT3", B=(smp(m, T("basalt_rough"), .9, "mask"), "R"), C=(smp(m, T("basalt_rough"), 2.7, "mask"), "R"), W=E(m, u.MaterialExpressionWorldPosition, 0, 0), T=E(m, u.MaterialExpressionTime, 0, 0)), P.MP_EMISSIVE_COLOR); finish(m) if "finish" in globals() else (MEL.recompile_material(m), EAL.save_loaded_asset(m))
# in a vacuum a beam is invisible: only what it meets lights up. A trace near the tool and grains along the way, then the last stretch where the rock boils off
m = redo("M_beam"); out(hl(m, "float a=saturate(L.z/100+.5); float c=pow(saturate(1-F),2.0); float g=frac(sin(dot(floor(float2(L.z*3.1+T*140,atan2(L.y,L.x)*2)),float2(12.98,78.23)))*43758.5); return lerp(float3(4.5,1.35,.42),float3(9,5.2,2.6),pow(a,12))*c*P*(.012+.10*step(.985,g)+1.3*pow(a,22));", "FLOAT3", F=E(m, u.MaterialExpressionFresnel, 0, 0), L=E(m, u.MaterialExpressionLocalPosition, 0, 0), T=E(m, u.MaterialExpressionTime, 0, 0), P=spar(m, "Power", 1)), P.MP_EMISSIVE_COLOR); MEL.recompile_material(m); EAL.save_loaded_asset(m)
# Earth again, with a softer cloud deck to ask for when it fills the window
src = open(ROOT+"/tools/build_film.py").read(); a = src.index("EARTH = "); exec(next(l for l in __p.splitlines() if l.startswith("NOISE = "))); exec(src[a:src.index('m = new("M_earth"')]); body = src[src.index('m = new("M_earth"'):src.index("# the thin bright line of air")]
def uvs(m, s): c = E(m, u.MaterialExpressionTextureCoordinate, -1200, 0); c.set_editor_property("u_tiling", s); c.set_editor_property("v_tiling", s); return c
def finish(m): MEL.recompile_material(m); EAL.save_loaded_asset(m); return m
def T(n): return load("/Game/Textures/"+n)
def new(name, inst=True): return redo(name)
for f_, k_ in (("earth_land", u.TextureCompressionSettings.TC_BC7), ("earth_sky", u.TextureCompressionSettings.TC_MASKS)): imp(f"{ROOT}/assets/game/film/{f_}.png", "/Game/Textures"); e_ = load("/Game/Textures/"+f_); e_.set_editor_property("srgb", f_ == "earth_land"); e_.set_editor_property("never_stream", True); e_.set_editor_property("compression_settings", k_); e_.set_editor_property("address_y", u.TextureAddress.TA_CLAMP); EAL.save_loaded_asset(e_)
exec(body); 
imp(f"{ROOT}/assets/game/play/galaxy.png", "/Game/Textures"); g_ = load("/Game/Textures/galaxy"); g_.set_editor_property("max_texture_size", 4096); g_.set_editor_property("compression_settings", u.TextureCompressionSettings.TC_BC7); EAL.save_loaded_asset(g_)
m = redo("M_stars"); out(hl(m, "float3 lo=T*.85+F*.12+G*.05; float y=dot(lo,float3(.3,.59,.11)); lo=lerp(y*float3(.94,.98,1.08),lo,smoothstep(.03,.25,y)); return T*T*9+F*F*1.5+lo;", "FLOAT3", F=(smp(m, load("/Game/Textures/stars"), 3), "RGB"), T=(smp(m, load("/Game/Textures/stars")), "RGB"), G=(smp(m, g_), "RGB")), P.MP_EMISSIVE_COLOR); finish(m)
# what a lens does with the Sun: a tight core and a wide faint veil, drawn over everything while the Sun itself is in sight
if not EAL.does_asset_exist("/Game/Play/M_glare"): u.AssetToolsHelpers.get_asset_tools().create_asset("M_glare", "/Game/Play", u.Material, u.MaterialFactoryNew())
m = redo("M_glare"); m.set_editor_property("shading_model", u.MaterialShadingModel.MSM_UNLIT); m.set_editor_property("blend_mode", u.BlendMode.BLEND_ADDITIVE); m.set_editor_property("disable_depth_test", True); out(hl(m, "float c=saturate(dot(normalize(N),normalize(V))); float r=sqrt(saturate(1-c*c)); float e=saturate(1-r); return P*(float3(1,.95,.86)*(exp(-r*85)*9+exp(-r*17)*.32)+float3(1,.90,.78)*pow(e,3)*.055)*smoothstep(0,.25,e);", "FLOAT3", N=E(m, u.MaterialExpressionVertexNormalWS, 0, 0), V=E(m, u.MaterialExpressionCameraVectorWS, 0, 0), P=spar(m, "Power", 1)), P.MP_EMISSIVE_COLOR); finish(m)
# the Sun behind the moonlet, spread by the dust it sheds
if not EAL.does_asset_exist("/Game/Play/M_halo"): u.AssetToolsHelpers.get_asset_tools().create_asset("M_halo", "/Game/Play", u.Material, u.MaterialFactoryNew())
m = redo("M_halo"); m.set_editor_property("shading_model", u.MaterialShadingModel.MSM_UNLIT); m.set_editor_property("blend_mode", u.BlendMode.BLEND_ADDITIVE); out(hl(m, "float3 d=-normalize(V), q=B-C; float b=length(q-d*dot(q,d))/2.75e5; float k=saturate(abs(dot(normalize(N),normalize(V)))*2.5); return float3(1,.86,.68)*k*(exp(-max(b-.86,0)*16)*.34+exp(-max(b-.86,0)*3)*.020);", "FLOAT3", N=E(m, u.MaterialExpressionVertexNormalWS, 0, 0), V=E(m, u.MaterialExpressionCameraVectorWS, 0, 0), C=E(m, u.MaterialExpressionCameraPositionWS, 0, 0), B=k3(m, (-860800, 1050400, 407100))), P.MP_EMISSIVE_COLOR); finish(m)
# boulders to fill the regions with: the two rocks at a twentieth of the detail (art/blender/boulders.py)
for b in ("boulder_a", "boulder_b"): imp(f"{ROOT}/assets/game/{b}.fbx", "/Game/Meshes", opt); q = load("/Game/Meshes/"+b); assert q.get_num_triangles(0) > 1000, b+" came in empty"; q.get_editor_property("body_setup").set_editor_property("collision_trace_flag", u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE); EAL.save_loaded_asset(q)
u.EditorLoadingAndSavingUtils.load_map("/Game/Maps/Play"); L = [a for a in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors() if a.get_actor_label() == "PlanetShine"]; L[0].light_component.set_editor_property("intensity", 1.25); u.EditorLoadingAndSavingUtils.save_map(u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world(), "/Game/Maps/Play")
for n in ("M_rock_big_play", "M_rock_small_play"):  # the editor adds this by itself, the finished app does not: without it every boulder is plain grey
    r = load("/Game/Play/"+n); r = r.get_base_material(); MEL.set_material_usage(r, u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES); MEL.recompile_material(r); EAL.save_loaded_asset(r); assert MEL.has_material_usage(r, u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
u.log("UI saved True")
