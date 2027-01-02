"""Kurukshetra demo video.   python tools/blender.py scripts/kurukshetra.py -- MODE
  --model NAME -o sheet.png        one model alone: front, side and three-quarter view
  --still N -o still.png           middle of shot N (several: put {n} in the file name) (--at 0..1 picks another moment)
  --check                          report floating or crossing parts
  --frames DIR [--preview] [--range A B]   render frames (skips ones already there)"""
import bpy, argparse, math, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cine.kuru import studio

ap = argparse.ArgumentParser()
ap.add_argument("--model"); ap.add_argument("--still", type=int, nargs="+"); ap.add_argument("--at", type=float, default=.5)
ap.add_argument("--check", action="store_true"); ap.add_argument("--frames"); ap.add_argument("--preview", action="store_true")
ap.add_argument("--range", type=int, nargs=2); ap.add_argument("-o", "--out", default="out.png")
args = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])

bpy.ops.wm.read_factory_settings(use_empty=True)
if args.model:
    studio.model_sheet(args.model, os.path.abspath(args.out))
else:
    from cine.kuru import shots
    shots.run(args)
