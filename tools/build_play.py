"""Runs inside Unreal: imports the yard, sky, sounds and play materials, then builds /Game/Maps/Play. Run tools/look.sh build first. Safe to run again."""
import unreal as u, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); __here = open(ROOT+"/tools/build_look.py").read().split("ALL = (")[0]; exec(__here)  # shares imp, tex, material, maps
from unreal import MaterialProperty as P
E = MEL.create_material_expression; load = EAL.load_asset; PLAY = ROOT+"/assets/game/play"
def con(a, b, i="", o=""): 
    if not MEL.connect_material_expressions(a, o, b, i): u.log_error(f"PLAY connect {a} {o} -> {i}")
def out(a, p, o=""): 
    if not MEL.connect_material_property(a, o, p): u.log_error(f"PLAY property {p}")
def new(name, inst=True):
    p = f"/Game/Play/{name}"
    if EAL.does_asset_exist(p): EAL.delete_asset(p)
    m = AT.create_asset(name, "/Game/Play", u.Material, u.MaterialFactoryNew()); m.set_editor_property("used_with_instanced_static_meshes", inst); return m
def smp(m, t, uv=None, kind="color"):
    x = E(m, u.MaterialExpressionTextureSample, -900, 0); x.set_editor_property("texture", t); x.set_editor_property("sampler_type", {"color": u.MaterialSamplerType.SAMPLERTYPE_COLOR, "normal": u.MaterialSamplerType.SAMPLERTYPE_NORMAL}.get(kind, u.MaterialSamplerType.SAMPLERTYPE_MASKS))
    if uv: c = E(m, u.MaterialExpressionTextureCoordinate, -1200, 0); c.set_editor_property("u_tiling", uv); c.set_editor_property("v_tiling", uv); con(c, x, "UVs")
    return x
def k3(m, v): c = E(m, u.MaterialExpressionConstant3Vector, -900, 0); c.set_editor_property("constant", u.LinearColor(*v, 1)); return c
def k1(m, v): c = E(m, u.MaterialExpressionConstant, -900, 0); c.set_editor_property("r", v); return c
def hl(m, code, kind, **ins):
    c = E(m, u.MaterialExpressionCustom, -300, 0); c.set_editor_property("code", code); c.set_editor_property("output_type", getattr(u.CustomMaterialOutputType, "CMOT_"+kind)); L = []
    for n in ins: q = u.CustomInput(); q.set_editor_property("input_name", n); L.append(q)
    c.set_editor_property("inputs", L)
    for n, s in ins.items(): con(s[0], c, n, s[1]) if isinstance(s, tuple) else con(s, c, n)
    return c
def par(m, n, v): c = E(m, u.MaterialExpressionVectorParameter, -1300, 0); c.set_editor_property("parameter_name", n); c.set_editor_property("default_value", u.LinearColor(*v)); return c
def spar(m, n, v): c = E(m, u.MaterialExpressionScalarParameter, -1300, 0); c.set_editor_property("parameter_name", n); c.set_editor_property("default_value", v); return c
def coat(m, col, rough, ao, big, mid, wob=.10):  # lacquer over paint: the same world as seen(), broad and faint, brightest at a glancing angle. The two masks buckle the sheet a little so highlights break up panel by panel
    code = "float3 v=normalize(V), n=normalize(N+(float3(P,Q,P*Q*2)-.5)*W); n=normalize(n+v*saturate(-dot(n,v)+.02)); float3 r=reflect(-v,n), s=normalize(S.xyz), e=normalize(B.xyz); float w=max(R*.75,.05); float ca=sqrt(max(1-B.w*B.w,0)); float m=B.w>0?smoothstep(ca-w,ca+w*.35,dot(r,e)):0; float D=1/max(B.w,.001), b=dot(r,e)*D, h=b*b-D*D+1; float3 g=normalize(r*(b-sqrt(max(h,0)))-e*D); float day=saturate(dot(g,s)*1.1+.03); float3 c=lerp(K.rgb,float3(.20,.27,.38),K.w); c+=float3(.10,.22,.50)*pow(1-saturate(dot(g,-r)),3)*K.w; float3 o=c*day*3*m+G.rgb*smoothstep(w,-w,r.z)*(1-m)*(.35+1.5*P*P);  if(G.w>0&&H.w>1&&X.z>8&&r.z<-.01&&length(X-H.xyz)<1000){ float t=X.z/-r.z; float2 hp=X.xy+r.xy*t; float dd=length(hp-H.xy), sf=12+t*R*.45; float2 tl=floor(hp/288); float tk=.45+.9*frac(sin(dot(tl,float2(12.99,78.23)))*43758.5); float lit=1-smoothstep(1480-sf,1480+sf,dd); float rim=exp(-pow((dd-1480)/(26+sf*.6),2)); float own=smoothstep(.55,1.25,length((hp-H.xy)/float2(620,230))); o+=float3(1,.93,.82)*(lit*tk*.75*lerp(.04,1,own)+rim*1.6); } { float az=atan2(r.y,r.x)*1.2732; float la=pow(saturate(cos((frac(az+.5)-.5)*3.1416)),lerp(60,5,saturate(R*1.6))); float up=exp(-pow((r.z-.30)/(.05+R*.35),2)); float rail=exp(-pow((r.z-.03)/(.015+R*.10),2)); o+=float3(1,.90,.74)*G.w*(la*up*1.5+rail*.16); } float gl=saturate(dot(r,s)); o+=float3(1,.95,.88)*(pow(gl,lerp(260,14,saturate(R*1.5)))*1.6+pow(gl,5)*.05); float f=pow(1-saturate(dot(n,v)),5); return o*S.w*lerp(C,.85,f)*A;"
    return hl(m, code, "FLOAT3", N=E(m, u.MaterialExpressionPixelNormalWS, 0, 0), V=E(m, u.MaterialExpressionCameraVectorWS, 0, 0), B=shared(m, "EnvBall"), K=shared(m, "EnvTint"), S=shared(m, "EnvSun"), G=shared(m, "EnvGround"), H=shared(m, "EnvShip"), X=E(m, u.MaterialExpressionWorldPosition, 0, 0), C=col, R=rough, A=ao, P=(big, "R"), Q=(mid, "R"), W=k1(m, wob))
T = lambda n: load("/Game/Textures/"+n)
NOISE_ = "struct F{float h(float3 p){p=frac(p*.3183+.1);p*=17;return frac(p.x*p.y*p.z*(p.x+p.y+p.z));} float n(float3 x){float3 i=floor(x),f=frac(x);f=f*f*(3-2*f);return lerp(lerp(lerp(h(i),h(i+float3(1,0,0)),f.x),lerp(h(i+float3(0,1,0)),h(i+float3(1,1,0)),f.x),f.y),lerp(lerp(h(i+float3(0,0,1)),h(i+float3(1,0,1)),f.x),lerp(h(i+float3(0,1,1)),h(i+float3(1,1,1)),f.x),f.y),f.z);} float e(float3 x){float3 i=floor(x),f=frac(x);float a=9,b=9;for(int X=-1;X<2;X++)for(int Y=-1;Y<2;Y++)for(int Z=-1;Z<2;Z++){float3 g=float3(X,Y,Z);float3 o=float3(h(i+g),h(i+g+37),h(i+g+71));float d=length(g+o-f);if(d<a){b=a;a=d;}else if(d<b)b=d;}return b-a;}}; F q; "
# ---- what bright metal sees: no captured sky is used, so each finish works out the reflected world itself, the sunlit body, the ground and the haze round the sun
ENVP = dict(EnvBall=(.15, -.96, -.24, .422), EnvTint=(.15, .14, .13, 0), EnvSun=(.52, .24, .82, 1), EnvGround=(0, 0, 0, 0), EnvShip=(0, 0, 0, 0), EnvSky=(1, 0, 0, 0))
if not EAL.does_asset_exist("/Game/Play/MPC_Env"):
    c = AT.create_asset("MPC_Env", "/Game/Play", u.MaterialParameterCollection, u.MaterialParameterCollectionFactoryNew()); L = []
    for n, v in ENVP.items(): q = u.CollectionVectorParameter(); q.set_editor_property("parameter_name", n); q.set_editor_property("default_value", u.LinearColor(*v)); L.append(q)
    c.set_editor_property("vector_parameters", L); EAL.save_loaded_asset(c)
MPC = load("/Game/Play/MPC_Env"); have = list(MPC.get_editor_property("vector_parameters"))
for n, v in ENVP.items():
    if n not in [str(q.get_editor_property("parameter_name")) for q in have]: q = u.CollectionVectorParameter(); q.set_editor_property("parameter_name", n); q.set_editor_property("default_value", u.LinearColor(*v)); have.append(q); MPC.set_editor_property("vector_parameters", have); EAL.save_loaded_asset(MPC)
