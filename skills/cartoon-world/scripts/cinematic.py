"""Cinematic 3D renderer for Blender 4.5 and 5.x (Cycles).
blender -b -P cinematic.py -- scene.json -o out.mp4 [--still SEC] [--preview]
python cinematic.py scene.json -o out.mp4        (with `pip install bpy`)
Options: --quality draft|standard|high  --samples N  --size WxH  --frames DIR (resumable)"""
import bpy, argparse, json, math, os, random, shutil, subprocess, sys, tempfile
from mathutils import Vector

ap = argparse.ArgumentParser()
ap.add_argument("scene"); ap.add_argument("-o", "--out", default="cinematic.mp4")
ap.add_argument("--still", type=float); ap.add_argument("--preview", action="store_true")
ap.add_argument("--quality", choices=["draft", "standard", "high"])
ap.add_argument("--samples", type=int); ap.add_argument("--size", help="WIDTHxHEIGHT")
ap.add_argument("--frames", help="keep PNG frames here; rerun to resume")
args = ap.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else sys.argv[1:])
with open(args.scene, encoding="utf-8") as f: SC = json.load(f)
BASE = os.path.dirname(os.path.abspath(args.scene))
FPS, DUR = SC.get("fps", 30), SC["duration"]
N = int(FPS*DUR); RNG = random.Random(SC.get("seed", 1))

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
        return node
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
water = mat("water", (.015,.06,.08), rough=.04, metal=.7, scale=5, bump=.08)
fall  = mat("fall", (.35,.58,.68), (.85,.94,.97), rough=.15, scale=2.5, bump=.4)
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

# ---------- world ----------
def tree(x, y, s):
    cyl((x, y, 1.2*s), .22*s, 2.4*s, bark, .13*s)
    for _ in range(9):
        o = sphere((x+RNG.uniform(-.8,.8)*s, y+RNG.uniform(-.8,.8)*s, RNG.uniform(2.3,3.4)*s), RNG.uniform(.5,.8)*s, leaf)
        d = o.modifiers.new("d", "DISPLACE"); t = bpy.data.textures.new("n", "CLOUDS"); t.noise_scale = .25
        d.texture = t; d.strength = .3*s

def temple(x, y, s=1):
    for i, w in enumerate((6, 4.8, 3.7, 2.7, 1.8)):
        z = i*1.3*s
        cube((x, y, z+.55*s), (w*s, w*s*.7, 1.1*s), stone)
        cube((x, y, z+1.2*s), (w*s*1.12, w*s*.8, .2*s), stone)
        for k in range(-2, 3):
            cube((x+k*w*s*.19, y-w*s*.355, z+.5*s), (w*s*.07, .06, .7*s), bark)
    sphere((x, y, 7.1*s), .7*s, gold, (1,1,.8)); cyl((x, y, 8*s), .09*s, 1.2*s, gold, 0)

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
# Narrow waterfall curtains and splash pools flank the main temple approach.
for side in (-1, 1):
    wx = side * 9.2
    cube((wx, 13.5, 2.4), (.34, 5.2, 4.8), fall, .02)
    cube((wx, 13.5, .18), (3.0, 7.0, .26), water, .04)
    for j in range(12):
        sphere((wx+RNG.uniform(-.5,.5), RNG.uniform(10.5,16.5), RNG.uniform(.25,3.8)),
               RNG.uniform(.05,.14), fall, (1,1.6,2.4))
temple(0, 18, 1.4); temple(-17, 26); temple(18, 24)
for x in (-9, -4, 4, 9): flag(x, 3)
for _ in range(SC.get("trees", 38)):
    x, y = RNG.uniform(-32, 32), RNG.uniform(-14, 34)
    if (abs(x) < 10 and y < 24) or abs(y) < 3: continue
    tree(x, y, RNG.uniform(.8, 1.4))
for _ in range(120):
    x, y = RNG.uniform(-22, 22), RNG.uniform(-14, 14)
    if abs(y) < 2 or (abs(x) < 9 and -11 < y < -3): continue
    sphere((x, y, .05), RNG.uniform(.08, .3), stone if RNG.random() < .3 else leaf, (1.2, 1, .6))

