"""Runs inside Unreal: imports what the player's answers leave behind (assets/game/keeps, made by art/blender/keeps.py) into /Game/Yard/Keeps, with its materials. Safe to run again: everything is updated in place. Run after tools/play.sh build.
Give KEEPS_ONLY=Name,Name in the environment to bring in only those models."""
import unreal as u, os, ast
from unreal import MaterialProperty as P
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); SRC = ROOT+"/assets/game/keeps"; DST = "/Game/Yard/Keeps"
AT, EAL, MEL = u.AssetToolsHelpers.get_asset_tools(), u.EditorAssetLibrary, u.MaterialEditingLibrary; E = MEL.create_material_expression; load = EAL.load_asset
WANT = {"con", "out", "smp", "k3", "k1", "hl", "par", "spar", "coat", "T", "NOISE_", "shared", "seen", "PAINT_M", "wren", "pane", "PANE_HLSL", "atlas"}; full = open(ROOT+"/tools/build_play.py").read(); GOT = {}  # the finishes of the yard and the ships, taken from where they are kept so that they stay the same
for n in ast.parse(full).body:
    k = n.name if isinstance(n, ast.FunctionDef) else n.targets[0].id if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name) else None
    if k in WANT and k not in GOT: GOT[k] = ast.get_source_segment(full, n)
assert not WANT-set(GOT), WANT-set(GOT); MPC = load("/Game/Play/MPC_Env"); SHIPS = ROOT+"/assets/game"
for k, src in GOT.items():
    if k != "wren": exec(src)
def new(name, inst=True):
    p = f"{DST}/{name}"; m = load(p) if EAL.does_asset_exist(p) else AT.create_asset(name, DST, u.Material, u.MaterialFactoryNew()); MEL.delete_all_material_expressions(m); m.set_editor_property("used_with_instanced_static_meshes", True); return m
def bring(f, opt=None): t = u.AssetImportTask(); t.filename, t.destination_path, t.automated, t.replace_existing, t.save = f, DST, True, True, False; t.options = opt; AT.import_asset_tasks([t]); return load(f"{DST}/{os.path.basename(f)[:-4]}")
C_ = u.TextureCompressionSettings
def tex(f, kind):
    a = bring(f); a.set_editor_property("srgb", kind == "color"); a.set_editor_property("compression_settings", {"normal": C_.TC_NORMALMAP, "color": C_.TC_DEFAULT, "bc7": C_.TC_BC7}.get(kind, C_.TC_MASKS)); a.set_editor_property("flip_green_channel", kind == "normal"); return a
