---
name: game-style-toon
description: Make or render game assets in the Toon (cel shading) style with Blender - what sells the look, how to model for it, the tested render recipe, engine notes and pitfalls. Use when the user asks for toon, cel shading, cel-shaded, anime look, cartoon 3D, Wind Waker look, ink outline.
---

# Toon (cel shading)

Flat colour in two or three hard light bands with a dark ink outline: the cartoon read of Wind Waker, Genshin-style cel shading or a Saturday-morning cartoon.

## Render it

```bash
K=<this skill folder>/../game-style-kit/scripts   # the kit is installed next to this skill
blender -b --factory-startup -noaudio --python $K/styles.py -- model.glb out toon 640
```
Gallery image: `docs/gallery/bear/toon.png` in the repo.

Uses the shared `game-style-kit` skill (install both). For a comparison sheet add
`STYLES_BG=ffc83d` so only the style changes between images.

## What sells the look

- Hard band edges, no gradients: light, mid, a cool shadow band.
- One continuous ink line on the silhouette and on real creases, not on every polygon edge.
- Colours stay exactly as painted; light only picks the band.

## Modelling for this style

- Big readable shapes; detail lives in the silhouette and in painted colour, not in sculpted micro-detail (a toon shader flattens it).
- Smooth normals on curved parts, hard edges only where you want a crease line.
- Separate colour zones as separate materials or a painted texture; avoid noisy textures (they fight the bands).

## The recipe (`s_toon()` in styles.py)

- Material: Diffuse BSDF -> Shader to RGB -> Color Ramp (Constant): 0.0 cool shadow (0.42, 0.42, 0.5), 0.3 mid (0.78), 0.75 white -> multiplied with the base colour or texture -> Emission. EEVEE only (Shader to RGB does not exist in Cycles).
- Sun light with shadows off: the bands come from N.L alone.
- Freestyle line 2.2 px on silhouette, border, crease and external contour.
- View transform Standard, so emission colours are not tone-mapped.

## Light and background

One sun from the upper left; the world colour is the backdrop colour (it tints the ambient a little, which keeps the shadow band from going grey).

## In a game engine

- Unity URP: Shader Graph with `step(dot(N, L))` bands or a ramp texture sampled by N.L; outline by an inverted-hull pass or a screen-space edge detect.
- Godot 4: a `light()` function that quantizes `dot(NORMAL, LIGHT)`; outline with a second material pass (`cull_front`, grown along the normal).

## Pitfalls we hit

- **Stair-step shadow edge:** flat-shaded faces or shadow-map self-shadowing make the band edge jagged on curved forms. Fix: smooth normals and `use_shadow = False` on the sun.
- Freestyle on dense meshes draws every hard edge; weld split vertices first (the kit does).
