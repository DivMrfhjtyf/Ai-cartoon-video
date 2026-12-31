"""Carved stone temple: stepped plinth, stairway, pillared porch, doorway arch,
moulded tiers with niches and dentils, corner turrets and a gold kalash."""
import bpy, math

def _mesh(kind, m, **kw):
    getattr(bpy.ops.mesh, f"primitive_{kind}_add")(**kw)
    o = bpy.context.object; me = o.data; me.materials.append(m)
    bpy.data.objects.remove(o)
    return me

class Kit:
    """Unit shapes shared by every block, so detail stays cheap."""
    def __init__(k, stone, dark, gold):
        k.stone, k.dark, k.gold = stone, dark, gold
        k.cache = {}

    def put(k, shape, m, loc, scale, rot=(0, 0, 0), bevel=0):
        key = (shape, m.name)
        if key not in k.cache:
            args = {"cube": dict(size=1), "cylinder": dict(vertices=20, radius=.5, depth=1),
                    "uv_sphere": dict(segments=24, ring_count=12, radius=.5),
                    "cone": dict(vertices=20, radius1=.5, radius2=0, depth=1),
                    "torus": dict(major_radius=.5, minor_radius=.09)}[shape]
            k.cache[key] = _mesh(shape, m, **args)
        o = bpy.data.objects.new("temple", k.cache[key]); bpy.context.scene.collection.objects.link(o)
        o.location, o.scale, o.rotation_euler = loc, scale, rot
        if bevel:                                   # worn edges; width follows the block's scale
            mod = o.modifiers.new("bevel", "BEVEL"); mod.width = bevel/max(scale); mod.segments = 2
        return o

    def block(k, loc, size, m=None): return k.put("cube", m or k.stone, loc, size, bevel=.06)

def build(x, y, s, stone, dark, gold):
    k = Kit(stone, dark, gold)
    W, D = 6.0*s, 4.2*s
    for i in range(3):                                            # plinth
        k.block((x, y, (.1+i*.2)*s), (W*1.3-i*.45*s, D*1.35-i*.45*s, .2*s))
    front = y - D*1.35/2
    for i in range(4):                                            # stairs
        k.block((x, front-(.7-i*.22)*s, (.075+i*.075)*s), (2.2*s, .24*s, (.15+i*.15)*s))
    z = .6*s
    k.block((x, y+.3*s, z+1.0*s), (W*.86, D*.72, 2.0*s))           # sanctum wall
    face = y + .3*s - D*.36
    k.block((x, face-.04*s, z+.7*s), (1.0*s, .1*s, 1.4*s), k.dark)   # doorway
    k.put("cylinder", k.dark, (x, face-.04*s, z+1.4*s), (1.0*s, 1.0*s, .1*s), (math.pi/2, 0, 0))
    k.put("torus", k.stone, (x, face-.1*s, z+1.4*s), (1.3*s, 1.3*s, 1.3*s), (math.pi/2, 0, 0))
    porch = face - .75*s
    for px in (-2.4, -1.45, -.72, .72, 1.45, 2.4):                # pillars
        X = x + px*s
        k.block((X, porch, z+.09*s), (.44*s, .44*s, .18*s))
        k.put("cylinder", k.stone, (X, porch, z+.95*s), (.26*s, .26*s, 1.56*s))
        for h in (.26, .5, 1.45, 1.66):
            k.put("torus", k.stone, (X, porch, z+h*s), (.3*s,)*3)
        k.block((X, porch, z+1.82*s), (.46*s, .46*s, .18*s))
    k.block((x, porch+.35*s, z+2.05*s), (W*.92, 1.35*s, .28*s))     # porch roof

    top = z + 2.19*s
    for i, w in enumerate((5.2, 4.2, 3.3, 2.45, 1.7)):
        W, D, h = w*s, w*s*.68, .92*s
        base = top + i*1.18*s
        k.block((x, y+.3*s, base+h/2), (W*.9, D*.9, h))
        for j, (grow, t) in enumerate(((1.0, .1), (1.1, .09), (1.02, .07))):   # cornice mouldings
            k.block((x, y+.3*s, base+h+(.05+j*.09)*s), (W*grow, D*grow, t*s))
        f = y + .3*s - D*.45
        n = max(3, int(w*1.2))
        for c in range(n):                                        # arched niches
            X = x - W*.36 + W*.72*c/(n-1)
            k.block((X, f-.015*s, base+.36*s), (.24*s, .05*s, .44*s), k.dark)
            k.put("cylinder", k.dark, (X, f-.015*s, base+.58*s), (.24*s, .24*s, .05*s), (math.pi/2, 0, 0))
            k.put("torus", k.stone, (X, f-.05*s, base+.58*s), (.31*s,)*3, (math.pi/2, 0, 0))
        for c in range(int(w*5)):                                 # dentils
            X = x - W*.5 + W*c/max(1, int(w*5)-1)
            k.block((X, y+.3*s-D*.52, base+h-.02*s), (.08*s, .1*s, .12*s))
        for sx in (-1, 1):                                        # corner turrets
            for sy in (-1, 1):
                X, Y = x+sx*W*.47, y+.3*s+sy*D*.47
                k.block((X, Y, base+h+.36*s), (.26*s, .26*s, .2*s))
                k.put("uv_sphere", k.stone, (X, Y, base+h+.55*s), (.3*s, .3*s, .24*s))
                k.put("cone", k.gold, (X, Y, base+h+.76*s), (.07*s, .07*s, .22*s))
    crown = top + 5*1.18*s
    k.put("torus", k.stone, (x, y+.3*s, crown+.12*s), (1.45*s, 1.45*s, 2.2*s))
    k.put("uv_sphere", k.gold, (x, y+.3*s, crown+.55*s), (1.1*s, 1.1*s, .8*s))
    k.put("uv_sphere", k.gold, (x, y+.3*s, crown+1.05*s), (.5*s, .5*s, .4*s))
    k.put("cone", k.gold, (x, y+.3*s, crown+1.55*s), (.16*s, .16*s, .8*s))
