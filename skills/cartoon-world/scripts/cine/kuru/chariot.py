"""Arjuna's chariot: two spoked wheels, gold rails, canopy, ape banner, four white horses."""
import math, os, tempfile
from cine.kuru.common import *
from cine.kuru import horse

R = .8                      # wheel radius
DECK = 1.0                  # top of the floor
HORSE_X, HORSE_Y = 3.0, (-1.14, -.38, .38, 1.14)
REIN_HANDS = ((.99, .11, DECK + 1.08), (.99, -.11, DECK + 1.08))


def ape_image():
    """Draw the banner device (an ape leaping with a mace) as a picture."""
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (600, 400), (232, 96, 12))
    d = ImageDraw.Draw(img)
    d.rectangle((8, 8, 591, 391), outline=(255, 200, 40), width=16)
    ink = (255, 214, 60)
    def line(pts, w):
        d.line(pts, fill=ink, width=w, joint="curve")
        for x, y in (pts[0], pts[-1]):
            d.ellipse((x - w / 2, y - w / 2, x + w / 2, y + w / 2), fill=ink)
    line([(240, 235), (330, 185)], 72)                                   # body
    d.ellipse((328, 112, 420, 200), fill=ink); d.ellipse((392, 150, 446, 196), fill=ink)   # head, muzzle
    d.ellipse((370, 132, 386, 148), fill=(120, 30, 0))
    d.polygon([(340, 128), (352, 72), (372, 112), (392, 66), (404, 118)], fill=ink)        # crown
    line([(322, 200), (392, 250), (448, 222)], 26)                       # front arm
    line([(448, 222), (488, 104)], 16); d.ellipse((456, 52, 528, 120), fill=ink)            # mace
    line([(290, 190), (258, 130), (300, 92)], 24)                        # rear arm
    line([(246, 244), (300, 320), (370, 318)], 34)                       # front leg
    line([(232, 238), (160, 282), (106, 262)], 34)                       # rear leg
    line([(222, 225), (140, 210), (86, 152), (104, 82), (160, 70), (184, 108), (156, 132)], 18)  # tail
    path = os.path.join(tempfile.gettempdir(), "kuru_ape.png"); img.save(path)
    return path


def image_material(name, path, rough=.75):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(path); t.image.pack()
    nt.links.new(t.outputs["Color"], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = rough
    return m


def banner(name, loc, w, h, m, parent=None, nx=22, ny=8):
    """Cloth from a pole at loc, streaming toward +X. Returns the object; wave() moves it."""
    import bmesh
    bm = bmesh.new(); uv = bm.loops.layers.uv.new()
    grid = [[bm.verts.new((w * i / nx, 0, -h * j / ny)) for i in range(nx + 1)] for j in range(ny + 1)]
    for j in range(ny):
        for i in range(nx):
            quad = (grid[j][i], grid[j + 1][i], grid[j + 1][i + 1], grid[j][i + 1])
            f = bm.faces.new(quad)
            for loop, (a, b) in zip(f.loops, ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))):
                loop[uv].uv = (a / nx, 1 - b / ny)
    o = mesh_obj(name, bm, m, loc)
    o.parent = parent
    base = [v.co.copy() for v in o.data.vertices]
    o.shape_key_add(name="rest")
    for k in range(4):
        key = o.shape_key_add(name=f"wind{k}")
        for i, co in enumerate(base):
            u = co.x / w
            key.data[i].co = co + V((0, math.sin(u * 7.5 - k * math.pi / 2) * .16 * u * min(w, 1.5),
                                     math.sin(u * 5 - k * math.pi / 2 + co.z) * .05 * u - .06 * u * u))
    return o


def wave(o, t, f=None, phase=0.0):
    keys = o.data.shape_keys.key_blocks
    for k in range(4):
        keys[f"wind{k}"].value = max(0.0, math.cos(t * 6.0 + phase - k * math.pi / 2))
        if f is not None:
            keys[f"wind{k}"].keyframe_insert("value", frame=f)


def wheel(name, y, wood, gold, iron, parent):
    w = empty(name, (0, y, R), parent)
    ring(name + "_rim", (0, 0, 0), R - .07, .065, wood, w, axis=(0, 1, 0))
    ring(name + "_tyre", (0, 0, 0), R - .02, .025, iron, w, axis=(0, 1, 0))
    ring(name + "_inlay", (0, 0, 0), R - .14, .018, gold, w, axis=(0, 1, 0))
    for i in range(12):
        a = i * math.pi / 6; d = V((math.cos(a), 0, math.sin(a)))
        limb(f"{name}_spoke", d * .08, d * (R - .12), .048, .032, wood, w)
        parts(name + "_stud", [("sphere", d * (R - .07), (.05, .17, .05))], gold, w)
    parts(name + "_hub", [("cone", (0, 0, 0), (.34, .34, .24), (0, 1, 0))], wood, w, bevel=.02)
    s = 1 if y > 0 else -1
    parts(name + "_boss", [("sphere", (0, s * .14, 0), (.2, .14, .2))], gold, w)
    return w


