"""Drone camera: eased moves, multi-shot edits, waypoint flights and handheld drift."""
import bpy, math, sys
from mathutils import Vector
import compat

def V(*a): return Vector(a)

# kind -> function(eased progress) -> (position, look-at)
MOVES = {
    "orbit":    lambda e: (V(21*math.cos(math.radians(-125+70*e)), 21*math.sin(math.radians(-125+70*e)), 6.5), V(0,2,2.8)),
    "reveal":   lambda e: (V(0, -8-16*e, 1.6+10*e), V(0, 1+9*e, 1.6+1.5*e)),
    "flyover":  lambda e: (V(-14+22*e, -20+9*e, 11-3*e), V(0, 8, 1.5)),
    "follow":   lambda e: (V(-7+11*e, -9, 3), V(-3+7*e, 0, 1.4)),
    "push_in":  lambda e: (V(0, -20+9*e, 7-1.5*e), V(0, 2, 2)),
    "pull_out": lambda e: (V(0, -11-13*e, 3+8*e), V(0, 2, 2)),
    "crane":    lambda e: (V(-11+8*e, -14+4*e, 3+12*e), V(0, 5, 2)),
    "tracking": lambda e: (V(-12+18*e, -12, 4.5), V(-4+8*e, 0, 1.6)),
    "top_down": lambda e: (V(-5+10*e, -5+2*e, 30-6*e), V(-5+10*e, 1, 0)),
    "dive":     lambda e: (V(0, -34+24*e, 24-21*e), V(0, 8-7*e, 2-.5*e)),
    "spiral":   lambda e: (V((9+13*e)*math.cos(math.radians(-145+90*e)), (9+13*e)*math.sin(math.radians(-145+90*e)), 2+11*e), V(0,1,1.8)),
    "fpv":      lambda e: (V(4.5*math.sin(e*math.pi*2), -26+19*e, 3.2+1.6*math.cos(e*math.pi*2)), V(1.5*math.sin(e*math.pi*2+1), 4, 2)),
}

def spline(points, e):
    """Catmull-Rom through the waypoints."""
    p = [Vector(q) for q in points]
    p = [p[0]] + p + [p[-1]]
    n = len(p) - 3
    i = min(int(e*n), n-1); t = e*n - i
    a, b, c, d = p[i:i+4]
    return .5*(2*b + (c-a)*t + (2*a-5*b+4*c-d)*t*t + (3*b-a-3*c+d)*t*t*t)

def pose(shot, p):
    e = p*p*(3-2*p)
    kind = shot.get("drone", "orbit")
    if kind == "waypoints":
        path = shot.get("path", [])
        if len(path) < 2: sys.exit("'waypoints' needs a 'path' with at least 2 [x,y,z] points")
        return spline(path, e), Vector(shot.get("look", [0, 2, 2]))
    if kind not in MOVES:
        sys.exit(f"drone must be one of {sorted(MOVES)} or waypoints")
    pos, look = MOVES[kind](e)
    return pos, Vector(shot["look"]) if "look" in shot else look

def build(SC, S, N, FPS, DUR):
    shots = SC.get("shots") or [{"drone": SC.get("drone", "orbit"), "duration": DUR}]
    total = sum(s.get("duration", DUR/len(shots)) for s in shots)
    bounds, at = [], 0.0
    for s in shots:
        length = s.get("duration", DUR/len(shots)) * DUR / total      # fit shots to the video length
        bounds.append((round(at*FPS)+1, max(round((at+length)*FPS), round(at*FPS)+1), s))
        at += length

    cam = bpy.data.cameras.new("cam")
    if SC.get("dof", False):
        cam.dof.use_dof = True; cam.dof.aperture_fstop = SC.get("f_stop", 2.8)
    co = bpy.data.objects.new("cam", cam); S.collection.objects.link(co); S.camera = co
    sway = SC.get("sway", .05)
    rot = None
    for first, last, shot in bounds:
        rot = None
        for f in range(first, min(last, N)+1):
            pos, look = pose(shot, (f-first)/max(1, last-first))
            t = f/FPS                                                 # gentle wind drift
            pos = pos + V(math.sin(t*1.7)+.5*math.sin(t*3.1), 0, math.sin(t*2.3)) * sway
            q = (look-pos).to_track_quat("-Z", "Y")
            eul = q.to_euler("XYZ", rot) if rot else q.to_euler()
            rot = eul
            co.location = pos; co.rotation_euler = eul
            cam.lens = shot.get("lens", SC.get("lens", 30))
            cam.dof.focus_distance = (look-pos).length
            co.keyframe_insert("location", frame=f); co.keyframe_insert("rotation_euler", frame=f)
            cam.keyframe_insert("lens", frame=f); cam.dof.keyframe_insert("focus_distance", frame=f)
    cuts = {min(last, N) for _, last, _ in bounds[:-1]}
    for owner in (co, cam):                                           # hard cuts between shots
        for fc in compat.fcurves(owner):
            for k in fc.keyframe_points:
                if int(k.co.x) in cuts: k.interpolation = "CONSTANT"
