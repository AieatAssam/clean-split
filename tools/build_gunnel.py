"""Runs inside Unreal: brings in Gunnel, the pilot in the seat and the tether, and makes their materials, all in /Game/Gunnel. It changes things in place, so whoever refers to them keeps them. Run art/blender/gunnel.py and rope.py first.
UnrealEditor-Cmd Game/Overburden.uproject -run=pythonscript -script=tools/build_gunnel.py -AllowCommandletRendering"""
import unreal as u, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); __keep = ROOT
exec(open(ROOT+"/tools/build_play.py").read().split('for n in ("paint", "foil", "regolith"):')[0])  # shares new, hl, smp, seen, shared
ROOT = __keep; SRC_ = ROOT+"/assets/game/gunnel"; DIR = "/Game/Gunnel"; EAL.make_directory(DIR)
def mine(name, *use):  # a material kept in place and drawn afresh
    p = f"{DIR}/{name}"; m = load(p) if EAL.does_asset_exist(p) else AT.create_asset(name, DIR, u.Material, u.MaterialFactoryNew()); MEL.delete_all_material_expressions(m)
    for f in use: m.set_editor_property("used_with_"+f, True)
    return m
def pic(n, kind):
    f = f"{SRC_}/{n}.png"
    if not os.path.exists(f): u.log_error("PLAY no picture "+f); return None
    imp(f, DIR); a = load(f"{DIR}/{n}"); a.set_editor_property("never_stream", True); C = u.TextureCompressionSettings
    a.set_editor_property("srgb", kind == "color"); a.set_editor_property("compression_settings", C.TC_BC7 if kind == "color" else C.TC_NORMALMAP if kind == "normal" else C.TC_MASKS); a.set_editor_property("flip_green_channel", kind == "normal"); return a
