# Case file
Coordinates are mm **in print position**: x and y centred on the part, z = 0 on the bed. A box is `[x1, y1, z1, x2, y2, z2]` and picks every point of the part inside it.

Example: a 10 x 10 x 30 mm post, fixed at the bottom, pulled up with 300 N (about 30 kg).
```json
{
  "model": "post.stl",
  "material": "esun-pla-plus",
  "line_width": 0.42,
  "layer_height": 0.2,
  "variants": [
    {"walls": 3, "infill": 100, "caps": 4},
    {"walls": 3, "infill": 30, "caps": 4}
  ],
  "hold": [{"box": [-5, -5, 0, 5, 5, 0], "axes": "xyz"}],
  "load": [{"box": [-5, -5, 30, 5, 5, 30], "force": [0, 0, 300]}]
}
```
- `model`: STL or 3MF with one object, path relative to the case file.
- `variants`: `walls`, `infill` in %, `caps` = top and bottom layers, and `grams` if known: the total the slicer shows for that option, support included. Leave it out if nobody sliced it; never estimate it. Fewer variants run faster.
- `hold`: points that cannot move along `axes`. Hold enough that the part cannot slide or turn.
- `load`: `force` in N (10 N is about 1 kg), or `move` in mm with `null` for a free direction, such as `[null, null, 0.5]` for a clip arm spread by 0.5 mm.
- The result says at how many times this load the careful limit is reached: `0.7 x` means 70% of it.

## Materials
In [strength-materials.json](../scripts/strength-materials.json). So far only eSUN PLA+. To add one you need the maker's data sheet with **tensile strength in Z** (across layers) and a modulus. Use half the data sheet value as the careful limit until you have about 5 real break tests. No Z value: do not guess; ask for another source or test a print.
