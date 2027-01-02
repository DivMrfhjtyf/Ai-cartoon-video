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
    raise SystemExit("unknown model " + name)
