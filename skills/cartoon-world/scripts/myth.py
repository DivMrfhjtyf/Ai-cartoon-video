"""Indian mythology storybook set: bold outlines, cel shading, gold ornaments (2D only)."""
import math, random

GOLD, RED, WHITE, DARK = (250,190,40), (200,45,50), (250,245,230), (30,20,35)

def jewel(p, x, y, r, c=(30,150,110)):
    p.oval(x, y, r*1.5, r*1.5, GOLD); p.oval(x, y, r, r, c)
    p.oval(x-r*.3, y+r*.3, r*.25, r*.25, WHITE, False)

def hero(p, st, a, t):
    """kind: warrior or krishna."""
    k = a["kind"] == "krishna"
    skin = (100,160,230) if k else (222,160,108)
    dhoti = (250,185,35) if k else WHITE
    cape = (225,100,35) if k else (40,90,190)
    f, sway = st["face"], math.sin(t*2.2)*.07
    p.poly([(-.3,1.95), (.3,1.95), (.62+sway,.25), (-.62+sway,.25)], cape)
    for s in (-1, 1):
        p.limb((s*.16,.85), (s*.22,.1), skin, .17)
        p.oval(s*.22+.07*f, .07, .17, .08, (150,80,40))
    p.poly([(-.38,1.15), (.38,1.15), (.44,.3), (.08,.38), (0,.9), (-.08,.38), (-.44,.3)], dhoti)
    for x in (-.25,-.12,.12,.25): p.limb((x*.7,1.05), (x*1.25,.42), (200,160,110), .012)
    p.poly([(-.3,1.1), (.3,1.1), (.42,1.92), (-.42,1.92)], skin)
    p.poly([(.05,1.1), (.3,1.1), (.42,1.92), (.2,1.95)], tuple(int(v*.86) for v in skin))
    p.box(-.34,1.05,.34,1.2, GOLD); jewel(p, 0, 1.12, .045, RED)
    p.poly([(-.08,1.08), (.08,1.08), (.13,.55), (-.13,.55)], RED)
    for s in (-1, 1):
        hand = (s*.62, 1.25)
        if s == 1 and st["wave"] is not None: hand = (.75+.1*st["wave"], 2.05)
        elbow = (s*.58, 1.5)
        p.limb((s*.36,1.82), elbow, skin, .17); p.limb(elbow, hand, skin, .13)
        p.oval(*hand, .1, .1, skin)
        for q in (((s*.47,1.66)), ((s*.6,1.37))): p.box(q[0]-.09, q[1]-.035, q[0]+.09, q[1]+.035, GOLD)
    for i in range(9):
        a0 = math.pi*(1.15 + .7*i/8)
        jewel(p, .3*math.cos(a0), 1.98+.3*math.sin(a0), .03)
    p.box(-.11,1.88,.11,2.1, skin)
    p.oval(0, 2.48, .39, .32, DARK)
    for s in (-1, 1): p.limb((s*.33,2.45), (s*.37,1.95), DARK, .13)
    p.oval(0, 2.34, .33, .38, skin)
    for s in (-1, 1):
        x = s*.14 + .025*f
        if st["blink"]: p.limb((x-.09,2.36), (x+.09,2.36), DARK, .025)
        else:
            p.oval(x, 2.35, .095, .06, WHITE)
            p.oval(x+.02*f, 2.35, .045, .055, (90,45,25), False)
            p.oval(x+.035*f, 2.37, .016, .016, WHITE, False)
        p.limb((x-.1,2.46), (x+.09,2.47), DARK, .022)
        jewel(p, s*.35, 2.24, .04, RED)
    p.limb((.02*f,2.31), (.05*f,2.21), (150,90,70), .018)
    p.oval(0, 2.11, .09, .022+.06*st["mouth"], (170,55,70))
    p.limb((-.025,2.64), (-.01,2.5), RED if k else WHITE, .022)
    p.limb((.025,2.64), (.01,2.5), RED if k else WHITE, .022)
    p.poly([(-.38,2.6), (.38,2.6), (.27,2.92), (.12,2.86), (0,3.22), (-.12,2.86), (-.27,2.92)], GOLD)
    jewel(p, 0, 2.75, .065, RED); jewel(p, -.22, 2.71, .035); jewel(p, .22, 2.71, .035)
    if k:
        p.limb((.14,2.88), (.34,3.3), (40,120,70), .04)
        p.oval(.38,3.37,.14,.2,(30,150,100)); p.oval(.38,3.39,.08,.11,(40,80,190)); p.oval(.38,3.4,.035,.05,DARK)
    else:
        bow = [(.68+.3*math.sin(math.pi*i/10), .35+2.1*i/10) for i in range(11)]
        for u, v in zip(bow, bow[1:]): p.limb(u, v, (150,85,35), .06)
        p.limb(bow[0], bow[-1], WHITE, .012)

