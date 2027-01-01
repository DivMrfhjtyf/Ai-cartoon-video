"""Stand-in for `blender -b -P` when Blender is installed as the bpy Python module.

    python tools/blender.py scripts/cinematic.py -- scene.json -o out.mp4"""
import runpy, sys

if len(sys.argv) < 2:
    sys.exit(__doc__)
script = sys.argv[1]
sys.argv = ["blender"] + sys.argv[2:]
runpy.run_path(script, run_name="__main__")
