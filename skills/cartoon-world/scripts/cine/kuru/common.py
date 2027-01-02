"""Shared helpers for the Kurukshetra models. Every model faces +X, feet on z = 0."""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix, Quaternion
from cine import engine

V = Vector
link, mesh_obj, add_part = engine.link, engine.mesh_obj, engine.add_part


def mat(name, c1, c2=None, rough=.6, metal=0.0, scale=4.0, bump=.3, sss=0.0, emit=0.0):
    return engine.material("k_" + name, c1, c2, rough, metal, scale, bump, sss, emit, ao=False)


def masked(m, name, kind, color, amount=.4, scale=1.0):
    """A copy of material m with a detail mask painted on it."""
    key = f"{m.name}_{name}"
    if key in bpy.data.materials:
        return bpy.data.materials[key]
    c = m.copy(); c.name = key
    engine.paint_mask(c, {"type": kind, "color": color, "amount": amount, "scale": scale, "area": "all"})
    return c


def empty(name, loc=(0, 0, 0), parent=None):
    o = link(name, None, loc)
    o.parent = parent
    return o


def parts(name, items, m, parent=None, loc=(0, 0, 0), smooth=True, remesh=0.0, smooth_iter=0, bevel=0.0):
    """One mesh from [(kind, center, size[, axis])]. remesh > 0 fuses the parts into one skin."""
    bm = bmesh.new()
    for it in items:
        add_part(bm, it[0], it[1], it[2], 0, it[3] if len(it) > 3 else None)
    o = mesh_obj(name, bm, m, loc, smooth)
    o.parent = parent
    if remesh:
        md = o.modifiers.new("remesh", "REMESH"); md.mode = "VOXEL"; md.voxel_size = remesh
        md.use_smooth_shade = True
        if smooth_iter:
            sm = o.modifiers.new("smooth", "SMOOTH"); sm.iterations = smooth_iter; sm.factor = .6
        bake(o)
    if bevel:
        md = o.modifiers.new("bevel", "BEVEL"); md.width = bevel; md.segments = 2
    return o


def bake(o):
    """Apply all modifiers, so copies of the mesh are cheap."""
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    old = o.data
    o.modifiers.clear(); o.data = me
    if old.users == 0:
        bpy.data.meshes.remove(old)


def limb(name, a, b, ra, rb, m, parent=None):
    """A rounded tapered segment from a to b."""
    a, b = V(a), V(b); d = b - a
    return parts(name, [("cone", (a + b) / 2, (2 * ra, 2 * rb, d.length), d),
                        ("sphere", a, (2 * ra,) * 3), ("sphere", b, (2 * rb,) * 3)], m, parent,
                 remesh=max(.012, min(ra, rb) * .45), smooth_iter=2)


def lathe(name, profile, m, parent=None, loc=(0, 0, 0), seg=32, pleat=0.0, pleats=14, flat=1.0, cap=False):
    """Surface of revolution from [(radius, z)]; pleat waves the radius like cloth folds."""
    bm = bmesh.new(); rings = []
    for i, (r, z) in enumerate(profile):
        f = i / max(1, len(profile) - 1)
        ring = []
        for k in range(seg):
            a = 2 * math.pi * k / seg
            rr = r * (1 + pleat * math.sin(a * pleats) * (1 - .4 * f))
            ring.append(bm.verts.new((rr * math.cos(a) * flat, rr * math.sin(a), z)))
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for k in range(seg):
            bm.faces.new((a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]))
    if cap:
        bm.faces.new(rings[0]); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = mesh_obj(name, bm, m, loc)
    o.parent = parent
    return o


def tube(name, points, radius, m, parent=None, taper=None, resolution=8):
    """A smooth curve with thickness. taper = radius factor per point."""
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"
    cu.bevel_depth = radius; cu.bevel_resolution = 3; cu.resolution_u = resolution; cu.use_fill_caps = True
    sp = cu.splines.new("BEZIER"); sp.bezier_points.add(len(points) - 1)
    for i, (bp, p) in enumerate(zip(sp.bezier_points, points)):
        bp.co = p; bp.handle_left_type = bp.handle_right_type = "AUTO"
        if taper:
            bp.radius = taper[i]
    cu.materials.append(m)
    o = link(name, cu); o.parent = parent
    return o


def ring(name, center, radius, thick, m, parent=None, axis=(0, 0, 1), flat=1.0):
    """A torus-like band (necklace, armlet, wheel rim)."""
    q = V((0, 0, 1)).rotation_difference(V(axis).normalized())
    n = 24
    pts = [V(center) + q @ V((radius * flat * math.cos(2 * math.pi * k / n), radius * math.sin(2 * math.pi * k / n), 0))
           for k in range(n)]
    o = tube(name, pts, thick, m, parent, resolution=4)
    o.data.splines[0].use_cyclic_u = True
    return o


def aim(o, direction, up=(1, 0, 0)):
    """Point the object's -Z axis along direction, keeping its +X near `up`."""
    z = -V(direction).normalized()
    x = V(up) - z * V(up).dot(z)
    if x.length < 1e-4:
        x = V((0, 1, 0)) - z * z.y
    x.normalize(); y = z.cross(x)
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = Matrix((x, y, z)).transposed().to_quaternion()


def two_bone(root, target, la, lb, pole):
    """Elbow / knee position for a two-segment limb; returns (mid, end)."""
    root, target = V(root), V(target)
    d = target - root
    dist = min(max(d.length, abs(la - lb) + 1e-3), la + lb - 1e-3)
    n = d.normalized()
    side = V(pole) - n * V(pole).dot(n)
    side = side.normalized() if side.length > 1e-4 else V((0, 0, 1))
    a = (la * la - lb * lb + dist * dist) / (2 * dist)
    h = math.sqrt(max(0.0, la * la - a * a))
    return root + n * a + side * h, root + n * dist


def smooth(x):
    x = max(0.0, min(1.0, x))
    return x * x * x * (x * (x * 6 - 15) + 10)


def lerp(a, b, t):
    return a + (b - a) * t


def copy_tree(root, parent=None):
    """Linked duplicate of an object hierarchy (shares mesh data, so it is cheap)."""
    o = root.copy()
    bpy.context.scene.collection.objects.link(o)
    o.parent = parent
    for c in root.children:
        copy_tree(c, o)
    return o


def tree_objects(root):
    yield root
    for c in root.children:
        yield from tree_objects(c)
