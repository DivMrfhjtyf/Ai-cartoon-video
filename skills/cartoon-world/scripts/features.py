"""Reusable Blender (4.5 / 5.x, Cycles) building blocks. Import inside Blender or with `bpy`:
    sys.path.insert(0, "<skill>/scripts"); import features as fx
Every function adds to the current scene and returns the object (or material) it made."""
import math, random
import bpy
from mathutils import Matrix, Vector

def _link(ob):
    bpy.context.scene.collection.objects.link(ob); return ob

def _mesh(name, verts, faces, mat=None):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    if mat: me.materials.append(mat)
    return _link(bpy.data.objects.new(name, me))

def material(name, color, rough=.6, metal=0.0, emit=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    if emit:                                                   # emissive; pair with compositor bloom
        b.inputs["Emission Color"].default_value = (*color, 1)
        b.inputs["Emission Strength"].default_value = emit
    return m

def _noise(nt, scale):
    n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = scale
    g = nt.nodes.new("ShaderNodeNewGeometry"); nt.links.new(g.outputs["Position"], n.inputs["Vector"])
    return n

def displaced_ground(size=30, color=(.25,.15,.07), height=.5, scale=.35, cuts=120):
    """Ground with real displacement mapping (moves geometry, not just normals)."""
    m = material("displaced", color, .9); nt = m.node_tree
    d = nt.nodes.new("ShaderNodeDisplacement"); d.inputs["Scale"].default_value = height
    nt.links.new(_noise(nt, scale).outputs["Fac"], d.inputs["Height"])
    nt.links.new(d.outputs["Displacement"], nt.nodes["Material Output"].inputs["Displacement"])
    m.displacement_method = "BOTH"
    step = size/cuts
    verts = [(-size/2+i*step, -size/2+j*step, -height/2) for j in range(cuts+1) for i in range(cuts+1)]
    faces = [(a, a+1, a+cuts+2, a+cuts+1) for j in range(cuts) for a in range(j*(cuts+1), j*(cuts+1)+cuts)]
    return _mesh("ground", verts, faces, m)

def leaf_material(color=(.08,.28,.03)):
    """Alpha masking: a square card is cut to a leaf outline by a UV mask."""
    m = material("leafcard", color, .55); nt = m.node_tree
    uv = nt.nodes.new("ShaderNodeTexCoord")
    sub = nt.nodes.new("ShaderNodeVectorMath"); sub.operation = "SUBTRACT"; sub.inputs[1].default_value = (.5,.5,0)
    mul = nt.nodes.new("ShaderNodeVectorMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = (1.9,1,0)
    ln = nt.nodes.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"
    lt = nt.nodes.new("ShaderNodeMath"); lt.operation = "LESS_THAN"; lt.inputs[1].default_value = .48
    nt.links.new(uv.outputs["UV"], sub.inputs[0]); nt.links.new(sub.outputs[0], mul.inputs[0])
    nt.links.new(mul.outputs[0], ln.inputs[0]); nt.links.new(ln.outputs["Value"], lt.inputs[0])
    nt.links.new(lt.outputs[0], nt.nodes["Principled BSDF"].inputs["Alpha"])
    return m

def fractal_tree(loc, height=3.0, depth=5, seed=1):
    """Recursive branching tree with alpha-masked leaf cards."""
    rng = random.Random(seed); bark = material("bark", (.09,.045,.02), .9)
    verts, faces, lv, lf = [], [], [], []
    def branch(p, direction, length, radius, level):
        q = p + direction*length
        side = direction.orthogonal().normalized(); other = direction.cross(side)
        base = len(verts)
        for point, r in ((p, radius), (q, radius*.65)):
            verts.extend(point + (side*math.cos(k*math.tau/6) + other*math.sin(k*math.tau/6))*r for k in range(6))
        faces.extend((base+k, base+(k+1) % 6, base+6+(k+1) % 6, base+6+k) for k in range(6))
        if level <= 0:
            for _ in range(14):
                c = q + Vector((rng.uniform(-1,1), rng.uniform(-1,1), rng.uniform(-1,1)))*length*.6
                a = Vector((rng.uniform(-1,1), rng.uniform(-1,1), rng.uniform(-1,1))).normalized()*height*.05
                b = a.orthogonal().normalized()*height*.035
                i = len(lv); lv.extend((c-a-b, c+a-b, c+a+b, c-a+b)); lf.append((i, i+1, i+2, i+3))
            return
        for k in range(3):
            tilt = Matrix.Rotation(rng.uniform(.45,.8), 3, side)
            spin = Matrix.Rotation(k*math.tau/3 + rng.uniform(-.4,.4), 3, direction)
            branch(q, (spin @ tilt @ direction).normalized(), length*.75, radius*.6, level-1)
    branch(Vector(loc), Vector((0,0,1)), height*.38, height*.06, depth-1)
    trunk = _mesh("tree", verts, faces, bark)
    leaves = _mesh("leaves", lv, lf, leaf_material())
    uv = leaves.data.uv_layers.new()
    for poly in leaves.data.polygons:
        for li, co in zip(poly.loop_indices, ((0,0), (1,0), (1,1), (0,1))): uv.data[li].uv = co
    leaves.parent = trunk
    return trunk

def ocean(size=30, level=0.0, wave_scale=1.0, fps=30, frames=150, foam=True):
    """Wave physics (Blender Ocean modifier) with foam from wave crests and reflective water."""
    ob = _mesh("ocean", [(0,0,0)], []); mod = ob.modifiers.new("ocean", "OCEAN")
    mod.geometry_mode = "GENERATE"; mod.spatial_size = int(size); mod.resolution = 10
    mod.wave_scale = wave_scale; mod.use_foam = foam; mod.foam_layer_name = "foam"; mod.foam_coverage = .2
    m = material("water", (.01,.08,.1), .05); mod_mat = m.node_tree
    if foam:
        attr = mod_mat.nodes.new("ShaderNodeAttribute"); attr.attribute_name = "foam"
        mix = mod_mat.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"
        s = {i.identifier: i for i in mix.inputs}
        s["A_Color"].default_value = (.01,.08,.1,1); s["B_Color"].default_value = (.85,.9,.92,1)
        bsdf = mod_mat.nodes["Principled BSDF"]
        mod_mat.links.new(attr.outputs["Fac"], s["Factor_Float"])
        mod_mat.links.new(next(o for o in mix.outputs if o.identifier == "Result_Color"), bsdf.inputs["Base Color"])
    ob.data.materials.append(m); ob.location.z = level
    for f in (1, frames):
        mod.time = f/fps; mod.keyframe_insert("time", frame=f)
    return ob

def flow_map_water(loc, size=(4,12), direction=(0,-1), speed=1.5, fps=30, frames=150):
    """Flow-map style stream or waterfall: ripples and foam travel along `direction`."""
    w, h = size[0]/2, size[1]/2
    m = material("flow", (.04,.2,.25), .08); nt = m.node_tree; bsdf = nt.nodes["Principled BSDF"]
    n = _noise(nt, 1.6); g = n.inputs["Vector"].links[0].from_node
    add = nt.nodes.new("ShaderNodeVectorMath")
    nt.links.new(g.outputs["Position"], add.inputs[0]); nt.links.new(add.outputs[0], n.inputs["Vector"])
    for f in (1, frames):
        t = (f-1)/fps
        add.inputs[1].default_value = (-direction[0]*speed*t, -direction[1]*speed*t, 0)
        add.inputs[1].keyframe_insert("default_value", frame=f)
    ramp = nt.nodes.new("ShaderNodeValToRGB"); e = ramp.color_ramp.elements
    e[0].position, e[0].color = .5, (.04,.2,.25,1); e[1].position, e[1].color = .68, (.85,.92,.95,1)
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = .4
    nt.links.new(n.outputs["Fac"], ramp.inputs["Fac"]); nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(n.outputs["Fac"], bump.inputs["Height"]); nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    ob = _mesh("stream", [(-w,-h,0), (w,-h,0), (w,h,0), (-w,h,0)], [(0,1,2,3)], m); ob.location = loc
    return ob

def boat_hull(loc, length=4.0, width=1.4, depth=.8):
    """Custom hull built from cross sections."""
    ns, na, verts = 16, 10, []
    for i in range(ns+1):
        u = i/ns*2-1; taper = max(.04, 1-abs(u)**2.4)
        for k in range(na+1):
            a = math.pi*k/na
            verts.append((u*length/2, math.cos(a)*width/2*taper, -math.sin(a)*depth*taper**.6 + .18*u*u))
    faces = [(a, a+na+1, a+na+2, a+1) for i in range(ns) for a in range(i*(na+1), i*(na+1)+na)]
    ob = _mesh("hull", verts, faces, material("hullwood", (.2,.07,.02), .55))
    ob.modifiers.new("shell", "SOLIDIFY").thickness = .06; ob.location = loc
    return ob

def rigged_character(loc=(0,0,0), color=(.45,.03,.02)):
    """Armature-rigged figure (hips, spine, head, arms, legs). Returns the armature object."""
    arm = bpy.data.armatures.new("rig"); rig = _link(bpy.data.objects.new("rig", arm)); rig.location = loc
    bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode="EDIT")
    spec = [("hips",None,(0,0,.95),(0,0,1.15),.2), ("spine","hips",(0,0,1.15),(0,0,1.7),.24),
            ("head","spine",(0,0,1.75),(0,0,2.2),.22)]
    for s, x in (("L",-1), ("R",1)):
        spec += [("upperarm."+s,"spine",(x*.3,0,1.62),(x*.42,0,1.25),.09), ("forearm."+s,"upperarm."+s,(x*.42,0,1.25),(x*.5,0,.9),.075),
                 ("thigh."+s,"hips",(x*.15,0,.95),(x*.15,0,.5),.12), ("shin."+s,"thigh."+s,(x*.15,0,.5),(x*.15,0,.04),.095)]
    for name, parent, head, tail, _ in spec:
        b = arm.edit_bones.new(name); b.head, b.tail = head, tail
        if parent: b.parent = arm.edit_bones[parent]
    bpy.ops.object.mode_set(mode="OBJECT")
    cloth, skin = material("cloth", color, .7), material("skin", (.55,.27,.14), .5)
    for name, _, head, tail, r in spec:
        head, tail = Vector(head), Vector(tail); d = tail-head
        bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12)
        part = bpy.context.object; part.name = name+"_mesh"
        part.data.materials.append(skin if name == "head" or name.startswith("forearm") else cloth)
        world = Matrix.Translation(Vector(loc) + (head+tail)/2) @ d.to_track_quat("Z","Y").to_matrix().to_4x4() \
                @ Matrix.Diagonal((r, r, d.length/2+r*.35, 1))
        part.parent = rig; part.parent_type = "BONE"; part.parent_bone = name
        bpy.context.view_layer.update(); part.matrix_world = world
    return rig

