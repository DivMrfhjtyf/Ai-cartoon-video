"""Flat 2D cartoon renderer with parallax open world (Pillow)."""
import math, random
import myth
from PIL import Image, ImageDraw
from common import PALETTES, actor_state, scatter

OUT = (45, 30, 55)

def shade(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c)

class Pen:
    """Draws in object units; origin is at the object's feet, y points up."""
    def __init__(s, d, x, y, u, light):
        s.d, s.x, s.y, s.u, s.l = d, x, y, u, light
        s.w = max(1, int(u * .035))
    def pt(s, x, y): return (s.x + x * s.u, s.y - y * s.u)
    def box(s, x0, y0, x1, y1, c, r=0.05):
        s.d.rounded_rectangle([s.pt(x0, y1), s.pt(x1, y0)], r * s.u, shade(c, s.l), OUT, s.w)
    def oval(s, x, y, rx, ry, c, line=True):
        s.d.ellipse([s.pt(x-rx, y+ry), s.pt(x+rx, y-ry)], shade(c, s.l), OUT if line else None, s.w)
    def poly(s, pts, c):
        s.d.polygon([s.pt(*p) for p in pts], shade(c, s.l), OUT, s.w)
    def limb(s, a, b, c, t=.14):
        for col, wd in ((OUT, t * s.u + 2 * s.w), (shade(c, s.l), t * s.u)):
            s.d.line([s.pt(*a), s.pt(*b)], col, int(max(1, wd)))
            for p in (a, b):
                x, y = s.pt(*p); r = wd / 2
                s.d.ellipse([x-r, y-r, x+r, y+r], col)

def tree(p):
    p.box(-.15, 0, .15, 1.2, (130, 85, 50))
    for x, y, r in ((-.5,1.5,.55), (.5,1.5,.55), (0,2.05,.7), (0,1.5,.6)):
        p.oval(x, y, r, r, (60, 150, 70))
    for x, y in ((-.4,1.6), (.3,2.1), (.5,1.35)):
        p.oval(x, y, .09, .09, (220, 60, 60))

def pine(p):
    p.box(-.12, 0, .12, .5, (120, 80, 45))
    for y, w in ((.4,.8), (1.0,.65), (1.6,.5)):
        p.poly([(-w, y), (w, y), (0, y + 1)], (40, 120, 80))

def house(p):
    p.box(-1.2, 0, 1.2, 1.6, (245, 214, 160))
    p.box(.55, 2.0, .85, 2.75, (150, 80, 70))
    p.poly([(-1.45,1.5), (1.45,1.5), (0,2.7)], (200, 80, 65))
    p.box(-.25, 0, .25, .9, (125, 80, 55)); p.oval(.13, .45, .04, .04, (250, 210, 80))
    for x in (-.75, .75):
        p.box(x-.27, .7, x+.27, 1.2, (150, 215, 245))
        p.limb((x, .72), (x, 1.18), OUT, .02); p.limb((x-.25, .95), (x+.25, .95), OUT, .02)

def rock(p):
    p.poly([(-.6,0), (-.45,.35), (-.1,.55), (.4,.42), (.65,0)], (145, 145, 155))

def bush(p):
    for x, y, r in ((-.35,.25,.3), (.35,.25,.3), (0,.4,.4)):
        p.oval(x, y, r, r, (80, 165, 75))

def flower(p):
    p.limb((0,0), (0,.4), (50,130,60), .05)
    for i in range(5):
        a = i * 2 * math.pi / 5
        p.oval(.11*math.cos(a), .45 + .11*math.sin(a), .08, .08, (245, 110, 170))
    p.oval(0, .45, .07, .07, (255, 220, 60))

def lamp(p):
    p.box(-.05, 0, .05, 2.0, (70, 70, 90)); p.oval(0, 2.15, .2, .2, (255, 235, 150))

def bench(p):
    for x in (-.6, .5): p.box(x, 0, x+.1, .45, (70,70,80))
    p.box(-.75, .4, .75, .52, (170,110,60)); p.box(-.75, .65, .75, .85, (170,110,60))