# ---------- characters: placeholder figures, or your own .glb models ----------
def figure(color):
    skin = mat("skin", (.62,.3,.17), rough=.45, sss=.5)
    dress = mat("dress", color, rough=.65, scale=80, bump=.25)
    hair = mat("hair", (.012,.008,.008), rough=.35)
    root = bpy.data.objects.new("figure", None); S.collection.objects.link(root)
    parts = [cyl((-.15,0,.45), .1, .9, skin), cyl((.15,0,.45), .1, .9, skin),
             cyl((0,0,.8), .42, .8, dress, .24), cyl((0,0,1.42), .24, .55, skin, .34),
             cyl((0,0,1.2), .28, .12, gold), sphere((0,.05,2.08), .3, hair),
             sphere((0,-.04,2.02), .27, skin, (1,1,1.1)), cyl((0,0,2.45), .2, .35, gold, .03),
             sphere((-.1,-.29,2.06), .033, hair), sphere((.1,-.29,2.06), .033, hair)]
    for s in (-1, 1):
        arm = cyl((s*.43,0,1.33), .075, .72, skin, rot=(0, -s*.28, 0))
        hand = sphere((s*.53,0,.97), .085, skin)
        parts += [arm, hand]; root["arm%d" % (s > 0)] = [arm.name, hand.name]
    for p in parts: p.parent = root
    return root

def keys(o, a):
    x0, y0 = a.get("from", [0, 0]); x1, y1 = a.get("to", [x0, y0])
    walking = (x0, y0) != (x1, y1)
    for f in range(1, N+1):
        p = (f-1)/max(1, N-1)
        o.location = (x0+(x1-x0)*p, y0+(y1-y0)*p, abs(math.sin(f/FPS*7))*.07 if walking else 0)
        o.keyframe_insert("location", frame=f)
        if walking and "arm0" in o:          # swing legs and arms
            sw = math.sin(f/FPS*7)
            limbs = [(c, i) for i, c in enumerate(sorted((c for c in o.children if c.location.z < .5), key=lambda c: c.name))]
            for c, i in limbs:
                c.rotation_euler.x = sw*.45*(1 if i % 2 else -1); c.keyframe_insert("rotation_euler", frame=f)
            for side in (0, 1):
                for name in o["arm%d" % side]:
                    part = bpy.data.objects[name]
                    part.location.y = sw*.2*(1 if side else -1); part.keyframe_insert("location", frame=f)

for a in SC.get("characters", []):
    keys(figure(tuple(a.get("color", (.05,.12,.55)))), a)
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
    root.scale = [a.get("scale", 1)]*3; keys(root, a)

# Optional PBR texture sets can be assigned to imported/model objects by name prefix.
for spec in SC.get("pbr_materials", []):
    material = pbr_from_maps(spec)
    prefix = spec.get("object_prefix", "")
    for ob in bpy.data.objects:
        if ob.type == "MESH" and ob.name.startswith(prefix):
            ob.data.materials.clear(); ob.data.materials.append(material)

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
    nt.links.new(env.outputs["Color"], bg.inputs["Color"])
else:
    sky = nt.nodes.new("ShaderNodeTexSky"); sky.sun_disc = False
    kinds = [i.identifier for i in sky.bl_rna.properties["sky_type"].enum_items]
    sky.sky_type = "NISHITA" if "NISHITA" in kinds else "MULTIPLE_SCATTERING"
    sky.sun_elevation = math.radians(9); sky.sun_rotation = math.radians(-50)
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = .18
sun = bpy.data.lights.new("sun", "SUN"); sun.energy = 4.5; sun.color = (1,.58,.28); sun.angle = math.radians(3)
so = bpy.data.objects.new("sun", sun); S.collection.objects.link(so); so.rotation_euler = (math.radians(72), 0, math.radians(-50))

bpy.ops.mesh.primitive_cube_add(size=1); fog = bpy.context.object
fog.scale, fog.location = (110, 110, 16), (0, 8, 8)
fm = bpy.data.materials.new("fog"); fm.use_nodes = True; t = fm.node_tree
t.nodes.remove(t.nodes["Principled BSDF"])
vol = t.nodes.new("ShaderNodeVolumePrincipled")
vol.inputs["Density"].default_value = SC.get("fog", .006); vol.inputs["Anisotropy"].default_value = .5
vol.inputs["Color"].default_value = (1,.82,.62,1)
t.links.new(vol.outputs["Volume"], t.nodes["Material Output"].inputs["Volume"]); fog.data.materials.append(fm)

