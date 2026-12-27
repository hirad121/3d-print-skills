# Slicer settings
Names follow Bambu Studio; OrcaSlicer is close. Menus change between versions: ask for a screenshot if a name is missing.

## Temperature
Order of trust: a proven profile for this spool, the spool label, the filament preset, a general guide.
- PLA on textured PEI: 55-65 C bed (Bambu Lab filament guide). If a label says less, start at its top value and raise a little only if edges lift.
- New filament, brand or nozzle: run flow dynamics, then flow rate calibration.

## Brim and support
- Tall, narrow or sharp-cornered parts: outer brim, 5-10 mm. Decide from base size **and** height, once.
- Turn the part before adding support. Support marks the surface it touches.

## Seam
Every closed layer starts and ends somewhere, so ordinary walls always have a seam. White marks in the preview are seam markers, not defects.
| Option | Use for |
|---|---|
| Aligned | parts with a corner that hides it |
| Back | parts with a side nobody sees |
| Random | no line, but small dots all over |
| Scarf seam | softer line on smooth curves |
| Spiral vase | no seam: one continuous wall |

## Spiral vase
For hollow shapes with one wall. Before you choose it:
- It prints **one** wall and no top. Flanges, rims and thick areas become that one line.
- Set outer wall line width near the model's wall, commonly up to twice the nozzle size.
- Measure the model's floor and set enough bottom layers to match.
- Turn on Smooth Spiral for sloped walls, or a line may still show.
- Turn timelapse off.

## Before sending
Filament name and slot, plate type, bed leveling on, timelapse off unless wanted.
