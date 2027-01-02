# Cinematic 3D toolchain and library catalogue

This project uses **Blender + Cycles/EEVEE** for 3D creation and rendering, and **FFmpeg** to encode MP4. Some entries below are Python packages, some are Blender features or add-ons, and some are asset websites or separate desktop applications. They are not all Python libraries and should not all be installed with pip.

## Core software and Python

| Name | Type | Purpose | Install / notes |
|---|---|---|---|
| Blender | Core application | 3D modelling, animation, rendering, compositing | https://www.blender.org/download/ |
| FFmpeg | Core command-line tool | Encode frames to H.264 MP4 and mux audio | https://ffmpeg.org/download.html |
| Python | Programming language | Runs project scripts and Blender automation | Blender bundles its own Python; use that Python for Blender scripts |
| Pillow | Python package | Image processing used by the non-Blender tools | Installed from requirements.txt |
| bpy | Blender Python API | Controls Blender scenes, objects, materials and rendering | Bundled with Blender; do not install with ordinary pip for this workflow |
| mathutils | Blender Python module | Vectors, matrices, quaternions and geometry math | Bundled with Blender |

## Characters, models and asset libraries

| Name | Type | Best use | Link / notes |
|---|---|---|---|
| MPFB (MakeHuman) | Blender extension | Create human characters and base meshes | https://extensions.blender.org/add-ons/mpfb/ |
| Quaternius | Asset library | Stylised characters, animals, vehicles, buildings, nature and animation packs | https://quaternius.com/ |
| Kenney | Asset library | Game-ready characters, props, vehicles and environment assets | https://kenney.nl/assets |
| Poly Haven | Asset website | CC0 3D models, PBR textures and HDRIs | https://polyhaven.com/ |
| ambientCG | Asset website | CC0 PBR materials, textures and HDRIs | https://ambientcg.com/ |
| BlenderKit | Blender add-on and asset service | Searchable models, materials and HDRIs | https://www.blenderkit.com/; check each asset's licence and account terms |
| Sketchfab | 3D model platform | Find specialised models | https://sketchfab.com/; check the individual model's licence and download permissions |

Do not assume that every asset on a platform has the same licence. Record the asset URL, author, licence and any attribution requirements in CREDITS.md. Reject assets with unclear permissions or incompatible terms.

## World building, terrain, trees and water

| Name | Type | Best use | Install / notes |
|---|---|---|---|
| A.N.T.Landscape | Blender extension | Procedural terrain and landscapes | https://extensions.blender.org/add-ons/antlandscape/ |
| Geometry Nodes | Built-in Blender system | Procedural environments, scattering and reusable geometry | Included with Blender |
| Sapling Tree Gen | Blender extension | Procedural trees | https://extensions.blender.org/add-ons/sapling-tree-gen/; test compatibility with the installed Blender release |
| Ocean modifier | Built-in Blender modifier | Animated ocean surfaces and waves | Included with Blender |

## Rigging, body animation and lip sync

| Name | Type | Best use | Install / notes |
|---|---|---|---|
| Rigify | Blender add-on | Generate and control character rigs | Bundled with Blender; enable it in Preferences if needed |
| Mixamo | Online animation service | Human character rigs and motion clips | https://www.mixamo.com/; export/download assets under the applicable terms |
| Quaternius Universal Animation Library | Animation asset library | Ready-made stylised character motion | https://quaternius.com/; check the pack's current licence |
| Lip Sync add-on for Blender | Blender add-on | Audio-driven mouth/viseme animation | Choose a maintained add-on compatible with your Blender version |
| Rhubarb Lip Sync | External tool | Generate mouth-cue timing from dialogue audio | https://github.com/DanielSWolf/rhubarb-lip-sync |

## Camera, simulation and rendering

