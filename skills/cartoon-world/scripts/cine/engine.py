"""Blender side of the director: builds one scene per shot and renders it frame by frame."""
import bpy, bmesh, math, os, random, shutil, subprocess, sys, tempfile
from mathutils import Vector, Matrix, Quaternion, noise
from cine import mask

# ---------------------------------------------------------------- helpers
def link(name, data=None, loc=(0, 0, 0)):
    o = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    return o


def mesh_obj(name, bm, mat, loc=(0, 0, 0), smooth=True):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    for m in (mat if isinstance(mat, (list, tuple)) else [mat]):
        me.materials.append(m)
    if smooth:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    return link(name, me, loc)


def add_part(bm, kind, center, size, mat_index=0, axis=None):
    """Append a sphere / box / cone to a bmesh; returns the new vertices."""
    before = set(bm.faces)
    if kind == "sphere":
        res = bmesh.ops.create_icosphere(bm, subdivisions=3, radius=.5)
    elif kind == "box":
        res = bmesh.ops.create_cube(bm, size=1)
    else:   # cone: size = (bottom diameter, top diameter, length)
        res = bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=size[0] / 2,
                                    radius2=size[1] / 2, depth=size[2])
    verts = res["verts"]
    if kind != "cone":
        bmesh.ops.scale(bm, vec=size, verts=verts)
    rot = Vector((0, 0, 1)).rotation_difference(Vector(axis).normalized()).to_matrix() if axis else Matrix.Identity(3)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(center) @ rot.to_4x4(), verts=verts)
    for f in set(bm.faces) - before:
        f.material_index = mat_index
    return verts


def prim(kind, loc, size, mat):
    bm = bmesh.new(); add_part(bm, kind, (0, 0, 0), size)
    return mesh_obj(kind, bm, mat, loc, smooth=kind == "sphere")


# ---------------------------------------------------------------- materials
def material(name, c1, c2=None, rough=.6, metal=0.0, scale=4.0, bump=.3, sss=0.0, emit=0.0, ao=True):
    """Procedural PBR: colour noise, roughness variation, bump normal, AO, SSS, emission."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes.new; L = nt.links.new
    b = nt.nodes["Principled BSDF"]
    geo = N("ShaderNodeNewGeometry")
    tex = N("ShaderNodeTexNoise"); tex.inputs["Scale"].default_value = scale
    tex.inputs["Detail"].default_value = 6
    L(geo.outputs["Position"], tex.inputs["Vector"])
    ramp = N("ShaderNodeValToRGB"); e = ramp.color_ramp.elements
    e[0].position, e[0].color = .38, (*c1, 1); e[1].position, e[1].color = .62, (*(c2 or c1), 1)
    L(tex.outputs["Fac"], ramp.inputs["Fac"])
    color = ramp.outputs["Color"]
    if ao:
        occ = N("ShaderNodeAmbientOcclusion"); occ.inputs["Distance"].default_value = .5
        occ.samples = 4
        L(color, occ.inputs["Color"]); color = occ.outputs["Color"]
    L(color, b.inputs["Base Color"])
    rr = N("ShaderNodeMapRange")
    rr.inputs["To Min"].default_value = rough * .75; rr.inputs["To Max"].default_value = min(1, rough * 1.25)
    L(tex.outputs["Fac"], rr.inputs["Value"]); L(rr.outputs["Result"], b.inputs["Roughness"])
    b.inputs["Metallic"].default_value = metal
    if bump:
        bp = N("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump
        bp.inputs["Distance"].default_value = .1
        L(tex.outputs["Fac"], bp.inputs["Height"]); L(bp.outputs["Normal"], b.inputs["Normal"])
    if sss:
        b.inputs["Subsurface Weight"].default_value = sss
        b.inputs["Subsurface Scale"].default_value = .05
    if emit:
        b.inputs["Emission Color"].default_value = (*c1, 1)
        b.inputs["Emission Strength"].default_value = emit
    return m


def leaf_material(name, color):
    """Alpha-masked leaf: a pointed oval cut out of a square card by its UVs."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = material(name, color, tuple(c * 1.6 for c in color), rough=.55, scale=3, bump=0, sss=.15, ao=False)
    nt = m.node_tree; N = nt.nodes.new; L = nt.links.new
    uv = N("ShaderNodeTexCoord"); sep = N("ShaderNodeSeparateXYZ")
    L(uv.outputs["UV"], sep.inputs[0])
    def op(kind, a, b=None):
        n = N("ShaderNodeMath"); n.operation = kind
        for sock, v in zip(n.inputs, (a, b)):
            if isinstance(v, (int, float)): sock.default_value = v
            elif v is not None: L(v, sock)
        return n.outputs[0]
    across = op("ABSOLUTE", op("SUBTRACT", sep.outputs["X"], .5))
    width = op("MULTIPLY", op("SINE", op("MULTIPLY", sep.outputs["Y"], math.pi)), .34)
    L(op("LESS_THAN", across, width), nt.nodes["Principled BSDF"].inputs["Alpha"])
    return m


# ---------------------------------------------------------------- detail masks
def paint_mask(mat, spec):
    """Blend a second colour into a material's base colour through a procedural mask."""
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not bsdf:
        return
    N = nt.nodes.new; L = nt.links.new
    co = N("ShaderNodeTexCoord").outputs["Generated"]      # stays glued to the surface while it moves
    kind, amount, scale = spec["type"], spec["amount"], spec["scale"]

    def math_node(op, a, b=None):
        n = N("ShaderNodeMath"); n.operation = op
        for sock, v in zip(n.inputs, (a, b)):
            if isinstance(v, (int, float)): sock.default_value = v
            elif v is not None: L(v, sock)
        return n.outputs[0]

    def axis(i):
        sep = N("ShaderNodeSeparateXYZ"); L(co, sep.inputs[0])
        return sep.outputs[i]

    def noise_tex(sc):
        n = N("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = sc; L(co, n.inputs["Vector"])
        return n.outputs["Fac"]

    if kind == "stripes":
        wavy = math_node("ADD", math_node("MULTIPLY", axis(2), 50 * scale), math_node("MULTIPLY", noise_tex(6), 7))
        fac = math_node("GREATER_THAN", math_node("SINE", wavy), 1 - 2 * amount)
    elif kind in ("spots", "flakes"):
        v = N("ShaderNodeTexVoronoi"); v.inputs["Scale"].default_value = (14 if kind == "spots" else 120) * scale
        L(co, v.inputs["Vector"])
        fac = math_node("LESS_THAN", v.outputs["Distance"], amount * .8)
    elif kind == "patches":
        fac = math_node("GREATER_THAN", noise_tex(4 * scale), .65 - amount * .3)
    elif kind == "dirt":       # heavier low down
        low = math_node("SUBTRACT", 1, axis(2))
        fac = math_node("GREATER_THAN", math_node("MULTIPLY", noise_tex(9 * scale), low), .5 - amount * .4)
    else:                      # racing_stripe: a band down the middle, nose to tail
        fac = math_node("LESS_THAN", math_node("ABSOLUTE", math_node("SUBTRACT", axis(0), .5)), amount * .3)

    base = bsdf.inputs["Base Color"]
    mix = N("ShaderNodeMix"); mix.data_type = "RGBA"
    if base.is_linked:
        L(base.links[0].from_socket, mix.inputs[6])
    else:
        mix.inputs[6].default_value = base.default_value
    mix.inputs[7].default_value = (*spec["color"], 1)
    L(fac, mix.inputs[0]); L(mix.outputs[2], base)


def apply_masks(meshes, masks, built_in):
    for obj in meshes:
        for i, slot in enumerate(obj.material_slots):
            wanted = [m for m in masks if m["area"] == "all" or not built_in or mask.AREAS[m["area"]] == i]
            if wanted and slot.material and slot.material.use_nodes:
                slot.material = slot.material.copy()        # do not repaint other models sharing it
                for m in wanted:
                    paint_mask(slot.material, m)


def mark_matte(meshes, number):
    for o in meshes:
        o["matte"] = number


MATTE_COLORS = [(1, 0, 0), (0, 1, 0), (0, 0, 1), (1, 1, 0), (1, 0, 1), (0, 1, 1), (1, 1, 1)]


def to_matte():
    """Repaint the scene: each character/object a flat colour, everything else black."""
    S = bpy.context.scene
    def flat(mat, color):
        nt = mat.node_tree
        out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*color, 1)
        shader = em.outputs[0]
        if bsdf and bsdf.inputs["Alpha"].is_linked:             # keep leaf cut-outs
            mix = nt.nodes.new("ShaderNodeMixShader")
            nt.links.new(bsdf.inputs["Alpha"].links[0].from_socket, mix.inputs["Fac"])
            nt.links.new(nt.nodes.new("ShaderNodeBsdfTransparent").outputs[0], mix.inputs[1])
            nt.links.new(shader, mix.inputs[2]); shader = mix.outputs[0]
        nt.links.new(shader, out.inputs["Surface"])
    black = {}
    for o in list(S.collection.objects):
        if o.type == "FONT" or o.name.startswith(("p_", "haze")) or o.get("fx"):
            bpy.data.objects.remove(o)
            continue
        if o.type != "MESH":
            continue
        number = o.get("matte")
        for slot in o.material_slots:
            original = slot.material
            if not original:
                continue
            if number is None:
                if original.name not in black:
                    black[original.name] = original.copy()
                    flat(black[original.name], (0, 0, 0))
                replacement = black[original.name]
            else:
                replacement = original.copy()
                flat(replacement, MATTE_COLORS[number % len(MATTE_COLORS)])
            slot.link = "OBJECT"; slot.material = replacement
    S.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0
    for link_ in list(S.world.node_tree.nodes["Background"].inputs["Strength"].links):
        S.world.node_tree.links.remove(link_)
    S.use_nodes = False
    S.render.use_motion_blur = False
    S.cycles.samples = 8; S.cycles.use_denoising = False
    set_view(S, "Standard"); S.view_settings.exposure = 0


