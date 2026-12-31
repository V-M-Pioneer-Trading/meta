# Ship and part art

Chosen in December 2026 (boards X and Y of the design artifact). See "Ship and part art" in `../../command-interface-redesign.md`.

| File | What it is |
| --- | --- |
| `ship-art.json` | The data to build from: one pixel grid per frame (16), the livery rule with its three hull ramps and eight accents, 28 part glyphs (7 x 7), the colour per kind of part, and which glyph a game symbol gets |
| `ships-preview.png` | What it looks like: the 16 frames (bottom rows) and the four ways the big picture was drawn (A top left, B top right) |
| `frames2.svg`, `names.svg`, `icons.svg` | The frames, six liveries of one frame, and the part glyphs as sheets |
| `v_a.svg`, `v_b.svg` | The big picture as chosen: A, top view with the parts on the hull (the map, zoomed in); B, blueprint with a part in every slot (the Parts tool) |
| `ships.py`, `ships2.py` | The generator the art came from, for reference: it writes SVG files into a `ships/` folder next to it. The app does not run it |

| `goods-art.json`, `goods-preview.png`, `goods.py` | One 12 x 12 sprite per trade good that is not a ship part (72), each with its own palette; the preview; the generator, for reference |

The grids are meant to be carried into the app's own sprite code (`src/map/sprites/`), not loaded at run time.
