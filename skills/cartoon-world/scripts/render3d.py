"""Low-poly toon 3D renderer: perspective camera, flat toon light, ink edges. No GPU needed."""
import math
from PIL import Image, ImageDraw
from common import PALETTES, actor_state, scatter

SUN = (-.45, .75, -.48)
INK = (45, 30, 55)

def box(x, y, z, w, h, d, c):
    v = [(x+sx*w/2, y+sy*h/2, z+sz*d/2) for sx in (-1,1) for sy in (-1,1) for sz in (-1,1)]
    faces = ((0,1,3,2), (4,6,7,5), (0,4,5,1), (2,3,7,6), (0,2,6,4), (1,5,7,3))
    return [([v[i] for i in f], c, (x, y, z)) for f in faces]

def revolve(x, y, z, profile, c, n=10):
    """Solid of revolution from [(radius, height), ...] around the vertical axis."""
    out = []
    for (r0, h0), (r1, h1) in zip(profile, profile[1:]):
        for i in range(n):
            a, b = 2*math.pi*i/n, 2*math.pi*(i+1)/n
            q = [(x+r*math.cos(t), y+h, z+r*math.sin(t)) for r, h, t in ((r0,h0,a), (r0,h0,b), (r1,h1,b), (r1,h1,a))]
            pts = [p for k, p in enumerate(q) if p != q[k-1]]
            if len(pts) > 2: out.append((pts, c, (x, y+(h0+h1)/2, z)))
    return out

def ball(x, y, z, r, c, n=10):
    prof = [(r*math.sin(math.pi*i/6) if 0 < i < 6 else 0, -r*math.cos(math.pi*i/6)) for i in range(7)]
    return revolve(x, y, z, prof, c, n)

def build(kind, s):
    """Static scenery at the origin, scaled by s."""
    B = lambda *a: box(*[v*s for v in a[:6]], a[6])
    O = lambda x,y,z,r,c,n=10: ball(x*s, y*s, z*s, r*s, c, n)
    R = lambda x,y,z,prof,c,n=10: revolve(x*s, y*s, z*s, [(r*s, h*s) for r, h in prof], c, n)
    if kind == "tree":
        return (R(0,0,0,[(.18,0),(.13,1.3)],(130,85,50),8) + O(0,1.9,0,.75,(60,150,70))
                + O(-.5,1.5,0,.5,(75,165,75)) + O(.5,1.55,.1,.5,(50,135,65)))
    if kind == "pine":
        f = R(0,0,0,[(.12,0),(.12,.5)],(120,80,45),8)
        for y, r in ((.4,.8), (1.0,.65), (1.6,.5)): f += R(0,y,0,[(r,0),(0,1)],(40,120,80))
        return f
    if kind == "house":
        f = B(0,.8,0,2.4,1.6,1.8,(245,214,160)) + R(0,1.6,0,[(1.9,0),(0,1.2)],(200,80,65),4)
        f += B(0,.45,-.92,.5,.9,.05,(125,80,55))
        for x in (-.75,.75): f += B(x,1,-.92,.5,.45,.05,(150,215,245))
        return f
    if kind == "rock":  return R(0,0,0,[(.6,0),(.45,.35),(0,.55)],(145,145,155),6)
    if kind == "bush":  return O(-.3,.25,0,.3,(80,165,75)) + O(.3,.25,0,.3,(80,165,75)) + O(0,.4,0,.4,(95,180,80))
    if kind == "flower": return B(0,.2,0,.05,.4,.05,(50,130,60)) + O(0,.45,0,.14,(245,110,170),8)
    if kind == "lamp":  return B(0,1,0,.1,2,.1,(70,70,90)) + O(0,2.15,0,.2,(255,235,150))
    if kind == "bench":
        return (B(0,.46,0,1.5,.12,.5,(170,110,60)) + B(0,.85,.25,1.5,.25,.08,(170,110,60))
                + B(-.6,.2,0,.1,.4,.4,(70,70,80)) + B(.6,.2,0,.1,.4,.4,(70,70,80)))

