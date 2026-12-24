"""The asteroids you mine: skin, inside and loose stones for each shape from art/blender/rocks.py. Run by build_play.py, or alone to redo only the rocks:
UnrealEditor-Cmd Overburden.uproject -run=pythonscript -script=tools/build_rocks.py -AllowCommandletRendering"""
import unreal as u, os
if "heatwork" not in globals():  # alone: borrow the helpers, build nothing else
    ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); __s = open(ROOT+"/tools/build_play.py").read(); __o = open(ROOT+"/tools/build_look.py").read().split("ALL = (")[0]; exec(__o)
    __h = __s.split("exec(__here)")[1].split("\n", 1)[1]; exec(__h.split("# ---- what bright metal sees")[0]); exec(__s[__s.index("NOISE = "):__s.index("for n in (\"rock_big\", \"rock_small\"):  # the scan")])
    ALONE = True
else: ALONE = False
# col: the weathered skin. fine: gravel and dust. dust: how much of the skin it covers. grains: round grains in the break. Albedo as measured: rubble rocks are darker than coal
ROCKS = dict(
    rubble_a=dict(col=(.062, .059, .056), fine=(.074, .071, .066), dust=.95, bias=.02, tone=1.25, metal=0., rough=.96, spec=.20, ice=0., crag=1.0, grains=1., inside=(.118, .115, .111)),
    monolith=dict(col=(.054, .056, .061), fine=(.046, .046, .048), dust=.80, bias=-.30, tone=1.15, metal=0., rough=.88, spec=.30, ice=0., crag=.90, grains=.25, inside=(.155, .160, .170)),
    ice=dict(col=(.038, .041, .046), fine=(.058, .062, .068), dust=.55, bias=-.25, tone=.8, metal=0., rough=.90, spec=.25, ice=1., crag=.60, grains=.5, inside=(.10, .10, .10)),
    metal=dict(col=(.030, .027, .025), fine=(.036, .030, .026), dust=.30, bias=-.55, tone=.6, metal=.86, rough=.80, spec=.35, ice=0., crag=.22, grains=.15, inside=(.30, .295, .285)),
    spinner=dict(col=(.062, .054, .047), fine=(.072, .063, .055), dust=.80, bias=.02, tone=.9, metal=0., rough=.95, spec=.22, ice=0., crag=.75, grains=.8, inside=(.115, .105, .095)),
    hollow=dict(col=(.058, .049, .042), fine=(.052, .046, .041), dust=.55, bias=-.25, tone=.8, metal=0., rough=.95, spec=.20, ice=0., crag=1.0, grains=.6, inside=(.100, .090, .080)))
