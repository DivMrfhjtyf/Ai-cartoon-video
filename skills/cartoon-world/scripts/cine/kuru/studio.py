"""Neutral studio: render one model alone from the front, side and three-quarter view."""
import bpy, math, os, subprocess, tempfile
from cine.kuru.common import *


def render_setup(w, h, samples):
    S = bpy.context.scene
    S.render.engine = "CYCLES"; S.cycles.samples = samples
    S.cycles.use_denoising = True; S.cycles.use_adaptive_sampling = True
    S.cycles.max_bounces = 4; S.cycles.transparent_max_bounces = 64
    S.render.resolution_x, S.render.resolution_y = w, h
    S.render.resolution_percentage = 100
    S.render.use_persistent_data = True
    S.render.image_settings.file_format = "PNG"
    S.view_settings.view_transform = "AgX"
    try:
        S.view_settings.look = "AgX - Medium High Contrast"
    except TypeError:
        pass


def camera(pos, look, lens=50):
    S = bpy.context.scene
    if not S.camera:
        S.camera = link("cam", bpy.data.cameras.new("cam"))
    c = S.camera; c.location = pos; c.data.lens = lens
    c.rotation_euler = (V(look) - V(pos)).to_track_quat("-Z", "Y").to_euler()
    return c


def sun(name, direction, energy, color, angle=3):
    l = bpy.data.lights.new(name, "SUN"); l.energy = energy; l.color = color; l.angle = math.radians(angle)
    o = link(name, l)
    o.rotation_euler = (-V(direction)).to_track_quat("-Z", "Y").to_euler()   # direction points to the sun
    return o


def build(name):
    """Returns (height, longest width) of the model for framing."""
    if name in ("krishna", "arjuna"):
        from cine.kuru import people
        people.Figure(name).pose()
        return 2.15, .9
    from cine.kuru import registry
    return registry.build(name)


def model_sheet(name, out):
    height, width = build(name)
    S = bpy.context.scene
    w = bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True
    bg = w.node_tree.nodes["Background"]; bg.inputs["Color"].default_value = (.32, .36, .42, 1)
    parts("floor", [("box", (0, 0, -.05), (60, 60, .1))], mat("floor", (.22, .2, .18), rough=.9, bump=0), smooth=False)
    sun("key", (1, -.6, .9), 3.2, (1, .93, .82), 8); sun("fill", (.3, 1, .4), 1.0, (.7, .8, 1), 20)
    render_setup(500, 640, 24)
    size = max(height, width * 1.28)
    dist = size * 2.5
    with tempfile.TemporaryDirectory() as tmp:
        files = []
        for i, a in enumerate((0, -90, -40)):          # front (from +X), side, three-quarter
            r = math.radians(a)
            camera((dist * math.cos(r), dist * math.sin(r), height * .62), (0, 0, height * .47), 70)
            S.render.filepath = os.path.join(tmp, f"{i}.png"); bpy.ops.render.render(write_still=True)
            files.append(S.render.filepath)
        cmd = ["ffmpeg", "-y", "-loglevel", "error"]
        for f in files:
            cmd += ["-i", f]
        subprocess.run(cmd + ["-filter_complex", "hstack=inputs=3", out], check=True)