def actor3d(a, st, t):
    k, x, y, f = a["kind"], st["x"], st["lift"], st["face"]
    out = []
    if k in ("boy", "girl"):
        shirt = tuple(a.get("color", (235,90,140) if k == "girl" else (60,120,220)))
        skin, hair = (242,190,145), (60,40,35)
        sw = st["swing"]*.25
        for side, s in ((-.16, sw), (.16, -sw)):
            out += box(x+side+s/2, y+.35, 0, .18, .65, .2, (55,65,100)) + box(x+side+s, y+.06, -.05, .22, .12, .34, (50,40,50))
        if k == "girl": out += revolve(x, y+.5, 0, [(.48,0),(.25,.82)], shirt)
        else:           out += box(x, y+.98, 0, .62, .68, .36, shirt)
        for side in (-1, 1):
            up = side == 1 and st["wave"] is not None
            hx = x + (side*.55 + (.12*st["wave"] if up else -side*sw*.5))
            hy = y + (1.65 if up else .8)
            out += box((hx+x+side*.38)/2, (hy+y+1.2)/2, 0, .13, abs(hy-y-1.2)+.1, .13, shirt) + ball(hx, hy, 0, .1, skin, 8)
        out += ball(x, y+1.68, 0, .4, skin, 14) + ball(x, y+1.86, .1, .39, hair, 14)
        if k == "girl": out += ball(x-.4, y+1.6, .12, .18, hair) + ball(x+.4, y+1.6, .12, .18, hair)
        for ex in (-.14, .14):
            out += box(x+ex, y+1.68, -.41, .09, .03 if st["blink"] else .13, .03, INK)
        out += box(x, y+1.48, -.39, .17, .04+.1*st["mouth"], .03, (140,50,60))
    elif k == "dog":
        c, sw = (190,130,75), st["swing"]*.15
        for i, lx in enumerate((-.35,-.2,.2,.35)):
            out += box(x+lx+(sw if i % 2 else -sw), .22, .12 if i % 2 else -.12, .1, .45, .1, c)
        out += box(x, .57, 0, 1.0, .4, .42, c) + ball(x+.55*f, .9, 0, .27, c) + ball(x+.8*f, .82, -.05, .13, (235,200,160))
        out += ball(x+.93*f, .85, -.08, .05, INK, 6) + box(x+.62*f, .96, -.27, .06, .08, .03, INK)
        out += box(x+.45*f, 1.12, 0, .12, .28, .34, (110,70,45)) + box(x-.6*f, .85+sw*.5, 0, .1, .45, .1, c)
    elif k == "car":
        c = tuple(a.get("color", (230,70,60)))
        out += box(x, .62, 0, 2.6, .55, 1.2, c) + box(x-.1*f, 1.15, 0, 1.4, .55, 1.1, c)
        for wx in (-.45, .25): out += box(x+wx*f, 1.18, -.57, .55, .34, .03, (160,220,245))
        for wx in (-.8, .8):
            for wz in (-.65, .65):
                out += ball(x+wx, .32, wz, .32, (40,40,50)) + ball(x+wx, .32, wz*1.45, .11, (200,200,210), 8)
        out += ball(x+1.3*f, .7, -.4, .1, (255,240,150), 8)
    elif k == "bird":
        by = 3.2 + math.sin(t*2)*.3
        out += ball(x, by, 0, .22, (80,170,230)) + ball(x+.24*f, by+.14, 0, .14, (80,170,230))
        out += box(x+.42*f, by+.12, 0, .16, .06, .08, (250,180,40))
        out += box(x, by+.1+math.sin(t*12)*.2, 0, .28, .05, .8, (50,120,200))
    return out