CAP_ = 7
def world(m, col, rough, ao=None, near=False):  # what a mirror on her shows: the Earth or whatever body EnvBall is, the Sun, and with near the rock, the line and her own arms, traced as plain round shapes that Story.cpp places
    code = NOISE_+"float3 n=normalize(N), v=normalize(V); n=normalize(n+v*saturate(-dot(n,v)+.02)); float3 r=reflect(-v,n), s=normalize(S.xyz), e=normalize(B.xyz); float w=max(R*.75,.006); float ca=sqrt(max(1-B.w*B.w,0)); float m=B.w>0?smoothstep(ca-w,ca+w*.35,dot(r,e)):0; float D=1/max(B.w,.001), b=dot(r,e)*D, h=b*b-D*D+1; float3 g=normalize(r*(b-sqrt(max(h,0)))-e*D); float day=saturate(dot(g,s)*1.1+.03); float3 gg=g*(1+K.w*6); float sw=q.n(gg*2.3+q.n(gg*5)*1.2)*.6+q.n(gg*13)*.28+q.n(gg*31)*.12; float3 c=lerp(K.rgb*(.5+sw),lerp(float3(.075,.105,.15),float3(.56,.57,.58),smoothstep(.42,.66,sw)),K.w); float3 o=c*day*2.6*m; o+=float3(.10,.13,.17)*K.w*smoothstep(ca-.22-w,ca,dot(r,e))*(1-m); o+=G.rgb*smoothstep(w,-w,r.z)*(1-m)*(.18+2.6*pow(q.n(r*6.5+q.n(r*15)*1.4),2.2)); float open=1;"
    if near:
        code += " float T=1e9; float3 hc=0; if(Rk.w>0){ float3 d=X-Rk.xyz; float bb=dot(d,r), cc=dot(d,d)-Rk.w*Rk.w, hh=bb*bb-cc; if(hh>0&&-bb-sqrt(hh)>0){ T=-bb-sqrt(hh); float3 nn=normalize(d+r*T); float a1=q.n(nn*9)*.6+q.n(nn*23)*.4; float3 n2=normalize(nn+.9*(float3(q.n(nn*17),q.n(nn*17+5),q.n(nn*17+9))-.5)); hc=float3(.105,.10,.092)*(.5+a1)*(saturate(dot(n2,s))*3+.08); } }"
        for i in range(CAP_): code += f" if(A{i}.w>0){{ float3 ba=B{i}.xyz-A{i}.xyz, oa=X-A{i}.xyz; float L2=dot(ba,ba), bd=dot(ba,r), bo=dot(ba,oa), ro=dot(r,oa), rr=A{i}.w; float a=L2-bd*bd, bq=L2*ro-bo*bd, cq=L2*dot(oa,oa)-bo*bo-rr*rr*L2, hq=bq*bq-a*cq; float t=-1, y=0; if(hq>=0){{ t=(-bq-sqrt(hq))/max(a,1e-4); y=bo+t*bd; if(y<=0||y>=L2){{ float3 oc=y<=0?oa:X-B{i}.xyz; float b2=dot(r,oc), h2=b2*b2-dot(oc,oc)+rr*rr; t=h2>0?-b2-sqrt(h2):-1; }} }} if(t>.5&&t<T){{ T=t; float3 pp=X+r*t; float3 nn=normalize(pp-A{i}.xyz-ba*saturate(dot(pp-A{i}.xyz,ba)/L2)); float fold=.8+.2*sin(y/sqrt(L2)*1.9); float3 al=B{i}.w>2.5?float3(.45,.30,.06):B{i}.w>1.5?float3(.13,.125,.11):float3(.58,.55,.50)*fold; hc=al*(saturate(dot(nn,s))*3+.16*saturate(dot(nn,e)+.6)+.05); }} }}"
        code += " if(dot(Fl.xyz,Fl.xyz)>.5){ float dn=dot(r,Fl.xyz), hz=(q.n(r*3.3)-.5)*.22+(q.n(r*10)-.5)*.07; if(dn<hz){ float tt=max(dot(X,Fl.xyz)-Fl.w,8)/max(-dn,.03); if(tt<T){ T=tt; float3 gp=X+r*tt; float a1=q.n(gp*.021)*.55+q.n(gp*.06)*.3+q.n(gp*.19)*.15; float3 n2=normalize(Fl.xyz+.8*(float3(q.n(gp*.045),q.n(gp*.045+5),q.n(gp*.045+9))-.5)); hc=float3(.105,.10,.092)*(.5+a1)*(saturate(dot(n2,s))*3*lerp(.25,1,smoothstep(.35,.6,q.n(gp*.012+3)))+.08); } } }"  # standing or lying on the rock: ground out to an uneven skyline, with the shadows of its stones
        code += " if(T<1e8){ o=hc; open=0; }"
    code += " float gl=saturate(dot(r,s)); o+=open*float3(1,.95,.88)*(pow(gl,lerp(6000,14,saturate(R*4)))*lerp(40,.6,saturate(R*4))+pow(gl,lerp(240,7,saturate(R*2)))*.35); float f=pow(1-saturate(dot(n,v)),5); return o*S.w*lerp(C,1,f)*A;"
    ins = dict(N=E(m, u.MaterialExpressionPixelNormalWS, 0, 0), V=E(m, u.MaterialExpressionCameraVectorWS, 0, 0), B=shared(m, "EnvBall"), K=shared(m, "EnvTint"), S=shared(m, "EnvSun"), G=shared(m, "EnvGround"), X=E(m, u.MaterialExpressionWorldPosition, 0, 0), C=col, R=rough, A=ao or k1(m, 1))
    if near:
        def full(n): c = par(m, n, (0, 0, 0, 0)); return hl(m, "return float4(P.rgb,Q);", "FLOAT4", P=c, Q=(c, "A"))
        ins["Rk"] = full("Rock"); ins["Fl"] = full("Floor"); ins.update({k+str(i): full(k+str(i)) for i in range(CAP_) for k in "AB"})
    return hl(m, code, "FLOAT3", **ins)
def done(m): MEL.recompile_material(m); EAL.save_loaded_asset(m)
def finish(name, pics, metal, use, weave=0):
    m = mine(name, *use); c = smp(m, pic(pics+"_color", "color")); o = smp(m, pic(pics+"_rough", "mask"), None, "mask"); n = smp(m, pic(pics+"_normal", "normal"), None, "normal"); out(hl(m, "return C*lerp(L,1,saturate(M*2));", "FLOAT3", C=(c, "RGB"), M=(o, "B"), L=spar(m, "Bright", .55)), P.MP_BASE_COLOR); out(o, P.MP_AMBIENT_OCCLUSION, "R"); out(o, P.MP_ROUGHNESS, "G"); out(o, P.MP_METALLIC, "B"); out(k1(m, .35), P.MP_SPECULAR)
    if weave: w = smp(m, pic("weave_normal", "normal"), weave, "normal"); out(hl(m, "float k=saturate(1.25-length(W-C)/260)*smoothstep(.62,.76,R); return normalize(float3(N.xy+D.xy*k*.55,N.z));", "FLOAT3", N=(n, "RGB"), D=(w, "RGB"), R=(o, "G"), W=E(m, u.MaterialExpressionWorldPosition, 0, 0), C=E(m, u.MaterialExpressionCameraPositionWS, 0, 0)), P.MP_NORMAL)
    else: out(n, P.MP_NORMAL, "RGB")
    if metal: r = world(m, hl(m, "return saturate(C*1.2);", "FLOAT3", C=(c, "RGB")), hl(m, "return R;", "FLOAT1", R=(o, "G")), hl(m, "return O*O;", "FLOAT1", O=(o, "R"))); out(hl(m, "return B*smoothstep(.5,.9,M);", "FLOAT3", B=r, M=(o, "B")), P.MP_EMISSIVE_COLOR)
    done(m); return m
