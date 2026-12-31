"""Cinematic 3D renderer for Blender 4.x (Cycles).
blender -b -P cinematic.py -- scene.json -o out.mp4 [--still SEC] [--preview]
  [--samples N] [--scale PERCENT] [--frames-dir DIR (resume a stopped render)] [--save-blend FILE]"""
import bpy, argparse, json, math, os, random, shutil, subprocess, sys, tempfile
from mathutils import Vector

ap = argparse.ArgumentParser()
ap.add_argument("scene"); ap.add_argument("-o", "--out", default="cinematic.mp4")
ap.add_argument("--still", type=float); ap.add_argument("--preview", action="store_true")
ap.add_argument("--samples", type=int); ap.add_argument("--scale", type=int)
ap.add_argument("--frames-dir"); ap.add_argument("--save-blend")
args = ap.parse_args(sys.argv[sys.argv.index("--")+1:])
with open(args.scene, encoding="utf-8") as f: SC = json.load(f)
BASE = os.path.dirname(os.path.abspath(args.scene))
FPS, DUR = SC.get("fps", 30), SC["duration"]
N = int(FPS*DUR); RNG = random.Random(SC.get("seed", 1))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import camera, characters, compat, nature, temple as temples

bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene

# ---------- PBR materials with procedural colour, roughness and bump ----------
def mat(name, c1, c2=None, rough=.6, metal=0, scale=6, bump=.0, sss=0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*c1, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if sss:
        b.inputs["Subsurface Weight"].default_value = sss
        b.inputs["Subsurface Scale"].default_value = .06
    if c2 or bump or rough >= 0:
        tc = nt.nodes.new("ShaderNodeNewGeometry")
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = scale; noise.inputs["Detail"].default_value = 8
        nt.links.new(tc.outputs["Position"], noise.inputs["Vector"])
        if c2:
            ramp = nt.nodes.new("ShaderNodeValToRGB")
            e = ramp.color_ramp.elements
            e[0].position, e[0].color = .38, (*c1, 1); e[1].position, e[1].color = .62, (*c2, 1)
            nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
            nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
        if bump:
            bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump
            bp.inputs["Distance"].default_value = .15
            nt.links.new(noise.outputs["Fac"], bp.inputs["Height"])
            nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    # Subtle procedural roughness variation keeps surfaces from looking plastic.
    rough_noise = nt.nodes.new("ShaderNodeMapRange")
    rough_noise.inputs["From Min"].default_value = 0.0
    rough_noise.inputs["From Max"].default_value = 1.0
    rough_noise.inputs["To Min"].default_value = max(.04, rough * .72)
    rough_noise.inputs["To Max"].default_value = min(1.0, rough * 1.28)
    nt.links.new(noise.outputs["Fac"], rough_noise.inputs["Value"])
    nt.links.new(rough_noise.outputs["Result"], b.inputs["Roughness"])
    return m

def pbr_from_maps(spec):
    """Build a PBR material from optional BaseColor/Roughness/Metallic/Normal maps.
    Image paths are relative to the scene JSON file; scalar values are fallbacks.
    """
    name = spec["name"]
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*spec.get("base_color", (.5,.5,.5)), 1)
    bsdf.inputs["Roughness"].default_value = spec.get("roughness", .6)
    bsdf.inputs["Metallic"].default_value = spec.get("metallic", 0.0)
    def image_node(key, colorspace):
        path = spec.get(key)
        if not path: return None
        img = bpy.data.images.load(os.path.join(BASE, path), check_existing=True)
        img.colorspace_settings.name = colorspace
        node = nt.nodes.new("ShaderNodeTexImage"); node.image = img
        node.label = key
        if spec.get("replace"):             # world-space box mapping for built-in geometry
            node.projection = "BOX"; node.projection_blend = .2
            nt.links.new(mapping.outputs["Vector"], node.inputs["Vector"])
        return node
    if spec.get("replace"):
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        mapping = nt.nodes.new("ShaderNodeMapping")
        mapping.inputs["Scale"].default_value = [spec.get("texture_scale", .5)]*3
        nt.links.new(geo.outputs["Position"], mapping.inputs["Vector"])
    base = image_node("base_color_map", "sRGB")
    rough_map = image_node("roughness_map", "Non-Color")
    metal_map = image_node("metallic_map", "Non-Color")
    normal = image_node("normal_map", "Non-Color")
    if base: nt.links.new(base.outputs["Color"], bsdf.inputs["Base Color"])
    if rough_map: nt.links.new(rough_map.outputs["Color"], bsdf.inputs["Roughness"])
    if metal_map: nt.links.new(metal_map.outputs["Color"], bsdf.inputs["Metallic"])
    if normal:
        normal_node = nt.nodes.new("ShaderNodeNormalMap")
        normal_node.inputs["Strength"].default_value = spec.get("normal_strength", 1.0)
        nt.links.new(normal.outputs["Color"], normal_node.inputs["Color"])
        nt.links.new(normal_node.outputs["Normal"], bsdf.inputs["Normal"])
    return m

