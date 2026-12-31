"""Jointed cartoon figures with walk cycle, breathing, waving, talking and blinking.

Each joint is an empty (hip, knee, shoulder, elbow, neck), so limbs bend like a puppet rig
instead of sliding. A figure faces -Y at rest.
"""
import bpy, math

ACTIONS = ("idle", "wave", "talk", "point", "namaste", "cheer")

def joint(name, parent, loc):
    e = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(e)
    e.parent, e.location = parent, loc
    return e

def ball(parent, loc, r, m, scale=(1,1,1)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=24, ring_count=12)
    o = bpy.context.object; o.parent, o.location, o.scale = parent, loc, scale
    o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = True
    return o

def tube(parent, loc, r1, r2, h, m):
    """Tapered cylinder, radius r1 at the bottom and r2 at the top."""
    bpy.ops.mesh.primitive_cone_add(vertices=20, radius1=r1, radius2=r2, depth=h)
    o = bpy.context.object; o.parent, o.location = parent, loc
    o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = len(p.vertices) == 4
    return o

def build(spec, i, mat, gold):
    skin = mat(f"skin{i}", tuple(spec.get("skin", (.62,.3,.17))), rough=.45, sss=.5)
    dress = mat(f"dress{i}", tuple(spec.get("color", (.05,.12,.55))), rough=.65, scale=80, bump=.25)
    pants = mat(f"pants{i}", (.55,.42,.2), rough=.7, scale=60, bump=.2)
    hair = mat(f"hair{i}", (.012,.008,.008), rough=.35)
    white = mat(f"eye{i}", (.8,.8,.78), rough=.15)
    lips = mat(f"lips{i}", (.22,.03,.03), rough=.3)

    root = joint(f"figure{i}", None, (0,0,0))
    body = joint("body", root, (0,0,.95))                      # pelvis
    tube(body, (0,0,-.08), .4, .24, .55, dress)                # skirt / kurta
    tube(body, (0,0,.45), .23, .3, .55, dress)                 # chest
    tube(body, (0,0,.18), .265, .265, .08, gold)               # belt
    j = {"root": root, "body": body}
    for side, x in (("L", -1), ("R", 1)):
        hip = j["hip"+side] = joint("hip", body, (x*.14, 0, -.05))
        tube(hip, (0,0,-.22), .09, .115, .46, pants)
        knee = j["knee"+side] = joint("knee", hip, (0,0,-.44))
        ball(knee, (0,0,0), .09, pants)
        tube(knee, (0,0,-.2), .065, .09, .42, pants)
        ball(knee, (0,-.07,-.41), .095, hair, (1,1.65,.65))     # shoe
        sh = j["sh"+side] = joint("shoulder", body, (x*.34, 0, .64))
        ball(sh, (0,0,0), .105, dress)
        tube(sh, (0,0,-.18), .07, .095, .38, dress)
        el = j["el"+side] = joint("elbow", sh, (0,0,-.37))
        ball(el, (0,0,0), .07, skin)
        tube(el, (0,0,-.16), .05, .068, .32, skin)
        ball(el, (0,0,-.37), .08, skin, (.85,.7,1.15))          # hand

    neck = j["neck"] = joint("neck", body, (0,0,.74))
    tube(neck, (0,0,.02), .08, .08, .14, skin)
    ball(neck, (0,0,.32), .29, skin, (1,.95,1.08))
    ball(neck, (0,.05,.39), .31, hair, (1.03,1,1))              # hair cap, behind the face
    ball(neck, (0,-.28,.28), .04, skin, (1,1.1,1.2))            # nose
    for side, x in (("L", -1), ("R", 1)):
        eye = j["eye"+side] = joint("eye", neck, (x*.105, -.255, .35))
        ball(eye, (0,0,0), .052, white, (1,.6,1))
        ball(eye, (0,-.03,0), .027, hair, (1,.6,1))
        brow = tube(neck, (x*.11,-.28,.43), .012, .012, .11, hair); brow.rotation_euler.y = math.radians(90)
        ball(neck, (x*.285,0,.31), .06, skin, (.5,.8,1.2))      # ear
        ball(neck, (x*.3,-.01,.23), .025, gold)                 # earring
    j["mouth"] = ball(neck, (0,-.268,.18), .05, lips, (1.4,.5,.25))
    if spec.get("crown", True):
        tube(neck, (0,0,.66), .19, .23, .1, gold); tube(neck, (0,0,.8), .02, .17, .2, gold)
    root.scale = [spec.get("scale", 1)]*3
    return j

def route(a, f, N, FPS):
    """Position, distance walked, speed factor and heading at frame f."""
    x0, y0 = a.get("from", [0, 0]); x1, y1 = a.get("to", [x0, y0])
    start = a.get("start", 0); end = a.get("end", (N-1)/FPS)
    p = min(max(((f-1)/FPS - start)/max(1e-6, end-start), 0), 1)
    e = p*p*(3-2*p)
    length = math.hypot(x1-x0, y1-y0)
    gait = min(1, 6*p*(1-p)*1.6) if length else 0              # ease the legs in and out
    heading = math.atan2(x1-x0, -(y1-y0)) if length else 0
    return (x0+(x1-x0)*e, y0+(y1-y0)*e), length*e, gait, heading