def shared(m, n): c = E(m, u.MaterialExpressionCollectionParameter, -1300, 0); c.set_editor_property("collection", MPC); c.set_editor_property("parameter_name", n); return c
def seen(m, col, rough, ao=None):  # col: what the finish reflects head on
    code = NOISE_+"float3 n=normalize(N), v=normalize(V), r=reflect(-v,n), s=normalize(S.xyz), e=normalize(B.xyz); float w=max(R*.75,.012); float ca=sqrt(max(1-B.w*B.w,0)); float m=B.w>0?smoothstep(ca-w,ca+w*.35,dot(r,e)):0; float D=1/max(B.w,.001), b=dot(r,e)*D, h=b*b-D*D+1; float3 g=normalize(r*(b-sqrt(max(h,0)))-e*D); float day=saturate(dot(g,s)*1.1+.03); float3 gg=g*(1+K.w*6); float sw=q.n(gg*5+q.n(gg*9)*.8)*.6+q.n(gg*19)*.4; float3 c=K.rgb*(.5+sw); c=lerp(c,float3(.46,.48,.51),smoothstep(.56,.72,sw)*K.w); c+=float3(.10,.22,.50)*pow(1-saturate(dot(g,-r)),3)*K.w; float3 o=c*day*3*m; o+=G.rgb*smoothstep(w,-w,r.z)*(1-m)*(.18+2.6*pow(q.n(r*6.5+q.n(r*15)*1.4),2.2));  if(G.w>0&&H.w>1&&X.z>8&&r.z<-.01&&length(X-H.xyz)<1000){ float t=X.z/-r.z; float2 hp=X.xy+r.xy*t; float dd=length(hp-H.xy), sf=12+t*R*.45; float2 tl=floor(hp/288); float tk=.45+.9*frac(sin(dot(tl,float2(12.99,78.23)))*43758.5); float lit=1-smoothstep(1480-sf,1480+sf,dd); float rim=exp(-pow((dd-1480)/(26+sf*.6),2)); float own=smoothstep(.55,1.25,length((hp-H.xy)/float2(620,230))); o+=float3(1,.93,.82)*(lit*tk*.75*lerp(.04,1,own)+rim*1.6); } { float az=atan2(r.y,r.x)*1.2732; float la=pow(saturate(cos((frac(az+.5)-.5)*3.1416)),lerp(60,5,saturate(R*1.6))); float up=exp(-pow((r.z-.30)/(.05+R*.35),2)); float rail=exp(-pow((r.z-.03)/(.015+R*.10),2)); o+=float3(1,.90,.74)*G.w*(la*up*1.5+rail*.16); } float gl=saturate(dot(r,s)); o+=float3(1,.95,.88)*(pow(gl,lerp(90,7,saturate(R*1.6)))*.30+pow(gl,3)*.012); float f=pow(1-saturate(dot(n,v)),5); return o*S.w*lerp(C,1,f)*A;"
    return hl(m, code, "FLOAT3", N=E(m, u.MaterialExpressionPixelNormalWS, 0, 0), V=E(m, u.MaterialExpressionCameraVectorWS, 0, 0), B=shared(m, "EnvBall"), K=shared(m, "EnvTint"), S=shared(m, "EnvSun"), G=shared(m, "EnvGround"), H=shared(m, "EnvShip"), X=E(m, u.MaterialExpressionWorldPosition, 0, 0), C=col, R=rough, A=ao or k1(m, 1))
for n in ("paint", "foil", "regolith"):
    for k in ("color", "rough", "normal"): tex(f"{ROOT}/assets/tex/{n}_{k}.png", k)
for f, k in (("stars", "color"),): tex(f"{PLAY}/{f}.png", k)
s = T("stars"); s.set_editor_property("max_texture_size", 8192); s.set_editor_property("compression_settings", u.TextureCompressionSettings.TC_BC7)
# ---- machine finishes: colour, tone by panel, grime from occlusion and large noise
YARD = {}; F = dict(white=(.70, .68, .64, .30, 0), orange=(.42, .115, .035, .28, 0), grey=(.19, .195, .20, .34, 0), deck=(.052, .053, .055, .66, .08), steel=(.40, .39, .375, .30, .95), bare=(.74, .735, .72, .16, 1), dark=(.03, .03, .032, .30, 0), radiator=(.05, .051, .055, .6, 0), solar=(.012, .016, .035, .16, 0), block=(.17, .155, .14, .85, 0), glass=(.02, .02, .025, .08, 0), yellow=(.62, .36, .03, .30, 0), foil=(.80, .62, .36, .3, 1))
for n, (r, g, b, ro, me) in F.items():
    m = new("Y_"+n); foil = n == "foil"; a = smp(m, T(("foil" if foil else "regolith" if n == "block" else "paint")+"_color"), .5 if n != "block" else .8); big = smp(m, T("basalt_rough"), .06, "mask"); mid = smp(m, T("basalt_rough"), .31, "mask"); v = E(m, u.MaterialExpressionVertexColor, -900, 400); oi = E(m, u.MaterialExpressionPerInstanceRandom, -900, 500)
    code = "float g=saturate((B*1.5+M*.7-1.05)*2.2); float ao=lerp(.35,1,pow(saturate(A),1.4)); float d=saturate(g*.55+(1-A)*.7); float3 c=C*lerp(.80,1.12,T.g)*lerp(1,float3(.42,.38,.33),d*%s); return c*ao;" % (".85" if n not in ("solar", "glass", "foil", "bare") else ".25")
    out(hl(m, code, "FLOAT3", C=k3(m, (r, g, b)), T=(a, "RGB"), B=(big, "R"), M=(mid, "R"), A=(v, "R")), P.MP_BASE_COLOR); out(hl(m, "float g=saturate((B*1.5+M*.7-1.05)*2.2); return saturate(R+g*%s+(M-.5)*%s);" % ((".20", ".10") if n == "bare" else (".10", ".16") if n == "deck" else (".30", ".20")), "FLOAT1", R=k1(m, ro), B=(big, "R"), M=(mid, "R")), P.MP_ROUGHNESS); out(k1(m, me), P.MP_METALLIC); out((v), P.MP_AMBIENT_OCCLUSION, "R")
    if n == "deck":
        wp_ = E(m, u.MaterialExpressionWorldPosition, -1500, 0); tone = "float2 t=floor(W.xy/288); float h=frac(sin(dot(t,float2(12.99,78.23)))*43758.5); float k=lerp(.80,1.10,h)*(h>.965?1.45:1); float st=smoothstep(.42,.75,M*.6+B*.5); k*=lerp(1,.55,st); float y=abs(W.y); k*=1+.35*exp(-pow(y/170,2))*M; float2 sm=abs(frac(W.xy/288)-.5); if(W.x<-7750) k*=1-.6*smoothstep(.4915,.4965,max(sm.x,sm.y)); "
        out(hl(m, tone+"float3 c=C*k*(.86+.28*T.g)*lerp(.45,1,A); float p=(abs(y-240)<9&&W.x>-7600&&frac(W.x/420)<.62)?1:0; float3 pc=float3(.26,.155,.03); if(abs(W.x)<7200&&y<4800){ float edge=min(7200-abs(W.x),4800-y); if(edge>90&&edge<135){ p=1; pc=float3(.22,.13,.025); } float rl=length(W.xy-float2(-7500,-900)); if(abs(rl-2450)<14&&frac(atan2(W.y+900,W.x+7500)*9)<.7) p=1; c*=lerp(.62,1,smoothstep(600,1500,length(W.xy-float2(-5400,0))+B*500)); float2 q=float2(W.y,W.x-2400); float bar=min(abs(q.y),abs(abs(q.y)-1550)); bool three=(abs(q.x)<1090&&bar<190||abs(q.x-900)<190&&abs(q.y)<1740)&&abs(q.x-420)>40; if(three){ p=1; pc=float3(.20,.195,.185); } } p*=smoothstep(.36,.66,M*.75+T.g*.35); return lerp(c,pc,p*.8);", "FLOAT3", W=wp_, C=k3(m, (r, g, b)), T=(a, "RGB"), B=(big, "R"), M=(mid, "R"), A=(v, "R")), P.MP_BASE_COLOR)
        out(hl(m, tone+"float2 L[6]={float2(-7150,-4750),float2(7150,-4750),float2(7150,4750),float2(-7150,4750),float2(0,-4750),float2(7150,0)}; float2 F[6]={float2(.71,.71),float2(-.71,.71),float2(-.71,-.71),float2(.71,-.71),float2(0,1),float2(-1,0)}; float s=0; for(int i=0;i<6;i++){ float2 d=W.xy-L[i]-F[i]*330; float q2=dot(d,d)/(620.*620.); s+=1/pow(1+q2,2.2); } float3 v=normalize(V), n=normalize(N+(float3(M,B,0)-.5)*.05), rr=reflect(-v,n); float sh=0; for(int j=0;j<6;j++){ float3 lp=float3(L[j],940)-W; float tt=max(dot(lp,rr),1); float3 q3=lp-rr*tt; float rad=60+tt*(.05+.16*st); sh+=exp(-dot(q3,q3)/(rad*rad))*step(1,dot(lp,rr))*(900/rad); } float fr=.13+.50*pow(1-saturate(dot(v,n)),5); float3 shp=0; float lo=1; float4 E1=float4(cos(H.w),sin(H.w),0,0); float3 cc[7]={float3(640,0,20),float3(-200,205,5),float3(-200,-205,5),float3(-470,0,0),float3(-640,0,0),float3(110,0,0),float3(0,0,0)}; float3 hh[7]={float3(215,175,150),float3(122,122,122),float3(122,122,122),float3(110,115,115),float3(75,85,85),float3(420,75,75),float3(790,250,250)}; float3 kk[7]={float3(.72,.62,.55),float3(.95,.52,.10),float3(.95,.52,.10),float3(.72,.66,.60),float3(.16,.15,.14),float3(.30,.29,.28),float3(.70,.68,.64)}; float3 ls=normalize(float3(S.x*E1.x+S.y*E1.y,-S.x*E1.y+S.y*E1.x,S.z)); for(int k=0;k<7;k++){ bool hab=k==6; if(!hab&&H.w<1) continue; float3 d0=W-(hab?float3(0,5800,330):H.xyz); float3 lp=hab?d0:float3(d0.x*E1.x+d0.y*E1.y,-d0.x*E1.y+d0.y*E1.x,d0.z); float3 lr=hab?rr:float3(rr.x*E1.x+rr.y*E1.y,-rr.x*E1.y+rr.y*E1.x,rr.z); float3 p=(lp-cc[k])/hh[k], r1=lr/hh[k]; float t=-dot(p,r1)/dot(r1,r1); if(t<=0) continue; float3 q=p+r1*t; float dd=pow(dot(q*q,q*q),.25); float sf=.05+t/min(hh[k].y,hh[k].z)*(.022+.07*st); float co=smoothstep(1+sf,1-sf,dd)*(k==5?.45:1); float dep=sqrt(saturate(1-dd*dd)); float3 nn=normalize((q-r1/length(r1)*dep)/hh[k]*hh[k].y); float lit=saturate(dot(nn,hab?normalize(S.xyz):ls))*.95+.16; float3 kc=kk[k]; if(k==0&&abs(q.y)>.45&&q.z<.35) kc=lerp(float3(.62,.17,.05),float3(.32,.32,.32),step(.0,q.x)*step(q.x,.25)); shp=lerp(shp,kc*lit,co); } return .062*k*float3(1,.90,.74)*s*step(abs(W.z),40)*5.5+float3(1,.90,.74)*sh*step(abs(W.z),40)*.05*(1-.6*st)*A+shp*fr*(1-.45*st)*step(abs(W.z),40)*step(.7,normalize(N).z)*A+X;", "FLOAT3", H=shared(m, "EnvShip"), S=shared(m, "EnvSun"), W=wp_, V=E(m, u.MaterialExpressionCameraVectorWS, 0, 0), N=E(m, u.MaterialExpressionPixelNormalWS, 0, 0), A=(v, "R"), X=coat(m, k3(m, (.05, .05, .052)), k1(m, .3), (v, "R"), big, mid, .05), C=k3(m, (r, g, b)), B=(big, "R"), M=(mid, "R")), P.MP_EMISSIVE_COLOR)
    if n not in ("glass", "radiator", "solar"): out(smp(m, T(("foil" if foil else "regolith" if n == "block" else "paint")+"_normal"), .5 if n != "block" else .8, "normal"), P.MP_NORMAL, "RGB")
    if n in ("white", "orange", "grey", "dark", "yellow", "radiator"): out(coat(m, k3(m, (.24, .24, .24)), k1(m, ro * .65), (v, "R"), big, mid), P.MP_EMISSIVE_COLOR)
    if n in ("steel", "bare", "foil", "glass", "solar"): f0 = dict(steel=(.52, .50, .48), bare=(.80, .795, .78), foil=(.80, .62, .36), glass=(.05, .05, .055), solar=(.16, .17, .22))[n]; out(seen(m, k3(m, f0), k1(m, ro), (hl(m, "return A*A;", "FLOAT1", A=(v, "R")))), P.MP_EMISSIVE_COLOR)
    MEL.recompile_material(m); YARD[n] = m
