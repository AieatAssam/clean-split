"""Runs inside Unreal: Rosa's bench and the piece from fourteen (art/blender/claim.py). Both are shown by the pictures path traced for them, laid on from where the lens stood; for the ice there are twelve along the rail the lens drifts on, and the two nearest are mixed. Only /Game/Claim is touched. Safe to run again."""
import json, os, shutil, unreal as u
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); SRC = os.environ.get("CLAIM_SRC", ROOT+"/assets/game/claim"); AT = "/Game/Claim"; DISK = ROOT+"/Game/Content/Claim"; KEEP = os.environ.get("CLAIM_KEEP", ROOT+"/Game/Intermediate/claim_before")
EAL, MEL, P, load = u.EditorAssetLibrary, u.MaterialEditingLibrary, u.MaterialProperty, u.load_asset; J = json.load(open(SRC+"/claim.json")); had = sorted(os.listdir(DISK)) if os.path.isdir(DISK) else []
os.makedirs(KEEP, exist_ok=True); [shutil.copy2(f"{DISK}/{f}", f"{KEEP}/{f}") for f in had]
def imp(f, opt=None):
    t = u.AssetImportTask()
    for k, v in dict(filename=f, destination_path=AT, automated=True, replace_existing=True, save=False, options=opt).items(): t.set_editor_property(k, v)
    u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t]); a = load(f"{AT}/{os.path.basename(f)[:-4]}")
    if not a: raise RuntimeError("no asset from "+f)
    return a
def ex(m, c): return MEL.create_material_expression(m, c, 0, 0)
def con(a, b, i, o=""):
    if not MEL.connect_material_expressions(a, o, b, i): raise RuntimeError(f"not joined: {i}")
def pin(k): q = u.CustomInput(); q.set_editor_property("input_name", k); return q
def hl(m, code, **kw):
    c = ex(m, u.MaterialExpressionCustom); c.set_editor_property("code", code); c.set_editor_property("output_type", u.CustomMaterialOutputType.CMOT_FLOAT3); c.set_editor_property("inputs", [pin(k) for k in kw]); [con(v, c, k) for k, v in kw.items()]; return c
def v3(q): return "float3(%.7f,%.7f,%.7f)" % tuple(q)
def look(name, tex, part, frames):
    p = f"{AT}/{name}"; m = load(p) if EAL.does_asset_exist(p) else u.AssetToolsHelpers.get_asset_tools().create_asset(name, AT, u.Material, u.MaterialFactoryNew()); MEL.delete_all_material_expressions(m); m.set_editor_property("shading_model", u.MaterialShadingModel.MSM_UNLIT); b = J[part]
    to = ex(m, u.MaterialExpressionTextureObject); to.set_editor_property("texture", tex); to.set_editor_property("sampler_type", u.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR); lp = ex(m, u.MaterialExpressionLocalPosition); cam = ex(m, u.MaterialExpressionTransformPosition); cam.set_editor_property("transform_source_type", u.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_WORLD); cam.set_editor_property("transform_type", u.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_LOCAL); con(ex(m, u.MaterialExpressionCameraPositionWS), cam, "")
    # P: this spot; E: where the lens stood. Lengths in metres and y turned over, as in Blender
    head = f"float3 p=float3(P.x,-P.y,P.z)*.01, E={v3(J['eye'])}, F={v3(b['f'])}, R={v3(b['r'])}, U={v3(b['u'])}; float2 S=float2({b['tx']:.7f},{b['ty']:.7f}); "; at = "d=p-e; uv=.5+.5*float2(dot(d,R),-dot(d,U))/(dot(d,F)*S); "
    soft = "{ float l=max(c.r,max(c.g,c.b)); if(l>.8) c*=(.8+(l-.8)*.45)/l; }"  # sunlit frost runs past white in the game's picture: its brightest part is drawn together so the grain stays
    if frames: tx, ty = J["tiles"]; n = tx*ty; code = head+f"float k=saturate(-C.y*.01/{J['rail']}*.5+.5)*{n-1}., i0=min(floor(k),{n-2}.), a=k-i0; float2 T=float2({tx}.,{ty}.); float3 c=0; float2 gx=0, gy=0; for(int q=0;q<2;q++){{ float i=i0+q; float3 e=E+float3(0,{J['rail']}*(2*i/{n-1}.-1),0), d; float2 uv; {at} if(q==0){{ gx=ddx(uv)/T; gy=ddy(uv)/T; }} uv=clamp(uv,.004,.996); float3 s=Texture2DSampleGrad(Tx,TxSampler,(uv+float2(fmod(i+.01,T.x)-frac(i+.01),floor((i+.01)/T.x)))/T,gx,gy).rgb; c+=pow(max(s,0),2.2)*(q?a:1-a); }} c*={J['most']}; {soft} return c;"
    else: code = head+f"float3 e=E, d; float2 uv; {at} float3 c=pow(max(Texture2DSample(Tx,TxSampler,saturate(uv)).rgb,0),2.2)*{J['most']}; {soft} return c;"
    c = hl(m, code, P=lp, C=cam, Tx=to); 
    if not MEL.connect_material_property(c, "", P.MP_EMISSIVE_COLOR): raise RuntimeError("no glow")
    MEL.recompile_material(m); return m
try:
    T = {}
    for f in ("ice_light", "bench_light"):
        t = imp(f"{SRC}/{f}.png"); [t.set_editor_property(k, v) for k, v in dict(srgb=False, compression_settings=u.TextureCompressionSettings.TC_BC7, never_stream=True, address_x=u.TextureAddress.TA_CLAMP, address_y=u.TextureAddress.TA_CLAMP, mip_gen_settings=u.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE, lod_group=u.TextureGroup.TEXTUREGROUP_CINEMATIC).items()]; T[f] = t
    MI = {"Ice": look("M_Ice", T["ice_light"], "ice", True), "Bench": look("M_Bench", T["bench_light"], "bench", False)}
    o = u.FbxImportUI(); o.import_materials = o.import_textures = o.import_animations = False; o.import_mesh = True; o.import_as_skeletal = False; d = o.static_mesh_import_data; d.combine_meshes = True; d.generate_lightmap_u_vs = False; d.auto_generate_collision = False; d.normal_import_method = u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
    for n, m in MI.items():
        a = imp(f"{SRC}/SM_{n}.fbx", o); [a.set_material(i, m) for i in range(len(a.static_materials))]; k = a.get_num_triangles(0); u.log(f"CLAIM {n} {k} {a.get_bounding_box()}")
        if k < 1000: raise RuntimeError(f"{n} came in empty")
    if not EAL.save_directory(AT, False, True): raise RuntimeError("not saved")
    u.log("CLAIM assets saved")
except Exception as e:
    u.log_error(f"CLAIM failed, the old files go back: {e}"); [shutil.copy2(f"{KEEP}/{f}", f"{DISK}/{f}") for f in had]
