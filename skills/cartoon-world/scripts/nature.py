"""Grass blades and craggy rocks. A few meshes are built once and instanced many times,
so thousands of copies cost little memory."""
import bpy, bmesh, math
from mathutils import Vector, noise

def place(name, mesh, loc, scale, rz, tilt=(0, 0)):
    o = bpy.data.objects.new(name, mesh); bpy.context.scene.collection.objects.link(o)
    o.location, o.scale, o.rotation_euler = loc, scale, (tilt[0], tilt[1], rz)
    return o

def clump(name, rng, m, blades=28):
    """One tuft of tapered, bent blades."""
    verts, faces = [], []
    for _ in range(blades):
        r, a = .16*math.sqrt(rng.random()), rng.random()*6.283
        base = Vector((r*math.cos(a), r*math.sin(a), 0))
        d = rng.random()*6.283
        lean = Vector((math.cos(d), math.sin(d), 0)); side = Vector((-lean.y, lean.x, 0))
        h, bend, w = rng.uniform(.14, .34), rng.uniform(.03, .16), rng.uniform(.007, .014)
        n = len(verts)
        for k in range(4):
            t = k/3
            p = base + lean*(bend*t*t) + Vector((0, 0, h*(t - .25*t*t)))
            verts += [p - side*w*(1-t*.9), p + side*w*(1-t*.9)]
        faces += [(n+2*k, n+2*k+1, n+2*k+3, n+2*k+2) for k in range(3)]
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.materials.append(m)
    return me

def rock_mesh(name, rng, m):
    """Icosphere pushed in and out by layered noise, flat-bottomed."""
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1)
    off = Vector((rng.random()*50, rng.random()*50, rng.random()*50))
    for v in bm.verts:
        n = noise.fractal(v.co*1.3 + off, .8, 2.0, 5)
        crack = noise.noise(v.co*3.1 + off)
        v.co *= 1 + .38*n - .12*abs(crack)
        v.co.z = max(v.co.z*.65, -.25)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(m)
    return me

def blocked(x, y):
    """Path, pond and temple footprints stay clear."""
    return (abs(y) < 1.75 or (abs(x) < 8.7 and -10.8 < y < -3.2)
            or (abs(x) < 7 and 12 < y < 25) or (abs(abs(x)-17.5) < 4.5 and 20 < y < 30))

def grass(count, rng, mats):
    meshes = [clump(f"clump{i}", rng, mats[i % len(mats)]) for i in range(9)]
    done = 0
    while done < count:
        if done % 4 == 0: x, y = rng.uniform(-30, 30), rng.uniform(-24, 32)
        else:             x, y = rng.uniform(-15, 15), rng.uniform(-17, 12)   # denser near the camera
        if blocked(x, y): continue
        s = rng.uniform(.7, 1.35)
        place("grass", rng.choice(meshes), (x, y, 0), (s, s, s*rng.uniform(.8, 1.2)), rng.random()*6.283)
        done += 1

def rocks(count, rng, m):
    meshes = [rock_mesh(f"rock{i}", rng, m) for i in range(6)]
    done = 0
    while done < count:
        x, y = rng.uniform(-24, 24), rng.uniform(-18, 22)
        edge = done % 3 == 0                                   # pebbles lining the path
        if edge: x, y = rng.uniform(-20, 20), rng.choice((-1, 1))*rng.uniform(1.6, 2.1)
        elif blocked(x, y): continue
        s = rng.uniform(.04, .12) if edge or rng.random() < .85 else rng.uniform(.25, .6)
        place("rock", rng.choice(meshes), (x, y, s*.1), (s, s*rng.uniform(.7, 1.3), s),
              rng.random()*6.283, (rng.uniform(-.2, .2), rng.uniform(-.2, .2)))
        done += 1