def tpar(m, n, t, kind): x = E(m, u.MaterialExpressionTextureSampleParameter2D, -900, 0); x.set_editor_property("parameter_name", n); x.set_editor_property("texture", t); x.set_editor_property("sampler_type", {"color": u.MaterialSamplerType.SAMPLERTYPE_COLOR, "normal": u.MaterialSamplerType.SAMPLERTYPE_NORMAL, "bc7": u.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR}.get(kind, u.MaterialSamplerType.SAMPLERTYPE_MASKS)); return x
def done(m): MEL.recompile_material(m); EAL.save_loaded_asset(m, False); return m
only = [n for n in os.environ.get("KEEPS_ONLY", "").split(",") if n]; names = sorted(f[5:-4] for f in os.listdir(SRC) if f.startswith("SM_Kp") and f.endswith(".fbx")); names = [n for n in names if not only or n in only]
with u.ScopedEditorTransaction("keeps"):
    maps = {n: {k: tex(f"{SRC}/T_Kp{n}_{k}.png", k) for k in ("color", "orm", "normal")} for n in names if os.path.exists(f"{SRC}/T_Kp{n}_color.png")}
    have = load(DST+"/T_KpBoard3_color") and {k: load(f"{DST}/T_KpBoard3_{k}") for k in ("color", "orm", "normal")} or next(iter(maps.values()))
    # one finish for everything modelled here: the baked atlas, with the reflections the yard's own paint and metal have
    MASTER = {}
    for two in (False, True):
        m = new("M_Kp"+("Two" if two else "")); m.set_editor_property("two_sided", two); c, o, n = tpar(m, "Color", have["color"], "color"), tpar(m, "Orm", have["orm"], "orm"), tpar(m, "Normal", have["normal"], "normal"); big, mid = smp(m, T("basalt_rough"), 1.3, "mask"), smp(m, T("basalt_rough"), 4.1, "mask")
        out(c, P.MP_BASE_COLOR, "RGB"); r = hl(m, "return clamp(R,.08,.97);", "FLOAT1", R=(o, "G")); out(r, P.MP_ROUGHNESS); out(o, P.MP_METALLIC, "B"); out(o, P.MP_AMBIENT_OCCLUSION, "R"); out(n, P.MP_NORMAL, "RGB")
        a = coat(m, hl(m, "return .24*saturate(1.35-R*1.5);", "FLOAT3", R=(o, "G")), r, (o, "R"), big, mid); b = seen(m, hl(m, "return saturate(C*1.2+.03);", "FLOAT3", C=(c, "RGB")), r, hl(m, "return A*A;", "FLOAT1", A=(o, "R"))); out(hl(m, "return lerp(A,B,saturate(M));", "FLOAT3", A=a, B=b, M=(o, "B")), P.MP_EMISSIVE_COLOR); MASTER[two] = done(m)
    m = new("M_KpLamp"); out(k3(m, (.02, .02, .02)), P.MP_BASE_COLOR); out(k3(m, (6.5, 5.7, 4.6)), P.MP_EMISSIVE_COLOR); LAMP = done(m)
    m = new("M_KpRoom"); out(k3(m, (.3, .25, .2)), P.MP_BASE_COLOR); out(k3(m, (3.2, 2.0, 1.0)), P.MP_EMISSIVE_COLOR); ROOM = done(m)
    def glass(name, base, lo, hi, f0, ro, two=False):  # thin, more solid seen edge on, with the yard's reflections over it
        m = new(name); m.set_editor_property("blend_mode", u.BlendMode.BLEND_TRANSLUCENT); m.set_editor_property("translucency_lighting_mode", u.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING); m.set_editor_property("two_sided", two); out(k3(m, base), P.MP_BASE_COLOR); out(k1(m, ro), P.MP_ROUGHNESS)
        out(hl(m, f"return lerp({lo},{hi},pow(1-saturate(abs(dot(normalize(N),normalize(V)))),4));", "FLOAT1", N=E(m, u.MaterialExpressionPixelNormalWS, 0, 0), V=E(m, u.MaterialExpressionCameraVectorWS, 0, 0)), P.MP_OPACITY); out(seen(m, k3(m, f0), k1(m, ro)), P.MP_EMISSIVE_COLOR); return done(m)
    PANE = glass("M_KpGlass", (.02, .02, .02), .05, .55, (.06, .062, .066), .04); pane("M_KpClear", "/Game/Yard/Keeps", (.96, 1.0, 1.04), .09, .04, .94); pane("M_KpGold", "/Game/Yard/Keeps", (1.35, .98, .48), .55, .10, .55)  # the boats' own canopy glass with another coating, as tools/build_cabs.py makes it
    # ---- the clock figures: which one is the instance's own number
    fig = tex(SRC+"/T_KpFigures.png", "mask"); m = new("M_KpFlap"); d = E(m, u.MaterialExpressionPerInstanceCustomData, -1300, 0); d.set_editor_property("data_index", 0); uv = E(m, u.MaterialExpressionTextureCoordinate, -1300, 0); x = E(m, u.MaterialExpressionTextureSample, -900, 0); x.set_editor_property("texture", fig); x.set_editor_property("sampler_type", u.MaterialSamplerType.SAMPLERTYPE_MASKS)
    con(hl(m, "return float2((clamp(U.x,.004,.996)+min(D,10))/11,U.y);", "FLOAT2", U=uv, D=d), x, "UVs"); w = hl(m, "return F*(D<10.5)*smoothstep(.008,.014,abs(U.y-.5));", "FLOAT1", F=(x, "R"), D=d, U=uv); out(hl(m, "return lerp(float3(.018,.018,.019),float3(.72,.70,.65),W)*lerp(.35,1,smoothstep(.0,.02,abs(U.y-.5)));", "FLOAT3", W=w, U=uv), P.MP_BASE_COLOR); out(k1(m, .62), P.MP_ROUGHNESS); out(hl(m, "return W*float3(.16,.15,.13);", "FLOAT3", W=w), P.MP_EMISSIVE_COLOR); FLAP = done(m)  # the lamp over the clock is what lights them: a little of it is put in here
    # ---- the stones on the shelf: a finish each, worked out in the stone itself
    m = new("M_KpStone"); A, B, G = par(m, "A", (.2, .2, .2, 1)), par(m, "B", (.1, .1, .1, 1)), par(m, "Glow", (0, 0, 0, 0)); s = {k: spar(m, k, v) for k, v in dict(Bands=0, Frost=0, Bubble=0, Rough=.8, Vein=.5).items()}; lp = E(m, u.MaterialExpressionLocalPosition, 0, 0); nw = E(m, u.MaterialExpressionVertexNormalWS, 0, 0)
    pat = NOISE_+"float3 p=L*.045; float n=q.n(p*2.2)*.6+q.n(p*7)*.3+q.n(p*23)*.1; float s=sin(dot(L,normalize(float3(.25,.35,.9)))*.42+n*2.6); float bnd=smoothstep(-.22,.22,s)*Bands; float e=q.e(p*1.6+n*.7); float vn=smoothstep(.09,.0,e); float fr=saturate(smoothstep(.25,.75,N.z*.55+n)*Frost); float bub=smoothstep(1,.86,length((L-float3(-14,26,16))/float3(17,17,17)))*Bubble; "
    K_ = dict(L=lp, N=nw, Bands=s["Bands"], Frost=s["Frost"], Bubble=s["Bubble"], Vein=s["Vein"]); out(hl(m, pat+"float3 c=lerp(A,B,saturate(bnd+(1-Bands)*smoothstep(.42,.66,n))); c*=lerp(.72,1.18,q.n(p*41)); c=lerp(c,c*.45,vn*Vein); c=lerp(c,float3(.80,.84,.88),fr); c=lerp(c,float3(.05,.065,.07),bub); return c;", "FLOAT3", A=A, B=B, **K_), P.MP_BASE_COLOR)
    out(hl(m, pat+"return lerp(lerp(R,.55,fr),.06,bub);", "FLOAT1", R=s["Rough"], **K_), P.MP_ROUGHNESS); out(hl(m, pat+"float r=length((L-float3(-14,26,16))/17); return G.rgb*(smoothstep(.45,.75,n)+.08)+bub*float3(.10,.13,.14)*smoothstep(.55,.95,r)*Bubble;", "FLOAT3", G=G, **K_), P.MP_EMISSIVE_COLOR); out(smp(m, T("regolith_normal"), 2.2, "normal"), P.MP_NORMAL, "RGB"); done(m)
    for n, v in dict(green=((.045, .105, .070), (.115, .185, .135), dict(Rough=.34)), pair=((.17, .15, .125), (.31, .275, .23), {}), striped=((.095, .083, .072), (.29, .265, .225), dict(Bands=1, Vein=0)), bubble=((.42, .42, .39), (.58, .57, .53), dict(Bubble=1, Rough=.5)), frost=((.12, .115, .11), (.19, .185, .18), dict(Frost=1)), red=((.17, .040, .018), (.30, .085, .040), {}), warm=((.13, .095, .070), (.24, .165, .110), dict(Rough=.62)), black=((.0045, .0045, .005), (.007, .007, .0075), dict(Rough=.93, Vein=0)), glow=((.055, .070, .055), (.10, .125, .095), dict(Glow=(.014, .085, .036)))).items():
        p = f"{DST}/M_KpStone_{n}"; i = load(p) if EAL.does_asset_exist(p) else AT.create_asset("M_KpStone_"+n, DST, u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew()); MEL.set_material_instance_parent(i, m); [MEL.set_material_instance_vector_parameter_value(i, k, u.LinearColor(*c, 1)) for k, c in (("A", v[0]), ("B", v[1]), ("Glow", v[2].pop("Glow", (0, 0, 0))))]; [MEL.set_material_instance_scalar_parameter_value(i, k, x_) for k, x_ in v[2].items()]; MEL.update_material_instance(i); EAL.save_loaded_asset(i, False)
    # ---- the ships' own paint with the player's coats over it: the ship finish of build_play.py, with a mask between the atlas and the light
    if not only and os.path.exists(SRC+"/T_KpMask_Wren_body.png"):
        def coats(m, col, metal=False):
            q = E(m, u.MaterialExpressionTextureSample, -900, 0); q.set_editor_property("texture", MASK[col]); q.set_editor_property("sampler_type", u.MaterialSamplerType.SAMPLERTYPE_MASKS); pr = dict(Ri=spar(m, "Ribs", 0), Le=spar(m, "Legs", 0), Fr=spar(m, "Fresh", 0), Q=(q, "RGB"))  # blue: half for white panels, full for the bands
            if metal: return hl(m, "return M*(1-saturate(Q.r*max(Ri,Fr)+Q.g*max(Le,Fr)+saturate(Q.b*2)*Fr));", "FLOAT1", M=(smp(m, T(col+"_metal"), None, "mask"), "R"), **pr)
            return hl(m, "float B=smoothstep(.68,.82,Q.b), W=saturate(saturate(Q.b*2.2)-B+Q.r+Q.g); float l=dot(C,float3(.3,.59,.11)); float worn=saturate(l/.55); float3 c=C; c=lerp(c,float3(.74,.725,.69)*lerp(.86,1.02,worn),W*Fr); c=lerp(c,float3(.47,.130,.036)*lerp(.84,1.05,worn),B*Fr); c=lerp(c,float3(.47,.130,.036)*lerp(.80,1.05,worn),Q.r*Ri); c=lerp(c,float3(.80,.785,.75)*lerp(.86,1.02,worn),Q.g*Le); return c;", "FLOAT3", C=(smp(m, T(col+"_color")), "RGB"), **pr)
        src = GOT["wren"]; SWAP = (('c = (smp(m, T(col+"_color")), "RGB")', 'c = coats(m, col)'), ('mt = (smp(m, T(col+"_metal"), None, "mask"), "R")', 'mt = coats(m, col, True)'), ('new("W_"+name, False)', 'new("M_KpHull_"+name)'))
        for a, b in SWAP: assert src.count(a) == 1, f"build_play.py's wren() has changed: {a}"; src = src.replace(a, b)
        SRC, keep = SHIPS, SRC; exec(src); MASK = {}
        for s_ in ("Wren", "Heron", "Auk", "Tern", "Pelican"):
            for n in ("body", "cabin"):
                f = f"{keep}/T_KpMask_{s_}_{n}.png"; col = f"{s_.lower()}_{n}"
                if os.path.exists(f): MASK[col] = tex(f, "mask"); nm = f"{col}_normal"; done(wren(f"{s_}_{n}", col, 0, 0, nm if os.path.exists(f"{SHIPS}/{nm}.png") else None)); u.log(f"KEEPS hull paint {s_} {n}")
        SRC = keep
    opt = u.FbxImportUI(); opt.import_materials = opt.import_textures = opt.import_animations = False; opt.import_mesh = True; opt.import_as_skeletal = False; sd = opt.static_mesh_import_data; sd.combine_meshes = True; sd.generate_lightmap_u_vs = False; sd.auto_generate_collision = False; sd.normal_import_method = u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS; sd.static_mesh_lod_group = "SmallProp"
    for n in names:
        a = bring(f"{SRC}/SM_Kp{n}.fbx", opt); mi = None
        if n in maps:
            p = f"{DST}/M_Kp_{n}"; mi = load(p) if EAL.does_asset_exist(p) else AT.create_asset("M_Kp_"+n, DST, u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew()); MEL.set_material_instance_parent(mi, MASTER[n.startswith("Planter")]); [MEL.set_material_instance_texture_parameter_value(mi, k.capitalize(), t) for k, t in maps[n].items()]; MEL.update_material_instance(mi)
        for i, s_ in enumerate(a.static_materials):
            k = str(s_.material_slot_name).split(".")[0]; q = FLAP if n == "Flap" else dict(lamp=LAMP, glass=PANE, room=ROOM).get(k, mi); a.set_material(i, q) if q else u.log_error(f"KEEPS no material {n} {k}")
        u.log(f"KEEPS {n}: {a.get_num_lods()} levels, slots {[str(s_.material_slot_name) for s_ in a.static_materials]}")
for p in EAL.list_assets(DST, True): EAL.save_asset(p.split(".")[0], False)
u.log(f"KEEPS done {len(names)}")
