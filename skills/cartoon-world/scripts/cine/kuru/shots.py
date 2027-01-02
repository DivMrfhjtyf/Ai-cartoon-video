"""Places everything, animates the heroes, and holds the six camera shots (30 s, 40 fps)."""
import math, os, random, shutil, subprocess, sys, time
from mathutils.bvhtree import BVHTree
from cine.kuru.common import *
from cine.kuru import army, chariot, people, studio, weapons, world

FPS, TOTAL = 40, 30.0
#         start, end, name
SHOTS = ((0, 5, "drone opening"), (5, 11, "low chariot tracking"), (11, 17, "orbit"),
         (17, 21, "close-up of Arjuna"), (21, 25, "close-up of Krishna"), (25, 30, "rising pull-out"))
DECK = chariot.DECK
KX, AX = .66, -.42          # where Krishna and Arjuna stand on the deck


def path(t):
    """Chariot position along X: waits, drives out, slows and stops at 0."""
    return -20 + 20 * smooth((t - 5) / 8)


def ramp(t, a, b):
    return smooth((t - a) / (b - a))


class Scene:
    def __init__(self):
        world.sky(); world.ground()
        studio.sun("sunlight", world.SUN, 3.4, (1, .68, .4), 2)
        studio.sun("skyfill", (-.35, -1, .6), .9, (.6, .7, 1), 30)
        self.armies()
        self.car = chariot.Chariot()
        root = self.car.root
        # a low seat for Arjuna
        parts("seat", [("box", (-.8, 0, DECK + .2), (.42, .7, .4))],
              mat("harness", (.4, .015, .02), (.5, .04, .03), rough=.7, scale=60, bump=.4), root, smooth=False, bevel=.05)
        self.krishna = people.Figure("krishna"); self.arjuna = people.Figure("arjuna")
        for fig, x in ((self.krishna, KX), (self.arjuna, AX)):
            fig.root.parent = root; fig.root.location = (x, 0, DECK)
        self.bow = weapons.bow(); self.bow.parent = root
        self.spare = weapons.quiver("quiver_aside", root)
        self.spare.location = (-.25, .62, DECK); self.spare.rotation_euler = (0, 0, 1.0)
        self.on_back = list(tree_objects(bpy.data.objects["arjuna_quiver"]))
        self.aside = list(tree_objects(self.spare))
        self.birds = world.Birds(); self.dust = world.Dust(path)

    def armies(self):
        rnd = random.Random(5)
        self.flags = []
        for side, sgn, facing in (("pandava", -1, 0.0), ("kaurava", 1, math.pi)):
            meshes = army.soldier_meshes(side)
            for row in range(7):
                for col in range(25):
                    x = sgn * (30 + row * 2.5) + rnd.uniform(-.35, .35)
                    y = (col - 12) * 2.3 + rnd.uniform(-.35, .35)
                    army.place_soldier(meshes[(col // 5 + row) % 3], x, y, facing + rnd.uniform(-.12, .12),
                                       rnd.uniform(.94, 1.05))
            colors = ((.55, .03, .02), (.75, .3, .02), (.62, .55, .4)) if side == "pandava" else ((.02, .05, .3), (.04, .18, .12), (.2, .04, .24))
            for i in range(10):
                self.flags.append((army.flag(f"{side}_flag{i}", sgn * (31.5 + 12 * (i % 2)), (i - 4.5) * 6.2, 4.2 + .5 * (i % 3), colors[i % 3]), i * .9))
        # elephants on the wings; Duryodhana's armoured one on the Kaurava side
        plain = army.elephant("elephant"); armored = army.elephant("duryodhana", True, (.04, .05, .3))
        rider = army.soldier_meshes("kaurava")[1]
        for i, (src, x, y) in enumerate(((plain, -35, 33), (plain, -35, -33), (plain, 36, 33), (armored, 33, -14))):
            o = src if src is armored or i == 0 else copy_tree(src)
            o.location = (x, y, 0); o.rotation_euler.z = 0 if x < 0 else math.pi
            m = army.place_soldier(rider, -.15, 0, 0, name="rider"); m.parent = o; m.location.z = 3.18
        # background chariots: (x, y, body colour, horse coat, banner colour)
        white = ((.75, .74, .7), (.9, .88, .84), (.7, .68, .62))
        red = ((.3, .05, .02), (.45, .1, .03), (.15, .03, .01))
        bay = ((.14, .06, .025), (.24, .11, .04), (.03, .015, .008))
        kinds = {"pandava": ((.2, .06, .02), bay, (.55, .03, .02)),
                 "bhishma": ((.5, .45, .36), white, (.75, .72, .66)),
                 "drona": ((.75, .45, .08), red, (.5, .1, .02))}
        made = {}
        for kind, x, y in (("pandava", -27, 11), ("pandava", -27, -12), ("pandava", -28, 23),
                           ("bhishma", 27, 6), ("drona", 27, 19), ("drona", 28, -27)):
            if kind not in made:
                body, coat, flagc = kinds[kind]
                c = chariot.Chariot(kind, horses=2, coat=coat, body=body, device=flagc, canopy=False)
                c.pose()
                r = army.place_soldier(army.soldier_meshes("pandava" if x < 0 else "kaurava")[1], .1, 0, 0, name=kind + "_rider")
                r.parent = c.root; r.location.z = DECK
                if kind == "bhishma":
                    white_m = mat("whitecloth", (.75, .72, .66), (.85, .82, .76), rough=.8, scale=50, bump=.3)
                    limb(kind + "_upole", (-.7, 0, DECK), (-.7, 0, 3.3), .03, .025, white_m, c.root)
                    lathe(kind + "_umbrella", [(.95, 0), (.7, .16), (.35, .28), (.02, .33)], white_m, c.root, loc=(-.7, 0, 3.25))
                self.flags.append((c.banner, len(made) * 1.7))
                made[kind] = o = c.root
            else:
                o = copy_tree(made[kind])
            o.location = (x, y, 0); o.rotation_euler.z = 0 if x < 0 else math.pi

    # -------------------------------------------------------- animation
    def heroes(self, t):
        moving = (path(t + .05) - path(t)) / .05
        sway = .012 * min(1, moving / 3) * math.sin(t * 11)
        # Krishna: reins in hand; turns back to Arjuna in shot 5
        turn = ramp(t, 21.6, 23.2)
        hands = {s: V(chariot.REIN_HANDS[i]) - V((KX, 0, DECK)) for i, s in enumerate(("L", "R"))}
        self.krishna.pose(hip=(sway, 0, people.HIP - .01), lean=3 + 2 * min(1, moving / 3), twist=-50 * turn,
                          head=(-82 * turn + 3 * math.sin(t * .7) * (1 - turn), 3 + 4 * turn),
                          hands=hands, feet={"L": (.06, .14, people.ANKLE), "R": (-.08, -.14, people.ANKLE)})
        # Arjuna
        lower = ramp(t, 18.6, 20.6)
        put = ramp(t, 25.0, 26.4)          # lays the bow down
        sit = ramp(t, 26.2, 28.2)
        raise_ = ramp(t, 13.6, 15.2) * (1 - lower)
        grip = V((.27, .34, 1.08)).lerp(V((.3, .34, 1.28)), raise_).lerp(V((.34, .32, .86)), lower)
        tilt = math.radians(34) * lower
        scan = math.sin((t - 17) * 1.9) * 9 * (1 - lower) if 17 < t < 25 else 0
        left = grip.lerp(V((.38, .33, .45)), put).lerp(V((-.06, .19, .62)), sit)
        right = V((.05, -.29, people.HIP - .06)).lerp(V((-.04, -.17, .64)), sit)
        hip = V((sway, 0, people.HIP)).lerp(V((-.36, 0, .56)), sit)
        lean = 2 * lower + 26 * put * (1 - sit) + 14 * sit
        self.arjuna.pose(hip=hip, lean=lean, head=(scan, 2 + 14 * lower + 10 * sit),
                         hands={"L": left, "R": right},
                         feet={"L": (.07, .13, people.ANKLE), "R": (-.05, -.13, people.ANKLE)})
        # the bow: in his left hand, then flat on the deck
        held = V((AX, 0, DECK)) + grip + V((.02, 0, -.06))
        if put > 0:
            held = V((AX, 0, DECK)) + left + V((.02, 0, -.06))
        flat = V((-.1, .58, DECK + .035))
        k = ramp(t, 25.2, 26.4)
        self.bow.location = held.lerp(flat, k)
        self.bow.rotation_mode = "QUATERNION"
        from mathutils import Euler
        self.bow.rotation_quaternion = Euler((0, tilt, 0)).to_quaternion().slerp(
            Euler((math.pi / 2, 0, math.pi / 2)).to_quaternion(), k)
        for o in self.on_back:
            o.hide_render = o.hide_viewport = t >= 25
        for o in self.aside:
            o.hide_render = o.hide_viewport = t < 25

    def update(self, t):
        x = path(t)
        speed = (path(t + .025) - path(t - .025)) / .05
        self.car.root.location = (x, 0, 0)
        self.car.pose(dist=x + 20, speed=speed, t=t)
        self.heroes(t)
        for cloth, ph in self.flags:
            chariot.wave(cloth, t, phase=ph)
        self.birds.update(t); self.dust.update(t)
        self.camera(t)

    # -------------------------------------------------------- cameras
    def camera(self, t):
        i = shot_at(t)
        a, b = SHOTS[i][:2]
        p = (t - a) / (b - a); e = p * p * (3 - 2 * p)
        cx = path(t)
        head = lambda x: V((cx + x, 0, DECK + 1.74))
        if i == 0:
            pos = V((-64, -50, 25)).lerp(V((-43, -31, 12)), e); look = V((0, 8, 1)).lerp(V((-16, 0, 2)), e); lens = 32
        elif i == 1:
            pos = V((cx + 6.6, -5.6, .55)).lerp(V((cx + 1.2, -6.4, 1.15)), e); look = V((cx + 1.7, 0, 1.35)); lens = 30
        elif i == 2:
            ang = math.radians(196 + 148 * e)
            pos = V((cx + 1.2 + 10.5 * math.cos(ang), 10.5 * math.sin(ang), 2.6 + .8 * math.sin(math.pi * e)))
            look = V((cx + 1.0, 0, 2.15)); lens = 35
        elif i == 3:
            look = head(AX) + V((0, 0, -.07))
            pos = head(AX) + V((1.85, -1.5, .02)).lerp(V((1.5, -1.22, 0)), e); lens = 68
        elif i == 4:
            look = head(KX) + V((-.06, 0, .05))
            pos = head(KX) + V((-.35, -2.35, .03)).lerp(V((-.5, -2.0, .03)), e); lens = 58
        else:
            pos = V((cx + 4.5, -7.5, 3.2)).lerp(V((cx + 1, -66, 30)), e); look = V((cx + .3, 0, 2.2)).lerp(V((0, 5, 0)), e); lens = lerp(38, 24, e)
        studio.camera(pos, look, lens)
        cam = bpy.context.scene.camera.data
        cam.dof.use_dof = i in (3, 4)
        cam.dof.focus_distance = (look - pos).length
        cam.dof.aperture_fstop = 1.8
        cam.clip_end = 1500


def shot_at(t):
    return next((i for i, (a, b, _) in enumerate(SHOTS) if a <= t < b), len(SHOTS) - 1)


def check(scene):
    """Report things that float, sink or cross through each other."""
    bad = []
    def bounds(o):
        dg = bpy.context.evaluated_depsgraph_get()
        ev = o.evaluated_get(dg); me = ev.to_mesh()
        pts = [ev.matrix_world @ v.co for v in me.vertices]; ev.to_mesh_clear()
        return pts
    def tree(objs):
        verts, faces = [], []
        dg = bpy.context.evaluated_depsgraph_get()
        for o in objs:
            ev = o.evaluated_get(dg); me = ev.to_mesh()
            base = len(verts)
            verts += [ev.matrix_world @ v.co for v in me.vertices]
            faces += [[base + i for i in p.vertices] for p in me.polygons]
            ev.to_mesh_clear()
        return BVHTree.FromPolygons(verts, faces)
    O = bpy.data.objects
    for t in (0, 7, 9, 12, 15, 20, 23, 27, 29.9):
        scene.update(t); bpy.context.view_layer.update()
        low = lambda names: min(min(p.z for p in bounds(O[n])) for n in names)
        wheels = low([o.name for o in O if o.name.startswith("chariot_wheel") and "_tyre" in o.name])
        hoofs = [low([o.name]) for o in O if o.name.startswith("chariot_horse") and "hoof" in o.name]
        soles = [low([o.name]) - DECK for o in O if o.name.split(".")[0] in ("krishna_soleL", "krishna_soleR", "arjuna_soleL", "arjuna_soleR")]
        if abs(wheels) > .04: bad.append(f"t={t}: wheels at {wheels:.3f} m")
        if min(hoofs) < -.04 or min(hoofs) > .06: bad.append(f"t={t}: lowest hoof at {min(hoofs):.3f} m")
        if min(soles) < -.03 or max(soles) > .03: bad.append(f"t={t}: feet {min(soles):.3f}..{max(soles):.3f} m from the floor")
        solid = [o for o in O if o.type == "MESH" and o.name.split("_")[-1].split(".")[0] in
                 ("deck", "panel", "shield", "seat") and o.name.startswith(("chariot", "seat"))]
        solid.append(O["seat"])
        car = tree(solid)
        for who in ("krishna", "arjuna"):
            body = [o for o in O if o.type == "MESH" and o.name.startswith(who) and
                    o.name.split(".")[0].split("_")[1].startswith(("torso", "head", "thigh", "shin", "upper", "forearm", "hand", "cuirass"))]
            for o in body:
                hit = tree([o]).overlap(car)
                sitting = t >= 26 and ("thigh" in o.name or "hand" in o.name or "forearm" in o.name)
                if hit and not sitting:
                    bad.append(f"t={t}: {o.name} crosses the chariot")
        k = tree([o for o in O if o.type == "MESH" and o.name.startswith(("krishna_torso", "krishna_head"))])
        a = tree([o for o in O if o.type == "MESH" and o.name.startswith(("arjuna_torso", "arjuna_head"))])
        if k.overlap(a): bad.append(f"t={t}: the two figures overlap")
    print("CHECK:", len(bad), "problems")
    for line in bad:
        print("  ", line)


def run(args):
    scene = Scene()
    S = bpy.context.scene
    if args.check:
        check(scene); return
    preview = args.preview
    if args.still is not None:
        studio.render_setup(960, 540, 20)
        for n in args.still:
            a, b = SHOTS[n - 1][:2]
            scene.update(a + (b - a) * args.at)
            S.render.filepath = os.path.abspath(args.out.replace("{n}", str(n)))
            bpy.ops.render.render(write_still=True)
        return
    studio.render_setup(426, 240, 8) if preview else studio.render_setup(1280, 720, 24)
    os.makedirs(args.frames, exist_ok=True)
    total = int(TOTAL * FPS)
    first, last = args.range or (1, total)
    step = 4 if preview else 1
    start, done = time.time(), 0
    for f in range(first, last + 1, step):
        out = os.path.join(os.path.abspath(args.frames), f"f{(f - 1) // step + 1:04d}.png")
        if os.path.exists(out):
            continue
        scene.update((f - 1) / FPS)
        S.render.filepath = out + ".tmp.png"
        bpy.ops.render.render(write_still=True)
        os.replace(out + ".tmp.png", out)
        done += 1
        if done % 10 == 0:
            print(f"PROGRESS frame {f}/{total}, {(time.time() - start) / done:.1f} s each", flush=True)
    print(f"DONE {done} frames in {time.time() - start:.0f} s")
