"""Sunrise sky, dry plain, distant hills, dust, birds."""
import bmesh, math, random
from mathutils import noise
from cine.kuru.common import *

SUN = V((1.0, -.32, .2)).normalized()     # toward the sun: east, a little south, low
WIND = V((1.0, .12, 0))                   # blows from the west, behind the Pandavas


def sky():
    S = bpy.context.scene
    w = bpy.data.worlds.new("sky"); S.world = w; w.use_nodes = True
    nt = w.node_tree; N = nt.nodes.new; L = nt.links.new
    bg = nt.nodes["Background"]
    d = N("ShaderNodeTexCoord").outputs["Generated"]          # view direction
    sep = N("ShaderNodeSeparateXYZ"); L(d, sep.inputs[0])
    ramp = N("ShaderNodeValToRGB"); cr = ramp.color_ramp
    for i, (pos, col) in enumerate(((0.0, (.75, .42, .24)), (.04, (1.0, .55, .25)), (.12, (.9, .52, .36)),
                                    (.28, (.38, .4, .55)), (.8, (.09, .17, .38)))):
        e = cr.elements[i] if i < 2 else cr.elements.new(pos)
        e.position = pos; e.color = (*col, 1)
    L(sep.outputs["Z"], ramp.inputs["Fac"])
    def mth(op, a, b):
        n = N("ShaderNodeMath"); n.operation = op
        for sock, v in zip(n.inputs, (a, b)):
            if isinstance(v, (int, float)): sock.default_value = v
            else: L(v, sock)
        return n.outputs[0]
    dot = N("ShaderNodeVectorMath"); dot.operation = "DOT_PRODUCT"
    L(d, dot.inputs[0]); dot.inputs[1].default_value = SUN
    c = mth("MAXIMUM", dot.outputs["Value"], 0.0)
    glow = mth("ADD", mth("MULTIPLY", mth("POWER", c, 14), .55), mth("MULTIPLY", mth("POWER", c, 2500), 14))
    # streaks of thin cloud
    mapping = N("ShaderNodeMapping"); mapping.inputs["Scale"].default_value = (1.2, 1.2, 9)
    L(d, mapping.inputs["Vector"])
    tex = N("ShaderNodeTexNoise"); tex.inputs["Scale"].default_value = 2.2; tex.inputs["Detail"].default_value = 7
    L(mapping.outputs[0], tex.inputs["Vector"])
    cloud = N("ShaderNodeMapRange"); cloud.inputs["From Min"].default_value = .52; cloud.inputs["From Max"].default_value = .75
    L(tex.outputs["Fac"], cloud.inputs["Value"])
    def add(kind, fac, a, col):
        n = N("ShaderNodeMix"); n.data_type = "RGBA"; n.blend_type = kind
        L(fac, n.inputs[0]); L(a, n.inputs[6]); n.inputs[7].default_value = (*col, 1)
        return n.outputs[2]
    color = add("MIX", mth("MULTIPLY", cloud.outputs["Result"], .7), ramp.outputs["Color"], (1.0, .62, .42))
    color = add("ADD", glow, color, (1.0, .6, .25))
    n = color.node; n.clamp_factor = False
    L(color, bg.inputs["Color"])
    bg.inputs["Strength"].default_value = .9


def haze(color, amount):
    """Distant things take the horizon colour: a flat emission mixed into the surface."""
    m = mat(f"hill{int(amount * 100)}", color, tuple(c * 1.25 for c in color), rough=1, scale=.05, bump=0)
    nt = m.node_tree
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (.72, .42, .32, 1)
    mix = nt.nodes.new("ShaderNodeMixShader"); mix.inputs[0].default_value = amount
    nt.links.new(nt.nodes["Principled BSDF"].outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], out.inputs["Surface"])
    return m