def person(p, st, a):
    girl = a["kind"] == "girl"
    shirt = tuple(a.get("color", (235,90,140) if girl else (60,120,220)))
    skin, hair, pants = (242,190,145), (60,40,35), (55,65,100)
    sw = st["swing"] * .25
    for side, s in ((-.16, sw), (.16, -sw)):
        p.limb((side, .65), (side + s, .08), pants, .18)
        p.oval(side + s + .06*st["face"], .07, .15, .08, (50,40,50))
    if girl: p.poly([(-.45,.5), (.45,.5), (.27,1.3), (-.27,1.3)], shirt)
    else:    p.box(-.32, .6, .32, 1.32, shirt, .15)
    for side in (-1, 1):
        if side == 1 and st["wave"] is not None:
            hand = (.62 + .15*st["wave"], 1.75)
        else:
            hand = (side*.48 - side*sw*.8, .72)
        p.limb((side*.28, 1.18), hand, shirt, .13); p.oval(*hand, .09, .09, skin)
    if girl: p.oval(0, 1.72, .52, .52, hair)
    p.oval(0, 1.68, .42, .42, skin)
    p.d.pieslice([p.pt(-.44, 2.14), p.pt(.44, 1.4)], 195, 345, hair)
    for ex in (-.15, .15):
        x = ex + .04*st["face"]
        if st["blink"]: p.limb((x-.06, 1.68), (x+.06, 1.68), OUT, .025)
        else:
            p.oval(x, 1.68, .075, .095, (255,255,255))
            p.oval(x + .02*st["face"], 1.67, .04, .055, OUT, False)
        p.oval(ex*1.9, 1.54, .07, .045, (240,150,140), False)
    p.oval(.04*st["face"], 1.46, .11, .03 + .09*st["mouth"], (140,50,60))

def dog(p, st, a):
    c, f, sw = (190,130,75), st["face"], st["swing"]*.15
    for i, x in enumerate((-.4, -.25, .25, .4)):
        p.limb((x, .45), (x + (sw if i % 2 else -sw), .05), c, .11)
    p.limb((-.5*f, .6), (-.8*f, .95 + sw), c, .09)
    p.oval(0, .55, .55, .27, c); p.oval(.55*f, .85, .28, .26, c)
    p.oval(.37*f, .92, .09, .22, (110,70,45)); p.oval(.78*f, .77, .14, .11, (235,200,160))
    p.oval(.9*f, .8, .05, .04, OUT); p.oval(.62*f, .93, .035, .045, OUT)

def car(p, st, a):
    c, f = tuple(a.get("color", (230,70,60))), st["face"]
    p.box(-.8, .7, .7, 1.35, c, .3)
    for x in (-.65, .05): p.box(x, .82, x+.55, 1.22, (160,220,245), .1)
    p.box(-1.3, .3, 1.3, .85, c, .2); p.oval(1.2*f, .65, .08, .1, (255,240,150))
    spin = st["x"] * 2.6
    for x in (-.75, .75):
        p.oval(x, .3, .3, .3, (40,40,50)); p.oval(x, .3, .13, .13, (200,200,210))
        p.limb((x, .3), (x + .12*math.cos(spin), .3 - .12*math.sin(spin)), OUT, .03)

def bird(p, st, a, t=0):
    flap = math.sin(t*12)*.35
    p.oval(0, 0, .3, .18, (80,170,230)); p.oval(.28*st["face"], .12, .15, .15, (80,170,230))
    p.poly([(.4*st["face"], .16), (.6*st["face"], .1), (.4*st["face"], .04)], (250,180,40))
    p.poly([(-.15, .05), (.15, .05), (0, .1 + flap)], (50,120,200))
    p.oval(.32*st["face"], .16, .03, .03, OUT)

SCENE = dict(temple=myth.temple, tent=myth.tent, tree=tree, pine=pine, house=house, rock=rock, bush=bush, flower=flower, lamp=lamp, bench=bench)

