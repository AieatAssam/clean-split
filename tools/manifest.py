"""Rewrite art/manifest.csv: one row for every file in Game/Content."""
import csv
import hashlib
import pathlib
import re

R = pathlib.Path(__file__).resolve().parents[1]
FIELDS = ("path", "source", "tool", "licence", "status", "sha256")
PEOPLE = set(re.findall(r"^def (\w+)\(b\)", (R/"art/blender/people.py").read_text(), re.M))


def play_source(name):
    if name.startswith(("MI_", "M_skin", "M_fresh", "M_loose")):
        return "rocks"
    if name in ("M_beam", "M_glare", "M_halo"):
        return "ui"
    if name == "M_planet":
        return "ceres"
    if name in ("M_point", "M_stars"):
        return "yard"
    if name in ("M_earth", "M_air"):
        return "film"
    if name.startswith("Y_ct_"):
        return "city"
    if name.startswith("Y_"):
        part = name[2:]
        if part in "white orange grey deck steel bare dark radiator solar block glass yellow foil lamp hot red".split():
            return "play"
        if part in "kit bale ground under chute ore frost rubble".split():
            return "yard"
        sets = ("bottle worn strap glove rime paving hazard chalk soil sandpath leaf leaf2 leaf3 grass "
                "nail rib red_ tankpaint plate plate2 dial enamel brass rimed worked cityrock plaster "
                "stair slab palm linen gaugewater gaugeglass pane roofglass")
        if part in sets.split() or part.startswith(("cast", "cloth_", "wool")):
            return "sets"
        return "film"
    return "play"