def ridge(name, radius, height, seed, m, n=220):
    bm = bmesh.new(); rows = []
    for j, (dr, k) in enumerate(((-28, 0), (-12, .55), (0, 1), (14, .45), (30, 0))):
        row = []
        for i in range(n):
            a = math.tau * i / n
            h = height * (.35 + .9 * max(0.0, noise.fractal(V((math.cos(a) * 4 + seed, math.sin(a) * 4, 0)), .6, 2.0, 5) * .6 + .45))
            wob = noise.noise(V((a * 14, j, seed))) * 5
            row.append(bm.verts.new(((radius + dr + wob) * math.cos(a), (radius + dr + wob) * math.sin(a), h * k - (.5 if k == 0 else 0))))
        rows.append(row)
    for a, b in zip(rows, rows[1:]):
        for i in range(n):
            bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_obj(name, bm, m)


def ground():
    m = mat("plain", (.23, .13, .055), (.4, .26, .12), rough=.95, scale=.35, bump=.7)
    m = masked(m, "scrub", "patches", (.27, .18, .07), .18, 26)
    parts("ground", [("box", (0, 0, -.5), (900, 900, 1.0))], m, smooth=False)
    rnd = random.Random(7)
    # dry grass tufts and pebbles (shared meshes)
    straw = mat("straw", (.35, .23, .07), (.55, .4, .14), rough=.9, scale=9, bump=0)
    bm = bmesh.new()
    for i in range(16):
        x, y = rnd.uniform(-.14, .14), rnd.uniform(-.14, .14)
        add_part(bm, "cone", (x * 1.4, y * 1.4, .09), (.016, .002, .2), 0, (x * 2, y * 2, 1))
    tuft = mesh_obj("tuft", bm, straw); tuft.location = (0, 0, -3)
    stone = mat("pebble", (.2, .15, .1), (.34, .26, .18), rough=.9, scale=6)
    rock = parts("pebble", [("sphere", (0, 0, 0), (.18, .13, .08))], stone, loc=(0, 0, -3))
    for base, count in ((tuft, 1600), (rock, 700)):
        for i in range(count):
            x, y = rnd.uniform(-55, 55), rnd.uniform(-45, 35)
            if abs(y) < 1.6 and -24 < x < 8:      # the chariot's road stays clear
                continue
            o = base.copy(); bpy.context.scene.collection.objects.link(o)
            o.location = (x, y, 0); o.rotation_euler.z = rnd.uniform(0, 6.3)
            o.scale = (rnd.uniform(.6, 1.5),) * 3
    ridge("hills_near", 210, 15, 1.0, haze((.12, .085, .075), .22))
    ridge("hills_far", 300, 30, 5.0, haze((.1, .09, .13), .55))


