"""Create five original stylized 3D cartoon characters in Blender.

Run:
  blender -b -P create_five_characters.py -- --out-dir ./character_output

Creates one .blend scene and five individual .glb files.
Requires Blender 4.x with the glTF 2.0 exporter.
"""
import bpy
import math
import os
import sys
import argparse
from mathutils import Vector

def arguments():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--out-dir", default="character_output")
    p.add_argument("--render-preview", action="store_true")
    return p.parse_args(argv)

def material(name, color, roughness=0.62, metallic=0.0, subsurface=0.0):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    bs = m.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = (*color, 1)
    bs.inputs["Roughness"].default_value = roughness
    bs.inputs["Metallic"].default_value = metallic
    if "Subsurface Weight" in bs.inputs:
        bs.inputs["Subsurface Weight"].default_value = subsurface
    return m

def smooth(obj):
    if obj.type == "MESH":
        for face in obj.data.polygons:
            face.use_smooth = True
    return obj

def uv(name, loc, scale, mat, parent=None, segments=32, rings=20):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=rings, radius=1, location=loc)
    o = bpy.context.object
    o.name = name
    o.scale = scale
    o.data.materials.append(mat)
    if parent:
        o.parent = parent
    return smooth(o)

def cone(name, loc, radius1, radius2, depth, mat, parent=None):
    bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=radius1, radius2=radius2, depth=depth, location=loc)
    o = bpy.context.object
    o.name = name
    o.data.materials.append(mat)
    if parent:
        o.parent = parent
    bevel = o.modifiers.new("Soft rounded edges", "BEVEL")
    bevel.width = min(0.09, depth * 0.12)
    bevel.segments = 3
    o.modifiers.new("Weighted corner normals", "WEIGHTED_NORMAL")
    return o

def cube(name, loc, scale, mat, parent=None, bevel=0.12):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.name = name
    o.dimensions = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(mat)
    if parent:
        o.parent = parent
    if bevel:
        b = o.modifiers.new("Rounded tailoring", "BEVEL")
        b.width = bevel
        b.segments = 4
        o.modifiers.new("Weighted normals", "WEIGHTED_NORMAL")
    return o

def cylinder(name, loc, radius, depth, mat, parent=None, rotation=(0,0,0)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=radius, depth=depth, location=loc, rotation=rotation)
    o = bpy.context.object
    o.name = name
    o.data.materials.append(mat)
    if parent:
        o.parent = parent
    b = o.modifiers.new("Rounded edges", "BEVEL")
    b.width = min(0.06, radius * .25)
    b.segments = 3
    o.modifiers.new("Weighted normals", "WEIGHTED_NORMAL")
    return o