SKIN = ("skeletal_mesh",); M_ = dict(M_Gunnel=finish("M_Gunnel", "gunnel", False, SKIN, 0 if not os.path.exists(SRC_+"/weave_normal.png") else 46), M_GunnelHard=finish("M_GunnelHard", "gunnel_hard", True, SKIN))
m = mine("M_GunnelVisor", *SKIN); out(k3(m, (.10, .054, .017)), P.MP_BASE_COLOR); out(k1(m, .10), P.MP_ROUGHNESS); out(k1(m, .85), P.MP_METALLIC); out(k1(m, .5), P.MP_SPECULAR); out(hl(m, "float f=1-saturate(dot(normalize(N),normalize(V))); return R+float3(.010,.0056,.0020)*(1+5*f*f*f);", "FLOAT3", R=world(m, k3(m, (.95, .63, .27)), k1(m, .02), None, True), N=E(m, u.MaterialExpressionPixelNormalWS, 0, 0), V=E(m, u.MaterialExpressionCameraVectorWS, 0, 0)), P.MP_EMISSIVE_COLOR); done(m); M_["M_GunnelVisor"] = m  # a gold film over the whole pane
def opts(skel):
    o = u.FbxImportUI(); o.import_materials = o.import_textures = o.import_animations = False; o.import_mesh = True; o.import_as_skeletal = skel; o.automated_import_should_detect_type = False; o.mesh_type_to_import = u.FBXImportType.FBXIT_SKELETAL_MESH if skel else u.FBXImportType.FBXIT_STATIC_MESH; d = o.skeletal_mesh_import_data if skel else o.static_mesh_import_data; d.normal_import_method = u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
    if skel: o.create_physics_asset = False
    else: d.combine_meshes = True; d.generate_lightmap_u_vs = False; d.auto_generate_collision = False
    return o
def bring(n, skel=False):
    f = f"{SRC_}/{n}.fbx"
    if not os.path.exists(f): return None
    imp(f, DIR, opts(skel)); a = load(f"{DIR}/{n}")
    if not a: u.log_error("PLAY did not come in: "+n); return None
    if skel:
        L = list(a.materials)
        for s in L: s.material_interface = M_[str(s.material_slot_name).split(".")[0]]
        a.set_editor_property("materials", L)
    else:
        for i, s in enumerate(a.static_materials): a.set_material(i, M_[str(s.material_slot_name).split(".")[0]])
    EAL.save_loaded_asset(a); b = a.get_bounds(); u.log(f"PLAY {n} box {b.origin} {b.box_extent} slots {[str(s.material_slot_name) for s in (a.materials if skel else a.static_materials)]}"); return a
# the tether: The line's mesh has no tangents, so its braid is lit through a frame worked out from the picture's own slope on screen
for n, c, r, me, sp in (("M_LineSteel", (.40, .385, .365), .34, 1, .5), ("M_LineDark", (.030, .030, .031), .62, 0, .35), ("M_LineOrange", (.46, .115, .028), .55, 0, .4)):
    m = mine(n, "skeletal_mesh", "spline_meshes"); f = smp(m, T("basalt_rough"), None, "mask"); q = E(m, u.MaterialExpressionWorldPosition, 0, 0); out(k3(m, c), P.MP_BASE_COLOR); out(k1(m, r), P.MP_ROUGHNESS); out(k1(m, me), P.MP_METALLIC); out(k1(m, sp), P.MP_SPECULAR)
    if me: out(world(m, k3(m, tuple(x*1.2 for x in c)), k1(m, r)), P.MP_EMISSIVE_COLOR)
    done(m); M_[n[6:].lower()] = m