for v in ROCKS.values(): v.update({k: tuple(x*f for x in v[k]) for k, f in (("col", .56), ("fine", .56), ("inside", .46))})  # judged in the game under the ship's lamps, which more than double the sunlight. Rubble stays at its measured .035 to .045: the first rock of the game is seen at 155 m, beyond the lamps, against a bright Earth
ROCKS = {k: v for k, v in list(ROCKS.items())[:1]+[("rubble_b", dict(ROCKS["rubble_a"], col=(.0385, .0355, .0325), fine=(.047, .043, .039), bias=.06))]+list(ROCKS.items())[1:]}
for n in ("rubble", "crag", "breccia"): a = tex(f"{ROOT}/assets/tex/{n}_normal.png", "normal"); a.set_editor_property("flip_green_channel", False); tex(f"{ROOT}/assets/tex/{n}_mask.png", "mask")
for n in ROCKS: a = tex(f"{SRC}/rock_{n}_normal.png", "mask"); a.set_editor_property("compression_settings", u.TextureCompressionSettings.TC_BC7); tex(f"{SRC}/rock_{n}_mask.png", "mask")  # normals in the rock's own axes: a cut piece needs no tangents
__q = u.FbxImportUI(); __q.import_materials = __q.import_textures = __q.import_animations = False; __q.import_mesh = True; __q.import_as_skeletal = False; __z = __q.static_mesh_import_data; __z.combine_meshes = True; __z.generate_lightmap_u_vs = False; __z.auto_generate_collision = False; __z.normal_import_method = u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
# ---- three flat projections, only the ones that count are read. G gives the slope as a vector in the rock's axes, so any number of layers simply add
TRI = NOISE.replace("F q; ", "")+"""struct Tr{float3 w; float3 wt(float3 n){w=pow(abs(n),6); w/=w.x+w.y+w.z; w=max(w-.09,0); w/=w.x+w.y+w.z; return w;}
 float3 sl(Texture2D t,SamplerState s,float2 v,float2 a,float2 b){float3 q=UnpackNormalMap(Texture2DSampleGrad(t,s,v,a,b)).xyz; return float3(q.xy/max(q.z,.25),0);}
 float3 g(Texture2D t,SamplerState s,float3 p,float3 a,float3 b){float3 r=0,q; if(w.x>0){q=sl(t,s,p.yz,a.yz,b.yz); r+=float3(0,q.x,q.y)*w.x;} if(w.y>0){q=sl(t,s,p.zx,a.zx,b.zx); r+=float3(q.y,0,q.x)*w.y;} if(w.z>0){q=sl(t,s,p.xy,a.xy,b.xy); r+=float3(q.x,q.y,0)*w.z;} return r;}
 float3 m(Texture2D t,SamplerState s,float3 p,float3 a,float3 b){float3 r=0; if(w.x>0) r+=Texture2DSampleGrad(t,s,p.yz,a.yz,b.yz).rgb*w.x; if(w.y>0) r+=Texture2DSampleGrad(t,s,p.zx,a.zx,b.zx).rgb*w.y; if(w.z>0) r+=Texture2DSampleGrad(t,s,p.xy,a.xy,b.xy).rgb*w.z; return r;}}; F q; Tr T; """
def obj(m, t): x = E(m, u.MaterialExpressionTextureObject, -900, 0); x.set_editor_property("texture", globals()["T"](t)); x.set_editor_property("sampler_type", u.MaterialSamplerType.SAMPLERTYPE_NORMAL if t.endswith("normal") else u.MaterialSamplerType.SAMPLERTYPE_MASKS); return x
def tpar(m, n, t, kind): x = E(m, u.MaterialExpressionTextureSampleParameter2D, -900, 0); x.set_editor_property("parameter_name", n); x.set_editor_property("texture", globals()["T"](t)); x.set_editor_property("sampler_type", kind); return x
def many(m, code, outs, **ins):  # one sum, several results
    c = hl(m, code, "FLOAT3", **ins); L = []
    for n, k in outs.items(): o = u.CustomOutput(); o.set_editor_property("output_name", n); o.set_editor_property("output_type", getattr(u.CustomMaterialOutputType, "CMOT_"+k)); L.append(o)
    c.set_editor_property("additional_outputs", L); return c
