#!/usr/bin/env python3
"""Install Python requirements and optional Blender extensions.

Run from the repository root:
    python setup_libraries.py

Blender, FFmpeg and external asset services are not installed by pip.
"""
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

# Official Blender Extensions slugs. These are optional add-ons; built-in
# Blender features such as Rigify, Geometry Nodes, Ocean and Cycles are not
# installed separately.
BLENDER_EXTENSIONS = (
    "mpfb",
    "antlandscape",
    "sapling-tree-gen",
)


def run(cmd):
    print(">", " ".join(cmd))
    return subprocess.run(cmd, check=False).returncode == 0


def main():
    failed = []
    requirements = ROOT / "skills" / "cartoon-world" / "requirements.txt"

    if not run([sys.executable, "-m", "pip", "install", "-r", str(requirements)]):
        failed.append("Python requirements (see skills/cartoon-world/requirements.txt)")

    if not shutil.which("ffmpeg"):
        failed.append("FFmpeg (install from https://ffmpeg.org/download.html)")

    blender = shutil.which("blender")
    if not blender:
        failed.append(
            "Blender (install from https://www.blender.org/download/ and add it to PATH)"
        )
    else:
        for extension in BLENDER_EXTENSIONS:
            if not run([
                blender, "--online-mode", "--command", "extension",
                "install", "--sync", "--enable", extension,
            ]):
                failed.append(f"Optional Blender extension {extension}")

    if failed:
        print("\nItems needing attention:")
        for item in failed:
            print(" -", item)
        print(
            "\nNote: Blender's bundled bpy/mathutils modules and built-in "
            "features are not pip packages. Asset websites and desktop editors "
            "must be installed or accessed separately."
        )
        sys.exit(1)

    print("\nSetup commands finished. Check optional extensions in Blender preferences.")
    print("Rigify, Geometry Nodes, Ocean, Cycles, EEVEE and the compositor are bundled with Blender.")


if __name__ == "__main__":
    main()
