"""Resolve a character's look from styles/characters.json. No Blender needed.

Order, later wins: default -> look (by "style" or the character's name) -> keys on the character."""
import json, os

PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "styles", "characters.json")
CHOICES = {
    "body": ["average", "slim", "heavy", "muscular", "child", "tall"],
    "face": ["oval", "round", "square", "long"],
    "hair": ["short", "long", "bun", "ponytail", "curly", "bald"],
    "eyebrows": ["normal", "thick", "thin", "arched", "none"],
    "eyes": ["normal", "big", "small", "narrow"],
    "mouth": ["smile", "closed", "teeth"],
    "beard": ["none", "mustache", "goatee", "full"],
    "costume": ["casual", "kurta", "saree", "dhoti", "armor", "royal"],
}
ACCESSORIES = ["glasses", "turban", "crown"]
COLORS = {"skin": "skin_tones", "hair_color": "hair_colors", "eye_color": "eye_colors",
          "color": None, "color2": None}


def load(path=PATH):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def resolve(character, styles):
    wanted = character.get("style")
    if wanted and wanted not in styles["looks"]:
        raise ValueError(f"style={wanted!r} is not one of {list(styles['looks'])}")
    look = dict(styles["default"])
    look.update(styles["looks"].get(wanted or str(character.get("name", "")).lower(), {}))
    look.update({k: v for k, v in character.items() if k in look})
    for key, allowed in CHOICES.items():
        if look[key] not in allowed:
            raise ValueError(f"{key}={look[key]!r} is not one of {allowed}")
    bad = set(look["accessories"]) - set(ACCESSORIES)
    if bad:
        raise ValueError(f"unknown accessories {sorted(bad)}; choose from {ACCESSORIES}")
    for key, table in COLORS.items():
        value = look[key]
        if isinstance(value, str):
            if not table or value not in styles[table]:
                raise ValueError(f"{key}={value!r}: use a name from the style file or [r, g, b]")
            value = styles[table][value]
        look[key] = tuple(value)
    return look
