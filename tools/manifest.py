"""Rewrite art/manifest.csv: one row for every file in Game/Content."""
import csv, pathlib, re
R = pathlib.Path(__file__).resolve().parents[1]; C = R/"Game/Content"; rows = []
for f in sorted(q for q in C.rglob("*") if q.is_file() and not q.name.startswith(".")):
    n = f.stem
    lic = "own work"
    if f.parent.name == "Fonts": src, tool, lic = "github.com/jpt/barlow", "Barlow typeface", "SIL Open Font License 1.1"
    elif "Mannequin" in f.parts: src, tool, lic = "Unreal Engine 5.9 template content", "Epic Games; body under the 1903 pilot's clothes, never packaged", "Unreal Engine EULA"
    elif n.startswith("ceres_") and n != "ceres_lights" or n == "SM_Ceres": src, tool, lic = "art/blender/ceres.py", "Dawn height model by DLR, via USGS (Ceres_Dawn_FC_HAMO_DTM_DLR_Global_60ppd_Oct2016.tif); tint from PIA20354, salts from PIA21906", "Public data, credit NASA/JPL-Caltech/UCLA/MPS/DLR/IDA"
    elif n == "ceres_lights": src, tool = "art/blender/ceres.py", "Generated, numpy"
    elif f.parent.name == "Keeps" and ("KpFt" in n or "Kp_Ft" in n): src, tool = "art/blender/fit.py", "Blender"
    elif f.parent.name == "Keeps": src, tool = ("tools/build_keeps.py", "Unreal") if n.startswith("M_") else ("art/blender/keeps_mask.py" if n.startswith("T_KpMask") else "art/blender/keeps.py", "Blender")
    elif n == "M_Crew": src, tool = "tools/build_crew.py", "Unreal"
    elif n == "SM_Suit" or n.startswith(("SK_Crew", "crew_")): src, tool = "art/blender/crew.py", "Blender"
    elif n in ("SM_Wheel", "SM_Cart", "SM_Valve", "SM_CrewFit", "SM_CrewPost", "SM_CrewSwitch"): src, tool = "art/blender/people.py", "Blender"
    elif f.parent.name == "Yard": src, tool = "art/blender/works.py" if f.stem.startswith("SM_Wk") else "art/blender/yard.py", "Blender"
    elif f.parent.name == "Gunnel": src, tool = ("tools/build_gunnel.py", "Unreal") if n.startswith("M_") else ("art/blender/rope.py" if n.startswith(("SM_Line", "line_", "weave")) else "art/blender/gunnel.py", "Blender")
    elif f.parent.name == "Film": src, tool = "art/blender/film.py", "Blender"
    elif f.parent.name == "Claim": src, tool = ("tools/build_claim.py", "Unreal") if n.startswith("M_") else ("art/blender/claim.py", "Blender, path traced with Cycles")
    elif f.parent.name == "Ui": src, tool = "tools/build_ui.py", "Rendered in Blender from the game's own models"
    elif f.parent.name == "Sound" and re.match(r"S_(Vo|[GRL]\d)", n): src, tool, lic = "assets/voice", "ElevenLabs speech", "ElevenLabs Starter plan, commercial use allowed"
    elif f.parent.name == "Sound" and n.startswith("S_Score"): src, tool = "tools/make_score.py", "Synthesised, numpy"
    elif f.parent.name == "Sound": src, tool = "tools/sounds.py", "Synthesised, numpy"
    elif f.parent.name == "Play": src, tool = "tools/build_play.py", "Unreal"
    elif f.parent.name == "Textures" and n in ("earth_land", "earth_sky"): src, tool, lic = "tools/make_earth_maps.py", "NASA Blue Marble; fine cloud from our own map", "Free to use, credit NASA Earth Observatory"
    elif f.parent.name == "Textures" and n in ("earth_lights", "earth_puff"): src, tool = "tools/make_earth_maps.py", "Generated, numpy"
    elif f.parent.name == "Textures" and n.startswith("earth"): src, tool = "owner's own project aetherdrift, Art/make_cinematic_textures.py", "Generated, numpy"
    elif f.parent.name == "Textures" and n.startswith(("sail", "sand", "dust", "city", "grain")): src, tool = "tools/make_film_maps.py", "Generated, numpy"
    elif f.parent.name == "Textures" and n.startswith(("stars", "galaxy")): src, tool = "art/blender/sky.py", "Generated, numpy"
    elif f.parent.name == "Textures": src = "art/blender/bake.py" if n.startswith("rock") else "art/blender/wren_game.py" if n.startswith(("wren", "heron", "auk", "tern", "pelican")) else "art/blender/maps.py"; tool = "Codex image + Blender"
    elif f.parent.name == "Meshes": src = "art/blender/boulders.py" if n.startswith("boulder") else "art/blender/bake.py" if n.startswith("rock") else "art/blender/stones.py" if n.startswith(("SM_Stone", "SM_Pebble")) else "art/blender/wren_game.py"; tool = "Blender"
    else: src, tool = "tools/build_look.py", "Unreal"
    rows.append((f.relative_to(C).as_posix(), src, tool, lic, "draft"))
with open(R/"art/manifest.csv", "w", newline="") as h: w = csv.writer(h); w.writerow(("path", "source", "tool", "licence", "status")); w.writerows(rows)
print(len(rows), "rows")
