#!/usr/bin/env python3
"""Install the libraries this project needs.  Run from the repository root:  python setup_libraries.py"""
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
# Blender extension IDs from extensions.blender.org
EXTENSIONS = ["mpfb", "antlandscape", "sapling_tree_gen"]


def run(cmd):
    print(">", " ".join(cmd))
    return subprocess.run(cmd).returncode == 0


def main():
    failed = []
    req = ROOT / "skills" / "cartoon-world" / "requirements.txt"
    if not run([sys.executable, "-m", "pip", "install", "-r", str(req)]):
        failed.append("Pillow")

    if not shutil.which("ffmpeg"):
        failed.append("FFmpeg (install from https://ffmpeg.org/download.html)")

    blender = shutil.which("blender")
    if not blender:
        failed.append("Blender (install from https://www.blender.org/download/ and add it to PATH)")
    else:
        for ext in EXTENSIONS:
            if not run([blender, "--online-mode", "--command", "extension", "install", "--sync", "--enable", ext]):
                failed.append(f"Blender extension {ext}")

    if failed:
        print("\nNot installed:")
        for item in failed:
            print(" -", item)
        sys.exit(1)
    print("\nAll commands finished. Check the extensions in Blender's preferences.")


if __name__ == "__main__":
    main()
