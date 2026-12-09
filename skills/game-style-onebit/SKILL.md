---
name: game-style-onebit
description: Make or render game assets in the 1-bit (dithered two-ink) style with Blender - what sells the look, how to model for it, the tested render recipe, engine notes and pitfalls. Use when the user asks for 1-bit, one bit, dithered, Obra Dinn look, two colour, monochrome dither, Mac Paint style.
---

# 1-bit (dithered two-ink)

Two inks only, ink and paper, with an ordered dither for every grey: Return of the Obra Dinn, early Macintosh games.

## Render it

```bash
K=<this skill folder>/../game-style-kit/scripts   # the kit is installed next to this skill
blender -b --factory-startup -noaudio --python $K/styles.py -- model.glb out onebit 640
```
Gallery image: `docs/gallery/bear/onebit.png` in the repo.

Uses the shared `game-style-kit` skill (install both). For a comparison sheet add
`STYLES_BG=ffc83d` so only the style changes between images.

## What sells the look

- Exactly two colours on screen.
- An ordered (Bayer) dither pattern, stable and regular, not random noise.
- Outlines carry the shapes where dithers of similar grey meet.

## Modelling for this style

- Strong value contrast between neighbouring parts matters more than hue: two parts of the same grey become one blob.
- Painted textures survive as dither texture; keep them high-contrast.

## The recipe (`s_onebit()` in styles.py)

- Toon render with greys: each part (or its texture) becomes `0.2 + 0.65 * luminance`, line 1.6 px.
- Render at half resolution, threshold against an 8x8 Bayer matrix, map to ink (0.13, 0.12, 0.11) and paper (0.93, 0.9, 0.78), nearest-neighbour upscale x2.
- The backdrop is the paper colour (fixed: the shared `STYLES_BG` does not apply).

## Light and background

Toon bands give the dither its steps; shadows off.

## In a game engine

- Post-process pass: luminance -> compare with a screen-space Bayer texture -> two colours. Lock the dither to the screen (not world) so it does not crawl.
- Obra Dinn's trick for camera motion: stabilize the pattern by mapping it onto a sphere around the camera (see Lucas Pope's devlog).

## Pitfalls we hit

- Coloured parts must become greys before dithering; otherwise hue differences disappear.
- At full resolution the dither is too fine to read; half resolution plus a crisp upscale is the look.
