# Local realistic 3D asset library

Milestone 1 provides a catalogue, Python search/validation API and CLI. Large 3D
assets stay on your machine; only metadata and tools are versioned.

## Local folders

Place files under `asset_library/assets/`: `characters/`, `environments/`,
`vehicles/`, `animations/`, `outfits/`, `cameras/`, `textures/`, `hdri/`.
These directories are local-only and excluded from Git.

## Catalogue entry

Add a record to `catalog/assets.json`:

```json
{
  "id": "human_biker_male_001",
  "name": "Young Indian male biker",
  "category": "human",
  "description": "Realistic adult male character with a compatible body rig.",
  "style": "realistic",
  "tags": ["indian", "male", "adult", "biker", "rigged"],
  "status": "available",
  "model_file": "characters/human_biker_male_001.glb",
  "format": "glb",
  "rig": "humanoid",
  "animations": ["walk", "run", "idle"],
  "license": {"type": "CC0", "source": "verified source URL",
              "creator": "Creator name", "attribution": "", "verified": true}
}
```

This is a schema illustration, not a real asset or licence claim. Verify actual
licence data before marking a real asset available.

## CLI (from repository root)

```bash
python skills/cartoon-world/scripts/asset_search.py search biker
python skills/cartoon-world/scripts/asset_search.py search --category human --tag rigged
python skills/cartoon-world/scripts/asset_search.py search --status available --json
python skills/cartoon-world/scripts/asset_search.py validate
```

Search is case-insensitive and requires all query words to match. Repeated
`--tag` filters require all supplied tags. Validation reports missing local files
for records marked available.

## Python API

```python
import sys
sys.path.insert(0, "skills/cartoon-world/asset_library/library")
from asset_manager import AssetLibrary
library = AssetLibrary()
for asset in library.search("biker", category="human", tags=["rigged"]):
    print(asset["id"], library.resolve_asset_path(asset))
```

The API is Blender-independent and uses only the Python standard library.


## Procedural Python demos

Two interactive procedural 3D demos are included under `procedural/`:

- `procedural/human-body-mode.py` — shader-based human character demonstration with procedural body/face details and interactive motion/gesture controls.
- `procedural/open-world.py` — shader-based procedural city environment with moving traffic and five drone-camera paths (orbit, street, rise, top and chase).

These are standalone **Kivy + GLSL demos** originally designed for Pydroid 3, not Blender `.blend` scenes or rigged GLB character assets. They are stored as reusable source examples. They require Kivy and a compatible OpenGL ES / OpenGL graphics environment; they are not automatically consumed by the Blender cinematic renderer.

Run on a supported Python/Kivy environment:

```bash
pip install kivy
python skills/cartoon-world/asset_library/procedural/human-body-mode.py
python skills/cartoon-world/asset_library/procedural/open-world.py
```