def make(scene, W, H):
    pal = PALETTES[scene.get("time", "day")]
    items = sorted(scatter(scene.get("seed", 1), scene.get("world", {}), -30, 45), key=lambda i: -i[2])
    top, bot = pal["sky"]
    sky = Image.new("RGB", (1, H))
    for y in range(H):
        k = min(1, y / (H*.65))
        sky.putpixel((0, y), tuple(int(a + (b-a)*k) for a, b in zip(top, bot)))
    sky = sky.resize((W, H))
    rng = random.Random(scene.get("seed", 1))
    stars = [(rng.random()*W, rng.random()*H*.5) for _ in range(90)]
    horizon, unit, l = H*.58, min(W, H)*.14, pal["light"]

    sprites = {}

    def frame(t, cam):
        im = sky.copy(); d = ImageDraw.Draw(im)
        if scene.get("time") == "night":
            for x, y in stars: d.ellipse([x-1, y-1, x+2, y+2], (255,255,230))
        o = min(W, H)*.07
        d.ellipse([W*.78-o, H*.16-o, W*.78+o, H*.16+o], pal["orb"])
        for i in range(5):
            x = (i*W*.32 + t*18 - cam*12) % (W*1.4) - W*.2; y = H*(.1 + .06*(i % 3))
            for dx, r in ((-45,28), (0,45), (48,32)):
                d.ellipse([x+dx-r, y-r, x+dx+r, y+r*.7], shade((255,255,255), l))
        myth.arrows(d, W, H, t, scene.get("arrows", 0))
        for base, amp, col, par in ((horizon-H*.13, H*.09, (120,150,190), 6), (horizon-H*.03, H*.06, (90,160,110), 14)):
            pts = [(x, base + amp*math.sin((x + cam*par)/(W*.11)) + amp*.4*math.sin((x + cam*par)/(W*.047))) for x in range(0, W+20, 20)]
            d.polygon(pts + [(W, H), (0, H)], shade(col, l))
        d.rectangle([0, horizon, W, H], shade(pal["ground"], l))
        d.rectangle([0, H*.82, W, H*.93], shade((190,165,125), l))
        for kind, x, depth, sc in items:
            k = 6 / (6 + depth)
            px = W/2 + (x - cam) * unit * k * 1.3
            if -W*.3 < px < W*1.3:
                SCENE[kind](Pen(d, px, horizon + H*.22*k, unit*(.35 + k*.8)*sc, l))
        for i, tx in enumerate(scene.get("temples", [])):
            myth.temple(Pen(d, W/2 + (tx-cam)*unit*.6, H*.66, unit*(.9 - .15*(i % 2)), l))
        for a in sorted(scene.get("actors", []), key=lambda a: {"car": 0, "chariot": 2}.get(a["kind"], 1)):
            st = actor_state(a, t, scene["duration"])
            px = W/2 + (st["x"] - cam) * unit
            if a["kind"] == "bird":
                bird(Pen(d, px, H*.3 + math.sin(t*2)*H*.03, unit, l), st, a, t)
                continue
            base = H*(.83 if a["kind"] == "car" else .89)
            if not a.get("ride"): d.ellipse([px-unit*.5, base-unit*.07, px+unit*.5, base+unit*.07], shade(pal["ground"], l*.6))
            riding = a.get("ride", False)
            p = Pen(d, px, base - (st["lift"] + (.75 if riding else 0))*unit, unit, l)
            if a["kind"] in ("warrior", "krishna"):
                myth.hero(p, st, a, t); continue
            if a["kind"] == "chariot":
                myth.chariot(p, st, a, t); continue
            if a["kind"] == "sprite":
                if a["image"] not in sprites:
                    sprites[a["image"]] = Image.open(a["image"]).convert("RGBA")
                s = sprites[a["image"]]
                h = max(1, int(H*a.get("height", .5))); w = max(1, int(s.width*h/s.height))
                s = s.resize((w, h), Image.LANCZOS)
                bob = int(math.sin(t*2.5)*H*.004)
                im.paste(s, (int(px-w/2), int(base-h+bob)), s); d = ImageDraw.Draw(im)
                continue
            {"boy": person, "girl": person, "dog": dog, "car": car}[a["kind"]](p, st, a)
        return im
    return frame
