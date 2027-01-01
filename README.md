# Ai-cartoon-video

Create 2D and 3D animated videos with Python, Blender, Claude Code, or the command line. The repository includes a lightweight cartoon renderer and a separate cinematic 3D workflow for realistic materials, imported models, and camera animation.

## Features

- 2D and simple low-poly 3D scene generation with Python.
- Cinematic Blender rendering with PBR materials, lighting, haze, particles, motion blur, and animated camera moves.
- GLB, GLTF, and FBX model import in the cinematic renderer.
- A local 3D asset catalogue and Python search/validation tools.
- Claude Code plugin and skill integration.

## Install in Claude Code

```text
/plugin marketplace add DivMrfhjtyf/Ai-cartoon-video
/plugin install cartoon-world@ai-cartoon-video
```

Then ask Claude Code to create a scene or video, for example:

> Make a cinematic 3D video about a boy and his dog in an Indian village.

## Install in the Claude app

Download this repository, zip the `skills/cartoon-world` folder, and upload the ZIP as a skill. Enable code execution in the Claude app.

## Run the basic renderer without Claude

```bash
pip install -r skills/cartoon-world/requirements.txt

python skills/cartoon-world/scripts/cartoon.py \
  skills/cartoon-world/examples/village.json -o village.mp4

python skills/cartoon-world/scripts/cartoon.py \
  skills/cartoon-world/examples/village.json --mode 3d -o village3d.mp4
```

The basic renderer requires Python 3.9+ and FFmpeg.

### Basic scene objects

- **People:** boy, girl (walk, wave, jump, talk, blink).
- **Animals and vehicles:** dog, bird, car.
- **World:** tree, pine, house, rock, bush, flower, lamp, bench, hills, clouds (2D), sun/moon, road.
- **Time of day:** day, sunset, night.

The basic 3D mode uses a simple low-poly style and does not require a GPU. It does not generate voice automatically; provide your own audio with `--audio`.

## Cinematic 3D rendering with Blender

For realistic 3D scenes, install Blender 4.5 LTS (or a compatible newer version) and FFmpeg. Blender supplies the Python modules used by the cinematic renderer; do not try to pip-install `bpy`.

From the repository root:

```bash
cd skills/cartoon-world

# Render a preview still
blender -b -P scripts/cinematic.py -- examples/cinematic_short.json \
  --still 2 --preview -o still.png

# Render the example video
blender -b -P scripts/cinematic.py -- examples/cinematic_short.json \
  -o cinematic_short.mp4
```

The cinematic example is configured for vertical 720x1280 output at 30 FPS. The renderer supports:

- Procedural PBR materials and optional Base Color, Roughness, Metallic, and Normal maps.
- Subsurface skin, golden-hour sunlight or HDRI lighting, soft shadows, and Cycles reflections.
- Volumetric haze, particles, motion blur, bloom, colour grading, and ACES-style tone mapping.
- Eased camera moves including orbit, reveal, flyover, follow, push-in, pull-out, crane, and tracking.
- Importing GLB, GLTF, and FBX models.

See [CINEMATIC_TOOLCHAIN.md](skills/cartoon-world/CINEMATIC_TOOLCHAIN.md) for tool recommendations, asset-library guidance, PBR map setup, and render-quality advice. A supported graphics card can be used automatically; CPU rendering is also possible.

## Local 3D asset library

Milestone 1 adds a local catalogue and asset-management layer. It is separate from the Blender renderer, so existing renderer behaviour and scene formats remain unchanged.

The catalogue is stored at:

`skills/cartoon-world/asset_library/catalog/assets.json`

The local asset folders are under:

`skills/cartoon-world/asset_library/assets/`

Supported catalogue categories:

- `human`
- `environment`
- `vehicle`
- `camera`
- `animation`
- `outfit`

The catalogue starts empty. No third-party models are bundled or downloaded automatically. Add an asset only after checking its source and licence, recording the required provenance metadata, and placing the model in the local asset directory. Local model, texture, and HDRI payloads are intentionally excluded from Git by `.gitignore`; the catalogue and licence records remain version-controlled.

### Search the asset catalogue

Run these commands from the repository root:

```bash
# Search by name, description, ID, style, or tags
python skills/cartoon-world/scripts/asset_search.py search biker

# Filter by category and tag
python skills/cartoon-world/scripts/asset_search.py search \
  --category human --tag rigged

# Validate the catalogue and check local model files
python skills/cartoon-world/scripts/asset_search.py validate

# Print matching entries as JSON
python skills/cartoon-world/scripts/asset_search.py search biker --json
```

You can also use the Python API from the repository root:

```python
from skills.cartoon_world.asset_library.library.asset_manager import (
    AssetLibrary,
)

library = AssetLibrary()
matches = library.search("biker", category="human")
for asset in matches:
    print(asset["id"], asset["name"])
```

For the catalogue format, local directory layout, and licence fields, see [the asset-library guide](skills/cartoon-world/asset_library/README.md) and [licence policy](skills/cartoon-world/asset_library/LICENSES.md).

## Example: Ancient Indian jungle temple (4K / 40 FPS)

A ready-to-render Blender scene preset is included:

`skills/cartoon-world/examples/ancient_jungle_temple.json`

It uses the cinematic renderer and a dedicated `temple_reveal_orbit` camera move: a wide aerial approach, descending push-in, and smooth orbit around the temple. The preset is configured for 3840x2160 at 40 FPS, golden-hour lighting, volumetric haze, Cycles reflections, procedural PBR-style materials, animated particles, and motion blur. Waterfall curtains and splash pools flank the temple.

From `skills/cartoon-world`, render a preview first:

```bash
blender -b -P scripts/cinematic.py -- examples/ancient_jungle_temple.json \
  --still 5 --preview -o temple_preview.png
```

Render the full 10-second MP4:

```bash
blender -b -P scripts/cinematic.py -- examples/ancient_jungle_temple.json \
  -o ancient_jungle_temple.mp4
```

A full 4K / 40 FPS Cycles render can be demanding. Check the preview and reduce `size` or `samples` in the JSON if your hardware runs out of memory. Blender and FFmpeg are required. GitHub does not run Blender or render the video when the scene preset is committed.

## Tests

Run the asset-library unit tests from the repository root:

```bash
python -m unittest discover -s skills/cartoon-world/tests -v
```

The tests cover catalogue validation, metadata search and filters, missing local files, safe path resolution, and malformed catalogue data.

## Quality brief and drone reels

Claude reads [PROMPT.md](skills/cartoon-world/PROMPT.md) first. Check tools with `python skills/cartoon-world/scripts/check_setup.py`. See `examples/drone_reel.json` (3D, multiple drone shots) and `examples/reel_2d.json` (2D), both 1080x1920 at 30 FPS. The cinematic renderer runs on Blender 4.5 or 5.x, or with `pip install -r skills/cartoon-world/requirements-3d.txt`.
