"""The parts the player buys for the boat, one model each for all five hulls, in fit_parts.py. Uses the finishes, tools and baking of keeps.py.
blender -b --factory-startup -P art/blender/fit.py -- look|bake [FtSaw,FtNet|all] [picture folder]     pictures of the parts, or assets/game/keeps/SM_KpFt*.fbx with their pictures
blender -b --factory-startup -P art/blender/fit.py -- fit [Wren,Auk|all] [picture folder]             every part on every boat: writes Fit.inl, checks clearances, takes pictures (VIEWS=012, NOPIC=1)"""
import pathlib
_k = pathlib.Path(__file__).with_name("keeps.py").read_text(); _a = 'with_name("keeps_ship.py")'; assert _k.count(_a) == 1; _k = _k.replace(_a, 'with_name("fit_parts.py")'); _b = '    import json; sys.path.insert(0, str(pathlib.Path(__file__).parent)); from keeps_fit import FIT;'; assert _k.count(_b) == 1
exec(compile(_k.replace(_b, '    exec(pathlib.Path(__file__).with_name("fit_boats.py").read_text()); sys.exit()\n'+_b), "keeps.py", "exec"))