def origin(f):
    n = f.stem
    lic = "own work"
    if f.parent.name == "Fonts": src, tool, lic = "github.com/jpt/barlow", "Barlow typeface", "SIL Open Font License 1.1"
    elif "Mannequin" in f.parts: src, tool, lic = "Unreal Engine 5.9 template content", "Epic Games, local modelling reference only", "Unreal Engine EULA"
    elif n.startswith("ceres_") and n != "ceres_lights" or n == "SM_Ceres": src, tool, lic = "art/blender/ceres.py", "Dawn height model by DLR, via USGS (Ceres_Dawn_FC_HAMO_DTM_DLR_Global_60ppd_Oct2016.tif); tint from PIA20354, salts from PIA21906", "Public data, credit NASA/JPL-Caltech/UCLA/MPS/DLR/IDA"
    elif n == "ceres_lights": src, tool = "art/blender/ceres.py", "Generated, numpy"
    elif f.parent.name == "Keeps" and n.startswith("M_"): src, tool = "tools/build_keeps.py", "Unreal"
    elif f.parent.name == "Keeps" and ("KpFt" in n or "Kp_Ft" in n): src, tool = "art/blender/fit.py", "Blender"
    elif f.parent.name == "Keeps": src, tool = ("art/blender/keeps_mask.py" if n.startswith("T_KpMask") else "art/blender/keeps.py", "Blender")
    elif n == "M_Crew": src, tool = "tools/build_crew.py", "Unreal"
    elif n == "SM_Suit" or n.startswith(("SK_Crew", "crew_")): src, tool = "art/blender/crew.py", "Blender"
    elif f.parent.name == "Yard" and n.removeprefix("SM_") in PEOPLE: src, tool = "art/blender/people.py", "Blender"
    elif f.parent.name == "Yard": src, tool = "art/blender/works.py" if f.stem.startswith("SM_Wk") else "art/blender/yard.py", "Blender"
    elif f.parent.name == "Gunnel": src, tool = ("tools/build_gunnel.py", "Unreal") if n.startswith("M_") else ("art/blender/rope.py" if n.startswith(("SM_Line", "line_", "weave")) else "art/blender/gunnel.py", "Blender")
    elif n in ("SM_Flyer", "SM_Lane"):
        figure = "pilot" if n == "SM_Flyer" else "folk"
        src, tool, lic = "art/blender/film.py", f"Blender with art/blender/{figure}.py", "own work with Epic mannequin derivative, Unreal Engine EULA"
    elif f.parent.name == "Film" and n.startswith(("SM_City", "T_ct_")):
        src, tool = "art/blender/city.py", "Blender and tools/build_city.py"
    elif f.parent.name == "Film": src, tool = "art/blender/film.py", "Blender"
    elif f.parent.name == "Claim": src, tool = ("tools/build_claim.py", "Unreal") if n.startswith("M_") else ("art/blender/claim.py", "Blender, path traced with Cycles")
    elif f.parent.name == "Ui": src, tool = "art/blender/thumbs.py", "Blender and tools/build_ui.py"
    elif f.parent.name == "Sound" and re.match(r"S_(Vo|[GRL]\d)", n): src, tool, lic = "assets/voice", "ElevenLabs speech, tools/cut_voices.py", "ElevenLabs Starter plan, commercial use allowed"
    elif f.parent.name == "Sound" and n.startswith("S_Score"): src, tool = "tools/make_score.py", "Synthesised, numpy"
    elif f.parent.name == "Sound": src, tool = "tools/sounds.py", "Synthesised, numpy"
    elif f.parent.name == "Play": src, tool = f"tools/build_{play_source(n)}.py", "Unreal"
    elif n == "Play" and f.suffix == ".umap": src, tool = "tools/build_play.py", "Unreal"
    elif n.startswith("rock_") and not n.startswith(("rock_big", "rock_small")):
        src, tool = "art/blender/rocks.py", "Blender"
    elif f.parent.name == "Textures" and n.startswith(("rubble_", "breccia_", "crag_")):
        src, tool = "art/blender/rock_maps.py", "Generated, numpy"
    elif f.parent.name == "Textures" and n.startswith("grain_"):
        src, tool = "tools/make_grain.py", "Generated, numpy"
    elif f.parent.name == "Textures" and n.startswith("cargo_"):
        src, tool = "art/blender/cargo_maps.py", "Generated, numpy"
    elif f.parent.name == "Textures" and n in ("earth_land", "earth_sky"): src, tool, lic = "tools/make_earth_maps.py", "NASA Blue Marble; fine cloud from our own map", "Free to use, credit NASA Earth Observatory"
    elif f.parent.name == "Textures" and n in ("earth_lights", "earth_puff"): src, tool = "tools/make_earth_maps.py", "Generated, numpy"
    elif f.parent.name == "Textures" and n.startswith("earth"): src, tool = "owner's own project aetherdrift, Art/make_cinematic_textures.py", "Generated, numpy"
    elif f.parent.name == "Textures" and n.startswith(("sail", "sand", "dust", "city")): src, tool = "tools/make_film_maps.py", "Generated, numpy"
    elif f.parent.name == "Textures" and n.startswith(("stars", "galaxy")): src, tool = "art/blender/sky.py", "Generated, numpy"
    elif f.parent.name == "Textures": src = "art/blender/bake.py" if n.startswith("rock") else "art/blender/wren_game.py" if n.startswith(("wren", "heron", "auk", "tern", "pelican")) else "art/blender/maps.py"; tool = "Codex image + Blender"
    elif f.parent.name == "Meshes": src = "art/blender/boulders.py" if n.startswith("boulder") else "art/blender/bake.py" if n.startswith("rock") else "art/blender/stones.py" if n.startswith(("SM_Stone", "SM_Pebble")) else "art/blender/wren_game.py"; tool = "Blender"
    else: src, tool = "tools/build_look.py", "Unreal"
    return src, tool, lic


def generate(content, manifest):
    previous = {}
    if manifest.exists():
        with manifest.open(newline="") as source:
            previous = {row["path"]: row for row in csv.DictReader(source)}
    # A clean checkout lacks the locally licensed assets. Preserve their records
    # on regeneration so a missing package cannot disappear from release checks.
    rows = [row for key, row in previous.items()
            if (key.startswith("Mannequin/") or key == "Film/SM_Flyer.uasset")
            and not (content/key).is_file()]
    for f in sorted(content.rglob("*")):
        if not f.is_file() or f.name.startswith("."):
            continue
        path = f.relative_to(content).as_posix()
        digest = hashlib.sha256(f.read_bytes()).hexdigest()
        row = dict(zip(FIELDS, (path, *origin(f), "draft", digest)))
        prior = previous.get(path, {})
        if all(prior.get(k) == row[k] for k in FIELDS if k != "status"):
            row["status"] = prior["status"]
        rows.append(row)
    if not rows:
        raise ValueError("Empty Content folder")
    with manifest.open("w", newline="") as output:
        writer = csv.DictWriter(output, FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(sorted(rows, key=lambda r: r["path"]))
    return len(rows)


if __name__ == "__main__":
    print(generate(R/"Game/Content", R/"art/manifest.csv"), "rows")