for n, c in dict(lamp=(9, 7.9, 6.2), hot=(14, 3.2, .45), red=(7, .35, .12)).items():
    m = new("Y_"+n); out(k3(m, (.02, .02, .02)), P.MP_BASE_COLOR); out(k3(m, c), P.MP_EMISSIVE_COLOR); MEL.recompile_material(m); YARD[n] = m
# ---- the ships: their own painted maps, given the same reflections as the yard
PAINT_M = {"wren_cabin": 19.0, "wren_body": 16.0, "heron_cabin": 21.5, "heron_body": 35.0, "auk_cabin": 29.6, "auk_body": 115.1, "tern_cabin": 18.6, "tern_body": 42.6, "pelican_cabin": 17.8, "pelican_body": 87.5}  # metres across each painted atlas, as art/blender/wren_game.py prints them
def turn_(m, a, src, dst): t = E(m, u.MaterialExpressionTransform, 0, 0); t.set_editor_property("transform_source_type", getattr(u.MaterialVectorCoordTransformSource, "TRANSFORMSOURCE_"+src)); t.set_editor_property("transform_type", getattr(u.MaterialVectorCoordTransform, "TRANSFORM_"+dst)); con(a, t); return t
def wren(name, col, ro, me, no=None):
    m = new("W_"+name, False); big = smp(m, T("basalt_rough"), 1.7, "mask"); mid = smp(m, T("basalt_rough"), 5.3, "mask")
    paint = isinstance(col, str) and "tank" not in col
    if isinstance(col, str): c = (smp(m, T(col+"_color")), "RGB"); r = hl(m, "return saturate(lerp(R*.82,R*1.02,M));" if paint else "return lerp(R*.62,R*.9,M);", "FLOAT1", R=(smp(m, T(col+"_rough"), None, "mask"), "R"), M=(mid, "R")); mt = (smp(m, T(col+"_metal"), None, "mask"), "R")
    elif isinstance(col, list): uv = E(m, u.MaterialExpressionTextureCoordinate, 0, 0); uv.set_editor_property("coordinate_index", 1); g_ = lambda k, t: hl(m, "const %s K[8]={%s}; return K[clamp(int(U.x*8),0,7)];" % ("float3" if k else "float", ",".join(t)), "FLOAT3" if k else "FLOAT1", U=uv); c, r, mt = g_(1, ["float3(%g,%g,%g)" % x[0] for x in col]), g_(0, ["%g" % x[1] for x in col]), g_(0, ["%g" % x[2] for x in col]); lp_ = E(m, u.MaterialExpressionLocalPosition, 0, 0); nl_ = turn_(m, E(m, u.MaterialExpressionVertexNormalWS, 0, 0), "WORLD", "LOCAL"); RAD_ = "float on=clamp(int(U.x*8),0,7)==5?1:0; float3 n=normalize(N); float ax=abs(n.x)>.6?1:0; float s=ax>.5?P.y:P.x; float d=(frac(s/11.)-.5)*11.; float tube=step(abs(d),1.9); float seam=step(.488,abs(frac(P.z/58.)-.5)); "; c = hl(m, RAD_+"return C*lerp(1,(tube>.5?2.2:1)*(1-.55*seam),on);", "FLOAT3", C=c, U=uv, P=lp_, N=nl_); r = hl(m, RAD_+"return lerp(R,tube>.5?.30:.60,on);", "FLOAT1", R=r, U=uv, P=lp_, N=nl_); out(turn_(m, turn_(m, hl(m, RAD_+"float3 a=ax>.5?float3(0,1,0):float3(1,0,0); return normalize(n+a*(d/1.9)*.85*tube*on);", "FLOAT3", U=uv, P=lp_, N=nl_), "LOCAL", "WORLD"), "WORLD", "TANGENT"), P.MP_NORMAL)  # row 5 is the radiator: a flat sheet drawn as tube and fin, the tubes running up the panel
    else: c, r, mt = k3(m, col), k1(m, ro), k1(m, me)
    out(c, P.MP_BASE_COLOR) if not isinstance(c, tuple) else out(c[0], P.MP_BASE_COLOR, c[1]); out(r, P.MP_ROUGHNESS); out(mt, P.MP_METALLIC) if not isinstance(mt, tuple) else out(mt[0], P.MP_METALLIC, mt[1])
    if no: out(smp(m, T(no), None, "normal"), P.MP_NORMAL, "RGB")
    if paint: t_ = PAINT_M.get(col, 24); out(hl(m, "float2 n=(A.xy*.55+B.xy*.30)*lerp(.45,1.05,M)*(1-.8*smoothstep(.62,.80,R)); return normalize(float3(n,1));", "FLOAT3", A=(smp(m, T("paint_normal"), t_/.42, "normal"), "RGB"), B=(smp(m, T("paint_normal"), t_/1.55, "normal"), "RGB"), M=(mid, "R"), R=(smp(m, T(col+"_rough"), None, "mask"), "R")), P.MP_NORMAL)  # sprayed paint: the fine ripple of the coat, a tile every 42 cm, and the slower one of the sheet under it
    f0 = hl(m, "return saturate(C*1.25+.04);", "FLOAT3", C=c); a = coat(m, k3(m, (.075,)*3 if paint else (.34,)*3), hl(m, "return R*1.15;" if paint else "return R*.6;", "FLOAT1", R=r), hl(m, "return M>.98?0:lerp(.75,.06,smoothstep(.30,.70,R));" if paint else "return M>.98?0:.95;", "FLOAT1", R=r, M=mt), big, mid, .06 if paint else .20); b = seen(m, f0, r, hl(m, "return M<.02?0:.9;", "FLOAT1", M=mt)); [q.set_editor_property("code", "[branch] if(A<=.001) return float3(0,0,0); "+q.get_editor_property("code")) for q in (a, b)]; gl = (smp(m, T(col+"_glow")), "RGB") if isinstance(col, str) and os.path.exists(f"{SRC}/{col}_glow.png") else k3(m, (0, 0, 0)); out(hl(m, "return lerp(A,B,saturate(M))+G*1.5;", "FLOAT3", A=a, B=b, M=mt, G=gl), P.MP_EMISSIVE_COLOR); MEL.recompile_material(m); return m
__o = u.FbxImportUI(); __o.import_materials = __o.import_textures = __o.import_animations = False; __o.import_mesh = True; __o.import_as_skeletal = False; __d = __o.static_mesh_import_data; __d.combine_meshes = True; __d.generate_lightmap_u_vs = False; __d.auto_generate_collision = False; __d.normal_import_method = u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
for f in sorted(os.listdir(SRC)):  # the Wren comes in with build_look.py; the Heron and the Auk here
    if f.startswith(("wren_", "heron_", "auk_", "tern_", "pelican_")) and f.endswith(".png"): tex(f"{SRC}/{f}", f[:-4].split("_")[-1].replace("glow", "color"))
    if f.startswith(("SM_Wren_", "SM_Heron_", "SM_Auk_", "SM_Tern_", "SM_Pelican_")) and f.endswith(".fbx"): imp(f"{SRC}/{f}", "/Game/Meshes", __o)
