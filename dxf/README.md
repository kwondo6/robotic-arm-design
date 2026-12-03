# DXF flat patterns

One DXF per plate or sheet-metal part, named by part number. Units mm, origin as described in [docs/part-dimensions.md](../docs/part-dimensions.md).

Layers:

- `CUT`: outline and holes, for the laser cutter
- `BEND`: bend lines (centre of the bend zone) on the bent parts ARM-003A/B and ARM-005A/B
- `NOTES`: part number, material and bend notes. Turn this layer off before sending the file to be cut.

Bends: 90°, inner radius 3 mm, K-factor 0.44 (bend allowance 6.786 mm).
