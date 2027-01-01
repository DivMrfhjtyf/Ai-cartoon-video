# Task: turn the user's script into a 3D animation video

Start here when a user asks for a video from this repository. Do the stages in order.
Do not start a stage until the check of the one before it passes. Show the user the
result of each check. Paths below are inside `skills/cartoon-world/` unless they start
at the repository root.

Also follow `PLANNER.md`. Where the two differ, this file wins.

## Defaults
| setting | value |
|---|---|
| fps | 15 (use 20 or 30 if the user asks) |
| resolution | 200 (356x200); 300 (534x300) if asked |
| quality | medium |

## Stage 0: set up
Run `bash tools/setup.sh` from the repository root. It prints the Blender command to use.

## Stage 1: read and research
- Read the user's script twice. Ask for it if there is none.
- Research the story, place, period, clothing, weapons, vehicles and animals on the web.
  Use reliable sources, and note where tellings or art traditions differ.
- Write `projects/<name>/research.md`: facts with source links, and your own design
  choices marked as choices.
- Treat sacred and historical people with respect.

Check: every character, prop and animal in the scene plan is backed by the script or the research.

## Stage 2: scene analysis
Write `projects/<name>/scene_plan.md`:
- each shot: duration, what happens, mood, time of day, weather;
- each character, animal, vehicle and weapon, with count and size in metres;
- a top-down map with x, y positions and facing direction;
- what the camera must show.

Check: the user agrees with the plan.

## Stage 3: build or obtain every object
Go one object at a time: humans, horses, chariot, weapons, flags, then crowds.
- See what the renderer already has (`SCENE_JSON.md`) and what is in `asset_library/`.
- For a realistic model, prefer a licensed `.glb` or `.fbx` (sources below). Record
  creator, licence and source in `asset_library/catalog/assets.json`.
- If there is none, build it in Blender Python as a new module in `scripts/cine/`, with
  a test. Build from several shaped parts, not one block.
- Rig and animate anything that moves. Copy one soldier or horse to make crowds.

Check: render each object alone from front and side. Right proportions, no floating or
crossing parts, joints move correctly.

## Stage 4: open world
Ground, mountains, sky, clouds, birds, dust, wind (flags, cloth, dust moving the same
way), distant armies. Only what fits the script.

Check: one wide still. The horizon, scale and light direction look right.

## Stage 5: masks and materials
Use the `mask` key (`scripts/cine/mask.py`) and `styles/characters.json`.
- People: skin tone, hair, eyebrows, eyes, beard, clothing, ornaments.
- Horses and other animals: coat colour, patches, mane, tail, hooves.
- Vehicles and weapons: wood grain, metal, paint, dirt.
The built-in patterns are simple. Realistic skin or coat needs image textures (UV maps)
on the model; say so if you do not have them.

Check: close-up still of each main character and animal.

## Stage 6: assemble
Place everything at the map positions. Feet, hooves and wheels touch the ground. Wheels
turn with travel, reins stay in the driver's hands, riders move with their chariot.

Check: top view and one still per shot. Nothing crosses through anything else.

## Stage 7: cameras
For each shot choose angle, height, lens and movement (drone, orbit, push in, close-up)
for a reason. Keep faces clear and do not flip left and right between shots.

Check: stills at the start, middle and end of each shot.

## Stage 8: render
1. `--preview` render and show the user.
2. Time one final-quality frame, multiply by the frame count and tell the user.
3. Render after the user agrees. Use `"resolution": 200` and `"fps": 15`.

Check: confirm the file's size, frame rate and length with `ffprobe`.

## Final report
What was made, what came from where (with licences), and what is still not realistic
or missing. Never call something realistic, finished or tested if it is not.

## What the renderer does not have yet
Horses, chariots, weapons, birds, mountains with peaks, cloth or hair simulation, facial
expressions, lip sync and realistic human bodies. These need Stage 3 work or imported models.

## Tools and model sources
Check each licence before using or committing anything. Do not commit large model files.

| need | tool or source |
|---|---|
| realistic humans | [MPFB2](https://github.com/makehumancommunity/mpfb2), a MakeHuman add-on for Blender |
| horse skeleton | Rigify, included with Blender (`bpy.ops.object.armature_horse_metarig_add`). Skeleton only, no horse body |
| low-poly animals | [Quaternius animals](https://quaternius.itch.io/lowpoly-animated-animals) |
| human motion | [Mixamo](https://www.mixamo.com) (needs the user's account) |
| HDRI skies and textures | [Poly Haven](https://polyhaven.com) |
| painting masks by hand | [Ucupaint](https://github.com/ucupumar/ucupaint) |

If a site cannot be reached, ask the user to download the file and attach it.

## Example: Krishna and Arjuna at Kurukshetra
Research first. Points to verify: Krishna drives Arjuna's chariot and does not fight;
Arjuna's bow is Gandiva; the chariot has white horses and a Hanuman banner; the two
armies face each other with open ground between them.
