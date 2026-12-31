# Five-zone procedural open world

This starter scene builds one connected Blender world with five areas:

1. **Mountain range** — large rocky peaks with snow caps.
2. **Forest** — clusters of procedural trees.
3. **Village** — small houses with doors, windows and pitched roofs.
4. **City** — taller buildings with rows of windows.
5. **Road network and cars** — asphalt roads, dashed markings and three simple cars animated along the main road.

## Requirements
- Blender 4.x
- A computer capable of running Blender. Cycles rendering can be slow on a CPU.

## Run from the repository root

Create and save the Blender scene:

```bash
blender -b -P skills/cartoon-world/scripts/create_open_world.py
```

Render a preview image:

```bash
blender -b -P skills/cartoon-world/scripts/create_open_world.py -- --render
```

## Output
- `open_world_5_zones.blend`
- `open_world_preview.png` (only when using `--render`)

## Important limitations
This is a procedural **starter environment**, not a finished game. The houses, trees, cars and mountains are generated from simple meshes. The cars have basic location animation; there is no player controller, collision system, traffic AI, roads navigation, terrain streaming, or game-engine export setup yet. Open the saved blend file in Blender to inspect and extend it.
