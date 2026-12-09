---
name: game-style-sketch
description: Make or render game assets in the Sketch (pencil outline) style with Blender - what sells the look, how to model for it, the tested render recipe, engine notes and pitfalls. Use when the user asks for sketch, pencil, hand-drawn, storybook, drawn outline, line drawing over colour.
---

# Sketch (pencil outline)

A loose pencil drawing over flat colour: overshooting, wobbly lines that go around the form a few times, like a storyboard or concept sketch.

## Render it

```bash
K=<this skill folder>/../game-style-kit/scripts   # the kit is installed next to this skill
blender -b --factory-startup -noaudio --python $K/styles.py -- model.glb out sketch 640
```
Gallery image: `docs/gallery/bear/sketch.png` in the repo.

Uses the shared `game-style-kit` skill (install both). For a comparison sheet add
`STYLES_BG=ffc83d` so only the style changes between images.

## What sells the look

- Lines overshoot their corners and are drawn in several passes.
- Uneven pressure: line thickness changes along the stroke.
- Flat, unshaded colour under the lines; light is only a hint.

## Modelling for this style

- Silhouette and big creases carry the drawing; keep edge loops clean (every hard edge becomes a pencil line).
- Flat colours or simple painted textures.

## The recipe (`s_sketch()` in styles.py)

- EEVEE, Principled at roughness 1, flat shading, the part's colour or texture.
- Freestyle 2.0 px, dark ink (0.08, 0.06, 0.08), chaining SKETCHY with 3 rounds, Perlin noise 1D wobble (frequency 8, amplitude 2.5), backbone stretcher 6 (the overshoot), noise thickness (pressure), alpha 0.85.
- View: Standard.

## Light and background

Soft sun (1.6) and a bright world; the drawing should not have strong cast shadows.

## In a game engine

- Real-time equivalents: a screen-space edge detect (depth + normal) with a noise-offset UV per frame band ("boiling" lines), or an inverted hull with a jittered vertex offset.
- Update the jitter at 8-12 fps for the hand-drawn feel.

## Pitfalls we hit

- With saturated colours a light grey line disappears: use a near-black ink and 2 px.
- A pale wash of the colour reads as watercolour, but it breaks a shared-colour comparison sheet; we dropped it.