def make(scene, W, H):
    pal = PALETTES[scene.get("time", "day")]
    statics = []
    for kind, x, depth, sc in scatter(scene.get("seed", 1), scene.get("world", {}), -30, 45):
        faces = build(kind, sc)
        z = depth - 1.5 if depth > 3.5 else depth
        statics.append((x, z, [([(px+x, py, pz+z) for px, py, pz in p], c, (m[0]+x, m[1], m[2]+z)) for p, c, m in faces]))
    top, bot = pal["sky"]
    sky = Image.new("RGB", (1, H))
    for y in range(H):
        k = min(1, y/(H*.6))
        sky.putpixel((0, y), tuple(int(a+(b-a)*k) for a, b in zip(top, bot)))
    sky = sky.resize((W, H))
    focal = max(W, H*1.2)*.9
    cam_y, cam_z, pitch, l = 3.0, -8.0, .17, pal["light"]
    cp, sp = math.cos(pitch), math.sin(pitch)

    def frame(t, cam):
        def view(p):
            x, y, z = p[0]-cam, p[1]-cam_y, p[2]-cam_z
            return (x, y*cp + z*sp, -y*sp + z*cp)
        def screen(v): return (W/2 + v[0]*focal/v[2], H*.48 - v[1]*focal/v[2])
        im = sky.copy(); d = ImageDraw.Draw(im)
        horizon = H*.48 - math.tan(pitch)*focal
        o = min(W, H)*.06
        d.ellipse([W*.8-o, H*.08-o, W*.8+o, H*.08+o], pal["orb"])
        for i in range(6):
            hx = (i*W*.28 - cam*14) % (W*1.6) - W*.3
            d.pieslice([hx-W*.22, horizon-H*.09, hx+W*.22, horizon+H*.09], 180, 360, tuple(int(v*l) for v in (100,155,135)))
        d.rectangle([0, horizon, W, H], tuple(int(v*l) for v in pal["ground"]))
        road = [view(p) for p in ((cam-20,0,-1.2), (cam+20,0,-1.2), (cam+20,0,1.2), (cam-20,0,1.2))]
        d.polygon([screen(v) for v in road], tuple(int(v*l) for v in (190,165,125)))
        faces = []
        for x, z, fs in statics:
            if abs(x-cam) < (z-cam_z)*W/focal + 3: faces += fs
        for a in scene.get("actors", []):
            new = actor3d(a, actor_state(a, t, scene["duration"]), t)
            if a["kind"] == "car":
                new = [([(x, y, z+2) for x, y, z in p], c, (m[0], m[1], m[2]+2)) for p, c, m in new]
            faces += new
        draw = []
        for pts, c, mid in faces:
            v = [view(p) for p in pts]
            if min(p[2] for p in v) < .3: continue
            a, b, e = pts[0], pts[1], pts[2]
            u, w = [b[i]-a[i] for i in range(3)], [e[i]-a[i] for i in range(3)]
            n = [u[1]*w[2]-u[2]*w[1], u[2]*w[0]-u[0]*w[2], u[0]*w[1]-u[1]*w[0]]
            length = math.sqrt(sum(i*i for i in n)) or 1
            if sum(n[i]*(a[i]-mid[i]) for i in range(3)) < 0: n = [-i for i in n]
            cpos = (cam, cam_y, cam_z)
            if sum(n[i]*(cpos[i]-a[i]) for i in range(3)) <= 0: continue
            lit = sum(n[i]*SUN[i] for i in range(3))/length
            k = (1.08 if lit > .55 else .9 if lit > .1 else .7) * l
            col = tuple(min(255, int(q*k)) for q in c)
            draw.append((sum(p[2] for p in v)/len(v), [screen(p) for p in v], col))
        for depth, poly, col in sorted(draw, key=lambda i: -i[0]):
            edge = tuple(int(q*.6) for q in col) if depth < 22 else col
            d.polygon(poly, col, edge)
        return im
    return frame
