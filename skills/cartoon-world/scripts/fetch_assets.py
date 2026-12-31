#!/usr/bin/env python3
"""Download CC0 HDRIs and PBR texture sets from Poly Haven (https://polyhaven.com).

  python fetch_assets.py list hdris --search sunset
  python fetch_assets.py hdri <asset_id> --res 2k
  python fetch_assets.py texture <asset_id> --res 1k --replace stone

Assets are CC0. Use of the API has its own terms, including a "Powered by Poly Haven"
credit and conditions for commercial tools: https://polyhaven.com/our-api
"""
import argparse, json, os, re, sys, urllib.parse, urllib.request

API = "https://api.polyhaven.com"
AGENT = {"User-Agent": "cartoon-world/0.2 (github.com/DivMrfhjtyf/Ai-cartoon-video)"}
MAPS = {"base_color_map": "Diffuse", "roughness_map": "Rough", "normal_map": "nor_gl", "metallic_map": "Metal"}

def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=60) as r:
        return r.read()

def pick(node, res, fmt, what):
    try: return node[res][fmt]["url"]
    except KeyError: sys.exit(f"{what} has no {res} {fmt}; available: {sorted(node)}")

def save(url, folder):
    if urllib.parse.urlparse(url).scheme != "https": sys.exit("refusing a non-https download")
    name = os.path.basename(urllib.parse.urlparse(url).path)
    path = os.path.join(folder, name)
    if not os.path.exists(path):
        data = get(url)
        with open(path, "wb") as f: f.write(data)
    print("saved", path)
    return path.replace(os.sep, "/")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["list", "hdri", "texture"])
    ap.add_argument("name", help="asset id, or 'hdris' / 'textures' with list")
    ap.add_argument("--search", default=""); ap.add_argument("--res", default="2k")
    ap.add_argument("--out", default="assets"); ap.add_argument("--replace", default="stone")
    args = ap.parse_args()
    if args.what == "list":
        if args.name not in ("hdris", "textures"): sys.exit("list hdris or list textures")
        for key in sorted(json.loads(get(f"{API}/assets?type={args.name}"))):
            if args.search.lower() in key: print(key)
        return
    if not re.fullmatch(r"[A-Za-z0-9_-]+", args.name): sys.exit("bad asset id")
    files = json.loads(get(f"{API}/files/{args.name}"))
    folder = os.path.join(args.out, args.name); os.makedirs(folder, exist_ok=True)
    if args.what == "hdri":
        if "hdri" not in files: sys.exit("not an HDRI")
        path = save(pick(files["hdri"], args.res, "hdr", args.name), folder)
        print("\nAdd to your scene JSON (path relative to that file):")
        print(json.dumps({"hdri": path}))
        return
    spec = {"name": args.name, "replace": args.replace, "texture_scale": .5}
    for key, source in MAPS.items():
        if source in files:
            spec[key] = save(pick(files[source], args.res, "jpg", source), folder)
    if "base_color_map" not in spec: sys.exit("not a texture set")
    print("\nAdd to your scene JSON (paths relative to that file):")
    print(json.dumps({"pbr_materials": [spec]}, indent=2))

if __name__ == "__main__":
    main()
