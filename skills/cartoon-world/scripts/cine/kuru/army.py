"""Soldiers, elephants and army banners. Copies share mesh data, so crowds stay cheap."""
import bmesh, math, random
from mathutils import Matrix
from cine.kuru.common import *
from cine.kuru import chariot


def low(bm, kind, center, size, mi, axis=None):
    """Like engine.add_part, with few faces (for crowds)."""
    before = set(bm.faces)
    if kind == "sphere":
        verts = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=.5)["verts"]
    elif kind == "box":
        verts = bmesh.ops.create_cube(bm, size=1)["verts"]
    else:
        verts = bmesh.ops.create_cone(bm, cap_ends=True, segments=7, radius1=size[0] / 2,
                                      radius2=size[1] / 2, depth=size[2])["verts"]
    if kind != "cone":
        bmesh.ops.scale(bm, vec=size, verts=verts)
    rot = V((0, 0, 1)).rotation_difference(V(axis).normalized()).to_matrix() if axis else Matrix.Identity(3)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(center) @ rot.to_4x4(), verts=verts)
    for face in set(bm.faces) - before:
        face.material_index = mi


def soldier_mesh(name, cloth, variant):
    """One joined mesh: a foot soldier about 1.75 m facing +X with spear or sword and a shield."""
    rnd = random.Random(variant)
    skin = mat(f"s_skin{variant}", ((.42, .2, .09), (.3, .14, .06), (.5, .27, .13))[variant % 3], rough=.55, bump=0)
    armor = masked(mat("s_armor", (.34, .24, .12), (.5, .34, .14), rough=.4, metal=.85, scale=8), "rust", "patches",
                   (.16, .09, .05), .3, 1.5)
    wood = mat("s_wood", (.14, .07, .025), (.25, .13, .05), rough=.6)
    iron = mat("steel", (.5, .5, .52), rough=.25, metal=1)
    hair = mat("s_hair", (.01, .007, .005), rough=.5, bump=0)
    mats = [skin, cloth, armor, wood, iron, hair]
    bm = bmesh.new()
    for s in (-1, 1):
        low(bm, "cone", (.02 * s, s * .1, .72), (.13, .17, .46), 1)              # thigh
        low(bm, "cone", (.0, s * .11, .29), (.09, .12, .44), 1)                   # shin
        low(bm, "sphere", (.06, s * .11, .05), (.25, .11, .1), 3)                 # foot
        low(bm, "sphere", (0, s * .22, 1.43), (.17, .15, .15), 2)                 # shoulder
    low(bm, "cone", (0, 0, .93), (.38, .27, .24), 1)                              # waist cloth
    low(bm, "cone", (0, 0, 1.24), (.27, .38, .46), 2)                             # chest
    low(bm, "sphere", (0, 0, 1.46), (.27, .42, .16), 2)
    low(bm, "cone", (0, 0, 1.54), (.1, .1, .1), 0)
    low(bm, "sphere", (0, 0, 1.67), (.21, .2, .24), 0)                            # head
    low(bm, "sphere", (-.025, 0, 1.7), (.21, .22, .21), 5)
    if variant % 2:
        low(bm, "cone", (0, 0, 1.82), (.24, .04, .14), 2)                         # helmet
        low(bm, "sphere", (0, 0, 1.91), (.05, .05, .07), 2)
    else:
        low(bm, "sphere", (-.01, 0, 1.78), (.25, .25, .13), 1)                    # turban
    for s in (-1, 1):
        low(bm, "sphere", (.097, s * .04, 1.68), (.015, .03, .018), 5)            # eyes
    # right arm holds the spear, left arm the round shield
    low(bm, "cone", (.04, -.25, 1.27), (.08, .1, .33), 0, (-.2, .05, 1))
    low(bm, "cone", (.17, -.26, 1.12), (.065, .08, .3), 0, (-1, 0, .2))
    low(bm, "sphere", (.31, -.26, 1.1), (.09, .08, .1), 0)
    length = 2.3 + rnd.random() * .3
    low(bm, "cone", (.32, -.26, length / 2), (.035, .035, length), 3)
    low(bm, "cone", (.32, -.26, length + .13), (.09, .0, .28), 4)
    low(bm, "cone", (.04, .25, 1.27), (.08, .1, .33), 0, (-.2, -.05, 1))
    low(bm, "cone", (.15, .27, 1.13), (.065, .08, .26), 0, (-1, 0, .25))
    low(bm, "cone", (.3, .3, 1.15), (.58, .58, .05), 3 if variant % 3 else 2, (1, .25, 0))
    low(bm, "sphere", (.335, .309, 1.15), (.1, .16, .16), 2)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for m in mats:
        me.materials.append(m)
    return me


def soldier_meshes(side):
    colors = {"pandava": ((.55, .03, .02), (.75, .25, .02), (.62, .55, .4)),
              "kaurava": ((.02, .05, .3), (.04, .18, .12), (.2, .04, .24))}[side]
    return [soldier_mesh(f"{side}_soldier{i}", mat(f"{side}_cloth{i}", c, tuple(x * 1.4 for x in c), rough=.8, scale=20), i + (3 if side == "kaurava" else 0))
            for i, c in enumerate(colors)]


