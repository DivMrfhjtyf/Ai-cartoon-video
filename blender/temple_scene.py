"""
Cinematic Ancient Indian Jungle Temple
======================================
Blender 4.x scene generator. Run:
  blender -b --python blender/temple_scene.py
Optional environment variables:
  OUTPUT_DIR=/path/to/output
  RENDER=1
"""
import bpy, math, random, os
from mathutils import Vector

SEED = 42
random.seed(SEED)
OUTPUT_DIR = os.environ.get("OUTPUT_DIR", os.path.abspath("renders"))
DO_RENDER = os.environ.get("RENDER", "0") == "1"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Reset scene
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
for datablocks in (bpy.data.materials, bpy.data.curves, bpy.data.meshes, bpy.data.cameras, bpy.data.lights):
    pass
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.samples = 64
scene.cycles.use_denoising = True
scene.render.resolution_x = 3840
scene.render.resolution_y = 2160
scene.render.resolution_percentage = 100
scene.render.fps = 40
scene.render.image_settings.file_format = 'PNG'
scene.render.filepath = os.path.join(OUTPUT_DIR, "temple_")
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'AgX - Medium High Contrast'
scene.world.color = (0.035, 0.045, 0.055)

def principled(name, color, rough=0.8, metallic=0.0, noise_scale=5.0, bump=0.18):
    m = bpy.data.materials.new(name); m.diffuse_color = (*color, 1); m.use_nodes = True
    nt=m.node_tree; p=nt.nodes.get("Principled BSDF"); p.inputs["Base Color"].default_value=(*color,1)
    p.inputs["Roughness"].default_value=rough; p.inputs["Metallic"].default_value=metallic
    tex=nt.nodes.new("ShaderNodeTexNoise"); tex.inputs["Scale"].default_value=noise_scale
    tex.inputs["Detail"].default_value=5; tex.inputs["Roughness"].default_value=.72
    ramp=nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position=.18; ramp.color_ramp.elements[0].color=(*[c*.55 for c in color],1)
    ramp.color_ramp.elements[1].position=.82; ramp.color_ramp.elements[1].color=(*[min(1,c*1.35) for c in color],1)
    nt.links.new(tex.outputs["Fac"],ramp.inputs["Fac"]); nt.links.new(ramp.outputs["Color"],p.inputs["Base Color"])
    b=nt.nodes.new("ShaderNodeBump"); b.inputs["Strength"].default_value=bump; b.inputs["Distance"].default_value=.12
    nt.links.new(tex.outputs["Fac"],b.inputs["Height"]); nt.links.new(b.outputs["Normal"],p.inputs["Normal"])
    return m

stone=principled("Weathered laterite sandstone",(.34,.23,.14),.88,0,3.2,.28)
darkstone=principled("Dark temple stone",(.16,.14,.11),.92,0,6,.22)
moss=principled("Wet jungle moss",(.045,.105,.035),.95,0,8,.35)
leafmats=[principled("Leaf green %02d"%i,c,.72,0,7,.2) for i,c in enumerate([(.025,.12,.035),(.055,.2,.045),(.12,.25,.055),(.018,.075,.04)])]
bark=principled("Rough tree bark",(.12,.065,.03),.9,0,4,.32)
water=principled("Jungle water",(.035,.19,.2),.12,.18,2,.04)
groundmat=principled("Forest earth",(.07,.085,.035),.98,0,2,.3)

def cube(name, loc, scale, mat, bevel=.08):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc); o=bpy.context.object; o.name=name; o.dimensions=scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); o.data.materials.append(mat)
    if bevel:
        mod=o.modifiers.new("Worn softened edges","BEVEL"); mod.width=bevel; mod.segments=2
        o.modifiers.new("Weighted corner normals","WEIGHTED_NORMAL")
    return o

def ico(name, loc, scale, mat, subdivisions=2):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=subdivisions, radius=1, location=loc)
    o=bpy.context.object; o.name=name; o.scale=scale; o.data.materials.append(mat)
    for p in o.data.polygons: p.use_smooth=True
    return o

def cylinder(name, loc, radius, depth, mat, vertices=12):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=loc)
    o=bpy.context.object; o.name=name; o.data.materials.append(mat)
    bevel=o.modifiers.new("Eroded edges","BEVEL"); bevel.width=.06; bevel.segments=2
    o.modifiers.new("Weighted normals","WEIGHTED_NORMAL")
    return o