class Birds:
    def __init__(self):
        m = mat("bird", (.025, .018, .018), rough=.8, bump=0)
        rnd = random.Random(3); self.birds = []
        body = parts("birdbody", [("sphere", (0, 0, 0), (.6, .14, .14))], m, loc=(0, 0, -20))
        bm = bmesh.new()
        pts = [bm.verts.new(p) for p in ((.14, 0, 0), (.02, .45, .03), (-.22, .85, 0), (-.14, .38, 0), (-.16, 0, 0))]
        bm.faces.new(pts)
        wing = mesh_obj("birdwing", bm, m, (0, 0, -20), smooth=False)
        for flock, (start, count) in enumerate(((V((-34, -6, 13)), 11), (V((-12, 22, 17)), 9), (V((4, 34, 22)), 8))):
            for i in range(count):
                root = empty(f"bird{flock}_{i}")
                b = body.copy(); bpy.context.scene.collection.objects.link(b); b.parent = root; b.location = (0, 0, 0)
                wings = []
                for s in (1, -1):
                    w = wing.copy(); bpy.context.scene.collection.objects.link(w); w.parent = root
                    w.location = (0, 0, 0); w.scale = (1, s, 1); wings.append((w, s))
                off = V((-abs(i - count // 2) * .9 + rnd.uniform(-.4, .4), (i - count // 2) * 1.2, rnd.uniform(-.8, .8)))
                self.birds.append((root, wings, start + off, rnd.uniform(0, 6.3)))
        for o in (body, wing):
            o.hide_render = True

    def update(self, t):
        for root, wings, start, ph in self.birds:
            root.location = start + V((2.6 * t, .35 * t, .5 * math.sin(t * .8 + ph)))
            for w, s in wings:
                w.rotation_euler.x = s * .55 * math.sin(t * 8 + ph)


def dust_material():
    m = bpy.data.materials.new("dust"); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new
    out = N("ShaderNodeOutputMaterial"); mix = N("ShaderNodeMixShader")
    clear = N("ShaderNodeBsdfTransparent"); em = N("ShaderNodeEmission")
    em.inputs["Color"].default_value = (.85, .6, .38, 1); em.inputs["Strength"].default_value = .9
    lw = N("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = .5
    att = N("ShaderNodeAttribute"); att.attribute_type = "OBJECT"; att.attribute_name = "fade"
    geo = N("ShaderNodeNewGeometry")
    tex = N("ShaderNodeTexNoise"); tex.inputs["Scale"].default_value = 2.4; tex.inputs["Detail"].default_value = 4
    L(geo.outputs["Position"], tex.inputs["Vector"])
    def mth(op, a, b):
        n = N("ShaderNodeMath"); n.operation = op
        for sock, v in zip(n.inputs, (a, b)):
            if isinstance(v, (int, float)): sock.default_value = v
            else: L(v, sock)
        return n.outputs[0]
    core = mth("POWER", mth("SUBTRACT", 1.0, lw.outputs["Facing"]), 2.5)       # soft edges
    fac = mth("MULTIPLY", mth("MULTIPLY", core, att.outputs["Fac"]), mth("MULTIPLY", tex.outputs["Fac"], 1.4))
    L(fac, mix.inputs[0]); L(clear.outputs[0], mix.inputs[1]); L(em.outputs[0], mix.inputs[2])
    L(mix.outputs[0], out.inputs["Surface"])
    return m


class Dust:
    """Puffs kicked up by the moving chariot, plus a few drifting over the plain."""
    def __init__(self, path):
        m = dust_material()
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1)
        base = mesh_obj("puff", bm, m, (0, 0, -30))
        base.hide_render = True
        def make():
            o = base.copy(); bpy.context.scene.collection.objects.link(o)
            o.visible_shadow = False
            return o
        rnd = random.Random(11); self.trail = []; self.drift = []
        t = 0.0
        while t < 30:
            x0, x1 = path(t), path(t + .05)
            speed = (x1 - x0) / .05
            if speed > .4:
                for dx, y in ((0, 1.15), (0, -1.15), (3.2, .4), (3.2, -.8)):
                    self.trail.append((make(), t + rnd.uniform(0, .15), V((x0 + dx - .4, y + rnd.uniform(-.25, .25), .18)),
                                       min(1.0, speed / 3), rnd.uniform(.7, 1.25)))
            t += .22
        for i in range(34):
            self.drift.append((make(), V((rnd.uniform(-48, 44), rnd.uniform(-30, 30), rnd.uniform(.3, 1.3))),
                               rnd.uniform(1.4, 3.2), rnd.uniform(0, 6.3)))

    def update(self, t):
        for o, born, pos, strength, size in self.trail:
            age = t - born
            alive = 0 <= age < 2.6
            o.hide_render = not alive
            if alive:
                o.location = pos + WIND * (.35 * age) + V((-.25 * age, 0, .28 * age))
                s = size * (.25 + .5 * age)
                o.scale = (s, s, s * .65)
                o["fade"] = strength * .42 * (1 - age / 2.6) * smooth(age * 5); o.update_tag()
        for o, pos, size, ph in self.drift:
            x = (pos.x + 48 + t * .8) % 92 - 48
            o.location = (x, pos.y, pos.z + .15 * math.sin(t * .5 + ph))
            o.scale = (size * 1.6, size, size * .45)
            o["fade"] = .16; o.update_tag()
            o.hide_render = False