def place_soldier(mesh, x, y, facing, s=1.0, name="soldier"):
    o = link(name, mesh, (x, y, 0))
    o.rotation_euler.z = facing
    o.scale = (s, s, s)
    return o


def elephant(name="elephant", armored=False, cloth=(.45, .02, .02)):
    """About 3 m at the back, facing +X."""
    hide = masked(mat("hide", (.13, .12, .115), (.2, .18, .165), rough=.75, scale=14, bump=.7),
                  "dust", "dirt", (.3, .2, .12), .35)
    ivory = mat("ivory", (.75, .68, .5), rough=.3, bump=0)
    dark = mat("horse_eye", (.01, .006, .004), rough=.05, bump=0)
    gold = mat("gold", (1, .64, .16), (.85, .45, .08), rough=.26, metal=1, scale=30, bump=.15)
    cl = mat(name + "_cloth", cloth, rough=.75, scale=30, bump=.3)
    r = empty(name)
    parts(name + "_body", [("sphere", (0, 0, 2.05), (2.7, 1.65, 1.85)), ("sphere", (.75, 0, 2.2), (1.4, 1.45, 1.75)),
                           ("sphere", (-.85, 0, 2.15), (1.3, 1.55, 1.65)), ("cone", (1.35, 0, 2.5), (1.15, .85, .9), (1, 0, .5)),
                           ("sphere", (1.85, 0, 2.7), (1.05, 1.0, 1.2))], hide, r, remesh=.09, smooth_iter=4)
    tube(name + "_trunk", [(2.15, 0, 2.6), (2.5, 0, 2.0), (2.52, 0, 1.25), (2.4, 0, .65), (2.62, 0, .42)],
         .27, hide, r, taper=(1.15, .85, .6, .42, .3))
    tube(name + "_tail", [(-1.45, 0, 2.4), (-1.72, 0, 1.9), (-1.74, 0, 1.15)], .07, hide, r, taper=(1.2, .8, .6))
    for s in (-1, 1):
        parts(name + "_ear", [("sphere", (1.5, s * .66, 2.55), (.2, .75, 1.25), (s * .2, -s * .1, 1))], hide, r,
              remesh=.05, smooth_iter=2)
        parts(name + "_eye", [("sphere", (2.24, s * .34, 2.78), (.08, .08, .08))], dark, r)
        tube(name + "_tusk", [(2.15, s * .25, 2.25), (2.65, s * .33, 1.75), (3.1, s * .3, 1.85)], .075, ivory, r, taper=(1, .75, .15))
        for x in (.85, -.85):
            limb(name + "_leg", (x, s * .48, 1.6), (x, s * .5, .24), .34, .25, hide, r)
            parts(name + "_foot", [("cone", (x, s * .5, .14), (.62, .52, .28))], hide, r)
            for k in (-1, 0, 1):
                parts(name + "_nail", [("sphere", (x + .28, s * .5 + k * .14, .08), (.09, .11, .13))], ivory, r)
    parts(name + "_howdahcloth", [("sphere", (-.15, 0, 2.14), (1.7, 1.75, 1.83))], cl, r)
    for x in (-.85, .55):
        ring(name + "_trim", (x, 0, 2.15), .8, .045, gold, r, axis=(1, 0, 0), flat=1.08)
    parts(name + "_seat", [("box", (-.15, 0, 3.12), (1.25, 1.1, .12))], mat("s_wood", (.14, .07, .025), rough=.6), r, smooth=False, bevel=.03)
    for s in (-1, 1):
        parts(name + "_howdahside", [("box", (-.15, s * .55, 3.4), (1.25, .08, .45))], gold if armored else cl, r, smooth=False, bevel=.03)
    if armored:
        parts(name + "_headplate", [("sphere", (2.2, 0, 2.98), (.34, .75, .72))], gold, r)
        for i in range(4):
            ring(name + "_trunkband", (2.47 + .02 * i, 0, 2.05 - i * .3), .24 - i * .03, .03, gold, r, axis=(-.1, 0, 1))
    return r


def flag(name, x, y, z, color, w=1.5, h=.9, parent=None, umbrella=False):
    """A pole at (x, y) with a pennant at height z. Returns the waving cloth."""
    wood = mat("s_wood", (.14, .07, .025), rough=.6)
    gold = mat("gold", (1, .64, .16), (.85, .45, .08), rough=.26, metal=1, scale=30, bump=.15)
    limb(name + "_pole", (x, y, 0), (x, y, z + .1), .045, .035, wood, parent)
    parts(name + "_knob", [("sphere", (x, y, z + .18), (.15, .15, .19))], gold, parent)
    cloth = chariot.banner(name + "_cloth", (x + .04, y, z), w, h, chariot.device_material(name, color), parent, nx=14, ny=5)
    if umbrella:
        white = mat("whitecloth", (.75, .72, .66), (.85, .82, .76), rough=.8, scale=50, bump=.3)
        limb(name + "_upole", (x - .9, y, 0), (x - .9, y, z - .9), .035, .03, wood, parent)
        lathe(name + "_chhatra", [(.95, 0), (.75, .14), (.4, .26), (.02, .32)], white, parent, loc=(x - .9, y, z - .95), seg=40)
        ring(name + "_chhatratrim", (x - .9, y, z - .95), .95, .02, gold, parent)
    return cloth