def walk_cycle(rig, frames=150, fps=30, steps_per_second=1.8):
    """Keyframed walk in place (use load_mocap for captured motion)."""
    for name in ("thigh.L","thigh.R","shin.L","shin.R","upperarm.L","upperarm.R"):
        pb = rig.pose.bones[name]; pb.rotation_mode = "XYZ"
        side = 1 if name.endswith("L") else -1
        for f in range(1, frames+1):
            ph = f/fps*steps_per_second*math.pi*2/2
            s = math.sin(ph)*side
            pb.rotation_euler.x = s*.55 if name.startswith("thigh") else \
                -max(0, math.cos(ph)*side)*.8 if name.startswith("shin") else -s*.45
            pb.keyframe_insert("rotation_euler", frame=f)
    return rig

def load_mocap(path, scale=.01):
    """Import a BVH motion-capture file as an animated armature (Mixamo FBX: use import_model)."""
    bpy.ops.import_anim.bvh(filepath=path, global_scale=scale, rotate_mode="NATIVE")
    return bpy.context.object

def import_model(path, loc=(0,0,0), scale=1.0):
    """Load a licensed GLB/GLTF/FBX model or rigged character."""
    before = set(bpy.data.objects)
    if path.lower().endswith(".fbx"): bpy.ops.import_scene.fbx(filepath=path)
    else: bpy.ops.import_scene.gltf(filepath=path)
    root = _link(bpy.data.objects.new("model", None))
    for ob in set(bpy.data.objects) - before - {root}:
        if ob.parent is None: ob.parent = root
    root.location = loc; root.scale = (scale,)*3
    return root

