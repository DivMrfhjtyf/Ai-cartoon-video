# Read this first: quality brief for every video

Claude must read this whole file **before generating any animation or video**, and before planning, writing or rendering anything with this repository.

## Goal
Detailed, realistic 2D and 3D animation with proper drone shots.

## Required look (3D, `scripts/cinematic.py`)
- [ ] PBR materials with procedural textures, normal/bump detail and roughness variation
- [ ] Subsurface scattering on skin and leaves
- [ ] Golden-hour sun or HDRI lighting, with soft shadows
- [ ] Ambient occlusion (path traced by Cycles)
- [ ] Reflections, including the flat reflective pond (ray traced, not an EEVEE planar probe)
- [ ] Volumetric fog
- [ ] Particle system
- [ ] Bloom, motion blur, colour grading, ACES-style tone mapping
- [ ] Drone camera moves: reveal, flyover, orbit, spiral, fpv, top_down, follow, tracking, crane, push_in, pull_out
- [ ] Use a graphics card when one is available; fall back to CPU

## Feature checklist for the helper library (`scripts/features.py`)
Use these in custom Blender scene scripts. Pick what the story needs and say which ones were left out and why.

| Feature | Use |
|---|---|
| Rigged character, walk cycle | `rigged_character`, `walk_cycle` |
| Motion capture (BVH) | `load_mocap` |
| Custom models and objects (GLB, GLTF, FBX) | `import_model` |
| Custom hull | `boat_hull` |
| Wave physics, foam, water reflection | `ocean` |
| Flow map streams and waterfalls | `flow_map_water` |
| Rigid-body physics | `physics_drop` |
| Particle system and effects | `particles` |
| Fractal trees, alpha masking | `fractal_tree`, `leaf_material` |
| Displacement mapping, procedural textures | `displaced_ground` |
| HDRI lighting | `sky(hdri=...)` |
| Golden-hour sun, soft and contact shadows, ambient occlusion | `sun` with Cycles |
| Volumetric fog and light shafts | `volumetric_light` |
| Emissive and bloom | `material(emit=...)`; bloom in the compositor (`cinematic.py`) |
| Dynamic drone camera, roll and upside down, motion blur | `drone_camera` |

Demo of the helpers: `python examples/feature_demo.py demo.png`

## Libraries and tools
- Blender 4.5 LTS or 5.x (`bpy`): Cycles, Ocean modifier, rigid body physics, BVH, FBX and glTF import
- FFmpeg, Pillow, NumPy (`requirements.txt`, `requirements-3d.txt`)
- Assets: Poly Haven (HDRIs, textures), Mixamo (rigged characters and motion). Check each licence.
- A graphics card is optional but much faster.

## Output
30 FPS. 1080x1920 for vertical shorts, 1920x1080 for landscape.

## Commands (run from this folder)
    python scripts/check_setup.py
    blender -b -P scripts/cinematic.py -- examples/cinematic.json -o cinematic.mp4
    blender -b -P scripts/cinematic.py -- examples/drone_reel.json --quality standard -o reel.mp4
    python scripts/cartoon.py examples/reel_2d.json -o reel_2d.mp4

## Workflow
1. Run `check_setup.py`.
2. Search the asset catalogue; use licensed rigged models and HDRIs when present.
3. Render a still for every shot and look at it: framing, characters visible, no black or blown-out surfaces.
4. Estimate render time from the still and tell the user before a long render.
5. Render, then watch frames from the result before delivering.

## Honesty
State the real render resolution and samples. Upscaled output is not native. Built-in figures are placeholders, not realistic humans.
