"""Renders one still using every helper in scripts/features.py.
python examples/feature_demo.py out.png [samples]   (or: blender -b -P examples/feature_demo.py -- out.png)"""
import os, sys, tempfile
from pathlib import Path
import bpy
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import features as fx

args = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else sys.argv[1:]
out = os.path.abspath(args[0] if args else "features.png")
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
fx.sky(color=(.45,.3,.22)); fx.sun()
ground = fx.displaced_ground(size=16, height=.35, cuts=100); ground.location = (-8, 2, 0)
fx.ocean(size=16, level=-.05, wave_scale=.8).location = (8, 2, -.05)
fx.flow_map_water((3.2, -3, .25), size=(2, 6))
fx.fractal_tree((-5, 4, 0), height=4.5, depth=4)
hull = fx.boat_hull((6, 0, .35)); hull.rotation_euler.z = .5
rig = fx.walk_cycle(fx.rigged_character((-1.5, -1, .1)))
bvh = "\n".join(["HIERARCHY", "ROOT Hips", "{", "OFFSET 0 0 0",
    "CHANNELS 6 Xposition Yposition Zposition Zrotation Xrotation Yrotation",
    "JOINT Chest", "{", "OFFSET 0 60 0", "CHANNELS 3 Zrotation Xrotation Yrotation",
    "End Site", "{", "OFFSET 0 40 0", "}", "}", "}", "MOTION", "Frames: 2", "Frame Time: 0.0333333",
    "0 90 0 0 0 0 0 0 0", "0 90 0 0 0 0 30 0 0", ""])
with tempfile.NamedTemporaryFile("w", suffix=".bvh", delete=False) as f: f.write(bvh)
mocap = fx.load_mocap(f.name); mocap.location.x = -3.2
fx.particles((0, 0, .2), count=220, radius=3)
lamp = fx.material("lamp", (1,.35,.05), emit=12)
bpy.ops.mesh.primitive_uv_sphere_add(radius=.25, location=(1, 1, 1.6)); bpy.context.object.data.materials.append(lamp)
boxes = []
for i in range(5):
    bpy.ops.mesh.primitive_cube_add(size=.45, location=(-3.4+i*.12, -1.5, .8+i*.6))
    boxes.append(bpy.context.object); boxes[-1].data.materials.append(fx.material("crate%d" % i, (.25,.1,.03), .7))
fx.physics_drop(boxes, ground, frames=45)
fx.volumetric_light((-9, -4, 9), (-2, 1, 0), energy=6000, density=.025)
fx.drone_camera([(0, (2,-17,7), (-.5,0,1.3), 0), (2, (-1,-13,5), (-.5,0,1.3), 0)], motion_blur=False)
S.render.engine = "CYCLES"; S.cycles.samples = int(args[1]) if len(args) > 1 else 32
S.render.resolution_x, S.render.resolution_y = 960, 540
for frame in range(1, 46): S.frame_set(frame)
S.render.filepath = out; bpy.ops.render.render(write_still=True)
