# Cinematic 3D toolchain

This project uses **Blender + Cycles** as its 3D renderer and **FFmpeg** to encode MP4. The cinematic renderer is a Blender Python script; do not try to install `bpy` with the project's normal pip requirements.

## Required tools

| Tool | Purpose | Link |
|---|---|---|
| Blender 4.5 LTS or a compatible newer release | 3D scene, animation, Cycles rendering, PBR shaders, camera animation and compositing | https://www.blender.org/download/ |
| FFmpeg | Encodes rendered PNG frames to H.264 MP4 and muxes audio | https://ffmpeg.org/download.html |
| Python bundled with Blender | Runs `bpy`, `mathutils` and the renderer script | Included with Blender |

The cinematic script runs inside Blender's Python environment, or with the `bpy` package from pip (`bpy==4.5.*` on Python 3.11). Tested with 4.5 LTS and 5.3 through `bpy`. The regular cartoon renderer still uses the packages in `requirements.txt`.

## Recommended asset tools

| Tool / library | Use |
|---|---|
| Poly Haven | Free CC0 HDRIs, scanned PBR textures and 3D models: https://polyhaven.com/ |
| Mixamo | Rigged human characters and motion clips; export FBX, then use Blender to clean up and export GLB when needed: https://www.mixamo.com/ |
| Rigify (included with Blender) | Build and control character rigs |
| Blender Asset Browser | Organize reusable characters, props, materials and scene assets |
| Audacity | Clean dialogue, ambience and sound effects: https://www.audacityteam.org/ |
| DaVinci Resolve or Kdenlive | Final edit, sound mix, subtitles and delivery: https://www.blackmagicdesign.com/products/davinciresolve and https://kdenlive.org/ |

These are recommendations, not all mandatory dependencies. Use properly licensed assets and keep downloaded assets in your own `assets/` folder.

## Other free tools for 2D and 3D animation

Optional programs you install yourself; the renderers here do not call them.

| Tool | Good for |
|---|---|
| Blender Grease Pencil | Hand-drawn 2D inside 3D scenes |
| OpenToonz (https://opentoonz.github.io/) | Frame-by-frame 2D cartoons |
| Synfig Studio (https://www.synfig.org/) | 2D vector animation with bones |
| Krita (https://krita.org/) | Painting sprites and backgrounds |
| Godot (https://godotengine.org/) | Real-time 2D/3D scenes |
| Manim (https://www.manim.community/) | Animated explainers and diagrams |

## Features in the cinematic renderer

- **PBR materials:** Principled BSDF, procedural colour and roughness variation, bump detail, subsurface skin and optional image maps.
- **Texture maps:** optional Base Color, Roughness, Metallic and Tangent-space Normal maps. Base Color images are loaded as sRGB; data maps are loaded as Non-Color.
- **Lighting:** warm golden-hour sun, soft sun angle, world sky or optional HDRI environment.
- **Reflections:** Cycles path tracing calculates ray-traced reflections on reflective materials. The pond material is configured as a reflective surface. Cycles traces the pond's mirror reflection directly, so it gives the planar-reflection look without EEVEE probes.
- **Ambient occlusion:** applied in the materials (`ao_strength`, `ao_distance`); AO and normal passes are also enabled for anyone editing the saved `.blend`.
- **Atmosphere and particles:** volumetric haze plus animated drifting particles.
- **Post:** glare/bloom, colour grading and the script's ACES-style tone-map curve (or AgX option).
- **Camera:** multi-shot edits of orbit, reveal, flyover, follow, push_in, pull_out, crane, tracking, top_down, dive, spiral, fpv and waypoint flights, with gentle drift and optional depth of field.
- **Characters:** jointed hips, knees, shoulders, elbows and neck; walk cycle tied to distance, breathing, blinking and gestures.
- **Asset downloader:** `scripts/fetch_assets.py` gets CC0 HDRIs and PBR texture sets from Poly Haven. The assets are CC0, but [the API has its own terms](https://polyhaven.com/our-api) (credit, and conditions for commercial use).
- **Animation and output:** 30 FPS default, motion blur, optional depth of field, GPU rendering when a supported device is available, H.264 MP4 via FFmpeg.
- **Character assets:** imports GLB/GLTF and FBX model files.

## PBR texture configuration

Add a `pbr_materials` array to a scene JSON. Paths are relative to that JSON file. Set `object_prefix` to the beginning of the imported mesh object's name.

```json
{
  "pbr_materials": [
    {
      "name": "aged_stone",
      "object_prefix": "StoneWall",
      "base_color_map": "assets/stone/basecolor.jpg",
      "roughness_map": "assets/stone/roughness.jpg",
      "metallic_map": "assets/stone/metallic.jpg",
      "normal_map": "assets/stone/normal.jpg",
      "normal_strength": 0.8
    }
  ]
}
```

Use the map type intended for each file. Do not feed a normal map into Base Color. For best results, use a complete texture set from the same source/material.

## Render a vertical 30 FPS short

From `skills/cartoon-world`:

```bash
blender -b -P scripts/cinematic.py -- examples/cinematic_short.json --still 2 --preview -o preview.png
blender -b -P scripts/cinematic.py -- examples/cinematic_short.json -o cinematic_short.mp4
```

The example is 720x1280 (9:16), 30 FPS. Preview first, then render full quality. Rendering time depends on resolution, samples, volumetrics, scene complexity and GPU/CPU.

## Quality presets

- **Preview:** use `--preview`; the script lowers resolution and samples for quick framing checks.
- **Final:** use 30 FPS, 64-128 Cycles samples, denoising, and a suitable 1080x1920 vertical or 1920x1080 landscape frame.
- **Low-end hardware:** reduce samples, volumetric density, particle count and resolution; render a short test before a long sequence.
- **Continuity:** reuse the same seed, asset files, material settings, character rigs and lighting setup across shots. Keep a consistent camera lens and colour pipeline unless the story calls for a change.

## Important limitations

- The built-in primitive characters are placeholders, not production-quality human characters. For realistic people, use properly licensed rigged models and animation clips, then refine them in Blender.
- A 30 FPS setting controls output frame rate; it does not guarantee real-time rendering or smooth motion if the animation is poorly keyed.
- A GPU is optional. Blender can render on CPU, but complex Cycles scenes may be slow.
- The script creates a fixed environment layout. For a custom location, build or import a Blender scene and extend the scene-building functions.

## Grass, rocks and temple detail

`scripts/nature.py` builds grass blades and noise-displaced rocks and instances them. Tune with `"grass"` (tufts, default 14000) and `"rocks"` (default 320) in the scene JSON; use 0 to switch off. `scripts/temple.py` builds the carved temples.

## Realistic human characters

The built-in figures are stylised. For realistic faces use a human character model:

1. In Blender 4.2+ install the free [MPFB add-on](https://extensions.blender.org/add-ons/mpfb/) (MakeHuman).
2. Create a human, add a rig first, then skin, eyes, hair and clothes.
3. Add a walk or talk animation (retargeted motion capture, or export to Mixamo and back).
4. Export as GLB and list it in the scene:

```json
{"models": [{"file": "assets/hero.glb", "from": [-4, 0], "to": [-0.7, 0], "scale": 1.0, "turn": 0, "loop": true}]}
```

The model's own animation loops while it travels. Change `turn` (degrees) if it faces the wrong way. Remove the matching entry from `characters`.