def physics_drop(objects, ground, frames=90):
    """Rigid-body physics: `objects` fall and collide with `ground`. Step frames in order."""
    sc = bpy.context.scene
    if not sc.rigidbody_world: bpy.ops.rigidbody.world_add()
    sc.rigidbody_world.point_cache.frame_end = frames
    for ob, kind in [(ground, "PASSIVE")] + [(o, "ACTIVE") for o in objects]:
        bpy.context.view_layer.objects.active = ob; ob.select_set(True)
        bpy.ops.rigidbody.object_add(type=kind); ob.select_set(False)
    ground.rigid_body.collision_shape = "MESH"

def particles(center, count=150, radius=3.0, color=(1,.55,.15), emit=6.0, frames=150, fps=30, seed=3):
    """Rising glowing sparks or embers (keyframed, so it renders the same every time)."""
    rng = random.Random(seed); m = material("spark", color, .4, emit=emit)
    base = _mesh("spark", [(0,0,.07), (.06,0,-.035), (-.03,.052,-.035), (-.03,-.052,-.035)],
                 [(0,1,2), (0,2,3), (0,3,1), (1,3,2)], m)
    group = _link(bpy.data.objects.new("particles", None)); group.location = center
    for i in range(count):
        ob = base if i == 0 else _link(base.copy()); ob.parent = group
        x, y, ph = rng.uniform(-radius,radius), rng.uniform(-radius,radius), rng.random()
        for f in range(1, frames+1, 3):
            u = (ph + f/fps*.25) % 1
            ob.location = (x + math.sin(u*9+i)*.2, y, u*radius*1.3); ob.keyframe_insert("location", frame=f)
    return group

