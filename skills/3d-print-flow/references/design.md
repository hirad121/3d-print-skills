# Design checks
Starting values for a 0.4 mm nozzle. Printers and filaments differ: print a small gauge for any fit that matters.

| Check | Start with | Why |
|---|---|---|
| Wall | whole number of line widths, at least 2 lines (about 0.8 mm); more for strength | A width between two sizes is filled with weak gap infill or left open |
| Overhang | up to about 45 deg from vertical without support | Steeper layers have too little below them |
| Bridge | under about 10 mm | Longer ones sag |
| Clearance per side | about 0.15 mm tight, 0.3 mm loose, 0.5 mm for moving parts | Holes print small, outer sizes print large |
| Bottom edge | 0.3-0.5 mm chamfer where it must fit | The first layer spreads |
| Load | pull along the layers, not across them | Layers split apart first |

Overhang, bridge and clearance values are common published FDM guidance, not measurements of your printer.

## Walls on slopes
A slicer cuts flat layers, so on a slope the wall in a layer is wider than its real thickness: `thickness / cos(angle from vertical)`. A 0.8 mm wall at 45 deg is about 1.13 mm in the layer. Check line widths against that number.

## Splitting a large model
1. Compute each piece's outline on the bed. Half of a circle of diameter D is D long. Turned 45 deg it still needs a square of about 0.854 x D.
2. Leave room for a brim, then check that each piece stands, its overhangs and the support it needs.
3. Tell the person where joints will show. Light from inside makes them very visible. Hide them on a rib or an edge, or stay in one piece.
4. Add a lip or pins to align, and test one joint small.

## Heat
PLA softens near 55-60 C: not for a hot car, dishwasher or hot bulb. For lamps use LED only, keep air openings clear, and feel the shade after an hour. PETG stands more heat.

## Scaling
Scaling changes walls, holes and clearances too. Recheck them, or scale only the outer shape.
