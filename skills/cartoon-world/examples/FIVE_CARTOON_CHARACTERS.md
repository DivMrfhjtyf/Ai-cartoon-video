# Five Procedural 3D Cartoon Characters

This folder contains a Blender Python generator for five original stylized cartoon characters:

1. **Milo** — boy with spiky hair and cap.
2. **Mira** — girl with ponytail and bow.
3. **Arjun** — explorer with side-parted hair and scarf.
4. **Tara** — artist with curly hair and glasses.
5. **Chef Ravi** — chef with apron.

The generator creates rounded stylized bodies, faces, eyes, brows, hair silhouettes, clothing, shoes, accessories, a studio display, lighting and a camera. It also adds a subtle 24-frame root idle/bob animation.

## Requirements

- Blender 4.x.
- Blender's bundled glTF 2.0 exporter.

## Run

From the repository root:

\`\`\`bash
blender -b -P skills/cartoon-world/scripts/create_five_characters.py -- --out-dir ./character_output
\`\`\`

To also render a still preview:

\`\`\`bash
blender -b -P skills/cartoon-world/scripts/create_five_characters.py -- --out-dir ./character_output --render-preview
\`\`\`

## Output

- \`five_cartoon_characters.blend\` — combined editable Blender scene.
- \`milo_boy.glb\`
- \`mira_girl.glb\`
- \`arjun_explorer.glb\`
- \`tara_artist.glb\`
- \`chef_ravi.glb\`
- \`five_character_preview.png\` — only when \`--render-preview\` is used.

## Important limitations

These are procedural stylized characters built from rounded mesh components. They are not production-quality sculpted humans and do not include a skeletal armature, facial-rig controls, cloth/hair simulation or a true walk-cycle rig. The root has a small idle/bob animation. For complex acting and walking, replace or enhance the generated models with properly rigged assets. Render/export must be run in a real Blender installation; committing this script does not itself produce rendered binaries.
