# Compact board packing review — A0-11

**Use 90 × 90 mm as the first compact layout target.** An 80 × 80 mm board
is a plausible later placement target, but needs an actual power-stage layout
to demonstrate routing room. The present 40 × 40 mm suggestion does not fit
the current single-side component population; 60 × 60 mm is also too tight
for the present architecture without substantial changes or two-side packing.
Both recommended candidates are strictly below the user's 100 × 100 mm limit.

This is a geometric assessment, not thermal, EMC, RF or manufacturing approval.
It changes no schematic, CAD, component choice or mounting-hole datum.

## Measured input and method

Measured `design-data.json` and the corresponding controlled local footprints
using KiCad 10 `pcbnew` on 2026-10-29. Snapshot SHA256:
`102B05DF95B5EFF5DBB7D64830AAE9B704A281A685B382D12F8C313F161EC9EB`.
There are 163 components, 162 fitted and one DNP UART header. The saved board
is the old 110 × 125 mm provisional rectangle and is unrouted.

`COMPACT-FOOTPRINT-METRICS-A0-11.json` records each measured courtyard bounding
width, height and area. Graphic stroke width is included, accounting for small
differences from nominal dimensions. Bounding rectangles are conservative
packing envelopes; they are not copper area or heat-spreading area.

The sum of all fitted bounding courtyard rectangles is **5,068 mm²**. That
number must not be used naively: the ESP footprint contains a stepped RF
clearance shape whose outer bounding rectangle is 48.05 × 41.25 mm. The
rectangle includes large empty corners and air beyond the board edge.
The other 161 fitted parts total **3,086 mm²**.

With the antenna portion beyond a straight board edge, the soldered module
portion needs approximately 19.5 × 20.2 = **394 mm²** on the base board.
That gives about **3,480 mm²** of component envelopes on one face, before
routing, holes, labels and deliberate power copper. This is a screening
estimate; a detailed placement must clip the actual courtyard and RF region
against the board outline instead of substituting a single rectangle.

| Functional group | Fitted count | Envelope sum, mm² |
|---|---:|---:|
| USB entry / input protection | 20 | 431 |
| PD controller | 11 | 94 |
| Controller excluding ESP | 15 | 264 |
| 15 A LED converter | 20 | 491 |
| LED control including two bulk caps | 28 | 428 |
| LED output, connectors, shunt and fuse | 20 | 674 |
| Peripheral interfaces | 23 | 529 |
| Output protection | 24 | 176 |

