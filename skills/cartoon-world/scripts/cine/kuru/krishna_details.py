"""Krishna-specific facial finishing and ornament geometry."""
from cine.kuru.common import V, parts, tube, ring
import math

def add_details(name, c, M, parent):
    """Add tilak, nostrils, crown details and a layered peacock feather."""
    for side in (-1, 1):
        parts(f"{name}_nostril", [("sphere", c + V((.137, side * .018, -.052)), (.0035, .008, .0045))], M["mouth"], parent)

    # Traditional pale U-shaped Vaishnava tilak and red centre stroke.
    left = [c + V((.108, -.014, .105)), c + V((.112, -.016, .076)), c + V((.112, -.012, .052)), c + V((.108, -.006, .043))]
    right = [c + V((.108, .014, .105)), c + V((.112, .016, .076)), c + V((.112, .012, .052)), c + V((.108, .006, .043))]
    tube(f"{name}_tilak_left", left, .0048, M["white"], parent, taper=(.8, 1, 1, .75))
    tube(f"{name}_tilak_right", right, .0048, M["white"], parent, taper=(.8, 1, 1, .75))
    centre = [c + V((.114, 0, .101)), c + V((.116, 0, .075)), c + V((.115, 0, .055))]
    tube(f"{name}_tilak_red", centre, .0045, M["red"], parent, taper=(.8, 1, .7))

    # Raised crown studs and hanging kundala details.
    ring(f"{name}_mukut_lower_bead", c + V((-.002, 0, .079)), .111, .004, M["gold"], parent, flat=1.04)
    for i in range(9):
        angle = 2.0 * math.pi * i / 9
        y, z = .102 * math.sin(angle), .079 + .102 * math.cos(angle)
        parts(f"{name}_crown_stud", [("sphere", c + V((.012, y, z)), (.009, .009, .009))], M["gem"] if i == 0 else M["gold"], parent)
    for side in (-1, 1):
        parts(f"{name}_ear_drop", [("sphere", c + V((-.004, side * .115, -.101)), (.012, .012, .018)), ("sphere", c + V((.004, side * .115, -.124)), (.008, .008, .009))], M["gold"], parent)

    # Layered peacock feather eye, facing the front (+X).
    root, mid, tip = c + V((-.018, .025, .245)), c + V((-.008, .035, .365)), c + V((.002, .045, .445))
    tube(f"{name}_feather_quill", [root, mid, tip], .0038, M["green"], parent, taper=(1.2, 1, .25))
    parts(f"{name}_feather_outer", [("sphere", tip, (.012, .052, .092))], M["green"], parent)
    parts(f"{name}_feather_turquoise", [("sphere", tip + V((.006, 0, 0)), (.009, .036, .067))], M["teal"], parent)
    parts(f"{name}_feather_blue", [("sphere", tip + V((.011, 0, -.002)), (.007, .022, .043))], M["navy"], parent)
    parts(f"{name}_feather_core", [("sphere", tip + V((.016, 0, -.006)), (.005, .010, .021))], M["gem"], parent)

    # Extra tapered curls to give the long hair a fuller silhouette.
    for side in (-1, 1):
        for index in range(3):
            y, z0 = side * (.145 + .018 * index), .105 - .055 * index
            points = [c + V((-.025, y, z0)), c + V((-.045, y + side * .012, z0 - .085)), c + V((-.018, y - side * .004, z0 - .18))]
            tube(f"{name}_curl_detail", points, .012 - index * .0015, M["hair"], parent, taper=(1.15, 1, .2))
