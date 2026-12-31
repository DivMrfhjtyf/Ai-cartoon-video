#!/usr/bin/env python3
"""
Procedural five-zone open world for Blender 4.x.
Run:
  blender -b -P skills/cartoon-world/scripts/create_open_world.py
Optional preview render:
  blender -b -P skills/cartoon-world/scripts/create_open_world.py -- --render
Outputs: open_world_5_zones.blend and (with --render) open_world_preview.png
"""
import bpy, math, random, sys, os
from mathutils import Vector
from math import sin, cos, pi
random.seed(23)

OUT = os.path.abspath("open_world_5_zones.blend")
RENDER = "--render" in sys.argv

bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

def mat(name, color, rough=0.8, metallic=0.0):
    m = bpy.data.materials.new(name); m.diffuse_color = (*color, 1)
    m.use_nodes = True
    p = m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metallic
    return m

grass = mat("Meadow grass", (0.12,0.28,0.10))
rock = mat("Mountain stone", (0.25,0.29,0.32))
snow = mat("Snow caps", (0.82,0.88,0.92))
trunk = mat("Tree bark", (0.19,0.09,0.035))
leaf = mat("Forest green", (0.035,0.22,0.075))
leaf2 = mat("Pine green", (0.07,0.30,0.12))
roadmat = mat("Asphalt", (0.045,0.055,0.065), 0.95)
line = mat("Road markings", (0.95,0.85,0.55))
wall = mat("Warm building plaster", (0.72,0.48,0.29))
roof = mat("Terracotta roof", (0.28,0.075,0.045))
glass = mat("Blue glass", (0.08,0.28,0.42), 0.22, 0.25)
rubber = mat("Tyres", (0.012,0.014,0.018))
carpaint = [mat("Car red",(0.65,0.035,0.025),0.25), mat("Car blue",(0.025,0.15,0.55),0.25), mat("Car yellow",(0.9,0.48,0.025),0.25)]

def cube(name, loc, scale, material, bevel=0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o=bpy.context.object; o.name=name; o.dimensions=scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(material)
    if bevel:
        mod=o.modifiers.new("Soft edges","BEVEL"); mod.width=bevel; mod.segments=2
        o.modifiers.new("Weighted corner normals","WEIGHTED_NORMAL")
    return o

def uv(name, loc, scale, material, seg=12, rings=8):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=rings, radius=1, location=loc)
    o=bpy.context.object; o.name=name; o.scale=scale; o.data.materials.append(material)
    return o

def cone(name, loc, radius, depth, material, vertices=8):
    bpy.ops.mesh.primitive_cone_add(vertices=vertices, radius1=radius, radius2=0, depth=depth, location=loc)
    o=bpy.context.object; o.name=name; o.data.materials.append(material); return o

# Large rolling terrain with a gentle procedural height profile.
N=100; size=180
verts=[]; faces=[]
for j in range(N+1):
    y=(j/N-0.5)*size
    for i in range(N+1):
        x=(i/N-0.5)*size
        h=0.7*sin(x*0.055)*cos(y*0.05)+0.35*sin(y*0.11+x*0.04)
        # mountain-side rise at the far north
        h += max(0, (y-42)/20)*1.8
        verts.append((x,y,h))
for j in range(N):
    for i in range(N):
        a=j*(N+1)+i; faces.append((a,a+1,a+N+2,a+N+1))
mesh=bpy.data.meshes.new("Sculpted terrain mesh"); mesh.from_pydata(verts,[],faces); mesh.materials.append(grass)
terrain=bpy.data.objects.new("OPEN WORLD - rolling terrain",mesh); bpy.context.collection.objects.link(terrain)
for p in mesh.polygons: p.use_smooth=True
sub=terrain.modifiers.new("Terrain smoothing","SUBSURF"); sub.levels=1

# Zone 1: mountain range in the north.
for x,y,r,h in [(-65,65,13,30),(-42,72,17,39),(-12,68,14,32),(18,76,18,43),(48,67,15,34),(70,78,18,40)]:
    cone("Mountain peak", (x,y,h/2-1), r, h, rock, 7)
    cone("Snow summit", (x,y+h*0.10,h*0.78), r*0.40, h*0.32, snow, 7)

# Zone 2: forest belt, clustered trees.
def tree(x,y,pine=False):
    z=0.7*sin(x*0.055)*cos(y*0.05)+0.35*sin(y*0.11+x*0.04)
    bpy.ops.mesh.primitive_cylinder_add(vertices=7, radius=0.28, depth=2.4, location=(x,y,z+1.2))
    t=bpy.context.object; t.name="Tree trunk"; t.data.materials.append(trunk)
    if pine:
        for k in range(3):
            cone("Pine foliage",(x,y,z+2.0+k*0.75),1.5-k*0.25,2.3,leaf2,7)
    else:
        uv("Leaf canopy",(x,y,z+3.0),(1.5,1.35,1.7),leaf)
        uv("Leaf cluster",(x+0.8,y,z+2.8),(1.0,1.0,1.2),leaf2)