def finish(m, c, k): out(c, P.MP_BASE_COLOR, "return"); out(c, P.MP_ROUGHNESS, "Ro"); out(c, P.MP_METALLIC, "Me"); out(c, P.MP_SPECULAR, "Sp"); out(turn(m, c, "LOCAL", "WORLD", "No"), P.MP_NORMAL); out(hl(m, GLOW, "FLOAT3", K=k), P.MP_EMISSIVE_COLOR); MEL.recompile_material(m)
OUTS = dict(Ro="FLOAT1", Me="FLOAT1", Sp="FLOAT1", No="FLOAT3")
# ---- the skin: boulders come with the shape. Here: a broken face on each of them, and gravel down to grit lying in the hollows between
m = new("M_skin", True); m.set_editor_property("tangent_space_normal", False); lp, wp = local(m); k = heatwork(m, lp); ln = turn(m, E(m, u.MaterialExpressionVertexNormalWS, 0, 0), "WORLD", "LOCAL")
SKIN = TRI+"""float3 p=(Q+O.xyz)*S*2.3, a=ddx(p), b=ddy(p), n=normalize(N), B=normalize(BN*2-1); T.wt(n);
 float big=q.n(p*.21+7), br=q.n(p*.9+3); float3 cm=T.m(CM,CMSampler,p/2,a/2,b/2), cs=0; float px=max(length(a),length(b));  // metres a pixel covers
 float mv=smoothstep(.46,.54,q.n(p*.33+19)); float3 o1=float3(.31,.67,.13), rm=0, rs=0; if(mv<1) rm+=T.m(RM,RMSampler,p/3,a/3,b/3)*(1-mv); if(mv>0) rm+=T.m(RM,RMSampler,p/2.3+o1,a/2.3,b/2.3)*mv;
 float gv=saturate((M.r*Du.x+Du.y+(br-.5)*.35+(rm.r-.45)*.9)*3.2); float nr=1-smoothstep(.05,.09,px);
 if(gv>0){ if(mv<1) rs+=T.g(RN,RNSampler,p/3,a/3,b/3)*(1-mv); if(mv>0) rs+=T.g(RN,RNSampler,p/2.3+o1,a/2.3,b/2.3)*mv; if(nr>0) rs+=T.g(RN,RNSampler,p/.62+o1,a/.62,b/.62)*.55*nr; }
 if(gv<1){ cs=T.g(CN,CNSampler,p/2,a/2,b/2)*.8+T.g(CN,CNSampler,p/7.3+.37,a/7.3,b/7.3)*.75; if(nr>0) cs+=T.g(CN,CNSampler,p/.47,a/.47,b/.47)*.45*nr; }  // only what shows is read
 float3 sl=lerp(cs*Du.z,rs*.95,gv); sl*=lerp(.22,1,smoothstep(.10,.62,dot(n,normalize(Vw)))); sl-=B*dot(sl,B); No=normalize(B+sl);
 float bt=lerp(1,lerp(.50,1.62,M.g),Du.w); bt*=1+1.1*smoothstep(.80,.92,M.g)*Du.w; float ct=lerp(.66,1.36,cm.g)*lerp(.80,1.08,cm.r)*lerp(1,.62,cm.b); float gt=lerp(.35,1.95,rm.g)*lerp(.72,1.08,saturate(rm.r*1.4));
 float ed=(1-I)*M.b; float3 c=lerp(C.rgb*bt*ct*(1+.38*ed),D.rgb*gt,gv)*lerp(.82,1.16,big);
 float ic=I*saturate((M.b-.28+(cm.g-.5)*.9+(br-.5)*.35)*3)*(1-gv*.6); float3 icc=lerp(float3(.085,.13,.155),float3(.20,.255,.28),saturate(cm.r*.7+br*.6-.15)); c=lerp(c,icc,ic);
 float me=0; if(Mt>0) me=Mt*(1-gv)*smoothstep(.70,1.45,ed*.80+(cm.g-.5)*1.1+(q.n(p*5.3+8)-.5)*1.1+(br-.5)*.9); c=Mt>0?lerp(c,float3(.15,.144,.135)*lerp(.6,1.15,cm.r),me):c;
 float s=1-saturate(K.y*1.4)*.6; c=lerp(c,c*2.1+.02,K.z*.8)*s*(1-.96*K.x); Me=me*.9; Ro=lerp(lerp(lerp(Rg,.46,me),.97,gv),.42,ic); Ro=saturate(Ro+(cm.g-.5)*.16*(Mt>0?1:.4)); Sp=lerp(Sq,.4,ic)*(1-.9*K.x); return c;"""
