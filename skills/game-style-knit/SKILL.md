---
name: game-style-knit
description: Make or render game assets in the Knit (wool, yarn) style with Blender - what sells the look, how to model for it, the tested render recipe, engine notes and pitfalls. Use when the user asks for knit, knitted, wool, yarn, crochet, Woolly World look, knitted toy.
---

# Knit (wool, yarn)

A hand-knitted toy: rows of V-shaped stitches with dark gaps between the yarn, soft wool sheen (Kirby's Epic Yarn, Yoshi's Woolly World, Unravel).

## Render it

```bash
K=<this skill folder>/../game-style-kit/scripts   # the kit is installed next to this skill
blender -b --factory-startup -noaudio --python $K/styles.py -- model.glb out knit 640
```
Gallery image: `docs/gallery/bear/knit.png` in the repo.

Uses the shared `game-style-kit` skill (install both). For a comparison sheet add
`STYLES_BG=ffc83d` so only the style changes between images.

## What sells the look

- Clear V stitches in rows; the pattern is the material.
- Dark gaps between stitches (the yarn has depth).
- Soft fuzzy sheen, no hard highlight.

## Modelling for this style

- Simple, rounded, sewable forms; the stitch pattern needs fairly even surfaces.
- Stitch rows should run around the form: in a game asset, lay out UVs so V's point down the body.

## The recipe (`s_knit()` in styles.py)

- `_knit_height()` draws a V-stitch height map in numpy (two tilted oval legs per stitch, tileable, with a yarn-twist ripple), saved as a 256 px PNG.
- Box projection on world position, tile = `size * 0.05` (4 stitches), blend 0.35; colour multiplied by 0.3..1 from the height (dark gaps), bump strength 1, distance `size*0.004`; sheen 0.5.
- Only the fabric parts (biggest part + same colour) get the knit.

## Light and background

Sun at angle 10 plus the camera fill; Cycles.

## In a game engine

- Ship the stitch height as a tiling normal map + AO; tint by vertex colour or material colour so one map serves every colour.
- Proper UVs instead of box projection so stitches follow the form.

## Pitfalls we hit

- Box projection seams show where the projection axis flips (on 45-degree slopes); blend 0.35 hides most of it.
- Too small a stitch turns into noise at a distance; 4 stitches per `size*0.05` read on a 0.4 m toy.
