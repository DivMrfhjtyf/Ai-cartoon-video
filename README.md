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

## Cinematic 3D (drone shots)
Install Blender 4.x, then:

    cd skills/cartoon-world
    blender -b -P scripts/cinematic.py -- examples/cinematic.json --still 3 --preview -o still.png
    blender -b -P scripts/cinematic.py -- examples/cinematic.json -o cinematic.mp4

Includes procedural PBR materials, bump mapping, subsurface skin, golden-hour sky or HDRI, soft shadows, reflections, volumetric haze, particles, motion blur, bloom, colour grading and ACES-style tone mapping at 30 fps. A supported graphics card is used automatically.
