# Scene JSON: let the script choose the scene

```bash
blender -b -P scripts/cinematic.py -- examples/cinematic.json -o cinematic.mp4
```

Add `--plan` to see what was chosen, `--still 2 --preview -o still.png` to check one frame,
and `--still 2 --blend shot.blend` to open that shot (animated) in Blender and edit it.

## Minimum file
```json
{"script": "A boy walks in the forest at night. He sees a light."}
```
Each sentence becomes a shot. Words in it pick place, time, weather, camera and action
(English keywords only, see `scripts/cine/director.py`). Place, time and weather carry
over to the next shot until the text changes them. Anything written in the JSON wins.

## Keys
| key | values |
|---|---|
| concept / script / shots | one idea, sentences, or a list of `{text, duration, ...overrides}` |
| environment | ocean, river, temple, city, village, forest, field |
| time | dawn, day, golden, sunset, night |
| weather | clear, rain, snow, fog |
| camera | closeup, tracking, follow, reveal, crane, pull_out, push_in, flyover, orbit |
| particles | leaves, petals, dust, mist, rain, snow, fireflies, embers, none |
| quality | preview, fast, medium, high |
| render_fps | render fewer frames and fill in the rest, e.g. 10 with fps 30 |
| size, fps, seed, shot_duration | `[1280,720]`, 30, 1, seconds |
| resolution | exact video height, e.g. 200 or 300 (replaces `size` and quality scaling) |
| exposure | brighter (+) or darker (-) |
| title, hdri, audio | text, `.hdr/.exr` file, sound file (paths relative to the JSON) |
| features | true/false: volumetrics, bloom, motion_blur, dof, grade, captions |
| characters | `{name, action, from:[x,y], to:[x,y], color, skin, file}`; action: idle, walk, run, wave, talk, jump |
| objects | `{type: sphere/box/cone/pillar, at:[x,y], size, color, metallic, roughness, emit, drop}` or `{file, at, size}` |

Without an `action`, every character does what the sentence says. Give each one an
`action` inside a shot to make them differ.

## Character style
Looks live in `styles/characters.json`. A character named `boy`, `girl`, `man`, `woman`,
`old_man`, `king`, `warrior` or `farmer` gets that look; or set `"style": "king"`.
Any key below on the character overrides the look.

| key | values |
|---|---|
| skin | fair, wheat, tan, brown, deep, or [r,g,b] |
| body | average, slim, heavy, muscular, child, tall |
| face | oval, round, square, long |
| hair | short, long, bun, ponytail, curly, bald |
| hair_color | black, brown, grey, white, red, blonde, or [r,g,b] |
| eyebrows | normal, thick, thin, arched, none |
| eyes / eye_color | normal, big, small, narrow / brown, black, blue, green |
| mouth | smile, closed, teeth |
| beard | none, mustache, goatee, full |
| costume | casual, kurta, saree, dhoti, armor, royal |
| color / color2 | main and second clothing colour, [r,g,b] |
| accessories | list of glasses, turban, crown |

To add a new look, add an entry under `looks`. Imported `.fbx`/`.glb` characters keep
their own appearance.

## Detail masks
Add `mask` (one, or a list) to a character or object, including imported models.

| key | values |
|---|---|
| type | stripes, spots, patches, dirt, flakes, racing_stripe |
| area | all, skin, top, hair, bottom (built-in characters only) |
| color, amount, scale | [r,g,b], 0 to 1, pattern size |

Patterns are placed by the model's bounding box, so check the direction on imported models.
`--mask` renders a matte instead of the picture: black background, one flat colour per
character or object, for cutting them out in a video editor. See `examples/masking_demo.json`.

Related free tools for hand work (not built into this renderer):
[Ucupaint](https://github.com/ucupumar/ucupaint) paints mask layers inside Blender,
Blender's Cryptomatte pass makes mattes, and [SAM 3](https://github.com/facebookresearch/sam3)
finds people, animals or cars in existing video (needs a graphics card; check its licence).

## Making renders shorter
Use `"quality": "fast"` with `"render_fps": 10`. Check fast movement, which can smear when
frames are filled in. On a 2-core CPU a forest frame still took about 33 seconds at `fast`.

## Feature map
| you asked for | how it is done |
|---|---|
| Rigged character | 11-bone armature per built-in character |
| Motion capture | plays (looped) the clip inside your `.fbx`/`.glb` file, e.g. from Mixamo. No retargeting onto the built-in rig |
| Custom model / object | `objects` and `characters[].file` |
| Custom hull, wave physics, foam | ocean: lofted boat, travelling waves, boat rides the waves, foam on crests and wake |
| Physics | `drop` on an object: gravity with bounces (not a rigid-body simulation) |
| Flow map | river |
| Fractal trees, alpha masking | recursive branches, leaf cards cut by a mask |
| Displacement, procedural textures, normal, roughness, PBR | ground displacement and noise-driven materials (bump normals) |
| SSS, ambient occlusion, soft shadows, reflections | skin and leaves, material AO, wide sun angle, Cycles ray tracing (mirror water, not an EEVEE planar probe) |
| HDRI lighting | `hdri` file, otherwise a generated sky gradient |
| Volumetric fog and light | `volumetrics` (off in preview) |
| Emissive, bloom, ACES, colour grading | windows, fireflies, embers; compositor curve on Blender 4.5 (built-in ACES view and no bloom/grade on 5.x) |
| Motion blur, depth of field, drone shots | medium/high quality, camera presets |
| Graphics card | used automatically if Blender finds one |

## Render time
Cycles is slow without a graphics card: on a 2-core CPU a `medium` frame took about
1.3 to 2.3 minutes. Check stills and a `--preview` render first.
