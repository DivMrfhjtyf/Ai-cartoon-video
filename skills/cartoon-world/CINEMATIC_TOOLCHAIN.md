# Cinematic 3D toolchain

This project uses **Blender + Cycles** as its 3D renderer and **FFmpeg** to encode MP4. The cinematic renderer is a Blender Python script; do not try to install `bpy` with the project's normal pip requirements.

## Required tools

| Tool | Purpose | Link |
|---|---|---|
| Blender 4.5 LTS or a compatible newer release | 3D scene, animation, Cycles rendering, PBR shaders, camera animation and compositing | https://www.blender.org/download/ |
| FFmpeg | Encodes rendered PNG frames to H.264 MP4 and muxes audio | https://ffmpeg.org/download.html |
| Python bundled with Blender | Runs `bpy`, `mathutils` and the renderer script | Included with Blender |

The cinematic script runs inside Blender's Python environment. The regular cartoon renderer still uses the packages in `requirements.txt`.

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

## Features in the cinematic renderer

- **PBR materials:** Principled BSDF, procedural colour and roughness variation, bump detail, subsurface skin and optional image maps.
- **Texture maps:** optional Base Color, Roughness, Metallic and Tangent-space Normal maps. Base Color images are loaded as sRGB; data maps are loaded as Non-Color.
- **Lighting:** warm golden-hour sun, soft sun angle, world sky or optional HDRI environment.
- **Reflections:** Cycles path tracing calculates ray-traced reflections on reflective materials. The pond material is configured as a reflective surface. This is not a separate EEVEE planar-reflection probe system.
- **Ambient occlusion and normals:** render passes are enabled for downstream compositing/inspection.
- **Atmosphere and particles:** volumetric haze plus animated drifting particles.
- **Post:** glare/bloom, colour grading and the script's ACES-style tone-map curve (or AgX option).
- **Camera:** eased orbit, reveal, flyover and follow shots, plus push-in, pull-out, crane and tracking moves.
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
