---
name: game-style-mono-accent
description: Make or render game assets in the Mono accent (greys + one colour) style with Blender - what sells the look, how to model for it, the tested render recipe, engine notes and pitfalls. Use when the user asks for mono accent, grayscale with one colour, single accent colour, Lorelei style, noir with colour, selective colour.
---

# Mono accent (greys + one colour)

Everything in greys except one hero colour (Lorelei and the Laser Eyes, Sin City style selective colour): the eye goes straight to the accent.

## Render it

```bash
K=<this skill folder>/../game-style-kit/scripts   # the kit is installed next to this skill
blender -b --factory-startup -noaudio --python $K/styles.py -- model.glb out mono_accent 640
```
Gallery image: `docs/gallery/bear/mono_accent.png` in the repo.

Uses the shared `game-style-kit` skill (install both). For a comparison sheet add
`STYLES_BG=ffc83d` so only the style changes between images.

## What sells the look

- One hue in the whole frame, carried by every part painted that colour.
- Clean toon greys with ink lines; textures survive as grey patterns.

## Modelling for this style

- Decide the accent when designing: it should mark the thing that matters (the hero, the key, the exit).
- Paint all parts that share the accent in exactly the same colour; the script keeps every part within 0.05 of that colour.

## The recipe (`s_mono_accent()` in styles.py)

- Toon render; non-accent parts and their textures become `0.25 + 0.75 * luminance`.
- Accent: `STYLES_ACCENT=<part name>`, else the most saturated part that is not the biggest one (saturation squared x size).

## Light and background

Toon bands, shadows off, the shared flat backdrop.

## In a game engine

- Per-material flag or a stencil mask: grey everything in post except masked pixels.
- Or author two palettes and swap: greys for the world, one saturated colour for the hero.

## Pitfalls we hit

- Picking the accent automatically by "saturation x size" chose a thin gold frame hidden under a lid in a scene; let the scene name its hero (`STYLES_ACCENT`).
- Without the "exclude the biggest part" rule the body of a model always wins over its small accent (a ribbon).
