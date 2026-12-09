---
name: game-style-paper
description: Make or render game assets in the Papercraft style with Blender - what sells the look, how to model for it, the tested render recipe, engine notes and pitfalls. Use when the user asks for papercraft, paper craft, folded paper, origami, Paper Mario look, Tearaway look, cut paper.
---

# Papercraft

A model folded from coloured paper: flat facets with pale fold creases, slightly off-register parts and a matte fibre surface (Tearaway, Paper Mario: The Origami King).

## Render it

```bash
K=<this skill folder>/../game-style-kit/scripts   # the kit is installed next to this skill
blender -b --factory-startup -noaudio --python $K/styles.py -- model.glb out paper 640
```
Gallery image: `docs/gallery/bear/paper.png` in the repo.

Uses the shared `game-style-kit` skill (install both). For a comparison sheet add
`STYLES_BG=ffc83d` so only the style changes between images.

## What sells the look

- Big flat facets, as if folded.
- Pale crease lines along the folds.
- Matte paper with a fine fibre bump; parts slightly misaligned, hand-assembled.

## Modelling for this style

- Low facet count per part (a few hundred folds); every fold should be a straight edge.
- Build parts as separate pieces that overlap like glued paper.

## The recipe (`s_paper()` in styles.py)

- Decimate (collapse) each part to ~260 faces, flat shading, a random +-1.2 deg rotation per part.
- Principled roughness 0.95, subsurface 0.04 (thin paper glows), fibre noise bump (scale `900/size`).
- Freestyle 1.3 px in pale pink-white (1.0, 0.93, 0.96) for the fold creases.

## Light and background

Soft studio key + camera fill, a slight exposure lift; the paper should look bright.

## In a game engine

- Author the low facet mesh directly; crease lines as a texture or a geometry outline pass in a light colour.
- A paper normal map + very high roughness; translucency on thin parts if the engine supports it.

## Pitfalls we hit

- Without the crease lines, papercraft and low poly look the same; the pale folds are what separates them.
- Decimate below ~150 faces breaks faces on round parts (ears turn into spikes).