FR_ = "float3 dp1=ddx(W), dp2=ddy(W); float2 d1=ddx(U), d2=ddy(U); float3 a=cross(dp2,G), b=cross(G,dp1); float3 t=a*d1.x+b*d2.x, s=a*d1.y+b*d2.y; float k=1/sqrt(max(max(dot(t,t),dot(s,s)),1e-12)); float far=saturate(1.5-length(W-C)/700); float3 n=normalize(N.xyz*2-1); n.xy*=far*1.5; return normalize(t*k*n.x+s*k*-n.y+G*n.z);"
for n, flat in (("M_Line", True), ("M_LineKnot", False)):
    m = mine(n, "skeletal_mesh"); uv = E(m, u.MaterialExpressionTextureCoordinate, 0, 0); wp = E(m, u.MaterialExpressionWorldPosition, 0, 0); cp = E(m, u.MaterialExpressionCameraPositionWS, 0, 0); c = smp(m, pic("line_color", "color")); o = smp(m, pic("line_rough", "mask"), None, "mask"); nn = smp(m, pic("line_normal", "normal"), None, "normal"); so = smp(m, T("basalt_rough"), None, "mask"); con(hl(m, "return float2(U.x*.5+.2,U.y*.031);", "FLOAT2", U=uv), so, "UVs"); s2 = smp(m, T("basalt_rough"), None, "mask"); con(hl(m, "return float2(U.x*.25,U.y*.11);", "FLOAT2", U=uv), s2, "UVs")
    out(hl(m, "A=saturate((A-.874)*9+.5); B=saturate((B-.874)*9+.5); float d=saturate(.18+smoothstep(.42,.85,A)*.55+smoothstep(.5,.9,B)*.35); return lerp(K,float3(.105,.090,.070),d*.62)*lerp(1,.86,d)*.55;", "FLOAT3", K=(c, "RGB"), A=(so, "R"), B=(s2, "R")), P.MP_BASE_COLOR); out(o, P.MP_AMBIENT_OCCLUSION, "R"); out(o, P.MP_ROUGHNESS, "G"); out(k1(m, .25), P.MP_SPECULAR)
    if flat: m.set_editor_property("tangent_space_normal", False); out(hl(m, FR_, "FLOAT3", W=wp, U=uv, C=cp, G=E(m, u.MaterialExpressionVertexNormalWS, 0, 0), N=hl(m, "return D*.5+.5;", "FLOAT3", D=(nn, "RGB"))), P.MP_NORMAL)
    else: out(nn, P.MP_NORMAL, "RGB")
    done(m); M_["line" if not flat else "braid"] = m
# the air that leaves her suit: a white fan, thickest at the tear, in threads that run outwards. Summed along the line of sight inside its cone, whose tip is the tear
m = mine("M_Jet"); m.set_editor_property("shading_model", u.MaterialShadingModel.MSM_UNLIT); m.set_editor_property("blend_mode", u.BlendMode.BLEND_ADDITIVE); pw = spar(m, "Power", 1); rn = spar(m, "Run", 0); pl = spar(m, "Plain", 0)
def own_(a): t = E(m, u.MaterialExpressionTransformPosition, 0, 0); t.set_editor_property("transform_source_type", u.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_WORLD); t.set_editor_property("transform_type", u.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_INSTANCE); con(a, t); return t
out(hl(m, "float3 d=normalize(W-C); float s=0; float jt=frac(sin(dot(W,float3(12.9898,78.233,37.719)))*43758.5453); for(int i=0;i<26;i++){ float3 p=W+d*(i+jt)*4.5; float h=(50-p.z)/100; if(h>0&&h<1){ float2 q=p.xy/(50*h+.01); float r=dot(q,q); if(r<1){ float t=.45+.55*sin(q.x*9+sin(h*7-T*19)*.9)*sin(q.x*21+q.y*8+1); s+=(1-r)*(1-r)*(.35+.65*lerp(t,.62,Q))*pow(1-h,1.7)/(.05+h*.9); } } } return float3(.94,.97,1)*s*.055*P;", "FLOAT3", W=own_(E(m, u.MaterialExpressionWorldPosition, 0, 0)), C=own_(E(m, u.MaterialExpressionCameraPositionWS, 0, 0)), T=rn, P=pw, Q=pl), P.MP_EMISSIVE_COLOR); done(m)
# ice that goes out with the gas: a flat chip that turns, bright for the moment it throws the Sun at the lens
m = mine("M_Ice", "instanced_static_meshes"); m.set_editor_property("two_sided", True); out(k3(m, (.80, .86, .90)), P.MP_BASE_COLOR); out(k1(m, .18), P.MP_ROUGHNESS); out(k1(m, .6), P.MP_SPECULAR); out(hl(m, "float3 h=normalize(normalize(V)+normalize(S.xyz)); float g=abs(dot(normalize(N),h)); return float3(.95,.98,1)*(pow(g,90)*14+pow(g,12)*.5)*S.w;", "FLOAT3", N=E(m, u.MaterialExpressionVertexNormalWS, 0, 0), V=E(m, u.MaterialExpressionCameraVectorWS, 0, 0), S=shared(m, "EnvSun")), P.MP_EMISSIVE_COLOR); done(m)
for n in ("Bolt", "End", "Snap", "Knife", "Fray"): bring("SM_Line"+n)
bring("SK_Gunnel", True); bring("SM_PilotSeated"); bring("SM_PilotSeatedHead")
EAL.save_directory(DIR); u.log("GUNNEL saved")