# ---------- drone camera ----------
def drone(kind, p):
    e = p*p*(3-2*p)
    if kind == "fpv":                       # low, fast weave towards the temple
        pos = Vector((math.sin(p*math.pi*2)*4, -22+30*e, 2.4+math.sin(p*math.pi)*2.5))
        return pos, Vector((math.sin(p*math.pi*2+.8)*2, pos.y+12, 3))
    if kind == "top_down":                  # overhead, descending and rotating
        a = math.radians(-90+50*e); h = 38-14*e
        return Vector((3*math.cos(a), 2+3*math.sin(a), h)), Vector((0, 4, 0))
    if kind == "spiral":                    # rising orbit
        a = math.radians(-140+120*e); r = 24-7*e
        return Vector((r*math.cos(a), 8+r*math.sin(a), 3+11*e)), Vector((0, 10, 3))
    if kind == "temple_reveal_orbit":
        # 0-42%: very wide aerial approach; 42-72%: descend and push in;
        # 72-100%: smooth orbit around the main entrance.
        if p < .42:
            q = (p/.42); q = q*q*(3-2*q)
            return Vector((-34+22*q, -42+22*q, 31-13*q)), Vector((0, 17, 3.5))
        if p < .72:
            q = (p-.42)/.30; q = q*q*(3-2*q)
            return Vector((-12+7*q, -20+7*q, 18-8*q)), Vector((0, 18, 4.2))
        q = (p-.72)/.28; q = q*q*(3-2*q)
        a = math.radians(-150+105*q)
        return Vector((15*math.cos(a), 18+15*math.sin(a), 7.5-1.0*q)), Vector((0, 18, 4.0))
    if kind == "orbit":
        a = math.radians(-125 + 70*e); return Vector((21*math.cos(a), 21*math.sin(a), 6.5)), Vector((0,2,2.8))
    if kind == "reveal":
        return Vector((0, -8-16*e, 1.6+10*e)), Vector((0, 1+9*e, 1.6+1.5*e))
    if kind == "flyover":
        return Vector((-14+22*e, -20+9*e, 11-3*e)), Vector((0, 8, 1.5))
    if kind == "follow":
        return Vector((-7+11*e, -9, 3)), Vector((-3+7*e, 0, 1.4))
    if kind == "push_in":
        return Vector((0, -20+9*e, 7-1.5*e)), Vector((0, 2, 2))
    if kind == "pull_out":
        return Vector((0, -11-13*e, 3+8*e)), Vector((0, 2, 2))
    if kind == "crane":
        return Vector((-11+8*e, -14+4*e, 3+12*e)), Vector((0, 5, 2))
    if kind == "tracking":
        return Vector((-12+18*e, -12, 4.5)), Vector((-4+8*e, 0, 1.6))
    sys.exit("drone must be fpv, top_down, spiral, temple_reveal_orbit, orbit, reveal, flyover, follow, push_in, pull_out, crane or tracking")
cam = bpy.data.cameras.new("cam"); cam.lens = SC.get("lens", 30)
if SC.get("dof", False):
    cam.dof.use_dof = True
    cam.dof.aperture_fstop = SC.get("f_stop", 2.8)
co = bpy.data.objects.new("cam", cam); S.collection.objects.link(co); S.camera = co
shots = SC.get("shots") or [{"drone": SC.get("drone", "orbit"), "seconds": DUR}]
def shot_at(t):                             # hard cut between consecutive drone shots
    start = 0.0
    for i, sh in enumerate(shots):
        if t < start + sh["seconds"] or i == len(shots)-1:
            return sh, min(1.0, max(0.0, (t-start)/sh["seconds"])), i
        start += sh["seconds"]
cuts = []
for f in range(1, N+1):
    sh, p, idx = shot_at((f-1)/FPS)
    if not cuts or cuts[-1][1] != idx: cuts.append((f, idx))
    pos, look = drone(sh["drone"], p)
    co.rotation_mode = "XYZ"
    co.location = pos; co.rotation_euler = (look-pos).to_track_quat("-Z", "Y").to_euler()
    co.keyframe_insert("location", frame=f); co.keyframe_insert("rotation_euler", frame=f)

# ---------- render, motion blur, tone mapping, bloom, grade ----------
W, H = map(int, args.size.lower().split("x")) if args.size else SC.get("size", [1920, 1080])
S.render.engine = "CYCLES"; S.render.resolution_x, S.render.resolution_y = W, H
S.render.resolution_percentage = 40 if args.preview else 100
S.cycles.samples = args.samples or {"draft": 16, "standard": 64, "high": 160}.get(args.quality) \
    or (24 if args.preview else SC.get("samples", 96))
S.render.use_persistent_data = True         # reuse the BVH between frames
# some Linux builds ship without the denoiser
try:
    import _cycles; S.cycles.use_denoising = bool(_cycles.with_openimagedenoise)
