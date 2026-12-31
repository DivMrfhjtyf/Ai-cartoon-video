---
name: cartoon-world
description: Create 2D or 3D open-world cartoon animation videos (MP4) from a story idea or script. Use for requests to make a cartoon, animated story or animation video.
---
# Cartoon World video maker

Folder with this file = `SKILL_DIR`.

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
For detailed or realistic requests use `blender -b -P SKILL_DIR/scripts/cinematic.py -- scene.json -o out.mp4`. Needs Blender 4.x and ffmpeg. Always check a still first: add `--still 3 --preview -o still.png`. Full renders are slow without a GPU, so tell the person before starting.

Keys: duration, fps, size, seed, drone (orbit, reveal, flyover, follow), lens, samples, fog, particles, trees, exposure, motion_blur, hdri (.hdr/.exr file), audio, view, characters [{from:[x,y], to:[x,y], color:[0-1 rgb]}], models [{file: .glb, from, to, scale}], tonemap. Paths are relative to the scene file. Example: `examples/cinematic.json`. The set is fixed: temples, pond, flags, road, trees.

Default fps is 30. A supported graphics card is used automatically. `tonemap`: "aces" (default, a fitted ACES curve) or "agx".
