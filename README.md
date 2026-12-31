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
Install Blender 4.5 LTS (or a compatible newer version) and FFmpeg. Blender supplies the Python modules used by the cinematic renderer. Without the Blender app, Python 3.11 users can `pip install "bpy==4.5.*"` and run the script with `python` instead of `blender -b -P`.

    cd skills/cartoon-world
    blender -b -P scripts/cinematic.py -- examples/cinematic_short.json --still 2 --preview -o still.png
    blender -b -P scripts/cinematic.py -- examples/cinematic_short.json -o cinematic_short.mp4

The vertical example renders at 720x1280 and 30 FPS. The renderer supports procedural PBR materials, optional Base Color/Roughness/Metallic/Normal maps, subsurface skin, golden-hour sun or HDRI, soft shadows, Cycles reflections, volumetric haze, particles, motion blur, bloom, colour grading, ACES-style tone mapping and eased drone camera moves (orbit, reveal, flyover, follow, push_in, pull_out, crane, tracking). It imports GLB/GLTF and FBX models.

### Drone shorts

    blender -b -P scripts/cinematic.py -- examples/drone_short.json -o drone_short.mp4

Three cut shots (dive, waypoint flight, spiral) with jointed characters that walk, wave, talk, blink, greet and cheer. Add `--scale 25 --samples 16` for a fast draft, and `--frames-dir frames` so a stopped render can resume.

See [CINEMATIC_TOOLCHAIN.md](skills/cartoon-world/CINEMATIC_TOOLCHAIN.md) for recommended tools, asset libraries, PBR map setup, and render-quality advice. A supported graphics card is used automatically; CPU rendering is also possible.
