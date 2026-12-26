"""Runs inside Unreal: brings in the crew's figure with its two lighter copies, and makes its one material, in /Game/Gunnel. Run art/blender/crew.py first, and tools/build_gunnel.py once before it for the cloth it shares.
UnrealEditor-Cmd Game/Overburden.uproject -run=pythonscript -script=tools/build_crew.py -AllowCommandletRendering"""
import unreal as u, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); SH_ = open(ROOT+"/tools/build_gunnel.py").read(); exec(SH_.split("SKIN = (")[0]); exec("def opts("+SH_.split("def opts(")[1].split("# the tether")[0])
m = mine("M_Crew", "skeletal_mesh"); uv = E(m, u.MaterialExpressionTextureCoordinate, 0, 0)
def tx(n, kind):
    a = load(f"{DIR}/{n}") if n.startswith("gunnel") else pic(n, "mask"); x = smp(m, a, None, kind); x.set_editor_property("sampler_source", u.SamplerSourceMode.SSM_WRAP_WORLD_GROUP_SETTINGS); return x
c0, c1, o0, o1, n0, n1 = (tx(f"gunnel{h}_{k}", t) for k, t in (("color", "color"), ("rough", "mask"), ("normal", "normal")) for h in ("", "_hard")); k0, k1_, fa = (tx(n, "mask") for n in ("crew_mask", "crew_hard_mask", "crew_face"))
def person(n, at, v): p = par(m, n, v); p.set_editor_property("use_custom_primitive_data", True); p.set_editor_property("primitive_data_index", at); return p
role = person("Role", 0, (.46, .125, .035, .4)); skin = person("Skin", 4, (.42, .27, .19, 0)); PART = "float k=floor(U.x+1e-4); "  # 0 cloth, 1 hard parts, 2 the clear pane, 4 the gold
col = hl(m, PART+"if(k>3) return float3(.10,.054,.017); if(k>1.5){ float3 c=lerp(lerp(float3(.004,.004,.005),float3(.05,.035,.025),F.b),S,F.g); return c*F.r*.55; } float3 c=k>.5?C1:pow(max(C0,1e-4),.68); float2 q=k>.5?M1.rg:M0.rg; float w=saturate(dot(c,float3(.33,.33,.33))*1.7); c=lerp(c,R*lerp(.62,1.05,w),q.r*(1-T)); c=lerp(c,float3(.045,.046,.05),q.g*T); float met=k>.5?O1.b:O0.b; float d=saturate(W*(1-smoothstep(.55,.95,k>.5?O1.r:O0.r))+W*.22); c=lerp(c,float3(.165,.150,.130),d*(1-met)*.55); return c*lerp(L,1,saturate(met*2));", "FLOAT3", U=uv, C0=(c0, "RGB"), C1=(c1, "RGB"), O0=(o0, "RGB"), O1=(o1, "RGB"), M0=(k0, "RGB"), M1=(k1_, "RGB"), F=(fa, "RGB"), R=(role, ""), W=(role, "A"), S=(skin, ""), T=(skin, "A"), L=spar(m, "Bright", .85))
orm = hl(m, PART+"if(k>3) return float3(1,.22,.85); if(k>1.5) return float3(1,.06,0); return k>.5?O1:O0;", "FLOAT3", U=uv, O0=(o0, "RGB"), O1=(o1, "RGB")); ch = lambda a: hl(m, f"return O.{a};", "FLOAT1", O=orm)
nrm = hl(m, PART+"return k>1.5?float3(0,0,1):k>.5?N1:N0;", "FLOAT3", U=uv, N0=(n0, "RGB"), N1=(n1, "RGB")); out(col, P.MP_BASE_COLOR); out(ch("r"), P.MP_AMBIENT_OCCLUSION); out(ch("g"), P.MP_ROUGHNESS); out(ch("b"), P.MP_METALLIC); out(k1(m, .4), P.MP_SPECULAR); out(nrm, P.MP_NORMAL)
refl = hl(m, PART+"if(k>3) return float3(.95,.63,.27); if(k>1.5) return float3(.05,.05,.05); return saturate(C*1.2)*smoothstep(.5,.9,O.b)*O.r;", "FLOAT3", U=uv, C=(c1, "RGB"), O=orm); out(world(m, refl, hl(m, PART+"return k>1.5?.02:O.g;", "FLOAT1", U=uv, O=orm)), P.MP_EMISSIVE_COLOR); done(m); M_ = {"M_Crew": m}
a = bring("SK_Crew", True); ed = u.get_editor_subsystem(u.SkeletalMeshEditorSubsystem)
for i in (1, 2): u.log(f"PLAY SK_Crew level {i}: {ed.import_lod(a, i, f'{SRC_}/SK_Crew_LOD{i}.fbx')}")
L = list(a.materials)
for s in L: s.material_interface = m
a.set_editor_property("materials", L); EAL.save_loaded_asset(a); u.log(f"PLAY SK_Crew levels {ed.get_lod_count(a)} points {[ed.get_num_verts(a, i) for i in range(ed.get_lod_count(a))]} slots {len(L)} sections {[ed.get_num_sections(a, i) for i in range(ed.get_lod_count(a))]}"); EAL.save_directory(DIR)
imp(f"{SRC_}/SM_Suit.fbx", "/Game/Yard", opts(False)); a = load("/Game/Yard/SM_Suit")  # the empty one on the rail keeps its name and its place
for i in range(len(a.static_materials)): a.set_material(i, m)
EAL.save_loaded_asset(a); b = a.get_bounds(); u.log(f"PLAY SM_Suit slots {len(a.static_materials)} box {b.origin} {b.box_extent}"); u.log("CREW saved")