for _ in range(180):
    x=random.uniform(-78,78); y=random.uniform(-32,38)
    if abs(x)<13 and -80<y<55: continue
    tree(x,y,random.random()<0.35)

# Roads: broad main highway plus two branches.
cube("Main highway",(0,-15,0.10),(150,9,0.28),roadmat)
cube("Village road",(-35,12,0.12),(9,65,0.28),roadmat)
cube("City road",(43,5,0.12),(9,65,0.28),roadmat)
for x in range(-70,75,8): cube("Dashed centre line",(x,-15,0.27),(4,0.22,0.035),line)
for y in range(-15,44,8):
    cube("Village road dash",(-35,y,0.29),(0.22,4,0.035),line)
    cube("City road dash",(43,y,0.29),(0.22,4,0.035),line)

# Zone 3: village houses.
def house(x,y,w=6):
    z=0.8
    cube("Village house",(x,y,z+2),(w,w*0.8,4),wall,0.12)
    # pitched roof as two sloped roof slabs
    for side in (-1,1):
        o=cube("Terracotta roof",(x+side*w*0.24,y,z+4.35),(w*0.58,w*0.95,0.35),roof,0.06)
        o.rotation_euler[1]=side*math.radians(28)
    cube("Front door",(x,y-w*0.405,z+1.15),(1.15,0.12,2.3),trunk,0.04)
    for dx in (-1.8,1.8):
        cube("Window",(x+dx,y-w*0.42,z+2.5),(1.0,0.12,1.0),glass,0.03)
for x,y in [(-55,5),(-55,25),(-22,22),(-22,42),(-48,48),(-8,30)]:
    house(x,y,random.uniform(5,7))

# Zone 4: small city block with taller buildings.
for x,y,w,h in [(32,24,8,13),(52,28,9,19),(65,15,8,11),(30,45,10,16),(57,48,9,22)]:
    cube("City building",(x,y,h/2),(w,w*0.85,h),wall,0.12)
    for floor in range(1,int(h//3)+1):
        for dx in (-w*0.25,w*0.25):
            cube("Building window",(x+dx,y-w*0.43,floor*2.5),(1.3,0.12,1.25),glass,0.04)

# Zone 5: cars on the highway, with simple looping motion.
def make_car(x,y,idx):
    body=cube("Car body",(x,y,1.0),(4.2,2.0,0.85),carpaint[idx%3],0.22)
    cabin=cube("Car cabin",(x,y,1.72),(2.25,1.65,0.8),glass,0.18)
    wheels=[]
    for dx in (-1.35,1.35):
        for dy in (-1.05,1.05):
            w=uv("Car wheel",(x+dx,y+dy,0.65),(0.48,0.22,0.48),rubber,12,8); wheels.append(w)
    for obj in [cabin]+wheels: obj.parent=body; obj.matrix_parent_inverse=body.matrix_world.inverted()
    body.keyframe_insert(data_path="location",frame=1)
    body.location.x=x+28
    body.keyframe_insert(data_path="location",frame=240)
    return body
for i,x in enumerate((-45,-5,35)):
    make_car(x,-15, i)

# Lighting, sky, camera.
world=bpy.context.scene.world or bpy.data.worlds.new("Open world sky")
bpy.context.scene.world=world; world.use_nodes=True
world.node_tree.nodes["Background"].inputs[0].default_value=(0.20,0.31,0.48,1)
world.node_tree.nodes["Background"].inputs[1].default_value=0.7
bpy.ops.object.light_add(type='SUN', location=(0,-20,55))
sun=bpy.context.object; sun.name="Golden hour sun"; sun.data.energy=3.0
sun.rotation_euler=(math.radians(25),math.radians(-20),math.radians(-25))
bpy.ops.object.camera_add(location=(115,-145,105))
cam=bpy.context.object; cam.name="Open world overview camera"
direction=Vector((0,12,4))-cam.location
cam.rotation_euler=direction.to_track_quat('-Z','Y').to_euler()
cam.data.lens=34; bpy.context.scene.camera=cam

scene=bpy.context.scene
scene.frame_start=1; scene.frame_end=240; scene.render.fps=40
scene.render.engine='CYCLES'
scene.cycles.samples=32
scene.render.resolution_x=1920; scene.render.resolution_y=1080; scene.render.resolution_percentage=100
scene.view_settings.view_transform='AgX'
scene.render.image_settings.file_format='PNG'
scene.render.filepath=os.path.abspath("open_world_preview.png")
scene.camera.data.dof.use_dof=False
bpy.ops.wm.save_as_mainfile(filepath=OUT)
if RENDER:
    bpy.ops.render.render(write_still=True)
print("Saved:",OUT)