# Large uneven forest floor and winding watercourse
cube("Deep jungle terrain",(0,0,-.65),(48,48,1),groundmat,0)
for i in range(32):
    x=random.uniform(-22,22); y=random.uniform(-22,22)
    if abs(x)<8 and abs(y)<7: continue
    ico("Mossy boulder",(x,y,random.uniform(-.1,.35)),(random.uniform(.4,1.6),random.uniform(.4,1.4),random.uniform(.35,1.1)),moss if i%3 else darkstone,2)

# Temple plinth, hall and stepped tower
cube("Temple foundation",(0,1,.05),(11,8,.8),darkstone,.16)
cube("Upper plinth",(0,1,.55),(9.7,6.8,.42),stone,.12)
cube("Main sanctum",(0,1,2.15),(6.3,4.8,3.1),stone,.12)
cube("Shadowed entrance",(0,-1.43,1.75),(2.1,.12,2.25),darkstone,.03)
# Entrance frame and carved pilasters
for x in [-1.35,1.35]:
    cube("Carved doorway pillar",(x,-1.57,1.8),(.32,.38,2.65),darkstone,.05)
    for z in [.75,1.15,2.0,2.65]: cube("Pillar band",(x,-1.79,z),(.42,.08,.09),stone,.02)
cube("Door lintel",(0,-1.57,3.13),(3.15,.4,.34),darkstone,.05)
# Side columns / verandah
for x in [-4,-2.7,2.7,4]:
    cylinder("Temple verandah column",(x,-2.05,1.75),.22,2.7,stone,16)
    cylinder("Column capital",(x,-2.05,3.1),.38,.22,darkstone,12)
# Roof layers and shikhara tiers
cube("Roof cornice",(0,1,3.85),(7.3,5.7,.48),darkstone,.12)
for j in range(5):
    w=5.8-j*.83; d=4.3-j*.62
    cube("Stepped stone shikhara tier %d"%j,(0,1,4.25+j*.58),(w,d,.58),stone,.13)
cylinder("Temple crown base",(0,1,7.25),.62,.35,darkstone,12)
bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=.58, radius2=.08, depth=1.25, location=(0,1,8.0))
bpy.context.object.name="Stone temple finial"; bpy.context.object.data.materials.append(stone)
# Surface moss patches
for i in range(65):
    x=random.uniform(-5,5); y=random.choice([random.uniform(-1.1,-.7),random.uniform(2.7,3.2)])
    ico("Temple moss growth",(x,y,random.uniform(.9,3.8)),(random.uniform(.12,.45),.08,random.uniform(.08,.22)),moss,1)

# Trees: trunk, layered irregular canopy clusters
def make_tree(x,y,h):
    trunk=cylinder("Ancient jungle tree trunk",(x,y,h*.42),random.uniform(.22,.48),h*.84,bark,10)
    trunk.rotation_euler[0]=random.uniform(-.12,.12); trunk.rotation_euler[1]=random.uniform(-.12,.12)
    for k in range(random.randint(5,9)):
        a=random.random()*math.tau; r=random.uniform(.2,1.5)
        loc=(x+math.cos(a)*r,y+math.sin(a)*r,h*random.uniform(.72,1.05))
        ico("Dense tropical foliage",loc,(random.uniform(1.2,2.3),random.uniform(1.1,2.1),random.uniform(1.0,1.8)),random.choice(leafmats),2)
for i in range(95):
    a=random.random()*math.tau; r=random.uniform(10,23)
    make_tree(math.cos(a)*r,math.sin(a)*r,random.uniform(7,15))
# foreground framing trees
for x,y in [(-12,-7),(12,-8),(-10,9),(11,10)]:
    make_tree(x,y,random.uniform(12,16))

# Fern-like foliage accents and ground plants
for i in range(220):
    x=random.uniform(-13,13); y=random.uniform(-10,13)
    if abs(x)<5 and -2<y<5: continue
    ico("Broad-leaf understory",(x,y,.15),(random.uniform(.15,.45),random.uniform(.2,.55),random.uniform(.08,.2)),random.choice(leafmats),1)

# Waterfall streams and reflective pools
for side in [-1,1]:
    x=side*7.1
    cube("Waterfall sheet",(x,1,1.3),(.38,5.5,2.7),water,.05)
    cube("Pool beside temple",(x,1,-.08),(3.3,8,.18),water,.08)
    for i in range(14):
        ico("Foam and splash",(x+random.uniform(-.35,.35),random.uniform(-1.7,3.7),random.uniform(.05,2.5)),(.12,.2,random.uniform(.15,.5)),water,1)
# Small stream in foreground
cube("Foreground stream",(0,-8,-.08),(22,2.2,.12),water,.1)

