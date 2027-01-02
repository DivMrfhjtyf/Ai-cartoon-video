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
    raise SystemExit("unknown model " + name)