def move(o, a, N, FPS):
    """Position and heading for imported models (use "turn" if one faces the wrong way)."""
    for f in range(1, N+1):
        (x, y), _, _, heading = route(a, f, N, FPS)
        o.location = (x, y, 0); o.keyframe_insert("location", frame=f)
        o.rotation_euler.z = heading + math.radians(a.get("turn", 0))
        o.keyframe_insert("rotation_euler", frame=f)

def current(a, t):
    for c in a.get("actions", []):
        if c.get("start", 0) <= t < c.get("end", 1e9):
            return c.get("action", "idle"), min(1, (t-c.get("start", 0))/.35, (c.get("end", 1e9)-t)/.35)
    return a.get("action", "idle"), 1

def animate(j, a, N, FPS):
    for c in [a] + a.get("actions", []):
        if c.get("action", "idle") not in ACTIONS: raise SystemExit(f"action must be one of {ACTIONS}")
    face = math.radians(a.get("face", 0))
    scale = a.get("scale", 1)
    offset = sum(a.get("from", [0, 0])) * .7                    # desynchronise characters
    for f in range(1, N+1):
        t = (f-1)/FPS
        (x, y), dist, gait, heading = route(a, f, N, FPS)
        phase = dist/scale/1.1*2*math.pi                        # steps follow distance: no foot sliding
        turn = heading
        if heading:                                             # turn to the camera after arriving
            done = min(max((t - a.get("end", (N-1)/FPS) + .5)/.5, 0), 1)
            turn = heading + math.atan2(math.sin(face-heading), math.cos(face-heading))*done
        else: turn = face
        rot = {k: [0,0,0] for k in ("body","neck","hipL","hipR","kneeL","kneeR","shL","shR","elL","elR")}
        for side, s in (("L", 0), ("R", math.pi)):
            rot["hip"+side][0] = math.sin(phase+s)*.55*gait
            rot["knee"+side][0] = max(0, math.cos(phase+s+math.pi))*.95*gait
            rot["sh"+side][0] = -math.sin(phase+s)*.45*gait
            rot["el"+side][0] = -(.15 + .25*gait)
        breath = math.sin(t*2.1+offset)
        rot["shL"][1], rot["shR"][1] = .09+.02*breath, -.09-.02*breath
        rot["neck"] = [.025*breath, 0, .12*math.sin(t*.7+offset)*(1-gait)]
        rot["body"] = [.07*gait, 0, .07*math.sin(phase)*gait]
        kind, w = current(a, t)
        mouth = .25
        def blend(name, axis, value): rot[name][axis] += (value - rot[name][axis])*w
        if kind == "wave":
            blend("shR", 1, -1.9); blend("shR", 0, -.2); blend("elR", 0, 0); blend("elR", 1, -.9 + .5*math.sin(t*9))
        elif kind == "point":
            blend("shR", 0, -1.45); blend("elR", 0, -.05)
        elif kind == "namaste":
            for side, s in (("L", -1), ("R", 1)):
                blend("sh"+side, 0, -.55); blend("sh"+side, 1, s*.28); blend("el"+side, 0, -1.6); blend("el"+side, 1, s*.55)
            blend("neck", 0, .22)
        elif kind == "cheer":
            for side, s in (("L", -1), ("R", 1)):
                blend("sh"+side, 1, -s*(2.6 + .15*math.sin(t*10))); blend("el"+side, 0, -.2)
        elif kind == "talk":
            mouth = .25 + .75*abs(math.sin(t*11)*math.sin(t*3.3+offset))*w
            blend("shR", 0, -.45+.2*math.sin(t*2.6)); blend("elR", 0, -1.0+.3*math.sin(t*3.7))
            rot["neck"][0] += .07*math.sin(t*5)*w

        hop = abs(math.sin(t*7))*.14*w if kind == "cheer" else 0
        root = j["root"]; root.location = (x, y, hop); root.rotation_euler.z = turn
        root.keyframe_insert("location", frame=f); root.keyframe_insert("rotation_euler", frame=f)
        j["body"].location.z = .95 + .045*abs(math.cos(phase))*gait - .02*gait + .006*breath
        j["body"].keyframe_insert("location", frame=f)
        for name, r in rot.items():
            j[name].rotation_euler = r; j[name].keyframe_insert("rotation_euler", frame=f)
        blink = .12 if (t + offset) % 3.2 < .12 else 1
        for side in "LR":
            j["eye"+side].scale.z = blink; j["eye"+side].keyframe_insert("scale", frame=f)
        j["mouth"].scale.z = mouth; j["mouth"].keyframe_insert("scale", frame=f)
