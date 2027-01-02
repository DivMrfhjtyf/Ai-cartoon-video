# Lord Krishna — production character build specification

## Reference and identity lock
Use the user-provided Krishna reference image as the primary design reference. Preserve the existing blue-skinned Krishna identity, face proportions, long dark hair, gold mukut, forehead mark and established cartoon-realistic visual language. Do not replace the character with a generic deity or redesign the face.

The reference is a front-facing close-up: blue face, large dark expressive eyes, strong curved eyebrows, soft pink lips, long dark hair, a gold crown with a central red ornament, and a peacock feather. The surrounding soldiers are not part of the character model.

## Required appearance
- **Face/skin:** balanced stylised anatomy; smooth blue skin with subtle roughness, gentle bump and subsurface scattering; shaped cheeks, chin and jaw; natural nose and nostrils; clean symmetrical pink lips.
- **Eyes:** large peaceful eyes with distinct sclera, iris, pupil, eyelids, curved brows, highlights and controllable gaze/blink.
- **Tilak:** symmetrical pale Vaishnava U-shaped marking with a separate red centre stroke, placed centrally above the brows.
- **Hair:** long, dark, layered curls with volume and a natural hairline; avoid a flat cap silhouette.
- **Mukut/jewellery:** shaped gold crown with a detailed lower band, engraved/studded accents, polished metallic PBR material, traditional kundala earrings and small hanging details.
- **Peacock feather:** clearly readable feather silhouette with curved quill and layered green, turquoise and deep-blue eye markings.
- **Animation:** keep the existing neck parent, face controls, gaze, blink, brow movement and mouth/talk deformation usable. All new geometry must be parented to the same animated head/neck hierarchy.

## Implementation contract
1. Inspect the existing Krishna implementation in skills/cartoon-world/scripts/cine/kuru/people.py before changing it.
2. Extend the current procedural model; do not replace the figure, rig, or scene pipeline.
3. Keep face, eyes, brows, nose, lips, tilak, hair, crown, feather and jewellery as named components.
4. Use Blender Python bpy and mathutils through the existing shared helpers in cine.kuru.common.
5. Use reusable functions, stable object names, smooth geometry and clean parent relationships.
6. Keep the existing animation API compatible with Figure.pose(), Figure.face.set() and keyframing.
7. Preserve material quality: blue skin with subtle SSS, natural skin roughness, polished gold, dark hair and layered feather colours.
8. Do not claim a local .blend asset exists until it has actually been generated and saved.

## Preview and quality gates
Render a dedicated Krishna model preview from the front, both three-quarter angles and side profile. Also render close-ups of eyes/tilak and the full crown/feather. Inspect symmetry, eye alignment, facial intersections, floating accessories, feather readability, clipping and material response. Test a blink, gaze change, brow raise, smile and talking mouth after geometry changes.

## Acceptance criteria
- Krishna remains recognisably the same character as the supplied reference.
- Face details are clean, symmetrical and visibly more refined than the existing placeholder-like geometry.
- Tilak reads as a pale U with a red centre, not a single vertical line.
- Peacock feather has a distinct layered eye pattern and visible quill.
- Crown and earrings have additional ornament detail.
- New parts follow head/neck animation and do not break existing scene rendering.
- A Blender preview and any generated .blend file are only marked complete after a real Blender render/save succeeds.