grass = mat("grass", (.05,.13,.02), (.17,.22,.04), .9, scale=1.5, bump=.8)
dirt  = mat("dirt", (.2,.11,.05), (.35,.22,.11), .85, scale=3, bump=.6)
stone = mat("stone", (.42,.25,.14), (.6,.42,.26), .75, scale=4, bump=.5)
bark  = mat("bark", (.07,.035,.015), (.17,.09,.04), .9, scale=12, bump=1)
leaf  = mat("leaf", (.035,.15,.02), (.14,.27,.04), .55, scale=4, bump=.7, sss=.15)
gold  = mat("gold", (1,.62,.13), rough=.22, metal=1)
water = mat("water", (.3,.42,.46), rough=.025, metal=1, scale=2.5, bump=.035)
cloth = mat("cloth", (.5,.02,.02), rough=.7, scale=90, bump=.3)
mote  = mat("mote", (1,.7,.25), rough=.3, metal=1)

def obj(name, m, loc=(0,0,0), scale=(1,1,1), rot=(0,0,0), smooth=True):
    o = bpy.context.object; o.name = name
    o.location, o.scale, o.rotation_euler = loc, scale, rot
    o.data.materials.append(m)
    if smooth:
        for p in o.data.polygons: p.use_smooth = True
    return o
def sphere(loc, r, m, scale=(1,1,1)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=32, ring_count=16); return obj("s", m, loc, scale)
def cyl(loc, r, h, m, r2=None, rot=(0,0,0)):
    # Keep the primitive's requested location: the previous version reset every
    # cylinder to the origin, which broke trees, temple columns, flags and limbs.
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=r, radius2=r if r2 is None else r2, depth=h)
    o = obj("c", m, loc=loc, rot=rot, smooth=False); return o
def cube(loc, size, m, bevel=.05):
    bpy.ops.mesh.primitive_cube_add(size=1); o = obj("b", m, loc, size, smooth=False)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    mod = o.modifiers.new("bevel", "BEVEL"); mod.width = bevel; mod.segments = 3
    return o

