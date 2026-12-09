---
name: game-style-halftone
description: Make or render game assets in the Halftone (comic print) style with Blender - what sells the look, how to model for it, the tested render recipe, engine notes and pitfalls. Use when the user asks for halftone, comic book, Ben-Day dots, pop art, comic print, Spider-Verse look, screentone.
---

# Halftone (comic print)

A printed comic page: bold ink outlines, flat colours, and Ben-Day dots that grow in the shadows (Spider-Verse, pop-art covers, comic-book games).

## Render it

```bash
K=<this skill folder>/../game-style-kit/scripts   # the kit is installed next to this skill
blender -b --factory-startup -noaudio --python $K/styles.py -- model.glb out halftone 640
```
Gallery image: `docs/gallery/bear/halftone.png` in the repo.

Uses the shared `game-style-kit` skill (install both). For a comparison sheet add
`STYLES_BG=ffc83d` so only the style changes between images.

## What sells the look

- Dots on a 45-degree screen, bigger where the form turns away from light.
- Thick ink (3+ px) around shapes, flat fills inside.
- Paper-like flat background colour.

## Modelling for this style

- Same as toon: big shapes, clean silhouettes, colour zones instead of sculpted detail.
- Large flat areas are good: they are where the dot pattern shows.

## The recipe (`s_halftone()` in styles.py)

- Toon render first (see `game-style-toon`), with a 3.2 px ink line.
- Post in numpy: a 45-degree dot grid (`cell = SIZE/80`), dot radius = `clamp((0.62 - luminance) * 1.5, 0, 0.8)`, dot pixels darkened to 45 %.
- Textures stay visible under the dots (rug patterns read as printed).

## Light and background

One sun, shadows off; the shadow band is what the dots fill.

## In a game engine

- Screen-space dots in the fragment shader: rotate `SCREEN_UV * resolution / cell` by 45 deg, compare the distance to the cell centre with a radius from the lit value.
- Keep the dot size in screen pixels, not world units, or it swims when the camera moves.

## Pitfalls we hit

- Dot cells under 6 px turn into noise at small sizes; scale the cell with the output resolution.
- A light backdrop gets no dots by design (luminance above the threshold).
