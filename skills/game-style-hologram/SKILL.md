---
name: game-style-hologram
description: Make or render game assets in the Hologram (glowing wireframe) style with Blender - what sells the look, how to model for it, the tested render recipe, engine notes and pitfalls. Use when the user asks for hologram, wireframe, sci-fi hologram, Tron look, glowing edges, scan, blueprint 3D.
---

# Hologram (glowing wireframe)

A sci-fi projection: glowing cyan edges over a faint see-through body on a dark background (sci-fi UIs, Tron, scanning effects).

## Render it

```bash
K=<this skill folder>/../game-style-kit/scripts   # the kit is installed next to this skill
blender -b --factory-startup -noaudio --python $K/styles.py -- model.glb out hologram 640
```
Gallery image: `docs/gallery/bear/hologram.png` in the repo.

Uses the shared `game-style-kit` skill (install both). For a comparison sheet add
`STYLES_BG=ffc83d` so only the style changes between images.

## What sells the look

- Bright edges only on real edges, no triangle diagonals.
- A faint fill that glows at grazing angles (fresnel) and is transparent face-on.
- Dark backdrop so the glow carries.

## Modelling for this style

- Clean quad topology reads best: every edge is drawn.
- Merge coplanar faces; dense sculpts turn into a white blob.

## The recipe (`s_hologram()` in styles.py)

- Coplanar triangles dissolved back into faces (limited dissolve 2 deg) so only real edges glow.
- Fill: Transparent BSDF mixed with a blue emission by Layer Weight facing (0.35).
- Edges: a duplicate of each part with a Wireframe modifier (thickness `size*0.0018`, replace original) in emission (0.15, 0.85, 1.0) at strength 6; dark navy backdrop (fixed colour). No bloom: the compositor API moved in Blender 5, and the wires read without it.

## Light and background

No lights needed: everything is emission. View transform None.

## In a game engine

- Wireframe from a barycentric-coordinate shader (edge = min(bary) < width) with additive blending; fresnel fill; bloom post-process for the glow; scanline scroll for life.

## Pitfalls we hit

- Without dissolving coplanar faces, the triangle diagonals light up and it reads as a debug view.
- A light backdrop kills the glow: the shared backdrop does not apply here.
