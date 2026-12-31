#!/usr/bin/env python3
"""Render a scene JSON to MP4.  python cartoon.py scene.json -o out.mp4 [--mode 2d|3d] [--audio voice.mp3]"""
import argparse, json, os, shutil, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
import render2d, render3d
from common import ACTORS, ACTIONS, PALETTES, caption_at

def font(size):
    for name in ("Nirmala.ttf", "NotoSansDevanagari-Bold.ttf", "NotoSansDevanagari-Regular.ttf", "DejaVuSans-Bold.ttf", "arialbd.ttf"):
        try: return ImageFont.truetype(name, size)
        except OSError: pass
    return ImageFont.load_default(size)

def validate(sc):
    if sc.get("mode") == "3d" and {"temple", "tent"} & set(sc.get("world", {})): sys.exit("temple and tent are 2d only")
    if sc.get("duration", 0) <= 0: sys.exit("'duration' must be a positive number of seconds")
    if sc.get("time", "day") not in PALETTES: sys.exit(f"'time' must be one of {list(PALETTES)}")
    for a in sc.get("actors", []):
        if a.get("kind") not in ACTORS: sys.exit(f"actor kind must be one of {ACTORS}")
        if sc.get("mode") == "3d" and (a["kind"] in ("warrior", "krishna", "chariot", "sprite")): sys.exit(f"'{a['kind']}' is 2d only")
        if a.get("action", "idle") not in ACTIONS: sys.exit(f"action must be one of {ACTIONS}")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("scene"); ap.add_argument("-o", "--out", default="video.mp4")
    ap.add_argument("--mode", choices=["2d", "3d"]); ap.add_argument("--audio")
    ap.add_argument("--still", type=float, help="save one PNG at this second")
    args = ap.parse_args()
    with open(args.scene, encoding="utf-8") as f: sc = json.load(f)
    if args.mode: sc["mode"] = args.mode
    validate(sc)
    base = os.path.dirname(os.path.abspath(args.scene))
    for a in sc.get("actors", []):
        if a["kind"] == "sprite": a["image"] = os.path.join(base, a.get("image", ""))
    W, H = sc.get("size", [1280, 720]); fps = sc.get("fps", 24); SS = 2
    frame = (render3d if (args.mode or sc.get("mode", "2d")) == "3d" else render2d).make(sc, W*SS, H*SS)
    fnt = font(int(min(W, H)*.052))
    c0, c1 = sc.get("camera", [0, 0])

    def render(t):
        p = t / sc["duration"]; p = p*p*(3-2*p)
        im = frame(t, c0 + (c1-c0)*p).resize((W, H), Image.LANCZOS)
        text = caption_at(sc, t)
        if text:
            ImageDraw.Draw(im).text((W/2, H*.95), text, "white", fnt, "ms", stroke_width=4, stroke_fill="black")
        return im

    if args.still is not None:
        render(args.still).save(args.out); return
    if not shutil.which("ffmpeg"): sys.exit("ffmpeg not found: install it and add it to PATH")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{W}x{H}", "-r", str(fps), "-i", "-"]
    if args.audio: cmd += ["-i", args.audio, "-af", "apad", "-c:a", "aac"]
    cmd += ["-t", str(sc["duration"]), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", args.out]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    total = int(sc["duration"]*fps)
    for i in range(total):
        ff.stdin.write(render(i/fps).tobytes())
        if i % fps == 0: print(f"frame {i}/{total}", flush=True)
    ff.stdin.close()
    if ff.wait(): sys.exit("ffmpeg failed")
    print("saved", args.out)

if __name__ == "__main__":
    main()
