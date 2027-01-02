---
name: cartoon-world
description: Create 2D or 3D open-world cartoon animation videos (MP4) from a story idea or script. Use for requests to make a cartoon, animated story or animation video.
---
# Cartoon World video maker

Folder with this file = `SKILL_DIR`.

**Before making any video:** read the user's prompt (or the repository's `examples/ANIMATION_VIDEO_PROMPTS.md`), then `SKILL_DIR/PLANNER.md`, and follow it.

1. Ask for the story only if none was given. Defaults: 2d, 1280x720, 20-30 s. Vertical shorts use size [720, 1280].
2. Split the story into scenes of 5-10 s. Write one JSON file per scene (format below, see `examples/village.json`).
3. Setup once: `pip install -r SKILL_DIR/requirements.txt`; ffmpeg must be installed.
4. Preview: `python SKILL_DIR/scripts/cartoon.py scene1.json --still 3 -o preview.png`. Look at it and fix overlaps or off-screen actors.
5. Render: `python SKILL_DIR/scripts/cartoon.py scene1.json -o scene1.mp4` (add `--mode 3d`, `--audio voice.mp3`).
6. Join scenes: list them in `list.txt` as `file 'scene1.mp4'`, then `ffmpeg -f concat -safe 0 -i list.txt -c copy final.mp4`.

## Scene format
| key | value |
|---|---|
| mode | "2d" or "3d" |
| duration, fps, size | seconds, frames per second, [width, height] |
| time | day, sunset, night |
| seed | changes the world layout; keep it the same across scenes for one place |
| camera | [start_x, end_x] pan through the world (world spans -30 to 45) |
| world | counts of tree, pine, house, rock, flower, bush, lamp, bench |
| actors | kind: boy, girl, dog, car, bird; from, to (x position); action: idle, walk, wave, jump, talk; color: [r,g,b] |
| captions | [{start, end, text}] |

Visible x is about camera-4 to camera+4 (less for vertical video).

## New objects
Add a drawing function in `scripts/render2d.py`, add the same name in `build()` or `actor3d()` in `scripts/render3d.py`, and list it in `scripts/common.py`.

## Mythology style (2D only)
Read `STYLE.md`. Actors: warrior, krishna, chariot, sprite (transparent PNG: image, height as a fraction of the frame). World: temple, tent. Top level `arrows`: number of flying arrows; `temples`: x positions of background temples. `ride: true` puts a hero in the chariot (keep x within 1 of it). Example: `examples/mythology.json`.

## Cinematic 3D with drone shots (Blender)
For detailed scenes use `blender -b -P SKILL_DIR/scripts/cinematic.py -- scene.json -o out.mp4`. Needs Blender 4.5 LTS or a compatible newer release and FFmpeg. Blender provides `bpy` and `mathutils`; do not pip-install `bpy`. Always check a still first: add `--still 2 --preview -o still.png`. Full renders may be slow, especially with Cycles, volumetrics and high samples.

Keys: duration, fps (default 30), size, seed, drone (orbit, reveal, flyover, follow, push_in, pull_out, crane, tracking), lens, samples, fog, particles, trees, exposure, gamma, motion_blur, motion_blur_shutter, ao_pass, normal_pass, hdri (.hdr/.exr file), audio, view, dof, characters [{from:[x,y], to:[x,y], color:[0-1 rgb]}], models [{file: .glb/.gltf/.fbx, from, to, scale}], pbr_materials [{name, object_prefix, base_color_map, roughness_map, metallic_map, normal_map, normal_strength}], tonemap. Paths are relative to the scene file. Examples: `examples/cinematic.json` and vertical 9:16 `examples/cinematic_short.json`.

The renderer includes procedural colour/roughness, bump detail, optional PBR texture maps, subsurface skin, golden-hour sun or HDRI lighting, Cycles reflections, volumetric haze, particles, motion blur, bloom/glare and colour grading. `tonemap`: "aces" (default, fitted ACES-style curve) or "agx". For realistic characters, import properly licensed rigged assets; built-in primitive figures are placeholders. See `CINEMATIC_TOOLCHAIN.md` for recommended tools and asset sources.

For a story or script, prefer a scene file with `script`, `concept` or `shots`; the renderer then chooses place, lighting, camera and effects. See `SCENE_JSON.md`.

## Local realistic 3D asset catalogue

Before building detailed Blender scenes, search the local asset catalogue:

```bash
python SKILL_DIR/scripts/asset_search.py search "scene keywords"
python SKILL_DIR/scripts/asset_search.py search --category human --tag rigged
python SKILL_DIR/scripts/asset_search.py validate
```

Catalogue metadata and Python helpers live in `asset_library/`. Keep downloaded
models, textures, HDRIs and motion files in `asset_library/assets/`; these files
are local-only and are not committed to Git. Reuse stable asset IDs and preserve
character model, rig and outfit choices across shots unless the story changes
them. Check each asset's recorded licence before use. The catalogue starts empty
until local assets and verified metadata are added. See
`asset_library/README.md` and `asset_library/LICENSES.md`.
## Lord Krishna procedural character

When creating or refining the Lord Krishna character, read `projects/krishna/character_spec.md` first and use the supplied reference image to preserve the existing identity. The rig-compatible procedural implementation lives in `scripts/cine/kuru/people.py`, with Krishna-specific tilak, crown, peacock-feather, nostril and hair finishing geometry in `scripts/cine/kuru/krishna_details.py`. Keep the existing `Figure.pose()` and `Figure.face.set()` animation interfaces intact.

The studio helper can build and render a three-view model sheet with `cine.kuru.studio.model_sheet("krishna", output_path)`. The asset catalogue record stays `planned` until a local `.blend` has actually been generated, checked and saved under `asset_library/assets/characters/`.
