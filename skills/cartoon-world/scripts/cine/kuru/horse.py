"""A horse, withers about 1.6 m, with a trot in which planted hooves do not slide."""
import math
from cine.kuru.common import *

STRIDE, DUTY = 2.0, .5
#            name  pivot x, y, z      upper lower  knee direction  phase
LEGS = (("FL", (.47, .17, 1.07), .53, .49, -.0, 0.0), ("FR", (.47, -.17, 1.07), .53, .49, -.0, .5),
        ("HL", (-.55, .18, 1.13), .57, .55, -1, .5), ("HR", (-.55, -.18, 1.13), .57, .55, -1, 0.0))
HOOF = .1


class Horse:
    def __init__(self, name, coat=(.78, .76, .72), coat2=(.9, .89, .85), hair=(.7, .66, .57), dress=True, patches=True):
        skin = mat(name + "_coat", coat, coat2, rough=.55, scale=55, bump=.12, sss=.04)
        if patches:   # faint dapples
            skin = masked(skin, "dapple", "patches", tuple(c * .8 for c in coat), .15, 2.2)
        mane = mat(name + "_mane", hair, tuple(c * .8 for c in hair), rough=.45, scale=40, bump=.4)
        hoof = mat("hoof", (.07, .045, .03), (.14, .1, .07), rough=.4, scale=20)
        muzzle = mat("muzzle", (.2, .1, .09), (.3, .18, .15), rough=.6, scale=30)
        eye = mat("horse_eye", (.01, .006, .004), rough=.05, bump=0)
        gold = mat("gold", (1, .64, .16), (.85, .45, .08), rough=.26, metal=1, scale=30, bump=.15)
        red = mat("harness", (.4, .015, .02), (.5, .04, .03), rough=.7, scale=60, bump=.4)
        self.name = name
        self.root = empty(name)
        self.body = empty(name + "_body", (0, 0, 0), self.root)
        n = name
        parts(n + "_trunk", [
            ("sphere", (.05, 0, 1.24), (1.25, .52, .58)), ("sphere", (.42, 0, 1.25), (.62, .5, .66)),
            ("sphere", (-.5, 0, 1.32), (.68, .55, .62)), ("sphere", (.28, 0, 1.46), (.5, .3, .3)),
            ("cone", (.74, 0, 1.54), (.42, .25, .66), (.55, 0, .75)), ("sphere", (.64, 0, 1.44), (.42, .33, .42)),
            ("sphere", (.9, 0, 1.76), (.27, .21, .3))], skin, self.body, remesh=.035, smooth_iter=4)
        self.head = empty(n + "_headpivot", (.94, 0, 1.83), self.body)
        parts(n + "_head", [("sphere", (.05, 0, .0), (.28, .22, .27)), ("cone", (.17, 0, -.13), (.22, .13, .42), (.62, 0, -.78)),
                            ("sphere", (.29, 0, -.27), (.16, .14, .14))], skin, self.head, remesh=.018, smooth_iter=3)
        parts(n + "_muzzle", [("sphere", (.31, 0, -.295), (.135, .135, .12))], muzzle, self.head)
        for s in (-1, 1):
            parts(n + "_eye", [("sphere", (.1, s * .1, -.005), (.045, .03, .04))], eye, self.head)
            parts(n + "_nostril", [("sphere", (.35, s * .05, -.28), (.03, .025, .04))], eye, self.head)
            parts(n + "_ear", [("cone", (0, s * .08, .17), (.085, .006, .17), (-.1, s * .2, 1))], skin, self.head)
            tube(n + "_cheek", [(-.02, s * .112, .08), (.08, s * .122, -.06), (.22, s * .095, -.22)], .012, red, self.head)
        ring(n + "_noseband", (.23, 0, -.2), .1, .014, red, self.head, axis=(.62, 0, -.78))
        tube(n + "_brow", [(.06, -.11, .05), (.14, 0, .075), (.06, .11, .05)], .012, gold, self.head)
        parts(n + "_plume", [("sphere", (.0, 0, .2), (.07, .07, .14))], red, self.head)
        self.bit = V((.94 + .28, 0, 1.83 - .25))       # where the reins attach, in horse space
        # mane along the crest, forelock and tail
        crest = [V((.93, 0, 1.96)), V((.75, 0, 1.87)), V((.55, 0, 1.7)), V((.35, 0, 1.6))]
        for i in range(34):
            t = i / 33 * 2.999; k = int(t); p = crest[k].lerp(crest[k + 1], t - k)
            s = 1 if i % 4 else -1; j = math.sin(i * 2.7) * .03
            tube(n + "_mane", [p, p + V((-.07 + j, s * .09, -.03)), p + V((-.12 + j, s * .145, -.2 + j))],
                 .022, mane, self.body, taper=(1.2, .9, .1), resolution=4)
        for s in (-1, 0, 1):
            tube(n + "_forelock", [(.93, s * .03, 1.98), (1.03, s * .06, 1.94), (1.07, s * .075, 1.85)],
                 .018, mane, self.body, taper=(1.1, .8, .1))
        self.tail = empty(n + "_tailpivot", (-.8, 0, 1.47), self.body)
        for i in range(22):
            a = i * 2.4; r = .015 + .004 * (i % 5)
            y, x = math.sin(a) * r * 3, math.cos(a) * r * 2
            tube(n + "_tail", [(0, 0, 0), (-.2 + x, y * .6, -.06), (-.3 + x * 2, y * 1.5, -.42), (-.28 + x * 3, y * 2, -.82 - .01 * (i % 7))],
                 .021, mane, self.tail, taper=(1, 1.4, 1.1, .08), resolution=5)
        if dress:       # saddle cloth and breast strap
            parts(n + "_cloth", [("sphere", (.02, 0, 1.275), (.64, .58, .6))], red, self.body)
            for dx in (-.24, .28):
                ring(n + "_clothedge", (dx, 0, 1.275), .262, .012, gold, self.body, axis=(1, 0, 0), flat=1.04)
            tube(n + "_breast", [(.4, .255, 1.3), (.68, .17, 1.22), (.77, 0, 1.2), (.68, -.17, 1.22), (.4, -.255, 1.3)],
                 .028, red, self.body)
            for i in range(5):
                parts(n + "_bell", [("sphere", (.775 - abs(i - 2) * .035, (i - 2) * .07, 1.14), (.055,) * 3)], gold, self.body)
        # legs
        self.legs = []
        for leg, pivot, la, lb, knee, phase in LEGS:
            hind = leg[0] == "H"
            upper = empty(f"{n}_{leg}u", pivot, self.body)
            limb(f"{n}_{leg}upper", (0, 0, .08), (0, 0, -la), .13 if hind else .11, .06, skin, upper)
            lower = empty(f"{n}_{leg}l", (0, 0, 0), self.body)
            limb(f"{n}_{leg}lower", (0, 0, 0), (0, 0, -lb), .056, .042, skin, lower)
            parts(f"{n}_{leg}joint", [("sphere", (0, 0, 0), (.125, .115, .14))], skin, lower)
            foot = empty(f"{n}_{leg}f", (0, 0, 0), self.body)
            parts(f"{n}_{leg}fetlock", [("sphere", (0, 0, 0), (.11, .11, .12))], skin, foot)
            parts(f"{n}_{leg}hoof", [("cone", (.02, 0, -HOOF + .045), (.16, .11, .09))], hoof, foot, bevel=.012)
            self.legs.append((leg, V(pivot), upper, lower, foot, la, lb, knee, phase))

    def pose(self, dist=0.0, speed=0.0, t=0.0, f=None):
        amp = min(1.0, speed / 1.2)
        ph = dist / STRIDE
        bob = .035 * amp * math.sin(ph * 4 * math.pi)
        self.body.location = (0, 0, bob)
        self.head.rotation_euler = (0, math.radians(5 * amp * math.sin(ph * 4 * math.pi + 1) + 2.5 * math.sin(t * 1.3 + len(self.name))), 0)
        self.tail.rotation_euler = (math.radians(7 * math.sin(t * 1.9 + ord(self.name[-1]))), math.radians(22 * amp), 0)
        for leg, pivot, upper, lower, foot, la, lb, knee, phase in self.legs:
            u = (ph + phase) % 1.0
            if u < DUTY:
                off, lift = STRIDE * DUTY * (.5 - u / DUTY), 0.0
            else:
                q = (u - DUTY) / (1 - DUTY)
                off, lift = STRIDE * DUTY * (-.5 + (q * q * (3 - 2 * q))), .24 * math.sin(math.pi * q)
            target = V((pivot.x + off * amp + (.03 if leg[0] == "F" else .02), pivot.y, HOOF + lift * amp - bob))
            mid, end = two_bone(pivot, target, la, lb, (-1 if knee else 1, 0, 0))
            aim(upper, mid - pivot)
            lower.location = mid; aim(lower, end - mid)
            foot.location = end
        if f is not None:
            self.body.keyframe_insert("location", frame=f)
            for o in (self.head, self.tail):
                o.keyframe_insert("rotation_euler", frame=f)
            for _, _, upper, lower, foot, *_ in self.legs:
                upper.keyframe_insert("rotation_quaternion", frame=f)
                lower.keyframe_insert("location", frame=f); lower.keyframe_insert("rotation_quaternion", frame=f)
                foot.keyframe_insert("location", frame=f)