# Mist volumes
for i in range(18):
    x=random.uniform(-15,15); y=random.uniform(-12,15); z=random.uniform(1,5)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=1, location=(x,y,z))
    o=bpy.context.object; o.name="Soft drifting jungle mist"; o.scale=(random.uniform(2,4),random.uniform(1,2),random.uniform(.35,.8))
    mat=bpy.data.materials.new("Mist volume"); mat.use_nodes=True
    nt=mat.node_tree; nt.nodes.clear(); out=nt.nodes.new("ShaderNodeOutputMaterial"); vol=nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Density"].default_value=.025; vol.inputs["Color"].default_value=(.55,.68,.58,1)
    nt.links.new(vol.outputs["Volume"],out.inputs["Volume"]); o.data.materials.append(mat)

# Sun and sky
world=bpy.data.worlds.new("Jungle golden hour world") if not bpy.data.worlds else bpy.data.worlds[0]
scene.world=world; world.use_nodes=True
bg=world.node_tree.nodes.get("Background"); bg.inputs["Color"].default_value=(.18,.25,.32,1); bg.inputs["Strength"].default_value=.35
bpy.ops.object.light_add(type='SUN', location=( -8,-5,14)); sun=bpy.context.object; sun.name="Golden-hour sun"
sun.data.energy=3.0; sun.data.angle=math.radians(18); sun.rotation_euler=(math.radians(28),math.radians(-22),math.radians(-28))
bpy.ops.object.light_add(type='AREA', location=(1,-10,8)); fill=bpy.context.object; fill.name="Warm temple entrance bounce"
fill.data.energy=1800; fill.data.shape='DISK'; fill.data.size=9; fill.data.color=(1.0,.68,.38); fill.rotation_euler=(math.radians(25),0,0)

# Camera path: high aerial approach, descend, then orbit around entrance.
bpy.ops.curve.primitive_bezier_circle_add(radius=13, location=(0,1,4.3))
path=bpy.context.object; path.name="Temple orbit path"; path.hide_render=True
cam_data=bpy.data.cameras.new("Cinematic drone camera"); cam=bpy.data.objects.new("Cinematic drone camera",cam_data); scene.collection.objects.link(cam); scene.camera=cam
cam_data.lens=32; cam_data.dof.use_dof=True; cam_data.dof.focus_object=None; cam_data.dof.aperture_fstop=8
def track(o, target):
    o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
# Keyframes for smooth aerial reveal and orbit-like finish
keys=[(1,(-24,-28,24),(0,1,3)),(100,(-12,-17,15),(0,1,3)),(200,(-7,-11,9),(0,1,3)),(300,(0,-13,6),(0,1,3)),(400,(9,-9,6),(0,1,3))]
for frame,loc,target in keys:
    cam.location=loc; track(cam,target); cam.keyframe_insert(data_path="location",frame=frame); cam.keyframe_insert(data_path="rotation_euler",frame=frame)
for fc in cam.animation_data.action.fcurves:
    for kp in fc.keyframe_points: kp.interpolation='BEZIER'
scene.frame_start=1; scene.frame_end=400
# Gentle environmental motion
for ob in [o for o in scene.objects if o.name.startswith("Dense tropical foliage")]:
    ob.rotation_euler[2]=random.uniform(-.08,.08); ob.keyframe_insert(data_path="rotation_euler",frame=1)
    ob.rotation_euler[2]+=random.uniform(-.08,.08); ob.keyframe_insert(data_path="rotation_euler",frame=400)
# Compositor bloom / glow
scene.use_nodes=True; nt=scene.node_tree; nt.nodes.clear()
rl=nt.nodes.new("CompositorNodeRLayers"); glare=nt.nodes.new("CompositorNodeGlare"); glare.glare_type='FOG_GLOW'; glare.threshold=1.4; glare.quality='HIGH'
comp=nt.nodes.new("CompositorNodeComposite"); nt.links.new(rl.outputs["Image"],glare.inputs["Image"]); nt.links.new(glare.outputs["Image"],comp.inputs["Image"])
scene.render.image_settings.color_mode='RGBA'
scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUTPUT_DIR,"ancient_jungle_temple.blend"))
if DO_RENDER:
    for frame in range(scene.frame_start,scene.frame_end+1):
        scene.frame_set(frame)
        scene.render.filepath=os.path.join(OUTPUT_DIR,"temple_%04d.png"%frame)
        bpy.ops.render.render(write_still=True)
print("Scene saved to", os.path.join(OUTPUT_DIR,"ancient_jungle_temple.blend"))
