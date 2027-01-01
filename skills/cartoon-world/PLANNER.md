# Video planner: follow this before generating any video

## Order
1. Read the prompt file `examples/ANIMATION_VIDEO_PROMPTS.md` (repository root), or the
   user's own prompt/script if they gave one. The user's text comes first.
2. Read this file, then `SCENE_JSON.md` (same folder as this file) for the allowed keys.
3. Write the scene JSON, check it, then render.

## Turn the prompt into scene JSON
- Make one shot per story beat, with `text`, `duration`, `camera` and character `action`.
- Set `environment`, `time` and `weather` yourself. Do not rely on keyword guessing.
- Give each character a look from `styles/characters.json` that matches the story, and
  override single keys (hair, beard, costume and so on) as needed.
- Keep the same characters, looks and `seed` in every shot.
- Save it as `examples/<short_name>.json`.
- If the prompt needs something the renderer cannot do, tell the user before rendering.
  Examples: underwater, indoor rooms, animals, sword fights, facial expressions, speech.
  Use an imported `.glb`/`.fbx` model if the user has one, or offer the closest option.

## Check, then render (run in this skill folder)
```bash
blender -b -P scripts/cinematic.py -- examples/NAME.json --plan
blender -b -P scripts/cinematic.py -- examples/NAME.json --still 2 --preview -o still.png
blender -b -P scripts/cinematic.py -- examples/NAME.json --preview -o preview.mp4
```
Look at the still and fix framing, darkness or missing characters. Show the user the
preview. Render the final only after they agree, because it can take many hours without
a graphics card:
```bash
blender -b -P scripts/cinematic.py -- examples/NAME.json -o NAME.mp4
```

## Report
Say which file was made, its real resolution and frame rate, and what from the prompt
was left out. Do not call a video 4K or 40 FPS unless the file is.