Changes being integrated after this snapshot, including the fast driver,
its bias regulator and MOSFET, need fresh metrics. Reserve approximately
150 mm² as an **allocation**, not a measured area, until those parts are
present. Two parallel discharge resistors also require a fresh final count.
The compensation reviewer subsequently verified the Nichicon PCR standard
Ø8 land: two 3.5 × 2.0 mm pads centered at ±3.25 mm, giving a 10 mm copper
span and proposed 10.5 × 9.0 mm courtyard. Replacing the two current bulk
lands reduces this envelope sum by about 26 mm². The Nichicon body height
is 11.9 ±0.3 mm, and the base is 8.3 ±0.2 mm square. Source:
[Nichicon primary reflow and land drawing, page 1](https://www.nichicon.com/getmedia/29c3243e-39af-4295-a6ca-5d3658b33846/smd-reflow-and-land-pattern.pdf).

## Dimensions that set the floorplan

| Item | Actual local footprint courtyard, mm | Consequence |
|---|---|---|
| ESP32-S3-WROOM-1 | Stepped RF envelope, 48 × 21 antenna lobe plus 19.5 × 20.2 lower body | Put antenna at an edge; do not allocate its entire bounding rectangle inside the PCB |
| L2, 25 A inductor | 15.25 × 13.65 | Biggest power-stage part; keep switch node and current loops local around it |
| Q3 / Q4 | Each 7.21 × 5.71 | Adjacent converter placement must leave gate-drive and Kelvin-sense routes |
| Input TPS26631 | 7.85 × 7.15 | Needs local bypass and power-path room beyond its package |
| Input CSD18540Q5B | 7.65 × 5.65 | Power copper allocation is additional to courtyard |
| R33 / R47 shunts | 8.85 × 4.55 / 7.95 × 4.23 | Allow separate sense connections; do not fold sense traces into the power path |
| C59, C38, C57, current lands | Each 11.75 × 9.15 | Three large capacitor placements; proposed C38/C57 Nichicon pair uses about 10.5 × 9.0 each |
| J3 / J4 power connectors | Each 17.65 × 12.05 | Place together near output path and an accessible edge |
| F2 output fuse | 13.15 × 3.98 | Keep between protected supply path and output distribution |
| J1 USB-C | 10.99 × 8.48 | Board-edge datum must remain tied to exact JAE drawing |
| J7 NFC / J6 microphone | 18.95 × 8.65 / 14.95 × 8.65 | Put on one edge with mating-plug access; modules remain off-board |
| J8 side touch | 12.10 × 9.07 | Right-angle mating access is additional to courtyard |
| J5 matrix data | 6.95 × 8.65 | Keep accessible near output harness while separating from switching node |

The fitted connector envelope spans sum to about **99 mm** when arranged
along edges (USB 10.99, two power connectors 35.3, NFC+microphone 33.9,
touch 12.1, data 6.95). Gaps, corner exclusions and mating housings add to
that figure. It is not an enclosure cutout dimension.

## Candidate sizes

For comparison only, assume 2 mm perimeter working margin, four provisional
7 × 7 mm hole/tool-clearance allocations (196 mm² total), and 150 mm² for
the pending driver circuit. These hole allocations are not final datums.
The resulting envelope budget is about **3,826 mm²** with antenna overhang.

| Board | Interior after 2 mm margin | Envelope budget / interior | Assessment |
|---|---:|---:|---|
| 40 × 40 | 1,296 mm² | 295% | Does not fit current top-side population even before electrical routing |
| 60 × 60 | 3,136 mm² | 122% | Fails this conservative one-side screen; no realistic routing/power allocation remains |
| 80 × 80 | 5,776 mm² | 66% | Possible packing candidate; converter and output path would be dense and need routing proof |
| 90 × 90 | 7,396 mm² | 52% | Preferred first layout: leaves practical corridors and scope for current electrical changes |

Two-side small-passive placement can reduce crowding, but does not make
40 × 40 a demonstrated solution: connectors, inductor, module and power
paths still dominate. It also changes assembly and test access. There is no
need to introduce that process merely to meet a below-100 mm board target.

## Proposed 90 × 90 floorplan

Coordinates below are allocation regions measured from the northwest corner,
not component placement coordinates. They intentionally leave corridors.

| Region | x range / y range, mm | Allocation |
|---|---|---|
| Quiet controller | 2–50 / 2–34 | ESP body, 3.3 V supply, reset/boot, local passives; antenna overhangs north edge |
| Peripheral edge | 2–24 / 35–88 | NFC and microphone connectors face west, with passives behind; total connector edge span about 34 mm |
| USB and PD input | 26–60 / 65–88 | USB faces south; input protection, PD controller, input bulk and bias supply |
| Converter | 26–66 / 35–63 | Input ceramics → FET pair/controller → L2 → output ceramics/bulk, laid out as a short power path |
| Output distribution | 68–88 / 30–88 | Shunt, fuse and two matrix power headers, with harness access east/south |
| Protection / control reserve | 52–88 / 2–28 | Fast cutoff driver, eFuse/control, data/touch connector positions adjusted around current path |

The allocation rectangles do not prove the converter loop geometry. In
particular, locate power protection electrically between converter and output
headers even if that requires exchanging areas with the reserve. Keep the
switching node compact and away from antenna, microphone/I²S and NFC/SPI
routes. Do not use an automatic nearest-free-space placement as evidence
that a 15 A converter layout is correct.

At 80 × 80 mm a similar split leaves roughly 33 × 23 mm for the converter
and 31 × 19 mm for input/PD. The measured converter plus two current bulk
capacitor envelopes alone approach 706 mm² of the converter's 759 mm²
allocation. Moving some control parts or capacitors across region boundaries
may work, but it needs actual loop placement. Start at 90 mm and compress
after the electrical placement stabilizes.

## RF boundary and final acceptance

[Espressif's primary layout guidance](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32s3/pcb-layout-design.html)
recommends placing the module antenna beyond the base board with its feed
point close to the edge. If the antenna remains over the base board, preserve
the recommended 15 mm clearance in all directions with no copper, routing
or components. The present footprint represents a 48 × 21 mm antenna
keepout. Retain it on every copper layer and enforce placement clearance.
An antenna overhang moves this region into air; it does not permit wiring,
matrix metal, screws or enclosure metal to occupy the RF clearance.

If the antenna stays wholly on-board with its tip at the north edge, about
48 × 6 = 288 mm² more board area is reserved by the existing footprint
geometry. That raises the screening budget to about 4,114 mm². A full-width
15 mm strip is unnecessary when the actual module's controlled keepout is
placed correctly, but the exact module keepout cannot be deleted to save area.

Before compact routing is accepted: replace allocation rectangles with actual
footprints, check courtyard/edge/mating clearances, maintain all layer RF
keepouts, design the power loops and return paths, then run DRC and inspect
the routed copper. Continuous 15 A capability remains a separate electrical
and physical validation question; this report makes no temperature claim.