except (ImportError, AttributeError): S.cycles.use_denoising = False
S.cycles.volume_step_rate = SC.get("volume_step_rate", 4)
# Cycles path tracing supplies physically based indirect light and reflections.
# Enable useful diagnostic/compositing passes as well.
try:
    S.view_layers[0].use_pass_ambient_occlusion = SC.get("ao_pass", True)
    S.view_layers[0].use_pass_normal = SC.get("normal_pass", True)
except AttributeError:
    pass
S.render.use_motion_blur = SC.get("motion_blur", True); S.render.motion_blur_shutter = SC.get("motion_blur_shutter", .5)
if len(cuts) > 1: S.render.motion_blur_position = "START"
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

NEW_API = hasattr(S, "compositing_node_group")          # Blender 5.x
if NEW_API:
    nt = bpy.data.node_groups.new("post", "CompositorNodeTree"); S.compositing_node_group = nt
    nt.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
else:
    S.use_nodes = True; nt = S.node_tree; nt.nodes.clear()
rl = nt.nodes.new("CompositorNodeRLayers")
glare = nt.nodes.new("CompositorNodeGlare")
grade = nt.nodes.new("CompositorNodeColorBalance")
LIFT, GAMMA, GAIN = (.98,.99,1.03), (1.02,1,.98), (1.08,1.02,.94)
if NEW_API:
    glare.inputs["Type"].default_value = "Bloom"
    glare.inputs["Highlights Threshold"].default_value = 1.2
    glare.inputs["Strength"].default_value = SC.get("bloom", .35)
    for sock, v in (("Color Lift", LIFT), ("Color Gamma", GAMMA), ("Color Gain", GAIN)):
        grade.inputs[sock].default_value = (*v, 1)
    out = nt.nodes.new("NodeGroupOutput")
else:
    glare.glare_type = "FOG_GLOW"; glare.threshold = 1.2; glare.mix = -.6
    grade.lift, grade.gamma, grade.gain = LIFT, GAMMA, GAIN
    out = nt.nodes.new("CompositorNodeComposite")
nt.links.new(rl.outputs["Image"], glare.inputs["Image"])
nt.links.new(glare.outputs["Image"], grade.inputs["Image"])
def mix(op, a, b):
    if NEW_API:
        n = nt.nodes.new("ShaderNodeMix"); n.data_type = "RGBA"
        sockets = {i.identifier: i for i in n.inputs}
        sockets["Factor_Float"].default_value = 1.0
        pair = (sockets["A_Color"], sockets["B_Color"])
    else:
        n = nt.nodes.new("CompositorNodeMixRGB"); pair = (n.inputs[1], n.inputs[2])
    n.blend_type = op
    for sock, v in zip(pair, (a, b)):
        if isinstance(v, float): sock.default_value = (v, v, v, 1)
        else: nt.links.new(v, sock)
    return next(o for o in n.outputs if o.identifier == ("Result_Color" if NEW_API else "Image"))
col = grade.outputs["Image"]
if aces:                                     # ACES filmic curve (Narkowicz fit)
    x = mix("MULTIPLY", col, .8)
    top = mix("MULTIPLY", x, mix("ADD", mix("MULTIPLY", x, 2.51), .03))
    bottom = mix("ADD", mix("MULTIPLY", x, mix("ADD", mix("MULTIPLY", x, 2.43), .59)), .14)
    col = mix("DIVIDE", top, bottom)
nt.links.new(col, out.inputs["Image"])

S.render.image_settings.file_format = "PNG"
if args.still is not None:
    S.frame_set(max(1, min(N, int(args.still*FPS)+1)))
    S.render.filepath = os.path.abspath(args.out); bpy.ops.render.render(write_still=True)
else:
    if not shutil.which("ffmpeg"): sys.exit("ffmpeg not found")
    with tempfile.TemporaryDirectory() as tmp:
        frames = os.path.abspath(args.frames) if args.frames else tmp
        os.makedirs(frames, exist_ok=True)
        for f in range(1, N+1):
            path = os.path.join(frames, f"f{f:04d}.png")
            if os.path.exists(path): continue
            S.frame_set(f); S.render.filepath = path; bpy.ops.render.render(write_still=True)
            print(f"frame {f}/{N}", flush=True)
        cmd = ["ffmpeg","-y","-loglevel","error","-framerate",str(FPS),"-i",os.path.join(frames,"f%04d.png")]
        if SC.get("audio"): cmd += ["-i", os.path.join(BASE, SC["audio"]), "-af", "apad", "-c:a", "aac"]
        cmd += ["-t",str(DUR),"-c:v","libx264","-pix_fmt","yuv420p","-crf","18",os.path.abspath(args.out)]
        subprocess.run(cmd, check=True)
