#!/usr/bin/env python3
"""Report which rendering tools are available."""
import importlib.util, shutil, sys

def main():
    has = lambda m: importlib.util.find_spec(m) is not None
    ffmpeg, pil = bool(shutil.which("ffmpeg")), has("PIL")
    three_d = bool(shutil.which("blender")) or has("bpy")
    for name, ok in (("Python 3.9+", sys.version_info >= (3, 9)), ("FFmpeg", ffmpeg), ("Pillow (2D)", pil),
                     ("Blender or bpy (3D)", three_d), ("NVIDIA GPU (optional)", bool(shutil.which("nvidia-smi")))):
        print(f"{'OK     ' if ok else 'MISSING'} {name}")
    print("2D ready" if ffmpeg and pil else "2D not ready: pip install -r requirements.txt and install FFmpeg")
    print("3D ready" if ffmpeg and three_d else "3D not ready: install Blender or pip install -r requirements-3d.txt")

if __name__ == "__main__":
    main()
