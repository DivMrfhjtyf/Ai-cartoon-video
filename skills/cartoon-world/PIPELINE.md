# 3D Animation Pipeline

Read this whole file before making any 3D animation from a script or story. It works with any genre, length or setting. Take every character, place and object from the user's script, never from the examples in this repository.

## 0. Before starting

**Inputs.** If there is no script or story, ask for it. Otherwise use these defaults and state them:

| Setting | Default |
|---|---|
| Resolution | 2560x1440 (16:9), or 1440x2560 for Shorts/Reels |
| Frame rate | 60 fps |
| Style | Taken from the script; if unclear, stylised toon |
| Audio and captions | Use the user's audio; captions in the script's language |

**Environment check.** Check for Blender (4.5 LTS or compatible), FFmpeg, GPU, disk space and internet access. If something is missing, say what cannot be done here and give the user the commands to run on their own computer. Never claim a render, download or feature that did not happen.

## 1. Analyse the script
List characters, animals, vehicles, props, locations, time, weather, mood, actions and dialogue. Then write `project/shots.json`, one entry per shot:

`id, scene, seconds, location, time_of_day, sky, characters, props, action, emotion, dialogue, camera, effects, transition`

Keep shots 2-8 s. Show the user this plan and wait for approval.

## 2. Find models (people, animals, cars, trees, birds, homes)
Search in this order: local `asset_library`, then the sources below, then build procedurally.

| Need | Source | Licence notes |
|---|---|---|
| Humans | MPFB (MakeHuman) Blender extension | Add-on GPL; base MakeHuman assets CC0 |
| Animals, vehicles, buildings, nature | Quaternius, Kenney | CC0, mostly low-poly |
| Realistic props, textures, HDRIs | Poly Haven, ambientCG | CC0 |
| Anything else | BlenderKit, Sketchfab | Varies per asset; check each one |

Record every asset's source, author and licence in `CREDITS.md` and the asset catalogue. Reject unclear, non-commercial or ripped assets. Do not commit model files to Git.

## 3. Build the world
Design one map per location and reuse it across shots.
- Mountains and terrain: A.N.T.Landscape extension, Geometry Nodes, or `scripts/create_open_world.py` as a starting point.
- Trees: Geometry Nodes or Sapling Tree Gen (test it first; users report problems on Blender 5.x).
- Water: Ocean modifier for waves and foam; flow maps for rivers.
- Vegetation and rocks: instancing, to save memory.

## 4. Design characters
Give each character a fixed sheet: body, skin (subsurface or toon), face shape, eyes and colour, eyebrows, nose, lips, teeth, ears, hair, fingers, outfit and colours. Use MPFB for these parts and material masks for colour changes. Save each character once and link it into every shot so it never changes by accident.

## 5. Design the look
Match sky, lighting and colour to each scene's time and mood.
- Materials: PBR, procedural textures, normal, roughness, displacement, alpha masking.
- Light: HDRI, golden-hour sun, soft and contact shadows, ambient occlusion, emissive.
- Atmosphere: volumetric fog and light, particles.
- Reflections: Cycles ray tracing (planar probes are for EEVEE).
- Post: bloom, motion blur, colour grading, ACES-style or AgX tone mapping.

Use an effect only when the shot needs it.

## 6. Camera
Use Blender cameras with paths, constraints and keyframes. Pick each shot by purpose:

| Purpose | Shot |
|---|---|
| Introduce a place | Drone reveal, flyover, crane |
| Follow action | Tracking or follow |
| Dialogue | Medium and over-the-shoulder |
| Emotion | Close-up, slow push-in |
| Ending | Pull-out |

Ease all moves, avoid clipping through objects and do not use drone shots for every scene.

## 7. Motion and reactions
- Body: Rigify or MPFB rigs with motion-capture clips (Mixamo, downloaded by the user; Quaternius animation library).
- Face: MPFB face units (ARKit shape keys) for blinks, brows and emotions; visemes with a lip sync add-on.
- Physics: cloth, hair, rigid body and collisions; bake before rendering.
- Add anticipation, follow-through, eye direction and reactions from the listeners.

## 8. Render
1. Render one still per shot and inspect it: framing, clipping, floating feet, lighting, character consistency.
2. Render a low-resolution animatic and show it to the user.
3. After approval, time one final-quality frame and report the estimated total.
4. Render PNG frames per shot (resumable), then encode with FFmpeg to H.264 and add audio and captions.

Start at 64-128 Cycles samples with denoising. If the time is too long, offer EEVEE, fewer samples or a lower resolution. Let the user choose; never downgrade silently.

## Extending the code
Existing renderer: `scripts/cinematic.py`. Example:

`blender -b -P scripts/cinematic.py -- examples/cinematic.json -o cinematic.mp4`

Read the script first. If it does not support something in `shots.json`, add a small module and test it with a still. Do not assume a feature exists because this file lists it.

## Final report
State what was made, what was left out and why, render settings, and asset credits.
