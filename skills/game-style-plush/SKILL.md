---
name: game-style-plush
description: Make or render game assets in the Plush (cotton, fuzzy fabric) style with Blender - what sells the look, how to model for it, the tested render recipe, engine notes and pitfalls. Use when the user asks for plush, cotton, fuzzy, furry, soft toy, stuffed animal, felt fuzz, fluffy.
---

# Plush (cotton, fuzzy fabric)

A soft stuffed toy: short fibres all over the fabric, a fuzzy silhouette and a soft sheen (Yoshi's Crafted World plush, stuffed-animal mascots).

## Render it

```bash
K=<this skill folder>/../game-style-kit/scripts   # the kit is installed next to this skill
blender -b --factory-startup -noaudio --python $K/styles.py -- model.glb out plush 640
```
Gallery image: `docs/gallery/bear/plush.png` in the repo.

Uses the shared `game-style-kit` skill (install both). For a comparison sheet add
`STYLES_BG=ffc83d` so only the style changes between images.

## What sells the look

- The silhouette is fuzzy, not a hard edge.
- Light scatters in the fibres: a soft rim, no sharp highlight.
- Shiny parts (eyes, nose, ribbon) stay smooth next to the fuzz.

## Modelling for this style

- Rounded, seam-friendly forms (like a sewn toy); details as separate parts so the fuzz stays on the fabric only.
- Fabric parts share one colour so the script can find them (biggest part plus every part of that colour).

## The recipe (`s_plush()` in styles.py)

- Cycles hair particles on the fabric parts: 6000 guides + 30 interpolated children each, length `size*0.016`, strand radius `size*0.0007` tapering to 0.2, small child roughness for messy fibres, light clumping.
- Material: Principled roughness 0.9, sheen 0.4 tinted with the colour.
- Other parts: Principled roughness 0.4.

## Light and background

Sun with a wide angle (15) plus the camera fill; Cycles 96 samples. About 1 minute at 520 px.

## In a game engine

- Real-time fur: shell texturing (8-32 offset shells with an alpha noise mask) or a fin pass; on mobile, a fuzzy rim term + a fibre normal map.
- Bake a fuzzy silhouette into a soft alpha-tested card mesh for distant views.

## Pitfalls we hit

- With "advanced hair" on, the emit velocity (in metres) sets the length and `hair_length` is ignored: we got metre-long strands. Leave advanced off.
- Hair lengths are in object space: apply object transforms first (glTF rigs often carry a cm scale).
