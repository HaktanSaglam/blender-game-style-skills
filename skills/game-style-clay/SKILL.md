---
name: game-style-clay
description: Make or render game assets in the Clay (plasticine, claymation) style with Blender - what sells the look, how to model for it, the tested render recipe, engine notes and pitfalls. Use when the user asks for clay, claymation, plasticine, stop motion clay, Aardman look, play-doh.
---

# Clay (plasticine, claymation)

Hand-pressed plasticine: lumpy silhouettes, soft thumb dents, faint fingerprint rings and a waxy highlight (The Neverhood, Harold Halibut, Aardman).

## Render it

```bash
K=<this skill folder>/../game-style-kit/scripts   # the kit is installed next to this skill
blender -b --factory-startup -noaudio --python $K/styles.py -- model.glb out clay 640
```
Gallery image: `docs/gallery/bear/clay.png` in the repo.

Uses the shared `game-style-kit` skill (install both). For a comparison sheet add
`STYLES_BG=ffc83d` so only the style changes between images.

## What sells the look

- The silhouette itself is uneven (pressed by hand), not just the surface shading.
- Soft round dents with fingerprint rings near their centres.
- A soft, waxy specular highlight; slight subsurface glow at thin parts.

## Modelling for this style

- Chunky, rounded forms; no thin sharp parts (clay cannot hold them).
- Eyes and small details as separate pressed-on blobs.
- Keep thin parts (ribbons, straps) out of the remesh: they shred.

## The recipe (`s_clay()` in styles.py)

- Only the biggest untextured part is remeshed (voxel size `min(size*0.0035, max(thin/4, size*0.0012))`), smoothed, then displaced by large Clouds noise (scale `size*0.06`, strength `size*0.008`) for the lumpy silhouette.
- Material: Principled roughness 0.55, subsurface 0.12, specular 0.6; bump from Voronoi Smooth F1 dents (scale 2.5) plus Wave Rings centred on each Voronoi cell (fingerprints), masked to the cell middle; bump strength 0.6.
- Small parts and textured parts keep their mesh and get the bump only.

## Light and background

Studio key (area light) from the front left plus the camera fill; the shadow catcher floor keeps a soft contact shadow.

## In a game engine

- Bake the lumpy remesh into the asset (it is geometry, not a shader effect).
- Dents and fingerprints: a tiling normal map; the waxy look: roughness ~0.5 with a subsurface or wrap-lighting term.

## Pitfalls we hit

- Remesh on thin open parts (ribbon) shreds them; remesh sank small eyes into the body. Remesh only the main body.
- Dents too small and too deep read as pockmarks, not thumbs: use Smooth F1 and a large scale.
- Remesh deletes UVs, so textured parts are skipped.
