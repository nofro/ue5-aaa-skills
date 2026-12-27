"""What can this project already use? Run in the Unreal editor; reads only, changes nothing.

  runpy.run_path(r"<skill>/scripts/ue_inventory.py")["inventory"]()
Returns: content packs in the project with their asset counts, plugins added to the project or engine, and useful engine plugins with on/off.
The Fab library itself is read with the Fab tools: see references/library-and-tools.md.
"""
import collections
import glob
import os

import unreal

USEFUL = {"ToolsetRegistry": "lets an assistant use Unreal's tools, the Fab tools included", "ModelContextProtocol": "Unreal's own MCP server", "PCG": "rules that scatter and build (PCG graphs)", "PCGToolset": "PCG through MCP",
          "PerfToolset": "GPU, CSV and memory profiling through MCP", "NiagaraToolsets": "effects through MCP", "TextureGraph": "textures made from nodes", "GeometryScripting": "mesh building in the editor", "ModelingToolsEditorMode": "modelling in the editor",
          "MetaHumanCharacter": "MetaHuman Creator", "MetaHumanCrowd": "crowds of MetaHumans (experimental)", "Fab": "Fab library and shop", "Water": "rivers, lakes, sea", "Volumetrics": "clouds and volumes", "Mover": "character movement (Mover)",
          "PoseSearch": "motion matching", "Chooser": "picks animations by rules", "NaniteDisplacedMesh": "real relief from height maps", "ProceduralVegetationEditor": "trees and plants for Nanite Foliage", "ChaosClothAsset": "cloth", "AutomationTestToolset": "tests through MCP"}


def inventory(packs=40):
    reg = unreal.AssetRegistryHelpers.get_asset_registry(); count = collections.defaultdict(collections.Counter)
    for a in reg.get_assets_by_path("/Game", recursive=True):
        p = str(a.package_name).split("/")
        if len(p) > 3: count[p[2]][str(a.asset_class_path.asset_name)] += 1
    engine = os.path.abspath(unreal.Paths.engine_plugins_dir()); project = os.path.abspath(unreal.Paths.project_plugins_dir()); on = {str(x) for x in unreal.PluginBlueprintLibrary.get_enabled_plugin_names()}
    find = lambda root: {os.path.basename(f)[:-8]: f for f in glob.glob(root + "/**/*.uplugin", recursive=True)}
    E = find(engine)
    return {"content": {k: dict(v.most_common(5)) for k, v in sorted(count.items(), key=lambda x: -sum(x[1].values()))[:packs]},
            "added_plugins": {n: n in on for n, f in {**find(project), **{n: f for n, f in E.items() if os.sep + "Marketplace" + os.sep in f}}.items()},
            "engine_plugins": {n: ("on" if n in on else "off", why) for n, why in USEFUL.items() if n in E}, "not_in_this_engine": [n for n in USEFUL if n not in E]}