class Chariot:
    def __init__(self, name="chariot", horses=4, coat=None, body=(.28, .09, .025), device="ape", canopy=True):
        n = name
        wood = masked(mat(n + "_wood", body, tuple(c * 2 for c in body), rough=.45, scale=9, bump=.35),
                      "grain", "stripes", tuple(c * .45 for c in body), .25, .6)
        gold = mat("gold", (1, .64, .16), (.85, .45, .08), rough=.26, metal=1, scale=30, bump=.15)
        iron = mat("iron", (.12, .1, .09), (.22, .15, .1), rough=.45, metal=.9, scale=25)
        red = mat("harness", (.4, .015, .02), (.5, .04, .03), rough=.7, scale=60, bump=.4)
        white = mat("whitecloth", (.75, .72, .66), (.85, .82, .76), rough=.8, scale=50, bump=.3)
        leather = mat("leather", (.09, .035, .01), (.15, .07, .02), scale=20)
        self.root = empty(n)
        r = self.root
        self.wheels = [wheel(f"{n}_wheel{i}", s * 1.12, wood, gold, iron, r) for i, s in enumerate((1, -1))]
        limb(n + "_axle", (0, -1.2, R), (0, 1.2, R), .065, .065, iron, r)
        parts(n + "_deck", [("box", (-.05, 0, DECK - .06), (2.2, 1.7, .12))], wood, r, smooth=False, bevel=.02)
        parts(n + "_bed", [("box", (0, 0, .85), (1.2, 1.2, .12))], wood, r, smooth=False, bevel=.02)
        for y in (-.85, .85):
            parts(n + "_edge", [("box", (-.05, y, DECK - .06), (2.24, .04, .14))], gold, r, smooth=False, bevel=.008)
            # side rail: posts, panel and top rail
            for x in (-.95, -.4, .15, .7, 1.0):
                limb(n + "_post", (x, y, DECK), (x, y, DECK + .52), .028, .028, gold, r)
            parts(n + "_panel", [("box", (.02, y, DECK + .2), (1.96, .04, .3))], wood, r, smooth=False, bevel=.015)
            for x in (-.68, -.12, .43):
                ring(n + "_medal", (x, y * 1.03, DECK + .2), .1, .015, gold, r, axis=(0, 1, 0))
            tube(n + "_rail", [(-1.05, y, DECK + .5), (-.3, y, DECK + .55), (.5, y, DECK + .55), (1.03, y, DECK + .54)], .04, gold, r)
        tube(n + "_frontrail", [(1.03, -.85, DECK + .54), (1.16, 0, DECK + .62), (1.03, .85, DECK + .54)], .045, gold, r)
        parts(n + "_shield", [("box", (1.06, 0, DECK + .22), (.06, 1.68, .42))], wood, r, smooth=False, bevel=.02)
        ring(n + "_sun", (1.1, 0, DECK + .25), .17, .025, gold, r, axis=(1, 0, 0))
        parts(n + "_sunboss", [("sphere", (1.1, 0, DECK + .25), (.07, .18, .18))], gold, r)
        if canopy:
            for x in (-1.06, .02):
                for y in (-.82, .82):
                    limb(n + "_canopypost", (x, y, DECK), (x, y, 3.35), .032, .026, gold, r)
            lathe(n + "_canopy", [(1.2, 0), (1.05, .12), (.7, .3), (.3, .42), (.02, .5)], red, r, loc=(-.52, 0, 3.35),
                  seg=48, pleat=.03, pleats=16, flat=.75)
            ring(n + "_canopytrim", (-.52, 0, 3.35), 1.2, .025, gold, r, flat=.75)
            for i in range(24):
                a = 2 * math.pi * i / 24
                parts(n + "_tassel", [("cone", (-.52 + .9 * math.cos(a), 1.2 * math.sin(a), 3.27), (.07, .02, .14))], gold, r)
        # banner pole behind the archer
        limb(n + "_flagpole", (-1.15, 0, DECK - .1), (-1.15, 0, 5.15), .04, .028, wood, r)
        parts(n + "_finial", [("sphere", (-1.15, 0, 5.2), (.14, .14, .18))], gold, r)
        m = image_material(n + "_apecloth", ape_image()) if device == "ape" else device_material(n, device)
        self.banner = banner(n + "_banner", (-1.12, 0, 5.05), 1.45, .95, m, r)
        # draught pole and yoke
        tube(n + "_shaft", [(.9, 0, .86), (1.7, 0, .95), (2.7, 0, 1.45), (3.35, 0, 1.64)], .055, wood, r)
        self.horses = []
        if horses:
            tube(n + "_yoke", [(3.3, -1.4, 1.7), (3.3, -.75, 1.65), (3.3, 0, 1.68), (3.3, .75, 1.65), (3.3, 1.4, 1.7)], .045, wood, r)
            ys = HORSE_Y if horses == 4 else HORSE_Y[1:3]
            for i, y in enumerate(ys):
                kw = {"coat": coat[0], "coat2": coat[1], "hair": coat[2]} if coat else {}
                h = horse.Horse(f"{n}_horse{i}", **kw)
                h.root.parent = r; h.root.location = (HORSE_X, y, 0)
                self.horses.append(h)
                s = 1 if y > 0 else -1
                bit = V((HORSE_X, y, 0)) + h.bit
                hand = V(REIN_HANDS[0 if s > 0 else 1])
                tube(n + "_rein", [hand, (2.35, y * .65, 1.92), (3.75, y + s * .18, 1.87), bit + V((0, s * .1, 0))], .009, leather, r)
        self.white = white

    def pose(self, dist=0.0, speed=0.0, t=0.0, f=None):
        for w in self.wheels:
            w.rotation_euler = (0, dist / R, 0)
            if f is not None:
                w.keyframe_insert("rotation_euler", frame=f)
        for i, h in enumerate(self.horses):
            h.pose(dist + (.13, .0, .07, .19)[i], speed, t, f)
        wave(self.banner, t, f)


def device_material(name, color):
    return mat(name + "_flagcloth", color, tuple(min(1, c * 1.15) for c in color), rough=.75, scale=40, bump=.25)
