"""Krishna and Arjuna: jointed figures, about 1.8 m, posed with two-bone arms and legs."""
import math
from cine.kuru.common import *
from cine.kuru import weapons

HIP, TORSO = .98, .52          # hip height; hip to shoulder
UPPER, FORE = .30, .29         # arm segments (wrist, the hand adds .07)
THIGH, SHIN = .45, .43
ANKLE = .07

LOOKS = {
    "krishna": dict(skin=(.08, .2, .52), skin2=(.11, .27, .62), dhoti=(.85, .52, .01), dhoti2=(1, .66, .05),
                    sash=(.55, .03, .05), armor=None, moustache=False, crown="peacock", hair="long"),
    "arjuna": dict(skin=(.47, .24, .11), skin2=(.56, .3, .15), dhoti=(.62, .56, .45), dhoti2=(.75, .69, .56),
                   sash=(.55, .02, .02), armor=(.75, .47, .12), moustache=True, crown="band", hair="knot"),
}


def hand(name, m, parent, side):
    """Palm with four curled fingers and a thumb, hanging along -Z from the wrist."""
    items = [("sphere", (0, 0, -.045), (.075, .045, .09))]
    for i in range(4):
        x = -.027 + i * .018
        items += [("cone", (x, 0, -.1), (.02, .017, .05)), ("sphere", (x, side * -.008, -.127), (.019,) * 3),
                  ("cone", (x, side * -.016, -.118), (.017, .015, .032), (0, -side, 1))]
    items += [("cone", (.042, side * -.012, -.052), (.026, .018, .06), (.7, -side * .3, -1))]
    return parts(name, items, m, parent, remesh=.008, smooth_iter=1)


def head(name, L, M, parent):
    """Head centred .17 above the neck joint, face toward +X."""
    neck = empty(name + "_neck", (0, 0, TORSO + .03), parent)
    c = V((0, 0, .17))
    parts(name + "_head", [("sphere", c, (.225, .205, .255)), ("sphere", c + V((.02, 0, -.05)), (.185, .165, .17)),
                           ("cone", (0, 0, .045), (.105, .095, .12))], M["skin"], neck, remesh=.012, smooth_iter=3)
    parts(name + "_nose", [("cone", c + V((.11, 0, -.012)), (.032, .018, .07), (-.45, 0, 1)),
                           ("sphere", c + V((.122, 0, -.044)), (.034, .045, .028))], M["skin"], neck, remesh=.006, smooth_iter=2)
    for s in (-1, 1):
        e = c + V((.092, s * .043, .008))
        parts(name + "_eye", [("sphere", e, (.03, .046, .026))], M["white"], neck)
        parts(name + "_iris", [("sphere", e + V((.013, -s * .002, 0)), (.009, .019, .019))], M["iris"], neck)
        tube(name + "_lid", [e + V((.004, -.027, .002)), e + V((.017, 0, .013)), e + V((.004, .027, .002))], .0042, M["hair"], neck)
        tube(name + "_brow", [e + V((.004, -s * .03, .028)), e + V((.016, 0, .042)), e + V((-.004, s * .03, .03))],
             .006, M["hair"], neck, taper=(1, 1.1, .4))
        parts(name + "_ear", [("sphere", c + V((0, s * .103, -.005)), (.04, .022, .065))], M["skin"], neck)
        ring(name + "_kundala", c + V((0, s * .112, -.062)), .027, .007, M["gold"], neck, axis=(0, 1, 0))
    tube(name + "_lips", [c + V((.096, -.033, -.072)), c + V((.109, 0, -.07)), c + V((.096, .033, -.072))],
         .0085, M["lips"], neck, taper=(.4, 1.1, .4))
    if L["moustache"]:
        for s in (-1, 1):
            tube(name + "_mous", [c + V((.116, 0, -.056)), c + V((.104, s * .037, -.064)), c + V((.084, s * .056, -.052))],
                 .009, M["hair"], neck, taper=(1.1, .8, .2))
    # hair: a cap over the top and back of the skull
    parts(name + "_cap", [("sphere", c + V((-.018, 0, .028)), (.235, .222, .24)),
                          ("sphere", c + V((-.055, 0, -.02)), (.17, .21, .22))], M["hair"], neck, remesh=.014, smooth_iter=2)
    if L["hair"] == "long":
        for i in range(11):
            a = math.radians(95 + i * 17)
            x, y = .095 * math.cos(a), .105 * math.sin(a)
            tube(name + "_lock", [c + V((x, y, -.01)), c + V((x * 1.25 - .015, y * 1.15, -.14)),
                                  c + V((x * 1.1 - .03, y * 1.25, -.24))], .02, M["hair"], neck, taper=(1.2, 1, .25))
    else:
        parts(name + "_knot", [("sphere", c + V((-.035, 0, .155)), (.1, .1, .09))], M["hair"], neck)
        ring(name + "_knotband", c + V((-.032, 0, .13)), .045, .01, M["gold"], neck)
    ring(name + "_diadem", c + V((-.004, 0, .078)), .108, .011, M["gold"], neck, flat=1.04)
    parts(name + "_jewel", [("sphere", c + V((.11, 0, .083)), (.022, .032, .04))], M["gem"], neck)
    if L["crown"] == "peacock":
        lathe(name + "_mukut", [(.1, 0), (.095, .045), (.06, .09), (.022, .14), (.004, .165)], M["gold"], neck,
              loc=c + V((-.015, 0, .085)), pleat=.05, pleats=10)
        root = c + V((.025, .03, .19))
        tube(name + "_quill", [root, root + V((-.01, .025, .1)), root + V((-.045, .04, .19))], .004, M["green"], neck)
        tip = root + V((-.05, .042, .2))
        for size, depth, m in (((.012, .095, .14), 0, M["green"]), ((.012, .062, .085), .005, M["teal"]),
                               ((.012, .036, .046), .01, M["navy"])):
            parts(name + "_eyespot", [("sphere", tip + V((depth, 0, 0)), size)], m, neck)
    mark = [c + V((.106, 0, .03)), c + V((.104, 0, .066))]
    tube(name + "_tilak", mark, .006, M["red" if L["armor"] else "sandal"], neck)
    return neck


