"""Detail-mask settings for characters and models. No Blender needed."""
TYPES = ["stripes", "spots", "patches", "dirt", "flakes", "racing_stripe"]
AREAS = {"all": None, "skin": 0, "top": 1, "hair": 2, "bottom": 3}   # material slot on built-in characters
DEFAULT = {"type": "patches", "color": (.05, .02, .01), "scale": 1.0, "amount": .4, "area": "all"}


def resolve(value):
    """Accepts one mask dict or a list of them; returns a list with defaults filled in."""
    out = []
    for item in ([value] if isinstance(value, dict) else value or []):
        unknown = set(item) - set(DEFAULT)
        if unknown:
            raise ValueError(f"unknown mask keys {sorted(unknown)}")
        m = dict(DEFAULT, **item)
        if m["type"] not in TYPES:
            raise ValueError(f"mask type={m['type']!r} is not one of {TYPES}")
        if m["area"] not in AREAS:
            raise ValueError(f"mask area={m['area']!r} is not one of {list(AREAS)}")
        if not 0 <= m["amount"] <= 1 or m["scale"] <= 0:
            raise ValueError("mask amount must be 0..1 and scale above 0")
        m["color"] = tuple(m["color"])
        out.append(m)
    return out