R0 = "rubble_a"; c = many(m, SKIN, OUTS, Q=lp, O=(par(m, "Off", (0, 0, 0, 0)), "RGBA"), S=spar(m, "Grain", .004), N=ln, Vw=turn(m, E(m, u.MaterialExpressionCameraVectorWS, 0, 0), "WORLD", "LOCAL"), BN=(tpar(m, "Nrm", f"rock_{R0}_normal", u.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR), "RGB"), M=(tpar(m, "Msk", f"rock_{R0}_mask", u.MaterialSamplerType.SAMPLERTYPE_MASKS), "RGB"), CN=obj(m, "crag_normal"), CM=obj(m, "crag_mask"), RN=obj(m, "rubble_normal"), RM=obj(m, "rubble_mask"), C=(par(m, "Col", (.04, .04, .04, 1)), "RGBA"), D=(par(m, "Fine", (.05, .05, .05, 1)), "RGBA"), Du=(par(m, "Mix", (1, 0, 1, 1)), "RGBA"), Mt=spar(m, "Metal", 0), Rg=spar(m, "Rough", .95), Sq=spar(m, "Spec", .2), I=spar(m, "Icy", 0), K=k); finish(m, c, k)
# ---- the break. A thin burnt crust where it meets the skin, then grey stone packed with round grains, bits of older rock and flecks of metal. Ice and ore as before
m = new("M_fresh_play", False); m.set_editor_property("tangent_space_normal", False); lp, wp = local(m); k = heatwork(m, lp); ln = turn(m, E(m, u.MaterialExpressionVertexNormalWS, 0, 0), "WORLD", "LOCAL"); sc = spar(m, "Grain", .004); off = par(m, "Off", (0, 0, 0, 0)); lo = hl(m, "return Q+O.xyz;", "FLOAT3", Q=lp, O=(off, "RGBA")); vc = par(m, "Vein", (.3, .2, .08, 0))
ICE = "float4 c; { float3 p=Q*S*1.5; float3 w=p+(float3(q.n(p*1.1),q.n(p*1.1+17),q.n(p*1.1+31))-.5)*.9; float deep=smoothstep(.30,.72,q.n(w*1.7+5)*.7+q.n(p*7)*.3); float ck=0; float3 d[3]={normalize(float3(.8,.3,.5)),normalize(float3(-.4,.9,.2)),normalize(float3(.2,-.5,.85))}; for(int i=0;i<3;i++){ float s=abs(frac(dot(w,d[i])*(1.1+.6*i)+.2*i)-.5)*2; ck=max(ck,(1-smoothstep(.01,.05,s))*smoothstep(.38,.6,q.n(p*2.6+30*i))); } float dust=saturate(smoothstep(.50,.78,q.n(float3(p.x*2,p.y*2,p.z*11)+60))*.60+smoothstep(.62,.72,q.n(p*30+9))*.30); float3 k=lerp(float3(.52,.58,.60),float3(.20,.29,.34),deep); k=lerp(k,float3(.74,.79,.81),ck*.85); c=float4(k*(1-dust),ck); }"
ice_ = hl(m, NOISE+"if(J<.5) return 0; "+ICE+" return c;", "FLOAT4", Q=lo, S=sc, J=(spar(m, "Ice", 0)))
ve = hl(m, NOISE+"if(V<=0) return 0; float3 p=Q*S*1.5; float3 d=normalize(float3(.52,.35,.78)); float3 w=p+(float3(q.n(p*1.3),q.n(p*1.3+17),q.n(p*1.3+31))-.5)*.75+(float3(q.n(p*5),q.n(p*5+17),q.n(p*5+31))-.5)*.16; float t=dot(w,d)*1.15; float s=abs(frac(t+.31)-.5)*2; float sw=q.n(p*2.3+40); float wd=.10*smoothstep(.34,.80,sw)+.012; float br=q.n(p*21); float seam=1-smoothstep(wd*.55,wd*(.8+.7*br),s); float3 d2=normalize(float3(-.61,.72,.33)); float s2=abs(frac(dot(w,d2)*2.3)-.5)*2; float str=(1-smoothstep(.012,.034,s2))*smoothstep(.55,.72,q.n(p*3.1+70)); float ns=smoothstep(.62,.05,s); float gr=smoothstep(.74-.13*ns,.80-.11*ns,q.n(p*34))*(.25+.75*ns); float gap=smoothstep(.20,.42,q.n(p*13+9)); return saturate(max(max(seam,str)*gap,gr))*V;", "FLOAT1", Q=lo, S=sc, V=(vc, "A"))  # ore the way it sits in real stone: thin seams that pinch and swell, stringers off them, grains thicker near the seams
FRESH = TRI+"""float3 p=Q*S*2.3, a=ddx(p), b=ddy(p), n=normalize(N); T.wt(n); float br=q.n(p*1.1+3), f2=q.n(p*6.5+11);
 float3 g1=T.m(GM,GMSampler,p/1.2,a/1.2,b/1.2), g2=T.m(GM,GMSampler,p/5.3+.4,a/5.3,b/5.3); float3 s1=T.g(GN,GNSampler,p/1.2,a/1.2,b/1.2), s2=T.g(GN,GNSampler,p/5.3+.4,a/5.3,b/5.3), s3=T.g(CN,CNSampler,p/3.1,a/3.1,b/3.1);
 float d=UV.x*S*2.3, th=max((.03+.30*br*br)*(.35+1.3*f2)+(g2.r-.5)*.09+(g1.r-.5)*.03,.012); float cr=Cr*UV.y*(1-smoothstep(th*.86,th,d)), sh=Cr*UV.y*(1-smoothstep(th,th*2.6+.02,d))*(1-cr);
 float3 sl=s1*(.35+.5*Gr)+s2*.45+s3*.8; sl=lerp(sl,s3*.55+s2*.25,saturate(Fe*1.2)); sl=lerp(sl,s3*.55,J); sl=lerp(sl,T.g(CN,CNSampler,p/.8,a/.8,b/.8)*.9,cr); sl-=n*dot(sl,n); No=normalize(n+sl);
 float t1=lerp(1,lerp(.35,1.95,g1.g),.25+.75*Gr)*lerp(.75,1.12,g1.r), t2=lerp(.62,1.5,g2.g)*lerp(.86,1.06,g2.r); float3 c=In.rgb*t1*t2*lerp(.86,1.14,br);
 float fl=saturate(g1.b*(.35+Fe)+(g2.b>.4?Fe*.9:0))*(1-J); float fe=saturate(Fe*1.25-.35)*smoothstep(.15,.55,g2.r*.7+br*.4); float me=max(fl,fe); c=lerp(c,float3(.215,.208,.198)*lerp(1,1.45,saturate(Fe))*lerp(.75,1.15,g1.r),me);
 c=lerp(c,V.rgb*lerp(.6,1.35,g1.r),E*(1-cr)); me=lerp(me,Vm,E); c=lerp(c,I.rgb*lerp(.78,1.08,g1.r),J); me*=1-J;
 float ro=lerp(.86,lerp(.54,.42,saturate(Fe)),me); ro=lerp(ro,.34+.25*E+.35*I.a*J,max(E*.6,J)); c*=lerp(1,float3(.80,.70,.62),sh*.75); c=lerp(c,float3(.0085,.0078,.0072)*lerp(.6,1.6,g1.g),cr); me*=1-cr; ro=lerp(ro,.72,cr);
 c=lerp(c,c*1.4,K.z*.4)*(1-.94*K.x*(1-.6*J)); Me=me; Ro=clamp(ro,.1,1); Sp=lerp(.3,.5,J)*(1-.9*K.x); return c;"""