| Name | Type | Best use | Install / notes |
|---|---|---|---|
| Blender cameras, paths and constraints | Built-in Blender features | Tracking, crane, orbit, flyover and drone-style shots | Included with Blender |
| Cloth, rigid body and particle systems | Built-in Blender systems | Cloth motion, collisions, physics and effects | Included with Blender |
| Cycles | Built-in render engine | Physically based path-traced rendering | Included with Blender |
| EEVEE | Built-in render engine | Fast real-time rendering and previews | Included with Blender |
| Blender compositor | Built-in post-processing | Glare, colour grading and compositing | Included with Blender |

## Sound and final editing

| Name | Type | Best use | Link |
|---|---|---|---|
| Audacity | Desktop audio editor | Clean dialogue, ambience and sound effects | https://www.audacityteam.org/ |
| DaVinci Resolve | Desktop video editor | Final edit, colour, sound mix and subtitles | https://www.blackmagicdesign.com/products/davinciresolve |
| Kdenlive | Desktop video editor | Final edit, sound mix, titles and subtitles | https://kdenlive.org/ |

## Recommended first-test setup

Start with **Blender, FFmpeg, Pillow, MPFB, Quaternius, Poly Haven and Rigify**. This is enough to build a first test scene with a human character, environment assets, materials and a basic rig. Add other tools only when a particular script or shot needs them.

- Blender, FFmpeg and Pillow are the core runtime requirements for the relevant parts of this repository.
- MPFB is an optional Blender extension; Quaternius and Poly Haven are asset sources, not Python dependencies.
- Rigify is bundled with Blender and normally only needs to be enabled.
- bpy and mathutils come from Blender's Python environment. Do not add them to the regular requirements.txt.
- BlenderKit, Sketchfab, Mixamo and other asset sources may have per-item licence or account conditions. Verify each download before use.
- Older add-ons may not work with newer Blender versions. Check compatibility before relying on them.

## Setup helper

From the repository root:

```bash
python setup_libraries.py
```

The helper installs the project's pip requirements and attempts to install the optional Blender extensions MPFB, A.N.T.Landscape and Sapling Tree Gen using their official extension slugs. It does not download asset packs, install online services, or install separate desktop editors. If an extension is incompatible with your Blender release, install or troubleshoot it separately rather than assuming setup succeeded.

## Existing renderer notes

The cinematic renderer runs inside Blender's Python environment. Do not try to install bpy with the project's normal pip requirements.

### Features in the cinematic renderer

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

### PBR texture configuration

Add a pbr_materials array to a scene JSON. Paths are relative to that JSON file. Set object_prefix to the beginning of the imported mesh object's name.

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

From skills/cartoon-world:

```bash
blender -b -P scripts/cinematic.py -- examples/cinematic_short.json --still 2 --preview -o preview.png
blender -b -P scripts/cinematic.py -- examples/cinematic_short.json -o cinematic_short.mp4
```

The example is 720x1280 (9:16), 30 FPS. Preview first, then render full quality. Rendering time depends on resolution, samples, volumetrics, scene complexity and GPU/CPU.

## Quality presets

- **Preview:** use --preview; the script lowers resolution and samples for quick framing checks.
- **Final:** use 30 FPS, 64-128 Cycles samples, denoising, and a suitable 1080x1920 vertical or 1920x1080 landscape frame.
- **Low-end hardware:** reduce samples, volumetric density, particle count and resolution; render a short test before a long sequence.
- **Continuity:** reuse the same seed, asset files, material settings, character rigs and lighting setup across shots. Keep a consistent camera lens and colour pipeline unless the story calls for a change.

## Important limitations

- The built-in primitive characters are placeholders, not production-quality human characters. For realistic people, use properly licensed rigged models and animation clips, then refine them in Blender.
- A 30 FPS setting controls output frame rate; it does not guarantee real-time rendering or smooth motion if the animation is poorly keyed.
- A GPU is optional. Blender can render on CPU, but complex Cycles scenes may be slow.
- The script creates a fixed environment layout. For a custom location, build or import a Blender scene and extend the scene-building functions.