def make_character(label, x, palette, hair_style, accessory):
    skin_c, hair_c, outfit_c, trim_c, shoe_c = palette
    skin = material(label+" | warm skin", skin_c, .48, subsurface=.08)
    hair = material(label+" | hair", hair_c, .34)
    outfit = material(label+" | clothing", outfit_c, .7)
    trim = material(label+" | clothing accents", trim_c, .42, .08)
    shoes = material(label+" | shoes", shoe_c, .55)
    white = material(label+" | eye whites", (.96,.94,.87), .3)
    iris = material(label+" | irises", (.12,.32,.42), .28)
    dark = material(label+" | pupils and brows", (.025,.018,.02), .4)
    blush = material(label+" | blush", (.85,.27,.24), .7)
    mouth = material(label+" | mouth", (.22,.035,.045), .5)

    root = bpy.data.objects.new(label+"_ROOT", None)
    bpy.context.collection.objects.link(root)
    root.location = (x, 0, 0)

    # Feet and short legs
    for side, sx in (("L",-.19),("R",.19)):
        cylinder(label+"_"+side+"_leg", (x+sx,0,.47), .105,.66, skin, root)
        uv(label+"_"+side+"_shoe", (x+sx,-.10,.13), (.18,.29,.13), shoes, root)
        uv(label+"_"+side+"_sock", (x+sx,-.005,.30), (.105,.11,.13), trim, root)

    # Rounded torso, collar, and outfit details
    uv(label+"_torso", (x,0,1.12), (.43,.28,.59), outfit, root)
    uv(label+"_collar", (x, -.015,1.62), (.22,.22,.10), trim, root)
    cube(label+"_belt", (x,-.005,.91), (.65,.34,.10), trim, root, .04)
    for z in (1.18,1.36):
        uv(label+"_button", (x,-.286,z), (.035,.018,.035), trim, root, 16, 10)

    # Neck and oversized friendly head
    cylinder(label+"_neck", (x,0,1.72), .13,.25, skin, root)
    uv(label+"_head", (x,-.015,2.08), (.49,.39,.53), skin, root, 48, 32)
    # Ears
    for sx in (-1,1):
        uv(label+"_ear", (x+sx*.48,-.015,2.08), (.12,.105,.16), skin, root)
    # Eyes, iris highlights, brows
    for sx in (-1,1):
        uv(label+"_eye_white", (x+sx*.19,-.365,2.16), (.115,.055,.145), white, root)
        uv(label+"_iris", (x+sx*.19,-.414,2.155), (.060,.025,.080), iris, root)
        uv(label+"_pupil", (x+sx*.19,-.435,2.155), (.030,.014,.045), dark, root)
        uv(label+"_eye_glint", (x+sx*.17,-.448,2.19), (.018,.010,.022), white, root, 16, 10)
        brow = uv(label+"_eyebrow", (x+sx*.19,-.37,2.34), (.12,.035,.035), hair, root)
        brow.rotation_euler[1] = sx * -.12
        uv(label+"_cheek", (x+sx*.32,-.345,1.99), (.075,.025,.045), blush, root)
    uv(label+"_nose", (x,-.405,2.055), (.055,.055,.075), skin, root)
    # Friendly curved-smile approximation
    uv(label+"_smile", (x,-.383,1.94), (.105,.025,.028), mouth, root)

    # Hair cap and style-specific locks
    uv(label+"_hair_cap", (x,.015,2.43), (.50,.39,.30), hair, root)
    if hair_style == "spikes":
        for i in range(5):
            uv(label+"_spike", (x-.30+i*.15,-.015,2.63+(i%2)*.08), (.13,.14,.22), hair, root).rotation_euler[1] = -.35
    elif hair_style == "bob":
        for sx in (-1,1):
            uv(label+"_bob_lock", (x+sx*.39,-.005,2.20), (.16,.25,.34), hair, root)
        uv(label+"_fringe", (x,-.31,2.48), (.36,.13,.16), hair, root)
    elif hair_style == "ponytail":
        uv(label+"_ponytail", (x,.34,2.30), (.20,.22,.40), hair, root)
        uv(label+"_fringe", (x-.12,-.32,2.48), (.30,.12,.16), hair, root)
    elif hair_style == "curly":
        for i in range(9):
            a = i*math.tau/9
            uv(label+"_curl", (x+math.cos(a)*.37,.0+math.sin(a)*.25,2.43), (.15,.15,.16), hair, root)
    else:
        uv(label+"_side_part", (x-.24,-.28,2.48), (.23,.12,.13), hair, root)

    # Arms and hands
    for sx in (-1,1):
        arm = uv(label+"_upper_arm", (x+sx*.48,0,1.25), (.15,.17,.35), outfit, root)
        arm.rotation_euler[1] = sx*-.18
        uv(label+"_cuff", (x+sx*.55,-.015,1.02), (.14,.15,.09), trim, root)
        uv(label+"_hand", (x+sx*.57,-.02,.91), (.12,.12,.14), skin, root)

    # Character-specific accessory
    if accessory == "bow":
        uv(label+"_hair_bow", (x+.35,-.30,2.53), (.13,.06,.10), trim, root)
    elif accessory == "cap":
        uv(label+"_cap", (x,-.02,2.62), (.48,.40,.13), trim, root)
        cube(label+"_cap_brim", (x,-.36,2.58), (.65,.30,.07), trim, root, .04)
    elif accessory == "scarf":
        uv(label+"_scarf", (x,-.02,1.60), (.32,.28,.12), trim, root)
        cube(label+"_scarf_tail", (x+.20,-.20,1.38), (.13,.10,.38), trim, root, .04)
    elif accessory == "glasses":
        for sx in (-1,1):
            uv(label+"_glasses_frame", (x+sx*.19,-.425,2.16), (.145,.035,.17), trim, root, 32, 16)
    elif accessory == "apron":
        cube(label+"_apron", (x,-.285,1.12), (.43,.06,.48), trim, root, .05)

    # Simple gentle idle/walk-ready motion on the root, useful as a rig-free preview.
    root.location.x = x
    root.keyframe_insert(data_path="location", frame=1)
    root.location.z = .035
    root.keyframe_insert(data_path="location", frame=12)
    root.location.z = 0
    root.keyframe_insert(data_path="location", frame=24)
    if root.animation_data and root.animation_data.action:
        for fc in root.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = "SINE"
        root.animation_data.action.name = label+"_gentle_idle"
    return root