SHIP = {f"M_{s}_{n}": wren(n if s == "wren" else f"{s}_{n}", f"{s}_{n}", 0, 0, f"{s}_{n}_normal" if n[:4] == "tank" or os.path.exists(f"{SRC}/{s}_{n}_normal.png") else None) for s in ("wren", "heron", "auk", "tern", "pelican") if os.path.exists(f"{SRC}/{s}_parts.json") or s == "wren" for n in ("cabin", "body", "tank0", "tank1")}
SHIP.update({"M_"+n: wren(n, c, r, me) for n, c, r, me in (("aluminium", (.62, .615, .60), .26, .85), ("steel", (.42, .41, .39), .28, .9), ("black_anodised", (.025, .025, .027), .30, 0), ("cable_sleeve", (.035, .034, .032), .55, 0), ("nozzle_niobium", (.20, .19, .18), .58, 0), ("radiator", (.045, .046, .05), .5, 0), ("lens", (.01, .012, .02), .05, 0))})
PLAIN = [((.62, .615, .60), .26, .85), ((.42, .41, .39), .28, .9), ((.025, .025, .027), .30, 0), ((.035, .034, .032), .55, 0), ((.20, .19, .18), .58, 0), ((.045, .046, .05), .5, 0), ((.01, .012, .02), .05, 0), ((.42, .41, .39), .28, .9)]  # every bare finish in one material, picked by the second UV: the order of ROWS in art/blender/wren_game.py
SHIP["M_plain"] = SHIP["M_plain_small"] = wren("plain", PLAIN, 0, 0)
# ---- canopies (glass): two bowed laminated panes a boat, premultiplied, so what they mirror is laid over the cab at full strength and the glass only dims what is behind it. tools/build_cabs.py runs this block alone
PANE_HLSL = r"""
struct E_ { float3 X, s, e; float4 B, K, G, H, Rk; float sky, sunw;
 float h(float3 p){p=frac(p*.3183+.1);p*=17;return frac(p.x*p.y*p.z*(p.x+p.y+p.z));}
 float n(float3 x){float3 i=floor(x),f=frac(x);f=f*f*(3-2*f);return lerp(lerp(lerp(h(i),h(i+float3(1,0,0)),f.x),lerp(h(i+float3(0,1,0)),h(i+float3(1,1,0)),f.x),f.y),lerp(lerp(h(i+float3(0,0,1)),h(i+float3(1,0,1)),f.x),lerp(h(i+float3(0,1,1)),h(i+float3(1,1,1)),f.x),f.y),f.z);}
 float3 stars(float3 r, float fp) { float3 c=r*190; float3 id=floor(c); float q=h(id); if (q<=.996) return 0; float sz=max(.07,fp*190); float d=length(frac(c)-.5); return float3(.95,.97,1)*(q-.996)*250*.35*exp(-d*d/(sz*sz))*(.005/(sz*sz))*lerp(.25,1,sky); }
 float3 glint(float3 r, float fp) { float ang=sqrt(max(2-2*dot(r,s),0)); float sw=max(.0055,fp*.8); return float3(1,.95,.88)*sunw*(exp(-ang*ang/(sw*sw))*75*pow(.0055/sw,1.3)+exp(-ang/.045)*.07); }
 /* one face of the six in the captured atlas (three across, two down): the same axes as Glass.cpp points its lens along */
 float4 face(Texture2D t, SamplerState sm, float3 d) { float3 a=abs(d); float f; float2 q;
  if (a.x>=a.y && a.x>=a.z) { f=d.x>0?0:1; q=float2(d.x>0?d.y:-d.y, -d.z)/a.x; } else if (a.y>=a.z) { f=d.y>0?2:3; q=float2(d.y>0?-d.x:d.x, -d.z)/a.y; } else { f=d.z>0?4:5; q=float2(d.y, d.z>0?d.x:-d.x)/a.z; }
  float2 uv=.5+.5*q, at=float2(f-3*floor(f/3+.01), floor(f/3+.01)); float4 o=0; for (int i=0;i<4;i++) { float2 j=float2(i&1, i>>1)-.5; o+=t.SampleLevel(sm, (clamp(uv+j*.0055,.004,.996)+at)/float2(3,2), 0); } return o*.25; }  /* four taps: the lens takes no smoothing of its own */
 /* the ray against the box the pad stands in, so that near things stand where they are */
 float3 boxed(float3 r, float3 c, float4 half_) { if (half_.x<=0) return r; float3 lo=float3(c.xy-half_.xy, half_.w), hi=c+half_.xyz; float3 rr=abs(r)<1e-4?1e-4:r; float3 tt=((rr>0?hi:lo)-X)/rr; float t=max(min(tt.x,min(tt.y,tt.z)),0); return X+r*t-c; }
 float3 see(float3 r, float full, float fp) {
  float3 o=0;
  if (full>0) o+=stars(r,fp);
  if (G.w<=0 && max(G.r,G.g)>0) o=lerp(o, G.rgb*(.5+1.4*(full>0?pow(n(r*7+n(r*16)),2):.3)), smoothstep(fp+.02,-fp-.02,r.z));
  if (B.w>0) { float ca=sqrt(max(1-B.w*B.w,0)); float w=max(fp*B.w,.0012); float m=smoothstep(ca-w,ca+w,dot(r,e));
   if (m>0) { float D=1/B.w, b=dot(r,e)*D, hh=b*b-D*D+1; float3 g=normalize(r*(b-sqrt(max(hh,0)))-e*D); float day=smoothstep(-.04,.30,dot(g,s))*(.35+.65*saturate(dot(g,s))); float3 c;
    if (K.w<.5) { float sw=full>0? n(g*6+n(g*11)*.8)*.55+n(g*23)*.3+n(g*71)*.15 : .5; float cr=full>0? smoothstep(.70,.86,n(g*17+3)) : 0; c=float3(.155,.148,.138)*(.45+1.1*sw)+cr*.12; c*=day*3.4; }
    else { float sw=full>0? n(g*14+n(g*23)*1.6)*.65+n(g*43)*.35 : .5; c=lerp(float3(.02,.06,.15),float3(.55,.57,.60),smoothstep(.52,.75,sw)); c*=day*2.6; c+=float3(.10,.22,.50)*pow(1-saturate(dot(g,-r)),3)*1.6*saturate(dot(g,s)+.25); }
    o=lerp(o,c,m); } }
  if (G.w>0 && dot(X.xy,X.xy)<1.4e8 && X.z<4000) {  /* the yard: stacked containers and modules round the horizon, the lamp bars, and the lit deck below. The faint inner image has the deck and the lamps only */
   float az=atan2(r.y,r.x)*7.0; float id=floor(az), a=frac(az); float q=h(float3(id,3,7)), q2=h(float3(id,11,1));
   float mast=step(.86,q); float top=mast>0? .35+1.7*(q-.86) : .02+.26*q*q; float el=r.z/max(length(r.xy),.2); float we=fp*7+.01;
   float cov=smoothstep(top+fp,top-fp,el)*smoothstep(-.06,-.02,el)*(mast>0? smoothstep(.34-we,.34,a)*smoothstep(.66+we,.66,a) : smoothstep(.03,.03+we,a)*smoothstep(.97,.97-we,a)*step(.22,q2));
   if (full>0 && cov>0) { float ang=(id+.5)/7.0; float3 fn=-float3(cos(ang),sin(ang),0); float3 kc=mast>0?float3(.44,.43,.40):q2>.72?float3(.46,.44,.40):q2>.50?float3(.34,.115,.035):float3(.12,.125,.13); float lit=saturate(dot(fn,normalize(float3(s.xy,0))))*2.2*saturate(1.2-s.z*.5)+.45;
    float soft=smoothstep(.02,.004,fp); float rib=1-.3*soft*step(.5,frac(a*11)); float tier=1-.6*smoothstep(.10+fp*22,.10,frac(el*22+q2)); if (mast>0) { float legs=1-smoothstep(.035,.035+we,abs(abs(a-.5)-.13)); float wr=fp*19+.04; float rung=smoothstep(.10+wr,.10-wr,abs(frac(el*19)-.5)); cov*=max(legs,rung*step(abs(a-.5),.13)*.8); rib=1; tier=1; }
    o=lerp(o,kc*lit*rib*tier,cov); o+=float3(1,.90,.74)*mast*3*exp(-pow((a-.5)/(.05+we),2))*exp(-pow((el-top)/(.012+fp),2)); } float la=pow(saturate(cos((frac(atan2(r.y,r.x)*1.2732+.5)-.5)*3.1416)),60); o+=float3(1,.90,.74)*G.w*la*exp(-pow((r.z-.33)/(.022+fp),2))*3.5;
   if (r.z<-.004) { float t=(X.z-4)/-r.z; float2 hp=X.xy+r.xy*t; float cv=smoothstep(-.004,-.03,r.z)*smoothstep(9000,7800,abs(hp.x))*smoothstep(6600,5400,abs(hp.y)); float3 c=float3(.20,.19,.172)*(.8+.4*h(float3(floor(hp/288),5)))*(full>0?.85+.3*n(float3(hp/240,2)):1); c*=1-.4*smoothstep(.55,.80,n(float3(hp/900,4))); if (full>0) { float2 sm=abs(frac(hp/288)-.5)*288; float sf=6+t*fp; c*=1-.6*smoothstep(3+sf,0,144-max(sm.x,sm.y)); c=lerp(c,float3(.55,.33,.03),smoothstep(9+sf,9-sf,abs(frac(hp.y/1700)-.5)*1700)*.8); }
    if (H.w>1 && t>0 && length(X-H.xyz)<3500) { float dd=length(hp-H.xy), sf=8+t*fp*2;
     float2 lp=hp-H.xy; float cs=cos(H.w), sn=sin(H.w); lp=float2(lp.x*cs+lp.y*sn,-lp.x*sn+lp.y*cs); float own=smoothstep(.7,1.15,length(lp/float2(980,360)));
     c*=1+.5*(1-smoothstep(1480-sf,1480+sf,dd)); c=lerp(c,float3(.75,.45,.04),exp(-pow((dd-1180)/(14+sf),2))*.8); c+=float3(1,.93,.82)*exp(-pow((dd-1480)/(24+sf),2))*1.1; c*=lerp(.15,1,own); }
    o=lerp(o,c,cv); } }
  float clear_=1;
  if (Rk.w>0) {  /* the rock she is working on, a lumpy sunlit mass */
   float3 oc=X-Rk.xyz; float b=dot(oc,r); float3 q=oc-r*b; float R=Rk.w*(.80+.34*n(q/Rk.w*2.6+r*1.3)+(full>0?.07*n(q/Rk.w*9):.035)); float hh=R*R-dot(q,q); float edge=fp*length(oc)*R+1;
   if (b<0 && dot(oc,oc)>Rk.w*Rk.w*.7) { float cov=smoothstep(-edge,edge,hh); if (cov>0) { float3 p=oc+r*(-b-sqrt(max(hh,0))); float3 nn=normalize(p), z=p/Rk.w; float al=.12;
      if (full>0) { float3 bump=float3(n(z*7),n(z*7+19),n(z*7+41))-.5; float3 fine=float3(n(z*23),n(z*23+5),n(z*23+9))-.5; nn=normalize(nn+bump*1.5+fine*.9); al=.05+.15*n(z*13)*n(z*4+2)*2; }
      float3 c=al*float3(1,.95,.88)*(saturate(dot(nn,s))*3.2+.05); o=lerp(o,c,cov); clear_=1-cov; } } }
  o+=clear_*glint(r,fp);
  return o; }
};
"""
def atlas(n):  # the six captured faces live here: Glass.cpp draws into it, every pane reads it
    p = "/Game/Play/RT_Glass"+n
    if EAL.does_asset_exist(p): return load(p)
    t = AT.create_asset("RT_Glass"+n, "/Game/Play", u.TextureRenderTarget2D, u.TextureRenderTargetFactoryNew()); t.set_editor_property("render_target_format", u.TextureRenderTargetFormat.RTF_RGBA16F); t.set_editor_property("size_x", 768); t.set_editor_property("size_y", 512)
    t.set_editor_property("address_x", u.TextureAddress.TA_CLAMP); t.set_editor_property("address_y", u.TextureAddress.TA_CLAMP); t.set_editor_property("clear_color", u.LinearColor(0, 0, 0, 1)); EAL.save_loaded_asset(t); return t
