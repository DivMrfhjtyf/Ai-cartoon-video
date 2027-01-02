"""Gandiva (a 1.7 m recurve bow), arrows and a quiver."""
import math
from cine.kuru.common import *


def gold_():
    return mat("gold", (1, .64, .16), (.85, .45, .08), rough=.26, metal=1, scale=30, bump=.15)


def bow(name="gandiva"):
    """Grip at the origin, limbs along Z, string toward -X."""
    wood = mat("bowwood", (.06, .015, .008), (.16, .05, .02), rough=.22, scale=14, bump=.2)
    gold = gold_()
    o = empty(name)
    pts = [(-.07, 0, -.85), (-.14, 0, -.78), (-.01, 0, -.55), (.1, 0, -.28), (.02, 0, 0),
           (.1, 0, .28), (-.01, 0, .55), (-.14, 0, .78), (-.07, 0, .85)]
    tube(name + "_limb", pts, .026, wood, o, taper=(.35, .55, .85, 1.1, 1.15, 1.1, .85, .55, .35))
    tube(name + "_string", [(-.135, 0, -.775), (-.135, 0, .775)], .0035, mat("bowstring", (.8, .74, .55), bump=0), o)
    for z, x in ((-.55, -.01), (-.28, .1), (-.09, .04), (.09, .04), (.28, .1), (.55, -.01)):
        ring(name + "_band", (x, 0, z), .03, .009, gold, o)
    parts(name + "_grip", [("cone", (.02, 0, 0), (.068, .068, .14))], mat("grip", (.45, .02, .02), rough=.8, scale=80), o)
    for z in (-.85, .85):
        parts(name + "_tip", [("sphere", (-.07, 0, z), (.035, .035, .05))], gold, o)
    return o


def arrow(name, parent=None, length=.9):
    """Nock at the origin, head toward +Z."""
    o = empty(name, parent=parent)
    limb(name + "_shaft", (0, 0, 0), (0, 0, length), .006, .006, mat("reed", (.4, .24, .08), (.55, .36, .14), scale=20), o)
    parts(name + "_head", [("cone", (0, 0, length + .04), (.034, .002, .09))],
          mat("steel", (.5, .5, .52), rough=.25, metal=1), o, smooth=False)
    red = mat("fletch", (.6, .03, .02), rough=.8, scale=60)
    for i in range(3):
        a = i * math.tau / 3
        parts(name + "_fletch", [("sphere", (.014 * math.cos(a), .014 * math.sin(a), .075),
                                  (.03 if i == 0 else .018, .018 if i == 0 else .03, .12))], red, o)
    return o


def quiver(name="quiver", parent=None):
    o = empty(name, parent=parent)
    leather = masked(mat("quiverleather", (.16, .03, .015), (.28, .07, .03), rough=.55, scale=25, bump=.5),
                     "wear", "patches", (.35, .2, .09), .25, 2)
    lathe(name + "_case", [(.045, 0), (.062, .05), (.078, .58)], leather, o, cap=False)
    parts(name + "_base", [("sphere", (0, 0, .01), (.1, .1, .07))], gold_(), o)
    for z, r in ((.08, .066), (.36, .073), (.58, .08)):
        ring(name + "_band", (0, 0, z), r, .009, gold_(), o)
    for i in range(9):
        a = i * 2.4; r = .018 + .004 * i
        ar = arrow(f"{name}_arrow", o, .7)
        ar.location = (r * math.cos(a), r * math.sin(a), .8 + .012 * (i % 3))
        ar.rotation_euler = (math.pi, 0, 0)        # heads down inside the case
    tube(name + "_strap", [(.04, 0, .5), (.09, -.04, .36), (.06, 0, .1)], .012, leather, o)
    return o