class Figure:
    def __init__(self, name):
        L = LOOKS[name]
        skin = mat(name + "_skin", L["skin"], L["skin2"], rough=.48, scale=9, bump=.04, sss=.25)
        M = {"skin": skin, "lips": mat(name + "_lips", tuple(a * .55 + b for a, b in zip(L["skin"], (.22, 0, .01))), rough=.4),
             "white": mat("eyewhite", (.82, .8, .74), rough=.25, bump=0), "iris": mat("iris", (.015, .008, .004), rough=.1, bump=0),
             "hair": mat("hair", (.008, .005, .004), (.025, .017, .012), rough=.35, scale=60, bump=.4),
             "gold": mat("gold", (1, .64, .16), (.85, .45, .08), rough=.26, metal=1, scale=30, bump=.15),
             "gem": mat("gem", (.5, .01, .03), rough=.06, metal=.6, bump=0),
             "green": mat("pf_green", (.01, .2, .06), rough=.35), "teal": mat("pf_teal", (.0, .35, .38), rough=.25),
             "navy": mat("pf_navy", (.01, .012, .12), rough=.2), "red": mat("tilak_red", (.55, .01, .01)),
             "sandal": mat("tilak", (.95, .75, .3))}
        dhoti = masked(mat(name + "_dhoti", L["dhoti"], L["dhoti2"], rough=.75, scale=45, bump=.35),
                       "dust", "dirt", (.45, .3, .16), .08)
        sash = mat(name + "_sash", L["sash"], rough=.7, scale=60, bump=.4)
        self.name = name
        self.root = empty(name)
        self.pelvis = empty(name + "_pelvis", (0, 0, HIP), self.root)
        self.spine = empty(name + "_spine", (0, 0, 0), self.pelvis)
        n = name
        # torso
        parts(n + "_torso", [("sphere", (0, 0, .39), (.23, .37, .27)), ("sphere", (.015, 0, .25), (.2, .29, .27)),
                             ("cone", (0, 0, .13), (.22, .24, .24)), ("sphere", (0, 0, .03), (.24, .3, .2)),
                             ("sphere", (0, .16, TORSO - .05), (.13, .15, .13)), ("sphere", (0, -.16, TORSO - .05), (.13, .15, .13)),
                             ("cone", (0, 0, .5), (.12, .11, .14))], skin, self.spine, remesh=.016, smooth_iter=3)
        if L["armor"]:
            armor = masked(mat(n + "_armor", L["armor"], (.5, .28, .06), rough=.34, metal=1, scale=14, bump=.5),
                           "wear", "patches", (.2, .12, .04), .25, 1.5)
            lathe(n + "_cuirass", [(.15, .0), (.142, .05), (.14, .12), (.168, .27), (.186, .37), (.176, .44), (.13, .5)],
                  armor, self.spine, flat=.75)
            ring(n + "_sunboss", (.142, 0, .35), .05, .012, M["gold"], self.spine, axis=(1, 0, .1))
            parts(n + "_sungem", [("sphere", (.145, 0, .35), (.025, .045, .045))], M["gem"], self.spine)
            for s in (-1, 1):
                parts(n + "_pauldron", [("sphere", (0, s * .215, TORSO - .025), (.17, .15, .13))], armor, self.spine)
        else:
            # yajnopavita thread and a garland
            tube(n + "_thread", [(.01, .17, .47), (.14, .06, .33), (.12, -.08, .16), (.0, -.15, .06)], .007, M["white"], self.spine)
            bead = mat("flower", (1, .42, .02), (1, .75, .1), rough=.6, scale=40)
            for i in range(25):
                t = i / 24; a = math.pi * t
                p = (.1 + .06 * math.sin(a), .13 * math.cos(a) , .49 - .34 * math.sin(a))
                parts(n + "_garland", [("sphere", p, (.04,) * 3)], bead, self.spine)
        ring(n + "_haram", (.015, 0, .478), .085, .012, M["gold"], self.spine, axis=(.55, 0, 1))
        ring(n + "_haram2", (.04, 0, .43), .12, .007, M["gold"], self.spine, axis=(.75, 0, 1))
        # waist cloth, belt, angavastram across one shoulder
        lathe(n + "_wrap", [(.17, -.13), (.168, -.04), (.14, .07)], dhoti, self.pelvis, pleat=.05, flat=.85)
        ring(n + "_belt", (0, 0, .062), .143, .02, M["gold"], self.pelvis, flat=.86)
        tube(n + "_sashfront", [(.125, 0, .05), (.17, .01, -.14), (.16, .02, -.36)], .03, sash, self.pelvis, taper=(1, 1.2, .8))
        tube(n + "_scarf", [(-.14, -.1, .02), (-.135, .06, .3), (-.06, .19, .52), (.09, .18, .45), (.19, .2, .25), (.17, .22, -.02)],
             .028, sash, self.spine, taper=(.8, 1, 1.2, 1.2, 1, .7))
        self.neck = head(n, L, M, self.spine)
        if name == "arjuna":           # quiver slung on the back, arrows at the right shoulder
            q = weapons.quiver(n + "_quiver", self.spine)
            q.location = (-.2, .1, .02); q.rotation_euler = (math.radians(24), math.radians(-6), 0)
        # arms
        self.arms = {}
        for s, side in ((1, "L"), (-1, "R")):
            shoulder = V((0, s * .215, TORSO - .06))
            up = empty(f"{n}_up{side}", shoulder, self.spine)
            limb(f"{n}_upper{side}", (0, 0, 0), (0, 0, -UPPER), .056, .042, skin, up)
            ring(f"{n}_armlet{side}", (0, 0, -.12), .053, .012, M["gold"], up)
            fore = empty(f"{n}_fore{side}", (0, 0, 0), self.spine)
            limb(f"{n}_forearm{side}", (0, 0, 0), (0, 0, -FORE), .043, .029, skin, fore)
            ring(f"{n}_bangle{side}", (0, 0, -FORE + .035), .034, .012, M["gold"], fore)
            wrist = empty(f"{n}_wrist{side}", (0, 0, 0), self.spine)
            hand(f"{n}_hand{side}", skin, wrist, s)
            self.arms[side] = (shoulder, up, fore, wrist)
        # legs, each wrapped in its own fold of the dhoti
        self.legs = {}
        for s, side in ((1, "L"), (-1, "R")):
            th = empty(f"{n}_th{side}", (0, s * .095, -.04), self.pelvis)
            lathe(f"{n}_thigh{side}", [(.062, -THIGH - .02), (.082, -THIGH * .6), (.108, -THIGH * .2), (.098, .02), (.05, .07)],
                  dhoti, th, pleat=.07, pleats=9, cap=True)
            sh = empty(f"{n}_sh{side}", (0, 0, 0), self.pelvis)
            lathe(f"{n}_shin{side}", [(.042, -SHIN + .08), (.062, -SHIN * .55), (.068, -.08), (.062, .02)],
                  dhoti, sh, pleat=.08, pleats=9, cap=True)
            limb(f"{n}_calf{side}", (0, 0, -SHIN + .12), (0, 0, -SHIN), .04, .033, skin, sh)
            ring(f"{n}_anklet{side}", (0, 0, -SHIN + .03), .038, .01, M["gold"], sh)
            foot = empty(f"{n}_ft{side}", (0, 0, 0), self.pelvis)
            parts(f"{n}_foot{side}", [("sphere", (.055, 0, -.035), (.2, .09, .065)), ("sphere", (0, 0, -.02), (.085, .08, .09))],
                  skin, foot, remesh=.012, smooth_iter=1)
            parts(f"{n}_sole{side}", [("box", (.055, 0, -ANKLE + .008), (.22, .1, .016))],
                  mat("leather", (.09, .035, .01), (.15, .07, .02), scale=20), foot, smooth=False, bevel=.006)
            self.legs[side] = (V((0, s * .095, -.04)), th, sh, foot)

    # ------------------------------------------------------------ posing
    def pose(self, hip=(0, 0, HIP), lean=0.0, twist=0.0, head=(0, 0), hands=None, feet=None):
        """hip: pelvis position. lean/twist in degrees. head = (turn left+, nod down+).
        hands / feet: targets in the figure's own space (wrist and ankle positions)."""
        from mathutils import Euler
        self.pelvis.location = hip
        e = Euler((0, math.radians(lean), math.radians(twist)), "XYZ")
        self.spine.rotation_euler = e
        self.neck.rotation_euler = (0, math.radians(head[1]), math.radians(head[0]))
        inv = e.to_matrix().inverted()
        for side, s in (("L", 1), ("R", -1)):
            shoulder, up, fore, wrist = self.arms[side]
            default = (.05, s * .29, HIP - .06)
            target = inv @ (V((hands or {}).get(side, default)) - V(hip))
            elbow, end = two_bone(shoulder, target, UPPER, FORE, (-.6, s * .8, -.2))
            aim(up, elbow - shoulder)
            fore.location = elbow; aim(fore, end - elbow)
            wrist.location = end; aim(wrist, end - elbow)
            root, th, sh, foot = self.legs[side]
            ft = V((feet or {}).get(side, (0, s * .12, ANKLE))) - V(hip)
            knee, ankle = two_bone(root, ft, THIGH, SHIN, (1, s * .12, 0))
            aim(th, knee - root)
            sh.location = knee; aim(sh, ankle - knee)
            foot.location = ankle

    def keyframe(self, f):
        self.pelvis.keyframe_insert("location", frame=f)
        for o in (self.spine, self.neck):
            o.keyframe_insert("rotation_euler", frame=f)
        for shoulder, up, fore, wrist in self.arms.values():
            up.keyframe_insert("rotation_quaternion", frame=f)
            for o in (fore, wrist):
                o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_quaternion", frame=f)
        for root, th, sh, foot in self.legs.values():
            th.keyframe_insert("rotation_quaternion", frame=f)
            sh.keyframe_insert("location", frame=f); sh.keyframe_insert("rotation_quaternion", frame=f)
            foot.keyframe_insert("location", frame=f)