def pane(name, path, tint, f_out, f_in, pass_, film=None):  # tint: colour of what the outer coat mirrors. f: what each pane sends back head on. pass_: what the coating lets through
    m = AT.create_asset(name, path, u.Material, u.MaterialFactoryNew()) if not EAL.does_asset_exist(f"{path}/{name}") else load(f"{path}/{name}")
    MEL.delete_all_material_expressions(m); m.set_editor_property("blend_mode", u.BlendMode.BLEND_ALPHA_COMPOSITE); m.set_editor_property("shading_model", u.MaterialShadingModel.MSM_UNLIT); m.set_editor_property("two_sided", False)
    try: m.set_editor_property("output_translucent_velocity", False)  # the cab right behind writes the same motion
    except Exception: pass
    cpd = E(m, u.MaterialExpressionVectorParameter, -1300, 0); cpd.set_editor_property("parameter_name", "Rock"); cpd.set_editor_property("default_value", u.LinearColor(0, 0, 0, 0)); cpd.set_editor_property("use_custom_primitive_data", True); cpd.set_editor_property("primitive_data_index", 0)
    def world(v):  # a direction in the cab's own axes, as it points now
        t = E(m, u.MaterialExpressionTransform, 0, 0); t.set_editor_property("transform_source_type", u.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_LOCAL); t.set_editor_property("transform_type", u.MaterialVectorCoordTransform.TRANSFORM_WORLD); con(k3(m, v), t); return t
    up, nose = world((0, 0, 1)), world((-1, 0, 0))
    def cpd4(n, at):  # four numbers Glass.cpp puts on the cabin: none set, and the pane falls back on the analytic sky
        v = E(m, u.MaterialExpressionVectorParameter, -1300, 0); v.set_editor_property("parameter_name", n); v.set_editor_property("default_value", u.LinearColor(0, 0, 0, 0)); v.set_editor_property("use_custom_primitive_data", True); v.set_editor_property("primitive_data_index", at); return (v, "RGBA")
    def tob(n):
        x = E(m, u.MaterialExpressionTextureObject, -1300, 0); x.set_editor_property("texture", atlas(n)); x.set_editor_property("sampler_type", u.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR); return x
    body = PANE_HLSL + """
E_ q; q.X=X; q.s=normalize(S.xyz); q.e=normalize(B.xyz); q.B=B; q.K=K; q.G=G; q.H=H; q.Rk=Rk; q.sky=Y.x; q.sunw=S.w;
float3 v=normalize(V), n=normalize(N);
float3 dx=ddx(X), dy=ddy(X); float2 ux=ddx(U), uy=ddy(U); float det=ux.x*uy.y-uy.x*ux.y; det=abs(det)<1e-12?1e-12:det; float3 Pu=(dx*uy.y-dy*ux.y)/det, Pv=(dy*ux.x-dx*uy.x)/det; float Lu=clamp(length(Pu),10,600), Lv=clamp(length(Pv),10,600); float3 Tu=Pu/max(length(Pu),1e-3), Tv=Pv/max(length(Pv),1e-3);
float Su=Sz.x>2?Sz.x:Lu, Sv=Sz.x>2?Sz.y:Lv;  /* centimetres across and up the pane: tools/build_cabs.py writes them into the second UV */
float3 n1=normalize(n+Tu*(.003*sin(U.y*7.3+U.x*3.1))+Tv*(.003*sin(U.x*8.9-U.y*2.2))); float3 n2=normalize(n1+Tu*(.009+.016*(U.y-.5))+Tv*(.006+.014*(U.x-.5)));
float3 r1=reflect(-v,n1), r2=reflect(-v,n2); float fp=max(length(fwidth(reflect(-v,n))),.0006);
/* the screens rake back, and a true mirror would show them nothing but black sky: for the surroundings alone each is read as though it stood far more upright, so it holds the yard, the deck edge and Ceres. Fixed to the pane, so nothing swims; Sun and stars stay true */
float mx=Mx.x; float3 belly=Tu*(U.x-.5)*.55+Tv*(U.y-.5)*.45;  /* and as though blown out like a visor, so one pane holds a wide sweep: deck below, gear and sky above */
float3 l1=reflect(-v,normalize(float3(n1.xy, (n1.z>0?n1.z*.10:n1.z)-.05-.17*saturate(n1.z*2))+belly)), l2=reflect(-v,normalize(float3(n2.xy, (n2.z>0?n2.z*.10:n2.z)-.05-.17*saturate(n2.z*2))+belly));
/* on the pad her nose hangs out over the edge into empty sky: a screen that faces forward is shown the yard behind her instead, which is what there is to see. Each captured picture by its own box, and the analytic sky never folded */
float ff=saturate((dot(n1,NoseW)-.25)*5); float3 f1=l1-2*ff*max(dot(l1,NoseW),0)*NoseW, f2=l2-2*ff*max(dot(l2,NoseW),0)*NoseW;
float3 a1r=HA.x>0?f1:l1, a2r=HA.x>0?f2:l2, b1r=HB.x>0?f1:l1, b2r=HB.x>0?f2:l2;
float c=saturate(abs(dot(n1,v))); float sch=pow(1-c,5), sch4=pow(1-c,4); float F1=F.x+(1-F.x)*sch4, F2=F.y+(1-F.y)*sch;  /* a sun coating: a quarter mirrored head on, nearly all at a glance */
float gain=lerp(1.1,.75,pow(1-c,2))*((mx<.5?HA.x:HB.x)>0?1:2.6);  /* rock is nearly black: away from the lit yard the coating is helped, or the pane reads as a hole */ float wa=CA.w*smoothstep(3000,1500,length(X-CA.xyz)), wb=CB.w*smoothstep(3000,1500,length(X-CB.xyz));
float d=min(min(U.x,1-U.x)*Su,min(U.y,1-U.y)*Sv); float fd=max(fwidth(d),.05);
float3 o=0; if (d>3.3+fd) {  /* none under the seal */
 bool needA=mx<.999, needB=mx>.001; bool sums=(needA && wa<.999) || (needB && wb<.999);
 float3 m1=0, m2=0;
 if (sums) { m1=q.see(l1,1,fp); m2=q.see(l2,0,fp); }
 float3 over=q.stars(r1,fp)+q.glint(r1,fp), over2=q.glint(r2,fp);
 float3 a1=m1, a2=m2, b1=m1, b2=m2;
 if (needA && wa>.001) { float4 s1=q.face(TA,TASampler,q.boxed(a1r,CA.xyz,HA)), s2=q.face(TA,TASampler,q.boxed(a2r,CA.xyz,HA)); a1=lerp(m1, s1.rgb*gain+saturate(s1.a)*over, wa); a2=lerp(m2, s2.rgb*gain+saturate(s2.a)*over2, wa); }
 if (needB && wb>.001) { float4 s1=q.face(TB,TBSampler,q.boxed(b1r,CB.xyz,HB)), s2=q.face(TB,TBSampler,q.boxed(b2r,CB.xyz,HB)); b1=lerp(m1, s1.rgb*gain+saturate(s1.a)*over, wb); b2=lerp(m2, s2.rgb*gain+saturate(s2.a)*over2, wb); }
 float3 coat=lerp(lerp(float3(.90,.97,1.09), float3(1.16,.93,.62), smoothstep(.12,.65,1-c))*Tint, 1, sch4);  /* silver head on, turning to gold aslant */
 o=(lerp(a1,b1,mx)*F1 + lerp(a2,b2,mx)*F2*(1-F1)*(1-F1))*coat; }
/* where the pane is: centimetres right of and above its middle */
float3 upw=UpW-n*dot(UpW,n); if (length(upw)<.25) upw=NoseW-n*dot(NoseW,n); upw=normalize(upw); float3 rt=cross(upw,n);
/* p comes from the pane's UV and its size alone: anything taken from screen derivatives steps from one triangle to the next */
float2 a_=(U-.5)*float2(Su,Sv); bool vup=abs(dot(Tv,upw))>=abs(dot(Tu,upw));
float2 p=vup? float2(a_.x*(dot(Tu,rt)<0?-1:1), a_.y*(dot(Tv,upw)<0?-1:1)) : float2(a_.y*(dot(Tv,rt)<0?-1:1), a_.x*(dot(Tu,upw)<0?-1:1));
float tall=vup?Sv:Su, wide=vup?Su:Sv;
float seal=1-smoothstep(3.2-fd,3.2+fd,d);
float2 pv=p-float2(0,-tall*.56); float rr=length(pv), an=atan2(pv.x,pv.y); float R1=min(tall*.94,wide*.66), R0=R1*.22; float fr=max(fwidth(rr),.05);
float has=step(.25,dot(n,NoseW))*step(30,tall); float wiped=has*smoothstep(R0-3,R0+3,rr)*smoothstep(R1+9,R1-4,rr)*smoothstep(1.22,.96,abs(an));
float nz=q.n(float3(p/17,Su*.1))*.6+q.n(float3(p/4.5,2))*.4; float nz2=q.n(float3(p/1.6,7));
float dust=(smoothstep(.42,.82,nz)*.55+.12)*(1+1.8*exp(-d/7))*(.7+.6*nz2); dust=lerp(dust,dust*.4+.05,wiped); dust+=has*exp(-pow((rr-R1-2.5)/2.2,2))*smoothstep(1.14,1.02,abs(an))*(.5+nz)*.5;
float day=saturate(dot(n,q.s)); float g=saturate(dot(r1,q.s));
o+=float3(.62,.56,.47)*dust*S.w*day*(.008+.14*pow(g,16));
/* pits and wiper scores: dark until the Sun is nearly in the mirror */
if (day>0 && g>.85) { float2 cl=p/2.6; float2 id=floor(cl); float h1=q.h(float3(id,13)), h2=q.h(float3(id,29)); if (h1>.95) { float2 dp=(frac(cl)-.2-.6*float2(h2,frac(h2*31)))*2.6; float fpix=max(length(fwidth(p)),.02); float rad=max(.09,fpix*.6); o+=float3(1,.96,.90)*S.w*exp(-dot(dp,dp)/(rad*rad))*min(1,.015/(rad*rad))*pow(g,90)*6; }
 float ring=rr*.23+2.2*q.n(float3(an*2,rr*.03,4)); float w_=max(fwidth(ring),.01); float line_=(1-smoothstep(w_*.5,w_*1.4,abs(frac(ring)-.5)))*step(.7,q.h(float3(floor(ring),2,9)))*smoothstep(.55,.75,q.n(float3(an*5,floor(ring),3)))*saturate(.06/w_); o+=float3(1,.96,.90)*S.w*line_*wiped*pow(g,60)*.25; }
/* a streak of Sun along the fine scratches, where the pane leans toward it */
if (day>0) { float3 hv=normalize(v+q.s); float3 off_=hv-n1*dot(hv,n1); float k=dot(off_,Tu)/.05; o+=float3(1,.90,.70)*S.w*day*pow(saturate(dot(hv,n1)),10)*exp(-k*k)*(.35+.9*q.n(float3(p.y*1.3,p.x*.04,3)))*.075; }
/* the seal: black rubber with a lit shoulder */
float3 rub=float3(.022,.021,.020)*(day*2.6+.22)+float3(.05,.05,.052)*F1*day*exp(-pow((d-2.4)/.7,2));
o=lerp(o,rub,seal);
float a=1-(1-F1)*(1-F2)*Pass; a=saturate(a+dust*.05*(.3+day)); a=lerp(a,1,seal);
return float4(o,a);"""
    sz = E(m, u.MaterialExpressionTextureCoordinate, 0, 0); sz.set_editor_property("coordinate_index", 1)
    c = hl(m, body, "FLOAT4", Sz=sz, CA=cpd4("CapA", 4), HA=cpd4("BoxA", 8), CB=cpd4("CapB", 12), HB=cpd4("BoxB", 16), Mx=cpd4("CapMix", 20), TA=tob("A"), TB=tob("B"), N=E(m, u.MaterialExpressionPixelNormalWS, 0, 0), V=E(m, u.MaterialExpressionCameraVectorWS, 0, 0), X=E(m, u.MaterialExpressionWorldPosition, 0, 0), U=E(m, u.MaterialExpressionTextureCoordinate, 0, 0), B=shared(m, "EnvBall"), K=shared(m, "EnvTint"), S=shared(m, "EnvSun"), G=shared(m, "EnvGround"), H=shared(m, "EnvShip"), Y=shared(m, "EnvSky"), Rk=(cpd, "RGBA"), UpW=up, NoseW=nose, Tint=k3(m, tint), F=k3(m, (f_out, f_in, 0)), Pass=k1(m, pass_))
    def mask(r, a): q = E(m, u.MaterialExpressionComponentMask, 0, 0); [q.set_editor_property(k, v) for k, v in (("r", r), ("g", r), ("b", r), ("a", a))]; con(c, q); return q
    out(mask(True, False), P.MP_EMISSIVE_COLOR); out(mask(False, True), P.MP_OPACITY); MEL.recompile_material(m); EAL.save_loaded_asset(m); return m