c = many(m, FRESH, OUTS, Q=lo, S=sc, N=ln, UV=E(m, u.MaterialExpressionTextureCoordinate, 0, 0), GN=obj(m, "breccia_normal"), GM=obj(m, "breccia_mask"), CN=obj(m, "crag_normal"), In=(par(m, "Inside", (.09, .088, .085, 1)), "RGBA"), Gr=spar(m, "Grains", 1), Fe=spar(m, "Iron", .25), J=spar(m, "Ice", 0), I=ice_, V=(vc, "RGBA"), Vm=spar(m, "VeinMetal", .8), E=ve, Cr=spar(m, "Crust", 0), K=k); finish(m, c, k)
# ---- the loose stones: the same broken faces, each stone its own shade
m = new("M_loose", True); uv = E(m, u.MaterialExpressionTextureCoordinate, 0, 0); uv.set_editor_property("u_tiling", .6); uv.set_editor_property("v_tiling", .6); cm = smp(m, T("crag_mask"), None, "mask"); con(uv, cm, "UVs"); cn = smp(m, T("crag_normal"), None, "normal"); con(uv, cn, "UVs"); ri = E(m, u.MaterialExpressionPerInstanceRandom, 0, 0)
out(hl(m, "float t=lerp(.50,1.55,R)*(R>.95?1.3:1); return C.rgb*t*lerp(.68,1.34,M.g)*lerp(.8,1.08,M.r);", "FLOAT3", C=(par(m, "Col", (.045, .043, .04, 1)), "RGBA"), R=ri, M=(cm, "RGB")), P.MP_BASE_COLOR); out(spar(m, "Rough", .95), P.MP_ROUGHNESS); out(spar(m, "Spec", .2), P.MP_SPECULAR); out(spar(m, "Metal", 0), P.MP_METALLIC); out(cn, P.MP_NORMAL, "RGB"); MEL.recompile_material(m)
def inst(name, parent, vec={}, num={}, tx={}):
    p = f"/Game/Play/{name}"
    if EAL.does_asset_exist(p): EAL.delete_asset(p)
    i = AT.create_asset(name, "/Game/Play", u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew()); MEL.set_material_instance_parent(i, load("/Game/Play/"+parent))
    for n, v in vec.items(): MEL.set_material_instance_vector_parameter_value(i, n, u.LinearColor(*v))
    for n, v in num.items(): MEL.set_material_instance_scalar_parameter_value(i, n, v)
    for n, v in tx.items(): MEL.set_material_instance_texture_parameter_value(i, n, T(v))
    MEL.update_material_instance(i); return i
