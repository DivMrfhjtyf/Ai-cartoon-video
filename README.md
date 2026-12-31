# Ai-cartoon-video

Make 2D and 3D open-world cartoon videos with Python, from Claude or the command line.

## Install in Claude Code
    /plugin marketplace add DivMrfhjtyf/Ai-cartoon-video
    /plugin install cartoon-world@ai-cartoon-video

Then ask: "Make a 3D cartoon video about a boy and his dog in a village."

## Install in the Claude app
Download this repository, zip the `skills/cartoon-world` folder and upload the zip as a skill (code execution must be on).

## Run without Claude
    pip install -r skills/cartoon-world/requirements.txt
    python skills/cartoon-world/scripts/cartoon.py skills/cartoon-world/examples/village.json -o village.mp4
    python skills/cartoon-world/scripts/cartoon.py skills/cartoon-world/examples/village.json --mode 3d -o village3d.mp4

Needs Python 3.9+ and ffmpeg.

## Objects
- People: boy, girl (walk, wave, jump, talk, blink)
- Animals and vehicle: dog, bird, car
- World: tree, pine, house, rock, bush, flower, lamp, bench, hills, clouds (2D), sun/moon, road
- Time of day: day, sunset, night

## Limits
The 3D style is simple low-poly (no GPU needed). There is no automatic voice; pass your own with `--audio`.

## Cinematic 3D (drone shots and realistic materials)
Install Blender 4.5 LTS (or a compatible newer version) and FFmpeg. Blender supplies the Python modules used by the cinematic renderer; do not try to pip-install `bpy`.

    cd skills/cartoon-world
    blender -b -P scripts/cinematic.py -- examples/cinematic_short.json --still 2 --preview -o still.png
    blender -b -P scripts/cinematic.py -- examples/cinematic_short.json -o cinematic_short.mp4

The vertical example renders at 720x1280 and 30 FPS. The renderer supports procedural PBR materials, optional Base Color/Roughness/Metallic/Normal maps, subsurface skin, golden-hour sun or HDRI, soft shadows, Cycles reflections, volumetric haze, particles, motion blur, bloom, colour grading, ACES-style tone mapping and eased drone camera moves (orbit, reveal, flyover, follow, push_in, pull_out, crane, tracking). It imports GLB/GLTF and FBX models.

See [CINEMATIC_TOOLCHAIN.md](skills/cartoon-world/CINEMATIC_TOOLCHAIN.md) for recommended tools, asset libraries, PBR map setup, and render-quality advice. A supported graphics card is used automatically; CPU rendering is also possible.

## Ancient Indian jungle temple scene (4K / 40 FPS)

A ready-to-render Blender scene preset is included:

`skills/cartoon-world/examples/ancient_jungle_temple.json`

It uses the existing cinematic renderer and adds a dedicated **temple_reveal_orbit** drone move: wide aerial approach, descending push-in, then a smooth orbit around the temple. The scene preset is configured for 3840×2160 at 40 FPS, golden-hour lighting, volumetric haze, Cycles reflections, procedural PBR-style materials, animated particles and motion blur. Waterfall curtains and splash pools flank the temple.

From `skills/cartoon-world`, render a quick preview first:

```bash
blender -b -P scripts/cinematic.py -- examples/ancient_jungle_temple.json --still 5 --preview -o temple_preview.png
```

Render the full 10-second MP4:

```bash
blender -b -P scripts/cinematic.py -- examples/ancient_jungle_temple.json -o ancient_jungle_temple.mp4
```

The full 4K / 40 FPS Cycles render can be demanding. Check the preview and reduce `size` or `samples` in the JSON if your hardware runs out of memory. Blender and FFmpeg are required; this repository update creates the scene setup but does not run Blender or render the video on GitHub.