SHIP["M_window"] = pane("W_window", "/Game/Play", (1.0, 1.0, 1.0), .27, .08, .82)
# ---- end canopies
u.load_module("StaticMeshEditor"); SME = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
def boat_lods(a):  # lighter copies by how much of the picture's height a part fills, and no shadow from fittings under 15 cm
    if a.get_num_triangles(0) > 1500:
        o = u.StaticMeshReductionOptions(); o.set_editor_property("auto_compute_lod_screen_size", False); L = []
        for sc_, kept in ((1, 1), (.32, .5), (.14, .2), (.05, .05)): q = u.StaticMeshReductionSettings(); q.set_editor_property("percent_triangles", kept); q.set_editor_property("screen_size", sc_); L.append(q)
        o.set_editor_property("reduction_settings", L); SME.set_lods(a, o)
    small = [i for i, q in enumerate(a.static_materials) if str(q.material_slot_name).split(".")[0] == "plain_small"]
    for l in range(a.get_num_lods() if small else 0):
        for k in range(a.get_num_sections(l)):
            if SME.get_lod_material_slot(a, l, k) in small: SME.enable_section_cast_shadow(a, False, l, k)
    u.log(f"PLAY boat {a.get_name()} {[a.get_num_triangles(i) for i in range(a.get_num_lods())]} triangles, no shadow from slots {small}")
for path in EAL.list_assets("/Game/Meshes", False):
    if not any(s in path for s in ("SM_Wren_", "SM_Heron_", "SM_Auk_", "SM_Tern_", "SM_Pelican_")): continue
    a = load(path.split(".")[0]); hits = 0
    for i, q in enumerate(a.static_materials):
        k = str(q.material_slot_name).split(".")[0]; k = k if k in SHIP else "M_"+k if "M_"+k in SHIP else "M_"+a.get_name()[3:].lower() if "M_"+a.get_name()[3:].lower() in SHIP and k not in ("window", "lamp") else ""  # by slot name: the last build's material is gone by now
        if k in SHIP: a.set_material(i, SHIP[k]); hits += 1
        elif (w := "/Game/Materials/M_"+str(q.material_slot_name).split(".")[0]) and EAL.does_asset_exist(w): a.set_material(i, load(w)); hits += 1  # cables and lamp faces
    u.log(f"PLAY ship {path.split('.')[-1]} {hits} of {len(a.static_materials)}: {[str(q.material_slot_name)+(chr(42) if q.material_interface else chr(33)) for q in a.static_materials]}")
    try: boat_lods(a)
    except Exception as e: u.log_error(f"PLAY boat levels {a.get_name()} {e}")
# ---- the crack, the heat, and the two scanned rocks that fill the belt and the yard
NOISE = "struct F{float h(float3 p){p=frac(p*.3183+.1);p*=17;return frac(p.x*p.y*p.z*(p.x+p.y+p.z));} float n(float3 x){float3 i=floor(x),f=frac(x);f=f*f*(3-2*f);return lerp(lerp(lerp(h(i),h(i+float3(1,0,0)),f.x),lerp(h(i+float3(0,1,0)),h(i+float3(1,1,0)),f.x),f.y),lerp(lerp(h(i+float3(0,0,1)),h(i+float3(1,0,1)),f.x),lerp(h(i+float3(0,1,1)),h(i+float3(1,1,1)),f.x),f.y),f.z);} float e(float3 x){float3 i=floor(x),f=frac(x);float a=9,b=9;for(int X=-1;X<2;X++)for(int Y=-1;Y<2;Y++)for(int Z=-1;Z<2;Z++){float3 g=float3(X,Y,Z);float3 o=float3(h(i+g),h(i+g+37),h(i+g+71));float d=length(g+o-f);if(d<a){b=a;a=d;}else if(d<b)b=d;}return b-a;}}; F q; "
WARP = "struct W_{float3 s(float3 q){return float3(sin(q.y*1.9+1.3*sin(q.z*1.3+.7)),sin(q.z*2.1+1.2*sin(q.x*1.7+2.1)),sin(q.x*1.8+1.4*sin(q.y*1.5+4)));} float3 d(float3 p,float R){float3 q=p/R; return R*(s(q*1.7)*.050+s(q.zxy*4.6+3)*.022+s(q*12.5+1)*.008);}}; W_ w; "  # the same field as Stone.cpp, so the crack you see is the edge that breaks
GAUGE = "float4 Fa[11]={F0,F1,F2,F3,F4,F5,F6,F7,F8,F9,F10}; float3 p=Q-w.d(Q,Mi.w); p=Q-w.d(p,Mi.w); float3 v=p-Mi.xyz; float g=0, fw=1; float3 fn=float3(0,0,1); for(int i=0;i<11;i++) if(Fa[i].w>0){ float t=dot(v,Fa[i].xyz)/Fa[i].w; if(t>g){ g=t; fn=Fa[i].xyz; fw=Fa[i].w; } } "
def local(m):
    wp = E(m, u.MaterialExpressionWorldPosition, -1500, 0); wp.set_editor_property("world_position_shader_offset", u.WorldPositionIncludedOffsets.WPT_EXCLUDE_ALL_SHADER_OFFSETS); lp = E(m, u.MaterialExpressionTransformPosition, -1300, 0); lp.set_editor_property("transform_source_type", u.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_WORLD); lp.set_editor_property("transform_type", u.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_LOCAL); con(wp, lp); return lp, wp
