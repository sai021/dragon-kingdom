# Compact A0-12 development checkpoint

Current manufacturing revision is **A0-12-ECO1**, 7 November 2026. Its 60 × 50 mm
layout uses >=0.45 mm routing-via lands and two ordinary external U4 PGND vias.
Native DRC 0/unconnected 0; component/pad placements and USB/CC routes are
unchanged. Prefer OSP and avoid paid depaneling for the pilot. See
ECONOMY-MANUFACTURING-REVIEW.md for checks and remaining factory/pilot work.

The current target is **60 mm wide across the USB edge by 50 mm high**,
45 W total USB input, and initially about 7 A on the LED rail. USB is
off-centre. The previous 85 mm/15 A architecture is superseded.

## Implemented circuit and placement

- TPS56838 integrated 8 A converter, 500 kHz FCCM, with a 3.3 uH Coilank
  APS0770M3R3F / C49261228 inductor (L2R1, 7 November) and approximately 4.7874 V nominal setpoint. Six 10 uF/50 V raw
  output MLCCs replace the large polymer bank and external compensation.
- TPS259470 input protection, TVS1800 and a 4 A fuse; controller operation
  at default USB 5 V remains separate from LED permission.
- TPS259480 output protection. Its overvoltage cutoff is about 5.25 V nominal.
  Its fault response is not a guaranteed maximum LED voltage, and its automatic
  recovery must not be described as a hardware latch.
- TMUX1511 isolates current/voltage ADC signals when unpowered. A supervisor
  holds reset and switch enables low during startup and ordinary brownouts.
  Filter capacitors are on the source side of the isolation switch.
- One JST VH power connector with a factory-made split harness to the matrix;
  smaller JST GH connectors for microphone, NFC and touch. Factory UART uses
  unfitted probe pads. Compact C&K reset/boot switches replace the low-stock
  original selection.
- The ESP32-S3 N16R8, USB data, ambient sensor, NTC and module functions remain.
  ADC1 pins and the revised SPI pins are independently checked. Existing
  firmware must not be flashed unchanged onto this target.

## Evidence and limits

`checks/pre-route-results.json` is the authority for the most recent executed
checks. It runs the compact pin assertions, physical-pad comparison, exact
outline limit, native ERC/DRC and current analytical screens. Historical
A0-11 loop/latch reports do not qualify this design.

The first compact population contained 127 design objects, including probe
pads and the unfitted UART fixture. Its first checks recorded 370 connected
pin/net intentions and 415 physical pads. Placement is being refined; current
counts belong in the generated reports rather than being inferred here.

The board is **fully routed and promoted to `kicad/Dragon-V2.kicad_pcb`, but not released for ordering**.
Native KiCad ERC and DRC now report **0 ERC violations, 0 DRC violations (0 errors, 0 warnings), and 0 unconnected items** (`cad_connectivity_gate_passed: true` in `checks/pre-route-results.json`).
Component fit, full connectivity and clean DRC do not establish physical thermal performance, converter stability or manufacturing process acceptance. Side mounting locations are provisional; no enclosure fit is claimed.

## Before a pilot order

Finish routing and review power/ground paths, thermal vias, RF clearance and
USB geometry. Obtain final clean CAD checks and check the manufacturing
outputs against the native board. Confirm PCBWay's USB locator-slot process,
PowerWCSP assembly/stencil handling, exact procurement and custom harnesses.
No stock has been reserved and no order has been placed.

The pilot must establish stability with the actual matrix's capacitance,
brightness-step overshoot and OVP nuisance margin, LED-terminal fault peaks,
USB startup/downshift and input current, and temperature at sustained/morning
loads. These are tests of the assembled pilot, not prerequisites falsely
claimed to have been completed before building one. Production release for
100 boards follows successful pilot qualification.

## Reproduction

Run the local footprint generators, then `tools/merge_compact_sourcing.py`,
`tools/build_design.py --replace-generated` and `tools/pre_route_check.py`
using the bundled KiCad Python. Preserve manual routing before regeneration:
`--route-critical` recreates the locked converter/USB/power work. A routing gate
failure is expected until required connections and release reviews are closed.

**Resumed 4 November 2026.** The 60 × 50 mm design now has locked main power,
converter and USB routing. Before the first real routing exchange, native DRC
recorded zero geometry violations and 152 missing connections. Input/output
protection RCs are grouped functionally, the PD controller is near USB, the
SW path has a dedicated broad polygon, and U9 has two compact 2×3 via banks.
An independent filled-copper check confirmed the power islands and common
In1 ground return. Routing remains incomplete; none of these checks establishes
physical qualification. No order has been placed.

`tools/routing_exchange.py` exports a snapshot to an ignored job directory
and imports router results into a separate candidate. It asserts preservation
of locked geometry, footprint placement and zone definitions, and prohibits
signal/power tracks on In1. See MANUFACTURING-NOTES-A0-12.md for the explicit
filled/capped PGND via requirement and other pilot process decisions.

**Latest state: paused at the user's request.** The main CAD remains a clean
60 x 50 mm critical-routing base (ERC0,geometryDRC0,133missing connections).
Signal repairs and supply repairs are saved as isolated candidates. Combining
them exposed routing conflicts which remain unresolved; no candidate has been
promoted and no manufacturing release is claimed. Detailed integration paths,
checks and remaining work are saved in PAUSED-CHECKPOINT-A0-12.md.

**Paused again, 5 November 2026.** All agents are stopped. The combined routing
candidate reached zero native geometry violations and one remaining connection,
but a reviewed improvement to the 3.3 V converter layout is still being integrated.
The common CAD has not been replaced by an unfinished candidate. All work and
exact replay/check paths are saved in PAUSED-CHECKPOINT-A0-12.md. Not ready to order.

**Completed CAD routing & logic-buck integration, 7 November 2026.** The 15-part
3.3 V logic-buck (`U2` AP63203) relayout (`tools/propose_logic_island.py` and
`tools/cleanup_logic_integration.py`) has been integrated onto the combined
board, all remaining power and signal connections have been routed, and all
ground islands have been stitched with ordinary vias outside solder paste.
The verified candidate (`.tools/routing/final-integration/final-stitched.kicad_pcb`)
has been promoted to `kicad/Dragon-V2.kicad_pcb` (`2,935` tracks/vias) and
protected with `checks/routed-candidate-promoted.json`. Native KiCad checks in
`checks/pre-route-results.json` report **0 ERC violations, 0 PCB DRC violations
(0 errors, 0 warnings), and 0 unconnected pads** (`cad_connectivity_gate_passed: true`).
Generator sources (`tools/compact_layout.py` and `tools/compact_power_routing.py`)
and previews (`preview/a0-12/` and `preview/board-placement.png`) are updated.
Pilot manufacturing process holds (filled/capped `U4` PGND vias, `U9` PowerWCSP
75 µm stencil, `J1` USB slot process, `U2` AP63203 stock allocation) and physical
pilot qualification tests remain open before ordering.
