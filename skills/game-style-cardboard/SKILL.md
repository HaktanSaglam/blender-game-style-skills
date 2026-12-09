---
name: game-style-cardboard
description: Make or render game assets in the Cardboard + marker style with Blender - what sells the look, how to model for it, the tested render recipe, engine notes and pitfalls. Use when the user asks for cardboard, kraft paper, marker, crayon, homemade craft, Lil Gator Game look, cardboard cutout.
---

# Cardboard + marker

Things cut from kraft cardboard and coloured in with marker, with a wobbly marker outline (Lil Gator Game's cardboard props).

## Render it

```bash
K=<this skill folder>/../game-style-kit/scripts   # the kit is installed next to this skill
blender -b --factory-startup -noaudio --python $K/styles.py -- model.glb out cardboard 640
```
Gallery image: `docs/gallery/bear/cardboard.png` in the repo.

Uses the shared `game-style-kit` skill (install both). For a comparison sheet add
`STYLES_BG=ffc83d` so only the style changes between images.

## What sells the look

- Brown kraft texture shows through the colour.
- Marker strokes inside the fill, uneven and streaky.
- A wobbly dark outline, drawn by hand.

## Modelling for this style

- Flat, cut-out-friendly shapes; boxes and slabs read best.
- Colour zones as separate parts; the marker fill is tinted per part.

## The recipe (`s_cardboard()` in styles.py)

- Two tiling textures made with Gemini (ship in the kit's `tex/`): `cardboard.jpg` (plain kraft) and `marker_fill.jpg` (greyscale marker strokes).
- Box projection; the marker strokes are multiplied with each part's colour (one greyscale image serves every colour) and overlaid on the kraft; small bump from the cardboard.
- Freestyle 2.6 px, near-black, sketchy chaining (wobbly marker line).

## Light and background

Warm sun (3.2, angle 12), the shared flat backdrop and a small exposure lift.

## In a game engine

- One kraft albedo + one greyscale stroke mask; colour = lerp(kraft, kraft * tint, mask) in the shader.
- Outline as an inverted hull with a noisy width.

## Pitfalls we hit

- AI textures never tile on their own: run `make_seamless.py` and check a 2x2 repeat before use.
- This style is the one that needs an image AI (purple "Gemini" label in our galleries).
