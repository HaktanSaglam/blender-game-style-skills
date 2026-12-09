---
name: game-style-lowpoly
description: Make or render game assets in the Low poly (flat shaded) style with Blender - what sells the look, how to model for it, the tested render recipe, engine notes and pitfalls. Use when the user asks for low poly, lowpoly, flat shaded, faceted, polygon art.
---

# Low poly (flat shaded)

Few polygons, every face one flat colour, so the facets themselves are the style (flat-shaded indie games, polygon-art illustrations).

## Render it

```bash
K=<this skill folder>/../game-style-kit/scripts   # the kit is installed next to this skill
blender -b --factory-startup -noaudio --python $K/styles.py -- model.glb out lowpoly 640
```
Gallery image: `docs/gallery/bear/lowpoly.png` in the repo.

Uses the shared `game-style-kit` skill (install both). For a comparison sheet add
`STYLES_BG=ffc83d` so only the style changes between images.

## What sells the look

- Visible facets with a clean, deliberate silhouette.
- One colour per face; no texture noise.
- Soft light so every facet gets its own value.

## Modelling for this style

- Model low on purpose (a few hundred faces per part): place the facets, do not just decimate a sculpt for production assets.
- Flat shading; colour by material or a tiny palette texture.

## The recipe (`s_lowpoly()` in styles.py)

- Decimate each part to ~700 faces, flat shading, Principled roughness 0.9, the part's colour or texture.
- A high-poly mesh with flat shading still looks smooth: the decimate is what makes the facets show.

## Light and background

Sun (3.5) + camera fill, the shared flat backdrop; Cycles.

## In a game engine

- Flat shading: split vertices per face (or `flat` interpolation of normals) and a palette texture atlas, one tiny UV island per colour.
- Very cheap: ideal for mobile and large crowds.

## Pitfalls we hit

- Without enough decimation the result is indistinguishable from the original model.
- Paper and low poly both use facets: keep low poly free of outlines and paper texture.