def turn(m, a, src, dst, o=""): t = E(m, u.MaterialExpressionTransform, 0, 0); t.set_editor_property("transform_source_type", getattr(u.MaterialVectorCoordTransformSource, "TRANSFORMSOURCE_"+src)); t.set_editor_property("transform_type", getattr(u.MaterialVectorCoordTransform, "TRANSFORM_"+dst)); con(a, t, "", o); return t
# How a crack looks. The gap has walls: the line of sight is followed down into it until it meets one, so near walls show stone in the Sun, far ones lie in shadow, and only the very bottom glows.
# in: Q place, Nl ground, Vl towards the eye, Su towards the Sun, all in the rock's own axes. out: x gap, y glow, z pale chipped lip. Wa: which way the wall you see faces, and how much light reaches it
HEAT = """Wa=float4(0,0,1,0); if(He<.002&&St<.004) return float3(0,0,0);
float R=max(Mi.w,max(H.w*.7,1e-4)); float3 z=Q/R; float n1=q.n(z*9), n2=q.n(z*27+5); float D=length(Q-H.xyz)/max(H.w,1e-4)*(.72+.42*n1+.20*n2); float c=0, lip=0, deep=0, core=0;
if(St>.004&&Mi.w>0){ """+GAUGE+"""
 float3 nn=normalize(Nl), vv=normalize(Vl), ss=normalize(Su), o=normalize(O.xyz+1e-5); float3 a=normalize(cross(o,abs(o.z)<.9?float3(0,0,1):float3(1,0,0))), b=cross(o,a); float2 r=float2(dot(v,a),dot(v,b)); float an=atan2(r.y,r.x);
 float th=.05+.62*smoothstep(.2,.8,q.n(float3(cos(an)*2.1,sin(an)*2.1,O.w))); float grow=saturate((St*1.05-th)*4); float n3=q.n(z*84+2), rag=(n2-.5)*.016+(n3-.5)*.007, pinch=smoothstep(.16,.42,q.n(z*5.2+11)+.35*St);
 float3 u1=fn-nn*dot(fn,nn); float l1=max(length(u1),.25); u1=normalize(u1+1e-5); float x1=(g-1)*fw/Mi.w/l1+rag, w1=grow*pinch*(.003+.030*St)*(.22+1.25*n1*n1+.35*n2);
 float3 u2=Pa.xyz-nn*dot(Pa.xyz,nn); u2=normalize(u2+1e-5); float x2=(dot(v,Pa.xyz)-Pa.w)/Mi.w+rag, w2=.62*(.002+.028*St)*(.25+1.2*n1*n1+.4*n2)*pinch*step(g,1)*smoothstep(0,-.10,length(r)/Mi.w-St*1.25);
 float pz=max(length(fwidth(z)),.0003), px1=pz, px2=pz; float c1=(1-smoothstep(w1,w1+px1*1.4,abs(x1)))*saturate(w1/px1*1.5), c2=(1-smoothstep(w2,w2+px2*1.4,abs(x2)))*saturate(w2/px2*1.5);
 bool one=c1>=c2; float x=one?x1:x2, w=max(one?w1:w2,1e-5); float3 u=one?u1:u2; c=max(c1,c2); float cv=max(dot(vv,nn),.12), s=dot(vv,u)/cv, sg=s>0?-1:1; float dm=w*(6+9*n1)+.02; float d=max(w-sg*x,0.)/(abs(s)+w/dm); deep=saturate(d/dm); float sd=saturate(max(w*1.05-sg*(x-rag),0.)/(abs(s)+w/dm)/dm);
 float cs=max(dot(ss,nn),.05), ls=dot(ss,u)/cs; float room=w*(2-deep); float lit=ls*sg<0?1-smoothstep(room*.75,room*1.15+px1,abs(ls)*d):0;
 Wa=float4(normalize(-sg*u+nn*.45+(float3(n1,n2,n3)-.5)*.9),(.035+.50*exp(-deep*4.5)+.38*lit*exp(-deep*7))*lerp(1,.75,saturate(abs(x)/w)));
 core=smoothstep(.45,1,sd); lip=max((1-smoothstep(w1*1.2,w1*(1.8+2.6*n1)+px1,abs(x1)))*step(.0005,w1),(1-smoothstep(w2*1.2,w2*(1.6+2.2*n1)+px2,abs(x2)))*step(.0005,w2))*smoothstep(.40,.62,n3*.6+n2*.4);
 float ed=q.e(z*2.6+n1*.35), hw=.010*St*(.2+n1)*smoothstep(.45,.75,q.n(z*3.7+21)), pe=max(pz*2.6,.0004); float hair=(1-smoothstep(hw,hw+pe*1.5,ed))*saturate(hw/pe*2)*smoothstep(1.25*St,.35*St,g)*step(g,1)*.7; if(hair>c){ Wa=float4(nn,.12); core=0; } c=saturate(max(c,hair)); }
float gl=0; if(He>.002){ float hc=q.e(z*3.4+n1*.5); float seam=exp(-hc*18)+.45*exp(-q.e(z*9+n2*.6)*22); float n4=q.n(z*60); gl=He*(exp(-D*D*620)*.90+exp(-D*D*85)*(.30+.30*n4)+exp(-D*D*15)*(.02+.08*n4+.36*seam*seam*(.4+n4))); gl=gl*(1-c)+c*He*(exp(-D*D*13)*.30+(.10+.50*exp(-D*D*1.5))*core); }
return float3(c,gl,lip*(1-c));"""
def heatwork(m, lp):  # the crack and the heat in it. The second output, Wa, is the wall of the gap
    F = {f"F{i}": (par(m, f"Face{i}", (0, 0, 0, 0)), "RGBA") for i in range(11)}; vn = E(m, u.MaterialExpressionVertexNormalWS, 0, 0)
    c = hl(m, NOISE+WARP+HEAT, "FLOAT3", Q=lp, Nl=turn(m, vn, "WORLD", "LOCAL"), Vl=turn(m, E(m, u.MaterialExpressionCameraVectorWS, 0, 0), "WORLD", "LOCAL"), Su=turn(m, hl(m, "return S.xyz;", "FLOAT3", S=shared(m, "EnvSun")), "WORLD", "LOCAL"), H=(par(m, "Hot", (0, 0, 0, 100)), "RGBA"), Mi=(par(m, "Mid", (0, 0, 0, 0)), "RGBA"), O=(par(m, "Out", (0, 0, 1, 0)), "RGBA"), Pa=(par(m, "Part", (1, 0, 0, 0)), "RGBA"), St=spar(m, "Strain", 0), He=spar(m, "Heat", 0), **F)
    o = u.CustomOutput(); o.set_editor_property("output_name", "Wa"); o.set_editor_property("output_type", u.CustomMaterialOutputType.CMOT_FLOAT4); c.set_editor_property("additional_outputs", [o]); return c
GLOW = "float g=saturate(K.y); float3 c=float3(1,.13,.008)*pow(g,2.2)*5+float3(1,.50,.14)*pow(g,5)*9+float3(1,.85,.6)*pow(g,12)*14; return c;"
def tri(tex, kind, sc, lp):
    r = []
    for ax in ("yz", "zx", "xy"): x = E(m, u.MaterialExpressionTextureSample, -900, 0); x.set_editor_property("texture", T(tex)); x.set_editor_property("sampler_type", {"color": u.MaterialSamplerType.SAMPLERTYPE_COLOR, "normal": u.MaterialSamplerType.SAMPLERTYPE_NORMAL}.get(kind, u.MaterialSamplerType.SAMPLERTYPE_MASKS)); con(hl(m, f"return P.{ax}*S;", "FLOAT2", P=lp, S=sc), x, "UVs"); r.append((x, "RGB"))
    return r
BL = "float3 b=pow(abs(normalize(N)),5); b/=(b.x+b.y+b.z); "
def mix(tex, kind, sc, lp, ln): a, b, c = tri(tex, kind, sc, lp); return hl(m, BL+"return A*b.x+B*b.y+C*b.z;", "FLOAT3", N=ln, A=a, B=b, C=c)
def nrm(tex, sc, lp, ln): a, b, c = tri(tex, "normal", sc, lp); return hl(m, BL+"float3 n=normalize(N); float3 x=A,y=B,z=C; x=float3(x.xy+n.yz,abs(x.z)*n.x); y=float3(y.xy+n.zx,abs(y.z)*n.y); z=float3(z.xy+n.xy,abs(z.z)*n.z); return normalize(x.zxy*b.x+y.yzx*b.y+z*b.z);", "FLOAT3", N=ln, A=a, B=b, C=c)
for n in ("rock_big", "rock_small"):  # the scan's own maps, with a second, finer stone laid over them so it still holds up from the cutter's distance
    m = new("M_"+n+"_play", False); lp, wp = local(m); k = heatwork(m, lp); m.set_editor_property("tangent_space_normal", False); no = smp(m, T(n+"_normal"), None, "normal"); uv = E(m, u.MaterialExpressionTextureCoordinate, 0, 0); vn = E(m, u.MaterialExpressionVertexNormalWS, 0, 0); ln = turn(m, vn, "WORLD", "LOCAL"); sc = spar(m, "Grain", .004); fine = hl(m, "return S*1.9;", "FLOAT1", S=sc); dc = mix("basalt_color", "color", fine, lp, ln)
    out(hl(m, "float l=dot(D,float3(.3,.59,.11)); float s=1-saturate(K.y*1.4)*.6; float ol=dot(O,float3(.3,.59,.11)); float3 o=min(ol,.075)*lerp(float3(1.02,1,.97),O/max(ol,.01),.35)*.72; float3 c=o*Ti.rgb*lerp(1,clamp(l/.16,.45,1.8),.65); float far=dot(Su,Su)>.1?smoothstep(-.10,.10,dot(normalize(X-Ob),Su)):1; return lerp(c,c*2.1+.02,K.z*.8)*s*(1-.96*K.x)*far;", "FLOAT3", Su=(par(m, "FarSun", (0, 0, 0, 0)), "RGB"), X=wp, Ob=E(m, u.MaterialExpressionObjectPositionWS, 0, 0), O=(smp(m, T(n+"_color")), "RGB"), D=dc, Ti=(par(m, "Tint", (1, 1, 1, 1)), "RGBA"), K=k), P.MP_BASE_COLOR); out(hl(m, "float l=dot(D,float3(.3,.59,.11)), ol=dot(O,float3(.3,.59,.11)); return lerp(saturate(.98-.20*smoothstep(.12,.34,l)-.08*smoothstep(.03,.10,ol)),.40,saturate(K.y*1.6)*(1-K.x));", "FLOAT1", D=dc, O=(smp(m, T(n+"_color")), "RGB"), K=k), P.MP_ROUGHNESS); out(k1(m, 0), P.MP_METALLIC); out(k1(m, .25), P.MP_SPECULAR); out(hl(m, GLOW, "FLOAT3", K=k), P.MP_EMISSIVE_COLOR)
    dn = turn(m, nrm("basalt_normal", fine, lp, ln), "LOCAL", "WORLD")
    out(hl(m, "float3 d1=ddx(X), d2=ddy(X); float2 a=ddx(U), b=ddy(U); float3 n=normalize(N); float3 p2=cross(d2,n), p1=cross(n,d1); float3 t=p2*a.x+p1*b.x, s=p2*a.y+p1*b.y; float iv=rsqrt(max(max(dot(t,t),dot(s,s)),1e-20)); float3 w=normalize(t*iv*M.x+s*iv*M.y+n*M.z); return normalize(w+(normalize(D)-n)*.8);", "FLOAT3", X=wp, U=uv, N=vn, M=(no, "RGB"), D=dn), P.MP_NORMAL); MEL.recompile_material(m)