# ---------------------------------------------------------------- sky and light
TIMES = {  # horizon, zenith, sky strength, sun colour, sun energy, elevation, azimuth
    "dawn":   ((.95, .52, .42), (.18, .28, .55), .7, (1, .62, .45), 2.5, 8, 60),
    "day":    ((.62, .75, .92), (.10, .28, .70), .9, (1, .96, .9), 3.5, 52, -35),
    "golden": ((1.0, .55, .22), (.16, .27, .52), .75, (1, .6, .28), 4.0, 13, -50),
    "sunset": ((1.0, .30, .08), (.12, .10, .32), .65, (1, .38, .14), 3.2, 6, -70),
    "night":  ((.025, .05, .11), (.003, .006, .022), 1.0, (.42, .55, 1), .8, 38, -40),
}


def sky_and_sun(shot, hdri):
    S = bpy.context.scene
    horizon, zenith, strength, sun_col, energy, elev, azim = TIMES[shot["time"]]
    dull = shot["weather"] in ("rain", "snow", "fog")
    w = bpy.data.worlds.new("world"); S.world = w; w.use_nodes = True
    nt = w.node_tree; N = nt.nodes.new; L = nt.links.new
    bg = nt.nodes["Background"]; bg.inputs["Strength"].default_value = strength
    if hdri:
        env = N("ShaderNodeTexEnvironment"); env.image = bpy.data.images.load(hdri, check_existing=True)
        L(env.outputs["Color"], bg.inputs["Color"])
    else:   # procedural HDR sky gradient
        tc = N("ShaderNodeTexCoord"); sep = N("ShaderNodeSeparateXYZ")
        L(tc.outputs["Generated"], sep.inputs[0])
        ramp = N("ShaderNodeValToRGB"); e = ramp.color_ramp.elements
        grey = lambda c: tuple(v * .35 + sum(c) / 3 * .65 for v in c) if dull else c
        e[0].position, e[0].color = 0, (*grey(horizon), 1); e[1].position, e[1].color = .45, (*grey(zenith), 1)
        L(sep.outputs["Z"], ramp.inputs["Fac"]); L(ramp.outputs["Color"], bg.inputs["Color"])
    sun = bpy.data.lights.new("sun", "SUN")
    sun.color, sun.energy = sun_col, energy * (.4 if dull else 1)
    sun.angle = math.radians(8 if dull else 2.5)          # wider sun = softer shadows
    link("sun", sun).rotation_euler = (math.radians(90 - elev), 0, math.radians(azim))
    # soft fill from the camera side so faces stay readable against a low sun
    fill = bpy.data.lights.new("fill", "SUN"); fill.color, fill.energy = (.6, .7, 1), energy * .15
    fill.angle = math.radians(40)
    link("fill", fill).rotation_euler = (math.radians(65), 0, math.radians(25))


def haze(shot):
    density = {"clear": .003, "fog": .03, "rain": .012, "snow": .01}[shot["weather"]]
    m = bpy.data.materials.new("haze"); m.use_nodes = True; nt = m.node_tree
    nt.nodes.remove(nt.nodes["Principled BSDF"])
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Density"].default_value = density
    vol.inputs["Anisotropy"].default_value = .55
    nt.links.new(vol.outputs["Volume"], nt.nodes["Material Output"].inputs["Volume"])
    prim("box", (0, 10, 9), (90, 90, 20), m)["fx"] = 1


# ---------------------------------------------------------------- nature
def fractal_tree(rng, leaves=True):
    """One recursive tree mesh: material 0 = bark, 1 = alpha-masked leaf cards."""
    bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); tips = []

    def branch(start, direction, length, radius, depth):
        end = start + direction * length
        add_part(bm, "cone", (start + end) / 2, (radius * 2, radius * 1.3, length), 0, direction)
        if depth == 0:
            tips.append(end); return
        spin = rng.random() * 6.283
        for k in range(3):
            side = direction.orthogonal().normalized()
            side.rotate(Quaternion(direction, spin + k * 2.094))
            d = (direction * .75 + side * rng.uniform(.45, .8) + Vector((0, 0, .15))).normalized()
            branch(end, d, length * .74, radius * .6, depth - 1)

    branch(Vector((0, 0, 0)), Vector((0, 0, 1)), 1.6, .2, 3)
    for tip in tips if leaves else []:
        for _ in range(22):
            c = tip + Vector((rng.gauss(0, .25), rng.gauss(0, .25), rng.gauss(0, .2)))
            a = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))).normalized() * .17
            b = a.orthogonal().normalized() * .17
            f = bm.faces.new([bm.verts.new(p) for p in (c - a - b, c + b - a, c + a + b, c + a - b)])
            f.material_index = 1
            for loop, co in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
                loop[uv].uv = co
    me = bpy.data.meshes.new("tree"); bm.to_mesh(me); bm.free()
    me.materials.append(material("bark", (.06, .03, .012), (.18, .1, .05), .9, scale=14, bump=1))
    me.materials.append(leaf_material("leaf", (.04, .16, .025)))
    return me


def plant_trees(rng, count, keep_clear, z_at, leaves=True):
    variants = [fractal_tree(rng, leaves) for _ in range(3)]    # instanced, so memory stays small
    placed = tries = 0
    while placed < count and tries < count * 20:
        tries += 1
        x, y = rng.uniform(-28, 28), rng.uniform(-14, 34)
        if keep_clear(x, y):
            continue
        t = link("tree", rng.choice(variants), (x, y, z_at(x, y) - .1))
        t.scale = [rng.uniform(.8, 1.35)] * 3
        t.rotation_euler.z = rng.random() * 6.283
        placed += 1


