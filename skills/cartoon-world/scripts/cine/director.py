"""Turn a concept/script JSON into a fully resolved shot plan. No Blender needed.

    python director.py scene.json        # print the choices that will be rendered

Choices are made by keyword rules. Any key written in the JSON wins over them."""
import json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from cine import mask, style

# First matching rule wins, so the more specific ones come first.
RULES = {
    "environment": [("ocean", "ocean sea boat ship sail sails sailor island"),
                    ("river", "river waterfall stream ghat"),
                    ("temple", "temple mandir shrine ruins"),
                    ("city", "city street town market skyline"),
                    ("village", "village hut farm gaon"),
                    ("forest", "forest jungle woods trees"),
                    ("field", "field mountain hill hills valley meadow desert battle")],
    "time": [("night", "night moon midnight stars raat"),
             ("dawn", "dawn sunrise morning subah"),
             ("sunset", "sunset dusk evening shaam"),
             ("golden", "golden"),
             ("day", "noon afternoon sunny daytime")],
    "weather": [("rain", "rain rainy storm monsoon"),
                ("snow", "snow snowy winter"),
                ("fog", "fog foggy mist misty haunted mystery"),
                ("clear", "clear sunny")],
    "camera": [("closeup", "closeup close-up face whispers cries smiles"),
               ("tracking", "runs running chases rides sails"),
               ("follow", "walks walking follows travels"),
               ("reveal", "reveals appears discovers arrives"),
               ("crane", "rises stands towering"),
               ("pull_out", "leaves goodbye ends alone"),
               ("push_in", "finds sees looks notices"),
               ("flyover", "flies drone aerial over across")],
    "action": [("run", "runs running chases"), ("walk", "walks walking follows travels arrives"),
               ("wave", "waves waving greets goodbye"), ("jump", "jumps jumping celebrates"),
               ("talk", "says talks tells asks speaks whispers")],
}
PARTICLES = {"rain": "rain", "snow": "snow", "fog": "mist"}
BY_PLACE = {"forest": "leaves", "temple": "petals", "ocean": "mist", "city": "dust",
            "village": "dust", "field": "dust", "river": "petals"}
DEFAULTS = {"environment": "field", "time": "golden", "weather": "clear"}
CAMERAS = ["reveal", "orbit", "tracking", "push_in", "crane", "flyover", "follow", "pull_out", "closeup"]
ACTIONS = ["idle", "walk", "run", "wave", "talk", "jump"]
QUALITY = {"preview": {"scale": .4, "samples": 16, "volume": False},
           "fast": {"scale": .75, "samples": 12, "volume": False},
           "medium": {"scale": .75, "samples": 48, "volume": True},
           "high": {"scale": 1.0, "samples": 128, "volume": True}}
FEATURES = ["volumetrics", "bloom", "motion_blur", "dof", "grade", "captions"]
ALLOWED = {"environment": [v for v, _ in RULES["environment"]], "time": [v for v, _ in RULES["time"]],
           "weather": [v for v, _ in RULES["weather"]], "camera": CAMERAS,
           "particles": ["leaves", "petals", "dust", "mist", "rain", "snow", "fireflies", "embers", "none"]}


SHIRTS = [(.45, .06, .03), (.04, .12, .55), (.75, .42, .02), (.05, .35, .12)]


def pick(kind, text):
    words = set(re.findall(r"[a-z\-]+", text.lower()))
    for value, keys in RULES[kind]:
        if words & set(keys.split()):
            return value
    return None


def split_script(script):
    return [s.strip() for s in re.split(r"(?<=[.!?।])\s+|\n+", script) if s.strip()]


def check(key, value):
    if value not in ALLOWED[key]:
        raise ValueError(f"{key}={value!r} is not one of {ALLOWED[key]}")


def plan(sc, styles=None):
    """Return {fps, size, seed, quality, render, features, shots:[...]}."""
    concept = sc.get("concept", "")
    raw = sc.get("shots") or [{"text": t} for t in split_script(sc.get("script", ""))]
    if not raw:
        if not concept:
            raise ValueError("give a 'concept', a 'script' or a list of 'shots'")
        raw = [{"text": concept}]
    quality = sc.get("quality", "medium")
    if quality not in QUALITY:
        raise ValueError(f"quality must be one of {list(QUALITY)}")
    unknown = set(sc.get("features", {})) - set(FEATURES)
    if unknown:
        raise ValueError(f"unknown features {sorted(unknown)}; choose from {FEATURES}")

    styles = styles or style.load()
    state = {k: sc.get(k) or pick(k, concept) or d for k, d in DEFAULTS.items()}
    shots = []
    for i, s in enumerate(raw):
        text = s.get("text", "")
        for k in DEFAULTS:                       # a shot keeps the previous choice until the text changes it
            state[k] = s.get(k) or sc.get(k) or pick(k, text) or state[k]
        shot = dict(state, text=text)
        shot["camera"] = (s.get("camera") or sc.get("camera") or pick("camera", text)
                          or CAMERAS[i % len(CAMERAS)])
        shot["particles"] = (s.get("particles") or sc.get("particles")
                             or PARTICLES.get(shot["weather"])
                             or ("fireflies" if shot["time"] == "night" else BY_PLACE[shot["environment"]]))
        for k in ALLOWED:
            check(k, shot[k])
        words = len(text.split())
        shot["duration"] = float(s.get("duration") or sc.get("shot_duration") or min(8, max(3, words / 2.5)))
        if shot["duration"] <= 0:
            raise ValueError("duration must be above 0")
        act = pick("action", text) or "idle"
        chars = s.get("characters", sc.get("characters", []))
        shot["characters"] = [dict(c, action=c.get("action", act), look=style.resolve(c, styles),
                                    masks=mask.resolve(c.get("mask"))) for c in chars]
        for c in shot["characters"]:
            if c["action"] not in ACTIONS:
                raise ValueError(f"action={c['action']!r} is not one of {ACTIONS}")
        for n, c in enumerate(shot["characters"]):
            name = c.get("style") or str(c.get("name", "")).lower()
            if "color" not in c and "color" not in styles["looks"].get(name, {}):
                c["look"]["color"] = SHIRTS[n % len(SHIRTS)]
        shot["objects"] = [dict(o, masks=mask.resolve(o.get("mask")))
                           for o in s.get("objects", sc.get("objects", []))]
        shots.append(shot)

    feats = {f: True for f in FEATURES}
    feats["captions"] = False
    feats.update(sc.get("features", {}))
    size, render_cfg = sc.get("size", [1280, 720]), QUALITY[quality]
    if "resolution" in sc:                      # exact output height, 16:9
        height = sc["resolution"]
        if not 100 <= height <= 2160:
            raise ValueError("resolution is the video height, 100 to 2160")
        size = [round(height * 16 / 9 / 2) * 2, height]
        render_cfg = dict(render_cfg, scale=1.0)
    fps = sc.get("fps", 30)
    render_fps = sc.get("render_fps", fps)
    if not 0 < render_fps <= fps:
        raise ValueError("render_fps must be above 0 and not above fps")
    return {"render_fps": render_fps, "fps": fps, "size": size, "seed": sc.get("seed", 1),
            "quality": quality, "render": render_cfg, "features": feats, "shots": shots,
            "title": sc.get("title"), "exposure": sc.get("exposure", 0), "hdri": sc.get("hdri"), "audio": sc.get("audio")}


def is_directed(sc):
    """Old-style scene files (duration + drone) keep using the original renderer."""
    return any(k in sc for k in ("concept", "script", "shots"))


if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf-8") as f:
        print(json.dumps(plan(json.load(f)), indent=2, ensure_ascii=False))