def flag(p, t, x, y):
    p.limb((x,0), (x,y), (120,75,40), .05)
    w = [math.sin(t*5+i)*.08 for i in range(3)]
    p.poly([(x,y), (x+.5,y-.12+w[0]), (x+1.0,y-.05+w[1]), (x+.65,y-.35+w[2]), (x,y-.6)], (240,120,25))

def horse(p, t, x, moving):
    bob = math.sin(t*9+x)*.06 if moving else 0
    for i, dx in enumerate((-.5,-.3,.35,.55)):
        sw = math.sin(t*9+i*1.7)*.25 if moving else 0
        p.limb((x+dx,.85+bob), (x+dx+sw,.08), (225,215,205), .13)
        p.oval(x+dx+sw, .07, .09, .07, (90,60,50))
    p.limb((x-.65,1.15+bob), (x-1.0,.55), (230,225,215), .17)
    p.oval(x, 1.05+bob, .75, .42, WHITE)
    p.poly([(x+.3,1.2+bob), (x+.75,2.0+bob), (x+1.0,1.95+bob), (x+.75,1.0+bob)], WHITE)
    p.oval(x+1.05, 1.9+bob, .33, .2, WHITE)
    p.poly([(x+.78,2.02+bob), (x+.85,2.35+bob), (x+.98,2.05+bob)], WHITE)
    p.oval(x+1.08, 1.96+bob, .04, .05, DARK); p.oval(x+1.3, 1.85+bob, .025, .025, DARK, False)
    p.limb((x+.72,2.05+bob), (x+.35,1.25+bob), RED, .12)
    p.box(x-.35, .8+bob, x+.3, 1.4+bob, RED)
    for i in range(3): jewel(p, x-.22+i*.2, .92+bob, .035, (40,80,190))

def chariot(p, st, a, t):
    moving = a.get("from", 0) != a.get("to", a.get("from", 0))
    flag(p, t, -1.55, 4.0)
    horse(p, t+.5, 3.0, moving); horse(p, t, 2.55, moving)
    p.limb((1.1,.8), (2.9,1.1), (130,80,40), .09)
    p.poly([(-1.7,1.75), (-1.45,.65), (1.0,.65), (1.6,1.55), (1.25,1.4), (-1.4,1.4)], (240,165,35))
    p.box(-1.35,.8,.95,1.22, RED)
    for i in range(6): jewel(p, -1.13+i*.37, 1.01, .07, (30,150,110) if i % 2 else (40,80,190))
    spin = st["x"]*1.6
    p.oval(-.35,.62,.62,.62,(150,90,35)); p.oval(-.35,.62,.48,.48,(245,200,110))
    for i in range(8):
        q = spin + i*math.pi/4
        p.limb((-.35,.62), (-.35+.54*math.cos(q), .62-.54*math.sin(q)), (150,90,35), .06)
    jewel(p, -.35, .62, .1, RED)

def temple(p):
    for i, w in enumerate((1.5,1.15,.85,.55)):
        y = i*.7
        p.box(-w, y, w, y+.55, (225,165,100)); p.box(-w-.12, y+.55, w+.12, y+.7, (185,95,60))
        for j in range(-2, 3): p.box(j*w*.36-.08, y+.1, j*w*.36+.08, y+.42, (110,60,55))
    p.oval(0, 2.95, .35, .25, GOLD); p.limb((0,3.1), (0,3.5), GOLD, .06)

def tent(p):
    p.poly([(-1.3,0), (-.9,1.1), (0,1.7), (.9,1.1), (1.3,0)], (235,210,160))
    p.poly([(-.3,0), (0,1.7), (.3,0)], RED); p.limb((0,1.7), (0,2.2), DARK, .03)
    p.poly([(0,2.2), (.5,2.08), (0,1.95)], (240,120,25))

def arrows(d, W, H, t, n):
    """Arrows flying across the sky."""
    w = max(2, int(H*.004))
    rng = random.Random(5)
    for i in range(n):
        rx, ry = rng.random(), rng.random()
        x = (rx*W*1.4 - t*W*.28*(1+.2*(i % 3))) % (W*1.3) - W*.15
        y = H*(.06 + .32*ry) + (x/W)*H*-.05
        ln, dy = W*.06, -W*.012
        d.line([x, y, x+ln, y+dy], (90,55,35), w)
        d.polygon([(x-ln*.12, y+ln*.025), (x+ln*.05, y-w*2), (x+ln*.05, y+w*2)], DARK)
        d.polygon([(x+ln*.82, y+dy*.82), (x+ln, y+dy-w*4), (x+ln*1.08, y+dy), (x+ln, y+dy+w*3)], RED)