def ground(c1, c2, height=1.4, flat=7.0):
    """Terrain with real displacement, flattened where the action happens."""
    def z_at(x, y):
        edge = min(1.0, max(0.0, (math.hypot(x, y) - flat) / 10))
        return noise.noise(Vector((x * .07, y * .07, 0))) * height * edge
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=200, y_segments=200, size=70)
    for v in bm.verts:
        v.co.z = z_at(v.co.x, v.co.y)
    g = mesh_obj("ground", bm, material("soil" + str(c1), c1, c2, .9, scale=1.2, bump=.7))
    tex = bpy.data.textures.new("grain", "CLOUDS"); tex.noise_scale = .5
    d = g.modifiers.new("displacement", "DISPLACE"); d.texture = tex; d.strength = .07; d.mid_level = .5
    return z_at


def house(x, y, rng, night, tall=1.0):
    wall = material("wall%d" % rng.randrange(3), (.55, .38, .22), (.7, .52, .32), .85, scale=5)
    roof = material("roof", (.25, .05, .02), (.4, .1, .04), .7, scale=10, bump=.6)
    w, d, h = rng.uniform(2.4, 3.4), rng.uniform(2.2, 3), rng.uniform(1.8, 2.4) * tall
    prim("box", (x, y, h / 2), (w, d, h), wall)
    if tall < 1.5:
        bm = bmesh.new(); add_part(bm, "cone", (0, 0, 0), (w * 1.5, 0, 1.3), 0)
        mesh_obj("roof", bm, roof, (x, y, h + .65), smooth=False)
    glow = material("window", (1, .55, .18), rough=.4, bump=0, emit=6 if night else .4, ao=False)
    for wz in [1.1 + 1.4 * k for k in range(max(1, int(h // 1.4)))]:
        for wx in (-w * .22, w * .22):
            prim("box", (x + wx, y - d / 2 - .02, wz), (.4, .04, .5), glow)


def temple(x, y):
    stone = material("stone", (.4, .24, .13), (.62, .45, .28), .75, scale=4, bump=.7)
    gold = material("gold", (1, .62, .13), rough=.22, metal=1, bump=0, ao=False)
    prim("box", (x, y, .3), (9, 7, .6), stone)
    for i, w in enumerate((6, 4.8, 3.7, 2.7, 1.8)):
        z = .6 + i * 1.35
        prim("box", (x, y, z + .55), (w, w * .7, 1.1), stone)
        prim("box", (x, y, z + 1.2), (w * 1.14, w * .8, .22), stone)
    for px in (-3.6, -1.8, 1.8, 3.6):
        prim("cone", (x + px, y - 3.2, 1.9), (.45, .35, 2.8), stone)
    prim("sphere", (x, y, 7.9), (1.3, 1.3, 1.1), gold)
    prim("cone", (x, y, 9), (.2, 0, 1.4), gold)


# ---------------------------------------------------------------- water
WAVES = [(1.0, .35, 11, .15), (.5, 1.0, 6.5, .09), (-.7, .6, 3.8, .05), (.2, -1, 2.3, .025)]


def wave(x, y, t, rough):
    z = 0.0
    for dx, dy, length, amp in WAVES:
        k = 6.283 / length; n = math.hypot(dx, dy)
        phase = k * (dx * x + dy * y) / n - math.sqrt(9.8 * k) * t
        z += amp * rough * (2 * ((math.sin(phase) + 1) / 2) ** 1.6 - 1)   # sharpened crests
    return z


def hull_boat(mat_wood, mat_trim):
    """Custom hull lofted from cross sections, with deck, mast and sail."""
    bm = bmesh.new(); rings = []
    for i in range(17):
        s = i / 16 * 2 - 1                      # -1 stern .. 1 bow
        half = 1.15 * (1 - abs(s) ** 2.4) * (1 if s > 0 else .92) + .06
        sheer = .65 + .35 * s * s
        ring = [bm.verts.new((s * 2.8, half * math.sin(a), sheer - (sheer + .35 * (1 - abs(s) ** 3)) * math.cos(a)))
                for a in [(j / 10 - .5) * math.pi for j in range(11)]]
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for j in range(10):
            bm.faces.new((a[j], b[j], b[j + 1], a[j + 1]))
        bm.faces.new((a[10], b[10], b[0], a[0]))                   # deck
    bm.faces.new(rings[0]); bm.faces.new(rings[-1][::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    boat = mesh_obj("hull", bm, mat_wood, smooth=False)
    mast = prim("cone", (.7, 0, 2.4), (.16, .1, 3.8), mat_trim)
    sail = bmesh.new()
    pts = [(.75, 0, 4.1), (.75, 0, 1.4), (2.4, .25, 1.5)]
    sail.faces.new([sail.verts.new(p) for p in pts])
    cloth = mesh_obj("sail", sail, material("sail", (.75, .6, .4), (.85, .72, .5), .8, scale=30), smooth=False)
    for o in (mast, cloth):
        o.parent = boat
    return boat


def ocean(shot, updates, boat):
    rough = 1.8 if shot["weather"] == "rain" else 1.0
    m = material("sea", (.004, .045, .06), (.008, .08, .095), .07, scale=2.5, bump=.15, ao=False)
    nt = m.node_tree; N = nt.nodes.new; L = nt.links.new
    b = nt.nodes["Principled BSDF"]
    attr = N("ShaderNodeAttribute"); attr.attribute_name = "foam"
    lacy = N("ShaderNodeTexNoise"); lacy.inputs["Scale"].default_value = 5
    lacy.inputs["Detail"].default_value = 5
    L(N("ShaderNodeNewGeometry").outputs["Position"], lacy.inputs["Vector"])
    mul = N("ShaderNodeMath"); mul.operation = "MULTIPLY"
    L(attr.outputs["Fac"], mul.inputs[0]); L(lacy.outputs["Fac"], mul.inputs[1])
    cut = N("ShaderNodeMapRange"); cut.inputs["From Min"].default_value = .22; cut.inputs["From Max"].default_value = .45
    L(mul.outputs[0], cut.inputs["Value"])
    white = N("ShaderNodeBsdfDiffuse"); white.inputs["Color"].default_value = (.75, .8, .82, 1)
    mix = N("ShaderNodeMixShader")
    out = nt.nodes["Material Output"]
    L(cut.outputs["Result"], mix.inputs["Fac"]); L(b.outputs[0], mix.inputs[1])
    L(white.outputs[0], mix.inputs[2]); L(mix.outputs[0], out.inputs["Surface"])

    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=240, y_segments=240, size=55)
    sea = mesh_obj("ocean", bm, m)
    me = sea.data
    base = [(v.co.x, v.co.y) for v in me.vertices]
    me.attributes.new("foam", "FLOAT", "POINT")

    def update(t):
        co, foam = [], []
        bx = boat.location.x if boat else 1e9
        by = boat.location.y if boat else 1e9
        for x, y in base:
            z = wave(x, y, t, rough)
            co += (x, y, z)
            d = math.hypot((x - bx) / 3.0, (y - by) / 1.35)          # ellipse round the hull
            wake = max(0, 1 - abs(d - 1) * 2.5)
            if boat and x < bx - 2 and abs(y - by) < (bx - x) * .22 + .5:
                wake = max(wake, max(0, 1 - (bx - x) / 14))
            foam.append(min(1.0, max(0.0, (z / (.28 * rough) - .45) * 1.8) + wake * 1.4))
        me.vertices.foreach_set("co", co)
        me.attributes["foam"].data.foreach_set("value", foam)
        me.update()

    def float_boat(t):
        x = -3 + t * .7
        h = lambda dx, dy: wave(x + dx, dy, t, rough)
        boat.location = (x, 0, (h(0, 0) + h(2, 0) + h(-2, 0)) / 3 - .05)
        boat.rotation_euler = (math.atan2(h(0, 1) - h(0, -1), 2) * .7,
                               -math.atan2(h(2, 0) - h(-2, 0), 4) * .8, 0)
    if boat:
        updates.append(float_boat)
    updates.append(update)


def river(updates):
    """River with a flow map: per-vertex flow direction drives two blended noise phases."""
    centre = lambda x: math.sin(x * .16) * 1.6 + 6.5
    m = bpy.data.materials.new("river"); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes.new; L = nt.links.new
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (.01, .07, .075, 1); b.inputs["Roughness"].default_value = .04
    geo = N("ShaderNodeNewGeometry")
    flow = N("ShaderNodeAttribute"); flow.attribute_name = "flow"
    phases = []
    for i in range(2):
        val = N("ShaderNodeValue"); phases.append(val)
        off = N("ShaderNodeVectorMath"); off.operation = "SCALE"
        L(flow.outputs["Vector"], off.inputs[0]); L(val.outputs[0], off.inputs["Scale"])
        sub = N("ShaderNodeVectorMath"); sub.operation = "SUBTRACT"
        L(geo.outputs["Position"], sub.inputs[0]); L(off.outputs[0], sub.inputs[1])
        n = N("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 1.6 + i * .01
        L(sub.outputs[0], n.inputs["Vector"])
        phases.append(n)
    blend = N("ShaderNodeValue")
    mix = N("ShaderNodeMix"); mix.data_type = "FLOAT"
    L(blend.outputs[0], mix.inputs[0]); L(phases[1].outputs["Fac"], mix.inputs[2]); L(phases[3].outputs["Fac"], mix.inputs[3])
    bp = N("ShaderNodeBump"); bp.inputs["Strength"].default_value = .35; bp.inputs["Distance"].default_value = .25
    L(mix.outputs[0], bp.inputs["Height"]); L(bp.outputs["Normal"], b.inputs["Normal"])

    bm = bmesh.new(); cols = []
    for i in range(141):
        x = i - 70
        cols.append([bm.verts.new((x, centre(x) + s, .04)) for s in (-2.6, -1.3, 0, 1.3, 2.6)])
    for a, c in zip(cols, cols[1:]):
        for j in range(4):
            bm.faces.new((a[j], c[j], c[j + 1], a[j + 1]))
    obj = mesh_obj("river", bm, m)
    att = obj.data.attributes.new("flow", "FLOAT_VECTOR", "POINT")
    for i, v in enumerate(obj.data.vertices):
        slope = math.cos(v.co.x * .16) * .16 * 1.6
        d = Vector((1, slope, 0)).normalized() * (1.6 - abs(v.co.y - centre(v.co.x)) * .35)
        att.data[i].vector = d

    def update(t):
        a, c = (t / 2) % 1, (t / 2 + .5) % 1
        phases[0].outputs[0].default_value = a * 2
        phases[2].outputs[0].default_value = c * 2
        blend.outputs[0].default_value = abs(a * 2 - 1)
    updates.append(update)
    return centre


# ---------------------------------------------------------------- rigged characters
BONES = {  # name: (head, tail, parent)
    "hips": ((0, 0, .95), (0, 0, 1.12), None), "spine": ((0, 0, 1.12), (0, 0, 1.55), "hips"),
    "head": ((0, 0, 1.58), (0, 0, 2.05), "spine"),
}
for _s, _n in ((-1, "R"), (1, "L")):
    BONES.update({
        "arm." + _n: ((_s * .3, 0, 1.47), (_s * .4, 0, 1.13), "spine"),
        "fore." + _n: ((_s * .4, 0, 1.13), (_s * .46, 0, .8), "arm." + _n),
        "thigh." + _n: ((_s * .14, 0, .95), (_s * .15, 0, .5), "hips"),
        "shin." + _n: ((_s * .15, 0, .5), (_s * .15, 0, .06), "thigh." + _n),
    })


BODY = {  # torso width, limb thickness, overall height, head size
    "average": (1.0, 1.0, 1.0, 1.0), "slim": (.86, .84, 1.0, 1.0), "heavy": (1.32, 1.22, .98, 1.0),
    "muscular": (1.18, 1.3, 1.05, .96), "child": (.9, .95, .7, 1.22), "tall": (.96, .95, 1.14, .95),
}
FACE = {"oval": (.46, .44, .5), "round": (.5, .46, .48), "square": (.49, .45, .48), "long": (.43, .43, .56)}


def rigged_character(name, look):
    arm = bpy.data.armatures.new(name)
    rig = link(name, arm)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    for bn, (head, tail, parent) in BONES.items():
        b = arm.edit_bones.new(bn); b.head, b.tail = head, tail
        if parent:
            b.parent = arm.edit_bones[parent]
    bpy.ops.object.mode_set(mode="OBJECT")

    wide, limbs, height, headsize = BODY[look["body"]]
    costume = look["costume"]
    def flat(key, color, rough=.6, scale=40, bump=.15, metal=0.0, ao=True):
        return material("%s%s" % (key, tuple(color)), tuple(color), tuple(c * .8 for c in color), rough,
                        metal=metal, scale=scale, bump=bump, ao=ao)
    mats = [material("skin%s" % (look["skin"],), look["skin"], rough=.45, sss=.4, scale=25, bump=.05),  # 0
            flat("top", look["color"], .35 if costume == "armor" else .75, 60, .25,
                 .85 if costume == "armor" else 0),                                                     # 1
            flat("hair", look["hair_color"], .4),                                                       # 2
            flat("bottom", look["color2"], .8, 50),                                                     # 3
            flat("eyewhite", (.85, .85, .85), .25, bump=0, ao=False),                                   # 4
            flat("iris", look["eye_color"], .15, bump=0, ao=False),                                     # 5
            flat("lips", (.32, .05, .045), .4, bump=0),                                                 # 6
            flat("teeth", (.85, .82, .72), .2, bump=0, ao=False),                                       # 7
            flat("gold", (1.0, .6, .12), .22, bump=0, metal=1.0, ao=False)]                             # 8
    bm = bmesh.new(); groups = []

    def part(bone, kind, center, size, mi, axis=None):
        first = len(bm.verts)       # keep indices: BMVert references do not survive later operators
        add_part(bm, kind, center, size, mi, axis)
        groups.append((bone, range(first, len(bm.verts))))

    hw, hd, hh = (v * headsize for v in FACE[look["face"]])
    hz = 1.62 + hh / 2                              # head centre

    def front(x, z, out=0.0):                       # y of the face surface at (x, z)
        k = 1 - (x / (hw / 2)) ** 2 - ((z - hz) / (hh / 2)) ** 2
        return -.01 - hd / 2 * math.sqrt(max(k, .05)) - out

    def face():
        part("head", "cone", (0, 0, 1.6), (.16, .16, .16), 0)
        part("head", "sphere", (0, -.01, hz), (hw, hd, hh), 0)
        if look["face"] == "square":
            part("head", "sphere", (0, -.02, hz - hh * .2), (hw * .93, hd * .88, hh * .5), 0)
        u = hh / .5
        part("head", "sphere", (0, front(0, hz - .04 * u, .01), hz - .04 * u), (.065, .08, .08), 0)   # nose
        for s in (-1, 1):
            part("head", "sphere", (s * hw * .5, 0, hz - .02), (.05, .08, .11), 0)                     # ears
        ew, eh = {"normal": (.09, .065), "big": (.115, .095), "small": (.07, .05),
                  "narrow": (.095, .036)}[look["eyes"]]
        ex, ez = hw * .2, hz + .04 * u
        for s in (-1, 1):
            y = front(s * ex, ez)
            part("head", "sphere", (s * ex, y + .008, ez), (ew, .045, eh), 4)
            part("head", "sphere", (s * ex, y - .012, ez), (eh * .65, .02, eh * .65), 5)
            part("head", "sphere", (s * ex, y - .022, ez), (eh * .28, .012, eh * .28), 2)
        if look["eyebrows"] != "none":
            thick = {"thick": .028, "thin": .009}.get(look["eyebrows"], .017)
            tilt = .45 if look["eyebrows"] == "arched" else .08
            bz = ez + eh / 2 + .028
            for s in (-1, 1):
                part("head", "box", (s * ex, front(s * ex, bz, .004), bz), (.1, .02, thick), 2,
                     (-s * tilt, 0, 1))
        mz = hz - .14 * u
        y = front(0, mz, .002)
        if look["mouth"] == "teeth":
            part("head", "sphere", (0, y + .004, mz), (.15, .03, .072), 6)
            part("head", "box", (0, y - .012, mz + .008), (.1, .012, .026), 7)
        elif look["mouth"] == "smile":
            part("head", "box", (0, y, mz - .006), (.07, .018, .018), 6)
            for s in (-1, 1):
                part("head", "box", (s * .048, front(s * .048, mz, .002), mz + .006), (.045, .018, .018), 6,
                     (-s * .55, 0, 1))
        else:
            part("head", "box", (0, y, mz), (.11, .018, .018), 6)
        return mz, u

    def hair_and_beard(mz, u):
        style = look["hair"]
        covered = {"turban", "crown"} & set(look["accessories"])
        if style != "bald":
            part("head", "sphere", (0, .045, hz + .07 * u), (hw * 1.08, hd * 1.07, hh * .9), 2)
        if style == "long":
            part("head", "sphere", (0, .15, hz - .14), (hw * 1.05, .22, .55), 2)
        elif style == "bun":
            part("head", "sphere", (0, hd * .55, hz + .1), (.2, .2, .18), 2)
        elif style == "ponytail":
            part("head", "sphere", (0, hd * .55, hz + .12), (.12, .14, .12), 2)
            part("head", "cone", (0, hd * .72, hz - .1), (.06, .15, .42), 2, (0, -.3, 1))
        elif style == "curly" and not covered:
            r = random.Random(7)
            for _ in range(34):
                a, e = r.uniform(0, 6.283), r.uniform(.25, 1.5)
                p = (math.cos(a) * math.cos(e) * hw * .52, math.sin(a) * math.cos(e) * hd * .52 + .05,
                     hz + .07 * u + math.sin(e) * hh * .45)
                if p[1] > -.1 or p[2] > hz + .17 * u:
                    part("head", "sphere", p, (.11, .11, .11), 2)
        beard = look["beard"]
        if beard in ("mustache", "goatee", "full"):
            z = mz + .052
            for s in (-1, 1):
                part("head", "sphere", (s * .05, front(s * .05, z, .012), z), (.11, .035, .036), 2,
                     (s * .3, 0, 1))
        if beard in ("goatee", "full"):
            part("head", "sphere", (0, front(0, mz - .08, .012), mz - .085), (.13, .08, .11), 2)
        if beard == "full":
            for i in range(-4, 5):
                x = i * hw * .1
                z = mz - .085 + abs(i) ** 2 * .0085
                part("head", "sphere", (x, front(x, z, .012), z), (.115, .09, .12), 2)

    def accessories(u):
        acc = look["accessories"]
        if "glasses" in acc:
            ez = hz + .04 * u
            y = front(hw * .2, ez, .045)
            for s in (-1, 1):
                x = s * hw * .2
                for dz in (-.052, .052):
                    part("head", "box", (x, y, ez + dz), (.135, .012, .012), 2)
                for dx in (-.066, .066):
                    part("head", "box", (x + dx, y, ez), (.012, .012, .115), 2)
            part("head", "box", (0, y, ez + .02), (hw * .4 - .12, .012, .012), 2)
        top = hz + hh * .36
        if "turban" in acc:
            part("head", "sphere", (0, .02, top + .03), (hw * 1.18, hd * 1.16, .26), 1)
            part("head", "sphere", (0, .02, top + .14), (hw * .7, hd * .7, .18), 1)
        if "crown" in acc:
            part("head", "cone", (0, .02, top + .13), (hw * .8, hw * .88, .13), 8)
            for i in range(8):
                a = i * .785
                part("head", "cone", (math.cos(a) * hw * .41, math.sin(a) * hw * .41 + .02, top + .24),
                     (.07, 0, .12), 8)

    mz, u = face()
    hair_and_beard(mz, u)
    accessories(u)

    # torso and costume
    part("hips", "sphere", (0, 0, 1.0), (.46 * wide, .32 * wide, .3), 3)
    part("spine", "cone", (0, 0, 1.28), (.42 * wide, .52 * wide, .52), 1)
    part("spine", "sphere", (0, 0, 1.5), (.62 * wide, .34 * wide, .24), 1)
    if look["body"] == "heavy":
        part("spine", "sphere", (0, -.05, 1.2), (.56, .46, .4), 1)
    if costume == "kurta":
        part("hips", "cone", (0, 0, .86), (.66 * wide, .46 * wide, .42), 1)
    elif costume == "saree":
        part("hips", "cone", (0, 0, .58), (.74 * wide, .44 * wide, .98), 1)
        part("hips", "cone", (0, 0, .13), (.755 * wide, .73 * wide, .08), 3)
        part("spine", "cone", (.02, -.13 * wide - .04, 1.3), (.15, .15, .62), 3, (.55, 0, 1))
    elif costume == "dhoti":
        part("hips", "cone", (0, 0, .78), (.54 * wide, .47 * wide, .5), 3)
    elif costume == "royal":
        part("hips", "cone", (0, 0, .7), (.76 * wide, .5 * wide, .72), 1)
        part("hips", "cone", (0, 0, 1.08), (.5 * wide, .5 * wide, .09), 8)
        part("spine", "box", (0, .22 * wide, 1.05), (.6 * wide, .05, .95), 3)
        part("spine", "cone", (0, -.01, 1.56), (.36, .24, .08), 8)
    elif costume == "armor":
        part("spine", "box", (0, -.17 * wide, 1.35), (.38 * wide, .1, .34), 1)
        part("hips", "cone", (0, 0, .88), (.62 * wide, .46 * wide, .34), 3)
        for s in (-1, 1):
            part("spine", "sphere", (s * .33 * wide, 0, 1.5), (.24, .26, .17), 8)
    if costume == "casual":
        part("hips", "cone", (0, 0, 1.08), (.46 * wide, .46 * wide, .06), 2)

    for bn, (h, t, _) in BONES.items():
        if bn in ("hips", "spine", "head"):
            continue
        h, t = Vector(h), Vector(t); mid, d = (h + t) / 2, t - h
        if bn.startswith(("arm", "fore")):          # keep arms outside wider torsos
            shift = Vector((math.copysign(max(0, wide - 1) * .22, h.x), 0, 0))
            h, t, mid = h + shift, t + shift, mid + shift
        limb = bn.split(".")[0]
        thick = [v * limbs for v in {"arm": (.15, .12), "fore": (.11, .09), "thigh": (.22, .16),
                                     "shin": (.15, .11)}[limb]]
        bare_legs = costume == "dhoti"
        mi = {"arm": 1, "fore": 1 if costume in ("kurta", "royal") else 0,
              "thigh": 3, "shin": 0 if bare_legs else 3}[limb]
        part(bn, "cone", mid, (thick[0], thick[1], d.length), mi, d)
        part(bn, "sphere", h, (thick[0],) * 3, mi)
        if limb == "fore":
            part(bn, "sphere", t + d.normalized() * .04, (.11, .09, .14), 0)
        if limb == "shin":
            part(bn, "sphere", (t.x, -.07, .06), (.17, .32, .12), 0 if bare_legs else 2)

    body = mesh_obj(name + "_body", bm, mats)
    for bone, ids in groups:
        g = body.vertex_groups.get(bone) or body.vertex_groups.new(name=bone)
        g.add(list(ids), 1.0, "REPLACE")
    body.parent = rig
    body.modifiers.new("rig", "ARMATURE").object = rig
    rig.scale = (height,) * 3
    return rig


def pose(rig, bone, rx=0.0, ry=0.0, rz=0.0):
    """Rotate a bone about the character's own X/Y/Z axes (X swings forward/back)."""
    pb = rig.pose.bones[bone]
    rest = pb.bone.matrix_local.to_quaternion()
    q = (Quaternion((0, 0, 1), rz) @ Quaternion((0, 1, 0), ry) @ Quaternion((1, 0, 0), rx))
    pb.rotation_mode = "QUATERNION"
    pb.rotation_quaternion = rest.inverted() @ q @ rest


def animate_character(rig, spec, index, dur):
    action = spec["action"]
    start = Vector((*spec.get("from", [(-.8 if index % 2 == 0 else .8) * (1 + index // 2), 0]), 0))
    end = spec.get("to")
    if end is None:
        step = {"walk": 1.1, "run": 2.6}.get(action, 0) * dur
        end = Vector((start.x, start.y - step * .6, 0))
    else:
        end = Vector((*end, 0))
    base_z = spec.get("z", 0.0)
    travel = end - start
    heading = math.atan2(travel.x, -travel.y) if travel.length > .01 else 0.0

    def update(t):
        p = min(1.0, t / max(dur, 1e-6))
        rig.location = start + travel * p + Vector((0, 0, base_z))
        rig.rotation_euler.z = heading
        for pb in rig.pose.bones:
            pb.rotation_mode = "QUATERNION"; pb.rotation_quaternion = (1, 0, 0, 0)
        breathe = math.sin(t * 2.2 + index) * .025
        pose(rig, "spine", rx=breathe); pose(rig, "head", rz=math.sin(t * .9 + index) * .12)
        if action in ("walk", "run"):
            fast = action == "run"
            ph = t * (10.5 if fast else 6.0) + index
            amp = .8 if fast else .45
            for s, n in ((1, "L"), (-1, "R")):
                swing = math.sin(ph) * s
                pose(rig, "thigh." + n, rx=swing * amp)
                pose(rig, "shin." + n, rx=max(0, math.cos(ph) * s) * amp * 1.4)
                pose(rig, "arm." + n, rx=-swing * amp * .8)
                pose(rig, "fore." + n, rx=-(1.2 if fast else .25))
            rig.location.z += abs(math.cos(ph)) * (.09 if fast else .04)
            if fast:
                pose(rig, "spine", rx=.22)
        elif action == "wave":
            pose(rig, "arm.L", ry=-2.1); pose(rig, "fore.L", ry=-.7 + math.sin(t * 9) * .4)
        elif action == "talk":
            pose(rig, "head", rx=math.sin(t * 7) * .06, rz=math.sin(t * 1.3) * .2)
            for s, n in ((1, "L"), (-1, "R")):
                pose(rig, "fore." + n, rx=-.7 - .35 * math.sin(t * 3.1 + s))
        elif action == "jump":
            up = max(0, math.sin(t * 4.2))
            rig.location.z += up * .65
            for s, n in ((1, "L"), (-1, "R")):
                pose(rig, "arm." + n, ry=-s * (.4 + up * 2))
                pose(rig, "thigh." + n, rx=-(1 - up) * .35)
                pose(rig, "shin." + n, rx=(1 - up) * .7)
    return update


def import_model(path):
    before = set(bpy.data.objects)
    ext = os.path.splitext(path)[1].lower()
    if ext in (".glb", ".gltf"):
        bpy.ops.import_scene.gltf(filepath=path)
    elif ext == ".fbx":
        bpy.ops.import_scene.fbx(filepath=path)
    else:
        sys.exit("model files must be .glb, .gltf or .fbx")
    new = set(bpy.data.objects) - before
    root = link("model")
    for o in new:
        if o.parent is None:
            o.parent = root
    return root, new


def model_updater(root, new, spec, dur, fps):
    """Move an imported model and loop the motion-capture clip stored inside it."""
    actions = [o.animation_data.action for o in new if o.animation_data and o.animation_data.action]
    for a in actions:
        curves = getattr(a, "fcurves", None)
        if curves is None:
            curves = [c for layer in a.layers for s in layer.strips for bag in s.channelbags for c in bag.fcurves]
        for c in curves:
            c.modifiers.new("CYCLES")
    start = Vector((*spec.get("from", [0, 0]), spec.get("z", 0)))
    end = Vector((*spec.get("to", [start.x, start.y]), start.z))
    root.scale = [spec.get("scale", 1)] * 3
    travel = end - start
    root.rotation_euler.z = math.radians(spec["heading"]) if "heading" in spec else (
        math.atan2(travel.x, -travel.y) if travel.length > .01 else 0)
    return lambda t: setattr(root, "location", start.lerp(end, min(1, t / dur)))


# ---------------------------------------------------------------- objects and particles
def scene_object(spec, base_dir, dur, fps):
    x, y = spec.get("at", [0, 2])
    size = spec.get("size", 1.0)
    if spec.get("file"):
        root, new = import_model(os.path.join(base_dir, spec["file"]))
        return model_updater(root, new, dict(spec, **{"from": spec.get("from", [x, y]), "scale": size}), dur, fps)
    kind = spec.get("type", "sphere")
    color = tuple(spec.get("color", (.6, .15, .08)))
    mat = material("obj%s%s%s" % (color, spec.get("metallic", 0), spec.get("emit", 0)), color, rough=spec.get("roughness", .4),
                   metal=spec.get("metallic", 0), emit=spec.get("emit", 0), scale=5, bump=.15)
    shape = {"sphere": ("sphere", (size,) * 3), "box": ("box", (size,) * 3),
             "cone": ("cone", (size, 0, size * 1.4)), "pillar": ("cone", (size * .5, size * .4, size * 3))}
    if kind not in shape:
        sys.exit("object type must be sphere, box, cone or pillar (or give a model file)")
    half = {"pillar": size * 1.5, "cone": size * .7}.get(kind, size / 2)
    o = prim(shape[kind][0], (x, y, half), shape[kind][1], mat)
    if spec.get("emit"):
        light = bpy.data.lights.new("glow", "POINT"); light.color = color; light.energy = 40 * spec["emit"]
        link("glow", light).parent = o
    if not spec.get("drop"):
        return None

    def update(t):          # gravity with damped bounces
        h, v, left = float(spec["drop"]), 0.0, t
        while left > 0:
            hit = (v + math.sqrt(v * v + 2 * 9.8 * h)) / 9.8
            if left < hit:
                h += v * left - 4.9 * left * left
                break
            left -= hit
            v = (9.8 * hit - v) * .55
            h = 0.0
            if v < .3:
                break
        o.location.z = half + h
    return update


def particles(kind, rng):
    cfg = {  # count, colour, emission, (sx,sy,sz), fall speed, sway
        "dust": (260, (1, .75, .4), 1.5, (.025,) * 3, -.05, .25),
        "mist": (180, (.8, .85, .9), .2, (.03,) * 3, -.03, .4),
        "rain": (1400, (.6, .7, .85), .3, (.008, .008, .35), 9.0, 0),
        "snow": (800, (.9, .92, 1), .3, (.045,) * 3, .8, .35),
        "petals": (180, (1, .25, .35), 0, (.11, .07, .012), .6, .5),
        "leaves": (170, (.5, .25, .02), 0, (.14, .09, .012), .7, .6),
        "fireflies": (90, (.7, 1, .25), 14, (.045,) * 3, 0, .7),
        "embers": (200, (1, .3, .03), 10, (.03,) * 3, -.9, .3),
    }
    if kind == "none":
        return None
    count, color, emit, size, fall, sway = cfg[kind]
    mat = material("p_" + kind, color, rough=.5, bump=0, emit=emit, ao=False)
    bm = bmesh.new(); add_part(bm, "sphere", (0, 0, 0), size)
    me = bpy.data.meshes.new(kind); bm.to_mesh(me); bm.free(); me.materials.append(mat)
    items = []
    for _ in range(count):
        p = Vector((rng.uniform(-16, 16), rng.uniform(-14, 14), rng.uniform(0, 9)))
        o = link(kind, me, p); o["fx"] = 1
        items.append((o, p, rng.random() * 6.283))

    def update(t):
        for o, p, ph in items:
            o.location = (p.x + math.sin(t * 1.3 + ph) * sway, p.y + math.cos(t + ph) * sway,
                          (p.z - fall * t) % 9)
            if kind in ("petals", "leaves"):
                o.rotation_euler = (t * 2 + ph, t * 1.4 + ph, ph)
    return update


# ---------------------------------------------------------------- camera
def smooth(p):
    return p * p * (3 - 2 * p)


def camera_path(kind, p, focus, wide):
    """Camera position and look-at point at progress p (0..1)."""
    e = smooth(p); f = focus
    def at(angle, dist, height, look=f):
        a = math.radians(angle)
        return f + Vector((math.sin(a) * dist * wide, -math.cos(a) * dist * wide, height * wide)), look
    if kind == "orbit":    return at(-40 + 80 * e, 9, 2.2)
    if kind == "reveal":   return at(-15 + 15 * e, 22 - 13 * e, 11 - 9 * e)
    if kind == "flyover":  return at(-55 + 75 * e, 24 - 8 * e, 12 - 4 * e)
    if kind == "crane":    return at(20, 10, .2 + 7 * e)
    if kind == "push_in":  return at(8, 12 - 6 * e, 2.2 - .9 * e)
    if kind == "pull_out": return at(-8, 6 + 14 * e, 1 + 8 * e)
    if kind == "follow":   return at(25 - 10 * e, 8, 1.6)
    if kind == "tracking": return at(-62 + 20 * e, 9, 1.0)
    return at(-12 + 18 * e, 3.6 / wide, .35 / wide, f + Vector((0, 0, .45)))   # closeup


def make_camera(shot, features, portrait, subjects, wide):
    cam = bpy.data.cameras.new("cam")
    cam.lens = 70 if shot["camera"] == "closeup" else 35
    if portrait:
        cam.sensor_fit = "VERTICAL"; cam.sensor_height = 36
    co = link("cam", cam); bpy.context.scene.camera = co
    if features["dof"] and shot["camera"] in ("closeup", "push_in", "follow", "tracking"):
        cam.dof.use_dof = True; cam.dof.aperture_fstop = 1.8
    dur = shot["duration"]

    def update(t):
        pts = [s.location.copy() for s in subjects] or [Vector((0, 4, 1.2))]
        focus = sum(pts, Vector()) / len(pts)
        focus.z = (focus.z if focus.z > .3 else 0) + 1.25
        if shot["camera"] == "closeup" and subjects:
            focus = pts[0] + Vector((0, 0, 1.5))
        pos, look = camera_path(shot["camera"], min(1, t / dur), focus, wide)
        pos.z = max(pos.z, .6)
        pos += Vector((noise.noise(Vector((t * .6, 0, 0))), 0, noise.noise(Vector((0, t * .6, 0))))) * .04  # drone drift
        co.location = pos
        co.rotation_euler = (look - pos).to_track_quat("-Z", "Y").to_euler("XYZ", co.rotation_euler)
        cam.dof.focus_distance = (focus - pos).length
    return co, update


def overlay(cam, text, portrait, y, size, strength, until=None):
    """Title / caption card fixed in front of the lens."""
    curve = bpy.data.curves.new("text", "FONT")
    half_w = 1.0 * 18 / cam.data.lens * (.5625 if portrait else 1)
    curve.body = text; curve.align_x = curve.align_y = "CENTER"
    curve.size = half_w * size
    curve.text_boxes[0].width = half_w * 1.75
    curve.text_boxes[0].x = -half_w * .875
    m = bpy.data.materials.get("ink") or bpy.data.materials.new("ink")
    m.use_nodes = True
    nt = m.node_tree
    if "Emission" not in nt.nodes:
        em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (1, .82, .42, 1)
        em.inputs["Strength"].default_value = strength
        nt.links.new(em.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    curve.materials.append(m)
    o = link("text", curve, (0, half_w * y * (1.6 if portrait else .5), -1.0))
    o.parent = cam
    o.visible_shadow = False
    if until is None:
        return None
    return lambda t: setattr(o, "hide_render", t > until)


# ---------------------------------------------------------------- shot assembly
EXPOSURE = {"dawn": .9, "day": .2, "golden": .8, "sunset": .8, "night": 1.0}
def build_shot(shot, plan, index, base_dir):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    rng = random.Random(plan["seed"] + ["field", "forest", "ocean", "river", "temple", "city", "village"].index(shot["environment"]))
    updates, env, night = [], shot["environment"], shot["time"] == "night"
    clear = lambda x, y: math.hypot(x, y) < 7 or (abs(x) < 6 and -26 < y < 12)
    subjects, boat, wide = [], None, 1.0

    if env == "ocean":
        wood = material("wood", (.12, .045, .012), (.3, .13, .04), .55, scale=7, bump=.5)
        boat = hull_boat(wood, material("mast", (.08, .035, .01), rough=.5))
        ocean(shot, updates, boat)
        wide = 1.25
    else:
        colors = {"forest": ((.025, .07, .012), (.09, .15, .03)), "city": ((.05, .05, .055), (.1, .095, .09)),
                  "village": ((.16, .1, .04), (.28, .2, .09)), "temple": ((.07, .11, .025), (.25, .17, .08))}
        c1, c2 = colors.get(env, ((.07, .13, .02), (.24, .24, .06)))
        if shot["weather"] == "snow":
            c1, c2 = (.62, .66, .74), (.85, .87, .9)
        z_at = ground(c1, c2, height=0 if env == "city" else 2.2 if env == "field" else 1.2)
        if env == "forest":
            plant_trees(rng, 90, clear, z_at)
        elif env == "field":
            plant_trees(rng, 14, lambda x, y: math.hypot(x, y) < 14, z_at)
        elif env == "river":
            centre = river(updates)
            plant_trees(rng, 45, lambda x, y: clear(x, y) or abs(y - centre(x)) < 4.5, z_at)
        elif env == "temple":
            temple(0, 14)
            plant_trees(rng, 45, lambda x, y: clear(x, y) or (abs(x) < 9 and y > 6), z_at)
        elif env == "village":
            for x, y in ((-9, 4), (-7, 11), (0, 14), (7.5, 10), (10, 3), (-13, -3), (13, -5), (5, 19)):
                house(x, y, rng, night)
            plant_trees(rng, 30, lambda x, y: math.hypot(x, y) < 17, z_at)
        elif env == "city":
            for x in (-16, -10, 10, 16):
                for y in range(-6, 30, 5):
                    house(x, y, rng, night, tall=rng.uniform(1.8, 4.5))
            for x in range(-6, 7, 6):
                house(x, 24, rng, night, tall=rng.uniform(2.5, 5))

    # characters
    for i, spec in enumerate(shot["characters"]):
        if env == "ocean" and not spec.get("file"):
            spec = dict(spec, **{"from": [-.4 - i * .9, 0], "to": [-.4 - i * .9, 0], "z": .6,
                                 "action": spec["action"] if spec["action"] in ("talk", "wave") else "idle"})
        if spec.get("file"):
            root, new = import_model(os.path.join(base_dir, spec["file"]))
            up = model_updater(root, new, spec, shot["duration"], plan["fps"])
        else:
            root = rigged_character(spec.get("name", "actor%d" % i), spec["look"])
            up = animate_character(root, spec, i, shot["duration"])
        meshes = [o for o in (new if spec.get("file") else root.children) if o.type == "MESH"]
        apply_masks(meshes, spec["masks"], built_in=not spec.get("file"))
        mark_matte(meshes, i)
        if env == "ocean" and not spec.get("file"):
            root.parent = boat
        else:
            subjects.append(root)
        updates.append(up)
    if boat:
        subjects = [boat]

    for k, o in enumerate(shot["objects"]):
        before = set(bpy.data.objects)
        up = scene_object(o, base_dir, shot["duration"], plan["fps"])
        meshes = [x for x in set(bpy.data.objects) - before if x.type == "MESH"]
        apply_masks(meshes, o["masks"], built_in=False)
        mark_matte(meshes, len(shot["characters"]) + k)
        if up:
            updates.append(up)
    up = particles(shot["particles"], random.Random(plan["seed"] + index))
    if up:
        updates.append(up)
    sky_and_sun(shot, os.path.join(base_dir, plan["hdri"]) if plan["hdri"] else None)
    if plan["features"]["volumetrics"] and plan["render"]["volume"]:
        haze(shot)

    w, h = plan["size"]; portrait = h > w
    cam, up = make_camera(shot, plan["features"], portrait, subjects, wide)
    updates.append(up)
    ink = .8 / 2 ** EXPOSURE[shot["time"]]      # stays readable after the exposure boost
    if plan["title"] and index == 0:
        updates.append(overlay(cam, plan["title"], portrait, .45, .16, ink, until=min(2.5, shot["duration"])))
    if plan["features"]["captions"] and shot["text"]:
        overlay(cam, shot["text"], portrait, -.6, .075, ink)
    return updates


# ---------------------------------------------------------------- render settings and post
def setup_render(plan):
    S = bpy.context.scene; q = plan["render"]; feats = plan["features"]
    S.render.engine = "CYCLES"
    S.render.resolution_x, S.render.resolution_y = plan["size"]
    S.render.resolution_percentage = int(q["scale"] * 100)
    S.render.fps = max(1, round(plan["render_fps"]))
    S.render.use_persistent_data = True
    C = S.cycles
    C.samples = q["samples"]; C.use_adaptive_sampling = True
    C.max_bounces = 6; C.transparent_max_bounces = 24; C.volume_step_rate = 4; C.volume_max_steps = 128
    try:
        import _cycles
        C.use_denoising = bool(_cycles.with_openimagedenoise)
    except (ImportError, AttributeError):
        C.use_denoising = False
    S.render.use_motion_blur = feats["motion_blur"] and plan["quality"] != "preview"
    prefs = bpy.context.preferences.addons["cycles"].preferences       # use a graphics card if there is one
    for kind in ("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"):
        try:
            prefs.compute_device_type = kind; prefs.get_devices()
            if any(d.type == kind for d in prefs.devices):
                for d in prefs.devices:
                    d.use = d.type == kind
                C.device = "GPU"
                break
        except Exception:
            continue
    S.render.image_settings.file_format = "PNG"
    post(S, feats, plan["exposure"] + plan["shot_exposure"])


def set_view(S, *names):
    for n in names:
        try:
            S.view_settings.view_transform = n
            return
        except TypeError:
            pass


def post(S, feats, exposure):
    """Bloom, colour grade and an ACES filmic curve in the compositor."""
    if not hasattr(S, "node_tree"):          # Blender 5+: use its built-in ACES view transform
        set_view(S, "ACES 2.0", "AgX")
        S.view_settings.exposure = exposure
        return
    set_view(S, "Standard")
    S.use_nodes = True; nt = S.node_tree; nt.nodes.clear()
    rl = nt.nodes.new("CompositorNodeRLayers")
    col = rl.outputs["Image"]
    if feats["bloom"]:
        g = nt.nodes.new("CompositorNodeGlare"); g.glare_type = "FOG_GLOW"
        g.threshold = 1.2; g.mix = -.55
        nt.links.new(col, g.inputs["Image"]); col = g.outputs["Image"]
    if feats["grade"]:
        c = nt.nodes.new("CompositorNodeColorBalance")
        c.lift, c.gamma, c.gain = (.98, .99, 1.03), (1.02, 1, .98), (1.06, 1.01, .95)
        nt.links.new(col, c.inputs["Image"]); col = c.outputs["Image"]

    def mix(op, a, b):
        n = nt.nodes.new("CompositorNodeMixRGB"); n.blend_type = op
        for sock, v in ((n.inputs[1], a), (n.inputs[2], b)):
            if isinstance(v, float):
                sock.default_value = (v, v, v, 1)
            else:
                nt.links.new(v, sock)
        return n.outputs["Image"]
    x = mix("MULTIPLY", col, .8 * 2.0 ** exposure)
    top = mix("MULTIPLY", x, mix("ADD", mix("MULTIPLY", x, 2.51), .03))
    bottom = mix("ADD", mix("MULTIPLY", x, mix("ADD", mix("MULTIPLY", x, 2.43), .59)), .14)
    out = nt.nodes.new("CompositorNodeComposite")
    nt.links.new(mix("DIVIDE", top, bottom), out.inputs["Image"])


def bake(updates, frames, fps):
    """Keyframe everything the updaters move, so motion blur sees it and a saved .blend plays back."""
    objs = list(bpy.context.scene.collection.objects)
    rigs = [o for o in objs if o.type == "ARMATURE"]
    state = lambda o: (tuple(o.location), tuple(o.rotation_euler))
    def run(f):
        for up in updates:
            up(f / fps)
    moving = set()
    run(frames[0]); first = {o: state(o) for o in objs}
    for f in (frames[len(frames) // 2], frames[-1], frames[0] + 1):
        run(f)
        moving.update(o for o in objs if state(o) != first[o])
    for f in frames:
        run(f)
        for o in moving:
            o.keyframe_insert("location", frame=f + 1)
            o.keyframe_insert("rotation_euler", frame=f + 1)
        for rig in rigs:
            for pb in rig.pose.bones:
                pb.keyframe_insert("rotation_quaternion", frame=f + 1)


def render(plan, out, base_dir, still=None, blend=None, matte=False):
    fps = plan["render_fps"]
    frames = [max(1, round(s["duration"] * fps)) for s in plan["shots"]]
    out = os.path.abspath(out)
    if still is not None or blend:
        target, start = min(sum(frames) - 1, max(0, int((still or 0) * fps))), 0
        for i, n in enumerate(frames):
            if target < start + n:
                break
            start += n
        todo = [(i, [target - start])]
    else:
        if not shutil.which("ffmpeg"):
            sys.exit("ffmpeg not found")
        todo = [(i, range(n)) for i, n in enumerate(frames)]
    with tempfile.TemporaryDirectory() as tmp:
        count = 0
        for i, local in todo:
            shot = plan["shots"][i]
            print("SHOT %d/%d: %s" % (i + 1, len(frames),
                  ", ".join(shot[k] for k in ("environment", "time", "weather", "camera", "particles"))), flush=True)
            updates = build_shot(shot, plan, i, base_dir)
            plan["shot_exposure"] = EXPOSURE[shot["time"]]
            setup_render(plan)
            if matte:
                to_matte()
            S = bpy.context.scene
            S.frame_start, S.frame_end = 1, frames[i]
            blur = S.render.use_motion_blur
            if blend:
                bake(updates, range(frames[i]), fps)
            elif blur:
                bake(updates, range(max(0, local[0] - 1), local[-1] + 2), fps)
            for f in local:
                S.frame_set(f + 1)           # drives clips inside imported models
                for up in updates:
                    up(f / fps)
                if blend:
                    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(blend))
                    return
                count += 1
                S.render.filepath = out if still is not None else os.path.join(tmp, "f%05d.png" % count)
                bpy.ops.render.render(write_still=True)
        if still is not None:
            return
        smooth_motion = ",tpad=stop_mode=clone:stop_duration=1,minterpolate=fps=%s" % plan["fps"] if plan["fps"] != fps else ""
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-i", os.path.join(tmp, "f%05d.png")]
        if plan["audio"]:
            cmd += ["-i", os.path.join(base_dir, plan["audio"]), "-af", "apad", "-c:a", "aac"]
        cmd += ["-t", str(count / fps), "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2" + smooth_motion,
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", out]
        subprocess.run(cmd, check=True)