def main():
    args = arguments()
    out = os.path.abspath(args.out_dir)
    os.makedirs(out, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)

    designs = [
        ("Milo_Boy", (-5.0,0,0), ((.72,.40,.25),(.035,.018,.012),(.12,.38,.78),(.96,.68,.16),(.10,.12,.18)), "spikes", "cap"),
        ("Mira_Girl", (-2.5,0,0), ((.78,.48,.34),(.12,.035,.025),(.55,.10,.52),(1.0,.72,.20),(.92,.22,.42)), "ponytail", "bow"),
        ("Arjun_Explorer", (0,0,0), ((.55,.30,.18),(.045,.025,.012),(.12,.42,.25),(.92,.55,.12),(.22,.12,.07)), "side", "scarf"),
        ("Tara_Artist", (2.5,0,0), ((.88,.58,.42),(.08,.025,.06),(.10,.58,.68),(.98,.82,.28),(.20,.12,.20)), "curly", "glasses"),
        ("Chef_Ravi", (5.0,0,0), ((.68,.38,.24),(.08,.035,.02),(.88,.86,.76),(.82,.12,.10),(.18,.15,.13)), "bob", "apron"),
    ]
    roots = []
    for name, loc, palette, hair, accessory in designs:
        roots.append(make_character(name, loc[0], palette, hair, accessory))

    # Studio ground and lighting for a useful open-and-render preview.
    floor = material("Studio floor", (.075,.095,.13), .82)
    cube("Display plinth", (0,0,-.18), (13.5,2.2,.25), floor, None, .10)
    world = bpy.data.worlds.new("Soft studio world")
    bpy.context.scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (.18,.22,.30,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = .45
    for name, loc, power, size in (
        ("Key softbox", (0,-7,8), 1500, 7),
        ("Fill softbox", (7,-1,5), 900, 6),
        ("Rim softbox", (-6,4,6), 1800, 5),
    ):
        data = bpy.data.lights.new(name, "AREA")
        data.energy = power
        data.shape = "DISK"
        data.size = size
        ob = bpy.data.objects.new(name, data)
        bpy.context.collection.objects.link(ob)
        ob.location = loc
        ob.rotation_euler = (Vector((0,0,1.2))-ob.location).to_track_quat("-Z","Y").to_euler()

    camera_data = bpy.data.cameras.new("Character lineup camera")
    camera = bpy.data.objects.new("Character lineup camera", camera_data)
    bpy.context.collection.objects.link(camera)
    camera.location = (0,-16,5.3)
    camera.rotation_euler = (Vector((0,0,1.2))-camera.location).to_track_quat("-Z","Y").to_euler()
    camera_data.lens = 48
    scene = bpy.context.scene
    scene.camera = camera
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 32
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"
    scene.frame_start, scene.frame_end = 1, 24
    scene.render.fps = 24
    scene.render.filepath = os.path.join(out, "five_character_preview.png")

    # Save combined project, then export each character as an independent GLB.
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, "five_cartoon_characters.blend"))
    for root in roots:
        bpy.ops.object.select_all(action="DESELECT")
        selected = [root] + [o for o in bpy.context.scene.objects if o.parent == root]
        for o in selected:
            o.select_set(True)
        bpy.context.view_layer.objects.active = root
        path = os.path.join(out, root.name.replace("_ROOT","").lower()+".glb")
        bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True)
        print("Exported:", path)

    if args.render_preview:
        scene.frame_set(1)
        bpy.ops.render.render(write_still=True)
        print("Preview:", scene.render.filepath)
    print("Created five original stylized cartoon characters in:", out)

if __name__ == "__main__":
    main()
