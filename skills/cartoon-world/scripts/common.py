"""Shared scene logic for the 2D and 3D renderers."""
import math, random

PALETTES = {
    "day":    {"sky": ((95,180,240),(205,238,255)), "ground": (112,190,84),  "light": 1.0,  "orb": (255,224,80)},
    "sunset": {"sky": ((110,80,160),(255,170,110)), "ground": (140,160,70),  "light": 0.9,  "orb": (255,140,70)},
    "night":  {"sky": ((12,18,50),(50,70,120)),     "ground": (48,95,70),    "light": 0.62, "orb": (240,240,220)},
}
SCENERY = ["tree", "pine", "house", "rock", "flower", "bush", "lamp", "bench", "temple", "tent"]
ACTORS = ["boy", "girl", "dog", "car", "bird", "warrior", "krishna", "chariot", "sprite"]
ACTIONS = ["idle", "walk", "wave", "jump", "talk"]

def scatter(seed, counts, x0, x1):
    """Repeatable open-world placement: (kind, x, depth, scale)."""
    rng = random.Random(seed)
    out = []
    for kind, n in counts.items():
        if kind not in SCENERY:
            raise ValueError(f"unknown scenery '{kind}', use one of {SCENERY}")
        for _ in range(n):
            depth = rng.uniform(4, 30)
            if kind in ("flower", "lamp", "bench"):
                depth = rng.uniform(3, 9)
            out.append((kind, rng.uniform(x0, x1), depth, rng.uniform(.8, 1.2)))
    return out

def actor_state(a, t, duration):
    """Position and pose of an actor at time t."""
    start, end = a.get("from", 0), a.get("to", a.get("from", 0))
    p = min(max(t / duration, 0), 1)
    x = start + (end - start) * p
    action = a.get("action", "idle")
    swing = math.sin(t * 8) if action == "walk" or a["kind"] == "dog" and start != end else 0
    lift = abs(math.sin(t * 4)) * .7 if action == "jump" else 0
    wave = math.sin(t * 10) if action == "wave" else None
    mouth = abs(math.sin(t * 11)) if action == "talk" else 0
    blink = (t % 3.1) < .12
    face = -1 if end < start else 1
    return dict(x=x, swing=swing, lift=lift, wave=wave, mouth=mouth, blink=blink, face=face)

def caption_at(scene, t):
    for c in scene.get("captions", []):
        if c["start"] <= t < c["end"]:
            return c["text"]
    return ""
