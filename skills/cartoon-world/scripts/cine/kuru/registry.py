"""Models that --model can show alone."""


def build(name):
    """Returns (height, longest width) of the model for framing."""
    if name == "horse":
        from cine.kuru import horse
        horse.Horse("horse_a").pose()
        return 2.2, 2.3
    if name == "trot":
        from cine.kuru import horse
        horse.Horse("horse_a").pose(dist=.62, speed=4)
        return 2.2, 2.3
    if name == "chariot":
        from cine.kuru import chariot
        chariot.Chariot().pose(t=.3)
        return 5.0, 6.0
    if name == "weapons":
        from cine.kuru import weapons
        weapons.bow().location = (0, -.25, .9)
        weapons.quiver().location = (0, .25, .5)
        return 1.8, 1.0
    if name == "soldiers":
        from cine.kuru import army
        for i, side in enumerate(("pandava", "kaurava")):
            for j, me in enumerate(army.soldier_meshes(side)):
                army.place_soldier(me, 0, (i * 3 + j - 2.5) * .9, 0)
        return 2.6, 5.6
    if name == "elephant":
        from cine.kuru import army
        army.elephant(armored=True)
        return 3.8, 4.8
    if name == "banners":
        from cine.kuru import army, common
        army.flag("f1", 0, -1.8, 4, (.75, .72, .66), umbrella=True)
        army.flag("f2", 0, .2, 3.4, (.55, .03, .02))
        army.flag("f3", 0, 2.2, 3.4, (.02, .05, .3))
        return 4.4, 5.0
    if name == "krishna":
        from cine.kuru import people
        figure = people.Figure("krishna")
        figure.pose()
        figure.face.set(smile=.32, brows_up=.08)
        return 2.0, 1.35
    if name == "faces":
        from cine.kuru import people
        looks = ("abhimanyu", "drona", "shakuni", "narrator")
        states = (dict(talk=.7, brows_up=.4), dict(frown=1, smile=0), dict(talk=.6, smile=1, frown=.5), dict(talk=.2, sad=1, wide=1))
        for i, (n, st) in enumerate(zip(looks, states)):
            f = people.Figure(n); f.pose(); f.face.set(**st); f.root.location.y = (i - 1.5) * .55
        return 2.0, 2.3
    raise SystemExit("unknown model " + name)
