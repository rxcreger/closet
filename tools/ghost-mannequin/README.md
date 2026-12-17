# Ghost mannequin photos

Turns item photos (a model wearing the piece) into ghost mannequin cutouts with
Nano Banana (Google Gemini image editing), in the same transparent style as the
other cutouts on the site.

1. `python3 tools/ghost-mannequin/ghost.py list` shows the photo items not yet cut out.
2. `python3 tools/ghost-mannequin/ghost.py edit w12 w40` asks Gemini for each one and
   writes `out/<id>.compare.jpg` (before and after) and `out/<id>.webp`. Nothing on the site changes.
3. `python3 tools/ghost-mannequin/ghost.py apply w12` swaps the approved cutout into
   `img/`, sets the item to `p:0` (contained, never cropped), bumps its `v` and the
   cache version in `sw.js`. Ship it with a PR.

The key: set `GEMINI_API_KEY`, or save a network secret for
`generativelanguage.googleapis.com` with header `x-goog-api-key` in the cloud environment.
The model is the newest Nano Banana the API accepts (see `MODELS`); pick one with `--model`.

Gemini returns the garment on a flat background (white, or chroma green or magenta
for light pieces) and the script removes it locally by flood fill from the edges,
so the inside of the neckline stays.