exec(open(ROOT+"/tools/build_rocks.py").read())  # the asteroids you mine
# ---- sky, dust, beam
def unlit(name, blend=None, two=False):
    m = new(name); m.set_editor_property("shading_model", u.MaterialShadingModel.MSM_UNLIT); m.set_editor_property("two_sided", two)
    if blend: m.set_editor_property("blend_mode", blend)
    return m
m = unlit("M_sun"); out(k3(m, (400, 380, 350)), P.MP_EMISSIVE_COLOR); MEL.recompile_material(m)
exec(open(ROOT+"/tools/build_ceres.py").read())  # Ceres
m = unlit("M_dust", u.BlendMode.BLEND_TRANSLUCENT, True); uv = E(m, u.MaterialExpressionTextureCoordinate, 0, 0); a = E(m, u.MaterialExpressionPerInstanceCustomData, 0, 0); a.set_editor_property("data_index", 0); s2 = E(m, u.MaterialExpressionPerInstanceCustomData, 0, 0); s2.set_editor_property("data_index", 1); fd = E(m, u.MaterialExpressionDepthFade, 0, 0); fd.set_editor_property("fade_distance_default", 120.); nz2 = smp(m, T("regolith_rough"), .6, "mask")
out(hl(m, "return float3(.40,.37,.33)*lerp(.05,1,L);", "FLOAT3", L=s2), P.MP_EMISSIVE_COLOR); out(hl(m, "float r=length(U-.5)*2; float e=saturate(1-r); return saturate(e*e*(.35+N*1.1)*A)*D;", "FLOAT1", U=uv, A=a, N=(nz2, "R"), D=fd), P.MP_OPACITY); MEL.recompile_material(m)
m = unlit("M_beam", u.BlendMode.BLEND_ADDITIVE); fr = E(m, u.MaterialExpressionFresnel, 0, 0); pw = spar(m, "Power", 1); out(hl(m, "float c=pow(saturate(1-F),2.2); return float3(5.5,1.5,.42)*c*P;", "FLOAT3", F=fr, P=pw), P.MP_EMISSIVE_COLOR); MEL.recompile_material(m)
m = unlit("M_flame", u.BlendMode.BLEND_ADDITIVE); pw = spar(m, "Power", 1); wp = E(m, u.MaterialExpressionWorldPosition, 0, 0); cp = E(m, u.MaterialExpressionCameraPositionWS, 0, 0)  # a thin plume of gas, summed along the line of sight inside its cone
def here(m, a): t = E(m, u.MaterialExpressionTransformPosition, 0, 0); t.set_editor_property("transform_source_type", u.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_WORLD); t.set_editor_property("transform_type", u.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_INSTANCE); con(a, t); return t
out(hl(m, "float3 d=normalize(W-C); /* from the skin of the cone to where the line of sight leaves it, in even steps: eighteen fixed ones ended at other depths in neighbouring pixels and drew rings */ float a=dot(d.xy,d.xy), b=dot(W.xy,d.xy), c=dot(W.xy,W.xy)-2500; float t=400; if(a>1e-6) t=(-b+sqrt(max(b*b-a*c,0)))/a; if(abs(d.z)>1e-6) t=min(t,((d.z>0?50:-50)-W.z)/d.z); t=clamp(t,0,400); float dt=t/48, s=0; for(int i=0;i<48;i++){ float3 p=W+d*(i+.5)*dt; float h=saturate((p.z+50)/100); float r=50*(1-h)+.01; float q=length(p.xy)/r; if(q<1&&abs(p.z)<50) s+=(exp(-q*q*5.5)-.0041)*pow(1-h,2.6)*(1+7*exp(-h*16))*dt/6; } return float3(.42,.56,1.0)*s*.085*P;", "FLOAT3", W=here(m, wp), C=here(m, cp), P=pw), P.MP_EMISSIVE_COLOR); MEL.recompile_material(m)
m = unlit("M_glow", u.BlendMode.BLEND_ADDITIVE); out(hl(m, "float c=saturate(dot(normalize(N),normalize(V))); return float3(.80,.90,1.0)*(pow(c,5)*2.2+pow(c,26)*26);", "FLOAT3", N=E(m, u.MaterialExpressionVertexNormalWS, 0, 0), V=E(m, u.MaterialExpressionCameraVectorWS, 0, 0)), P.MP_EMISSIVE_COLOR); MEL.recompile_material(m)
m = unlit("M_ghost", u.BlendMode.BLEND_TRANSLUCENT); out(par(m, "Tint", (.8, .8, .8, 1)), P.MP_EMISSIVE_COLOR); out(k1(m, .28), P.MP_OPACITY); MEL.recompile_material(m)
exec(open(ROOT+"/tools/build_yard.py").read())  # the crew, the ore in store, the windows, the stars
# ---- meshes
opt = u.FbxImportUI(); opt.import_materials = opt.import_textures = opt.import_animations = False; opt.import_mesh = True; opt.import_as_skeletal = False; sd = opt.static_mesh_import_data; sd.combine_meshes = True; sd.generate_lightmap_u_vs = False; sd.auto_generate_collision = False; sd.normal_import_method = u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS; sd.vertex_color_import_option = u.VertexColorImportOption.REPLACE; n = 0
def solid(a): bs = a.get_editor_property("body_setup"); bs.set_editor_property("collision_trace_flag", u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
for f in sorted(os.listdir(ROOT+"/assets/game/yard")):
    sd.static_mesh_lod_group = "SmallProp" if f.startswith(LODS) else "None"
    if f.startswith(LODS) and (q := load("/Game/Yard/"+f[:-4])) and q.get_num_lods() < 2: EAL.delete_asset("/Game/Yard/"+f[:-4])  # a mesh only takes its group when it first comes in
    imp(f"{ROOT}/assets/game/yard/{f}", "/Game/Yard", opt); a = load("/Game/Yard/"+f[:-4]); n += 1; solid(a)
    for i, s in enumerate(a.static_materials):
        k = str(s.material_slot_name).split(".")[0].replace("Y_", ""); a.set_material(i, YARD[k]) if k in YARD else u.log_error(f"PLAY no material {f} {k}")
imp(PLAY+"/SM_Ball.fbx", "/Game/Play", opt)
for q in ("rock_big", "rock_small", *("rock_"+x+y for x in ROCKS for y in ("", "_spots"))): a = load("/Game/Meshes/"+q); solid(a) if "spots" not in q else None; a.set_editor_property("allow_cpu_access", True)  # the game cuts these
sd.auto_generate_collision = True  # loose stones are bodies and need a convex shape
for f in sorted(os.listdir(SRC)):
    if f.startswith("SM_Stone_") and f.endswith(".fbx"):
        p = "/Game/Meshes/"+f[:-4]; old = [s.material_interface for s in load(p).static_materials]; imp(f"{SRC}/{f}", "/Game/Meshes", opt); a = load(p); [a.set_material(i, x) for i, x in enumerate(old)]
for f in sorted(os.listdir(ROOT+"/assets/game/sound")):
    imp(f"{ROOT}/assets/game/sound/{f}", "/Game/Sound"); w = load("/Game/Sound/"+f[:-4]); w.set_editor_property("looping", f[2:-4] in ("Thrust", "Beam", "Hab", "Works"))
# ---- level: light and lens only, the game mode builds the rest
u.EditorLoadingAndSavingUtils.new_blank_map(False); A = u.get_editor_subsystem(u.EditorActorSubsystem); W = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
def light(name, d, col, **kw):
    a = A.spawn_actor_from_class(u.DirectionalLight, u.Vector(0, 0, 3000), u.Rotator()); a.set_actor_label(name); a.set_actor_rotation(u.MathLibrary.make_rot_from_x(u.Vector(*d)), False); L = a.light_component; L.set_mobility(u.ComponentMobility.MOVABLE); L.set_light_color(u.LinearColor(*col, 1))
    for k, v in kw.items(): L.set_editor_property(k, v)
light("Sun", (-.52, -.24, -.82), (1, .97, .93), intensity=9.5, light_source_angle=.24, dynamic_shadow_distance_movable_light=22000., dynamic_shadow_cascades=4, shadow_bias=.3, shadow_slope_bias=.5, cascade_distribution_exponent=2.4, atmosphere_sun_light=False, forward_shading_priority=1)
light("PlanetShine", (-.15, .96, .24), (.86, .84, .80), intensity=.22, cast_shadows=False, atmosphere_sun_light=False)
v = A.spawn_actor_from_class(u.PostProcessVolume, u.Vector(), u.Rotator()); v.set_editor_property("unbound", True); st = v.settings
for k, x in dict(auto_exposure_method=u.AutoExposureMethod.AEM_MANUAL, auto_exposure_apply_physical_camera_exposure=False, auto_exposure_bias=0., bloom_intensity=0., lens_flare_intensity=0., vignette_intensity=0., motion_blur_amount=0., film_grain_intensity=0., scene_fringe_intensity=0., color_contrast=u.Vector4(1, 1, 1, 1.12)).items(): st.set_editor_property("override_"+k, True); st.set_editor_property(k, x)  # tried side by side on 25 December: contact shadows speckle the crane, soft shadows cost 2 to 4 ms, glare does not show
v.set_editor_property("settings", st); gm = u.load_class(None, "/Script/Overburden.OreGameMode"); W.get_world_settings().set_editor_property("default_game_mode", gm) if gm else u.log_error("PLAY no game mode")
EAL.save_directory("/Game", True, True); ok = u.EditorLoadingAndSavingUtils.save_map(W, "/Game/Maps/Play"); u.log(f"PLAY saved {ok} meshes {n} mode {gm}")
