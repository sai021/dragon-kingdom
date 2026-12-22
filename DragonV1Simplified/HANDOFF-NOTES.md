# DragonV1Simplified — design handoff

The routed two-layer KiCad board is in `kicad/DragonV1Simplified.kicad_pcb`.
Do not rerun `tools/build_dragon_v1_simplified.py` or `tools/route_board.py`
against manual PCB edits: both rebuild the board. `tools/export_manufacturing.py`
regenerates the BOM, placement CSV, Gerber ZIP and previews from the current PCB.

## Checks

On 7 November 2026, KiCad 10.0.7 reported 0 ERC violations and 0 PCB DRC
violations, 0 unconnected items, and 0 schematic parity issues. Silkscreen
clearance and clipping checks were enabled at 0.15 mm for this check. This is
CAD evidence, not physical fit, electrical load, or assembly validation.

The BOM exporter validates references and the fitted resistor/capacitor values
and packages against the PCB before writing. Review supplier part identities,
connector mating, assembly orientation and enclosure fit before ordering.

## Manufacturing

- `manufacturing/DragonV1Simplified-PCBWay-Gerbers.zip`
- `manufacturing/DragonV1Simplified-BOM-PCBWay.csv`
- `manufacturing/DragonV1Simplified-CPL-PCBWay.csv`

Both front and back silkscreen layers are included in the Gerber ZIP. Inspect
Gerber, solder mask, and silkscreen overlays in the fabricator viewer.

## Switch revision — 8 November 2026

SW1 and SW2 now use XKB TS-2630-B (JLCPCB C1121888) with the manufacturer's four-terminal 3.50 × 2.60 mm land pattern. The top pair is ESP_EN or BOOT_N; the bottom pair is GND. The switch height is 0.65 mm; enclosure/button reach has not been physically verified. Re-upload the regenerated Gerbers, BOM and CPL together; earlier JLCPCB matching exports refer to the old board. Do not run the original full board generator/router over this manual routed-board revision.