for n, r in ROCKS.items():
    s = inst("MI_skin_"+n, "M_skin", dict(Col=(*r["col"], 1), Fine=(*r["fine"], 1), Mix=(r["dust"], r["bias"], r["crag"], r["tone"])), dict(Metal=r["metal"], Rough=r["rough"], Spec=r["spec"], Icy=r["ice"]), dict(Nrm=f"rock_{n}_normal", Msk=f"rock_{n}_mask"))
    inst("MI_fresh_"+n, "M_fresh_play", dict(Inside=(*r["inside"], 1)), dict(Grains=r["grains"])); inst("MI_loose_"+n, "M_loose", dict(Col=tuple(x*(1.0) for x in r["col"])+(1,)), dict(Rough=r["rough"], Spec=r["spec"], Metal=0.))
    for x in ("", "_spots"): imp(f"{SRC}/rock_{n}{x}.fbx", "/Game/Meshes", __q); a = load(f"/Game/Meshes/rock_{n}{x}"); a.set_editor_property("allow_cpu_access", True); a.set_material(0, s)  # the game reads both
    a = load(f"/Game/Meshes/rock_{n}"); a.get_editor_property("body_setup").set_editor_property("collision_trace_flag", u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
if ALONE:
    for q in ("Play", "Meshes", "Textures"): EAL.save_directory("/Game/"+q, True, True)
u.log(f"PLAY rocks {len(ROCKS)} saved True")
