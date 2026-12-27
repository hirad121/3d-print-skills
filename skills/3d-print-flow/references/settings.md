# Slicer settings
Names follow Bambu Studio; OrcaSlicer is close. Menus change between versions: ask for a screenshot if a name is missing.

## Temperature
Order of trust: a proven profile for this spool, the spool label, the filament preset, a general guide.
- PLA on textured PEI: 55-65 C bed (Bambu Lab filament guide). If a label says less, start at its top value and raise a little only if edges lift.
- New filament, brand or nozzle: run flow dynamics, then flow rate calibration.

## Brim and support
- Tall, narrow or sharp-cornered parts: outer brim, 5-10 mm. Decide from base size **and** height, once.
- Turn the part before adding support. Support marks the surface it touches.

## Walls and infill
![A cut through three parts: 3 walls with 100% infill, 3 walls with 30%, 2 walls with 15%](../assets/walls-infill.svg)

- **Walls** are the solid lines around the outside of every layer, each about 0.42 mm wide with a 0.4 mm nozzle. 3 walls make a skin about 1.3 mm thick.
- **Infill** is how full the inside is: 100% is solid, 30% is a grid that is mostly air, 15% is a wider grid.
- Start with 2-3 walls and 15-30% infill. For more strength add walls before infill.
- Clips and hooks often break where layers are pulled apart. They must slide on without force; more infill does not fix a bad fit. If the part is small and harmless, print one and test it; for a bigger one the experimental `print-strength-check` skill can compare options, if installed.
- When a beginner asks what these mean, show the picture or describe it: a cardboard box, where walls are the cardboard and infill is what is packed inside.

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
