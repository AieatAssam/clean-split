"""Refresh only the three pad props exported by art/blender/people.py."""
from pathlib import Path

import unreal as u

source = Path(__file__).resolve().parents[1] / "assets/game/yard"
assets = u.EditorAssetLibrary
kit = assets.load_asset("/Game/Play/Y_kit")
assert kit
for name in ("Valve", "Wheel", "Cart"):
    task = u.AssetImportTask()
    task.filename = str(source / f"SM_{name}.fbx")
    task.destination_path = "/Game/Yard"
    task.automated = task.replace_existing = True
    task.save = False
    options = u.FbxImportUI()
    options.import_materials = options.import_textures = options.import_animations = False
    options.import_mesh = True
    options.import_as_skeletal = False
    data = options.static_mesh_import_data
    data.combine_meshes = True
    data.generate_lightmap_u_vs = data.auto_generate_collision = False
    data.normal_import_method = u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
    data.vertex_color_import_option = u.VertexColorImportOption.REPLACE
    task.options = options
    u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    assert task.get_editor_property("imported_object_paths"), name
    mesh = assets.load_asset(f"/Game/Yard/SM_{name}")
    mesh.set_material(0, kit)
    mesh.get_editor_property("body_setup").set_editor_property(
        "collision_trace_flag", u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    assert assets.save_loaded_asset(mesh, False)
    u.log(f"PAD imported {name}")