def blockwork(m, c1, c2, mortar, scale=1.6):
    """Procedural stone courses: Brick Texture for colour and recessed mortar joints."""
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(geo.outputs["Position"], sep.inputs[0])
    add = nt.nodes.new("ShaderNodeMath"); add.operation = "ADD"
    nt.links.new(sep.outputs["X"], add.inputs[0]); nt.links.new(sep.outputs["Y"], add.inputs[1])
    vec = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(add.outputs[0], vec.inputs["X"]); nt.links.new(sep.outputs["Z"], vec.inputs["Y"])
    brick = nt.nodes.new("ShaderNodeTexBrick")
    for key, v in (("Color1", (*c1, 1)), ("Color2", (*c2, 1)), ("Mortar", (*mortar, 1)),
                   ("Scale", scale), ("Mortar Size", .015), ("Row Height", .3), ("Brick Width", .7)):
        brick.inputs[key].default_value = v
    nt.links.new(vec.outputs[0], brick.inputs["Vector"])
    nt.links.new(brick.outputs["Color"], b.inputs["Base Color"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = .7
    bp.inputs["Distance"].default_value = .08; bp.invert = True
    nt.links.new(brick.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])

blockwork(stone, (.45,.27,.15), (.62,.44,.27), (.16,.1,.06))

# ---------- world ----------
def tree(x, y, s):
    cyl((x, y, 1.2*s), .22*s, 2.4*s, bark, .13*s)
    for _ in range(9):
        o = sphere((x+RNG.uniform(-.8,.8)*s, y+RNG.uniform(-.8,.8)*s, RNG.uniform(2.3,3.4)*s), RNG.uniform(.5,.8)*s, leaf)
        d = o.modifiers.new("d", "DISPLACE"); t = bpy.data.textures.new("n", "CLOUDS"); t.noise_scale = .25
        d.texture = t; d.strength = .3*s

def flag(x, y):
    cyl((x, y, 2), .05, 4, bark); bpy.ops.mesh.primitive_grid_add(x_subdivisions=16, y_subdivisions=8, size=1)
    o = obj("flag", cloth, (x+.55, y, 3.6), (1.1, .6, 1), (math.radians(90), 0, 0))
    base = [v.co.copy() for v in o.data.vertices]
    o.shape_key_add(name="rest")
    for k in range(4):                       # four wind poses, cycled for a waving cloth
        key = o.shape_key_add(name=f"wind{k}")
        for i, co in enumerate(base):
            key.data[i].co.z = math.sin((co.x+.5)*8 - k*math.pi/2) * .12 * (co.x+.5)
        for fr in range(1, N+1, 2):
            key.value = max(0, math.cos(fr/FPS*7 - k*math.pi/2)); key.keyframe_insert("value", frame=fr)

bpy.ops.mesh.primitive_plane_add(size=300); obj("ground", grass, smooth=False)
cube((0, 0, .01), (70, 3.2, .03), dirt)
cube((0, -7, .02), (16, 6.4, .02), water, .001)          # reflecting pond
for x in (-8.2, 8.2): cube((x, -7, .15), (.4, 6.8, .3), stone)
for y in (-10.4, -3.6): cube((0, y, .15), (16.8, .4, .3), stone)
def weathered(m):
    """Darker damp patches and fine pitting on top of the block courses."""
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    def noise(scale):
        n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = 9; nt.links.new(geo.outputs["Position"], n.inputs["Vector"]); return n
    stain = nt.nodes.new("ShaderNodeMapRange")
    for k, v in (("From Min", .42), ("From Max", .66), ("To Min", .55), ("To Max", 1.1)):
        stain.inputs[k].default_value = v
    nt.links.new(noise(.7).outputs["Fac"], stain.inputs["Value"])
    mul = nt.nodes.new("ShaderNodeVectorMath"); mul.operation = "SCALE"
    nt.links.new(b.inputs["Base Color"].links[0].from_socket, mul.inputs[0])
    nt.links.new(stain.outputs["Result"], mul.inputs["Scale"])
    nt.links.new(mul.outputs[0], b.inputs["Base Color"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = .5
    bp.inputs["Distance"].default_value = .04
    nt.links.new(noise(14).outputs["Fac"], bp.inputs["Height"])
    nt.links.new(b.inputs["Normal"].links[0].from_socket, bp.inputs["Normal"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])

weathered(stone)
for spot in ((0, 18, 1.35), (-17, 26, .9), (18, 24, .9)):
    temples.build(*spot, stone, bark, gold)
for x in (-9, -4, 4, 9): flag(x, 3)
for _ in range(SC.get("trees", 38)):
    x, y = RNG.uniform(-32, 32), RNG.uniform(-14, 34)
    if (abs(x) < 10 and y < 24) or abs(y) < 3: continue
    tree(x, y, RNG.uniform(.8, 1.4))
rock_mat = mat("rock", (.09,.08,.07), (.3,.25,.19), .85, scale=3.5, bump=.9)
blade_mats = [mat(f"blade{i}", c, rough=.6, sss=.1) for i, c in
              enumerate(((.045,.17,.015), (.1,.24,.025), (.2,.26,.04)))]
nature.grass(SC.get("grass", 14000), random.Random(SC.get("seed", 1)+1), blade_mats)
nature.rocks(SC.get("rocks", 320), random.Random(SC.get("seed", 1)+2), rock_mat)

# ---------- characters: jointed figures, or your own .glb models ----------
for i, a in enumerate(SC.get("characters", [])):
    characters.animate(characters.build(a, i, mat, gold), a, N, FPS)
for a in SC.get("models", []):
    before = set(bpy.data.objects)
    model_path = os.path.join(BASE, a["file"])
    ext = os.path.splitext(model_path)[1].lower()
    if ext in (".glb", ".gltf"):
        bpy.ops.import_scene.gltf(filepath=model_path)
    elif ext == ".fbx":
        bpy.ops.import_scene.fbx(filepath=model_path)
    else:
        sys.exit("model files must be .glb, .gltf or .fbx")
    root = bpy.data.objects.new("model", None); S.collection.objects.link(root)
    for o in set(bpy.data.objects) - before - {root}:
        if o.parent is None: o.parent = root
    root.scale = [a.get("scale", 1)]*3; characters.move(root, a, N, FPS)
    if a.get("loop", True):
        for o in set(bpy.data.objects) - before - {root}:
            for fc in compat.fcurves(o):
                if not any(m.type == "CYCLES" for m in fc.modifiers): fc.modifiers.new("CYCLES")

# Optional PBR texture sets can be assigned to imported/model objects by name prefix.
for spec in SC.get("pbr_materials", []):
    material = pbr_from_maps(spec)
    target, prefix = spec.get("replace"), spec.get("object_prefix")
    if not target and not prefix: sys.exit("pbr_materials needs 'replace' or 'object_prefix'")
    for ob in bpy.data.objects:
        if ob.type != "MESH": continue
        if target:
            for slot in ob.material_slots:
                if slot.material and slot.material.name == target: slot.material = material
        elif ob.name.startswith(prefix):
            ob.data.materials.clear(); ob.data.materials.append(material)

compat.occlude(SC)

# ---------- particles: drifting golden dust and petals ----------
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=.025); base = obj("mote", mote)
base.location = (0, 0, -5)
for i in range(SC.get("particles", 220)):
    o = base.copy(); S.collection.objects.link(o)
    p = Vector((RNG.uniform(-12,12), RNG.uniform(-10,8), RNG.uniform(.3,6))); ph = RNG.random()*6.3
    for f in list(range(1, N+1, 4)) + [N]:
        t = f/FPS
        o.location = p + Vector((t*.25 + math.sin(t+ph)*.2, 0, math.sin(t*.8+ph)*.3)); o.keyframe_insert("location", frame=f)

# ---------- golden hour: sky (or HDRI), soft-shadow sun, volumetric haze ----------
w = bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True
nt = w.node_tree; bg = nt.nodes["Background"]
if SC.get("hdri"):
    env = nt.nodes.new("ShaderNodeTexEnvironment"); env.image = bpy.data.images.load(os.path.join(BASE, SC["hdri"]))
    tc = nt.nodes.new("ShaderNodeTexCoord"); rot = nt.nodes.new("ShaderNodeMapping")
    rot.inputs["Rotation"].default_value.z = math.radians(SC.get("hdri_rotation", 0))
    nt.links.new(tc.outputs["Generated"], rot.inputs["Vector"])
    nt.links.new(rot.outputs["Vector"], env.inputs["Vector"])
    nt.links.new(env.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = SC.get("hdri_strength", 1.0)
else:
    sky = nt.nodes.new("ShaderNodeTexSky"); compat.sky(sky); sky.sun_disc = False
    sky.sun_elevation = math.radians(9); sky.sun_rotation = math.radians(-50)
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = .18
sun = bpy.data.lights.new("sun", "SUN"); sun.energy = SC.get("sun_energy", 4.5); sun.color = (1,.58,.28)
sun.angle = math.radians(SC.get("sun_softness", 3))          # larger angle = softer shadows
so = bpy.data.objects.new("sun", sun); S.collection.objects.link(so); so.rotation_euler = (math.radians(72), 0, math.radians(-50))

bpy.ops.mesh.primitive_cube_add(size=1); fog = bpy.context.object
fog.scale, fog.location = (110, 110, 16), (0, 8, 8)
fm = bpy.data.materials.new("fog"); fm.use_nodes = True; t = fm.node_tree
t.nodes.remove(t.nodes["Principled BSDF"])
vol = t.nodes.new("ShaderNodeVolumePrincipled")
vol.inputs["Density"].default_value = SC.get("fog", .006); vol.inputs["Anisotropy"].default_value = .5
vol.inputs["Color"].default_value = (1,.82,.62,1)
t.links.new(vol.outputs["Volume"], t.nodes["Material Output"].inputs["Volume"]); fog.data.materials.append(fm)

# ---------- drone camera: one move or a list of shots ----------
camera.build(SC, S, N, FPS, DUR)

# ---------- render, motion blur, tone mapping, bloom, grade ----------
W, H = SC.get("size", [1920, 1080])
S.render.engine = "CYCLES"; S.render.resolution_x, S.render.resolution_y = W, H
S.render.resolution_percentage = args.scale or (40 if args.preview else 100)
S.cycles.samples = args.samples or (24 if args.preview else SC.get("samples", 96))
# some Linux builds ship without the denoiser
try:
    import _cycles; S.cycles.use_denoising = bool(_cycles.with_openimagedenoise)
except (ImportError, AttributeError): S.cycles.use_denoising = False
S.cycles.volume_step_rate = SC.get("volume_step_rate", 4)
w.light_settings.distance = SC.get("ao_distance", .8)
# Cycles path tracing supplies physically based indirect light and reflections.
# Diagnostic passes for anyone who opens the saved .blend.
try:
    S.view_layers[0].use_pass_ambient_occlusion = SC.get("ao_pass", True)
    S.view_layers[0].use_pass_normal = SC.get("normal_pass", True)
except AttributeError:
    pass
S.render.use_motion_blur = SC.get("motion_blur", True); S.render.motion_blur_shutter = SC.get("motion_blur_shutter", .5)
S.render.motion_blur_position = "START"      # no smear across hard cuts between shots
S.render.fps = FPS; S.frame_start, S.frame_end = 1, N
prefs = bpy.context.preferences.addons["cycles"].preferences
for kind in ("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"):
    try:
        prefs.compute_device_type = kind; prefs.get_devices()
        gpus = [d for d in prefs.devices if d.type == kind]
    except Exception: continue
    if gpus:
        for d in prefs.devices: d.use = d.type == kind
        S.cycles.device = "GPU"; print("Rendering on GPU:", kind); break
views = [v.identifier for v in S.view_settings.bl_rna.properties["view_transform"].enum_items]
aces = SC.get("tonemap", "aces") == "aces" and not SC.get("view")
for name in (("Standard",) if aces else (SC.get("view"), "AgX", "Filmic")):
    try:
        if name: S.view_settings.view_transform = name; break
    except TypeError: pass
S.view_settings.exposure = SC.get("exposure", 0)
S.view_settings.gamma = SC.get("gamma", 1.0)

compat.composite(S, SC, aces)

S.render.image_settings.file_format = "PNG"
if args.save_blend:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(args.save_blend))
if args.still is not None:
    S.frame_set(max(1, min(N, int(args.still*FPS)+1)))
    S.render.filepath = os.path.abspath(args.out); bpy.ops.render.render(write_still=True)
else:
    if not shutil.which("ffmpeg"): sys.exit("ffmpeg not found")
    with tempfile.TemporaryDirectory() as tmp:
        d = os.path.abspath(args.frames_dir) if args.frames_dir else tmp
        os.makedirs(d, exist_ok=True)
        S.render.filepath = os.path.join(d, "f")
        S.render.use_overwrite = not args.frames_dir     # keep finished frames when resuming
        bpy.ops.render.render(animation=True)
        cmd = ["ffmpeg","-y","-loglevel","error","-framerate",str(FPS),"-i",os.path.join(d,"f%04d.png")]
        if SC.get("audio"): cmd += ["-i", os.path.join(BASE, SC["audio"]), "-af", "apad", "-c:a", "aac"]
        cmd += ["-t",str(DUR),"-vf","scale=trunc(iw/2)*2:trunc(ih/2)*2",
                "-c:v","libx264","-pix_fmt","yuv420p","-crf","18",os.path.abspath(args.out)]
        subprocess.run(cmd, check=True)
