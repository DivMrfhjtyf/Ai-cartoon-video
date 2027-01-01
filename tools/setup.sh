#!/usr/bin/env bash
# Install Blender 4.5 as a Python module (.venv) so scenes can be rendered without the app.
set -euo pipefail
cd "$(dirname "$0")/.."
command -v ffmpeg >/dev/null || { echo "Please install ffmpeg first."; exit 1; }
command -v uv >/dev/null || python3 -m pip install -q uv 2>/dev/null \
  || python3 -m pip install -q --break-system-packages uv
UV=$(command -v uv || echo "python3 -m uv")
[ -x .venv/bin/python ] || $UV venv -q -p 3.11 .venv
$UV pip install -q -p .venv/bin/python 'bpy>=4.5,<4.6' 'Pillow>=10.1'
cd skills/cartoon-world
echo "Ready. From skills/cartoon-world run:"
echo "  ../../.venv/bin/python tools/blender.py scripts/cinematic.py -- examples/cinematic.json -o out.mp4"