def sky(hdri=None, color=(.35,.22,.14), strength=1.0):
    """HDRI lighting when a .hdr/.exr is given, otherwise a flat warm sky."""
    w = bpy.data.worlds.new("sky"); bpy.context.scene.world = w; w.use_nodes = True
    bg = w.node_tree.nodes["Background"]; bg.inputs["Strength"].default_value = strength
    if hdri:
        env = w.node_tree.nodes.new("ShaderNodeTexEnvironment"); env.image = bpy.data.images.load(hdri)
        w.node_tree.links.new(env.outputs["Color"], bg.inputs["Color"])
    else: bg.inputs["Color"].default_value = (*color, 1)
    return w

def sun(energy=4.0, color=(1,.6,.3), softness_degrees=4.0, elevation=18, azimuth=-45):
    """Golden-hour sun; a wider angle gives softer shadows. Cycles traces contact shadows and AO."""
    light = bpy.data.lights.new("sun", "SUN"); light.energy = energy; light.color = color
    light.angle = math.radians(softness_degrees)
    ob = _link(bpy.data.objects.new("sun", light))
    ob.rotation_euler = (math.radians(90-elevation), 0, math.radians(azimuth))
    return ob

def volumetric_light(loc, target, energy=1500, density=.02, size=30):
    """Haze plus a spot light so visible light shafts appear."""
    light = bpy.data.lights.new("shaft", "SPOT"); light.energy = energy; light.color = (1,.75,.45)
    light.spot_size = math.radians(35); ob = _link(bpy.data.objects.new("shaft", light)); ob.location = loc
    ob.rotation_euler = (Vector(target)-Vector(loc)).to_track_quat("-Z","Y").to_euler()
    h = size/2
    v = [(x,y,z) for x in (-h,h) for y in (-h,h) for z in (0,12)]
    haze = _mesh("haze", v, [(0,1,3,2), (4,6,7,5), (0,4,5,1), (2,3,7,6), (0,2,6,4), (1,5,7,3)])
    m = bpy.data.materials.new("haze"); m.use_nodes = True; nt = m.node_tree
    nt.nodes.remove(nt.nodes["Principled BSDF"])
    vol = nt.nodes.new("ShaderNodeVolumePrincipled"); vol.inputs["Density"].default_value = density
    nt.links.new(vol.outputs["Volume"], nt.nodes["Material Output"].inputs["Volume"]); haze.data.materials.append(m)
    return ob

def drone_camera(keys, fps=30, lens=28, motion_blur=True):
    """Dynamic camera. keys = [(seconds, position, look_at, roll_degrees), ...]; roll 180 is upside down."""
    sc = bpy.context.scene
    cam = bpy.data.cameras.new("drone"); cam.lens = lens
    ob = _link(bpy.data.objects.new("drone", cam)); sc.camera = ob
    prev = None
    for sec, pos, target, roll in keys:
        q = (Vector(target)-Vector(pos)).to_track_quat("-Z","Y").to_matrix()
        e = (q @ Matrix.Rotation(math.radians(roll), 3, "Z")).to_euler("XYZ", prev) if prev else \
            (q @ Matrix.Rotation(math.radians(roll), 3, "Z")).to_euler("XYZ")
        prev = e; f = int(sec*fps)+1
        ob.location = pos; ob.rotation_euler = e
        ob.keyframe_insert("location", frame=f); ob.keyframe_insert("rotation_euler", frame=f)
    sc.render.use_motion_blur = motion_blur
    return ob
